# Calibración del agente LLM frente al agente sustituto (tarea A16)

> **Calibración con un LLM real ejecutada (T-49, 2026-11-26): NO cumple el criterio.** Con `gemini-3.1-flash-lite`, el acuerdo de acción con el sustituto es **7 de 15 (47 %)**, por debajo del 80 % fijado antes de correr, y el **κ de Cohen es 0,00**. Datos: `docs/04_resultados_articulo/datos/calibracion_llm_real.json`; análisis en el §6. El acuerdo de 15/15 de `calibracion_estratificada.json` usó el cliente `determinista_local`, que llama al propio sustituto (§3): verifica el canal, no la calibración.

> Estado: **verificación de canal superada; calibración con LLM real ejecutada y no superada** (§6). El sustituto **no queda validado** como sustituto de este LLM.

> Datos: `docs/04_resultados_articulo/datos/calibracion_estratificada.json` · Script: `scripts/correr_experimentos.py` (paso 5).

## 1. Qué exige la propuesta

Las réplicas Monte Carlo usan un **agente sustituto por reglas** con el mismo contrato que el agente LLM (`EstadoAgente → RecomendacionAgente`). El sustituto solo es válido si, en **15 corridas** con alerta, coincide con el LLM en al menos el **80 %** de las acciones recomendadas (Fase 5; `CLAUDE.md` §6).

## 2. Qué se ejecutó: casos estratificados

`sim_core.experiments.calibrar_llm_vs_sustituto(n_corridas=15, producto="fresa", semilla_base=42)`. Desde la solicitud 4 del tablero, la función construye por defecto 15 estados de alerta **estratificados** (`construir_estados_calibracion_estratificados`), todos en D3 (bloqueo total con reporte de vía), que es el único escenario donde aparecen alertas en el experimento principal:

| Estrato | Casos | Cómo se construye | VE_continuar | VE_desviar | Acción del sustituto |
|---|---|---|---|---|---|
| Continuar claro | 1–5 | Q = 0,965–0,99, X = 60–80 km, cierre corto reportado | 0,831–0,871 | 0,675–0,691 | continuar (5/5) |
| Desviar claro | 6–10 | Q = 0,75–0,95 con cierre reportado largo: Q_est,rep = 0,58–0,64 < Q_min,E | 0 | 0,524–0,665 | desviar (5/5) |
| Límite | 11–15 | Q = 0,96–0,99, X = 75 km, \|VE_cont − VE_desv\| = 0,014–0,031 | 0,703–0,721 | 0,685–0,729 | continuar 3, desviar 2 |

Para cada estado se pidió una recomendación al sustituto y otra a `recomendar_llm(...)`, y se compararon la acción y los dos valores esperados.

**Resultado:** acuerdo 15/15 (100 %), κ de Cohen = 1,00, error absoluto medio de VE_continuar y de VE_desviar = 0, tasa de caída al sustituto = 0 %. Datos completos, caso por caso: `docs/04_resultados_articulo/datos/calibracion_estratificada.json`.

## 3. Por qué este resultado **no** es todavía la calibración

1. **El "LLM" usado no es un modelo de lenguaje** (`es_llm_real: false` en el JSON). No hay clave de API configurada, así que se usó el cliente por defecto `_cliente_llm_determinista_prompt`. Ese cliente decodifica el `EstadoAgente`, **llama al propio sustituto** y devuelve su respuesta en el formato JSON del LLM. Por construcción, el acuerdo es del 100 % y el error de los VE es 0. El log `logs/agente/interacciones.jsonl` sigue anotando `"modelo": "gpt-4o-mini"` (el nombre configurado), pero desde T-06 cada línea lleva también `"cliente": "determinista_local"`, que deja claro que no respondió un LLM (un cliente HTTP real queda como `"openai"` y uno de prueba como `"inyectado"`). Desde FIX06 y FIX13 la caché está separada por cliente, identidad del cliente y modelo: un acierto de caché (`"cache_hit": true`) solo reutiliza respuestas producidas por ese mismo cliente y modelo. La identidad es el endpoint del cliente HTTP o el `cliente_id` explícito de un cliente inyectado, y se registra en `cliente_id`; un cliente inyectado sin `cliente_id` (o con uno vacío) no usa la caché. Del cliente HTTP, el log guarda solo `esquema://host[:puerto]`: nunca usuario, contraseña, ruta ni consulta de la URL. Así, `cliente` dice la categoría del productor y `cliente_id`, cuál fue (`null` para un inyectado sin identidad declarada, que nunca recibe respuestas de la caché). Una calibración con el LLM real nunca recibe de la caché una respuesta del cliente determinista. Lo que sí se verificó es el **canal**:
   - serialización del `EstadoAgente` al prompt;
   - análisis sintáctico y validación de la respuesta con `desde_dict(RecomendacionAgente, …)`;
   - etiquetado `fuente="llm"`;
   - caché y registro.
2. **El conjunto de casos ya discrimina** (resuelto respecto de la versión anterior, que tenía 15 casos de "continuar" en escenarios sin alertas). Con un LLM real, los 5 casos límite son los que pondrán a prueba la aritmética del modelo, porque una diferencia de 0,014 en VE invierte la acción.
3. **El prompt de sistema prescribe la misma regla del sustituto.** `PROMPT_SISTEMA_AGENTE` describe paso a paso la comparación de valor esperado. Un LLM obediente reproducirá la regla, así que el acuerdo esperado es alto por diseño. La calibración mide entonces si el LLM **aplica la regla de forma fiable** (aritmética, umbrales, formato) y no si aporta un criterio distinto. Esto debe declararse así en el artículo.

## 4. Protocolo para la calibración real (por ejecutar)

| Paso | Detalle |
|---|---|
| Cliente | `_llamar_api_openai_compatible` (`sim_core/agent_llm.py`): endpoint compatible con *chat completions*, configurado con `DESVIOLAB_LLM_API_URL`, `DESVIOLAB_LLM_MODEL` (por defecto `gpt-4o-mini`) y `DESVIOLAB_LLM_API_KEY` (o `OPENAI_API_KEY`) en `.env` (ignorado por git; plantilla en `.env.example`). Si la calibración se lanza por la API HTTP, el servidor necesita además `DESVIOLAB_PERMITIR_LLM=1`. |
| Reproducibilidad | temperatura 0, semilla fija, caché por hash del estado, registro `.jsonl` en `logs/agente/`. |
| Casos | Los 15 estados estratificados del §2 (`construir_estados_calibracion_estratificados`), ya implementados. |
| Métrica | acuerdo de acción ≥ 80 % (criterio de la propuesta). Además: κ de Cohen, error absoluto medio de los valores esperados y tasa de respuestas JSON inválidas (con reintento único y caída al sustituto). |
| Costo | 15 llamadas × ~1,5 k tokens: muy por debajo del rubro de API del presupuesto (COP 160 000). |
| Decisión | si el acuerdo es < 80 %, no usar el sustituto en Monte Carlo sin rediseñarlo y reportar las discrepancias caso por caso. |

Ejecución (T-47): `scripts/calibrar_agente_llm.py`. Sin opciones **solo estima el costo** y no llama a la red. Con `--ejecutar`, y solo si además `DESVIOLAB_PERMITIR_LLM=1` y hay clave, llama al proveedor por el cliente HTTP real (registrado como `"cliente": "openai"` en el log). Escribe `docs/04_resultados_articulo/datos/calibracion_llm_real.json` con el modelo, la fecha, los tokens que informó el proveedor, el costo según los precios dados, el acuerdo, el κ de Cohen, los respaldos al sustituto y la comparación caso por caso (T-49). Se detiene si la estimación con reintentos supera `--tope-usd` (por defecto USD 0,50) o si el proveedor rechaza la clave, la facturación o la cuota (HTTP 401, 402, 403 o 429).

```powershell
python scripts/calibrar_agente_llm.py                                           # estimación, sin red
python scripts/calibrar_agente_llm.py --precio-entrada 0.25 --precio-salida 1.50   # otro modelo (USD por 1 M tokens)
python scripts/calibrar_agente_llm.py --ejecutar                                # llamada real: solo con autorización
```

**Estimación de costo** (supuesto: ≈ 4 caracteres por token y 250 tokens de salida por respuesta). Los 15 estados suman ≈ 7 200 tokens de entrada y 3 750 de salida:
- gpt-4o-mini (USD 0,15 / 0,60 por millón): USD 0,0033, o 0,0067 si todos los casos reintentan;
- gemini-3.1-flash-lite (USD 0,25 / 1,50): USD 0,0074, o 0,015 con reintentos.

Los precios son los de las páginas oficiales de OpenAI y Gemini consultadas el 2026-11-26. En los dos casos el costo es menor que 100 COP con cualquier tasa de cambio razonable.

Gemini se usa con su capa de compatibilidad con OpenAI (`DESVIOLAB_LLM_API_URL=https://generativelanguage.googleapis.com/v1beta/openai/chat/completions`). Con ese host no se envían `seed` ni `response_format`, que su documentación no lista. La temperatura 0 se envía, pero la documentación indica que Gemini 3.6 o posterior y Gemini 4 ignoran los valores de temperatura. Con esos modelos, la reproducibilidad de la calibración no está garantizada y debe reportarse.

Los casos estratificados se usan por defecto (`calibrar_llm_vs_sustituto` también acepta `estados=[...]`).

## 5. Conclusión

- El contrato del agente y la cadena LLM → validación → estrategia funcionan de extremo a extremo.
- **La calibración real no superó el criterio** (§6): 7/15, κ = 0. Los resultados de E3 son resultados **con agente sustituto**, que aplica exactamente la regla de valor esperado del §6 de `CLAUDE.md`. No deben presentarse como resultados de un agente LLM.

## 6. Calibración con LLM real (T-49, 2026-11-26)

### 6.1 Prueba previa del proveedor (una llamada al asistente y una al agente)

Endpoint: capa de compatibilidad con OpenAI de Gemini. Modelo: `gemini-3.1-flash-lite` (el campo `model` de la respuesta lo confirma).

| Comprobación | Resultado |
|---|---|
| Autenticación con `Authorization: Bearer` | Acepta (HTTP 200 en las dos llamadas). Sin cabeceras de aviso ni de obsolescencia. |
| Límite de salida `max_tokens` (asistente) | **Lo respeta.** Con `max_tokens = 40` devolvió 36 tokens y `finish_reason = "length"`: corta la respuesta, a veces a mitad de una cita. Desde T-49, el asistente añade «… (respuesta recortada por el límite de longitud)» y registra `motivo_fin`. |
| Conteo de tokens | **Lo devuelve** en `usage` (`prompt_tokens`, `completion_tokens`, `total_tokens`). Desde T-49, el agente de decisión acumula los tokens del cliente HTTP y los registra por interacción en `logs/agente/interacciones.jsonl`; el asistente ya lo hacía. |
| Temperatura 0 (agente) | **Se acepta sin error.** La respuesta al caso 0 fue idéntica, carácter por carácter, en la prueba previa y en la calibración (dos llamadas). Es coherente con un modelo que respeta la temperatura, pero dos muestras no lo demuestran. |
| `seed` y `response_format` | No se envían a un host de Gemini (T-47); no se probaron. El JSON se valida con reintento: 2 de los 15 casos necesitaron un segundo intento y ninguno cayó al sustituto. |
| Campo extra | Gemini añade `extra_content.google.thought_signature` en el mensaje. El cliente lo ignora. |

### 6.2 Resultados

Mismos 15 estados estratificados del §2 (fresa, D3, semillas 42 + i, 5 «continuar claro», 5 «desviar claro» y 5 «límite»), temperatura 0, sin caché. Criterio fijado antes de correr: acuerdo ≥ 80 %.

| Caso | Estrato | Q_est_rep | Q en Pamplona | α | Sustituto | LLM | ¿Acuerdo? |
|---|---|---|---|---|---|---|---|
| 0–4 | continuar claro | 0,83–0,87 | 0,97–0,99 | 0,70 | continuar | desviar | **no** (5) |
| 5–9 | desviar claro | 0,58–0,64 | 0,75–0,95 | 0,70 | desviar | desviar | sí (5) |
| 10 | límite | 0,705 | 0,984 | 0,70 | continuar | desviar | **no** |
| 11 | límite | 0,715 | 0,979 | 0,70 | continuar | desviar | **no** |
| 12 | límite | 0,702 | 0,969 | 0,74 | desviar | desviar | sí |
| 13 | límite | 0,708 | 0,959 | 0,76 | desviar | desviar | sí |
| 14 | límite | 0,720 | 0,989 | 0,70 | continuar | desviar | **no** |

**Acuerdo 7/15 (47 %); κ de Cohen = 0,00; 0 respaldos al sustituto.** El κ es 0 porque el LLM recomendó **desviar en los 15 casos**: no distingue entre situaciones, así que su acuerdo con el sustituto no supera al del azar.

Tokens: 11 078 de entrada y 3 084 de salida en 15 respuestas válidas. **Costo real: USD 0**, porque la cuenta está en el nivel gratuito (ver la corrección siguiente). Con los precios del nivel de pago de `gemini-3.1-flash-lite` (USD 0,25 / 1,50 por millón) habría costado USD 0,0074 la calibración y USD 0,0008 la prueba previa, más como máximo USD 0,0006 por 2 intentos fallidos sin conteo de tokens.

**Corrección (T-51, 2026-11-26):** el error del §8 muestra que la clave del equipo está en el **nivel gratuito** de la API de Gemini, sin facturación. Las llamadas de T-49 no generaron cobro: **el costo real fue USD 0**. Los USD 0,0074 son lo que habrían costado con los precios del nivel de pago. En el nivel gratuito, Google puede usar el contenido de las peticiones para mejorar sus productos; aquí solo se enviaron estados sintéticos del simulador, sin datos personales.

### 6.3 Por qué no coinciden (en palabras sencillas)

Los 8 desacuerdos tienen la misma causa. En todos, el sustituto dice «continuar» y el LLM dice «desviar».

- Las instrucciones dicen: «si hay reporte de vía, usa `q_est_reporte` como calidad al llegar a Bucaramanga». Ese número **ya incluye la espera** del cierre. Por ejemplo, en el caso 0 vale 0,87 con un cierre estimado de 28 h, muy por encima del mínimo de 0,70.
- El LLM **no usó ese número**. Vio la duración del cierre («28 horas», «36 horas», «79,5 horas»), supuso por su cuenta que la fresa se dañaría y puso el valor de continuar en 0 («el lote será rechazado»). Con continuar en 0, desviar siempre gana.
- Lo hace incluso en el caso 3, donde escribe que la calidad proyectada es 0,831 (más que 0,70) y, a la vez, que el lote se rechaza. Es una contradicción dentro de la misma respuesta.
- En los 7 acuerdos el LLM acierta por la misma razón: allí desviar es de verdad lo mejor. En los casos 12 y 13 (α = 0,74 y 0,76) desviar gana por precio, y el LLM llega a la misma acción, aunque en el 12 también pone continuar en 0 por error.

Es decir: **el sustituto aplica la regla tal como está escrita; el LLM probado no la sigue.** El desacuerdo dice que este modelo no es un agente fiable para E3. No dice que la regla esté mal.

**Es un hallazgo de la investigación, no un fallo del software.** La cadena funcionó de principio a fin: las 15 respuestas llegaron, todas eran JSON válido y ninguna cayó al sustituto. El simulador, el contrato y la validación hicieron lo que debían. Lo que falló fue el razonamiento del modelo de lenguaje: con la regla y el dato correcto delante, recalculó por su cuenta y llegó a otra conclusión. Para el estudio esto importa por sí mismo, porque muestra que un agente de IA genérico y barato puede no reproducir una regla de decisión explícita y sencilla.

### 6.4 Qué significa y opciones (decididas el 2026-11-26, T-51)

Como pide el protocolo, **no se reajustó el sustituto ni se repitió la corrida.** El sustituto **no queda validado** como sustituto de este LLM. Los resultados de E3 de las 1 800 corridas siguen siendo válidos como resultados de la regla de valor esperado (sustituto), que es lo que se simuló.

Decisión del equipo (T-51): se aplican las opciones 1 y 2; la 3 queda condicionada al resultado de la 2 y la 4 se descarta, porque cambiaría el papel de E3 definido en la propuesta (el agente recomienda, no solo explica).

1. **Reportar tal cual** (recomendada como mínimo). Las conclusiones de E3 se presentan como «agente por reglas». El LLM barato probado no sigue la regla, y eso es un resultado en sí: un agente IA genérico puede fallar en la tarea más básica de la recomendación.
2. **Probar un modelo más capaz** (por ejemplo, un Gemini Flash o Pro no «lite», o gpt-4o-mini) con el mismo prompt y los mismos 15 casos. Cuesta centavos. Habría que fijar de antemano el modelo y que el criterio sigue siendo ≥ 80 %, y reportar las dos corridas.
3. **Reforzar el prompt** (por ejemplo: «`q_est_reporte` ya incluye la espera; no la recalcules») y volver a calibrar. Cambia el agente, así que es una calibración nueva, con versión del prompt y registro previo. Tiene riesgo de «ajustar hasta que coincida» y debe declararse.
4. **Darle al LLM los valores esperados calculados** y pedirle solo que explique y elija. Se acerca a un LLM explicador más que decisor, como el asistente de la Sala.

## 7. Segunda calibración preregistrada (T-51)

**Preregistro escrito el 2026-11-26, antes de ejecutar, en un commit propio.** Nada de esta sección se cambia después de correr; los resultados van en el §8.

| Elemento | Valor fijado |
|---|---|
| Modelo | **`gemini-4-carbon`**, con ese identificador exacto en `DESVIOLAB_LLM_MODEL` solo para la ejecución (el `.env` no se toca: la variable se pasa en el comando). |
| Por qué este modelo | La lista de modelos de la API con la clave del equipo (`GET /v1beta/models`, 2026-11-26) incluye la familia Gemini 4. La documentación oficial (aistudio.google.com/docs/models, consultada el 2026-11-26) describe `gemini-4-carbon` como «our most capable reasoning model» y lo marca como estable. Es el más capaz cuyo costo estimado para los 15 casos es menor que USD 1. |
| Precio (documentación oficial, 2026-11-26) | USD 2,00 por millón de tokens de entrada y USD 10,00 por millón de salida, razonamiento incluido, hasta el 30-nov-2026 (después se duplica). |
| Estimación de costo | Supuesto: 3 000 tokens de salida por respuesta, por el razonamiento. Para los 15 casos, unos 7 200 tokens de entrada y 45 000 de salida: **USD 0,46**, o USD 0,93 si todos reintentan. Tope autorizado: **USD 1**. El script se detiene antes de un caso si lo gastado más dos llamadas de cota (1 500 + 8 000 tokens cada una) pudiera superar el tope. |
| Casos y semillas | Los **mismos 15 estados estratificados** del §2 y de T-49 (`construir_estados_calibracion_estratificados(producto="fresa", semilla_base=42)`, semillas 42 + i). |
| Instrucciones | **Las mismas, sin cambios**: `PROMPT_SISTEMA_AGENTE` del commit `bb75b4e` y el `EstadoAgente` en JSON como mensaje del usuario. |
| Parámetros de la petición | Los mismos que en T-49: temperatura 0, sin `seed` ni `response_format` (host de Gemini), sin `reasoning_effort` (nivel de razonamiento por defecto del modelo; en Gemini 4 no se puede desactivar). Única diferencia: tiempo máximo de espera de 120 s (`DESVIOLAB_LLM_TIMEOUT_S=120`), porque un modelo con razonamiento tarda más que 15 s y un tiempo agotado caería al sustituto. |
| Validación de la respuesta | La misma: JSON contra el contrato `RecomendacionAgente`, un reintento y luego respaldo al sustituto (un respaldo cuenta como desacuerdo). |
| Criterio | **Acuerdo de acción ≥ 80 %** (12 de 15), el mismo de la propuesta y de T-49. Se reportan también κ de Cohen, el error de los valores esperados y los respaldos. |
| Si pasa | El sustituto queda validado contra `gemini-4-carbon`, que pasa a ser el modelo por defecto en `.env.example`. Se reportan las dos calibraciones. |
| Si no pasa | No se cambian las instrucciones ni se repite. Se explica la causa y se propone la opción 3 como calibración nueva, con casos nuevos, sin ejecutarla. |
| Salida | `docs/04_resultados_articulo/datos/calibracion_llm_real_2.json` (el script no sobrescribe un archivo existente). Log en `logs/agente/interacciones.jsonl` (no versionado). |
| Temperatura | La documentación de T-47 indica que Gemini 3.6 o posterior y Gemini 4 ignoran la temperatura. Si es así, la corrida no es reproducible al pie de la letra y se reportará como tal. |

Comando:

```powershell
$env:DESVIOLAB_LLM_MODEL = "gemini-4-carbon"; $env:DESVIOLAB_LLM_TIMEOUT_S = "120"
python scripts/calibrar_agente_llm.py --ejecutar --precio-entrada 2 --precio-salida 10 --tokens-salida 3000 --tope-usd 1 --salida docs/04_resultados_articulo/datos/calibracion_llm_real_2.json
```

## 8. Ejecución de la segunda calibración: bloqueada (2026-11-26)

La ejecución con el comando del §7 **no llegó a calificar ningún caso**. El proveedor respondió **HTTP 429 `RESOURCE_EXHAUSTED`** en las dos llamadas del caso 0, y el script se detuvo como estaba previsto. Ninguna llamada fue aceptada: **costo USD 0** y ningún resultado. Por eso no existe `calibracion_llm_real_2.json`.

El mensaje del proveedor lo explica: «Generate content requests per day limit exceeded on **Free Tier**», con un límite de **0** para `gemini-4-carbon`. En palabras sencillas:

- la clave pertenece a un proyecto **sin facturación activada**, que solo usa el nivel gratuito;
- en ese nivel, `gemini-4-carbon` **no está disponible**: su cupo diario es cero, así que no es que se agotara, nunca lo tuvo;
- no es un problema de la clave ni del programa. La clave funciona: autentica y funcionó con `gemini-3.1-flash-lite`, que sí tiene cupo gratuito.

El preregistro del §7 **sigue vigente y sin cambios**. Opciones (decisión del equipo; ninguna ejecutada):

1. **Activar la facturación** en el proyecto de Google AI Studio y ejecutar el mismo comando del §7, con el mismo modelo, casos, instrucciones y criterio. Es la única opción que cumple el preregistro tal como está. El costo estimado es USD 0,46, con tope de USD 1. Los precios de `gemini-4-carbon` se duplican desde el 1-dic-2026, pero aun así la estimación quedaría por debajo de USD 1 sin reintentos (unos USD 0,93); con reintentos, el freno de costo podría detener la corrida.
2. **Nuevo preregistro con el modelo más capaz que tenga cupo gratuito**, si lo hay. Sería un modelo distinto, así que necesita su propio commit de preregistro antes de correr. No se ha comprobado qué modelos tienen cupo gratuito, porque comprobarlo requiere hacer llamadas.

### 8.1 Decisión del equipo (2026-11-26): cierre de T-51

No se activa la facturación ni se hace un preregistro nuevo. La opción 1 (hallazgo) queda como está. La opción 2 queda **preregistrada y no ejecutada** y pasa a trabajo futuro como **T-52**. El preregistro del §7 no se modifica.

- **Qué se necesita:** activar la facturación del proyecto en Google AI Studio y ejecutar el comando del §7.
- **Costo estimado:** unos USD 0,46, o USD 0,93 si todos los casos reintentan; tope USD 1. Desde el 1-dic-2026 el precio de `gemini-4-carbon` se duplica, y la estimación pasa a unos USD 0,93, o más con reintentos. Si se corre después de esa fecha, habrá que decidir antes si se sube el tope, lo que sería un cambio del preregistro que debe constar en un commit previo.
- **Si pasa (≥ 12 de 15):** el sustituto queda validado frente a `gemini-4-carbon` y pasa a ser el modelo por defecto en `.env.example`.
- **Si falla:** ni el modelo más capaz reproduce la regla. Las instrucciones no se cambian ni se repite la corrida; la opción 3 (prompt revisado) se plantea como calibración nueva, con casos nuevos.
