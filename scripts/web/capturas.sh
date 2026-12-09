#!/usr/bin/env bash
# Capturas de las 5 vistas en 3 tamaños con un navegador sin interfaz (DL-16).
# Uso: bash scripts/web/capturas.sh <carpeta> [url_base]   (requiere la web en marcha, p. ej. npm --prefix web run dev)
# Usa Edge con un perfil temporal para no chocar con un navegador abierto; si no está, Chrome.
set -u
mkdir -p "$1"; SALIDA="$(cd "$1" && pwd)"; BASE="${2:-http://localhost:5173}"
NAVEGADOR="/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
[ -x "$NAVEGADOR" ] || NAVEGADOR="/c/Program Files/Google/Chrome/Application/chrome.exe"
PERFIL="$(mktemp -d)"
mkdir -p "$SALIDA"
for vista in "panel:/" "seguimiento:/seguimiento" "experimentos:/experimentos" "sala:/sala" "modelo:/modelo"; do
  nombre="${vista%%:*}"; ruta="${vista#*:}"
  for tam in "escritorio:1440,1000" "tableta:820,1180" "movil:390,1800"; do
    t="${tam%%:*}"; w="${tam#*:}"
    timeout 90 "$NAVEGADOR" --headless=new --disable-gpu --hide-scrollbars --user-data-dir="$(cygpath -w "$PERFIL")" \
      --force-device-scale-factor=1 --window-size="$w" --virtual-time-budget=9000 \
      --screenshot="$(cygpath -w "$SALIDA")\\${nombre}_${t}.png" "$BASE$ruta" >/dev/null 2>&1
  done
done
rm -rf "$PERFIL"
ls "$SALIDA" | wc -l
