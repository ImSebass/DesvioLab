"""DL-15 (H-08, H-21): `experiment_id` distingue configuraciones que `run_id` no ve."""

from __future__ import annotations

from sim_core.contracts import ConfigCorrida
from sim_core.extensiones import Extensiones
from sim_core.identidad import experiment_id, huella_nucleo
from sim_core.simulate import construir_run_id

BASE = ConfigCorrida(producto="fresa", escenario="D3", estrategia="E3", semilla=42, replica=0)


def test_mismo_run_id_distinto_experimento() -> None:
    """La sensibilidad «lote recién cosechado» comparte run_id con el caso principal; experiment_id no."""
    assert construir_run_id(BASE) == construir_run_id(BASE)
    principal = experiment_id(BASE)
    assert experiment_id(BASE, rango_q0=(0.95, 1.0)) != principal
    assert experiment_id(BASE, rechazo="contraria") != principal
    assert experiment_id(BASE, extensiones=Extensiones(tau_termico_h=3.0)) != principal
    assert experiment_id(BASE, conocer_cinetica=True) != principal


def test_estable_y_sensible_al_nucleo() -> None:
    assert experiment_id(BASE) == experiment_id(ConfigCorrida(**vars(BASE)))
    assert experiment_id(BASE, rango_q0=(0.95, 1)) == experiment_id(BASE, rango_q0=(0.95, 1.0))
    assert experiment_id(BASE, nucleo="otro") != experiment_id(BASE)
    assert len(huella_nucleo()) == 16 and experiment_id(BASE).startswith("exp-")
