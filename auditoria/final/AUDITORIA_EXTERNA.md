# Paquete para la auditoría externa — DesvioLab v1.0.0-rc.1

Preparado el 2026-12-08 para un auditor externo (por ejemplo, Gemini u otra persona revisora). Este
documento no contiene conclusiones de esa auditoría: es el material y las instrucciones para hacerla.

## 1. Alcance
- **Qué se audita:** el diff `baseline/pre-consolidacion-5b66e52..v1.0.0-rc.1` de la rama
  `chore/desviolab-v1-consolidacion` (seguridad de la API y de la Sala, presupuesto y privacidad de los LLM,
  verificación numérica, trazabilidad y documentación).
- **Qué no cambió:** los resultados científicos publicados (T-58, commit `d67cc1e`) y la calibración
  histórica 7/15 (κ = 0).
- **Fuente de verdad:** `CLAUDE.md` (ecuaciones, parámetros, reglas). Ante una contradicción, gana ese
  archivo.

## 2. Material
| Archivo | Contenido |
|---|---|
| `auditoria/final/linea_base/` | Salidas de las pruebas antes del programa (407 + 1 omitida) |
| `auditoria/final/verificacion_final/` | Salidas al cierre: pytest (533 / 9 omitidas / 5 xfail), ruff, Vitest (27), ESLint, build, npm audit (0) |
| `auditoria/final/manifiesto_resultados.json` | SHA-256 de cada archivo publicado, commit de generación y núcleo cambiado desde entonces |
| `docs/gestion/TASK_QUEUE.md` | DL-01…DL-18 y H-01…H-26 con estado y evidencia |
| `docs/gestion/MODEL_MATRIX.md`, `VALIDATION_MATRIX.md` | Ecuación → código → prueba; verificación frente a validación |
| `docs/gestion/BLOCKERS.md`, `DECISIONS.md` | Bloqueos externos y ADR |
| `docs/02_modelo_matematico/verificacion_numerica.md` | Convergencia y referencia independiente; defectos A y B |
| `auditoria/revisiones/2026-12-08_resoluciones_lote5_codigo.md` | Resolución de los hallazgos de código del lote 5 de Codex |

## 3. Cómo reproducir
```powershell
pip install -r requirements.lock
python -m pytest
$env:DESVIOLAB_CONVERGENCIA_COMPLETA = "1"; python -m pytest tests/test_convergencia_ampliada.py
ruff check . ; ruff format --check .
npm --prefix web/frontend ci
npm --prefix web test ; npm --prefix web run lint ; npm --prefix web run build
python scripts/manifiesto_resultados.py
```
Las pruebas no llaman a la red ni a ningún LLM (`tests/conftest.py`).

**Ojo al arrancar la API en local:** `sim_core.agent_llm` carga `.env`. Si ese archivo tiene la clave del
chat y `DESVIOLAB_PERMITIR_CHAT=1`, cada pregunta en la Sala llama al proveedor real. Para auditar sin
llamadas externas, arranca con `DESVIOLAB_PERMITIR_CHAT=0`. Durante la verificación manual de este
programa se hizo **una** llamada real a Gemini (nivel gratuito) por esa razón: falló en el proveedor
(`motivo_plantilla = error_proveedor`), la Sala respondió con la plantilla y el registro no guardó el texto
(modo mínimo). El cuerpo de la solicitud es idéntico al de la línea base.

## 4. Preguntas para el auditor
1. **Aislamiento (H-01):** ¿puede una sesión leer o alterar las decisiones de otra, o la corrida canónica de
   un `run_id`? (`sim_core/sesiones.py`, `sim_core/api.py`, `tests/test_sesiones_api.py`)
2. **Autoridad del servidor (H-11):** ¿puede un cliente declarar un supervisor, un escalamiento o una acción
   incoherente con su aceptación? (`GestorSimulacionAPI._normalizar_respuesta`)
3. **Límites (H-02, H-12):** ¿hay rutas costosas sin límite? ¿Es correcto confiar en `X-Forwarded-For` solo
   con `DESVIOLAB_CONFIAR_PROXY=1`?
4. **Costo (H-03):** ¿existe algún camino que envíe una solicitud al proveedor sin reserva previa o sin límite
   de salida? (`sim_core/presupuesto.py`, `agent_llm.recomendar_llm`, `scripts/calibrar_agente_llm.py`)
5. **Privacidad (H-04):** ¿llega texto literal, una credencial o el `run_id` a un registro o al proveedor en el
   modo por defecto? (`sim_core/privacidad.py`, `sim_core/asistente.py`)
6. **Fuga temporal (I1, I11, H-10):** ¿el contexto del asistente contiene información posterior al instante
   del ciclo pendiente? (`construir_contexto_sala`, `tests/test_asistente.py`)
7. **Numérica (H-17, H-18):** ¿son aceptables los defectos A y B? ¿Ocultan los recortes algún error fuera de
   la muestra de `tests/test_recortes.py`?
8. **Afirmaciones:** ¿algún documento presenta como validado algo que solo está verificado
   (`VALIDATION_MATRIX.md`)?

## 5. Limitaciones conocidas
- Sin contraste con Vensim ni Simulink (no instalados), sin validación empírica, agente LLM no calibrado
  (7/15) y sin datos de participantes. **El proyecto no está científicamente validado.**
- El flujo de CI `validacion_cientifica.yml` está escrito pero no se ejecutó (no hubo push).
- El E2E de Antigravity no se repitió tras el cambio a sesiones (solicitud 15 del tablero).
- Sesiones solo en memoria (H-20).
