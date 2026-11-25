"""Verificación de la ecuación (7') corregida sin división por cero y de `q_est_reporte` (T2, CLAUDE.md §3.5 y §8).

Criterio obligatorio:
  c ∈ {0, 1e-12, 1e-6, 0.3, 1.0}, X ∈ {0, 79, 80, 150, 200} => resultados finitos en [0, 1].
"""

from __future__ import annotations

import math

import pytest

from sim_core.contracts import ReporteVia
from sim_core.model import q_est, q_est_reporte, tau_restante_miope

VALORES_C = [0.0, 1e-12, 1e-6, 0.3, 1.0]
VALORES_X = [0.0, 79.0, 80.0, 150.0, 200.0]


@pytest.mark.parametrize("c_val", VALORES_C)
@pytest.mark.parametrize("x_val", VALORES_X)
def test_q_est_sin_division_por_cero_finito_en_0_1(c_val: float, x_val: float) -> None:
    q_actual = 0.92
    k_h = 0.0040
    res = q_est(q=q_actual, x_km=x_val, k_h=k_h, c_actual=c_val, a_e=0)
    assert isinstance(res, float)
    assert math.isfinite(res)
    assert 0.0 <= res <= 1.0

    # Si X >= L (200 km), tau_rem = 0 => Q_est == Q(t) incluso si c == 0
    if x_val >= 200.0:
        assert math.isclose(res, q_actual, rel_tol=1e-12)
    # Si X < L y c <= C_EPS (1e-9), tau_rem = +inf => Q_est == 0.0 exacto
    elif c_val <= 1e-9:
        assert res == 0.0
    elif c_val >= 0.1:
        assert 0.0 < res < q_actual
    else:
        assert 0.0 <= res < q_actual


def test_q_est_con_latch_a_e_activo() -> None:
    # Cuando a_E = 1, tau_rem = 0 sin importar X ni c
    for c_val in VALORES_C:
        assert tau_restante_miope(x_km=120.0, c_actual=c_val, a_e=1) == 0.0
        res = q_est(q=0.85, x_km=120.0, k_h=0.004, c_actual=c_val, a_e=1)
        assert math.isclose(res, 0.85, rel_tol=1e-12)


def test_q_est_reporte_bloqueo_corto_vs_miope() -> None:
    """En un bloqueo total corto (c = 0), Q_est miope es 0 pero Q_est_reporte es finito y > Q_min,E."""
    q_actual = 0.990
    k_h = 0.0040
    x_km = 75.0
    t_h = 2.5
    reporte = ReporteVia(
        cierre_reportado=True,
        t_inicio_h=2.0,
        duracion_estimada_h=38.5,
        capacidad_reportada=0.0,
    )

    est_miope = q_est(q=q_actual, x_km=x_km, k_h=k_h, c_actual=0.0, a_e=0)
    est_rep = q_est_reporte(
        q=q_actual,
        t_h=t_h,
        x_km=x_km,
        k_h=k_h,
        c_actual=0.0,
        reporte_via=reporte,
        a_e=0,
    )
    assert est_miope == 0.0
    assert est_rep is not None
    assert math.isfinite(est_rep)
    assert 0.80 <= est_rep <= 0.86
