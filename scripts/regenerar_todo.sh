#!/usr/bin/env bash
# Regeneración completa de los resultados publicados. Uso: bash scripts/regenerar_todo.sh <registro>
# Cada paso empieza con el árbol limpio: al terminar, sus salidas se confirman en un commit local propio,
# así `metadatos.json` de cada paso registra git_arbol_limpio = true y el commit exacto del que salió.
set -eu
REG="${1:-regeneracion.log}"
PREFIJO_COMMIT="${DESVIOLAB_PREFIJO_COMMIT:-AG-REGEN}"
if [ -x .venv/Scripts/python ]; then
  PY=.venv/Scripts/python
elif [ -x .venv/bin/python ]; then
  PY=.venv/bin/python
else
  PY=python3
fi
paso() {
  local nombre="$1"; shift
  echo "== $(date -u +%FT%TZ) $nombre: $*" | tee -a "$REG"
  local t0=$SECONDS
  "$@" >>"$REG" 2>&1
  echo "   $((SECONDS - t0)) s" | tee -a "$REG"
  git add -A docs/04_resultados_articulo web/public/data
  git commit -q -m "${PREFIJO_COMMIT}: regeneración, $nombre" || echo "   (sin cambios)" | tee -a "$REG"
}
[ -z "$(git status --porcelain)" ] || { echo "El árbol no está limpio" >&2; exit 1; }
paso "factorial principal y campañas" $PY scripts/correr_experimentos.py
paso "sensibilidad lote recién cosechado" $PY scripts/correr_experimentos.py --q0-recien-cosechado
paso "sensibilidad recién cosechado con rechazo contraria" $PY scripts/correr_experimentos.py --q0-recien-cosechado --rechazo contraria
paso "frontera Q0 × duración" $PY scripts/explorar_frontera.py
echo "== fin $(date -u +%FT%TZ)" | tee -a "$REG"
