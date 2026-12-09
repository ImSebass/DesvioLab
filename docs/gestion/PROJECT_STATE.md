# Estado del proyecto — 2026-12-09 (cierre técnico de `v1.0.0-rc.3`, previo a la auditoría externa)

## Referencias

- **Rama:** `chore/desviolab-v1-consolidacion`. Es local y no se ha subido.
- **Base:** `5b66e52`, con la etiqueta `baseline/pre-consolidacion-5b66e52`.
- **Candidata:** etiqueta local `v1.0.0-rc.3`. Las anteriores, `v1.0.0-rc.1` y `v1.0.0-rc.2`, se conservan.
- **Contrato:** 1.8.0.

## Calidad

| Comprobación | Línea base | rc.1 | rc.2 | rc.3 |
|---|---|---|---|---|
| `pytest` | 407 aprobadas, 1 omitida | 533 aprobadas, 9 omitidas, 5 xfail | **547 aprobadas, 9 omitidas, 0 xfail, 0 fallos** (556) | **592 aprobadas, 9 omitidas, 0 xfail, 0 fallos** (601) |
| Malla completa de convergencia | — | con 5 xfail | 123 aprobadas, 0 omitidas, 0 xfail | 123 aprobadas, 0 omitidas |
| `ruff check`, `ruff format --check` | limpio | limpio | limpio (163 archivos) | limpio (175 archivos) |
| Vitest | 23 | 27 | 71 | 73 |
| `npm run lint`, `typecheck`, `build` | verde | verde | verde | verde |
| `npm audit --omit=dev` | — | 0 vulnerabilidades altas | 0 | 0 |
| `pip-audit` (lock) | — | — | sin vulnerabilidades conocidas | sin vulnerabilidades conocidas |
| E2E (Node + CDP, local) | — | sin ejecutar | 20 de 21 flujos (S-19, Google Fonts, abierto): `web/frontend/e2e/reportes/2026-12-08_dl_final_E2E.md` | **23 de 23** (S-19 resuelto; S-21 y S-22 nuevos): `web/frontend/e2e/reportes/2026-12-09_rc3_E2E.md` |

Hay 9 pruebas omitidas:

- 8 casos de la malla completa de convergencia, que solo corren con `DESVIOLAB_CONVERGENCIA_COMPLETA=1`;
- el contraste con Vensim, que no tiene CSV de referencia.

La CI de GitHub **no se ha ejecutado**, porque no hubo push. Su equivalente local está en `auditoria/final/verificacion_ci_local.md`.

## Qué cambió en rc.3

Ninguna ecuación, ningún parámetro y ningún resultado. El manifiesto de 245 archivos es idéntico, y las huellas de regresión, `c3cce6f5…` (269 casos) y `366bfa29…` (375), también. Contrato 1.8.0.

- **Fuentes locales (S-19, AI-13):** Barlow con licencia OFL 1.1. La web no hace solicitudes a terceros.
- **Seguridad:**
  - autoridad temporal del servidor sobre las decisiones (AI-06, mitigado);
  - tope diario persistente entre procesos (AI-09, mitigado);
  - IP del cliente tras el proxy (AS-01, verificado solo en local).
- **Web y documentación:** catálogo científico de la web generado desde `params.py` (H-22). `CLAUDE.md` separado en especificación, reglas e historia (H-23).
- **Auditoría interna de rc.3:** 9 hallazgos; 8 corregidos y 1 mitigado (`auditoria/final/auditoria_interna_rc3.md`).
- **Recuentos verificados:**
  - 14 actividades hechas y 4 que dependen de algo externo;
  - 26 hallazgos: 14 resueltos, 7 mitigados y 5 bloqueados por causas externas.
- **Evidencia:** `auditoria/final/verificacion_rc3/`.

## Qué cambió desde rc.1 (en rc.2)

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
