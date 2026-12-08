# AGENTS.md — DesvioLab

Instrucciones operativas para los agentes (Claude Code, Codex CLI y Antigravity CLI). **Antes de tocar nada, lee `CLAUDE.md`**: es la fuente única de verdad de ecuaciones, parámetros, roles (§9.1) y reglas (§9.2). Si este archivo y `CLAUDE.md` difieren, gana `CLAUDE.md`. Dueño de este archivo: Claude Code.

## Roles (reparto de T-37, `CLAUDE.md` §9.1)

| Agente | Rol | Escribe en |
|---|---|---|
| Claude Code | Todo el trabajo: spec, implementación (código y pruebas unitarias), documentación e integración en `main` | Todo el repositorio, salvo `web/frontend/e2e/**` y los reportes de Codex |
| Codex CLI | Revisor y tester: revisa los diffs integrados y ejecuta las pruebas; **no escribe código** | Solo sus reportes en `auditoria/revisiones/` |
| Antigravity CLI | QA funcional y E2E (`auditoria/PLAN_QA_E2E.md`); no modifica código de producción | `web/frontend/e2e/**` (reportes en `web/frontend/e2e/reportes/`) |

`docs/gestion/TABLERO.md` es compartido: Claude Code marca las tareas y Antigravity añade una línea por fallo en §5. Codex no escribe en el tablero: sus peticiones van en su reporte de `auditoria/revisiones/` y Claude Code las traslada a §5 (*Solicitudes*) o al backlog.

## Flujo por tarea

spec (en `auditoria/BACKLOG_MEJORAS.md`) → implementación → integración → punto de control → cierre.

1. Claude Code marca la tarea `[~]` en `docs/gestion/TABLERO.md` y crea la rama desde `main`: `tNN-descripcion` (dos dígitos, minúsculas, sin tildes, guiones). Si la tarea separa spec y código: `tNNa-…` antes que `tNNb-…`.
2. Implementa solo lo especificado, con sus pruebas unitarias.
3. Con la definición de terminado en verde: `merge --no-ff` en `main`, borra la rama, marca `[x] revisión y E2E pendientes` y añade la entrada en `CLAUDE.md` §11.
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

Además: sin `NaN`/`inf` en el JSON exportado, contrato validado, tablero y §11 actualizados.

## Para Codex (revisión)

Por cada punto de control: lista de merges desde el anterior (`git log --merges`), revisión de cada diff contra su spec del backlog y `CLAUDE.md`, ejecución de `pytest -q`, `ruff check` y `npm --prefix web run build`, y un reporte `auditoria/revisiones/PC-N_codex.md` con hallazgos (archivo, línea, criterio incumplido). Codex no modifica código.

## Reglas que no se negocian

- Ecuaciones y parámetros solo salen de `CLAUDE.md`. Todo supuesto nuevo se marca `# SUPUESTO:` y se agrega a `CLAUDE.md`.
- `sim_core/contracts.py` es la frontera Python ↔ web. Cambiarlo sube `CONTRACT_VERSION` y se replica en `web/frontend/src/types/contracts.ts` en la misma tarea.
- `web/public/data/` (salvo `mock/`) solo lo escribe `sim_core/export.py`; la regeneración completa se hace una vez, en la fase prevista.
- Sin aleatoriedad sin semilla y sin llamadas reales al LLM (`usar_llm=false`).
- Secretos solo en `.env` (ignorado por git); nunca en código, logs ni JSON.
