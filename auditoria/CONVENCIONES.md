# Convenciones detectadas — DesvioLab

> Base para `CLAUDE.md` y `AGENTS.md`. Se describe lo que **hace hoy** el proyecto (con evidencia) y se marca como **[Propuesta]** lo que falta definir.
> Fecha: 2026-11-24.

## 1. Idioma y nombres

| Ámbito | Convención | Evidencia |
|---|---|---|
| Dominio | Español sin tildes en los identificadores: `calidad`, `desvio`, `inventario`, `simular`, `ControladorEstrategia` | `CLAUDE.md` §9.2 regla 6; `sim_core/strategies.py` |
| Símbolos de la propuesta | Se conservan: `Q_est`, `k_ref`, `S_E`, `q_est_reporte`, `tau_h_h` | `sim_core/model.py`, `contracts.py` |
| Comentarios y docstrings | En español, con tildes | todos los módulos |
| Sufijos de unidades (contratos) | `_h` horas, `_km`, `_c` °C, `_kg`, `_pct` (0–100), `_pp`; `q`, `c`, `confianza*` y `frac_*` en [0, 1] | `TABLERO.md` §3.1; `contracts.py:9-13` |
| Supuestos | Comentario `# SUPUESTO:` en el código, más registro en `CLAUDE.md` §2/§5 | `sim_core/params.py:58-125` |
| Identificador de corrida | `{producto}-{escenario}-{estrategia}-r{replica:03d}` | `sim_core/simulate.py:44-46` (ver FUN-01: se propone añadir la semilla) |

## 2. Arquitectura

```
CLAUDE.md (fuente única: ecuaciones, parámetros, reglas)
   │
sim_core/contracts.py  ← frontera Python ↔ web (dataclasses + desde_dict/a_json; CONTRACT_VERSION semver)
   │
sim_core/ (núcleo)
   params ─► disruptions ─► model ─► integrator ─► strategies (agent_surrogate | agent_llm) ─► metrics
                                            └──────────► simulate.simular()  ← API pública
   experiments / stats / trust / telemetry / export  (usan simular)
   api.py (FastAPI, create_app + GestorSimulacionAPI)  ─► HTTP /api/*
   │
web/public/data/ (JSON exportado por export.py; no se edita a mano)
   │
web/frontend/ (Vite + React 19 + TS; capa api/datos.ts: API → respaldo con JSON exportado)
```

Reglas detectadas:
- **Contratos como frontera:** todo lo que cruza a la web es una dataclass de `contracts.py`, validada con `desde_dict` (rechaza campos extra, tipos erróneos y no finitos) y serializada con `a_json(allow_nan=False)`. `web/frontend/src/types/contracts.ts` es su traducción 1:1.
- **Versionado de contrato:** patch = documentación u opcionales con valor por defecto; minor = campos nuevos; major = renombrar, eliminar o cambiar unidades (`contracts.py:4-7`). La web rechaza un major distinto (`datos.ts:20-27`) y la API envía `X-Contract-Version`.
- **Función pública única:** `sim_core.simulate.simular(ConfigCorrida, *, rechazo=, nominal=, q_d=, alpha=, …) -> ResultadoCorrida`.
- **Reproducibilidad:** sin aleatoriedad sin semilla; números aleatorios comunes `semilla = 42 + réplica` para todas las estrategias.
- **Núcleo sin UI:** `sim_core` no depende de la web, **salvo** la lectura del geojson en `telemetry.py` (ARQ-02, a corregir).
- **Web independiente del backend:** con la API caída, la web lee `web/public/data/`.
- **[Propuesta]** Configuración por entorno centralizada en `sim_core/config.py` (T-16) y `logging` en lugar de `except: pass`.

## 3. Estilo de código

### Python
- Python ≥ 3.11 (`pyproject.toml`), `from __future__ import annotations` en todos los módulos.
- Tipado completo; dataclasses para el estado y los contratos; `Literal` para los enums.
- Hoy coexisten `Optional[X]` y `X | None` (86 avisos UP045). **[Propuesta]** usar `X | None`.
- Longitud de línea 110 (`[tool.ruff] line-length = 110`).
- Docstring de módulo que cita la sección de `CLAUDE.md`/`TABLERO.md` que implementa.
- Constantes en MAYÚSCULAS en `params.py`; los demás módulos las importan.
- Errores de contrato → `ContratoInvalido` (la API los traduce a 422).
- **Vigente (T-14):** `ruff` con la selección de `[tool.ruff.lint]` en `pyproject.toml` (E4, E7, E9, F, W, I, UP, B, SIM, RUF, BLE, PIE, PLE, C4, LOG, ASYNC; sin RUF001–003 ni B905) y `ruff format`; prohibido `except Exception` sin registro.

### TypeScript / React
- React 19 con componentes funcionales y hooks; vistas en `src/views/` y componentes en `src/components/`, con nombres en español y PascalCase (`MapaCorredor.tsx`, `TablaCorridas.tsx`).
- Comillas simples, punto y coma y 2 espacios; `tsconfig` `strict`, `noUnusedLocals` y `noUnusedParameters`.
- Sin librería de UI ni CSS pesado: CSS por vista en `src/styles/*.css` con tokens en `tokens.css` (tema claro y `[data-theme="dark"]`).
- Gráficas SVG propias (`Graficas.tsx`), mapa esquemático propio (`MapaCorredor.tsx`), KaTeX para ecuaciones (vista `Modelo` cargada de forma diferida).
- Acceso a datos solo por `src/api/datos.ts`.
- **[Propuesta]** ESLint (`typescript-eslint` + `react-hooks`), `ErrorBoundary` por vista y Vitest.

## 4. Comandos

| Tarea | Comando | Notas |
|---|---|---|
| Crear el entorno | Linux, macOS o WSL: `./scripts/preparar_linux.sh` · Windows: `python -m venv .venv`, `.venv\Scripts\activate`, `pip install -r requirements.lock` | Guía: `docs/GUIA_LINUX.md`. Un `.venv` de Windows no sirve en Linux |
| Pruebas | `python -m pytest -q` | Estado actual: 112 aprobadas y 1 omitida (~12 s; con cobertura ~1 min) |
| Cobertura | `python -m pytest --cov=sim_core --cov-report=term-missing` | Actual: 87 % |
| Lint Python | `ruff check .` · `ruff format --check .` | Actual (T-14): 0 hallazgos; reglas fijadas en `[tool.ruff.lint]` |
| Lint web | `npm --prefix web run lint` (ESLint) · `npm --prefix web run typecheck` | Actual (T-14): OK |
| API | `python -m uvicorn sim_core.api:app --host 127.0.0.1 --port 8000 [--reload]` | Documentación en `http://127.0.0.1:8000/docs` |
| Web (dev) | `cd web/frontend && npm ci && npm run dev` | `http://127.0.0.1:5173`, proxy `/api` → 8000 |
| Web (dev desde `web/`) | `npm --prefix frontend install` · `npm run dev` | `web/package.json` delega en `frontend` |
| Typecheck web | `cd web/frontend && npx tsc --noEmit` | Actual: OK |
| Build web | `cd web/frontend && npm run build` (= `tsc --noEmit && vite build`) | Salida en `web/frontend/dist/` (ignorada por git); Node ≥ 22.12 |
| Preview | `npm run preview` | `:4173`, con proxy |
| Experimentos completos | `python scripts/correr_experimentos.py` | En Windows, antes `$env:PYTHONIOENCODING="utf-8"`. ~15–25 min; escribe `web/public/data/` y `docs/04_resultados_articulo/` |
| Frontera D3 | `python scripts/explorar_frontera.py` | ~20 min |
| Fixtures históricos | `python -B -m web.backend.generar_fixtures` | Escribe `web/public/data/mock/` |
| Auditoría npm | `cd web/frontend && npm audit` | Actual: 0 vulnerabilidades |
| **[Propuesta]** Auditoría Python | `pip install pip-audit && pip-audit` | No ejecutada en esta auditoría |

## 5. Pruebas

- Carpeta `tests/`, un archivo por criterio de verificación de `CLAUDE.md` §8 (`test_arrhenius.py`, `test_q_est.py`, `test_mass_balance.py`, …).
- Nunca se llama a la API del LLM en las pruebas: se usa el sustituto o un `cliente_llm` inyectado (`ClienteLLM = Callable[[str, str, str, int], str]`).
- Fixtures numéricos en `tests/fixtures/vensim/`.
- Tolerancias explícitas (Arrhenius 1e-3 relativa; masa < 1e-9·I0; convergencia < 1 %).
- **[Propuesta]** `tests/test_api.py` con `TestClient`, marcador `slow` para las pruebas de más de 5 s, pruebas web con Vitest y E2E con Playwright en `web/frontend/e2e/`, y prueba de paridad `contracts.py` ↔ `contracts.ts`.

## 6. Git, ramas y commits

**Detectado:**
- Una sola rama `main`, sin remoto (`git remote -v` vacío) y 3 commits.
- Mensajes en español, frase descriptiva con mayúscula inicial y resumen de fase o solicitud, sin prefijos convencionales:
  - `8a771db Andamiaje inicial de DesvioLab (Fase 0)`
  - `745da90 Respaldo: núcleo de simulación y pruebas (Fases A y T)`
  - `7de3600 Núcleo actualizado y Fase I cerrada: solicitudes 2–6, resultados regenerados`
- Los commits agrupan fases completas; el trabajo web (W1–W13) nunca se confirmó.

**Vigente (T-37, `CLAUDE.md` §9.2 regla 10):**
- Una rama por tarea del backlog con el formato `tNN-descripcion` (número de tarea con dos dígitos y descripción corta en minúsculas, sin tildes y separada por guiones), p. ej. `t02a-run-id-spec`, `t07-endurecer-api`. Si la tarea separa spec y código: `tNNa-…` y `tNNb-…`. El nombre de cada rama figura en `auditoria/BACKLOG_MEJORAS.md`.
- Mensajes en español, en imperativo y empezando por el ID: `T-02: incluir la semilla en run_id de corridas no canónicas`. El cuerpo explica el porqué y cita los hallazgos (FUN-01).
- Claude Code crea la rama desde `main`, la integra con `merge --no-ff` cuando la definición de terminado está en verde y borra la rama. Desde T-60 (2026-12-04) el remoto está en GitHub; el repositorio es **público** desde DL-19 y se hace `push` de `main` tras integrar (`CLAUDE.md` §9.2 regla 10).
- Cambios de contrato con `CONTRACT_VERSION` actualizado en Python y TS en la misma tarea y una nota en `TABLERO.md`.
- Commits aislados para el formateo masivo (`ruff format`) y para los cambios de finales de línea, separados de los cambios de lógica.

## 7. Coordinación multiagente

> **Histórico (T-37, 2026-11-24).** Los roles vigentes son los de `CLAUDE.md` §9.1 (`ADR-08`, 2026-12-10). Esta sección explica cómo se produjeron los reportes de esa etapa.

| Agente | Rol | Escribe en |
|---|---|---|
| Claude Code | Todo el trabajo: especificación, implementación (código y pruebas unitarias), documentación e integración en `main` | Todo el repositorio, salvo `web/frontend/e2e/**` y los reportes de Codex en `auditoria/revisiones/` |
| Codex CLI | Revisor y tester: revisa los diffs integrados y ejecuta las pruebas en los puntos de control; no escribe código | Solo sus reportes en `auditoria/revisiones/` |
| Antigravity CLI | QA funcional y E2E según `auditoria/PLAN_QA_E2E.md`; no modifica el código de producción | `web/frontend/e2e/**` (pruebas E2E) y **reportes en `web/frontend/e2e/reportes/`** |

**Orden interno `tNNa`/`tNNb`:** cuando una tarea cambia la spec y el código, primero se integra `tNNa` (spec: `CLAUDE.md`, `contracts.py`, documentación) y después `tNNb` (código). Las dos las hace Claude Code.

**Archivo compartido `docs/gestion/TABLERO.md`:** Claude Code es dueño de su estructura y marca las tareas; Antigravity añade una línea por fallo en §5. Codex no escribe en el tablero (solo en `auditoria/revisiones/`).

Flujo por tarea: **spec** → **implementación** → **integración** (Claude Code; la tarea queda `[x] revisión y E2E pendientes`) → **punto de control** por lotes (revisión de Codex en `auditoria/revisiones/` y E2E de Antigravity con reporte en `web/frontend/e2e/reportes/`) → **cierre** (`[x]`).

Reglas que se mantienen:
1. Cada agente escribe solo en lo suyo (§7). Codex deja sus solicitudes en su reporte de `auditoria/revisiones/`; Antigravity, en su línea de `docs/gestion/TABLERO.md` §5 o en su reporte. Claude Code las traslada al tablero o al backlog. **Los reportes de Codex y de Antigravity no los edita nadie más** (tampoco Claude Code): las resoluciones de cada hallazgo van en un archivo aparte, `auditoria/revisiones/AAAA-MM-DD_resoluciones_loteN.md`, con una tabla (reporte, hallazgo, commit de la corrección, nota) que remite a los reportes (FIX10).
2. Antes de empezar, la tarea se marca `[~]` en `docs/gestion/TABLERO.md`; al integrarla, `[x] revisión y E2E pendientes` con los archivos tocados; tras el punto de control, `[x]`. Una tarea a la vez.
3. Las ecuaciones y los parámetros salen solo de `CLAUDE.md`; prohibido ajustar constantes "para que se vea mejor".
4. Secretos solo en `.env` (ignorado), nunca en código, logs ni JSON.
5. `web/public/data/` (salvo `mock/`) lo escribe solo `sim_core/export.py`.

**Definición de terminado (vigente en `CLAUDE.md` §9.2 regla 9; si difieren, gana `CLAUDE.md`):**
`pytest -q` en verde · `ruff check .` y `ruff format --check .` sin errores · `npm --prefix web run lint` y `npm test` si se toca `web/` · `npm run build` en verde si se toca `web/` (incluye `tsc --noEmit` y `vite build`) · sin `NaN`/`inf` en las salidas JSON · contrato validado · tablero y `CLAUDE.md` §11 actualizados. La revisión de Codex y el E2E de Antigravity se hacen por lotes en los puntos de control. La paridad automática Python/TS se añadirá cuando exista T-13.

## 8. Entorno y secretos

| Variable | Uso | Fuente |
|---|---|---|
| `DESVIOLAB_LLM_MODEL` | Modelo del agente LLM (por defecto `gpt-4o-mini`) | `sim_core/agent_llm.py:53,181` |
| `DESVIOLAB_LLM_API_KEY` / `OPENAI_API_KEY` | Clave del proveedor | `agent_llm.py:124` |
| `DESVIOLAB_LLM_API_URL` | Endpoint compatible con *chat completions* | `agent_llm.py:128` |
| `PYTHONIOENCODING=utf-8` | Necesaria en Windows para los scripts de experimentos | `README.md` |
| **[Propuesta]** `DESVIOLAB_PERMITIR_LLM`, `DESVIOLAB_DATA_DIR`, `DESVIOLAB_LOG_DIR`, `DESVIOLAB_CORS_ORIGINS`, `DESVIOLAB_LOG_LEVEL` | Endurecimiento y configuración (T-07, T-16) | — |

Hoy **no** se carga `.env` automáticamente (FUN-05): las variables deben exportarse en la shell hasta que se resuelva T-05.
