"""Verificación independiente de bordes de decisión en API (adaptado de AG-AUD-15).

Cubre AG-H004 (cercanía < 10 km Pamplona), AG-H006 (exclusión de eventos post-decisión en
t_alerta_pendiente), AG-H007 (idempotencia tras acotación temporal del servidor) y concurrencia
de doble clic.
"""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from sim_core import ConfigCorrida, simular  # noqa: E402
from sim_core.api import create_app  # noqa: E402
from sim_core.asistente import construir_contexto_sala  # noqa: E402


def test_ag_h004_y_ag_h007_decision_edge_cases(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DESVIOLAB_ENTORNO", "pruebas")
    monkeypatch.setenv("DESVIOLAB_PERMITIR_LLM", "0")
    monkeypatch.setenv("DESVIOLAB_PERMITIR_CHAT", "0")
    monkeypatch.setenv("DESVIOLAB_CONFIAR_PROXY", "1")
    monkeypatch.setenv("DESVIOLAB_CABECERA_IP_CLIENTE", "cf-connecting-ip")
    monkeypatch.setenv("DESVIOLAB_CONTADORES_DIR", str(tmp_path / "contadores_dec"))

    app = create_app()
    client = TestClient(app, client=("10.0.0.1", 50000))

    # 1. AG-H004: Cercanía < 10 km Pamplona (fresa-D3-E3-r015) con aceptada=False -> aceptada=True y supervisor
    s1 = client.post("/api/sesiones", headers={"cf-connecting-ip": "203.0.113.21"}).json()["sesion_id"]
    sim15 = client.post(
        "/api/simular",
        json={"producto": "fresa", "escenario": "D3", "estrategia": "E3", "replica": 15, "semilla": 57},
        headers={"X-Sesion-DesvioLab": s1, "cf-connecting-ip": "203.0.113.21"},
    ).json()
    c15 = sim15["decisiones"][0]
    r_cerca = client.post(
        "/api/decision",
        json={
            "lote_id": sim15["run_id"],
            "t_alerta_h": c15["t_alerta_h"],
            "t_decision_h": c15["t_alerta_h"],
            "accion_recomendada": c15["accion_recomendada"],
            "accion_tomada": c15["accion_recomendada"],
            "actor": "operador",
            "retardo_h": 0.0,
            "aceptada": False,
        },
        headers={"X-Sesion-DesvioLab": s1, "cf-connecting-ip": "203.0.113.21"},
    )
    assert r_cerca.status_code == 200
    d0 = r_cerca.json()["decisiones"][0]
    assert d0["actor"] == "supervisor"
    assert d0["escalado"] is True
    assert d0["motivo_escalamiento"] == "a_menos_de_10km_pamplona"
    assert d0["aceptada"] is True
    assert d0["accion_tomada"] == c15["accion_recomendada"]

    # 2. AG-H007: Idempotencia cuando servidor acota t_decision_h (> 5 s tolerancia)
    s2 = client.post("/api/sesiones", headers={"cf-connecting-ip": "203.0.113.22"}).json()["sesion_id"]
    sim7 = client.post(
        "/api/simular",
        json={"producto": "fresa", "escenario": "D3", "estrategia": "E3", "replica": 7, "semilla": 49},
        headers={"X-Sesion-DesvioLab": s2, "cf-connecting-ip": "203.0.113.22"},
    ).json()
    c7 = sim7["decisiones"][0]
    payload_idem = {
        "lote_id": sim7["run_id"],
        "t_alerta_h": c7["t_alerta_h"],
        "t_decision_h": c7["t_alerta_h"] + 1.5,
        "accion_recomendada": c7["accion_recomendada"],
        "accion_tomada": c7["accion_recomendada"],
        "actor": "operador",
        "retardo_h": 1.5,
        "aceptada": True,
    }
    ri1 = client.post(
        "/api/decision",
        json=payload_idem,
        headers={"X-Sesion-DesvioLab": s2, "cf-connecting-ip": "203.0.113.22"},
    )
    ri2 = client.post(
        "/api/decision",
        json=payload_idem,
        headers={"X-Sesion-DesvioLab": s2, "cf-connecting-ip": "203.0.113.22"},
    )
    assert ri1.status_code == 200
    assert ri2.status_code == 200
    assert ri2.json()["decisiones"] == ri1.json()["decisiones"]

    # 3. Concurrencia / doble clic sobre /api/decision
    s3 = client.post("/api/sesiones", headers={"cf-connecting-ip": "203.0.113.23"}).json()["sesion_id"]
    sim7b = client.post(
        "/api/simular",
        json={"producto": "fresa", "escenario": "D3", "estrategia": "E3", "replica": 7, "semilla": 49},
        headers={"X-Sesion-DesvioLab": s3, "cf-connecting-ip": "203.0.113.23"},
    ).json()
    c7b = sim7b["decisiones"][0]
    p_race = {
        "lote_id": sim7b["run_id"],
        "t_alerta_h": c7b["t_alerta_h"],
        "t_decision_h": c7b["t_alerta_h"],
        "accion_recomendada": c7b["accion_recomendada"],
        "accion_tomada": c7b["accion_recomendada"],
        "actor": "operador",
        "retardo_h": 0.0,
        "aceptada": True,
    }
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = [
            ex.submit(
                client.post,
                "/api/decision",
                json=p_race,
                headers={"X-Sesion-DesvioLab": s3, "cf-connecting-ip": "203.0.113.23"},
            )
            for _ in range(4)
        ]
        statuses = [f.result().status_code for f in futs]
    assert statuses == [200, 200, 200, 200]

    # 4. AG-H006: Eventos simultáneos post-decisión ocultos en ciclo_pendiente=0
    corr_cerca = simular(
        ConfigCorrida(producto="fresa", escenario="D3", estrategia="E3", replica=15, semilla=57)
    )
    ctx_cerca = construir_contexto_sala(
        corr_cerca, t_h=corr_cerca.decisiones[0].t_alerta_h, ciclo_pendiente=0
    )
    tipos_ev = {ev["tipo"] for ev in ctx_cerca["eventos"]}
    assert "llegada_pamplona" not in tipos_ev and "rechazo" not in tipos_ev and "escalamiento" not in tipos_ev
