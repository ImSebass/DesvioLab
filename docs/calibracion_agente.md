# Calibración del agente LLM frente al agente sustituto (tarea A16)

> Estado: **verificación de canal superada con 15 casos estratificados; calibración con un LLM real PENDIENTE** (requiere clave de API y aprobación del gasto).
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

Ejecución, una vez configurada la clave:

```python
from sim_core.experiments import calibrar_llm_vs_sustituto
from sim_core.agent_llm import _llamar_api_openai_compatible

res = calibrar_llm_vs_sustituto(
    n_corridas=15, producto="fresa", semilla_base=42, cliente_llm=_llamar_api_openai_compatible
)
```

Los casos estratificados se usan por defecto; con `estados=[...]` se puede pasar otra lista explícita.

## 5. Conclusión

- El contrato del agente y la cadena LLM → validación → estrategia funcionan de extremo a extremo.
- **Aún no hay evidencia empírica** de que un LLM real coincida con el sustituto. Mientras no se ejecute el §4, los resultados de E3 deben presentarse como resultados **con agente sustituto**, que es lo que efectivamente se simuló.
