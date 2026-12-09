# Verificación numérica ampliada: convergencia en dt y referencia independiente

Fecha de las ejecuciones: 2026-12-08. Entorno: `.venv` del repositorio (Windows, Python 3.11). Pruebas nuevas, sin cambios en `sim_core/`:
`tests/test_convergencia_ampliada.py` (hallazgo H-18) y `tests/test_referencia_independiente.py` (DL-10).

**Alcance y límites.** Esto es verificación numérica (¿el código resuelve bien las ecuaciones de CLAUDE.md §3?), no validación del modelo
frente a datos reales. La «referencia independiente» de la sección 2 es un **segundo modelo escrito en Python con `scipy.integrate.solve_ivp`**.
**No es una validación con Vensim ni con Simulink/MATLAB**, que no están instalados; el contraste con Vensim (`tests/test_vensim.py`) sigue
omitido hasta que exista `tests/fixtures/vensim/referencia_vensim_nominal.csv`. Comparte con el simulador la lectura de las ecuaciones (la
misma persona las transcribió), así que detecta errores de implementación e integración, no errores de interpretación del modelo.

## 1. Convergencia ampliada en dt (H-18)

### 1.1 Diseño

- 4 productos × 5 escenarios (D0–D4) × 4 estrategias (E1, E2, E2R, E3) = 80 casos.
- Pasos dt = 0,25 ; 0,125 ; 0,0625 h.
- Tres modos: nominal (`nominal=True`) y dos no nominales, réplica 0 (semilla 42) y réplica 1 (semilla 43). El muestreo no depende de dt.
- Indicadores: valor recuperado, desperdicio, inventario aprovechado, IR (ecuación 8) y pérdida de calidad.
- Medida del criterio: la misma de `test_convergence.py`, `|a − b| / max(|a|, |b|, 1)` (criterio de CLAUDE.md §8: dt vs dt/2 < 1 %). Además se
  informa el cambio relativo puro `|a − b| / max(|a|, |b|)`.
- Invariantes en **cada punto de la serie de cada corrida** (3 dt × 80 casos × modos): `I + E + R + W = I0`; stocks ≥ 0; Q ∈ [0, 1] y no
  creciente; sin NaN ni inf; δ y φ binarios y monótonos; X, E, R, W, S_E, S_R no decrecientes; I no creciente; tiempos estrictamente
  crecientes; la serie cubre [0, tf].
- Balance de masa del estado continuo **sin redondear** (vía `integrar_corrida`), con la cota de CLAUDE.md §8, error < 1e-9 · I0.
  En la serie publicada el balance solo puede comprobarse hasta ≈ 2e-6 kg, porque `PuntoSerie` redondea cada stock a 6 decimales (se usó
  la cota 2,5e-6 kg); el sin redondear cumple la cota de 1e-9 · I0.
- Casos extremos (fresa y pollo en la ejecución completa; fresa en la rápida; D1, D3 y D4; 4 estrategias; dt = 0,25 y 0,125): tf = 5 h,
  tf = 300 h, `inicio_disrupcion_h = 0` y `duracion_disrupcion_h = 0`. Además: con tf = 5 h el lote queda en tránsito en X = 150 km sin valor
  ni desperdicio, y con duración 0 las corridas de D1–D4 en E1 coinciden con D0.
- Orden de convergencia observado: `p = log2(|f(dt) − f(dt/2)| / |f(dt/2) − f(dt/4)|)`, solo donde ambas diferencias superan 20 veces la
  resolución del redondeo (1e-4 en los indicadores en %, 1e-6 en el IR).

`pyproject.toml` **no registra el marcador `slow`**, y no se podía modificarlo, así que no se usó. En su lugar hay una batería rápida y una
completa activada con una variable de entorno:

| Batería | Contenido | Tiempo medido |
|---|---|---|
| Rápida (por defecto) | modo nominal completo (80 casos × 3 dt); réplicas 0 y 1 en fresa y pollo con dt y dt/2; extremos solo de fresa y en modo nominal | 35,8 s (con la referencia independiente; 97 pruebas entre aprobadas, omitidas y xfailed) |
| Completa (`DESVIOLAB_CONVERGENCIA_COMPLETA=1`) | todo lo anterior más los 4 productos con las dos réplicas y 3 dt, extremos con pollo y réplica 0 | 122,96 s (51 pruebas del archivo) |

### 1.2 Comandos ejecutados

```
.venv/Scripts/python -m pytest tests/test_convergencia_ampliada.py tests/test_referencia_independiente.py -p no:cacheprovider
   -> 84 passed, 8 skipped, 5 xfailed in 35.81s
DESVIOLAB_CONVERGENCIA_COMPLETA=1 .venv/Scripts/python -m pytest tests/test_convergencia_ampliada.py -p no:cacheprovider
   -> 48 passed, 3 xfailed in 122.96s
PYTHONIOENCODING=utf-8 .venv/Scripts/python tests/test_convergencia_ampliada.py        # tabla de la sección 1.3
.venv/Scripts/ruff check <los dos archivos>; .venv/Scripts/ruff format --check <los dos archivos>   -> sin errores
```

Los 8 omitidos son las réplicas de lechuga y res de la batería rápida; los 5 xfailed son los defectos de la sección 3 (D1: 3 en convergencia y
2 en la referencia).

### 1.3 Resultados: cambio máximo entre pasos (80 casos por modo)

Todas las pruebas de criterio (< 1 %), de invariantes y de extremos pasan. El cambio máximo observado es **9,6e-4 (0,096 %)**, diez veces menor que
el 1 % exigido.

| Modo | Indicador | Máx. \|Δ\| 0,25→0,125 | Máx. híbrido | Máx. relativo | Máx. \|Δ\| 0,125→0,0625 | Máx. relativo |
|---|---|---|---|---|---|---|
| nominal | valor recuperado (pp) | 7,6e-3 | 8,27e-5 | 8,27e-5 | 0 | 0 |
| nominal | desperdicio (pp) | 0 | 0 | 0 | 0 | 0 |
| nominal | inventario aprovechado (pp) | 0 | 0 | 0 | 0 | 0 |
| nominal | IR | 2,59e-4 | 2,59e-4 | 3,71e-4 | 1,30e-4 | 1,86e-4 |
| nominal | pérdida de calidad (pp) | 6,4e-3 | 9,56e-4 | 9,56e-4 | 0 | 0 |
| réplica 0 | valor recuperado (pp) | 8,1e-3 | 8,88e-5 | 8,88e-5 | 0 | 0 |
| réplica 0 | desperdicio (pp) | 0 | 0 | 0 | 0 | 0 |
| réplica 0 | inventario aprovechado (pp) | 0 | 0 | 0 | 0 | 0 |
| réplica 0 | IR | 6,1e-5 | 6,10e-5 | 6,61e-5 | 1,31e-4 | 1,89e-4 |
| réplica 0 | pérdida de calidad (pp) | 7,1e-3 | 9,63e-4 | 9,63e-4 | 0 | 0 |
| réplica 1 | valor recuperado (pp) | 0 | 0 | 0 | 0 | 0 |
| réplica 1 | desperdicio (pp) | 0 | 0 | 0 | 0 | 0 |
| réplica 1 | inventario aprovechado (pp) | 0 | 0 | 0 | 0 | 0 |
| réplica 1 | IR | 2,26e-4 | 2,26e-4 | 2,98e-4 | 1,2e-5 | 2,5e-5 |
| réplica 1 | pérdida de calidad (pp) | 0 | 0 | 0 | 0 | 0 |

Los cambios de valor recuperado y de pérdida de calidad vienen solo de los escenarios de retraso parcial D1 y D2 (por ejemplo, pollo-D2-E1 nominal:
91,8579 → 91,8655 → 91,8655 con los tres pasos); el IR cambia en los casos con desvío (E2, E2R y E3 en D3, por ejemplo; no se comprobó caso por caso que sea el único origen). El desperdicio y el inventario
aprovechado no cambian en ninguna corrida (a 4 decimales). Las decisiones discretas (hubo desvío, destino final, estado) no dependen del paso en el
modo nominal de los 80 casos.

### 1.4 Orden observado

- **IR: orden ≈ 1** (valores 0,99 y 1,01; n = 5 casos con diferencias medibles en ambos pares de pasos). No es el orden 4 de RK4.
- Valor recuperado y pérdida de calidad: las diferencias entre 0,125 y 0,0625 son 0 a 4 decimales, así que no se puede estimar un orden. El cambio
  entre 0,25 y 0,125 no es un error de truncamiento suave de RK4 (que decaería 16 veces por halving); ver el hallazgo A de la sección 3.
- Donde el error no depende de dt (todo salvo D1/D2 e IR con desvío), las diferencias son nulas al redondeo.

## 2. Referencia independiente con `scipy.integrate.solve_ivp`

### 2.1 Diseño

El modelo de referencia vive dentro de `tests/test_referencia_independiente.py`; no importa `sim_core.model`, `integrator`, `strategies` ni `metrics`
(solo constantes y catálogos de `params.py`, y `simular`, que es el objeto comparado). Reglas:

- Ecuaciones (1)–(6), (9)–(11) y (8) a partir de CLAUDE.md §3, con Arrhenius (2) escrito aparte y la temperatura convertida a kelvin.
- Integración por tramos de régimen constante con `solve_ivp` (LSODA, rtol = 1e-10, atol = 1e-12). Los cortes son el inicio y el fin de la disrupción.
- Eventos terminales localizados por el solver: cruce de L_P (cambio de c_ef), llegada a Bucaramanga, llegada a Pamplona (Y = |X(t_δ) − L_P|),
  Q cruza Q_min,D en tránsito y, en E2, `Q_est` de (7') cruza Q_d con la cinética nominal (más el chequeo al inicio de cada tramo para los saltos de c o de T).
- El IR (8) se integra como un décimo estado (∫ P/P0 dt), sin trapecio.
- Casos nominales (Q0 = 0,85, inicio 2 h, duración nominal): fresa D0, D1, D3, D4 y pollo D4, cada uno con E1 y E2 (10 casos). En fresa y pollo D4, E2 no
  llega a desviar en el caso nominal (Q_est queda sobre Q_d); la referencia y el simulador coinciden en ello.
- Controles de la propia referencia: llegada en D1 igual a la solución analítica 80/30 + 120/(30 · 0,6) = 9,3333 h (error < 1e-8) y Q(72) = Q0 · exp(−k_ref · 72)
  (rel 1e-9) con balance de masa de 1e-6 kg.

### 2.2 Resultados (tolerancia relativa 1e-3)

Comparación contra `simular(..., nominal=True)`: cinco indicadores finales, Q(t) en cada instante de la serie del simulador, los estados
X, Y, I, E, R, W, S_E, S_R (escalados por L o por I0) con dt = 0,03125 h, y los instantes de decisión y llegadas.

| Caso | máx. rel. de Q(t) | máx. estado escalado, dt = 0,25 | máx. estado escalado, dt = 0,03125 | máx. rel. de indicadores, dt = 0,25 | dt = 0,03125 |
|---|---|---|---|---|---|
| fresa D0 E1 / E2 | 7,5e-7 | 1,4e-5 | 3,3e-7 | 1,8e-5 (pérdida de calidad) | 1,8e-5 |
| fresa D1 E1 / E2 | 7,5e-7 | **1,2e-2** | 7,4e-4 | **1,1e-3** (pérdida de calidad) | 6,9e-5 |
| fresa D3 E1 | 7,5e-7 | 1,5e-5 | 9,5e-8 | 1,3e-7 | 1,3e-7 |
| fresa D3 E2 | 7,5e-7 | 1,4e-5 | 3,3e-7 | 7,4e-4 (IR) | 9,2e-5 |
| fresa D4 E1 / E2 | 7,6e-7 | 1,4e-5 | 3,3e-7 | 5,6e-6 | 5,6e-6 |
| pollo D4 E1 / E2 | 8,9e-7 | 1,4e-5 | 3,3e-7 | 1,7e-6 | 1,3e-6 |

Instantes de eventos (simulador dt = 0,25 / referencia): llegada a Bucaramanga D0 6,6667 / 6,6667; D3 con E1, 42,0000 / 42,0000 (el bloqueo de 36 h acaba a las
38 h y quedan 4 h de camino; coincide); D1, **9,3452 / 9,3333** (con dt = 0,03125: 9,3341); decisión de E2 en D3 2,0000 / 2,0000 y llegada a Pamplona 2,6667 / 2,6667.
Valor recuperado (simulador / referencia): D0 96,9807 / 96,9807; D1 95,9471 / 95,9517 (dt = 0,03125: 95,9514); D3-E1 84,1986 / 84,1986; D3-E2 68,9814 / 68,9814;
D4 fresa 95,1714 / 95,1714; D4 pollo 88,8002 / 88,8002.

**Conclusión de la referencia:** el simulador reproduce la referencia dentro de 1e-3 en todos los casos, salvo la pérdida de calidad de D1 con dt = 0,25 (1,1e-3, por el
hallazgo A) y el IR de D3-E2 con dt = 0,25 (7,4e-4, dentro de la tolerancia; es el hallazgo B). Con dt = 0,015625 los diez casos cumplen 1e-3 en los cinco
indicadores. Las desviaciones residuales de Q(t) (≈ 1e-6) son el redondeo a 6 decimales de la serie.

Limitación de la referencia: la regla de rechazo `Q < Q_min,D` solo se evalúa en tránsito, como en el simulador, no «en cualquier momento» tras la
entrega; con el horizonte de 72 h de estos casos no hay diferencia.

## 3. Defectos encontrados en `sim_core` (corregidos el 2026-12-08; descripción original conservada)

**A. El cruce de L_P se localiza con sesgo, y el instante de llegada en D1 y D2 depende de dt (menor).**
Evidencia (fresa, D1, E1, nominal; la solución exacta de la llegada es 80/30 + 120/18 = 9,3333 h):

| dt (h) | llegada a Bucaramanga (h) | error (h) |
|---|---|---|
| 0,5 y 0,25 | 9,345239 | 0,0119 |
| 0,125 y 0,0625 | 9,336309 | 0,0030 |
| 0,03125 y 0,015625 | 9,334078 | 0,00075 |

Con dt = 0,25 el cruce se registra en t = 2,678572 h con X = 80,000008 km, cuando el exacto es 2,6667 h. El error es de orden ≈ 2 en dt y
aparece en pares de pasos (depende de dónde cae el cruce respecto al último nodo). Causa probable (por lectura del código, no confirmada con un parche):
`derivadas` decide `c_ef` según el X de cada etapa del RK4 (`x_km < l_p_km`); en el paso que cruza L_P, las etapas que pasan de 80 km aplican c(t) < 1 y
`localizar_evento_biseccion` busca el cruce sobre ese estado sesgado, en lugar de partir el paso en el cruce. Afecta solo D1 y D2 (c ∈ (0, 1) tras L_P; en D3 c = 0 y la
llegada la fija el fin del bloqueo). Magnitud: cambio de valor recuperado hasta 0,0081 pp (8,9e-5 relativo), de pérdida de calidad 0,0071 pp (9,6e-4 en la
medida del criterio); lejos del 1 %, pero por encima de la tolerancia de 1e-3 de la referencia en la pérdida de calidad de D1 (1,1e-3). Pruebas que lo documentan:
`test_llegada_en_retraso_parcial_cerca_de_la_analitica` (cota 0,2 · dt, pasa) y las `xfail(strict=False)` de llegada con tolerancia de 1e-4 h y de indicadores de D1 con dt = 0,25.
Sugerencia: la localización por bisección debería evaluar X con un paso RK4 cuyo régimen c_ef esté fijo, o la integración debería partirse en X = L_P.

**B. El IR por trapecio suaviza el salto del desvío; error de primer orden en dt (menor).**
P(t)/P0 salta cuando δ pasa a 1 (`p_dest` de 1 a α = 0,7) y la serie contiene un solo punto en el instante de decisión (el del régimen nuevo), de modo que la regla del trapecio
reparte el salto sobre el intervalo anterior. Evidencia: el cambio del IR entre 0,125 y 0,0625 es 1,28e-4 a 1,31e-4 en varias corridas con desvío (por ejemplo,
pollo-D3-E3 nominal: 0,697157, 0,697157, 0,697285) y coincide con (1 − α) · dt / (2 · tf) = 0,3 · 0,0625 / 144 = 1,30e-4; el orden observado es 0,99 a 1,01.
Por eso `test_el_error_no_crece_al_refinar_el_paso` excluye al IR y `test_error_del_ir_acotado_por_el_salto_del_desvio` fija la cota dt/(2 · tf). Contra la referencia exacta,
el IR de D3-E2 difiere 7,4e-4 (relativo) con dt = 0,25 y 9,2e-5 con dt = 0,03125. Sugerencia: registrar los límites izquierdo y derecho de P(t)/P0 en `t_decisión`.

No se encontró ningún caso que incumpla el criterio de CLAUDE.md §8 (dt vs dt/2 < 1 %), ningún NaN ni inf, ninguna violación de balance de masa, de no negatividad, de
monotonía de Q ni de los latches en las corridas de estas baterías.

## 3bis. Corrección de los defectos A y B (2026-12-08, cierre del programa)

**A — causa raíz confirmada.** `model.derivadas` elegía `c_ef` con la X de **cada etapa** de RK4. En el paso
que la bisección usa para localizar el cruce, las etapas 2–4 ya veían X ≥ L_P y avanzaban con c < 1, así que
X(t) quedaba por debajo de la recta a v0 y el cruce se localizaba tarde. **Corrección:** el régimen de la vía
(antes o después de L_P) es parte del régimen discreto del subintervalo, como c(t) y T(t): `paso_rk4` lo fija
con la X inicial (`en_tramo_afectado`) y el cruce sigue siendo un evento que parte el paso. Ecuación (9) y
§3.8 sin cambios de formulación; cambia solo dónde se evalúa la discontinuidad.

**B — corrección.** `metrics.calcular_ir_trapecio` usa en el tramo que termina en t_δ el límite por la
izquierda P(t_δ⁻) = P(t_δ⁺) + (1 − α)·I·Q. Sigue siendo la regla del trapecio sobre la malla de salida
(§3.7); la serie publicada no cambia de forma.

**Evidencia (dt = 0,25 h, error relativo máximo frente a `solve_ivp`;**
`evidencia_dl09/referencia_antes.json` y `referencia_despues.json`):

| Caso | Antes | Después |
|---|---|---|
| fresa D1 E1/E2 (A) | 1,11e-3 | 1,05e-5 |
| fresa D3 E2, IR (B) | 7,40e-4 | 7,08e-7 |
| resto (D0, D3 E1, D4) | ≤ 1,8e-5 | igual |

**Convergencia tras la corrección** (`evidencia_dl09/informe_convergencia.txt`, malla completa con
`DESVIOLAB_CONVERGENCIA_COMPLETA=1`: 123 aprobadas, 0 omitidas, 0 xfail en
`evidencia_dl09/malla_completa.txt`): todos los indicadores salvo el IR son idénticos con dt, dt/2 y dt/4
a la resolución del redondeo; la llegada a Bucaramanga en D1 es 9,333334 h con los tres pasos (analítica
9,333333 h). El IR converge en **segundo orden** (pollo D3 E1 frente a la referencia: 5,96e-5, 1,46e-5,
3,6e-6 y 5,6e-7 con dt = 0,25 … 0,03125; razón ≈ 4); el residuo es la curvatura de P durante el descargue
y el descarte, no un defecto. Las 5 pruebas antes marcadas xfail pasan sin marca, y la prueba del IR se
endureció: exige orden observado ≥ 1,6 además de la cota de primer orden anterior.

**Impacto científico:** cambian ligeramente las trayectorias de D1–D3 (instante de cruce de L_P) y el IR de
las corridas con desvío. La regeneración completa y la comparación con T-58 están en
`docs/04_resultados_articulo/` (bloque F del cierre).

## 4. Limitaciones

- Las réplicas no nominales son dos (semillas 42 y 43); en la batería rápida solo fresa y pollo. La completa cubre los cuatro productos, pero siguen siendo dos semillas.
  Los extremos con réplicas no nominales se corren solo con réplica 0.
- No se probaron dt mayores que 0,25 h ni valores que no dividan al horizonte; `validar_config_corrida` limita a 20 000 pasos y tf ≤ 720 h (tf = 300 h con dt = 0,125 usa 2 400).
- La referencia independiente cubre E1 y E2 nominales en 5 de 20 pares producto-escenario; no cubre E2R ni E3 (dependen del agente y del operador, no de las ecuaciones continuas), D2,
  las extensiones de §5.1 ni la cinética muestreada.
- Referencia y simulador comparten las ecuaciones transcritas de CLAUDE.md; un error de interpretación común no se detecta aquí. Falta el contraste con Vensim PLE.
- El script `tests/test_convergencia_ampliada.py` imprime la tabla de la sección 1.3 al ejecutarse como programa (tarda unos 2 minutos).
