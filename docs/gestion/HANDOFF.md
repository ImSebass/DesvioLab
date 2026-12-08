# Traspaso — programa de consolidación v1 (2026-12-08)

## Dónde está todo
- Rama `chore/desviolab-v1-consolidacion`, etiqueta local `v1.0.0-rc.1`. **No integrada en `main` ni
  subida.** Diff completo: `git diff baseline/pre-consolidacion-5b66e52..v1.0.0-rc.1`.
- Estado: `PROJECT_STATE.md`. Hallazgos: `TASK_QUEUE.md`. Bloqueos: `BLOCKERS.md`.
- Paquete de auditoría externa: `auditoria/final/AUDITORIA_EXTERNA.md`.

## Cómo comprobarlo
```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
npm --prefix web test
npm --prefix web run build
```

## Decisiones que esperan al equipo
1. Revisión de Codex y E2E de Antigravity (solicitud 15: el E2E debe crear sesión).
2. Integrar en `main` con `merge --no-ff`, hacer push y redesplegar Render.
3. Licencia (ADR-05), presupuesto para la calibración (B-03), aval ético (B-04).

## Cuidado
- Tras desplegar, la web publicada necesita la API nueva: una web nueva contra una API vieja no obtiene
  sesión y la Sala usa las respuestas predefinidas; una web vieja contra la API nueva no puede registrar
  decisiones (401). Despliega las dos a la vez.
- `DESVIOLAB_CONFIAR_PROXY=1` solo detrás de un proxy de confianza (Render lo es). En local, déjalo en 0.
- La API local carga `.env`: con la clave del chat y `DESVIOLAB_PERMITIR_CHAT=1`, la Sala llama al proveedor real. Para probar sin llamadas externas, arranca con `DESVIOLAB_PERMITIR_CHAT=0`.
