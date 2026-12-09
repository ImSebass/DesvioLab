# Cola de tareas y clasificación de hallazgos — programa de consolidación v1

Rama `chore/desviolab-v1-consolidacion` (desde `5b66e52`, etiqueta `baseline/pre-consolidacion-5b66e52`).
Trabajo local: **sin push, sin despliegue y sin llamadas pagadas**. Fecha de corte: 2026-12-08 (cierre de la versión candidata `v1.0.0-rc.2`).

Estados de los hallazgos: RESUELTO · RESUELTO_PREVIAMENTE · NO_REPRODUCIDO · MITIGADO · BLOQUEADO_EXTERNO · ABIERTO.
«Verificación pendiente» significa que la corrección está integrada en la rama y probada aquí, pero falta la
revisión de Codex o el E2E de Antigravity (punto de control, CLAUDE.md §9.1).

## 1. Actividades DL-01 a DL-18

| ID | Actividad | Estado | Evidencia |
|---|---|---|---|
| DL-01 | Línea base | Hecho | `01db201`, `auditoria/final/linea_base/` (407 + 1 omitida, ruff, build, lint, 23 Vitest) |
| DL-02 | Gestión del proyecto | Hecho | este archivo y los demás de `docs/gestion/` |
| DL-03 | Entorno reproducible | Hecho antes (T-15) | `requirements.lock`, `engines.node`; Linux sin verificar (no hay Python 3.11 en el WSL de referencia) |
| DL-04 | Seguridad de la API | Hecho | `ae4adb2`, `4fc94cc`; `tests/test_sesiones_api.py` |
| DL-05 | Seguridad y presupuesto de los LLM | Hecho | `c2b4719`; `tests/test_presupuesto_privacidad.py` |
| DL-06 | Privacidad | Hecho | `c2b4719`, `cd53efc`; `sim_core/privacidad.py` |
| DL-07 | Correcciones de la Sala IA | Hecho | `cd53efc`, `ae4adb2`, `5118d5b` |
| DL-08 | Auditoría del modelo y matriz de trazabilidad | Hecho | `docs/gestion/MODEL_MATRIX.md` |
| DL-09 | Estabilidad numérica y convergencia | Hecho | `6befd24`, `b17ccfc` (defectos A y B corregidos; los 5 xfail pasan; malla completa 123/0/0), regeneración completa `e61dee8`–`9ad7020`, comparación con T-58 `444e0ed` (`auditoria/final/resultados_dl09.md`) |
| DL-10 | Validación con MATLAB/Simulink/Vensim | **Bloqueado** | ninguna de las dos herramientas está instalada (BLOCKERS B-01) |
| DL-11 | PRISMA | Parcial | búsqueda real en OpenAlex (`5a91c10`) y cribado preliminar de 176 registros por un revisor automatizado, **no válido para PRISMA** (`165b369`); faltan Scopus/WoS y el cribado por dos personas (B-02) |
| DL-12 | Bibliografía y registro de parámetros | Hecho | `5a91c10`, `165b369`: `verificacion_referencias.md`, `registro_parametros.md` (67 parámetros); Ea y k_ref de lechuga y pollo derivados de las tablas publicadas; res parcialmente consistente; fresa sin confirmar |
| DL-13 | Evaluación del agente LLM | Diseño sin ejecutar | `docs/03_arquitectura_hitl/evaluacion_agente_llm.md`; ejecución pagada bloqueada (B-03) |
| DL-14 | Investigación humano–IA | Bloqueado | requiere participantes y aval ético (B-04); protocolo y procedimiento para sesiones escritos (`165b369`); ninguna sesión realizada |
| DL-15 | Refactor, rendimiento e identidad científica | Hecho | identidad y manifiesto (`54cd259`); refactor del integrador, estrategias, `simular`, API y sensibilidad (`304153f`) con huella de regresión idéntica en 269 casos (`scripts/huella_regresion.py`) |
| DL-16 | Rediseño web | Hecho | correcciones funcionales (`5118d5b`); rediseño «Kilómetro» (`edbeaa9`, integrado en `832ac13`): 5 vistas × 7 anchos × 2 temas sin desbordamiento, contraste WCAG de los tokens (Vitest), `DISENO_UI.md` §R; E2E actualizado (`web/frontend/e2e/reportes/2026-12-08_dl_final_E2E.md`) |
| DL-17 | QA, CI y documentación | Hecho | `5a35c98`, `5d107e4`, `914756c` (pip-audit sobre el lock, marcador `slow`), `auditoria/final/verificacion_ci_local.md`; **la CI no se ha ejecutado en GitHub** (sin push) |
| DL-18 | Versión candidata y paquete de auditoría | Hecho | etiquetas locales `v1.0.0-rc.1` y `v1.0.0-rc.2`; `auditoria/final/AUDITORIA_EXTERNA.md` para la auditoría externa con Gemini |

## 2. Hallazgos H-01 a H-26

| ID | Hallazgo | Estado | Evidencia y riesgo residual |
|---|---|---|---|
| H-01 | Aislamiento entre sesiones | RESUELTO | `ae4adb2`. Las decisiones viven en una sesión emitida por el servidor; la corrida del `run_id` no cambia nunca. `test_h01_dos_sesiones_deciden_de_forma_independiente`, `test_h01_sesion_inventada_o_ausente_es_401` |
| H-02 | Límite del asistente eludible con identificadores nuevos | MITIGADO | `ae4adb2`, `cd53efc`. Solo se aceptan sesiones emitidas y vivas (20 por cliente, 200 en total) y hay un tope global diario de 300 preguntas. Residual: alguien con muchas IP puede agotar el tope diario (sin costo: nivel gratuito; la Sala vuelve a las plantillas) |
| H-03 | Presupuesto basado en cotas no impuestas | MITIGADO | `c2b4719`. Reserva previa por intento, `max_tokens` enviado, carga completa sin uso informado. La cota solo se acepta como efectiva en OpenAI; con Gemini la calibración pagada queda bloqueada (código 6) |
| H-04 | Registros literales | MITIGADO | `c2b4719`, `cd53efc`. Registro mínimo por defecto (sin texto), seudónimos HMAC, redacción y retención. Residual: el modo `investigacion` guarda texto redactado y requiere aval ético antes de usarse con personas |
| H-05 | PRISMA sin ejecutar | BLOQUEADO_EXTERNO (parcial) | Búsqueda real en OpenAlex (Q1 35, Q2 45, Q3 184, Q4 589 registros). Faltan bases con acceso institucional y el cribado doble humano |
| H-06 | Contraste con Vensim | BLOQUEADO_EXTERNO | Vensim no está instalado. `test_vensim.py` sigue omitido. Se añadió una referencia independiente con `solve_ivp` (`6befd24`), que **no sustituye** al contraste con Vensim |
| H-07 | Script de Simulink sin ejecutar | BLOQUEADO_EXTERNO | MATLAB no está instalado. El script sigue marcado «no ejecutado» |
| H-08 | Identidad científica incompleta | MITIGADO | `54cd259`: `sim_core/identidad.experiment_id` distingue lo que `run_id` no ve (rango de Q0, rechazo, extensiones, cinética conocida). Los datos regenerados en DL-09 **no** lo llevan: exportarlo cambia el contrato y queda para una versión posterior. El manifiesto registra la configuración de cada carpeta |
| H-09 | Calibración LLM de 7/15 | BLOQUEADO_EXTERNO | El resultado histórico (7/15, κ = 0) se conserva sin cambios. La segunda calibración preregistrada (T-52) requiere autorización económica |
| H-10 | Contexto temporal tras los ciclos | RESUELTO | `5118d5b`: instante del ciclo pendiente o `tf_h`; el servidor lo limita además (`preguntar_sala`). Cubierto por el E2E final |
| H-11 | Escalamiento cerca de Pamplona | RESUELTO | El simulador ya usaba `X < L_P`; el fallo era el `Math.abs` de la web (`5118d5b`). El servidor fija actor y escalamiento (`ae4adb2`). `test_h11_*` y E2E final |
| H-12 | Saturación de la API | RESUELTO | `ae4adb2`: 429 con `Retry-After`, 413, 503 y límites de sesiones. `test_h12_*` |
| H-13 | Referencias sin verificar | MITIGADO | `5a91c10`: 18 verificadas, 3 con discrepancias, 2 no encontradas, 11 sin consultar. La Ea de la fresa (36,7 frente a 32,14 kJ/mol de Benavides) sigue pendiente de los textos completos |
| H-14 | Complejidad del integrador | RESUELTO | `304153f`: clase interna `_Integracion` sin cierres `nonlocal` ni bloques duplicados; huella de regresión idéntica (269 casos) |
| H-15 | Responsabilidades acumuladas en `strategies.py` | RESUELTO | `304153f`: constructores de decisión de regla y de supervisor, validación y resolución de la decisión humana separadas; misma huella |
| H-16 | Validación de JSON en la web | RESUELTO | `5118d5b`: `api/validar.ts`; un dato inválido es un error visible, no una caída a los exportados. Vitest |
| H-17 | Recortes numéricos que ocultan errores | RESUELTO | `54cd259`: contador del recorte de Q; `tests/test_recortes.py` recorre 160 corridas del factorial y ningún recorte cambia un valor. Los recortes de `metrics.py` a [0, 100] no actúan en el caso base; con la extensión de costo, el recorte a 0 es la regla de §5.1 |
| H-18 | Cobertura de convergencia | RESUELTO | `6befd24`: dt, dt/2 y dt/4 en los 5 escenarios. Los defectos A y B que encontró se corrigieron en `b17ccfc`; los 5 xfail pasan y la malla completa da 123 aprobadas, 0 omitidas, 0 xfail |
| H-19 | Sin E2E ni validación científica en CI | MITIGADO | `5d107e4`, `914756c`: flujo manual `validacion_cientifica.yml` corregido y verificado en local, **no ejecutado en GitHub** (sin push). El E2E (Node + CDP) se ejecuta en local y no está en la CI |
| H-20 | Persistencia de las sesiones | MITIGADO | Sesiones en memoria con TTL. Un reinicio del servidor las cierra (la web pide otra sesión ante el 401) |
| H-21 | Trazabilidad commit ↔ resultados | RESUELTO | `metadatos.json` registra commit, árbol limpio y versiones; el manifiesto (`auditoria/final/manifiesto_resultados.json`, 245 archivos) añade SHA-256, commit de generación y de confirmación y los módulos del núcleo cambiados desde entonces (ninguno). `web/public/data` toma su commit de git (`e61dee8`) |
| H-22 | Extensibilidad de los catálogos | ABIERTO | Productos y escenarios siguen en `params.py` y en copias de texto de la web (verificadas por `test_fixtures_web.py`) |
| H-23 | Instrucciones extensas y duplicadas | MITIGADO | Se corrigió la contradicción sobre push (`5d107e4`); `CLAUDE.md` sigue siendo largo y `AGENTS.md` repite parte de §9 |
| H-24 | Sin licencia | BLOQUEADO_EXTERNO | Decisión del equipo y del docente. Opciones en `docs/gestion/DECISIONS.md` (ADR-05); no se otorgó ninguna |
| H-25 | Visibilidad del repositorio | RESUELTO | `5d107e4`: AGENTS.md y CONVENCIONES.md coinciden con §9.2 regla 10 (remoto privado, push de `main`; la web de Pages es pública) |
| H-26 | Hallazgos del lote 5 sin reconciliar | RESUELTO | `auditoria/revisiones/2026-12-08_resoluciones_lote5_codigo.md`: B2, I1, I3–I7, I11, M1, M2, M3 y M8. Revisados en la auditoría interna final (`auditoria/final/auditoria_interna.md`) |
