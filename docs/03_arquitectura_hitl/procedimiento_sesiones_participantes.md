# Procedimiento de las sesiones piloto con participantes (Sala IA)

**Fecha de redacción:** 2026-12-08. **Versión:** borrador 0.1 para revisión del equipo, el docente y el comité de ética.

> **Estado. No se ha realizado ninguna sesión.** No hay participantes reclutados, ni consentimientos firmados, ni datos de sesiones, ni aprobación ética. Nada de lo que sigue es un resultado. `τ_H` ~ U(0,5 ; 3) h, `C_0 = 0,5` y `τ_C = 5` viajes siguen siendo **supuestos** (`CLAUDE.md` §3.6 y §5); este procedimiento describe cómo se podrían calibrar. Es un documento de trabajo, **no es asesoría jurídica**: las normas que cita deben confirmarse con la oficina jurídica y el comité de la institución. Complementa y precisa el §8 y el §9 de `protocolo_hitl.md`, y es coherente con ADR-03 de `docs/gestion/DECISIONS.md` (registro mínimo por defecto; el modo de investigación exige aval ético).

## 1. Objetivo y preguntas

Estudio **piloto, exploratorio y descriptivo** para obtener una primera estimación empírica de tres supuestos del modelo, no para demostrar ninguna hipótesis:

| Pregunta | Parámetro del modelo | Dato que la responde |
|---|---|---|
| P1. ¿Cuánto tarda una persona en decidir tras una alerta? | `τ_H` ~ U(0,5 ; 3) h | `DecisionOperador.retardo_h` |
| P2. ¿Con qué frecuencia acepta la recomendación del agente, y cambia con la experiencia? | `p_acep = C_n`; `C_0`; `τ_C` | `DecisionOperador.aceptada` por caso y orden |
| P3. ¿Qué espera la persona que ocurra al rechazar? | Semántica del rechazo («statu quo» o «contraria», `CLAUDE.md` §6) | Entrevista (pregunta fija) |
| P4 (secundaria). ¿Qué pregunta al asistente antes de decidir? | Diseño del asistente | Conteo de preguntas; texto solo en modo `investigacion` |

H3 (convergencia de `C`) **no** se contrasta aquí: con 12 casos por participante solo se obtiene una idea del nivel inicial y de la dirección del aprendizaje.

## 2. Aprobaciones y requisitos previos (ninguno obtenido todavía)

| Requisito | Detalle | Quién | Estado |
|---|---|---|---|
| Aval del docente tutor | Aprobar el procedimiento y confirmar si la investigación requiere evaluación ética | Docente | Pendiente |
| Revisión del comité de ética o el órgano equivalente de la institución | Presentar este procedimiento, el formato de consentimiento y los instrumentos. Con participantes humanos y texto libre registrado, la decisión de si es «sin riesgo» o requiere evaluación es del comité, no del equipo. Si la institución aplica la Resolución 8430 de 1993 del Ministerio de Salud (normas para la investigación en salud; verificada en la página del ministerio el 2026-12-08), el comité dirá si le es aplicable a un estudio que no es de salud | Equipo y comité | Pendiente |
| Tratamiento de datos personales | Ley Estatutaria 1581 de 2012 (protección de datos personales; verificada en la Secretaría del Senado el 2026-12-08): autorización previa del titular, finalidad informada, derecho a conocer, actualizar y suprimir sus datos y política de tratamiento de la institución. Confirmar con la oficina jurídica el detalle (autorización, responsable y encargado del tratamiento, registro de bases de datos si aplica) | Oficina jurídica | Pendiente |
| Política de propiedad intelectual y de datos de la institución | Quién custodia los datos, dónde se guardan y por cuánto tiempo | Institución | Pendiente |
| Cuenta del proveedor del asistente con **facturación activa**, o asistente en modo sin IA | Condición obligatoria de `protocolo_hitl.md` §8 (decisión del 2026-11-26): en el nivel gratuito el proveedor puede usar el contenido de las preguntas | Equipo | Pendiente (verificar antes de cada sesión) |
| Sala IA funcionando con el servidor local, sin la API publicada | Evita que las preguntas de los participantes salgan por un servidor sin control del equipo | Equipo | Pendiente |

**No empezar el reclutamiento hasta tener, como mínimo, la respuesta escrita del comité (o la constancia de que no se requiere) y el aval del docente.**

## 3. Participantes

- **Población:** integrantes del semillero y, si el comité lo permite, estudiantes o profesionales con alguna experiencia en logística. Tamaño: ver §8 (mínimo 3, como en `protocolo_hitl.md` §8; se recomienda 5 a 8 para que las estimaciones sean menos inestables).
- **Voluntariedad.** Participar no afecta notas, evaluaciones ni la permanencia en el semillero. **Conflicto de poder:** si el docente califica a los participantes, no debe estar presente, no debe conocer quién participó ni ver datos identificados; los datos que él reciba serán agregados o seudonimizados. Las personas que desarrollaron el modelo pueden participar, pero **sus datos se analizan por separado** (conocen el sistema y sesgarían τ_H y la aceptación) y se declara así.
- **Incentivos:** ninguno económico (protocolo §8).
- **Criterios de exclusión sugeridos:** menores de edad; quien no pueda dar el consentimiento; quien dependa jerárquicamente del investigador que conduce la sesión (si no se puede evitar, que conduzca otra persona).

## 4. Consentimiento informado (esquema del formato)

El formato escrito (en español, lenguaje llano, una o dos páginas) debe contener, y el comité puede exigir más:

1. **Título y responsables:** nombre del estudio, grupo y semillero, investigador principal y docente tutor, datos de contacto de un integrante del equipo (`‹correo institucional del equipo›`, a completar por el equipo, nunca correos personales de terceros en el repositorio).
2. **Propósito:** «aprender cómo toman decisiones las personas con apoyo de un agente de IA en una simulación de transporte de perecederos, para ajustar un modelo». Aclarar que **se evalúa el sistema, no a la persona**: no hay respuestas correctas ni calificación.
3. **Procedimiento y duración:** 30–40 minutos, 12 casos simulados, un cuestionario corto y una entrevista breve. No hay riesgo físico; el riesgo previsto es mínimo (cansancio, incomodidad al equivocarse).
4. **Qué datos se registran** (lista cerrada, ver §5): código de participante, decisiones, tiempos, aceptación o rechazo, respuestas del cuestionario y de la entrevista (notas, no grabación de voz; si se grabara, pedir autorización aparte), preguntas escritas al asistente (**solo** si el modo es `investigacion`) y el modo del asistente que vio.
5. **Asistente de IA:** explicar que es un asistente automático que **no decide**, que puede equivocarse, que **no debe escribir datos personales** (nombres, cédula, contactos) en sus preguntas, y **qué proveedor lo hace funcionar** y si sus preguntas salen del equipo (con la facturación activa, el proveedor declara no usar el contenido para mejorar sus productos, según la política que el equipo debe comprobar de nuevo antes de la sesión; sin IA, las respuestas son plantillas locales).
6. **Voluntariedad y retiro:** puede negarse o retirarse en cualquier momento sin consecuencia. Hasta el momento en que los datos se anonimicen de forma irreversible (§5), puede pedir que se borren los suyos usando su código.
7. **Confidencialidad:** resultados reportados de forma agregada; ninguna tabla identifica a una persona (con una muestra de 3 a 8, no se publican datos individuales ni combinaciones que permitan reconocerla).
8. **Conservación y destino:** dónde se guardan, quién accede y por cuánto tiempo (§5); uso exclusivamente académico (informe final, artículo, ajuste del modelo).
9. **Derechos del titular** (Ley 1581 de 2012: conocer, actualizar, rectificar y suprimir) y cómo ejercerlos.
10. **Si hay dudas o quejas:** contacto del docente y del comité de ética.
11. **Autorización de tratamiento de datos personales** como sección separada, firmada.
12. **Firma y fecha** del participante y del investigador, en dos copias. Se firma **antes** de la sesión; la copia firmada se guarda fuera del repositorio y **separada** de los datos de la sesión.

## 5. Minimización de datos, modos de registro, seudonimización y retención

### 5.1 Qué se recoge y qué no

| Dato | ¿Se recoge? | Notas |
|---|---|---|
| Nombre, cédula, correo, teléfono | **Solo** en el formato de consentimiento y en la tabla de claves (§5.2); **nunca** en los datos de la sesión | |
| Código de participante (P01, P02, …) | Sí | Es el `sesion_id` de la Sala |
| Decisiones: `t_alerta_h`, `t_decision_h`, `retardo_h`, `aceptada`, `accion_recomendada`, `actor`, `escalado` | Sí | Salen de `ResultadoCorrida.decisiones`, no del registro de chat; no dependen del modo `minimo` o `investigacion` |
| Orden del caso, tipo de caso (continuar claro, desviar claro, límite) y semilla de la corrida | Sí | Para el análisis; son del diseño, no personales |
| Preguntas al asistente: número por caso | Sí (en ambos modos) | Línea JSONL con longitud y huella |
| Preguntas y respuestas **en texto** | **Solo** con `DESVIOLAB_SALA_REGISTRO=investigacion` y aval ético | Texto redactado (sin claves), pero **no** anonimizado: puede contener datos personales que el participante escriba |
| Autorreporte de confianza 1–7 antes y después | Sí | Cuestionario en papel o formulario sin correo |
| Experiencia previa en logística | Opcional, **solo en rangos** (ninguna / < 1 año / 1–3 años / > 3 años) | Con 3 a 8 personas, un dato fino puede identificar a alguien; no se reporta por persona |
| Edad, género, programa académico | **No** | No se necesitan para las preguntas P1–P4 |
| Audio o video | **No** | |
| Modo del asistente (IA o plantilla) que vio cada participante | Sí | Puede influir en τ_H y la aceptación |

### 5.2 Modos de registro de la Sala (`DESVIOLAB_SALA_REGISTRO`)

| Modo | Qué guarda `logs/sala/conversaciones.jsonl` | Cuándo usarlo |
|---|---|---|
| `minimo` (por defecto) | Sin texto de la pregunta ni de la respuesta; solo huellas SHA-256, longitudes, modelo, tokens, latencia, si vino de la caché y la sesión seudonimizada con HMAC | Recomendado para el piloto si el comité no autoriza guardar texto. Permite contar preguntas y medir uso, no analizar su contenido |
| `investigacion` | El texto de la pregunta y la respuesta, redactado de credenciales (`privacidad.redactar`) | Solo con aval del comité y con el consentimiento informando que se guarda el texto. Para P4 cualitativa |

Reglas comunes:

- Poner en el `.env` del servidor de las sesiones una `DESVIOLAB_SAL_SEUDONIMO` propia de **al menos 16 caracteres** (si no, la sal es aleatoria por proceso y las sesiones no se pueden enlazar tras un reinicio). La sal vive solo en el servidor y no se comparte.
- El `sesion_id` que escribe el investigador al abrir la sesión es el **código** (P01…), nunca el nombre.
- `redactar` quita claves de API, no datos personales: instruir al participante para que no los escriba, y revisar el texto antes de analizar o citar en modo `investigacion`.
- La tabla de claves (código ↔ nombre) y los consentimientos firmados se guardan **fuera del repositorio**, cifrados o en un lugar con acceso restringido a una persona, separados de los datos de sesión.
- Los datos de decisiones se guardan fuera del repositorio: el §8 de `protocolo_hitl.md` indica archivar `GET /api/corridas/{run_id}` por participante y caso, porque la API conserva las corridas solo en memoria (LRU de 500) y las pierde al reiniciarse. Exportarlas **al cerrar cada caso**, no al final del día.
- Nunca se suben al repositorio (ni a `material/`, que no se versiona pero está en el mismo disco de trabajo): datos de sesiones, tabla de claves, consentimientos o notas de entrevista con nombres.

### 5.3 Retención y borrado — propuesta, a fijar por el comité

| Dato | Conservación propuesta | Borrado |
|---|---|---|
| Consentimientos firmados y tabla de claves | Hasta el cierre del proyecto (`protocolo_hitl.md` §8) o el plazo que fije el comité | Destruir la tabla de claves al terminar el análisis, para que los datos queden anonimizados de forma irreversible |
| Registro de la Sala (JSONL) | Solo el tiempo necesario para el análisis; fijar `DESVIOLAB_REGISTROS_RETENCION_DIAS` (por ejemplo, 90 días, a decidir) para la purga automática de líneas antiguas | Con la purga y borrado manual de los archivos exportados |
| Decisiones seudonimizadas y respuestas del cuestionario | Hasta el cierre del proyecto; después, solo la versión agregada | Por código, si alguien se retira antes de anonimizar |
| Texto libre de preguntas (modo `investigacion`) | Solo si el comité lo autoriza; se revisa y se eliminan datos personales antes de citar | Al terminar el análisis |

## 6. Diseño de la sesión

**Antes de la primera sesión (congelar por escrito, como en el preregistro T-51):** la lista de casos, el orden, las preguntas del cuestionario y de la entrevista y el plan de análisis de §9. Cambiar algo después se anota como desviación.

| Elemento | Especificación |
|---|---|
| Casos | 12 por participante (`protocolo_hitl.md` §8): 4 claros para continuar, 4 claros para desviar y 4 límite, en orden aleatorio por participante (semilla del orden registrada). Son corridas E3 reales del simulador con `usar_llm = false`. **Hay que fijar antes de las sesiones, con una regla numérica, qué es «claro» y qué «límite»** (por ejemplo, por el margen entre `VE_continuar` y `VE_desviar`); ese umbral lo decide el equipo y no se ha definido todavía |
| Caso de práctica | Uno, fuera de los 12, con feedback del investigador; **no se analiza** |
| Asistente | Un modo por participante (IA o plantilla, `DESVIOLAB_PERMITIR_CHAT`), anotado. Si se quiere comparar los dos modos, asignarlos al azar y balanceados; con tan pocos participantes la comparación sería solo descriptiva |
| Información al participante | La misma del operador simulado: Q, `Q_est`, reporte de vía con la duración **estimada**, ambos valores esperados y su fuente (regla de presentación de `protocolo_hitl.md` §6). La Sala no muestra la duración real ni el resultado final mientras hay un ciclo por decidir (T-55) |
| Duración | 30–40 min: bienvenida y consentimiento (5), práctica (5), 12 casos (≈ 15–20), cuestionario y entrevista (10) |
| Guion de la entrevista (preguntas fijas) | (1) «Al rechazar una recomendación, ¿qué esperaba que hiciera el camión?» (P3). (2) «¿Cuándo confió más en el agente y cuándo menos?» (3) «¿Qué le faltó para decidir?» (4) «¿Qué preguntó al asistente y por qué?». Notas escritas, sin nombres |
| Registro por sesión | Código, fecha, modo de registro, modo del asistente, nivel de facturación verificado, versión del software (hash del commit), semilla del orden, incidencias técnicas (formato de §10) |

**Cómo se mide τ_H hoy y qué hay que declarar.** En el código actual de la Sala (`web/frontend/src/views/Sala.tsx`, leído el 2026-12-08) el cronómetro cuenta **segundos reales** y los presenta como minutos simulados: `t_decision_h = t_alerta_h + min(2, segundos/60)`, y el escalamiento ocurre a los 120 «minutos» (2 minutos reales). Es decir, la Sala comprime el tiempo **60 veces** (1 s real = 1 min simulado), de modo que el rango supuesto U(0,5 ; 3) h corresponde a 30–180 s de reflexión real y el límite de 2 h, a 120 s. Esta equivalencia es un **supuesto de diseño de la Sala que no encontré documentado** en los textos leídos (`protocolo_hitl.md` §8 solo habla de «tiempo desde la alerta hasta la decisión»), así que debe declararse en el consentimiento y en el informe. Tres límites que hay que reconocer: (a) τ_H medido así es el tiempo de decisión **con la atención puesta**, una cota inferior del retardo de un operador real, que también tarda en ver la alerta; (b) la comprensión del tiempo hace que una pausa breve pese mucho en horas simuladas; (c) un participante que no decide en 120 s deja el dato **censurado** en 2 h (escalamiento). Decisión pendiente del equipo y del docente, registrada antes de las sesiones: si se mantiene la escala 1 s = 1 min, si se cambia, o si el retardo se complementa con la pregunta de entrevista «¿cuánto tardaría en ver la alerta en su trabajo?».

## 7. Qué se mide

| Variable | Fuente | Definición | Uso |
|---|---|---|---|
| τ_H (tiempo de decisión) | `retardo_h` de cada decisión | Horas **simuladas** entre la alerta y la decisión (1 s real = 1 min simulado en la Sala actual), con el límite de 2 h del escalamiento (observación censurada si llega al límite) | P1 |
| Aceptación | `aceptada` | `true` si acepta la recomendación; también cuando rechaza «continuar» (`aceptada = false`, el camión sigue) | P2 |
| Aceptación vs. `C_n` | Cálculo propio | `C_n` que el modelo asignaría en ese viaje (con `C_0 = 0,5`, `τ_C = 5`) frente a la aceptación observada | P2 |
| Acierto `A_n` ex ante de cada caso | `sim_core/acierto.py` (cálculo determinista, sin mostrarlo al participante) | Si la recomendación era la mejor con la información disponible (`CLAUDE.md` §3.6) | P2 |
| Preguntas al asistente por caso | `logs/sala/conversaciones.jsonl` | Conteo por caso y participante; categorías solo en modo `investigacion` | P4 |
| Confianza autorreportada 1–7 | Cuestionario | Antes y después de los 12 casos | P2 (complemento) |
| Expectativa al rechazar | Entrevista | Respuesta cualitativa a la pregunta (1) | P3 |
| Modo del asistente visto | Registro de sesión | IA o plantilla | Covariable |

## 8. Tamaño de la muestra (razonamiento de piloto)

No hay un cálculo de potencia para H1–H3: **es un piloto**, y el objetivo es estimar parámetros con una incertidumbre que se declara, y detectar problemas del procedimiento. Lo que sigue es aritmética sobre supuestos explícitos, **no** una garantía.

- **Decisiones disponibles:** 12 por participante. Con 3 participantes son 36, con 5 son 60 y con 8 son 96.
- **Aceptación (proporción).** Si las 12 decisiones de cada persona fueran independientes, el intervalo de Wilson del 95 % para una proporción de 0,5 tendría una semiamplitud de ≈ 0,155 (36 decisiones), 0,123 (60) y 0,098 (96). Pero las decisiones de una misma persona **no son independientes**. Con un efecto de agrupamiento (efecto de diseño `1 + 11ρ`) y una correlación intraclase `ρ` **supuesta** (0,1; 0,3; 0,5, sin dato que la respalde), la muestra efectiva se reduce y la semiamplitud sube: con 5 participantes, a ≈ 0,17; 0,23 y 0,27; con 8, a ≈ 0,14; 0,19 y 0,23. Conclusión: con 3 a 8 personas solo se puede distinguir una aceptación casi nula o casi total de una intermedia; no se puede afirmar que `C_0 = 0,5` sea correcto.
- **τ_H.** Para U(0,5 ; 3) h la desviación estándar es 2,5/√12 ≈ 0,72 h. Para detectar un desplazamiento de la media de 0,5 h (α = 0,05, potencia 0,8, prueba bilateral de una media; en la escala actual de la Sala, 30 s reales) hacen falta ≈ 16 observaciones independientes; con las mismas `ρ` supuestas, eso equivale a unos 3, 6 y 9 participantes de 12 casos (ρ = 0,1; 0,3; 0,5). Para 0,3 h, ≈ 8, 16 y 25. Esto supone que la escala de tiempo de la Sala (§6) se acepta como proxy.
- **Recomendación:** 5 a 8 participantes (mínimo 3, del protocolo §8); ampliar solo si el comité y el docente lo aprueban y el análisis preregistrado lo justifica. Si el número efectivo es menor, el análisis queda **descriptivo** y se dice así.
- Los participantes que hayan desarrollado el modelo se cuentan aparte y no suman a estas cifras.

## 9. Plan de análisis (preregistrar antes de ver datos)

1. **Descripción:** por participante y global, mediana y rango intercuartílico de τ_H, tasa de aceptación por tipo de caso y por posición del caso (1–12), número de preguntas al asistente. Gráficos individuales, sin ocultar a nadie salvo por anonimato.
2. **τ_H frente al supuesto U(0,5 ; 3) h:** con la escala de tiempo declarada (§6), comparar la distribución empírica con el modelo mediante la función de distribución acumulada y un intervalo de confianza **por bootstrap agrupado por participante** (remuestrear personas, no decisiones). Tratar las decisiones en el límite de 2 h como censuradas (estimación tipo Kaplan–Meier). Con pocos participantes, no reportar valores p como evidencia confirmatoria.
3. **`p_acep` y `C_0`:** estimar la aceptación del primer caso de cada participante y la aceptación global con su intervalo (Wilson por participante o método de agrupamiento, declarando `ρ`). Contrastar la serie observada con la trayectoria que predice la ecuación (12): `C_{n+1} = C_n + λ(A_n − C_n)`, `A_n` ex ante de cada caso (§7) y `τ_C = 5`. Como `A_n` casi siempre es 1 para este agente (`CLAUDE.md` §10), `C` debería subir de forma monótona; si se observa otra cosa (por ejemplo, la aceptación depende del tipo de caso y no del orden), se informa. Un modelo logístico mixto (efecto aleatorio por participante) solo se ajusta si hay suficientes participantes (≈ 8 o más); si no, descriptivo.
4. **λ (`τ_C`):** estimarlo (mínimos cuadrados sobre la serie de aceptación por orden de caso) solo como exploración, con la advertencia de que 12 casos por persona dan una identificación débil.
5. **Semántica del rechazo:** codificar la respuesta de la entrevista (1) en tres categorías (esperaba que siguiera, que hiciera lo contrario, no sabe) por dos codificadores independientes, y reportar el conteo. Compara con la regla vigente («statu quo», `CLAUDE.md` §6).
6. **Asistente:** conteo y, en modo `investigacion`, categorías de las preguntas (por ejemplo, calidad, reporte de vía, duración, fuera de tema), codificadas por dos personas. Sin inferencia causal.
7. **Reglas de honestidad:** (a) lo observado **no** reajusta un parámetro del modelo para mejorar una gráfica (`CLAUDE.md` §9.2 regla 3); cualquier cambio de `τ_H`, `C_0`, `τ_C` o del rechazo se propone, se discute con el docente y se registra en `CLAUDE.md` §11 como supuesto con su evidencia; (b) se reportan todos los participantes y casos recogidos, también los excluidos por problemas técnicos, con el motivo; (c) se informa que son pocos participantes y del semillero (muestra de conveniencia), por lo que no se generaliza a operadores reales.

## 10. Riesgos y mitigación

| Riesgo | Mitigación |
|---|---|
| Presión sobre los participantes (semillero, docente que califica) | Voluntariedad escrita, el docente fuera de la sesión y sin acceso a datos identificados, un investigador no jerárquico conduce la sesión |
| Reidentificación en una muestra pequeña | Códigos, ningún dato demográfico, rangos de experiencia, reporte agregado, destrucción de la tabla de claves |
| Datos personales en preguntas libres | Instrucción previa, modo `minimo` por defecto, revisión del texto antes de analizar si se usa `investigacion` |
| El proveedor del asistente usa el contenido | Facturación activa o modo sin IA; verificar y anotar el nivel de la cuenta antes de cada sesión |
| Sesgo por conocer el modelo | Datos de quienes lo desarrollaron, por separado |
| Efecto de aprendizaje y fatiga | Orden aleatorio, caso de práctica, máximo 40 minutos |
| Deseabilidad social («aceptar para quedar bien») | Instrucción de que no hay respuestas correctas ni se califica; preguntas de entrevista abiertas |
| Fallo técnico (API, red, reinicio que borra corridas) | Exportar cada caso al cerrarlo; incidencias anotadas; repetir el caso desde su semilla |
| Mensaje de «Modo sin IA» sin que el participante lo entienda | Mencionarlo en la introducción y en el consentimiento |

## 11. Lista de verificación previa a la primera sesión

| Paso | Hecho |
|---|---|
| Aval del docente por escrito | No |
| Respuesta del comité de ética (o constancia de que no se requiere) | No |
| Revisión jurídica del formato de consentimiento y de la autorización de datos (Ley 1581 de 2012) | No |
| Decisión sobre el modo de registro (`minimo` o `investigacion`) y la retención | No |
| Decisión sobre mantener o cambiar la escala de tiempo de la Sala (1 s real = 1 min simulado) y declararla (§6) | No |
| Regla numérica de «caso claro» y «caso límite», lista de casos y orden congelados | No |
| Cuestionarios y guion de entrevista congelados | No |
| Plan de análisis (§9) preregistrado en un commit propio | No |
| Facturación del proveedor activa verificada, o asistente en modo sin IA | No |
| `DESVIOLAB_SAL_SEUDONIMO` propia configurada; `DESVIOLAB_REGISTROS_RETENCION_DIAS` fijada | No |
| Lugar seguro, fuera del repositorio, para consentimientos, claves y datos | No |
| Prueba general con una persona del equipo (datos descartados) | No |
