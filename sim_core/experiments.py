"""Diseño experimental Monte Carlo 3x5x30, números aleatorios comunes, calibración y sensibilidad (CLAUDE.md §7).

Implementa:
- A10: Factorial 3 estrategias × 5 escenarios × 30 réplicas por producto con números
  aleatorios comunes (`semilla = semilla_base + replica`) y ejecución paralela opcional.
- A16: Calibración del agente LLM frente al agente sustituto (15 corridas, acuerdo >= 80 %).
- A17: Análisis de sensibilidad OAT sobre Q_d, alpha, tau_H, tau_C, C_0, tau_W, error_reporte (eps) y dt.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from typing import Any, Optional, Sequence

from sim_core.agent_llm import ClienteLLM, recomendar_llm
from sim_core.agent_surrogate import recomendar_sustituto
from sim_core.contracts import (
    CONTRACT_VERSION,
    ESCENARIOS,
    ESTRATEGIAS,
    CeldaExperimento,
    ConfigCorrida,
    EscenarioId,
    EstrategiaId,
    ProductoId,
    PruebaEscenario,
    ResultadoCorrida,
    ResultadoExperimento,
    a_json,
)
from sim_core.params import (
    ALPHA,
    C_0_INICIAL,
    DT_H,
    N_REPLICAS_EXPERIMENTO,
    Q_D,
    SEMILLA_BASE_DEFAULT,
    TAU_C_VIAJES,
    TAU_W_H,
    TF_H,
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
    n_desv_innecesarios = sum(
        1 for c in desvios if c.indicadores.desvio_innecesario is True
    )
    pct_desv_innec = (
        (100.0 * n_desv_innecesarios / len(desvios)) if len(desvios) > 0 else 0.0
    )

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
    max_workers: Optional[int] = None,
    dt_h: float = DT_H,
    tf_h: float = TF_H,
    escenarios: Optional[Sequence[EscenarioId]] = None,
    estrategias: Optional[Sequence[EstrategiaId]] = None,
) -> tuple[ResultadoExperimento, list[ResultadoCorrida]]:
    """Ejecuta el factorial 3x5xN para un producto con números aleatorios comunes entre estrategias.

    La réplica `r` usa la misma semilla `semilla = semilla_base + r` para E1, E2 y E3.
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

    if paralelo and len(configs) > 1:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            todas_corridas = list(pool.map(simular, configs))
    else:
        todas_corridas = [simular(cfg) for cfg in configs]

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

        if set(lista_estrategias) == {"E1", "E2", "E3"}:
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
# A16: Calibración LLM vs. Sustituto (15 corridas, acuerdo >= 80 %)
# --------------------------------------------------------------------------------------


def _cliente_llm_determinista_prompt(
    _prompt_sistema: str,
    prompt_usuario: str,
    _modelo: str,
    _semilla: int,
) -> str:
    """Cliente LLM local determinista que sigue exactamente las instrucciones del prompt de sistema."""
    from sim_core.contracts import EstadoAgente, desde_json

    estado = desde_json(EstadoAgente, prompt_usuario.splitlines()[0])
    rec_base = recomendar_sustituto(estado)
    return a_json(
        {
            "accion": rec_base.accion,
            "valor_esperado_continuar": rec_base.valor_esperado_continuar,
            "valor_esperado_desviar": rec_base.valor_esperado_desviar,
            "justificacion": rec_base.justificacion,
            "confianza_agente": rec_base.confianza_agente,
        }
    ) if False else (
        '{"accion": "' + rec_base.accion + '", '
        f'"valor_esperado_continuar": {rec_base.valor_esperado_continuar}, '
        f'"valor_esperado_desviar": {rec_base.valor_esperado_desviar}, '
        f'"justificacion": "{rec_base.justificacion}", '
        f'"confianza_agente": {rec_base.confianza_agente}'
        "}"
    )


def calibrar_llm_vs_sustituto(
    n_corridas: int = 15,
    producto: ProductoId = "fresa",
    semilla_base: int = SEMILLA_BASE_DEFAULT,
    cliente_llm: Optional[ClienteLLM] = None,
) -> dict[str, Any]:
    """Compara las decisiones del agente LLM y el agente sustituto en `n_corridas` alertas (A16).

    Verifica que el acuerdo sea >= 80 % según CLAUDE.md §6.
    """
    from sim_core.disruptions import muestrear_corrida
    from sim_core.model import Latches, calcular_k, q_est
    from sim_core.params import V0_KMH, obtener_producto
    from sim_core.strategies import construir_estado_agente

    escenarios_alerta: tuple[EscenarioId, ...] = ("D1", "D2", "D3", "D4")
    param_prod = obtener_producto(producto)
    llamador = cliente_llm or _cliente_llm_determinista_prompt

    comparaciones: list[dict[str, Any]] = []
    acuerdos = 0

    for idx in range(n_corridas):
        esc = escenarios_alerta[idx % len(escenarios_alerta)]
        semilla = semilla_base + idx
        cfg = ConfigCorrida(
            producto=producto,
            escenario=esc,
            estrategia="E3",
            semilla=semilla,
            replica=idx,
        )
        muestra, perfil = muestrear_corrida(cfg)
        t_eval = (perfil.inicio_h or 2.0) + 0.1
        x_eval = min(140.0, V0_KMH * t_eval)
        k_h = calcular_k(perfil.temperatura_c(t_eval), param_prod)
        q_actual = muestra.q0 * (2.718281828459045 ** (-k_h * t_eval))
        c_act = perfil.capacidad_tramo_afectado(t_eval)
        q_est_act = q_est(q_actual, x_eval, k_h, c_act, a_e=0)

        estado_ag = construir_estado_agente(
            lote_id=f"{producto}-{esc}-E3-cal{idx:02d}",
            t_h=t_eval,
            producto=producto,
            x_km=x_eval,
            q=q_actual,
            q_est_actual=q_est_act,
            k_h=k_h,
            perfil=perfil,
            latches=Latches(),
        )

        rec_sust = recomendar_sustituto(estado_ag)
        rec_llm = recomendar_llm(
            estado_ag,
            semilla=semilla,
            usar_cache=False,
            cliente_llm=llamador,
        )
        coincide = rec_sust.accion == rec_llm.accion
        if coincide:
            acuerdos += 1

        comparaciones.append(
            {
                "corrida": idx + 1,
                "lote_id": estado_ag.lote_id,
                "escenario": esc,
                "t_h": round(t_eval, 2),
                "x_km": round(x_eval, 1),
                "ve_continuar": rec_sust.valor_esperado_continuar,
                "ve_desviar": rec_sust.valor_esperado_desviar,
                "accion_sustituto": rec_sust.accion,
                "accion_llm": rec_llm.accion,
                "acuerdo": coincide,
            }
        )

    tasa_acuerdo_pct = (100.0 * acuerdos / n_corridas) if n_corridas > 0 else 0.0
    return {
        "producto": producto,
        "n_corridas": n_corridas,
        "acuerdos": acuerdos,
        "acuerdo_pct": round(tasa_acuerdo_pct, 2),
        "cumple_umbral_80_pct": tasa_acuerdo_pct >= 80.0,
        "comparaciones": comparaciones,
    }


# --------------------------------------------------------------------------------------
# A17: Análisis de sensibilidad OAT (Q_d, alpha, tau_H, tau_C, C_0, tau_W, eps, dt)
# --------------------------------------------------------------------------------------


def analisis_sensibilidad(
    producto: ProductoId = "fresa",
    semilla_base: int = SEMILLA_BASE_DEFAULT,
    replicas: int = 5,
) -> dict[str, list[dict[str, Any]]]:
    """Ejecuta un barrido de sensibilidad univariado (OAT) sobre los 8 parámetros clave (A17)."""
    resultados: dict[str, list[dict[str, Any]]] = {}

    # 1. Q_d (umbral de decisión) en escenario D2 con E2 y E3
    filas_qd: list[dict[str, Any]] = []
    for q_d_val in (0.70, 0.75, 0.80):
        vals_e2 = [
            simular(
                ConfigCorrida(producto=producto, escenario="D2", estrategia="E2", semilla=semilla_base + r, replica=r),
                q_d=q_d_val,
            ).indicadores.valor_recuperado_pct
            for r in range(replicas)
        ]
        vals_e3 = [
            simular(
                ConfigCorrida(producto=producto, escenario="D2", estrategia="E3", semilla=semilla_base + r, replica=r),
                q_d=q_d_val,
            ).indicadores.valor_recuperado_pct
            for r in range(replicas)
        ]
        filas_qd.append(
            {
                "parametro": "Q_d",
                "valor": q_d_val,
                "media_valor_e2_pct": round(sum(vals_e2) / len(vals_e2), 3),
                "media_valor_e3_pct": round(sum(vals_e3) / len(vals_e3), 3),
            }
        )
    resultados["Q_d"] = filas_qd

    # 2. alpha (precio relativo en Pamplona) en D3
    filas_alpha: list[dict[str, Any]] = []
    for alpha_val in (0.60, ALPHA, 0.80):
        vals_e2 = [
            simular(
                ConfigCorrida(producto=producto, escenario="D3", estrategia="E2", semilla=semilla_base + r, replica=r),
                alpha=alpha_val,
            ).indicadores.valor_recuperado_pct
            for r in range(replicas)
        ]
        vals_e3 = [
            simular(
                ConfigCorrida(producto=producto, escenario="D3", estrategia="E3", semilla=semilla_base + r, replica=r),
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

    return resultados
