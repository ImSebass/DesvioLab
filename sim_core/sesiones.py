"""Sesiones interactivas de la Sala IA y límites de uso de la API (DL-04; hallazgos H-01, H-02, H-12, H-20).

Identidades separadas (ADR-01 en `docs/gestion/DECISIONS.md`):
- `run_id`: identidad de la corrida canónica (CLAUDE.md §5); la comparten todos los usuarios y **nunca** la
  modifica una decisión humana.
- `sesion_id`: instancia interactiva emitida por el servidor (`POST /api/sesiones`, 256 bits aleatorios).
  Las decisiones humanas y la corrida reanudada viven dentro de la sesión, así que dos usuarios que abren el
  mismo `run_id` deciden de forma independiente.
- `experiment_id`: identidad científica de la configuración efectiva (`sim_core/identidad.py`).

Persistencia: en memoria, con caducidad por inactividad. Es proporcionada al alcance (servidor de
demostración, sin datos de participantes); un reinicio del servidor cierra las sesiones (riesgo residual
documentado en `docs/gestion/BLOCKERS.md`).
"""

from __future__ import annotations

import logging
import math
import os
import re
import secrets
import time
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from threading import Lock, RLock

from sim_core.contracts import DecisionOperador, ResultadoCorrida

PATRON_SESION = re.compile(r"^[A-Za-z0-9_-]{32,64}$")

TTL_SESION_MIN_DEFAULT = 120
MAX_SESIONES_DEFAULT = 200
MAX_SESIONES_POR_CLIENTE = 20
MAX_CORRIDAS_POR_SESION = 2
LIMITE_SOLICITUDES_MIN_DEFAULT = 300
CHAT_MAX_DIA_CLIENTE_DEFAULT = 60


_log_sesiones = logging.getLogger(__name__)


def _entero_entorno(nombre: str, defecto: int, minimo: int, maximo: int) -> int:
    try:
        valor = int(os.environ.get(nombre, "").strip())
    except ValueError:
        return defecto
    return valor if minimo <= valor <= maximo else defecto


def ttl_sesion_s() -> float:
    return 60.0 * _entero_entorno("DESVIOLAB_SESION_TTL_MIN", TTL_SESION_MIN_DEFAULT, 5, 24 * 60)


def max_sesiones() -> int:
    return _entero_entorno("DESVIOLAB_MAX_SESIONES", MAX_SESIONES_DEFAULT, 10, 5000)


def limite_solicitudes_min() -> int:
    return _entero_entorno("DESVIOLAB_LIMITE_SOLICITUDES_MIN", LIMITE_SOLICITUDES_MIN_DEFAULT, 10, 100_000)


def max_corridas_por_sesion() -> int:
    return _entero_entorno("DESVIOLAB_MAX_CORRIDAS_SESION", MAX_CORRIDAS_POR_SESION, 1, 10)


def max_chat_cliente_dia() -> int:
    return _entero_entorno("DESVIOLAB_CHAT_MAX_DIA_CLIENTE", CHAT_MAX_DIA_CLIENTE_DEFAULT, 1, 10_000)


# Reloj de la Sala (rc.3, AI-06): protocolo de la web, 1 s real = 1 min simulado (Sala.tsx: minutos/60).
SEGUNDOS_REALES_POR_HORA_SIM_DEFAULT = 60
TOLERANCIA_RELOJ_S_DEFAULT = 5
MODOS_RELOJ_DECISIONES = ("servidor", "cliente")


def segundos_reales_por_hora_sim() -> float:
    """SUPUESTO de operación: escala del reloj de la Sala (DESVIOLAB_SALA_SEGUNDOS_POR_HORA, 1–3600)."""
    return float(
        _entero_entorno("DESVIOLAB_SALA_SEGUNDOS_POR_HORA", SEGUNDOS_REALES_POR_HORA_SIM_DEFAULT, 1, 3600)
    )


def tolerancia_reloj_s() -> float:
    """Latencia de red admitida entre el reloj del servidor y el de la Sala (DESVIOLAB_SALA_TOLERANCIA_RELOJ_S)."""
    return float(_entero_entorno("DESVIOLAB_SALA_TOLERANCIA_RELOJ_S", TOLERANCIA_RELOJ_S_DEFAULT, 1, 60))


def modo_reloj_decisiones() -> str:
    """`servidor` (por defecto): el servidor acota el instante de cada decisión con su propio reloj.
    `cliente`: sin control temporal, solo para protocolos guiados por un moderador en local (nunca publicado).
    Un valor desconocido cuenta como `servidor` (configuración segura por defecto)."""
    valor = os.environ.get("DESVIOLAB_RELOJ_DECISIONES", "servidor").strip().lower()
    if valor == "cliente" and os.environ.get("DESVIOLAB_CONFIAR_PROXY", "").strip() == "1":
        # RC3-08: detrás de un proxy público (despliegue) el modo cliente no se admite
        _log_sesiones.warning(
            "DESVIOLAB_RELOJ_DECISIONES=cliente ignorado detrás de un proxy: se usa «servidor»"
        )
        return "servidor"
    return valor if valor in MODOS_RELOJ_DECISIONES else "servidor"


class SesionInvalida(Exception):
    """El identificador no es de una sesión viva emitida por este servidor (→ 401)."""


class LimiteExcedido(Exception):
    """Demasiadas solicitudes o sesiones para este cliente o para el servidor (→ 429)."""

    def __init__(self, mensaje: str, reintentar_s: int = 60) -> None:
        super().__init__(mensaje)
        self.reintentar_s = max(1, int(reintentar_s))


class ServidorOcupado(Exception):
    """No hay capacidad de simulación libre en el tiempo de espera (→ 503)."""


@dataclass
class SesionInteractiva:
    sesion_id: str
    cliente: str
    creada: float
    ultima_actividad: float
    decisiones: dict[str, list[DecisionOperador]] = field(default_factory=dict)
    # AG-H007: payloads originales enviados por el cliente antes de acotar reloj o escalar (>= 2h)
    declaradas: dict[str, list[DecisionOperador]] = field(default_factory=dict)
    corridas: OrderedDict[str, ResultadoCorrida] = field(default_factory=OrderedDict)
    # rc.3 (AI-06): instante del servidor en que esta sesión recibió cada ciclo pendiente (run_id → k → t)
    presentados: dict[str, dict[int, float]] = field(default_factory=dict)
    candado: RLock = field(default_factory=RLock, repr=False)

    def presentar(self, run_id: str, k: int, ahora: float) -> None:
        """Anota (solo la primera vez) cuándo el servidor entregó el ciclo k de la corrida a la sesión."""
        self.presentados.setdefault(run_id, {}).setdefault(k, ahora)

    def presentado_en(self, run_id: str, k: int) -> float | None:
        return self.presentados.get(run_id, {}).get(k)

    def guardar(
        self,
        corrida: ResultadoCorrida,
        decisiones: list[DecisionOperador],
        declaradas: list[DecisionOperador] | None = None,
    ) -> None:
        self.corridas[corrida.run_id] = corrida
        self.corridas.move_to_end(corrida.run_id)
        self.decisiones[corrida.run_id] = decisiones
        if declaradas is not None:
            self.declaradas[corrida.run_id] = declaradas
        limite = max_corridas_por_sesion()
        while len(self.corridas) > limite:
            expulsada, _ = self.corridas.popitem(last=False)
            self.decisiones.pop(expulsada, None)
            self.declaradas.pop(expulsada, None)
            self.presentados.pop(expulsada, None)

    def reiniciar(self, run_id: str) -> None:
        self.corridas.pop(run_id, None)
        self.decisiones.pop(run_id, None)
        self.declaradas.pop(run_id, None)
        self.presentados.pop(run_id, None)


class GestorSesiones:
    def __init__(
        self,
        *,
        ttl_s: float | None = None,
        maximo: int | None = None,
        maximo_por_cliente: int = MAX_SESIONES_POR_CLIENTE,
        reloj: Callable[[], float] = time.monotonic,
    ) -> None:
        self.ttl_s = ttl_sesion_s() if ttl_s is None else float(ttl_s)
        self.maximo = max_sesiones() if maximo is None else int(maximo)
        self.maximo_por_cliente = int(maximo_por_cliente)
        self._reloj = reloj
        self.reloj = reloj  # también lo usa el control temporal de las decisiones (rc.3)
        self._sesiones: dict[str, SesionInteractiva] = {}
        self._candado = Lock()

    def _purgar(self, ahora: float) -> None:
        vencidas = [k for k, s in self._sesiones.items() if ahora - s.ultima_actividad > self.ttl_s]
        for k in vencidas:
            del self._sesiones[k]

    def crear(self, cliente: str) -> SesionInteractiva:
        ahora = self._reloj()
        with self._candado:
            self._purgar(ahora)
            if len(self._sesiones) >= self.maximo:
                raise LimiteExcedido("El servidor alcanzó el máximo de sesiones activas", 300)
            if sum(s.cliente == cliente for s in self._sesiones.values()) >= self.maximo_por_cliente:
                raise LimiteExcedido("Demasiadas sesiones activas para este cliente", 300)
            sesion_id = secrets.token_urlsafe(32)
            sesion = SesionInteractiva(sesion_id, cliente, ahora, ahora)
            self._sesiones[sesion_id] = sesion
            return sesion

    def obtener(self, sesion_id: str | None) -> SesionInteractiva:
        if not isinstance(sesion_id, str) or not PATRON_SESION.fullmatch(sesion_id):
            raise SesionInvalida("Falta la sesión o su formato no es válido")
        ahora = self._reloj()
        with self._candado:
            sesion = self._sesiones.get(sesion_id)
            if sesion is None or ahora - sesion.ultima_actividad > self.ttl_s:
                self._sesiones.pop(sesion_id, None)
                raise SesionInvalida("La sesión no existe o expiró")
            sesion.ultima_actividad = ahora
            return sesion

    def activas(self) -> int:
        with self._candado:
            self._purgar(self._reloj())
            return len(self._sesiones)


class LimitadorSolicitudes:
    """Cubeta de fichas por cliente: `capacidad` fichas por minuto; cada solicitud gasta su costo."""

    def __init__(
        self,
        capacidad_min: int | None = None,
        *,
        reloj: Callable[[], float] = time.monotonic,
        max_clientes: int = 10_000,
    ) -> None:
        self.capacidad = float(limite_solicitudes_min() if capacidad_min is None else capacidad_min)
        self._reloj = reloj
        self._max_clientes = max_clientes
        self._cubetas: OrderedDict[str, tuple[float, float]] = OrderedDict()
        self._candado = Lock()

    def consumir(self, cliente: str, costo: float = 1.0) -> None:
        ahora = self._reloj()
        tasa = self.capacidad / 60.0
        with self._candado:
            fichas, antes = self._cubetas.get(cliente, (self.capacidad, ahora))
            fichas = min(self.capacidad, fichas + (ahora - antes) * tasa)
            if fichas < costo:
                self._cubetas[cliente] = (fichas, ahora)
                raise LimiteExcedido(
                    "Demasiadas solicitudes; espera un momento", math.ceil((costo - fichas) / tasa)
                )
            self._cubetas[cliente] = (fichas - costo, ahora)
            self._cubetas.move_to_end(cliente)
            while len(self._cubetas) > self._max_clientes:
                self._cubetas.popitem(last=False)


class ContadorChatClienteDia:
    """Tope diario por IP para evitar que un solo cliente agote el cupo diario del asistente (AG-H009)."""

    def __init__(self, max_clientes: int = 10_000) -> None:
        self._max_clientes = max_clientes
        self._conteos: OrderedDict[tuple[str, str], int] = OrderedDict()
        self._candado = Lock()

    def verificar(self, cliente: str, maximo: int) -> None:
        hoy = datetime.now(UTC).date().isoformat()
        clave = (hoy, cliente)
        with self._candado:
            usadas = self._conteos.get(clave, 0)
            if usadas >= maximo:
                raise LimiteExcedido(
                    "Alcanzaste el límite diario de consultas al asistente desde este cliente",
                    300,
                )

    def reservar(self, cliente: str, maximo: int) -> str:
        """CL-02: comprueba y cuenta en un solo paso bajo el candado (verificar + registrar no era atómico).

        Una ráfaga de preguntas en paralelo pasaba toda la comprobación antes de que se contara la primera.
        """
        hoy = datetime.now(UTC).date().isoformat()
        clave = (hoy, cliente)
        with self._candado:
            usadas = self._conteos.get(clave, 0)
            if usadas >= maximo:
                raise LimiteExcedido(
                    "Alcanzaste el límite diario de consultas al asistente desde este cliente",
                    300,
                )
            self._conteos[clave] = usadas + 1
            self._conteos.move_to_end(clave)
            while len(self._conteos) > self._max_clientes:
                self._conteos.popitem(last=False)
        return hoy

    def devolver(self, cliente: str, dia: str | None = None) -> None:
        """CL-02: devuelve una reserva que no llegó al proveedor (caché, plantilla o error antes de llamar).

        CL-AUD-09: `dia` es el que devolvió `reservar`; así una consulta que cruza la medianoche UTC devuelve
        la reserva al día en que se hizo y no regala una consulta del día nuevo.
        """
        hoy = dia or datetime.now(UTC).date().isoformat()
        clave = (hoy, cliente)
        with self._candado:
            if self._conteos.get(clave, 0) > 0:
                self._conteos[clave] -= 1

    def registrar(self, cliente: str) -> None:
        hoy = datetime.now(UTC).date().isoformat()
        clave = (hoy, cliente)
        with self._candado:
            self._conteos[clave] = self._conteos.get(clave, 0) + 1
            self._conteos.move_to_end(clave)
            while len(self._conteos) > self._max_clientes:
                self._conteos.popitem(last=False)
