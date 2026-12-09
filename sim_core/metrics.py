"""Cálculo de indicadores de desempeño y resiliencia operativa (CLAUDE.md §3.7).

Incluye:
- Valor recuperado (%) = 100 * (S_E + alpha * S_R) / (I0 * Q0)
- Desperdicio (%) = 100 * W / I0
- Inventario aprovechado (%) = 100 * (E + R) / I0
- Calidad media Qm = (S_E + S_R) / (E + R) (None si E + R = 0) y Pérdida de calidad (pp)
- Índice de Resiliencia IR (ecuación 8) integrado por regla del trapecio sobre la malla de salida
- Evaluación contrafactual de `desvio_innecesario` y `acierto_recomendacion` (A_n)
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise

from sim_core.contracts import (
    Accion,
    DecisionOperador,
    Destino,
    EstadoLote,
    EstrategiaId,
    Indicadores,
    PuntoSerie,
    RecomendacionAgente,
)
from sim_core.model import IDX_E, IDX_R, IDX_S_E, IDX_S_R, IDX_W, IDX_X, Latches
from sim_core.params import ALPHA, C_EPS, I0_KG, L_P_KM


def calcular_ir_trapecio(
    serie: Sequence[PuntoSerie],
    tf_h: float,
    t0_h: float = 0.0,
    *,
    p0: float | None = None,
    alpha: float = ALPHA,
) -> float:
    """Integra el Índice de Resiliencia IR de la ecuación (8) con la regla del trapecio (CLAUDE.md §3.7).

    IR = [1 / (tf - t0)] * integral_{t0}^{tf} [P(t) / P0] dt
    """
    horizonte = float(tf_h) - float(t0_h)
    if horizonte <= 0.0 or not serie:
        return 0.0
    if len(serie) == 1:
        return max(0.0, min(1.0, float(serie[0].valor_rel)))

    # Corrección del defecto B (DL-09): P(t) = p_dest·I·Q + S_E + α·S_R salta cuando δ pasa a 1 (p_dest de
    # 1 a α). La malla guarda en t_δ solo el punto del régimen nuevo; en el tramo que termina en t_δ el
    # trapecio usa el límite por la izquierda, P(t_δ⁻) = P(t_δ⁺) + (1 − α)·I·Q, así que cada subintervalo
    # integra una función continua y la regla vuelve a ser de segundo orden.
    if p0 is None:
        primero = serie[0]
        p0 = (
            float(primero.inventario_kg) * float(primero.q) / float(primero.valor_rel)
            if float(primero.valor_rel) > 0.0
            else 0.0
        )
    area = 0.0
    for a, b in pairwise(serie):
        dt = float(b.t_h) - float(a.t_h)
        if dt > 0.0:
            v_b = float(b.valor_rel)
            if a.delta == 0 and b.delta == 1 and p0 > 0.0:
                v_b += (1.0 - float(alpha)) * float(b.inventario_kg) * float(b.q) / p0
            area += 0.5 * (float(a.valor_rel) + v_b) * dt

    ir = area / horizonte
    return max(0.0, min(1.0, ir))


def determinar_estado_y_destino(
    latches: Latches,
    serie: Sequence[PuntoSerie],
    estado_final: Sequence[float],
) -> tuple[EstadoLote, Destino]:
    """Determina el EstadoLote y el Destino final al concluir la corrida."""
    if latches.phi == 1:
        return "perdido", "perdido"
    if latches.a_e == 1:
        return "entregado", "bucaramanga"
    if latches.a_d == 1:
        return "rescatado", "pamplona"

    # Aún no llegó al destino al finalizar tf_h
    if latches.delta == 1:
        return "desviado", "en_transito"
    c_ult = serie[-1].c if serie else 1.0
    x_ult = estado_final[IDX_X]
    if c_ult <= C_EPS and x_ult >= L_P_KM - 1e-6:
        return "detenido", "en_transito"
    return "en_transito", "en_transito"


def valor_recuperado_de_estado(
    estado_final: Sequence[float],
    q0: float,
    i0_kg: float = I0_KG,
    alpha: float = ALPHA,
    costo_desvio: float = 0.0,
) -> float:
    """Calcula el porcentaje de valor recuperado 100 * (S_E + alpha * S_R) / (I0 * Q0).

    `costo_desvio` (extensión de §5.1, fracción de I0 · 1) resta I0 · costo del numerador; por defecto 0.
    """
    denom = float(i0_kg) * float(q0)
    if denom <= 0.0:
        return 0.0
    s_e = max(0.0, float(estado_final[IDX_S_E]))
    s_r = max(0.0, float(estado_final[IDX_S_R]))
    val = 100.0 * (s_e + float(alpha) * s_r - float(i0_kg) * float(costo_desvio)) / denom
    return max(0.0, min(100.0, val))


def construir_indicadores(
    *,
    estrategia: EstrategiaId,
    serie: Sequence[PuntoSerie],
    estado_final: Sequence[float],
    latches: Latches,
    q0: float,
    tf_h: float,
    t0_h: float = 0.0,
    i0_kg: float = I0_KG,
    alpha: float = ALPHA,
    recomendaciones: Sequence[RecomendacionAgente] = (),
    decisiones: Sequence[DecisionOperador] = (),
    valor_recuperado_continuar_pct: float | None = None,
    valor_recuperado_desviar_pct: float | None = None,
    entregado_en_bucaramanga_sin_desvio: bool | None = None,
    acierto_ex_ante: bool | None = None,
    costo_desvio: float = 0.0,
) -> tuple[Indicadores, EstadoLote]:
    """Construye el contrato `Indicadores` y el `EstadoLote` final de una corrida."""
    e_kg = max(0.0, float(estado_final[IDX_E]))
    r_kg = max(0.0, float(estado_final[IDX_R]))
    w_kg = max(0.0, float(estado_final[IDX_W]))
    s_e = max(0.0, float(estado_final[IDX_S_E]))
    s_r = max(0.0, float(estado_final[IDX_S_R]))

    val_rec_pct = valor_recuperado_de_estado(
        estado_final, q0=q0, i0_kg=i0_kg, alpha=alpha, costo_desvio=costo_desvio
    )
    desp_pct = max(0.0, min(100.0, 100.0 * w_kg / float(i0_kg))) if i0_kg > 0.0 else 0.0
    aprov_pct = max(0.0, min(100.0, 100.0 * (e_kg + r_kg) / float(i0_kg))) if i0_kg > 0.0 else 0.0

    masa_aprovechada = e_kg + r_kg
    if masa_aprovechada > 1e-6:
        qm: float | None = max(0.0, min(1.0, (s_e + s_r) / masa_aprovechada))
        perdida_pp = max(0.0, (float(q0) - qm) * 100.0)
    else:
        qm = None
        perdida_pp = float(q0) * 100.0

    ir = calcular_ir_trapecio(serie, tf_h=tf_h, t0_h=t0_h, p0=float(i0_kg) * float(q0), alpha=alpha)
    estado_lote, destino = determinar_estado_y_destino(latches, serie, estado_final)
    hubo_desvio = bool(latches.delta == 1)
    t_decision = decisiones[-1].t_decision_h if decisiones else None

    # Evaluación de desvío innecesario (solo cuando hubo desvío)
    desvio_innecesario: bool | None = None
    if hubo_desvio:
        if entregado_en_bucaramanga_sin_desvio is not None and valor_recuperado_continuar_pct is not None:
            desvio_innecesario = bool(
                entregado_en_bucaramanga_sin_desvio and (valor_recuperado_continuar_pct > val_rec_pct + 1e-6)
            )
        elif valor_recuperado_continuar_pct is not None:
            desvio_innecesario = bool(valor_recuperado_continuar_pct > val_rec_pct + 1e-6)
        else:
            desvio_innecesario = False

    # A_n ex post (definición hasta T-56): la recomendación era la mejor con la duración real.
    # Desde T-56, A_n (acierto_recomendacion) es el ex ante que calcula el controlador (CLAUDE.md §3.6).
    acierto_rec: bool | None = None
    if estrategia in ("E3", "E2R") and recomendaciones:
        accion_rec: Accion = recomendaciones[-1].accion
        v_cont = (
            valor_recuperado_continuar_pct
            if valor_recuperado_continuar_pct is not None
            else (val_rec_pct if not hubo_desvio else 0.0)
        )
        v_desv = (
            valor_recuperado_desviar_pct
            if valor_recuperado_desviar_pct is not None
            else (val_rec_pct if hubo_desvio else 0.0)
        )
        if accion_rec == "continuar":
            acierto_rec = bool(v_cont >= v_desv - 1e-6)
        else:
            acierto_rec = bool(v_desv >= v_cont - 1e-6)

    indicadores = Indicadores(
        valor_recuperado_pct=round(val_rec_pct, 4),
        desperdicio_pct=round(desp_pct, 4),
        inventario_aprovechado_pct=round(aprov_pct, 4),
        perdida_calidad_pp=round(perdida_pp, 4),
        calidad_media=round(qm, 6) if qm is not None else None,
        indice_resiliencia=round(ir, 6),
        destino_final=destino,
        hubo_desvio=hubo_desvio,
        t_decision_h=round(t_decision, 6) if t_decision is not None else None,
        desvio_innecesario=desvio_innecesario,
        acierto_recomendacion=acierto_ex_ante if estrategia in ("E3", "E2R") and recomendaciones else None,
        acierto_recomendacion_ex_post=acierto_rec,
    )
    return indicadores, estado_lote
