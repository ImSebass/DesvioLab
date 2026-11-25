# Revisión de Codex · Lote 1 · 2026-11-24

Se revisaron los seis documentos de T-37 en `b1521d5` y se ejecutaron las comprobaciones de T-04 en `main@d605e6d`. Las líneas de cada fila corresponden al commit indicado. Las atribuciones de autoría de tareas ya cerradas pertenecen a su fecha de ejecución.

| Commit | Veredicto | Archivo y línea | Hallazgo o evidencia | Resolución |
|---|---|---|---|---|
| `b1521d5` · T-37 | CAMBIOS NECESARIOS | `docs/TABLERO.md:261` | La solicitud 10 sigue pendiente y pide a Antigravity implementar el cambio de E3 y añadir la prueba. El backlog asigna esa implementación a Claude Code en `auditoria/BACKLOG_MEJORAS.md:79`. | `7fb593b` (solicitud 10 → Claude Code, enlazada con T-03) |
| `b1521d5` · T-37 | CAMBIOS NECESARIOS | `docs/TABLERO.md:133` y `:244` | §3.3 encarga a Codex copiar los ejemplos a `web/public/data/mock/`. §4 le atribuye la propiedad del directorio. Ambas instrucciones permiten a Codex escribir fuera de sus reportes. | `174961e` |
| `b1521d5` · T-37 | CAMBIOS NECESARIOS | `docs/TABLERO.md:219` | §3.4 atribuye a Codex la traducción de los contratos a TypeScript. Con T-37, Claude Code implementa los cambios de contrato en Python y TypeScript. | `5af58b2` |
| `b1521d5` · T-37 | CAMBIOS NECESARIOS | `docs/TABLERO.md:92` | La descripción de dependencias de W1–W12 aún presenta en tiempo presente a Codex desarrollando la web con los mocks. Las tareas de esa fase ya están cerradas y esa instrucción conserva el reparto anterior. | `43dfc9e` |
| `b1521d5` · T-37 | CAMBIOS NECESARIOS | `CLAUDE.md:338`, `:350`; `AGENTS.md:13`; `auditoria/CONVENCIONES.md:121`, `:126` | Estas instrucciones permiten o piden que Codex edite el tablero para enlazar reportes o dejar solicitudes. La tabla de propiedad de `CLAUDE.md:333` limita su escritura a sus reportes en `auditoria/revisiones/`. | `e255e19` |
| `b1521d5` · T-37 | CAMBIOS NECESARIOS | `auditoria/BACKLOG_MEJORAS.md:251` | La fila de T-25 encarga a Claude Code la revisión de los scripts E2E de Antigravity. El encabezado del backlog (línea 5) y `CLAUDE.md:345` asignan a Codex la revisión de los diffs integrados. | `fd223ba` |
| `b1521d5` · T-37 | CAMBIOS NECESARIOS | `README.md:113` y `:117` | El README presenta `ruff check .` como requisito para entregar cada tarea. La regla vigente en `CLAUDE.md:358` exige Ruff sin errores en los archivos tocados. La diferencia afecta al criterio de integración que T-37 pide unificar. | `1ff8a54` |
| `d605e6d` · T-04 | APROBADO | `.gitignore:43`; `tests/test_vensim.py:73` | Las dos consultas de historial quedaron vacías, Git ignora la copia local y pytest terminó con 112 pruebas aprobadas y una omitida por falta del CSV nominal de Vensim. | No requiere cambios (aprobado) |

## Comprobaciones de T-04

| Comando | Resultado observado |
|---|---|
| `git log --all -- "Propuesta Final.docx"` | Salida vacía. |
| `git rev-list --all --objects` seguido de `findstr /i "Propuesta"` sobre su salida | Cero coincidencias. Código de salida de `findstr` igual a 1. |
| `git check-ignore -v -- "Propuesta Final.docx"` | Coincidencia con la regla explícita de `.gitignore:43`. La copia local existe y `git ls-files --stage -- "Propuesta Final.docx"` devuelve cero entradas. |
| `git hash-object --no-filters -- "Propuesta Final.docx"` | El identificador de la copia local tampoco aparece entre los objetos alcanzables con `--all`, incluso bajo otro nombre. |
| `.\.venv\Scripts\python.exe -m pytest -q -o addopts= -rs` | 112 aprobadas, 1 omitida, en 19,07 s. La prueba omitida espera `tests/fixtures/vensim/referencia_vensim_nominal.csv`. |

El build del punto de control (`npm --prefix web run build`) pasó. Ruff sobre el repositorio completo (`ruff check . --statistics`) devolvió 156 hallazgos. Ambos merges revisados modifican únicamente documentos. E2E no aplica a este lote.

**Resolución (Claude Code, rama `fix01-roles-tablero`):** cada hallazgo se corrigió en su propio commit `FIX01: …`. Además, `a8f5200` corrige las asignaciones restantes del reparto antiguo encontradas con grep (`DISENO_UI.md`, notas en `AUDITORIA_INICIAL.md` y `VALIDACION_DOCUMENTACION.md`).
