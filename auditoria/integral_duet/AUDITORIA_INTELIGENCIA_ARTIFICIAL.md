# Auditoría de la Sala IA y del asistente

## 1. Principios comprobados

- **Sin información futura.** El contexto del asistente se construye con lo que el operador sabe en el instante (`construir_contexto_sala`): duración **estimada** del reporte de vía, nunca la real; sin indicadores finales. Una sonda de 188 casos no encontró filtraciones del futuro (salidas en el entorno de trabajo, no versionadas).
- **Separación de papeles.** El agente determinista (`agent_surrogate.py`) recomienda; el asistente explica; el operador decide. El asistente no sustituye al agente y no hay modelos de pago (Gemini nivel gratuito, `render.yaml`).
- **Modo sin IA.** Si no hay proveedor o se agota el cupo, respuestas predefinidas calculadas con el mismo contexto.

## 2. Hallazgos y mejoras

| ID | Problema | Mejora |
|---|---|---|
| CL-IA-01 | El contexto del ciclo pendiente perdía el estado con la alerta si el supervisor desviaba en el mismo instante | Se conserva el punto con la alerta |
| CL-IA-02/03 | En modo sin IA, casi cualquier pregunta recibía el mismo resumen | Plantillas por intención (recomendación, vía, temperatura, calidad, posición, llegada, umbrales, aceptar/rechazar, indicadores, futuro, fuera de tema) |
| CL-IA-04 | Imitaciones del delimitador de la pregunta | Neutralización (NFKC, entidades, caracteres invisibles, ‹ ›); CL-AUD-09 añade entidades anidadas y la forma ‹/pregunta› |
| CL-IA-05 | Ninguna verificación de la respuesta del LLM | `validar_respuesta_llm`: campos citados existentes, cifras que son el redondeo de un dato del contexto, recomendación igual a la vigente; si no, plantilla (`respuesta_no_verificada`) |
| CL-AUD-05 | La respuesta rechazada devolvía el cupo | Cuenta contra el cupo (hubo llamada) |
| CL-AUD-06 | Citas en bruto en la pantalla (visto en producción) | Desplegable «Datos citados» |
| CL-AUD-09 | Validador demasiado permisivo (tolerancia de una unidad; aceptaba 81 % por 80,2 % o «3 h» sin respaldo); «según» leído como «seguir»; plantillas mal enrutadas («¿Debo ir a Pamplona?» → definición del IR; «¿Qué pasará si acepto?» → «no tengo el resultado final») | Tolerancia de media unidad y constantes exactas; acción buscada en una ventana con negación; orden de intenciones corregido. 9 preguntas de ejemplo en `tests/test_revision_independiente.py` |

## 3. Calidad de las respuestas (producción, antes del despliegue)

Pregunta «¿Por qué desviar?» en `fresa-D3-E3-r007` con `gemini-3.1-flash-lite`: la respuesta coincidía con la recomendación del agente («continuar») y citaba campos del contexto; el defecto era de presentación (citas en bruto). No se midió la exactitud con un conjunto amplio de preguntas reales contra el LLM, para no gastar el cupo gratuito de producción.

## 4. Límites

- El validador es heurístico: no detecta paráfrasis sin «recomienda/sugiere» («lo más prudente es desviar») ni juzga el razonamiento.
- Una cifra que aparece en la pregunta se acepta (el operador puede «sembrar» números; solo le afecta a él).
- Sin memoria conversacional entre preguntas.
- Propuestas que requieren decisión del propietario: salida estructurada (JSON) o llamadas a funciones para separar cifras y texto.
