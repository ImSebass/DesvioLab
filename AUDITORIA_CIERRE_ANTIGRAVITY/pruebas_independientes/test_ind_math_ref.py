"""Verificación independiente matemática y numérica (adaptado de AG-AUD-06, AG-AUD-07, AG-AUD-08).

Usa scipy.integrate.solve_ivp (DOP853) como referencia ODE independiente y verifica:
1. Comparación con solve_ivp en 20 casos a dt=0.25 h (D2, lechuga, res, phi=1, X > L_P).
2. Invariantes sobre 400 corridas (balance de masa, no negatividad, finitud, Q no creciente).
3. Recortes reales sin clamping sobre 4x5x4x5 = 400 corridas y RECORTES_ACTIVOS['q'] == 0.
4. AG-H013: tau_termico_h=3.0 en D4 + E2, convergencia de t_decision entre dt=0.25 y dt=0.015625.
5. AG-H017: q0 = 0.50 exacto no rechaza en t=0 (Q < Q_min,D estricto).
"""

# ruff: noqa: E402
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from sim_core import ConfigCorrida, simular
from sim_core.disruptions import muestrear_corrida
from sim_core.extensiones import Extensiones
from sim_core.integrator import RECORTES_ACTIVOS, integrar_corrida
from sim_core.metrics import calcular_ir_trapecio
from sim_core.params import (
    ALPHA as ALPHA_PAMPLONA,
)
from sim_core.params import (
    DT_H as DT_DEFAULT_H,
)
from sim_core.params import (
    I0_KG,
    L_KM,
    L_P_KM,
    PRODUCTOS,
    Q_MIN_D,
    Q_MIN_E,
    T_REF_K,
    TAU_U_H,
    TAU_W_H,
    V0_KMH,
    obtener_producto,
)
from sim_core.params import (
    R_G_J_MOL_K as R_GASES_J_MOL_K,
)
from sim_core.params import (
    TF_H as TF_DEFAULT_H,
)
from sim_core.simulate import cinetica_del_lote
from sim_core.strategies import ControladorEstrategia


def _arrhenius_ind(k_ref: float, ea_kj: float, temp_c: float) -> float:
    t_k = temp_c + 273.15
    return k_ref * math.exp((ea_kj * 1000.0 / R_GASES_J_MOL_K) * (1.0 / T_REF_K - 1.0 / t_k))


def _solve_ivp_tramo_independiente(
    producto_id: str,
    escenario_id: str,
    estrategia_id: str,
    replica: int,
    nominal: bool = True,
) -> dict[str, float | str]:
    cfg = ConfigCorrida(
        producto=producto_id,  # type: ignore[arg-type]
        escenario=escenario_id,  # type: ignore[arg-type]
        estrategia=estrategia_id,  # type: ignore[arg-type]
        replica=replica,
        dt_h=DT_DEFAULT_H,
        tf_h=TF_DEFAULT_H,
    )
    res_sim = simular(cfg, nominal=nominal)
    muestra, perfil = muestrear_corrida(cfg, nominal=nominal)
    k_ref_real = res_sim.parametros.k_ref_h
    ea_real = res_sim.parametros.ea_kj_mol

    cortes = {0.0, TF_DEFAULT_H}
    if perfil.tiene_disrupcion:
        assert perfil.inicio_h is not None and perfil.fin_h is not None
        if 0.0 < perfil.inicio_h < TF_DEFAULT_H:
            cortes.add(perfil.inicio_h)
        if 0.0 < perfil.fin_h < TF_DEFAULT_H:
            cortes.add(perfil.fin_h)

    t_desvio = None
    for d in res_sim.decisiones:
        if d.accion_tomada == "desviar" and 0.0 <= d.t_decision_h <= TF_DEFAULT_H:
            t_desvio = d.t_decision_h
            cortes.add(t_desvio)
            break

    y = np.array([0.0, 0.0, I0_KG, muestra.q0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], dtype=float)
    delta = 1 if (t_desvio is not None and t_desvio == 0.0) else 0
    phi = 1 if y[3] < Q_MIN_D else 0
    a_e = 0
    a_d = 0
    x_desvio = 0.0 if delta == 1 else None
    t_cur = 0.0
    t_sorted = sorted(cortes)
    idx_corte = 1

    while t_cur < TF_DEFAULT_H - 1e-12:
        t_next = t_sorted[idx_corte] if idx_corte < len(t_sorted) else TF_DEFAULT_H
        if t_next <= t_cur + 1e-12:
            if t_desvio is not None and abs(t_cur - t_desvio) <= 1e-12 and delta == 0:
                delta = 1
                x_desvio = float(y[0])
                if abs(x_desvio - L_P_KM) <= 1e-12:
                    a_d = 1
                    if y[3] < Q_MIN_D:
                        phi = 1
            idx_corte += 1
            continue

        t_mid = 0.5 * (t_cur + t_next)
        c_val = perfil.capacidad_tramo_afectado(t_mid)
        k_val = _arrhenius_ind(k_ref_real, ea_real, perfil.temperatura_c(t_mid))

        def rhs(_t, s, c_v=c_val, k_v=k_val, dlt=delta, ph=phi, ae=a_e, ad=a_d):
            _x, _y, inv, q, _e, _r, _w, _se, _sr, _intp = s
            inv_pos = max(0.0, inv)
            q_pos = max(0.0, q)
            c_ef = 1.0 if _x < L_P_KM - 1e-12 else c_v
            dx = (1 - dlt) * (1 - ae) * V0_KMH * c_ef
            dy = dlt * (1 - ad) * V0_KMH
            fe = (1 - dlt) * (1 - ph) * ae * inv_pos / TAU_U_H
            fd = dlt * (1 - ph) * ad * inv_pos / TAU_U_H
            fw = ph * inv_pos / TAU_W_H
            dinv = -(fe + fd + fw)
            dq = -k_v * q_pos
            dse = fe * q_pos
            dsr = fd * q_pos
            p_dest = ALPHA_PAMPLONA if dlt == 1 else 1.0
            p_t = p_dest * inv_pos * q_pos + _se + ALPHA_PAMPLONA * _sr
            return [dx, dy, dinv, dq, fe, fd, fw, dse, dsr, p_t]

        def ev_lp(_t, s):
            return s[0] - L_P_KM

        ev_lp.terminal = True
        ev_lp.direction = 1

        def ev_buc(_t, s):
            return s[0] - L_KM

        ev_buc.terminal = True
        ev_buc.direction = 1

        def ev_pamp(_t, s, xd=x_desvio):
            dist = abs((xd if xd is not None else L_P_KM) - L_P_KM)
            return s[1] - dist

        ev_pamp.terminal = True
        ev_pamp.direction = 1

        def ev_qmin_d(_t, s):
            return s[3] - Q_MIN_D

        ev_qmin_d.terminal = True
        ev_qmin_d.direction = -1

        events = []
        if delta == 0 and a_e == 0 and y[0] < L_P_KM - 1e-9:
            events.append(ev_lp)
        if delta == 0 and a_e == 0 and y[0] < L_KM - 1e-9:
            events.append(ev_buc)
        if delta == 1 and a_d == 0:
            events.append(ev_pamp)
        if phi == 0 and a_e == 0 and a_d == 0 and y[3] > Q_MIN_D:
            events.append(ev_qmin_d)

        sol = solve_ivp(
            rhs, (t_cur, t_next), y, method="DOP853", events=events or None, rtol=1e-10, atol=1e-12
        )
        assert sol.success, sol.message
        y = sol.y[:, -1].copy()
        t_cur = float(sol.t[-1])

        if sol.t_events:
            for ev_fn, ev_times in zip(events, sol.t_events):
                if len(ev_times) > 0:
                    if ev_fn is ev_lp:
                        y[0] = L_P_KM
                    elif ev_fn is ev_buc:
                        y[0] = L_KM
                        a_e = 1
                        if y[3] < Q_MIN_E:
                            phi = 1
                    elif ev_fn is ev_pamp:
                        a_d = 1
                        if y[3] < Q_MIN_D:
                            phi = 1
                    elif ev_fn is ev_qmin_d:
                        phi = 1

        if abs(t_cur - t_next) <= 1e-11:
            if t_desvio is not None and abs(t_cur - t_desvio) <= 1e-11 and delta == 0:
                delta = 1
                x_desvio = float(y[0])
                if abs(x_desvio - L_P_KM) <= 1e-11:
                    a_d = 1
                    if y[3] < Q_MIN_D:
                        phi = 1
            idx_corte += 1

    p0 = I0_KG * muestra.q0
    ir_ref = float(y[9] / (TF_DEFAULT_H * p0))
    val_rec_ref = float(100.0 * (y[7] + ALPHA_PAMPLONA * y[8]) / p0)
    desp_ref = float(100.0 * y[6] / I0_KG)
    return {
        "diff_val_rec": abs(res_sim.indicadores.valor_recuperado_pct - val_rec_ref),
        "diff_ir": abs(res_sim.indicadores.indice_resiliencia - ir_ref),
        "diff_desp": abs(res_sim.indicadores.desperdicio_pct - desp_ref),
        "diff_q_final": abs(res_sim.serie[-1].q - float(y[3])),
        "diff_x_final": abs(res_sim.serie[-1].x_km - float(y[0])),
    }


def test_comparacion_20_casos_solve_ivp_dop853() -> None:
    casos = [
        ("fresa", "D0", "E1", 0, True),
        ("fresa", "D1", "E1", 0, True),
        ("fresa", "D1", "E2", 0, True),
        ("fresa", "D2", "E1", 0, True),
        ("fresa", "D2", "E2", 0, True),
        ("fresa", "D3", "E1", 0, True),
        ("fresa", "D3", "E2", 0, True),
        ("fresa", "D3", "E2R", 7, False),
        ("fresa", "D3", "E3", 7, False),
        ("fresa", "D4", "E1", 0, True),
        ("fresa", "D4", "E2", 0, True),
        ("lechuga", "D2", "E2", 3, False),
        ("lechuga", "D3", "E3", 5, False),
        ("res", "D3", "E1", 2, False),
        ("res", "D4", "E2", 4, False),
        ("pollo", "D3", "E1", 0, True),
        ("pollo", "D3", "E3", 2, False),
        ("pollo", "D4", "E2", 0, True),
        ("fresa", "D2", "E2", 12, False),
        ("pollo", "D2", "E2", 1, False),
    ]
    comp = [_solve_ivp_tramo_independiente(*c) for c in casos]
    assert max(float(x["diff_val_rec"]) for x in comp) < 1e-3
    assert max(float(x["diff_ir"]) for x in comp) < 1e-3
    assert max(float(x["diff_desp"]) for x in comp) < 1e-3
    assert max(float(x["diff_q_final"]) for x in comp) < 1e-5
    assert max(float(x["diff_x_final"]) for x in comp) < 1e-5


def test_invariantes_y_recortes_sin_clamp_400_corridas() -> None:
    RECORTES_ACTIVOS["q"] = 0
    for p in PRODUCTOS:
        prod_nom = obtener_producto(p)
        for d in ("D0", "D1", "D2", "D3", "D4"):
            for e in ("E1", "E2", "E2R", "E3"):
                for r in range(5):
                    cfg = ConfigCorrida(producto=p, escenario=d, estrategia=e, replica=r)  # type: ignore[arg-type]
                    muestra, perfil = muestrear_corrida(cfg)
                    prod_lote = cinetica_del_lote(prod_nom, muestra.z_k_ref, muestra.z_ea)
                    ctrl = ControladorEstrategia(
                        lote_id=f"{p}-{d}-{e}-r{r:03d}",
                        producto=p,
                        estrategia=e,  # type: ignore[arg-type]
                        semilla=cfg.semilla,
                        tau_h_operador=muestra.tau_h_h,
                        confianza_operador=muestra.confianza_operador,
                        u_aceptacion_operador=muestra.u_aceptacion_operador,
                        k_ref_decision_h=prod_nom.k_ref_h,
                    )
                    integ = integrar_corrida(
                        producto=prod_lote,
                        estrategia_ctrl=ctrl,
                        perfil=perfil,
                        q0=muestra.q0,
                        dt_h=cfg.dt_h,
                        tf_h=cfg.tf_h,
                        producto_decision=prod_nom,
                    )
                    ef = integ.estado_final
                    assert integ.recortes_q == 0
                    assert abs((ef[2] + ef[4] + ef[5] + ef[6]) - I0_KG) < 1e-9 * I0_KG
                    assert all(v >= -1e-12 and math.isfinite(v) for v in ef)
                    p0 = I0_KG * muestra.q0
                    val_raw = 100.0 * (ef[7] + ALPHA_PAMPLONA * ef[8]) / p0
                    desp_raw = 100.0 * ef[6] / I0_KG
                    ir_raw = calcular_ir_trapecio(integ.serie, cfg.tf_h, p0=p0)
                    assert -1e-9 <= val_raw <= 100.0 + 1e-9
                    assert -1e-9 <= desp_raw <= 100.0 + 1e-9
                    assert -1e-9 <= ir_raw <= 1.0 + 1e-9
    assert RECORTES_ACTIVOS["q"] == 0


def test_ag_h013_inercia_termica_biseccion_y_rk4_convergen() -> None:
    """AG-H013: pollo D4+E2 con tau_termico_h=3.0 y q0=0.78 converge en < 1e-4 h."""
    ext = Extensiones(tau_termico_h=3.0)
    r_base = simular(
        ConfigCorrida(producto="pollo", escenario="D4", estrategia="E2", q0=0.78, dt_h=0.25),
        nominal=True,
        extensiones=ext,
    )
    r_fino = simular(
        ConfigCorrida(producto="pollo", escenario="D4", estrategia="E2", q0=0.78, dt_h=0.015625),
        nominal=True,
        extensiones=ext,
    )
    assert r_base.decisiones and r_fino.decisiones
    assert abs(r_base.decisiones[0].t_decision_h - r_fino.decisiones[0].t_decision_h) < 1e-4
    assert abs(r_base.indicadores.valor_recuperado_pct - r_fino.indicadores.valor_recuperado_pct) < 1e-3


def test_ag_h017_q0_050_frontera_estricta() -> None:
    """AG-H017: q0 = 0.50 exacto no rechaza en t = 0."""
    res = simular(ConfigCorrida(producto="fresa", escenario="D0", estrategia="E1", q0=0.50), nominal=True)
    assert res.serie[0].phi == 0
    rechazos = [ev for ev in res.eventos if ev.tipo == "rechazo"]
    assert rechazos and rechazos[0].t_h > 0.0
