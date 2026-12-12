# Plan de despliegue

1. Verificación local completa (ver `RESULTADOS_PRUEBAS.md` §2).
2. `git push -u origin claude/auditoria-externa-cl01` (sin force push).
3. Pull request hacia `main` con el resumen de cambios y la verificación.
4. Esperar CI (`ci.yml`) en verde sobre el PR.
5. Merge a `main` sin reescribir historial (merge commit o squash; nunca force push).
6. Pages: `pages.yml` se lanza tras el CI exitoso del push a `main` y publica `https://imsebass.github.io/DesvioLab/`.
7. Render: `autoDeploy: true` despliega `main`; comprobar `GET https://desviolab-api.onrender.com/api/salud` → versión 1.8.0.
8. Verificación en producción, solo lectura: Seguimiento (la reproducción termina en la llegada), Sala IA (una pregunta; citas en «Datos citados»), coma decimal en el rótulo de la disrupción, resto de vistas cargan.
9. Si algo falla, `PLAN_ROLLBACK.md`.

No se usan servicios de pago ni se cambian variables de entorno en Render.
