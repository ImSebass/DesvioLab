# Registro de cambios

El registro detallado y normativo es `CLAUDE.md` §11; este archivo resume por versión.

## v1.0.0-rc.2 — 2026-12-08 (candidata local, sin publicar)

### Correcciones numéricas (DL-09)
- **Defecto A:** dentro de un paso de RK4, el régimen de la vía (antes o después de Pamplona) se fija con la
  X inicial del subintervalo; el cruce de L_P sigue siendo un evento por bisección. Error en D1 frente a
  `solve_ivp`: 1,1e-3 → 1,05e-5.
- **Defecto B:** el IR usa el límite izquierdo de P en el instante del desvío. Error en D3-E2: 7,4e-4 → 7,1e-7.
- Las 5 pruebas xfail pasan sin marca; malla completa de convergencia: 123 aprobadas, 0 omitidas, 0 xfail.

### Resultados regenerados
- Regeneración completa, cada paso desde un árbol limpio y confirmado en su propio commit
  (`scripts/regenerar_todo.sh`). T-58 conservado en `docs/04_resultados_articulo/evidencia/t58_antes_dl09/`.
- Efecto (`auditoria/final/resultados_dl09.md`): valor recuperado +0,001 a +0,008 pp solo en D1 y D2;
  IR ≤ 0,0003; desperdicio, destinos y desvíos sin cambios; ninguna prueba de Holm ni del LMM cambia de
  significación; en pollo D2, E1, E2R y E3 pasan a empatar exactamente. Ninguna conclusión cambia.
- Manifiesto SHA-256 de 245 archivos (datos, figuras, sensibilidades y web).

### Refactorización (DL-15)
- Integrador, estrategias, `simular`, API y sensibilidad sin cambiar resultados: huella de regresión
  idéntica en 269 casos (`scripts/huella_regresion.py`).

### Seguridad (DL-06, bloque C)
- `.env` ya no puede habilitar proveedores (`DESVIOLAB_PERMITIR_*` solo desde el entorno real);
  `DESVIOLAB_ENTORNO=pruebas` bloquea toda salida antes de abrir la conexión.

### Web (DL-16)
- Rediseño «Kilómetro»: tokens claro/oscuro con contraste WCAG verificado, estrategias con color y forma,
  kilometraje del corredor, Sala como mesa de decisión, procedencia de las figuras del modelo.
- Sin desbordamiento horizontal en 5 vistas × 7 anchos (320–1920 px) × 2 temas.
- E2E S-01..S-07 actualizado al diseño y a las sesiones, con flujos nuevos.

### CI (DL-17)
- `pip-audit` audita los pines del lock (no las herramientas del runner); marcador `slow` registrado.

### Auditoría interna y E2E
- Auditoría independiente (`auditoria/final/auditoria_interna.md`): corregidos AI-01 (tope del cuerpo por
  trozos), AI-02 (costo de las lecturas que simulan), AI-04 (procedencia del manifiesto), AI-05 (muestra
  ampliada del oráculo, 375 casos, idéntica antes y después del refactor), AI-07 y AI-08 (retención y
  huellas con sal). Resoluciones en `resoluciones_auditoria_interna.md`.
- E2E: 21 flujos con la web y la API reales, 20 pasan; S-19 (Google Fonts) abierto.

### Historial
- Historial local de la rama saneado de rutas con el nombre de usuario (`auditoria/final/saneamiento_historial.md`);
  `main` y el remoto sin cambios; mapa de hashes en `auditoria/final/mapa_hashes_saneamiento.txt`.

### Documentación
- Verificación de referencias ampliada, cribado preliminar asistido (no válido para PRISMA),
  procedimientos para revisores humanos y para sesiones con participantes (DL-11, DL-12, DL-14).
- Informe final §4.11, artículo v0.9, `CLAUDE.md` §8, §10 y §11.

## v1.0.0-rc.1 — 2026-12-08 (candidata local, sin publicar)

### Seguridad
- Sesiones de la Sala emitidas por el servidor y aisladas entre usuarios; la corrida canónica es inmutable
  (H-01). Contrato 1.8.0 (`SesionSala`).
- Límites de la API: solicitudes por cliente (429), tamaño del cuerpo (413), simulaciones simultáneas
  (503), sesiones por cliente y en total (H-02, H-12).
- El servidor fija actor, escalamiento y aceptación (H-11).
- Presupuesto de los LLM reservado por intento y cota de salida efectiva; calibración pagada bloqueada sin
  cota verificada (B2, H-03).
- Redacción de credenciales, registro mínimo, seudónimos y retención (I4, H-04).

### Correcciones
- Asistente de la Sala: sin recomendaciones futuras ni `run_id` (I1), relectura del reporte al reabrir la
  vía (I11), cupo devuelto en todo fallo (I3), aviso de recorte local (M1), tokens con razonamiento (I7).
- Decisión repetida con recomendación nula idempotente (I5).
- Web: escalamiento solo antes de Pamplona (H-11), instante del contexto (H-10), validación de JSON (H-16).

### Verificación
- Convergencia dt/dt/2/dt/4 en los 5 escenarios y referencia independiente con `solve_ivp` (H-18).
- Recortes numéricos medidos e inactivos (H-17).
- `experiment_id` y manifiesto SHA-256 de los resultados (H-08, H-21).
- Flujo de CI manual de validación científica y auditoría de dependencias (H-19, sin ejecutar).

### Documentación
- Verificación de referencias, registro de 67 parámetros, búsqueda real en OpenAlex (H-13, H-05 parcial).
- Matrices de modelo y de validación, decisiones, bloqueos, hoja de ruta y traspaso.

### Sin cambios
- Resultados científicos (T-58), calibración 7/15 (κ = 0).

## v1.0 — 2026-11-25
Cierre inicial (ver `CLAUDE.md` §11, entrada «Cierre v1.0»).
