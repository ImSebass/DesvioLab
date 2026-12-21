# Evaluación científica y metodológica (documental)

Esta evaluación se hizo leyendo el repositorio. No se ejecutaron estudios con participantes, no se consultaron bases bibliográficas nuevas y no se añadieron referencias.

- **Hipótesis (`CLAUDE.md` §7):** H1 (E2 y E3 frente a E1 en disrupción severa), H2 (E3 frente a E2 depende del escenario; descompuesta con E2R en información y humano) y H3 exploratoria (convergencia de la confianza C). **No se modificaron.**
- **Estado de H3:** el propio `CLAUDE.md` §10 documenta que H3 no es contrastable con el agente actual (casi no falla ex ante; la C final depende del número de consultas, Spearman ρ = 0,95, no del acierto, ρ = 0,17). Esta auditoría no cambia esa conclusión.
- **Revisión bibliográfica:** el protocolo PRISMA y sus registros están en `docs/01_revision_prisma/` (protocolo, búsquedas en OpenAlex, cribado, matriz de extracción, procedimiento para revisores humanos). No se verificó cada referencia contra su fuente en este programa.
- **Reproducibilidad:** semillas explícitas, contrato versionado y huellas de regresión. Las correcciones de este programa no alteran ningún resultado publicado (huellas idénticas).
- **Validez del asistente:** el asistente explica, no decide; las mejoras de la Sala no afectan a los experimentos E1–E3, que no usan el asistente.
- **Limitaciones que deben declararse:** el agente LLM de decisión está bloqueado en producción; los resultados con humano (E3) usan un modelo del operador, no participantes reales; la validación con usuarios reales sigue pendiente y requiere participantes que este programa no tiene.
