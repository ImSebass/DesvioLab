"""Verificación de contratos JSON y validación de todos los ejemplos de docs/gestion/TABLERO.md §3.3 (T9, CLAUDE.md §8).

Criterio obligatorio:
- Ida y vuelta JSON (`a_json` -> `desde_json`) de todos los contratos de `sim_core/contracts.py`.
- Los fragmentos JSON de ejemplo de `docs/gestion/TABLERO.md` §3.3 validan sin error.
- `a_json` y `desde_json` rechazan `NaN`, `inf`, tipos incorrectos y campos extra.
"""

from __future__ import annotations

import math

import pytest

from sim_core.contracts import (
    CampanaConfianza,
    CeldaExperimento,
    ConfigCorrida,
    ContratoInvalido,
    DecisionOperador,
    EstadoAgente,
    Indicadores,
    MensajeTelemetria,
    PruebaEscenario,
    PuntoSerie,
    RecomendacionAgente,
    ResultadoCorrida,
    ResultadoExperimento,
    ResumenCorrida,
    ViajeConfianza,
    a_json,
    desde_dict,
    desde_json,
)
from sim_core.experiments import ejecutar_experimento
from sim_core.simulate import resumir_corrida, simular
from sim_core.telemetry import generar_telemetria
from sim_core.trust import simular_campana_confianza

# Ejemplos JSON literales de docs/gestion/TABLERO.md §3.3
EJEMPLOS_TABLERO: list[tuple[type, str]] = [
    (
        ConfigCorrida,
        """{"producto": "fresa", "escenario": "D3", "estrategia": "E3", "semilla": 42, "replica": 7,
         "dt_h": 0.25, "tf_h": 72.0, "usar_llm": false,
         "q0": null, "inicio_disrupcion_h": null, "duracion_disrupcion_h": null,
         "tau_h_h": null, "confianza_inicial": null, "error_reporte": null}""",
    ),
    (
        EstadoAgente,
        """{"lote_id": "fresa-D3-E3-r007", "t_h": 2.5, "producto": "fresa",
         "q": 0.990, "q_est": 0.0, "q_est_reporte": 0.842, "q_en_pamplona": 0.987,
         "x_km": 75.0, "distancia_a_pamplona_km": 5.0, "distancia_a_bucaramanga_km": 125.0,
         "c_actual": 0.0, "temp_c": 4.0, "k_h": 0.004,
         "reporte_via": {"cierre_reportado": true, "t_inicio_h": 2.0, "duracion_estimada_h": 38.5, "capacidad_reportada": 0.0},
         "q_d": 0.75, "q_min_e": 0.70, "q_min_d": 0.50, "alpha": 0.70, "v0_kmh": 30.0}""",
    ),
    (
        RecomendacionAgente,
        """{"accion": "continuar", "valor_esperado_continuar": 0.842, "valor_esperado_desviar": 0.691,
         "justificacion": "El cierre se estima en 38,5 h. Esperando, la fresa llegaría a Bucaramanga con 84 % de calidad (≥ 70 %), lo que vale 0,84 del lote frente a 0,69 si se vende en Pamplona al 70 % del precio. Recomiendo continuar y reevaluar cada hora.",
         "confianza_agente": 0.78, "fuente": "sustituto", "modelo": null, "cache_hit": false, "t_h": 2.5}""",
    ),
    (
        DecisionOperador,
        """{"lote_id": "fresa-D3-E3-r007", "t_alerta_h": 2.5, "t_decision_h": 3.6,
         "accion_recomendada": "continuar", "accion_tomada": "continuar", "actor": "operador",
         "retardo_h": 1.1, "escalado": false, "motivo_escalamiento": null, "confianza_operador": 0.5}""",
    ),
    (
        PuntoSerie,
        """{"t_h": 10.0, "x_km": 80.0, "y_km": 0.0, "inventario_kg": 1000.0, "entregado_kg": 0.0,
         "rescatado_kg": 0.0, "perdido_kg": 0.0, "s_e": 0.0, "s_r": 0.0, "q": 0.961, "q_est": 0.0,
         "c": 0.0, "temp_c": 4.0, "k_h": 0.004, "delta": 0, "phi": 0, "alerta": true, "valor_rel": 0.961}""",
    ),
    (
        Indicadores,
        """{"valor_recuperado_pct": 84.1, "desperdicio_pct": 0.0, "inventario_aprovechado_pct": 100.0,
         "perdida_calidad_pp": 15.9, "calidad_media": 0.841, "indice_resiliencia": 0.903,
         "destino_final": "bucaramanga", "hubo_desvio": false, "t_decision_h": 3.6,
         "desvio_innecesario": null, "acierto_recomendacion": true}""",
    ),
    (
        ResumenCorrida,
        """{"run_id": "fresa-D3-E3-r007", "producto": "fresa", "escenario": "D3", "estrategia": "E3",
         "replica": 7, "estado": "entregado", "valor_recuperado_pct": 84.1, "desperdicio_pct": 0.0,
         "indice_resiliencia": 0.903}""",
    ),
    (
        CeldaExperimento,
        """{"producto": "fresa", "escenario": "D3", "estrategia": "E2", "n": 30,
         "valor_recuperado_pct": {"media": 68.9, "de": 0.6, "ic95_inf": 68.7, "ic95_sup": 69.1, "mediana": 68.9},
         "desperdicio_pct": {"media": 0.0, "de": 0.0, "ic95_inf": 0.0, "ic95_sup": 0.0, "mediana": 0.0},
         "perdida_calidad_pp": {"media": 1.6, "de": 0.9, "ic95_inf": 1.3, "ic95_sup": 1.9, "mediana": 1.5},
         "indice_resiliencia": {"media": 0.69, "de": 0.01, "ic95_inf": 0.69, "ic95_sup": 0.70, "mediana": 0.69},
         "frac_entregado": 0.0, "frac_rescatado": 1.0, "frac_perdido": 0.0,
         "pct_desvios": 100.0, "pct_desvios_innecesarios": 100.0}""",
    ),
    (
        PruebaEscenario,
        """{"producto": "fresa", "escenario": "D3", "indicador": "valor_recuperado_pct",
         "friedman_chi2": 48.2, "friedman_p": 3.4e-11, "kendall_w": 0.80,
         "pares": [{"a": "E3", "b": "E2", "estadistico_w": 0.0, "p_ajustado_holm": 1.9e-6, "tamano_efecto_r": 0.87, "pct_gana_a": 93.3}]}""",
    ),
    (
        ViajeConfianza,
        """{"n": 12, "escenario": "D2", "confianza": 0.64, "accion_recomendada": "desviar", "aceptada": true, "acierto": true}""",
    ),
    (
        MensajeTelemetria,
        """{"lote_id": "fresa-D3-E3-r007", "t_h": 2.5, "x_km": 75.0, "lat": 7.402, "lon": -72.633,
         "temp_c": 4.0, "q": 0.990, "q_est": 0.0, "alerta": true, "humedad_pct": 91.0,
         "topico": "desviolab/lote/telemetria"}""",
    ),
]


@pytest.mark.parametrize("cls,texto_json", EJEMPLOS_TABLERO)
def test_ejemplos_json_tablero_validan_ida_y_vuelta(cls: type, texto_json: str) -> None:
    instancia = desde_json(cls, texto_json)
    serializado = a_json(instancia)
    reconstruido = desde_json(cls, serializado)
    assert reconstruido == instancia


def test_contratos_completos_producidos_por_simulador_validan_ida_y_vuelta() -> None:
    cfg = ConfigCorrida(producto="fresa", escenario="D3", estrategia="E3", semilla=42, replica=7)
    corrida = simular(cfg)
    assert desde_json(ResultadoCorrida, a_json(corrida)) == corrida

    resumen = resumir_corrida(corrida)
    assert desde_json(ResumenCorrida, a_json(resumen)) == resumen

    msgs = generar_telemetria(corrida)
    assert msgs
    assert desde_json(MensajeTelemetria, a_json(msgs[0])) == msgs[0]

    exp = ejecutar_experimento(producto="fresa", replicas=3, semilla_base=42)
    assert desde_json(ResultadoExperimento, a_json(exp)) == exp

    camp = simular_campana_confianza(producto="fresa", n_viajes=5, semilla=42)
    assert desde_json(CampanaConfianza, a_json(camp)) == camp


def test_rechazo_nan_inf_y_campos_desconocidos() -> None:
    cfg_nan = ConfigCorrida(dt_h=math.nan)
    with pytest.raises(ContratoInvalido):
        a_json(cfg_nan)

    cfg_inf = ConfigCorrida(tf_h=math.inf)
    with pytest.raises(ContratoInvalido):
        a_json(cfg_inf)

    with pytest.raises(ContratoInvalido):
        desde_dict(ConfigCorrida, {"producto": "mango"})

    with pytest.raises(ContratoInvalido):
        desde_dict(ConfigCorrida, {"producto": "fresa", "campo_inexistente": 123})
