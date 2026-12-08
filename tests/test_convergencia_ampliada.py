"""Convergencia ampliada en dt e invariantes de las corridas (hallazgo H-18; CLAUDE.md §3.8 y §8).

Amplía `test_convergence.py` (solo fresa, réplica 0, dt vs dt/2) a:

- los 4 productos × 5 escenarios × 4 estrategias (E1, E2, E2R, E3);
- tres pasos, dt = 0,25 ; 0,125 ; 0,0625 h (dt vs dt/2 y dt/2 vs dt/4);
- el modo nominal y dos corridas no nominales (réplicas 0 y 1, semillas 42 y 43);
- casos extremos: tf_h = 5 h y tf_h = 300 h, inicio de la disrupción en 0 h y duración 0.

Invariantes comprobados en **cada** corrida (todos los puntos de la serie): balance de masa, stocks no
negativos, Q no creciente, ausencia de NaN/inf, latches δ y φ monótonos y estados acumulados monótonos.

Criterio de CLAUDE.md §3.8 y §8: el cambio entre dt y dt/2 es < 1 %. Se usa la misma medida que
`test_convergence.py`, `|a − b| / max(|a|, |b|, 1)`; el informe `verificacion_numerica.md` también da el
cambio relativo puro y el orden observado. Se puede imprimir el informe con
`python tests/test_convergencia_ampliada.py` (desde la raíz del repositorio).

Marcador `slow`: `pyproject.toml` no lo registra y este archivo no puede modificarlo, así que no se usa. En su
lugar, la batería rápida (< 60 s) cubre el modo nominal completo (4 × 5 × 4, tres pasos) y las réplicas 0 y 1
en fresa y pollo (dt y dt/2); con `DESVIOLAB_CONVERGENCIA_COMPLETA=1` se corre además toda la malla
(4 productos, tres pasos) con las dos réplicas y los casos extremos con réplica 0 (varios minutos).
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from functools import cache
from itertools import product

import pytest

from sim_core.contracts import ConfigCorrida, EscenarioId, EstrategiaId, ProductoId
from sim_core.disruptions import muestrear_corrida
from sim_core.integrator import integrar_corrida
from sim_core.params import I0_KG, L_KM, PRODUCTOS
from sim_core.simulate import simular
from sim_core.strategies import ControladorEstrategia

PRODUCTOS_ID: tuple[ProductoId, ...] = ("fresa", "lechuga", "res", "pollo")
ESCENARIOS_ID: tuple[EscenarioId, ...] = ("D0", "D1", "D2", "D3", "D4")
ESTRATEGIAS_ID: tuple[EstrategiaId, ...] = ("E1", "E2", "E2R", "E3")
DTS: tuple[float, ...] = (0.25, 0.125, 0.0625)
MODOS: tuple[str | int, ...] = ("nominal", 0, 1)  # "nominal" o réplica r con semilla 42 + r
COMPLETA = os.environ.get("DESVIOLAB_CONVERGENCIA_COMPLETA") == "1"
PRODUCTOS_RAPIDOS: tuple[ProductoId, ...] = ("fresa", "pollo")  # réplicas no nominales en la batería rápida

# (atributo de Indicadores, resolución del redondeo de metrics.py)
INDICADORES: tuple[tuple[str, float], ...] = (
    ("valor_recuperado_pct", 1e-4),
    ("desperdicio_pct", 1e-4),
    ("inventario_aprovechado_pct", 1e-4),
    ("indice_resiliencia", 1e-6),
    ("perdida_calidad_pp", 1e-4),
)

# La serie redondea a 6 decimales los cuatro stocks de la masa: error máximo 4 · 5e-7 = 2e-6 kg
TOL_MASA_SERIE_KG = 2.5e-6
TOL_MASA_ESTADO_KG = 1e-9 * I0_KG  # CLAUDE.md §8, sobre el estado continuo sin redondear
TOL_MONOTONIA = 2e-6  # el redondeo de la serie (6 decimales) puede invertir diferencias menores


def cambio_hibrido(a: float, b: float) -> float:
    """Medida de `test_convergence.py`: |a − b| / max(|a|, |b|, 1)."""
    return abs(a - b) / max(abs(a), abs(b), 1.0)


def cambio_relativo(a: float, b: float) -> float:
    """Cambio relativo puro |a − b| / max(|a|, |b|); 0 si ambos son 0."""
    denom = max(abs(a), abs(b))
    return 0.0 if denom == 0.0 else abs(a - b) / denom


@dataclass(frozen=True)
class Resumen:
    """Lo que se conserva de una corrida (no se guarda la serie para acotar la memoria)."""

    indicadores: tuple[float, ...]
    t_llegada_bga_h: float | None
    violaciones: tuple[str, ...]
    discretos: tuple[bool, str, str]  # (hubo_desvio, destino_final, estado)


def _config(
    producto: ProductoId,
    escenario: EscenarioId,
    estrategia: EstrategiaId,
    dt: float,
    modo: str | int,
    **extra: float,
) -> ConfigCorrida:
    replica = 0 if modo == "nominal" else int(modo)
    return ConfigCorrida(
        producto=producto,
        escenario=escenario,
        estrategia=estrategia,
        semilla=42 + replica,
        replica=replica,
        dt_h=dt,
        **extra,  # type: ignore[arg-type]
    )


def violaciones_de_serie(serie: list, tf_h: float) -> list[str]:
    """Invariantes de la serie de salida; devuelve la lista de violaciones (vacía si todo cumple)."""
    v: list[str] = []
    campos = [
        "t_h",
        "x_km",
        "y_km",
        "inventario_kg",
        "entregado_kg",
        "rescatado_kg",
        "perdido_kg",
        "s_e",
        "s_r",
        "q",
        "q_est",
        "c",
        "temp_c",
        "k_h",
        "valor_rel",
    ]
    for i, p in enumerate(serie):
        for campo in campos:
            if not math.isfinite(getattr(p, campo)):
                v.append(f"no finito: {campo} en t={p.t_h}")
        masa = p.inventario_kg + p.entregado_kg + p.rescatado_kg + p.perdido_kg
        if abs(masa - I0_KG) > TOL_MASA_SERIE_KG:
            v.append(f"balance de masa: {masa - I0_KG:+.3e} kg en t={p.t_h}")
        for campo in ("inventario_kg", "entregado_kg", "rescatado_kg", "perdido_kg", "s_e", "s_r"):
            if getattr(p, campo) < -1e-9:
                v.append(f"stock negativo: {campo}={getattr(p, campo)} en t={p.t_h}")
        if not (-1e-9 <= p.q <= 1.0 + 1e-9):
            v.append(f"Q fuera de [0, 1]: {p.q} en t={p.t_h}")
        if p.x_km > L_KM + 1e-6 or p.x_km < -1e-9 or p.y_km < -1e-9:
            v.append(f"posición fuera de rango: X={p.x_km}, Y={p.y_km} en t={p.t_h}")
        if p.delta not in (0, 1) or p.phi not in (0, 1):
            v.append(f"latch no binario en t={p.t_h}")
        if i == 0:
            continue
        a = serie[i - 1]
        if p.t_h <= a.t_h:
            v.append(f"tiempo no creciente: {a.t_h} -> {p.t_h}")
        if p.q > a.q + TOL_MONOTONIA:
            v.append(f"Q crece: {a.q} -> {p.q} en t={p.t_h}")
        if p.delta < a.delta or p.phi < a.phi:
            v.append(f"latch retrocede en t={p.t_h}")
        for campo in ("x_km", "entregado_kg", "rescatado_kg", "perdido_kg", "s_e", "s_r"):
            if getattr(p, campo) < getattr(a, campo) - TOL_MONOTONIA:
                v.append(f"{campo} decrece: {getattr(a, campo)} -> {getattr(p, campo)} en t={p.t_h}")
        if p.inventario_kg > a.inventario_kg + TOL_MONOTONIA:
            v.append(f"inventario crece en t={p.t_h}")
    if serie and (abs(serie[0].t_h) > 1e-9 or abs(serie[-1].t_h - tf_h) > 1e-6):
        v.append(f"la serie no cubre [0, {tf_h}]: {serie[0].t_h} .. {serie[-1].t_h}")
    return v


@cache
def correr(
    producto: ProductoId,
    escenario: EscenarioId,
    estrategia: EstrategiaId,
    dt: float,
    modo: str | int,
    extra: tuple[tuple[str, float], ...] = (),
) -> Resumen:
    """Simula una vez, comprueba los invariantes y devuelve el resumen (cacheado)."""
    cfg = _config(producto, escenario, estrategia, dt, modo, **dict(extra))
    r = simular(cfg, nominal=(modo == "nominal"))
    ind = r.indicadores
    llegada = next((e.t_h for e in r.eventos if e.tipo == "llegada_bucaramanga"), None)
    return Resumen(
        indicadores=tuple(float(getattr(ind, nombre)) for nombre, _ in INDICADORES),
        t_llegada_bga_h=llegada,
        violaciones=tuple(violaciones_de_serie(r.serie, cfg.tf_h)),
        discretos=(r.indicadores.hubo_desvio, r.indicadores.destino_final, r.estado),
    )


def dts_de(modo: str | int) -> tuple[float, ...]:
    """Pasos que se simulan: los tres en el modo nominal (o con COMPLETA) y dt, dt/2 en las réplicas."""
    return DTS if (modo == "nominal" or COMPLETA) else DTS[:2]


def saltar_si_no_corresponde(producto: ProductoId, modo: str | int) -> None:
    if modo != "nominal" and producto not in PRODUCTOS_RAPIDOS and not COMPLETA:
        pytest.skip("réplica no nominal de este producto: solo con DESVIOLAB_CONVERGENCIA_COMPLETA=1")


def malla_de_casos() -> list[tuple[ProductoId, EscenarioId, EstrategiaId]]:
    return list(product(PRODUCTOS_ID, ESCENARIOS_ID, ESTRATEGIAS_ID))


# --------------------------------------------------------------------------------------
# 1. Convergencia en dt
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize("modo", MODOS, ids=lambda m: f"modo={m}")
@pytest.mark.parametrize("producto", PRODUCTOS_ID)
def test_convergencia_dt_en_todos_los_indicadores(producto: ProductoId, modo: str | int) -> None:
    """dt vs dt/2 y dt/2 vs dt/4 cambian menos de 1 % cada indicador (criterio de CLAUDE.md §8)."""
    saltar_si_no_corresponde(producto, modo)
    dts = dts_de(modo)
    for escenario, estrategia in product(ESCENARIOS_ID, ESTRATEGIAS_ID):
        res = [correr(producto, escenario, estrategia, dt, modo) for dt in dts]
        for j, (nombre, _) in enumerate(INDICADORES):
            for a in range(len(dts) - 1):
                b, dta, dtb = a + 1, dts[a], dts[a + 1]
                cambio = cambio_hibrido(res[a].indicadores[j], res[b].indicadores[j])
                assert cambio < 0.01, (
                    f"{producto}-{escenario}-{estrategia} modo={modo} {nombre}: "
                    f"dt={dta} -> {dtb} cambia {cambio:.3e}"
                )


@pytest.mark.parametrize("modo", MODOS, ids=lambda m: f"modo={m}")
def test_el_error_no_crece_al_refinar_el_paso(modo: str | int) -> None:
    """El cambio 0,125 → 0,0625 no supera al de 0,25 → 0,125 (más la resolución del redondeo).

    Se excluye el IR: su regla del trapecio suaviza el salto de P(t) en el instante de la decisión de
    desvío, y ese error depende de dónde cae la decisión respecto de la malla (ver el siguiente test).
    """
    for producto, escenario, estrategia in malla_de_casos():
        if len(dts_de(modo)) < 3 or (
            modo != "nominal" and producto not in PRODUCTOS_RAPIDOS and not COMPLETA
        ):
            continue
        res = [correr(producto, escenario, estrategia, dt, modo) for dt in DTS]
        for j, (nombre, resolucion) in enumerate(INDICADORES):
            if nombre == "indice_resiliencia":
                continue
            d1 = abs(res[0].indicadores[j] - res[1].indicadores[j])
            d2 = abs(res[1].indicadores[j] - res[2].indicadores[j])
            assert d2 <= d1 + 2.0 * resolucion, (
                f"{producto}-{escenario}-{estrategia} modo={modo} {nombre}: "
                f"|Δ(0,125→0,0625)| = {d2:.3e} > |Δ(0,25→0,125)| = {d1:.3e}"
            )


@pytest.mark.parametrize("modo", MODOS, ids=lambda m: f"modo={m}")
def test_error_del_ir_acotado_por_el_salto_del_desvio(modo: str | int) -> None:
    """Hallazgo: el trapecio reparte el salto de P(t)/P0 del desvío entre dos puntos de la malla.

    El salto vale como máximo 1 (en la práctica 1 − α = 0,3), así que el error del IR es
    ≤ dt/(2 · tf) y de primer orden en dt, no de cuarto como RK4. Con la malla actual no se corrige;
    se acota. Una malla con los límites izquierdo y derecho en t_decisión lo eliminaría.
    """
    tf = 72.0
    for producto, escenario, estrategia in malla_de_casos():
        if len(dts_de(modo)) < 3:
            continue
        res = [correr(producto, escenario, estrategia, dt, modo) for dt in DTS]
        j = [n for n, _ in INDICADORES].index("indice_resiliencia")
        for a in (0, 1):
            cambio = abs(res[a].indicadores[j] - res[a + 1].indicadores[j])
            assert cambio <= DTS[a] / (2.0 * tf) + 1e-6, (
                f"{producto}-{escenario}-{estrategia} modo={modo}: ΔIR={cambio:.3e} con dt={DTS[a]}"
            )


def test_resultados_discretos_no_dependen_del_paso() -> None:
    """Las decisiones (desvío, destino, estado) no cambian con dt en el modo nominal de los 4 productos."""
    for producto, escenario, estrategia in malla_de_casos():
        discretos = {correr(producto, escenario, estrategia, dt, "nominal").discretos for dt in DTS}
        assert len(discretos) == 1, f"{producto}-{escenario}-{estrategia}: {discretos}"


# --------------------------------------------------------------------------------------
# 2. Invariantes en toda la malla
# --------------------------------------------------------------------------------------


@pytest.mark.parametrize("modo", MODOS, ids=lambda m: f"modo={m}")
@pytest.mark.parametrize("producto", PRODUCTOS_ID)
def test_invariantes_de_la_serie(producto: ProductoId, modo: str | int) -> None:
    """Balance de masa, no negatividad, Q no creciente, finitud y latches monótonos en cada punto."""
    saltar_si_no_corresponde(producto, modo)
    for escenario, estrategia, dt in product(ESCENARIOS_ID, ESTRATEGIAS_ID, dts_de(modo)):
        res = correr(producto, escenario, estrategia, dt, modo)
        assert not res.violaciones, f"{producto}-{escenario}-{estrategia} dt={dt} modo={modo}: " + "; ".join(
            res.violaciones[:5]
        )


@pytest.mark.parametrize("nominal", [True, False], ids=["nominal", "replica0"])
@pytest.mark.parametrize("dt", [0.25] + ([0.0625] if COMPLETA else []))
def test_balance_de_masa_del_estado_sin_redondear(dt: float, nominal: bool) -> None:
    """I + E + R + W = I0 con error < 1e-9 · I0 en el estado continuo final, sin el redondeo de la serie."""
    for producto, escenario, estrategia in malla_de_casos():
        cfg = _config(producto, escenario, estrategia, dt, "nominal" if nominal else 0)
        muestra, perfil = muestrear_corrida(cfg, nominal=nominal)
        ctrl = ControladorEstrategia(
            lote_id="conv-masa",
            producto=cfg.producto,
            estrategia=cfg.estrategia,
            semilla=cfg.semilla,
            tau_h_operador=muestra.tau_h_h,
            confianza_operador=muestra.confianza_operador,
            u_aceptacion_operador=muestra.u_aceptacion_operador,
        )
        res = integrar_corrida(
            producto=PRODUCTOS[producto],
            perfil=perfil,
            estrategia_ctrl=ctrl,
            q0=muestra.q0,
            dt_h=dt,
            tf_h=cfg.tf_h,
            i0_kg=I0_KG,
        )
        e = res.estado_final
        error = abs(e[2] + e[4] + e[5] + e[6] - I0_KG)
        assert error < TOL_MASA_ESTADO_KG, f"{producto}-{escenario}-{estrategia} dt={dt}: error {error:.3e}"


# --------------------------------------------------------------------------------------
# 3. Casos extremos
# --------------------------------------------------------------------------------------

EXTREMOS: dict[str, tuple[tuple[str, float], ...]] = {
    "tf_5h": (("tf_h", 5.0),),
    "tf_300h": (("tf_h", 300.0),),
    "inicio_0h": (("inicio_disrupcion_h", 0.0),),
    "duracion_0": (("duracion_disrupcion_h", 0.0),),
}


@pytest.mark.parametrize("modo", ["nominal"] + ([0] if COMPLETA else []), ids=lambda m: f"modo={m}")
@pytest.mark.parametrize("extremo", list(EXTREMOS))
def test_casos_extremos_invariantes_y_convergencia(extremo: str, modo: str | int) -> None:
    extra = EXTREMOS[extremo]
    productos = ("fresa", "pollo") if COMPLETA else ("fresa",)
    for producto, escenario, estrategia in product(productos, ("D1", "D3", "D4"), ESTRATEGIAS_ID):
        res = [correr(producto, escenario, estrategia, dt, modo, extra) for dt in DTS[:2]]
        for r in res:
            assert not r.violaciones, f"{extremo} {producto}-{escenario}-{estrategia}: {r.violaciones[:3]}"
        for j, (nombre, _) in enumerate(INDICADORES):
            cambio = cambio_hibrido(res[0].indicadores[j], res[1].indicadores[j])
            assert cambio < 0.01, f"{extremo} {producto}-{escenario}-{estrategia} {nombre}: {cambio:.3e}"


def test_horizonte_corto_deja_el_lote_en_transito() -> None:
    """Con tf = 5 h el camión (v0 = 30 km/h) no llega: sin valor recuperado ni desperdicio."""
    r = simular(_config("fresa", "D0", "E1", 0.25, "nominal", tf_h=5.0), nominal=True)
    assert r.estado == "en_transito"
    assert r.indicadores.valor_recuperado_pct == 0.0
    assert r.indicadores.desperdicio_pct == 0.0
    assert r.serie[-1].x_km == pytest.approx(150.0, abs=1e-3)


def test_duracion_cero_equivale_a_operacion_normal() -> None:
    """Una disrupción de duración 0 no cambia la trayectoria (mismo resultado que D0 en E1)."""
    base = simular(_config("fresa", "D0", "E1", 0.25, "nominal"), nominal=True).indicadores
    for escenario in ("D1", "D2", "D3", "D4"):
        r = simular(
            _config("fresa", escenario, "E1", 0.25, "nominal", duracion_disrupcion_h=0.0), nominal=True
        )
        assert r.indicadores.valor_recuperado_pct == pytest.approx(base.valor_recuperado_pct, abs=1e-6)
        assert r.indicadores.indice_resiliencia == pytest.approx(base.indice_resiliencia, abs=1e-6)


# --------------------------------------------------------------------------------------
# 4. Defecto observado (hallazgo): el cruce de L_P depende de dt
# --------------------------------------------------------------------------------------


def _llegada_analitica_d1_nominal() -> float:
    """D1 nominal: inicio 2 h; 80 km a v0 y 120 km a v0 · 0,6 (la disrupción dura hasta las 14 h)."""
    t_lp = 80.0 / 30.0
    return t_lp + 120.0 / (30.0 * 0.6)


@pytest.mark.parametrize("dt", DTS)
def test_llegada_en_retraso_parcial_cerca_de_la_analitica(dt: float) -> None:
    """El instante de llegada se desvía de la solución exacta menos de 0,2 · dt (error observado: O(dt²))."""
    llegada = correr("fresa", "D1", "E1", dt, "nominal").t_llegada_bga_h
    assert llegada is not None
    assert abs(llegada - _llegada_analitica_d1_nominal()) < 0.2 * dt


@pytest.mark.xfail(
    strict=False,
    reason=(
        "Defecto menor de sim_core/integrator.py: la derivada usa c_ef según X al inicio de cada etapa "
        "RK4, así que en el paso que cruza L_P la bisección localiza el cruce con un X sesgado "
        "(c(t) < 1 solo se aplica en las etapas posteriores). La llegada en D1/D2 se retrasa "
        "~0,012 h con dt = 0,25 (error O(dt²), no la tolerancia de 1e-6 h de la bisección)."
    ),
)
@pytest.mark.parametrize("dt", DTS)
def test_llegada_en_retraso_parcial_con_la_tolerancia_de_biseccion(dt: float) -> None:
    llegada = correr("fresa", "D1", "E1", dt, "nominal").t_llegada_bga_h
    assert llegada is not None
    assert abs(llegada - _llegada_analitica_d1_nominal()) < 1e-4


# --------------------------------------------------------------------------------------
# Informe para docs/02_modelo_matematico/verificacion_numerica.md
# --------------------------------------------------------------------------------------


def orden_observado(f: tuple[float, float, float], resolucion: float) -> float | None:
    """p = log2(|f(dt) − f(dt/2)| / |f(dt/2) − f(dt/4)|) si ambas diferencias superan 20 × la resolución."""
    d1 = abs(f[0] - f[1])
    d2 = abs(f[1] - f[2])
    if d1 <= 20 * resolucion or d2 <= 20 * resolucion:
        return None
    return math.log2(d1 / d2)


def imprimir_informe() -> None:
    print(
        "modo | indicador | max |Δ| (0,25→0,125) | max híbrido | max rel | max |Δ| (0,125→0,0625) | max rel"
    )
    ordenes: list[float] = []
    for modo in MODOS:
        for j, (nombre, resolucion) in enumerate(INDICADORES):
            filas = []
            for producto, escenario, estrategia in malla_de_casos():
                f = tuple(correr(producto, escenario, estrategia, dt, modo).indicadores[j] for dt in DTS)
                filas.append((producto, escenario, estrategia, f))
                p = orden_observado(f, resolucion)  # type: ignore[arg-type]
                if p is not None:
                    ordenes.append(p)
            d1 = max(abs(f[0] - f[1]) for *_, f in filas)
            h1 = max(cambio_hibrido(f[0], f[1]) for *_, f in filas)
            r1 = max(cambio_relativo(f[0], f[1]) for *_, f in filas)
            d2 = max(abs(f[1] - f[2]) for *_, f in filas)
            r2 = max(cambio_relativo(f[1], f[2]) for *_, f in filas)
            print(f"{modo} | {nombre} | {d1:.4e} | {h1:.3e} | {r1:.3e} | {d2:.4e} | {r2:.3e}")
    print(f"órdenes observados (n={len(ordenes)}):", sorted({round(p, 2) for p in ordenes}))
    print(
        "llegada D1 nominal fresa E1:",
        {dt: correr("fresa", "D1", "E1", dt, "nominal").t_llegada_bga_h for dt in DTS},
    )
    print("llegada analítica:", _llegada_analitica_d1_nominal())


if __name__ == "__main__":
    imprimir_informe()
