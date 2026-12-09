# Evidencia de la restauración visual, rc.4 (2026-12-09)

Salidas reales de las comprobaciones, ejecutadas en Windows 11 con Python 3.11.9 y Node 22 sobre el código final de rc.4. Las rutas locales se sustituyeron por `<raiz>` y `<usuario-local>`, y se quitaron los códigos de color. Nada más se editó.

| Archivo | Comprobación | Resultado |
|---|---|---|
| `pytest.txt`, `pytest_rc4.xml` | `python -m pytest -rs` | 592 aprobadas, 9 omitidas, 0 fallos y 0 xfail; las mismas omisiones que en rc.3 |
| `huella.txt` | `scripts/huella_regresion.py` (269 casos) | `c3cce6f5…`, idéntica a rc.2 y rc.3 |
| `manifiesto_diff.txt` | `scripts/manifiesto_resultados.py` vuelto a ejecutar | Solo cambia la marca de tiempo: los SHA-256 de los resultados son idénticos y el archivo versionado no se tocó |
| `ruff_check.txt`, `ruff_format.txt` | `ruff check .` y `ruff format --check .` | Limpios, 178 archivos (ver la nota) |
| `typecheck.txt`, `eslint.txt`, `vitest.txt`, `build.txt` | `tsc --noEmit`, ESLint, Vitest y `vite build` | Limpios. Vitest: 69 aprobadas |
| `npm_audit.txt` | `npm audit --omit=dev` | 0 vulnerabilidades |
| `e2e.txt` | `node web/frontend/e2e/s01_s07_sala.mjs` | 23 de 23 flujos, sin solicitudes externas |
| `desbordamiento_restauracion.json` | `scripts/web/capturas_cdp.mjs` (5 vistas × 7 anchos × 2 temas) | 70 combinaciones sin desbordamiento |

Notas:

- **Vitest.** Pasa de 73 a 69 casos porque `styles/tokens.test.ts` deja de comprobar los tokens `--senal` y `--senal-tinta`, que solo existían en el rediseño (2 pares × 2 temas). Los demás pares se comprueban ahora en el peor caso, sobre el degradado y las superficies translúcidas del diseño original.
- **pip-audit.** No se repitió porque `requirements.lock` no cambió desde rc.3 (ver `verificacion_rc3/pip_audit.txt`).
- **`ruff format`.** La etiqueta `v1.0.0-rc.3` contenía un fallo de formato en `tests/test_agente.py`, introducido en su último commit (`c80a125`) después de generar la evidencia de rc.3. Se corrigió en rc.4. Con la etiqueta rc.3, el paso `ruff format --check` de la CI habría fallado.
