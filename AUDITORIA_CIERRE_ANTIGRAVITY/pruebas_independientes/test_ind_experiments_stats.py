"""Verificación independiente de reproducibilidad experimental y estadística (adaptado de AG-AUD-09, AG-AUD-10).

Comprueba ausencia de NaN/inf en web/public/data/, reproducibilidad exacta de r007,
verificación estadística independiente (SciPy / statsmodels) y los bordes corregidos en AG-H020.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats as sp_stats
from statsmodels.formula.api import mixedlm

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from sim_core.contracts import a_dict, desde_dict  # noqa: E402
from sim_core.experiments import ejecutar_experimento_producto  # noqa: E402
from sim_core.stats import ajustar_lmm_escenario, calcular_estadistico, prueba_friedman_kendall  # noqa: E402


def _check_no_nan_inf(obj, path: str = "") -> list[str]:
    bad: list[str] = []
    if isinstance(obj, float):
        if not math.isfinite(obj):
            bad.append(f"{path}={obj}")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            bad.extend(_check_no_nan_inf(v, f"{path}.{k}"))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            bad.extend(_check_no_nan_inf(v, f"{path}[{i}]"))
    return bad


def _holm_ind(p_vals: list[float | None]) -> list[float | None]:
    m = len(p_vals)
    indexed = sorted([(i, 1.0 if p is None else p) for i, p in enumerate(p_vals)], key=lambda x: x[1])
    out: list[float | None] = [None] * m
    running_max = 0.0
    for rank, (orig_i, p_val) in enumerate(indexed):
        adj = min(1.0, (m - rank) * p_val)
        running_max = max(running_max, adj)
        out[orig_i] = None if p_vals[orig_i] is None else round(running_max, 6)
    return out


def test_web_public_data_sin_no_finitos() -> None:
    web_data = REPO / "web" / "public" / "data"
    json_files = sorted(web_data.rglob("*.json"))
    assert len(json_files) > 100
    for jf in json_files:
        data = json.loads(jf.read_text(encoding="utf-8"))
        assert _check_no_nan_inf(data, jf.name) == []


def test_experimentos_y_estadistica_independiente() -> None:
    web_data = REPO / "web" / "public" / "data"
    for prod in ("fresa", "lechuga", "res", "pollo"):
        exp = json.loads((web_data / "experimentos" / f"{prod}.json").read_text(encoding="utf-8"))
        exp_live, corr_live = ejecutar_experimento_producto(prod)  # type: ignore[arg-type]
        assert exp_live.celdas == [desde_dict(type(exp_live.celdas[0]), c) for c in exp["celdas"]]

        for esc in ("D0", "D1", "D2", "D3", "D4"):
            corr_pe = [c for c in corr_live if c.config.escenario == esc]
            vals_by_est = {
                est: [
                    float(c.indicadores.valor_recuperado_pct)
                    for c in sorted(
                        [x for x in corr_pe if x.config.estrategia == est], key=lambda x: x.config.replica
                    )
                ]
                for est in ("E1", "E2", "E2R", "E3")
            }
            for cel in [c for c in exp["celdas"] if c["escenario"] == esc]:
                vals = vals_by_est[cel["estrategia"]]
                pub_est = cel["valor_recuperado_pct"]
                assert abs(pub_est["media"] - round(float(np.mean(vals)), 4)) <= 2e-4
                assert abs(pub_est["mediana"] - round(float(np.median(vals)), 4)) <= 2e-4
                assert abs(pub_est["de"] - round(float(np.std(vals, ddof=1)), 4)) <= 2e-4

            pr_pub = next(
                p
                for p in exp["pruebas"]
                if p["escenario"] == esc and p["indicador"] == "valor_recuperado_pct"
            )
            e1_v, e2_v, e2r_v, e3_v = (
                vals_by_est["E1"],
                vals_by_est["E2"],
                vals_by_est["E2R"],
                vals_by_est["E3"],
            )
            if not all(e1_v[i] == e2_v[i] == e2r_v[i] == e3_v[i] for i in range(len(e1_v))):
                stat_f, _ = sp_stats.friedmanchisquare(e1_v, e2_v, e2r_v, e3_v)
                assert abs(pr_pub["friedman_chi2"] - float(stat_f)) <= 1e-2

            raw_p: list[float | None] = []
            for par in pr_pub["pares"]:
                diffs = [
                    a - b for a, b in zip(vals_by_est[par["a"]], vals_by_est[par["b"]]) if abs(a - b) > 1e-12
                ]
                if not diffs:
                    raw_p.append(1.0)
                else:
                    _, w_p = sp_stats.wilcoxon(diffs, zero_method="wilcox", correction=True)
                    raw_p.append(float(w_p))
            adj = _holm_ind(raw_p)
            for par, adj_p in zip(pr_pub["pares"], adj):
                if par["p_ajustado_holm"] is not None and adj_p is not None:
                    assert abs(par["p_ajustado_holm"] - adj_p) <= 1e-3

            if prod == "fresa" and esc == "D3":
                rows_lmm = [
                    {"estrategia": est_id, "replica": rep_i, "valor": val}
                    for est_id in ("E1", "E2", "E2R", "E3")
                    for rep_i, val in enumerate(vals_by_est[est_id])
                ]
                mod = mixedlm(
                    "valor ~ C(estrategia, Treatment(reference='E1'))",
                    pd.DataFrame(rows_lmm),
                    groups=pd.DataFrame(rows_lmm)["replica"],
                ).fit(reml=True)
                lmm_sim = a_dict(ajustar_lmm_escenario("D3", vals_by_est, indicador="valor_recuperado_pct"))
                assert abs(lmm_sim["intercepto_e1"] - float(mod.fe_params["Intercept"])) < 1e-3


def test_ag_h020_bordes_stats_y_experimentos() -> None:
    """AG-H020: NaN en calcular_estadistico lanza ValueError y Friedman con k=1 devuelve None."""
    chi2, p, w, motivo = prueba_friedman_kendall({"E1": [1.0, 2.0, 3.0]})
    assert chi2 is None and p is None and w is None and motivo is not None
    with pytest.raises(ValueError, match="finitos"):
        calcular_estadistico([1.0, float("nan"), 3.0])
