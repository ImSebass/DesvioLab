# Validación de la documentación — DesvioLab

- **Fecha:** 2026-11-24 · **Base:** `main@7de3600` + árbol de trabajo
- **Estados:** ✅ Correcto · 🕒 Desactualizado · ❌ Error · ➕ Incompleto (falta algo)

Responsable de los cambios: **Claude Code** (dueño de `CLAUDE.md` y `docs/**`), salvo `web/README.md` (**Codex**). **Desde T-37 (2026-11-24) todos los cambios, incluido `web/README.md` (T-35), los hace Claude Code.** Esta auditoría no modificó ningún documento.

## 1. `CLAUDE.md`

| Sección | Estado | Evidencia | Corrección propuesta |
|---|---|---|---|
| §1 Qué se construye / árbol objetivo | 🕒 | El árbol muestra `web/` como raíz de Vite y omite `sim_core/simulate.py`, `scripts/`, `docs/calibracion_agente.md`, `docs/01_…04_`, `web/frontend/`, `web/backend/` y `tests/fixtures/` | Reemplazar el árbol por el real: `web/frontend/` (Vite) + `web/backend/` (alias) + `web/public/` (datos e imágenes). Agregar `simulate.py` ("API pública `simular`"), `scripts/` y `docs/01–04` |
| §2 Constantes | ✅ | Coinciden con `sim_core/params.py` (supuestos marcados en las líneas 58-125) | — |
| §3.1–3.4 Ecuaciones | ✅ | `model.py` las implementa; pruebas §8 en verde | — |
| §3.5 (7') y Q_est_rep | ✅ | `model.py` `tau_restante_miope` y `tau_restante_con_reporte`; `test_q_est.py` | — |
| §3.6 Confianza | ➕ | No dice que la aceptación usa **una sola tirada por viaje** (`strategies.py:523`, `disruptions.py:260`) | Declararlo como `SUPUESTO` o cambiarlo (FUN-03) |
| §3.8 Eventos | ✅ | `integrator.py` con bisección y `TOL_BISECCION_H` | — |
| §4 Productos | ✅ | `test_arrhenius.py` y `test_shelf_life.py` pasan | — |
| §5 Escenarios e incertidumbre | ➕ | Dice "ε truncado a ±0,5", pero la API acepta cualquier `error_reporte` en `ConfigCorrida` (FUN-07). No define la σ de "±10 % normal truncada" | Aclarar que las sobrescrituras de `ConfigCorrida` se validan contra los mismos rangos y fijar σ y los límites de truncamiento |
| §5 Números aleatorios comunes | ❌ (en datos) | "réplica r usa seed = base + r". La corrida exportada `fresa-D3-E3-r007` usa la semilla 42 (FUN-01) | Agregar la regla "toda corrida con `replica = r` usa `semilla = 42 + r`; el `run_id` incluye la semilla si difiere" y corregir el export |
| §6 E3 | ➕ | Falta la regla de re-consulta tras un rechazo (solicitud 10) y que la Sala IA admite **una sola** decisión por corrida y no reinvoca después de ella (FUN-04) | Agregar ambas reglas (o la decisión de cambiarlas) y la entrada en §11 |
| §6 Agentes (LLM: "clave por `.env`") | ❌ | `python-dotenv` no se usa en ningún módulo; `agent_llm.py:124-128` lee solo `os.environ` | Documentar `DESVIOLAB_LLM_API_KEY`/`OPENAI_API_KEY`, `DESVIOLAB_LLM_API_URL` y `DESVIOLAB_LLM_MODEL` (por defecto `gpt-4o-mini`) y que `.env` se carga solo tras corregir FUN-05 |
| §7 Diseño experimental | ✅ | `experiments.py`, `stats.py` | Mencionar que los fallos de SciPy devuelven p = 1 (CAL-02) hasta que se corrija |
| §8 Tabla de pruebas | 🕒 | Existen los 12 archivos, pero `test_reproducibility.py` cubre además API, LLM, E3 y calibración. No figura la prueba de API ni la de la web | Agregar `test_api.py` y las pruebas de la web cuando existan (PRU-01/02) |
| §9.1 Roles | 🕒 | Asigna `sim_core/**` y `tests/**` a Antigravity. El nuevo esquema (esta auditoría) asigna la implementación a Codex y el QA/E2E a Antigravity | Reescribir §9.1 y la tabla de propiedad de carpetas; crear `AGENTS.md` coherente (ver `CONVENCIONES.md`) **Resuelto el 2026-11-24 (ver CLAUDE.md §11).** |
| §9.2 Reglas | ➕ | No hay convención de ramas ni de commits (solo `main` y 3 commits). La regla 9 no exige lint | Agregar ramas por tarea, mensajes de commit y `ruff` + `tsc` en la definición de terminado **Resuelto el 2026-11-24 (ver CLAUDE.md §11).** |
| §9.3 Stack | ❌ | Declara Recharts y Leaflet + react-leaflet. `web/frontend/package.json` solo tiene `katex`, `react` y `react-dom` (gráficas SVG propias y mapa esquemático local). `cd web && npm run dev` requiere antes `npm --prefix frontend install` | Actualizar el stack real y los comandos |
| §10 Notas | ✅ | Coherentes con los resultados | — |
| §11 Registro de cambios | ➕ | Le faltan las entradas de la decisión sobre la solicitud 10 y del cambio de roles | Agregarlas cuando se decidan |

## 2. `README.md` (raíz)

| Sección | Estado | Evidencia | Corrección propuesta |
|---|---|---|---|
| Presentación / E1–E3 | ✅ | — | — |
| Estructura | 🕒 | Describe `web/backend/` como "API de ejemplo"; es un alias de `sim_core.api` (`web/backend/main.py`) más generadores de fixtures | "alias de compatibilidad y generadores de fixtures históricos" |
| Instalación | ➕ | Solo trae comandos de PowerShell. En WSL, `python3` (3.14) no tiene dependencias y el `.venv` es de Windows | Agregar una variante bash/WSL (`python3.11 -m venv .venv && source .venv/bin/activate`) o aclarar que el entorno soportado es Windows |
| Uso §1 (Python) | ✅ | La firma `simular(..., rechazo=, nominal=, q_d=, alpha=)` coincide con `simulate.py:93-110` | — |
| Uso §2 (reproducir) | ➕ | Dice "reproducibles byte a byte", pero no hay versiones fijadas (OPS-02) | Añadir "con las versiones de `requirements.lock`" cuando exista |
| Uso §3 (API y web) | ✅ | Los 10 endpoints coinciden con `api.py` | Advertir que `usar_llm` en `/api/simular` usa la clave del servidor (SEG-02) |
| Uso §4 (vistas) | ✅ | — | — |
| Uso §5 (LLM) | ❌ | "la clave correspondiente en un archivo `.env`": no se carga (FUN-05). No nombra `DESVIOLAB_LLM_API_KEY` ni `DESVIOLAB_LLM_API_URL` | Corregir y enlazar a `.env.example` |
| Aviso de datos personales | ➕ | El archivo ya está en el historial de git (SEG-01) | "retirarlo **del historial** (no basta con borrarlo) antes de crear un remoto" |
| (falta) | ➕ | No hay sección de pruebas y calidad (`ruff`), de contribución ni de licencia | Agregar "Desarrollo" con los comandos de `CONVENCIONES.md` |

## 3. `web/README.md` (sin versionar)

| Sección | Estado | Evidencia | Corrección propuesta |
|---|---|---|---|
| Desarrollo local | ✅ | Comandos válidos; `tsc` y `vite build` verificados | — |
| Sala IA | ➕ | "Sala IA muestra la primera recomendación E3": no dice que solo se admite una decisión por corrida ni que no hay re-consultas (FUN-04) | Documentar la limitación |
| Build de producción | ➕ | Pide reenviar `/api/*` en producción sin advertir de la falta de autenticación y límites (SEG-02) | Agregar una advertencia de seguridad |
| Fixtures | ✅ | `python -B -m web.backend.generar_fixtures` | Añadir que duplica parámetros (ARQ-03) hasta corregirlo |
| (archivo) | ❌ | No está en git (ARQ-01) | Versionarlo |

## 4. `docs/TABLERO.md`

| Sección | Estado | Evidencia | Corrección propuesta |
|---|---|---|---|
| Encabezado (contrato 1.0.0) | ✅ | `contracts.py:26` y `contracts.ts` | — |
| §1 Checklist W1–W13 | ❌ (estado) | Marcadas `[x]`, pero el código no está en git (ARQ-01). W2 y W4 citan rutas `web/src/…` | Mantener W13 abierta hasta el commit y corregir las rutas a `web/frontend/src/…` |
| §1 I4 | ➕ | No menciona que `fresa-D3-E3-r007` se exportó con la semilla 42 | Agregar una nota y la solicitud correspondiente (FUN-01) |
| §2 Dependencias | ✅ | — | — |
| §3.1–3.3 Contratos y ejemplos | ✅ | `test_contracts.py` valida los ejemplos de §3.3 | — |
| §3.2 API | ➕ | No documenta `X-Contract-Version` (`api.py:218-223`), el 404 (`api.py:234-237`) ni el 422 de una decisión duplicada | Agregar los códigos y la cabecera |
| §4 Archivos de `export.py` | 🕒 | "60 archivos"; hay 61 (`ls web/public/data/corridas \| wc -l` → 61, incluye r007) | "60 + `fresa-D3-E3-r007`" |
| §5 Solicitudes | ➕ | La 10 sigue pendiente; faltan solicitudes para los hallazgos de esta auditoría | Registrar las tareas del backlog como solicitudes |
| §6 Bitácora | ✅ (histórica) | La nota "109/109" del 19-nov es correcta para esa fecha | — |
| Cambio sin confirmar | ➕ | `git diff docs/TABLERO.md`: W4, W8, W10, W13 y S7–S9 actualizados por Codex sin commit | Confirmarlo junto con `web/` |

## 5. `docs/DISENO_UI.md`

| Sección | Estado | Evidencia | Corrección propuesta |
|---|---|---|---|
| §0–§5 Referencias, tokens, tipografía, shell, vistas | ✅ (no se auditó el detalle visual) | Los tokens existen en `web/frontend/src/styles/tokens.css` | QA visual en `PLAN_QA_E2E.md` |
| §1 (ruta de tokens) | 🕒 | `web/src/styles/tokens.css` (línea 24) | `web/frontend/src/styles/tokens.css` |
| §6 Catálogo de componentes | 🕒 | `web/src/components/` (línea 236). Los componentes reales son `Shell.tsx`, `Graficas.tsx`, `MapaCorredor.tsx`, `TablaCorridas.tsx` y `ui.tsx` | Actualizar la ruta y la lista |
| §7 Gráficas (Recharts) | ❌ | Recharts no está en las dependencias; las gráficas son SVG propias (`Graficas.tsx`) | "SVG propio"; conservar las reglas visuales |
| §8 Mapa (Leaflet + CARTO) | ❌ | Reemplazado por un esquema local (solicitud 8) | Describir el mapa esquemático, el zoom y la interpolación con `corredor.geojson` en su nueva ubicación |
| §9 Accesibilidad | ✅ / NO VERIFICADO en navegador | — | Validar con `PLAN_QA_E2E.md` §6 |

## 6. `docs/calibracion_agente.md`

| Sección | Estado | Evidencia | Corrección propuesta |
|---|---|---|---|
| §1–§3 | ✅ | Explica bien que el 15/15 es tautológico | Agregar que `logs/agente/interacciones.jsonl` registra `"modelo": "gpt-4o-mini"` aunque el cliente fue determinista (FUN-06) |
| §4 Protocolo (cliente y `.env`) | ❌ | "`DESVIOLAB_LLM_API_KEY` en `.env`", que no se carga (FUN-05) | Corregir tras FUN-05 |
| §5 Conclusión | ✅ | — | — |

## 7. `docs/02_modelo_matematico/`

| Documento · sección | Estado | Evidencia | Corrección propuesta |
|---|---|---|---|
| `modelo_matematico.md` §1–§7 | ✅ | Coincide con `CLAUDE.md` §3 y con el código | — |
| `modelo_matematico.md` §6 (E3) | ➕ | No menciona la tirada única de aceptación (FUN-03) | Agregarla |
| `modelo_matematico.md` §8 | ✅ | "113 casos: 112 aprobados y 1 omitido", igual a la ejecución de hoy | — |
| `guia_vensim.md` §6, punto 5 | 🕒 | "Hoy la prueba usa la semilla 42… El CSV actual (`referencia_fresa_d2_e1_e2.csv`)…". La solicitud 5 ya agregó `nominal=True` y `regresion_sim_core_e1_e2.csv` | Reescribir: "usar `simular(..., nominal=True)`; exportar `referencia_vensim_nominal.csv`" y borrar la referencia al CSV antiguo |

## 8. `docs/03_arquitectura_hitl/`

| Documento · sección | Estado | Evidencia | Corrección propuesta |
|---|---|---|---|
| `arquitectura_tecnologica.md` §1–§5 | ✅ (arquitectura objetivo) | Describe MQTT/TLS, un broker y LoRaWAN; la implementación es un **emulador** (`sim_core/telemetry.py`) | Añadir un recuadro "Implementado vs. propuesto" (sin broker ni dispositivos reales) |
| `arquitectura_tecnologica.md` §5 (seguridad: "claves en `.env`") | ❌ | FUN-05 | Corregir |
| `protocolo_hitl.md` §7, línea 99 | ✅ | Ya declara L10 como pendiente | Actualizar cuando se cierre FUN-02 |
| `protocolo_hitl.md` §8 Sesiones interactivas | ➕ | No dice que la Sala IA no persiste decisiones (memoria) ni que solo admite una por corrida | Agregar el requisito de persistencia y consentimiento (ARQ-04, FUN-04) |

## 9. `docs/04_resultados_articulo/` y `docs/01_revision_prisma/`

| Documento | Estado | Evidencia | Corrección propuesta |
|---|---|---|---|
| `informe_final.md` (cifras de pruebas, l. 56, 268, 292) | ✅ | "113 pruebas: 112 + 1 omitida" | — |
| `informe_final.md` / `articulo_borrador.md` (resultados E3) | ➕ | Los resultados de E3 dependen de FUN-02 y FUN-03; habrá que regenerarlos tras corregirlos | Marcar en el informe que se regenerarán (Claude Code) |
| `articulo_borrador.md` l. 85 | ✅ | — | — |
| `01_revision_prisma/*` | ➕ (por diseño) | Plantillas con "n = ‹pendiente›"; búsqueda sin ejecutar | Ejecutar el protocolo; sin cambios técnicos |

## 10. Documentos que faltan

| Documento | Motivo |
|---|---|
| `.env.example` | Lo prevé `.gitignore` (`!.env.example`) y lo necesita FUN-05 |
| `AGENTS.md` | Para Codex y Antigravity con el nuevo reparto (base en `CONVENCIONES.md`) |
| `CONTRIBUTING.md` o la sección "Desarrollo" del README | Ramas, commits, lint y pruebas |
| `LICENSE` | No existe; definirla antes de publicar |
| `requirements.lock` o `uv.lock` | Reproducibilidad (OPS-02) |
| Diagrama de arquitectura del software (`sim_core` ↔ API ↔ web) | `arquitectura_tecnologica.md` describe la arquitectura IoT objetivo, no la del software actual |
