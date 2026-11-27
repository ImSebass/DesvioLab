"""E3: re-consulta tras un rechazo y escalamiento al segundo rechazo (CLAUDE.md §6, T-03)."""

from __future__ import annotations

from itertools import pairwise

import pytest

from sim_core import strategies as modulo_estrategias
from sim_core.contracts import ConfigCorrida, DecisionOperador, a_json, desde_json
from sim_core.disruptions import muestrear_corrida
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

    En D3 el reporte de vía es constante durante el cierre. T-46: con Q0 ~ U(0,80; 0,90) la primera alerta
    puede llegar antes del cierre (Q_est < Q_d sin reporte); entonces el inicio del cierre cambia el reporte
    y reabre el ciclo, que también es una condición de nueva decisión (CLAUDE.md §6).
    """
    corrida = simular(
        ConfigCorrida(
            producto="fresa",
            escenario="D3",
            estrategia="E3",
            semilla=semilla,
            replica=semilla - 42,
            confianza_inicial=0.0,
        ),
        rechazo="statu_quo",
    )
    _, perfil = muestrear_corrida(corrida.config)
    recs = corrida.recomendaciones
    for previa, actual in pairwise(recs):
        assert previa.t_h is not None and actual.t_h is not None
        assert (
            actual.accion != previa.accion
            or actual.valor_esperado_continuar <= 0.0 < actual.valor_esperado_desviar
            # t_h viene redondeado a 6 decimales: se evalúa justo después para no caer antes del cierre
            or perfil.obtener_reporte_via(actual.t_h + 1e-6) != perfil.obtener_reporte_via(previa.t_h + 1e-6)
        )


# --- T-12: modo interactivo con varias decisiones e historial completo -------------------------


def _humana(base: DecisionOperador, accion: str, retardo: float = 0.5) -> DecisionOperador:
    """Decisión humana sobre el ciclo que resolvió `base` (la decisión simulada de ese ciclo)."""
    return DecisionOperador(
        lote_id=base.lote_id,
        t_alerta_h=base.t_alerta_h,
        t_decision_h=base.t_alerta_h + retardo,
        accion_recomendada=base.accion_recomendada,
        accion_tomada=accion,  # type: ignore[arg-type]
        actor="operador",
        retardo_h=retardo,
    )


def test_historial_recomendaciones_completo() -> None:
    """Un cierre corto termina mientras la decisión está pendiente: la recomendación actualizada se agrega."""
    corrida = simular(
        ConfigCorrida(
            producto="fresa",
            escenario="D3",
            estrategia="E3",
            semilla=42,
            replica=0,
            inicio_disrupcion_h=1.0,
            duracion_disrupcion_h=1.0,
            tau_h_h=1.5,
        )
    )
    assert [r.t_h for r in corrida.recomendaciones] == [1.0, 2.0]
    assert len([e for e in corrida.eventos if e.tipo == "recomendacion"]) == len(corrida.recomendaciones)


def test_decisiones_humanas_secuenciales_en_simular() -> None:
    cfg = _caso_solicitud_10()
    base = simular(cfg, rechazo="statu_quo")
    assert len(base.decisiones) >= 2
    d1 = _humana(base.decisiones[0], "continuar")
    paso1 = simular(cfg, decisiones_operador=[d1], rechazo="statu_quo")
    # El ciclo 2 lo resolvió el operador simulado: es el siguiente pendiente para el humano
    d2 = _humana(paso1.decisiones[1], "continuar")
    assert d2.accion_recomendada == "desviar"
    paso2 = simular(cfg, decisiones_operador=[d1, d2], rechazo="statu_quo")
    assert [d.actor for d in paso2.decisiones[:2]] == ["operador", "operador"]
    assert paso2.decisiones[1].accion_tomada == "continuar"
    # Tras las decisiones humanas, E3 sigue: re-consulta horaria con el operador simulado
    assert len(paso2.decisiones) >= 3 and paso2.decisiones[2].t_alerta_h > d2.t_decision_h
    d3 = _humana(paso2.decisiones[2], "desviar")
    final = simular(cfg, decisiones_operador=[d1, d2, d3], rechazo="statu_quo")
    assert final.estado == "rescatado"
    assert final.decisiones[2].accion_tomada == "desviar" and final.decisiones[2].actor == "operador"
    # Dos rechazos humanos seguidos no se escalan (decide el humano)
    assert all(d.motivo_escalamiento != "segundo_rechazo" for d in final.decisiones)


def test_decision_humana_que_no_coincide_con_su_ciclo() -> None:
    from sim_core.contracts import ContratoInvalido

    cfg = _caso_solicitud_10()
    base = simular(cfg, rechazo="statu_quo")
    d1 = _humana(base.decisiones[0], "continuar")
    desfasada = _humana(base.decisiones[1], "continuar")
    desfasada = DecisionOperador(**{**desfasada.__dict__, "t_alerta_h": 5.0, "t_decision_h": 5.5})
    with pytest.raises(ContratoInvalido, match="ciclo"):
        simular(cfg, decisiones_operador=[d1, desfasada], rechazo="statu_quo")
    otra_accion = DecisionOperador(**{**d1.__dict__, "accion_recomendada": "desviar"})
    with pytest.raises(ContratoInvalido, match="recomendación"):
        simular(cfg, decisiones_operador=[otra_accion], rechazo="statu_quo")
    # Más decisiones que ciclos
    sin_ciclos = ConfigCorrida(producto="fresa", escenario="D0", estrategia="E3", semilla=42, replica=0)
    with pytest.raises(ContratoInvalido, match="no abrió"):
        simular(sin_ciclos, decisiones_operador=[DecisionOperador(**{**d1.__dict__, "lote_id": "x"})])


def test_contador_de_rechazos_se_reinicia_si_cambia_la_recomendacion(monkeypatch: pytest.MonkeyPatch) -> None:
    """FIX04 (Codex lote 2, T-03): desviar (rechazado) → continuar → desviar no es un segundo rechazo
    consecutivo de la misma recomendación; el cambio intermedio reinicia el contador (CLAUDE.md §6)."""
    from sim_core.contracts import RecomendacionAgente

    def agente(estado):  # type: ignore[no-untyped-def]
        continuar = 1.0 <= estado.t_h < 1.25
        return RecomendacionAgente(
            accion="continuar" if continuar else "desviar",
            valor_esperado_continuar=1.0 if continuar else 0.0,
            valor_esperado_desviar=0.0 if continuar else 1.0,
            justificacion="agente determinista de prueba",
            confianza_agente=0.9,
            t_h=estado.t_h,
        )

    monkeypatch.setattr(modulo_estrategias, "recomendar_sustituto", agente)
    r = simular(
        ConfigCorrida(
            producto="fresa",
            escenario="D3",
            estrategia="E3",
            semilla=42,
            replica=0,
            q0=0.70,
            inicio_disrupcion_h=1.25,
            duracion_disrupcion_h=72.0,
            tau_h_h=0.5,
            confianza_inicial=0.0,
        )
    )
    acciones = [rec.accion for rec in r.recomendaciones]
    assert "continuar" in acciones[1:], acciones  # hubo un cambio intermedio de recomendación
    for previa, dec in pairwise(r.decisiones):
        if dec.motivo_escalamiento == "segundo_rechazo":
            # Solo es segundo rechazo si nada cambió la recomendación desde el rechazo anterior
            intermedias = [
                rec.accion
                for rec in r.recomendaciones
                if previa.t_decision_h < (rec.t_h or 0.0) <= dec.t_decision_h
            ]
            assert all(a == dec.accion_recomendada for a in intermedias), (previa, dec, intermedias)
    assert not any(
        d.motivo_escalamiento == "segundo_rechazo" and d.t_decision_h == pytest.approx(1.75)
        for d in r.decisiones
    ), [(d.t_decision_h, d.actor, d.motivo_escalamiento) for d in r.decisiones]


def test_cambio_de_reporte_no_invalida_una_decision_humana_pendiente() -> None:
    """FIX05 (Codex lote 2, T-12): la respuesta humana al aviso de 1 h, tomada a las 2,2 h, es válida
    aunque el reporte de vía cambie a las 2 h (fin del bloqueo); se aplica en su instante (CLAUDE.md §6)."""
    config = ConfigCorrida(
        producto="fresa",
        escenario="D3",
        estrategia="E3",
        semilla=42,
        replica=0,
        inicio_disrupcion_h=1.0,
        duracion_disrupcion_h=1.0,
        tau_h_h=1.5,
    )
    simulada = simular(config)
    primera = simulada.decisiones[0]
    aviso = simulada.recomendaciones[0]  # lo que ve el humano en la Sala a la 1 h
    assert aviso.t_h == pytest.approx(1.0) and aviso.accion == "continuar"
    humana = DecisionOperador(
        lote_id=simulada.run_id,
        t_alerta_h=1.0,
        t_decision_h=2.2,
        accion_recomendada="continuar",
        accion_tomada="continuar",
        actor="operador",
        retardo_h=1.2,
        escalado=False,
        motivo_escalamiento=None,
        confianza_operador=primera.confianza_operador,
    )
    r = simular(config, decision_operador=humana)
    aplicada = r.decisiones[0]
    assert (aplicada.actor, aplicada.t_alerta_h, aplicada.t_decision_h) == ("operador", 1.0, 2.2)
    assert aplicada.accion_tomada == "continuar"


def test_decision_humana_sobre_la_recomendacion_actualizada_sigue_valida() -> None:
    """FIX05: quien responde al aviso actualizado por cambio de reporte (el que muestra la Sala) también vale."""
    config = ConfigCorrida(
        producto="fresa",
        escenario="D3",
        estrategia="E3",
        semilla=42,
        replica=0,
        inicio_disrupcion_h=1.0,
        duracion_disrupcion_h=1.0,
        tau_h_h=1.5,
    )
    ciclo = simular(config).decisiones[0]
    assert ciclo.t_alerta_h == pytest.approx(2.0)  # el cambio de reporte de las 2 h actualizó el ciclo
    r = simular(config, decision_operador=_humana(ciclo, ciclo.accion_recomendada, retardo=0.5))
    assert (r.decisiones[0].actor, r.decisiones[0].t_alerta_h) == ("operador", ciclo.t_alerta_h)
