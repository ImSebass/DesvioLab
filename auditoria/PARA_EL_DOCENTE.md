# Para el docente: resultados, decisiones pendientes y supuestos por validar

*DesvioLab · Semillero GIDAC · 2026-11-26. Resumen para la reunión de revisión. El detalle está en `docs/04_resultados_articulo/informe_final.md` (sobre todo §4.1, §4.2, §4.7, §4.8 y §5), en el borrador del artículo (v0.7) y en `auditoria/revisiones/T-46_comparativa.md`.*

## Qué se hizo

Se simuló el transporte refrigerado de un lote por el corredor Cúcuta–Pamplona–Bucaramanga con tres estrategias ante disrupciones viales:
- **E1, rígida:** nunca se desvía.
- **E2, desvío automático por regla** (Industria 4.0).
- **E3, desvío colaborativo humano–IA** (Industria 5.0): un agente recomienda y un operador decide.

El diseño de la propuesta suma **1 800 corridas**: 4 productos × 5 escenarios × 3 estrategias × 30 réplicas. Además se hizo una **exploración** fuera del diseño, con 48 combinaciones de calidad inicial y duración del bloqueo. Las corridas son reproducibles con una semilla fija y versiones de librerías fijadas; la reproducción de la versión anterior se verificó archivo por archivo (informe final §4.7).

## Qué cambió desde la versión anterior (2026-11-25)

Adoptamos como caso principal dos supuestos de nuestro **documento de ajustes metodológicos (16-nov-2026)**, que es anterior al software y a cualquier resultado:
- **Calidad inicial del lote: entre 80 % y 90 %** (antes, entre 95 % y 100 %, un rango que no tenía justificación documentada). El lote sale tras 1–2 días de cosecha y acopio.
- **Si el operador rechaza la recomendación, el camión mantiene su destino** («statu quo»). Antes, rechazar significaba hacer lo contrario de lo recomendado.

No es ajustar un parámetro para que los resultados se vean mejor: los dos supuestos estaban fijados antes de tener datos. Los resultados anteriores se conservan como evidencia. El código actual reproduce byte a byte sus seis tablas principales y dos de sus figuras; el resto difiere solo en formato o en la fecha de ejecución (informe final §4.7). También se mantienen como análisis de sensibilidad («lote recién cosechado»).

## Las tres hipótesis

### H1: las estrategias adaptativas superan a la rígida en disrupción severa → **apoyo parcial (solo en el bloqueo total)**

- **Con un lote de 80–90 %, el bloqueo total (D3) hace que la estrategia rígida pierda el lote:** en el 27 % de las réplicas de fresa, el 7 % de res y el 70 % de pollo. La lechuga siempre llega. E2 y E3 no desperdician nada en ninguna corrida.
- **En el bloqueo total, E3 (colaborativa) recupera más valor que E1:**
  - fresa: 78,1 % frente a 62,3 %, diferencia significativa;
  - pollo: 71,0 % frente a 24,6 %, significativa;
  - res: 85,8 % frente a 81,5 %, no significativa;
  - lechuga: igual, 94,2 %.
- **E2 (automática) supera a E1 solo en pollo.** En lechuga y res pierde 12–25 puntos, porque desvía lotes que habrían llegado.
- En el retraso severo (D2) no hay diferencias de desperdicio. **En resumen:** desviar solo vale la pena cuando el lote no sería aceptado en destino, y con calidad inicial de 80–90 % eso ocurre en el bloqueo total.

### H2: la colaborativa supera a la automática donde la regla desvía de más y queda por debajo donde el retardo humano cierra la ventana → **sostenida parcialmente**

- **Primera parte, clara.** E3 supera a E2 en el 100 % de las réplicas de lechuga, el 93 % de res y el 70 % de fresa en el bloqueo total. Con menos calidad inicial, la regla automática también desvía sin necesidad en el retraso severo y la falla de frío del pollo, y ahí pierde hasta 7,9 puntos; E3 no.
- **Segunda parte, observada pero acotada.** E2 supera a E3 en 16 de las 120 réplicas del bloqueo total, por tres causas:
  1. la decisión tarda: el supervisor decide a las 2 h sin respuesta del operador, y E3 pierde 0,5–1,4 puntos;
  2. el operador rechaza el desvío y el segundo rechazo pasa al supervisor (1–9 puntos);
  3. el cierre dura más de lo reportado y el desvío llega tarde (4–12 puntos).
  
  La ventana de desvío nunca llega a cerrarse: E3 no desperdicia. Por eso el apoyo es **parcial**: se observa el costo de esperar, pero no el cierre de la ventana que plantea la segunda parte de H2. En pollo, donde desviar suele ser necesario, la diferencia entre E3 y E2 (71,0 % frente a 68,6 %) no es significativa, lo que no prueba que sean iguales.

### H3: la confianza del operador converge a un nivel que depende del acierto del agente → **apoyo descriptivo; contraste formal pendiente**

- Con la calidad inicial nueva, **el agente sí se equivoca en las campañas de confianza:**
  - fresa: 12 de 96 viajes con alerta;
  - pollo: 7 de 137;
  - lechuga y res: ninguno.
- La tasa de acierto fue menor que 1 en 11 de las 40 campañas. En ellas la confianza final es menor (0,78 frente a 0,90), y la correlación entre acierto y confianza final es positiva (ρ = 0,49; p = 0,0015). Es lo que plantea H3.
- **Los errores no son fallos del modelo.** En el diseño principal el agente se equivoca en 3 de 137 casos, siempre porque el reporte de vía sobrestimó la duración del cierre (en un 37–43 %): con esa información, desviar era lo razonable.
- **El contraste formal depende de T-43** (cómo se juzga el acierto). Hoy se juzga con lo que pasó realmente, así que una recomendación razonable puede contar como error.

## Decisiones que necesitamos de usted

| Tarea | Decisión | Por qué importa |
|---|---|---|
| **T-43** | ¿Cómo juzgamos el acierto del agente (A_n)? **(a)** Con lo que pasó realmente (regla actual), o **(b)** con la información disponible cuando recomendó. | Con (a), el agente «se equivoca» aunque decida bien con lo que sabía. Esto cambia cómo aprende la confianza del operador y, por tanto, H3. |
| **T-44** | ¿Bastan las campañas actuales (con errores en fresa y pollo) o hacemos campañas más largas o con más margen estrecho? | La calidad inicial nueva ya produce errores del agente en fresa y pollo; lechuga y res siguen sin errores. |
| **Parámetros del documento de ajustes** | ¿Adoptamos también los demás valores del documento? Son: k_ref ±20 % uniforme (hoy ±10 %); Ea entre 32 y 70,6 kJ/mol (hoy ±10 %); error del reporte log-normal con σ = 0,3 (hoy normal, σ = 0,2); C₀ = 0,7 con rango 0,5–0,9 (hoy 0,5 fijo); el operador decide solo cuando el agente recomienda desviar; la recomendación rechazada se repite siempre. | Efecto estimado en `auditoria/revisiones/T-46_comparativa.md` §7. **k_ref y el error del reporte son los que más mueven los resultados del bloqueo total**; Ea solo afecta a la falla de frío, y C₀ casi no cambia el valor. |
| **T-42** | ¿Con qué licencia publicamos el código y los datos? Pueden tener licencias distintas. | Es necesaria antes de subir el repositorio a un servidor público. |

## Supuestos que conviene validar

La propuesta no da estos valores. Están declarados en `CLAUDE.md` y varios entran en el análisis de sensibilidad.

| Supuesto | Valor usado | Efecto conocido |
|---|---|---|
| Calidad inicial | Q₀ ~ U(0,80; 0,90), del documento de ajustes; «lote recién cosechado» U(0,95; 1,00) como sensibilidad | Con Q₀ ≥ 0,95 el diseño no tiene dilema: E1 no pierde ningún lote y E3 la iguala |
| Rechazo del operador | «Statu quo» (rechazar = mantener el destino), del documento de ajustes; «contraria» como sensibilidad | Con «contraria», E3 pierde 1,3–4,8 puntos en el bloqueo total; en fresa sigue por encima de E1 en media, pero la diferencia deja de ser significativa |
| Repetición tras un rechazo | Nueva consulta si cambia la recomendación o el reporte, o si continuar ya no tiene valor y desviar sí; el documento de ajustes la repite siempre | Por decidir; con la regla actual, E3 no desperdicia |
| Conducta del supervisor | Aplica la recomendación del agente | Decide en el 77–90 % de los casos con alerta del bloqueo total |
| Escalamiento | 2 h sin respuesta, o a < 10 km de Pamplona; segundo rechazo consecutivo de la misma recomendación | Con «statu quo», hace que el valor de E3 no dependa de la confianza del operador |
| Aceptación del operador | Probabilidad = confianza C; una sola tirada por viaje | Con «statu quo», la confianza cambia el número de escalamientos, no el valor |
| Confianza inicial y memoria | C₀ = 0,5; τ_C = 5 viajes | Tras 20 viajes, C va de 0,46 a 0,87 según C₀ |
| Retardo del operador | τ_H ~ U(0,5; 3) h | Efecto pequeño con «statu quo» (≤ 0,2 puntos en fresa) |
| Error del reporte de vía | ε ~ N(0; 0,2), truncado a ±0,5 | **El que más afecta a E3:** con un error de ±40 %, E3 pierde hasta 8 puntos en fresa |
| Incertidumbre cinética | k_ref y Ea ±10 % (σ = 5 %); las estrategias deciden con los valores nominales | Decidir con la cinética nominal cuesta como máximo 0,81 puntos |
| Descarte del lote perdido e inventario | τ_W = 1 h; I₀ = 1 000 kg | Los indicadores son relativos; τ_W solo cambia el índice de resiliencia |
| Aceptación en destino | Umbral duro: Q ≥ 0,70 en Bucaramanga y ≥ 0,50 en Pamplona | Produce el «todo o nada» de E1 |
| Costo del desvío | No se modela (km de regreso, combustible) | Sobrestima a E2 y E3 cuando desvían |

## Qué falta antes de publicar

- **Calibración con un LLM real: hecha y no superada.** Todas las réplicas usan un agente sustituto por reglas con el mismo contrato que el LLM. El 26-nov-2026 se probó un LLM real (`gemini-3.1-flash-lite`, 15 casos, sin costo: nivel gratuito de la API): coincidió con el sustituto en 7 de 15 (47 %, κ = 0), por debajo del 80 % exigido. El modelo recomendó desviar siempre porque no usó la calidad proyectada con el reporte de vía que le dan las instrucciones. No es un fallo del programa: las 15 respuestas llegaron bien; es el modelo el que no aplica la regla. Los resultados de E3 son los del agente sustituto (regla de valor esperado), no los de un LLM. Si se hubiera pagado, la prueba habría costado USD 0,0074.
- **Segunda calibración: planificada, no ejecutada.** Existe un plan de segunda calibración con el modelo más capaz de Gemini (`gemini-4-carbon`), escrito y guardado (commit `42516ab`, `docs/03_arquitectura_hitl/calibracion_agente.md` §7) **antes de cualquier ejecución**: los mismos 15 casos y semillas, las mismas instrucciones y el mismo criterio (acuerdo ≥ 80 %). **No se ha ejecutado**: la cuenta de la API está en el nivel gratuito, donde ese modelo no tiene cupo. Para correrlo basta activar la facturación en Google AI Studio y lanzar el comando del §7. Costo estimado: unos USD 0,46 (el doble desde el 1 de diciembre de 2026). Si el acuerdo llega al 80 %, el sustituto quedaría validado frente a ese modelo y los resultados de E3 podrían leerse también como los de un agente LLM capaz. Si no llega, ni siquiera el modelo más capaz reproduce la regla: los resultados de E3 seguirían siendo solo de la regla de valor esperado, y quedaría por probar un prompt revisado como calibración nueva con casos nuevos. Queda como trabajo futuro (T-52).
- **Hallazgos de código abiertos (revisión de Codex, lote 5).** La revisión de Codex del lote 5 (`auditoria/revisiones/2026-11-26_revision_codex_lote5.md`) dejó **hallazgos de código abiertos**, que no se corrigieron en esta versión:
  - **B1:** el asistente de la Sala puede mostrar al participante la decisión que el supervisor simulado toma en el mismo instante del ciclo pendiente;
  - **B2:** el freno de costo del script de calibración puede detenerse después de superar el tope;
  - **I1–I7 e I11:** detalles del contexto del asistente, la idempotencia de `POST /api/decision`, la protección del resumen de calibración, el conteo de tokens y el saneamiento de errores;
  - **M1–M3 y M8:** menores.

  Además siguen pendientes los flujos E2E S-01 a S-07 de Antigravity. Ninguno de estos hallazgos cambia las cifras del diseño experimental, que no usa el asistente ni el LLM, pero **afectan a las sesiones piloto con personas (B1) y a cualquier calibración pagada (B2)**, que no deben hacerse hasta corregirlos.
- **Contraste con Vensim.** El modelo de referencia aún no existe; la prueba automática está lista para cuando aparezca el CSV.
- **Revisión sistemática PRISMA.** El protocolo y las matrices están listos; falta ejecutar la búsqueda.
- **Sesiones con operadores.** Calibrarían τ_H, C₀ y la semántica del rechazo; la Sala IA de la web ya permite hacerlas. **Condición:** si los participantes usan el asistente con IA, la cuenta del proveedor debe tener la facturación activa. En el nivel gratuito, Google puede usar el contenido de las preguntas para mejorar sus productos. Sin facturación, las sesiones se hacen con el asistente en modo sin IA.
