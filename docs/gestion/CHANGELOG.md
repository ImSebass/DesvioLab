# Registro de cambios

El registro detallado y normativo es `CLAUDE.md` §11; este archivo resume por versión.

## v1.0.0-rc.1 — 2026-12-08 (candidata local, sin publicar)

### Seguridad
- Sesiones de la Sala emitidas por el servidor y aisladas entre usuarios; la corrida canónica es inmutable
  (H-01). Contrato 1.8.0 (`SesionSala`).
- Límites de la API: solicitudes por cliente (429), tamaño del cuerpo (413), simulaciones simultáneas
  (503), sesiones por cliente y en total (H-02, H-12).
- El servidor fija actor, escalamiento y aceptación (H-11).
- Presupuesto de los LLM reservado por intento y cota de salida efectiva; calibración pagada bloqueada sin
  cota verificada (B2, H-03).
- Redacción de credenciales, registro mínimo, seudónimos y retención (I4, H-04).

### Correcciones
- Asistente de la Sala: sin recomendaciones futuras ni `run_id` (I1), relectura del reporte al reabrir la
  vía (I11), cupo devuelto en todo fallo (I3), aviso de recorte local (M1), tokens con razonamiento (I7).
- Decisión repetida con recomendación nula idempotente (I5).
- Web: escalamiento solo antes de Pamplona (H-11), instante del contexto (H-10), validación de JSON (H-16).

### Verificación
- Convergencia dt/dt/2/dt/4 en los 5 escenarios y referencia independiente con `solve_ivp` (H-18).
- Recortes numéricos medidos e inactivos (H-17).
- `experiment_id` y manifiesto SHA-256 de los resultados (H-08, H-21).
- Flujo de CI manual de validación científica y auditoría de dependencias (H-19, sin ejecutar).

### Documentación
- Verificación de referencias, registro de 67 parámetros, búsqueda real en OpenAlex (H-13, H-05 parcial).
- Matrices de modelo y de validación, decisiones, bloqueos, hoja de ruta y traspaso.

### Sin cambios
- Resultados científicos (T-58), calibración 7/15 (κ = 0).

## v1.0 — 2026-11-25
Cierre inicial (ver `CLAUDE.md` §11, entrada «Cierre v1.0»).
