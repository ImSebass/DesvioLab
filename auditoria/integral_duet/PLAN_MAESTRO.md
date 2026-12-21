# Plan maestro aplicado

1. Partir de la rama de auditoría existente, sin tocar `main` hasta el merge.
2. Auditar código (Python `sim_core`, API FastAPI, frontend React) y CI; reproducir cada hallazgo con una prueba que falle antes de corregir.
3. Recorrer las cinco vistas en producción, en escritorio (1440 px) y móvil (500 px, mínimo del navegador usado), tema claro y oscuro, sin acciones que cambien datos más allá de una pregunta a la Sala.
4. Implementar el fin del seguimiento al llegar al destino sin alterar el motor ni el IR.
5. Revisar y endurecer la Sala IA sin sustituir el agente determinista ni usar modelos de pago.
6. Verificar: ruff, pytest, huellas de regresión, typecheck, lint, Vitest, build con `--base=/DesvioLab/`, `npm audit`, congelamiento visual.
7. Revisión independiente por una sesión que no hizo los cambios; corregir defectos demostrados.
8. Documentar (esta carpeta, `CHANGELOG.md`, `REGISTRO_CAMBIOS_ESPEC.md`, informe de auditoría).
9. Push, PR, CI, merge, despliegue en Pages y Render (autodeploy) y verificación en producción de solo lectura.

Criterios para publicar (regla R5 del propietario): pruebas aprobadas, sin defectos bloqueantes conocidos, frontend y backend compatibles (contrato 1.8.0 en ambos), resultados científicos íntegros (huellas), sin credenciales, diseño conservado y rollback disponible (`PLAN_ROLLBACK.md`).
