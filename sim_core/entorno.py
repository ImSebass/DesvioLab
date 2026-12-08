"""Configuración del entorno y salida a proveedores externos (DL-06, bloque C del cierre).

Motivo: durante la verificación manual del 2026-12-08 la API local cargó un `.env` real con la clave del
chat **y** `DESVIOLAB_PERMITIR_CHAT=1`, y una pregunta en la Sala salió a Gemini sin que nadie lo pidiera.

Reglas:
1. `.env` puede aportar claves, URL y modelos, pero **nunca los permisos** `DESVIOLAB_PERMITIR_*`: un
   permiso para salir a un proveedor tiene que estar en el entorno real del proceso (la consola o el panel
   del servidor), no en un archivo que se carga en silencio. Las variables ya definidas no se pisan.
2. `DESVIOLAB_ENTORNO=pruebas` bloquea toda salida a proveedores antes de abrir la conexión, aunque haya
   clave y permiso (lo fija `tests/conftest.py`; segunda barrera además del bloqueo de `urlopen`).
"""

from __future__ import annotations

import os

VAR_ENTORNO = "DESVIOLAB_ENTORNO"
PREFIJO_PERMISOS = "DESVIOLAB_PERMITIR_"
# Variables de `.env` que se ignoraron en la última carga (solo nombres, nunca valores)
IGNORADAS_ENV: list[str] = []


class SalidaBloqueada(RuntimeError):
    """Se intentó llamar a un proveedor externo en un entorno que no lo permite."""


def cargar_env() -> bool:
    """Carga `.env` (directorio de trabajo o un padre) sin pisar el entorno y sin permisos.

    Requiere python-dotenv (extra `llm`); sin él no hace nada. Devuelve True si se leyó un archivo.
    """
    try:
        from dotenv import dotenv_values, find_dotenv  # type: ignore[import-not-found]
    except ImportError:
        return False
    ruta = find_dotenv(usecwd=True)
    if not ruta:
        return False
    IGNORADAS_ENV.clear()
    for nombre, valor in dotenv_values(ruta).items():
        if valor is None or nombre in os.environ:
            continue
        if nombre.upper().startswith(PREFIJO_PERMISOS):
            IGNORADAS_ENV.append(nombre)
            continue
        os.environ[nombre] = valor
    return True


def en_modo_pruebas() -> bool:
    return os.environ.get(VAR_ENTORNO, "").strip().lower() == "pruebas"


def exigir_salida_permitida(proveedor: str) -> None:
    """Lanza `SalidaBloqueada` si el entorno no admite llamadas a proveedores externos."""
    if en_modo_pruebas():
        raise SalidaBloqueada(f"{VAR_ENTORNO}=pruebas: no se llama a {proveedor}")
