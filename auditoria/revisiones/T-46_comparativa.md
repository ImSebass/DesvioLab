# T-46 · Comparativa antes / después: `Q0 ~ U(0,80; 0,90)` y rechazo "statu quo"

**Autor:** Claude Code · **Fecha:** 2026-11-26 · **Rama:** `t46-q0-caso-principal`

| | Antes (T-36) | Después (T-46) |
|---|---|---|
| Datos | `docs/04_resultados_articulo/evidencia/q0_095_100_rechazo_contraria/datos/` (commit `fde365e`) | `docs/04_resultados_articulo/datos/` (generados desde un árbol limpio en `7fde0c8`) |
| `Q0` (Monte Carlo) / nominal | U(0,95; 1,00) / 1,0 | U(0,80; 0,90) / 0,85 |
| Rechazo del operador en E3 | `"contraria"` | `"statu_quo"` |
| Todo lo demás | 30 réplicas con semilla 42 + r, números aleatorios comunes, cinética muestreada (t34b), `usar_llm=false`, contrato 1.4.0 | igual |

Todas las cifras de este documento salen de los CSV de esas dos carpetas. Los scripts que las calculan (sin escribir en el repositorio) se describen en §7.

## 1. Verificaciones de reproducibilidad

- **El código nuevo reproduce la evidencia.** `correr_experimentos.py --q0-recien-cosechado --rechazo contraria` genera en `sensibilidad/q0_095_100_rechazo_contraria/datos/` estos archivos, **idénticos byte a byte** a los de la evidencia de T-36: `factorial_celdas.csv`, `pruebas_friedman_wilcoxon.csv`, `lmm_valor_recuperado.csv`, `campanas_confianza.csv`, `campanas_confianza_10semillas.csv` y `e3_confianza_fija.csv`. Esto confirma que el orden de extracción de los números aleatorios no cambió y que la única diferencia entre los dos casos son los dos supuestos de T-46.
- **La frontera no cambia.** `frontera_q0_duracion.csv` fija Q0 en cada celda y corre E3 con las dos semánticas, así que es idéntico byte a byte al de la evidencia.
- **`e3_rechazo_contraria_vs_statu_quo.csv` cambia de forma.** Ahora trae Wilcoxon-Holm frente a E1 y E2 para **las dos** semánticas; antes solo para "statu quo". Lleva además la columna `es_base`.
- **Datos limpios:** `metadatos.json` registra `git_arbol_limpio = true`. No hay NaN ni inf en ningún JSON o CSV. `pytest` da 311 aprobadas y 1 omitida (Vensim). La web compila y Vitest pasa 14/14.

## 2. Tablas antes → después (valor recuperado, desperdicio, desvíos y pruebas)

«Desvíos» es el % de las 30 réplicas en que hubo desvío. «Innecesarios» es el % de esos desvíos en que el lote habría sido aceptado en Bucaramanga al continuar (rama contrafactual con los mismos números aleatorios).

### Tabla 1. Valor recuperado medio (%), antes → después

| Producto | Esc. | E1 | E2 | E3 |
|---|---|---|---|---|
| fresa | D0 | 97,0 → **97,0** | 97,0 → **97,0** | 97,0 → **97,0** |
| fresa | D1 | 96,0 → **96,0** | 96,0 → **96,0** | 96,0 → **96,0** |
| fresa | D2 | 93,6 → **93,6** | 93,6 → **93,6** | 93,6 → **93,6** |
| fresa | D3 | 84,3 → **62,3** | 68,9 → **68,9** | 81,9 → **78,1** |
| fresa | D4 | 95,1 → **95,1** | 95,1 → **95,1** | 95,1 → **95,1** |
| lechuga | D0 | 98,9 → **98,9** | 98,9 → **98,9** | 98,9 → **98,9** |
| lechuga | D1 | 98,6 → **98,6** | 98,6 → **98,6** | 98,6 → **98,6** |
| lechuga | D2 | 97,7 → **97,7** | 97,7 → **97,7** | 97,7 → **97,7** |
| lechuga | D3 | 94,2 → **94,2** | 69,6 → **69,6** | 90,2 → **94,2** |
| lechuga | D4 | 97,6 → **97,6** | 97,6 → **97,6** | 97,6 → **97,6** |
| res | D0 | 97,5 → **97,5** | 97,5 → **97,5** | 97,5 → **97,5** |
| res | D1 | 96,7 → **96,7** | 96,7 → **96,7** | 96,7 → **96,7** |
| res | D2 | 94,7 → **94,7** | 94,7 → **94,7** | 94,7 → **94,7** |
| res | D3 | 87,1 → **81,5** | 69,1 → **69,1** | 84,2 → **85,8** |
| res | D4 | 91,7 → **91,7** | 91,7 → **90,1** | 91,7 → **91,7** |
| pollo | D0 | 96,2 → **96,2** | 96,2 → **96,2** | 96,2 → **96,2** |
| pollo | D1 | 95,0 → **95,0** | 95,0 → **95,0** | 95,0 → **95,0** |
| pollo | D2 | 92,0 → **92,0** | 92,0 → **88,1** | 92,0 → **92,0** |
| pollo | D3 | 80,9 → **24,6** | 68,6 → **68,6** | 78,7 → **71,0** |
| pollo | D4 | 88,7 → **88,7** | 88,7 → **80,7** | 88,7 → **88,7** |

### Tabla 2. Desperdicio medio (%), antes → después

| Producto | Esc. | E1 | E2 | E3 |
|---|---|---|---|---|
| fresa | D0 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| fresa | D1 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| fresa | D2 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| fresa | D3 | 0,0 → **26,7** | 0,0 → **0,0** | 0,0 → **0,0** |
| fresa | D4 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| lechuga | D0 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| lechuga | D1 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| lechuga | D2 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| lechuga | D3 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| lechuga | D4 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| res | D0 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| res | D1 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| res | D2 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| res | D3 | 0,0 → **6,7** | 0,0 → **0,0** | 0,0 → **0,0** |
| res | D4 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| pollo | D0 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| pollo | D1 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| pollo | D2 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| pollo | D3 | 0,0 → **70,0** | 0,0 → **0,0** | 0,0 → **0,0** |
| pollo | D4 | 0,0 → **0,0** | 0,0 → **0,0** | 0,0 → **0,0** |

### Tabla 3. Desvíos e innecesarios (% de réplicas), antes → después

| Producto | Esc. | E2 desvíos | E2 innecesarios | E3 desvíos | E3 innecesarios |
|---|---|---|---|---|---|
| fresa | D0 | 0 → **0** | 0 → **0** | 0 → **0** | 0 → **0** |
| fresa | D1 | 0 → **0** | 0 → **0** | 0 → **0** | 0 → **0** |
| fresa | D2 | 0 → **0** | 0 → **0** | 0 → **0** | 0 → **0** |
| fresa | D3 | 100 → **100** | 100 → **73** | 17 → **30** | 100 → **11** |
| fresa | D4 | 0 → **0** | 0 → **0** | 0 → **0** | 0 → **0** |
| lechuga | D0 | 0 → **0** | 0 → **0** | 0 → **0** | 0 → **0** |
| lechuga | D1 | 0 → **0** | 0 → **0** | 0 → **0** | 0 → **0** |
| lechuga | D2 | 0 → **0** | 0 → **0** | 0 → **0** | 0 → **0** |
| lechuga | D3 | 100 → **100** | 100 → **100** | 17 → **0** | 100 → **0** |
| lechuga | D4 | 0 → **0** | 0 → **0** | 0 → **0** | 0 → **0** |
| res | D0 | 0 → **0** | 0 → **0** | 0 → **0** | 0 → **0** |
| res | D1 | 0 → **0** | 0 → **0** | 0 → **0** | 0 → **0** |
| res | D2 | 0 → **0** | 0 → **0** | 0 → **0** | 0 → **0** |
| res | D3 | 100 → **100** | 100 → **93** | 17 → **7** | 100 → **0** |
| res | D4 | 0 → **7** | 0 → **100** | 0 → **0** | 0 → **0** |
| pollo | D0 | 0 → **0** | 0 → **0** | 0 → **0** | 0 → **0** |
| pollo | D1 | 0 → **0** | 0 → **0** | 0 → **0** | 0 → **0** |
| pollo | D2 | 0 → **17** | 0 → **100** | 0 → **0** | 0 → **0** |
| pollo | D3 | 100 → **100** | 100 → **30** | 20 → **77** | 100 → **9** |
| pollo | D4 | 0 → **33** | 0 → **100** | 0 → **0** | 0 → **0** |

### Tabla 4. Friedman y Wilcoxon-Holm (valor recuperado), antes → después

| Producto | Esc. | Friedman p | W de Kendall | E1–E2 p_Holm | E1–E3 p_Holm | E2–E3 p_Holm |
|---|---|---|---|---|---|---|
| fresa | D0 | 1,000 → **1,000** | 0,00 → **0,00** | 1,000 → **1,000** | 1,000 → **1,000** | 1,000 → **1,000** |
| fresa | D1 | 1,000 → **1,000** | 0,00 → **0,00** | 1,000 → **1,000** | 1,000 → **1,000** | 1,000 → **1,000** |
| fresa | D2 | 1,000 → **1,000** | 0,00 → **0,00** | 1,000 → **1,000** | 1,000 → **1,000** | 1,000 → **1,000** |
| fresa | D3 | <0,001 → **0,001** | 0,79 → **0,22** | <0,001 → **0,685** | 0,062 → **0,016** | <0,001 → **<0,001** |
| fresa | D4 | 1,000 → **1,000** | 0,00 → **0,00** | 1,000 → **1,000** | 1,000 → **1,000** | 1,000 → **1,000** |
| lechuga | D0 | 1,000 → **1,000** | 0,00 → **0,00** | 1,000 → **1,000** | 1,000 → **1,000** | 1,000 → **1,000** |
| lechuga | D1 | 1,000 → **1,000** | 0,00 → **0,00** | 1,000 → **1,000** | 1,000 → **1,000** | 1,000 → **1,000** |
| lechuga | D2 | 1,000 → **1,000** | 0,00 → **0,00** | 1,000 → **1,000** | 1,000 → **1,000** | 1,000 → **1,000** |
| lechuga | D3 | <0,001 → **<0,001** | 0,79 → **1,00** | <0,001 → **<0,001** | 0,062 → **1,000** | <0,001 → **<0,001** |
| lechuga | D4 | 1,000 → **1,000** | 0,00 → **0,00** | 1,000 → **1,000** | 1,000 → **1,000** | 1,000 → **1,000** |
| res | D0 | 1,000 → **1,000** | 0,00 → **0,00** | 1,000 → **1,000** | 1,000 → **1,000** | 1,000 → **1,000** |
| res | D1 | 1,000 → **1,000** | 0,00 → **0,00** | 1,000 → **1,000** | 1,000 → **1,000** | 1,000 → **1,000** |
| res | D2 | 1,000 → **1,000** | 0,00 → **0,00** | 1,000 → **1,000** | 1,000 → **1,000** | 1,000 → **1,000** |
| res | D3 | <0,001 → **<0,001** | 0,79 → **0,74** | <0,001 → **<0,001** | 0,062 → **0,500** | <0,001 → **<0,001** |
| res | D4 | 1,000 → **0,135** | 0,00 → **0,07** | 1,000 → **1,000** | 1,000 → **1,000** | 1,000 → **1,000** |
| pollo | D0 | 1,000 → **1,000** | 0,00 → **0,00** | 1,000 → **1,000** | 1,000 → **1,000** | 1,000 → **1,000** |
| pollo | D1 | 1,000 → **1,000** | 0,00 → **0,00** | 1,000 → **1,000** | 1,000 → **1,000** | 1,000 → **1,000** |
| pollo | D2 | 1,000 → **0,009** | 0,00 → **0,16** | 1,000 → **0,188** | 1,000 → **1,000** | 1,000 → **0,188** |
| pollo | D3 | <0,001 → **<0,001** | 0,74 → **0,25** | <0,001 → **<0,001** | 0,031 → **<0,001** | <0,001 → **0,135** |
| pollo | D4 | 1,000 → **<0,001** | 0,00 → **0,33** | 1,000 → **0,006** | 1,000 → **1,000** | 1,000 → **0,006** |


`<0,001` = p < 0,001. Las p = 1,000 de D0, D1 y D4 (y de D2 salvo pollo) son exactas: las tres estrategias empatan en cada réplica (CLAUDE.md §7).

## 3. Qué escenarios discriminan ahora

| Producto | Friedman p < 0,05 antes | Después |
|---|---|---|
| Fresa | D3 | D3 |
| Lechuga | D3 | D3 |
| Carne de res | D3 | D3 (D4: p = 0,135, no significativo) |
| Pollo | D3 | **D2, D3 y D4** |

- **D3 sigue discriminando en los cuatro productos, y cambia el orden de las estrategias.** Antes el orden era E1 ≥ E3 > E2 en los cuatro productos. Ahora:
  - **fresa:** E3 (78,1 %) > E2 (68,9 %) ≈ E1 (62,3 %). E3 supera a E1 (p_Holm = 0,016) y a E2 (p < 0,001); E2 y E1 no difieren en valor (p = 0,685), pero E1 desperdicia el 26,7 %.
  - **pollo:** E3 (71,0 %) ≈ E2 (68,6 %) ≫ E1 (24,6 %, desperdicio del 70 %). E3 y E2 superan a E1 (p < 0,001), y E3 frente a E2 no es significativo (p = 0,135).
  - **carne de res:** E3 (85,8 %) ≥ E1 (81,5 %, desperdicio del 6,7 %) > E2 (69,1 %). E3 frente a E1 no es significativo (p = 0,5: solo 2 réplicas difieren).
  - **lechuga:** sin cambios en E1 y E2. E3 iguala a E1 en todas las réplicas (94,2 %), porque con "statu quo" el rechazo de "continuar" ya no desvía.
- **Pollo D2 y D4 discriminan por primera vez.** Con Q0 más bajo, la alerta de E2 salta en el retraso severo (D2, 16,7 % de desvíos) y en la falla de frío (D4, 33,3 %). Todos esos desvíos son **innecesarios** (100 %), y E2 pierde 3,9 pp en D2 y 7,9 pp en D4 frente a E1 y E3, que coinciden. El Friedman de D2 es significativo (p = 0,009), pero el par E2–E1 no lo es tras Holm (p = 0,188: solo 5 réplicas difieren). En D4 sí: p_Holm = 0,006 en E2–E1 y en E3–E2.
- **Res D4:** E2 desvía en 2 réplicas (6,7 %, innecesarios) y pierde 1,6 pp de media. No es significativo (Friedman p = 0,135).
- **D0 y D1** siguen sin decisión en los cuatro productos. **D2** es igual en fresa, lechuga y res. **D4** es igual en fresa y lechuga.
- **El desperdicio aparece en el diseño principal**, solo en E1 y solo en D3: fresa 26,7 %, res 6,7 % y pollo 70 %. E2 y E3 tienen desperdicio 0 en las 60 celdas. En desperdicio, el Friedman de D3 es significativo en fresa (p = 3·10⁻⁴; E2–E1 y E3–E1 con p_Holm = 0,023) y en pollo (p = 8·10⁻¹⁰; p_Holm = 1,5·10⁻⁵), y no lo es en res (p = 0,135).
- **El LMM** publica p en 7 filas: fresa, res y pollo D3; pollo D2 y D4; res D4; y lechuga D3, donde E3 = E1 en todas las réplicas y solo E2 difiere. Las otras 13 filas (antes 16) quedan sin p por varianza residual nula (FIX12).

## 4. Hipótesis con los datos nuevos (resumen; el detalle va en el informe final §5)

- **H1** (E2 y E3 recuperan más valor y desperdician menos que E1 en disrupción severa). **Apoyo parcial en el diseño principal, solo en D3:**
  - **E3:** recupera más que E1 en fresa (+15,7 pp en el LMM, p = 0,002; Wilcoxon p_Holm = 0,016) y en pollo (+46,5 pp, p < 0,001). En res, +4,3 pp no significativos. En lechuga, igual.
  - **E2:** solo en pollo (+44,1 pp). En lechuga (−24,6 pp) y en res (−12,4 pp) pierde frente a E1, y en fresa no difiere (+6,6 pp, p = 0,20).
  - **Desperdicio:** E2 y E3 desperdician menos que E1 en fresa y pollo (significativo) y en res (no significativo). En D2 (retraso severo) no hay diferencias en desperdicio.
- **H2** (E3 frente a E2 depende del escenario). **Sostenida en su primera parte con más fuerza que antes.** E3 supera a E2 donde la regla desvía de más:
  - en D3 de lechuga, res y fresa, en el 100 %, 93 % y 70 % de las réplicas;
  - en pollo D2 y D4, donde todos los desvíos de E2 son innecesarios.
  
  **La segunda parte se observa por primera vez dentro del diseño, pero acotada.** En D3, E2 supera a E3 en 7 réplicas de fresa, 2 de res y 7 de pollo, y nunca en lechuga. Hay tres mecanismos (§6):
  1. **El retardo de la decisión:** el supervisor desvía 2 h después de la alerta por falta de respuesta y E3 pierde 0,5–1,4 pp frente a E2.
  2. **El rechazo del desvío seguido del escalamiento por segundo rechazo:** pierde 1–9 pp.
  3. **Un desvío tardío:** el agente recomienda continuar, el bloqueo se alarga más de lo reportado y el desvío llega a las 13–46 h; pierde 4–12 pp.
  
  En ninguno de los casos la ventana se cierra: E3 no desperdicia nada.
- **H3** (exploratoria). **Pasa a tener variación que contrastar:** ver §5.

## 5. H3, T-43 y T-44 (paso 9)

| | Antes (T-36) | Después (T-46) |
|---|---|---|
| Campañas de 40 viajes (4 productos × 10 semillas) con tasa de acierto < 1 | 0 de 40 | **11 de 40** (fresa 7, pollo 4) |
| Errores del agente en los viajes con alerta | 0 de 384 | fresa 12 de 96 (12,5 %); pollo 7 de 137 (5,1 %); lechuga 0 de 96; res 0 de 102 |
| C final (media ± DE, 40 campañas) | 0,902 ± 0,089 | 0,869 ± 0,109 |
| C final con tasa = 1 / tasa < 1 | 0,902 / — | 0,902 / **0,784** |
| Spearman (tasa de acierto, C final) | no calculable (sin variación) | **ρ = 0,49 (p = 0,0015)** en las 40 campañas; ρ = 0,60 (p = 0,006) en fresa y pollo |
| Errores ex post del agente en el factorial (E3) | 1 de 120 corridas con recomendación (pollo/r17) | 3 de 137 (fresa r29, pollo r28 y r29) |

**¿Es H3 contrastable ahora?** Lo es de forma **exploratoria y descriptiva**. Las campañas de fresa y pollo tienen errores del agente, la tasa de acierto varía entre 0,73 y 1,0, y el nivel final de C la sigue: correlación positiva, y 0,78 frente a 0,90 en las campañas sin errores. Es lo que plantea H3. Tiene tres límites que **no se resuelven aquí**:
1. **Definición de A_n (T-43, sigue abierta; no se cierra en T-46).** A_n juzga la recomendación con la duración real (§3.6). Parte de los «errores» pueden ser recomendaciones correctas con la información disponible al decidir; en la exploración de T-36, 66 de 121 lo eran. El contraste de H3 depende de esa decisión del equipo.
2. **Campañas con margen estrecho (T-44).** El nuevo rango de Q0 produce, en parte, lo que T-44 pedía: margen estrecho, con errores en fresa y pollo. Lechuga y res siguen sin errores, porque su margen es amplio, y las campañas siguen teniendo 40 viajes con el escenario muestreado por viaje. T-44 puede reducirse a decidir si con esto basta o si hacen falta más campañas o más viajes. **Decisión del equipo.**
3. **C_final no es solo función de la tasa.** También depende del orden de los aciertos y errores, y del número de viajes con alerta. La correlación es descriptiva; no hay un modelo de H3 ajustado.

## 6. Dónde E2 supera a E3 en D3 (detalle por réplica)

| Producto | Réplica | E2 / E3 / E1 (%) | Decisiones de E3 | Mecanismo |
|---|---|---|---|---|
| Fresa | 17 | 68,4 / 67,8 / 0,0 | supervisor desvía a las 5,73 h (alerta a las 3,73 h, sin respuesta en 2 h) | retardo de la decisión |
| Fresa | 25 | 68,7 / 60,3 / 0,0 | operador rechaza desviar (30,6 h); el supervisor desvía en el segundo rechazo (32,2 h) | rechazo + escalamiento |
| Fresa | 1, 19, 21, 23, 24 | ≈ 69 / 57–60 / 0,0 | continuar con el reporte de vía; desvío a las 33–46 h, cuando el cierre se alarga | desvío tardío por información |
| Res | 17 | 68,7 / 68,2 / 0,0 | supervisor desvía a las 5,73 h | retardo de la decisión |
| Res | 25 | 68,9 / 60,3 / 0,0 | rechazo y segundo rechazo (40,2 h) | rechazo + escalamiento |
| Pollo | 1, 13, 17, 26 | ≈ 68 / 67,2–67,5 / 0,0 | desvío a las 5,7–6,8 h (supervisor u operador) | retardo de la decisión |
| Pollo | 3 | 68,7 / 65,0 / 0,0 | desvío a las 13,5 h (segundo ciclo) | desvío tardío |
| Pollo | 6, 25 | 68,4–68,6 / 59,5–67,2 / 0,0 | rechazo y segundo rechazo | rechazo + escalamiento |

Fuente: `simular` con las semillas 42 + r del factorial (las mismas corridas que `factorial_celdas.csv`).

## 7. Otros parámetros que difieren del documento de ajustes (paso 10; **solo informe, no se cambió nada**)

Documento de referencia: «Ajustes metodológicos v1.0» del equipo (16-nov-2026), tabla de parámetros. El efecto se estimó con fresa y pollo, 30 réplicas y las semillas 42 + r, en el caso principal nuevo. La sobrescritura se aplica tanto a la dinámica como a la cinética nominal con que deciden E2 y E3. Script `paso10.py`, en el directorio temporal de la sesión, sin escribir en el repositorio.

| Parámetro | DesvioLab | Documento de ajustes | Efecto estimado | Prioridad para decidir |
|---|---|---|---|---|
| Incertidumbre de `k_ref` | ±10 % (normal truncada, σ = 5 %) | **±20 % uniforme** | **Grande en D3.** Con k_ref × 0,8 / × 1,2, E1 en fresa recupera 81,6 / 24,7 % (base 62,3 %) y desperdicia 6,7 / 70 %; E3, 85,9 / 70,1 % (base 78,1 %); E2 no cambia (≈ 69 %). En pollo, E1 pasa a 62,4 / 10,6 % (base 24,6 %). Ampliar el rango aumenta la varianza de E1 y el número de réplicas en que el desvío es necesario. | **Alta**: es el parámetro que más mueve la frontera junto con Q0 |
| Incertidumbre de `Ea` | ±10 % (33,0–40,4 kJ/mol en fresa) | **U(32; 70,6) kJ/mol** (fresa) | **Solo en D4.** Con Ea = 70,6 kJ/mol, la fresa en D4 pasa de 95,1 a 92,2 % (sin alertas). En pollo (nominal 81,7) el valor de 70,6 no es comparable, porque el rango del documento es solo para fresa. Ea = 32 apenas cambia la fresa (95,4 %). | Media (no cambia decisiones en fresa) |
| Error del reporte de vía | ε ~ N(0; 0,2) truncada a ±0,5, aditivo: D̂ = D·(1 + ε) | **log-normal, σΔ = 0,3**: Δ̂ = Δ_rem·e^ε | **Ahora importa.** En la OAT nueva con ε fijo −0,4 / 0 / +0,4, E3 en fresa D3 da 78,0 / 80,5 / 72,5 %, y en pollo 66,1 / 72,0 / 68,5 % (antes, sin efecto). Un σ mayor y una cola log-normal producirían más errores del agente y bajarían E3 (y harían más contrastable H3). No se simuló la log-normal, porque cambiaría el orden de extracción si se implementara. | **Alta** (afecta a H2 y H3) |
| `C_0` | 0,5 fijo | **0,7**, U(0,5; 0,9) | **Casi nulo en el factorial** con "statu quo": con C_0 = 0,7 o 0,9, E3 en D3 da 78,1 % en fresa y 71,0–71,1 % en pollo (igual que con 0,5), porque los rechazos se corrigen con la re-consulta y el escalamiento (también E3 con C fija, `e3_confianza_fija.csv`: con "statu quo", el valor no depende de C). Sí cambia la trayectoria de C en las campañas (OAT: C final 0,46 / 0,66 / 0,87 con C_0 = 0,2 / 0,5 / 0,8, en 20 viajes). | Baja para H1–H2; media para H3 |
| `τ_H` nominal | 1 h (modo nominal), U(0,5; 3) en Monte Carlo | 1 h, U(0,5; 3) | Igual | — |
| Cuándo decide el operador | también cuando el agente recomienda continuar | **solo cuando recomienda desviar** | No estimado (cambia la lógica de E3, no un valor). Con "statu quo", rechazar «continuar» no cambia nada, así que el efecto esperado es pequeño, pero cambiaría el número de escalamientos y de decisiones registradas (y A_n). | Media (anotado en CLAUDE.md §6) |
| Repetición de la recomendación rechazada | solo si se cumple una condición de nueva decisión | **siempre** en t_{j+1} | No estimado. Repetir siempre aceleraría el segundo rechazo y el escalamiento; probablemente reduciría las pérdidas por «rechazo + escalamiento» de §6. | Media (anotado en CLAUDE.md §6) |
| `Q_d`, `α`, `τ_W`, `τ_C`, `τ_u`, `dt`, inicio y duración | iguales al documento | Q_d en sensibilidad 72–80 % (aquí 0,70–0,85); α en 0,5–0,9 (aquí 0,6–0,8) | Rango de la OAT algo distinto, mismos valores base | Baja |

## 8. Qué deben revisar Codex y Antigravity (punto de control)

**Codex (revisión y pruebas):**
1. `sim_core/disruptions.py`: el parámetro `rango_q0` usa la misma `u`, valida el rango y no toca `ConfigCorrida` ni el `run_id`.
2. `sim_core/experiments.py` y `sim_core/trust.py`: el paso de `rango_q0` y `rechazo` a `simular`.
3. `scripts/correr_experimentos.py`: los modos `--q0-recien-cosechado` y `--rechazo`, el paso 6 con las dos semánticas y la nota de la fig. 4 calculada a partir de los datos.
4. Pruebas ajustadas (`test_cinetica`, `test_vensim`, `test_e3`) y la nueva `test_q0_caso_principal.py`. La aserción relajada de `test_reapertura_solo_por_cambio_o_perdida` (cambio de reporte) es correcta según CLAUDE.md §6.
5. Que cada cifra del informe, el artículo y `PARA_EL_DOCENTE.md` coincida con los CSV de `datos/`.
6. La reproducción byte a byte de la evidencia (§1).

**Antigravity (E2E, `auditoria/PLAN_QA_E2E.md`):** los flujos que leen los datos exportados (Panel, Experimentos, Comparar, Sala con r007), con la API y sin ella. Concretamente:
- que Experimentos muestre desperdicio > 0 en E1/D3 de fresa, res y pollo, y diferencias en pollo D2 y D4;
- que la corrida ilustrativa `fresa-D3-E3-r007` cargue en la Sala;
- que no haya errores de consola.
