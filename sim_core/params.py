"""Parámetros globales, catálogo de productos, escenarios de disrupción y estrategias.

Fuente única de verdad: CLAUDE.md §2, §4, §5 y §6.
Todos los supuestos no especificados explícitamente en Propuesta Final.docx
están marcados con `# SUPUESTO:`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Literal

from sim_core.contracts import (
    EscenarioId,
    EstrategiaId,
    ParametrosProducto,
    ProductoId,
)

# --------------------------------------------------------------------------------------
# Constantes globales del caso de estudio (CLAUDE.md §2)
# --------------------------------------------------------------------------------------

L_KM: float = 200.0  # Cúcuta -> Bucaramanga (destino principal)
L: float = L_KM

L_P_KM: float = 80.0  # Posición de Pamplona (mercado secundario)
L_P: float = L_P_KM

V0_KMH: float = 30.0  # Velocidad nominal (km/h)
V0: float = V0_KMH
v0: float = V0_KMH

TAU_0_H: float = L_KM / V0_KMH  # Tránsito nominal (~6,67 h)
TAU_0: float = TAU_0_H

CELSIUS_A_KELVIN: float = 273.15
T_REF_C: float = 4.0  # Temperatura nominal de refrigeración (°C)
T_REF_K: float = T_REF_C + CELSIUS_A_KELVIN  # 277,15 K (referencia de Arrhenius)
T_REF: float = T_REF_K

R_G_J_MOL_K: float = 8.314  # Constante universal de los gases J/(mol·K)
R_G: float = R_G_J_MOL_K

# SUPUESTO (T-46, CLAUDE.md §2 y §5): Q0 del modo nominal = 0,85, centro de U(0,80 ; 0,90) y valor base del
# documento de ajustes metodológicos (16-nov-2026). La escala sigue siendo Q = 1 = recién cosechado.
Q0_NOMINAL: float = 0.85
Q0: float = Q0_NOMINAL

Q_MIN_E: float = 0.70  # Calidad mínima aceptada en Bucaramanga
Q_MIN_D: float = 0.50  # Calidad mínima aceptada en Pamplona
Q_D: float = 0.75  # Umbral de decisión / alerta (> Q_MIN_E para dar margen)

ALPHA: float = 0.70  # Precio relativo del mayorista en Pamplona

TAU_U_H: float = 1.0  # Tiempo de descargue (h)
TAU_U: float = TAU_U_H

# SUPUESTO: Constante de descarte del lote perdido (la propuesta no da valor explícito)
TAU_W_H: float = 1.0
TAU_W: float = TAU_W_H

# SUPUESTO: Inventario inicial en kg (los indicadores son relativos; el valor no altera porcentajes)
I0_KG: float = 1000.0
I0: float = I0_KG

T0_H: float = 0.0  # Instante inicial de simulación (h)
T0: float = T0_H
TF_H: float = 72.0  # Horizonte de simulación (h)
TF: float = TF_H
DT_H: float = 0.25  # Paso fijo de integración RK4 (h)
DT: float = DT_H

# Tolerancias numéricas (CLAUDE.md §3.5 y §3.8)
C_EPS: float = 1e-9  # Umbral para tratar c(t) <= C_EPS como bloqueo total en (7') sin dividir por cero
TOL_BISECCION_H: float = 1e-6  # Tolerancia temporal para localización de eventos por bisección

# Parámetros del operador humano y escalamiento en E3 (CLAUDE.md §2, §3.6, §6)
TAU_H_MIN_H: float = 0.5  # Límite inferior del retardo de respuesta del operador U(0,5; 3,0) h
TAU_H_MAX_H: float = 3.0  # Límite superior del retardo de respuesta del operador U(0,5; 3,0) h
ESCALAMIENTO_TIEMPO_MAX_H: float = 2.0  # Escalamiento al supervisor tras 2 h sin respuesta
ESCALAMIENTO_DIST_PAMPLONA_KM: float = (
    10.0  # Escalamiento si el camión está a < 10 km de Pamplona sin decisión
)
INTERVALO_MIN_INVOCACION_AGENTE_H: float = 1.0  # Máximo una invocación al agente IA por hora simulada
# SUPUESTO: Al escalar, el supervisor aplica la recomendación del agente IA
SUPERVISOR_APLICA_RECOMENDACION: bool = True

ModoRechazoOperador = Literal["contraria", "statu_quo"]
# SUPUESTO: Semántica del rechazo del operador en E3 cuando no acepta la recomendación (probabilidad 1 - C_n):
# "contraria" ejecuta la acción opuesta a la recomendada; "statu_quo" mantiene el destino original (continuar, delta = 0).
# SUPUESTO (T-46, CLAUDE.md §6): "statu_quo" es la semántica base (el documento de ajustes repite la
# recomendación rechazada en la consulta siguiente); "contraria" queda como análisis de sensibilidad.
MODO_RECHAZO_OPERADOR_DEFAULT: ModoRechazoOperador = "statu_quo"
MODOS_RECHAZO_OPERADOR: tuple[ModoRechazoOperador, ...] = ("contraria", "statu_quo")

# Confianza del operador entre viajes (CLAUDE.md §3.6)
# SUPUESTO: Constante de aprendizaje de confianza en número de viajes (se calibra y entra en sensibilidad)
TAU_C_VIAJES: float = 5.0
TAU_C: float = TAU_C_VIAJES
# SUPUESTO: Confianza inicial del operador al comenzar la campaña
C_0_INICIAL: float = 0.5
C_0: float = C_0_INICIAL
N_VIAJES_CAMPANA: int = 40  # Campañas de 40 viajes consecutivos (H3)

# Diseño experimental (CLAUDE.md §7)
N_REPLICAS_EXPERIMENTO: int = 30
REPLICA_MAX: int = 9999  # T-07: el run_id usa r{replica:03d}; límite de entrada de la API y de ConfigCorrida
SEMILLA_BASE_DEFAULT: int = 42

# --------------------------------------------------------------------------------------
# Fuentes de incertidumbre Monte Carlo (CLAUDE.md §5)
# --------------------------------------------------------------------------------------

# SUPUESTO: Incertidumbre de parámetros cinéticos k_ref y Ea (±10 %, normal truncada)
INCERTIDUMBRE_K_REF_SD_REL: float = 0.05
INCERTIDUMBRE_K_REF_TRUNC_REL: float = 0.10
INCERTIDUMBRE_EA_SD_REL: float = 0.05
INCERTIDUMBRE_EA_TRUNC_REL: float = 0.10

# SUPUESTO (T-46, CLAUDE.md §5): calidad inicial Q0 ~ U(0,80 ; 0,90), caso principal. El lote sale tras
# 1–2 días de cosecha y acopio (documento de ajustes metodológicos del equipo, 16-nov-2026).
Q0_MIN: float = 0.80
Q0_MAX: float = 0.90
# SUPUESTO (T-46): escenario de sensibilidad «lote recién cosechado», Q0 ~ U(0,95 ; 1,00) (rango hasta T-36)
Q0_RECIEN_COSECHADO_MIN: float = 0.95
Q0_RECIEN_COSECHADO_MAX: float = 1.00

# Inicio de disrupción ~ U(0, 4) h tras el despacho y duración × U(0,75 ; 1,25) (±25 %)
INICIO_DISRUPCION_MIN_H: float = 0.0
INICIO_DISRUPCION_MAX_H: float = 4.0
FACTOR_DURACION_MIN: float = 0.75
FACTOR_DURACION_MAX: float = 1.25

# SUPUESTO: Error relativo del reporte de vía D_hat = D_real * (1 + eps), eps ~ N(0; 0,2) truncado a ±0,5
ERROR_REPORTE_SD: float = 0.20
ERROR_REPORTE_TRUNC: float = 0.50


def celsius_a_kelvin(temp_c: float) -> float:
    """Convierte temperatura de °C a K. Obligatorio antes de evaluar Arrhenius."""
    t_k = float(temp_c) + CELSIUS_A_KELVIN
    if t_k <= 0.0:
        raise ValueError(f"Temperatura inválida en Kelvin: {t_k} K (entrada {temp_c} °C)")
    return t_k


def lambda_confianza(tau_c_viajes: float = TAU_C_VIAJES) -> float:
    """Tasa de aprendizaje lambda = 1 - exp(-1 / tau_C) de la ecuación (12)."""
    if tau_c_viajes <= 0.0:
        raise ValueError("tau_c_viajes debe ser > 0")
    return 1.0 - math.exp(-1.0 / tau_c_viajes)


# --------------------------------------------------------------------------------------
# Productos (CLAUDE.md §4)
# --------------------------------------------------------------------------------------

PRODUCTOS: dict[ProductoId, ParametrosProducto] = {
    "fresa": ParametrosProducto(
        producto="fresa",
        nombre="Fresa (Fragaria × ananassa)",
        ea_kj_mol=36.7,
        k_ref_h=0.0040,
        vida_util_4c_d=7.2,
        fuente="Yan et al. (2015); Benavides et al. (2018)",
    ),
    "lechuga": ParametrosProducto(
        producto="lechuga",
        nombre="Lechuga Iceberg",
        ea_kj_mol=59.5,
        k_ref_h=0.00139,
        vida_util_4c_d=20.8,
        fuente="Torres-Sánchez et al. (2020)",
    ),
    "res": ParametrosProducto(
        producto="res",
        nombre="Carne de res molida en atmósfera modificada",
        ea_kj_mol=87.9,
        k_ref_h=0.00325,
        vida_util_4c_d=8.9,
        fuente="Limbo et al. (2010)",
    ),
    "pollo": ParametrosProducto(
        producto="pollo",
        nombre="Pechuga de pollo empacada",
        ea_kj_mol=81.7,
        k_ref_h=0.00499,
        vida_util_4c_d=5.8,
        fuente="Yimenu et al. (2019)",
    ),
}


def obtener_producto(producto_id: ProductoId) -> ParametrosProducto:
    """Devuelve los parámetros del producto indicado."""
    if producto_id not in PRODUCTOS:
        raise KeyError(f"Producto desconocido: {producto_id!r}")
    return PRODUCTOS[producto_id]


# --------------------------------------------------------------------------------------
# Escenarios de disrupción D0–D4 (CLAUDE.md §5)
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ParametrosEscenario:
    id: EscenarioId
    nombre: str
    c_disrupcion: float
    temp_disrupcion_c: float
    duracion_nominal_h: float
    tiene_disrupcion: bool
    es_falla_frio: bool
    cierre_vial_reportado: bool


ESCENARIOS: dict[EscenarioId, ParametrosEscenario] = {
    "D0": ParametrosEscenario(
        id="D0",
        nombre="Operación normal",
        c_disrupcion=1.0,
        temp_disrupcion_c=T_REF_C,
        duracion_nominal_h=0.0,
        tiene_disrupcion=False,
        es_falla_frio=False,
        cierre_vial_reportado=False,
    ),
    "D1": ParametrosEscenario(
        id="D1",
        nombre="Retraso moderado",
        c_disrupcion=0.6,
        temp_disrupcion_c=T_REF_C,
        duracion_nominal_h=12.0,
        tiene_disrupcion=True,
        es_falla_frio=False,
        cierre_vial_reportado=False,
    ),
    "D2": ParametrosEscenario(
        id="D2",
        nombre="Retraso severo",
        c_disrupcion=0.3,
        temp_disrupcion_c=T_REF_C,
        duracion_nominal_h=24.0,
        tiene_disrupcion=True,
        es_falla_frio=False,
        cierre_vial_reportado=False,
    ),
    "D3": ParametrosEscenario(
        id="D3",
        nombre="Bloqueo vial total (derrumbe)",
        c_disrupcion=0.0,
        temp_disrupcion_c=T_REF_C,
        duracion_nominal_h=36.0,
        tiene_disrupcion=True,
        es_falla_frio=False,
        cierre_vial_reportado=True,
    ),
    "D4": ParametrosEscenario(
        id="D4",
        nombre="Falla de la cadena de frío",
        c_disrupcion=1.0,
        temp_disrupcion_c=15.0,
        duracion_nominal_h=8.0,
        tiene_disrupcion=True,
        es_falla_frio=True,
        cierre_vial_reportado=False,
    ),
}


def obtener_escenario(escenario_id: EscenarioId) -> ParametrosEscenario:
    """Devuelve la definición del escenario D0..D4."""
    if escenario_id not in ESCENARIOS:
        raise KeyError(f"Escenario desconocido: {escenario_id!r}")
    return ESCENARIOS[escenario_id]


# SUPUESTO (CLAUDE.md §5.1, T-57): pesos de los escenarios para el valor esperado ponderado. Los
# «ilustrativos» no salen de datos de frecuencia (INVÍAS queda como trabajo futuro).
PESOS_ESCENARIOS: dict[str, dict[EscenarioId, float]] = {
    "uniformes": {"D0": 0.2, "D1": 0.2, "D2": 0.2, "D3": 0.2, "D4": 0.2},
    "ilustrativos": {"D0": 0.50, "D1": 0.20, "D2": 0.15, "D3": 0.05, "D4": 0.10},
}


# --------------------------------------------------------------------------------------
# Estrategias E1, E2, E2R y E3 (CLAUDE.md §6)
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class DescripcionEstrategia:
    id: EstrategiaId
    nombre: str
    enfoque: str
    regla: str


ESTRATEGIAS_INFO: dict[EstrategiaId, DescripcionEstrategia] = {
    "E1": DescripcionEstrategia(
        id="E1",
        nombre="Tradicional rígida",
        enfoque="Línea base sin desvío",
        regla="delta = 0 siempre, sin importar la disrupción.",
    ),
    "E2": DescripcionEstrategia(
        id="E2",
        nombre="Desvío automático por reglas",
        enfoque="Industria 4.0",
        regla="Sin humano: delta <- 1 en el primer instante en que Q_est (7') < Q_d.",
    ),
    "E2R": DescripcionEstrategia(
        id="E2R",
        nombre="Regla automática con reporte de vía",
        enfoque="Industria 4.0 con información (E2+, T-56)",
        regla=(
            "Sin humano: con la alerta de E3, el agente sustituto compara el valor esperado con el reporte "
            "de vía (como máximo una vez por hora) y delta <- 1 en cuanto recomienda desviar."
        ),
    ),
    "E3": DescripcionEstrategia(
        id="E3",
        nombre="Colaborativo humano–IA",
        enfoque="Industria 5.0",
        regla=(
            "Con alerta activa (Q_est < Q_d o cierre reportado), el agente IA recomienda "
            "comparando valor esperado con reporte de vía; el operador responde tras tau_H "
            "con p_acep = C_n o escala al supervisor."
        ),
    ),
}
