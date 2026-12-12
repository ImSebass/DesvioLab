"""Regresiones de la auditoría técnica externa de Claude (CL-01 a CL-07, 2026-12-12).

Cada prueba reproduce un defecto demostrado durante la auditoría y fija su corrección. El informe completo está
en `auditoria/claude/INFORME_AUDITORIA_CLAUDE.md`.
"""

from __future__ import annotations

import threading
import time
import urllib.error
from pathlib import Path

import pytest

from sim_core.contracts import ConfigCorrida, ContratoInvalido, PreguntaSala
from sim_core.privacidad import redactar
from sim_core.simulate import DT_MAX_H, simular, validar_config_corrida

fastapi = pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from sim_core import api as api_mod  # noqa: E402
from sim_core.api import GestorSimulacionAPI, create_app  # noqa: E402
from sim_core.asistente import AsistenteSala, RespuestaProveedor  # noqa: E402

CFG = {"producto": "fresa", "escenario": "D0", "estrategia": "E1", "semilla": 42, "replica": 0}


# --- CL-01: la API pública acota pasos por simulación y puntos retenidos -------------------------------------


def test_cl01_api_rechaza_simulaciones_con_demasiados_pasos() -> None:
    cl = TestClient(create_app(GestorSimulacionAPI(precalentar=False)))
    r = cl.post("/api/simular", json={**CFG, "dt_h": 0.036, "tf_h": 720.0})
    assert r.status_code == 422
    assert "pasos" in r.json()["error"]
    # El límite por defecto (1440 pasos) admite 360 h con dt = 0,25 h
    assert cl.post("/api/simular", json={**CFG, "tf_h": 360.0}).status_code == 200


def test_cl01_max_pasos_desde_el_entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(api_mod.VAR_MAX_PASOS_API, "2880")
    assert api_mod.max_pasos_api_entorno() == 2880
    for invalido in ("10", "999999", "abc"):
        monkeypatch.setenv(api_mod.VAR_MAX_PASOS_API, invalido)
        assert api_mod.max_pasos_api_entorno() == api_mod.MAX_PASOS_API


def test_cl01_lru_acotada_por_puntos_de_serie() -> None:
    gestor = GestorSimulacionAPI(precalentar=False, max_corridas=100)
    base = simular(ConfigCorrida(**CFG))
    gestor._guardar(base)
    for r in range(6):  # corridas de 360 h: ~1450 puntos cada una
        gestor._guardar(simular(ConfigCorrida(**{**CFG, "replica": r + 1, "tf_h": 360.0})))
    puntos = sum(len(c.serie) for c in gestor.corridas.values())
    assert puntos == gestor._puntos
    assert puntos <= gestor.max_puntos
    assert len(gestor.corridas) >= 1


# --- CL-02: tope diario de chat por cliente atómico y con los errores del proveedor contados --------------


def _gestor_chat(tmp_path: Path, llamar: object) -> GestorSimulacionAPI:
    asistente = AsistenteSala(llamar, directorio_logs=tmp_path, permitir=True)  # type: ignore[arg-type]
    gestor = GestorSimulacionAPI(precalentar=False, asistente=asistente)
    gestor._guardar(simular(ConfigCorrida(**{**CFG, "escenario": "D3"})))
    return gestor


def test_cl02_rafaga_paralela_no_supera_el_tope_por_cliente(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DESVIOLAB_CHAT_MAX_DIA_CLIENTE", "5")
    monkeypatch.setenv("DESVIOLAB_CHAT_MAX_DIA", "100")
    llamadas: list[int] = []
    candado = threading.Lock()

    def lento(*_a: object) -> RespuestaProveedor:
        time.sleep(0.2)
        with candado:
            llamadas.append(1)
        return RespuestaProveedor("ok [estado_actual.q]", 10, 5)

    gestor = _gestor_chat(tmp_path, lento)
    run_id = next(iter(gestor.corridas))
    resultados: list[str] = []

    def preguntar(i: int) -> None:
        sesion = gestor.crear_sesion(f"s{i}").sesion_id
        try:
            gestor.preguntar_sala(PreguntaSala(run_id, 1.0, sesion, f"pregunta {i}"), cliente="203.0.113.9")
            resultados.append("ok")
        except api_mod.LimiteExcedido:
            resultados.append("429")

    hilos = [threading.Thread(target=preguntar, args=(i,)) for i in range(20)]
    for h in hilos:
        h.start()
    for h in hilos:
        h.join()
    assert len(llamadas) <= 5
    assert resultados.count("ok") == 5


def test_cl02_errores_del_proveedor_cuentan_contra_el_cliente(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DESVIOLAB_CHAT_MAX_DIA_CLIENTE", "3")
    monkeypatch.setenv("DESVIOLAB_CHAT_MAX_DIA", "100")
    intentos: list[int] = []

    def falla(*_a: object) -> RespuestaProveedor:
        intentos.append(1)
        raise urllib.error.URLError("HTTP 429 del proveedor")

    gestor = _gestor_chat(tmp_path, falla)
    run_id = next(iter(gestor.corridas))
    sesion = gestor.crear_sesion("s").sesion_id
    for i in range(3):
        r = gestor.preguntar_sala(PreguntaSala(run_id, 1.0, sesion, f"p {i}"), cliente="203.0.113.10")
        assert r.fuente == "plantilla" and r.motivo_plantilla == "error_proveedor"
    with pytest.raises(api_mod.LimiteExcedido):
        gestor.preguntar_sala(PreguntaSala(run_id, 1.0, sesion, "p 3"), cliente="203.0.113.10")
    assert len(intentos) == 3


def test_cl02_respuesta_sin_proveedor_devuelve_la_reserva(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("DESVIOLAB_CHAT_MAX_DIA_CLIENTE", "1")
    monkeypatch.setenv("DESVIOLAB_CHAT_MAX_DIA", "100")
    gestor = _gestor_chat(tmp_path, lambda *_a: RespuestaProveedor("ok [estado_actual.q]", 1, 1))
    run_id = next(iter(gestor.corridas))
    sesion = gestor.crear_sesion("s").sesion_id
    # Un t_h inválido falla antes del proveedor: no gasta el tope del cliente
    with pytest.raises(ContratoInvalido):
        gestor.preguntar_sala(PreguntaSala(run_id, -1.0, sesion, "x"), cliente="203.0.113.11")
    r = gestor.preguntar_sala(PreguntaSala(run_id, 1.0, sesion, "x"), cliente="203.0.113.11")
    assert r.fuente == "llm"


def test_cl02_respuesta_no_verificada_cuenta_contra_el_cliente(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """CL-IA-05 + CL-02: si el LLM respondió pero la validación lo rechaza, hubo llamada al proveedor."""
    monkeypatch.setenv("DESVIOLAB_CHAT_MAX_DIA_CLIENTE", "2")
    monkeypatch.setenv("DESVIOLAB_CHAT_MAX_DIA", "100")
    intentos: list[int] = []

    def inventa(*_a: object) -> RespuestaProveedor:
        intentos.append(1)
        return RespuestaProveedor("La calidad del lote es 12,345 % [estado_actual.q].", 1, 1)

    gestor = _gestor_chat(tmp_path, inventa)
    run_id = next(iter(gestor.corridas))
    sesion = gestor.crear_sesion("s").sesion_id
    for i in range(2):
        r = gestor.preguntar_sala(PreguntaSala(run_id, 1.0, sesion, f"p {i}"), cliente="203.0.113.12")
        assert r.fuente == "plantilla" and r.motivo_plantilla == "respuesta_no_verificada"
    with pytest.raises(api_mod.LimiteExcedido):
        gestor.preguntar_sala(PreguntaSala(run_id, 1.0, sesion, "p 2"), cliente="203.0.113.12")
    assert len(intentos) == 2


# --- CL-03: un lote que parte en Q_min,D se rechaza en t = 0⁺ y sin depender de dt ------------------------


@pytest.mark.parametrize("q0", [0.50, 0.5 + 5e-13])
def test_cl03_rechazo_en_q_min_d_no_depende_de_dt(q0: float) -> None:
    resultados = {}
    for dt in (0.25, 0.125):
        res = simular(
            ConfigCorrida(producto="pollo", escenario="D0", estrategia="E1", semilla=42, q0=q0, dt_h=dt)
        )
        assert res.serie[0].phi == 0  # AG-H017: en t = 0 no se cumple Q < Q_min,D
        rechazo = next(ev for ev in res.eventos if ev.tipo == "rechazo")
        assert 0.0 < rechazo.t_h < 1e-3
        resultados[dt] = res.indicadores.indice_resiliencia
    assert abs(resultados[0.25] - resultados[0.125]) <= 0.01 * abs(resultados[0.125])


# --- CL-04: dt acotado por la estabilidad de RK4 --------------------------------------------------------------


def test_cl04_dt_mayor_que_el_maximo_es_invalido() -> None:
    with pytest.raises(ContratoInvalido):
        validar_config_corrida(ConfigCorrida(**{**CFG, "dt_h": 3.0}))
    validar_config_corrida(ConfigCorrida(**{**CFG, "dt_h": DT_MAX_H}))
    res = simular(ConfigCorrida(**{**CFG, "dt_h": DT_MAX_H}))
    assert min(p.inventario_kg for p in res.serie) >= -1e-9


# --- CL-06: el 500 conserva las cabeceras CORS ----------------------------------------------------------------


def test_cl06_error_500_lleva_cabecera_cors(monkeypatch: pytest.MonkeyPatch) -> None:
    gestor = GestorSimulacionAPI(precalentar=False)

    def roto(*_a: object, **_k: object) -> None:
        raise RuntimeError("fallo inesperado")

    monkeypatch.setattr(gestor, "listar_corridas", roto)
    cl = TestClient(create_app(gestor), raise_server_exceptions=False)
    r = cl.get("/api/corridas", headers={"Origin": "http://localhost:5173"})
    assert r.status_code == 500
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173"
    assert r.headers.get("x-contract-version")
    assert r.json() == {"error": "Error interno del simulador"}


# --- CL-07: redacción de datos personales y credenciales -----------------------------------------------------


@pytest.mark.parametrize(
    "texto,secreto",
    [
        ("mi celular es 3001234567", "3001234567"),
        ("cédula 1090456789", "1090456789"),
        ("C.C. 1.090.456.789", "1.090.456.789"),
        ("tarjeta 4111 1111 1111 1111", "4111 1111 1111 1111"),
        ("password=hunter22x", "hunter22x"),
        ('{"api_key": "abcd1234efgh"}', "abcd1234efgh"),
        ("x-api-key: abc123def456", "abc123def456"),
        ("Authorization: Basic dXNlcjpwYXNzd29yZA==", "dXNlcjpwYXNzd29yZA=="),
        ("token ghp_" + "a" * 36, "ghp_" + "a" * 36),
        ("ＡＩｚａ" + "B" * 30, "AIza" + "B" * 30),
    ],
)
def test_cl07_redacta_datos_personales_y_credenciales(texto: str, secreto: str) -> None:
    salida = redactar(texto) or ""
    assert secreto not in salida
    assert "[REDACTADO]" in salida


@pytest.mark.parametrize(
    "texto",
    [
        "calidad 0.83 con 1000 kg en el km 118, t = 12.5 h, Q_min 0,50",
        "corrida fresa-D3-E3-r007: valor recuperado 96.7417 % en 20000 pasos",
        "el cierre dura 12 h y la recomendación es desviar",
    ],
)
def test_cl07_no_redacta_textos_del_simulador(texto: str) -> None:
    assert redactar(texto) == texto
