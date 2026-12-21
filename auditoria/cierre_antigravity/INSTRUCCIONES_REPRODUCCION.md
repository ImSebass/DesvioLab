# Instrucciones de Reproducción Integral — DesvíoLab (`v1.0.0-ag1`)

Estas instrucciones permiten reproducir íntegramente las compilaciones, pruebas unitarias, malla numérica, pruebas independientes, huellas criptográficas, regresión visual `DL-16R` y suite E2E desde cero sobre Windows (PowerShell) o Linux (Bash), sin conexión externa de LLM y sin leer `.env`.

## 1. Requisitos previos

- **Python 3.11.x** (verificado con Python `3.11.9`).
- **Node.js >= 22.12** y **npm** (verificado con Node `v24.x`).
- **Google Chrome / Chromium** para las pruebas E2E y capturas CDP.
- **Git** (sin realizar `push` ni `merge` sobre `main`).

## 2. Instalación limpia desde cero

### PowerShell (Windows)
```powershell
python -m venv .venv
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.lock
.venv\Scripts\python -m pip install -e ".[api,llm,dev]"
npm --prefix web/frontend ci
```

### Bash (Linux / macOS)
```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.lock
.venv/bin/python -m pip install -e ".[api,llm,dev]"
npm --prefix web/frontend ci
```

## 3. Verificaciones de calidad, estilo y pruebas Python

```powershell
# Lint y formato Python
.venv\Scripts\ruff check .
.venv\Scripts\ruff format --check .

# Suite oficial completa con cobertura (DESVIOLAB_ENTORNO=pruebas lo fija conftest.py)
# Esperado: 686 passed, 9 skipped (8 pesadas sin COMPELTA=1 + 1 Vensim B-01), ~94 % cobertura
.venv\Scripts\python -m pytest --cov=sim_core --cov-report=term-missing

# Malla ampliada completa de convergencia (51 passed)
$env:DESVIOLAB_CONVERGENCIA_COMPLETA = "1"
.venv\Scripts\python -m pytest tests/test_convergencia_ampliada.py -v
Remove-Item Env:\DESVIOLAB_CONVERGENCIA_COMPLETA

# Pruebas independientes adaptadas (14 passed)
.venv\Scripts\python -m pytest AUDITORIA_CIERRE_ANTIGRAVITY/pruebas_independientes/ -v
```

## 4. Verificación matemática, huellas e integridad de datos

```powershell
# Huella ampliada sin inercia térmica (375 casos -> debe coincidir con da06e4a: 366bfa29cd2fa18d55f1b6d5b83ff55c50a4195d86eba2f4f482e0510b3c1e26)
.venv\Scripts\python scripts/huella_regresion.py --ampliada

# Huella base (269 casos -> f086e2bf9445af06213919e665d88d4abfffc125c57d04201e71b752cbd873a7; 261/269 idénticos a da06e4a)
.venv\Scripts\python scripts/huella_regresion.py

# Comparación de integridad NaN/inf y frente a línea base T-58 (214 archivos, 0 NaN)
.venv\Scripts\python scripts/comparar_resultados.py --salida AUDITORIA_CIERRE_ANTIGRAVITY/evidencias/comparacion_repro
```

## 5. Verificación Frontend, Seguridad de Paquetes, E2E y Regresión Visual `DL-16R`

```powershell
npm --prefix web run typecheck
npm --prefix web run lint
npm --prefix web test                      # Vitest v5.1.2: 4 archivos, 71 pruebas
npm --prefix web run build -- --base=/DesvioLab/
npm --prefix web run build
npm --prefix web/frontend audit --json     # 0 vulnerabilidades totales

# Suite E2E completa (25 flujos en Chromium headless contra Uvicorn aislado en 127.0.0.1)
# Definir DESVIOLAB_E2E_OUT para no sobrescribir las capturas históricas en web/frontend/e2e/reportes/
$env:DESVIOLAB_E2E_OUT = "AUDITORIA_CIERRE_ANTIGRAVITY/evidencias/e2e_repro"
node web/frontend/e2e/s01_s07_sala.mjs
Remove-Item Env:\DESVIOLAB_E2E_OUT
```

## 6. Comprobación de preservación visual frente a `da06e4a` (`baseline/visual-dl16r-da06e4a`)

```powershell
# Verifica que estilos, fuentes locales OFL 1.1 e index.html no cambiaron frente a da06e4a
git diff da06e4a..HEAD -- web/frontend/src/styles web/frontend/src/assets/fuentes web/frontend/index.html web/frontend/e2e/reportes/capturas_dl_final docs/04_resultados_articulo
# Salida esperada: vacía (0 cambios)
```
