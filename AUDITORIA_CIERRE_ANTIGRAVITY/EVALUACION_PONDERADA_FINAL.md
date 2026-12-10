# Evaluación Ponderada Final (Autoevaluación Interna de Cierre) — DesvíoLab

> [!IMPORTANT]
> Esta tabla corresponde a la **autoevaluación interna de cierre de Antigravity** tras completar `AG-DEV-01..04` y `AG-AUD-INT` (`decbfeb`). **No constituye una auditoría externa independiente**: el dictamen técnico externo oficial corresponde exclusivamente a **Claude Code** (`AUDITORIA_EXTERNA_CLAUDE.md`), y la evaluación científica/metodológica complementaria corresponde a **Gemini** (`ADR-08`).

**Comparación de referencia:** Auditoría inicial sobre `da06e4a` (`EVALUACION_PONDERADA.md` original: **`7.52 / 10`**, dictamen `REQUIERE CORRECCIONES`) frente a la versión candidata `v1.0.0-ag1` (`decbfeb`).

---

## 1. Tabla Comparativa Ponderada (Escala 0–10)

| Dimensión | Peso | En `da06e4a` | Candidato `v1.0.0-ag1` | Aporte | Justificación estricta basada en evidencia medida y riesgos residuales |
|---|---:|---:|---:|---:|---|
| **Modelo matemático y estabilidad numérica** | 20 % | 8.8 | **9.5** | 1.90 | Mantiene modelo base bit a bit (`366bfa29...` en 375 casos; `0` NaN/inf en 214 archivos); resuelve `AG-H013` (`tau_termico_h > 0` converge `< 1e-4 h`), `AG-H017` (`Q < Q_min,D` estricto) y `AG-H010` (`_CANDADO_RECORTES`). Penaliza `-0.5`: `sensibilidad_extensiones.csv` histórico conserva `max_delta = 0.000500 pp` (`delta_inercia_termica.txt`) y contraste externo Vensim/MATLAB bloqueado (`B-01`). |
| **Ciberseguridad y privacidad** | 20 % | 6.0 | **9.0** | 1.80 | Resuelve `AG-H001` (barrera LLM y `.env` diferido), `AG-H002` (rechazo tokens `< 0`), `AG-H003` (batch fuera de `RLock`), `AG-H007` (idempotencia `declaradas`), `AG-H010` (LRU `OrderedDict` + locks logs), `AG-H011` (`redactar()` ampliado y purga `PID+uuid4`), y cablea `DESVIOLAB_MAX_SIMULACIONES`. Penaliza `-1.0`: `AG-H008`/`AG-H009` mitigados localmente (`WS=247.92 MB`, `PrivateBytes=919.95 MB` bajo estrés Windows), sin verificación en vivo en Render/Cloudflare (`B-08`) y disco efímero (`B-06`). |
| **Arquitectura y calidad del código** | 15 % | 7.8 | **9.2** | 1.38 | Sin ciclos, contrato `1.8.0` sincronizado, `ruff check/format` limpio (`186` archivos), empaquetado `1.0.0` y script portable `regenerar_todo.sh` (`AG-H019`). Penaliza `-0.8`: `PrivateBytes` alto en Windows bajo carga extrema y `identidad.py` con cobertura `56 %` (ramas de saneamiento por mapa externo). |
| **Pruebas y reproducibilidad** | 15 % | 8.2 | **9.4** | 1.41 | **`686 passed, 9 skipped`** (`94 %` cobertura, `api.py` `97 %`), **`51/51`** convergencia ampliada, **`14/14`** pruebas independientes en verde, **`71/71`** Vitest, **`25/25`** E2E, `AG-H014` endurecido en sus 6 frentes y `AG-H020` resuelto. Penaliza `-0.6`: `pip_audit` no re-ejecutado en `.venv` (aunque `requirements.lock` no cambió) y 1 skip Vensim (`B-01`). |
| **Inteligencia artificial y HITL** | 10 % | 6.2 | **9.2** | 0.92 | Resuelve `AG-H004` (`aceptada=True` y UI sin «Rechazar» en `<10 km`), `AG-H006` (cierre de fuga futura en campana, `_eventos_visibles` y `<Reporte>` incluso tras `401` en `S-11b`) y `AG-H012` (resincronización ciclo `k`). Penaliza `-0.8`: calibración real `T-49` histórica no superada (`7/15, κ=0`, bloque `T-52`/`B-03`) y sin sesiones piloto reales (`B-04`). |
| **Frontend y experiencia de usuario** | 10 % | 8.3 | **9.3** | 0.93 | Diseño original `DL-16R` **100 % preservado** (`32/35` blobs idénticos, estilos/fuentes intactos), `70/70` combinaciones sin desbordamiento (`320..1920 px`), `AG-H005` (`401` retry en `simular()`), `AG-H018` (`0 px²` en ciudades, `encodeURIComponent`), `S-19` (`0` externas). Penaliza `-0.7`: roce menor del distintivo vial con botón `.mapa-zoom` (`+`) en `390 px` (`seguimiento_390_claro.png`) y falta de lector de pantalla real NVDA/JAWS. |
| **Documentación y trazabilidad** | 5 % | 7.2 | **9.5** | 0.48 | Eliminados los desfases post-`DL-19` (`AG-H022`), actualizados `AGENTS.md`, `CLAUDE.md`, `.env.example`, `docs/gestion/*.md`, `ADR-07`/`ADR-08`, matriz de cierre y trazabilidad por manifiesto SHA-256 (`AG-AUD-INT`). Penaliza `-0.5`: archivos históricos de `auditoria/final/` mantenidos en su estado original `rc.4`. |
| **Infraestructura y CI/CD** | 5 % | 7.0 | **9.0** | 0.45 | `ci.yml` incorpora `comparar_resultados.py` y `build --base=/DesvioLab/`, `pages.yml` encadenado por `workflow_run` (`AG-H015`), y `npm audit` = `0` vulnerabilidades (`vitest ^5.1.2`, `AG-H016`). Penaliza `-1.0`: Workflows Actions y despliegue Render/Pages pendientes de ejecución remota (`B-06`/`B-08`). |
| **TOTAL PONDERADO** | **100 %** | **7.52** | **9.27 / 10.0** *(autoevaluación interna)* | **9.27** | Pendiente de dictamen externo independiente de Claude Code y Gemini. |

---

## 2. Estado de Madurez

- **Madurez técnica en entorno local:** **ALTA (Candidato de entrega local `v1.0.0-ag1`, listo para auditoría técnica externa de Claude Code).** Todos los hallazgos altos ejecutables (`AG-H001..AG-H006`) y los hallazgos medios/bajos de código, pruebas y documentación (`AG-H007..AG-H022`) fueron corregidos o mitigados con evidencia ejecutable y sin regresar sobre el diseño visual `DL-16R`.
- **Madurez científica / producción remota:** **NO VALIDADO EMPÍRICAMENTE NI VERIFICADO EN NUBE EN VIVO** hasta levantar los bloqueos externos `B-01..B-08` (`DEPENDENCIAS_EXTERNAS.md`).
