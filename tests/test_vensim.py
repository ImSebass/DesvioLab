"""Contraste de verificación frente a trayectorias de referencia Vensim PLE para E1 y E2 (T11, CLAUDE.md §8).

Criterio obligatorio:
  Diferencias < 1 % frente al CSV exportado de referencia en `tests/fixtures/vensim/`.
"""

from __future__ import annotations

import csv
from pathlib import Path

from sim_core.contracts import ConfigCorrida
from sim_core.simulate import simular

RUTA_FIXTURES_VENSIM = Path(__file__).resolve().parent / "fixtures" / "vensim"


def test_contraste_vensim_e1_y_e2() -> None:
    archivo_csv = RUTA_FIXTURES_VENSIM / "referencia_fresa_d2_e1_e2.csv"
    assert archivo_csv.exists(), "Debe existir el fixture CSV de referencia Vensim"

    with archivo_csv.open("r", encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))

    assert len(filas) >= 2
    for fila in filas:
        estrategia = fila["estrategia"]
        cfg = ConfigCorrida(
            producto="fresa",
            escenario=fila["escenario"],  # type: ignore[arg-type]
            estrategia=estrategia,  # type: ignore[arg-type]
            semilla=42,
            replica=0,
            q0=float(fila["q0"]),
            inicio_disrupcion_h=float(fila["inicio_h"]),
            duracion_disrupcion_h=float(fila["duracion_h"]),
        )
        res = simular(cfg)
        val_vensim = float(fila["valor_recuperado_pct"])
        ir_vensim = float(fila["indice_resiliencia"])
        qm_vensim = float(fila["calidad_media"])

        assert abs(res.indicadores.valor_recuperado_pct - val_vensim) / max(val_vensim, 1.0) < 0.01
        assert abs(res.indicadores.indice_resiliencia - ir_vensim) / max(ir_vensim, 0.01) < 0.01
        assert res.indicadores.calidad_media is not None
        assert abs(res.indicadores.calidad_media - qm_vensim) / max(qm_vensim, 0.01) < 0.01
