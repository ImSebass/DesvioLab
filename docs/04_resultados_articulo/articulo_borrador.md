# ¿Cuándo conviene desviar un lote perecedero? Simulación de estrategias de desvío automático y colaborativo humano–IA ante disrupciones viales

*When should a perishable load be diverted? Simulating automatic and human–AI collaborative diversion strategies under road disruptions*

**Autores:** Jorge Amilkar Bolívar Mora · Julio Sebastián Carrillo Reyes · Yarly Melitza Guerrero Berbesí · Jesus Enrique Duran (docente)
Semillero GIDAC, Grupo A&C, Facultad de Ingenierías y Arquitecturas, sede Villa del Rosario.

> **Borrador v0.9 (2026-12-08).** v0.9: resultados regenerados tras corregir dos defectos numéricos del integrador (el régimen de la vía dentro de las etapas de RK4 al cruzar Pamplona y el trapecio del IR en el salto del desvío; DL-09). El valor recuperado cambia como mucho 0,008 pp (solo D1 y D2) y el IR 0,0003; ninguna conclusión cambia, y en pollo D2 E1, E2R y E3 pasan a empatar exactamente (informe final §4.11). v0.8: cuatro estrategias con E2R (regla automática con reporte de vía), A_n ex ante, frontera de desvío ampliada como resultado principal, extensiones activables y valor ponderado (T-56 a T-58; informe final §4.10). v0.7: resultados regenerados en T-46 con el caso principal del documento de ajustes metodológicos del equipo (Q0 ~ U(0,80; 0,90) y rechazo «statu quo»); los resultados de v0.6 se conservan como evidencia y como sensibilidad «lote recién cosechado» (informe final §4.7 y §4.9). v0.6: sin afirmaciones absolutas sobre el desperdicio de E3 (3,3 % con "statu quo" en dos celdas de pérdida parcial) y lista exacta de las 28 celdas de pérdida total (verificación final). v0.5: conclusiones exactas de H1 (rechazada en el diseño; apoyo descriptivo en 31 de 48 celdas de la exploración), H2 (parcial) y H3 (no contrastada), tras la verificación de Codex (lote 4b). v0.4: errores del agente evaluados ex post (informe §4.8). Resultados regenerados en T-36 con la re-consulta de E3 tras un rechazo (L10 resuelta, T-03), la incertidumbre cinética muestreada por réplica (t34b) y la semilla canónica 42 + r (T-02). Qué cambió y por qué: informe final §4.7. Antes de someterlo:
> - completar el estado del arte con la revisión PRISMA;
> - si se activa la facturación, ejecutar la segunda calibración preregistrada (T-52, `gemini-4-carbon`), tras la primera no superada (T-49: gemini-3.1-flash-lite, 7/15, κ = 0);
> - ajustar el formato a la plantilla de la revista.

---

## Resumen

Las disrupciones viales prolongan el tránsito de los perecederos y pueden causar su rechazo en destino. Se construyó un modelo de dinámica de sistemas del transporte refrigerado de un lote por el corredor Cúcuta–Pamplona–Bucaramanga, con cinética de primer orden y Arrhenius, capacidad vial variable y la opción de desviar a un mayorista que paga el 70 %. Se compararon cuatro estrategias: rígida (E1), desvío automático por umbral (E2, Industria 4.0), la misma automatización con el reporte de duración del cierre (E2R) y colaborativa entre un agente y un operador con confianza dinámica (E3, Industria 5.0). El factorial fue de 4 estrategias × 5 escenarios × 4 productos × 30 réplicas, con una frontera adicional de calidad inicial × duración del bloqueo. Con lotes de 80–90 % de calidad, en el bloqueo total la estrategia rígida perdió el lote en el 26,7 % de las réplicas de fresa, el 6,7 % de res y el 70 % de pollo. E2 desvió todos los lotes, con desvíos innecesarios en el 73–100 % de las réplicas (30 % en pollo). E2R y E3 desviaron solo los lotes en riesgo y lograron el mayor valor medio en fresa, res y pollo, sin desperdicio. E3 nunca superó a E2R: el humano añadió 0–0,23 puntos de costo por el tiempo de decisión y los rechazos. La ventaja de la colaboración sobre la regla procede de la información del reporte de vía, no del humano en el circuito; el desvío solo crea valor cuando el lote no sería aceptado en destino.

*Palabras clave:* dinámica de sistemas, cadena de frío, resiliencia, Industria 5.0, humano en el lazo, desvío de rutas

## Abstract

Road disruptions lengthen the transit of perishable products and can lead to their rejection at destination. We built a system dynamics model of the refrigerated transport of one load along the Cúcuta–Pamplona–Bucaramanga corridor (Colombia), with first-order quality kinetics, Arrhenius temperature dependence, variable road capacity and the option of diverting to a wholesaler that pays 70 %. Four strategies were compared: rigid (E1), automatic threshold-based diversion (E2, Industry 4.0), the same automation using the reported closure duration (E2R), and collaborative diversion between an agent and an operator with dynamic trust (E3, Industry 5.0). The factorial design comprised 4 strategies × 5 scenarios × 4 products × 30 replicates, complemented by a frontier of initial quality × closure duration. With loads dispatched at 80–90 % quality, a total closure made the rigid strategy lose the load in 26.7 % of the strawberry replicates, 6.7 % of beef and 70 % of chicken. E2 diverted every load, unnecessarily in 73–100 % of the replicates (30 % for chicken). E2R and E3 diverted only the loads at risk and obtained the highest mean value for strawberry, beef and chicken, with no waste. E3 never outperformed E2R: the human added a cost of 0–0.23 points through decision time and rejections. The advantage of collaboration over the rule comes from the road report, not from the human in the loop; diversion only creates value when the load would not be accepted at destination.

*Keywords:* system dynamics, cold chain, resilience, Industry 5.0, human-in-the-loop, route diversion

## 1. Introducción

En Colombia se pierden o desperdician 9,76 millones de toneladas de alimentos al año, de las cuales el 20,6 % ocurre en la distribución (Departamento Nacional de Planeación [DNP], 2024). En corredores de montaña como Cúcuta–Pamplona–Bucaramanga, los deslizamientos y bloqueos interrumpen el tránsito durante horas o días (El Tiempo, 2023; Vanguardia, 2024). Ante un cierre, el transportista de un lote perecedero puede esperar o desviarse a un mercado secundario que paga menos.

La logística inteligente propone asignar los lotes según su vida útil remanente (Jedermann et al., 2014), pero redirigir a mercados locales no siempre aumenta el valor neto (Zomer y Bhoraskar, 2021). A su vez, las reglas automáticas pueden reaccionar rápido sin contexto, y las falsas alarmas erosionan la confianza en la automatización (Parasuraman y Riley, 1997; Lee y See, 2004). La Industria 5.0 plantea un esquema intermedio: la máquina sugiere y el humano decide (Breque et al., 2021; Parasuraman et al., 2000).

Este trabajo pregunta **en qué condiciones, y para qué productos, el desvío —automático o colaborativo— mejora la resiliencia y reduce el desperdicio**, y separa dos efectos que suelen confundirse: el de la **información** que usa la decisión y el del **humano** que la toma. Se contrastan tres hipótesis:
- **H1:** las estrategias adaptativas superan a la rígida en disrupción severa.
- **H2:** la colaborativa supera a la automática donde la regla desvía innecesariamente, y queda por debajo donde el retardo humano cierra la ventana de desvío.
- **H3:** la confianza del operador converge a un nivel que depende del acierto del agente.

## 2. Modelo

**Sistema.** Un camión refrigerado con un lote de I0 = 1 000 kg sale de Cúcuta hacia Bucaramanga (L = 200 km, v0 = 30 km/h). Pamplona (km 80) es el mercado secundario. Las disrupciones afectan solo el tramo Pamplona–Bucaramanga, de modo que Pamplona siempre es alcanzable.

**Calidad.**

$$\frac{dQ}{dt}=-k(T)\,Q \tag{1}$$

$$k(T)=k_{ref}\exp\!\left[\frac{E_a}{R_g}\left(\frac{1}{T_{ref}}-\frac{1}{T}\right)\right] \tag{2}$$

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
- **E2R** aplica, sin humano, la regla de valor esperado del agente de E3 (descrita a continuación) como máximo una vez por hora, y desvía en cuanto recomienda desviar. E2R − E2 mide el valor de la información y E3 − E2R, el del humano.
- **E3**, ante una alerta, invoca a un agente que compara el valor esperado de continuar (Q_est,rep si es ≥ 0,70, calculado con la duración reportada del cierre, D̂ = D(1 + ε)) con el de desviar (0,70·Q_Pamplona). Tras un retardo τ_H ~ U(0,5; 3) h, el operador acepta la recomendación con probabilidad igual a su confianza C. Si no responde en 2 h o el camión está a menos de 10 km de Pamplona, decide el supervisor, que aplica la recomendación. Mientras la alerta siga activa, el agente se reinvoca como máximo una vez por hora y abre una nueva decisión si cambia la recomendación o el reporte, o si continuar ya no tiene valor y desviar sí. Si el operador rechaza, mantiene el destino original («statu quo», caso base) o ejecuta la acción contraria (análisis de sensibilidad); un segundo rechazo consecutivo de la misma recomendación pasa al supervisor.
- Entre viajes, C_{n+1} = C_n + λ(A_n − C_n), con λ = 1 − e^{−1/τ_C}. A_n indica si la recomendación era la mejor **con la información disponible al recomendar** (ex ante): el valor esperado de cada acción se promedia sobre la incertidumbre del reporte (ε) y de la cinética, con una cuadratura determinista. El acierto juzgado con la duración real (ex post) se reporta para comparar.

**Indicadores.**
- Valor recuperado: VR = 100·(S_E + α·S_R)/(I0·Q0).
- Desperdicio: 100·W/I0.
- Pérdida de calidad: Q0 − Q_m.
- Índice de resiliencia (Bruneau et al., 2003; Cimellaro et al., 2010): IR = (1/t_f)∫ P(t)/P0 dt, donde P es el valor del inventario conservado. Se usa como indicador secundario, porque premia conservar valor durante el viaje aunque el lote se pierda al final.

**Implementación y verificación.** El modelo se implementó en Python con RK4 (dt = 0,25 h) y eventos localizados por bisección. Al 2026-12-08 supera las 547 pruebas automáticas que se ejecutan por defecto (de 556; las omitidas son la malla completa de convergencia, que pasa aparte, y el contraste con Vensim, que espera su CSV), entre ellas: balance de masa (< 10⁻⁹ I0), condiciones extremas, reproducción de la vida útil (±1 %), convergencia con dt, dt/2 y dt/4 (< 1 %), contraste con una integración independiente (`solve_ivp`) y reproducibilidad exacta (Barlas, 1996; Sterman, 2000). En las réplicas, el agente de E2R y E3 es un sustituto por reglas con el mismo contrato JSON que el agente LLM. La estructura del modelo se documenta también como diagrama de bloques equivalente a uno de Simulink.

## 3. Diseño experimental

- **Escenarios:** D0 normal; D1, c = 0,6 durante 12 h; D2, c = 0,3 durante 24 h; D3, c = 0 durante 36 h; D4, 15 °C durante 8 h.
- **Variación entre réplicas:** el inicio sigue U(0, 4) h y la duración varía ±25 %.
- **Incertidumbre:** k_ref y Ea con z ~ N(0; 0,05) truncada a ±10 %, un valor por réplica (el lote usa el valor muestreado y las estrategias deciden con el nominal), Q0 ~ U(0,80; 0,90) (el lote sale tras 1–2 días de cosecha y acopio), ε ~ N(0; 0,2) truncada a ±0,5 y τ_H.
- **Números aleatorios comunes:** la semilla 42 + r se comparte entre estrategias.
- **Análisis por escenario:** prueba de Friedman (α = 0,05, k = 4), Wilcoxon pareado con corrección de Holm sobre las 6 comparaciones y r de rango biserial, y modelo mixto valor ~ estrategia + (1 | réplica).
- **Frontera de desvío:** Q0 ∈ {1; 0,90; 0,85; 0,80; 0,75} × duración del bloqueo ∈ {24, 36, 72, 120} h × 4 productos, 30 réplicas por celda, horizonte de 200 h.
- **Análisis complementarios:**
  - campañas de confianza de 40 viajes (4 productos × 10 semillas);
  - sensibilidad OAT;
  - E3 con las dos semánticas del rechazo;
  - sensibilidad «lote recién cosechado» (Q0 ~ U(0,95; 1,00));
  - extensiones del modelo activadas una a una (inercia térmica, costo del desvío, capacidad del mercado secundario, aceptación logística y correlación cinética) y valor ponderado por escenario.

## 4. Resultados

### 4.1 Diseño principal

El desperdicio apareció solo en D3 y solo en E1. En D0 y D1 nunca se activó la alerta y las cuatro estrategias fueron idénticas réplica a réplica. En D2 y D4 ocurrió lo mismo, salvo en pollo (y en res D4): ahí E2 desvió en el 16,7 % (D2) y el 33,3 % (D4) de las réplicas, siempre sin necesidad, y perdió 3,9 y 7,9 pp frente a las demás. D3 diferenció a las estrategias en los cuatro productos (Tabla 2, Figura 1).

**Tabla 2.** D3, valor recuperado medio (%), desperdicio de E1 y pruebas (p_Holm sobre 6 comparaciones; entre paréntesis, % de réplicas en que gana la primera estrategia).

| Producto | E1 (desperdicio) | E2 | E2R | E3 | E2R − E2 (información) | E3 − E2R (humano) |
|---|---|---|---|---|---|---|
| Fresa | 62,3 (26,7 %) | 68,9 | 78,3 | 78,1 | 4·10⁻⁵ (70 %) | 0,031 (0 %) |
| Lechuga | 94,2 (0 %) | 69,6 | 94,2 | 94,2 | 1·10⁻⁸ (100 %) | 1,0 (idénticas) |
| Carne de res | 81,5 (6,7 %) | 69,1 | 85,8 | 85,8 | 4·10⁻⁸ (93 %) | 1,0 (0 %) |
| Pollo | 24,6 (70,0 %) | 68,6 | 71,2 | 71,0 | 0,055 (23 %) | 0,047 (0 %) |

*Modelo mixto en D3, efecto frente a E1 (pp): fresa E2 +6,6 (p = 0,13), E2R +16,0 y E3 +15,7 (p = 2·10⁻⁴); lechuga E2 −24,6 (p < 0,001), E2R y E3 0; res E2 −12,4 (p < 0,001), E2R y E3 +4,3 (p = 0,08); pollo E2 +44,1, E2R +46,6 y E3 +46,5 (p < 0,001).*

- **E2:** desvió el 100 % de los lotes (Q_est = 0 con c = 0). Sus desvíos fueron innecesarios en el 73 % de las réplicas de fresa, el 100 % de lechuga, el 93 % de res y el 30 % de pollo.
- **E2R y E3:** desviaron las mismas réplicas, el 30 % en fresa, el 0 % en lechuga, el 6,7 % en res y el 76,7 % en pollo, casi siempre por necesidad.
- **El humano:** E3 nunca superó a E2R en una réplica, y quedó por debajo en 16 de 120 (0,4–1,4 pp), por el tiempo de la decisión (respuesta del operador o escalamiento a las 2 h) o por rechazos seguidos del escalamiento al supervisor. En media, E3 − E2R fue −0,23 pp en fresa, −0,16 en pollo, −0,04 en res y 0 en lechuga.
- **E2R frente a E2:** E2 fue mejor en 10 de 120 réplicas, cuando el reporte subestimó el cierre o el lote estaba en el umbral y la regla con reporte esperó y desvió tarde (3,5–10,7 pp).
- **Semántica del rechazo:** con rechazo «contraria», E3 pierde 1,3–4,8 pp en D3 y queda 4–5 pp por debajo de E2R en fresa, lechuga y res. Con «statu quo», su valor casi no depende de la confianza fija C (≤ 0,03 pp).
- **Índice de resiliencia:** puede ordenar al revés que el valor recuperado. En fresa D3, E2 recupera más que E1 (68,9 frente a 62,3 %) pero tiene menor IR (0,697 frente a 0,812), porque E1 conserva valor en tránsito durante el bloqueo aunque el lote se rechace al llegar.

![Figura 1](figuras/fig3_valor_recuperado.png)

**Figura 1.** Valor recuperado medio (IC 95 %) por escenario, estrategia y producto.

### 4.2 Confianza

En las campañas de 40 viajes (4 productos × 10 semillas), el agente acertó ex ante en 427 de 431 viajes con alerta (ex post, en 412). Con la tasa de acierto casi constante, la confianza final dependió del número de viajes con alerta (Spearman ρ = 0,95), no de la tasa de acierto (ρ = 0,17; p = 0,28): C solo se actualiza en esos viajes y sube en casi todos.

### 4.3 Sensibilidad

- **Precio relativo α:** gobierna el valor de E2 (59–79 % para α de 0,6 a 0,8) y afecta menos a E3 (75–81 % en fresa).
- **Error del reporte de vía:** con ε fijo en −0,4 / 0 / +0,4, E3 recupera 78,0 / 80,5 / 72,5 % en fresa y 66,1 / 72,0 / 68,5 % en pollo. Es el parámetro que más afecta a E3.
- **Retardo humano τ_H:** con «statu quo», apenas cambia el valor de E3 (78,1–78,2 % en fresa).
- **Umbral Q_d (D3):** no afecta a E2, que con c = 0 desvía con cualquier umbral, ni a E3 (78,0–78,1 % en fresa).
- **Cinética conocida:** que E2 y E3 decidan con la cinética del lote en lugar de la nominal mejora el valor medio como máximo 0,81 pp (E2 en res D4).
- **Paso de integración:** con dt de 0,125 a 0,5 h, el valor recuperado no cambió y el IR cambió en el sexto decimal.
- **Lote recién cosechado (Q0 ~ U(0,95; 1,00)):** desaparece el dilema. E1 no pierde ningún lote, ninguna estrategia desperdicia y E2R y E3 igualan a E1 salvo en pollo (−0,3 pp); E2 desvía todos los lotes en D3 sin necesidad.
- **Extensiones:** la inercia térmica de la carga (τ_T = 3 h) elimina las falsas alarmas de E2 en la falla de frío (pollo: 80,7 → 92,7 %); un mayorista que solo compra 600 kg hace que E2 desperdicie el 40 % del lote en D3 y E2R y E3 hasta el 30,7 % en pollo; un costo de desvío del 5 % más 0,1 %/km resta 6,5 pp a E2 y hasta 5 pp a E2R y E3. Ninguna cambia el orden de las estrategias en D3.

### 4.4 Frontera del desvío

En 80 combinaciones de producto, calidad inicial (0,75 a 1) y duración del bloqueo (24 a 120 h), con 30 réplicas cada una, desviar conviene en 42: E1 pierde el lote entero en 38 y una parte en 4. Donde continuar conviene, E2R y E3 igualan a E1 en 30 de 38 celdas y quedan 0,5–2,5 pp por debajo en las demás; donde desviar conviene, quedan hasta 7,3 pp por debajo de E2. E2 recupera 68,6–69,6 % en todas las celdas. E3 nunca supera a E2R (0 a −2,3 pp) y desperdicia el 3,3 % en dos celdas de res, por un rechazo del operador (figura 2).

![Figura 2](figuras/fig7_frontera_desvio.png)

**Figura 2.** Valor recuperado según la calidad inicial y la duración del bloqueo (D3, 30 réplicas por celda, horizonte de 200 h).

## 5. Discusión

**Escala temporal y margen de calidad.** Con la cadena de frío intacta, la escala de la degradación (1/k de 200 a 720 h a 4 °C) supera en un orden de magnitud a la de las disrupciones (8–45 h). Por eso la pérdida del lote depende del margen de calidad con que sale. Con 80–90 % al despacho, el bloqueo total deja a la fresa, la res y el pollo cerca o por debajo del mínimo de aceptación. Con un lote recién cosechado (≥ 95 %), ninguna disrupción de la propuesta lo pone en riesgo. El desvío solo se justifica cuando ese margen es estrecho, lo cual coincide con la conclusión de Zomer y Bhoraskar (2021).

**Cuándo es óptimo continuar.** Con α = Q_min,E = 0,70, desviar vale como máximo 0,70, mientras que continuar vale al menos 0,70 si el lote se acepta. Luego continuar es óptimo siempre que el lote vaya a ser aceptado, y **la decisión se reduce a predecir la aceptación en destino**. La regla de Industria 4.0 falla porque la estimación con la capacidad instantánea es pesimista ante un cierre total y, con menos margen de calidad, ante retrasos y fallas de frío. Genera falsas alarmas sistemáticas, el mecanismo que conduce al desuso de la automatización (Parasuraman y Riley, 1997).

**Lo que aporta la información y lo que aporta el humano.** El agente, que usa la duración reportada, separa los lotes que llegarían de los que no. Pero E2R, que aplica la misma regla sin operador, logra lo mismo con menos demora: la ventaja de la colaboración sobre la regla de Industria 4.0 la aporta la información, no el humano. En este modelo el operador no sabe más que el agente, así que solo puede confirmar o retrasar la recomendación; su contribución posible —información propia sobre la vía o el comprador— no está modelada y es lo que deberían medir las sesiones con operadores. Con un protocolo que vuelve a consultar cuando la decisión previa lleva a una pérdida y escala el segundo rechazo, el valor de E3 casi no depende de la confianza del operador; la confianza calibrada importa para la carga de decisión y el número de escalamientos (Lee y See, 2004).

**Hipótesis.**
- **H1: apoyo parcial, solo en el bloqueo total.** E2R y E3 recuperan más valor que E1 en fresa (+16,0 y +15,7 pp; p = 2·10⁻⁴) y pollo (+46,6 y +46,5 pp; p < 0,001); en res la diferencia no es significativa y en lechuga son iguales. E2 supera a E1 solo en pollo. Las tres adaptativas desperdician menos que E1. En la frontera, E1 pierde el lote entero en 38 de 80 combinaciones.
- **H2: la primera parte se confirma, pero la explica la información.** E3 supera a E2 donde la regla desvía de más (70–100 % de las réplicas de D3 en fresa, res y lechuga, y en pollo D2 y D4), y E2R logra lo mismo sin humano. La segunda parte se observa como costo de tiempo: E3 queda por debajo de E2R de forma significativa en fresa y pollo (0,2 pp en media), aunque la ventana de desvío no se cierra (E3 no desperdicia).
- **H3: no contrastable en este diseño.** Juzgado ex ante, el agente casi nunca se equivoca, y la confianza final refleja cuántas veces se le consultó, no cuánto acierta. Contrastar H3 requiere un agente con más errores (por ejemplo, el LLM real) o reportes de vía menos fiables.

**Limitaciones.**
- Agente sustituto en lugar de LLM. La calibración con un LLM real (`gemini-3.1-flash-lite`, 15 casos estratificados, temperatura 0) dio un acuerdo de 7/15 (47 %) y κ = 0, por debajo del 80 % exigido: el modelo recomendó desviar en todos los casos y no usó la calidad proyectada con el reporte de vía. Los resultados de E2R y E3 son los de la regla de valor esperado, no los de un LLM. Una segunda calibración con `gemini-4-carbon` está preregistrada pero no se ejecutó (requiere facturación; unos USD 0,46).
- El operador simulado no aporta información propia; la regla de re-consulta, el escalamiento y la semántica del rechazo son supuestos por validar con operadores.
- Algunos rangos de incertidumbre (k_ref, Ea, error del reporte) son más estrechos que los del documento de ajustes del equipo.
- El costo del desvío, la capacidad del mercado secundario y la inercia térmica solo se estudian como sensibilidad; los pesos de los escenarios son ilustrativos.
- Aceptación con umbral duro.
- Contraste con Vensim, ejecución del modelo de Simulink y sesiones con operadores pendientes.
- Hallazgos de código abiertos de la revisión del lote 5 (entre ellos, el freno de costo de la calibración): no afectan a las cifras, pero deben corregirse antes de las sesiones con personas y de cualquier calibración pagada.

## 6. Conclusiones

1. En el corredor estudiado, con la cadena de frío intacta y un lote que sale con 80–90 % de calidad, solo el bloqueo total pone en riesgo la aceptación del lote; los retrasos y la falla de frío no.
2. Un desvío automático por umbral de calidad estimada no pierde lotes, pero desvía de más: confunde «vía cerrada» con «lote perdido».
3. Con la duración reportada del cierre, la misma automatización escoge por lote y logra el mayor valor medio en tres de los cuatro productos, sin desperdicio. En la frontera de desvío, esa regla queda cerca de la mejor estrategia en las 80 combinaciones estudiadas.
4. En este modelo, el humano en el circuito no añade valor a una recomendación bien informada: lo que separa a la Industria 5.0 de la 4.0 aquí es la información, y el papel del operador es de supervisión. Medir si los operadores reales aportan información propia es el siguiente paso.
5. El desvío solo crea valor cuando el lote no sería aceptado en destino. Los sistemas de apoyo deberían estimar y comunicar esa probabilidad junto con la vida útil remanente.

## Referencias

<!-- La lista se genera con scripts/generar_documentos.py a partir de docs/05_entregables/fuentes/referencias.md, con las obras citadas en este documento. -->
