"""Incertidumbre cinética de k_ref y Ea (CLAUDE.md §5, t34a/t34a2; implementación t34b)."""

from __future__ import annotations

import math
import statistics

import pytest

from sim_core import simulate as modulo_simulate
from sim_core import strategies as modulo_estrategias
from sim_core.contracts import ConfigCorrida
from sim_core.disruptions import muestrear_corrida
from sim_core.model import calcular_k, q_est
from sim_core.params import (
    PRODUCTOS,
    Q0_MAX,
    Q0_MIN,
    Q0_RECIEN_COSECHADO_MAX,
    Q0_RECIEN_COSECHADO_MIN,
)
from sim_core.simulate import simular

# Semilla 42 (réplica 0): z_k ≈ +0,0805 y z_E ≈ +0,0447, lejos de 0
SEMILLA = 42

# Valores de main ANTES de t34b para las semillas 42…71 (escenario D1), con el rango de Q0 de entonces,
# U(0,95 ; 1,00). Desde T-46 el caso principal es U(0,80 ; 0,90) con la misma u (CLAUDE.md §5).
# (semilla, q0, inicio_h, duracion_h, eps, tau_h_h, u_aceptacion)
REFERENCIA_RNG = [
    (42, 0.981971339923, 0.100043020891, 10.650175910215, 0.054719801312, 2.191748718557, 0.892179567705),
    (43, 0.951927591967, 2.784897290548, 9.863599328372, -0.290251836747, 2.482378179138, 0.453189228466),
    (44, 0.970426793963, 2.167888036418, 14.172219698876, 0.063519643211, 0.57274313317, 0.116650533443),
    (45, 0.963593770719, 1.952112831404, 9.491276054227, -0.041005908583, 0.5275909177, 0.283850295899),
    (46, 0.994413403823, 1.599977583884, 12.531721096645, 0.091687867783, 1.789293210059, 0.583730485574),
    (47, 0.967592312791, 1.72074498396, 11.722025181537, -0.132832867296, 1.481038503639, 0.040908722543),
    (48, 0.977407891421, 0.527565853504, 13.269281053608, -0.152217084416, 0.981795868163, 0.761985007196),
    (49, 0.953344198817, 1.652971265713, 9.663028403677, 0.00317500568, 0.624184986201, 0.044807484436),
    (50, 0.974876828438, 1.06469489229, 12.824466968662, 0.010695025722, 2.925840372779, 0.085188065011),
    (51, 0.962175888135, 2.008835958013, 9.971625085745, 0.06278803096, 1.880821601596, 0.92635742476),
    (52, 0.998917742919, 0.218090620042, 13.353970327046, -0.474419662753, 1.517136220523, 0.919242994042),
    (53, 0.980857073833, 3.56055421281, 11.738923318776, -0.112924486311, 1.801399569227, 0.73384017091),
    (54, 0.995682148628, 0.549912078349, 12.33642081758, 0.053817360747, 1.450974379089, 0.446500408128),
    (55, 0.954516992713, 3.802534258254, 9.899826317976, -0.025607868506, 2.367842379655, 0.301937595669),
    (56, 0.998295959401, 2.239023655996, 11.842031329264, -0.338059058415, 2.971515069361, 0.42056555828),
    (57, 0.952128285679, 2.358745801607, 9.115864868083, -0.048595735953, 1.225617017301, 0.974219847001),
    (58, 0.979037858247, 0.822895995924, 12.851816206387, 0.054771289458, 1.623499039661, 0.353445551868),
    (59, 0.961209273742, 3.730561186389, 14.674461653509, 0.383526721611, 2.28593296601, 0.679896076185),
    (60, 0.965390337737, 2.3118315087, 10.593708212509, 0.079854522156, 1.331299516844, 0.896752596208),
    (61, 0.974724371799, 2.22676692059, 13.858456532972, -0.075541430823, 2.232917093257, 0.48616717277),
    (62, 0.996399578294, 0.692107560192, 14.823773539727, 0.016691526644, 2.744403989442, 0.355773710989),
    (63, 0.972256961258, 1.176353929356, 14.456573244315, -0.084940978234, 2.374894911023, 0.075438236143),
    (64, 0.973807913111, 2.520876217276, 11.423765817411, 0.032314734005, 2.969026376841, 0.704114443903),
    (65, 0.970737199965, 1.150800690479, 14.068274045882, -0.2301748933, 1.878147991874, 0.338903068199),
    (66, 0.953540446353, 1.738351014965, 10.477498626126, -0.144967800165, 2.653715748029, 0.560435266012),
    (67, 0.953739687844, 3.064002943289, 14.832562005563, -0.414908415419, 1.573665944632, 0.621613951609),
    (68, 0.987083446781, 3.763215532589, 13.484420381125, 0.08129456958, 1.949432955, 0.431867312411),
    (69, 0.984212047621, 0.383349233907, 10.0014888376, -0.140828678648, 2.786555801948, 0.788051119408),
    (70, 0.995488461896, 1.176316163035, 11.756603275987, 0.426853282203, 0.886609990519, 0.673939553464),
    (71, 0.966187667291, 2.480117940862, 9.050879996937, 0.369530157251, 2.9975494705, 0.263350301137),
]


def _cfg(escenario: str = "D3", estrategia: str = "E3", semilla: int = SEMILLA) -> ConfigCorrida:
    return ConfigCorrida(
        producto="fresa",
        escenario=escenario,
        estrategia=estrategia,
        semilla=semilla,
        replica=semilla - 42,  # type: ignore[arg-type]
    )


def test_nominal_sin_muestreo() -> None:
    for producto, nominal in PRODUCTOS.items():
        corrida = simular(
            ConfigCorrida(producto=producto, escenario="D4", estrategia="E1", semilla=SEMILLA, replica=0),  # type: ignore[arg-type]
            nominal=True,
        )
        assert corrida.parametros.k_ref_h == nominal.k_ref_h
        assert corrida.parametros.ea_kj_mol == nominal.ea_kj_mol
        muestra, _ = muestrear_corrida(corrida.config, nominal=True)
        assert muestra.z_k_ref == 0.0 and muestra.z_ea == 0.0


def test_crn_entre_estrategias() -> None:
    corridas = [simular(_cfg("D4", est)) for est in ("E1", "E2", "E3")]
    k = {c.parametros.k_ref_h for c in corridas}
    ea = {c.parametros.ea_kj_mol for c in corridas}
    assert len(k) == 1 and len(ea) == 1
    assert k.pop() != PRODUCTOS["fresa"].k_ref_h


def test_orden_rng_conservado() -> None:
    """Las variables previas a t34b no cambian con la misma semilla (la cinética se extrae al final).

    T-46: con el rango de entonces (`rango_q0=(0,95; 1,00)`) los valores son los mismos; con el rango del
    caso principal, Q0 sale de la misma u (Q0 = 0,80 + 0,10·u) y el resto de la réplica no cambia.
    """
    for semilla, q0, inicio, duracion, eps, tau_h, u in REFERENCIA_RNG:
        anterior, _ = muestrear_corrida(
            _cfg("D1", "E3", semilla), rango_q0=(Q0_RECIEN_COSECHADO_MIN, Q0_RECIEN_COSECHADO_MAX)
        )
        assert anterior.q0 == pytest.approx(q0, abs=1e-11)
        m, _ = muestrear_corrida(_cfg("D1", "E3", semilla))
        u_q0 = (q0 - Q0_RECIEN_COSECHADO_MIN) / (Q0_RECIEN_COSECHADO_MAX - Q0_RECIEN_COSECHADO_MIN)
        q0_principal = Q0_MIN + (Q0_MAX - Q0_MIN) * u_q0
        assert (m.q0, m.inicio_disrupcion_h, m.duracion_disrupcion_h) == pytest.approx(
            (q0_principal, inicio, duracion), abs=1e-11
        )
        assert (m.z_k_ref, m.z_ea) == (anterior.z_k_ref, anterior.z_ea)
        assert (m.error_reporte, m.tau_h_h, m.u_aceptacion_operador) == pytest.approx(
            (eps, tau_h, u), abs=1e-11
        )


def test_distribucion_truncada_e_independiente() -> None:
    zk, ze = [], []
    for semilla in range(2000):
        m, _ = muestrear_corrida(_cfg("D0", "E1", 42 + semilla))
        zk.append(m.z_k_ref)
        ze.append(m.z_ea)
    for z in (zk, ze):
        assert all(-0.10 <= v <= 0.10 for v in z)
        assert abs(statistics.fmean(z)) <= 0.005
        assert 0.040 <= statistics.stdev(z) <= 0.048
    assert abs(statistics.correlation(zk, ze)) < 0.1


def test_parametros_reportados_en_resultado() -> None:
    catalogo_antes = {p: (v.k_ref_h, v.ea_kj_mol) for p, v in PRODUCTOS.items()}
    for producto, nominal in PRODUCTOS.items():
        cfg = ConfigCorrida(producto=producto, escenario="D2", estrategia="E2", semilla=SEMILLA, replica=0)  # type: ignore[arg-type]
        m, _ = muestrear_corrida(cfg)
        corrida = simular(cfg)
        assert corrida.parametros.k_ref_h == pytest.approx(nominal.k_ref_h * (1 + m.z_k_ref), rel=1e-12)
        assert corrida.parametros.ea_kj_mol == pytest.approx(nominal.ea_kj_mol * (1 + m.z_ea), rel=1e-12)
    # El catálogo nominal no se modifica
    assert {p: (v.k_ref_h, v.ea_kj_mol) for p, v in PRODUCTOS.items()} == catalogo_antes


def _corrida_sin_desviacion_cinetica(cfg: ConfigCorrida, monkeypatch: pytest.MonkeyPatch):  # type: ignore[no-untyped-def]
    """Misma corrida (mismos Q0, inicio, duración, ε, τ_H, u) pero con z_k = z_E = 0."""
    import dataclasses

    original = modulo_simulate.muestrear_corrida

    def sin_z(config, **k):  # type: ignore[no-untyped-def]
        muestra, perfil = original(config, **k)
        return dataclasses.replace(muestra, z_k_ref=0.0, z_ea=0.0), perfil

    with monkeypatch.context() as m:
        m.setattr(modulo_simulate, "muestrear_corrida", sin_z)
        return simular(cfg)


def _capturar_estados(monkeypatch: pytest.MonkeyPatch) -> list:
    estados: list = []
    original = modulo_estrategias.recomendar_sustituto

    def espia(estado, *a, **k):  # type: ignore[no-untyped-def]
        estados.append(estado)
        return original(estado, *a, **k)

    monkeypatch.setattr(modulo_estrategias, "recomendar_sustituto", espia)
    return estados


@pytest.mark.parametrize("estrategia", ["E2", "E3"])
def test_e2_e3_deciden_con_cinetica_nominal(estrategia: str, monkeypatch: pytest.MonkeyPatch) -> None:
    nominal = PRODUCTOS["fresa"]
    estados = _capturar_estados(monkeypatch)
    corrida = simular(_cfg("D4", estrategia))
    lote = corrida.parametros
    assert lote.k_ref_h != nominal.k_ref_h

    # Q(t) evoluciona con la cinética del lote: difiere de la misma corrida con z = 0
    sin_z = _corrida_sin_desviacion_cinetica(_cfg("D4", estrategia), monkeypatch)
    assert sin_z.parametros == nominal
    assert corrida.serie[-1].q != pytest.approx(sin_z.serie[-1].q, abs=1e-6)
    for punto in corrida.serie:
        assert punto.k_h == pytest.approx(calcular_k(punto.temp_c, lote), abs=1e-6)
    # La Q_est reportada (la de decisión) se calcula con la cinética nominal
    activos = [p for p in corrida.serie if p.x_km < 200.0 and p.delta == 0 and p.phi == 0]
    for punto in activos:
        esperado = q_est(punto.q, punto.x_km, calcular_k(punto.temp_c, nominal), punto.c)
        assert punto.q_est == pytest.approx(esperado, abs=2e-6)
    if estrategia == "E3":
        estados.clear()
        simular(_cfg("D3", "E3"))
        assert estados
        for estado in estados:
            assert estado.k_h == pytest.approx(calcular_k(4.0, nominal), abs=1e-6)


def test_conocer_cinetica_usa_muestreado(monkeypatch: pytest.MonkeyPatch) -> None:
    estados = _capturar_estados(monkeypatch)
    corrida = simular(_cfg("D3", "E3"), conocer_cinetica=True)
    lote = corrida.parametros
    assert estados
    for estado in estados:
        assert estado.k_h == pytest.approx(calcular_k(4.0, lote), abs=1e-6)
    for punto in corrida.serie:
        if punto.x_km < 200.0 and punto.delta == 0 and punto.phi == 0:
            assert punto.q_est == pytest.approx(
                q_est(punto.q, punto.x_km, calcular_k(punto.temp_c, lote), punto.c), abs=2e-6
            )
    # Misma dinámica del lote que la corrida por defecto (solo cambia la cinética de decisión)
    assert simular(_cfg("D3", "E3")).parametros == lote


@pytest.mark.parametrize("conocer", [False, True])
def test_contrafactual_usa_dinamica_muestreada(conocer: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    """Toda integración de la corrida (principal y contrafactual) usa la dinámica muestreada."""
    llamadas: list = []
    original = modulo_simulate.integrar_corrida

    def espia(*a, **k):  # type: ignore[no-untyped-def]
        llamadas.append((k["producto"], k.get("producto_decision")))
        return original(*a, **k)

    monkeypatch.setattr(modulo_simulate, "integrar_corrida", espia)
    corrida = simular(_cfg("D3", "E2"), conocer_cinetica=conocer)  # E2 desvía en D3: hay contrafactual
    assert len(llamadas) == 2
    for producto, _decision in llamadas:
        assert producto == corrida.parametros
    assert corrida.indicadores.desvio_innecesario is not None
    nominal = PRODUCTOS["fresa"]
    assert llamadas[0][1] == (corrida.parametros if conocer else nominal)
    assert not math.isclose(corrida.parametros.k_ref_h, nominal.k_ref_h)


def test_catalogo_api_y_export_siguen_nominales(tmp_path) -> None:  # type: ignore[no-untyped-def]
    import json

    from sim_core.api import GestorSimulacionAPI
    from sim_core.contracts import a_dict

    assert GestorSimulacionAPI(precalentar=False).parametros == PRODUCTOS
    from sim_core.export import exportar_datos_web

    exportar_datos_web(tmp_path, productos=("fresa",), replicas=2, n_viajes_confianza=2)
    exportados = json.loads((tmp_path / "parametros.json").read_text(encoding="utf-8"))
    assert exportados == [a_dict(PRODUCTOS[p]) for p in ("fresa", "lechuga", "res", "pollo")]
