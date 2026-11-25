# Informe final de investigación

**Modelo de simulación para la resiliencia operativa: estrategias de desvío inteligente de productos perecederos bajo el enfoque de la Industria 5.0**

Semillero GIDAC · Grupo de Investigación Automatización y Control (A&C) · Facultad de Ingenierías y Arquitecturas · Sede Villa del Rosario
Docente: Jesus Enrique Duran

> **Estado del documento:** borrador para revisión del docente.
> - Los **resultados numéricos son reales**. Provienen de `scripts/correr_experimentos.py` y `scripts/explorar_frontera.py`, regenerados el 2026-11-25 (T-36) desde un árbol limpio en `fde365e`, con semilla base 42, 30 réplicas y `usar_llm=false`. Incluyen las solicitudes 2–6 del tablero (E3 reevalúa cada hora, rechazo parametrizado, calibración estratificada, modo nominal y sensibilidad de Q_d en D3) y las correcciones de la auditoría que afectan a los resultados: semilla canónica 42 + r (T-02), re-consulta de E3 y escalamiento al segundo rechazo (T-03), muestreo de la incertidumbre cinética (t34b) y p = `null` en las pruebas degeneradas (T-10, FIX12).
> - **Qué cambió respecto a la versión del 2026-11-20 y por qué:** §4.7 y `auditoria/revisiones/T-36_comparativa.md`.
> - Las secciones que dependen de trabajo **no ejecutado todavía** están marcadas: búsqueda PRISMA, calibración con un LLM real, contraste con Vensim y sesiones con operadores.
> - Los datos están en `datos/` y las figuras en `figuras/`.

---

## Resumen

Se desarrolló un modelo de dinámica de sistemas del transporte refrigerado de un lote perecedero por el corredor Cúcuta–Pamplona–Bucaramanga (200 km). El modelo usa:
- calidad con cinética de primer orden y dependencia de Arrhenius;
- capacidad de la vía variable;
- la opción de desviar el lote a un mayorista de Pamplona (km 80), que paga el 70 % del precio.

Se compararon tres estrategias:
- **E1**, rígida;
- **E2**, desvío automático por reglas (Industria 4.0);
- **E3**, desvío colaborativo humano–IA (Industria 5.0), con un agente sustituto por reglas en lugar del LLM.

Se evaluaron cinco escenarios de disrupción y cuatro productos (fresa, lechuga, carne de res y pollo), con 30 réplicas Monte Carlo y números aleatorios comunes: **1 800 corridas** en total.

**Resultados principales**
- Con los parámetros de la propuesta **no hubo desperdicio en ninguna corrida**. La escala temporal de la degradación a 4 °C (vida útil de 5,8–20,8 días) es un orden de magnitud mayor que la de las disrupciones (8–45 h).
- Solo el bloqueo total (D3) diferencia las estrategias.
- En D3, E2 desvía el 100 % de los lotes **sin necesidad** y pierde 12–25 puntos de valor recuperado frente a E1 (Wilcoxon-Holm p < 10⁻⁷, r = 1,0).
- E3 supera a E2 en el 80–83 % de las réplicas. No supera a E1: con la semántica de rechazo "statu quo" lo **iguala** en tres de los cuatro productos.
- **H1 se rechaza** en el diseño principal; tiene apoyo descriptivo en la exploración (31 de 48 celdas, §4.5). **H2 se sostiene parcialmente:** la brecha de rendimiento entre E3 y E2 se observa, pero el cierre de la ventana de desvío por el retardo humano no. **H3 no está contrastada:** el agente se equivocó ex post en 1 de las 120 corridas del diseño con recomendación y en ninguno de los 384 viajes con alerta de las campañas, así que la tasa de acierto no varía lo suficiente (§4.8).

Una exploración adicional, fuera del diseño, muestra dónde cambia la conclusión. En 28 de 48 combinaciones de calidad inicial y duración del bloqueo, E1 pierde el lote completo:
- E2 recupera ≈ 69 %;
- E3 recupera 64–70 % con las dos semánticas del rechazo, sin desperdicio, a 0,4–0,7 pp de media de E2.

E3 desvía en todas esas réplicas porque, tras un rechazo, el agente vuelve a consultar cuando continuar ya lleva a pérdida y un segundo rechazo pasa al supervisor (T-03). La pequeña brecha que queda frente a E2 es el tiempo que tarda la decisión. El valor del desvío depende de predecir **si el lote será aceptado en destino**, no de un umbral de calidad estimada con la capacidad instantánea de la vía.

---

## 1. Introducción y objetivos

En Colombia se pierden o desperdician 9,76 millones de toneladas de alimentos al año. Las frutas y hortalizas aportan el 62 % de esa pérdida y la distribución el 20,6 % (DNP, 2024). El corredor Cúcuta–Pamplona–Bucaramanga registra cierres por deslizamientos en el tramo Pamplona–Bucaramanga (Vanguardia, 2024) y bloqueos de más de 30 h (El Tiempo, 2023).

**Pregunta:** ¿de qué manera las estrategias de desvío inteligente basadas en la colaboración humano-máquina mejoran la resiliencia operativa y reducen el desperdicio frente a disrupciones logísticas?

| Objetivo específico | Producto | Estado |
|---|---|---|
| OE1 Fundamentación teórica (PRISMA 2020) | `docs/01_revision_prisma/` | Protocolo, registros y matrices listos; **búsqueda por ejecutar** |
| OE2 Modelo conceptual y matemático | `docs/02_modelo_matematico/` | Completo; **contraste con Vensim pendiente** |
| OE3 Arquitectura tecnológica | `docs/03_arquitectura_hitl/arquitectura_tecnologica.md` | Completo (propuesta y emulación) |
| OE4 Esquema humano-máquina | `docs/03_arquitectura_hitl/protocolo_hitl.md` | Completo; **sesiones por realizar** |
| OE5 Simulación híbrida | `sim_core/` (303 pruebas: 302 aprobadas y 1 omitida hasta tener el CSV de Vensim) | Completo con agente sustituto; **calibración con LLM pendiente** |
| OE6 Evaluación de la resiliencia | este informe | Completo para el diseño 3 × 5 × 30 × 4 |

## 2. Estado del arte (preliminar)

> Síntesis basada en los antecedentes que ya cita la propuesta (`docs/01_revision_prisma/matriz_vacios.md`). Se reemplaza por la síntesis PRISMA cuando se ejecute el protocolo.

- **Dinámica de sistemas para perecederos.** Paredes Rodríguez y Salazar Ramos (2017) muestran el efecto del deterioro en una cadena colombiana de papaya. Esteso et al. (2023) comparan estrategias proactivas ante disrupciones en una cadena agroalimentaria de cinco eslabones y validan con pruebas de condiciones extremas.
- **Desvío por calidad.** Jedermann et al. (2014) proponen asignar los lotes según su vida útil remanente (FEFO), dirigiendo los más deteriorados a destinos cercanos. Zomer y Bhoraskar (2021) encuentran que redirigir a mercados locales suele dar menor valor neto, salvo con mucha proporción de producto vulnerable. **Este proyecto reproduce ese resultado** (§4).
- **Humano-automatización.** La confianza guía la dependencia de la automatización (Lee y See, 2004) y las falsas alarmas producen desuso (Parasuraman y Riley, 1997).
- **LLM como decisores.** Quan y Liu (2025) usan agentes LLM en la gestión de inventarios.
- **Vacío.** Ningún antecedente combina en un solo modelo la calidad en tránsito, la disrupción vial, el desvío con costo y la confianza dinámica humano-IA en un corredor colombiano.

## 3. Método

### 3.1 Modelo

El modelo completo está en `docs/02_modelo_matematico/modelo_matematico.md`. Sus elementos son:
- **Niveles:** X, Y, I, Q, E, R, W, S_E y S_R.
- **Calidad:** dQ/dt = −k(T)Q, con k(T) de Arrhenius.
- **Movimiento:** se frena con c(t) solo en el tramo Pamplona–Bucaramanga.
- **Pérdida:** el lote se rechaza si Q < 0,70 al llegar a Bucaramanga o si Q < 0,50 en cualquier momento.
- **Ecuación (7) corregida (7′):** τ_rem = +∞ y Q_est = 0 cuando c(t) = 0, sin dividir por c.
- **Integración:** RK4 con dt = 0,25 h y eventos localizados por bisección.

| Producto | Ea (kJ/mol) | k_ref a 4 °C (h⁻¹) | Vida útil a 4 °C |
|---|---|---|---|
| Fresa (caso base) | 36,7 | 0,00400 | 7,2 d |
| Lechuga Iceberg | 59,5 | 0,00139 | 20,8 d |
| Carne de res molida (MAP) | 87,9 | 0,00325 | 8,9 d |
| Pechuga de pollo | 81,7 | 0,00499 | 5,8 d |

### 3.2 Diseño experimental

- **Factorial** 3 estrategias × 5 escenarios (D0 normal; D1 c = 0,6 por 12 h; D2 c = 0,3 por 24 h; D3 c = 0 por 36 h; D4 15 °C por 8 h) × 30 réplicas × 4 productos.
- **Incertidumbre por réplica:**
  - k_ref y Ea: nominal · (1 + z), con z ~ N(0; 0,05) truncada a ±0,10 e independientes, un valor por réplica (t34b; la dinámica del lote usa el valor muestreado, y E2 y E3 deciden con la cinética nominal);
  - Q0: U(0,95; 1);
  - inicio de la disrupción: U(0, 4) h;
  - duración: ±25 %;
  - τ_H: U(0,5; 3) h;
  - error del reporte de vía: ε ~ N(0; 0,2).
- **Números aleatorios comunes:** la semilla de la réplica r es 42 + r en las tres estrategias (y en el export, la API y la corrida ilustrativa r007, semilla 49; T-02).
- **Estadística:**
  - Friedman por escenario (α = 0,05) con W de Kendall;
  - Wilcoxon por pares con corrección de Holm y r de rango biserial;
  - modelo lineal mixto (valor ~ estrategia, intercepto aleatorio por réplica).
- **Complementos:**
  - campaña de confianza de 40 viajes (semilla 42, más 10 semillas de robustez);
  - sensibilidad OAT;
  - E3 con confianza fija C ∈ {0,5; 0,75; 0,9; 1,0};
  - **semántica del rechazo**: el factorial de E3 se repite con rechazo "statu quo" (§4.6);
  - **exploración adicional** de Q0 ∈ {1; 0,9; 0,8; 0,75} × duración del bloqueo ∈ {36, 72, 120} h (horizonte de 200 h), declarada como fuera del diseño de la propuesta.

### 3.3 Supuestos declarados

- τ_W = 1 h, I0 = 1 000 kg, τ_C = 5 viajes y C_0 = 0,5.
- Los rangos de incertidumbre de k_ref, Ea, Q0 y ε.
- El supervisor aplica la recomendación del agente.
- En E3, si el operador rechaza, ejecuta la acción contraria a la recomendada (`rechazo="contraria"`, valor por defecto). La alternativa `"statu_quo"` (rechazar = mantener el destino original) se reporta como análisis de sensibilidad (§4.6).
- E3 invoca al agente como máximo una vez por hora mientras la alerta esté activa y δ = 0. Si cambia el reporte de vía durante τ_H, actualiza la recomendación pendiente. Pide una **nueva decisión** al operador si cambia la acción recomendada o el reporte de vía, **o si continuar ya no tiene valor y desviar sí** (VE_continuar = 0 y VE_desviar > 0). Un **segundo rechazo consecutivo** de la misma recomendación pasa al supervisor (T-03, CLAUDE.md §6).
- E2 y E3 deciden con la cinética nominal de la tabla anterior; la dinámica del lote, los contrafactuales y A_n usan la muestreada (t34a2). El barrido `conocer_cinetica` mide lo que cuesta ese desconocimiento (§4.4).

## 4. Resultados

### 4.1 Diseño principal (1 800 corridas)

![Figura 3](figuras/fig3_valor_recuperado.png)

**Figura 3.** Valor recuperado medio (IC 95 %) por escenario, estrategia y producto.

**Hallazgo 1 — No hubo desperdicio.** En las 1 800 corridas el desperdicio fue 0 % y el inventario aprovechado 100 %.

**Hallazgo 2 — Solo D3 genera decisiones.** En D1, D2 y D4, Q_est no baja de Q_d = 0,75, no hay alerta y las tres estrategias son **idénticas réplica a réplica** (Friedman χ² = 0, p = 1). La diferencia entre escenarios está en la pérdida de calidad de E1:

| Pérdida de calidad media de E1 (pp) | D0 | D1 | D2 | D3 | D4 |
|---|---|---|---|---|---|
| Fresa | 2,9 | 3,9 | 6,3 | 15,3 | 4,7 |
| Lechuga | 1,0 | 1,4 | 2,2 | 5,6 | 2,3 |
| Carne de res | 2,4 | 3,2 | 5,1 | 12,6 | 8,1 |
| Pollo | 3,7 | 4,9 | 7,8 | 18,7 | 11,1 |

**Hallazgo 3 — En D3 la regla desvía de más.**

| D3 | E1 valor (%) | E2 valor (%) | E3 valor (%) | IR E1 / E2 / E3 | Desvíos E2 / E3 | Desvíos innecesarios |
|---|---|---|---|---|---|---|
| Fresa | 84,3 [83,5; 85,2] | 68,9 [68,8; 69,0] | 81,9 [79,5; 84,3] | 0,889 / 0,697 / 0,858 | 100 % / 16,7 % | 100 % en ambas |
| Lechuga | 94,2 [93,9; 94,6] | 69,6 [69,6; 69,6] | 90,2 [86,7; 93,7] | 0,960 / 0,704 / 0,918 | 100 % / 16,7 % | 100 % |
| Carne de res | 87,1 [86,4; 87,8] | 69,1 [69,0; 69,2] | 84,2 [81,5; 86,9] | 0,909 / 0,699 / 0,875 | 100 % / 16,7 % | 100 % |
| Pollo | 80,9 [79,9; 81,9] | 68,6 [68,5; 68,7] | 78,7 [76,5; 80,8] | 0,864 / 0,694 / 0,832 | 100 % / 20,0 % | 100 % |

- **Qué hace E2:** con c = 0, Q_est (7′) vale 0 y E2 desvía en cuanto empieza el bloqueo. Pamplona paga 0,70 × Q ≈ 0,69, mientras que el lote que espera llega con Q de 0,81 a 0,94, por encima del mínimo de 0,70.
- **Qué hace el agente de E3:** usa la duración reportada y recomendó continuar en 119 de las 120 corridas con alerta, lo cual era correcto. En la restante (pollo, réplica 17) recomendó desviar por un error del reporte de vía y se equivocó ex post (§4.8).
- **De dónde salen los desvíos de E3:** de los 21 desvíos con rechazo "contraria", 20 son rechazos del operador simulado (C = 0,5) a la recomendación de continuar y 1 es la recomendación errónea de pollo/r17, que aplicó el supervisor por falta de respuesta. El escalamiento a las 2 h corrige parte de los rechazos.

**Estadística en D3** (valor recuperado; `datos/pruebas_friedman_wilcoxon.csv`, `datos/lmm_valor_recuperado.csv`):

| Producto | Friedman χ² (p) | W | E2 vs E1: p_Holm, r | E3 vs E2: p_Holm, r, % réplicas que gana E3 | E3 vs E1: p_Holm (Wilcoxon) | Mixto E3 − E1 (pp, p) |
|---|---|---|---|---|---|---|
| Fresa | 47,4 (1·10⁻¹⁰) | 0,79 | 1·10⁻⁸, 1,0 | 1,5·10⁻⁷, 0,98, 83 % | 0,063 | −2,42 (0,008) |
| Lechuga | 47,4 (1·10⁻¹⁰) | 0,79 | 1·10⁻⁸, 1,0 | 1,5·10⁻⁷, 0,98, 83 % | 0,063 | −4,05 (0,004) |
| Carne de res | 47,4 (1·10⁻¹⁰) | 0,79 | 1·10⁻⁸, 1,0 | 1,5·10⁻⁷, 0,98, 83 % | 0,063 | −2,87 (0,006) |
| Pollo | 44,3 (2·10⁻¹⁰) | 0,74 | 1·10⁻⁸, 1,0 | 4,2·10⁻⁷, 0,97, 80 % | 0,031 | −2,19 (0,008) |

- Los estadísticos de Friedman son idénticos en tres productos porque, con números aleatorios comunes, el **orden** de las estrategias en cada réplica es el mismo; solo cambian las magnitudes.
- En E3 vs E1, Wilcoxon no detecta diferencia en fresa, lechuga y res: solo 5 de 30 réplicas difieren, y el mínimo p exacto es 0,0625. El modelo mixto sí estima una pérdida media de 2–4 pp. Las dos pruebas son coherentes: la diferencia existe, pero se concentra en pocas réplicas.
- En D0, D1, D2 y D4 las tres estrategias son idénticas réplica a réplica: la varianza residual es nula y el modelo mixto **no publica p** (`null`, con el motivo en `datos/lmm_valor_recuperado.csv`; CLAUDE.md §7, FIX12). Hasta el 2026-11-20 esas 16 filas mostraban p = 0 o 1 sin sentido.

![Figura 4](figuras/fig4_valor_conservado_fresa_d3.png)

**Figura 4.** Valor conservado P(t)/P0 en fresa, D3, réplica 0. E2 cae al 69 % en el momento del desvío. E1 y E3 coinciden, porque el operador aceptó continuar.

### 4.2 Confianza del operador (H3)

![Figura 5](figuras/fig5_confianza.png)

**Figura 5.** Evolución de C_n en 40 viajes.

- La tasa de acierto del agente fue **1,0 en todos los productos y semillas**.
- C sube de forma escalonada, porque solo se actualiza en los viajes con alerta, que en la práctica son los de D3.
- Valor tras 40 viajes: 0,899 con la semilla 42, y 0,902 ± 0,089 con 10 semillas × 4 productos.
- La convergencia hacia la tasa de acierto es la que predice la ecuación (12). El agente no se equivocó en ninguno de los 384 viajes con alerta de las campañas (todos en D3; con un error del 1 % por viaje se esperarían ≈ 3), así que **no se pudo contrastar que el nivel de convergencia dependa de la tasa de acierto**, que es lo que plantea H3 (§4.8).

### 4.3 E3 con confianza fija

![Figura 6](figuras/fig6_e3_vs_confianza.png)

**Figura 6.** Valor recuperado de E3 según C fija. Solo D3 depende de C. La línea discontinua es D3 con rechazo "statu quo".

| D3, valor de E3 (%) | C = 0,5 | 0,75 | 0,9 | 1,0 | Statu quo (cualquier C) | E1 |
|---|---|---|---|---|---|---|
| Fresa | 81,9 | 83,4 | 83,9 | 84,3 | 84,3 | 84,3 |
| Lechuga | 90,2 | 92,6 | 93,4 | 94,2 | 94,2 | 94,2 |
| Carne de res | 84,2 | 86,0 | 86,5 | 87,1 | 87,1 | 87,1 |
| Pollo | 78,7 | 79,8 | 80,2 | 80,5 | 80,5 | 80,9 |

En los escenarios de la propuesta, **el mejor caso de E3 es igualar a E1**. Ocurre con aceptación total o con rechazo "statu quo" en fresa, lechuga y res, donde la recomendación siempre fue continuar. En pollo queda 0,32 pp por debajo (80,5 % frente a 80,9 %) con cualquier C y semántica: es la réplica 17, en la que el agente recomendó desviar por un error del reporte y el supervisor lo aplicó (§4.8).

### 4.4 Sensibilidad OAT (`datos/sensibilidad_oat.json`)

| Parámetro | Rango | Efecto observado |
|---|---|---|
| α (precio de Pamplona) | 0,6 / 0,7 / 0,8 | El valor de E2 en D3 escala casi proporcionalmente (fresa 59,1 / 68,9 / 78,7 %). E3 casi no cambia (80,3 / 81,9 / 83,4 %). |
| τ_H | 0,5 / 1,5 / 2,5 h | El valor de E3 en D3 **sube** con τ_H (fresa 79,3 / 80,9 / 84,3 %) porque crece el escalamiento (30 / 57 / 100 %) y el supervisor aplica la recomendación correcta. Es un artefacto de la regla de escalamiento y del rechazo con la acción contraria: con "statu quo" desaparece (§4.6). |
| τ_C | 3 / 5 / 10 viajes | C tras 20 viajes: 0,74 / 0,66 / 0,59. |
| C_0 | 0,2 / 0,5 / 0,8 | C tras 20 viajes: 0,46 / 0,66 / 0,87. |
| Q_d (D3) | 0,70 / 0,75 / 0,80 / 0,85 | E2 no cambia (68,9 %): con c = 0, Q_est = 0 y desvía con cualquier umbral. E3 se mantiene en 81,9 % hasta Q_d = 0,80 y baja a 78,5 % con 0,85, porque aparecen alertas antes del cierre en las que el rechazo desvía. |
| Q_d (D3, Q0 = 0,78) | 0,70 / 0,75 / 0,80 / 0,85 | E2 ≈ 69 %. E3: 68,8 / 68,8 / 68,7 / 68,7 %, a ≤ 0,3 pp de E2 con cualquier umbral (0,23 pp con Q_d ≥ 0,80). Antes de T-03 subía de 59,6 % a 66,4 % con Q_d ≥ 0,80; la re-consulta elimina esa dependencia. |
| Q0 (D3) | 0,75 / 0,80 / 0,90 / 1,00 | E1: 0 / 11,7 / 84,3 / 84,3 % (con Q0 = 0,80, algunas réplicas llegan aceptadas por la cinética muestreada). E2: ≈ 69 % en todos. E3: 68,7 / 67,5 / 81,5 / 81,9 %. Es el mismo efecto de umbral de §4.5. |
| ε (error del reporte) | −0,4 / 0 / +0,4 | Sin efecto en fresa (81,9 % en los tres valores): con Q0 base el margen de la decisión es grande. |
| τ_W | 0,5 / 1 / 2 h | En un caso forzado de pérdida (pollo, D3, E1, Q0 = 0,60), el desperdicio es 100 % en todos los casos; el IR va de 0,435 a 0,452. |
| Cinética conocida (`conocer_cinetica`, D3 y D4) | nominal / la del lote | **Sin efecto** en los cuatro productos: E2 y E3 obtienen el mismo valor medio con la cinética nominal y con la del lote. Con ±10 % de incertidumbre, decidir con la cinética nominal no cuesta valor. |
| dt | 0,125 / 0,25 / 0,5 h | Indicadores idénticos hasta el 4.º decimal (verificación numérica). |

### 4.5 Exploración adicional: ¿cuándo sí conviene desviar?

![Figura 7](figuras/fig7_frontera_desvio.png)

**Figura 7.** Valor recuperado según la calidad inicial y la duración del bloqueo (D3, 30 réplicas, horizonte de 200 h). E3 se muestra con las dos semánticas del rechazo.

- **E1 tiene un efecto de umbral.** Recupera 73–94 % mientras el lote llega con Q ≥ 0,70 y **0 %** en cuanto no llega. Pasa en 28 de las 48 celdas: por ejemplo, la fresa con Q0 ≤ 0,80 y cualquier duración, la fresa con Q0 ≤ 0,90 y 72 h, el pollo con Q0 ≤ 0,90 y 72 h, o cualquier producto con 120 h salvo la lechuga con Q0 ≥ 0,90. En otras tres celdas (pollo Q0 = 1 y 72 h, res Q0 = 0,80 y 36 h, res Q0 = 0,90 y 72 h) solo una parte de las réplicas llega aceptada, por la cinética muestreada (t34b): E1 recupera 2–32 %.
- **E2 es insensible al escenario:** 68,6–69,6 % en todas las celdas, con desperdicio 0 %. Fuera del diseño de la propuesta, **H1 tiene apoyo descriptivo**: en 31 de 48 celdas (las 28 con pérdida total de E1 y las 3 con pérdida parcial), E2 y las dos variantes de E3 recuperan más valor y desperdician menos que E1. En las 17 restantes, en las que el lote llega aceptado, E1 es la mejor.
- **E3 se acerca a E2 donde desviar es correcto.** En las 28 celdas en que E1 pierde el lote, E3 desvía el 100 % de los lotes y recupera 65,7–69,6 % (media 68,6 %) con rechazo "contraria" y 64,0–69,5 % (media 68,2 %) con "statu quo", **sin desperdicio**. La brecha con E2 es de 0,1–3,4 pp (media 0,4) y 0,1–5,2 pp (media 0,7), respectivamente.
- **Qué cambió con T-03.** Antes, tras un rechazo del desvío el operador no volvía a ser consultado (L10): E3 recuperaba 57–67 % y 53–58 %, con 3–20 % de desperdicio. Ahora el agente abre una nueva decisión en cuanto continuar ya no tiene valor y desviar sí, y un segundo rechazo pasa al supervisor. El desperdicio de E3 desaparece (máximo 3,3 % en dos celdas con "statu quo" y E1 parcial).
- **Por qué E3 sigue algo por debajo de E2.** El desvío siempre llega a Pamplona, así que la ventana de desvío no se cierra en ninguna de estas celdas. La brecha es compatible con el coste del **tiempo de la decisión** (no se separó del efecto de los errores del agente de §4.8, que también aparecen en estas celdas): E2 desvía en el instante del cierre, mientras E3 espera la respuesta del operador (τ_H), la siguiente consulta horaria tras un rechazo o el escalamiento. Durante ese tiempo el lote pierde calidad y, si ya pasó Pamplona, se aleja del mercado secundario. Es una forma atenuada del mecanismo de H2 que plantea la propuesta ("pierde donde τ_H cierra la ventana"): el retardo cuesta valor, pero no llega a cerrar la ventana.
- **Dónde E3 sí iguala o se acerca al mejor.** En las 17 celdas en que E1 llega aceptado, E3 con "statu quo" queda a ≤ 2,5 pp de E1 (en 15, a ≤ 1,5 pp) y siempre por encima de E2. Ejemplos: fresa Q0 = 1 y 72 h (E1 73,0; E3 72,5; E2 68,9), res Q0 = 1 y 72 h (77,4 en E1 y E3) y lechuga Q0 = 0,80 y 72 h (E1 89,6; E3 87,6). En las tres celdas con E1 parcial, E3 queda entre E1 y E2 (61–67 %). **En ninguna celda E3 supera estrictamente a la mejor de E1 y E2.**

**Lectura analítica.** Con α = 0,70 y Q_min,E = 0,70, desviar vale α·Q_P ≤ 0,70, mientras que continuar vale Q_arribo ≥ 0,70 si el lote se acepta. Por tanto, **continuar es óptimo siempre que el lote vaya a ser aceptado**, y la decisión se reduce a predecir si Q_arribo ≥ Q_min,E. E2 falla porque con c = 0 predice Q_arribo = 0 sin importar cuánto dure el cierre. E3 predice bien, pero depende de que el humano acepte.

### 4.6 Semántica del rechazo: "contraria" frente a "statu quo"

`datos/e3_rechazo_contraria_vs_statu_quo.csv`. Es el factorial de E3 repetido con `simular(..., rechazo="statu_quo")`, con los mismos números aleatorios. Las pruebas de Wilcoxon-Holm comparan con E1 y E2 del factorial.

| D3 | E3 contraria (%) | E3 statu quo (%) | E1 (%) | Desvíos contraria / statu quo | Statu quo vs E1: p_Holm | Statu quo vs E2: p_Holm, % réplicas que gana |
|---|---|---|---|---|---|---|
| Fresa | 81,9 [79,5; 84,3] | 84,3 [83,5; 85,2] | 84,3 | 16,7 % / 0 % | 1,0 (idénticas) | < 10⁻⁷, 100 % |
| Lechuga | 90,2 [86,7; 93,7] | 94,2 [93,9; 94,6] | 94,2 | 16,7 % / 0 % | 1,0 (idénticas) | < 10⁻⁷, 100 % |
| Carne de res | 84,2 [81,5; 86,9] | 87,1 [86,4; 87,8] | 87,1 | 16,7 % / 0 % | 1,0 (idénticas) | < 10⁻⁷, 100 % |
| Pollo | 78,7 [76,5; 80,8] | 80,5 [79,2; 81,9] | 80,9 | 20,0 % / 3,3 % | 1,0 | < 10⁻⁷, 96,7 % |

- En D0, D1, D2 y D4 no hay alertas y ambos modos coinciden con E1.
- En el diseño principal, **"statu quo" favorece a E3**: rechazar "continuar" ya no produce un desvío innecesario. E3 iguala a E1 y supera a E2 en todas las réplicas (salvo una en pollo). El escalamiento es casi igual en ambos modos (73,3 % de los casos con alerta; 76,7 % en pollo con "statu quo").
- En la exploración §4.5, donde desviar es correcto, "statu quo" queda 0–1,7 pp por debajo de "contraria": rechazar "desviar" retrasa el desvío hasta la siguiente consulta o el escalamiento, pero ya no lleva el lote a un destino que lo rechazará (antes de T-03 la brecha era de 4–9 pp). Donde E1 llega aceptado, "statu quo" queda hasta 6,7 pp por encima.
- **Conclusión de sensibilidad:** la semántica del rechazo no cambia el orden E1 ≥ E3 > E2 en el diseño principal ni el de E2 > E3 > E1 cuando el lote no llegaría aceptable. Sí cambia la **magnitud** de la brecha de E3: 2–4 pp en D3 y hasta 6,7 pp en la exploración. Debe fijarse con evidencia de las sesiones con operadores (protocolo HITL §8).

### 4.7 Qué cambió respecto a la versión del 2026-11-20 y por qué

Detalle por celda en `auditoria/revisiones/T-36_comparativa.md`; la descomposición del cambio del LMM de D3, en `auditoria/revisiones/2026-11-25_resoluciones_lote3.md`.

| Cambio | Causa | Efecto en las conclusiones |
|---|---|---|
| k_ref y Ea pasan a muestrearse por réplica (±10 %) | t34b (CLAUDE.md §5) | Ninguno. Diseño principal: ≤ 0,06 pp en el valor medio de cualquier celda (máximo 0,052 pp en pollo/D4); mismos p de Friedman y Wilcoxon; el LMM de D3 cambia ≤ 0,05 pp. En la exploración, tres celdas de E1 pasan de 0 % a 2–32 % (o de 23–28 % a 31–32 %). |
| E3 vuelve a consultar tras un rechazo y escala el segundo rechazo | T-03 (solicitud 10, L10) | **Cambia la lectura de la segunda parte de H2** (que queda sostenida solo en parte, §5). Fuera del diseño, en las 28 celdas en que E1 pierde el lote, E3 pasa de 57–67 % (y 53–58 % con "statu quo") a 64–70 %, sin desperdicio (con "statu quo" queda un 3,3 % en dos celdas de pérdida parcial, §4.5), y la brecha media con E2 baja de 7,6 a 0,4 pp con "contraria" y de 12,9 a 0,7 pp con "statu quo" (antes sobre 29 celdas, ahora sobre 28). En el diseño principal, los resultados de E3 no cambian (≤ 0,06 pp). |
| p del LMM en D0, D1, D2 y D4 | FIX12 (estadística) | Ninguno: esas celdas ya no se interpretaban; ahora se publican sin p. |
| Semilla canónica 42 + r en todo el proyecto | T-02 | Solo la corrida ilustrativa `fresa-D3-E3-r007` (semilla 49, antes 42). |
| Campañas de confianza, E3 con C fija, semántica del rechazo en D3 | — | Sin cambios (≤ 0,06 pp; C final 0,899; acierto del agente en las campañas 1,0). |

### 4.8 Errores del agente evaluados ex post

Hallazgo de la revisión de Codex (lote 4): en pollo, D3, réplica 17 (semilla 59), el agente recomendó **desviar**, el supervisor aplicó la recomendación (el operador no respondió en 2 h) y E3 recuperó 67,29 % frente al 76,99 % de E1. El análisis se hizo sin cambiar el modelo ni los datos (`auditoria/revisiones/2026-11-25_resoluciones_lote4.md`).

**Por qué recomendó desviar.** El bloqueo empezó en t = 3,73 h, con el camión en el km 111,9 y Q = 0,943. El reporte de vía estimó 60,9 h de cierre cuando el real fue de 44,0 h: ε = +0,38, un valor de casi 2σ dentro del truncamiento de ±0,5 (CLAUDE.md §5). Con ese reporte, Q_est_rep = 0,943 · exp(−0,00499 · 63,85) = 0,686 < Q_min,E. Entonces el valor de continuar es 0 y el de desviar es 0,657, y el agente recomienda desviar. Con la duración real, el lote habría llegado con Q ≈ 0,74 y se habría aceptado.
- La cinética no influye: con la del lote (`conocer_cinetica=True`) la recomendación es la misma.
- Con ε = 0 el agente recomienda continuar y E3 iguala a E1 (76,99 %).

**Es el comportamiento especificado, no un error del modelo ni del agente.** El agente aplica la regla de valor esperado de CLAUDE.md §6 con la información que tiene. El error del reporte es una fuente de incertidumbre declarada (§5), y A_n lo cuenta como recomendación incorrecta porque se evalúa con la duración real (§3.6).

**Recuento ex post (A_n = acierto de la última recomendación con la duración real):**

| Conjunto | Corridas o viajes con recomendación | Incorrectas | Causa |
|---|---:|---:|---|
| Diseño principal (4 productos × 5 escenarios × 30 réplicas, E3) | 120 (todas en D3) | **1** (0,8 %): pollo/D3/r17 | Error del reporte de vía. Igual con rechazo "contraria" y "statu quo" y con cualquier C fija. |
| Campañas de confianza (4 productos × 10 semillas × 40 viajes) | 384 (todos en D3) | **0** | — |
| Exploración Q0 × duración (fuera del diseño, rechazo "contraria") | 1 440 | **121** (8,4 %) | 66 por el momento de la recomendación: con Q0 = 0,75 la alerta salta al despachar, antes del bloqueo; el agente recomienda continuar (correcto con c = 1), el operador rechaza y el camión desvía. 55 por información: 38 por el error del reporte, 4 por la cinética nominal, 5 por cualquiera de los dos y 8 solo por los dos juntos, en celdas con margen estrecho frente a Q_min,E. Ninguna termina en pérdida: las 121 acaban rescatadas en Pamplona (≈ 69 %). |

**Qué implica.**
- Las afirmaciones anteriores de que el agente «acertó siempre» y de que «todos los desvíos de E3 se deben a rechazos» eran falsas por un caso en el diseño: quedan corregidas en este informe, en el artículo y en `CLAUDE.md` §10.
- **H2** no cambia por este caso: E3 sigue superando a E2 en D3 en el 80–83 % de las réplicas.
- **H3** sigue sin poder contrastarse con las campañas actuales: sin errores, la confianza solo puede subir. Dos decisiones para el equipo y el docente:
  1. **Definición de A_n (T-43):** juzgar la recomendación con la duración real (regla actual, §3.6) o con la información disponible al decidir. En la exploración, 66 de los 121 «errores» son recomendaciones correctas cuando se emitieron, antes de que empezara el bloqueo.
  2. **Campañas de confianza con margen estrecho (T-44),** por ejemplo con Q0 ≤ 0,8 o bloqueos ≥ 72 h, para que la tasa de acierto varíe y H3 sea contrastable.

## 5. Discusión

1. **Escala temporal.** El resultado más importante es de escala: con cadena de frío a 4 °C, las disrupciones del corredor (≤ 45 h) consumen entre el 5 % y el 19 % de la calidad. Eso no basta para que el lote sea rechazado. El desvío solo tiene valor cuando el margen de calidad ya es estrecho al despachar, el bloqueo es muy largo o el producto es muy sensible (pollo). Esto coincide con Zomer y Bhoraskar (2021): redirigir a mercados locales rara vez aumenta el valor neto, salvo con mucha proporción de producto vulnerable.
2. **Por qué falla la regla de I4.0.** No es por velocidad sino por **información**. Q_est (7′) extrapola la capacidad instantánea y con c = 0 da una calidad de arribo nula. Ese pesimismo produce 100 % de desvíos innecesarios en D3, que es exactamente el mecanismo de desuso por falsas alarmas de Parasuraman y Riley (1997).
3. **Dónde aporta la colaboración.** En D3, el agente de E3 interpreta el reporte de vía y recomienda bien en 119 de 120 casos; el error restante viene de un reporte que sobrestimó la duración del cierre en un 38 % (§4.8). Lo que limita a E3 es sobre todo el **operador simulado**: aceptar con probabilidad C = 0,5 equivale a tirar una moneda. La sección 4.3 muestra que, con una confianza calibrada (C → 1), E3 alcanza el mejor resultado posible salvo por los errores del agente (en el diseño, la réplica 17 de pollo). La aportación de la Industria 5.0 depende entonces de **calibrar la confianza**, como predicen Lee y See (2004).
4. **Decidir con la cinética nominal no cuesta valor** en el diseño de la propuesta: el barrido `conocer_cinetica` da exactamente el mismo valor medio con la cinética nominal que con la del lote, en D3 y D4 y en los cuatro productos. Con ±10 % de incertidumbre en k_ref y Ea, las decisiones dependen del reporte de vía y del umbral de aceptación, no del detalle cinético.
5. **Hipótesis.**
   - **H1: se rechaza en el diseño principal.** En los cinco escenarios de la propuesta no hay desperdicio y, en D3, E1 recupera más valor que E2 y E3. Tiene **apoyo descriptivo en la exploración** Q0 × duración: en **31 de 48 celdas**, E2 y las dos variantes de E3 recuperan más valor y desperdician menos que E1. Son las 28 celdas en que E1 pierde el lote completo y las 3 con pérdida parcial (res Q0 = 0,80 y 36 h, res 0,90 y 72 h, pollo 1,00 y 72 h). En las 17 restantes E1 es la mejor.
   - **H2: sostenida parcialmente.** La brecha de rendimiento se observa. E3 supera a E2 donde la regla desvía de más (D3: en el 80–83 % de las réplicas con rechazo "contraria" y en el 97–100 % con "statu quo"). Queda por debajo de E2 donde desviar es necesario (exploración: 0,4–0,7 pp de media, hasta 5,2 pp), una brecha compatible con la pérdida de calidad durante la espera de la decisión. **El cierre de la ventana de desvío por el retardo humano no se observa:** en las 28 celdas de pérdida total, E3 desvía todos los lotes, llega a Pamplona y no desperdicia, con las dos semánticas del rechazo. La única excepción al desperdicio nulo está en dos celdas de pérdida parcial con rechazo "statu quo" (res Q0 = 0,80 y 36 h, res 0,90 y 72 h): un 3,33 % de desperdicio, de la réplica 11. El agente recomendó desviar al final del bloqueo, el operador lo rechazó y el camión siguió a Bucaramanga y llegó con Q < 0,70. Es un rechazo, no un cierre de la ventana hacia Pamplona.
   - **H3: no contrastada.** La confianza converge como predice la ecuación (12), pero el agente no falló en ninguno de los 384 viajes con alerta de las campañas y solo en 1 de 120 corridas del diseño, así que la tasa de acierto no varía lo suficiente para relacionarla con el nivel de convergencia. En la exploración el agente sí falla (8,4 %, §4.8); contrastar H3 requiere decidir la definición de A_n (T-43) y campañas con margen estrecho (T-44).

## 6. Limitaciones y desviaciones conocidas

| # | Limitación | Efecto | Acción |
|---|---|---|---|
| L1 | E3 usa el **agente sustituto**, no un LLM. La calibración estratificada (5 continuar, 5 desviar, 5 límite; κ = 1) solo verifica el canal: su cliente local llama al sustituto. | Los resultados de E3 son "con sustituto" | Calibrar con un LLM real (`docs/calibracion_agente.md` §4) |
| L2 | ~~E3 decide una sola vez por viaje.~~ **Resuelta** (solicitud 2): reinvoca cada hora con la alerta activa y reemplaza la recomendación pendiente si cambia el reporte. | §4.5 rehecha con la corrección | — |
| L3 | La semántica del rechazo (contraria / statu quo) es un supuesto. **Parametrizada** (solicitud 3) y reportada en ambos modos (§4.6). | Cambia la magnitud de E3 en 2–9 pp, no el orden | Calibrar con las sesiones (protocolo HITL §8) |
| L4 | El agente casi nunca se equivoca en las condiciones del diseño: 1 error ex post en 120 corridas con recomendación (pollo/r17, por el error del reporte) y 0 en 384 viajes de las campañas. En la exploración de §4.5 los errores suben al 8,4 % (§4.8). | H3 no es contrastable con las campañas actuales | Campañas de confianza en condiciones de margen estrecho (T-44) y decidir la definición de A_n (T-43) |
| L5 | No se modela el **costo del desvío** (km de regreso, tiempo, combustible) ni costos de transporte. | Sobrestima a E2 y E3 cuando desvían | Agregar un costo por km de desvío |
| L6 | Contraste con Vensim **no realizado**. Ya existe el modo nominal (`simular(..., nominal=True)`) y una prueba que se activa al aparecer `tests/fixtures/vensim/referencia_vensim_nominal.csv`. | La validación externa queda pendiente | `docs/02_modelo_matematico/guia_vensim.md` §6 |
| L7 | ~~Sensibilidad de Q_d en D2.~~ **Resuelta** (solicitud 6): se repitió en D3, con Q0 base y reducido (§4.4). | — | — |
| L8 | Calidad como índice único y aceptación con umbral duro (0,70 / 0,50). | Produce el efecto de umbral de E1 | Discutir aceptación parcial o precio por calidad |
| L9 | Revisión PRISMA y sesiones con operadores **no ejecutadas**. | El estado del arte es preliminar; τ_H, C_0 y el rechazo siguen como supuestos | Fase 1 y Fase 4 |
| L10 | ~~Tras un rechazo, el operador no vuelve a ser consultado.~~ **Resuelta** (T-03, solicitud 10): nueva decisión cuando continuar ya no tiene valor y desviar sí, y escalamiento al supervisor en el segundo rechazo consecutivo (**SUPUESTO**, CLAUDE.md §6). | §4.5 rehecha: el desperdicio de E3 pasa de 3–20 % a 0 % con rechazo "contraria"; con "statu quo" queda un 3,3 % en dos celdas de pérdida parcial de E1 (res, réplica 11) | Validar la regla de escalamiento en las sesiones (protocolo HITL §8) |

## 7. Conclusiones

1. El modelo es numéricamente sólido: 303 pruebas automáticas (balance de masa, condiciones extremas, convergencia, reproducibilidad, contratos, API, estadística, saneamiento de logs y finales de línea; 302 aprobadas y 1 a la espera del CSV de Vensim), además de las pruebas de la web. La ecuación (7′) elimina la división por cero y los resultados no cambian con dt.
2. Con los parámetros y escenarios de la propuesta, **la cadena de frío a 4 °C absorbe las disrupciones del corredor sin desperdicio**. La estrategia rígida es la de mayor valor recuperado y mayor IR.
3. La regla automática de Industria 4.0 **destruye 12–25 puntos de valor** en un bloqueo total por desviar innecesariamente. La colaboración humano–IA evita la mayoría de esos desvíos (gana en el 80–100 % de las réplicas) y, con confianza calibrada o con rechazo "statu quo", iguala al mejor resultado posible en fresa, lechuga y res; en pollo queda 0,3 pp por debajo por un único error del agente.
4. El desvío solo crea valor cuando el lote **no sería aceptado en destino** (en la exploración, 31 de 48 combinaciones de calidad inicial baja o bloqueos largos). Ahí, la regla automática recupera ≈ 69 %, frente a 0 % de la rígida en las 28 celdas en que pierde el lote completo y 2,3–32,1 % en las 3 de pérdida parcial. La colaborativa recupera 61–70 % (64–70 % en las 28 de pérdida total, a menos de 1 pp de media de la regla): con la re-consulta tras un rechazo, lo único que cuesta la colaboración es el tiempo de la decisión.
5. La recomendación para un sistema real tiene dos partes:
   - estimar la **probabilidad de aceptación en destino** con la duración reportada del cierre, en lugar de la capacidad instantánea, y presentarla al operador junto con los dos valores esperados;
   - **volver a consultar** cuando un rechazo previo deje el lote camino de una pérdida segura, y escalar si el operador insiste (implementado en el simulador, T-03; queda por validar con operadores).

## 8. Trabajo pendiente antes de publicar

- [x] Corregir L2 y parametrizar L3 en `sim_core`, y volver a correr `scripts/explorar_frontera.py`.
- [x] Repetir la sensibilidad de Q_d en D3.
- [x] Resolver L10 (nueva consulta tras un rechazo) y repetir §4.5 (T-03 y T-36).
- [x] Muestrear la incertidumbre cinética (t34b) y regenerar todos los datos (T-36).
- [ ] Calibrar el LLM real con los 15 casos estratificados (requiere clave de API).
- [ ] Construir el modelo en Vensim y hacer el contraste nominal de E1 y E2.
- [ ] Ejecutar la búsqueda PRISMA y completar el estado del arte.
- [ ] Hacer las sesiones de operador para calibrar τ_H, C_0 y la semántica del rechazo.

## 9. Reproducibilidad

```bash
# Windows (PowerShell) o WSL con el Python de Windows
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.lock          # versiones fijadas (T-15)
.venv\Scripts\python -m pytest -q                                 # 303 pruebas (1 omitida sin CSV de Vensim)
.venv\Scripts\python scripts\correr_experimentos.py              # ≈ 7 min: web/public/data + datos/ + figuras 3–6
.venv\Scripts\python scripts\explorar_frontera.py                # ≈ 15 min: datos/frontera_q0_duracion.csv + figura 7
```

Los metadatos de la ejecución (fecha, commit, si el árbol de git estaba limpio, versiones de Python, NumPy, SciPy, pandas, statsmodels y Matplotlib, semilla) están en `datos/metadatos.json`. Con las versiones de `requirements.lock` y la misma semilla, los resultados son idénticos byte a byte.

## Referencias

Se usan las referencias de la propuesta (`Propuesta Final.docx`, sección "Referencias"). Las citadas en este informe son: Barlas (1996); Bruneau et al. (2003); Cimellaro et al. (2010); DNP (2024); El Tiempo (2023); Esteso et al. (2023); Jedermann et al. (2014); Labuza (1984); Lee y See (2004); Paredes Rodríguez y Salazar Ramos (2017); Parasuraman y Riley (1997); Parasuraman et al. (2000); Quan y Liu (2025); Sterman (2000); Vanguardia (2024); Zomer y Bhoraskar (2021).
