"""Pruebas HTTP de la API (sim_core/api.py) con TestClient.

T-02: identidad de corrida inequívoca (CLAUDE.md §5). T-09 ampliará este archivo.
"""

from __future__ import annotations

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient

from sim_core.api import GestorSimulacionAPI, create_app


@pytest.fixture()
def cliente() -> TestClient:
    return TestClient(create_app(GestorSimulacionAPI(precalentar=False)))


def _config(**extra: object) -> dict[str, object]:
    base: dict[str, object] = {"producto": "fresa", "escenario": "D3", "estrategia": "E2", "semilla": 42, "replica": 0}
    base.update(extra)
    return base


def test_run_id_no_colisiona(cliente: TestClient) -> None:
    """Misma réplica con distinta semilla o con sobrescrituras: run_id distintos y recuperables."""
    canonica = cliente.post("/api/simular", json=_config()).json()
    otra_semilla = cliente.post("/api/simular", json=_config(semilla=99)).json()
    a_medida = cliente.post("/api/simular", json=_config(q0=0.75)).json()

    assert canonica["run_id"] == "fresa-D3-E2-r000"
    assert otra_semilla["run_id"] == "fresa-D3-E2-r000-s99"
    assert a_medida["run_id"].startswith("fresa-D3-E2-r000-x")
    assert len({canonica["run_id"], otra_semilla["run_id"], a_medida["run_id"]}) == 3

    for corrida in (canonica, otra_semilla, a_medida):
        recuperada = cliente.get(f"/api/corridas/{corrida['run_id']}")
        assert recuperada.status_code == 200
        assert recuperada.json()["config"] == corrida["config"]

    # La corrida canónica no fue pisada por las corridas a medida
    assert cliente.get("/api/corridas/fresa-D3-E2-r000").json()["config"]["q0"] is None
    assert cliente.get("/api/corridas/fresa-D3-E2-r000").json()["config"]["semilla"] == 42


def test_corrida_bajo_demanda_usa_semilla_canonica(cliente: TestClient) -> None:
    r007 = cliente.get("/api/corridas/fresa-D3-E3-r007")
    assert r007.status_code == 200
    assert r007.json()["config"]["semilla"] == 49
