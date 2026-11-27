"""Agente de decisión basado en LLM con temperatura 0, caché por hash, log JSONL y respaldo (CLAUDE.md §6).

Características obligatorias (TABLERO.md A7):
- Prompt de sistema en español con contexto del corredor Cúcuta–Pamplona–Bucaramanga (Industria 5.0).
- Entrada `EstadoAgente`, salida validada estrictamente con `desde_dict(RecomendacionAgente, ...)`.
- Temperatura 0, semilla fija, caché por hash SHA-256 de `EstadoAgente`.
- Registro JSONL de cada interacción en `logs/agente/interacciones.jsonl`.
- Reintento único si el LLM devuelve JSON inválido; si vuelve a fallar (o no hay proveedor disponible),
  cae al agente sustituto (`recomendar_sustituto`) y lo registra en el log.
"""

from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

from sim_core.agent_surrogate import recomendar_sustituto
from sim_core.contracts import (
    ContratoInvalido,
    EstadoAgente,
    RecomendacionAgente,
    a_dict,
    a_json,
    desde_dict,
)

PROMPT_SISTEMA_AGENTE: str = """Eres el agente de inteligencia artificial de soporte a la decisión logística (enfoque Industria 5.0) del sistema DesvioLab para el transporte refrigerado de productos perecederos en el corredor Cúcuta → Pamplona (km 80) → Bucaramanga (km 200).

Tu objetivo es asistir al operador humano ante una alerta operativa evaluando dos alternativas:
1. "continuar" hacia Bucaramanga (mercado principal, precio relativo 1.0, calidad mínima exigida q_min_e = 0.70).
   - Si existe reporte de vía con duración estimada (`q_est_reporte` no nulo), úsalo como calidad proyectada al arribo; de lo contrario usa `q_est`.
   - Si la calidad proyectada en Bucaramanga es >= q_min_e, el valor esperado de continuar es dicha calidad proyectada; si es < q_min_e, el lote será rechazado y el valor esperado es 0.0.
2. "desviar" hacia Pamplona (mercado mayorista secundario en el km 80, precio relativo alpha = 0.70, calidad mínima exigida q_min_d = 0.50).
   - Si `q_en_pamplona` >= q_min_d, el valor esperado de desviar es `alpha * q_en_pamplona`; si es < q_min_d, es 0.0.

Responde ÚNICAMENTE con un objeto JSON válido (sin bloques markdown ni texto adicional) con esta estructura exacta:
{
  "accion": "continuar" | "desviar",
  "valor_esperado_continuar": <float en [0, 1]>,
  "valor_esperado_desviar": <float en [0, 1]>,
  "justificacion": "<explicación clara en español para el operador humano, máximo 600 caracteres>",
  "confianza_agente": <float en [0, 1]>
}"""

RUTA_LOGS_DEFAULT = Path(__file__).resolve().parents[1] / "logs" / "agente"
MODELO_LLM_DEFAULT = "gpt-4o-mini"
# Host de la capa de compatibilidad con OpenAI de Gemini (T-47; documentación oficial del 2026-11-26)
HOST_GEMINI = "generativelanguage.googleapis.com"


def cargar_env() -> bool:
    """Carga `.env` del directorio de trabajo (o de un padre) sin pisar variables ya definidas (T-05).

    Requiere python-dotenv (extra `llm`); sin él no hace nada y las variables se leen del entorno.
    Devuelve True si se cargó un archivo.
    """
    try:
        from dotenv import find_dotenv, load_dotenv  # type: ignore[import-not-found]
    except ImportError:
        return False
    ruta = find_dotenv(usecwd=True)
    return bool(ruta) and load_dotenv(ruta, override=False)


cargar_env()

# Tipo para inyectar un cliente LLM en pruebas o calibración:
# (prompt_sistema, prompt_usuario, modelo, semilla) -> texto_respuesta
ClienteLLM = Callable[[str, str, str, int], str]
# T-06: cliente que respondió, registrado en cada línea del JSONL
NombreCliente = Literal["openai", "inyectado", "determinista_local"]

# Caché por hash del EstadoAgente, separada por cliente y modelo (FIX06): una respuesta nunca se sirve
# ni se registra como de otro cliente u otro modelo.
# Clave: (cliente, identidad del cliente, modelo, hash del estado). FIX13: la identidad separa dos
# clientes inyectados distintos con la misma etiqueta y dos endpoints HTTP distintos.
_CACHE_MEMORIA: dict[tuple[str, str, str, str], dict[str, Any]] = {}


def hash_estado_agente(estado: EstadoAgente) -> str:
    """Calcula el hash SHA-256 canónico de un EstadoAgente."""
    payload = a_json(estado, sort_keys=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def limpiar_cache_llm() -> None:
    """Limpia la caché en memoria del agente LLM (útil en pruebas unitarias)."""
    _CACHE_MEMORIA.clear()


def _extraer_objeto_json(texto: str) -> dict[str, Any]:
    """Extrae y decodifica un objeto JSON desde la respuesta cruda del LLM."""
    limpio = texto.strip()
    if limpio.startswith("```"):
        lineas = limpio.splitlines()
        if lineas and lineas[0].startswith("```"):
            lineas = lineas[1:]
        if lineas and lineas[-1].strip().startswith("```"):
            lineas = lineas[:-1]
        limpio = "\n".join(lineas).strip()
    datos = json.loads(limpio)
    if not isinstance(datos, dict):
        raise ValueError("La respuesta JSON no es un objeto")
    return datos


def _validar_respuesta_llm(
    texto: str,
    estado: EstadoAgente,
    modelo: str,
) -> RecomendacionAgente:
    """Parsea y valida la respuesta del LLM contra el contrato RecomendacionAgente."""
    datos = _extraer_objeto_json(texto)
    datos.setdefault("fuente", "llm")
    datos["fuente"] = "llm"
    datos["modelo"] = modelo
    datos["cache_hit"] = False
    datos["t_h"] = estado.t_h

    if isinstance(datos.get("justificacion"), str) and len(datos["justificacion"]) > 600:
        datos["justificacion"] = datos["justificacion"][:597] + "..."

    rec = desde_dict(RecomendacionAgente, datos)
    if not (0.0 <= rec.valor_esperado_continuar <= 1.0):
        raise ContratoInvalido("valor_esperado_continuar fuera de [0, 1]")
    if not (0.0 <= rec.valor_esperado_desviar <= 1.0):
        raise ContratoInvalido("valor_esperado_desviar fuera de [0, 1]")
    if not (0.0 <= rec.confianza_agente <= 1.0):
        raise ContratoInvalido("confianza_agente fuera de [0, 1]")
    if not rec.justificacion.strip():
        raise ContratoInvalido("justificacion vacía")
    return rec


URL_INVALIDA = "<url inválida>"

# Cualquier cosa con forma de URL absoluta (esquema://…) dentro de un texto libre, p. ej. un mensaje de error.
_PATRON_URL = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://[^\s'\"<>]+")
_ESQUEMAS_ADMITIDOS = ("http", "https")
_ETIQUETA_HOST = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
_PATRON_NOMBRE_HOST = re.compile(rf"(?=.{{1,253}}$){_ETIQUETA_HOST}(?:\.{_ETIQUETA_HOST})*")
_PATRON_HOST_PUERTO = re.compile(r"(?P<host>\[[^\]]*\]|[^:\[\]]*)(?::(?P<puerto>[0-9]{1,5}))?")


def _host_valido(host: str) -> str | None:
    """Host normalizado (minúsculas; IPv6 entre corchetes) o None si no es un nombre, IPv4 o IPv6 válido."""
    if host.startswith("["):
        try:
            return f"[{ipaddress.IPv6Address(host[1:-1]).compressed}]"
        except ValueError:
            return None
    if re.fullmatch(r"[0-9.]+", host):  # solo dígitos y puntos: tiene que ser una IPv4 válida
        try:
            return str(ipaddress.IPv4Address(host))
        except ValueError:
            return None
    return host.lower() if _PATRON_NOMBRE_HOST.fullmatch(host) else None


def sanear_url(url: str | None) -> str:
    """FIX13 (definitivo, Codex lote 4b): la ÚNICA forma en que una URL llega a un log o a un mensaje de error.

    Regla estricta: se acepta solo un esquema http o https, un host válido (nombre DNS, IPv4 o IPv6 entre
    corchetes, sin espacios) y un puerto opcional en 1–65535; se devuelve solo `esquema://host[:puerto]`
    (nunca usuario, contraseña, ruta, consulta ni fragmento). Cualquier otra cosa devuelve `URL_INVALIDA`.
    Nunca lanza (CLAUDE.md §9.2 regla 8).
    """
    if not isinstance(url, str) or not url or any(ch.isspace() or ord(ch) < 32 for ch in url):
        return URL_INVALIDA
    try:
        partes = urllib.parse.urlsplit(url)
    except ValueError:
        return URL_INVALIDA
    esquema = partes.scheme.lower()
    if esquema not in _ESQUEMAS_ADMITIDOS:
        return URL_INVALIDA
    host_puerto = partes.netloc.rpartition("@")[2]
    m = _PATRON_HOST_PUERTO.fullmatch(host_puerto)
    if m is None:
        return URL_INVALIDA
    host = _host_valido(m.group("host"))
    puerto = m.group("puerto")
    if host is None or (puerto is not None and not 1 <= int(puerto) <= 65535):
        return URL_INVALIDA
    return f"{esquema}://{host}" + (f":{int(puerto)}" if puerto is not None else "")


def _sanear_texto_log(texto: str, url: str | None) -> str:
    """Texto libre (mensaje de error) apto para el log: toda URL pasa por `sanear_url`.

    La URL configurada se sustituye entera aunque no tenga esquema (p. ej. `relativa/x?key=…`), y también
    su consulta, su fragmento y su usuario/contraseña por separado, por si el mensaje los cita sueltos;
    cualquier otra URL del texto queda en su `sanear_url`.
    """
    if url:
        texto = texto.replace(url, sanear_url(url))
        fragmentos = [url.partition("?")[2], url.partition("#")[2], url.partition("://")[2].partition("@")[0]]
        for fragmento in fragmentos:
            if fragmento and fragmento != url.partition("://")[2]:
                texto = texto.replace(fragmento, "…")
    return _PATRON_URL.sub(lambda m: sanear_url(m.group(0)), texto)


def _url_api_llm() -> str:
    return os.environ.get("DESVIOLAB_LLM_API_URL") or "https://api.openai.com/v1/chat/completions"


TIMEOUT_LLM_S_DEFAULT = 15.0


def _timeout_llm_s() -> float:
    """Tiempo máximo de espera por respuesta (`DESVIOLAB_LLM_TIMEOUT_S`, por defecto 15 s; T-51).

    Los modelos con razonamiento tardan más; un valor inválido o no positivo usa el defecto.
    """
    try:
        valor = float(os.environ.get("DESVIOLAB_LLM_TIMEOUT_S", "") or TIMEOUT_LLM_S_DEFAULT)
    except ValueError:
        return TIMEOUT_LLM_S_DEFAULT
    return valor if 0 < valor <= 600 else TIMEOUT_LLM_S_DEFAULT


def _llamar_api_openai_compatible(
    prompt_sistema: str,
    prompt_usuario: str,
    modelo: str,
    semilla: int,
) -> str:
    """Llama a un endpoint compatible con OpenAI Chat Completions con temperature=0 y seed fija."""
    api_key = os.environ.get("DESVIOLAB_LLM_API_KEY") or os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("No se encontró clave DESVIOLAB_LLM_API_KEY u OPENAI_API_KEY en el entorno")

    url = _url_api_llm()
    # FIX13 (lote 4): una URL que no se puede analizar no se usa (ni conexión ni la URL en el error).
    if sanear_url(url) == URL_INVALIDA:
        raise ValueError(f"DESVIOLAB_LLM_API_URL no es una URL http(s) válida: {URL_INVALIDA}")
    peticion: dict[str, Any] = {
        "model": modelo,
        "temperature": 0.0,
        "seed": int(semilla),
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": prompt_sistema},
            {"role": "user", "content": prompt_usuario},
        ],
    }
    # T-47: con la capa de compatibilidad de Gemini no se envían seed ni response_format, que su
    # documentación no lista; el JSON se valida igual (reintento y respaldo al sustituto).
    if (urllib.parse.urlsplit(url).hostname or "").lower() == HOST_GEMINI:
        del peticion["seed"], peticion["response_format"]
    cuerpo = json.dumps(peticion).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=cuerpo,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=_timeout_llm_s()) as resp:
        respuesta = json.loads(resp.read().decode("utf-8"))
    _acumular_uso(respuesta.get("usage"))
    return str(respuesta["choices"][0]["message"]["content"])


# T-49: tokens informados por el proveedor (campo `usage`), acumulados por el cliente HTTP real.
USO_TOKENS: dict[str, int] = {"llamadas": 0, "entrada": 0, "salida": 0}


def _entero(valor: Any) -> int | None:
    return valor if isinstance(valor, int) and not isinstance(valor, bool) else None


def _acumular_uso(uso: Any) -> None:
    """Suma los tokens de `usage`. La salida facturable es total − entrada cuando `total_tokens` existe.

    T-51: en los modelos con razonamiento, los tokens de pensamiento se facturan como salida y
    pueden no estar en `completion_tokens`; `total_tokens − prompt_tokens` los incluye.
    """
    USO_TOKENS["llamadas"] += 1
    if not isinstance(uso, dict):
        return
    entrada, salida, total = (
        _entero(uso.get(k)) for k in ("prompt_tokens", "completion_tokens", "total_tokens")
    )
    if entrada is not None:
        USO_TOKENS["entrada"] += entrada
    if total is not None and entrada is not None and total - entrada >= (salida or 0):
        salida = total - entrada
    if salida is not None:
        USO_TOKENS["salida"] += salida


def _registrar_log_jsonl(
    directorio_logs: Path,
    registro: dict[str, Any],
) -> None:
    """Agrega una línea JSON al archivo de bitácora del agente sin incluir secretos."""
    try:
        directorio_logs.mkdir(parents=True, exist_ok=True)
        archivo = directorio_logs / "interacciones.jsonl"
        with archivo.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    except OSError:
        # En entornos de solo lectura no interrumpir la simulación por fallo de escritura de log
        pass


def recomendar_llm(
    estado: EstadoAgente,
    *,
    semilla: int = 42,
    modelo: str | None = None,
    usar_cache: bool = True,
    cliente_llm: ClienteLLM | None = None,
    directorio_logs: Path | None = None,
    nombre_cliente: NombreCliente | None = None,
    cliente_id: str | None = None,
) -> RecomendacionAgente:
    """Obtiene una RecomendacionAgente consultando el LLM (con caché, 1 reintento y fallback al sustituto)."""
    modelo_efectivo = modelo or os.environ.get("DESVIOLAB_LLM_MODEL") or MODELO_LLM_DEFAULT
    # "openai" = cliente HTTP real; "inyectado" = función de prueba; la calibración local se declara a sí misma
    cliente_registrado: NombreCliente = nombre_cliente or (
        "inyectado" if cliente_llm is not None else "openai"
    )
    dir_logs = directorio_logs or RUTA_LOGS_DEFAULT
    clave_hash = hash_estado_agente(estado)

    # FIX13: identidad del cliente. El HTTP real se identifica por su endpoint; un cliente inyectado,
    # por el `cliente_id` explícito de quien lo inyecta. Sin `cliente_id`, un cliente inyectado no usa
    # la caché (ni lee ni escribe): id() de una función puede reutilizarse y no es una identidad fiable.
    # FIX13 (lote 3): un cliente_id vacío o solo con espacios cuenta como ausente. La clave de caché
    # (en memoria) usa la URL completa; el log solo recibe `cliente_id_log`, sin credenciales.
    id_explicito = cliente_id.strip() if cliente_id and cliente_id.strip() else None
    url_http: str | None = None
    if cliente_llm is not None or id_explicito is not None:
        identidad, identidad_log = id_explicito, id_explicito
    else:
        url_http = _url_api_llm()
        identidad, identidad_log = url_http, sanear_url(url_http)
    usar_cache = usar_cache and identidad is not None
    clave_cache = (cliente_registrado, identidad or "", modelo_efectivo, clave_hash)
    if usar_cache and clave_cache in _CACHE_MEMORIA:
        rec_cache = desde_dict(RecomendacionAgente, _CACHE_MEMORIA[clave_cache])
        rec_hit = replace(rec_cache, cache_hit=True, t_h=estado.t_h)
        _registrar_log_jsonl(
            dir_logs,
            {
                "timestamp": datetime.now(UTC).isoformat(),
                "hash_estado": clave_hash,
                "lote_id": estado.lote_id,
                "t_h": estado.t_h,
                "modelo": modelo_efectivo,
                "semilla": semilla,
                "cache_hit": True,
                "intentos": 0,
                "fallback_sustituto": False,
                "cliente": cliente_registrado,
                "cliente_id": identidad_log,
                "estado": a_dict(estado),
                "recomendacion": a_dict(rec_hit),
            },
        )
        return rec_hit

    llamador = cliente_llm or _llamar_api_openai_compatible
    prompt_usuario = a_json(estado)
    uso_inicial = dict(USO_TOKENS)

    def tokens() -> dict[str, int | None]:
        """Tokens de esta recomendación (todos sus intentos); None si no respondió el cliente HTTP."""
        if USO_TOKENS["llamadas"] == uso_inicial["llamadas"]:
            return {"tokens_entrada": None, "tokens_salida": None}
        return {
            "tokens_entrada": USO_TOKENS["entrada"] - uso_inicial["entrada"],
            "tokens_salida": USO_TOKENS["salida"] - uso_inicial["salida"],
        }

    errores: list[str] = []

    # Intento 1 + Reintento único (máximo 2 intentos en total)
    for intento in (1, 2):
        prompt_actual = (
            prompt_usuario
            if intento == 1
            else (
                f"{prompt_usuario}\n\n"
                f"NOTA: Tu respuesta anterior fue inválida ({errores[-1]}). "
                "Devuelve EXCLUSIVAMENTE el objeto JSON válido según el contrato RecomendacionAgente."
            )
        )
        try:
            texto_crudo = llamador(PROMPT_SISTEMA_AGENTE, prompt_actual, modelo_efectivo, semilla)
            rec = _validar_respuesta_llm(texto_crudo, estado, modelo_efectivo)
            if usar_cache:
                _CACHE_MEMORIA[clave_cache] = a_dict(rec)
            _registrar_log_jsonl(
                dir_logs,
                {
                    "timestamp": datetime.now(UTC).isoformat(),
                    "hash_estado": clave_hash,
                    "lote_id": estado.lote_id,
                    "t_h": estado.t_h,
                    "modelo": modelo_efectivo,
                    "semilla": semilla,
                    "cache_hit": False,
                    "intentos": intento,
                    "fallback_sustituto": False,
                    "cliente": cliente_registrado,
                    "cliente_id": identidad_log,
                    "estado": a_dict(estado),
                    "recomendacion": a_dict(rec),
                    **tokens(),
                },
            )
            return rec
        except Exception as exc:  # noqa: BLE001 (captura documentada, ver comentario)
            # Captura amplia deliberada (T-10): el cliente LLM es externo (red, HTTP, JSON del
            # proveedor, contrato de la respuesta) y cualquier fallo debe acabar en el sustituto
            # por reglas, con el error en el registro JSONL, sin interrumpir la corrida.
            # FIX13 (lote 4): el mensaje puede citar la URL (p. ej. «unknown url type: '…'»); se sanea.
            errores.append(_sanear_texto_log(f"{type(exc).__name__}: {exc}", url_http))

    # Si ambos intentos fallan, cae al agente sustituto y registra el evento
    rec_fallback = recomendar_sustituto(estado)
    _registrar_log_jsonl(
        dir_logs,
        {
            "timestamp": datetime.now(UTC).isoformat(),
            "hash_estado": clave_hash,
            "lote_id": estado.lote_id,
            "t_h": estado.t_h,
            "modelo": modelo_efectivo,
            "semilla": semilla,
            "cache_hit": False,
            "intentos": len(errores),
            "fallback_sustituto": True,
            "cliente": cliente_registrado,
            "cliente_id": identidad_log,
            "errores": errores,
            "estado": a_dict(estado),
            "recomendacion": a_dict(rec_fallback),
            **tokens(),
        },
    )
    return rec_fallback
