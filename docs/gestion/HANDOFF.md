# Traspaso — v1.0.0-rc.4 (2026-12-09): diseño visual original restaurado, previo a la auditoría externa

## Dónde está todo

- **Rama y etiqueta.** La rama `chore/desviolab-v1-consolidacion` lleva la etiqueta local `v1.0.0-rc.4` (se conservan `v1.0.0-rc.1`, `v1.0.0-rc.2` y `v1.0.0-rc.3`). Integrada en `main` y subida a GitHub el 2026-12-09.
**Publicación (DL-19, 2026-12-09, autorizada por el propietario):**
- `main` integra rc.4 y está subida a GitHub, con la rama de consolidación y las etiquetas `v1.0`, `v1.0.0-rc.1` a `v1.0.0-rc.4`.
- La CI de GitHub pasa en `main`.
- Web en GitHub Pages: https://imsebass.github.io/DesvioLab/ (diseño original; usa la API publicada).
- API en Render: https://desviolab-api.onrender.com (contrato 1.8.0).
- Al publicar se halló y corrigió AS-01R: con una `X-Forwarded-For` falsa se eludía el límite de sesiones por cliente. Queda verificado en producción (`CLAUDE.md` §6).
  - Diff completo: `git diff baseline/pre-consolidacion-5b66e52..v1.0.0-rc.4`.
  - Cambios desde la candidata anterior: `git diff v1.0.0-rc.3..v1.0.0-rc.4` (solo presentación de la web, fuentes, diagrama de bloques, pruebas de presentación y documentación).
- **Diseño vigente:** el original anterior a DL-16 (`docs/gestion/DISENO_UI.md` §R.0). El rediseño «Kilómetro» está en la rama local `respaldo/diseno-dl16-antes-de-restaurar` y en la etiqueta `v1.0.0-rc.3`; no es la interfaz vigente.
- **ZIP para la auditoría externa.** Se genera fuera del repositorio con `git archive` de la etiqueta. Su ubicación, tamaño y SHA-256 están en el informe final de la fase; su inventario va junto al ZIP.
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
- **`DESVIOLAB_CONFIAR_PROXY=1` solo detrás de un proxy de confianza.** En local, déjalo en 0. **Al desplegar en Render (no hecho), comprueba:**
  - que `request.client` es una dirección privada o del espacio 100.64.0.0/10 (el proxy);
  - que la entrada de `X-Forwarded-For` que indica `DESVIOLAB_PROXIES_DE_CONFIANZA` (1 por defecto, contada desde la derecha) es la IP real del cliente, y no la de un nodo de Cloudflare;
  - si Render define `FORWARDED_ALLOW_IPS`.
  - Solo si el borde reescribe siempre una cabecera como `cf-connecting-ip`, actívala con `DESVIOLAB_CABECERA_IP_CLIENTE`; si no, un cliente podría fijarla (RC3-04).
  - Sin esta comprobación, el riesgo es compartir la cubeta, no suplantar a otro cliente, salvo con esa cabecera.
- **Tope diario en Render gratuito.** El disco es efímero: el tope persistente (AI-09) se reinicia con cada despliegue o reinicio.
- **Reloj de las decisiones.** El servidor registra el retardo que mide. Volver a cargar el lote con la misma sesión reinicia el reloj del ciclo 0 (RC3-02); en estudios con participantes, el moderador debe vigilarlo. No uses `DESVIOLAB_RELOJ_DECISIONES=cliente` fuera de un protocolo local con moderador.
- **Permisos de los proveedores.** El `.env` ya no puede activar `DESVIOLAB_PERMITIR_*`. Para usar un proveedor real hay que fijar el permiso en el entorno del proceso, a propósito. Las pruebas fijan `DESVIOLAB_ENTORNO=pruebas`, que bloquea cualquier salida.
