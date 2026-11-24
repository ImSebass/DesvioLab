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
npm install
npm run dev
```

Vite envía `/api` al motor por el puerto 8000. El motor guarda las corridas y las decisiones interactivas en memoria durante la ejecución de la API. Sala IA muestra la primera recomendación E3 del motor y registra la respuesta con `POST /api/decision`. La corrida reanudada queda disponible en Panel y Seguimiento. [Sitio](http://127.0.0.1:5173) · [Documentación de la API](http://127.0.0.1:8000/docs)

## Build de producción

Desde `web/frontend/`:

```powershell
npm run build
npm run preview
```

El resultado queda en `web/frontend/dist/`. Al servir ese directorio, configura las rutas de la aplicación para que usen `index.html` como respaldo. Para habilitar el motor en producción, reenvía `/api/*` a FastAPI en el mismo origen del sitio.

En modo estático, las cinco vistas consultan los JSON exportados. Si la configuración solicitada coincide con una corrida exportada, se abre esa corrida. Una configuración nueva o una decisión del operador requiere el motor en ejecución. El mapa usa el esquema local del corredor y conserva el desplazamiento, el zoom y la posición del lote.

Los ejemplos históricos del contrato siguen en `web/public/data/mock/`. El generador de fixtures se puede ejecutar desde la raíz con `python -B -m web.backend.generar_fixtures`.
