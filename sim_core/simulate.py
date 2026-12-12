"""Punto de entrada público para ejecutar una corrida de simulación (`simular(ConfigCorrida) -> ResultadoCorrida`).

Usado por `api.py`, `experiments.py`, `trust.py`, `export.py` y la suite de pruebas `tests/`.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import math
from collections.abc import Sequence

from sim_core.agent_llm import ClienteLLM
from sim_core.contracts import (
    CONTRACT_VERSION,
    ConfigCorrida,
    ContratoInvalido,
    DecisionOperador,
    ParametrosProducto,
    ResultadoCorrida,
    ResumenCorrida,
)
from sim_core.disruptions import muestrear_corrida
from sim_core.extensiones import (
    SIN_EXTENSIONES,
    Extensiones,
    aplicar_capacidad_pamplona,
    costo_desvio_corrida,
)
from sim_core.integrator import ResultadoIntegracion, integrar_corrida
from sim_core.metrics import construir_indicadores, valor_recuperado_de_estado
from sim_core.params import (
    ALPHA,
    ERROR_REPORTE_TRUNC,
    I0_KG,
    MODO_RECHAZO_OPERADOR_DEFAULT,
    MODOS_RECHAZO_OPERADOR,
    PRODUCTOS,
    Q_D,
    Q_MIN_D,
    Q_MIN_E,
    REPLICA_MAX,
    SEMILLA_BASE_DEFAULT,
    T0_H,
    TAU_U_H,
    TAU_W_H,
    TOL_BISECCION_H,
    V0_KMH,
    ModoRechazoOperador,
    obtener_producto,
)
from sim_core.strategies import ControladorEstrategia

# Campos de ConfigCorrida que, si no son null, convierten la corrida en "a medida" (CLAUDE.md §5).
_SOBRESCRITURAS_OPCIONALES = (
    "q0",
    "inicio_disrupcion_h",
    "duracion_disrupcion_h",
    "tau_h_h",
    "confianza_inicial",
    "error_reporte",
)
_DT_H_CANONICO = ConfigCorrida.dt_h
# CL-04 (auditoría externa Claude, 2026-12-12): RK4 es inestable para dt/τ > 2,785 y los flujos de descargue y
# descarte tienen τ_u = τ_W = 1 h (§2). Con dt ≥ 3 h el inventario quedaba negativo y E superaba I0 sin que el
# balance de masa lo detectara. 1 h deja margen; todos los resultados publicados usan dt ≤ 0,5 h.
DT_MAX_H = 1.0
_TF_H_CANONICO = ConfigCorrida.tf_h


def sobrescrituras_corrida(config: ConfigCorrida) -> dict[str, float | bool]:
    """Sobrescrituras que distinguen la corrida de la canónica de su réplica (CLAUDE.md §5)."""
    salida: dict[str, float | bool] = {}
    for campo in _SOBRESCRITURAS_OPCIONALES:
        valor = getattr(config, campo)
        if valor is not None:
            salida[campo] = float(valor)
    if float(config.dt_h) != float(_DT_H_CANONICO):
        salida["dt_h"] = float(config.dt_h)
    if float(config.tf_h) != float(_TF_H_CANONICO):
        salida["tf_h"] = float(config.tf_h)
    if config.usar_llm:
        salida["usar_llm"] = True
    return salida


def cinetica_del_lote(nominal: ParametrosProducto, z_k_ref: float, z_ea: float) -> ParametrosProducto:
    """Parámetros del lote con k_ref y Ea desviados en z (CLAUDE.md §5); sin desviación, el mismo objeto."""
    if z_k_ref == 0.0 and z_ea == 0.0:
        return nominal
    return dataclasses.replace(
        nominal,
        k_ref_h=nominal.k_ref_h * (1.0 + z_k_ref),
        ea_kj_mol=nominal.ea_kj_mol * (1.0 + z_ea),
    )


def construir_run_id(config: ConfigCorrida) -> str:
    """Identificador de corrida según CLAUDE.md §5.

    Canónica: 'fresa-D3-E3-r007'. Si la semilla no es SEMILLA_BASE + réplica se añade
    '-s{semilla}', y si hay sobrescrituras, '-x{hash8}' (SHA-256 del JSON canónico de ellas).
    """
    run_id = f"{config.producto}-{config.escenario}-{config.estrategia}-r{config.replica:03d}"
    if int(config.semilla) != SEMILLA_BASE_DEFAULT + int(config.replica):
        run_id += f"-s{int(config.semilla)}"
    sobrescrituras = sobrescrituras_corrida(config)
    if sobrescrituras:
        texto = json.dumps(sobrescrituras, sort_keys=True, separators=(",", ":"))
        run_id += f"-x{hashlib.sha256(texto.encode('utf-8')).hexdigest()[:8]}"
    return run_id


def resumir_corrida(corrida: ResultadoCorrida) -> ResumenCorrida:
    """Extrae un `ResumenCorrida` liviano a partir de un `ResultadoCorrida`."""
    return ResumenCorrida(
        run_id=corrida.run_id,
        producto=corrida.config.producto,
        escenario=corrida.config.escenario,
        estrategia=corrida.config.estrategia,
        replica=corrida.config.replica,
        estado=corrida.estado,
        valor_recuperado_pct=corrida.indicadores.valor_recuperado_pct,
        desperdicio_pct=corrida.indicadores.desperdicio_pct,
        indice_resiliencia=corrida.indicadores.indice_resiliencia,
    )


def validar_config_corrida(config: ConfigCorrida) -> None:
    """Valida las restricciones físicas y numéricas de `ConfigCorrida`."""
    if config.producto not in PRODUCTOS:
        raise ContratoInvalido(f"Producto inválido: {config.producto!r}")
    if (
        not isinstance(config.semilla, int)
        or isinstance(config.semilla, bool)
        or not (-(2**63) + 1 <= config.semilla <= 2**63 - 1)
    ):
        raise ContratoInvalido("semilla fuera del rango entero admitido")
    if config.replica < 0:
        raise ContratoInvalido("replica no puede ser negativa")
    if config.replica > REPLICA_MAX:
        raise ContratoInvalido(f"replica no puede superar {REPLICA_MAX}")
    if not (math.isfinite(config.dt_h) and math.isfinite(config.tf_h)):
        raise ContratoInvalido("dt_h y tf_h deben ser números finitos")
    if config.dt_h <= 0.0 or config.tf_h <= 0.0 or config.dt_h > config.tf_h:
        raise ContratoInvalido("Se requiere 0 < dt_h <= tf_h")
    if config.tf_h > 720.0 or (config.tf_h / config.dt_h) > 20000:
        raise ContratoInvalido("Horizonte o número de pasos excede el límite permitido")
    if config.dt_h > DT_MAX_H:
        raise ContratoInvalido(f"dt_h no puede superar {DT_MAX_H} h (estabilidad de RK4 con τ_u = τ_W = 1 h)")

    for val, nombre in (
        (config.q0, "q0"),
        (config.confianza_inicial, "confianza_inicial"),
    ):
        if val is not None and (not math.isfinite(float(val)) or not (0.0 <= float(val) <= 1.0)):
            raise ContratoInvalido(f"{nombre} debe estar entre 0 y 1")

    for val, nombre in (
        (config.inicio_disrupcion_h, "inicio_disrupcion_h"),
        (config.duracion_disrupcion_h, "duracion_disrupcion_h"),
        (config.tau_h_h, "tau_h_h"),
    ):
        if val is not None and (not math.isfinite(float(val)) or float(val) < 0.0):
            raise ContratoInvalido(f"{nombre} no puede ser negativo")
    if config.duracion_disrupcion_h is not None and float(config.duracion_disrupcion_h) > 720.0:
        raise ContratoInvalido("duracion_disrupcion_h no puede superar 720 h")

    # T-07: el inicio de la disrupción y el retardo del operador caben en el horizonte
    for val, nombre in (
        (config.inicio_disrupcion_h, "inicio_disrupcion_h"),
        (config.tau_h_h, "tau_h_h"),
    ):
        if val is not None and float(val) > config.tf_h:
            raise ContratoInvalido(f"{nombre} no puede superar tf_h")

    # T-07: ε del reporte de vía en el mismo rango que el muestreo truncado (CLAUDE.md §5)
    if config.error_reporte is not None and (
        not math.isfinite(float(config.error_reporte))
        or abs(float(config.error_reporte)) > ERROR_REPORTE_TRUNC
    ):
        raise ContratoInvalido(
            f"error_reporte debe estar entre {-ERROR_REPORTE_TRUNC} y {ERROR_REPORTE_TRUNC}"
        )


def simular(
    config: ConfigCorrida,
    *,
    decision_operador: DecisionOperador | None = None,
    decisiones_operador: Sequence[DecisionOperador] | None = None,
    cliente_llm: ClienteLLM | None = None,
    parametros_override: ParametrosProducto | None = None,
    rechazo: ModoRechazoOperador = MODO_RECHAZO_OPERADOR_DEFAULT,
    nominal: bool = False,
    conocer_cinetica: bool = False,
    rango_q0: tuple[float, float] | None = None,
    q_d: float = Q_D,
    q_min_e: float = Q_MIN_E,
    q_min_d: float = Q_MIN_D,
    alpha: float = ALPHA,
    i0_kg: float = I0_KG,
    v0_kmh: float = V0_KMH,
    tau_u_h: float = TAU_U_H,
    tau_w_h: float = TAU_W_H,
    tol_biseccion_h: float = TOL_BISECCION_H,
    extensiones: Extensiones = SIN_EXTENSIONES,
) -> ResultadoCorrida:
    """Ejecuta una simulación completa del modelo híbrido y devuelve `ResultadoCorrida`.

    Cinética (CLAUDE.md §5): la dinámica del lote, los contrafactuales y `A_n` usan los `k_ref` y
    `Ea` muestreados de la réplica; E2 y E3 proyectan `Q_est` con la cinética nominal salvo
    `conocer_cinetica=True` (análisis de sensibilidad, §7). Con `nominal=True` no se muestrea.
    `rango_q0=(a, b)` cambia el rango de Q0 de la réplica (sensibilidad «lote recién cosechado», §5, T-46);
    no forma parte de `ConfigCorrida` ni del `run_id`. Tampoco `extensiones` (§5.1, T-57): con su valor por
    defecto, el caso base.
    """
    validar_config_corrida(config)
    if rechazo not in MODOS_RECHAZO_OPERADOR:
        raise ContratoInvalido(f"Modo de rechazo inválido: {rechazo!r}")

    # Modo interactivo (CLAUDE.md §6, t12a): una decisión humana por ciclo de decisión, en orden
    if decision_operador is not None and decisiones_operador is not None:
        raise ContratoInvalido("Usa decision_operador o decisiones_operador, no ambos")
    humanas: tuple[DecisionOperador, ...] = (
        (decision_operador,) if decision_operador is not None else tuple(decisiones_operador or ())
    )
    if humanas and config.estrategia != "E3":
        raise ContratoInvalido("Solo la estrategia E3 admite decisiones interactivas")
    for i, humana in enumerate(humanas, start=1):
        if humana.retardo_h < 0.0 or not math.isclose(
            humana.retardo_h, humana.t_decision_h - humana.t_alerta_h, abs_tol=1e-4
        ):
            raise ContratoInvalido(
                f"Decisión {i}: retardo_h debe coincidir con t_decision_h - t_alerta_h (>= 0)"
            )
        if not (0.0 <= humana.t_alerta_h <= humana.t_decision_h <= config.tf_h):
            raise ContratoInvalido(f"Decisión {i}: los tiempos deben estar dentro de [0, tf_h]")
        if i > 1 and humana.t_alerta_h < humanas[i - 2].t_decision_h - 1e-9:
            raise ContratoInvalido(f"Decisión {i}: su ciclo no puede abrirse antes de la decisión anterior")

    run_id = construir_run_id(config)
    producto_nominal = parametros_override or obtener_producto(config.producto)
    ext = extensiones
    muestra, perfil = muestrear_corrida(
        config,
        nominal=nominal,
        rango_q0=rango_q0,
        tau_termico_h=ext.tau_termico_h,
        rho_cinetica=ext.rho_cinetica,
    )
    producto = cinetica_del_lote(producto_nominal, muestra.z_k_ref, muestra.z_ea)
    # SUPUESTO (CLAUDE.md §5, t34a2): las estrategias deciden con la cinética nominal
    producto_decision = producto if conocer_cinetica else producto_nominal

    ctrl = ControladorEstrategia(
        lote_id=run_id,
        producto=config.producto,
        estrategia=config.estrategia,
        semilla=config.semilla,
        tau_h_operador=muestra.tau_h_h,
        confianza_operador=muestra.confianza_operador,
        u_aceptacion_operador=muestra.u_aceptacion_operador,
        usar_llm=config.usar_llm,
        cliente_llm=cliente_llm,
        q_d=q_d,
        q_min_e=q_min_e,
        q_min_d=q_min_d,
        alpha=alpha,
        v0_kmh=v0_kmh,
        rechazo=rechazo,
        decisiones_forzadas=humanas,
        k_ref_decision_h=producto_decision.k_ref_h,
        extensiones=ext,
        i0_kg=i0_kg,
    )

    def integrar(controlador: ControladorEstrategia) -> ResultadoIntegracion:
        """Integra la corrida con los mismos números aleatorios y parámetros; solo cambia la estrategia."""
        return integrar_corrida(
            producto=producto,
            estrategia_ctrl=controlador,
            perfil=perfil,
            q0=muestra.q0,
            dt_h=config.dt_h,
            tf_h=config.tf_h,
            t0_h=T0_H,
            i0_kg=i0_kg,
            q_d=q_d,
            q_min_e=q_min_e,
            q_min_d=q_min_d,
            alpha=alpha,
            v0_kmh=v0_kmh,
            tau_u_h=tau_u_h,
            tau_w_h=tau_w_h,
            tol_biseccion_h=tol_biseccion_h,
            producto_decision=producto_decision,
        )

    def rama_e1(desvio_forzado_t_h: float | None = None) -> ResultadoIntegracion:
        """Rama contrafactual sin decisión (E1), con desvío forzado opcional en un instante."""
        return integrar(
            ControladorEstrategia(
                lote_id=run_id,
                producto=config.producto,
                estrategia="E1",
                semilla=config.semilla,
                tau_h_operador=muestra.tau_h_h,
                confianza_operador=muestra.confianza_operador,
                u_aceptacion_operador=muestra.u_aceptacion_operador,
                q_d=q_d,
                q_min_e=q_min_e,
                q_min_d=q_min_d,
                alpha=alpha,
                v0_kmh=v0_kmh,
                desvio_forzado_t_h=desvio_forzado_t_h,
            )
        )

    res = integrar(ctrl)

    if ctrl.indice_forzada < len(humanas):
        raise ContratoInvalido(
            f"La corrida no abrió el ciclo de decisión {ctrl.indice_forzada + 1} donde aplicar la "
            f"decisión interactiva (se recibieron {len(humanas)})"
        )

    def valor_pct(r: ResultadoIntegracion) -> float:
        """Valor recuperado de una rama, con la capacidad de Pamplona y el costo del desvío (§5.1)."""
        return valor_recuperado_de_estado(
            aplicar_capacidad_pamplona(r.estado_final, ext),
            q0=muestra.q0,
            i0_kg=i0_kg,
            alpha=alpha,
            costo_desvio=costo_desvio_corrida(r.latches, ext),
        )

    val_actual_pct = valor_pct(res)
    hubo_desvio = bool(res.latches.delta == 1)

    val_continuar_pct: float | None = None
    val_desviar_pct: float | None = None
    entregado_bga_sin_desvio: bool | None = None

    if hubo_desvio:
        val_desviar_pct = val_actual_pct
        # Rama contrafactual delta = 0 (continuar a Bucaramanga con los mismos números aleatorios)
        res_cont = rama_e1()
        val_continuar_pct = valor_pct(res_cont)
        entregado_bga_sin_desvio = bool(res_cont.latches.a_e == 1 and res_cont.latches.phi == 0)
    elif config.estrategia in ("E3", "E2R") and ctrl.recomendaciones:
        val_continuar_pct = val_actual_pct
        t_ref_desvio = (
            ctrl.decisiones[-1].t_decision_h if ctrl.decisiones else (ctrl.recomendaciones[-1].t_h or 0.0)
        )
        res_desv = rama_e1(t_ref_desvio)
        val_desviar_pct = valor_pct(res_desv)

    indicadores, estado_lote = construir_indicadores(
        estrategia=config.estrategia,
        serie=res.serie,
        estado_final=aplicar_capacidad_pamplona(res.estado_final, ext),
        latches=res.latches,
        q0=muestra.q0,
        tf_h=config.tf_h,
        t0_h=T0_H,
        i0_kg=i0_kg,
        alpha=alpha,
        recomendaciones=ctrl.recomendaciones,
        decisiones=ctrl.decisiones,
        valor_recuperado_continuar_pct=val_continuar_pct,
        valor_recuperado_desviar_pct=val_desviar_pct,
        entregado_en_bucaramanga_sin_desvio=entregado_bga_sin_desvio,
        acierto_ex_ante=ctrl.aciertos_ex_ante[-1] if ctrl.aciertos_ex_ante else None,
        costo_desvio=costo_desvio_corrida(res.latches, ext),
    )

    return ResultadoCorrida(
        run_id=run_id,
        config=config,
        parametros=producto,
        q0=round(muestra.q0, 6),
        inicio_disrupcion_h=(
            round(muestra.inicio_disrupcion_h, 6) if muestra.inicio_disrupcion_h is not None else None
        ),
        duracion_disrupcion_h=(
            round(muestra.duracion_disrupcion_h, 6) if muestra.duracion_disrupcion_h is not None else None
        ),
        serie=res.serie,
        eventos=res.eventos,
        recomendaciones=ctrl.recomendaciones,
        decisiones=ctrl.decisiones,
        indicadores=indicadores,
        estado=estado_lote,
        version=CONTRACT_VERSION,
    )
