# Adenda a la propuesta aprobada

## Propósito

Esta adenda reúne los cambios del proyecto respecto a la propuesta aprobada (*Propuesta Final.docx*, formato FPI-07 v.04), que se conserva intacta. La propuesta sigue siendo el documento de referencia del proyecto; esta adenda la complementa. Para cada cambio se indica qué cambia, por qué y en qué sección del informe final se ve.

Se distinguen tres tipos de cambio:

- **corrección de datos**, cuando la propuesta tenía un dato equivocado;
- **supuesto del modelo**, cuando la propuesta no fijaba un valor y el equipo lo declaró; todos aparecen como SUPUESTO en el archivo maestro del proyecto (`CLAUDE.md`) y entran en el análisis de sensibilidad;
- **cambio de método**, cuando se modificó o se precisó un procedimiento de la propuesta.

Ningún cambio se hizo para mejorar un resultado. Los supuestos de calidad inicial y de rechazo provienen del documento de ajustes metodológicos del equipo (Semillero GIDAC, 2026), que es anterior al software y a cualquier resultado.

**Tabla 1.** Resumen de los cambios respecto a la propuesta aprobada.

| N.º | Cambio | Tipo | Sección del informe final |
|---|---|---|---|
| 1 | Nombre del semillero y del docente | Corrección de datos | Portada |
| 2 | Calidad inicial Q0 ~ U(0,80; 0,90) | Supuesto del modelo | 3.2, 4.7 y 4.9 |
| 3 | Rechazo «statu quo» en E3 y en la Sala IA | Supuesto del modelo | 3.3, 4.3 y 4.6 |
| 4 | Ecuación (7) implementable, (7′), y variante con reporte de vía | Cambio de método | 3.1 |
| 5 | Re-consulta y escalamiento por segundo rechazo | Supuesto del modelo | 3.3 y 6 (L10) |
| 6 | Incertidumbre cinética y decisión con la cinética nominal | Supuesto del modelo | 3.2 y 4.4 |
| 7 | Otros supuestos con valor no dado en la propuesta | Supuesto del modelo | 3.3 |
| 8 | Exploración adicional y análisis de sensibilidad | Cambio de método | 3.2, 4.5 y 4.9 |
| 9 | Asistente conversacional de la Sala IA | Cambio de método | 6 (L11 y L12) |
| 10 | Calibración del agente con un LLM real | Cambio de método | 6 (L1) |
| 11 | Estado de las hipótesis H1–H3 | Resultado | 5 y 7 |

## 1. Nombre del semillero y del docente

**Qué cambia.** La propuesta registra como semillero «Detección y Diagnóstico de fallos en Sistemas de automatización industrial (SIDDFAI)» y como tutora a Sandra Aranguren. El semillero del proyecto es **GIDAC** y el docente es **Jesus Enrique Duran**. El grupo (Automatización y Control, A&C), la facultad (Ingenierías y Arquitecturas) y la sede (Villa del Rosario) no cambian.

**Por qué.** Corrección indicada por el equipo el 25 de noviembre de 2026. Desde entonces todos los documentos del proyecto usan los nombres correctos y la palabra «docente».

**Dónde se ve.** Portada de todos los entregables.

## 2. Calidad inicial del lote

**Qué cambia.** La propuesta dice que la calidad inicial es incierta (Q = 100 % es el producto recién cosechado), pero no fija su rango. El caso principal usa **Q0 ~ U(0,80; 0,90)**: el lote sale tras 1–2 días de cosecha y acopio. En el modo nominal, Q0 = 0,85. El rango que se usó hasta el 25 de noviembre, U(0,95; 1,00), se conserva como análisis de sensibilidad («lote recién cosechado»).

**Por qué.** El rango sale del documento de ajustes metodológicos del equipo (Semillero GIDAC, 2026), que se escribió antes de tener resultados. El rango anterior no tenía justificación documentada y dejaba el diseño sin dilema de desvío: con un lote recién cosechado, ninguna disrupción de la propuesta hacía perder el lote. El documento de ajustes incluye una comprobación de escala: con Q0 = 0,85, la fresa llega a Bucaramanga tras el bloqueo de D3 con Q ≈ 0,715, justo por encima del mínimo de 0,70. **No es un ajuste para que una gráfica se vea mejor**: el supuesto estaba definido antes de cualquier resultado, y los resultados anteriores se conservan como evidencia.

**Dónde se ve.** Informe final, 3.2 (diseño), 4.7 (qué cambió y por qué) y 4.9 (sensibilidad «lote recién cosechado»).

## 3. Rechazo del operador: «statu quo»

**Qué cambia.** La propuesta dice que el operador «acepta, rechaza o pide más información», pero no qué ocurre al rechazar. El caso principal usa **«statu quo»**: rechazar significa «no hagas eso», y el camión mantiene su destino. Si el riesgo continúa, el agente vuelve a recomendar en la siguiente consulta horaria. La alternativa «contraria» (rechazar ejecuta la acción opuesta), que se usó hasta el 25 de noviembre, se reporta como análisis de sensibilidad. La Sala IA (modo interactivo con personas) aplica la misma regla que el simulador: la web solo envía si el operador aceptó o rechazó, y el servidor fija la acción con el modo por defecto.

**Por qué.** El documento de ajustes metodológicos (Semillero GIDAC, 2026) establece que «si rechaza, la recomendación se repite en t_{j+1}», lo que supone que el lote conserva su destino. Las sesiones con personas deben comportarse como el modelo que se calibra con ellas. **Diferencia que sigue abierta:** en ese documento la recomendación rechazada se repite siempre; en el modelo, solo si se cumple una condición de nueva decisión (cambio 5).

**Dónde se ve.** Informe final, 3.3 (supuestos), 4.3 (E3 con confianza fija) y 4.6 (comparación de las dos semánticas).

## 4. Ecuación (7) de la calidad estimada al arribo

**Qué cambia.** La ecuación (7) de la propuesta divide por c(t), que vale 0 en el bloqueo total. La propuesta lo resuelve en el texto («si c = 0, Q_est = 0»), pero la fórmula no se puede programar de forma segura. El modelo usa la forma (7′), que calcula el tiempo remanente por tramos y toma el límite c → 0⁺ de forma explícita (τ_rem = +∞ y Q_est = 0), sin dividir. Además, el agente de E3 usa una **variante con el reporte de vía**, Q_est,rep, que sustituye la capacidad instantánea por la duración estimada del cierre y es finita aunque c = 0.

**Por qué.** La forma (7′) da el mismo resultado que la propuesta, sin división por cero. La variante con reporte es el mecanismo de la hipótesis H2: permite a E3 concluir «esperar» ante un bloqueo corto, algo que la regla de E2 no puede hacer.

**Dónde se ve.** Informe final, 3.1, y Anexo B (modelo matemático).

## 5. Re-consulta y escalamiento por segundo rechazo

**Qué cambia.** La propuesta escala al supervisor si el operador no responde en 2 h o si el camión está a menos de 10 km de Pamplona sin decisión. El modelo añade dos reglas:

- mientras la alerta siga activa, el agente se consulta como máximo una vez por hora y abre una decisión nueva si cambió la recomendación o el reporte, o si continuar ya no tiene valor y desviar sí;
- si el operador rechaza por segunda vez consecutiva la misma recomendación, decide el supervisor, que aplica la del agente.

**Por qué.** Sin la primera regla, un operador que rechazaba una vez no volvía a ser consultado, y el lote podía perderse aunque desviar siguiera siendo posible (limitación L10, resuelta). La segunda regla y la conducta del supervisor son **supuestos** que deben validarse con operadores. En el modo interactivo, el escalamiento por segundo rechazo no se aplica a las decisiones humanas.

**Dónde se ve.** Informe final, 3.3 y 6 (L10).

## 6. Incertidumbre cinética

**Qué cambia.** La propuesta incluye incertidumbre en k_ref y Ea, sin fijar su distribución. El modelo usa k_ref = k_ref,nom · (1 + z_k) y Ea = Ea,nom · (1 + z_E), con z ~ N(0; 0,05) truncada a ±0,10, independientes y con un valor por réplica. La dinámica del lote usa los valores muestreados; E2 y E3 deciden con la cinética nominal, como haría un sistema real que no conoce la del lote. El análisis de sensibilidad repite el diseño con las estrategias conociendo la cinética del lote.

**Por qué.** Las fuentes de la tabla de productos no publican la covarianza del ajuste de Arrhenius, de modo que la independencia es un **supuesto**. El documento de ajustes propone un rango más amplio (±20 % uniforme), que el equipo debe decidir con el docente (limitación L7).

**Dónde se ve.** Informe final, 3.2 y 4.4 (sensibilidad: decidir con la cinética nominal cuesta como máximo 0,81 pp).

## 7. Otros supuestos con valor no dado en la propuesta

La propuesta no da estos valores. Están declarados como SUPUESTO en `CLAUDE.md` y la mayoría entra en el análisis de sensibilidad.

**Tabla 2.** Supuestos del modelo sin valor en la propuesta.

| Supuesto | Valor usado | Justificación |
|---|---|---|
| Constante de descarte del lote perdido, τ_W | 1 h | Solo cambia el índice de resiliencia |
| Inventario inicial, I0 | 1 000 kg | Los indicadores son relativos; el valor no altera los porcentajes |
| Memoria de la confianza, τ_C | 5 viajes | Valor inicial por calibrar en las sesiones |
| Confianza inicial, C_0 | 0,5 | Valor inicial por calibrar en las sesiones |
| Tirada de aceptación del operador | Una sola por viaje: acepta si u < C_n | Comportamiento implementado; la alternativa (una por decisión) está pendiente |
| Conducta del supervisor | Aplica la recomendación del agente | Por validar con operadores |
| Error del reporte de vía | D̂ = D · (1 + ε), ε ~ N(0; 0,2) truncada a ±0,5 | El documento de ajustes propone una log-normal con σ = 0,3 (L7) |
| Retardo del operador, τ_H | U(0,5; 3) h | Rango de la propuesta |
| Límites de costo del asistente de la Sala | Temperatura 0,2, 400 tokens de salida y 20 preguntas por sesión | Presupuesto del semillero (160 000 COP) |

## 8. Exploración adicional y análisis de sensibilidad

**Qué cambia.** Además del diseño factorial de la propuesta (3 estrategias × 5 escenarios × 30 réplicas × 4 productos), se hicieron:

- una exploración de Q0 ∈ {1; 0,9; 0,8; 0,75} × duración del bloqueo ∈ {36, 72, 120} h, con horizonte de 200 h, **declarada como ajena al diseño de la propuesta**;
- la sensibilidad «lote recién cosechado» (cambio 2);
- la repetición de E3 con la semántica de rechazo «contraria» (cambio 3);
- E3 con confianza fija C ∈ {0,5; 0,75; 0,9; 1,0}.

**Por qué.** La exploración muestra dónde está la frontera entre continuar y desviar, y explica por qué el rango de Q0 del caso principal crea un dilema real. Ninguno de estos análisis modifica las hipótesis.

**Dónde se ve.** Informe final, 3.2, 4.3, 4.5, 4.6 y 4.9.

## 9. Asistente conversacional de la Sala IA

**Qué cambia.** La propuesta prevé que un humano tome el rol de operador desde la web. Se añadió un **asistente conversacional**, distinto del agente de decisión: no recomienda ni decide, solo explica la situación del lote al operador y cita de qué dato sale cada número. Su contexto solo contiene lo que el operador sabría en ese instante: nunca la duración real del cierre ni datos futuros. Está bloqueado por defecto, y sin proveedor configurado responde con plantillas identificadas («Modo sin IA»).

**Por qué.** Las sesiones necesitan que el participante pueda preguntar «por qué» antes de decidir, sin que la ayuda le revele el resultado. **Condición para las sesiones piloto:** si el asistente usa un modelo de lenguaje real con personas, la cuenta del proveedor debe tener la facturación activa, porque en el nivel gratuito el proveedor puede usar el contenido de las peticiones para mejorar sus productos. Además, la revisión del lote 5 encontró que el asistente puede anticipar la decisión del supervisor simulado en un caso límite (hallazgo B1), que debe corregirse antes de las sesiones.

**Dónde se ve.** Informe final, 6 (L11 y L12), y Anexo D (protocolo humano–IA).

## 10. Calibración del agente con un LLM real

**Qué cambia.** La propuesta prevé que las réplicas Monte Carlo usen un agente sustituto por reglas, calibrado frente al agente LLM con 15 corridas y un acuerdo de al menos 80 %. La calibración se hizo el 26 de noviembre de 2026 con `gemini-3.1-flash-lite`: **acuerdo de 7 de 15 (47 %) y κ de Cohen = 0**, por debajo del criterio. El modelo recomendó desviar en los 15 casos porque no usó la calidad proyectada con el reporte de vía que le indican las instrucciones. No se reajustó el sustituto ni se repitió la corrida. Costo real: USD 0 (nivel gratuito; con precios de pago, USD 0,0074).

Una segunda calibración con el modelo más capaz del proveedor (`gemini-4-carbon`) quedó **preregistrada antes de cualquier ejecución** (mismos casos, semillas, instrucciones y criterio), pero no se ejecutó porque la cuenta está en el nivel gratuito, donde ese modelo no tiene cupo. Pasa a trabajo futuro (T-52): requiere activar la facturación y cuesta unos USD 0,46 (el doble desde el 1 de diciembre de 2026).

**Por qué.** Es un hallazgo de la investigación, no un fallo del software: las 15 respuestas fueron válidas, y es el modelo el que no reproduce la regla. En consecuencia, **los resultados de E3 corresponden al agente sustituto (regla de valor esperado), no a un LLM**.

**Dónde se ve.** Informe final, 6 (L1), y Anexo E (calibración del agente).

## 11. Estado de las hipótesis

**Tabla 3.** Hipótesis de la propuesta y su estado con los resultados del 26 de noviembre de 2026.

| Hipótesis | Enunciado de la propuesta | Estado | Evidencia principal |
|---|---|---|---|
| H1 | Las estrategias adaptativas recuperan más valor y generan menos desperdicio que la rígida en disrupción severa | Apoyo parcial, solo en el bloqueo total (D3) | E3 supera a E1 en fresa y pollo de forma significativa; E2 solo en pollo; en res la diferencia no es significativa y en lechuga son iguales |
| H2 | La colaborativa supera a la automática donde la regla desvía de más y queda por debajo donde el retardo humano cierra la ventana de desvío | Sostenida parcialmente | La primera parte se confirma (E3 gana en el 70–100 % de las réplicas de D3 en fresa, res y lechuga). De la segunda solo se observa el costo de esperar: E2 gana en 16 de 120 réplicas, pero la ventana nunca se cierra (E3 no desperdicia) |
| H3 (exploratoria) | La confianza del operador converge a un nivel que depende de la tasa de acierto del agente | Apoyo descriptivo; contraste formal pendiente | En 11 de 40 campañas el agente se equivoca, y la confianza final sigue a la tasa de acierto (ρ = 0,49; p = 0,0015). Falta decidir cómo se juzga el acierto (T-43) |

## Referencias

<!-- La lista se genera con scripts/generar_documentos.py a partir de docs/entregables/fuentes/referencias.md. -->
