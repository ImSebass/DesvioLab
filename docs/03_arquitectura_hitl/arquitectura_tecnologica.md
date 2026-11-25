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

Los contratos están definidos en `sim_core/contracts.py` (v1.0.0) y documentados en `docs/TABLERO.md` §3.

## 5. Requisitos no funcionales

| Requisito | Decisión |
|---|---|
| Operación sin cobertura | La alerta y el cálculo de Q_est ocurren en el borde. La nube solo añade el reporte de vía y el agente. |
| Trazabilidad (ISO 22000:2018; Res. 2674/2013) | Registro inmutable de telemetría, recomendaciones y decisiones, con marca de tiempo. |
| Costo del LLM | Invocación solo ante alerta, caché por hash del estado y sustituto por reglas como respaldo. |
| Seguridad | TLS en MQTT y HTTPS, credenciales por dispositivo y claves de API en `.env` (plantilla `.env.example`: `DESVIOLAB_LLM_API_KEY`, `DESVIOLAB_LLM_API_URL`, `DESVIOLAB_LLM_MODEL`, `DESVIOLAB_PERMITIR_LLM`; T-05) o un gestor de secretos. En el prototipo, la API HTTP no llama al LLM salvo con `DESVIOLAB_PERMITIR_LLM=1`. Sin datos personales en la telemetría. |
| Reproducibilidad | Temperatura 0 y semilla fija en el LLM; registro JSONL de cada interacción. |
