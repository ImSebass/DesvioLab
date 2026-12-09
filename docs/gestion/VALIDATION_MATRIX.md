# Matriz de verificación y validación (estado al 2026-12-09, `v1.0.0-rc.3`)

Distingue lo **verificado** (el código hace lo que dice la especificación) de lo **validado** (el modelo
representa el sistema real). DesvioLab tiene verificación amplia y validación limitada: **no debe
presentarse como científicamente validado**.

| Dimensión | Tipo | Estado | Evidencia | Falta |
|---|---|---|---|---|
| Ecuaciones y unidades | Verificación | Cumplida | `MODEL_MATRIX.md`; pytest: 592 aprobadas, 9 omitidas justificadas, 0 fallos (rc.3) | — |
| Integración numérica | Verificación | Cumplida | `verificacion_numerica.md`; defectos A y B corregidos en `b17ccfc` (rc.2); malla completa 123/123 y referencia independiente con `solve_ivp` (rc.3) | Contraste con otra herramienta (fila siguiente) |
| Reproducibilidad | Verificación | Cumplida | `test_reproducibility.py`, `test_finales_de_linea.py`, manifiesto de resultados | Verificación en Linux |
| Contraste con otra herramienta (Vensim, Simulink) | Verificación externa | **No hecha** | — | Licencia o instalación de Vensim PLE y MATLAB (B-01) |
| Parámetros cinéticos | Validación de datos | Parcial | `registro_parametros.md`, `verificacion_referencias.md` | Textos completos de las fuentes; discrepancia de Ea en fresa |
| Supuestos (τ_W, I0, τ_C, C_0, rangos, supervisor) | Validación de supuestos | Declarados, no validados | `CLAUDE.md` §2, §5, §6 | Revisión con el docente |
| Comportamiento del sistema real (corredor Cúcuta–Bucaramanga) | Validación empírica | **No hecha** | — | Datos de operación o de cierres (INVÍAS) |
| Agente LLM frente al sustituto | Validación del agente | **No superada** | 7/15, κ = 0 (T-49) | Segunda calibración preregistrada (B-03) |
| Conducta humana (τ_H, p_acep = C_n) | Validación HITL | **No hecha** | — | Sesiones con participantes y aval ético (B-04) |
| Revisión sistemática PRISMA | Validación del marco | Parcial | Búsqueda en OpenAlex | Bases institucionales y cribado doble (B-02) |
| Seguridad y privacidad de la web | Verificación | Cumplida localmente | `test_sesiones_api.py`, `test_reloj_decisiones.py`, `test_contador_diario.py`, `test_ip_cliente.py`, `test_presupuesto_privacidad.py`, `test_asistente.py`; E2E local 23 flujos; sin solicitudes a terceros (S-19, S-21) | Comprobación en Render desplegado (AS-01) y auditoría externa |
