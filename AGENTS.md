# AGENTS.md — DesvioLab

Instrucciones operativas para los agentes (Claude Code, Codex CLI y Antigravity CLI). **Antes de tocar nada, lee `CLAUDE.md`**: es la fuente única de verdad de ecuaciones, parámetros, roles (§9.1) y reglas (§9.2). Si este archivo y `CLAUDE.md` difieren, gana `CLAUDE.md`. Dueño de este archivo: Claude Code.

## Roles

Claude Code hace todo el trabajo y es dueño del repositorio, salvo `web/frontend/e2e/**` (Antigravity, QA y E2E) y los reportes de Codex (revisor, no escribe código) en `auditoria/revisiones/`. Tabla completa y reglas del tablero compartido: `CLAUDE.md` §9.1 (no se repiten aquí, H-23).

## Flujo por tarea

spec (en `auditoria/BACKLOG_MEJORAS.md`) → implementación → integración → punto de control → cierre.

1. Claude Code marca la tarea `[~]` en `docs/gestion/TABLERO.md` y crea la rama desde `main`: `tNN-descripcion` (dos dígitos, minúsculas, sin tildes, guiones). Si la tarea separa spec y código: `tNNa-…` antes que `tNNb-…`.
2. Implementa solo lo especificado, con sus pruebas unitarias.
3. Con la definición de terminado en verde: `merge --no-ff` en `main`, borra la rama, marca `[x] revisión y E2E pendientes` y añade la fila en `docs/gestion/REGISTRO_CAMBIOS_ESPEC.md` (el antiguo `CLAUDE.md` §11, H-23).
4. **Punto de control (por lotes):** Codex revisa los diffs integrados desde el punto anterior, ejecuta las pruebas y deja su reporte en `auditoria/revisiones/`; Antigravity ejecuta los flujos E2E de las tareas del lote. Claude Code no edita esos reportes: registra la resolución de cada hallazgo en `auditoria/revisiones/AAAA-MM-DD_resoluciones_loteN.md` (reporte, hallazgo, commit, nota). Con todo en verde, la tarea pasa a `[x]`.

## Commits

En español, en imperativo y empezando por el ID de la tarea (`T-02: incluir la semilla en run_id de corridas no canónicas`); el cuerpo explica el porqué y cita los hallazgos de la auditoría. El formateo masivo y los cambios de finales de línea van en commits aislados. Remoto: repositorio **privado** en GitHub (T-60); se hace `push` de `main` tras integrar, y de ninguna otra rama salvo decisión del equipo (`CLAUDE.md` §9.2 regla 10, que prevalece). Detalle en `auditoria/CONVENCIONES.md` §6.

## Definición de terminado (`CLAUDE.md` §9.2 regla 9)

```bash
python -m pytest -q             # en verde
ruff check .                    # sin errores (reglas fijadas en pyproject.toml, T-14)
ruff format --check .           # sin cambios pendientes
npm --prefix web run build      # si se tocó web/ (tsc --noEmit + vite build)
npm --prefix web run lint       # si se tocó web/ (ESLint)
npm --prefix web test           # si se tocó web/ (Vitest)
```

El CI (`.github/workflows/ci.yml`) ejecuta lo mismo cuando haya remoto.

Además: sin `NaN`/`inf` en el JSON exportado, contrato validado, tablero y registro de cambios (`docs/gestion/REGISTRO_CAMBIOS_ESPEC.md`) actualizados.

## Para Codex (revisión)

Por cada punto de control: lista de merges desde el anterior (`git log --merges`), revisión de cada diff contra su spec del backlog y `CLAUDE.md`, ejecución de `pytest -q`, `ruff check` y `npm --prefix web run build`, y un reporte `auditoria/revisiones/PC-N_codex.md` con hallazgos (archivo, línea, criterio incumplido). Codex no modifica código.

## Reglas que no se negocian

Están en `CLAUDE.md` §9.2 (ecuaciones y parámetros solo de `CLAUDE.md`, contratos como frontera, `web/public/data/` solo desde `export.py`, sin aleatoriedad sin semilla ni llamadas reales al LLM, secretos solo en `.env`). Este archivo no las repite para que no diverjan (H-23).
