# Traspaso — cierre de la versión candidata v1.0.0-rc.2 (2026-12-08)

## Dónde está todo

- **Rama y etiqueta.** La rama `chore/desviolab-v1-consolidacion` lleva la etiqueta local `v1.0.0-rc.2`. No está integrada en `main` ni subida.
  - Diff completo: `git diff baseline/pre-consolidacion-5b66e52..v1.0.0-rc.2`.
  - Cambios desde la candidata anterior: `git diff v1.0.0-rc.1..v1.0.0-rc.2`.
- **Estado y seguimiento:**
  - estado: `PROJECT_STATE.md`;
  - actividades y hallazgos: `TASK_QUEUE.md`;
  - bloqueos: `BLOCKERS.md`.
- **Paquete para la auditoría externa con Gemini:** `auditoria/final/AUDITORIA_EXTERNA.md`. El informe del programa es `auditoria/final/INFORME_CONSOLIDACION.md`.
- **Saneamiento del historial.** El historial local de la rama se saneó de rutas con el nombre de usuario (`auditoria/final/saneamiento_historial.md`).
  - Hay un respaldo recuperable, solo local, fuera del repositorio y fuera de OneDrive. **No se publica.**
  - `main` y el remoto no se tocaron.

## Cómo comprobarlo

```powershell
.venv\Scripts\python -m pytest
```

```powershell
.venv\Scripts\python -m ruff check .
```

```powershell
npm --prefix web test
```

```powershell
npm --prefix web run build
```

```powershell
.venv\Scripts\python scripts\huella_regresion.py   # debe imprimir la huella c3cce6f5… (269 casos)
```

```powershell
.venv\Scripts\python scripts\comparar_resultados.py
```

## Decisiones que esperan al equipo

1. **Auditoría externa con Gemini.** Entregarle el paquete de `auditoria/final/` y trasladar sus hallazgos como tareas.
2. **Publicación.** Integrar en `main` con `merge --no-ff`, hacer push y ejecutar la CI y `validacion_cientifica.yml` en GitHub. Después, redesplegar Pages y Render **a la vez** (ver «Cuidado»).
3. **Bloqueos externos:**
   - licencia (B-05, ADR-05);
   - presupuesto para la calibración del agente (B-03);
   - aval ético y participantes (B-04);
   - MATLAB/Simulink y Vensim (B-01);
   - bases institucionales y revisores humanos para PRISMA (B-02).

## Cuidado

- **Desplegar la web y la API juntas.** La web nueva necesita la API nueva:
  - una web nueva contra una API vieja no obtiene sesión, y la Sala usa las respuestas predefinidas;
  - una web vieja contra la API nueva no puede registrar decisiones (401).
- **`DESVIOLAB_CONFIAR_PROXY=1` solo detrás de un proxy de confianza.** En local, déjalo en 0. Antes de activarlo en Render, comprueba con sus cabeceras reales que la **última** IP de `X-Forwarded-For` es la del cliente (sospecha AS-01 de la auditoría interna); si no, todos los clientes compartirían una cubeta de límites.
- **Permisos de los proveedores.** El `.env` ya no puede activar `DESVIOLAB_PERMITIR_*`. Para usar un proveedor real hay que fijar el permiso en el entorno del proceso, a propósito. Las pruebas fijan `DESVIOLAB_ENTORNO=pruebas`, que bloquea cualquier salida.
