# Para la tutora: resultados, decisiones pendientes y supuestos por validar

*DesvioLab · Semillero SIDDFAI · 2026-11-25. Resumen para la reunión de revisión. El detalle está en `docs/04_resultados_articulo/informe_final.md` (sobre todo §4.5, §4.7, §4.8 y §5) y en el borrador del artículo (v0.6).*

## Qué se hizo

Se simuló el transporte refrigerado de un lote por el corredor Cúcuta–Pamplona–Bucaramanga con tres estrategias ante disrupciones viales:
- **E1, rígida:** nunca se desvía.
- **E2, desvío automático por regla** (Industria 4.0).
- **E3, desvío colaborativo humano–IA** (Industria 5.0): un agente recomienda y un operador decide.

El diseño de la propuesta suma **1 800 corridas**: 4 productos × 5 escenarios × 3 estrategias × 30 réplicas. Además se hizo una **exploración** fuera del diseño, con 48 combinaciones de calidad inicial y duración del bloqueo. Todo es reproducible byte a byte con una semilla fija y versiones de librerías fijadas.

## Las tres hipótesis

### H1: las estrategias adaptativas superan a la rígida en disrupción severa → **rechazada en el diseño de la propuesta**

- En las 1 800 corridas **no hubo desperdicio**. A 4 °C el producto se degrada mucho más despacio de lo que duran las disrupciones (de 8 a 45 h).
- Solo el bloqueo total (D3) diferencia a las estrategias, y ahí **gana la rígida**. En fresa, E1 recupera 84,3 % del valor, E3 81,9 % y E2 68,9 %. La regla automática pierde entre 12 y 25 puntos porque desvía todos los lotes sin necesidad: con la vía cerrada estima que el lote llegará con calidad 0.
- **Apoyo descriptivo fuera del diseño:** en **31 de las 48 combinaciones** exploradas, E2 y E3 recuperan más valor y desperdician menos que E1. En 28 la estrategia rígida pierde el lote completo y en 3 lo pierde en parte; son los casos de calidad inicial baja o bloqueos largos. En las otras 17, E1 sigue siendo la mejor.
- **En resumen:** desviar solo vale la pena cuando el lote no sería aceptado en destino.

### H2: la colaborativa supera a la automática donde la regla desvía de más y queda por debajo donde el retardo humano cierra la ventana → **sostenida parcialmente**

- **Se observa la diferencia de rendimiento.**
  - En el bloqueo total, E3 supera a E2 en el 80–83 % de las réplicas, y en el 97–100 % si rechazar significa mantener el destino.
  - Donde desviar es necesario, E3 queda por debajo de E2, aunque por poco: 0,4–0,7 puntos de media, como máximo 5,2.
- **No se observa el mecanismo** que propone la hipótesis. El retardo humano no llega a «cerrar la ventana de desvío». En las 28 combinaciones en que la rígida pierde el lote, E3 siempre desvía, llega a Pamplona y no desperdicia nada. La única excepción está en dos combinaciones de res con pérdida parcial, si rechazar significa mantener el destino: un 3,3 % de desperdicio, de una réplica en que el operador rechazó el desvío y el lote llegó a Bucaramanga por debajo del mínimo. Fue un rechazo, no un cierre de la ventana. La pequeña brecha es compatible con la calidad que el lote pierde mientras se toma la decisión.

### H3: la confianza del operador converge a un nivel que depende del acierto del agente → **no contrastada**

- La confianza evoluciona como predice la ecuación (12): pasa de 0,50 a 0,90 ± 0,09 en 40 viajes.
- Para contrastar H3 haría falta que el acierto del agente variara, y casi no varía:
  - **campañas de confianza:** 0 errores en 384 viajes con alerta;
  - **diseño principal:** 1 error en 120 corridas con recomendación.
- El único error del diseño (pollo, bloqueo total, réplica 17) se debe a que el reporte de la vía sobrestimó la duración del cierre en un 38 %. Con ese dato, el agente calculó que el lote llegaría con 68,6 % de calidad, por debajo del mínimo de 70 %, y recomendó desviar. En realidad habría llegado con ≈ 74 %. **El agente hizo lo correcto con la información que tenía**; no es un error del modelo.
- En la exploración, el agente sí se equivoca en el 8,4 % de los casos (121 de 1 440).
  - 55 son errores de información: el reporte de vía o la cinética, cuando el margen de calidad es estrecho.
  - 66 son recomendaciones **correctas en el momento en que se dieron**, emitidas antes de que empezara el bloqueo, que se cuentan como error porque el acierto se juzga con la duración real del cierre.

## Decisiones que necesitamos de usted

| Tarea | Decisión | Por qué importa |
|---|---|---|
| **T-43** | ¿Cómo juzgamos el acierto del agente (A_n)? **(a)** Con lo que pasó realmente (regla actual), o **(b)** con la información disponible cuando recomendó. | Con (a), el agente «se equivoca» aunque decida bien con lo que sabía (66 de 121 casos en la exploración). Esto cambia cómo aprende la confianza del operador y, por tanto, H3. |
| **T-44** | ¿Hacemos campañas de confianza en condiciones de margen estrecho, con calidad inicial ≤ 0,8 o bloqueos ≥ 72 h? | Es la única forma de que el acierto del agente varíe y H3 se pueda contrastar. Depende de T-43. |
| **T-42** | ¿Con qué licencia publicamos el código y los datos? Pueden tener licencias distintas. | Es necesaria antes de subir el repositorio a un servidor público. |

## Supuestos que conviene validar

La propuesta no da estos valores. Están declarados en `CLAUDE.md` y varios entran en el análisis de sensibilidad.

| Supuesto | Valor usado | Efecto conocido |
|---|---|---|
| Rechazo del operador | «Contraria» (rechazar = hacer lo opuesto); «statu quo» como alternativa | Cambia la magnitud de E3 en 2–7 puntos, no el orden de las estrategias |
| Conducta del supervisor | Aplica la recomendación del agente | Decide en el 73 % de los casos con alerta del bloqueo total (escalamiento) |
| Escalamiento | 2 h sin respuesta, o a < 10 km de Pamplona; segundo rechazo consecutivo de la misma recomendación | Reduce a 0 el desperdicio de E3 en la exploración |
| Aceptación del operador | Probabilidad = confianza C; una sola tirada por viaje | Con C = 0,5, el operador rechaza cerca de la mitad de las recomendaciones que responde |
| Confianza inicial y memoria | C₀ = 0,5; τ_C = 5 viajes | Tras 20 viajes, C va de 0,46 a 0,87 según C₀ |
| Retardo del operador | τ_H ~ U(0,5; 3) h | Un retardo mayor «mejora» a E3 porque activa el escalamiento (efecto del protocolo, no del retardo) |
| Error del reporte de vía | ε ~ N(0; 0,2), truncado a ±0,5 | Causa el único error del agente en el diseño |
| Incertidumbre cinética | k_ref y Ea ±10 % (σ = 5 %); las estrategias deciden con los valores nominales | Decidir con la cinética nominal no costó valor en el diseño |
| Calidad inicial | Q₀ ~ U(0,95; 1) | Con Q₀ bajo, el desvío pasa a tener valor (exploración) |
| Descarte del lote perdido e inventario | τ_W = 1 h; I₀ = 1 000 kg | Los indicadores son relativos; τ_W solo cambia el índice de resiliencia |
| Aceptación en destino | Umbral duro: Q ≥ 0,70 en Bucaramanga y ≥ 0,50 en Pamplona | Produce el «todo o nada» de E1 |
| Costo del desvío | No se modela (km de regreso, combustible) | Sobrestima a E2 y E3 cuando desvían |

## Qué falta antes de publicar

- **Calibración con un LLM real.** Todas las réplicas usan un agente sustituto por reglas con el mismo contrato que el LLM; la prueba con un LLM real necesita una clave de API.
- **Contraste con Vensim.** El modelo de referencia aún no existe; la prueba automática está lista para cuando aparezca el CSV.
- **Revisión sistemática PRISMA.** El protocolo y las matrices están listos; falta ejecutar la búsqueda.
- **Sesiones con operadores.** Calibrarían τ_H, C₀ y la semántica del rechazo; la Sala IA de la web ya permite hacerlas.
