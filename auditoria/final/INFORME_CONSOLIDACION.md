# Informe final del programa de consolidación — DesvioLab v1.0.0-rc.2 (2026-12-08)

> Las secciones A–K describen el cierre de `v1.0.0-rc.1` y se conservan como estaban. La sección L describe lo que cambió hasta `v1.0.0-rc.2` y prevalece cuando las dos difieren.

Índice de evidencias: `auditoria/final/AUDITORIA_EXTERNA.md` §2. Estado por hallazgo: `docs/gestion/TASK_QUEUE.md`.

## A. Resumen ejecutivo
- **Estado inicial (`5b66e52`):** simulador verificado (407 pruebas), web publicada con decisiones humanas
  compartidas entre usuarios, sin límites de uso en la API, freno de costo del LLM que no limitaba la
  salida, registros con texto literal y 14 hallazgos de código del lote 5 de Codex abiertos.
- **Estado final (`v1.0.0-rc.1`, local):** sesiones aisladas y autoridad del servidor, límites de la API,
  presupuesto efectivo, registro mínimo, asistente sin fugas temporales, verificación numérica ampliada,
  identidad científica y manifiesto de resultados, gestión documentada. 533 pruebas aprobadas.
- **Madurez:** software de investigación **verificado y endurecido**, apto para una demostración y para
  revisión externa. **No validado científicamente** (sin Vensim/Simulink, sin datos reales, agente no
  calibrado, sin participantes).
- **Estado real de la entrega:** candidata local sin integrar en `main`, sin push ni despliegue. Falta la
  revisión de Codex y el E2E de Antigravity.

## B. Actividades
| ID | Estado | Implementación | Pruebas | Commit | Riesgo residual |
|---|---|---|---|---|---|
| DL-01 | Hecho | línea base | 407 + 1 | `01db201` | — |
| DL-02 | Hecho | `docs/gestion/*` | — | `997f27b` | — |
| DL-03 | Hecho antes (T-15) | `requirements.lock` | — | — | Linux sin verificar |
| DL-04 | Hecho | `sesiones.py`, `api.py` | `test_sesiones_api.py` | `ae4adb2` | sesiones en memoria |
| DL-05 | Hecho | `presupuesto.py`, `agent_llm.py`, script | `test_presupuesto_privacidad.py` | `c2b4719` | cota solo verificada en OpenAI |
| DL-06 | Hecho | `privacidad.py` | ídem, `test_asistente.py` | `c2b4719`, `cd53efc` | modo investigación con texto |
| DL-07 | Hecho | `asistente.py`, `Sala.tsx` | `test_asistente.py` | `cd53efc`, `5118d5b` | E2E pendiente |
| DL-08 | Hecho | `MODEL_MATRIX.md` | — | `997f27b` | — |
| DL-09 | Hecho | convergencia, `solve_ivp`, recortes | 3 archivos nuevos | `6befd24`, `54cd259` | defectos A y B |
| DL-10 | **Bloqueado** | — | — | — | sin Vensim ni MATLAB |
| DL-11 | Parcial | búsqueda real en OpenAlex | — | `5a91c10` | faltan bases y cribado doble |
| DL-12 | Hecho | referencias y 67 parámetros | — | `5a91c10` | 11 referencias sin consultar |
| DL-13 | Diseño | `evaluacion_agente_llm.md` | — | `997f27b` | sin ejecutar (costo) |
| DL-14 | **Bloqueado** | protocolo existente | — | — | participantes y ética |
| DL-15 | Parcial | `identidad.py`, manifiesto | `test_identidad.py` | `54cd259` | sin refactor (H-14, H-15) |
| DL-16 | Parcial | validación de JSON y correcciones | Vitest 27 | `5118d5b` | sin rediseño visual |
| DL-17 | Hecho | CI manual, docs | — | `5a35c98`, `5d107e4` | CI sin ejecutar |
| DL-18 | Hecho | paquete y etiqueta | — | `4e2a87b` y siguientes | sin publicar |

## C. Arquitectura
- **Inicial:** API sin estado de usuario: las decisiones humanas se guardaban por `run_id` y la corrida
  global se sobrescribía.
- **Final:** tres identidades (ADR-01). `run_id` es la corrida canónica e inmutable; `sesion_id` lleva las
  decisiones y la corrida reanudada; `experiment_id` es la configuración efectiva. El servidor es la
  autoridad de la respuesta humana (ADR-04). Middleware de límites delante de las rutas. Presupuesto y
  privacidad en módulos propios (ADR-02, ADR-03). Contrato 1.8.0.
- **Justificación:** cada cambio cierra un hallazgo reproducible (H-01, H-02, H-11, H-12, B2, I4).

## D. Seguridad
| Vulnerabilidad | Corrección | Prueba | Restante |
|---|---|---|---|
| Decisiones compartidas entre usuarios (H-01) | sesiones del servidor | `test_h01_*` | — |
| Cupo eludible con identificadores nuevos (H-02, M2) | solo sesiones emitidas y tope diario | `test_h02_*` | abuso distribuido agota el tope (sin costo) |
| Escalamiento declarado por el cliente (H-11) | autoridad del servidor | `test_h11_*` | — |
| Saturación (H-12) | 429/413/503 | `test_h12_*` | — |
| Salida del LLM sin límite (B2, H-03) | reserva previa y `max_tokens` | `test_reserva_*` | Gemini sin cota verificada → bloqueado |
| Credenciales en logs (I4) | `redactar` | `test_error_con_credencial_*` | — |
| Texto literal en logs (H-04) | registro mínimo | `test_asistente.py` | modo investigación |
| Fuga temporal en el contexto (I1, I11, H-10) | filtros y relectura | `test_i1_*`, `test_i11_*` | — |
| Dependencias | `npm audit`: 0 altas | — | `pip-audit` no ejecutado localmente |

## E. Validación científica
- **Ecuaciones verificadas:** (1)–(12), (7'), Q_est_rep, A_n e indicadores (`MODEL_MATRIX.md`).
- **Convergencia:** dt, dt/2 y dt/4 en D0–D4, cambio máximo 0,096 %.
- **Referencia independiente:** `solve_ivp`, error relativo de Q ≤ 9e-7.
- **Recortes:** inactivos en 160 corridas.
- **Defectos menores (no corregidos):** A, el cruce de L_P dentro de las etapas de RK4; B, el trapecio del
  IR en el salto del desvío.
- **Reproducibilidad:** byte a byte (pruebas existentes) y manifiesto SHA-256.
- **Referencias:** 18 verificadas, 3 con discrepancias, 2 no encontradas y 11 sin consultar; la Ea de la
  fresa (36,7 frente a 32,14 kJ/mol) está pendiente.
- **PRISMA:** búsqueda real en OpenAlex (35/45/184/589 registros); faltan las bases institucionales y el
  cribado doble.
- **Resultados experimentales:** sin cambios (T-58). **No se regeneró nada.**
- **Limitaciones:** ver `VALIDATION_MATRIX.md`.

## F. Inteligencia artificial
- **Arquitectura:** el agente de decisión (LLM o sustituto) está separado del asistente de la Sala, que
  explica y no decide.
- **Calibración:** la única real sigue siendo 7/15, κ = 0, no superada. No hubo calibraciones nuevas.
- **Costos:** presupuesto reservado y bloqueo sin cota verificada.
- **Llamadas externas del programa:** ninguna en las pruebas. **Una** llamada real a Gemini durante la
  verificación manual local, porque la API cargó `.env` con el chat habilitado. Fue en el nivel gratuito,
  falló en el proveedor, respondió la plantilla y no se registró texto.
- **Contribución humano–IA:** E3 − E2R no favorece al humano en D3 (T-58); H3 no es contrastable con este
  agente. Sin datos de personas.

## G. Interfaz
- **Mejoras:** validación de los JSON (error visible en lugar de una caída silenciosa), sesión con
  renovación ante 401, cercanía a Pamplona correcta, instante del contexto en el ciclo pendiente.
- **Comprobación en la app real (API + Vite):** `POST /api/sesiones`, `/api/decision` y
  `/api/sala/preguntar` respondieron 200 y la consola quedó sin errores.
- **No hecho:** rediseño visual, auditoría de accesibilidad y medición de rendimiento. Build de 283 kB
  (91 kB gzip).

## H. Pruebas
| Comando | Resultado |
|---|---|
| `python -m pytest` | 533 aprobadas, 0 fallidas, 9 omitidas (8 de la malla completa y Vensim), 5 xfail (defectos A y B) |
| `pytest --cov=sim_core` | 94 % medido (`api.py` 97 %, `sesiones.py` 96 %, `asistente.py` 93 %) |
| `ruff check`, `ruff format --check` | limpios |
| `npm test` / `lint` / `typecheck` / `build` | 27 aprobadas / limpio / limpio / correcto |
| E2E S-01..S-07 | **no repetido**: el script es de Antigravity y necesita la sesión (solicitud 15) |

## I. Git
- **Rama:** `chore/desviolab-v1-consolidacion`, 15 commits sobre la base; 66 archivos, +4 708 / −267.
- **Árbol:** limpio salvo `.claude/` (configuración local, no versionada por regla).
- **Etiquetas locales:** `baseline/pre-consolidacion-5b66e52` y `v1.0.0-rc.1`.
- **Publicación (requiere autorización):**
  1. Revisión de Codex y E2E.
  2. `git switch main`, después `git merge --no-ff chore/desviolab-v1-consolidacion`.
  3. `git push origin main` (y, si se quiere, la etiqueta).
  4. Redesplegar Render y Pages juntos (HANDOFF).
- **Nota de privacidad:** el commit `01db201` del historial local contiene salidas con la ruta del usuario
  de Windows. En la punta están saneadas. Quitarlas del historial exigiría reescribirlo, cosa que no se
  hizo (operación destructiva); decidir antes del push.

## J. Bloqueos externos
Ver `docs/gestion/BLOCKERS.md`:

| ID | Bloqueo | Qué afecta |
|---|---|---|
| B-01 | Vensim y MATLAB | DL-10, H-06, H-07 |
| B-02 | Bases y revisores de PRISMA | DL-11 |
| B-03 | Presupuesto de la calibración | DL-13, H-09 |
| B-04 | Participantes y ética | DL-14 |
| B-05 | Licencia | H-24 |
| B-06 | Push y despliegue | DL-18 |
| B-07 | Revisión de Codex y E2E | — |

## K. Auditoría externa
- **Paquete:** `auditoria/final/` (`AUDITORIA_EXTERNA.md`, `linea_base/`, `verificacion_final/`,
  `manifiesto_resultados.json`, este informe).
- **Instrucciones y comandos:** `AUDITORIA_EXTERNA.md` §3 y §4.
- **Mayor riesgo para revisar:**
  - aislamiento y autoridad en `api.py`;
  - caminos al proveedor sin reserva;
  - fugas temporales del contexto del asistente;
  - los defectos numéricos A y B;
  - afirmaciones de validación en los manuscritos.


## L. Cierre de la versión candidata `v1.0.0-rc.2`

### L.1 Qué se hizo después de rc.1

| Bloque | Resultado | Evidencia |
|---|---|---|
| Correcciones numéricas A y B (DL-09) | **A:** el régimen de la vía se fija por subintervalo de RK4 y el cruce de L_P es un evento; el error en D1 frente a `solve_ivp` pasa de 1,1e-3 a 1,05e-5. **B:** el IR usa el límite izquierdo de P en t_δ; el error en D3-E2 pasa de 7,4e-4 a 7,1e-7. Las 5 xfail pasan sin marca | `b17ccfc`; `docs/02_modelo_matematico/verificacion_numerica.md` §3bis |
| Malla completa de convergencia | 123 aprobadas, 0 omitidas, 0 xfail (dt, dt/2 y dt/4 en los 5 escenarios) | `docs/02_modelo_matematico/evidencia_dl09/` |
| Refactorización (DL-15) | Integrador, estrategias, `simular`, API y sensibilidad. La huella base (269 casos) y la ampliada (375 casos: rechazos, segundo rechazo, decisiones humanas, Q0, cinética conocida, nominal) son idénticas antes y después | `304153f`; `scripts/huella_regresion.py` |
| Bloqueo de salidas (DL-06, bloque C) | `.env` no concede permisos; `DESVIOLAB_ENTORNO=pruebas` bloquea antes de abrir la conexión | `6c755d3`; `tests/test_aislamiento_entorno.py` |
| Regeneración de resultados | Cada paso sale de un árbol limpio y queda en su commit; T-58 se conserva como evidencia | `e61dee8`–`9ad7020`; `resultados_dl09.md` |
| Comparación con T-58 | Ver L.2 | `comparacion_t58_dl09*.md` |
| Rediseño web (DL-16) | «Kilómetro»: tokens con contraste WCAG verificado (Vitest) y 5 vistas × 7 anchos × 2 temas sin desbordamiento | `832ac13`; `DISENO_UI.md` §R; `web/frontend/e2e/reportes/capturas_rediseno/despues/` |
| E2E | 21 flujos con la web y la API reales: 20 pasan. Falla S-19 (Google Fonts), que queda abierto | `web/frontend/e2e/reportes/2026-12-08_dl_final_E2E.md` |
| CI (DL-17) | `pip-audit` sobre el lock (sin vulnerabilidades conocidas) y marcador `slow`. **GitHub Actions no se ejecutó** | `verificacion_ci_local.md` |
| Auditoría interna independiente | 16 hallazgos y 3 sospechas. Corregidos AI-01, 02, 04, 05, 07 y 08; los demás, aceptados o documentados como riesgo residual | `auditoria_interna.md`, `resoluciones_auditoria_interna.md` |
| Saneamiento del historial | Se retiraron del historial local de la rama las rutas con el nombre de usuario. `main` y el remoto no se tocaron | `saneamiento_historial.md` |

### L.2 Resultados científicos nuevos frente a la línea base T-58

**Ninguna conclusión cambia.** Detalle de los cambios:

- **Valor recuperado:** cambia de +0,001 a +0,008 pp, y solo en D1 y D2.
- **IR:** cambia como mucho 0,0003.
- **Desperdicio, destinos y desvíos:** no cambian en ninguna celda.
- **Pruebas estadísticas:** ninguna de Holm ni del LMM cambia de significación.
- **Pollo D2:** E1, E2R y E3 pasan a empatar exactamente (92,0324 %). Antes, E2R y E3 superaban a E1 en 0,0003 pp, un artefacto del defecto A. Con el empate, χ² de Friedman pasa de 13,9 a 15,0.

Lectura de las estrategias, que se mantiene:

- **E1:** pierde el lote cuando el bloqueo es largo.
- **E2:** desvía de más en D3.
- **E2R y E3:** obtienen el mayor valor medio en D3 en fresa, res y pollo.
- **E3 frente a E2R:** E3 nunca supera a E2R. La ventaja sobre E2 viene de la información del reporte, no del humano.
- **H3:** sigue sin poder contrastarse con este agente.

### L.3 Pruebas al cierre

| Comando | Resultado |
|---|---|
| `python -m pytest` | 556 casos: 547 aprobados, 9 omitidos, 0 xfail, 0 fallos (`verificacion_final/pytest_cierre_rc2.xml`) |
| `ruff check`, `ruff format --check` | limpios |
| Vitest, ESLint, `tsc`, build | 71 aprobadas, limpio, limpio, correcto |
| `npm audit --omit=dev` | 0 vulnerabilidades |
| `pip-audit` (lock) | sin vulnerabilidades conocidas |
| E2E | 20 de 21 (S-19, Google Fonts, abierto) |

### L.4 Riesgos residuales

- Sesiones en memoria (H-20).
- Tope diario del asistente por proceso (AI-09).
- Instante de la decisión propuesto por el navegador (AI-06).
- `X-Forwarded-For` en Render sin verificar (AS-01).
- Google Fonts (S-19).
- Validación científica pendiente: `DEPENDENCIAS_EXTERNAS.md`.

### L.5 Estado de la entrega

- **Rama y etiqueta:** rama local `chore/desviolab-v1-consolidacion`, etiqueta local `v1.0.0-rc.2`.
- **Publicación:** sin integrar en `main`, sin push, sin despliegue y sin publicar.
- **Auditoría externa:** pendiente, con Gemini (`AUDITORIA_EXTERNA.md`).

## M. Cierre técnico de `v1.0.0-rc.3` (2026-12-09)

### M.1 Qué se hizo

| Bloque | Resultado | Evidencia |
|---|---|---|
| S-19 / T-24 / AI-13 | 7 WOFF2 de Barlow y Barlow Semi Condensed descargados del repositorio oficial `jpt/barlow` (commit `dc2940e`). Hashes de blob verificados, sin modificar, con OFL 1.1, autores y sumas SHA-256. CSS local con `font-display: swap`. Sin Google Fonts, preconnect ni dns-prefetch. La compilación con `--base=/DesvioLab/` reescribe las rutas | `30e7729`, `7587263`; E2E S-19 y S-21 |
| AI-06 (mitigado) | El servidor anota la entrega de cada ciclo a cada sesión y registra el retardo que mide. Con el plazo vencido, el supervisor actúa a las 2 h exactas. Responde 422 si el ciclo no se entregó | `c43e2b7`, `3d58dc5`; `test_reloj_decisiones.py`; E2E S-22 |
| AI-09 (mitigado) | Tope diario en disco, con bloqueo entre procesos (token y retirada atómica), expiración UTC y falla cerrada | `c43e2b7`, `ad3a856`, `3d58dc5`; `test_contador_diario.py` (4 procesos reales) |
| AS-01 (verificado en local) | Las cabeceras solo se leen si el par es privado, local o del espacio 100.64.0.0/10. La entrada izquierda de `X-Forwarded-For` nunca se usa. Saltos configurables; cabecera del borde desactivada en `render.yaml` | `c43e2b7`, `3d58dc5`; `test_ip_cliente.py` (16) |
| H-22 | `catalogo.generado.ts` generado desde `params.py` y comprobado por las pruebas; las descripciones de los escenarios se construyen con sus parámetros | `e4d8dcf`, `3d58dc5` |
| H-23 | `CLAUDE.md` pasa de 118 a 78 KB, con mapa de lectura; historia en `REGISTRO_CAMBIOS_ESPEC.md` (copia literal verificada línea a línea); `AGENTS.md` remite a §9 | `fd8822f` |
| Recuentos | Corregidos y verificados contando sobre las tablas: 14 actividades hechas y 4 con dependencia externa; 26 hallazgos (14/7/5). Todos los commits citados existen | `c21f439`; `docs/gestion/TASK_QUEUE.md` |
| Auditoría interna de rc.3 | 9 hallazgos (1 alto, 3 medios, 4 bajos, 1 informativo) y 4 sospechas: 8 corregidos, 1 mitigado (RC3-02); 2 sospechas pendientes del despliegue | `auditoria_interna_rc3.md`, `resoluciones_auditoria_interna_rc3.md` |

### M.2 Integridad científica

No cambió ninguna ecuación, ningún parámetro ni ningún resultado publicado:

- el manifiesto de 245 archivos, vuelto a calcular, es idéntico salvo la marca de tiempo;
- las huellas de regresión son iguales a las de rc.2;
- la comparación con T-58 es la misma de rc.2;
- no hay NaN ni inf en 275 archivos.

El proyecto sigue **verificado, pero no validado científicamente** (`DEPENDENCIAS_EXTERNAS.md`).

### M.3 Pruebas al cierre

| Comando | Resultado |
|---|---|
| `python -m pytest` | 601 casos: 592 aprobados, 9 omitidos (justificados), 0 xfail, 0 fallos |
| Malla completa de convergencia | 123 aprobadas |
| Huellas | `c3cce6f5…` (269) y `366bfa29…` (375) |
| `ruff check`, `ruff format --check`, `tsc`, ESLint, build | limpios |
| Vitest | 73 aprobadas |
| E2E local | 23 de 23 |
| `pip-audit`, `npm audit --omit=dev` | sin vulnerabilidades conocidas; 0 |

Evidencia: `auditoria/final/verificacion_rc3/`.

### M.4 Estado de la entrega

- Rama local `chore/desviolab-v1-consolidacion` con la etiqueta local `v1.0.0-rc.3`. Se conservan `rc.1` y `rc.2`.
- Sin integrar en `main`, sin push, sin despliegue y sin publicación.
- La auditoría externa con Gemini sigue pendiente.

## N. Restauración del diseño visual original, `v1.0.0-rc.4` (2026-12-09)

- **Decisión del propietario:** retirar el rediseño «Kilómetro» de DL-16 y recuperar el diseño anterior, sin perder ninguna mejora técnica.
- **Referencia visual:** commit `59aa375`, padre inmediato del rediseño (`895de5a`, `edbeaa9`, integrado en `832ac13`), y las capturas `capturas_rediseno/antes/` (`39011c6`).
- **Método:** recuperación selectiva, sin revertir el proyecto ni la carpeta `web`.
  - Los CSS se tomaron de `59aa375`.
  - Al TSX se le aplicó el diff inverso del rediseño, conservando el `useLayoutEffect` del mapa.
  - Se retiró `Kilometraje.tsx`.
  - Los cambios posteriores al rediseño (sesiones, reloj, catálogo, validación) quedaron intactos; el auditor interno comprobó que el diff de `Sala.tsx` frente a `59aa375` es idéntico al de `edbeaa9..rc.3`.
- **Fuentes:** las originales (Urbanist, Inter, JetBrains Mono), locales, con OFL 1.1 y hash de blob verificado contra cada repositorio oficial.
- **Accesibilidad:** cinco tokens del tema claro, ligeramente oscurecidos. Limitación declarada: en Experimentos las estrategias se distinguen solo por color, orden, leyenda y `aria-label`, como en el diseño original.
- **Diagrama de bloques:** solo título y figura, a petición del propietario.
- **Pruebas:** pytest 592/9/0, Vitest 69, E2E 23/23, 70 combinaciones de captura sin desbordamiento, ruff, tsc, ESLint, build y npm audit limpios. Huella y manifiesto idénticos.
- **Hallazgo propio:** la etiqueta rc.3 no pasaba `ruff format --check` por `tests/test_agente.py`; se corrigió en rc.4.
- **Estado:** etiqueta `v1.0.0-rc.4`.
- **Publicación posterior (DL-19, autorizada por el propietario):** `main` en GitHub, web en GitHub Pages y API en Render. Al publicar se corrigió AS-01R (identidad del cliente tras el proxy), verificado en producción.
