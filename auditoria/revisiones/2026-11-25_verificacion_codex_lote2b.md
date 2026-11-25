# Verificación de Codex del lote 2b · 2026-11-25

**T-10 sigue abierta.** Wilcoxon y Friedman superan sus contraejemplos. En el LMM, la ruta de statsmodels todavía publica contrastes numéricos con varianza residual nula o con un ajuste que declara falta de convergencia. **T-06 y T-18 tienen una salvedad de procedencia** cuando dos clientes inyectados comparten etiqueta. Pasaron las pruebas de conservación de corridas, escalamiento y decisiones humanas.

Revisé los 14 commits de `git log --first-parent f743831..a72cf84`. Las parejas de hashes de la tabla identifican la corrección y su integración en main, respectivamente. Contrasté los casos del [reporte original](2026-11-24_revision_codex_lote2.md) con el [registro de resoluciones](2026-11-24_resoluciones_lote2.md). Repetí pruebas focalizadas en los commits de corrección y ejecuté las suites completas en un clon limpio de `a72cf84`.

| Hallazgo | Commit / integración | Veredicto | Evidencia |
|---|---|---|---|
| FIX02 · T-02 · colisión y corridas canónicas | `a19f27a` / `beee221` | CORREGIDO | Dos POST con Q0 = 0.541207 y 0.6089 produjeron el mismo ID `fresa-D3-E3-r000-xfedc4d06`. El primero respondió 200 y el segundo 409 con cabecera de contrato. El GET posterior conservó el Q0 del primero. Repetir la configuración inicial respondió 200. El gestor verifica la configuración bajo el bloqueo antes de sustituir datos. La canónica `fresa-D3-E3-r007` siguió accesible por su ID y conservó la semilla 49. |
| FIX03.1 · T-10 · Wilcoxon con NaN o error | `5f5275f` / `c0fd7e6` | CORREGIDO | Doce diferencias con NaN produjeron p ausente y advertencia. Pasaron también las pruebas de error numérico y salida no finita. |
| FIX03.1 · T-10 · Friedman con error de SciPy | `5f5275f` / `c0fd7e6` | CORREGIDO | Al hacer que SciPy lanzara `ValueError`, Friedman devolvió p ausente con motivo y advertencia. También rechazó la entrada no finita. |
| FIX03.1 · T-10 · LMM sin réplicas, con bloques desiguales o datos no finitos | `5f5275f` / `c0fd7e6` | CORREGIDO | Los bloques sin réplicas y los de longitud desigual devolvieron ambos p ausentes, motivo, `convergio=False` y `motor="ninguno"`. La entrada no finita tampoco produjo un contraste válido. |
| FIX03.1 · T-10 · LMM con varianza residual nula o sin convergencia | `5f5275f` / `c0fd7e6` | NO CORREGIDO | **Alta.** La protección funciona en el estimador analítico. Con statsmodels reproduje p = (0, 0) y (1, 1) con residuo exactamente nulo. Un ajuste simulado que declaró falta de convergencia también publicó ambos p. Reproducciones debajo. |
| FIX03.2 · T-10 · empate exacto en Wilcoxon y porcentaje de victorias | `238a716` / `3e4b366` | CORREGIDO | Doce diferencias positivas de 1e-10 frente a cero dieron p = 0.00048828125 y 100 % de victorias. Con diferencias exactamente cero se conservó el empate y p = 1. |
| FIX03.2 · T-10 · empate exacto en Friedman | `238a716` / `3e4b366` | CORREGIDO | Doce bloques con valores (0, 1e-13, 2e-13) dieron W = 1 y p ≈ 0.00000614421, de acuerdo con SciPy. La igualdad exacta entre las tres estrategias sí dio p = 1. |
| FIX03.2 · T-10 · sensibilidad de la prueba de redondeo | `238a716` / `3e4b366` | CORREGIDO | La prueba pasó sobre el flujo real. En una segunda ejecución sustituí en memoria el resultado de `experiments.simular` por una copia con `valor_recuperado_pct=12.34567891`. La misma `test_stats_recibe_indicadores_redondeados` falló con `AssertionError: valor_recuperado_pct`. |
| FIX04 · T-03 · reinicio del contador durante la espera | `6de66a6` / `4c93f9b` | CORREGIDO | Reproduje «desviar → continuar → desviar» a las 0, 1 y 1,25 h. La respuesta de 1,75 h dejó de escalar por `segundo_rechazo`. Dos rechazos seguidos de la misma acción sí escalaron. El caso de la solicitud 10 terminó rescatado. |
| FIX05 · T-12 · decisión humana y cambio del reporte de vía | `2d34eb4` / `94d8601` | CORREGIDO | Fresa/D3/E3, semilla 42, disrupción de 1 a 2 h y τH = 1,5 h. La decisión «continuar» a las 2,2 h se aplicó al aviso de 1 h pese al cambio de las 2 h. Una decisión dirigida expresamente al aviso actualizado también se aplicó. Pasaron las pruebas de historial y repetición. |
| FIX06 · T-06 · caché entre clientes | `13f2d75` / `6d24ee9` | CORREGIDO CON PROBLEMAS NUEVOS | Para cliente local, inyectado y repetición del inyectado observé `cache_hit=False, False, True`. Cambiar el modelo separó las respuestas. Dos funciones inyectadas distintas con igual etiqueta, modelo y estado aún comparten la respuesta. Reproducción debajo. |
| FIX06 · T-18 · procedencia en la calibración | `13f2d75` / `6d24ee9` | CORREGIDO CON PROBLEMAS NUEVOS | El log distingue la calibración local de OpenAI. La afirmación general de que identifica siempre al productor en `docs/calibracion_agente.md:26` excede lo que acredita para dos funciones con la etiqueta `inyectado`. |
| FIX07 · T-11 · parámetros duplicados en fixtures y porcentajes fijos en la Sala | `2fbb965` / `2a7a80a` | CORREGIDO | Comprobé las importaciones de umbrales, inventario y parámetros de muestreo desde `sim_core.params`. La Sala usa los valores de `dominio.ts`. Pasaron las cuatro pruebas de fixtures y paridad en el commit de corrección. |
| FIX08 · T-17 · HTTP 500 con JSON truncado | `e16742a` / `467e643` | CORREGIDO | Vitest reprodujo el 500 identificado por `X-Contract-Version` con cuerpo truncado. Se conservó el error HTTP y no se cargaron exportados. El código y su prueba coinciden entre la corrección y la punta auditada. |
| FIX08 · F-12 · mensaje de un recurso inexistente | `e16742a` / `467e643` | CORREGIDO | El 404 identificado con el mensaje de la API mostró ese mensaje. El 404 de una ruta ausente sin ese mensaje conservó la alternativa estática. Pasaron las pruebas de ambos caminos. |
| FIX09 · T-35 · origen de los parámetros web | `27bd1bb` / `686d9a4` | CORREGIDO | `web/README.md` atribuye las fichas de producto a la API e identifica los umbrales y textos mantenidos en el frontend. Pasaron las cinco pruebas de fixtures en este commit, incluida la comparación de los textos de escenarios y modelo. |
| FIX10 · FIX01 · integridad de los reportes | `344ff87` / `7be15a6` | CORREGIDO | CLAUDE.md §9.2 regla 1, AGENTS.md y las convenciones de auditoría concuerdan. Comparé los reportes del lote 2 con `ef77673`: se conservaron íntegros. Las resoluciones están en un archivo separado. |
| FIX10 · T-38 · cobertura E2E en el plan | `344ff87` / `7be15a6` | CORREGIDO | `auditoria/PLAN_AUTONOMO.md:26–38` identifica el punto de control, el lote 2b y los 13 flujos entregados, F-01 a F-12 y F-14, de acuerdo con el reporte original. |
| FIX11 · F-01 · 404 del favicon | `f4a9503` / `dff78af` | CORREGIDO | Verifiqué el enlace a `/favicon.svg`, el SVG incluido en la compilación y la prueba de archivos estáticos en el commit de corrección. La comprobación en navegador corresponde a Antigravity, que registró HTTP 200 para el SVG y cero 404 de `/favicon.ico` en la carga y tres recargas. [E2E del lote 2b, F-01](../../web/frontend/e2e/reportes/2026-11-25_lote2b_E2E.md) |

## Reproducciones pendientes de resolución

**LMM con residuo nulo · alta.** Desde la raíz, con statsmodels 0.15.0, ejecutar:

```python
from sim_core.stats import ajustar_lmm_escenario

for e2, e3 in [([1, 2, 3], [2, 3, 4]), ([0, 1, 2], [0, 1, 2])]:
    r = ajustar_lmm_escenario("D3", {"E1": [0, 1, 2], "E2": e2, "E3": e3})
    print(r.motor, r.var_residual, r.convergio, r.p_e2_vs_e1, r.p_e3_vs_e1, r.motivo)
```

Ambos diseños son exactamente aditivos por bloque y estrategia. Obtuve `statsmodels 0.0 True 0.0 0.0 None` y `statsmodels 0.0 True 1.0 1.0 None`. El resultado depende del motor elegido. En `sim_core/stats.py:400` basta con que el p del motor sea finito para publicarlo. La comprobación de varianza del estimador analítico está en `sim_core/stats.py:449`.

**LMM sin convergencia · alta.** Con E1 = [1, 2, 3], E2 = [1, 3, 4] y E3 = [2, 3, 3], sustituir en memoria el resultado de `_smf.mixedlm(...).fit()` por un ajuste con `converged=False`, `scale=1`, covarianza aleatoria [[1]], efectos fijos vacíos y p de E2/E3 frente a E1 de 0.02 y 0.03. Se obtiene `convergio=False` junto con ambos p numéricos y `motivo=None`. En `sim_core/stats.py:420` la bandera se copia al resultado después de aceptar los contrastes.

**Caché entre dos clientes inyectados · media.** Con caché vacía, usar dos funciones A y B que devuelvan recomendaciones distinguibles. Llamar a `recomendar_llm` con el mismo estado, con (A, modelo m), (B, m) y (B, m2), omitiendo `nombre_cliente`. Observé `cache_hit=False, True, False`: en la segunda llamada B recibe la recomendación de A sin ejecutarse. En `sim_core/agent_llm.py:206` ambas funciones reciben la etiqueta `inyectado` y en la línea 210 la clave usa esa etiqueta. El registro permite identificar la categoría del productor. En este caso no permite distinguir qué función produjo la respuesta.

## Verificación en clon limpio

Checkout de `a72cf84` con estado inicial vacío. Ejecuté Python desde el entorno virtual del proyecto con el clon como directorio de trabajo. npm instaló las dependencias desde el lockfile en `web/frontend`.

| Directorio | Comando | Resultado |
|---|---|---|
| Raíz | `python -m pytest -q` | 192 aprobadas, 1 omitida, 56,06 s. La prueba de Vensim requiere el CSV independiente ausente (`tests/test_vensim.py:73`). Una advertencia de obsolescencia de Starlette/httpx. |
| Raíz | PowerShell: `$archivos = git diff --name-only --diff-filter=ACMR f743831 a72cf84 -- '*.py'`, seguido de `ruff check $archivos` | 13 archivos Python modificados o añadidos. Ruff pasó. |
| `web/frontend` | `npm ci` | Instalación correcta, 62 paquetes añadidos. npm informó tres avisos de auditoría de dependencias, uno moderado y dos críticos, ya registrados en el lote anterior. |
| `web/frontend` | `npm test` | 14 de 14 aprobadas, 10 de datos y 4 de dominio. |
| `web/frontend` | `npm run build` | Compilación TypeScript y empaquetado de producción Vite correctos. |
