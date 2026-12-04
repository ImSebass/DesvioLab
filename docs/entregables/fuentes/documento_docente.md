# Resumen ejecutivo para el docente

## Qué se hizo

Se simuló el transporte refrigerado de un lote perecedero por el corredor Cúcuta–Pamplona–Bucaramanga ante disrupciones viales, con tres estrategias: E1, rígida (nunca se desvía); E2, desvío automático por regla (Industria 4.0); y E3, desvío colaborativo humano–IA (Industria 5.0), en la que un agente recomienda y un operador decide. El diseño de la propuesta suma 1 800 corridas (4 productos × 5 escenarios × 3 estrategias × 30 réplicas). Además se hizo una exploración, fuera del diseño, con 48 combinaciones de calidad inicial y duración del bloqueo. Las corridas son reproducibles con semilla fija y versiones de librerías fijadas. El detalle está en el informe final; los cambios respecto a la propuesta, en la adenda.

Desde la versión del 25 de noviembre, el caso principal usa dos supuestos del documento de ajustes metodológicos del equipo (Semillero GIDAC, 2026), anterior al software y a cualquier resultado: el lote sale con una calidad de 80–90 % (antes, 95–100 %, un rango sin justificación documentada) y, si el operador rechaza la recomendación, el camión mantiene su destino («statu quo»). No se ajustaron parámetros para mejorar los resultados. Los resultados anteriores se conservan como evidencia y como análisis de sensibilidad.

## Resultados por hipótesis

**Tabla 1.** Estado de las hipótesis.

| Hipótesis | Estado | Evidencia principal |
|---|---|---|
| H1: las estrategias adaptativas superan a la rígida en disrupción severa | Apoyo parcial, solo en el bloqueo total | E1 pierde el lote en el 27 % de las réplicas de fresa, el 7 % de res y el 70 % de pollo; E2 y E3 no desperdician |
| H2: la colaborativa supera a la automática donde la regla desvía de más y queda por debajo donde el retardo humano cierra la ventana | Sostenida parcialmente | La primera parte se confirma; de la segunda solo se observa el costo de esperar |
| H3: la confianza converge a un nivel que depende del acierto del agente | Apoyo descriptivo; contraste formal pendiente | Correlación entre acierto y confianza final ρ = 0,49 (p = 0,0015) |

*Nota.* Cifras de `docs/04_resultados_articulo/datos/` (caso principal del 26 de noviembre de 2026).

**H1.** En el bloqueo total (D3), E3 recupera más valor que E1 en fresa (78,1 frente a 62,3 %) y en pollo (71,0 frente a 24,6 %), con diferencias significativas. En res (85,8 frente a 81,5 %) la diferencia no es significativa, y en lechuga son iguales (94,2 %). E2 supera a E1 solo en pollo: en lechuga y res pierde 12–25 puntos porque desvía lotes que habrían llegado. Desviar solo vale la pena cuando el lote no sería aceptado en destino.

**H2.** E3 supera a E2 en el 100 % de las réplicas de lechuga, el 93 % de res y el 70 % de fresa en el bloqueo total. E2 supera a E3 en 16 de las 120 réplicas de D3 porque la decisión tarda, el operador rechaza el desvío o el cierre dura más de lo reportado. Pero la ventana de desvío nunca llega a cerrarse, ya que E3 no desperdicia en ninguna corrida. Por eso el apoyo es parcial. En pollo, la diferencia entre E3 y E2 (71,0 frente a 68,6 %) no es significativa, lo que no prueba que sean iguales.

**H3.** El agente se equivoca, juzgado con la duración real del cierre, en 19 de 431 viajes con alerta de las campañas (12 en fresa y 7 en pollo), y la tasa de acierto es menor que 1 en 11 de las 40 campañas. Sus errores se deben a reportes de vía que sobrestimaron el cierre: con esa información, desviar era razonable. El contraste formal depende de cómo se juzgue el acierto (decisión T-43).

## Decisiones que necesitamos de usted

**Tabla 2.** Decisiones pendientes.

| Tema | Decisión | Por qué importa |
|---|---|---|
| Acierto del agente (T-43) | Juzgarlo con lo que pasó realmente (regla actual) o con la información disponible al recomendar | Cambia cómo aprende la confianza y, por tanto, el contraste de H3 |
| Campañas de confianza (T-44) | Mantener las actuales o hacerlas más largas o con margen más estrecho | Lechuga y res siguen sin errores del agente |
| Otros valores del documento de ajustes | Adoptar k_ref ±20 % uniforme, Ea de 32 a 70,6 kJ/mol, error de reporte log-normal (σ = 0,3) y C₀ = 0,7 | El rango de k_ref y el error del reporte son los que más mueven los resultados del bloqueo total |
| Licencia (T-42) | Elegir la licencia del código y de los datos | Necesaria antes de publicar el repositorio |

## Supuestos que conviene validar

La propuesta no da estos valores. Están declarados como supuestos en el archivo maestro del proyecto y la adenda los resume. Los que más afectan a los resultados son:

- **el error del reporte de vía** (ε ~ N(0; 0,2), truncado a ±0,5): con un error de ±40 %, E3 pierde hasta 8 puntos en fresa;
- **la semántica del rechazo**: con «contraria», E3 pierde 1,3–4,8 puntos en el bloqueo total, y en fresa su ventaja sobre E1 deja de ser significativa;
- **la conducta del supervisor**, que aplica la recomendación del agente y decide en el 77–90 % de los casos con alerta del bloqueo total;
- **el umbral duro de aceptación** (Q ≥ 0,70 en Bucaramanga), que produce el «todo o nada» de E1;
- **el costo del desvío**, que no se modela y sobrestima a E2 y E3 cuando desvían.

## Limitaciones y trabajo pendiente

- **Calibración con un LLM real, hecha y no superada.** Con `gemini-3.1-flash-lite`, el acuerdo con el agente sustituto fue de 7 de 15 casos (47 %; κ = 0), por debajo del 80 % exigido. El modelo recomendó desviar siempre. Costo real: USD 0 (nivel gratuito). Los resultados de E3 son los de la regla de valor esperado, no los de un LLM. Hay una segunda calibración preregistrada con `gemini-4-carbon` que requiere activar la facturación (unos USD 0,46; trabajo futuro T-52).
- **Hallazgos de código abiertos.** La revisión del lote 5 dejó abiertos los hallazgos B1, B2, I1–I7, I11, M1–M3 y M8, y siguen pendientes los flujos E2E S-01 a S-07. No cambian las cifras del diseño, pero B1 (el asistente de la Sala puede anticipar la decisión del supervisor simulado) y B2 (el freno de costo de la calibración puede llegar tarde) deben corregirse antes de las sesiones con personas y de cualquier calibración pagada.
- **Sesiones con operadores.** La Sala IA ya permite hacerlas. Si los participantes usan el asistente con un LLM, la cuenta del proveedor debe tener la facturación activa, porque en el nivel gratuito el proveedor puede usar el contenido para mejorar sus productos.
- **Revisión PRISMA y contraste con Vensim.** El protocolo de la revisión está listo y falta ejecutar la búsqueda. El contraste con Vensim espera el modelo de referencia.

## Referencias

<!-- generadas -->
