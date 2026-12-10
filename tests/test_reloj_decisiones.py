"""rc.3 (AI-06): autoridad temporal del servidor sobre el instante de cada decisión humana.

El reloj de la Sala vive en el navegador (1 s real = 1 min simulado). El servidor anota cuándo entregó
cada ciclo a la sesión y acota con su propio reloj el retardo que declara la decisión (CLAUDE.md §6).
Pruebas de regresión y adversariales con un reloj del servidor controlado.
"""

from __future__ import annotations

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient

from sim_core.api import GestorSimulacionAPI, create_app
from sim_core.sesiones import GestorSesiones, modo_reloj_decisiones, segundos_reales_por_hora_sim

CABECERA = "X-Sesion-DesvioLab"
CFG = {"producto": "pollo", "escenario": "D3", "estrategia": "E3", "semilla": 43, "replica": 1}


class Reloj:
    def __init__(self) -> None:
        self.t = 500.0

    def __call__(self) -> float:
        return self.t

    def horas(self, h: float) -> None:
        self.t += h * 60.0


@pytest.fixture()
def reloj() -> Reloj:
    return Reloj()


@pytest.fixture()
def cliente(reloj: Reloj) -> TestClient:
    return TestClient(
        create_app(GestorSimulacionAPI(precalentar=False, sesiones=GestorSesiones(reloj=reloj)))
    )


def _sesion(cliente: TestClient) -> dict[str, str]:
    return {CABECERA: cliente.post("/api/sesiones").json()["sesion_id"]}


def _abrir(cliente: TestClient, sesion: dict[str, str]) -> dict:
    r = cliente.post("/api/simular", json=CFG, headers=sesion)
    assert r.status_code == 200
    return r.json()


def _decision(
    corrida: dict, k: int, retardo: float, aceptada: bool = True, t_alerta: float | None = None
) -> dict:
    ciclo = corrida["decisiones"][k]
    alerta = ciclo["t_alerta_h"] if t_alerta is None else t_alerta
    return {
        "lote_id": corrida["run_id"],
        "t_alerta_h": alerta,
        "t_decision_h": alerta + retardo,
        "retardo_h": retardo,
        "accion_recomendada": ciclo["accion_recomendada"],
        "accion_tomada": ciclo["accion_recomendada"],
        "actor": "operador",
        "aceptada": aceptada,
    }


def test_modo_por_defecto_es_servidor_y_un_valor_desconocido_tambien(monkeypatch: pytest.MonkeyPatch) -> None:
    assert modo_reloj_decisiones() == "servidor"
    monkeypatch.setenv("DESVIOLAB_RELOJ_DECISIONES", "CUALQUIERA")
    assert modo_reloj_decisiones() == "servidor"
    monkeypatch.setenv("DESVIOLAB_RELOJ_DECISIONES", "cliente")
    assert modo_reloj_decisiones() == "cliente"
    assert segundos_reales_por_hora_sim() == 60.0


def test_decision_coherente_con_el_reloj_del_servidor_se_acepta(cliente: TestClient, reloj: Reloj) -> None:
    sesion = _sesion(cliente)
    base = _abrir(cliente, sesion)
    reloj.horas(0.75)
    r = cliente.post("/api/decision", json=_decision(base, 0, 0.75), headers=sesion)
    assert r.status_code == 200
    d = r.json()["decisiones"][0]
    assert d["actor"] == "operador" and abs(d["retardo_h"] - 0.75) < 1e-9


def test_ciclo_no_entregado_en_la_sesion_es_422(cliente: TestClient) -> None:
    """Una sesión que nunca cargó la corrida no puede responder su ciclo (el servidor no sabe desde cuándo)."""
    base = cliente.post("/api/simular", json=CFG).json()  # sin sesión
    r = cliente.post("/api/decision", json=_decision(base, 0, 0.0), headers=_sesion(cliente))
    assert r.status_code == 422 and "no se entregó" in r.json()["error"]


def test_instante_futuro_lo_sustituye_el_reloj_del_servidor(cliente: TestClient, reloj: Reloj) -> None:
    """Declarar 2 h de respuesta (para forzar al supervisor) cuando solo pasaron 10 min: cuenta el servidor."""
    sesion = _sesion(cliente)
    base = _abrir(cliente, sesion)
    reloj.horas(10 / 60)
    r = cliente.post("/api/decision", json=_decision(base, 0, 2.0), headers=sesion)
    assert r.status_code == 200
    d = r.json()["decisiones"][0]
    assert d["actor"] == "operador" and abs(d["retardo_h"] - 10 / 60) < 1e-6


def test_instante_retroactivo_lo_sustituye_el_reloj_del_servidor(cliente: TestClient, reloj: Reloj) -> None:
    """Declarar 6 min de respuesta cuando pasaron 1,5 h: se registra 1,5 h (τ_H no se acorta)."""
    sesion = _sesion(cliente)
    base = _abrir(cliente, sesion)
    reloj.horas(1.5)
    r = cliente.post("/api/decision", json=_decision(base, 0, 0.1), headers=sesion)
    assert r.status_code == 200
    assert abs(r.json()["decisiones"][0]["retardo_h"] - 1.5) < 1e-6


def test_reloj_de_la_sala_arrancado_despues_no_da_422(cliente: TestClient, reloj: Reloj) -> None:
    """RC3-01: se simula en Seguimiento, la Sala arranca su reloj más tarde y declara menos tiempo.
    El participante honesto no recibe un error: se registra el retardo que midió el servidor."""
    sesion = _sesion(cliente)
    base = _abrir(cliente, sesion)
    reloj.horas(0.5)  # 30 s reales antes de que la Sala muestre el ciclo
    pregunta = {
        "run_id": base["run_id"],
        "t_h": base["decisiones"][0]["t_alerta_h"],
        "sesion_id": sesion[CABECERA],
        "pregunta": "¿Qué recomiendas?",
    }
    assert cliente.post("/api/sala/preguntar", json=pregunta).status_code == 200
    reloj.horas(0.5)
    r = cliente.post("/api/decision", json=_decision(base, 0, 0.5), headers=sesion)
    assert r.status_code == 200
    assert abs(r.json()["decisiones"][0]["retardo_h"] - 1.0) < 1e-6


def test_plazo_vencido_fija_las_2_h_aunque_declare_mas(cliente: TestClient, reloj: Reloj) -> None:
    """RC3-03: con 6 h declaradas y 6 h medidas, el supervisor actúa a las 2 h, no a las 6 h."""
    sesion = _sesion(cliente)
    base = _abrir(cliente, sesion)
    reloj.horas(6.0)
    r = cliente.post("/api/decision", json=_decision(base, 0, 6.0), headers=sesion)
    assert r.status_code == 200
    d = r.json()["decisiones"][0]
    assert d["actor"] == "supervisor" and abs(d["t_decision_h"] - (d["t_alerta_h"] + 2.0)) < 1e-6


def test_tolerancia_de_red_de_cinco_segundos(cliente: TestClient, reloj: Reloj) -> None:
    """La latencia de red (≤ 5 s reales = 5 min simulados) no invalida una decisión honesta."""
    sesion = _sesion(cliente)
    base = _abrir(cliente, sesion)
    reloj.horas(0.5 + 4 / 60)  # el servidor midió 4 min más que el navegador
    assert cliente.post("/api/decision", json=_decision(base, 0, 0.5), headers=sesion).status_code == 200


def test_plazo_vencido_en_el_servidor_lo_resuelve_el_supervisor(cliente: TestClient, reloj: Reloj) -> None:
    """Si en el reloj del servidor pasaron 2 h, responde el supervisor a las 2 h aunque el navegador diga menos."""
    sesion = _sesion(cliente)
    base = _abrir(cliente, sesion)
    reloj.horas(3.0)
    r = cliente.post("/api/decision", json=_decision(base, 0, 0.2, aceptada=False), headers=sesion)
    assert r.status_code == 200
    d = r.json()["decisiones"][0]
    assert (d["actor"], d["motivo_escalamiento"], d["aceptada"]) == ("supervisor", "sin_respuesta_2h", True)
    assert abs(d["t_decision_h"] - (d["t_alerta_h"] + 2.0)) < 1e-6


def test_ciclo_siguiente_se_mide_desde_la_respuesta_anterior(cliente: TestClient, reloj: Reloj) -> None:
    """Tras la decisión k, el reloj del ciclo k + 1 empieza en la respuesta del servidor, no en la carga."""
    sesion = _sesion(cliente)
    base = _abrir(cliente, sesion)
    reloj.horas(0.5)
    tras0 = cliente.post("/api/decision", json=_decision(base, 0, 0.5, aceptada=False), headers=sesion).json()
    assert len(tras0["decisiones"]) >= 2, "la configuración de prueba debe abrir un segundo ciclo"
    reloj.horas(0.25)
    ok = cliente.post("/api/decision", json=_decision(tras0, 1, 0.25), headers=sesion)
    assert ok.status_code == 200, ok.json()
    d1 = ok.json()["decisiones"][1]
    assert abs(d1["retardo_h"] - 0.25) < 1e-6  # medido desde la respuesta a la decisión 0
    # RC3-09: la cadena sigue en modo servidor; un retardo declarado desde la carga no cuenta
    if len(ok.json()["decisiones"]) >= 3:
        reloj.horas(0.1)
        tercero = cliente.post("/api/decision", json=_decision(ok.json(), 2, 0.85), headers=sesion)
        assert tercero.status_code == 200
        assert abs(tercero.json()["decisiones"][2]["retardo_h"] - 0.1) < 1e-6


def test_t_alerta_desplazado_no_burla_el_control(cliente: TestClient, reloj: Reloj) -> None:
    """Mover t_alerta_h para cambiar el retardo aparente choca con la validación del ciclo (±0,01 h)."""
    sesion = _sesion(cliente)
    base = _abrir(cliente, sesion)
    reloj.horas(1.0)
    alerta = base["decisiones"][0]["t_alerta_h"]
    d = _decision(base, 0, 1.0, t_alerta=alerta - 0.9)
    d["t_decision_h"] = alerta + 0.1  # mismo instante absoluto que un retardo de 0,1 h
    assert cliente.post("/api/decision", json=d, headers=sesion).status_code == 422


def test_otra_sesion_no_hereda_la_entrega(cliente: TestClient, reloj: Reloj) -> None:
    """La entrega es por sesión: la de otra persona sobre el mismo lote no habilita esta."""
    ana, beto = _sesion(cliente), _sesion(cliente)
    base = _abrir(cliente, ana)
    reloj.horas(0.5)
    assert cliente.post("/api/decision", json=_decision(base, 0, 0.5), headers=beto).status_code == 422


def test_reintento_idempotente_tras_la_tolerancia(cliente: TestClient, reloj: Reloj) -> None:
    """Repetir una decisión ya registrada devuelve la misma corrida aunque haya pasado el tiempo (I5)."""
    sesion = _sesion(cliente)
    base = _abrir(cliente, sesion)
    reloj.horas(0.5)
    cuerpo = _decision(base, 0, 0.5)
    primera = cliente.post("/api/decision", json=cuerpo, headers=sesion)
    reloj.horas(1.0)
    segunda = cliente.post("/api/decision", json=cuerpo, headers=sesion)
    assert primera.status_code == segunda.status_code == 200 and primera.json() == segunda.json()


def test_pregunta_en_la_sala_tambien_entrega_el_ciclo(cliente: TestClient, reloj: Reloj) -> None:
    """La Sala arranca su reloj con la primera respuesta del asistente: esa respuesta entrega el ciclo."""
    sesion = _sesion(cliente)
    base = cliente.post("/api/simular", json=CFG).json()
    pregunta = {
        "run_id": base["run_id"],
        "t_h": base["decisiones"][0]["t_alerta_h"],
        "sesion_id": sesion[CABECERA],
        "pregunta": "¿Qué recomiendas?",
    }
    assert cliente.post("/api/sala/preguntar", json=pregunta).status_code == 200
    reloj.horas(0.3)
    assert cliente.post("/api/decision", json=_decision(base, 0, 0.3), headers=sesion).status_code == 200


def test_modo_cliente_sin_control(monkeypatch: pytest.MonkeyPatch, cliente: TestClient) -> None:
    """Solo para protocolos guiados por un moderador en local: el servidor acepta el instante declarado."""
    monkeypatch.setenv("DESVIOLAB_RELOJ_DECISIONES", "cliente")
    base = cliente.post("/api/simular", json=CFG).json()
    assert (
        cliente.post("/api/decision", json=_decision(base, 0, 1.0), headers=_sesion(cliente)).status_code
        == 200
    )


def test_modo_cliente_no_se_admite_detras_de_un_proxy(monkeypatch: pytest.MonkeyPatch) -> None:
    """RC3-08: en un despliegue (DESVIOLAB_CONFIAR_PROXY=1) el modo cliente se ignora."""
    monkeypatch.setenv("DESVIOLAB_RELOJ_DECISIONES", "cliente")
    monkeypatch.setenv("DESVIOLAB_CONFIAR_PROXY", "1")
    assert modo_reloj_decisiones() == "servidor"


def test_ag_h007_idempotencia_tras_acotar_reloj_y_tras_2h(cliente: TestClient, reloj: Reloj) -> None:
    """AG-H007: reenviar el payload idéntico tras acotación temporal o >=2h devuelve 200 idéntico."""
    s1 = _sesion(cliente)
    base1 = _abrir(cliente, s1)
    reloj.horas(0.5)
    payload_acotado = _decision(base1, 0, 1.5, aceptada=False)
    r1 = cliente.post("/api/decision", json=payload_acotado, headers=s1)
    assert r1.status_code == 200
    assert abs(r1.json()["decisiones"][0]["retardo_h"] - 0.5) < 1e-6
    r1_retry = cliente.post("/api/decision", json=payload_acotado, headers=s1)
    assert r1_retry.status_code == 200 and r1_retry.json() == r1.json()

    s2 = _sesion(cliente)
    base2 = _abrir(cliente, s2)
    reloj.horas(2.5)
    payload_tarde = _decision(base2, 0, 0.2, aceptada=False)
    r2 = cliente.post("/api/decision", json=payload_tarde, headers=s2)
    assert r2.status_code == 200
    assert r2.json()["decisiones"][0]["aceptada"] is True
    r2_retry = cliente.post("/api/decision", json=payload_tarde, headers=s2)
    assert r2_retry.status_code == 200 and r2_retry.json() == r2.json()
