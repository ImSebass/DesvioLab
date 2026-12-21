"""Barrera común de las pruebas (FIX19, CLAUDE.md §9.2 reglas 7 y 8).

La API y los scripts cargan `.env` al arrancar. Con un `.env` real (claves, URL y modelos), una prueba
podría llamar al proveedor o cambiar de resultado según el equipo. En cada prueba:
- el `.env` de la raíz del proyecto no se lee (ORG-04); los que crea una prueba en su carpeta temporal, sí,
- se borran del entorno las claves, URL, modelos y permisos de los LLM (una prueba que los necesite los
  fija con `monkeypatch.setenv`), y
- `urllib.request.urlopen` falla: ninguna prueba sale a la red. Las que prueban el cliente HTTP lo
  sustituyen con `monkeypatch.setattr`, que tiene prioridad sobre esta barrera.
- DL-06 (M8 del lote 5): los registros por defecto del agente y de la Sala se redirigen a un directorio
  temporal, así que ninguna prueba escribe en `logs/` (la bitácora operativa).
"""

from __future__ import annotations

import urllib.request
from pathlib import Path

import pytest

ENV_DEL_PROYECTO = Path(__file__).resolve().parents[1] / ".env"

VARIABLES_LLM = (
    "OPENAI_API_KEY",
    "DESVIOLAB_LLM_API_KEY",
    "DESVIOLAB_LLM_API_URL",
    "DESVIOLAB_LLM_MODEL",
    "DESVIOLAB_PERMITIR_LLM",
    "DESVIOLAB_LLM_TIMEOUT_S",
    "DESVIOLAB_CHAT_API_KEY",
    "DESVIOLAB_CHAT_API_URL",
    "DESVIOLAB_CHAT_MODEL",
    "DESVIOLAB_PERMITIR_CHAT",
    "DESVIOLAB_CHAT_MAX_PREGUNTAS",
    "DESVIOLAB_CHAT_MAX_DIA",
    "DESVIOLAB_LLM_MAX_TOKENS",
    "DESVIOLAB_LLM_MAX_LLAMADAS",
    "DESVIOLAB_SALA_REGISTRO",
    "DESVIOLAB_REGISTROS_RETENCION_DIAS",
    "DESVIOLAB_SAL_SEUDONIMO",
    "DESVIOLAB_CORS_ORIGENES",
    "DESVIOLAB_CORS_INCLUIR_LOCALES",
    "DESVIOLAB_MAX_CORRIDAS",
    "DESVIOLAB_MAX_CORRIDAS_SESION",
    "DESVIOLAB_SESION_TTL_MIN",
    "DESVIOLAB_MAX_SESIONES",
    "DESVIOLAB_CONFIAR_PROXY",
    "DESVIOLAB_RELOJ_DECISIONES",
    "DESVIOLAB_PROXIES_DE_CONFIANZA",
    "DESVIOLAB_CABECERA_IP_CLIENTE",
    "DESVIOLAB_DIAGNOSTICO_XFF",
    "DESVIOLAB_SALA_SEGUNDOS_POR_HORA",
    "DESVIOLAB_SALA_TOLERANCIA_RELOJ_S",
    "DESVIOLAB_CHAT_MAX_DIA_CLIENTE",
    "DESVIOLAB_MAX_PASOS_API",
)
# Límites de la API que la barrera fija a un valor de prueba (no son claves ni permisos)
VARIABLES_FIJADAS = ("DESVIOLAB_LIMITE_SOLICITUDES_MIN", "DESVIOLAB_ENTORNO", "DESVIOLAB_CONTADORES_DIR")


@pytest.fixture(autouse=True)
def _sin_llm_real(monkeypatch: pytest.MonkeyPatch, tmp_path_factory: pytest.TempPathFactory) -> None:
    for variable in VARIABLES_LLM + VARIABLES_FIJADAS:
        monkeypatch.delenv(variable, raising=False)

    try:
        import dotenv
    except ImportError:  # sin el extra `llm`, cargar_env() no lee ningún archivo
        pass
    else:
        buscar = dotenv.find_dotenv

        def sin_env_del_proyecto(*args: object, **kwargs: object) -> str:
            ruta = buscar(*args, **kwargs)
            return "" if ruta and Path(ruta).resolve() == ENV_DEL_PROYECTO else ruta

        monkeypatch.setattr(dotenv, "find_dotenv", sin_env_del_proyecto)

    def sin_red(*_a: object, **_k: object) -> None:
        raise AssertionError("las pruebas no pueden llamar a la red (CLAUDE.md §9.2 regla 7)")

    monkeypatch.setattr(urllib.request, "urlopen", sin_red)

    from sim_core import agent_llm, asistente

    # Bloque C: segunda barrera. Con DESVIOLAB_ENTORNO=pruebas los clientes HTTP del agente y de la Sala
    # se niegan antes de abrir la conexión, aunque `urlopen` no esté sustituido. Las pruebas que ejercitan
    # el cliente con un transporte simulado borran esta variable de forma explícita.
    monkeypatch.setenv("DESVIOLAB_ENTORNO", "pruebas")
    # DL-04: límite de solicitudes holgado en las pruebas; las del limitador usan uno explícito
    monkeypatch.setenv("DESVIOLAB_LIMITE_SOLICITUDES_MIN", "100000")
    registros = tmp_path_factory.mktemp("logs")
    monkeypatch.setattr(agent_llm, "RUTA_LOGS_DEFAULT", registros / "agente")
    monkeypatch.setattr(asistente, "RUTA_LOGS_SALA", registros / "sala")
    # rc.3: el contador diario persistente del asistente escribe en un directorio temporal por prueba
    monkeypatch.setenv("DESVIOLAB_CONTADORES_DIR", str(registros / "contadores"))


@pytest.fixture()
def reloj_decisiones_cliente(monkeypatch: pytest.MonkeyPatch) -> None:
    """rc.3 (AI-06): sin el control temporal del servidor sobre las decisiones.

    Solo para las pruebas que verifican las reglas de decisión (ciclos, rechazo, escalamiento por los
    instantes declarados), escritas antes de que el servidor midiera el tiempo. El control temporal, que
    es el modo por defecto, lo prueban `tests/test_reloj_decisiones.py` y `test_sesiones_api.py`.
    """
    monkeypatch.setenv("DESVIOLAB_RELOJ_DECISIONES", "cliente")
