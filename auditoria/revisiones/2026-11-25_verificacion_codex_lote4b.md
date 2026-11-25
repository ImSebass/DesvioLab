# Verificación de Codex del lote 4b · 2026-11-25

Verifiqué los seis commits de `git log --first-parent b3c0eb4..23102b4` en un clon temporal de Windows con checkout limpio de `23102b4`. Contrasté las [resoluciones del lote 4](2026-11-25_resoluciones_lote4.md) con simulaciones nuevas y con los archivos publicados. **Se reproducen r017, los tres recuentos ex post y los bytes de r007.** Quedan discrepancias en la presentación de H1 y H2 y en el tratamiento de algunas URL inválidas.

| Punto | Veredicto | Evidencia |
|---|---|---|
| 1 · Pollo/D3/r017 | CORRECTO | Semilla 59, inicio a las 3,730561 h, cierre real de 44,023385 h, ε = +0,383527. Al emitirse el aviso, Q = 0,943239 y Q_est_rep = 0,685906, por debajo de 0,70. Los valores esperados de continuar y desviar fueron 0 y 0,6568. A las 5,730561 h el supervisor aplicó el desvío. E3 recuperó 67,2944 %. Con cinética conocida, Q_est_rep = 0,682896 y se mantuvo el desvío. Con ε = 0, la primera proyección fue 0,746199, el agente recomendó continuar y E3 recuperó **76,9910 %**, igual que E1. Con confianza 1 y el reporte original se mantuvo el desvío. |
| 1 · Diseño principal y campañas | CORRECTO | Por cada semántica de rechazo simulé 600 corridas E3. En cada una de las dos series hubo 480 sin recomendación, 119 aciertos y **1 error de 120**, siempre pollo/D3/r017. En los 1.600 viajes de las campañas hubo **0 errores en 384 viajes con recomendación**, todos en D3. |
| 1 · Exploración y atribución | CORRECTO | En 1.440 corridas E3 con rechazo contraria obtuve 1.319 aciertos y **121 errores de la última recomendación**. Los 121 acabaron rescatados, con 68,9888 % de valor recuperado medio. Reproduje los 66 casos anteriores al bloqueo y los 55 restantes, con el desglose indicado abajo. |
| 2 · Informe §4.8, artículo v0.4, comparativa y §10 | CAMBIOS NECESARIOS | §4.8 y `CLAUDE.md:416` reflejan el caso y los recuentos. El artículo identifica el único desvío del supervisor por recomendación incorrecta y la comparativa distingue el acierto en las campañas del acierto en el factorial. H3 queda correctamente sin contrastar. Persisten una omisión de tres celdas en H1 y una afirmación sobre el mecanismo de H2 que los datos no establecen. |
| 3 · FIX14, UTF-8 con LF | CORRECTO | En Windows ejecuté `exportar_corrida_referencia(destino_temporal)` tras copiar únicamente el índice publicado al destino. Comparé los tres archivos mediante `read_bytes()`, sin transformar el texto. Corrida (137.236 bytes), telemetría (86.971) e índice (17.481) fueron idénticos a Git, decodificaron como UTF-8 y contenían cero bytes CR. Los escritores compartidos fijan LF para texto y como terminador CSV. El JSONL del agente también fija LF. El diff del rango está vacío para los datos web y los datos del artículo. |
| 4 · FIX13, URL inválidas | CAMBIOS NECESARIOS | Los dos casos originales ya dan `<url inválida>` en `cliente_id` y en los dos errores, con sustituto y sin invocar el transporte. Otros casos producen resultados distintos entre la identificación del cliente y los mensajes de error. |
| 5 · Verificación en clon limpio | CORRECTO | `python -m pytest -q -o addopts= -ra` con Python 3.11 dio **279 aprobadas y una omitida en 47,08 s**. La omisión corresponde al CSV de referencia de Vensim. `ruff check .` pasó. En `web/frontend` pasaron `npm ci`, `npm test` (14/14) y `npm run build` (TypeScript y Vite). npm informó los tres avisos de dependencias ya registrados. |

## Reproducción del recuento

Usé `simular` con los cuatro productos, escenarios D0–D4, estrategia E3 y semilla `42 + replica` para las réplicas 0–29. Conté `indicadores.acierto_recomendacion` por corrida, excluyendo el valor nulo. Para las campañas ejecuté `simular_campana_confianza` con 40 viajes por producto y semilla `42 + 1000*i` para i = 0…9. Conté `viaje.acierto` en los registros individuales.

Para la exploración usé D3, las cuatro Q0 (1,00, 0,90, 0,80 y 0,75), cierres de 36, 72 y 120 h, horizonte de 200 h y las mismas 30 semillas. Volví a simular **cada uno** de los 121 errores con ε = 0, con cinética conocida y con ambas intervenciones. «Sí» indica que la última recomendación acabó siendo correcta ex post.

| Clasificación | ε = 0 | Cinética conocida | Ambas | Casos |
|---|---|---|---|---:|
| Recomendación anterior al bloqueo | No | No | No | 66 |
| Error del reporte | Sí | No | Sí | 38 |
| Cinética nominal | No | Sí | Sí | 4 |
| Cualquiera de las intervenciones basta | Sí | Sí | Sí | 5 |
| Se requieren ambas intervenciones | No | No | Sí | 8 |

En las 66 primeras corridas comprobé además que Q0 era 0,75, la recomendación de continuar se emitió al despacho con capacidad 1 y el operador eligió desviar antes del inicio del bloqueo. Esto respalda la distinción entre la información disponible al emitir la recomendación y la evaluación posterior con la duración real.

## Discrepancias reproducibles

| Archivo y línea | Hallazgo y reproducción |
|---|---|
| `docs/04_resultados_articulo/informe_final.md:286`, `articulo_borrador.md:153` | **H1.** Las 28 celdas son las de pérdida *total* con E1. Agrupar `frontera_q0_duracion.csv` por producto, Q0 y duración, y comparar las medias de valor y desperdicio. En **31 de 48** celdas E2 y ambas variantes E3 recuperan más valor y desperdician menos que E1. Las tres adicionales son res (0,90/72 h y 0,80/36 h) y pollo (1,00/72 h). Por ejemplo, res a 0,90/72 h da 31,31 % con E1, 69,10 % con E2 y 66,04/63,85 % con E3. La restricción «solo» a las 28 omite evidencia descriptiva favorable en las pérdidas parciales. |
| `docs/04_resultados_articulo/articulo_borrador.md:46` y `:154`, `informe_final.md:35` y `:287` | **H2.** La formulación atribuye la desventaja al cierre de la ventana de desvío. En las 28 celdas de pérdida total de E1, E3 llega al mercado secundario con cero desperdicio. El orden de rendimiento y la brecha media de 0,4–0,7 pp concuerdan con una pérdida de calidad durante la espera. Decir que H2 «se sostiene en sus dos partes» sigue excediendo la evidencia, aunque el texto posterior reconozca expresamente que el cierre de la ventana no se observó. |
| `CLAUDE.md:415` | La nueva nota de r017 en la línea 416 es correcta. La nota precedente generaliza el acierto de E2 fuera del diseño a Q0 ≤ 0,80 o cierres ≥ 72 h. En lechuga, Q0 = 0,80 y 72 h, el CSV da 89,64 % de valor con E1 frente a 69,61 % con E2, ambos con desperdicio cero. |
| `sim_core/agent_llm.py:157`, `:204`, `:280` | **FIX13.** Con una clave ficticia llamé a `recomendar_llm(..., usar_cache=False)` cambiando `DESVIOLAB_LLM_API_URL` y leí `interacciones.jsonl`. Para `http://[::1`, `cliente_id` contiene el marcador correcto, pero ambos errores son `ValueError: Invalid IPv6 URL`, sin el marcador. Para `ftp://example.invalid/path`, el cliente rechaza el esquema con el marcador, pero registra `ftp://example.invalid` como identidad. Para `https://bad host.invalid/path`, registra el host con espacio e intenta invocar el transporte dos veces. El transporte se sustituyó localmente para impedir cualquier conexión. Los casos originales `relative/test?key=marcador` y `https://example.invalid:abc/path` sí cumplieron en todos los campos. |
