#!/usr/bin/env bash
# Regeneración completa de los resultados publicados (DL-09/F). Uso: bash scripts/regenerar_todo.sh <registro>
set -eu
REG="${1:-regeneracion.log}"
PY=.venv/Scripts/python
paso() { echo "== $(date -u +%FT%TZ) $*" | tee -a "$REG"; local t0=$SECONDS; "$@" >>"$REG" 2>&1; echo "   $((SECONDS - t0)) s" | tee -a "$REG"; }
paso $PY scripts/correr_experimentos.py
paso $PY scripts/correr_experimentos.py --q0-recien-cosechado
paso $PY scripts/correr_experimentos.py --q0-recien-cosechado --rechazo contraria
paso $PY scripts/explorar_frontera.py
echo "== fin $(date -u +%FT%TZ)" | tee -a "$REG"
