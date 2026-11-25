"""Archivos estáticos del sitio (FIX11, fallo E2E F-01 del lote 2: 404 de /favicon.ico)."""

from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def test_index_declara_un_icono_que_existe() -> None:
    """Sin <link rel="icon">, el navegador pide /favicon.ico y la consola registra un 404."""
    html = (RAIZ / "web/frontend/index.html").read_text(encoding="utf-8")
    enlace = re.search(r'<link rel="icon"[^>]*href="/([^"]+)"', html)
    assert enlace, "index.html no declara <link rel=\"icon\">"
    icono = RAIZ / "web/public" / enlace.group(1)  # publicDir de Vite
    assert icono.is_file(), icono
    assert icono.read_text(encoding="utf-8").lstrip().startswith("<svg")
