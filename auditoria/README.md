# Auditoría y seguimiento de DesvioLab

Índice de la carpeta `auditoria/`, donde están todas las auditorías del proyecto. Los roles y las reglas de trabajo están en [`CLAUDE.md`](../CLAUDE.md) §9.

## Documentos de trabajo

| Archivo | Contenido |
|---|---|
| [`PARA_EL_DOCENTE.md`](PARA_EL_DOCENTE.md) | Resumen de resultados, decisiones pendientes y supuestos por validar con el docente |
| [`BACKLOG_MEJORAS.md`](BACKLOG_MEJORAS.md) | Tareas por prioridad, con archivos, criterios de aceptación y flujos E2E |
| [`CONVENCIONES.md`](CONVENCIONES.md) | Convenciones de código, ramas, commits e idioma |
| [`PLAN_QA_E2E.md`](PLAN_QA_E2E.md) | Plan de pruebas E2E en navegador |

## Auditorías, en orden

| Fecha | Dónde | Qué es |
|---|---|---|
| 2026-11-24 | [`AUDITORIA_INICIAL.md`](AUDITORIA_INICIAL.md), [`PLAN_AUTONOMO.md`](PLAN_AUTONOMO.md), [`VALIDACION_DOCUMENTACION.md`](VALIDACION_DOCUMENTACION.md) | Auditoría inicial, plan por fases y contraste de la documentación con el código |
| 2026-11-24 a 12-08 | [`revisiones/`](revisiones/) | Puntos de control: revisiones de Codex y resoluciones |
| 2026-12-08 a 12-09 | [`final/`](final/) | Consolidación v1 (rc.1 a rc.4): [`INFORME_CONSOLIDACION.md`](final/INFORME_CONSOLIDACION.md), auditorías internas y evidencia. Aquí escriben `comparar_resultados.py` y `manifiesto_resultados.py` |
| 2026-12-10 | [`cierre_antigravity/`](cierre_antigravity/) | Paquete de cierre de `v1.0.0-ag1`: [`INFORME_EJECUTIVO_FINAL.md`](cierre_antigravity/INFORME_EJECUTIVO_FINAL.md), [`MATRIZ_CIERRE_HALLAZGOS.csv`](cierre_antigravity/MATRIZ_CIERRE_HALLAZGOS.csv), evidencias, capturas y manifiestos |
| 2026-12-10 | [`AUDITORIA_EXTERNA_CLAUDE.md`](AUDITORIA_EXTERNA_CLAUDE.md) | Guía preparada para la auditoría externa |
| 2026-12-12 | [`claude/INFORME_AUDITORIA_CLAUDE.md`](claude/INFORME_AUDITORIA_CLAUDE.md) | Informe de la auditoría externa |
| 2026-12-12 | [`integral_duet/`](integral_duet/) | Programa integral de auditoría: [`INFORME_FINAL.md`](integral_duet/INFORME_FINAL.md), matriz de hallazgos y un informe por área |

Los reportes E2E de Antigravity están en `web/frontend/e2e/reportes/`.

## Reglas

- **Los registros históricos no se editan ni se borran** (`CLAUDE.md` §9.2 regla 1). Las resoluciones van en un archivo aparte.
- **Una auditoría nueva va en una subcarpeta de `auditoria/`**, nunca en la raíz, y se añade a esta tabla.
- Los registros antiguos conservan las rutas y los hashes de su momento. Para traducirlos: [`ORG-01_mapa_rutas.md`](revisiones/ORG-01_mapa_rutas.md) (traslado de las auditorías), [`T-54_mapa_rutas.md`](revisiones/T-54_mapa_rutas.md) (reorganización de carpetas) y [`T-04_mapa_hashes.md`](revisiones/T-04_mapa_hashes.md) (historial reescrito).
