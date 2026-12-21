#!/usr/bin/env bash
# Prepara DesvioLab en Linux, macOS o WSL después de clonar el repositorio (guía: docs/GUIA_LINUX.md).
# Uso: bash scripts/preparar_linux.sh            crea .venv, instala Python y la web, y copia .env.example a .env
#      bash scripts/preparar_linux.sh --sin-web  solo la parte de Python
#      PYTHON=python3.12 bash scripts/preparar_linux.sh   elige el intérprete
# Se puede repetir: reutiliza el .venv y nunca sobrescribe un .env existente. No usa sudo.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

CON_WEB=1
case "${1:-}" in
  "") ;;
  --sin-web) CON_WEB=0 ;;
  *) echo "Opción desconocida: $1 (solo --sin-web)" >&2; exit 2 ;;
esac
fallar() { echo "ERROR: $*" >&2; exit 1; }

if [ -z "${PYTHON:-}" ]; then
  # 3.11 primero: es la versión de referencia y la de la CI.
  for candidato in python3.11 python3.12 python3.13 python3.14 python3; do
    if command -v "$candidato" >/dev/null 2>&1; then PYTHON="$candidato"; break; fi
  done
fi
[ -n "${PYTHON:-}" ] || fallar "no se encontró Python. Instala Python 3.11 o posterior."
"$PYTHON" -c 'import sys; sys.exit(sys.version_info < (3, 11))' || fallar "$PYTHON es anterior a 3.11."

if [ "$CON_WEB" = 1 ]; then
  command -v node >/dev/null 2>&1 || fallar "no se encontró Node.js 22.12 o posterior (o usa --sin-web)."
  node -e 'const [a, b] = process.versions.node.split(".").map(Number); process.exit(a > 22 || (a === 22 && b >= 12) ? 0 : 1)' \
    || fallar "Node.js $(node --version) es anterior a 22.12 (o usa --sin-web)."
fi

if [ -d .venv ] && [ ! -x .venv/bin/python ]; then
  fallar ".venv no es de este sistema (¿copiado desde Windows?). Bórralo y repite."
fi
if [ ! -d .venv ]; then
  echo "== Entorno virtual con $("$PYTHON" --version)"
  "$PYTHON" -m venv .venv || { rm -rf .venv; fallar "no se pudo crear .venv. En Debian y Ubuntu: sudo apt install python3-venv"; }
fi
echo "== Dependencias de Python (requirements.lock); tarda unos minutos"
.venv/bin/python -m pip install --disable-pip-version-check -r requirements.lock

if [ "$CON_WEB" = 1 ]; then
  echo "== Dependencias de la web (npm ci)"
  npm --prefix web/frontend ci --no-fund --no-audit
fi

if [ ! -e .env ]; then
  cp .env.example .env
  chmod 600 .env
  echo "== .env creado desde .env.example (sin claves; solo hacen falta para los LLM)"
fi

.venv/bin/python -c 'import sim_core.api; print("== sim_core importa correctamente")'
cat <<'FIN'

Listo. Siguientes pasos:
  source .venv/bin/activate
  python -m pytest -q
  uvicorn sim_core.api:app --reload --port 8000     # terminal 1
  npm --prefix web run dev                          # terminal 2: http://127.0.0.1:5173
FIN
