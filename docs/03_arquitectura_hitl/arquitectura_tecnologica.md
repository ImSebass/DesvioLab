# Arquitectura tecnológica del sistema de monitoreo y soporte a la decisión

**Fase 3 · Objetivo específico 3.** La arquitectura se **propone y no se construye**. El simulador la emula: `sim_core/telemetry.py` genera los mismos mensajes que publicaría el vehículo (contrato `MensajeTelemetria`), y `sim_core/api.py` cumple el papel de los servicios de nube ante el tablero web.

---

## 1. Vista por capas

```mermaid
flowchart TB
  subgraph P["1 · Percepción (camión refrigerado)"]
    S1["Sonda de temperatura de pulpa / aire de retorno"]
    S2["Módulo GPS"]
    S3["Indicador tiempo-temperatura (TTI) o RFID por estiba"]
    S4["Humedad relativa (auxiliar)"]
  end
  subgraph B["2 · Borde"]
    G["Pasarela ESP32 o Raspberry Pi<br/>calcula k(T), Q, Q_est (7′)<br/>alerta local · almacena y reenvía"]
  end
  subgraph C["3 · Comunicación"]
    M["MQTT sobre TLS 1.2+, QoS 1 · 4G<br/>LoRaWAN solo en patios y centros de acopio"]
  end
  subgraph N["4 · Nube"]
    BR["Broker MQTT"]
    TS["Base de series de tiempo"]
    MQ["Servicio de modelo de calidad<br/>(sim_core: model.q_est, q_est_reporte)"]
    AG["Servicio de agente IA<br/>(LLM con caché + sustituto de respaldo)"]
    LG["Registro de interacciones (JSONL)"]
    RV["Fuente de reporte de vía<br/>(INVÍAS, autoridades, operador)"]
  end
  subgraph A["5 · Aplicación"]
    UI["Tablero web (web/): alertas, recomendación,<br/>ventana de desvío, registro de decisiones"]
    OP["Operador logístico"]
    SV["Supervisor"]
  end
  S1 & S2 & S3 & S4 --> G --> M --> BR
  BR --> TS --> MQ --> AG
  RV --> AG
  AG --> LG
  MQ & AG --> UI
  UI <--> OP
  UI <--> SV
  G -. alerta local sin cobertura .-> OP
```

## 2. Componentes

| Capa | Componente | Responsabilidad | Emulado en el simulador por |
|---|---|---|---|
| Percepción | Sonda de temperatura (pulpa o aire de retorno), GPS, TTI/RFID, humedad | Medir T(t) y la posición; la humedad queda como variable auxiliar | perfiles `T(t)` y `X(t)` de `disruptions.py` / `integrator.py` |
| Borde | ESP32 o Raspberry Pi | Calcular k(T), Q y Q_est cada minuto. Emitir la **alerta local aunque no haya cobertura** (pantalla o zumbador en cabina). Guardar los mensajes y reenviarlos al recuperar señal | `model.calcular_k`, `model.q_est` |
| Comunicación | MQTT/TLS, QoS 1, 4G; LoRaWAN en patios | Entrega al menos una vez; deduplicación por (`lote_id`, `t_h`) en el broker | serialización `MensajeTelemetria` |
| Nube | Broker, base de series de tiempo, servicio de calidad, agente IA, registro | Persistencia, cálculo de Q_est,rep con el reporte de vía, recomendación y auditoría | `api.py`, `agent_llm.py`, `agent_surrogate.py`, `logs/agente/*.jsonl` |
| Aplicación | Tablero web | Mostrar el estado del lote, la recomendación justificada y la cuenta regresiva de escalamiento; capturar la decisión | `web/` (vistas Seguimiento y Sala IA) |
| Nube | Asistente conversacional (T-47) | Responder las preguntas del operador con el contexto del instante de la decisión, sin decidir | `sim_core/asistente.py`, `POST /api/sala/preguntar`, `logs/sala/*.jsonl` |

## 3. Despliegue (UML, vista simplificada)

```mermaid
flowchart LR
  subgraph Camion["«dispositivo» Camión refrigerado"]
    sensores["«artefacto» firmware de sensores"]
    gw["«nodo» Pasarela de borde<br/>«artefacto» calidad_borde (k, Q, Q_est)"]
  end
  subgraph Nube["«entorno de ejecución» Nube"]
    broker["«nodo» Broker MQTT"]
    api["«nodo» Servicio API<br/>«artefacto» sim_core.api (FastAPI)"]
    db["«nodo» BD series de tiempo"]
    llm["«servicio externo» API LLM"]
  end
  subgraph Cliente["«dispositivo» Navegador del operador"]
    web["«artefacto» web/ (React + TS)"]
  end
  sensores -- "bus I²C / 1-Wire" --> gw
  gw -- "MQTT/TLS :8883" --> broker
  broker --> db
  api -- "consulta" --> db
  api -- "HTTPS (solo con alerta)" --> llm
  web -- "HTTPS REST /api/*" --> api
```

## 4. Flujo de información

| # | Mensaje | Origen → destino | Frecuencia | Contrato |
|---|---|---|---|---|
| 1 | Telemetría (`x_km`, `lat`, `lon`, `temp_c`, `q`, `q_est`, `alerta`, `humedad_pct`) | Borde → broker, tópico `desviolab/lote/telemetria` | 1/min en ruta (el simulador exporta 1 mensaje por paso de 0,25 h) | `MensajeTelemetria` |
| 2 | Reporte de vía (cierre, inicio, duración estimada, capacidad) | Fuente externa → servicio de agente | por evento | `ReporteVia` |
| 3 | Estado para el agente | Servicio de calidad → agente | solo con alerta, máximo 1 por hora | `EstadoAgente` |
| 4 | Recomendación justificada | Agente → tablero | por invocación | `RecomendacionAgente` |
| 5 | Decisión | Tablero (operador o supervisor) → API | por alerta | `DecisionOperador` |
| 6 | Resultado del viaje y acierto A_n | API → registro y modelo de confianza | al cerrar el viaje | `Indicadores.acierto_recomendacion` |

Los contratos están definidos en `sim_core/contracts.py` (v1.0.0) y documentados en `docs/gestion/TABLERO.md` §3.

## 5. Requisitos no funcionales

| Requisito | Decisión |
|---|---|
| Operación sin cobertura | La alerta y el cálculo de Q_est ocurren en el borde. La nube solo añade el reporte de vía y el agente. |
| Trazabilidad (ISO 22000:2018; Res. 2674/2013) | Registro inmutable de telemetría, recomendaciones y decisiones, con marca de tiempo. |
| Costo del LLM | Invocación solo ante alerta, caché por hash del estado y sustituto por reglas como respaldo. |
| Seguridad | TLS en MQTT y HTTPS, credenciales por dispositivo y claves de API en `.env` (plantilla `.env.example`: `DESVIOLAB_LLM_API_KEY`, `DESVIOLAB_LLM_API_URL`, `DESVIOLAB_LLM_MODEL`, `DESVIOLAB_PERMITIR_LLM`; T-05) o un gestor de secretos. En el prototipo, la API HTTP no llama al LLM salvo con `DESVIOLAB_PERMITIR_LLM=1`. Sin datos personales en la telemetría. |
| Reproducibilidad | Temperatura 0 y semilla fija en el LLM; registro JSONL de cada interacción. |

## 6. Implementado frente a propuesto

La arquitectura de las secciones 1–5 es la **propuesta** para un despliegue real. En el proyecto se implementó solo lo necesario para simularla y mostrarla:

| Elemento | Propuesto | Implementado en el repositorio |
|---|---|---|
| Sensores, pasarela del camión y LoRaWAN/celular | Hardware en el vehículo | **No.** `sim_core/telemetry.py` emula los mensajes (`MensajeTelemetria`) a partir de la simulación y de `sim_core/datos/corredor.geojson`. |
| Broker MQTT con TLS | Servicio en la nube | **No.** Los tópicos y la carga útil se reproducen en el contrato; no hay broker ni conexión de red. |
| Cálculo de Q_est en el borde | Pasarela del camión | En `sim_core/model.py` (ecuación (7′) y `Q_est_rep`), dentro de la simulación. |
| Reporte de vía | Servicio externo de estado vial | Muestreado en `sim_core/disruptions.py` con el error ε de CLAUDE.md §5. |
| Agente de IA | LLM con caché y registro | `sim_core/agent_llm.py` (desactivado en todo el trabajo automatizado, `usar_llm=false`) y el sustituto por reglas `sim_core/agent_surrogate.py`, con el mismo contrato. |
| Operador y supervisor | Aplicación del operador | Operador simulado (`sim_core/strategies.py`, `trust.py`) y la Sala IA de la web para las decisiones humanas. |
| Asistente conversacional | Explicación en lenguaje natural al operador | `sim_core/asistente.py` (T-47). Proveedor compatible con OpenAI: OpenAI o la capa de compatibilidad de Gemini. Bloqueado salvo `DESVIOLAB_PERMITIR_CHAT=1`, con límites de costo, caché y respaldo por plantillas. |
| Registro inmutable de trazabilidad | Base de datos con marca de tiempo | **No.** La API guarda las corridas en memoria (LRU de 500) y el agente escribe `logs/agente/*.jsonl`. |
| Autenticación y límite de tasa de la API | Requisito de producción | **No.** La API es de desarrollo (aviso en `web/README.md`); `usar_llm` está bloqueado salvo `DESVIOLAB_PERMITIR_LLM=1`. |

## 7. Arquitectura del software implementado

```mermaid
flowchart LR
  subgraph PY["sim_core (Python)"]
    P["params.py<br/>CLAUDE.md §2–§6"] --> M["model.py + integrator.py<br/>ecuaciones (1)–(12), RK4 y eventos"]
    D["disruptions.py<br/>muestreo por réplica"] --> SIM["simulate.py<br/>simular(ConfigCorrida)"]
    M --> SIM
    ST["strategies.py<br/>E1, E2, E3 + operador"] --> SIM
    AG["agent_surrogate.py / agent_llm.py"] --> ST
    SIM --> MET["metrics.py<br/>indicadores y (8)"]
    SIM --> EXP["experiments.py<br/>factorial, campañas, sensibilidad"]
    EXP --> STA["stats.py<br/>Friedman, Wilcoxon-Holm, LMM"]
    SIM --> TEL["telemetry.py"]
    C["contracts.py<br/>contratos JSON (1.4.0)"]
  end
  SCR["scripts/correr_experimentos.py<br/>scripts/explorar_frontera.py"] --> EXP
  SCR --> EXPORT["export.py"]
  EXPORT --> DATA["web/public/data/*.json"]
  SCR --> DOCS["docs/04_resultados_articulo/datos y figuras"]
  SIM --> API["api.py (FastAPI)<br/>11 endpoints, X-Contract-Version"]
  API -->|HTTP /api| WEB["web/frontend (React + TS)<br/>contracts.ts"]
  DATA -->|sin API| WEB
  C -.paridad: tests/test_contracts_ts.py.- WEB
```

Todo lo que cruza entre Python y la web pasa por `sim_core/contracts.py`, replicado en `web/frontend/src/types/contracts.ts`; `tests/test_contracts_ts.py` falla si los dos lados difieren (T-13). La web funciona con la API o, sin ella, con los JSON exportados (CLAUDE.md §9.2 regla 5).
