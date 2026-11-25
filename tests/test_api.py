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


def test_colision_de_hash_no_sobrescribe(cliente: TestClient) -> None:
    """FIX02 (Codex lote 2, T-02): dos Q0 válidos con el mismo -x{hash8}; la segunda no pisa la primera."""
    from sim_core.contracts import ConfigCorrida
    from sim_core.simulate import construir_run_id

    base = {"producto": "fresa", "escenario": "D3", "estrategia": "E3", "semilla": 42, "replica": 0}
    # Colisión real de los 32 bits del sufijo (CLAUDE.md §5): las sobrescrituras difieren, el id no
    id_a = construir_run_id(ConfigCorrida(**base, q0=0.541207))  # type: ignore[arg-type]
    id_b = construir_run_id(ConfigCorrida(**base, q0=0.6089))  # type: ignore[arg-type]
    assert id_a == id_b == "fresa-D3-E3-r000-xfedc4d06"

    primera = cliente.post("/api/simular", json={**base, "q0": 0.541207})
    assert primera.status_code == 200
    segunda = cliente.post("/api/simular", json={**base, "q0": 0.6089})
    assert segunda.status_code == 409
    assert "colisión" in segunda.json()["error"]
    assert segunda.headers["X-Contract-Version"]
    recuperada = cliente.get(f"/api/corridas/{id_a}").json()
    assert recuperada["config"]["q0"] == 0.541207

    # Repetir la MISMA configuración sigue siendo válido (no es una colisión)
    assert cliente.post("/api/simular", json={**base, "q0": 0.541207}).status_code == 200


def test_corrida_bajo_demanda_usa_semilla_canonica(cliente: TestClient) -> None:
    r007 = cliente.get("/api/corridas/fresa-D3-E3-r007")
    assert r007.status_code == 200
    assert r007.json()["config"]["semilla"] == 49


# --- T-07: endurecer la API -------------------------------------------------------------------


def test_usar_llm_bloqueado(cliente: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """usar_llm=true → 422 salvo con DESVIOLAB_PERMITIR_LLM=1 (sin llamar nunca al LLM real)."""
    monkeypatch.delenv("DESVIOLAB_PERMITIR_LLM", raising=False)
    respuesta = cliente.post("/api/simular", json=_config(usar_llm=True))
    assert respuesta.status_code == 422
    assert "DESVIOLAB_PERMITIR_LLM" in respuesta.json()["error"]

    monkeypatch.setenv("DESVIOLAB_PERMITIR_LLM", "0")
    assert cliente.post("/api/simular", json=_config(usar_llm=True)).status_code == 422

    # Con la variable activa la petición pasa la barrera; E2 no invoca al agente, así que no hay red.
    monkeypatch.setenv("DESVIOLAB_PERMITIR_LLM", "1")
    respuesta = cliente.post("/api/simular", json=_config(usar_llm=True))
    assert respuesta.status_code == 200
    assert respuesta.json()["config"]["usar_llm"] is True


def test_limite_corridas(monkeypatch: pytest.MonkeyPatch) -> None:
    """La memoria del gestor no supera el límite tras 1 000 GET distintos (LRU).

    `simular` se sustituye por una copia de una corrida real con el run_id de la config pedida:
    la prueba mide el almacén, no el integrador (que ya cubren las demás pruebas).
    """
    import dataclasses

    from sim_core import api
    from sim_core.api import MAX_CORRIDAS_MEMORIA
    from sim_core.contracts import ConfigCorrida
    from sim_core.simulate import construir_run_id, simular

    plantilla = simular(ConfigCorrida(producto="fresa", escenario="D0", estrategia="E1", semilla=42, replica=0))
    monkeypatch.setattr(
        api,
        "simular",
        lambda cfg, **_: dataclasses.replace(plantilla, run_id=construir_run_id(cfg), config=cfg),
    )

    gestor = GestorSimulacionAPI(precalentar=False, max_corridas=20)
    cliente = TestClient(create_app(gestor))
    for r in range(1000):
        assert cliente.get(f"/api/corridas/fresa-D0-E1-r{r:03d}").status_code == 200
        assert len(gestor.corridas) <= 20
    assert len(gestor.corridas) == 20
    assert "fresa-D0-E1-r999" in gestor.corridas and "fresa-D0-E1-r000" not in gestor.corridas
    assert MAX_CORRIDAS_MEMORIA == 500
    assert GestorSimulacionAPI(precalentar=False).max_corridas == MAX_CORRIDAS_MEMORIA

    # Réplica fuera del límite (con el simulador real): 404 por GET y 422 por POST
    monkeypatch.undo()
    assert cliente.get("/api/corridas/fresa-D0-E1-r10000").status_code == 404
    assert cliente.post("/api/simular", json=_config(replica=10000)).status_code == 422


def test_lru_conserva_las_usadas_recientemente() -> None:
    gestor = GestorSimulacionAPI(precalentar=False, max_corridas=3)
    for r in range(3):
        gestor.obtener_corrida(f"fresa-D0-E1-r{r:03d}")
    gestor.obtener_corrida("fresa-D0-E1-r000")  # se usa de nuevo: pasa a ser la más reciente
    gestor.obtener_corrida("fresa-D0-E1-r003")
    assert list(gestor.corridas) == ["fresa-D0-E1-r002", "fresa-D0-E1-r000", "fresa-D0-E1-r003"]


@pytest.mark.parametrize(
    "extra",
    [
        {"error_reporte": 0.6},
        {"error_reporte": -0.51},
        {"inicio_disrupcion_h": 80.0},
        {"tau_h_h": 73.0},
        {"tf_h": 10.0, "inicio_disrupcion_h": 11.0},
    ],
)
def test_error_reporte_fuera_de_rango_422(cliente: TestClient, extra: dict[str, object]) -> None:
    respuesta = cliente.post("/api/simular", json=_config(**extra))
    assert respuesta.status_code == 422
    assert "error" in respuesta.json()


def test_valores_limite_validos(cliente: TestClient) -> None:
    for extra in ({"error_reporte": 0.5}, {"error_reporte": -0.5}, {"inicio_disrupcion_h": 72.0}, {"tau_h_h": 72.0}):
        assert cliente.post("/api/simular", json=_config(**extra)).status_code == 200


def test_recurso_inexistente_404(cliente: TestClient) -> None:
    assert cliente.get("/api/corridas/no-existe").status_code == 404
    assert cliente.get("/api/telemetria/no-existe").status_code == 404
    decision = {
        "lote_id": "no-existe",
        "t_alerta_h": 1.0,
        "t_decision_h": 2.0,
        "accion_recomendada": "continuar",
        "accion_tomada": "continuar",
        "actor": "operador",
        "retardo_h": 1.0,
    }
    assert cliente.post("/api/decision", json=decision).status_code == 404


def test_keyerror_interno_es_500(monkeypatch: pytest.MonkeyPatch) -> None:
    """Un KeyError de un error de programación ya no se disfraza de 404."""
    gestor = GestorSimulacionAPI(precalentar=False)

    def roto(_producto: str) -> None:
        raise KeyError("clave_interna")

    monkeypatch.setattr(gestor, "obtener_experimento", roto)
    cliente = TestClient(create_app(gestor), raise_server_exceptions=False)
    assert cliente.get("/api/experimentos/fresa").status_code == 500


# --- T-12: decisiones secuenciales desde la Sala IA ---------------------------------------------


def test_decisiones_secuenciales(cliente: TestClient) -> None:
    cuerpo = _config(
        estrategia="E3", semilla=44, replica=2, q0=0.75, duracion_disrupcion_h=72.0, tf_h=200.0, confianza_inicial=0.0
    )
    base = cliente.post("/api/simular", json=cuerpo).json()
    run_id = base["run_id"]

    def humana(ciclo: dict[str, object], accion: str) -> dict[str, object]:
        t_alerta = float(ciclo["t_alerta_h"])  # type: ignore[arg-type]
        return {
            "lote_id": run_id, "t_alerta_h": t_alerta, "t_decision_h": t_alerta + 0.5,
            "accion_recomendada": ciclo["accion_recomendada"], "accion_tomada": accion,
            "actor": "operador", "retardo_h": 0.5,
        }

    d1 = humana(base["decisiones"][0], "continuar")
    paso1 = cliente.post("/api/decision", json=d1)
    assert paso1.status_code == 200
    # La web muestra la segunda recomendación tras la primera decisión
    ciclo2 = paso1.json()["decisiones"][1]
    assert any(r["t_h"] == ciclo2["t_alerta_h"] for r in paso1.json()["recomendaciones"])

    d2 = humana(ciclo2, "continuar")
    paso2 = cliente.post("/api/decision", json=d2).json()
    assert paso2["decisiones"][1]["accion_tomada"] == "continuar"
    # Repetir una decisión ya registrada es idempotente
    assert cliente.post("/api/decision", json=d2).json() == paso2

    d3 = humana(paso2["decisiones"][2], "desviar")
    final = cliente.post("/api/decision", json=d3).json()
    assert final["estado"] == "rescatado"
    assert cliente.get(f"/api/corridas/{run_id}").json() == final
    # Una decisión que no corresponde al siguiente ciclo → 422 y no se registra
    assert cliente.post("/api/decision", json={**d3, "t_alerta_h": 150.0, "t_decision_h": 150.5}).status_code == 422
    assert cliente.get(f"/api/corridas/{run_id}").json() == final
    # Re-simular la corrida reinicia la lista de decisiones
    assert cliente.post("/api/simular", json=cuerpo).json() == base
    assert cliente.post("/api/decision", json=d1).status_code == 200


def test_error_interno_lleva_cabecera_de_version(monkeypatch: pytest.MonkeyPatch) -> None:
    """T-17: un 500 del simulador es JSON y lleva X-Contract-Version (la web no cae a los exportados)."""
    gestor = GestorSimulacionAPI(precalentar=False)

    def roto(_producto: str) -> None:
        raise RuntimeError("fallo interno simulado")

    monkeypatch.setattr(gestor, "obtener_confianza", roto)
    respuesta = TestClient(create_app(gestor), raise_server_exceptions=False).get("/api/confianza/fresa")
    assert respuesta.status_code == 500
    assert respuesta.json() == {"error": "Error interno del simulador"}
    assert respuesta.headers["X-Contract-Version"]
