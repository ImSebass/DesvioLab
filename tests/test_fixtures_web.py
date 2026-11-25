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

    assert PARAMETROS == list(PRODUCTOS.values())
    fixture = json.loads((RAIZ / "web/public/data/mock/parametros.json").read_text(encoding="utf-8"))
    assert fixture == [a_dict(p) for p in PRODUCTOS.values()]
    exportado = json.loads((RAIZ / "web/public/data/parametros.json").read_text(encoding="utf-8"))
    assert exportado == fixture

    from sim_core.params import obtener_escenario

    for esc, (capacidad, duracion, _nombre) in ESCENARIOS.items():
        assert capacidad == obtener_escenario(esc).c_disrupcion  # type: ignore[arg-type]
        assert duracion == obtener_escenario(esc).duracion_nominal_h  # type: ignore[arg-type]


def test_constantes_de_ruta_de_la_web_igual_params() -> None:
    dominio = (RAIZ / "web/frontend/src/dominio.ts").read_text(encoding="utf-8")
    assert float(re.search(r"export const L_P_KM = ([\d.]+);", dominio).group(1)) == L_P_KM  # type: ignore[union-attr]
    assert float(re.search(r"export const L_KM = ([\d.]+);", dominio).group(1)) == L_KM  # type: ignore[union-attr]
    # FIX07: umbrales y precio relativo
    for nombre, valor in (("Q_D", Q_D), ("Q_MIN_E", Q_MIN_E), ("Q_MIN_D", Q_MIN_D), ("ALPHA", ALPHA)):
        encontrado = re.search(rf"export const {nombre} = ([\d.]+);", dominio)
        assert encontrado and float(encontrado.group(1)) == valor, nombre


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
    patrones = [re.escape(f"{p.ea_kj_mol}") for p in PRODUCTOS.values()] + [r"0?\.0040\b", r"0?\.00139\b",
                                                                              r"0?\.00325\b", r"0?\.00499\b"]
    archivos = [*(RAIZ / "web/backend").glob("*.py"), *(RAIZ / "web/frontend/src").rglob("*.ts"),
                *(RAIZ / "web/frontend/src").rglob("*.tsx")]
    for archivo in archivos:
        texto = archivo.read_text(encoding="utf-8")
        for patron in patrones:
            assert not re.search(rf"(?<![\d.]){patron}(?!\d)", texto), f"{archivo.name}: {patron}"
