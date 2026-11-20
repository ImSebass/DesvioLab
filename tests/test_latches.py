"""Verificación de variables discretas enclavadas / latches (T7, CLAUDE.md §3.2 y §8).

Criterio obligatorio:
  delta y phi (así como a_E y a_D) son enclavadas: una vez pasan a 1 nunca regresan a 0.
"""

from __future__ import annotations

import pytest

from sim_core.contracts import ESCENARIOS, ESTRATEGIAS, ConfigCorrida, EscenarioId, EstrategiaId
from sim_core.model import Latches
from sim_core.simulate import simular


def test_clase_latches_idempotente_y_monotona() -> None:
    lat = Latches()
    assert (lat.delta, lat.phi, lat.a_e, lat.a_d) == (0, 0, 0, 0)

    assert lat.activar_desvio(110.0) is True
    assert lat.delta == 1
    assert lat.x_desvio_km == 110.0
    # Un segundo intento no cambia delta ni sobrescribe X(t_delta)
    assert lat.activar_desvio(150.0) is False
    assert lat.delta == 1
    assert lat.x_desvio_km == 110.0

    # Con delta == 1, a_E no puede activarse, pero a_D sí
    assert lat.activar_llegada_bucaramanga() is False
    assert lat.a_e == 0
    assert lat.activar_llegada_pamplona() is True
    assert lat.a_d == 1
    assert lat.activar_llegada_pamplona() is False

    assert lat.activar_rechazo() is True
    assert lat.phi == 1
    assert lat.activar_rechazo() is False
    assert lat.phi == 1


@pytest.mark.parametrize("escenario", ESCENARIOS)
@pytest.mark.parametrize("estrategia", ESTRATEGIAS)
def test_monotonicidad_delta_y_phi_en_series_temporales(
    escenario: EscenarioId,
    estrategia: EstrategiaId,
) -> None:
    res = simular(
        ConfigCorrida(
            producto="pollo",
            escenario=escenario,
            estrategia=estrategia,
            semilla=42,
            q0=0.72,
        )
    )
    delta_prev = 0
    phi_prev = 0
    for p in res.serie:
        assert p.delta in (0, 1)
        assert p.phi in (0, 1)
        assert p.delta >= delta_prev, f"delta regresó de 1 a 0 en t={p.t_h}"
        assert p.phi >= phi_prev, f"phi regresó de 1 a 0 en t={p.t_h}"
        delta_prev = p.delta
        phi_prev = p.phi
