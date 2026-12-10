# Matriz de verificación y validación (estado al 2026-12-10, `v1.0.0-ag1`)

Distingue lo **verificado** (el código hace lo que dice la especificación) de lo **validado** (el modelo
representa el sistema real). DesvioLab tiene verificación computacional amplia y validación empírica limitada:
**no debe presentarse como científicamente validado**.

| Dimensión | Tipo | Estado | Evidencia | Falta |
|---|---|---|---|---|
| Ecuaciones y unidades | Verificación | Cumplida | `MODEL_MATRIX.md`, `RESULTADOS_PRUEBAS_FINALES.md` | — |
| Integración numérica | Verificación | Cumplida | `verificacion_numerica.md`; malla ampliada `DESVIOLAB_CONVERGENCIA_COMPLETA=1`: `51/51` aprobadas sin xfail (`evidencias/convergencia_ampliada.txt`); referencia `solve_ivp` ampliada a `dt = 0,25 h`, `D2`, `φ = 1` y retorno `X > L_P` (`AG-H014`); RK4/bisección térmica con `tau_termico_h > 0` (`AG-H013`) y guarda estricta `Q < Q_min,D` (`AG-H017`) | Contraste externo con Vensim/MATLAB (fila siguiente) |
| Estadística y experimentos | Verificación | Cumplida | `test_stats.py`, `test_ind_experiments_stats.py`: rechazo `NaN`/`inf`, `k < 2` en Friedman y `len(estrategias) >= 2` (`AG-H020`) | — |
| Reproducibilidad | Verificación | Cumplida | `huella_regresion.py --ampliada` idéntica bit a bit (`366bfa29...`, 375 casos); `huella_regresion.py` idéntica en 261/269 casos (solo cambian los 8 `*-D4-*-ext` térmicos); `scripts/comparar_resultados.py` sin NaN/inf | Verificación remota en Linux CI tras push (`B-08`) |
| Contraste con otra herramienta (Vensim, Simulink) | Verificación externa | **No hecha** | `test_vensim.py` (omitido) y script Simulink sin ejecutar | Instalación de Vensim PLE y MATLAB (`B-01`) |
| Parámetros cinéticos | Validación de datos | Parcial | `registro_parametros.md`, `verificacion_referencias.md` | Textos completos de las fuentes; discrepancia de Ea en fresa |
| Supuestos (τ_W, I0, τ_C, C_0, rangos, supervisor) | Validación de supuestos | Declarados, no validados | `CLAUDE.md` §2, §5, §6 | Revisión con el docente |
| Comportamiento del sistema real (corredor) | Validación empírica | **No hecha** | — | Datos reales de operación/cierres (INVÍAS) |
| Agente LLM frente al sustituto | Validación del agente | **No superada** | 7/15, κ = 0 (`T-49`) | Segunda calibración preregistrada `T-52` (`B-03`) |
| Conducta humana (τ_H, p_acep = C_n) | Validación HITL | **No hecha** | Protocolo e aislamiento temporal/cercanía verificados en software (`AG-H004`, `AG-H006`) | Sesiones con participantes y aval ético (`B-04`) |
| Revisión sistemática PRISMA | Validación del marco | Parcial | Búsqueda en OpenAlex | Bases institucionales y cribado doble humano (`B-02`) |
| Seguridad, presupuesto LLM, sesiones y frontend | Verificación | Cumplida localmente | `AG-DEV-01` y `AG-DEV-02`: aislamiento `.env`/`DESVIOLAB_PERMITIR_LLM` (`AG-H001`), rechazo tokens negativos (`AG-H002`), batch fuera de `RLock` (`AG-H003`), idempotencia tras reloj (`AG-H007`), resiliencia 401 (`AG-H005`), resincronización ciclo `k` (`AG-H012`), E2E **25/25**, `npm audit` = **0** vulns (`AG-H016`), regresión visual `DL-16R` **70/70** + mapa **0 px²** solapamiento (`AG-H018`) | Comprobación en Render/GitHub Pages tras despliegue (`B-08`) y auditoría externa de Claude Code (`B-07`) |
