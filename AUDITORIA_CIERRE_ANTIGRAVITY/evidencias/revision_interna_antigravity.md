# Auditoría Interna de Cierre — Antigravity (Contextos Separados, §12)

> [!IMPORTANT]
> Este documento registra la **revisión interna de Antigravity** ejecutada en **dos contextos de subagente limpios e independientes de los subagentes implementadores**, según lo dispuesto en el §12 de la directiva del propietario. **NO es ni sustituye a la auditoría técnica externa independiente que realizará Claude Code** ni a la auditoría científica complementaria de **Gemini**.

- **Fecha:** 2026-12-10
- **Rango inspeccionado inicialmente:** `da06e4a..21fb97e` (commits `AG-DEV-01`..`AG-DEV-04`), código en disco, diffs completos (`diff_backend_ciencia.patch` y `diff_frontend_docs.patch`), evidencias crudas en `AUDITORIA_CIERRE_ANTIGRAVITY/evidencias/`, manifiestos SHA-256 y capturas PNG en `capturas/post_correcciones/` y `capturas/e2e_final/`.
- **Commit de resolución de hallazgos internos:** `decbfeb` (`AG-AUD-INT: cerrar fuga de KPIs en 401 (Sala.tsx), cablear DESVIOLAB_MAX_SIMULACIONES y alinear docs`).

---

## 1. Contextos de Revisión Utilizados

1. **Revisor Interno 1 (`research`, ID `99b38c86`):** Backend, seguridad LLM/presupuesto/privacidad, concurrencia API, integrador RK4/bisección, estadística, calidad de pruebas y correspondencia con evidencias crudas.
2. **Revisor Interno 2 (`research`, ID `34224d8b`):** Frontend funcional, congelación visual `DL-16R` (`ADR-07`), flujo HITL en Sala IA, inspección directa de PNGs, gobernanza y coherencia documental.

---

## 2. Hallazgos Detectados por los Revisores Internos y Resoluciones

| ID interno | Severidad | Hallazgo concreto detectado en código/evidencias | Resolución aplicada y verificación posterior |
|---|---|---|---|
| `INT-01` | **Alta** *(regresión/hueco `AG-H006`)* | En `web/frontend/src/views/Sala.tsx:274`, `<Reporte>` recibía `oculto={puedeDecidir}`. Al expirar la sesión (`HTTP 401`) durante una decisión, `Sala.tsx:208` limpiaba `sesion.iniciada`, haciendo `puedeDecidir = false` y exponiendo de inmediato los 4 KPIs finales y el botón habilitado `Ver seguimiento` aunque el ciclo `k` siguiera pendiente (observado directamente en `capturas/e2e_final/S-11b_decision_sesion_expirada.png`). | Corregido en `Sala.tsx` (`oculto={cicloPendiente}`, independiente de `sesion.iniciada`, commit `decbfeb`), añadida aserción explícita `reporteOcultoTrasExpirar` en `web/frontend/e2e/s01_s07_sala.mjs` (`S-11`) y re-verificado con Vitest `71/71`, `vite build`, E2E **`25/25`** (`evidencias/e2e_final_log.txt`) e inspección visual directa del nuevo `S-11b_decision_sesion_expirada.png`. |
| `INT-02` | **Media** *(desfase configuración)* | `CLAUDE.md:402` y `.env.example:59` declaraban `DESVIOLAB_MAX_SIMULACIONES`, pero `sim_core/api.py` fijaba `MAX_SIMULACIONES_SIMULTANEAS = 2` sin leer dicha variable. Además, `CLAUDE.md:402` indicaba costo `50/10` para batch no cacheados cuando `api.py:128` cobra `10`, y `.env.example:67` fijaba `DESVIOLAB_CORS_INCLUIR_LOCALES=1` por defecto. | Añadida `max_simulaciones_entorno()` (rango `1..64`, defecto `2`) y cableada en `create_app()` (`sim_core/api.py`), cubierta por `test_max_simulaciones_entorno_lee_y_acota` (`tests/test_sesiones_api.py`), y corregidos `CLAUDE.md:402` y `.env.example:67` (`decbfeb`). Verificado en `pytest` completo (**`686 passed, 9 skipped`**, `94 %` cobertura). |
| `INT-03` | **Baja** *(trazabilidad documental)* | `docs/gestion/VALIDATION_MATRIX.md:10` citaba `123/123` de un conteo histórico en lugar del conteo medido `51/51` de `evidencias/convergencia_ampliada.txt`; referencias a `AUDITORIA_ANTIGRAVITY/MATRIZ_HALLAZGOS.csv` en docs internos no aclaraban que pertenece al paquete externo previo de auditoría, y el script de comparación de blobs en Windows marcó `index.html` por CRLF hasta usar blobs Git normalizados. | Corregidos `VALIDATION_MATRIX.md`, `PROJECT_STATE.md`, `AGENTS.md`, `DECISIONS.md` y `TASK_QUEUE.md` (`decbfeb`). Regenerado `manifiestos/comparacion_visual_dl16r.json` con `git hash-object` vs `git rev-parse da06e4a:...`: **`32 / 35`** idénticos, `sin_cambios_en_styles_o_fuentes: true`. |
| `INT-04` | **Informativa** *(artefacto histórico vs `AG-H013`)* | `docs/04_resultados_articulo/datos/sensibilidad_extensiones.csv` conserva los valores históricos previos a `AG-H013` en las 16 filas de `inercia_termica` (`max_delta_abs = 0.000500 pp`, p. ej. pollo `92.7316` vs `92.7321`). | Se decidió **no sobreescribir `docs/04_resultados_articulo/`** para preservar intacta la evidencia histórica original (ningún valor redondeado a 1 decimal ni ninguna conclusión en `informe_final.md` / `articulo_borrador.md` varía, y `web/public/data/` tiene `tau_termico_h = 0`). Queda cuantificado exactamente en `evidencias/delta_inercia_termica.txt` y declarado en `AUDITORIA_EXTERNA_CLAUDE.md`. |
| `INT-05` | **Riesgo residual** *(ancho móvil y memoria Committed Windows)* | En `seguimiento_390_claro.png`, el distintivo `Bloqueo vial · c = 0` no pisa ninguna etiqueta geográfica (`0 px²`, `mapa_bbox_ag_h018.json`) pero roza el borde del control `.mapa-zoom` (`+`) en 390 px. En Windows, bajo estrés artificial de 100 sesiones × 2 corridas + 4 experimentos + 4 confianzas + 199 LRU, `WorkingSet` se mantuvo en `247.92 MB` (`< 350 MB`), pero `PrivateBytes` marcó `919.95 MB`. | Documentados abiertamente ambos puntos como riesgos residuales en `EVALUACION_FRONTEND_FINAL.md`, `EVALUACION_SEGURIDAD_FINAL.md` y `AUDITORIA_EXTERNA_CLAUDE.md` (el consumo real Linux en Render Free permanece sujeto al bloqueo externo `B-08`). |

---

## 3. Verificaciones Confirmadas en Verde Tras `decbfeb`

- `ruff check .` y `ruff format --check .`: **`All checks passed!`** / `186 files already formatted` (`evidencias/ruff.txt`).
- `python -m pytest --cov=sim_core --cov-report=term-missing`: **`686 passed, 9 skipped, 1 warning`** (`TOTAL 3994 stmts, 252 miss, 94 %`, `sim_core/api.py 97 %`, `evidencias/pytest_completo.txt`).
- Frontend (`evidencias/frontend_validacion.txt`): `typecheck`, `ESLint`, **`Vitest 71/71`**, `vite build --base=/DesvioLab/` y `vite build`: salida `0`.
- E2E (`evidencias/e2e_final_log.txt`): **`25 / 25` flujos aprobados**, `0` fallos, `0` peticiones externas.
