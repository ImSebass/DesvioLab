"""Barrera común de las pruebas (FIX19, CLAUDE.md §9.2 reglas 7 y 8).

`sim_core.agent_llm` carga `.env` al importarse. Con un `.env` real (claves y permisos en 1), una prueba
podría llamar al proveedor. En cada prueba:
- se borran del entorno las claves, URL, modelos y permisos de los LLM (una prueba que los necesite los
  fija con `monkeypatch.setenv`), y
- `urllib.request.urlopen` falla: ninguna prueba sale a la red. Las que prueban el cliente HTTP lo
  sustituyen con `monkeypatch.setattr`, que tiene prioridad sobre esta barrera.
"""

from __future__ import annotations

import urllib.request

import pytest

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
)


@pytest.fixture(autouse=True)
def _sin_llm_real(monkeypatch: pytest.MonkeyPatch) -> None:
    for variable in VARIABLES_LLM:
        monkeypatch.delenv(variable, raising=False)

    def sin_red(*_a: object, **_k: object) -> None:
        raise AssertionError("las pruebas no pueden llamar a la red (CLAUDE.md §9.2 regla 7)")

    monkeypatch.setattr(urllib.request, "urlopen", sin_red)
