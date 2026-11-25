# T-36 · Comparativa antes/después de la regeneración de datos

- **Antes:** datos versionados en `main` hasta `fde365e` (generados el 2026-11-20 en `84c081b`, contrato 1.0.0; se reproducen exactamente en `67602db`, ver `2026-11-25_resoluciones_lote3.md`).
- **Después:** commit `32f20cf` (rama `t36-regenerar-datos`), generado desde un árbol limpio en `fde365e` con `usar_llm=false`: `scripts/correr_experimentos.py` (418 s) y `scripts/explorar_frontera.py`. `metadatos.json`: Python 3.11.9, numpy 2.4.6, scipy 1.17.1, pandas 3.1.1, statsmodels 0.15.0, matplotlib 3.11.2, `git_arbol_limpio: true`.
- **Verificaciones:** 161 JSON y todos los CSV sin `NaN` ni `inf`; `fresa-D3-E3-r007` con semilla 49 (T-02); 61 corridas exportadas; `web/public/data/mock/` sin cambios.

## Qué cambió y por qué

| Cambio | Causa | Magnitud |
|---|---|---|
| Todas las corridas cambian ligeramente (cada réplica tiene su `k_ref` y su `Ea`) | **t34b** (incertidumbre cinética, CLAUDE.md §5) | Diseño principal: ≤ 0,06 pp en el valor recuperado medio de cualquier celda (máximos por producto 0,032 / 0,015 / 0,043 / 0,052 pp; el «≤ 0,05 pp» de la primera versión era el máximo redondeado a centésimas, corrección del lote 4); mismas conclusiones y mismos p de Friedman y Wilcoxon. LMM de D3: efectos ≤ 0,05 pp; p de E3 − E1 de 0,0035–0,0066 a 0,0036–0,0082. |
| LMM de D0, D1, D2 y D4 sin p (antes p = 0 o 1) | **FIX12** (estadística) | 16 de 20 filas: las tres estrategias empatan réplica a réplica; el p que se publicaba no tenía sentido. |
| E3 en la exploración Q0 × duración y en la sensibilidad con Q0 reducida | **T-03** (re-consulta y segundo rechazo; FIX04) | En las 28 celdas en que E1 pierde el lote: E3 sube de 57–67 % (contraria) y 53–58 % (statu quo) a **64–70 %** en ambos modos, con **0 % de desperdicio** (antes 3–20 %). Celda más afectada: +13,9 pp. |
| E1 en tres celdas de la exploración (res 0,9/72 h, res 0,8/36 h, pollo 1,0/72 h) y en la sensibilidad Q0 = 0,8 (0 → 11,7 %) | **t34b** | Con la cinética muestreada, algunas réplicas llegan por encima de Q_min,E: E1 pasa de perder el lote en 29 celdas a perderlo en 28. |
| `fresa-D3-E3-r007` | **T-02** | Semilla 49 (ya exportada en T-02; ahora con el resto de los datos). |
| Sin cambios: campañas de confianza (C final 0,899; acierto del agente 1,0 en los 384 viajes con alerta de todos los productos y semillas), E3 con confianza fija y semántica del rechazo en el diseño principal (≤ 0,06 pp) | — | En las campañas el agente acierta en todos los viajes con alerta, también al decidir con la cinética nominal (t34a2). **Corrección (lote 4):** no acierta siempre; en el diseño principal falla una vez (pollo/D3/r17, por el error del reporte de vía; `informe_final.md` §4.8). |
| Nuevo: barrido `conocer_cinetica` | **t34b** | En D3 y D4, E2 y E3 obtienen **exactamente** el mismo valor recuperado medio (30 réplicas) con la cinética nominal y con la del lote, en los cuatro productos: con ±10 % de incertidumbre, decidir con la cinética nominal no cuesta valor en el diseño de la propuesta. |

## Tablas (fresa y LMM de los cuatro productos)

#### Fresa: valor recuperado y desperdicio por escenario y estrategia (media de 30 réplicas)

| Escenario | Estrategia | Valor recuperado antes (%) | después (%) | Δ (pp) | Desperdicio antes (%) | después (%) | Δ (pp) | Desvíos innecesarios antes → después (%) |
|---|---|---:|---:|---:|---:|---:|---:|---|
| D0 | E1 | 96,98 | 96,98 | -0,00 | 0,00 | 0,00 | +0,00 | 0,0 → 0,0 |
| D0 | E2 | 96,98 | 96,98 | -0,00 | 0,00 | 0,00 | +0,00 | 0,0 → 0,0 |
| D0 | E3 | 96,98 | 96,98 | -0,00 | 0,00 | 0,00 | +0,00 | 0,0 → 0,0 |
| D1 | E1 | 95,99 | 95,99 | -0,00 | 0,00 | 0,00 | +0,00 | 0,0 → 0,0 |
| D1 | E2 | 95,99 | 95,99 | -0,00 | 0,00 | 0,00 | +0,00 | 0,0 → 0,0 |
| D1 | E3 | 95,99 | 95,99 | -0,00 | 0,00 | 0,00 | +0,00 | 0,0 → 0,0 |
| D2 | E1 | 93,56 | 93,55 | -0,00 | 0,00 | 0,00 | +0,00 | 0,0 → 0,0 |
| D2 | E2 | 93,56 | 93,55 | -0,00 | 0,00 | 0,00 | +0,00 | 0,0 → 0,0 |
| D2 | E3 | 93,56 | 93,55 | -0,00 | 0,00 | 0,00 | +0,00 | 0,0 → 0,0 |
| D3 | E1 | 84,36 | 84,33 | -0,03 | 0,00 | 0,00 | +0,00 | 0,0 → 0,0 |
| D3 | E2 | 68,90 | 68,90 | +0,00 | 0,00 | 0,00 | +0,00 | 100,0 → 100,0 |
| D3 | E3 | 81,91 | 81,91 | +0,00 | 0,00 | 0,00 | +0,00 | 100,0 → 100,0 |
| D4 | E1 | 95,15 | 95,14 | -0,01 | 0,00 | 0,00 | +0,00 | 0,0 → 0,0 |
| D4 | E2 | 95,15 | 95,14 | -0,01 | 0,00 | 0,00 | +0,00 | 0,0 → 0,0 |
| D4 | E3 | 95,15 | 95,14 | -0,01 | 0,00 | 0,00 | +0,00 | 0,0 → 0,0 |

#### Fresa: p-valores del valor recuperado (Friedman y Wilcoxon con Holm)

| Escenario | Friedman p antes | después | Par | p Holm antes | después | % gana A antes → después |
|---|---:|---:|---|---:|---:|---|
| D0 | 1,0000 | 1,0000 | E2-E1 | 1,0000 | 1,0000 | 0,0 → 0,0 |
| D0 | 1,0000 | 1,0000 | E3-E1 | 1,0000 | 1,0000 | 0,0 → 0,0 |
| D0 | 1,0000 | 1,0000 | E3-E2 | 1,0000 | 1,0000 | 0,0 → 0,0 |
| D1 | 1,0000 | 1,0000 | E2-E1 | 1,0000 | 1,0000 | 0,0 → 0,0 |
| D1 | 1,0000 | 1,0000 | E3-E1 | 1,0000 | 1,0000 | 0,0 → 0,0 |
| D1 | 1,0000 | 1,0000 | E3-E2 | 1,0000 | 1,0000 | 0,0 → 0,0 |
| D2 | 1,0000 | 1,0000 | E2-E1 | 1,0000 | 1,0000 | 0,0 → 0,0 |
| D2 | 1,0000 | 1,0000 | E3-E1 | 1,0000 | 1,0000 | 0,0 → 0,0 |
| D2 | 1,0000 | 1,0000 | E3-E2 | 1,0000 | 1,0000 | 0,0 → 0,0 |
| D3 | 1e-10 | 1e-10 | E2-E1 | 1e-08 | 1e-08 | 0,0 → 0,0 |
| D3 | 1e-10 | 1e-10 | E3-E1 | 0,0625 | 0,0625 | 0,0 → 0,0 |
| D3 | 1e-10 | 1e-10 | E3-E2 | 1,5e-07 | 1,5e-07 | 83,3 → 83,3 |
| D4 | 1,0000 | 1,0000 | E2-E1 | 1,0000 | 1,0000 | 0,0 → 0,0 |
| D4 | 1,0000 | 1,0000 | E3-E1 | 1,0000 | 1,0000 | 0,0 → 0,0 |
| D4 | 1,0000 | 1,0000 | E3-E2 | 1,0000 | 1,0000 | 0,0 → 0,0 |

#### LMM del valor recuperado (los cuatro productos)

| Producto | Escenario | Efecto E2−E1 antes → después | Efecto E3−E1 antes → después | p E2 antes → después | p E3 antes → después | Motivo sin p (después) |
|---|---|---|---|---|---|---|
| fresa | D0 | -0,0000 → +0,0000 | -0,0000 → +0,0000 | 0,0000 → — | 0,0000 → — | varianza residual 0 (FIX12) |
| fresa | D1 | -0,0000 → -0,0000 | -0,0000 → -0,0000 | 1,0000 → — | 1,0000 → — | varianza residual 0 (FIX12) |
| fresa | D2 | +0,0000 → +0,0000 | +0,0000 → +0,0000 | 1,0000 → — | 1,0000 → — | varianza residual 0 (FIX12) |
| fresa | D3 | -15,4667 → -15,4330 | -2,4569 → -2,4235 | 0,0000 → 0,0000 | 0,0066 → 0,0082 | — |
| fresa | D4 | +0,0000 → +0,0000 | +0,0000 → +0,0000 | 1,0000 → — | 1,0000 → — | varianza residual 0 (FIX12) |
| lechuga | D0 | +0,0000 → +0,0000 | +0,0000 → +0,0000 | 1,0000 → — | 1,0000 → — | varianza residual 0 (FIX12) |
| lechuga | D1 | +0,0000 → +0,0000 | +0,0000 → +0,0000 | 1,0000 → — | 1,0000 → — | varianza residual 0 (FIX12) |
| lechuga | D2 | +0,0000 → +0,0000 | +0,0000 → +0,0000 | 1,0000 → — | 1,0000 → — | varianza residual 0 (FIX12) |
| lechuga | D3 | -24,6427 → -24,6275 | -4,0590 → -4,0452 | 0,0000 → 0,0000 | 0,0035 → 0,0036 | — |
| lechuga | D4 | +0,0000 → +0,0000 | +0,0000 → +0,0000 | 1,0000 → — | 1,0000 → — | varianza residual 0 (FIX12) |
| res | D0 | -0,0000 → +0,0000 | -0,0000 → +0,0000 | 0,0000 → — | 0,0000 → — | varianza residual 0 (FIX12) |
| res | D1 | +0,0000 → -0,0000 | +0,0000 → -0,0000 | 1,0000 → — | 1,0000 → — | varianza residual 0 (FIX12) |
| res | D2 | +0,0000 → -0,0000 | +0,0000 → -0,0000 | 1,0000 → — | 1,0000 → — | varianza residual 0 (FIX12) |
| res | D3 | -17,9911 → -17,9614 | -2,8963 → -2,8678 | 0,0000 → 0,0000 | 0,0051 → 0,0058 | — |
| res | D4 | +0,0000 → +0,0000 | +0,0000 → +0,0000 | 1,0000 → — | 1,0000 → — | varianza residual 0 (FIX12) |
| pollo | D0 | -0,0000 → +0,0000 | -0,0000 → +0,0000 | 0,0000 → — | 0,0000 → — | varianza residual 0 (FIX12) |
| pollo | D1 | -0,0000 → -0,0000 | -0,0000 → -0,0000 | 1,0000 → — | 1,0000 → — | varianza residual 0 (FIX12) |
| pollo | D2 | +0,0000 → +0,0000 | +0,0000 → +0,0000 | 1,0000 → — | 1,0000 → — | varianza residual 0 (FIX12) |
| pollo | D3 | -12,2663 → -12,2286 | -2,2325 → -2,1854 | 0,0000 → 0,0000 | 0,0051 → 0,0076 | — |
| pollo | D4 | +0,0000 → -0,0000 | +0,0000 → -0,0000 | 1,0000 → — | 1,0000 → — | varianza residual 0 (FIX12) |

#### Resumen de los cuatro productos: cambio del valor recuperado medio por celda

| Producto | Celdas | Celdas que cambian | Máx. |Δ| (pp) | Celda del máximo |
|---|---:|---:|---:|---|
| fresa | 15 | 15 | 0,03 | D3/E1 |
| lechuga | 15 | 15 | 0,01 | D3/E1 |
| res | 15 | 15 | 0,04 | D4/E3 |
| pollo | 15 | 15 | 0,05 | D4/E3 |


#### Exploración Q0 × duración del bloqueo (D3, 4 productos, 48 celdas)

| Indicador | Antes | Después |
|---|---|---|
| Celdas en que E1 pierde el lote completo | 29 | 28 |
| E2 en esas celdas (valor, desperdicio) | 68,6–69,6 %, 0 % | 68,6–69,6 %, 0 % |
| E3 «contraria» en esas celdas | 57,1–67,2 % (media 61,3), desperdicio 3–17 % | 65,7–69,6 % (media 68,6), desperdicio 0 % |
| E3 «statu quo» en esas celdas | 52,6–57,5 % (media 56,1), desperdicio 17–20 % | 64,0–69,5 % (media 68,2), desperdicio 0 % |
| Brecha E2 − E3 en esas celdas | 2–16 pp | contraria 0,1–3,4 pp (media 0,4); statu quo 0,1–5,2 pp (media 0,7) |
| Celdas en que E3 supera estrictamente a la mejor de E1 y E2 | 0 | 0 |

#### Sensibilidad OAT (fresa, D3): valores que cambian más de 0,05 pp

| Parámetro | Valor | Indicador | Antes | Después | Causa |
|---|---|---|---:|---:|---|
| Q_d (Q0 = 0,78) | 0,70 / 0,75 | E3 | 59,6 % | 68,8 % | T-03 |
| Q_d (Q0 = 0,78) | 0,80 / 0,85 | E3 | 66,4 % | 68,7 % | T-03 |
| Q0 | 0,75 | E3 | 64,1 % | 68,7 % | T-03 |
| Q0 | 0,80 | E1 | 0,0 % | 11,7 % | t34b |
| Q0 | 0,80 | E3 | 58,4 % | 67,5 % | T-03 |
| τ_H | 1,5 h | E3 | 80,82 % | 80,88 % | t34b |
| dt | 0,125 / 0,25 / 0,5 h | valor recuperado (corrida de verificación) | 86,23 % | 85,20 % | t34b (otra cinética en la réplica; sigue igual entre los tres dt) |
| τ_W | 0,5 / 1 / 2 h | IR (corrida fija: pollo, D3, E1, Q0 = 0,60; igual en los cuatro productos) | 0,470 / 0,475 / 0,487 | 0,435 / 0,441 / 0,452 | t34b (el lote se pierde antes con la cinética muestreada de la semilla 42; desperdicio 100 % antes y después) |

#### Sensibilidad OAT (lechuga, res y pollo): cambios de más del 1 %

| Producto | Parámetro | Valor | Indicador | Antes | Después | Causa |
|---|---|---|---|---:|---:|---|
| lechuga | Q0 | 0,75 | E1 / E3 | 88,1 / 83,6 % | 78,7 / 80,4 % | t34b (Q0 = 0,75 queda en el límite de Q_min,E: algunas réplicas pasan a perder el lote) |
| res | Q_d (Q0 = 0,78) | 0,70–0,85 | E3 | 58,8–65,6 % | 68,0–68,9 % | T-03 |
| res | Q0 | 0,75 | E3 | 64,4 % | 69,0 % | T-03 |
| pollo | Q_d (Q0 = 0,78) | 0,70–0,85 | E3 | 57,1–63,9 % | 68,4–68,5 % | T-03 |
| pollo | Q_d | 0,80 | E3 | 77,8 % | 78,7 % | t34b |
| pollo | Q0 | 0,75 / 0,80 | E3 | 63,9 / 59,4 % | 68,4 / 68,5 % | T-03 |
| pollo | Q0 | 0,90 | E1 / E3 | 75,7 / 76,0 % | 73,2 / 77,2 % | t34b |
| pollo | τ_H | 0,5 / 1,5 h | escalados | 30,0 / 56,7 % | 33,3 / 60,0 % | t34b (una réplica más llega al escalamiento) |
| pollo | dt | 0,125 / 0,25 / 0,5 h | valor recuperado / IR | 83,12 % / 0,873 | 81,89 % / 0,864 | t34b (sigue igual entre los tres dt: convergencia intacta) |

Todos los cambios de más del 1 % se explican por T-03 (E3 con calidad inicial reducida) o por t34b (cinética muestreada). No queda ninguno sin causa.
