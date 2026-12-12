# Auditoría del backend (`sim_core`, API)

Hallazgos con prueba que falla antes de la corrección (`tests/test_auditoria_claude.py`, `tests/test_sala_ia_cl.py`, `tests/test_revision_independiente.py`):

| ID | Archivo | Problema | Estado |
|---|---|---|---|
| CL-01 | `sim_core/api.py` | Sin tope de pasos por la API; caché LRU sin presupuesto de puntos (riesgo de memoria en 512 MB) | Corregido: `DESVIOLAB_MAX_PASOS_API` (1440), presupuesto `max_corridas × 320` |
| CL-02 | `sim_core/sesiones.py`, `api.py` | Cupo diario por cliente no atómico | Corregido: `reservar`/`devolver` bajo candado; `CL-AUD-09`: devolución al día de la reserva |
| CL-03 | `sim_core/integrator.py` | `q0 = Q_min,D` exacto no se detectaba como rechazo | Corregido: `Q ≥ Q_min,D` como condición de candidato |
| CL-04 | `sim_core/simulate.py` | `dt_h` > 1 h inestable | Corregido: `DT_MAX_H = 1,0` |
| CL-05 | `sim_core/api.py` | IPv6 en el mismo /64 eludía límites | Corregido |
| CL-06 | `sim_core/api.py` | 500 sin CORS | Corregido |
| CL-AUD-05 | `sim_core/api.py` | Respuesta rechazada por validación no contaba contra el cupo | Corregido |

**Residual:** los 422 muestran nombres internos de Pydantic; `/api/sala/preguntar` sin ciclo pendiente acepta cualquier `t_h` del cliente (el contexto se recorta al instante pedido, sin futuro relativo a ese instante); sin memoria conversacional.
