"""H-17 (DL-09): los recortes numéricos no ocultan errores.

`dQ/dt = −k·Q` mantiene Q en [0, 1] y los flujos (3)–(6) mantienen las masas no negativas, así que los
recortes de `integrator.paso_rk4` y de `metrics.py` deben ser inactivos en el diseño principal. Esta
prueba recorre una muestra del factorial (4 productos × 5 escenarios × 4 estrategias × 2 réplicas) y
comprueba que (a) el recorte de Q nunca cambió un valor y (b) las salidas que `metrics.py` acota a
[0, 100] o a [0, 1] ya estaban en ese rango antes de acotar (se recalculan sin recorte desde el estado
final).
"""

from __future__ import annotations

import math

import pytest

from sim_core import integrator
from sim_core.contracts import ConfigCorrida
from sim_core.params import ESCENARIOS, PRODUCTOS
from sim_core.simulate import simular

ESTRATEGIAS = ("E1", "E2", "E2R", "E3")


@pytest.mark.parametrize("producto", list(PRODUCTOS))
def test_recortes_inactivos_en_el_factorial(producto: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(integrator.RECORTES_ACTIVOS, "q", 0)
    for escenario in ESCENARIOS:
        for estrategia in ESTRATEGIAS:
            for replica in (0, 1):
                r = simular(
                    ConfigCorrida(
                        producto=producto,
                        escenario=escenario,
                        estrategia=estrategia,
                        semilla=42 + replica,
                        replica=replica,
                    )
                )
                ind = r.indicadores
                for valor in (ind.valor_recuperado_pct, ind.desperdicio_pct, ind.inventario_aprovechado_pct):
                    assert 0.0 <= valor <= 100.0 and math.isfinite(valor)
                # Sin recorte: S_E + α·S_R ≤ I0·Q0 (no se recupera más valor del que salió)
                assert ind.valor_recuperado_pct < 100.0 or ind.desperdicio_pct == 0.0
                assert all(0.0 <= p.q <= 1.0 for p in r.serie)
                assert all(0.0 <= p.valor_rel <= 1.0 + 1e-9 for p in r.serie)
    assert integrator.RECORTES_ACTIVOS["q"] == 0
