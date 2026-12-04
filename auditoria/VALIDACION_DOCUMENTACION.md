# Validación de la documentación — DesvioLab

- **Fecha:** 2026-11-24 · **Base:** `main@7de3600` + árbol de trabajo
- **Estados:** ✅ Correcto · 🕒 Desactualizado · ❌ Error · ➕ Incompleto (falta algo)
- **Cierre (2026-11-25, Fase 3):** la última columna de cada tabla dice cómo se resolvió o justificó cada fila; las columnas anteriores conservan la auditoría original.

Responsable de los cambios: **Claude Code** (dueño de `CLAUDE.md` y `docs/**`), salvo `web/README.md` (**Codex**). **Desde T-37 (2026-11-24) todos los cambios, incluido `web/README.md` (T-35), los hace Claude Code.** Esta auditoría no modificó ningún documento.

## 1. `CLAUDE.md`

| Sección | Estado | Evidencia | Corrección propuesta | Cierre (2026-11-25) |
|---|---|---|---|---|
| §1 Qué se construye / árbol objetivo | 🕒 | El árbol muestra `web/` como raíz de Vite y omite `sim_core/simulate.py`, `scripts/`, `docs/03_arquitectura_hitl/calibracion_agente.md`, `docs/01_…04_`, `web/frontend/`, `web/backend/` y `tests/fixtures/` | Reemplazar el árbol por el real: `web/frontend/` (Vite) + `web/backend/` (alias) + `web/public/` (datos e imágenes). Agregar `simulate.py` ("API pública `simular`"), `scripts/` y `docs/01–04` | ✅ Resuelta en T-18a: árbol real en CLAUDE.md §1 (actualizado con `requirements.lock` en T-15). |
| §2 Constantes | ✅ | Coinciden con `sim_core/params.py` (supuestos marcados en las líneas 58-125) | — | ✅ Sin cambios; `tests/test_fixtures_web.py` verifica además las copias de la web (T-11, FIX07). |
| §3.1–3.4 Ecuaciones | ✅ | `model.py` las implementa; pruebas §8 en verde | — | ✅ Sin cambios. |
| §3.5 (7') y Q_est_rep | ✅ | `model.py` `tau_restante_miope` y `tau_restante_con_reporte`; `test_q_est.py` | — | ✅ Sin cambios. |
| §3.6 Confianza | ➕ | No dice que la aceptación usa **una sola tirada por viaje** (`strategies.py:523`, `disruptions.py:260`) | Declararlo como `SUPUESTO` o cambiarlo (FUN-03) | ✅ Declarada como SUPUESTO en §3.6 (T-18a); la alternativa queda en t19a. |
| §3.8 Eventos | ✅ | `integrator.py` con bisección y `TOL_BISECCION_H` | — | ✅ Sin cambios. |
| §4 Productos | ✅ | `test_arrhenius.py` y `test_shelf_life.py` pasan | — | ✅ Sin cambios. |
| §5 Escenarios e incertidumbre | ➕ | Dice "ε truncado a ±0,5", pero la API acepta cualquier `error_reporte` en `ConfigCorrida` (FUN-07). No define la σ de "±10 % normal truncada" | Aclarar que las sobrescrituras de `ConfigCorrida` se validan contra los mismos rangos y fijar σ y los límites de truncamiento | ✅ σ = 0,05 y truncamiento ±0,10 (t34a, implementado en t34b); límites de las sobrescrituras, incluido `error_reporte ∈ [−0,5; 0,5]` (T-07). |
| §5 Números aleatorios comunes | ❌ (en datos) | "réplica r usa seed = base + r". La corrida exportada `fresa-D3-E3-r007` usa la semilla 42 (FUN-01) | Agregar la regla "toda corrida con `replica = r` usa `semilla = 42 + r`; el `run_id` incluye la semilla si difiere" y corregir el export | ✅ Semilla canónica 42 + r y `run_id` con sufijos (T-02); r007 con semilla 49, regenerada en T-36. |
| §6 E3 | ➕ | Falta la regla de re-consulta tras un rechazo (solicitud 10) y que la Sala IA admite **una sola** decisión por corrida y no reinvoca después de ella (FUN-04) | Agregar ambas reglas (o la decisión de cambiarlas) y la entrada en §11 | ✅ Re-consulta y segundo rechazo (T-03, FIX04); varias decisiones humanas por corrida (T-12, FIX05). |
| §6 Agentes (LLM: "clave por `.env`") | ❌ | `python-dotenv` no se usa en ningún módulo; `agent_llm.py:124-128` lee solo `os.environ` | Documentar `DESVIOLAB_LLM_API_KEY`/`OPENAI_API_KEY`, `DESVIOLAB_LLM_API_URL` y `DESVIOLAB_LLM_MODEL` (por defecto `gpt-4o-mini`) y que `.env` se carga solo tras corregir FUN-05 | ✅ `.env` cargado con python-dotenv y variables documentadas (T-05); caché por cliente e identidad, log sin credenciales (FIX06, FIX13). |
| §7 Diseño experimental | ✅ | `experiments.py`, `stats.py` | Mencionar que los fallos de SciPy devuelven p = 1 (CAL-02) hasta que se corrija | ✅ p = `null` con motivo, nunca p = 1 por un fallo (T-10, FIX03, FIX12); empates exactos y resolución de los indicadores declarados. |
| §8 Tabla de pruebas | 🕒 | Existen los 12 archivos, pero `test_reproducibility.py` cubre además API, LLM, E3 y calibración. No figura la prueba de API ni la de la web | Agregar `test_api.py` y las pruebas de la web cuando existan (PRU-01/02) | ✅ Filas de `test_api.py` (T-09), lint/CI (T-14) y paridad de contratos (T-13); recuento al día. |
| §9.1 Roles | 🕒 | Asigna `sim_core/**` y `tests/**` a Antigravity. El nuevo esquema (esta auditoría) asigna la implementación a Codex y el QA/E2E a Antigravity | Reescribir §9.1 y la tabla de propiedad de carpetas; crear `AGENTS.md` coherente (ver `CONVENCIONES.md`) **Resuelto el 2026-11-24 (ver CLAUDE.md §11).** | ✅ (T-37, FIX01). |
| §9.2 Reglas | ➕ | No hay convención de ramas ni de commits (solo `main` y 3 commits). La regla 9 no exige lint | Agregar ramas por tarea, mensajes de commit y `ruff` + `tsc` en la definición de terminado **Resuelto el 2026-11-24 (ver CLAUDE.md §11).** | ✅ (T-37, FIX10; regla 9 con `ruff format` y ESLint desde T-14). |
| §9.3 Stack | ❌ | Declara Recharts y Leaflet + react-leaflet. `web/frontend/package.json` solo tiene `katex`, `react` y `react-dom` (gráficas SVG propias y mapa esquemático local). `cd web && npm run dev` requiere antes `npm --prefix frontend install` | Actualizar el stack real y los comandos | ✅ Stack real y comandos (T-18a, T-14, T-15). |
| §10 Notas | ✅ | Coherentes con los resultados | — | ✅ Revisada tras T-36 (la nota de E2 en D3 sigue vigente con los datos nuevos). |
| §11 Registro de cambios | ➕ | Le faltan las entradas de la decisión sobre la solicitud 10 y del cambio de roles | Agregarlas cuando se decidan | ✅ Entradas de la solicitud 10 (t03a/t03b) y de los roles (T-37). |

## 2. `README.md` (raíz)

| Sección | Estado | Evidencia | Corrección propuesta | Cierre (2026-11-25) |
|---|---|---|---|---|
| Presentación / E1–E3 | ✅ | — | — | ✅ — |
| Estructura | 🕒 | Describe `web/backend/` como "API de ejemplo"; es un alias de `sim_core.api` (`web/backend/main.py`) más generadores de fixtures | "alias de compatibilidad y generadores de fixtures históricos" | ✅ «alias de compatibilidad de `sim_core.api` y generadores de fixtures» (T-18a). |
| Instalación | ➕ | Solo trae comandos de PowerShell. En WSL, `python3` (3.14) no tiene dependencias y el `.venv` es de Windows | Agregar una variante bash/WSL (`python3.11 -m venv .venv && source .venv/bin/activate`) o aclarar que el entorno soportado es Windows | ✅ Variante bash/WSL (T-18a) y `requirements.lock` (T-15). |
| Uso §1 (Python) | ✅ | La firma `simular(..., rechazo=, nominal=, q_d=, alpha=)` coincide con `simulate.py:93-110` | — | ✅ — |
| Uso §2 (reproducir) | ➕ | Dice "reproducibles byte a byte", pero no hay versiones fijadas (OPS-02) | Añadir "con las versiones de `requirements.lock`" cuando exista | ✅ «byte a byte con las versiones de `requirements.lock`» y `metadatos.json` con versiones (T-15). |
| Uso §3 (API y web) | ✅ | Los 10 endpoints coinciden con `api.py` | Advertir que `usar_llm` en `/api/simular` usa la clave del servidor (SEG-02) | ✅ `usar_llm` bloqueado salvo `DESVIOLAB_PERMITIR_LLM=1` (T-07), documentado en README §5 y `web/README.md` (T-35). |
| Uso §4 (vistas) | ✅ | — | — | ✅ — |
| Uso §5 (LLM) | ❌ | "la clave correspondiente en un archivo `.env`": no se carga (FUN-05). No nombra `DESVIOLAB_LLM_API_KEY` ni `DESVIOLAB_LLM_API_URL` | Corregir y enlazar a `.env.example` | ✅ Variables y `.env.example` (T-05). |
| Aviso de datos personales | ➕ | El archivo ya está en el historial de git (SEG-01) | "retirarlo **del historial** (no basta con borrarlo) antes de crear un remoto" | ✅ Retirado del historial (T-04). |
| (falta) | ➕ | No hay sección de pruebas y calidad (`ruff`), de contribución ni de licencia | Agregar "Desarrollo" con los comandos de `CONVENCIONES.md` | ✅ Sección «Desarrollo» del README con pruebas, lint y formato (T-18a, T-14). |

## 3. `web/README.md` (sin versionar)

| Sección | Estado | Evidencia | Corrección propuesta | Cierre (2026-11-25) |
|---|---|---|---|---|
| Desarrollo local | ✅ | Comandos válidos; `tsc` y `vite build` verificados | — | ✅ — |
| Sala IA | ➕ | "Sala IA muestra la primera recomendación E3": no dice que solo se admite una decisión por corrida ni que no hay re-consultas (FUN-04) | Documentar la limitación | ✅ Varias decisiones y re-consulta (T-35, tras T-12). |
| Build de producción | ➕ | Pide reenviar `/api/*` en producción sin advertir de la falta de autenticación y límites (SEG-02) | Agregar una advertencia de seguridad | ✅ Aviso de seguridad (T-35). |
| Fixtures | ✅ | `python -B -m web.backend.generar_fixtures` | Añadir que duplica parámetros (ARQ-03) hasta corregirlo | ✅ Toman los parámetros de `sim_core.params` (T-11, FIX07); ya no duplican. |
| (archivo) | ❌ | No está en git (ARQ-01) | Versionarlo | ✅ Versionado (T-01). |

## 4. `docs/gestion/TABLERO.md`

| Sección | Estado | Evidencia | Corrección propuesta | Cierre (2026-11-25) |
|---|---|---|---|---|
| Encabezado (contrato 1.0.0) | ✅ | `contracts.py:26` y `contracts.ts` | — | ✅ Contrato 1.4.0, verificado por `test_contracts_ts.py` (T-13). |
| §1 Checklist W1–W13 | ❌ (estado) | Marcadas `[x]`, pero el código no está en git (ARQ-01). W2 y W4 citan rutas `web/src/…` | Mantener W13 abierta hasta el commit y corregir las rutas a `web/frontend/src/…` | ✅ Rutas `web/frontend/src/…` y código versionado (T-01). |
| §1 I4 | ➕ | No menciona que `fresa-D3-E3-r007` se exportó con la semilla 42 | Agregar una nota y la solicitud correspondiente (FUN-01) | ✅ r007 con semilla 49 (T-02) y datos regenerados en T-36. |
| §2 Dependencias | ✅ | — | — | ✅ — |
| §3.1–3.3 Contratos y ejemplos | ✅ | `test_contracts.py` valida los ejemplos de §3.3 | — | ✅ — |
| §3.2 API | ➕ | No documenta `X-Contract-Version` (`api.py:218-223`), el 404 (`api.py:234-237`) ni el 422 de una decisión duplicada | Agregar los códigos y la cabecera | ✅ `X-Contract-Version`, 404, 409, 422, 500 y la decisión repetida idempotente (T-18, FIX02, T-17). |
| §4 Archivos de `export.py` | 🕒 | "60 archivos"; hay 61 (`ls web/public/data/corridas \| wc -l` → 61, incluye r007) | "60 + `fresa-D3-E3-r007`" | ✅ «60 archivos, más fresa-D3-E3-r007 = 61». |
| §5 Solicitudes | ➕ | La 10 sigue pendiente; faltan solicitudes para los hallazgos de esta auditoría | Registrar las tareas del backlog como solicitudes | ✅ Solicitudes 10–12 cerradas; el resto de hallazgos está en el backlog. |
| §6 Bitácora | ✅ (histórica) | La nota "109/109" del 19-nov es correcta para esa fecha | — | ✅ — |
| Cambio sin confirmar | ➕ | `git diff docs/gestion/TABLERO.md`: W4, W8, W10, W13 y S7–S9 actualizados por Codex sin commit | Confirmarlo junto con `web/` | ✅ Confirmado (T-01). |

## 5. `docs/gestion/DISENO_UI.md`

| Sección | Estado | Evidencia | Corrección propuesta | Cierre (2026-11-25) |
|---|---|---|---|---|
| §0–§5 Referencias, tokens, tipografía, shell, vistas | ✅ (no se auditó el detalle visual) | Los tokens existen en `web/frontend/src/styles/tokens.css` | QA visual en `PLAN_QA_E2E.md` | ✅ La verificación visual corresponde al E2E de Antigravity (`PLAN_QA_E2E.md`). |
| §1 (ruta de tokens) | 🕒 | `web/src/styles/tokens.css` (línea 24) | `web/frontend/src/styles/tokens.css` | ✅ `web/frontend/src/styles/tokens.css`. |
| §6 Catálogo de componentes | 🕒 | `web/src/components/` (línea 236). Los componentes reales son `Shell.tsx`, `Graficas.tsx`, `MapaCorredor.tsx`, `TablaCorridas.tsx` y `ui.tsx` | Actualizar la ruta y la lista | ✅ Ruta `web/frontend/src/` y componentes reales. |
| §7 Gráficas (Recharts) | ❌ | Recharts no está en las dependencias; las gráficas son SVG propias (`Graficas.tsx`) | "SVG propio"; conservar las reglas visuales | ✅ «SVG propio, sin librería de gráficas». |
| §8 Mapa (Leaflet + CARTO) | ❌ | Reemplazado por un esquema local (solicitud 8) | Describir el mapa esquemático, el zoom y la interpolación con `corredor.geojson` en su nueva ubicación | ✅ Esquema local en SVG (solicitud 8). |
| §9 Accesibilidad | ✅ / NO VERIFICADO en navegador | — | Validar con `PLAN_QA_E2E.md` §6 | ✅ Verificada en el E2E completo (F-13 PASA: teclado, foco visible, nombres accesibles, contraste AA en ambos temas y 320–1440 px sin desbordes; `web/frontend/e2e/reportes/2026-11-25_completo_E2E.md`). |

## 6. `docs/03_arquitectura_hitl/calibracion_agente.md`

| Sección | Estado | Evidencia | Corrección propuesta | Cierre (2026-11-25) |
|---|---|---|---|---|
| §1–§3 | ✅ | Explica bien que el 15/15 es tautológico | Agregar que `logs/agente/interacciones.jsonl` registra `"modelo": "gpt-4o-mini"` aunque el cliente fue determinista (FUN-06) | ✅ El log registra `cliente` y `cliente_id` (T-06, FIX06, FIX13). |
| §4 Protocolo (cliente y `.env`) | ❌ | "`DESVIOLAB_LLM_API_KEY` en `.env`", que no se carga (FUN-05) | Corregir tras FUN-05 | ✅ (T-05). |
| §5 Conclusión | ✅ | — | — | ✅ — |

## 7. `docs/02_modelo_matematico/`

| Documento · sección | Estado | Evidencia | Corrección propuesta | Cierre (2026-11-25) |
|---|---|---|---|---|
| `modelo_matematico.md` §1–§7 | ✅ | Coincide con `CLAUDE.md` §3 y con el código | — | ✅ — |
| `modelo_matematico.md` §6 (E3) | ➕ | No menciona la tirada única de aceptación (FUN-03) | Agregarla | ✅ Tirada única por viaje, re-consulta y segundo rechazo. |
| `modelo_matematico.md` §8 | ✅ | "113 casos: 112 aprobados y 1 omitido", igual a la ejecución de hoy | — | ✅ Recuento de pruebas actualizado en el cierre (T-36). |
| `guia_vensim.md` §6, punto 5 | 🕒 | "Hoy la prueba usa la semilla 42… El CSV actual (`referencia_fresa_d2_e1_e2.csv`)…". La solicitud 5 ya agregó `nominal=True` y `regresion_sim_core_e1_e2.csv` | Reescribir: "usar `simular(..., nominal=True)`; exportar `referencia_vensim_nominal.csv`" y borrar la referencia al CSV antiguo | ✅ Reescrito con `nominal=True` y `referencia_vensim_nominal.csv`; el CSV huérfano se borra en T-25b. |

## 8. `docs/03_arquitectura_hitl/`

| Documento · sección | Estado | Evidencia | Corrección propuesta | Cierre (2026-11-25) |
|---|---|---|---|---|
| `arquitectura_tecnologica.md` §1–§5 | ✅ (arquitectura objetivo) | Describe MQTT/TLS, un broker y LoRaWAN; la implementación es un **emulador** (`sim_core/telemetry.py`) | Añadir un recuadro "Implementado vs. propuesto" (sin broker ni dispositivos reales) | ✅ Nuevas §6 «Implementado frente a propuesto» y §7 «Arquitectura del software implementado» (cierre, 2026-11-25). |
| `arquitectura_tecnologica.md` §5 (seguridad: "claves en `.env`") | ❌ | FUN-05 | Corregir | ✅ (T-05). |
| `protocolo_hitl.md` §7, línea 99 | ✅ | Ya declara L10 como pendiente | Actualizar cuando se cierre FUN-02 | ✅ L10 resuelta (T-03). |
| `protocolo_hitl.md` §8 Sesiones interactivas | ➕ | No dice que la Sala IA no persiste decisiones (memoria) ni que solo admite una por corrida | Agregar el requisito de persistencia y consentimiento (ARQ-04, FUN-04) | ✅ Varias decisiones por caso (T-12) y fila «Persistencia»: la API guarda en memoria; guardar cada caso hasta T-41. |

## 9. `docs/04_resultados_articulo/` y `docs/01_revision_prisma/`

| Documento | Estado | Evidencia | Corrección propuesta | Cierre (2026-11-25) |
|---|---|---|---|---|
| `informe_final.md` (cifras de pruebas, l. 56, 268, 292) | ✅ | "113 pruebas: 112 + 1 omitida" | — | ✅ Actualizado en el cierre (T-36): 267 pruebas, cifras regeneradas, §4.7 «qué cambió y por qué» y L10 resuelta. |
| `informe_final.md` / `articulo_borrador.md` (resultados E3) | ➕ | Los resultados de E3 dependen de FUN-02 y FUN-03; habrá que regenerarlos tras corregirlos | Marcar en el informe que se regenerarán (Claude Code) | ✅ Resultados de E3 regenerados con la re-consulta (T-03) y la cinética muestreada (t34b); H1–H3 revisadas (informe §4.5, §4.7 y §5; artículo v0.3). |
| `articulo_borrador.md` l. 85 | ✅ | — | — | ✅ — |
| `01_revision_prisma/*` | ➕ (por diseño) | Plantillas con "n = ‹pendiente›"; búsqueda sin ejecutar | Ejecutar el protocolo; sin cambios técnicos | ➕ Justificada: la búsqueda PRISMA es trabajo académico del equipo (OE1), no una corrección técnica; sigue como limitación L9. |

## 10. Documentos que faltan

| Documento | Motivo | Cierre (2026-11-25) |
|---|---|---|
| `.env.example` | Lo prevé `.gitignore` (`!.env.example`) y lo necesita FUN-05 | ✅ (T-05). |
| `AGENTS.md` | Para Codex y Antigravity con el nuevo reparto (base en `CONVENCIONES.md`) | ✅ (T-37, FIX01, T-14). |
| `CONTRIBUTING.md` o la sección "Desarrollo" del README | Ramas, commits, lint y pruebas | ✅ Sección «Desarrollo» del README; no se crea `CONTRIBUTING.md` (no hay colaboradores externos ni remoto). |
| `LICENSE` | No existe; definirla antes de publicar | ➕ Justificada: decisión del equipo y el docente; registrada como T-42 (antes de crear un remoto). |
| `requirements.lock` o `uv.lock` | Reproducibilidad (OPS-02) | ✅ `requirements.lock` (T-15). |
| Diagrama de arquitectura del software (`sim_core` ↔ API ↔ web) | `arquitectura_tecnologica.md` describe la arquitectura IoT objetivo, no la del software actual | ✅ `arquitectura_tecnologica.md` §7 (cierre, 2026-11-25). |
