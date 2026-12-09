"""Bloque C: ninguna prueba ni sesión de desarrollo llama a un proveedor sin autorización explícita.

Reproduce la causa de la llamada accidental del 2026-12-08: un `.env` real con clave **y** permiso.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from sim_core import agent_llm, asistente, entorno
from sim_core.entorno import SalidaBloqueada


def test_env_aporta_claves_pero_no_permisos(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / ".env").write_text(
        "DESVIOLAB_CHAT_API_KEY=clave-ficticia-123456\nDESVIOLAB_PERMITIR_CHAT=1\nDESVIOLAB_PERMITIR_LLM=1\n",
        encoding="utf-8",
    )
    monkeypatch.chdir(tmp_path)
    try:
        assert entorno.cargar_env() is True
        assert os.environ.get("DESVIOLAB_CHAT_API_KEY") == "clave-ficticia-123456"
        assert "DESVIOLAB_PERMITIR_CHAT" not in os.environ
        assert "DESVIOLAB_PERMITIR_LLM" not in os.environ
        assert sorted(entorno.IGNORADAS_ENV) == ["DESVIOLAB_PERMITIR_CHAT", "DESVIOLAB_PERMITIR_LLM"]
        assert asistente.chat_permitido() is False
    finally:
        os.environ.pop("DESVIOLAB_CHAT_API_KEY", None)


def test_env_no_pisa_el_entorno(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / ".env").write_text("DESVIOLAB_CHAT_MODEL=modelo-del-archivo\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DESVIOLAB_CHAT_MODEL", "modelo-del-entorno")
    entorno.cargar_env()
    assert os.environ["DESVIOLAB_CHAT_MODEL"] == "modelo-del-entorno"


def test_modo_pruebas_bloquea_antes_de_la_red(monkeypatch: pytest.MonkeyPatch) -> None:
    """Con clave y permiso en el entorno, el cliente se niega sin llegar a `urlopen`."""
    llamadas: list[object] = []
    monkeypatch.setattr(agent_llm.urllib.request, "urlopen", lambda *a, **k: llamadas.append(a))
    monkeypatch.setenv("DESVIOLAB_CHAT_API_KEY", "clave-ficticia-123456")
    monkeypatch.setenv("DESVIOLAB_LLM_API_KEY", "clave-ficticia-123456")
    monkeypatch.setenv("DESVIOLAB_PERMITIR_CHAT", "1")
    assert entorno.en_modo_pruebas()
    with pytest.raises(SalidaBloqueada):
        asistente.llamar_chat_openai_compatible([{"role": "user", "content": "hola"}], "m", 0.2, 10)
    with pytest.raises(SalidaBloqueada):
        agent_llm._llamar_api_openai_compatible("sistema", "usuario", "m", 1)
    assert llamadas == []


def test_la_sala_responde_con_plantilla_sin_red(monkeypatch: pytest.MonkeyPatch) -> None:
    """Flujo completo por HTTP con el chat «habilitado»: la respuesta es la plantilla y no hay red."""
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient

    from sim_core.api import GestorSimulacionAPI, create_app

    llamadas: list[object] = []
    monkeypatch.setattr(asistente.urllib.request, "urlopen", lambda *a, **k: llamadas.append(a))
    monkeypatch.setenv("DESVIOLAB_CHAT_API_KEY", "clave-ficticia-123456")
    monkeypatch.setenv("DESVIOLAB_PERMITIR_CHAT", "1")
    cliente = TestClient(create_app(GestorSimulacionAPI(precalentar=False)))
    corrida = cliente.post("/api/simular", json={"producto": "fresa", "escenario": "D3", "estrategia": "E3"})
    sesion = cliente.post("/api/sesiones").json()["sesion_id"]
    r = cliente.post(
        "/api/sala/preguntar",
        json={"run_id": corrida.json()["run_id"], "t_h": 72, "pregunta": "¿Qué pasa?", "sesion_id": sesion},
    )
    assert r.status_code == 200
    assert r.json()["fuente"] == "plantilla"
    assert llamadas == []
