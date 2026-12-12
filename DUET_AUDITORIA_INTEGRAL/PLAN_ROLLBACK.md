# Plan de rollback

- **Punto de retorno:** `main` antes del merge = `e2341f7` (etiqueta `v1.0.0-ag1`). La etiqueta no se mueve.
- **Código:** `git revert -m 1 <commit de merge>` en una rama, PR y merge. No se usa `reset` ni force push sobre `main`.
- **Pages:** el revert dispara CI y Pages y publica la versión anterior. También se puede relanzar `pages.yml` con `workflow_dispatch` desde el commit anterior.
- **Render:** con `autoDeploy`, el revert en `main` redepliega la API anterior. Desde el panel de Render, el propietario puede volver a un despliegue anterior («Rollback»).
- **Datos:** ningún resultado exportado ni científico cambió; no hay datos que restaurar. El contrato sigue en 1.8.0, así que web y API de versiones distintas siguen siendo compatibles durante la transición.
- **Variables de entorno:** no se cambiaron; `DESVIOLAB_MAX_PASOS_API` usa el valor por defecto del código (1440).
