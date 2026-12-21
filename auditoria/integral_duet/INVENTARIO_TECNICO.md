# Inventario técnico (medido en la rama, 2026-12-12)

| Componente | Tecnología | Tamaño |
|---|---|---|
| Motor y API (`sim_core/`) | Python 3.11, FastAPI 0.165.0, Uvicorn 0.54.0, NumPy 2.4.6, SciPy 1.17.1, Pydantic 2.14.4 | 26 módulos, ≈ 9 900 líneas |
| Pruebas Python (`tests/`) | pytest | 43 archivos; 779 pruebas (770 aprobadas, 9 omitidas) |
| Frontend (`web/frontend/src`) | React 19.2.3, TypeScript 6.0.3, Vite 7.3.8, Vitest 5.1.2 | 26 archivos `.ts/.tsx`, ≈ 3 000 líneas; 86 pruebas Vitest |
| CI | GitHub Actions: `ci.yml`, `pages.yml`, `validacion_cientifica.yml` | |
| Publicación web | GitHub Pages, `https://imsebass.github.io/DesvioLab/` | |
| API publicada | Render Free (512 MB), `render.yaml`, `autoDeploy: true` | `https://desviolab-api.onrender.com` |
| Asistente de la Sala | Capa compatible con OpenAI hacia Gemini en nivel gratuito (`T-61`); modelo observado en producción: `gemini-3.1-flash-lite` | Clave solo en el panel de Render (`sync: false`) |
| Documentación | `CLAUDE.md` (fuente única de verdad), `AGENTS.md`, `docs/` (PRISMA, modelo, arquitectura HITL, resultados) | |

Regresión: `scripts/huella_regresion.py` (269 casos) y `--ampliada` (375 casos).
Diff de la rama frente a `main`: ver `git diff --stat e2341f7..HEAD`.
