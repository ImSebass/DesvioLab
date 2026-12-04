# 04 · Resultados, informe final y artículo

| Archivo | Contenido |
|---|---|
| `informe_final.md` | Informe final de investigación con los resultados reales y sus limitaciones; §4.7 resume qué cambió en T-46 (2026-11-26, Q0 ~ U(0,80; 0,90) y rechazo «statu quo») y por qué, §4.8 los errores del agente evaluados ex post y §4.9 la sensibilidad «lote recién cosechado» |
| `articulo_borrador.md` | Borrador del artículo científico (IMRyD) |
| `datos/factorial_celdas.csv` | 60 celdas (4 productos × 5 escenarios × 3 estrategias): media, IC, desperdicio, IR, destinos y desvíos |
| `datos/pruebas_friedman_wilcoxon.csv` | Friedman + Wilcoxon-Holm por producto, escenario e indicador (valor recuperado, desperdicio, IR) |
| `datos/lmm_valor_recuperado.csv` | Modelo lineal mixto por producto y escenario |
| `datos/campanas_confianza.csv`, `datos/campanas_confianza_10semillas.csv` | Campaña de 40 viajes (H3) |
| `datos/sensibilidad_oat.json` | Sensibilidad OAT (4 productos, 30 réplicas), con Q_d y Q0 en D3 |
| `datos/e3_confianza_fija.csv` | E3 con C fija ∈ {0,5; 0,75; 0,9; 1}, con rechazo "contraria" y "statu quo" |
| `datos/e3_rechazo_contraria_vs_statu_quo.csv` | Factorial de E3 con las dos semánticas del rechazo, cada una con Wilcoxon-Holm frente a E1 y E2 (`es_base` marca la del caso principal) |
| `datos/frontera_q0_duracion.csv` | Exploración adicional: Q0 × duración del bloqueo (fuera del diseño de la propuesta), E3 con ambas semánticas del rechazo |
| `datos/calibracion_estratificada.json` | Calibración estratificada (5 continuar, 5 desviar, 5 límite) con el cliente determinista. **No es la calibración con un LLM real**: ver `docs/03_arquitectura_hitl/calibracion_agente.md` |
| `datos/metadatos.json` | Fecha, commit, árbol de git limpio, versiones de Python y de las librerías numéricas, semilla y tiempo de ejecución (T-15) |
| `figuras/fig3…fig7` | Figuras del informe y del artículo |
| `sensibilidad/q0_095_100/` | Sensibilidad «lote recién cosechado» (Q0 ~ U(0,95; 1,00), rechazo «statu quo»): factorial, pruebas, LMM, campañas, semántica del rechazo, E3 con C fija y figuras (T-46) |
| `sensibilidad/q0_095_100_rechazo_contraria/` | Lo mismo con rechazo «contraria»: reproduce la evidencia de T-36 en los archivos verificados (seis CSV y las figuras 3 y 6 idénticos byte a byte; ver informe final §4.7) |
| `evidencia/q0_095_100_rechazo_contraria/` | Resultados de T-36 (commit `fde365e`), que fueron el caso principal hasta T-46; ver su README |

Paleta de las figuras: E1 `#C0793A`, E2 `#7B6CF0`, E3 `#1F95A8`. Pasa el validador de paleta (luminosidad, croma, separación para daltonismo y contraste) y cada estrategia tiene además un tramado o un patrón de línea propio, para que se distingan en impresión en blanco y negro.

Caso principal desde T-46: Q0 ~ U(0,80; 0,90) y rechazo «statu quo» (`CLAUDE.md` §5 y §6). Para regenerar: `scripts/correr_experimentos.py` (o `--solo-figuras`; con `--q0-recien-cosechado [--rechazo contraria]`, la sensibilidad) y `scripts/explorar_frontera.py` (o `--solo-figura`). Ver `informe_final.md` §9.
