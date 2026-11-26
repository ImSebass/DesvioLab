# Evidencia: resultados con `Q0 ~ U(0,95; 1,00)` y rechazo `"contraria"` (T-36, commit `fde365e`)

Estos son los resultados que fueron el caso principal de DesvioLab desde la regeneración de T-36 (2026-11-25) hasta T-46 (2026-11-26). **Se conservan como evidencia y no se borran.** Ya no son el caso principal; los vigentes están en `docs/04_resultados_articulo/datos/` y `figuras/`.

## Qué contiene

| Carpeta | Contenido |
|---|---|
| `datos/` | Los mismos archivos que describe `docs/04_resultados_articulo/README.md`: factorial (`factorial_celdas.csv`), Friedman y Wilcoxon-Holm (`pruebas_friedman_wilcoxon.csv`), modelo lineal mixto, campañas de confianza, sensibilidad OAT, E3 con confianza fija, las dos semánticas del rechazo, la exploración Q0 × duración (`frontera_q0_duracion.csv`), la calibración con el cliente determinista y `metadatos.json` |
| `figuras/` | `fig3` a `fig7`, tal como se citaban en el informe final y el artículo hasta la versión v0.6 |

Los datos de la web de esa versión (`web/public/data/`) no se copiaron aquí: están en el historial de git, en el commit `32f20cf` (`T-36: regenerar todos los datos`).

## Supuestos con que se generaron

Los de `CLAUDE.md` en el commit `fde365e`. Difieren del caso principal actual en dos supuestos:

| Supuesto | En esta evidencia | Caso principal desde T-46 |
|---|---|---|
| Calidad inicial `Q0` (Monte Carlo) | U(0,95; 1,00) | U(0,80; 0,90) |
| `Q0` en modo nominal | 1,0 | 0,85 |
| Semántica del rechazo del operador en E3 | `"contraria"` (rechazar ejecuta la acción opuesta) | `"statu_quo"` (rechazar mantiene el destino) |

Todo lo demás es igual: 30 réplicas con semilla `42 + r`, números aleatorios comunes, la incertidumbre cinética de t34b, `usar_llm=false` y el contrato 1.4.0. Según `metadatos.json`, se generaron desde un árbol de git limpio en `fde365e`, con Python 3.11.9 en Windows. La exploración `frontera_q0_duracion.csv` fija Q0 de forma explícita en cada celda, así que no depende del rango de Q0.

## Por qué dejaron de ser el caso principal

- **El rango U(0,95; 1,00) no tenía justificación documentada.** La propuesta aprobada no fija el rango de Q0. El documento de ajustes metodológicos del equipo (16-nov-2026, anterior a DesvioLab) fijó U(80 %; 90 %): el lote sale tras 1–2 días de cosecha y acopio.
- **Con ese rango, el diseño de la propuesta no tiene un dilema de desvío.** En `datos/factorial_celdas.csv`:
  - el desperdicio medio es 0 en las 60 celdas;
  - en D0, D1, D2 y D4 las tres estrategias dan el mismo valor recuperado en los 4 productos;
  - solo D3 diferencia a las estrategias, y ahí E1 nunca pierde el lote.
- **La frontera de decisión está más abajo.** La exploración (`datos/frontera_q0_duracion.csv`) la sitúa entre Q0 = 0,80 y 0,90, que es justamente el rango del documento de ajustes.
- **Semántica del rechazo:** el documento de ajustes dice que «si rechaza, la recomendación se repite en t_{j+1}», lo que supone que el lote conserva su destino (`"statu_quo"`). `"contraria"` pasa a ser un análisis de sensibilidad.

Este cambio **no es ajustar una constante para que una gráfica se vea mejor** (`CLAUDE.md` §9.2 regla 3): adopta un supuesto definido y justificado antes de tener resultados (`CLAUDE.md` §5 y §11).

## Cómo reproducirlos

**A. Con el código de entonces (byte a byte):**

```bash
git worktree add --detach ../desviolab-fde365e fde365e
cd ../desviolab-fde365e
python scripts/correr_experimentos.py     # datos/ y figuras/ salvo la frontera
python scripts/explorar_frontera.py       # datos/frontera_q0_duracion.csv y figuras/fig7
```

Hace falta el mismo entorno (`requirements.lock`). La fecha, el tiempo de ejecución y `git_arbol_limpio` de `metadatos.json` cambian en cada corrida.

**B. Con el código actual:** el escenario de sensibilidad «lote recién cosechado» con la semántica de rechazo de entonces reproduce el mismo diseño:

```bash
python scripts/correr_experimentos.py --q0-recien-cosechado --rechazo contraria
```

Escribe en `docs/04_resultados_articulo/sensibilidad/q0_095_100_rechazo_contraria/`. En T-46 se comprobó que su `factorial_celdas.csv` y `pruebas_friedman_wilcoxon.csv` son idénticos a los de esta carpeta (`auditoria/revisiones/T-46_comparativa.md`). Sin `--rechazo`, la opción usa la semántica de base actual (`"statu_quo"`) y escribe en `sensibilidad/q0_095_100/`.
