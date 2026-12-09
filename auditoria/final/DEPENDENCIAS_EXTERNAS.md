# Dependencias externas: lo que el repositorio no puede resolver por sí solo

**Fecha:** 2026-12-09 (`v1.0.0-rc.3`).

Ninguna de estas tareas se ha ejecutado y no se presenta ningún resultado de ellas. Cada fila indica qué falta, qué hay ya preparado y quién decide. Los bloqueos con identificador están en `docs/gestion/BLOCKERS.md`.

| Dependencia | Estado | Qué hay preparado | Qué falta | Bloqueo |
|---|---|---|---|---|
| **MATLAB/Simulink** | No instalado; **no ejecutado** | `scripts/simulink/construir_diagrama_desviolab.m`, escrito sin MATLAB. Esquema equivalente en PNG (`esquema_bloques.py`), marcado «ilustrativo» en la web | Ejecutar el script en MATLAB y comparar las trayectorias nominales de E1 y E2 con `sim_core` | B-01 |
| **Vensim PLE** | No instalado; **contraste no realizado** | Modo nominal (`simular(..., nominal=True)`), guía `docs/02_modelo_matematico/guia_vensim.md` y `tests/test_vensim.py`, que se activa cuando aparece el CSV de referencia | Construir el modelo en Vensim y exportar `tests/fixtures/vensim/referencia_vensim_nominal.csv` | B-01 |
| **Bases académicas restringidas** (Scopus, Web of Science) | Sin acceso | Búsqueda real en OpenAlex (`docs/01_revision_prisma/ejecucion_busquedas_openalex.md`) y protocolo PRISMA | Ejecutar las mismas cadenas con el acceso institucional de la biblioteca | B-02 |
| **Revisores humanos de PRISMA** | Sin ejecutar | Procedimiento para dos revisores (`procedimiento_revisores_humanos.md`). Cribado preliminar de 176 registros hecho por un revisor automatizado, **no válido para PRISMA** (`cribado_preliminar.md`) | Cribado independiente por dos personas, resolución de discrepancias y texto completo | B-02 |
| **Participantes reales** (sesiones humano–IA) | Ninguna sesión realizada | Protocolo HITL, procedimiento de sesiones y consentimiento (`docs/03_arquitectura_hitl/procedimiento_sesiones_participantes.md`). Registro mínimo por defecto | Aval ético institucional, participantes y facturación del proveedor del asistente, porque en el nivel gratuito el proveedor puede usar el contenido | B-04 |
| **Calibración del agente con un proveedor externo** | Primera calibración ejecutada (T-49: 7/15, κ = 0, **no superada**). Segunda calibración preregistrada (T-52) **sin ejecutar** | Preregistro, script con presupuesto reservado por intento y freno de costo, diseño de evaluación (`evaluacion_agente_llm.md`) | Autorización económica y un proveedor con cota de salida verificada (hoy solo `api.openai.com`) | B-03 |
| **Licencia** del código y de los datos | Sin decidir; **no se otorgó ninguna** | Opciones en `docs/gestion/DECISIONS.md` (ADR-05) | Decisión del equipo con el docente | B-05 |
| **Publicación** (push, CI remota, Pages y Render) | Sin autorización | Workflows verificados en local (`verificacion_ci_local.md`) | Autorización del propietario. Desplegar la web y la API a la vez | B-06 |
| **Auditoría externa** | Pendiente | Este paquete (`AUDITORIA_EXTERNA.md`) | Revisión con Gemini o con otra persona revisora | B-07 |
| **Comprobación de las cabeceras de Render** (IP del cliente, AS-01) | Verificado solo en local con cabeceras simuladas (`tests/test_ip_cliente.py`) | Configuración en `render.yaml` (`cf-connecting-ip`, un salto de proxy) | Desplegar y comprobar con cabeceras reales que cada cliente obtiene su propia identidad | B-06 |
| **Persistencia del tope diario en Render** | El disco del plan gratuito es efímero: el tope se reinicia con cada despliegue | `sim_core/contador_diario.py` (persistente en un disco estable) | Un disco persistente (de pago) o aceptar el riesgo; no se contrata nada | B-06 |
| **Fuentes tipográficas** | **Resuelto en rc.3**: servidas desde el sitio (OFL 1.1); ya no se depende de Google Fonts | — | — | — |
| **Datos de frecuencia de cierres viales** (INVÍAS) | Sin datos | Pesos de escenarios ilustrativos (`params.PESOS_ESCENARIOS`), declarados como supuesto | Datos reales de frecuencia y duración de cierres | — |
| **Costo real del transporte** | Sin datos | Extensión de costo del desvío, apagada por defecto (`CLAUDE.md` §5.1) | Tarifas reales para fijar el costo | — |

**Consecuencia:** el proyecto está **verificado**, porque el código resuelve bien el modelo, pero **no validado científicamente**. La validación externa, empírica y con personas depende de las filas anteriores. El detalle de verificación frente a validación está en `docs/gestion/VALIDATION_MATRIX.md`.
