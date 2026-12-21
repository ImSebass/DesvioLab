# Comparación antes y después

## 1. Comportamiento observable

| Aspecto | Antes (`e2341f7`) | Después (rama) |
|---|---|---|
| Seguimiento de `fresa-D3-E3-r007` | La reproducción seguía hasta 72 h; el camión llegaba a las 34,6 h | Se detiene en la llegada (34,6 h); arrastrando más allá, sigue hasta 72 h |
| Respuesta de la IA en la Sala | Citas `[recomendaciones_agente.…]` dentro del texto | Texto limpio y desplegable «Datos citados · N» |
| Cifras de la IA | Sin comprobar | Deben ser el redondeo de un dato del lote; si no, plantilla verificable |
| Modo sin IA | Casi siempre el mismo resumen | Respuesta según la intención (vía, calidad, llegada, aceptar/rechazar…) |
| Textos del motor | «duración 28.99 h», «α=0.70» | «duración 28,99 h», «α=0,70» |
| Pregunta lenta al asistente | A los 7 s pasaba a «Modo sin IA» | Espera 35 s y muestra un error claro si se agota |
| Corrida de 20 000 pasos por la API | Aceptada (riesgo de memoria) | 422 por encima de 1 440 pasos |
| `dt_h = 2` | Aceptado (inestable) | 422 |
| Pruebas | ≈ 695 pytest, 71 Vitest | 770 pytest, 86 Vitest |
| Resultados científicos | Huellas `f086e2bf…`, `366bfa29…` | Idénticas |

## 2. Puntuación ponderada (§17 del programa)

Las notas (0 a 10) son el juicio del auditor a partir de la evidencia citada en esta carpeta; no son una métrica medida.

| Área | Peso | Antes | Después | Justificación |
|---|---|---|---|---|
| Matemática | 20 | 8,5 | 9,0 | Motor correcto y reproducible; se cerraron el caso frontera de `Q_min,D` (CL-03) y la inestabilidad con `dt > 1` (CL-04) sin cambiar resultados |
| Seguridad | 15 | 7,0 | 8,0 | Cupo atómico, IPv6 /64, redacción ampliada, delimitador endurecido, `pages.yml` mínimo; quedan acciones sin SHA |
| Arquitectura y backend | 15 | 7,5 | 8,0 | Memoria acotada y CORS en 500; `api.py` sigue siendo grande |
| IA y humano en el bucle | 15 | 6,0 | 7,5 | Respuestas verificadas y plantillas útiles; validador heurístico sin detección de paráfrasis |
| Frontend y UX | 15 | 7,0 | 8,0 | Fin del seguimiento, esperas, foco, accesibilidad, coma decimal, citas; quedan R-01 a R-04 |
| Pruebas | 10 | 8,0 | 8,5 | +75 pruebas Python, +15 Vitest, revisión independiente; E2E sin ejecutar |
| Infraestructura | 5 | 7,5 | 8,0 | CI y Pages en verde; panel de Render no revisado |
| Documentación | 5 | 7,5 | 8,0 | Informe, changelog, registro y esta carpeta; una fila del informe anterior se corrigió por afirmar una prueba no hecha |
| **Total ponderado** | 100 | **73,8** | **81,8** | |
