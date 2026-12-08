# Cola de tareas y clasificación de hallazgos — programa de consolidación v1

Rama `chore/desviolab-v1-consolidacion` (desde `5b66e52`, etiqueta `baseline/pre-consolidacion-5b66e52`).
Trabajo local: **sin push, sin despliegue y sin llamadas pagadas**. Fecha de corte: 2026-12-08.

Estados de los hallazgos: RESUELTO · RESUELTO_PREVIAMENTE · NO_REPRODUCIDO · MITIGADO · BLOQUEADO_EXTERNO · ABIERTO.
«Verificación pendiente» significa que la corrección está integrada en la rama y probada aquí, pero falta la
revisión de Codex o el E2E de Antigravity (punto de control, CLAUDE.md §9.1).

## 1. Actividades DL-01 a DL-18

| ID | Actividad | Estado | Evidencia |
|---|---|---|---|
| DL-01 | Línea base | Hecho | `8a423a4`, `auditoria/final/linea_base/` (407 + 1 omitida, ruff, build, lint, 23 Vitest) |
| DL-02 | Gestión del proyecto | Hecho | este archivo y los demás de `docs/gestion/` |
| DL-03 | Entorno reproducible | Hecho antes (T-15) | `requirements.lock`, `engines.node`; Linux sin verificar (no hay Python 3.11 en el WSL de referencia) |
| DL-04 | Seguridad de la API | Hecho | `dda4c16`, `2c5c63e`; `tests/test_sesiones_api.py` |
| DL-05 | Seguridad y presupuesto de los LLM | Hecho | `4829a2b`; `tests/test_presupuesto_privacidad.py` |
| DL-06 | Privacidad | Hecho | `4829a2b`, `03775a0`; `sim_core/privacidad.py` |
| DL-07 | Correcciones de la Sala IA | Hecho | `03775a0`, `dda4c16`, `59a6ca0` |
| DL-08 | Auditoría del modelo y matriz de trazabilidad | Hecho | `docs/gestion/MODEL_MATRIX.md` |
| DL-09 | Estabilidad numérica y convergencia | Hecho, con 2 defectos menores documentados | `253227b`, `9622b8e`; `docs/02_modelo_matematico/verificacion_numerica.md` |
| DL-10 | Validación con MATLAB/Simulink/Vensim | **Bloqueado** | ninguna de las dos herramientas está instalada (BLOCKERS B-01) |
| DL-11 | PRISMA | Parcial | búsqueda real en OpenAlex (`ef5b8c6`); faltan Scopus/WoS y el cribado por dos personas (B-02) |
| DL-12 | Bibliografía y registro de parámetros | Hecho | `ef5b8c6`: `verificacion_referencias.md`, `registro_parametros.md` (67 parámetros) |
| DL-13 | Evaluación del agente LLM | Diseño sin ejecutar | `docs/03_arquitectura_hitl/evaluacion_agente_llm.md`; ejecución pagada bloqueada (B-03) |
| DL-14 | Investigación humano–IA | Bloqueado | requiere participantes y aval ético (B-04); el protocolo existe (`protocolo_hitl.md`) |
| DL-15 | Refactor, rendimiento e identidad científica | Parcial | identidad y manifiesto hechos (`9622b8e`); refactor del integrador y de `strategies.py` no hecho (H-14, H-15) |
| DL-16 | Rediseño web | Parcial | correcciones funcionales y validación de JSON (`59a6ca0`); el rediseño visual completo no se hizo |
| DL-17 | QA, CI y documentación | Hecho | `0b7fde4`, `2321b89`; CI manual sin ejecutar (sin push) |
| DL-18 | Versión candidata y paquete de auditoría | Hecho | etiqueta local `v1.0.0-rc.1`, `auditoria/final/AUDITORIA_EXTERNA.md` |

## 2. Hallazgos H-01 a H-26

| ID | Hallazgo | Estado | Evidencia y riesgo residual |
|---|---|---|---|
| H-01 | Aislamiento entre sesiones | RESUELTO | `dda4c16`. Las decisiones viven en una sesión emitida por el servidor; la corrida del `run_id` no cambia nunca. `test_h01_dos_sesiones_deciden_de_forma_independiente`, `test_h01_sesion_inventada_o_ausente_es_401` |
| H-02 | Límite del asistente eludible con identificadores nuevos | MITIGADO | `dda4c16`, `03775a0`. Solo se aceptan sesiones emitidas y vivas (20 por cliente, 200 en total) y hay un tope global diario de 300 preguntas. Residual: alguien con muchas IP puede agotar el tope diario (sin costo: nivel gratuito; la Sala vuelve a las plantillas) |
| H-03 | Presupuesto basado en cotas no impuestas | MITIGADO | `4829a2b`. Reserva previa por intento, `max_tokens` enviado, carga completa sin uso informado. La cota solo se acepta como efectiva en OpenAI; con Gemini la calibración pagada queda bloqueada (código 6) |
| H-04 | Registros literales | MITIGADO | `4829a2b`, `03775a0`. Registro mínimo por defecto (sin texto), seudónimos HMAC, redacción y retención. Residual: el modo `investigacion` guarda texto redactado y requiere aval ético antes de usarse con personas |
| H-05 | PRISMA sin ejecutar | BLOQUEADO_EXTERNO (parcial) | Búsqueda real en OpenAlex (Q1 35, Q2 45, Q3 184, Q4 589 registros). Faltan bases con acceso institucional y el cribado doble humano |
| H-06 | Contraste con Vensim | BLOQUEADO_EXTERNO | Vensim no está instalado. `test_vensim.py` sigue omitido. Se añadió una referencia independiente con `solve_ivp` (`253227b`), que **no sustituye** al contraste con Vensim |
| H-07 | Script de Simulink sin ejecutar | BLOQUEADO_EXTERNO | MATLAB no está instalado. El script sigue marcado «no ejecutado» |
| H-08 | Identidad científica incompleta | MITIGADO | `9622b8e`: `sim_core/identidad.experiment_id` distingue lo que `run_id` no ve (rango de Q0, rechazo, extensiones, cinética conocida). Los datos publicados lo llevarán en la próxima regeneración completa (no se regeneró: CLAUDE.md §9.2 regla 5) |
| H-09 | Calibración LLM de 7/15 | BLOQUEADO_EXTERNO | El resultado histórico (7/15, κ = 0) se conserva sin cambios. La segunda calibración preregistrada (T-52) requiere autorización económica |
| H-10 | Contexto temporal tras los ciclos | RESUELTO (E2E pendiente) | `59a6ca0`: instante del ciclo pendiente o `tf_h`; el servidor lo limita además (`preguntar_sala`). Solicitud 13 del tablero |
| H-11 | Escalamiento cerca de Pamplona | RESUELTO (E2E pendiente) | El simulador ya usaba `X < L_P`; el fallo era el `Math.abs` de la web (`59a6ca0`). Además el servidor fija actor y escalamiento (`dda4c16`). `test_h11_*`. Solicitud 14 |
| H-12 | Saturación de la API | RESUELTO | `dda4c16`: 429 con `Retry-After`, 413, 503 y límites de sesiones. `test_h12_*` |
| H-13 | Referencias sin verificar | MITIGADO | `ef5b8c6`: 18 verificadas, 3 con discrepancias, 2 no encontradas, 11 sin consultar. La Ea de la fresa (36,7 frente a 32,14 kJ/mol de Benavides) sigue pendiente de los textos completos |
| H-14 | Complejidad del integrador | ABIERTO | No se refactorizó: sin fallo observado y con riesgo de romper la reproducción byte a byte. Ver ROADMAP |
| H-15 | Responsabilidades acumuladas en `strategies.py` | ABIERTO | Mismo motivo que H-14 |
| H-16 | Validación de JSON en la web | RESUELTO | `59a6ca0`: `api/validar.ts`; un dato inválido es un error visible, no una caída a los exportados. Vitest |
| H-17 | Recortes numéricos que ocultan errores | RESUELTO | `9622b8e`: contador del recorte de Q; `tests/test_recortes.py` recorre 160 corridas del factorial y ningún recorte cambia un valor. Los recortes de `metrics.py` a [0, 100] no actúan en el caso base; con la extensión de costo, el recorte a 0 es la regla de §5.1 |
| H-18 | Cobertura de convergencia | RESUELTO | `253227b`: dt, dt/2 y dt/4 en los 5 escenarios (≤ 0,096 %). Dos defectos menores documentados (cruce de L_P dentro de las etapas de RK4; trapecio del IR en el salto del desvío), marcados xfail |
| H-19 | Sin E2E ni validación científica en CI | MITIGADO | `2321b89`: flujo manual `validacion_cientifica.yml` (malla completa, manifiesto, pip-audit, npm audit) **escrito y no ejecutado** (sin push). `npm audit` local: 0 vulnerabilidades altas. El E2E de Antigravity sigue fuera del CI |
| H-20 | Persistencia de las sesiones | MITIGADO | Sesiones en memoria con TTL. Un reinicio del servidor las cierra (la web pide otra sesión ante el 401) |
| H-21 | Trazabilidad commit ↔ resultados | RESUELTO | `metadatos.json` ya registraba commit, árbol limpio y versiones (T-15); `9622b8e` añade el manifiesto con SHA-256 por archivo y los módulos del núcleo cambiados desde la generación (`auditoria/final/manifiesto_resultados.json`). `web/public/data` no tiene `metadatos.json` propio: su commit se toma del de `docs/04_resultados_articulo/datos` (misma regeneración T-58) |
| H-22 | Extensibilidad de los catálogos | ABIERTO | Productos y escenarios siguen en `params.py` y en copias de texto de la web (verificadas por `test_fixtures_web.py`) |
| H-23 | Instrucciones extensas y duplicadas | MITIGADO | Se corrigió la contradicción sobre push (`2321b89`); `CLAUDE.md` sigue siendo largo y `AGENTS.md` repite parte de §9 |
| H-24 | Sin licencia | BLOQUEADO_EXTERNO | Decisión del equipo y del docente. Opciones en `docs/gestion/DECISIONS.md` (ADR-05); no se otorgó ninguna |
| H-25 | Visibilidad del repositorio | RESUELTO | `2321b89`: AGENTS.md y CONVENCIONES.md coinciden con §9.2 regla 10 (remoto privado, push de `main`; la web de Pages es pública) |
| H-26 | Hallazgos del lote 5 sin reconciliar | RESUELTO (verificación pendiente) | `auditoria/revisiones/2026-12-08_resoluciones_lote5_codigo.md`: B2, I1, I3–I7, I11, M1, M2, M3 y M8 |
