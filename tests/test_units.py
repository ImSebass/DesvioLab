"""Prueba de consistencia dimensional y de unidades (CLAUDE.md §2, §3.1 y §8).

Verifica que:
- La temperatura en °C siempre se convierte a Kelvin antes de evaluar la ecuación de Arrhenius (2).
- `k_arrhenius_kelvin` rechaza temperaturas que no estén en escala Kelvin (< 150 K, p. ej. 4 °C o 15 °C).
- La calidad interna se maneja como fracción en [0, 1] y los indicadores porcentuales en [0, 100].
"""

from __future__ import annotations

import math

import pytest

from sim_core.contracts import ConfigCorrida
from sim_core.model import calcular_k, k_arrhenius, k_arrhenius_kelvin
from sim_core.params import (
    CELSIUS_A_KELVIN,
    PRODUCTOS,
    T_REF_C,
    T_REF_K,
    celsius_a_kelvin,
)
from sim_core.simulate import simular


def test_conversion_celsius_a_kelvin() -> None:
    assert math.isclose(celsius_a_kelvin(0.0), 273.15, rel_tol=1e-12)
    assert math.isclose(celsius_a_kelvin(T_REF_C), T_REF_K, rel_tol=1e-12)
    assert math.isclose(celsius_a_kelvin(15.0), 288.15, rel_tol=1e-12)
    assert math.isclose(celsius_a_kelvin(20.0), 293.15, rel_tol=1e-12)


def test_arrhenius_kelvin_rechaza_grados_celsius_sin_convertir() -> None:
    fresa = PRODUCTOS["fresa"]
    for temp_c_cruda in (0.0, 4.0, 15.0, 20.0, 35.0):
        with pytest.raises(ValueError, match="Kelvin"):
            k_arrhenius_kelvin(
                temp_k=temp_c_cruda,
                k_ref_h=fresa.k_ref_h,
                ea_kj_mol=fresa.ea_kj_mol,
            )


def test_k_arrhenius_convierte_siempre_a_kelvin() -> None:
    for prod in PRODUCTOS.values():
        for temp_c in (0.0, 4.0, 10.0, 15.0, 20.0):
            k_desde_c = calcular_k(temp_c, prod)
            k_desde_k = k_arrhenius_kelvin(
                temp_k=temp_c + CELSIUS_A_KELVIN,
                k_ref_h=prod.k_ref_h,
                ea_kj_mol=prod.ea_kj_mol,
            )
            assert math.isclose(k_desde_c, k_desde_k, rel_tol=1e-15)
            assert math.isclose(
                k_arrhenius(temp_c, prod.k_ref_h, prod.ea_kj_mol),
                k_desde_k,
                rel_tol=1e-15,
            )


def test_convencion_unidades_fraccion_vs_porcentaje() -> None:
    corrida = simular(
        ConfigCorrida(
            producto="fresa",
            escenario="D1",
            estrategia="E1",
            semilla=42,
            q0=1.0,
        )
    )
    for punto in corrida.serie:
        assert 0.0 <= punto.q <= 1.0
        assert 0.0 <= punto.q_est <= 1.0
        assert 0.0 <= punto.c <= 1.0
        assert 0.0 <= punto.valor_rel <= 1.0 + 1e-9

    ind = corrida.indicadores
    assert 0.0 <= ind.valor_recuperado_pct <= 100.0
    assert 0.0 <= ind.desperdicio_pct <= 100.0
    assert 0.0 <= ind.inventario_aprovechado_pct <= 100.0
    assert 0.0 <= ind.indice_resiliencia <= 1.0
    if ind.calidad_media is not None:
        assert 0.0 <= ind.calidad_media <= 1.0
