# DISENO_UI.md — Sistema de diseño del sitio de simulación DesvioLab

> **APROBADO Y CONGELADO DEFINITIVAMENTE (`DL-16R`, 2026-12-10, ADR-07).** Por decisión expresa del
> propietario, el diseño visual original restaurado en `v1.0.0-rc.4` (commit `da06e4a`, etiqueta local
> `baseline/visual-dl16r-da06e4a`, descrito en §0–§9 y §R.0) queda **definitivamente congelado**. Ningún
> agente tiene autorización para realizar un nuevo rediseño, cambiar paleta, tipografía, fondos, tarjetas,
> navegación o lenguaje visual. Solo se permiten cambios mínimos funcionales o geométricos indispensables
> verificados frente a la línea base visual de 70 combinaciones.

> **Vigente desde rc.4 (2026-12-09): el sistema original (§0–§9).** Por decisión expresa del propietario, la web volvió
> al diseño anterior al rediseño DL-16 (referencia visual: commit `59aa375`; capturas en
> `web/frontend/e2e/reportes/capturas_rediseno/antes/`). El rediseño «Kilómetro» (§R.H, al final) queda como historial y
> no es la interfaz vigente. Todas las mejoras funcionales, de seguridad, de accesibilidad y científicas posteriores se
> conservan (§R.0).

## R.0bis Correcciones funcionales sobre la base congelada (`AG-DEV-02`, 2026-12-10)

Conservando 100 % la identidad estética de `DL-16R` (0 cambios en `src/styles/` ni fuentes):
- **Mapa (`MapaCorredor.tsx`, `AG-H018`):** se ajustó la coordenada de anclaje del distintivo de incidente
  (`km 91` → `km 118`), eliminando el solapamiento con la etiqueta `Pamplona km 80` sin rozar `Bucaramanga
  km 200` (`0 px²` de intersección verificados por CDP en `390, 768, 1024, 1440, 1920 px`).
- **Panel (`Panel.tsx`, `AG-H018`):** codificación `encodeURIComponent(corrida.run_id)` en enlace `Seguir lote`.
- **Sala IA y navegación (`App.tsx`, `Sala.tsx`, `datos.ts`, `AG-H004`, `AG-H005`, `AG-H006`, `AG-H012`):**
  ocultado de `Rechazar` en escalamiento por cercanía `< 10 km`, deshabilitado temporal de `Ver seguimiento` y
  filtrado de eventos futuros en campana mientras existe ciclo pendiente, reintento único transparente ante
  HTTP 401 en `simular()`, y resincronización de `decisionesInteractivas` al ciclo 0 tras renovación por 401.

## R.0 Restauración visual (rc.4)

- **Qué se restauró:** hojas de estilo de `src/styles/` (tokens, app, panel, seguimiento, experimentos, sala y modelo) tal
  como estaban en `59aa375`, y la presentación de las vistas y componentes (textos con «·», barras con IC y dona en
  Experimentos, saludo de la Sala, etc.). Se retiró `components/Kilometraje.tsx`, que solo existía en el rediseño.
- **Qué se conservó del trabajo posterior:** sesiones emitidas por el servidor y su renovación o expiración en la Sala,
  autoridad temporal del servidor, prevención del doble envío, validación de los JSON en tiempo de ejecución, catálogo
  generado (`catalogo.generado.ts`), medida del mapa al montarse (`useLayoutEffect` de `MapaCorredor.tsx`) y fuentes
  servidas por el propio sitio (S-19).
- **Tipografía:** la original (Urbanist, Inter y JetBrains Mono), ahora local en `src/assets/fuentes/` (OFL 1.1, origen e
  integridad en su `LEEME.md`), sin Google Fonts.
- **Ajuste mínimo de contraste:** en el tema claro, `--text-muted` (`#565e73` → `#555d72`), `--e1` (`#8a90a6` → `#878ca2`),
  `--e2r` (`#d97706` → `#d47406`), `--e3` (`#2bb5c9` → `#259aab`) y `--route-divert` (`#1fa64a` → `#1ea148`), para
  cumplir 4,5:1 (texto) y 3:1 (marcas) sobre el degradado y las superficies translúcidas (`styles/tokens.test.ts`).
- **Modelo:** el diagrama de bloques muestra solo su título y la figura (sin texto y sin el título interno del PNG que
  citaba `CLAUDE.md`). Una nota bajo las figuras distingue lo que ejecuta el simulador de lo ilustrativo.
- **Verificación:** `scripts/web/capturas_cdp.mjs` en 320, 360, 390, 768, 1024, 1440 y 1920 px y en los dos temas
  (`web/frontend/e2e/reportes/capturas_restauracion/`), sin desbordamiento horizontal; comparaciones lado a lado en
  `capturas_restauracion/comparaciones/`.
- **Limitación conocida:** en Experimentos las estrategias se distinguen por color, orden fijo y leyenda (y por su
  `aria-label`), no por forma, como en el diseño original; las formas por estrategia eran del rediseño.

## Sistema vigente: diseño original (T-37 a T-61, restaurado en rc.4)

> Para: **Claude Code**, que implementa `web/` desde T-37 (antes, Codex CLI). Fuente visual: `docs/gestion/referencias_ui/Referencia1.png` … `Referencia4.png`.
> Los datos que se muestran salen **solo** de `sim_core/contracts.py` (ver `docs/gestion/TABLERO.md`). Las ecuaciones y umbrales, de `CLAUDE.md`.
> Los valores hex son **estimados por muestreo visual** de las capturas; respétalos como tokens, no los repitas sueltos en el CSS.

---

## 0. Qué toma el sitio de cada referencia

| Ref. | Qué es | Qué adoptamos | Qué NO adoptamos |
|---|---|---|---|
| **1 — "Routey"** (tablero logístico oscuro) | Tema oscuro casi negro, acento lima + violeta, columna izquierda de KPIs 2×2, mapa grande con marcadores circulares, tabla de pedidos con chips de filtro, nav en píldoras | **Tema oscuro**, layout de la vista *Panel*, KPI tiles, barra segmentada de estado, gráfica de línea con área + línea punteada de referencia, tabla con chips, marcadores de mapa | Tarjeta promocional "Premium" (se reemplaza por tarjeta de *Escenario activo*) |
| **2 — "Shipment Tracking"** | Banda superior azul marino, tarjetas blancas, lista de envíos con origen→destino, pestañas, línea de tiempo con incidentes rojos, ruta en mapa coloreada por tramos | Vista *Seguimiento de lote*: tarjeta de lote con timeline origen/destino, pestañas, **barra de tiempo de c(t)**, ruta coloreada (azul normal / rojo disrupción / verde desvío), tríada de KPIs con delta coloreado, filtros en chips con contador | Avatar/foto de usuario real, facturas |
| **3 — "Nowius"** (glassmorphism claro) | Fondo degradado pastel, tarjetas translúcidas con blur, sidebar vertical, barras redondeadas tipo píldora con una barra destacada, dona con puntaje central, listas con barras de progreso finas | **Tema claro**, sidebar, vista *Experimentos*: barras píldora, dona con **IR** en el centro, listas de producto con barras de progreso, KPI con mini-barra | Banderas de países |
| **4 — "Treasure AI Studio"** | Asistente IA: saludo grande centrado, caja de prompt con adjuntos, sugerencias en chips, conversación + panel de reporte oscuro con KPIs | Vista *Sala de decisión (Humano–IA)*: chat con el agente, tarjeta de recomendación, botones Aceptar/Rechazar/Más info, panel de reporte con KPIs | Subida de archivos genérica |

**Decisión de sistema:** un solo sistema con **dos temas**. Claro = lenguaje de Ref 3 (vidrio pastel) con la estructura de Ref 2. Oscuro = Ref 1. Ref 4 define el patrón conversacional en ambos temas.

---

## 1. Tokens de color

Definir en `web/frontend/src/styles/tokens.css` como variables CSS en `:root` (claro) y `[data-theme="dark"]` (oscuro). Respetar `prefers-color-scheme` si el usuario no eligió tema.

### 1.1 Neutros y superficies

| Token | Claro (Ref 3 / Ref 2) | Oscuro (Ref 1) | Uso |
|---|---|---|---|
| `--bg` | `linear-gradient(160deg, #DCEEF2 0%, #E6E4F6 55%, #D9D3F3 100%)` | `#0B0B0C` | Fondo de página |
| `--bg-grid` | líneas `rgba(255,255,255,.35)` cada 48 px | — | Cuadrícula sutil de fondo (Ref 3) |
| `--surface` | `rgba(255,255,255,.62)` + `backdrop-filter: blur(18px)` | `#1C1C1E` | Tarjetas |
| `--surface-2` | `rgba(255,255,255,.85)` | `#262628` | Tarjeta elevada, inputs, filas hover |
| `--surface-inverse` | `#FFFFFF` | `#FFFFFF` | Tile KPI destacado (Ref 1 "Average Delivery Time"), píldora activa |
| `--header-band` | `#0B1A4A` (Ref 2) | `#0B0B0C` | Banda superior de la vista Seguimiento |
| `--border` | `rgba(255,255,255,.7)` (borde vidrio) | `#2C2C2E` | Bordes de tarjeta |
| `--divider` | `#E4E7EF` | `#2A2A2C` | Separadores de tabla |
| `--text` | `#1E2230` | `#F5F5F7` | Texto principal |
| `--text-muted` | `#6B7186` | `#9A9AA0` | Etiquetas, ejes, subtítulos |
| `--text-on-band` | `#FFFFFF` | `#FFFFFF` | Texto sobre banda marina |
| `--map-bg` | `#E8ECE3` | `#242827` | Fondo del mapa esquemático local (sin teselas; ver §8). Lo completan `--map-land`, `--map-water`, `--map-road` (vías; `#C9B458` en oscuro, como Ref 1) y `--map-border` |

### 1.2 Acentos de marca

| Token | Claro | Oscuro | Origen |
|---|---|---|---|
| `--brand` | `#3B5BDB` | `#C6F432` (lima) | Ref 2 botón "Add shipping" / Ref 1 lima |
| `--brand-2` | `#9AA6EE` (periwinkle) | `#7B3FF2` (violeta) | Ref 3 barra destacada / Ref 1 violeta |
| `--brand-soft` | `#CBD3FA` | `#CFC4F5` (lavanda) | Fondo de chips activos, barra "Delayed" Ref 1 |
| `--on-brand` | `#FFFFFF` | `#0B0B0C` | Texto sobre `--brand` (en oscuro, texto negro sobre lima) |

### 1.3 Colores semánticos del dominio (iguales en significado en ambos temas)

| Token | Claro | Oscuro | Significado en DesvioLab |
|---|---|---|---|
| `--route-normal` | `#2F5BEA` | `#5B8CFF` | Tramo en operación normal (c = 1) — azul Ref 2 |
| `--route-disrupted` | `#D7262E` | `#FF5A5F` | Tramo con disrupción (c < 1) / alerta — rojo "Traffic congestion" Ref 2 |
| `--route-divert` | `#1FA64A` | `#C6F432` | Desvío a Pamplona / producto rescatado — verde Ref 2 / lima Ref 1 |
| `--cold-fail` | `#F08C2E` | `#FFB25B` | Falla de cadena de frío (D4), temperatura > 4 °C |
| `--ok` | `#1FA64A` | `#9BE15D` | Delta positivo (↑ verde Ref 2/3) |
| `--bad` | `#D7262E` | `#FF5A5F` | Delta negativo (↓ rojo) |
| `--threshold` | `#6B7186` dashed | `#9A9AA0` dashed | Líneas de umbral Q_d, Q_min,E, Q_min,D |

### 1.4 Paletas categóricas fijas (no cambiar el mapeo entre vistas)

**Estrategias** (series principales; aparecen en casi todas las gráficas):

| Estrategia | Claro | Oscuro | Marca extra (accesibilidad) |
|---|---|---|---|
| E1 Rígida | `#8A90A6` (gris pizarra) | `#8E8E93` | línea punteada `4 4` |
| E2 Reglas (I4.0) | `#7B6CF0` (violeta) | `#7B3FF2` | línea discontinua `8 3` |
| E3 Humano–IA (I5.0) | `#2BB5C9` (cian Ref 3) | `#C6F432` (lima) | línea sólida, 2,5 px |

**Destino del inventario** (barra segmentada tipo "Status Overview" de Ref 1 y dona de Ref 3):

| Estado | Claro | Oscuro |
|---|---|---|
| En tránsito `I` | `#9AA6EE` | `#7B3FF2` |
| Entregado `E` (Bucaramanga) | `#2BB5C9` | `#5B8CFF` |
| Rescatado `R` (Pamplona) | `#F4E27A` (amarillo Ref 3) | `#C6F432` |
| Perdido `W` | `#E7A0A8` | `#FF5A5F` |

**Productos:** fresa `#E5484D` · lechuga `#46A758` · res `#8E4EC6` · pollo `#F5A524` (iconos + chips; nunca como color de serie si ya se colorea por estrategia).

**Escenarios** (chips/encabezados de matriz, intensidad creciente): D0 `#9AA6EE` · D1 `#F4E27A` · D2 `#F5A524` · D3 `#D7262E` · D4 `#F08C2E` (con icono de termómetro para distinguirlo de D2).

Contraste: todo texto ≥ 4,5:1 sobre su superficie; en el tema claro con vidrio, si el fondo detrás reduce el contraste, subir `--surface` a `.80`.

---

## 2. Tipografía

| Rol | Familia (local, `src/assets/fuentes/`) | Peso | Tamaño / interlínea | Referencia |
|---|---|---|---|---|
| Display / saludo | **Urbanist** | 600 | 40/48 px | Ref 4 "Good Afternoon", Ref 2 "Shipment Tracking" |
| Título de vista (h1) | Urbanist | 600 | 28/36 | Ref 2 |
| Título de tarjeta (h2) | Urbanist | 500 | 18/26 | Ref 1 "Status Overview", Ref 3 "Revenue Over Time" |
| Valor KPI | Urbanist | 500 (600 en tile destacado) | 32/38, `font-variant-numeric: tabular-nums` | Ref 1 "42 min", Ref 2 "400 miles" |
| Unidad del KPI | Urbanist | 400 | 16 px, `--text-muted`, en línea con el valor | Ref 2 "miles", "lbs" |
| Cuerpo / tabla | **Inter** | 400 / 500 | 14/20 | Ref 2 y Ref 4 |
| Etiqueta / eje / caption | Inter | 400 | 12/16, `--text-muted` | ejes de Ref 3 |
| Delta | Inter | 500 | 11–12 px, con flecha ↑/↓ | Ref 1 "+3% vs last month", Ref 2 |
| Código / JSON / IDs | **JetBrains Mono** | 400 | 12–13 px | IDs de lote `#LOTE-0007`, JSON del agente |

Números siempre con formato `es-CO`: separador decimal coma, miles con punto (`toLocaleString('es-CO')`). Porcentajes con 1 decimal (`84,3 %`, espacio fino antes de %).

---

## 3. Espaciado, radios, sombras, movimiento

| Token | Valor | Nota |
|---|---|---|
| Escala de espacio | 4 · 8 · 12 · 16 · 20 · 24 · 32 · 48 | gap entre tarjetas: 16 px (Ref 1) / 20 px (Ref 3) |
| `--radius-card` | 20 px | Ref 1 y Ref 3 |
| `--radius-shell` | 32 px | contenedor de la app en Ref 3 (marco exterior) |
| `--radius-pill` | 999 px | nav, chips, barras de gráfica |
| `--radius-input` | 12 px | búsqueda, selects |
| Padding de tarjeta | 20 px (24 px en ≥ 1280) | |
| `--shadow-card` claro | `0 8px 24px rgba(40,50,90,.08)` + borde `--border` 1 px | vidrio Ref 3 |
| `--shadow-card` oscuro | ninguna; diferenciación por `--surface` | Ref 1 |
| Movimiento | 150–200 ms `ease-out`; camión en el mapa interpola posición | respetar `prefers-reduced-motion` |

---

## 4. Estructura de la app (shell)

```
┌──────────────────────────────────────────────────────────────────────────┐
│ [logo] DesvioLab   (Panel)(Seguimiento)(Experimentos)(Sala IA)(Modelo)  🔍 🔔 ◐ │  ← topbar (Ref 1)
├──────────┬───────────────────────────────────────────────────────────────┤
│ Sidebar  │  contenido de la vista                                         │
│ (Ref 3)  │                                                                │
│ Producto │                                                                │
│ Escenario│                                                                │
│ Estrateg.│                                                                │
│ Semilla  │                                                                │
│ [Simular]│                                                                │
│ ⚙ Ajustes│                                                                │
└──────────┴───────────────────────────────────────────────────────────────┘
```

- **Topbar** (altura 64): logo circular blanco con icono de ruta (Ref 1: círculo blanco + glifo negro), nombre "DesvioLab" en Urbanist 20/600. Navegación central en **píldoras**: activa = fondo `--surface-inverse`, texto negro (Ref 1 "Dashboard"); inactivas = texto `--text` sin fondo. Derecha: botones circulares 40 px (buscar, notificaciones con punto rojo si hay alerta activa, conmutador de tema). Sin avatar fotográfico: usar iniciales del rol ("OP" operador / "SV" supervisor).
- **Sidebar** (ancho 232, Ref 3): ítem activo con fondo `--surface-2`, borde `--brand-2` 1,5 px, radio 14 (Ref 3 "Overview"). Contiene el **panel de configuración de la corrida**: selector de producto (chips con icono), escenario D0–D4 (lista con chip de color), estrategia E1–E3 (segmented control), semilla y réplica, botón primario **Simular** (`--brand`, texto `--on-brand`, píldora). Abajo: Ajustes, Acerca del modelo.
- **Responsive:** ≥ 1280 = 12 columnas; 768–1279 = sidebar colapsa a íconos (72 px); < 768 = sidebar en drawer, KPIs en 2 columnas, mapa 320 px de alto, tabla → tarjetas apiladas. Gutter lateral 16 px en móvil, sin scroll horizontal.

---

## 5. Vistas

### 5.1 Panel (Ref 1) — `/`

```
┌────────────┬────────────┬──────────────────────────────────────────────┐
│ VALOR REC. │ DESPERDICIO│  [ Lote en ruta · Fresa · D3 ]          ⤢     │
│  84,2 %    │  0,0 %     │                                              │
│ (tile blanco)│ ↓ vs E1  │        MAPA corredor Cúcuta–Pamplona–Bga     │
├────────────┼────────────┤        ● camión  ◆ Pamplona  ■ Bucaramanga   │
│ IR         │ PÉRD. CAL. │        tramo rojo = disrupción               │
│  0,91      │  15,8 pp   │                                       [+][−] │
├────────────┴────────────┼──────────────────────────────────────────────┤
│ Estado del inventario ⋯ │ Corridas                [Todas][E1][E2][E3]  │
│ ███████▒▒▒▒▒▒████████   │ ID      Producto Escenario Estrategia  Estado│
│ ● Tránsito ● Entregado  │ #R-0007 Fresa    D3        E3     ● Rescatado │
│ ● Rescatado ● Perdido   │ ...                                          │
├─────────────────────────┤                                              │
│ Calidad Q(t)  [72 h ▾]  │                                              │
│  área+línea, Q_est      │                                              │
│  punteada, umbrales     │                                              │
├─────────────────────────┤                                              │
│ Escenario activo (card  │                                              │
│ violeta/brand) D3 …     │                                              │
└─────────────────────────┴──────────────────────────────────────────────┘
```

- **KPI tiles 2×2** (Ref 1): el primero (Valor recuperado, indicador principal) va **invertido** (`--surface-inverse`, texto negro). Etiqueta 14 px arriba, valor 32 px abajo, delta 11 px a la derecha del valor ("+12,4 pp vs E1", verde/rojo). Fuente: `ResultadoCorrida.indicadores`.
- **Estado del inventario** (Ref 1 "Status Overview"): barra horizontal de 12 px, segmentos redondeados con 4 px de separación, proporcionales a `I, E, R, W` en el instante del cursor de tiempo; leyenda con puntos de 8 px. Menú ⋯ circular.
- **Calidad Q(t)** (Ref 1 "Revenue Performance"): línea suave 2,5 px en color de la estrategia con **área degradada** (opacidad 35 % → 0 %); `Q_est(t)` como línea **punteada** gris (equivale a "Planned Revenue"); líneas horizontales de umbral `Q_d = 75 %`, `Q_min,E = 70 %`, `Q_min,D = 50 %` con etiqueta a la derecha. Marcador circular con halo en el instante de decisión; tooltip blanco con puntos de color (Ref 1 "Total Revenue: $104,500"). Selector tipo píldora "72 h ▾". Banda vertical sombreada en la ventana de disrupción (color del escenario, 12 % opacidad).
- **Tarjeta de escenario activo** (reemplaza "Routey Premium"): fondo `--brand-2` (oscuro: violeta sólido), icono circular blanco, título "D3 · Bloqueo vial total", descripción "c = 0 durante 36 h en Pamplona–Bucaramanga", botón píldora blanco "Cambiar →".
- **Mapa** (Ref 1): ocupa 2/3 del ancho, radio 20. Chip superior izquierdo blanco "Lote en ruta · Fresa · D3" (Ref 1 "Active deliveries: 112"). Marcadores: círculos de 32 px con icono de caja (Ref 1); camión = `--brand`, Pamplona = `--route-divert`, Bucaramanga = `--route-normal`, Cúcuta = gris. Botón expandir arriba a la derecha y zoom +/− apilados abajo a la derecha (círculos blancos).
- **Tabla Corridas** (Ref 1 "Orders"): chips de filtro a la derecha (activo blanco). Columnas: ID (mono), Producto, Escenario (chip color), Estrategia, Valor rec., Desperdicio, Estado (punto de color + texto: Entregado / Rescatado / Perdido / En tránsito). Filas 44 px, divisores `--divider`, hover `--surface-2`. Click → abre la corrida en *Seguimiento*.

### 5.2 Seguimiento de lote (Ref 2) — `/seguimiento/:runId`

- **Banda superior** `--header-band` (alto 260 px, el contenido la monta encima como en Ref 2): título "Seguimiento del lote" (h1, blanco), conmutador segmentado "Vista mapa | Vista lista" y botón primario "Nueva corrida". Debajo del topbar: buscador (ID, producto, escenario) y **filtros en chips con contador** (`Producto (4)`, `Escenario (5)`, `Estrategia (3)`) con badge circular `--brand`.
- **Columna izquierda (≈ 30 %)** — tarjeta de lote:
  - Cabecera: icono circular `--brand` con camión, "ID de lote" (12 muted) + `LOTE-0007` (mono 15/600), chip de estado ("En tránsito" azul claro / "Detenido" gris / "Desviado" verde / "Perdido" rojo), menú ⋮ y chevron.
  - Timeline vertical origen→destino (Ref 2): punto relleno = Cúcuta + hora de despacho; cuadrado = destino actual (Bucaramanga o **Pamplona** si δ = 1) + ETA.
  - **Pestañas** (segmented, Ref 2 "General / Tracking / Chat / Documents"): **General · Telemetría · Agente IA · Decisiones**.
  - *General*: mini gráfica "Temperatura y calidad" (línea negra fina con marcadores ◆ = T(t), línea azul suave = Q(t)), chip rojo flotante "Bloqueo vial" sobre el evento; debajo **barra de tiempo de capacidad c(t)**: franja de 16 px con segmentos azul (c = 1), rojo (c < 1, opacidad según c), verde (tras desvío); sobre ella una línea de hitos con rombos ◆ (verde = decisión aceptada, rojo = alerta). Eje inferior 0 h · 12 h · 24 h · … 72 h.
  - *Telemetría*: tabla de mensajes `MensajeTelemetria` (hora, X km, T °C, Q %, Q_est %), estilo log en mono.
  - *Agente IA*: últimas `RecomendacionAgente` en tarjetas (ver 5.4).
  - *Decisiones*: `RegistroDecision` en lista (actor, acción, retardo, si se escaló).
  - Pie de tarjeta (Ref 2 conductor): "Camión refrigerado · 1 000 kg · Fresa" con icono, km recorridos a la derecha.
- **Columna derecha (≈ 70 %)**:
  - **Tríada de KPIs** (Ref 2): icono en cuadrado de 28 px con fondo tenue del color (verde/rojo/azul), título 15/600, valor 32 px + unidad 16 muted, línea de delta 12 px con flecha:
    1. *Distancia* — `X` o `Y` recorrida + "km" ; delta "+N km por regreso a Pamplona" en rojo si aplica.
    2. *Calidad actual* — `Q` en % ; delta "↓ x pp desde el despacho".
    3. *Valor esperado* — `P(t)/P0` en % ; "→ Sin cambios" gris si estable.
  - **Mapa de ruta** (Ref 2): polilínea gruesa (5 px) coloreada por tramo: azul `--route-normal` en Cúcuta→Pamplona, **rojo** `--route-disrupted` en el tramo afectado con marcadores circulares rojos de incidente y etiqueta roja "Bloqueo vial · c = 0" (Ref 2 "Traffic congestion"), **verde** `--route-divert` para el trayecto de desvío/regreso; ruta pendiente punteada gris. Camión como flecha de navegación dentro de un halo azul translúcido (Ref 2). Etiqueta de ciudad en azul bold ("Pamplona").
  - Controles de reproducción bajo el mapa: ▶/⏸, velocidad (1×, 4×, 16×), deslizador de tiempo 0–72 h que sincroniza **todas** las gráficas y el camión.

### 5.3 Experimentos (Ref 3) — `/experimentos`

- Encabezado: "Resultados del experimento" + selector de rango tipo píldora (Ref 3 fecha) → aquí **selector de producto** y **réplicas (30)**; botón de búsqueda con chip "Preguntar a la IA" (Ref 3 "Use AI help") que abre la Sala IA con contexto.
- **Fila de 4 KPIs** (Ref 3): etiqueta 12, icono "?" con tooltip de definición (fórmula de `CLAUDE.md` §3.7), valor 22/600, delta pequeño, **mini-barra de progreso** de 4 px en el color de la estrategia ganadora. KPIs: Valor recuperado medio, Desperdicio medio, IR medio, % de desvíos innecesarios.
- **"Valor recuperado por escenario"** (Ref 3 "Revenue Over Time"): barras **píldora** anchas (radio completo), agrupadas por escenario D0–D4 con 3 barras (E1/E2/E3); barras en blanco translúcido y la **mejor** de cada grupo rellena con degradado `--brand-2 → --brand-soft` (como la barra "Jul" de Ref 3). Eje Y a la izquierda en 11 px muted, etiquetas X en chips pequeños. Bigotes con IC 95 % sobre cada barra. Leyenda abajo centrada con puntos. Botón circular ↗ arriba a la derecha (abrir en detalle).
- **Dona "Destino del inventario"** (Ref 3 "Sales by Platform"): dona gruesa con segmentos redondeados (Entregado / Rescatado / Perdido) y **en el centro el IR** grande (Urbanist 40) con subtítulo "Índice de resiliencia". Leyenda en 4 columnas abajo (punto, nombre, %).
- **Fila inferior de 3 tarjetas** (Ref 3):
  1. *Por producto* (como "Clients by Country"): lista fresa/lechuga/res/pollo con icono, valor recuperado y % ; "Ver todo".
  2. *Por escenario* (como "Clients by Region"): nombre + % a la derecha + **barra fina** (6 px, radio píldora, `--brand-2`).
  3. *Estadística* (como "Registered Users"): resultado Friedman (χ², p), y pares Wilcoxon-Holm con p ajustado y tamaño del efecto; barra dividida E3 vs E2 (% de réplicas en que gana cada una).
- **Matriz 3×5** (heatmap) opcional bajo lo anterior: celdas redondeadas con el valor medio; escala secuencial de un solo tono (`--brand-soft` → `--brand-2`); la celda ganadora por columna con borde 2 px.
- **Campaña de confianza** (H3): línea de `C_n` por viaje (40 viajes) con banda de percentiles 10–90, marcadores de acierto (●) / error (○) del agente.

### 5.4 Sala de decisión Humano–IA (Ref 4) — `/sala`

- Fondo de vista: degradado `#7FA7F5 → #9EDBF5` (claro) o `#0B0B0C` con resplandor violeta (oscuro); app en tarjeta grande radio 32 (Ref 4).
- **Panel izquierdo** (lista, 240 px, Ref 4): buscador "Buscar sesiones…", secciones "Corridas (n)" y "Sesiones (n)" con `+`, ítem activo con fondo `--surface-2`. Pie: rol del usuario (Operador / Supervisor) e ID de sesión.
- **Estado vacío** (Ref 4 arriba): saludo centrado "Buenas tardes, operador" (display 40) + subtítulo "¿Qué lote revisamos hoy?" (24, muted). Caja de entrada blanca radio 16 con sombra, adjuntos como tarjetas pequeñas (p. ej. "telemetria_LOTE-0007.json") y botón enviar circular negro. Chips de sugerencia debajo: "Simular D3 con fresa", "¿Por qué desviar?", "Comparar E2 vs E3", "Explicar el umbral Q_d".
- **Conversación** (Ref 4 abajo): mensaje del sistema/usuario en burbuja `--brand-soft` alineada a la derecha; respuesta del agente a la izquierda en texto plano con negritas y listas. Cada recomendación del agente se muestra como **Tarjeta de recomendación**:
  - Encabezado: chip "ALERTA · Q_est 0 %" en rojo o "ALERTA · Cierre reportado".
  - Acción grande: **DESVIAR A PAMPLONA** (verde) / **CONTINUAR A BUCARAMANGA** (azul).
  - Dos columnas de valor esperado: continuar vs desviar (%, con barra).
  - Justificación en lenguaje natural (`justificacion`), confianza del agente (barra), "basado en: reporte de vía 36 h ± error".
  - Botones: **Aceptar** (primario), **Rechazar** (contorno), **Más información** (texto). Contador regresivo de escalamiento ("Se escala al supervisor en 1 h 42 min" / "a 8 km de Pamplona").
  - JSON crudo plegable (mono) para auditoría.
- **Panel derecho** (reporte, Ref 4 tarjeta oscura): cabecera con chip rojo "REPORTE DEL LOTE", título "LOTE-0007 · Fresa", subtítulo con escenario; cuadrícula 2×2 de KPIs sobre fondo `#1E2A44` con tiles `#26334F` (valor 28/600 blanco, etiqueta 11 en mayúsculas espaciadas). Debajo "Análisis de situación" y alerta con borde izquierdo rojo.
- Esta vista sirve al **modo interactivo** de las sesiones del semillero: la decisión del humano se envía como `DecisionOperador` (ver contratos).

### 5.5 Modelo (documentación viva) — `/modelo`

Tarjetas con las ecuaciones de `CLAUDE.md` §3 renderizadas con KaTeX, el diagrama causal y el de Forrester (exportar las figuras de la propuesta a `web/public/img/`), y tabla de parámetros por producto (§4). Misma tarjeta/tipografía que el resto.

---

## 6. Catálogo de componentes (`web/frontend/src/`)

Componentes implementados (rutas relativas a `web/frontend/src/`; nombres en español). La columna "Diseño" conserva el nombre del catálogo original para trazabilidad.

| Componente(s) | Archivo | Diseño | Datos (contratos) | Ref |
|---|---|---|---|---|
| `TopNav` (incluye el cambio de tema), `Sidebar`, `RunConfig`, `ConfigDialogo`, `Dialogo`, `Enlace` | `components/Shell.tsx` | TopNav, Sidebar / RunConfigPanel, ThemeToggle | `ConfigCorrida` | 1, 3 |
| `Kpi`, `Barra`, `Tarjeta`, `Encabezado`, `Producto`, `Escenario`, `Estrategia`, `Estado`, `Icono`, `BotonIcono` | `components/ui.tsx` | KpiTile, Chip / Pill, IconButton | `Indicadores`, ids de producto, escenario y estrategia | todas |
| `Carga`, `ErrorDatos`, `Vacio`, `useDatos` | `components/ui.tsx` | Skeleton, EmptyState, estados de carga | — | todas |
| `GraficaLineas`, `GraficaCalidad`, `Inventario`, `TextoHora` | `components/Graficas.tsx` | QualityChart, StatusBar | `PuntoSerie[]`, umbrales, ventana de disrupción | 1, 2 |
| `MapaCorredor` | `components/MapaCorredor.tsx` | CorridorMap | `ResultadoCorrida`, `PuntoSerie` (X, Y, δ) | 1, 2 |
| `TablaCorridas`, `buscarCorrida` | `components/TablaCorridas.tsx` | RunsTable + FilterChips | `ResumenCorrida[]` | 1 |
| `TarjetaLote`, `Capacidad`, `Telemetria`, `Filtro` | `views/Seguimiento.tsx` | ShipmentCard + Tabs, CapacityTimeline | `ResultadoCorrida`, `MensajeTelemetria[]` | 2 |
| `Barras`, `Dona`, `PorProducto`, `Estadistica`, `Confianza` | `views/Experimentos.tsx` | PillBarChart, DonutScore, ProgressList, TrustChart | `ResultadoExperimento`, `CampanaConfianza` | 3 |
| `TarjetaRecomendacion`, `Reporte` | `views/Sala.tsx` | RecommendationCard, ReportPanel | `RecomendacionAgente`, `DecisionOperador`, `Indicadores` | 4 |
| Vistas `Panel`, `Seguimiento`, `Experimentos`, `Sala`, `Modelo` (carga diferida) | `views/*.tsx`, `App.tsx` | §5 | — | 1–4 |

Estados obligatorios en cada componente con datos: **cargando** (skeleton con shimmer suave), **vacío** (mensaje + acción), **error** (tarjeta con borde `--bad` y botón Reintentar).

---

## 7. Gráficas — reglas comunes (SVG propio, sin librería de gráficas)

- Ejes: sin línea de eje Y, grilla horizontal punteada `--divider`; ticks 11 px muted. Eje X de tiempo en horas ("0 h", "12 h"…).
- Tooltip: tarjeta `--surface-inverse` radio 10, sombra, puntos de color 8 px + etiqueta + valor formateado `es-CO` (Ref 1).
- Las 3 estrategias **siempre** con los colores y patrones de línea de §1.4; leyenda siempre visible.
- Umbrales: líneas horizontales `--threshold` discontinuas con etiqueta en el extremo derecho.
- Ventanas de disrupción y falla de frío: franja rectangular del color del escenario al 12 % (props `franja`/`banda` de `GraficaLineas`).
- Sin animación de entrada > 400 ms; sin efectos 3D; sin colores fuera de los tokens.

## 8. Mapa del corredor

- **Esquema local sin teselas ni proveedor externo** (solicitud 8, `components/MapaCorredor.tsx`): proyección Web Mercator propia dibujada en SVG con los tokens `--map-*` (§1.1); vías secundarias y localidades de referencia dibujadas en el propio componente. Sin Leaflet ni CARTO: las teselas de CARTO devolvían "API KEY REQUIRED".
- Interacción: zoom 6–13 con botones +/− y teclas `+`/`-`, arrastre para desplazar y vista ampliada en un diálogo.
- Coordenadas: **Cúcuta** (7.8939, −72.5078), **Pamplona** (7.3754, −72.6479), **Bucaramanga** (7.1193, −73.1227).
- La ruta es una polilínea aproximada por la vía 55/66 guardada en `sim_core/datos/corredor.geojson` (la que lee `sim_core/telemetry.py`; la web lee la copia que publica `sim_core/export.py` en `web/public/data/corredor.geojson`, T-10); la posición del camión se obtiene **interpolando por distancia acumulada** normalizada para que el km 80 caiga exactamente en Pamplona y el km 200 en Bucaramanga (`X` del modelo → punto en la polilínea; con δ = 1 y X > 80, recorrer hacia atrás `Y` km).
- Zoom inicial calculado para que el corredor quepa en el tamaño del contenedor (entre 6 y 12).

## 9. Accesibilidad e i18n

- Todo el texto de UI en **español (Colombia)**. Unidades: km, h, °C, kg, %.
- Foco visible (anillo 2 px `--brand`), navegación por teclado en pestañas, chips y botones de decisión.
- Las series se distinguen también por patrón de línea y por etiqueta directa, no solo por color.
- `aria-live="polite"` en la zona de alertas y en el contador de escalamiento.

---

## R.H Historial: rediseño «Kilómetro» (DL-16, retirado en rc.4)

> Se conserva como registro. No describe la interfaz vigente.

**Tema del producto.** Un lote perecedero viaja 200 km entre Cúcuta y Bucaramanga; el operador decide si sigue o se desvía
a Pamplona (km 80). El lenguaje visual sale de la señalización vial: mojones, señal ámbar de obra, tinta de placa.

**Elemento central: el kilometraje** (`components/Kilometraje.tsx`, en Panel y Seguimiento). Esquema lineal a escala de
la vía con mojones cada 20 km, las tres ciudades, el tramo Pamplona–Bucaramanga (el único expuesto a disrupciones viales,
CLAUDE.md §2; rayado ámbar cuando hay una disrupción activa), el recorrido hecho, el regreso a Pamplona si hay desvío y el
camión con una placa «Q ahora / al llegar». Encima, la lectura: kilómetro grande, calidad ahora, calidad estimada al llegar
(marca «bajo el umbral» si `Q_est < Q_d`), hora de viaje y estado. Es un esquema; el mapa aproximado sigue en su tarjeta.

**Color** (`styles/tokens.css`; cada acento tiene un significado fijo y no se usa como decoración):

| Token | Claro «Escarcha» | Oscuro «Noche de carretera» | Significado |
|---|---|---|---|
| `--bg` / `--surface` | `#edf1f2` / `#ffffff` | `#0f1922` / `#16232e` | Fondo y paneles |
| `--text` / `--header-band` | `#14273a` | `#e6edf1` / `#0a131a` | Tinta y barra superior |
| `--senal` | `#e0a019` | `#f0b43a` | Alerta, disrupción, foco y selección activa |
| `--bad` | `#b5313a` | `#ef6f77` | Pérdida del lote |
| `--route-divert` / `--ok` | `#3d7a57` | `#74b98f` | Desvío y rescate en Pamplona |
| `--route-normal` | `#2b5c94` | `#79a8de` | Lote en ruta, entregado |
| `--e1` `--e2` `--e2r` `--e3` | `#7c8894` `#2f6db5` `#188a7c` `#a3417c` | `#9aa6b1` `#6f9fe0` `#4cc0ae` `#e07fb7` | Estrategias, siempre con su **forma**: E1 círculo, E2 cuadrado, E2R rombo, E3 triángulo |

Contraste comprobado por `src/styles/tokens.test.ts` en ambos temas: texto ≥ 4,5:1 y marcas gráficas ≥ 3:1 (WCAG 2.1, 1.4.3 y 1.4.11).

**Tipografía.** Barlow Semi Condensed (títulos, cifras, etiquetas de ejes; condensada como la rotulación vial) y Barlow
(texto). Sin monoespaciada para datos (cifras tabulares) ni mayúsculas sostenidas en etiquetas.

**Forma.** Paneles planos con borde de 1 px y radio 8 px; controles con radio 4–6 px; sin sombras ni vidrio (solo los
diálogos flotantes). Los indicadores van en una franja de cifras con divisores, no en tarjetas sueltas. La selección
activa se marca con una barra ámbar de 3 px (pestañas, filas, sesiones). Foco visible: anillo ámbar de 2 px.

**Textos.** Frases en español llano, en minúscula inicial; sin cadenas unidas por «·». Los separadores son comas, dos
puntos o paréntesis («D3: Bloqueo vial total», «Telemetría (12 mensajes)»).

**Vistas.**
- *Panel y Seguimiento:* el kilometraje arriba; debajo, indicadores, mapa, inventario y series.
- *Experimentos:* escenario por defecto D3. «Valor recuperado por escenario y estrategia» es un gráfico de puntos con
  su IC 95 % (cada estrategia en su fila y con su forma, eje desde el mínimo del IC); «Destino del inventario»,
  barras apiladas entregado/rescatado/perdido. Las pruebas estadísticas indican la comparación («E3 frente a E2R») y
  p y r explícitos.
- *Sala IA:* mesa de decisión. La recomendación lleva borde ámbar y los dos valores esperados lado a lado; el reporte del
  lote, en tinta a la derecha. **La separación temporal HITL no cambia:** la Sala solo muestra lo que el operador sabe
  en el instante del ciclo pendiente (CLAUDE.md §6).
- *Modelo:* cada figura o bloque lleva su **procedencia**: «Ejecutado en el simulador» (ecuaciones y parámetros que
  integra `sim_core`), «Figura conceptual de la propuesta» (diagramas causal y de Forrester) y «Esquema ilustrativo, no
  ejecutado» (diagrama de bloques: el modelo de Simulink está escrito pero no se ha ejecutado en MATLAB).

**Responsividad y accesibilidad.** Cortes en 1279, 1100, 900, 767, 640 y 380 px. `scripts/web/capturas_cdp.mjs`
emula por CDP los anchos 320, 360, 390, 768, 1024, 1440 y 1920 px en ambos temas, mide el desbordamiento horizontal y el
tamaño del mapa y guarda las capturas (`web/frontend/e2e/reportes/capturas_rediseno/despues/`, con
`desbordamiento.json`); las previas al rediseño están en `antes/`. Con `prefers-reduced-motion` se anulan las
transiciones. El mapa mide su lienzo al montarse (antes dependía solo de un ResizeObserver y podía quedar proyectado con
720 px en pantallas estrechas).
