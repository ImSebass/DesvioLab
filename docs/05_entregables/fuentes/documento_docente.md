# Resumen ejecutivo para el docente

## Qué se hizo

Se simuló el transporte refrigerado de un lote perecedero por el corredor Cúcuta–Pamplona–Bucaramanga ante disrupciones viales, con cuatro estrategias:

- **E1**, rígida: nunca se desvía;
- **E2**, desvío automático por regla (Industria 4.0): desvía cuando la calidad estimada con la capacidad actual de la vía baja del umbral;
- **E2R**, la misma automatización, pero con la duración reportada del cierre y la regla de valor esperado del agente, sin humano;
- **E3**, desvío colaborativo humano–IA (Industria 5.0): un agente recomienda y un operador decide.

E2R no estaba en la propuesta. Se añadió para separar dos efectos que E3 mezcla: el de la **información** del reporte de vía (E2R frente a E2) y el del **humano** en el circuito (E3 frente a E2R).

El diseño suma 2 400 corridas (4 productos × 5 escenarios × 4 estrategias × 30 réplicas). Una **frontera de desvío** recorre además 80 combinaciones de producto, calidad inicial (0,75 a 1) y duración del bloqueo (24 a 120 h). Las corridas son reproducibles con semilla fija y versiones de librerías fijadas.

El caso principal usa dos supuestos del documento de ajustes metodológicos del equipo (Semillero GIDAC, 2026), anterior al software y a cualquier resultado:

- el lote sale con una calidad de 80–90 %;
- si el operador rechaza la recomendación, el camión mantiene su destino («statu quo»).

El acierto del agente, que actualiza la confianza del operador, se juzga con la información que el agente tenía al recomendar (ex ante). Cinco extensiones del modelo (inercia térmica, costo del desvío, capacidad del mayorista, aceptación logística y correlación cinética) se estudian solo como sensibilidad. No se ajustaron parámetros para mejorar los resultados.

## Resultados principales

**Tabla 1.** Bloqueo total (D3): valor recuperado medio (%) y desperdicio de E1.

| Producto | E1 (desperdicio) | E2 | E2R | E3 |
|---|---|---|---|---|
| Fresa | 62,3 (26,7 %) | 68,9 | 78,3 | 78,1 |
| Lechuga | 94,2 (0 %) | 69,6 | 94,2 | 94,2 |
| Carne de res | 81,5 (6,7 %) | 69,1 | 85,8 | 85,8 |
| Pollo | 24,6 (70,0 %) | 68,6 | 71,2 | 71,0 |

*Nota.* Cifras de `docs/04_resultados_articulo/datos/factorial_celdas.csv`, 30 réplicas por celda. E2, E2R y E3 no desperdician en ninguna corrida.

- **Solo el bloqueo total crea un dilema.** En los retrasos y la falla de frío, las estrategias empatan salvo E2, que en pollo y res desvía sin necesidad y pierde hasta 7,9 puntos.
- **La regla automática desvía de más.** Con la vía cerrada, su calidad estimada vale 0 y desvía todos los lotes, aunque en lechuga y res casi ninguno lo necesitaba.
- **La información resuelve el dilema.** Con la duración reportada del cierre, E2R y E3 desvían solo los lotes que no llegarían aceptados y recuperan el mayor valor medio en fresa, res y pollo.
- **El humano no añade valor en este modelo.** E3 nunca supera a E2R en una réplica y queda entre 0 y 0,23 puntos por debajo en promedio, por el tiempo de la decisión y los rechazos del operador.
- **La frontera de desvío lo confirma.** En 80 combinaciones de producto, calidad inicial y duración del bloqueo, E1 pierde el lote entero en 38 y E2 cede 4–26 puntos en las 38 donde continuar convenía. E2R y E3 quedan a 7,3 puntos o menos de la mejor estrategia en todas.

## Resultados por hipótesis

**Tabla 2.** Estado de las hipótesis.

| Hipótesis | Estado | Evidencia principal |
|---|---|---|
| H1: las estrategias adaptativas superan a la rígida en disrupción severa | Apoyo parcial, solo en el bloqueo total | E2R y E3 superan a E1 de forma significativa en fresa y pollo; E2 solo en pollo |
| H2: la colaborativa supera a la automática donde la regla desvía de más y queda por debajo donde el retardo humano cierra la ventana | Primera parte confirmada, pero explicada por la información; segunda observada como costo de tiempo | E2R logra sin humano lo mismo que E3 frente a E2; E3 queda 0–0,23 puntos por debajo de E2R; la ventana no se cierra |
| H3: la confianza converge a un nivel que depende del acierto del agente | No contrastable en este diseño | El agente acierta ex ante en 427 de 431 viajes; la confianza final depende del número de consultas (ρ = 0,95), no del acierto (ρ = 0,17) |

*Nota.* Cifras de `docs/04_resultados_articulo/datos/` (caso principal del 3 de diciembre de 2026).

**H1.** En el bloqueo total, E2R y E3 recuperan más valor que E1 en fresa (78,3 y 78,1 frente a 62,3 %) y en pollo (71,2 y 71,0 frente a 24,6 %), con diferencias significativas. En res (85,8 frente a 81,5 %) la diferencia no es significativa, y en lechuga son iguales. E2 supera a E1 solo en pollo. Desviar solo vale la pena cuando el lote no sería aceptado en destino.

**H2.** E3 supera a E2 en el 100 % de las réplicas de lechuga, el 93 % de res y el 70 % de fresa en el bloqueo total, pero E2R logra lo mismo sin operador: la ventaja la aporta el reporte de vía. El humano solo puede confirmar o retrasar la recomendación, porque el operador simulado no sabe más que el agente. Si los operadores reales aportan información propia, eso deben medirlo las sesiones.

**H3.** Juzgado con la información que tenía, el agente casi nunca se equivoca, así que la tasa de acierto apenas varía entre campañas. Para contrastar H3 haría falta un agente que se equivoque más a menudo, como el LLM real (que en la calibración recomendó desviar siempre) o un reporte de vía menos fiable.

## Sensibilidad

- **El error del reporte de vía es lo que más afecta a E2R y E3:** con un error de +40 % en la duración estimada, E3 pierde 8 puntos en fresa.
- **La capacidad del mayorista es la extensión con más efecto:** si Pamplona solo compra 600 kg, E2 desperdicia el 40 % del lote en el bloqueo, y E2R y E3 hasta el 30,7 % en pollo, aunque siguen muy por encima de E1.
- **La inercia térmica de la carga** (3 h) elimina las falsas alarmas de E2 en la falla de frío.
- **Con un lote recién cosechado** (95–100 %), el diseño no tiene dilema: E1 no pierde ningún lote y la única diferencia relevante es que E2 desvía de más (12–25 puntos menos en el bloqueo total).
- **Con pesos por escenario** (uniformes o ilustrativos), E2R y E3 son las mejores en los cuatro productos.

## Decisiones que necesitamos de usted

**Tabla 3.** Decisiones pendientes.

| Tema | Decisión | Por qué importa |
|---|---|---|
| Acierto del agente | Confirmar el juicio ex ante (ya aplicado) | Cambia la lectura de H3 |
| Campañas de confianza (T-44) | Repetirlas con un agente que se equivoque más | Es la única forma de contrastar H3 |
| Extensiones | Decidir si alguna pasa al caso principal (sobre todo la capacidad de Pamplona) | Requieren datos reales: masa térmica, demanda del mayorista, costo por km |
| Otros valores del documento de ajustes | Adoptar k_ref ±20 % uniforme, Ea de 32 a 70,6 kJ/mol, error de reporte log-normal (σ = 0,3) y C₀ = 0,7 | El rango de k_ref y el error del reporte son los que más mueven los resultados del bloqueo total |
| Licencia (T-42) | Elegir la licencia del código y de los datos | Necesaria antes de publicar el repositorio |

## Limitaciones y trabajo pendiente

- **Calibración con un LLM real, hecha y no superada.** Con `gemini-3.1-flash-lite`, el acuerdo con el agente sustituto fue de 7 de 15 casos (47 %; κ = 0). Los resultados de E2R y E3 son los de la regla de valor esperado, no los de un LLM. Hay una segunda calibración preregistrada con `gemini-4-carbon` que requiere activar la facturación (unos USD 0,46; T-52).
- **El operador simulado no tiene información propia.** Por eso el humano no puede añadir valor en el modelo; las sesiones con operadores deben medirlo.
- **Diagrama de bloques en Simulink sin ejecutar.** El script que lo construye está escrito, pero no se ha corrido porque el equipo de desarrollo no tiene MATLAB. La web y los documentos muestran un esquema equivalente.
- **Hallazgos de código abiertos.** De la revisión del lote 5, B1 está corregido; siguen abiertos B2 (el freno de costo de la calibración puede llegar tarde) y otros menores, y los flujos E2E S-01 a S-07. No cambian las cifras del diseño.
- **Sesiones con operadores.** La Sala IA ya permite hacerlas. Si los participantes usan el asistente con un LLM, la cuenta del proveedor debe tener la facturación activa.
- **Revisión PRISMA, contraste con Vensim y datos de frecuencia de cierres (INVÍAS).** Pendientes.

## Referencias

<!-- generadas -->
