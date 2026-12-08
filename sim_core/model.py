"""Ecuaciones diferenciales y algebraicas del modelo continuo (CLAUDE.md §3).

Contiene:
- Vector de estado continuo: [X, Y, I, Q, E, R, W, S_E, S_R]
- Ecuación (1): cinética de degradación de primer orden dQ/dt = -k(T)*Q
- Ecuación (2): ley de Arrhenius k(T) con conversión obligatoria °C -> K
- Ecuaciones (3)–(6): balance de inventario y flujos de entrega, rescate y descarte
- Ecuación (7'): calidad estimada al arribo Q_est(t) con ramas explícitas sin división por cero
- Variante Q_est_rep: calidad estimada integrando el reporte de duración de disrupción (E3)
- Ecuación (8): integrando de resiliencia valor_rel = P(t)/P0
- Ecuaciones (9)–(10): cinemática del vehículo en ruta principal X y desvío Y
- Ecuación (11): co-flujos de calidad S_E y S_R
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from sim_core.contracts import ParametrosProducto, ReporteVia
from sim_core.params import (
    ALPHA,
    C_EPS,
    I0_KG,
    L_KM,
    L_P_KM,
    Q_MIN_D,
    Q_MIN_E,
    R_G_J_MOL_K,
    T_REF_K,
    TAU_U_H,
    TAU_W_H,
    V0_KMH,
    celsius_a_kelvin,
)

# Índices del vector de estado continuo [X, Y, I, Q, E, R, W, S_E, S_R]
IDX_X: int = 0
IDX_Y: int = 1
IDX_I: int = 2
IDX_Q: int = 3
IDX_E: int = 4
IDX_R: int = 5
IDX_W: int = 6
IDX_S_E: int = 7
IDX_S_R: int = 8
DIM_ESTADO: int = 9


@dataclass
class Latches:
    """Variables discretas enclavadas (latch): una vez pasan a 1 nunca regresan a 0 (CLAUDE.md §3.2, §3.3)."""

    delta: int = 0  # Decisión de desvío a Pamplona {0, 1}
    phi: int = 0  # Lote rechazado / perdido {0, 1}
    a_e: int = 0  # Llegada a Bucaramanga {0, 1}
    a_d: int = 0  # Llegada a Pamplona {0, 1}
    x_desvio_km: float = 0.0  # Posición X(t_delta) congelada al activar delta = 1

    def copiar(self) -> Latches:
        return Latches(
            delta=self.delta,
            phi=self.phi,
            a_e=self.a_e,
            a_d=self.a_d,
            x_desvio_km=self.x_desvio_km,
        )

    def activar_desvio(self, x_actual_km: float) -> bool:
        """Enclava delta <- 1 y congela X(t_delta). Devuelve True si cambió de 0 a 1."""
        if self.delta == 1:
            return False
        self.delta = 1
        self.x_desvio_km = float(x_actual_km)
        return True

    def activar_rechazo(self) -> bool:
        """Enclava phi <- 1. Devuelve True si cambió de 0 a 1."""
        if self.phi == 1:
            return False
        self.phi = 1
        return True

    def activar_llegada_bucaramanga(self) -> bool:
        """Enclava a_E <- 1 (solo si delta == 0). Devuelve True si cambió de 0 a 1."""
        if self.a_e == 1 or self.delta == 1:
            return False
        self.a_e = 1
        return True

    def activar_llegada_pamplona(self) -> bool:
        """Enclava a_D <- 1 (solo si delta == 1). Devuelve True si cambió de 0 a 1."""
        if self.a_d == 1 or self.delta == 0:
            return False
        self.a_d = 1
        return True

    def distancia_objetivo_desvio_km(self, l_p_km: float = L_P_KM) -> float:
        """Distancia |X(t_delta) - L_P| que debe recorrer Y(t) para llegar a Pamplona."""
        return abs(self.x_desvio_km - l_p_km)


def estado_inicial(q0: float, i0_kg: float = I0_KG) -> list[float]:
    """Construye el vector de estado inicial [X, Y, I, Q, E, R, W, S_E, S_R] en t = 0."""
    return [0.0, 0.0, float(i0_kg), float(q0), 0.0, 0.0, 0.0, 0.0, 0.0]


# --------------------------------------------------------------------------------------
# Ecuación (2): Arrhenius y vida útil
# --------------------------------------------------------------------------------------


def k_arrhenius_kelvin(
    temp_k: float,
    k_ref_h: float,
    ea_kj_mol: float,
    t_ref_k: float = T_REF_K,
    r_g_j_mol_k: float = R_G_J_MOL_K,
) -> float:
    """Evalúa k(T) de la ecuación (2) exigiendo temperatura ya convertida a Kelvin.

    Lanza ValueError si temp_k < 150 K para impedir el uso accidental de grados Celsius.
    """
    if temp_k < 150.0:
        raise ValueError(
            f"k_arrhenius_kelvin requiere temperatura en Kelvin (>= 150 K); se recibió {temp_k}. "
            "Convierta °C -> K con celsius_a_kelvin() antes de evaluar Arrhenius."
        )
    if k_ref_h < 0.0:
        raise ValueError(f"k_ref_h debe ser >= 0, recibido: {k_ref_h}")
    ea_j_mol = float(ea_kj_mol) * 1000.0
    exponente = (ea_j_mol / r_g_j_mol_k) * ((1.0 / t_ref_k) - (1.0 / float(temp_k)))
    return float(k_ref_h) * math.exp(exponente)


def k_arrhenius(
    temp_c: float,
    k_ref_h: float,
    ea_kj_mol: float,
    t_ref_k: float = T_REF_K,
    r_g_j_mol_k: float = R_G_J_MOL_K,
) -> float:
    """Evalúa k(T) en h^-1 a partir de T en °C, convirtiendo siempre °C -> K primero (ecuación 2)."""
    temp_k = celsius_a_kelvin(temp_c)
    return k_arrhenius_kelvin(
        temp_k=temp_k,
        k_ref_h=k_ref_h,
        ea_kj_mol=ea_kj_mol,
        t_ref_k=t_ref_k,
        r_g_j_mol_k=r_g_j_mol_k,
    )


def calcular_k(temp_c: float, producto: ParametrosProducto) -> float:
    """Calcula la tasa de degradación k(T) en h^-1 para un producto a temperatura temp_c (°C)."""
    return k_arrhenius(
        temp_c=temp_c,
        k_ref_h=producto.k_ref_h,
        ea_kj_mol=producto.ea_kj_mol,
    )


def vida_util_horas(temp_c: float, producto: ParametrosProducto, q_umbral: float = 0.5) -> float:
    """Tiempo (h) hasta que Q cae a q_umbral (por defecto 50 %) a temperatura constante temp_c."""
    if not (0.0 < q_umbral < 1.0):
        raise ValueError("q_umbral debe estar en (0, 1)")
    k = calcular_k(temp_c, producto)
    return -math.log(q_umbral) / k


# --------------------------------------------------------------------------------------
# Ecuación (7') y variante con reporte de vía (CLAUDE.md §3.5)
# --------------------------------------------------------------------------------------


def tau_restante_miope(
    x_km: float,
    c_actual: float,
    a_e: int = 0,
    l_km: float = L_KM,
    l_p_km: float = L_P_KM,
    v0_kmh: float = V0_KMH,
    c_eps: float = C_EPS,
) -> float:
    """Calcula tau_rem(t) de la ecuación (7') con ramas explícitas sin división por cero.

    Devuelve +inf cuando d_post > 0 y c_actual <= C_EPS.
    """
    d_pre = max(l_p_km - x_km, 0.0)
    d_post = max(l_km - max(x_km, l_p_km), 0.0)

    if a_e == 1 or x_km >= l_km:
        return 0.0
    if d_post == 0.0:
        return d_pre / v0_kmh
    if c_actual <= c_eps:
        return math.inf
    return (d_pre / v0_kmh) + (d_post / (v0_kmh * c_actual))


def q_est(
    q: float,
    x_km: float,
    k_h: float,
    c_actual: float,
    a_e: int = 0,
    l_km: float = L_KM,
    l_p_km: float = L_P_KM,
    v0_kmh: float = V0_KMH,
    c_eps: float = C_EPS,
) -> float:
    """Ecuación (7') corregida: calidad estimada al arribo a Bucaramanga (visión miope de E2).

    Forma obligatoria de CLAUDE.md §3.5:
      d_pre  = max(L_P - X, 0)
      d_post = max(L - max(X, L_P), 0)
      si a_E = 1 o X >= L:         tau_rem = 0
      si no, si d_post = 0:        tau_rem = d_pre / v0
      si no, si c(t) <= C_EPS:     tau_rem = +inf -> Q_est = 0 (sin dividir por c)
      si no:                       tau_rem = d_pre / v0 + d_post / (v0 * c(t))
      Q_est = Q * exp(-k(T) * tau_rem)
    """
    q_clamped = max(0.0, min(1.0, float(q)))
    if q_clamped == 0.0:
        return 0.0
    tau_rem = tau_restante_miope(
        x_km=x_km,
        c_actual=c_actual,
        a_e=a_e,
        l_km=l_km,
        l_p_km=l_p_km,
        v0_kmh=v0_kmh,
        c_eps=c_eps,
    )
    if math.isinf(tau_rem):
        return 0.0
    if tau_rem <= 0.0 or k_h <= 0.0:
        return q_clamped
    val = q_clamped * math.exp(-float(k_h) * tau_rem)
    return max(0.0, min(1.0, val))


def tau_restante_con_reporte(
    t_h: float,
    x_km: float,
    c_actual: float,
    reporte_via: ReporteVia | None,
    a_e: int = 0,
    l_km: float = L_KM,
    l_p_km: float = L_P_KM,
    v0_kmh: float = V0_KMH,
    c_eps: float = C_EPS,
) -> float | None:
    """Calcula tau_rem_rep integrando el avance con c(t) hasta t_hat_fin y c = 1 después (CLAUDE.md §3.5).

    Devuelve None si no hay reporte de vía activo.
    """
    if reporte_via is None or reporte_via.t_inicio_h is None or reporte_via.duracion_estimada_h is None:
        return None

    if a_e == 1 or x_km >= l_km:
        return 0.0

    d_pre = max(l_p_km - x_km, 0.0)
    d_post = max(l_km - max(x_km, l_p_km), 0.0)
    t_pre = d_pre / v0_kmh

    if d_post == 0.0:
        return t_pre

    t_fin_est = float(reporte_via.t_inicio_h) + max(0.0, float(reporte_via.duracion_estimada_h))
    t_llegada_tramo = float(t_h) + t_pre
    espera_restante_disr = max(t_fin_est - t_llegada_tramo, 0.0)

    c_rep = (
        float(reporte_via.capacidad_reportada)
        if reporte_via.capacidad_reportada is not None
        else float(c_actual)
    )

    if c_rep <= c_eps:
        # Caso bloqueo total (c = 0): espera hasta t_hat_fin y luego avanza a velocidad v0
        return t_pre + espera_restante_disr + (d_post / v0_kmh)

    # Caso retraso parcial (0 < c_rep <= 1): avanza a v0*c_rep hasta t_hat_fin y a v0 después
    avance_en_disrupcion = v0_kmh * c_rep * espera_restante_disr
    if d_post <= avance_en_disrupcion:
        return t_pre + (d_post / (v0_kmh * c_rep))
    d_post_restante = d_post - avance_en_disrupcion
    return t_pre + espera_restante_disr + (d_post_restante / v0_kmh)


def q_est_reporte(
    q: float,
    t_h: float,
    x_km: float,
    k_h: float,
    c_actual: float,
    reporte_via: ReporteVia | None,
    a_e: int = 0,
    l_km: float = L_KM,
    l_p_km: float = L_P_KM,
    v0_kmh: float = V0_KMH,
    c_eps: float = C_EPS,
) -> float | None:
    """Calidad estimada al arribo a Bucaramanga usando el reporte de duración de vía (E3, CLAUDE.md §3.5)."""
    tau_rep = tau_restante_con_reporte(
        t_h=t_h,
        x_km=x_km,
        c_actual=c_actual,
        reporte_via=reporte_via,
        a_e=a_e,
        l_km=l_km,
        l_p_km=l_p_km,
        v0_kmh=v0_kmh,
        c_eps=c_eps,
    )
    if tau_rep is None:
        return None
    q_clamped = max(0.0, min(1.0, float(q)))
    if math.isinf(tau_rep):
        return 0.0
    val = q_clamped * math.exp(-float(k_h) * max(0.0, tau_rep))
    return max(0.0, min(1.0, val))


def q_estimada_en_pamplona(
    q: float,
    x_km: float,
    k_h: float,
    l_p_km: float = L_P_KM,
    v0_kmh: float = V0_KMH,
) -> float:
    """Calidad estimada al llegar a Pamplona si se decide desviar en el instante actual.

    Por CLAUDE.md §3.3, incluso si X > L_P el camión regresa a Pamplona a velocidad nominal v0
    por la vía ya recorrida, no afectada por la disrupción.
    """
    q_clamped = max(0.0, min(1.0, float(q)))
    dist_pamplona = abs(float(x_km) - l_p_km)
    tau_pamplona = dist_pamplona / v0_kmh
    val = q_clamped * math.exp(-float(k_h) * tau_pamplona)
    return max(0.0, min(1.0, val))


# --------------------------------------------------------------------------------------
# Flujos, derivadas y valor relativo (ecuaciones 1, 3–6, 8–11)
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class FlujosInstante:
    f_e: float  # Flujo de entrega en Bucaramanga (kg/h)
    f_d: float  # Flujo de rescate en Pamplona (kg/h)
    f_w: float  # Flujo de desperdicio / rechazo (kg/h)


def calcular_flujos(
    inventario_kg: float,
    latches: Latches,
    tau_u_h: float = TAU_U_H,
    tau_w_h: float = TAU_W_H,
) -> FlujosInstante:
    """Evalúa los flujos F_E (4), F_D (5) y F_W (6) en kg/h."""
    inv = max(0.0, float(inventario_kg))
    delta = latches.delta
    phi = latches.phi
    a_e = latches.a_e
    a_d = latches.a_d

    f_e = (1 - delta) * (1 - phi) * a_e * (inv / tau_u_h)
    f_d = delta * (1 - phi) * a_d * (inv / tau_u_h)
    f_w = phi * (inv / tau_w_h)
    return FlujosInstante(f_e=f_e, f_d=f_d, f_w=f_w)


def derivadas(
    estado: Sequence[float],
    latches: Latches,
    k_h: float,
    c_tramo_afectado: float,
    v0_kmh: float = V0_KMH,
    l_p_km: float = L_P_KM,
    tau_u_h: float = TAU_U_H,
    tau_w_h: float = TAU_W_H,
    en_tramo_afectado: bool | None = None,
) -> list[float]:
    """Calcula el vector de derivadas d/dt [X, Y, I, Q, E, R, W, S_E, S_R].

    `en_tramo_afectado` fija el régimen de la ecuación (9) para todo un subintervalo suave (lo decide el
    integrador con la X del inicio del subintervalo; corrección del defecto A, DL-09). Con `None` se usa la
    X del propio estado (evaluación puntual).

    Ecuaciones implementadas (CLAUDE.md §3):
      (9)  dX/dt = (1 - delta) * (1 - a_E) * v0 * c_ef ; c_ef = 1 si X < L_P else c(t)
      (10) dY/dt = delta * (1 - a_D) * v0
      (3)  dI/dt = -(F_E + F_D + F_W)
      (1)  dQ/dt = -k(T) * Q
      (3)  dE/dt = F_E ; dR/dt = F_D ; dW/dt = F_W
      (11) dS_E/dt = F_E * Q ; dS_R/dt = F_D * Q
    """
    x_km = estado[IDX_X]
    inv_kg = estado[IDX_I]
    q = max(0.0, estado[IDX_Q])

    # Ecuación (9): movimiento en ruta principal
    afectado = (x_km >= l_p_km) if en_tramo_afectado is None else en_tramo_afectado
    c_ef = float(c_tramo_afectado) if afectado else 1.0
    dx_dt = (1 - latches.delta) * (1 - latches.a_e) * v0_kmh * c_ef

    # Ecuación (10): movimiento en desvío hacia Pamplona (siempre a v0, sin efecto de c(t))
    dy_dt = latches.delta * (1 - latches.a_d) * v0_kmh

    # Ecuaciones (4)–(6): flujos de inventario
    flujos = calcular_flujos(inv_kg, latches, tau_u_h=tau_u_h, tau_w_h=tau_w_h)

    # Ecuación (3): balance de masa
    di_dt = -(flujos.f_e + flujos.f_d + flujos.f_w)
    de_dt = flujos.f_e
    dr_dt = flujos.f_d
    dw_dt = flujos.f_w

    # Ecuación (1): degradación de calidad
    dq_dt = -float(k_h) * q

    # Ecuación (11): co-flujos de calidad entregada y rescatada
    ds_e_dt = flujos.f_e * q
    ds_r_dt = flujos.f_d * q

    return [dx_dt, dy_dt, di_dt, dq_dt, de_dt, dr_dt, dw_dt, ds_e_dt, ds_r_dt]


def evaluar_condicion_rechazo(
    q: float,
    a_e: int,
    q_min_e: float = Q_MIN_E,
    q_min_d: float = Q_MIN_D,
) -> bool:
    """Determina si corresponde enclavar phi = 1 según CLAUDE.md §3.2.

    phi = 1 si Q < Q_min,D en cualquier momento, o si llega a Bucaramanga (a_E = 1) con Q < Q_min,E.
    """
    if q < q_min_d:
        return True
    return bool(a_e == 1 and q < q_min_e)


def valor_rel(
    inventario_kg: float,
    q: float,
    s_e: float,
    s_r: float,
    delta: int,
    q0: float,
    i0_kg: float = I0_KG,
    alpha: float = ALPHA,
) -> float:
    """Calcula P(t)/P0 de la ecuación (8) (CLAUDE.md §3.7).

    P(t) = p_dest * I(t) * Q(t) + S_E(t) + alpha * S_R(t)
    p_dest = 1 si delta = 0, alpha si delta = 1 ; P0 = I0 * Q0
    """
    p0 = float(i0_kg) * float(q0)
    if p0 <= 0.0:
        return 0.0
    p_dest = float(alpha) if delta == 1 else 1.0
    p_t = (
        p_dest * max(0.0, float(inventario_kg)) * max(0.0, float(q)) + float(s_e) + float(alpha) * float(s_r)
    )
    return max(0.0, p_t / p0)
