# Verificación Final (Código, Pruebas, Documentación y Web) — `main` @ `5c8165b`

- **Rol:** Verificador final (Antigravity CLI; sin cambios en código de producción ni documentación, sin ramas ni commits)
- **Fecha:** 2026-11-25
- **Rama y commit verificados:** `main` · `5c8165b`
- **Rango revisado (`git log --first-parent 23102b4..5c8165b`):**
  - `e6c7246` `revision: lote 4b`
  - `988f8d1` `estado: Lote 4b, paso 1: FIX13 definitivo (una sola función de saneamiento de URL para todos los logs y errores)`
  - `83537f9` `Merge fix13e-saneamiento-unico (FIX13 definitivo: T-06)`
  - `6f9148f` `estado: Lote 4b, paso 2: conclusiones exactas de H1 (31/48), H2 (parcial) y H3 (no contrastada)`
  - `35e0cdc` `Merge fix16-conclusiones (FIX16: lote 4b)`
  - `5c8165b` `estado: DETENIDO para la verificación final de Codex (FIX13 definitivo y FIX16); sin etiqueta v1.0`
- **Entorno:** Windows · Python 3.11.9 (`.venv`) · Node.js v24.22.0 · Chromium headless `Chrome/141.0.7390.37` · `CONTRACT_VERSION 1.4.0` · `usar_llm = false`

---

## Tabla resumen de veredictos

| Punto | Veredicto | Evidencia (comandos y salidas) |
|---|---|---|
| **1. FIX13 — Saneamiento de URL (`sim_core/agent_llm.py:sanear_url`)** | **CORRECTO** | • 10/10 casos de `sanear_url` devolvieron exactamente `esquema://host[:puerto]` o `<url inválida>`, sin credenciales, rutas, parámetros ni excepciones (ver §1.1).<br>• Grep completo en `sim_core/*.py` y `web/backend/*.py`: **0** logs, `logging.*`, `print` o excepciones con URL sin sanear (ver §1.2).<br>• `.venv\Scripts\python.exe -m pytest -q -k "url or sanear or cliente"` → **40 passed** (`[100%]`). |
| **2. FIX16 — Consistencia de conclusiones y CSVs** | **CAMBIOS NECESARIOS** | • **Conformes con los CSV:** H1 (`31/48` = `28` pérdida total + `3` parcial; `17` E1 mejor), H2 (parcial), H3 (`1/120` diseño en `pollo/D3/r17`, `0/384` campañas), D3 de fresa (`E1 84,3 %`, `E2 68,9 %`, `E3 81,9 %`) y contraejemplo de lechuga en `CLAUDE.md` §10 (`E1 89,6 %` vs `E2 69,6 %`).<br>• **2 imprecisiones menores frente a `frontera_q0_duracion.csv`** (ver §2.2):<br>&nbsp;&nbsp;1. `E3` con rechazo `"statu_quo"` tiene **`3,33 %` de desperdicio** (`r=11`) en 2 celdas de pérdida parcial (`res 0,80/36 h` y `res 0,90/72 h`), lo cual contradice las frases absolutas *"no desperdicia"* / *"no desperdicia nada"* / *"pasa a 0 %"* en `informe_final.md:287`, `informe_final.md:303`, `articulo_borrador.md:154` y `auditoria/PARA_LA_TUTORA.md:28` (mientras `informe_final.md:220` sí lo acota).<br>&nbsp;&nbsp;2. `informe_final.md:310` generaliza *"31 de 48 combinaciones… Ahí, la regla automática recupera ≈ 69 % frente a 0 % de la rígida"*, cuando E1 recupera `0 %` solo en `28` celdas y `2,3–32,1 %` en las `3` de pérdida parcial. |
| **3. Pruebas completas (Python + Ruff + Frontend)** | **CORRECTO** | • `.venv\Scripts\python.exe -m pytest -q` → **302 aprobadas, 1 omitida** (Vensim, `303` casos, exit `0`).<br>• `.venv\Scripts\ruff.exe check .` → `All checks passed!` (exit `0`).<br>• `.venv\Scripts\ruff.exe format --check .` → `88 files already formatted` (exit `0`).<br>• `npm --prefix web/frontend ci` → `added 204 packages` (exit `0`).<br>• `npm --prefix web/frontend test` → Vitest **14/14 aprobadas** (2 archivos, exit `0`).<br>• `npm --prefix web/frontend run build` → `tsc --noEmit && vite build` OK (`7,13 s`, exit `0`). |
| **4. Comprobación rápida de la web (F-01 y F-08)** | **CORRECTO** | • **F-01:** carga `/` (`fresa-D3-E3-r007`, `"Simulador en vivo"`, `X-Contract-Version: 1.4.0`, `/favicon.svg` HTTP `200`) y navegación por las 5 vistas (`Panel`, `Seguimiento`, `Experimentos`, `Sala IA`, `Modelo`) con **`0` errores de consola**.<br>• **F-08:** `/experimentos` (`"Simulador en vivo"`) muestra en D3 de fresa **E1 `84,3 %`**, **E2 `68,9 %`** y **E3 `81,9 %`**, con **`0` errores de consola**. |

---

## Detalle y evidencia por punto

### 1. FIX13 — Saneamiento de URL (`sim_core/agent_llm.py:sanear_url`) · **CORRECTO**

#### 1.1 Ejecución de los 10 casos sobre `sanear_url`

Comando:
```powershell
.\.venv\Scripts\python.exe -c "from sim_core.agent_llm import sanear_url; casos = ['http://[::1', 'http://[zz::1]:8000/x', 'ftp://servidor/x', 'http://mi host/x', 'http://user:clave@host/x?token=abc', 'https://api.ejemplo.com:8443/v1?key=123', 'http://host:0', 'http://host:70000', '', 'no-es-url']; [print(f'{c!r} -> {sanear_url(c)!r}') for c in casos]"
```

| Entrada | Salida de `sanear_url` | Evaluación |
|---|---|---|
| `"http://[::1"` | `"<url inválida>"` | OK |
| `"http://[zz::1]:8000/x"` | `"<url inválida>"` | OK |
| `"ftp://servidor/x"` | `"<url inválida>"` | OK |
| `"http://mi host/x"` | `"<url inválida>"` | OK |
| `"http://user:clave@host/x?token=abc"` | `"http://host"` | OK (sin credenciales, ruta ni query) |
| `"https://api.ejemplo.com:8443/v1?key=123"` | `"https://api.ejemplo.com:8443"` | OK (sin ruta ni query) |
| `"http://host:0"` | `"<url inválida>"` | OK |
| `"http://host:70000"` | `"<url inválida>"` | OK |
| `""` | `"<url inválida>"` | OK |
| `"no-es-url"` | `"<url inválida>"` | OK |

Ningún caso lanzó excepción y en ningún caso aparecieron credenciales, rutas ni parámetros.

#### 1.2 Grep de logs, `logging.*`, `print` y excepciones con URL en `sim_core/` y `web/backend/`

Comando:
```powershell
Select-String -Path sim_core\*.py, web\backend\*.py -Pattern "logging\.|logger\.|\bprint\(|url|URL"
```

Coincidencias relevantes revisadas (archivo y línea):
- `sim_core/agent_llm.py:230-231`: valida `sanear_url(url) == URL_INVALIDA` y lanza `ValueError` usando únicamente la constante `URL_INVALIDA` (nunca la URL cruda).
- `sim_core/agent_llm.py:304-305` (y registros en `:324`, `:364`, `:392`): `identidad_log = sanear_url(url_http)`.
- `sim_core/agent_llm.py:375`: `errores.append(_sanear_texto_log(f"{type(exc).__name__}: {exc}", url_http))`, donde `_sanear_texto_log` (`:197-210`) delega en `sanear_url` y enmascara fragmentos de consulta/credenciales.
- `sim_core/api.py:269`: `if request.url.path.startswith("/api/"):` — solo condicional de middleware; no se loguea ni se imprime.
- `sim_core/export.py:246`: `print(f"Exportación completada: {resumen}")` — sin URL.
- `sim_core/stats.py:132, 136, 172, 176, 195, 202, 237, 380, 409, 453, 472, 500`: `logger.warning(...)` — solo motivos estadísticos, sin URL.
- `web/backend/*.py`: **0** coincidencias con URL, `logging`, `logger` o `print`.

**Coincidencias con URL sin pasar por `sanear_url`:** **0**.

#### 1.3 Pruebas dirigidas

```text
.\.venv\Scripts\python.exe -m pytest -q -k "url or sanear or cliente"
........................................                                 [100%]
```
(40 aprobadas, 0 fallidas).

---

### 2. FIX16 — Consistencia de conclusiones frente a los CSV · **CAMBIOS NECESARIOS**

#### 2.1 Verificación numérica directa sobre `docs/04_resultados_articulo/datos/`

| Punto contrastado | Dato en CSV / simulador (`5c8165b`) | Documentos revisados (`informe_final.md`, `articulo_borrador.md` v0.5, `CLAUDE.md` §10, `PARA_LA_TUTORA.md`) | Estado |
|---|---|---|---|
| **H1 (exploración `frontera_q0_duracion.csv`)** | `48` celdas: **`28`** pérdida total de E1 (`valor = 0`), **`3`** pérdida parcial (`pollo 1,0/72 h` E1 `2,33 %`, `res 0,8/36 h` E1 `32,13 %`, `res 0,9/72 h` E1 `31,31 %`) → **`31`** celdas donde E2 y ambas E3 superan a E1 en valor y desperdicio; **`17`** restantes donde E1 es la mejor | Todos coinciden en `31/48` (`28 + 3`) y `17` restantes | **Conforme** *(salvo imprecisión en `informe_final.md:310`, ver §2.2)* |
| **H2 (brecha E3 vs E2 en 28 celdas de pérdida total)** | `E2 − E3_contraria`: media `0,40 pp` (máx. `3,43 pp`), desperdicio `E3_contraria = 0,0 %` en las 48 celdas. `E2 − E3_statu_quo`: media `0,72 pp` (máx. `5,15 pp`), desperdicio `E3_statu_quo = 0,0 %` en las 28 celdas de pérdida total pero **`3,33 %`** en 2 celdas de pérdida parcial (`res 0,8/36 h` y `res 0,9/72 h`, réplica 11) | Todos califican H2 como **sostenida parcialmente** (brecha observada; cierre de ventana hacia Pamplona por retardo humano, no) | **Imprecisión menor** en 4 líneas absolutas sobre desperdicio `0 %` (ver §2.2) |
| **H3 (campañas + `pollo/D3/r17`)** | `campanas_confianza_10semillas.csv`: 40 campañas (`4 × 10`), `tasa_acierto = 1,0` en las 40 (`c_final = 0,902 ± 0,089`), `0/384` errores; diseño principal `1/120` en `pollo/D3/r17` (`semilla=59`, `acierto=False`, `valor=67,2944 %`, recomendación `desviar` aplicada por `supervisor` tras `sin_respuesta_2h`) | Todos concluyen H3 **no contrastada** con las mismas cifras exactas | **Conforme** |
| **D3 de fresa (`factorial_celdas.csv`)** | `E1 = 84,3297 %` (`84,3 %`), `E2 = 68,8966 %` (`68,9 %`), `E3 = 81,9062 %` (`81,9 %`) | `informe_final.md:143`, `articulo_borrador.md:109`, `CLAUDE.md:415`, `PARA_LA_TUTORA.md:19`: todos coinciden | **Conforme** |
| **Contraejemplo de lechuga (`CLAUDE.md` §10)** | `frontera_q0_duracion.csv` (`lechuga`, `Q0=0,80`, `72 h`): `E1 = 89,6385 %` (`89,6 %`), `E2 = 69,6144 %` (`69,6 %`), `E3_statu_quo = 87,6117 %` (`87,6 %`) | `CLAUDE.md:415` (`89,6 %` vs `69,6 %`) e `informe_final.md:222` (`E1 89,6; E3 87,6`): exacto | **Conforme** |

#### 2.2 Discrepancias exactas detectadas (archivo y línea)

1. **Afirmaciones absolutas de «0 % de desperdicio» en E3 sin acotar las 2 celdas de `E3_statu_quo` con `3,33 %`:**
   - **Dato real en `docs/04_resultados_articulo/datos/frontera_q0_duracion.csv`:** en `res (Q0=0,80, 36 h)` y `res (Q0=0,90, 72 h)`, `E3` con rechazo `"statu_quo"` registra `desperdicio_media = 3,3333 %` (1 de 30 réplicas: `r=11`, donde el agente recomendó `continuar` a `3,56 h`, luego `desviar` al final del bloqueo, el operador rechazó y el camión llegó a Bucaramanga con `Q < 0,70`, sin desviarse).
   - `docs/04_resultados_articulo/informe_final.md:220` lo expresa correctamente (`"(máximo 3,3 % en dos celdas con \"statu quo\" y E1 parcial)"`), pero las siguientes líneas omiten la salvedad y afirman desperdicio nulo absoluto:
     - `docs/04_resultados_articulo/informe_final.md:287`: *"El cierre de la ventana de desvío por el retardo humano no se observa: E3 siempre llega a Pamplona y no desperdicia."*
     - `docs/04_resultados_articulo/informe_final.md:303`: *"§4.5 rehecha: el desperdicio de E3 pasa de 3–20 % a 0 %"* (fila L10).
     - `docs/04_resultados_articulo/articulo_borrador.md:154`: *"El cierre de la ventana de desvío por el retardo humano no se observa: E3 siempre llega a Pamplona y no desperdicia."*
     - `auditoria/PARA_LA_TUTORA.md:28`: *"El retardo humano no llega a «cerrar la ventana de desvío»: E3 siempre llega a Pamplona y no desperdicia nada."*
   - *Corrección mínima recomendada:* acotar «en las 28 celdas de pérdida total y con rechazo "contraria" (con "statu quo" queda un 3,3 % en dos celdas de E1 parcial por rechazo tardío antes de Bucaramanga, no por cierre de la ventana hacia Pamplona)».

2. **Generalización «frente a 0 % de la rígida» aplicada a las 31 celdas:**
   - `docs/04_resultados_articulo/informe_final.md:310`: *"El desvío solo crea valor cuando el lote no sería aceptado en destino (en la exploración, 31 de 48 combinaciones de calidad inicial baja o bloqueos largos). Ahí, la regla automática recupera ≈ 69 % frente a 0 % de la rígida."*
   - En `frontera_q0_duracion.csv` (y en el propio `informe_final.md:217`), E1 recupera `0 %` únicamente en las **28** celdas de pérdida total; en las **3** celdas restantes de las 31 (pérdida parcial), E1 recupera `2,3 %`, `32,1 %` y `31,3 %`.

---

### 3. Pruebas completas · **CORRECTO**

```text
# Python
.\.venv\Scripts\python.exe -m pytest -q
........................................................................ [ 23%]
........................................................................ [ 47%]
........................................................................ [ 71%]
........................................................................ [ 95%]
.............s.                                                          [100%]
(302 passed, 1 skipped — Vensim; exit 0)

.\.venv\Scripts\ruff.exe check .
All checks passed! (exit 0)

.\.venv\Scripts\ruff.exe format --check .
88 files already formatted (exit 0)

# Frontend (web/frontend)
npm --prefix web/frontend ci      -> added 204 packages, and audited 205 packages in 22s (exit 0)
npm --prefix web/frontend test    -> Test Files 2 passed (2) | Tests 14 passed (14) (exit 0)
npm --prefix web/frontend run build -> tsc --noEmit && vite build: ✓ built in 7.13s (exit 0)
```

---

### 4. Comprobación rápida de la web (F-01 y F-08) · **CORRECTO**

Ejecutado contra `uvicorn sim_core.api:app --host 127.0.0.1 --port 8000` (`usar_llm=false`) y `vite preview --host 127.0.0.1 --port 4173` en Chromium `Chrome/141.0.7390.37` (`1440×900`):

- **F-01:** `/` cargó `fresa-D3-E3-r007` con etiqueta `"Simulador en vivo"`, `X-Contract-Version: 1.4.0`, `/favicon.svg` HTTP `200`, y navegación completa por las 5 vistas (`Panel`, `Seguimiento`, `Experimentos`, `Sala IA`, `Modelo`) con **`0` errores de consola** (`consoleErrors=[]`).
- **F-08:** `/experimentos` (`"Simulador en vivo"`) mostró en D3 de fresa **E1 `84,3 %`**, **E2 `68,9 %`** y **E3 `81,9 %`**, con **`0` errores de consola**.
