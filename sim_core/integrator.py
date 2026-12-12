"""Integrador numérico RK4 de paso fijo con localización de eventos por bisección (CLAUDE.md §3.8).

Características:
- RK4 sobre el vector de estado continuo [X, Y, I, Q, E, R, W, S_E, S_R].
- Paso base dt = 0,25 h (configurable en ConfigCorrida).
- Partición exacta en discontinuidades temporales programadas (inicio/fin de disrupción,
  inicio/fin de falla de frío, resolución temporal de decisión del operador).
- Detección de cambio de signo en funciones de evento continuas y localización
  por bisección hasta |Δt| < 1e-6 h (`TOL_BISECCION_H`).
- Enclavamiento estricto (latch) de delta, phi, a_E y a_D.
"""

from __future__ import annotations

import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from sim_core.contracts import Evento, ParametrosProducto, PuntoSerie
from sim_core.disruptions import PerfilDisrupcion
from sim_core.model import (
    DIM_ESTADO,
    IDX_E,
    IDX_I,
    IDX_Q,
    IDX_R,
    IDX_S_E,
    IDX_S_R,
    IDX_W,
    IDX_X,
    IDX_Y,
    Latches,
    calcular_k,
    derivadas,
    estado_inicial,
    q_est,
    valor_rel,
)
from sim_core.params import (
    ALPHA,
    DT_H,
    ESCALAMIENTO_DIST_PAMPLONA_KM,
    I0_KG,
    L_KM,
    L_P_KM,
    Q_D,
    Q_MIN_D,
    Q_MIN_E,
    T0_H,
    TAU_U_H,
    TAU_W_H,
    TF_H,
    TOL_BISECCION_H,
    V0_KMH,
)
from sim_core.strategies import ControladorEstrategia, hay_alerta_activa

FuncionEvento = Callable[[float, Sequence[float]], float]


@dataclass
class ResultadoIntegracion:
    serie: list[PuntoSerie]
    eventos: list[Evento]
    estado_final: list[float]
    latches: Latches
    recortes_q: int = 0


# H-17 (DL-09): contador de recortes que cambian el valor más que la tolerancia (diagnóstico; no altera
# el resultado). Lo lee tests/test_recortes.py; protegido por candado para ejecución paralela (AG-H010).
TOL_RECORTE = 1e-12
_CANDADO_RECORTES = threading.Lock()
RECORTES_ACTIVOS: dict[str, int] = {"q": 0}


def paso_rk4(
    t_h: float,
    estado: Sequence[float],
    h: float,
    latches: Latches,
    producto: ParametrosProducto,
    perfil: PerfilDisrupcion,
    v0_kmh: float = V0_KMH,
    l_p_km: float = L_P_KM,
    tau_u_h: float = TAU_U_H,
    tau_w_h: float = TAU_W_H,
    contador_recortes: list[int] | None = None,
) -> list[float]:
    """Avanza el vector de estado un paso `h` mediante Runge-Kutta de 4.º orden (RK4).

    Se evalúa dentro de un subintervalo suave donde el régimen discreto (latches, c) es constante.
    Cuando `tau_termico_h > 0` (AG-H013), evalúa `k(T(t))` en cada etapa temporal del método RK4.
    """
    if h <= 0.0:
        return list(estado)

    t_eval = t_h + 0.5 * h
    c_tramo = perfil.capacidad_tramo_afectado(t_eval)
    if perfil.tau_termico_h > 0.0:
        k_h1 = calcular_k(perfil.temperatura_c(t_h), producto)
        k_h_mid = calcular_k(perfil.temperatura_c(t_eval), producto)
        k_h4 = calcular_k(perfil.temperatura_c(t_h + h), producto)
    else:
        temp_c = perfil.temperatura_c(t_eval)
        k_h1 = k_h_mid = k_h4 = calcular_k(temp_c, producto)
    # Defecto A (DL-09): el régimen de la vía (antes o después de L_P) es parte del régimen discreto del
    # subintervalo, como c y T: se fija con la X inicial y no cambia entre etapas. La tolerancia 1e-9 km
    # (~1 µm) evita re-detecciones tras el cruce de L_P biseccionado (AG-H017).
    afectado = estado[IDX_X] >= l_p_km - 1e-9

    k1 = derivadas(
        estado,
        latches,
        k_h=k_h1,
        c_tramo_afectado=c_tramo,
        v0_kmh=v0_kmh,
        l_p_km=l_p_km,
        tau_u_h=tau_u_h,
        tau_w_h=tau_w_h,
        en_tramo_afectado=afectado,
    )
    y2 = [estado[i] + 0.5 * h * k1[i] for i in range(DIM_ESTADO)]
    k2 = derivadas(
        y2,
        latches,
        k_h=k_h_mid,
        c_tramo_afectado=c_tramo,
        v0_kmh=v0_kmh,
        l_p_km=l_p_km,
        tau_u_h=tau_u_h,
        tau_w_h=tau_w_h,
        en_tramo_afectado=afectado,
    )
    y3 = [estado[i] + 0.5 * h * k2[i] for i in range(DIM_ESTADO)]
    k3 = derivadas(
        y3,
        latches,
        k_h=k_h_mid,
        c_tramo_afectado=c_tramo,
        v0_kmh=v0_kmh,
        l_p_km=l_p_km,
        tau_u_h=tau_u_h,
        tau_w_h=tau_w_h,
        en_tramo_afectado=afectado,
    )
    y4 = [estado[i] + h * k3[i] for i in range(DIM_ESTADO)]
    k4 = derivadas(
        y4,
        latches,
        k_h=k_h4,
        c_tramo_afectado=c_tramo,
        v0_kmh=v0_kmh,
        l_p_km=l_p_km,
        tau_u_h=tau_u_h,
        tau_w_h=tau_w_h,
        en_tramo_afectado=afectado,
    )

    nuevo = [estado[i] + (h / 6.0) * (k1[i] + 2.0 * k2[i] + 2.0 * k3[i] + k4[i]) for i in range(DIM_ESTADO)]

    # Garantizar no-negatividad física y conservación exacta de masa I + E + R + W = I0
    for idx in (IDX_X, IDX_Y, IDX_I, IDX_Q, IDX_E, IDX_R, IDX_W, IDX_S_E, IDX_S_R):
        if nuevo[idx] < 0.0 and nuevo[idx] > -1e-12:
            nuevo[idx] = 0.0
    q_recortada = max(0.0, min(1.0, nuevo[IDX_Q]))
    if abs(q_recortada - nuevo[IDX_Q]) > TOL_RECORTE:
        # H-17: el recorte de Q no debería actuar nunca (dQ/dt = −k·Q mantiene Q en [0, 1]); se cuenta
        # para que una prueba detecte si alguna vez oculta un error numérico.
        with _CANDADO_RECORTES:
            RECORTES_ACTIVOS["q"] += 1
        if contador_recortes is not None:
            contador_recortes[0] += 1
    nuevo[IDX_Q] = q_recortada
    return nuevo


def localizar_evento_biseccion(
    t_a: float,
    estado_a: Sequence[float],
    t_b: float,
    fn_evento: FuncionEvento,
    latches: Latches,
    producto: ParametrosProducto,
    perfil: PerfilDisrupcion,
    tol_h: float = TOL_BISECCION_H,
    v0_kmh: float = V0_KMH,
    l_p_km: float = L_P_KM,
    tau_u_h: float = TAU_U_H,
    tau_w_h: float = TAU_W_H,
    contador_recortes: list[int] | None = None,
) -> tuple[float, list[float]]:
    """Localiza el instante `t_ev` en [t_a, t_b] donde `fn_evento(t, estado)` cruza de < 0 a >= 0.

    Ejecuta bisección hasta que `|t_hi - t_lo| < tol_h` (por defecto 1e-6 h).
    """
    t_lo = float(t_a)
    t_hi = float(t_b)
    estado_hi = paso_rk4(
        t_a,
        estado_a,
        t_hi - t_a,
        latches,
        producto,
        perfil,
        v0_kmh=v0_kmh,
        l_p_km=l_p_km,
        tau_u_h=tau_u_h,
        tau_w_h=tau_w_h,
        contador_recortes=contador_recortes,
    )

    for _ in range(60):
        if (t_hi - t_lo) <= tol_h:
            break
        t_mid = 0.5 * (t_lo + t_hi)
        estado_mid = paso_rk4(
            t_a,
            estado_a,
            t_mid - t_a,
            latches,
            producto,
            perfil,
            v0_kmh=v0_kmh,
            l_p_km=l_p_km,
            tau_u_h=tau_u_h,
            tau_w_h=tau_w_h,
            contador_recortes=contador_recortes,
        )
        if fn_evento(t_mid, estado_mid) >= 0.0:
            t_hi = t_mid
            estado_hi = estado_mid
        else:
            t_lo = t_mid

    return t_hi, estado_hi


def _construir_punto_serie(
    t_h: float,
    estado: Sequence[float],
    latches: Latches,
    producto: ParametrosProducto,
    perfil: PerfilDisrupcion,
    q0: float,
    i0_kg: float = I0_KG,
    q_d: float = Q_D,
    alpha: float = ALPHA,
    v0_kmh: float = V0_KMH,
    producto_decision: ParametrosProducto | None = None,
) -> PuntoSerie:
    temp_c = perfil.temperatura_c(t_h)
    c_actual = perfil.capacidad_tramo_afectado(t_h)
    # k_h del punto = k(T) real del lote; q_est = la Q_est de decisión (CLAUDE.md §5, t34a2)
    k_h = calcular_k(temp_c, producto)
    k_decision = calcular_k(temp_c, producto_decision or producto)
    q_actual = max(0.0, min(1.0, estado[IDX_Q]))
    x_actual = estado[IDX_X]
    q_est_actual = q_est(
        q=q_actual,
        x_km=x_actual,
        k_h=k_decision,
        c_actual=c_actual,
        a_e=latches.a_e,
        v0_kmh=v0_kmh,
    )
    alerta = hay_alerta_activa(
        q_est_actual=q_est_actual,
        cierre_vial_activo=perfil.cierre_vial_activo(t_h),
        latches=latches,
        q_d=q_d,
    )
    v_rel = valor_rel(
        inventario_kg=estado[IDX_I],
        q=q_actual,
        s_e=estado[IDX_S_E],
        s_r=estado[IDX_S_R],
        delta=latches.delta,
        q0=q0,
        i0_kg=i0_kg,
        alpha=alpha,
    )
    return PuntoSerie(
        t_h=round(t_h, 6),
        x_km=round(x_actual, 6),
        y_km=round(estado[IDX_Y], 6),
        inventario_kg=round(estado[IDX_I], 6),
        entregado_kg=round(estado[IDX_E], 6),
        rescatado_kg=round(estado[IDX_R], 6),
        perdido_kg=round(estado[IDX_W], 6),
        s_e=round(estado[IDX_S_E], 6),
        s_r=round(estado[IDX_S_R], 6),
        q=round(q_actual, 6),
        q_est=round(q_est_actual, 6),
        c=round(c_actual, 6),
        temp_c=round(temp_c, 6),
        k_h=round(k_h, 6),
        delta=int(latches.delta),
        phi=int(latches.phi),
        alerta=bool(alerta),
        valor_rel=round(v_rel, 6),
    )


def _registrar_punto(serie: list[PuntoSerie], punto: PuntoSerie) -> None:
    """Inserta o actualiza el último punto si coincide en tiempo (|Δt| < 1e-7 h)."""
    if serie and abs(serie[-1].t_h - punto.t_h) < 1e-7:
        serie[-1] = punto
    else:
        serie.append(punto)


class _Integracion:
    """Estado mutable de una corrida: vector continuo, latches, eventos y serie (DL-15).

    Separa en métodos lo que antes era un único cuerpo de 380 líneas con un cierre `nonlocal`:
    eventos puntuales, detección de candidatos a bisección, ajuste de frontera y registro del punto.
    El orden de las operaciones de coma flotante es el mismo (la huella de `scripts/huella_regresion.py`
    no cambia).
    """

    def __init__(
        self,
        producto: ParametrosProducto,
        perfil: PerfilDisrupcion,
        estrategia_ctrl: ControladorEstrategia,
        q0: float,
        t0_h: float,
        i0_kg: float,
        q_d: float,
        q_min_e: float,
        q_min_d: float,
        alpha: float,
        v0_kmh: float,
        tau_u_h: float,
        tau_w_h: float,
        tol_biseccion_h: float,
        producto_decision: ParametrosProducto | None,
    ) -> None:
        self.producto = producto
        self.perfil = perfil
        self.ctrl = estrategia_ctrl
        self.q0 = q0
        self.i0_kg = i0_kg
        self.q_d = q_d
        self.q_min_e = q_min_e
        self.q_min_d = q_min_d
        self.alpha = alpha
        self.v0_kmh = v0_kmh
        self.tau_u_h = tau_u_h
        self.tau_w_h = tau_w_h
        self.tol_biseccion_h = tol_biseccion_h
        self.cinetica_decision = producto_decision or producto

        self.estado = estado_inicial(q0=q0, i0_kg=i0_kg)
        self.latches = Latches()
        self.eventos: list[Evento] = [
            Evento(t_h=round(t0_h, 6), tipo="despacho", detalle="Despacho del lote desde Cúcuta (km 0)")
        ]
        self.serie: list[PuntoSerie] = []
        self._disr_inicio_registrado = False
        self._disr_fin_registrado = False
        self._recortes_q = [0]

    # --- utilidades -------------------------------------------------------------------------------

    def _evento(self, t: float, tipo: str, detalle: str) -> None:
        self.eventos.append(Evento(t_h=round(t, 6), tipo=tipo, detalle=detalle))

    def _paso(self, t: float, estado: Sequence[float], h: float) -> list[float]:
        return paso_rk4(
            t,
            estado,
            h,
            self.latches,
            self.producto,
            self.perfil,
            v0_kmh=self.v0_kmh,
            l_p_km=L_P_KM,
            tau_u_h=self.tau_u_h,
            tau_w_h=self.tau_w_h,
            contador_recortes=self._recortes_q,
        )

    def registrar(self, t: float) -> None:
        _registrar_punto(
            self.serie,
            _construir_punto_serie(
                t,
                self.estado,
                self.latches,
                self.producto,
                self.perfil,
                q0=self.q0,
                i0_kg=self.i0_kg,
                q_d=self.q_d,
                alpha=self.alpha,
                v0_kmh=self.v0_kmh,
                producto_decision=self.cinetica_decision,
            ),
        )

    # --- eventos puntuales ------------------------------------------------------------------------

    def _eventos_disrupcion(self, t: float) -> None:
        perfil = self.perfil
        if not (perfil.tiene_disrupcion and perfil.inicio_h is not None and perfil.fin_h is not None):
            return
        frio = perfil.escenario.es_falla_frio
        if not self._disr_inicio_registrado and abs(t - perfil.inicio_h) <= 1e-6:
            self._disr_inicio_registrado = True
            self._evento(
                t,
                "inicio_falla_frio" if frio else "inicio_disrupcion",
                f"{perfil.escenario.nombre} (duración {perfil.duracion_h:.2f} h)",
            )
        if not self._disr_fin_registrado and abs(t - perfil.fin_h) <= 1e-6:
            self._disr_fin_registrado = True
            self._evento(
                t,
                "fin_falla_frio" if frio else "fin_disrupcion",
                "Condiciones operativas nominales restablecidas",
            )

    def _llegada_pamplona(self, t: float) -> None:
        """Activa a_D y, si Q < Q_min,D, el rechazo en Pamplona (sin tocar Y)."""
        if not self.latches.activar_llegada_pamplona():
            return
        q = self.estado[IDX_Q]
        self._evento(t, "llegada_pamplona", f"Llegada a Pamplona con Q={q:.3f}")
        if q < self.q_min_d and self.latches.activar_rechazo():
            self._evento(t, "rechazo", f"Rechazo en Pamplona: Q={q:.3f} < Q_min,D={self.q_min_d:.2f}")

    def procesar_eventos_puntuales(self, t: float, *, cruce_rechazo_q: bool = False) -> None:
        estado, latches = self.estado, self.latches

        # 1. Eventos exógenos de inicio / fin de disrupción o falla de frío
        self._eventos_disrupcion(t)

        # 2. Llegada a Bucaramanga (X >= L y delta == 0)
        if latches.delta == 0 and latches.a_e == 0 and estado[IDX_X] >= L_KM - 1e-7:
            estado[IDX_X] = L_KM
            if latches.activar_llegada_bucaramanga():
                q = estado[IDX_Q]
                self._evento(t, "llegada_bucaramanga", f"Llegada a Bucaramanga con Q={q:.3f}")
                if q < self.q_min_e and latches.activar_rechazo():
                    self._evento(
                        t, "rechazo", f"Rechazo en Bucaramanga: Q={q:.3f} < Q_min,E={self.q_min_e:.2f}"
                    )

        # 3. Llegada a Pamplona tras desvío (Y >= |X(t_delta) - L_P| y delta == 1)
        if latches.delta == 1 and latches.a_d == 0:
            dist_obj = latches.distancia_objetivo_desvio_km(L_P_KM)
            if estado[IDX_Y] >= dist_obj - 1e-7:
                estado[IDX_Y] = dist_obj
                self._llegada_pamplona(t)

        # 4. Rechazo en tránsito si Q cae bajo Q_min,D antes de llegar al destino (AG-H017)
        if (
            latches.a_e == 0
            and latches.a_d == 0
            and latches.phi == 0
            and (estado[IDX_Q] < self.q_min_d or (cruce_rechazo_q and estado[IDX_Q] <= self.q_min_d))
            and latches.activar_rechazo()
        ):
            self._evento(
                t,
                "rechazo",
                f"Lote perdido en tránsito: Q={estado[IDX_Q]:.3f} < Q_min,D={self.q_min_d:.2f}",
            )

        # 5. Estrategia (alerta, recomendación, decisión, escalamiento)
        temp_c = self.perfil.temperatura_c(t)
        c_actual = self.perfil.capacidad_tramo_afectado(t)
        k_h = calcular_k(temp_c, self.cinetica_decision)
        q_est_actual = q_est(
            q=estado[IDX_Q],
            x_km=estado[IDX_X],
            k_h=k_h,
            c_actual=c_actual,
            a_e=latches.a_e,
            v0_kmh=self.v0_kmh,
        )
        delta_antes = latches.delta
        self.ctrl.procesar_instante(
            t_h=t,
            x_km=estado[IDX_X],
            q=estado[IDX_Q],
            q_est_actual=q_est_actual,
            k_h=k_h,
            perfil=self.perfil,
            latches=latches,
            eventos=self.eventos,
        )
        # Si el desvío se activó exactamente en X == L_P (distancia objetivo 0), llegada inmediata
        if delta_antes == 0 and latches.delta == 1:
            dist_obj = latches.distancia_objetivo_desvio_km(L_P_KM)
            if estado[IDX_Y] >= dist_obj - 1e-7:
                self._llegada_pamplona(t)

    # --- eventos continuos (bisección) ------------------------------------------------------------

    def candidatos_evento(
        self, t: float, estado: Sequence[float], estado_prop: Sequence[float], h: float
    ) -> list[tuple[str, FuncionEvento]]:
        """Funciones de evento que cambian de signo entre `estado` y `estado_prop`."""
        latches, ctrl, v0 = self.latches, self.ctrl, self.v0_kmh
        candidatos: list[tuple[str, FuncionEvento]] = []
        en_ruta = latches.delta == 0 and latches.a_e == 0

        # (a) Cruce de X = L_P (cambio de tramo no afectado a tramo afectado)
        if en_ruta and estado[IDX_X] < L_P_KM - 1e-9 and estado_prop[IDX_X] >= L_P_KM - 1e-9:
            candidatos.append(("cruce_lp", lambda _t, y: y[IDX_X] - L_P_KM))

        # (b) Escalamiento por cercanía a Pamplona en E3 (X cruza L_P - 10 km = 70 km)
        if (
            ctrl.estrategia == "E3"
            and ctrl.decision_pendiente
            and ctrl.decision_forzada is None
            and latches.delta == 0
        ):
            x_esc = L_P_KM - ESCALAMIENTO_DIST_PAMPLONA_KM
            if estado[IDX_X] < x_esc - 1e-9 and estado_prop[IDX_X] >= x_esc - 1e-9:
                candidatos.append(("escalamiento_10km", lambda _t, y, xe=x_esc: y[IDX_X] - xe))

        # (c) Llegada a Bucaramanga (X cruza L = 200 km)
        if en_ruta and estado[IDX_X] < L_KM - 1e-9 and estado_prop[IDX_X] >= L_KM - 1e-9:
            candidatos.append(("llegada_bga", lambda _t, y: y[IDX_X] - L_KM))

        # (d) Llegada a Pamplona tras desvío (Y cruza |X(t_delta) - L_P|)
        if latches.delta == 1 and latches.a_d == 0:
            dist_obj = latches.distancia_objetivo_desvio_km(L_P_KM)
            if estado[IDX_Y] < dist_obj - 1e-9 and estado_prop[IDX_Y] >= dist_obj - 1e-9:
                candidatos.append(("llegada_pam", lambda _t, y, d=dist_obj: y[IDX_Y] - d))

        # (e) Caída de calidad Q bajo Q_min,D en tránsito (phi: 0 -> 1)
        q_min_d = self.q_min_d
        if (
            latches.a_e == 0
            and latches.a_d == 0
            and latches.phi == 0
            # CL-03: un lote que parte justo en Q_min,D (Q0 = 0,50 en pollo) cae por debajo en t = 0⁺; con «>»
            # se rechazaba un paso tarde y el instante dependía de dt (§3.2 «en cualquier momento», §3.8)
            and estado[IDX_Q] >= q_min_d
            and estado_prop[IDX_Q] <= q_min_d
        ):
            candidatos.append(("rechazo_q", lambda _t, y: q_min_d - y[IDX_Q]))

        # (f) Activación continua de alerta (Q_est cruza Q_d hacia abajo)
        if en_ruta and latches.phi == 0 and not ctrl.alerta_registrada:
            t_mid = t + 0.5 * h
            c_mid = self.perfil.capacidad_tramo_afectado(t_mid)
            q_d = self.q_d
            if self.perfil.tau_termico_h > 0.0:
                k_a = calcular_k(self.perfil.temperatura_c(t), self.cinetica_decision)
                k_b = calcular_k(self.perfil.temperatura_c(t + h), self.cinetica_decision)
                q_est_a = q_est(estado[IDX_Q], estado[IDX_X], k_a, c_mid, latches.a_e, v0_kmh=v0)
                q_est_b = q_est(estado_prop[IDX_Q], estado_prop[IDX_X], k_b, c_mid, latches.a_e, v0_kmh=v0)
                if q_est_a >= q_d and q_est_b < q_d:
                    candidatos.append(
                        (
                            "alerta_q_est",
                            lambda _t, y, cm=c_mid: (
                                q_d
                                - q_est(
                                    y[IDX_Q],
                                    y[IDX_X],
                                    calcular_k(self.perfil.temperatura_c(_t), self.cinetica_decision),
                                    cm,
                                    latches.a_e,
                                    v0_kmh=v0,
                                )
                            ),
                        )
                    )
            else:
                k_mid = calcular_k(self.perfil.temperatura_c(t_mid), self.cinetica_decision)
                q_est_a = q_est(estado[IDX_Q], estado[IDX_X], k_mid, c_mid, latches.a_e, v0_kmh=v0)
                q_est_b = q_est(estado_prop[IDX_Q], estado_prop[IDX_X], k_mid, c_mid, latches.a_e, v0_kmh=v0)
                if q_est_a >= q_d and q_est_b < q_d:
                    candidatos.append(
                        (
                            "alerta_q_est",
                            lambda _t, y, km=k_mid, cm=c_mid: (
                                q_d - q_est(y[IDX_Q], y[IDX_X], km, cm, latches.a_e, v0_kmh=v0)
                            ),
                        )
                    )
        return candidatos

    def ajustar_frontera(self, nombre: str, estado: list[float]) -> None:
        """Fija la coordenada exacta del evento para que no se vuelva a detectar."""
        if nombre == "cruce_lp":
            estado[IDX_X] = max(estado[IDX_X], L_P_KM)
        elif nombre == "escalamiento_10km":
            estado[IDX_X] = max(estado[IDX_X], L_P_KM - ESCALAMIENTO_DIST_PAMPLONA_KM)
        elif nombre == "llegada_bga":
            estado[IDX_X] = L_KM
        elif nombre == "llegada_pam":
            estado[IDX_Y] = self.latches.distancia_objetivo_desvio_km(L_P_KM)
        elif nombre == "rechazo_q":
            estado[IDX_Q] = min(estado[IDX_Q], self.q_min_d)

    def primer_evento(
        self,
        t_a: float,
        t_b: float,
        estado_prop: list[float],
        candidatos: list[tuple[str, FuncionEvento]],
    ) -> tuple[float, list[float], str]:
        """Localiza por bisección cada candidato y devuelve el que ocurre primero."""
        t_primero, estado_primero, nombre_primero = t_b, estado_prop, ""
        for nombre_ev, fn_ev in candidatos:
            t_ev, est_ev = localizar_evento_biseccion(
                t_a=t_a,
                estado_a=self.estado,
                t_b=t_b,
                fn_evento=fn_ev,
                latches=self.latches,
                producto=self.producto,
                perfil=self.perfil,
                tol_h=self.tol_biseccion_h,
                v0_kmh=self.v0_kmh,
                l_p_km=L_P_KM,
                tau_u_h=self.tau_u_h,
                tau_w_h=self.tau_w_h,
                contador_recortes=self._recortes_q,
            )
            if t_ev < t_primero or not nombre_primero:
                t_primero, estado_primero, nombre_primero = t_ev, est_ev, nombre_ev
        return t_primero, estado_primero, nombre_primero

    # --- bucle principal --------------------------------------------------------------------------

    def correr(self, t0_h: float, tf_h: float, dt_h: float) -> ResultadoIntegracion:
        # Evaluar condición inicial en t = t0_h
        self.procesar_eventos_puntuales(t0_h)
        self.registrar(t0_h)

        # Malla base de pasos fijos dt_h
        n_pasos = round((tf_h - t0_h) / dt_h)
        malla_base = [min(tf_h, t0_h + i * dt_h) for i in range(1, n_pasos + 1)]
        if not malla_base or abs(malla_base[-1] - tf_h) > 1e-9:
            malla_base.append(tf_h)

        t_actual = t0_h
        for t_grid in malla_base:
            while t_actual < t_grid - 1e-12:
                # Próxima discontinuidad temporal programada dentro de (t_actual, t_grid]
                t_destino = t_grid
                tiempos_prog = self.perfil.instantes_discontinuidad(tf_h) + self.ctrl.instantes_programados(
                    tf_h
                )
                for t_p in tiempos_prog:
                    if t_actual + 1e-11 < t_p < t_destino - 1e-11:
                        t_destino = t_p

                h = t_destino - t_actual
                estado_prop = self._paso(t_actual, self.estado, h)
                candidatos = self.candidatos_evento(t_actual, self.estado, estado_prop, h)
                nombre = ""
                if candidatos:
                    t_ev, estado_ev, nombre = self.primer_evento(t_actual, t_destino, estado_prop, candidatos)
                    self.ajustar_frontera(nombre, estado_ev)
                    t_actual = max(t_actual + 1e-9, t_ev)
                    self.estado = estado_ev
                else:
                    t_actual = t_destino
                    self.estado = estado_prop
                self.procesar_eventos_puntuales(t_actual, cruce_rechazo_q=(nombre == "rechazo_q"))
                self.registrar(t_actual)

        self._evento(tf_h, "fin_simulacion", "Fin del horizonte de simulación")
        return ResultadoIntegracion(
            serie=self.serie,
            eventos=self.eventos,
            estado_final=self.estado,
            latches=self.latches,
            recortes_q=self._recortes_q[0],
        )


def integrar_corrida(
    producto: ParametrosProducto,
    perfil: PerfilDisrupcion,
    estrategia_ctrl: ControladorEstrategia,
    q0: float,
    dt_h: float = DT_H,
    tf_h: float = TF_H,
    t0_h: float = T0_H,
    i0_kg: float = I0_KG,
    q_d: float = Q_D,
    q_min_e: float = Q_MIN_E,
    q_min_d: float = Q_MIN_D,
    alpha: float = ALPHA,
    v0_kmh: float = V0_KMH,
    tau_u_h: float = TAU_U_H,
    tau_w_h: float = TAU_W_H,
    tol_biseccion_h: float = TOL_BISECCION_H,
    producto_decision: ParametrosProducto | None = None,
) -> ResultadoIntegracion:
    """Ejecuta la integración híbrida RK4 + eventos por bisección en [t0_h, tf_h].

    `producto` fija la dinámica real del lote (ecuaciones (1)–(2)); `producto_decision`, la
    cinética con la que la estrategia proyecta `Q_est`, la alerta y `EstadoAgente.k_h`
    (CLAUDE.md §5, t34a2). Si es None, ambas coinciden.
    """
    if dt_h <= 0.0 or tf_h <= t0_h:
        raise ValueError("Se requiere dt_h > 0 y tf_h > t0_h")
    return _Integracion(
        producto,
        perfil,
        estrategia_ctrl,
        q0=q0,
        t0_h=t0_h,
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
    ).correr(t0_h, tf_h, dt_h)
