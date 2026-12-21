# Registro de cambios

El registro detallado y normativo es `docs/gestion/REGISTRO_CAMBIOS_ESPEC.md` (el antiguo `CLAUDE.md` §11, H-23); este archivo resume por versión.

## Organización del repositorio — 2026-12-21 (`ORG-01` a `ORG-05`)

Sin cambios en el simulador, el contrato (1.8.0), los resultados ni la web.

- **`ORG-01`:** las auditorías de la raíz pasan a `auditoria/` sin borrar archivos. Rutas antiguas y nuevas: `auditoria/revisiones/ORG-01_mapa_rutas.md`.
- **`ORG-02`:** `scripts/preparar_linux.sh`; el E2E y las capturas funcionan en Linux; LF fijado en `.sh`, `.mjs`, `.html`, `.svg` y `.yaml`.
- **`ORG-03`:** `docs/GUIA_LINUX.md`, `scripts/README.md`, README e índices reescritos, y documentos de gestión puestos al día tras integrar la auditoría externa.
- **`ORG-04`:** las pruebas ya no leen el `.env` de la raíz. Con uno que apuntaba a Gemini fallaban tres pruebas de `calibrar_agente_llm.py` que en la CI, sin `.env`, pasaban.
- **`ORG-05`:** se publican los entregables Word/PDF (01 a 05, regenerados con las fuentes vigentes), las guías y el póster; la propuesta sigue fuera por sus datos personales. En el E2E, S-02, S-05 y S-24 se adaptan a cómo muestra la Sala las respuestas desde `CL-AUD-02` y `CL-AUD-06` (párrafos y «Datos citados»).

## Auditoría externa Claude — 2026-12-12 (rama `claude/auditoria-externa-cl01`)

Sin cambios de ecuaciones, parámetros calibrados, contrato (1.8.0) ni resultados: las dos huellas de regresión son idénticas. Diseño DL-16R intacto (sin cambios en estilos, fuentes ni `index.html`). Informe: `auditoria/claude/INFORME_AUDITORIA_CLAUDE.md`.

- **`CL-AUD-01` (API, motor y CI):** tope de pasos por la API y presupuesto de puntos en la caché de corridas (CL-01, agotamiento de memoria en Render Free); cupo diario de chat reservado de forma atómica y contando los errores del proveedor (CL-02); rechazo en `Q_min,D` cuando `q0` cae justo en el umbral (CL-03); `dt_h ≤ 1` h (CL-04); IPv6 agrupada por `/64` para los límites (CL-05); los 500 inesperados llevan cabeceras CORS (CL-06); más patrones de redacción de secretos y datos personales (CL-07); `pages.yml` con permisos mínimos, solo tras CI de un push del propio repositorio y `npm ci --ignore-scripts` (CL-08).
- **`CL-AUD-02` (frontend):** la Sala espera 35 s al asistente y a las decisiones, y un tiempo agotado se muestra como error en vez de pasar a «Modo sin IA» (CL-09); los errores al crear la sesión se muestran (CL-10); el diálogo devuelve el foco (CL-11); carrera de sesión al simular en la Sala (CL-12); límite de 500 caracteres, IME y saltos de línea (CL-13); el escalamiento no se anuncia cada segundo a lectores de pantalla (CL-14).
- **`CL-AUD-04` (Seguimiento):** la reproducción termina al llegar el camión a su destino (`finRecorrido`, primer evento `llegada_*`); el horizonte de 72 h y el IR no cambian. Si el cursor se arrastra más allá de la llegada, la reproducción sigue hasta el horizonte.
- **`CL-IA-01` a `CL-IA-05` (Sala IA):** el contexto del ciclo pendiente conserva el estado del instante de la alerta (CL-IA-01); en modo sin IA, la plantilla responde según la intención de la pregunta y sin tildes (CL-IA-02, CL-IA-03); se neutralizan las imitaciones del delimitador de la pregunta (CL-IA-04); validación determinista de la respuesta del LLM (campos citados, cifras y recomendación) con caída a plantilla (`respuesta_no_verificada`) (CL-IA-05).
- **`CL-AUD-05`:** una respuesta del LLM rechazada por la validación cuenta contra el cupo diario del cliente (hubo llamada al proveedor).
- **`CL-AUD-06` a `CL-AUD-08` (frontend):** las citas `[campo]` de la IA pasan a un desplegable «Datos citados» (CL-AUD-06); coma decimal en los textos del motor al mostrarlos (CL-AUD-07); rol accesible en contenedores con `aria-label` (CL-AUD-08).
- **`CL-AUD-09` (revisión independiente):** el validador exige el redondeo (media unidad) y constantes exactas; «según» no se toma por «seguir»; orden de intenciones de la plantilla (`ir` ≠ IR, aceptar/rechazar antes que el futuro); entidades HTML anidadas y forma ‹ › del delimitador; «clave» solo con `=` en la redacción; el cupo se devuelve al día de la reserva; chip propio para la respuesta de IA no verificada.

## v1.0.0-ag1 — 2026-12-10 (Programa autónomo Antigravity `AG-DEV-01` a `AG-DEV-04`, rama local `desviolab_audit_fix_program`)

- **Gobernanza y protección visual (`ADR-07`, `ADR-08`):** Antigravity asume como único desarrollador principal del cierre (`AGENTS.md`, `CLAUDE.md` §9); Claude Code queda asignado a la auditoría técnica externa independiente posterior (`AUDITORIA_EXTERNA_CLAUDE.md`). Se aprueba y congela definitivamente el diseño visual `DL-16R` (`baseline/visual-dl16r-da06e4a`).
- **`AG-DEV-01` (`9f0bd86`, seguridad, presupuesto LLM, privacidad y API):** diferida carga de `.env` fuera de la importación de `agent_llm.py`, barrera interna `DESVIOLAB_PERMITIR_LLM=1`, rechazo de tokens negativos en `usage` y `PresupuestoLLM` (`AG-H001`, `AG-H002`); rutas batch sin datos preexportados liberadas del `RLock` global (`AG-H003`); idempotencia tras acotación/escalamiento (`AG-H007`); ajuste de cuota por cliente y límites de sesión en `render.yaml` (`AG-H009`); caché LLM acotada LRU (`1000`) con locks (`AG-H010`); redacción PII/credenciales y retención diaria en JSONL (`AG-H011`); `origenes_cors` productivo, traceback en 500, `isascii()` en `Content-Length` y límites físicos (`AG-H019`, `AG-H021`).
- **`AG-DEV-02` (`c062a9c`, Sala IA, HITL y frontend funcional):** `aceptada=True` en escalamiento `< 10 km` y ocultación de `Rechazar` en `Sala.tsx` (`AG-H004`); renovación automática de sesión ante HTTP 401 en `simular()` (`AG-H005`); aislamiento de campana global, `Ver seguimiento` y eventos co-instantáneos en `t_alerta` (`AG-H006`); resincronización del ciclo `k` tras renovación por 401 (`AG-H012`); ajuste del marcador de incidente en `MapaCorredor.tsx` al `km 118` (`0 px²` de solapamiento en los 5 anchos, 70/70 capturas sin desbordamiento) y `encodeURIComponent` en `Panel.tsx` (`AG-H018`); E2E `25/25` con soporte `DESVIOLAB_E2E_OUT`.
- **`AG-DEV-03` (`cf8b2ff`, matemáticas, estadística y pruebas):** evaluación térmica `k(T(t))` por etapa RK4 y bisección continua de `alerta_q_est` cuando `tau_termico_h > 0` (`AG-H013`, manteniendo idénticos `375/375` casos de `huella_regresion.py --ampliada` y `261/269` de la muestra base); `_CANDADO_RECORTES` y `recortes_q` (`AG-H010`); guarda estricta `Q < Q_min,D` con `cruce_rechazo_q` (`AG-H017`); finitud en `calcular_estadistico`, `k < 2` en Friedman y `len(estrategias) >= 2` (`AG-H020`); endurecimiento de 8 suites de pruebas (`AG-H014`).
- **`AG-DEV-04` (CI/CD, dependencias, empaquetado y documentación):** `.github/workflows/ci.yml` añade integridad de resultados exportados y build Pages `--base=/DesvioLab/`, y `pages.yml` queda condicionado a `CI` (`AG-H015`); `vitest@5.1.2` y `npm audit fix` reducen `npm audit` de 5 a `0` vulnerabilidades (`AG-H016`); `pyproject.toml` en `1.0.0`, `scripts/regenerar_todo.sh` portable en LF, `web/backend/requirements.txt` en LF y `traducir_commit` parametrizable (`AG-H019`); actualización integral de `.env.example` y documentación de gestión (`AG-H022`).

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
