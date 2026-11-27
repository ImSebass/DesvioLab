"""T-46: calidad inicial Q0 ~ U(0,80 ; 0,90) y rechazo "statu_quo" como caso principal (CLAUDE.md §2, §5, §6)."""

from __future__ import annotations

import pytest

from sim_core.contracts import ConfigCorrida
from sim_core.disruptions import muestrear_corrida
from sim_core.params import (
    MODO_RECHAZO_OPERADOR_DEFAULT,
    N_REPLICAS_EXPERIMENTO,
    Q0_MAX,
    Q0_MIN,
    Q0_NOMINAL,
    Q0_RECIEN_COSECHADO_MAX,
    Q0_RECIEN_COSECHADO_MIN,
    SEMILLA_BASE_DEFAULT,
)
from sim_core.simulate import simular


def _cfg(replica: int = 0, escenario: str = "D3", estrategia: str = "E3") -> ConfigCorrida:
    return ConfigCorrida(
        producto="fresa",
        escenario=escenario,  # type: ignore[arg-type]
        estrategia=estrategia,  # type: ignore[arg-type]
        semilla=SEMILLA_BASE_DEFAULT + replica,
        replica=replica,
    )


def test_constantes_del_caso_principal() -> None:
    assert (Q0_MIN, Q0_MAX) == (0.80, 0.90)
    assert Q0_NOMINAL == 0.85 == pytest.approx((Q0_MIN + Q0_MAX) / 2)
    assert (Q0_RECIEN_COSECHADO_MIN, Q0_RECIEN_COSECHADO_MAX) == (0.95, 1.00)
    assert MODO_RECHAZO_OPERADOR_DEFAULT == "statu_quo"


def test_q0_con_la_semilla_base_cae_en_el_rango() -> None:
    """Con la semilla base (réplica 0), el Q0 muestreado y el reportado por la corrida están en [0,80; 0,90]."""
    muestra, _ = muestrear_corrida(_cfg())
    assert 0.80 <= muestra.q0 <= 0.90
    assert 0.80 <= simular(_cfg()).q0 <= 0.90


def test_q0_de_las_30_replicas_cae_en_el_rango() -> None:
    q0s = [muestrear_corrida(_cfg(r))[0].q0 for r in range(N_REPLICAS_EXPERIMENTO)]
    assert all(0.80 <= q <= 0.90 for q in q0s)
    assert max(q0s) - min(q0s) > 0.05  # el rango se recorre, no es un valor fijo


def test_rango_recien_cosechado_solo_cambia_q0() -> None:
    """La sensibilidad «lote recién cosechado» usa la misma u para Q0 y no altera el resto de la réplica."""
    for r in range(10):
        base, perfil_base = muestrear_corrida(_cfg(r))
        alt, perfil_alt = muestrear_corrida(_cfg(r), rango_q0=(0.95, 1.00))
        assert 0.95 <= alt.q0 <= 1.00
        assert (alt.q0 - 0.95) / 0.05 == pytest.approx((base.q0 - 0.80) / 0.10, abs=1e-12)
        for campo in (
            "inicio_disrupcion_h",
            "duracion_disrupcion_h",
            "error_reporte",
            "tau_h_h",
            "u_aceptacion_operador",
            "z_k_ref",
            "z_ea",
        ):
            assert getattr(alt, campo) == getattr(base, campo), campo
        assert perfil_alt == perfil_base


def test_rango_q0_no_cambia_el_run_id_ni_la_config() -> None:
    """`rango_q0` no es parte de ConfigCorrida: el run_id es el de la réplica canónica (CLAUDE.md §5)."""
    principal = simular(_cfg(estrategia="E1"))
    alt = simular(_cfg(estrategia="E1"), rango_q0=(0.95, 1.00))
    assert principal.run_id == alt.run_id == "fresa-D3-E1-r000"
    assert principal.config == alt.config
    assert principal.q0 != alt.q0


@pytest.mark.parametrize("rango", [(0.9, 0.8), (-0.1, 0.5), (0.5, 1.1)])
def test_rango_q0_invalido(rango: tuple[float, float]) -> None:
    with pytest.raises(ValueError):
        muestrear_corrida(_cfg(), rango_q0=rango)


def test_rechazo_por_defecto_es_statu_quo() -> None:
    """Sin `rechazo`, simular() se comporta exactamente como con rechazo="statu_quo"."""
    for r in range(5):
        cfg = ConfigCorrida(
            producto="fresa",
            escenario="D3",
            estrategia="E3",
            semilla=SEMILLA_BASE_DEFAULT + r,
            replica=r,
            confianza_inicial=0.0,
        )
        assert simular(cfg) == simular(cfg, rechazo="statu_quo")
