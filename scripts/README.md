# Scripts de DesvioLab

Se ejecutan desde la raíz del repositorio con el entorno activado (`source .venv/bin/activate` en Linux, `.venv\Scripts\activate` en Windows).

| Script | Para qué sirve | Duración | Escribe en |
|---|---|---|---|
| `preparar_linux.sh` | Preparar el proyecto tras clonar en Linux, macOS o WSL ([guía](../docs/GUIA_LINUX.md)) | minutos | `.venv/`, `web/frontend/node_modules/`, `.env` |
| `correr_experimentos.py` | Diseño factorial, estadística, campañas de confianza, sensibilidad y figuras 3–6 | ~25 min | `web/public/data/`, `docs/04_resultados_articulo/` |
| `explorar_frontera.py` | Frontera de desvío Q0 × duración del bloqueo (figura 7) | decenas de minutos | `docs/04_resultados_articulo/` |
| `regenerar_todo.sh` | Los dos anteriores y las sensibilidades, en orden; **hace un commit local por paso** y exige el árbol limpio | más de 1 h | lo mismo |
| `comparar_resultados.py` | Comparar dos juegos de resultados y comprobar que no hay NaN ni infinitos (lo usa la CI) | segundos | `auditoria/final/` o `--salida` |
| `huella_regresion.py` | Comprobar que un cambio de código no altera el simulador (huella SHA-256) | minutos | pantalla o `--salida` |
| `manifiesto_resultados.py` | Huella de cada archivo de datos publicado | segundos | `auditoria/final/manifiesto_resultados.json` |
| `generar_documentos.py` | Entregables en Word (APA 7); el PDF solo en Windows con Word. Requiere `pip install pypandoc_binary python-docx` | minutos | `docs/05_entregables/` |
| `calibrar_agente_llm.py` | Calibrar el agente con un LLM real. Sin `--ejecutar` solo estima el costo; con esa opción **puede generar gastos** | — | `docs/04_resultados_articulo/datos/` |
| `simulink/` | Diagrama de bloques: script de MATLAB sin probar y esquema equivalente en Matplotlib ([detalle](simulink/README.md)) | segundos | `web/public/img/`, `docs/02_modelo_matematico/figuras/` |
| `web/capturas.sh`, `web/capturas_cdp.mjs` | Capturas de las cinco vistas; la segunda mide además el desbordamiento. Necesitan la web en marcha y Chrome, Chromium o Edge | minutos | la carpeta indicada |

Las capturas y la suite E2E (`web/frontend/e2e/s01_s07_sala.mjs`) buscan el navegador en las rutas habituales de Windows y Linux. Si está en otra, se indica con `DESVIOLAB_NAVEGADOR=/ruta/al/navegador`.
