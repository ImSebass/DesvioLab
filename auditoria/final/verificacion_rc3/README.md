# Evidencia de la validación completa de rc.3 (2026-12-09)

Salidas reales de las comprobaciones, ejecutadas en Windows 11 con Python 3.11.9 y Node 22 sobre el código final de rc.3. Las rutas locales se sustituyeron por `<raiz>` y `<usuario-local>`, y se quitaron los códigos de color de la consola. Nada más se editó.

| Archivo | Comprobación | Resultado |
|---|---|---|
| `pytest.txt`, `pytest_cierre_rc3.xml` | `python -m pytest -rs` (JUnit) | 592 aprobadas, 9 omitidas, 0 fallos, 0 xfail. Las omitidas son 8 casos de la malla completa, que solo corren con `DESVIOLAB_CONVERGENCIA_COMPLETA=1`, y el contraste con Vensim, que no tiene CSV de referencia |
| `malla_completa.txt` | Malla completa de convergencia: `test_convergencia_ampliada`, `test_referencia_independiente` y `test_convergence`, con `DESVIOLAB_CONVERGENCIA_COMPLETA=1` | 123 aprobadas, sin omisiones |
| `huella.txt`, `huella_ampliada.txt` | `scripts/huella_regresion.py` (269 casos) y `--ampliada` (375 casos) | `c3cce6f5…` y `366bfa29…`, idénticas a rc.2 |
| `comparar.txt` | `scripts/comparar_resultados.py` (celda a celda frente a T-58) | La misma comparación publicada en rc.2. Los resultados no se regeneraron en rc.3 |
| `manifiesto_diff.txt` | `scripts/manifiesto_resultados.py` vuelto a ejecutar | Solo cambia la marca de tiempo. Los 245 SHA-256 son idénticos, así que el archivo versionado se dejó como estaba |
| `nan_inf.txt` | Búsqueda de NaN e inf en los JSON y CSV publicados | 275 archivos, 0 con NaN o inf |
| `ruff_check.txt`, `ruff_format.txt` | `ruff check .`, `ruff format --check .` | Limpios |
| `typecheck.txt`, `eslint.txt`, `vitest.txt`, `build.txt` | `tsc --noEmit`, ESLint, Vitest, `vite build` | Limpios. Vitest: 73 aprobadas |
| `e2e.txt` | `node web/frontend/e2e/s01_s07_sala.mjs` | 23 de 23 flujos. Detalle en `web/frontend/e2e/reportes/2026-12-09_rc3_E2E.md` |
| `pip_audit.txt` | `pip-audit` sobre el lock (sin `-e`, `colorama` ni `uvloop`) | Sin vulnerabilidades conocidas |
| `npm_audit.txt` | `npm audit --omit=dev` | 0 vulnerabilidades |
| `privacidad.txt` | Revisión de privacidad de ramas, etiquetas y archivos (detalle abajo) | Solo aparecen claves ficticias de las pruebas. El correo solo está en los metadatos de autor de git |

La revisión de privacidad cubrió:

- archivos sensibles versionados;
- patrones de claves en todas las ramas y etiquetas, y en el historial completo (`git log --all -p`);
- rutas con el nombre de usuario;
- el correo personal en el contenido.

La auditoría (`pip-audit`, `npm audit`) consultó las bases públicas de vulnerabilidades. Las pruebas y el E2E no hicieron llamadas externas: `tests/conftest.py` bloquea la red, y el E2E bloquea en el navegador todo host que no sea local.

Las pruebas y el E2E se repitieron después de corregir los hallazgos de la auditoría interna de rc.3 (`3d58dc5`). La malla completa se ejecutó antes de esas correcciones, que no tocan el núcleo numérico. Las huellas, calculadas después, lo confirman.
