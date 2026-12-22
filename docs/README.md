# Documentación de DesvioLab

Índice de la carpeta `docs/`. La especificación del modelo (ecuaciones, parámetros y reglas de trabajo) está en [`CLAUDE.md`](../CLAUDE.md), la fuente única de verdad. La instalación y el uso, en el [`README.md`](../README.md) de la raíz; para preparar un equipo con Linux, [`GUIA_LINUX.md`](GUIA_LINUX.md).

## Documentación por fases

| Carpeta | Contenido |
|---|---|
| [`01_revision_prisma/`](01_revision_prisma/) | Revisión sistemática: protocolo PRISMA, diagrama de flujo, registros de búsqueda y de texto completo, matriz de extracción y matriz de vacíos |
| [`02_modelo_matematico/`](02_modelo_matematico/) | Modelo matemático (`modelo_matematico.md`), registro de parámetros, verificación numérica y guía de contraste con Vensim (`guia_vensim.md`) |
| [`03_arquitectura_hitl/`](03_arquitectura_hitl/) | Arquitectura tecnológica, protocolo de interacción humano–IA, procedimiento para las sesiones con participantes, y calibración y evaluación del agente |
| [`04_resultados_articulo/`](04_resultados_articulo/) | Informe final, borrador del artículo, `datos/` (CSV y JSON del factorial), `figuras/`, `sensibilidad/` y `evidencia/` (resultados anteriores conservados) |
| [`05_entregables/`](05_entregables/) | Documentos en Word y PDF (APA 7) que genera `scripts/generar_documentos.py`: se versionan desde `ORG-05`. Tras cambiar una fuente hay que regenerarlos. «Formulas y diagramas DesvioLab» es del 27-nov-2026 y no lo genera el script; su texto vigente es `fuentes/formulas_y_diagramas.md` |

## Gestión del proyecto

| Archivo | Contenido |
|---|---|
| [`gestion/HANDOFF.md`](gestion/HANDOFF.md) | **Empezar aquí:** en qué quedó el proyecto y cómo comprobarlo |
| [`gestion/PROJECT_STATE.md`](gestion/PROJECT_STATE.md) | Estado actual y calidad verificada |
| [`gestion/ROADMAP.md`](gestion/ROADMAP.md) | Lo hecho y lo que sigue |
| [`gestion/BLOCKERS.md`](gestion/BLOCKERS.md) | Bloqueos y dependencias externas |
| [`gestion/TASK_QUEUE.md`](gestion/TASK_QUEUE.md) | Cola de tareas y hallazgos del programa de consolidación v1 |
| [`gestion/DECISIONS.md`](gestion/DECISIONS.md) | Decisiones de arquitectura (ADR) |
| [`gestion/MODEL_MATRIX.md`](gestion/MODEL_MATRIX.md) | Trazabilidad entre ecuaciones, código y pruebas |
| [`gestion/VALIDATION_MATRIX.md`](gestion/VALIDATION_MATRIX.md) | Qué está validado y qué no |
| [`gestion/CHANGELOG.md`](gestion/CHANGELOG.md) | Cambios por versión |
| [`gestion/TABLERO.md`](gestion/TABLERO.md) | Checklist de tareas, dependencias, contratos JSON con ejemplos, archivos de datos, solicitudes entre agentes y bitácora (archivo compartido, `CLAUDE.md` §9.1) |
| [`gestion/DISENO_UI.md`](gestion/DISENO_UI.md) | Sistema de diseño del sitio web |
| [`gestion/REGISTRO_CAMBIOS_ESPEC.md`](gestion/REGISTRO_CAMBIOS_ESPEC.md) | Registro de cambios de `CLAUDE.md` (antes su §11) y estados anteriores de las pruebas (H-23, rc.3) |
| [`gestion/referencias_ui/`](gestion/referencias_ui/) | Referencias visuales del diseño (`Referencia1..4.png`, solo lectura) |

## Fuera de `docs/`

- [`auditoria/`](../auditoria/README.md): todas las auditorías, backlog, plan de QA, convenciones y documento para el docente.
- [`scripts/README.md`](../scripts/README.md): qué hace cada script.
- [`web/README.md`](../web/README.md): desarrollo local del sitio.
- `material/`: guías de estudio y póster; la propuesta queda solo en local por los datos personales (`material/README.md`).
