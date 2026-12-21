# DesvíoLab web

Aplicación de simulación del corredor Cúcuta–Pamplona–Bucaramanga. El frontend consume la API de `sim_core.api` y los JSON que exporta el motor en `web/public/data/`.

## Desarrollo local

Usa Python 3.11 o posterior y Node.js 22.12 o posterior ([preparar un equipo con Linux](../docs/GUIA_LINUX.md)). Desde la raíz del repositorio, inicia la API en una terminal.

```bash
python -m pip install -e ".[api]"
python -m uvicorn sim_core.api:app --host 127.0.0.1 --port 8000
```

En otra terminal, instala e inicia el frontend.

```bash
cd web/frontend
npm ci
npm run dev
npm test        # pruebas unitarias (Vitest)
```

Vite envía `/api` al motor por el puerto 8000. El motor guarda en memoria, mientras la API está en ejecución, hasta 500 corridas (LRU) y la lista de decisiones interactivas de cada una. [Sitio](http://127.0.0.1:5173) · [Documentación de la API](http://127.0.0.1:8000/docs)

### Sala IA (operador humano en E3)

- **Decisiones por corrida:** sin límite fijo; una por cada ciclo de decisión que abra E3 (`CLAUDE.md` §6, T-12). Tras cada respuesta, `POST /api/decision` re-simula la corrida con la lista de decisiones y la Sala muestra el siguiente ciclo pendiente, si lo hay.
- **Re-consulta:** E3 consulta al agente como máximo una vez por hora simulada mientras la alerta siga activa. Abre un ciclo nuevo si cambia la acción recomendada o el reporte de vía, o si continuar ya no tiene valor y desviar sí. Si el operador rechaza dos veces seguidas la misma recomendación, decide el supervisor; esa regla no se aplica a las decisiones humanas (T-03).
- **Rechazar (T-48):** «no hagas eso», no «haz lo contrario». La Sala envía `aceptada` y la acción recomendada, y el servidor fija `accion_tomada` con el modo por defecto del simulador (`params.MODO_RECHAZO_OPERADOR_DEFAULT`, «statu quo»). Rechazar «continuar» mantiene la ruta. Rechazar «desviar» también la mantiene, y la recomendación vuelve en la siguiente consulta horaria. `dominio.ts` copia el modo solo para el texto bajo los botones (`textoRechazo`); `tests/test_rechazo_sala.py` lo verifica contra `params.py`.
- Tras las decisiones humanas, el resto del viaje lo resuelve el operador simulado. Repetir una decisión ya registrada no cambia nada, y una corrida nueva con `POST /api/simular` reinicia la lista.
- La corrida resultante queda disponible en Panel y Seguimiento.
- **Asistente (T-47):** con el simulador, las preguntas van a `POST /api/sala/preguntar`. El backend responde con el contexto del ciclo pendiente: la web envía `t_h = tf_h` y el backend lo limita a la alerta pendiente. Cada respuesta indica su origen: «IA · modelo» o «Modo sin IA: respuestas predefinidas» (asistente deshabilitado, sin clave, límite de la sesión agotado o error del proveedor). Sin simulador (datos exportados), la Sala usa sus plantillas locales con la misma marca. «Simular D3 con fresa» sigue siendo una orden local, no una pregunta al asistente.

## Build de producción

Desde `web/frontend/`:

```bash
npm run build
npm run preview
```

El resultado queda en `web/frontend/dist/`. Al servir ese directorio, configura las rutas de la aplicación para que usen `index.html` como respaldo. Para habilitar el motor en producción, reenvía `/api/*` a FastAPI en el mismo origen del sitio, o compila con `VITE_API_URL` apuntando a la API en otro dominio (T-60).

**Sitio publicado (T-60).** `.github/workflows/pages.yml` compila con `--base=/DesvioLab/` (GitHub Pages sirve el sitio en esa subruta) y `VITE_API_URL` = la API de Render. `src/rutas.ts` traduce las rutas lógicas de la aplicación (`/sala`, `/data/…`) a las del sitio publicado y envía `/api/…` al otro dominio. Con la API remota, si no responde (el plan gratuito duerme), la web usa los exportados durante un minuto en lugar de esperar 7 s en cada petición, mientras `despertarApi()` espera a que arranque. Para probar la compilación publicada en local: `npm run build -- --base=/DesvioLab/` (en Git Bash, con `MSYS_NO_PATHCONV=1`).

En modo estático, las cinco vistas consultan los JSON exportados. Si la configuración solicitada coincide con una corrida exportada, se abre esa corrida. Una configuración nueva o una decisión del operador requiere el motor en ejecución. El mapa usa el esquema local del corredor y conserva el desplazamiento, el zoom y la posición del lote.

Si la API responde con un error del propio simulador, la web lo muestra y no recurre a los datos exportados. Eso incluye un HTTP 5xx con la cabecera `X-Contract-Version`, aunque el cuerpo llegue truncado, y un 404 con el mensaje `{"error": "No existe el recurso …"}`. Solo cae a los exportados en estos casos:

- la API no responde, o la respuesta no es JSON;
- devuelve un 5xx sin esa cabecera (proxy sin backend);
- devuelve un 404/405 que no es un mensaje del simulador (ruta inexistente).

## Parámetros

La fuente de los parámetros es `sim_core/params.py`. La web los obtiene así:

- **Fichas de producto:** `/api/parametros` (o `parametros.json`) entrega solo `ParametrosProducto` (Eₐ, k_ref, vida útil y fuente). La vista Modelo construye su tabla con ellas.
- **Ruta, umbrales, precio relativo, modo de rechazo, escenarios y nombres del catálogo (H-22, rc.3):** no viajan por la API. Están en `src/catalogo.generado.ts`, que escribe `python -m web.backend.generar_catalogo` desde `sim_core/params.py` (no se edita a mano). `src/dominio.ts` los re-exporta y construye con ellos las descripciones de los escenarios y los textos de la Sala; las etiquetas cortas de la interfaz (p. ej. «Humano–IA») son presentación y viven en `dominio.ts`.
- **Vista Modelo:** quedan notas en texto con valores (km 80 y 200, α).

`tests/test_fixtures_web.py` falla si el catálogo generado no coincide con `params.py`, si `dominio.ts` vuelve a definir sus propias copias o si las notas de la vista Modelo se desalinean.

Los fixtures de `web/backend/` (`generar_fixtures.py`, `mock.py`) importan de `sim_core.params` los productos, la ruta, la cinética, los umbrales, α, I0, τ_u, C_0, τ_C, la capacidad y duración de los escenarios y los rangos de muestreo (T-11, FIX07). Solo quedan literales la conversión de kJ a J y los instantes fijos del viaje ilustrativo `fresa-D3-E3-r007` (inicio a las 2 h, alerta a las 2,5 h, 36 h de bloqueo).

Los ejemplos históricos del contrato siguen en `web/public/data/mock/`. El generador de fixtures se puede ejecutar desde la raíz con `python -B -m web.backend.generar_fixtures`.

## Seguridad: no desplegar la API tal cual

La API está pensada para uso local o en una red de confianza del semillero:

- `/api/*` no tiene autenticación de usuarios. Desde DL-04 tiene límites de tasa por cliente (429), de tamaño (413) y de concurrencia (503), y las decisiones exigen una sesión emitida por el servidor, cuyo reloj acota los instantes (AI-06, rc.3). Cualquiera que llegue al puerto puede, aun así, abrir sesiones y lanzar simulaciones dentro de esos límites. CORS admite los orígenes locales de Vite y los de `DESVIOLAB_CORS_ORIGENES` (orígenes exactos; «*» y los valores mal formados se descartan, T-60).
- `usar_llm=true` está bloqueado (HTTP 422) salvo que el servidor se arranque con `DESVIOLAB_PERMITIR_LLM=1` (T-07). Si se habilita, cada corrida puede llamar al proveedor con la clave del servidor y generar costos.
- El asistente de la Sala está bloqueado salvo `DESVIOLAB_PERMITIR_CHAT=1` (T-47). Tiene un límite por sesión (las sesiones las emite el servidor, 20 por cliente) y un tope diario global persistente en disco (AI-09, rc.3). Un cliente con muchas IP puede agotar ese tope; en Render gratuito, además, se reinicia con cada despliegue.
- Las entradas tienen límites (réplica ≤ 9999, `tf_h` ≤ 720 h, como máximo 20 000 pasos, `error_reporte` ∈ [−0,5; 0,5]) y la memoria está acotada a 500 corridas, pero eso no sustituye la autenticación.

Para exponerla en internet, ponla detrás de un proxy con autenticación y límite de tasa, sirve el sitio y la API en el mismo origen y deja `DESVIOLAB_PERMITIR_LLM` desactivado.

**Excepción decidida por el equipo (T-60, T-61):** la demostración pública en Render corre sin autenticación y con `DESVIOLAB_PERMITIR_LLM=0`. Desde T-61 el asistente de la Sala está activo con una clave de Gemini **del nivel gratuito, en un proyecto sin facturación**: no puede generar costos, pero cualquiera puede agotar la cuota diaria (hay un tope diario y límites por sesión y por cliente, pero no autenticación), y entonces la Sala vuelve a las respuestas predefinidas. Lo demás que puede hacer un abuso es ocupar la CPU del plan gratuito. Antes de habilitar el agente de decisión con LLM, o una clave con facturación, hace falta autenticación y límite de tasa. En el nivel gratuito Google puede usar las conversaciones para mejorar sus productos: no sirve para sesiones con participantes (protocolo HITL §8, L11).

## Fuentes tipográficas

La web usa su tipografía original (anterior al rediseño DL-16, restaurada en rc.4): Urbanist (títulos), Inter (texto) y JetBrains Mono (identificadores y cifras de código), todas con licencia SIL Open Font License 1.1 y servidas desde el propio sitio. `src/assets/fuentes/` contiene los WOFF2 sin modificar de los repositorios oficiales (`rsms/inter` v4.1, `coreyhu/Urbanist` 1.330 y `JetBrains/JetBrainsMono` v2.304), con sus licencias, `AUTHORS.txt`, `SHA256SUMS` por carpeta y `LEEME.md`. `src/styles/fuentes.css` declara las caras con `font-display: swap`. La web no hace solicitudes a terceros (S-19; comprobado por el E2E S-19 y S-21 y por `tests/test_web_estatica.py`).
