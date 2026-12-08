# Matriz de verificación y validación (estado al 2026-12-08)

Distingue lo **verificado** (el código hace lo que dice la especificación) de lo **validado** (el modelo
representa el sistema real). DesvioLab tiene verificación amplia y validación limitada: **no debe
presentarse como científicamente validado**.

| Dimensión | Tipo | Estado | Evidencia | Falta |
|---|---|---|---|---|
| Ecuaciones y unidades | Verificación | Cumplida | `MODEL_MATRIX.md`, 533 pruebas | — |
| Integración numérica | Verificación | Cumplida con 2 defectos menores | `verificacion_numerica.md` | Corregir el cruce de L_P en RK4 (defecto A) si el equipo lo decide |
| Reproducibilidad | Verificación | Cumplida | `test_reproducibility.py`, `test_finales_de_linea.py`, manifiesto de resultados | Verificación en Linux |
| Contraste con otra herramienta (Vensim, Simulink) | Verificación externa | **No hecha** | — | Licencia o instalación de Vensim PLE y MATLAB (B-01) |
| Parámetros cinéticos | Validación de datos | Parcial | `registro_parametros.md`, `verificacion_referencias.md` | Textos completos de las fuentes; discrepancia de Ea en fresa |
| Supuestos (τ_W, I0, τ_C, C_0, rangos, supervisor) | Validación de supuestos | Declarados, no validados | `CLAUDE.md` §2, §5, §6 | Revisión con el docente |
| Comportamiento del sistema real (corredor Cúcuta–Bucaramanga) | Validación empírica | **No hecha** | — | Datos de operación o de cierres (INVÍAS) |
| Agente LLM frente al sustituto | Validación del agente | **No superada** | 7/15, κ = 0 (T-49) | Segunda calibración preregistrada (B-03) |
| Conducta humana (τ_H, p_acep = C_n) | Validación HITL | **No hecha** | — | Sesiones con participantes y aval ético (B-04) |
| Revisión sistemática PRISMA | Validación del marco | Parcial | Búsqueda en OpenAlex | Bases institucionales y cribado doble (B-02) |
| Seguridad y privacidad de la web | Verificación | Cumplida localmente | `test_sesiones_api.py`, `test_presupuesto_privacidad.py`, `test_asistente.py` | E2E de Antigravity y revisión de Codex |
