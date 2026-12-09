# Protocolo de revisión sistemática — PRISMA 2020

**Proyecto:** Modelo de simulación para la resiliencia operativa: estrategias de desvío inteligente de productos perecederos bajo el enfoque de la Industria 5.0.
**Fase / objetivo:** Fase 1, objetivo específico 1 (semanas 1–4).
**Guía:** PRISMA 2020 (Page et al., 2021). **Versión del protocolo:** 1.0 (2026-11-19).

> **Estado (actualizado 2026-12-08):** protocolo **listo para ejecutar**. Se hizo solo una búsqueda piloto en OpenAlex y un cribado preliminar de un único revisor automatizado (ver §11 y `cribado_preliminar.md`); las búsquedas en las bases del §2, el cribado por dos revisores y los conteos del diagrama de flujo **todavía no se han hecho**. Los campos con `‹por completar›` se llenan durante la ejecución. Ningún conteo de este documento ni de `diagrama_flujo_prisma.md` es real hasta que se registren las búsquedas en `registro_busquedas.csv`.

---

## 1. Pregunta de revisión (formato PICO adaptado)

| Elemento | Definición |
|---|---|
| **P** — Población/sistema | Cadenas de suministro de productos perecederos (frutas, hortalizas, cárnicos) con transporte refrigerado. |
| **I** — Intervención | Estrategias de respuesta ante disrupciones: desvío/reruteo dinámico, asignación por vida útil remanente (FEFO), soporte a la decisión con automatización o IA, con o sin humano en el lazo. |
| **C** — Comparador | Operación sin respuesta adaptativa (destino fijo) o automatización sin intervención humana. |
| **O** — Resultados | Valor recuperado, desperdicio, pérdida de calidad, nivel de servicio, índices de resiliencia, confianza o aceptación de la automatización. |
| **Método de interés** | Dinámica de sistemas y simulación continua; modelos cinéticos de calidad (orden 0/1, Arrhenius); agentes LLM como decisores. |

**Pregunta:** ¿Qué modelos de simulación —en particular de dinámica de sistemas— se han usado para evaluar estrategias de desvío o reasignación de perecederos ante disrupciones logísticas, y cómo incorporan la colaboración humano-máquina y la IA generativa?

**Subpreguntas**
- SP1. ¿Qué variables de nivel, flujo y retroalimentación se usan para representar la calidad en tránsito?
- SP2. ¿Qué disrupciones (retrasos, cierres, fallas de frío) se modelan y cómo se parametrizan?
- SP3. ¿Qué estrategias de respuesta se comparan y con qué indicadores de resiliencia?
- SP4. ¿Cómo se representa el rol humano (confianza, retardo, aceptación) y el de agentes IA/LLM?
- SP5. ¿Cómo se validan los modelos?

## 2. Fuentes de información

| Base | Tipo | Campo de búsqueda | Filtros |
|---|---|---|---|
| Scopus | principal | `TITLE-ABS-KEY` | 2019–2026; *article, conference paper, review*; inglés/español |
| ScienceDirect | principal | *Title, abstract, keywords* | 2019–2026; *research articles, review articles* |
| IEEE Xplore | principal | *All metadata* | 2019–2026; *journals, conferences* |
| SpringerLink | principal | texto completo + filtro de disciplina | 2019–2026; *article, conference paper*; Engineering / Business & Management |
| Google Académico | complementaria | título | primeras 200 entradas por cadena, ordenadas por relevancia |
| Búsqueda manual | complementaria | "bola de nieve" hacia atrás y hacia adelante en los estudios incluidos | — |

Se incluyen fuera del periodo los clásicos teóricos que la propuesta usa como marco: Forrester (1961), Labuza (1984), Parasuraman y Riley (1997), Parasuraman et al. (2000), Bruneau et al. (2003), Lee y See (2004), Ponomarov y Holcomb (2009), Cimellaro et al. (2010), Jedermann et al. (2014). Se registran como **literatura de marco**, no como estudios de la síntesis.

## 3. Estrategia de búsqueda

### 3.1 Bloques de términos (de la propuesta)

| Bloque | Términos |
|---|---|
| B1 Método | "system dynamics" OR "stock and flow" OR "causal loop" OR "continuous simulation" |
| B2 Producto | perishable* OR "cold chain" OR "fresh produce" OR "fresh food" OR "agri-food" OR meat OR strawberr* OR lettuce |
| B3 Problema | disruption* OR resilien* OR "road closure" OR delay* OR "temperature abuse" |
| B4 Respuesta | rerout* OR "dynamic routing" OR diversion OR "FEFO" OR "first expired first out" OR "remaining shelf life" OR "secondary market" |
| B5 Humano-máquina | "Industry 5.0" OR "human-in-the-loop" OR "human-machine collaboration" OR "trust in automation" OR "decision support" |
| B6 IA generativa | "large language model*" OR LLM OR "generative agent*" OR "generative AI" OR GPT |

### 3.2 Cadenas por base (versión Scopus; adaptar sintaxis en cada base)

```
Q1 (núcleo):     TITLE-ABS-KEY( B1 AND B2 AND B3 )
Q2 (respuesta):  TITLE-ABS-KEY( B2 AND B3 AND B4 )
Q3 (humano-IA):  TITLE-ABS-KEY( B2 AND ( B5 OR B6 ) AND ( B3 OR B4 ) )
Q4 (LLM-SC):     TITLE-ABS-KEY( B6 AND "supply chain" AND ( decision* OR agent* ) )
Límites:         PUBYEAR > 2018 AND PUBYEAR < 2027 AND ( LIMIT-TO(LANGUAGE,"English") OR LIMIT-TO(LANGUAGE,"Spanish") )
```

Ejemplo expandido de Q1 para Scopus:

```
TITLE-ABS-KEY ( ( "system dynamics" OR "stock and flow" OR "causal loop" OR "continuous simulation" )
  AND ( perishable* OR "cold chain" OR "fresh produce" OR "fresh food" OR "agri-food" OR meat )
  AND ( disruption* OR resilien* OR "road closure" OR delay* OR "temperature abuse" ) )
  AND PUBYEAR > 2018 AND PUBYEAR < 2027
```

Cada ejecución se registra en `registro_busquedas.csv`: base, cadena exacta, fecha, filtros y número de resultados. Las exportaciones (RIS/BibTeX) se guardan en `docs/01_revision_prisma/exportaciones/` con el nombre `<base>_<Q>_<AAAAMMDD>.ris`.

## 4. Criterios de elegibilidad

| | Inclusión | Exclusión |
|---|---|---|
| **CI1 / CE1** Tema | Cadena de suministro o logística de **perecederos** | Productos no perecederos, salvo estudios metodológicos de LLM en cadenas de suministro (Q4) |
| **CI2 / CE2** Método | Modelo cuantitativo: simulación (DS, eventos discretos, agentes, híbrida), optimización con evaluación dinámica, o estudio empírico de confianza en automatización | Ensayos de opinión sin modelo ni datos; revisiones narrativas sin método explícito |
| **CI3 / CE3** Disrupción/respuesta | Modela al menos una disrupción **o** una estrategia de respuesta/redistribución | Solo planeación estática sin incertidumbre |
| **CI4 / CE4** Resultado | Reporta indicadores de calidad, desperdicio, valor, servicio, resiliencia o aceptación | Sin indicadores de resultado |
| **CI5 / CE5** Publicación | Revisado por pares (revista o congreso) o informe técnico de institución reconocida; 2019–2026; inglés o español | Preprints sin revisión (se admiten solo para B6, marcados), tesis de pregrado, resúmenes sin texto completo |

## 5. Selección de estudios

1. **Deduplicación** en Zotero o Rayyan por DOI, y luego por título + año. Se registra el número de duplicados eliminados.
2. **Cribado por título y resumen.** Dos integrantes trabajan de forma **independiente y ciega** en Rayyan y marcan *incluir / excluir / dudoso*, con el criterio de exclusión que aplica.
3. **Acuerdo.** Se calcula κ de Cohen sobre una muestra piloto de 50 registros antes del cribado completo. Si κ < 0,6, se refinan los criterios y se repite el piloto. Los desacuerdos se resuelven por consenso y, si persisten, decide el docente.
4. **Texto completo.** Dos revisores evalúan cada registro con la lista CI/CE y registran el motivo de exclusión en `registro_texto_completo.csv`.
5. **Bola de nieve** desde los incluidos. Se reportan como "otros métodos" en el diagrama.

## 6. Extracción de datos

Plantilla: `matriz_extraccion.csv`, con las columnas exigidas por la propuesta (autor, año, método, variables, disrupción, estrategia, rol humano o IA, indicadores, validación, aportes) y algunas adicionales para el diseño del modelo. Un integrante extrae y otro verifica el 100 % de los registros. Las discrepancias se anotan en la columna `notas_verificacion`.

## 7. Evaluación de calidad / riesgo de sesgo

Para estudios de simulación se usa una lista adaptada de Barlas (1996) y Sterman (2000). Cada ítem vale 0, 1 o 2:

| Ítem | Pregunta |
|---|---|
| Q1 | ¿Se documentan ecuaciones y parámetros con fuente? |
| Q2 | ¿Hay pruebas de estructura (dimensional, condiciones extremas)? |
| Q3 | ¿Hay pruebas de comportamiento (réplica de datos o de comportamiento conocido)? |
| Q4 | ¿Se reporta incertidumbre (réplicas, intervalos, sensibilidad)? |
| Q5 | ¿El modelo o los datos están disponibles para reproducirlo? |
| Q6 | ¿Se justifica la elección de escenarios y estrategias? |

Para estudios empíricos de confianza en automatización se usa MMAT 2018 (Hong et al.), según el diseño del estudio. La calidad **no** se usa para excluir. Se reporta en la síntesis.

## 8. Síntesis

- **Narrativa estructurada** por las subpreguntas SP1–SP5 y una tabla de características.
- **Matriz de vacíos** (`matriz_vacios.md`): estudios × dimensiones (DS, calidad en tránsito, disrupción vial, desvío con costo, humano en el lazo, confianza dinámica, IA generativa, contexto latinoamericano).
- No se prevé metaanálisis: los diseños y los indicadores son heterogéneos.
- Los **parámetros cinéticos** extraídos (Ea, k_ref, vida útil por temperatura) alimentan `CLAUDE.md` §4 si un estudio aporta mejores datos que los actuales. Cualquier cambio de parámetro se registra en `CLAUDE.md` §11.

## 9. Productos de la fase

| Producto | Archivo |
|---|---|
| Protocolo | este archivo |
| Registro de búsquedas | `registro_busquedas.csv` |
| Diagrama de flujo PRISMA 2020 | `diagrama_flujo_prisma.md` |
| Matriz de extracción | `matriz_extraccion.csv` |
| Matriz de vacíos | `matriz_vacios.md` |
| Estado del arte | sección 2 del informe final (`docs/04_resultados_articulo/informe_final.md`) |

## 10. Cronograma (semanas 1–4)

| Semana | Actividad | Responsable |
|---|---|---|
| 1 | Prueba de cadenas, piloto κ (50 registros), ajuste del protocolo | Integrantes 1 y 2 |
| 2 | Búsqueda definitiva, deduplicación, cribado título/resumen | Integrantes 1 y 2 |
| 3 | Texto completo, bola de nieve | Integrantes 1, 2 y 3 |
| 4 | Extracción, calidad, matriz de vacíos, diagrama PRISMA | Integrantes 1, 2 y 3; revisión del docente |

## 11. Desviaciones del protocolo

| Fecha | Desviación | Justificación |
|---|---|---|
| 2026-12-08 | Búsqueda piloto de Q1–Q4 solo en OpenAlex (API abierta), con la sintaxis adaptada de `ejecucion_busquedas_openalex.md`; no se consultó ninguna de las bases del §2 | Sin acceso institucional en esa fecha; es una prueba de las cadenas y una muestra de literatura, no sustituye a S01–S17 |
| 2026-12-08 | Cribado preliminar por título y resumen de los 176 registros únicos de OpenAlex por un solo revisor automatizado (un modelo de lenguaje), sin ciego ni κ (`cribado_preliminar.md`) | Propuesta de apoyo; **no** es el cribado del §5 y no se usa para los conteos PRISMA hasta ser validado por revisores humanos |
| ‹propuesta, por decidir› | Incorporar Web of Science (Core Collection) como base adicional, con las cadenas de `procedimiento_revisores_humanos.md` §3.2 | Ampliar cobertura; requiere decisión del equipo y del docente |
| ‹por completar› | | |
