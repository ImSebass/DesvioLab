"""Pruebas de reproducibilidad byte a byte y cobertura integral de módulos de sim_core (T10, CLAUDE.md §8).

Criterio obligatorio:
- Misma semilla => resultados idénticos byte a byte.
- Verificación sin llamadas externas de red para `agent_llm`, `agent_surrogate`, `trust`,
  `experiments`, `stats`, `telemetry`, `export` y `api`.
"""

from __future__ import annotations

from pathlib import Path

from sim_core.agent_llm import limpiar_cache_llm, recomendar_llm
from sim_core.contracts import (
    ConfigCorrida,
    DecisionOperador,
    EstadoAgente,
    ReporteVia,
    ResultadoCorrida,
    ResultadoExperimento,
    a_json,
    desde_json,
)
from sim_core.experiments import (
    analisis_sensibilidad,
    calibrar_llm_vs_sustituto,
    construir_estados_calibracion_estratificados,
)
from sim_core.export import exportar_datos_web
from sim_core.simulate import simular
from sim_core.stats import ajustar_lmm_escenario
from sim_core.trust import simular_campana_confianza


def test_reproducibilidad_byte_a_byte_corrida_y_campana() -> None:
    cfg1 = ConfigCorrida(producto="fresa", escenario="D3", estrategia="E3", semilla=12345, replica=4)
    cfg2 = ConfigCorrida(producto="fresa", escenario="D3", estrategia="E3", semilla=12345, replica=4)

    json_1 = a_json(simular(cfg1), sort_keys=True)
    json_2 = a_json(simular(cfg2), sort_keys=True)
    assert json_1.encode("utf-8") == json_2.encode("utf-8")

    camp_1 = a_json(simular_campana_confianza(producto="fresa", n_viajes=10, semilla=777), sort_keys=True)
    camp_2 = a_json(simular_campana_confianza(producto="fresa", n_viajes=10, semilla=777), sort_keys=True)
    assert camp_1.encode("utf-8") == camp_2.encode("utf-8")


def test_numeros_aleatorios_comunes_entre_estrategias() -> None:
    """En la misma réplica, E1, E2 y E3 reciben exactamente los mismos Q0, inicio y duración de disrupción."""
    corridas = [
        simular(ConfigCorrida(producto="fresa", escenario="D2", estrategia=est, semilla=100, replica=0))
        for est in ("E1", "E2", "E3")
    ]
    assert corridas[0].q0 == corridas[1].q0 == corridas[2].q0
    assert (
        corridas[0].inicio_disrupcion_h == corridas[1].inicio_disrupcion_h == corridas[2].inicio_disrupcion_h
    )
    assert (
        corridas[0].duracion_disrupcion_h
        == corridas[1].duracion_disrupcion_h
        == corridas[2].duracion_disrupcion_h
    )


def test_agente_llm_cache_reintento_y_fallback_sustituto(tmp_path: Path) -> None:
    limpiar_cache_llm()
    estado = EstadoAgente(
        lote_id="fresa-D3-E3-test",
        t_h=2.5,
        producto="fresa",
        q=0.99,
        q_est=0.0,
        q_est_reporte=0.842,
        q_en_pamplona=0.987,
        x_km=75.0,
        distancia_a_pamplona_km=5.0,
        distancia_a_bucaramanga_km=125.0,
        c_actual=0.0,
        temp_c=4.0,
        k_h=0.004,
        reporte_via=ReporteVia(True, 2.0, 38.5, 0.0),
    )

    # 1. Cliente que falla en el intento 1 con JSON inválido y acierta en el reintento 2
    llamadas = {"n": 0}

    def cliente_con_reintento(_sys: str, _usr: str, _mod: str, _seed: int) -> str:
        llamadas["n"] += 1
        if llamadas["n"] == 1:
            return "respuesta no json invalida"
        return (
            '{"accion": "continuar", "valor_esperado_continuar": 0.842, '
            '"valor_esperado_desviar": 0.691, '
            '"justificacion": "Conviene esperar la reapertura de la vía.", '
            '"confianza_agente": 0.82}'
        )

    rec1 = recomendar_llm(
        estado,
        semilla=42,
        cliente_llm=cliente_con_reintento,
        cliente_id="reintento",  # FIX13: la caché de un cliente inyectado exige su identidad
        directorio_logs=tmp_path,
    )
    assert llamadas["n"] == 2
    assert rec1.fuente == "llm"
    assert rec1.accion == "continuar"
    assert rec1.cache_hit is False

    # 2. Segunda llamada con el mismo EstadoAgente debe salir de caché sin invocar al cliente
    rec2 = recomendar_llm(
        estado,
        semilla=42,
        cliente_llm=cliente_con_reintento,
        cliente_id="reintento",  # FIX13: la caché de un cliente inyectado exige su identidad
        directorio_logs=tmp_path,
    )
    assert llamadas["n"] == 2
    assert rec2.cache_hit is True
    assert rec2.accion == "continuar"

    # 3. Si ambos intentos devuelven JSON inválido, cae al agente sustituto y registra en .jsonl
    limpiar_cache_llm()
    rec_fb = recomendar_llm(
        estado,
        semilla=42,
        cliente_llm=lambda *_: "{json_roto",
        directorio_logs=tmp_path,
    )
    assert rec_fb.fuente == "sustituto"
    assert rec_fb.accion == "continuar"
    assert (tmp_path / "interacciones.jsonl").exists()


def test_calibracion_sensibilidad_lmm_y_export(tmp_path: Path) -> None:
    cal = calibrar_llm_vs_sustituto(n_corridas=15, producto="fresa")
    assert cal["n_corridas"] == 15
    assert cal["acuerdo_pct"] >= 80.0
    assert cal["cumple_umbral_80_pct"] is True
    assert "kappa_cohen" in cal
    estratos = {c["estrato"] for c in cal["comparaciones"]}
    assert estratos == {"continuar_claro", "desviar_claro", "limite"}

    # Solicitud 4: calibrar_llm_vs_sustituto acepta lista explícita de EstadoAgente
    estados_explicitos = construir_estados_calibracion_estratificados("fresa")
    assert len(estados_explicitos) == 15
    cal_explicita = calibrar_llm_vs_sustituto(estados=estados_explicitos[:6], producto="fresa")
    assert cal_explicita["n_corridas"] == 6
    assert cal_explicita["acuerdo_pct"] == 100.0

    sens = analisis_sensibilidad(producto="fresa", replicas=2)
    for clave in (
        "Q_d",
        "Q_d_q0_reducido",
        "q0",
        "alpha",
        "tau_H",
        "tau_C",
        "C_0",
        "tau_W",
        "error_reporte",
        "dt",
    ):
        assert clave in sens and len(sens[clave]) >= 2
    assert all(fila["escenario"] == "D3" for fila in sens["Q_d"])

    lmm = ajustar_lmm_escenario(
        "D3",
        {
            "E1": [82.0, 83.5, 81.0, 84.0],
            "E2": [68.5, 69.0, 68.2, 68.8],
            "E3": [82.0, 83.5, 81.0, 84.0],
        },
    )
    assert lmm.convergio is True
    assert lmm.efecto_e2_vs_e1 < 0.0

    resumen_exp = exportar_datos_web(
        directorio_destino=tmp_path,
        productos=("fresa",),
        replicas=2,
        n_viajes_confianza=4,
    )
    assert resumen_exp["corridas_exportadas"] >= 15
    assert (tmp_path / "indice.json").exists()
    assert (tmp_path / "parametros.json").exists()
    assert (tmp_path / "experimentos" / "fresa.json").exists()
    assert (tmp_path / "confianza" / "fresa.json").exists()
    assert (tmp_path / "corridas" / "fresa-D3-E3-r007.json").exists()

    # Validar que los archivos exportados se deserializan contra contracts.py
    corrida_disco = desde_json(
        ResultadoCorrida,
        (tmp_path / "corridas" / "fresa-D3-E3-r007.json").read_text(encoding="utf-8"),
    )
    assert corrida_disco.run_id == "fresa-D3-E3-r007"
    exp_disco = desde_json(
        ResultadoExperimento,
        (tmp_path / "experimentos" / "fresa.json").read_text(encoding="utf-8"),
    )
    assert exp_disco.producto == "fresa"


def test_decision_interactiva_sala_ia() -> None:
    cfg = ConfigCorrida(
        producto="fresa",
        escenario="D3",
        estrategia="E3",
        semilla=42,
        replica=7,
        inicio_disrupcion_h=2.0,
        duracion_disrupcion_h=36.0,
    )
    corrida_base = simular(cfg)
    assert corrida_base.recomendaciones
    rec = corrida_base.recomendaciones[-1]
    t_alerta = rec.t_h or 2.0

    decision_humana = DecisionOperador(
        lote_id=corrida_base.run_id,
        t_alerta_h=t_alerta,
        t_decision_h=t_alerta + 0.5,
        accion_recomendada=rec.accion,
        accion_tomada="desviar",
        actor="operador",
        retardo_h=0.5,
        escalado=False,
        motivo_escalamiento=None,
        confianza_operador=0.5,
    )
    corrida_desviada = simular(cfg, decision_operador=decision_humana)
    assert corrida_desviada.indicadores.hubo_desvio is True
    assert corrida_desviada.indicadores.destino_final == "pamplona"


def test_gestor_simulacion_api() -> None:
    from sim_core.api import GestorSimulacionAPI, create_app

    gestor = GestorSimulacionAPI(precalentar=False)
    assert len(gestor.parametros) == 4

    cfg = ConfigCorrida(
        producto="fresa", escenario="D3", estrategia="E3", semilla=49, replica=7
    )  # T-02: semilla canónica 42 + 7
    corrida = gestor.ejecutar_simulacion(cfg)
    assert corrida.run_id == "fresa-D3-E3-r007"
    assert gestor.obtener_corrida("fresa-D3-E3-r007").run_id == "fresa-D3-E3-r007"
    assert len(gestor.listar_corridas(producto="fresa")) == 1
    assert len(gestor.obtener_telemetria("fresa-D3-E3-r007")) == len(corrida.serie)

    app = create_app(gestor=gestor)
    rutas = {getattr(r, "path", "") for r in app.routes}
    for esperada in (
        "/api/salud",
        "/api/parametros",
        "/api/simular",
        "/api/corridas",
        "/api/corridas/{run_id}",
        "/api/experimentos/{producto}",
        "/api/confianza/{producto}",
        "/api/agente/recomendar",
        "/api/decision",
        "/api/telemetria/{run_id}",
    ):
        assert esperada in rutas


def test_e3_actualiza_recomendacion_pendiente_y_reinvoca_con_q0_reducido() -> None:
    """Solicitud 2: fresa D3 E3, semilla 42, r=0, q0=0.75, duracion_disrupcion_h=36, tf_h=200.

    En t=0 se activa alerta por q0=0.75 (Q_est=0.73 < Q_d=0.75) antes de que inicie el bloqueo D3.
    Cuando inicia el bloqueo D3 durante tau_H (o en las reevaluaciones horarias con delta=0),
    el agente actualiza la recomendación a 'desviar', rescatando el lote en Pamplona sin desperdicio.
    """
    cfg = ConfigCorrida(
        producto="fresa",
        escenario="D3",
        estrategia="E3",
        semilla=42,
        replica=0,
        q0=0.75,
        duracion_disrupcion_h=36.0,
        tf_h=200.0,
    )
    res = simular(cfg)
    assert res.estado == "rescatado"
    assert res.indicadores.destino_final == "pamplona"
    assert res.indicadores.hubo_desvio is True
    assert res.indicadores.desperdicio_pct == 0.0
    assert res.indicadores.valor_recuperado_pct > 65.0
    assert res.recomendaciones[-1].accion == "desviar"

    # Caso donde la primera decisión ('continuar') ocurre antes del inicio de la disrupción (tau_h=0.5 < inicio=1.8)
    # y la reevaluación horaria posterior detecta el bloqueo y desvía
    cfg_reeval = ConfigCorrida(
        producto="fresa",
        escenario="D3",
        estrategia="E3",
        semilla=42,
        replica=0,
        q0=0.75,
        inicio_disrupcion_h=1.8,
        duracion_disrupcion_h=36.0,
        tau_h_h=0.5,
        confianza_inicial=1.0,
        tf_h=200.0,
    )
    res_reeval = simular(cfg_reeval)
    assert len(res_reeval.recomendaciones) >= 2
    assert res_reeval.recomendaciones[0].accion == "continuar"
    assert res_reeval.recomendaciones[-1].accion == "desviar"
    assert res_reeval.indicadores.hubo_desvio is True
    assert res_reeval.indicadores.desperdicio_pct == 0.0


def test_semantica_rechazo_operador_contraria_vs_statu_quo() -> None:
    """Solicitud 3: parametrización de rechazo='contraria' vs rechazo='statu_quo' en simular()."""
    # Con confianza_inicial=0.0, el operador rechaza siempre la recomendación del agente.
    # En D3 con q0=1.0 y duracion=36 h, el agente recomienda 'continuar' (y con inicio=3.0 h, X=90 km > 80 km
    # y tau_h=1.0 <= 2.0 h, decide el operador sin escalamiento).
    cfg_cont = ConfigCorrida(
        producto="fresa",
        escenario="D3",
        estrategia="E3",
        semilla=42,
        replica=0,
        q0=1.0,
        inicio_disrupcion_h=3.0,
        duracion_disrupcion_h=36.0,
        tau_h_h=1.0,
        confianza_inicial=0.0,
    )
    res_contraria = simular(cfg_cont, rechazo="contraria")
    res_statu_quo = simular(cfg_cont, rechazo="statu_quo")

    assert res_contraria.recomendaciones[-1].accion == "continuar"
    # En 'contraria', rechazar 'continuar' implica tomar la acción opuesta ('desviar')
    assert res_contraria.decisiones[-1].accion_tomada == "desviar"
    assert res_contraria.indicadores.hubo_desvio is True

    # En 'statu_quo', rechazar mantiene el destino original ('continuar', delta = 0)
    assert res_statu_quo.decisiones[-1].accion_tomada == "continuar"
    assert res_statu_quo.indicadores.hubo_desvio is False


def test_r007_usa_semilla_base_mas_replica(tmp_path: Path) -> None:
    """T-02: la corrida ilustrativa r007 usa la semilla 42 + 7 y su run_id es canónico."""
    import json

    from sim_core.export import RUN_ID_REFERENCIA, config_corrida_referencia, exportar_corrida_referencia

    cfg = config_corrida_referencia()
    assert cfg.semilla == 49 and cfg.replica == 7
    (tmp_path / "indice.json").write_text(
        json.dumps({"version": "1.0.0", "corridas": [{"run_id": RUN_ID_REFERENCIA, "replica": 7}]}),
        encoding="utf-8",
    )
    run_id = exportar_corrida_referencia(tmp_path)
    assert run_id == RUN_ID_REFERENCIA
    datos = json.loads((tmp_path / "corridas" / f"{run_id}.json").read_text(encoding="utf-8"))
    assert datos["config"]["semilla"] == 49
    assert (tmp_path / "telemetria" / f"{run_id}.json").exists()
    filas = json.loads((tmp_path / "indice.json").read_text(encoding="utf-8"))["corridas"]
    assert [f["run_id"] for f in filas].count(run_id) == 1
    assert filas[0]["valor_recuperado_pct"] >= 0.0


def test_formato_run_id_con_sufijos() -> None:
    """T-02: sufijos -s{semilla} y -x{hash8} (CLAUDE.md §5)."""
    from sim_core.simulate import construir_run_id

    base = {"producto": "fresa", "escenario": "D3", "estrategia": "E3"}
    assert construir_run_id(ConfigCorrida(**base, semilla=42, replica=0)) == "fresa-D3-E3-r000"
    assert construir_run_id(ConfigCorrida(**base, semilla=49, replica=7)) == "fresa-D3-E3-r007"
    assert construir_run_id(ConfigCorrida(**base, semilla=42, replica=7)) == "fresa-D3-E3-r007-s42"
    con_q0 = construir_run_id(ConfigCorrida(**base, semilla=42, replica=0, q0=0.75))
    assert con_q0.startswith("fresa-D3-E3-r000-x") and len(con_q0.split("-x")[1]) == 8
    # Sobrescribir con el valor por defecto de dt_h/tf_h no cambia el id; con otro valor, sí
    assert construir_run_id(ConfigCorrida(**base, semilla=42, replica=0, tf_h=72.0)) == "fresa-D3-E3-r000"
    assert construir_run_id(ConfigCorrida(**base, semilla=42, replica=0, tf_h=200.0)) != "fresa-D3-E3-r000"
    # El hash es determinista y distingue valores
    assert con_q0 == construir_run_id(ConfigCorrida(**base, semilla=42, replica=0, q0=0.75))
    assert con_q0 != construir_run_id(ConfigCorrida(**base, semilla=42, replica=0, q0=0.76))


def test_metadatos_registran_versiones_de_las_librerias() -> None:
    """T-15: metadatos.json lleva las versiones de Python y de las librerías numéricas."""
    import platform
    from importlib.metadata import version

    from sim_core.export import LIBRERIAS_REGISTRADAS, versiones_entorno

    v = versiones_entorno()
    assert v["python"] == platform.python_version()
    assert set(LIBRERIAS_REGISTRADAS) >= {"numpy", "scipy", "pandas", "statsmodels"}
    for nombre in LIBRERIAS_REGISTRADAS:
        assert v[nombre] == version(nombre)


def test_lock_fija_las_dependencias_de_pyproject() -> None:
    """T-15: cada dependencia de pyproject (base y extras) tiene versión fija en requirements.lock."""
    import re
    import tomllib
    from pathlib import Path

    raiz = Path(__file__).resolve().parents[1]
    proyecto = tomllib.loads((raiz / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    deps = list(proyecto["dependencies"]) + [
        d for ext in proyecto["optional-dependencies"].values() for d in ext
    ]
    fijadas = {
        re.split(r"==", linea)[0].strip().lower().replace("_", "-")
        for linea in (raiz / "requirements.lock").read_text(encoding="utf-8").splitlines()
        if "==" in linea and not linea.startswith("#")
    }
    for dep in deps:
        nombre = re.match(r"[A-Za-z0-9_.-]+", dep).group(0).lower().replace("_", "-")  # type: ignore[union-attr]
        assert nombre in fijadas, f"{nombre} no está fijada en requirements.lock"
