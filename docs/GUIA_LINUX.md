# Continuar DesvioLab en un equipo con Linux

Pasos para clonar el proyecto en otro PC y seguir trabajando. Valen también para macOS y WSL. Los comandos de instalación del sistema son para Ubuntu y Debian; en otras distribuciones cambia el gestor de paquetes.

## 1. Requisitos

| Herramienta | Versión | Comprobar |
|---|---|---|
| Git | cualquiera reciente | `git --version` |
| Python con `venv` | 3.11 o posterior (referencia y CI: 3.11) | `python3 --version` |
| Node.js | 22.12 o posterior | `node --version` |
| Chrome, Chromium o Edge | solo para las capturas y el E2E | — |

```bash
sudo apt update
sudo apt install git python3-venv
```

Node.js 22 no está en los repositorios de todas las versiones de Ubuntu y Debian: si `node --version` da una anterior, instálalo desde https://nodejs.org o con un gestor de versiones como nvm.

## 2. Clonar y preparar

```bash
git clone https://github.com/ImSebass/DesvioLab.git
cd DesvioLab
git config user.name "Tu nombre"
git config user.email "tu-correo"
./scripts/preparar_linux.sh
```

El script crea `.venv`, instala las versiones de `requirements.lock` y las dependencias de la web, y copia `.env.example` a `.env` si no existe. Se puede repetir. Con `--sin-web` omite Node.js, y `PYTHON=python3.12 ./scripts/preparar_linux.sh` elige otro intérprete.

Para subir cambios, GitHub pide autenticación: `gh auth login` (GitHub CLI) o una clave SSH.

<details>
<summary>Pasos manuales equivalentes</summary>

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.lock
npm --prefix web/frontend ci
cp .env.example .env
```

</details>

## 3. Lo que no está en GitHub

El repositorio es **público**, así que estos archivos no se versionan. Si los necesitas, cópialos a mano desde el PC anterior con una memoria USB o por una conexión privada; nunca con `git add -f`.

| Archivo | ¿Hace falta? | Qué hacer |
|---|---|---|
| `.env` | Solo para usar un LLM en local | Copiarlo o volver a poner las claves en el `.env` nuevo. Después: `chmod 600 .env` |
| `material/` | Para consultar la propuesta, las guías y el póster | Copiar la carpeta. **La propuesta tiene datos personales de los autores** |
| `docs/05_entregables/*.docx`, `*.pdf` | Para tener los entregables a mano | Copiarlos, o regenerar los `.docx` con `scripts/generar_documentos.py` |
| `logs/` | Solo si se quiere conservar el registro del agente y de la Sala | Copiar la carpeta |
| `.venv/`, `web/frontend/node_modules/`, `web/frontend/dist/`, cachés | No | **No copiarlos**: los de Windows no sirven en Linux |

## 4. Comprobar que todo funciona

```bash
source .venv/bin/activate
python -m pytest -q -m "not slow"
ruff check . && ruff format --check .
npm --prefix web run typecheck
npm --prefix web run lint
npm --prefix web test
npm --prefix web run build
```

Levantar el sitio, en dos terminales:

```bash
uvicorn sim_core.api:app --reload --port 8000     # terminal 1
npm --prefix web run dev                          # terminal 2: http://127.0.0.1:5173
```

## 5. Trabajo diario

```bash
git switch main && git pull --ff-only             # empezar siempre desde lo último
git switch -c mi-tarea                            # una rama por tarea
# … cambios y comprobaciones de la sección 4 …
git add -A && git commit -m "ID: descripción en imperativo"
git push -u origin mi-tarea                       # y abrir un pull request hacia main
```

Todo lo que entra en `main` vuelve a publicar el sitio web si la CI pasa. Si se usan los dos equipos, hay que hacer `git push` al terminar en uno y `git pull` al empezar en el otro. En el PC con Windows, el repositorio está dentro de OneDrive: no conviene abrir en Linux esa misma carpeta sincronizada, sino un clon propio.

## 6. Diferencias con Windows

| En Windows | En Linux |
|---|---|
| `.venv\Scripts\activate` | `source .venv/bin/activate` |
| `$env:VARIABLE = "1"` | `export VARIABLE=1` |
| `python` | `python3` antes de activar el entorno; `python` después |
| `generar_documentos.py` crea Word y PDF | Solo `.docx`. El PDF usa Microsoft Word: ábrelo en LibreOffice y expórtalo, o genéralo en Windows |

Los archivos usan UTF-8 y finales de línea LF (`.gitattributes`), y Linux distingue mayúsculas de minúsculas en los nombres.

## 7. Problemas frecuentes

| Síntoma | Solución |
|---|---|
| `ensurepip is not available` o falla la creación de `.venv` | `sudo apt install python3-venv` (o `python3.12-venv`, según la versión) |
| `.venv no es de este sistema` | Se copió desde Windows: `rm -rf .venv` y repetir el script |
| `Permission denied` al ejecutar un script | `bash scripts/preparar_linux.sh` |
| `Address already in use` en el puerto 8000 o 5173 | Cerrar el otro proceso: `ss -ltnp \| grep 8000` muestra cuál es |
| Las capturas o el E2E no encuentran el navegador | `export DESVIOLAB_NAVEGADOR=/ruta/al/navegador` |
| El asistente responde «Modo sin IA» aunque haya clave en `.env` | Los permisos no se leen de `.env`: `export DESVIOLAB_PERMITIR_CHAT=1` en la terminal de la API |
