# Plan de QA E2E en navegador — DesvioLab

- **Responsable:** Antigravity (QA de interfaz y E2E)
- **Fecha:** 2026-11-24 · **Versión de contrato esperada:** 1.0.0 (actualizar si T-02, T-03 o T-12 la suben)
- **Objetivo:** verificar en el navegador los flujos críticos del sitio en sus dos modos (con el simulador en vivo y con los datos estáticos exportados) y dejar pruebas automatizables (Playwright recomendado).

## 0. Preparación

**Ubicación (confirmada en `CLAUDE.md` §9.1):** las pruebas E2E van en `web/frontend/e2e/` y los reportes en `web/frontend/e2e/reportes/`. Antigravity solo escribe ahí y, por cada fallo, añade una línea en `docs/gestion/TABLERO.md` §5.

| Paso | Comando o acción |
|---|---|
| Backend | Desde la raíz: `.venv\Scripts\python -m uvicorn sim_core.api:app --host 127.0.0.1 --port 8000` |
| Frontend (dev) | `cd web/frontend && npm ci && npm run dev` → `http://127.0.0.1:5173` |
| Frontend (build) | `npm run build && npm run preview` → `http://127.0.0.1:4173` (proxy `/api` → 8000) |
| Modo estático | Igual que el build, pero con Uvicorn **detenido** |
| Navegadores | Chromium (obligatorio), Firefox y WebKit (deseable) |
| Anchos | 1440, 1024, 768, 390 y 320 px (`DISENO_UI.md` §W12) |
| Temas | claro, oscuro y "sistema" (`prefers-color-scheme`) |
| Evidencia | Captura por paso clave, video por flujo y consola del navegador (no debe haber errores) |

**Datos de referencia** (de `web/public/data/`, generados con la semilla base 42):

| Corrida | Esperado |
|---|---|
| `fresa-D3-E3-r007` (corrida inicial, `ID_INICIAL`) | `estado: entregado`, valor recuperado ≈ 86,2 % (antes de T-02; tras T-02 cambiará, ver F-11) |
| `fresa-D3-E2-r000` | desvío a Pamplona (E2 desvía de inmediato con c = 0) |
| `fresa-D0-E1-r000` | entrega en Bucaramanga sin alertas |

Criterio global de bloqueo: cualquier `NaN`, `Infinity`, `undefined` o `null` visibles como texto, cualquier error en la consola, cualquier pantalla en blanco o cualquier valor de calidad fuera de 0–100 %.

---

## F-01 · Carga inicial y navegación entre vistas (con API)
1. Abrir `/`.
2. Verificar que el Panel carga `fresa-D3-E3-r007` y que la etiqueta de origen dice **"Simulador en vivo"**.
3. Pulsar en orden los enlaces de "Vistas principales": Panel, Seguimiento, Experimentos, Sala IA y Modelo.
4. Usar los botones Atrás y Adelante del navegador.
5. Recargar (F5) en `/seguimiento/fresa-D3-E3-r007`, `/experimentos` y `/modelo`.

**Esperado:** cada vista renderiza sin errores; la URL cambia (`/`, `/seguimiento`, `/experimentos`, `/sala`, `/modelo`); el historial funciona; la recarga directa en una ruta profunda muestra la vista (no un 404); la respuesta de la API trae la cabecera `X-Contract-Version: 1.0.0`.

## F-02 · Configurar y ejecutar una simulación nueva (Panel)
1. Abrir "Configuración de la corrida" y elegir producto = `pollo`, escenario = `D2`, estrategia = `E2`, semilla = 42 y réplica = 3.
2. Pulsar **Simular**.
3. Repetir con `lechuga / D4 / E3`.

**Esperado:** el botón muestra "Simulando…" y queda desactivado mientras tanto; aparece el aviso "Corrida … disponible."; se actualizan los indicadores (valor recuperado, desperdicio, IR), la gráfica Q(t) y el mapa; los porcentajes están en [0, 100] y el `run_id` coincide con la configuración (`pollo-D2-E2-r003`). El tiempo de respuesta es < 7 s (si supera el límite de `datos.ts:30`, registrar el tiempo).

## F-03 · Validación de entradas (Panel → API)
1. Con la herramienta de red, o desde el formulario si lo permite, enviar `POST /api/simular` con `tf_h: 0`, `dt_h: -1`, `q0: 1.5`, `producto: "mango"` y un campo extra `foo: 1`.
2. En el formulario, introducir réplica negativa y semilla no numérica.

**Esperado:** la API responde 422 con `{"error": "..."}` y la web muestra un mensaje de error legible sin romper la vista. El formulario impide o explica los valores inválidos.

## F-04 · Seguimiento: reproducción temporal y mapa
1. Ir a `/seguimiento/fresa-D3-E3-r007`.
2. Usar la línea de tiempo de capacidad: mover el cursor al inicio de la disrupción, a la alerta y a la decisión.
3. Activar y pausar la reproducción.
4. En el mapa, usar zoom +/−, desplazamiento y centrado.
5. Abrir "Detalles del lote" y la pestaña o lista de telemetría.
6. Buscar `fresa-D3-E2-r000` en "Buscar por ID, producto o escenario".

**Esperado:** el marcador del camión se mueve de forma coherente con `x_km`. En la corrida E2, tras el desvío, el camión regresa hacia Pamplona (km 80) y no supera Bucaramanga. Los eventos aparecen en orden cronológico; la telemetría (`/api/telemetria/{id}`) tiene tantos mensajes como puntos de la serie; c(t) = 0 en la ventana D3; la búsqueda abre la corrida correcta.

## F-05 · Sala IA: aceptar la recomendación (flujo crítico de las sesiones con humanos)
1. Con la API activa, abrir `/sala?lote=fresa-D3-E3-r007`.
2. Iniciar la sesión (enviar una pregunta al agente) y verificar la tarjeta de recomendación: acción, VE continuar, VE desviar, justificación, confianza y la etiqueta "Agente sustituto".
3. Pulsar **Aceptar**.
4. Ir a Panel y Seguimiento.

**Esperado:** `POST /api/decision` → 200; el mensaje dice "Decisión registrada · … · operador"; la corrida reanudada termina **entregada en Bucaramanga con ≈ 86,2 %** (bitácora del 2026-11-20); Panel y Seguimiento muestran la corrida actualizada con el evento `decision` (actor operador). Recargar la página **no** debe permitir una segunda decisión distinta: la API devuelve 422 "ya fue registrada" y la web lo muestra.

## F-06 · Sala IA: rechazar la recomendación
1. Reiniciar Uvicorn (las decisiones viven en memoria).
2. Repetir F-05 y pulsar **Rechazar**.

**Esperado:** se ejecuta la acción contraria ("Rechazar aplica la acción alternativa"); la corrida termina **rescatada en Pamplona con ≈ 69,0 %**. Anotar que la web solo implementa la semántica `"contraria"`; `statu_quo` no se puede elegir desde la interfaz (hallazgo de cobertura, no un fallo).

## F-07 · Sala IA: escalamiento al supervisor
1. Reiniciar Uvicorn, abrir la Sala IA con la misma corrida, iniciar la sesión y **no responder**.
2. Observar el contador "Se escala en … simulados" hasta "Tiempo agotado · Se escala al supervisor".

**Esperado:** al agotarse el tiempo se envía la decisión automáticamente, una sola vez (ver `Sala.tsx:160-168`), con `actor: "supervisor"`, `escalado: true` y la acción recomendada. Las vistas se actualizan. Escalamiento por < 10 km de Pamplona: **NO VERIFICADO** en la interfaz; documentar si existe un caso que lo dispare.

## F-08 · Experimentos
1. Abrir `/experimentos` y recorrer los 4 productos.
2. Revisar las barras de valor recuperado por escenario y estrategia, la dona y el IR, el heatmap 3×5, la tabla de Friedman y Wilcoxon-Holm y la campaña de confianza.
3. Pasar el cursor por las barras y leer las etiquetas accesibles.

**Esperado:** cada producto carga `/api/experimentos/{p}` y `/api/confianza/{p}`; n = 30 por celda; los p-valores están entre 0 y 1; la confianza C está en [0, 1] y converge en la gráfica; los valores coinciden con `docs/04_resultados_articulo/datos/factorial_celdas.csv` (contrastar 3 celdas al azar).

## F-09 · Modelo
1. Abrir `/modelo`.
2. Verificar las ecuaciones KaTeX, las figuras (diagrama causal y Forrester) con su ampliación ("Ver …") y la tabla de parámetros por producto.

**Esperado:** ninguna ecuación muestra error de KaTeX; la tabla coincide con `CLAUDE.md` §4 (fresa Ea 36,7, k_ref 0,0040; lechuga 59,5 y 0,00139; res 87,9 y 0,00325; pollo 81,7 y 0,00499). Registrar las solicitudes externas en la pestaña de red (hoy, Google Fonts: SEG-04).

## F-10 · Modo estático (sin backend)
1. Detener Uvicorn y servir el build (`npm run preview`).
2. Repetir F-01, F-04, F-08 y F-09.
3. Intentar Simular con una configuración que **no** esté exportada (p. ej. réplica 5).
4. Intentar Aceptar en la Sala IA.

**Esperado:** la etiqueta dice "Datos exportados"; las vistas de lectura funcionan; Simular muestra "Conecta el simulador para ejecutar esta configuración…" y la decisión muestra "Conecta el backend de DesvioLab…"; no hay pantallas en blanco.

## F-11 · Integridad de identificadores (regresión de FUN-01; ejecutar tras T-02)
1. Con la API, simular `fresa/D3/E3`, réplica 7 y semilla 42; después, la misma réplica con semilla 999.
2. Abrir ambos en Seguimiento.

**Esperado (después de T-02):** dos `run_id` distintos; ninguno sobrescribe `fresa-D3-E3-r007` canónica (semilla 49). **Antes de T-02** se reproduce el fallo: el segundo reemplaza al primero. Registrarlo como evidencia.

## F-12 · Errores del backend
1. Con la API activa, forzar un 500 (p. ej. detener Uvicorn durante una solicitud o usar un proxy que devuelva 500).
2. Solicitar `/api/corridas/no-existe`.

**Esperado (tras T-17/CAL-03):** un 5xx se muestra como error y no como "Datos exportados". Hoy la web pasa en silencio a los datos exportados: registrar el comportamiento actual.

## F-13 · Accesibilidad y responsive
1. Navegar todo el sitio solo con el teclado (Tab, Shift+Tab, Enter, Esc en los diálogos). Comprobar el enlace "saltar al contenido" (`#contenido`).
2. Ejecutar axe-core o Lighthouse (accesibilidad) en las 5 vistas, en tema claro y oscuro.
3. Repetir F-01 y F-05 a 390 y 320 px.
4. Cambiar de tema y recargar.

**Esperado:** foco visible y orden lógico; los diálogos atrapan el foco y se cierran con Esc; sin infracciones "serious" ni "critical" en axe; contraste AA; sin desplazamiento horizontal a 320 px; el tema elegido persiste (`localStorage desviolab-tema`) y, si `localStorage` está bloqueado, la página sigue funcionando.

## F-14 · Compatibilidad de contrato
1. Con un proxy o mock, responder `/api/parametros` con `X-Contract-Version: 2.0.0`.

**Esperado:** la web muestra el aviso "Contrato 2.0.0 incompatible…" en lugar de renderizar los datos (`datos.ts:20-27`).

---

## Matriz de priorización

| Flujo | Prioridad | Motivo |
|---|---|---|
| F-05, F-06, F-07 | P0 | Sesiones con humanos (H3), evidencia del estudio |
| F-01, F-02, F-04, F-10 | P0 | Uso principal del tablero |
| F-08, F-09 | P1 | Presentación de resultados |
| F-11, F-12 | P1 | Regresión de hallazgos de la auditoría |
| F-03, F-13, F-14 | P2 | Robustez, accesibilidad y contratos |

## Reporte esperado de Antigravity
Por flujo: estado (OK / FALLA / BLOQUEADO / NO VERIFICADO), navegador, ancho, tema, capturas, errores de consola y, si falla, pasos mínimos de reproducción. El reporte completo se guarda en `web/frontend/e2e/reportes/` (un archivo por ejecución, p. ej. `AAAA-MM-DD-tNN.md`). Cada fallo se registra además con **una línea** en `docs/gestion/TABLERO.md` §5 (dirigida a Codex, con el enlace al reporte).
