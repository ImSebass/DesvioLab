"""Verificación del regreso a Pamplona cuando el desvío ocurre tras pasar el km 80 (T8, CLAUDE.md §3.3 y §8).

Criterio obligatorio:
  Si se desvía con X > L_P (80 km), el camión congela X(t_delta) y regresa hacia Pamplona
  a velocidad nominal v0 = 30 km/h por la vía ya recorrida, sin verse afectado por c(t),
  llegando a Pamplona cuando Y(t) alcanza |X(t_delta) - L_P|.
"""

from __future__ import annotations

import math

from sim_core.contracts import ConfigCorrida
from sim_core.params import L_P_KM, V0_KMH
from sim_core.simulate import simular


def test_regreso_a_velocidad_v0_sin_efecto_de_c_tras_pasar_pamplona() -> None:
    # A t = 3,5 h sin disrupción previa, el camión está en X = 30 * 3,5 = 105 km (> 80 km).
    # En ese instante inicia un bloqueo vial total D3 (c = 0).
    # E2 detecta Q_est = 0 < Q_d en t = 3,5 h (X = 105 km) y desvía de inmediato.
    # Distancia de regreso a Pamplona: |105 - 80| = 25 km.
    # Tiempo de regreso a velocidad nominal v0 = 30 km/h (pese a c = 0): 25 / 30 = 0,833333 h.
    # Llegada esperada a Pamplona: t = 3,5 + 25/30 = 4,333333 h.
    t_disrupcion = 3.5
    cfg = ConfigCorrida(
        producto="fresa",
        escenario="D3",
        estrategia="E2",
        semilla=42,
        q0=1.0,
        inicio_disrupcion_h=t_disrupcion,
        duracion_disrupcion_h=36.0,
    )
    res = simular(cfg)

    x_desvio_esperado = V0_KMH * t_disrupcion  # 105,0 km
    dist_regreso = abs(x_desvio_esperado - L_P_KM)  # 25,0 km
    t_llegada_esperado = t_disrupcion + (dist_regreso / V0_KMH)

    assert res.indicadores.hubo_desvio is True
    assert res.indicadores.destino_final == "pamplona"
    assert res.estado == "rescatado"
    assert res.indicadores.t_decision_h is not None
    assert math.isclose(res.indicadores.t_decision_h, t_disrupcion, abs_tol=1e-5)

    ev_llegada = [ev for ev in res.eventos if ev.tipo == "llegada_pamplona"]
    assert len(ev_llegada) == 1
    assert math.isclose(ev_llegada[0].t_h, t_llegada_esperado, abs_tol=1e-4)

    # Verificar que X permanece congelado en 105 km tras t = 3,5 h y que Y avanza a v0 = 30 km/h
    # incluso mientras c(t) == 0.0
    for p in res.serie:
        if p.t_h >= t_disrupcion + 1e-6:
            assert p.delta == 1
            assert math.isclose(p.x_km, x_desvio_esperado, abs_tol=1e-4)
        if t_disrupcion < p.t_h < t_llegada_esperado:
            assert p.c == 0.0
            y_esperado = V0_KMH * (p.t_h - t_disrupcion)
            assert math.isclose(p.y_km, y_esperado, abs_tol=1e-3)
        if p.t_h >= t_llegada_esperado + 1e-5:
            assert math.isclose(p.y_km, dist_regreso, abs_tol=1e-4)
