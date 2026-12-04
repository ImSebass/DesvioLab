"""Estrategias de decisión logística E1, E2 y E3 (CLAUDE.md §3.8 y §6).

- E1 (Tradicional rígida): delta = 0 siempre.
- E2 (Desvío automático por reglas, Industria 4.0): sin humano; delta <- 1 en el primer
  instante en que Q_est (7') < Q_d.
- E2R (se muestra como E2+; regla automática con reporte de vía, CLAUDE.md §6, T-56): sin humano; con la
  misma alerta que E3 consulta al agente sustituto (como máximo una vez por hora) y desvía en el instante
  en que recomienda desviar. Es E3 sin operador: separa el valor de la información del valor del humano.
- E3 (Colaborativo humano–IA, Industria 5.0): con alerta activa (Q_est < Q_d o cierre reportado),
  el agente IA emite recomendación (reinvocado como máximo una vez por hora simulada mientras la
  alerta siga activa y delta = 0, y reemplazando inmediatamente una recomendación pendiente si
  cambia el reporte de vía durante tau_H). El operador responde tras tau_H y acepta con probabilidad
  p_acep = C_n (en caso de rechazo aplica la semántica configurada: "contraria" o "statu_quo");
  si no responde en 2 h o el camión está a < 10 km de Pamplona sin decisión, escala al supervisor
  (quien aplica la recomendación del agente).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from sim_core.acierto import acierto_ex_ante
from sim_core.agent_llm import ClienteLLM, recomendar_llm
from sim_core.agent_surrogate import recomendar_sustituto
from sim_core.contracts import (
    Accion,
    ContratoInvalido,
    DecisionOperador,
    EstadoAgente,
    EstrategiaId,
    Evento,
    ProductoId,
    RecomendacionAgente,
    ReporteVia,
)
from sim_core.disruptions import PerfilDisrupcion
from sim_core.extensiones import SIN_EXTENSIONES, Extensiones
from sim_core.model import (
    Latches,
    q_est_reporte,
    q_estimada_en_pamplona,
)
from sim_core.params import (
    ALPHA,
    ESCALAMIENTO_DIST_PAMPLONA_KM,
    ESCALAMIENTO_TIEMPO_MAX_H,
    I0_KG,
    INTERVALO_MIN_INVOCACION_AGENTE_H,
    L_KM,
    L_P_KM,
    MODO_RECHAZO_OPERADOR_DEFAULT,
    MODOS_RECHAZO_OPERADOR,
    Q_D,
    Q_MIN_D,
    Q_MIN_E,
    V0_KMH,
    ModoRechazoOperador,
    obtener_producto,
)

MotivoEscalamiento = Literal["sin_respuesta_2h", "a_menos_de_10km_pamplona"]


def hay_alerta_activa(
    q_est_actual: float,
    cierre_vial_activo: bool,
    latches: Latches,
    q_d: float = Q_D,
) -> bool:
    """Evalúa si la condición de alerta operativa está activa en el instante actual.

    Hay alerta cuando el lote sigue en tránsito hacia Bucaramanga (delta == 0, a_E == 0, phi == 0)
    y se cumple Q_est < Q_d o hay cierre vial reportado.
    """
    if latches.delta == 1 or latches.a_e == 1 or latches.phi == 1:
        return False
    return (q_est_actual < q_d) or bool(cierre_vial_activo)


def construir_estado_agente(
    lote_id: str,
    t_h: float,
    producto: ProductoId,
    x_km: float,
    q: float,
    q_est_actual: float,
    k_h: float,
    perfil: PerfilDisrupcion,
    latches: Latches,
    q_d: float = Q_D,
    q_min_e: float = Q_MIN_E,
    q_min_d: float = Q_MIN_D,
    alpha: float = ALPHA,
    v0_kmh: float = V0_KMH,
    costo_desvio: float = 0.0,
    fraccion_aceptada_pamplona: float = 1.0,
) -> EstadoAgente:
    """Construye el contrato EstadoAgente para el instante t_h.

    `costo_desvio` y `fraccion_aceptada_pamplona` solo cambian con las extensiones de §5.1 (T-57).
    """
    c_actual = perfil.capacidad_tramo_afectado(t_h)
    temp_c = perfil.temperatura_c(t_h)
    reporte = perfil.obtener_reporte_via(t_h)
    q_rep = q_est_reporte(
        q=q,
        t_h=t_h,
        x_km=x_km,
        k_h=k_h,
        c_actual=c_actual,
        reporte_via=reporte,
        a_e=latches.a_e,
        v0_kmh=v0_kmh,
    )
    q_pam = q_estimada_en_pamplona(q=q, x_km=x_km, k_h=k_h, v0_kmh=v0_kmh)

    return EstadoAgente(
        lote_id=lote_id,
        t_h=round(t_h, 6),
        producto=producto,
        q=round(max(0.0, min(1.0, q)), 6),
        q_est=round(max(0.0, min(1.0, q_est_actual)), 6),
        q_est_reporte=round(q_rep, 6) if q_rep is not None else None,
        q_en_pamplona=round(q_pam, 6),
        x_km=round(x_km, 6),
        distancia_a_pamplona_km=round(abs(L_P_KM - x_km), 6),
        distancia_a_bucaramanga_km=round(max(0.0, L_KM - x_km), 6),
        c_actual=round(c_actual, 6),
        temp_c=round(temp_c, 6),
        k_h=round(k_h, 6),
        reporte_via=reporte,
        q_d=q_d,
        q_min_e=q_min_e,
        q_min_d=q_min_d,
        alpha=alpha,
        v0_kmh=v0_kmh,
        costo_desvio=float(costo_desvio),
        fraccion_aceptada_pamplona=float(fraccion_aceptada_pamplona),
    )


def accion_segun_respuesta(recomendada: Accion, aceptada: bool, rechazo: ModoRechazoOperador) -> Accion:
    """Acción que se ejecuta tras aceptar o rechazar la recomendación (CLAUDE.md §6, T-46 y T-48).

    Aceptar ejecuta la recomendación. Rechazar con "statu_quo" mantiene la ruta (con δ = 0, continuar);
    con "contraria" ejecuta la acción opuesta.
    """
    if aceptada:
        return recomendada
    if rechazo == "statu_quo":
        return "continuar"
    return "desviar" if recomendada == "continuar" else "continuar"


# Tolerancia para casar una decisión humana con el instante de su ciclo (CLAUDE.md §6, ±0,01 h)
_TOL_T_ALERTA_H = 1e-2


@dataclass
class ControladorEstrategia:
    """Gestiona el ciclo Detección -> Alerta -> Recomendación -> Decisión -> Ejecución durante una corrida."""

    lote_id: str
    producto: ProductoId
    estrategia: EstrategiaId
    semilla: int
    tau_h_operador: float
    confianza_operador: float
    u_aceptacion_operador: float
    usar_llm: bool = False
    cliente_llm: ClienteLLM | None = None
    q_d: float = Q_D
    q_min_e: float = Q_MIN_E
    q_min_d: float = Q_MIN_D
    alpha: float = ALPHA
    v0_kmh: float = V0_KMH
    rechazo: ModoRechazoOperador = MODO_RECHAZO_OPERADOR_DEFAULT
    # t12b (CLAUDE.md §6, modo interactivo): decisiones humanas, una por ciclo de decisión y en orden
    decisiones_forzadas: tuple[DecisionOperador, ...] = ()
    desvio_forzado_t_h: float | None = None  # Para evaluar rama contrafactual en cálculo de A_n
    # T-56 (CLAUDE.md §3.6): k_ref de la cinética con que decide el agente, para juzgar A_n ex ante.
    # None: la nominal del catálogo.
    k_ref_decision_h: float | None = None
    # T-57 (CLAUDE.md §5.1): extensiones activables (costo y capacidad que ve el agente, aceptación)
    extensiones: Extensiones = SIN_EXTENSIONES
    i0_kg: float = I0_KG

    # Estado interno durante la simulación
    alerta_registrada: bool = False
    t_primera_alerta_h: float | None = None
    t_ultima_invocacion_h: float | None = None
    decision_pendiente: bool = False
    t_alerta_pendiente_h: float | None = None
    t_resolucion_programada_h: float | None = None
    recomendacion_pendiente: RecomendacionAgente | None = None
    reporte_pendiente: ReporteVia | None = None
    ultimo_reporte_decidido: ReporteVia | None = None
    ultima_accion_recomendada: Accion | None = None
    # Decisión humana asignada al ciclo pendiente (None si lo resuelve el operador simulado)
    decision_forzada: DecisionOperador | None = None
    indice_forzada: int = 0
    # t03b (CLAUDE.md §6): rechazos consecutivos del operador a la misma acción recomendada
    accion_rechazada: Accion | None = None
    rechazos_consecutivos: int = 0

    recomendaciones: list[RecomendacionAgente] = field(default_factory=list)
    decisiones: list[DecisionOperador] = field(default_factory=list)
    # A_n ex ante de cada recomendación, en el mismo orden que `recomendaciones` (T-56)
    aciertos_ex_ante: list[bool] = field(default_factory=list)
    _ultimo_estado: EstadoAgente | None = None

    def __post_init__(self) -> None:
        if self.k_ref_decision_h is None:
            self.k_ref_decision_h = obtener_producto(self.producto).k_ref_h
        if self.rechazo not in MODOS_RECHAZO_OPERADOR:
            raise ValueError(
                f"Modo de rechazo inválido: {self.rechazo!r}; debe ser uno de {MODOS_RECHAZO_OPERADOR}"
            )

    def _puede_invocar_agente(self, t_h: float) -> bool:
        if self.t_ultima_invocacion_h is None:
            return True
        return (t_h - self.t_ultima_invocacion_h) >= (INTERVALO_MIN_INVOCACION_AGENTE_H - 1e-9)

    def _consultar_agente(
        self,
        t_h: float,
        x_km: float,
        q: float,
        q_est_actual: float,
        k_h: float,
        perfil: PerfilDisrupcion,
        latches: Latches,
    ) -> tuple[RecomendacionAgente, ReporteVia]:
        estado_ag = construir_estado_agente(
            lote_id=self.lote_id,
            t_h=t_h,
            producto=self.producto,
            x_km=x_km,
            q=q,
            q_est_actual=q_est_actual,
            k_h=k_h,
            perfil=perfil,
            latches=latches,
            q_d=self.q_d,
            q_min_e=self.q_min_e,
            q_min_d=self.q_min_d,
            alpha=self.alpha,
            v0_kmh=self.v0_kmh,
            costo_desvio=self.extensiones.costo_desvio(x_km),
            fraccion_aceptada_pamplona=self.extensiones.fraccion_aceptada_pamplona(self.i0_kg),
        )
        self._ultimo_estado = estado_ag
        # E2R es una regla: usa siempre el sustituto, nunca el LLM (CLAUDE.md §6)
        if self.usar_llm and self.estrategia == "E3":
            rec = recomendar_llm(
                estado_ag,
                semilla=self.semilla,
                cliente_llm=self.cliente_llm,
            )
        else:
            rec = recomendar_sustituto(estado_ag)
        return rec, estado_ag.reporte_via

    def _agregar_recomendacion(self, rec: RecomendacionAgente) -> None:
        """Guarda la recomendación y su A_n ex ante, juzgado con el estado que vio el agente (T-56)."""
        self.recomendaciones.append(rec)
        if self._ultimo_estado is not None and self.k_ref_decision_h is not None:
            self.aciertos_ex_ante.append(
                acierto_ex_ante(self._ultimo_estado, rec.accion, self.k_ref_decision_h)
            )

    def instantes_programados(self, tf_h: float) -> list[float]:
        """Devuelve instantes futuros conocidos donde debe resolverse una decisión o reevaluar alerta."""
        pts: list[float] = []
        if (
            self.decision_pendiente
            and self.t_resolucion_programada_h is not None
            and 0.0 <= self.t_resolucion_programada_h <= tf_h
        ):
            pts.append(self.t_resolucion_programada_h)
        elif (
            self.estrategia in ("E3", "E2R")
            and self.alerta_registrada
            and not self.decision_pendiente
            and self.t_ultima_invocacion_h is not None
        ):
            t_reeval = self.t_ultima_invocacion_h + INTERVALO_MIN_INVOCACION_AGENTE_H
            if 0.0 <= t_reeval <= tf_h:
                pts.append(t_reeval)
        if self.desvio_forzado_t_h is not None and 0.0 <= self.desvio_forzado_t_h <= tf_h:
            pts.append(self.desvio_forzado_t_h)
        return sorted(pts)

    def procesar_instante(
        self,
        t_h: float,
        x_km: float,
        q: float,
        q_est_actual: float,
        k_h: float,
        perfil: PerfilDisrupcion,
        latches: Latches,
        eventos: list[Evento],
    ) -> None:
        """Evalúa alertas, recomendaciones, actualizaciones de reporte, escalamientos y decisiones en t_h."""
        if latches.delta == 1 or latches.a_e == 1 or latches.phi == 1:
            self.decision_pendiente = False
            self.t_resolucion_programada_h = None
            return

        # Modo contrafactual con desvío forzado en un instante específico
        if self.desvio_forzado_t_h is not None and t_h >= self.desvio_forzado_t_h - 1e-9:
            if latches.activar_desvio(x_km):
                eventos.append(
                    Evento(
                        t_h=round(t_h, 6),
                        tipo="decision",
                        detalle=f"Desvío ejecutado en X={x_km:.1f} km",
                    )
                )
            return

        cierre_activo = perfil.cierre_vial_activo(t_h)
        alerta_ahora = hay_alerta_activa(
            q_est_actual=q_est_actual,
            cierre_vial_activo=cierre_activo,
            latches=latches,
            q_d=self.q_d,
        )

        # 1. Si hay una decisión pendiente en E3:
        #    (a) Verificar primero si cambió el reporte de vía durante tau_H para reemplazar la recomendación pendiente
        #    (b) Verificar si la decisión se resuelve en este instante (por tiempo o cercanía a Pamplona)
        if self.estrategia == "E3" and self.decision_pendiente:
            reporte_actual = perfil.obtener_reporte_via(t_h)
            # FIX05: un cambio de reporte posterior al aviso que respondió el humano no reabre el ciclo ni
            # mueve su instante de apertura (CLAUDE.md §6); el reporte nuevo se atiende en la siguiente
            # invocación. Si el humano respondió a la versión actualizada, la actualización sí se reproduce.
            humano_ya_respondio = (
                self.decision_forzada is not None
                and t_h > float(self.decision_forzada.t_alerta_h) + _TOL_T_ALERTA_H
            )
            if reporte_actual != self.reporte_pendiente and not humano_ya_respondio:
                rec_actualizada, rep_nuevo = self._consultar_agente(
                    t_h=t_h,
                    x_km=x_km,
                    q=q,
                    q_est_actual=q_est_actual,
                    k_h=k_h,
                    perfil=perfil,
                    latches=latches,
                )
                self.t_ultima_invocacion_h = t_h
                self._observar_recomendacion(rec_actualizada.accion)
                self.recomendacion_pendiente = rec_actualizada
                self.reporte_pendiente = rep_nuevo
                self.t_alerta_pendiente_h = t_h
                self._programar_resolucion(t_h)
                # t12b: el historial conserva todas las recomendaciones (se agregan, no se reemplazan)
                self._agregar_recomendacion(rec_actualizada)
                eventos.append(
                    Evento(
                        t_h=round(t_h, 6),
                        tipo="recomendacion",
                        detalle=(
                            f"Recomendación actualizada por cambio en reporte de vía ({rec_actualizada.fuente}): "
                            f"'{rec_actualizada.accion}' — {rec_actualizada.justificacion}"
                        ),
                    )
                )

            self._intentar_resolver_decision_e3(t_h=t_h, x_km=x_km, latches=latches, eventos=eventos)
            if latches.delta == 1 or self.decision_pendiente:
                return

        if not alerta_ahora:
            return

        # 2. Registrar evento de alerta la primera vez que se activa
        if not self.alerta_registrada:
            self.alerta_registrada = True
            self.t_primera_alerta_h = t_h
            motivo_alerta = (
                f"Cierre vial reportado y Q_est={q_est_actual:.3f} < Q_d={self.q_d:.2f}"
                if (cierre_activo and q_est_actual < self.q_d)
                else (
                    "Cierre vial reportado en tramo Pamplona–Bucaramanga"
                    if cierre_activo
                    else f"Calidad estimada Q_est={q_est_actual:.3f} inferior al umbral Q_d={self.q_d:.2f}"
                )
            )
            eventos.append(Evento(t_h=round(t_h, 6), tipo="alerta", detalle=motivo_alerta))

        # 3. Ejecutar lógica según estrategia
        if self.estrategia == "E1":
            # E1: Tradicional rígida, nunca desvía (delta = 0 siempre)
            return

        if self.estrategia == "E2":
            # E2: Regla automática (Industria 4.0) -> desvía de inmediato cuando Q_est < Q_d
            if q_est_actual < self.q_d and latches.activar_desvio(x_km):
                dec = DecisionOperador(
                    lote_id=self.lote_id,
                    t_alerta_h=round(t_h, 6),
                    t_decision_h=round(t_h, 6),
                    accion_recomendada=None,
                    accion_tomada="desviar",
                    actor="regla",
                    retardo_h=0.0,
                    escalado=False,
                    motivo_escalamiento=None,
                    confianza_operador=None,
                )
                self.decisiones.append(dec)
                eventos.append(
                    Evento(
                        t_h=round(t_h, 6),
                        tipo="decision",
                        detalle=f"Desvío automático por regla E2 en X={x_km:.1f} km (Q_est={q_est_actual:.3f} < Q_d)",
                    )
                )
            return

        if self.estrategia == "E2R":
            if self._puede_invocar_agente(t_h):
                self._evaluar_invocacion_e2r(
                    t_h=t_h,
                    x_km=x_km,
                    q=q,
                    q_est_actual=q_est_actual,
                    k_h=k_h,
                    perfil=perfil,
                    latches=latches,
                    eventos=eventos,
                )
            return

        if self.estrategia == "E3" and not self.decision_pendiente:
            if not self._puede_invocar_agente(t_h):
                return
            self._evaluar_invocacion_e3(
                t_h=t_h,
                x_km=x_km,
                q=q,
                q_est_actual=q_est_actual,
                k_h=k_h,
                perfil=perfil,
                latches=latches,
                eventos=eventos,
            )

    def _evaluar_invocacion_e2r(
        self,
        t_h: float,
        x_km: float,
        q: float,
        q_est_actual: float,
        k_h: float,
        perfil: PerfilDisrupcion,
        latches: Latches,
        eventos: list[Evento],
    ) -> None:
        """E2R: consulta al sustituto y desvía de inmediato si recomienda desviar (CLAUDE.md §6, T-56).

        Registra la recomendación solo si es la primera, si cambió la acción o el reporte, o si es desviar.
        """
        rec, reporte_actual = self._consultar_agente(
            t_h=t_h,
            x_km=x_km,
            q=q,
            q_est_actual=q_est_actual,
            k_h=k_h,
            perfil=perfil,
            latches=latches,
        )
        self.t_ultima_invocacion_h = t_h
        nueva = (
            not self.recomendaciones
            or rec.accion != self.ultima_accion_recomendada
            or reporte_actual != self.ultimo_reporte_decidido
            or rec.accion == "desviar"
        )
        if not nueva:
            return
        self._agregar_recomendacion(rec)
        self.ultima_accion_recomendada = rec.accion
        self.ultimo_reporte_decidido = reporte_actual
        eventos.append(
            Evento(
                t_h=round(t_h, 6),
                tipo="recomendacion",
                detalle=f"Regla E2+ ({rec.fuente}) recomienda '{rec.accion}': {rec.justificacion}",
            )
        )
        if rec.accion == "desviar" and latches.activar_desvio(x_km):
            self.decisiones.append(
                DecisionOperador(
                    lote_id=self.lote_id,
                    t_alerta_h=round(t_h, 6),
                    t_decision_h=round(t_h, 6),
                    accion_recomendada="desviar",
                    accion_tomada="desviar",
                    actor="regla",
                    retardo_h=0.0,
                    escalado=False,
                    motivo_escalamiento=None,
                    confianza_operador=None,
                )
            )
            eventos.append(
                Evento(
                    t_h=round(t_h, 6),
                    tipo="decision",
                    detalle=f"Desvío automático por regla E2+ en X={x_km:.1f} km (valor esperado mayor en Pamplona)",
                )
            )

    def _evaluar_invocacion_e3(
        self,
        t_h: float,
        x_km: float,
        q: float,
        q_est_actual: float,
        k_h: float,
        perfil: PerfilDisrupcion,
        latches: Latches,
        eventos: list[Evento],
    ) -> None:
        """Invoca al agente IA (máximo 1 vez por hora con alerta activa y delta = 0).

        Abre un ciclo de decisión del operador / supervisor si es la primera recomendación, si
        cambió la acción recomendada o el reporte de vía respecto a la última decisión, o si la
        acción vigente (continuar, δ = 0) lleva a pérdida: VE_continuar = 0 y VE_desviar > 0
        (re-consulta, CLAUDE.md §6, t03b).
        """
        rec, reporte_actual = self._consultar_agente(
            t_h=t_h,
            x_km=x_km,
            q=q,
            q_est_actual=q_est_actual,
            k_h=k_h,
            perfil=perfil,
            latches=latches,
        )
        self.t_ultima_invocacion_h = t_h

        continuar_lleva_a_perdida = rec.valor_esperado_continuar <= 0.0 < rec.valor_esperado_desviar
        requiere_nueva_decision = (
            not self.decisiones
            or (rec.accion != self.ultima_accion_recomendada)
            or (reporte_actual != self.ultimo_reporte_decidido)
            or continuar_lleva_a_perdida
        )
        if not requiere_nueva_decision:
            return

        self._observar_recomendacion(rec.accion)
        self._agregar_recomendacion(rec)
        self.recomendacion_pendiente = rec
        self.reporte_pendiente = reporte_actual
        self.t_alerta_pendiente_h = t_h
        self.decision_pendiente = True

        eventos.append(
            Evento(
                t_h=round(t_h, 6),
                tipo="recomendacion",
                detalle=f"Agente ({rec.fuente}) recomienda '{rec.accion}': {rec.justificacion}",
            )
        )

        if self.indice_forzada < len(self.decisiones_forzadas):
            self.decision_forzada = self.decisiones_forzadas[self.indice_forzada]
        self._programar_resolucion(t_h)

        # Verificar si la decisión se resuelve en este mismo instante (retardo 0 o camión a < 10 km de Pamplona)
        self._intentar_resolver_decision_e3(t_h=t_h, x_km=x_km, latches=latches, eventos=eventos)

    def _programar_resolucion(self, t_h: float) -> None:
        """Instante de respuesta del ciclo pendiente: la decisión humana o t + mín(τ_H, 2 h)."""
        if self.decision_forzada is not None:
            self.t_resolucion_programada_h = max(t_h, float(self.decision_forzada.t_decision_h))
        else:
            self.t_resolucion_programada_h = t_h + min(self.tau_h_operador, ESCALAMIENTO_TIEMPO_MAX_H)

    def _observar_recomendacion(self, accion: Accion) -> None:
        """FIX04: si cambia la acción recomendada respecto a la rechazada, el contador se reinicia (CLAUDE.md §6)."""
        if self.accion_rechazada is not None and accion != self.accion_rechazada:
            self.accion_rechazada, self.rechazos_consecutivos = None, 0

    def _registrar_respuesta_operador(self, accion_recomendada: Accion | None, rechazo: bool) -> None:
        """Actualiza el contador de rechazos consecutivos de la misma recomendación (CLAUDE.md §6)."""
        if accion_recomendada is None or not rechazo:
            self.accion_rechazada, self.rechazos_consecutivos = None, 0
        elif self.accion_rechazada == accion_recomendada:
            self.rechazos_consecutivos += 1
        else:
            self.accion_rechazada, self.rechazos_consecutivos = accion_recomendada, 1

    def _intentar_resolver_decision_e3(
        self,
        t_h: float,
        x_km: float,
        latches: Latches,
        eventos: list[Evento],
    ) -> None:
        """Verifica si la decisión pendiente en E3 se resuelve por tiempo o por cercanía a Pamplona."""
        if (
            not self.decision_pendiente
            or self.recomendacion_pendiente is None
            or self.t_alerta_pendiente_h is None
        ):
            return

        rec = self.recomendacion_pendiente
        t_alerta = self.t_alerta_pendiente_h

        # Caso A: Decisión interactiva inyectada desde la web (POST /api/decision)
        if self.decision_forzada is not None:
            if t_h >= float(self.decision_forzada.t_decision_h) - 1e-9:
                forzada = self.decision_forzada
                numero = self.indice_forzada + 1
                if abs(float(forzada.t_alerta_h) - t_alerta) > _TOL_T_ALERTA_H:
                    raise ContratoInvalido(
                        f"La decisión interactiva {numero} tiene t_alerta_h={forzada.t_alerta_h}, pero su ciclo "
                        f"de decisión se abrió en t={t_alerta:.4f} h"
                    )
                if forzada.accion_recomendada not in (None, rec.accion):
                    raise ContratoInvalido(
                        f"La decisión interactiva {numero} no coincide con la recomendación del agente ('{rec.accion}')"
                    )
                if forzada.aceptada is not None and forzada.accion_tomada != accion_segun_respuesta(
                    rec.accion, forzada.aceptada, self.rechazo
                ):
                    raise ContratoInvalido(
                        f"La decisión interactiva {numero} ({'acepta' if forzada.aceptada else 'rechaza'} "
                        f"'{rec.accion}') debe ejecutar "
                        f"'{accion_segun_respuesta(rec.accion, forzada.aceptada, self.rechazo)}' con el modo "
                        f"de rechazo '{self.rechazo}' (CLAUDE.md §6)"
                    )
                dec = DecisionOperador(
                    lote_id=self.lote_id,
                    t_alerta_h=round(t_alerta, 6),
                    t_decision_h=round(t_h, 6),
                    accion_recomendada=rec.accion,
                    accion_tomada=self.decision_forzada.accion_tomada,
                    actor=self.decision_forzada.actor,
                    retardo_h=round(max(0.0, t_h - t_alerta), 6),
                    escalado=self.decision_forzada.escalado,
                    motivo_escalamiento=self.decision_forzada.motivo_escalamiento,
                    confianza_operador=(
                        self.decision_forzada.confianza_operador
                        if self.decision_forzada.confianza_operador is not None
                        else round(self.confianza_operador, 4)
                    ),
                    aceptada=self.decision_forzada.aceptada,
                )
                self.decision_forzada = None
                self.indice_forzada += 1
                if dec.actor == "operador":
                    # T-48: con `aceptada` el rechazo es explícito (con "statu_quo", rechazar "continuar"
                    # ejecuta "continuar"); sin ella se deduce de la acción, como antes.
                    rechazo = (
                        not dec.aceptada
                        if dec.aceptada is not None
                        else dec.accion_tomada != dec.accion_recomendada
                    )
                    self._registrar_respuesta_operador(dec.accion_recomendada, rechazo=rechazo)
                self._aplicar_decision_e3(dec, x_km=x_km, latches=latches, eventos=eventos)
            return

        # Caso B: Escalamiento por cercanía a Pamplona (< 10 km antes de llegar a Pamplona sin decisión)
        cerca_pamplona = (x_km < L_P_KM) and ((L_P_KM - x_km) <= ESCALAMIENTO_DIST_PAMPLONA_KM + 1e-7)
        tiempo_cumplido = (
            self.t_resolucion_programada_h is not None and t_h >= self.t_resolucion_programada_h - 1e-9
        )

        if not cerca_pamplona and not tiempo_cumplido:
            return

        retardo_real = max(0.0, t_h - t_alerta)

        if cerca_pamplona and (
            self.t_resolucion_programada_h is None
            or t_h < self.t_resolucion_programada_h - 1e-7
            or self.tau_h_operador > retardo_real + 1e-7
        ):
            # Escalamiento al supervisor por estar a < 10 km de Pamplona sin decisión
            dec = DecisionOperador(
                lote_id=self.lote_id,
                t_alerta_h=round(t_alerta, 6),
                t_decision_h=round(t_h, 6),
                accion_recomendada=rec.accion,
                accion_tomada=rec.accion,
                actor="supervisor",
                retardo_h=round(retardo_real, 6),
                escalado=True,
                motivo_escalamiento="a_menos_de_10km_pamplona",
                confianza_operador=round(self.confianza_operador, 4),
                aceptada=True,
            )
            self._aplicar_decision_e3(dec, x_km=x_km, latches=latches, eventos=eventos)
            return

        if self.tau_h_operador > ESCALAMIENTO_TIEMPO_MAX_H:
            # Escalamiento al supervisor tras 2 h sin respuesta del operador
            dec = DecisionOperador(
                lote_id=self.lote_id,
                t_alerta_h=round(t_alerta, 6),
                t_decision_h=round(t_h, 6),
                accion_recomendada=rec.accion,
                accion_tomada=rec.accion,
                actor="supervisor",
                retardo_h=round(retardo_real, 6),
                escalado=True,
                motivo_escalamiento="sin_respuesta_2h",
                confianza_operador=round(self.confianza_operador, 4),
                aceptada=True,
            )
            self._aplicar_decision_e3(dec, x_km=x_km, latches=latches, eventos=eventos)
            return

        # Respuesta del operador humano con probabilidad de aceptación p_acep = C_n (con la aceptación
        # logística de §5.1, p_acep = σ(logit(C_n) + β·ΔVE); con β = 0, exactamente C_n)
        ve_rec, ve_alt = (
            (rec.valor_esperado_continuar, rec.valor_esperado_desviar)
            if rec.accion == "continuar"
            else (rec.valor_esperado_desviar, rec.valor_esperado_continuar)
        )
        p_acep = self.extensiones.probabilidad_aceptacion(self.confianza_operador, ve_rec - ve_alt)
        acepta = self.u_aceptacion_operador < p_acep
        if not acepta and self.accion_rechazada == rec.accion and self.rechazos_consecutivos >= 1:
            # Segundo rechazo consecutivo de la misma recomendación: decide el supervisor (CLAUDE.md §6)
            self.accion_rechazada, self.rechazos_consecutivos = None, 0
            dec = DecisionOperador(
                lote_id=self.lote_id,
                t_alerta_h=round(t_alerta, 6),
                t_decision_h=round(t_h, 6),
                accion_recomendada=rec.accion,
                accion_tomada=rec.accion,
                actor="supervisor",
                retardo_h=round(retardo_real, 6),
                escalado=True,
                motivo_escalamiento="segundo_rechazo",
                confianza_operador=round(self.confianza_operador, 4),
                aceptada=True,
            )
            self._aplicar_decision_e3(dec, x_km=x_km, latches=latches, eventos=eventos)
            return

        accion_tomada = accion_segun_respuesta(rec.accion, acepta, self.rechazo)

        dec = DecisionOperador(
            lote_id=self.lote_id,
            t_alerta_h=round(t_alerta, 6),
            t_decision_h=round(t_h, 6),
            accion_recomendada=rec.accion,
            accion_tomada=accion_tomada,
            actor="operador",
            retardo_h=round(retardo_real, 6),
            escalado=False,
            motivo_escalamiento=None,
            confianza_operador=round(self.confianza_operador, 4),
            aceptada=acepta,
        )
        self._registrar_respuesta_operador(rec.accion, rechazo=not acepta)
        self._aplicar_decision_e3(dec, x_km=x_km, latches=latches, eventos=eventos)

    def _aplicar_decision_e3(
        self,
        dec: DecisionOperador,
        x_km: float,
        latches: Latches,
        eventos: list[Evento],
    ) -> None:
        """Registra la decisión (y escalamiento si hubo) y actualiza el latch delta."""
        self.ultimo_reporte_decidido = self.reporte_pendiente
        self.ultima_accion_recomendada = dec.accion_recomendada
        self.decision_pendiente = False
        self.t_resolucion_programada_h = None
        self.recomendacion_pendiente = None
        self.decisiones.append(dec)

        if dec.escalado:
            motivo_txt = {
                "sin_respuesta_2h": "2 h sin respuesta del operador",
                "a_menos_de_10km_pamplona": "camión a menos de 10 km de Pamplona sin decisión",
                "segundo_rechazo": "segundo rechazo del operador a la misma recomendación",
            }.get(dec.motivo_escalamiento or "", "escalamiento")
            eventos.append(
                Evento(
                    t_h=dec.t_decision_h,
                    tipo="escalamiento",
                    detalle=f"Escalamiento al supervisor ({motivo_txt}); se aplica '{dec.accion_tomada}'",
                )
            )

        eventos.append(
            Evento(
                t_h=dec.t_decision_h,
                tipo="decision",
                detalle=(
                    f"Decisión de {dec.actor}: '{dec.accion_tomada}' "
                    f"(recomendado: '{dec.accion_recomendada}', retardo: {dec.retardo_h:.2f} h)"
                ),
            )
        )

        if dec.accion_tomada == "desviar":
            latches.activar_desvio(x_km)
