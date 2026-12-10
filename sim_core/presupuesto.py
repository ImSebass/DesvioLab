"""Presupuesto de las llamadas pagadas a un LLM (DL-05; hallazgos B2 e I7 del lote 5 de Codex, H-03).

Regla: **antes de cada intento** se reserva el costo del peor caso autorizado de esa llamada
(`max_tokens_entrada · precio_entrada + max_tokens_salida · precio_salida`). Si la reserva no cabe en el
saldo, el intento no se envía. Al terminar el intento se liquida con el uso informado por el proveedor; si
falta el uso (error de red, respuesta sin `usage`, cliente sin contadores) se cobra la reserva completa
(contabilidad conservadora). Un uso informado mayor que la reserva se registra como exceso.

La cota de salida solo es efectiva si el proveedor documenta que `max_tokens` incluye el razonamiento; ver
`cota_salida_verificada`. Sin esa garantía, la ejecución pagada debe quedar bloqueada.
"""

from __future__ import annotations

import math
import urllib.parse
from dataclasses import dataclass, field
from threading import Lock

# Hosts cuyo límite de salida (`max_completion_tokens`) incluye los tokens de razonamiento según la
# documentación del proveedor. Gemini (capa compatible con OpenAI) no lo documenta: no se incluye.
HOSTS_COTA_VERIFICADA = frozenset({"api.openai.com"})


class PresupuestoAgotado(Exception):
    """La reserva del peor caso de la siguiente llamada no cabe en el saldo."""


def numero_finito_no_negativo(valor: float, nombre: str) -> float:
    try:
        numero = float(valor)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{nombre} debe ser un número") from exc
    if not math.isfinite(numero) or numero < 0:
        raise ValueError(f"{nombre} debe ser finito y no negativo (recibido {valor!r})")
    return numero


def cota_salida_verificada(url: str) -> bool:
    try:
        host = (urllib.parse.urlsplit(url).hostname or "").lower()
    except ValueError:
        return False
    return host in HOSTS_COTA_VERIFICADA


@dataclass
class Reserva:
    numero: int
    costo_max_usd: float
    liquidada: bool = False


@dataclass
class PresupuestoLLM:
    tope_usd: float
    precio_entrada_usd_millon: float
    precio_salida_usd_millon: float
    max_tokens_entrada: int
    max_tokens_salida: int
    gastado_usd: float = 0.0
    reservado_usd: float = 0.0
    excesos: int = 0
    llamadas: list[dict] = field(default_factory=list)
    _candado: Lock = field(default_factory=Lock, repr=False)
    _siguiente: int = 0

    def __post_init__(self) -> None:
        self.tope_usd = numero_finito_no_negativo(self.tope_usd, "tope_usd")
        self.precio_entrada_usd_millon = numero_finito_no_negativo(
            self.precio_entrada_usd_millon, "precio_entrada"
        )
        self.precio_salida_usd_millon = numero_finito_no_negativo(
            self.precio_salida_usd_millon, "precio_salida"
        )
        for nombre in ("max_tokens_entrada", "max_tokens_salida"):
            valor = getattr(self, nombre)
            if not isinstance(valor, int) or isinstance(valor, bool) or valor <= 0:
                raise ValueError(f"{nombre} debe ser un entero positivo")

    def costo(self, entrada: int, salida: int) -> float:
        if (
            not isinstance(entrada, int)
            or isinstance(entrada, bool)
            or entrada < 0
            or not isinstance(salida, int)
            or isinstance(salida, bool)
            or salida < 0
        ):
            raise ValueError("entrada y salida deben ser enteros no negativos")
        return (entrada * self.precio_entrada_usd_millon + salida * self.precio_salida_usd_millon) / 1e6

    @property
    def costo_max_llamada(self) -> float:
        return self.costo(self.max_tokens_entrada, self.max_tokens_salida)

    @property
    def saldo_usd(self) -> float:
        return self.tope_usd - self.gastado_usd - self.reservado_usd

    def reservar(self) -> Reserva:
        with self._candado:
            costo_max = self.costo_max_llamada
            if self.gastado_usd + self.reservado_usd + costo_max > self.tope_usd + 1e-12:
                raise PresupuestoAgotado(
                    f"la siguiente llamada podría costar USD {costo_max:.6f} y el saldo es USD {self.saldo_usd:.6f}"
                )
            self._siguiente += 1
            self.reservado_usd += costo_max
            return Reserva(numero=self._siguiente, costo_max_usd=costo_max)

    def liquidar(self, reserva: Reserva, entrada: int | None, salida: int | None, estado: str) -> float:
        """Cierra la reserva; devuelve el costo cargado. Sin uso informado se carga la reserva completa."""
        if entrada is not None and (not isinstance(entrada, int) or isinstance(entrada, bool) or entrada < 0):
            raise ValueError(f"entrada debe ser un entero no negativo (recibido {entrada!r})")
        if salida is not None and (not isinstance(salida, int) or isinstance(salida, bool) or salida < 0):
            raise ValueError(f"salida debe ser un entero no negativo (recibido {salida!r})")
        with self._candado:
            if reserva.liquidada:
                return 0.0
            if entrada is None or salida is None:
                cargo, conservador = reserva.costo_max_usd, True
            else:
                cargo, conservador = self.costo(entrada, salida), False
            reserva.liquidada = True
            self.reservado_usd = max(0.0, self.reservado_usd - reserva.costo_max_usd)
            if not conservador and cargo > reserva.costo_max_usd + 1e-12:
                self.excesos += 1
            self.gastado_usd += cargo
            self.llamadas.append(
                {
                    "reserva": reserva.numero,
                    "estado": estado,
                    "tokens_entrada": entrada,
                    "tokens_salida": salida,
                    "costo_usd": round(cargo, 8),
                    "cargo_conservador": conservador,
                }
            )
            return cargo
