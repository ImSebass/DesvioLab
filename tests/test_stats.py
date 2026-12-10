"""Pruebas de sim_core/stats.py: fallos explícitos en lugar de p = 1 (CLAUDE.md §7, T-10)."""

from __future__ import annotations

import logging
import math
import warnings

import numpy as np
import pytest

from sim_core import stats
from sim_core.contracts import PruebaEscenario, a_json, desde_json

SERIES = {
    "E1": [80.0, 82.0, 81.0, 83.0, 79.0, 84.0],
    "E2": [70.0, 71.0, 69.0, 72.0, 68.0, 73.0],
    "E3": [81.0, 82.5, 80.0, 84.0, 79.5, 85.0],
}


def test_wilcoxon_error_registra_advertencia(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def falla(*_a: object, **_k: object) -> None:
        raise ValueError("fallo numérico simulado")

    monkeypatch.setattr(stats._scipy_stats, "wilcoxon", falla)
    with caplog.at_level(logging.WARNING, logger="sim_core.stats"):
        prueba = stats.evaluar_escenario("fresa", "D3", SERIES)

    assert any("Wilcoxon falló" in r.getMessage() for r in caplog.records)
    for par in prueba.pares:
        assert par.p_ajustado_holm is None
        assert par.motivo_sin_p is not None and "ValueError" in par.motivo_sin_p
    # El contrato admite null y hace ida y vuelta JSON
    assert desde_json(PruebaEscenario, a_json(prueba)) == prueba


def test_wilcoxon_p_no_finito_es_none(monkeypatch: pytest.MonkeyPatch) -> None:
    class Res:
        pvalue = float("nan")

    monkeypatch.setattr(stats._scipy_stats, "wilcoxon", lambda *_a, **_k: Res())
    _w, p, _r, _pct, motivo = stats._wilcoxon_par([1.0, 2.0, 3.0], [0.0, 0.5, 4.0])
    assert p is None and motivo is not None and "no finito" in motivo


def test_wilcoxon_sin_diferencias_es_p1_exacto() -> None:
    """Todas las diferencias son cero: p = 1 es el resultado exacto, no un fallo."""
    _w, p, _r, _pct, motivo = stats._wilcoxon_par([1.0, 2.0, 3.0], [1.0, 2.0, 3.0])
    assert p == 1.0 and motivo is None


def test_holm_cuenta_la_prueba_fallida_en_la_familia() -> None:
    assert stats.ajustar_p_holm([0.01, None, 0.04]) == pytest.approx([0.03, None, 0.08])
    assert stats.ajustar_p_holm([0.01, 0.5, 0.04])[0] == pytest.approx(0.03)
    assert stats.ajustar_p_holm([None]) == [None]


def test_friedman_datos_insuficientes_sin_p(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING, logger="sim_core.stats"):
        prueba = stats.evaluar_escenario("fresa", "D0", {"E1": [1.0], "E2": [2.0], "E3": [3.0]})
    assert prueba.friedman_p is None and prueba.friedman_chi2 is None and prueba.kendall_w is None
    assert prueba.motivo_sin_p is not None
    assert caplog.records


def test_friedman_empate_total_es_exacto() -> None:
    iguales = {e: [50.0, 60.0, 70.0] for e in ("E1", "E2", "E3")}
    prueba = stats.evaluar_escenario("fresa", "D0", iguales)
    assert prueba.friedman_p == 1.0 and prueba.motivo_sin_p is None


def test_lmm_error_usa_estimador_analitico_y_avisa(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def falla(*_a: object, **_k: object) -> None:
        raise np.linalg.LinAlgError("matriz singular simulada")

    monkeypatch.setattr(stats._smf, "mixedlm", falla)
    with caplog.at_level(logging.WARNING, logger="sim_core.stats"):
        lmm = stats.ajustar_lmm_escenario("D3", SERIES)
    assert lmm.motor == "reml_bloques_balanceados"
    assert lmm.motivo is not None and "LinAlgError" in lmm.motivo
    assert lmm.p_e2_vs_e1 is not None and lmm.p_e2_vs_e1 < 0.05
    assert any("LMM D3" in r.getMessage() for r in caplog.records)


def test_lmm_p_no_disponible_es_none() -> None:
    """Sin varianza, statsmodels no da p finitos: se reporta None con motivo, no p = 1."""
    planas = {e: [1.0, 1.0, 1.0, 1.0] for e in ("E1", "E2", "E3")}
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        lmm = stats.ajustar_lmm_escenario("D0", planas)
    assert lmm.p_e2_vs_e1 is None and lmm.p_e3_vs_e1 is None
    assert lmm.motivo is not None and "no disponible" in lmm.motivo


def test_sin_except_exception_en_stats() -> None:
    from pathlib import Path

    texto = Path(stats.__file__).read_text(encoding="utf-8")
    assert "except Exception" not in texto


# --- FIX03 (Codex lote 2, T-10): ningún error ni caso degenerado produce un p válido ---


def test_wilcoxon_con_nan_no_da_p(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING, logger="sim_core.stats"):
        _w, p, _r, _pct, motivo = stats._wilcoxon_par([float("nan")] * 12, [0.0] * 12)
    assert p is None
    assert motivo is not None and "no finito" in motivo
    assert caplog.records


def test_friedman_error_numerico_de_scipy_da_motivo(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def falla(*_a: object, **_k: object) -> float:
        raise ValueError("fallo numérico simulado")

    monkeypatch.setattr(stats._scipy_stats.chi2, "sf", falla)
    with caplog.at_level(logging.WARNING, logger="sim_core.stats"):
        chi2, p, w, motivo = stats.prueba_friedman_kendall(
            {"E1": [1.0, 2.0], "E2": [2.0, 3.0], "E3": [3.0, 4.0]}
        )
    assert chi2 is None and p is None and w is None
    assert motivo is not None and "ValueError" in motivo
    assert caplog.records


def test_lmm_sin_replicas_no_converge_ni_da_p() -> None:
    lmm = stats.ajustar_lmm_escenario("D3", {"E1": [], "E2": [], "E3": []})
    assert lmm.convergio is False
    assert lmm.p_e2_vs_e1 is None and lmm.p_e3_vs_e1 is None
    assert lmm.motivo is not None


def test_lmm_bloques_desiguales_da_motivo_sin_excepcion() -> None:
    lmm = stats.ajustar_lmm_escenario("D3", {"E1": [1.0, 2.0], "E2": [1.0], "E3": [1.0, 2.0]})
    assert lmm.convergio is False
    assert lmm.p_e2_vs_e1 is None and lmm.p_e3_vs_e1 is None
    assert lmm.motivo is not None and "pareadas" in lmm.motivo


def test_lmm_analitico_sin_varianza_residual_no_da_p(monkeypatch: pytest.MonkeyPatch) -> None:
    """Respaldo analítico con varianza residual nula: no hay p válido (antes devolvía 0 o 1)."""

    def falla(*_a: object, **_k: object) -> None:
        raise np.linalg.LinAlgError("singular")

    monkeypatch.setattr(stats._smf, "mixedlm", falla)
    # E2 = E1 + 1 exacto en cada réplica: residuo nulo
    lmm = stats.ajustar_lmm_escenario(
        "D3", {"E1": [1.0, 2.0, 3.0], "E2": [2.0, 3.0, 4.0], "E3": [1.0, 2.0, 3.0]}
    )
    assert lmm.p_e2_vs_e1 is None and lmm.p_e3_vs_e1 is None
    assert lmm.motivo is not None and "residual" in lmm.motivo


# --- FIX03 parte 2 (opción A): empate solo con igualdad exacta, como SciPy ---


def test_wilcoxon_diferencias_pequenas_sistematicas_no_son_empate() -> None:
    from scipy.stats import wilcoxon

    _w, p, _r, pct, motivo = stats._wilcoxon_par([1e-10] * 12, [0.0] * 12)
    assert motivo is None
    assert p == pytest.approx(float(wilcoxon([1e-10] * 12, correction=True).pvalue))
    assert p < 0.001
    assert pct == 100.0  # pct_gana_a también usa igualdad exacta


def test_friedman_diferencias_pequenas_sistematicas_no_son_empate() -> None:
    from scipy.stats import friedmanchisquare

    series = {"E1": [0.0] * 12, "E2": [1e-13] * 12, "E3": [2e-13] * 12}
    _chi2, p, w, motivo = stats.prueba_friedman_kendall(series)
    assert motivo is None and w == pytest.approx(1.0)
    assert p == pytest.approx(float(friedmanchisquare(*series.values()).pvalue))
    assert p < 1e-4


def test_friedman_y_wilcoxon_igualan_a_scipy_con_empates_exactos() -> None:
    from scipy.stats import friedmanchisquare

    series = {
        "E1": [1.0, 2.0, 3.0, 4.0, 5.0],
        "E2": [1.0, 2.5, 3.0, 4.5, 6.0],
        "E3": [1.0, 2.5, 2.0, 5.0, 6.0],
    }
    _chi2, p, _w, _m = stats.prueba_friedman_kendall(series)
    assert p == pytest.approx(float(friedmanchisquare(*series.values()).pvalue))


# --- FIX12 (Codex lote 2b, T-10): nunca se publica un p de un ajuste LMM no válido ---

_K_E2 = "C(estrategia, Treatment(reference='E1'))[T.E2]"
_K_E3 = "C(estrategia, Treatment(reference='E1'))[T.E3]"


@pytest.mark.parametrize(
    ("e2", "e3"), [([1.0, 2.0, 3.0], [2.0, 3.0, 4.0]), ([0.0, 1.0, 2.0], [0.0, 1.0, 2.0])]
)
def test_lmm_residuo_nulo_en_statsmodels_no_da_p(e2: list[float], e3: list[float]) -> None:
    """Contraejemplos de Codex: diseños exactamente aditivos (varianza residual 0)."""
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        lmm = stats.ajustar_lmm_escenario("D3", {"E1": [0.0, 1.0, 2.0], "E2": e2, "E3": e3})
    assert lmm.p_e2_vs_e1 is None and lmm.p_e3_vs_e1 is None
    assert lmm.motivo is not None


def _ajuste_falso(**campos: object):  # type: ignore[no-untyped-def]
    from types import SimpleNamespace

    import pandas as pd

    base = {
        "converged": True,
        "scale": 1.0,
        "cov_re": pd.DataFrame([[1.0]]),
        "fe_params": pd.Series(dtype=float),
        "pvalues": pd.Series({_K_E2: 0.02, _K_E3: 0.03}),
    }
    base.update(campos)
    return SimpleNamespace(**base)


def _sustituir_ajuste(monkeypatch: pytest.MonkeyPatch, ajuste: object, aviso: str | None = None) -> None:
    from types import SimpleNamespace

    def fit(**_k: object) -> object:
        if aviso:
            warnings.warn(aviso, stacklevel=1)
        return ajuste

    monkeypatch.setattr(stats._smf, "mixedlm", lambda *_a, **_k: SimpleNamespace(fit=fit))


SERIES_LMM = {"E1": [1.0, 2.0, 3.0], "E2": [1.0, 3.0, 4.0], "E3": [2.0, 3.0, 3.0]}


def test_lmm_sin_convergencia_no_da_p(monkeypatch: pytest.MonkeyPatch) -> None:
    _sustituir_ajuste(monkeypatch, _ajuste_falso(converged=False))
    lmm = stats.ajustar_lmm_escenario("D3", SERIES_LMM)
    assert lmm.convergio is False
    assert lmm.p_e2_vs_e1 is None and lmm.p_e3_vs_e1 is None
    assert lmm.motivo is not None and "converg" in lmm.motivo


def test_lmm_varianza_de_replica_nula_no_da_p(monkeypatch: pytest.MonkeyPatch) -> None:
    import pandas as pd

    _sustituir_ajuste(monkeypatch, _ajuste_falso(cov_re=pd.DataFrame([[0.0]])))
    lmm = stats.ajustar_lmm_escenario("D3", SERIES_LMM)
    assert lmm.p_e2_vs_e1 is None and lmm.p_e3_vs_e1 is None
    assert lmm.motivo is not None and "réplica" in lmm.motivo


def test_lmm_ajuste_singular_no_da_p(monkeypatch: pytest.MonkeyPatch) -> None:
    _sustituir_ajuste(
        monkeypatch,
        _ajuste_falso(),
        aviso="The Hessian matrix at the estimated parameter values is not positive definite.",
    )
    lmm = stats.ajustar_lmm_escenario("D3", SERIES_LMM)
    assert lmm.p_e2_vs_e1 is None and lmm.p_e3_vs_e1 is None
    assert lmm.motivo is not None and "singular" in lmm.motivo


def test_lmm_ajuste_valido_si_publica_p(monkeypatch: pytest.MonkeyPatch) -> None:
    _sustituir_ajuste(monkeypatch, _ajuste_falso())
    lmm = stats.ajustar_lmm_escenario("D3", SERIES_LMM)
    assert (lmm.p_e2_vs_e1, lmm.p_e3_vs_e1, lmm.motivo) == (0.02, 0.03, None)


def test_lmm_analitico_varianza_de_replica_nula_no_da_p(monkeypatch: pytest.MonkeyPatch) -> None:
    """FIX12 (parte 2): la regla de varianza de réplica 0 vale también para el estimador analítico."""

    def falla(*_a: object, **_k: object) -> None:
        raise np.linalg.LinAlgError("singular")

    monkeypatch.setattr(stats._smf, "mixedlm", falla)
    # Medias por réplica idénticas → MS_rep = 0 < MS_err → varianza de réplica 0
    lmm = stats.ajustar_lmm_escenario(
        "D3", {"E1": [1.0, 3.0, 2.0], "E2": [3.0, 1.0, 2.0], "E3": [2.0, 2.0, 2.0]}
    )
    assert lmm.var_replica == 0.0
    assert lmm.p_e2_vs_e1 is None and lmm.p_e3_vs_e1 is None
    assert lmm.motivo is not None and "réplica" in lmm.motivo


# --- FIX12 (Codex lote 3): criterio de varianza nula relativo a la escala, igual en los dos motores ---

_DISENOS = {
    "valido": SERIES_LMM,
    "aditivo": {"E1": [0.0, 1.0, 2.0], "E2": [1.0, 2.0, 3.0], "E3": [2.0, 3.0, 4.0]},
    "iguales": {"E1": [0.0, 1.0, 2.0], "E2": [0.0, 1.0, 2.0], "E3": [0.0, 1.0, 2.0]},
    "sin_replica": {"E1": [1.0, 3.0, 2.0], "E2": [3.0, 1.0, 2.0], "E3": [2.0, 2.0, 2.0]},
}


def _escalar(series: dict[str, list[float]], f: float) -> dict[str, list[float]]:
    return {e: [x * f for x in v] for e, v in series.items()}


def _lmm(series: dict[str, list[float]], motor: str, monkeypatch: pytest.MonkeyPatch):  # type: ignore[no-untyped-def]
    with monkeypatch.context() as m:
        if motor == "analitico":

            def falla(*_a: object, **_k: object) -> None:
                raise np.linalg.LinAlgError("forzado")

            m.setattr(stats._smf, "mixedlm", falla)
        with np.errstate(all="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return stats.ajustar_lmm_escenario("D3", series)


@pytest.mark.parametrize("motor", ["statsmodels", "analitico"])
@pytest.mark.parametrize("diseno", list(_DISENOS))
@pytest.mark.parametrize("factor", [100.0, 0.01, 0.001])
def test_lmm_invariante_a_la_escala(
    motor: str, diseno: str, factor: float, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Reescalar la respuesta no cambia si se publica p ni su valor."""
    base = _lmm(_DISENOS[diseno], motor, monkeypatch)
    escalado = _lmm(_escalar(_DISENOS[diseno], factor), motor, monkeypatch)
    for p0, p1 in ((base.p_e2_vs_e1, escalado.p_e2_vs_e1), (base.p_e3_vs_e1, escalado.p_e3_vs_e1)):
        assert (p0 is None) == (p1 is None)
        if p0 is not None:
            assert p1 == pytest.approx(p0, abs=1e-6)
    assert (base.p_e2_vs_e1 is None) == (diseno != "valido")


@pytest.mark.parametrize("diseno", list(_DISENOS))
def test_lmm_los_dos_motores_coinciden(diseno: str, monkeypatch: pytest.MonkeyPatch) -> None:
    sm = _lmm(_DISENOS[diseno], "statsmodels", monkeypatch)
    an = _lmm(_DISENOS[diseno], "analitico", monkeypatch)
    assert sm.motor == "statsmodels" and an.motor == "reml_bloques_balanceados"
    for a, b in ((sm.p_e2_vs_e1, an.p_e2_vs_e1), (sm.p_e3_vs_e1, an.p_e3_vs_e1)):
        assert (a is None) == (b is None)
        if a is not None:
            assert a == pytest.approx(b, abs=1e-6)


def test_lmm_contraejemplo_reescalado_de_codex(monkeypatch: pytest.MonkeyPatch) -> None:
    """Codex lote 3: el diseño válido ×0,001 conservaba p en un motor y lo perdía en el otro."""
    for motor in ("statsmodels", "analitico"):
        r = _lmm(_escalar(SERIES_LMM, 0.001), motor, monkeypatch)
        assert r.p_e2_vs_e1 == pytest.approx(0.1213353, abs=1e-6)
        assert r.p_e3_vs_e1 == pytest.approx(0.1213353, abs=1e-6)


@pytest.mark.parametrize("campos", [{"scale": float("inf")}, {"scale": float("nan")}, {"cov_re": "inf"}])
def test_lmm_varianza_no_finita_no_da_p(campos: dict[str, object], monkeypatch: pytest.MonkeyPatch) -> None:
    """Codex lote 3: una varianza infinita con p finitos no se publica; tampoco el componente."""
    import pandas as pd

    if campos.get("cov_re") == "inf":
        campos = {"cov_re": pd.DataFrame([[float("inf")]])}
    _sustituir_ajuste(monkeypatch, _ajuste_falso(**campos))
    lmm = stats.ajustar_lmm_escenario("D3", SERIES_LMM)
    assert lmm.p_e2_vs_e1 is None and lmm.p_e3_vs_e1 is None
    assert lmm.motivo is not None and "no finito" in lmm.motivo
    for v in (lmm.var_residual, lmm.var_replica):
        assert v is None or math.isfinite(v)


def test_calcular_estadistico_bordes_y_no_finitos() -> None:
    """AG-H014/AG-H020: validación directa de calcular_estadistico con vacío, 1 elemento, normal y NaN/inf."""
    vacio = stats.calcular_estadistico([])
    assert vacio.media == 0.0 and vacio.de == 0.0
    uno = stats.calcular_estadistico([75.12349])
    assert uno.media == 75.1235 and uno.ic95_inf == uno.ic95_sup == 75.1235
    normal = stats.calcular_estadistico([10.0, 20.0, 30.0])
    assert normal.media == 20.0 and normal.mediana == 20.0 and normal.de == 10.0
    for bad in ([1.0, float("nan"), 3.0], [1.0, float("inf")]):
        with pytest.raises(ValueError, match="finitos"):
            stats.calcular_estadistico(bad)


def test_friedman_rechaza_menos_de_dos_estrategias() -> None:
    """AG-H020: prueba_friedman_kendall devuelve None con motivo cuando k < 2."""
    chi2, p, w, motivo = stats.prueba_friedman_kendall({"E1": [10.0, 20.0, 30.0]})
    assert chi2 is None and p is None and w is None
    assert motivo is not None and "k = 1" in motivo


def test_experimento_calcula_pruebas_con_subconjunto_sin_e3() -> None:
    """AG-H020: ejecutar_experimento_producto ejecuta pruebas si len(estrategias) >= 2 aunque falte E3."""
    from sim_core.experiments import ejecutar_experimento_producto

    exp, _ = ejecutar_experimento_producto(
        "fresa",
        replicas=3,
        escenarios=("D3",),
        estrategias=("E1", "E2", "E2R"),
    )
    assert len(exp.pruebas) == 1
    assert len(exp.pruebas[0].pares) == 3
