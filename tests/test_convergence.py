"""Prueba de sensibilidad al paso de integración RK4: dt vs dt/2 (T6, CLAUDE.md §2, §3.8 y §8).

Criterio obligatorio:
  Diferencia entre dt = 0,25 h y dt/2 = 0,125 h < 1 % en todos los indicadores.
"""

from __future__ import annotations

import pytest

from sim_core.contracts import ESCENARIOS, ESTRATEGIAS, ConfigCorrida, EscenarioId, EstrategiaId
from sim_core.params import DT_H
from sim_core.simulate import simular


def _diferencia_relativa_o_absoluta(a: float, b: float) -> float:
    denom = max(abs(a), abs(b), 1.0)
    return abs(a - b) / denom


@pytest.mark.parametrize("escenario", ESCENARIOS)
@pytest.mark.parametrize("estrategia", ESTRATEGIAS)
def test_convergencia_dt_vs_dt_medio(
    escenario: EscenarioId,
    estrategia: EstrategiaId,
) -> None:
    cfg_dt = ConfigCorrida(
        producto="fresa",
        escenario=escenario,
        estrategia=estrategia,
        semilla=42,
        replica=0,
        dt_h=DT_H,
    )
    cfg_dt_mitad = ConfigCorrida(
        producto="fresa",
        escenario=escenario,
        estrategia=estrategia,
        semilla=42,
        replica=0,
        dt_h=DT_H / 2.0,
    )

    res_dt = simular(cfg_dt)
    res_mitad = simular(cfg_dt_mitad)

    ind_a = res_dt.indicadores
    ind_b = res_mitad.indicadores

    assert _diferencia_relativa_o_absoluta(ind_a.valor_recuperado_pct, ind_b.valor_recuperado_pct) < 0.01
    assert _diferencia_relativa_o_absoluta(ind_a.desperdicio_pct, ind_b.desperdicio_pct) < 0.01
    assert (
        _diferencia_relativa_o_absoluta(
            ind_a.inventario_aprovechado_pct, ind_b.inventario_aprovechado_pct
        )
        < 0.01
    )
    assert _diferencia_relativa_o_absoluta(ind_a.perdida_calidad_pp, ind_b.perdida_calidad_pp) < 0.01
    assert _diferencia_relativa_o_absoluta(ind_a.indice_resiliencia, ind_b.indice_resiliencia) < 0.01
    if ind_a.calidad_media is not None and ind_b.calidad_media is not None:
        assert _diferencia_relativa_o_absoluta(ind_a.calidad_media, ind_b.calidad_media) < 0.01
