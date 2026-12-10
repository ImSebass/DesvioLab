"""Pruebas HTTP de la API (sim_core/api.py) con TestClient.

T-02: identidad de corrida inequívoca (CLAUDE.md §5). T-09: los 10 endpoints, la cabecera de versión,
los 422/404 y el flujo simular → decisión → corrida reanudada (cobertura de api.py ≥ 85 %).
"""

from __future__ import annotations

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient

from sim_core import api as api_mod
from sim_core.api import GestorSimulacionAPI, create_app
from sim_core.contracts import CONTRACT_VERSION

# Reglas de decisión con los instantes declarados; el control temporal (rc.3) está en test_reloj_decisiones.py
pytestmark = pytest.mark.usefixtures("reloj_decisiones_cliente")


@pytest.fixture()
def cliente() -> TestClient:
    return TestClient(create_app(GestorSimulacionAPI(precalentar=False)))


def _sesion(cliente: TestClient) -> dict[str, str]:
    """DL-04: cabecera de una sesión interactiva emitida por el servidor."""
    respuesta = cliente.post("/api/sesiones")
    assert respuesta.status_code == 200
    return {"X-Sesion-DesvioLab": respuesta.json()["sesion_id"]}


def _config(**extra: object) -> dict[str, object]:
    base: dict[str, object] = {
        "producto": "fresa",
        "escenario": "D3",
        "estrategia": "E2",
        "semilla": 42,
        "replica": 0,
    }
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

    # Con la variable activa la petición pasa la barrera; E3 con usar_llm=True ejerce la ruta LLM sin red
    # (en entorno pruebas o sin clave degrada al sustituto).
    monkeypatch.setenv("DESVIOLAB_PERMITIR_LLM", "1")
    respuesta = cliente.post("/api/simular", json=_config(estrategia="E3", usar_llm=True))
    assert respuesta.status_code == 200
    assert respuesta.json()["config"]["usar_llm"] is True
    assert respuesta.json()["config"]["estrategia"] == "E3"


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

    plantilla = simular(
        ConfigCorrida(producto="fresa", escenario="D0", estrategia="E1", semilla=42, replica=0)
    )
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
    for extra in (
        {"error_reporte": 0.5},
        {"error_reporte": -0.5},
        {"inicio_disrupcion_h": 72.0},
        {"tau_h_h": 72.0},
    ):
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
    # DL-04: sin sesión, 401; con sesión, la corrida inexistente es 404
    assert cliente.post("/api/decision", json=decision).status_code == 401
    assert cliente.post("/api/decision", json=decision, headers=_sesion(cliente)).status_code == 404


def test_keyerror_interno_es_500(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    """Un KeyError de un error de programación ya no se disfraza de 404 y deja traceback en log (AG-H019)."""
    gestor = GestorSimulacionAPI(precalentar=False)

    def roto(_producto: str) -> None:
        raise KeyError("clave_interna")

    monkeypatch.setattr(gestor, "obtener_experimento", roto)
    cliente = TestClient(create_app(gestor), raise_server_exceptions=False)
    with caplog.at_level("ERROR", logger="sim_core.api"):
        assert cliente.get("/api/experimentos/fresa").status_code == 500
    assert any("KeyError" in r.exc_text for r in caplog.records if r.exc_text)


# --- T-12: decisiones secuenciales desde la Sala IA ---------------------------------------------


def test_decisiones_secuenciales(cliente: TestClient) -> None:
    cuerpo = _config(
        estrategia="E3",
        semilla=44,
        replica=2,
        q0=0.75,
        duracion_disrupcion_h=72.0,
        tf_h=200.0,
        confianza_inicial=0.0,
    )
    base = cliente.post("/api/simular", json=cuerpo).json()
    run_id = base["run_id"]
    sesion = _sesion(cliente)

    def humana(ciclo: dict[str, object], accion: str) -> dict[str, object]:
        t_alerta = float(ciclo["t_alerta_h"])  # type: ignore[arg-type]
        return {
            "lote_id": run_id,
            "t_alerta_h": t_alerta,
            "t_decision_h": t_alerta + 0.5,
            "accion_recomendada": ciclo["accion_recomendada"],
            "accion_tomada": accion,
            "actor": "operador",
            "retardo_h": 0.5,
        }

    d1 = humana(base["decisiones"][0], "continuar")
    paso1 = cliente.post("/api/decision", json=d1, headers=sesion)
    assert paso1.status_code == 200
    # La web muestra la segunda recomendación tras la primera decisión
    ciclo2 = paso1.json()["decisiones"][1]
    assert any(r["t_h"] == ciclo2["t_alerta_h"] for r in paso1.json()["recomendaciones"])

    d2 = humana(ciclo2, "continuar")
    paso2 = cliente.post("/api/decision", json=d2, headers=sesion).json()
    assert paso2["decisiones"][1]["accion_tomada"] == "continuar"
    # Repetir una decisión ya registrada es idempotente: 200 exacto y la corrida no cambia
    repetida = cliente.post("/api/decision", json=d2, headers=sesion)
    assert repetida.status_code == 200
    assert repetida.json() == paso2
    # DL-04 (H-01): la corrida global no cambia con las decisiones de una sesión
    assert cliente.get(f"/api/corridas/{paso2['run_id']}").json() == base

    d3 = humana(paso2["decisiones"][2], "desviar")
    final = cliente.post("/api/decision", json=d3, headers=sesion).json()
    assert final["estado"] == "rescatado"
    # Una decisión que no corresponde al siguiente ciclo → 422 y no se registra
    otra = {**d3, "t_alerta_h": 150.0, "t_decision_h": 150.5}
    assert cliente.post("/api/decision", json=otra, headers=sesion).status_code == 422
    assert cliente.post("/api/decision", json=d3, headers=sesion).json() == final
    # Re-simular la corrida con la sesión reinicia SOLO su lista de decisiones
    assert cliente.post("/api/simular", json=cuerpo, headers=sesion).json() == base
    assert cliente.post("/api/decision", json=d1, headers=sesion).status_code == 200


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


# --- T-09: cobertura de los endpoints ---

_ESTADO_AGENTE: dict[str, object] = {
    "lote_id": "fresa-D3-E3-r000",
    "t_h": 2.5,
    "producto": "fresa",
    "q": 0.99,
    "q_est": 0.0,
    "q_est_reporte": 0.842,
    "q_en_pamplona": 0.987,
    "x_km": 75.0,
    "distancia_a_pamplona_km": 5.0,
    "distancia_a_bucaramanga_km": 125.0,
    "c_actual": 0.0,
    "temp_c": 4.0,
    "k_h": 0.004,
    "reporte_via": {
        "cierre_reportado": True,
        "t_inicio_h": 2.0,
        "duracion_estimada_h": 36.5,
        "capacidad_reportada": 0.0,
    },
}


def test_salud_y_parametros(cliente: TestClient) -> None:
    salud = cliente.get("/api/salud")
    assert salud.status_code == 200
    assert salud.json() == {"ok": True, "version": CONTRACT_VERSION}
    assert salud.headers["X-Contract-Version"] == CONTRACT_VERSION
    params = cliente.get("/api/parametros").json()
    assert {p["producto"] for p in params} == {"fresa", "lechuga", "res", "pollo"}


def test_listar_corridas_con_filtros(cliente: TestClient) -> None:
    for est in ("E1", "E2"):
        cliente.post("/api/simular", json=_config(estrategia=est))
    cliente.post("/api/simular", json=_config(producto="pollo", escenario="D1"))
    todas = cliente.get("/api/corridas").json()
    assert len(todas) == 3
    solo_e1 = cliente.get("/api/corridas", params={"estrategia": "E1"}).json()
    assert [r["run_id"] for r in solo_e1] == ["fresa-D3-E1-r000"]
    assert len(cliente.get("/api/corridas", params={"producto": "pollo", "escenario": "D1"}).json()) == 1
    assert cliente.get("/api/corridas", params={"producto": "mango"}).status_code == 422


def test_experimentos_y_confianza_desde_exportados(cliente: TestClient) -> None:
    exp = cliente.get("/api/experimentos/fresa")
    assert exp.status_code == 200 and exp.json()["producto"] == "fresa"
    conf = cliente.get("/api/confianza/fresa")
    assert conf.status_code == 200 and conf.json()["producto"] == "fresa"
    assert cliente.get("/api/experimentos/mango").status_code == 422
    assert cliente.get("/api/confianza/mango").status_code == 422


def test_experimentos_y_confianza_sin_exportados_se_calculan(
    monkeypatch: pytest.MonkeyPatch, tmp_path: object
) -> None:
    """Sin JSON exportados, el gestor calcula y guarda en caché (una sola vez por producto)."""
    llamadas: list[str] = []
    gestor = GestorSimulacionAPI(precalentar=False)
    exp_real = gestor.obtener_experimento("fresa")
    conf_real = gestor.obtener_confianza("fresa")
    gestor = GestorSimulacionAPI(precalentar=False)
    monkeypatch.setattr(api_mod, "RUTA_DATA_WEB_DEFAULT", tmp_path)
    monkeypatch.setattr(
        api_mod, "ejecutar_experimento", lambda producto: llamadas.append(producto) or exp_real
    )
    monkeypatch.setattr(
        api_mod, "simular_campana_confianza", lambda producto: llamadas.append(producto) or conf_real
    )
    cliente = TestClient(create_app(gestor))
    for _ in range(2):
        assert cliente.get("/api/experimentos/fresa").status_code == 200
        assert cliente.get("/api/confianza/fresa").status_code == 200
    assert llamadas == ["fresa", "fresa"]


def test_producto_inexistente_en_el_gestor_es_404() -> None:
    gestor = GestorSimulacionAPI(precalentar=False)
    for metodo in (gestor.obtener_experimento, gestor.obtener_confianza):
        with pytest.raises(api_mod.RecursoNoEncontrado):
            metodo("mango")  # type: ignore[arg-type]


def test_recomendar_agente(cliente: TestClient) -> None:
    rec = cliente.post("/api/agente/recomendar", json=_ESTADO_AGENTE)
    assert rec.status_code == 200
    cuerpo = rec.json()
    assert cuerpo["accion"] in {"continuar", "desviar"}
    assert cuerpo["fuente"] == "sustituto"


@pytest.mark.parametrize(
    "extra", [{"producto": "mango"}, {"q": 1.5}, {"c_actual": -0.1}, {"q_est": None, "q": 2.0}]
)
def test_recomendar_agente_invalido_422(cliente: TestClient, extra: dict[str, object]) -> None:
    resp = cliente.post("/api/agente/recomendar", json={**_ESTADO_AGENTE, **extra})
    assert resp.status_code == 422
    assert "error" in resp.json()


def test_numero_fuera_de_rango_422(cliente: TestClient) -> None:
    """Un entero JSON enorme no se puede convertir a float: 422, no 500."""
    resp = cliente.post(
        "/api/simular",
        content='{"producto":"fresa","escenario":"D3","estrategia":"E2","semilla":42,'
        '"replica":0,"q0":1' + "0" * 400 + "}",
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 422


def test_cuerpo_no_json_422(cliente: TestClient) -> None:
    resp = cliente.post("/api/simular", content="no es json", headers={"Content-Type": "application/json"})
    assert resp.status_code == 422
    assert resp.headers["X-Contract-Version"] == CONTRACT_VERSION


def test_telemetria(cliente: TestClient) -> None:
    run_id = cliente.post("/api/simular", json=_config()).json()["run_id"]
    tel = cliente.get(f"/api/telemetria/{run_id}")
    assert tel.status_code == 200
    mensajes = tel.json()
    assert mensajes and all(m["lote_id"] == run_id for m in mensajes)
    assert cliente.get("/api/telemetria/no-existe").status_code == 404


def test_simular_decidir_y_reanudar(cliente: TestClient) -> None:
    """Flujo simular → decisión → corrida reanudada; repetir la decisión es idempotente (CLAUDE.md §6)."""
    corrida = cliente.post("/api/simular", json=_config(estrategia="E3")).json()
    simulada = corrida["decisiones"][0]
    rec = corrida["recomendaciones"][0]
    decision = {
        **simulada,
        "actor": "operador",
        "escalado": False,
        "motivo_escalamiento": None,
        "accion_tomada": rec["accion"],
        "t_decision_h": simulada["t_alerta_h"] + 0.5,
        "retardo_h": 0.5,
    }
    sesion = _sesion(cliente)
    primera = cliente.post("/api/decision", json=decision, headers=sesion)
    assert primera.status_code == 200
    reanudada = primera.json()
    assert reanudada["run_id"] == corrida["run_id"]
    assert reanudada["decisiones"][0]["actor"] == "operador"
    assert cliente.get(f"/api/corridas/{corrida['run_id']}").json() == corrida
    # Repetida: 200 exacto, misma corrida, sin re-simular (CLAUDE.md §6)
    repetida = cliente.post("/api/decision", json=decision, headers=sesion)
    assert repetida.status_code == 200
    assert repetida.json() == reanudada
    # Decisión que no corresponde a ningún ciclo: 422
    otra = {
        **decision,
        "t_alerta_h": decision["t_alerta_h"] + 5.0,
        "t_decision_h": decision["t_alerta_h"] + 5.5,
    }
    assert cliente.post("/api/decision", json=otra, headers=sesion).status_code == 422
    # Decisión para una corrida inexistente: 404
    inexistente = {**decision, "lote_id": "no-existe"}
    assert cliente.post("/api/decision", json=inexistente, headers=sesion).status_code == 404


def test_precalentado_y_app_del_modulo() -> None:
    """Precalentado: 4 productos × 5 escenarios × 4 estrategias en r000 más la referencia r007 (semilla 49)."""
    gestor = GestorSimulacionAPI()
    assert len(gestor.corridas) == 4 * 5 * 4 + 1
    assert gestor.obtener_corrida("fresa-D3-E3-r007").config.semilla == 49
    import importlib

    modulo = importlib.import_module("sim_core.api")
    modulo.__dict__.pop("app", None)
    app = modulo.app  # __getattr__ perezoso: crea la app una vez
    assert modulo.app is app
    with pytest.raises(AttributeError):
        _ = modulo.no_existe


# --- T-60: despliegue (web en GitHub Pages, API en un servidor gratuito) ---------------------------


def test_corrida_e2r_bajo_demanda(cliente: TestClient) -> None:
    """Un run_id canónico de E2R se simula bajo demanda, como los de E1–E3 (antes daba 404)."""
    respuesta = cliente.get("/api/corridas/fresa-D3-E2R-r005")
    assert respuesta.status_code == 200
    assert respuesta.json()["config"]["estrategia"] == "E2R"
    assert respuesta.json()["config"]["semilla"] == 47


def test_cors_origenes_desde_el_entorno(monkeypatch: pytest.MonkeyPatch) -> None:
    """DESVIOLAB_CORS_ORIGENES añade orígenes exactos; los valores inválidos o «*» se descartan."""
    monkeypatch.setenv(
        "DESVIOLAB_CORS_ORIGENES",
        " https://equipo.github.io/ ,*, ftp://x.org, https://a.test/ruta,http://b.test:8080",
    )
    origenes = api_mod.origenes_cors()
    assert origenes[:4] == list(api_mod.ORIGENES_LOCALES)
    assert origenes[4:] == ["https://equipo.github.io", "http://b.test:8080"]

    cliente = TestClient(create_app(GestorSimulacionAPI(precalentar=False)))
    permitido = cliente.get("/api/salud", headers={"Origin": "https://equipo.github.io"})
    assert permitido.headers["access-control-allow-origin"] == "https://equipo.github.io"
    assert "X-Contract-Version" in permitido.headers["access-control-expose-headers"]
    ajeno = cliente.get("/api/salud", headers={"Origin": "https://otro.github.io"})
    assert "access-control-allow-origin" not in ajeno.headers

    monkeypatch.delenv("DESVIOLAB_CORS_ORIGENES")
    assert api_mod.origenes_cors() == list(api_mod.ORIGENES_LOCALES)


@pytest.mark.parametrize(
    ("valor", "esperado"), [("200", 200), ("100", 100), ("99", 500), ("501", 500), ("abc", 500), ("", 500)]
)
def test_max_corridas_desde_el_entorno(monkeypatch: pytest.MonkeyPatch, valor: str, esperado: int) -> None:
    monkeypatch.setenv("DESVIOLAB_MAX_CORRIDAS", valor)
    assert api_mod.max_corridas_entorno() == esperado


def test_ag_h019_y_h021_bordes_cors_content_length_semilla_y_estado(
    cliente: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # CORS detrás de proxy excluye localhost si hay orígenes configurados
    monkeypatch.setenv("DESVIOLAB_CORS_ORIGENES", "https://equipo.github.io")
    monkeypatch.setenv("DESVIOLAB_CONFIAR_PROXY", "1")
    assert api_mod.origenes_cors() == ["https://equipo.github.io"]

    # Content-Length Unicode no ASCII (decodificado latin-1 por ASGI) → 413 controlado (sin 500)
    import asyncio

    app = create_app(GestorSimulacionAPI(precalentar=False))
    mensajes: list[dict[str, object]] = []

    async def recibir() -> dict[str, object]:
        return {"type": "http.request", "body": b"{}", "more_body": False}

    async def enviar(msg: dict[str, object]) -> None:
        mensajes.append(msg)

    asyncio.run(
        app(
            {
                "type": "http",
                "asgi": {"version": "3.0"},
                "http_version": "1.1",
                "method": "POST",
                "path": "/api/simular",
                "raw_path": b"/api/simular",
                "query_string": b"",
                "headers": [(b"content-type", b"application/json"), (b"content-length", b"\xb2")],
                "client": ("127.0.0.1", 50000),
                "server": ("testserver", 80),
                "scheme": "http",
            },
            recibir,
            enviar,
        )
    )
    assert mensajes[0]["status"] == 413

    # Semilla fuera de rango de 64 bits → 422
    assert cliente.post("/api/simular", json=_config(semilla=2**63)).status_code == 422

    # Cotas físicas en EstadoAgente → 422
    assert cliente.post("/api/agente/recomendar", json={**_ESTADO_AGENTE, "x_km": 999.0}).status_code == 422
    assert cliente.post("/api/agente/recomendar", json={**_ESTADO_AGENTE, "v0_kmh": 0.0}).status_code == 422
