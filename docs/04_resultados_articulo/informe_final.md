# Informe final de investigación

**Modelo de simulación para la resiliencia operativa: estrategias de desvío inteligente de productos perecederos bajo el enfoque de la Industria 5.0**

Semillero GIDAC · Grupo de Investigación Automatización y Control (A&C) · Facultad de Ingenierías y Arquitecturas · Sede Villa del Rosario
Docente: Jesus Enrique Duran

> **Estado del documento:** borrador para revisión del docente.
> - Los **resultados numéricos son reales**. Provienen de `scripts/correr_experimentos.py` y `scripts/explorar_frontera.py`, regenerados el 2026-12-08 (DL-09, tras corregir los defectos numéricos A y B) con semilla base 42, 30 réplicas y `usar_llm=false`. Los datos del caso principal se generaron desde el commit `804cb6c` con el árbol de git limpio (`datos/metadatos.json`); cada paso de la regeneración se confirmó en su propio commit. Los resultados anteriores (T-58, commit `d67cc1e`) se conservan en `evidencia/t58_antes_dl09/` y la comparación celda a celda está en `auditoria/final/comparacion_t58_dl09.md` (§4.11).
> - **Caso principal:** calidad inicial `Q0 ~ U(0,80; 0,90)` y semántica del rechazo «statu quo» (T-46, documento de ajustes metodológicos del equipo, 16-nov-2026). **Novedades de T-56 a T-58:** la estrategia **E2R** (regla automática con reporte de vía) entra al diseño principal, el acierto del agente **A_n se juzga ex ante** (con la información disponible al recomendar) y cinco **extensiones activables** se estudian como sensibilidad (`CLAUDE.md` §3.6, §5.1 y §6).
> - Los resultados de T-46 (tres estrategias, A_n ex post) quedan en el historial de git (commit `7fde0c8` y siguientes) y en `auditoria/revisiones/T-46_comparativa.md`. Los de T-36 se conservan en `evidencia/q0_095_100_rechazo_contraria/`; **ya no se reproducen byte a byte** con el código actual, porque E2R y A_n ex ante cambian las salidas (§4.10).
> - Las secciones que dependen de trabajo **no ejecutado todavía** están marcadas: búsqueda PRISMA, contraste con Vensim, sesiones con operadores y ejecución del modelo de Simulink.
> - Los datos están en `datos/`, las figuras en `figuras/` y los escenarios de sensibilidad en `sensibilidad/`.

---

## Resumen

Se desarrolló un modelo de dinámica de sistemas del transporte refrigerado de un lote perecedero por el corredor Cúcuta–Pamplona–Bucaramanga (200 km). El modelo usa:
- calidad con cinética de primer orden y dependencia de Arrhenius;
- capacidad de la vía variable;
- la opción de desviar el lote a un mayorista de Pamplona (km 80), que paga el 70 % del precio.

Se compararon cuatro estrategias:
- **E1**, rígida: nunca desvía;
- **E2**, desvío automático por regla (Industria 4.0): desvía en cuanto la calidad estimada con la capacidad actual de la vía baja del umbral;
- **E2R**, la misma automatización, pero con el reporte de la duración del cierre y la regla de valor esperado del agente, sin humano;
- **E3**, desvío colaborativo humano–IA (Industria 5.0): el agente (sustituto por reglas en lugar del LLM) recomienda y un operador decide.

Se evaluaron cinco escenarios de disrupción y cuatro productos (fresa, lechuga, carne de res y pollo), con 30 réplicas Monte Carlo y números aleatorios comunes: **2 400 corridas**. El lote sale con calidad de 80–90 %, tras 1–2 días de cosecha y acopio. Además, una **frontera de desvío** recorre 80 combinaciones de producto, calidad inicial y duración del bloqueo (12 000 corridas).

**Resultados principales**
- **La frontera de desvío lo confirma en 80 combinaciones de producto, calidad inicial y duración del bloqueo.** Desviar conviene solo cuando el lote no llegaría aceptado; E2R y E3 quedan a 7,3 pp o menos de la mejor estrategia en todas las celdas, mientras E1 pierde el lote entero en 38 y E2 desvía de más en las 38 donde continuar convenía. E3 nunca supera a E2R (§4.5).
- **El bloqueo total (D3) es el único escenario con un dilema real.** E1, que espera, pierde el lote en el 26,7 % de las réplicas de fresa, el 6,7 % de res y el 70 % de pollo; la lechuga siempre llega. E2, E2R y E3 no desperdician en ninguna corrida.
- **E2 desvía todos los lotes en D3**, porque con la vía cerrada su calidad estimada vale 0. El 73–100 % de esos desvíos son innecesarios (30 % en pollo).
- **El reporte de vía explica la ventaja sobre E2; el humano no la aumenta.** En D3, E2R recupera 78,3 % en fresa, 94,2 % en lechuga, 85,8 % en res y 71,2 % en pollo, y E3 queda entre 0 y 0,23 puntos por debajo. E3 nunca supera a E2R en una réplica. Pierde frente a ella en 16 de 120 réplicas, por el retardo de la decisión o por los rechazos del operador.
- **Hipótesis:**
  - **H1, apoyo parcial, solo en D3:** E2R y E3 superan a E1 de forma significativa en fresa y pollo; E2 solo en pollo. Las tres adaptativas desperdician menos que E1.
  - **H2, reformulada con E2R:** E3 supera a E2 donde la regla desvía de más, pero esa ventaja la aporta la información, no el humano (E2R − E2 = +9,4 pp en fresa; E3 − E2R = −0,2 pp). La segunda parte de H2 (el retardo humano cuesta) se observa: E3 queda por debajo de E2R de forma significativa en fresa y pollo, aunque la ventana de desvío no llega a cerrarse.
  - **H3, sin contraste posible con A_n ex ante:** el agente acierta en 427 de 431 viajes con alerta de las campañas. Así, la confianza final depende del número de viajes con alerta (Spearman ρ = 0,95), no de la tasa de acierto (ρ = 0,17; p = 0,28).

---

## 1. Introducción y objetivos

En Colombia se pierden o desperdician 9,76 millones de toneladas de alimentos al año. Las frutas y hortalizas aportan el 62 % de esa pérdida y la distribución el 20,6 % (Departamento Nacional de Planeación [DNP], 2024). El corredor Cúcuta–Pamplona–Bucaramanga registra cierres por deslizamientos en el tramo Pamplona–Bucaramanga (Vanguardia, 2024) y bloqueos de más de 30 h (El Tiempo, 2023).

**Pregunta:** ¿de qué manera las estrategias de desvío inteligente basadas en la colaboración humano-máquina mejoran la resiliencia operativa y reducen el desperdicio frente a disrupciones logísticas?

**Tabla 1.** Objetivos específicos, productos y estado.

| Objetivo específico | Producto | Estado |
|---|---|---|
| OE1 Fundamentación teórica (PRISMA 2020) | `docs/01_revision_prisma/` | Protocolo, registros y matrices listos; **búsqueda por ejecutar** |
| OE2 Modelo conceptual y matemático | `docs/02_modelo_matematico/` | Completo, con diagrama de bloques (esquema; **el modelo de Simulink no se ha ejecutado**, T-59); **contraste con Vensim pendiente** |
| OE3 Arquitectura tecnológica | `docs/03_arquitectura_hitl/arquitectura_tecnologica.md` | Completo (propuesta y emulación) |
| OE4 Esquema humano-máquina | `docs/03_arquitectura_hitl/protocolo_hitl.md` | Completo; **sesiones por realizar** |
| OE5 Simulación híbrida | `sim_core/` (556 pruebas de Python: 547 aprobadas y 9 omitidas (8 casos de la malla completa de convergencia, que se activan aparte, y el contraste con Vensim); 71 de Vitest) | Completo con agente sustituto; **calibración con LLM real ejecutada y no superada** (gemini-3.1-flash-lite: 7/15, κ = 0; T-49) |
| OE6 Evaluación de la resiliencia | este informe | Completo para el diseño 4 × 5 × 30 × 4 y la frontera de desvío |

## 2. Estado del arte (preliminar)

> Síntesis basada en los antecedentes que ya cita la propuesta (`docs/01_revision_prisma/matriz_vacios.md`). Se reemplaza por la síntesis PRISMA cuando se ejecute el protocolo.

- **Dinámica de sistemas para perecederos.** Paredes Rodríguez y Salazar Ramos (2017) muestran el efecto del deterioro en una cadena colombiana de papaya. Esteso et al. (2023) comparan estrategias proactivas ante disrupciones en una cadena agroalimentaria de cinco eslabones y validan con pruebas de condiciones extremas.
- **Desvío por calidad.** Jedermann et al. (2014) proponen asignar los lotes según su vida útil remanente (FEFO), dirigiendo los más deteriorados a destinos cercanos. Zomer y Bhoraskar (2021) encuentran que redirigir a mercados locales suele dar menor valor neto, salvo con mucha proporción de producto vulnerable. **Este proyecto reproduce ese matiz** (§4): el desvío solo crea valor cuando el lote no llegaría aceptable.
- **Humano-automatización.** La confianza guía la dependencia de la automatización (Lee y See, 2004) y las falsas alarmas producen desuso (Parasuraman y Riley, 1997).
- **LLM como decisores.** Quan y Liu (2025) usan agentes LLM en la gestión de inventarios.
- **Vacío.** Ningún antecedente combina en un solo modelo la calidad en tránsito, la disrupción vial, el desvío con costo y la confianza dinámica humano-IA en un corredor colombiano.

## 3. Método

### 3.1 Modelo

El modelo completo está en `docs/02_modelo_matematico/modelo_matematico.md`, con su diagrama de bloques (§3.2 de ese documento). Sus elementos son:
- **Niveles:** X, Y, I, Q, E, R, W, S_E y S_R.
- **Calidad:** dQ/dt = −k(T)Q, con k(T) de Arrhenius.
- **Movimiento:** se frena con c(t) solo en el tramo Pamplona–Bucaramanga.
- **Pérdida:** el lote se rechaza si Q < 0,70 al llegar a Bucaramanga o si Q < 0,50 en cualquier momento.
- **Ecuación (7) corregida (7′):** τ_rem = +∞ y Q_est = 0 cuando c(t) = 0, sin dividir por c.
- **Integración:** RK4 con dt = 0,25 h y eventos localizados por bisección.
- **Vida útil remanente** (T-58): t_rem = ln(Q/Q_umbral)/k(T), hasta Q_min,E y hasta Q_min,D. La web la muestra en Seguimiento y en la Sala IA; por ejemplo, la fresa a 4 °C con Q = 0,85 tiene ≈ 48 h hasta 0,70 y ≈ 133 h hasta 0,50.

**Tabla 2.** Parámetros cinéticos de los productos.

| Producto | Ea (kJ/mol) | k_ref a 4 °C (h⁻¹) | Vida útil a 4 °C |
|---|---|---|---|
| Fresa (caso base) | 36,7 | 0,00400 | 7,2 d |
| Lechuga Iceberg | 59,5 | 0,00139 | 20,8 d |
| Carne de res molida (MAP) | 87,9 | 0,00325 | 8,9 d |
| Pechuga de pollo | 81,7 | 0,00499 | 5,8 d |

### 3.2 Diseño experimental

- **Factorial** 4 estrategias (E1, E2, E2R, E3) × 5 escenarios (D0 normal; D1 c = 0,6 por 12 h; D2 c = 0,3 por 24 h; D3 c = 0 por 36 h; D4 15 °C por 8 h) × 30 réplicas × 4 productos = **2 400 corridas** (hasta T-53, 1 800 sin E2R).
- **E2R (T-56):** con la misma alerta de E3, aplica la regla de valor esperado del agente sustituto (con la calidad proyectada con el reporte de vía, `Q_est_rep`) como máximo una vez por hora y, si recomienda desviar, desvía de inmediato. Es E3 sin operador. Separa dos efectos: **E2R − E2 es el valor de la información** del reporte y **E3 − E2R, el del humano** en el circuito.
- **Incertidumbre por réplica:**
  - k_ref y Ea: nominal · (1 + z), con z ~ N(0; 0,05) truncada a ±0,10 e independientes, un valor por réplica (t34b). La dinámica del lote usa el valor muestreado; E2, E2R y E3 deciden con la cinética nominal;
  - **Q0: U(0,80; 0,90)** (T-46);
  - inicio de la disrupción: U(0, 4) h;
  - duración: ±25 %;
  - τ_H: U(0,5; 3) h;
  - error del reporte de vía: ε ~ N(0; 0,2) truncada a ±0,5.
- **Números aleatorios comunes:** la semilla de la réplica r es 42 + r en las cuatro estrategias.
- **Estadística:**
  - Friedman por escenario (α = 0,05, k = 4) con W de Kendall;
  - Wilcoxon por pares (6 comparaciones) con corrección de Holm y r de rango biserial;
  - modelo lineal mixto (valor ~ estrategia, intercepto aleatorio por réplica; efectos de E2, E2R y E3 frente a E1).
- **Indicadores:** el principal es el **valor recuperado**. El **índice de resiliencia IR** (ecuación 8) se reporta como **secundario**: integra el valor conservado a lo largo del horizonte, así que premia que el lote conserve valor *durante* el viaje aunque al final se pierda (§4.1).
- **Complementos:**
  - **frontera de desvío** (§4.5, resultado principal junto al factorial): Q0 ∈ {1; 0,90; 0,85; 0,80; 0,75} × duración del bloqueo ∈ {24, 36, 72, 120} h × 4 productos, con E1, E2, E2R y E3 en las dos semánticas del rechazo (30 réplicas, horizonte de 200 h);
  - campaña de confianza de 40 viajes (semilla 42, más 10 semillas de robustez), con A_n ex ante;
  - sensibilidad OAT;
  - E3 con confianza fija C ∈ {0,5; 0,75; 0,9; 1,0};
  - semántica del rechazo «contraria» (§4.6);
  - **extensiones activables** de `CLAUDE.md` §5.1 (§4.7) y **valor ponderado por escenario** (§4.1);
  - sensibilidad «lote recién cosechado», Q0 ~ U(0,95; 1,00) (§4.9).

### 3.3 Supuestos declarados

- τ_W = 1 h, I0 = 1 000 kg, τ_C = 5 viajes y C_0 = 0,5.
- Los rangos de incertidumbre de k_ref, Ea, Q0 y ε.
- El supervisor aplica la recomendación del agente.
- En E3, si el operador rechaza, **mantiene el destino original** («statu quo», desde T-46). La alternativa «contraria» se reporta como sensibilidad (§4.6).
- E3 invoca al agente como máximo una vez por hora mientras la alerta esté activa y δ = 0. Pide una **nueva decisión** si cambia la acción recomendada o el reporte de vía, **o si continuar ya no tiene valor y desviar sí**. Un **segundo rechazo consecutivo** de la misma recomendación pasa al supervisor (T-03, `CLAUDE.md` §6).
- **A_n ex ante (T-56):** la recomendación acierta si era la mejor **con la información que tenía el agente al recomendar**. La incertidumbre del reporte (ε) y de la cinética (z_k, z_E) se integra con una cuadratura determinista (`sim_core/acierto.py`). La definición anterior, ex post (con la duración real), se publica para comparar, pero ya no actualiza la confianza (`CLAUDE.md` §3.6; resuelve T-43).
- E2, E2R y E3 deciden con la cinética nominal; la dinámica del lote y los contrafactuales usan la muestreada (t34a2). El barrido `conocer_cinetica` mide lo que cuesta ese desconocimiento (§4.4).
- Las **extensiones** de §4.7 (inercia térmica, costo del desvío, capacidad de Pamplona, aceptación logística y correlación cinética) son supuestos nuevos, apagados en el caso principal. Con sus valores por defecto, los resultados son idénticos byte a byte a los del caso base.

## 4. Resultados

### 4.1 Diseño principal (2 400 corridas)

![Figura 3](figuras/fig3_valor_recuperado.png)

**Figura 3.** Valor recuperado medio (IC 95 %) por escenario, estrategia y producto.

**Hallazgo 1 — El desperdicio aparece solo en D3 y solo en E1.** E1 pierde el lote completo en el 26,7 % de las réplicas de fresa, el 6,7 % de res y el 70 % de pollo. E2, E2R y E3 tienen desperdicio 0 % en sus 60 celdas.

**Hallazgo 2 — D0 y D1 no generan decisiones; D2 y D4 solo en pollo (y D4 en res).** En D0 y D1 no hay alerta y las cuatro estrategias son idénticas réplica a réplica (Friedman χ² = 0, p = 1). En D2 y D4 ocurre lo mismo en fresa y lechuga y en D2 de res. En pollo D2 y D4 y en res D4, la calidad estimada de E2 baja del umbral de decisión (0,75) en algunas réplicas: E2 desvía, y E2R y E3 continúan, que es lo correcto.

**Tabla 3.** Escenarios D2 y D4 con decisiones de desvío.

| D2 y D4 con decisiones | E1 ≈ E2R ≈ E3 (%) | E2 (%) | Desvíos de E2 (innecesarios) | Friedman p | E2 vs E1: p_Holm |
|---|---|---|---|---|---|
| Pollo D2 | 92,0 | 88,1 | 16,7 % (100 %) | 0,003 | 0,375 |
| Pollo D4 | 88,7 | 80,7 | 33,3 % (100 %) | 1·10⁻⁶ | 0,012 |
| Res D4 | 91,7 | 90,1 | 6,7 % (100 %) | 0,112 | 1,0 |

*Nota.* En pollo D2, E1, E2R y E3 coinciden exactamente (92,0324 %). En T-58 diferían en la cuarta decimal (92,0244 % frente a 92,0247 %): era un artefacto del defecto numérico A, corregido en DL-09 (§4.11).

**Tabla 4.** Pérdida de calidad media de E1 en los escenarios sin pérdida del lote (pp).

| | D0 | D1 | D2 | D4 |
|---|---|---|---|---|
| Fresa | 2,6 | 3,4 | 5,5 | 4,1 |
| Lechuga | 0,9 | 1,2 | 1,9 | 2,0 |
| Carne de res | 2,1 | 2,8 | 4,5 | 7,0 |
| Pollo | 3,2 | 4,2 | 6,8 | 9,6 |

**Hallazgo 3 — En D3 hay un dilema real, y lo resuelve la información del reporte de vía.**

**Tabla 5.** Bloqueo total (D3): valor recuperado, desperdicio y desvíos.

| D3 | E1 (%) | E2 (%) | E2R (%) | E3 (%) | Desperdicio E1 | Desvíos E2 / E2R / E3 | Innecesarios E2 / E2R y E3 |
|---|---|---|---|---|---|---|---|
| Fresa | 62,3 | 68,9 | **78,3** | 78,1 | 26,7 % | 100 / 30 / 30 % | 73,3 / 11,1 % |
| Lechuga | **94,2** | 69,6 | **94,2** | **94,2** | 0 % | 100 / 0 / 0 % | 100 % / — |
| Carne de res | 81,5 | 69,1 | **85,8** | 85,8 | 6,7 % | 100 / 6,7 / 6,7 % | 93,3 / 0 % |
| Pollo | 24,6 | 68,6 | **71,2** | 71,0 | 70,0 % | 100 / 76,7 / 76,7 % | 30,0 / 8,7 % |

*Nota.* En negrita, el mayor valor medio de cada fila. Los intervalos de confianza están en `datos/factorial_celdas.csv`.

- **Qué hace E2:** con c = 0, la calidad estimada (7′) vale 0 y E2 desvía en cuanto empieza el bloqueo. Pamplona paga 0,70 × Q, y E2 recupera ≈ 69 % en todos los productos. Acierta cuando el lote que espera habría sido rechazado y desvía de más en el resto.
- **Qué hacen E2R y E3:** usan la duración reportada del cierre para estimar si el lote llegaría con Q ≥ 0,70, y recomiendan desviar solo cuando no llegaría. Desvían en las **mismas réplicas**: el 30 % en fresa, ninguna en lechuga, el 6,7 % en res y el 76,7 % en pollo.
- **Lo que aporta el humano:** nada en valor medio, y algo de costo. E3 nunca supera a E2R en una réplica. Pierde frente a ella en 7 réplicas de fresa, 2 de res y 7 de pollo (16 de 120), entre 0,4 y 1,4 pp, por dos causas:
  - **el tiempo de la decisión**: el supervisor decide 2 h después de la alerta sin respuesta del operador, o el operador tarda τ_H; E2R desvía en el instante de la recomendación;
  - **los rechazos**: el operador rechaza el desvío, y el segundo rechazo pasa al supervisor una o dos horas después (fresa r25, pollo r6 y r25, res r25).

  En valor medio, E3 − E2R es −0,23 pp en fresa, −0,16 en pollo, −0,04 en res y 0 en lechuga.
- **Cuándo pierde E2R frente a E2:** en 10 de 120 réplicas (6 de fresa, 1 de res y 3 de pollo). En 9, el reporte subestima el cierre o el lote está justo en el umbral: E2R primero espera y desvía tarde (a las 13–43 h), con 3,5–10,7 pp menos que E2 (por ejemplo, fresa r19: 58,2 frente a 68,9 %). En la otra (pollo r1), desvía 0,35 pp por debajo, porque su consulta horaria llega después del inicio del cierre. Es el costo de esperar con información incompleta, y E3 lo hereda.

**Estadística en D3** (valor recuperado; `datos/pruebas_friedman_wilcoxon.csv`, `datos/lmm_valor_recuperado.csv`):

**Tabla 6.** Pruebas estadísticas del valor recuperado en D3 (p_Holm sobre las 6 comparaciones; entre paréntesis, % de réplicas en que gana la primera).

| Producto | Friedman p (W) | E2 − E1 | E2R − E1 | E3 − E1 | E2R − E2 (información) | E3 − E2R (humano) |
|---|---|---|---|---|---|---|
| Fresa | 1,1·10⁻⁴ (0,23) | 0,685 (27 %) | **0,031** (27 %) | **0,031** (27 %) | **4·10⁻⁵** (70 %) | **0,031** (0 %) |
| Lechuga | < 10⁻¹⁰ (1,00) | **1·10⁻⁸** (0 %) | 1,0 (idénticas) | 1,0 (idénticas) | **1·10⁻⁸** (100 %) | 1,0 (idénticas) |
| Carne de res | < 10⁻¹⁰ (0,75) | **6·10⁻⁴** (7 %) | 1,0 (7 %) | 1,0 (7 %) | **4·10⁻⁸** (93 %) | 1,0 (0 %) |
| Pollo | 7·10⁻⁶ (0,29) | **1,2·10⁻⁴** (70 %) | **7·10⁻⁶** (70 %) | **7·10⁻⁶** (70 %) | 0,055 (23 %) | **0,047** (0 %) |

**Tabla 7.** Modelo lineal mixto en D3: efecto frente a E1 (pp; p).

| Producto | E2 | E2R | E3 |
|---|---|---|---|
| Fresa | +6,57 (0,13) | **+15,96 (2·10⁻⁴)** | **+15,73 (2·10⁻⁴)** |
| Lechuga | **−24,63 (< 0,001)** | 0,00 (1,0) | 0,00 (1,0) |
| Carne de res | **−12,37 (< 0,001)** | +4,33 (0,080) | +4,28 (0,083) |
| Pollo | **+44,07 (< 0,001)** | **+46,64 (< 0,001)** | **+46,48 (< 0,001)** |

- La W de Kendall es baja en fresa y pollo: el orden de las estrategias cambia de una réplica a otra. Cuando el lote llegaría aceptado, E1, E2R y E3 empatan arriba; cuando no, las tres adaptativas.
- En res, E2R y E3 frente a E1 no son significativas: solo 2 réplicas difieren (las 2 en que E1 pierde el lote), y el mínimo p exacto con 2 pares es 0,5.
- **E3 − E2R es significativo en fresa y pollo con un efecto pequeño:** E3 nunca gana, y pierde 0,2 pp en media. «Significativo» describe la consistencia del signo, no el tamaño.
- En los escenarios en que las estrategias son idénticas réplica a réplica (13 de las 20 filas), la varianza residual es nula y el modelo mixto **no publica p** (`CLAUDE.md` §7, FIX12).

**El índice de resiliencia (IR) es secundario y puede ordenar al revés.** En fresa D3, E2 recupera más valor que E1 (68,9 frente a 62,3 %), pero tiene menor IR (0,697 frente a 0,812). El IR integra P(t)/P0 en el horizonte de 72 h: E1 conserva valor en tránsito durante el bloqueo aunque al llegar se rechace, y E2 lo convierte pronto en 0,70 × Q. El IR mide cuánto valor se sostiene a lo largo del tiempo, no cuánto se cobra. Por eso el indicador principal es el valor recuperado, y el IR se reporta en `factorial_celdas.csv` como complemento.

**Valor ponderado por escenario** (`datos/valor_ponderado_escenarios.csv`; pesos supuestos, `CLAUDE.md` §5.1).

**Tabla 8.** Valor recuperado ponderado por escenario (%).

| Producto | Pesos | E1 | E2 | E2R | E3 |
|---|---|---|---|---|---|
| Fresa | uniformes | 88,8 | 90,1 | **92,0** | 91,9 |
| Fresa | ilustrativos | 94,4 | 94,7 | **95,1** | **95,1** |
| Lechuga | uniformes | **97,4** | 92,5 | **97,4** | **97,4** |
| Lechuga | ilustrativos | **98,3** | 97,1 | **98,3** | **98,3** |
| Carne de res | uniformes | 92,4 | 89,6 | **93,3** | **93,3** |
| Carne de res | ilustrativos | 95,6 | 94,8 | **95,8** | **95,8** |
| Pollo | uniformes | 79,3 | 85,8 | **88,6** | **88,6** |
| Pollo | ilustrativos | 91,0 | 91,9 | **93,4** | **93,3** |

*Nota.* Uniformes: 0,2 por escenario. Ilustrativos, sin datos de frecuencia: D0 0,50; D1 0,20; D2 0,15; D3 0,05; D4 0,10. Las frecuencias reales de cierre (INVÍAS) quedan como trabajo futuro.

- Con cualquiera de los dos juegos de pesos, **E2R y E3 son las mejores en los cuatro productos**, y la diferencia entre ellas no pasa de 0,05 pp.
- Con los pesos ilustrativos, en los que el bloqueo total es raro (5 %), las diferencias se reducen a 0,2–2,4 pp. **E2 queda por debajo de E1 en lechuga y res con cualquier juego de pesos:** sus falsas alarmas cuestan más de lo que salva.

![Figura 4](figuras/fig4_valor_conservado_fresa_d3.png)

**Figura 4.** Valor conservado P(t)/P0 en fresa, D3, réplica 0. E2 cae al valor de Pamplona al empezar el bloqueo. E2R y E3 continúan a Bucaramanga, igual que E1 (85,2 %): con el reporte, el lote llega aceptado. La nota de la figura se calcula con la corrida.

### 4.2 Confianza del operador (H3)

![Figura 5](figuras/fig5_confianza.png)

**Figura 5.** Evolución de C_n en 40 viajes de fresa. Las cruces marcan los viajes con alerta en que el agente se equivocó (ex ante).

- **Con A_n ex ante, el agente casi nunca se equivoca.** En los 431 viajes con alerta de las campañas (4 productos × 10 semillas × 40 viajes) falla en 4: uno en fresa (semilla 1042), dos en res (7042 y 9042) y uno en pollo (7042). Con la definición ex post fallaba en 19 (12 en fresa y 7 en pollo). La tasa de acierto ex ante es menor que 1 en 4 de las 40 campañas (mínimo 0,909).
- **Los errores ex post que ya no cuentan** son recomendaciones razonables con la información del momento: el reporte sobrestimó el cierre y desviar era lo que convenía con esa información.
- **Los errores ex ante nuevos** son recomendaciones de continuar con la calidad proyectada justo sobre el umbral: con la incertidumbre del reporte, desviar tenía mayor valor esperado. En res, esos viajes terminaron bien ex post: el lote llegó.
- **El nivel final de C ya no sigue a la tasa de acierto.** La correlación de Spearman entre tasa de acierto ex ante y C final es ρ = 0,17 (p = 0,28). La que sí es fuerte es con el número de viajes con alerta (ρ = 0,95; p < 10⁻¹⁹): C solo se actualiza en esos viajes y, como casi siempre acierta, sube con cada uno. C final de las 40 campañas: 0,665–0,983.
- Con la semilla 42 la campaña reportada no tiene errores (C final 0,899 en fresa, lechuga y res; 0,917 en pollo).

### 4.3 E3 con confianza fija

![Figura 6](figuras/fig6_e3_vs_confianza.png)

**Figura 6.** Valor recuperado de E3 según C fija (rechazo «statu quo», línea continua). La línea discontinua es D3 con rechazo «contraria».

**Tabla 15.** Valor recuperado de E3 en D3 según la confianza fija y la semántica del rechazo.

| D3, valor de E3 (%) | «Contraria» C = 0,5 | 0,75 | 0,9 | 1,0 | «Statu quo» (cualquier C) | E2R |
|---|---|---|---|---|---|---|
| Fresa | 73,7 | 74,5 | 75,9 | 78,1 | 78,1 | 78,3 |
| Lechuga | 90,2 | 92,6 | 93,4 | 94,2 | 94,2 | 94,2 |
| Carne de res | 81,0 | 82,0 | 83,4 | 85,8 | 85,8 | 85,8 |
| Pollo | 69,7 | 71,0 | 70,7 | 71,1 | 71,0–71,1 | 71,2 |

- **Con «statu quo», el valor de E3 prácticamente no depende de C** (amplitud ≤ 0,03 pp entre C = 0,5 y C = 1; `datos/e3_confianza_fija.csv`). Un rechazo mantiene el destino; si continuar lleva a pérdida, el agente vuelve a consultar y el segundo rechazo pasa al supervisor.
- **Ni siquiera con C = 1 E3 alcanza a E2R:** el operador que acepta todo sigue tardando τ_H, y el supervisor decide a las 2 h si no responde.
- **Con «contraria», C sí importa:** rechazar «continuar» desvía el lote sin necesidad, y E3 pierde hasta 4,4 pp en fresa y 4,8 pp en res con C = 0,5.

### 4.4 Sensibilidad OAT (`datos/sensibilidad_oat.json`)

Valores de fresa en D3 salvo que se indique otro producto.

**Tabla 12.** Sensibilidad OAT (E3; el barrido no incluye E2R).

| Parámetro | Rango | Efecto observado |
|---|---|---|
| α (precio de Pamplona) | 0,6 / 0,7 / 0,8 | El valor de E2 escala casi proporcionalmente (59,1 / 68,9 / 78,7 %). E3 cambia menos (75,4 / 78,1 / 80,7 %), porque solo desvía en una parte de las réplicas. |
| τ_H | 0,5 / 1,5 / 2,5 h | E3: 78,2 / 78,1 / 78,1 %, con un escalamiento del 30 / 37 / 100 %. |
| τ_C | 3 / 5 / 10 viajes | C tras 20 viajes: 0,74 / 0,66 / 0,59. |
| C_0 | 0,2 / 0,5 / 0,8 | C tras 20 viajes: 0,46 / 0,66 / 0,87. |
| Q_d | 0,70 / 0,75 / 0,80 / 0,85 | E2: 68,9–69,0 % (con c = 0 desvía con cualquier umbral). E3: 78,1 / 78,1 / 78,1 / 78,0 %. |
| Q_d (Q0 = 0,78 fijo) | 0,70 / 0,75 / 0,80 / 0,85 | E2 ≈ 69 %. E3: 68,5 / 68,5 / 68,4 / 68,4 %, a 0,35–0,60 pp de E2 con cualquier umbral. |
| Q0 fijo | 0,75 / 0,80 / 0,90 / 1,00 | E1: 0 / 11,7 / 84,3 / 84,3 %. E2 ≈ 69 % en todos. E3: 68,6 / 68,0 / 83,9 / 84,3 %. Es el efecto de umbral de la frontera (§4.5): el rango del caso principal, 0,80–0,90, queda justo sobre él. |
| ε (error del reporte) | −0,4 / 0 / +0,4 | **El más influyente para E3:** 78,0 / 80,5 / 72,5 % en fresa, 85,4 / 86,0 / 78,6 % en res y 66,1 / 72,0 / 68,5 % en pollo; la lechuga no cambia (94,2 %). Sobrestimar el cierre (+0,4) hace desviar lotes que habrían llegado; subestimarlo (−0,4), esperar lotes que se pierden. |
| τ_W | 0,5 / 1 / 2 h | En un caso forzado de pérdida (pollo, D3, E1, Q0 = 0,60) el desperdicio es 100 % en todos; el IR va de 0,435 a 0,452. |
| Cinética conocida (`conocer_cinetica`, D3 y D4) | nominal / la del lote | **Efecto pequeño:** E3 en D3 gana 0,6 pp en fresa (78,1 → 78,7 %) y 0,5 pp en pollo (71,0 → 71,5 %); E2 en D4 gana 0,69 pp en pollo y 0,81 pp en res (menos desvíos innecesarios). Sin efecto en lechuga. |
| dt | 0,125 / 0,25 / 0,5 h | Valor recuperado idéntico (85,2038 % en la corrida de prueba de fresa); el IR cambia en el 6.º decimal. |

Las cifras de E3 son las mismas que en T-46: E2R y A_n ex ante no cambian el barrido OAT.

### 4.5 Frontera de desvío: ¿cuándo conviene desviar y qué decide quién gana?

![Figura 7](figuras/fig7_frontera_desvio.png)

**Figura 7.** Valor recuperado según la calidad inicial y la duración del bloqueo (D3, 30 réplicas, horizonte de 200 h), con E1, E2, E2R y E3 en las dos semánticas del rechazo.

**Tabla 11.** Mejor estrategia por celda de la frontera (80 celdas: 4 productos × Q0 ∈ {0,75; 0,80; 0,85; 0,90; 1} × duración ∈ {24, 36, 72, 120} h; 30 réplicas por celda; E3 con rechazo «statu quo»).

| Mejor estrategia (valor medio) | Fresa | Lechuga | Res | Pollo | Total |
|---|---:|---:|---:|---:|---:|
| E1, E2R y E3 empatadas (continuar conviene y el reporte lo dice) | 5 | 14 | 8 | 3 | 30 |
| Solo E1 (continuar conviene; E2R y E3 desvían algún lote de más) | 3 | 3 | 0 | 2 | 8 |
| Solo E2 (desviar conviene; E2R y E3 esperan algún lote de más) | 8 | 3 | 9 | 10 | 30 |
| E2 y E2R empatadas (desviar conviene y el reporte lo dice) | 4 | 0 | 3 | 5 | 12 |

*Nota.* `datos/frontera_resumen.csv` y `datos/frontera_q0_duracion.csv`.

- **La frontera separa dos regiones.** Con lotes de buena calidad y cierres cortos, continuar conviene: E1 recupera 73–96 % y E2, que desvía siempre, se queda en 68,6–69,6 %. Con lotes de menor calidad o cierres largos, E1 pierde el lote entero (0 % en 38 celdas: fresa 12, lechuga 3, res 10, pollo 13) o una parte (res Q0 = 0,90 con 72 h: 31,3 %; res 0,80 con 36 h: 32,1 %; pollo 1 con 72 h: 2,3 %; pollo 0,85 con 36 h: 8,2 %), y desviar es lo mejor. La lechuga, la más estable, solo cruza la frontera con Q0 ≤ 0,80 y cierres de 72 h o más (0,80 con 120 h; 0,75 con 72 y 120 h).
- **E2R y E3 quedan cerca de la mejor estrategia en todas las celdas.** Donde continuar conviene (38 celdas), igualan a E1 en 30 y quedan 0,5–2,5 pp por debajo en 8, porque el reporte sobrestima algún cierre y desvían un lote que habría llegado. Donde desviar conviene (42 celdas), E2R queda entre 0 y 7,0 pp por debajo de E2 y E3 hasta 7,3 pp (máximo en pollo, Q0 = 1 con 72 h), porque esperan algún lote cuyo cierre el reporte subestimó. E2, en cambio, pierde 4–26 pp donde continuar conviene.
- **El humano nunca suma.** E3 − E2R va de 0 a −2,34 pp (máximo en res, Q0 = 0,80 con 36 h; −2,02 pp en res, 0,90 con 72 h). En esas dos celdas, E3 desperdicia el 3,33 % (un lote de 30): el operador rechazó el desvío y, cuando la regla de re-consulta volvió a abrir la decisión, el lote ya estaba por debajo del umbral de destino. Es el único desperdicio de E2, E2R y E3 en la frontera.
- **Con rechazo «contraria»**, E3 cambia entre −7,9 y +2,6 pp frente a «statu quo» (−1,7 pp en media; peor en 38 de 80 celdas) y no desperdicia en ninguna celda.
- **Errores del agente:** en las 2 400 corridas de E3 «statu quo» con recomendación, 17 son incorrectas ex ante y 44 ex post (E2R, las mismas cifras); con «contraria», 38 y 167.

**Lectura analítica.** Con α = 0,70 y Q_min,E = 0,70, desviar vale α·Q_P ≤ 0,70, mientras que continuar vale Q_arribo ≥ 0,70 si el lote se acepta. Por tanto, **continuar es óptimo siempre que el lote vaya a ser aceptado**, y la decisión se reduce a predecir si Q_arribo ≥ Q_min,E. E2 falla porque con c = 0 predice Q_arribo = 0 sin importar cuánto dure el cierre. E2R y E3 predicen con la duración reportada; aciertan casi siempre y fallan cuando el reporte se equivoca mucho o el lote está justo en el umbral (§4.8).

### 4.6 Semántica del rechazo: «statu quo» frente a «contraria»

`datos/e3_rechazo_contraria_vs_statu_quo.csv`. Es el factorial de E3 repetido con `simular(..., rechazo="contraria")`, con los mismos números aleatorios. Cada semántica tiene sus pruebas de Wilcoxon-Holm frente a E1, E2 y E2R del factorial.

**Tabla 13.** E3 en D3 con rechazo «statu quo» y «contraria».

| D3 | E3 «statu quo» (%) | E3 «contraria» (%) | E2R (%) | Desvíos sq / c | «Contraria» vs E1: p_Holm | «Contraria» vs E2R: p_Holm (% gana E3) |
|---|---|---|---|---|---|---|
| Fresa | 78,1 | 73,7 | 78,3 | 30,0 / 53,3 % | 0,209 | 0,012 (3 %) |
| Lechuga | 94,2 | 90,2 | 94,2 | 0 / 16,7 % | 0,188 | 0,188 (0 %) |
| Carne de res | 85,8 | 81,0 | 85,8 | 6,7 / 30,0 % | 1,0 | 0,035 (3 %) |
| Pollo | 71,0 | 69,7 | 71,2 | 76,7 / 86,7 % | 2·10⁻⁵ | 0,082 (3 %) |

- **«Statu quo» es mejor para E3 en los cuatro productos** (1,3–4,8 pp en D3): rechazar «continuar» ya no desvía un lote que habría llegado. Con «contraria», en fresa E3 sigue por encima de E1 en media (73,7 frente a 62,3 %), pero la diferencia deja de ser significativa.
- **Con «contraria», el humano cuesta más:** E3 queda 4–5 pp por debajo de E2R en fresa, lechuga y res. Con cualquiera de las dos semánticas, el operador simulado no mejora la recomendación del agente.
- Fuera de D3, las dos semánticas solo difieren en pollo D2 (92,0 frente a 91,2 %) y D4 (88,7 frente a 87,8 %).
- **Conclusión de sensibilidad:** la semántica del rechazo cambia la magnitud del costo del humano (de 0,2 a 5 pp en D3) y, en fresa, decide si E3 supera a E1 de forma significativa. Debe fijarse con evidencia de las sesiones con operadores (protocolo HITL §8).

### 4.7 Extensiones activables (`datos/sensibilidad_extensiones.csv`)

Cada extensión se activa sola, con el resto apagado, en los escenarios donde actúa (`CLAUDE.md` §5.1). Son supuestos nuevos, no parte del caso base.

**Tabla 14.** Efecto de cada extensión en el valor recuperado (pp frente al caso base; entre paréntesis, desperdicio con la extensión).

| Extensión (valor) | Escenario | E1 | E2 | E2R | E3 |
|---|---|---|---|---|---|
| Inercia térmica (τ_T = 3 h) | D4 | +0,7 a +4,1 | +0,7 a **+12,0** | +0,7 a +4,1 | +0,7 a +4,1 |
| Costo del desvío (0,05 + 0,001/km) | D3 | 0 | −6,5 | −0,6 a −5,0 | −0,6 a −5,0 |
| Capacidad de Pamplona (600 kg) | D3 | 0 | −27,4 a −27,8 (40 %) | fresa −7,5 (12 %); res −1,7 (2,7 %); pollo −20,9 (30,7 %) | fresa −7,5; res −1,7; pollo −20,8 (mismo desperdicio) |
| Aceptación logística (β = 10) | D3 | 0 | 0 | 0 | +0,01 a +0,03 |
| Correlación cinética (ρ = 0,8) | D4 | −0,01 a −0,04 | −0,04 a +0,46 | −0,01 a −0,04 | −0,01 a −0,04 |

*Nota.* Rangos sobre los productos afectados; la lechuga no cambia con el costo ni con la capacidad en E2R y E3, porque no desvía. Detalle por producto en `datos/sensibilidad_extensiones.csv`.

- **Inercia térmica:** con una carga que tarda 3 h en calentarse, la falla de frío de 8 h cuesta menos a todas las estrategias, y **desaparecen las falsas alarmas de E2 en D4** (res y pollo): E2 iguala a E1 (pollo: 80,7 → 92,7 %). El escalón instantáneo del caso base exagera el daño de D4 y las alarmas de la regla.
- **Costo del desvío:** resta a cada estrategia en proporción a sus desvíos. E2, que desvía siempre, pierde 6,5 pp; E2R y E3 desvían las mismas réplicas que sin costo, porque cuando recomiendan desviar el lote no llegaría aceptado y continuar vale 0. El orden de las estrategias no cambia.
- **Capacidad de Pamplona:** es la extensión con más efecto. Con un mayorista que compra 600 kg, **E2 desperdicia el 40 % del lote en D3** y E2R y E3 empiezan a desperdiciar (30,7 % en pollo). Aun así, en pollo E2R (50,3 %) sigue muy por encima de E1 (24,6 %). Desviar a un mercado pequeño conviene solo si el lote se perdería entero.
- **Aceptación logística:** que el operador acepte más cuando la diferencia de valor es grande casi no cambia nada (≤ 0,03 pp), porque con «statu quo» el escalamiento ya corrige los rechazos.
- **Correlación cinética:** efecto despreciable (≤ 0,05 pp salvo E2 en pollo D4, +0,46 pp).
- **Ninguna extensión cambia la lectura de H1–H3.** Las dos que más mueven las cifras (inercia térmica y capacidad) hacen falta datos reales para fijarlas: la masa térmica del furgón y la demanda del mayorista.

### 4.8 Errores del agente: ex ante frente a ex post

**Tabla 9.** Recomendaciones incorrectas del agente según la definición de A_n.

| Conjunto | Con recomendación | Incorrectas ex ante | Incorrectas ex post |
|---|---:|---:|---:|
| Diseño principal (E3, 4 productos × 5 escenarios × 30 réplicas) | 137 | **1**: fresa/D3/r28 | 3: fresa/D3/r29, pollo/D3/r28 y r29 |
| Campañas de confianza (4 productos × 10 semillas × 40 viajes) | 431 viajes | **4**: fresa 1, res 2, pollo 1 | 19: fresa 12, pollo 7 |
| Frontera de desvío (E3 «statu quo») | 2 400 | **17** | 44 |

- **Los tres errores ex post del diseño dejan de serlo.** En los tres, el reporte sobrestimó el cierre (ε = +0,37 a +0,43) y el agente recomendó desviar. Con la información que tenía, desviar era lo que convenía.
- **El error ex ante nuevo, fresa/D3/r28,** es lo contrario. El agente recomendó continuar con una calidad proyectada de 0,714, apenas sobre el umbral de 0,70 (valor esperado de continuar 0,714 frente a 0,617 de desviar). Promediando la incertidumbre del reporte y de la cinética, continuar tenía una probabilidad alta de llegar por debajo de 0,70, y desviar valía más. El lote llegó (85,6 % de valor), así que ex post fue un acierto.
- **Qué significa:** la regla del agente usa una estimación puntual. Cerca del umbral, una regla que integre la incertidumbre (la misma cuadratura de A_n) decidiría mejor ex ante. Queda como mejora del agente, no aplicada: cambiaría E2R y E3.

### 4.9 Sensibilidad «lote recién cosechado» (`sensibilidad/q0_095_100/`)

Con Q0 ~ U(0,95; 1,00) (rango usado hasta T-36), **el diseño no tiene dilema**: E1 no pierde ningún lote en ningún escenario y ninguna estrategia desperdicia.

- **D3:** E1, E2R y E3 recuperan lo mismo en fresa (84,3 %), lechuga (94,2 %) y res (87,1 %); en pollo, E2R y E3 quedan 0,3 pp por debajo de E1 (80,6 y 80,5 frente a 80,9 %), porque desvían sin necesidad un lote de 30 (3,3 %).
- **E2 desvía todos los lotes en D3** y todos esos desvíos son innecesarios: recupera 68,6–69,6 %, de 12 a 25 pp menos que E1.
- **Lectura:** el resultado del caso principal (la información del reporte decide; el humano no suma) depende de que haya un dilema real. Con un lote recién cosechado, la única diferencia relevante es el exceso de desvío de E2.

Con rechazo «contraria» (`sensibilidad/q0_095_100_rechazo_contraria/`) la lectura es la misma; los datos ya no reproducen byte a byte la evidencia de T-36, porque incluyen E2R y A_n ex ante (§4.10).

### 4.10 Qué cambió respecto a la versión del 2026-11-26 (T-46) y por qué

**Tabla 10.** Cambios respecto a la versión del 2026-11-26 y su efecto.

| Cambio | Causa | Efecto en las conclusiones |
|---|---|---|
| E2R en el diseño principal (4 estrategias; Friedman k = 4 y 6 pares con Holm) | T-56: separar el valor de la información del valor del humano | **Cambia la lectura de H2.** La ventaja de E3 sobre E2 la explica el reporte de vía; el humano resta 0–0,23 pp en media. |
| A_n ex ante; el ex post se publica para comparar | T-56, resuelve T-43: el operador solo puede aprender de lo que puede observar | **Cambia la lectura de H3.** El agente acierta casi siempre y C deja de seguir a la tasa de acierto. Las cifras de las campañas cambian; las del factorial, no (A_n no afecta a la dinámica de una corrida). |
| Extensiones activables y valor ponderado | T-57 | Nuevas sensibilidades (§4.7) y la tabla 8. El caso principal no cambia. |
| Frontera ampliada: 5 niveles de Q0 (con 0,85) × 4 duraciones (con 24 h), con E2R | T-58 | La frontera pasa a ser resultado principal (§4.5). |
| IR como indicador secundario y vida útil remanente en la web | T-58 | Se explica por qué el IR puede ordenar al revés que el valor recuperado (§4.1). |

**Lo que no cambió:** E1, E2 y E3 del factorial dan las mismas cifras que en T-46 (las nuevas columnas y filas son las de E2R), salvo los p-valores de Holm, que ahora corrigen sobre 6 comparaciones en lugar de 3.

**La evidencia de T-36 ya no se reproduce byte a byte** con `--q0-recien-cosechado --rechazo contraria`: los CSV incluyen E2R y las columnas nuevas, y las campañas usan A_n ex ante. Las cifras de E1, E2 y E3 del factorial siguen siendo las mismas. La evidencia se conserva tal como se publicó en `evidencia/q0_095_100_rechazo_contraria/`.

### 4.11 Qué cambió con la corrección de los defectos A y B (DL-09, 2026-12-08)

La verificación numérica ampliada (`docs/02_modelo_matematico/verificacion_numerica.md`) encontró dos defectos del integrador, que se corrigieron antes de regenerar todos los resultados:

- **Defecto A:** dentro de un paso de RK4, las etapas intermedias podían evaluar la capacidad de la vía c(t) del lado equivocado de Pamplona (km 80) cuando el camión cruzaba ese punto durante el paso. Ahora el régimen de la vía se fija para cada subintervalo suave y el cruce de L_P es un evento.
- **Defecto B:** el índice de resiliencia (8) integraba con el trapecio a través del salto que produce el desvío (p_dest pasa de 1 a α). Ahora usa el límite por la izquierda en ese instante.

Las cinco pruebas que documentaban los defectos como fallos esperados (xfail) pasan, y la malla completa de convergencia (dt, dt/2 y dt/4 en los cinco escenarios) queda por debajo del 1 % exigido.

**Tabla 10b.** Efecto en los resultados (comparación celda a celda con T-58, `scripts/comparar_resultados.py`).

| Resultado | Cambio |
|---|---|
| Valor recuperado (factorial, 80 celdas) | Solo D1 y D2: +0,001 a +0,008 pp (media +0,003 en D1 y +0,006 en D2). D0, D3 y D4 idénticos |
| IR | Hasta 0,0003 en el factorial y 0,00018 en la frontera (defecto B) |
| Desperdicio, destinos, % de desvíos y de desvíos innecesarios | Sin cambios en ninguna celda |
| Orden de las estrategias | Un solo cambio: en pollo D2, E1 pasa a empatar con E2R y E3 (antes 0,0003 pp por debajo) |
| Pruebas de Friedman y Wilcoxon | Solo pollo D2: χ² 13,9 → 15,0 (p 0,0030 → 0,0018); E2R–E1 y E3–E1 dejan de tener una réplica a favor de E2R/E3 (3,33 % → 0 %). Ningún p de Holm cambia |
| Modelo lineal mixto | Ninguna conclusión cambia (0 cambios de significación a α = 0,05) |
| Frontera Q0 × duración | Solo el IR; valor recuperado, desperdicio, desvíos y errores del agente idénticos |
| Campañas de confianza | Idénticas |
| Sensibilidad «lote recién cosechado» (ambas semánticas) | Mismo patrón: hasta +0,008 pp en D1/D2; ninguna prueba estadística cambia |

**Lectura.** Ninguna conclusión sobre E1, E2, E2R y E3 cambia (§5 y §7 se mantienen). La única diferencia cualitativa es que la «ventaja» mínima de E2R y E3 sobre E1 en pollo D2 desaparece: era numérica, no del modelo. Ningún parámetro se modificó para obtener estas cifras.

## 5. Discusión

1. **Escala temporal y margen de calidad.** Con cadena de frío a 4 °C, las disrupciones sin bloqueo total le cuestan al lote de E1 entre 0,9 y 9,6 pp de calidad (§4.1). Que el bloqueo total baste para que el lote sea rechazado depende del margen con que sale: con Q0 = 0,80–0,90, D3 deja a la fresa, la res y el pollo cerca o por debajo de Q_min,E = 0,70; con Q0 ≥ 0,95 (§4.9), no. El desvío solo tiene valor cuando ese margen es estrecho, el bloqueo es muy largo o el producto es muy sensible (pollo). Esto coincide con Zomer y Bhoraskar (2021): redirigir a mercados locales rara vez aumenta el valor neto, salvo con mucha proporción de producto vulnerable.
2. **Por qué falla la regla de I4.0.** No es por velocidad sino por **información**. Q_est (7′) extrapola la capacidad instantánea y con c = 0 da una calidad de arribo nula, así que E2 desvía todos los lotes en D3. E2R, que es igual de automática pero lee el reporte de vía, no comete ese error. Es el mecanismo de desuso por falsas alarmas de Parasuraman y Riley (1997): las falsas alarmas vienen de la información, no de la automatización.
3. **Qué aporta el humano en este modelo.** Nada en valor, y un costo pequeño en tiempo. El operador simulado acepta con probabilidad C o tarda τ_H, y el supervisor aplica la recomendación del agente; ninguno sabe más que el agente. En este diseño, el humano solo puede retrasar o confirmar la recomendación. Para que aporte valor, el operador tendría que tener información que el agente no tiene (por ejemplo, saber que el reporte suele exagerar). Eso no está modelado y es lo que deberían medir las sesiones con operadores (protocolo HITL §8). La lectura honesta es: **la mejora de la Industria 5.0 frente a la 4.0 en este modelo viene del reporte de vía, y el humano aporta supervisión, no valor.**
4. **Decidir con la cinética nominal cuesta poco** (§4.4). Con ±10 % de incertidumbre en k_ref y Ea, las decisiones dependen sobre todo del reporte de vía y del umbral de aceptación.
5. **Hipótesis.**
   - **H1: apoyo parcial en el diseño principal, solo en D3.**
     - E2R y E3 recuperan más valor que E1 en fresa (+16,0 y +15,7 pp en el modelo mixto, p = 2·10⁻⁴) y en pollo (+46,6 y +46,5 pp, p < 0,001). En res la diferencia es de +4,3 pp y no significativa, y en lechuga son iguales.
     - E2 recupera más que E1 solo en pollo (+44,1 pp). En lechuga (−24,6 pp) y res (−12,4 pp) recupera menos, y en fresa no difiere de forma significativa.
     - Las tres adaptativas desperdician menos que E1 en fresa, res y pollo. En el retraso severo (D2) no hay diferencias de desperdicio.
     - En la frontera de desvío, E1 pierde todo o parte del lote en 42 de 80 celdas, donde las tres adaptativas la superan. En las 38 restantes, E2R y E3 igualan a E1 en 30 y quedan 0,5–2,5 pp por debajo en 8 (desvíos de más por el error del reporte), y E2 cede 4–26 pp.
   - **H2: la primera parte se confirma, pero la explica la información; la segunda se observa como costo de tiempo.**
     - E3 supera a E2 donde la regla desvía de más: en D3, en el 100 % de las réplicas de lechuga, el 93 % de res y el 70 % de fresa; en pollo D2 y D4, en todas las réplicas en que E2 desvía. **E2R logra lo mismo sin humano**, así que esta ventaja es de la información.
     - E3 queda por debajo de E2R en 16 de 120 réplicas de D3, y la diferencia es significativa en fresa y pollo (p_Holm = 0,031 y 0,047), con 0,2 pp en media. El costo de esperar al humano existe, aunque la ventana de desvío no llega a cerrarse: E3 no desperdicia.
     - H2, tal como se formuló («E3 frente a E2 depende del escenario»), se sostiene en lo descriptivo. Con E2R, la lectura cambia: **E3 ≥ E2R no se cumple en ninguna celda**; donde difieren, gana E2R.
   - **H3: no contrastable con A_n ex ante en este diseño.**
     - El agente acierta en 427 de 431 viajes, así que la tasa de acierto casi no varía, y la confianza final depende del número de viajes con alerta, no del acierto.
     - Para contrastar H3 haría falta un agente que se equivoque con más frecuencia (por ejemplo, el LLM real, que en T-49 recomendó desviar siempre) o reportes de vía con más error. Queda como trabajo futuro (T-44).

## 6. Limitaciones y desviaciones conocidas

**Tabla 11.** Limitaciones y desviaciones conocidas.

| # | Limitación | Efecto | Acción |
|---|---|---|---|
| L1 | E2R y E3 usan el **agente sustituto**, no un LLM. La calibración con un LLM real (T-49, `gemini-3.1-flash-lite`, 15 casos estratificados) dio un acuerdo de 7/15 (47 %) y κ = 0, por debajo del 80 % fijado: el LLM recomendó desviar en todos los casos porque no usó la calidad proyectada con el reporte. Es un hallazgo, no un fallo del software. Costo real USD 0 (nivel gratuito; con precios de pago, USD 0,0074). Hay una segunda calibración preregistrada con `gemini-4-carbon` (commit `42516ab`, `docs/03_arquitectura_hitl/calibracion_agente.md` §7), **no ejecutada** porque requiere facturación (unos USD 0,46, el doble desde el 1-dic-2026). | Los resultados de E3 son de la regla de valor esperado, no de un LLM | T-52 |
| L3 | La semántica del rechazo es un supuesto («statu quo» de base, «contraria» como sensibilidad, §4.6). El documento de ajustes repite la recomendación rechazada **siempre**; aquí solo si se cumple una condición de nueva decisión (`CLAUDE.md` §6). | Cambia E3 en D3 (§4.6) | Calibrar con las sesiones (protocolo HITL §8) |
| L4 | El operador simulado no sabe más que el agente: acepta con probabilidad C o tarda τ_H. | E3 no puede superar a E2R (§5, punto 3) | Medir en las sesiones si los operadores aportan información propia |
| L5 | ~~No se modela el costo del desvío.~~ **Extensión activable** (T-57, §4.7): costo fijo y por km de regreso, que el agente conoce. Sigue apagada en el caso principal, porque la propuesta no lo incluye. | Con el costo activo, E2 pierde más y E2R/E3 desvían menos (§4.7) | Fijar el costo con datos de transporte reales |
| L6 | Contraste con Vensim **no realizado**. Ya existe el modo nominal (`simular(..., nominal=True)`) y una prueba que se activa al aparecer `tests/fixtures/vensim/referencia_vensim_nominal.csv`. El modelo de Simulink (T-59) **no se ha ejecutado**: el script se escribió sin acceso a MATLAB. | La validación externa queda pendiente | `docs/02_modelo_matematico/guia_vensim.md` §6 y `scripts/simulink/README.md` |
| L7 | Varios parámetros difieren del documento de ajustes: k_ref ±20 % uniforme, Ea U(32; 70,6) kJ/mol, error del reporte log-normal con σ = 0,3, C_0 = 0,7 ~ U(0,5; 0,9), y el operador que solo decide cuando el agente recomienda desviar. | k_ref y el error del reporte mueven los resultados de D3 | Decisión del equipo con el docente |
| L8 | Calidad como índice único y aceptación con umbral duro (0,70 / 0,50). | Produce el efecto de umbral de E1 | Discutir aceptación parcial o precio por calidad |
| L9 | Revisión PRISMA y sesiones con operadores **no ejecutadas**. | El estado del arte es preliminar; τ_H, C_0 y el rechazo siguen como supuestos | Fase 1 y Fase 4 |
| L11 | Las sesiones piloto con personas reales **requieren facturación activa** en el proveedor del asistente de la Sala, porque en el nivel gratuito de Gemini el proveedor puede usar las preguntas de los participantes para mejorar sus productos. | Mientras no se active, el asistente con LLM no debe usarse con participantes (sí en modo sin IA) | Activar la facturación antes de las sesiones |
| L12 | Del lote 5 de Codex, B1 se corrigió en T-55 y B2, I1, I3–I7, I11, M1–M3 y M8 en el programa de consolidación (2026-12-08; `auditoria/revisiones/2026-12-08_resoluciones_lote5_codigo.md`). El E2E S-01 a S-07 se actualizó a las sesiones y se ejecutó en local. Falta la revisión externa de esas correcciones. | No afectan a los resultados publicados | Auditoría externa del lote de consolidación |
| L13 | Los pesos de los escenarios (§4.1) son ilustrativos, sin datos de frecuencia de cierres. | El valor ponderado solo resume | Datos de INVÍAS (trabajo futuro) |

L2 y L10 se resolvieron en versiones anteriores (decisión única por viaje y re-consulta tras un rechazo, T-03).

## 7. Conclusiones

1. El modelo es numéricamente sólido. Supera las 547 pruebas que se ejecutan por defecto (de 556; las omitidas son la malla completa de convergencia, que pasa aparte con 123 casos, y el contraste con Vensim, que espera su CSV): balance de masa, condiciones extremas, vida útil de la literatura, convergencia con dt, dt/2 y dt/4, referencia independiente con `solve_ivp` y reproducibilidad exacta. La ecuación (7′) elimina la división por cero. Dos defectos menores del integrador encontrados en la verificación ampliada se corrigieron antes de regenerar los resultados (§4.11).
2. Con un lote que sale con 80–90 % de calidad, **el bloqueo total del corredor (D3) amenaza la aceptación del lote** en fresa, res y pollo. Esperar (E1) lo pierde en el 7–70 % de las réplicas. Los retrasos y la falla de frío no lo amenazan, pero sí provocan falsas alarmas de la regla automática en pollo y res.
3. La regla automática de Industria 4.0 (E2) **no pierde ningún lote, pero desvía de más**: todos los lotes en D3, aunque en lechuga y res casi ninguno lo necesitaba.
4. **La información del reporte de vía es lo que mejora la decisión.** Con ella, la regla automática (E2R) y la colaboración humano–IA (E3) escogen por lote: recuperan el mayor valor medio en D3 en fresa, res y pollo, igualan a la mejor en lechuga y no desperdician. En la frontera de desvío (80 celdas) quedan a 7,3 pp o menos de la mejor estrategia en todas, mientras E1 pierde el lote entero en 38 y E2 cede 4–26 pp en las 38 donde continuar convenía.
5. **En este modelo, el humano no añade valor:** E3 queda entre 0 y 0,23 pp por debajo de E2R, por el tiempo de la decisión y los rechazos. Su papel es de supervisión. Si los operadores reales aportaran información que el agente no tiene, eso tendría que medirse en las sesiones.
6. La recomendación para un sistema real tiene tres partes:
   - estimar la **probabilidad de aceptación en destino** con la duración reportada del cierre, en lugar de la capacidad instantánea, y mostrarla junto con la **vida útil remanente** y los dos valores esperados;
   - integrar la incertidumbre del reporte en la recomendación cerca del umbral (§4.8);
   - **volver a consultar** cuando un rechazo deje el lote camino de una pérdida segura, y escalar si el operador insiste (implementado en el simulador, T-03; queda por validar con operadores).
7. La calidad del reporte de vía es la variable de diseño más importante para E2R y E3 (§4.4).

## 8. Trabajo pendiente antes de publicar

- [x] Corregir L2 y parametrizar L3 en `sim_core`, y volver a correr la exploración.
- [x] Resolver L10 (nueva consulta tras un rechazo) (T-03 y T-36).
- [x] Muestrear la incertidumbre cinética (t34b) y regenerar todos los datos (T-36).
- [x] Adoptar Q0 ~ U(0,80; 0,90) y rechazo «statu quo» como caso principal y regenerar (T-46).
- [x] Decidir la definición de A_n: ex ante (T-43, resuelta en T-56).
- [x] Separar el valor de la información del valor del humano con E2R (T-56).
- [x] Extensiones activables y valor ponderado (T-57); regeneración con E2R y frontera ampliada (T-58).
- [ ] Campañas de confianza con un agente que se equivoque más, para contrastar H3 (T-44).
- [ ] Decidir con el docente los demás parámetros que difieren del documento de ajustes (L7).
- [ ] T-52: segunda calibración preregistrada con `gemini-4-carbon` (requiere facturación).
- [ ] Activar la facturación del proveedor antes de las sesiones piloto (L11). Los hallazgos del lote 5 (L12) ya están corregidos y pendientes de revisión externa.
- [ ] Ejecutar el script de Simulink en un equipo con MATLAB y versionar la figura (T-59).
- [ ] Construir el modelo en Vensim y hacer el contraste nominal de E1 y E2.
- [ ] Ejecutar la búsqueda PRISMA y completar el estado del arte.
- [ ] Hacer las sesiones de operador para calibrar τ_H, C_0 y la semántica del rechazo, y medir si el operador aporta información propia.
- [ ] Datos de frecuencia de cierres del corredor (INVÍAS) para los pesos de los escenarios.

## 9. Reproducibilidad

```bash
# Windows (PowerShell) o WSL con el Python de Windows
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.lock          # versiones fijadas (T-15)
.venv\Scripts\python -m pytest -q                                 # 556 pruebas: 547 aprobadas y 9 omitidas (malla completa y Vensim)
.venv\Scripts\python scripts\correr_experimentos.py              # ≈ 23 min: web/public/data + datos/ + figuras 3–6
.venv\Scripts\python scripts\explorar_frontera.py                # 12 000 corridas; varias decenas de minutos: datos/frontera_*.csv + figura 7
.venv\Scripts\python scripts\correr_experimentos.py --q0-recien-cosechado                      # sensibilidad/q0_095_100/
.venv\Scripts\python scripts\correr_experimentos.py --q0-recien-cosechado --rechazo contraria  # sensibilidad/q0_095_100_rechazo_contraria/
```

Los metadatos de la ejecución (fecha, commit, si el árbol de git estaba limpio, versiones de Python, NumPy, SciPy, pandas, statsmodels y Matplotlib, semilla, rango de Q0 y semántica del rechazo) están en `datos/metadatos.json`. Con las versiones de `requirements.lock` y la misma semilla, las pruebas de reproducibilidad verifican que una corrida da resultados idénticos byte a byte.

## Referencias

<!-- La lista se genera con scripts/generar_documentos.py a partir de docs/05_entregables/fuentes/referencias.md, con las obras citadas en este documento. -->
