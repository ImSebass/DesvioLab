```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

Este documento reúne **todas las fórmulas** del modelo DesvioLab y los **diagramas** que lo describen. Para cada una explica qué representa, **por qué** se eligió y **cómo se deduce**, con ejemplos numéricos que se pueden comprobar con calculadora. La numeración (1)–(12) es la de la propuesta aprobada; las fórmulas que no están en la propuesta se marcan con letras (A, B, C…).

La fuente normativa es `CLAUDE.md` (§2–§7). Si este documento y `CLAUDE.md` difieren, manda `CLAUDE.md`.

# 1. Cómo se construyó el modelo

El modelo sigue el método de la **dinámica de sistemas** (Sterman, 2000), en cuatro pasos:

1. **Definir el problema y sus límites.** Un lote de producto perecedero viaja de Cúcuta (km 0) a Bucaramanga (km 200), con Pamplona (km 80) como mercado alterno. Queda dentro del modelo lo que cambia por la propia dinámica del viaje (posición, inventario, calidad, decisión, confianza). Queda fuera, como dato de entrada, lo que el sistema no controla (estado de la vía, temperatura, precios, umbrales). Se excluyen los costos de transporte, la flota y la demanda variable.
2. **Plantear la hipótesis dinámica** con un diagrama de bucles causales (Figura 1): qué causa qué y qué bucles de realimentación existen.
3. **Pasar a niveles y flujos** (diagrama de Forrester, Figura 2): cada cantidad que se acumula es un *nivel* y cada cosa que la hace cambiar es un *flujo*. De ahí salen las ecuaciones diferenciales.
4. **Escribir las ecuaciones, resolverlas numéricamente y verificarlas** con pruebas (Barlas, 1996).

| Elemento | Valor |
|---|---|
| Horizonte | 0 a 72 h |
| Unidad de tiempo | hora |
| Unidad de análisis | un lote de I0 = 1 000 kg (supuesto: los indicadores son porcentajes, así que el valor no altera los resultados) |
| Calidad | fracción entre 0 y 1 (1 = recién cosechado) |
| Temperatura | se recibe en °C y se convierte siempre a kelvin: T(K) = T(°C) + 273,15 |

# 2. Los diagramas

## 2.1 Diagrama de bucles causales (Figura 1)

![Figura 1. Diagrama de bucles causales de DesvioLab](diagrama_causal.png)

**Cómo se lee.** Cada flecha une una causa con su efecto. El signo indica la dirección:

- **«+»**: si la causa sube, el efecto sube (y si baja, baja). Ejemplo: temperatura → constante de degradación k(T).
- **«−»**: si la causa sube, el efecto baja. Ejemplo: capacidad de la ruta c(t) → tiempo de tránsito remanente.
- **‖**: retardo de información (el efecto tarda en llegar).

**Cómo se sabe si un bucle es de refuerzo o de balance.** Se cuentan los signos «−» a lo largo del bucle. Si el número es **par**, el bucle es de **refuerzo (R)**: amplifica los cambios. Si es **impar**, es de **balance (B)**: los corrige y busca un equilibrio.

| Bucle | Cadena causal | Signos «−» | Tipo | Qué significa |
|---|---|---|---|---|
| B1 · Desvío correctivo | Q_est → alerta (−) → recomendación (+) → decisión de desvío (+) → tiempo remanente (−) → Q_est (−) | 3 (impar) | Balance | Cuando la calidad esperada cae, se recomienda desviar; el desvío acorta el viaje y la calidad esperada se recupera. |
| B2 · Agotamiento de la calidad | Q → flujo de degradación (+) → Q (−) | 1 (impar) | Balance | Cuanta más calidad queda, más rápido se pierde en términos absolutos; al bajar Q, el deterioro se frena. |
| R1 · Confianza humano–máquina | C → decisión (+) → inventario rescatado (+) → acierto percibido (+) → C (+) | 0 (par) | Refuerzo | Si el operador acepta y el agente acierta, la confianza sube y se aceptan más recomendaciones. |
| B3 · Calibración de la confianza | C → decisión (+) → desvíos innecesarios (+) → acierto percibido (−) → C (+) | 1 (impar) | Balance | Si se aceptan desvíos que no hacían falta, la confianza baja (el «desuso» de Parasuraman y Riley, 1997). |

**De dónde sale.** Las variables y relaciones vienen de la propuesta: la calidad se degrada según la temperatura (cinética de la literatura); la disrupción alarga el viaje; la decisión de desviar acorta la exposición; y, en Industria 5.0, el humano decide con una confianza que se ajusta según la experiencia. Los elementos en azul (precio α, reporte de vía, desvíos innecesarios, acierto percibido) se agregaron en la versión 1.0 para que el diagrama reflejara lo implementado. Hay dos retardos: el tiempo de respuesta del operador τ_H (dentro del viaje) y el paso del resultado del viaje a la confianza (entre viajes).

## 2.2 Diagrama de niveles y flujos — Forrester (Figura 2)

![Figura 2. Diagrama de Forrester de DesvioLab](forrester.png)

**Cómo se lee:**

| Símbolo | Significado | Ejemplos |
|---|---|---|
| Rectángulo | **Nivel** (stock): algo que se acumula | Posición X, inventario I, calidad Q, entregado E |
| Tubo con válvula (círculo) | **Flujo**: lo que llena o vacía un nivel | avance principal, degradación k·Q, F_E, F_D, F_W |
| Nube | Fuente o sumidero fuera del límite del modelo | la calidad perdida «sale» del sistema |
| Óvalo | **Variable auxiliar**: se calcula a partir de otras | k(T), τ_rem, Q_est, δ, φ |
| Flecha punteada | Enlace de información | k(T) influye en la degradación |

**De dónde salen las ecuaciones.** La regla de la dinámica de sistemas es: *la variación de un nivel es igual a lo que entra menos lo que sale*.

$$\frac{d\,\text{Nivel}}{dt} = \text{flujos de entrada} - \text{flujos de salida} \qquad (A)$$

Aplicada a cada rectángulo de la Figura 2, da las ecuaciones (1), (3), (9), (10) y (11) de las secciones siguientes. Por ejemplo, el inventario a bordo I tiene tres salidas (F_E, F_D, F_W) y ninguna entrada; por eso dI/dt = −(F_E + F_D + F_W).

| Nivel | Unidad | Entra | Sale |
|---|---|---|---|
| X: posición en la ruta principal | km | avance principal | — |
| Y: distancia recorrida hacia Pamplona tras desviar | km | avance hacia Pamplona | — |
| I: inventario a bordo | kg | — | F_E, F_D, F_W |
| Q: calidad del lote | fracción | — | degradación k·Q |
| E, R, W: entregado, rescatado, perdido | kg | F_E, F_D, F_W | — |
| S_E, S_R: calidad acumulada de lo entregado y lo rescatado | kg | F_E·Q, F_D·Q | — |

## 2.3 Geometría del corredor (Figura 3)

![Figura 3. Distancias que usan las fórmulas de tiempo restante](corredor.png)

Esta figura no está en la propuesta; se incluye porque explica las distancias d_pre y d_post de la sección 6.

# 3. Calidad del producto

## 3.1 Cinética de primer orden — ecuación (1)

$$\frac{dQ}{dt} = -k(T)\,Q(t) \qquad (1)$$

**Qué dice.** La calidad baja a una velocidad proporcional a la calidad que queda.

**Por qué esta forma.** Los artículos de donde salen los parámetros (Yan et al., 2015; Torres-Sánchez et al., 2020; Limbo et al., 2010; Yimenu et al., 2019) ajustaron sus datos de deterioro con un modelo de primer orden con R² entre 0,98 y 0,999. Usar la misma forma permite usar sus constantes sin transformarlas.

**Cómo se resuelve** (con k constante). Es una ecuación de variables separables:

$$\frac{dQ}{Q} = -k\,dt \;\Rightarrow\; \ln Q(t) - \ln Q_0 = -k\,t \;\Rightarrow\; Q(t) = Q_0\,e^{-k\,t} \qquad (B)$$

La calidad decae de forma exponencial. Esta solución cerrada es la que usan las estimaciones Q_est de la sección 6.

**Ejemplo.** Fresa a 4 °C, k = 0,0040 h⁻¹, durante el viaje normal de τ0 = 200/30 ≈ 6,67 h: Q/Q0 = e^(−0,0040 × 6,67) = e^(−0,0267) = 0,9737. El lote pierde un 2,6 % de su calidad (valor de la tabla de verificación de `CLAUDE.md` §4).

## 3.2 Ecuación de Arrhenius — ecuación (2)

$$k(T) = k_{ref}\,\exp\!\left[\frac{E_a}{R_g}\left(\frac{1}{T_{ref}} - \frac{1}{T}\right)\right] \qquad (2)$$

**Qué dice.** Cuánto se acelera el deterioro cuando la temperatura sube.

**Cómo se deduce.** La forma clásica de Arrhenius es k(T) = A·exp(−E_a/(R_g·T)), donde A es un factor que no se conoce bien. Si se escribe para la temperatura de referencia, k_ref = A·exp(−E_a/(R_g·T_ref)), y se dividen las dos expresiones, A se cancela:

$$\frac{k(T)}{k_{ref}} = \exp\!\left[-\frac{E_a}{R_g T} + \frac{E_a}{R_g T_{ref}}\right] = \exp\!\left[\frac{E_a}{R_g}\left(\frac{1}{T_{ref}} - \frac{1}{T}\right)\right]$$

**Por qué así.** La literatura reporta k medida a una temperatura concreta (4 °C) y E_a. Con esta forma solo se necesitan esos dos datos por producto. A 4 °C (T = T_ref) el paréntesis vale 0 y k = k_ref.

**Ejemplo.** Fresa, de 4 °C a 15 °C:

- E_a/R_g = 36 700 / 8,314 = 4 414 K;
- 1/277,15 − 1/288,15 = 0,0036082 − 0,0034704 = 0,0001377 K⁻¹;
- exponente: 4 414 × 0,0001377 = 0,608; e^0,608 = 1,837;
- k(15 °C) = 0,0040 × 1,837 = **0,00735 h⁻¹**: la fresa se deteriora 1,8 veces más rápido.

**Importante:** la temperatura debe estar en **kelvin**. Con grados Celsius, 1/4 − 1/15 daría un resultado absurdo; la prueba `test_units.py` vigila esta conversión.

## 3.3 Constante a partir de la vida útil — fórmula (C)

$$k_{ref} = \frac{\ln 2}{t_{vida\ útil}(4\,°C)} \qquad (C)$$

**Cómo se deduce.** La convención adoptada es que la vida útil es el tiempo en que la calidad cae a la mitad. Con (B): Q0·e^(−k·t) = 0,5·Q0 ⇒ e^(−k·t) = 1/2 ⇒ k·t = ln 2.

**Ejemplo.** Fresa: t = ln 2 / 0,0040 = 0,6931 / 0,0040 = 173,3 h ≈ 7,2 días, igual a la vida útil que reporta la literatura. `test_shelf_life.py` comprueba esto para los cuatro productos con un margen de ±1 %.

| Producto | E_a (kJ/mol) | k_ref a 4 °C (h⁻¹) | Vida útil a 4 °C | k(15 °C) (h⁻¹) | Aceleración a 15 °C |
|---|---|---|---|---|---|
| Fresa | 36,7 | 0,00400 | 173,3 h (7,2 d) | 0,00735 | × 1,8 |
| Lechuga | 59,5 | 0,00139 | 498,7 h (20,8 d) | 0,00372 | × 2,7 |
| Carne de res | 87,9 | 0,00325 | 213,3 h (8,9 d) | 0,01394 | × 4,3 |
| Pollo | 81,7 | 0,00499 | 138,9 h (5,8 d) | 0,01932 | × 3,9 |

Se ve por qué la E_a importa: la carne de res, con la E_a más alta, es la más sensible a una falla del frío (escenario D4).

# 4. Inventario y destino del lote

## 4.1 Balance de inventario — ecuación (3)

$$\frac{dI}{dt} = -(F_E + F_D + F_W), \qquad \frac{dE}{dt} = F_E, \qquad \frac{dR}{dt} = F_D, \qquad \frac{dW}{dt} = F_W \qquad (3)$$

**Por qué.** Es la regla (A) aplicada al inventario: lo que sale del camión entra en uno de tres destinos. Al sumar las cuatro ecuaciones, el resultado es cero:

$$\frac{d}{dt}(I + E + R + W) = 0 \;\Rightarrow\; I + E + R + W = I_0 \text{ en todo instante} \qquad (D)$$

Es la **conservación de la masa**: ningún kilo aparece ni desaparece. `test_mass_balance.py` comprueba que el error es menor que 10⁻⁹·I0.

## 4.2 Los tres flujos — ecuaciones (4), (5) y (6)

$$F_E = (1-\delta)(1-\varphi)\,a_E\,\frac{I}{\tau_u} \qquad (4)$$
$$F_D = \delta\,(1-\varphi)\,a_D\,\frac{I}{\tau_u} \qquad (5)$$
$$F_W = \varphi\,\frac{I}{\tau_W} \qquad (6)$$

**Las variables de interruptor (valen 0 o 1):**

| Variable | Vale 1 cuando… |
|---|---|
| δ | se decidió desviar a Pamplona |
| φ | el lote fue rechazado: Q < Q_min,D = 0,50 en cualquier momento, o llegó a Bucaramanga con Q < Q_min,E = 0,70 |
| a_E | el camión llegó a Bucaramanga (X ≥ 200 km) |
| a_D | el camión llegó a Pamplona tras desviar |

Las cuatro son **enclavadas**: una vez valen 1 no vuelven a 0 (un lote desviado no «se arrepiente», uno rechazado no se recupera). `test_latches.py` lo comprueba.

**Por qué los productos de interruptores.** Multiplicar por (1 − δ), (1 − φ) y a_E «enciende» cada flujo solo en la situación correcta. Por ejemplo, F_E ≠ 0 solo si no se desvió (δ = 0), no fue rechazado (φ = 0) y ya llegó a Bucaramanga (a_E = 1). Así un solo juego de ecuaciones cubre todos los casos sin «si… entonces».

**Por qué I/τ_u.** Es un vaciado de primer orden: el descargue saca cada hora una fracción 1/τ_u de lo que queda. Con τ_u = 1 h, en una hora se descarga el 63 % (1 − e⁻¹) y en cinco horas más del 99 %. El mismo razonamiento vale para el descarte, con τ_W = 1 h (supuesto: la propuesta no da el valor).

## 4.3 Co-flujos de calidad — ecuación (11)

$$\frac{dS_E}{dt} = F_E\,Q, \qquad \frac{dS_R}{dt} = F_D\,Q \qquad (11)$$

**Qué miden.** No basta saber cuántos kilos se entregaron: también importa con qué calidad. S_E acumula «kilos × calidad» en el momento en que cada kilo se entrega. Si se entregan 1 000 kg con Q = 0,8, entonces S_E = 800.

**Para qué sirve.** La calidad media de lo vendido es:

$$Q_m = \frac{S_E + S_R}{E + R} \qquad (E)$$

Si no se vendió nada (E + R = 0), Q_m no está definida y se reporta como `null`.

# 5. Movimiento del camión

## 5.1 Ruta principal — ecuación (9)

$$\frac{dX}{dt} = (1-\delta)(1-a_E)\,v_0\,c_{ef}, \qquad c_{ef} = \begin{cases} 1 & X < L_P \\ c(t) & X \ge L_P \end{cases} \qquad (9)$$

**Por qué.** La velocidad es la nominal v0 = 30 km/h multiplicada por la capacidad efectiva de la vía. Antes de Pamplona la vía nunca está afectada (c_ef = 1); después, la capacidad es c(t): 1 normal, 0,6 o 0,3 en los retrasos y 0 en el bloqueo. Los factores (1 − δ) y (1 − a_E) detienen el avance si se desvió o si ya llegó.

## 5.2 Camino a Pamplona — ecuación (10)

$$\frac{dY}{dt} = \delta\,(1-a_D)\,v_0, \qquad a_D = 1 \iff Y \ge |X(t_\delta) - L_P| \qquad (10)$$

**Por qué.** Al desviar, X se congela en su valor X(t_δ) y empieza a contar Y, la distancia recorrida hacia Pamplona. Si el camión no había llegado a Pamplona, sigue hacia adelante; si ya la había pasado, regresa. En los dos casos la distancia es |X(t_δ) − 80|, y el regreso va a velocidad v0 porque la vía ya recorrida **no está afectada** por la disrupción (`test_return_route.py`).

# 6. Las estimaciones para decidir

## 6.1 Calidad estimada al llegar — ecuación (7′) corregida

Para decidir, hay que predecir con qué calidad llegaría el lote a Bucaramanga si sigue. De la solución (B), si k no cambia durante el resto del viaje:

$$Q_{est}(t) = Q(t)\,\exp[-k(T)\,\tau_{rem}(t)] \qquad (7')$$

donde τ_rem es el tiempo que falta. Ese tiempo se divide en dos tramos (Figura 3), con tiempo = distancia / velocidad:

$$d_{pre} = \max(L_P - X, 0), \qquad d_{post} = \max(L - \max(X, L_P), 0)$$
$$\tau_{rem} = \frac{d_{pre}}{v_0} + \frac{d_{post}}{v_0\,c(t)}$$

**El problema de la propuesta.** En un bloqueo total, c(t) = 0 y el segundo término divide por cero. En Python eso produce un error o un valor infinito sin control. Hay que razonar el límite: cuando c → 0⁺, el tiempo restante crece sin límite, τ_rem → ∞, y por tanto Q_est = Q·e^(−∞) → 0. **Si la vía no se abre nunca, el lote no llega.**

**La forma implementada** separa los casos para no dividir nunca por cero:

| Caso | τ_rem |
|---|---|
| Ya llegó (a_E = 1 o X ≥ L) | 0 |
| No queda tramo afectado (d_post = 0) | d_pre / v0 |
| Vía cerrada (c ≤ 10⁻⁹) | +∞, y entonces Q_est = 0 |
| En otro caso | d_pre/v0 + d_post/(v0·c) |

**Por qué es «miope».** Supone que la capacidad actual c(t) durará para siempre. Es la estimación que usa **E2**: ante cualquier bloqueo, Q_est = 0 < Q_d y desvía de inmediato, aunque el cierre vaya a durar poco. `test_q_est.py` comprueba que da un valor finito entre 0 y 1 para c ∈ {0; 10⁻¹²; 10⁻⁶; 0,3; 1} y X ∈ {0; 79; 80; 150; 200}.

## 6.2 Calidad estimada con el reporte de vía — fórmula (F)

El agente de E3 recibe un **reporte** con la duración estimada del cierre, D̂ = D_real·(1 + ε), donde ε es el error del reporte. El cierre terminaría en t̂_fin = t_inicio + D̂. En lugar de suponer que la capacidad actual es eterna, el agente calcula el tiempo restante en tres partes: llegar al tramo, esperar o avanzar despacio hasta t̂_fin, y terminar a velocidad normal.

**Caso de bloqueo total (c = 0):**

$$\tau_{rem,rep} = \frac{d_{pre}}{v_0} + \max(\hat t_{fin} - t_{llegada\ al\ tramo}, 0) + \frac{d_{post}}{v_0}, \qquad t_{llegada\ al\ tramo} = t + \frac{d_{pre}}{v_0} \qquad (F)$$

**Caso de retraso parcial (0 < c < 1).** Hasta t̂_fin el camión avanza a v0·c. Si en ese tiempo alcanza a cubrir d_post, τ = d_pre/v0 + d_post/(v0·c). Si no, recorre v0·c·espera km despacio y el resto a v0.

$$Q_{est,rep} = Q\,\exp(-k\,\tau_{rem,rep})$$

**Por qué.** Este valor es **finito incluso con c = 0**, así que E3 puede concluir que conviene esperar ante un bloqueo corto. Es el mecanismo de la hipótesis H2.

## 6.3 Calidad estimada en Pamplona — fórmula (G)

$$Q_{P} = Q\,\exp\!\left(-k\,\frac{|X - L_P|}{v_0}\right) \qquad (G)$$

**Por qué.** El camino a Pamplona nunca está afectado, así que el tiempo es la distancia dividida por v0, hacia adelante o de regreso.

## 6.4 Valor esperado de cada opción — fórmulas (H₁) y (H₂)

$$VE_{continuar} = \begin{cases} Q_{est,rep} & \text{si } Q_{est,rep} \ge Q_{min,E} = 0{,}70 \\ 0 & \text{si no} \end{cases} \qquad (H_1)$$
$$VE_{desviar} = \begin{cases} \alpha\,Q_P & \text{si } Q_P \ge Q_{min,D} = 0{,}50 \\ 0 & \text{si no} \end{cases} \qquad (H_2)$$

**Qué dicen.** El valor de cada opción es el precio relativo por la calidad con que llega: 1 en Bucaramanga y α = 0,70 en Pamplona. Si el lote sería rechazado en el destino, esa opción vale 0. El agente recomienda la opción de mayor valor esperado.

**Consecuencia.** Como α = Q_min,E = 0,70, desviar vale como máximo 0,70·Q_P < 0,70 ≤ VE_continuar cuando el lote se aceptaría en Bucaramanga. Por eso **el agente solo recomienda desviar cuando continuar ya no tiene valor** (VE_continuar = 0 y VE_desviar > 0).

## 6.5 Ejemplo completo: fresa en el bloqueo total (D3), modo nominal

Datos: Q0 = 0,85; el cierre empieza a las 2 h y dura 36 h (hasta las 38 h); k = 0,0040 h⁻¹. A las 2 h el camión está en X = 60 km. Las cifras siguientes no cuentan la pequeña pérdida durante el descargue.

| Estrategia | Qué calcula a las 2 h | Decisión | Resultado aproximado |
|---|---|---|---|
| E1 | nada | sigue | Llega a Pamplona a las 2,67 h, espera hasta las 38 h y recorre 120 km en 4 h. Llega a las 42 h con Q = 0,85·e^(−0,004·42) = 0,719 ≥ 0,70: **aceptado**. Valor recuperado ≈ 0,719/0,85 = 84,5 %. |
| E2 | Q_est (7′) = 0, porque c = 0 | desvía | Recorre 20 km hasta Pamplona (0,67 h) y llega con Q ≈ 0,841. Valor recuperado ≈ 0,70·0,841/0,85 = 69,3 %. **Desvío innecesario.** |
| E2R | Lo mismo que el agente de E3 (fila siguiente) | continúa, sin esperar a nadie | Igual que E1: ≈ 84,5 %. |
| E3 | τ_rep = 0,67 + (38 − 2,67) + 4 = 40 h → Q_est,rep = 0,85·e^(−0,16) = 0,724 | recomienda continuar (0,724 > 0,70·0,848 = 0,593) | Igual que E1 si el operador acepta: ≈ 84,5 %. |

**Por qué el agente puede fallar.** Si el reporte sobrestima el cierre, Q_est,rep baja. El umbral está en e^(−0,004·τ) = 0,70/0,85, es decir, τ ≈ 48,5 h, lo que ocurre con un error ε > +0,24 (D̂ > 44,6 h). En ese caso el agente recomienda desviar aunque esperar habría salvado el lote. Eso explica los pocos errores ex post registrados, todos con ε entre +0,37 y +0,43. Juzgados ex ante (sección 7), ya no son errores: con la información que tenía, desviar era lo que convenía.

# 7. Confianza del operador — ecuación (12)

$$C_{n+1} = C_n + \lambda\,(A_n - C_n), \qquad \lambda = 1 - e^{-1/\tau_C}, \qquad p_{acep} = C_n \qquad (12)$$

**Qué dice.** Tras cada viaje n, la confianza se mueve una fracción λ hacia el resultado: A_n = 1 si la recomendación del agente era la mejor **con la información que tenía al recomendar** (ex ante), y 0 si no. El operador acepta con probabilidad igual a su confianza.

**Cómo se juzga A_n ex ante (T-56).** Nadie conoce la duración real del cierre al recomendar, así que el valor esperado de cada acción se promedia sobre lo que podría pasar:

$$\overline{VE}_a=\frac{1}{N}\sum_{\varepsilon,\,z_k,\,z_E} VE_a(\varepsilon, z_k, z_E), \qquad A_n = \mathbb 1\left[\overline{VE}_{rec} \ge \overline{VE}_{alt}\right]$$

con la duración D = D̂/(1 + ε) en 41 cuantiles de ε ~ N(0; 0,2) truncada a ±0,5, y k_ref y Ea en 11 y 7 cuantiles de su ±10 % (Ea solo si T ≠ 4 °C). Es una cuadratura determinista: no usa números aleatorios. El acierto con la duración real (ex post) se publica para comparar, pero ya no mueve la confianza.

**Cómo se deduce λ.** Se piensa la confianza como un ajuste de primer orden hacia A, con constante τ_C medida en viajes: dC/dn = (A − C)/τ_C. Con A fijo durante un viaje, la solución en un intervalo de un viaje es:

$$C_{n+1} = A_n + (C_n - A_n)\,e^{-1/\tau_C} = C_n + \left(1 - e^{-1/\tau_C}\right)(A_n - C_n)$$

que es (12). El ajuste es un **suavizado exponencial**: los viajes recientes pesan más que los antiguos.

**Ejemplo.** Con τ_C = 5 viajes (supuesto), λ = 1 − e^(−0,2) = 0,181. Desde C0 = 0,5, un acierto lleva C a 0,5 + 0,181·0,5 = 0,591. Tras diez aciertos seguidos, C = 1 − 0,5·e^(−2) = 0,932.

**Cómo se usa la tirada de aceptación.** En cada viaje se sortea una sola u entre 0 y 1, y el operador acepta si u < C_n. Si rechaza, en el modo base («statu quo») el camión mantiene su destino. El ciclo de E3 es: detección → alerta → recomendación → decisión (tras τ_H) → ejecución → actualización de C con (12).

# 8. Indicadores de desempeño

## 8.1 Valor recuperado (indicador principal)

$$\text{Valor recuperado (\%)} = 100\cdot\frac{S_E + \alpha\,S_R}{I_0\,Q_0} \qquad (I)$$

**Cómo se deduce.** El valor de lo vendido es kilos × calidad × precio relativo: S_E·1 en Bucaramanga y S_R·α en Pamplona. Se divide por el valor que tenía el lote al salir, I0·Q0, para que sea un porcentaje: 100 % si todo llega a Bucaramanga sin perder calidad.

## 8.2 Desperdicio, inventario aprovechado y pérdida de calidad

$$\text{Desperdicio (\%)} = 100\cdot\frac{W}{I_0}, \qquad \text{Aprovechado (\%)} = 100\cdot\frac{E + R}{I_0}, \qquad \text{Pérdida} = Q_0 - Q_m \qquad (J)$$

Por la conservación (D), al final del viaje (I = 0) se cumple que aprovechado = 100 − desperdicio. Si no se vendió nada, la pérdida de calidad se reporta como Q0.

## 8.3 Índice de resiliencia — ecuación (8)

$$IR = \frac{1}{t_f - t_0}\int_{t_0}^{t_f}\frac{P(t)}{P_0}\,dt, \qquad P(t) = p_{dest}\,I(t)\,Q(t) + S_E(t) + \alpha\,S_R(t), \qquad P_0 = I_0\,Q_0 \qquad (8)$$

con p_dest = 1 si no se ha desviado y α si se desvió.

**Qué mide.** P(t) es el valor comercial del lote en cada instante: lo que va a bordo, valorado al precio del destino actual, más lo ya vendido. El IR es el **promedio en el tiempo** de ese valor relativo, es decir, el área bajo la curva dividida por la duración. Dos viajes con el mismo valor final tienen distinto IR si en uno el valor cayó antes o se mantuvo bajo más tiempo. Es la idea habitual de medir la resiliencia por el área bajo la curva de desempeño.

**Cómo se calcula.** Con la regla del trapecio sobre los puntos de la simulación, incluidos los instantes de los eventos:

$$IR \approx \frac{1}{t_f - t_0}\sum_i \frac{(t_{i+1} - t_i)}{2}\left[\frac{P(t_i)}{P_0} + \frac{P(t_{i+1})}{P_0}\right] \qquad (K)$$

# 9. Resolución numérica

## 9.1 Runge-Kutta de cuarto orden (RK4)

Las ecuaciones se agrupan en un vector de estado y = [X, Y, I, Q, E, R, W, S_E, S_R] con dy/dt = f(t, y). Con paso h = dt = 0,25 h:

$$k_1 = f(t,\,y), \quad k_2 = f\!\left(t+\tfrac{h}{2},\,y+\tfrac{h}{2}k_1\right)$$
$$k_3 = f\!\left(t+\tfrac{h}{2},\,y+\tfrac{h}{2}k_2\right), \quad k_4 = f(t+h,\,y+h\,k_3)$$
$$y(t+h) = y(t) + \frac{h}{6}\,(k_1 + 2k_2 + 2k_3 + k_4) \qquad (L)$$

**Por qué RK4.** Promedia cuatro pendientes dentro del paso, y su error global es proporcional a h⁴: si el paso se reduce a la mitad, el error baja unas 16 veces. Es el método de paso fijo más usado en dinámica de sistemas (también lo ofrece Vensim). `test_convergence.py` comprueba que con dt = 0,25 h y dt = 0,125 h los indicadores difieren menos del 1 %.

## 9.2 Eventos y bisección

Los interruptores (δ, φ, a_E, a_D) y los cambios de c(t) y T(t) hacen saltar el sistema de forma brusca. Si un salto cae dentro de un paso, RK4 lo promediaría mal. Por eso cada evento se escribe como una función g(t) que cambia de signo cuando ocurre. Por ejemplo, para la llegada a Bucaramanga: g(t) = X(t) − 200.

**Bisección.** Si g cambia de signo entre a y b, se evalúa el punto medio m = (a + b)/2, se conserva la mitad donde está el cambio de signo y se repite hasta que |b − a| < 10⁻⁶ h. Cada iteración divide el intervalo por dos, así que hacen falta unas log₂(0,25 / 10⁻⁶) ≈ 18 iteraciones. Luego se avanza exactamente hasta el evento, se aplica el cambio y se continúa.

# 10. Incertidumbre y muestreo Monte Carlo

Cada réplica r usa la semilla 42 + r. Así **las cuatro estrategias enfrentan exactamente el mismo viaje** (números aleatorios comunes) y las diferencias se deben solo a la forma de decidir.

| Variable | Distribución | Fórmula |
|---|---|---|
| Calidad inicial | uniforme | Q0 = 0,80 + 0,10·u, con u ~ U(0, 1) |
| Inicio de la disrupción | uniforme | U(0, 4) h |
| Duración | ±25 % | D = D_nominal·U(0,75; 1,25) |
| Error del reporte | normal truncada | ε ~ N(0; 0,2) recortada a ±0,5; D̂ = D·(1 + ε) |
| Retardo del operador | uniforme | τ_H ~ U(0,5; 3) h |
| Cinética | normal truncada | k_ref = k_nom·(1 + z_k), E_a = E_a,nom·(1 + z_E), z ~ N(0; 0,05) recortada a ±0,10 |

**Normal truncada por rechazo.** Se sortea una normal y, si cae fuera del rango, se descarta y se vuelve a sortear. Así la forma de campana se conserva dentro del rango.

**Por qué las estrategias usan la cinética nominal.** El lote se degrada con los valores sorteados (la «realidad»), pero E2, E2R y E3 predicen con los valores de la tabla (lo que sabría una empresa). Es un supuesto realista que se pone a prueba en el análisis de sensibilidad.

# 11. Estadística para comparar las estrategias

Cada escenario tiene 30 réplicas pareadas con 4 estrategias (E1, E2, E2R y E3). Como los datos no siguen una distribución normal (muchos valores repetidos en 0 % o cerca de 70 % y 85 %), se usan pruebas **no paramétricas**, basadas en rangos.

## 11.1 Prueba de Friedman

En cada réplica se ordenan las 4 estrategias de peor a mejor (rangos 1 a 4) y se suman los rangos R_j de cada estrategia sobre las n = 30 réplicas:

$$\chi^2_F = \frac{12}{n\,k\,(k+1)}\sum_{j=1}^{k}R_j^2 - 3\,n\,(k+1), \qquad k = 4 \qquad (M)$$

**Por qué.** Si las estrategias fueran iguales, cada una sumaría en promedio n(k + 1)/2 = 75, y χ²_F sería cercano a 0. Cuanto más se alejan las sumas, mayor es χ²_F y menor el p-valor. Si p < 0,05, hay al menos una diferencia. El tamaño del efecto es la W de Kendall, W = χ²_F/(n(k − 1)), entre 0 (sin acuerdo) y 1 (el mismo orden en todas las réplicas).

## 11.2 Wilcoxon de rangos con signo y corrección de Holm

Para cada par de estrategias se calcula la diferencia por réplica, se ordenan los valores absolutos y se suman los rangos de las diferencias positivas y negativas. Si una estrategia es mejor, una de las dos sumas domina.

**Corrección de Holm.** Hay seis comparaciones (E2–E1, E2R–E1, E3–E1, E2R–E2, E3–E2 y E3–E2R), y cuantas más se hacen, más fácil es encontrar una diferencia por azar. Holm ordena los p-valores de menor a mayor y multiplica el i-ésimo por (m − i + 1), con m = 6, conservando el orden:

$$p_{(i)}^{adj} = \max_{j \le i}\left[(m - j + 1)\,p_{(j)}\right], \qquad m = 6 \qquad (N)$$

Dos de las comparaciones separan los efectos que interesan a H2: **E2R − E2** es el valor de la información del reporte de vía y **E3 − E2R**, el del humano en el circuito.

Cada p ajustado se limita a 1. El tamaño del efecto es la correlación biserial de rangos r, entre −1 y 1.

**Regla del proyecto.** Si una prueba no se puede calcular (por ejemplo, todas las diferencias son cero), el p-valor se reporta como `null` con su motivo, nunca como 1 inventado (`CLAUDE.md` §7).

## 11.3 Modelo lineal mixto (complemento)

$$y_{rs} = \mu + \beta_s + b_r + e_{rs}, \qquad b_r \sim N(0, \sigma^2_{réplica}), \qquad e_{rs} \sim N(0, \sigma^2) \qquad (O)$$

y_rs es el valor recuperado de la réplica r con la estrategia s; β_s, el efecto fijo de la estrategia; y b_r, un efecto aleatorio que recoge que cada réplica es un «viaje» distinto, más o menos favorable para todas las estrategias. Se ajusta con `statsmodels`.

# 12. Resumen de supuestos que no vienen de la propuesta

| Supuesto | Valor | Por qué |
|---|---|---|
| τ_W (descarte) | 1 h | La propuesta no lo da; igual a τ_u |
| I0 | 1 000 kg | Los indicadores son relativos |
| τ_C, C0 | 5 viajes; 0,5 | Confianza inicial neutra; se calibran en sesiones con personas |
| Q0 | U(0,80; 0,90) | Documento de ajustes metodológicos del equipo (lote con 1–2 días de cosecha y acopio) |
| Incertidumbre cinética | ±10 % | No publicada en las fuentes |
| Una sola tirada de aceptación por viaje | — | Simplificación; queda como decisión abierta |
| Rechazo «statu quo» | el lote mantiene su destino | Documento de ajustes metodológicos |
| El supervisor aplica la recomendación | — | Conducta más simple; debe validarse con el docente |
| A_n ex ante | Acierto con la información disponible al recomendar | El operador solo aprende de lo que puede observar (T-56) |
| Extensiones activables | Apagadas en el caso base | Inercia térmica, costo del desvío, capacidad de Pamplona, aceptación logística y correlación cinética; solo como sensibilidad (`CLAUDE.md` §5.1) |

# Referencias

Barlas, Y. (1996). Formal aspects of model validity and validation in system dynamics. *System Dynamics Review, 12*(3), 183–210.

Benavides, O. L., Pinta, K. L., Chamorro, P. A., y Cerón, A. F. (2018). Kinetic modeling of deterioration of strawberry (*Fragaria x ananassa* Duch cv. Albion) grown in Cumbal (Colombia). *Advance Journal of Food Science and Technology, 15*(SPL), 77–82. https://doi.org/10.19026/ajfst.15.5875

Limbo, S., Torri, L., Sinelli, N., Franzetti, L., y Casiraghi, E. (2010). Evaluation and predictive modeling of shelf life of minced beef stored in high-oxygen modified atmosphere packaging at different temperatures. *Meat Science, 84*(1), 129–136.

Parasuraman, R., y Riley, V. (1997). Humans and automation: Use, misuse, disuse, abuse. *Human Factors, 39*(2), 230–253. https://doi.org/10.1518/001872097778543886

Sterman, J. D. (2000). *Business dynamics: Systems thinking and modeling for a complex world*. Irwin/McGraw-Hill.

Torres-Sánchez, R., Martínez-Zafra, M. T., Castillejo, N., Guillamón-Frutos, A., y Artés-Hernández, F. (2020). Real-time monitoring system for shelf life estimation of fruit and vegetables. *Sensors, 20*(7), Artículo 1860. https://doi.org/10.3390/s20071860

Yan, C., Liu, S., Jia, L., et al. (2015). Efecto de diferentes temperaturas de almacenamiento sobre la tasa de respiración y la calidad de la fresa [en chino]. *Journal of Refrigeration, 36*(5), 37–42. https://doi.org/10.3969/j.issn.0253-4339.2015.05.037

Yimenu, S. M., Koo, J., Kim, B. S., Kim, J. H., y Kim, J. Y. (2019). Freshness-based real-time shelf-life estimation of packaged chicken meat under dynamic storage conditions. *Poultry Science, 98*(12), 6921–6930. https://doi.org/10.3382/ps/pez461
