# Matriz de trazabilidad del modelo (DL-08; actualizada en AG-DEV-04, 2026-12-10)

Ecuación de `CLAUDE.md` §3 → implementación → prueba que la verifica. Los números de ecuación son los de la
propuesta (no secuenciales).

| Ec. | Contenido | Implementación | Prueba | Observaciones |
|---|---|---|---|---|
| (1) | dQ/dt = −k(T)·Q | `model.derivadas` | `test_arrhenius.py`, `test_shelf_life.py`, `test_referencia_independiente.py` | Error relativo de Q frente a `solve_ivp` ≤ 9e-7 |
| (2) | Arrhenius con T en K | `model.k_arrhenius_kelvin`, `k_arrhenius`, `calcular_k` | `test_units.py`, `test_arrhenius.py` (tabla §4, tol 1e-3) | Guardia T < 150 K |
| (3)–(6) | Inventario y flujos F_E, F_D, F_W | `model.calcular_flujos`, `derivadas` | `test_mass_balance.py` (error < 1e-9·I0) | |
| φ, δ, a_E, a_D | Enclavamientos | `integrator.integrar_corrida`, `model.evaluar_condicion_rechazo` | `test_latches.py`, `test_extremes.py` | Frontera `Q < Q_min,D` estricta en tránsito + `cruce_rechazo_q` en bisección (AG-H017) |
| (7') | Q_est miope sin división por cero | `model.tau_restante_miope`, `q_est` | `test_q_est.py`, `test_extremes.py` | Rama explícita con `math.isinf`; nunca 1/c con c ≤ 1e-9 |
| Q_est_rep | Q_est con reporte de vía | `model.tau_restante_con_reporte`, `q_est_reporte` | `test_e3.py`, `test_e2r.py` | |
| (9)–(10) | Movimiento y regreso por la vía recorrida | `model.derivadas`, `integrator.paso_rk4` | `test_return_route.py`, `test_referencia_independiente.py`, `test_convergencia_ampliada.py` | **Defecto A corregido en DL-09 (`b17ccfc`):** `c_ef` se fija con la `X` inicial del subintervalo y el cruce de `L_P` bisecta el paso; pasa todas las aserciones a `dt = 0,25 h` sin `xfail` |
| (11) | Co-flujos S_E, S_R | `model.derivadas` | `test_mass_balance.py`, `test_referencia_independiente.py` | |
| (12) | Confianza C_{n+1} | `trust.actualizar_confianza`, `simular_campana_confianza` | `test_reproducibility.py`, `test_e2r.py` | |
| A_n | Acierto ex ante (§3.6) | `acierto.acierto_ex_ante`, `valores_esperados_ex_ante` | `test_e2r.py` | Cuadratura determinista 41 × 11 × 7 |
| (8) | Índice de resiliencia IR | `model.valor_rel`, `metrics.calcular_ir_trapecio` | `test_convergence.py`, `test_convergencia_ampliada.py`, `test_referencia_independiente.py` | **Defecto B corregido en DL-09 (`b17ccfc`):** el trapecio usa el límite izquierdo de `P` en el instante del desvío; pasa sin `xfail` |
| §3.7 | Valor recuperado, desperdicio, aprovechado, pérdida | `metrics.valor_recuperado_de_estado`, `construir_indicadores` | `test_indicadores_redondeados.py`, `test_recortes.py` | Recortes inactivos y salidas en rango sin clamp (AG-H014) |
| §3.8 | RK4 + bisección | `integrator.paso_rk4`, `localizar_evento_biseccion` | `test_convergence.py`, `test_convergencia_ampliada.py`, `test_extensiones.py` | Evaluaciones RK4 y bisección de `alerta_q_est` dependientes de `T(t)` cuando `tau_termico_h > 0` (AG-H013); núcleo base intacto |
| §5 | Disrupciones y muestreo | `disruptions.muestrear_corrida`, `construir_perfil_escenario` | `test_cinetica.py`, `test_q0_caso_principal.py`, `test_reproducibility.py` | |
| §5.1 | Extensiones activables | `extensiones.py`, `disruptions.py`, `metrics.py` | `test_extensiones.py` | Apagadas por defecto; huella ampliada idéntica bit a bit |
| §6 | E1, E2, E2R, E3 | `strategies.py`, `api.py` | `test_e3.py`, `test_e2r.py`, `test_rechazo_sala.py`, `test_sesiones_api.py` | Escalamiento `< 10 km` fuerza `aceptada=True` (AG-H004) |
| §7 | Estadística | `stats.py`, `experiments.py` | `test_stats.py` | Finitud exigida en `calcular_estadistico`, `k >= 2` en Friedman (AG-H020) |

**Contraste externo pendiente:** Vensim (`test_vensim.py`, omitido) y Simulink (`scripts/simulink/`, no
ejecutado). Ver `BLOCKERS.md` B-01. La referencia con `solve_ivp` es independiente del integrador del
proyecto, pero usa las mismas ecuaciones escritas por el mismo equipo: no valida la formulación, solo la
integración.

---

## Matriz operativa de orquestación del desarrollo (Programa AG-DEV-01..04)

Registro honesto de las herramientas y subagentes realmente utilizados durante el programa de finalización bajo
Antigravity (`ADR-08`), sin simular delegaciones inexistentes:

| Rol operativo | Capacidad / Contexto real utilizado | Responsabilidad en DesvioLab |
|---|---|---|
| **Orquestador / Planificador y Desarrollador Principal** | Sesión principal Antigravity (modos Planificación y Ejecución en etapas alternadas) | Dirección técnica, arquitectura, correcciones de código en `sim_core/` y `web/frontend/`, pruebas matemáticas, E2E y documentación de cierre |
| **Revisores internos en contexto limpio** | Subagentes `research` dedicados (contexto aislado, solo lectura) en Paso 5 | Inspección independiente del `git diff da06e4a..HEAD`, evidencias crudas, regresión visual DL-16R y coherencia documental antes de la entrega a Claude Code |
| **Auditor técnico externo (posterior)** | Claude Code (fuera de esta sesión) | Auditoría técnica externa independiente a partir de `auditoria/AUDITORIA_EXTERNA_CLAUDE.md` |
| **Auditor científico complementario (posterior)** | Gemini (fuera de esta sesión) | Auditoría científica y metodológica complementaria |
