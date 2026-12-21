# Resultados de Pruebas Finales y Comparación con Línea Base — DesvíoLab

**Versión inicial auditada:** `da06e4a526271f4cf0b0ff69b746b9fc35b5b4f4` (`v1.0.0-rc.4`)  
**Último commit de código/docs en rama:** `decbfeb` (`desviolab_audit_fix_program`, tras `AG-DEV-01`..`AG-DEV-04` y `AG-AUD-INT`)  
**Fecha:** 2026-12-10

---

## 1. Tabla Comparativa de Suites (`da06e4a` vs Versión Candidata Final)

| Comprobación | En `da06e4a` (auditoría inicial) | En candidato final (`decbfeb`) | Delta / Observaciones exactas | Archivo de evidencia |
|---|---|---|---|---|
| **Pytest completo + Cobertura** | `606 passed, 2 skipped` *(en snapshot sin `.git` con `COMPLETA=1`)* / `593 + 9 skipped` en CI | **`686 passed, 9 skipped, 1 warning`** (`1892.00 s` / `0:31:32`) | `+93` pruebas aprobadas respecto al CI base por endurecimiento (`AG-H014`) y regresiones (`AG-H001..H021`). Omitidas: 8 pesadas sin `COMPLETA=1` + 1 `test_vensim.py` (sin CSV Vensim). Warning: `StarletteDeprecationWarning` (`httpx`). | [`evidencias/pytest_completo.txt`](evidencias/pytest_completo.txt) |
| **Cobertura Python (`sim_core/`)** | `93.86 %` (`3560 / 3793` stmts) | **`94 %`** (`3994` stmts, `252` miss; `api.py`: `97 %` de `499`) | Sube tamaño cubierto manteniendo `api.py >= 85 %` exigido en `CLAUDE.md §8`. | [`evidencias/pytest_completo.txt`](evidencias/pytest_completo.txt) |
| **Malla convergencia ampliada (`DESVIOLAB_CONVERGENCIA_COMPLETA=1`)** | Incluida en corrida ampliada | **`51 passed, 0 skipped`** (`58.44 s`) | `100 %` de los casos de `tests/test_convergencia_ampliada.py` en verde sin `xfail`. | [`evidencias/convergencia_ampliada.txt`](evidencias/convergencia_ampliada.txt) |
| **Pruebas independientes adaptadas (4 suites)** | Creadas sobre `da06e4a` confirmando fallos | **`14 passed, 1 warning`** (`75.53 s`) | `test_ind_decision_edge_cases.py`, `test_ind_experiments_stats.py`, `test_ind_math_ref.py`, `test_ind_security_hitl.py` adaptadas a correcciones y todas en verde. | [`evidencias/pruebas_independientes.txt`](evidencias/pruebas_independientes.txt) |
| **Ruff (`check` + `format --check`)** | Limpio (`178` archivos) | **`All checks passed!`**, **`186 files already formatted`** | Sin errores ni advertencias de estilo o formato. | [`evidencias/ruff.txt`](evidencias/ruff.txt) |
| **Frontend: `tsc`, `ESLint`, `Vitest`** | `tsc` 0, `ESLint` 0, `Vitest` `69/69` | **`tsc` 0, `ESLint` 0, `Vitest v5.1.2` `4 archivos / 71 passed`** (`8.98 s`) | `+2` pruebas nuevas (`401` retry en `simular()`, etc.), migrado a `vitest@5.1.2`. | [`evidencias/frontend_validacion.txt`](evidencias/frontend_validacion.txt) |
| **Vite Build (raíz y `--base=/DesvioLab/`)** | OK (`51` módulos) | **OK (`51` módulos en raíz y en `/DesvioLab/`)** | Ambos compilados con `tsc --noEmit && vite build` sin errores. | [`evidencias/frontend_validacion.txt`](evidencias/frontend_validacion.txt) |
| **Suite E2E CDP (`s01_s07_sala.mjs`)** | `23 / 23` PASA | **`25 / 25` PASA, `0` fallos** | Añadidos `S-23` (`AG-H006`), `S-24` (`AG-H012`) y aserción `reporteOcultoTrasExpirar` en `S-11`. `0` peticiones externas en `S-19`. | [`evidencias/e2e_final_log.txt`](evidencias/e2e_final_log.txt) |
| **Regresión visual `DL-16R` (70 combos + SHA-256)** | Línea base aprobada (`0/35` -> `0/70` overflow) | **`70 / 70` combos `ok: true`**, `32 / 35` blobs idénticos, `estilos/fuentes intactos: True` | Mapa `AG-H018`: **`0 px²`** intersección con ciudades en `390..1920 px`. | [`manifiestos/comparacion_visual_dl16r.json`](manifiestos/comparacion_visual_dl16r.json) |
| **`npm audit` (`--json` y `--omit=dev`)** | `5` vulns en dev (`3` critical), `0` en prod | **`0` vulnerabilidades totales** (`info=0, low=0, moderate=0, high=0, critical=0`) | Resuelto `AG-H016` con `vitest ^5.1.2` y `npm audit fix`. | [`evidencias/npm_audit.json`](evidencias/npm_audit.json) |
| **`pip-audit` (`requirements.lock`)** | `0` vulns en 50 paquetes | **No re-ejecutado** (`pip_audit` no instalado en `.venv`); **`requirements.lock` sin cambios** respecto a `da06e4a` | Declarado con transparencia: no se instalaron ni modificaron paquetes Python en `.venv` respecto al lock auditado en `da06e4a`. | `requirements.lock` (sin diff) |
| **Huella regresión ampliada (`375` casos)** | `366bfa29cd2fa18d55f1b6d5b83ff55c50a4195d86eba2f4f482e0510b3c1e26` | **`366bfa29cd2fa18d55f1b6d5b83ff55c50a4195d86eba2f4f482e0510b3c1e26`** (`14.05 s`) | **Idéntica bit a bit** a `da06e4a`: cero alteraciones en el modelo base. | [`evidencias/huella_ampliada_final.txt`](evidencias/huella_ampliada_final.txt) |
| **Huella regresión base (`269` casos)** | `c3cce6f54d6b55c4738d385797cf18cca2f3ea3dcc23dd236bd111460e0680ba` | `f086e2bf9445af06213919e665d88d4abfffc125c57d04201e71b752cbd873a7` (`9.24 s`) | **`261 / 269` idénticos**; cambian exactamente los 8 casos `*-D4-E1/E3-ext` (`tau_termico_h=3.0`) por corrección `AG-H013`. | [`evidencias/huella_regresion_ag_dev_03.txt`](evidencias/huella_regresion_ag_dev_03.txt) |
| **Integridad JSON / NaN (`comparar_resultados.py`)** | `0` NaN/inf | **`214` archivos revisados, `0` NaN ni infinitos** | Sin corrupción numérica en datos ni exportación web. | [`evidencias/comparacion_final.md`](evidencias/comparacion_final.md) |
| **Benchmark memoria Windows (`AG-H009`)** | Calculado estáticamente (`200×5`) | Con `tracemalloc`: `WS=211.38 MB`, `PeakWS=303.23 MB`, `Private=1083.95 MB`. Sin `tracemalloc`: `WS=247.92 MB`, `PeakWS=247.92 MB`, `Private=919.95 MB` | Pico residente `< 350 MB` bajo carga `100×2 + 199 LRU + 4 exp/conf`, pero `PrivateBytes > 512 MB` en Windows y falta medir Linux cgroup en Render (`B-08`). | [`evidencias/memoria_rss_final.txt`](evidencias/memoria_rss_final.txt) |

---

## 2. Cobertura por Módulo de `sim_core` (`pytest_completo.txt`)

`TOTAL: 3,994` sentencias, `252` no cubiertas, **`94 %`**. Cobertura destacada en los módulos tocados durante las correcciones:
- `strategies.py`: `99 %` (`266` stmts, `2` miss)
- `api.py`: `97 %` (`499` stmts, `16` miss)
- `sesiones.py`: `96 %` (`168` stmts, `7` miss)
- `integrator.py`: `95 %` (`242` stmts, `11` miss)
- `privacidad.py`: `94 %` (`83` stmts, `5` miss)
- `stats.py`: `94 %` (`290` stmts, `17` miss)
- `experiments.py`: `93 %` (`227` stmts, `15` miss)
- `asistente.py`: `92 %` (`302` stmts, `23` miss)
- `presupuesto.py`: `92 %` (`83` stmts, `7` miss)
- `agent_llm.py`: `90 %` (`305` stmts, `29` miss)
- `identidad.py`: `56 %` (`66` stmts, `29` miss; ramas históricas de saneamiento por mapa externo).
