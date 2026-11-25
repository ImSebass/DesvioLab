# Resoluciones del lote 4 · 2026-11-25

Responde a `auditoria/revisiones/2026-11-25_revision_codex_lote4.md` (Codex) y a `web/frontend/e2e/reportes/2026-11-25_completo_E2E.md` (Antigravity, 14/14 PASA). Los dos reportes se confirmaron sin modificarlos en `b3c0eb4` ("revision: lote 4 y E2E completo"); por la regla FIX10, las resoluciones van en este archivo.

## Veredictos

| Tarea | Veredicto de Codex | Estado tras el lote 4 |
|---|---|---|
| FIX12 · T-10 | APROBADA | `[x] revisada` |
| T-09 | APROBADA | `[x] revisada` |
| T-13 | APROBADA | `[x] revisada` |
| T-15 | APROBADA (lock verificado también en WSL con Python 3.14) | `[x] revisada` |
| FIX13 · T-06 | CAMBIOS NECESARIOS | Corregida en FIX13 parte 3; verificación de Codex pendiente |
| T-36 | CAMBIOS NECESARIOS | Corregida en FIX14 (finales de línea) y FIX15 (cotas); E2E PASA; verificación de Codex pendiente |
| Cierre documental | CAMBIOS NECESARIOS | Corregido en FIX15; verificación de Codex pendiente |

El E2E completo de Antigravity no deja fallos nuevos. Sus tres observaciones ya estaban registradas:
- F-06: el rechazo "statu quo" solo está disponible desde Python.
- F-07: el envío automático por cercanía de Pamplona queda en T-39.
- F-09: Google Fonts queda en T-24.

La fila de accesibilidad de `VALIDACION_DOCUMENTACION.md` (`DISENO_UI.md` §9) queda cerrada con F-13 PASA.

## Hallazgos y correcciones (por severidad)

| Severidad | Hallazgo | Corrección | Commit |
|---|---|---|---|
| Alta | Afirmaciones de que el agente «acertó siempre» y de que todos los desvíos de E3 en D3 son rechazos (artículo l. 117 y 150, informe l. 258, comparativa l. 16); contraejemplo pollo/D3/r17 | Análisis abajo. Corregidas en el informe (nueva §4.8 y §4.1, §4.2, §4.3, §4.5, §5, L4, conclusiones), el artículo (v0.4), la comparativa y `CLAUDE.md` §10 | FIX15 |
| Alta | FIX13: una URL mal configurada (`relative/test?key=…`) aparecía completa en `errores` del JSONL | `_sanear_texto_log` sustituye en los mensajes de error la URL configurada (y su consulta y credenciales) y cualquier otra URL por su origen o por `<url inválida>`. El cliente HTTP rechaza una URL que no es http(s) válida antes de construir la petición. Pruebas con los dos contraejemplos, sin red | `236477d`, `b5d4f1f` |
| Media | FIX13: `https://example.invalid:abc/path` hacía fallar el log (`partes.port`) antes del sustituto | `_url_sin_credenciales` nunca lanza y devuelve `<url inválida>`. Prueba paramétrica con 5 URL mal formadas | `236477d` |
| Media | T-36: en Windows el escritor usaba CRLF (129 272 frente a 123 332 bytes) | FIX14: `escribir_texto` (`newline="\n"`) y `escribir_csv` (`lineterminator="\n"`) en `export.py`, los dos scripts, los fixtures y el log del agente; `.gitattributes` con `eol=lf` para csv, geojson, jsonl, lock, toml y yml. **No cambió ningún byte de los datos versionados**: r007 (corrida y telemetría) y el corredor se rehacen idénticos (prueba nueva), los fixtures regenerados no cambian y los 32 archivos del árbol que estaban en CRLF se restauraron desde el índice con el mismo contenido | `c2c5648` |
| Media | H1 generalizada a toda la exploración | Acotada: solo recibe apoyo donde esperar pierde el lote (28 de 48 celdas); en las 17 con entrega, E1 sigue siendo la mejor (lechuga, Q0 = 1 y 36 h: 94,2 %) | FIX15 |
| Media | H2: la brecha no demuestra que la ventana se cierre; se comparaba el rango anterior con la media nueva | Reformulada: la brecha es compatible con la degradación durante la espera, pero E3 siempre llega a Pamplona y no desperdicia. Se comparan medias con medias: 7,6 → 0,4 pp ("contraria", 29 → 28 celdas) y 12,9 → 0,7 pp ("statu quo") | FIX15 |
| Media | H3 «se cumple de forma trivial» | «No contrastable», con el recuento de errores del agente | FIX15 |
| Media | E3 con "statu quo" o C = 1 no iguala a E1 en pollo/D3 | Corregido: queda 0,32 pp por debajo por el error del agente en la réplica 17. (76,99 − 67,29)/30 = 0,32 pp es exactamente la diferencia 80,86 − 80,53 | FIX15 |
| Baja | IC de fresa/D3/E3: 79,6 en lugar de 79,5 | Corregido en la tabla de §4.1 | FIX15 |
| Baja | Sensibilidad de Q_d con Q0 = 0,78: «≤ 0,2 pp» (es 0,233) y 59,7 / 66,5 (son 59,6 / 66,4) | «≤ 0,3 pp (0,23)» y 59,6 / 66,4 en el informe y el artículo | FIX15 |
| Baja | «≤ 0,05 pp» (el máximo es 0,0516 pp en pollo/D4) | «≤ 0,06 pp», con los máximos por producto (0,032 / 0,015 / 0,043 / 0,052) | FIX15 |
| Nota | `npm audit`: 1 aviso moderado y 2 críticos | Registrado como T-45 (prioridad baja) | FIX15 |

## Hallazgo científico: pollo/D3, réplica 17

Sin cambiar el modelo ni los datos (simulaciones de diagnóstico con `simular`, scripts fuera del repositorio).

**Muestra de la corrida (semilla 59):**
- Q0 = 0,961; inicio del bloqueo en t = 3,73 h; duración real 44,0 h.
- ε = +0,384 en el reporte de vía: duración reportada 60,9 h.
- Cinética muestreada: z_k = +0,014 y z_E = +0,094 (k = 0,005059 h⁻¹ frente a 0,00499 h⁻¹ nominal).
- τ_H = 2,29 h; C = 0,5.

**Cálculo del agente.** En t = 3,73 h, Q = 0,9432 y el camión está en el km 111,9 (88,1 km de tramo bloqueado por delante).
- Q_est_rep = 0,9432 · exp(−0,00499 · (60,9 + 2,94)) = **0,686 < Q_min,E = 0,70**, así que VE_continuar = 0.
- VE_desviar = 0,70 · 0,938 = 0,657.
- El agente recomienda **desviar** y el supervisor lo aplica (escalamiento a las 2 h, porque τ_H = 2,29 h > 2 h).
- **Con la duración real** el lote habría llegado con Q ≈ 0,74 y se habría aceptado: E1 recupera 76,99 % frente al 67,29 % de E3. A_n = 0 y el desvío es innecesario.

**Contrafactuales:**
- Con la cinética del lote (`conocer_cinetica=True`), la misma recomendación: Q_est_rep = 0,683.
- Con ε = 0, el agente recomienda continuar y E3 iguala a E1 (76,99 %).
- Con C = 1, el mismo resultado, porque decide el supervisor.

**Conclusión: no es un error del modelo ni del agente.** El agente aplica la regla de valor esperado de `CLAUDE.md` §6 con la duración reportada. El error del reporte es una incertidumbre declarada en §5 (ε ~ N(0; 0,2) truncada a ±0,5). A_n (§3.6) juzga con la duración real. Por eso no se tocó código ni se regeneraron datos.

### Recuento de recomendaciones incorrectas ex post

A_n es el acierto de la última recomendación con la duración real (`Indicadores.acierto_recomendacion`, el mismo que usan las campañas).

| Conjunto | Con recomendación | Incorrectas | Detalle |
|---|---:|---:|---|
| Diseño principal: 4 productos × 5 escenarios × 30 réplicas, E3, "contraria" | 120 (solo D3) | 1 | pollo/D3/r17 |
| Ídem con "statu quo" | 120 | 1 | la misma réplica |
| Campañas de confianza: 4 productos × 10 semillas × 40 viajes (incluye la semilla 42) | 384 viajes (todos en D3) | 0 | 1 600 viajes; con un error del 0,8 % se esperarían ≈ 3 |
| Exploración Q0 × duración (fuera del diseño), "contraria" | 1 440 | 121 (8,4 %) | Ver la clasificación |

Clasificación de los 121 casos de la exploración. Para cada uno se volvió a simular con ε = 0, con la cinética del lote y con ambas cosas a la vez:

| Causa | Casos | Descripción |
|---|---:|---|
| Recomendación anterior al bloqueo | 66 | Q0 = 0,75: la alerta salta al despachar (c = 1). El agente recomienda continuar, que es lo correcto con la información del momento; el operador rechaza y el camión desvía antes del bloqueo. A_n = 0 porque, con la duración real, desviar era mejor |
| Error del reporte de vía | 38 | Con ε = 0 la recomendación acierta |
| Cinética nominal | 4 | Con la cinética del lote acierta |
| Reporte o cinética | 5 | Cualquiera de las dos correcciones basta |
| Reporte y cinética juntos | 8 | Solo acierta con las dos correcciones (res, celdas con E1 parcial) |
| Sin explicar | **0** | — |

Las 121 terminan rescatadas en Pamplona (≈ 69 % de valor recuperado); ninguna termina con el lote perdido.

**Implicaciones:**
- **H2:** sin cambios en el diseño principal.
- **H3:** sigue sin poder contrastarse con las campañas actuales. Abre dos decisiones para el equipo y la tutora:
  - **T-43**, definición de A_n: resultado frente a información disponible.
  - **T-44**, campañas de confianza con margen estrecho.

## Verificación

- `python -m pytest -q`: 279 aprobadas y 1 omitida (Vensim).
- `ruff check .` y `ruff format --check .` sin errores.
- `npm run lint`, `npm run typecheck`, `npm test` y `npm run build` en verde.
- Ningún dato versionado cambió de bytes (`git status` limpio tras regenerar los fixtures y rehacer r007).

Verificación de Codex pendiente: FIX13 parte 3, FIX14 y FIX15.
