"""Verificación de la ley de Arrhenius contra la tabla de referencia de CLAUDE.md §4 (T1).

Tolerancia relativa exigida: 1e-3.
"""

from __future__ import annotations

import math

import pytest

from sim_core.contracts import ProductoId
from sim_core.model import calcular_k
from sim_core.params import PRODUCTOS, TAU_0_H

# Tabla de verificación de CLAUDE.md §4:
# (producto_id, k_0C, k_4C, k_15C, k_20C, Q_tras_tau0_a_4C, t_Q50_a_4C_h)
TABLA_VERIFICACION: list[tuple[ProductoId, float, float, float, float, float, float]] = [
    ("fresa", 0.00317, 0.00400, 0.00735, 0.00954, 0.9737, 173.3),
    ("lechuga", 0.00095, 0.00139, 0.00372, 0.00569, 0.9908, 498.7),
    ("res", 0.00186, 0.00325, 0.01394, 0.02607, 0.9786, 213.3),
    ("pollo", 0.00297, 0.00499, 0.01932, 0.03456, 0.9673, 138.9),
]


@pytest.mark.parametrize(
    "producto_id,k_0,k_4,k_15,k_20,q_tau0,t_q50",
    TABLA_VERIFICACION,
)
def test_valores_arrhenius_tabla_seccion_4(
    producto_id: ProductoId,
    k_0: float,
    k_4: float,
    k_15: float,
    k_20: float,
    q_tau0: float,
    t_q50: float,
) -> None:
    prod = PRODUCTOS[producto_id]

    # Usamos abs_tol=5e-6 además de rel_tol=1e-3 porque la tabla de §4 está redondeada a 5 decimales
    assert math.isclose(calcular_k(0.0, prod), k_0, rel_tol=1e-3, abs_tol=5e-6)
    assert math.isclose(calcular_k(4.0, prod), k_4, rel_tol=1e-3, abs_tol=5e-6)
    assert math.isclose(calcular_k(15.0, prod), k_15, rel_tol=1e-3, abs_tol=5e-6)
    assert math.isclose(calcular_k(20.0, prod), k_20, rel_tol=1e-3, abs_tol=5e-6)

    # Calidad tras tránsito nominal tau0 = 200 / 30 h a 4 °C partiendo de Q0 = 1,0
    q_calc = math.exp(-calcular_k(4.0, prod) * TAU_0_H)
    assert math.isclose(q_calc, q_tau0, rel_tol=1e-3, abs_tol=5e-5)

    # Tiempo hasta Q = 50 % a 4 °C
    t_50_calc = math.log(2.0) / calcular_k(4.0, prod)
    assert math.isclose(t_50_calc, t_q50, rel_tol=1e-3)
