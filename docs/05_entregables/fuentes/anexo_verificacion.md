# Verificación y validación

## Enfoque

La verificación comprueba que el programa resuelve bien las ecuaciones del modelo. La validación comprueba que el modelo representa el sistema con una confianza suficiente para su propósito (Barlas, 1996; Sterman, 2000). Las pruebas obligatorias están en el archivo maestro del proyecto (`CLAUDE.md` §8) y se ejecutan con `python -m pytest -q`.

Estado al 8 de diciembre de 2026, tras el programa de consolidación (corrección de dos defectos numéricos y regeneración de los datos): **551 pruebas de Python, 542 aprobadas y 9 omitidas**. Las omitidas son 8 casos de la malla completa de convergencia, que se ejecuta aparte (123 aprobadas), y el contraste con Vensim, que espera el CSV del modelo de referencia. La web tiene además 71 pruebas de Vitest, todas aprobadas, y pasan el análisis estático (`ruff`, ESLint y `tsc`) y la compilación de producción.

## Pruebas obligatorias

**Tabla 1.** Pruebas de verificación y validación de `CLAUDE.md` §8 y su estado.

| Prueba | Archivo | Criterio | Casos | Estado |
|---|---|---|---:|---|
| Consistencia de unidades | `test_units.py` | °C se convierte a K antes de Arrhenius | 4 | Aprobada |
| Valores de Arrhenius | `test_arrhenius.py` | k(T) de la tabla de productos, tolerancia 10⁻³ | 4 | Aprobada |
| Balance de masa | `test_mass_balance.py` | I + E + R + W = I0 en todo instante, error < 10⁻⁹ · I0 | 20 | Aprobada |
| Condiciones extremas | `test_extremes.py` | c = 0 sin error ni NaN; Q_est = 0 en E2; temperatura alta ⇒ φ = 1 | 3 | Aprobada |
| División por cero de (7) | `test_q_est.py` | c ∈ {0; 10⁻¹²; 10⁻⁶; 0,3; 1} y X ∈ {0; 79; 80; 150; 200} dan resultados finitos en [0, 1] | 27 | Aprobada |
| Vida útil de la literatura | `test_shelf_life.py` | t(Q = 0,5) a 4 °C igual a la vida útil de la tabla (±1 %) | 4 | Aprobada |
| Sensibilidad al paso | `test_convergence.py` | dt frente a dt/2: diferencia < 1 % en todos los indicadores | 20 | Aprobada |
| Variables enclavadas | `test_latches.py` | δ y φ nunca vuelven a 0 | 21 | Aprobada |
| Desvío tras pasar Pamplona | `test_return_route.py` | el regreso es a v0, sin efecto de c(t) | 1 | Aprobada |
| Asistente de la Sala IA | `test_asistente.py` | el contexto no contiene la duración real, el contrafactual, A_n ni datos posteriores al instante; caché, límite por sesión, plantilla de respaldo, registro sin clave y sin red | 26 | Aprobada |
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
| `test_extensiones.py` | extensiones activables de §5.1: apagadas dan resultados idénticos al caso base; cada una con su efecto y el balance de masa | 25 |
| `test_e2r.py` | estrategia E2R y A_n ex ante (cuadratura determinista) | 13 |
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
- **Reproducción de la versión anterior.** Codex reprodujo en el lote 5 los resultados del 25 de noviembre con el código de entonces. Desde T-58 ya no se reproducen byte a byte con el código actual, porque E2R y el A_n ex ante cambian las salidas (informe final, 4.10). Las extensiones apagadas sí reproducen el caso base byte a byte (`test_extensiones.py`).
- **Hallazgos de código abiertos.** La revisión del lote 5 (`auditoria/revisiones/2026-11-26_revision_codex_lote5.md`) dejó dos bloqueantes: B1 (el asistente podía anticipar la decisión del supervisor simulado), **corregido en T-55**, y B2 (el freno de costo de la calibración puede llegar tarde), abierto, además de I1, I3–I7, I11, M1–M3 y M8. Ninguno cambia las cifras del diseño experimental. B2 debe corregirse antes de cualquier calibración pagada.
- **Flujos de prueba de la web (E2E).** Los flujos S-01 a S-07 de la Sala IA están pendientes de Antigravity.

## Referencias

<!-- generadas -->
