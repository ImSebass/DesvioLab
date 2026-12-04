"""Diseño experimental Monte Carlo 4x5x30 (E2R desde T-56), números aleatorios comunes, calibración y sensibilidad (CLAUDE.md §7).

Implementa:
- A10: Factorial 3 estrategias × 5 escenarios × 30 réplicas por producto con números
  aleatorios comunes (`semilla = semilla_base + replica`) y ejecución paralela opcional.
- A16 / Solicitud 4: Calibración del agente LLM frente al agente sustituto aceptando una lista
  explícita de `EstadoAgente` (o generando por defecto 15 casos estratificados: 5 continuar,
  5 desviar y 5 casos límite con |VE_continuar - VE_desviar| < 0,05), calculando acuerdo (%),
  kappa de Cohen, MAE de valores esperados y tasa de fallback.
- A17 / Solicitud 6: Análisis de sensibilidad OAT sobre Q_d (en D3 y con q0 reducido),
  q0, alpha, tau_H, tau_C, C_0, tau_W, error_reporte (eps) y dt.
"""

from __future__ import annotations

from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from typing import Any

from sim_core.agent_llm import ClienteLLM, recomendar_llm
from sim_core.agent_surrogate import recomendar_sustituto
from sim_core.contracts import (
    CONTRACT_VERSION,
    ESCENARIOS,
    ESTRATEGIAS,
    CeldaExperimento,
    ConfigCorrida,
    EscenarioId,
    EstadoAgente,
    EstrategiaId,
    ProductoId,
    PruebaEscenario,
    ReporteVia,
    ResultadoCorrida,
    ResultadoExperimento,
    desde_json,
)
from sim_core.extensiones import (
    ESCENARIOS_EXTENSION,
    EXTENSIONES_SENSIBILIDAD,
    SIN_EXTENSIONES,
    Extensiones,
)
from sim_core.model import calcular_k, q_est, q_est_reporte, q_estimada_en_pamplona
from sim_core.params import (
    ALPHA,
    C_0_INICIAL,
    DT_H,
    L_KM,
    L_P_KM,
    MODO_RECHAZO_OPERADOR_DEFAULT,
    N_REPLICAS_EXPERIMENTO,
    Q_D,
    Q_MIN_D,
    Q_MIN_E,
    SEMILLA_BASE_DEFAULT,
    TAU_C_VIAJES,
    TAU_W_H,
    TF_H,
    V0_KMH,
    ModoRechazoOperador,
    obtener_producto,
)
from sim_core.simulate import simular
from sim_core.stats import calcular_estadistico, evaluar_escenario
from sim_core.trust import simular_campana_confianza


def _construir_celda(
    producto: ProductoId,
    escenario: EscenarioId,
    estrategia: EstrategiaId,
    corridas: Sequence[ResultadoCorrida],
) -> CeldaExperimento:
    n = len(corridas)
    vals_rec = [c.indicadores.valor_recuperado_pct for c in corridas]
    vals_desp = [c.indicadores.desperdicio_pct for c in corridas]
    vals_perd = [c.indicadores.perdida_calidad_pp for c in corridas]
    vals_ir = [c.indicadores.indice_resiliencia for c in corridas]

    n_entregado = sum(1 for c in corridas if c.estado == "entregado")
    n_rescatado = sum(1 for c in corridas if c.estado == "rescatado")
    n_perdido = sum(1 for c in corridas if c.estado == "perdido")

    desvios = [c for c in corridas if c.indicadores.hubo_desvio]
    pct_desvios = (100.0 * len(desvios) / n) if n > 0 else 0.0
    n_desv_innecesarios = sum(1 for c in desvios if c.indicadores.desvio_innecesario is True)
    pct_desv_innec = (100.0 * n_desv_innecesarios / len(desvios)) if len(desvios) > 0 else 0.0

    return CeldaExperimento(
        producto=producto,
        escenario=escenario,
        estrategia=estrategia,
        n=n,
        valor_recuperado_pct=calcular_estadistico(vals_rec),
        desperdicio_pct=calcular_estadistico(vals_desp),
        perdida_calidad_pp=calcular_estadistico(vals_perd),
        indice_resiliencia=calcular_estadistico(vals_ir),
        frac_entregado=round(n_entregado / n, 4) if n > 0 else 0.0,
        frac_rescatado=round(n_rescatado / n, 4) if n > 0 else 0.0,
        frac_perdido=round(n_perdido / n, 4) if n > 0 else 0.0,
        pct_desvios=round(pct_desvios, 2),
        pct_desvios_innecesarios=round(pct_desv_innec, 2),
    )


def ejecutar_experimento_producto(
    producto: ProductoId = "fresa",
    replicas: int = N_REPLICAS_EXPERIMENTO,
    semilla_base: int = SEMILLA_BASE_DEFAULT,
    *,
    paralelo: bool = False,
    max_workers: int | None = None,
    dt_h: float = DT_H,
    tf_h: float = TF_H,
    escenarios: Sequence[EscenarioId] | None = None,
    estrategias: Sequence[EstrategiaId] | None = None,
    rango_q0: tuple[float, float] | None = None,
    rechazo: ModoRechazoOperador = MODO_RECHAZO_OPERADOR_DEFAULT,
    extensiones: Extensiones = SIN_EXTENSIONES,
) -> tuple[ResultadoExperimento, list[ResultadoCorrida]]:
    """Ejecuta el factorial 3x5xN para un producto con números aleatorios comunes entre estrategias.

    La réplica `r` usa la misma semilla `semilla = semilla_base + r` para E1, E2 y E3.
    `rango_q0` y `rechazo` permiten los escenarios de sensibilidad de T-46 (CLAUDE.md §5 y §6), y
    `extensiones`, las de §5.1 (T-57).
    Devuelve `(ResultadoExperimento, lista_de_todas_las_corridas)`.
    """
    if replicas <= 0:
        raise ValueError("replicas debe ser >= 1")

    lista_escenarios: tuple[EscenarioId, ...] = (
        tuple(escenarios) if escenarios is not None else ESCENARIOS  # type: ignore[assignment]
    )
    lista_estrategias: tuple[EstrategiaId, ...] = (
        tuple(estrategias) if estrategias is not None else ESTRATEGIAS  # type: ignore[assignment]
    )

    configs: list[ConfigCorrida] = []
    for esc in lista_escenarios:
        for est in lista_estrategias:
            for r in range(replicas):
                configs.append(
                    ConfigCorrida(
                        producto=producto,
                        escenario=esc,
                        estrategia=est,
                        semilla=int(semilla_base) + r,
                        replica=r,
                        dt_h=dt_h,
                        tf_h=tf_h,
                        usar_llm=False,
                    )
                )

    correr = partial(simular, rango_q0=rango_q0, rechazo=rechazo, extensiones=extensiones)
    if paralelo and len(configs) > 1:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            todas_corridas = list(pool.map(correr, configs))
    else:
        todas_corridas = [correr(cfg) for cfg in configs]

    por_celda: dict[tuple[EscenarioId, EstrategiaId], list[ResultadoCorrida]] = {
        (esc, est): [] for esc in lista_escenarios for est in lista_estrategias
    }
    for corrida in todas_corridas:
        por_celda[(corrida.config.escenario, corrida.config.estrategia)].append(corrida)

    celdas: list[CeldaExperimento] = []
    pruebas: list[PruebaEscenario] = []

    for esc in lista_escenarios:
        series_valor: dict[EstrategiaId, list[float]] = {}
        for est in lista_estrategias:
            corridas_celda = sorted(por_celda[(esc, est)], key=lambda c: c.config.replica)
            celdas.append(_construir_celda(producto, esc, est, corridas_celda))
            series_valor[est] = [c.indicadores.valor_recuperado_pct for c in corridas_celda]

        if {"E1", "E2", "E3"} <= set(lista_estrategias):
            pruebas.append(
                evaluar_escenario(
                    producto=producto,
                    escenario=esc,
                    series_por_estrategia=series_valor,
                    indicador="valor_recuperado_pct",
                )
            )

    resultado_exp = ResultadoExperimento(
        producto=producto,
        replicas=replicas,
        semilla_base=semilla_base,
        celdas=celdas,
        pruebas=pruebas,
        version=CONTRACT_VERSION,
    )
    return resultado_exp, todas_corridas


def ejecutar_experimento(
    producto: ProductoId = "fresa",
    replicas: int = N_REPLICAS_EXPERIMENTO,
    semilla_base: int = SEMILLA_BASE_DEFAULT,
    *,
    paralelo: bool = False,
    dt_h: float = DT_H,
    tf_h: float = TF_H,
) -> ResultadoExperimento:
    """Envoltorio que devuelve únicamente el contrato `ResultadoExperimento`."""
    exp, _ = ejecutar_experimento_producto(
        producto=producto,
        replicas=replicas,
        semilla_base=semilla_base,
        paralelo=paralelo,
        dt_h=dt_h,
        tf_h=tf_h,
    )
    return exp


# --------------------------------------------------------------------------------------
# A16 y Solicitud 4: Calibración LLM vs. Sustituto (casos estratificados + lista explícita)
# --------------------------------------------------------------------------------------


def _cliente_llm_determinista_prompt(
    _prompt_sistema: str,
    prompt_usuario: str,
    _modelo: str,
    _semilla: int,
) -> str:
    """Cliente local determinista para verificación de canal cuando no se inyecta cliente LLM externo."""
    estado = desde_json(EstadoAgente, prompt_usuario.splitlines()[0])
    rec_base = recomendar_sustituto(estado)
    return (
        '{"accion": "' + rec_base.accion + '", '
        f'"valor_esperado_continuar": {rec_base.valor_esperado_continuar}, '
        f'"valor_esperado_desviar": {rec_base.valor_esperado_desviar}, '
        f'"justificacion": "{rec_base.justificacion}", '
        f'"confianza_agente": {rec_base.confianza_agente}'
        "}"
    )


def _crear_estado_calibracion(
    *,
    lote_id: str,
    producto: ProductoId,
    t_h: float,
    x_km: float,
    q: float,
    duracion_estimada_h: float,
    capacidad_reportada: float = 0.0,
    temp_c: float = 4.0,
    alpha: float = ALPHA,
) -> EstadoAgente:
    param_prod = obtener_producto(producto)
    k_h = calcular_k(temp_c, param_prod)
    reporte = ReporteVia(
        cierre_reportado=(capacidad_reportada <= 1e-9),
        t_inicio_h=round(max(0.0, t_h - 0.1), 4),
        duracion_estimada_h=round(duracion_estimada_h, 4),
        capacidad_reportada=capacidad_reportada,
    )
    est_miope = q_est(q=q, x_km=x_km, k_h=k_h, c_actual=capacidad_reportada, a_e=0)
    est_rep = q_est_reporte(
        q=q,
        t_h=t_h,
        x_km=x_km,
        k_h=k_h,
        c_actual=capacidad_reportada,
        reporte_via=reporte,
        a_e=0,
    )
    q_pam = q_estimada_en_pamplona(q=q, x_km=x_km, k_h=k_h)
    return EstadoAgente(
        lote_id=lote_id,
        t_h=round(t_h, 4),
        producto=producto,
        q=round(q, 6),
        q_est=round(est_miope, 6),
        q_est_reporte=round(est_rep, 6) if est_rep is not None else None,
        q_en_pamplona=round(q_pam, 6),
        x_km=round(x_km, 4),
        distancia_a_pamplona_km=round(abs(L_P_KM - x_km), 4),
        distancia_a_bucaramanga_km=round(max(0.0, L_KM - x_km), 4),
        c_actual=round(capacidad_reportada, 4),
        temp_c=round(temp_c, 4),
        k_h=round(k_h, 6),
        reporte_via=reporte,
        q_d=Q_D,
        q_min_e=Q_MIN_E,
        q_min_d=Q_MIN_D,
        alpha=alpha,
        v0_kmh=V0_KMH,
    )


def construir_estados_calibracion_estratificados(
    producto: ProductoId = "fresa",
    semilla_base: int = SEMILLA_BASE_DEFAULT,
) -> list[EstadoAgente]:
    """Construye 15 estados de alerta estratificados según `docs/03_arquitectura_hitl/calibracion_agente.md` §4:

    - 5 casos donde 'continuar' es claramente mejor (D3 base, Q alta, bloqueo moderado).
    - 5 casos donde 'desviar' es claramente mejor (Q0 reducida o bloqueo prolongado -> Q_est_rep < Q_min,E).
    - 5 casos límite donde |VE_continuar - VE_desviar| < 0,05 (frontera de decisión).
    """
    _ = semilla_base
    estados: list[EstadoAgente] = []

    # Bloque 1: 5 casos 'continuar' claro (VE_continuar ~ 0.80..0.88 > VE_desviar ~ 0.67..0.69)
    specs_continuar = [
        (2.0, 60.0, 0.990, 28.0),
        (2.2, 66.0, 0.985, 32.0),
        (2.5, 75.0, 0.980, 35.0),
        (2.8, 80.0, 0.975, 36.0),
        (3.0, 80.0, 0.965, 30.0),
    ]
    for i, (t_h, x_km, q_val, dur_h) in enumerate(specs_continuar, start=1):
        estados.append(
            _crear_estado_calibracion(
                lote_id=f"{producto}-D3-E3-cal-cont-{i:02d}",
                producto=producto,
                t_h=t_h,
                x_km=x_km,
                q=q_val,
                duracion_estimada_h=dur_h,
            )
        )

    # Bloque 2: 5 casos 'desviar' claro (Q_est_rep < Q_min,E = 0.70 => VE_continuar = 0.0 < VE_desviar ~ 0.52..0.65)
    specs_desviar = [
        (2.0, 60.0, 0.750, 36.0),
        (2.5, 75.0, 0.780, 48.0),
        (2.5, 75.0, 0.850, 72.0),
        (3.0, 80.0, 0.920, 96.0),
        (3.2, 80.0, 0.950, 120.0),
    ]
    for i, (t_h, x_km, q_val, dur_h) in enumerate(specs_desviar, start=1):
        estados.append(
            _crear_estado_calibracion(
                lote_id=f"{producto}-D3-E3-cal-desv-{i:02d}",
                producto=producto,
                t_h=t_h,
                x_km=x_km,
                q=q_val,
                duracion_estimada_h=dur_h,
            )
        )

    # Bloque 3: 5 casos límite con |VE_continuar - VE_desviar| < 0,05
    # Para que |VE_continuar - VE_desviar| < 0,05 con VE_continuar >= 0,70, calibramos la duración
    # en función de k_h de modo que Q_est_rep quede en ~0.702..0.725 y alpha * Q_pam quede en ~0.685..0.730.
    param_prod = obtener_producto(producto)
    k_h = calcular_k(4.0, param_prod)
    specs_limite = [
        # (t_h, x_km, q_val, q_rep_objetivo, alpha_val)
        (2.5, 75.0, 0.985, 0.705, 0.70),  # VE_cont=0.705 vs VE_desv=0.689 (|diff|=0.016, continuar)
        (2.5, 75.0, 0.980, 0.715, 0.70),  # VE_cont=0.715 vs VE_desv=0.686 (|diff|=0.029, continuar)
        (2.5, 75.0, 0.970, 0.702, 0.74),  # VE_cont=0.702 vs VE_desv=0.717 (|diff|=0.015, desviar)
        (2.5, 75.0, 0.960, 0.708, 0.76),  # VE_cont=0.708 vs VE_desv=0.729 (|diff|=0.021, desviar)
        (2.5, 75.0, 0.990, 0.720, 0.70),  # VE_cont=0.720 vs VE_desv=0.693 (|diff|=0.027, continuar)
    ]
    import math

    for i, (t_h, x_km, q_val, q_obj, alpha_val) in enumerate(specs_limite, start=1):
        tau_total_req = -math.log(q_obj / q_val) / k_h
        t_transito = (L_KM - x_km) / V0_KMH
        dur_h = max(1.0, tau_total_req - t_transito + 0.1)
        estados.append(
            _crear_estado_calibracion(
                lote_id=f"{producto}-D3-E3-cal-lim-{i:02d}",
                producto=producto,
                t_h=t_h,
                x_km=x_km,
                q=q_val,
                duracion_estimada_h=dur_h,
                alpha=alpha_val,
            )
        )

    return estados


def _calcular_kappa_cohen(pares_acciones: Sequence[tuple[str, str]]) -> float:
    """Calcula el coeficiente kappa de Cohen entre las acciones del sustituto y del LLM."""
    n = len(pares_acciones)
    if n == 0:
        return 0.0
    acuerdos = sum(1 for a, b in pares_acciones if a == b)
    p_o = acuerdos / n
    if p_o >= 1.0 - 1e-12:
        return 1.0

    p_a_cont = sum(1 for a, _ in pares_acciones if a == "continuar") / n
    p_b_cont = sum(1 for _, b in pares_acciones if b == "continuar") / n
    p_a_desv = 1.0 - p_a_cont
    p_b_desv = 1.0 - p_b_cont
    p_e = (p_a_cont * p_b_cont) + (p_a_desv * p_b_desv)
    if abs(1.0 - p_e) <= 1e-12:
        return 1.0 if p_o >= 1.0 - 1e-12 else 0.0
    return (p_o - p_e) / (1.0 - p_e)


def calibrar_llm_vs_sustituto(
    n_corridas: int = 15,
    producto: ProductoId = "fresa",
    semilla_base: int = SEMILLA_BASE_DEFAULT,
    cliente_llm: ClienteLLM | None = None,
    estados: Sequence[EstadoAgente] | None = None,
) -> dict[str, Any]:
    """Compara las decisiones del agente LLM y el agente sustituto (A16 y Solicitud 4).

    Acepta una lista explícita `estados` de `EstadoAgente`. Si `estados` es None,
    utiliza el conjunto estratificado de 15 casos (5 continuar, 5 desviar, 5 límite)
    descrito en `docs/03_arquitectura_hitl/calibracion_agente.md` §4.
    """
    if estados is not None:
        lista_estados = list(estados)
    else:
        base_estratificada = construir_estados_calibracion_estratificados(
            producto=producto,
            semilla_base=semilla_base,
        )
        if n_corridas <= len(base_estratificada):
            lista_estados = base_estratificada[:n_corridas]
        else:
            lista_estados = [base_estratificada[i % len(base_estratificada)] for i in range(n_corridas)]

    total = len(lista_estados)
    llamador = cliente_llm or _cliente_llm_determinista_prompt

    comparaciones: list[dict[str, Any]] = []
    pares_acciones: list[tuple[str, str]] = []
    acuerdos = 0
    fallbacks = 0
    errores_ve_cont: list[float] = []
    errores_ve_desv: list[float] = []

    for idx, estado_ag in enumerate(lista_estados):
        semilla = semilla_base + idx
        rec_sust = recomendar_sustituto(estado_ag)
        rec_llm = recomendar_llm(
            estado_ag,
            semilla=semilla,
            usar_cache=False,
            cliente_llm=llamador,
            nombre_cliente=None if cliente_llm is not None else "determinista_local",
        )
        coincide = rec_sust.accion == rec_llm.accion
        if coincide:
            acuerdos += 1
        if rec_llm.fuente != "llm":
            fallbacks += 1

        pares_acciones.append((rec_sust.accion, rec_llm.accion))
        errores_ve_cont.append(abs(rec_sust.valor_esperado_continuar - rec_llm.valor_esperado_continuar))
        errores_ve_desv.append(abs(rec_sust.valor_esperado_desviar - rec_llm.valor_esperado_desviar))

        diff_ve = abs(rec_sust.valor_esperado_continuar - rec_sust.valor_esperado_desviar)
        estrato = (
            "limite"
            if diff_ve < 0.05
            else ("continuar_claro" if rec_sust.accion == "continuar" else "desviar_claro")
        )

        comparaciones.append(
            {
                "corrida": idx + 1,
                "lote_id": estado_ag.lote_id,
                "estrato": estrato,
                "t_h": round(estado_ag.t_h, 2),
                "x_km": round(estado_ag.x_km, 1),
                "q": round(estado_ag.q, 4),
                "q_est_reporte": estado_ag.q_est_reporte,
                "ve_continuar": rec_sust.valor_esperado_continuar,
                "ve_desviar": rec_sust.valor_esperado_desviar,
                "accion_sustituto": rec_sust.accion,
                "accion_llm": rec_llm.accion,
                "fuente_llm": rec_llm.fuente,
                "acuerdo": coincide,
            }
        )

    tasa_acuerdo_pct = (100.0 * acuerdos / total) if total > 0 else 0.0
    kappa = _calcular_kappa_cohen(pares_acciones)
    mae_cont = (sum(errores_ve_cont) / total) if total > 0 else 0.0
    mae_desv = (sum(errores_ve_desv) / total) if total > 0 else 0.0
    tasa_fb = (fallbacks / total) if total > 0 else 0.0

    return {
        "producto": producto,
        "n_corridas": total,
        "acuerdos": acuerdos,
        "acuerdo_pct": round(tasa_acuerdo_pct, 2),
        "cumple_umbral_80_pct": tasa_acuerdo_pct >= 80.0,
        "kappa_cohen": round(kappa, 4),
        "mae_ve_continuar": round(mae_cont, 4),
        "mae_ve_desviar": round(mae_desv, 4),
        "tasa_fallback_sustituto": round(tasa_fb, 4),
        "comparaciones": comparaciones,
    }


# --------------------------------------------------------------------------------------
# A17 y Solicitud 6: Análisis de sensibilidad OAT (Q_d en D3 + q0 reducido, alpha, tau_H, tau_C, C_0, tau_W, eps, dt)
# --------------------------------------------------------------------------------------


def analisis_sensibilidad(
    producto: ProductoId = "fresa",
    semilla_base: int = SEMILLA_BASE_DEFAULT,
    replicas: int = 5,
) -> dict[str, list[dict[str, Any]]]:
    """Ejecuta un barrido de sensibilidad univariado (OAT) sobre los parámetros clave (A17 y Solicitud 6)."""
    resultados: dict[str, list[dict[str, Any]]] = {}

    # 1. Q_d (umbral de decisión) en escenario D3 (bloqueo vial) tanto con Q0 base como con q0 reducido (0.78)
    filas_qd: list[dict[str, Any]] = []
    filas_qd_q0_red: list[dict[str, Any]] = []
    for q_d_val in (0.70, 0.75, 0.80, 0.85):
        vals_e2_d3 = [
            simular(
                ConfigCorrida(
                    producto=producto, escenario="D3", estrategia="E2", semilla=semilla_base + r, replica=r
                ),
                q_d=q_d_val,
            ).indicadores.valor_recuperado_pct
            for r in range(replicas)
        ]
        vals_e3_d3 = [
            simular(
                ConfigCorrida(
                    producto=producto, escenario="D3", estrategia="E3", semilla=semilla_base + r, replica=r
                ),
                q_d=q_d_val,
            ).indicadores.valor_recuperado_pct
            for r in range(replicas)
        ]
        vals_e2_red = [
            simular(
                ConfigCorrida(
                    producto=producto,
                    escenario="D3",
                    estrategia="E2",
                    semilla=semilla_base + r,
                    replica=r,
                    q0=0.78,
                ),
                q_d=q_d_val,
            ).indicadores.valor_recuperado_pct
            for r in range(replicas)
        ]
        vals_e3_red = [
            simular(
                ConfigCorrida(
                    producto=producto,
                    escenario="D3",
                    estrategia="E3",
                    semilla=semilla_base + r,
                    replica=r,
                    q0=0.78,
                ),
                q_d=q_d_val,
            ).indicadores.valor_recuperado_pct
            for r in range(replicas)
        ]
        filas_qd.append(
            {
                "parametro": "Q_d",
                "escenario": "D3",
                "valor": q_d_val,
                "media_valor_e2_pct": round(sum(vals_e2_d3) / len(vals_e2_d3), 3),
                "media_valor_e3_pct": round(sum(vals_e3_d3) / len(vals_e3_d3), 3),
                "media_valor_e2_q0_reducido_pct": round(sum(vals_e2_red) / len(vals_e2_red), 3),
                "media_valor_e3_q0_reducido_pct": round(sum(vals_e3_red) / len(vals_e3_red), 3),
            }
        )
        filas_qd_q0_red.append(
            {
                "parametro": "Q_d_q0_reducido",
                "escenario": "D3",
                "q0": 0.78,
                "valor": q_d_val,
                "media_valor_e2_pct": round(sum(vals_e2_red) / len(vals_e2_red), 3),
                "media_valor_e3_pct": round(sum(vals_e3_red) / len(vals_e3_red), 3),
            }
        )
    resultados["Q_d"] = filas_qd
    resultados["Q_d_q0_reducido"] = filas_qd_q0_red

    # 1b. Barrido explícito con q0 reducido en D3
    filas_q0: list[dict[str, Any]] = []
    for q0_val in (0.75, 0.80, 0.90, 1.00):
        vals_e1_q0 = [
            simular(
                ConfigCorrida(
                    producto=producto,
                    escenario="D3",
                    estrategia="E1",
                    semilla=semilla_base + r,
                    replica=r,
                    q0=q0_val,
                )
            ).indicadores.valor_recuperado_pct
            for r in range(replicas)
        ]
        vals_e2_q0 = [
            simular(
                ConfigCorrida(
                    producto=producto,
                    escenario="D3",
                    estrategia="E2",
                    semilla=semilla_base + r,
                    replica=r,
                    q0=q0_val,
                )
            ).indicadores.valor_recuperado_pct
            for r in range(replicas)
        ]
        vals_e3_q0 = [
            simular(
                ConfigCorrida(
                    producto=producto,
                    escenario="D3",
                    estrategia="E3",
                    semilla=semilla_base + r,
                    replica=r,
                    q0=q0_val,
                )
            ).indicadores.valor_recuperado_pct
            for r in range(replicas)
        ]
        filas_q0.append(
            {
                "parametro": "q0",
                "escenario": "D3",
                "valor": q0_val,
                "media_valor_e1_pct": round(sum(vals_e1_q0) / len(vals_e1_q0), 3),
                "media_valor_e2_pct": round(sum(vals_e2_q0) / len(vals_e2_q0), 3),
                "media_valor_e3_pct": round(sum(vals_e3_q0) / len(vals_e3_q0), 3),
            }
        )
    resultados["q0"] = filas_q0

    # 2. alpha (precio relativo en Pamplona) en D3
    filas_alpha: list[dict[str, Any]] = []
    for alpha_val in (0.60, ALPHA, 0.80):
        vals_e2 = [
            simular(
                ConfigCorrida(
                    producto=producto, escenario="D3", estrategia="E2", semilla=semilla_base + r, replica=r
                ),
                alpha=alpha_val,
            ).indicadores.valor_recuperado_pct
            for r in range(replicas)
        ]
        vals_e3 = [
            simular(
                ConfigCorrida(
                    producto=producto, escenario="D3", estrategia="E3", semilla=semilla_base + r, replica=r
                ),
                alpha=alpha_val,
            ).indicadores.valor_recuperado_pct
            for r in range(replicas)
        ]
        filas_alpha.append(
            {
                "parametro": "alpha",
                "valor": alpha_val,
                "media_valor_e2_pct": round(sum(vals_e2) / len(vals_e2), 3),
                "media_valor_e3_pct": round(sum(vals_e3) / len(vals_e3), 3),
            }
        )
    resultados["alpha"] = filas_alpha

    # 3. tau_H (retardo del operador) en D3 con E3
    filas_tau_h: list[dict[str, Any]] = []
    for tau_h_val in (0.5, 1.5, 2.5):
        corridas_th = [
            simular(
                ConfigCorrida(
                    producto=producto,
                    escenario="D3",
                    estrategia="E3",
                    semilla=semilla_base + r,
                    replica=r,
                    tau_h_h=tau_h_val,
                )
            )
            for r in range(replicas)
        ]
        filas_tau_h.append(
            {
                "parametro": "tau_H",
                "valor": tau_h_val,
                "media_valor_e3_pct": round(
                    sum(c.indicadores.valor_recuperado_pct for c in corridas_th) / len(corridas_th), 3
                ),
                "pct_escalados": round(
                    100.0
                    * sum(1 for c in corridas_th if c.decisiones and c.decisiones[-1].escalado)
                    / len(corridas_th),
                    1,
                ),
            }
        )
    resultados["tau_H"] = filas_tau_h

    # 4. tau_C y 5. C_0 (dinámica de confianza en campaña)
    filas_tau_c: list[dict[str, Any]] = []
    for tau_c_val in (3.0, TAU_C_VIAJES, 10.0):
        camp = simular_campana_confianza(
            producto=producto, n_viajes=20, tau_c_viajes=tau_c_val, semilla=semilla_base
        )
        filas_tau_c.append(
            {
                "parametro": "tau_C",
                "valor": tau_c_val,
                "confianza_final": camp.confianza_final,
                "tasa_acierto_agente": camp.tasa_acierto_agente,
            }
        )
    resultados["tau_C"] = filas_tau_c

    filas_c0: list[dict[str, Any]] = []
    for c0_val in (0.2, C_0_INICIAL, 0.8):
        camp = simular_campana_confianza(
            producto=producto, n_viajes=20, confianza_inicial=c0_val, semilla=semilla_base
        )
        filas_c0.append(
            {
                "parametro": "C_0",
                "valor": c0_val,
                "confianza_final": camp.confianza_final,
                "tasa_acierto_agente": camp.tasa_acierto_agente,
            }
        )
    resultados["C_0"] = filas_c0

    # 6. tau_W (constante de descarte)
    filas_tau_w: list[dict[str, Any]] = []
    for tau_w_val in (0.5, TAU_W_H, 2.0):
        c_w = simular(
            ConfigCorrida(
                producto="pollo",
                escenario="D3",
                estrategia="E1",
                semilla=semilla_base,
                q0=0.60,
                inicio_disrupcion_h=1.0,
                duracion_disrupcion_h=45.0,
            ),
            tau_w_h=tau_w_val,
        )
        filas_tau_w.append(
            {
                "parametro": "tau_W",
                "valor": tau_w_val,
                "desperdicio_pct": c_w.indicadores.desperdicio_pct,
                "indice_resiliencia": c_w.indicadores.indice_resiliencia,
            }
        )
    resultados["tau_W"] = filas_tau_w

    # 7. error_reporte (eps) en D3 con E3
    filas_eps: list[dict[str, Any]] = []
    for eps_val in (-0.4, 0.0, 0.4):
        vals_eps = [
            simular(
                ConfigCorrida(
                    producto=producto,
                    escenario="D3",
                    estrategia="E3",
                    semilla=semilla_base + r,
                    replica=r,
                    error_reporte=eps_val,
                )
            ).indicadores.valor_recuperado_pct
            for r in range(replicas)
        ]
        filas_eps.append(
            {
                "parametro": "error_reporte",
                "valor": eps_val,
                "media_valor_e3_pct": round(sum(vals_eps) / len(vals_eps), 3),
            }
        )
    resultados["error_reporte"] = filas_eps

    # 8. dt (paso de integración RK4)
    filas_dt: list[dict[str, Any]] = []
    for dt_val in (0.125, DT_H, 0.5):
        c_dt = simular(
            ConfigCorrida(
                producto=producto,
                escenario="D3",
                estrategia="E3",
                semilla=semilla_base,
                dt_h=dt_val,
            )
        )
        filas_dt.append(
            {
                "parametro": "dt_h",
                "valor": dt_val,
                "valor_recuperado_pct": c_dt.indicadores.valor_recuperado_pct,
                "indice_resiliencia": c_dt.indicadores.indice_resiliencia,
            }
        )
    resultados["dt"] = filas_dt

    # 9. Cinética conocida por las estrategias (CLAUDE.md §7, t34b): E2 y E3 en D3 y D4 deciden con
    # la cinética nominal (por defecto) o con la muestreada del lote (conocimiento perfecto).
    filas_cin: list[dict[str, Any]] = []
    for esc_cin in ("D3", "D4"):
        for est_cin in ("E2", "E3"):
            for conocer in (False, True):
                vals_cin = [
                    simular(
                        ConfigCorrida(
                            producto=producto,
                            escenario=esc_cin,  # type: ignore[arg-type]
                            estrategia=est_cin,  # type: ignore[arg-type]
                            semilla=semilla_base + r,
                            replica=r,
                        ),
                        conocer_cinetica=conocer,
                    ).indicadores.valor_recuperado_pct
                    for r in range(replicas)
                ]
                filas_cin.append(
                    {
                        "parametro": "conocer_cinetica",
                        "valor": conocer,
                        "escenario": esc_cin,
                        "estrategia": est_cin,
                        "media_valor_pct": round(sum(vals_cin) / len(vals_cin), 3),
                    }
                )
    resultados["conocer_cinetica"] = filas_cin

    return resultados


def valor_esperado_ponderado(
    celdas: Sequence[CeldaExperimento],
    pesos: dict[EscenarioId, float],
) -> list[dict[str, Any]]:
    """Media ponderada por escenario de cada indicador, por producto y estrategia (CLAUDE.md §5.1).

    `Σ_s w_s · media_s`, con los pesos normalizados a suma 1 sobre los escenarios presentes.
    """
    grupos: dict[tuple[str, str], dict[str, CeldaExperimento]] = {}
    for celda in celdas:
        grupos.setdefault((celda.producto, celda.estrategia), {})[celda.escenario] = celda
    filas: list[dict[str, Any]] = []
    for (producto, estrategia), por_esc in grupos.items():
        presentes = [esc for esc in pesos if esc in por_esc]
        total = sum(pesos[esc] for esc in presentes)
        if total <= 0.0:
            continue
        fila: dict[str, Any] = {"producto": producto, "estrategia": estrategia}
        for indicador in ("valor_recuperado_pct", "desperdicio_pct", "indice_resiliencia"):
            media = sum(pesos[esc] * getattr(por_esc[esc], indicador).media for esc in presentes) / total
            fila[indicador] = round(media, 6 if indicador == "indice_resiliencia" else 4)
        filas.append(fila)
    return filas


def sensibilidad_extensiones(
    producto: ProductoId = "fresa",
    replicas: int = N_REPLICAS_EXPERIMENTO,
    semilla_base: int = SEMILLA_BASE_DEFAULT,
    *,
    estrategias: Sequence[EstrategiaId] = ("E1", "E2", "E2R", "E3"),
    extensiones: dict[str, Extensiones] | None = None,
) -> list[dict[str, Any]]:
    """Cada extensión de §5.1 sola frente al caso base, en los escenarios donde actúa (T-57).

    Una fila por (extensión, escenario, estrategia) con la media del caso base y con la extensión, sobre
    las mismas réplicas (números aleatorios comunes).
    """
    extensiones = extensiones if extensiones is not None else EXTENSIONES_SENSIBILIDAD
    filas: list[dict[str, Any]] = []
    base_cache: dict[tuple[str, str], list[ResultadoCorrida]] = {}

    def correr(esc: str, est: str, ext: Extensiones) -> list[ResultadoCorrida]:
        return [
            simular(
                ConfigCorrida(
                    producto=producto,
                    escenario=esc,  # type: ignore[arg-type]
                    estrategia=est,
                    semilla=int(semilla_base) + r,
                    replica=r,
                ),
                extensiones=ext,
            )
            for r in range(replicas)
        ]

    def media(corridas: Sequence[ResultadoCorrida], indicador: str) -> float:
        return sum(float(getattr(c.indicadores, indicador)) for c in corridas) / len(corridas)

    for nombre, ext in extensiones.items():
        for esc in ESCENARIOS_EXTENSION.get(nombre, ("D2", "D3", "D4")):
            for est in estrategias:
                if (esc, est) not in base_cache:
                    base_cache[(esc, est)] = correr(esc, est, SIN_EXTENSIONES)
                base = base_cache[(esc, est)]
                con = correr(esc, est, ext)
                filas.append(
                    {
                        "producto": producto,
                        "extension": nombre,
                        "escenario": esc,
                        "estrategia": est,
                        "valor_base_pct": round(media(base, "valor_recuperado_pct"), 4),
                        "valor_extension_pct": round(media(con, "valor_recuperado_pct"), 4),
                        "desperdicio_base_pct": round(media(base, "desperdicio_pct"), 4),
                        "desperdicio_extension_pct": round(media(con, "desperdicio_pct"), 4),
                        "pct_desvios_base": round(
                            100.0 * sum(c.indicadores.hubo_desvio for c in base) / replicas, 2
                        ),
                        "pct_desvios_extension": round(
                            100.0 * sum(c.indicadores.hubo_desvio for c in con) / replicas, 2
                        ),
                    }
                )
    return filas
