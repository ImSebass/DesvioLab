# Verificación y validación

## Enfoque

La verificación comprueba que el programa resuelve bien las ecuaciones del modelo. La validación comprueba que el modelo representa el sistema con una confianza suficiente para su propósito (Barlas, 1996; Sterman, 2000). Las pruebas obligatorias están en el archivo maestro del proyecto (`CLAUDE.md` §8) y se ejecutan con `python -m pytest -q`.

Estado al 26 de noviembre de 2026, en el commit revisado por Codex en el lote 5 (`88d531e`): **344 pruebas de Python, 343 aprobadas y 1 omitida**. La omitida es el contraste con Vensim, que espera el CSV del modelo de referencia. La web tiene además 19 pruebas de Vitest, todas aprobadas, y pasan el análisis estático (`ruff`, ESLint y `tsc`) y la compilación de producción.

## Pruebas obligatorias

**Tabla 1.** Pruebas de verificación y validación de `CLAUDE.md` §8 y su estado.

| Prueba | Archivo | Criterio | Casos | Estado |
|---|---|---|---:|---|
| Consistencia de unidades | `test_units.py` | °C se convierte a K antes de Arrhenius | 4 | Aprobada |
| Valores de Arrhenius | `test_arrhenius.py` | k(T) de la tabla de productos, tolerancia 10⁻³ | 4 | Aprobada |
| Balance de masa | `test_mass_balance.py` | I + E + R + W = I0 en todo instante, error < 10⁻⁹ · I0 | 15 | Aprobada |
| Condiciones extremas | `test_extremes.py` | c = 0 sin error ni NaN; Q_est = 0 en E2; temperatura alta ⇒ φ = 1 | 3 | Aprobada |
| División por cero de (7) | `test_q_est.py` | c ∈ {0; 10⁻¹²; 10⁻⁶; 0,3; 1} y X ∈ {0; 79; 80; 150; 200} dan resultados finitos en [0, 1] | 27 | Aprobada |
| Vida útil de la literatura | `test_shelf_life.py` | t(Q = 0,5) a 4 °C igual a la vida útil de la tabla (±1 %) | 4 | Aprobada |
| Sensibilidad al paso | `test_convergence.py` | dt frente a dt/2: diferencia < 1 % en todos los indicadores | 15 | Aprobada |
| Variables enclavadas | `test_latches.py` | δ y φ nunca vuelven a 0 | 16 | Aprobada |
| Desvío tras pasar Pamplona | `test_return_route.py` | el regreso es a v0, sin efecto de c(t) | 1 | Aprobada |
| Asistente de la Sala IA | `test_asistente.py` | el contexto no contiene la duración real, el contrafactual, A_n ni datos posteriores al instante; caché, límite por sesión, plantilla de respaldo, registro sin clave y sin red | 23 | Aprobada |
| Contratos | `test_contracts.py` | ida y vuelta JSON de todos los contratos | 13 | Aprobada |
| Paridad Python–TypeScript | `test_contracts_ts.py` | los contratos coinciden en versión, campos, tipos y opcionalidad | 12 | Aprobada |
| Reproducibilidad | `test_reproducibility.py` | misma semilla ⇒ resultados idénticos byte a byte | 12 | Aprobada |
| Contraste con Vensim | `test_vensim.py` | diferencias < 1 % frente al CSV de Vensim PLE | 3 | 2 aprobadas y 1 omitida (falta el CSV) |
| API HTTP | `test_api.py` | los endpoints, la cabecera de versión, los códigos 404/409/422/500 y el flujo simular → decidir → reanudar | 31 | Aprobada |

*Nota.* El recuento de casos sale de `pytest --collect-only` en el estado descrito. Las pruebas no llaman a ninguna API externa: `tests/conftest.py` borra las claves y bloquea la red en cada prueba.

## Otras pruebas

**Tabla 2.** Pruebas adicionales del proyecto.

| Archivo | Qué comprueba | Casos |
|---|---|---:|
| `test_stats.py` | Friedman, Wilcoxon-Holm, tamaños del efecto y modelo mixto, incluidos los casos degenerados (p = `null` con motivo, nunca p = 1 inventado) | 56 |
| `test_agente.py` | agente LLM con cliente inyectado: caché, validación JSON, respaldo al sustituto y registro sin credenciales | 43 |
| `test_e3.py` | re-consulta, escalamiento por segundo rechazo y decisiones humanas de E3 | 17 |
| `test_cinetica.py` | muestreo de k_ref y Ea y decisión con la cinética nominal | 11 |
| `test_q0_caso_principal.py` | calidad inicial del caso principal y sensibilidad «lote recién cosechado» | 9 |
| `test_rechazo_sala.py` | rechazo «statu quo» en la Sala IA y textos de la interfaz | 8 |
| `test_fixtures_web.py` | datos de prueba y copias de parámetros en la web | 5 |
| `test_finales_de_linea.py` | datos en UTF-8 con LF, idénticos en Windows y Linux | 5 |
| `test_telemetria.py` | emulador de telemetría | 4 |
| `test_indicadores_redondeados.py` | la estadística usa los indicadores publicados | 2 |
| `test_web_estatica.py` | archivos estáticos de la web | 1 |

## Validación externa y pendientes

- **Contraste con Vensim (pendiente).** La prueba está lista y se activa al aparecer `tests/fixtures/vensim/referencia_vensim_nominal.csv`. La guía para construir el modelo de referencia está en el Anexo B.
- **Reproducción de la versión anterior.** Codex reprodujo en el lote 5 los resultados del 25 de noviembre con el código actual: seis CSV y dos figuras son idénticos byte a byte, un CSV conserva las cifras con un formato ampliado, y los metadatos y dos figuras difieren por la fecha de ejecución y por los textos calculados (informe final, 4.7).
- **Hallazgos de código abiertos.** La revisión del lote 5 (`auditoria/revisiones/2026-11-26_revision_codex_lote5.md`) dejó abiertos dos bloqueantes, B1 (el asistente puede anticipar la decisión del supervisor simulado) y B2 (el freno de costo de la calibración puede llegar tarde), además de I1–I7, I11, M1–M3 y M8. Ninguno cambia las cifras del diseño experimental. Deben corregirse antes de las sesiones con personas y de cualquier calibración pagada.
- **Flujos de prueba de la web (E2E).** Los flujos S-01 a S-07 de la Sala IA están pendientes de Antigravity.

## Referencias

<!-- generadas -->
