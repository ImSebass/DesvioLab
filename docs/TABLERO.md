# TABLERO.md — Coordinación de trabajo en paralelo

> Leyenda: `[ ]` pendiente · `[~] (Agente)` en curso · `[x]` hecho (+ archivos) · `[!]` bloqueado (+ motivo).
> Reglas completas en `CLAUDE.md` §9. Resumen: cada agente escribe **solo** en su carpeta; lo que cruza la frontera es `sim_core/contracts.py` (versión actual **1.0.0**).

| Agente | Carpeta | Fuente de verdad |
|---|---|---|
| **Claude Code** (arquitecto / integrador) | `CLAUDE.md`, `docs/`, `sim_core/contracts.py` | Propuesta Final.docx |
| **Antigravity CLI** (simulación) | `sim_core/` (salvo contracts), `tests/` | `CLAUDE.md` §2–§8 |
| **Codex CLI** (web) | `web/` | `docs/DISENO_UI.md` + este archivo §3 |

---

## 1. Checklist

### Fase 0 — Andamiaje (Claude Code)
- [x] Estructura `docs/ sim_core/ tests/ web/` — Claude Code
- [x] `CLAUDE.md` (ecuaciones, (7') sin división por cero, productos, D0–D4, E1–E3, reglas) — Claude Code
- [x] `docs/DISENO_UI.md` (a partir de Referencia1–4) — Claude Code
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
- [x] A16 Calibración LLM vs sustituto (15 corridas, acuerdo ≥ 80 %) → `docs/calibracion_agente.md` (pedir a Claude Code que lo integre) — Antigravity CLI · `sim_core/experiments.py` (`calibrar_llm_vs_sustituto`), solicitud registrada en §5
- [x] A17 Análisis de sensibilidad (Q_d, α, τ_H, τ_C, C_0, τ_W, ε, dt) — Antigravity CLI · `sim_core/experiments.py` (`analisis_sensibilidad`)

### Fase T — Pruebas (Antigravity CLI) — ver `CLAUDE.md` §8
- [x] T1 `test_arrhenius.py` · T2 `test_q_est.py` (c = 0, X ≥ L) · T3 `test_mass_balance.py` · T4 `test_extremes.py` — Antigravity CLI · `tests/test_arrhenius.py`, `tests/test_q_est.py`, `tests/test_mass_balance.py`, `tests/test_extremes.py`, `tests/test_units.py`
- [x] T5 `test_shelf_life.py` · T6 `test_convergence.py` · T7 `test_latches.py` · T8 `test_return_route.py` — Antigravity CLI · `tests/test_shelf_life.py`, `tests/test_convergence.py`, `tests/test_latches.py`, `tests/test_return_route.py`
- [x] T9 `test_contracts.py` (incluye validar los JSON de ejemplo de §3.3 de este archivo) · T10 `test_reproducibility.py` — Antigravity CLI · `tests/test_contracts.py`, `tests/test_reproducibility.py`
- [x] T11 (opcional) `test_vensim.py` contra CSV de Vensim PLE en `tests/fixtures/vensim/` — Antigravity CLI · `tests/test_vensim.py`, `tests/fixtures/vensim/referencia_fresa_d2_e1_e2.csv`

### Fase W — Sitio web (Codex CLI) — ver `docs/DISENO_UI.md`
- [x] W1 Scaffold Vite + React + TS en `web/`; fuentes Urbanist, Inter, JetBrains Mono; `tokens.css` claro/oscuro — Codex CLI · web/frontend/package.json, vite.config.ts, src/styles/tokens.css
- [x] W2 `web/src/types/contracts.ts`: traducción 1:1 de `contracts.py` (mismos nombres de campo; Literal → unión de strings; Optional → `| null`) — Codex CLI · web/frontend/src/types/contracts.ts
- [x] W3 Mocks en `web/public/data/mock/` copiando los ejemplos de §3.3 (y un `corrida_*.json` sintético con ~300 puntos) — Codex CLI · web/public/data/mock/, web/backend/generar_fixtures.py
- [x] W4 Capa de datos `web/src/api/`: primero `fetch('/api/...')`, si falla → `public/data/` → `public/data/mock/` — Codex CLI · web/frontend/src/api/datos.ts, web/backend/main.py, mock.py
- [x] W5 Shell: `TopNav`, `Sidebar`/`RunConfigPanel`, `ThemeToggle`, enrutador (Panel, Seguimiento, Experimentos, Sala IA, Modelo) — Codex CLI · web/frontend/src/components/Shell.tsx, App.tsx
- [x] W6 Vista **Panel** (Ref 1) — Codex CLI · web/frontend/src/views/Panel.tsx, src/components/Graficas.tsx, TablaCorridas.tsx
- [x] W7 Vista **Seguimiento** (Ref 2) con reproducción temporal sincronizada y `CapacityTimeline` — Codex CLI · web/frontend/src/views/Seguimiento.tsx
- [x] W8 `CorridorMap` (Leaflet) + `web/src/data/corredor.geojson` (km 80 = Pamplona, km 200 = Bucaramanga) — Codex CLI · web/frontend/src/components/MapaCorredor.tsx, src/data/corredor.geojson, web/backend/geografia.py · implementación nativa SVG con teselas CARTO y respaldo local
- [x] W9 Vista **Experimentos** (Ref 3): barras píldora, dona con IR, listas, heatmap 3×5, estadística, campaña de confianza — Codex CLI · web/frontend/src/views/Experimentos.tsx, src/components/Graficas.tsx
- [x] W10 Vista **Sala IA** (Ref 4): chat, `RecommendationCard`, Aceptar/Rechazar → `POST /api/decision`, contador de escalamiento — Codex CLI · web/frontend/src/views/Sala.tsx, src/api/datos.ts, web/backend/main.py
- [x] W11 Vista **Modelo**: ecuaciones con KaTeX, figuras, tabla de productos — Codex CLI · web/frontend/src/views/Modelo.tsx, web/public/img/ (figuras existentes)
- [x] W12 Responsive (≥1280 / 768–1279 / <768), accesibilidad (§9 de DISENO_UI), estados cargando/vacío/error — Codex CLI · web/frontend/src/styles/, src/components/ui.tsx · Chromium 320–1440 px
- [!] W13 Build estático (`npm run build`) funcional sin backend (solo `public/data/`) — Codex CLI · Vite no está en caché y el entorno bloquea el registro npm. Vista estática de verificación probada en Chromium con la API deshabilitada.

### Fase I — Integración y cierre (Claude Code)
- [ ] I1 Revisar que `contracts.ts` ≡ `contracts.py` (campos, opcionalidad, enums)
- [ ] I2 Prueba extremo a extremo: `simular` → `api` → web muestra la corrida fresa-D3-E3
- [ ] I3 Revisión de código de ecuaciones vs `CLAUDE.md` §3 (en especial (7'), latches, regreso tras Pamplona)
- [ ] I4 Generar datos finales (4 productos) con `export.py` y congelar versión
- [ ] I5 Manual de usuario y README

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

Codex **no espera** a Antigravity: W1–W12 se hacen contra los mocks (§3.3). La integración real solo necesita A9 + A15 (o A14).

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
| `ResultadoExperimento` (`CeldaExperimento`, `Estadistico`, `PruebaEscenario`, `ComparacionPar`) | experiments + stats | web (Experimentos) | Factorial 3×5×30 |
| `CampanaConfianza` (`ViajeConfianza`) | trust | web (Experimentos) | H3 |
| `MensajeTelemetria` | telemetry | web (pestaña Telemetría) | Emulación MQTT (Fase 3) |

Unidades: `_h` horas, `_km` km, `_c` °C, `_kg` kg, `_pct` 0–100, `_pp` puntos porcentuales; `q`, `q_est`, `confianza*`, `frac_*`, `valor_rel`, `indice_resiliencia` en 0–1.

### 3.2 API HTTP (`sim_core/api.py`, base `/api`)

| Método | Ruta | Cuerpo | Respuesta |
|---|---|---|---|
| GET | `/api/salud` | — | `{"ok": true, "version": "1.0.0"}` |
| GET | `/api/parametros` | — | `ParametrosProducto[]` |
| POST | `/api/simular` | `ConfigCorrida` | `ResultadoCorrida` |
| GET | `/api/corridas?producto=&escenario=&estrategia=` | — | `ResumenCorrida[]` |
| GET | `/api/corridas/{run_id}` | — | `ResultadoCorrida` |
| GET | `/api/experimentos/{producto}` | — | `ResultadoExperimento` |
| GET | `/api/confianza/{producto}` | — | `CampanaConfianza` |
| POST | `/api/agente/recomendar` | `EstadoAgente` | `RecomendacionAgente` |
| POST | `/api/decision` | `DecisionOperador` | `ResultadoCorrida` (corrida reanudada con esa decisión) |
| GET | `/api/telemetria/{run_id}` | — | `MensajeTelemetria[]` |

Errores: HTTP 422 con `{"error": "<mensaje de ContratoInvalido>"}`.

### 3.3 Ejemplos JSON (válidos contra contracts.py 1.0.0 — Codex: copiarlos a `web/public/data/mock/`)

**ConfigCorrida**
```json
{"producto": "fresa", "escenario": "D3", "estrategia": "E3", "semilla": 42, "replica": 7,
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
 "retardo_h": 1.1, "escalado": false, "motivo_escalamiento": null, "confianza_operador": 0.5}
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

### 3.4 Traducción a TypeScript (Codex)

```ts
export const CONTRACT_VERSION = "1.0.0";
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
├── corridas/{run_id}.json               # ResultadoCorrida (réplica 0 de cada producto×escenario×estrategia = 60 archivos)
├── experimentos/{producto}.json         # ResultadoExperimento
├── confianza/{producto}.json            # CampanaConfianza
└── telemetria/{run_id}.json             # MensajeTelemetria[]
```
`web/public/data/mock/` es de Codex; el resto de `web/public/data/` es de `export.py` (no editar a mano).

---

## 5. Solicitudes entre agentes

| # | De → Para | Solicitud | Estado |
|---|---|---|---|
| 1 | Antigravity CLI → Claude Code | Integrar `docs/calibracion_agente.md` a partir de la función `sim_core.experiments.calibrar_llm_vs_sustituto(n_corridas=15)` (acuerdo verificado: 15/15 = 100 % ≥ 80 % en alertas D1–D4) y ejecutar `python -m sim_core.export` en Fase I4 para poblar `web/public/data/`. | Pendiente |

## 6. Bitácora

| Fecha | Agente | Nota |
|---|---|---|
| 2026-11-19 | Claude Code | Andamiaje inicial, CLAUDE.md, DISENO_UI.md, contracts.py 1.0.0, este tablero. |
| 2026-11-19 | Claude Code | Fase 0 cerrada: .gitignore, pyproject.toml, repo git (rama `main`, sin commits), figuras en `web/public/img/` (Codex: solo lectura, úsalas en la vista Modelo). Instalar: `pip install -e ".[api,dev]"`. |
| 2026-11-19 | Antigravity CLI | Fase A (A1–A17) y Fase T (T1–T11 + `test_units.py`) completadas en `sim_core/` y `tests/`. 12 módulos de prueba (109 casos parametrizados) pasando en verde: Arrhenius (§4), ecuación (7') sin división por cero, balance de masa (`< 1e-9·I0`), condiciones extremas, vida útil, convergencia RK4 (`dt` vs `dt/2` `< 1 %`), latches, regreso tras Pamplona a `v0`, contratos JSON (§3.3), reproducibilidad byte a byte, contraste Vensim, LMM (`statsmodels`), calibración y sensibilidad. |
