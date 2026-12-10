"""DL-04 y DL-07: sesiones aisladas, autoridad del servidor y límites de la API (H-01, H-02, H-11, H-12, I5).

Pruebas adversariales locales: dos usuarios sobre la misma corrida, identificadores inventados, reintentos,
un navegador que declara un escalamiento falso, ráfagas de solicitudes y cuerpos enormes.
"""

from __future__ import annotations

import dataclasses
from threading import Event, Thread

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient

from sim_core import contracts as c
from sim_core.api import GestorSimulacionAPI, create_app
from sim_core.contracts import ConfigCorrida
from sim_core.sesiones import (
    GestorSesiones,
    LimitadorSolicitudes,
    LimiteExcedido,
    ServidorOcupado,
    SesionInvalida,
)
from sim_core.simulate import simular

CABECERA = "X-Sesion-DesvioLab"


class RelojFalso:
    """Reloj del servidor controlado por la prueba (rc.3: el servidor mide el retardo de cada decisión)."""

    def __init__(self) -> None:
        self.t = 1000.0

    def __call__(self) -> float:
        return self.t

    def avanzar_horas_sim(self, horas: float) -> None:
        self.t += horas * 60.0  # Sala: 1 s real = 1 min simulado


@pytest.fixture()
def reloj() -> RelojFalso:
    return RelojFalso()


@pytest.fixture()
def gestor(reloj: RelojFalso) -> GestorSimulacionAPI:
    return GestorSimulacionAPI(precalentar=False, sesiones=GestorSesiones(reloj=reloj))


@pytest.fixture()
def cliente(gestor: GestorSimulacionAPI) -> TestClient:
    return TestClient(create_app(gestor))


def _sesion(cliente: TestClient) -> dict[str, str]:
    r = cliente.post("/api/sesiones")
    assert r.status_code == 200
    datos = r.json()
    assert (
        len(datos["sesion_id"]) >= 43 and datos["expira_en_s"] > 0 and datos["version"] == c.CONTRACT_VERSION
    )
    return {CABECERA: datos["sesion_id"]}


def _abrir(cliente: TestClient, sesion: dict[str, str], cfg: dict | None = None) -> dict:
    """La sesión carga la corrida (el servidor anota que le entregó el ciclo 0)."""
    r = cliente.post("/api/simular", json=cfg or CFG_POLLO, headers=sesion)
    assert r.status_code == 200
    return r.json()


def _respuesta(corrida: dict, k: int, aceptada: bool, retardo: float = 0.5, **extra: object) -> dict:
    ciclo = corrida["decisiones"][k]
    return {
        "lote_id": corrida["run_id"],
        "t_alerta_h": ciclo["t_alerta_h"],
        "t_decision_h": ciclo["t_alerta_h"] + retardo,
        "accion_recomendada": ciclo["accion_recomendada"],
        "accion_tomada": ciclo["accion_recomendada"],
        "actor": "operador",
        "retardo_h": retardo,
        "aceptada": aceptada,
        **extra,
    }


CFG_POLLO = {"producto": "pollo", "escenario": "D3", "estrategia": "E3", "semilla": 43, "replica": 1}


def test_h01_dos_sesiones_deciden_de_forma_independiente(cliente: TestClient, reloj: RelojFalso) -> None:
    base = cliente.post("/api/simular", json=CFG_POLLO).json()
    ana, beto = _sesion(cliente), _sesion(cliente)
    _abrir(cliente, ana)
    _abrir(cliente, beto)
    reloj.avanzar_horas_sim(0.5)
    acepta = cliente.post("/api/decision", json=_respuesta(base, 0, True), headers=ana).json()
    rechaza = cliente.post("/api/decision", json=_respuesta(base, 0, False), headers=beto).json()
    assert acepta["decisiones"][0]["aceptada"] is True
    assert rechaza["decisiones"][0]["aceptada"] is False
    # La corrida global (run_id) no cambia con ninguna de las dos sesiones
    assert cliente.get(f"/api/corridas/{base['run_id']}").json() == base
    # Repetir en cada sesión devuelve SU corrida, no la de la otra
    assert cliente.post("/api/decision", json=_respuesta(base, 0, True), headers=ana).json() == acepta
    assert cliente.post("/api/decision", json=_respuesta(base, 0, False), headers=beto).json() == rechaza


def test_h01_sesion_inventada_o_ausente_es_401(cliente: TestClient) -> None:
    base = cliente.post("/api/simular", json=CFG_POLLO).json()
    for cabeceras in ({}, {CABECERA: "corta"}, {CABECERA: "A" * 43}):
        assert (
            cliente.post("/api/decision", json=_respuesta(base, 0, True), headers=cabeceras).status_code
            == 401
        )


def test_i5_reintento_con_recomendacion_nula_es_idempotente(cliente: TestClient, reloj: RelojFalso) -> None:
    """I5 (Codex lote 5): pollo/D3/r001, accion_recomendada = null y retardo de 0,5 h, enviada dos veces."""
    sesion = _sesion(cliente)
    base = _abrir(cliente, sesion)
    reloj.avanzar_horas_sim(0.5)
    cuerpo = _respuesta(base, 0, True, accion_recomendada=None)
    primera = cliente.post("/api/decision", json=cuerpo, headers=sesion)
    segunda = cliente.post("/api/decision", json=cuerpo, headers=sesion)
    assert primera.status_code == segunda.status_code == 200
    assert segunda.json() == primera.json()


def test_h11_el_servidor_fija_actor_y_escalamiento(cliente: TestClient, reloj: RelojFalso) -> None:
    """El navegador no decide quién respondió: un «supervisor» declarado lejos de Pamplona es el operador."""
    sesion = _sesion(cliente)
    base = _abrir(cliente, sesion)
    reloj.avanzar_horas_sim(0.5)
    falso = _respuesta(
        base, 0, False, actor="supervisor", escalado=True, motivo_escalamiento="sin_respuesta_2h"
    )
    d = cliente.post("/api/decision", json=falso, headers=sesion).json()["decisiones"][0]
    assert (d["actor"], d["escalado"], d["motivo_escalamiento"], d["aceptada"]) == (
        "operador",
        False,
        None,
        False,
    )
    # Una respuesta que llega a las 2 h la resuelve el supervisor aplicando la recomendación
    otra = _sesion(cliente)
    _abrir(cliente, otra)
    reloj.avanzar_horas_sim(2.0)
    tarde = _respuesta(base, 0, False, retardo=2.0)
    d = cliente.post("/api/decision", json=tarde, headers=otra).json()["decisiones"][0]
    assert (d["actor"], d["motivo_escalamiento"], d["aceptada"]) == ("supervisor", "sin_respuesta_2h", True)


def test_h11_cercania_solo_antes_de_pamplona() -> None:
    """H-11: ciclo abierto en el km 81,5 (ya pasó Pamplona) no escala por cercanía; en el km 70,8 sí."""
    despues = simular(ConfigCorrida(producto="fresa", escenario="D3", estrategia="E3", semilla=42, replica=0))
    antes = simular(ConfigCorrida(producto="fresa", escenario="D3", estrategia="E3", semilla=57, replica=15))
    for corrida, k, esperado in (
        (despues, 1, ("operador", None)),
        (antes, 0, ("supervisor", "a_menos_de_10km_pamplona")),
    ):
        ciclo = corrida.decisiones[k]
        humana = dataclasses.replace(
            ciclo, t_decision_h=ciclo.t_alerta_h + 0.25, retardo_h=0.25, actor="operador", aceptada=True
        )
        d = GestorSimulacionAPI._normalizar_respuesta(corrida, humana, k)
        assert (d.actor, d.motivo_escalamiento) == esperado


def test_h02_limite_de_sesiones_por_cliente_y_global() -> None:
    sesiones = GestorSesiones(maximo=3, maximo_por_cliente=2)
    sesiones.crear("ip-1")
    sesiones.crear("ip-1")
    with pytest.raises(LimiteExcedido):
        sesiones.crear("ip-1")
    sesiones.crear("ip-2")
    with pytest.raises(LimiteExcedido):
        sesiones.crear("ip-3")


def test_h20_sesion_expira_por_inactividad() -> None:
    reloj = [0.0]
    sesiones = GestorSesiones(ttl_s=60, maximo=10, reloj=lambda: reloj[0])
    s = sesiones.crear("ip")
    reloj[0] = 59
    assert sesiones.obtener(s.sesion_id) is s
    reloj[0] = 59 + 61
    with pytest.raises(SesionInvalida):
        sesiones.obtener(s.sesion_id)
    assert sesiones.activas() == 0


def test_h12_limite_de_solicitudes_429() -> None:
    app = create_app(GestorSimulacionAPI(precalentar=False), limitador=LimitadorSolicitudes(30))
    cliente = TestClient(app)
    estados = [cliente.post("/api/sesiones").status_code for _ in range(3)]  # 20 fichas cada una
    assert estados[0] == 200 and 429 in estados
    r = cliente.post("/api/sesiones")
    assert r.status_code == 429 and int(r.headers["Retry-After"]) >= 1
    assert r.headers["X-Contract-Version"] == c.CONTRACT_VERSION


def test_h12_cuerpo_demasiado_grande_413(cliente: TestClient) -> None:
    r = cliente.post(
        "/api/simular", content=b"{" + b" " * 70_000 + b"}", headers={"Content-Type": "application/json"}
    )
    assert r.status_code == 413


def test_ai01_cuerpo_por_trozos_demasiado_grande_413(cliente: TestClient) -> None:
    """AI-01: sin Content-Length (transferencia por trozos) el tope también se aplica, sin analizar el cuerpo."""

    def trozos():
        yield b"{"
        for _ in range(20):
            yield b" " * 10_000
        yield b"}"

    r = cliente.post("/api/simular", content=trozos(), headers={"Content-Type": "application/json"})
    assert "content-length" not in {k.lower() for k in r.request.headers}
    assert r.status_code == 413


def test_ai01_cuerpo_por_trozos_pequeno_llega_intacto(cliente: TestClient) -> None:
    """Un cuerpo por trozos dentro del tope se procesa igual que con Content-Length."""
    import json as _json

    cuerpo = _json.dumps(CFG_POLLO).encode()

    def trozos():
        yield cuerpo[:10]
        yield cuerpo[10:]

    r = cliente.post("/api/simular", content=trozos(), headers={"Content-Type": "application/json"})
    assert r.status_code == 200, r.text
    assert r.json()["config"]["producto"] == CFG_POLLO["producto"]


def test_ai02_lectura_que_simula_cuesta_como_simular() -> None:
    """AI-02: GET de una corrida que no está en memoria la simula y consume las fichas de una simulación."""
    from sim_core.api import COSTO_SOLICITUD, costo_solicitud

    gestor = GestorSimulacionAPI(precalentar=False)
    ruta = "/api/corridas/fresa-D0-E1-r123"
    assert costo_solicitud(ruta, gestor) == COSTO_SOLICITUD["/api/simular"]
    assert costo_solicitud("/api/telemetria/fresa-D0-E1-r123", gestor) == COSTO_SOLICITUD["/api/simular"]
    app = create_app(gestor, limitador=LimitadorSolicitudes(15))
    cl = TestClient(app)
    assert cl.get(ruta).status_code == 200
    assert costo_solicitud(ruta, gestor) == 1  # ya en memoria
    assert cl.get("/api/corridas/fresa-D0-E1-r124").status_code == 429


def test_h12_simulaciones_simultaneas_acotadas(monkeypatch: pytest.MonkeyPatch) -> None:
    """Con el único hueco ocupado, la siguiente simulación espera y, al vencer la espera, responde 503."""
    from sim_core import api as api_mod

    monkeypatch.setattr(api_mod, "ESPERA_SIMULACION_S", 0.2)
    gestor = GestorSimulacionAPI(precalentar=False, max_simulaciones=1)
    liberar, ocupado = Event(), Event()

    def lenta(config: ConfigCorrida, **opciones: object) -> c.ResultadoCorrida:
        ocupado.set()
        liberar.wait(5)
        return simular(config, **opciones)

    monkeypatch.setattr(api_mod, "simular", lenta)
    hilo = Thread(target=gestor.ejecutar_simulacion, args=(ConfigCorrida(**CFG_POLLO),))
    hilo.start()
    assert ocupado.wait(5)
    with pytest.raises(ServidorOcupado):
        gestor.ejecutar_simulacion(ConfigCorrida(**{**CFG_POLLO, "replica": 2, "semilla": 44}))
    liberar.set()
    hilo.join(10)
    respuesta = TestClient(create_app(gestor), raise_server_exceptions=False)
    assert respuesta.get("/api/salud").status_code == 200


def test_cors_admite_la_cabecera_de_sesion(cliente: TestClient) -> None:
    r = cliente.options(
        "/api/decision",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": f"content-type,{CABECERA.lower()}",
        },
    )
    assert r.status_code == 200
    assert CABECERA.lower() in r.headers["access-control-allow-headers"].lower()
    malo = cliente.options(
        "/api/decision",
        headers={"Origin": "https://atacante.example", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in malo.headers


def test_ag_h003_experimentos_sin_bloqueo_de_candado_global(
    monkeypatch: pytest.MonkeyPatch, tmp_path: object
) -> None:
    """AG-H003: calcular /api/experimentos/{p} sin JSON preexportado no bloquea /api/corridas ni /api/salud."""
    import time

    from sim_core import api as api_mod
    from sim_core.api import COSTO_SOLICITUD, costo_solicitud

    gestor = GestorSimulacionAPI(precalentar=False)
    exp_real = gestor.obtener_experimento("fresa")
    gestor = GestorSimulacionAPI(precalentar=False)
    monkeypatch.setattr(api_mod, "RUTA_DATA_WEB_DEFAULT", tmp_path)
    en_calculo, liberar = Event(), Event()

    def lento(producto: str):
        en_calculo.set()
        liberar.wait(5)
        return exp_real

    monkeypatch.setattr(api_mod, "ejecutar_experimento", lento)
    assert costo_solicitud("/api/experimentos/fresa", gestor) == COSTO_SOLICITUD["/api/simular"]
    app = create_app(gestor)
    cl_batch = TestClient(app)
    cl_rapido = TestClient(app)

    hilo = Thread(target=lambda: cl_batch.get("/api/experimentos/fresa"))
    hilo.start()
    assert en_calculo.wait(5)
    t0 = time.perf_counter()
    assert cl_rapido.get("/api/salud").status_code == 200
    assert cl_rapido.get("/api/corridas/fresa-D0-E1-r000").status_code == 200
    assert (time.perf_counter() - t0) < 1.0
    liberar.set()
    hilo.join(5)
    assert costo_solicitud("/api/experimentos/fresa", gestor) == 1


def test_ag_h021_decision_sobre_corrida_expulsada_del_lru_global(
    cliente: TestClient, gestor: GestorSimulacionAPI, reloj: RelojFalso
) -> None:
    """AG-H021: si la corrida a medida salió del LRU global, la sesión sigue pudiendo decidir sobre ella."""
    sesion = _sesion(cliente)
    cfg = {**CFG_POLLO, "q0": 0.82}
    base = _abrir(cliente, sesion, cfg)
    with gestor.candado:
        gestor.corridas.clear()
    reloj.avanzar_horas_sim(0.5)
    r = cliente.post("/api/decision", json=_respuesta(base, 0, True), headers=sesion)
    assert r.status_code == 200
    assert r.json()["decisiones"][0]["aceptada"] is True


def test_ag_h009_tope_diario_chat_por_cliente(monkeypatch: pytest.MonkeyPatch, tmp_path: object) -> None:
    """AG-H009: un mismo cliente no puede agotar el cupo global abriendo muchas sesiones."""
    from pathlib import Path

    from sim_core.asistente import AsistenteSala, RespuestaProveedor

    monkeypatch.setenv("DESVIOLAB_CHAT_MAX_DIA_CLIENTE", "2")
    monkeypatch.setenv("DESVIOLAB_CHAT_MAX_DIA", "100")

    def falso_chat(*_a: object) -> RespuestaProveedor:
        return RespuestaProveedor("ok [estado_actual.q]", 10, 5)

    asistente = AsistenteSala(falso_chat, directorio_logs=Path(str(tmp_path)), permitir=True)
    gestor = GestorSimulacionAPI(precalentar=False, asistente=asistente)
    cl = TestClient(create_app(gestor))
    corrida = cl.post("/api/simular", json=CFG_POLLO).json()
    for i in range(2):
        s = cl.post("/api/sesiones").json()["sesion_id"]
        r = cl.post(
            "/api/sala/preguntar",
            json={"run_id": corrida["run_id"], "t_h": 1.0, "sesion_id": s, "pregunta": f"p {i}"},
        )
        assert r.status_code == 200 and r.json()["fuente"] == "llm"
    s3 = cl.post("/api/sesiones").json()["sesion_id"]
    r3 = cl.post(
        "/api/sala/preguntar",
        json={"run_id": corrida["run_id"], "t_h": 1.0, "sesion_id": s3, "pregunta": "p 2"},
    )
    assert r3.status_code == 429


def test_ag_h004_cercania_pamplona_fuerza_aceptada_true(cliente: TestClient, reloj: RelojFalso) -> None:
    """AG-H004: si el ciclo se abrió a <=10 km antes de Pamplona, aceptada=False se normaliza a True."""
    sesion = _sesion(cliente)
    cfg = {"producto": "fresa", "escenario": "D3", "estrategia": "E3", "semilla": 57, "replica": 15}
    cerca = _abrir(cliente, sesion, cfg)
    reloj.avanzar_horas_sim(0.1)
    r = cliente.post("/api/decision", json=_respuesta(cerca, 0, False, retardo=0.1), headers=sesion)
    assert r.status_code == 200
    d0 = r.json()["decisiones"][0]
    assert d0["actor"] == "supervisor"
    assert d0["escalado"] is True
    assert d0["motivo_escalamiento"] == "a_menos_de_10km_pamplona"
    assert d0["aceptada"] is True
    assert d0["accion_tomada"] == d0["accion_recomendada"]


def test_max_simulaciones_entorno_lee_y_acota(monkeypatch: pytest.MonkeyPatch) -> None:
    """DESVIOLAB_MAX_SIMULACIONES se aplica en el rango 1..64 y si no es válido usa el defecto."""
    from sim_core.api import MAX_SIMULACIONES_SIMULTANEAS, max_simulaciones_entorno

    monkeypatch.delenv("DESVIOLAB_MAX_SIMULACIONES", raising=False)
    assert max_simulaciones_entorno() == MAX_SIMULACIONES_SIMULTANEAS
    monkeypatch.setenv("DESVIOLAB_MAX_SIMULACIONES", "4")
    assert max_simulaciones_entorno() == 4
    monkeypatch.setenv("DESVIOLAB_MAX_SIMULACIONES", "0")
    assert max_simulaciones_entorno() == MAX_SIMULACIONES_SIMULTANEAS
    monkeypatch.setenv("DESVIOLAB_MAX_SIMULACIONES", "999")
    assert max_simulaciones_entorno() == MAX_SIMULACIONES_SIMULTANEAS
    monkeypatch.setenv("DESVIOLAB_MAX_SIMULACIONES", "invalido")
    assert max_simulaciones_entorno() == MAX_SIMULACIONES_SIMULTANEAS
