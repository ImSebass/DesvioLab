"""Archivos estáticos del sitio (FIX11, fallo E2E F-01 del lote 2: 404 de /favicon.ico)."""

from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def test_index_declara_un_icono_que_existe() -> None:
    """Sin <link rel="icon">, el navegador pide /favicon.ico y la consola registra un 404."""
    html = (RAIZ / "web/frontend/index.html").read_text(encoding="utf-8")
    enlace = re.search(r'<link rel="icon"[^>]*href="/([^"]+)"', html)
    assert enlace, 'index.html no declara <link rel="icon">'
    icono = RAIZ / "web/public" / enlace.group(1)  # publicDir de Vite
    assert icono.is_file(), icono
    assert icono.read_text(encoding="utf-8").lstrip().startswith("<svg")


# S-19 (rc.3): fuentes servidas desde el propio sitio. Desde rc.4, la tipografía original (Inter, JetBrains Mono, Urbanist).
_FUENTES = RAIZ / "web/frontend/src/assets/fuentes"
_HOSTS_EXTERNOS = re.compile(r"https?://(?!127\.0\.0\.1|localhost)[^\s\"')]+", re.IGNORECASE)
_LICENCIA = {"inter": "LICENSE.txt", "jetbrains-mono": "OFL.txt", "urbanist": "OFL.txt"}


def test_index_y_estilos_no_cargan_recursos_externos() -> None:
    """Ni index.html ni las hojas de estilo piden recursos a otros hosts (Google Fonts incluido)."""
    archivos = [RAIZ / "web/frontend/index.html", *sorted((RAIZ / "web/frontend/src/styles").glob("*.css"))]
    for archivo in archivos:
        texto = archivo.read_text(encoding="utf-8")
        assert "fonts.googleapis" not in texto and "fonts.gstatic" not in texto, archivo
        assert not re.search(r'rel="(preconnect|dns-prefetch)"', texto), archivo
        externos = [u for u in _HOSTS_EXTERNOS.findall(texto) if not u.startswith("http://www.w3.org/")]
        assert not externos, (archivo, externos)


def test_fuentes_locales_existen_con_licencia_e_integridad() -> None:
    """Cada @font-face apunta a un WOFF2 local, sin modificar (SHA256SUMS) y con su licencia OFL."""
    import hashlib

    css = (RAIZ / "web/frontend/src/styles/fuentes.css").read_text(encoding="utf-8")
    urls = re.findall(r'url\("\.\./assets/fuentes/([a-z-]+)/([^"]+)"\)', css)
    assert len(urls) == 5 and css.count("font-display: swap") == 5
    assert {familia for familia, _ in urls} == set(_LICENCIA)
    for familia, nombre in urls:
        carpeta = _FUENTES / familia
        sumas = dict(
            reversed(linea.split(maxsplit=1))
            for linea in (carpeta / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
            if linea.strip()
        )
        ruta = carpeta / nombre
        assert ruta.read_bytes()[:4] == b"wOF2", nombre
        assert hashlib.sha256(ruta.read_bytes()).hexdigest() == sumas[nombre], nombre
        licencia = (carpeta / _LICENCIA[familia]).read_text(encoding="utf-8")
        assert "SIL Open Font License, Version 1.1" in licencia, familia
        # Texto completo de la licencia, no solo el aviso
        assert "SIL OPEN FONT LICENSE Version 1.1" in licencia, familia
    for familia in ("jetbrains-mono", "urbanist"):
        assert (_FUENTES / familia / "AUTHORS.txt").is_file()
    assert "fuentes.css" in (RAIZ / "web/frontend/src/main.tsx").read_text(encoding="utf-8")


def test_codigo_fuente_y_dist_sin_fuentes_ni_cdn_externos() -> None:
    """AG-H014: src/**/*.{ts,tsx}, vite.config.ts y dist/ no cargan Google Fonts ni CDNs externos."""
    archivos = [
        RAIZ / "web/frontend/vite.config.ts",
        *[
            p
            for p in sorted((RAIZ / "web/frontend/src").rglob("*.ts*"))
            if not p.name.endswith(".test.ts") and not p.name.endswith(".test.tsx")
        ],
    ]
    dist_dir = RAIZ / "web/frontend/dist"
    if dist_dir.is_dir():
        archivos.extend(sorted(p for ext in ("*.html", "*.css", "*.js") for p in dist_dir.rglob(ext)))
    permitidos = (
        "http://www.w3.org/",
        "https://desviolab-api.onrender.com",
        "https://github.com/",
        "https://react.dev/",
    )
    for archivo in archivos:
        texto = archivo.read_text(encoding="utf-8")
        assert "fonts.googleapis" not in texto and "fonts.gstatic" not in texto, archivo
        externos = [
            u for u in _HOSTS_EXTERNOS.findall(texto) if not any(u.startswith(ok) for ok in permitidos)
        ]
        assert not externos, (archivo, externos)
