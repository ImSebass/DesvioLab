# Hoja de ruta tras la consolidación v1

## Antes de integrar en `main` (requiere al equipo)
1. Revisión de Codex del lote de consolidación (diff `baseline/pre-consolidacion-5b66e52..v1.0.0-rc.1`).
2. Antigravity: actualizar `web/frontend/e2e/s01_s07_sala.mjs` para crear sesión y repetir S-01..S-07
   (solicitud 15).
3. Decidir el push de la rama y, tras integrar, el redespliegue en Render (las variables nuevas de
   `render.yaml` solo actúan al desplegar).

## Corto plazo (sin costo)
- Regeneración completa planificada que incluya `experiment_id` en los metadatos (H-08).
- Corregir el defecto A (cruce de L_P dentro de RK4) con un evento de cruce, si el equipo lo aprueba, y
  medir el cambio en los indicadores antes de regenerar.
- Ejecutar el flujo manual `validacion_cientifica.yml` una vez tras el push.
- Rediseño visual de la web (DL-16), con `docs/gestion/DISENO_UI.md` como base.

## Mediano plazo (requiere recursos)
- Contraste con Vensim y Simulink (B-01).
- PRISMA completo (B-02).
- Segunda calibración del agente con presupuesto autorizado (B-03).
- Piloto con participantes (B-04).
- Refactor del integrador y de `strategies.py` (H-14, H-15) y catálogos extensibles (H-22).
- Licencia (B-05).
