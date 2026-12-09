# Resultados regenerados tras DL-09: verificación y comparación con T-58

**Fecha:** 2026-12-08. **Rama:** `chore/desviolab-v1-consolidacion` (local).

## 1. Qué se regeneró y cómo

`scripts/regenerar_todo.sh` exige un árbol de git limpio antes de cada paso y confirma las salidas de cada paso en su propio commit. Así, el `metadatos.json` de cada paso registra un commit limpio.

| Paso | Comando | Commit de las salidas | `metadatos.json` |
|---|---|---|---|
| 1. Factorial, campañas, sensibilidad y exportación web | `scripts/correr_experimentos.py` | `e61dee8` | generado en `59aa375`, árbol limpio |
| 2. Sensibilidad «lote recién cosechado» | `--q0-recien-cosechado` | `fdf3efd` | `e61dee8`, árbol limpio |
| 3. Ídem con rechazo «contraria» | `--q0-recien-cosechado --rechazo contraria` | `f424b4a` | `fdf3efd`, árbol limpio |
| 4. Frontera Q0 × duración | `scripts/explorar_frontera.py` | `9ad7020` | (escribe en `datos/`) |

Parámetros de la regeneración:

- semilla base 42;
- 30 réplicas;
- 4 productos × 5 escenarios × 4 estrategias, es decir, 2 400 corridas del factorial;
- `usar_llm=false`;
- contrato 1.8.0;
- Python 3.11.9;
- duración del paso 1: 1 866 s.

**La línea base T-58** (commit `d67cc1e`) se copió antes de regenerar en `docs/04_resultados_articulo/evidencia/t58_antes_dl09/` (commit `2e3356a`). Los JSON web anteriores se recuperan con git.

## 2. Integridad

`scripts/comparar_resultados.py` revisó 214 archivos de `docs/04_resultados_articulo/datos/` y `web/public/data/`: **sin NaN ni infinitos**.

| Conjunto | Contenido | Coincide con T-58 |
|---|---|---|
| Factorial | 80 celdas (4 × 5 × 4) | Sí |
| Pruebas | 360 filas de Friedman y Wilcoxon (4 productos × 5 escenarios × 3 indicadores × 6 pares) | Sí |
| LMM | 20 filas | Sí |
| Frontera | 400 filas | Sí |
| Corridas web | 81 | Sí |

`auditoria/final/manifiesto_resultados.json` registra la huella SHA-256 de 245 archivos (`scripts/manifiesto_resultados.py`). Cubre:

- los datos y las figuras del caso principal;
- las dos sensibilidades;
- `web/public/data`.

Para cada carpeta, el manifiesto indica el commit de generación, el de confirmación y los módulos del núcleo numérico que cambiaron desde entonces (ninguno).

## 3. Comparación con T-58

Hay tres informes generados por el script, con todo el detalle en su JSON:

- `comparacion_t58_dl09.md`: caso principal;
- `comparacion_t58_dl09_q0_095_100.md`: sensibilidad «lote recién cosechado»;
- `comparacion_t58_dl09_q0_095_100_rechazo_contraria.md`: la misma sensibilidad con rechazo «contraria».

Las columnas que identifican la fila (producto, escenario, estrategia, semilla, Q0, duración, confianza) forman la clave. Las demás se comparan con tolerancia 1e-9.

| Resultado | Cambio |
|---|---|
| Valor recuperado | +0,001 a +0,008 pp, solo en D1 y D2 (el escenario en que el camión cruza Pamplona con c < 1; defecto A). D0, D3 y D4, idénticos |
| IR | ≤ 0,0003 (factorial) y ≤ 0,00018 (frontera); defecto B y cambio de trayectoria |
| Desperdicio, entregado/rescatado/perdido, % de desvíos y desvíos innecesarios | 0 cambios |
| Orden de las estrategias por valor medio | 1 cambio: pollo D2, E1 pasa de 3.º a empatado en 1.º con E2R y E3 (92,0324 %) |
| Friedman/Wilcoxon | Solo pollo D2 (valor recuperado e IR): χ² 13,91 → 15,00, p 0,0030 → 0,0018; E2R–E1 y E3–E1 pasan de r = 1 con 3,33 % de réplicas a favor a 0 %. **Ningún p de Holm cambia** |
| LMM | Cambios ≤ 0,008 en los efectos; 0 cambios de significación a α = 0,05 |
| Campañas de confianza (4 y 10 semillas) | Idénticas |
| Frontera (valor, desperdicio, desvíos, errores ex ante/ex post del agente) | Idénticos; solo cambia el IR |
| Sensibilidades | Mismo patrón; ninguna prueba estadística cambia |

**Tablas del informe:** a la precisión con que se publican (1 decimal en %, 2 en el IR), solo cambian:

- el límite inferior del IC de lechuga D2 (97,6487 → 97,6514);
- el tercer decimal del IR de pollo D2 y de pollo D3 (E2R y E3).

## 4. Conclusiones sobre E1, E2, E2R y E3

**Ninguna cambia.**

- E2 sigue desviando de más en D3.
- E2R y E3 siguen obteniendo el mayor valor medio en D3 en fresa, res y pollo.
- E3 nunca supera a E2R.
- H3 sigue sin poder contrastarse con este agente.

La «ventaja» mínima que T-58 atribuía a E2R y E3 frente a E1 en pollo D2 (una réplica, 0,0003 pp en media) era numérica y desaparece. No se modificó ningún parámetro.

## 5. Reproducibilidad

`tests/test_finales_de_linea.py::test_export_de_r007_identico_byte_a_byte_al_publicado` vuelve a exportar la corrida `fresa-D3-E3-r007` y la compara byte a byte con la publicada. Antes de regenerar fallaba, como se esperaba, porque los datos publicados eran anteriores a la corrección; ahora pasa (ver `verificacion_final/`).
