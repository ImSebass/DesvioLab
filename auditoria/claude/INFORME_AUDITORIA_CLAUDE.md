# Informe de auditoría externa — Claude Code (2026-12-12)

**Alcance:** auditoría independiente de punta a punta de `v1.0.0-ag1` (`e2341f7`), como prevé `AUDITORIA_EXTERNA_CLAUDE.md`: corrección de la API, motor matemático, Sala IA, seguridad y secretos, accesibilidad, diseño adaptable y CI.
**Rama:** `claude/auditoria-externa-cl01` (commits `CL-AUD-01` a `CL-AUD-09` y `CL-IA-01` a `CL-IA-05`; ver §5 y §6).
**Producción:** el proxy del terminal devuelve 403 para `imsebass.github.io` y `desviolab-api.onrender.com`; la producción se recorrió en modo de solo lectura con un navegador en la nube (§5). No se hizo ninguna prueba de carga. El detalle completo está en `DUET_AUDITORIA_INTEGRAL/`.

## 1. Línea base (`e2341f7`, antes de tocar nada)

| Verificación | Resultado |
|---|---|
| `ruff check .` y `ruff format --check .` | sin errores |
| `pytest` | ≈ 695 aprobadas, 9 omitidas (8 de convergencia ampliada por variable de entorno, 1 por fixture de Vensim) |
| `huella_regresion.py` (base) | `f086e2bf…cd873a7`, 269 casos |
| `huella_regresion.py --ampliada` | `366bfa29…3c1e26`, 375 casos |
| Frontend: `typecheck`, `lint`, Vitest, `build` | sin errores; Vitest 71/71 |
| `npm audit` / `pip-audit` | 0 vulnerabilidades / 0 vulnerabilidades |
| Secretos en el árbol y en el historial | ninguno encontrado |
| Congelamiento DL-16R (`git diff da06e4a -- web/frontend/src/styles web/frontend/src/assets/fuentes web/frontend/index.html`) | vacío |

## 2. Hallazgos corregidos

Cada hallazgo se reprodujo antes de corregirlo y tiene una prueba que falla con el código anterior (en `tests/test_auditoria_claude.py`, 19 de sus 23 pruebas fallaban en `e2341f7`; las otras 4 son de control) o en `web/frontend/src/api/datos.test.ts`.

| ID | Gravedad | Hallazgo | Corrección |
|---|---|---|---|
| CL-01 | Alta | Una corrida de 20 000 pasos por la API guarda series enormes en la caché LRU; unas pocas agotan los 512 MB de Render Free. | `DESVIOLAB_MAX_PASOS_API` (1440 por defecto, 288–20 000) devuelve 422 por encima; la caché expulsa también por presupuesto de puntos (`max_corridas × 320`), conservando siempre una entrada. |
| CL-02 | Media | El cupo diario de chat por cliente se comprobaba y registraba por separado (una ráfaga en paralelo lo superaba) y los errores del proveedor no contaban. | `ContadorChatClienteDia.reservar` comprueba e incrementa bajo el candado; se devuelve el cupo solo si no hubo intento al proveedor. |
| CL-03 | Media | Con `q0 = Q_min,D` (0,50) exacto, la condición de candidato `Q > Q_min,D + 1e-12` impedía detectar el cruce: el lote se aceptaba en Pamplona por debajo del umbral, y el resultado dependía de `dt`. | Condición `Q ≥ Q_min,D` en `integrator.py`. Misma regla de §3 (`Q < Q_min,D` ⇒ rechazo). Huellas sin cambios. |
| CL-04 | Media | Con `dt_h` grande (> 1 h) el RK4 se vuelve inestable (τ_u = τ_W = 1 h) y la API lo aceptaba. | `simulate.DT_MAX_H = 1,0`; 422 por encima. Límite de entrada, no cambia el modelo. |
| CL-05 | Media-baja | Una IPv6 cambiante dentro del mismo `/64` eludía los límites por cliente. | `identidad_limites`: IPv6 agrupada por `/64`; IPv4 mapeada en IPv6 cuenta como IPv4. |
| CL-06 | Baja | Un 500 inesperado salía sin cabeceras CORS: el navegador lo mostraba como error de red. | El middleware captura la excepción, la registra y responde 500 con las cabeceras. `test_telemetria` permite ahora esa captura en `api.py`, documentada. |
| CL-07 | Baja | Huecos en la redacción de telemetría: tokens de GitHub, `Basic`, cabeceras `x-api-key`/`authorization`, claves en JSON, contraseñas, cédulas, celulares colombianos, tarjetas (Luhn), formas Unicode. | Normalización NFKC y patrones nuevos en `privacidad.py`; los textos del simulador no cambian (pruebas de control). Una semilla de 16 dígitos que pase Luhn se redacta: se acepta. |
| CL-08 | Baja | `pages.yml` daba permisos de escritura a todo el flujo y podía construir tras un CI lanzado desde un fork. | Permisos `contents: read` por defecto y `pages`/`id-token` solo en `publicar`; construye solo con `workflow_dispatch` o tras CI exitoso de un push del propio repositorio; `npm ci --ignore-scripts`. |
| CL-09 | Alta | El cliente cortaba a los 7 s; la Sala con LLM tarda más y pasaba a «Modo sin IA» aunque la API funcionara. | 35 s para preguntar y decidir; un tiempo agotado es `TiempoAgotado`, error visible, no API ausente. |
| CL-10 | Media | Un 429/5xx al crear la sesión se tragaba y se simulaba con datos exportados sin avisar. | El error se muestra; solo se cae a datos exportados si la API está ausente. |
| CL-11 | Media | El diálogo perdía el foco al cerrarse y quedaba abierto si se desmontaba. | `useLayoutEffect`: guarda el elemento activo, lo enfoca al cerrar y cierra el diálogo al desmontar. |
| CL-12 | Media | Al simular una corrida nueva en la Sala, la sesión anterior podía seguir mostrando el lote viejo. | Se guarda el lote nuevo justo después de simular. |
| CL-13 | Baja | Preguntas sin límite visible, Enter enviaba durante la composición IME y los saltos de línea se perdían. | `maxLength` 500 con contador para lectores de pantalla, `isComposing`, `parrafos()`. |
| CL-14 | Baja | La cuenta regresiva del escalamiento estaba en una región `aria-live` y se anunciaba cada segundo. | Región aparte que anuncia solo los cambios de estado. |

## 3. Hallazgos no corregidos (riesgo residual)

- **API:** `llamar_chat_openai_compatible` no comprueba por sí misma `chat_permitido` (lo hace quien la llama); los 422 exponen nombres internos de Python; `/api/sala/preguntar` cuesta 5 fichas pero puede disparar una simulación; las acciones de GitHub están fijadas por etiqueta, no por SHA.
- **Motor:** una recomendación puede quedar sin alerta activa cuando la disrupción termina (0 casos en el diseño factorial); `τ_H` nominal de 1,0 h. Estadística, determinismo, convergencia y balance de masa se comprobaron correctos.
- **Frontend:** el distintivo del mapa queda bajo el botón «+» del zoom cerca de 390 px; los botones de información de los KPI solo muestran la definición como `title` (sin efecto al tocar en móvil, `ui.tsx:99`). Un reintento de decisión tras un tiempo agotado aún puede recibir 422 (mucho menos probable con 35 s).
- **Sala IA:** el validador de respuestas es heurístico: detecta cifras sin respaldo, campos inexistentes y una recomendación contraria cuando se dice con «recomienda/sugiere»; no detecta paráfrasis («lo más prudente es desviar») ni juzga el razonamiento. Una lista vacía del contexto acepta cualquier subcampo citado. Sin memoria conversacional.

## 4. Verificación después de las correcciones (rama, este informe incluido)

| Verificación | Resultado |
|---|---|
| `ruff check .` / `ruff format --check .` | `All checks passed!` / `197 files already formatted` |
| `pytest` | 711 aprobadas, 9 omitidas, 0 fallos |
| `huella_regresion.py` (base) | `f086e2bf9445af06213919e665d88d4abfffc125c57d04201e71b752cbd873a7`, 269 casos (igual) |
| `huella_regresion.py --ampliada` | `366bfa29cd2fa18d55f1b6d5b83ff55c50a4195d86eba2f4f482e0510b3c1e26`, 375 casos (igual) |
| Frontend `typecheck`, `lint`, `build --base=/DesvioLab/` | sin errores |
| Vitest | 74/74 |
| `npm audit` | 0 vulnerabilidades |
| Congelamiento DL-16R | diff vacío |
| Arnés con navegador local | **no ejecutado**: el entorno no tiene Chromium y la suite E2E del repositorio usa rutas de Windows; CL-11 y CL-12 quedan cubiertos por revisión de código y pruebas unitarias (corrección de esta fila: una versión anterior de este informe decía que se había comprobado) |

Ningún resultado científico se regeneró ni se modificó: las huellas de regresión son idénticas y el contrato sigue en 1.8.0.

## 5. Segunda fase (programa integral, 2026-12-12)

| ID | Gravedad | Hallazgo | Corrección |
|---|---|---|---|
| CL-AUD-04 | Media | La reproducción del Seguimiento seguía hasta 72 h aunque el camión llegara antes (p. ej. 34,6 h en `fresa-D3-E3-r007`). | `finRecorrido` (primer evento `llegada_*`); la reproducción termina ahí. El horizonte del motor y el IR no cambian (truncar la integración alteraría el IR). |
| CL-IA-01 | Media | Si el supervisor desviaba en el instante de la alerta, el contexto del ciclo pendiente perdía el punto con la alerta activa. | Se conserva el punto δ = 0 con la alerta. |
| CL-IA-02/03 | Media | En modo sin IA casi cualquier pregunta recibía el mismo resumen; las tildes impedían reconocer intenciones. | Plantillas por intención, sin tildes, con cita de cada cifra. |
| CL-IA-04 | Media | Imitaciones del delimitador `<pregunta>` (entidades, ancho completo, ancho cero) llegaban al prompt. | NFKC, entidades decodificadas, sin caracteres de formato, `<`/`>` → ‹ ›. |
| CL-IA-05 | Alta | Ninguna comprobación de la respuesta del LLM: cifras o campos inventados llegaban al operador. | `validar_respuesta_llm`; si falla, plantilla con `motivo_plantilla = respuesta_no_verificada`, sin caché. |
| CL-AUD-05 | Baja | Una respuesta rechazada por la validación devolvía el cupo aunque hubo llamada al proveedor. | Cuenta contra el cupo del cliente. |
| CL-AUD-06 | Baja | Las citas `[estado_actual.q]` del LLM se mostraban en el texto (observado en producción con `gemini-3.1-flash-lite`). | Se quitan del párrafo y se listan en «Datos citados». |
| CL-AUD-07 | Baja | Punto decimal en textos del motor («28.99 h», «α=0.70») junto a coma decimal en el resto. | Conversión al mostrar; datos y huellas sin cambios. |
| CL-AUD-08 | Baja | `aria-label` en `div` sin rol. | `role="group"`/`role="img"`. |
| CL-AUD-09 | Media | Revisión independiente (sesión que no hizo los cambios): validador con tolerancia de una unidad entera (aceptaba 81 % por 80,2 % y «3 h» sin respaldo), plantillas mal enrutadas («ir» como IR), «según» como «seguir», delimitador con entidades anidadas, «clave:» redactado, cupo devuelto al día equivocado, reinicio de la reproducción, chip engañoso. | Corregidos con pruebas en `tests/test_revision_independiente.py` y `dominio.test.ts`. |

## 6. Verificación final de la rama

| Verificación | Resultado |
|---|---|
| `ruff check .` / `ruff format --check .` | `All checks passed!` / `200 files already formatted` |
| `pytest` (JUnit) | 779 pruebas: 770 aprobadas, 9 omitidas, 0 fallos |
| Huellas base / ampliada | `f086e2bf…cd873a7` (269) / `366bfa29…3c1e26` (375): idénticas |
| Frontend `typecheck`, `lint`, `build --base=/DesvioLab/` | sin errores |
| Vitest | 86/86 |
| `npm audit` | 0 vulnerabilidades |
| Congelamiento DL-16R | diff vacío |
