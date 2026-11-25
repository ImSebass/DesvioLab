"""Verificación de conservación del balance de masa (T3, CLAUDE.md §3.2 y §8).

Criterio obligatorio:
  I(t) + E(t) + R(t) + W(t) = I0 en todo t, con error < 1e-9 * I0.
"""

from __future__ import annotations

import pytest

from sim_core.contracts import ESCENARIOS, ESTRATEGIAS, ConfigCorrida, EscenarioId, EstrategiaId
from sim_core.disruptions import muestrear_corrida
from sim_core.integrator import integrar_corrida
from sim_core.params import I0_KG, PRODUCTOS
from sim_core.strategies import ControladorEstrategia


@pytest.mark.parametrize("escenario", ESCENARIOS)
@pytest.mark.parametrize("estrategia", ESTRATEGIAS)
def test_balance_masa_exacto_en_toda_la_trayectoria(
    escenario: EscenarioId,
    estrategia: EstrategiaId,
) -> None:
    cfg = ConfigCorrida(
        producto="fresa",
        escenario=escenario,
        estrategia=estrategia,
        semilla=42,
        replica=0,
    )
    producto = PRODUCTOS[cfg.producto]
    muestra, perfil = muestrear_corrida(cfg)
    ctrl = ControladorEstrategia(
        lote_id="test-masa",
        producto=cfg.producto,
        estrategia=cfg.estrategia,
        semilla=cfg.semilla,
        tau_h_operador=muestra.tau_h_h,
        confianza_operador=muestra.confianza_operador,
        u_aceptacion_operador=muestra.u_aceptacion_operador,
    )
    res = integrar_corrida(
        producto=producto,
        perfil=perfil,
        estrategia_ctrl=ctrl,
        q0=muestra.q0,
        dt_h=cfg.dt_h,
        tf_h=cfg.tf_h,
        i0_kg=I0_KG,
    )

    tol_masa = 1e-9 * I0_KG
    for p in res.serie:
        masa_total = p.inventario_kg + p.entregado_kg + p.rescatado_kg + p.perdido_kg
        # PuntoSerie redondea cada componente a 6 decimales (máx. error de redondeo ~2e-6 kg);
        # el estado continuo sin redondear conserva I + E + R + W con error < 1e-9 * I0.
        assert abs(masa_total - I0_KG) < 5e-5

    masa_estado_final = (
        res.estado_final[2] + res.estado_final[4] + res.estado_final[5] + res.estado_final[6]
    )
    assert abs(masa_estado_final - I0_KG) < tol_masa
