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


# H-17 (DL-09): contador de recortes que cambian el valor más que la tolerancia (diagnóstico; no altera
# el resultado). Lo lee tests/test_recortes.py.
TOL_RECORTE = 1e-12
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
) -> list[float]:
    """Avanza el vector de estado un paso `h` mediante Runge-Kutta de 4.º orden (RK4).

    Se evalúa dentro de un subintervalo suave donde el régimen discreto (latches, c, T) es constante.
    """
    if h <= 0.0:
        return list(estado)

    # Evaluamos temperatura y capacidad en el punto medio del subintervalo suave
    t_eval = t_h + 0.5 * h
    temp_c = perfil.temperatura_c(t_eval)
    c_tramo = perfil.capacidad_tramo_afectado(t_eval)
    k_h = calcular_k(temp_c, producto)
    # Defecto A (DL-09): el régimen de la vía (antes o después de L_P) es parte del régimen discreto del
    # subintervalo, como c y T: se fija con la X inicial y no cambia entre etapas. El cruce de L_P es un
    # evento que parte el paso (bisección), así que ninguna etapa lo atraviesa con c < 1.
    afectado = estado[IDX_X] >= l_p_km - 1e-9

    k1 = derivadas(
        estado,
        latches,
        k_h=k_h,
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
        k_h=k_h,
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
        k_h=k_h,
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
        k_h=k_h,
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
        RECORTES_ACTIVOS["q"] += 1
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
    cinetica_decision = producto_decision or producto
    if dt_h <= 0.0 or tf_h <= t0_h:
        raise ValueError("Se requiere dt_h > 0 y tf_h > t0_h")

    estado = estado_inicial(q0=q0, i0_kg=i0_kg)
    latches = Latches()
    eventos: list[Evento] = [
        Evento(t_h=round(t0_h, 6), tipo="despacho", detalle="Despacho del lote desde Cúcuta (km 0)")
    ]
    serie: list[PuntoSerie] = []

    disr_inicio_registrado = False
    disr_fin_registrado = False

    def procesar_eventos_puntuales(t_actual: float) -> None:
        nonlocal disr_inicio_registrado, disr_fin_registrado

        # 1. Eventos exógenos de inicio / fin de disrupción o falla de frío
        if perfil.tiene_disrupcion and perfil.inicio_h is not None and perfil.fin_h is not None:
            if not disr_inicio_registrado and abs(t_actual - perfil.inicio_h) <= 1e-6:
                disr_inicio_registrado = True
                tipo_ini = "inicio_falla_frio" if perfil.escenario.es_falla_frio else "inicio_disrupcion"
                eventos.append(
                    Evento(
                        t_h=round(t_actual, 6),
                        tipo=tipo_ini,
                        detalle=f"{perfil.escenario.nombre} (duración {perfil.duracion_h:.2f} h)",
                    )
                )
            if not disr_fin_registrado and abs(t_actual - perfil.fin_h) <= 1e-6:
                disr_fin_registrado = True
                tipo_fin = "fin_falla_frio" if perfil.escenario.es_falla_frio else "fin_disrupcion"
                eventos.append(
                    Evento(
                        t_h=round(t_actual, 6),
                        tipo=tipo_fin,
                        detalle="Condiciones operativas nominales restablecidas",
                    )
                )

        # 2. Llegada a Bucaramanga (X >= L y delta == 0)
        if latches.delta == 0 and latches.a_e == 0 and estado[IDX_X] >= L_KM - 1e-7:
            estado[IDX_X] = L_KM
            if latches.activar_llegada_bucaramanga():
                eventos.append(
                    Evento(
                        t_h=round(t_actual, 6),
                        tipo="llegada_bucaramanga",
                        detalle=f"Llegada a Bucaramanga con Q={estado[IDX_Q]:.3f}",
                    )
                )
                if estado[IDX_Q] < q_min_e and latches.activar_rechazo():
                    eventos.append(
                        Evento(
                            t_h=round(t_actual, 6),
                            tipo="rechazo",
                            detalle=(
                                f"Rechazo en Bucaramanga: Q={estado[IDX_Q]:.3f} < Q_min,E={q_min_e:.2f}"
                            ),
                        )
                    )

        # 3. Llegada a Pamplona tras desvío (Y >= |X(t_delta) - L_P| y delta == 1)
        if latches.delta == 1 and latches.a_d == 0:
            dist_obj = latches.distancia_objetivo_desvio_km(L_P_KM)
            if estado[IDX_Y] >= dist_obj - 1e-7:
                estado[IDX_Y] = dist_obj
                if latches.activar_llegada_pamplona():
                    eventos.append(
                        Evento(
                            t_h=round(t_actual, 6),
                            tipo="llegada_pamplona",
                            detalle=f"Llegada a Pamplona con Q={estado[IDX_Q]:.3f}",
                        )
                    )
                    if estado[IDX_Q] < q_min_d and latches.activar_rechazo():
                        eventos.append(
                            Evento(
                                t_h=round(t_actual, 6),
                                tipo="rechazo",
                                detalle=(
                                    f"Rechazo en Pamplona: Q={estado[IDX_Q]:.3f} < Q_min,D={q_min_d:.2f}"
                                ),
                            )
                        )

        # 4. Rechazo en tránsito si Q cae bajo Q_min,D antes de llegar al destino
        if (
            latches.a_e == 0
            and latches.a_d == 0
            and latches.phi == 0
            and estado[IDX_Q] < q_min_d + 1e-9
            and estado[IDX_Q] <= q_min_d
            and latches.activar_rechazo()
        ):
            eventos.append(
                Evento(
                    t_h=round(t_actual, 6),
                    tipo="rechazo",
                    detalle=f"Lote perdido en tránsito: Q={estado[IDX_Q]:.3f} < Q_min,D={q_min_d:.2f}",
                )
            )

        # 5. Estrategia (alerta, recomendación, decisión, escalamiento)
        temp_c = perfil.temperatura_c(t_actual)
        c_actual = perfil.capacidad_tramo_afectado(t_actual)
        k_h = calcular_k(temp_c, cinetica_decision)
        q_est_actual = q_est(
            q=estado[IDX_Q],
            x_km=estado[IDX_X],
            k_h=k_h,
            c_actual=c_actual,
            a_e=latches.a_e,
            v0_kmh=v0_kmh,
        )
        delta_antes = latches.delta
        estrategia_ctrl.procesar_instante(
            t_h=t_actual,
            x_km=estado[IDX_X],
            q=estado[IDX_Q],
            q_est_actual=q_est_actual,
            k_h=k_h,
            perfil=perfil,
            latches=latches,
            eventos=eventos,
        )
        # Si el desvío se activó exactamente en X == L_P (distancia objetivo 0), verificar llegada inmediata
        if delta_antes == 0 and latches.delta == 1:
            dist_obj = latches.distancia_objetivo_desvio_km(L_P_KM)
            if estado[IDX_Y] >= dist_obj - 1e-7 and latches.activar_llegada_pamplona():
                eventos.append(
                    Evento(
                        t_h=round(t_actual, 6),
                        tipo="llegada_pamplona",
                        detalle=f"Llegada a Pamplona con Q={estado[IDX_Q]:.3f}",
                    )
                )
                if estado[IDX_Q] < q_min_d and latches.activar_rechazo():
                    eventos.append(
                        Evento(
                            t_h=round(t_actual, 6),
                            tipo="rechazo",
                            detalle=f"Rechazo en Pamplona: Q={estado[IDX_Q]:.3f} < Q_min,D={q_min_d:.2f}",
                        )
                    )

    # Evaluar condición inicial en t = t0_h
    procesar_eventos_puntuales(t0_h)
    _registrar_punto(
        serie,
        _construir_punto_serie(
            t0_h,
            estado,
            latches,
            producto,
            perfil,
            q0=q0,
            i0_kg=i0_kg,
            q_d=q_d,
            alpha=alpha,
            v0_kmh=v0_kmh,
            producto_decision=cinetica_decision,
        ),
    )

    # Malla base de pasos fijos dt_h
    n_pasos = round((tf_h - t0_h) / dt_h)
    malla_base = [min(tf_h, t0_h + i * dt_h) for i in range(1, n_pasos + 1)]
    if not malla_base or abs(malla_base[-1] - tf_h) > 1e-9:
        malla_base.append(tf_h)

    t_actual = t0_h

    for t_grid in malla_base:
        while t_actual < t_grid - 1e-12:
            # Buscar la próxima discontinuidad temporal programada dentro de (t_actual, t_grid]
            t_destino = t_grid
            tiempos_prog = perfil.instantes_discontinuidad(tf_h) + estrategia_ctrl.instantes_programados(tf_h)
            for t_p in tiempos_prog:
                if t_actual + 1e-11 < t_p < t_destino - 1e-11:
                    t_destino = t_p

            h = t_destino - t_actual
            estado_prop = paso_rk4(
                t_actual,
                estado,
                h,
                latches,
                producto,
                perfil,
                v0_kmh=v0_kmh,
                l_p_km=L_P_KM,
                tau_u_h=tau_u_h,
                tau_w_h=tau_w_h,
            )

            # Detectar si alguna función de evento continua cambió de signo en [t_actual, t_destino]
            candidatos_biseccion: list[tuple[str, FuncionEvento]] = []

            # (a) Cruce de X = L_P (cambio de tramo no afectado a tramo afectado)
            if (
                latches.delta == 0
                and latches.a_e == 0
                and estado[IDX_X] < L_P_KM - 1e-9
                and estado_prop[IDX_X] >= L_P_KM - 1e-9
            ):
                candidatos_biseccion.append(("cruce_lp", lambda _t, y: y[IDX_X] - L_P_KM))

            # (b) Escalamiento por cercanía a Pamplona en E3 (X cruza L_P - 10 km = 70 km)
            if (
                estrategia_ctrl.estrategia == "E3"
                and estrategia_ctrl.decision_pendiente
                and estrategia_ctrl.decision_forzada is None
                and latches.delta == 0
            ):
                x_esc = L_P_KM - ESCALAMIENTO_DIST_PAMPLONA_KM
                if estado[IDX_X] < x_esc - 1e-9 and estado_prop[IDX_X] >= x_esc - 1e-9:
                    candidatos_biseccion.append(("escalamiento_10km", lambda _t, y, xe=x_esc: y[IDX_X] - xe))

            # (c) Llegada a Bucaramanga (X cruza L = 200 km)
            if (
                latches.delta == 0
                and latches.a_e == 0
                and estado[IDX_X] < L_KM - 1e-9
                and estado_prop[IDX_X] >= L_KM - 1e-9
            ):
                candidatos_biseccion.append(("llegada_bga", lambda _t, y: y[IDX_X] - L_KM))

            # (d) Llegada a Pamplona tras desvío (Y cruza |X(t_delta) - L_P|)
            if latches.delta == 1 and latches.a_d == 0:
                dist_obj = latches.distancia_objetivo_desvio_km(L_P_KM)
                if estado[IDX_Y] < dist_obj - 1e-9 and estado_prop[IDX_Y] >= dist_obj - 1e-9:
                    candidatos_biseccion.append(("llegada_pam", lambda _t, y, d=dist_obj: y[IDX_Y] - d))

            # (e) Caída de calidad Q bajo Q_min,D en tránsito (phi: 0 -> 1)
            if (
                latches.a_e == 0
                and latches.a_d == 0
                and latches.phi == 0
                and estado[IDX_Q] > q_min_d + 1e-12
                and estado_prop[IDX_Q] <= q_min_d
            ):
                candidatos_biseccion.append(("rechazo_q", lambda _t, y: q_min_d - y[IDX_Q]))

            # (f) Activación continua de alerta (Q_est cruza Q_d hacia abajo)
            if (
                latches.delta == 0
                and latches.a_e == 0
                and latches.phi == 0
                and not estrategia_ctrl.alerta_registrada
            ):
                t_mid = t_actual + 0.5 * h
                k_mid = calcular_k(perfil.temperatura_c(t_mid), cinetica_decision)
                c_mid = perfil.capacidad_tramo_afectado(t_mid)
                q_est_a = q_est(estado[IDX_Q], estado[IDX_X], k_mid, c_mid, latches.a_e, v0_kmh=v0_kmh)
                q_est_b = q_est(
                    estado_prop[IDX_Q], estado_prop[IDX_X], k_mid, c_mid, latches.a_e, v0_kmh=v0_kmh
                )
                if q_est_a >= q_d and q_est_b < q_d:
                    candidatos_biseccion.append(
                        (
                            "alerta_q_est",
                            lambda _t, y, km=k_mid, cm=c_mid: (
                                q_d - q_est(y[IDX_Q], y[IDX_X], km, cm, latches.a_e, v0_kmh=v0_kmh)
                            ),
                        )
                    )

            if candidatos_biseccion:
                # Localizar por bisección el evento que ocurre primero dentro del paso
                t_primero = t_destino
                estado_primero = estado_prop
                nombre_primero = ""
                for nombre_ev, fn_ev in candidatos_biseccion:
                    t_ev, est_ev = localizar_evento_biseccion(
                        t_a=t_actual,
                        estado_a=estado,
                        t_b=t_destino,
                        fn_evento=fn_ev,
                        latches=latches,
                        producto=producto,
                        perfil=perfil,
                        tol_h=tol_biseccion_h,
                        v0_kmh=v0_kmh,
                        l_p_km=L_P_KM,
                        tau_u_h=tau_u_h,
                        tau_w_h=tau_w_h,
                    )
                    if t_ev < t_primero or not nombre_primero:
                        t_primero = t_ev
                        estado_primero = est_ev
                        nombre_primero = nombre_ev

                # Ajustar coordenada exacta en la frontera del evento para evitar re-detección
                if nombre_primero == "cruce_lp":
                    estado_primero[IDX_X] = max(estado_primero[IDX_X], L_P_KM)
                elif nombre_primero == "escalamiento_10km":
                    estado_primero[IDX_X] = max(estado_primero[IDX_X], L_P_KM - ESCALAMIENTO_DIST_PAMPLONA_KM)
                elif nombre_primero == "llegada_bga":
                    estado_primero[IDX_X] = L_KM
                elif nombre_primero == "llegada_pam":
                    estado_primero[IDX_Y] = latches.distancia_objetivo_desvio_km(L_P_KM)
                elif nombre_primero == "rechazo_q":
                    estado_primero[IDX_Q] = min(estado_primero[IDX_Q], q_min_d)

                t_actual = max(t_actual + 1e-9, t_primero)
                estado = estado_primero
                procesar_eventos_puntuales(t_actual)
                _registrar_punto(
                    serie,
                    _construir_punto_serie(
                        t_actual,
                        estado,
                        latches,
                        producto,
                        perfil,
                        q0=q0,
                        i0_kg=i0_kg,
                        q_d=q_d,
                        alpha=alpha,
                        v0_kmh=v0_kmh,
                        producto_decision=cinetica_decision,
                    ),
                )
            else:
                t_actual = t_destino
                estado = estado_prop
                procesar_eventos_puntuales(t_actual)
                _registrar_punto(
                    serie,
                    _construir_punto_serie(
                        t_actual,
                        estado,
                        latches,
                        producto,
                        perfil,
                        q0=q0,
                        i0_kg=i0_kg,
                        q_d=q_d,
                        alpha=alpha,
                        v0_kmh=v0_kmh,
                        producto_decision=cinetica_decision,
                    ),
                )

    eventos.append(
        Evento(t_h=round(tf_h, 6), tipo="fin_simulacion", detalle="Fin del horizonte de simulación")
    )
    return ResultadoIntegracion(
        serie=serie,
        eventos=eventos,
        estado_final=estado,
        latches=latches,
    )
