# Auditoría de infraestructura

**GitHub Actions** (lectura de la API de GitHub, 2026-12-12): las últimas ejecuciones en `main` (CI y Pages, 2026-12-09 y 2026-12-11) terminaron con éxito.
- `ci.yml`: ruff, pytest, integridad de resultados exportados, frontend (typecheck, lint, pruebas, build con `--base=/DesvioLab/`).
- `pages.yml`: tras CL-08, permisos `contents: read` por defecto y `pages`/`id-token` solo en el trabajo de publicación; construye con `workflow_dispatch` o tras un CI exitoso de un push del mismo repositorio; `npm ci --ignore-scripts`.
- `validacion_cientifica.yml`: validación científica aparte.
- Residual: acciones fijadas por etiqueta, no por SHA.

**GitHub Pages:** la configuración del sitio no se pudo leer por la API (el proxy no permite esa ruta). El sitio publicado responde y carga las cinco vistas.

**Render** (`render.yaml`): servicio `desviolab-api`, plan gratuito, `autoDeploy: true`, comprobación de salud `/api/salud`, `--no-proxy-headers`, CORS limitado a `https://imsebass.github.io`, `DESVIOLAB_PERMITIR_LLM=0`, 200 corridas en caché, 100 sesiones. `DESVIOLAB_MAX_PASOS_API` no está en el Blueprint: usa el valor por defecto del código (1440). El panel de Render (registros, variables y despliegues) requiere la sesión del propietario y **no se revisó**; no se pidió acceso.

**Producción:** `GET /api/salud` → `{"ok":true,"version":"1.8.0"}` antes del despliegue.
