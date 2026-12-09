"""Fuente única de parámetros en fixtures y web (T-11)."""

from __future__ import annotations

import json
import re
from pathlib import Path

from sim_core.contracts import a_dict
from sim_core.params import ALPHA, L_KM, L_P_KM, PRODUCTOS, Q_D, Q_MIN_D, Q_MIN_E

RAIZ = Path(__file__).resolve().parents[1]


def test_parametros_fixtures_igual_params() -> None:
    from web.backend.generar_fixtures import PARAMETROS
    from web.backend.mock import ESCENARIOS

    assert list(PRODUCTOS.values()) == PARAMETROS
    fixture = json.loads((RAIZ / "web/public/data/mock/parametros.json").read_text(encoding="utf-8"))
    assert fixture == [a_dict(p) for p in PRODUCTOS.values()]
    exportado = json.loads((RAIZ / "web/public/data/parametros.json").read_text(encoding="utf-8"))
    assert exportado == fixture

    from sim_core.params import obtener_escenario

    for esc, (capacidad, duracion, _nombre) in ESCENARIOS.items():
        assert capacidad == obtener_escenario(esc).c_disrupcion  # type: ignore[arg-type]
        assert duracion == obtener_escenario(esc).duracion_nominal_h  # type: ignore[arg-type]


def test_catalogo_generado_de_la_web_esta_al_dia() -> None:
    """H-22 (rc.3): la web toma ruta, umbrales, α, modo de rechazo y escenarios de un archivo generado
    desde params.py; si params.py cambia sin regenerarlo, esta prueba falla."""
    from web.backend.generar_catalogo import DESTINO, generar

    assert DESTINO.read_text(encoding="utf-8") == generar(), "python -m web.backend.generar_catalogo"
    catalogo = DESTINO.read_text(encoding="utf-8")
    for nombre, valor in (
        ("L_P_KM", L_P_KM),
        ("L_KM", L_KM),
        ("Q_D", Q_D),
        ("Q_MIN_E", Q_MIN_E),
        ("Q_MIN_D", Q_MIN_D),
        ("ALPHA", ALPHA),
    ):
        encontrado = re.search(rf"export const {nombre} = ([\d.]+);", catalogo)
        assert encontrado and float(encontrado.group(1)) == valor, nombre


def test_dominio_no_repite_valores_del_catalogo() -> None:
    """H-22: dominio.ts re-exporta los valores del catálogo; no define sus propias copias."""
    dominio = (RAIZ / "web/frontend/src/dominio.ts").read_text(encoding="utf-8")
    for nombre in ("L_P_KM", "L_KM", "Q_D", "Q_MIN_E", "Q_MIN_D", "ALPHA", "MODO_RECHAZO"):
        assert not re.search(rf"export const {nombre}\b", dominio), nombre
    assert "from './catalogo.generado'" in dominio
    # Las descripciones de escenarios se construyen; no hay porcentajes ni duraciones literales
    assert not re.search(r"\b(60|30) %|\b(12|24|36|8) h\b", dominio)


def test_sin_umbrales_literales_en_mock_ni_en_la_sala() -> None:
    """FIX07 (Codex lote 2, T-11): los fixtures y los textos de la Sala no repiten umbrales ni α."""
    mock = (RAIZ / "web/backend/mock.py").read_text(encoding="utf-8")
    # 1000 solo como conversión kJ → J, nunca como inventario I0
    for literal in (".70", ".50", ".75", "(1000", "1000 -", ") * 1000"):
        assert literal not in mock, literal
    sala = (RAIZ / "web/frontend/src/views/Sala.tsx").read_text(encoding="utf-8")
    assert not re.search(r"\b(75|70|50)\s?%", sala)


def test_sin_parametros_cineticos_literales_en_la_web() -> None:
    """Criterio de T-11: ningún archivo de código de la web repite Ea o k_ref del catálogo."""
    patrones = [re.escape(f"{p.ea_kj_mol}") for p in PRODUCTOS.values()] + [
        r"0?\.0040\b",
        r"0?\.00139\b",
        r"0?\.00325\b",
        r"0?\.00499\b",
    ]
    archivos = [
        *(RAIZ / "web/backend").glob("*.py"),
        *(RAIZ / "web/frontend/src").rglob("*.ts"),
        *(RAIZ / "web/frontend/src").rglob("*.tsx"),
    ]
    for archivo in archivos:
        texto = archivo.read_text(encoding="utf-8")
        for patron in patrones:
            assert not re.search(rf"(?<![\d.]){patron}(?!\d)", texto), f"{archivo.name}: {patron}"


def _pct(fraccion: float) -> str:
    return f"{round(100 * fraccion)} %"


def _num(valor: float) -> str:
    return f"{valor:g}".replace(".", ",")


def test_textos_del_modelo_igual_params() -> None:
    """FIX09 (Codex lote 2, T-35): las copias en texto de la vista Modelo coinciden con sim_core.params.
    Los textos de los escenarios ya no son copias: los construye dominio.ts con el catálogo (H-22)."""
    modelo = (RAIZ / "web/frontend/src/views/Modelo.tsx").read_text(encoding="utf-8")
    assert f"km {_num(L_P_KM)}" in modelo and f"km {_num(L_KM)}" in modelo
    assert f"α = {ALPHA:.2f}".replace(".", ",") in modelo
