# Resoluciones de la auditoría interna de rc.3

Informe: `auditoria_interna_rc3.md` (no se edita). Cada corrección tiene su prueba. Estados: **Corregido**, **Mitigado** (riesgo residual documentado), **Pendiente del despliegue** (no se puede comprobar sin desplegar, y desplegar no está autorizado).

| Hallazgo | Estado | Qué se hizo | Prueba |
|---|---|---|---|
| RC3-01 (alto) | **Corregido** | El servidor ya no rechaza un instante que no cuadra con su reloj: registra el retardo que midió (`r_srv`) cuando el declarado difiere en más que la tolerancia. Un participante honesto cuyo reloj de la Sala arrancó en otro momento nunca recibe un 422; el instante registrado es el del servidor. | `test_reloj_de_la_sala_arrancado_despues_no_da_422`, `test_instante_futuro_lo_sustituye_…`, `test_instante_retroactivo_lo_sustituye_…`; E2E S-22 |
| RC3-02 (medio) | **Mitigado** | Volver a cargar el lote con la misma sesión sigue reiniciando el reloj del ciclo 0, porque es la forma legítima de empezar de nuevo y descarta todas las decisiones de la sesión. El reinicio queda en el registro del servidor y se declara como riesgo residual en `CLAUDE.md` §6 y `BLOCKERS.md`. Para estudios con participantes, el moderador debe vigilarlo (protocolo HITL). | Revisión de código (`ejecutar_simulacion`) |
| RC3-03 (medio) | **Corregido** | Con `r_srv ≥ 2` h el supervisor actúa siempre en `t_alerta_h + 2`, sin importar lo que declare el cliente. | `test_plazo_vencido_fija_las_2_h_aunque_declare_mas` |
| RC3-04 (medio) | **Corregido** | `render.yaml` ya no activa `DESVIOLAB_CABECERA_IP_CLIENTE`: solo `X-Forwarded-For` con un salto. La frase de `BLOCKERS.md` se corrigió: una cabecera fijable por el cliente sería menos restrictiva, no más. | `tests/test_ip_cliente.py` |
| RC3-05 (bajo) | **Corregido** | El bloqueo lleva un token propio; un bloqueo vencido se retira con un `rename` atómico a un nombre único, así que solo un proceso lo retira; al salir, solo se borra el bloqueo propio. | `test_no_borra_un_bloqueo_ajeno`, `test_bloqueo_abandonado_se_recupera`, `test_procesos_concurrentes_no_superan_el_limite` |
| RC3-06 (bajo) | **Corregido** | El contador diario se reserva fuera del candado del proceso. El cupo diario no se devuelve si el proveedor falla (opción conservadora, documentada en el código y en `CLAUDE.md` §6); el de la sesión sí. | `tests/test_contador_diario.py`, `tests/test_asistente.py` |
| RC3-07 (bajo) | **Corregido** | Los mojones del kilometraje se derivan de `L_KM`. El redondeo de `describirEscenario` no actúa con los escenarios actuales (capacidades 60 % y 30 %, enteras); los textos están fijados por Vitest. | Vitest, `test_fixtures_web.py` |
| RC3-08 (bajo) | **Corregido** | El modo `cliente` se ignora, con una advertencia en el registro, si `DESVIOLAB_CONFIAR_PROXY=1`. | `test_modo_cliente_no_se_admite_detras_de_un_proxy` |
| RC3-09 (informativo) | **Corregido** | La prueba de la cadena de ciclos en modo servidor ya no puede omitirse (`assert` en lugar de `skip`) y comprueba el retardo de cada ciclo; el escenario de RC3-01 tiene su prueba. | `test_ciclo_siguiente_se_mide_desde_la_respuesta_anterior` |

## Sospechas

| Sospecha | Resolución |
|---|---|
| 1. Proxy en 100.64.0.0/10 | **Corregido:** el espacio compartido (RFC 6598) cuenta como red interna (`test_proxy_en_el_espacio_compartido_rfc6598`). |
| 2. `FORWARDED_ALLOW_IPS` en Render | **Pendiente del despliegue.** El arranque de `render.yaml` (`uvicorn sim_core.api:app --host 0.0.0.0 --port $PORT`) no pasa `--forwarded-allow-ips`, así que Uvicorn solo aplica las cabeceras del proxy si la conexión viene de 127.0.0.1 o si el entorno define `FORWARDED_ALLOW_IPS`. Si Render la definiera, `request.client` ya sería la IP reescrita y no privada, y las cabeceras se ignorarían (identidad = esa IP). No se puede comprobar sin desplegar. Queda en `HANDOFF.md`. |
| 3. Orden de `X-Forwarded-For` en Render | **Pendiente del despliegue.** Si la entrada que añade el proxy más externo fuera la de Cloudflare, los clientes compartirían cubeta por nodo de borde (más restrictivo, no suplantable). Se ajusta con `DESVIOLAB_PROXIES_DE_CONFIANZA`. |
| 4. Entrega marcada tras la llamada al LLM | **Sin efecto tras RC3-01:** el desfase (≤ 15 s) ya no produce un 422. El retardo registrado es el medido por el servidor desde que entregó el ciclo. |
