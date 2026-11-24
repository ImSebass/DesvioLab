# Backlog de mejoras — DesvioLab

- **Fecha:** 2026-11-24 · **Fuente:** `AUDITORIA_INICIAL.md` (los IDs entre paréntesis remiten a los hallazgos)
- **Orden:** prioridad descendente (no hay CRÍTICAS; primero las ALTAS).
- **Responsables (según `CLAUDE.md` §9.1):** Claude Code escribe la spec, revisa e integra; Codex implementa en la rama `tNN-descripcion` con pruebas unitarias; Antigravity ejecuta los flujos E2E indicados y reporta fallos sin tocar el código de producción. Flujo: spec → implementación → revisión → E2E → cierre.
- **Definición de terminado común:** `python -m pytest -q` en verde, `ruff check` sin hallazgos nuevos en los archivos tocados, `npm run build` en verde si se toca `web/`, sin `NaN`/`inf` en el JSON, tablero actualizado y commit en una rama propia (ver `CONVENCIONES.md`).

> **Reglas de coordinación:** si una tarea cambia `sim_core/contracts.py`, la hace o aprueba Claude Code y sube `CONTRACT_VERSION`. Las ecuaciones y los supuestos nuevos se registran primero en `CLAUDE.md` (Claude Code) y después se implementan.

---

## Prioridad ALTA

### T-01 · Versionar el sitio web (ARQ-01)
- **Responsable:** implementación: Codex (rama `t01-versionar-web`, incluidos los cambios de `.gitignore`) · spec, revisión e integración: Claude Code · E2E: Antigravity (F-01, F-10 en un clon limpio)
- **Descripción:** confirmar en la rama `t01-versionar-web` el frontend, el backend alias y los documentos web que hoy están sin seguimiento, sin artefactos.
- **Archivos:** `web/frontend/**` (excepto `node_modules/`, `dist/`, `.cache/`), `web/backend/**` (excepto `.venv/`), `web/README.md`, `web/package.json`, `docs/TABLERO.md` (diff pendiente), `.gitignore` (agregar de forma explícita `web/frontend/.cache/`, `web/backend/.venv/` y `web/frontend/dist/`).
- **Criterios de aceptación:**
  - `git status` limpio tras el commit.
  - `git ls-files web/frontend | grep -E "node_modules|dist/|\.cache"` sale vacío.
  - En un clon limpio, `npm --prefix web/frontend ci && npm --prefix web/frontend run build` funciona.
- **Pruebas:** build en un clon limpio y `pytest -q`.

### T-02 · Identidad de corrida inequívoca y r007 con la semilla correcta (FUN-01)
- **Responsable:** spec, revisión e integración: Claude Code (incluye el cambio de contrato y `CLAUDE.md` §5) · implementación: Codex (rama `t02-run-id-semilla`) · E2E: Antigravity (F-11, F-04)
- **Descripción:** (1) exportar y precalentar `fresa-D3-E3-r007` con `semilla = SEMILLA_BASE + 7`; (2) evitar que un `POST /api/simular` con semilla u otras sobrescrituras pise una corrida canónica. Opción recomendada: `construir_run_id` añade el sufijo `-s{semilla}` cuando `semilla != SEMILLA_BASE + replica`, y `-x{hash8}` cuando hay sobrescrituras no nulas. No cambia la forma del contrato, pero sí la semántica de `run_id` → `CONTRACT_VERSION` 1.1.0 y una nota en el tablero.
- **Archivos:** `sim_core/simulate.py`, `sim_core/api.py` (precalentado, l. 89-95), `sim_core/export.py` (l. 125 aprox.), `web/frontend/src/api/datos.ts` (respaldo estático que reconstruye el id, l. 90), `docs/TABLERO.md`, `CLAUDE.md` §5.
- **Criterios de aceptación:**
  - `web/public/data/corridas/fresa-D3-E3-r007.json` tiene `config.semilla == 49` tras regenerar.
  - Dos `POST` con la misma réplica y distinta semilla producen `run_id` distintos y ambos se pueden recuperar con `GET`.
  - Las corridas canónicas conservan el id actual (`fresa-D3-E3-r000`).
- **Pruebas:** `tests/test_api.py::test_run_id_no_colisiona` y `tests/test_reproducibility.py::test_r007_usa_semilla_base_mas_replica`.

### T-03 · E3: nueva consulta tras un rechazo y escalamiento al segundo rechazo (FUN-02, solicitud 10)
- **Responsable:** spec, revisión e integración: Claude Code (regla en `CLAUDE.md` §6/§11 y contrato) · implementación: Codex (rama `t03-e3-reconsulta`) · E2E: Antigravity (F-05, F-06, F-07)
- **Descripción:** en `_evaluar_invocacion_e3`, abrir una nueva decisión, como máximo una por hora, cuando el VE de la acción vigente sea 0 y el de la alternativa sea > 0. Tras un segundo rechazo de la misma recomendación, escalar al supervisor (`motivo_escalamiento` nuevo → **cambio de contrato**: agregar el literal `"segundo_rechazo"` y subir a minor).
- **Archivos:** `CLAUDE.md`, `sim_core/contracts.py`, `web/frontend/src/types/contracts.ts`, `sim_core/strategies.py` (l. 405-411), `tests/test_e3.py` (nuevo).
- **Criterios de aceptación:** el caso de la solicitud 10 (fresa D3 E3, semilla 44, r = 2, `q0=0.75`, `duracion_disrupcion_h=72`, `tf_h=200`, `confianza_inicial=0.0`, `rechazo="statu_quo"`) termina `rescatado` con valor > 0. Las pruebas existentes de S2 y S3 siguen en verde.
- **Pruebas:** la prueba nueva del caso, una de "como máximo una consulta por hora" y una de "escalamiento tras el segundo rechazo". Después, regenerar los datos (`scripts/correr_experimentos.py`); Claude Code actualiza el informe.

### T-04 · Retirar `Propuesta Final.docx` del historial (SEG-01)
- **Responsable:** spec, revisión e integración: Claude Code · implementación: Claude Code, con la aprobación explícita del equipo (reescribe el historial de `main`; no es código) · E2E: no aplica
- **Descripción:** antes de crear cualquier remoto, eliminar el archivo de todos los commits y conservar una copia fuera del repo o una versión anonimizada.
- **Archivos:** historial de git, `.gitignore`, `README.md` (aviso), `CLAUDE.md` §1 (la fuente académica pasa a ser externa o anonimizada).
- **Criterios de aceptación:** `git log --all -- "Propuesta Final.docx"` sale vacío y el archivo sigue disponible localmente e ignorado.
- **Pruebas:** `pytest -q` (ninguna prueba lo usa; verificar).

---

## Prioridad MEDIA

### T-05 · Cargar `.env` y documentar las variables del LLM (FUN-05, DOC-03)
- **Responsable:** spec, revisión e integración: Claude Code (y los documentos `README.md`, `calibracion_agente.md`, `CLAUDE.md` §6) · implementación: Codex (rama `t05-cargar-env`) · E2E: no aplica
- **Archivos:** `sim_core/agent_llm.py`, `.env.example` (nuevo), `README.md` §5, `docs/calibracion_agente.md` §4, `CLAUDE.md` §6 (los tres documentos son de Claude Code).
- **Descripción:** `try: from dotenv import load_dotenv; load_dotenv() except ImportError: pass` al importar `agent_llm` o al crear la app. `.env.example` lleva `DESVIOLAB_LLM_API_KEY=`, `DESVIOLAB_LLM_API_URL=`, `DESVIOLAB_LLM_MODEL=gpt-4o-mini` y `DESVIOLAB_PERMITIR_LLM=0`.
- **Criterios:** con un `.env` temporal en `tmp_path`, `os.environ` contiene la clave. `git check-ignore .env` devuelve `.env`.
- **Pruebas:** `tests/test_agente.py::test_carga_env` (con `monkeypatch.chdir`).

### T-06 · Registrar el cliente real en el log del agente (FUN-06)
- **Responsable:** spec, revisión e integración: Claude Code · implementación: Codex (rama `t06-log-cliente-llm`) · E2E: no aplica
- **Archivos:** `sim_core/agent_llm.py`, `sim_core/experiments.py`.
- **Criterios:** cada línea del JSONL tiene `"cliente": "openai" | "inyectado" | "determinista_local"`, y la calibración local queda como `determinista_local`.
- **Pruebas:** `tests/test_agente.py::test_log_registra_cliente`.

### T-07 · Endurecer la API: `usar_llm`, límites y errores (SEG-02, ARQ-04, CAL-03, FUN-07)
- **Responsable:** spec, revisión e integración: Claude Code · implementación: Codex (rama `t07-endurecer-api`) · E2E: Antigravity (F-02, F-03)
- **Archivos:** `sim_core/api.py`, `sim_core/simulate.py` (`validar_config_corrida`).
- **Descripción:**
  - (a) `usar_llm=true` → 422 salvo con `DESVIOLAB_PERMITIR_LLM=1`.
  - (b) Caché LRU de corridas (p. ej. 500) y no guardar las simuladas bajo demanda por `GET` con una réplica mayor que `N_REPLICAS` (30), o limitar `replica ≤ 9999`.
  - (c) Validar `error_reporte ∈ [-0,5; 0,5]`, `inicio_disrupcion_h ≤ tf_h` y `tau_h_h ≤ tf_h`.
  - (d) Sustituir el manejador global de `KeyError` por una excepción `RecursoNoEncontrado`.
- **Criterios:** cada caso devuelve el código esperado y la memoria del gestor no supera el límite tras 1 000 `GET` distintos.
- **Pruebas:** `tests/test_api.py::test_usar_llm_bloqueado`, `test_limite_corridas`, `test_error_reporte_fuera_de_rango_422` y `test_keyerror_interno_es_500`.

### T-08 · Sacar el trabajo pesado del candado global (RND-01, RND-02)
- **Responsable:** spec, revisión e integración: Claude Code · implementación: Codex (rama `t08-candado-api`) · E2E: Antigravity (F-08)
- **Archivos:** `sim_core/api.py`.
- **Descripción:** simular fuera del `RLock` en `aplicar_decision` y `obtener_corrida`. En `obtener_experimento` y `obtener_confianza`, responder 404 si falta el JSON exportado en lugar de ejecutar 450 corridas.
- **Criterios:** con un experimento ausente, `GET /api/experimentos/fresa` responde en < 1 s con 404 y `GET /api/salud` no se bloquea.
- **Pruebas:** `tests/test_api.py::test_experimento_ausente_404` (ruta de datos vacía en `tmp_path`; requiere hacer configurable `RUTA_DATA_WEB_DEFAULT`, ver T-16).

### T-09 · Pruebas HTTP de la API (PRU-01)
- **Responsable:** spec, revisión e integración: Claude Code · implementación: Codex (rama `t09-pruebas-api`) · E2E: no aplica
- **Archivos:** `tests/test_api.py` (nuevo).
- **Descripción:** `TestClient(create_app(GestorSimulacionAPI(precalentar=False)))` contra los 10 endpoints, la cabecera `X-Contract-Version`, los 422 y 404 y el flujo `simular → decision → corrida reanudada` (incluida la decisión duplicada → 422).
- **Criterios:** cobertura de `sim_core/api.py` ≥ 85 % y suite completa en < 30 s.
- **Pruebas:** la misma tarea.

### T-10 · Excepciones explícitas en estadística y telemetría (CAL-02, ARQ-02)
- **Responsable:** spec, revisión e integración: Claude Code · implementación: Codex (rama `t10-excepciones-explicitas`) · E2E: Antigravity (F-04, F-08)
- **Archivos:** `sim_core/stats.py` (l. 27-37, 205-216, 354), `sim_core/telemetry.py` (l. 18-20, 65-77), `sim_core/agent_llm.py` (l. 243).
- **Descripción:** quitar los respaldos de importación de SciPy y pandas; en Wilcoxon y LMM capturar `ValueError` y `np.linalg.LinAlgError` y registrar con `logging.warning`; mover `corredor.geojson` a `sim_core/datos/` (que el frontend importe la copia exportada) y fallar con un mensaje claro si falta.
- **Criterios:** un fallo de Wilcoxon deja una advertencia en el log; `grep -n "except Exception" sim_core` solo devuelve `agent_llm.py`, documentado.
- **Pruebas:** `tests/test_stats.py::test_wilcoxon_error_registra_advertencia` (con `caplog`) y `tests/test_telemetria.py::test_geojson_del_nucleo`.

### T-11 · Fuente única de parámetros en fixtures y web (ARQ-03)
- **Responsable:** spec, revisión e integración: Claude Code · implementación: Codex (rama `t11-fuente-unica-parametros`) · E2E: Antigravity (F-04, F-09)
- **Archivos:** `web/backend/generar_fixtures.py`, `web/backend/mock.py`, `web/frontend/src/dominio.ts` y (si se decide) `sim_core/export.py` + contrato (constantes de ruta).
- **Criterios:** `grep -n "36.7\|0.0040" web/` sin coincidencias en código; los fixtures regenerados son idénticos a los actuales (o el cambio queda justificado).
- **Pruebas:** `tests/test_fixtures_web.py::test_parametros_fixtures_igual_params`.

### T-12 · Sala IA con varias decisiones y sin perder el historial (FUN-04)
- **Responsable:** spec, revisión e integración: Claude Code (cambio de contrato si lo hay) · implementación: Codex (rama `t12-sala-decisiones`) · E2E: Antigravity (F-05, F-06, F-07)
- **Archivos:** `sim_core/strategies.py` (l. 226, 298, 313, 364), `sim_core/simulate.py` (l. 170-181), `sim_core/api.py` (l. 145-157), `web/frontend/src/views/Sala.tsx` (l. 35, 99, 111, 141-148), y quizá `contracts.py` (lista de decisiones forzadas → **cambio de contrato**, Claude Code).
- **Descripción:** conservar todas las recomendaciones (agregar en lugar de reemplazar) y permitir decisiones interactivas secuenciales, una por recomendación pendiente, con reinvocación horaria también en el modo interactivo.
- **Criterios:** en una corrida D3 E3 con reporte cambiante, la web muestra la segunda recomendación tras la primera decisión, y `recomendaciones` tiene todas las entradas.
- **Pruebas:** `tests/test_e3.py::test_historial_recomendaciones_completo`, `tests/test_api.py::test_decisiones_secuenciales` y E2E F-05 en `PLAN_QA_E2E.md`.

### T-13 · Prueba automática de paridad de contratos Python ↔ TypeScript (PRU-03)
- **Responsable:** spec, revisión e integración: Claude Code · implementación: Codex (rama `t13-paridad-contratos`) · E2E: no aplica
- **Archivos:** `tests/test_contracts_ts.py` (nuevo; analiza `web/frontend/src/types/contracts.ts` con expresiones regulares) o un generador `scripts/generar_contracts_ts.py`.
- **Criterios:** falla si cambia un campo, la opcionalidad, un literal o `CONTRACT_VERSION` en un lado y no en el otro.
- **Pruebas:** la misma tarea, más una prueba negativa con un `.ts` alterado en `tmp_path`.

### T-14 · Lint, formato y CI (CAL-01, CAL-04, OPS-01)
- **Responsable:** spec, revisión e integración: Claude Code · implementación: Codex (rama `t14-lint-ci`) · E2E: no aplica
- **Archivos:** `pyproject.toml` (`[tool.ruff.lint]`), commit aislado con `ruff check --fix` + `ruff format`, `web/frontend/package.json` (scripts `lint` y `typecheck`, ESLint y versión fija de `vite`), `web/frontend/eslint.config.js`, `.github/workflows/ci.yml` (o equivalente si el remoto no es GitHub).
- **Criterios:** `ruff check .` en 0; `npm run lint` en 0; el CI ejecuta `ruff`, `pytest -m "not slow"`, `tsc` y `vite build` en cada PR.
- **Pruebas:** el propio CI.

### T-15 · Lock de dependencias y engines (OPS-02)
- **Responsable:** spec, revisión e integración: Claude Code · implementación: Codex (rama `t15-lock-dependencias`) · E2E: no aplica
- **Archivos:** `requirements.lock` o `uv.lock`, `pyproject.toml`, `web/frontend/package.json` (`engines`), `scripts/correr_experimentos.py` (guardar las versiones en `metadatos.json`).
- **Criterios:** `pip install -r requirements.lock && pytest -q` funciona en un venv nuevo (Windows y WSL); `metadatos.json` incluye las versiones de numpy, scipy, pandas y statsmodels.
- **Pruebas:** `test_reproducibility.py` en un venv nuevo.

### T-16 · Configuración por entorno y logging (OPS-03, OPS-04, RND-04)
- **Responsable:** spec, revisión e integración: Claude Code · implementación: Codex (rama `t16-config-logging`) · E2E: Antigravity (F-01, F-10)
- **Archivos:** `sim_core/config.py` (nuevo), `sim_core/api.py`, `sim_core/export.py`, `sim_core/agent_llm.py`.
- **Descripción:** `DESVIOLAB_DATA_DIR`, `DESVIOLAB_LOG_DIR`, `DESVIOLAB_CORS_ORIGINS` y `DESVIOLAB_LOG_LEVEL`; `logging.basicConfig` en la API; caché LLM persistente por hash y rotación diaria del JSONL.
- **Criterios:** la API arranca con un directorio de datos alternativo, la caché del LLM sobrevive a un reinicio y no hay rutas absolutas fijas fuera de `config.py`.
- **Pruebas:** `tests/test_config.py` y `tests/test_agente.py::test_cache_persistente`.

### T-17 · Pruebas unitarias del frontend (PRU-02)
- **Responsable:** spec, revisión e integración: Claude Code · implementación: Codex (rama `t17-pruebas-frontend`) · E2E: Antigravity (F-12, F-14)
- **Archivos:** `web/frontend/package.json` (Vitest), `web/frontend/src/api/datos.test.ts`, `web/frontend/src/dominio.test.ts`, `ErrorBoundary` en `App.tsx`.
- **Criterios:** se prueban el respaldo `api → exportado`, la versión mayor incompatible → error, `kmActual` con desvío antes y después de Pamplona, y que un 5xx **no** cargue los datos exportados en silencio (cambio de CAL-03).
- **Pruebas:** `npm test`.

### T-18 · Documentación alineada (DOC-01…DOC-06)
- **Responsable:** spec, revisión e integración: Claude Code · implementación: Claude Code (documentación) · E2E: no aplica
- **Archivos:** `CLAUDE.md` §1, §3.6, §5, §6, §8, §9, §11; `docs/DISENO_UI.md` §1, §6, §7, §8; `docs/TABLERO.md` §1, §3.2, §4; `docs/02_modelo_matematico/guia_vensim.md` §6; `docs/03_arquitectura_hitl/*`; `README.md`; `AGENTS.md` (nuevo).
- **Criterios:** cada fila ❌/🕒 de `VALIDACION_DOCUMENTACION.md` queda resuelta o justificada.
- **Pruebas:** `test_contracts.py` (los ejemplos de `TABLERO.md` §3.3 siguen validando).

---

## Prioridad BAJA

| ID | Título | Archivos | Criterio de aceptación | Pruebas | Responsable (spec/revisión · implementación · E2E) |
|---|---|---|---|---|---|
| T-19 | Una tirada de aceptación por decisión (FUN-03), **tras una decisión de Claude Code en `CLAUDE.md`** | `sim_core/disruptions.py`, `sim_core/strategies.py` | Tiradas derivadas de `(semilla, índice de decisión)`; se mantienen los números aleatorios comunes | `test_e3.py::test_tiradas_independientes_reproducibles` | Claude Code (decisión en `CLAUDE.md` §6) · Codex `t19-tiradas-aceptacion` · Antigravity F-05 |
| T-20 | Separar `test_reproducibility.py` y marcar las pruebas lentas (PRU-05) | `tests/*`, `pyproject.toml` (`markers`) | Ningún archivo de pruebas mezcla más de un módulo; `pytest -m "not slow"` < 15 s | la suite | Claude Code · Codex `t20-separar-pruebas` · no aplica |
| T-21 | Refactorizar ramas repetidas en `simulate.py` y dividir `experiments.py` (ARQ-06) | `sim_core/simulate.py`, `sim_core/experiments.py`, `sim_core/calibracion.py`, `sim_core/sensibilidad.py` | Mismos resultados byte a byte | `test_reproducibility.py` | Claude Code · Codex `t21-refactor-simulate` · no aplica |
| T-22 | `ProcessPoolExecutor` en experimentos (RND-03) | `sim_core/experiments.py` | Mismo resultado que en serie y tiempo menor en ≥ 4 núcleos | `test_experimentos.py::test_paralelo_igual_a_serie` | Claude Code · Codex `t22-procesos-experimentos` · no aplica |
| T-23 | Validar `lote_id` en `/api/agente/recomendar` (SEG-03) | `sim_core/api.py` | `lote_id` fuera del patrón → 422 | `test_api.py` | Claude Code · Codex `t23-validar-lote-id` · Antigravity F-03 |
| T-24 | Fuentes locales y CSP (SEG-04) | `web/frontend/index.html`, `web/frontend/src/styles/` | Sin solicitudes a `fonts.googleapis.com` | E2E F-09 | Claude Code · Codex `t24-fuentes-csp` · Antigravity F-09, F-13 |
| T-25 | Limpiar artefactos del árbol (OPS-05) y borrar el CSV de Vensim huérfano (FUN-08) | `web/backend/.venv`, `web/frontend/.cache`, `.cache/`, `tests/fixtures/vensim/referencia_fresa_d2_e1_e2.csv` | Scripts útiles movidos a `web/frontend/e2e/`; `du -sh web` < 100 MB | `pytest -q` | Claude Code · Codex `t25-limpiar-artefactos` (Antigravity decide qué scripts de `.cache` pasan a `web/frontend/e2e/`) · no aplica |
| T-26 | Decidir el destino de `web/backend/` (ARQ-05) | `web/backend/*`, `README.md` | Eliminado, o con prueba propia y documentado | `test_fixtures_web.py` | Claude Code (decide el destino) · Codex `t26-web-backend` · no aplica |
| T-27 | Objetivo de despliegue documentado (OPS-06) | `web/README.md`, opcional `Dockerfile` | Pasos reproducibles; requiere antes T-07 | manual | Claude Code · Codex `t27-despliegue` · Antigravity F-10 |

---

## Grupos paralelizables (sin archivos en común)

Cada **ola** depende de la anterior. Dentro de una ola, los grupos (carriles) pueden ir en paralelo porque no tocan los mismos archivos.

### Ola 0 (secuencial, bloquea todo)
- **T-01** (versionar la web) → **T-04** (limpieza del historial, si se aprueba). Ambas reescriben o confirman el árbol completo y no deben mezclarse con otros cambios.

### Ola 1
| Carril | Tareas | Archivos principales |
|---|---|---|
| A · Agente LLM | T-05, T-06 | `sim_core/agent_llm.py`, `sim_core/experiments.py` (solo `_cliente_llm_determinista_prompt`/calibración), `.env.example` |
| B · API | T-07 → T-08 → T-09 | `sim_core/api.py`, `sim_core/simulate.py` (solo `validar_config_corrida`), `tests/test_api.py` |
| C · Estadística y telemetría | T-10 | `sim_core/stats.py`, `sim_core/telemetry.py`, `sim_core/datos/` |
| D · Web y fixtures | T-11, T-17 | `web/backend/*`, `web/frontend/src/dominio.ts`, `web/frontend/src/api/datos.ts`, pruebas web |
| E · Documentación | T-18 (sin las partes de T-03 ni T-12) | `CLAUDE.md`, `docs/**`, `README.md`, `AGENTS.md` |

> Conflicto a vigilar: B y T-02 tocan `simulate.py`/`api.py`, así que **T-02 va en el carril B**, antes de T-07. T-10 mueve el geojson que usa el frontend: coordinar con D (D importa la nueva ruta tras C).

### Ola 2
| Carril | Tareas | Archivos |
|---|---|---|
| F · Lógica E3 | T-03 → T-12 → T-19 | `sim_core/strategies.py`, `sim_core/contracts.py`, `contracts.ts`, `web/frontend/src/views/Sala.tsx` |
| G · Contratos | T-13 (después de que F cierre los cambios de contrato) | `tests/test_contracts_ts.py` |
| H · Calidad y CI | T-14, T-15 | `pyproject.toml`, `package.json`, `.github/`, lock |
| I · Config | T-16 | `sim_core/config.py`, `export.py`; toca `api.py` y `agent_llm.py` → **después** de B y A |

### Ola 3 (limpieza)
T-20, T-21, T-22 (mismo módulo `experiments.py` → secuenciales entre sí), T-23 a T-27 (independientes).

Después de las olas 1 y 2: **regenerar datos** (`scripts/correr_experimentos.py`, `scripts/explorar_frontera.py`) y que **Antigravity ejecute `PLAN_QA_E2E.md`** completo.
