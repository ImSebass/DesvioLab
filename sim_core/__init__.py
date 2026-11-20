"""DesvioLab: núcleo de simulación (dinámica de sistemas + agentes de decisión)."""

from sim_core.contracts import CONTRACT_VERSION, ConfigCorrida, ResultadoCorrida
from sim_core.simulate import simular

__all__ = [
    "CONTRACT_VERSION",
    "ConfigCorrida",
    "ResultadoCorrida",
    "simular",
]
