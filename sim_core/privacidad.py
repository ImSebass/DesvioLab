"""Privacidad de los registros (DL-06; hallazgos H-04 e I4 del lote 5 de Codex).

- `redactar(texto)`: quita de un texto libre las credenciales configuradas en el entorno y las formas
  habituales de clave (cabecera Bearer, `key=…`, prefijos `sk-` y `AIza`). Se aplica a todo texto que se
  persiste, se muestra o se reutiliza (mensajes de error, respuestas del proveedor, resúmenes).
- `seudonimo(valor)`: identificador estable dentro del proceso, no reversible, para los registros.
- `modo_registro_sala()`: «minimo» (por defecto; sin texto literal) o «investigacion» (texto redactado).
- `purgar_jsonl(ruta, dias)`: retención configurable de los registros JSONL.

Nada de este módulo llama a la red.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import unicodedata
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

MARCA_REDACTADA = "[REDACTADO]"
# Variables cuyo valor es una credencial (se redacta su valor literal donde aparezca)
_SUFIJOS_SECRETOS = ("_API_KEY", "_KEY", "_TOKEN", "_SECRET", "_PASSWORD")
_LARGO_MINIMO_SECRETO = 8
_PATRONES = (
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{8,}"),
    re.compile(r"(://)[^/\s:@]+:[^/\s@]+(@)"),
    re.compile(r"(?i)((?:^|[\s?&])(?:key|api_key|apikey|token|access_token)=)[^&\s\"']+"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{20,}"),
    re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    re.compile(
        r"(?<!\d)(?:\+\d{1,3}[\s.-]?\(?\d{2,4}\)?[\s.-]?\d{3,4}[\s.-]?\d{4}"
        r"|\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4})(?!\d)"
    ),
    # CL-07 (auditoría externa Claude, 2026-12-12): formas que antes pasaban sin redactar
    re.compile(r"(?i)\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})"),
    re.compile(r"(?i)\bBasic\s+[A-Za-z0-9+/=]{8,}"),
    re.compile(r"(?i)(\b(?:x-api-key|api-key|authorization)\s*:\s*)[^\s,;\"']+"),
    re.compile(
        r"(?i)(\"(?:api[_-]?key|apikey|token|access_token|secret|password|passwd|clave|contrase[ñn]a)\"\s*:\s*\")"
        r"[^\"]+"
    ),
    re.compile(r"(?i)(\b(?:password|passwd|pwd|secret|contrase[ñn]a)\s*[=:]\s*)[^\s,;\"'&]+"),
    # CL-AUD-09: «clave» solo con «=»: «Punto clave: …» es castellano corriente, no un secreto
    re.compile(r"(?i)(\bclave\s*=\s*)[^\s,;\"'&]+"),
    re.compile(r"(?i)((?:\b(?:c[ée]dula|cc|documento|nit)\b|\bc\.\s?c\.)[^\d\n]{0,15})\d[\d.\s-]{5,14}\d"),
    # Celular colombiano de 10 dígitos sin separadores ni prefijo (3XX XXX XXXX)
    re.compile(r"(?<![\d.,])3\d{2}[\s.-]?\d{3}[\s.-]?\d{4}(?![\d.,]\d)"),
)
# CL-07: números de tarjeta (13–19 dígitos, con espacios o guiones) que superan la verificación de Luhn
_PATRON_TARJETA = re.compile(r"(?<![\d.,])\d(?:[ -]?\d){12,18}(?![\d])")


def _luhn_valido(digitos: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(digitos)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _redactar_tarjetas(texto: str) -> str:
    def sustituir(m: re.Match[str]) -> str:
        digitos = re.sub(r"\D", "", m.group(0))
        return MARCA_REDACTADA if 13 <= len(digitos) <= 19 and _luhn_valido(digitos) else m.group(0)

    return _PATRON_TARJETA.sub(sustituir, texto)


VAR_MODO_REGISTRO_SALA = "DESVIOLAB_SALA_REGISTRO"
VAR_RETENCION_DIAS = "DESVIOLAB_REGISTROS_RETENCION_DIAS"
VAR_SAL_SEUDONIMO = "DESVIOLAB_SAL_SEUDONIMO"
MODOS_REGISTRO = ("minimo", "investigacion")

# Sal por proceso si no se configura una: los seudónimos no se pueden enlazar entre reinicios.
_SAL_PROCESO = secrets.token_bytes(32)
_CANDADO_PURGA = threading.Lock()


def _sal_activa() -> bytes:
    sal_env = os.environ.get(VAR_SAL_SEUDONIMO, "").strip()
    return sal_env.encode("utf-8") if len(sal_env) >= 16 else _SAL_PROCESO


def _secretos_configurados() -> list[str]:
    valores = []
    for nombre, valor in os.environ.items():
        if (
            nombre.upper().endswith(_SUFIJOS_SECRETOS)
            and valor
            and len(valor.strip()) >= _LARGO_MINIMO_SECRETO
        ):
            valores.append(valor.strip())
    # Los más largos primero, para que un secreto que contiene a otro se redacte entero
    return sorted(set(valores), key=len, reverse=True)


def redactar(texto: str | None) -> str | None:
    """Texto sin credenciales. Nunca lanza; None se devuelve tal cual."""
    if texto is None:
        return None
    # CL-07: NFKC convierte variantes de ancho completo (ＡＩｚａ…) a su forma ASCII antes de buscar patrones
    salida = unicodedata.normalize("NFKC", str(texto))
    for secreto in _secretos_configurados():
        salida = salida.replace(secreto, MARCA_REDACTADA)
    salida = _redactar_tarjetas(salida)
    for patron in _PATRONES:
        if patron.groups == 2:
            salida = patron.sub(lambda m: f"{m.group(1)}{MARCA_REDACTADA}{m.group(2)}", salida)
        elif patron.groups == 1:
            salida = patron.sub(lambda m: f"{m.group(1)}{MARCA_REDACTADA}", salida)
        else:
            salida = patron.sub(MARCA_REDACTADA, salida)
    return salida


def seudonimo(valor: str) -> str:
    """HMAC-SHA256 truncado (16 hex) con la sal configurada o la del proceso."""
    return hmac.new(_sal_activa(), valor.encode("utf-8"), hashlib.sha256).hexdigest()[:16]


def huella(texto: str) -> str:
    """HMAC-SHA256 del texto con la sal de los seudónimos (64 hex).

    Permite deduplicar sin guardar el texto. Con sal, una pregunta corta no se recupera probando un
    diccionario contra la huella (AI-08). Para comparar huellas entre procesos hay que fijar
    DESVIOLAB_SAL_SEUDONIMO; sin ella, la sal es aleatoria por proceso.
    """
    return hmac.new(_sal_activa(), texto.encode("utf-8"), hashlib.sha256).hexdigest()


def modo_registro_sala() -> str:
    valor = os.environ.get(VAR_MODO_REGISTRO_SALA, "").strip().lower()
    return valor if valor in MODOS_REGISTRO else "minimo"


def retencion_dias() -> int | None:
    try:
        dias = int(os.environ.get(VAR_RETENCION_DIAS, "").strip())
    except ValueError:
        return None
    return dias if dias > 0 else None


def purgar_jsonl(ruta: Path, dias: int, ahora: datetime | None = None) -> int:
    """Elimina las líneas con `timestamp` anterior a `dias`; devuelve cuántas quitó.

    Las líneas sin `timestamp` legible se conservan (no se borra lo que no se puede fechar).
    """
    with _CANDADO_PURGA:
        if not ruta.exists():
            return 0
        limite = (ahora or datetime.now(UTC)) - timedelta(days=dias)
        conservadas: list[str] = []
        quitadas = 0
        for linea in ruta.read_text(encoding="utf-8").splitlines():
            try:
                marca = datetime.fromisoformat(json.loads(linea)["timestamp"])
                if marca.tzinfo is None:
                    marca = marca.replace(tzinfo=UTC)
            except (ValueError, KeyError, TypeError, json.JSONDecodeError):
                conservadas.append(linea)
                continue
            if marca < limite:
                quitadas += 1
            else:
                conservadas.append(linea)
        if quitadas:
            temporal = ruta.with_name(f".{ruta.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp")
            try:
                temporal.write_text("".join(f"{x}\n" for x in conservadas), encoding="utf-8", newline="\n")
                os.replace(temporal, ruta)
            except BaseException:
                temporal.unlink(missing_ok=True)
                raise
        return quitadas
