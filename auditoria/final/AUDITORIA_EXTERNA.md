# Paquete para la auditoría externa: DesvioLab v1.0.0-rc.2

Preparado el 2026-12-08 para un auditor externo, por ejemplo Gemini u otra persona revisora. Contiene el material y las instrucciones; no incluye conclusiones de esa auditoría. No contiene credenciales, datos personales ni rutas locales.

## 1. Alcance

- **Qué se audita:** el diff `baseline/pre-consolidacion-5b66e52..v1.0.0-rc.2` de la rama local `chore/desviolab-v1-consolidacion`. Cubre:
  - seguridad de la API y de la Sala;
  - presupuesto y privacidad de los LLM;
  - bloqueo de salidas externas;
  - correcciones numéricas A y B;
  - regeneración de los resultados;
  - refactorización;
  - rediseño web;
  - E2E, CI y documentación.
- **Fuente de verdad:** `CLAUDE.md`, que fija ecuaciones, parámetros y reglas. Ante una contradicción, gana ese archivo.
- **Lo que no se afirma:** el proyecto está verificado, pero **no está científicamente validado** (§5).

## 2. Material

| Archivo | Contenido |
|---|---|
| `INFORME_CONSOLIDACION.md` | Informe del programa: actividades, arquitectura, seguridad, ciencia, IA, interfaz, pruebas y git |
| `docs/gestion/TASK_QUEUE.md` | Estado y evidencia de DL-01 a DL-18 y de H-01 a H-26 |
| `resultados_dl09.md`, `comparacion_t58_dl09*.md` y `.json` | Verificación de los resultados regenerados y comparación celda a celda con T-58 |
| `manifiesto_resultados.json` | SHA-256 de 245 archivos publicados, commit de generación y de confirmación, y núcleo cambiado desde entonces |
| `auditoria_interna.md`, `resoluciones_auditoria_interna.md` | Auditoría interna independiente (16 hallazgos y 3 sospechas) y qué se hizo con cada uno |
| `verificacion_ci_local.md` | Equivalente local de la CI (GitHub Actions no se ejecutó) |
| `verificacion_final/` | Salidas de pytest (también en JUnit), ruff, Vitest, ESLint, build y npm audit |
| `linea_base/` | Salidas antes del programa (407 + 1 omitida) |
| `DEPENDENCIAS_EXTERNAS.md` | Qué depende de herramientas, personas, dinero o decisiones externas |
| `saneamiento_historial.md` | Reescritura autorizada del historial local para retirar rutas con el usuario |
| `web/frontend/e2e/reportes/2026-12-08_dl_final_E2E.md` | E2E final: 21 flujos con la web y la API reales (20 pasan) |
| `web/frontend/e2e/reportes/capturas_rediseno/despues/` | Capturas del rediseño: 5 vistas, 7 anchos, 2 temas |
| `docs/02_modelo_matematico/verificacion_numerica.md` | Convergencia, referencia con `solve_ivp`, y los defectos A y B con su corrección |
| `docs/gestion/MODEL_MATRIX.md`, `VALIDATION_MATRIX.md`, `BLOCKERS.md`, `DECISIONS.md` | Trazabilidad, verificación frente a validación, bloqueos y ADR |
| `docs/04_resultados_articulo/informe_final.md` §4.11, `articulo_borrador.md` v0.9 | Resultados y su lectura |

## 3. Cómo reproducir

Ejecutar en PowerShell, en Windows o Linux, con Python 3.11 y Node ≥ 22.12:

```powershell
pip install -r requirements.lock
python -m pytest                                    # 556: 547 aprobadas, 9 omitidas
$env:DESVIOLAB_CONVERGENCIA_COMPLETA = "1"; python -m pytest tests/test_convergencia_ampliada.py tests/test_referencia_independiente.py tests/test_convergence.py
ruff check . ; ruff format --check .
python scripts/huella_regresion.py                  # c3cce6f5… (269 casos)
python scripts/huella_regresion.py --ampliada       # 366bfa29… (375 casos)
python scripts/comparar_resultados.py               # comparación con T-58
python scripts/manifiesto_resultados.py
npm --prefix web/frontend ci
npm --prefix web test ; npm --prefix web run lint ; npm --prefix web run build
node web/frontend/e2e/s01_s07_sala.mjs              # E2E; levanta su propio servidor y la API en 8011–8016
```

Las pruebas y el E2E no llaman a ningún proveedor externo:

- `tests/conftest.py` fija `DESVIOLAB_ENTORNO=pruebas`, que bloquea la salida antes de abrir la conexión.
- `.env` no puede conceder permisos (`sim_core/entorno.py`).
- El E2E bloquea en el navegador toda solicitud que no vaya a 127.0.0.1.

## 4. Preguntas para el auditor

1. **Correcciones numéricas A y B.** ¿Son correctas frente a las ecuaciones (8)–(10) y §3.8? ¿Queda otra discontinuidad mal tratada? Ver `sim_core/integrator.py`, `metrics.calcular_ir_trapecio` y `verificacion_numerica.md` §3bis.
2. **Resultados.** ¿Coinciden las afirmaciones del informe §4.11 y de `CLAUDE.md` §10 con los CSV? ¿Se modificó algún parámetro o resultado para favorecer las hipótesis? Ver `comparacion_t58_dl09.md`.
3. **Refactorización.** ¿Cubren las dos muestras del oráculo, de 269 y 375 casos, las rutas cambiadas en la refactorización?
4. **Aislamiento y autoridad del servidor (H-01, H-11).** ¿Puede una sesión alterar a otra o a la corrida canónica? ¿Puede el navegador evitar un escalamiento (AI-06, riesgo residual)?
5. **Límites (H-12, AI-01, AI-02).** ¿Queda alguna ruta costosa sin límite? ¿Es seguro `X-Forwarded-For` detrás de Render (AS-01)?
6. **Costo y salidas externas (H-03, bloque C).** ¿Hay algún camino que llegue a un proveedor sin permiso del entorno real, sin reserva previa o sin límite de salida?
7. **Privacidad (H-04, AI-07, AI-08).** ¿Llega texto literal, una credencial o un identificador directo a un registro o al proveedor en el modo por defecto?
8. **Fuga temporal (H-10).** ¿Contiene el contexto del asistente información posterior al ciclo pendiente?
9. **Web.** Accesibilidad, desbordamiento y Google Fonts (S-19, abierto).
10. **Afirmaciones.** ¿Algún documento presenta como validado algo que solo está verificado?

## 5. Limitaciones conocidas

- **Validación pendiente:** sin contraste con Vensim ni Simulink (no instalados), sin validación empírica, agente LLM no calibrado (7/15, κ = 0), sin participantes y sin PRISMA humano. **El proyecto no está científicamente validado.** Ver `DEPENDENCIAS_EXTERNAS.md`.
- **CI:** GitHub Actions no se ha ejecutado, porque no hubo push.
- **Riesgos residuales:** sesiones en memoria (H-20), tope diario por proceso (AI-09), instante de la decisión propuesto por el navegador (AI-06) y Google Fonts (S-19).
