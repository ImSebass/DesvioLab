# Informe de auditoría externa — Claude Code (2026-12-12)

**Alcance:** auditoría independiente de punta a punta de `v1.0.0-ag1` (`e2341f7`), como prevé `AUDITORIA_EXTERNA_CLAUDE.md`: corrección de la API, motor matemático, Sala IA, seguridad y secretos, accesibilidad, diseño adaptable y CI.
**Rama:** `claude/auditoria-externa-cl01` (commits `CL-AUD-01`, `CL-AUD-02` y este informe). **Sin publicar:** no hubo push, merge, etiquetas ni despliegues.
**Producción:** no se pudo consultar desde el entorno de la auditoría (el proxy de salida devolvió 403 para `imsebass.github.io` y `desviolab-api.onrender.com`). No se hizo ninguna prueba de carga.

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

- **API:** `llamar_chat_openai_compatible` no comprueba por sí misma `chat_permitido` (lo hace quien la llama); imitaciones de delimitadores en la pregunta (`< /pregunta>`, formas de ancho completo, caracteres de ancho cero) no se neutralizan antes del prompt; los 422 exponen nombres internos de Python; `/api/sala/preguntar` cuesta 5 fichas pero puede disparar una simulación; las acciones de GitHub están fijadas por etiqueta, no por SHA.
- **Motor:** una recomendación puede quedar sin alerta activa cuando la disrupción termina (0 casos en el diseño factorial); `τ_H` nominal de 1,0 h. Estadística, determinismo, convergencia y balance de masa se comprobaron correctos.
- **Frontend:** el distintivo del mapa queda bajo el botón «+» del zoom cerca de 390 px; `aria-label` en `div` sin rol (`Graficas.tsx:128`, `Seguimiento.tsx:70` y `:187`, `TablaCorridas.tsx:252`); los botones de información de los KPI no hacen nada (`ui.tsx:99`). Un reintento de decisión tras un tiempo agotado aún puede recibir 422 (mucho menos probable con 35 s).
- **Producción:** sin verificar desde este entorno (proxy 403).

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
| Arnés con navegador (uvicorn + Vite locales) | la carrera de sesión de la Sala y el foco del diálogo se comportan como se espera |

Ningún resultado científico se regeneró ni se modificó: las huellas de regresión son idénticas y el contrato sigue en 1.8.0.
