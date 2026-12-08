# Estado del proyecto — 2026-12-08

**Rama:** `chore/desviolab-v1-consolidacion` (local, sin push). **Base:** `5b66e52` (etiqueta
`baseline/pre-consolidacion-5b66e52`). **Candidata:** etiqueta local `v1.0.0-rc.1`. **Contrato:** 1.8.0.

## Calidad
| Comprobación | Línea base | Ahora |
|---|---|---|
| `pytest` | 407 aprobadas, 1 omitida | 533 aprobadas, 9 omitidas, 5 xfail |
| `ruff check` / `ruff format --check` | limpio | limpio |
| Vitest | 23 | 27 |
| `npm run lint`, `typecheck`, `build` | verde | verde |
| `npm audit --omit=dev` | — | 0 vulnerabilidades altas |

Omitidas: 8 casos de la malla completa de convergencia (`DESVIOLAB_CONVERGENCIA_COMPLETA=1`) y el contraste
con Vensim (sin CSV). Xfail: los defectos A y B de `docs/02_modelo_matematico/verificacion_numerica.md`.

## Qué cambió
- **Seguridad de la API y de la Sala:** sesiones emitidas por el servidor, autoridad del servidor en el
  escalamiento, límites 401/413/429/503 (DL-04).
- **LLM:** presupuesto reservado por intento, cota de salida efectiva o bloqueo, uso por llamada (DL-05).
- **Privacidad:** redacción, registro mínimo, seudónimos y retención (DL-06).
- **Asistente:** sin información futura ni `run_id`, cupo devuelto en todo fallo, tope diario (DL-07).
- **Web:** validación de JSON, sesión, cercanía a Pamplona y contexto temporal (DL-16 parcial).
- **Numérica:** convergencia ampliada, referencia con `solve_ivp`, recortes medidos (DL-09).
- **Trazabilidad:** `experiment_id` y manifiesto de resultados (DL-15).
- **Documentación:** referencias verificadas, registro de parámetros, búsqueda en OpenAlex, matrices y
  gestión (DL-08, DL-11, DL-12, DL-17).

## Qué no cambió
Ningún resultado científico se regeneró. Las cifras del informe y del artículo son las de T-58 (`d67cc1e`).
La calibración histórica 7/15 se conserva. No se hicieron llamadas pagadas, push ni despliegues.

## Madurez científica
Verificación amplia; validación limitada (ver `VALIDATION_MATRIX.md`). **No está científicamente validado:**
falta el contraste con Vensim/Simulink, la validación empírica, la calibración del agente y los datos HITL.

Detalle por actividad y hallazgo: `TASK_QUEUE.md`. Bloqueos: `BLOCKERS.md`. Siguiente paso: `HANDOFF.md`.
