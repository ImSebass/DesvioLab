# Auditoría de arquitectura

**Estructura.** `sim_core` concentra el modelo (`integrator.py`, `simulate.py`, `strategies.py`, `metrics.py`), el agente determinista (`agent_surrogate.py`), el agente LLM opcional bloqueado en producción (`agent_llm.py`, `DESVIOLAB_PERMITIR_LLM=0`), el asistente de la Sala (`asistente.py`), sesiones y límites (`sesiones.py`), privacidad (`privacidad.py`) y la API (`api.py`). El frontend consume la API o, si no responde, datos exportados (`web/frontend/src/api/datos.ts`). El contrato `contracts.py` ↔ `types/contracts.ts` está versionado (1.8.0).

**Puntos fuertes observados.**
- Separación clara entre motor determinista, agente y asistente explicativo: el asistente no decide ni recibe el futuro (`asistente.py`, contexto «solo con lo que el operador sabría en el instante t»).
- Reproducibilidad: semillas explícitas y huellas de regresión.
- Degradación controlada: datos exportados si la API duerme (Render Free).

**Riesgos.**
- `api.py` mezcla en un solo módulo rutas, límites, caché y orquestación de la Sala (≈ 1 000 líneas): cambios de cupo y de sesión exigen cuidado (CL-02 y CL-AUD-05 tocaron esa zona).
- La caché global está acotada (CL-01) pero las corridas guardadas por sesión no tienen presupuesto de puntos propio; la revisión independiente midió ≈ 0,9 MB por corrida de 1 440 pasos (peor caso con 100 sesiones × 2 corridas ≈ 180 MB en Render, tolerable).
- El agente LLM de decisión y el asistente comparten configuración de proveedor; el asistente está activo en producción, el agente no.

**Sin cambios de arquitectura** en este programa: las mejoras son locales (límites, validación, interfaz).
