"""Estrategia E2R (regla con reporte de vía) y A_n ex ante (CLAUDE.md §3.6, §6 y §7; T-56)."""

from __future__ import annotations

import pytest

from sim_core.acierto import (
    acierto_ex_ante,
    cuantiles_normal_truncada,
    valores_esperados_ex_ante,
)
from sim_core.agent_surrogate import recomendar_sustituto
from sim_core.contracts import ConfigCorrida, ResultadoCorrida, a_json, desde_json
from sim_core.disruptions import construir_perfil_escenario
from sim_core.model import Latches
from sim_core.params import obtener_producto
from sim_core.simulate import simular
from sim_core.stats import ajustar_lmm_escenario, evaluar_escenario
from sim_core.strategies import construir_estado_agente
from sim_core.trust import simular_campana_confianza

K_FRESA = obtener_producto("fresa").k_ref_h


def _estado_en_pamplona(q: float) -> object:
    """Camión en Pamplona (X = 80 km) a las 2,67 h, con cierre total reportado de 36 h desde las 2 h."""
    perfil = construir_perfil_escenario("D3", inicio_h=2.0, duracion_h=36.0, error_reporte=0.0)
    return construir_estado_agente(
        lote_id="prueba",
        t_h=80.0 / 30.0,
        producto="fresa",
        x_km=80.0,
        q=q,
        q_est_actual=0.0,
        k_h=K_FRESA,
        perfil=perfil,
        latches=Latches(),
    )


# --- A_n ex ante ---------------------------------------------------------------------------------


def test_cuantiles_simetricos_y_dentro_del_truncamiento() -> None:
    xs = cuantiles_normal_truncada(0.2, 0.5, 41)
    assert len(xs) == 41 and abs(sum(xs)) < 1e-12
    assert all(-0.5 < x < 0.5 for x in xs)
    assert cuantiles_normal_truncada(0.2, 0.5, 1) == (0.0,)


def test_continuar_con_margen_amplio_es_acierto() -> None:
    estado = _estado_en_pamplona(q=0.95)
    rec = recomendar_sustituto(estado)
    assert rec.accion == "continuar"
    assert acierto_ex_ante(estado, rec.accion, K_FRESA) is True


def test_continuar_justo_sobre_el_umbral_no_es_acierto_ex_ante() -> None:
    """Q_est_rep ≈ 0,705: la regla continúa, pero con el error del reporte la aceptación es ~60 % y desviar vale más."""
    estado = _estado_en_pamplona(q=0.8251)
    assert estado.q_est_reporte == pytest.approx(0.705, abs=2e-3)
    rec = recomendar_sustituto(estado)
    assert rec.accion == "continuar"
    ve_c, ve_d = valores_esperados_ex_ante(estado, K_FRESA)
    assert ve_c < ve_d
    assert acierto_ex_ante(estado, "continuar", K_FRESA) is False
    assert acierto_ex_ante(estado, "desviar", K_FRESA) is True


def test_a_n_ex_ante_es_determinista() -> None:
    estado = _estado_en_pamplona(q=0.83)
    assert valores_esperados_ex_ante(estado, K_FRESA) == valores_esperados_ex_ante(estado, K_FRESA)


# --- E2R -----------------------------------------------------------------------------------------


def _correr(producto: str, escenario: str, estrategia: str, r: int = 7) -> ResultadoCorrida:
    return simular(
        ConfigCorrida(
            producto=producto, escenario=escenario, estrategia=estrategia, semilla=42 + r, replica=r
        )
    )


def test_e2r_sin_alerta_no_consulta_al_agente() -> None:
    r = _correr("fresa", "D0", "E2R")
    assert r.recomendaciones == [] and r.decisiones == []
    assert r.indicadores.acierto_recomendacion is None


def test_e2r_espera_donde_e2_desvia_de_mas() -> None:
    e2, e2r = _correr("fresa", "D3", "E2"), _correr("fresa", "D3", "E2R")
    assert e2.indicadores.hubo_desvio and e2.indicadores.desvio_innecesario
    assert not e2r.indicadores.hubo_desvio and e2r.estado == "entregado"
    assert all(d.actor == "regla" for d in e2r.decisiones)


def test_e2r_desvia_en_el_instante_de_la_recomendacion_y_sin_humano() -> None:
    r = _correr("pollo", "D3", "E2R")
    assert r.indicadores.hubo_desvio
    dec = r.decisiones[-1]
    assert dec.actor == "regla" and dec.accion_recomendada == "desviar" and dec.aceptada is None
    assert dec.retardo_h == 0.0 and not dec.escalado
    assert any(rec.t_h == dec.t_decision_h and rec.accion == "desviar" for rec in r.recomendaciones)
    assert all(rec.fuente == "sustituto" for rec in r.recomendaciones)
    assert r.indicadores.acierto_recomendacion is not None
    assert r.indicadores.acierto_recomendacion_ex_post is not None


def test_e2r_con_la_misma_semilla_que_e3_ve_la_misma_primera_recomendacion() -> None:
    e2r, e3 = _correr("fresa", "D3", "E2R"), _correr("fresa", "D3", "E3")
    assert e2r.recomendaciones[0].accion == e3.recomendaciones[0].accion
    assert e2r.recomendaciones[0].t_h == e3.recomendaciones[0].t_h


def test_resultado_e2r_ida_y_vuelta_json() -> None:
    r = _correr("res", "D3", "E2R")
    assert desde_json(ResultadoCorrida, a_json(r)) == r


def test_campana_registra_a_n_ex_ante_y_ex_post() -> None:
    campana = simular_campana_confianza(producto="fresa", n_viajes=6, semilla=42)
    con_rec = [v for v in campana.viajes if v.accion_recomendada is not None]
    assert con_rec
    assert all(v.acierto is not None and v.acierto_ex_post is not None for v in con_rec)


# --- Estadística con 4 estrategias ---------------------------------------------------------------


def _series() -> dict[str, list[float]]:
    return {
        "E1": [50.0, 60.0, 55.0, 70.0, 65.0, 52.0],
        "E2": [69.0, 68.5, 69.2, 68.8, 69.1, 68.9],
        "E2R": [80.0, 82.0, 79.0, 85.0, 81.0, 83.0],
        "E3": [79.5, 81.0, 78.0, 84.0, 80.5, 82.5],
    }


def test_friedman_y_seis_pares_con_e2r() -> None:
    prueba = evaluar_escenario("fresa", "D3", _series())  # type: ignore[arg-type]
    assert [(p.a, p.b) for p in prueba.pares] == [
        ("E2", "E1"),
        ("E2R", "E1"),
        ("E3", "E1"),
        ("E2R", "E2"),
        ("E3", "E2"),
        ("E3", "E2R"),
    ]
    assert prueba.friedman_p is not None and prueba.friedman_p < 0.05


def test_tres_estrategias_siguen_con_tres_pares() -> None:
    series = {k: v for k, v in _series().items() if k != "E2R"}
    prueba = evaluar_escenario("fresa", "D3", series)  # type: ignore[arg-type]
    assert [(p.a, p.b) for p in prueba.pares] == [("E2", "E1"), ("E3", "E1"), ("E3", "E2")]


def test_lmm_con_e2r() -> None:
    lmm = ajustar_lmm_escenario("D3", _series())  # type: ignore[arg-type]
    assert lmm.efecto_e2r_vs_e1 == pytest.approx(
        sum(_series()["E2R"]) / 6 - sum(_series()["E1"]) / 6, abs=1e-3
    )
    assert lmm.efecto_e3_vs_e1 is not None and lmm.efecto_e2_vs_e1 is not None
