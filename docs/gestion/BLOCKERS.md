# Bloqueos y dependencias externas (estado al 2026-12-10, `AG-DEV-04` / `v1.0.0-ag1`)

Lo que no puede resolverse desde el repositorio local sin herramientas, personas, presupuesto o comprobaciones en infraestructura remota.

| ID | Bloqueo / Dependencia externa | Qué lo destraba | Quién decide | Hallazgos relacionados |
|---|---|---|---|---|
| B-01 | Vensim y MATLAB/Simulink no están instalados | Instalar Vensim PLE y exportar el CSV nominal a `tests/fixtures/vensim/`; ejecutar `scripts/simulink/construir_diagrama_desviolab.m` en MATLAB | Equipo | H-06, H-07, DL-10, AG-H023 |
| B-02 | PRISMA: bases con acceso institucional (Scopus, Web of Science) y cribado por dos revisores | Acceso de la biblioteca institucional y dos revisores humanos del semillero | Equipo y docente | H-05, DL-11, AG-H023 |
| B-03 | Calibración del agente con LLM de pago (segunda calibración preregistrada T-52) | Autorización económica expresa y proveedor con cota de salida verificada (`api.openai.com`); el preregistro T-52 está listo | Equipo | H-03, H-09, DL-13, AG-H023 |
| B-04 | Sesiones empíricas con participantes | Consentimiento informado, aval ético institucional y facturación activa del proveedor del asistente | Docente y comité de ética | H-04, DL-14, AG-H023 |
| B-05 | Licencia formal del código y de los datos | Decisión del equipo con el docente (ADR-05) | Equipo y docente | H-24 |
| B-06 | ~~Push, despliegue y publicación de `rc.4`~~ **Cerrado para `rc.4` (`DL-19` en `main`); nueva pendiente para `v1.0.0-ag1`** | `rc.4` fue publicada en `main`, GitHub Pages y Render en `DL-19`. Las mejoras actuales (`desviolab_audit_fix_program` / `v1.0.0-ag1`) permanecen locales por prohibición de `push`/`merge` hasta la auditoría externa de Claude Code | Propietario / Equipo | DL-18, DL-19, AG-H022 |
| B-07 | Auditoría técnica externa independiente y validación científica complementaria | Auditoría externa de **Claude Code** (`AUDITORIA_EXTERNA_CLAUDE.md`) y auditoría científica/metodológica de **Gemini** tras el cierre del programa de desarrollo Antigravity (`ADR-08`) | Equipo / Auditores externos | Directivas §1, §12, §13 |
| B-08 | Verificación en vivo de infraestructura (Categoría D: GitHub Actions y Render/Cloudflare) | Ejecutar en remoto los nuevos workflows (`ci.yml` + `pages.yml` gated) y validar en Render desplegado `DESVIOLAB_MAX_SESIONES=100`, `DESVIOLAB_SESION_TTL_MIN=60`, `cf-connecting-ip` sin elusión y ausencia de exposición directa `*.onrender.com` sin Cloudflare (`AG-H008`, `AG-H015`) | Propietario tras `push`/despliegue | AG-H008, AG-H015, AG-H023 |

**Riesgos residuales mitigados y documentados (`AG-DEV-01`..`04`):**

- Sesiones en memoria: un reinicio del servidor las cierra (H-20); en la web, tanto `preguntarSala`, `registrarDecision` como `simular()` (`AG-H005`) renuevan la sesión automáticamente ante HTTP 401, y `Sala.tsx` resincroniza el ciclo `k` al estado base con aviso visible (`AG-H012`).
- Cuota diaria del asistente: tope global persistente en disco + tope por cliente/IP (`DESVIOLAB_CHAT_MAX_DIA_CLIENTE=60`, `AG-H009`). En Render gratuito el disco sigue siendo efímero y se reinicia al redesplegar.
- Presupuesto de memoria en Render Free (512 MB): mitigado en `AG-DEV-01` bajando en `render.yaml` a `MAX_SESIONES=100`, `TTL=60 min` y `MAX_CORRIDAS_SESION=2` (`AG-H009`), y liberando el `RLock` global durante simulaciones batch (`AG-H003`).
- Borde de proxy (`AG-H008`): localmente verificado; la comprobación continua sobre el despliegue vivo de Render/Cloudflare permanece como dependencia externa de infraestructura (B-08).
- Concurrencia/CORS/logs (`AG-H010`, `AG-H011`, `AG-H019`, `AG-H021`): mitigados/resueltos en código local y cubiertos por pruebas unitarias e independientes.
