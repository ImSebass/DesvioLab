"""DL-05 y DL-06: presupuesto efectivo de las llamadas al LLM (B2, I6, I7) y redacción de credenciales (I4).

Sin red: los clientes son inyectados o `urlopen` se sustituye (tests/conftest.py bloquea la red real).
"""

from __future__ import annotations

import io
import json
import math
import sys
from pathlib import Path

import pytest

from sim_core import agent_llm
from sim_core.agent_llm import recomendar_llm
from sim_core.contracts import EstadoAgente, ReporteVia
from sim_core.presupuesto import PresupuestoAgotado, PresupuestoLLM, cota_salida_verificada
from sim_core.privacidad import MARCA_REDACTADA, purgar_jsonl, redactar, seudonimo

RAIZ = Path(__file__).resolve().parents[1]


def _estado() -> EstadoAgente:
    return EstadoAgente(
        lote_id="fresa-D3-E3-r000",
        producto="fresa",
        t_h=3.0,
        x_km=90.0,
        q=0.84,
        q_est=0.0,
        q_est_reporte=0.72,
        q_en_pamplona=0.83,
        temp_c=4.0,
        k_h=0.004,
        c_actual=0.0,
        distancia_a_pamplona_km=10.0,
        distancia_a_bucaramanga_km=110.0,
        reporte_via=ReporteVia(
            cierre_reportado=True, t_inicio_h=2.0, duracion_estimada_h=30.0, capacidad_reportada=0.0
        ),
        q_d=0.75,
        q_min_e=0.70,
        q_min_d=0.50,
        alpha=0.70,
    )


def _respuesta_valida() -> str:
    return json.dumps(
        {
            "accion": "continuar",
            "valor_esperado_continuar": 0.72,
            "valor_esperado_desviar": 0.58,
            "justificacion": "Prueba.",
            "confianza_agente": 0.8,
        }
    )


@pytest.mark.parametrize("valor", [math.nan, math.inf, -1.0])
def test_presupuesto_rechaza_valores_no_finitos(valor: float) -> None:
    with pytest.raises(ValueError):
        PresupuestoLLM(valor, 1.0, 1.0, 100, 100)
    with pytest.raises(ValueError):
        PresupuestoLLM(1.0, valor, 1.0, 100, 100)


def test_reserva_impide_enviar_si_el_peor_caso_no_cabe(tmp_path: Path) -> None:
    """B2: con saldo para un solo peor caso, el reintento NO se envía (antes se comunicaba después)."""
    # Peor caso por llamada: (1 000 · 10 + 9 020 · 10) / 1e6 = USD 0,1002; tope 0,16 → cabe una sola llamada
    presupuesto = PresupuestoLLM(0.16, 10.0, 10.0, 1_000, 9_020)
    enviadas: list[int] = []

    def cliente(_s: str, _u: str, _m: str, _sem: int) -> str:
        enviadas.append(1)
        return "no es json"

    detalle: dict = {}
    rec = recomendar_llm(
        _estado(), cliente_llm=cliente, directorio_logs=tmp_path, presupuesto=presupuesto, detalle=detalle
    )
    assert rec.fuente == "sustituto"
    assert len(enviadas) == 1
    assert any(e.startswith("PresupuestoAgotado") for e in detalle["errores"])
    # Sin uso informado (cliente inyectado), se carga la reserva completa: nunca se subestima
    assert presupuesto.gastado_usd == pytest.approx(presupuesto.costo_max_llamada)
    assert presupuesto.gastado_usd <= presupuesto.tope_usd
    assert presupuesto.llamadas[0]["cargo_conservador"] is True


def test_reserva_concurrente_no_supera_el_tope() -> None:
    presupuesto = PresupuestoLLM(0.25, 10.0, 10.0, 1_000, 9_000)  # peor caso USD 0,1 → caben 2
    reservas = [presupuesto.reservar(), presupuesto.reservar()]
    with pytest.raises(PresupuestoAgotado):
        presupuesto.reservar()
    presupuesto.liquidar(reservas[0], 100, 100, "ok")
    assert presupuesto.gastado_usd == pytest.approx(0.002)
    presupuesto.reservar()  # el saldo liberado permite otra reserva


class _RespuestaFalsa(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *_a: object) -> None:
        self.close()


def test_cliente_http_envia_limite_y_cuenta_uso_por_llamada(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """I7: el uso de cada intento sale de su propia respuesta (total − entrada incluye el razonamiento)."""
    monkeypatch.setenv("DESVIOLAB_LLM_API_KEY", "clave-ficticia-123456")
    monkeypatch.setenv("DESVIOLAB_LLM_MAX_TOKENS", "512")
    cuerpos: list[dict] = []

    def urlopen_falso(req, timeout=None):
        cuerpos.append(json.loads(req.data))
        datos = {
            "choices": [{"message": {"content": _respuesta_valida()}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 160},
        }
        return _RespuestaFalsa(json.dumps(datos).encode())

    monkeypatch.delenv("DESVIOLAB_ENTORNO", raising=False)  # transporte simulado (bloque C)
    monkeypatch.setenv("DESVIOLAB_PERMITIR_LLM", "1")
    monkeypatch.setattr(agent_llm.urllib.request, "urlopen", urlopen_falso)
    presupuesto = PresupuestoLLM(1.0, 1.0, 1.0, 2_000, 512)
    detalle: dict = {}
    rec = recomendar_llm(
        _estado(), usar_cache=False, directorio_logs=tmp_path, presupuesto=presupuesto, detalle=detalle
    )
    assert rec.fuente == "llm"
    assert cuerpos[0]["max_completion_tokens"] == 512
    assert detalle["tokens_entrada"] == 100 and detalle["tokens_salida"] == 60
    assert presupuesto.llamadas[0]["cargo_conservador"] is False


def test_respuesta_http_que_no_es_objeto_cae_al_sustituto(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DESVIOLAB_LLM_API_KEY", "clave-ficticia-123456")
    monkeypatch.delenv("DESVIOLAB_ENTORNO", raising=False)  # transporte simulado (bloque C)
    monkeypatch.setenv("DESVIOLAB_PERMITIR_LLM", "1")
    monkeypatch.setattr(
        agent_llm.urllib.request, "urlopen", lambda req, timeout=None: _RespuestaFalsa(b"[1, 2]")
    )
    assert recomendar_llm(_estado(), usar_cache=False, directorio_logs=tmp_path).fuente == "sustituto"


def test_error_con_credencial_se_redacta_en_el_log(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """I4: una credencial configurada en el mensaje de error, fuera de una URL, no llega al log."""
    secreto = "AIzaSyFICTICIA_0123456789abcdefghij"
    monkeypatch.setenv("DESVIOLAB_CHAT_API_KEY", secreto)

    def cliente(_s: str, _u: str, _m: str, _sem: int) -> str:
        raise RuntimeError(f"cabecera rechazada: Authorization: Bearer {secreto}")

    recomendar_llm(_estado(), cliente_llm=cliente, directorio_logs=tmp_path)
    texto = (tmp_path / "interacciones.jsonl").read_text(encoding="utf-8")
    assert secreto not in texto
    assert MARCA_REDACTADA in texto


def test_redactar_formas_habituales(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OTRO_TOKEN", "valor-secreto-largo")
    texto = redactar(
        "x valor-secreto-largo y sk-abcdefghijklmnop1234 z https://h/p?key=SECRETO&a=1 Bearer abcdefghijk"
    )
    assert "valor-secreto-largo" not in texto
    assert "sk-abcdefghijklmnop1234" not in texto
    assert "SECRETO" not in texto and "a=1" in texto
    assert "abcdefghijk" not in texto
    assert redactar(None) is None


def test_seudonimo_estable_y_no_reversible() -> None:
    assert seudonimo("sesion-1") == seudonimo("sesion-1")
    assert seudonimo("sesion-1") != seudonimo("sesion-2")
    assert "sesion" not in seudonimo("sesion-1")


def test_purgar_jsonl(tmp_path: Path) -> None:
    ruta = tmp_path / "r.jsonl"
    ruta.write_text(
        '{"timestamp": "2020-01-01T00:00:00+00:00"}\n{"timestamp": "2099-01-01T00:00:00+00:00"}\nno-json\n',
        encoding="utf-8",
    )
    assert purgar_jsonl(ruta, 30) == 1
    assert ruta.read_text(encoding="utf-8").count("\n") == 2


def test_cota_verificada_solo_openai() -> None:
    assert cota_salida_verificada("https://api.openai.com/v1/chat/completions")
    assert not cota_salida_verificada(
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
    )


@pytest.fixture()
def calibrar():
    sys.path.insert(0, str(RAIZ / "scripts"))
    import calibrar_agente_llm

    yield calibrar_agente_llm
    sys.path.remove(str(RAIZ / "scripts"))


@pytest.mark.parametrize("valor", ["nan", "inf", "-0.1"])
def test_script_rechaza_precios_no_finitos(calibrar, valor: str) -> None:
    with pytest.raises(SystemExit) as exc:
        calibrar.main(["--precio-salida", valor])
    assert exc.value.code == 2


def test_script_bloquea_proveedor_sin_cota(calibrar, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "DESVIOLAB_LLM_API_URL", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
    )
    monkeypatch.setenv("DESVIOLAB_PERMITIR_LLM", "1")
    monkeypatch.setenv("DESVIOLAB_LLM_API_KEY", "clave-ficticia-123456")
    assert calibrar.main(["--ejecutar"]) == 6


def test_script_reserva_exclusiva_del_destino(
    calibrar, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """I6: con el destino reservado por otra ejecución, no se gasta ni se sobrescribe."""
    monkeypatch.setenv("DESVIOLAB_PERMITIR_LLM", "1")
    monkeypatch.setenv("DESVIOLAB_LLM_API_KEY", "clave-ficticia-123456")
    destino = tmp_path / "resumen.json"
    (tmp_path / "resumen.json.lock").write_text("otra", encoding="utf-8")
    assert calibrar.main(["--ejecutar", "--salida", str(destino)]) == 3
    assert not destino.exists()
    assert calibrar._publicar_sin_sustituir(destino, "uno") is True
    assert calibrar._publicar_sin_sustituir(destino, "dos") is False
    assert destino.read_text(encoding="utf-8") == "uno"


def test_ai08_huella_con_sal_no_es_sha256_plano(monkeypatch: pytest.MonkeyPatch) -> None:
    """AI-08: la huella del registro mínimo lleva sal; una pregunta corta no se recupera con un diccionario."""
    import hashlib

    from sim_core.privacidad import huella

    monkeypatch.setenv("DESVIOLAB_SAL_SEUDONIMO", "sal-de-prueba-de-16-caracteres")
    h = huella("¿esperar?")
    assert len(h) == 64 and h == huella("¿esperar?")
    assert h != hashlib.sha256("¿esperar?".encode()).hexdigest()
    monkeypatch.setenv("DESVIOLAB_SAL_SEUDONIMO", "otra-sal-de-prueba-de-16-caract")
    assert huella("¿esperar?") != h


def test_ai07_retencion_purga_el_registro_del_agente(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """AI-07: DESVIOLAB_REGISTROS_RETENCION_DIAS purga también logs/agente al escribir la primera línea."""
    archivo = tmp_path / "interacciones.jsonl"
    archivo.write_text(
        json.dumps({"timestamp": "2020-01-01T00:00:00+00:00", "viejo": True}) + "\n", encoding="utf-8"
    )
    monkeypatch.setenv("DESVIOLAB_REGISTROS_RETENCION_DIAS", "30")
    monkeypatch.setattr(agent_llm, "_ARCHIVOS_PURGADOS", {})
    agent_llm._registrar_log_jsonl(tmp_path, {"timestamp": "2099-01-01T00:00:00+00:00", "nuevo": True})
    lineas = [json.loads(x) for x in archivo.read_text(encoding="utf-8").splitlines()]
    assert lineas == [{"timestamp": "2099-01-01T00:00:00+00:00", "nuevo": True}]


@pytest.mark.parametrize(
    "uso",
    [
        {"prompt_tokens": -50000, "completion_tokens": 10},
        {"prompt_tokens": -1, "completion_tokens": 5},
        {"prompt_tokens": 10, "completion_tokens": -1},
        {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 50},
        {"prompt_tokens": 10, "total_tokens": -5},
    ],
)
def test_ag_h002_tokens_negativos_rechazados_y_reserva_conservada(uso: dict[str, int]) -> None:
    """AG-H002: usage negativo o incoherente devuelve (None, None) y aplica reserva conservadora."""
    assert agent_llm.tokens_facturables(uso) == (None, None)
    pres = PresupuestoLLM(1.0, 1.0, 1.0, 1_000, 1_000)
    res = pres.reservar()
    entrada, salida = agent_llm.tokens_facturables(uso)
    cargo = pres.liquidar(res, entrada, salida, "ok")
    assert cargo == pytest.approx(pres.costo_max_llamada)
    assert pres.gastado_usd >= pres.costo_max_llamada - 1e-12


@pytest.mark.parametrize(("entrada", "salida"), [(-1, 10), (10, -1), (-50000, 10), (True, 1)])
def test_ag_h002_presupuesto_rechaza_tokens_negativos_directos(entrada: int, salida: int) -> None:
    pres = PresupuestoLLM(1.0, 1.0, 1.0, 1_000, 1_000)
    with pytest.raises(ValueError):
        pres.costo(entrada, salida)
    res = pres.reservar()
    with pytest.raises(ValueError):
        pres.liquidar(res, entrada, salida, "ok")
    assert pres.gastado_usd == 0.0
    assert res.liquidada is False


def test_ag_h011_redactar_pii_userinfo_y_key_inicial_sin_danar_dominio() -> None:
    """AG-H011: redacta emails, teléfonos, user:pass@ y key= inicial sin alterar datos físicos."""
    texto = (
        "key=supersecret12345 usuario juan.perez@ejemplo.edu.co tel +57 300 123 4567 "
        "url https://usuario:mipass@api.ejemplo.com/v1 lote fresa-D3-E3-r007 200 km 72 h 1 000 kg 0.85"
    )
    limpio = redactar(texto) or ""
    for sensible in ("supersecret12345", "juan.perez@ejemplo.edu.co", "+57 300 123 4567", "usuario:mipass"):
        assert sensible not in limpio
    for dominio in ("fresa-D3-E3-r007", "200 km", "72 h", "1 000 kg", "0.85", "https://"):
        assert dominio in limpio


def test_ag_h021_sal_de_solo_espacios_no_se_acepta(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DESVIOLAB_SAL_SEUDONIMO", " " * 20)
    s_espacios = seudonimo("sesion-1")
    monkeypatch.setenv("DESVIOLAB_SAL_SEUDONIMO", "sal-real-valida-16-caracteres")
    assert s_espacios != seudonimo("sesion-1")


def test_ag_h010_y_h011_concurrencia_cache_lru_y_purga_jsonl(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from dataclasses import replace

    # 1) Cache LRU acotada y segura ante hilos
    agent_llm.limpiar_cache_llm()
    monkeypatch.setattr(agent_llm, "MAX_ENTRADAS_CACHE", 5)
    base = _estado()

    def tarea_cache(i: int) -> str:
        est = replace(base, t_h=float(i))
        return recomendar_llm(
            est,
            cliente_llm=lambda *_a: _respuesta_valida(),
            cliente_id="hilo",
            directorio_logs=tmp_path / "logs",
        ).accion

    with ThreadPoolExecutor(max_workers=6) as pool:
        acciones = list(pool.map(tarea_cache, range(20)))
    assert len(acciones) == 20 and len(agent_llm._CACHE_MEMORIA) <= 5

    # 2) Purga concurrente sin colisión de .tmp
    ruta = tmp_path / "conc.jsonl"
    ruta.write_text(
        "".join('{"timestamp":"2020-01-01T00:00:00+00:00"}\n' for _ in range(10))
        + '{"timestamp":"2099-01-01T00:00:00+00:00"}\n',
        encoding="utf-8",
    )
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda _: purgar_jsonl(ruta, 30), range(12)))
    assert ruta.read_text(encoding="utf-8").splitlines() == ['{"timestamp":"2099-01-01T00:00:00+00:00"}']
    assert not list(tmp_path.glob("*.tmp"))
