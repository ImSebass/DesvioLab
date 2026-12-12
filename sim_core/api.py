"""API HTTP con FastAPI que expone los contratos de `sim_core` para el sitio web (TABLERO.md A15 y §3.2).

Endpoints (base `/api`):
- GET  `/api/salud`                  -> `{"ok": True, "version": CONTRACT_VERSION}`
- GET  `/api/parametros`             -> `ParametrosProducto[]`
- POST `/api/simular`                -> `ResultadoCorrida`
- GET  `/api/corridas`               -> `ResumenCorrida[]`
- GET  `/api/corridas/{run_id}`      -> `ResultadoCorrida`
- GET  `/api/experimentos/{producto}`-> `ResultadoExperimento`
- GET  `/api/confianza/{producto}`   -> `CampanaConfianza`
- POST `/api/agente/recomendar`      -> `RecomendacionAgente`
- POST `/api/sesiones`               -> `SesionSala` (1.8.0)
- POST `/api/decision`               -> `ResultadoCorrida` (cabecera X-Sesion-DesvioLab obligatoria)
- POST `/api/sala/preguntar`         -> `RespuestaSala` (sesión emitida por el servidor)
- GET  `/api/telemetria/{run_id}`    -> `MensajeTelemetria[]`

DL-04 (H-01, H-12, H-20): las decisiones humanas viven en la sesión, nunca en la corrida global; el servidor
fija la acción, el actor y el escalamiento (el navegador solo dice si aceptó); hay límite de solicitudes por
cliente, de tamaño del cuerpo, de sesiones y de simulaciones simultáneas.
"""

from __future__ import annotations

import dataclasses
import ipaddress
import logging
import math
import os
import re
from collections import OrderedDict
from threading import BoundedSemaphore, Lock, RLock
from typing import Any

from sim_core import contracts as c
from sim_core.agent_llm import VAR_PERMITIR_LLM, cargar_env, llm_permitido
from sim_core.agent_surrogate import recomendar_sustituto
from sim_core.asistente import AsistenteSala
from sim_core.entorno import en_modo_pruebas
from sim_core.experiments import ejecutar_experimento
from sim_core.export import RUTA_DATA_WEB_DEFAULT, config_corrida_referencia
from sim_core.params import (
    ESCALAMIENTO_DIST_PAMPLONA_KM,
    ESCALAMIENTO_TIEMPO_MAX_H,
    L_KM,
    L_P_KM,
    MODO_RECHAZO_OPERADOR_DEFAULT,
    REPLICA_MAX,
    SEMILLA_BASE_DEFAULT,
)
from sim_core.params import PRODUCTOS as CATALOGO_PRODUCTOS
from sim_core.sesiones import (
    ContadorChatClienteDia,
    GestorSesiones,
    LimitadorSolicitudes,
    LimiteExcedido,
    ServidorOcupado,
    SesionInteractiva,
    SesionInvalida,
    max_chat_cliente_dia,
    modo_reloj_decisiones,
    segundos_reales_por_hora_sim,
    tolerancia_reloj_s,
)
from sim_core.simulate import resumir_corrida, simular
from sim_core.strategies import accion_segun_respuesta
from sim_core.telemetry import generar_telemetria
from sim_core.trust import simular_campana_confianza

_log = logging.getLogger(__name__)

try:  # FastAPI resuelve las anotaciones de los endpoints en el ámbito del módulo
    from fastapi import Request
except ImportError:  # sin el extra `api`, el gestor sigue disponible
    Request = Any  # type: ignore[assignment,misc]

_PATRON_RUN_ID = re.compile(r"^(fresa|lechuga|res|pollo)-(D[0-4])-(E1|E2R|E2|E3)-r(\d+)$")

# T-07: máximo de corridas que guarda el gestor en memoria (LRU; las más antiguas salen primero)
MAX_CORRIDAS_MEMORIA = 500
# T-60: despliegue con la web en otro dominio (GitHub Pages) y la API en un servidor gratuito (Render)
VAR_CORS_ORIGENES = "DESVIOLAB_CORS_ORIGENES"
VAR_MAX_CORRIDAS = "DESVIOLAB_MAX_CORRIDAS"
VAR_MAX_SIMULACIONES = "DESVIOLAB_MAX_SIMULACIONES"
# CL-01 (auditoría externa Claude, 2026-12-12): tope de pasos de integración por simulación en la API pública.
# Sin él, una corrida de 20 000 pasos (el máximo de `validar_config_corrida`) retiene ~12 MB y devuelve ~6 MB de
# JSON, y unas decenas de ellas agotan los 512 MB de Render Free. 1440 pasos = 360 h con dt = 0,25 h (5 veces el
# horizonte de 72 h del caso base). Los scripts locales siguen admitiendo 20 000 pasos.
VAR_MAX_PASOS_API = "DESVIOLAB_MAX_PASOS_API"
MAX_PASOS_API = 1440
# CL-01: la LRU también se acota por puntos de serie retenidos (una corrida base de 72 h tiene unos 291)
PUNTOS_POR_CORRIDA_PRESUPUESTO = 320
ORIGENES_LOCALES = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
)
# Un origen es esquema://host[:puerto], sin ruta ni comodines («*» no se acepta: la API no lo necesita)
_PATRON_ORIGEN = re.compile(r"^https?://[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?(?::\d{1,5})?$")
# Mínimo de corridas en memoria: las 81 del precalentado más margen para la Sala
MIN_CORRIDAS_MEMORIA = 100
# DL-04: cabecera de la sesión interactiva, tamaño máximo del cuerpo y simulaciones simultáneas
CABECERA_SESION = "X-Sesion-DesvioLab"
MAX_BYTES_CUERPO = 64 * 1024
MAX_SIMULACIONES_SIMULTANEAS = 2
ESPERA_SIMULACION_S = 30.0
# Costo en fichas de cada solicitud (cubeta por cliente, sim_core/sesiones.py)
COSTO_SOLICITUD = {"/api/simular": 10, "/api/decision": 10, "/api/sala/preguntar": 5, "/api/sesiones": 20}
_TOL_IDEMPOTENCIA_H = 1e-6
# AI-02: leer una corrida o su telemetría que no está en memoria la simula, así que cuesta como simular
_RUTAS_SIMULACION_BAJO_DEMANDA = ("/api/corridas/", "/api/telemetria/")
_RUTAS_BATCH = (("/api/experimentos/", "experimentos"), ("/api/confianza/", "confianza"))


def costo_solicitud(ruta: str, gestor: GestorSimulacionAPI) -> int:
    """Fichas que consume una solicitud: las de COSTO_SOLICITUD, o las de simular si una lectura simulará."""
    for prefijo in _RUTAS_SIMULACION_BAJO_DEMANDA:
        if ruta.startswith(prefijo):
            run_id = ruta[len(prefijo) :]
            with gestor.candado:
                en_memoria = run_id in gestor.corridas
            return 1 if en_memoria else COSTO_SOLICITUD["/api/simular"]
    for prefijo, carpeta in _RUTAS_BATCH:
        if ruta.startswith(prefijo):
            producto = ruta[len(prefijo) :]
            if producto not in CATALOGO_PRODUCTOS:
                return 1
            with gestor.candado:
                en_memoria = (
                    producto in gestor.experimentos_cache
                    if carpeta == "experimentos"
                    else producto in gestor.confianza_cache
                )
            if en_memoria:
                return 1
            archivo = RUTA_DATA_WEB_DEFAULT / carpeta / f"{producto}.json"
            return 1 if archivo.exists() else COSTO_SOLICITUD["/api/simular"]
    return COSTO_SOLICITUD.get(ruta, 1)


def origenes_cors() -> list[str]:
    """Orígenes con permiso CORS: DESVIOLAB_CORS_ORIGENES (separados por coma) y locales de Vite.

    Detrás de un proxy en producción (`DESVIOLAB_CONFIAR_PROXY=1`) con `DESVIOLAB_CORS_ORIGENES` válido, o
    si `DESVIOLAB_CORS_INCLUIR_LOCALES=0`, se omiten los orígenes localhost.
    """
    extra = [
        o.strip().rstrip("/")
        for o in os.environ.get(VAR_CORS_ORIGENES, "").split(",")
        if _PATRON_ORIGEN.match(o.strip().rstrip("/"))
    ]
    incluir_locales_env = os.environ.get("DESVIOLAB_CORS_INCLUIR_LOCALES", "").strip()
    if incluir_locales_env == "0":
        incluir_locales = False
    elif incluir_locales_env == "1":
        incluir_locales = True
    else:
        incluir_locales = not (extra and os.environ.get("DESVIOLAB_CONFIAR_PROXY", "").strip() == "1")
    origenes = list(ORIGENES_LOCALES) if incluir_locales else []
    for origen in extra:
        if origen not in origenes:
            origenes.append(origen)
    return origenes


def max_corridas_entorno() -> int:
    """Límite de la LRU desde DESVIOLAB_MAX_CORRIDAS (servidores con poca memoria); si no es válido, 500."""
    try:
        valor = int(os.environ.get(VAR_MAX_CORRIDAS, "").strip())
    except ValueError:
        return MAX_CORRIDAS_MEMORIA
    return valor if MIN_CORRIDAS_MEMORIA <= valor <= MAX_CORRIDAS_MEMORIA else MAX_CORRIDAS_MEMORIA


def max_simulaciones_entorno() -> int:
    """Concurrencia máxima en DESVIOLAB_MAX_SIMULACIONES (1–64); defecto MAX_SIMULACIONES_SIMULTANEAS."""
    try:
        valor = int(os.environ.get(VAR_MAX_SIMULACIONES, "").strip())
    except ValueError:
        return MAX_SIMULACIONES_SIMULTANEAS
    return valor if 1 <= valor <= 64 else MAX_SIMULACIONES_SIMULTANEAS


def max_pasos_api_entorno() -> int:
    """CL-01: pasos máximos por simulación en la API (DESVIOLAB_MAX_PASOS_API, 288–20000); defecto 1440."""
    try:
        valor = int(os.environ.get(VAR_MAX_PASOS_API, "").strip())
    except ValueError:
        return MAX_PASOS_API
    return valor if 288 <= valor <= 20000 else MAX_PASOS_API


class ColisionRunId(Exception):
    """Otra configuración ya ocupa este run_id (colisión del sufijo -x{hash8}, CLAUDE.md §5) → 409."""

    def __init__(self, run_id: str) -> None:
        super().__init__(run_id)
        self.run_id = run_id


class RecursoNoEncontrado(Exception):
    """Recurso pedido por la API que no existe (→ 404). Un KeyError interno es un 500."""

    def __init__(self, recurso: str) -> None:
        super().__init__(recurso)
        self.recurso = recurso


def _validar_entrada(tipo: type[Any], cuerpo: Any) -> Any:
    try:
        return c.desde_dict(tipo, cuerpo)
    except OverflowError as exc:
        raise c.ContratoInvalido("Un número excede el rango admitido") from exc


def _validar_estado_agente(estado: c.EstadoAgente) -> None:
    if estado.producto not in CATALOGO_PRODUCTOS:
        raise c.ContratoInvalido(f"Producto inválido: {estado.producto!r}")
    for nombre in (
        "q",
        "q_est",
        "q_est_reporte",
        "q_en_pamplona",
        "q_d",
        "q_min_e",
        "q_min_d",
        "alpha",
        "c_actual",
        "fraccion_aceptada_pamplona",
    ):
        val = getattr(estado, nombre)
        if val is not None and (not math.isfinite(float(val)) or not (0.0 <= float(val) <= 1.0)):
            raise c.ContratoInvalido(f"{nombre} debe estar entre 0 y 1")
    for nombre, minimo, maximo in (
        ("t_h", 0.0, 720.0),
        ("x_km", 0.0, L_KM + 1e-6),
        ("distancia_a_pamplona_km", 0.0, L_KM + 1e-6),
        ("distancia_a_bucaramanga_km", 0.0, L_KM + 1e-6),
        ("temp_c", -50.0, 100.0),
        ("k_h", 0.0, 10.0),
        ("v0_kmh", 1e-6, 300.0),
        ("costo_desvio", 0.0, 10.0),
    ):
        val = float(getattr(estado, nombre))
        if not math.isfinite(val) or not (minimo <= val <= maximo):
            raise c.ContratoInvalido(f"{nombre} fuera del rango físico admitido")


class GestorSimulacionAPI:
    """Almacén en memoria con generación bajo demanda y soporte de decisiones interactivas."""

    def __init__(
        self,
        precalentar: bool = True,
        max_corridas: int = MAX_CORRIDAS_MEMORIA,
        asistente: AsistenteSala | None = None,
        sesiones: GestorSesiones | None = None,
        max_simulaciones: int = MAX_SIMULACIONES_SIMULTANEAS,
        max_pasos: int | None = None,
    ) -> None:
        self.candado = RLock()
        # DL-04 (H-01): las decisiones humanas viven en sesiones aisladas, no en la corrida global
        self.sesiones = sesiones or GestorSesiones()
        self._simulaciones = BoundedSemaphore(max(1, int(max_simulaciones)))
        self.parametros = dict(CATALOGO_PRODUCTOS)
        self.max_corridas = int(max_corridas)
        # CL-01: tope de pasos por simulación y presupuesto de puntos de serie retenidos en la LRU
        self.max_pasos = int(max_pasos) if max_pasos is not None else max_pasos_api_entorno()
        self.max_puntos = self.max_corridas * PUNTOS_POR_CORRIDA_PRESUPUESTO
        self._puntos = 0
        self.corridas: OrderedDict[str, c.ResultadoCorrida] = OrderedDict()
        self.experimentos_cache: dict[c.ProductoId, c.ResultadoExperimento] = {}
        self.confianza_cache: dict[c.ProductoId, c.CampanaConfianza] = {}
        self._candados_batch: dict[tuple[str, str], Lock] = {}
        self._chat_por_cliente = ContadorChatClienteDia()
        # T-47: asistente conversacional de la Sala IA (no decide ni cambia corridas)
        self.asistente = asistente or AsistenteSala()

        if precalentar:
            self._precalentar_corridas_base()

    def _precalentar_corridas_base(self) -> None:
        for prod in c.PRODUCTOS:
            for esc in c.ESCENARIOS:
                for est in c.ESTRATEGIAS:
                    cfg = c.ConfigCorrida(
                        producto=prod,  # type: ignore[arg-type]
                        escenario=esc,  # type: ignore[arg-type]
                        estrategia=est,  # type: ignore[arg-type]
                        semilla=SEMILLA_BASE_DEFAULT,
                        replica=0,
                    )
                    self._guardar(simular(cfg))

        # Corrida de referencia fresa-D3-E3-r007 usada por las vistas de ejemplo (semilla 42 + 7)
        self._guardar(simular(config_corrida_referencia()))

    def _simular(self, config: c.ConfigCorrida, **opciones: Any) -> c.ResultadoCorrida:
        """H-12: como máximo `max_simulaciones` a la vez; si no hay hueco en 30 s, 503."""
        if not self._simulaciones.acquire(timeout=ESPERA_SIMULACION_S):
            raise ServidorOcupado("El simulador está ocupado; inténtalo de nuevo en unos segundos")
        try:
            return simular(config, **opciones)
        finally:
            self._simulaciones.release()

    def crear_sesion(self, cliente: str) -> c.SesionSala:
        sesion = self.sesiones.crear(cliente)
        return c.SesionSala(
            sesion_id=sesion.sesion_id,
            expira_en_s=int(self.sesiones.ttl_s),
            preguntas_por_sesion=self.asistente._limite(),
        )

    def _verificar_sin_colision(self, corrida: c.ResultadoCorrida) -> None:
        """Una corrida nunca reemplaza a otra con distinta configuración (FIX02, CLAUDE.md §5)."""
        previa = self.corridas.get(corrida.run_id)
        if previa is not None and previa.config != corrida.config:
            raise ColisionRunId(corrida.run_id)

    def _guardar(self, corrida: c.ResultadoCorrida) -> None:
        """Guarda la corrida como la más reciente y expulsa las más antiguas por encima del límite."""
        with self.candado:
            self._verificar_sin_colision(corrida)
            previa = self.corridas.get(corrida.run_id)
            if previa is not None:
                self._puntos -= len(previa.serie)
            self.corridas[corrida.run_id] = corrida
            self._puntos += len(corrida.serie)
            self.corridas.move_to_end(corrida.run_id)
            # CL-01: expulsa por número de corridas y por puntos retenidos; la recién guardada siempre queda
            while len(self.corridas) > 1 and (
                len(self.corridas) > self.max_corridas or self._puntos > self.max_puntos
            ):
                _, expulsada = self.corridas.popitem(last=False)
                self._puntos -= len(expulsada.serie)

    def ejecutar_simulacion(
        self, config: c.ConfigCorrida, sesion_id: str | None = None
    ) -> c.ResultadoCorrida:
        if config.usar_llm and not llm_permitido():
            raise c.ContratoInvalido(
                f"usar_llm=true está deshabilitado en la API; se habilita con {VAR_PERMITIR_LLM}=1"
            )
        pasos = config.tf_h / config.dt_h if config.dt_h > 0 else math.inf
        if pasos > self.max_pasos:
            raise c.ContratoInvalido(
                f"La API admite como máximo {self.max_pasos} pasos por simulación (tf_h / dt_h); "
                "para corridas más largas usa sim_core en local"
            )
        sesion = self.sesiones.obtener(sesion_id) if sesion_id else None
        corrida = self._simular(config)
        with self.candado:
            self._verificar_sin_colision(corrida)
            self._guardar(corrida)
        if sesion is not None:
            # Simular de nuevo la misma corrida reinicia SOLO las decisiones de esta sesión (CLAUDE.md §6)
            with sesion.candado:
                if sesion.presentado_en(corrida.run_id, 0) is not None:
                    # RC3-02 (riesgo residual): volver a cargar el lote reinicia sus decisiones y el reloj
                    # del ciclo 0. Queda registrado para que el moderador lo vea en el protocolo.
                    _log.info(
                        "sesión reinicia la corrida %s: se descartan sus decisiones y el reloj",
                        corrida.run_id,
                    )
                sesion.reiniciar(corrida.run_id)
                sesion.guardar(corrida, [], [])
                # rc.3 (AI-06): la sesión recibe ahora el primer ciclo de esta corrida
                sesion.presentar(corrida.run_id, 0, self.sesiones.reloj())
        return corrida

    def obtener_corrida(self, run_id: str) -> c.ResultadoCorrida:
        with self.candado:
            if run_id in self.corridas:
                self.corridas.move_to_end(run_id)
                return self.corridas[run_id]

        # Si el run_id sigue el formato canónico producto-Dx-Ey-rNNN, simularlo bajo demanda
        m = _PATRON_RUN_ID.match(run_id)
        if m:
            prod, esc, est, rep_str = m.groups()
            rep = int(rep_str)
            if rep > REPLICA_MAX:
                raise RecursoNoEncontrado(run_id)
            cfg = c.ConfigCorrida(
                producto=prod,  # type: ignore[arg-type]
                escenario=esc,  # type: ignore[arg-type]
                estrategia=est,  # type: ignore[arg-type]
                semilla=SEMILLA_BASE_DEFAULT + rep,
                replica=rep,
            )
            corrida = self._simular(cfg)
            self._guardar(corrida)
            return corrida

        raise RecursoNoEncontrado(run_id)

    def listar_corridas(
        self,
        producto: c.ProductoId | None = None,
        escenario: c.EscenarioId | None = None,
        estrategia: c.EstrategiaId | None = None,
    ) -> list[c.ResumenCorrida]:
        with self.candado:
            return [
                resumir_corrida(r)
                for r in self.corridas.values()
                if (producto is None or r.config.producto == producto)
                and (escenario is None or r.config.escenario == escenario)
                and (estrategia is None or r.config.estrategia == estrategia)
            ]

    def aplicar_decision(self, decision: c.DecisionOperador, sesion_id: str | None) -> c.ResultadoCorrida:
        """Agrega la decisión humana al siguiente ciclo de la corrida **de esta sesión** y la re-simula.

        DL-04: la corrida global (`run_id`) no cambia; dos sesiones del mismo lote no se afectan. Repetir
        una decisión ya registrada devuelve la corrida confirmada (idempotente, también con
        `accion_recomendada = null`; I5 del lote 5). Si la decisión no corresponde al siguiente ciclo,
        `simular` la rechaza (ContratoInvalido → 422) y no se registra.
        """
        sesion = self.sesiones.obtener(sesion_id)
        ahora = self.sesiones.reloj()  # antes de esperar turno en el simulador (la espera no es del operador)
        with sesion.candado:
            actual_sesion = sesion.corridas.get(decision.lote_id)
        base = actual_sesion if actual_sesion is not None else self.obtener_corrida(decision.lote_id)
        with sesion.candado:
            actual = sesion.corridas.get(decision.lote_id, base)
            previas = sesion.decisiones.get(decision.lote_id, [])
            previas_declaradas = sesion.declaradas.get(decision.lote_id, [])
            if any(self._misma_decision(decision, previa) for previa in previas) or any(
                self._misma_decision(decision, decl) for decl in previas_declaradas
            ):
                return actual
            k = len(previas)
            acotada = self._acotar_instante(sesion, actual, decision, k, ahora)
            normalizada = self._normalizar_respuesta(actual, acotada, k)
            lista = [*previas, normalizada]
            lista_declaradas = [*previas_declaradas, decision]
            corrida_actualizada = self._simular(actual.config, decisiones_operador=lista)
            sesion.guardar(corrida_actualizada, lista, declaradas=lista_declaradas)
            # rc.3 (AI-06): el ciclo siguiente se entrega con esta respuesta
            sesion.presentar(corrida_actualizada.run_id, k + 1, self.sesiones.reloj())
            return corrida_actualizada

    @staticmethod
    def _acotar_instante(
        sesion: SesionInteractiva,
        corrida: c.ResultadoCorrida,
        decision: c.DecisionOperador,
        k: int,
        ahora: float,
    ) -> c.DecisionOperador:
        """Autoridad temporal del servidor sobre el instante de la decisión (rc.3, AI-06; CLAUDE.md §6).

        El reloj de la Sala es del navegador (1 s real = 1 min simulado). El servidor anota cuándo entregó
        el ciclo k a la sesión (al simular con sesión, al responder una pregunta o al aplicar la decisión
        k − 1) y mide con su propio reloj el retardo transcurrido r_srv:

        - el ciclo debe haberse entregado en esta sesión (si no, 422);
        - si el retardo declarado difiere de r_srv en más que la tolerancia de red, cuenta r_srv: el
          instante del navegador es una propuesta y el registrado es el del servidor (auditoría de rc.3,
          RC3-01: un reloj de la Sala que arrancó en otro momento no debe dar 422 a un participante honesto);
        - si en el reloj del servidor ya pasaron 2 h simuladas, el supervisor aplica la recomendación a
          las 2 h exactas, diga lo que diga el navegador (RC3-03).

        El ciclo y su t_alerta_h los valida `simular` (±0,01 h). Con DESVIOLAB_RELOJ_DECISIONES=cliente
        (protocolos guiados por un moderador, solo en local) no se aplica este control.
        """
        if modo_reloj_decisiones() == "cliente":
            return decision
        presentado = sesion.presentado_en(corrida.run_id, k)
        if presentado is None:
            raise c.ContratoInvalido(
                f"El ciclo de decisión {k} no se entregó en esta sesión: carga la corrida en la Sala "
                "(o consulta al asistente) antes de decidir"
            )
        escala = segundos_reales_por_hora_sim()
        tolerancia_h = tolerancia_reloj_s() / escala
        maximo_h = max(0.0, corrida.config.tf_h - decision.t_alerta_h)
        r_srv = min(max(0.0, ahora - presentado) / escala, maximo_h)
        r_cli = decision.t_decision_h - decision.t_alerta_h
        plazo_h = min(ESCALAMIENTO_TIEMPO_MAX_H, maximo_h)
        if r_srv >= ESCALAMIENTO_TIEMPO_MAX_H - 1e-9:
            retardo = plazo_h
        elif abs(r_cli - r_srv) <= tolerancia_h + 1e-9:
            return decision
        else:
            retardo = r_srv
        _log.info(
            "instante de decisión acotado por el servidor: declarado %.4f h, registrado %.4f h",
            r_cli,
            retardo,
        )
        return dataclasses.replace(
            decision, t_decision_h=decision.t_alerta_h + retardo, retardo_h=round(retardo, 6)
        )

    @staticmethod
    def _misma_decision(nueva: c.DecisionOperador, registrada: c.DecisionOperador) -> bool:
        """I5: un reintento se reconoce por su ciclo y su respuesta, antes de inferir nada del ciclo siguiente."""
        if abs(nueva.t_alerta_h - registrada.t_alerta_h) > _TOL_IDEMPOTENCIA_H:
            return False
        if abs(nueva.t_decision_h - registrada.t_decision_h) > _TOL_IDEMPOTENCIA_H:
            return False
        if nueva.accion_recomendada not in (None, registrada.accion_recomendada):
            return False
        if nueva.aceptada is not None:
            return nueva.aceptada == registrada.aceptada
        return nueva.accion_tomada == registrada.accion_tomada

    @staticmethod
    def _normalizar_respuesta(
        corrida: c.ResultadoCorrida, decision: c.DecisionOperador, k: int
    ) -> c.DecisionOperador:
        """El servidor es la autoridad de la acción, el actor y el escalamiento (DL-07, H-11).

        - T-48 (CLAUDE.md §6): con `aceptada`, la acción la fija el servidor con el modo por defecto.
        - Escalamiento: si el ciclo se abrió con el camión a menos de 10 km **antes** de Pamplona
          (X < L_P), responde el supervisor; si la respuesta llega a las 2 h o más, el supervisor aplica la
          recomendación (CLAUDE.md §6). Después de pasar Pamplona no hay escalamiento por cercanía.
        - La confianza la pone el simulador (C_n de la corrida), nunca el navegador.
        """
        recomendada = decision.accion_recomendada
        if recomendada is None and k < len(corrida.decisiones):
            recomendada = corrida.decisiones[k].accion_recomendada
        if recomendada is None:
            raise c.ContratoInvalido("La decisión no tiene una recomendación a la que responder")
        retardo = max(0.0, decision.t_decision_h - decision.t_alerta_h)
        puntos = [p for p in corrida.serie if p.t_h <= decision.t_alerta_h + 1e-9] or corrida.serie[:1]
        x_alerta = puntos[-1].x_km
        cerca = x_alerta < L_P_KM and (L_P_KM - x_alerta) <= ESCALAMIENTO_DIST_PAMPLONA_KM + 1e-7
        aceptada = decision.aceptada
        if retardo >= ESCALAMIENTO_TIEMPO_MAX_H - 1e-9:
            actor, motivo, aceptada = "supervisor", "sin_respuesta_2h", True
        elif cerca:
            actor, motivo, aceptada = "supervisor", "a_menos_de_10km_pamplona", True
        else:
            actor, motivo = "operador", None
        if aceptada is None:
            accion = decision.accion_tomada
        else:
            accion = accion_segun_respuesta(recomendada, aceptada, MODO_RECHAZO_OPERADOR_DEFAULT)
        return dataclasses.replace(
            decision,
            accion_recomendada=recomendada,
            accion_tomada=accion,
            aceptada=aceptada,
            actor=actor,  # type: ignore[arg-type]
            escalado=actor == "supervisor",
            motivo_escalamiento=motivo,  # type: ignore[arg-type]
            retardo_h=round(retardo, 6),
            confianza_operador=None,
        )

    def _candado_lote(self, tipo: str, producto: str) -> Lock:
        with self.candado:
            clave = (tipo, producto)
            candado = self._candados_batch.get(clave)
            if candado is None:
                candado = Lock()
                self._candados_batch[clave] = candado
            return candado

    def obtener_experimento(self, producto: c.ProductoId) -> c.ResultadoExperimento:
        if producto not in CATALOGO_PRODUCTOS:
            raise RecursoNoEncontrado(str(producto))
        with self.candado:
            if producto in self.experimentos_cache:
                return self.experimentos_cache[producto]
        with self._candado_lote("experimento", producto):
            with self.candado:
                if producto in self.experimentos_cache:
                    return self.experimentos_cache[producto]
            archivo = RUTA_DATA_WEB_DEFAULT / "experimentos" / f"{producto}.json"
            if archivo.exists():
                resultado = c.desde_json(c.ResultadoExperimento, archivo.read_text(encoding="utf-8"))
            else:
                if not self._simulaciones.acquire(timeout=ESPERA_SIMULACION_S):
                    raise ServidorOcupado("El simulador está ocupado; inténtalo de nuevo en unos segundos")
                try:
                    resultado = ejecutar_experimento(producto=producto)
                finally:
                    self._simulaciones.release()
            with self.candado:
                self.experimentos_cache[producto] = resultado
                return resultado

    def obtener_confianza(self, producto: c.ProductoId) -> c.CampanaConfianza:
        if producto not in CATALOGO_PRODUCTOS:
            raise RecursoNoEncontrado(str(producto))
        with self.candado:
            if producto in self.confianza_cache:
                return self.confianza_cache[producto]
        with self._candado_lote("confianza", producto):
            with self.candado:
                if producto in self.confianza_cache:
                    return self.confianza_cache[producto]
            archivo = RUTA_DATA_WEB_DEFAULT / "confianza" / f"{producto}.json"
            if archivo.exists():
                resultado = c.desde_json(c.CampanaConfianza, archivo.read_text(encoding="utf-8"))
            else:
                if not self._simulaciones.acquire(timeout=ESPERA_SIMULACION_S):
                    raise ServidorOcupado("El simulador está ocupado; inténtalo de nuevo en unos segundos")
                try:
                    resultado = simular_campana_confianza(producto=producto)
                finally:
                    self._simulaciones.release()
            with self.candado:
                self.confianza_cache[producto] = resultado
                return resultado

    def recomendar(self, estado: c.EstadoAgente) -> c.RecomendacionAgente:
        _validar_estado_agente(estado)
        return recomendar_sustituto(estado)

    def obtener_telemetria(self, run_id: str) -> list[c.MensajeTelemetria]:
        corrida = self.obtener_corrida(run_id)
        return generar_telemetria(corrida)

    def preguntar_sala(self, pregunta: c.PreguntaSala, *, cliente: str | None = None) -> c.RespuestaSala:
        """Responde en la Sala IA con el contexto del instante t (CLAUDE.md §6, T-47).

        Si la corrida de la sesión tiene un ciclo de decisión pendiente (el ciclo k tras k decisiones
        humanas), el contexto no pasa de su t_alerta_h aunque la web pida un instante posterior. La sesión
        debe ser una emitida por el servidor (H-02: el cupo no se renueva inventando identificadores).
        """
        sesion = self.sesiones.obtener(pregunta.sesion_id.strip())
        # CL-02: el tope diario por cliente se reserva de forma atómica antes de responder y se devuelve solo si
        # no hubo intento al proveedor. Los errores del proveedor también cuentan, como en el cupo global (RC3-06).
        reservado = bool(cliente) and self.asistente._permitido()
        dia_reserva: str | None = None
        if reservado:
            dia_reserva = self._chat_por_cliente.reservar(cliente, max_chat_cliente_dia())  # type: ignore[arg-type]
        try:
            respuesta = self._responder_sala(sesion, pregunta)
        except BaseException:
            if reservado:
                self._chat_por_cliente.devolver(cliente, dia_reserva)  # type: ignore[arg-type]
            raise
        intento_proveedor = (respuesta.fuente == "llm" and not respuesta.desde_cache) or (
            respuesta.motivo_plantilla in ("error_proveedor", "respuesta_no_verificada")
        )
        if reservado and not intento_proveedor:
            self._chat_por_cliente.devolver(cliente, dia_reserva)  # type: ignore[arg-type]
        return respuesta

    def _responder_sala(self, sesion: Any, pregunta: c.PreguntaSala) -> c.RespuestaSala:
        base = self.obtener_corrida(pregunta.run_id)
        with sesion.candado:
            corrida = sesion.corridas.get(base.run_id, base)
            humanas = len(sesion.decisiones.get(base.run_id, []))
        if not (0.0 <= pregunta.t_h <= corrida.config.tf_h):
            raise c.ContratoInvalido("t_h: debe estar dentro de [0, tf_h]")
        pendiente = (
            corrida.decisiones[humanas]
            if corrida.config.estrategia == "E3" and humanas < len(corrida.decisiones)
            else None
        )
        t_contexto = min(pregunta.t_h, pendiente.t_alerta_h) if pendiente is not None else pregunta.t_h
        respuesta = self.asistente.responder(
            corrida, pregunta, t_contexto=t_contexto, ciclo=humanas if pendiente is not None else None
        )
        if pendiente is not None:
            # rc.3 (AI-06): la sesión ve el ciclo pendiente desde esta respuesta
            with sesion.candado:
                sesion.presentar(base.run_id, humanas, self.sesiones.reloj())
        return respuesta


def _ip_valida(texto: str) -> str | None:
    """Normaliza una IP (v4 o v6, sin puerto ni zona); None si no lo es."""
    valor = texto.strip().strip('"')
    if valor.startswith("[") and "]" in valor:  # [v6]:puerto
        valor = valor[1 : valor.index("]")]
    elif valor.count(":") == 1:  # v4:puerto
        valor = valor.split(":", 1)[0]
    try:
        return str(ipaddress.ip_address(valor.split("%", 1)[0]))
    except ValueError:
        return None


def _par_es_proxy_interno(par: str | None) -> bool:
    """El par de la conexión es de una red privada o local: el proxy de la plataforma, no un cliente."""
    ip = _ip_valida(par or "")
    if ip is None:
        return False
    direccion = ipaddress.ip_address(ip)
    # 100.64.0.0/10 (espacio compartido, RFC 6598): redes internas de plataformas; `is_private` no lo incluye
    compartido = direccion.version == 4 and direccion in ipaddress.ip_network("100.64.0.0/10")
    return direccion.is_private or direccion.is_loopback or compartido


def proxies_de_confianza() -> int:
    """Saltos de proxy de confianza que AÑADEN su entrada a X-Forwarded-For (DESVIOLAB_PROXIES_DE_CONFIANZA, 1–5)."""
    try:
        valor = int(os.environ.get("DESVIOLAB_PROXIES_DE_CONFIANZA", "1").strip())
    except ValueError:
        return 1
    return valor if 1 <= valor <= 5 else 1


def _huella_ip(valor: str) -> str:
    import hashlib

    return hashlib.sha256(valor.strip().encode("utf-8")).hexdigest()[:8]


def _diagnosticar_cabeceras_ip(request: Request, par: str | None) -> None:
    """AS-01R: estructura de las cabeceras de IP en producción (DESVIOLAB_DIAGNOSTICO_XFF=1; solo huellas).

    Sirvió para hallar que Uvicorn reescribía el par con la entrada izquierda de X-Forwarded-For. Nunca
    registra una IP en claro: solo los 8 primeros caracteres hexadecimales de su SHA-256.
    """
    cabeceras = {}
    for nombre in ("x-forwarded-for", "cf-connecting-ip", "true-client-ip", "x-real-ip", "forwarded"):
        valor = request.headers.get(nombre)
        if valor is not None:
            cabeceras[nombre] = [_huella_ip(e) for e in valor.split(",")]
    logging.getLogger("desviolab.diagnostico_ip").warning(
        "diagnostico_ip par=%s par_interno=%s cabeceras=%s",
        _huella_ip(par or ""),
        _par_es_proxy_interno(par),
        cabeceras,
    )


def identidad_limites(ip: str) -> str:
    """CL-05: identidad de un cliente para los límites: IPv4 tal cual; IPv6 agrupada por su prefijo /64.

    Un hogar o un servidor con IPv6 suele recibir un /64 completo, así que contar cada dirección por
    separado permitía rotar direcciones y saltarse la cubeta, el tope de sesiones por cliente y el tope
    diario del chat. Las direcciones IPv4 mapeadas en IPv6 (::ffff:a.b.c.d) cuentan como su IPv4.
    """
    try:
        direccion = ipaddress.ip_address(ip)
    except ValueError:
        return ip
    if isinstance(direccion, ipaddress.IPv6Address):
        if direccion.ipv4_mapped is not None:
            return str(direccion.ipv4_mapped)
        return str(ipaddress.ip_network(f"{direccion}/64", strict=False))
    return str(direccion)


def cliente_de_solicitud(request: Request, confiar_proxy: bool) -> str:
    """Identidad del cliente (su IP, IPv6 agrupada por /64, CL-05) para los límites de uso y las sesiones.

    Se obtiene la IP del cliente para los límites de uso y las sesiones (DL-04; auditado en rc.3, AS-01).

    - Por defecto (`DESVIOLAB_CONFIAR_PROXY` distinto de 1): la dirección del par de la conexión. Las
      cabeceras se ignoran, así que un cliente no puede suplantar a otro.
    - Con `DESVIOLAB_CONFIAR_PROXY=1`, las cabeceras solo se leen si el par es una dirección privada o
      local (el proxy de la plataforma). Una conexión directa desde Internet con cabeceras falsas cuenta
      por su propia dirección.
    - `DESVIOLAB_CABECERA_IP_CLIENTE` (por ejemplo `cf-connecting-ip`): cabecera que escribe el borde de la
      plataforma y que el cliente no puede fijar. Tiene prioridad si trae una IP válida.
    - Si no, `X-Forwarded-For`: cada proxy **añade** a la derecha la dirección de quien le habló, así que
      la entrada de la izquierda la controla el cliente y nunca se usa. Se toma la entrada número
      `DESVIOLAB_PROXIES_DE_CONFIANZA` contando desde la derecha (por defecto 1), la que añadió el proxy
      de confianza más externo.
    - Un valor que no es una IP, o una cadena más corta que los saltos declarados, no se usa como
      identidad: cuenta el par (el proxy), que es la opción conservadora (comparten cubeta).
    """
    return identidad_limites(_ip_de_solicitud(request, confiar_proxy))


def _ip_de_solicitud(request: Request, confiar_proxy: bool) -> str:
    par = request.client.host if request.client else None
    respaldo = (par or "desconocido")[:64]
    if os.environ.get("DESVIOLAB_DIAGNOSTICO_XFF", "") == "1":
        _diagnosticar_cabeceras_ip(request, par)
    if not confiar_proxy or not _par_es_proxy_interno(par):
        return respaldo
    cabecera = os.environ.get("DESVIOLAB_CABECERA_IP_CLIENTE", "").strip().lower()
    if cabecera and cabecera != "x-forwarded-for":
        ip = _ip_valida(request.headers.get(cabecera, ""))
        if ip is not None:
            return ip
    xff = request.headers.get("x-forwarded-for", "")
    entradas = [e.strip() for e in xff.split(",")] if xff.strip() else []
    saltos = proxies_de_confianza()
    if len(entradas) < saltos:
        return respaldo
    return _ip_valida(entradas[-saltos]) or respaldo


def _registrar_manejadores_errores(app: Any) -> None:
    """Traduce las excepciones del dominio a respuestas HTTP con cuerpo `{"error": …}`."""
    from fastapi.exceptions import RequestValidationError
    from fastapi.responses import JSONResponse

    @app.exception_handler(c.ContratoInvalido)
    async def manejar_contrato_invalido(_request: Request, exc: c.ContratoInvalido) -> JSONResponse:
        return JSONResponse({"error": str(exc)}, status_code=422)

    @app.exception_handler(RequestValidationError)
    async def manejar_error_validacion(_request: Request, exc: RequestValidationError) -> JSONResponse:
        mensajes = [f"{'.'.join(str(loc) for loc in e['loc'])}: {e['msg']}" for e in exc.errors()]
        return JSONResponse({"error": " · ".join(mensajes)}, status_code=422)

    @app.exception_handler(Exception)
    async def manejar_error_interno(_request: Request, exc: Exception) -> JSONResponse:
        _log.exception("Error interno no controlado en la API: %s", exc)
        # T-17: el 500 del simulador lleva la cabecera de versión para que la web lo distinga de un
        # proxy sin backend y no cargue datos exportados en silencio.
        return JSONResponse(
            {"error": "Error interno del simulador"},
            status_code=500,
            headers={"X-Contract-Version": c.CONTRACT_VERSION},
        )

    @app.exception_handler(ColisionRunId)
    async def manejar_colision(_request: Request, exc: ColisionRunId) -> JSONResponse:
        return JSONResponse(
            {
                "error": f"Otra configuración ya ocupa el identificador {exc.run_id} (colisión del sufijo "
                "-x{hash8}); la corrida guardada no se modificó. Cambia algún valor de la configuración."
            },
            status_code=409,
        )

    @app.exception_handler(SesionInvalida)
    async def manejar_sesion(_request: Request, exc: SesionInvalida) -> JSONResponse:
        return JSONResponse({"error": f"{exc}. Abre una sesión nueva."}, status_code=401)

    @app.exception_handler(LimiteExcedido)
    async def manejar_limite(_request: Request, exc: LimiteExcedido) -> JSONResponse:
        return JSONResponse(
            {"error": str(exc)}, status_code=429, headers={"Retry-After": str(exc.reintentar_s)}
        )

    @app.exception_handler(ServidorOcupado)
    async def manejar_ocupado(_request: Request, exc: ServidorOcupado) -> JSONResponse:
        return JSONResponse({"error": str(exc)}, status_code=503, headers={"Retry-After": "10"})

    @app.exception_handler(RecursoNoEncontrado)
    async def manejar_no_encontrado(_request: Request, exc: RecursoNoEncontrado) -> JSONResponse:
        return JSONResponse({"error": f"No existe el recurso {exc.recurso}"}, status_code=404)


def create_app(
    gestor: GestorSimulacionAPI | None = None, limitador: LimitadorSolicitudes | None = None
) -> Any:
    from fastapi import Body, FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import JSONResponse

    if not en_modo_pruebas():
        cargar_env()

    datos = (
        gestor
        if gestor is not None
        else GestorSimulacionAPI(
            precalentar=True,
            max_corridas=max_corridas_entorno(),
            max_simulaciones=max_simulaciones_entorno(),
        )
    )
    app = FastAPI(title="DesvioLab API", version=c.CONTRACT_VERSION)

    limitador = limitador or LimitadorSolicitudes()
    confiar_proxy = os.environ.get("DESVIOLAB_CONFIAR_PROXY", "").strip() == "1"

    @app.middleware("http")
    async def limites_y_version(request: Request, call_next: Any) -> Any:
        ruta = request.url.path
        cabeceras = {"X-Contract-Version": c.CONTRACT_VERSION} if ruta.startswith("/api/") else {}
        if ruta.startswith("/api/") and request.method != "OPTIONS":
            largo = request.headers.get("content-length")
            if largo is not None and (
                not (largo.isascii() and largo.isdigit()) or int(largo) > MAX_BYTES_CUERPO
            ):
                return JSONResponse(
                    {"error": "Cuerpo de la solicitud demasiado grande"}, 413, headers=cabeceras
                )
            if largo is None and request.method in ("POST", "PUT", "PATCH"):
                # AI-01: un cuerpo sin Content-Length (por trozos) se lee con tope; nunca se analiza entero
                cuerpo = bytearray()
                async for trozo in request.stream():
                    cuerpo.extend(trozo)
                    if len(cuerpo) > MAX_BYTES_CUERPO:
                        return JSONResponse(
                            {"error": "Cuerpo de la solicitud demasiado grande"}, 413, headers=cabeceras
                        )
                request._body = bytes(cuerpo)  # lo que ya se leyó llega intacto a la ruta
            try:
                limitador.consumir(cliente_de_solicitud(request, confiar_proxy), costo_solicitud(ruta, datos))
            except LimiteExcedido as exc:
                return JSONResponse(
                    {"error": str(exc)}, 429, headers={**cabeceras, "Retry-After": str(exc.reintentar_s)}
                )
        try:
            response = await call_next(request)
        except Exception as exc:  # noqa: BLE001
            # CL-06: el manejador de Exception de Starlette corre fuera de CORSMiddleware, así que su 500 llegaba
            # al navegador sin Access-Control-Allow-Origin; la web (otro dominio) no podía leerlo y lo trataba
            # como «sin API» (lo que T-17 quería evitar). Aquí el 500 se forma dentro de la capa CORS.
            _log.exception("Error interno no controlado en la API: %s", exc)
            return JSONResponse({"error": "Error interno del simulador"}, 500, headers=cabeceras)
        for clave, valor in cabeceras.items():
            response.headers[clave] = valor
        return response

    # CORS se añade después para que envuelva también las respuestas 413/429 del límite
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origenes_cors(),
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", CABECERA_SESION],
        expose_headers=["X-Contract-Version", "Retry-After"],
    )

    _registrar_manejadores_errores(app)

    @app.get("/api/salud")
    def salud() -> dict[str, Any]:
        return {"ok": True, "version": c.CONTRACT_VERSION}

    @app.get("/api/parametros")
    def parametros() -> list[c.ParametrosProducto]:
        return list(datos.parametros.values())

    @app.post("/api/sesiones")
    def post_sesiones(request: Request) -> c.SesionSala:
        return datos.crear_sesion(cliente_de_solicitud(request, confiar_proxy))

    @app.post("/api/simular")
    def post_simular(request: Request, cuerpo: Any = Body(...)) -> c.ResultadoCorrida:  # noqa: B008
        cfg = _validar_entrada(c.ConfigCorrida, cuerpo)
        return datos.ejecutar_simulacion(cfg, sesion_id=request.headers.get(CABECERA_SESION))

    @app.get("/api/corridas")
    def get_corridas(
        producto: c.ProductoId | None = None,
        escenario: c.EscenarioId | None = None,
        estrategia: c.EstrategiaId | None = None,
    ) -> list[c.ResumenCorrida]:
        return datos.listar_corridas(producto=producto, escenario=escenario, estrategia=estrategia)

    @app.get("/api/corridas/{run_id}")
    def get_corrida(run_id: str) -> c.ResultadoCorrida:
        return datos.obtener_corrida(run_id)

    @app.get("/api/experimentos/{producto}")
    def get_experimentos(producto: c.ProductoId) -> c.ResultadoExperimento:
        return datos.obtener_experimento(producto)

    @app.get("/api/confianza/{producto}")
    def get_confianza(producto: c.ProductoId) -> c.CampanaConfianza:
        return datos.obtener_confianza(producto)

    @app.post("/api/agente/recomendar")
    def post_recomendar(cuerpo: Any = Body(...)) -> c.RecomendacionAgente:  # noqa: B008 (patrón de FastAPI)
        estado = _validar_entrada(c.EstadoAgente, cuerpo)
        return datos.recomendar(estado)

    @app.post("/api/decision")
    def post_decision(request: Request, cuerpo: Any = Body(...)) -> c.ResultadoCorrida:  # noqa: B008
        dec = _validar_entrada(c.DecisionOperador, cuerpo)
        return datos.aplicar_decision(dec, request.headers.get(CABECERA_SESION))

    @app.post("/api/sala/preguntar")
    def post_sala_preguntar(request: Request, cuerpo: Any = Body(...)) -> c.RespuestaSala:  # noqa: B008
        return datos.preguntar_sala(
            _validar_entrada(c.PreguntaSala, cuerpo),
            cliente=cliente_de_solicitud(request, confiar_proxy),
        )

    @app.get("/api/telemetria/{run_id}")
    def get_telemetria(run_id: str) -> list[c.MensajeTelemetria]:
        return datos.obtener_telemetria(run_id)

    return app


def __getattr__(nombre: str) -> Any:
    if nombre == "app":
        instancia = create_app()
        globals()["app"] = instancia
        return instancia
    raise AttributeError(f"module {__name__!r} has no attribute {nombre!r}")
