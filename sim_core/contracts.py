"""Contratos JSON compartidos entre sim_core (Python) y web (TypeScript).

Dueño: Claude Code. Antigravity y Codex solo leen este archivo; los cambios se piden en docs/gestion/TABLERO.md.
Cualquier cambio de forma sube CONTRACT_VERSION (semver):
  - patch: documentación / campos opcionales nuevos con valor por defecto
  - minor: campos nuevos que la web debe mostrar, o cambio de significado de un campo existente
  - major: renombrar o eliminar campos, cambiar unidades

Convenciones (ver CLAUDE.md §2):
  - claves en snake_case, español sin tildes
  - tiempo en horas (sufijo _h), distancia en km (_km), temperatura en °C (_c)
  - calidad Q, Q_est, C, fracciones: en [0, 1]; los campos *_pct están en [0, 100]
  - prohibidos NaN e inf en el JSON: usar None (null)

Historial:
  - 1.0.0 (2026-11-19): versión inicial.
  - 1.1.0 (2026-11-24, t34a): ResultadoCorrida.parametros lleva los k_ref_h y ea_kj_mol usados en la
    corrida (muestreados según CLAUDE.md §5), no los del catálogo. Sin cambio de forma.
  - 1.2.0 (2026-11-24, t02a): run_id (y lote_id) llevan los sufijos -s{semilla} y -x{hash8} cuando la
    corrida no es canónica (CLAUDE.md §5). Sin cambio de forma.
  - 1.3.0 (2026-11-24, T-10): ComparacionPar.p_ajustado_holm admite null y ComparacionPar y
    PruebaEscenario ganan motivo_sin_p (opcional, null por defecto) cuando una prueba no pudo
    calcularse (CLAUDE.md §7). Cambio de forma compatible: los JSON anteriores siguen validando.
  - 1.4.0 (2026-11-24, t03a): DecisionOperador.motivo_escalamiento admite "segundo_rechazo"
    (CLAUDE.md §6, re-consulta de E3). Compatible hacia atrás.
  - 1.7.0 (2026-12-03, t56a): EstrategiaId admite "E2R" (regla automática con reporte de vía, CLAUDE.md §6).
    Indicadores.acierto_recomendacion pasa a ser A_n ex ante (CLAUDE.md §3.6) y se agrega
    acierto_recomendacion_ex_post (opcional); ViajeConfianza agrega acierto_ex_post (opcional).
    EstadoAgente agrega costo_desvio y fraccion_aceptada_pamplona (opcionales; extensiones de §5.1).
1.8.0 (DL-04, 2026-12-08): SesionSala (salida de POST /api/sesiones). Las decisiones humanas y las
    preguntas de la Sala van ligadas a una sesión emitida por el servidor (cabecera X-Sesion-DesvioLab y
    PreguntaSala.sesion_id); ninguna forma existente cambia.

Solo usa la biblioteca estándar para que cualquier módulo pueda importarlo sin dependencias.
"""

from __future__ import annotations

import json
import math
import types
from dataclasses import asdict, dataclass, fields, is_dataclass
from typing import Any, Literal, TypeVar, Union, get_args, get_origin, get_type_hints

CONTRACT_VERSION = "1.8.0"

# --------------------------------------------------------------------------------------
# Enumeraciones (Literal => se traducen 1:1 a uniones de string en TypeScript)
# --------------------------------------------------------------------------------------

ProductoId = Literal["fresa", "lechuga", "res", "pollo"]
EscenarioId = Literal["D0", "D1", "D2", "D3", "D4"]
EstrategiaId = Literal["E1", "E2", "E2R", "E3"]
Accion = Literal["continuar", "desviar"]
Actor = Literal["ninguno", "regla", "operador", "supervisor"]
FuenteAgente = Literal["llm", "sustituto"]
EstadoLote = Literal["en_transito", "detenido", "desviado", "entregado", "rescatado", "perdido"]
Destino = Literal["bucaramanga", "pamplona", "perdido", "en_transito"]
TipoEvento = Literal[
    "despacho",
    "inicio_disrupcion",
    "fin_disrupcion",
    "inicio_falla_frio",
    "fin_falla_frio",
    "alerta",
    "recomendacion",
    "decision",
    "escalamiento",
    "llegada_pamplona",
    "llegada_bucaramanga",
    "rechazo",  # phi pasa a 1
    "fin_simulacion",
]

PRODUCTOS: tuple[str, ...] = get_args(ProductoId)
ESCENARIOS: tuple[str, ...] = get_args(EscenarioId)
ESTRATEGIAS: tuple[str, ...] = get_args(EstrategiaId)


# --------------------------------------------------------------------------------------
# Entrada de una corrida
# --------------------------------------------------------------------------------------


@dataclass
class ConfigCorrida:
    """Lo que la web envía a POST /api/simular (y lo que experiments.py genera por réplica)."""

    producto: ProductoId = "fresa"
    escenario: EscenarioId = "D0"
    estrategia: EstrategiaId = "E1"
    semilla: int = 42
    replica: int = 0
    dt_h: float = 0.25
    tf_h: float = 72.0
    usar_llm: bool = False  # True solo en corridas puntuales de E3; Monte Carlo usa el sustituto
    # Sobrescrituras opcionales (None = muestrear según CLAUDE.md §5)
    q0: float | None = None
    inicio_disrupcion_h: float | None = None
    duracion_disrupcion_h: float | None = None
    tau_h_h: float | None = None  # retardo del operador τ_H
    confianza_inicial: float | None = None  # C_n del viaje
    error_reporte: float | None = None  # ε en D̂ = D·(1+ε)


# --------------------------------------------------------------------------------------
# Salida de una corrida
# --------------------------------------------------------------------------------------


@dataclass
class ParametrosProducto:
    producto: ProductoId
    nombre: str
    ea_kj_mol: float
    k_ref_h: float  # a T_ref = 4 °C
    vida_util_4c_d: float
    fuente: str


@dataclass
class PuntoSerie:
    """Un instante de la malla de salida (paso dt + instantes de evento)."""

    t_h: float
    x_km: float  # posición en la ruta principal X(t)
    y_km: float  # recorrido hacia Pamplona tras desviar Y(t)
    inventario_kg: float  # I
    entregado_kg: float  # E
    rescatado_kg: float  # R
    perdido_kg: float  # W
    s_e: float  # kg·(fracción de calidad)
    s_r: float
    q: float  # calidad del lote [0,1]
    q_est: float  # ecuación (7') [0,1]
    c: float  # capacidad de la ruta en el tramo afectado
    temp_c: float
    k_h: float  # k(T) en h^-1
    delta: int  # 0/1
    phi: int  # 0/1
    alerta: bool
    valor_rel: float  # P(t)/P0 (integrando del IR)


@dataclass
class Evento:
    t_h: float
    tipo: TipoEvento
    detalle: str = ""


@dataclass
class ReporteVia:
    cierre_reportado: bool
    t_inicio_h: float | None
    duracion_estimada_h: float | None  # D̂ (con error)
    capacidad_reportada: float | None


@dataclass
class EstadoAgente:
    """Entrada del agente IA (LLM o sustituto). Es el JSON que se envía al modelo de lenguaje."""

    lote_id: str
    t_h: float
    producto: ProductoId
    q: float
    q_est: float  # miope, ecuación (7')
    q_est_reporte: float | None  # con duración reportada (CLAUDE.md §3.5)
    q_en_pamplona: float  # calidad estimada al llegar a Pamplona si se desvía ahora
    x_km: float
    distancia_a_pamplona_km: float
    distancia_a_bucaramanga_km: float
    c_actual: float
    temp_c: float
    k_h: float
    reporte_via: ReporteVia
    q_d: float = 0.75
    q_min_e: float = 0.70
    q_min_d: float = 0.50
    alpha: float = 0.70
    v0_kmh: float = 30.0
    # 1.7.0 (CLAUDE.md §5.1, extensiones): costo del desvío como fracción del valor inicial del lote y
    # fracción del lote que Pamplona puede comprar. Sin extensiones: 0 y 1.
    costo_desvio: float = 0.0
    fraccion_aceptada_pamplona: float = 1.0


@dataclass
class RecomendacionAgente:
    """Salida del agente IA. El LLM debe responder EXACTAMENTE con este JSON."""

    accion: Accion
    valor_esperado_continuar: float  # fracción del valor inicial
    valor_esperado_desviar: float
    justificacion: str  # lenguaje natural, español, ≤ 600 caracteres
    confianza_agente: float  # [0,1] autoevaluada; no confundir con C del operador
    fuente: FuenteAgente = "sustituto"
    modelo: str | None = None
    cache_hit: bool = False
    t_h: float | None = None


@dataclass
class DecisionOperador:
    """Decisión registrada (simulada o tomada por un humano desde la Sala IA)."""

    lote_id: str
    t_alerta_h: float
    t_decision_h: float
    accion_recomendada: Accion | None
    accion_tomada: Accion
    actor: Actor
    retardo_h: float
    escalado: bool = False
    motivo_escalamiento: Literal["sin_respuesta_2h", "a_menos_de_10km_pamplona", "segundo_rechazo"] | None = (
        None
    )
    confianza_operador: float | None = None  # C_n usada como p_acep
    # 1.6.0 (T-48): True/False si quien decidió aceptó o rechazó la recomendación; None para la regla (E2)
    # o en decisiones sin el campo. En una decisión humana con `aceptada`, el servidor fija accion_tomada
    # con el modo de rechazo por defecto (CLAUDE.md §6).
    aceptada: bool | None = None


@dataclass
class Indicadores:
    valor_recuperado_pct: float  # indicador principal
    desperdicio_pct: float
    inventario_aprovechado_pct: float
    perdida_calidad_pp: float  # (Q0 − Qm)·100
    calidad_media: float | None  # Qm; None si E + R = 0
    indice_resiliencia: float  # ecuación (8), [0,1]
    destino_final: Destino
    hubo_desvio: bool
    t_decision_h: float | None
    desvio_innecesario: bool | None  # None si no hubo desvío
    acierto_recomendacion: bool | None  # A_n ex ante (E3 y E2R; CLAUDE.md §3.6, desde 1.7.0)
    acierto_recomendacion_ex_post: bool | None = None  # A_n con la duración real (definición hasta 1.6.0)


@dataclass
class ResultadoCorrida:
    # p. ej. "fresa-D3-E3-r007" (canónica) o "fresa-D3-E3-r000-s99-x1a2b3c4d" (CLAUDE.md §5, desde 1.2.0)
    run_id: str
    config: ConfigCorrida
    # Desde 1.1.0: k_ref_h y ea_kj_mol son los usados en esta corrida (muestreados, CLAUDE.md §5);
    # el resto de campos y el catálogo nominal (/api/parametros, parametros.json) no cambian.
    parametros: ParametrosProducto
    q0: float
    inicio_disrupcion_h: float | None
    duracion_disrupcion_h: float | None
    serie: list[PuntoSerie]
    eventos: list[Evento]
    recomendaciones: list[RecomendacionAgente]
    decisiones: list[DecisionOperador]
    indicadores: Indicadores
    estado: EstadoLote
    version: str = CONTRACT_VERSION


@dataclass
class ResumenCorrida:
    """Fila de la tabla 'Corridas' (GET /api/corridas)."""

    run_id: str
    producto: ProductoId
    escenario: EscenarioId
    estrategia: EstrategiaId
    replica: int
    estado: EstadoLote
    valor_recuperado_pct: float
    desperdicio_pct: float
    indice_resiliencia: float


# --------------------------------------------------------------------------------------
# Experimentos y estadística
# --------------------------------------------------------------------------------------


@dataclass
class Estadistico:
    media: float
    de: float
    ic95_inf: float
    ic95_sup: float
    mediana: float


@dataclass
class CeldaExperimento:
    producto: ProductoId
    escenario: EscenarioId
    estrategia: EstrategiaId
    n: int
    valor_recuperado_pct: Estadistico
    desperdicio_pct: Estadistico
    perdida_calidad_pp: Estadistico
    indice_resiliencia: Estadistico
    frac_entregado: float
    frac_rescatado: float
    frac_perdido: float
    pct_desvios: float
    pct_desvios_innecesarios: float


@dataclass
class ComparacionPar:
    a: EstrategiaId
    b: EstrategiaId
    estadistico_w: float
    p_ajustado_holm: float | None  # null si Wilcoxon no pudo calcularse (desde 1.3.0)
    tamano_efecto_r: float
    pct_gana_a: float
    motivo_sin_p: str | None = None  # por qué p_ajustado_holm es null (CLAUDE.md §7)


@dataclass
class PruebaEscenario:
    producto: ProductoId
    escenario: EscenarioId
    indicador: str  # "valor_recuperado_pct", ...
    friedman_chi2: float | None
    friedman_p: float | None
    kendall_w: float | None
    pares: list[ComparacionPar]
    motivo_sin_p: str | None = None  # por qué friedman_p es null (CLAUDE.md §7, desde 1.3.0)


@dataclass
class ResultadoExperimento:
    producto: ProductoId
    replicas: int
    semilla_base: int
    celdas: list[CeldaExperimento]
    pruebas: list[PruebaEscenario]
    version: str = CONTRACT_VERSION


@dataclass
class ViajeConfianza:
    n: int
    escenario: EscenarioId
    confianza: float  # C_n antes del viaje
    accion_recomendada: Accion | None
    aceptada: bool | None
    acierto: bool | None  # A_n ex ante (actualiza C; CLAUDE.md §3.6)
    acierto_ex_post: bool | None = None  # A_n con la duración real (solo para comparar; desde 1.7.0)


@dataclass
class CampanaConfianza:
    producto: ProductoId
    tau_c_viajes: float
    confianza_inicial: float
    viajes: list[ViajeConfianza]
    confianza_final: float
    tasa_acierto_agente: float
    version: str = CONTRACT_VERSION


# --------------------------------------------------------------------------------------
# Telemetría emulada (Fase 3) — lo que publicaría el vehículo por MQTT
# --------------------------------------------------------------------------------------


@dataclass
class MensajeTelemetria:
    lote_id: str
    t_h: float
    x_km: float
    lat: float
    lon: float
    temp_c: float
    q: float
    q_est: float
    alerta: bool
    humedad_pct: float | None = None
    topico: str = "desviolab/lote/telemetria"


# --------------------------------------------------------------------------------------
# Asistente conversacional de la Sala IA (T-47, CLAUDE.md §6). No recomienda ni decide.
# --------------------------------------------------------------------------------------

FuenteRespuestaSala = Literal["llm", "plantilla"]


@dataclass
class SesionSala:
    """Salida de POST /api/sesiones (1.8.0): sesión interactiva emitida por el servidor."""

    sesion_id: str  # 256 bits aleatorios en base64url; se envía en X-Sesion-DesvioLab
    expira_en_s: int  # caducidad por inactividad
    preguntas_por_sesion: int  # cupo del asistente en esta sesión
    version: str = CONTRACT_VERSION


@dataclass
class PreguntaSala:
    """Entrada de POST /api/sala/preguntar."""

    run_id: str
    t_h: float  # instante que pide la web; el backend lo limita al ciclo pendiente
    sesion_id: str  # sesión emitida por POST /api/sesiones (1.8.0; límite de preguntas por sesión)
    pregunta: str  # 1–500 caracteres


@dataclass
class RespuestaSala:
    """Salida del asistente. `t_h` es el instante del contexto que se usó."""

    run_id: str
    t_h: float
    ciclo: int | None  # ciclo de decisión pendiente (índice desde 0) o None
    respuesta: str
    fuente: FuenteRespuestaSala  # "plantilla" = modo sin IA (respuesta predefinida)
    modelo: str | None
    desde_cache: bool
    preguntas_restantes: int
    # chat_deshabilitado | sin_clave | url_invalida | limite_sesion | error_proveedor
    # | respuesta_no_verificada (CL-IA-05: el LLM respondió, pero la validación la rechazó) | None
    motivo_plantilla: str | None = None
    version: str = CONTRACT_VERSION


# --------------------------------------------------------------------------------------
# Serialización
# --------------------------------------------------------------------------------------

T = TypeVar("T")


class ContratoInvalido(ValueError):
    pass


def _revisar_finito(obj: Any, ruta: str = "$") -> None:
    if isinstance(obj, float) and not math.isfinite(obj):
        raise ContratoInvalido(f"{ruta}: valor no finito ({obj}); usar None")
    if isinstance(obj, dict):
        for k, v in obj.items():
            _revisar_finito(v, f"{ruta}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _revisar_finito(v, f"{ruta}[{i}]")


def a_dict(obj: Any) -> dict:
    if not is_dataclass(obj):
        raise TypeError("a_dict espera una instancia de dataclass")
    d = asdict(obj)
    _revisar_finito(d)
    return d


def a_json(obj: Any, **kwargs: Any) -> str:
    kwargs.setdefault("ensure_ascii", False)
    return json.dumps(a_dict(obj), allow_nan=False, **kwargs)


def _convertir(tipo: Any, valor: Any, ruta: str) -> Any:
    origen = get_origin(tipo)
    if tipo is Any:
        return valor
    if origen in (Union, types.UnionType):
        args = get_args(tipo)
        if valor is None:
            if type(None) in args:
                return None
            raise ContratoInvalido(f"{ruta}: null no permitido")
        no_nulos = [a for a in args if a is not type(None)]
        ultimo: Exception | None = None
        for a in no_nulos:
            try:
                return _convertir(a, valor, ruta)
            except (ContratoInvalido, TypeError) as e:
                ultimo = e
        raise ContratoInvalido(f"{ruta}: {ultimo}")
    if origen is Literal:
        if valor not in get_args(tipo):
            raise ContratoInvalido(f"{ruta}: {valor!r} no está en {get_args(tipo)}")
        return valor
    if origen is list:
        if not isinstance(valor, list):
            raise ContratoInvalido(f"{ruta}: se esperaba lista")
        (sub,) = get_args(tipo)
        return [_convertir(sub, v, f"{ruta}[{i}]") for i, v in enumerate(valor)]
    if isinstance(tipo, type) and is_dataclass(tipo):
        return desde_dict(tipo, valor, ruta)
    if tipo is bool:
        if not isinstance(valor, bool):
            raise ContratoInvalido(f"{ruta}: se esperaba bool")
        return valor
    if tipo is int:
        if isinstance(valor, bool) or not isinstance(valor, int):
            raise ContratoInvalido(f"{ruta}: se esperaba int")
        return valor
    if tipo is float:
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise ContratoInvalido(f"{ruta}: se esperaba número")
        if not math.isfinite(valor):
            raise ContratoInvalido(f"{ruta}: valor no finito")
        return float(valor)
    if tipo is str:
        if not isinstance(valor, str):
            raise ContratoInvalido(f"{ruta}: se esperaba str")
        return valor
    return valor


def desde_dict(cls: type[T], datos: Any, ruta: str = "$") -> T:
    """Construye y valida un contrato a partir de un dict (p. ej. JSON de la web o del LLM)."""
    if not isinstance(datos, dict):
        raise ContratoInvalido(f"{ruta}: se esperaba objeto para {cls.__name__}")
    pistas = get_type_hints(cls)
    nombres = {f.name for f in fields(cls)}  # type: ignore[arg-type]
    extra = set(datos) - nombres
    if extra:
        raise ContratoInvalido(f"{ruta}: campos desconocidos en {cls.__name__}: {sorted(extra)}")
    kwargs = {}
    for f in fields(cls):  # type: ignore[arg-type]
        if f.name in datos:
            kwargs[f.name] = _convertir(pistas[f.name], datos[f.name], f"{ruta}.{f.name}")
    try:
        return cls(**kwargs)
    except TypeError as e:  # faltan campos obligatorios
        raise ContratoInvalido(f"{ruta}: {e}") from e


def desde_json(cls: type[T], texto: str) -> T:
    return desde_dict(cls, json.loads(texto))


__all__ = [n for n in dir() if not n.startswith("_")]
