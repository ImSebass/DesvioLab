# Estado del proyecto — programa integral Duet (2026-12-12)

- **Repositorio:** `ImSebass/DesvioLab`. Base auditada: `main` = `e2341f7` (`v1.0.0-ag1`).
- **Rama de trabajo:** `claude/auditoria-externa-cl01` (el programa sugería `chore/duet-integral-audit-v2`; se conservó la rama ya iniciada para no reescribir historial).
- **Commits de la rama:** `CL-AUD-01` a `CL-AUD-09` y `CL-IA-01`, `CL-IA-02` (incluye `CL-IA-03` y `CL-IA-05`), `CL-IA-04`. Lista en `REGISTRO_MEJORAS.md`.
- **Contrato de datos:** 1.8.0 (sin cambios). **Huellas de regresión:** idénticas a la base.
- **Diseño DL-16R:** sin cambios en `web/frontend/src/styles`, fuentes ni `index.html`.
- **Producción antes del despliegue:** API `{"ok":true,"version":"1.8.0"}`; web en GitHub Pages con datos exportados y simulador en vivo.

## Fases del programa

| Fase | Estado | Evidencia |
|---|---|---|
| 0 Reconocimiento | Hecha | `INVENTARIO_TECNICO.md` |
| 1 Arquitectura, backend, frontend | Hecha | `AUDITORIA_ARQUITECTURA.md`, `AUDITORIA_BACKEND.md`, `AUDITORIA_FRONTEND.md` |
| 2 Auditoría funcional en navegador | Hecha en producción (solo lectura); sin navegador local | `AUDITORIA_FRONTEND.md` §2 |
| 3 Motor matemático y fin de corridas | Hecha (fin visual en la llegada) | `AUDITORIA_MATEMATICA.md` |
| 4 Sala IA | Hecha | `AUDITORIA_INTELIGENCIA_ARTIFICIAL.md` |
| 5 Evaluación científica | Documental | `AUDITORIA_CIENTIFICA.md` |
| 6 Seguridad | Hecha | `AUDITORIA_SEGURIDAD.md` |
| 7 Infraestructura | Hecha salvo el panel de Render (requiere la sesión del propietario) | `AUDITORIA_INFRAESTRUCTURA.md` |
| 8 Mejoras | Hechas | `REGISTRO_MEJORAS.md` |
| 9 Pruebas | Hechas | `RESULTADOS_PRUEBAS.md` |
| 10 Revisión independiente | Hecha (sesión aparte); defectos corregidos en `CL-AUD-09` | `RESULTADOS_PRUEBAS.md` §3 |
| Publicación y verificación | Ver `PLAN_DESPLIEGUE.md` e `INFORME_FINAL.md` | |
