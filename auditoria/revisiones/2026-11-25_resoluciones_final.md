# Resoluciones de la verificación final · 2026-11-25

Responde a `web/frontend/e2e/reportes/2026-11-25_verificacion_final.md` (Antigravity, `main` @ `5c8165b`). El reporte se confirmó sin modificarlo en el commit "revision: final" y, por la regla FIX10, las resoluciones van en este archivo.

## Veredictos

| Punto | Veredicto | Estado |
|---|---|---|
| 1 · FIX13, `sanear_url` (10 casos, grep y 40 pruebas dirigidas) | CORRECTO | FIX13 y T-06 `[x] revisadas` |
| 2 · FIX16, conclusiones frente a los CSV | CAMBIOS NECESARIOS (2 imprecisiones de redacción) | Corregidas en FIX17 (solo documentación) |
| 3 · Pruebas completas: pytest 302 + 1 omitida, ruff, Vitest 14/14 y build | CORRECTO | — |
| 4 · Web, F-01 y F-08 (0 errores de consola; D3 fresa 84,3 / 68,9 / 81,9) | CORRECTO | — |

## FIX17: afirmaciones absolutas sobre los resultados

FIX17 solo toca documentación: no cambian el código ni los datos.

| Hallazgo | Corrección |
|---|---|
| **1a.** «E3 siempre llega a Pamplona y no desperdicia» (`informe_final.md:287`, `articulo_borrador.md:154`, `PARA_LA_TUTORA.md:28`). Con rechazo "statu quo", E3 desperdicia un 3,33 % en res 0,80/36 h y res 0,90/72 h (réplica 11); en esas dos celdas desvía el 86,7 % y el 80 % de los lotes, no todos | Acotado: en las 28 celdas de pérdida total, E3 desvía el 100 %, llega a Pamplona y no desperdicia, con las dos semánticas. La excepción de la réplica 11 se explica como un rechazo del desvío que lleva el lote a Bucaramanga por debajo de Q_min,E, no como un cierre de la ventana |
| **1a.** L10 «el desperdicio de E3 pasa de 3–20 % a 0 %» (`informe_final.md:303`) | «a 0 % con rechazo "contraria"; con "statu quo" queda un 3,3 % en dos celdas de pérdida parcial» |
| **1b.** «frente a 0 % de la rígida» en las 31 celdas (`informe_final.md:310`) | 0 % en las 28 de pérdida total y 2,3–32,1 % en las 3 de pérdida parcial. Además, E3 recupera 61–70 % en las 31 celdas (antes decía 64–70 %, que vale solo para las 28) |

### 1c. Barrido de otras afirmaciones absolutas

Busqué con grep «siempre», «nunca», «ningún/ninguna», «0 %», «sin desperdicio», «no desperdicia», «todos los lotes» y «100 %» en `docs/04_resultados_articulo/`, `docs/01_*`, `docs/02_*`, `docs/03_*`, `docs/calibracion_agente.md`, `docs/TABLERO.md`, `auditoria/PARA_LA_TUTORA.md` y `CLAUDE.md` §10. Contrasté cada afirmación sobre resultados con `factorial_celdas.csv`, `e3_rechazo_contraria_vs_statu_quo.csv`, `frontera_q0_duracion.csv` y `sensibilidad_oat.json`.

| Afirmación | Dónde | Verificación | Estado |
|---|---|---|---|
| Sin desperdicio en las 1 800 corridas | informe l. 31, 128 y 308; artículo l. 103; tutora l. 18 | Desperdicio máximo 0,0 en las 60 celdas; n = 1 800 | Correcta |
| En D0, D1, D2 y D4 las tres estrategias son idénticas | artículo l. 103 | Medias idénticas en las 16 combinaciones de producto y escenario; ningún desvío fuera de D3 (coherente con los empates exactos de §7, FIX12) | Correcta |
| E2 desvía el 100 % en D3, todos innecesarios | informe l. 33 y 282; artículo l. 116; tutora l. 19 | `pct_desvios` = `pct_desvios_innecesarios` = 100 en los 4 productos | Correcta |
| E3 con "statu quo" iguala a E1 en fresa, lechuga y res, y queda 0,3 pp por debajo en pollo | informe l. 193; artículo l. 119 | 84,3297 / 94,2419 / 87,0635 idénticos a E1; pollo 80,5319 frente a 80,8551 | Correcta |
| E2 recupera 68,6–69,6 % sin desperdicio en todas las celdas de la exploración | informe l. 218; artículo l. 137 | 68,63–69,64 %; desperdicio máximo 0 | Correcta |
| En las 28 celdas de pérdida total, E3 desvía el 100 % sin desperdicio (65,7–69,6 % y 64,0–69,5 %) | informe l. 39 y 219; artículo l. 30 y 138 | Las 56 filas con `pct_desvios` = 100 y desperdicio 0; rangos 65,67–69,56 y 63,95–69,51 | Correcta |
| 17 celdas de E1 aceptado: E3 "statu quo" a ≤ 2,5 pp (15 a ≤ 1,5), siempre por encima de E2; ninguna celda en que E3 supere estrictamente a la mejor de E1 y E2 | informe l. 222 | Máximo 2,49 pp; 15 ≤ 1,5; por encima de E2 en las 17; 0 celdas | Correcta |
| `conocer_cinetica` no cambia el valor en D3 ni en D4, en ningún producto | artículo l. 132 | 16 pares (4 productos × D3/D4 × E2/E3) idénticos con `False` y `True` | Correcta |
| 0 errores del agente en 384 viajes de las campañas; 1 de 120 en el diseño | informe l. 178, 288 y 297; artículo l. 155; tutora | Reproducido por Codex (lote 4b) y Antigravity (verificación final) | Correcta |
| «Fuera del diseño, E3 pasa … a 64–70 %, sin desperdicio» | informe l. 249 (§4.7) | Solo vale para las 28 celdas; con "statu quo" hay 3,3 % en dos celdas parciales | **Corregida** |
| Regla que describe las 28 celdas de pérdida total: «≤ 0,80 (fresa, pollo) o 0,75 (res) o ≥ 72 h (pollo y fresa con Q0 ≤ 0,9) o ≥ 120 h (todos salvo la lechuga con Q0 ≥ 0,9)» | artículo l. 136 | La regla da 26 celdas: faltan res 0,80/72 h y lechuga 0,75/72 h | **Corregida** con la lista exacta por producto (9 + 9 + 7 + 3 = 28) |
| «Pamplona siempre es alcanzable», «E1: δ = 0 siempre», «continuar es óptimo siempre que el lote vaya a ser aceptado» | artículo l. 51; modelo; informe l. 224 | Son supuestos del modelo o deducciones analíticas, no resultados | Sin cambio |
| `TABLERO.md` §5 («nunca hay alerta» en D2, etc.) | Solicitudes históricas | Describen el estado de entonces; se confirman con los datos (sin alerta fuera de D3) | Sin cambio |
| `CLAUDE.md` §10 | l. 415 y 416 | Ya corregida en FIX16 y verificada por Antigravity (contraejemplo de lechuga) | Sin cambio |

**Archivos de FIX17:**
- `docs/04_resultados_articulo/informe_final.md`: §4.7, §5 (H2), L10 y conclusión 4.
- `docs/04_resultados_articulo/articulo_borrador.md`: v0.6, con §4.4 y H2.
- `auditoria/PARA_LA_TUTORA.md`: H2 y referencia a v0.6.
- Este archivo, `docs/TABLERO.md`, `CLAUDE.md` §11 y `auditoria/PLAN_AUTONOMO.md`.

## Cierre

Pasan a revisadas:
- FIX13 y T-06, con la verificación final de Antigravity (punto 1, CORRECTO).
- FIX14, con Codex lote 4b (CORRECTO).
- FIX15, con Codex lote 4b; las correcciones las hizo FIX16.
- FIX16 y FIX17: verificación final de Antigravity, con las dos imprecisiones corregidas en FIX17 y contrastadas arriba contra los CSV.
- T-36 y el cierre documental: E2E 14/14 y verificación final.

Pruebas: `python -m pytest -q` da 302 aprobadas y 1 omitida (Vensim), y `ruff check .` pasa sin errores. Etiqueta anotada `v1.0` en `main`.
