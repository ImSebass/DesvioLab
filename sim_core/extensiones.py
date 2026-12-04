"""Extensiones activables del modelo (CLAUDE.md §5.1, T-57).

Todas son SUPUESTOS que solo entran en el análisis de sensibilidad y están apagadas por defecto: con
`SIN_EXTENSIONES` los resultados son idénticos byte a byte a los del caso base. No forman parte de
`ConfigCorrida` (no cambian el contrato ni el `run_id`).
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from sim_core.model import IDX_R, IDX_S_R, IDX_W, Latches
from sim_core.params import L_P_KM


@dataclass(frozen=True)
class Extensiones:
    """Parámetros de las extensiones de §5.1; los valores por defecto las apagan."""

    # SUPUESTO (§5.1): constante de tiempo térmica de la carga en D4 (h); 0 = escalón de §5
    tau_termico_h: float = 0.0
    # SUPUESTO (§5.1): costo del desvío como fracción del valor del lote recién cosechado (I0 · 1)
    costo_desvio_fijo: float = 0.0
    costo_desvio_km: float = 0.0
    # SUPUESTO (§5.1): masa máxima que compra el mayorista de Pamplona (kg); None = sin límite
    capacidad_pamplona_kg: float | None = None
    # SUPUESTO (§5.1): sensibilidad de la aceptación del operador a la diferencia de valor esperado
    beta_aceptacion: float = 0.0
    # SUPUESTO (§5.1): correlación entre z_k y z_E de la cinética del lote
    rho_cinetica: float = 0.0

    def __post_init__(self) -> None:
        for nombre in ("tau_termico_h", "costo_desvio_fijo", "costo_desvio_km", "beta_aceptacion"):
            valor = float(getattr(self, nombre))
            if not math.isfinite(valor) or valor < 0.0:
                raise ValueError(f"{nombre} debe ser un número finito >= 0, recibido: {valor}")
        if self.capacidad_pamplona_kg is not None and not (
            math.isfinite(self.capacidad_pamplona_kg) and self.capacidad_pamplona_kg >= 0.0
        ):
            raise ValueError(f"capacidad_pamplona_kg debe ser >= 0, recibido: {self.capacidad_pamplona_kg}")
        if not (-1.0 < float(self.rho_cinetica) < 1.0):
            raise ValueError(f"rho_cinetica debe estar en (-1, 1), recibido: {self.rho_cinetica}")

    @property
    def activa(self) -> bool:
        return self != SIN_EXTENSIONES

    def costo_desvio(self, x_km: float) -> float:
        """Costo del desvío decidido en X = x_km, como fracción del valor I0 · 1."""
        return float(self.costo_desvio_fijo) + float(self.costo_desvio_km) * max(float(x_km) - L_P_KM, 0.0)

    def fraccion_aceptada_pamplona(self, i0_kg: float) -> float:
        """Fracción del lote que compraría Pamplona, f = min(1, cap / I0)."""
        if self.capacidad_pamplona_kg is None or i0_kg <= 0.0:
            return 1.0
        return min(1.0, float(self.capacidad_pamplona_kg) / float(i0_kg))

    def probabilidad_aceptacion(self, confianza: float, delta_ve: float) -> float:
        """p_acep = σ(logit(C_n) + β · ΔVE); con β = 0 o C_n ∈ {0, 1}, exactamente C_n."""
        c = float(confianza)
        if self.beta_aceptacion == 0.0 or c <= 0.0 or c >= 1.0:
            return c
        z = math.log(c / (1.0 - c)) + float(self.beta_aceptacion) * float(delta_ve)
        return 1.0 / (1.0 + math.exp(-z)) if z >= 0.0 else math.exp(z) / (1.0 + math.exp(z))


SIN_EXTENSIONES = Extensiones()

# Valores de la sensibilidad de §5.1 (cada extensión sola)
EXTENSIONES_SENSIBILIDAD: dict[str, Extensiones] = {
    "inercia_termica": Extensiones(tau_termico_h=3.0),
    "costo_desvio": Extensiones(costo_desvio_fijo=0.05, costo_desvio_km=0.001),
    "capacidad_pamplona": Extensiones(capacidad_pamplona_kg=600.0),
    "aceptacion_logistica": Extensiones(beta_aceptacion=10.0),
    "correlacion_cinetica": Extensiones(rho_cinetica=0.8),
}
# Escenarios donde actúa cada extensión (§5.1)
ESCENARIOS_EXTENSION: dict[str, tuple[str, ...]] = {
    "inercia_termica": ("D4",),
    "costo_desvio": ("D2", "D3"),
    "capacidad_pamplona": ("D2", "D3"),
    "aceptacion_logistica": ("D2", "D3"),
    "correlacion_cinetica": ("D4",),
}


def aplicar_capacidad_pamplona(estado_final: Sequence[float], ext: Extensiones) -> list[float]:
    """Estado final con la capacidad del mayorista: el exceso de R pasa a W y S_R se escala (§5.1)."""
    estado = [float(v) for v in estado_final]
    cap = ext.capacidad_pamplona_kg
    r_kg = estado[IDX_R]
    if cap is None or r_kg <= cap:
        return estado
    exceso = r_kg - float(cap)
    estado[IDX_S_R] *= float(cap) / r_kg
    estado[IDX_R] = float(cap)
    estado[IDX_W] += exceso
    return estado


def costo_desvio_corrida(latches: Latches, ext: Extensiones) -> float:
    """Costo del desvío de la corrida (fracción de I0 · 1); 0 si no hubo desvío."""
    if latches.delta != 1:
        return 0.0
    return ext.costo_desvio(latches.x_desvio_km)
