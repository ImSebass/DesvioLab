"""Modelado de escenarios de disrupción vial y térmica (D0–D4), muestreo y reportes de vía.

Fuente única de verdad: CLAUDE.md §2, §3.3, §3.5 y §5.
- Las disrupciones viales (D1, D2, D3) afectan solo el tramo Pamplona–Bucaramanga (X >= L_P).
- La falla de frío (D4) eleva T(t) de 4 °C a 15 °C durante la ventana [t_inicio, t_fin).
- El muestreo usa números aleatorios comunes a partir de una semilla reproducible.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from sim_core.contracts import ConfigCorrida, EscenarioId, ReporteVia
from sim_core.params import (
    C_0_INICIAL,
    C_EPS,
    ERROR_REPORTE_SD,
    ERROR_REPORTE_TRUNC,
    FACTOR_DURACION_MAX,
    FACTOR_DURACION_MIN,
    INCERTIDUMBRE_EA_SD_REL,
    INCERTIDUMBRE_EA_TRUNC_REL,
    INCERTIDUMBRE_K_REF_SD_REL,
    INCERTIDUMBRE_K_REF_TRUNC_REL,
    INICIO_DISRUPCION_MAX_H,
    INICIO_DISRUPCION_MIN_H,
    L_P_KM,
    Q0_MAX,
    Q0_MIN,
    Q0_NOMINAL,
    T_REF_C,
    TAU_H_MAX_H,
    TAU_H_MIN_H,
    ParametrosEscenario,
    obtener_escenario,
)


class GeneradorAleatorio:
    """Generador pseudoaleatorio reproducible basado en la biblioteca estándar (Mersenne Twister).

    Evita depender de versiones específicas de NumPy para que la misma semilla
    produzca valores idénticos byte a byte en cualquier plataforma.
    """

    def __init__(self, semilla: int) -> None:
        import random

        self._rng = random.Random(int(semilla))

    def uniforme(self, a: float, b: float) -> float:
        return self._rng.uniform(a, b)

    def normal_truncada(
        self,
        media: float,
        desv: float,
        minimo: float,
        maximo: float,
    ) -> float:
        if desv <= 0.0:
            return max(minimo, min(maximo, media))
        for _ in range(100):
            val = self._rng.gauss(media, desv)
            if minimo <= val <= maximo:
                return val
        return max(minimo, min(maximo, val))


@dataclass(frozen=True)
class MuestraAleatoriaCorrida:
    """Valores muestreados con números aleatorios comunes para una réplica."""

    q0: float
    inicio_disrupcion_h: float | None
    duracion_disrupcion_h: float | None
    error_reporte: float
    tau_h_h: float
    confianza_operador: float
    u_aceptacion_operador: float
    # SUPUESTO (CLAUDE.md §5, t34b): desviaciones relativas de la cinética del lote,
    # k_ref = k_ref,nom · (1 + z_k_ref) y Ea = Ea,nom · (1 + z_ea); 0 en modo nominal.
    z_k_ref: float = 0.0
    z_ea: float = 0.0


@dataclass(frozen=True)
class PerfilDisrupcion:
    """Perfil temporal de capacidad vial c(t), temperatura T(t) y reporte de vía para una corrida."""

    escenario: ParametrosEscenario
    inicio_h: float | None
    duracion_h: float | None
    error_reporte: float
    # SUPUESTO (CLAUDE.md §5.1, T-57): constante de tiempo térmica de la carga en D4; 0 = escalón
    tau_termico_h: float = 0.0

    @property
    def tiene_disrupcion(self) -> bool:
        return (
            self.escenario.tiene_disrupcion
            and self.inicio_h is not None
            and self.duracion_h is not None
            and self.duracion_h > 0.0
        )

    @property
    def fin_h(self) -> float | None:
        if not self.tiene_disrupcion or self.inicio_h is None or self.duracion_h is None:
            return None
        return self.inicio_h + self.duracion_h

    @property
    def duracion_estimada_reporte_h(self) -> float | None:
        """Duración estimada D_hat = D_real * (1 + eps) reportada para la vía."""
        if not self.tiene_disrupcion or self.escenario.es_falla_frio or self.duracion_h is None:
            return None
        return max(0.0, self.duracion_h * (1.0 + self.error_reporte))

    @property
    def fin_estimado_reporte_h(self) -> float | None:
        """Instante estimado de fin t_hat_fin = t_ini + D_hat según el reporte de vía."""
        d_hat = self.duracion_estimada_reporte_h
        if d_hat is None or self.inicio_h is None:
            return None
        return self.inicio_h + d_hat

    def disrupcion_activa(self, t_h: float) -> bool:
        """Indica si el evento de disrupción está activo en el instante t_h."""
        if not self.tiene_disrupcion or self.inicio_h is None or self.fin_h is None:
            return False
        # Activa en la ventana [t_inicio, t_fin)
        return self.inicio_h <= t_h < self.fin_h

    def capacidad_tramo_afectado(self, t_h: float) -> float:
        """Capacidad c(t) en [0, 1] del tramo Pamplona–Bucaramanga en el instante t_h."""
        if self.disrupcion_activa(t_h) and not self.escenario.es_falla_frio:
            return self.escenario.c_disrupcion
        return 1.0

    def capacidad_efectiva(self, t_h: float, x_km: float) -> float:
        """Capacidad efectiva c_ef(t, X) de la ecuación (9): 1 si X < L_P; c(t) si X >= L_P."""
        if x_km < L_P_KM:
            return 1.0
        return self.capacidad_tramo_afectado(t_h)

    def temperatura_c(self, t_h: float) -> float:
        """Temperatura de la carga T(t) en °C en el instante t_h.

        Con `tau_termico_h > 0` (extensión de §5.1), la carga sigue la temperatura del furgón con un
        retardo de primer orden en forma cerrada; con 0, el escalón de §5.
        """
        tau = self.tau_termico_h
        if tau > 0.0 and self.escenario.es_falla_frio and self.tiene_disrupcion:
            ini, fin = self.inicio_h, self.fin_h
            assert ini is not None and fin is not None
            salto = self.escenario.temp_disrupcion_c - T_REF_C
            if t_h < ini:
                return T_REF_C
            if t_h < fin:
                return T_REF_C + salto * (1.0 - math.exp(-(t_h - ini) / tau))
            en_fin = salto * (1.0 - math.exp(-(fin - ini) / tau))
            return T_REF_C + en_fin * math.exp(-(t_h - fin) / tau)
        if self.disrupcion_activa(t_h) and self.escenario.es_falla_frio:
            return self.escenario.temp_disrupcion_c
        return T_REF_C

    def cierre_vial_activo(self, t_h: float) -> bool:
        """Indica si hay un cierre vial total (c(t) <= C_EPS) reportado en el instante t_h."""
        if not self.disrupcion_activa(t_h) or self.escenario.es_falla_frio:
            return False
        return self.escenario.c_disrupcion <= C_EPS

    def obtener_reporte_via(self, t_h: float) -> ReporteVia:
        """Construye el ReporteVia disponible para el agente IA en el instante t_h."""
        if (
            not self.tiene_disrupcion
            or self.escenario.es_falla_frio
            or self.inicio_h is None
            or not self.disrupcion_activa(t_h)
        ):
            return ReporteVia(
                cierre_reportado=False,
                t_inicio_h=None,
                duracion_estimada_h=None,
                capacidad_reportada=None,
            )
        c_rep = self.escenario.c_disrupcion
        d_hat = self.duracion_estimada_reporte_h
        return ReporteVia(
            cierre_reportado=(c_rep <= C_EPS),
            t_inicio_h=self.inicio_h,
            duracion_estimada_h=round(d_hat, 4) if d_hat is not None else None,
            capacidad_reportada=c_rep,
        )

    def instantes_discontinuidad(self, tf_h: float) -> list[float]:
        """Devuelve los instantes [t_inicio, t_fin] dentro de (0, tf_h] donde cambia c(t) o T(t)."""
        if not self.tiene_disrupcion or self.inicio_h is None or self.fin_h is None:
            return []
        pts: list[float] = []
        for t_ev in (self.inicio_h, self.fin_h):
            if 0.0 <= t_ev <= tf_h and not any(math.isclose(t_ev, p, abs_tol=1e-12) for p in pts):
                pts.append(t_ev)
        return sorted(pts)


def muestrear_corrida(
    config: ConfigCorrida,
    *,
    nominal: bool = False,
    rango_q0: tuple[float, float] | None = None,
    tau_termico_h: float = 0.0,
    rho_cinetica: float = 0.0,
) -> tuple[MuestraAleatoriaCorrida, PerfilDisrupcion]:
    """Muestrea los parámetros estocásticos de la corrida usando números aleatorios comunes.

    El orden de extracción del RNG es fijo para que E1, E2 y E3 reciban
    exactamente la misma realización física con la misma semilla.
    Si `nominal=True`, desactiva el muestreo estocástico y utiliza los valores nominales
    deterministas (Q0 = Q0_NOMINAL, inicio=2.0 h, duración nominal del escenario, error_reporte=0.0).
    `rango_q0=(a, b)` sustituye el rango U(Q0_MIN, Q0_MAX) del caso principal (sensibilidad «lote recién
    cosechado», CLAUDE.md §5, T-46) sin cambiar el orden de extracción: es la misma `u`.
    `tau_termico_h` y `rho_cinetica` son extensiones de §5.1 (T-57); con 0, el caso base.
    """
    esc = obtener_escenario(config.escenario)
    rng = GeneradorAleatorio(config.semilla)

    # Orden fijo de extracción (Números Aleatorios Comunes - CRN)
    q0_min, q0_max = rango_q0 if rango_q0 is not None else (Q0_MIN, Q0_MAX)
    if not (0.0 <= q0_min <= q0_max <= 1.0):
        raise ValueError(f"rango_q0 debe cumplir 0 <= a <= b <= 1, recibido: {rango_q0}")
    q0_muestreado = Q0_NOMINAL if nominal else rng.uniforme(q0_min, q0_max)
    inicio_muestreado = 2.0 if nominal else rng.uniforme(INICIO_DISRUPCION_MIN_H, INICIO_DISRUPCION_MAX_H)
    factor_duracion = 1.0 if nominal else rng.uniforme(FACTOR_DURACION_MIN, FACTOR_DURACION_MAX)
    eps_muestreado = (
        0.0
        if nominal
        else rng.normal_truncada(
            0.0,
            ERROR_REPORTE_SD,
            -ERROR_REPORTE_TRUNC,
            ERROR_REPORTE_TRUNC,
        )
    )
    tau_h_muestreado = 1.0 if nominal else rng.uniforme(TAU_H_MIN_H, TAU_H_MAX_H)
    u_acep = 0.0 if nominal else rng.uniforme(0.0, 1.0)
    # t34b: la cinética se extrae DESPUÉS de todas las variables anteriores para no alterarlas
    # con la misma semilla (CLAUDE.md §5). z_k y z_E independientes (SUPUESTO).
    z_k_ref = (
        0.0
        if nominal
        else rng.normal_truncada(
            0.0, INCERTIDUMBRE_K_REF_SD_REL, -INCERTIDUMBRE_K_REF_TRUNC_REL, INCERTIDUMBRE_K_REF_TRUNC_REL
        )
    )
    # SUPUESTO (CLAUDE.md §5.1, T-57): con rho != 0, z_E | z_k ~ N(rho·z_k·σE/σk ; σE·sqrt(1 − rho²));
    # con rho = 0 es la misma extracción de siempre.
    rho = float(rho_cinetica)
    z_ea = (
        0.0
        if nominal
        else rng.normal_truncada(
            rho * z_k_ref * INCERTIDUMBRE_EA_SD_REL / INCERTIDUMBRE_K_REF_SD_REL if rho else 0.0,
            INCERTIDUMBRE_EA_SD_REL * math.sqrt(1.0 - rho * rho) if rho else INCERTIDUMBRE_EA_SD_REL,
            -INCERTIDUMBRE_EA_TRUNC_REL,
            INCERTIDUMBRE_EA_TRUNC_REL,
        )
    )

    q0 = float(config.q0) if config.q0 is not None else q0_muestreado
    if not (0.0 <= q0 <= 1.0):
        raise ValueError(f"q0 debe estar en [0, 1], recibido: {q0}")

    if esc.tiene_disrupcion:
        inicio_h: float | None = (
            float(config.inicio_disrupcion_h) if config.inicio_disrupcion_h is not None else inicio_muestreado
        )
        duracion_h: float | None = (
            float(config.duracion_disrupcion_h)
            if config.duracion_disrupcion_h is not None
            else esc.duracion_nominal_h * factor_duracion
        )
        if inicio_h < 0.0:
            raise ValueError(f"inicio_disrupcion_h no puede ser negativo: {inicio_h}")
        if duracion_h < 0.0:
            raise ValueError(f"duracion_disrupcion_h no puede ser negativo: {duracion_h}")
    else:
        inicio_h = config.inicio_disrupcion_h
        duracion_h = config.duracion_disrupcion_h

    eps = float(config.error_reporte) if config.error_reporte is not None else eps_muestreado
    tau_h = float(config.tau_h_h) if config.tau_h_h is not None else tau_h_muestreado
    if tau_h < 0.0:
        raise ValueError(f"tau_h_h no puede ser negativo: {tau_h}")

    confianza = float(config.confianza_inicial) if config.confianza_inicial is not None else C_0_INICIAL
    if not (0.0 <= confianza <= 1.0):
        raise ValueError(f"confianza_inicial debe estar en [0, 1], recibido: {confianza}")

    muestra = MuestraAleatoriaCorrida(
        q0=q0,
        inicio_disrupcion_h=inicio_h,
        duracion_disrupcion_h=duracion_h,
        error_reporte=eps,
        tau_h_h=tau_h,
        confianza_operador=confianza,
        u_aceptacion_operador=u_acep,
        z_k_ref=z_k_ref,
        z_ea=z_ea,
    )
    perfil = PerfilDisrupcion(
        escenario=esc,
        inicio_h=inicio_h,
        duracion_h=duracion_h,
        error_reporte=eps,
        tau_termico_h=float(tau_termico_h),
    )
    return muestra, perfil


def construir_perfil_escenario(
    escenario_id: EscenarioId,
    inicio_h: float | None = None,
    duracion_h: float | None = None,
    error_reporte: float = 0.0,
) -> PerfilDisrupcion:
    """Construye directamente un PerfilDisrupcion determinista para pruebas unitarias."""
    esc = obtener_escenario(escenario_id)
    if not esc.tiene_disrupcion:
        return PerfilDisrupcion(escenario=esc, inicio_h=None, duracion_h=None, error_reporte=0.0)
    ini = 0.0 if inicio_h is None else float(inicio_h)
    dur = esc.duracion_nominal_h if duracion_h is None else float(duracion_h)
    return PerfilDisrupcion(
        escenario=esc,
        inicio_h=ini,
        duracion_h=dur,
        error_reporte=float(error_reporte),
    )
