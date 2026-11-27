# ¿Cuándo conviene desviar un lote perecedero? Simulación de estrategias de desvío automático y colaborativo humano–IA ante disrupciones viales

*When should a perishable load be diverted? Simulating automatic and human–AI collaborative diversion strategies under road disruptions*

**Autores:** Jorge Amilkar Bolívar Mora · Julio Sebastián Carrillo Reyes · Yarly Melitza Guerrero Berbesí · Jesus Enrique Duran (docente)
Semillero GIDAC, Grupo A&C, Facultad de Ingenierías y Arquitecturas, sede Villa del Rosario.

> **Borrador v0.7 (2026-11-26).** v0.7: resultados regenerados en T-46 con el caso principal del documento de ajustes metodológicos del equipo (Q0 ~ U(0,80; 0,90) y rechazo «statu quo»); los resultados de v0.6 se conservan como evidencia y como sensibilidad «lote recién cosechado» (informe final §4.7 y §4.9). v0.6: sin afirmaciones absolutas sobre el desperdicio de E3 (3,3 % con "statu quo" en dos celdas de pérdida parcial) y lista exacta de las 28 celdas de pérdida total (verificación final). v0.5: conclusiones exactas de H1 (rechazada en el diseño; apoyo descriptivo en 31 de 48 celdas de la exploración), H2 (parcial) y H3 (no contrastada), tras la verificación de Codex (lote 4b). v0.4: errores del agente evaluados ex post (informe §4.8). Resultados regenerados en T-36 con la re-consulta de E3 tras un rechazo (L10 resuelta, T-03), la incertidumbre cinética muestreada por réplica (t34b) y la semilla canónica 42 + r (T-02). Qué cambió y por qué: informe final §4.7. Antes de someterlo:
> - completar el estado del arte con la revisión PRISMA;
> - si se activa la facturación, ejecutar la segunda calibración preregistrada (T-52, `gemini-4-carbon`), tras la primera no superada (T-49: gemini-3.1-flash-lite, 7/15, κ = 0);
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
- Con un lote que sale con 80–90 % de calidad, el bloqueo total pone en riesgo la aceptación en destino: la estrategia rígida perdió el lote en el 26,7 % de las réplicas de fresa, el 6,7 % de res y el 70 % de pollo. E2 y E3 no desperdiciaron en ninguna corrida.
- En el bloqueo total, E2 desvió el 100 % de los lotes y recuperó ≈ 69 %; sus desvíos fueron innecesarios en el 73–100 % de las réplicas (30 % en pollo).
- E3 obtuvo el mayor valor medio en fresa (78,1 % frente a 68,9 % de E2 y 62,3 % de E1), res (85,8 %) y pollo (71,0 %), e igualó a E1 en lechuga (94,2 %). Superó a E2 en el 70–100 % de las réplicas de fresa, res y lechuga (p_Holm < 10⁻⁴) y a E1 en fresa y pollo (p_Holm ≤ 0,016).
- Con menor calidad inicial aparecieron falsas alarmas de E2 también en el retraso severo y la falla de frío del pollo (hasta 7,9 pp de pérdida, p_Holm = 0,006 en D4).
- En las campañas de confianza, el agente se equivocó ex post en 19 de 431 viajes con alerta, y la confianza final siguió a la tasa de acierto (ρ = 0,49; p = 0,0015).

**Conclusión.** El desvío solo crea valor cuando el lote no sería aceptado en destino. La regla automática falla por extrapolar la capacidad instantánea de la vía y desvía de más. La colaboración humano–IA escoge por lote: evita los desvíos innecesarios y desvía los que sí lo necesitan, con un costo acotado por el tiempo de la decisión, los rechazos del operador y los errores del reporte de vía.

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
- **E3**, ante una alerta, invoca a un agente que compara el valor esperado de continuar (Q_est,rep si es ≥ 0,70, calculado con la duración reportada del cierre, D̂ = D(1 + ε)) con el de desviar (0,70·Q_Pamplona). Tras un retardo τ_H ~ U(0,5; 3) h, el operador acepta la recomendación con probabilidad igual a su confianza C. Si no responde en 2 h o el camión está a menos de 10 km de Pamplona, decide el supervisor, que aplica la recomendación. Mientras la alerta siga activa, el agente se reinvoca como máximo una vez por hora y abre una nueva decisión si cambia la recomendación o el reporte, o si continuar ya no tiene valor y desviar sí. Si el operador rechaza, mantiene el destino original («statu quo», caso base) o ejecuta la acción contraria (análisis de sensibilidad); un segundo rechazo consecutivo de la misma recomendación pasa al supervisor.
- Entre viajes, C_{n+1} = C_n + λ(A_n − C_n), con λ = 1 − e^{−1/τ_C}, donde A_n indica si la recomendación fue la mejor con la duración real.

**Indicadores.**
- Valor recuperado: VR = 100·(S_E + α·S_R)/(I0·Q0).
- Desperdicio: 100·W/I0.
- Pérdida de calidad: Q0 − Q_m.
- Índice de resiliencia (Bruneau et al., 2003; Cimellaro et al., 2010): IR = (1/t_f)∫ P(t)/P0 dt, donde P es el valor del inventario conservado.

**Implementación y verificación.** El modelo se implementó en Python con RK4 (dt = 0,25 h) y eventos localizados por bisección. Supera 311 de 312 pruebas automáticas (la restante, el contraste con Vensim, queda en espera del modelo de referencia): balance de masa (< 10⁻⁹ I0), condiciones extremas, reproducción de la vida útil (±1 %), convergencia al reducir el paso (< 1 %) y reproducibilidad exacta (Barlas, 1996; Sterman, 2000). En las réplicas, el agente de E3 es un sustituto por reglas con el mismo contrato JSON que el agente LLM.

## 3. Diseño experimental

- **Escenarios:** D0 normal; D1, c = 0,6 durante 12 h; D2, c = 0,3 durante 24 h; D3, c = 0 durante 36 h; D4, 15 °C durante 8 h.
- **Variación entre réplicas:** el inicio sigue U(0, 4) h y la duración varía ±25 %.
- **Incertidumbre:** k_ref y Ea con z ~ N(0; 0,05) truncada a ±10 %, un valor por réplica (el lote usa el valor muestreado y las estrategias deciden con el nominal), Q0 ~ U(0,80; 0,90) (el lote sale tras 1–2 días de cosecha y acopio), ε ~ N(0; 0,2) truncada a ±0,5 y τ_H.
- **Números aleatorios comunes:** la semilla 42 + r se comparte entre estrategias.
- **Análisis por escenario:** prueba de Friedman (α = 0,05), Wilcoxon pareado con corrección de Holm y r de rango biserial, y modelo mixto valor ~ estrategia + (1 | réplica).
- **Análisis complementarios:**
  - campaña de confianza de 40 viajes;
  - sensibilidad OAT;
  - E3 con las dos semánticas del rechazo;
  - sensibilidad «lote recién cosechado» (Q0 ~ U(0,95; 1,00));
  - una exploración adicional (Q0 ∈ {1; 0,9; 0,8; 0,75} × duración del bloqueo ∈ {36, 72, 120} h, con horizonte de 200 h), declarada como ajena al diseño inicial.

## 4. Resultados

### 4.1 Diseño principal

El desperdicio apareció solo en D3 y solo en E1. En D0 y D1 nunca se activó la alerta y las tres estrategias fueron idénticas réplica a réplica. En D2 y D4 ocurrió lo mismo, salvo en pollo (y en res D4): ahí E2 desvió en el 16,7 % (D2) y el 33,3 % (D4) de las réplicas, siempre sin necesidad, y perdió 3,9 y 7,9 pp frente a E1 y E3. D3 diferenció a las estrategias en los cuatro productos (Tabla 2, Figura 1).

**Tabla 2.** D3, valor recuperado medio [IC 95 %], desperdicio de E1 y pruebas.

| Producto | E1 (desperdicio) | E2 | E3 | E3 vs E1 (p_Holm) | E3 vs E2 (p_Holm; % réplicas que gana E3) | Modelo mixto E2 − E1 / E3 − E1 (pp; p) |
|---|---|---|---|---|---|---|
| Fresa | 62,3 [48,0; 76,6] (26,7 %) | 68,9 [68,8; 69,0] | 78,1 [73,9; 82,2] | 0,016 | 3,3·10⁻⁵; 70 % | +6,6; 0,20 / +15,7; 0,002 |
| Lechuga | 94,2 [93,9; 94,6] (0 %) | 69,6 [69,6; 69,6] | 94,2 [93,9; 94,6] | 1,0 | 10⁻⁸; 100 % | −24,6; < 0,001 / 0,0; 1,0 |
| Carne de res | 81,5 [73,2; 89,8] (6,7 %) | 69,1 [69,0; 69,2] | 85,8 [83,5; 88,1] | 0,5 | 3·10⁻⁸; 93 % | −12,4; < 0,001 / +4,3; 0,15 |
| Pollo | 24,6 [10,3; 38,8] (70,0 %) | 68,6 [68,5; 68,7] | 71,0 [68,7; 73,3] | 3,6·10⁻⁶ | 0,135; 23 % | +44,1; < 0,001 / +46,5; < 0,001 |

*Friedman en D3: χ² = 13,1 (W = 0,22; p = 0,0014) en fresa, 60,0 (W = 1,0) en lechuga, 44,2 (W = 0,74) en res y 15,1 (W = 0,25; p = 5·10⁻⁴) en pollo. La W baja de fresa y pollo refleja que el orden de las estrategias cambia de una réplica a otra.*

- **E2:** desvió el 100 % de los lotes (Q_est = 0 con c = 0). Acertó solo donde el lote de E1 se perdía: sus desvíos fueron innecesarios en el 73 % de las réplicas de fresa, el 100 % de lechuga, el 93 % de res y el 30 % de pollo.
- **E3:** desvió el 30 % de los lotes en fresa, el 0 % en lechuga, el 6,7 % en res y el 76,7 % en pollo; casi todos esos desvíos eran necesarios. Los innecesarios (1 en fresa y 2 en pollo) son los tres errores ex post del agente, causados por reportes de vía que sobrestimaron el cierre (ε = +0,37 a +0,43).
- **E3 frente a E2:** E2 fue mejor en 16 de 120 réplicas, por el retardo de la decisión (0,5–1,4 pp), un rechazo seguido del escalamiento al supervisor (1–9 pp) o un desvío tardío cuando el cierre se alargó más de lo reportado (4–12 pp).
- **Semántica del rechazo:** con rechazo «contraria», E3 pierde 1,3–4,8 pp en D3, deja de superar a E1 en fresa (p = 0,209) y queda igual a E2 en pollo (p = 0,910). Con «statu quo», su valor no depende de la confianza fija C: la re-consulta y el escalamiento corrigen los rechazos.
- **Índice de resiliencia (fresa):** E3 0,849, E1 0,812 y E2 0,697.

### 4.2 Confianza

En las campañas de 40 viajes (4 productos × 10 semillas), el agente se equivocó ex post en 12 de 96 viajes con alerta en fresa y en 7 de 137 en pollo; no se equivocó en lechuga ni en res. La tasa de acierto fue menor que 1 en 11 de las 40 campañas. La confianza final fue de 0,90 en las campañas sin errores y de 0,78 en las que tuvieron errores (Spearman entre tasa de acierto y confianza final: ρ = 0,49; p = 0,0015). La confianza crece de forma escalonada, porque solo los viajes con alerta la actualizan, y baja tras cada error.

### 4.3 Sensibilidad

- **Precio relativo α:** gobierna el valor de E2 (59–79 % para α de 0,6 a 0,8) y afecta menos a E3 (75–81 % en fresa).
- **Error del reporte de vía:** con ε fijo en −0,4 / 0 / +0,4, E3 recupera 78,0 / 80,5 / 72,5 % en fresa y 66,1 / 72,0 / 68,5 % en pollo. Es el parámetro que más afecta a E3.
- **Retardo humano τ_H:** con «statu quo», apenas cambia el valor de E3 (78,1–78,2 % en fresa).
- **Umbral Q_d (D3):** no afecta a E2, que con c = 0 desvía con cualquier umbral, ni a E3 (78,0–78,1 % en fresa).
- **Cinética conocida:** que E2 y E3 decidan con la cinética del lote en lugar de la nominal mejora el valor medio en ≤ 0,8 pp.
- **Paso de integración:** dt no alteró los indicadores.
- **Lote recién cosechado (Q0 ~ U(0,95; 1,00)):** desaparece el dilema. E1 no pierde ningún lote, E3 la iguala en fresa, lechuga y res (y queda 0,4 pp por debajo en pollo) y E2 desvía el 100 % sin necesidad.

### 4.4 Exploración: frontera del desvío

La exploración fija Q0 en cada celda; muestra por qué el rango de 0,80–0,90 del caso principal crea un dilema. E1 pierde el 100 % del lote en 28 de 48 celdas:
- **fresa y pollo:** Q0 ≤ 0,80 con cualquier duración, Q0 = 0,90 con ≥ 72 h, o Q0 = 1 con 120 h;
- **res:** Q0 = 0,75, Q0 = 0,80 con ≥ 72 h, o cualquier Q0 con 120 h;
- **lechuga:** Q0 = 0,75 con ≥ 72 h, o Q0 = 0,80 con 120 h.

En esas celdas (Figura 2):
- E2 recupera entre el 68,6 y el 69,6 %, sin desperdicio.
- E3 desvía todos los lotes y recupera entre el 65,7 y el 69,6 % con rechazo "contraria" y entre el 64,0 y el 69,5 % con "statu quo", sin desperdicio (0,4 y 0,7 pp de media por debajo de E2).

E3 queda algo por debajo de E2 por el tiempo de la decisión: la respuesta del operador, la consulta siguiente tras un rechazo o el escalamiento retrasan el desvío, mientras el lote pierde calidad. En las 17 celdas en que el lote llega aceptado, E3 con "statu quo" queda a ≤ 2,5 pp de E1 y siempre por encima de E2. La lechuga, que tiene la menor tasa de degradación, es la más robusta.

[Figura 1 — `figuras/fig3_valor_recuperado.png`] [Figura 2 — `figuras/fig7_frontera_desvio.png`]

## 5. Discusión

**Escala temporal y margen de calidad.** Con la cadena de frío intacta, la escala de la degradación (1/k de 200 a 720 h a 4 °C) supera en un orden de magnitud a la de las disrupciones (8–45 h). Por eso la pérdida del lote depende del margen de calidad con que sale. Con 80–90 % al despacho, el bloqueo total deja a la fresa, la res y el pollo cerca o por debajo del mínimo de aceptación. Con un lote recién cosechado (≥ 95 %), ninguna disrupción de la propuesta lo pone en riesgo. El desvío solo se justifica cuando ese margen es estrecho, lo cual coincide con la conclusión de Zomer y Bhoraskar (2021).

**Cuándo es óptimo continuar.** Con α = Q_min,E = 0,70, desviar vale como máximo 0,70, mientras que continuar vale al menos 0,70 si el lote se acepta. Luego continuar es óptimo siempre que el lote vaya a ser aceptado, y **la decisión se reduce a predecir la aceptación en destino**. La regla de Industria 4.0 falla porque la estimación con la capacidad instantánea es pesimista ante un cierre total y, con menos margen de calidad, ante retrasos y fallas de frío. Genera falsas alarmas sistemáticas, el mecanismo que conduce al desuso de la automatización (Parasuraman y Riley, 1997).

**Lo que aporta la colaboración.** El agente, que usa la duración reportada, separa los lotes que llegarían de los que no. Por eso E3 puede superar en valor medio tanto a la estrategia que siempre espera como a la que siempre desvía.
- **Lo que limita a E3:** la calidad del reporte de vía (sus tres errores en el diseño vienen de reportes que sobrestimaron el cierre), el tiempo de la decisión y los rechazos del operador.
- **El protocolo pesa tanto como la confianza.** Con un protocolo que vuelve a consultar cuando la decisión previa lleva a una pérdida y escala el segundo rechazo, y con «statu quo» como semántica del rechazo, el valor de E3 deja de depender de la confianza del operador. La confianza calibrada importa entonces para la carga de decisión y el número de escalamientos, no para el valor final (Lee y See, 2004).

**Hipótesis.**
- **H1: apoyo parcial en el diseño principal, solo en el bloqueo total.**
  - E3 recupera más valor que E1 en fresa (+15,7 pp, p = 0,002) y pollo (+46,5 pp, p < 0,001); en res no hay diferencia significativa y en lechuga son iguales.
  - E2 supera a E1 solo en pollo, y pierde frente a ella en lechuga y res.
  - Ambas desperdician menos que E1 en fresa y pollo. En el retraso severo no hay diferencias de desperdicio.
- **H2: sostenida.**
  - E3 supera a E2 donde la regla desvía de más: el 70–100 % de las réplicas de D3 en fresa, res y lechuga, y en pollo D2 y D4.
  - E2 supera a E3 en 16 de 120 réplicas de D3, por el retardo de la decisión, rechazos o desvíos tardíos. En pollo, donde desviar suele ser necesario, no difieren de forma significativa.
  - La ventana de desvío no se cierra: E3 no desperdicia en ninguna corrida.
- **H3: apoyo descriptivo.** La confianza final es menor cuanto menor es la tasa de acierto del agente (ρ = 0,49). El contraste formal depende de cómo se defina el acierto A_n, que hoy se juzga con la duración real del cierre y penaliza recomendaciones razonables con la información del momento.

**Limitaciones.**
- Agente sustituto en lugar de LLM. La calibración con un LLM real (`gemini-3.1-flash-lite`, 15 casos estratificados, temperatura 0) dio un acuerdo de 7/15 (47 %) y κ = 0, por debajo del 80 % exigido: el modelo recomendó desviar en todos los casos y no usó la calidad proyectada con el reporte de vía. Los resultados de E3 son, por tanto, los de la regla de valor esperado, no los de un LLM. No es un fallo del software (las 15 respuestas fueron válidas): el modelo probado no reproduce una regla de decisión explícita, un hallazgo en sí mismo sobre los agentes de IA genéricos. Una segunda calibración con el modelo más capaz del proveedor (`gemini-4-carbon`) está preregistrada antes de cualquier ejecución, con los mismos casos, instrucciones y criterio, pero no se ejecutó porque la cuenta está en el nivel gratuito, donde ese modelo no tiene cupo (costo estimado: unos USD 0,46 con facturación). Si pasara, el sustituto quedaría validado frente a ese modelo; si fallara, ni el modelo más capaz reproduciría la regla.
- Las sesiones piloto con participantes requieren facturación activa en el proveedor del asistente, porque en el nivel gratuito el proveedor puede usar el contenido de las peticiones para mejorar sus productos.
- Regla de re-consulta y escalamiento tras el segundo rechazo como supuesto, por validar con operadores.
- Semántica del rechazo no calibrada (se reportan ambas).
- Definición de A_n (con la duración real) pendiente de decisión; lechuga y res no producen errores del agente en las campañas.
- Algunos rangos de incertidumbre (k_ref, Ea, error del reporte) son más estrechos que los del documento de ajustes del equipo.
- Sin costo de desvío.
- Aceptación con umbral duro.
- Contraste con Vensim y sesiones con operadores pendientes.

## 6. Conclusiones

1. En el corredor estudiado, con la cadena de frío intacta y un lote que sale con 80–90 % de calidad, solo el bloqueo total pone en riesgo la aceptación del lote; los retrasos y la falla de frío no.
2. Un desvío automático por umbral de calidad estimada no pierde lotes, pero desvía de más: confunde «vía cerrada» con «lote perdido», y con poco margen de calidad también reacciona a retrasos y fallas de frío.
3. Un agente que incorpora la duración reportada del cierre escoge por lote y logra el mayor valor medio en tres de los cuatro productos, sin desperdicio. Su límite principal es la calidad del reporte de vía. Con un protocolo que vuelve a consultar tras un rechazo, su valor no depende de la confianza del operador.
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
