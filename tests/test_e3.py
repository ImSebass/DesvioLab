"""E3: re-consulta tras un rechazo y escalamiento al segundo rechazo (CLAUDE.md §6, T-03)."""

from __future__ import annotations

from itertools import pairwise

import pytest

from sim_core import strategies as modulo_estrategias
from sim_core.contracts import ConfigCorrida, DecisionOperador, a_json, desde_json
from sim_core.simulate import simular


def _caso_solicitud_10(**extra: object) -> ConfigCorrida:
    base: dict[str, object] = {
        "producto": "fresa",
        "escenario": "D3",
        "estrategia": "E3",
        "semilla": 44,
        "replica": 2,
        "q0": 0.75,
        "duracion_disrupcion_h": 72.0,
        "tf_h": 200.0,
        "confianza_inicial": 0.0,
    }
    base.update(extra)
    return ConfigCorrida(**base)  # type: ignore[arg-type]


@pytest.mark.parametrize("rechazo", ["statu_quo", "contraria"])
def test_caso_solicitud_10_termina_rescatado(rechazo: str) -> None:
    corrida = simular(_caso_solicitud_10(), rechazo=rechazo)  # type: ignore[arg-type]
    assert corrida.estado == "rescatado"
    assert corrida.indicadores.valor_recuperado_pct > 0.0
    # Antes de T-03 la segunda decisión llegaba a t = 75,57 h con el lote perdido
    assert all(d.t_decision_h < 10.0 for d in corrida.decisiones)


def test_escalamiento_tras_segundo_rechazo() -> None:
    corrida = simular(_caso_solicitud_10(), rechazo="statu_quo")
    decisiones = corrida.decisiones
    rechazos = [d for d in decisiones if d.actor == "operador" and d.accion_tomada != d.accion_recomendada]
    assert len(rechazos) == 1 and rechazos[0].accion_recomendada == "desviar"
    ultima = decisiones[-1]
    assert ultima.actor == "supervisor" and ultima.escalado is True
    assert ultima.motivo_escalamiento == "segundo_rechazo"
    assert ultima.accion_tomada == ultima.accion_recomendada == "desviar"
    assert ultima.t_decision_h > rechazos[0].t_decision_h
    assert any(e.tipo == "escalamiento" and "segundo rechazo" in e.detalle for e in corrida.eventos)
    # El contrato admite el motivo nuevo
    assert desde_json(DecisionOperador, a_json(ultima)) == ultima


def test_sin_escalamiento_si_el_operador_acepta() -> None:
    corrida = simular(_caso_solicitud_10(confianza_inicial=1.0), rechazo="statu_quo")
    assert all(d.motivo_escalamiento != "segundo_rechazo" for d in corrida.decisiones)
    assert corrida.estado == "rescatado"


@pytest.mark.parametrize("confianza", [0.0, 1.0])
def test_como_maximo_una_consulta_por_hora(confianza: float, monkeypatch: pytest.MonkeyPatch) -> None:
    instantes: list[float] = []
    original = modulo_estrategias.recomendar_sustituto

    def espia(estado, *a, **k):  # type: ignore[no-untyped-def]
        instantes.append(estado.t_h)
        return original(estado, *a, **k)

    monkeypatch.setattr(modulo_estrategias, "recomendar_sustituto", espia)
    simular(_caso_solicitud_10(confianza_inicial=confianza), rechazo="statu_quo")
    assert len(instantes) >= 2 if confianza == 0.0 else len(instantes) >= 1
    for anterior, siguiente in pairwise(instantes):
        assert siguiente - anterior >= 1.0 - 1e-9


@pytest.mark.parametrize("semilla", [42, 43, 44, 45, 46])
def test_reapertura_solo_por_cambio_o_perdida(semilla: int) -> None:
    """Toda decisión abierta tras la primera se justifica por cambio de acción o por pérdida al continuar.

    En D3 el reporte de vía es constante durante el cierre, así que no hay reaperturas por reporte.
    """
    corrida = simular(
        ConfigCorrida(
            producto="fresa", escenario="D3", estrategia="E3", semilla=semilla, replica=semilla - 42,
            confianza_inicial=0.0,
        ),
        rechazo="statu_quo",
    )
    recs = corrida.recomendaciones
    for previa, actual in pairwise(recs):
        assert actual.accion != previa.accion or actual.valor_esperado_continuar <= 0.0 < actual.valor_esperado_desviar
