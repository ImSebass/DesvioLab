"""Pruebas de condiciones extremas (T4, CLAUDE.md §8).

Criterio obligatorio:
- c = 0 no lanza error ni NaN.
- Q_est = 0 en E2 ante bloqueo total (c = 0) y E2 desvía de inmediato.
- Temperatura alta => phi = 1 (lote rechazado / perdido).
"""

from __future__ import annotations

import math

from sim_core.contracts import ConfigCorrida, a_json
from sim_core.disruptions import PerfilDisrupcion
from sim_core.integrator import integrar_corrida
from sim_core.params import PRODUCTOS, ParametrosEscenario
from sim_core.simulate import simular
from sim_core.strategies import ControladorEstrategia


def test_bloqueo_total_c_cero_sin_nan_y_q_est_cero_en_e2() -> None:
    cfg = ConfigCorrida(
        producto="fresa",
        escenario="D3",
        estrategia="E2",
        semilla=42,
        q0=1.0,
        inicio_disrupcion_h=2.0,
        duracion_disrupcion_h=36.0,
    )
    res = simular(cfg)

    # Validar que a_json no encuentra ningún NaN ni inf
    payload = a_json(res)
    assert "NaN" not in payload
    assert "Infinity" not in payload

    # En t = 2,0 h inicia el bloqueo c = 0 => Q_est cae a 0,0 y E2 desvía en ese mismo instante
    assert res.indicadores.hubo_desvio is True
    assert res.indicadores.t_decision_h is not None
    assert math.isclose(res.indicadores.t_decision_h, 2.0, abs_tol=1e-5)

    puntos_t2 = [p for p in res.serie if math.isclose(p.t_h, 2.0, abs_tol=1e-5)]
    assert puntos_t2
    assert puntos_t2[0].c == 0.0
    assert puntos_t2[0].q_est == 0.0
    assert puntos_t2[0].delta == 1


def test_temperatura_extrema_alta_activa_phi_rechazo() -> None:
    esc_calor_extremo = ParametrosEscenario(
        id="D4",
        nombre="Falla térmica extrema (45 °C)",
        c_disrupcion=1.0,
        temp_disrupcion_c=45.0,
        duracion_nominal_h=24.0,
        tiene_disrupcion=True,
        es_falla_frio=True,
        cierre_vial_reportado=False,
    )
    perfil = PerfilDisrupcion(
        escenario=esc_calor_extremo,
        inicio_h=0.0,
        duracion_h=24.0,
        error_reporte=0.0,
    )
    ctrl = ControladorEstrategia(
        lote_id="test-calor-extremo",
        producto="pollo",
        estrategia="E1",
        semilla=42,
        tau_h_operador=1.0,
        confianza_operador=0.5,
        u_aceptacion_operador=0.2,
    )
    res = integrar_corrida(
        producto=PRODUCTOS["pollo"],
        perfil=perfil,
        estrategia_ctrl=ctrl,
        q0=0.95,
    )
    assert res.latches.phi == 1
    assert any(ev.tipo == "rechazo" for ev in res.eventos)
    assert res.serie[-1].phi == 1
    assert res.serie[-1].perdido_kg > 990.0


def test_bloqueo_permanente_e1_detenido_sin_error() -> None:
    cfg = ConfigCorrida(
        producto="fresa",
        escenario="D3",
        estrategia="E1",
        semilla=42,
        inicio_disrupcion_h=1.0,
        duracion_disrupcion_h=100.0,
    )
    res = simular(cfg)
    assert res.estado == "detenido"
    assert res.indicadores.destino_final == "en_transito"
    assert math.isclose(res.serie[-1].x_km, 80.0, abs_tol=1e-4)


def test_q0_exacto_en_q_min_d_no_rechaza_en_t_cero() -> None:
    """AG-H017: con q0 == Q_MIN_D (0.50 exacto), en t=0 se cumple Q < Q_min,D == False y no rechaza en t=0."""
    res = simular(ConfigCorrida(producto="fresa", escenario="D0", estrategia="E1", semilla=42, q0=0.50))
    assert res.serie[0].phi == 0
    rechazos = [ev for ev in res.eventos if ev.tipo == "rechazo"]
    assert rechazos and rechazos[0].t_h > 0.0
