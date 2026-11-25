# DesvíoLab web

Aplicación de simulación del corredor Cúcuta–Pamplona–Bucaramanga. El frontend consume la API de `sim_core.api` y los JSON que exporta el motor en `web/public/data/`.

## Desarrollo local

Usa Python 3.11 o posterior y Node.js 22.12 o posterior. Desde la raíz del repositorio, inicia la API en una terminal.

```powershell
python -m pip install -e ".[api]"
python -m uvicorn sim_core.api:app --host 127.0.0.1 --port 8000
```

En otra terminal, instala e inicia el frontend.

```powershell
cd web/frontend
npm ci
npm run dev
npm test        # pruebas unitarias (Vitest)
```

Vite envía `/api` al motor por el puerto 8000. El motor guarda en memoria, mientras la API está en ejecución, hasta 500 corridas (LRU) y la lista de decisiones interactivas de cada una. [Sitio](http://127.0.0.1:5173) · [Documentación de la API](http://127.0.0.1:8000/docs)

### Sala IA (operador humano en E3)

- **Decisiones por corrida:** sin límite fijo; una por cada ciclo de decisión que abra E3 (`CLAUDE.md` §6, T-12). Tras cada respuesta, `POST /api/decision` re-simula la corrida con la lista de decisiones y la Sala muestra el siguiente ciclo pendiente, si lo hay.
- **Re-consulta:** E3 consulta al agente como máximo una vez por hora simulada mientras la alerta siga activa. Abre un ciclo nuevo si cambia la acción recomendada o el reporte de vía, o si continuar ya no tiene valor y desviar sí. Si el operador rechaza dos veces seguidas la misma recomendación, decide el supervisor; esa regla no se aplica a las decisiones humanas (T-03).
- Tras las decisiones humanas, el resto del viaje lo resuelve el operador simulado. Repetir una decisión ya registrada no cambia nada, y una corrida nueva con `POST /api/simular` reinicia la lista.
- La corrida resultante queda disponible en Panel y Seguimiento.

## Build de producción

Desde `web/frontend/`:

```powershell
npm run build
npm run preview
```

El resultado queda en `web/frontend/dist/`. Al servir ese directorio, configura las rutas de la aplicación para que usen `index.html` como respaldo. Para habilitar el motor en producción, reenvía `/api/*` a FastAPI en el mismo origen del sitio.

En modo estático, las cinco vistas consultan los JSON exportados. Si la configuración solicitada coincide con una corrida exportada, se abre esa corrida. Una configuración nueva o una decisión del operador requiere el motor en ejecución. El mapa usa el esquema local del corredor y conserva el desplazamiento, el zoom y la posición del lote.

Si la API responde con un error del propio simulador, la web lo muestra y no recurre a los datos exportados. Eso incluye un HTTP 5xx con la cabecera `X-Contract-Version`, aunque el cuerpo llegue truncado, y un 404 con el mensaje `{"error": "No existe el recurso …"}`. Solo cae a los exportados en estos casos:

- la API no responde, o la respuesta no es JSON;
- devuelve un 5xx sin esa cabecera (proxy sin backend);
- devuelve un 404/405 que no es un mensaje del simulador (ruta inexistente).

## Parámetros

La web no duplica los parámetros del modelo. Los productos, la cinética, los umbrales y los escenarios llegan por `/api/parametros` o `parametros.json`. En el código solo quedan las posiciones de la ruta, `L_P_KM` y `L_KM`, en `src/dominio.ts`; `tests/test_fixtures_web.py` comprueba que coincidan con `sim_core/params.py`. Los fixtures de `web/backend/` (`generar_fixtures.py`, `mock.py`) toman todos sus valores de `sim_core.params` (T-11).

Los ejemplos históricos del contrato siguen en `web/public/data/mock/`. El generador de fixtures se puede ejecutar desde la raíz con `python -B -m web.backend.generar_fixtures`.

## Seguridad: no desplegar la API tal cual

La API está pensada para uso local o en una red de confianza del semillero:

- `/api/*` no tiene autenticación, ni límite de tasa, ni cuotas por usuario. Cualquiera que llegue al puerto puede lanzar simulaciones y registrar decisiones. CORS solo admite los orígenes locales de Vite.
- `usar_llm=true` está bloqueado (HTTP 422) salvo que el servidor se arranque con `DESVIOLAB_PERMITIR_LLM=1` (T-07). Si se habilita, cada corrida puede llamar al proveedor con la clave del servidor y generar costos.
- Las entradas tienen límites (réplica ≤ 9999, `tf_h` ≤ 720 h, como máximo 20 000 pasos, `error_reporte` ∈ [−0,5; 0,5]) y la memoria está acotada a 500 corridas, pero eso no sustituye la autenticación.

Para exponerla en internet, ponla detrás de un proxy con autenticación y límite de tasa, sirve el sitio y la API en el mismo origen y deja `DESVIOLAB_PERMITIR_LLM` desactivado.
