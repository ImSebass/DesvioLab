"""Agente sustituto basado en reglas de valor esperado para la estrategia E3 (CLAUDE.md §6).

Implementa el mismo contrato que el agente LLM:
  recomendar_sustituto(EstadoAgente) -> RecomendacionAgente
Se utiliza en todas las réplicas Monte Carlo y como respaldo (fallback) del agente LLM.
"""

from __future__ import annotations

from sim_core.contracts import Accion, EstadoAgente, RecomendacionAgente


def calcular_valores_esperados(estado: EstadoAgente) -> tuple[float, float, float]:
    """Calcula (q_esperada_bucaramanga, valor_esperado_continuar, valor_esperado_desviar).

    Según CLAUDE.md §6:
    - Continuar a Bucaramanga: Q_est_rep * 1 si Q_est_rep >= Q_min,E (usa Q_est si no hay reporte), si no 0.
    - Desviar a Pamplona: alpha * Q_en_Pamplona si Q_en_Pamplona >= Q_min,D, si no 0 (con las extensiones de
      §5.1, por la fracción que compra Pamplona y menos el costo del desvío).
    """
    q_bga = estado.q_est_reporte if estado.q_est_reporte is not None else estado.q_est
    q_bga = max(0.0, min(1.0, float(q_bga)))

    ve_continuar = q_bga if q_bga >= estado.q_min_e else 0.0

    q_pam = max(0.0, min(1.0, float(estado.q_en_pamplona)))
    # Extensiones (CLAUDE.md §5.1): Pamplona compra solo una fracción del lote y desviar tiene un costo,
    # ambos como fracción del valor inicial. Sin extensiones (1 y 0) la regla es la de siempre.
    ve_desviar = (
        float(estado.alpha) * q_pam * float(estado.fraccion_aceptada_pamplona) - float(estado.costo_desvio)
        if q_pam >= estado.q_min_d
        else 0.0
    )
    ve_desviar = max(0.0, min(1.0, ve_desviar))

    return q_bga, ve_continuar, ve_desviar


def recomendar_sustituto(estado: EstadoAgente) -> RecomendacionAgente:
    """Evalúa el EstadoAgente mediante reglas de valor esperado y devuelve RecomendacionAgente."""
    q_bga, ve_continuar, ve_desviar = calcular_valores_esperados(estado)

    accion: Accion = "continuar" if ve_continuar >= ve_desviar else "desviar"

    margen = abs(ve_continuar - ve_desviar)
    confianza = min(0.95, max(0.55, 0.65 + 0.85 * margen))

    rep = estado.reporte_via
    if rep.duracion_estimada_h is not None and rep.capacidad_reportada is not None:
        if rep.cierre_reportado:
            contexto_via = f"El cierre vial se estima en {rep.duracion_estimada_h:.1f} h."
        else:
            contexto_via = (
                f"La restricción vial (c={rep.capacidad_reportada:.2f}) "
                f"se estima en {rep.duracion_estimada_h:.1f} h."
            )
    else:
        contexto_via = (
            f"Condición operativa con T={estado.temp_c:.1f} °C y capacidad c={estado.c_actual:.2f}."
        )

    if accion == "continuar":
        justificacion = (
            f"{contexto_via} Continuando a Bucaramanga, la calidad proyectada al arribo es "
            f"{q_bga * 100:.1f} % (umbral {estado.q_min_e * 100:.0f} %), con valor esperado "
            f"{ve_continuar:.3f} frente a {ve_desviar:.3f} al desviar a Pamplona "
            f"(α={estado.alpha:.2f}, Q={estado.q_en_pamplona * 100:.1f} %). "
            f"Recomiendo continuar y monitorear el lote."
        )
    else:
        motivo_bga = (
            f"no alcanzaría el mínimo de {estado.q_min_e * 100:.0f} % ({q_bga * 100:.1f} %)"
            if q_bga < estado.q_min_e
            else f"daría un valor esperado menor ({ve_continuar:.3f})"
        )
        justificacion = (
            f"{contexto_via} Continuar a Bucaramanga {motivo_bga}. "
            f"Desviando a Pamplona (a {estado.distancia_a_pamplona_km:.1f} km) el lote llegaría con "
            f"{estado.q_en_pamplona * 100:.1f} % de calidad (≥ {estado.q_min_d * 100:.0f} %) y "
            f"valor esperado {ve_desviar:.3f} vs {ve_continuar:.3f}. Recomiendo desviar a Pamplona."
        )

    if len(justificacion) > 600:
        justificacion = justificacion[:597] + "..."

    return RecomendacionAgente(
        accion=accion,
        valor_esperado_continuar=round(ve_continuar, 4),
        valor_esperado_desviar=round(ve_desviar, 4),
        justificacion=justificacion,
        confianza_agente=round(confianza, 2),
        fuente="sustituto",
        modelo=None,
        cache_hit=False,
        t_h=estado.t_h,
    )
