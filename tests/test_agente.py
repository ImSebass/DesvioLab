"""Agente LLM: carga de .env (T-05) y registro del cliente (T-06). Sin llamadas a la red."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from sim_core import agent_llm


def test_carga_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / ".env").write_text(
        "DESVIOLAB_LLM_API_KEY=clave-de-prueba\nDESVIOLAB_LLM_MODEL=\n", encoding="utf-8"
    )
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
    salida = subprocess.run(
        ["git", "check-ignore", ".env"], cwd=raiz, capture_output=True, text=True, check=False
    )
    if (raiz / ".git").exists():
        assert salida.stdout.strip() == ".env"
    else:
        # Copia sin historial (p. ej., el paquete de auditoría): la regla de .gitignore se comprueba directamente
        assert ".env" in [
            linea.strip() for linea in (raiz / ".gitignore").read_text(encoding="utf-8").splitlines()
        ]
    plantilla = (raiz / ".env.example").read_text(encoding="utf-8")
    for variable in (
        "DESVIOLAB_LLM_API_KEY=",
        "DESVIOLAB_LLM_API_URL=",
        "DESVIOLAB_LLM_MODEL=gpt-4o-mini",
    ):
        assert variable in plantilla
    # Bloque C (DL-06): los permisos no se activan desde .env; la plantilla solo los documenta comentados
    lineas = [linea.strip() for linea in plantilla.splitlines()]
    assert not any(linea.startswith("DESVIOLAB_PERMITIR_") for linea in lineas)
    assert "# DESVIOLAB_PERMITIR_LLM=1" in lineas
    assert "DESVIOLAB_ENTORNO=" in lineas


def _lineas(directorio: Path) -> list[dict[str, object]]:
    import json

    archivo = directorio / "interacciones.jsonl"
    return [json.loads(linea) for linea in archivo.read_text(encoding="utf-8").splitlines() if linea.strip()]


def test_log_registra_cliente(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """T-06: cada línea del JSONL dice qué cliente respondió; nunca se llama a la red."""
    from sim_core.experiments import (
        _cliente_llm_determinista_prompt,
        calibrar_llm_vs_sustituto,
        construir_estados_calibracion_estratificados,
    )

    estado = construir_estados_calibracion_estratificados()[0]
    agent_llm.limpiar_cache_llm()

    # Cliente inyectado (pruebas)
    dir_inyectado = tmp_path / "inyectado"
    for _ in range(2):  # FIX13: un cliente inyectado solo usa la caché con cliente_id explícito
        agent_llm.recomendar_llm(
            estado,
            cliente_llm=_cliente_llm_determinista_prompt,
            directorio_logs=dir_inyectado,
            cliente_id="local",
        )
    lineas = _lineas(dir_inyectado)
    assert [linea["cliente"] for linea in lineas] == ["inyectado", "inyectado"]
    assert lineas[1]["cache_hit"] is True

    # Cliente HTTP real (sustituido aquí por una función local)
    agent_llm.limpiar_cache_llm()
    monkeypatch.setenv("DESVIOLAB_PERMITIR_LLM", "1")
    monkeypatch.setattr(agent_llm, "_llamar_api_openai_compatible", _cliente_llm_determinista_prompt)
    dir_real = tmp_path / "openai"
    agent_llm.recomendar_llm(estado, directorio_logs=dir_real)
    assert [linea["cliente"] for linea in _lineas(dir_real)] == ["openai"]

    # Fallo de ambos intentos → sustituto, con el cliente registrado
    def falla(*_a: object) -> str:
        raise RuntimeError("sin red")

    agent_llm.limpiar_cache_llm()
    dir_fallo = tmp_path / "fallo"
    rec = agent_llm.recomendar_llm(estado, cliente_llm=falla, directorio_logs=dir_fallo)
    assert rec.fuente == "sustituto"
    assert (
        _lineas(dir_fallo)[-1]["cliente"] == "inyectado"
        and _lineas(dir_fallo)[-1]["fallback_sustituto"] is True
    )

    # Calibración local
    dir_calibracion = tmp_path / "calibracion"
    monkeypatch.setattr(agent_llm, "RUTA_LOGS_DEFAULT", dir_calibracion)
    calibrar_llm_vs_sustituto(n_corridas=3)
    assert {linea["cliente"] for linea in _lineas(dir_calibracion)} == {"determinista_local"}
    # Ninguna línea lleva la clave del proveedor
    texto = (dir_calibracion / "interacciones.jsonl").read_text(encoding="utf-8")
    assert "API_KEY" not in texto


def test_cache_no_mezcla_clientes(tmp_path: Path) -> None:
    """FIX06 (Codex lote 2, T-06): una respuesta en caché nunca se atribuye a otro cliente."""
    from sim_core.experiments import (
        _cliente_llm_determinista_prompt,
        construir_estados_calibracion_estratificados,
    )

    estado = construir_estados_calibracion_estratificados()[0]
    agent_llm.limpiar_cache_llm()
    agent_llm.recomendar_llm(
        estado,
        cliente_llm=_cliente_llm_determinista_prompt,
        directorio_logs=tmp_path,
        nombre_cliente="determinista_local",
        cliente_id="local",
    )
    agent_llm.recomendar_llm(
        estado, cliente_llm=_cliente_llm_determinista_prompt, directorio_logs=tmp_path, cliente_id="local"
    )
    agent_llm.recomendar_llm(
        estado, cliente_llm=_cliente_llm_determinista_prompt, directorio_logs=tmp_path, cliente_id="local"
    )
    lineas = [(linea["cliente"], linea["cache_hit"]) for linea in _lineas(tmp_path)]
    # El cliente inyectado no reutiliza la respuesta del determinista local: la pide él mismo y
    # solo después la reutiliza, registrando que la produjo él
    assert lineas == [("determinista_local", False), ("inyectado", False), ("inyectado", True)]


def _clientes_distinguibles():  # type: ignore[no-untyped-def]
    """Dos clientes inyectados que recomiendan acciones opuestas (contraejemplo de Codex, lote 2b)."""
    from sim_core.experiments import _cliente_llm_determinista_prompt

    def cliente(accion: str):  # type: ignore[no-untyped-def]
        def llamar(sistema: str, usuario: str, modelo: str, semilla: int) -> str:
            rec = json.loads(_cliente_llm_determinista_prompt(sistema, usuario, modelo, semilla))
            rec["accion"] = accion
            return json.dumps(rec)

        return llamar

    return cliente("continuar"), cliente("desviar")


def test_cache_no_mezcla_dos_clientes_inyectados(tmp_path: Path) -> None:
    """FIX13 (Codex lote 2b, FIX06): sin cliente_id, un cliente inyectado no usa la caché."""
    from sim_core.experiments import construir_estados_calibracion_estratificados

    estado = construir_estados_calibracion_estratificados()[0]
    a, b = _clientes_distinguibles()
    agent_llm.limpiar_cache_llm()
    rec_a = agent_llm.recomendar_llm(estado, cliente_llm=a, modelo="m", directorio_logs=tmp_path)
    rec_b = agent_llm.recomendar_llm(estado, cliente_llm=b, modelo="m", directorio_logs=tmp_path)
    rec_b2 = agent_llm.recomendar_llm(estado, cliente_llm=b, modelo="m2", directorio_logs=tmp_path)
    assert (rec_a.accion, rec_b.accion, rec_b2.accion) == ("continuar", "desviar", "desviar")
    assert [linea["cache_hit"] for linea in _lineas(tmp_path)] == [False, False, False]
    assert all(linea["cliente_id"] is None for linea in _lineas(tmp_path))


def test_cache_separa_clientes_inyectados_por_cliente_id(tmp_path: Path) -> None:
    """FIX13: con cliente_id explícito la caché se usa y no se cruza entre identidades."""
    from sim_core.experiments import construir_estados_calibracion_estratificados

    estado = construir_estados_calibracion_estratificados()[0]
    a, b = _clientes_distinguibles()
    agent_llm.limpiar_cache_llm()
    acciones = [
        agent_llm.recomendar_llm(
            estado, cliente_llm=f, cliente_id=i, modelo="m", directorio_logs=tmp_path
        ).accion
        for f, i in ((a, "A"), (b, "B"), (b, "B"), (a, "A"))
    ]
    assert acciones == ["continuar", "desviar", "desviar", "continuar"]
    assert [(linea["cliente_id"], linea["cache_hit"]) for linea in _lineas(tmp_path)] == [
        ("A", False),
        ("B", False),
        ("B", True),
        ("A", True),
    ]


@pytest.mark.parametrize("vacio", ["", "   ", "\t"])
def test_cliente_id_vacio_cuenta_como_ausente(tmp_path: Path, vacio: str) -> None:
    """FIX13 (Codex lote 3): un cliente_id vacío no reactiva la caché compartida."""
    from sim_core.experiments import construir_estados_calibracion_estratificados

    estado = construir_estados_calibracion_estratificados()[0]
    a, b = _clientes_distinguibles()
    agent_llm.limpiar_cache_llm()
    acciones = [
        agent_llm.recomendar_llm(
            estado, cliente_llm=f, cliente_id=vacio, modelo="m", directorio_logs=tmp_path
        ).accion
        for f in (a, b)
    ]
    assert acciones == ["continuar", "desviar"]
    assert [(linea["cliente_id"], linea["cache_hit"]) for linea in _lineas(tmp_path)] == [
        (None, False),
        (None, False),
    ]
    assert agent_llm._CACHE_MEMORIA == {}


def test_log_sin_credenciales_de_la_url(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """FIX13 (Codex lote 3): usuario, contraseña, ruta y consulta de la URL nunca llegan al log."""
    from sim_core.experiments import (
        _cliente_llm_determinista_prompt,
        construir_estados_calibracion_estratificados,
    )

    url = "https://usuario:CONTRASENA_FALSA@api.example.invalid:8443/v1/chat?key=MARCADOR_DE_PRUEBA"
    monkeypatch.setenv("DESVIOLAB_PERMITIR_LLM", "1")
    monkeypatch.setenv("DESVIOLAB_LLM_API_URL", url)
    # Transporte local: no hay peticiones de red
    monkeypatch.setattr(agent_llm, "_llamar_api_openai_compatible", _cliente_llm_determinista_prompt)
    estado = construir_estados_calibracion_estratificados()[0]
    agent_llm.limpiar_cache_llm()
    for _ in range(2):
        agent_llm.recomendar_llm(estado, directorio_logs=tmp_path)
    texto = "".join(f.read_text(encoding="utf-8") for f in tmp_path.glob("*.jsonl"))
    for secreto in ("usuario", "CONTRASENA_FALSA", "MARCADOR_DE_PRUEBA", "key=", "/v1/chat"):
        assert secreto not in texto
    lineas = _lineas(tmp_path)
    assert [(linea["cliente"], linea["cliente_id"], linea["cache_hit"]) for linea in lineas] == [
        ("openai", "https://api.example.invalid:8443", False),
        ("openai", "https://api.example.invalid:8443", True),
    ]


@pytest.mark.parametrize(
    ("url", "secretos"),
    [
        # Codex lote 4, hallazgo alto: urllib cita la URL entera en el error «unknown url type».
        ("relative/test?key=MARCADOR_DE_PRUEBA", ("MARCADOR_DE_PRUEBA", "relative/test", "key=")),
        # Codex lote 4, hallazgo medio: el puerto no numérico hacía fallar el log antes del sustituto.
        ("https://example.invalid:abc/path?key=MARCADOR_DE_PRUEBA", ("MARCADOR_DE_PRUEBA", ":abc", "/path")),
        ("https://usuario:CONTRASENA_FALSA@example.invalid:abc/x", ("usuario", "CONTRASENA_FALSA", ":abc")),
    ],
)
def test_url_mal_formada_nunca_llega_completa_al_log(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, url: str, secretos: tuple[str, ...]
) -> None:
    """FIX13 (Codex lote 4): sin red; el fallo ocurre al construir la petición y cae al sustituto."""
    from sim_core.experiments import construir_estados_calibracion_estratificados

    monkeypatch.setenv("DESVIOLAB_PERMITIR_LLM", "1")
    monkeypatch.setenv("DESVIOLAB_LLM_API_KEY", "clave-ficticia")
    monkeypatch.setenv("DESVIOLAB_LLM_API_URL", url)
    monkeypatch.delenv("DESVIOLAB_ENTORNO", raising=False)  # transporte simulado (bloque C)
    monkeypatch.setattr(
        agent_llm.urllib.request, "urlopen", lambda *a, **k: pytest.fail("no debe haber tráfico de red")
    )
    estado = construir_estados_calibracion_estratificados()[0]
    agent_llm.limpiar_cache_llm()
    rec = agent_llm.recomendar_llm(estado, directorio_logs=tmp_path, usar_cache=False)
    assert rec.fuente == "sustituto"
    texto = "".join(f.read_text(encoding="utf-8") for f in tmp_path.glob("*.jsonl"))
    for secreto in secretos:
        assert secreto not in texto, secreto
    (linea,) = _lineas(tmp_path)
    assert linea["cliente_id"] == agent_llm.URL_INVALIDA
    assert linea["fallback_sustituto"] is True and linea["errores"]


def test_errores_del_cliente_sin_urls_con_credenciales(tmp_path: Path) -> None:
    """Un error que cita una URL con credenciales (de cualquier cliente) solo deja su origen en el log."""
    from sim_core.experiments import construir_estados_calibracion_estratificados

    def cliente(*_args: object) -> str:
        raise RuntimeError("fallo en https://usuario:CONTRASENA_FALSA@api.example.invalid/v1?key=MARCADOR")

    estado = construir_estados_calibracion_estratificados()[0]
    agent_llm.recomendar_llm(estado, cliente_llm=cliente, directorio_logs=tmp_path)
    texto = "".join(f.read_text(encoding="utf-8") for f in tmp_path.glob("*.jsonl"))
    for secreto in ("usuario", "CONTRASENA_FALSA", "MARCADOR", "/v1"):
        assert secreto not in texto
    assert "https://api.example.invalid" in texto


@pytest.mark.parametrize(
    ("url", "esperado"),
    [
        ("https://api.openai.com/v1/chat/completions", "https://api.openai.com"),
        ("http://127.0.0.1:8000/v1", "http://127.0.0.1:8000"),
        ("https://[::1]:8443/v1", "https://[::1]:8443"),
        ("https://[2001:DB8::1]/x", "https://[2001:db8::1]"),
        ("HTTPS://Usuario:Clave@Host.Example:443/x?key=1#f", "https://host.example:443"),
        ("http://localhost", "http://localhost"),
    ],
)
def test_sanear_url_validas(url: str, esperado: str) -> None:
    assert agent_llm.sanear_url(url) == esperado


@pytest.mark.parametrize(
    "url",
    [
        "http://[::1",  # Codex lote 4b: IPv6 mal formada
        "ftp://example.invalid/path",  # Codex lote 4b: esquema no admitido
        "https://bad host.invalid/path",  # Codex lote 4b: host con espacio
        "relative/test?key=X",
        "https://example.invalid:abc/path",
        "https://example.invalid:70000",
        "https://example.invalid:0",
        "https://999.1.1.1/",
        "https://[zz::1]/",
        "https://exa_mple.com",
        "https://host..com",
        "https://",
        "://",
        "",
        "javascript:alert(1)",
        "https://example.com\n/x",
    ],
)
def test_sanear_url_invalidas(url: str) -> None:
    assert agent_llm.sanear_url(url) == agent_llm.URL_INVALIDA


URLS_RECORRIDO = [
    "http://[::1?key=MARCADOR",
    "ftp://MARCADOR.invalid/path",
    "https://bad host.invalid/MARCADOR",
    "relative/test?key=MARCADOR",
    "https://example.invalid:abc/path?key=MARCADOR",
    "https://usuario:MARCADOR@api.example.invalid:8443/v1/chat?key=MARCADOR",
]


@pytest.mark.parametrize("url", URLS_RECORRIDO)
def test_todos_los_puntos_de_log_usan_sanear_url(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, url: str
) -> None:
    """FIX13 definitivo: con la misma URL, los tres puntos de log (respuesta, acierto de caché y fallo con
    sustituto) registran `sanear_url(url)` como `cliente_id` y ningún error cita la URL ni sus partes."""
    from sim_core.experiments import (
        _cliente_llm_determinista_prompt,
        construir_estados_calibracion_estratificados,
    )

    esperado = agent_llm.sanear_url(url)
    estado = construir_estados_calibracion_estratificados()[0]
    monkeypatch.setenv("DESVIOLAB_PERMITIR_LLM", "1")
    monkeypatch.setenv("DESVIOLAB_LLM_API_KEY", "clave-ficticia")
    monkeypatch.setenv("DESVIOLAB_LLM_API_URL", url)

    # 1) Fallo del cliente HTTP real → sustituto. El transporte falla citando la URL completa.
    llamadas: list[str] = []

    def transporte(req: object, **_: object) -> None:
        llamadas.append(str(getattr(req, "full_url", "")))
        raise agent_llm.urllib.error.URLError(f"no se pudo conectar con {url}")

    monkeypatch.delenv("DESVIOLAB_ENTORNO", raising=False)  # transporte simulado (bloque C)
    monkeypatch.setattr(agent_llm.urllib.request, "urlopen", transporte)
    agent_llm.limpiar_cache_llm()
    rec = agent_llm.recomendar_llm(estado, directorio_logs=tmp_path / "fallo", usar_cache=False)
    assert rec.fuente == "sustituto"
    if esperado == agent_llm.URL_INVALIDA:
        assert llamadas == []  # una URL inválida no se usa para conectar
    (linea,) = _lineas(tmp_path / "fallo")
    assert linea["cliente_id"] == esperado
    assert len(linea["errores"]) == 2

    # 2) Respuesta válida y 3) acierto de caché, con el mismo endpoint configurado.
    monkeypatch.setattr(agent_llm, "_llamar_api_openai_compatible", _cliente_llm_determinista_prompt)
    agent_llm.limpiar_cache_llm()
    for _ in range(2):
        agent_llm.recomendar_llm(estado, directorio_logs=tmp_path / "ok")
    lineas = _lineas(tmp_path / "ok")
    assert [(x["cliente_id"], x["cache_hit"]) for x in lineas] == [(esperado, False), (esperado, True)]

    texto = "".join(f.read_text(encoding="utf-8") for f in tmp_path.rglob("*.jsonl"))
    assert "MARCADOR" not in texto
    assert url not in texto
    for parte in ("bad host", "usuario", "/v1/chat", "key="):
        assert parte not in texto
