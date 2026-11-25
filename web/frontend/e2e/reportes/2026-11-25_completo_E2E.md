# Reporte de QA Funcional y E2E Completo (F-01 a F-14) — Punto de Control 3 (`main` @ `64fb919`)

- **Responsable:** Antigravity CLI (QA funcional y E2E; sin cambios en código de producción ni ramas)
- **Fecha:** 2026-11-25
- **Rama y commit:** `main` · `64fb919` (`estado: DETENIDO EN PUNTO DE CONTROL 3 (lote 4)...`)
- **Versión de contrato verificada:** `1.4.0` (en `sim_core.api`, `X-Contract-Version`, `web/public/data/indice.json`, `web/public/data/experimentos/*.json` y `web/frontend/src/types/contracts.ts`)
- **Configuración del agente:** `usar_llm = false` (`DESVIOLAB_PERMITIR_LLM` no definida; agente sustituto determinista)
- **Alcance (todos los flujos F-01 a F-14 sobre los datos regenerados de T-36, en orden de prioridad):**
  - **P0:** F-05, F-06, F-07, F-01, F-02, F-04, F-10
  - **P1:** F-08, F-09, F-11, F-12
  - **P2:** F-03, F-13 (accesibilidad, responsive, temas y contrato 1.4.0), F-14

---

## 1. Entorno y comandos ejecutados

| Componente | Versión / Valor |
|---|---|
| Sistema operativo | Windows |
| Python (`.venv`) | Python 3.11.9 |
| Node.js | v24.22.0 |
| Navegador | Chromium headless `Chrome/141.0.7390.37` (CDP) |
| Anchos probados | `1440`, `1024`, `768`, `390` y `320` px (`DISENO_UI.md` §W12) |
| Temas probados | Claro (`light`), oscuro (`dark`) y sistema (`prefers-color-scheme`) |
| Backend | `uvicorn sim_core.api:app --host 127.0.0.1 --port 8000` |
| Frontend | `vite preview` (`127.0.0.1:4173`, proxy `/api` → `127.0.0.1:8000`, build fresco de `64fb919`) |

### Comandos

```powershell
# 1. Verificación de commit, árbol limpio y datos regenerados (T-36)
git rev-parse --short HEAD
git status --short
git log --oneline a72cf84..HEAD

# 2. Build, lint y pruebas unitarias del frontend
npm --prefix web run build
npm --prefix web run lint
npm --prefix web test

# 3. Servidores durante la suite E2E (con DESVIOLAB_PERMITIR_LLM sin definir)
.\.venv\Scripts\python.exe -m uvicorn sim_core.api:app --host 127.0.0.1 --port 8000
npm --prefix web/frontend run preview -- --host 127.0.0.1 --port 4173 --strictPort

# 4. Ejecución automatizada E2E completa (F-01 a F-14) en Chromium (CDP)
#    (reiniciando Uvicorn entre F-05, F-06, F-07 y F-01; deteniéndolo en F-10)
node <scratch>/e2e_completo.mjs
node <scratch>/e2e_verify_f05_f13.mjs
```

- **Resultados previos de frontend:** `tsc --noEmit && vite build` OK (1,64 s); ESLint (`--max-warnings 0`) 0 errores y 0 advertencias; Vitest **14/14** aprobadas (`src/dominio.test.ts` 4, `src/api/datos.test.ts` 10).

---

## 2. Resumen ejecutivo

| Prioridad | Flujo | Nombre | Estado | Notas clave |
|---|---|---|---|---|
| **P0** | **F-05** | Sala IA: aceptar, múltiples ciclos y cambio de reporte | **PASA** | `r007` entrega en Bucaramanga con `87,46 %` (`Δ = 0,00 pp` vs JSON T-36); 422 tras F5; 3 ciclos secuenciales (`0,1→1,1→2,1 h`); FIX05 HTTP 200. |
| **P0** | **F-06** | Sala IA: rechazar la recomendación | **PASA** | Acción contraria (`continuar` → `desviar`, `operador`), rescatada en Pamplona (`69,04 %`). |
| **P0** | **F-07** | Sala IA: escalamiento al supervisor | **PASA** | Timeout 2 h (120 s reales, 1 solo POST), `< 10 km` de Pamplona (`A 5,0 km`) y `segundo_rechazo` (T-03) verificados. |
| **P0** | **F-01** | Carga inicial y navegación entre vistas (con API) | **PASA** | `r007` (`87,5 %`), `"Simulador en vivo"`, `X-Contract-Version: 1.4.0`, `/favicon.svg` 200, 5 vistas, historial, F5 200, **0 errores consola**. |
| **P0** | **F-02** | Configurar y ejecutar una simulación nueva (Panel) | **PASA** | `pollo-D2-E2-r003-s42` (156 ms), `pollo-D2-E2-r003` (138 ms), `lechuga-D4-E3-r003` (140 ms), `< 7 s`, 0 errores. |
| **P0** | **F-04** | Seguimiento: reproducción temporal, mapa y telemetría | **PASA** | `r007` semilla 49, `c=0`, play/pausa, zoom/centrado, telemetría `323 === 323`, eventos cronológicos, E2 regresa a km 80. |
| **P0** | **F-10** | Modo estático (sin backend) | **PASA** | `"Datos exportados"` (`87,5 %`), vistas de lectura operativas, avisos claros al simular réplica 5 o decidir en Sala IA. |
| **P1** | **F-08** | Experimentos (4 productos) | **PASA** | `n=30`, D3 fresa **E1 84,3 %, E2 68,9 %, E3 81,9 %**, contraste CSV exacto (`Δ = 0,0000`), `p = null` se muestra como `—` con `motivo_sin_p`. |
| **P1** | **F-09** | Modelo | **PASA** | 15 bloques KaTeX sin errores, 2 figuras con `alt` y ampliación, tabla exacta §4; registra Google Fonts (SEG-04). |
| **P1** | **F-11** | Integridad de identificadores (`run_id`) | **PASA** | `r007` semilla 49 intacta; sufijos `-s42`, `-s999`, `-xedf0391c` y `-s999-xedf0391c` sin sobrescribir canónicas. |
| **P1** | **F-12** | Errores del backend (`404`, `409`, `422`, `500`) | **PASA** | `404` con mensaje propio, `409` `ColisionRunId` en API/UI, `422` en UI, `500` JSON válido y truncado sin fallback a `/data/`. |
| **P2** | **F-03** | Validación de entradas (Panel → API) | **PASA** | 6/6 payloads inválidos → HTTP 422 `{"error": ...}`; validación HTML5 en réplica negativa y semilla vacía. |
| **P2** | **F-13** | Accesibilidad, responsive, temas y contrato `1.4.0` | **PASA** | Teclado, foco visible, `alt`/labels/`h1`, contraste WCAG AA (claro y oscuro), 0 overflows en `320–1440 px`, temas + `localStorage` bloqueado, contrato `1.4.0`. |
| **P2** | **F-14** | Compatibilidad de contrato | **PASA** | `X-Contract-Version: 2.0.0` bloquea render sin fallback; `1.99.0` renderiza las 4 filas normalmente. |

**Totales:** **14/14 flujos PASA**, **0 FALLA**. Cero `NaN`/`Infinity`/`undefined`/`null` visibles como texto, cero pantallas en blanco, cero excepciones JS (`pageerror`), calidad siempre en `0–100 %` y consola limpia en navegación normal.

---

## 3. Resultados detallados por flujo y paso

### P0 · F-05 — Sala IA: aceptar recomendación, múltiples ciclos y cambio de reporte · **PASA**

| Paso | Esperado | Obtenido | Resultado |
|---|---|---|---|
| 1–2. Abrir `/sala?lote=fresa-D3-E3-r007`, iniciar sesión y verificar tarjeta | Muestra acción, VE continuar, VE desviar, justificación, confianza y etiqueta `"Agente sustituto"` | `accion="Continuar a Bucaramanga"`, chips `["Alerta · Cierre reportado", "Agente sustituto"]`, VE `["Continuar 83,0 %", "Desviar 66,1 %"]`, confianza `79,0 %` | **PASA** |
| 3. Pulsar **Aceptar** en `fresa-D3-E3-r007` (semilla 49) y contrastar con `web/public/data/` | `POST /api/decision` → 200; `"Decisión registrada · … · operador"`; resultado coherente con el JSON regenerado (`87,46 %`, `estado="entregado"`) | HTTP `200`, `"Decisión registrada · Continuar a Bucaramanga · operador"`, `estado="entregado"`, `valor=87,46 %` (`JSON exportado=87,46 %`, `Δ = 0,00 pp`) | **PASA** |
| 4. Verificar actualización en Panel y Seguimiento | Seguimiento muestra la decisión registrada con actor `operador` | Pestaña `Decisiones`: `"Continuar a Bucaramanga operador · 1,7 h · Retardo 0,0 h"` | **PASA** |
| 5. Recargar (F5) `/sala?lote=fresa-D3-E3-r007` e intentar decisión distinta | La API responde HTTP `422` y la web muestra el error sin pisar la decisión | HTTP `422`, mensaje en `.sala-error`: `"Decisión 2: su ciclo no puede abrirse antes de la decisión anterior"` | **PASA** |
| 6. **T-12 (varias decisiones)** y **FIX05 (cambio de reporte posterior al aviso)** | Corrida multiciclo avanza por 3 ciclos (`0,1 → 1,1 → 2,1 h`) cerrando con 3 decisiones de operador y 0 errores de consola; cambio de reporte a `2,0 h` no invalida decisión humana tomada en `2,2 h` (HTTP `200`) | `fresa-D3-E3-r002-x85565e29`: ciclos `[0,1 → 1,1 → 2,1]`, cierre `"Decisión registrada · Desviar a Pamplona · operador"`, `decAPI=3`, `consoleErrors=0` *(verificado en sesión limpia sin arrastrar el 422 intencional del paso 5)*; FIX05 (`fresa-D3-E3-r000-xffd7e824`) `POST /api/decision` (`t_alerta=1,0`, `t_decision=2,2`) → HTTP `200` | **PASA** |

*Contraste con datos regenerados (T-36):* el valor recuperado de `fresa-D3-E3-r007` (semilla 49, cinética muestreada `k_ref=0,003761`, `Ea=36,61`) es **`87,46 %`** (`87,5 %` en UI), coincidiendo exactamente con `web/public/data/corridas/fresa-D3-E3-r007.json` (el `≈ 86,2 %` de `PLAN_QA_E2E.md` correspondía a los datos anteriores a T-02/T-34/T-36).

---

### P0 · F-06 — Sala IA: rechazar la recomendación · **PASA**

| Paso | Esperado | Obtenido | Resultado |
|---|---|---|---|
| 1–2. Reiniciar Uvicorn, abrir `/sala?lote=fresa-D3-E3-r007`, verificar ayuda y pulsar **Rechazar** | `POST /api/decision` → 200; aplica acción contraria (`desviar` a Pamplona), termina `rescatado` (`≈ 69,0 %`), 0 errores | HTTP `200`, ayuda `"Bucaramanga exige Q ≥ 70 %. Pamplona acepta Q ≥ 50 % y paga el 70 % del precio inicial. Rechazar aplica la acción alternativa."`, mensaje `"Decisión registrada · Desviar a Pamplona · operador"`, `estado="rescatado"`, `valor=69,04 %`, `consoleErrors=0` | **PASA** |

*Cobertura (no fallo):* la interfaz solo implementa la semántica `"contraria"`; `"statu_quo"` no se puede elegir desde la UI.

---

### P0 · F-07 — Sala IA: escalamiento al supervisor · **PASA**

| Paso | Esperado | Obtenido | Resultado |
|---|---|---|---|
| 1–2. Escalamiento automático tras 2 h simuladas (120 s reales) sin responder | Contador llega a 0 y envía `POST /api/decision` **exactamente una vez** con `actor="supervisor"`, `escalado=true`, `motivo_escalamiento="sin_respuesta_2h"` y acción recomendada | Inicio `"Se escala en 2 h 0 min simulados"` → fin `"Decisión registrada · Continuar a Bucaramanga · supervisor"`, `enviosPOST=1`, payload `{actor:"supervisor", escalado:true, motivo:"sin_respuesta_2h", accion:"continuar"}` | **PASA** |
| 3. Escalamiento por cercanía (`< 10 km` de Pamplona) y por `segundo_rechazo` (T-03) | `< 10 km` muestra rol `Supervisor` y `"A 5,0 km de Pamplona"`; `segundo_rechazo` escala al supervisor y aparece en Seguimiento | `< 10 km` (`inicio_disrupcion_h=2,5`): `rol="Supervisor"`, `"Escalado al supervisor · A 5,0 km de Pamplona"`; `segundo_rechazo` (`q0=0,80, inicio=0,5, duracion=72, tf=200, tau_h=0,5, confianza=0`): `motivo_escalamiento="segundo_rechazo"`, Seguimiento muestra `"Continuar a Bucaramanga operador · 1 h · Retardo 0,5 h · Desviar a Pamplona supervisor · 2 h · Retardo 0,5 h · Escalado"` | **PASA** |

*Cobertura documentada (T-39 en backlog):* en `< 10 km` de Pamplona la Sala muestra el rol `Supervisor` y el aviso de escalamiento, pero no auto-envía sin clic o vencimiento del temporizador.

---

### P0 · F-01 — Carga inicial y navegación entre vistas (con API) · **PASA**

| Paso | Esperado | Obtenido | Resultado |
|---|---|---|---|
| 1–2. Carga inicial (`/`), `r007`, `"Simulador en vivo"`, `X-Contract-Version: 1.4.0` y consola limpia | Carga `fresa-D3-E3-r007` (`87,5 %`), `"Simulador en vivo"`, cabecera `1.4.0`, `/favicon.svg` HTTP `200`, `0` errores de consola | `fuente="Simulador en vivo"`, enlace `/seguimiento/fresa-D3-E3-r007`, KPI `Valor recuperado 87,5 %`, 3 respuestas API con `1.4.0`, `/favicon.svg` HTTP `200`, `consoleErrors=0` | **PASA** |
| 3–5. Navegación por las 5 vistas, Atrás/Adelante y F5 en rutas profundas | Todas las vistas, historial y recargas directas (HTTP `200`) operan con `0` errores de consola | Las 5 vistas OK; historial `/sala → /experimentos → /sala`; F5 HTTP `200` en `/seguimiento/fresa-D3-E3-r007`, `/experimentos` y `/modelo`; `consoleErrors=0`, `pageErrors=0` | **PASA** |

---

### P0 · F-02 — Configurar y ejecutar una simulación nueva (Panel) · **PASA**

| Paso | Esperado | Obtenido | Resultado |
|---|---|---|---|
| 1–3. Simular `pollo/D2/E2` (`semilla=42, r=3` → `-s42`; canónica `semilla=45, r=3`) y `lechuga/D4/E3` (`semilla=45, r=3`) | Avisos correctos, `< 7 s`, KPIs en `[0, 100]`, gráfica y mapa actualizados, `0` errores | `s42`: `"Corrida pollo-D2-E2-r003-s42 disponible."` (`156 ms`); `s45`: `"Corrida pollo-D2-E2-r003 disponible."` (`138 ms`); `lechuga`: `"Corrida lechuga-D4-E3-r003 disponible."` (`140 ms`); `consoleErrors=0` | **PASA** |

---

### P0 · F-04 — Seguimiento de `fresa-D3-E3-r007` (semilla 49) · **PASA**

| Paso | Esperado | Obtenido | Resultado |
|---|---|---|---|
| 1–6. Capacidad (`c=0`), play/pausa, mapa (zoom/pan/centrado), pestañas + telemetría y búsqueda `fresa-D3-E2-r000` | `semilla=49`, `c=0` en ventana D3, play avanza y pausa detiene, mapa responde y recentra, `len(telemetría) === len(serie)`, eventos cronológicos, E2 regresa a km 80 | `semilla=49`, incidente `"Bloqueo vial · c = 0"`, play `0,0 → 2,7 h` / pausa `2,7 == 2,7 h`, mapa `(417,275) → zoom (578,406) → centro (417,275)`, telemetría `323 === 323` (`desviolab/lote/telemetria`), `chrono=true`, E2 `estado="rescatado"`, `kmFin=80,0 km`, `consoleErrors=0` | **PASA** |

---

### P0 · F-10 — Modo estático (sin backend) · **PASA**

| Paso | Esperado | Obtenido | Resultado |
|---|---|---|---|
| 1–4. Uvicorn detenido en `vite preview`: etiqueta `"Datos exportados"`, vistas de lectura, simular réplica 5 y Sala IA | Etiqueta `"Datos exportados"`, lecturas OK, aviso al simular réplica 5 y bloqueo con aviso en Sala IA | Panel `"Datos exportados"` (`Valor recuperado 87,5 %`), Seguimiento + Telemetría `desviolab/lote/telemetria`, Experimentos `"Datos exportados"`, Modelo 15 bloques KaTeX; simular réplica 5 → `"Conecta el simulador para ejecutar esta configuración. Puedes abrir las corridas exportadas desde el Panel."`; Sala IA → `0` botones y `"Conecta el simulador para registrar una decisión."` | **PASA** |

---

### P1 · F-08 — Experimentos (4 productos, D3 fresa y `p = null` con motivo) · **PASA**

| Paso | Esperado | Obtenido | Resultado |
|---|---|---|---|
| 1–3. 4 productos (`n=30`, `p ∈ [0,1]`, 40 viajes `C ∈ [0,1]`), D3 fresa (`E1 84,3 %`, `E2 68,9 %`, `E3 81,9 %`) y contraste con `factorial_celdas.csv` | 4 productos desde API válidos, cifras exactas de D3 fresa y contraste exacto contra `docs/04_resultados_articulo/datos/factorial_celdas.csv` | D3 fresa en UI: **E1 `84,3 %`**, **E2 `68,9 %`**, **E3 `81,9 %`**; contraste CSV en 5 celdas (`fresa/D3/E1–E3`, `res/D3/E3`, `pollo/D4/E1`): `Δmax = 0,0000`; 4 productos con `n=30`, `p` válidos y 40 viajes `C ∈ [0,1]`; `consoleErrors=0` | **PASA** |
| 4. **T-10:** Verificar renderizado de `p = null` como `—` con `motivo_sin_p` | Friedman y Wilcoxon-Holm con `p = null` muestran `p —` y atributo `title` con el motivo | Interceptando `/api/experimentos/fresa` con `p = null`: Friedman muestra `"χ² 0,0 · p —"` con `title="datos insuficientes para Friedman"`, par muestra `"p — · r 0,00"` con `title="varianza nula en el par"` | **PASA** |

---

### P1 · F-09 — Modelo · **PASA**

| Paso | Esperado | Obtenido | Resultado |
|---|---|---|---|
| 1–2. Ecuaciones KaTeX, figuras ampliables, tabla §4 y registro de solicitudes externas | `0` `.katex-error`, 2 figuras con `alt` ampliables, tabla exacta contra `CLAUDE.md` §4, `0` errores consola | 15 bloques KaTeX (`err=0`), 2 figuras cargadas con `alt` y diálogo modal OK, tabla exacta (`Fresa 36,7 / 0,00400`, `Lechuga 59,5 / 0,00139`, `Res 87,9 / 0,00325`, `Pollo 81,7 / 0,00499`), `consoleErrors=0` | **PASA** |

*Solicitudes externas registradas (SEG-04):* `https://fonts.googleapis.com`, `https://fonts.gstatic.com`.

---

### P1 · F-11 — Integridad de identificadores (`run_id` con sufijos `-s`/`-x`) · **PASA**

| Paso | Esperado | Obtenido | Resultado |
|---|---|---|---|
| 1–2. Simular `r007` con semillas `42`, `999` y sobrescritura `q0=0,80`; abrir en Seguimiento y verificar `r007` canónica | IDs distintos con sufijos `-s`/`-x`; cada ruta abre su corrida; `fresa-D3-E3-r007` mantiene `semilla=49, q0=null` | IDs generados: `fresa-D3-E3-r007-s42`, `fresa-D3-E3-r007-s999`, `fresa-D3-E3-r007-xedf0391c`, `fresa-D3-E3-r007-s999-xedf0391c`; todos abiertos correctamente en Seguimiento; `r007` canónica intacta (`semilla=49, q0=null`) | **PASA** |

---

### P1 · F-12 — Errores del backend (`404`, `409`, `422` y `500`) · **PASA**

| Paso | Esperado | Obtenido | Resultado |
|---|---|---|---|
| 1. Error `404` (`/api/corridas/no-existe` y `/seguimiento/no-existe`) | API responde HTTP `404` `{"error":"No existe el recurso no-existe"}`; UI muestra ese mensaje con `0` fallback a `/data/` | API HTTP `404`; UI `"Error al cargar los datos · No existe el recurso no-existe · Reintentar"`, `fallback=0` | **PASA** |
| 2. Error `409` (`ColisionRunId` en API y UI) | API responde HTTP `409` + `X-Contract-Version: 1.4.0` sin pisar la corrida; UI muestra el error sin fallback | `TestClient` API: `409 1.4.0 True`; UI muestra aviso `.aviso-error` con `"Otra configuración ya ocupa el identificador ... (colisión del sufijo -x..."`, `fallback=0` | **PASA** |
| 3. Error `422` (`replica=10000` desde Panel → API) | API responde `422` y la UI muestra mensaje legible sin romper la vista | Aviso `.aviso-error`: `"replica no puede superar 9999"` | **PASA** |
| 4. Error `500` del simulador (JSON válido y JSON truncado con `X-Contract-Version: 1.4.0`) | Ambos se muestran como error, sin cargar `/data/*.json` ni mostrar `"Datos exportados"` | `500` JSON válido: `"Error interno del simulador"` (`exportado=false`); `500` JSON truncado (`'{"error": "Error inter'`): `"Solicitud fallida (HTTP 500)."` (`exportado=false`); `fallbackData=0` | **PASA** |

---

### P2 · F-03 — Validación de entradas (Panel → API) · **PASA**

| Paso | Esperado | Obtenido | Resultado |
|---|---|---|---|
| 1–2. Payloads inválidos (`tf_h:0`, `dt_h:-1`, `q0:1.5`, `producto:"mango"`, extra `foo:1`, `usar_llm:true`) y validación del formulario | Todos los payloads → HTTP `422` con `{"error": "..."}`; formulario bloquea réplica `< 0` y semilla vacía/no numérica | 6/6 devolvieron HTTP `422` con `error`; en formulario `replica=-1` `validity.valid=false`, semilla vacía `validity.valid=false` | **PASA** |

---

### P2 · F-13 — Accesibilidad, responsive (`320–1440 px`), temas y contrato `1.4.0` · **PASA**

| Paso | Esperado | Obtenido | Resultado |
|---|---|---|---|
| 1. Navegación solo con teclado (`Tab`, `Shift+Tab`, `Enter`, `Esc` en diálogos, `#contenido`, flechas en `tablist`, foco visible) | Primer `Tab` enfoca `"Saltar al contenido"` (`#contenido`), `Tab`/`Shift+Tab` navegan, `Esc` cierra diálogos, flechas cambian pestaña en Seguimiento, `:focus-visible` visible | Salto `#contenido` → enfoca `main#contenido` tras `Enter`; `Tab`→`Seguimiento` / `Shift+Tab`→`Panel`; diálogo `Buscar corridas` abre y cierra con `Esc`; `ArrowRight` en `tablist` activa `tab-1` (`Telemetría`, `aria-selected="true"`); `:focus-visible` aplicado (`2px solid`, `outline-offset: 3px`, `matchesFocusVisible=true`) | **PASA** |
| 2. Auditoría estructural y contraste WCAG 2.1 AA en las 5 vistas (claro y oscuro) | Todas las `<img>` con `alt`, botones/enlaces con nombre accesible, inputs etiquetados, 1 `<h1>` por vista, contraste ≥ 4,5:1 normal / ≥ 3,0:1 grande | `0` imágenes sin `alt`, `0` botones/enlaces sin nombre, `0` inputs sin label, `0` SVGs `role="img"` sin `aria-label`, `h1 = 1` en todas las vistas; contraste WCAG AA aprobado en las 5 vistas en ambos temas (incluida la banda `.seguimiento-banda::before` con `14,89–16,66:1` en título/botones y `10,76–12,04:1` en subtítulo) | **PASA** |
| 3. Responsive en `1440`, `1024`, `768`, `390` y `320` px + F-05 en `390` y `320` px | Sin desplazamiento horizontal (`scrollWidth <= innerWidth`) en ninguno de los 5 anchos; Sala IA operable en `390` y `320` px | **`0` overflows horizontales** en las 25 combinaciones (5 anchos × 5 vistas); Sala IA aceptó recomendaciones en `390 px` y `320 px` sin overflow | **PASA** |
| 4. Temas (claro, oscuro, sistema), `localStorage`, `localStorage` bloqueado y paridad de contrato `1.4.0` | Sigue `prefers-color-scheme`; toggle persiste en `desviolab-tema` tras F5; con `localStorage` bloqueado sigue operando; contrato `1.4.0` coherente | Sistema: `dark→dark`, `light→light`; toggle persiste (`dark` tras F5); con `localStorage` lanzando `SecurityError`, la app carga y alterna tema en memoria (`pageErrors=0`); contrato `1.4.0` en API `/api/salud`, `web/public/data/indice.json` y `web/frontend/src/types/contracts.ts` | **PASA** |

---

### P2 · F-14 — Compatibilidad de contrato · **PASA**

| Paso | Esperado | Obtenido | Resultado |
|---|---|---|---|
| 1. Interceptar `/api/parametros` con `X-Contract-Version: 2.0.0` (incompatible) y `1.99.0` (compatible) | `2.0.0` muestra `"Contrato 2.0.0 incompatible con esta versión (1.4.0)."` sin tabla ni fallback; `1.99.0` renderiza las 4 filas | `2.0.0`: aviso visible, `filas=0`, `fallbackData=0`; `1.99.0`: `filas=4` renderizadas correctamente | **PASA** |

---

## 4. Revisión de accesibilidad (resumen F-13)

| Aspecto | Verificación ejecutada | Resultado |
|---|---|---|
| **Navegación por teclado** | `Tab`, `Shift+Tab`, `Enter` en `"Saltar al contenido"` (`#contenido`), `Esc` en `<dialog>` (`Buscar corridas`), `ArrowRight` en `role="tablist"` de Seguimiento (`tab-0` → `tab-1` `Telemetría`) | **PASA** — orden lógico, foco movido a `#contenido`, cierre con `Esc` y cambio de pestaña por flechas |
| **Foco visible** | Regla CSS global `:focus-visible { outline: 2px solid var(--brand); outline-offset: 3px; }` verificada en stylesheet y vía `getComputedStyle` tras `Tab` real (`matches(':focus-visible') === true`, `2px solid`) | **PASA** — foco visible de alto contraste en ambos temas |
| **Textos alternativos y nombres accesibles** | Barrido DOM en las 5 vistas (claro y oscuro): `img[alt]`, `button`/`a` con nombre accesible, `input`/`select`/`textarea` con `<label>` o `aria-label`, `svg[role="img"]` con `aria-label`, unicidad de `<h1>` | **PASA** — `0` incumplimientos en las 5 vistas × 2 temas |
| **Contraste WCAG 2.1 AA** | Cálculo de luminancia relativa WCAG en elementos de texto visibles en las 5 vistas (claro y oscuro), más verificación explícita sobre el gradiente `::before` de `.seguimiento-banda` (`#0b1a4a`→`#11225d`: título `14,89–16,66:1`, subtítulo `10,76–12,04:1`, botón `14,89–16,66:1`) | **PASA** — `0` infracciones AA en ambos temas |
| **Responsive (`320–1440 px`)** | `scrollWidth <= innerWidth + 1` en las 5 vistas a `1440`, `1024`, `768`, `390` y `320` px, y ejecución completa de F-05 (aceptar en Sala IA) a `390` y `320` px | **PASA** — `0` desplazamientos horizontales en las 25 combinaciones y móvil funcional |
| **Temas y `localStorage`** | Emulación de `prefers-color-scheme` (`dark`/`light`), persistencia en `desviolab-tema` tras recarga y prueba en pestaña aislada con `window.localStorage` lanzando `SecurityError` | **PASA** — persiste normalmente y degrada a memoria sin errores cuando `localStorage` está bloqueado |

---

## 5. Evidencia y notas de consistencia

- **Consola limpia:** `0` errores de consola y `0` `pageerror` en todo flujo sin inyección deliberada de errores HTTP (`F-01`, `F-02`, `F-04`, `F-05` flujo normal y multiciclo, `F-06`, `F-07`, `F-08`, `F-09`, `F-11`, `F-13`).
- **Actualización de valores de referencia tras T-36:** `fresa-D3-E3-r007` (semilla 49, cinética muestreada) reporta `87,46 %` (`87,5 %` en Panel), idéntico a `web/public/data/corridas/fresa-D3-E3-r007.json`; en Experimentos, D3 de fresa reporta `E1 84,3 %`, `E2 68,9 %` y `E3 81,9 %`, idéntico a `web/public/data/experimentos/fresa.json` y `docs/04_resultados_articulo/datos/factorial_celdas.csv` (`Δ = 0,0000`).
- **Observaciones de cobertura ya conocidas (no fallos):**
  1. **F-06:** la UI solo ofrece semántica `"contraria"` al rechazar (`"statu_quo"` solo por Python).
  2. **F-07:** el escalamiento por `< 10 km` de Pamplona muestra rol `Supervisor` y aviso en pantalla pero no auto-envía (registrado en el backlog como T-39).
  3. **F-09:** se confirman solicitudes externas a Google Fonts (`fonts.googleapis.com`, `fonts.gstatic.com`, hallazgo SEG-04 / T-24).

---

## 6. Líneas propuestas para `docs/TABLERO.md` §5 (*Solicitudes entre agentes*)

**Ninguna línea nueva de fallo.** Los 14 flujos (`F-01` a `F-14`) pasaron en verde sobre `main` (`64fb919`) con los datos regenerados de T-36 (`usar_llm = false`, `CONTRACT_VERSION 1.4.0`). No se editó `docs/TABLERO.md` ni se realizaron commits.
