# Documentación matemática del modelo DesvioLab

**Fase 2 · Objetivo específico 2.** Este documento describe el modelo de dinámica de sistemas tal como está **implementado** en `sim_core/` (commit `745da90`): el diagrama causal, el diagrama de niveles y flujos, las ecuaciones, los parámetros, la integración numérica y la verificación.
La especificación normativa es `CLAUDE.md` §2–§8; si hay diferencias entre ambos documentos, manda `CLAUDE.md`.

---

## 1. Límites del sistema

| Dentro del modelo (endógeno) | Fuera del modelo (exógeno) | Excluido |
|---|---|---|
| Posición del camión, inventario a bordo, calidad del lote, destino, inventarios entregado/rescatado/perdido, alerta, decisión de desvío, confianza del operador (entre viajes) | Capacidad de la ruta c(t), temperatura T(t), reporte de vía (duración estimada con error), precios relativos, umbrales de aceptación | Costos de transporte y combustible, multas, consolidación de varios lotes, demanda y precio dinámicos, flota |

**Horizonte:** 72 h. **Unidad de tiempo:** hora. **Unidad de análisis:** un lote (I0 = 1 000 kg; supuesto, porque los indicadores son relativos).

## 2. Hipótesis dinámica — diagrama de bucles causales

![Figura 1. Diagrama de bucles causales](../../web/public/img/diagrama_causal.png)

| Bucle | Tipo | Cadena causal | Lectura |
|---|---|---|---|
| **B1** Desvío correctivo | Balance | Q_est ↓ → alerta ↑ → recomendación de desvío ↑ → decisión de desvío ↑ → tiempo de tránsito remanente ↓ → Q_est ↑ | El desvío acorta la exposición y corrige la calidad esperada. |
| **B2** Agotamiento de la calidad | Balance | Q ↑ → flujo de degradación (k·Q) ↑ → Q ↓ | La cinética de primer orden: el deterioro es proporcional a la calidad restante. |
| **R1** Confianza humano-máquina | Refuerzo | confianza C ↑ → aceptación ↑ → inventario rescatado / acierto percibido ↑ → C ↑ | Las recomendaciones acertadas y aceptadas aumentan la confianza. |
| **B3** Calibración de la confianza | Balance | aceptación ↑ → desvíos innecesarios ↑ → acierto percibido ↓ → C ↓ | Las falsas alarmas producen desuso (Parasuraman y Riley, 1997). |

Hay dos retardos de información (‖). El primero va de la recomendación a la decisión: es el retardo del operador τ_H, dentro del viaje. El segundo va del resultado del viaje a la confianza C, entre viajes.

## 3. Diagrama de niveles y flujos

![Figura 2. Diagrama de Forrester](../../web/public/img/forrester.png)

### 3.2 Diagrama de bloques (Simulink)

![Figura 3. Diagrama de bloques del modelo](figuras/diagrama_bloques_esquema.png)

La figura 3 muestra el modelo como diagrama de bloques, con la misma estructura del modelo de Simulink. Cada subsistema agrupa un bloque de ecuaciones:

- perturbaciones c(t) y T(t);
- Arrhenius (2) y calidad (1);
- movimiento (9)–(10);
- decisión δ, con Q_est (7′);
- inventario y flujos (3)–(6), con el rechazo φ;
- co-flujos (11);
- indicadores (8).

Las señales Q y δ, que llegan a varios bloques, se distribuyen con etiquetas Goto/From. Colores: azul, dinámica física; ámbar, decisión de desvío; gris, entradas; verde, indicadores. Las estrategias E2R y E3 (agente y operador) están en `sim_core`, que integra con RK4, dt = 0,25 h y eventos por bisección.

**Estado (T-59).** La figura de Simulink se genera con `scripts/simulink/construir_diagrama_desviolab.m`, en un equipo con MATLAB y Simulink; el procedimiento está en `scripts/simulink/README.md`. Ese script se escribió sin acceso a MATLAB y **todavía no se ha ejecutado**. Mientras tanto, la figura 3 es el esquema equivalente que dibuja `scripts/simulink/esquema_bloques.py`. Cuando exista `figuras/diagrama_bloques_simulink.png`, reemplaza a la figura 3. El modelo de Simulink:
- usa `ode4` (RK4) con paso de 0,25 h;
- simula el caso nominal con E1 o E2, sin bisección de eventos;
- no incluye E2R ni E3.

La implementación de referencia sigue siendo `sim_core`.

### 3.1 Variables

| Símbolo | Tipo | Unidad | Descripción | Código (`PuntoSerie`) |
|---|---|---|---|---|
| X | nivel | km | Posición en la ruta principal (0 = Cúcuta, 80 = Pamplona, 200 = Bucaramanga) | `x_km` |
| Y | nivel | km | Distancia recorrida hacia Pamplona tras desviar | `y_km` |
| I | nivel | kg | Inventario a bordo | `inventario_kg` |
| Q | nivel | adim. [0,1] | Calidad del lote (1 = recién cosechado) | `q` |
| E, R, W | niveles | kg | Entregado (Bucaramanga), rescatado (Pamplona), perdido | `entregado_kg`, `rescatado_kg`, `perdido_kg` |
| S_E, S_R | co-flujos | kg | Calidad acumulada de lo entregado y de lo rescatado | `s_e`, `s_r` |
| F_E, F_D, F_W | flujos | kg/h | Entrega, desvío, pérdida | — |
| k(T) | auxiliar | h⁻¹ | Constante de degradación | `k_h` |
| Q_est | auxiliar | adim. | Calidad estimada al arribo (miope) | `q_est` |
| c(t) | exógena | adim. [0,1] | Capacidad del tramo Pamplona–Bucaramanga | `c` |
| T(t) | exógena | °C → K | Temperatura del producto | `temp_c` |
| δ, φ, a_E, a_D | indicadores enclavados | {0,1} | Desvío, rechazo, llegada a Bucaramanga, llegada a Pamplona | `delta`, `phi` |
| P(t)/P0 | auxiliar | adim. | Valor comercial conservado (integrando del IR) | `valor_rel` |

## 4. Ecuaciones

Se conserva la numeración de la propuesta.

**Calidad (cinética de primer orden + Arrhenius)**

$$\frac{dQ}{dt} = -k(T)\,Q \tag{1}$$
$$k(T) = k_{ref}\,\exp\!\left[\frac{E_a}{R_g}\left(\frac{1}{T_{ref}}-\frac{1}{T}\right)\right],\quad T_{ref}=277{,}15\ \text{K} \tag{2}$$

**Inventario**

$$\frac{dI}{dt} = -(F_E+F_D+F_W),\quad \frac{dE}{dt}=F_E,\quad \frac{dR}{dt}=F_D,\quad \frac{dW}{dt}=F_W \tag{3}$$
$$F_E=(1-\delta)(1-\varphi)\,a_E\,\frac{I}{\tau_u}\tag{4}\qquad F_D=\delta(1-\varphi)\,a_D\,\frac{I}{\tau_u}\tag{5}\qquad F_W=\varphi\,\frac{I}{\tau_W}\tag{6}$$

Se cumple φ = 1 si Q < Q_min,D = 0,50 en cualquier momento, o si el lote llega a Bucaramanga con Q < Q_min,E = 0,70. Los indicadores δ, φ, a_E y a_D quedan **enclavados**: una vez valen 1, no vuelven a 0.

**Movimiento**

$$\frac{dX}{dt}=(1-\delta)(1-a_E)\,v_0\,c_{ef},\qquad c_{ef}=\begin{cases}1 & X<L_P\\ c(t) & X\ge L_P\end{cases}\tag{9}$$
$$\frac{dY}{dt}=\delta(1-a_D)\,v_0,\qquad a_D=1 \iff Y\ge |X(t_\delta)-L_P| \tag{10}$$

**Co-flujos de calidad**

$$\frac{dS_E}{dt}=F_E\,Q,\qquad \frac{dS_R}{dt}=F_D\,Q \tag{11}$$

**Calidad estimada al arribo — forma corregida (7′)**

La ecuación (7) de la propuesta divide por c(t), así que no está definida en un bloqueo total. La forma implementada (`sim_core/model.py: q_est`) evita esa división con casos separados:

$$d_{pre}=\max(L_P-X,0),\qquad d_{post}=\max(L-\max(X,L_P),0)$$
$$\tau_{rem}=\begin{cases}0 & a_E=1 \text{ o } X\ge L\\ d_{pre}/v_0 & d_{post}=0\\ +\infty & c(t)\le 10^{-9}\\ d_{pre}/v_0+d_{post}/(v_0\,c(t)) & \text{en otro caso}\end{cases}$$
$$Q_{est}=Q\,\exp[-k(T)\,\tau_{rem}],\qquad \exp(-\infty):=0 \tag{7′}$$

Para el agente de E3 existe además una variante con el reporte de vía, $Q_{est,rep}$. En lugar de suponer que c(t) persiste, usa el fin estimado del cierre $\hat t_{fin}=t_{ini}+\hat D$, con $\hat D = D(1+\varepsilon)$, y es finita incluso con c = 0.

**Confianza (entre viajes)**

$$C_{n+1}=C_n+\lambda(A_n-C_n),\qquad \lambda=1-e^{-1/\tau_C},\qquad p_{acep}=C_n \tag{12}$$

**A_n ex ante (T-56; supuesto, `CLAUDE.md` §3.6).** $A_n = 1$ si la última recomendación del viaje era la mejor **con la información que tenía el agente al recomendar**: calidad actual, posición, cinética nominal y reporte de vía con $\hat D$. La incertidumbre de esa información se integra con una cuadratura determinista (`sim_core/acierto.py`):

- duración real $D=\hat D/(1+\varepsilon)$, con $\varepsilon \sim N(0;0{,}2)$ truncada a ±0,5, en 41 cuantiles;
- $k_{ref}$ y $E_a$ con una desviación de ±10 %, en 11 y 7 cuantiles ($E_a$ solo si $T\neq 4$ °C).

$$A_n=\mathbb 1\left[\overline{VE}_{rec}\ \ge\ \overline{VE}_{alt}\right],\qquad \overline{VE}=\frac{1}{N}\sum_{\varepsilon, z_k, z_E} VE(\varepsilon, z_k, z_E)$$

La definición anterior, **ex post**, juzga con la duración real. Se publica para comparar (`acierto_recomendacion_ex_post`), pero ya no actualiza $C$: el operador aprende de lo que puede observar.

**Indicadores**

| Indicador | Fórmula |
|---|---|
| Valor recuperado (%) | 100 · (S_E + α S_R) / (I0 Q0) |
| Desperdicio (%) | 100 · W / I0 |
| Inventario aprovechado (%) | 100 · (E + R) / I0 |
| Pérdida de calidad (pp) | 100 · (Q0 − Qm), con Qm = (S_E + S_R)/(E + R) |
| Índice de resiliencia | $IR=\frac{1}{t_f-t_0}\int_{t_0}^{t_f}\frac{P(t)}{P_0}dt$, con $P(t)=p_{dest}\,I\,Q+S_E+\alpha S_R$ y $p_{dest}=1$ si δ = 0, α si δ = 1 (8) |

## 5. Parámetros

| Parámetro | Valor | Fuente / estado |
|---|---|---|
| L, L_P, v0 | 200 km, 80 km, 30 km/h | Propuesta |
| Q_min,E, Q_min,D, Q_d, α | 0,70; 0,50; 0,75; 0,70 | Propuesta |
| τ_u | 1 h | Propuesta |
| τ_W, I0, τ_C, C_0 | 1 h; 1 000 kg; 5 viajes; 0,5 | **Supuestos** (`CLAUDE.md` §2, §3.6) |
| Incertidumbre | k_ref y Ea ±10 % (normal truncada); Q0 ~ U(0,80; 0,90) (T-46; Q0 = 0,85 en modo nominal); inicio ~ U(0, 4) h; duración ×U(0,75; 1,25); τ_H ~ U(0,5; 3) h; ε ~ N(0; 0,2) truncada a ±0,5 | Inicio, duración y τ_H: propuesta. El resto: **supuestos** |

| Producto | Ea (kJ/mol) | k_ref a 4 °C (h⁻¹) | Vida útil a 4 °C (Q = 50 %) | k(15 °C) (h⁻¹) |
|---|---|---|---|---|
| Fresa | 36,7 | 0,00400 | 7,2 d | 0,00735 |
| Lechuga | 59,5 | 0,00139 | 20,8 d | 0,00372 |
| Carne de res | 87,9 | 0,00325 | 8,9 d | 0,01394 |
| Pollo | 81,7 | 0,00499 | 5,8 d | 0,01932 |

**Convención verificada:** k_ref = ln 2 / vida útil a 4 °C. Es decir, la vida útil de la literatura equivale al tiempo en que Q cae al umbral Q_min,D = 50 %.

### 5.1 Consecuencia de escala (importante para interpretar resultados)

Con estos parámetros, la escala temporal de la degradación a 4 °C (1/k = 200–720 h) es **un orden de magnitud mayor** que la de las disrupciones de la propuesta (8–45 h). En un bloqueo de 36 h a 4 °C, la fresa pierde ≈ 13 % de su calidad (≈ 16 % en todo el viaje). Un lote recién cosechado (Q0 ≈ 1) sigue por encima de Q_min,E. En el caso principal (Q0 ~ U(0,80; 0,90), T-46), el lote llega justo alrededor de Q_min,E = 0,70. Por eso D3 es un dilema real entre esperar y desviar, y la frontera Q0 × duración del bloqueo es el resultado que mejor lo describe (informe final §4).

**Vida útil remanente.** Con la temperatura del instante, el tiempo hasta un umbral es $t_{rem}=\ln(Q/Q_{umbral})/k(T)$. Por ejemplo, la fresa a 4 °C con Q = 0,85 tiene ≈ 48 h hasta Q_min,E y ≈ 133 h hasta Q_min,D. La web muestra esta cifra en Seguimiento y en la Sala IA (T-58).

## 6. Escenarios y estrategias

| Escenario | c(t) en el tramo afectado | T(t) | Duración nominal |
|---|---|---|---|
| D0 Operación normal | 1 | 4 °C | — |
| D1 Retraso moderado | 0,6 | 4 °C | 12 h |
| D2 Retraso severo | 0,3 | 4 °C | 24 h |
| D3 Bloqueo total | 0 | 4 °C | 36 h |
| D4 Falla de frío | 1 | 15 °C | 8 h |

| Estrategia | Regla |
|---|---|
| E1 Rígida | δ = 0 siempre. |
| E2 Reglas (I4.0) | δ ← 1 en el primer instante en que Q_est (7′) < Q_d. |
| E2R Reglas + reporte (T-56) | Sin humano. Con la alerta de E3, aplica la misma regla de valor esperado del agente sustituto (con $Q_{est,rep}$) como máximo una vez por hora; si recomienda desviar, δ ← 1 de inmediato. E2R − E2 mide el valor de la información y E3 − E2R, el del humano. |
| E3 Humano–IA (I5.0) | Con alerta, el agente compara VE_continuar = Q_est,rep (si ≥ 0,70) frente a VE_desviar = α·Q_Pamplona (si ≥ 0,50). El agente se reinvoca como máximo una vez por hora mientras la alerta siga activa y δ = 0, y una recomendación pendiente se reemplaza si cambia el reporte de vía. Tras τ_H, el operador acepta con probabilidad C, con una sola tirada `u` por viaje común a todas sus decisiones (supuesto; `CLAUDE.md` §3.6). Si **rechaza**, mantiene el destino original (`rechazo="statu_quo"`, por defecto desde T-46) o ejecuta la acción contraria (`rechazo="contraria"`, sensibilidad). Es un supuesto; ver informe §4.6. Sin respuesta en 2 h o a < 10 km de Pamplona, se escala al supervisor, que aplica la recomendación. |

### 6.1 Extensiones activables (T-57; supuestos para sensibilidad, apagadas por defecto)

| Extensión | Regla | Sensibilidad |
|---|---|---|
| Inercia térmica (D4) | $dT/dt=(T_{amb}-T)/\tau_T$ en forma cerrada; con $\tau_T = 0$, escalón | $\tau_T$ = 3 h |
| Costo del desvío | $c_{fijo}+c_{km}\max(X(t_\delta)-L_P,0)$, en fracción de $I_0$; se resta del valor recuperado y el agente lo conoce | 0,05 y 0,001/km |
| Capacidad de Pamplona | el mayorista compra hasta 600 kg; el resto pasa a W | 600 kg |
| Aceptación logística | $p_{acep}=\sigma(\mathrm{logit}\,C_n+\beta\,\Delta VE)$ | β = 10 |
| Correlación cinética | $z_E \mid z_k \sim N(\rho z_k;\ \sigma\sqrt{1-\rho^2})$ | ρ = 0,8 |

Además, el valor esperado se pondera por escenario con pesos uniformes y con pesos ilustrativos (D0 0,50; D1 0,20; D2 0,15; D3 0,05; D4 0,10). La regla completa está en `CLAUDE.md` §5.1.

## 7. Integración numérica

- RK4 de paso fijo, dt = 0,25 h, sobre [X, Y, I, Q, E, R, W, S_E, S_R].
- Las discontinuidades se tratan como eventos y se localizan por bisección (|Δt| < 10⁻⁶ h): llegadas, cruce de Q_min,D, inicio y fin de disrupción, alerta, decisión y escalamiento.
- En E3 el agente se invoca solo con alerta activa y como máximo una vez por hora simulada.

## 8. Verificación (pruebas automáticas; 344 casos al 2026-11-26: 343 aprobados y 1 omitido hasta tener el CSV de Vensim)

| Prueba (Barlas, 1996) | Resultado |
|---|---|
| Consistencia dimensional / unidades (°C → K) | aprobada (`test_units.py`) |
| Valores de Arrhenius (tolerancia 10⁻³) | aprobada (`test_arrhenius.py`) |
| Balance de masa I + E + R + W = I0 (< 10⁻⁹ I0) | aprobada (`test_mass_balance.py`) |
| Condiciones extremas (c = 0, temperatura alta) | aprobada (`test_extremes.py`) |
| (7′) finita en c ∈ {0, 10⁻¹², 10⁻⁶, 0,3, 1} y X ∈ {0, 79, 80, 150, 200} | aprobada (`test_q_est.py`) |
| Reproducción de la vida útil de la literatura (±1 %) | aprobada (`test_shelf_life.py`) |
| Sensibilidad al paso (dt vs dt/2 < 1 %) | aprobada (`test_convergence.py`). En el análisis OAT, dt ∈ {0,125; 0,25; 0,5} da el mismo valor recuperado hasta el 4.º decimal. |
| Indicadores enclavados; regreso por vía no afectada tras pasar Pamplona | aprobadas (`test_latches.py`, `test_return_route.py`) |
| Reproducibilidad byte a byte | aprobada (`test_reproducibility.py`) |
| Contraste con Vensim | **pendiente**: el CSV de `tests/fixtures/vensim/` lo generó el propio simulador, no Vensim. Ver `guia_vensim.md` §6. |
