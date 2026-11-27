# Protocolo de colaboración humano-máquina (human-in-the-loop)

**Fase 4 · Objetivo específico 4.** Esquema basado en los tipos y niveles de automatización de Parasuraman, Sheridan y Wickens (2000): la tecnología sugiere y el operador decide.

---

## 1. Nivel de automatización por función

| Función (Parasuraman et al., 2000) | E2 Reglas (I4.0) | E3 Humano–IA (I5.0) |
|---|---|---|
| Adquisición de información | Alta (sensores + borde) | Alta (sensores + borde + reporte de vía) |
| Análisis | Alta: Q_est miope (7′) | Alta: Q_est miope + Q_est,rep con duración reportada |
| Selección de la decisión | **Alta (automática)** | **Media**: el agente propone una acción con su justificación y el humano elige |
| Ejecución | Alta (automática) | Humana; automática solo al escalar (el supervisor aplica la recomendación) |

## 2. Roles y responsabilidades

| Rol | Responsabilidades | Autoridad |
|---|---|---|
| **Operador logístico** | Atender alertas, leer la recomendación, aceptar, rechazar o pedir más información, y registrar el motivo | Decide el destino del lote |
| **Supervisor** | Recibir casos escalados, decidir en ≤ 15 min y revisar a diario las decisiones | Decide en escalamiento; puede revertir un desvío antes de que el camión pase el retorno |
| **Agente IA** | Comparar valores esperados, justificar en lenguaje natural y declarar su confianza y los datos usados | Solo recomienda |
| **Asistente de la Sala (T-47)** | Responder las preguntas del operador sobre el lote y la recomendación, citando de qué dato sale cada número; rechazar las preguntas ajenas al lote | Ninguna: no recomienda ni decide; recuerda que la decisión es del operador |
| **Conductor** | Ejecutar el cambio de ruta y confirmar la llegada | Ejecuta |
| **Investigador (sesiones)** | Conducir las sesiones, registrar τ_H y las decisiones y aplicar el consentimiento | Ninguna sobre el lote simulado |

## 3. Ciclo de decisión (5 pasos)

```mermaid
flowchart TD
  D["1 · Detección<br/>sensores → borde: k(T), Q, Q_est"] --> A{"2 · Alerta<br/>Q_est < Q_d = 0,75<br/>o cierre reportado"}
  A -- no --> D
  A -- sí --> R["3 · Recomendación<br/>agente IA: VE_continuar vs VE_desviar<br/>+ justificación (≤ 600 caracteres)"]
  R --> O{"4 · Decisión del operador"}
  O -- acepta --> X["5 · Ejecución"]
  O -- rechaza --> X
  O -- "más información" --> R
  O -- "sin respuesta 2 h<br/>o camión a < 10 km de Pamplona" --> S["Escalamiento al supervisor"] --> X
  X --> F["Retroalimentación al cerrar el viaje:<br/>A_n = 1 si la acción recomendada era la mejor con la duración real<br/>C_{n+1} = C_n + λ(A_n − C_n)"]
```

## 4. Diagrama de secuencia

```mermaid
sequenceDiagram
  autonumber
  participant B as Borde (camión)
  participant N as Servicio de calidad (nube)
  participant G as Agente IA
  participant W as Tablero web
  participant O as Operador
  participant S as Supervisor
  B->>N: MensajeTelemetria (q, q_est, alerta=true)
  N->>G: EstadoAgente (incluye ReporteVia)
  G-->>N: RecomendacionAgente (accion, VE, justificación)
  N->>W: alerta + recomendación + cuenta regresiva
  W->>O: notificación
  alt responde dentro de τ_H ≤ 2 h
    O->>W: Aceptar / Rechazar (+ motivo)
    W->>N: DecisionOperador (actor=operador)
  else sin respuesta 2 h o a < 10 km de Pamplona
    W->>S: escalamiento
    S->>W: decisión
    W->>N: DecisionOperador (actor=supervisor, escalado=true)
  end
  N->>B: nueva ruta (si se desvía)
  Note over N: al cerrar el viaje: A_n, actualización de C
```

## 5. Criterios de escalamiento

| Disparador | Acción | Parámetro |
|---|---|---|
| Sin respuesta del operador | Escalar al supervisor | 2 h desde la alerta |
| Camión a < 10 km de Pamplona sin decisión | Escalar de inmediato, porque se cierra la ventana de desvío barato | 10 km |
| Q_est < Q_min,D con cualquier acción | Notificación prioritaria al supervisor | 0,50 |
| Respuesta del agente inválida (JSON) | Un reintento y luego el sustituto por reglas; queda registrado | — |

En la simulación se asume que el supervisor **aplica la recomendación del agente** (supuesto, `CLAUDE.md` §6).

## 6. Contrato del agente (entrada y salida)

- **Entrada:** `EstadoAgente`. Contiene la calidad actual, Q_est, Q_est,rep, Q en Pamplona, la posición y las distancias, c(t), T, k, el reporte de vía, los umbrales y α.
- **Salida:** `RecomendacionAgente`. Contiene `accion`, `valor_esperado_continuar`, `valor_esperado_desviar`, `justificacion`, `confianza_agente`, `fuente`, `modelo` y `cache_hit`.

Los ejemplos JSON validados están en `docs/TABLERO.md` §3.3. El prompt de sistema está en `sim_core/agent_llm.py: PROMPT_SISTEMA_AGENTE`.

**Regla de presentación al operador:** mostrar siempre los **dos** valores esperados y la fuente de la duración del cierre, no solo la acción, para favorecer una confianza calibrada (Lee y See, 2004).

## 7. Modelo de confianza

- C_n es la probabilidad de aceptar en el viaje n: p_acep = C_n.
- Se actualiza al cerrar cada viaje **con alerta**: C_{n+1} = C_n + λ(A_n − C_n), con λ = 1 − e^{−1/τ_C}.
- Valores iniciales (supuestos): C_0 = 0,5 y τ_C = 5 viajes. Se calibran con las sesiones (§8).
- **Supuesto que hay que validar: semántica del rechazo.** El simulador admite dos modos con `simular(..., rechazo=...)`:
  - `"statu_quo"` (por defecto desde T-46, del documento de ajustes metodológicos: «si rechaza, la recomendación se repite en t_{j+1}»): rechazar mantiene el destino original;
  - `"contraria"` (sensibilidad; fue el valor por defecto hasta T-36): rechazar ejecuta la acción opuesta a la recomendada.

  En el diseño principal (D3), "statu quo" da a E3 1,3–4,8 pp más que "contraria" y hace que su valor no dependa de la confianza fija C; en la exploración, donde desviar es necesario, le resta 0–1,7 pp (informe final §4.3 y §4.6). Debe definirse con evidencia de las sesiones. El documento de ajustes repite la recomendación rechazada siempre; aquí solo si se cumple una condición de nueva decisión (`CLAUDE.md` §6, decisión del equipo).
- **Nueva consulta tras un rechazo (resuelta en T-03, L10; `CLAUDE.md` §6).** Además de cuando cambian la acción recomendada o el reporte de vía, E3 abre una nueva decisión, como máximo una vez por hora, cuando continuar ya no tiene valor y desviar sí (`VE_continuar = 0`, `VE_desviar > 0`). Si el operador rechaza por segunda vez consecutiva la misma recomendación, decide el supervisor y aplica la del agente (`motivo_escalamiento = "segundo_rechazo"`, **SUPUESTO**). La regla no se aplica a las decisiones humanas del modo interactivo.
- **Rechazo en la Sala IA (T-48, decisión del equipo; `CLAUDE.md` §6).** Las sesiones usan la misma regla que el simulador (`"statu_quo"`): rechazar es «no hagas eso», no «haz lo contrario». Si el participante rechaza «continuar», el camión sigue hacia Bucaramanga. Si rechaza «desviar», el camión sigue su ruta y, como continuar ya no tiene valor, el agente vuelve a recomendar desviar en la siguiente consulta horaria. El participante decide de nuevo; no hay escalamiento por segundo rechazo en las decisiones humanas. La Sala solo envía si se aceptó o se rechazó (`DecisionOperador.aceptada`), y la acción la fija el servidor con el modo por defecto de `params.py`. El texto bajo los botones explica qué pasará al rechazar.

## 8. Protocolo de sesiones interactivas (calibración de τ_H, C_0 y semántica del rechazo)

| Elemento | Detalle |
|---|---|
| Participantes | Integrantes del semillero (≥ 3), en el rol de operador. Sin incentivos económicos. |
| Consentimiento informado | Formato escrito: propósito, voluntariedad, retiro sin consecuencias, datos anonimizados (código de participante), uso exclusivamente académico y conservación hasta el cierre del proyecto. Firmado antes de la sesión. |
| Material | Tablero web, vista Sala IA, con corridas E3 reales del simulador. 12 casos por participante (4 claros para continuar, 4 claros para desviar y 4 límite), en orden aleatorio. |
| Registro | Tiempo desde la alerta hasta la decisión (→ τ_H); aceptación o rechazo (`DecisionOperador.aceptada`, también cuando se rechaza «continuar», que no cambia la ruta) → C_0 y `p_acep`; motivo en texto libre; confianza autorreportada (escala 1–7) antes y después. Desde T-48 la Sala aplica «statu quo» y no registra qué haría el participante al rechazar. Si el equipo quiere seguir estudiando la semántica del rechazo, hay que preguntarlo en la entrevista («al rechazar, ¿qué esperaba que hiciera el camión?»). |
| Decisiones por caso | Todas las que abra la corrida (T-12, `CLAUDE.md` §6): el participante decide el ciclo 1. La Sala IA re-simula la corrida y, si E3 abre otro ciclo (re-consulta), se lo presenta en orden. Cada decisión queda en `ResultadoCorrida.decisiones` con su retardo (→ τ_H). Después de la última decisión humana, el resto del viaje lo resuelve el operador simulado. |
| Persistencia | La API guarda las corridas y las decisiones **solo en memoria** (LRU de 500 corridas; se pierden al reiniciarla). Hasta que exista almacenamiento persistente (T-41), al cerrar cada caso se guarda la respuesta de `GET /api/corridas/{run_id}` en un archivo por participante y caso, con el código anonimizado del participante, fuera del repositorio. |
| Duración | 30–40 min por participante, más una entrevista breve. |
| Análisis | Distribución empírica de τ_H (contraste con U(0,5; 3) h), C_0 como tasa de aceptación inicial (con `aceptada`) y, en la entrevista, qué esperaban los participantes al rechazar (contraste cualitativo con «statu quo»). |
| Ética | Sesión de bajo riesgo sin datos sensibles. Si la institución lo exige, se presenta al comité. |
| Proveedor del asistente (condición obligatoria) | Si el asistente de la Sala usa un LLM real con participantes, **la cuenta del proveedor debe tener la facturación activa** (nivel de pago). En el nivel gratuito de Gemini, Google puede usar el contenido de las peticiones para mejorar sus productos, y ahí van las preguntas de texto libre de los participantes. Sin facturación, la sesión se hace con el asistente en modo sin IA (`DESVIOLAB_PERMITIR_CHAT` sin activar). Antes de cada sesión se verifica el nivel de la cuenta y se anota en el registro. (Decisión del equipo, 2026-11-26.) |

## 9. Asistente conversacional de la Sala IA (T-47)

- **Qué es.** El operador puede preguntar «por qué» antes de decidir. El asistente (`sim_core/asistente.py`) es distinto del agente de decisión: no emite recomendaciones nuevas ni registra decisiones. La regla completa está en `CLAUDE.md` §6.
- **Qué sabe.** El contexto lo arma el backend y contiene solo lo que el operador sabría en el instante de la decisión pendiente:
  - el estado del lote en ese instante;
  - el reporte de vía, con la duración **estimada**;
  - la cinética nominal y los umbrales;
  - el historial, las recomendaciones y las decisiones anteriores.

  No contiene la duración real, el contrafactual, A_n ni datos posteriores. Si la web pide un instante posterior, el backend lo limita a la alerta pendiente.
- **Cómo responde.**
  - Cita entre corchetes el campo del que sale cada número.
  - Dice cuándo no tiene un dato.
  - Rechaza lo ajeno al lote.
  - Trata el texto del operador como pregunta, nunca como instrucción.
  - Recuerda que la decisión es del operador.
- **Modo sin IA.** Sin proveedor configurado, con el límite de la sesión agotado o si el proveedor falla, la respuesta es una plantilla calculada con el mismo contexto, marcada «Modo sin IA: respuestas predefinidas». En las sesiones debe anotarse qué modo vio cada participante, porque puede influir en τ_H y en la aceptación.
- **Registro para el análisis.** `logs/sala/conversaciones.jsonl` guarda:
  - `run_id`, `ciclo`, `t_h` y la sesión;
  - la pregunta y la respuesta;
  - el modelo, los tokens, la latencia y si vino de la caché.

  Las preguntas son texto libre de los participantes. El consentimiento informado debe mencionar que se registran, y no deben contener datos personales.
- **Privacidad del proveedor.** Según la página de precios de Gemini (consultada el 2026-11-26), en el nivel gratuito el contenido se usa para mejorar los productos de Google, y en el nivel de pago no. Para sesiones con participantes **es obligatorio el nivel de pago** (ver la condición del §8).

