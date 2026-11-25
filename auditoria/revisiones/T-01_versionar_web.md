# Revisión de T-01 · Versionar el sitio web

- **Rama:** `t01-versionar-web` (7ef8669, ef48df2, 19b7b3d, 1818065, 5241288) · **Implementación:** Codex CLI · **Revisión e integración:** Claude Code · **Merge:** `3876c4a` (2026-11-24)
- **Spec:** `auditoria/BACKLOG_MEJORAS.md` T-01.

## 1. Verificación de Codex (trasladada desde `docs/TABLERO.md`, T-33)

Texto original de Codex, sin cambios de contenido:

**Verificación de T-01 en PowerShell.** Desde la raíz del repositorio se creó un clon temporal de la rama. Los comandos de instalación, build y arranque se ejecutaron desde la raíz de ese clon.

```powershell
$clon = Join-Path $env:TEMP ('DesvioLab-T01-' + [guid]::NewGuid().ToString('N'))
git clone --no-local --single-branch --branch t01-versionar-web . $clon
Set-Location -LiteralPath $clon
git status --porcelain
npm.cmd --prefix web/frontend ci
npm.cmd --prefix web/frontend run build
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r web/backend/requirements.txt
.\.venv\Scripts\python.exe -m pip install -e ".[api,dev]"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check web/backend
.\.venv\Scripts\python.exe -m uvicorn web.backend.main:app --host 127.0.0.1 --port 18731
```

Con Uvicorn en ejecución, desde otra terminal:

```powershell
Invoke-RestMethod http://127.0.0.1:18731/api/salud
```

El clon de `19b7b3d` compiló con Node 24.22.0, npm 11.19.1 y Vite 7.3.8. Los 158 JSON de `dist/data/` coincidieron por SHA-256 con los de `web/public/data/` (14 114 575 bytes). La API respondió `{"ok":true,"version":"1.0.0"}`. Pytest completó 112 pruebas y omitió la comparación nominal por falta del CSV de Vensim. Ruff 0.17.6 señaló seis hallazgos en el código incorporado: I001 (2), FURB167 (1), RUF007 (2) y SIM102 (1).

## 2. Revisión de Claude Code

| Criterio | Resultado |
|---|---|
| Sin `.env`, claves, `node_modules`, `dist/` ni `.cache/` en el diff | Conforme (40 archivos: `web/`, `.gitignore`, `docs/TABLERO.md`) |
| `Propuesta Final.docx` ignorado | Conforme: `git check-ignore --no-index -v` → `.gitignore:43` (sigue en el historial hasta T-04) |
| `5241288` solo de estilo | Conforme: `pairwise`, `re.DOTALL`, orden de imports y un `if` anidado combinado; los fixtures regenerados en `1818065` y en `5241288` son idénticos entre sí y a los versionados |
| `ruff check web/backend` | `All checks passed!` |
| `pytest -q` en un clon limpio | 112 aprobadas, 1 omitida (CSV nominal de Vensim ausente) |
| `npm ci` y `npm run build` en un clon limpio | Correctos; `git status` limpio tras el build |

Observaciones no bloqueantes: finales de línea mixtos en `docs/TABLERO.md` (→ T-32) y el bloque de verificación suelto en el tablero (→ T-33). El backlog prevé E2E F-01 y F-10 (Antigravity) sobre `main`.
