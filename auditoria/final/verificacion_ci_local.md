# Verificación local de la CI (sin push)

**Fecha:** 2026-12-08. **Rama:** `chore/desviolab-v1-consolidacion`.

**GitHub Actions no se ejecutó en remoto** porque no hubo push. Esa comprobación sigue pendiente. Todo lo que sigue se ejecutó en local, en Windows 11.

## Diferencias con el entorno de la CI

| | Local | CI |
|---|---|---|
| Sistema | Windows 11 | Ubuntu |
| Python | 3.11.9 | 3.11 |
| Node | 24.x | 22.12 |

No se pudo ejecutar `actionlint`: no hay un binario instalable sin permisos de administrador.

## 1. Análisis estático de los workflows

- **Sintaxis.** Los tres YAML cargan con `yaml.safe_load`:
  - `ci.yml`: jobs `python` y `web`;
  - `pages.yml`: jobs `construir` y `publicar`;
  - `validacion_cientifica.yml`: jobs `numerica` y `dependencias`.
- **Permisos.** Todos tienen `contents: read`. `pages.yml` añade `pages: write` e `id-token: write`, que el despliegue necesita.
- **Rutas.** Las rutas citadas existen: `requirements.lock`, `web/frontend/package-lock.json` y `scripts/manifiesto_resultados.py`. Este último escribe `auditoria/final/manifiesto_resultados.json`, el `path` que sube el artefacto.
- **Versiones.**
  - Python 3.11 coincide con `requires-python >=3.11`.
  - Node 22.12 coincide con `engines.node >=22.12`.
  - No se comprobó si las acciones (`checkout@v4`, `setup-python@v5`, etc.) son las últimas versiones, porque no hay red hacia GitHub.
- **Construcción para Pages.** `npm run build -- --base=/DesvioLab/` genera referencias a `/DesvioLab/assets/…`, y `cp dist/index.html dist/404.html` funciona. En Git Bash hace falta `MSYS_NO_PATHCONV=1`; en Linux no.

## 2. Defectos corregidos

### 2.1 Auditoría de dependencias de `validacion_cientifica.yml` (commit `c648e08`)

**Problema.** El paso `pip-audit` auditaba el entorno completo del runner. Fallaba por dos motivos ajenos a las dependencias del proyecto:

- 21 vulnerabilidades en `pip 24.0` y `setuptools 65.5.0`, que son herramientas del runner y no se instalan con DesvioLab;
- el propio paquete `desviolab`, que no está en PyPI.

**Corrección.** El paso actualiza `pip` y audita todos los pines del lock, salvo la línea `-e .[…]`:

```yaml
python -m pip install --upgrade pip
pip install pip-audit
grep -v '^-e' requirements.lock > requisitos_auditoria.txt
pip-audit -r requisitos_auditoria.txt --no-deps --disable-pip --progress-spinner off
```

**Qué cubre.** No se excluye ninguna dependencia real: cada uno de los 50 paquetes fijados se audita, y una vulnerabilidad conocida en cualquiera de ellos hace fallar el paso.

**Resultado local:** «No known vulnerabilities found», código de salida 0.

### 2.2 Marcador `slow`

`ci.yml` ejecuta `pytest -m "not slow"`, pero el marcador no estaba registrado. Ahora se declara en `pyproject.toml`. Ninguna prueba lo usa todavía, así que el filtro selecciona todas las pruebas.

## 3. Comprobaciones equivalentes a `ci.yml`, ejecutadas en local

| Paso | Comando | Resultado |
|---|---|---|
| Lint de Python | `ruff check .` | sin errores |
| Formato | `ruff format --check .` | 158 archivos ya formateados |
| Pruebas | `python -m pytest -q` | **556: 547 aprobadas, 9 omitidas, 0 fallos** al cierre (`verificacion_final/pytest_cierre_rc2.xml`; antes de las correcciones de la auditoría interna, 551: 542, `pytest_tras_regeneracion.xml`) |
| Tipos | `npm --prefix web run typecheck` | sin errores |
| ESLint | `npm --prefix web run lint` | sin avisos (`--max-warnings 0`) |
| Vitest | `npm --prefix web test` | 71 aprobadas en 4 archivos |
| Construcción | `npm --prefix web run build` | correcta (`verificacion_final/build.txt`) |
| npm audit (producción) | `npm audit --omit=dev --audit-level=high` | 0 vulnerabilidades |

Las 9 omisiones son:

- 8 réplicas de la malla de convergencia, que solo se ejecutan con `DESVIOLAB_CONVERGENCIA_COMPLETA=1`;
- el contraste con Vensim, que espera el CSV de referencia.

La malla completa (123 aprobadas, 0 omitidas, 0 xfail) está en `docs/02_modelo_matematico/evidencia_dl09/malla_completa.txt`.

## 4. Deuda conocida, no corregida

`npm audit` completo encuentra 5 vulnerabilidades (1 baja, 1 moderada y 3 críticas) en dependencias **de desarrollo**: `vitest` y `@vitest/mocker`, `tinypool`, `cross-spawn` y `minimatch`.

- No llegan al sitio publicado.
- `npm audit fix --force` instalaría `vitest@3.2.7`, fuera del rango declarado, así que no se aplicó.

## 5. Pendiente

- Ejecutar los tres workflows en GitHub. Requiere un push, que el propietario no ha autorizado.
- Confirmar que Ubuntu con Node 22.12 da los mismos resultados que Windows con Node 24.
- Verificar que `uvloop` se instala en Linux: solo se instala fuera de Windows y aquí no se pudo probar.
