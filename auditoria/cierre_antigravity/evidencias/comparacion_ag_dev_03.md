# Comparación de resultados: línea base T-58 frente a la regeneración DL-09

- Base: `docs/04_resultados_articulo/evidencia/t58_antes_dl09/datos`
- Nuevo: `docs/04_resultados_articulo/datos`
- Tolerancia para considerar nula una diferencia: 1e-09. Generado por `scripts/comparar_resultados.py`.

## Integridad

Archivos revisados (datos actuales y `web/public/data`): 214. Sin NaN ni infinitos.

## Resumen por archivo

| Archivo | Filas (base → nuevo) | Filas con cambios | Columnas con cambios (máx. diferencia absoluta) |
|---|---|---|---|
| `campanas_confianza.csv` | 4 → 4 | 0 | ninguna |
| `campanas_confianza_10semillas.csv` | 40 → 40 | 0 | ninguna |
| `e3_confianza_fija.csv` | 160 → 160 | 64 | `valor_rec_media` (0.0077), `ic_inf` (0.0089), `ic_sup` (0.0081) |
| `e3_rechazo_contraria_vs_statu_quo.csv` | 40 → 40 | 24 | `valor_rec_media` (0.0077), `ic_inf` (0.0089), `ic_sup` (0.0081), `ir_media` (0.0001882), `pct_gana_vs_E1` (3.33) |
| `factorial_celdas.csv` | 80 → 80 | 41 | `valor_rec_media` (0.008), `valor_rec_de` (0.003), `valor_rec_ic_inf` (0.0091), `valor_rec_ic_sup` (0.0082), `perdida_cal_media_pp` (0.0068), `ir_media` (0.0003) |
| `frontera_q0_duracion.csv` | 400 → 400 | 244 | `ir_media` (0.0001776) |
| `frontera_resumen.csv` | 80 → 80 | 0 | ninguna |
| `lmm_valor_recuperado.csv` | 20 → 20 | 8 | `intercepto_e1` (0.008), `efecto_e2_vs_e1` (0.001), `efecto_e3_vs_e1` (0.0003), `p_e2_vs_e1` (4.2e-07), `p_e3_vs_e1` (0.0002047), `var_replica` (0.003024), `var_residual` (0.007888), `efecto_e2r_vs_e1` (0.0003), `p_e2r_vs_e1` (0.0002047) |
| `pruebas_friedman_wilcoxon.csv` | 360 → 360 | 12 | `friedman_chi2` (1.091), `friedman_p` (0.001215), `kendall_w` (0.0122), `r_efecto` (1), `pct_gana_a` (3.33) |
| `sensibilidad_extensiones.csv` | 128 → 128 | 48 | `valor_base_pct` (0.008), `valor_extension_pct` (0.008) |
| `valor_ponderado_escenarios.csv` | 32 → 32 | 32 | `valor_recuperado_pct` (0.0025), `indice_resiliencia` (0.0001) |

El detalle (fila de la diferencia máxima y sus valores) está en el JSON que acompaña a este informe.
