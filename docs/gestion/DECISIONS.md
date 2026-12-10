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

## ADR-07 — Aprobación y congelación definitiva del diseño visual DL-16R (2026-12-10)

**Contexto.** En `v1.0.0-rc.4` (`da06e4a`) se restauró la identidad visual original de DesvioLab (`DISENO_UI.md`
§R.0). El propietario expresó satisfacción total con esa interfaz.
**Decisión.** El diseño visual vigente (`DL-16R`, etiqueta `baseline/visual-dl16r-da06e4a`) queda
**expresamente aprobado y congelado de forma definitiva**. Se prohíbe cualquier nuevo rediseño estético,
cambio de paleta, tipografía, fondos, degradados, distribución de vistas o componentes basado en preferencias
de los agentes. Las intervenciones sobre el frontend quedan estrictamente restringidas a correcciones
funcionales, de seguridad, sesión, accesibilidad o superposiciones objetivas (como `AG-H018`: mover el
ancla de `.mapa-incidente` en `MapaCorredor.tsx` al `km 118`), verificadas contra la línea base visual en
70 combinaciones (7 anchos × 5 vistas × temas claro/oscuro).
**Consecuencias.** Ninguna sesión o agente posterior debe tratar la interfaz de DesvioLab como candidata a
rediseño.

## ADR-08 — Gobernanza definitiva: Antigravity como desarrollador único y auditorías externas posteriores (2026-12-10)

**Contexto.** Concluida la auditoría inicial sobre `da06e4a` (artefacto externo de auditoría `AUDITORIA_ANTIGRAVITY/MATRIZ_HALLAZGOS.csv`), el
propietario definió una nueva asignación de responsabilidades para cerrar el desarrollo del proyecto.
**Decisión.** **Antigravity** asume de forma exclusiva la responsabilidad principal del desarrollo,
corrección, optimización, pruebas, documentación y finalización (`AG-DEV-01` a `AG-DEV-04`).
**Claude Code** deja de participar en el desarrollo ordinario y realizará la **auditoría técnica externa e
independiente** tras la entrega (`AUDITORIA_EXTERNA_CLAUDE.md` y `AUDITORIA_CIERRE_ANTIGRAVITY/`).
**Gemini** podrá realizar una auditoría científica y metodológica complementaria. Las contribuciones
históricas de Claude Code en código, historial y documentación se conservan intactas.
**Consecuencias.** La dirección técnica y orquestación recaen en Antigravity (`CLAUDE.md` §9.1); las reglas de
validación interna (`§12` de la directiva) garantizan revisión separada del contexto implementador sin
presentarse nunca como auditoría externa.
