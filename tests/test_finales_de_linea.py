"""FIX14 (Codex lote 4, T-36): los datos se escriben en UTF-8 con LF en cualquier sistema operativo.

En Windows, `Path.write_text` traducía "\\n" a "\\r\\n" y `csv` usa "\\r\\n" en todos los sistemas, así que
los archivos generados no eran idénticos byte a byte a los publicados (LF). Ver CLAUDE.md §9.2 regla 7.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

from sim_core.contracts import CONTRACT_VERSION
from sim_core.export import escribir_csv, escribir_texto, exportar_corredor, exportar_corrida_referencia

RAIZ = Path(__file__).resolve().parents[1]
DATOS = (
    RAIZ / "web" / "public" / "data",
    RAIZ / "docs" / "04_resultados_articulo" / "datos",
    RAIZ / "tests" / "fixtures" / "vensim",
)


def test_escribir_texto_usa_lf_y_utf8(tmp_path: Path) -> None:
    ruta = escribir_texto(tmp_path / "a" / "x.json", '{\n  "calidad": "ñ"\n}\n')
    assert ruta.read_bytes() == '{\n  "calidad": "ñ"\n}\n'.encode()


def test_escribir_csv_usa_lf(tmp_path: Path) -> None:
    ruta = escribir_csv(
        tmp_path / "x.csv", [{"producto": "fresa", "valor": 1.5}, {"producto": "res", "valor": 2}]
    )
    assert ruta.read_bytes() == b"producto,valor\nfresa,1.5\nres,2\n"


def test_export_de_r007_identico_byte_a_byte_al_publicado(tmp_path: Path) -> None:
    """Rehace la corrida ilustrativa con el escritor de producción y la compara con la publicada."""
    run_id = exportar_corrida_referencia(tmp_path)
    for sub in ("corridas", "telemetria"):
        nuevo = (tmp_path / sub / f"{run_id}.json").read_bytes()
        publicado = (DATOS[0] / sub / f"{run_id}.json").read_bytes()
        # T-47: un cambio de CONTRACT_VERSION que no cambia la forma de ResultadoCorrida (1.5.0 solo añade
        # PreguntaSala y RespuestaSala) no regenera los datos publicados (§9.2 regla 5): se compara todo
        # salvo el valor del campo "version".
        publicado = re.sub(rb'"version": "[0-9.]+"', f'"version": "{CONTRACT_VERSION}"'.encode(), publicado)
        assert b"\r" not in nuevo
        assert nuevo == publicado, sub
    assert exportar_corredor(tmp_path).read_bytes() == (DATOS[0] / "corredor.geojson").read_bytes()


def _versionados() -> list[Path]:
    try:
        salida = subprocess.run(
            ["git", "ls-files", "-z", "--", *(str(d.relative_to(RAIZ)) for d in DATOS)],
            cwd=RAIZ,
            capture_output=True,
            check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("sin git: no se puede listar los archivos versionados")
    return [RAIZ / p for p in salida.decode().split("\0") if p]


def test_datos_versionados_sin_crlf() -> None:
    archivos = [p for p in _versionados() if p.suffix in (".json", ".csv", ".geojson")]
    assert len(archivos) > 100
    con_cr = [str(p.relative_to(RAIZ)) for p in archivos if b"\r" in p.read_bytes()]
    assert con_cr == []


def test_barrera_de_pruebas_sin_claves_ni_red() -> None:
    """FIX19: aunque exista un .env real, dentro de una prueba no hay claves, permisos ni red."""
    import os
    import urllib.request

    from tests.conftest import VARIABLES_LLM

    assert all(not os.environ.get(v) for v in VARIABLES_LLM)
    with pytest.raises(AssertionError, match="red"):
        urllib.request.urlopen("https://example.invalid")
