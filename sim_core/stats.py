"""Pruebas estadísticas no paramétricas, tamaños del efecto y modelo lineal mixto (CLAUDE.md §7).

Implementa:
- Resumen descriptivo `Estadistico` (media, desviación estándar, IC 95 %, mediana).
- Prueba de Friedman sobre bloques pareados por réplica (k = 3 o 4 estrategias; E2R desde T-56) y W de Kendall.
- Comparaciones por pares con prueba de rangos con signo de Wilcoxon, corrección de Holm
  y correlación rango-biserial de pares emparejados `r`.
- Modelo Lineal Mixto (LMM, réplica como efecto aleatorio) con `statsmodels` (y estimador
  REML analítico de bloques balanceados si el ajuste de statsmodels falla, registrado en el log).

Pruebas que fallan (CLAUDE.md §7, T-10): el p-valor es `None` con un motivo y un
`logging.warning`; nunca se sustituye por p = 1. SciPy, pandas y statsmodels son dependencias
base del paquete (pyproject.toml), así que no hay respaldos de importación.
"""

from __future__ import annotations

import logging
import math
import warnings
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as _pd  # type: ignore[import-untyped]
import statsmodels.formula.api as _smf  # type: ignore[import-untyped]
from scipy import stats as _scipy_stats  # type: ignore[import-untyped]

from sim_core.contracts import (
    ComparacionPar,
    EscenarioId,
    Estadistico,
    EstrategiaId,
    ProductoId,
    PruebaEscenario,
)

logger = logging.getLogger(__name__)

# Errores numéricos esperables de SciPy/statsmodels que se reportan como p = None (CLAUDE.md §7)
_ERRORES_NUMERICOS = (ValueError, ArithmeticError, np.linalg.LinAlgError)


# Orden canónico de las estrategias (CLAUDE.md §6 y §7): E2R se compara con E1 y E2, y E3 con las tres
ORDEN_ESTRATEGIAS: tuple[EstrategiaId, ...] = ("E1", "E2", "E2R", "E3")


def estrategias_presentes(
    series_por_estrategia: dict[EstrategiaId, Sequence[float]],
) -> tuple[EstrategiaId, ...]:
    """Estrategias con datos, en el orden canónico."""
    return tuple(e for e in ORDEN_ESTRATEGIAS if e in series_por_estrategia)


def pares_estrategias(presentes: Sequence[EstrategiaId]) -> list[tuple[EstrategiaId, EstrategiaId]]:
    """Comparaciones por pares (a, b): primero cada una frente a E1, luego frente a E2 y luego frente a E2R.

    Con E1, E2 y E3 son 3 pares; con E2R, 6 (CLAUDE.md §7, T-56).
    """
    return [(a, b) for i, b in enumerate(presentes) for a in presentes[i + 1 :]]


def _cuantil_t_975(gl: int) -> float:
    """Cuantil t_{0.975, gl} para intervalos de confianza al 95 %."""
    if gl <= 0:
        return 0.0
    return float(_scipy_stats.t.ppf(0.975, df=gl))


def calcular_estadistico(valores: Sequence[float]) -> Estadistico:
    """Calcula media, desviación estándar muestral, IC 95 % y mediana."""
    datos = [float(v) for v in valores]
    if not all(math.isfinite(v) for v in datos):
        raise ValueError("calcular_estadistico requiere valores finitos")
    n = len(datos)
    if n == 0:
        return Estadistico(media=0.0, de=0.0, ic95_inf=0.0, ic95_sup=0.0, mediana=0.0)

    media = sum(datos) / n
    ordenados = sorted(datos)
    mediana = ordenados[n // 2] if n % 2 == 1 else 0.5 * (ordenados[n // 2 - 1] + ordenados[n // 2])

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


def _rangos_con_empates(valores: Sequence[float]) -> tuple[list[float], list[int]]:
    """Calcula rangos promedio (1..n) y tamaños de grupos empatados."""
    n = len(valores)
    pares = sorted(enumerate(valores), key=lambda item: item[1])
    rangos = [0.0] * n
    grupos_empate: list[int] = []

    i = 0
    while i < n:
        j = i + 1
        # Empate solo con igualdad exacta, como SciPy (CLAUDE.md §7, FIX03 opción A)
        while j < n and pares[j][1] == pares[i][1]:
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
) -> tuple[float | None, float | None, float | None, str | None]:
    """Ejecuta la prueba de Friedman y calcula W de Kendall sobre las k estrategias pareadas por réplica.

    Devuelve (chi2_friedman, p_valor, kendall_w, motivo_sin_p). Si la prueba no puede calcularse,
    los tres primeros son None y `motivo_sin_p` explica por qué (CLAUDE.md §7).
    """
    estrategias = estrategias_presentes(series_por_estrategia)
    listas = [[float(v) for v in series_por_estrategia[e]] for e in estrategias]
    k = len(estrategias)
    if k < 2:
        motivo = f"Friedman requiere al menos 2 estrategias (k = {k})"
        logger.warning(motivo)
        return None, None, None, motivo
    n = len(listas[0]) if listas else 0
    if n < 2 or any(len(lst) != n for lst in listas):
        motivo = f"Friedman requiere al menos 2 réplicas pareadas por estrategia (n = {n})"
        logger.warning(motivo)
        return None, None, None, motivo
    if not all(math.isfinite(v) for lst in listas for v in lst):
        motivo = "Friedman no se calcula: hay valores no finitos"
        logger.warning(motivo)
        return None, None, None, motivo

    # Verificar si todas las estrategias son idénticas en todas las réplicas (p. ej. en D0)
    todas_iguales = all(
        max(listas[c][r] for c in range(k)) == min(listas[c][r] for c in range(k)) for r in range(n)
    )
    if todas_iguales:
        # Resultado exacto, no un fallo: ninguna estrategia difiere en ninguna réplica
        return 0.0, 1.0, 0.0, None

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
    if denom <= 0.0:
        # Empate total en cada bloque (ya cubierto por todas_iguales): resultado exacto
        return 0.0, 1.0, 0.0, None

    chi2 = max(0.0, num / denom)
    kendall_w = max(0.0, min(1.0, chi2 / (n * (k - 1))))

    try:
        p_val = float(_scipy_stats.chi2.sf(chi2, df=k - 1))
    except _ERRORES_NUMERICOS as exc:
        # FIX03: el fallo de SciPy se reporta como prueba sin p (CLAUDE.md §7), no aborta el análisis
        motivo = f"Friedman falló ({type(exc).__name__}: {exc})"
        logger.warning(motivo)
        return None, None, None, motivo
    if not math.isfinite(p_val):
        motivo = f"Friedman devolvió un p no finito ({p_val})"
        logger.warning(motivo)
        return None, None, None, motivo

    return chi2, max(0.0, min(1.0, p_val)), kendall_w, None


def _wilcoxon_par(
    valores_a: Sequence[float],
    valores_b: Sequence[float],
) -> tuple[float, float | None, float, float, str | None]:
    """Prueba de rangos con signo de Wilcoxon para muestras pareadas (A vs B).

    Devuelve (estadistico_w, p_valor_crudo, tamano_efecto_r, pct_gana_a, motivo_sin_p).
    Si la prueba falla, `p_valor_crudo` es None, `motivo_sin_p` lo explica y se registra
    una advertencia (CLAUDE.md §7); nunca se devuelve p = 1 por un fallo.
    """
    n_total = len(valores_a)
    if n_total == 0 or len(valores_b) != n_total:
        motivo = f"Wilcoxon requiere muestras pareadas no vacías (n_a = {n_total}, n_b = {len(valores_b)})"
        logger.warning(motivo)
        return 0.0, None, 0.0, 0.0, motivo

    diffs = [float(a) - float(b) for a, b in zip(valores_a, valores_b)]
    if not all(math.isfinite(d) for d in diffs):
        # FIX03: un NaN no es una diferencia nula; la prueba no se calcula
        motivo = "Wilcoxon no se calcula: hay valores no finitos"
        logger.warning(motivo)
        return 0.0, None, 0.0, 0.0, motivo
    # Igualdad exacta (CLAUDE.md §7): la resolución la fija el redondeo de metrics.py
    gana_a = sum(1 for d in diffs if d > 0.0)
    pct_gana_a = 100.0 * gana_a / n_total

    no_cero = [d for d in diffs if d != 0.0]
    n_ef = len(no_cero)
    if n_ef == 0:
        # Resultado exacto, no un fallo: todas las diferencias pareadas son cero
        return 0.0, 1.0, 0.0, round(pct_gana_a, 2), None

    abs_diffs = [abs(d) for d in no_cero]
    rangos, _empates = _rangos_con_empates(abs_diffs)

    r_pos = sum(r for r, d in zip(rangos, no_cero) if d > 0.0)
    r_neg = sum(r for r, d in zip(rangos, no_cero) if d < 0.0)
    w_stat = min(r_pos, r_neg)

    suma_total_rangos = r_pos + r_neg
    r_biserial = abs(r_pos - r_neg) / suma_total_rangos if suma_total_rangos > 0.0 else 0.0

    motivo: str | None = None
    p_val: float | None
    try:
        res = _scipy_stats.wilcoxon(no_cero, zero_method="wilcox", correction=True)
        p_val = float(res.pvalue)
    except _ERRORES_NUMERICOS as exc:
        p_val = None
        motivo = f"Wilcoxon falló ({type(exc).__name__}: {exc})"
    else:
        if not math.isfinite(p_val):
            motivo = f"Wilcoxon devolvió un p no finito ({p_val})"
            p_val = None
    if motivo is not None:
        logger.warning("%s; n efectivo = %d", motivo, n_ef)

    return (
        round(w_stat, 4),
        None if p_val is None else max(0.0, min(1.0, p_val)),
        round(max(0.0, min(1.0, r_biserial)), 4),
        round(pct_gana_a, 2),
        motivo,
    )


def ajustar_p_holm(p_valores: Sequence[float | None]) -> list[float | None]:
    """Aplica la corrección secuencial de Holm-Bonferroni a una lista de p-valores.

    Un p None (prueba fallida) cuenta en la familia como p = 1, para no relajar la corrección
    de las demás, y su p ajustado sigue siendo None (CLAUDE.md §7).
    """
    m = len(p_valores)
    if m == 0:
        return []
    efectivos = [1.0 if p is None else float(p) for p in p_valores]
    orden = sorted(enumerate(efectivos), key=lambda item: item[1])
    ajustados: list[float | None] = [0.0] * m
    acumulado_max = 0.0
    for rank_idx, (orig_idx, p_val) in enumerate(orden):
        factor = m - rank_idx
        p_adj = min(1.0, max(0.0, p_val * factor))
        acumulado_max = max(acumulado_max, p_adj)
        ajustados[orig_idx] = None if p_valores[orig_idx] is None else acumulado_max
    return ajustados


def evaluar_escenario(
    producto: ProductoId,
    escenario: EscenarioId,
    series_por_estrategia: dict[EstrategiaId, Sequence[float]],
    indicador: str = "valor_recuperado_pct",
) -> PruebaEscenario:
    """Construye el contrato `PruebaEscenario` con Friedman, Kendall W y Wilcoxon-Holm por pares."""
    chi2, p_friedman, kendall_w, motivo_friedman = prueba_friedman_kendall(series_por_estrategia)

    crudos = [
        (est_a, est_b, *_wilcoxon_par(series_por_estrategia[est_a], series_por_estrategia[est_b]))
        for est_a, est_b in pares_estrategias(estrategias_presentes(series_por_estrategia))
    ]
    p_holm = ajustar_p_holm([item[3] for item in crudos])

    pares: list[ComparacionPar] = []
    for (est_a, est_b, w_stat, _p_raw, r_ef, pct_gana, motivo), p_adj in zip(crudos, p_holm, strict=True):
        pares.append(
            ComparacionPar(
                a=est_a,
                b=est_b,
                estadistico_w=w_stat,
                p_ajustado_holm=None if p_adj is None else round(p_adj, 8),
                tamano_efecto_r=r_ef,
                pct_gana_a=pct_gana,
                motivo_sin_p=motivo,
            )
        )

    return PruebaEscenario(
        producto=producto,
        escenario=escenario,
        indicador=indicador,
        friedman_chi2=None if chi2 is None else round(chi2, 4),
        friedman_p=None if p_friedman is None else round(p_friedman, 10),
        kendall_w=None if kendall_w is None else round(kendall_w, 4),
        pares=pares,
        motivo_sin_p=motivo_friedman,
    )


# FIX12 (Codex lote 3): un componente de varianza es nulo si vale ≤ TOL × varianza de la respuesta.
# Criterio relativo, invariante a la escala de los datos e igual para los dos motores (CLAUDE.md §7).
TOL_VARIANZA_RELATIVA = 1e-6


def _publicar_varianza(v: float) -> float | None:
    return round(max(0.0, v), 6) if math.isfinite(v) else None


def _componentes_no_validos(var_residual: float, var_replica: float, var_respuesta: float) -> list[str]:
    """Motivos por los que el ajuste LMM no es válido para publicar p (lista vacía si es válido)."""
    if not all(math.isfinite(v) for v in (var_residual, var_replica, var_respuesta)):
        return ["componente de varianza no finito"]
    if var_respuesta <= 0.0:
        return ["la respuesta no tiene variabilidad"]
    umbral = TOL_VARIANZA_RELATIVA * var_respuesta
    motivos = []
    if var_residual <= umbral:
        motivos.append(f"varianza residual 0 (≤ {TOL_VARIANZA_RELATIVA:g} × varianza de la respuesta)")
    if var_replica <= umbral:
        motivos.append(f"varianza de réplica 0 (≤ {TOL_VARIANZA_RELATIVA:g} × varianza de la respuesta)")
    return motivos


def _varianza_muestral(valores: Sequence[float]) -> float:
    if not all(math.isfinite(v) for v in valores):
        raise ValueError("_varianza_muestral requiere valores finitos")
    n = len(valores)
    if n < 2:
        return 0.0
    media = sum(valores) / n
    return sum((v - media) ** 2 for v in valores) / (n - 1)


@dataclass
class ResultadoLMM:
    """Resultado del Modelo Lineal Mixto con réplica como intercepto aleatorio (CLAUDE.md §7)."""

    escenario: EscenarioId
    indicador: str
    intercepto_e1: float
    efecto_e2_vs_e1: float
    efecto_e3_vs_e1: float
    p_e2_vs_e1: float | None
    p_e3_vs_e1: float | None
    var_replica: float | None  # None si el componente no es finito (FIX12)
    var_residual: float | None
    convergio: bool
    motor: str
    motivo: str | None = None  # por qué falta un p o por qué se usó el estimador analítico (CLAUDE.md §7)
    # T-56: efecto de E2R frente a E1 (None si el diseño no incluye E2R)
    efecto_e2r_vs_e1: float | None = None
    p_e2r_vs_e1: float | None = None


def _resultado_lmm(
    escenario: EscenarioId,
    indicador: str,
    intercepto: float,
    efectos: dict[EstrategiaId, float],
    pvals: dict[EstrategiaId, float | None],
    var_replica: float | None,
    var_residual: float | None,
    convergio: bool,
    motor: str,
    motivo: str | None,
) -> ResultadoLMM:
    return ResultadoLMM(
        escenario=escenario,
        indicador=indicador,
        intercepto_e1=round(intercepto, 4),
        efecto_e2_vs_e1=round(efectos.get("E2", 0.0), 4),
        efecto_e3_vs_e1=round(efectos.get("E3", 0.0), 4),
        p_e2_vs_e1=pvals.get("E2"),
        p_e3_vs_e1=pvals.get("E3"),
        var_replica=var_replica,
        var_residual=var_residual,
        convergio=convergio,
        motor=motor,
        motivo=motivo,
        efecto_e2r_vs_e1=round(efectos["E2R"], 4) if "E2R" in efectos else None,
        p_e2r_vs_e1=pvals.get("E2R"),
    )


def ajustar_lmm_escenario(
    escenario: EscenarioId,
    series_por_estrategia: dict[EstrategiaId, Sequence[float]],
    indicador: str = "valor_recuperado_pct",
) -> ResultadoLMM:
    """Ajusta un Modelo Lineal Mixto `valor ~ C(estrategia)` con `replica` como efecto aleatorio.

    Con E1, E2, E3 y, si está, E2R (T-56); los efectos son frente a E1.
    """
    presentes = estrategias_presentes(series_por_estrategia)
    otras = [e for e in presentes if e != "E1"]
    series = {e: [float(x) for x in series_por_estrategia[e]] for e in presentes}
    n = len(series.get("E1", []))

    # FIX03: sin bloques estimables no hay ajuste, ni convergencia, ni p (CLAUDE.md §7)
    motivo_invalido: str | None = None
    if "E1" not in series or any(len(v) != n for v in series.values()):
        motivo_invalido = f"LMM requiere réplicas pareadas (n = {[len(v) for v in series.values()]})"
    elif n < 2:
        motivo_invalido = f"LMM requiere al menos 2 réplicas pareadas (n = {n})"
    elif not all(math.isfinite(v) for vs in series.values() for v in vs):
        motivo_invalido = "LMM no se ajusta: hay valores no finitos"
    if motivo_invalido is not None:
        logger.warning("LMM %s: %s", escenario, motivo_invalido)

        def _media(xs: list[float]) -> float:
            finitos = [x for x in xs if math.isfinite(x)]
            return sum(finitos) / len(finitos) if finitos else 0.0

        m1 = _media(series.get("E1", []))
        return _resultado_lmm(
            escenario,
            indicador,
            m1,
            {e: _media(series[e]) - m1 for e in otras},
            dict.fromkeys(otras),
            0.0,
            0.0,
            False,
            "ninguno",
            motivo_invalido,
        )

    medias = {e: sum(series[e]) / n for e in presentes}
    var_respuesta = _varianza_muestral([v for e in presentes for v in series[e]])
    motivo_respaldo: str | None = None
    if n < 3:
        motivo_respaldo = f"statsmodels no se ajusta con n = {n} < 3 réplicas"
        logger.warning("LMM %s: %s", escenario, motivo_respaldo)
    else:
        try:
            filas: list[dict[str, Any]] = [
                {"replica": r, "estrategia": e, "valor": series[e][r]} for r in range(n) for e in presentes
            ]
            df = _pd.DataFrame(filas)
            modelo = _smf.mixedlm(
                "valor ~ C(estrategia, Treatment(reference='E1'))", df, groups=df["replica"]
            )
            with warnings.catch_warnings(record=True) as avisos:
                warnings.simplefilter("always")
                ajuste = modelo.fit(reml=True, disp=False)
            params = ajuste.fe_params
            pvals_sm = ajuste.pvalues
            cov_re = float(ajuste.cov_re.iloc[0, 0]) if hasattr(ajuste.cov_re, "iloc") else math.nan
            pvals: dict[EstrategiaId, float | None] = {}
            efectos: dict[EstrategiaId, float] = {}
            motivos: list[str] = []
            for nombre in otras:
                clave = f"C(estrategia, Treatment(reference='E1'))[T.{nombre}]"
                efectos[nombre] = float(params.get(clave, medias[nombre] - medias["E1"]))
                valor = float(pvals_sm[clave]) if clave in pvals_sm.index else math.nan
                if math.isfinite(valor):
                    pvals[nombre] = round(valor, 8)
                else:
                    pvals[nombre] = None
                    motivos.append(f"p de {nombre} vs E1 no disponible en statsmodels ({valor})")
            # FIX12: nunca se publica un p de un ajuste no válido (CLAUDE.md §7)
            convergio = bool(getattr(ajuste, "converged", True))
            invalidez: list[str] = []
            if not convergio:
                invalidez.append("el ajuste de statsmodels no convergió")
            escala = float(ajuste.scale)
            invalidez.extend(_componentes_no_validos(escala, cov_re, var_respuesta))
            textos = " ".join(str(a.message) for a in avisos).lower()
            if any(s in textos for s in ("singular", "positive definite", "hessian")):
                invalidez.append("ajuste singular (Hessiana no definida positiva)")
            if invalidez:
                pvals = dict.fromkeys(otras)
                motivos = [*motivos, *invalidez]
            motivo_lmm = "; ".join(motivos) or None
            if motivo_lmm:
                logger.warning("LMM %s: %s", escenario, motivo_lmm)
            return _resultado_lmm(
                escenario,
                indicador,
                float(params.get("Intercept", medias["E1"])),
                efectos,
                pvals,
                _publicar_varianza(cov_re),
                _publicar_varianza(escala),
                convergio,
                "statsmodels",
                motivo_lmm,
            )
        except _ERRORES_NUMERICOS as exc:
            motivo_respaldo = (
                f"statsmodels falló ({type(exc).__name__}: {exc}); se usa el estimador analítico"
            )
            logger.warning("LMM %s: %s", escenario, motivo_respaldo)

    # Estimador REML analítico exacto para diseño balanceado de bloques aleatorios (k estrategias x n réplicas)
    k = len(presentes)
    media_global = sum(medias.values()) / k
    medias_rep = [sum(series[e][r] for e in presentes) / k for r in range(n)]

    ss_rep = k * sum((mr - media_global) ** 2 for mr in medias_rep)
    ss_err = sum(
        (series[e][r] - medias_rep[r] - (medias[e] - media_global)) ** 2 for r in range(n) for e in presentes
    )
    ms_rep = ss_rep / max(1, n - 1)
    ms_err = ss_err / max(1, (n - 1) * (k - 1))

    var_residual = max(0.0, ms_err)
    var_replica = max(0.0, (ms_rep - ms_err) / k)

    pvals_a: dict[EstrategiaId, float | None] = dict.fromkeys(otras)
    # FIX03/FIX12: mismo criterio relativo que la ruta de statsmodels; sin p si un componente es nulo
    # o no finito (no se inventa p = 0 o 1)
    no_validos = _componentes_no_validos(var_residual, var_replica, var_respuesta)
    motivo_p = f"{'; '.join(no_validos)}: el estimador analítico no da p" if no_validos else None
    if motivo_p is not None:
        motivo_respaldo = f"{motivo_respaldo}; {motivo_p}" if motivo_respaldo else motivo_p
        logger.warning("LMM %s: %s", escenario, motivo_p)
    else:
        se_diff = math.sqrt(2.0 * var_residual / n)
        for e in otras:
            pvals_a[e] = round(math.erfc(abs(medias[e] - medias["E1"]) / se_diff / math.sqrt(2.0)), 8)

    return _resultado_lmm(
        escenario,
        indicador,
        medias["E1"],
        {e: medias[e] - medias["E1"] for e in otras},
        pvals_a,
        _publicar_varianza(var_replica),
        _publicar_varianza(var_residual),
        True,
        "reml_bloques_balanceados",
        motivo_respaldo,
    )
