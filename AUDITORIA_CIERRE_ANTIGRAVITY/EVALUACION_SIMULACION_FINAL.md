# Evaluación Final de Modelo Matemático, Simulación, Estadística y Reproducibilidad — DesvíoLab

**Fecha:** 2026-12-10  
**Versión evaluada:** rama `desviolab_audit_fix_program`, commit funcional `decbfeb` (cierra `AG-DEV-03` y `AG-AUD-INT`)

---

## 1. Preservación Íntegra del Modelo Base (`tau_termico_h = 0`)

- **Rama base inalterada:** En `sim_core/integrator.py`, cuando `perfil.tau_termico_h <= 0.0`, tanto `paso_rk4()` como `candidatos_evento()` conservan exactamente la evaluación de `k(T)` sin modificar las ecuaciones (1)–(12), `(7')` ni las correcciones `DL-09` de los Defectos A y B.
- **Evidencia de huella criptográfica (`evidencias/huella_ampliada_final.txt`):**
  - Muestra ampliada (`375` casos sin inercia térmica): **`366bfa29cd2fa18d55f1b6d5b83ff55c50a4195d86eba2f4f482e0510b3c1e26`** (`14.05 s`), **idéntica bit a bit** a la línea base `da06e4a`.
- **Integridad de exportación y ausencia de `NaN`/`inf`:** `scripts/comparar_resultados.py` revisó `214` archivos en datos actuales y `web/public/data/` reportando `0` `NaN` ni infinitos (`evidencias/comparacion_final.md`). El manifiesto SHA-256 actualizado se archivó en `manifiestos/manifiesto_resultados_final.json`.

---

## 2. Correcciones Matemáticas y Numéricas Ejecutadas (`AG-DEV-03`)

1. **`AG-H013` — Orden 4 y bisección continua con inercia térmica (`tau_termico_h > 0`):**
   - `paso_rk4()` en `sim_core/integrator.py` ahora evalúa `k(T(t))` en `t_h` (etapa 1), `t_h + 0.5*h` (etapas 2 y 3) y `t_h + h` (etapa 4) cuando `perfil.tau_termico_h > 0.0`.
   - `candidatos_evento()` para `alerta_q_est` evalúa `k(T(t))` en ambos extremos del paso y dentro de la función lambda bisectada (`_t`), eliminando el error `O(dt)` de `~0.089 h`.
   - **Verificación:** `tests/test_extensiones.py` y `pruebas_independientes/test_ind_math_ref.py` confirman convergencia `< 1e-4 h` en `pollo D4+E2` (`q0=0.78`, `tau_termico_h=3.0`). En la huella de regresión base (`269` casos, `evidencias/huella_regresion_ag_dev_03.txt`), **`261 / 269` casos son idénticos a `da06e4a`** y cambian únicamente los 8 casos esperados con inercia térmica (`*-D4-E1/E3-ext`).
2. **`AG-H017` — Frontera exacta `Q < Q_min,D` y ventana `L_P`:**
   - `procesar_eventos_puntuales(..., cruce_rechazo_q: bool = False)` aplica `< self.q_min_d` estricto por defecto (reservando `<=` para el reingreso tras bisección de cruce y evitar re-disparo infinito), alineado con `CLAUDE.md §3.2` y `_llegada_pamplona`. Unificado `l_p_km - 1e-9` en `paso_rk4`. Verificado con `q0 = 0.50` exacto en `tests/test_extremes.py` y `test_ind_math_ref.py`.
3. **`AG-H010` — Conteo seguro de recortes:**
   - `RECORTES_ACTIVOS` protegido por `_CANDADO_RECORTES = threading.Lock()` además de contador por instancia `ResultadoIntegracion.recortes_q` (`0` activaciones en 400 corridas evaluadas en frío y en paralelo en `tests/test_recortes.py`).
4. **`AG-H020` — Robustez estadística y experimental:**
   - `sim_core/stats.py`: validación explícita `math.isfinite` (lanza `ValueError` ante `NaN`/`inf`) en `calcular_estadistico` y `_varianza_muestral`; guarda `if k < 2:` en `prueba_friedman_kendall`; eliminada constante muerta `PARES_ESTRATEGIAS`.
   - `sim_core/experiments.py`: pruebas comparativas habilitadas con `len(lista_estrategias) >= 2` (ya no exige `"E3"` obligatoriamente) y sensibilidad `tau_H` revisa `any(d.escalado for d in c.decisiones)`. Verificado en `tests/test_stats.py` y `pruebas_independientes/test_ind_experiments_stats.py`.
5. **`AG-H014` — Endurecimiento de pruebas científicas y de API:**
   - Reforzadas `test_recortes.py` (400 corridas + cálculo crudo sin clamping + hilos concurrentes), `test_referencia_independiente.py` (16 casos frente a `DOP853` a `dt = 0.25 h` con `D2`, `lechuga`, `res`, rechazo `phi=1` y retorno `X > L_P`), `test_ip_cliente.py`, `test_web_estatica.py`, `test_api.py` y `test_stats.py`.

---

## 3. Verificaciones Numéricas Agregadas

- **Malla de convergencia ampliada (`DESVIOLAB_CONVERGENCIA_COMPLETA=1`):** **`51 / 51` casos aprobados** en `58.44 s` (`evidencias/convergencia_ampliada.txt`).
- **Suite independiente de auditoría (`AUDITORIA_CIERRE_ANTIGRAVITY/pruebas_independientes/`):** **`14 / 14` pruebas aprobadas** (`evidencias/pruebas_independientes.txt`).

---

## 4. Transparencia Sobre `docs/04_resultados_articulo/datos/sensibilidad_extensiones.csv`

- Como política estricta de preservación histórica (`§9` de la directiva), **no se sobreescribieron los archivos originales en `docs/04_resultados_articulo/` ni `auditoria/final/`**.
- Al medir la diferencia entre el CSV histórico publicado de la extensión `inercia_termica` (`59aa375`) y el código corregido tras `AG-H013`, se observó diferencia en las `16` filas de `inercia_termica` (`max_delta_abs = 0.000500 pp`: p. ej. pollo `92.7316` vs `92.7321`), documentada íntegramente en [`evidencias/delta_inercia_termica.txt`](evidencias/delta_inercia_termica.txt). Ninguna cifra redondeada a 1 decimal ni ninguna conclusión de `informe_final.md` / `articulo_borrador.md` cambia, y `web/public/data/` (`tau_termico_h = 0`) es idéntico al modelo base.

---

## 5. Limitación Científica Vigente

La verificación contra `scipy.integrate.solve_ivp` (`DOP853`), `scipy.stats` y `statsmodels` demuestra **exactitud computacional respecto a `CLAUDE.md`**. No sustituye el contraste externo en Vensim PLE (`test_vensim.py:75`, `skipped`), MATLAB/Simulink (`B-01`), calibración LLM pagada `T-52` (`B-03`), datos operativos de corredores reales ni estudios empíricos (`B-04`).
