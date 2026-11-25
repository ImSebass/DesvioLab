# ¿Cuándo conviene desviar un lote perecedero? Simulación de estrategias de desvío automático y colaborativo humano–IA ante disrupciones viales

*When should a perishable load be diverted? Simulating automatic and human–AI collaborative diversion strategies under road disruptions*

**Autores:** Jorge Amilkar Bolívar Mora · Julio Sebastián Carrillo Reyes · Yarly Melitza Guerrero Berbesí · Jesus Enrique Duran (docente)
Semillero GIDAC, Grupo A&C, Facultad de Ingenierías y Arquitecturas, sede Villa del Rosario.

> **Borrador v0.6 (2026-11-25).** v0.6: sin afirmaciones absolutas sobre el desperdicio de E3 (3,3 % con "statu quo" en dos celdas de pérdida parcial) y lista exacta de las 28 celdas de pérdida total (verificación final). v0.5: conclusiones exactas de H1 (rechazada en el diseño; apoyo descriptivo en 31 de 48 celdas de la exploración), H2 (parcial) y H3 (no contrastada), tras la verificación de Codex (lote 4b). v0.4: errores del agente evaluados ex post (informe §4.8). Resultados regenerados en T-36 con la re-consulta de E3 tras un rechazo (L10 resuelta, T-03), la incertidumbre cinética muestreada por réplica (t34b) y la semilla canónica 42 + r (T-02). Qué cambió y por qué: informe final §4.7. Antes de someterlo:
> - completar el estado del arte con la revisión PRISMA;
> - calibrar el agente con un LLM real;
> - ajustar el formato a la plantilla de la revista.

---

## Resumen

**Contexto.** Las disrupciones viales prolongan el tránsito de los perecederos y pueden forzar su rechazo en destino. La Industria 5.0 propone que la automatización apoye al humano en lugar de reemplazarlo, pero hay poca evidencia cuantitativa sobre cuándo ese apoyo mejora la decisión de desviar un lote a un mercado secundario.

**Método.** Se construyó un modelo de dinámica de sistemas del transporte refrigerado de un lote por el corredor Cúcuta–Pamplona–Bucaramanga (Colombia):
- calidad con cinética de primer orden y Arrhenius;
- capacidad vial variable;
- opción de desvío a un mayorista que paga el 70 %.

Se compararon tres estrategias: rígida (E1), desvío automático por umbral (E2, Industria 4.0) y desvío colaborativo con un agente de recomendación y un operador con confianza dinámica (E3, Industria 5.0). El diseño factorial fue de 3 estrategias × 5 escenarios × 4 productos (fresa, lechuga, carne de res y pollo) × 30 réplicas con números aleatorios comunes, analizado con las pruebas de Friedman y Wilcoxon-Holm y con modelos mixtos.

**Resultados.**
- En las 1 800 corridas no hubo desperdicio: la cadena de frío a 4 °C absorbe disrupciones de hasta 45 h.
- En el bloqueo total, E2 desvió el 100 % de los lotes sin necesidad y perdió entre 12 y 25 puntos de valor recuperado frente a E1 (p < 10⁻⁷).
- E3 superó a E2 en el 80–83 % de las réplicas, pero no a E1. Si rechazar la recomendación significa mantener el destino, E3 iguala a E1 en tres productos; en pollo queda 0,3 pp por debajo por un único error del agente, causado por un reporte de vía que sobrestimó el cierre.
- En una exploración adicional con menor calidad inicial o bloqueos más largos, E1 perdió el lote completo en 28 de 48 combinaciones; en ellas E2 recuperó cerca del 69 % y E3 entre el 64 y el 70 %, sin desperdicio.

**Conclusión.** El desvío solo crea valor cuando el lote no sería aceptado en destino. La regla automática falla por extrapolar la capacidad instantánea de la vía. La colaboración humano–IA evita los desvíos innecesarios y, si el protocolo vuelve a consultar tras un rechazo, solo cede frente a la regla el tiempo que tarda la decisión: su aporte depende de calibrar la confianza y de ese diseño del protocolo.

**Palabras clave:** dinámica de sistemas; cadena de frío; resiliencia; Industria 5.0; humano en el lazo; desvío de rutas.

---

## 1. Introducción

En Colombia se pierden o desperdician 9,76 millones de toneladas de alimentos al año, de las cuales el 20,6 % ocurre en la distribución (DNP, 2024). En corredores de montaña como Cúcuta–Pamplona–Bucaramanga, los deslizamientos y bloqueos interrumpen el tránsito durante horas o días (El Tiempo, 2023; Vanguardia, 2024). Ante un cierre, el transportista de un lote perecedero puede esperar o desviarse a un mercado secundario que paga menos.

La logística inteligente propone asignar los lotes según su vida útil remanente (Jedermann et al., 2014), pero redirigir a mercados locales no siempre aumenta el valor neto (Zomer y Bhoraskar, 2021). A su vez, las reglas automáticas pueden reaccionar rápido sin contexto, y las falsas alarmas erosionan la confianza en la automatización (Parasuraman y Riley, 1997; Lee y See, 2004). La Industria 5.0 plantea un esquema intermedio: la máquina sugiere y el humano decide (Breque et al., 2021; Parasuraman et al., 2000).

Este trabajo pregunta **en qué condiciones, y para qué productos, el desvío —automático o colaborativo— mejora la resiliencia y reduce el desperdicio**. Se contrastan tres hipótesis:
- **H1:** las estrategias adaptativas superan a la rígida en disrupción severa.
- **H2:** la colaborativa supera a la automática donde la regla desvía innecesariamente, y queda por debajo donde el retardo humano cierra la ventana de desvío.
- **H3:** la confianza del operador converge a un nivel que depende del acierto del agente.

## 2. Modelo

**Sistema.** Un camión refrigerado con un lote de I0 = 1 000 kg sale de Cúcuta hacia Bucaramanga (L = 200 km, v0 = 30 km/h). Pamplona (km 80) es el mercado secundario. Las disrupciones afectan solo el tramo Pamplona–Bucaramanga, de modo que Pamplona siempre es alcanzable.

**Calidad.**

$$\frac{dQ}{dt}=-k(T)\,Q,\qquad k(T)=k_{ref}\exp\!\left[\frac{E_a}{R_g}\left(\frac{1}{T_{ref}}-\frac{1}{T}\right)\right]$$

T_ref = 4 °C. Los parámetros (Tabla 1) se ajustaron a vidas útiles de la literatura con R² de 0,980 a 0,999, usando la convención k_ref = ln 2 / vida útil, es decir, la vida útil equivale a Q = 0,5.

**Tabla 1.** Parámetros cinéticos.

| Producto | Ea (kJ/mol) | k_ref (h⁻¹) | Vida útil a 4 °C | Fuente |
|---|---|---|---|---|
| Fresa | 36,7 | 0,00400 | 7,2 d | Yan et al. (2015) |
| Lechuga Iceberg | 59,5 | 0,00139 | 20,8 d | Torres-Sánchez et al. (2020) |
| Carne de res molida (MAP) | 87,9 | 0,00325 | 8,9 d | Limbo et al. (2010) |
| Pechuga de pollo | 81,7 | 0,00499 | 5,8 d | Yimenu et al. (2019) |

**Inventario y aceptación.** Los flujos de entrega, desvío y pérdida descargan el inventario al llegar a cada destino, con τ_u = 1 h. El lote se rechaza si llega a Bucaramanga con Q < 0,70 o si Q < 0,50 en cualquier momento. Los co-flujos S_E y S_R acumulan la calidad entregada.

**Calidad estimada al arribo.** La estimación natural, Q_est = Q·exp(−k·τ_rem) con τ_rem = (L_P − X)⁺/v0 + (L − max(X, L_P))/(v0·c), no está definida en un bloqueo total (c = 0). Se adopta el límite c → 0⁺ de forma explícita (τ_rem = +∞, Q_est = 0), sin evaluar 1/c.

**Estrategias.**
- **E1** conserva el destino.
- **E2** desvía en cuanto Q_est < Q_d = 0,75.
- **E3**, ante una alerta, invoca a un agente que compara el valor esperado de continuar (Q_est,rep si es ≥ 0,70, calculado con la duración reportada del cierre, D̂ = D(1 + ε)) con el de desviar (0,70·Q_Pamplona). Tras un retardo τ_H ~ U(0,5; 3) h, el operador acepta la recomendación con probabilidad igual a su confianza C. Si no responde en 2 h o el camión está a menos de 10 km de Pamplona, decide el supervisor, que aplica la recomendación. Mientras la alerta siga activa, el agente se reinvoca como máximo una vez por hora y abre una nueva decisión si cambia la recomendación o el reporte, o si continuar ya no tiene valor y desviar sí. Si el operador rechaza, ejecuta la acción contraria (caso base) o mantiene el destino original ("statu quo", análisis de sensibilidad); un segundo rechazo consecutivo de la misma recomendación pasa al supervisor.
- Entre viajes, C_{n+1} = C_n + λ(A_n − C_n), con λ = 1 − e^{−1/τ_C}, donde A_n indica si la recomendación fue la mejor con la duración real.

**Indicadores.**
- Valor recuperado: VR = 100·(S_E + α·S_R)/(I0·Q0).
- Desperdicio: 100·W/I0.
- Pérdida de calidad: Q0 − Q_m.
- Índice de resiliencia (Bruneau et al., 2003; Cimellaro et al., 2010): IR = (1/t_f)∫ P(t)/P0 dt, donde P es el valor del inventario conservado.

**Implementación y verificación.** El modelo se implementó en Python con RK4 (dt = 0,25 h) y eventos localizados por bisección. Supera 302 de 303 pruebas automáticas (la restante, el contraste con Vensim, queda en espera del modelo de referencia): balance de masa (< 10⁻⁹ I0), condiciones extremas, reproducción de la vida útil (±1 %), convergencia al reducir el paso (< 1 %) y reproducibilidad exacta (Barlas, 1996; Sterman, 2000). En las réplicas, el agente de E3 es un sustituto por reglas con el mismo contrato JSON que el agente LLM.

## 3. Diseño experimental

- **Escenarios:** D0 normal; D1, c = 0,6 durante 12 h; D2, c = 0,3 durante 24 h; D3, c = 0 durante 36 h; D4, 15 °C durante 8 h.
- **Variación entre réplicas:** el inicio sigue U(0, 4) h y la duración varía ±25 %.
- **Incertidumbre:** k_ref y Ea con z ~ N(0; 0,05) truncada a ±10 %, un valor por réplica (el lote usa el valor muestreado y las estrategias deciden con el nominal), Q0 ~ U(0,95; 1), ε ~ N(0; 0,2) y τ_H.
- **Números aleatorios comunes:** la semilla 42 + r se comparte entre estrategias.
- **Análisis por escenario:** prueba de Friedman (α = 0,05), Wilcoxon pareado con corrección de Holm y r de rango biserial, y modelo mixto valor ~ estrategia + (1 | réplica).
- **Análisis complementarios:**
  - campaña de confianza de 40 viajes;
  - sensibilidad OAT;
  - E3 con las dos semánticas del rechazo;
  - una exploración adicional (Q0 ∈ {1; 0,9; 0,8; 0,75} × duración del bloqueo ∈ {36, 72, 120} h, con horizonte de 200 h), declarada como ajena al diseño inicial.

## 4. Resultados

### 4.1 Diseño principal

En las 1 800 corridas el desperdicio fue 0 %. En D1, D2 y D4 nunca se activó la alerta y las tres estrategias fueron idénticas réplica a réplica. Solo D3 las diferenció (Tabla 2, Figura 1).

**Tabla 2.** D3, valor recuperado medio [IC 95 %] y pruebas.

| Producto | E1 | E2 | E3 | E2 vs E1 (p_Holm; r) | E3 vs E2 (p_Holm; % réplicas que gana E3) | E3 − E1, modelo mixto (pp; p) |
|---|---|---|---|---|---|---|
| Fresa | 84,3 [83,5; 85,2] | 68,9 [68,8; 69,0] | 81,9 [79,5; 84,3] | 10⁻⁸; 1,0 | 1,5·10⁻⁷; 83 % | −2,4; 0,008 |
| Lechuga | 94,2 [93,9; 94,6] | 69,6 [69,6; 69,6] | 90,2 [86,7; 93,7] | 10⁻⁸; 1,0 | 1,5·10⁻⁷; 83 % | −4,0; 0,004 |
| Carne de res | 87,1 [86,4; 87,8] | 69,1 [69,0; 69,2] | 84,2 [81,5; 86,9] | 10⁻⁸; 1,0 | 1,5·10⁻⁷; 83 % | −2,9; 0,006 |
| Pollo | 80,9 [79,9; 81,9] | 68,6 [68,5; 68,7] | 78,7 [76,5; 80,8] | 10⁻⁸; 1,0 | 4,2·10⁻⁷; 80 % | −2,2; 0,008 |

*Friedman en D3: χ² = 47,4 (W = 0,79) para fresa, lechuga y res; χ² = 44,3 (W = 0,74) para pollo; p ≤ 2·10⁻¹⁰.*

- **E2:** desvió el 100 % de los lotes, y en todos los casos el desvío fue innecesario. Con c = 0, la estimación da Q_est = 0.
- **E3:** el agente recomendó continuar en 119 de los 120 casos con alerta, lo cual era correcto. En el restante (pollo, réplica 17) un reporte de vía que sobrestimó la duración del cierre en un 38 % lo llevó a recomendar desviar, y el supervisor aplicó esa recomendación. De los 21 desvíos de E3 (17–20 % por producto), 20 corresponden a rechazos del operador con C = 0,5 y 1 a ese error del agente.
- **E3 con confianza fija:** con C → 1, E3 iguala a E1 en fresa, lechuga y res (fresa 84,3 %); en pollo queda 0,3 pp por debajo por el error del agente en la réplica 17.
- **E3 con rechazo "statu quo":** iguala a E1 réplica a réplica en fresa, lechuga y res (84,3; 94,2; 87,1 %) y queda a 0,3 pp en pollo (la réplica 17). Supera a E2 en el 97–100 % de las réplicas (p_Holm < 10⁻⁷).
- **Índice de resiliencia (fresa):** E1 0,889, E3 0,858 y E2 0,697.

### 4.2 Confianza

En las campañas, el agente acertó en los 384 viajes con alerta (todos en D3); en el diseño principal, en 119 de 120. La confianza pasó de 0,50 a 0,90 ± 0,09 en 40 viajes (10 semillas) y creció de forma escalonada, porque solo los viajes con alerta la actualizan.

### 4.3 Sensibilidad

- **Precio relativo α:** gobierna el valor de E2 (59–79 % para α de 0,6 a 0,8) y apenas afecta a E3.
- **Paso de integración:** dt no alteró los indicadores.
- **Retardo humano τ_H:** un τ_H mayor mejoró a E3 porque activa el escalamiento al supervisor, que aplica la recomendación (correcta). Es un efecto del diseño del protocolo, no un beneficio del retardo.
- **Umbral Q_d (D3):** no afecta a E2, que con c = 0 desvía con cualquier umbral. Con Q0 = 0,78, E3 recupera 68,7–68,8 % con cualquier Q_d, a ≤ 0,3 pp de E2: la re-consulta tras un rechazo elimina la dependencia del umbral.
- **Cinética conocida:** que E2 y E3 decidan con la cinética del lote en lugar de la nominal no cambia el valor medio en D3 ni en D4, en ningún producto.

### 4.4 Exploración: frontera del desvío

E1 pierde el 100 % del lote en 28 de 48 celdas:
- **fresa y pollo:** Q0 ≤ 0,80 con cualquier duración, Q0 = 0,90 con ≥ 72 h, o Q0 = 1 con 120 h;
- **res:** Q0 = 0,75, Q0 = 0,80 con ≥ 72 h, o cualquier Q0 con 120 h;
- **lechuga:** Q0 = 0,75 con ≥ 72 h, o Q0 = 0,80 con 120 h.

En esas celdas (Figura 2):
- E2 recupera entre el 68,6 y el 69,6 %, sin desperdicio.
- E3 desvía todos los lotes y recupera entre el 65,7 y el 69,6 % con rechazo "contraria" y entre el 64,0 y el 69,5 % con "statu quo", sin desperdicio (0,4 y 0,7 pp de media por debajo de E2).

E3 queda algo por debajo de E2 por el tiempo de la decisión: la respuesta del operador, la consulta siguiente tras un rechazo o el escalamiento retrasan el desvío, mientras el lote pierde calidad. En las 17 celdas en que el lote llega aceptado, E3 con "statu quo" queda a ≤ 2,5 pp de E1 y siempre por encima de E2. La lechuga, que tiene la menor tasa de degradación, es la más robusta.

[Figura 1 — `figuras/fig3_valor_recuperado.png`] [Figura 2 — `figuras/fig7_frontera_desvio.png`]

## 5. Discusión

**Escala temporal.** Con la cadena de frío intacta, la escala de la degradación (1/k de 200 a 720 h a 4 °C) supera en un orden de magnitud a la de las disrupciones (8–45 h). Por eso la estrategia rígida no pierde producto en los escenarios planteados. El desvío solo se justifica cuando el margen de calidad al despacho ya es estrecho, lo cual coincide con la conclusión de Zomer y Bhoraskar (2021).

**Cuándo es óptimo continuar.** Con α = Q_min,E = 0,70, desviar vale como máximo 0,70, mientras que continuar vale al menos 0,70 si el lote se acepta. Luego continuar es óptimo siempre que el lote vaya a ser aceptado, y **la decisión se reduce a predecir la aceptación en destino**. La regla de Industria 4.0 falla porque la estimación con la capacidad instantánea es pesimista ante un cierre total: genera falsas alarmas sistemáticas, el mecanismo que conduce al desuso de la automatización (Parasuraman y Riley, 1997).

**Lo que aporta la colaboración.** El agente, que usa la duración reportada, eligió bien en 119 de 120 casos del diseño; el error restante muestra que la calidad del reporte de vía limita al agente. Las brechas de E3 provienen sobre todo del modelo de operador. En el diseño principal, rechazar "continuar" causa desvíos innecesarios; con "statu quo" la brecha frente a E1 desaparece. Donde desviar es necesario, un protocolo que vuelve a consultar cuando la decisión previa conduce a una pérdida, y escala el segundo rechazo, evita que el lote llegue a su rechazo en destino: sin esa regla, E3 perdía entre 2 y 16 pp frente a E2 y desperdiciaba hasta el 20 % del lote; con ella, solo el tiempo de la decisión (0,4–0,7 pp de media). El beneficio de la Industria 5.0 depende entonces de calibrar la confianza (Lee y See, 2004) y de ese diseño del protocolo, y no de la mera presencia del humano.

**Hipótesis.**
- **H1: se rechaza en el diseño principal.** En los cinco escenarios de la propuesta no hay desperdicio y, en D3, E1 recupera más valor que E2 y E3. Tiene **apoyo descriptivo en la exploración** Q0 × duración: en **31 de 48 celdas**, E2 y las dos variantes de E3 recuperan más valor y desperdician menos que E1. Son las 28 celdas en que E1 pierde el lote completo y las 3 con pérdida parcial (res Q0 = 0,80 y 36 h, res 0,90 y 72 h, pollo 1,00 y 72 h). En las 17 restantes E1 es la mejor.
- **H2: sostenida parcialmente.** La brecha de rendimiento se observa. E3 supera a E2 donde la regla desvía de más (D3: en el 80–83 % de las réplicas con rechazo "contraria" y en el 97–100 % con "statu quo"). Queda por debajo de E2 donde desviar es necesario (exploración: 0,4–0,7 pp de media, hasta 5,2 pp), una brecha compatible con la pérdida de calidad durante la espera de la decisión. **El cierre de la ventana de desvío por el retardo humano no se observa:** en las 28 celdas de pérdida total, E3 desvía todos los lotes, llega a Pamplona y no desperdicia, con las dos semánticas del rechazo. La única excepción al desperdicio nulo está en dos celdas de pérdida parcial con rechazo "statu quo" (res Q0 = 0,80 y 36 h, res 0,90 y 72 h): un 3,33 % de desperdicio, de la réplica 11. El agente recomendó desviar al final del bloqueo, el operador lo rechazó y el camión siguió a Bucaramanga y llegó con Q < 0,70. Es un rechazo, no un cierre de la ventana hacia Pamplona.
- **H3: no contrastada.** La confianza converge como predice la ecuación (12), pero el agente no falló en ninguno de los 384 viajes con alerta de las campañas y solo en 1 de 120 corridas del diseño, así que la tasa de acierto no varía lo suficiente para relacionarla con el nivel de convergencia. En la exploración el agente sí falla (8,4 %, informe §4.8); contrastar H3 requiere decidir la definición de A_n y campañas con margen estrecho.

**Limitaciones.**
- Agente sustituto en lugar de LLM, con calibración pendiente.
- Regla de re-consulta y escalamiento tras el segundo rechazo como supuesto, por validar con operadores.
- Semántica del rechazo no calibrada (se reportan ambas).
- Agente con muy pocos errores en las condiciones del diseño (1 de 120), lo que impide contrastar H3; el acierto A_n se juzga con la duración real, de modo que penaliza recomendaciones correctas con la información del momento.
- Sin costo de desvío.
- Aceptación con umbral duro.
- Contraste con Vensim y sesiones con operadores pendientes.

## 6. Conclusiones

1. En el corredor estudiado, con la cadena de frío intacta, esperar es mejor que desviar para disrupciones de hasta 45 h en los cuatro productos.
2. Un desvío automático por umbral de calidad estimada destruye entre 12 y 25 puntos de valor ante un bloqueo total, porque confunde "vía cerrada" con "lote perdido".
3. Un agente que incorpora la duración reportada del cierre evita esos desvíos. Su valor práctico depende de que la confianza del operador esté calibrada y de que el protocolo vuelva a consultar tras un rechazo; con esa regla, la colaboración queda a menos de 1 pp de media de la regla automática cuando desviar es necesario.
4. El desvío solo crea valor cuando el lote no sería aceptado en destino. Los sistemas de apoyo deberían estimar y comunicar esa probabilidad.

## Referencias

Barlas, Y. (1996). Formal aspects of model validity and validation in system dynamics. *System Dynamics Review, 12*(3), 183–210.
Breque, M., De Nul, L., & Petridis, A. (2021). *Industry 5.0: Towards a sustainable, human-centric and resilient European industry*. Comisión Europea. https://doi.org/10.2777/308407
Bruneau, M., et al. (2003). A framework to quantitatively assess and enhance the seismic resilience of communities. *Earthquake Spectra, 19*(4), 733–752. https://doi.org/10.1193/1.1623497
Cimellaro, G. P., Reinhorn, A. M., & Bruneau, M. (2010). Framework for analytical quantification of disaster resilience. *Engineering Structures, 32*, 3639–3649. https://doi.org/10.1016/j.engstruct.2010.08.008
Departamento Nacional de Planeación. (2024, 19 de diciembre). *El DNP se une con las centrales de abastos…* https://dnp.gov.co
El Tiempo. (2023, 21 de febrero). *Bloqueos paralizan vía entre Cúcuta y Bucaramanga*.
Jedermann, R., Nicometo, M., Uysal, I., & Lang, W. (2014). Reducing food losses by intelligent food logistics. *Phil. Trans. R. Soc. A, 372*, 20130302. https://doi.org/10.1098/rsta.2013.0302
Lee, J. D., & See, K. A. (2004). Trust in automation: Designing for appropriate reliance. *Human Factors, 46*(1), 50–80. https://doi.org/10.1518/hfes.46.1.50_30392
Limbo, S., et al. (2010). Evaluation and predictive modeling of shelf life of minced beef stored in high-oxygen modified atmosphere packaging at different temperatures. *Meat Science, 84*(1), 129–136.
Parasuraman, R., & Riley, V. (1997). Humans and automation: Use, misuse, disuse, abuse. *Human Factors, 39*(2), 230–253. https://doi.org/10.1518/001872097778543886
Parasuraman, R., Sheridan, T. B., & Wickens, C. D. (2000). A model for types and levels of human interaction with automation. *IEEE Trans. SMC-A, 30*(3), 286–297. https://doi.org/10.1109/3468.844354
Sterman, J. D. (2000). *Business dynamics*. Irwin/McGraw-Hill.
Torres-Sánchez, R., et al. (2020). Real-time monitoring system for shelf life estimation of fruit and vegetables. *Sensors, 20*(7), 1860. https://doi.org/10.3390/s20071860
Vanguardia. (2024, 12 de noviembre). *Alerta por lluvias: se registran deslizamientos en la vía Bucaramanga–Pamplona*.
Yan, C., Liu, S., Jia, L., et al. (2015). Efecto de diferentes temperaturas de almacenamiento sobre la tasa de respiración y la calidad de la fresa [en chino]. *Journal of Refrigeration, 36*(5), 37–42.
Yimenu, S. M., et al. (2019). Freshness-based real-time shelf-life estimation of packaged chicken meat under dynamic storage conditions. *Poultry Science, 98*(12), 6921–6930. https://doi.org/10.3382/ps/pez461
Zomer, G., & Bhoraskar, A. (2021). *D2.1 Business models, business and use cases of IoT-enabled QCL of perishables* (Informe TNO 2021 P12076). TNO.
