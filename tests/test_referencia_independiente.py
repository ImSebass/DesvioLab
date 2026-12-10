"""Referencia numérica independiente en Python para E1 y E2 nominales (DL-10).

IMPORTANTE: esto **no** es una validación con Vensim ni con Simulink/MATLAB (no están instalados). Es un
segundo modelo, escrito aquí a partir de las ecuaciones (1)–(11) y (7') de CLAUDE.md §3, que:

- no importa `sim_core.model`, `sim_core.integrator`, `sim_core.strategies` ni `sim_core.metrics`; solo toma
  constantes y catálogos de `sim_core.params` (más `simular`, el objeto que se compara);
- integra con `scipy.integrate.solve_ivp` (LSODA, rtol = 1e-10, atol = 1e-12) por tramos de régimen constante,
  con eventos terminales localizados por el propio solver: cruce de L_P, llegada a Bucaramanga (X = L), llegada
  a Pamplona (Y = |X(t_δ) − L_P|), cruce de Q_min,D y la decisión de E2 con la Q_est «miope» (7');
- acumula el IR de la ecuación (8) como un estado más (∫ P/P0 dt), sin regla del trapecio.

Se compara con `simular(..., nominal=True)`: indicadores finales, Q(t) en la malla común de la serie del
simulador, los demás estados y los instantes de los eventos. Tolerancia relativa 1e-3 (CLAUDE.md §8);
las desviaciones conocidas están documentadas en `docs/02_modelo_matematico/verificacion_numerica.md`.

Caso nominal (CLAUDE.md §2 y §5): Q0 = 0,85, inicio de la disrupción a las 2 h, duración nominal del escenario,
cinética nominal del producto, ε = 0.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import pytest
from scipy.integrate import solve_ivp

from sim_core.contracts import ConfigCorrida, EscenarioId, EstrategiaId, ProductoId
from sim_core.params import (
    ALPHA,
    CELSIUS_A_KELVIN,
    ESCENARIOS,
    I0_KG,
    L_KM,
    L_P_KM,
    PRODUCTOS,
    Q0_NOMINAL,
    Q_D,
    Q_MIN_D,
    Q_MIN_E,
    R_G_J_MOL_K,
    T_REF_C,
    TAU_U_H,
    TAU_W_H,
    TF_H,
    V0_KMH,
)
from sim_core.simulate import simular

INICIO_NOMINAL_H = 2.0
RTOL_COMPARACION = 1e-3

# índices del vector de estado de la referencia
X, Y, I_, Q, E, R, W, SE, SR, IRI = range(10)


@dataclass
class Segmento:
    t_ini: float
    t_fin: float
    sol: object  # OdeSolution de scipy


@dataclass
class Referencia:
    segmentos: list[Segmento] = field(default_factory=list)
    final: np.ndarray = field(default_factory=lambda: np.zeros(10))
    eventos: dict[str, float] = field(default_factory=dict)
    q0: float = Q0_NOMINAL

    def estado(self, t: float) -> np.ndarray:
        for s in self.segmentos:
            if s.t_ini - 1e-9 <= t <= s.t_fin + 1e-9:
                return np.asarray(s.sol(min(max(t, s.t_ini), s.t_fin)))
        raise ValueError(f"t={t} fuera de la referencia")

    def indicadores(self) -> dict[str, float]:
        y = self.final
        e, r, w, se, sr = y[E], y[R], y[W], y[SE], y[SR]
        valor = 100.0 * (se + ALPHA * sr) / (I0_KG * self.q0)
        masa = e + r
        qm = (se + sr) / masa if masa > 1e-6 else None
        return {
            "valor_recuperado_pct": min(100.0, max(0.0, valor)),
            "desperdicio_pct": 100.0 * w / I0_KG,
            "inventario_aprovechado_pct": 100.0 * masa / I0_KG,
            "indice_resiliencia": y[IRI],
            "perdida_calidad_pp": 100.0 * (self.q0 - qm) if qm is not None else 100.0 * self.q0,
        }


def _k(temp_c: float, k_ref: float, ea_kj: float) -> float:
    """Ecuación (2) con T en kelvin."""
    t_k = temp_c + CELSIUS_A_KELVIN
    t_ref_k = T_REF_C + CELSIUS_A_KELVIN
    return k_ref * math.exp((ea_kj * 1000.0 / R_G_J_MOL_K) * (1.0 / t_ref_k - 1.0 / t_k))


def resolver_referencia(
    producto: ProductoId,
    escenario: EscenarioId,
    estrategia: EstrategiaId,
    tf: float = TF_H,
    *,
    q0: float = Q0_NOMINAL,
    inicio_h: float = INICIO_NOMINAL_H,
    duracion_h: float | None = None,
) -> Referencia:
    """Integra el caso nominal por tramos con solve_ivp y eventos; E1 nunca desvía, E2 con Q_est miope."""
    prod = PRODUCTOS[producto]
    esc = ESCENARIOS[escenario]
    ini = inicio_h if esc.tiene_disrupcion else None
    dur = duracion_h if duracion_h is not None else esc.duracion_nominal_h
    fin = ini + dur if ini is not None else None

    def c_via(t: float) -> float:
        """c(t) del tramo afectado: solo D1–D3 la reducen (ventana [ini, fin))."""
        if ini is not None and not esc.es_falla_frio and ini <= t < fin:  # type: ignore[operator]
            return esc.c_disrupcion
        return 1.0

    def temp(t: float) -> float:
        if ini is not None and esc.es_falla_frio and ini <= t < fin:  # type: ignore[operator]
            return esc.temp_disrupcion_c
        return T_REF_C

    def q_est(q: float, x: float, t: float) -> float:
        """Ecuación (7') con la cinética nominal, T y c vigentes en t."""
        if x >= L_KM:
            tau = 0.0
        else:
            d_pre = max(L_P_KM - x, 0.0)
            d_post = max(L_KM - max(x, L_P_KM), 0.0)
            c = c_via(t)
            if d_post == 0.0:
                tau = d_pre / V0_KMH
            elif c <= 1e-9:
                return 0.0
            else:
                tau = d_pre / V0_KMH + d_post / (V0_KMH * c)
        return q * math.exp(-_k(temp(t), prod.k_ref_h, prod.ea_kj_mol) * tau)

    ref = Referencia(q0=q0)
    t = 0.0
    y = np.zeros(10)
    y[I_], y[Q] = I0_KG, q0
    delta = phi = a_e = a_d = 0
    x_desvio = 0.0
    pasado_lp = False  # X >= L_P (c_ef = c(t) en lugar de 1)
    cortes = sorted(p for p in (ini, fin) if p is not None and 0.0 < p < tf)

    guardia = 0
    while t < tf - 1e-12:
        guardia += 1
        assert guardia < 100, "demasiados tramos"
        tb = min([p for p in cortes if p > t + 1e-12] + [tf])
        # Decisión de E2 al inicio del tramo si Q_est ya es < Q_d (salto de c o de T en un corte)
        if estrategia == "E2" and delta == 0 and a_e == 0 and phi == 0 and q_est(y[Q], y[X], t) < Q_D:
            delta, x_desvio = 1, y[X]
            ref.eventos.setdefault("decision", t)
        if delta == 1 and a_d == 0 and y[Y] >= abs(x_desvio - L_P_KM) - 1e-12:
            a_d = 1
            ref.eventos.setdefault("llegada_pamplona", t)
            if y[Q] < Q_MIN_D:
                phi = 1

        c_seg = c_via(0.5 * (t + tb))  # constante en el tramo (los cortes son las discontinuidades)
        k_seg = _k(temp(0.5 * (t + tb)), prod.k_ref_h, prod.ea_kj_mol)
        dist = abs(x_desvio - L_P_KM)
        d, ph, ae, ad, plp = delta, phi, a_e, a_d, pasado_lp

        def rhs(_t: float, s: np.ndarray, d=d, ph=ph, ae=ae, ad=ad, plp=plp, c=c_seg, k=k_seg) -> list[float]:
            c_ef = c if (plp or s[X] >= L_P_KM) else 1.0
            f_e = (1 - d) * (1 - ph) * ae * s[I_] / TAU_U_H
            f_d = d * (1 - ph) * ad * s[I_] / TAU_U_H
            f_w = ph * s[I_] / TAU_W_H
            p_dest = ALPHA if d else 1.0
            return [
                (1 - d) * (1 - ae) * V0_KMH * c_ef,
                d * (1 - ad) * V0_KMH,
                -(f_e + f_d + f_w),
                -k * s[Q],
                f_e,
                f_d,
                f_w,
                f_e * s[Q],
                f_d * s[Q],
                (p_dest * s[I_] * s[Q] + s[SE] + ALPHA * s[SR]) / (I0_KG * q0) / tf,
            ]

        eventos: list[tuple[str, object]] = []

        def nuevo_evento(nombre: str, fn, direccion: float, lista: list = eventos) -> None:
            fn.terminal = True
            fn.direction = direccion
            lista.append((nombre, fn))

        if d == 0 and ae == 0:
            if not plp:
                nuevo_evento("cruce_lp", lambda _t, s: s[X] - L_P_KM, 1.0)
            nuevo_evento("llegada_bucaramanga", lambda _t, s: s[X] - L_KM, 1.0)
        if d == 1 and ad == 0:
            nuevo_evento("llegada_pamplona", lambda _t, s, dist=dist: s[Y] - dist, 1.0)
        if ae == 0 and ad == 0 and ph == 0:
            nuevo_evento("rechazo_q", lambda _t, s: s[Q] - Q_MIN_D, -1.0)
        if estrategia == "E2" and d == 0 and ae == 0 and ph == 0:
            nuevo_evento(
                "decision",
                lambda tt, s, c=c_seg, k=k_seg: _q_est_tramo(s, tt, c, k),
                -1.0,
            )

        def _q_est_tramo(s: np.ndarray, tt: float, c: float, k: float) -> float:
            x = s[X]
            d_pre = max(L_P_KM - x, 0.0)
            d_post = max(L_KM - max(x, L_P_KM), 0.0)
            if x >= L_KM:
                tau = 0.0
            elif d_post == 0.0:
                tau = d_pre / V0_KMH
            elif c <= 1e-9:
                return -Q_D  # Q_est = 0 < Q_d
            else:
                tau = d_pre / V0_KMH + d_post / (V0_KMH * c)
            return s[Q] * math.exp(-k * tau) - Q_D

        sol = solve_ivp(
            rhs,
            (t, tb),
            y,
            method="LSODA",
            rtol=1e-10,
            atol=1e-12,
            events=[fn for _, fn in eventos] or None,
            dense_output=True,
        )
        assert sol.success, sol.message
        disparado = [
            (float(sol.t_events[i][0]), nombre)
            for i, (nombre, _) in enumerate(eventos)
            if len(sol.t_events[i])
        ]
        t_fin_tramo = sol.t[-1]
        y_nuevo = sol.y[:, -1].copy()
        if disparado:
            t_ev, nombre = min(disparado)
            t_fin_tramo = t_ev
            y_nuevo = np.asarray(sol.sol(t_ev))
            ref.eventos.setdefault(nombre, t_ev)
            if nombre == "cruce_lp":
                pasado_lp = True
                y_nuevo[X] = L_P_KM
            elif nombre == "llegada_bucaramanga":
                a_e = 1
                y_nuevo[X] = L_KM
                if y_nuevo[Q] < Q_MIN_E:
                    phi = 1
            elif nombre == "llegada_pamplona":
                a_d = 1
                y_nuevo[Y] = dist
                if y_nuevo[Q] < Q_MIN_D:
                    phi = 1
            elif nombre == "rechazo_q":
                phi = 1
            elif nombre == "decision":
                delta, x_desvio = 1, y_nuevo[X]
        ref.segmentos.append(Segmento(t, t_fin_tramo, sol.sol))
        t, y = t_fin_tramo, y_nuevo
    ref.final = y
    return ref


# --------------------------------------------------------------------------------------
# Comparación con el simulador
# --------------------------------------------------------------------------------------

CASOS: list[tuple[ProductoId, EscenarioId, EstrategiaId]] = [
    (p, e, s)
    for p, e in (
        ("fresa", "D0"),
        ("fresa", "D1"),
        ("fresa", "D2"),
        ("fresa", "D3"),
        ("fresa", "D4"),
        ("lechuga", "D3"),
        ("res", "D4"),
        ("pollo", "D4"),
    )
    for s in ("E1", "E2")
]


def _cerca(valor: float, ref: float, rtol: float = RTOL_COMPARACION, atol: float = 1e-6) -> bool:
    return abs(valor - ref) <= rtol * abs(ref) + atol


def _ind(corrida) -> dict[str, float]:
    i = corrida.indicadores
    return {
        "valor_recuperado_pct": i.valor_recuperado_pct,
        "desperdicio_pct": i.desperdicio_pct,
        "inventario_aprovechado_pct": i.inventario_aprovechado_pct,
        "indice_resiliencia": i.indice_resiliencia,
        "perdida_calidad_pp": i.perdida_calidad_pp,
    }


def _evento(corrida, tipo: str) -> float | None:
    return next((e.t_h for e in corrida.eventos if e.tipo == tipo), None)


@pytest.fixture(scope="module")
def referencias() -> dict[tuple[str, str, str], Referencia]:
    return {caso: resolver_referencia(*caso) for caso in CASOS}


def _comparar_indicadores(corrida, ref: dict[str, float], etiqueta: str) -> None:
    sim = _ind(corrida)
    for nombre, valor_ref in ref.items():
        assert _cerca(sim[nombre], valor_ref), (
            f"{etiqueta} {nombre}: simulador {sim[nombre]!r} vs referencia {valor_ref!r}"
        )


@pytest.mark.parametrize(("producto", "escenario", "estrategia"), CASOS)
def test_indicadores_finales_coinciden_con_la_referencia(
    referencias: dict, producto: ProductoId, escenario: EscenarioId, estrategia: EstrategiaId
) -> None:
    """Paso por defecto (dt = 0,25 h): indicadores finales dentro de 1e-3 relativo."""
    corrida = simular(
        ConfigCorrida(producto=producto, escenario=escenario, estrategia=estrategia), nominal=True
    )
    _comparar_indicadores(
        corrida,
        referencias[(producto, escenario, estrategia)].indicadores(),
        f"{producto}-{escenario}-{estrategia}",
    )


@pytest.mark.parametrize(("producto", "escenario", "estrategia"), CASOS)
def test_indicadores_con_paso_fino(
    referencias: dict, producto: ProductoId, escenario: EscenarioId, estrategia: EstrategiaId
) -> None:
    """Con dt = 0,015625 h los cinco indicadores caben en 1e-3 relativo en todos los casos, D1 incluido."""
    corrida = simular(
        ConfigCorrida(producto=producto, escenario=escenario, estrategia=estrategia, dt_h=0.015625),
        nominal=True,
    )
    _comparar_indicadores(
        corrida,
        referencias[(producto, escenario, estrategia)].indicadores(),
        f"{producto}-{escenario}-{estrategia}",
    )


@pytest.mark.parametrize(("producto", "escenario", "estrategia"), CASOS)
def test_calidad_en_la_malla_comun(
    referencias: dict, producto: ProductoId, escenario: EscenarioId, estrategia: EstrategiaId
) -> None:
    """Q(t) del simulador en cada instante de su serie vs la referencia (tolerancia relativa 1e-3)."""
    ref = referencias[(producto, escenario, estrategia)]
    corrida = simular(
        ConfigCorrida(producto=producto, escenario=escenario, estrategia=estrategia), nominal=True
    )
    peor = 0.0
    for p in corrida.serie:
        q_ref = ref.estado(p.t_h)[Q]
        peor = max(peor, abs(p.q - q_ref) / q_ref)
    assert peor < RTOL_COMPARACION, (
        f"{producto}-{escenario}-{estrategia}: error relativo máximo de Q {peor:.3e}"
    )


@pytest.mark.parametrize("dt_h", [0.03125, 0.25])
@pytest.mark.parametrize(("producto", "escenario", "estrategia"), CASOS)
def test_estados_en_la_malla_comun(
    referencias: dict, producto: ProductoId, escenario: EscenarioId, estrategia: EstrategiaId, dt_h: float
) -> None:
    """X, Y, I, E, R, W, S_E y S_R (escalados por L o I0) vs la referencia, en dt=0,03125 h y dt=0,25 h."""
    ref = referencias[(producto, escenario, estrategia)]
    corrida = simular(
        ConfigCorrida(producto=producto, escenario=escenario, estrategia=estrategia, dt_h=dt_h),
        nominal=True,
    )
    escalas = {X: L_KM, Y: L_KM, I_: I0_KG, E: I0_KG, R: I0_KG, W: I0_KG, SE: I0_KG, SR: I0_KG}
    peor = dict.fromkeys(escalas, 0.0)
    for p in corrida.serie:
        y = ref.estado(p.t_h)
        valores = {
            X: p.x_km,
            Y: p.y_km,
            I_: p.inventario_kg,
            E: p.entregado_kg,
            R: p.rescatado_kg,
            W: p.perdido_kg,
            SE: p.s_e,
            SR: p.s_r,
        }
        for i, esc in escalas.items():
            peor[i] = max(peor[i], abs(valores[i] - y[i]) / esc)
    assert max(peor.values()) < RTOL_COMPARACION, f"{producto}-{escenario}-{estrategia} dt={dt_h}: {peor}"


@pytest.mark.parametrize("dt_h", [0.03125, 0.25])
@pytest.mark.parametrize(("producto", "escenario", "estrategia"), CASOS)
def test_instantes_de_los_eventos(
    referencias: dict, producto: ProductoId, escenario: EscenarioId, estrategia: EstrategiaId, dt_h: float
) -> None:
    """Decisión de E2 y llegadas: mismo instante que la referencia en dt=0,03125 h y dt=0,25 h (tol 2e-3 h)."""
    ref = referencias[(producto, escenario, estrategia)]
    corrida = simular(
        ConfigCorrida(producto=producto, escenario=escenario, estrategia=estrategia, dt_h=dt_h),
        nominal=True,
    )
    pares = {
        "decision": _evento(corrida, "decision"),
        "llegada_bucaramanga": _evento(corrida, "llegada_bucaramanga"),
        "llegada_pamplona": _evento(corrida, "llegada_pamplona"),
    }
    for nombre, t_sim in pares.items():
        t_ref = ref.eventos.get(nombre)
        assert (t_sim is None) == (t_ref is None), f"{nombre}: simulador {t_sim} vs referencia {t_ref}"
        if t_sim is not None and t_ref is not None:
            assert abs(t_sim - t_ref) < 2e-3, f"{nombre}: simulador {t_sim} vs referencia {t_ref}"


def test_referencia_rechazo_en_transito_phi_uno() -> None:
    """AG-H014: verifica cruce de Q < Q_min,D en tránsito (phi = 1) contra solve_ivp en dt = 0,25 h."""
    ref = resolver_referencia("pollo", "D3", "E1", q0=0.60, inicio_h=1.0, duracion_h=45.0)
    assert "rechazo_q" in ref.eventos
    corrida = simular(
        ConfigCorrida(
            producto="pollo",
            escenario="D3",
            estrategia="E1",
            q0=0.60,
            inicio_disrupcion_h=1.0,
            duracion_disrupcion_h=45.0,
        ),
        nominal=True,
    )
    assert corrida.estado == "perdido"
    t_sim = _evento(corrida, "rechazo")
    assert t_sim is not None
    assert abs(t_sim - ref.eventos["rechazo_q"]) < 2e-3
    _comparar_indicadores(corrida, ref.indicadores(), "pollo-D3-E1-phi1")


def test_referencia_desvio_retorno_pasado_pamplona() -> None:
    """AG-H014: verifica desvío con retorno desde X > L_P (km 105 → km 80) contra solve_ivp en dt = 0,25 h."""
    ref = resolver_referencia("fresa", "D3", "E2", inicio_h=3.5)
    assert "decision" in ref.eventos and "llegada_pamplona" in ref.eventos
    corrida = simular(
        ConfigCorrida(
            producto="fresa",
            escenario="D3",
            estrategia="E2",
            inicio_disrupcion_h=3.5,
        ),
        nominal=True,
    )
    assert corrida.estado == "rescatado"
    assert abs((_evento(corrida, "decision") or -1.0) - ref.eventos["decision"]) < 2e-3
    assert abs((_evento(corrida, "llegada_pamplona") or -1.0) - ref.eventos["llegada_pamplona"]) < 2e-3
    _comparar_indicadores(corrida, ref.indicadores(), "fresa-D3-E2-retorno")


def test_la_referencia_reproduce_la_solucion_analitica_de_d1() -> None:
    """Control de la propia referencia: llegada exacta en D1 = 80/30 + 120/(30 · 0,6) h."""
    ref = resolver_referencia("fresa", "D1", "E1")
    assert ref.eventos["llegada_bucaramanga"] == pytest.approx(80.0 / 30.0 + 120.0 / 18.0, abs=1e-8)


def test_la_referencia_reproduce_la_calidad_cerrada_de_d0() -> None:
    """Control de la propia referencia: Q(72) = Q0 · exp(−k_ref · 72) a 4 °C (ecuación (1) con k constante)."""
    ref = resolver_referencia("fresa", "D0", "E1")
    k = PRODUCTOS["fresa"].k_ref_h
    assert ref.final[Q] == pytest.approx(Q0_NOMINAL * math.exp(-k * 72.0), rel=1e-9)
    # balance de masa de la referencia
    assert ref.final[I_] + ref.final[E] + ref.final[R] + ref.final[W] == pytest.approx(I0_KG, abs=1e-6)
