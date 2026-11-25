"""Agente LLM: carga de .env (T-05) y registro del cliente (T-06). Sin llamadas a la red."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from sim_core import agent_llm


def test_carga_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / ".env").write_text("DESVIOLAB_LLM_API_KEY=clave-de-prueba\nDESVIOLAB_LLM_MODEL=\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("DESVIOLAB_LLM_API_KEY", raising=False)
    monkeypatch.delenv("DESVIOLAB_LLM_MODEL", raising=False)
    assert agent_llm.cargar_env() is True
    assert os.environ["DESVIOLAB_LLM_API_KEY"] == "clave-de-prueba"
    # Variable vacía en .env → se usa el valor por defecto
    assert (os.environ.get("DESVIOLAB_LLM_MODEL") or agent_llm.MODELO_LLM_DEFAULT) == "gpt-4o-mini"


def test_carga_env_no_pisa_el_entorno(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / ".env").write_text("DESVIOLAB_LLM_MODEL=modelo-del-archivo\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DESVIOLAB_LLM_MODEL", "modelo-del-entorno")
    agent_llm.cargar_env()
    assert os.environ["DESVIOLAB_LLM_MODEL"] == "modelo-del-entorno"


def test_env_ignorado_y_plantilla_versionada() -> None:
    raiz = Path(agent_llm.__file__).resolve().parents[1]
    salida = subprocess.run(["git", "check-ignore", ".env"], cwd=raiz, capture_output=True, text=True, check=False)
    assert salida.stdout.strip() == ".env"
    plantilla = (raiz / ".env.example").read_text(encoding="utf-8")
    for variable in ("DESVIOLAB_LLM_API_KEY=", "DESVIOLAB_LLM_API_URL=", "DESVIOLAB_LLM_MODEL=gpt-4o-mini",
                     "DESVIOLAB_PERMITIR_LLM=0"):
        assert variable in plantilla
