# Documentación de DesvioLab

Índice de la carpeta `docs/`. La especificación del modelo (ecuaciones, parámetros y reglas de trabajo) está en [`CLAUDE.md`](../CLAUDE.md), la fuente única de verdad. La instalación y el uso, en el [`README.md`](../README.md) de la raíz.

## Documentación por fases

| Carpeta | Contenido |
|---|---|
| [`01_revision_prisma/`](01_revision_prisma/) | Revisión sistemática: protocolo PRISMA, diagrama de flujo, registros de búsqueda y de texto completo, matriz de extracción y matriz de vacíos |
| [`02_modelo_matematico/`](02_modelo_matematico/) | Modelo matemático (`modelo_matematico.md`) y guía de contraste con Vensim (`guia_vensim.md`) |
| [`03_arquitectura_hitl/`](03_arquitectura_hitl/) | Arquitectura tecnológica, protocolo de interacción humano–IA y calibración del agente de recomendación (`calibracion_agente.md`) |
| [`04_resultados_articulo/`](04_resultados_articulo/) | Informe final, borrador del artículo, `datos/` (CSV y JSON del factorial), `figuras/`, `sensibilidad/` y `evidencia/` (resultados anteriores conservados) |
| [`05_entregables/`](05_entregables/) | Documentos en Word y PDF (APA 7) que genera `scripts/generar_documentos.py`: `fuentes/` y `plantilla/` se versionan; los `.docx`/`.pdf` no |

## Gestión del proyecto

| Archivo | Contenido |
|---|---|
| [`gestion/TABLERO.md`](gestion/TABLERO.md) | Checklist de tareas, dependencias, contratos JSON con ejemplos, archivos de datos, solicitudes entre agentes y bitácora (archivo compartido, `CLAUDE.md` §9.1) |
| [`gestion/DISENO_UI.md`](gestion/DISENO_UI.md) | Sistema de diseño del sitio web |
| [`gestion/REGISTRO_CAMBIOS_ESPEC.md`](gestion/REGISTRO_CAMBIOS_ESPEC.md) | Registro de cambios de `CLAUDE.md` (antes su §11) y estados anteriores de las pruebas (H-23, rc.3) |
| [`gestion/referencias_ui/`](gestion/referencias_ui/) | Referencias visuales del diseño (`Referencia1..4.png`, solo lectura) |

## Fuera de `docs/`

- [`auditoria/`](../auditoria/README.md): auditoría, backlog, planes de QA, documento para el docente y revisiones de Codex y Antigravity.
- [`web/README.md`](../web/README.md): desarrollo local del sitio.
- `material/`: material local no versionado (propuesta, guías de estudio, póster).
