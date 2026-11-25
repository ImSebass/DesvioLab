# Resoluciones del lote 2b · 2026-11-25

Registro de cómo se atendió cada hallazgo de la verificación del lote 2b. **Los reportes no se editan** (CLAUDE.md §9.2, regla 1):

- Codex: [`2026-11-25_verificacion_codex_lote2b.md`](2026-11-25_verificacion_codex_lote2b.md)
- Antigravity: [`../../web/frontend/e2e/reportes/2026-11-25_lote2b_E2E.md`](../../web/frontend/e2e/reportes/2026-11-25_lote2b_E2E.md) (3/3 PASA)

Ambos se confirmaron sin cambios en `990ec41` («revision: lote 2b»). Las solicitudes 11 y 12 de `docs/TABLERO.md` §5 quedaron hechas en `4f042c3`.

**Nota sobre la numeración.** El nombre «FIX12» ya lo llevaba la rama `fix12-resoluciones-lote2` (commit `04963d6`, integración `a72cf84`), que registró las resoluciones del lote 2. La corrección del LMM pedida para el lote 2b se llama también FIX12, como en la solicitud del equipo, pero sus ramas tienen otro nombre: `fix12-lmm-ajuste-valido` y `fix12b-lmm-analitico`. Los hashes de la tabla identifican cada corrección sin ambigüedad.

## Hallazgos de Codex

| Reporte | Hallazgo | Commit de la corrección / integración | Nota |
|---|---|---|---|
| Codex lote 2b | FIX03.1 · T-10 · LMM con varianza residual nula o sin convergencia (**alta**, NO CORREGIDO) | FIX12: `d3177af` / `17701e2`; parte 2: `28c5909` / `7b30909` | En la ruta de statsmodels, p = `null` con motivo si el ajuste no converge, si la varianza residual o la de réplica son 0 con la resolución publicada (6 decimales) o si statsmodels avisa de Hessiana no definida positiva (ajuste singular). En los diseños aditivos de Codex, statsmodels no da un 0 exacto, sino un valor que se publica como 0,0; por eso la comparación usa el redondeo publicado. La parte 2 aplica la regla de varianza de réplica 0 al estimador analítico, que ya cubría la varianza residual nula (FIX03). Pruebas: `test_lmm_residuo_nulo_en_statsmodels_no_da_p` (los dos contraejemplos), `test_lmm_sin_convergencia_no_da_p` (el ajuste falso de Codex), `test_lmm_varianza_de_replica_nula_no_da_p`, `test_lmm_ajuste_singular_no_da_p`, `test_lmm_ajuste_valido_si_publica_p` y `test_lmm_analitico_varianza_de_replica_nula_no_da_p`. **Efecto en los datos publicados** (visible en la regeneración de T-36): las 16 filas de `lmm_valor_recuperado.csv` de D0, D1, D2 y D4, con empate exacto entre estrategias y p = 0 o 1 degenerados, pasan a p = `null`; las 4 filas de D3 no cambian. CLAUDE.md §7 y §11. T-10 se verifica en el lote 3. |
| Codex lote 2b | FIX06 · T-06 · caché compartida por dos clientes inyectados (**media**, CORREGIDO CON PROBLEMAS NUEVOS) | FIX13: `37c1d88` / `3354330` | La clave de caché es `(cliente, identidad, modelo, hash)`. La identidad es el endpoint del cliente HTTP o el `cliente_id` explícito de un cliente inyectado. Un cliente inyectado sin `cliente_id` no lee ni escribe la caché: no se usa `id()`, porque Python puede reutilizarlo tras liberar la función. Cada línea del log añade `cliente_id`. Pruebas: `test_cache_no_mezcla_dos_clientes_inyectados` (A, B y B con otro modelo, el contraejemplo de Codex: ya no hay aciertos de caché y B recibe su propia acción) y `test_cache_separa_clientes_inyectados_por_cliente_id`. Se añadió `cliente_id` a las pruebas que esperaban aciertos de caché de un cliente inyectado (`test_log_registra_cliente`, `test_cache_no_mezcla_clientes`, `test_agente_llm_cache_reintento_y_fallback_sustituto`). Sin efecto en los resultados: las réplicas usan el sustituto y la calibración no usa la caché. T-06 se verifica en el lote 3. |
| Codex lote 2b | FIX06 · T-18 · `docs/calibracion_agente.md:26` afirma más de lo que el log acredita | FIX13: `37c1d88` / `3354330` | El párrafo distingue ahora `cliente` (categoría del productor) y `cliente_id` (cuál fue), y aclara que un inyectado sin identidad nunca recibe respuestas de la caché. CLAUDE.md §6 dice lo mismo. |
| Codex lote 2b | FIX02, FIX03.1 (Wilcoxon, Friedman, LMM sin réplicas), FIX03.2, FIX04, FIX05, FIX07, FIX08, FIX09, FIX10, FIX11 (CORREGIDO) | — | Sin acciones. Las tareas T-02, T-03, T-12, T-11, T-17, T-35 y T-01 (F-01) pasan a «[x] revisada y E2E PASA» en `docs/TABLERO.md`, igual que T-07, t34b y T-05 (aprobadas en el lote 2). T-10 y T-06 quedan pendientes de la verificación del lote 3. |

## Hallazgos de Antigravity

| Reporte | Hallazgo | Commit de la corrección / integración | Nota |
|---|---|---|---|
| E2E lote 2b | F-01, F-12 y F-05: 3/3 PASA, sin fallos | `4f042c3` | Solicitudes 11 (favicon) y 12 (404 con mensaje de la API) marcadas como hechas en `docs/TABLERO.md` §5. |
| E2E lote 2 (F-07, paso 3) | Observación: la Sala no envía sola la decisión del supervisor por cercanía a Pamplona (< 10 km); lo hace al pulsar o al vencer el reloj | Tarea nueva en el backlog (baja prioridad) | Registrada como T-39 en `auditoria/BACKLOG_MEJORAS.md` (paso 5 del lote 2b). |
