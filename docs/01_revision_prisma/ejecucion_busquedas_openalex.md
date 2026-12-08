# Ejecución real de las búsquedas en OpenAlex (H-05)

**Fecha de ejecución:** 2026-12-08. **Resultados:** `resultados_openalex.csv` (180 filas: los primeros 50 resultados de cada búsqueda, o todos si hay menos).

## Qué es y qué no es esta ejecución

- Es una búsqueda **real, pero solo en OpenAlex** (API abierta, sin clave), con las cadenas Q1–Q4 de `protocolo_prisma.md` §3 adaptadas a su sintaxis. Los conteos de abajo son los `meta.count` devueltos por la API ese día. OpenAlex cambia con el tiempo, así que repetir la consulta puede dar otros números.
- **No se consultaron** Scopus, ScienceDirect, IEEE Xplore, SpringerLink ni Google Académico, porque requieren acceso institucional o interfaz web. Por tanto las filas S01–S17 de `registro_busquedas.csv` **siguen sin ejecutar** y no se modificaron. Esta ejecución **no sustituye** al protocolo: es una prueba piloto de las cadenas y una primera muestra de literatura.
- **No hay cribado por dos revisores humanos**, ni deduplicación con Zotero/Rayyan, ni κ de Cohen, ni texto completo, ni extracción. Los 180 registros son resultados de búsqueda sin cribar: no son «estudios incluidos» y **no deben usarse para llenar el diagrama de flujo PRISMA** (`diagrama_flujo_prisma.md` permanece sin conteos reales).
- Cualquier cribado asistido por IA de estos registros sería **solo una propuesta pendiente de validación humana**. No se hizo ninguno aquí.

## Adaptación a la sintaxis de OpenAlex

| Protocolo (Scopus) | OpenAlex | Efecto |
|---|---|---|
| `TITLE-ABS-KEY(…)` | filtro `title_and_abstract.search:` | Busca en título y resumen. **No** incluye palabras clave de autor, así que es más estrecho que `TITLE-ABS-KEY` |
| Comodines `perishable*`, `resilien*`, `rerout*`, `strawberr*`, `disruption*`, `delay*` | Sin comodines; se enumeran las variantes más comunes (`perishable`, `perishables`, `resilience`, `resilient`, `resiliency`, `rerouting`, `rerouted`, `strawberry`, `strawberries`, `disruption`, `disruptions`, `delay`, `delays`). OpenAlex aplica además derivación (stemming) a las búsquedas sin comillas | Las variantes no enumeradas se pierden; puede subestimar o sobrestimar |
| `LLM`, `GPT` | Se incluyen tal cual | Siglas ambiguas (p. ej. `LLM` = otros usos) |
| `PUBYEAR > 2018 AND < 2027` | `publication_year:2019-2026` | Igual |
| `article, conference paper, review` | `type:article|review` | **Las ponencias no se filtran como tipo propio**: en OpenAlex suelen figurar como `article` si están en una revista o actas indexadas, y las que figuran como otros tipos se pierden |
| `LIMIT-TO(LANGUAGE,"English"/"Spanish")` | `language:en|es` | OpenAlex asigna el idioma automáticamente; los registros sin idioma asignado quedan fuera |
| Orden por relevancia | `sort=relevance_score:desc` | — |
| 50 primeros | `per_page=50` | Una sola página por búsqueda |

Bloques B1–B6 tal como se expandieron (de `protocolo_prisma.md` §3.1): B1 `"system dynamics"`, `"stock and flow"`, `"causal loop"`, `"continuous simulation"`; B2 perishable(s), `"cold chain"`, `"fresh produce"`, `"fresh food"`, `"agri-food"`, meat, strawberry/strawberries, lettuce; B3 disruption(s), resilience/resilient/resiliency, `"road closure"`, delay(s), `"temperature abuse"`; B4 rerouting/rerouted, `"dynamic routing"`, diversion, FEFO, `"first expired first out"`, `"remaining shelf life"`, `"secondary market"`; B5 `"Industry 5.0"`, `"human-in-the-loop"`, `"human-machine collaboration"`, `"trust in automation"`, `"decision support"`; B6 `"large language model"`/`"large language models"`, LLM, `"generative agent"`/`"generative agents"`, `"generative AI"`, GPT. Q1 = B1 AND B2 AND B3; Q2 = B2 AND B3 AND B4; Q3 = B2 AND (B5 OR B6) AND (B3 OR B4); Q4 = B6 AND "supply chain" AND (decision(s) OR agent(s)). Filtros comunes: `publication_year:2019-2026,type:article|review,language:en|es`.

## Resumen de conteos

| Búsqueda | Descripción | Fecha | Resultados totales (`meta.count`) | Guardados en CSV |
|---|---|---|---|---|
| Q1 | Núcleo (método × producto × problema) | 2026-12-08 | 35 | 35 |
| Q2 | Respuesta (producto × problema × respuesta) | 2026-12-08 | 45 | 45 |
| Q3 | Humano–IA | 2026-12-08 | 184 | 50 |
| Q4 | LLM en cadenas de suministro | 2026-12-08 | 589 | 50 |
| **Total** | | | **853** | **180** |

Duplicados entre búsquedas (por DOI) dentro de las filas guardadas: **3 DOI repetidos** (`10.1007/s12008-026-02582-w` en Q1 y Q2; `10.5281/zenodo.18408966` en Q2 y Q3; `10.5863/1551-6776-29.2.200` en Q3 y Q4), de modo que las 180 filas corresponden a 177 registros distintos. Siete filas no tienen DOI y se deduplicaron por id de OpenAlex. Solo se comparan los registros guardados (los 50 primeros), no los 853 totales. La columna `duplicado_entre_busquedas` del CSV lo marca. Esta deduplicación es solo por DOI: no se hizo por título y año.

## Detalle de cada búsqueda

### Q1: 35 resultados

Cadena enviada (`title_and_abstract.search`):

```
("system dynamics" OR "stock and flow" OR "causal loop" OR "continuous simulation") AND (perishable OR perishables OR "cold chain" OR "fresh produce" OR "fresh food" OR "agri-food" OR meat OR strawberry OR strawberries OR lettuce) AND (disruption OR disruptions OR resilience OR resilient OR resiliency OR "road closure" OR delay OR delays OR "temperature abuse")
```

URL exacta consultada:

```
https://api.openalex.org/works?filter=title_and_abstract.search:%28%22system%20dynamics%22%20OR%20%22stock%20and%20flow%22%20OR%20%22causal%20loop%22%20OR%20%22continuous%20simulation%22%29%20AND%20%28perishable%20OR%20perishables%20OR%20%22cold%20chain%22%20OR%20%22fresh%20produce%22%20OR%20%22fresh%20food%22%20OR%20%22agri-food%22%20OR%20meat%20OR%20strawberry%20OR%20strawberries%20OR%20lettuce%29%20AND%20%28disruption%20OR%20disruptions%20OR%20resilience%20OR%20resilient%20OR%20resiliency%20OR%20%22road%20closure%22%20OR%20delay%20OR%20delays%20OR%20%22temperature%20abuse%22%29,publication_year:2019-2026,type:article|review,language:en|es&per_page=50&sort=relevance_score:desc&select=id,doi,display_name,publication_year,primary_location,type,relevance_score
```

### Q2: 45 resultados

Cadena enviada (`title_and_abstract.search`):

```
(perishable OR perishables OR "cold chain" OR "fresh produce" OR "fresh food" OR "agri-food" OR meat OR strawberry OR strawberries OR lettuce) AND (disruption OR disruptions OR resilience OR resilient OR resiliency OR "road closure" OR delay OR delays OR "temperature abuse") AND (rerouting OR rerouted OR "dynamic routing" OR diversion OR FEFO OR "first expired first out" OR "remaining shelf life" OR "secondary market")
```

URL exacta consultada:

```
https://api.openalex.org/works?filter=title_and_abstract.search:%28perishable%20OR%20perishables%20OR%20%22cold%20chain%22%20OR%20%22fresh%20produce%22%20OR%20%22fresh%20food%22%20OR%20%22agri-food%22%20OR%20meat%20OR%20strawberry%20OR%20strawberries%20OR%20lettuce%29%20AND%20%28disruption%20OR%20disruptions%20OR%20resilience%20OR%20resilient%20OR%20resiliency%20OR%20%22road%20closure%22%20OR%20delay%20OR%20delays%20OR%20%22temperature%20abuse%22%29%20AND%20%28rerouting%20OR%20rerouted%20OR%20%22dynamic%20routing%22%20OR%20diversion%20OR%20FEFO%20OR%20%22first%20expired%20first%20out%22%20OR%20%22remaining%20shelf%20life%22%20OR%20%22secondary%20market%22%29,publication_year:2019-2026,type:article|review,language:en|es&per_page=50&sort=relevance_score:desc&select=id,doi,display_name,publication_year,primary_location,type,relevance_score
```

### Q3: 184 resultados

Cadena enviada (`title_and_abstract.search`):

```
(perishable OR perishables OR "cold chain" OR "fresh produce" OR "fresh food" OR "agri-food" OR meat OR strawberry OR strawberries OR lettuce) AND (("Industry 5.0" OR "human-in-the-loop" OR "human-machine collaboration" OR "trust in automation" OR "decision support") OR ("large language model" OR "large language models" OR LLM OR "generative agent" OR "generative agents" OR "generative AI" OR GPT)) AND ((disruption OR disruptions OR resilience OR resilient OR resiliency OR "road closure" OR delay OR delays OR "temperature abuse") OR (rerouting OR rerouted OR "dynamic routing" OR diversion OR FEFO OR "first expired first out" OR "remaining shelf life" OR "secondary market"))
```

URL exacta consultada:

```
https://api.openalex.org/works?filter=title_and_abstract.search:%28perishable%20OR%20perishables%20OR%20%22cold%20chain%22%20OR%20%22fresh%20produce%22%20OR%20%22fresh%20food%22%20OR%20%22agri-food%22%20OR%20meat%20OR%20strawberry%20OR%20strawberries%20OR%20lettuce%29%20AND%20%28%28%22Industry%205.0%22%20OR%20%22human-in-the-loop%22%20OR%20%22human-machine%20collaboration%22%20OR%20%22trust%20in%20automation%22%20OR%20%22decision%20support%22%29%20OR%20%28%22large%20language%20model%22%20OR%20%22large%20language%20models%22%20OR%20LLM%20OR%20%22generative%20agent%22%20OR%20%22generative%20agents%22%20OR%20%22generative%20AI%22%20OR%20GPT%29%29%20AND%20%28%28disruption%20OR%20disruptions%20OR%20resilience%20OR%20resilient%20OR%20resiliency%20OR%20%22road%20closure%22%20OR%20delay%20OR%20delays%20OR%20%22temperature%20abuse%22%29%20OR%20%28rerouting%20OR%20rerouted%20OR%20%22dynamic%20routing%22%20OR%20diversion%20OR%20FEFO%20OR%20%22first%20expired%20first%20out%22%20OR%20%22remaining%20shelf%20life%22%20OR%20%22secondary%20market%22%29%29,publication_year:2019-2026,type:article|review,language:en|es&per_page=50&sort=relevance_score:desc&select=id,doi,display_name,publication_year,primary_location,type,relevance_score
```

### Q4: 589 resultados

Cadena enviada (`title_and_abstract.search`):

```
("large language model" OR "large language models" OR LLM OR "generative agent" OR "generative agents" OR "generative AI" OR GPT) AND "supply chain" AND (decision OR decisions OR agent OR agents)
```

URL exacta consultada:

```
https://api.openalex.org/works?filter=title_and_abstract.search:%28%22large%20language%20model%22%20OR%20%22large%20language%20models%22%20OR%20LLM%20OR%20%22generative%20agent%22%20OR%20%22generative%20agents%22%20OR%20%22generative%20AI%22%20OR%20GPT%29%20AND%20%22supply%20chain%22%20AND%20%28decision%20OR%20decisions%20OR%20agent%20OR%20agents%29,publication_year:2019-2026,type:article|review,language:en|es&per_page=50&sort=relevance_score:desc&select=id,doi,display_name,publication_year,primary_location,type,relevance_score
```

## Limitaciones adicionales

- La relevancia de OpenAlex es la propia del motor, no la de Scopus, así que el orden de los «primeros 50» no es comparable con el protocolo.
- En Q3 y Q4 solo se guardaron 50 de 184 y 589 resultados; el resto no se descargó.
- No se verificó que los registros sean realmente pertinentes. Hay ruido evidente en Q4 (DOI de revistas de otros campos, p. ej. educación) por la ambigüedad de `LLM`, `GPT` y `agent`.
- Los conteos no deben copiarse al diagrama PRISMA ni a un informe como resultado de la revisión sistemática.

## Pendiente (requiere personas)

1. Ejecutar S01–S17 en las bases con acceso institucional y registrarlas en `registro_busquedas.csv`.
2. Deduplicar con Zotero o Rayyan y cribar con dos revisores independientes y κ de Cohen (`protocolo_prisma.md` §5).
3. Si el equipo decide usar IA como apoyo al cribado, tratarla como propuesta y validar una muestra con revisores humanos antes de usarla.
4. Registrar en `protocolo_prisma.md` §11 que esta ejecución usó solo OpenAlex y sus adaptaciones de sintaxis (esta tarea no modificó el protocolo).
