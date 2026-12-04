# Plan autónomo de Claude Code — DesvioLab

- **Origen:** instrucciones del equipo del 2026-11-24 (transcritas sin cambios de fondo). Sirve para retomar el trabajo si la sesión se corta.
- **Hashes:** todos son del historial **posterior a T-04** (el anterior se reescribió; tabla de traducción en `auditoria/revisiones/T-04_mapa_hashes.md`).
- **Reparto (T-37):** Claude Code hace todo el trabajo (spec, implementación, documentación e integración). Codex solo revisa y prueba (escribe únicamente sus reportes en `auditoria/revisiones/`). Antigravity hace QA E2E sin modificar código.

## Estado actual

- **Actualizado:** 2026-11-25T07:52:18-05:00
- **Paso en curso:** **PROYECTO CERRADO v1.0** (etiqueta anotada `v1.0` en `main`). Fases 0–3 y puntos de control 1–4, 4b y verificación final completos; todas las tareas integradas, revisadas.
- **Siguiente:** nada en curso. Abiertas para una versión posterior: decisiones del docente (`auditoria/PARA_EL_DOCENTE.md`: T-42, T-43, T-44), T-08, T-16, T-20, T-24, T-39–T-41, T-45 y las pendientes externas (LLM real, Vensim, PRISMA, sesiones con operadores).
- **Reanudación:** latido en `.git/claude_latido` (no versionado); commits pequeños; al llegar al punto de control se escribe aquí «DETENIDO EN PUNTO DE CONTROL» y se borra el latido.

## Estado

| Paso | Tarea | Estado | Integración en `main` |
|---|---|---|---|
| Fase 0 · 1 | T-37 roles (Claude Code único desarrollador) | Hecha; revisada por Codex (lote 1) con 7 hallazgos corregidos en FIX01 | `b1521d5` (T-37), `7169ec3` (FIX01) |
| Fase 0 · 2 | T-04 retirar `Propuesta Final.docx` del historial | Hecha; **aprobada** por Codex (lote 1) | `d605e6d` |
| Punto de control 1 | Reanudar OneDrive | Hecho (OneDrive reanudado) | Reporte de Codex: `e45f2f1` |
| Fase 1 · 3 | T-02 (t02a, t02b) | Integrada, revisión y E2E pendientes | t02a `6c09a92`, t02b `30a4a59` |
| Fase 1 · 4 | T-07 | Integrada, revisión y E2E pendientes | `df01b65` |
| Fase 1 · 5 | T-10 | Integrada, revisión y E2E pendientes | `0887a67` |
| Fase 1 · 6 | t34b | Integrada, revisión pendiente | `7d248d0` |
| Fase 1 · 7 | T-03 (t03a, t03b) | Integrada, revisión y E2E pendientes | t03a `401d840`, t03b `4e18e9e` |
| Fase 1 · 8 | T-12 (t12a, t12b) | Integrada, revisión y E2E pendientes | t12a `2a1c329`, t12b `4cec9fd` |
| Fase 1 · 9 | T-05 (t05a, t05b) | Integrada, revisión pendiente | t05a `f193a3a`, t05b `c456425` |
| Fase 1 · 9 | T-06 | Integrada, revisión pendiente | `94a702f` |
| Fase 1 · 9 | T-11 | Integrada, revisión y E2E pendientes | `85f66e8` |
| Fase 1 · 9 | T-17 | Integrada, revisión y E2E pendientes | `c0994c1` |
| Fase 1 · 9 | T-35 | Integrada, revisión pendiente | `780ec03` |
| Fase 1 · 10 | Pendientes de T-18 de la Fase 1 | Integrados (quedan T-03 resultados, T-09, T-15, T-20, T-24) | `6795edd` |
| Punto de control 2 | Revisión de Codex (lote 2) y E2E de Antigravity | Hechos: `auditoria/revisiones/2026-11-24_revision_codex_lote2.md` y `web/frontend/e2e/reportes/2026-11-24_lote2_E2E.md` (12 PASA, 1 FALLA) | `ef77673` |
| Punto de control 2b | Correcciones FIX02–FIX11; resoluciones en `auditoria/revisiones/2026-11-24_resoluciones_lote2.md` | Hecho: Codex `2026-11-25_verificacion_codex_lote2b.md` (2 hallazgos), Antigravity 3/3 PASA | reportes `990ec41` |
| Lote 3 · correcciones | FIX12 (LMM, T-10) y FIX13 (caché del agente, T-06); resoluciones en `auditoria/revisiones/2026-11-25_resoluciones_lote2b.md` | Integradas, verificación de Codex pendiente (lote 3) | FIX12 `17701e2`, `7b30909`; FIX13 `3354330` |
| Fase 2 · 11 | T-09 (pruebas HTTP, cobertura de `api.py` 99 %) y T-14 (ruff fijado y formato, ESLint, typecheck, CI) | Integradas, revisión pendiente (lote 3) | T-09 `aa2fb3b`, T-14 `f1f1f8b` |
| **Punto de control 3 (lote 3)** | Revisión de Codex del rango `a72cf84..f1f1f8b` (`git log --first-parent`); E2E: no aplica (sin cambios funcionales en la web; F-07 queda en T-39) | Hecho: `auditoria/revisiones/2026-11-25_revision_codex_lote3.md` (T-14 aprobada; FIX12, FIX13 y T-09 con cambios) | reporte `6c4fa37` |
| Lote 3 · correcciones | FIX12 parte 3 (varianza relativa, T-10), explicación del cambio de D3 (solo t34b), FIX13 parte 2 (T-06), T-09 (200 exacto); resoluciones en `auditoria/revisiones/2026-11-25_resoluciones_lote3.md`; T-14 revisada | Integradas, verificación de Codex pendiente (lote 4) | `3871a13`, `ed450a8`, `0ed7324`, `cad69d2`, `cbc67f0` |
| Fase 2 · 12 | T-15 (lock y versiones en `metadatos.json`, con la corrección t15b) y T-13 (paridad de contratos); T-08 y T-16 aplazadas por decisión del equipo | Integradas, revisión pendiente (lote 4) | T-15 `10ab7e7`, `d46aa41`; T-13 `aa5954d` |
| Fase 3 · 13–14 | T-36 (regeneración con `usar_llm=false`, comparativa) y cierre documental | Integradas, revisión y E2E pendientes (lote 4) | `3877bf6` |
| **Punto de control 3 (lote 4)** | Revisión de Codex del rango `f527ec5..` (first-parent); E2E completo de `PLAN_QA_E2E.md` (F-01 a F-14) sobre los datos regenerados | Hecho: `2026-11-25_revision_codex_lote4.md` (FIX12, T-09, T-13 y T-15 aprobadas; FIX13, T-36 y cierre con cambios) y E2E completo 14/14 PASA | reportes `b3c0eb4` |
| Lote 4 · correcciones | FIX13 parte 3 (URL mal formada fuera del log), FIX14 (datos con LF, sin cambio de bytes), FIX15 (errores del agente ex post: 1/120 en el diseño, 0/384 en las campañas; H1–H3 acotadas; cifras menores); resoluciones en `auditoria/revisiones/2026-11-25_resoluciones_lote4.md` | Integradas, verificación de Codex pendiente | `6340db7`, `9099e4f`, `8fab92e`, `6c30431` |
| Lote 4b | Verificación de Codex confirmada (`2026-11-25_verificacion_codex_lote4b.md`); FIX13 definitivo (`sanear_url`) y FIX16 (H1–H3 exactas, `auditoria/PARA_EL_DOCENTE.md`); resoluciones en `auditoria/revisiones/2026-11-25_resoluciones_lote4b.md` | Revisadas (verificación final de Antigravity) | `83537f9` (FIX13), merge de FIX16 |
| Verificación final y cierre | Reporte de Antigravity confirmado (`revision: final`); FIX17 (afirmaciones absolutas contrastadas con los CSV); resoluciones en `auditoria/revisiones/2026-11-25_resoluciones_final.md` | **Cerrado: v1.0** | merge de FIX17, etiqueta `v1.0` |

Flujos E2E del punto de control 3 (lote 4; `PLAN_QA_E2E.md` completo, sobre los datos de T-36):

| Prioridad | Flujos | Qué contrastar |
|---|---|---|
| P0 | F-05, F-06, F-07 | Sala IA con la re-consulta (T-03) y varias decisiones por corrida (T-12); cifras de E3 de los datos nuevos |
| P0 | F-01, F-02, F-04, F-10 | Carga y navegación; Panel; Seguimiento de `fresa-D3-E3-r007` (semilla 49) con mapa y reproducción; modo estático sin backend con los JSON regenerados |
| P1 | F-08, F-09 | Experimentos con los datos nuevos: D3 de fresa (E1 84,3 %, E2 68,9 %, E3 81,9 %; Friedman p = 1·10⁻¹⁰; Wilcoxon-Holm E3−E1 0,0625) y D0–D2 y D4 con p = 1 (empates exactos); un p `null` se muestra como «—» con el motivo en el título (la web no muestra el LMM); Modelo |
| P1 | F-11, F-12 | Identificadores `run_id` con sufijos; errores 404/409/422/500 del backend |
| P2 | F-03, F-13, F-14 | Validación de entradas; accesibilidad y responsive (fila pendiente de `VALIDACION_DOCUMENTACION.md`, `DISENO_UI.md` §9); contrato 1.4.0 |

Flujos E2E entregados en el punto de control 2 (los ejecutó Antigravity en el lote 2):

| Prioridad | Flujos | Tareas |
|---|---|---|
| P0 | F-01, F-10 | T-01 (pendientes desde el lote 1) |
| P0 | F-02, F-04 | T-07; T-02 y T-11 |
| P0 | F-05, F-06, F-07 | T-12 y T-03 (interacción; las cifras de E3 se contrastan tras la regeneración de T-36) |
| P1 | F-08, F-09 | T-10; T-11 |
| P1 | F-11, F-12 | T-02; T-17 |
| P2 | F-03, F-14 | T-07; T-17 |

Antes de este plan (historial nuevo): T-01 `6c18d97`, T-32 `aa17cba`, t18a `258bb34`, t34a `05bc8bd`, t34a2 `9433170`.

## 0. Reglas generales

- Una rama por tarea desde `main` (`tNN-descripcion`), commits que empiezan con el ID (`T-02: …`), integración con `merge --no-ff` y borrado de la rama al integrar.
- Definición de terminado (`CLAUDE.md` §9.2 regla 9): `python -m pytest -q` en verde, `ruff check` sin errores en los archivos tocados, `npm run build` si se toca `web/`, sin NaN/inf en los JSON y contrato validado. Con esto en verde se integra; la revisión de Codex y el E2E de Antigravity se hacen por lotes en los puntos de control (cada tarea queda "[x] revisión y E2E pendientes").
- Antes de cada tarea, `[~]` en `docs/gestion/TABLERO.md`; al terminar, `[x]` y la entrada en `CLAUDE.md` §11.
- Los criterios de aceptación y las pruebas de cada tarea son los de `auditoria/BACKLOG_MEJORAS.md`. Se cumplen todos; si alguno resulta imposible o equivocado, se corrige en el backlog explicando por qué.
- Sin LLM real (`usar_llm=false` en todo), sin remotos ni push, sin regenerar `web/public/data/` completo hasta la Fase 3 (excepto lo que pida t02b para r007).
- Lo que aparezca fuera del plan va al backlog con prioridad baja, salvo que afecte a los resultados científicos: en ese caso, detenerse y preguntar.

## Condiciones de parada (detenerse y preguntar)

- Una decisión metodológica que no esté resuelta en `CLAUDE.md` (cambia resultados, supuestos o hipótesis).
- Una prueba existente que falla sin saber si el error está en la prueba o en el código.
- Cualquier operación destructiva fuera de T-04.

## Fase 0: roles y T-04 — hecha

1. Rama `t37-roles-claude-unico`: `CLAUDE.md` §9.1 y §9.2, `AGENTS.md`, `README.md`, `auditoria/CONVENCIONES.md` y responsables del backlog al nuevo reparto; `tNNa`/`tNNb` como orden interno; puntos de control en lugar de E2E por tarea.
2. T-04: verificar los respaldos (`..\DesvioLab-respaldo.git`, `..\DesvioLab-privado\Propuesta Final.docx`), borrar las ramas integradas, `git filter-repo --path "Propuesta Final.docx" --invert-paths --force`, verificar historial vacío, archivo en el árbol e ignorado y pytest; registrar en §11 que los hashes anteriores ya no son válidos.

→ **Punto de control 1** (hecho): reanudar OneDrive.

## Fase 1: resultados y página (en este orden)

3. T-02: t02a (`CLAUDE.md` §5, `contracts.py` a 1.2.0; la 1.1.0 la usó t34a) y t02b (`run_id` con `-s{semilla}` y `-x{hash8}`, r007 con semilla 49, `contracts.ts` a 1.2.0, pruebas del backlog).
4. T-07: endurecer la API (`usar_llm` → 422 sin `DESVIOLAB_PERMITIR_LLM=1`, LRU, validaciones, `RecursoNoEncontrado`).
5. T-10: excepciones explícitas. Un Wilcoxon o LMM fallido nunca devuelve p = 1 en silencio: la prueba se marca como fallida (p = None y motivo) y se registra; ajustar contrato y web si hace falta.
6. t34b: muestreo de `k_ref` y `Ea` según `CLAUDE.md` §5 (dinámica con los muestreados; E2/E3 deciden con el nominal salvo `conocer_cinetica=True`; contrafactual y `A_n` con los muestreados; `test_vensim` con `nominal=True` sin regenerar su CSV; pruebas en `tests/test_cinetica.py`).
7. T-03: t03a (regla en §6, literal `"segundo_rechazo"`, contrato minor) y t03b (implementación y `tests/test_e3.py` con el caso de la solicitud 10).
8. T-12: t12a (reglas de la Sala IA en §6) y t12b (historial completo, decisiones secuenciales, `Sala.tsx`).
9. T-05 (a y b), T-06, T-11, T-17 y T-35 (`web/README.md`).
10. Completar los pendientes de T-18 que dependían de estas tareas.

→ **Punto de control 2:** detenerse y entregar (a) la lista de ramas integradas con sus hashes y (b) los flujos E2E que Antigravity debe ejecutar.

## Fase 2: calidad

11. T-09 (pruebas HTTP de la API, cobertura de `api.py` ≥ 85 %) y T-14 (ruff/format en commit aislado, ESLint, typecheck, CI). Añadir sus filas a `CLAUDE.md` §8.
12. Si hay tiempo: T-08, T-13, T-15 y T-16, en ese orden.

## Fase 3: datos y documentación final

13. Rama `t36-regenerar-datos`: regenerar todo con `usar_llm=false` (`scripts/correr_experimentos.py` para los cuatro productos y `scripts/explorar_frontera.py`). Verificar que no haya NaN/inf, que r007 tenga semilla 49 y que `metadatos.json` incluya las versiones de las librerías. Guardar en `auditoria/revisiones/T-36_comparativa.md` una tabla antes/después de valor recuperado, desperdicio y p-valores por escenario y estrategia (fresa).
14. Cierre documental: todos los pendientes de T-18; `docs/04_resultados_articulo/` con los resultados nuevos y las conclusiones de H1, H2 y H3, explicando qué cambió y por qué (T-02, T-03, T-34); revisar la nota de E2 en D3 de §10; resolver o justificar cada fila de `VALIDACION_DOCUMENTACION.md`; dejar el backlog con el estado real.

→ **Punto de control 3:** detenerse y entregar un resumen final: tareas cerradas, abiertas, cambios en los resultados y lo que deben validar Codex y Antigravity.

> Nota: las reglas generales mencionan "la fase 4" para la regeneración completa; el plan recibido la sitúa en la Fase 3 (paso 13), que es la que se sigue.
