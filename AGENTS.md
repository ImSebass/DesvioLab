# AGENTS.md — DesvioLab

Instrucciones operativas para los agentes (Codex CLI, Antigravity CLI y Claude Code). **Antes de tocar nada, lee `CLAUDE.md`**: es la fuente única de verdad de ecuaciones, parámetros, roles (§9.1) y reglas (§9.2). Si este archivo y `CLAUDE.md` difieren, gana `CLAUDE.md`. Dueño de este archivo: Claude Code.

## Roles y archivos propios (resumen de `CLAUDE.md` §9.1)

| Agente | Rol | Escribe en |
|---|---|---|
| Claude Code | Líder técnico, auditor y documentación; spec, revisión e integración en `main` | `CLAUDE.md`, `AGENTS.md`, `README.md`, `docs/**`, `auditoria/**`, `sim_core/contracts.py` |
| Codex CLI | Desarrollador principal; implementa con pruebas unitarias | `sim_core/**` (salvo `contracts.py`), `tests/**`, `web/**` (salvo `web/frontend/e2e/**`), `scripts/**`, configuración de la raíz |
| Antigravity CLI | QA funcional y E2E (`auditoria/PLAN_QA_E2E.md`); no modifica código de producción | `web/frontend/e2e/**` (reportes en `web/frontend/e2e/reportes/`) |

`docs/TABLERO.md` es compartido: cada agente marca `[~]`/`[x]` en sus tareas y Antigravity añade una línea por fallo en §5. Si necesitas un cambio en un archivo ajeno, pídelo en `docs/TABLERO.md` §5 (*Solicitudes*).

## Flujo por tarea

spec (Claude Code, en `auditoria/BACKLOG_MEJORAS.md`) → implementación (Codex) → revisión (Claude Code) → E2E (Antigravity, si aplica) → cierre (Claude Code integra en `main` con `merge --no-ff`).

1. Toma solo tareas con spec en el backlog. Implementa solo lo especificado.
2. Rama desde `main`: `tNN-descripcion` (dos dígitos, minúsculas, sin tildes, guiones). Si la tarea se divide por propiedad: `tNNa-…` (Claude Code) se integra antes que `tNNb-…` (Codex).
3. Marca la tarea `[~]` en `docs/TABLERO.md` al empezar y `[x]` con los archivos tocados al terminar. Una tarea a la vez por agente.
4. Nadie hace commits directos en `main` salvo Claude Code al integrar o al cerrar una tarea.

## Commits

En español, en imperativo y con el ID de la tarea; el cuerpo explica el porqué y cita los hallazgos de la auditoría (p. ej. `T-02: incluir la semilla en run_id de corridas no canónicas`). El formateo masivo y los cambios de finales de línea van en commits aislados. Detalle en `auditoria/CONVENCIONES.md` §6.

## Definición de terminado (`CLAUDE.md` §9.2 regla 9)

```bash
python -m pytest -q             # en verde
ruff check .                    # sin errores
npm --prefix web run build      # si se tocó web/ (tsc --noEmit + vite build)
```

Además: revisión de Claude Code aprobada, E2E en verde o "E2E: no aplica", documentación y tablero actualizados, sin `NaN`/`inf` en el JSON exportado y contrato validado.

## Reglas que no se negocian

- Ecuaciones y parámetros solo salen de `CLAUDE.md`. Todo supuesto nuevo se marca `# SUPUESTO:` y se pide a Claude Code que lo agregue a `CLAUDE.md`.
- `sim_core/contracts.py` es la frontera Python ↔ web. Cambiarlo sube `CONTRACT_VERSION` (lo hace Claude Code en `tNNa`); Codex replica el cambio en `web/frontend/src/types/contracts.ts`.
- `web/public/data/` (salvo `mock/`) solo lo escribe `sim_core/export.py`; nadie lo edita a mano.
- Sin aleatoriedad sin semilla y sin llamadas reales al LLM en las pruebas.
- Secretos solo en `.env` (ignorado por git); nunca en código, logs ni JSON.
