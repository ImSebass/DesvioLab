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


def test_las_pruebas_no_leen_el_env_del_proyecto(monkeypatch: pytest.MonkeyPatch) -> None:
    """ORG-04: con un `.env` real en la raíz, los scripts que lo cargan no cambian el resultado de las pruebas."""
    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    antes = dict(os.environ)
    assert entorno.cargar_env() is False
    assert dict(os.environ) == antes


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


def test_ag_h001_sin_permiso_llm_no_carga_env_ni_llama_red(tmp_path: Path) -> None:
    """AG-H001: fuera del modo pruebas y con DESVIOLAB_PERMITIR_LLM=0, agent_llm no carga .env ni llama urlopen."""
    import json
    import subprocess
    import sys

    (tmp_path / ".env").write_text(
        "DESVIOLAB_LLM_API_KEY=clave-del-env-no-cargar\nDESVIOLAB_PERMITIR_LLM=1\n", encoding="utf-8"
    )
    script = """
import json, os, urllib.request
from sim_core import agent_llm
from sim_core.contracts import ConfigCorrida
from sim_core.simulate import simular

env_cargada_al_importar = "DESVIOLAB_LLM_API_KEY" in os.environ
intentos = []
def prohibido(*a, **k):
    intentos.append(1)
    raise AssertionError("no debe intentar red")
urllib.request.urlopen = prohibido

os.environ["DESVIOLAB_LLM_API_KEY"] = "clave-presente-en-entorno"
os.environ["DESVIOLAB_LLM_API_URL"] = "http://127.0.0.1:1/fail"
os.environ["DESVIOLAB_PERMITIR_LLM"] = "0"

res = simular(ConfigCorrida(producto="fresa", escenario="D3", estrategia="E3", semilla=49, replica=7, usar_llm=True))
assert res.decisiones and all(r.fuente == "sustituto" for r in res.recomendaciones)
print(json.dumps({"env_al_importar": env_cargada_al_importar, "intentos_http": len(intentos)}))
"""
    entorno_hijo = {
        k: v for k, v in os.environ.items() if not k.startswith("DESVIOLAB_") and k != "OPENAI_API_KEY"
    }
    raiz = Path(__file__).resolve().parents[1]
    entorno_hijo["PYTHONPATH"] = str(raiz)
    salida = subprocess.run(
        [sys.executable, "-c", script],
        cwd=tmp_path,
        env=entorno_hijo,
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    datos = json.loads(salida.stdout.strip().splitlines()[-1])
    assert datos == {"env_al_importar": False, "intentos_http": 0}
