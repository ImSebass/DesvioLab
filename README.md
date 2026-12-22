# DesvíoLab

[![CI](https://github.com/ImSebass/DesvioLab/actions/workflows/ci.yml/badge.svg)](https://github.com/ImSebass/DesvioLab/actions/workflows/ci.yml)

> English summary: [`README.en.md`](README.en.md).

**Sitio:** https://imsebass.github.io/DesvioLab/ · **API:** https://desviolab-api.onrender.com/docs (plan gratuito: la primera petición puede tardar hasta un minuto)

Modelo de simulación para la resiliencia operativa: estrategias de desvío inteligente de productos perecederos bajo el enfoque de la Industria 5.0. Semillero GIDAC · Grupo A&C.

Corredor Cúcuta → Pamplona → Bucaramanga (200 km). Un camión refrigerado lleva un lote perecedero (fresa, lechuga, carne de res o pollo). Durante el viaje puede ocurrir una disrupción vial o una falla de frío (D0–D4). El simulador compara cuatro estrategias de decisión:

- **E1, rígida:** nunca desvía.
- **E2, reglas Industria 4.0:** desvía cuando la calidad estimada cae por debajo de 0,75.
- **E2R, reglas con reporte de vía:** la misma automatización, pero con la duración reportada del cierre y la regla de valor esperado del agente, sin humano. Separa el valor de la información (E2R − E2) del valor del humano (E3 − E2R).
- **E3, colaborativa humano–IA (Industria 5.0):** un agente recomienda y un operador decide, con un modelo de confianza.

La especificación completa (ecuaciones, parámetros y supuestos) está en [`CLAUDE.md`](CLAUDE.md), que es la fuente única de verdad.

## Estructura

```
DesvioLab/
├── sim_core/     simulador en Python: modelo, estrategias, agentes, Monte Carlo, estadística y API
├── web/          sitio de simulación: frontend/ (React), backend/ (generadores) y public/ (datos exportados)
├── tests/        pruebas de verificación y validación (pytest)
├── scripts/      experimentos, comprobaciones, documentos y preparación del entorno
├── docs/         documentación por fases, resultados, entregables y gestión
├── auditoria/    auditorías, backlog, plan de QA y convenciones
├── material/     guías de estudio y póster (la propuesta no se versiona)
├── CLAUDE.md     especificación: ecuaciones, parámetros, supuestos y reglas (fuente única de verdad)
└── AGENTS.md     instrucciones para agentes de IA
```

| Necesito… | Voy a… |
|---|---|
| Entender el modelo, sus ecuaciones y supuestos | [`CLAUDE.md`](CLAUDE.md) |
| Preparar un equipo con Linux o cambiar de PC | [`docs/GUIA_LINUX.md`](docs/GUIA_LINUX.md) |
| Encontrar un documento, un resultado o un entregable | [`docs/README.md`](docs/README.md) |
| Saber en qué quedó el proyecto y qué sigue | [`docs/gestion/HANDOFF.md`](docs/gestion/HANDOFF.md) |
| Saber qué hace cada script | [`scripts/README.md`](scripts/README.md) |
| Trabajar en el sitio web | [`web/README.md`](web/README.md) |
| Consultar una auditoría | [`auditoria/README.md`](auditoria/README.md) |

## Instalación

Requiere Python 3.11 o posterior y Node.js 22.12 o posterior.

**Linux, macOS o WSL:**

```bash
git clone https://github.com/ImSebass/DesvioLab.git
cd DesvioLab
./scripts/preparar_linux.sh        # crea .venv, instala Python y la web, y copia .env.example a .env
source .venv/bin/activate
python -m pytest -q
```

Los requisitos del sistema, los pasos manuales y los problemas frecuentes están en [`docs/GUIA_LINUX.md`](docs/GUIA_LINUX.md).

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.lock
npm --prefix web/frontend ci
python -m pytest -q
```

Un `.venv` o un `node_modules` creados en un sistema no sirven en el otro: se vuelven a crear en cada equipo.

`requirements.lock` fija las versiones del entorno de referencia (Windows, Python 3.11.9) e instala `sim_core` en modo editable con los extras `api`, `llm` y `dev`. Con él los resultados se reproducen con las mismas librerías que registra `docs/04_resultados_articulo/datos/metadatos.json`. La CI lo instala en Ubuntu con Python 3.11. Sin versiones fijadas: `pip install -e ".[api,llm,dev]"`.

## Uso

### 1. Simular una corrida desde Python

```python
from sim_core.contracts import ConfigCorrida
from sim_core.simulate import simular

r = simular(ConfigCorrida(producto="fresa", escenario="D3", estrategia="E3", semilla=42, replica=0))
print(r.estado, r.indicadores.valor_recuperado_pct, r.indicadores.desperdicio_pct)
```

`simular` también acepta opciones fuera del contrato:

- `rechazo="statu_quo"` (por defecto desde T-46) o `"contraria"`: qué hace el operador de E3 cuando rechaza la recomendación;
- `rango_q0=(a, b)`: rango de la calidad inicial de la réplica (por defecto U(0,80; 0,90); la sensibilidad «lote recién cosechado» usa `(0.95, 1.00)`). No es parte de `ConfigCorrida` ni del `run_id`;
- `nominal=True`: corrida sin muestreo, útil para contrastar con Vensim;
- `extensiones=Extensiones(...)`: inercia térmica, costo del desvío, capacidad de Pamplona, aceptación logística y correlación cinética (`CLAUDE.md` §5.1; apagadas por defecto, fuera del contrato);
- parámetros como `q_d` o `alpha` para análisis de sensibilidad.

### 2. Reproducir los resultados del informe

```bash
python scripts/correr_experimentos.py       # ~25 min: factorial 4×5×30×4, estadística, campañas, sensibilidad, extensiones, figuras 3–6
python scripts/explorar_frontera.py         # 12 000 corridas, varias decenas de minutos: frontera Q0 × duración del bloqueo (figura 7)
python scripts/correr_experimentos.py --q0-recien-cosechado                      # sensibilidad Q0 ~ U(0,95; 1,00)
python scripts/correr_experimentos.py --q0-recien-cosechado --rechazo contraria  # sensibilidad con rechazo «contraria»
```

En Windows, antes: `$env:PYTHONIOENCODING = "utf-8"`. Para regenerarlo todo en orden: `bash scripts/regenerar_todo.sh`, que confirma cada paso en un commit local.

Escriben `web/public/data/` (datos para la web) y `docs/04_resultados_articulo/datos/` y `figuras/`. El caso principal (T-46) usa `Q0 ~ U(0,80; 0,90)` y el rechazo «statu quo»; con `--q0-recien-cosechado` el script escribe en `docs/04_resultados_articulo/sensibilidad/` y no toca la web. Los resultados de T-36 se conservan en `docs/04_resultados_articulo/evidencia/q0_095_100_rechazo_contraria/` (desde T-58 ya no se reproducen byte a byte, porque el diseño incluye E2R y A_n ex ante). Con `--solo-figuras` y `--solo-figura` se rehacen las figuras a partir de los CSV existentes. La semilla base es 42 y la réplica `r` usa la semilla `42 + r` en todas las estrategias (números aleatorios comunes), así que los resultados son reproducibles byte a byte con las versiones de `requirements.lock` (T-15); `docs/04_resultados_articulo/datos/metadatos.json` registra el commit, si el árbol estaba limpio y las versiones de Python, numpy, scipy, pandas, statsmodels y matplotlib usadas.

### 3. Levantar la API y el sitio web

En dos terminales, desde la raíz y con el entorno activado:

```bash
uvicorn sim_core.api:app --reload --port 8000     # terminal 1: API del simulador
npm --prefix web run dev                          # terminal 2: http://127.0.0.1:5173 (Vite envía /api al puerto 8000)
```

Endpoints principales: `GET /api/salud`, `GET /api/parametros`, `POST /api/simular`, `GET /api/corridas`, `GET /api/corridas/{id}`, `GET /api/experimentos/{producto}`, `GET /api/confianza/{producto}`, `GET /api/telemetria/{id}`, `POST /api/agente/recomendar`, `POST /api/sesiones`, `POST /api/decision` y `POST /api/sala/preguntar`. La documentación interactiva queda en `http://127.0.0.1:8000/docs`. La API no tiene autenticación y rechaza `usar_llm=true` (HTTP 422) salvo con `DESVIOLAB_PERMITIR_LLM=1`; antes de exponerla fuera de la máquina, lee el aviso de seguridad de [`web/README.md`](web/README.md). Desde DL-04 (contrato 1.8.0), las decisiones de la Sala y las preguntas al asistente exigen una sesión emitida por el servidor (`POST /api/sesiones`, cabecera `X-Sesion-DesvioLab`): cada sesión decide por su cuenta y la corrida canónica de un `run_id` no cambia nunca. La API limita las solicitudes por cliente (429), el tamaño del cuerpo (413) y las simulaciones simultáneas (503); las variables están en `.env.example`. Los contratos JSON están en `sim_core/contracts.py` y su traducción en `web/frontend/src/types/contracts.ts`.

Sin backend, el sitio lee `web/public/data/` (datos exportados) y, si faltan, `web/public/data/mock/`.

### 4. Vistas del sitio

| Vista | Para qué sirve |
|---|---|
| **Panel** | Configurar una corrida (producto, escenario, estrategia, semilla, réplica) y ver sus indicadores, el mapa del corredor y la calidad Q(t) |
| **Seguimiento** | Reproducir el viaje de un lote: telemetría, capacidad de la vía c(t), vida útil remanente, recomendaciones y decisiones |
| **Experimentos** | Resultados del diseño factorial por producto (E1, E2, E2R y E3): valor recuperado por escenario, destinos y pruebas de Friedman y Wilcoxon-Holm |
| **Sala IA** | Rol del operador en E3: ver la recomendación del agente con sus dos valores esperados y la vida útil remanente, y aceptar o rechazar |
| **Modelo** | Diagramas causal, de Forrester y de bloques (Simulink o su esquema), parámetros por producto y ecuaciones |

### 5. Agente LLM (opcional)

Las réplicas Monte Carlo usan el agente sustituto por reglas. Para usar un LLM real se copia [`.env.example`](.env.example) a `.env` (que no se versiona) y se completan las variables. La API y los scripts lo cargan al arrancar si está instalado el extra `llm` (python-dotenv, incluido en `requirements.lock`); sin él, las variables se toman del entorno.

Los permisos `DESVIOLAB_PERMITIR_*` **se ignoran en `.env`** para que tener una clave guardada no baste para salir a la red. Se definen en la consola que arranca la API: `export DESVIOLAB_PERMITIR_CHAT=1` en Linux o `$env:DESVIOLAB_PERMITIR_CHAT = "1"` en PowerShell.

| Variable | Uso |
|---|---|
| `DESVIOLAB_LLM_API_KEY` (o `OPENAI_API_KEY`) | Clave del proveedor. Nunca en el código, los registros ni los JSON exportados. |
| `DESVIOLAB_LLM_API_URL` | Endpoint compatible con *chat completions* (por defecto `https://api.openai.com/v1/chat/completions`). |
| `DESVIOLAB_LLM_MODEL` | Modelo (por defecto `gpt-4o-mini`). |
| `DESVIOLAB_PERMITIR_LLM` | `1` para que la API HTTP acepte `usar_llm=true`; con cualquier otro valor responde HTTP 422 (T-07). |

Las pruebas nunca llaman a la API del proveedor. La calibración LLM frente al sustituto se describe en [`docs/03_arquitectura_hitl/calibracion_agente.md`](docs/03_arquitectura_hitl/calibracion_agente.md). La calibración con un LLM real (T-49, `gemini-3.1-flash-lite`) dio un acuerdo de 7/15 (47 %, κ = 0), por debajo del 80 % exigido: el sustituto **no** queda validado como reemplazo de ese LLM. La de 15/15 se hizo sin LLM real (`determinista_local`). `scripts/calibrar_agente_llm.py` sin `--ejecutar` solo estima el costo; una segunda calibración preregistrada (T-52) espera autorización económica.

**Gemini.** Los dos usos admiten Gemini por su capa de compatibilidad con OpenAI. Basta poner `https://generativelanguage.googleapis.com/v1beta/openai/chat/completions` en `DESVIOLAB_LLM_API_URL` o en `DESVIOLAB_CHAT_API_URL`, la clave de Google AI Studio y un modelo vigente, por ejemplo `gemini-3.1-flash-lite`. Los nombres de modelo cambian: hay que consultar la lista oficial antes de configurarlo.

### 6. Asistente de la Sala IA (opcional)

La Sala IA tiene un asistente conversacional (`sim_core/asistente.py`, `POST /api/sala/preguntar`) distinto del agente de decisión: **explica, no decide**. El backend arma su contexto solo con lo que el operador sabe en el instante de la decisión pendiente. Sin configurar, o si falla el proveedor, responde con plantillas y la web lo marca «Modo sin IA: respuestas predefinidas».

| Variable | Uso |
|---|---|
| `DESVIOLAB_CHAT_API_KEY` | Clave del proveedor del asistente (solo en el servidor). |
| `DESVIOLAB_CHAT_API_URL` | Endpoint compatible con *chat completions* (vacío = OpenAI; Gemini, arriba). |
| `DESVIOLAB_CHAT_MODEL` | Modelo (por defecto `gpt-4o-mini`). |
| `DESVIOLAB_PERMITIR_CHAT` | `1` para habilitarlo; con cualquier otro valor la Sala responde con plantillas. |
| `DESVIOLAB_CHAT_MAX_PREGUNTAS` | Preguntas al proveedor por sesión (por defecto 20; los aciertos de caché no cuentan). |

Cada intercambio queda en `logs/sala/conversaciones.jsonl` (no versionado). Por defecto (`DESVIOLAB_SALA_REGISTRO=minimo`, DL-06) el registro **no guarda el texto** de la pregunta ni de la respuesta: solo sus huellas SHA-256 y longitudes, el modelo, los tokens, la latencia, si vino de la caché y la sesión seudonimizada. Con `investigacion` guarda el texto, sin credenciales. `DESVIOLAB_REGISTROS_RETENCION_DIAS` purga las líneas antiguas. Nunca se registra la clave. Hay además un tope global diario (`DESVIOLAB_CHAT_MAX_DIA`, 300).

### 7. Publicación en internet (T-60)

El sitio y la API se publican gratis, cada uno por su lado:

- **Sitio:** https://imsebass.github.io/DesvioLab/ · **API:** https://desviolab-api.onrender.com/api/salud (documentación interactiva en `/docs`) · **Código:** repositorio público `ImSebass/DesvioLab`.

- **Web: GitHub Pages.** El repositorio es público y Pages publica desde él. `.github/workflows/pages.yml` compila `web/frontend` en cada push a `main` con la subruta del repositorio (`--base=/DesvioLab/`) y copia `index.html` como `404.html` para que funcionen los enlaces directos (`/seguimiento/…`, `/sala`). Usa los datos ya exportados en `web/public/data/` (no los regenera).
- **API: Render, plan gratuito** (`render.yaml`, «New → Blueprint» en el panel de Render). Se duerme tras 15 min sin uso y tarda hasta un minuto en despertar; mientras tanto la web muestra los datos exportados y reintenta sola. `DESVIOLAB_CORS_ORIGENES` admite el origen de GitHub Pages y `DESVIOLAB_MAX_CORRIDAS` = 200 ajusta la memoria a 512 MB.
- **URL de la API en la web:** variable del repositorio `DESVIOLAB_API_URL` (Settings → Secrets and variables → Actions → Variables); sin ella, `https://desviolab-api.onrender.com`. En la web, `VITE_API_URL` (`web/frontend/src/rutas.ts`).
- **Agente de decisión sin LLM:** `usar_llm` sigue bloqueado en el servidor publicado. La API no tiene autenticación: cualquiera puede lanzar simulaciones, con los límites de entrada de T-07. Ver el aviso de [`web/README.md`](web/README.md).
- **Asistente de la Sala con Gemini gratis (T-61):** `render.yaml` activa el chat con `gemini-3.1-flash-lite` por la capa compatible con OpenAI. La clave (`DESVIOLAB_CHAT_API_KEY`) se pega en el panel de Render y no está en el repositorio; el proyecto de Google no tiene facturación, así que no puede generar costos: si se agota la cuota del día, la Sala vuelve a las respuestas predefinidas. **No usar con participantes reales:** en el nivel gratuito Google puede usar el contenido para mejorar sus productos (protocolo HITL §8, L11).

## Trabajo con agentes de IA

El proyecto se desarrolla con agentes de IA bajo pruebas, revisión y control de versiones. Los roles vigentes están en `CLAUDE.md` §9.1 y las reglas de trabajo en [`AGENTS.md`](AGENTS.md). Las tareas y su historia están en [`docs/gestion/TABLERO.md`](docs/gestion/TABLERO.md) y [`auditoria/BACKLOG_MEJORAS.md`](auditoria/BACKLOG_MEJORAS.md).

## Desarrollo

Antes de entregar una tarea (definición de terminado, `CLAUDE.md` §9.2 regla 9):

```bash
python -m pytest -q
ruff check .                    # sin errores (reglas fijadas en pyproject.toml, T-14)
ruff format --check .           # formato
npm --prefix web run typecheck  # si se tocó web/
npm --prefix web run build      # si se tocó web/
npm --prefix web run lint       # ESLint, si se tocó web/
npm --prefix web test           # pruebas del frontend (Vitest), si se tocó web/
```

Ramas, mensajes de commit y propiedad de archivos: [`AGENTS.md`](AGENTS.md) y [`auditoria/CONVENCIONES.md`](auditoria/CONVENCIONES.md).

## Aviso

`Propuesta Final.docx`, la fuente académica, contiene datos personales de los autores (documentos de identidad y correos), así que **no se versiona**. Desde T-01 está en `.gitignore`, y en T-04 se retiró de todo el historial con `git filter-repo`; los hashes anteriores a esa reescritura se traducen con `auditoria/revisiones/T-04_mapa_hashes.md`. Quien necesite el documento lo pide al equipo; la copia local va en `material/propuesta/` (ignorada). Si alguna vez se versiona, debe ser una versión anonimizada.
