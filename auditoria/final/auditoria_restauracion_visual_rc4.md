# Auditoría interna de la restauración visual (rc.4, 2026-12-09)

Revisión hecha por un subagente independiente, en un contexto separado y sin permiso de escritura, sobre el árbol de trabajo anterior al commit de rc.4. Ejecutó `git diff`, `grep`, `sha256sum -c`, Vitest (`tokens.test.ts`, 40/40) y pytest (`test_web_estatica.py` y `test_fixtures_web.py`, 9/9).

**Veredicto del auditor:** la restauración es fiel a `59aa375`. Conserva todo el trabajo funcional, de seguridad y científico posterior, y no debilita ningún criterio funcional ni de seguridad.

| # | Severidad | Hallazgo | Resolución |
|---|---|---|---|
| 1 | Media | Había cambios sin preparar (las fuentes nuevas, sin seguimiento). Un commit parcial habría roto la CI | Corregido: el commit de rc.4 incluye todo el árbol (`git add -A`), y el ZIP se generó desde la etiqueta y se probó extraído |
| 2 | Baja | En Experimentos, las barras distinguen las estrategias por color. Las formas por estrategia eran del rediseño | Aceptado y declarado (`DISENO_UI.md` §R.0, `VALIDATION_MATRIX.md`). Lo mitigan el orden fijo, la leyenda con texto, el `aria-label` y el `title` de cada barra, y la matriz de valores en texto. Volver a añadir las formas cambiaría el diseño original, que el propietario pidió recuperar sin reinterpretarlo |
| 3 | Baja | Los `aria-label` y `title` vuelven a usar «·» como separador (comportamiento original) | Aceptado: es el texto original. Los lectores de pantalla leen «·» como pausa o lo omiten; no hay pérdida de información |
| 4 | Baja | El PNG del diagrama de bloques ya no lleva la leyenda de colores | Aceptado, a petición expresa del propietario (solo título y diagrama). La leyenda está en `docs/02_modelo_matematico/modelo_matematico.md` §3.2 |
| 5 | Informativa | La prueba de licencias buscaba solo el aviso de la OFL | Reforzada: `test_web_estatica.py` exige también el texto completo («SIL OPEN FONT LICENSE Version 1.1») |
| 6 | Informativa | `tokens.test.ts` pasa de 44 a 40 casos | Los 4 casos retirados comprobaban tokens que solo existían en el rediseño (`--senal`, `--senal-tinta`). Los demás se comprueban ahora en el peor caso |
| 7 | Informativa | El E2E adapta textos de presentación y S-21 | Sin relajación funcional: las comprobaciones de actor, escalamiento, fuente, cupo, caché y fuentes locales se mantienen |
| 8 | Informativa | Quedan restos históricos del rediseño en `DISENO_UI.md` §R.H y en `LEEME.md` | Intencional: es historial, marcado como retirado |

Verificaciones sin incidencias:
- **Fidelidad:** los CSS son idénticos a `59aa375` salvo 5 tokens; `App`, `Graficas`, `Shell`, `ui`, `Panel`, `Seguimiento` y `Experimentos` también son idénticos.
- **Conservación funcional:** el diff de `Sala.tsx` frente a `59aa375` es igual al de `edbeaa9..rc.3`.
- **Seguridad:** no hay URL externas, ni `preconnect`, ni Google Fonts.
- **Integridad científica:** sin cambios en `sim_core`, `web/public/data` ni `docs/04_resultados_articulo`.
- **Licencias de las fuentes:** los SHA-256 coinciden y no hay «Reserved Font Name».
