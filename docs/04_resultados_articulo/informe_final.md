# Informe final de investigación

**Modelo de simulación para la resiliencia operativa: estrategias de desvío inteligente de productos perecederos bajo el enfoque de la Industria 5.0**

Semillero GIDAC · Grupo de Investigación Automatización y Control (A&C) · Facultad de Ingenierías y Arquitecturas · Sede Villa del Rosario
Docente: Jesus Enrique Duran

> **Estado del documento:** borrador para revisión del docente.
> - Los **resultados numéricos son reales**. Provienen de `scripts/correr_experimentos.py` y `scripts/explorar_frontera.py`, regenerados el 2026-11-26 (T-46) desde un árbol limpio en `7fde0c8`, con semilla base 42, 30 réplicas y `usar_llm=false`.
> - **Caso principal desde T-46:** calidad inicial `Q0 ~ U(0,80; 0,90)` y semántica del rechazo «statu quo». Son los supuestos del documento de ajustes metodológicos del equipo (16-nov-2026), anterior a DesvioLab y a cualquier resultado (`CLAUDE.md` §5 y §6).
> - Los resultados anteriores (`Q0 ~ U(0,95; 1,00)`, rechazo «contraria», T-36) se conservan como evidencia en `evidencia/q0_095_100_rechazo_contraria/`. Con el código actual y `--q0-recien-cosechado --rechazo contraria`, se reproducen byte a byte seis CSV (`factorial_celdas`, `pruebas_friedman_wilcoxon`, `lmm_valor_recuperado`, `campanas_confianza`, `campanas_confianza_10semillas` y `e3_confianza_fija`) y las figuras 3 y 6; `e3_rechazo_contraria_vs_statu_quo.csv` conserva las mismas cifras con un formato ampliado, y `metadatos.json` y las figuras 4 y 5 cambian (§4.7). **Qué cambió y por qué:** §4.7 y `auditoria/revisiones/T-46_comparativa.md`.
> - Las secciones que dependen de trabajo **no ejecutado todavía** están marcadas: búsqueda PRISMA, contraste con Vensim y sesiones con operadores.
> - Los datos están en `datos/`, las figuras en `figuras/` y los escenarios de sensibilidad en `sensibilidad/`.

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

Se evaluaron cinco escenarios de disrupción y cuatro productos (fresa, lechuga, carne de res y pollo), con 30 réplicas Monte Carlo y números aleatorios comunes: **1 800 corridas** en total. El lote sale con calidad de 80–90 %, tras 1–2 días de cosecha y acopio.

**Resultados principales**
- **El bloqueo total (D3) pone en riesgo la aceptación del lote.** E1, que espera, lo pierde en el 26,7 % de las réplicas de fresa, el 6,7 % de res y el 70 % de pollo; la lechuga siempre llega aceptada. E2 y E3 no desperdician en ninguna corrida.
- **En D3, E3 recupera el mayor valor medio en tres productos:**
  - fresa: 78,1 % frente a 68,9 % de E2 y 62,3 % de E1;
  - carne de res: 85,8 % frente a 81,5 % de E1 y 69,1 % de E2;
  - pollo: 71,0 % frente a 68,6 % de E2 y 24,6 % de E1.
  
  En lechuga iguala a E1 (94,2 %).
- **E2 desvía todos los lotes en D3** porque, con la vía cerrada, su estimación de calidad vale 0. Esos desvíos son innecesarios en el 73–100 % de las réplicas (30 % en pollo). Con Q0 más bajo, E2 también desvía sin necesidad en el retraso severo y la falla de frío del pollo (D2 y D4) y en D4 de res, donde pierde hasta 7,9 pp frente a E1 y E3.
- **Hipótesis:**
  - **H1 tiene apoyo parcial en el diseño principal**: en D3, E3 supera a E1 de forma significativa en fresa y pollo; E2 solo en pollo; ambas desperdician menos que E1.
  - **H2 se sostiene parcialmente**: E3 supera a E2 donde la regla desvía de más (70–100 % de las réplicas de D3 en fresa, res y lechuga). E2 supera a E3 en 16 de las 120 réplicas de D3, por el retardo de la decisión, un rechazo o un desvío tardío, pero la ventana de desvío no llega a cerrarse (E3 no desperdicia), y esa es la segunda parte de la hipótesis.
  - **H3 pasa a tener apoyo descriptivo**: en 11 de las 40 campañas de confianza el agente se equivoca ex post, y la confianza final sigue a la tasa de acierto (Spearman ρ = 0,49; p = 0,0015). Su contraste formal depende de la definición de A_n, que sigue abierta (T-43).

El valor del desvío depende de predecir **si el lote será aceptado en destino**, no de un umbral de calidad estimado con la capacidad instantánea de la vía. Con el lote recién cosechado (sensibilidad, Q0 ~ U(0,95; 1,00)), ese riesgo desaparece y el diseño vuelve a no tener dilema: E1 no pierde ningún lote, y E3 la iguala en fresa, lechuga y res y queda 0,3 pp por debajo en pollo.

---

## 1. Introducción y objetivos

En Colombia se pierden o desperdician 9,76 millones de toneladas de alimentos al año. Las frutas y hortalizas aportan el 62 % de esa pérdida y la distribución el 20,6 % (Departamento Nacional de Planeación [DNP], 2024). El corredor Cúcuta–Pamplona–Bucaramanga registra cierres por deslizamientos en el tramo Pamplona–Bucaramanga (Vanguardia, 2024) y bloqueos de más de 30 h (El Tiempo, 2023).

**Pregunta:** ¿de qué manera las estrategias de desvío inteligente basadas en la colaboración humano-máquina mejoran la resiliencia operativa y reducen el desperdicio frente a disrupciones logísticas?

**Tabla 1.** Objetivos específicos, productos y estado.

| Objetivo específico | Producto | Estado |
|---|---|---|
| OE1 Fundamentación teórica (PRISMA 2020) | `docs/01_revision_prisma/` | Protocolo, registros y matrices listos; **búsqueda por ejecutar** |
| OE2 Modelo conceptual y matemático | `docs/02_modelo_matematico/` | Completo; **contraste con Vensim pendiente** |
| OE3 Arquitectura tecnológica | `docs/03_arquitectura_hitl/arquitectura_tecnologica.md` | Completo (propuesta y emulación) |
| OE4 Esquema humano-máquina | `docs/03_arquitectura_hitl/protocolo_hitl.md` | Completo; **sesiones por realizar** |
| OE5 Simulación híbrida | `sim_core/` (344 pruebas al 2026-11-26: 343 aprobadas y 1 omitida hasta tener el CSV de Vensim; más 19 pruebas de la web) | Completo con agente sustituto; **calibración con LLM real ejecutada y no superada** (gemini-3.1-flash-lite: 7/15, κ = 0; T-49) |
| OE6 Evaluación de la resiliencia | este informe | Completo para el diseño 3 × 5 × 30 × 4 |

## 2. Estado del arte (preliminar)

> Síntesis basada en los antecedentes que ya cita la propuesta (`docs/01_revision_prisma/matriz_vacios.md`). Se reemplaza por la síntesis PRISMA cuando se ejecute el protocolo.

- **Dinámica de sistemas para perecederos.** Paredes Rodríguez y Salazar Ramos (2017) muestran el efecto del deterioro en una cadena colombiana de papaya. Esteso et al. (2023) comparan estrategias proactivas ante disrupciones en una cadena agroalimentaria de cinco eslabones y validan con pruebas de condiciones extremas.
- **Desvío por calidad.** Jedermann et al. (2014) proponen asignar los lotes según su vida útil remanente (FEFO), dirigiendo los más deteriorados a destinos cercanos. Zomer y Bhoraskar (2021) encuentran que redirigir a mercados locales suele dar menor valor neto, salvo con mucha proporción de producto vulnerable. **Este proyecto reproduce ese matiz** (§4): el desvío solo crea valor cuando el lote no llegaría aceptable.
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

**Tabla 2.** Parámetros cinéticos de los productos.

| Producto | Ea (kJ/mol) | k_ref a 4 °C (h⁻¹) | Vida útil a 4 °C |
|---|---|---|---|
| Fresa (caso base) | 36,7 | 0,00400 | 7,2 d |
| Lechuga Iceberg | 59,5 | 0,00139 | 20,8 d |
| Carne de res molida (MAP) | 87,9 | 0,00325 | 8,9 d |
| Pechuga de pollo | 81,7 | 0,00499 | 5,8 d |

### 3.2 Diseño experimental

- **Factorial** 3 estrategias × 5 escenarios (D0 normal; D1 c = 0,6 por 12 h; D2 c = 0,3 por 24 h; D3 c = 0 por 36 h; D4 15 °C por 8 h) × 30 réplicas × 4 productos.
- **Incertidumbre por réplica:**
  - k_ref y Ea: nominal · (1 + z), con z ~ N(0; 0,05) truncada a ±0,10 e independientes, un valor por réplica (t34b). La dinámica del lote usa el valor muestreado, y E2 y E3 deciden con la cinética nominal;
  - **Q0: U(0,80; 0,90)** (T-46; documento de ajustes metodológicos: el lote sale tras 1–2 días de cosecha y acopio);
  - inicio de la disrupción: U(0, 4) h;
  - duración: ±25 %;
  - τ_H: U(0,5; 3) h;
  - error del reporte de vía: ε ~ N(0; 0,2) truncada a ±0,5.
- **Números aleatorios comunes:** la semilla de la réplica r es 42 + r en las tres estrategias. Lo mismo vale para el export, la API y la corrida ilustrativa r007, semilla 49 (T-02).
- **Estadística:**
  - Friedman por escenario (α = 0,05) con W de Kendall;
  - Wilcoxon por pares con corrección de Holm y r de rango biserial;
  - modelo lineal mixto (valor ~ estrategia, intercepto aleatorio por réplica).
- **Complementos:**
  - campaña de confianza de 40 viajes (semilla 42, más 10 semillas de robustez);
  - sensibilidad OAT;
  - E3 con confianza fija C ∈ {0,5; 0,75; 0,9; 1,0};
  - **semántica del rechazo**: el factorial de E3 se repite con rechazo «contraria» (§4.6);
  - **sensibilidad «lote recién cosechado»**: el factorial y las campañas completos con Q0 ~ U(0,95; 1,00) (`sensibilidad/q0_095_100/`, §4.9);
  - **exploración adicional** de Q0 ∈ {1; 0,9; 0,8; 0,75} × duración del bloqueo ∈ {36, 72, 120} h (horizonte de 200 h), declarada como fuera del diseño de la propuesta.

### 3.3 Supuestos declarados

- τ_W = 1 h, I0 = 1 000 kg, τ_C = 5 viajes y C_0 = 0,5.
- Los rangos de incertidumbre de k_ref, Ea, Q0 y ε.
- El supervisor aplica la recomendación del agente.
- En E3, si el operador rechaza, **mantiene el destino original** (`rechazo="statu_quo"`, valor por defecto desde T-46). La alternativa `"contraria"` (rechazar ejecuta la acción opuesta), que fue la de base hasta T-36, se reporta como análisis de sensibilidad (§4.6).
- E3 invoca al agente como máximo una vez por hora mientras la alerta esté activa y δ = 0. Si cambia el reporte de vía durante τ_H, actualiza la recomendación pendiente. Pide una **nueva decisión** al operador si cambia la acción recomendada o el reporte de vía, **o si continuar ya no tiene valor y desviar sí** (VE_continuar = 0 y VE_desviar > 0). Un **segundo rechazo consecutivo** de la misma recomendación pasa al supervisor (T-03, CLAUDE.md §6).
- E2 y E3 deciden con la cinética nominal de la tabla anterior; la dinámica del lote, los contrafactuales y A_n usan la muestreada (t34a2). El barrido `conocer_cinetica` mide lo que cuesta ese desconocimiento (§4.4).

## 4. Resultados

### 4.1 Diseño principal (1 800 corridas)

![Figura 3](figuras/fig3_valor_recuperado.png)

**Figura 3.** Valor recuperado medio (IC 95 %) por escenario, estrategia y producto.

**Hallazgo 1 — El desperdicio aparece solo en D3 y solo en E1.** E1 pierde el lote completo en el 26,7 % de las réplicas de fresa, el 6,7 % de res y el 70 % de pollo. E2 y E3 tienen desperdicio 0 % en sus 40 celdas del diseño (de las 60 celdas producto × escenario × estrategia).

**Hallazgo 2 — D0 y D1 no generan decisiones; D2 y D4 solo en pollo (y D4 en res).** En D0 y D1 no hay alerta y las tres estrategias son idénticas réplica a réplica (Friedman χ² = 0, p = 1). En D2 y D4 ocurre lo mismo en fresa y lechuga y en D2 de res. En pollo D2 y D4 y en res D4, Q_est baja de Q_d = 0,75 en algunas réplicas: E2 desvía, y E3 recomienda continuar, que es lo correcto.

**Tabla 3.** Escenarios D2 y D4 con decisiones de desvío.

| D2 y D4 con decisiones | E1 ≈ E3 (%) | E2 (%) | Desvíos de E2 (innecesarios) | Friedman p | E2 vs E1: p_Holm |
|---|---|---|---|---|---|
| Pollo D2 | 92,0 | 88,1 [84,8; 91,4] | 16,7 % (100 %) | 0,009 | 0,188 |
| Pollo D4 | 88,7 | 80,7 [76,3; 85,2] | 33,3 % (100 %) | 4,5·10⁻⁵ | 0,006 |
| Res D4 | 91,7 | 90,1 [87,8; 92,4] | 6,7 % (100 %) | 0,135 | 1,0 |

*Nota.* E1 y E3 coinciden a una décima, no exactamente: en pollo D2, 92,0244 y 92,0247 % (`datos/factorial_celdas.csv`).

Pérdida de calidad media de E1 en los escenarios sin pérdida del lote (pp):

**Tabla 4.** Pérdida de calidad media de E1 en los escenarios sin pérdida del lote (pp).

| | D0 | D1 | D2 | D4 |
|---|---|---|---|---|
| Fresa | 2,6 | 3,4 | 5,5 | 4,1 |
| Lechuga | 0,9 | 1,2 | 1,9 | 2,0 |
| Carne de res | 2,1 | 2,8 | 4,5 | 7,0 |
| Pollo | 3,2 | 4,2 | 6,8 | 9,6 |

**Hallazgo 3 — En D3 hay un dilema real, y E3 lo resuelve mejor que las otras dos.**

**Tabla 5.** Bloqueo total (D3): valor recuperado, índice de resiliencia, desperdicio y desvíos.

| D3 | E1 valor (%) | E2 valor (%) | E3 valor (%) | IR E1 / E2 / E3 | Desperdicio E1 | Desvíos E2 / E3 | Innecesarios E2 / E3 |
|---|---|---|---|---|---|---|---|
| Fresa | 62,3 [48,0; 76,6] | 68,9 [68,8; 69,0] | 78,1 [73,9; 82,2] | 0,812 / 0,697 / 0,849 | 26,7 % | 100 % / 30,0 % | 73,3 % / 11,1 % |
| Lechuga | 94,2 [93,9; 94,6] | 69,6 [69,6; 69,6] | 94,2 [93,9; 94,6] | 0,960 / 0,704 / 0,960 | 0 % | 100 % / 0 % | 100 % / — |
| Carne de res | 81,5 [73,2; 89,8] | 69,1 [69,0; 69,2] | 85,8 [83,5; 88,1] | 0,893 / 0,699 / 0,899 | 6,7 % | 100 % / 6,7 % | 93,3 % / 0 % |
| Pollo | 24,6 [10,3; 38,8] | 68,6 [68,5; 68,7] | 71,0 [68,7; 73,3] | 0,639 / 0,694 / 0,739 | 70,0 % | 100 % / 76,7 % | 30,0 % / 8,7 % |

- **Qué hace E2:** con c = 0, Q_est (7′) vale 0 y E2 desvía en cuanto empieza el bloqueo. Pamplona paga 0,70 × Q, y E2 recupera ≈ 69 % en todos los productos. Acierta cuando el lote que espera habría sido rechazado (el 26,7 % de las réplicas en fresa, el 70 % en pollo) y desvía de más en el resto.
- **Qué hace el agente de E3:** usa la duración reportada del cierre para estimar si el lote llegaría con Q ≥ 0,70. Recomienda desviar solo cuando no llegaría: en fresa, 8 de sus 9 desvíos eran necesarios; en pollo, 21 de 23; en res, los 2. Los desvíos innecesarios de E3 (1 en fresa y 2 en pollo) son los 3 errores ex post del agente (§4.8).
- **Cuándo pierde E3 frente a E2:** en 7 réplicas de fresa, 2 de res y 7 de pollo (ninguna de lechuga). Las causas:
  - **el retardo de la decisión** (el supervisor desvía 2 h después de la alerta por falta de respuesta): 0,5–1,4 pp;
  - **un rechazo del operador seguido del escalamiento por segundo rechazo**: 1–9 pp;
  - **un desvío tardío**: el agente recomienda continuar con el reporte, el cierre se alarga y el desvío llega a las 13–47 h (el más tardío, a las 46,5 h, en fresa/r021), con 4–12 pp de pérdida.
  
  Detalle por réplica en `auditoria/revisiones/T-46_comparativa.md` §6. Los recuentos por réplica y los instantes salen del simulador; los CSV de `datos/` solo guardan agregados por celda.

**Estadística en D3** (valor recuperado; `datos/pruebas_friedman_wilcoxon.csv`, `datos/lmm_valor_recuperado.csv`):

**Tabla 6.** Pruebas estadísticas del valor recuperado en D3.

| Producto | Friedman χ² (p) | W | E2 vs E1: p_Holm, r | E3 vs E1: p_Holm, r | E3 vs E2: p_Holm, r, % réplicas que gana E3 | Mixto E2 − E1 / E3 − E1 (pp, p) |
|---|---|---|---|---|---|---|
| Fresa | 13,1 (0,0014) | 0,22 | 0,685, 0,09 | 0,016, 0,96 | 3,3·10⁻⁵, 0,86, 70 % | +6,57 (0,20) / **+15,73 (0,002)** |
| Lechuga | 60,0 (< 10⁻¹⁰) | 1,00 | 1·10⁻⁸, 1,0 (E2 < E1) | 1,0 (idénticas) | 1·10⁻⁸, 1,0, 100 % | **−24,63 (< 0,001)** / 0,00 (1,0) |
| Carne de res | 44,2 (3·10⁻¹⁰) | 0,74 | 3,1·10⁻⁴, 0,75 (E2 < E1) | 0,5, 1,0 | 3·10⁻⁸, 0,99, 93 % | **−12,37 (< 0,001)** / +4,28 (0,15) |
| Pollo | 15,1 (5·10⁻⁴) | 0,25 | 6,1·10⁻⁵, 0,81 | 3,6·10⁻⁶, 0,98 | 0,135, 0,47, 23 % | **+44,07 (< 0,001)** / **+46,48 (< 0,001)** |

- La W de Kendall es baja en fresa y pollo. No es que las diferencias sean pequeñas: el orden de las estrategias cambia de una réplica a otra. Cuando el lote llegaría aceptado, E1 es la mejor; cuando no, E2 o E3 lo son.
- En res, E3 frente a E1 no es significativo: solo 2 réplicas difieren (las 2 en que E1 pierde el lote) y el mínimo p exacto con 2 pares es 0,5.
- En desperdicio, el Friedman de D3 es significativo en fresa (p = 3·10⁻⁴; E2 y E3 frente a E1, p_Holm = 0,023) y en pollo (p = 8·10⁻¹⁰; p_Holm = 1,5·10⁻⁵), y no lo es en res (p = 0,135).
- En los escenarios en que las tres estrategias son idénticas réplica a réplica (13 de las 20 filas), la varianza residual es nula y el modelo mixto **no publica p** (`null`, con el motivo; CLAUDE.md §7, FIX12).

![Figura 4](figuras/fig4_valor_conservado_fresa_d3.png)

**Figura 4.** Valor conservado P(t)/P0 en fresa, D3, réplica 0. E2 cae al valor de Pamplona en el momento del desvío. E3 continúa a Bucaramanga, igual que E1 (85,2 %): el agente recomendó continuar y el supervisor lo aplicó por falta de respuesta del operador. La nota de la figura se calcula con la corrida.

### 4.2 Confianza del operador (H3)

![Figura 5](figuras/fig5_confianza.png)

**Figura 5.** Evolución de C_n en 40 viajes de fresa. Las cruces marcan los viajes con alerta en que el agente se equivocó ex post.

- **El agente se equivoca en las campañas.** En los viajes con alerta (4 productos × 10 semillas × 40 viajes), falla en 12 de 96 en fresa (12,5 %), en 7 de 137 en pollo (5,1 %) y en ninguno de lechuga (96) ni de res (102). Hasta T-36, con Q0 ~ U(0,95; 1,00), no fallaba en ninguno de 384.
- **La tasa de acierto varía entre campañas:** es menor que 1 en 11 de las 40 (7 de fresa, con mínimo 0,73; 4 de pollo, con mínimo 0,85).
- **El nivel final de C sigue a la tasa de acierto.** C tras 40 viajes vale 0,902 de media en las 29 campañas sin errores y 0,784 en las 11 con errores. La correlación de Spearman entre tasa de acierto y C final es ρ = 0,49 (p = 0,0015) en las 40 campañas y ρ = 0,60 (p = 0,006) en las 20 de fresa y pollo.
- Con la semilla 42 la campaña reportada no tiene errores (C final 0,899 en fresa, lechuga y res; 0,917 en pollo). Media de las 40 campañas: 0,869 ± 0,109.
- C sube de forma escalonada porque solo se actualiza en los viajes con alerta, y baja en los errores, como predice la ecuación (12).

### 4.3 E3 con confianza fija

![Figura 6](figuras/fig6_e3_vs_confianza.png)

**Figura 6.** Valor recuperado de E3 según C fija (rechazo «statu quo», línea continua). La línea discontinua es D3 con rechazo «contraria». Con «statu quo» solo D3 depende de C, y muy poco (≤ 0,03 pp); con «contraria» dependen D3 y, en pollo, también D2 y D4.

**Tabla 7.** Valor recuperado de E3 en D3 según la confianza fija y la semántica del rechazo.

| D3, valor de E3 (%) | «Contraria» C = 0,5 | 0,75 | 0,9 | 1,0 | «Statu quo» (cualquier C) | E1 | E2 |
|---|---|---|---|---|---|---|---|
| Fresa | 73,7 | 74,5 | 75,9 | 78,1 | 78,1 | 62,3 | 68,9 |
| Lechuga | 90,2 | 92,6 | 93,4 | 94,2 | 94,2 | 94,2 | 69,6 |
| Carne de res | 81,0 | 82,0 | 83,4 | 85,8 | 85,8 | 81,5 | 69,1 |
| Pollo | 69,7 | 71,0 | 70,7 | 71,1 | 71,0–71,1 | 24,6 | 68,6 |

- **Con «statu quo», el valor de E3 prácticamente no depende de C**: la amplitud entre C = 0,5 y C = 1 es de 0,029 pp en pollo (71,0314–71,0608 %), 0,014 pp en fresa y 0,011 pp en res (`datos/e3_confianza_fija.csv`). Un rechazo mantiene el destino. Si continuar lleva a pérdida, el agente vuelve a consultar, y el segundo rechazo pasa al supervisor, que aplica la recomendación. El resultado es el mismo que con aceptación total (C = 1).
- **Con «contraria», C sí importa:** rechazar «continuar» desvía el lote sin necesidad, y E3 pierde hasta 4,4 pp en fresa y 4,8 pp en res con C = 0,5. En pollo también depende de C en D2 (91,2–92,0 %) y D4 (87,8–88,7 %).

### 4.4 Sensibilidad OAT (`datos/sensibilidad_oat.json`)

Valores de fresa en D3 salvo que se indique otro producto.

**Tabla 8.** Sensibilidad OAT.

| Parámetro | Rango | Efecto observado |
|---|---|---|
| α (precio de Pamplona) | 0,6 / 0,7 / 0,8 | El valor de E2 escala casi proporcionalmente (59,1 / 68,9 / 78,7 %). E3 cambia menos (75,4 / 78,1 / 80,7 %), porque solo desvía en una parte de las réplicas. |
| τ_H | 0,5 / 1,5 / 2,5 h | E3: 78,2 / 78,1 / 78,1 %, con un escalamiento del 30 / 37 / 100 %. Con «statu quo» desaparece el artefacto de T-36, en el que E3 *subía* con τ_H porque el escalamiento corregía los rechazos con la acción contraria. |
| τ_C | 3 / 5 / 10 viajes | C tras 20 viajes: 0,74 / 0,66 / 0,59. |
| C_0 | 0,2 / 0,5 / 0,8 | C tras 20 viajes: 0,46 / 0,66 / 0,87. |
| Q_d | 0,70 / 0,75 / 0,80 / 0,85 | E2: 68,9–69,0 % (con c = 0 desvía con cualquier umbral). E3: 78,1 / 78,1 / 78,1 / 78,0 %. |
| Q_d (Q0 = 0,78 fijo) | 0,70 / 0,75 / 0,80 / 0,85 | E2 ≈ 69 %. E3: 68,5 / 68,5 / 68,4 / 68,4 %, a 0,35–0,60 pp de E2 (brecha máxima 0,602 pp) con cualquier umbral. |
| Q0 fijo | 0,75 / 0,80 / 0,90 / 1,00 | E1: 0 / 11,7 / 84,3 / 84,3 %. E2 ≈ 69 % en todos. E3: 68,6 / 68,0 / 83,9 / 84,3 %. Es el efecto de umbral de §4.5: el rango del caso principal, 0,80–0,90, queda justo sobre él. |
| ε (error del reporte) | −0,4 / 0 / +0,4 | **Ahora importa.** E3: 78,0 / 80,5 / 72,5 % en fresa, 85,4 / 86,0 / 78,6 % en res y 66,1 / 72,0 / 68,5 % en pollo; la lechuga no cambia (94,2 %). Sobrestimar el cierre (+0,4) hace desviar lotes que habrían llegado; subestimarlo (−0,4), esperar lotes que se pierden. |
| τ_W | 0,5 / 1 / 2 h | En un caso forzado de pérdida (pollo, D3, E1, Q0 = 0,60) el desperdicio es 100 % en todos; el IR va de 0,435 a 0,452. |
| Cinética conocida (`conocer_cinetica`, D3 y D4) | nominal / la del lote | **Efecto pequeño:** E3 en D3 gana 0,6 pp en fresa (78,1 → 78,7 %) y 0,5 pp en pollo (71,0 → 71,5 %); E2 en D4 gana 0,69 pp en pollo y 0,81 pp en res (menos desvíos innecesarios). Sin efecto en lechuga. |
| dt | 0,125 / 0,25 / 0,5 h | Valor recuperado idéntico (85,2038 % en la corrida de prueba); el IR cambia en el 6.º decimal (0,889116 con 0,125 y 0,25 h; 0,889117 con 0,5 h). |

### 4.5 Exploración adicional: ¿cuándo sí conviene desviar?

![Figura 7](figuras/fig7_frontera_desvio.png)

**Figura 7.** Valor recuperado según la calidad inicial y la duración del bloqueo (D3, 30 réplicas, horizonte de 200 h). E3 se muestra con las dos semánticas del rechazo.

La exploración fija Q0 en cada celda, así que **no cambia con T-46**: el archivo es idéntico byte a byte al de T-36. Su lectura sigue vigente y explica por qué el caso principal nuevo sí tiene dilema: el rango 0,80–0,90 está sobre la frontera.

- **E1 tiene un efecto de umbral.** Recupera 73–94 % mientras el lote llega con Q ≥ 0,70 y **0 %** en cuanto no llega.
  - Pierde el lote completo en 28 de las 48 celdas. Por ejemplo: la fresa con Q0 ≤ 0,80 y cualquier duración, la fresa con Q0 ≤ 0,90 y 72 h, el pollo con Q0 ≤ 0,90 y 72 h, o cualquier producto con 120 h salvo la lechuga con Q0 ≥ 0,90.
  - En otras tres celdas (pollo Q0 = 1 y 72 h, res Q0 = 0,80 y 36 h, res Q0 = 0,90 y 72 h) solo una parte de las réplicas llega aceptada, por la cinética muestreada: E1 recupera 2–32 %.
- **E2 es insensible al escenario:** 68,6–69,6 % en todas las celdas, con desperdicio 0 %. En 31 de 48 celdas (las 28 con pérdida total de E1 y las 3 con pérdida parcial), E2 y las dos variantes de E3 recuperan más valor y desperdician menos que E1. En las 17 restantes, en las que el lote llega aceptado, E1 es la mejor.
- **E3 se acerca a E2 donde desviar es correcto.** En las 28 celdas en que E1 pierde el lote, E3 desvía el 100 % de los lotes y recupera, **sin desperdicio**:
  - con «contraria»: 65,7–69,6 % (media 68,6 %), a 0,1–3,4 pp de E2 (media 0,4);
  - con «statu quo»: 64,0–69,5 % (media 68,2 %), a 0,1–5,2 pp de E2 (media 0,7).
- **Por qué E3 sigue algo por debajo de E2.** El desvío siempre llega a Pamplona, así que la ventana no se cierra. La brecha es el coste del **tiempo de la decisión**: E2 desvía en el instante del cierre, mientras E3 espera la respuesta del operador (τ_H), la siguiente consulta horaria tras un rechazo o el escalamiento.
- **Dónde E3 iguala o se acerca al mejor.** En las 17 celdas en que E1 llega aceptado, E3 con «statu quo» queda a ≤ 2,5 pp de E1 (en 15, a ≤ 1,5 pp) y siempre por encima de E2. Con 30 réplicas y Q0 fijo, **en ninguna celda E3 supera estrictamente a la mejor de E1 y E2**.
  - **Con Q0 aleatorio sí puede superarla**, como en el caso principal (fresa, res y pollo en D3): en cada réplica, E3 elige continuar o desviar según el lote, mientras que E1 y E2 aplican siempre la misma acción.

**Lectura analítica.** Con α = 0,70 y Q_min,E = 0,70, desviar vale α·Q_P ≤ 0,70, mientras que continuar vale Q_arribo ≥ 0,70 si el lote se acepta. Por tanto, **continuar es óptimo siempre que el lote vaya a ser aceptado**, y la decisión se reduce a predecir si Q_arribo ≥ Q_min,E. E2 falla porque con c = 0 predice Q_arribo = 0 sin importar cuánto dure el cierre. E3 predice con la duración reportada; acierta casi siempre y falla cuando el reporte sobrestima mucho el cierre (§4.8).

### 4.6 Semántica del rechazo: «statu quo» frente a «contraria»

`datos/e3_rechazo_contraria_vs_statu_quo.csv`. Es el factorial de E3 repetido con `simular(..., rechazo="contraria")`, con los mismos números aleatorios. Cada semántica tiene sus pruebas de Wilcoxon-Holm frente a E1 y E2 del factorial.

**Tabla 9.** E3 en D3 con rechazo «statu quo» y «contraria».

| D3 | E3 «statu quo» (%) | E3 «contraria» (%) | Desvíos sq / c | Escalados sq / c | «Contraria» vs E1: p_Holm | «Contraria» vs E2: p_Holm, % gana |
|---|---|---|---|---|---|---|
| Fresa | 78,1 [73,9; 82,2] | 73,7 [69,5; 77,9] | 30,0 % / 53,3 % | 83,3 % / 73,3 % | 0,209 | 0,024, 47 % |
| Lechuga | 94,2 [93,9; 94,6] | 90,2 [86,7; 93,7] | 0 % / 16,7 % | 76,7 % / 73,3 % | 0,0625 | 1,5·10⁻⁷, 83 % |
| Carne de res | 85,8 [83,5; 88,1] | 81,0 [77,3; 84,6] | 6,7 % / 30,0 % | 80,0 % / 73,3 % | 0,570 | 2·10⁻⁵, 70 % |
| Pollo | 71,0 [68,7; 73,3] | 69,7 [67,7; 71,8] | 76,7 % / 86,7 % | 90,0 % / 80,0 % | 1,2·10⁻⁵ | 0,910, 13 % |

- **«Statu quo» es mejor para E3 en los cuatro productos** (1,3–4,8 pp en D3): rechazar «continuar» ya no desvía un lote que habría llegado. Con «contraria», en fresa E3 sigue por encima de E1 en media (73,7 frente a 62,3 %), pero la diferencia deja de ser significativa (p_Holm = 0,209). En pollo, E3 (69,7 %) y E2 (68,6 %) no difieren de forma significativa (p_Holm = 0,910). No significativo no quiere decir igual: el contraste no detecta la diferencia con 30 réplicas.
- Fuera de D3, las dos semánticas solo difieren en pollo D2 (92,0 frente a 91,2 % con C = 0,5) y D4 (88,7 frente a 87,8 %).
- En la exploración (§4.5), donde desviar es correcto, «statu quo» queda 0–1,7 pp por debajo de «contraria» en las 28 celdas de pérdida total de E1 y 1,3–2,6 pp en las tres de pérdida parcial (máximo 2,59 pp en pollo, Q0 = 1 y 72 h), porque rechazar «desviar» retrasa el desvío hasta la siguiente consulta o el escalamiento.
- **Conclusión de sensibilidad:** la semántica del rechazo no cambia el orden de E3 frente a E2 en fresa, lechuga y res, pero sí su magnitud (1,3–4,8 pp en D3), y en fresa decide si E3 supera a E1 de forma significativa. Debe fijarse con evidencia de las sesiones con operadores (protocolo HITL §8).

### 4.7 Qué cambió respecto a la versión del 2026-11-25 (T-36) y por qué

Detalle por producto y escenario en `auditoria/revisiones/T-46_comparativa.md`. La historia anterior (T-36 frente al 2026-11-20) está en `auditoria/revisiones/T-36_comparativa.md`.

**Tabla 10.** Cambios respecto a la versión del 2026-11-25 y su efecto.

| Cambio | Causa | Efecto en las conclusiones |
|---|---|---|
| Q0 ~ U(0,80; 0,90) en lugar de U(0,95; 1,00); Q0 nominal 0,85 en lugar de 1,0 | T-46: supuesto del documento de ajustes metodológicos (16-nov-2026). **No es ajustar una constante para mejorar una gráfica**: el rango anterior no tenía justificación documentada y el del documento se fijó antes de tener resultados (CLAUDE.md §5 y §11). | **Cambia la lectura de H1, H2 y H3.** En D3, E1 pasa a perder el lote en fresa, res y pollo; E3 pasa de ser igual o peor que E1 a tener el mayor valor medio en fresa, res y pollo; pollo D2 y D4 empiezan a discriminar; las campañas de confianza tienen errores del agente. |
| Rechazo «statu quo» como semántica base; «contraria» pasa a sensibilidad | T-46: el documento de ajustes repite la recomendación rechazada en la consulta siguiente, lo que supone que el lote conserva su destino (CLAUDE.md §6) | E3 mejora 1,3–4,8 pp en D3 y su valor deja de depender de C (§4.3). |
| Paso 6 del script: las dos semánticas con sus propias pruebas | T-46 | `e3_rechazo_contraria_vs_statu_quo.csv` trae p frente a E1 y E2 para las dos (antes solo para una). |
| Textos de las figuras 4 y 5 calculados a partir de los datos | T-46 | Antes decían «E1 y E3 coinciden» y «tasa de acierto = 1,0», ciertos solo con los datos de T-36. |

**Lo que no cambió:** la exploración Q0 × duración (el CSV publicado es idéntico byte a byte al archivado) y, con el código nuevo, la reproducción del caso de T-36, acotada a los archivos verificados por Codex (lote 5):
- **idénticos byte a byte:** `factorial_celdas.csv`, `pruebas_friedman_wilcoxon.csv`, `lmm_valor_recuperado.csv`, `campanas_confianza.csv`, `campanas_confianza_10semillas.csv`, `e3_confianza_fija.csv` y las figuras 3 y 6;
- **mismas cifras, formato ampliado:** `e3_rechazo_contraria_vs_statu_quo.csv` (columna `es_base` y contrastes de las dos semánticas);
- **distintos:** `metadatos.json` (registra la ejecución) y las figuras 4 y 5 (sus textos se calculan con la corrida desde T-46);
- **fuera del comando:** `calibracion_estratificada.json`, `sensibilidad_oat.json`, `frontera_q0_duracion.csv` y la figura 7.

### 4.8 Errores del agente evaluados ex post

A_n se evalúa con la duración real de la disrupción (CLAUDE.md §3.6): mide si la recomendación habría sido la mejor sabiendo cuánto duraría el cierre, no si era razonable con la información disponible.

**Tabla 11.** Recomendaciones incorrectas del agente evaluadas ex post.

| Conjunto | Corridas o viajes con recomendación | Incorrectas | Causa |
|---|---:|---:|---|
| Diseño principal (E3, 4 productos × 5 escenarios × 30 réplicas) | 137 (120 en D3; 17 en pollo D2/D4 y res D4) | **3** (2,2 %): fresa/D3/r29, pollo/D3/r28 y pollo/D3/r29 | Las tres por **error del reporte de vía**: ε = +0,37 a +0,43, que sobrestima la duración del cierre. El agente recomienda desviar y E3 recupera ≈ 69 %, frente a 82–87 % de E1. |
| Campañas de confianza (4 productos × 10 semillas × 40 viajes) | 431 viajes con alerta | **19** (4,4 %): 12 en fresa y 7 en pollo | Margen estrecho frente a Q_min,E: el reporte o la cinética nominal inclinan la decisión del lado equivocado |
| Exploración Q0 × duración (fuera del diseño, rechazo «contraria»; sin cambios desde T-36) | 1 440 | **121** (8,4 %) | 66 por el momento de la recomendación (antes de que empiece el bloqueo) y 55 por la información (error del reporte o cinética nominal) |

**Es el comportamiento especificado, no un error del modelo ni del agente.** El agente aplica la regla de valor esperado de CLAUDE.md §6 con la información que tiene. El error del reporte es una fuente de incertidumbre declarada (§5 de CLAUDE.md), y A_n lo cuenta como incorrecto porque se juzga con la duración real.

El caso de T-36 (pollo/D3/r17, recomendación de desviar por un error del reporte) **ya no es un error con Q0 del caso principal**: con Q0 = 0,80 + 0,10·u el lote de E1 se pierde, y desviar es lo correcto.

**Qué implica para H3 (T-43 y T-44).**
- **H3 pasa a tener variación que contrastar** (§4.2). El nuevo rango de Q0 produce, en fresa y pollo, el margen estrecho que pedía T-44.
- **T-43 sigue abierta:** si A_n se juzgara con la información disponible al decidir, parte de estos errores dejarían de serlo y la variación de la tasa de acierto cambiaría. Es una decisión del equipo y del docente.
- **T-44 puede reducirse a decidir** si bastan las campañas actuales (lechuga y res siguen sin errores) o si hacen falta más campañas o más viajes.

### 4.9 Sensibilidad «lote recién cosechado» (`sensibilidad/q0_095_100/`)

Es el mismo factorial y las mismas campañas con Q0 ~ U(0,95; 1,00), el rango usado hasta T-36, y rechazo «statu quo».

- Solo D3 discrimina (Friedman p < 10⁻⁸ en los cuatro productos).
- El desperdicio es 0 en las 60 celdas.
- E1 no pierde ningún lote.
- E3 iguala a E1 en fresa (84,3 %), lechuga (94,2 %) y res (87,1 %). En pollo queda 0,3 pp por debajo (80,53 frente a 80,86 %; brecha de 0,32 pp), por la recomendación de desviar de pollo/r17.
- E2 ≈ 69 % en todos, con 100 % de desvíos innecesarios.
- En las campañas, el agente no se equivoca: la campaña de la semilla 42 termina con C = 0,899, y las 40 campañas (4 productos × 10 semillas), todas sin errores, terminan entre 0,665 y 0,963.
- **Lectura:** si el lote saliera recién cosechado, el diseño de la propuesta no tendría dilema de desvío, y la mejor estrategia sería esperar, que es lo que hace E3 con su recomendación. La carpeta `sensibilidad/q0_095_100_rechazo_contraria/` reproduce la evidencia de T-36 en los archivos verificados (§4.7).

## 5. Discusión

1. **Escala temporal y margen de calidad.** Con cadena de frío a 4 °C, las disrupciones sin bloqueo total le cuestan al lote de E1 entre 0,9 y 9,6 pp de calidad (§4.1), y el bloqueo de D3 (hasta 45 h), en los lotes que llegan aceptados, entre 3,5 y 18,4 pp (media de 4,9 pp en lechuga, 10,8 en res, 12,9 en fresa y 15,9 en pollo). Que eso baste para que el lote sea rechazado depende del margen con que sale: con Q0 = 0,80–0,90, el bloqueo total de D3 deja a la fresa, la res y el pollo cerca o por debajo de Q_min,E = 0,70; con Q0 ≥ 0,95 (§4.9), no. El desvío solo tiene valor cuando ese margen es estrecho, el bloqueo es muy largo o el producto es muy sensible (pollo). Esto coincide con Zomer y Bhoraskar (2021): redirigir a mercados locales rara vez aumenta el valor neto, salvo con mucha proporción de producto vulnerable.
2. **Por qué falla la regla de I4.0.** No es por velocidad sino por **información**. Q_est (7′) extrapola la capacidad instantánea y con c = 0 da una calidad de arribo nula, así que E2 desvía todos los lotes en D3. Eso solo es correcto en las réplicas en que el lote se perdería: en lechuga, ninguna; en res, el 6,7 %. Con Q0 más bajo, el mismo pesimismo aparece en la falla de frío y en el retraso severo del pollo, donde todos los desvíos de E2 son innecesarios. Es el mecanismo de desuso por falsas alarmas de Parasuraman y Riley (1997).
3. **Dónde aporta la colaboración.** El agente de E3 interpreta el reporte de vía y separa los lotes que llegarían de los que no. Por eso E3 puede superar a la vez a E1 y a E2 en valor medio: en cada réplica escoge la acción adecuada para ese lote, que E1 y E2 no pueden hacer porque siempre aplican la misma.
   - **Sus pérdidas frente a E2** vienen de tres fuentes: el retardo de la decisión (τ_H y el escalamiento a las 2 h), los rechazos del operador y los errores del reporte de vía (§4.1 y §4.8).
   - **Con «statu quo»**, la re-consulta y el escalamiento por segundo rechazo neutralizan el efecto de la confianza en el valor (§4.3). La confianza calibrada importa para el número de escalamientos y para la carga de decisión del operador, no para el valor final.
4. **Decidir con la cinética nominal cuesta poco:** como máximo 0,81 pp en el diseño (E2 en res D4; §4.4). Con ±10 % de incertidumbre en k_ref y Ea, las decisiones dependen sobre todo del reporte de vía y del umbral de aceptación. Un rango más amplio, como el ±20 % del documento de ajustes, aumentaría ese coste (`auditoria/revisiones/T-46_comparativa.md` §7).
5. **Hipótesis.**
   - **H1: apoyo parcial en el diseño principal, solo en D3.**
     - E3 recupera más valor que E1 en fresa (+15,7 pp en el modelo mixto, p = 0,002; Wilcoxon-Holm p = 0,016) y en pollo (+46,5 pp, p < 0,001). En res la diferencia es de +4,3 pp y no significativa, y en lechuga son iguales.
     - E2 recupera más que E1 solo en pollo (+44,1 pp). En lechuga (−24,6 pp) y res (−12,4 pp) recupera menos, y en fresa no difiere (p = 0,20).
     - Ambas desperdician menos que E1 en fresa y pollo (significativo) y en res (no significativo). En el retraso severo (D2) no hay diferencias de desperdicio.
     - En la exploración Q0 × duración, el apoyo descriptivo sigue en 31 de 48 celdas.
   - **H2: sostenida parcialmente.** H2 tiene dos partes: E3 supera a E2 donde la regla desvía de más, y queda por debajo donde el retardo humano **cierra la ventana de desvío**. La primera se confirma. De la segunda solo se observa el costo de esperar: E2 supera a E3 en 16 de las 120 réplicas de D3 (7 en fresa, 0 en lechuga, 2 en res y 7 en pollo), pero E3 no desperdicia en ninguna, así que la ventana de desvío nunca llegó a cerrarse. Por eso el apoyo a H2, tal como se formuló, es parcial.
     - **Primera parte, con más fuerza que antes:** E3 supera a E2 donde la regla desvía de más. En D3 lo hace en el 100 % de las réplicas de lechuga, el 93 % de res y el 70 % de fresa (p_Holm < 10⁻⁴). En pollo D2 y D4 lo hace en todas las réplicas en que E2 desvía (p_Holm = 0,006 en D4).
     - **Segunda parte, observada dentro del diseño pero acotada:** E2 supera a E3 en 16 de 120 réplicas de D3 (7 de fresa, 2 de res, 7 de pollo), por el retardo de la decisión (0,5–1,4 pp), un rechazo con escalamiento por segundo rechazo (1–9 pp) o un desvío tardío por información (4–12 pp). En pollo, donde desviar suele ser necesario, la diferencia entre E3 y E2 (71,0 frente a 68,6 %) no es significativa (p_Holm = 0,135), lo que no prueba que sean equivalentes.
     - **El cierre de la ventana de desvío no se observa:** E3 no desperdicia en ninguna corrida. La evidencia respalda el costo de esperar, no el mecanismo que propone la segunda parte de H2.
   - **H3: apoyo descriptivo, contraste formal pendiente.**
     - En 11 de 40 campañas el agente se equivoca, y la confianza final es menor cuanto menor es la tasa de acierto (Spearman ρ = 0,49; p = 0,0015; 0,78 frente a 0,90).
     - Queda pendiente la definición de A_n (T-43), porque parte de los «errores» son recomendaciones razonables con la información del momento. Lechuga y res siguen sin errores (T-44).

## 6. Limitaciones y desviaciones conocidas

**Tabla 12.** Limitaciones y desviaciones conocidas.

| # | Limitación | Efecto | Acción |
|---|---|---|---|
| L1 | E3 usa el **agente sustituto**, no un LLM. La calibración con un LLM real (T-49, 2026-11-26, `gemini-3.1-flash-lite`, 15 casos estratificados, temperatura 0) dio un acuerdo de 7/15 (47 %) y κ = 0, por debajo del 80 % fijado: el LLM recomendó desviar en todos los casos porque no usó la calidad proyectada con el reporte (`q_est_reporte`) que le indican las instrucciones. Es un hallazgo, no un fallo del software: las 15 respuestas llegaron y eran válidas; es el modelo el que no reproduce la regla. Costo real USD 0 (nivel gratuito de la API; con precios de pago habría sido USD 0,0074). Existe un plan de segunda calibración con el modelo más capaz de Gemini (`gemini-4-carbon`), escrito y guardado (commit `42516ab`, `docs/03_arquitectura_hitl/calibracion_agente.md` §7) **antes de cualquier ejecución**: los mismos 15 casos y semillas, las mismas instrucciones y el mismo criterio (acuerdo ≥ 80 %). **No se ha ejecutado**: la cuenta de la API está en el nivel gratuito, donde ese modelo no tiene cupo. Para correrlo basta activar la facturación en Google AI Studio y lanzar el comando del §7. Costo estimado: unos USD 0,46 (el doble desde el 1 de diciembre de 2026). Si el acuerdo llega al 80 %, el sustituto quedaría validado frente a ese modelo y los resultados de E3 podrían leerse también como los de un agente LLM capaz. Si no llega, ni siquiera el modelo más capaz reproduce la regla: los resultados de E3 seguirían siendo solo de la regla de valor esperado, y quedaría por probar un prompt revisado como calibración nueva con casos nuevos. Queda como trabajo futuro (T-52). | Los resultados de E3 son de la regla de valor esperado («con sustituto»), no de un LLM; el sustituto no queda validado como sustituto de ese LLM | T-52: activar la facturación y ejecutar el preregistro (`docs/03_arquitectura_hitl/calibracion_agente.md` §7–§8) |
| L2 | ~~E3 decide una sola vez por viaje.~~ **Resuelta** (solicitud 2). | — | — |
| L3 | La semántica del rechazo es un supuesto. Desde T-46 la base es «statu quo», del documento de ajustes, y «contraria» se reporta como sensibilidad (§4.6). El documento repite la recomendación rechazada **siempre**; aquí solo si se cumple una condición de nueva decisión (CLAUDE.md §6). | Cambia E3 en 1,3–4,8 pp en D3 y, en fresa, la significación frente a E1 | Calibrar con las sesiones (protocolo HITL §8); decidir la regla de repetición |
| L4 | El agente se equivoca ex post en 3 de 137 corridas del diseño y en 19 de 431 viajes con alerta de las campañas, todos en fresa y pollo. A_n se juzga con la duración real. | H3 solo tiene apoyo descriptivo | Decidir la definición de A_n (T-43) y si hacen falta más campañas (T-44) |
| L5 | No se modela el **costo del desvío** (km de regreso, tiempo, combustible) ni costos de transporte. | Sobrestima a E2 y E3 cuando desvían | Agregar un costo por km de desvío |
| L6 | Contraste con Vensim **no realizado**. Ya existe el modo nominal (`simular(..., nominal=True)`, con Q0 = 0,85 desde T-46) y una prueba que se activa al aparecer `tests/fixtures/vensim/referencia_vensim_nominal.csv`. | La validación externa queda pendiente | `docs/02_modelo_matematico/guia_vensim.md` §6 |
| L7 | Varios parámetros difieren del documento de ajustes: k_ref ±20 % uniforme, Ea U(32; 70,6) kJ/mol, error del reporte log-normal con σ = 0,3, C_0 = 0,7 ~ U(0,5; 0,9), y el operador que solo decide cuando el agente recomienda desviar. | k_ref y el error del reporte mueven los resultados de D3 (`auditoria/revisiones/T-46_comparativa.md` §7) | Decisión del equipo con el docente; no se cambiaron en T-46 |
| L8 | Calidad como índice único y aceptación con umbral duro (0,70 / 0,50). | Produce el efecto de umbral de E1 | Discutir aceptación parcial o precio por calidad |
| L9 | Revisión PRISMA y sesiones con operadores **no ejecutadas**. | El estado del arte es preliminar; τ_H, C_0 y el rechazo siguen como supuestos | Fase 1 y Fase 4 |
| L11 | Las sesiones piloto con personas reales **requieren facturación activa** en el proveedor del asistente de la Sala. En el nivel gratuito de Gemini, Google puede usar el contenido de las peticiones (las preguntas de los participantes) para mejorar sus productos. Hoy la cuenta del equipo está en el nivel gratuito. | Mientras no se active, el asistente con LLM no debe usarse con participantes (sí en modo sin IA) | Activar la facturación antes de las sesiones (protocolo HITL §8) |
| L12 | La revisión de Codex del lote 5 (`auditoria/revisiones/2026-11-26_revision_codex_lote5.md`) dejó **hallazgos de código abiertos**, que no se corrigieron en esta versión:   - **B1:** el asistente de la Sala puede mostrar al participante la decisión que el supervisor simulado toma en el mismo instante del ciclo pendiente;   - **B2:** el freno de costo del script de calibración puede detenerse después de superar el tope;   - **I1–I7 e I11:** detalles del contexto del asistente, la idempotencia de `POST /api/decision`, la protección del resumen de calibración, el conteo de tokens y el saneamiento de errores;   - **M1–M3 y M8:** menores.   Además siguen pendientes los flujos E2E S-01 a S-07 de Antigravity. Ninguno de estos hallazgos cambia las cifras del diseño experimental, que no usa el asistente ni el LLM, pero **afectan a las sesiones piloto con personas (B1) y a cualquier calibración pagada (B2)**, que no deben hacerse hasta corregirlos. | No afectan a los resultados publicados; sí a la validez de las sesiones piloto y de una calibración pagada | Corregir B1, B2 y los demás hallazgos de código antes de las sesiones (lote 5) |
| L10 | ~~Tras un rechazo, el operador no vuelve a ser consultado.~~ **Resuelta** (T-03): nueva decisión cuando continuar ya no tiene valor y desviar sí, y escalamiento al supervisor en el segundo rechazo consecutivo (**SUPUESTO**, CLAUDE.md §6). | Con «statu quo», E3 no desperdicia en ninguna corrida del diseño | Validar la regla de escalamiento en las sesiones (protocolo HITL §8) |

## 7. Conclusiones

1. El modelo es numéricamente sólido. Al 2026-11-26 tiene 344 pruebas automáticas de Python (balance de masa, condiciones extremas, convergencia, reproducibilidad, contratos, API, estadística, saneamiento de logs y finales de línea): 343 aprobadas y 1 a la espera del CSV de Vensim. Están además las 19 pruebas de la web. La ecuación (7′) elimina la división por cero y los resultados no cambian con dt.
2. Con un lote que sale con 80–90 % de calidad, **el bloqueo total del corredor (D3) amenaza la aceptación del lote** en fresa, res y pollo. Esperar (E1) lo pierde en el 7–70 % de las réplicas. Los retrasos y la falla de frío no lo amenazan, pero sí provocan falsas alarmas de la regla automática en pollo.
3. La regla automática de Industria 4.0 (E2) **no pierde ningún lote, pero desvía de más**: todos los lotes en D3, aunque en lechuga y res casi ninguno lo necesitaba, y una parte en D2 y D4 de pollo y en D4 de res, sin necesidad. Recupera ≈ 69 % siempre que desvía.
4. La colaboración humano–IA (E3) **escoge por lote**. Recupera el mayor valor medio en D3 en fresa (78,1 %), res (85,8 %) y pollo (71,0 %), iguala a la mejor estrategia en lechuga y no desperdicia. Sus pérdidas frente a la regla vienen del tiempo de la decisión, de los rechazos y de los errores del reporte de vía, no del cierre de la ventana de desvío.
5. La recomendación para un sistema real tiene dos partes:
   - estimar la **probabilidad de aceptación en destino** con la duración reportada del cierre, en lugar de la capacidad instantánea, y presentarla al operador junto con los dos valores esperados;
   - **volver a consultar** cuando un rechazo previo deje el lote camino de una pérdida segura, y escalar si el operador insiste (implementado en el simulador, T-03; queda por validar con operadores).
6. La calidad del reporte de vía es la variable de diseño más importante para E3: un error de ±40 % en la duración estimada le cuesta hasta 8 pp en fresa y 6 pp en pollo (§4.4).

## 8. Trabajo pendiente antes de publicar

- [x] Corregir L2 y parametrizar L3 en `sim_core`, y volver a correr `scripts/explorar_frontera.py`.
- [x] Repetir la sensibilidad de Q_d en D3.
- [x] Resolver L10 (nueva consulta tras un rechazo) y repetir §4.5 (T-03 y T-36).
- [x] Muestrear la incertidumbre cinética (t34b) y regenerar todos los datos (T-36).
- [x] Adoptar Q0 ~ U(0,80; 0,90) y rechazo «statu quo» como caso principal y regenerar (T-46).
- [ ] Decidir la definición de A_n (T-43) y si hacen falta más campañas de confianza (T-44).
- [ ] Decidir con el docente los demás parámetros que difieren del documento de ajustes (L7).
- [x] Calibrar el LLM real con los 15 casos estratificados (T-49: `gemini-3.1-flash-lite`, 7/15, κ = 0; no superada, `docs/03_arquitectura_hitl/calibracion_agente.md` §6).
- [ ] T-52 (trabajo futuro): ejecutar la segunda calibración preregistrada con `gemini-4-carbon` (`docs/03_arquitectura_hitl/calibracion_agente.md` §7). Requiere activar la facturación; unos USD 0,46, el doble desde el 1-dic-2026.
- [ ] Activar la facturación del proveedor antes de las sesiones piloto con personas (L11).
- [ ] Construir el modelo en Vensim y hacer el contraste nominal de E1 y E2.
- [ ] Ejecutar la búsqueda PRISMA y completar el estado del arte.
- [ ] Hacer las sesiones de operador para calibrar τ_H, C_0 y la semántica del rechazo.

## 9. Reproducibilidad

```bash
# Windows (PowerShell) o WSL con el Python de Windows
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.lock          # versiones fijadas (T-15)
.venv\Scripts\python -m pytest -q                                 # 344 pruebas al 2026-11-26 (1 omitida sin CSV de Vensim)
.venv\Scripts\python scripts\correr_experimentos.py              # ≈ 9 min: web/public/data + datos/ + figuras 3–6
.venv\Scripts\python scripts\explorar_frontera.py                # ≈ 15 min: datos/frontera_q0_duracion.csv + figura 7
.venv\Scripts\python scripts\correr_experimentos.py --q0-recien-cosechado                      # ≈ 4 min: sensibilidad/q0_095_100/
.venv\Scripts\python scripts\correr_experimentos.py --q0-recien-cosechado --rechazo contraria  # ≈ 7 min: reproduce la evidencia de T-36
```

Los metadatos de la ejecución (fecha, commit, si el árbol de git estaba limpio, versiones de Python, NumPy, SciPy, pandas, statsmodels y Matplotlib, semilla, rango de Q0 y semántica del rechazo) están en `datos/metadatos.json`. Con las versiones de `requirements.lock` y la misma semilla, las pruebas de reproducibilidad verifican que una corrida da resultados idénticos byte a byte. La reproducción de la evidencia de T-36 se verificó archivo por archivo (§4.7).

## Referencias

<!-- La lista se genera con scripts/generar_documentos.py a partir de docs/05_entregables/fuentes/referencias.md, con las obras citadas en este documento. -->
