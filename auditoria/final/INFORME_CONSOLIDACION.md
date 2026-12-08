# Informe final del programa de consolidación — DesvioLab v1.0.0-rc.1 (2026-12-08)

Índice de evidencias: `auditoria/final/AUDITORIA_EXTERNA.md` §2. Estado por hallazgo: `docs/gestion/TASK_QUEUE.md`.

## A. Resumen ejecutivo
- **Estado inicial (`5b66e52`):** simulador verificado (407 pruebas), web publicada con decisiones humanas
  compartidas entre usuarios, sin límites de uso en la API, freno de costo del LLM que no limitaba la
  salida, registros con texto literal y 14 hallazgos de código del lote 5 de Codex abiertos.
- **Estado final (`v1.0.0-rc.1`, local):** sesiones aisladas y autoridad del servidor, límites de la API,
  presupuesto efectivo, registro mínimo, asistente sin fugas temporales, verificación numérica ampliada,
  identidad científica y manifiesto de resultados, gestión documentada. 533 pruebas aprobadas.
- **Madurez:** software de investigación **verificado y endurecido**, apto para una demostración y para
  revisión externa. **No validado científicamente** (sin Vensim/Simulink, sin datos reales, agente no
  calibrado, sin participantes).
- **Estado real de la entrega:** candidata local sin integrar en `main`, sin push ni despliegue. Falta la
  revisión de Codex y el E2E de Antigravity.

## B. Actividades
| ID | Estado | Implementación | Pruebas | Commit | Riesgo residual |
|---|---|---|---|---|---|
| DL-01 | Hecho | línea base | 407 + 1 | `8a423a4` | — |
| DL-02 | Hecho | `docs/gestion/*` | — | `798c60b` | — |
| DL-03 | Hecho antes (T-15) | `requirements.lock` | — | — | Linux sin verificar |
| DL-04 | Hecho | `sesiones.py`, `api.py` | `test_sesiones_api.py` | `dda4c16` | sesiones en memoria |
| DL-05 | Hecho | `presupuesto.py`, `agent_llm.py`, script | `test_presupuesto_privacidad.py` | `4829a2b` | cota solo verificada en OpenAI |
| DL-06 | Hecho | `privacidad.py` | ídem, `test_asistente.py` | `4829a2b`, `03775a0` | modo investigación con texto |
| DL-07 | Hecho | `asistente.py`, `Sala.tsx` | `test_asistente.py` | `03775a0`, `59a6ca0` | E2E pendiente |
| DL-08 | Hecho | `MODEL_MATRIX.md` | — | `798c60b` | — |
| DL-09 | Hecho | convergencia, `solve_ivp`, recortes | 3 archivos nuevos | `253227b`, `9622b8e` | defectos A y B |
| DL-10 | **Bloqueado** | — | — | — | sin Vensim ni MATLAB |
| DL-11 | Parcial | búsqueda real en OpenAlex | — | `ef5b8c6` | faltan bases y cribado doble |
| DL-12 | Hecho | referencias y 67 parámetros | — | `ef5b8c6` | 11 referencias sin consultar |
| DL-13 | Diseño | `evaluacion_agente_llm.md` | — | `798c60b` | sin ejecutar (costo) |
| DL-14 | **Bloqueado** | protocolo existente | — | — | participantes y ética |
| DL-15 | Parcial | `identidad.py`, manifiesto | `test_identidad.py` | `9622b8e` | sin refactor (H-14, H-15) |
| DL-16 | Parcial | validación de JSON y correcciones | Vitest 27 | `59a6ca0` | sin rediseño visual |
| DL-17 | Hecho | CI manual, docs | — | `0b7fde4`, `2321b89` | CI sin ejecutar |
| DL-18 | Hecho | paquete y etiqueta | — | `20ebc58` y siguientes | sin publicar |

## C. Arquitectura
- **Inicial:** API sin estado de usuario: las decisiones humanas se guardaban por `run_id` y la corrida
  global se sobrescribía.
- **Final:** tres identidades (ADR-01). `run_id` es la corrida canónica e inmutable; `sesion_id` lleva las
  decisiones y la corrida reanudada; `experiment_id` es la configuración efectiva. El servidor es la
  autoridad de la respuesta humana (ADR-04). Middleware de límites delante de las rutas. Presupuesto y
  privacidad en módulos propios (ADR-02, ADR-03). Contrato 1.8.0.
- **Justificación:** cada cambio cierra un hallazgo reproducible (H-01, H-02, H-11, H-12, B2, I4).

## D. Seguridad
| Vulnerabilidad | Corrección | Prueba | Restante |
|---|---|---|---|
| Decisiones compartidas entre usuarios (H-01) | sesiones del servidor | `test_h01_*` | — |
| Cupo eludible con identificadores nuevos (H-02, M2) | solo sesiones emitidas y tope diario | `test_h02_*` | abuso distribuido agota el tope (sin costo) |
| Escalamiento declarado por el cliente (H-11) | autoridad del servidor | `test_h11_*` | — |
| Saturación (H-12) | 429/413/503 | `test_h12_*` | — |
| Salida del LLM sin límite (B2, H-03) | reserva previa y `max_tokens` | `test_reserva_*` | Gemini sin cota verificada → bloqueado |
| Credenciales en logs (I4) | `redactar` | `test_error_con_credencial_*` | — |
| Texto literal en logs (H-04) | registro mínimo | `test_asistente.py` | modo investigación |
| Fuga temporal en el contexto (I1, I11, H-10) | filtros y relectura | `test_i1_*`, `test_i11_*` | — |
| Dependencias | `npm audit`: 0 altas | — | `pip-audit` no ejecutado localmente |

## E. Validación científica
- **Ecuaciones verificadas:** (1)–(12), (7'), Q_est_rep, A_n e indicadores (`MODEL_MATRIX.md`).
- **Convergencia:** dt, dt/2 y dt/4 en D0–D4, cambio máximo 0,096 %.
- **Referencia independiente:** `solve_ivp`, error relativo de Q ≤ 9e-7.
- **Recortes:** inactivos en 160 corridas.
- **Defectos menores (no corregidos):** A, el cruce de L_P dentro de las etapas de RK4; B, el trapecio del
  IR en el salto del desvío.
- **Reproducibilidad:** byte a byte (pruebas existentes) y manifiesto SHA-256.
- **Referencias:** 18 verificadas, 3 con discrepancias, 2 no encontradas y 11 sin consultar; la Ea de la
  fresa (36,7 frente a 32,14 kJ/mol) está pendiente.
- **PRISMA:** búsqueda real en OpenAlex (35/45/184/589 registros); faltan las bases institucionales y el
  cribado doble.
- **Resultados experimentales:** sin cambios (T-58). **No se regeneró nada.**
- **Limitaciones:** ver `VALIDATION_MATRIX.md`.

## F. Inteligencia artificial
- **Arquitectura:** el agente de decisión (LLM o sustituto) está separado del asistente de la Sala, que
  explica y no decide.
- **Calibración:** la única real sigue siendo 7/15, κ = 0, no superada. No hubo calibraciones nuevas.
- **Costos:** presupuesto reservado y bloqueo sin cota verificada.
- **Llamadas externas del programa:** ninguna en las pruebas. **Una** llamada real a Gemini durante la
  verificación manual local, porque la API cargó `.env` con el chat habilitado. Fue en el nivel gratuito,
  falló en el proveedor, respondió la plantilla y no se registró texto.
- **Contribución humano–IA:** E3 − E2R no favorece al humano en D3 (T-58); H3 no es contrastable con este
  agente. Sin datos de personas.

## G. Interfaz
- **Mejoras:** validación de los JSON (error visible en lugar de una caída silenciosa), sesión con
  renovación ante 401, cercanía a Pamplona correcta, instante del contexto en el ciclo pendiente.
- **Comprobación en la app real (API + Vite):** `POST /api/sesiones`, `/api/decision` y
  `/api/sala/preguntar` respondieron 200 y la consola quedó sin errores.
- **No hecho:** rediseño visual, auditoría de accesibilidad y medición de rendimiento. Build de 283 kB
  (91 kB gzip).

## H. Pruebas
| Comando | Resultado |
|---|---|
| `python -m pytest` | 533 aprobadas, 0 fallidas, 9 omitidas (8 de la malla completa y Vensim), 5 xfail (defectos A y B) |
| `pytest --cov=sim_core` | 94 % medido (`api.py` 97 %, `sesiones.py` 96 %, `asistente.py` 93 %) |
| `ruff check`, `ruff format --check` | limpios |
| `npm test` / `lint` / `typecheck` / `build` | 27 aprobadas / limpio / limpio / correcto |
| E2E S-01..S-07 | **no repetido**: el script es de Antigravity y necesita la sesión (solicitud 15) |

## I. Git
- **Rama:** `chore/desviolab-v1-consolidacion`, 15 commits sobre la base; 66 archivos, +4 708 / −267.
- **Árbol:** limpio salvo `.claude/` (configuración local, no versionada por regla).
- **Etiquetas locales:** `baseline/pre-consolidacion-5b66e52` y `v1.0.0-rc.1`.
- **Publicación (requiere autorización):**
  1. Revisión de Codex y E2E.
  2. `git switch main`, después `git merge --no-ff chore/desviolab-v1-consolidacion`.
  3. `git push origin main` (y, si se quiere, la etiqueta).
  4. Redesplegar Render y Pages juntos (HANDOFF).
- **Nota de privacidad:** el commit `8a423a4` del historial local contiene salidas con la ruta del usuario
  de Windows. En la punta están saneadas. Quitarlas del historial exigiría reescribirlo, cosa que no se
  hizo (operación destructiva); decidir antes del push.

## J. Bloqueos externos
Ver `docs/gestion/BLOCKERS.md`:

| ID | Bloqueo | Qué afecta |
|---|---|---|
| B-01 | Vensim y MATLAB | DL-10, H-06, H-07 |
| B-02 | Bases y revisores de PRISMA | DL-11 |
| B-03 | Presupuesto de la calibración | DL-13, H-09 |
| B-04 | Participantes y ética | DL-14 |
| B-05 | Licencia | H-24 |
| B-06 | Push y despliegue | DL-18 |
| B-07 | Revisión de Codex y E2E | — |

## K. Auditoría externa
- **Paquete:** `auditoria/final/` (`AUDITORIA_EXTERNA.md`, `linea_base/`, `verificacion_final/`,
  `manifiesto_resultados.json`, este informe).
- **Instrucciones y comandos:** `AUDITORIA_EXTERNA.md` §3 y §4.
- **Mayor riesgo para revisar:**
  - aislamiento y autoridad en `api.py`;
  - caminos al proveedor sin reserva;
  - fugas temporales del contexto del asistente;
  - los defectos numéricos A y B;
  - afirmaciones de validación en los manuscritos.
