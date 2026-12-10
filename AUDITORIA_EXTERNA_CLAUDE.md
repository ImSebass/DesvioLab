# Guía para Auditoría Técnica Externa Independiente — Claude Code (`DesvioLab v1.0.0-ag1`)

**Propósito:** Permitir a **Claude Code** realizar una auditoría técnica externa e independiente (`ADR-08`) sobre los cambios realizados por **Antigravity** para resolver los hallazgos `AG-H001..AG-H024`, verificando y cuestionando cada afirmación directamente contra el código, los historiales de Git y las ejecuciones locales.

> [!NOTE]
> Este documento describe hechos observables del repositorio sin inducir veredicto. Se listan explícitamente las desviaciones residuales, artefactos históricos preservados sin regenerar, mediciones en Windows con matices (`PrivateBytes` vs `WorkingSet`) y dependencias externas no ejecutadas.

---

## 1. Identificación de Versiones y Alcance Auditado

- **Versión inicial auditada (línea base):** commit `da06e4a526271f4cf0b0ff69b746b9fc35b5b4f4` (`da06e4a`, `v1.0.0-rc.4` en `main`), con diseño visual congelado bajo etiqueta local `baseline/visual-dl16r-da06e4a` (`ADR-07`).
- **Rama de trabajo local:** `desviolab_audit_fix_program` *(sin `push`, sin `merge` a `main`, sin despliegues).*
- **Último commit de código, pruebas y documentación:** `decbfeb` (`AG-AUD-INT`).
- **Versión candidata final:** etiqueta local anotada **`v1.0.0-ag1`** (commit `AG-CIERRE` inmediatamente posterior a `decbfeb`, añadiendo únicamente `AUDITORIA_CIERRE_ANTIGRAVITY/` y este documento `AUDITORIA_EXTERNA_CLAUDE.md`).

### Commits realizados desde `da06e4a` hasta `decbfeb`
| Commit | Identificador | Alcance resumido |
|---|---|---|
| `9f0bd86` | `AG-DEV-01` | Seguridad LLM (`AG-H001`), presupuesto (`AG-H002`), batch fuera de `RLock` (`AG-H003`), idempotencia (`AG-H007`), XFF/proxy (`AG-H008`), límites RAM/cuotas (`AG-H009`), locks en caché/logs (`AG-H010`), privacidad/redacción (`AG-H011`), bordes (`AG-H019`, `AG-H021`) |
| `c062a9c` | `AG-DEV-02` | Escalamiento `< 10 km` (`AG-H004`), retry `401` en `simular()` (`AG-H005`), aislamiento futuro Sala IA/campana (`AG-H006`), resincronización ciclo `k` (`AG-H012`), mapa `km 118` + `encodeURIComponent` (`AG-H018`) |
| `cf8b2ff` | `AG-DEV-03` | RK4/bisección `tau_termico_h > 0` (`AG-H013`), `_CANDADO_RECORTES` (`AG-H010`), guarda `Q < Q_min,D` (`AG-H017`), `stats.py`/`experiments.py` (`AG-H020`), endurecimiento de 6 frentes de pruebas (`AG-H014`) |
| `21fb97e` | `AG-DEV-04` | Workflows `.github/workflows/{ci,pages}.yml` (`AG-H015`), `vitest ^5.1.2` (`AG-H016`), versión `1.0.0`/script `regenerar_todo.sh` (`AG-H019`), sincronización documental y gobernanza (`AG-H022`, `AG-H023`, `AG-H024`) |
| `decbfeb` | `AG-AUD-INT` | Corrección de fuga de KPIs/`Ver seguimiento` tras `401` en `Sala.tsx` (`AG-H006`), cableado `DESVIOLAB_MAX_SIMULACIONES` en `sim_core/api.py`, alineación de `.env.example`, `CLAUDE.md`, `VALIDATION_MATRIX.md` y `PROJECT_STATE.md` |

Para inspeccionar el diff completo de código y documentación excluyendo el paquete de cierre:
```bash
git diff da06e4a..decbfeb --stat
git diff da06e4a..decbfeb
```
Son **56 archivos** modificados (`+1,749 / -897` líneas).

---

## 2. Resumen de Correcciones frente a Hallazgos Originales (`AG-H001..AG-H024`)

La matriz completa con archivos, commits, pruebas y riesgos residuales reside en [`AUDITORIA_CIERRE_ANTIGRAVITY/MATRIZ_CIERRE_HALLAZGOS.csv`](AUDITORIA_CIERRE_ANTIGRAVITY/MATRIZ_CIERRE_HALLAZGOS.csv). Puntos clave para cuestionamiento independiente:

- **Hallazgos `HIGH` (`AG-H001..AG-H006`):**
  1. `AG-H001`: `sim_core/agent_llm.py` ya no llama `cargar_env()` al importarse y exige `exigir_salida_permitida` + `llm_permitido()`. *Punto a verificar:* `sim_core/asistente.py:llamar_chat_openai_compatible` valida `exigir_salida_permitida` pero delega `chat_permitido()` a `AsistenteSala.responder()`.
  2. `AG-H002`: `agent_llm._entero` rechaza `< 0`; `PresupuestoLLM` rechaza negativos/booleanos con `ValueError`.
  3. `AG-H003`: `obtener_experimento` y `obtener_confianza` liberan `self.candado` antes de E/S o cálculo, serializando por producto con `_candado_lote` y cobrando `10` fichas si falta caché/disco (`CLAUDE.md §6` actualizado de `50/10` a `10`).
  4. `AG-H004`: `api._normalizar_respuesta` fija `aceptada=True` si cercanía `< 10 km` antes de Pamplona; `Sala.tsx` oculta «Rechazar».
  5. `AG-H005`: `web/frontend/src/api/datos.ts:simular()` olvida sesión en `401` y reintenta una vez. *Riesgo menor:* `.catch(() => null)` en `sesionSala` si crear sesión da `429`.
  6. `AG-H006`: `App.tsx` filtra eventos futuros y `escalamiento` de campana; `asistente._eventos_visibles` filtra efectos post-decisión co-instantáneos; `Sala.tsx` (corregido en `decbfeb`) usa `cicloPendiente` independiente de `sesion.iniciada` para mantener `<Reporte>` oculto también cuando ocurre `401`.
- **Hallazgos `MEDIUM` (`AG-H007..AG-H016`):**
  - `AG-H007` (campo `declaradas` en `SesionInteractiva`), `AG-H008` (mitigado local, depende de `B-08`), `AG-H009` (cuotas Render + `ContadorChatClienteDia` + `max_simulaciones_entorno`), `AG-H010` (`OrderedDict` + locks + `_CANDADO_RECORTES`), `AG-H011` (`redactar` PII/`user:pass@`/`key=` + envío LLM redactado + purga `PID+uuid4`), `AG-H012` (reset ciclo `k`), `AG-H013` (RK4/bisección `tau_termico_h > 0`), `AG-H014` (6 pruebas endurecidas), `AG-H015` (workflows CI/Pages pendientes de Actions `B-08`), `AG-H016` (`vitest ^5.1.2`, `0` vulns `npm audit`).
- **Hallazgos `LOW` e informativos (`AG-H017..AG-H024`):**
  - `AG-H017` (`Q < Q_min,D` estricto salvo `cruce_rechazo_q`), `AG-H018` (`MapaCorredor km 118` + `encodeURIComponent`), `AG-H019` (versión `1.0.0`, `regenerar_todo.sh`, logging 500, CORS proxy, `mapa_saneamiento`), `AG-H020` (`stats.py`/`experiments.py`), `AG-H021` (6 bordes menores), `AG-H022` (docs alineados), `AG-H023` (bloqueos externos), `AG-H024` (conformes sin defecto).

---

## 3. Verificación Directa Recomendada para Claude Code

1. **Integridad del diseño visual congelado (`DL-16R`) y evidencia histórica:**
   ```bash
   git diff da06e4a..HEAD -- web/frontend/src/styles web/frontend/src/assets/fuentes web/frontend/index.html web/frontend/e2e/reportes/capturas_dl_final docs/04_resultados_articulo auditoria/final
   ```
   *Criterio:* salida vacía (cero cambios en CSS, fuentes, `index.html`, capturas históricas ni resultados/auditoría previos).
2. **Suite completa, cobertura, malla ampliada e independientes:**
   ```bash
   ruff check . && ruff format --check .
   python -m pytest --cov=sim_core --cov-report=term-missing
   DESVIOLAB_CONVERGENCIA_COMPLETA=1 python -m pytest tests/test_convergencia_ampliada.py -v
   python -m pytest AUDITORIA_CIERRE_ANTIGRAVITY/pruebas_independientes/ -v
   ```
3. **Preservación matemática base vs `AG-H013`:**
   ```bash
   python scripts/huella_regresion.py --ampliada   # Esperado: 366bfa29cd2fa18d55f1b6d5b83ff55c50a4195d86eba2f4f482e0510b3c1e26 (375 casos)
   python scripts/huella_regresion.py              # Esperado: f086e2bf... (261/269 idénticos a da06e4a; 8 *-D4-E1/E3-ext cambiados)
   python scripts/comparar_resultados.py --salida /tmp/verificacion_claude
   ```
4. **Frontend, dependencias y E2E aislado:**
   ```bash
   npm --prefix web run typecheck && npm --prefix web run lint && npm --prefix web test
   npm --prefix web run build -- --base=/DesvioLab/ && npm --prefix web run build
   npm --prefix web/frontend audit --json
   DESVIOLAB_E2E_OUT=/tmp/e2e_claude node web/frontend/e2e/s01_s07_sala.mjs
   ```

---

## 4. Riesgos Residuales, Matices y Cuestionamientos Abiertos

Claude Code debe auditar críticamente estos puntos abiertos:
1. **`docs/04_resultados_articulo/datos/sensibilidad_extensiones.csv` sin regenerar:** Conserva los valores previos a `AG-H013` en las 16 filas de `inercia_termica` (`max_delta_abs = 0.000500 pp`, `AUDITORIA_CIERRE_ANTIGRAVITY/evidencias/delta_inercia_termica.txt`) para no sobreescribir `docs/04_resultados_articulo/` ni `auditoria/final/manifiesto_resultados.json`. Verificar si se mantiene así hasta la fase de publicación o si se autoriza regeneración científica posterior.
2. **Memoria Windows vs Linux Render Free (`AG-H009`):** En `evidencias/memoria_rss_final.txt` (`100×2 + 199 LRU + 4 exp/conf`), `WorkingSet` sin `tracemalloc` fue `247.92 MB` (`< 350 MB`), pero `PrivateBytes` marcó `919.95 MB`. Queda pendiente verificar el consumo cgroup real en Linux/Render (`B-08`) y decidir sobre la no atomicidad de `verificar()`/`registrar()` en `ContadorChatClienteDia` ante ráfagas paralelas desde una misma IP.
3. **Roce visual en `390 px` (`AG-H018`):** En `seguimiento_390_claro.png`, el distintivo `Bloqueo vial · c = 0` (`km 118`) tiene `0 px²` de colisión con etiquetas urbanas, pero su extremo derecho queda próximo/parcialmente detrás del botón `+` de `.mapa-zoom`.
4. **`pip-audit` no re-ejecutado en `.venv`:** `pip_audit` no está instalado en el entorno local actual; `requirements.lock` no sufrió modificaciones desde `da06e4a` (donde `pip-audit` reportó `0` vulnerabilidades en 50 paquetes). Evaluar ejecución fresca en Linux/CI (`B-08`).
5. **Revisión interna previa (`revision_interna_antigravity.md`):** Ejecutada por Antigravity en dos subagentes separados; **no** tiene carácter de auditoría independiente externa.

---

## 5. Criterios de Aceptación y Dependencias Externas (`B-01..B-08`)

- **Criterios de aprobación técnica local (alcance de esta auditoría externa):**
  - Cero regresiones respecto a `da06e4a` en caso base (`huella --ampliada == 366bfa29...`) y en diseño visual congelado `DL-16R`.
  - Confirmación independiente de cierre para `AG-H001..AG-H006` y coherencia de `AG-H007..AG-H022`.
  - Suites Python (`pytest`), convergencia (`51/51`), frontend (`typecheck`, `lint`, `Vitest 71/71`, builds), `npm audit` (`0`) y E2E (`25/25`) reproducibles en verde sin red externa.
- **Dependencias externas excluidas (ver [`AUDITORIA_CIERRE_ANTIGRAVITY/DEPENDENCIAS_EXTERNAS.md`](AUDITORIA_CIERRE_ANTIGRAVITY/DEPENDENCIAS_EXTERNAS.md)):**
  - `B-01` Vensim PLE y MATLAB/Simulink; `B-02` PRISMA en Scopus/WoS con doble revisor humano; `B-03` calibración LLM pagada `T-52`; `B-04` estudios piloto con aval ético; `B-05` licencia del proyecto; `B-06`/`B-08` autorización de `push`, GitHub Actions y verificación en vivo de Render + Cloudflare; `B-07` auditorías externas (**Claude Code** técnica y **Gemini** científica).
