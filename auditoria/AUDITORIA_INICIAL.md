# Auditoría inicial — DesvioLab

- **Fecha:** 2026-11-24
- **Auditor:** Claude Code (líder técnico / revisor)
- **Nota (T-37, 2026-11-24):** los responsables ("Resp.") de esta auditoría siguen el reparto vigente cuando se escribió. Desde T-37 toda la implementación la hace Claude Code y Codex solo revisa y prueba (`CLAUDE.md` §9.1); los responsables actuales están en `auditoria/BACKLOG_MEJORAS.md`.
- **Alcance:** repositorio completo en `main` (`7de3600`) más el árbol de trabajo sin confirmar (`web/frontend/`, `web/backend/`, `web/README.md`, `web/package.json` y la modificación de `docs/gestion/TABLERO.md`).
- **Modo:** solo lectura. No se modificó código ni documentación. Las únicas escrituras son los archivos de `auditoria/` y temporales fuera del repo (un build de Vite en `%TEMP%`, que se borró, y un script de sondeo en el scratchpad de la sesión).

## Resumen ejecutivo

El núcleo de simulación (`sim_core`) es sólido: implementa fielmente las ecuaciones (1)–(12) y (7') de `CLAUDE.md`, **112 pruebas pasan y 1 se omite** (contraste Vensim pendiente), la cobertura es del **87 %** y `npm audit` reporta **0 vulnerabilidades**. El build del frontend (`tsc` + `vite build`) compila sin errores. Los riesgos están en la integración, la trazabilidad y la operación, no en las ecuaciones:

1. **ARQ-01 (ALTA):** todo el sitio web (`web/frontend`, `web/backend`) está **fuera de git**, aunque el tablero marca W1–W13 como terminadas.
2. **FUN-01 (ALTA):** el `run_id` no identifica de forma única una corrida. La `fresa-D3-E3-r007` exportada y la que muestra la web usan la semilla 42 (la de r000), no 42 + 7, y un `POST /api/simular` con otra semilla o `q0` sobrescribe la corrida canónica.
3. **FUN-02 (ALTA):** la solicitud 10 sigue abierta. E3 no reabre la decisión tras un rechazo y por eso pierde lotes rescatables, lo que afecta a H2.
4. **SEG-01 (ALTA):** `Propuesta Final.docx`, con datos personales, está versionado en el historial de git.
5. **PRU-01/PRU-02 (MEDIA):** la API HTTP solo tiene 50 % de cobertura y no hay pruebas de endpoints. El frontend no tiene ninguna prueba ni CI.

## Evidencia de ejecución

| Comando | Resultado |
|---|---|
| `.venv/Scripts/python.exe -m pytest -q -rs` | `112 passed, 1 skipped in 12.00s`. Omitida: `tests/test_vensim.py:73` (falta `referencia_vensim_nominal.csv`) |
| `pytest --cov=sim_core --cov=web.backend` | TOTAL **87 %**; `api.py` 50 %, `stats.py` 78 %, `agent_llm.py` 77 %, `simulate.py` 81 %; `web.backend` **nunca importado** (0 %) |
| `ruff check sim_core tests scripts web/backend` | **162 hallazgos** (137 corregibles con `--fix`): 86 UP045, 16 RUF100, 14 I001, 7 BLE001, 6 F401, 2 S110… |
| `npm audit --json` (web/frontend) | `{'info': 0, 'low': 0, 'moderate': 0, 'high': 0, 'critical': 0}` |
| `tsc --noEmit -p .` (web/frontend) | exit 0 |
| `vite build` (Node 24.22.0 de Windows, `--outDir` temporal) | `✓ built in 2.19s`; `index` 277,7 kB (89,3 kB gzip), `Modelo` 266,9 kB (80,1 kB gzip) |
| Auditoría de dependencias Python (`pip-audit`) | **NO VERIFICADO**: `pip-audit` no está instalado y no se instaló para no modificar el entorno |
| Sondeo de la API en memoria (`fastapi.testclient`, `GestorSimulacionAPI(precalentar=False)`) | ver FUN-01 y SEG-02 (salidas citadas) |

Entorno: el `.venv` es de Windows (Python 3.11.9). El `python3` de WSL (3.14.4) no tiene dependencias (`ModuleNotFoundError: No module named 'numpy'`), así que las pruebas solo corren con `./.venv/Scripts/python.exe`.

---

## 1. Arquitectura

### ARQ-01 · El sitio web completo no está versionado — ALTA · S · Codex (implementación) + Claude Code (revisión)
- **Evidencia:** `git status --short` → `?? web/README.md`, `?? web/backend/`, `?? web/frontend/`, `?? web/package.json`. `git ls-files` solo contiene de `web/` los archivos `web/.gitkeep`, `web/public/img/*` y `web/public/data/**`. `docs/gestion/TABLERO.md` marca W1–W13 como `[x]`.
- **Impacto:** el código de cinco vistas, la capa de datos y `contracts.ts` dependen solo de la sincronización de OneDrive. No hay historial ni forma de revisar o revertir cambios, y un clon limpio no tiene sitio web. `sim_core/telemetry.py` lee un archivo que tampoco está versionado (ARQ-02).
- **Recomendación:** confirmar `web/frontend/` (sin `node_modules`, `dist`, `.cache`), `web/backend/` (sin `.venv`), `web/README.md` y `web/package.json` en una rama, revisarlos y fusionarlos. Antes, verificar que `.gitignore` excluya `web/backend/.venv/` y `web/frontend/.cache/` (hoy lo hacen los patrones genéricos `.venv/` y `.cache/`).

### ARQ-02 · `sim_core` depende de un archivo del frontend y falla en silencio — MEDIA · S · Codex
- **Evidencia:** `sim_core/telemetry.py:18-20` `RUTA_GEOJSON = …/"web"/"frontend"/"src"/"data"/"corredor.geojson"`; `sim_core/telemetry.py:65-77` `except Exception: pass` y vuelve a coordenadas codificadas. El geojson no está en git (ARQ-01). Hay una tercera copia de la geometría en `web/backend/geografia.py`.
- **Impacto:** dependencia invertida (el núcleo lee de la capa de presentación). En un clon limpio, la telemetría usa otras coordenadas sin avisar y la web y el núcleo pueden desalinearse.
- **Recomendación:** mover el geojson a un recurso del núcleo (p. ej. `sim_core/datos/corredor.geojson`) que `export.py` copie a `web/public/data/`. Eliminar el `except` silencioso (que falle o registre una advertencia) y las copias duplicadas.

### ARQ-03 · Parámetros duplicados fuera de la fuente única — MEDIA · S · Codex
- **Evidencia:** `web/backend/generar_fixtures.py:12-17` vuelve a declarar `PARAMETROS` (Ea, k_ref y vida útil de los 4 productos). `web/backend/mock.py:13-19` vuelve a declarar `ESCENARIOS` con c y duraciones. `web/frontend/src/dominio.ts:51,55` codifica el km 80. `CLAUDE.md` §9.2 regla 3: "Ecuaciones y parámetros solo salen de este archivo".
- **Impacto:** si cambia un parámetro en `params.py`, los fixtures y la web quedan desalineados sin que ninguna prueba lo detecte.
- **Recomendación:** que `generar_fixtures.py`/`mock.py` importen `sim_core.params`, y que la web tome `L_P`/`L` de un JSON exportado (p. ej. agregar constantes de ruta a `parametros.json`, lo que requiere un cambio menor del contrato).

### ARQ-04 · API con estado global en memoria, sin límites y con candado global — MEDIA · M · Codex
- **Evidencia:** `sim_core/api.py:60-69` (diccionarios `corridas`, `decisiones_registradas`, cachés); `api.py:106-128` simula y guarda cualquier `run_id` que cumpla el patrón; `api.py:145-157` y `159-171` ejecutan simulaciones o experimentos completos con `self.candado` tomado.
- **Impacto:** crecimiento de memoria sin cota, decisiones interactivas que se pierden al reiniciar y solicitudes serializadas (ver RND-01).
- **Recomendación:** caché LRU con tamaño máximo, simular fuera del candado y persistir las decisiones interactivas (JSONL en `data/` o SQLite) si las sesiones con humanos son evidencia del estudio.

### ARQ-05 · `web/backend/` es código legado sin pruebas — BAJA · S · Codex
- **Evidencia:** `web/backend/main.py` (5 líneas) solo reexporta `sim_core.api`. `mock.py` (221 líneas) y `generar_fixtures.py` (102) generan fixtures "históricos". Cobertura de `web.backend`: "never imported". `README.md` lo describe como "API de ejemplo".
- **Recomendación:** decidir si se conserva. Si se conserva, darle una prueba mínima; si no, retirarlo y apuntar todo a `sim_core.api`.

### ARQ-06 · Módulos y funciones demasiado grandes — BAJA · M · Codex
- **Evidencia:** `sim_core/experiments.py` (796 líneas) mezcla factorial, calibración LLM y sensibilidad. `sim_core/strategies.py` (586) concentra todo E1–E3 en `ControladorEstrategia`. `sim_core/simulate.py:132-168`, `195-226` y `238-270` repiten tres veces la construcción de `ControladorEstrategia` + `integrar_corrida` con 15 argumentos.
- **Recomendación:** extraer `calibracion.py` y `sensibilidad.py`, y crear un helper `_correr_rama(ctrl_kwargs)` en `simulate.py`.

---

## 2. Funcionalidad (documentación vs. código)

### FUN-01 · `run_id` ambiguo: la misma etiqueta designa corridas distintas — ALTA · M · Codex
- **Evidencia:**
  - `sim_core/simulate.py:44-46`: `run_id = f"{producto}-{escenario}-{estrategia}-r{replica:03d}"`, sin semilla ni sobrescrituras.
  - Exportado: `web/public/data/corridas/fresa-D3-E3-r007.json` → `semilla 42, replica 7, valor 86.2264`, idéntico a `fresa-D3-E3-r000.json` (`semilla 42, replica 0, valor 86.2264`). En cambio, el factorial usa `semilla = semilla_base + r` (`sim_core/experiments.py:138`) y la API, bajo demanda, también usa `SEMILLA_BASE_DEFAULT + rep` (`sim_core/api.py:120`). El precalentado de la API usa la semilla 42 para r007 (`api.py:89-95`).
  - Sondeo en memoria: `POST /api/simular` con `{fresa, D3, E1, semilla 42, replica 7}` y luego con `q0=0.5, semilla=999` → `run_ids: fresa-D3-E1-r007 fresa-D3-E1-r007 | estado1: entregado estado2: perdido`; después `GET /api/corridas/fresa-D3-E1-r007` devuelve `q0: 0.5` (la segunda corrida sobrescribió la primera).
- **Impacto:** la corrida ilustrativa "r007" de la web y del tablero no es la réplica 7 del experimento. Cualquier simulación personalizada reemplaza la canónica para todos los clientes y una decisión de Sala IA puede quedar asociada a una corrida distinta. Esto afecta la trazabilidad de resultados en un proyecto académico.
- **Recomendación:** (a) exportar y precalentar r007 con `semilla = 42 + 7`; (b) incluir la semilla y un hash de las sobrescrituras en el identificador de corridas no canónicas (p. ej. `fresa-D3-E3-r007-s49` o `…-custom-<hash8>`), o rechazar con 409 los `POST` que choquen con un `run_id` canónico. Requiere decidir si cambia el contrato (`CONTRACT_VERSION` minor) → Claude Code.

### FUN-02 · E3 no reabre la decisión tras un rechazo (solicitud 10 abierta) — ALTA · M · Claude Code (spec: regla en `CLAUDE.md` §6) + Codex (implementación)
- **Evidencia:** `sim_core/strategies.py:405-411` `requiere_nueva_decision = (not self.decisiones or rec.accion != self.ultima_accion_recomendada or reporte_actual != self.ultimo_reporte_decidido)`. `docs/gestion/TABLERO.md` §5, fila 10: "Pendiente", con el caso reproducible (fresa D3 E3, semilla 44, r = 2, `q0=0.75`, …, rechazo a t = 3,57 h y siguiente decisión a t = 75,57 h, valor 0 %).
- **Impacto:** E3 pierde lotes que la regla E2 rescata, lo que sesga la comparación de H2. El informe (§4.5) ya atribuye a esto un desperdicio de E3 del 3–20 % en la exploración.
- **Recomendación:** implementar la propuesta de la solicitud 10 (nueva decisión, como máximo una por hora, cuando la acción vigente lleve a pérdida, y escalamiento tras un segundo rechazo), con una prueba del caso reproducible. Antes, Claude Code debe registrar la regla en `CLAUDE.md` §6 y §11.

### FUN-03 · Una sola tirada de aceptación por viaje — MEDIA · S · Claude Code (spec: decisión en `CLAUDE.md` §6) + Codex (implementación)
- **Evidencia:** `sim_core/disruptions.py:260` (`u_aceptacion_operador=u_acep`, una por corrida); `sim_core/strategies.py:523` `acepta = self.u_aceptacion_operador < self.confianza_operador`, usada en todas las decisiones del viaje.
- **Impacto:** si el operador rechaza una vez, rechaza todas las recomendaciones del mismo viaje. Esto amplifica FUN-02 y no está declarado como supuesto en `CLAUDE.md` §6 (que solo dice "acepta con probabilidad `p_acep = C_n`").
- **Recomendación:** decidir si cada decisión usa una tirada independiente (derivada de la semilla y del índice de la decisión, para no romper los números aleatorios comunes) y documentarlo como `SUPUESTO`.

### FUN-04 · El modo interactivo (Sala IA) se comporta distinto del modo simulado — MEDIA · M · Codex
- **Evidencia:** tras una `decision_forzada` no hay reinvocación horaria (`strategies.py:226`, `313`, `364`, `decision_forzada_aplicada`). Solo se admite una decisión por corrida (`api.py:149-152`: "La decisión interactiva de esta corrida ya fue registrada"). La web toma `corrida.recomendaciones[0]` (`web/frontend/src/views/Sala.tsx:35`), mientras que el backend valida contra `ctrl.recomendaciones[-1]` (`simulate.py:173-181`). Además, la recomendación pendiente se reemplaza en el historial (`strategies.py:298` `self.recomendaciones[-1] = rec_actualizada`).
- **Impacto:** en las sesiones con humanos (H3) el ciclo de decisión no es el mismo que en Monte Carlo, y se pierde el historial de recomendaciones. Si el reporte de vía cambia entre la alerta y la respuesta, la validación de `t_alerta_h` podría fallar (**NO VERIFICADO** con un caso concreto).
- **Recomendación:** permitir N decisiones interactivas secuenciales (una por recomendación pendiente) y conservar todas las recomendaciones (agregar en vez de reemplazar). Documentar la diferencia mientras exista.

### FUN-05 · La clave del LLM "en `.env`" no se carga — MEDIA · S · Codex
- **Evidencia:** `pyproject.toml` extra `llm = ["python-dotenv>=1.0"]`, pero `grep -rn dotenv sim_core scripts` no encuentra nada. `sim_core/agent_llm.py:124-128` lee `DESVIOLAB_LLM_API_KEY`/`OPENAI_API_KEY`/`DESVIOLAB_LLM_API_URL` solo de `os.environ`. `CLAUDE.md` §6 y `README.md` §5 dicen "la clave correspondiente en un archivo `.env`". No existe `.env.example`, aunque `.gitignore` lo prevé (`!.env.example`).
- **Impacto:** quien siga el README configura `.env`, la llamada falla y el agente cae en silencio al sustituto (`agent_llm.py:243-265`). La corrida "LLM" resulta ser del sustituto.
- **Recomendación:** llamar a `load_dotenv()` (opcional si el paquete está instalado) en `agent_llm.py` o en `api.py`, crear `.env.example` con las 4 variables y documentarlas.

### FUN-06 · La calibración LLM vs. sustituto no usó un LLM real y el log lo oculta — MEDIA · S · Codex (implementación) + Claude Code (documentación)
- **Evidencia:** `logs/agente/interacciones.jsonl` tiene 171 líneas, todas con `"modelo": "gpt-4o-mini"`. Sin embargo, la calibración usa `_cliente_llm_determinista_prompt` (`sim_core/experiments.py:215-231`), que llama a `recomendar_sustituto`. `agent_llm.py:181` registra el modelo configurado, no el cliente real. `TABLERO.md` §5, solicitud 1: "acuerdo tautológico".
- **Impacto:** no se cumple el criterio de `CLAUDE.md` §6 ("15 corridas LLM vs. sustituto, acuerdo ≥ 80 %") y el log puede leerse como evidencia de un LLM real.
- **Recomendación:** registrar un campo `cliente` (`"openai"`/`"inyectado"`/`"determinista_local"`) y ejecutar la calibración real cuando haya clave.

### FUN-07 · Entradas de `ConfigCorrida` sin acotar — BAJA · S · Codex
- **Evidencia:** `simulate.py:64-90` no valida `error_reporte` (el supuesto de §5 lo trunca a ±0,5). Sondeo: `error_reporte=-5.0` → `200`. `disruptions.py:110` solo recorta D̂ ≥ 0. `inicio_disrupcion_h` y `tau_h_h` no tienen cota superior.
- **Recomendación:** validar `error_reporte ∈ [-0,5; 0,5]`, `inicio_disrupcion_h ≤ tf_h` y `tau_h_h ≤ tf_h`, y responder 422.

### FUN-08 · Contraste con Vensim pendiente y fixture huérfano — BAJA · S · Codex
- **Evidencia:** prueba omitida en `tests/test_vensim.py:73`. `tests/fixtures/vensim/referencia_fresa_d2_e1_e2.csv` sigue versionado, pero `test_vensim.py` solo usa `regresion_sim_core_e1_e2.csv` (línea 41). La solicitud 5 dice "Renombrar".
- **Recomendación:** borrar el CSV antiguo y generar `referencia_vensim_nominal.csv` con Vensim PLE (`docs/02_modelo_matematico/guia_vensim.md` §6).

### Conformidad verificada (sin hallazgo)
- (7') con ramas explícitas y sin `1/c` (`sim_core/model.py` `tau_restante_miope`, líneas ~180-200), °C→K con guardia < 150 K (`model.py` `k_arrhenius_kelvin`). Latches con `activar_*` idempotentes (`model.py` clase `Latches`). Supuestos marcados con `# SUPUESTO:` en `params.py:58-125`. Todo cubierto por las pruebas §8 que pasan.
- Rutas HTTP de `TABLERO.md` §3.2 = rutas de `api.py:239-284` (10/10).

---

## 3. Calidad del código

### CAL-01 · Lint sin configurar ni aplicar — MEDIA · S · Codex
- **Evidencia:** `ruff check` → 162 hallazgos. Importaciones sin uso: `sim_core/integrator.py:15` (`math`), `integrator.py:17` (`Optional`), `stats.py:16`, `tests/test_extremes.py:16`, `tests/test_reproducibility.py:28`, `scripts/explorar_frontera.py:25`. `pyproject.toml` solo fija `line-length` y `target-version`, sin `select` ni formateador. No hay pre-commit.
- **Recomendación:** fijar `[tool.ruff.lint] select = ["E","F","I","UP","B","SIM","BLE"]`, aplicar `ruff check --fix` y `ruff format` en un commit aislado y agregar el lint al CI.

### CAL-02 · Excepciones amplias que silencian errores — MEDIA · S · Codex
- **Evidencia:**
  - `sim_core/stats.py:27-37`: `try: import scipy… except Exception` (son dependencias obligatorias, así que el respaldo es código muerto).
  - `stats.py:205-216`: si `wilcoxon` falla, `p_val = 1.0` sin aviso.
  - `stats.py:354-355`: `except Exception: pass` en el LMM, que pasa a REML propio (al menos queda `motor`).
  - `telemetry.py:75`: `except Exception: pass`.
  - `agent_llm.py:243`: captura cualquier excepción, incluidos errores de programación (se registra en el log).
  - `agent_llm.py:166-168`: el fallo al escribir el log se ignora.
- **Impacto:** un error estadístico se reporta como "no significativo" (p = 1) y puede cambiar conclusiones de H1/H2 sin que nadie lo note.
- **Recomendación:** capturar excepciones concretas (`ValueError`), registrar con `logging.warning` y exponer un campo de diagnóstico. Eliminar los respaldos de importación.

### CAL-03 · Errores internos convertidos en 404 y ocultados por la web — BAJA · S · Codex
- **Evidencia:** `sim_core/api.py:234-237` convierte cualquier `KeyError` en `404 "No existe el recurso"`. `web/frontend/src/api/datos.ts:46-48` trata 404/500/502/503/504 como "API ausente" y carga en silencio los datos exportados.
- **Impacto:** un fallo del backend aparece en la web como "Datos exportados", sin error visible.
- **Recomendación:** lanzar un `NoEncontrado` propio para los 404. En la web, diferenciar 5xx (mostrar error) de "sin conexión" (usar el respaldo).

### CAL-04 · Frontend sin linter, sin ErrorBoundary y con dependencias mixtas — BAJA · S · Codex
- **Evidencia:** `web/frontend/package.json` solo tiene los scripts `dev`/`build`/`preview` (sin `lint` ni `test`) y `"vite": "^7.0.0"` con caret, mientras el resto está fijado. `grep ErrorBoundary` no encuentra nada, y `Modelo.tsx:69` usa `throwOnError: true`.
- **Recomendación:** agregar ESLint (`typescript-eslint`, `react-hooks`), un `ErrorBoundary` por vista y fijar la versión de `vite`.

---

## 4. Seguridad

### SEG-01 · Documento con datos personales en el historial de git — ALTA · S (antes de publicar) / M (si ya se publicó) · Claude Code
- **Evidencia:** `git ls-files` incluye `Propuesta Final.docx`. `README.md` ("Aviso"): "contiene datos personales de los autores (documentos de identidad y correos)". `git remote -v` está vacío (aún no se ha publicado).
- **Impacto:** si se publica el repositorio, los datos personales quedan expuestos en el historial aunque se borre el archivo después.
- **Recomendación:** antes de crear cualquier remoto, retirar el archivo del historial (`git filter-repo --path "Propuesta Final.docx" --invert-paths`), conservar una versión anonimizada fuera del repo o en una ruta ignorada y agregarlo a `.gitignore`. Requiere la aprobación del equipo porque reescribe el historial.

### SEG-02 · API sin autenticación, límites ni control de costos — MEDIA · M · Codex
- **Evidencia (sondeo en memoria):**
  - `usar_llm aceptado: 200`: `POST /api/simular` acepta `usar_llm: true` (`contracts.py:77`). Con una clave en el servidor, cualquier cliente dispara llamadas de pago (`agent_llm.py:117-153`).
  - `GET run_id arbitrario -> 2 corridas`: cada `GET /api/corridas/<producto>-Dx-Ey-rN` con N arbitrario crea una entrada nueva en memoria.
  - `tf=720 dt=0.036 -> 200 2.7s`: hasta ~2,7 s de CPU por solicitud, sin límite de frecuencia.
  - `/api/decision` acepta `actor`, `escalado` y `confianza_operador` enviados por el cliente (`Sala.tsx:141-144`).
- **Mitigantes:** CORS restringido a `localhost:5173/4173` (`api.py:205-216`) y el README liga Uvicorn a `127.0.0.1`. El riesgo crece si se despliega (el `web/README.md` sugiere servir `/api/*` en producción).
- **Recomendación:** desactivar `usar_llm` en la API salvo con una bandera de entorno (`DESVIOLAB_PERMITIR_LLM=1`), poner un límite LRU a las corridas y un límite de frecuencia simple, y agregar una autenticación mínima (token de sesión) para `/api/decision` si se usa fuera de localhost.

### SEG-03 · Entrada libre del cliente dentro del prompt del LLM — BAJA · S · Codex
- **Evidencia:** `agent_llm.py:207` `prompt_usuario = a_json(estado)` incluye `lote_id: str`, que es libre en `/api/agente/recomendar`. La salida se valida estrictamente (`agent_llm.py:89-114`), lo que limita el impacto.
- **Recomendación:** validar `lote_id` con el patrón de `run_id` (`api.py:31`).

### SEG-04 · Recursos externos sin política de seguridad — BAJA · S · Codex
- **Evidencia:** `web/frontend/index.html:8` carga Google Fonts desde un CDN y no hay `Content-Security-Policy`.
- **Recomendación:** alojar las fuentes localmente (también sirve para uso sin conexión) y definir una CSP básica al desplegar.

### Verificado sin hallazgo
- **Secretos:** no hay `.env*` en el repo, `.gitignore` excluye `.env` y `.env.*`, y el log del agente no registra claves (`agent_llm.py:188-262`).
- **Inyección:** no hay SQL. El único `subprocess` (`scripts/correr_experimentos.py:106`) usa argumentos fijos. El único `dangerouslySetInnerHTML` (`Modelo.tsx:69`) recibe ecuaciones KaTeX estáticas del propio código.
- **Validación de contratos:** `desde_dict` rechaza campos desconocidos, tipos erróneos y no finitos (`contracts.py:382-448`).
- **Dependencias npm:** 0 vulnerabilidades. **Dependencias Python: NO VERIFICADO** (ver evidencia de ejecución).

---

## 5. Pruebas

| Área | Estado | Evidencia |
|---|---|---|
| Núcleo `sim_core` (§8 de `CLAUDE.md`) | 12/12 archivos exigidos existen; 112 pasan, 1 omitida | salida de pytest |
| Cobertura | 87 % total | `pytest --cov` |
| API HTTP | **50 %**, sin pruebas de endpoints | `api.py` 50 %; `test_gestor_simulacion_api` (`tests/test_reproducibility.py:237-265`) solo verifica los nombres de las rutas |
| Web (frontend) | **sin pruebas** | `package.json` sin script `test`; la verificación de W13 fue manual (bitácora del 2026-11-20) con scripts en `web/frontend/.cache/` (ignorado por git) |
| Sincronía `contracts.ts` ↔ `contracts.py` | solo la verificación manual de I1 | no hay prueba automatizada |
| CI | no existe | no hay `.github/` y `git remote -v` está vacío |

### PRU-01 · Endpoints HTTP sin pruebas — MEDIA · M · Codex
- **Recomendación:** `tests/test_api.py` con `fastapi.testclient`: los 10 endpoints, 422 (contrato inválido), 404, flujo `simular → decision → corrida reanudada`, la decisión duplicada y la cabecera `X-Contract-Version`.

### PRU-02 · Frontend sin pruebas unitarias ni E2E automatizadas — MEDIA · M · Codex (unitarias) / Antigravity (E2E)
- **Recomendación:** Vitest para `api/datos.ts` (respaldo, versión incompatible) y `dominio.ts`, y Playwright para los flujos de `PLAN_QA_E2E.md`.

### PRU-03 · No hay prueba automática de deriva de contratos — MEDIA · S · Codex
- **Recomendación:** un script que compare los campos de las dataclasses con las interfaces de `contracts.ts` (o que genere `contracts.ts` desde Python) y que falle en el CI.

### PRU-04 · Faltan pruebas de regresión para FUN-01, FUN-02 y FUN-04 — MEDIA · S · Codex
- Se incluyen como criterios de aceptación en el backlog.

### PRU-05 · `test_reproducibility.py` mezcla temas — BAJA · S · Codex
- **Evidencia:** 345 líneas con API, LLM, calibración, S2 y S3 (`tests/test_reproducibility.py:36-315`). La prueba más lenta tarda 25,3 s (`test_calibracion_sensibilidad_lmm_y_export`).
- **Recomendación:** separarlo en `test_api.py`, `test_agente.py`, `test_e3.py` y `test_experimentos.py`, y marcar las lentas con `@pytest.mark.slow`.

---

## 6. Rendimiento

### RND-01 · Experimento completo dentro del candado global — MEDIA · S · Codex
- **Evidencia:** `sim_core/api.py:159-171`: si falta `experimentos/{producto}.json`, `ejecutar_experimento` (450 corridas) se ejecuta con `self.candado` tomado y bloquea todas las demás solicitudes. El frontend corta a los 7 s (`datos.ts:30` `AbortSignal.timeout(7000)`).
- **Recomendación:** no calcular bajo demanda (devolver 404 si no hay exportación) o calcular en segundo plano fuera del candado.

### RND-02 · Simulación dentro del candado en `aplicar_decision` — BAJA · S · Codex
- **Evidencia:** `api.py:146-157`.
- **Recomendación:** simular fuera del candado y registrar de forma atómica.

### RND-03 · Paralelismo con hilos para trabajo CPU-bound — BAJA · S · Codex
- **Evidencia:** `sim_core/experiments.py:147` usa `ThreadPoolExecutor` en un integrador de Python puro (con el GIL, la ganancia es mínima). `README.md` estima 15–25 min para `correr_experimentos.py`.
- **Recomendación:** usar `ProcessPoolExecutor` (manteniendo el orden de resultados para la reproducibilidad).

### RND-04 · Caché del LLM solo en memoria y log sin rotación — BAJA · S · Codex
- **Evidencia:** `agent_llm.py:59` `_CACHE_MEMORIA`; `agent_llm.py:164` escribe en un solo `interacciones.jsonl`, incluidos los aciertos de caché.
- **Recomendación:** caché persistente por hash (`logs/agente/cache/<hash>.json`) para reproducir sin llamar a la API y rotación del log por fecha.

### RND-05 · Datos estáticos y respuestas pesadas — BAJA · S · Codex
- **Evidencia:** `du -sh`: `web/public/data` 14 MB, `web/frontend/dist` 17 MB (copia `public/data`). `ResultadoCorrida` lleva la serie completa y `GET /api/corridas` no tiene paginación (hoy, 61 corridas).
- **Recomendación:** compresión gzip o brotli en el servidor y paginación cuando crezca el índice. Por ahora es aceptable.

---

## 7. Documentación (detalle en `VALIDACION_DOCUMENTACION.md`)

| ID | Sev. | Hallazgo | Evidencia |
|---|---|---|---|
| DOC-01 | MEDIA | El árbol de `CLAUDE.md` §1 no coincide con el repo | No incluye `sim_core/simulate.py`, `scripts/`, `docs/01_…04_`, `docs/03_arquitectura_hitl/calibracion_agente.md` ni `web/frontend` + `web/backend` (el árbol muestra `web/` como raíz de Vite) |
| DOC-02 | MEDIA | El stack declarado no es el real | `CLAUDE.md` §9.3 y `DISENO_UI.md` §7–8: Recharts, Leaflet, CARTO. `web/frontend/package.json`: solo `katex`, `react` y `react-dom`. El mapa es local (solicitud 8) |
| DOC-03 | MEDIA | Configuración del LLM mal documentada | FUN-05 |
| DOC-04 | MEDIA | Los roles cambiaron | `CLAUDE.md` §9.1 asigna `sim_core/**` y `tests/**` a Antigravity; esta auditoría asigna la implementación a Codex y el QA/E2E a Antigravity **Resuelto el 2026-11-24 (ver CLAUDE.md §11).** |
| DOC-05 | BAJA | Rutas `web/src/…` obsoletas | `DISENO_UI.md:24,236,276`; `TABLERO.md` W2 |
| DOC-06 | BAJA | Supuestos de E3 sin declarar | FUN-03 y FUN-04 no aparecen en `CLAUDE.md` §6 |

## 8. Operación

### OPS-01 · Sin CI, sin remoto y sin hooks — MEDIA · S · Claude Code (spec) + Codex (implementación)
- **Evidencia:** no hay `.github/`; `git remote -v` está vacío; solo existe la rama `main`; hay 3 commits.
- **Recomendación:** crear un remoto privado y un workflow con `ruff`, `pytest` (sin las pruebas lentas), `tsc` y `vite build`. Trabajar en ramas por tarea (ver `CONVENCIONES.md`).

### OPS-02 · Entorno no reproducible — MEDIA · S · Codex
- **Evidencia:** `pyproject.toml` usa solo `>=` (p. ej. `numpy>=1.26`) y no hay lock. El `.venv` es de Windows y el Python de WSL (3.14) no tiene dependencias. La reproducibilidad byte a byte (`test_reproducibility.py`) depende de las versiones de NumPy y SciPy. `web/frontend/package.json` no declara `engines`.
- **Recomendación:** generar un lock (`uv lock` o `pip-compile` → `requirements.lock`), registrar las versiones en `metadatos.json` (ya registra el commit) y declarar `"engines": {"node": ">=22.12"}`.

### OPS-03 · Configuración fija en el código — BAJA · S · Codex
- **Evidencia:** orígenes CORS (`api.py:207-212`), proxy `127.0.0.1:8000` (`vite.config.ts:1`), `RUTA_DATA_WEB_DEFAULT` (`export.py:46`) y `RUTA_LOGS_DEFAULT` (`agent_llm.py:52`).
- **Recomendación:** un módulo `sim_core/config.py` que lea variables de entorno con valores por defecto (`DESVIOLAB_CORS_ORIGINS`, `DESVIOLAB_DATA_DIR`, `DESVIOLAB_LOG_DIR`).

### OPS-04 · Sin logging estructurado — BAJA · S · Codex
- **Evidencia:** `grep "import logging"` en `sim_core` y `scripts` no encuentra nada. Fuera del JSONL del agente, nada queda registrado.
- **Recomendación:** usar `logging` con un nivel configurable y registrar las advertencias de CAL-02.

### OPS-05 · Artefactos pesados dentro del árbol fuente — BAJA · S · Codex
- **Evidencia:** `web/backend/.venv` (14 MB, paquetes instalados con `--target` dentro del código), `web/frontend/.cache` (17 MB, capturas y scripts de verificación), `.cache/integracion-web/node_modules` y `desviolab.egg-info`. Git los ignora, pero OneDrive los sincroniza.
- **Recomendación:** borrar o mover los scripts útiles de verificación a `web/frontend/e2e/` (versionados) y el resto fuera de la carpeta de OneDrive.

### OPS-06 · Despliegue no definido — BAJA · M · Codex
- **Evidencia:** `web/README.md` ("Build de producción") describe solo de palabra el reenvío de `/api/*`; no hay `Dockerfile` ni script.
- **Recomendación:** definir un objetivo (por ejemplo, solo local + build estático) y documentarlo. Si se despliega, resolver antes SEG-02.

---

## Tabla consolidada

| ID | Sev. | Esf. | Resp. | Título corto |
|---|---|---|---|---|
| ARQ-01 | ALTA | S | Codex (impl.) + Claude Code (revisión) | Web sin versionar |
| FUN-01 | ALTA | M | Codex | `run_id`/semilla ambiguos; r007 = r000 |
| FUN-02 | ALTA | M | Claude Code (spec) + Codex (impl.) | Solicitud 10: E3 no reabre la decisión |
| SEG-01 | ALTA | S/M | Claude Code | `.docx` con datos personales en el historial |
| ARQ-02 | MEDIA | S | Codex | Núcleo lee el geojson del frontend |
| ARQ-03 | MEDIA | S | Codex | Parámetros duplicados |
| ARQ-04 | MEDIA | M | Codex | Estado en memoria sin límites |
| FUN-03 | MEDIA | S | Claude Code (spec) + Codex (impl.) | Una tirada de aceptación por viaje |
| FUN-04 | MEDIA | M | Codex | Sala IA ≠ ciclo simulado |
| FUN-05 | MEDIA | S | Codex | `.env` no se carga |
| FUN-06 | MEDIA | S | Codex (impl.) + Claude Code (doc.) | Calibración sin LLM; log engañoso |
| CAL-01 | MEDIA | S | Codex | Lint (162) |
| CAL-02 | MEDIA | S | Codex | Excepciones silenciosas (p = 1) |
| SEG-02 | MEDIA | M | Codex | API sin límites; `usar_llm` abierto |
| PRU-01 | MEDIA | M | Codex | Endpoints sin pruebas |
| PRU-02 | MEDIA | M | Codex (unitarias) / Antigravity (E2E) | Web sin pruebas |
| PRU-03 | MEDIA | S | Codex | Deriva de contratos |
| PRU-04 | MEDIA | S | Codex | Regresiones FUN-01/02/04 |
| RND-01 | MEDIA | S | Codex | Experimento en el candado |
| DOC-01…04 | MEDIA | S | Claude Code | Documentación desalineada |
| OPS-01 | MEDIA | S | Claude Code (spec) + Codex (impl.) | Sin CI ni remoto |
| OPS-02 | MEDIA | S | Codex | Sin lock de dependencias |
| ARQ-05, ARQ-06, FUN-07, FUN-08, CAL-03, CAL-04, SEG-03, SEG-04, PRU-05, RND-02…05, DOC-05, DOC-06, OPS-03…06 | BAJA | S–M | varios | ver secciones |

No hay hallazgos CRÍTICOS: nada impide hoy ejecutar las simulaciones ni reproducir los resultados del informe. Los cuatro ALTOS deben resolverse antes de publicar el repositorio o de usar la web en sesiones con humanos.
