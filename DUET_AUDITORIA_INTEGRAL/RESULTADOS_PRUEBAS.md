# Resultados de las pruebas

## 1. Línea base (`e2341f7`, antes de los cambios)

| Verificación | Resultado |
|---|---|
| ruff | sin errores |
| pytest | ≈ 695 aprobadas, 9 omitidas |
| Huella base / ampliada | `f086e2bf…cd873a7` (269) / `366bfa29…3c1e26` (375) |
| Vitest | 71/71 |
| `npm audit` / `pip-audit` | 0 / 0 |
| Congelamiento DL-16R | diff vacío |

## 2. Rama final (HEAD tras `CL-AUD-09`, 2026-12-12)

| Verificación | Resultado |
|---|---|
| `ruff check .` | `All checks passed!` |
| `ruff format --check .` | `200 files already formatted` |
| `pytest` (JUnit) | 779 pruebas: 770 aprobadas, 9 omitidas, 0 fallos, 0 errores |
| `huella_regresion.py` | `f086e2bf9445af06213919e665d88d4abfffc125c57d04201e71b752cbd873a7`, 269 casos (idéntica) |
| `huella_regresion.py --ampliada` | `366bfa29cd2fa18d55f1b6d5b83ff55c50a4195d86eba2f4f482e0510b3c1e26`, 375 casos (idéntica) |
| Frontend `typecheck` y `lint` | sin errores |
| Vitest | 86/86 (5 archivos) |
| `build --base=/DesvioLab/` | correcto |
| `npm audit` | 0 vulnerabilidades |
| `git diff da06e4a..HEAD -- web/frontend/src/styles web/frontend/src/assets/fuentes web/frontend/index.html` | vacío |

No se debilitó ninguna prueba. Un único ajuste: la respuesta por defecto del cliente falso de `tests/test_asistente.py` decía «0,80» para una calidad de 0,807 (truncada). El validador nuevo exige el redondeo y la rechazaba; se cambió por un texto sin cifra que sigue citando un campo, porque esas pruebas comprueban cupos y caché, no cifras.

## 3. Revisión independiente

Una sesión de Claude que no hizo los cambios revisó `e2341f7..HEAD` sin modificar el repositorio. Veredicto: aprobable con correcciones, sin bloqueantes. Encontró 2 defectos medios (validador permisivo, plantillas mal enrutadas) y 5 bajos (detección de «según», redacción de «clave:», delimitador anidado, reinicio de la reproducción, chip engañoso), más la documentación desactualizada. Todos se corrigieron en `CL-AUD-09` con pruebas nuevas (`tests/test_revision_independiente.py`, 19 pruebas; `dominio.test.ts`). La revisión reprodujo las mismas cifras de pytest y las huellas.

## 4. No ejecutado

- Suite E2E del repositorio (`web/frontend/e2e/s01_s07_sala.mjs`): requiere Chrome y rutas de Windows; el entorno no tiene Chromium.
- Pruebas contra el LLM real a gran escala: no se hicieron para no gastar el cupo gratuito de producción.
- Pruebas de carga: excluidas por la regla R11.
