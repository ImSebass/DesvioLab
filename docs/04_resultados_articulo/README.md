# 04 · Resultados, informe final y artículo

| Archivo | Contenido |
|---|---|
| `informe_final.md` | Informe final de investigación con los resultados reales y sus limitaciones. §4.1 diseño principal (4 estrategias, con E2R) y valor ponderado; §4.5 frontera de desvío; §4.7 extensiones activables; §4.8 errores del agente ex ante y ex post; §4.10 qué cambió en T-56 a T-58 y por qué |
| `articulo_borrador.md` | Borrador del artículo científico (IMRyD) |
| `datos/factorial_celdas.csv` | 80 celdas (4 productos × 5 escenarios × 4 estrategias: E1, E2, E2R y E3): media, IC, desperdicio, IR, destinos y desvíos |
| `datos/pruebas_friedman_wilcoxon.csv` | Friedman (k = 4) y Wilcoxon-Holm sobre 6 pares, por producto, escenario e indicador (valor recuperado, desperdicio, IR) |
| `datos/lmm_valor_recuperado.csv` | Modelo lineal mixto por producto y escenario (efectos de E2, E2R y E3 frente a E1) |
| `datos/valor_ponderado_escenarios.csv` | Valor recuperado, desperdicio e IR ponderados por escenario, con pesos uniformes e ilustrativos (T-57) |
| `datos/campanas_confianza.csv`, `datos/campanas_confianza_10semillas.csv` | Campañas de 40 viajes (H3), con la tasa de acierto ex ante (la que actualiza C) y la ex post |
| `datos/sensibilidad_oat.json` | Sensibilidad OAT (4 productos, 30 réplicas), con Q_d y Q0 en D3 |
| `datos/sensibilidad_extensiones.csv` | Cada extensión activable de `CLAUDE.md` §5.1, sola, en sus escenarios (T-57) |
| `datos/e3_confianza_fija.csv` | E3 con C fija ∈ {0,5; 0,75; 0,9; 1}, con rechazo «contraria» y «statu quo» |
| `datos/e3_rechazo_contraria_vs_statu_quo.csv` | Factorial de E3 con las dos semánticas del rechazo, cada una con Wilcoxon-Holm frente a E1, E2 y E2R (`es_base` marca la del caso principal) |
| `datos/frontera_q0_duracion.csv`, `datos/frontera_resumen.csv` | Frontera de desvío: Q0 × duración del bloqueo × producto, con E1, E2, E2R y E3 en las dos semánticas del rechazo; el resumen da la mejor estrategia por celda y la descomposición información (E2R − E2) / humano (E3 − E2R) |
| `datos/calibracion_estratificada.json` | Calibración estratificada (5 continuar, 5 desviar, 5 límite) con el cliente determinista. **No es la calibración con un LLM real**: ver `docs/03_arquitectura_hitl/calibracion_agente.md` |
| `datos/calibracion_llm_real.json` | Calibración con un LLM real (T-49; no superada) |
| `datos/metadatos.json` | Fecha, commit, árbol de git limpio, versiones de Python y de las librerías numéricas, semilla y tiempo de ejecución (T-15) |
| `figuras/fig3…fig7` | Figuras del informe y del artículo |
| `sensibilidad/q0_095_100/` | Sensibilidad «lote recién cosechado» (Q0 ~ U(0,95; 1,00), rechazo «statu quo») |
| `sensibilidad/q0_095_100_rechazo_contraria/` | Lo mismo con rechazo «contraria». Desde T-58 ya **no** reproduce byte a byte la evidencia de T-36, porque incluye E2R y A_n ex ante (informe final §4.10) |
| `evidencia/q0_095_100_rechazo_contraria/` | Resultados de T-36 (commit `fde365e`), que fueron el caso principal hasta T-46; ver su README |

Paleta de las figuras: E1 `#8A90A6`, E2 `#7B6CF0`, E2R `#D97706`, E3 `#1F95A8`. Cada estrategia tiene además un tramado o un patrón de línea propio, para que se distingan en impresión en blanco y negro.

Caso principal: Q0 ~ U(0,80; 0,90) y rechazo «statu quo» (`CLAUDE.md` §5 y §6), con E2R en el diseño y A_n ex ante (T-56). Para regenerar: `scripts/correr_experimentos.py` (o `--solo-figuras`; con `--q0-recien-cosechado [--rechazo contraria]`, la sensibilidad) y `scripts/explorar_frontera.py` (o `--solo-figura`). Ver `informe_final.md` §9.
