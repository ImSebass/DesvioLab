# Informe Técnico Final de Desarrollo y Cierre — DesvíoLab (`v1.0.0-ag1`)

**Fecha:** 2026-12-10  
**Desarrollador principal (`ADR-08`):** Antigravity  
**Versión inicial (auditoría de entrada):** `da06e4a526271f4cf0b0ff69b746b9fc35b5b4f4` (`v1.0.0-rc.4`, etiqueta `baseline/visual-dl16r-da06e4a`)  
**Rama de trabajo:** `desviolab_audit_fix_program`  
**Último commit de código/documentación:** `decbfeb` (`AG-AUD-INT`)  
**Etiqueta candidata local:** `v1.0.0-ag1` (creada tras el commit de cierre `AG-CIERRE`, sin `push` ni `merge` en `main`)

---

## 1. Resumen Arquitectónico de Intervención

El programa se ejecutó íntegramente en cuatro macrofases (`AG-DEV-01`..`AG-DEV-04`) más una fase de corrección interna tras revisión en contextos separados (`AG-AUD-INT`), modificando **56 archivos** (`+1,749 / -897` líneas entre `da06e4a` y `decbfeb`) sin alterar el contrato `1.8.0` ni modificar `docs/04_resultados_articulo/`, `auditoria/final/`, `web/frontend/src/styles/`, `web/frontend/src/assets/fuentes/` ni `web/frontend/e2e/reportes/capturas_dl_final/`.

### Historial de commits de código y documentación (`da06e4a..decbfeb`)
1. `9f0bd86` — **`AG-DEV-01`**: seguridad LLM (`AG-H001`), presupuesto (`AG-H002`), contención `RLock` en rutas batch (`AG-H003`), idempotencia (`AG-H007`), proxy/XFF (`AG-H008`), cuotas RAM/cliente (`AG-H009`), locks de caché y logs (`AG-H010`), privacidad/redacción (`AG-H011`) y bordes API/simulación (`AG-H019`, `AG-H021`).
2. `c062a9c` — **`AG-DEV-02`**: escalamiento `< 10 km` en Pamplona (`AG-H004`), renovación `401` en `simular()` (`AG-H005`), aislamiento de información futura en Sala IA y campana (`AG-H006`), resincronización de ciclo `k` (`AG-H012`) y eliminación de solapamiento sobre Pamplona en `MapaCorredor` + `encodeURIComponent` (`AG-H018`).
3. `cf8b2ff` — **`AG-DEV-03`**: RK4 orden 4 y bisección continua en extensión térmica `tau_termico_h > 0` (`AG-H013`), guarda estricta `Q < Q_min,D` (`AG-H017`), `_CANDADO_RECORTES` (`AG-H010`), limpieza y validación finita en `stats.py`/`experiments.py` (`AG-H020`) y endurecimiento de los 6 frentes de pruebas (`AG-H014`).
4. `21fb97e` — **`AG-DEV-04`**: paridad y compilación `--base=/DesvioLab/` en `ci.yml`, `workflow_run` en `pages.yml` (`AG-H015`), actualización `vitest ^5.1.2` (`0` vulns npm, `AG-H016`), versión `1.0.0` y script portable `regenerar_todo.sh` (`AG-H019`), sincronización documental y gobernanza (`ADR-07`, `ADR-08`, `AG-H022`), documentación de bloqueos (`AG-H023`) y verificaciones conformes (`AG-H024`).
5. `decbfeb` — **`AG-AUD-INT`**: corrección de fuga residual de KPIs/«Ver seguimiento» en `Sala.tsx` al expirar sesión por `401` (`AG-H006`), cableado de `DESVIOLAB_MAX_SIMULACIONES` en `sim_core/api.py`, y alineación de `.env.example`, `CLAUDE.md`, `AGENTS.md`, `VALIDATION_MATRIX.md` y `PROJECT_STATE.md`.

---

## 2. Detalle por Subsistema

### 2.1 Seguridad, LLM, Presupuesto y Privacidad
- Evaluado íntegramente en [`EVALUACION_SEGURIDAD_FINAL.md`](EVALUACION_SEGURIDAD_FINAL.md).
- Eliminado el bypass de `agent_llm.py` (`cargar_env()` diferido; `recomendar_llm()` y `_llamar_api_openai_compatible()` exigen permiso explícito y salida autorizada).
- Rechazo estricto de contadores `usage` negativos o booleanos en `agent_llm.py` y `PresupuestoLLM`.
- Redacción ampliada en `privacidad.py` (`user:pass@`, `key=` inicial/espacio, email, teléfono), redacción previa al envío al LLM en `AsistenteSala.responder()` y purga segura bajo `_CANDADO_PURGA` con temporal `PID + uuid4`.

### 2.2 API HTTP, Concurrencia e Idempotencia
- Rutas batch `/api/experimentos/{p}` y `/api/confianza/{p}` ejecutadas fuera de `RLock` global bajo `_candado_lote` y semáforo `_simulaciones` (`DESVIOLAB_MAX_SIMULACIONES`, rango `1..64`, defecto `2`), bajando latencia paralela de `72.9 s` a `< 50 ms` (`test_ag_h003_experimentos_sin_bloqueo_de_candado_global`).
- `SesionInteractiva` conserva `declaradas` junto a `decisiones`, asegurando HTTP `200` idempotente tras acotación del reloj del servidor o escalamiento (`AG-H007`).
- Contención de abuso por IP en `ContadorChatClienteDia` (`DESVIOLAB_CHAT_MAX_DIA_CLIENTE`) y límites conservadores en `render.yaml` (`MAX_SESIONES=100`, `TTL=60`, `MAX_CORRIDAS_SESION=2`).

### 2.3 Sala IA, HITL y Frontend Congelado (`DL-16R`)
- Evaluado en detalle en [`EVALUACION_FRONTEND_FINAL.md`](EVALUACION_FRONTEND_FINAL.md).
- `32 / 35` archivos visuales/fuentes/HTML idénticos en blob Git a `da06e4a` (`sin_cambios_en_styles_o_fuentes: true`).
- `Sala.tsx` retira «Rechazar» en cercanía `< 10 km`, re-sincroniza el ciclo `k` tras `sesionRenovada` (`S-24`) y mantiene ocultos los KPIs finales y deshabilitado «Ver seguimiento» ante ciclo pendiente incluso si ocurre `HTTP 401` (`S-11b` tras `decbfeb`).
- `App.tsx` filtra eventos futuros y `escalamiento` co-instantáneo de la campana superior (`S-23`).
- `MapaCorredor.tsx` reubica la insignia de incidente en `km 118` con `0 px²` de colisión contra rótulos de ciudades en `390..1920 px`.

### 2.4 Modelo Numérico, Simulación y Estadística
- Evaluado en [`EVALUACION_SIMULACION_FINAL.md`](EVALUACION_SIMULACION_FINAL.md).
- Rama base (`tau_termico_h = 0`): huella ampliada de `375` casos (`366bfa29cd2fa18d55f1b6d5b83ff55c50a4195d86eba2f4f482e0510b3c1e26`) idéntica bit a bit a `da06e4a`.
- Rama extensión térmica (`tau_termico_h > 0`): RK4 evalúa `k(T)` en `t_h`, `t_h + 0.5*h` y `t_h + h`, y `alerta_q_est` bisecta en `k(T(_t))` convergiendo `< 1e-4 h`. Solo los `8` casos `*-D4-E1/E3-ext` de la huella base cambian conforme a la corrección (`261/269` idénticos).
- Guardia estricta `Q < Q_min,D` (`AG-H017`), `RECORTES_ACTIVOS` bajo `_CANDADO_RECORTES` (`AG-H010`), validación finita en `stats.py` y guarda `k < 2` / `>= 2` estrategias en `experiments.py` (`AG-H020`).

### 2.5 Infraestructura y Dependencias
- `.github/workflows/ci.yml` ejecuta `scripts/comparar_resultados.py` y valida compilación con `VITE_API_URL` y `--base=/DesvioLab/`.
- `.github/workflows/pages.yml` pasa a `workflow_run` sobre éxito de `CI` en `main`.
- `npm audit` y `npm audit --omit=dev`: `0` vulnerabilidades totales (`vitest ^5.1.2`). `requirements.lock` se mantuvo intacto (`0` vulns auditadas en `da06e4a`; `pip_audit` no instalado en `.venv`).

---

## 3. Auditoría Interna y Preparación de Auditoría Externa

- Se ejecutó una revisión interna independiente en dos contextos limpios (`research`), documentada en [`evidencias/revision_interna_antigravity.md`](evidencias/revision_interna_antigravity.md). Esta revisión detectó y permitió corregir la fuga en `401` (`Sala.tsx`), el cableado de `DESVIOLAB_MAX_SIMULACIONES` y desfasamientos menores documentales antes de sellar el candidato.
- Se declara expresamente que **ni la revisión interna ni los informes presentes sustituyen a la auditoría externa independiente**: **Claude Code** realizará dicha auditoría siguiendo [`../AUDITORIA_EXTERNA_CLAUDE.md`](../AUDITORIA_EXTERNA_CLAUDE.md), y **Gemini** realizará posteriormente la revisión científica y metodológica sobre los bloqueos externos `B-01..B-08`.
