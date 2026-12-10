# Dependencias Externas y Bloqueos Estructurales — DesvíoLab (`v1.0.0-ag1`)

**Fecha:** 2026-12-10  
**Rama / línea base:** `desviolab_audit_fix_program` desde `da06e4a526271f4cf0b0ff69b746b9fc35b5b4f4` (`v1.0.0-rc.4`)

Este documento separa explícitamente lo que el repositorio verifica localmente de las dependencias externas que requieren software propietario, acceso institucional, presupuesto aprobado, aval ético o verificación en infraestructura remota. **Ninguna de las dependencias externas listadas aquí fue simulada ni declarada resuelta sin ejecución real.**

| ID | Dependencia externa | Estado | Qué existe preparado en el repositorio | Qué falta para resolverlo | Bloqueo (`BLOCKERS.md`) | Hallazgo origen |
|---|---|---|---|---|---|---|
| 1 | **Vensim PLE** | **No instalado / no ejecutado** | Modo nominal (`simular(..., nominal=True)`), guía `docs/02_modelo_matematico/guia_vensim.md` y prueba `tests/test_vensim.py:75` (hoy `skipped` cuando falta el CSV externo) | Construir/ejecutar el modelo en Vensim PLE y exportar `tests/fixtures/vensim/referencia_vensim_nominal.csv` para activar la comparación automática | `B-01` | `AG-H023` |
| 2 | **MATLAB / Simulink** | **No instalado / no ejecutado** | `scripts/simulink/construir_diagrama_desviolab.m` y esquema ilustrativo PNG generado por script | Ejecutar el script `.m` en MATLAB/Simulink y comparar trayectorias nominales de E1 y E2 frente a `sim_core` | `B-01` | `AG-H023` |
| 3 | **Bases académicas restringidas y cribado PRISMA humano** | **Sin acceso / pendiente** | Búsqueda ejecutada en OpenAlex (`docs/01_revision_prisma/ejecucion_busquedas_openalex.md`), protocolo PRISMA y guía para dos revisores (`procedimiento_revisores_humanos.md`) | Ejecutar las cadenas en Scopus / Web of Science con acceso institucional y realizar el cribado doble humano (el cribado preliminar automatizado de 176 registros no sustituye a dos personas) | `B-02` | `AG-H023` |
| 4 | **Calibración LLM pagada (`T-52`)** | **Sin ejecutar** *(T-49 no superada: 7/15, κ = 0)* | Preregistro, `scripts/calibrar_agente_llm.py` con presupuesto previo (`PresupuestoLLM`) y barrera `DESVIOLAB_PERMITIR_LLM=1` | Presupuesto autorizado, clave real en entorno operativo y proveedor con cota efectiva de salida verificada (`api.openai.com` con `max_completion_tokens`) | `B-03` | `AG-H023` |
| 5 | **Estudios piloto con participantes reales y aval ético** | **Ninguna sesión realizada** | Protocolo HITL (`docs/03_arquitectura_hitl/procedimiento_sesiones_participantes.md`), registro mínimo por defecto (`DESVIOLAB_SALA_REGISTRO=minimo`) y aislamiento temporal `AG-H006`/`AG-H004` verificado en software | Aprobación del comité de ética institucional, reclutamiento de participantes y cuenta LLM con facturación (no capa gratuita que retenga/entrenee con prompts) | `B-04` | `AG-H023` |
| 6 | **Licencia de código y datos** | **Sin definir** | Opciones documentadas en `docs/gestion/DECISIONS.md` (ADR-05) | Decisión formal del equipo investigador y dirección académica | `B-05` | `AG-H023` |
| 7 | **Auditoría técnica externa (Claude Code) y científica (Gemini)** | **Pendiente (próximo paso)** | Este paquete `AUDITORIA_CIERRE_ANTIGRAVITY/` y guía `AUDITORIA_EXTERNA_CLAUDE.md` | Ejecución independiente de auditoría técnica por **Claude Code** y auditoría científica/metodológica por **Gemini** | `B-07` (`ADR-08`) | `AG-H023` |
| 8 | **Publicación GitHub / Render / Cloudflare en vivo** | **Sin autorización de push/merge/deploy** | Workflows `.github/workflows/ci.yml` y `pages.yml` endurecidos (`AG-H015`), `render.yaml` con `--no-proxy-headers` y `cf-connecting-ip` (`AG-H008`) | Autorización expresa del propietario para `push`, fusión en `main`, verificación en Linux Actions, comprobación en vivo de `*.onrender.com` detrás de Cloudflare y monitoreo de RAM/disco efímero en Render Free | `B-06`, `B-08` | `AG-H008`, `AG-H009`, `AG-H015` |
| 9 | **Datos empíricos de cierres viales y tarifas de transporte** | **No disponibles** | Pesos uniformes ilustrativos (`params.PESOS_ESCENARIOS`) y extensión de costo de desvío apagada por defecto (`CLAUDE.md` §5.1) | Registros operativos reales de corredor (p. ej. INVÍAS) y tarifas logísticas reales | — | `AG-H023` |

## Consecuencia para el estado del proyecto

- **Verificación computacional y de software:** realizada sobre el código y pruebas ejecutables localmente.
- **Validación científica y operativa remota:** permanece **pendiente y bloqueada** por `B-01..B-08`. DesvíoLab **no** debe presentarse como modelo empírica ni científicamente validado en esta entrega.
