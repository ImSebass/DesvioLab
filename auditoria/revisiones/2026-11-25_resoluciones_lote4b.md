# Resoluciones del lote 4b · 2026-11-25

Responde a `auditoria/revisiones/2026-11-25_verificacion_codex_lote4b.md`. El reporte se confirmó sin modificarlo en el commit "revision: lote 4b" y, por la regla FIX10, las resoluciones van en este archivo.

## Veredictos

| Punto | Veredicto de Codex | Estado |
|---|---|---|
| Pollo/D3/r017, recuentos del diseño, campañas y exploración | CORRECTO | Cerrado |
| FIX14 (UTF-8 con LF) | CORRECTO | Cerrado: `[x] revisada` |
| Verificación en clon limpio (pytest, ruff, npm) | CORRECTO | — |
| FIX13 (URL inválidas) | CAMBIOS NECESARIOS | Corregido en FIX13 definitivo; verificación de Codex pendiente |
| Conclusiones de H1 y H2 y nota de `CLAUDE.md` §10 | CAMBIOS NECESARIOS | Corregidas en FIX16; verificación de Codex pendiente |

## Hallazgos y correcciones

| Hallazgo | Corrección | Commit |
|---|---|---|
| **FIX13:** `http://[::1` daba errores sin el marcador; `ftp://example.invalid/path` registraba `ftp://example.invalid` como identidad; `https://bad host.invalid/path` registraba el host con espacio e intentaba invocar el transporte | Una sola función, `sanear_url`, con regla estricta: solo `http`/`https`, host válido (nombre DNS, IPv4 o IPv6 entre corchetes, sin espacios ni caracteres de control) y puerto 1–65535. Devuelve solo `esquema://host[:puerto]` o `<url inválida>` y nunca lanza. La usan:<br>• el `cliente_id` de los tres puntos de log (respuesta, acierto de caché y fallo con sustituto);<br>• los mensajes de error (`_sanear_texto_log` delega en ella);<br>• el cliente HTTP, que no conecta con una URL inválida y lanza un error que solo contiene `<url inválida>`.<br>Desaparece la función anterior, `_url_sin_credenciales`. | `83537f9` (merge) |
| Pruebas de FIX13 | `test_sanear_url_validas` (6 casos, incluida IPv6 y credenciales) y `test_sanear_url_invalidas` (16 casos, entre ellos los tres de Codex). `test_todos_los_puntos_de_log_usan_sanear_url` recorre, con 6 URL que incluyen los tres casos de Codex, los tres puntos de log. Comprueba:<br>• `cliente_id == sanear_url(url)` en todos;<br>• 2 errores saneados;<br>• sin llamadas al transporte con una URL inválida;<br>• en todo el JSONL no aparece la URL, `MARCADOR`, el host con espacio, el usuario, la ruta ni la consulta. | `83537f9` |
| Comprobación con grep | En `sim_core/`, `scripts/` y `web/backend/` la única URL que se registra está en `agent_llm.py`, y sus tres usos pasan por `sanear_url`:<br>• `cliente_id`;<br>• `errores`, mediante `_sanear_texto_log`;<br>• el rechazo del cliente HTTP, que usa la constante `URL_INVALIDA`.<br>`api.py` solo usa `request.url.path` para enrutar, sin registrarlo. Los únicos `logger`/`print` del núcleo (`stats.py`, `export.py`) no reciben URL. | — |
| **H1:** «solo» las 28 celdas de pérdida total omitía las 3 de pérdida parcial | «Se rechaza en el diseño principal; apoyo descriptivo en la exploración: 31 de 48 celdas». Son las 28 de pérdida total más res 0,80/36 h, res 0,90/72 h y pollo 1,00/72 h, donde E2 y las dos variantes de E3 recuperan más valor y desperdician menos que E1. En las 17 restantes E1 es la mejor (verificado sobre `frontera_q0_duracion.csv`). | FIX16 |
| **H2:** «se sostiene en sus dos partes» excedía la evidencia | «Sostenida parcialmente: la brecha de rendimiento se observa; el cierre de la ventana de desvío por el retardo humano no» (E3 siempre llega a Pamplona sin desperdicio). | FIX16 |
| **H3** | «No contrastada», con el recuento de §4.8. | FIX16 |
| `CLAUDE.md` §10 generalizaba que E2 acierta con Q0 ≤ 0,80 o bloqueos ≥ 72 h (contraejemplo: lechuga 0,80/72 h, E1 89,64 % frente a E2 69,61 %) | Reescrita con las 31 de 48 celdas y el contraejemplo. | FIX16 |

Archivos de FIX16:
- `docs/04_resultados_articulo/informe_final.md`: resumen, §4.5, §4.7, §4.8 y §5;
- `articulo_borrador.md` v0.5;
- `CLAUDE.md` §8, §10 y §11;
- `docs/02_modelo_matematico/modelo_matematico.md` §8 (recuento de pruebas);
- `docs/TABLERO.md` y `auditoria/BACKLOG_MEJORAS.md`;
- este archivo;
- `auditoria/PARA_LA_TUTORA.md`.

La comparativa `T-36_comparativa.md` no formula conclusiones sobre H1–H3 y no cambia.

## Verificación

- `python -m pytest -q`: **302 aprobadas y 1 omitida** (Vensim).
- `ruff check .` y `ruff format --check .` sin errores.
- No se tocó `web/` ni los datos.

Verificación de Codex pendiente: FIX13 definitivo y FIX16.
