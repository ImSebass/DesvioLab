# Bloqueos externos (estado al 2026-12-08)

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

**Riesgos residuales aceptados:** sesiones en memoria (un reinicio las cierra, H-20); tope diario del
asistente agotable por un abuso distribuido (sin costo, H-02). Los dos defectos numéricos de DL-09 (A y B) se corrigieron en `0786d48`. Además (auditoría interna, `auditoria/final/resoluciones_auditoria_interna.md`): el instante de la decisión lo propone el navegador, porque el reloj de la Sala vive en el cliente (AI-06); el tope diario del asistente es por proceso (AI-09); la web carga Google Fonts (T-24, AI-13, E2E S-19).
