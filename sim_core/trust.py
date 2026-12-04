"""Dinámica de confianza del operador humano entre viajes consecutivos (CLAUDE.md §3.6 y §7).

Ecuación (12):
  C_{n+1} = C_n + lambda * (A_n - C_n) ;   lambda = 1 - exp(-1 / tau_C) ;   p_acep = C_n
donde A_n = 1 si la acción recomendada por el agente IA era la mejor con la información disponible al
recomendar (ex ante, CLAUDE.md §3.6, T-56), y A_n = 0 en caso contrario. El A_n ex post (con la duración
real) se registra en `ViajeConfianza.acierto_ex_post` para comparar, pero no actualiza C.
"""

from __future__ import annotations

import random
from collections.abc import Sequence

from sim_core.contracts import (
    CONTRACT_VERSION,
    Accion,
    CampanaConfianza,
    ConfigCorrida,
    EscenarioId,
    ProductoId,
    ViajeConfianza,
)
from sim_core.extensiones import SIN_EXTENSIONES, Extensiones
from sim_core.params import (
    C_0_INICIAL,
    DT_H,
    MODO_RECHAZO_OPERADOR_DEFAULT,
    N_VIAJES_CAMPANA,
    SEMILLA_BASE_DEFAULT,
    TAU_C_VIAJES,
    TF_H,
    ModoRechazoOperador,
    lambda_confianza,
)
from sim_core.simulate import simular

ESCENARIOS_DISRUPCION: tuple[EscenarioId, ...] = ("D1", "D2", "D3", "D4")


def actualizar_confianza(
    confianza_actual: float,
    acierto: bool | None,
    tau_c_viajes: float = TAU_C_VIAJES,
) -> float:
    """Actualiza C_{n+1} según la ecuación (12).

    Si `acierto` es None (no hubo alerta ni recomendación en el viaje), C_{n+1} = C_n.
    """
    c_n = max(0.0, min(1.0, float(confianza_actual)))
    if acierto is None:
        return c_n
    lam = lambda_confianza(tau_c_viajes)
    a_n = 1.0 if acierto else 0.0
    c_next = c_n + lam * (a_n - c_n)
    return max(0.0, min(1.0, c_next))


def simular_campana_confianza(
    producto: ProductoId = "fresa",
    n_viajes: int = N_VIAJES_CAMPANA,
    tau_c_viajes: float = TAU_C_VIAJES,
    confianza_inicial: float = C_0_INICIAL,
    semilla: int = SEMILLA_BASE_DEFAULT,
    escenarios_muestreo: Sequence[EscenarioId] = ESCENARIOS_DISRUPCION,
    dt_h: float = DT_H,
    tf_h: float = TF_H,
    rango_q0: tuple[float, float] | None = None,
    rechazo: ModoRechazoOperador = MODO_RECHAZO_OPERADOR_DEFAULT,
    extensiones: Extensiones = SIN_EXTENSIONES,
) -> CampanaConfianza:
    """Simula una campaña secuencial de `n_viajes` (por defecto 40) para evaluar la evolución de C_n (H3).

    `rango_q0` y `rechazo` permiten los escenarios de sensibilidad de T-46 (CLAUDE.md §5 y §6), y
    `extensiones`, las de §5.1 (T-57).
    """
    if n_viajes <= 0:
        raise ValueError("n_viajes debe ser >= 1")
    if not (0.0 <= confianza_inicial <= 1.0):
        raise ValueError("confianza_inicial debe estar en [0, 1]")
    if not escenarios_muestreo:
        raise ValueError("escenarios_muestreo no puede estar vacío")

    rng = random.Random(int(semilla))
    c_n = float(confianza_inicial)
    viajes: list[ViajeConfianza] = []

    total_con_recomendacion = 0
    total_aciertos = 0

    for n in range(1, n_viajes + 1):
        escenario: EscenarioId = escenarios_muestreo[rng.randrange(len(escenarios_muestreo))]
        semilla_viaje = int(semilla) + n * 97

        cfg = ConfigCorrida(
            producto=producto,
            escenario=escenario,
            estrategia="E3",
            semilla=semilla_viaje,
            replica=n,
            dt_h=dt_h,
            tf_h=tf_h,
            usar_llm=False,
            confianza_inicial=c_n,
        )
        resultado = simular(cfg, rango_q0=rango_q0, rechazo=rechazo, extensiones=extensiones)

        accion_rec: Accion | None = (
            resultado.recomendaciones[-1].accion if resultado.recomendaciones else None
        )
        if resultado.decisiones and accion_rec is not None:
            # T-48: con "statu_quo", rechazar "continuar" también ejecuta "continuar"; la aceptación sale
            # del registro de la decisión, no de comparar acciones.
            ultima = resultado.decisiones[-1]
            aceptada: bool | None = (
                ultima.aceptada if ultima.aceptada is not None else bool(ultima.accion_tomada == accion_rec)
            )
        else:
            aceptada = None

        acierto = resultado.indicadores.acierto_recomendacion
        if acierto is not None:
            total_con_recomendacion += 1
            if acierto:
                total_aciertos += 1

        viajes.append(
            ViajeConfianza(
                n=n,
                escenario=escenario,
                confianza=round(c_n, 4),
                accion_recomendada=accion_rec,
                aceptada=aceptada,
                acierto=acierto,
                acierto_ex_post=resultado.indicadores.acierto_recomendacion_ex_post,
            )
        )

        c_n = actualizar_confianza(c_n, acierto, tau_c_viajes=tau_c_viajes)

    tasa_acierto = (total_aciertos / total_con_recomendacion) if total_con_recomendacion > 0 else 0.0

    return CampanaConfianza(
        producto=producto,
        tau_c_viajes=float(tau_c_viajes),
        confianza_inicial=round(float(confianza_inicial), 4),
        viajes=viajes,
        confianza_final=round(c_n, 4),
        tasa_acierto_agente=round(tasa_acierto, 4),
        version=CONTRACT_VERSION,
    )
