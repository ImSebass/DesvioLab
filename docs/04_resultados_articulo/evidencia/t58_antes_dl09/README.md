# Resultados de T-58, conservados antes de la regeneración de DL-09 (2026-12-08)

Copia exacta de `docs/04_resultados_articulo/{datos,figuras,sensibilidad}` tal como quedaron en T-58
(generados en el commit `d67cc1e`, árbol limpio, `usar_llm=false`; último cambio de los CSV en `3115e3f`).
Los datos de la web de esa versión (`web/public/data/`, 18 MB) no se copian: se recuperan con
`git show 3115e3f:web/public/data/<ruta>` o `git restore --source=3115e3f -- web/public/data`.

**Por qué se regeneró:** DL-09 corrigió dos defectos numéricos del integrador y del IR
(`docs/02_modelo_matematico/verificacion_numerica.md` §3bis):

- **A:** el cruce de `L_P` dentro de las etapas de RK4 aplicaba `c(t)` a una parte del paso anterior al cruce.
- **B:** el trapecio del IR promediaba a través del salto de `p_dest` en el instante del desvío.

DL-06 y DL-15 no cambian resultados (huella de regresión idéntica). La comparación entre esta versión y
la regenerada está en `auditoria/final/comparacion_regeneracion_dl09.md`.
