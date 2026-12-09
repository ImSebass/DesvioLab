# Estado del proyecto — 2026-12-08 (cierre de la versión candidata)

## Referencias

- **Rama:** `chore/desviolab-v1-consolidacion`. Es local y no se ha subido.
- **Base:** `5b66e52`, con la etiqueta `baseline/pre-consolidacion-5b66e52`.
- **Candidata:** etiqueta local `v1.0.0-rc.2`. La anterior, `v1.0.0-rc.1`, se conserva.
- **Contrato:** 1.8.0.

## Calidad

| Comprobación | Línea base | rc.1 | rc.2 |
|---|---|---|---|
| `pytest` | 407 aprobadas, 1 omitida | 533 aprobadas, 9 omitidas, 5 xfail | **547 aprobadas, 9 omitidas, 0 xfail, 0 fallos** (556) |
| Malla completa de convergencia | — | con 5 xfail | 123 aprobadas, 0 omitidas, 0 xfail |
| `ruff check`, `ruff format --check` | limpio | limpio | limpio (163 archivos) |
| Vitest | 23 | 27 | 71 |
| `npm run lint`, `typecheck`, `build` | verde | verde | verde |
| `npm audit --omit=dev` | — | 0 vulnerabilidades altas | 0 |
| `pip-audit` (lock) | — | — | sin vulnerabilidades conocidas |
| E2E (Node + CDP, local) | — | sin ejecutar | 20 de 21 flujos (S-19, Google Fonts, abierto): `web/frontend/e2e/reportes/2026-12-08_dl_final_E2E.md` |

Hay 9 pruebas omitidas:

- 8 casos de la malla completa de convergencia, que solo corren con `DESVIOLAB_CONVERGENCIA_COMPLETA=1`;
- el contraste con Vensim, que no tiene CSV de referencia.

La CI de GitHub **no se ha ejecutado**, porque no hubo push. Su equivalente local está en `auditoria/final/verificacion_ci_local.md`.

## Qué cambió desde rc.1

- **Numérica:** se corrigieron los defectos A y B (DL-09). Se regeneraron todos los resultados y se compararon con T-58 (`auditoria/final/resultados_dl09.md`). Ninguna conclusión cambia.
- **Refactorización:** integrador, estrategias, `simular`, API y sensibilidad, con una huella de regresión idéntica en 269 casos (DL-15).
- **Seguridad:** `.env` ya no puede habilitar proveedores, y el modo de pruebas bloquea toda salida (DL-06, bloque C).
- **Web:** rediseño «Kilómetro» terminado, sin desbordamiento entre 320 y 1920 px en los dos temas. Se actualizó el E2E (DL-16).
- **CI:** `pip-audit` sobre el lock y el marcador `slow` registrado (DL-17).
- **Documentación científica:** informe §4.11, artículo v0.9 y `CLAUDE.md` §8, §10 y §11.

## Madurez científica

La verificación es amplia, pero la validación es limitada (`VALIDATION_MATRIX.md`). **El proyecto no está científicamente validado.** Faltan:

- el contraste con Vensim y con Simulink;
- la validación empírica con datos de transporte;
- la calibración del agente con un LLM, que dio 7/15 con κ = 0;
- las sesiones con participantes;
- una revisión PRISMA hecha por personas.

## Más detalle

- Cada actividad y hallazgo: `TASK_QUEUE.md`.
- Bloqueos externos: `BLOCKERS.md`.
- Siguiente paso: `HANDOFF.md`.
- Paquete para la auditoría externa: `auditoria/final/AUDITORIA_EXTERNA.md`.
