# TABLERO.md — Coordinación de trabajo en paralelo

> Leyenda: `[ ]` pendiente · `[~] (Agente)` en curso · `[x]` hecho (+ archivos) · `[!]` bloqueado (+ motivo).
> Gobernanza vigente desde 2026-12-10 (`ADR-08`, `CLAUDE.md` §9.1): **Antigravity** asume como desarrollador único principal para `AG-DEV-01`..`04` (`v1.0.0-ag1`), manteniendo el historial previo de Claude Code y Codex CLI. Lo que cruza la frontera es `sim_core/contracts.py` (versión actual **1.8.0** desde `DL-04`). El diseño visual `DL-16R` está congelado (`ADR-07`).

*(Tabla histórica de reparto previo `T-37`; sustituida el 2026-12-10 por `ADR-08` en `DECISIONS.md` y `CLAUDE.md` §9.1.)*

| Agente | Rol | Escribe en | Fuente de verdad |
|---|---|---|---|
| **Claude Code** | Todo el trabajo: spec, implementación, documentación e integración | Todo el repositorio salvo `web/frontend/e2e/` y los reportes de Codex | Propuesta Final.docx, `CLAUDE.md` |
| **Codex CLI** | Revisor y tester; no escribe código | Sus reportes en `auditoria/revisiones/` | `CLAUDE.md`, `auditoria/BACKLOG_MEJORAS.md` |
| **Antigravity CLI** | QA funcional y E2E; no modifica código de producción | `web/frontend/e2e/` (pruebas y reportes en `web/frontend/e2e/reportes/`) | `auditoria/PLAN_QA_E2E.md` |

---

## 1. Checklist

### Fase 0 — Andamiaje (Claude Code)
- [x] Estructura `docs/ sim_core/ tests/ web/` — Claude Code
- [x] `CLAUDE.md` (ecuaciones, (7') sin división por cero, productos, D0–D4, E1–E3, reglas) — Claude Code
- [x] `docs/gestion/DISENO_UI.md` (a partir de Referencia1–4) — Claude Code
- [x] `sim_core/contracts.py` v1.0.0 + este tablero — Claude Code
- [x] `.gitignore`, `git init -b main`, `pyproject.toml` (extras `api`, `llm`, `dev`; pytest en `tests/`) — Claude Code
- [x] Fig. 1 → `web/public/img/diagrama_causal.png` (1344×1586) y Fig. 2 → `web/public/img/forrester.png` (2871×1716), extraídas sin recomprimir de `Propuesta Final.docx` — Claude Code

### Fase A — Núcleo de simulación (Antigravity CLI)
- [x] A1 `params.py`: constantes §2, `PRODUCTOS` §4 (como `ParametrosProducto`), `ESCENARIOS` §5, supuestos marcados `# SUPUESTO:` — Antigravity CLI · `sim_core/params.py`
- [x] A2 `disruptions.py`: `c(t)`, `T(t)` por escenario; muestreo de inicio U(0,4) h y duración ±25 %; reporte de vía con error ε — Antigravity CLI · `sim_core/disruptions.py`
- [x] A3 `model.py`: vector de estado `[X,Y,I,Q,E,R,W,S_E,S_R]`, derivadas (1)–(6), (9)–(11); `k(T)` (2); **`q_est` (7')** con ramas explícitas; `q_est_reporte`; `valor_rel` P/P0 — Antigravity CLI · `sim_core/model.py`
- [x] A4 `integrator.py`: RK4 dt = 0,25 h; funciones de evento; bisección |Δt| < 1e-6 h; latches δ, φ, a_E, a_D — Antigravity CLI · `sim_core/integrator.py`
- [x] A5 `strategies.py`: E1, E2 (regla Q_est < Q_d), E3 (agente → operador τ_H, p_acep = C, escalamiento 2 h / < 10 km) — Antigravity CLI · `sim_core/strategies.py`
- [x] A6 `agent_surrogate.py`: valor esperado continuar vs desviar → `RecomendacionAgente` — Antigravity CLI · `sim_core/agent_surrogate.py`
- [x] A7 `agent_llm.py`: prompt de sistema en español, entrada `EstadoAgente`, salida validada con `desde_dict(RecomendacionAgente, …)`; temp 0, caché por hash, log `.jsonl`; reintento único si JSON inválido → si falla, cae al sustituto y registra — Antigravity CLI · `sim_core/agent_llm.py`
- [x] A8 `metrics.py`: indicadores §3.7, IR por trapecio, `desvio_innecesario` (rama contrafactual δ = 0 con mismos aleatorios), `acierto_recomendacion` — Antigravity CLI · `sim_core/metrics.py`
- [x] A9 `simulate.py` (`simular(ConfigCorrida) -> ResultadoCorrida`) — **función pública que usan api.py y experiments.py** — Antigravity CLI · `sim_core/simulate.py`
- [x] A10 `experiments.py`: 3×5×30 por producto, números aleatorios comunes, paralelo opcional (`concurrent.futures`) — Antigravity CLI · `sim_core/experiments.py`
- [x] A11 `stats.py`: Friedman, Wilcoxon-Holm, r de rango biserial, Kendall W, LMM (statsmodels) — Antigravity CLI · `sim_core/stats.py`
- [x] A12 `trust.py`: ecuación (12), campaña de 40 viajes → `CampanaConfianza` — Antigravity CLI · `sim_core/trust.py`
- [x] A13 `telemetry.py`: `MensajeTelemetria` a partir de una `ResultadoCorrida` (lat/lon interpolados con el mismo GeoJSON que la web) — Antigravity CLI · `sim_core/telemetry.py`
- [x] A14 `export.py`: escribe `web/public/data/` (ver §4) — Antigravity CLI · `sim_core/export.py`
- [x] A15 `api.py` (FastAPI) con los endpoints de §3.2 y CORS para `http://localhost:5173` — Antigravity CLI · `sim_core/api.py`
- [x] A16 Calibración LLM vs sustituto (15 corridas, acuerdo ≥ 80 %) → `docs/03_arquitectura_hitl/calibracion_agente.md` (pedir a Claude Code que lo integre) — Antigravity CLI · `sim_core/experiments.py` (`calibrar_llm_vs_sustituto`), solicitud registrada en §5
- [x] A17 Análisis de sensibilidad (Q_d, α, τ_H, τ_C, C_0, τ_W, ε, dt) — Antigravity CLI · `sim_core/experiments.py` (`analisis_sensibilidad`)

### Fase T — Pruebas (Antigravity CLI) — ver `CLAUDE.md` §8
- [x] T1 `test_arrhenius.py` · T2 `test_q_est.py` (c = 0, X ≥ L) · T3 `test_mass_balance.py` · T4 `test_extremes.py` — Antigravity CLI · `tests/test_arrhenius.py`, `tests/test_q_est.py`, `tests/test_mass_balance.py`, `tests/test_extremes.py`, `tests/test_units.py`
- [x] T5 `test_shelf_life.py` · T6 `test_convergence.py` · T7 `test_latches.py` · T8 `test_return_route.py` — Antigravity CLI · `tests/test_shelf_life.py`, `tests/test_convergence.py`, `tests/test_latches.py`, `tests/test_return_route.py`
- [x] T9 `test_contracts.py` (incluye validar los JSON de ejemplo de §3.3 de este archivo) · T10 `test_reproducibility.py` — Antigravity CLI · `tests/test_contracts.py`, `tests/test_reproducibility.py`
- [x] T11 (opcional) `test_vensim.py` contra CSV de Vensim PLE en `tests/fixtures/vensim/` — Antigravity CLI · `tests/test_vensim.py`, `tests/fixtures/vensim/referencia_fresa_d2_e1_e2.csv`

### Fase W — Sitio web (Codex CLI) — ver `docs/gestion/DISENO_UI.md`
- [x] W1 Scaffold Vite + React + TS en `web/frontend/`; fuentes Urbanist, Inter, JetBrains Mono; `tokens.css` claro/oscuro — Codex CLI · web/frontend/package.json, vite.config.ts, src/styles/tokens.css
- [x] W2 `web/frontend/src/types/contracts.ts`: traducción 1:1 de `contracts.py` (mismos nombres de campo; Literal → unión de strings; Optional → `| null`) — Codex CLI · web/frontend/src/types/contracts.ts
- [x] W3 Mocks en `web/public/data/mock/` copiando los ejemplos de §3.3 (y un `corrida_*.json` sintético con ~300 puntos) — Codex CLI · web/public/data/mock/, web/backend/generar_fixtures.py
- [x] W4 Capa de datos con `sim_core.api` y respaldo en los JSON definitivos de `web/public/data/` — Codex CLI · `web/frontend/src/api/datos.ts`, `web/backend/main.py` (alias compatible del motor). Los ejemplos de W3 se conservan como fixtures históricos.
- [x] W5 Shell: `TopNav`, `Sidebar`/`RunConfigPanel`, `ThemeToggle`, enrutador (Panel, Seguimiento, Experimentos, Sala IA, Modelo) — Codex CLI · web/frontend/src/components/Shell.tsx, App.tsx
- [x] W6 Vista **Panel** (Ref 1) — Codex CLI · web/frontend/src/views/Panel.tsx, src/components/Graficas.tsx, TablaCorridas.tsx
- [x] W7 Vista **Seguimiento** (Ref 2) con reproducción temporal sincronizada y `CapacityTimeline` — Codex CLI · web/frontend/src/views/Seguimiento.tsx
- [x] W8 Mapa interactivo del corredor con base esquemática local y `corredor.geojson` (km 80 = Pamplona, km 200 = Bucaramanga) — Codex CLI · `web/frontend/src/components/MapaCorredor.tsx`, `web/frontend/src/data/corredor.geojson`
- [x] W9 Vista **Experimentos** (Ref 3): barras píldora, dona con IR, listas, heatmap 3×5, estadística, campaña de confianza — Codex CLI · web/frontend/src/views/Experimentos.tsx, src/components/Graficas.tsx
- [x] W10 Vista **Sala IA** (Ref 4) con la primera recomendación E3 de la corrida real, telemetría y escalamiento. Aceptar y Rechazar envían `POST /api/decision` y actualizan el lote en Sala IA, Panel y Seguimiento — Codex CLI · `web/frontend/src/views/Sala.tsx`, `web/frontend/src/App.tsx`, `web/frontend/src/api/datos.ts`
- [x] W11 Vista **Modelo**: ecuaciones con KaTeX, figuras, tabla de productos — Codex CLI · web/frontend/src/views/Modelo.tsx, web/public/img/ (figuras existentes)
- [x] W12 Responsive (≥1280 / 768–1279 / <768), accesibilidad (§9 de DISENO_UI), estados cargando/vacío/error — Codex CLI · web/frontend/src/styles/, src/components/ui.tsx · Chromium 320–1440 px
- [x] W13 `npm install` y `npm run build` completados en `web/frontend/`. Build en `web/frontend/dist/` y cinco vistas verificadas en Chrome con FastAPI y con los JSON exportados tras detener la API — Codex CLI · `web/frontend/package-lock.json`, `web/frontend/src/views/Modelo.tsx`, `web/README.md`

- [x] T-01 Versionar la web — Codex CLI · rama `t01-versionar-web` (7ef8669, ef48df2, 19b7b3d, 1818065, 5241288), integrada en `main` con `3876c4a` tras la revisión de Claude Code (2026-11-24): sin secretos ni artefactos en el diff, `Propuesta Final.docx` en `.gitignore`, 5241288 sin cambio de comportamiento, ruff limpio en `web/backend`, pytest 112 + 1 omitida y `npm ci` + `npm run build` correctos en un clon limpio. Nota: el backlog prevé E2E F-01 y F-10 (Antigravity) sobre `main`. · E2E lote 2: F-10 PASA; F-01 FALLA por `/favicon.ico` (solicitud 11), corregido en FIX11. E2E lote 2b: F-01 PASA (Codex: FIX11 CORREGIDO).

- [x] T-32 Normalizar finales de línea — Codex CLI · rama `t32-finales-de-linea`, integrada en `main` con `c582eb4` tras la revisión de Claude Code (2026-11-24). `e8a522d` define los atributos y `5411243` normaliza 179 archivos. Los 249 archivos con `eol=lf` tienen LF en el índice y los 12 binarios conservan sus hashes. Clon limpio tras el checkout, pytest 112 aprobadas y 1 omitida (CSV nominal de Vensim pendiente), Ruff sin hallazgos en `web/backend`, `npm ci` y `npm run build` correctos en `web/frontend`. E2E no aplica.

### Fase M — Mejoras del backlog (Claude Code; revisión y E2E por puntos de control)
- [x] T-37 Reparto con Claude Code como único desarrollador — Claude Code · rama `t37-roles-claude-unico` · `CLAUDE.md` §9.1–§9.2, `AGENTS.md`, `README.md`, `auditoria/CONVENCIONES.md`, `auditoria/BACKLOG_MEJORAS.md`, este tablero. Revisión pendiente (Codex, punto de control 1); E2E no aplica.
- [x] T-02 Identidad de corrida inequívoca y r007 con semilla 49 — Claude Code · **[x] revisada y E2E PASA** (Codex lote 2b: FIX02 CORREGIDO; Antigravity lote 2b: 3/3 PASA) · E2E F-11, F-04: PASA (lote 2) · resoluciones en `auditoria/revisiones/2026-11-24_resoluciones_lote2.md` y `auditoria/revisiones/2026-11-25_resoluciones_lote2b.md` · t02a (`CLAUDE.md` §5, `contracts.py` 1.2.0) y t02b (`sim_core/simulate.py` `construir_run_id`, `sim_core/api.py`, `sim_core/export.py` `config_corrida_referencia`/`exportar_corrida_referencia`, `web/frontend/src/api/datos.ts`, `dominio.ts`, `types/contracts.ts` 1.2.0, `tests/test_api.py`, `tests/test_reproducibility.py`; r007 regenerada con semilla 49 y fixtures mock).
- [x] T-07 Endurecer la API — Claude Code · **[x] revisada y E2E PASA** (Codex lote 2: aprobada) · E2E F-02, F-03: PASA (lote 2) · resoluciones en `auditoria/revisiones/2026-11-24_resoluciones_lote2.md` y `auditoria/revisiones/2026-11-25_resoluciones_lote2b.md` · rama `t07-endurecer-api`: `sim_core/api.py` (`usar_llm` → 422 sin `DESVIOLAB_PERMITIR_LLM=1`, LRU de 500 corridas, `RecursoNoEncontrado` → 404 y `KeyError` interno → 500), `sim_core/simulate.py` (`validar_config_corrida`: `replica ≤ 9999`, `error_reporte ∈ [−0,5; 0,5]`, `inicio_disrupcion_h` y `tau_h_h` ≤ `tf_h`), `sim_core/params.py` (`REPLICA_MAX`), `tests/test_api.py`, `README.md`.
- [x] T-10 Excepciones explícitas en estadística y telemetría — Claude Code · **[x] revisada** (Codex lote 4: FIX12 APROBADA) (lote 3: CAMBIOS NECESARIOS, criterio relativo en FIX12 parte 3) (lote 2b: Wilcoxon y Friedman CORREGIDO; LMM NO CORREGIDO, resuelto en FIX12) · E2E F-04, F-08: PASA (lote 2) · resoluciones en `auditoria/revisiones/2026-11-24_resoluciones_lote2.md` y `auditoria/revisiones/2026-11-25_resoluciones_lote2b.md` · rama `t10-excepciones-explicitas`: `CLAUDE.md` §7, `sim_core/contracts.py` 1.3.0, `sim_core/stats.py`, `sim_core/telemetry.py`, `sim_core/datos/corredor.geojson` (movido desde `web/frontend/src/data/`), `sim_core/export.py` (`exportar_corredor`), `sim_core/agent_llm.py` (captura documentada), `pyproject.toml` (package-data), `web/backend/geografia.py`, `web/frontend/src/components/MapaCorredor.tsx`, `views/Experimentos.tsx`, `types/contracts.ts`, `types/assets.d.ts`, `web/public/data/corredor.geojson`, fixtures mock, `tests/test_stats.py`, `tests/test_telemetria.py`.
- [x] t34b Muestrear `k_ref` y `Ea` — Claude Code · **[x] revisada y E2E PASA** (Codex lote 2: aprobada) · E2E: no aplica hasta T-36 · resoluciones en `auditoria/revisiones/2026-11-24_resoluciones_lote2.md` y `auditoria/revisiones/2026-11-25_resoluciones_lote2b.md` · rama `t34b-muestrear-cinetica`: `sim_core/disruptions.py` (`z_k_ref`, `z_ea`), `sim_core/simulate.py` (`cinetica_del_lote`, `conocer_cinetica`), `sim_core/integrator.py` (`producto_decision`), `sim_core/experiments.py` (barrido `conocer_cinetica`), `tests/test_cinetica.py`. Sin cambios en `tests/fixtures/vensim/` ni en `web/public/data/`.
- [x] T-03 E3: re-consulta tras un rechazo y escalamiento al segundo rechazo — Claude Code · **[x] revisada y E2E PASA** (Codex lote 2b: FIX04 CORREGIDO; Antigravity lote 2b: 3/3 PASA) · E2E F-05, F-06, F-07: interacción PASA (lote 2); cifras sobre los datos de T-36 · resoluciones en `auditoria/revisiones/2026-11-24_resoluciones_lote2.md` y `auditoria/revisiones/2026-11-25_resoluciones_lote2b.md` · t03a (`CLAUDE.md` §6, `contracts.py` 1.4.0) y t03b (`sim_core/strategies.py`: re-consulta si `VE_continuar = 0` y `VE_desviar > 0`, escalamiento `"segundo_rechazo"`; `web/frontend/src/types/contracts.ts` 1.4.0; `tests/test_e3.py`; fixtures mock). El caso de la solicitud 10 termina `rescatado` (68,4 %).
- [x] T-12 Sala IA con varias decisiones y sin perder el historial — Claude Code · **[x] revisada y E2E PASA** (Codex lote 2b: FIX05 CORREGIDO; Antigravity lote 2b: 3/3 PASA) · E2E F-05, F-06, F-07: PASA (lote 2), repetir F-05 en el lote 2b · resoluciones en `auditoria/revisiones/2026-11-24_resoluciones_lote2.md` y `auditoria/revisiones/2026-11-25_resoluciones_lote2b.md` · t12a (`CLAUDE.md` §6, sin cambio de contrato) y t12b (`sim_core/strategies.py` `decisiones_forzadas` por ciclo e historial que agrega, `sim_core/simulate.py` `decisiones_operador`, `sim_core/api.py` lista de decisiones por corrida, `web/frontend/src/App.tsx`, `views/Sala.tsx` siguiente ciclo pendiente, `tests/test_e3.py`, `tests/test_api.py::test_decisiones_secuenciales`).
- [x] T-05 Cargar `.env` y documentar las variables del LLM — Claude Code · **[x] revisada y E2E PASA** (Codex lote 2: aprobada) · E2E: no aplica · resoluciones en `auditoria/revisiones/2026-11-24_resoluciones_lote2.md` y `auditoria/revisiones/2026-11-25_resoluciones_lote2b.md` · t05a (`README.md` §5, `docs/03_arquitectura_hitl/calibracion_agente.md` §4, `CLAUDE.md` §6) y t05b (`sim_core/agent_llm.py` `cargar_env` y valores por defecto ante variables vacías, `.env.example`, `tests/test_agente.py`).
- [x] T-06 Registrar el cliente real en el log del agente — Claude Code · **[x] revisada** (FIX13 definitivo, `sanear_url`: verificación final de Antigravity CORRECTO) (lote 4b: CAMBIOS NECESARIOS, IPv6 mal formada, esquema no admitido y host con espacio) (lote 4: CAMBIOS NECESARIOS, URL mal formada en el log, resuelto en FIX13 parte 3) (lote 3: CAMBIOS NECESARIOS, `cliente_id` vacío y URL sin credenciales en FIX13 parte 2) (lote 2b: CORREGIDO CON PROBLEMAS NUEVOS, caché compartida entre clientes inyectados, resuelto en FIX13) · E2E: no aplica · resoluciones en `auditoria/revisiones/2026-11-24_resoluciones_lote2.md` y `auditoria/revisiones/2026-11-25_resoluciones_lote2b.md` · rama `t06-log-cliente-llm`: `sim_core/agent_llm.py` (campo `cliente` en cada línea del JSONL), `sim_core/experiments.py` (calibración local como `determinista_local`), `tests/test_agente.py::test_log_registra_cliente`.
- [x] T-11 Fuente única de parámetros en fixtures y web — Claude Code · **[x] revisada y E2E PASA** (Codex lote 2b: FIX07 CORREGIDO; Antigravity lote 2b: 3/3 PASA) · E2E F-04, F-09: PASA (lote 2), repetir F-05 (textos de la Sala) en el lote 2b · resoluciones en `auditoria/revisiones/2026-11-24_resoluciones_lote2.md` y `auditoria/revisiones/2026-11-25_resoluciones_lote2b.md` · rama `t11-fuente-unica-parametros`: `web/backend/generar_fixtures.py` (catálogo de `sim_core.params`), `web/backend/mock.py` (ruta, cinética, umbrales y escenarios desde `sim_core.params`), `web/frontend/src/dominio.ts` (`L_P_KM`, `L_KM`) usadas en `MapaCorredor.tsx`, `Seguimiento.tsx` y `Sala.tsx`, fixtures mock (solo `nombre` y `fuente` del catálogo real), `tests/test_fixtures_web.py`.
- [x] T-17 Pruebas unitarias del frontend — Claude Code · **[x] revisada y E2E PASA** (Codex lote 2b: FIX08 CORREGIDO; Antigravity lote 2b: 3/3 PASA) · E2E F-12, F-14: PASA (lote 2), repetir F-12 en el lote 2b · resoluciones en `auditoria/revisiones/2026-11-24_resoluciones_lote2.md` y `auditoria/revisiones/2026-11-25_resoluciones_lote2b.md` · rama `t17-pruebas-frontend`: `web/frontend/package.json` y `web/package.json` (Vitest 3.2.4, `npm test`), `web/frontend/src/api/datos.ts` (`ausente`: un 5xx con `X-Contract-Version` no cae a los exportados), `src/api/datos.test.ts`, `src/dominio.test.ts`, `src/App.tsx` (`LimiteError`), `sim_core/api.py` (500 en JSON con cabecera de versión), `tests/test_api.py::test_error_interno_lleva_cabecera_de_version`.
- [x] T-35 Actualizar `web/README.md` — Claude Code · **[x] revisada y E2E PASA** (Codex lote 2b: FIX09 CORREGIDO; Antigravity lote 2b: 3/3 PASA) · E2E: no aplica · resoluciones en `auditoria/revisiones/2026-11-24_resoluciones_lote2.md` y `auditoria/revisiones/2026-11-25_resoluciones_lote2b.md` · rama `t35-web-readme`: decisiones de la Sala IA (T-12) y re-consulta (T-03), respaldo a exportados (T-17), parámetros sin duplicar (T-11) y aviso de seguridad (API sin autenticación ni límite de tasa, `usar_llm` tras T-07).
- [x] T-09 Pruebas HTTP de la API — Claude Code · **[x] revisada** (Codex lote 4: APROBADA) · E2E: no aplica · rama `t09-pruebas-api`: `tests/test_api.py` (10 endpoints, cabecera de versión, 404/409/422/500, precalentado, flujo simular → decisión → reanudada; decisión repetida idempotente según CLAUDE.md §6); cobertura de `sim_core/api.py` 99 %; suite completa 216 aprobadas, 1 omitida, 29,8 s.
- [x] T-14 Lint, formato y CI — Claude Code · **[x] revisada** (Codex lote 3: APROBADA; resoluciones en `auditoria/revisiones/2026-11-25_resoluciones_lote3.md`) · E2E: no aplica · rama `t14-lint-ci`: `pyproject.toml` (`[tool.ruff.lint]` explícito), `ruff --fix` + correcciones manuales, `ruff format` en commit aislado (32 archivos), `web/frontend/eslint.config.js`, scripts `lint`/`typecheck`, `vite` 7.3.8 fijo, `.github/workflows/ci.yml` (sin remoto: no ejecutado). B905 → T-40.
- [x] T-15 Lock de dependencias y engines — Claude Code · **[x] revisada** (Codex lote 4: APROBADA; lock verificado también en WSL) · E2E: no aplica · rama `t15-lock-dependencias`: `requirements.lock` (verificado en un venv nuevo de Windows: mismas versiones, 252 aprobadas; WSL/Linux pendiente), `metadatos.json` con versiones de Python, numpy, scipy, pandas, statsmodels y matplotlib y estado del árbol de git (`sim_core/export.py`, `scripts/correr_experimentos.py`), `engines.node`, CI con el lock; pruebas en `test_reproducibility.py`.
- [x] T-13 Paridad de contratos Python ↔ TypeScript — Claude Code · **[x] revisada** (Codex lote 4: APROBADA) · E2E: no aplica · rama `t13-paridad-contratos`: `tests/test_contracts_ts.py` (19 contratos, alias, listas y versión; 10 casos negativos en `tmp_path`); los contratos actuales son paritarios.
- [x] T-36 Regenerar todos los datos y cierre documental — Claude Code · **[x] revisada y E2E PASA** (Antigravity 14/14 y verificación final; correcciones en FIX14–FIX17) (lote 4: CAMBIOS NECESARIOS, CRLF en Windows y afirmaciones del cierre) · E2E: `PLAN_QA_E2E.md` completo · rama `t36-regenerar-datos`: `web/public/data/` (salvo `mock/`), `docs/04_resultados_articulo/` (datos, figuras, informe, artículo, README), `auditoria/revisiones/T-36_comparativa.md`, `docs/02_modelo_matematico/modelo_matematico.md` §8, `docs/03_arquitectura_hitl/*`, `README.md`, `CLAUDE.md` §5, §8, §10 y §11, `auditoria/VALIDACION_DOCUMENTACION.md` (columna de cierre), `auditoria/BACKLOG_MEJORAS.md`.
- [x] FIX14 Datos con LF en cualquier sistema — Claude Code · **[x] revisada** (Codex lote 4b: CORRECTO) · E2E: no aplica · rama `fix14-finales-de-linea`: `sim_core/export.py` (`escribir_texto`, `escribir_csv`), `scripts/correr_experimentos.py`, `scripts/explorar_frontera.py`, `web/backend/generar_fixtures.py`, `sim_core/agent_llm.py` (log), `.gitattributes`, `tests/test_finales_de_linea.py`. Sin cambio de bytes en los datos versionados.
- [x] FIX15 Cierre documental del lote 4 (errores del agente, H1–H3) — Claude Code · **[x] revisada** (Codex lote 4b: recuentos y r017 CORRECTOS; H1, H2 y §10 corregidas en FIX16) · E2E: no aplica · rama `fix15-cierre-documental`: `informe_final.md` (§4.8 nueva), `articulo_borrador.md` v0.4, `T-36_comparativa.md`, `CLAUDE.md` §8, §9.2, §10 y §11, backlog (T-43, T-44, T-45).
- [x] FIX16 Conclusiones exactas de H1–H3 y documento para la tutora — Claude Code · **[x] revisada** (verificación final de Antigravity; dos imprecisiones corregidas en FIX17) · E2E: no aplica · rama `fix16-conclusiones`: `informe_final.md`, `articulo_borrador.md` v0.5, `CLAUDE.md` §8, §10 y §11, `modelo_matematico.md` §8, `auditoria/PARA_LA_TUTORA.md` (nuevo), `auditoria/revisiones/2026-11-25_resoluciones_lote4b.md`.
- [x] FIX17 Sin afirmaciones absolutas sobre los resultados (cierre) — Claude Code · **[x] revisada** (solo documentación; cada afirmación contrastada con los CSV en `auditoria/revisiones/2026-11-25_resoluciones_final.md`) · E2E: no aplica · rama `fix17-afirmaciones-absolutas`: `informe_final.md`, `articulo_borrador.md` v0.6, `auditoria/PARA_LA_TUTORA.md`.
- [x] T-04 Retirar `Propuesta Final.docx` del historial — Claude Code · `git filter-repo` sobre los 32 commits; respaldo en `..\DesvioLab-respaldo.git` y `..\DesvioLab-privado\`. `git log --all -- "Propuesta Final.docx"` vacío; el archivo sigue en el árbol, ignorado (`.gitignore:43`); pytest 112 + 1 omitida. **Hashes anteriores no válidos:** tabla en `auditoria/revisiones/T-04_mapa_hashes.md`. Ramas integradas borradas (`t01-versionar-web`, `t34a-incertidumbre-spec`). Revisión pendiente (Codex, punto de control 1); E2E no aplica.
- [x] T-46 Q0 ~ U(0,80; 0,90) y rechazo "statu quo" como caso principal; regeneración completa (Claude Code) · **revisión y E2E pendientes** · `CLAUDE.md`, `sim_core/{params,disruptions,simulate,experiments,trust}.py`, `scripts/correr_experimentos.py`, `tests/`, `docs/04_resultados_articulo/` (datos, figuras, sensibilidad, evidencia, informe, artículo), `web/public/data/`, `auditoria/PARA_LA_TUTORA.md`, `auditoria/revisiones/T-46_comparativa.md`
- [x] T-47 Asistente conversacional real en la Sala IA (Claude Code) · **revisión y E2E pendientes** · `CLAUDE.md` §1, §6, §8, §11; `sim_core/{asistente,api,agent_llm,contracts}.py`; `web/frontend/src/{types/contracts.ts,api/datos.ts,api/datos.test.ts,views/Sala.tsx,styles/sala.css}`; `scripts/calibrar_agente_llm.py`; `tests/{test_asistente,test_contracts_ts,test_finales_de_linea}.py`; `.env.example`; README, `web/README.md`, `docs/03_arquitectura_hitl/calibracion_agente.md`, `docs/03_arquitectura_hitl/`
- [x] FIX19 Las pruebas no leen el `.env` real ni salen a la red (`tests/conftest.py`) — Claude Code · **revisión pendiente** · E2E: no aplica
- [x] T-48 La Sala usa el rechazo «statu quo» del simulador (Claude Code) · **revisión y E2E (S-07) pendientes** · `CLAUDE.md` §6, §8, §11; `sim_core/{contracts,strategies,trust,api}.py`; `web/frontend/src/{types/contracts.ts,dominio.ts,dominio.test.ts,views/Sala.tsx,styles/sala.css}`; `web/backend/mock.py`; `tests/{test_rechazo_sala,test_asistente,test_contracts_ts}.py`; `web/public/data/` (regenerado: campo `aceptada`); `docs/gestion/TABLERO.md` §3.3; `docs/03_arquitectura_hitl/protocolo_hitl.md`; `web/README.md`
- [x] T-49 Calibración del agente con LLM real (Claude Code) · **revisión pendiente; E2E: no aplica** · resultado: 7/15, κ = 0, criterio no superado · `sim_core/{agent_llm,asistente}.py`; `scripts/calibrar_agente_llm.py`; `tests/test_asistente.py`; `docs/04_resultados_articulo/datos/calibracion_llm_real.json`; `docs/03_arquitectura_hitl/calibracion_agente.md`; informe final; artículo; `auditoria/PARA_LA_TUTORA.md`; `CLAUDE.md` §6 y §11
- [x] T-51 Hallazgo de T-49 y segunda calibración preregistrada (Claude Code) · **cerrada por decisión del equipo; revisión pendiente; E2E: no aplica** · opción 1 documentada; opción 2 preregistrada (`42516ab`) y no ejecutada (nivel gratuito, cupo 0 para `gemini-4-carbon`), pasa a T-52; costo de T-49 corregido a USD 0; condición de facturación para las sesiones piloto · `docs/03_arquitectura_hitl/calibracion_agente.md` §6–§8; `sim_core/agent_llm.py`; `scripts/calibrar_agente_llm.py`; `tests/{conftest,test_asistente}.py`; `.env.example`; `docs/03_arquitectura_hitl/protocolo_hitl.md`; informe; artículo; `PARA_LA_TUTORA.md`; `CLAUDE.md` §6 y §11
- [ ] T-52 (trabajo futuro) Ejecutar la segunda calibración preregistrada con `gemini-4-carbon` · requiere activar la facturación
- [x] T-53 Documentos entregables en APA 7 y correcciones de redacción del lote 5 (Claude Code) · **revisión pendiente; E2E: no aplica** · `docs/05_entregables/`, `scripts/generar_documentos.py`, `auditoria/PARA_EL_DOCENTE.md`, informe final, artículo, `auditoria/revisiones/2026-11-26_resoluciones_lote5.md`
- [x] T-50 Regenerar `web/public/data/mock/` con el generador actual (Claude Code) · **revisión pendiente; E2E: no aplica** · `web/public/data/mock/` (14 archivos)
- [x] T-54 Reorganización de carpetas (opción A: documentación, gestión, entregables y material local; código sin mover) — Claude Code · **revisión pendiente; E2E: no aplica** · `docs/gestion/` (TABLERO, DISENO_UI, referencias_ui), `docs/03_arquitectura_hitl/calibracion_agente.md`, `docs/05_entregables/`, `material/README.md`, índices `docs/README.md` y `auditoria/README.md`, `auditoria/revisiones/T-54_mapa_rutas.md`, rutas en `CLAUDE.md`, `AGENTS.md`, README, `auditoria/`, `docs/`, `scripts/`, `sim_core/{contracts,experiments}.py`, `tests/test_contracts.py`, `web/backend/generar_fixtures.py`, `.gitignore`
- [x] T-55 Corrección de B1 e I2 del lote 5 (Sala IA) — Claude Code · **revisión y E2E (S-01..S-07) pendientes** · `sim_core/asistente.py`, `web/frontend/src/views/Sala.tsx`, `tests/test_asistente.py`, `auditoria/revisiones/2026-11-26_resoluciones_lote5.md`
- [x] T-56 E2R (regla con reporte de vía, la «E2+») y A_n ex ante — Claude Code · revisión y E2E pendientes · ramas `t56-e2r-an-ex-ante`: `CLAUDE.md` §3.6, §6 y §7, `contracts.py`/`contracts.ts` 1.7.0, `acierto.py` (nuevo), `strategies.py`, `simulate.py`, `metrics.py`, `trust.py`, `stats.py` (4 estrategias, 6 pares), `params.py`, web (E2R en leyendas y colores), `tests/test_e2r.py`. Resuelve T-43.
- [x] T-57 Extensiones activables (inercia térmica, costo del desvío, capacidad de Pamplona, aceptación logística, correlación cinética, pesos de escenarios) — Claude Code · revisión pendiente · E2E: no aplica · rama `t57-extensiones`: `CLAUDE.md` §5.1, `sim_core/extensiones.py` (nuevo), `disruptions.py`, `strategies.py`, `metrics.py`, `simulate.py`, `trust.py`, `experiments.py` (`sensibilidad_extensiones`, `valor_esperado_ponderado`), `params.py` (`PESOS_ESCENARIOS`), `tests/test_extensiones.py`.
- [x] T-58 Regeneración completa con E2R, A_n ex ante y extensiones: experimentos, frontera, sensibilidades, web y documentación — revisión y E2E pendientes
- [x] T-59 Diagrama de bloques: script de Simulink (sin ejecutar) y esquema equivalente en la web y la documentación — revisión pendiente; E2E: vista Modelo
- [x] T-60 Publicación: repositorio privado en GitHub, web en GitHub Pages y API en Render (Claude Code) · **revisión pendiente; E2E: sitio publicado** · `.github/workflows/pages.yml`, `render.yaml`, `web/frontend/src/{rutas,rutas.test,vite-env.d}.ts`, `api/datos.ts`, `App.tsx`, `main.tsx`, `Shell.tsx`, `MapaCorredor.tsx`, `Modelo.tsx`, `sim_core/api.py`, `tests/test_api.py`, README, `web/README.md`, `CLAUDE.md` §1, §9.2 y §9.3
- [x] T-61 Asistente de la Sala IA con Gemini gratis en el servidor publicado (Claude Code) · **revisión pendiente; E2E: Sala IA publicada** · `render.yaml`, README, `web/README.md`, `CLAUDE.md` §11

### Fase DL — Programa de consolidación v1 (rama `chore/desviolab-v1-consolidacion`; detalle en `docs/gestion/TASK_QUEUE.md`)
- [x] DL-01 Línea base (407 + 1 omitida, ruff, build, lint, 23 Vitest) · `auditoria/final/linea_base/` · `01db201`
- [x] DL-05 Presupuesto reservado antes de cada llamada, límite de salida efectivo, uso por llamada (B2, I6, I7) · `sim_core/presupuesto.py`, `agent_llm.py`, `scripts/calibrar_agente_llm.py` · `c2b4719`
- [x] DL-06 Redacción de credenciales, registro mínimo, seudónimos y retención (I4, H-04, M8) · `sim_core/privacidad.py`, `asistente.py` · `c2b4719`, `cd53efc`
- [x] DL-07 Asistente sin información futura ni `run_id` (I1, I11), cupo devuelto en todo fallo (I3), tope diario (H-02), aviso de recorte (M1) · `cd53efc`
- [x] DL-04 Sesiones aisladas emitidas por el servidor, autoridad del servidor, límites de la API (H-01, H-02, H-11, H-12, H-20, I5) · contrato 1.8.0 · `sim_core/sesiones.py`, `api.py` · `ae4adb2`
- [x] DL-16 (parcial) Validación de JSON en la web, sesión con cabecera, cercanía y contexto de la Sala (H-16, H-10, H-11) · `5118d5b`
- [x] DL-09 Convergencia ampliada y referencia independiente (H-18) · `6befd24`
- [x] DL-11/DL-12 Verificación de referencias, registro de parámetros y búsqueda real en OpenAlex (H-13, H-05 parcial) · `5a91c10`

### Fase I — Integración y cierre (Claude Code)
- [x] I1 Revisar que `contracts.ts` ≡ `contracts.py` (campos, opcionalidad, enums) — Claude Code · comparación automática de las 19 dataclasses contra las 19 interfaces de `web/frontend/src/types/contracts.ts` y de los 9 enums: 0 diferencias, `CONTRACT_VERSION` 1.0.0 en ambos
- [x] I2 Prueba extremo a extremo: `simular` → `api` → web muestra la corrida fresa-D3-E3 — Claude Code · (a) los 10 endpoints de `sim_core.api` con `uvicorn`, cada respuesta validada con `desde_dict` (simular fresa-D3-E3-r007 → entregado 86,2 %; `POST /api/decision` con rechazo → rescatado 69,0 %; entrada inválida → 422); (b) build del frontend contra la API real, con las 5 vistas en Chrome sin interfaz: Panel, Seguimiento y Sala cargan `fresa-D3-E3-r007`; Experimentos consume `/api/experimentos/{4 productos}`; Modelo consume `/api/parametros`. El build exigió el arreglo de la solicitud 7, aplicado en una copia temporal, sin tocar `web/`. Hallazgos para Codex: solicitudes 7–9
- [x] I3 Revisión de código de ecuaciones vs `CLAUDE.md` §3 (en especial (7'), latches, regreso tras Pamplona) — Claude Code · `model.py`: (2) con °C→K obligatorio y guardia < 150 K; (7') con ramas explícitas y `math.isinf`, sin 1/c; `Q_est_rep` con espera hasta t̂_fin y c = 1 después; flujos (4)–(6), (9) con `c_ef` solo en X ≥ L_P, regreso a v0 con |X(t_δ) − L_P|; (8) con p_dest. Conforme. Cubierto por `test_q_est`, `test_latches` y `test_return_route`. Desviación nueva en E3: solicitud 10
- [x] I4 Generar datos finales (4 productos) con `export.py` — Claude Code · `scripts/correr_experimentos.py` (1 234 s) → `web/public/data/` (61 corridas, 4 experimentos, 4 campañas, telemetría) + `docs/04_resultados_articulo/datos/`. Regenerado tras S2–S6, con la comparación del rechazo y la calibración estratificada. `scripts/explorar_frontera.py` rehecho con E3 en ambos modos
- [x] I6 Entregables documentales — Claude Code · `docs/01_revision_prisma/` (protocolo listo, búsqueda por ejecutar), `docs/02_modelo_matematico/`, `docs/03_arquitectura_hitl/`, `docs/04_resultados_articulo/` (informe final + borrador de artículo), `docs/03_arquitectura_hitl/calibracion_agente.md`
- [x] I5 Manual de usuario y README — Claude Code · `README.md` (instalación, simulación desde Python, reproducción, API, vistas del sitio, agente LLM, aviso de datos personales)

---

## 2. Dependencias entre tareas

```
A1 ─┬─> A2 ─┐
    └─> A3 ─┴─> A4 ─> A5 ─> A9 ─┬─> A10 ─> A11 ─> A14 ─> I4
            A6 ──────────┘      ├─> A12 ─────────┘
            A7 (no bloquea)     ├─> A13
            A8 ─────────────────┘   A15 ─> I2
W1 ─> W2 ─> W3 ─> W4 ─> W5 ─> {W6, W7, W8, W9, W10, W11} ─> W12 ─> W13 ─> I2
```

Histórico (reparto anterior a T-37, fases ya cerradas): W1–W12 se desarrollaron contra los mocks (§3.3), sin esperar al núcleo; la integración real solo necesitó A9 + A15 (o A14).

---

## 3. Contratos

Definidos en `sim_core/contracts.py` (validación con `desde_dict` / `desde_json`; serialización con `a_json`, que rechaza NaN/inf).

### 3.1 Mapa de contratos

| Contrato | Productor | Consumidor | Uso |
|---|---|---|---|
| `ConfigCorrida` | web / experiments | simulate | Parámetros de una corrida |
| `ResultadoCorrida` (`PuntoSerie`, `Evento`, `Indicadores`, `ParametrosProducto`) | simulate | web (Panel, Seguimiento, Sala), metrics | Serie temporal + indicadores |
| `ResumenCorrida` | export / api | web (tabla Corridas) | Lista liviana |
| `EstadoAgente` | strategies (E3) | agente LLM / sustituto | Entrada del agente |
| `RecomendacionAgente` | agente | strategies, web (Sala IA) | Salida del agente |
| `DecisionOperador` | strategies / **humano en la web** | simulate, trust, web | Registro de decisión |
| `ResultadoExperimento` (`CeldaExperimento`, `Estadistico`, `PruebaEscenario`, `ComparacionPar`) | experiments + stats | web (Experimentos) | Factorial 4×5×30 (E1, E2, E2R, E3) |
| `CampanaConfianza` (`ViajeConfianza`) | trust | web (Experimentos) | H3 |
| `MensajeTelemetria` | telemetry | web (pestaña Telemetría) | Emulación MQTT (Fase 3) |

Unidades: `_h` horas, `_km` km, `_c` °C, `_kg` kg, `_pct` 0–100, `_pp` puntos porcentuales; `q`, `q_est`, `confianza*`, `frac_*`, `valor_rel`, `indice_resiliencia` en 0–1.

### 3.2 API HTTP (`sim_core/api.py`, base `/api`)

| Método | Ruta | Cuerpo | Respuesta |
|---|---|---|---|
| GET | `/api/salud` | — | `{"ok": true, "version": "1.8.0"}` |
| POST | `/api/sesiones` | — | `SesionSala` (DL-04, contrato 1.8.0): `sesion_id` emitido por el servidor, que se envía después en la cabecera `X-Sesion-DesvioLab` |
| GET | `/api/parametros` | — | `ParametrosProducto[]` |
| POST | `/api/simular` | `ConfigCorrida` | `ResultadoCorrida` |
| GET | `/api/corridas?producto=&escenario=&estrategia=` | — | `ResumenCorrida[]` |
| GET | `/api/corridas/{run_id}` | — | `ResultadoCorrida` |
| GET | `/api/experimentos/{producto}` | — | `ResultadoExperimento` |
| GET | `/api/confianza/{producto}` | — | `CampanaConfianza` |
| POST | `/api/agente/recomendar` | `EstadoAgente` | `RecomendacionAgente` |
| POST | `/api/decision` | `DecisionOperador` + cabecera `X-Sesion-DesvioLab` | `ResultadoCorrida` re-simulada con todas las decisiones humanas registradas **en esa sesión** para esa corrida, una por ciclo y en orden (T-12, DL-04; sin sesión válida → 401). El servidor fija actor, escalamiento y aceptación. Repetir una decisión ya registrada es idempotente; una que no encaja con el siguiente ciclo → 422 sin registrarse |
| GET | `/api/telemetria/{run_id}` | — | `MensajeTelemetria[]` |

Errores: HTTP 422 con `{"error": "<mensaje de ContratoInvalido>"}` (los errores de validación de FastAPI se devuelven igual, con los mensajes unidos por ` · `); HTTP 409 con `{"error": "Otra configuración ya ocupa el identificador …"}` si una corrida nueva colisiona con el `run_id` de otra configuración ya guardada (`ColisionRunId`, FIX02; la guardada no cambia); HTTP 404 con `{"error": "No existe el recurso …"}` si el recurso no existe (`RecursoNoEncontrado`; cualquier otro error interno, incluido un `KeyError`, es HTTP 500 con `{"error": "Error interno del simulador"}` y la cabecera `X-Contract-Version`; desde T-17 la web muestra ese 500 como error en lugar de cargar los datos exportados). Desde T-07: `usar_llm=true` en `POST /api/simular` → 422 salvo con `DESVIOLAB_PERMITIR_LLM=1`; `replica ≤ 9999` (más → 422 por POST, 404 por GET); `error_reporte ∈ [−0,5; 0,5]`; `inicio_disrupcion_h ≤ tf_h` y `tau_h_h ≤ tf_h`. El gestor guarda como máximo 500 corridas en memoria (LRU). Toda respuesta lleva la cabecera `X-Contract-Version` (expuesta por CORS).

Desde DL-04: `POST /api/sala/preguntar` exige una `sesion_id` viva emitida por `POST /api/sesiones`; las decisiones viven en la sesión y la corrida canónica de `GET /api/corridas/{run_id}` no cambia nunca. Límites: cubeta de fichas por cliente (`DESVIOLAB_LIMITE_SOLICITUDES_MIN`, 300 por minuto; simular y decidir gastan 10, preguntar 5, crear sesión 20) → 429 con `Retry-After`; cuerpo > 64 KiB → 413; sin hueco de simulación en 30 s → 503; sesión ausente, inventada o expirada → 401.

### 3.3 Ejemplos JSON (válidos contra contracts.py 1.0.0 a 1.4.0; 1.3.0 y 1.4.0 solo añaden campos o valores opcionales; copiados como fixtures en `web/public/data/mock/` por `web/backend/generar_fixtures.py`)

**ConfigCorrida**
```json
{"producto": "fresa", "escenario": "D3", "estrategia": "E3", "semilla": 49, "replica": 7,
 "dt_h": 0.25, "tf_h": 72.0, "usar_llm": false,
 "q0": null, "inicio_disrupcion_h": null, "duracion_disrupcion_h": null,
 "tau_h_h": null, "confianza_inicial": null, "error_reporte": null}
```

**EstadoAgente** (bloqueo total: `q_est` miope = 0, pero con el reporte de vía el lote llegaría en 0,84)
```json
{"lote_id": "fresa-D3-E3-r007", "t_h": 2.5, "producto": "fresa",
 "q": 0.990, "q_est": 0.0, "q_est_reporte": 0.842, "q_en_pamplona": 0.987,
 "x_km": 75.0, "distancia_a_pamplona_km": 5.0, "distancia_a_bucaramanga_km": 125.0,
 "c_actual": 0.0, "temp_c": 4.0, "k_h": 0.004,
 "reporte_via": {"cierre_reportado": true, "t_inicio_h": 2.0, "duracion_estimada_h": 38.5, "capacidad_reportada": 0.0},
 "q_d": 0.75, "q_min_e": 0.70, "q_min_d": 0.50, "alpha": 0.70, "v0_kmh": 30.0}
```

**RecomendacionAgente**
```json
{"accion": "continuar", "valor_esperado_continuar": 0.842, "valor_esperado_desviar": 0.691,
 "justificacion": "El cierre se estima en 38,5 h. Esperando, la fresa llegaría a Bucaramanga con 84 % de calidad (≥ 70 %), lo que vale 0,84 del lote frente a 0,69 si se vende en Pamplona al 70 % del precio. Recomiendo continuar y reevaluar cada hora.",
 "confianza_agente": 0.78, "fuente": "sustituto", "modelo": null, "cache_hit": false, "t_h": 2.5}
```

**DecisionOperador**
```json
{"lote_id": "fresa-D3-E3-r007", "t_alerta_h": 2.5, "t_decision_h": 3.6,
 "accion_recomendada": "continuar", "accion_tomada": "continuar", "actor": "operador",
 "retardo_h": 1.1, "escalado": false, "motivo_escalamiento": null, "confianza_operador": 0.5,
 "aceptada": true}
```

**PuntoSerie** (un elemento de `ResultadoCorrida.serie`)
```json
{"t_h": 10.0, "x_km": 80.0, "y_km": 0.0, "inventario_kg": 1000.0, "entregado_kg": 0.0,
 "rescatado_kg": 0.0, "perdido_kg": 0.0, "s_e": 0.0, "s_r": 0.0, "q": 0.961, "q_est": 0.0,
 "c": 0.0, "temp_c": 4.0, "k_h": 0.004, "delta": 0, "phi": 0, "alerta": true, "valor_rel": 0.961}
```

**Indicadores**
```json
{"valor_recuperado_pct": 84.1, "desperdicio_pct": 0.0, "inventario_aprovechado_pct": 100.0,
 "perdida_calidad_pp": 15.9, "calidad_media": 0.841, "indice_resiliencia": 0.903,
 "destino_final": "bucaramanga", "hubo_desvio": false, "t_decision_h": 3.6,
 "desvio_innecesario": null, "acierto_recomendacion": true}
```

**ResumenCorrida**
```json
{"run_id": "fresa-D3-E3-r007", "producto": "fresa", "escenario": "D3", "estrategia": "E3",
 "replica": 7, "estado": "entregado", "valor_recuperado_pct": 84.1, "desperdicio_pct": 0.0,
 "indice_resiliencia": 0.903}
```

**CeldaExperimento**
```json
{"producto": "fresa", "escenario": "D3", "estrategia": "E2", "n": 30,
 "valor_recuperado_pct": {"media": 68.9, "de": 0.6, "ic95_inf": 68.7, "ic95_sup": 69.1, "mediana": 68.9},
 "desperdicio_pct": {"media": 0.0, "de": 0.0, "ic95_inf": 0.0, "ic95_sup": 0.0, "mediana": 0.0},
 "perdida_calidad_pp": {"media": 1.6, "de": 0.9, "ic95_inf": 1.3, "ic95_sup": 1.9, "mediana": 1.5},
 "indice_resiliencia": {"media": 0.69, "de": 0.01, "ic95_inf": 0.69, "ic95_sup": 0.70, "mediana": 0.69},
 "frac_entregado": 0.0, "frac_rescatado": 1.0, "frac_perdido": 0.0,
 "pct_desvios": 100.0, "pct_desvios_innecesarios": 100.0}
```

**PruebaEscenario**
```json
{"producto": "fresa", "escenario": "D3", "indicador": "valor_recuperado_pct",
 "friedman_chi2": 48.2, "friedman_p": 3.4e-11, "kendall_w": 0.80,
 "pares": [{"a": "E3", "b": "E2", "estadistico_w": 0.0, "p_ajustado_holm": 1.9e-6, "tamano_efecto_r": 0.87, "pct_gana_a": 93.3}]}
```

**ViajeConfianza** / **MensajeTelemetria**
```json
{"n": 12, "escenario": "D2", "confianza": 0.64, "accion_recomendada": "desviar", "aceptada": true, "acierto": true}
```
```json
{"lote_id": "fresa-D3-E3-r007", "t_h": 2.5, "x_km": 75.0, "lat": 7.402, "lon": -72.633,
 "temp_c": 4.0, "q": 0.990, "q_est": 0.0, "alerta": true, "humedad_pct": 91.0,
 "topico": "desviolab/lote/telemetria"}
```

> Los números de los ejemplos son **ilustrativos** (coherentes con CLAUDE.md §10), no resultados.

### 3.4 Traducción a TypeScript (Claude Code, en la misma tarea que cambia `contracts.py`)

```ts
export const CONTRACT_VERSION = "1.4.0";
export type ProductoId = "fresa" | "lechuga" | "res" | "pollo";
export type EscenarioId = "D0" | "D1" | "D2" | "D3" | "D4";
export type EstrategiaId = "E1" | "E2" | "E3";
export type Accion = "continuar" | "desviar";
// ... resto 1:1 con contracts.py; Optional[X] -> X | null; list[X] -> X[]; int/float -> number
```
La web verifica `version` de cada respuesta: si el **major** difiere de `CONTRACT_VERSION`, muestra un aviso en lugar de renderizar.

---

## 4. Archivos de datos que produce `export.py`

```
web/public/data/
├── indice.json                          # {"version", "generado", "productos": [...], "corridas": ResumenCorrida[]}
├── parametros.json                      # ParametrosProducto[]
├── corridas/{run_id}.json               # ResultadoCorrida (réplica 0 de cada producto×escenario×estrategia = 60 archivos, más fresa-D3-E3-r007 = 61)
├── experimentos/{producto}.json         # ResultadoExperimento
├── confianza/{producto}.json            # CampanaConfianza
└── telemetria/{run_id}.json             # MensajeTelemetria[] (una por corrida exportada: 61)
```
`web/public/data/mock/` lo genera `web/backend/generar_fixtures.py` (Claude Code); el resto de `web/public/data/` lo escribe solo `export.py` (no editar a mano).

---

## 5. Solicitudes entre agentes

| # | De → Para | Solicitud | Estado |
|---|---|---|---|
| 1 | Antigravity CLI → Claude Code | Integrar `docs/03_arquitectura_hitl/calibracion_agente.md` a partir de `calibrar_llm_vs_sustituto(n_corridas=15)` y ejecutar `export` (I4). | **Hecho**, con observación: el 15/15 usa el cliente determinista local, que llama al sustituto (acuerdo tautológico). Se documentó como verificación de canal; la calibración real queda pendiente (S4). |
| 2 | Claude Code → Antigravity CLI | **Desviación de `CLAUDE.md` §3.8 en E3:** `strategies.py` cierra el ciclo tras la primera decisión (`ciclo_cerrado`) y no actualiza la recomendación pendiente si llega un reporte de cierre durante τ_H. Debe reinvocar al agente como máximo cada hora mientras la alerta siga activa y δ = 0, y reemplazar una recomendación pendiente si cambia el reporte de vía. Caso de prueba: fresa D3 E3, semilla 42, r = 0, `q0=0.75`, `duracion_disrupcion_h=36`, `tf_h=200` (hoy se pierde el 100 %). Agregar una prueba. | **Hecho** — Antigravity CLI · `sim_core/strategies.py`, `tests/test_reproducibility.py` (`test_e3_actualiza_recomendacion_pendiente_y_reinvoca_con_q0_reducido`: lote rescatado en Pamplona con 0 % de desperdicio y > 69 % de valor recuperado). |
| 3 | Claude Code → Antigravity CLI | Parametrizar la **semántica del rechazo** del operador en E3: `"contraria"` (actual) vs `"statu_quo"` (mantener el destino). Exponerla en `simular(..., rechazo=...)` sin cambiar el contrato (valor por defecto = actual) y registrar el supuesto en `params.py`. | **Hecho** — Antigravity CLI · `sim_core/params.py` (`ModoRechazoOperador`, `MODO_RECHAZO_OPERADOR_DEFAULT = "contraria"`, `# SUPUESTO:`), `sim_core/strategies.py`, `sim_core/simulate.py` (`simular(..., rechazo=...)`), `tests/test_reproducibility.py` (`test_semantica_rechazo_operador_contraria_vs_statu_quo`). |
| 4 | Claude Code → Antigravity CLI | `calibrar_llm_vs_sustituto` debe aceptar una lista explícita de `EstadoAgente` (casos estratificados: 5 continuar, 5 desviar, 5 límite; ver `docs/03_arquitectura_hitl/calibracion_agente.md` §4). | **Hecho** — Antigravity CLI · `sim_core/experiments.py` (`calibrar_llm_vs_sustituto(..., estados=...)`, `construir_estados_calibracion_estratificados` con 5 continuar, 5 desviar y 5 límite con `|VE_cont − VE_desv| < 0,05`, más `kappa_cohen`, `mae_ve_continuar`, `mae_ve_desviar`, `tasa_fallback_sustituto`). |
| 5 | Claude Code → Antigravity CLI | `test_vensim.py`: el CSV de referencia lo generó el propio simulador y usa la semilla 42 (k_ref y Ea muestreados). Agregar una opción de corrida **nominal** (sin muestreo) y una prueba contra `tests/fixtures/vensim/referencia_vensim_nominal.csv` cuando exista (`docs/02_modelo_matematico/guia_vensim.md` §6). Renombrar el CSV actual como prueba de regresión. | **Hecho** — Antigravity CLI · `sim_core/disruptions.py` (`muestrear_corrida(..., nominal=True)`), `sim_core/simulate.py` (`simular(..., nominal=True)`), `tests/fixtures/vensim/regresion_sim_core_e1_e2.csv`, `tests/test_vensim.py` (`test_modo_nominal_sin_muestreo_es_independiente_de_semilla`, `test_regresion_sim_core_e1_y_e2`, `test_contraste_vensim_nominal_cuando_exista`). |
| 6 | Claude Code → Antigravity CLI | `analisis_sensibilidad`: el barrido de `Q_d` corre en D2, donde nunca hay alerta (resultado plano). Moverlo a D3 y agregar el barrido con `q0` reducido. | **Hecho** — Antigravity CLI · `sim_core/experiments.py` (`analisis_sensibilidad`: `Q_d` movido a D3 + barridos `Q_d_q0_reducido` con `q0=0.78` y `q0` en `{0.75, 0.80, 0.90, 1.00}` en D3). |
| 7 | Claude Code → Codex CLI | **`npm run build` falla** con katex 0.16.11: `"renderToString" is not exported by "node_modules/katex/dist/katex.mjs"` (`src/views/Modelo.tsx:2`). Corrección verificada en una copia: `import katex from 'katex'; const { renderToString } = katex;` (con ella `tsc --noEmit` y `vite build` pasan). | **Hecho** — importación por defecto, KaTeX 0.19.1 con sus tipos y carga diferida de Modelo. Build y renderizado de ecuaciones verificados. |
| 8 | Claude Code → Codex CLI | El mapa base `https://basemaps.cartocdn.com/{dark_all,light_all}/…` devuelve teselas con la marca de agua **"API KEY REQUIRED"**: el respaldo local no se activa porque la imagen sí carga. Cambiar a un proveedor sin clave (p. ej. teselas OSM estándar con atribución) o detectar el caso y usar el esquema local del corredor. | **Hecho** — base local del corredor con zoom, centrado y posición del lote. |
| 9 | Claude Code → Codex CLI | La etiqueta de origen (`Panel.tsx:25`, `Experimentos.tsx:48`) muestra **"Datos de ejemplo"** cuando los datos vienen de la API real (`origen === 'api'`). Solo `mock` debería decir "ejemplo"; `api` → "Simulador en vivo" y `exportado` → "Datos exportados". | **Hecho** — etiquetas «Simulador en vivo» y «Datos exportados» verificadas en ambos modos. |
| 10 | Claude Code → Claude Code (antes Antigravity CLI; reasignada en T-37) | **E3 no vuelve a consultar al operador tras un rechazo.** En `strategies.py`, `requiere_nueva_decision` solo se activa si cambia la acción recomendada o el `ReporteVia`. Si el operador rechaza un "desviar" correcto, el agente reinvoca cada hora con la misma recomendación, pero no se abre otra decisión y el lote llega a Bucaramanga con Q < Q_min,E. Explica el 3–20 % de desperdicio de E3 en la exploración (informe §4.5, L10). Caso reproducible: fresa D3 E3, semilla 44, r = 2, `q0=0.75`, `duracion_disrupcion_h=72`, `tf_h=200`, `confianza_inicial=0.0`, `rechazo="statu_quo"`. El operador rechaza "desviar" a t = 3,57 h y la siguiente decisión es a t = 75,57 h, cuando el lote ya está perdido (valor 0 %). Propuesta (a validar contra `CLAUDE.md` §6 antes de implementarla): abrir una nueva decisión cuando la acción vigente lleve a pérdida (`VE` de la acción tomada = 0 y `VE` de la alternativa > 0), como máximo una por hora, y **escalar al supervisor tras un segundo rechazo** de la misma recomendación. Con esa regla, el caso anterior debe terminar rescatado. Agregar la prueba. Si se adopta, Claude Code registra la regla en `CLAUDE.md` §6. | Hecha en T-03 (t03a + t03b), revisión pendiente. El caso termina `rescatado` con 68,4 % en ambos modos de rechazo (`tests/test_e3.py`). |
| 11 | Antigravity CLI → Claude Code | **Fallo E2E F-01 (lote 2): `404 /favicon.ico` en consola.** En cada carga inicial o recarga (F5) en `vite preview`, Chromium registra `Failed to load resource: the server responded with a status of 404 (Not Found)` para `/favicon.ico`, porque `web/frontend/index.html` no declara `<link rel="icon">` y no existe `web/public/favicon.ico`. Incumple el criterio de 0 errores de consola de `PLAN_QA_E2E.md` §0. Ver `web/frontend/e2e/reportes/2026-11-24_lote2_E2E.md` §4. | **Hecha** en FIX11 (`web/public/favicon.svg` y `<link rel="icon">`). Verificada en el lote 2b: F-01 PASA (favicon HTTP 200, cero 404 y cero errores de consola). |
| 12 | Antigravity CLI → Claude Code | *(Observación menor, F-12 paso 2, lote 2.)* `ausente()` (`web/frontend/src/api/datos.ts`) trata cualquier 404 como ausencia de API, aunque traiga `X-Contract-Version`. Con la API activa, `/seguimiento/no-existe` cae a `/data/corridas/no-existe.json` (HTML de la SPA) y muestra `"Respuesta sin datos JSON."` en lugar de `"No existe el recurso no-existe"`. | **Hecha** en FIX08. Verificada en el lote 2b: Codex CORREGIDO y F-12 PASA (el 404 de la API muestra su mensaje). |
| 13 | Antigravity CLI → Claude Code | **Fallo E2E S-05 (T-47): el contexto del asistente no avanza tras la última decisión humana.** En `web/frontend/src/views/Sala.tsx:45-47, 105-107`, cuando ya no quedan ciclos pendientes (`ciclo === undefined`), `instante` cae en `rec?.t_h` (`ultimaHumana.t_alerta_h`) y `preguntarSala` envía ese instante en vez de `lote.config.tf_h`; en `fresa-D3-E3-r007` tras decidir los 2 ciclos, `t_h` queda congelado en `30,653 h` con solo `1` decisión en el contexto. Ver `web/frontend/e2e/reportes/2026-11-26_t47_t48_E2E.md`. | **Hecho** (DL-16, H-10, `5118d5b`): el instante del contexto es `t_alerta_h` del ciclo pendiente o `tf_h` sin ciclo; el servidor además lo limita (`preguntar_sala`). E2E S-05 por repetir |
| 14 | Antigravity CLI → Claude Code | **Fallo E2E S-07 (T-48): falso escalamiento a `supervisor` (`a_menos_de_10km_pamplona`) cuando `x_km >= 80`.** `web/frontend/src/views/Sala.tsx:49, 52, 166` evalúa `Math.abs(L_P_KM - x_km) < 10` sin exigir `x_km < L_P_KM` (como `sim_core/strategies.py:558`), por lo que en `pollo-D3-E3-r002` ciclo 1 (`x=80,0 km`) el 2.º rechazo humano queda `actor="supervisor", escalado=true, aceptada=false` y en `fresa-D3-E3-r007` ciclo 1 (`x=80,33 km`) muestra `supervisor (rechazó la recomendación)` y `Escalado` en Seguimiento. Ver `web/frontend/e2e/reportes/2026-11-26_t47_t48_E2E.md`. | **Hecho** (DL-16, H-11, `5118d5b` y `ae4adb2`): la Sala solo marca cercanía con `X < L_P` a ≤ 10 km y el servidor fija actor y escalamiento. E2E S-07 por repetir |
| 15 | Claude Code → Antigravity CLI | **`web/frontend/e2e/s01_s07_sala.mjs` debe crear una sesión** (`POST /api/sesiones`) y enviar `X-Sesion-DesvioLab` en `POST /api/decision`; las lecturas de `GET /api/corridas/{run_id}` tras decidir ya devuelven la corrida canónica, así que la corrida reanudada se toma de la respuesta de `/api/decision` (DL-04, contrato 1.8.0). Repetir S-01..S-07. | **Hecho** (`rc.3`/`rc.4`, 23/23; ampliado en `AG-DEV-02` a **25/25** con S-23 y S-24 y soporte `DESVIOLAB_E2E_OUT`) |

## 6. Bitácora

| Fecha | Agente | Nota |
|---|---|---|
| 2026-11-19 | Claude Code | Andamiaje inicial, CLAUDE.md, DISENO_UI.md, contracts.py 1.0.0, este tablero. |
| 2026-11-19 | Claude Code | Fase 0 cerrada: .gitignore, pyproject.toml, repo git (rama `main`, sin commits), figuras en `web/public/img/` (Codex: solo lectura, úsalas en la vista Modelo). Instalar: `pip install -e ".[api,dev]"`. |
| 2026-11-19 | Antigravity CLI | Fase A (A1–A17) y Fase T (T1–T11 + `test_units.py`) completadas en `sim_core/` y `tests/`. 12 módulos de prueba (109 casos parametrizados) pasando en verde: Arrhenius (§4), ecuación (7') sin división por cero, balance de masa (`< 1e-9·I0`), condiciones extremas, vida útil, convergencia RK4 (`dt` vs `dt/2` `< 1 %`), latches, regreso tras Pamplona a `v0`, contratos JSON (§3.3), reproducibilidad byte a byte, contraste Vensim, LMM (`statsmodels`), calibración y sensibilidad. |
| 2026-11-19 | Claude Code | Respaldo `745da90` (sim_core, tests, TABLERO). Entorno `.venv` con el Python 3.11 de Windows: 109/109 pruebas en verde. Experimentos completos (`scripts/correr_experimentos.py`, 498 s; `scripts/explorar_frontera.py`). Hallazgos: 0 % de desperdicio en las 1 800 corridas; solo D3 discrimina; E2 desvía de más (100 % innecesario). Se registran las solicitudes 2–6. Entregables en `docs/01_…04_`. |
| 2026-11-19 | Antigravity CLI | Resueltas las solicitudes 2–6 de §5: (S2) reevaluación horaria en E3 con `δ = 0` y reemplazo inmediato de recomendación pendiente al cambiar `ReporteVia` durante `τ_H`; (S3) semántica del rechazo `"contraria"` vs `"statu_quo"` en `simular(..., rechazo=...)` y `# SUPUESTO:` en `params.py`; (S4) `calibrar_llm_vs_sustituto(..., estados=...)` con 15 casos estratificados (5 continuar, 5 desviar, 5 límite) y `kappa_cohen`; (S5) modo `nominal=True` sin muestreo en `simular()`, CSV renombrado a `regresion_sim_core_e1_e2.csv` y prueba `test_contraste_vensim_nominal_cuando_exista`; (S6) barrido de sensibilidad de `Q_d` en D3 + `Q_d_q0_reducido` y `q0`. 113 pruebas en verde. |
| 2026-11-20 | Claude Code | **Fase I cerrada (I1–I6).** Pruebas: 112 aprobadas y 1 omitida (Vensim nominal sin CSV). Experimentos regenerados: `correr_experimentos.py` (1 234 s) y `explorar_frontera.py` con E3 en ambos modos de rechazo. Resultados nuevos: (a) con rechazo `statu_quo`, E3 = E1 en D3 (fresa, lechuga, res) y gana a E2 en el 97–100 % de las réplicas; (b) en la frontera, E3 ya no pierde el lote (antes 21 %); ahora 53–67 % frente a 69 % de E2, por el rechazo sin nueva consulta (solicitud 10); (c) calibración estratificada 15/15 con κ = 1, solo de canal, sin LLM real. Documentos actualizados: `docs/04_resultados_articulo/`, `docs/calibracion_agente.md`, `docs/02_…/modelo_matematico.md`, `docs/03_…/protocolo_hitl.md`, `CLAUDE.md` §6 y §11, y `README.md`. Solicitudes 7–9 a Codex (build de katex, teselas CARTO con "API KEY REQUIRED", etiqueta de origen). |
| 2026-11-20 | Codex CLI | W13 y solicitudes 7–9 cerradas. `npm install` y `npm run build` con Node 24.22.0 y npm 11.19.1. Chrome verificó el build con Uvicorn y con la API detenida. Panel mostró las corridas reales, Seguimiento reprodujo la serie y la telemetría, Experimentos cargó el factorial y las campañas de los cuatro productos, y Modelo mostró los parámetros, las dos figuras y las ecuaciones. En Sala IA, aceptar en fresa-D3-E3-r007 entregó en Bucaramanga con 86,2 % de valor recuperado y rechazar rescató en Pamplona con 69,0 %. Verificados el escalamiento a las 2 h, la aplicación de la primera recomendación en una corrida con varias y la actualización en Panel y Seguimiento. Pytest dio 112 aprobadas y 1 omitida por falta del CSV nominal de Vensim. |
| 2026-11-24 | Codex CLI | T-01 entregada en `t01-versionar-web`: verificación en un clon limpio con PowerShell (`npm ci`, `npm run build`, `pytest -q`, `ruff check web/backend`, arranque de Uvicorn) y corrección de los seis hallazgos de ruff en `5241288`. Procedimiento y resultados: `auditoria/revisiones/T-01_versionar_web.md` (trasladados desde este tablero en T-33). |
| 2026-11-24 | Claude Code | T-01 revisada e integrada en `main` (`3876c4a`). T-32 (finales de línea) queda antes de T-02. |
| 2026-11-24 | Claude Code | `t18a-documentacion` integrada en `main` (`3a97678`): T-33, T-29, T-30, T-31, T-28 y T-18 en parte (pendientes en `auditoria/BACKLOG_MEJORAS.md`, T-18). Nueva T-34: la incertidumbre de `k_ref`/`Ea` no está implementada. |
| 2026-11-24 | Claude Code | **Contrato 1.1.0** (t34a): `ResultadoCorrida.parametros` lleva los `k_ref_h` y `ea_kj_mol` usados en la corrida (regla en `CLAUDE.md` §5). Sin cambio de forma; la web solo compara la versión mayor. Codex: actualizar `contracts.ts` a 1.1.0 en t34b. |
| 2026-11-24 | Claude Code | **Contrato 1.2.0** (t02a): `run_id`/`lote_id` con sufijos `-s{semilla}` y `-x{hash8}` para corridas no canónicas (`CLAUDE.md` §5). Sin cambio de forma. El ejemplo `ConfigCorrida` de §3.3 pasa a semilla 49 (réplica 7). `contracts.ts` se actualiza a 1.2.0 en t02b. |
| 2026-11-24 | Claude Code | **T-07** integrada: la API rechaza `usar_llm=true` (422) salvo con `DESVIOLAB_PERMITIR_LLM=1`, limita la memoria a 500 corridas (LRU) y la réplica a 9999, valida `error_reporte`, `inicio_disrupcion_h` y `tau_h_h`, y distingue 404 (`RecursoNoEncontrado`) de 500. Contrato sin cambios (1.2.0). |
| 2026-11-24 | Claude Code | **Contrato 1.3.0** (T-10): `ComparacionPar.p_ajustado_holm` admite `null`; `ComparacionPar` y `PruebaEscenario` ganan `motivo_sin_p` (opcional). Cambio compatible: los JSON exportados con 1.x siguen validando. `contracts.ts` se actualiza en la misma tarea. |
| 2026-11-24 | Claude Code | **t34b** integrada: la dinámica del lote usa `k_ref` y `Ea` muestreados por réplica; E2/E3 deciden con la cinética nominal (`conocer_cinetica=False`). Contrato sin cambios (1.3.0). Los datos exportados cambiarán en T-36. |
| 2026-11-24 | Claude Code | **Contrato 1.4.0** (t03a): `DecisionOperador.motivo_escalamiento` admite `"segundo_rechazo"`. Regla de re-consulta de E3 en `CLAUDE.md` §6 (solicitud 10). |
| 2026-11-24 | Claude Code | **T-03** integrada: E3 reabre la decisión cuando continuar ya no tiene valor y el segundo rechazo consecutivo pasa al supervisor (`"segundo_rechazo"`). Solicitud 10 cerrada a falta de revisión. Los resultados exportados cambiarán en T-36. |
| 2026-11-24 | Claude Code | **T-12** integrada: la Sala IA admite una decisión humana por ciclo de E3, en orden; tras cada una muestra el siguiente ciclo pendiente. Las recomendaciones se agregan al historial. Contrato sin cambios (1.4.0). |
| 2026-11-24 | Claude Code | **T-17** integrada: Vitest (11 pruebas) para el respaldo API → exportados, la versión incompatible y `kmActual`; error boundary en la App; un 5xx del simulador ya no carga datos exportados en silencio. |
| 2026-11-25 | Claude Code | **T-36** integrada: datos regenerados (`usar_llm=false`, árbol limpio en `fde365e`) y cierre documental. Cambios en los resultados: `auditoria/revisiones/T-36_comparativa.md` e `informe_final.md` §4.7. Punto de control 3: revisión de Codex (lote 4) y E2E completo de Antigravity. |
| 2026-11-25 | Claude Code | Lote 4: reportes de Codex y Antigravity (E2E completo 14/14) confirmados; T-09, T-10 (FIX12), T-13 y T-15 revisadas. FIX13 parte 3, FIX14 y FIX15 integradas; el agente falla ex post en 1 de 120 corridas del diseño (pollo/D3/r17) y H3 sigue sin contrastarse (`informe_final.md` §4.8). Resoluciones en `auditoria/revisiones/2026-11-25_resoluciones_lote4.md`. |
| 2026-11-25 | Claude Code | Lote 4b: verificación de Codex confirmada (r017, recuentos y FIX14 correctos). FIX13 definitivo (`sanear_url`, única función para logs y errores) y FIX16 (H1 rechazada en el diseño con apoyo descriptivo en 31/48 celdas; H2 parcial; H3 no contrastada; `auditoria/PARA_LA_TUTORA.md`). Resoluciones en `auditoria/revisiones/2026-11-25_resoluciones_lote4b.md`. Sin etiqueta v1.0 hasta la verificación final de Codex. |
| 2026-11-25 | Claude Code | **Cierre v1.0.** Verificación final de Antigravity confirmada (`revision: final`): FIX13, pruebas y web CORRECTO; FIX16 con dos imprecisiones de redacción, corregidas en FIX17 (desperdicio de E3 con "statu quo", «0 % de la rígida» en las 31 celdas) junto con dos más halladas en el barrido (§4.7 del informe y la regla de las 28 celdas del artículo). FIX13, FIX14, FIX15, FIX16, FIX17, T-06, T-36 y el cierre documental, revisados. Etiqueta `v1.0`. |
| 2026-11-25 | Claude Code | FIX18 (solo documentación): semillero GIDAC y docente Jesus Enrique Duran en CLAUDE.md, README, informe, artículo, documento para el docente, protocolo PRISMA, backlog, plan y validación. |
| 2026-11-26 | Claude Code | T-46: Q0 ~ U(0,80; 0,90), Q0 nominal 0,85 y rechazo «statu quo» como caso principal (documento de ajustes del 16-nov-2026). Regeneración completa desde un árbol limpio; evidencia de T-36 conservada y reproducida byte a byte; sensibilidad «lote recién cosechado». Comparativa y lista de revisión para Codex y Antigravity en `auditoria/revisiones/T-46_comparativa.md` §8. T-43 sigue abierta. |
| 2026-11-26 | Claude Code | T-47: asistente conversacional de la Sala IA (`POST /api/sala/preguntar`, contrato 1.5.0), separado del agente de decisión; contexto solo con lo que el operador sabe en el ciclo pendiente; OpenAI o Gemini (compatibilidad OpenAI); bloqueado salvo `DESVIOLAB_PERMITIR_CHAT=1`; «Modo sin IA» identificado. Calibración real preparada, sin ejecutar. Flujos E2E para Antigravity en el resumen de la tarea. |
| 2026-11-26 | Claude Code | FIX19: con el `.env` real (Gemini) ya configurado, `tests/conftest.py` borra claves y permisos en cada prueba y bloquea la red. |
| 2026-11-26 | Claude Code | **Contrato 1.6.0** (T-48): `DecisionOperador.aceptada`. La Sala aplica el rechazo «statu quo»: rechazar «continuar» no desvía y rechazar «desviar» mantiene la ruta y vuelve a consultar. Corrige `ViajeConfianza.aceptada` en 6 viajes. Mock sin regenerar (desfasado desde T-46). |
| 2026-11-26 | Claude Code | T-49: calibración con `gemini-3.1-flash-lite`: 7/15 (47 %), κ = 0, no superada (el LLM ignora `q_est_reporte` y desvía siempre). Costo real USD 0 (nivel gratuito; corregido en T-51). **Pendiente de decisión del equipo:** otro modelo, prompt revisado o reportar tal cual (`docs/calibracion_agente.md` §6.4). |
| 2026-11-26 | Claude Code | T-51: preregistro de la segunda calibración (`gemini-4-carbon`). Ejecución bloqueada por HTTP 429: nivel gratuito, cupo 0 para ese modelo. Sin costo. T-49 tampoco tuvo costo real (nivel gratuito). **Decisión pendiente:** activar la facturación o hacer un preregistro nuevo. |
| 2026-11-26 | Claude Code | T-51 cerrada (decisión del equipo): opción 2 preregistrada y no ejecutada, pasa a T-52. Costo de T-49 corregido a USD 0. Las sesiones piloto con el asistente con LLM requieren facturación activa (protocolo HITL §8). |
| 2026-11-27 | Claude Code | T-53: entregables APA 7 (`scripts/generar_documentos.py`: informe, artículo, documento para el docente, adenda y anexos) y redacción del lote 5 (I8–I10, M4–M7). Hallazgos de código del lote 5 abiertos. |
| 2026-12-03 | Claude Code | T-54: reorganización de carpetas. Tablero y diseño UI en `docs/gestion/` (con `referencias_ui/`), calibración en `docs/03_arquitectura_hitl/`, entregables en `docs/05_entregables/`, material local en `material/` (no versionado). Índices de `docs/` y `auditoria/`; rutas antiguas en `auditoria/revisiones/T-54_mapa_rutas.md`. El código no se movió. |
| 2026-12-03 | Claude Code | T-55: B1 (el asistente no ve la resolución inmediata del ciclo pendiente) e I2 (la Sala no muestra indicadores finales ni la muestra posterior mientras hay un ciclo por decidir). |
| 2026-12-03 | Claude Code | T-56: E2R entra al diseño principal (4 estrategias; Friedman k = 4, Holm m = 6, LMM con E2R) y A_n pasa a ex ante (cuadratura determinista sobre ε, z_k y z_E). El A_n ex post se publica para comparar. Contrato 1.7.0. Solo se regeneró r007; el resto de los datos se regenera en T-58. 374 pruebas aprobadas y 1 omitida. |
| 2026-12-03 | Claude Code | T-57: cinco extensiones activables de §5.1, todas SUPUESTOS apagados por defecto (idénticas byte a byte al caso base), más los pesos de escenarios. Fuera de `ConfigCorrida`: sin cambio de contrato ni de `run_id`. 399 pruebas aprobadas y 1 omitida. |
| 2026-12-03 | Claude Code | T-58: regeneración completa desde un árbol limpio (`d67cc1e`, usar_llm=false): factorial 4 × 5 × 4 × 30 (2 400 corridas), campañas, OAT, extensiones, valor ponderado, frontera (80 celdas, 12 000 corridas) y las dos sensibilidades «recién cosechado». Informe, artículo v0.8, adenda, documento para el docente, anexo V&V y README reescritos con los CSV nuevos. Web: vida útil remanente en Seguimiento y Sala; barras y selector a 4 columnas. 400 pruebas (399 + 1 omitida), Vitest 20, ruff, lint, typecheck y build en verde. |
| 2026-12-03 | Claude Code | T-59: scripts/simulink/construir_diagrama_desviolab.m construye el diagrama de bloques en Simulink (ode4, dt = 0,25 h, caso nominal E1/E2; sin E2R, E3 ni bisección). **No se ha ejecutado** (sin MATLAB en el equipo de desarrollo). esquema_bloques.py dibuja el esquema equivalente (PNG en docs/02_modelo_matematico/figuras/ y web/public/img/), que la vista Modelo y modelo_matematico.md §3.2 muestran mientras no exista diagrama_bloques_simulink.png. modelo_matematico.md también documenta E2R, A_n ex ante, la vida útil remanente y las extensiones. |
| 2026-12-04 | Claude Code | T-60: publicación. Repositorio privado en GitHub (Student Pack: Pages desde privado), web en GitHub Pages (subruta /DesvioLab/, 404.html) y API en Render gratuito (render.yaml, sin claves, CORS por DESVIOLAB_CORS_ORIGENES, 200 corridas en memoria). La web resuelve rutas con BASE_URL y VITE_API_URL y, con la API dormida, usa los exportados un minuto mientras la despierta. Corrige que un run_id E2R no se simulara bajo demanda (404). 407 pruebas (+1 omitida), Vitest 23. |
| 2026-12-04 | Claude Code | T-61: el asistente de la Sala del servidor de Render usa Gemini (gemini-3.1-flash-lite) en el nivel gratuito, en un proyecto sin facturación; clave solo en el panel de Render (sync: false). usar_llm sigue bloqueado. No apto para sesiones con participantes (L11). |
| 2026-12-08 | Claude Code | Programa de consolidación v1 (rama `chore/desviolab-v1-consolidacion`, sin push): DL-01, DL-04 a DL-07, DL-09, DL-11, DL-12 y DL-16 parcial. **Contrato 1.8.0** (`SesionSala`). Pruebas: 527 aprobadas, 9 omitidas y 5 xfail; Vitest 27. Solicitudes 13 y 14 resueltas; nueva solicitud 15 para el E2E. Estado completo en `docs/gestion/PROJECT_STATE.md`. |
| 2026-12-09 | Claude Code | Cierre de `v1.0.0-rc.4` y publicación `DL-19` (`da06e4a` en `main`, GitHub Pages + Render): restauración visual `DL-16R`, fuentes locales Urbanist/Inter/JetBrains Mono, corrección `AS-01R` en producción (`--no-proxy-headers` y `cf-connecting-ip`). E2E 23/23. |
| 2026-12-10 | Antigravity | **Programa `AG-DEV-01`..`04` (`v1.0.0-ag1`, local, sin push/merge):** Antigravity asume desarrollo principal (`ADR-08`) con diseño visual `DL-16R` congelado (`ADR-07`). Resueltos/mitigados todos los hallazgos ejecutables `AG-H001..H024`; huella ampliada `366bfa29...` idéntica (375/375), Vitest 5 (`0` vulns npm), E2E **25/25**, regresión visual CDP **70/70** y mapa **0 px²**. Paquete de auditoría externa para Claude Code en `AUDITORIA_EXTERNA_CLAUDE.md` y `AUDITORIA_CIERRE_ANTIGRAVITY/`. |
