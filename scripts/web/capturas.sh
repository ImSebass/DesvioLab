#!/usr/bin/env bash
# Capturas de las 5 vistas en 3 tamaños con un navegador sin interfaz (DL-16).
# Uso: bash scripts/web/capturas.sh <carpeta> [url_base]   (requiere la web en marcha, p. ej. npm --prefix web run dev)
# Usa un perfil temporal para no chocar con un navegador abierto. Busca Edge, Chrome o Chromium en Windows (Git Bash)
# y en Linux; DESVIOLAB_NAVEGADOR fija otra ruta. Chromium instalado con snap no puede escribir en /tmp: usa capturas_cdp.mjs.
set -u
mkdir -p "$1"; SALIDA="$(cd "$1" && pwd)"; BASE="${2:-http://localhost:5173}"
NAVEGADOR="${DESVIOLAB_NAVEGADOR:-}"
if [ -z "$NAVEGADOR" ]; then
  for candidato in "/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" \
    "/c/Program Files/Google/Chrome/Application/chrome.exe" \
    /usr/bin/google-chrome /usr/bin/google-chrome-stable /usr/bin/chromium /usr/bin/chromium-browser /usr/bin/microsoft-edge; do
    if [ -x "$candidato" ]; then NAVEGADOR="$candidato"; break; fi
  done
fi
[ -x "$NAVEGADOR" ] || { echo "No se encontró Edge, Chrome ni Chromium. Indica su ruta en DESVIOLAB_NAVEGADOR." >&2; exit 1; }
# En Git Bash el navegador es un programa de Windows y necesita rutas de Windows; en Linux se usan tal cual.
ruta_nativa() { if command -v cygpath >/dev/null 2>&1; then cygpath -w "$1"; else printf '%s' "$1"; fi; }
PERFIL="$(mktemp -d)"
mkdir -p "$SALIDA"
for vista in "panel:/" "seguimiento:/seguimiento" "experimentos:/experimentos" "sala:/sala" "modelo:/modelo"; do
  nombre="${vista%%:*}"; ruta="${vista#*:}"
  for tam in "escritorio:1440,1000" "tableta:820,1180" "movil:390,1800"; do
    t="${tam%%:*}"; w="${tam#*:}"
    timeout 90 "$NAVEGADOR" --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$(ruta_nativa "$PERFIL")" \
      --force-device-scale-factor=1 --window-size="$w" --virtual-time-budget=9000 \
      --screenshot="$(ruta_nativa "$SALIDA/${nombre}_${t}.png")" "$BASE$ruta" >/dev/null 2>&1
  done
done
rm -rf "$PERFIL"
ls "$SALIDA" | wc -l
