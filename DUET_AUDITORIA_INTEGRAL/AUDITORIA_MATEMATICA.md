# Auditoría matemática y fin inteligente de corridas

## 1. Motor

- **Integración:** RK4 con bisección de eventos (`sim_core/integrator.py`). CL-04 limita `dt_h ≤ 1 h` en la entrada porque con `τ_u = τ_W = 1 h` un paso mayor vuelve inestable el esquema; es un límite de entrada, no un cambio del modelo.
- **Umbral de rechazo:** CL-03 corrige un caso frontera: con `q0 = Q_min,D` exacto la condición `Q > Q_min,D + 1e-12` impedía detectar el cruce y el lote se aceptaba en Pamplona por debajo del umbral. Ahora el candidato es `Q ≥ Q_min,D`, coherente con la regla `Q < Q_min,D ⇒ rechazo` de `CLAUDE.md` §3.
- **Efecto sobre resultados publicados:** ninguno. Las dos huellas de regresión (269 y 375 casos) son idénticas antes y después. La revisión independiente comprobó que los barridos publicados usan `dt` 0,125/0,25/0,5 y `Q0 ∈ {1,00; 0,90; 0,85; 0,80; 0,75}`, así que no tocan `dt > 1` ni `q0 = 0,50`.

## 2. Fin de la corrida al llegar al destino (requisito del programa)

**Situación encontrada.** Las corridas exportadas siguen hasta `tf_h = 72 h` después de la llegada. En `fresa-D3-E3-r007`, `llegada_bucaramanga` ocurre a las 34,642 h y `fin_simulacion` a las 72 h; la reproducción visual seguía 37 h con el camión quieto.

**Decisión.** El índice de resiliencia es `IR = 1/(tf − t0) ∫ P/P0 dt` sobre todo el horizonte (`sim_core/metrics.py:31`, ecuación (8) de `CLAUDE.md` §3.7). Truncar la integración en la llegada cambiaría el IR de todas las corridas y los resultados publicados, en contra de «evita alterar silenciosamente el índice de resiliencia». Por eso el fin se aplica al **seguimiento**, no al motor:

- `finRecorrido(corrida)` (`web/frontend/src/dominio.ts`) devuelve el instante del primer evento `llegada_pamplona` o `llegada_bucaramanga`, o `tf_h` si no hay llegada (lote perdido, rechazo sin llegada, viaje que no termina).
- La reproducción se detiene ahí; si el usuario arrastra el cursor más allá, sigue hasta el horizonte para ver el resto de la serie.
- `reiniciaReproduccion` vuelve a 0 solo si la reproducción se detuvo en la llegada o en el horizonte (corregido tras la revisión independiente).

**Casos distinguidos.** Llegada a Bucaramanga, llegada a Pamplona (desvío) y ausencia de llegada se cubren en `dominio.test.ts`. Descarga, entrega, rescate, rechazo y pérdida son eventos del motor que ocurren en la llegada (`CLAUDE.md` §3.2), así que el fin visual coincide con ellos. Un bloqueo prolongado sin llegada termina en el horizonte de seguridad (`tf_h`). El motor no tiene simulaciones infinitas: `tf_h` es finito y validado (`simulate.py:144`).

**Alternativa no implementada (requiere decisión del propietario).** Un «modo operativo» que corte la integración en la llegada sería una variante metodológica: cambiaría el IR y tendría que mantenerse como alternativa experimental documentada (regla R8), con sus propias huellas.

## 3. Estadística

Se revisaron Friedman, Kendall W y Wilcoxon-Holm (`sim_core/stats.py` y la vista Experimentos): sin defectos encontrados en este programa. En D0 todas las estrategias empatan (χ² 0,0, p 1,000), lo cual es coherente con un escenario sin disrupción.
