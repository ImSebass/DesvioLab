# Traspaso (2026-12-21)

Punto de partida para continuar el proyecto en cualquier equipo. Para preparar uno con Linux: [`../GUIA_LINUX.md`](../GUIA_LINUX.md).

## Dónde está el proyecto

- **Rama principal:** `main`. Incluye el cierre `v1.0.0-ag1` (2026-12-10), la auditoría externa `CL-AUD-01` a `CL-AUD-10` (PR 1, 2026-12-12) y el resumen en inglés (PR 2, 2026-12-12).
- **Organización `ORG-01` a `ORG-04` (2026-12-21):** todas las auditorías en `auditoria/`, scripts compatibles con Linux y documentación al día. No cambia el simulador, el contrato (1.8.0), los resultados ni la web.
- **Publicación:** cada cambio en `main` que pasa la CI publica el sitio en GitHub Pages; Render despliega la API desde `main` (`render.yaml`, `autoDeploy`).
- **Diseño visual:** `DL-16R`, congelado (`ADR-07`, línea base: commit `da06e4a`; la etiqueta `baseline/visual-dl16r-da06e4a` que lo señala solo existe en el PC con Windows).
- **Roles:** `CLAUDE.md` §9.1 (`ADR-08`).

| Necesito… | Archivo |
|---|---|
| Estado y calidad verificada | [`PROJECT_STATE.md`](PROJECT_STATE.md) |
| Qué sigue | [`ROADMAP.md`](ROADMAP.md) |
| Qué está bloqueado y quién lo destraba | [`BLOCKERS.md`](BLOCKERS.md) |
| Auditorías y evidencias | [`../../auditoria/README.md`](../../auditoria/README.md) |

## Cómo comprobarlo

Con el entorno activado, desde la raíz:

```bash
python -m pytest -q
DESVIOLAB_CONVERGENCIA_COMPLETA=1 python -m pytest tests/test_convergencia_ampliada.py -q
python -m pytest auditoria/cierre_antigravity/pruebas_independientes/ -v
ruff check .
ruff format --check .
npm --prefix web run typecheck
npm --prefix web run lint
npm --prefix web test
npm --prefix web run build
python scripts/huella_regresion.py --ampliada   # debe ser 366bfa29... (375 casos)
python scripts/comparar_resultados.py --salida /tmp/comparacion
```

## Decisiones que esperan al propietario

1. Auditoría científica y metodológica complementaria de Gemini (B-07).
2. Dependencias externas B-01 a B-05: Vensim y MATLAB, PRISMA institucional, presupuesto de T-52, aval ético y licencia.
3. Mejoras propuestas por la auditoría integral (R-01 a R-06): `auditoria/integral_duet/INFORME_FINAL.md`, «Pendiente y limitaciones».

## Cuidados al desplegar

- **Render y Cloudflare (`AG-H008`):** mantener `--no-proxy-headers` y `cf-connecting-ip` en `render.yaml`. Queda por comprobar en vivo que `*.onrender.com` no permita omitir Cloudflare con cabeceras falsificadas (B-08).
- **Tope diario del asistente:** en Render gratuito el disco es efímero y el tope se reinicia con cada despliegue. No hay riesgo económico mientras la clave de Gemini siga en el nivel gratuito sin facturación.
- **Permisos de los LLM (`AG-H001`):** `DESVIOLAB_PERMITIR_*` se define en el entorno del proceso; en `.env` se ignora.

*(El traspaso de `v1.0.0-ag1` está en esa etiqueta: `git show v1.0.0-ag1:docs/gestion/HANDOFF.md`.)*
