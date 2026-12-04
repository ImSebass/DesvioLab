# Para el docente: resultados, decisiones pendientes y supuestos por validar

*DesvioLab · Semillero GIDAC · 2026-12-03. Resumen para la reunión de revisión. El detalle está en `docs/04_resultados_articulo/informe_final.md` (sobre todo §4.1, §4.5, §4.7, §4.8 y §5) y en el borrador del artículo (v0.8).*

## Qué se hizo

Se simuló el transporte refrigerado de un lote por el corredor Cúcuta–Pamplona–Bucaramanga con cuatro estrategias ante disrupciones viales:
- **E1, rígida:** nunca se desvía.
- **E2, desvío automático por regla** (Industria 4.0): desvía cuando la calidad estimada con la capacidad actual de la vía baja del umbral.
- **E2R, la misma automatización con el reporte de vía:** usa la duración reportada del cierre y la regla de valor esperado del agente, sin humano. **Es nueva:** sirve para separar lo que aporta la información de lo que aporta el humano.
- **E3, desvío colaborativo humano–IA** (Industria 5.0): el agente recomienda y un operador decide.

El diseño suma **2 400 corridas**: 4 productos × 5 escenarios × 4 estrategias × 30 réplicas. Además, una **frontera de desvío** recorre 80 combinaciones de producto, calidad inicial y duración del bloqueo (12 000 corridas). Las corridas son reproducibles con una semilla fija y versiones de librerías fijadas.

## Qué cambió desde la versión anterior (2026-11-26)

- **E2R entra al diseño** (cuatro estrategias en lugar de tres).
- **El acierto del agente (A_n) se juzga con la información que tenía al recomendar** (ex ante), no con lo que pasó después. Era la decisión pendiente T-43; la tomamos así porque el operador solo puede aprender de lo que puede observar. El acierto ex post se sigue publicando para comparar.
- **Cinco extensiones del modelo, apagadas en el caso principal**, se estudian como sensibilidad: inercia térmica de la carga, costo del desvío, capacidad de compra del mayorista de Pamplona, aceptación del operador según la diferencia de valor y correlación entre los parámetros cinéticos. También se resume el valor por escenario con pesos (uniformes e ilustrativos).
- **La web muestra la vida útil remanente** del lote, y la documentación incluye un **diagrama de bloques** del modelo. El script que lo construye en Simulink **no se ha ejecutado** (no tenemos MATLAB en el equipo de desarrollo); por ahora se muestra un esquema equivalente.

Los supuestos de calidad inicial (80–90 %) y de rechazo («statu quo») son los mismos de la versión anterior y vienen de nuestro documento de ajustes metodológicos (16-nov-2026), anterior al software. No se ajustó ningún parámetro para mejorar los resultados.

## Las tres hipótesis

### H1: las estrategias adaptativas superan a la rígida en disrupción severa → **apoyo parcial (solo en el bloqueo total)**

- **Con un lote de 80–90 %, el bloqueo total (D3) hace que la estrategia rígida pierda el lote:** en el 27 % de las réplicas de fresa, el 7 % de res y el 70 % de pollo. La lechuga siempre llega. Las tres estrategias adaptativas no desperdician nada.
- **En el bloqueo total, E2R y E3 recuperan más valor que E1:**
  - fresa: 78,3 y 78,1 % frente a 62,3 %, diferencia significativa;
  - pollo: 71,2 y 71,0 % frente a 24,6 %, significativa;
  - res: 85,8 % frente a 81,5 %, no significativa;
  - lechuga: igual, 94,2 %.
- **E2 (automática sin reporte) supera a E1 solo en pollo.** En lechuga y res pierde 12–25 puntos, porque desvía lotes que habrían llegado.
- **En la frontera de desvío** (80 combinaciones de producto, calidad inicial y duración del bloqueo), E1 pierde el lote entero en 38 combinaciones y una parte en 4. E2R y E3 quedan a 7,3 puntos o menos de la mejor estrategia en todas; E2 cede 4–26 puntos donde continuar convenía.

### H2: la colaborativa supera a la automática donde la regla desvía de más y queda por debajo donde el retardo humano cierra la ventana → **la primera parte se confirma, pero la explica la información**

- **E3 supera a E2** en el 100 % de las réplicas de lechuga, el 93 % de res y el 70 % de fresa en el bloqueo total. Pero **E2R, sin humano, logra exactamente lo mismo**: desvía en las mismas réplicas.
- **El humano no añade valor en este modelo.** E3 nunca supera a E2R en ninguna réplica y queda entre 0 y 0,23 puntos por debajo en promedio, por dos causas: la decisión tarda (el operador responde tras τ_H o el supervisor decide a las 2 h) y el operador a veces rechaza el desvío. La diferencia es pequeña, pero significativa en fresa y pollo.
- **La ventana de desvío nunca se cierra:** E3 no desperdicia. Se observa el costo de esperar, no el cierre que plantea la segunda parte de H2.
- **Lectura honesta:** el operador simulado no sabe nada que el agente no sepa, así que solo puede confirmar o retrasar. Si los operadores reales aportan información propia (por ejemplo, que los reportes de esa vía suelen exagerar), eso solo lo pueden medir las sesiones.

### H3: la confianza del operador converge a un nivel que depende del acierto del agente → **no contrastable en este diseño**

- Juzgado con la información que tenía, **el agente acierta en 427 de 431 viajes con alerta** de las campañas de confianza (falla en 1 de fresa, 2 de res y 1 de pollo). Juzgado con lo que pasó realmente, fallaba en 19.
- Como casi siempre acierta, la confianza final depende de **cuántas veces se le consultó** (correlación de Spearman ρ = 0,95), no de cuánto acierta (ρ = 0,17; p = 0,28).
- Para contrastar H3 haría falta un agente que se equivoque más a menudo: por ejemplo, el LLM real, que en la calibración recomendó desviar siempre, o reportes de vía menos fiables (T-44).

## Decisiones que necesitamos de usted

| Tarea | Decisión | Por qué importa |
|---|---|---|
| **A_n ex ante** | ¿Está de acuerdo con juzgar el acierto con la información disponible al recomendar? | Ya está aplicado (T-56). Cambia la lectura de H3: deja de tener apoyo descriptivo y pasa a no ser contrastable. |
| **T-44** | ¿Hacemos campañas de confianza con un agente que se equivoque más (LLM real o reporte menos fiable) para poder contrastar H3? | Con el agente sustituto, la tasa de acierto casi no varía. |
| **Extensiones** | ¿Alguna de las extensiones debería pasar al caso principal? La que más mueve los resultados es la **capacidad de Pamplona**: con un mayorista que compra 600 kg, E2 desperdicia el 40 % del lote en el bloqueo. | La propuesta no las incluye; hoy solo son sensibilidad. Para fijarlas hacen falta datos reales (masa térmica del furgón, demanda del mayorista, costo por km). |
| **Parámetros del documento de ajustes** | ¿Adoptamos también los demás valores del documento? Son: k_ref ±20 % uniforme (hoy ±10 %); Ea entre 32 y 70,6 kJ/mol (hoy ±10 %); error del reporte log-normal con σ = 0,3 (hoy normal, σ = 0,2); C₀ = 0,7 con rango 0,5–0,9 (hoy 0,5 fijo); el operador decide solo cuando el agente recomienda desviar; la recomendación rechazada se repite siempre. | **k_ref y el error del reporte son los que más mueven los resultados del bloqueo total** (`auditoria/revisiones/T-46_comparativa.md` §7). |
| **T-42** | ¿Con qué licencia publicamos el código y los datos? Pueden tener licencias distintas. | Es necesaria antes de subir el repositorio a un servidor público. |

## Supuestos que conviene validar

La propuesta no da estos valores. Están declarados en `CLAUDE.md` y varios entran en el análisis de sensibilidad.

| Supuesto | Valor usado | Efecto conocido |
|---|---|---|
| Calidad inicial | Q₀ ~ U(0,80; 0,90), del documento de ajustes; «lote recién cosechado» U(0,95; 1,00) como sensibilidad | Con Q₀ ≥ 0,95 el diseño no tiene dilema: E1 no pierde ningún lote |
| Rechazo del operador | «Statu quo» (rechazar = mantener el destino); «contraria» como sensibilidad | Con «contraria», E3 pierde 1,3–4,8 puntos en el bloqueo total y queda 4–5 puntos por debajo de E2R |
| Repetición tras un rechazo | Nueva consulta si cambia la recomendación o el reporte, o si continuar ya no tiene valor y desviar sí; el documento de ajustes la repite siempre | Por decidir; con la regla actual, E3 no desperdicia |
| Conducta del supervisor | Aplica la recomendación del agente | Decide en el 77–90 % de los casos con alerta del bloqueo total |
| Aceptación del operador | Probabilidad = confianza C; una sola tirada por viaje | Con «statu quo», la confianza cambia el número de escalamientos, no el valor |
| Acierto del agente | Ex ante (con la información disponible) | El agente casi nunca falla; H3 no es contrastable |
| Error del reporte de vía | ε ~ N(0; 0,2), truncado a ±0,5 | **El que más afecta a E2R y E3:** con un error de +40 %, E3 pierde 8 puntos en fresa |
| Incertidumbre cinética | k_ref y Ea ±10 % (σ = 5 %); las estrategias deciden con los valores nominales | Decidir con la cinética nominal cuesta como máximo 0,81 puntos |
| Aceptación en destino | Umbral duro: Q ≥ 0,70 en Bucaramanga y ≥ 0,50 en Pamplona | Produce el «todo o nada» de E1 |
| Pesos de los escenarios | Uniformes (0,2) e ilustrativos (D0 0,50; D1 0,20; D2 0,15; D3 0,05; D4 0,10) | Con cualquiera de los dos, E2R y E3 son las mejores en los cuatro productos; faltan datos de frecuencia de cierres (INVÍAS) |

## Qué falta antes de publicar

- **Calibración con un LLM real: hecha y no superada.** Con `gemini-3.1-flash-lite`, el acuerdo con el agente sustituto fue de 7 de 15 casos (47 %; κ = 0), por debajo del 80 % exigido: el modelo recomendó desviar siempre. Costo real: USD 0 (nivel gratuito). Los resultados de E2R y E3 son los de la regla de valor esperado, no los de un LLM. Hay una segunda calibración preregistrada con `gemini-4-carbon` que requiere activar la facturación (unos USD 0,46; T-52).
- **Hallazgos de código abiertos (revisión de Codex, lote 5).** **B1 está corregido** (T-55: la Sala ya no muestra la decisión del ciclo pendiente). Siguen abiertos B2 (el freno de costo de la calibración puede llegar tarde), I1, I3–I7, I11 y los menores, y los flujos E2E S-01 a S-07. No cambian las cifras del diseño, pero B2 debe corregirse antes de cualquier calibración pagada.
- **Diagrama de Simulink.** El script está escrito pero **no se ha ejecutado**: hay que correrlo en un equipo con MATLAB y Simulink (`scripts/simulink/README.md`).
- **Contraste con Vensim.** El modelo de referencia aún no existe; la prueba automática está lista para cuando aparezca el CSV.
- **Revisión sistemática PRISMA.** El protocolo y las matrices están listos; falta ejecutar la búsqueda.
- **Sesiones con operadores.** Calibrarían τ_H, C₀ y la semántica del rechazo, y dirían si el operador aporta información propia (la pregunta que deja abierta H2). La Sala IA de la web ya permite hacerlas. **Condición:** si los participantes usan el asistente con IA, la cuenta del proveedor debe tener la facturación activa.
- **Datos de frecuencia de cierres del corredor (INVÍAS)**, para reemplazar los pesos ilustrativos de los escenarios.
