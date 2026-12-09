# Matriz de trazabilidad del modelo (DL-08)

Ecuación de `CLAUDE.md` §3 → implementación → prueba que la verifica. Revisada el 2026-12-08 sobre la rama
`chore/desviolab-v1-consolidacion`. Los números de ecuación son los de la propuesta (no secuenciales).

| Ec. | Contenido | Implementación | Prueba | Observaciones |
|---|---|---|---|---|
| (1) | dQ/dt = −k(T)·Q | `model.derivadas` | `test_arrhenius.py`, `test_shelf_life.py`, `test_referencia_independiente.py` | Error relativo de Q frente a `solve_ivp` ≤ 9e-7 |
| (2) | Arrhenius con T en K | `model.k_arrhenius_kelvin`, `k_arrhenius`, `calcular_k` | `test_units.py`, `test_arrhenius.py` (tabla §4, tol 1e-3) | Guardia T < 150 K |
| (3)–(6) | Inventario y flujos F_E, F_D, F_W | `model.calcular_flujos`, `derivadas` | `test_mass_balance.py` (error < 1e-9·I0) | |
| φ, δ, a_E, a_D | Enclavamientos | `integrator.integrar_corrida`, `model.evaluar_condicion_rechazo` | `test_latches.py` | |
| (7') | Q_est miope sin división por cero | `model.tau_restante_miope`, `q_est` | `test_q_est.py`, `test_extremes.py` | Rama explícita con `math.isinf`; nunca 1/c con c ≤ 1e-9 |
| Q_est_rep | Q_est con reporte de vía | `model.tau_restante_con_reporte`, `q_est_reporte` | `test_e3.py`, `test_e2r.py` | |
| (9)–(10) | Movimiento y regreso por la vía recorrida | `model.derivadas` | `test_return_route.py` | **Defecto A** (DL-09): `c_ef` cambia dentro de las etapas de RK4 en el cruce de L_P; la llegada en D1/D2 depende de dt en segundo orden (cruce registrado a 2,678572 h frente a 2,6667 h). Marcado xfail en `test_convergencia_ampliada.py`; efecto en los indicadores < 0,1 % |
| (11) | Co-flujos S_E, S_R | `model.derivadas` | `test_mass_balance.py`, `test_referencia_independiente.py` | |
| (12) | Confianza C_{n+1} | `trust.actualizar_confianza`, `simular_campana_confianza` | `test_reproducibility.py`, `test_e2r.py` | |
| A_n | Acierto ex ante (§3.6) | `acierto.acierto_ex_ante`, `valores_esperados_ex_ante` | `test_e2r.py` | Cuadratura determinista 41 × 11 × 7 |
| (8) | Índice de resiliencia IR | `model.valor_rel`, `metrics.calcular_ir_trapecio` | `test_convergence.py`, `test_convergencia_ampliada.py` | **Defecto B** (DL-09): el trapecio suaviza el salto del desvío; error de primer orden ≈ (1 − α)·dt/(2·tf). Marcado xfail |
| §3.7 | Valor recuperado, desperdicio, aprovechado, pérdida | `metrics.valor_recuperado_de_estado`, `construir_indicadores` | `test_indicadores_redondeados.py`, `test_recortes.py` | Recortes inactivos en el caso base (H-17) |
| §3.8 | RK4 + bisección | `integrator.paso_rk4`, `localizar_evento_biseccion` | `test_convergence.py`, `test_convergencia_ampliada.py` | dt vs dt/2 vs dt/4 ≤ 0,096 % |
| §5 | Disrupciones y muestreo | `disruptions.muestrear_corrida`, `construir_perfil_escenario` | `test_cinetica.py`, `test_q0_caso_principal.py`, `test_reproducibility.py` | |
| §5.1 | Extensiones activables | `extensiones.py`, `disruptions.py`, `metrics.py` | `test_extensiones.py` | Apagadas por defecto, byte a byte idénticas |
| §6 | E1, E2, E2R, E3 | `strategies.py` | `test_e3.py`, `test_e2r.py`, `test_rechazo_sala.py`, `test_sesiones_api.py` | |
| §7 | Estadística | `stats.py` | `test_stats.py` | |

**Contraste externo pendiente:** Vensim (`test_vensim.py`, omitido) y Simulink (`scripts/simulink/`, no
ejecutado). Ver `BLOCKERS.md` B-01. La referencia con `solve_ivp` es independiente del integrador del
proyecto, pero usa las mismas ecuaciones escritas por el mismo equipo: no valida la formulación, solo la
integración.
