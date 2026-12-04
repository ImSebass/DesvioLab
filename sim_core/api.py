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
- POST `/api/decision`               -> `ResultadoCorrida`
- GET  `/api/telemetria/{run_id}`    -> `MensajeTelemetria[]`
"""

from __future__ import annotations

import dataclasses
import os
import re
from collections import OrderedDict
from threading import RLock
from typing import Any

from sim_core import contracts as c
from sim_core.agent_surrogate import recomendar_sustituto
from sim_core.asistente import AsistenteSala
from sim_core.experiments import ejecutar_experimento
from sim_core.export import RUTA_DATA_WEB_DEFAULT, config_corrida_referencia
from sim_core.params import MODO_RECHAZO_OPERADOR_DEFAULT, REPLICA_MAX, SEMILLA_BASE_DEFAULT
from sim_core.params import PRODUCTOS as CATALOGO_PRODUCTOS
from sim_core.simulate import resumir_corrida, simular
from sim_core.strategies import accion_segun_respuesta
from sim_core.telemetry import generar_telemetria
from sim_core.trust import simular_campana_confianza

_PATRON_RUN_ID = re.compile(r"^(fresa|lechuga|res|pollo)-(D[0-4])-(E1|E2R|E2|E3)-r(\d+)$")

# T-07: máximo de corridas que guarda el gestor en memoria (LRU; las más antiguas salen primero)
MAX_CORRIDAS_MEMORIA = 500
# T-07: variable de entorno que habilita `usar_llm=true` en la API (por defecto, bloqueado)
VAR_PERMITIR_LLM = "DESVIOLAB_PERMITIR_LLM"
# T-60: despliegue con la web en otro dominio (GitHub Pages) y la API en un servidor gratuito (Render)
VAR_CORS_ORIGENES = "DESVIOLAB_CORS_ORIGENES"
VAR_MAX_CORRIDAS = "DESVIOLAB_MAX_CORRIDAS"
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


def origenes_cors() -> list[str]:
    """Orígenes con permiso CORS: los locales de Vite más los de DESVIOLAB_CORS_ORIGENES (separados por coma).

    Los valores que no son un origen válido se descartan, así que una variable mal escrita nunca abre la API
    a cualquier dominio.
    """
    extra = [o.strip().rstrip("/") for o in os.environ.get(VAR_CORS_ORIGENES, "").split(",")]
    origenes = list(ORIGENES_LOCALES)
    for origen in extra:
        if _PATRON_ORIGEN.match(origen) and origen not in origenes:
            origenes.append(origen)
    return origenes


def max_corridas_entorno() -> int:
    """Límite de la LRU desde DESVIOLAB_MAX_CORRIDAS (servidores con poca memoria); si no es válido, 500."""
    try:
        valor = int(os.environ.get(VAR_MAX_CORRIDAS, "").strip())
    except ValueError:
        return MAX_CORRIDAS_MEMORIA
    return valor if MIN_CORRIDAS_MEMORIA <= valor <= MAX_CORRIDAS_MEMORIA else MAX_CORRIDAS_MEMORIA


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


def llm_permitido() -> bool:
    return os.environ.get(VAR_PERMITIR_LLM, "").strip() == "1"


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
    ):
        val = getattr(estado, nombre)
        if val is not None and not (0.0 <= float(val) <= 1.0):
            raise c.ContratoInvalido(f"{nombre} debe estar entre 0 y 1")


class GestorSimulacionAPI:
    """Almacén en memoria con generación bajo demanda y soporte de decisiones interactivas."""

    def __init__(
        self,
        precalentar: bool = True,
        max_corridas: int = MAX_CORRIDAS_MEMORIA,
        asistente: AsistenteSala | None = None,
    ) -> None:
        self.candado = RLock()
        self.parametros = dict(CATALOGO_PRODUCTOS)
        self.max_corridas = int(max_corridas)
        self.corridas: OrderedDict[str, c.ResultadoCorrida] = OrderedDict()
        # t12b: decisiones humanas de cada corrida, en orden (CLAUDE.md §6, modo interactivo)
        self.decisiones_registradas: dict[str, list[c.DecisionOperador]] = {}
        self.experimentos_cache: dict[c.ProductoId, c.ResultadoExperimento] = {}
        self.confianza_cache: dict[c.ProductoId, c.CampanaConfianza] = {}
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

    def _verificar_sin_colision(self, corrida: c.ResultadoCorrida) -> None:
        """Una corrida nunca reemplaza a otra con distinta configuración (FIX02, CLAUDE.md §5)."""
        previa = self.corridas.get(corrida.run_id)
        if previa is not None and previa.config != corrida.config:
            raise ColisionRunId(corrida.run_id)

    def _guardar(self, corrida: c.ResultadoCorrida) -> None:
        """Guarda la corrida como la más reciente y expulsa las más antiguas por encima del límite."""
        with self.candado:
            self._verificar_sin_colision(corrida)
            self.corridas[corrida.run_id] = corrida
            self.corridas.move_to_end(corrida.run_id)
            while len(self.corridas) > self.max_corridas:
                expulsada, _ = self.corridas.popitem(last=False)
                self.decisiones_registradas.pop(expulsada, None)

    def ejecutar_simulacion(self, config: c.ConfigCorrida) -> c.ResultadoCorrida:
        if config.usar_llm and not llm_permitido():
            raise c.ContratoInvalido(
                f"usar_llm=true está deshabilitado en la API; se habilita con {VAR_PERMITIR_LLM}=1"
            )
        corrida = simular(config)
        with self.candado:
            self._verificar_sin_colision(corrida)
            self.decisiones_registradas.pop(corrida.run_id, None)
            self._guardar(corrida)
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
            corrida = simular(cfg)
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

    def aplicar_decision(self, decision: c.DecisionOperador) -> c.ResultadoCorrida:
        """Agrega la decisión humana al siguiente ciclo de decisión de la corrida y la re-simula.

        Repetir una decisión ya registrada es idempotente. Si la decisión no corresponde al
        siguiente ciclo, `simular` la rechaza (ContratoInvalido → 422) y no se registra.
        """
        with self.candado:
            actual = self.obtener_corrida(decision.lote_id)
            previas = self.decisiones_registradas.get(decision.lote_id, [])
            decision = self._normalizar_respuesta(actual, decision, len(previas))
            if decision in previas:
                return actual

            lista = [*previas, decision]
            corrida_actualizada = simular(actual.config, decisiones_operador=lista)
            self._guardar(corrida_actualizada)
            self.decisiones_registradas[corrida_actualizada.run_id] = lista
            return corrida_actualizada

    @staticmethod
    def _normalizar_respuesta(
        corrida: c.ResultadoCorrida, decision: c.DecisionOperador, k: int
    ) -> c.DecisionOperador:
        """T-48 (CLAUDE.md §6): con `aceptada`, la acción la fija el servidor con el modo por defecto.

        La web solo dice si el humano aceptó o rechazó; no conoce el modo de rechazo.
        """
        if decision.aceptada is None:
            return decision
        recomendada = decision.accion_recomendada
        if recomendada is None and k < len(corrida.decisiones):
            recomendada = corrida.decisiones[k].accion_recomendada
        if recomendada is None:
            raise c.ContratoInvalido("La decisión no tiene una recomendación a la que responder")
        accion = accion_segun_respuesta(recomendada, decision.aceptada, MODO_RECHAZO_OPERADOR_DEFAULT)
        return dataclasses.replace(decision, accion_recomendada=recomendada, accion_tomada=accion)

    def obtener_experimento(self, producto: c.ProductoId) -> c.ResultadoExperimento:
        if producto not in CATALOGO_PRODUCTOS:
            raise RecursoNoEncontrado(str(producto))
        with self.candado:
            if producto not in self.experimentos_cache:
                archivo = RUTA_DATA_WEB_DEFAULT / "experimentos" / f"{producto}.json"
                if archivo.exists():
                    self.experimentos_cache[producto] = c.desde_json(
                        c.ResultadoExperimento, archivo.read_text(encoding="utf-8")
                    )
                else:
                    self.experimentos_cache[producto] = ejecutar_experimento(producto=producto)
            return self.experimentos_cache[producto]

    def obtener_confianza(self, producto: c.ProductoId) -> c.CampanaConfianza:
        if producto not in CATALOGO_PRODUCTOS:
            raise RecursoNoEncontrado(str(producto))
        with self.candado:
            if producto not in self.confianza_cache:
                archivo = RUTA_DATA_WEB_DEFAULT / "confianza" / f"{producto}.json"
                if archivo.exists():
                    self.confianza_cache[producto] = c.desde_json(
                        c.CampanaConfianza, archivo.read_text(encoding="utf-8")
                    )
                else:
                    self.confianza_cache[producto] = simular_campana_confianza(producto=producto)
            return self.confianza_cache[producto]

    def recomendar(self, estado: c.EstadoAgente) -> c.RecomendacionAgente:
        _validar_estado_agente(estado)
        return recomendar_sustituto(estado)

    def obtener_telemetria(self, run_id: str) -> list[c.MensajeTelemetria]:
        corrida = self.obtener_corrida(run_id)
        return generar_telemetria(corrida)

    def preguntar_sala(self, pregunta: c.PreguntaSala) -> c.RespuestaSala:
        """Responde en la Sala IA con el contexto del instante t (CLAUDE.md §6, T-47).

        Si la corrida tiene un ciclo de decisión pendiente (el ciclo k tras k decisiones humanas), el
        contexto no pasa de su t_alerta_h aunque la web pida un instante posterior.
        """
        with self.candado:
            corrida = self.obtener_corrida(pregunta.run_id)
            humanas = len(self.decisiones_registradas.get(corrida.run_id, []))
        if not (0.0 <= pregunta.t_h <= corrida.config.tf_h):
            raise c.ContratoInvalido("t_h: debe estar dentro de [0, tf_h]")
        pendiente = (
            corrida.decisiones[humanas]
            if corrida.config.estrategia == "E3" and humanas < len(corrida.decisiones)
            else None
        )
        t_contexto = min(pregunta.t_h, pendiente.t_alerta_h) if pendiente is not None else pregunta.t_h
        return self.asistente.responder(
            corrida, pregunta, t_contexto=t_contexto, ciclo=humanas if pendiente is not None else None
        )


def create_app(gestor: GestorSimulacionAPI | None = None) -> Any:
    from fastapi import Body, FastAPI, Request
    from fastapi.exceptions import RequestValidationError
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import JSONResponse

    datos = (
        gestor
        if gestor is not None
        else GestorSimulacionAPI(precalentar=True, max_corridas=max_corridas_entorno())
    )
    app = FastAPI(title="DesvioLab API", version=c.CONTRACT_VERSION)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origenes_cors(),
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
        expose_headers=["X-Contract-Version"],
    )

    @app.middleware("http")
    async def agregar_cabecera_version(request: Request, call_next: Any) -> Any:
        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["X-Contract-Version"] = c.CONTRACT_VERSION
        return response

    @app.exception_handler(c.ContratoInvalido)
    async def manejar_contrato_invalido(_request: Request, exc: c.ContratoInvalido) -> JSONResponse:
        return JSONResponse({"error": str(exc)}, status_code=422)

    @app.exception_handler(RequestValidationError)
    async def manejar_error_validacion(_request: Request, exc: RequestValidationError) -> JSONResponse:
        mensajes = [f"{'.'.join(str(loc) for loc in e['loc'])}: {e['msg']}" for e in exc.errors()]
        return JSONResponse({"error": " · ".join(mensajes)}, status_code=422)

    @app.exception_handler(Exception)
    async def manejar_error_interno(_request: Request, _exc: Exception) -> JSONResponse:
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

    @app.exception_handler(RecursoNoEncontrado)
    async def manejar_no_encontrado(_request: Request, exc: RecursoNoEncontrado) -> JSONResponse:
        return JSONResponse({"error": f"No existe el recurso {exc.recurso}"}, status_code=404)

    @app.get("/api/salud")
    def salud() -> dict[str, Any]:
        return {"ok": True, "version": c.CONTRACT_VERSION}

    @app.get("/api/parametros")
    def parametros() -> list[c.ParametrosProducto]:
        return list(datos.parametros.values())

    @app.post("/api/simular")
    def post_simular(cuerpo: Any = Body(...)) -> c.ResultadoCorrida:  # noqa: B008 (patrón de FastAPI)
        cfg = _validar_entrada(c.ConfigCorrida, cuerpo)
        return datos.ejecutar_simulacion(cfg)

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
    def post_decision(cuerpo: Any = Body(...)) -> c.ResultadoCorrida:  # noqa: B008 (patrón de FastAPI)
        dec = _validar_entrada(c.DecisionOperador, cuerpo)
        return datos.aplicar_decision(dec)

    @app.post("/api/sala/preguntar")
    def post_sala_preguntar(cuerpo: Any = Body(...)) -> c.RespuestaSala:  # noqa: B008 (patrón de FastAPI)
        return datos.preguntar_sala(_validar_entrada(c.PreguntaSala, cuerpo))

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
