# Informe final de investigación

**Modelo de simulación para la resiliencia operativa: estrategias de desvío inteligente de productos perecederos bajo el enfoque de la Industria 5.0**

Semillero SIDDFAI · Grupo de Investigación Automatización y Control (A&C) · Facultad de Ingenierías y Arquitecturas · Sede Villa del Rosario
Tutora: Sandra Aranguren

> **Estado del documento:** borrador para revisión de la tutora.
> - Los **resultados numéricos son reales**. Provienen de `scripts/correr_experimentos.py` y `scripts/explorar_frontera.py` sobre el simulador con las solicitudes 2–6 del tablero resueltas (E3 reevalúa cada hora, rechazo parametrizado, calibración estratificada, modo nominal y sensibilidad de Q_d en D3), con semilla base 42 y 30 réplicas.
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
- **H1 no se sostiene** en los escenarios de la propuesta. **H2 se sostiene en sus dos partes**, pero la segunda solo fuera del diseño (§4.5). **H3 se cumple de forma trivial**, porque el agente acertó siempre.

Una exploración adicional, fuera del diseño, muestra dónde cambia la conclusión. En 29 de 48 combinaciones de calidad inicial y duración del bloqueo, E1 pierde el lote completo:
- E2 recupera ≈ 69 %;
- E3 recupera 57–67 % (rechazo "contraria") o 53–58 % ("statu quo").

E3 queda por debajo de E2 porque el operador, con C = 0,5, rechaza desvíos correctos y luego no se le vuelve a consultar. El valor del desvío depende de predecir **si el lote será aceptado en destino**, no de un umbral de calidad estimada con la capacidad instantánea de la vía.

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
| OE5 Simulación híbrida | `sim_core/` (113 pruebas: 112 aprobadas y 1 omitida hasta tener el CSV de Vensim) | Completo con agente sustituto; **calibración con LLM pendiente** |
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
  - k_ref y Ea: ±10 %;
  - Q0: U(0,95; 1);
  - inicio de la disrupción: U(0, 4) h;
  - duración: ±25 %;
  - τ_H: U(0,5; 3) h;
  - error del reporte de vía: ε ~ N(0; 0,2).
- **Números aleatorios comunes:** la semilla de la réplica r es 42 + r en las tres estrategias.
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
- E3 invoca al agente como máximo una vez por hora mientras la alerta esté activa y δ = 0. Si cambia el reporte de vía durante τ_H, reemplaza la recomendación pendiente. Solo pide una **nueva decisión** al operador si cambia la acción recomendada o el reporte de vía.

## 4. Resultados

### 4.1 Diseño principal (1 800 corridas)

![Figura 3](figuras/fig3_valor_recuperado.png)

**Figura 3.** Valor recuperado medio (IC 95 %) por escenario, estrategia y producto.

**Hallazgo 1 — No hubo desperdicio.** En las 1 800 corridas el desperdicio fue 0 % y el inventario aprovechado 100 %.

**Hallazgo 2 — Solo D3 genera decisiones.** En D1, D2 y D4, Q_est no baja de Q_d = 0,75, no hay alerta y las tres estrategias son **idénticas réplica a réplica** (Friedman χ² = 0, p = 1). La diferencia entre escenarios está en la pérdida de calidad de E1:

| Pérdida de calidad media de E1 (pp) | D0 | D1 | D2 | D3 | D4 |
|---|---|---|---|---|---|
| Fresa | 2,9 | 3,9 | 6,3 | 15,2 | 4,7 |
| Lechuga | 1,0 | 1,4 | 2,2 | 5,6 | 2,3 |
| Carne de res | 2,4 | 3,2 | 5,1 | 12,6 | 8,0 |
| Pollo | 3,7 | 4,9 | 7,8 | 18,6 | 11,0 |

**Hallazgo 3 — En D3 la regla desvía de más.**

| D3 | E1 valor (%) | E2 valor (%) | E3 valor (%) | IR E1 / E2 / E3 | Desvíos E2 / E3 | Desvíos innecesarios |
|---|---|---|---|---|---|---|
| Fresa | 84,4 [83,7; 85,1] | 68,9 [68,8; 69,0] | 81,9 [79,6; 84,3] | 0,889 / 0,697 / 0,858 | 100 % / 16,7 % | 100 % en ambas |
| Lechuga | 94,3 [94,0; 94,5] | 69,6 [69,6; 69,6] | 90,2 [86,7; 93,7] | 0,960 / 0,704 / 0,918 | 100 % / 16,7 % | 100 % |
| Carne de res | 87,1 [86,5; 87,7] | 69,1 [69,0; 69,2] | 84,2 [81,5; 86,9] | 0,909 / 0,699 / 0,875 | 100 % / 16,7 % | 100 % |
| Pollo | 80,9 [80,1; 81,7] | 68,6 [68,5; 68,7] | 78,7 [76,5; 80,8] | 0,864 / 0,694 / 0,832 | 100 % / 20,0 % | 100 % |

- **Qué hace E2:** con c = 0, Q_est (7′) vale 0 y E2 desvía en cuanto empieza el bloqueo. Pamplona paga 0,70 × Q ≈ 0,69, mientras que el lote que espera llega con Q de 0,81 a 0,94, por encima del mínimo de 0,70.
- **Qué hace el agente de E3:** usa la duración reportada y **siempre recomendó continuar**, lo cual era correcto.
- **De dónde salen los desvíos de E3:** son los casos en que el operador simulado, con C = 0,5, rechazó la recomendación. El escalamiento a las 2 h corrige parte de ellos.

**Estadística en D3** (valor recuperado; `datos/pruebas_friedman_wilcoxon.csv`, `datos/lmm_valor_recuperado.csv`):

| Producto | Friedman χ² (p) | W | E2 vs E1: p_Holm, r | E3 vs E2: p_Holm, r, % réplicas que gana E3 | E3 vs E1: p_Holm (Wilcoxon) | Mixto E3 − E1 (pp, p) |
|---|---|---|---|---|---|---|
| Fresa | 47,4 (1·10⁻¹⁰) | 0,79 | 1·10⁻⁸, 1,0 | 1,5·10⁻⁷, 0,98, 83 % | 0,063 | −2,46 (0,007) |
| Lechuga | 47,4 (1·10⁻¹⁰) | 0,79 | 1·10⁻⁸, 1,0 | 1,5·10⁻⁷, 0,98, 83 % | 0,063 | −4,06 (0,004) |
| Carne de res | 47,4 (1·10⁻¹⁰) | 0,79 | 1·10⁻⁸, 1,0 | 1,5·10⁻⁷, 0,98, 83 % | 0,063 | −2,90 (0,005) |
| Pollo | 44,3 (2·10⁻¹⁰) | 0,74 | 1·10⁻⁸, 1,0 | 4,2·10⁻⁷, 0,97, 80 % | 0,031 | −2,23 (0,005) |

- Los estadísticos de Friedman son idénticos en tres productos porque, con números aleatorios comunes, el **orden** de las estrategias en cada réplica es el mismo; solo cambian las magnitudes.
- En E3 vs E1, Wilcoxon no detecta diferencia en fresa, lechuga y res: solo 5 de 30 réplicas difieren, y el mínimo p exacto es 0,0625. El modelo mixto sí estima una pérdida media de 2–4 pp. Las dos pruebas son coherentes: la diferencia existe, pero se concentra en pocas réplicas.
- En las celdas donde las tres estrategias son idénticas, el modelo mixto emite advertencias de convergencia por varianza cero. Esas celdas no se interpretan.

![Figura 4](figuras/fig4_valor_conservado_fresa_d3.png)

**Figura 4.** Valor conservado P(t)/P0 en fresa, D3, réplica 0. E2 cae al 69 % en el momento del desvío. E1 y E3 coinciden, porque el operador aceptó continuar.

### 4.2 Confianza del operador (H3)

![Figura 5](figuras/fig5_confianza.png)

**Figura 5.** Evolución de C_n en 40 viajes.

- La tasa de acierto del agente fue **1,0 en todos los productos y semillas**.
- C sube de forma escalonada, porque solo se actualiza en los viajes con alerta, que en la práctica son los de D3.
- Valor tras 40 viajes: 0,899 con la semilla 42, y 0,902 ± 0,089 con 10 semillas × 4 productos.
- La convergencia hacia la tasa de acierto es la que predice la ecuación (12). Como el agente nunca se equivocó, **no se pudo contrastar que el nivel de convergencia dependa de la tasa de acierto**, que es lo que plantea H3.

### 4.3 E3 con confianza fija

![Figura 6](figuras/fig6_e3_vs_confianza.png)

**Figura 6.** Valor recuperado de E3 según C fija. Solo D3 depende de C. La línea discontinua es D3 con rechazo "statu quo".

| D3, valor de E3 (%) | C = 0,5 | 0,75 | 0,9 | 1,0 | Statu quo (cualquier C) | E1 |
|---|---|---|---|---|---|---|
| Fresa | 81,9 | 83,4 | 83,9 | 84,4 | 84,4 | 84,4 |
| Lechuga | 90,2 | 92,6 | 93,4 | 94,3 | 94,3 | 94,3 |
| Carne de res | 84,2 | 85,9 | 86,5 | 87,1 | 87,1 | 87,1 |
| Pollo | 78,7 | 79,8 | 80,2 | 80,6 | 80,6 | 80,9 |

En los escenarios de la propuesta, **el mejor caso de E3 es igualar a E1**. Ocurre con aceptación total o con rechazo "statu quo", porque la recomendación correcta siempre fue no desviar.

### 4.4 Sensibilidad OAT (`datos/sensibilidad_oat.json`)

| Parámetro | Rango | Efecto observado |
|---|---|---|
| α (precio de Pamplona) | 0,6 / 0,7 / 0,8 | El valor de E2 en D3 escala casi proporcionalmente (fresa 59,1 / 68,9 / 78,7 %). E3 casi no cambia (80,3 / 81,9 / 83,4 %). |
| τ_H | 0,5 / 1,5 / 2,5 h | El valor de E3 en D3 **sube** con τ_H (fresa 79,3 / 80,8 / 84,4 %) porque crece el escalamiento (30 / 57 / 100 %) y el supervisor aplica la recomendación correcta. Es un artefacto de la regla de escalamiento y del rechazo con la acción contraria: con "statu quo" desaparece (§4.6). |
| τ_C | 3 / 5 / 10 viajes | C tras 20 viajes: 0,74 / 0,66 / 0,59. |
| C_0 | 0,2 / 0,5 / 0,8 | C tras 20 viajes: 0,46 / 0,66 / 0,87. |
| Q_d (D3) | 0,70 / 0,75 / 0,80 / 0,85 | E2 no cambia (68,9 %): con c = 0, Q_est = 0 y desvía con cualquier umbral. E3 se mantiene en 81,9 % hasta Q_d = 0,80 y baja a 78,5 % con 0,85, porque aparecen alertas antes del cierre en las que el rechazo desvía. |
| Q_d (D3, Q0 = 0,78) | 0,70 / 0,75 / 0,80 / 0,85 | E2 ≈ 69 %. E3 sube de 59,7 % a 66,5 % con Q_d ≥ 0,80: un umbral más alto adelanta la alerta y da más margen al operador. |
| Q0 (D3) | 0,75 / 0,80 / 0,90 / 1,00 | E1: 0 / 0 / 84,4 / 84,4 %. E2: ≈ 69 % en todos. E3: 64,2 / 58,4 / 81,5 / 81,9 %. Es el mismo efecto de umbral de §4.5. |
| ε (error del reporte) | −0,4 / 0 / +0,4 | Sin efecto en fresa (81,9 % en los tres valores): con Q0 base el margen de la decisión es grande. |
| τ_W | 0,5 / 1 / 2 h | En un caso forzado de pérdida, el desperdicio es 100 % en todos los casos; el IR va de 0,470 a 0,487. |
| dt | 0,125 / 0,25 / 0,5 h | Indicadores idénticos hasta el 4.º decimal (verificación numérica). |

### 4.5 Exploración adicional: ¿cuándo sí conviene desviar?

![Figura 7](figuras/fig7_frontera_desvio.png)

**Figura 7.** Valor recuperado según la calidad inicial y la duración del bloqueo (D3, 30 réplicas, horizonte de 200 h). E3 se muestra con las dos semánticas del rechazo.

- **E1 tiene un efecto de umbral.** Recupera 73–94 % mientras el lote llega con Q ≥ 0,70 y **0 %** en cuanto no llega. Pasa en 29 de las 48 celdas: por ejemplo, la fresa con Q0 ≤ 0,80 y 36 h, la fresa con Q0 ≤ 0,90 y 72 h, el pollo con 72 h a cualquier Q0, o cualquier producto con 120 h salvo la lechuga con Q0 ≥ 0,90.
- **E2 es insensible al escenario:** 68,6–69,6 % en todas las celdas, con desperdicio 0 %. Fuera del diseño de la propuesta, **H1 se cumple**: la regla supera a la rígida cuando el lote no llegaría aceptable.
- **E3 queda entre ambas donde desviar es correcto.** En las 29 celdas en que E1 pierde el lote, E3 recupera 57,1–67,2 % (media 61,3 %) con rechazo "contraria" y 52,6–57,5 % (media 56,1 %) con "statu quo". Su desperdicio es 3–17 % y 17–20 %, respectivamente. Antes de la corrección de la solicitud 2 (reevaluación horaria), E3 llegaba a 21 % con Q0 = 0,75 y hasta 70 % de desperdicio. Ahora la reevaluación capta el cierre aunque la primera alerta llegue antes.
- **Por qué E3 sigue por debajo de E2.** El agente recomienda bien. La pérdida viene del operador simulado:
  - El 73 % de los casos con alerta se escala al supervisor, que aplica la recomendación. En el 27 % restante responde el operador y, con C = 0,5, la mitad rechaza el desvío correcto: ≈ 13 % de los lotes.
  - Después, el simulador **no vuelve a pedir una decisión**: el agente sigue recomendando "desviar" cada hora, pero solo se abre una nueva decisión si cambia la acción recomendada o el reporte de vía. El lote sigue hacia Bucaramanga y se rechaza.
  - Con "contraria", el desperdicio es menor por un efecto fortuito: cuando la primera alerta llega antes del cierre y recomienda continuar, rechazarla desvía.
- **Dónde E3 sí iguala o se acerca al mejor.** En los bloqueos largos con margen de calidad, E3 con "statu quo" queda a ≤ 1,5 pp de E1 y por encima de E2. Ejemplos: fresa Q0 = 1 y 72 h (E1 73,0; E3 72,7; E2 68,9), res Q0 = 1 y 72 h (77,4 en E1 y E3) y lechuga Q0 = 0,80 y 72 h (E1 89,6; E3 88,3). **En ninguna celda E3 supera estrictamente a la mejor de E1 y E2.**

**Lectura analítica.** Con α = 0,70 y Q_min,E = 0,70, desviar vale α·Q_P ≤ 0,70, mientras que continuar vale Q_arribo ≥ 0,70 si el lote se acepta. Por tanto, **continuar es óptimo siempre que el lote vaya a ser aceptado**, y la decisión se reduce a predecir si Q_arribo ≥ Q_min,E. E2 falla porque con c = 0 predice Q_arribo = 0 sin importar cuánto dure el cierre. E3 predice bien, pero depende de que el humano acepte.

### 4.6 Semántica del rechazo: "contraria" frente a "statu quo"

`datos/e3_rechazo_contraria_vs_statu_quo.csv`. Es el factorial de E3 repetido con `simular(..., rechazo="statu_quo")`, con los mismos números aleatorios. Las pruebas de Wilcoxon-Holm comparan con E1 y E2 del factorial.

| D3 | E3 contraria (%) | E3 statu quo (%) | E1 (%) | Desvíos contraria / statu quo | Statu quo vs E1: p_Holm | Statu quo vs E2: p_Holm, % réplicas que gana |
|---|---|---|---|---|---|---|
| Fresa | 81,9 [79,6; 84,2] | 84,4 [83,7; 85,1] | 84,4 | 16,7 % / 0 % | 1,0 (idénticas) | < 10⁻⁷, 100 % |
| Lechuga | 90,2 [86,7; 93,7] | 94,3 [94,0; 94,5] | 94,3 | 16,7 % / 0 % | 1,0 (idénticas) | < 10⁻⁷, 100 % |
| Carne de res | 84,2 [81,5; 86,9] | 87,1 [86,5; 87,7] | 87,1 | 16,7 % / 0 % | 1,0 (idénticas) | < 10⁻⁷, 100 % |
| Pollo | 78,7 [76,5; 80,8] | 80,6 [79,3; 81,8] | 80,9 | 20,0 % / 3,3 % | 1,0 | < 10⁻⁷, 96,7 % |

- En D0, D1, D2 y D4 no hay alertas y ambos modos coinciden con E1.
- En el diseño principal, **"statu quo" favorece a E3**: rechazar "continuar" ya no produce un desvío innecesario. E3 iguala a E1 y supera a E2 en todas las réplicas (salvo una en pollo). El escalamiento es igual en ambos modos (73,3 % de los casos con alerta).
- En la exploración §4.5 pasa lo contrario. Donde desviar es correcto, "statu quo" pierde 4–9 pp frente a "contraria", porque rechazar "desviar" significa seguir hacia un destino que rechazará el lote.
- **Conclusión de sensibilidad:** la semántica del rechazo no cambia el orden E1 ≥ E3 > E2 en el diseño principal ni el de E2 > E3 > E1 cuando el lote no llegaría aceptable. Sí cambia la **magnitud** de la brecha de E3 en 2–9 pp. Debe fijarse con evidencia de las sesiones con operadores (protocolo HITL §8).

## 5. Discusión

1. **Escala temporal.** El resultado más importante es de escala: con cadena de frío a 4 °C, las disrupciones del corredor (≤ 45 h) consumen entre el 5 % y el 19 % de la calidad. Eso no basta para que el lote sea rechazado. El desvío solo tiene valor cuando el margen de calidad ya es estrecho al despachar, el bloqueo es muy largo o el producto es muy sensible (pollo). Esto coincide con Zomer y Bhoraskar (2021): redirigir a mercados locales rara vez aumenta el valor neto, salvo con mucha proporción de producto vulnerable.
2. **Por qué falla la regla de I4.0.** No es por velocidad sino por **información**. Q_est (7′) extrapola la capacidad instantánea y con c = 0 da una calidad de arribo nula. Ese pesimismo produce 100 % de desvíos innecesarios en D3, que es exactamente el mecanismo de desuso por falsas alarmas de Parasuraman y Riley (1997).
3. **Dónde aporta la colaboración.** En D3, el agente de E3 interpreta el reporte de vía y recomienda bien en el 100 % de los casos. Lo que limita a E3 es el **operador simulado**: aceptar con probabilidad C = 0,5 equivale a tirar una moneda. La sección 4.3 muestra que, con una confianza calibrada (C → 1), E3 alcanza el mejor resultado posible en cada escenario. La aportación de la Industria 5.0 depende entonces de **calibrar la confianza**, como predicen Lee y See (2004).
4. **Hipótesis.**
   - **H1:** rechazada en los cinco escenarios de la propuesta; sostenida fuera de ellos (§4.5).
   - **H2:** sostenida en sus dos partes. E3 supera a E2 donde la regla desvía de más (D3 base: 80–100 % de las réplicas según la semántica del rechazo). E3 queda por debajo de E2 donde desviar es correcto (§4.5: 2–16 pp). La causa de lo segundo no es τ_H en sí, sino el rechazo del operador sin nueva consulta.
   - **H3:** coherente con la ecuación (12), pero sin poder discriminante, porque la tasa de acierto fue constante (1,0).

## 6. Limitaciones y desviaciones conocidas

| # | Limitación | Efecto | Acción |
|---|---|---|---|
| L1 | E3 usa el **agente sustituto**, no un LLM. La calibración estratificada (5 continuar, 5 desviar, 5 límite; κ = 1) solo verifica el canal: su cliente local llama al sustituto. | Los resultados de E3 son "con sustituto" | Calibrar con un LLM real (`docs/calibracion_agente.md` §4) |
| L2 | ~~E3 decide una sola vez por viaje.~~ **Resuelta** (solicitud 2): reinvoca cada hora con la alerta activa y reemplaza la recomendación pendiente si cambia el reporte. | §4.5 rehecha con la corrección | — |
| L3 | La semántica del rechazo (contraria / statu quo) es un supuesto. **Parametrizada** (solicitud 3) y reportada en ambos modos (§4.6). | Cambia la magnitud de E3 en 2–9 pp, no el orden | Calibrar con las sesiones (protocolo HITL §8) |
| L4 | El agente nunca se equivoca: conoce k y Q exactos y el error del reporte nunca cambió la decisión. | H3 no es contrastable | Agregar error de estimación de Q o k, o escenarios con reporte sesgado |
| L5 | No se modela el **costo del desvío** (km de regreso, tiempo, combustible) ni costos de transporte. | Sobrestima a E2 y E3 cuando desvían | Agregar un costo por km de desvío |
| L6 | Contraste con Vensim **no realizado**. Ya existe el modo nominal (`simular(..., nominal=True)`) y una prueba que se activa al aparecer `tests/fixtures/vensim/referencia_vensim_nominal.csv`. | La validación externa queda pendiente | `docs/02_modelo_matematico/guia_vensim.md` §6 |
| L7 | ~~Sensibilidad de Q_d en D2.~~ **Resuelta** (solicitud 6): se repitió en D3, con Q0 base y reducido (§4.4). | — | — |
| L8 | Calidad como índice único y aceptación con umbral duro (0,70 / 0,50). | Produce el efecto de umbral de E1 | Discutir aceptación parcial o precio por calidad |
| L9 | Revisión PRISMA y sesiones con operadores **no ejecutadas**. | El estado del arte es preliminar; τ_H, C_0 y el rechazo siguen como supuestos | Fase 1 y Fase 4 |
| L10 | **Tras un rechazo, el operador no vuelve a ser consultado** mientras no cambien la acción recomendada ni el reporte de vía, aunque la alerta siga activa y el lote vaya hacia el rechazo. | Explica el 3–20 % de desperdicio de E3 en §4.5 | Solicitud 10 a Antigravity (TABLERO §5): volver a consultar cuando la consecuencia de mantener la decisión pase de aceptable a pérdida |

## 7. Conclusiones

1. El modelo es numéricamente sólido: 113 pruebas de verificación (balance de masa, condiciones extremas, convergencia y reproducibilidad; 112 aprobadas y 1 a la espera del CSV de Vensim). La ecuación (7′) elimina la división por cero y los resultados no cambian con dt.
2. Con los parámetros y escenarios de la propuesta, **la cadena de frío a 4 °C absorbe las disrupciones del corredor sin desperdicio**. La estrategia rígida es la de mayor valor recuperado y mayor IR.
3. La regla automática de Industria 4.0 **destruye 12–25 puntos de valor** en un bloqueo total por desviar innecesariamente. La colaboración humano–IA evita la mayoría de esos desvíos (gana en el 80–100 % de las réplicas) y, con confianza calibrada o con rechazo "statu quo", iguala al mejor resultado posible.
4. El desvío solo crea valor cuando el lote **no sería aceptado en destino**, por baja calidad inicial o bloqueos ≥ 72 h. Ahí, la regla automática recupera ≈ 69 % frente a 0 % de la rígida. La colaborativa recupera 53–67 %: el operador que rechaza un desvío correcto cuesta más de lo que el agente gana al no desviar de más.
5. La recomendación para un sistema real tiene dos partes:
   - estimar la **probabilidad de aceptación en destino** con la duración reportada del cierre, en lugar de la capacidad instantánea, y presentarla al operador junto con los dos valores esperados;
   - **volver a consultar** cuando un rechazo previo deje el lote camino de una pérdida segura.

## 8. Trabajo pendiente antes de publicar

- [x] Corregir L2 y parametrizar L3 en `sim_core`, y volver a correr `scripts/explorar_frontera.py`.
- [x] Repetir la sensibilidad de Q_d en D3.
- [ ] Resolver L10 (nueva consulta tras un rechazo) y repetir §4.5.
- [ ] Calibrar el LLM real con los 15 casos estratificados (requiere clave de API).
- [ ] Construir el modelo en Vensim y hacer el contraste nominal de E1 y E2.
- [ ] Ejecutar la búsqueda PRISMA y completar el estado del arte.
- [ ] Hacer las sesiones de operador para calibrar τ_H, C_0 y la semántica del rechazo.

## 9. Reproducibilidad

```bash
# Windows (PowerShell) o WSL con el Python de Windows
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -e ".[api,dev]"
.venv\Scripts\python -m pytest -q                                 # 113 pruebas (1 omitida sin CSV de Vensim)
.venv\Scripts\python scripts\correr_experimentos.py              # ≈ 21 min: web/public/data + datos/ + figuras 3–6
.venv\Scripts\python scripts\explorar_frontera.py                # ≈ 25 min: datos/frontera_q0_duracion.csv + figura 7
```

Los metadatos de la ejecución (fecha, commit, versiones, semilla) están en `datos/metadatos.json`.

## Referencias

Se usan las referencias de la propuesta (`Propuesta Final.docx`, sección "Referencias"). Las citadas en este informe son: Barlas (1996); Bruneau et al. (2003); Cimellaro et al. (2010); DNP (2024); El Tiempo (2023); Esteso et al. (2023); Jedermann et al. (2014); Labuza (1984); Lee y See (2004); Paredes Rodríguez y Salazar Ramos (2017); Parasuraman y Riley (1997); Parasuraman et al. (2000); Quan y Liu (2025); Sterman (2000); Vanguardia (2024); Zomer y Bhoraskar (2021).
