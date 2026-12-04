"""A_n ex ante: acierto de una recomendación con la información disponible al recomendar (CLAUDE.md §3.6, T-56).

La recomendación se juzga con lo que veía el agente en su instante (calidad actual, posición, cinética
nominal y `ReporteVia` con la duración estimada D̂), integrando la incertidumbre declarada de esa
información (CLAUDE.md §5):

- duración real D = D̂ / (1 + ε), con ε ~ N(0 ; 0,2) truncada a ±0,5;
- k_ref y Ea del lote desviados en z ~ N(0 ; 0,05) truncada a ±0,10 (Ea solo si T ≠ T_ref).

La integral es una cuadratura determinista con cuantiles equiprobables de cada normal truncada: no usa
números aleatorios, así que la misma recomendación siempre recibe el mismo juicio.
"""

from __future__ import annotations

import dataclasses
import math
from functools import cache
from statistics import NormalDist

from sim_core.contracts import Accion, EstadoAgente
from sim_core.model import q_est, q_est_reporte, q_estimada_en_pamplona
from sim_core.params import (
    ERROR_REPORTE_SD,
    ERROR_REPORTE_TRUNC,
    INCERTIDUMBRE_EA_SD_REL,
    INCERTIDUMBRE_EA_TRUNC_REL,
    INCERTIDUMBRE_K_REF_SD_REL,
    INCERTIDUMBRE_K_REF_TRUNC_REL,
    T_REF_C,
)

# SUPUESTO (CLAUDE.md §3.6): número de nodos de la cuadratura de cada fuente de incertidumbre
NODOS_ERROR_REPORTE = 41
NODOS_K_REF = 11
NODOS_EA = 7
_TOL_EMPATE = 1e-9


@cache
def cuantiles_normal_truncada(desv: float, trunc: float, n: int) -> tuple[float, ...]:
    """Cuantiles equiprobables (puntos medios) de N(0, desv) truncada a [−trunc, trunc]."""
    if n <= 1 or desv <= 0.0:
        return (0.0,)
    normal = NormalDist(0.0, desv)
    f_a, f_b = normal.cdf(-trunc), normal.cdf(trunc)
    return tuple(normal.inv_cdf(f_a + (i + 0.5) / n * (f_b - f_a)) for i in range(n))


def valores_esperados(estado: EstadoAgente, q_bga: float, q_pam: float) -> tuple[float, float]:
    """(VE_continuar, VE_desviar) de la regla del agente (CLAUDE.md §6) para calidades dadas."""
    ve_continuar = q_bga if q_bga >= estado.q_min_e else 0.0
    if q_pam >= estado.q_min_d:
        ve_desviar = float(estado.alpha) * q_pam * float(estado.fraccion_aceptada_pamplona) - float(
            estado.costo_desvio
        )
    else:
        ve_desviar = 0.0
    return ve_continuar, max(0.0, min(1.0, ve_desviar))


def valores_esperados_ex_ante(estado: EstadoAgente, k_ref_nominal_h: float) -> tuple[float, float]:
    """Valores esperados de continuar y desviar promediados sobre la incertidumbre del reporte y la cinética."""
    reporte = estado.reporte_via
    con_duracion = reporte.duracion_estimada_h is not None and reporte.t_inicio_h is not None
    epsilones = (
        cuantiles_normal_truncada(ERROR_REPORTE_SD, ERROR_REPORTE_TRUNC, NODOS_ERROR_REPORTE)
        if con_duracion
        else (0.0,)
    )
    zs_k = cuantiles_normal_truncada(INCERTIDUMBRE_K_REF_SD_REL, INCERTIDUMBRE_K_REF_TRUNC_REL, NODOS_K_REF)
    # A 4 °C, Ea no influye (k = k_ref): no se integra
    zs_e = (
        cuantiles_normal_truncada(INCERTIDUMBRE_EA_SD_REL, INCERTIDUMBRE_EA_TRUNC_REL, NODOS_EA)
        if abs(float(estado.temp_c) - T_REF_C) > 1e-9
        else (0.0,)
    )
    k_dec = float(estado.k_h)
    # ln[k(T)/k_ref] con la Ea nominal; con Ea·(1 + z_E) el exponente se escala por (1 + z_E)
    ln_arrhenius = math.log(k_dec / k_ref_nominal_h) if k_dec > 0.0 and k_ref_nominal_h > 0.0 else 0.0
    reportes = [
        dataclasses.replace(reporte, duracion_estimada_h=float(reporte.duracion_estimada_h) / (1.0 + eps))
        if con_duracion
        else reporte
        for eps in epsilones
    ]

    suma_c = suma_d = 0.0
    n = 0
    for z_k in zs_k:
        for z_e in zs_e:
            k = k_dec * (1.0 + z_k) * math.exp(z_e * ln_arrhenius)
            q_pam = q_estimada_en_pamplona(q=estado.q, x_km=estado.x_km, k_h=k, v0_kmh=estado.v0_kmh)
            for rep in reportes:
                q_rep = q_est_reporte(
                    q=estado.q,
                    t_h=estado.t_h,
                    x_km=estado.x_km,
                    k_h=k,
                    c_actual=estado.c_actual,
                    reporte_via=rep,
                    v0_kmh=estado.v0_kmh,
                )
                q_bga = (
                    q_rep
                    if q_rep is not None
                    else q_est(
                        q=estado.q, x_km=estado.x_km, k_h=k, c_actual=estado.c_actual, v0_kmh=estado.v0_kmh
                    )
                )
                ve_c, ve_d = valores_esperados(estado, max(0.0, min(1.0, q_bga)), q_pam)
                suma_c += ve_c
                suma_d += ve_d
                n += 1
    return suma_c / n, suma_d / n


def acierto_ex_ante(estado: EstadoAgente, accion: Accion, k_ref_nominal_h: float) -> bool:
    """A_n = 1 si `accion` tiene el mayor valor esperado ex ante (empate a favor de la recomendada)."""
    ve_c, ve_d = valores_esperados_ex_ante(estado, k_ref_nominal_h)
    if accion == "continuar":
        return ve_c >= ve_d - _TOL_EMPATE
    return ve_d >= ve_c - _TOL_EMPATE
