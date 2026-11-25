"""Verificación de la vida útil a 4 °C frente a la literatura de CLAUDE.md §4 (T5).

Criterio obligatorio:
  t(Q = 0,5) a 4 °C = vida útil de la tabla §4 (±1 %).
"""

from __future__ import annotations

import math

import pytest

from sim_core.contracts import ProductoId
from sim_core.disruptions import construir_perfil_escenario
from sim_core.integrator import localizar_evento_biseccion, paso_rk4
from sim_core.model import IDX_Q, Latches, estado_inicial, vida_util_horas
from sim_core.params import PRODUCTOS

# Tabla §4: (producto_id, t_Q50_horas, vida_util_4c_dias)
VIDA_UTIL_TABLA: list[tuple[ProductoId, float, float]] = [
    ("fresa", 173.3, 7.2),
    ("lechuga", 498.7, 20.8),
    ("res", 213.3, 8.9),
    ("pollo", 138.9, 5.8),
]


@pytest.mark.parametrize("producto_id,t_horas_esperado,dias_tabla", VIDA_UTIL_TABLA)
def test_vida_util_analitica_y_numerica_rk4(
    producto_id: ProductoId,
    t_horas_esperado: float,
    dias_tabla: float,
) -> None:
    prod = PRODUCTOS[producto_id]

    # 1. Verificación analítica ln(2) / k(4 °C) vs tabla §4 (±1 %)
    t_analitico_h = vida_util_horas(4.0, prod, q_umbral=0.5)
    assert math.isclose(t_analitico_h, t_horas_esperado, rel_tol=0.01)
    assert math.isclose(t_analitico_h / 24.0, dias_tabla, rel_tol=0.01)

    # 2. Verificación numérica integrando dQ/dt = -k(4 °C)*Q con RK4 (dt = 0,25 h) y bisección
    perfil_4c = construir_perfil_escenario("D0")
    latches = Latches(delta=1, a_d=0)  # evita descargue mientras medimos decaimiento puro de Q(t)
    estado = estado_inicial(q0=1.0)
    t_actual = 0.0
    dt = 0.25
    t_cruce_50 = 0.0

    while t_actual < t_horas_esperado * 1.2:
        estado_sig = paso_rk4(t_actual, estado, dt, latches, prod, perfil_4c)
        if estado[IDX_Q] >= 0.5 > estado_sig[IDX_Q]:
            t_cruce_50, _ = localizar_evento_biseccion(
                t_a=t_actual,
                estado_a=estado,
                t_b=t_actual + dt,
                fn_evento=lambda _t, y: 0.5 - y[IDX_Q],
                latches=latches,
                producto=prod,
                perfil=perfil_4c,
            )
            break
        t_actual += dt
        estado = estado_sig

    assert t_cruce_50 > 0.0
    assert math.isclose(t_cruce_50, t_horas_esperado, rel_tol=0.01)
