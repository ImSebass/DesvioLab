# Evaluación Final de Ciberseguridad, LLM, Privacidad y Sesiones — DesvíoLab

**Fecha:** 2026-12-10  
**Versión evaluada:** rama `desviolab_audit_fix_program`, commit funcional `decbfeb` (cierra `AG-DEV-01`, `AG-DEV-02` y `AG-AUD-INT`)

---

## 1. Controles Corregidos y Verificados

### 1.1 Aislamiento de LLM y Control Presupuestario (`AG-H001`, `AG-H002`)
- **Barrera `DESVIOLAB_PERMITIR_LLM` y carga diferida de `.env` (`AG-H001`):** `sim_core/agent_llm.py` ya no ejecuta `cargar_env()` al importarse (se difiere a `api.py` fuera de pruebas y al CLI `scripts/calibrar_agente_llm.py`). Tanto `recomendar_llm()` como `_llamar_api_openai_compatible()` exigen `exigir_salida_permitida(...)` y `llm_permitido()`, devolviendo intentos vacíos y degradando a `recomendar_sustituto()` si `DESVIOLAB_PERMITIR_LLM != "1"`. Verificado en `tests/test_aislamiento_entorno.py` y `pruebas_independientes/test_ind_security_hitl.py` (`0` llamadas HTTP con clave ficticia y `DESVIOLAB_PERMITIR_LLM="0"` sin `DESVIOLAB_ENTORNO=pruebas`).
- **Rechazo de tokens negativos (`AG-H002`):** `agent_llm._entero()` exige `isinstance(valor, int) and not isinstance(valor, bool) and valor >= 0`, y `tokens_facturables()` retorna `(None, None)` si algún campo presente es inválido/negativo o si `total < prompt`. `PresupuestoLLM.costo()` y `liquidar()` lanzan `ValueError` ante negativos o booleanos antes de modificar el estado. Verificado en `tests/test_presupuesto_privacidad.py` y `test_ind_security_hitl.py`.

### 1.2 Concurrencia, Candados e Idempotencia en API (`AG-H003`, `AG-H007`, `AG-H010`, `AG-H019`, `AG-H021`)
- **Desbloqueo de `RLock` en rutas batch (`AG-H003`):** `GestorSimulacionAPI.obtener_experimento()` y `obtener_confianza()` (`sim_core/api.py`) liberan `self.candado` antes de leer JSON de disco o calcular bajo demanda, serializando el cálculo por `(tipo, producto)` mediante `_candado_lote()` bajo `self._simulaciones` (`BoundedSemaphore`). `costo_solicitud` cobra `10` fichas cuando falta caché y disco preexportado. Verificado multihilo en `tests/test_sesiones_api.py` (`< 50 ms` para `/api/salud` y `/api/corridas` paralelos) y `test_ind_security_hitl.py`.
- **Concurrencia de parámetros (`DESVIOLAB_MAX_SIMULACIONES`):** `create_app()` ahora lee `max_simulaciones_entorno()` (rango `1..64`, defecto `2`), cubierto por `test_max_simulaciones_entorno_lee_y_acota`.
- **Idempotencia tras acotación temporal o escalamiento (`AG-H007`):** `SesionInteractiva` (`sim_core/sesiones.py`) almacena las entradas originales declaradas (`declaradas`) junto a las decisiones normalizadas. `aplicar_decision()` compara reintentos contra ambas representaciones antes de rechazar o avanzar de ciclo. Verificado en `tests/test_reloj_decisiones.py` y `test_ind_decision_edge_cases.py`.
- **Caché y logs bajo candado (`AG-H010`):** `_CACHE_MEMORIA` en `agent_llm.py` es `OrderedDict` acotado a `MAX_ENTRADAS_CACHE = 1000` bajo `_CANDADO_CACHE`; la escritura y purga diaria UTC de logs operan bajo `_CANDADO_LOGS` → `_CANDADO_PURGA`.
- **Validaciones de borde (`AG-H019`, `AG-H021`):** `Content-Length` valida `largo.isascii() and largo.isdigit()`, se consulta `sesion.corridas` antes del LRU global, `EstadoAgente` acota magnitudes físicas, `semilla` se acota a 64 bits y `manejar_error_interno` registra excepciones 500 con `_log.exception(...)`.

### 1.3 Privacidad y Redacción (`AG-H011`, `AG-H021`)
- `privacidad.redactar()` censura credenciales en URL (`://usuario:clave@`), `key=` en inicio de cadena o tras espacios, correos electrónicos y teléfonos, además de `sk-`, `AIza` y `Bearer`.
- `AsistenteSala.responder()` redacta la pregunta antes de enviarla al proveedor externo; `agent_llm` redacta la justificación persistida.
- `privacidad.purgar_jsonl()` utiliza `_CANDADO_PURGA` y archivo temporal único con `PID + uuid4` para evitar condiciones de carrera; `_sal_activa()` hace `.strip()` antes de exigir `>= 16` caracteres. Verificado en `tests/test_presupuesto_privacidad.py` y `test_ind_security_hitl.py`.

### 1.4 Aislamiento HITL y Sala IA (`AG-H004`, `AG-H006`)
- **`AG-H004`:** En escalamiento por cercanía `< 10 km` a Pamplona, `api._normalizar_respuesta` fija `aceptada = True` junto a `actor="supervisor"`.
- **`AG-H006`:** En backend (`asistente._eventos_visibles`), con ciclo pendiente sin desvío ni rechazo previo (`delta == 0 and phi == 0`), se ocultan eventos post-decisión co-instantáneos (`llegada_pamplona`, `rechazo`, `escalamiento`). En frontend, `App.tsx` filtra la campana global y `Sala.tsx` mantiene ocultos los KPIs finales y deshabilitado `Ver seguimiento` mientras exista ciclo pendiente incluso tras expirar la sesión por `HTTP 401` (`decbfeb`).

---

## 2. Riesgos Residuales y Controles Mitigados en Entorno Local

| Riesgo | Mitigación implementada | Motivo por el que permanece como riesgo residual |
|---|---|---|
| **`AG-H008` (`cf-connecting-ip` y `--no-proxy-headers`)** | `cliente_de_solicitud()` solo lee cabeceras cuando `DESVIOLAB_CONFIAR_PROXY=1` y el par es privado/loopback/RFC 6598 (`100.64.0.0/10`), leyendo `XFF` desde la derecha sin fallback izquierdo (`test_ip_cliente.py == "10.0.0.2"`). | La imposibilidad de alcanzar `*.onrender.com` saltándose Cloudflare depende de infraestructura remota en vivo (`B-08`, Categoría D). |
| **`AG-H009` (RAM en Render Free 512 MB y disco efímero)** | `render.yaml` reduce a `MAX_SESIONES=100`, `TTL=60 min`, `MAX_CORRIDAS_SESION=2`, `CHAT_MAX_DIA_CLIENTE=60` (`ContadorChatClienteDia` con tests). En Windows bajo carga simulada (`100×2 + 199 LRU + 4 exp/conf`) se midió `WorkingSet_SinTracemalloc_MB = 247.92 MB` (`Peak = 247.92 MB < 350 MB`), pero `PrivateBytes_SinTracemalloc_MB = 919.95 MB` (`evidencias/memoria_rss_final.txt`). | No se midió RSS real en cgroup Linux dentro de Render (`B-08`), y el disco efímero del plan gratuito reinicia `contador_diario` tras cada despliegue (`B-06`). Además, `verificar()` y `registrar()` en `ContadorChatClienteDia` no son atómicos en ráfaga simultánea de una misma IP y solo cuentan tras éxito LLM. |
| **Helper interno `llamar_chat_openai_compatible`** | Exige `exigir_salida_permitida(...)` (`DESVIOLAB_ENTORNO != pruebas`), mientras el chequeo `chat_permitido()` vive en `AsistenteSala.responder()`. | Uso interno por fuera de `AsistenteSala` requiere pasar función explícita; en todos los flujos HTTP/CLI pasa por `AsistenteSala`. |
