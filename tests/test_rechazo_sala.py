"""T-48: la Sala usa la misma regla de rechazo que el simulador («statu quo», CLAUDE.md §6)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from sim_core.contracts import ConfigCorrida, ContratoInvalido, DecisionOperador, ResultadoCorrida, a_dict
from sim_core.params import MODO_RECHAZO_OPERADOR_DEFAULT
from sim_core.simulate import simular
from sim_core.strategies import accion_segun_respuesta
from sim_core.trust import simular_campana_confianza

# Reglas de decisión con los instantes declarados; el control temporal (rc.3) está en test_reloj_decisiones.py
pytestmark = pytest.mark.usefixtures("reloj_decisiones_cliente")

RAIZ = Path(__file__).resolve().parents[1]
# fresa-D3-E3-r007: el primer ciclo recomienda continuar. pollo-D3-E3-r002: recomienda desviar.
CFG_CONTINUAR = ConfigCorrida(producto="fresa", escenario="D3", estrategia="E3", semilla=49, replica=7)
CFG_DESVIAR = ConfigCorrida(producto="pollo", escenario="D3", estrategia="E3", semilla=44, replica=2)


def _humana(
    corrida: ResultadoCorrida, k: int, aceptada: bool, accion_tomada: str | None = None
) -> DecisionOperador:
    ciclo = corrida.decisiones[k]
    recomendada = ciclo.accion_recomendada
    assert recomendada is not None
    t = ciclo.t_alerta_h + 0.5
    return DecisionOperador(
        lote_id=corrida.run_id,
        t_alerta_h=ciclo.t_alerta_h,
        t_decision_h=t,
        accion_recomendada=recomendada,
        accion_tomada=accion_tomada or accion_segun_respuesta(recomendada, aceptada, "statu_quo"),  # type: ignore[arg-type]
        actor="operador",
        retardo_h=0.5,
        aceptada=aceptada,
    )


def _delta_tras(corrida: ResultadoCorrida, t: float) -> int:
    return next(p.delta for p in corrida.serie if p.t_h >= t + 1e-6)


def test_regla_de_accion() -> None:
    assert MODO_RECHAZO_OPERADOR_DEFAULT == "statu_quo"
    assert accion_segun_respuesta("continuar", False, "statu_quo") == "continuar"
    assert accion_segun_respuesta("desviar", False, "statu_quo") == "continuar"
    assert accion_segun_respuesta("desviar", True, "statu_quo") == "desviar"
    assert accion_segun_respuesta("continuar", False, "contraria") == "desviar"


def test_rechazar_continuar_no_desvia() -> None:
    base = simular(CFG_CONTINUAR)
    assert base.decisiones[0].accion_recomendada == "continuar"
    humana = _humana(base, 0, aceptada=False)
    r = simular(CFG_CONTINUAR, decisiones_operador=[humana])
    d = r.decisiones[0]
    assert (d.actor, d.accion_tomada, d.aceptada) == ("operador", "continuar", False)
    assert _delta_tras(r, d.t_decision_h) == 0
    assert not r.indicadores.hubo_desvio


def test_rechazar_desviar_mantiene_destino_y_vuelve_a_consultar() -> None:
    base = simular(CFG_DESVIAR)
    assert base.decisiones[0].accion_recomendada == "desviar"
    primera = _humana(base, 0, aceptada=False)
    r = simular(CFG_DESVIAR, decisiones_operador=[primera])
    d0, d1 = r.decisiones[0], r.decisiones[1]
    assert (d0.accion_tomada, d0.aceptada) == ("continuar", False)
    assert _delta_tras(r, d0.t_decision_h) == 0
    # La recomendación se repite en la siguiente consulta horaria
    assert d1.accion_recomendada == "desviar"
    assert d0.t_decision_h < d1.t_alerta_h <= d0.t_decision_h + 1.0 + 1e-6

    # Segundo rechazo humano: decide el humano, sin escalamiento al supervisor (CLAUDE.md §6)
    segunda = _humana(r, 1, aceptada=False)
    r2 = simular(CFG_DESVIAR, decisiones_operador=[primera, segunda])
    assert (r2.decisiones[1].actor, r2.decisiones[1].accion_tomada, r2.decisiones[1].escalado) == (
        "operador",
        "continuar",
        False,
    )
    # Los rechazos humanos cuentan para el contador: si el operador simulado rechaza otra vez «desviar»
    # en un ciclo posterior, decide el supervisor; nunca queda un rechazo simulado de «desviar».
    for x in r2.decisiones[2:]:
        assert not (x.actor == "operador" and x.aceptada is False and x.accion_recomendada == "desviar")


def test_accion_incoherente_con_el_rechazo_se_rechaza() -> None:
    base = simular(CFG_CONTINUAR)
    incoherente = _humana(base, 0, aceptada=False, accion_tomada="desviar")  # «haz lo contrario»
    with pytest.raises(ContratoInvalido, match="statu_quo"):
        simular(CFG_CONTINUAR, decisiones_operador=[incoherente])
    # Con el modo de sensibilidad "contraria", esa misma decisión sí es coherente
    r = simular(CFG_CONTINUAR, decisiones_operador=[incoherente], rechazo="contraria")
    assert r.decisiones[0].accion_tomada == "desviar"


def test_api_fija_la_accion_con_el_modo_por_defecto() -> None:
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient

    from sim_core.api import GestorSimulacionAPI, create_app

    gestor = GestorSimulacionAPI(precalentar=False)
    cliente = TestClient(create_app(gestor))
    sesion = {"X-Sesion-DesvioLab": cliente.post("/api/sesiones").json()["sesion_id"]}
    for cfg, recomendada in ((CFG_CONTINUAR, "continuar"), (CFG_DESVIAR, "desviar")):
        base = gestor.ejecutar_simulacion(cfg)
        # La web envía la acción recomendada y aceptada = false; el servidor aplica «statu quo»
        cuerpo = a_dict(_humana(base, 0, aceptada=False, accion_tomada=recomendada))
        r = cliente.post("/api/decision", json=cuerpo, headers=sesion)
        assert r.status_code == 200, r.text
        d = r.json()["decisiones"][0]
        assert (d["accion_tomada"], d["aceptada"], d["actor"]) == ("continuar", False, "operador")
        # Repetir la misma decisión es idempotente
        assert cliente.post("/api/decision", json=cuerpo, headers=sesion).json()["decisiones"][0] == d


def test_operador_y_supervisor_simulados_registran_aceptada() -> None:
    corridas = [simular(ConfigCorrida(producto="pollo", escenario="D3", estrategia="E3", semilla=42 + r, replica=r))
                for r in range(10)]  # fmt: skip
    decisiones = [d for c in corridas for d in c.decisiones]
    assert decisiones and all(d.aceptada is not None for d in decisiones)
    for d in decisiones:
        if d.actor == "supervisor":
            assert d.aceptada is True and d.accion_tomada == d.accion_recomendada
        elif d.aceptada is False:
            assert d.accion_tomada == "continuar"  # «statu quo»
    e2 = simular(ConfigCorrida(producto="pollo", escenario="D3", estrategia="E2", semilla=42, replica=0))
    assert all(d.aceptada is None for d in e2.decisiones)


def test_campana_usa_la_aceptacion_registrada() -> None:
    camp = simular_campana_confianza(producto="fresa", n_viajes=12)
    con_rec = [v for v in camp.viajes if v.accion_recomendada is not None]
    assert con_rec and all(v.aceptada is not None for v in con_rec)


def test_textos_de_la_sala_coinciden_con_el_comportamiento() -> None:
    # H-22: el modo viene del catálogo generado desde params.py; dominio.ts lo re-exporta
    catalogo = (RAIZ / "web/frontend/src/catalogo.generado.ts").read_text(encoding="utf-8")
    sala = (RAIZ / "web/frontend/src/views/Sala.tsx").read_text(encoding="utf-8")
    modo = re.search(r"export const MODO_RECHAZO: [^=]+= [\"'](\w+)[\"'];", catalogo)
    assert modo is not None and modo.group(1) == MODO_RECHAZO_OPERADOR_DEFAULT
    assert "acción alternativa" not in sala
    assert "textoRechazo(rec.accion)" in sala
    # La Sala no decide el modo: envía aceptada y la acción recomendada
    assert "aceptada: aceptar" in sala and "accion_tomada: recomendada" in sala
