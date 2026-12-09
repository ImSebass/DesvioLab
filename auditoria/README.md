# Auditoría y seguimiento de DesvioLab

Índice de la carpeta `auditoria/`. El flujo de trabajo y la propiedad de cada archivo están en [`CLAUDE.md`](../CLAUDE.md) §9.

| Archivo | Contenido |
|---|---|
| [`PARA_EL_DOCENTE.md`](PARA_EL_DOCENTE.md) | Resumen de resultados, decisiones pendientes y supuestos por validar con el docente |
| [`BACKLOG_MEJORAS.md`](BACKLOG_MEJORAS.md) | Tareas por prioridad, con archivos, criterios de aceptación y flujos E2E |
| [`AUDITORIA_INICIAL.md`](AUDITORIA_INICIAL.md) | Auditoría inicial del proyecto (2026-11-24) |
| [`CONVENCIONES.md`](CONVENCIONES.md) | Convenciones detectadas: ramas, commits, idioma, propiedad de archivos |
| [`VALIDACION_DOCUMENTACION.md`](VALIDACION_DOCUMENTACION.md) | Validación de la documentación frente al código, con la columna de cierre |
| [`PLAN_AUTONOMO.md`](PLAN_AUTONOMO.md) | Plan de trabajo por fases y puntos de control |
| [`PLAN_QA_E2E.md`](PLAN_QA_E2E.md) | Plan de pruebas E2E en navegador (Antigravity) |

## `revisiones/`

Registro histórico de los puntos de control. **No se editan** (`CLAUDE.md` §9.2 regla 1):

- `AAAA-MM-DD_revision_codex_loteN.md` y `AAAA-MM-DD_verificacion_codex_loteN.md`: reportes de Codex.
- `AAAA-MM-DD_resoluciones_loteN.md`: cómo resolvió Claude Code cada hallazgo.
- `T-NN_*.md`: comparativas y notas de tareas concretas.
- Mapas para leer los registros antiguos: [`T-04_mapa_hashes.md`](revisiones/T-04_mapa_hashes.md) (hashes anteriores a la reescritura del historial) y [`T-54_mapa_rutas.md`](revisiones/T-54_mapa_rutas.md) (rutas anteriores a la reorganización de carpetas).

Los reportes E2E de Antigravity están en `web/frontend/e2e/reportes/`.

**Cierre de la consolidación (`final/`):** paquete para la auditoría externa (`AUDITORIA_EXTERNA.md`), informe (`INFORME_CONSOLIDACION.md`), auditorías internas de rc.2 y rc.3 con sus resoluciones, y evidencia de validación (`verificacion_final/` de rc.2 y `verificacion_rc3/`).
