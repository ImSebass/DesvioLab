# Diseño de la evaluación del agente LLM (DL-13) — sin ejecutar

Este documento **no contiene resultados**. Describe cómo evaluar el agente de decisión cuando haya
presupuesto autorizado (BLOCKERS B-03). El único resultado real sigue siendo el de T-49: 7/15 (47 %),
κ = 0, criterio de acuerdo ≥ 80 % no superado.

## Preguntas
1. ¿El LLM usa `q_est_reporte` cuando la vía está cerrada? (T-49 sugiere que no.)
2. ¿Su acuerdo con el sustituto supera el 80 % en casos estratificados (continuar, desviar, límite)?
3. ¿Sus errores cambian el valor recuperado de E3 en el factorial?

## Diseño
- **Casos:** los 15 estratificados del preregistro T-51 (`docs/03_arquitectura_hitl/calibracion_agente.md`
  §7), sin cambios, más un conjunto de validación separado de 30 casos generado con otra semilla y fijado
  antes de cualquier llamada.
- **Métricas:** acuerdo, κ de Cohen con IC 95 % por bootstrap, matriz de confusión por estrato y error en
  valor esperado (`VE` de la acción elegida frente a la mejor).
- **Controles de costo:** `PresupuestoLLM` con tope en USD, cota de salida verificada (código 6 si no),
  reserva exclusiva del destino; temperatura 0 y caché.
- **Sin sesgo de reajuste:** no se modifica el prompt ni el sustituto entre el preregistro y el análisis;
  cualquier ajuste posterior es un experimento nuevo con su propio preregistro.
- **Pruebas sin red:** las pruebas del cliente usan clientes inyectados (`tests/conftest.py`).
