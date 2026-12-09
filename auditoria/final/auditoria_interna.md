# Auditoría interna adversarial — programa de consolidación v1 (2026-12-08)

## 1. Alcance

- Diff `baseline/pre-consolidacion-5b66e52..HEAD` en la rama local `chore/desviolab-v1-consolidacion` (35 commits hasta `49285aa` al empezar; durante la auditoría se añadió `599b2cf`, solo documentación).
- Estado actual del árbol: núcleo numérico (`integrator.py`, `model.py`, `metrics.py`), refactor `c9ad981`, resultados regenerados, sesiones y límites de la API, presupuesto LLM, bloqueo de salida externa, privacidad, web y E2E (solo lectura), CI, integridad de git y coherencia documental.
- Norma: `CLAUDE.md` (§2–§9). No se confió en las afirmaciones de la documentación: cada una se contrastó con código, pruebas o datos.

## 2. Método

Lectura del código y de los diffs, ejecución local de pruebas y scripts, recálculo de huellas SHA-256 y comparación celda a celda de los CSV con `pandas`. Para el oráculo del refactor se ejecutó `scripts/huella_regresion.py` también sobre una copia del commit anterior al refactor (`git archive 87569aa`, extraída fuera del repositorio). No se ejecutó el E2E (otro agente lo modifica), no se llamó a la red, no se leyó `.env` y no se modificó ningún archivo salvo este.

## 3. Comandos y resultados

| Comando | Resultado |
|---|---|
| `.venv/Scripts/python -m pytest -q -p no:cacheprovider` | **OK**: 542 aprobadas, 9 omitidas, 0 fallos (exit 0). Un aviso de deprecación de Starlette/httpx |
| `DESVIOLAB_CONVERGENCIA_COMPLETA=1 … pytest tests/test_convergencia_ampliada.py -q` | **OK**: 51/51 aprobadas, sin omisiones (exit 0) |
| Los 123 casos de la malla documentada | son `test_convergencia_ampliada.py` + `test_referencia_independiente.py` + `test_convergence.py` (123 recolectados); no se volvieron a ejecutar los 72 restantes con la malla completa (la evidencia `evidencia_dl09/malla_completa.txt` dice 123 aprobadas sin registrar el comando) |
| `.venv/Scripts/python scripts/huella_regresion.py` | **OK**: `c3cce6f5…0680ba`, 269 casos (coincide con lo esperado) |
| Mismo script sobre `87569aa` (antes del refactor) | **OK**: huella idéntica `c3cce6f5…0680ba` |
| `.venv/Scripts/ruff check .` / `ruff format --check .` | **OK** / **OK** (159 archivos) |
| `git fsck --no-dangling` | **OK** (sin errores) |
| Recalcular SHA-256 de `auditoria/final/manifiesto_resultados.json` | **OK**: 245/245 coinciden |
| Búsqueda de NaN/inf en JSON/CSV de `datos/`, `sensibilidad/`, `web/public/data/` | **OK**: 0 apariciones |
| Comparación T-58 vs DL-09 (`factorial_celdas.csv`, `pruebas_friedman_wilcoxon.csv`, `lmm_valor_recuperado.csv`, principal y las dos sensibilidades) | **OK**: ver §5 |
| `git grep -i -E "<usuario-local>|<correo>|@gmail" HEAD` / `git grep -E "C:[\\/]+Users" HEAD` | **OK**: 0 apariciones |
| Prueba manual del límite 413 con cuerpo *chunked* (TestClient) | **FALLA el control**: ver AI-01 |

## 4. Verificación por punto

1. **Defectos A y B (`0786d48`).** A: `paso_rk4` fija `afectado` con la X inicial del subintervalo (`integrator.py:101`) y el cruce de L_P es candidato de evento (`integrator.py:496`) con `ajustar_frontera` (`:553`). La detección usa la propuesta calculada en el régimen previo (v0), que es la correcta; la bisección rehace un solo paso RK4 desde `t_a` con el mismo régimen, coherente con §3.3/§3.8. B: `calcular_ir_trapecio` (`metrics.py:50-67`) suma `(1−α)·I·Q/P0` al extremo derecho del tramo en el que δ pasa de 0 a 1; con `_registrar_punto` (que reemplaza el punto de igual t) el tramo que termina en t_δ queda con el límite izquierdo y el tramo de duración 0 se ignora. Correcto para (8). Otras discontinuidades de P revisadas: llegada (descargue con F_E·Q → S_E; P continua), Pamplona (α·I·Q → α·S_R, continua), rechazo φ (F_W retira I de forma continua; sin salto), capacidad de Pamplona (solo estado final, no la serie). Ninguna otra mal tratada.
2. **xfail retirados.** Se retiraron 5 marcas; la prueba del IR pasó a exigir orden ≥ 1,6 (`d2 ≤ d1/3 + 2e-6`), más estricta que la cota anterior; el resto quedó sin tocar. En el diff de `tests/` no hay tolerancias relajadas; las aserciones eliminadas de `test_api.py` se sustituyen por las equivalentes con sesión (cambio de comportamiento especificado en DL-04).
3. **Malla de convergencia.** OK (arriba).
4. **Refactor `c9ad981`.** Huella idéntica antes y después. Cobertura del oráculo: ver AI-05.
5. **Resultados.** Ver §5.
6–9. Ver hallazgos.
10. **Web/E2E.** `desbordamiento.json`: 70 combinaciones (5 vistas × 7 anchos × 2 temas), 0 fallos, 0 errores de consola. No se ejecutó el E2E. Árbol de trabajo con `web/frontend/e2e/s01_s07_sala.mjs` modificado y `reportes/capturas_dl_final/` sin seguimiento (otro agente).
11–13. Ver hallazgos.

## 5. Resultados regenerados frente a `evidencia/t58_antes_dl09/`

Confirmado exactamente contra los CSV:

- Valor recuperado: cambia solo en D1 y D2 (32 de 80 celdas), +0,0013 a +0,0080 pp; media +0,0031 (D1) y +0,0055 (D2). D0, D3, D4 idénticos.
- IR: hasta +0,0003 (21 celdas, D1–D4). Pérdida de calidad: −0,0068 a 0 pp en D1/D2 (la tabla 10b no la menciona; no es contradicción).
- Desperdicio, fracciones de destino, % de desvíos y de desvíos innecesarios: sin cambios.
- Pollo D2: E1, E2R y E3 = 92,0324 (antes 92,0244 / 92,0247 / 92,0247). Friedman χ² 13,9091 → 15,0 (p 0,00303 → 0,00182); `pct_gana_a` E2R–E1 y E3–E1 3,33 → 0.
- 0 cambios de significación (α = 0,05) en Holm, Friedman y LMM en el caso principal y en las dos sensibilidades; mismo patrón de cambios en las sensibilidades.
- Las afirmaciones de `informe_final.md` §4.11 y de `CLAUDE.md` §10 (último punto) coinciden con los datos.
- No hubo cambios en `sim_core/` ni en los scripts de experimentos después de `804cb6c` (commit de partida de la regeneración).

## 6. Hallazgos confirmados

| ID | Severidad | Archivo:línea | Descripción | Evidencia | Corrección recomendada |
|---|---|---|---|---|---|
| AI-01 | medio | `sim_core/api.py:517-521` | El límite de 64 KiB (413) solo mira `Content-Length`. Un cuerpo con `Transfer-Encoding: chunked` lo elude y FastAPI lo lee entero. | Un POST *chunked* de ~200 KB a `/api/simular` devuelve 422 (cuerpo parseado); el mismo cuerpo con `Content-Length` da 413. `TASK_QUEUE` marca H-12 como RESUELTO. | Limitar la lectura del cuerpo en el middleware (leer el stream hasta 64 KiB y cortar) o en el servidor ASGI; añadir la prueba *chunked* a `test_sesiones_api.py`. |
| AI-02 | medio | `sim_core/api.py:252-275`, `:84` | `GET /api/corridas/{run_id}` simula bajo demanda cualquier réplica canónica ≤ 9999 (20 000 variantes por estrategia) con costo 1 ficha, frente a 10 de `POST /api/simular`. Un cliente puede pedir ~300 simulaciones/min, ocupar el semáforo (2) y forzar 503 al resto, y desplazar del LRU las corridas precalentadas. Lo mismo vale para `/api/telemetria/{run_id}`. | Código: `COSTO_SOLICITUD` solo cubre rutas POST; `obtener_corrida` llama a `_simular`. | Cobrar 10 fichas a los GET que no estén en memoria (o a todos los de `/api/corridas/{id}` y `/api/telemetria/{id}`), o limitar las réplicas bajo demanda a las publicadas. |
| AI-03 | bajo | `docs/gestion/PROJECT_STATE.md:7`, `docs/gestion/HANDOFF.md:1-7`, `docs/gestion/TASK_QUEUE.md:31`, `CLAUDE.md:491` | La documentación afirma que existe la etiqueta local `v1.0.0-rc.2` y da comandos con ella. No existe: solo `baseline/pre-consolidacion-5b66e52`, `v1.0` y `v1.0.0-rc.1` (`7133654`). | `git tag` | Crear la etiqueta al cerrar (tras `599b2cf`) o corregir los textos a «pendiente». |
| AI-04 | bajo | `scripts/manifiesto_resultados.py:23-29`, `sim_core/identidad.py:~113` | El manifiesto busca `metadatos.json` en la raíz de cada directorio. En `sensibilidad/q0_095_100*/` está en `datos/`, así que su procedencia sale `null` aunque existe (`git_commit 79c3c53`, árbol limpio). `figuras/` y `web/public/data/` tampoco tienen procedencia; `frontera_*.csv` (regenerado en `7bb3874`) queda bajo el `metadatos.json` del factorial (`804cb6c`). H-21 figura como RESUELTO. | `manifiesto_resultados.json`: `generado_en_commit = None` en 4 de 5 directorios. | Buscar `metadatos.json` de forma recursiva y registrar la procedencia por archivo o por paso de regeneración. |
| AI-05 | medio | `scripts/huella_regresion.py:46-75` | El oráculo de 269 casos no ejercita varias rutas que `c9ad981` refactorizó: 0 rechazos del operador simulado, 0 `segundo_rechazo`, 0 re-consultas tras rechazo, 0 decisiones humanas aceptadas ni escaladas por `sin_respuesta_2h` humana, `conocer_cinetica`, `rango_q0`, modo nominal, API y `sensibilidad_*`. Lo que sí cubre: 23 escalamientos `sin_respuesta_2h`, 8 `a_menos_de_10km_pamplona`, 19 decisiones de regla, 3 aceptaciones y 1 rechazo (humano), extensiones en D3/D4 y 4 campañas de 15 viajes. | Conteo de las decisiones de la muestra (script ad hoc). El script se introdujo en el mismo commit del refactor (la huella anterior la confirmé yo con `87569aa`). | Añadir casos con C₀ bajo o β grande que fuercen rechazos y segundo rechazo, varias decisiones humanas (aceptar, rechazar, retardo ≥ 2 h), `conocer_cinetica=True`, `rango_q0` y una pasada corta de `analisis_sensibilidad`. Hoy esas rutas dependen solo de `test_e3.py`/`test_api.py` (en verde). |
| AI-06 | bajo | `sim_core/api.py:344-354` | La autoridad del servidor en el escalamiento depende de instantes que propone el navegador: `retardo = t_decision − t_alerta`. Un cliente evita el escalamiento `sin_respuesta_2h` enviando un retardo menor de 2 h. La cercanía solo se evalúa con la X al abrir el ciclo: si el camión cruza los 70 km mientras el humano decide, no escala. En cambio, el operador simulado escala al cruzar (`integrator.py:499-511`). | Código. Coherente con el texto de DL-04, pero distinto de la regla de §6 para E3 («camión a < 10 km de Pamplona sin decisión»). | Documentar que en la Sala el tiempo de decisión es simulado y lo elige el humano, o evaluar la cercanía con la X en `t_decision_h`. |
| AI-07 | bajo | `sim_core/agent_llm.py` (sin llamada a `purgar_jsonl`), `sim_core/asistente.py:437-440` | La retención (`DESVIOLAB_REGISTROS_RETENCION_DIAS`) solo purga `logs/sala/conversaciones.jsonl` y solo al crear el asistente (arranque). `logs/agente/*.jsonl` no se purga nunca. CLAUDE.md §6 dice que la variable «purga los JSONL». | grep: `purgar_jsonl` solo en `asistente.py`. | Purgar también el registro del agente y hacerlo periódicamente o al escribir. |
| AI-08 | bajo | `sim_core/asistente.py:640-642` | En modo «mínimo» se guarda el SHA-256 sin sal de la pregunta y de la respuesta. Las preguntas cortas o frecuentes («¿qué hago?») se recuperan con un diccionario, así que «sin texto literal» no equivale a no recuperable. | Código. | Usar HMAC con la sal de `seudonimo` para las huellas. |
| AI-09 | bajo | `sim_core/asistente.py:436,532-545` | El «tope global diario» (`DESVIOLAB_CHAT_MAX_DIA`) vive en memoria del proceso. En Render gratuito, que se duerme y reinicia, el contador vuelve a 0 en cada arranque: es un tope por proceso, no por día. | Código. Riesgo de costo nulo mientras el proyecto de Google no tenga facturación (T-61). | Persistir el contador o declararlo como tope por proceso. |
| AI-10 | bajo | `sim_core/entorno.py:39-46` | `.env` no puede activar permisos (correcto; también ignora las variantes en minúsculas), pero sí puede subir los topes de costo (`DESVIOLAB_LLM_MAX_TOKENS`, `DESVIOLAB_LLM_MAX_LLAMADAS`, `DESVIOLAB_CHAT_MAX_PREGUNTAS`, `DESVIOLAB_CHAT_MAX_DIA`) y fijar `DESVIOLAB_CHAT_API_URL`/`DESVIOLAB_LLM_API_URL`. | Código. | Tratar también los topes como variables solo del entorno real, como los permisos. |
| AI-11 | informativo | `.github/workflows/ci.yml:31`, `pyproject.toml:36-38` | El marcador `slow` está registrado, pero ninguna prueba lo usa (`pytest -m slow` recolecta 0). `-m "not slow"` corre la suite completa (~6 min); el comentario sugiere lo contrario. | `pytest -m slow --co` → 0 | Marcar las pruebas largas o quitar el filtro. |
| AI-12 | informativo | `.github/workflows/*.yml` | Acciones fijadas por etiqueta (`@v4`, `@v5`), no por SHA. La CI nunca se ejecutó en GitHub (sin push). El lock no está verificado en Linux (DL-03). | Lectura. | Fijar por SHA; ejecutar los flujos una vez tras el push. |
| AI-13 | informativo | `web/frontend/index.html:9` | Google Fonts se carga desde `fonts.googleapis.com`: es la única salida externa de la web y expone la IP del visitante a Google (pendiente T-24). | grep | Servir las fuentes localmente. |
| AI-14 | informativo | `render.yaml:22`, `README.md:138`, `docs/04_resultados_articulo/articulo_borrador.md:5`, `scripts/generar_documentos.py:59` | Hay identificadores personales versionados: el usuario de GitHub en la URL de Pages y los nombres de los autores (esperables en un artículo). El correo personal del autor está en los metadatos de los 35 commits (no en archivos). No hay rutas locales absolutas. | grep | Ninguna acción obligatoria con el repositorio privado; revisar antes de hacerlo público. |
| AI-15 | informativo | `scripts/web/capturas_cdp.mjs:61-67` | La medida de desbordamiento excluye los elementos dentro de contenedores con `overflow` distinto de `visible`. Un contenido recortado por `overflow:hidden` cuenta como «sin desbordamiento». | Código. | Medir también el `scrollWidth` de los contenedores con recorte. |
| AI-16 | informativo | rama | Todo el programa está en una sola rama `chore/…` con sub-ramas fusionadas (`18d5504`), no en una rama `tNN` por tarea integrada en `main` (§9.2 regla 10). Los 35 commits del rango cumplen el prefijo de ID y el trailer `Co-Authored-By`. Durante la auditoría, HEAD avanzó a `599b2cf`. | `git log` | Documentar la excepción en §9.2 o integrar por tareas. |

## 7. Sospechas (no confirmadas)

| ID | Severidad | Archivo:línea | Descripción | Qué falta para confirmar |
|---|---|---|---|---|
| AS-01 | medio | `sim_core/api.py:432-439`, `render.yaml` | Con `DESVIOLAB_CONFIAR_PROXY=1` se toma la **última** IP de `X-Forwarded-For`. Si el balanceador de Render (o un CDN delante) no añade la IP real del cliente como último elemento, todos los clientes comparten cubeta (DoS fácil) o la clave es la IP del borde. | Ver las cabeceras reales que llegan a Render. |
| AS-02 | bajo | `sim_core/sesiones.py:170-180` | El limitador expulsa por LRU más allá de 10 000 clientes. Con muchas IP (p. ej. IPv6), un atacante puede recuperar fichas expulsando su propia cubeta. | Prueba de carga. |
| AS-03 | bajo | `scripts/calibrar_agente_llm.py:163-165`, `agent_llm.py:465-472` | La reserva del peor caso usa una cota de **entrada** estimada (bytes × 1,1 + 300), no impuesta por el proveedor. El reintento añade texto de error al prompt. El margen (bytes ≫ tokens) parece suficiente; un exceso solo se registra después de pagar. | Medir el reintento más largo posible. |

## 8. Coherencia documental

- Confirmado: 551 casos (542 aprobados, 9 omitidos, 0 xfail); 123 casos de la malla; huella de 269 casos; 245 huellas del manifiesto; cifras de §4.11 y de §10.
- Falso: la etiqueta `v1.0.0-rc.2` (AI-03).
- Sobredeclarado: H-12 «RESUELTO» (AI-01, AI-02) y H-21 «RESUELTO» (AI-04).
- Correcto: ningún documento afirma validación científica; `PROJECT_STATE.md`, `VALIDATION_MATRIX.md`, `INFORME_CONSOLIDACION.md` y `AUDITORIA_EXTERNA.md` dicen explícitamente «no validado científicamente». DL-10, DL-14 y H-05/06/07/09/24 figuran como bloqueados, lo que es coherente con la ausencia de MATLAB, Vensim, participantes y decisiones del equipo.
- `CHANGELOG.md` está en `docs/gestion/`, no en la raíz.
