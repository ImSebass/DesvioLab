"""Extensiones activables (CLAUDE.md §5.1, T-57): apagadas no cambian nada; encendidas hacen lo declarado."""

from __future__ import annotations

import math
import statistics

import pytest

from sim_core.contracts import ConfigCorrida, Estadistico, a_json
from sim_core.disruptions import construir_perfil_escenario, muestrear_corrida
from sim_core.experiments import CeldaExperimento, sensibilidad_extensiones, valor_esperado_ponderado
from sim_core.extensiones import (
    SIN_EXTENSIONES,
    Extensiones,
    aplicar_capacidad_pamplona,
)
from sim_core.model import IDX_I, IDX_R, IDX_S_R, IDX_W
from sim_core.params import PESOS_ESCENARIOS, T_REF_C
from sim_core.simulate import simular


def _cfg(producto: str, escenario: str, estrategia: str, r: int = 7) -> ConfigCorrida:
    return ConfigCorrida(
        producto=producto,  # type: ignore[arg-type]
        escenario=escenario,  # type: ignore[arg-type]
        estrategia=estrategia,  # type: ignore[arg-type]
        semilla=42 + r,
        replica=r,
    )


# --- Apagadas ------------------------------------------------------------------------------------


def test_extensiones_por_defecto_estan_apagadas() -> None:
    assert not SIN_EXTENSIONES.activa and not Extensiones().activa
    assert Extensiones(beta_aceptacion=1.0).activa


@pytest.mark.parametrize("estrategia", ["E1", "E2", "E2R", "E3"])
def test_valores_por_defecto_dan_el_caso_base_byte_a_byte(estrategia: str) -> None:
    cfg = _cfg("pollo", "D3", estrategia)
    assert a_json(simular(cfg)) == a_json(simular(cfg, extensiones=Extensiones()))


def test_rho_cero_conserva_la_extraccion() -> None:
    cfg = _cfg("fresa", "D4", "E1")
    assert muestrear_corrida(cfg) == muestrear_corrida(cfg, rho_cinetica=0.0, tau_termico_h=0.0)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"tau_termico_h": -1.0},
        {"costo_desvio_fijo": -0.1},
        {"costo_desvio_km": math.inf},
        {"capacidad_pamplona_kg": -5.0},
        {"beta_aceptacion": -2.0},
        {"rho_cinetica": 1.0},
    ],
)
def test_parametros_invalidos(kwargs: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        Extensiones(**kwargs)


# --- Inercia térmica -----------------------------------------------------------------------------


def test_inercia_termica_primer_orden_y_continua() -> None:
    perfil = construir_perfil_escenario("D4", inicio_h=2.0, duracion_h=8.0)
    import dataclasses

    lento = dataclasses.replace(perfil, tau_termico_h=3.0)
    assert lento.temperatura_c(1.9) == T_REF_C
    assert lento.temperatura_c(2.0) == pytest.approx(T_REF_C)
    assert lento.temperatura_c(5.0) == pytest.approx(T_REF_C + 11.0 * (1.0 - math.exp(-1.0)))
    en_fin = lento.temperatura_c(10.0 - 1e-9)
    assert lento.temperatura_c(10.0) == pytest.approx(en_fin, abs=1e-6)
    assert lento.temperatura_c(13.0) == pytest.approx(T_REF_C + (en_fin - T_REF_C) * math.exp(-1.0))
    assert all(T_REF_C <= lento.temperatura_c(t / 4) < 15.0 for t in range(200))
    # Sin inercia, el escalón de §5
    assert perfil.temperatura_c(2.0) == 15.0 and perfil.temperatura_c(10.0) == T_REF_C


def test_inercia_termica_reduce_la_perdida_en_d4() -> None:
    cfg = _cfg("pollo", "D4", "E1")
    base = simular(cfg)
    lento = simular(cfg, extensiones=Extensiones(tau_termico_h=3.0))
    assert lento.indicadores.perdida_calidad_pp < base.indicadores.perdida_calidad_pp
    assert max(p.temp_c for p in lento.serie) < 15.0


def test_inercia_termica_converge_t_decision_y_calidad() -> None:
    """AG-H013: pollo D4+E2 con tau_termico_h=3.0 y q0=0.78 bisecta la alerta térmica y converge en dt."""
    ext = Extensiones(tau_termico_h=3.0)
    c_grueso = simular(
        ConfigCorrida(
            producto="pollo",
            escenario="D4",
            estrategia="E2",
            semilla=42,
            replica=0,
            q0=0.78,
            dt_h=0.25,
        ),
        extensiones=ext,
    )
    c_fino = simular(
        ConfigCorrida(
            producto="pollo",
            escenario="D4",
            estrategia="E2",
            semilla=42,
            replica=0,
            q0=0.78,
            dt_h=0.015625,
        ),
        extensiones=ext,
    )
    assert c_grueso.indicadores.t_decision_h is not None
    assert c_fino.indicadores.t_decision_h is not None
    assert abs(c_grueso.indicadores.t_decision_h - c_fino.indicadores.t_decision_h) < 1e-4
    assert abs(c_grueso.serie[-1].q - c_fino.serie[-1].q) < 1e-5


# --- Costo del desvío ----------------------------------------------------------------------------


def test_costo_fijo_resta_del_valor_recuperado() -> None:
    cfg = _cfg("fresa", "D3", "E2")
    base = simular(cfg)
    assert base.indicadores.hubo_desvio
    con = simular(cfg, extensiones=Extensiones(costo_desvio_fijo=0.05))
    esperado = base.indicadores.valor_recuperado_pct - 100.0 * 0.05 / base.q0
    assert con.indicadores.valor_recuperado_pct == pytest.approx(esperado, abs=2e-4)
    assert con.indicadores.desperdicio_pct == base.indicadores.desperdicio_pct
    assert con.indicadores.indice_resiliencia == base.indicadores.indice_resiliencia


def test_costo_no_afecta_a_quien_no_desvia() -> None:
    cfg = _cfg("fresa", "D3", "E1")
    assert a_json(simular(cfg)) == a_json(simular(cfg, extensiones=Extensiones(costo_desvio_fijo=0.3)))


def test_el_agente_ve_el_costo_y_deja_de_desviar() -> None:
    """Pollo/D3: E2R desvía; si desviar cuesta casi todo su valor, continúa."""
    cfg = _cfg("pollo", "D3", "E2R")
    assert simular(cfg).indicadores.hubo_desvio
    caro = simular(cfg, extensiones=Extensiones(costo_desvio_fijo=0.9))
    assert not caro.indicadores.hubo_desvio
    assert all(rec.valor_esperado_desviar == 0.0 for rec in caro.recomendaciones)


# --- Capacidad de Pamplona -----------------------------------------------------------------------


def test_capacidad_conserva_el_balance() -> None:
    estado = [80.0, 0.0, 0.0, 0.8, 0.0, 1000.0, 0.0, 0.0, 700.0]
    ajustado = aplicar_capacidad_pamplona(estado, Extensiones(capacidad_pamplona_kg=600.0))
    assert ajustado[IDX_R] == 600.0 and ajustado[IDX_W] == 400.0
    assert ajustado[IDX_S_R] == pytest.approx(420.0)
    assert ajustado[IDX_I] + ajustado[IDX_R] + ajustado[IDX_W] == pytest.approx(1000.0)
    assert aplicar_capacidad_pamplona(estado, SIN_EXTENSIONES) == estado


def test_capacidad_reduce_el_valor_del_rescate() -> None:
    cfg = _cfg("fresa", "D3", "E2")
    base = simular(cfg)
    assert base.estado == "rescatado"
    con = simular(cfg, extensiones=Extensiones(capacidad_pamplona_kg=600.0))
    assert con.indicadores.desperdicio_pct == pytest.approx(base.indicadores.desperdicio_pct + 40.0, abs=1e-3)
    assert con.indicadores.valor_recuperado_pct == pytest.approx(
        0.6 * base.indicadores.valor_recuperado_pct, abs=1e-3
    )


# --- Aceptación logística ------------------------------------------------------------------------


def test_probabilidad_de_aceptacion() -> None:
    ext = Extensiones(beta_aceptacion=10.0)
    assert ext.probabilidad_aceptacion(0.5, 0.0) == pytest.approx(0.5)
    assert ext.probabilidad_aceptacion(0.5, 0.1) == pytest.approx(1.0 / (1.0 + math.exp(-1.0)))
    assert ext.probabilidad_aceptacion(0.0, 0.5) == 0.0 and ext.probabilidad_aceptacion(1.0, -0.5) == 1.0
    for c in (0.13, 0.5, 0.731, 0.99):
        assert SIN_EXTENSIONES.probabilidad_aceptacion(c, 0.4) == c


def test_aceptacion_logistica_cambia_la_respuesta_del_operador() -> None:
    """Con u entre C_n y p_acep, el operador base rechaza y el logístico acepta."""
    cfg = ConfigCorrida(
        producto="pollo", escenario="D3", estrategia="E3", semilla=42 + 7, replica=7, confianza_inicial=0.3
    )
    base = simular(cfg)
    con = simular(cfg, extensiones=Extensiones(beta_aceptacion=50.0))
    ops_base = [d for d in base.decisiones if d.actor == "operador"]
    ops_con = [d for d in con.decisiones if d.actor == "operador"]
    assert ops_base and ops_con
    assert sum(bool(d.aceptada) for d in ops_con) >= sum(bool(d.aceptada) for d in ops_base)


# --- Correlación cinética ------------------------------------------------------------------------


def test_correlacion_cinetica() -> None:
    zk, ze = [], []
    for s in range(400):
        cfg = ConfigCorrida(producto="fresa", escenario="D4", estrategia="E1", semilla=s, replica=0)
        base, _ = muestrear_corrida(cfg)
        m, _ = muestrear_corrida(cfg, rho_cinetica=0.8)
        assert (
            m.z_k_ref == base.z_k_ref
            and m.q0 == base.q0
            and m.u_aceptacion_operador == base.u_aceptacion_operador
        )
        assert abs(m.z_ea) <= 0.10
        zk.append(m.z_k_ref)
        ze.append(m.z_ea)
    assert statistics.correlation(zk, ze) > 0.6


# --- Pesos de los escenarios y sensibilidad ------------------------------------------------------


def _celda(esc: str, est: str, valor: float) -> CeldaExperimento:
    e = Estadistico(media=valor, de=0.0, ic95_inf=valor, ic95_sup=valor, mediana=valor)
    return CeldaExperimento(
        producto="fresa",
        escenario=esc,  # type: ignore[arg-type]
        estrategia=est,  # type: ignore[arg-type]
        n=1,
        valor_recuperado_pct=e,
        desperdicio_pct=e,
        perdida_calidad_pp=e,
        indice_resiliencia=e,
        frac_entregado=1.0,
        frac_rescatado=0.0,
        frac_perdido=0.0,
        pct_desvios=0.0,
        pct_desvios_innecesarios=0.0,
    )


def test_pesos_suman_uno() -> None:
    for pesos in PESOS_ESCENARIOS.values():
        assert sum(pesos.values()) == pytest.approx(1.0)
        assert set(pesos) == {"D0", "D1", "D2", "D3", "D4"}


def test_valor_esperado_ponderado() -> None:
    celdas = [_celda(esc, "E1", v) for esc, v in zip(["D0", "D1", "D2", "D3", "D4"], [100, 90, 80, 0, 50])]
    (fila,) = valor_esperado_ponderado(celdas, PESOS_ESCENARIOS["ilustrativos"])
    assert fila["valor_recuperado_pct"] == pytest.approx(0.5 * 100 + 0.2 * 90 + 0.15 * 80 + 0.1 * 50)
    (uni,) = valor_esperado_ponderado(celdas, PESOS_ESCENARIOS["uniformes"])
    assert uni["valor_recuperado_pct"] == pytest.approx(64.0)


def test_sensibilidad_extensiones_una_fila_por_celda() -> None:
    filas = sensibilidad_extensiones(
        "fresa",
        replicas=2,
        estrategias=("E1", "E2"),
        extensiones={"capacidad_pamplona": Extensiones(capacidad_pamplona_kg=600.0)},
    )
    assert [(f["escenario"], f["estrategia"]) for f in filas] == [
        ("D2", "E1"),
        ("D2", "E2"),
        ("D3", "E1"),
        ("D3", "E2"),
    ]
    e1_d3 = filas[2]
    assert e1_d3["valor_base_pct"] == e1_d3["valor_extension_pct"]
