# Resoluciones del lote 5 (Codex), hallazgos de código — 2026-12-08

Complementa `2026-11-26_resoluciones_lote5.md`, que resolvió los hallazgos de redacción (I8–I10, M4–M7) en
T-53 y B1 e I2 en T-55. Este archivo cubre los hallazgos de código que quedaban abiertos (limitación L12),
resueltos en el programa de consolidación v1 (rama `chore/desviolab-v1-consolidacion`, sin push).
El reporte de Codex (`2026-11-26_revision_codex_lote5.md`) **no se edita** (CLAUDE.md §9.2 regla 1).

Verificación de todo el lote: `python -m pytest` → 533 aprobadas, 9 omitidas y 5 xfail; `ruff check` y
`ruff format --check` limpios; `npm test` (27), `npm run lint`, `npm run typecheck` y `npm run build` en
verde. **Pendiente:** la verificación de Codex de estas correcciones (punto de control) y el E2E S-01..S-07
de Antigravity (solicitud 15 del tablero: el script E2E debe crear la sesión).

| Reporte | Hallazgo | Commit | Nota |
|---|---|---|---|
| Codex lote 5 | B2: la reserva de presupuesto no limitaba la salida real y el reintento ocurría sin reservar | `c2b4719` | `sim_core/presupuesto.py`: se reserva el peor caso **antes de cada intento** y, sin uso informado, se cobra la reserva completa. La solicitud lleva `max_completion_tokens`/`max_tokens` = `DESVIOLAB_LLM_MAX_TOKENS`. La cota solo se considera efectiva en `api.openai.com`; con otro host el script sale con código 6 sin llamar. Prueba: `test_reserva_impide_enviar_si_el_peor_caso_no_cabe`, `test_script_bloquea_proveedor_sin_cota`. |
| Codex lote 5 | I1: recomendación hasta 1 µs futura y `run_id` en el contexto | `cd53efc` | Filtro `t_h ≤ t + 1e-9` y lote identificado con `lote-<sha256[:10]>`. Prueba en `tests/test_asistente.py` con fresa/r000 a 0,1000425 h. |
| Codex lote 5 | I3: una respuesta HTTP con forma inesperada (lista) no devolvía el cupo | `cd53efc` | Validación de la estructura de la respuesta, `AttributeError` y `BaseException` devuelven el cupo (la segunda se relanza). |
| Codex lote 5 | I4: texto de error con credenciales fuera de una URL | `c2b4719`, `cd53efc` | `sim_core/privacidad.redactar` en todo texto que se registra o se devuelve (agente, asistente, script). Prueba: `test_error_con_credencial_se_redacta_en_el_log`, `test_redactar_formas_habituales`. |
| Codex lote 5 | I5: repetir una decisión con `accion_recomendada = null` no era idempotente | `ae4adb2` | `GestorSimulacionAPI._misma_decision` compara antes de inferir. Prueba: `test_i5_reintento_con_recomendacion_nula_es_idempotente` (pollo/D3/r001). |
| Codex lote 5 | I6: comprobación y escritura del resumen de calibración separadas | `c2b4719` | Reserva exclusiva del destino (`.lock` con `O_EXCL`) y publicación con `os.link` (falla si ya existe). Prueba: `test_script_reserva_exclusiva_del_destino`. |
| Codex lote 5 | I7: la Sala contaba solo `completion_tokens` (sin razonamiento) y el uso no era por llamada | `c2b4719`, `cd53efc` | `agent_llm.tokens_facturables` (`total − prompt`) en el agente y en la Sala; uso por llamada en almacenamiento por hilo. Prueba: `test_cliente_http_envia_limite_y_cuenta_uso_por_llamada`. |
| Codex lote 5 | I11: al reabrirse la vía se combinaba una observación nueva con el reporte antiguo | `cd53efc` | Con `c ≥ 1` tras un cierre reportado (y sin falla de frío) el reporte se relee en `t + 1e-5`. Prueba en `tests/test_asistente.py` con fresa/D3/r001. |
| Codex lote 5 | M1: sin aviso cuando el recorte era local | `cd53efc` | `AVISO_RECORTE` también en el recorte local a 1 500 caracteres. |
| Codex lote 5 | M2: la expulsión LRU de 10 000 identificadores devolvía el cupo | `ae4adb2` (mitigado por diseño) | Desde DL-04 la Sala solo acepta `sesion_id` emitidos por el servidor y vivos (máximo 200 activas, 20 por cliente, TTL de 120 min). Un identificador expulsado del contador corresponde a una sesión que ya no existe y recibe 401, así que no recupera cupo. Además hay un tope global diario (`DESVIOLAB_CHAT_MAX_DIA`, 300). |
| Codex lote 5 | M3: la entrada de T-50 decía «todas las celdas» y cambian 58/60 | — (solo documentación) | La cifra correcta es **58 de 60** celdas, como indica Codex (fresa/D3/E2 y fresa/D3/E3 conservan sus valores fijos). La entrada histórica de `CLAUDE.md` §11 no se reescribe; la corrección queda aquí. |
| Codex lote 5 | M8: la prueba del ciclo pendiente escribía en `logs/sala/` | `c2b4719` | `tests/conftest.py` redirige los registros por defecto del agente y de la Sala a un directorio temporal en cada prueba. |
