# Cola de tareas y clasificación de hallazgos — programa de consolidación v1

Rama `chore/desviolab-v1-consolidacion` (desde `5b66e52`, etiqueta `baseline/pre-consolidacion-5b66e52`).
Trabajo local: **sin push, sin despliegue y sin llamadas pagadas**. Fecha de corte: 2026-12-09 (cierre técnico de `v1.0.0-rc.3`; la tabla se revisó fila por fila contra los commits y la evidencia citados).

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

**Recuento verificado (rc.3).** De las 18 actividades, **14 están hechas** (DL-01 a DL-09, DL-12 y DL-15 a DL-18; DL-03 ya estaba hecha antes, en T-15) y **4 dependen de algo externo**: DL-10 y DL-14, bloqueadas; DL-11, parcial; DL-13, diseñada y sin ejecutar. Un informe anterior decía «13 realizadas y 4 bloqueadas»; la cifra correcta es 14 + 4 = 18.

## 2. Hallazgos H-01 a H-26

| ID | Hallazgo | Estado | Evidencia y riesgo residual |
|---|---|---|---|
| H-01 | Aislamiento entre sesiones | RESUELTO | `ae4adb2`. Las decisiones viven en una sesión emitida por el servidor; la corrida del `run_id` no cambia nunca. `test_h01_dos_sesiones_deciden_de_forma_independiente`, `test_h01_sesion_inventada_o_ausente_es_401` |
| H-02 | Límite del asistente eludible con identificadores nuevos | MITIGADO | `ae4adb2`, `cd53efc`. Solo se aceptan sesiones emitidas y vivas (20 por cliente, 200 en total) y hay un tope global diario de 300 preguntas. Residual: alguien con muchas IP puede agotar el tope diario (sin costo: nivel gratuito; la Sala vuelve a las plantillas). rc.3 (`c43e2b7`): el tope diario persiste en disco entre procesos y reinicios del mismo disco (falla cerrada); en Render gratuito se reinicia con cada despliegue |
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
| H-22 | Extensibilidad de los catálogos | RESUELTO | `e4d8dcf` (rc.3): `params.py` sigue siendo la única fuente; la web toma ruta, umbrales, α, modo de rechazo, escenarios, productos y estrategias de `catalogo.generado.ts` (`web/backend/generar_catalogo.py`), tipado con los Id del contrato, y construye las descripciones de los escenarios. `test_fixtures_web.py` falla si el archivo generado no coincide con `params.py`; Vitest fija los textos. Añadir un producto o un escenario sigue requiriendo cambiar el contrato (los Id son literales), lo que es deliberado |
| H-23 | Instrucciones extensas y duplicadas | RESUELTO | `5d107e4` (contradicción sobre push) y `fd8822f` (rc.3): `CLAUDE.md` pasa de 118 a 78 KB con un mapa de lectura; el registro de cambios y los estados anteriores van, copiados literalmente, a `docs/gestion/REGISTRO_CAMBIOS_ESPEC.md`; `AGENTS.md` remite a §9 en lugar de copiarla |
| H-24 | Sin licencia | BLOQUEADO_EXTERNO | Decisión del equipo y del docente. Opciones en `docs/gestion/DECISIONS.md` (ADR-05); no se otorgó ninguna |
| H-25 | Visibilidad del repositorio | RESUELTO | `5d107e4`: AGENTS.md y CONVENCIONES.md coinciden con §9.2 regla 10 (remoto privado, push de `main`; la web de Pages es pública) |
| H-26 | Hallazgos del lote 5 sin reconciliar | RESUELTO | `auditoria/revisiones/2026-12-08_resoluciones_lote5_codigo.md`: B2, I1, I3–I7, I11, M1, M2, M3 y M8. Revisados en la auditoría interna final (`auditoria/final/auditoria_interna.md`) |

**Recuento de los 26 hallazgos (rc.3), contado sobre la tabla:** 14 RESUELTO (H-01, H-10, H-11, H-12, H-14, H-15, H-16, H-17, H-18, H-21, H-22, H-23, H-25, H-26), 7 MITIGADO (H-02, H-03, H-04, H-08, H-13, H-19, H-20) y 5 BLOQUEADO_EXTERNO (H-05 parcial, H-06, H-07, H-09, H-24). 14 + 7 + 5 = 26. Ninguno queda ABIERTO.

## 3. Hallazgos de la auditoría interna de rc.2 (AI-01 a AI-16, AS-01 a AS-03) tras rc.3

| ID | Estado en rc.2 | Estado en rc.3 | Evidencia |
|---|---|---|---|
| AI-06 | Riesgo residual documentado | **MITIGADO** | `c43e2b7` y correcciones de la auditoría de rc.3 (RC3-01, RC3-03, RC3-08, RC3-09): el servidor registra el retardo que mide desde que entrega el ciclo a la sesión y fija las 2 h del supervisor (`tests/test_reloj_decisiones.py`; E2E S-22). Residual: volver a cargar el lote reinicia el reloj del ciclo 0 (RC3-02) |
| AI-09 | Riesgo residual documentado | **MITIGADO** | `c43e2b7`, `ad3a856`: tope en disco, compartido entre procesos y reinicios del mismo disco, falla cerrada (`tests/test_contador_diario.py`, 9 casos con 4 procesos reales). En Render gratuito el disco es efímero: el tope se reinicia con cada despliegue |
| AI-13 | Abierto | **RESUELTO** | `30e7729`, `7587263`: fuentes Barlow locales (OFL 1.1); E2E S-19 y S-21 |
| AS-01 | Sin verificar | **MITIGADO** (verificado en local) | `c43e2b7`: el par debe ser una red privada; la entrada izquierda nunca se usa; cabecera del borde configurable y desactivada en `render.yaml` (RC3-04); espacio 100.64.0.0/10 interno (`tests/test_ip_cliente.py`, 16 casos con cabeceras simuladas). **Falta comprobarlo en Render desplegado** |
| AI-01–05, 07, 08 | Corregido | Sin cambios | `auditoria/final/resoluciones_auditoria_interna.md` |
| AI-03 | Se resuelve al cerrar | Resuelto en rc.2 (etiqueta creada) | `git tag` |
| AI-10, 11, 14–16, AS-02, AS-03 | Aceptado | Sin cambios | ídem |
| AI-12 | Pendiente de la publicación | Sin cambios (la CI no se ha ejecutado en GitHub) | ídem |
| RC3-01 a RC3-09 | Auditoría interna de rc.3 | 8 corregidos, 1 mitigado (RC3-02) | `auditoria/final/auditoria_interna_rc3.md`, `resoluciones_auditoria_interna_rc3.md` |

## 4. rc.4: restauración del diseño visual original (2026-12-09)

| ID | Qué | Estado | Evidencia |
|---|---|---|---|
| DL-16R | El propietario rechaza el rediseño de DL-16 y pide volver al diseño original sin perder las mejoras técnicas | **Hecho** | `DISENO_UI.md` §R.0; `auditoria/final/verificacion_rc4/`; `web/frontend/e2e/reportes/2026-12-09_rc4_restauracion_E2E.md`; auditoría interna `auditoria/final/auditoria_restauracion_visual_rc4.md` |

**Recuento histórico (`rc.3`, 2026-12-09):** 14 actividades DL hechas y 4 dependientes externas; 26 hallazgos históricos (14 RESUELTO, 7 MITIGADO, 5 BLOQUEADO_EXTERNO).

## 5. Programa de corrección y cierre Antigravity (`AG-DEV-01` a `AG-DEV-04`, `v1.0.0-ag1`, 2026-12-10)

Basado en la auditoría sobre `da06e4a` (artefacto externo de auditoría `AUDITORIA_ANTIGRAVITY/MATRIZ_HALLAZGOS.csv`, hallazgos `AG-H001` a `AG-H024`), ejecutado íntegramente por Antigravity manteniendo congelado el diseño visual `DL-16R` (`ADR-07`).

| Macrofase | Estado | Alcance y hallazgos |
|---|---|---|
| `AG-DEV-01` | Hecho (`9f0bd86`) | Seguridad LLM, presupuesto, privacidad, estabilidad/concurrencia API (`AG-H001..H003`, `AG-H007..H011`, `AG-H019`, `AG-H021`) |
| `AG-DEV-02` | Hecho (`c062a9c`) | Escalamiento `< 10 km`, resiliencia HTTP 401, aislamiento futuro Sala IA, resincronización ciclo `k`, mapa sin solapamiento (`AG-H004..H006`, `AG-H012`, `AG-H018`) |
| `AG-DEV-03` | Hecho (`cf8b2ff`) | Integrador térmico `tau_termico_h > 0`, candado en recortes, frontera `Q < Q_min,D`, estadística/experimentos y endurecimiento de pruebas (`AG-H010`, `AG-H013`, `AG-H014`, `AG-H017`, `AG-H020`) |
| `AG-DEV-04` | Hecho | Workflows CI/Pages, actualización `vitest@5.1.2` (`0` vulns npm), empaquetado `1.0.0`, gobernanza y documentación (`AG-H015`, `AG-H016`, `AG-H019`, `AG-H022`, `AG-H023`, `AG-H024`) |

El detalle completo hallazgo por hallazgo (`AG-H001`..`AG-H024`) vive en `AUDITORIA_CIERRE_ANTIGRAVITY/MATRIZ_CIERRE_HALLAZGOS.csv`.
Nota de `rc.4` / `DL-19`: el diseño visual vigente en producción y en el programa actual usa las fuentes locales originales (**Urbanist, Inter y JetBrains Mono**, OFL 1.1), conservando `rc.3` (Barlow) solo como referencia histórica en §3.
