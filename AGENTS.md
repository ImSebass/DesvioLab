# AGENTS.md — DesvioLab

Instrucciones operativas para los agentes. **Antes de tocar nada, lee `CLAUDE.md`**: es la fuente única de verdad de ecuaciones, parámetros, roles (§9.1) y reglas (§9.2). Si este archivo y `CLAUDE.md` difieren, gana `CLAUDE.md`.

## Roles (Directiva definitiva del propietario, 2026-12-10, ADR-08)

- **Antigravity:** es el único responsable principal del desarrollo, mantenimiento, implementación, corrección, optimización, pruebas, documentación y finalización de DesvioLab.
- **Claude Code:** no participa en el desarrollo ordinario; realizará la auditoría técnica externa e independiente al cierre del programa de Antigravity (paquete en `auditoria/AUDITORIA_EXTERNA_CLAUDE.md` y `auditoria/cierre_antigravity/`). Las contribuciones históricas de Claude Code en el repositorio y su historial se conservan íntegras.
- **Gemini:** auditoría científica y metodológica complementaria tras el cierre técnico.

Tabla completa y reglas de gobernanza: `CLAUDE.md` §9.1 (no se repiten aquí, H-23).

## Diseño visual congelado (ADR-07)

El diseño visual vigente correspondiente a la identidad original restaurada (`DL-16R`, línea base `baseline/visual-dl16r-da06e4a`) está **aprobado y congelado de forma definitiva** por decisión expresa del propietario. Ningún agente está autorizado a realizar un rediseño visual ni cambios estéticos no solicitados.

## Flujo y commits

Trabajo por macrofases y hallazgos trazables (matriz externa de auditoría `AUDITORIA_ANTIGRAVITY/MATRIZ_HALLAZGOS.csv` → implementación + pruebas → verificación → auditoría interna → paquete de cierre `auditoria/cierre_antigravity/`). Los paquetes de auditoría van siempre dentro de `auditoria/`, nunca en la raíz.

Commits en español, en imperativo y empezando por el identificador de fase o tarea (`AG-DEV-01: ...`, `AG-CIERRE: ...`); el cuerpo explica el porqué y cita los hallazgos correspondientes. Remoto: repositorio **público** en GitHub (`CLAUDE.md` §9.2 regla 10); no realizar `push`, despliegues ni `merge` en `main` sin autorización expresa del propietario.

## Definición de terminado (`CLAUDE.md` §9.2 regla 9)

```bash
python -m pytest -q             # en verde
ruff check .                    # sin errores (reglas fijadas en pyproject.toml, T-14)
ruff format --check .           # sin cambios pendientes
npm --prefix web run typecheck  # si se tocó web/ (tsc --noEmit)
npm --prefix web run build      # si se tocó web/ (tsc --noEmit + vite build)
npm --prefix web run lint       # si se tocó web/ (ESLint)
npm --prefix web test           # si se tocó web/ (Vitest)
```

Además: sin `NaN`/`inf` en el JSON exportado, contrato validado (`test_contracts_ts.py`), consistencia visual frente a `DL-16R`, documentos de gestión y registro de cambios (`docs/gestion/REGISTRO_CAMBIOS_ESPEC.md`) actualizados.

## Reglas que no se negocian

Están en `CLAUDE.md` §9.2 (ecuaciones y parámetros solo de `CLAUDE.md`, contratos como frontera, diseño visual DL-16R congelado, `web/public/data/` solo desde `export.py`, sin aleatoriedad sin semilla ni llamadas reales al LLM sin autorización explícita, secretos solo en `.env`). Este archivo no las repite para que no diverjan (H-23).
