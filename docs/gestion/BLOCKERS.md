# Bloqueos externos (estado al 2026-12-09, rc.3)

Lo que no puede resolverse desde el repositorio sin herramientas, personas, dinero o decisiones ajenas.

| ID | Bloqueo | Qué lo destraba | Quién decide | Hallazgos |
|---|---|---|---|---|
| B-01 | Vensim y MATLAB/Simulink no están instalados | Instalar Vensim PLE y exportar el CSV nominal a `tests/fixtures/vensim/`; ejecutar `scripts/simulink/construir_diagrama_desviolab.m` en MATLAB | Equipo | H-06, H-07, DL-10 |
| B-02 | PRISMA: bases con acceso institucional (Scopus, Web of Science) y cribado por dos revisores | Acceso de la biblioteca de la sede y dos personas del semillero | Equipo y docente | H-05, DL-11 |
| B-03 | Calibración del agente con LLM de pago | Autorización económica expresa y un proveedor con cota de salida verificada (hoy solo `api.openai.com`); el preregistro T-52 está listo | Equipo | H-03, H-09, DL-13 |
| B-04 | Sesiones con participantes | Consentimiento informado, aval ético institucional, facturación activa del proveedor del asistente (en el nivel gratuito el proveedor puede usar el contenido; L11) | Docente y comité | H-04, DL-14 |
| B-05 | Licencia del código y de los datos | Decisión del equipo con el docente (ADR-05) | Equipo y docente | H-24 |
| B-06 | Push, despliegue y publicación de esta rama | Autorización explícita: el programa prohibió push y despliegues. `render.yaml` cambió (proxy de confianza, registro mínimo) y solo tendrá efecto al desplegar | Equipo | DL-18 |
| B-07 | Auditoría externa del lote de consolidación | El programa sustituyó la revisión de Codex y el E2E de Antigravity por una auditoría interna independiente (`auditoria/final/auditoria_interna.md`) y el E2E local actualizado a las sesiones. Falta la auditoría externa con Gemini sobre el paquete de `auditoria/final/` | Equipo | H-10, H-11, H-26 |

**Riesgos residuales aceptados (rc.3):**

- Sesiones en memoria: un reinicio del servidor las cierra (H-20); la web pide otra y, si había un ciclo pendiente, hay que volver a cargar el lote.
- Tope diario del asistente: persiste en disco y lo comparten los procesos y reinicios del mismo disco (AI-09, `c43e2b7`), pero en Render gratuito el disco es efímero y se reinicia con cada despliegue; un abuso distribuido puede agotarlo (sin costo: solo la cuota gratuita, H-02).
- IP del cliente tras el proxy (AS-01): endurecida y probada en local con cabeceras simuladas; **sin comprobar en Render desplegado**. `render.yaml` usa solo `X-Forwarded-For`, con la entrada que añade el proxy más externo; no activa `cf-connecting-ip` (RC3-04: una cabecera que el borde no reescribe la fija el cliente, lo que sería **menos** restrictivo). Si el orden real de `X-Forwarded-For` difiere, los clientes comparten la identidad del proxy (más restrictivo, no suplantable). Uvicorn y `FORWARDED_ALLOW_IPS` en Render: por comprobar al desplegar.
- Instantes de decisión (AI-06): mitigado. El servidor registra el retardo que mide con su reloj cuando el declarado no cuadra, y fija las 2 h del supervisor (`c43e2b7` y auditoría de rc.3). Quedan la tolerancia de red de 5 s reales, el modo `cliente` (solo en local) y el reinicio del reloj al volver a cargar el lote con la misma sesión (RC3-02, registrado en el servidor).
- Fuentes de Google (AI-13): **resuelto** en rc.3 (`30e7729`); la web no hace solicitudes externas.

Los dos defectos numéricos de DL-09 (A y B) se corrigieron en `b17ccfc`.
