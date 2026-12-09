# Registro de parámetros del modelo (DL-12)

**Fecha:** 2026-12-08. **Fuente de los valores:** `sim_core/params.py`, `sim_core/extensiones.py` y `CLAUDE.md` §2, §4, §5 y §5.1. Este registro **no cambia ningún valor**: solo documenta su origen, su incertidumbre y su nivel de evidencia. Verificación bibliográfica: `docs/05_entregables/fuentes/verificacion_referencias.md` (consulta del 2026-12-08, solo metadatos de Crossref y OpenAlex; ningún texto completo leído).

## Tipos de evidencia

| Tipo | Significado |
|---|---|
| Empírico | Constante física o dato medible del caso, con fuente identificable. |
| Derivado de literatura | Valor tomado o ajustado de un estudio citado. Mientras la fuente no se contraste con su texto completo, se anota «pendiente de comprobar». |
| Supuesto metodológico | Valor elegido por el equipo (marcado `SUPUESTO` en `CLAUDE.md`) o de política/diseño del modelo, sin dato que lo fije. |
| Experimental | Parámetro del diseño numérico o experimental (paso, réplicas, semilla), no del sistema físico. |
| Pendiente de validación | Valor tomado de la propuesta o del caso de estudio sin fuente citada ni contraste; debe validarse con el docente o con datos. |

Nivel de incertidumbre: Bajo / Medio / Alto (juicio cualitativo del registro, no medido).

## 1. Constantes físicas y del caso (CLAUDE.md §2)

| Parámetro | Símbolo | Unidad | Valor | Rango explorado | Fuente | Justificación | Incertidumbre | Evidencia | Limitaciones |
|---|---|---|---|---|---|---|---|---|---|
| Longitud Cúcuta–Bucaramanga | L | km | 200 | fijo | Propuesta; sin fuente citada | Caso de estudio | Medio | Pendiente de validación | Distancia por carretera no contrastada con una fuente oficial |
| Posición de Pamplona | L_P | km | 80 | fijo | Propuesta; sin fuente citada | Mercado secundario sobre la ruta | Medio | Pendiente de validación | Idem; punto único, sin red vial alternativa |
| Velocidad nominal | v0 | km/h | 30 | fijo | Propuesta | Velocidad media de carga en vía de montaña | Medio | Pendiente de validación | Se usa constante; sin variación horaria |
| Tránsito nominal | τ0 = L/v0 | h | 6,67 | derivado | Calculado | L/v0 | Medio | Pendiente de validación | Hereda la incertidumbre de L y v0 |
| Temperatura de referencia | T_ref | K | 277,15 (4 °C) | fijo | Propuesta (refrigeración nominal) | Temperatura de transporte refrigerado | Bajo | Supuesto metodológico | Se supone cadena de frío estable a 4 °C |
| Constante de los gases | R_g | J/(mol·K) | 8,314 | fijo | Constante física | CODATA | Bajo | Empírico | Sin limitaciones |
| Conversión °C → K | — | K | 273,15 | fijo | Definición | Obligatoria antes de Arrhenius | Bajo | Empírico | Sin limitaciones |
| Calidad mínima en Bucaramanga | Q_min,E | fracción | 0,70 | fijo | Propuesta | Umbral de aceptación del comprador principal | Medio | Pendiente de validación | No hay dato de las exigencias reales del comprador |
| Calidad mínima en Pamplona | Q_min,D | fracción | 0,50 | fijo | Propuesta | Umbral de cualquier mercado | Medio | Pendiente de validación | Idem; coincide con el criterio de vida útil (Q = 50 %) |
| Umbral de decisión / alerta | Q_d | fracción | 0,75 | fijo (sensibilidad en §7) | Propuesta | Margen sobre Q_min,E | Medio | Supuesto metodológico | Parámetro de política, no físico |
| Precio relativo de Pamplona | α | — | 0,70 | fijo (sensibilidad en §7) | Propuesta | Mayorista paga el 70 % del precio de Bucaramanga | Alto | Pendiente de validación | Sin datos de precios de mercado |
| Tiempo de descargue | τ_u | h | 1 | fijo | Propuesta | Duración del descargue | Medio | Pendiente de validación | Idem |
| Constante de descarte | τ_W | h | 1 | sensibilidad (§7) | `CLAUDE.md` §2 (**SUPUESTO**) | La propuesta no da valor | Alto | Supuesto metodológico | No altera el resultado final, solo la dinámica del descarte |
| Inventario inicial | I0 | kg | 1 000 | fijo | `CLAUDE.md` §2 (**SUPUESTO**) | Indicadores relativos: no altera los % | Bajo | Supuesto metodológico | Solo importa con la capacidad de Pamplona (§5.1) |
| Horizonte | t0, tf | h | 0, 72 | fijo | Propuesta | Cubre la disrupción más larga (36 h) más margen | Bajo | Experimental | Un solo viaje |
| Escalamiento por tiempo | — | h | 2 | fijo | Propuesta | Sin respuesta del operador en 2 h pasa al supervisor | Medio | Supuesto metodológico | Regla de política |
| Escalamiento por distancia | — | km | 10 | fijo | Propuesta | Camión a < 10 km de Pamplona sin decisión | Medio | Supuesto metodológico | Idem |
| Intervalo mínimo de consulta al agente | — | h | 1 | fijo | `CLAUDE.md` §3.8 | Una invocación por hora simulada | Bajo | Supuesto metodológico | Controla el costo del agente LLM |
| Supervisor aplica la recomendación | — | booleano | verdadero | fijo | `CLAUDE.md` §6 (**SUPUESTO**) | Conducta del supervisor no dada en la propuesta | Alto | Supuesto metodológico | Un supervisor real podría contradecir al agente |

## 2. Cinética del producto (CLAUDE.md §4)

Valores de `k_ref` (h⁻¹, a 4 °C) y `Ea` (kJ/mol); vida útil = tiempo hasta Q = 50 % (`k_ref = ln 2 / vida útil`). Incertidumbre de muestreo en §4. **Verificación: sección 2 de `verificacion_referencias.md`.**

| Producto | Símbolo | Valor | Vida útil a 4 °C | Fuente (DOI) | Estado de la fuente | Incertidumbre | Evidencia | Limitaciones |
|---|---|---|---|---|---|---|---|---|
| Fresa (caso base) | Ea | 36,7 kJ/mol | — | Yan et al. (2015), 10.3969/j.issn.0253-4339.2015.05.037; contraste con Benavides et al. (2018), 10.19026/ajfst.15.5875 | Yan: DOI **no confirmado** en Crossref/OpenAlex. Benavides (verificada) da 32,14 kJ/mol, ≈ 12 % menos | Alto | Derivado de literatura (pendiente de comprobar) | El 36,7 no se pudo contrastar; difiere del 32,14 de Benavides, y esa Ea es de pH, no de calidad global |
| Fresa | k_ref | 0,0040 h⁻¹ | 7,2 d (9 d a 0 °C; 3 d a 20 °C) | Idem | Respaldo pendiente de texto completo | Alto | Derivado de literatura (pendiente de comprobar) | R² 0,997 declarado en la propuesta; no verificado. Benavides da ≈ 14 d a 4 °C con otra variable |
| Lechuga Iceberg | Ea | 59,5 kJ/mol | — | Torres-Sánchez et al. (2020), 10.3390/s20071860 | Existe; el resumen no menciona Ea ni Arrhenius | Medio | Derivado de literatura (pendiente de comprobar) | Su modelo es regresión temperatura–vida útil; Ea puede ser derivada |
| Lechuga | k_ref | 0,00139 h⁻¹ | 20,8 d | Idem | Respaldo pendiente de texto completo | Medio | Derivado de literatura (pendiente de comprobar) | Idem |
| Carne de res molida (MAP) | Ea | 87,9 kJ/mol | — | Limbo et al. (2010), 10.1016/j.meatsci.2009.08.035 | Existe; sin resumen accesible | Medio | Derivado de literatura (pendiente de comprobar) | Atmósfera modificada con alto O₂; no extrapolable a otros empaques |
| Carne de res | k_ref | 0,00325 h⁻¹ | 8,9 d | Idem | Respaldo pendiente de texto completo | Medio | Derivado de literatura (pendiente de comprobar) | Idem |
| Pechuga de pollo | Ea | 81,7 kJ/mol | — | Yimenu et al. (2019), 10.3382/ps/pez461 | Existe; el resumen describe Baranyi–Roberts y polinomio cuadrático, no Arrhenius | Alto | Derivado de literatura (pendiente de comprobar) | El modelo original no es de primer orden en Q; la conversión a Ea es del equipo |
| Pollo | k_ref | 0,00499 h⁻¹ | 5,8 d (9 d a 0 °C; 1,5 d a 15 °C) | Idem | Respaldo pendiente de texto completo | Alto | Derivado de literatura (pendiente de comprobar) | Idem |
| Orden de la cinética | — | primer orden (ecuación 1) | — | Labuza (1984), 10.1021/ed061p348 (verificada) | Existe | Medio | Supuesto metodológico | Calidad como variable única; no distingue deterioro microbiano de sensorial |
| Convención de vida útil | — | Q = 50 % | — | Propuesta / `CLAUDE.md` §3.1 | — | Medio | Supuesto metodológico | Convención del equipo para ajustar k_ref |

### Actualización 2026-12-08: contraste con el texto de las fuentes

Segunda pasada de verificación (`verificacion_referencias.md` §4 y §5). **No cambia ningún valor ni borra filas:** las columnas «Estado de la fuente» y «Evidencia» de arriba son las de la primera pasada (solo metadatos) y se leen junto con esta tabla, que prevalece.

| Producto | Parámetro | Estado tras la segunda pasada | Detalle |
|---|---|---|---|
| Fresa | Ea 36,7 kJ/mol; k_ref 0,0040 h⁻¹; 7,2 d | **No confirmado** | Yan et al. (2015): el DOI está registrado en el sistema de handles (revista *Journal of Refrigeration*), pero no se obtuvo el artículo ni sus metadatos. Los valores del modelo son coherentes entre sí con 9 d a 0 °C y 3 d a 20 °C (Ea = 36,57 por regresión propia), pero esos datos no se pudieron verificar en la fuente |
| Fresa | Contraste Benavides (2018): 32,14 kJ/mol | **Confirmado solo en el resumen; discrepa** | 32,14 es una Ea de pH, ≈ 12 % menor que 36,7 (mayor que el ±10 % muestreado). Las constantes del resumen no reproducen 32,14 tomadas en el orden 4–18–30 °C. Decisión pendiente del equipo |
| Lechuga | Ea 59,5; k_ref 0,00139; 20,8 d | **Derivación reproducible** | El artículo (texto completo, acceso abierto) no da Ea ni k. Su Tabla 6 (5, 8, 12, 19 y 25 d a 20, 15, 10, 5 y 2 °C) da por regresión Ea = 59,47, k(4 °C) = 0,001386 y 20,83 d. Criterio de la fuente: aceptación sensorial, no Q = 50 % |
| Res | Ea 87,9; k_ref 0,00325; 8,9 d | **Parcialmente consistente; Ea no confirmada** | Solo resumen: 9 d a 4,3 °C, 3–4 d a 8,1 °C, 2 d a 15,5 °C, Q10 3,6–4,0. El modelo coincide a 4,3 y 15,5 °C, pero predice 5,1 d a 8,1 °C; la regresión de los tiempos del resumen da 82,7–86,1 kJ/mol |
| Pollo | Ea 81,7; k_ref 0,00499; 5,8 d | **Derivación reproducible** | El artículo (texto completo, acceso abierto) no da Ea: su modelo es de Baranyi–Roberts. Da vidas útiles de «aproximadamente 9, 6, 2,5 y 1,5 d» a 0, 5, 10 y 15 °C; su regresión da Ea = 81,74, k(4 °C) = 0,004988 y 5,79 d. La Ea es del equipo, a partir de valores aproximados |

Conclusión: de las cinco fuentes, dos (lechuga y pollo) se leyeron completas y los valores del modelo se reproducen a partir de sus datos impresos, aunque ninguna publica la Ea; una (res) es consistente en lo que muestra su resumen; la de la fresa (Yan et al.) sigue sin poder leerse. Siguen siendo «derivados de literatura», con la salvedad de que el valor de Ea es una derivación del equipo y no un dato de las fuentes.

## 3. Calidad inicial y disrupciones (CLAUDE.md §2 y §5)

| Parámetro | Símbolo | Unidad | Valor | Rango | Fuente | Justificación | Incertidumbre | Evidencia | Limitaciones |
|---|---|---|---|---|---|---|---|---|---|
| Calidad inicial (nominal) | Q0 | fracción | 0,85 | centro del rango | Documento de ajustes metodológicos (GIDAC, 16-nov-2026), documento interno | Lote tras 1–2 días de cosecha y acopio | Alto | Supuesto metodológico | Documento no publicado; el rango anterior U(0,95 ; 1,00) se conserva como sensibilidad |
| Calidad inicial (Monte Carlo) | Q0 | fracción | U(0,80 ; 0,90) | 0,80–0,90 | Idem | Idem | Alto | Supuesto metodológico | Sin datos de campo de poscosecha |
| Calidad inicial (sensibilidad) | Q0 | fracción | U(0,95 ; 1,00) | 0,95–1,00 | `CLAUDE.md` §5 | «Lote recién cosechado» | Alto | Supuesto metodológico | Sin discriminación de estrategias (sin dilema) |
| Capacidad vial D1 | c | — | 0,6 | fijo | Propuesta | Retraso moderado | Alto | Supuesto metodológico | Sin datos de INVÍAS |
| Capacidad vial D2 | c | — | 0,3 | fijo | Propuesta | Retraso severo | Alto | Supuesto metodológico | Idem |
| Capacidad vial D3 | c | — | 0 | fijo | Propuesta | Bloqueo total (derrumbe); respaldo cualitativo de prensa (Vanguardia 2024, no verificada) | Alto | Supuesto metodológico | Idem |
| Duración D1 / D2 / D3 / D4 | — | h | 12 / 24 / 36 / 8 | ×U(0,75 ; 1,25) | Propuesta | Escenarios estilizados | Alto | Supuesto metodológico | Sin datos de frecuencia ni duración observadas |
| Temperatura de falla de frío (D4) | T | °C | 15 | escalón desde 4 °C | Propuesta | Falla de la cadena de frío | Alto | Supuesto metodológico | Escalón instantáneo (la inercia térmica es una extensión, §6) |
| Inicio de la disrupción | t_ini | h | U(0 ; 4) | 0–4 (nominal 2) | `CLAUDE.md` §5 | Antes de llegar al tramo afectado | Alto | Supuesto metodológico | Rango no dado en la propuesta |
| Incertidumbre de k_ref | z_k | fracción | N(0 ; 0,05) truncada | ±0,10 | `CLAUDE.md` §5 (**SUPUESTO**) | Variabilidad del ajuste | Alto | Supuesto metodológico | Independiente de z_E; sin covarianza publicada |
| Incertidumbre de Ea | z_E | fracción | N(0 ; 0,05) truncada | ±0,10 | `CLAUDE.md` §5 (**SUPUESTO**) | Idem | Alto | Supuesto metodológico | Solo influye con T ≠ T_ref (D4) |
| Error del reporte de vía | ε | fracción | N(0 ; 0,2) truncada | ±0,5 | `CLAUDE.md` §5 (**SUPUESTO**) | D̂ = D_real·(1 + ε) | Alto | Supuesto metodológico | No hay datos de la calidad real de los reportes |
| Cierre reportado (D3) | — | booleano | verdadero | fijo | `params.py` | El reporte activa la alerta de E3 | Medio | Supuesto metodológico | Solo en D3 |

## 4. Agente humano e IA (CLAUDE.md §3.6 y §6)

| Parámetro | Símbolo | Unidad | Valor | Rango | Fuente | Justificación | Incertidumbre | Evidencia | Limitaciones |
|---|---|---|---|---|---|---|---|---|---|
| Retardo de respuesta del operador | τ_H | h | U(0,5 ; 3) | 0,5–3 | Propuesta | Tiempo de reacción de un operador | Alto | Pendiente de validación | Sin datos de sesiones; calibrable con la Sala IA |
| Constante de aprendizaje de confianza | τ_C | viajes | 5 | sensibilidad (§7) | `CLAUDE.md` §3.6 (**SUPUESTO**) | λ = 1 − e^(−1/τ_C) | Alto | Supuesto metodológico | Ecuación (12) de la propuesta; la teoría de confianza (Lee y See, 2004, verificada) no fija τ_C |
| Confianza inicial | C_0 | — | 0,5 | sensibilidad (§7) | `CLAUDE.md` §3.6 (**SUPUESTO**) | Neutra | Alto | Supuesto metodológico | Sin datos de operadores |
| Viajes por campaña | — | viajes | 40 | fijo | `CLAUDE.md` §7 | Estudio de convergencia de C (H3) | Bajo | Experimental | Un solo operador simulado |
| Tirada de aceptación única por viaje | u | — | U(0,1) | — | `CLAUDE.md` §3.6 (**SUPUESTO**) | Alternativa: una tirada por decisión | Medio | Supuesto metodológico | Pendiente de decidir (backlog t19a) |
| Semántica del rechazo del operador | — | categoría | `statu_quo` (sensibilidad: `contraria`) | — | `CLAUDE.md` §6 (**SUPUESTO**, T-46) | Basado en el documento de ajustes | Alto | Supuesto metodológico | La repetición incondicional del documento no está implementada |
| Segundo rechazo consecutivo | — | rechazos | 2 | fijo | `CLAUDE.md` §6 (**SUPUESTO**) | Escala al supervisor | Medio | Supuesto metodológico | Regla de política |
| Acierto A_n ex ante: cuantiles | — | — | 41 (ε) × 11 (z_k) × 7 (z_E) | fijo | `CLAUDE.md` §3.6 (**SUPUESTO**) | Cuadratura determinista | Bajo | Supuesto metodológico | Aproximación numérica |
| Modelo del agente LLM | — | texto | `gemini-3.1-flash-lite` (calibración); temperatura 0 | — | `CLAUDE.md` §6 | Costo y disponibilidad | Alto | Experimental | Acuerdo con el sustituto 47 %, criterio de 80 % no superado |
| Límites del asistente de la Sala | — | — | 400 tokens; 20 preguntas por sesión; temperatura 0,2 | — | `CLAUDE.md` §6 (**SUPUESTO**) | Presupuesto del semillero | Bajo | Supuesto metodológico | Solo operativo |

## 5. Diseño numérico y experimental (CLAUDE.md §3.8 y §7)

| Parámetro | Símbolo | Unidad | Valor | Rango | Fuente | Justificación | Incertidumbre | Evidencia | Limitaciones |
|---|---|---|---|---|---|---|---|---|---|
| Paso de integración | dt | h | 0,25 | sensibilidad dt/2 (< 1 %) | `CLAUDE.md` §3.8 | RK4 de paso fijo | Bajo | Experimental | Eventos por bisección |
| Tolerancia de bisección | — | h | 1e-6 | fijo | `params.py` | Localización de eventos | Bajo | Experimental | — |
| Umbral de capacidad nula | C_EPS | — | 1e-9 | fijo | `CLAUDE.md` §3.5 | Evita la división por cero en (7') | Bajo | Experimental | — |
| Réplicas por celda | — | réplicas | 30 | fijo | `CLAUDE.md` §7 | Diseño factorial | Bajo | Experimental | Potencia no calculada |
| Semilla base | — | — | 42 | fija | `CLAUDE.md` §5 | Reproducibilidad (semilla = 42 + r) | Bajo | Experimental | — |
| Nivel de significación | α | — | 0,05 | fijo | `CLAUDE.md` §7 | Convención | Bajo | Experimental | — |
| Tolerancia de varianza nula (LMM) | TOL | — | 1e-6 | fijo | `CLAUDE.md` §7 (FIX12) | Criterio relativo | Bajo | Experimental | — |

## 6. Extensiones activables, apagadas por defecto (CLAUDE.md §5.1)

| Parámetro | Símbolo | Unidad | Defecto | Valor de sensibilidad | Fuente | Justificación | Incertidumbre | Evidencia | Limitaciones |
|---|---|---|---|---|---|---|---|---|---|
| Constante térmica de la carga | τ_T | h | 0 | 3 | `CLAUDE.md` §5.1 (**SUPUESTO**) | Inercia térmica de primer orden en D4 | Alto | Supuesto metodológico | No medida |
| Costo fijo del desvío | c_fijo | fracción del valor | 0 | 0,05 | Idem | Costo del desvío | Alto | Supuesto metodológico | Sin datos de fletes |
| Costo por km de regreso | c_km | fracción/km | 0 | 0,001 | Idem | Idem | Alto | Supuesto metodológico | Idem |
| Capacidad de Pamplona | cap | kg | sin límite | 600 | Idem | Demanda limitada del mayorista | Alto | Supuesto metodológico | Sin datos del mercado |
| Aceptación logística | β | — | 0 | 10 | Idem | Aceptación sensible al valor esperado | Alto | Supuesto metodológico | Sin datos de operadores |
| Correlación cinética | ρ | — | 0 | 0,8 | Idem | Covarianza positiva esperada de k_ref y Ea | Alto | Supuesto metodológico | No publicada en las fuentes |
| Pesos uniformes de escenarios | w_s | — | 0,2 por escenario | — | `params.PESOS_ESCENARIOS` (**SUPUESTO**) | Sin información de frecuencia | Alto | Supuesto metodológico | — |
| Pesos ilustrativos de escenarios | w_s | — | D0 0,50; D1 0,20; D2 0,15; D3 0,05; D4 0,10 | — | Idem | Ilustrativo | Alto | Supuesto metodológico | Sin datos de INVÍAS; solo resume |

## 7. Parámetros con análisis de sensibilidad

`Q_d`, `α`, `τ_H`, `τ_C`, `C_0`, `τ_W`, error del reporte y `dt` (`CLAUDE.md` §7; `experiments.analisis_sensibilidad`), `rango_q0`, modo de rechazo, `conocer_cinetica` y cada extensión de §6.

## 8. Resumen de evidencia

La mayor parte de los parámetros que no son constantes físicas son **supuestos metodológicos o pendientes de validación**. Los únicos «derivados de literatura» son Ea y k_ref de los cuatro productos. Tras la pasada del 2026-12-08 (§2, actualización), lechuga y pollo se reproducen a partir de datos impresos en su texto completo, la res solo se contrastó con el resumen y la fresa (Yan et al.) sigue sin poder leerse; en ningún caso la fuente publica la Ea, que es una derivación del equipo. Ningún parámetro está calibrado con datos propios de la ruta Cúcuta–Pamplona–Bucaramanga.
