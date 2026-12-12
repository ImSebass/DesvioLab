"""Pruebas del emulador de telemetría y del trazado del corredor (T-10)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sim_core import telemetry
from sim_core.export import exportar_corredor
from sim_core.params import L_KM, L_P_KM


def test_geojson_del_nucleo(tmp_path: Path) -> None:
    """El trazado vive en sim_core/datos, la telemetría lo usa y export publica una copia idéntica."""
    ruta = Path(telemetry.__file__).resolve().parent / "datos" / "corredor.geojson"
    assert ruta == telemetry.RUTA_GEOJSON and ruta.exists()

    datos = json.loads(ruta.read_text(encoding="utf-8"))
    inicio = datos["features"][0]["geometry"]["coordinates"][0]
    pamplona = datos["features"][1]["geometry"]["coordinates"][0]
    fin = datos["features"][1]["geometry"]["coordinates"][-1]
    for km, (lon, lat) in ((0.0, inicio), (L_P_KM, pamplona), (L_KM, fin)):
        assert telemetry.interpolar_coordenada(km) == pytest.approx((lat, lon), abs=1e-6)

    copia = exportar_corredor(tmp_path)
    assert json.loads(copia.read_text(encoding="utf-8")) == datos


def test_geojson_ausente_falla_con_mensaje_claro(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match=r"corredor\.geojson"):
        telemetry._cargar_rutas(tmp_path / "no_existe.geojson")


def test_geojson_incompleto_falla(tmp_path: Path) -> None:
    ruta = tmp_path / "corredor.geojson"
    ruta.write_text(json.dumps({"features": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="dos tramos"):
        telemetry._cargar_rutas(ruta)


def test_except_exception_solo_en_agent_llm() -> None:
    """Criterio de T-10: las capturas amplias del núcleo son solo las documentadas.

    agent_llm.py: el agente LLM cae al sustituto ante cualquier fallo. api.py (CL-06): el middleware de límites
    convierte un error no controlado en el 500 con `{"error": …}` dentro de la capa CORS.
    """
    raiz = Path(telemetry.__file__).resolve().parent
    con_captura = sorted(
        p.name for p in raiz.glob("*.py") if "except Exception" in p.read_text(encoding="utf-8")
    )
    assert con_captura == ["agent_llm.py", "api.py"]
