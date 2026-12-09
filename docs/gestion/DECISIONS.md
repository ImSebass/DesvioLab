# Registro de decisiones de arquitectura (ADR)

## ADR-01 — Identidades separadas: `run_id`, `sesion_id` y `experiment_id` (2026-12-08, DL-04 y DL-15)

**Contexto.** Hasta T-61 las decisiones humanas se guardaban por `run_id` en el servidor: dos usuarios que
abrían la misma corrida compartían y sobrescribían sus decisiones (H-01), y `run_id` no distinguía
configuraciones fuera del contrato (H-08).
**Decisión.** `run_id` identifica la corrida canónica y es inmutable; `sesion_id` (emitido por el servidor,
256 bits) contiene las decisiones y la corrida reanudada; `experiment_id` es la huella de la configuración
efectiva más el contrato y el núcleo numérico. Contrato 1.8.0 (`SesionSala`).
**Consecuencias.** La Sala necesita pedir sesión (`POST /api/sesiones`); el E2E debe actualizarse. Las sesiones
viven en memoria (H-20).

## ADR-02 — Presupuesto reservado antes de cada llamada (2026-12-08, DL-05)

**Contexto.** El freno de costo de la calibración reservaba un máximo que la solicitud no imponía (B2).
**Decisión.** Reservar el peor caso antes de cada intento, enviar el límite de salida y cobrar la reserva
completa si el proveedor no informa el uso. Solo se acepta como cota efectiva un proveedor cuyo parámetro
documentado incluye el razonamiento (`api.openai.com`, `max_completion_tokens`); con otro, la ejecución
pagada se bloquea.
**Consecuencias.** La calibración con Gemini (T-52) queda bloqueada hasta verificar su cota o cambiar de
proveedor.

## ADR-03 — Registro mínimo por defecto (2026-12-08, DL-06)

**Decisión.** El registro de la Sala no guarda texto literal salvo `DESVIOLAB_SALA_REGISTRO=investigacion`;
guarda huellas SHA-256, longitudes y la sesión seudonimizada (HMAC). Todo texto persistido pasa por
`privacidad.redactar`. Retención configurable.
**Consecuencias.** Para analizar conversaciones de un estudio hace falta activar el modo de investigación,
lo que exige aval ético (B-04).

## ADR-04 — El servidor es la autoridad de la respuesta humana (2026-12-08, DL-04)

**Decisión.** El navegador propone la aceptación y el instante; el servidor fija acción, actor, escalamiento
y confianza con las reglas de §6. Corrige el escalamiento falso de la web (H-11) e impide que un cliente
declare un supervisor.

## ADR-05 — Licencia: opciones, sin decidir (H-24)

No se otorga ninguna licencia en este programa. Opciones para el equipo y el docente:
- **Código:** MIT o Apache-2.0 (permisivas; Apache añade concesión de patentes) o GPL-3.0 (copyleft).
- **Datos y documentos:** CC BY 4.0 (atribución) o CC BY-NC 4.0 (sin uso comercial).
- **Sin licencia** (estado actual): todos los derechos reservados por los autores; el repositorio privado
  es coherente con eso, pero la web publicada no concede permisos de reutilización.
Hay que confirmar antes si la institución tiene una política de propiedad intelectual para semilleros.

## ADR-06 — Sin refactor del integrador ni de `strategies.py` en este programa (H-14, H-15)

**Decisión.** Diferir. No hay fallo observado y un refactor puede romper la reproducción byte a byte de los
resultados publicados; requiere una regeneración completa planificada (§9.2 regla 5).
