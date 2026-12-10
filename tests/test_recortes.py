"""H-17 (DL-09) y AG-H014: los recortes numéricos no ocultan errores.

`dQ/dt = −k·Q` mantiene Q en [0, 1] y los flujos (3)–(6) mantienen las masas no negativas, así que los
recortes de `integrator.paso_rk4` y de `metrics.py` deben ser inactivos en el diseño principal. Esta
prueba recorre una muestra ampliada del factorial (4 productos × 5 escenarios × 4 estrategias × 5 réplicas)
y comprueba que:
(a) el recorte de Q nunca cambió un valor (ni en `RECORTES_ACTIVOS["q"]` ni en `recortes_q` bajo concurrencia);
(b) los indicadores recalculados SIN clamping ni acotación desde el último punto de la serie ya están
    dentro de [0, 100] / [0, 1] antes de que `metrics.py` acote o redondee.
"""

from __future__ import annotations

import math
from concurrent.futures import ThreadPoolExecutor

import pytest

from sim_core import integrator
from sim_core.contracts import ConfigCorrida
from sim_core.params import ALPHA, ESCENARIOS, I0_KG, PRODUCTOS
from sim_core.simulate import simular

ESTRATEGIAS = ("E1", "E2", "E2R", "E3")


@pytest.mark.parametrize("producto", list(PRODUCTOS))
def test_recortes_inactivos_en_el_factorial(producto: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(integrator.RECORTES_ACTIVOS, "q", 0)
    for escenario in ESCENARIOS:
        for estrategia in ESTRATEGIAS:
            for replica in range(5):
                r = simular(
                    ConfigCorrida(
                        producto=producto,
                        escenario=escenario,
                        estrategia=estrategia,
                        semilla=42 + replica,
                        replica=replica,
                    )
                )
                ultimo = r.serie[-1]
                # Recálculo crudo SIN clamping ni acotación [0, 100] o [0, 1] (AG-H014)
                valor_crudo = 100.0 * (ultimo.s_e + ALPHA * ultimo.s_r) / (I0_KG * r.q0)
                desperdicio_crudo = 100.0 * ultimo.perdido_kg / I0_KG
                aprovechado_crudo = 100.0 * (ultimo.entregado_kg + ultimo.rescatado_kg) / I0_KG
                tf_span = r.serie[-1].t_h - r.serie[0].t_h
                ir_crudo = (
                    sum(
                        0.5 * (b.t_h - a.t_h) * (a.valor_rel + b.valor_rel)
                        for a, b in zip(r.serie, r.serie[1:])
                    )
                    / tf_span
                )
                for crudo in (valor_crudo, desperdicio_crudo, aprovechado_crudo):
                    assert -1e-6 <= crudo <= 100.0 + 1e-6 and math.isfinite(crudo)
                assert -1e-6 <= ir_crudo <= 1.0 + 1e-6 and math.isfinite(ir_crudo)

                ind = r.indicadores
                for valor in (ind.valor_recuperado_pct, ind.desperdicio_pct, ind.inventario_aprovechado_pct):
                    assert 0.0 <= valor <= 100.0 and math.isfinite(valor)
                assert ind.valor_recuperado_pct < 100.0 or ind.desperdicio_pct == 0.0
                assert all(0.0 <= p.q <= 1.0 for p in r.serie)
                assert all(0.0 <= p.valor_rel <= 1.0 + 1e-9 for p in r.serie)
    assert integrator.RECORTES_ACTIVOS["q"] == 0


def test_recortes_concurrentes_sin_carrera(monkeypatch: pytest.MonkeyPatch) -> None:
    """AG-H010: verificar que la ejecución concurrente con ThreadPoolExecutor mantiene 0 recortes exactos."""
    monkeypatch.setitem(integrator.RECORTES_ACTIVOS, "q", 0)
    configs = [
        ConfigCorrida(
            producto=prod,
            escenario=esc,
            estrategia=est,
            semilla=42 + r,
            replica=r,
        )
        for prod in PRODUCTOS
        for esc in ESCENARIOS
        for est in ESTRATEGIAS
        for r in (0, 1)
    ]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(simular, configs))
    assert integrator.RECORTES_ACTIVOS["q"] == 0
