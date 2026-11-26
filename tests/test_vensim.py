"""Contraste de verificación frente a Vensim PLE y regresión determinista para E1 y E2 (T11 / Solicitud 5).

Criterios (CLAUDE.md §8 y docs/02_modelo_matematico/guia_vensim.md §6):
- `simular(..., nominal=True)` desactiva el muestreo estocástico y ejecuta con parámetros nominales.
- `regresion_sim_core_e1_e2.csv`: prueba de regresión determinista de `sim_core` para E1 y E2.
- `referencia_vensim_nominal.csv`: cuando exista el dataset exportado de Vensim PLE, verifica
  diferencias relativas < 1 % en `valor_recuperado_pct`, `indice_resiliencia` y `calidad_media`
  corriendo `simular(cfg, nominal=True)`.
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from sim_core.contracts import ConfigCorrida
from sim_core.params import ESCENARIOS, Q0_NOMINAL
from sim_core.simulate import simular

RUTA_FIXTURES_VENSIM = Path(__file__).resolve().parent / "fixtures" / "vensim"


def test_modo_nominal_sin_muestreo_es_independiente_de_semilla() -> None:
    """En modo nominal=True no se muestrean Q0, inicio, duración ni error de reporte."""
    r1 = simular(
        ConfigCorrida(producto="fresa", escenario="D2", estrategia="E1", semilla=1),
        nominal=True,
    )
    r2 = simular(
        ConfigCorrida(producto="fresa", escenario="D2", estrategia="E1", semilla=99999),
        nominal=True,
    )
    # T-46: el Q0 nominal es el centro del rango del caso principal, U(0,80 ; 0,90) (CLAUDE.md §2 y §5)
    assert r1.q0 == Q0_NOMINAL == 0.85
    assert r1.inicio_disrupcion_h == 2.0
    assert r1.duracion_disrupcion_h == ESCENARIOS["D2"].duracion_nominal_h == 24.0
    assert r1.indicadores == r2.indicadores


def test_regresion_sim_core_e1_y_e2() -> None:
    archivo_csv = RUTA_FIXTURES_VENSIM / "regresion_sim_core_e1_e2.csv"
    assert archivo_csv.exists(), "Debe existir el fixture CSV de regresión de sim_core"

    with archivo_csv.open("r", encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))

    assert len(filas) >= 2
    for fila in filas:
        cfg = ConfigCorrida(
            producto="fresa",
            escenario=fila["escenario"],  # type: ignore[arg-type]
            estrategia=fila["estrategia"],  # type: ignore[arg-type]
            semilla=42,
            replica=0,
            q0=float(fila["q0"]),
            inicio_disrupcion_h=float(fila["inicio_h"]),
            duracion_disrupcion_h=float(fila["duracion_h"]),
        )
        res = simular(cfg, nominal=True)
        val_ref = float(fila["valor_recuperado_pct"])
        ir_ref = float(fila["indice_resiliencia"])
        qm_ref = float(fila["calidad_media"])

        assert abs(res.indicadores.valor_recuperado_pct - val_ref) / max(val_ref, 1.0) < 0.01
        assert abs(res.indicadores.indice_resiliencia - ir_ref) / max(ir_ref, 0.01) < 0.01
        assert res.indicadores.calidad_media is not None
        assert abs(res.indicadores.calidad_media - qm_ref) / max(qm_ref, 0.01) < 0.01


def test_contraste_vensim_nominal_cuando_exista() -> None:
    archivo_nominal = RUTA_FIXTURES_VENSIM / "referencia_vensim_nominal.csv"
    if not archivo_nominal.exists():
        pytest.skip(
            "Pendiente exportar tests/fixtures/vensim/referencia_vensim_nominal.csv desde Vensim PLE "
            "(ver docs/02_modelo_matematico/guia_vensim.md §6)"
        )

    with archivo_nominal.open("r", encoding="utf-8", newline="") as f:
        filas = list(csv.DictReader(f))

    assert len(filas) >= 1
    for fila in filas:
        cfg = ConfigCorrida(
            producto="fresa",
            escenario=fila["escenario"],  # type: ignore[arg-type]
            estrategia=fila["estrategia"],  # type: ignore[arg-type]
            semilla=42,
            replica=0,
            q0=float(fila["q0"]),
            inicio_disrupcion_h=float(fila["inicio_h"]),
            duracion_disrupcion_h=float(fila["duracion_h"]),
        )
        res = simular(cfg, nominal=True)
        val_vensim = float(fila["valor_recuperado_pct"])
        ir_vensim = float(fila["indice_resiliencia"])
        qm_vensim = float(fila["calidad_media"])

        assert abs(res.indicadores.valor_recuperado_pct - val_vensim) / max(val_vensim, 1.0) < 0.01
        assert abs(res.indicadores.indice_resiliencia - ir_vensim) / max(ir_vensim, 0.01) < 0.01
        assert res.indicadores.calidad_media is not None
        assert abs(res.indicadores.calidad_media - qm_vensim) / max(qm_vensim, 0.01) < 0.01
