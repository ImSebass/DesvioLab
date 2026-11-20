"""Pruebas estadísticas no paramétricas, tamaños del efecto y modelo lineal mixto (CLAUDE.md §7).

Implementa:
- Resumen descriptivo `Estadistico` (media, desviación estándar, IC 95 %, mediana).
- Prueba de Friedman sobre bloques pareados por réplica (k = 3 estrategias) y W de Kendall.
- Comparaciones por pares con prueba de rangos con signo de Wilcoxon, corrección de Holm
  y correlación rango-biserial de pares emparejados `r`.
- Modelo Lineal Mixto (LMM, réplica como efecto aleatorio) con `statsmodels` (y estimador
  REML analítico de respaldo si `statsmodels` no está instalado en el intérprete).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Optional, Sequence

from sim_core.contracts import (
    ComparacionPar,
    EscenarioId,
    Estadistico,
    EstrategiaId,
    ProductoId,
    PruebaEscenario,
)

try:
    from scipy import stats as _scipy_stats  # type: ignore[import-untyped]
except Exception:
    _scipy_stats = None

try:
    import pandas as _pd  # type: ignore[import-untyped]
    import statsmodels.formula.api as _smf  # type: ignore[import-untyped]
except Exception:
    _pd = None
    _smf = None


PARES_ESTRATEGIAS: tuple[tuple[EstrategiaId, EstrategiaId], ...] = (
    ("E2", "E1"),
    ("E3", "E1"),
    ("E3", "E2"),
)


def _cuantil_t_975(gl: int) -> float:
    """Cuantil t_{0.975, gl} para intervalos de confianza al 95 %."""
    if gl <= 0:
        return 0.0
    if _scipy_stats is not None:
        return float(_scipy_stats.t.ppf(0.975, df=gl))
    # Aproximación de Peizer-Pratt de alta precisión para t_{0.975}
    tabla = {
        1: 12.7062, 2: 4.3027, 3: 3.1824, 4: 2.7764, 5: 2.5706,
        6: 2.4469, 7: 2.3646, 8: 2.3060, 9: 2.2622, 10: 2.2281,
        15: 2.1314, 20: 2.0860, 25: 2.0595, 29: 2.0452, 30: 2.0423,
    }
    if gl in tabla:
        return tabla[gl]
    z = 1.959963984540054
    return z + (z**3 + z) / (4.0 * gl) + (5.0 * z**5 + 16.0 * z**3 + 3.0 * z) / (96.0 * gl**2)


def calcular_estadistico(valores: Sequence[float]) -> Estadistico:
    """Calcula media, desviación estándar muestral, IC 95 % y mediana."""
    datos = [float(v) for v in valores]
    n = len(datos)
    if n == 0:
        return Estadistico(media=0.0, de=0.0, ic95_inf=0.0, ic95_sup=0.0, mediana=0.0)

    media = sum(datos) / n
    ordenados = sorted(datos)
    if n % 2 == 1:
        mediana = ordenados[n // 2]
    else:
        mediana = 0.5 * (ordenados[n // 2 - 1] + ordenados[n // 2])

    if n <= 1:
        return Estadistico(
            media=round(media, 4),
            de=0.0,
            ic95_inf=round(media, 4),
            ic95_sup=round(media, 4),
            mediana=round(mediana, 4),
        )

    var = sum((x - media) ** 2 for x in datos) / (n - 1)
    de = math.sqrt(max(0.0, var))
    sem = de / math.sqrt(n)
    t_crit = _cuantil_t_975(n - 1)
    margen = t_crit * sem

    return Estadistico(
        media=round(media, 4),
        de=round(de, 4),
        ic95_inf=round(media - margen, 4),
        ic95_sup=round(media + margen, 4),
        mediana=round(mediana, 4),
    )


def _rangos_con_empates(valores: Sequence[float], tol: float = 1e-12) -> tuple[list[float], list[int]]:
    """Calcula rangos promedio (1..n) y tamaños de grupos empatados."""
    n = len(valores)
    pares = sorted(enumerate(valores), key=lambda item: item[1])
    rangos = [0.0] * n
    grupos_empate: list[int] = []

    i = 0
    while i < n:
        j = i + 1
        while j < n and abs(pares[j][1] - pares[i][1]) <= tol:
            j += 1
        rango_prom = 0.5 * ((i + 1) + j)
        for idx_p in range(i, j):
            rangos[pares[idx_p][0]] = rango_prom
        tam_empate = j - i
        if tam_empate > 1:
            grupos_empate.append(tam_empate)
        i = j

    return rangos, grupos_empate


def prueba_friedman_kendall(
    series_por_estrategia: dict[EstrategiaId, Sequence[float]],
) -> tuple[float, float, float]:
    """Ejecuta la prueba de Friedman y calcula W de Kendall sobre k=3 estrategias pareadas por réplica.

    Devuelve (chi2_friedman, p_valor, kendall_w).
    """
    estrategias: tuple[EstrategiaId, ...] = ("E1", "E2", "E3")
    listas = [[float(v) for v in series_por_estrategia[e]] for e in estrategias]
    k = len(estrategias)
    n = len(listas[0]) if listas else 0
    if n < 2 or any(len(lst) != n for lst in listas):
        return 0.0, 1.0, 0.0

    # Verificar si todas las estrategias son idénticas en todas las réplicas (p. ej. en D0)
    todas_iguales = all(
        max(listas[c][r] for c in range(k)) - min(listas[c][r] for c in range(k)) <= 1e-12
        for r in range(n)
    )
    if todas_iguales:
        return 0.0, 1.0, 0.0

    suma_rangos = [0.0] * k
    suma_cubos_empates = 0
    for r in range(n):
        fila = [listas[c][r] for c in range(k)]
        rk, empates = _rangos_con_empates(fila)
        for c in range(k):
            suma_rangos[c] += rk[c]
        for t_len in empates:
            suma_cubos_empates += t_len**3 - t_len

    ss_r = sum(sr**2 for sr in suma_rangos)
    num = 12.0 * ss_r - 3.0 * (n**2) * k * ((k + 1) ** 2)
    denom = n * k * (k + 1) - (suma_cubos_empates / float(k - 1))
    if denom <= 1e-12:
        return 0.0, 1.0, 0.0

    chi2 = max(0.0, num / denom)
    kendall_w = max(0.0, min(1.0, chi2 / (n * (k - 1))))

    if _scipy_stats is not None:
        p_val = float(_scipy_stats.chi2.sf(chi2, df=k - 1))
    else:
        # Para k = 3 estrategias (gl = 2), la función de supervivencia de Chi^2(2) es exactamente exp(-chi2 / 2)
        p_val = math.exp(-0.5 * chi2)

    return chi2, max(0.0, min(1.0, p_val)), kendall_w


def _wilcoxon_par(
    valores_a: Sequence[float],
    valores_b: Sequence[float],
) -> tuple[float, float, float, float]:
    """Prueba de rangos con signo de Wilcoxon para muestras pareadas (A vs B).

    Devuelve (estadistico_w, p_valor_crudo, tamano_efecto_r, pct_gana_a).
    """
    n_total = len(valores_a)
    if n_total == 0 or len(valores_b) != n_total:
        return 0.0, 1.0, 0.0, 0.0

    diffs = [float(a) - float(b) for a, b in zip(valores_a, valores_b)]
    gana_a = sum(1 for d in diffs if d > 1e-9)
    pct_gana_a = 100.0 * gana_a / n_total

    no_cero = [d for d in diffs if abs(d) > 1e-9]
    n_ef = len(no_cero)
    if n_ef == 0:
        return 0.0, 1.0, 0.0, round(pct_gana_a, 2)

    abs_diffs = [abs(d) for d in no_cero]
    rangos, empates = _rangos_con_empates(abs_diffs)

    r_pos = sum(r for r, d in zip(rangos, no_cero) if d > 0.0)
    r_neg = sum(r for r, d in zip(rangos, no_cero) if d < 0.0)
    w_stat = min(r_pos, r_neg)

    suma_total_rangos = r_pos + r_neg
    r_biserial = (
        abs(r_pos - r_neg) / suma_total_rangos if suma_total_rangos > 0.0 else 0.0
    )

    if _scipy_stats is not None:
        try:
            res = _scipy_stats.wilcoxon(no_cero, zero_method="wilcox", correction=True)
            p_val = float(res.pvalue)
            if not math.isfinite(p_val):
                p_val = 1.0
        except Exception:
            p_val = 1.0
    else:
        mu = n_ef * (n_ef + 1.0) / 4.0
        ajuste_empates = sum(t**3 - t for t in empates) / 48.0
        var = (n_ef * (n_ef + 1.0) * (2.0 * n_ef + 1.0) / 24.0) - ajuste_empates
        if var <= 1e-12:
            p_val = 1.0
        else:
            z = max(0.0, abs(w_stat - mu) - 0.5) / math.sqrt(var)
            p_val = math.erfc(z / math.sqrt(2.0))

    return (
        round(w_stat, 4),
        max(0.0, min(1.0, p_val)),
        round(max(0.0, min(1.0, r_biserial)), 4),
        round(pct_gana_a, 2),
    )


def ajustar_p_holm(p_valores: Sequence[float]) -> list[float]:
    """Aplica la corrección secuencial de Holm-Bonferroni a una lista de p-valores."""
    m = len(p_valores)
    if m == 0:
        return []
    orden = sorted(enumerate(p_valores), key=lambda item: item[1])
    ajustados = [0.0] * m
    acumulado_max = 0.0
    for rank_idx, (orig_idx, p_val) in enumerate(orden):
        factor = m - rank_idx
        p_adj = min(1.0, max(0.0, float(p_val) * factor))
        acumulado_max = max(acumulado_max, p_adj)
        ajustados[orig_idx] = acumulado_max
    return ajustados


def evaluar_escenario(
    producto: ProductoId,
    escenario: EscenarioId,
    series_por_estrategia: dict[EstrategiaId, Sequence[float]],
    indicador: str = "valor_recuperado_pct",
) -> PruebaEscenario:
    """Construye el contrato `PruebaEscenario` con Friedman, Kendall W y Wilcoxon-Holm por pares."""
    chi2, p_friedman, kendall_w = prueba_friedman_kendall(series_por_estrategia)

    resultados_crudos: list[tuple[EstrategiaId, EstrategiaId, float, float, float, float]] = []
    for est_a, est_b in PARES_ESTRATEGIAS:
        w_stat, p_raw, r_ef, pct_gana = _wilcoxon_par(
            series_por_estrategia[est_a],
            series_por_estrategia[est_b],
        )
        resultados_crudos.append((est_a, est_b, w_stat, p_raw, r_ef, pct_gana))

    p_holm = ajustar_p_holm([item[3] for item in resultados_crudos])

    pares: list[ComparacionPar] = []
    for (est_a, est_b, w_stat, _p_raw, r_ef, pct_gana), p_adj in zip(resultados_crudos, p_holm):
        pares.append(
            ComparacionPar(
                a=est_a,
                b=est_b,
                estadistico_w=w_stat,
                p_ajustado_holm=round(p_adj, 8),
                tamano_efecto_r=r_ef,
                pct_gana_a=pct_gana,
            )
        )

    return PruebaEscenario(
        producto=producto,
        escenario=escenario,
        indicador=indicador,
        friedman_chi2=round(chi2, 4),
        friedman_p=round(p_friedman, 10),
        kendall_w=round(kendall_w, 4),
        pares=pares,
    )


@dataclass
class ResultadoLMM:
    """Resultado del Modelo Lineal Mixto con réplica como intercepto aleatorio (CLAUDE.md §7)."""

    escenario: EscenarioId
    indicador: str
    intercepto_e1: float
    efecto_e2_vs_e1: float
    efecto_e3_vs_e1: float
    p_e2_vs_e1: float
    p_e3_vs_e1: float
    var_replica: float
    var_residual: float
    convergio: bool
    motor: str


def ajustar_lmm_escenario(
    escenario: EscenarioId,
    series_por_estrategia: dict[EstrategiaId, Sequence[float]],
    indicador: str = "valor_recuperado_pct",
) -> ResultadoLMM:
    """Ajusta un Modelo Lineal Mixto `valor ~ C(estrategia)` con `replica` como efecto aleatorio."""
    e1 = [float(x) for x in series_por_estrategia["E1"]]
    e2 = [float(x) for x in series_por_estrategia["E2"]]
    e3 = [float(x) for x in series_por_estrategia["E3"]]
    n = len(e1)

    m1 = sum(e1) / n if n else 0.0
    m2 = sum(e2) / n if n else 0.0
    m3 = sum(e3) / n if n else 0.0

    if _pd is not None and _smf is not None and n >= 3:
        try:
            filas: list[dict[str, Any]] = []
            for r in range(n):
                filas.append({"replica": r, "estrategia": "E1", "valor": e1[r]})
                filas.append({"replica": r, "estrategia": "E2", "valor": e2[r]})
                filas.append({"replica": r, "estrategia": "E3", "valor": e3[r]})
            df = _pd.DataFrame(filas)
            modelo = _smf.mixedlm("valor ~ C(estrategia, Treatment(reference='E1'))", df, groups=df["replica"])
            ajuste = modelo.fit(reml=True, disp=False)
            params = ajuste.fe_params
            pvals = ajuste.pvalues
            k_e2 = "C(estrategia, Treatment(reference='E1'))[T.E2]"
            k_e3 = "C(estrategia, Treatment(reference='E1'))[T.E3]"
            cov_re = float(ajuste.cov_re.iloc[0, 0]) if hasattr(ajuste.cov_re, "iloc") else 0.0
            return ResultadoLMM(
                escenario=escenario,
                indicador=indicador,
                intercepto_e1=round(float(params.get("Intercept", m1)), 4),
                efecto_e2_vs_e1=round(float(params.get(k_e2, m2 - m1)), 4),
                efecto_e3_vs_e1=round(float(params.get(k_e3, m3 - m1)), 4),
                p_e2_vs_e1=round(float(pvals.get(k_e2, 1.0)), 8),
                p_e3_vs_e1=round(float(pvals.get(k_e3, 1.0)), 8),
                var_replica=round(max(0.0, cov_re), 6),
                var_residual=round(max(0.0, float(ajuste.scale)), 6),
                convergio=bool(getattr(ajuste, "converged", True)),
                motor="statsmodels",
            )
        except Exception:
            pass

    # Estimador REML analítico exacto para diseño balanceado de bloques aleatorios (3 estrategias x n réplicas)
    k = 3
    media_global = (m1 + m2 + m3) / 3.0
    medias_rep = [(e1[r] + e2[r] + e3[r]) / 3.0 for r in range(n)]

    ss_rep = k * sum((mr - media_global) ** 2 for mr in medias_rep)
    ss_err = sum(
        (e1[r] - medias_rep[r] - (m1 - media_global)) ** 2
        + (e2[r] - medias_rep[r] - (m2 - media_global)) ** 2
        + (e3[r] - medias_rep[r] - (m3 - media_global)) ** 2
        for r in range(n)
    )
    ms_rep = ss_rep / max(1, n - 1)
    ms_err = ss_err / max(1, (n - 1) * (k - 1))

    var_residual = max(0.0, ms_err)
    var_replica = max(0.0, (ms_rep - ms_err) / k)
    se_diff = math.sqrt(2.0 * var_residual / max(1, n))

    def _p_norm(diff: float) -> float:
        if se_diff <= 1e-12:
            return 1.0 if abs(diff) <= 1e-12 else 0.0
        z = abs(diff) / se_diff
        return math.erfc(z / math.sqrt(2.0))

    return ResultadoLMM(
        escenario=escenario,
        indicador=indicador,
        intercepto_e1=round(m1, 4),
        efecto_e2_vs_e1=round(m2 - m1, 4),
        efecto_e3_vs_e1=round(m3 - m1, 4),
        p_e2_vs_e1=round(_p_norm(m2 - m1), 8),
        p_e3_vs_e1=round(_p_norm(m3 - m1), 8),
        var_replica=round(var_replica, 6),
        var_residual=round(var_residual, 6),
        convergio=True,
        motor="reml_bloques_balanceados",
    )
