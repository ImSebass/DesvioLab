# Backlog de mejoras — DesvioLab

- **Fecha:** 2026-11-24 · **Fuente:** `AUDITORIA_INICIAL.md` (los IDs entre paréntesis remiten a los hallazgos)
- **Orden:** prioridad descendente (no hay CRÍTICAS; primero las ALTAS).
- **Responsables (según `CLAUDE.md` §9.1, reparto de T-37):** Claude Code hace la spec, la implementación (código y pruebas unitarias), la documentación y la integración en `main`; Codex revisa los diffs y ejecuta las pruebas en los puntos de control, sin escribir código; Antigravity ejecuta los flujos E2E indicados en los puntos de control y reporta fallos sin tocar el código de producción. Flujo: spec → implementación → integración → punto de control (revisión y E2E) → cierre.
- **Definición de terminado común (para integrar):** la de `CLAUDE.md` §9.2 regla 9: `python -m pytest -q` en verde, `ruff check` sin errores en los archivos tocados, `npm run build` si se toca `web/`, sin `NaN`/`inf` en el JSON, contrato validado, tablero y §11 actualizados. La tarea se integra como `[x] revisión y E2E pendientes`; la revisión de Codex y el E2E de Antigravity se hacen por lotes en los puntos de control. Una rama por tarea; commits que empiezan por el ID (`T-02: …`).

> **Orden interno `tNNa`/`tNNb` (`CLAUDE.md` §9.1):** cuando una tarea cambia la spec y el código, se divide en `tNNa` (spec: `CLAUDE.md`, `contracts.py`, documentación) y `tNNb` (código y pruebas); las dos las hace Claude Code y `tNNa` se integra antes que `tNNb`. Un cambio de `sim_core/contracts.py` sube `CONTRACT_VERSION` en `tNNa` y se replica en `contracts.ts` en `tNNb`.

---

## Prioridad ALTA

### T-46 · `Q0 ~ U(0,80; 0,90)` y rechazo `"statu_quo"` como caso principal (pedido del equipo, 2026-11-26; hallazgo EX-05 de la auditoría del 2026-11-26)
- **Responsable:** spec, implementación, regeneración e integración: Claude Code (rama `t46-q0-caso-principal`) · revisión: Codex · E2E: Antigravity (F-01, F-04, F-05, F-06 sobre los datos nuevos).
- **Archivos:** `CLAUDE.md` §1, §2, §5, §6, §7, §10, §11; `sim_core/params.py`, `sim_core/disruptions.py`, `sim_core/simulate.py`, `sim_core/experiments.py`, `sim_core/trust.py`; `scripts/correr_experimentos.py`; pruebas que dependan del rango de Q0 o del modo de rechazo; `docs/04_resultados_articulo/` (evidencia anterior, datos, figuras, informe, artículo); `auditoria/PARA_EL_DOCENTE.md`, `README.md`; `web/public/data/` (solo por `export.py`).
- **Descripción:** adoptar como caso principal el supuesto del documento de ajustes metodológicos (16-nov-2026): `Q0 ~ U(0,80; 0,90)`, `Q0 = 0,85` en modo nominal y la semántica de rechazo `"statu_quo"`. Conservar los resultados de T-36 como evidencia (`evidencia/q0_095_100_rechazo_contraria/`, commit `fde365e`). Escenario de sensibilidad «lote recién cosechado» (`Q0 ~ U(0,95; 1,00)`) reproducible con el código nuevo (`--q0-recien-cosechado`). Regenerar todo desde un árbol limpio con `usar_llm=false`.
- **Criterios:** el orden de extracción de los números aleatorios no cambia; con la semilla base, Q0 cae en [0,80; 0,90]; definición de terminado de §9.2 regla 9; `auditoria/revisiones/T-46_comparativa.md` con la tabla antes/después; todas las cifras del informe, el artículo y el documento para el docente salen de los CSV nuevos.
- **Fuera de alcance (solo informe):** los demás parámetros que difieren del documento de ajustes (rango de Ea, k_ref ±20 %, error log-normal, C0) y T-43, que es una decisión del equipo.

### T-47 · Asistente conversacional real en la Sala IA (hallazgo UX-03 de la auditoría del 2026-11-26) — empieza cuando T-46 esté integrada
- **Responsable:** Claude Code (rama `t47-asistente-sala`) · revisión: Codex · E2E: Antigravity (flujos de la Sala).
- **Descripción:** separar el agente de decisión (sin cambios) de un asistente conversacional nuevo (`sim_core/asistente.py`) que explica y responde, anclado a lo que el operador sabe en el instante de la decisión. Proveedor configurable (compatible con OpenAI o con Gemini), `POST /api/sala/preguntar`, contrato 1.5.0, caché, registro JSONL persistente, bloqueado salvo `DESVIOLAB_PERMITIR_CHAT=1`, y un respaldo visible «Modo sin IA: respuestas predefinidas». Pruebas sin red. Script de calibración real preparado con estimación de costo, **sin ejecutarlo sin autorización**.
- **Estado:** integrada el 2026-11-26 (`t47a` spec + contrato 1.5.0, `t47b` código); revisión y E2E pendientes. Spec en `CLAUDE.md` §6 («Asistente conversacional de la Sala IA»). La calibración real con LLM está preparada (`scripts/calibrar_agente_llm.py`) y **no se ha ejecutado**: necesita la autorización del equipo.
- **E2E (Antigravity):** S-01 a S-06 de la lista de la tarea (Sala sin API, con API y chat bloqueado, con chat habilitado mediante un proveedor de prueba, límite por sesión, ciclo pendiente y lote sin alerta).

### T-54 · Reorganización de carpetas (pedido del equipo, 2026-12-03; opción A) — integrada el 2026-12-03 (revisión pendiente; E2E: no aplica)
- **Responsable:** Claude Code (rama `t54-reorganizar-carpetas`) · revisión: Codex · E2E: no aplica (no cambia código de producción ni datos).
- **Descripción:** ordenar el repositorio por tipo de contenido sin mover el código (`sim_core/`, `web/`, `scripts/`, `tests/` quedan igual, para no romper imports, empaquetado ni CI). Raíz solo con README, `CLAUDE.md`, `AGENTS.md` y configuración. Movimientos:
  - `docs/TABLERO.md`, `docs/DISENO_UI.md` → `docs/gestion/`; `Referencias/` → `docs/gestion/referencias_ui/`.
  - `docs/calibracion_agente.md` → `docs/03_arquitectura_hitl/calibracion_agente.md`.
  - `docs/entregables/` → `docs/05_entregables/`.
  - Material local no versionado de la raíz (propuesta `.docx`/`.pdf`, guías de estudio, póster) → `material/` (ignorada por `.gitignore`, salvo su `README.md`).
  - `auditoria/PARA_LA_TUTORA.md` (nota de redirección) se elimina; la ruta queda en el mapa.
  - Índices nuevos: `docs/README.md` y `auditoria/README.md`; mapa de rutas viejas → nuevas en `auditoria/revisiones/T-54_mapa_rutas.md`.
- **Criterios:** rutas actualizadas en el código, las pruebas, los scripts y la documentación viva; **no** se editan los reportes de Codex y Antigravity ni las entradas históricas (CLAUDE.md §11, `auditoria/revisiones/`, bitácora del tablero), que se traducen con el mapa; `pytest`, `ruff check`, `ruff format --check` en verde; `scripts/generar_documentos.py` escribe en `docs/05_entregables/`.

### T-53 · Documentos entregables en APA 7 — integrada el 2026-11-27 (revisión pendiente; E2E: no aplica)
- **Alcance:** solo documentación. Cinco documentos en `docs/05_entregables/` (informe final, artículo, documento para el docente, adenda a la propuesta y anexos técnicos A–G), generados con `scripts/generar_documentos.py` desde los Markdown; correcciones de redacción del lote 5 (I8, I9, I10, M4–M7); `PARA_LA_TUTORA.md` → `PARA_EL_DOCENTE.md`.
- **Pendiente del equipo:** nombre de la universidad y curso para la portada (no figuran en la propuesta), revisión de `docs/05_entregables/fuentes/referencias_por_verificar.md` y dibujo de los diagramas Mermaid de los anexos (hoy se transcribe su código).
- **Siguen abiertos:** los hallazgos de código del lote 5 (B1, B2, I1–I7, I11, M1–M3, M8) y el E2E S-01..S-07.

### T-52 · Segunda calibración del agente con `gemini-4-carbon` (trabajo futuro)
- **Origen:** T-51, opción 2. Preregistro en `docs/03_arquitectura_hitl/calibracion_agente.md` §7 (commit `42516ab`), anterior a cualquier ejecución.
- **Bloqueo:** la cuenta está en el nivel gratuito, donde `gemini-4-carbon` tiene cupo 0 (HTTP 429). El equipo decidió no activar la facturación por ahora.
- **Para ejecutarla:** activar la facturación en Google AI Studio y lanzar el comando del §7. Costo estimado: unos USD 0,46 (el doble desde el 1-dic-2026); tope USD 1.
- **Lectura:** si pasa (≥ 12 de 15), el sustituto queda validado frente a ese modelo. Si falla, no se cambian las instrucciones ni se repite; la opción 3 (prompt revisado) sería una calibración nueva con casos nuevos.

### T-49 · Calibración del agente con LLM real — integrada el 2026-11-26 (revisión pendiente; E2E: no aplica)
- Resultado: `gemini-3.1-flash-lite`, 15 casos estratificados, acuerdo 7/15 (47 %), κ = 0. **No supera el 80 %.** No se reajusta el sustituto (`docs/03_arquitectura_hitl/calibracion_agente.md` §6).
- **T-51 (2026-11-26):** se aplicaron las opciones 1 y 2. La 2 está preregistrada (`gemini-4-carbon`), pero bloqueada por el nivel gratuito (HTTP 429, cupo 0). Hace falta activar la facturación o hacer un preregistro nuevo (`docs/03_arquitectura_hitl/calibracion_agente.md` §8). Opciones originales: (1) reportar tal cual; (2) otro modelo, con el modelo y el criterio fijados antes de correr; (3) prompt revisado como calibración nueva y declarada; (4) LLM que solo explica y elige sobre los valores esperados calculados.

### T-48 · La Sala usa el rechazo «statu quo» del simulador — integrada el 2026-11-26 (revisión y E2E pendientes)
- **Decisión del equipo:** rechazar = «no hagas eso». La regla está en `CLAUDE.md` §6 («Rechazo en el modo interactivo»). Contrato 1.6.0 (`DecisionOperador.aceptada`); el servidor fija la acción con el modo por defecto.
- **E2E (Antigravity), S-07:** en la Sala, con el simulador:
  - `fresa-D3-E3-r007`, que recomienda continuar: rechazar deja «Continuar a Bucaramanga · operador (rechazó la recomendación)», y el seguimiento no muestra desvío;
  - `pollo-D3-E3-r002`, que recomienda desviar: rechazar mantiene la ruta, aparece un ciclo nuevo que recomienda desviar ≤ 1 h simulada después, y un segundo rechazo lo decide el participante, sin escalamiento;
  - el texto bajo los botones dice lo que pasa al rechazar, y en «Más información» no aparece «acción alternativa».
- **T-50 (hecha el 2026-11-26):** se regeneró `web/public/data/mock/` con su generador. Desde T-46 el generador usa `Q0 = 0,85` y cambia valores de los fixtures históricos, así que conviene hacerlo en una tarea aparte con su revisión.

### T-01 · Versionar el sitio web (ARQ-01)
- **Estado:** **hecha** (`3876c4a`, implementación de Codex con el reparto anterior). E2E F-01 y F-10 en un clon limpio: pendientes para el punto de control 2.
- **Responsable:** implementación: Codex (rama `t01-versionar-web`, incluidos los cambios de `.gitignore`) · spec, revisión e integración: Claude Code · E2E: Antigravity (F-01, F-10 en un clon limpio)
- **Descripción:** confirmar en la rama `t01-versionar-web` el frontend, el backend alias y los documentos web que hoy están sin seguimiento, sin artefactos.
- **Archivos:** `web/frontend/**` (excepto `node_modules/`, `dist/`, `.cache/`), `web/backend/**` (excepto `.venv/`), `web/README.md`, `web/package.json`, `docs/gestion/TABLERO.md` (diff pendiente), `.gitignore` (agregar de forma explícita `web/frontend/.cache/`, `web/backend/.venv/`, `web/frontend/dist/` y `Propuesta Final.docx`, este último como preparación de T-04).
- **Criterios de aceptación:**
  - `git status` limpio tras el commit.
  - `git ls-files web/frontend | grep -E "node_modules|dist/|\.cache"` sale vacío.
  - `git check-ignore "Propuesta Final.docx"` lo reporta como ignorado (sigue versionado hasta T-04).
  - En un clon limpio, `npm --prefix web/frontend ci && npm --prefix web/frontend run build` funciona.
- **Pruebas:** build en un clon limpio y `pytest -q`.

### T-02 · Identidad de corrida inequívoca y r007 con la semilla correcta (FUN-01)
- **Descripción general:** (1) exportar y precalentar `fresa-D3-E3-r007` con `semilla = SEMILLA_BASE + 7`; (2) evitar que un `POST /api/simular` con semilla u otras sobrescrituras pise una corrida canónica. Opción recomendada: `construir_run_id` añade el sufijo `-s{semilla}` cuando `semilla != SEMILLA_BASE + replica`, y `-x{hash8}` cuando hay sobrescrituras no nulas. No cambia la forma del contrato, pero sí la semántica de `run_id` → `CONTRACT_VERSION` 1.2.0 (1.1.0 la usó t34a).

#### t02a · Spec y contrato — Claude Code · **Hecha** (revisión pendiente)
- **Rama:** `t02a-run-id-spec` · **E2E:** no aplica
- **Archivos:** `CLAUDE.md` §5 (regla "réplica r ⇒ semilla 42 + r" y formato del `run_id`) y §11, `sim_core/contracts.py` (`CONTRACT_VERSION` 1.2.0, minor siguiente: 1.1.0 la usó t34a y docstring de `run_id`), `docs/gestion/TABLERO.md` (nota de contrato).
- **Criterios de aceptación:** la regla y el formato quedan escritos en `CLAUDE.md`; `pytest -q` sigue en verde con la versión nueva.

#### t02b · Implementación — Claude Code · **Hecha** (revisión y E2E pendientes)
- **Rama:** `t02b-run-id-semilla` (tras integrar t02a) · **Revisión:** Codex (punto de control) · **E2E:** Antigravity (F-11, F-04)
- **Archivos:** `sim_core/simulate.py`, `sim_core/api.py` (precalentado, l. 89-95), `sim_core/export.py` (l. 125 aprox.), `web/frontend/src/api/datos.ts` (respaldo estático que reconstruye el id, l. 90), `web/frontend/src/types/contracts.ts` (versión), datos regenerados en `web/public/data/`.
- **Criterios de aceptación:**
  - `web/public/data/corridas/fresa-D3-E3-r007.json` tiene `config.semilla == 49` tras regenerar.
  - Dos `POST` con la misma réplica y distinta semilla producen `run_id` distintos y ambos se pueden recuperar con `GET`.
  - Las corridas canónicas conservan el id actual (`fresa-D3-E3-r000`).
- **Pruebas:** `tests/test_api.py::test_run_id_no_colisiona` y `tests/test_reproducibility.py::test_r007_usa_semilla_base_mas_replica`.

### T-34 · Muestrear la incertidumbre cinética de `k_ref` y `Ea` (detectado en T-18)
- **Descripción general:** `CLAUDE.md` §5 declara incertidumbre en `k_ref` y `Ea`, pero `INCERTIDUMBRE_K_REF_*` e `INCERTIDUMBRE_EA_*` de `params.py` no se usan en ningún módulo: las 1 800 corridas usaron los valores nominales de §4. Cambia todos los resultados Monte Carlo, por eso va **antes de T-03**: ambas obligan a regenerar los datos y se regenera **una sola vez**, al final (ver "Grupos paralelizables").

#### t34a · Regla y contrato — Claude Code · **Hecha**
- **Rama:** `t34a-incertidumbre-spec` · **E2E:** no aplica
- **Ajuste t34a2 (rama `t34a2-ajustes`, hecha):** E2 y E3 deciden con la cinética nominal; `conocer_cinetica` como sensibilidad en §7; contrafactual y `A_n` con la dinámica muestreada; `test_vensim.py` sigue en modo nominal sin regenerar CSV.
- **Archivos:** `CLAUDE.md` §5 (regla exacta, marcada `SUPUESTO`) y §11; `sim_core/contracts.py` (`CONTRACT_VERSION` 1.1.0: `ResultadoCorrida.parametros` lleva los valores usados en la corrida); `docs/gestion/TABLERO.md` (nota de contrato).
- **Criterios de aceptación:** la regla define distribución, truncamiento, independencia, frecuencia de muestreo, números aleatorios comunes, orden de extracción, modo nominal, qué `k` usan las estrategias y dónde se reporta; `pytest -q` sigue en verde con la versión nueva.

#### t34b · Implementación — Claude Code · **Hecha y revisada** (Codex lote 2); datos regenerados en T-36; E2E con el lote 4
- **Notas de la implementación:** el muestreo `(z_k, z_E)` vive en `MuestraAleatoriaCorrida`; `PuntoSerie.k_h` reporta el k real del lote (aclaración añadida a `CLAUDE.md` §5); los estados sintéticos de calibración del agente (`experiments.py`) usan la cinética nominal, que es la de decisión. Huella de 90 corridas idéntica antes y después del commit de estilo previo.
- **Rama:** `t34b-muestrear-cinetica` (tras integrar t34a) · **Revisión:** Codex (punto de control) · **E2E:** no aplica (los datos se regeneran al final; F-04 y F-11 se ejecutan sobre los datos regenerados)
- **Archivos:** `sim_core/disruptions.py` (`MuestraAleatoriaCorrida` con `k_ref_h` y `ea_kj_mol`, extraídos al final de `muestrear_corrida`), `sim_core/simulate.py` (dinámica del lote, rama contrafactual, `A_n` y `ResultadoCorrida.parametros` con los valores muestreados; parámetro `conocer_cinetica=False`), `sim_core/strategies.py` (E2 y E3 deciden con la cinética nominal salvo `conocer_cinetica=True`), `sim_core/experiments.py` (barrido de sensibilidad `conocer_cinetica`), `web/frontend/src/types/contracts.ts` (ya en 1.2.0 desde t02b; sin cambio de versión), `tests/test_cinetica.py` (nuevo). **No se toca** `tests/fixtures/vensim/regresion_sim_core_e1_e2.csv`.
- **No incluye:** regenerar `web/public/data/`, `docs/04_resultados_articulo/datos/` ni los CSV de `tests/fixtures/vensim/`. Excepción aprobada a `CLAUDE.md` §9.2 regla 5: la regeneración se hace una sola vez, tras t34b, T-02 y T-03.
- **Criterios de aceptación:**
  - Con `nominal=True`, `parametros.k_ref_h` y `parametros.ea_kj_mol` son exactamente los de §4.
  - Para una misma semilla, E1, E2 y E3 tienen `k_ref_h` y `ea_kj_mol` idénticos en la dinámica del lote y en `parametros`.
  - Con `conocer_cinetica=False` (por defecto), E2 y E3 deciden con la cinética nominal aunque el lote tenga otro `k_ref`: `Q_est`, la alerta, el instante de decisión y `EstadoAgente.k_h` coinciden con los calculados con `k_ref,nom`, mientras `Q(t)` evoluciona con el valor muestreado.
  - Con `conocer_cinetica=True`, E2 y E3 usan los valores muestreados (`EstadoAgente.k_h` = `k(T)` del lote).
  - La rama contrafactual de `desvio_innecesario` y `A_n` usan la dinámica muestreada en ambos modos.
  - `test_vensim.py` (incluida la regresión E1/E2) sigue corriendo con `nominal=True` y pasa **sin regenerar** `regresion_sim_core_e1_e2.csv`.
  - Q0, inicio, duración, ε, τ_H y la tirada de aceptación son idénticos a los de `main` antes del cambio para las semillas 42…71 (valores de referencia guardados en la prueba).
  - En 2 000 semillas: todos los valores quedan en ±10 % del nominal; la media de `z` está en ±0,005; la desviación estándar de `z` está entre 0,040 y 0,048; `|r(z_k, z_E)| < 0,1`.
  - La misma semilla da `ResultadoCorrida` idéntico byte a byte (`test_reproducibility.py` en verde).
  - `/api/parametros` y `parametros.json` siguen devolviendo el catálogo nominal.
  - Ningún otro uso de `PRODUCTOS[...]` en el cálculo de una corrida queda con el valor nominal (`grep` revisado en la revisión).
- **Pruebas:** `tests/test_cinetica.py::test_nominal_sin_muestreo`, `test_crn_entre_estrategias`, `test_orden_rng_conservado`, `test_distribucion_truncada_e_independiente`, `test_parametros_reportados_en_resultado`, `test_e2_e3_deciden_con_cinetica_nominal` (semilla con `z_k` ≠ 0: la `Q_est` de decisión y `EstadoAgente.k_h` son las nominales y `Q(t)` difiere de la corrida nominal), `test_conocer_cinetica_usa_muestreado`, `test_contrafactual_usa_dinamica_muestreada`; y la suite completa (`pytest -q`) con `test_vensim.py` sin cambios en sus CSV.
- **Inicio:** t34b no empieza hasta que estén integradas **T-32, T-04, T-02, T-07 y T-10**.

### T-03 · E3: nueva consulta tras un rechazo y escalamiento al segundo rechazo (FUN-02, solicitud 10)
- **Descripción general:** abrir una nueva decisión, como máximo una por hora, cuando el VE de la acción vigente sea 0 y el de la alternativa sea > 0. Tras un segundo rechazo de la misma recomendación, escalar al supervisor (`motivo_escalamiento` nuevo `"segundo_rechazo"` → cambio de contrato minor).

#### t03a · Regla y contrato — Claude Code · **Hecha** (revisión pendiente)
- **Rama:** `t03a-e3-reconsulta-spec` · **E2E:** no aplica
- **Archivos:** `CLAUDE.md` §6 y §11 (regla de re-consulta y escalamiento al segundo rechazo), `sim_core/contracts.py` (literal `"segundo_rechazo"` y `CONTRACT_VERSION` minor), `docs/gestion/TABLERO.md` (solicitud 10 → en curso).
- **Criterios de aceptación:** la regla queda en `CLAUDE.md` §6 sin ambigüedad (condición, frecuencia y escalamiento); `test_contracts.py` en verde.

#### t03b · Implementación — Claude Code · **Hecha y revisada** (Codex lote 2b; Antigravity lote 2b); resultados regenerados y documentados en T-36
- **Rama:** `t03b-e3-reconsulta` (tras integrar t03a) · **Revisión:** Codex (punto de control) · **E2E:** Antigravity (F-05, F-06, F-07)
- **Archivos:** `sim_core/strategies.py` (`_evaluar_invocacion_e3`, l. 405-411), `web/frontend/src/types/contracts.ts`, `tests/test_e3.py` (nuevo). Sin regenerar datos en la rama: la regeneración única se hace al final, tras t34b y T-03.
- **Criterios de aceptación:** el caso de la solicitud 10 (fresa D3 E3, semilla 44, r = 2, `q0=0.75`, `duracion_disrupcion_h=72`, `tf_h=200`, `confianza_inicial=0.0`, `rechazo="statu_quo"`) termina `rescatado` con valor > 0. Las pruebas existentes de S2 y S3 siguen en verde.
- **Pruebas:** la prueba nueva del caso, una de "como máximo una consulta por hora" y una de "escalamiento tras el segundo rechazo".
- **Cierre (Claude Code):** actualizar `docs/04_resultados_articulo/` con los datos regenerados. **Hecho en T-36** (informe §4.5 y §4.7, artículo v0.3).

### T-04 · Retirar `Propuesta Final.docx` del historial (SEG-01)
- **Estado:** **hecha** el 2026-11-24 (revisión pendiente, punto de control 1). Mapa de hashes en `auditoria/revisiones/T-04_mapa_hashes.md`.
- **Responsable:** Claude Code, con la aprobación explícita del equipo (reescribe el historial de `main`) · E2E: no aplica
- **Alcance:** solo la reescritura del historial. Requiere T-01 integrada (que ya agrega `Propuesta Final.docx` a `.gitignore`). La actualización del aviso en `README.md` y de `CLAUDE.md` §1 pasa a T-18.
- **Descripción:** antes de crear cualquier remoto, eliminar el archivo de todos los commits (`git filter-repo --path "Propuesta Final.docx" --invert-paths`) y conservar una copia fuera del repo o una versión anonimizada.
- **Archivos:** historial de git (ningún archivo del árbol de trabajo).
- **Criterios de aceptación:** `git log --all -- "Propuesta Final.docx"` sale vacío y el archivo sigue disponible localmente e ignorado.
- **Pruebas:** `pytest -q` (ninguna prueba lo usa; verificar).

---

## Prioridad MEDIA

### T-32 · Finales de línea normalizados con `.gitattributes` (revisión de T-01) — **bloquea T-02**
- **Estado:** **hecha** (`c582eb4`, implementación de Codex con el reparto anterior).
- **Responsable:** implementación: Codex (rama `t32-finales-de-linea`) · spec, revisión e integración: Claude Code · E2E: no aplica
- **Motivo:** tras T-01 conviven CRLF y LF (p. ej. `docs/gestion/TABLERO.md` mezcla ambos y 35 archivos de `web/` aparecen modificados en Windows solo por el salto de la última línea). Debe integrarse antes de T-02 para que los diffs de las tareas siguientes no arrastren ruido de finales de línea.
- **Descripción:**
  1. Crear `.gitattributes` en la raíz con `* text=auto`; `eol=lf` para `*.py`, `*.ts`, `*.tsx`, `*.js`, `*.json`, `*.md` y `*.css`; y `binary` para los binarios del repo (como mínimo `*.png`, `*.jpg`, `*.jpeg`, `*.gif`, `*.ico`, `*.pdf`, `*.docx`, `*.xlsx`, `*.woff`, `*.woff2`, `*.ttf`). El resto de textos (`.csv`, `.toml`, `.html`, `.geojson`, `.cjs`, `.txt`) queda bajo `text=auto`.
  2. Commit 1: solo `.gitattributes`.
  3. Commit 2 (separado): `git add --renormalize .` sin ningún otro cambio.
- **Archivos:** `.gitattributes` (nuevo) y, en el commit de normalización, los archivos de texto que cambien de final de línea (incluidos `CLAUDE.md`, `docs/**` y `auditoria/**`: es un cambio mecánico permitido en esta tarea, sin tocar su contenido).
- **Criterios de aceptación:**
  - `git ls-files --eol` no muestra `i/crlf` ni `i/mixed` en los tipos con `eol=lf`.
  - Ningún binario aparece como `i/lf`/`i/crlf` ni cambia de hash (`git diff main --stat` del commit 2 no incluye `.png`, `.docx`, fuentes ni imágenes).
  - `git diff main --ignore-cr-at-eol --stat` del commit 2 sale vacío (solo cambian finales de línea).
  - En un clon limpio, `git status` queda vacío tras el checkout.
- **Pruebas:** `python -m pytest -q` (112 aprobadas, 1 omitida), `ruff check web/backend` sin hallazgos, `npm ci` y `npm run build` en `web/frontend` desde un clon limpio. Las pruebas que leen CSV (`tests/test_vensim.py`) deben seguir en verde.

### T-05 · Cargar `.env` y documentar las variables del LLM (FUN-05, DOC-03)

#### t05a · Documentación — Claude Code · **Hecha** (revisión pendiente)
- **Rama:** `t05a-env-documentacion` · **E2E:** no aplica
- **Archivos:** `README.md` §5, `docs/03_arquitectura_hitl/calibracion_agente.md` §4, `CLAUDE.md` §6.
- **Criterios de aceptación:** los tres documentos nombran `DESVIOLAB_LLM_API_KEY`/`OPENAI_API_KEY`, `DESVIOLAB_LLM_API_URL`, `DESVIOLAB_LLM_MODEL` y `DESVIOLAB_PERMITIR_LLM`, y remiten a `.env.example`.

#### t05b · Implementación — Claude Code · **Hecha** (revisión pendiente). `cargar_env()` busca `.env` desde el directorio de trabajo (`find_dotenv(usecwd=True)`) y no pisa variables definidas; una variable vacía en `.env` cae al valor por defecto.
- **Rama:** `t05b-cargar-env` · **Revisión:** Codex (punto de control) · **E2E:** no aplica
- **Archivos:** `sim_core/agent_llm.py`, `.env.example` (nuevo).
- **Descripción:** `try: from dotenv import load_dotenv; load_dotenv() except ImportError: pass` al importar `agent_llm` o al crear la app. `.env.example` lleva `DESVIOLAB_LLM_API_KEY=`, `DESVIOLAB_LLM_API_URL=`, `DESVIOLAB_LLM_MODEL=gpt-4o-mini` y `DESVIOLAB_PERMITIR_LLM=0`.
- **Criterios:** con un `.env` temporal en `tmp_path`, `os.environ` contiene la clave. `git check-ignore .env` devuelve `.env`.
- **Pruebas:** `tests/test_agente.py::test_carga_env` (con `monkeypatch.chdir`).

### T-06 · Registrar el cliente real en el log del agente (FUN-06)
- **Estado:** hecha (revisión pendiente). `recomendar_llm(..., nombre_cliente=...)`: por defecto `inyectado` si se pasa `cliente_llm` y `openai` si no.
- **Responsable:** spec, implementación e integración: Claude Code (rama `t06-log-cliente-llm`) · revisión: Codex (punto de control) · E2E: no aplica
- **Archivos:** `sim_core/agent_llm.py`, `sim_core/experiments.py`.
- **Criterios:** cada línea del JSONL tiene `"cliente": "openai" | "inyectado" | "determinista_local"`, y la calibración local queda como `determinista_local`.
- **Pruebas:** `tests/test_agente.py::test_log_registra_cliente`.

### T-07 · Endurecer la API: `usar_llm`, límites y errores (SEG-02, ARQ-04, CAL-03, FUN-07)
- **Estado:** hecha (revisión y E2E pendientes). Se aplicaron las dos opciones de (b): LRU de 500 y `replica ≤ 9999` (`params.REPLICA_MAX`, también en `validar_config_corrida`). La prueba de 1 000 `GET` sustituye `simular` por una copia para medir el almacén sin integrar 1 000 corridas.
- **Responsable:** spec, implementación e integración: Claude Code (rama `t07-endurecer-api`) · revisión: Codex (punto de control) · E2E: Antigravity (F-02, F-03)
- **Archivos:** `sim_core/api.py`, `sim_core/simulate.py` (`validar_config_corrida`).
- **Descripción:**
  - (a) `usar_llm=true` → 422 salvo con `DESVIOLAB_PERMITIR_LLM=1`.
  - (b) Caché LRU de corridas (p. ej. 500) y no guardar las simuladas bajo demanda por `GET` con una réplica mayor que `N_REPLICAS` (30), o limitar `replica ≤ 9999`.
  - (c) Validar `error_reporte ∈ [-0,5; 0,5]`, `inicio_disrupcion_h ≤ tf_h` y `tau_h_h ≤ tf_h`.
  - (d) Sustituir el manejador global de `KeyError` por una excepción `RecursoNoEncontrado`.
- **Criterios:** cada caso devuelve el código esperado y la memoria del gestor no supera el límite tras 1 000 `GET` distintos.
- **Pruebas:** `tests/test_api.py::test_usar_llm_bloqueado`, `test_limite_corridas`, `test_error_reporte_fuera_de_rango_422` y `test_keyerror_interno_es_500`.

### T-08 · Sacar el trabajo pesado del candado global (RND-01, RND-02)
- **Responsable:** spec, implementación e integración: Claude Code (rama `t08-candado-api`) · revisión: Codex (punto de control) · E2E: Antigravity (F-08)
- **Archivos:** `sim_core/api.py`.
- **Descripción:** simular fuera del `RLock` en `aplicar_decision` y `obtener_corrida`. En `obtener_experimento` y `obtener_confianza`, responder 404 si falta el JSON exportado en lugar de ejecutar 450 corridas.
- **Criterios:** con un experimento ausente, `GET /api/experimentos/fresa` responde en < 1 s con 404 y `GET /api/salud` no se bloquea.
- **Pruebas:** `tests/test_api.py::test_experimento_ausente_404` (ruta de datos vacía en `tmp_path`; requiere hacer configurable `RUTA_DATA_WEB_DEFAULT`, ver T-16).

### T-09 · Pruebas HTTP de la API (PRU-01) · **Revisada (Codex lote 4: APROBADA)**
- **Estado:** **hecha** (2026-11-25, revisión pendiente en el lote 3). La decisión duplicada responde 200 (idempotente), según CLAUDE.md §6 desde T-12, no 422.
- **Responsable:** spec, implementación e integración: Claude Code (rama `t09-pruebas-api`) · revisión: Codex (punto de control) · E2E: no aplica
- **Archivos:** `tests/test_api.py` (nuevo).
- **Descripción:** `TestClient(create_app(GestorSimulacionAPI(precalentar=False)))` contra los 10 endpoints, la cabecera `X-Contract-Version`, los 422 y 404 y el flujo `simular → decision → corrida reanudada` (incluida la decisión duplicada → **200 idempotente, la corrida no cambia**, según CLAUDE.md §6 desde T-12; la spec original decía 422).
- **Criterios:** cobertura de `sim_core/api.py` ≥ 85 % y suite completa en < 30 s.
- **Pruebas:** la misma tarea.

### T-10 · Excepciones explícitas en estadística y telemetría (CAL-02, ARQ-02) · **Revisada (FIX12 aprobada por Codex en el lote 4)**
- **Estado:** hecha (revisión y E2E pendientes). Además de lo descrito, y por el plan autónomo, un fallo nunca da p = 1: p = `null` con `motivo_sin_p` (contrato 1.3.0, `CLAUDE.md` §7). El criterio del `grep` se automatiza en `tests/test_telemetria.py::test_except_exception_solo_en_agent_llm`.
- **Responsable:** spec, implementación e integración: Claude Code (rama `t10-excepciones-explicitas`) · revisión: Codex (punto de control) · E2E: Antigravity (F-04, F-08)
- **Archivos:** `sim_core/stats.py` (l. 27-37, 205-216, 354), `sim_core/telemetry.py` (l. 18-20, 65-77), `sim_core/agent_llm.py` (l. 243).
- **Descripción:** quitar los respaldos de importación de SciPy y pandas; en Wilcoxon y LMM capturar `ValueError` y `np.linalg.LinAlgError` y registrar con `logging.warning`; mover `corredor.geojson` a `sim_core/datos/` (que el frontend importe la copia exportada) y fallar con un mensaje claro si falta.
- **Criterios:** un fallo de Wilcoxon deja una advertencia en el log; `grep -n "except Exception" sim_core` solo devuelve `agent_llm.py`, documentado.
- **Pruebas:** `tests/test_stats.py::test_wilcoxon_error_registra_advertencia` (con `caplog`) y `tests/test_telemetria.py::test_geojson_del_nucleo`.

### T-11 · Fuente única de parámetros en fixtures y web (ARQ-03)
- **Estado:** hecha (revisión y E2E pendientes). Sin cambio de contrato: la web lleva `L_P_KM` y `L_KM` en `dominio.ts`, verificadas contra `params.py` por `tests/test_fixtures_web.py`. Los fixtures regenerados solo cambian `nombre` y `fuente` de `ParametrosProducto` (ahora los del catálogo real); todos los valores numéricos y series son idénticos.
- **Responsable:** spec, implementación e integración: Claude Code (rama `t11-fuente-unica-parametros`) · revisión: Codex (punto de control) · E2E: Antigravity (F-04, F-09)
- **Archivos:** `web/backend/generar_fixtures.py`, `web/backend/mock.py`, `web/frontend/src/dominio.ts` y (si se decide) `sim_core/export.py` + contrato (constantes de ruta).
- **Criterios:** `grep -n "36.7\|0.0040" web/` sin coincidencias en código; los fixtures regenerados son idénticos a los actuales (o el cambio queda justificado).
- **Pruebas:** `tests/test_fixtures_web.py::test_parametros_fixtures_igual_params`.

### T-12 · Sala IA con varias decisiones y sin perder el historial (FUN-04)
- **Descripción general:** conservar todas las recomendaciones (agregar en lugar de reemplazar) y permitir decisiones interactivas secuenciales, una por recomendación pendiente, con reinvocación horaria también en el modo interactivo.

#### t12a · Spec y contrato — Claude Code · **Hecha** (sin cambio de contrato; la API recibe una decisión por llamada y guarda la lista)
- **Rama:** `t12a-sala-decisiones-spec` · **E2E:** no aplica
- **Archivos:** `CLAUDE.md` §6 (comportamiento del modo interactivo), `sim_core/contracts.py` (solo si hace falta una lista de decisiones forzadas → `CONTRACT_VERSION`).
- **Criterios de aceptación:** queda definido cuántas decisiones admite una corrida interactiva y cómo se valida cada una frente a su recomendación.

#### t12b · Implementación — Claude Code · **Hecha** (revisión y E2E pendientes)
- **Rama:** `t12b-sala-decisiones` (tras integrar t12a) · **Revisión:** Codex (punto de control) · **E2E:** Antigravity (F-05, F-06, F-07)
- **Archivos:** `sim_core/strategies.py` (l. 226, 298, 313, 364), `sim_core/simulate.py` (l. 170-181), `sim_core/api.py` (l. 145-157), `web/frontend/src/views/Sala.tsx` (l. 35, 99, 111, 141-148), `web/frontend/src/types/contracts.ts` (si t12a cambió el contrato).
- **Criterios:** en una corrida D3 E3 con reporte cambiante, la web muestra la segunda recomendación tras la primera decisión, y `recomendaciones` tiene todas las entradas.
- **Pruebas:** `tests/test_e3.py::test_historial_recomendaciones_completo` y `tests/test_api.py::test_decisiones_secuenciales`.

### T-13 · Prueba automática de paridad de contratos Python ↔ TypeScript (PRU-03) · **Revisada (Codex lote 4: APROBADA)**
- **Estado:** **hecha** (2026-11-25, revisión pendiente en el lote 4): `tests/test_contracts_ts.py` con expresiones regulares, sin generador.
- **Responsable:** spec, implementación e integración: Claude Code (rama `t13-paridad-contratos`) · revisión: Codex (punto de control) · E2E: no aplica
- **Archivos:** `tests/test_contracts_ts.py` (nuevo; analiza `web/frontend/src/types/contracts.ts` con expresiones regulares) o un generador `scripts/generar_contracts_ts.py`.
- **Criterios:** falla si cambia un campo, la opcionalidad, un literal o `CONTRACT_VERSION` en un lado y no en el otro.
- **Pruebas:** la misma tarea, más una prueba negativa con un `.ts` alterado en `tmp_path`.

### T-14 · Lint, formato y CI (CAL-01, CAL-04, OPS-01)
- **Estado:** **hecha** (2026-11-25, revisión pendiente en el lote 3). Reglas de ruff fijadas (sin RUF001–003 ni B905, ver T-40); CI en `.github/workflows/ci.yml`, no ejecutado mientras no haya remoto.
- **Responsable:** spec, implementación e integración: Claude Code (rama `t14-lint-ci`) · revisión: Codex (punto de control) · E2E: no aplica
- **Archivos:** `pyproject.toml` (`[tool.ruff.lint]`), commit aislado con `ruff check --fix` + `ruff format`, `web/frontend/package.json` (scripts `lint` y `typecheck`, ESLint y versión fija de `vite`), `web/frontend/eslint.config.js`, `.github/workflows/ci.yml` (o equivalente si el remoto no es GitHub).
- **Criterios:** `ruff check .` en 0; `npm run lint` en 0; el CI ejecuta `ruff`, `pytest -m "not slow"`, `tsc` y `vite build` en cada PR.
- **Pruebas:** el propio CI.

### T-15 · Lock de dependencias y engines (OPS-02) · **Revisada (Codex lote 4: APROBADA; verificada también en WSL)**
- **Estado:** **hecha** (2026-11-25, revisión pendiente en el lote 4). Verificado en un venv nuevo de **Windows**; la verificación en **WSL/Linux** queda pendiente: el WSL de referencia solo tiene Python 3.14 sin `ensurepip`. `uvloop==0.23.0` (solo fuera de Windows) se fijó sin probarlo.
- **Responsable:** spec, implementación e integración: Claude Code (rama `t15-lock-dependencias`) · revisión: Codex (punto de control) · E2E: no aplica
- **Archivos:** `requirements.lock` o `uv.lock`, `pyproject.toml`, `web/frontend/package.json` (`engines`), `scripts/correr_experimentos.py` (guardar las versiones en `metadatos.json`).
- **Criterios:** `pip install -r requirements.lock && pytest -q` funciona en un venv nuevo (Windows y WSL); `metadatos.json` incluye las versiones de numpy, scipy, pandas y statsmodels.
- **Pruebas:** `test_reproducibility.py` en un venv nuevo.

### T-16 · Configuración por entorno y logging (OPS-03, OPS-04, RND-04)
- **Responsable:** spec, implementación e integración: Claude Code (rama `t16-config-logging`) · revisión: Codex (punto de control) · E2E: Antigravity (F-01, F-10)
- **Archivos:** `sim_core/config.py` (nuevo), `sim_core/api.py`, `sim_core/export.py`, `sim_core/agent_llm.py`.
- **Descripción:** `DESVIOLAB_DATA_DIR`, `DESVIOLAB_LOG_DIR`, `DESVIOLAB_CORS_ORIGINS` y `DESVIOLAB_LOG_LEVEL`; `logging.basicConfig` en la API; caché LLM persistente por hash y rotación diaria del JSONL.
- **Criterios:** la API arranca con un directorio de datos alternativo, la caché del LLM sobrevive a un reinicio y no hay rutas absolutas fijas fuera de `config.py`.
- **Pruebas:** `tests/test_config.py` y `tests/test_agente.py::test_cache_persistente`.

### T-17 · Pruebas unitarias del frontend (PRU-02)
- **Estado:** hecha (revisión y E2E pendientes). Para distinguir un 5xx del simulador de uno del proxy de Vite sin backend, la web mira la cabecera `X-Contract-Version` (la API ahora la añade también a sus 500).
- **Responsable:** spec, implementación e integración: Claude Code (rama `t17-pruebas-frontend`) · revisión: Codex (punto de control) · E2E: Antigravity (F-12, F-14)
- **Archivos:** `web/frontend/package.json` (Vitest), `web/frontend/src/api/datos.test.ts`, `web/frontend/src/dominio.test.ts`, `ErrorBoundary` en `App.tsx`.
- **Criterios:** se prueban el respaldo `api → exportado`, la versión mayor incompatible → error, `kmActual` con desvío antes y después de Pamplona, y que un 5xx **no** cargue los datos exportados en silencio (cambio de CAL-03).
- **Pruebas:** `npm test`.

### T-18 · Documentación alineada (DOC-01…DOC-06)
- **Responsable:** Claude Code (spec, implementación e integración) · E2E: no aplica
- **División:** todos los archivos son de Claude Code (`CLAUDE.md`, `docs/**`, `README.md`, `AGENTS.md`), así que solo existe **t18a** (rama `t18a-documentacion`); no hay t18b.
- **Archivos:** `CLAUDE.md` §1 (incluida la fuente académica externa o anonimizada, procedente de T-04), §3.6, §5, §6, §8, §9.3, §11; `docs/gestion/DISENO_UI.md` §1, §6, §7, §8; `docs/gestion/TABLERO.md` §1, §3.2, §4; `docs/02_modelo_matematico/guia_vensim.md` §6; `docs/03_arquitectura_hitl/*`; `README.md` (incluido el aviso de datos personales, procedente de T-04); `AGENTS.md` (nuevo).
- **Criterios:** cada fila ❌/🕒 de `VALIDACION_DOCUMENTACION.md` queda resuelta o justificada.
- **Pruebas:** `test_contracts.py` (los ejemplos de `TABLERO.md` §3.3 siguen validando).
- **Estado (2026-11-24): hecha en parte en `t18a-documentacion`.** Resuelto: árbol de `CLAUDE.md` §1 y stack real en §9.3; σ y truncamiento de la incertidumbre en §5; tirada única de aceptación declarada como `SUPUESTO` en §3.6 (DOC-06, parte FUN-03) y en `modelo_matematico.md` §6; estado de las pruebas en §8; `DISENO_UI.md` §1, §6, §7 y §8 (rutas, componentes reales, gráficas SVG, mapa esquemático local); `TABLERO.md` W1/W2 (rutas), §3.2 (404 y `X-Contract-Version`) y §4 (61 corridas); `guia_vensim.md` §6; `README.md` (estructura, instalación en bash/WSL, sección "Desarrollo", aviso del historial); `AGENTS.md` (nuevo).
- **Partes excluidas** (las cambiará otra tarea; se documentan cuando esa tarea esté integrada):
  - **Pendiente tras T-02** (t02a): `CLAUDE.md` §5, regla "réplica r ⇒ semilla 42 + r" y formato del `run_id`; `TABLERO.md` §1 I4, nota sobre `fresa-D3-E3-r007` exportada con la semilla 42.
  - **Pendiente tras T-03** (t03a/t03b): `CLAUDE.md` §6, regla de nueva consulta tras un rechazo y escalamiento al segundo rechazo; `TABLERO.md` §5, cierre de la solicitud 10; `protocolo_hitl.md` §7 (L10); `docs/04_resultados_articulo/` (resultados de E3 regenerados).
  - **Pendiente tras T-05** (t05a): variables del LLM y carga de `.env` en `CLAUDE.md` §6 (agentes), `README.md` §5, `docs/03_arquitectura_hitl/calibracion_agente.md` §4 y `arquitectura_tecnologica.md` §5.
  - **Pendiente tras T-12** (t12a): `CLAUDE.md` §6, modo interactivo de la Sala IA (cuántas decisiones admite una corrida); `protocolo_hitl.md` §8; `TABLERO.md` §3.2, 422 por decisión duplicada.
  - **Pendiente tras T-04:** redacción final de la fuente académica en `CLAUDE.md` (encabezado y §1) y del aviso de `README.md` (externa o anonimizada), una vez reescrito el historial.
  - **Pendiente tras T-06:** `docs/03_arquitectura_hitl/calibracion_agente.md`, el log registra `"modelo": "gpt-4o-mini"` aunque el cliente sea determinista (FUN-06).
  - **Pendiente tras T-07:** `CLAUDE.md` §5, validación de las sobrescrituras de `ConfigCorrida` (p. ej. `error_reporte` ∈ [−0,5; 0,5]); `README.md` §3, aviso sobre `usar_llm`.
  - **Pendiente tras T-09, T-17 y T-20:** `CLAUDE.md` §8, filas de `test_api.py`, de las pruebas del frontend y de la división de `test_reproducibility.py`.
  - **Pendiente tras T-10:** ruta de `corredor.geojson` en `CLAUDE.md` §1 y `DISENO_UI.md` §8 si se mueve a `sim_core/datos/`.
  - **Pendiente tras T-15:** `README.md` §2, "reproducible byte a byte" con versiones fijadas.
  - **Pendiente tras T-24:** `CLAUDE.md` §9.3, fuentes locales en lugar de Google Fonts.
  - `web/README.md` — pasa a **T-35**.
- **Actualización (2026-11-24, rama `t18a-pendientes-fase1`):** resueltos los pendientes tras T-02, T-04, T-05, T-06, T-07, T-10, T-12 y T-17 (y de T-03 todo salvo los resultados de `docs/04_resultados_articulo/`, que van con la regeneración T-36). Siguen pendientes: T-03 (resultados), T-09 y T-20 (§8), T-15 y T-24.
- **Actualización (2026-11-25, cierre documental de la Fase 3):** resueltos T-03 (resultados, con T-36), T-09 (§8), T-15 (README y §9.3) y T-13 (§8 y §9.2). Quedan abiertos solo los que dependen de tareas no hechas: **T-20** (§8, división de `test_reproducibility.py`) y **T-24** (§9.3, fuentes locales). Cada fila de `VALIDACION_DOCUMENTACION.md` queda resuelta o justificada en su columna de cierre; la de accesibilidad (`DISENO_UI.md` §9) espera el E2E del punto de control 3. **Estado: hecha salvo T-20 y T-24.**

---

## Prioridad BAJA

| ID | Título | Archivos | Criterio de aceptación | Pruebas | Responsable (implementación · revisión · E2E) |
|---|---|---|---|---|---|
| t19a | Una tirada de aceptación por decisión (FUN-03): **decisión y regla** | `CLAUDE.md` §3.6, §6 y §11 | La regla queda escrita (una tirada por decisión derivada de `(semilla, índice de decisión)`, o se mantiene la tirada única por viaje, que T-18 declara como `SUPUESTO`) | revisión | Claude Code `t19a-tiradas-aceptacion-spec` · Codex · no aplica |
| t19b | Una tirada de aceptación por decisión (FUN-03): **implementación**, tras t19a (solo si t19a decide cambiarla) | `sim_core/disruptions.py`, `sim_core/strategies.py`, `tests/test_e3.py` | Tiradas derivadas de `(semilla, índice de decisión)`; se mantienen los números aleatorios comunes | `test_e3.py::test_tiradas_independientes_reproducibles` | Claude Code `t19b-tiradas-aceptacion` · Codex · Antigravity F-05 |
| T-20 | Separar `test_reproducibility.py` y marcar las pruebas lentas (PRU-05) | `tests/*`, `pyproject.toml` (`markers`) | Ningún archivo de pruebas mezcla más de un módulo; `pytest -m "not slow"` < 15 s | la suite | Claude Code `t20-separar-pruebas` · Codex · no aplica |
| T-21 | Refactorizar ramas repetidas en `simulate.py` y dividir `experiments.py` (ARQ-06) | `sim_core/simulate.py`, `sim_core/experiments.py`, `sim_core/calibracion.py`, `sim_core/sensibilidad.py` | Mismos resultados byte a byte | `test_reproducibility.py` | Claude Code `t21-refactor-simulate` · Codex · no aplica |
| T-22 | `ProcessPoolExecutor` en experimentos (RND-03) | `sim_core/experiments.py` | Mismo resultado que en serie y tiempo menor en ≥ 4 núcleos | `test_experimentos.py::test_paralelo_igual_a_serie` | Claude Code `t22-procesos-experimentos` · Codex · no aplica |
| T-23 | Validar `lote_id` en `/api/agente/recomendar` (SEG-03) | `sim_core/api.py` | `lote_id` fuera del patrón → 422 | `test_api.py` | Claude Code `t23-validar-lote-id` · Codex · Antigravity F-03 |
| T-24 | Fuentes locales y CSP (SEG-04) | `web/frontend/index.html`, `web/frontend/src/styles/` | Sin solicitudes a `fonts.googleapis.com` | E2E F-09 | Claude Code `t24-fuentes-csp` · Codex · Antigravity F-09, F-13 |
| T-25 | Rescatar los scripts de verificación útiles (OPS-05) | Copiar desde `web/frontend/.cache/` (`verificar.cjs`, `vista-local.cjs`, `servidor-local.py`) y `.cache/integracion-web/verificar.cjs` hacia `web/frontend/e2e/` | Los scripts útiles quedan versionados y documentados en `web/frontend/e2e/`; no se borra nada fuera de esa carpeta | ejecutar los scripts copiados contra el build | Antigravity (rama `t25-rescatar-scripts-e2e`; Claude Code la integra) · Codex · no aplica |
| T-25b | Borrar artefactos del árbol (OPS-05) y el CSV de Vensim huérfano (FUN-08), tras T-25 | `web/backend/.venv`, `web/frontend/.cache`, `.cache/`, `tests/fixtures/vensim/referencia_fresa_d2_e1_e2.csv` | `du -sh web` < 100 MB; ningún script útil se pierde (T-25 integrada) | `pytest -q` | Claude Code `t25b-limpiar-artefactos` · Codex · no aplica |
| t26a | Decidir el destino de `web/backend/` (ARQ-05): **decisión y documentación** | `README.md` (estructura), `CLAUDE.md` §1 | Decisión registrada (eliminar o conservar con prueba propia) y documentación coherente con ella | revisión | Claude Code `t26a-web-backend-decision` · Codex · no aplica |
| t26b | Decidir el destino de `web/backend/` (ARQ-05): **implementación**, tras t26a | `web/backend/*`, `web/README.md`, `tests/test_fixtures_web.py` | Eliminado, o con prueba propia, según t26a | `test_fixtures_web.py` | Claude Code `t26b-web-backend` · Codex · no aplica |
| T-27 | Objetivo de despliegue documentado (OPS-06) | `web/README.md`, opcional `Dockerfile` | Pasos reproducibles; requiere antes T-07 | manual | Claude Code `t27-despliegue` · Codex · Antigravity F-10 |
| T-28 | **Hecha (rama `t18a-documentacion`).** Dividir T-19 y T-26 en `a`/`b` según el principio de propiedad | `auditoria/BACKLOG_MEJORAS.md` | T-19 (regla en `CLAUDE.md` §6 + código de Codex) y T-26 (`README.md` + `web/backend/`) quedan como `t19a/t19b` y `t26a/t26b` | revisión | Claude Code · Codex · no aplica |
| T-29 | **Hecha (rama `t18a-documentacion`).** Alinear la definición de terminado del encabezado del backlog y de `CONVENCIONES.md` §7 con `CLAUDE.md` §9.2 regla 9 | `auditoria/BACKLOG_MEJORAS.md`, `auditoria/CONVENCIONES.md` | Ambos remiten a la regla 9 (hoy dicen "`ruff` sin hallazgos nuevos" y "[Propuesta ampliada]") | revisión | Claude Code · Codex · no aplica |
| T-30 | **Hecha (rama `t18a-documentacion`).** Actualizar la sección "Trabajo multiagente" de `README.md` con los roles definitivos | `README.md` | Describe hoy a Antigravity en `sim_core/`/`tests/` y a Codex en `web/`; debe remitir a `CLAUDE.md` §9.1 | revisión | Claude Code · Codex · no aplica |
| T-31 | **Hecha (rama `t18a-documentacion`).** Ajustar el paso 2 del flujo de `CLAUDE.md` §9.1 y los carriles de la Ola 1 al esquema `tNNa`/`tNNb` | `CLAUDE.md` §9.1, `auditoria/BACKLOG_MEJORAS.md` (olas) | El paso 2 menciona la rama `tNNb-…` cuando hay división; t05a sale del carril A (agente LLM) al carril E (documentación) | revisión | Claude Code · Codex · no aplica |
| T-33 | **Hecha (rama `t18a-documentacion`): bloque en `auditoria/revisiones/T-01_versionar_web.md`.** Pasar el bloque de verificación de T-01 de `docs/gestion/TABLERO.md` (texto suelto tras la tabla de la bitácora) a una fila de la bitácora o a un reporte enlazado | `docs/gestion/TABLERO.md` §6 | La bitácora vuelve a ser solo una tabla; la evidencia de T-01 sigue accesible | revisión | Claude Code · Codex · no aplica |
| T-35 | Actualizar `web/README.md`, **después de T-12** · **Hecha** (revisión pendiente) | `web/README.md` | Documenta: (1) cuántas decisiones admite la Sala IA por corrida y si se re-consulta, según t12a; (2) aviso de seguridad para producción: `/api/*` sin autenticación ni límites, y `usar_llm` (estado tras T-07); (3) los parámetros duplicados en `web/backend` y `dominio.ts`, o su eliminación si T-11 ya se integró | revisión | Claude Code `t35-web-readme` · Codex · no aplica |
| T-37 | **Hecha (rama `t37-roles-claude-unico`).** Reparto con Claude Code como único desarrollador; Codex revisor y tester; puntos de control por lotes | `CLAUDE.md` §9.1–§9.2, `AGENTS.md`, `README.md`, `auditoria/CONVENCIONES.md`, este backlog, `docs/gestion/TABLERO.md` | Todos los documentos describen el mismo reparto y la misma definición de terminado | revisión | Claude Code `t37-roles-claude-unico` · Codex · no aplica |
| T-38 | **Hecha (rama `t38-plan-autonomo`).** Guardar el plan autónomo con su estado y los hashes posteriores a T-04 | `auditoria/PLAN_AUTONOMO.md` | El plan se puede retomar si la sesión se corta | revisión | Claude Code `t38-plan-autonomo` · Codex · no aplica |
| T-39 | Envío automático del supervisor por cercanía en la Sala IA (observación de Antigravity, E2E lote 2, F-07 paso 3) | `web/frontend/src/views/Sala.tsx`, `web/frontend/src/views/Sala.test.tsx` (nuevo) | Cuando el camión de la corrida mostrada está a < 10 km de Pamplona sin decisión (CLAUDE.md §2, escalamiento), la Sala envía **una sola vez** `POST /api/decision` con `actor = "supervisor"`, `escalado = true`, `motivo_escalamiento = "a_menos_de_10km_pamplona"` (valor del contrato 1.4.0) y la acción recomendada, igual que hoy al vencer el reloj de 2 h; hoy solo muestra «Escalado al supervisor» y espera a que se pulse Aceptar/Rechazar o venza el reloj. No cambia el simulador (que ya escala por cercanía) ni el contrato | Vitest: un solo envío por cercanía; E2E F-07 | Claude Code `t39-sala-envio-cercania` · Codex · Antigravity F-07 |
| T-40 | `zip()` con `strict=` explícito (ruff B905, excluida en T-14) | `sim_core/stats.py`, `sim_core/metrics.py`, `scripts/*.py` | Cada `zip` lleva `strict=True` donde las secuencias deben tener igual longitud (y una prueba que lo justifique) o `strict=False` donde no; se quita B905 de `ignore` | `pytest -q`; resultados idénticos byte a byte | Claude Code `t40-zip-strict` · Codex · no aplica |
| T-41 | Persistencia de las sesiones interactivas (ARQ-04) | `sim_core/api.py`, `docs/03_arquitectura_hitl/protocolo_hitl.md` §8 | Las decisiones humanas y las corridas de la Sala IA sobreviven a un reinicio de la API (p. ej., un JSONL por sesión con código de participante, fuera de `web/public/data/`), sin datos personales | `test_api.py` (reinicio con el mismo almacén) | Claude Code `t41-persistencia-sesiones` · Codex · Antigravity F-05 |
| T-42 | Licencia del repositorio | `LICENSE`, `README.md` | **Decisión del equipo y el docente** (código y datos pueden tener licencias distintas); Claude Code solo la redacta cuando se decida, antes de crear un remoto | revisión | Claude Code `t42-licencia` · Codex · no aplica |
| T-43 | **Resuelta en T-56 (2026-12-03): A_n ex ante, `CLAUDE.md` §3.6 y `sim_core/acierto.py`.** **Decisión metodológica (preguntas en `auditoria/PARA_EL_DOCENTE.md`):** definición de A_n (§3.6). Hoy se juzga la última recomendación con la duración real; en la exploración Q0 × duración, 66 de 121 «errores» son recomendaciones correctas con la información del momento (emitidas antes de que empezara el bloqueo) | `CLAUDE.md` §3.6, `sim_core/metrics.py`, `tests/` | **Decisión del equipo y el docente**: mantener la regla actual (resultado) o evaluar con la información disponible al decidir. Si cambia: spec en `CLAUDE.md`, implementación y regeneración de las campañas | `test_e3.py` / `test_metricas` según la regla | Claude Code `t43a`/`t43b` · Codex · no aplica |
| T-44 | Campañas de confianza en condiciones de margen estrecho para contrastar H3 (p. ej. Q0 ≤ 0,8 o bloqueos ≥ 72 h, donde el agente falla en el 8,4 % de los casos) | `sim_core/trust.py`, `scripts/correr_experimentos.py`, `informe_final.md` §4.2 | Las campañas muestrean condiciones en que la tasa de acierto del agente varía; el informe estima la relación entre tasa de acierto y C final. Depende de T-43 | `test_confianza` nueva | Claude Code `t44-campanas-h3` · Codex · Antigravity F-08 |
| T-45 | Avisos de `npm audit` en `web/frontend` (1 moderado y 2 críticos, reporte de Codex del lote 4) | `web/frontend/package.json`, `package-lock.json` | Se revisa si afectan al código servido o solo a herramientas de desarrollo; se actualiza o se documenta la excepción | `npm audit`, `npm run build`, `npm test` | Claude Code `t45-npm-audit` · Codex · F-01 |

---

## Grupos paralelizables (sin archivos en común)

Cada **ola** depende de la anterior. Dentro de una ola, los grupos (carriles) pueden ir en paralelo porque no tocan los mismos archivos.

### Ola 0 (secuencial, bloquea todo)
- **T-01** (versionar la web, **hecha**: `3876c4a`) → **T-32** (finales de línea; debe integrarse antes de T-02) → **T-04** (limpieza del historial, si se aprueba). Las tres reescriben o confirman el árbol completo y no deben mezclarse con otros cambios.

### Ola 1
| Carril | Tareas | Archivos principales |
|---|---|---|
| A · Agente LLM | t05b, T-06 | `sim_core/agent_llm.py`, `sim_core/experiments.py` (solo `_cliente_llm_determinista_prompt`/calibración), `.env.example` |
| B · API | T-07 → T-08 → T-09 | `sim_core/api.py`, `sim_core/simulate.py` (solo `validar_config_corrida`), `tests/test_api.py` |
| C · Estadística y telemetría | T-10 | `sim_core/stats.py`, `sim_core/telemetry.py`, `sim_core/datos/` |
| D · Web y fixtures | T-11, T-17 | `web/backend/*`, `web/frontend/src/dominio.ts`, `web/frontend/src/api/datos.ts`, pruebas web |
| J · Cinética | t34a y t34a2 (hechas) → t34b, **después de T-32, T-04, T-02, T-07 y T-10** | `sim_core/disruptions.py`, `sim_core/simulate.py`, `sim_core/strategies.py`, `sim_core/experiments.py`, `tests/test_cinetica.py`, `web/frontend/src/types/contracts.ts` |
| E · Documentación | t05a (antes que t05b), T-18 (hecha en parte; quedan las partes "pendiente tras TNN") | `CLAUDE.md`, `docs/**`, `README.md`, `AGENTS.md` |

> Conflicto a vigilar: J (t34b), B y T-02 tocan `simulate.py`, y t34b también `strategies.py` (carril F); se integran de uno en uno y el siguiente se rebasa sobre `main`. **T-03 (Ola 2, carril F) no empieza hasta que t34b esté integrada.** B y T-02 tocan `simulate.py`/`api.py`, así que **T-02 va en el carril B** (t02a → t02b), antes de T-07; t02a solo toca `CLAUDE.md` y `contracts.py`. T-10 mueve el geojson que usa el frontend: coordinar con D (D importa la nueva ruta tras C).

### Ola 2
| Carril | Tareas | Archivos |
|---|---|---|
| F · Lógica E3 | T-03 → T-12 → T-19 (t19a → t19b) | `sim_core/strategies.py`, `sim_core/contracts.py`, `contracts.ts`, `web/frontend/src/views/Sala.tsx` |
| G · Contratos | T-13 (después de que F cierre los cambios de contrato) | `tests/test_contracts_ts.py` |
| H · Calidad y CI | T-14, T-15 | `pyproject.toml`, `package.json`, `.github/`, lock |
| I · Config | T-16 | `sim_core/config.py`, `export.py`; toca `api.py` y `agent_llm.py` → **después** de B y A |

### Ola 3 (limpieza)
T-20, T-21, T-22 (mismo módulo `experiments.py` → secuenciales entre sí), T-23 a T-27 (independientes).

**Hecho en T-36 (2026-11-25); revisada y E2E completo PASA (lotes 4, 4b y verificación final; correcciones FIX14–FIX17).** Después de las olas 1 y 2: **regenerar datos una sola vez** (tras t34b, T-02 y T-03; t34b y t03b no regeneran `web/public/data/` en su rama, y lo que regenere t02b para su criterio de r007 se vuelve a generar aquí) (`scripts/correr_experimentos.py`, `scripts/explorar_frontera.py`) y que **Antigravity ejecute `PLAN_QA_E2E.md`** completo.
