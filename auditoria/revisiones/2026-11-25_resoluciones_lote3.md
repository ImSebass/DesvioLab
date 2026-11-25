# Resoluciones del lote 3 · 2026-11-25

Registro de cómo se atendió cada hallazgo de la revisión de Codex del lote 3. **El reporte no se edita** (CLAUDE.md §9.2, regla 1): [`2026-11-25_revision_codex_lote3.md`](2026-11-25_revision_codex_lote3.md), confirmado sin cambios en `6c4fa37` («revision: lote 3»).

## Por qué cambian las 4 filas de D3 de `lmm_valor_recuperado.csv` (solicitud del equipo, paso 3)

**Método.** Se creó un worktree temporal en cada commit de integración que toca el modelo o la estadística, se recalculó en cada uno el factorial D3 de los cuatro productos (30 réplicas, semilla base 42, `valor_recuperado_pct`) y se ajustó el LMM de dos formas: con el `stats.py` **de ese commit** y con el `stats.py` **actual** (FIX12, parte 3). Los worktrees se borraron después.

- **Base:** `67602db` («resultados regenerados»), el commit que versiona el CSV publicado. Sus metadatos citan `745da90`, que en el historial posterior a T-04 es `84c081b`. En `67602db` el LMM **reproduce exactamente** las 4 filas D3 del CSV (efectos, p, varianzas), así que la referencia es fiable.
- **Pasos:** `30a4a59` (+T-02), `7d248d0` (+t34b), `4e18e9e` (+T-03), `4c93f9b` (+FIX04) y la punta actual (FIX05, FIX03 y FIX12 incluidos).

**Resultado.** La columna «series que cambian» compara cada paso con el anterior (réplicas de E1/E2/E3 con otro valor).

| Producto D3 | Efecto E2 vs E1 (CSV → actual) | Efecto E3 vs E1 (CSV → actual) | p E3 vs E1 (CSV → actual) | t34b: series que cambian | T-02 | T-03 | FIX04, FIX05 | FIX03/FIX12: diferencia en el LMM |
|---|---|---|---|---|---|---|---|---|
| Fresa | -15.4667 → -15.433 | -2.4569 → -2.4235 | 0.00664725 → 0.00822822 | 30/30/30 | 0 | 0 | 0 | 0 |
| Lechuga | -24.6427 → -24.6275 | -4.059 → -4.0452 | 0.00354888 → 0.00364772 | 30/30/30 | 0 | 0 | 0 | 0 |
| Res | -17.9911 → -17.9614 | -2.8963 → -2.8678 | 0.00505659 → 0.00578303 | 30/30/30 | 0 | 0 | 0 | 0 |
| Pollo | -12.2663 → -12.2286 | -2.2325 → -2.1854 | 0.00512723 → 0.007613 | 30/30/30 | 0 | 0 | 0 | 0 |

- **t34b (modelo) explica el 100 % del cambio.** El muestreo de `k_ref` y `Ea` (±10 %, CLAUDE.md §5) cambia la calidad de todas las corridas, y con ella el valor recuperado de las 30 réplicas de las tres estrategias. Los efectos de E2 y E3 frente a E1 se mueven menos de 0,05 puntos y el p de E3 frente a E1 sube algo (de 0,0035–0,0066 a 0,0036–0,0082); **las conclusiones no cambian**: E2 y E3 recuperan significativamente menos que E1 en D3 (p < 0,01) y E3 queda mucho más cerca de E1 que E2.
- **T-02: 0.** El factorial ya usaba la semilla `42 + r`; T-02 solo corrigió la corrida ilustrativa r007 de la API y la web.
- **T-03 y FIX04: 0 en D3.** Las 120 corridas E3 de D3 dan exactamente el mismo valor recuperado. La re-consulta de T-03 solo abre una nueva decisión cuando continuar ya no tiene valor y desviar sí; en el factorial D3 (fresa, lechuga, res y pollo, semillas 42–71) no se da ese caso. El cambio de T-03 se ve en casos como el de la solicitud 10 (Q0 baja y bloqueo largo), fuera del factorial.
- **Estadística (FIX03, FIX12): 0 en D3.** En cada paso, el `stats.py` de ese commit y el actual dan las mismas cifras sobre las mismas series, como observó Codex en `a72cf84` frente a `f1f1f8b`. FIX12 solo afecta a las 16 filas degeneradas de D0, D1, D2 y D4 (p = `null`).

**Ninguna parte del cambio queda sin explicar.** La afirmación de CLAUDE.md §7 se corrigió para precisar la referencia: las filas D3 son iguales con y sin FIX12 sobre las mismas series y cambian respecto del CSV publicado por t34b.

## Hallazgos de Codex

| Reporte | Hallazgo | Commit de la corrección / integración | Nota |
|---|---|---|---|
