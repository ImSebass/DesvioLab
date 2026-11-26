# Guía de construcción del modelo en Vensim PLE

**Propósito (propuesta, Fase 2 y 5):** construir los diagramas en Vensim PLE y **contrastar las estrategias E1 y E2** con el simulador en Python. E3 no se implementa en Vensim, porque depende del agente y del operador estocástico.

> Vensim PLE es la versión gratuita para uso educativo. Integra con Euler o RK4 de paso fijo, pero **no incluye simulación de sensibilidad Monte Carlo**, que solo traen las versiones de pago. Por eso el contraste se hace con **corridas deterministas de parámetros nominales**. Verifica las opciones disponibles en tu versión instalada.

---

## 1. Configuración del modelo (*Model → Settings → Time Bounds*)

| Campo | Valor |
|---|---|
| INITIAL TIME | 0 |
| FINAL TIME | 72 |
| TIME STEP | 0.25 |
| Units for Time | Hour |
| Integration Type | RK4 Fixed |
| SAVEPER | 0.25 |

## 2. Niveles (*Level*)

| Nombre en Vensim | Ecuación (flujos netos) | Inicial | Unidades |
|---|---|---|---|
| `Posicion X` | `avance principal` | 0 | km |
| `Distancia hacia Pamplona Y` | `avance hacia Pamplona` | 0 | km |
| `Inventario I` | `- F E - F D - F W` | `I0` | kg |
| `Calidad Q` | `- degradacion` | `Q0` | Dmnl |
| `Entregado E` | `F E` | 0 | kg |
| `Rescatado R` | `F D` | 0 | kg |
| `Perdido W` | `F W` | 0 | kg |
| `Calidad entregada SE` | `F E * Calidad Q` | 0 | kg |
| `Calidad desviada SR` | `F D * Calidad Q` | 0 | kg |
| `Area IR` | `valor relativo` | 0 | Hour |

## 3. Constantes (fresa, valores nominales)

```
L = 200 ~ km                 LP = 80 ~ km              v0 = 30 ~ km/Hour
Q0 = 0.85 ~ Dmnl             I0 = 1000 ~ kg            alpha = 0.7 ~ Dmnl
Qmin E = 0.7 ~ Dmnl          Qmin D = 0.5 ~ Dmnl       Qd = 0.75 ~ Dmnl
tau u = 1 ~ Hour             tau W = 1 ~ Hour
k ref = 0.004 ~ 1/Hour       Ea = 36700 ~ J/mol        Rg = 8.314 ~ J/(mol*K)
T ref = 277.15 ~ K
inicio disrupcion = 2 ~ Hour duracion disrupcion = 24 ~ Hour
c disrupcion = 0.3 ~ Dmnl    T normal C = 4 ~ C        T falla C = 15 ~ C
estrategia E2 = 0 ~ Dmnl     (0 = E1, 1 = E2)
```

Para otros productos, cambia `k ref` y `Ea` (ver `modelo_matematico.md` §5). Para cada escenario, ajusta `c disrupcion`, `duracion disrupcion` y `T falla C`. Usa *Sim Setup → Changes* o guarda un archivo `.cin` por escenario.

## 4. Auxiliares

```
en ventana = IF THEN ELSE( Time >= inicio disrupcion :AND: Time < inicio disrupcion + duracion disrupcion, 1, 0 )
c t = IF THEN ELSE( en ventana = 1, c disrupcion, 1 )
T K = 273.15 + IF THEN ELSE( en ventana = 1 :AND: escenario es D4 = 1, T falla C, T normal C )
k T = k ref * EXP( (Ea / Rg) * (1 / T ref - 1 / T K) )
degradacion = k T * Calidad Q

c ef = IF THEN ELSE( Posicion X < LP, 1, c t )
aE = IF THEN ELSE( Posicion X >= L, 1, 0 )
avance principal = (1 - delta) * (1 - aE) * v0 * c ef

d pre = MAX( LP - Posicion X, 0 )
d post = MAX( L - MAX( Posicion X, LP ), 0 )
tau rem = IF THEN ELSE( aE = 1, 0,
           IF THEN ELSE( d post = 0, d pre / v0,
           IF THEN ELSE( c t <= 1e-09, 1e+09, d pre / v0 + d post / (v0 * MAX(c t, 1e-09)) ) ) )
Q est = Calidad Q * EXP( - k T * tau rem )
```

> **Ecuación (7′) en Vensim.** `IF THEN ELSE` evalúa **ambas ramas**, así que la división se protege con `MAX(c t, 1e-09)` aunque la rama no se use. Con `tau rem = 1e9`, `EXP(-k·1e9)` da 0, que es el límite correcto. Nunca escribas `d post / (v0 * c t)` sin protección.

**Indicadores enclavados.** Vensim no tiene variables booleanas con memoria. Se modelan como niveles de 0 a 1 con un flujo de "disparo":

```
delta = SAMPLE IF TRUE( estrategia E2 = 1 :AND: Q est < Qd, 1, 0 )     ~ Dmnl   (E2)
X en desvio = SAMPLE IF TRUE( delta = 0, Posicion X, Posicion X )      ~ km     (congela X(t_delta))
avance hacia Pamplona = delta * (1 - aD) * v0
aD = IF THEN ELSE( delta = 1 :AND: Distancia hacia Pamplona Y >= ABS( X en desvio - LP ), 1, 0 )
phi = SAMPLE IF TRUE( Calidad Q < Qmin D :OR: (aE = 1 :AND: Calidad Q < Qmin E), 1, 0 )
```

`SAMPLE IF TRUE(cond, entrada, inicial)` conserva el último valor muestreado mientras la condición es falsa, y así reproduce el enclavamiento. Para E1, `estrategia E2 = 0`, de modo que `delta` permanece en 0.

**Flujos e indicadores**

```
F E = (1 - delta) * (1 - phi) * aE * Inventario I / tau u
F D = delta * (1 - phi) * aD * Inventario I / tau u
F W = phi * Inventario I / tau W
p dest = IF THEN ELSE( delta = 1, alpha, 1 )
valor relativo = ( p dest * Inventario I * Calidad Q + Calidad entregada SE + alpha * Calidad desviada SR ) / ( I0 * Q0 )
Valor recuperado pct = 100 * ( Calidad entregada SE + alpha * Calidad desviada SR ) / ( I0 * Q0 )
Desperdicio pct = 100 * Perdido W / I0
Calidad media = ZIDZ( Calidad entregada SE + Calidad desviada SR, Entregado E + Rescatado R )
IR = Area IR / MAX( Time, 1e-09 )          ~ al final: Area IR / FINAL TIME
```

## 5. Diferencias esperadas con Python

| Aspecto | Python (`sim_core`) | Vensim PLE | Efecto |
|---|---|---|---|
| Eventos | bisección a 10⁻⁶ h | detectados al paso (0,25 h) | llegadas y decisiones desplazadas hasta 0,25 h; diferencia esperada < 1 % en los indicadores |
| Enclavamiento | latch exacto | `SAMPLE IF TRUE` evaluado por paso | igual que la fila anterior |
| Incertidumbre | muestreo por réplica | ninguna | **contrastar con parámetros nominales** |
| `IR` | trapecio sobre la malla con eventos | integración del nivel `Area IR` | < 0,5 % |

## 6. Protocolo de contraste (cierra la prueba T11 pendiente)

1. Construir el modelo con las ecuaciones anteriores y guardarlo como `docs/02_modelo_matematico/vensim/desviolab_fresa.mdl`.
2. Correr 6 casos deterministas con parámetros nominales: E1 y E2 × {D0, D2, D3}, con inicio = 2 h y la duración nominal.
3. Exportar con *Model → Export Dataset* (o la herramienta de tabla) los valores **finales** de `Valor recuperado pct`, `IR` y `Calidad media`.
4. Escribir `tests/fixtures/vensim/referencia_vensim_nominal.csv` con las columnas `estrategia,escenario,q0,inicio_h,duracion_h,valor_recuperado_pct,indice_resiliencia,calidad_media`.
5. La corrida nominal ya existe (solicitud 5): `simular(..., nominal=True)` fija `Q0`, el inicio (2 h), la duración, ε, τ_H y la tirada de aceptación en sus valores nominales, y `test_vensim.py::test_contraste_vensim_nominal_cuando_exista` compara contra `referencia_vensim_nominal.csv` en cuanto el archivo exista (hasta entonces se omite). Desde T-46, el `Q0` nominal es 0,85 (centro de U(0,80; 0,90), `CLAUDE.md` §2 y §5); el archivo de Vensim debe exportarse con ese valor o declarar el suyo en la columna `q0`, que la prueba aplica como sobrescritura. La regresión interna del simulador usa `tests/fixtures/vensim/regresion_sim_core_e1_e2.csv`, que fija `q0 = 1,0` en cada fila (columna `q0`), así que no cambia con T-46; el antiguo `referencia_fresa_d2_e1_e2.csv` no lo usa ninguna prueba y lo retira T-25b.
6. Criterio: diferencia relativa < 1 % en los tres indicadores.
