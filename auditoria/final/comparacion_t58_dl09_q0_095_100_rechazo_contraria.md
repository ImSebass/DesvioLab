# Comparación de resultados: línea base T-58 frente a la regeneración DL-09

- Base: `docs/04_resultados_articulo/evidencia/t58_antes_dl09/sensibilidad/q0_095_100_rechazo_contraria/datos`
- Nuevo: `docs/04_resultados_articulo/sensibilidad/q0_095_100_rechazo_contraria/datos`
- Tolerancia para considerar nula una diferencia: 1e-09. Generado por `scripts/comparar_resultados.py`.

## Integridad

Archivos revisados (datos actuales y `web/public/data`): 208. Sin NaN ni infinitos.

## Resumen por archivo

| Archivo | Filas (base → nuevo) | Filas con cambios | Columnas con cambios (máx. diferencia absoluta) |
|---|---|---|---|
| `campanas_confianza.csv` | 4 → 4 | 0 | ninguna |
| `campanas_confianza_10semillas.csv` | 40 → 40 | 0 | ninguna |
| `e3_confianza_fija.csv` | 160 → 160 | 64 | `valor_rec_media` (0.008), `ic_inf` (0.0091), `ic_sup` (0.007) |
| `e3_rechazo_contraria_vs_statu_quo.csv` | 40 → 40 | 21 | `valor_rec_media` (0.008), `ic_inf` (0.0091), `ic_sup` (0.007), `ir_media` (6.137e-05) |
| `factorial_celdas.csv` | 80 → 80 | 38 | `valor_rec_media` (0.008), `valor_rec_de` (0.0028), `valor_rec_ic_inf` (0.0091), `valor_rec_ic_sup` (0.007), `perdida_cal_media_pp` (0.0078), `ir_media` (0.0003) |
| `lmm_valor_recuperado.csv` | 20 → 20 | 8 | `intercepto_e1` (0.008), `var_replica` (0.00079) |
| `pruebas_friedman_wilcoxon.csv` | 360 → 360 | 0 | ninguna |
| `valor_ponderado_escenarios.csv` | 32 → 32 | 32 | `valor_recuperado_pct` (0.0025), `indice_resiliencia` (8e-05) |

El detalle (fila de la diferencia máxima y sus valores) está en el JSON que acompaña a este informe.
