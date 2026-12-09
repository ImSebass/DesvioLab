# Registro de cambios

El registro detallado y normativo es `docs/gestion/REGISTRO_CAMBIOS_ESPEC.md` (el antiguo `CLAUDE.md` §11, H-23); este archivo resume por versión.

## Publicación — 2026-12-09 (DL-19, en `main`)

- rc.4 integrada en `main` y subida a GitHub con sus etiquetas. La CI pasa.
- La web se publica en GitHub Pages y la API en Render.
- **AS-01R (seguridad):** en producción, una `X-Forwarded-For` falsa eludía el límite de sesiones por cliente.
  - Causa: Uvicorn sustituía la dirección del par por la entrada izquierda de esa cabecera.
  - Corrección: `render.yaml` arranca Uvicorn con `--no-proxy-headers` e identifica al cliente por `cf-connecting-ip`.
  - Verificado contra la API publicada.
  - Diagnóstico opcional con huellas SHA-256 (`DESVIOLAB_DIAGNOSTICO_XFF`), apagado. pytest: 593 aprobadas, 9 omitidas.

## v1.0.0-rc.4 — 2026-12-09 (restauración del diseño visual original; publicada después en DL-19)

Por decisión expresa del propietario, se retira el rediseño «Kilómetro» (DL-16) y la web vuelve al diseño anterior (commit `59aa375`). Sin cambios en ecuaciones, parámetros, contrato (1.8.0) ni resultados: la huella de regresión y el manifiesto son idénticos.

### Web
- Estilos de `src/styles/` y presentación de las vistas restaurados desde `59aa375`. Se retira `components/Kilometraje.tsx`.
- Se conservan las mejoras funcionales posteriores: sesiones, reloj de la Sala, doble envío, validación de JSON, catálogo generado y medida del mapa al montarse.
- Tipografía original local: Urbanist, Inter y JetBrains Mono (OFL 1.1, repositorios oficiales, sin modificar), sin Google Fonts.
- Ajuste mínimo de contraste en cinco tokens del tema claro (WCAG 1.4.3 y 1.4.11).
- Modelo: el diagrama de bloques muestra solo su título y la figura. `esquema_bloques.py` deja de dibujar el título que citaba `CLAUDE.md` y el pie; la leyenda de colores pasa a `modelo_matematico.md`.

### Pruebas
- E2E 23/23. S-21 comprueba las fuentes originales; los textos esperados vuelven al separador «·».
- `tokens.test.ts` evalúa el peor caso sobre el degradado y las superficies translúcidas.
- `test_web_estatica.py` comprueba las tres familias.
- Corrige el formato de `tests/test_agente.py` (fallo de `ruff format` en la etiqueta rc.3).

## v1.0.0-rc.3 — 2026-12-09 (cierre técnico previo a la auditoría externa; local, sin publicar)

Sin cambios en ecuaciones, parámetros, contrato (1.8.0) ni resultados: manifiesto SHA-256 de 245 archivos
idéntico y huellas de regresión iguales a las de rc.2.

### Web
- **S-19 / T-24 / AI-13:** fuentes Barlow locales (7 WOFF2 del repositorio oficial `jpt/barlow`, OFL 1.1,
  sin modificar, con licencia, autores y sumas SHA-256); `font-display: swap`; sin Google Fonts, preconnect
  ni dns-prefetch. La web no hace solicitudes a terceros (E2E S-19 y S-21 nuevo, con glifos del español).
- **H-22:** `catalogo.generado.ts`, generado desde `params.py` (`web/backend/generar_catalogo.py`); las
  descripciones de los escenarios se construyen con sus parámetros.
- La Sala pide la sesión antes de simular, reinicia el reloj de respuesta con una sesión nueva y lo
  detiene si la sesión expira.

### Seguridad
- **AI-06:** autoridad temporal del servidor sobre los instantes de decisión (ciclo entregado, instantes
  futuros o retroactivos, plazo de 2 h vencido). E2E S-22 nuevo.
- **AI-09:** tope diario del asistente persistente en disco, entre procesos, con falla cerrada.
- **AS-01:** IP del cliente tras el proxy: el par debe ser privado; nunca la entrada izquierda de
  `X-Forwarded-For`; saltos y cabecera del borde configurables. Verificado en local, no en Render.

### Documentación
- **H-23:** `CLAUDE.md` con mapa de lectura (118 → 78 KB); historia y estados anteriores en
  `REGISTRO_CAMBIOS_ESPEC.md` (copia literal); `AGENTS.md` sin repetir §9.
- Recuentos verificados: 14 actividades hechas y 4 con dependencia externa; 26 hallazgos: 14 resueltos,
  7 mitigados y 5 bloqueados por causas externas.
- `web/README.md`: parámetros y seguridad al día (la frase «la sesión la declara el navegador» era falsa
  desde DL-04).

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
