# Traspaso — `desviolab_audit_fix_program` (`v1.0.0-ag1`, 2026-12-10)

## Estado de gobernanza (ADR-08)

- **Antigravity** concluyó el programa autónomo de desarrollo (`AG-DEV-01` a `AG-DEV-04`) sobre la línea base auditada `da06e4a` (`v1.0.0-rc.4` / etiqueta visual congelada `baseline/visual-dl16r-da06e4a`).
- **Claude Code** no participa en el desarrollo ordinario y queda habilitado como **auditor técnico externo independiente** sobre esta versión candidata (`AUDITORIA_EXTERNA_CLAUDE.md` y `AUDITORIA_CIERRE_ANTIGRAVITY/`).
- **Gemini** realizará la auditoría científica y metodológica complementaria.
- **Restricciones respetadas:** sin `push`, sin `merge` en `main`, sin despliegues, sin llamadas pagadas a LLM y con diseño visual `DL-16R` intacto y congelado (`ADR-07`).

## Dónde está todo

- **Rama de trabajo:** `desviolab_audit_fix_program` (local).
- **Etiqueta de línea base visual congelada:** `baseline/visual-dl16r-da06e4a` (`da06e4a`).
- **Etiqueta candidata de entrega:** `v1.0.0-ag1`.
- **Paquete completo de cierre y evidencias:** `AUDITORIA_CIERRE_ANTIGRAVITY/`.
- **Guía neutral para auditoría externa de Claude Code:** `AUDITORIA_EXTERNA_CLAUDE.md`.
- **Matriz de cierre AG-H001..AG-H024:** `AUDITORIA_CIERRE_ANTIGRAVITY/MATRIZ_CIERRE_HALLAZGOS.csv`.
- **Bloqueos y dependencias externas:** `docs/gestion/BLOCKERS.md` y `AUDITORIA_CIERRE_ANTIGRAVITY/DEPENDENCIAS_EXTERNAS.md`.

## Cómo comprobarlo localmente

```powershell
.venv\Scripts\python -m pytest -q
$env:DESVIOLAB_CONVERGENCIA_COMPLETA="1"; .venv\Scripts\python -m pytest tests/test_convergencia_ampliada.py -q
.venv\Scripts\python -m pytest AUDITORIA_CIERRE_ANTIGRAVITY/pruebas_independientes/ -v
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
npm --prefix web run typecheck
npm --prefix web run lint
npm --prefix web test
npm --prefix web run build
.venv\Scripts\python scripts/huella_regresion.py --ampliada   # debe ser 366bfa29... (375 casos)
.venv\Scripts\python scripts/comparar_resultados.py
```

## Decisiones que esperan al propietario tras la auditoría externa

1. Revisar el informe de auditoría externa independiente de **Claude Code** y el de **Gemini**.
2. Autorizar la integración (`merge --no-ff`) en `main`, `push` a GitHub y el redespliegue conjunto de GitHub Pages + Render (ejecutando luego las verificaciones en vivo de Categoría D descritas en `BLOCKERS.md` B-08).
3. Decidir sobre dependencias externas B-01..B-05 (Vensim/MATLAB, PRISMA institucional, presupuesto T-52, aval ético participantes, licencia ADR-05).

## Cuidados operativos al desplegar en el futuro

- **Render + Cloudflare (`AG-H008`, `render.yaml`):** mantener `--no-proxy-headers` y `cf-connecting-ip` validado solo detrás de Cloudflare; comprobar tras el despliegue que `*.onrender.com` no permita omitir Cloudflare con cabeceras falsificadas y verificar los nuevos parámetros (`DESVIOLAB_MAX_SESIONES=100`, `DESVIOLAB_SESION_TTL_MIN=60`, `DESVIOLAB_MAX_CORRIDAS_SESION=2`, `DESVIOLAB_CHAT_MAX_DIA_CLIENTE=60`).
- **Tope diario en Render gratuito:** disco efímero reiniciado en cada despliegue; sin riesgo económico si la clave Gemini permanece en nivel gratuito sin facturación.
- **Permisos de LLM (`AG-H001`):** `cargar_env()` ya no se ejecuta al importar `sim_core.agent_llm` y `recomendar_llm()` exige explícitamente `DESVIOLAB_PERMITIR_LLM=1` en el entorno del proceso.
