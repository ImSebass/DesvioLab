# Procedimiento para los revisores humanos y las búsquedas en bases institucionales

**Fecha de redacción:** 2026-12-08. **Base:** `protocolo_prisma.md` (v1.0). **Estado:** ningún paso de este documento se ha ejecutado todavía; son instrucciones para el equipo. Lo que ya existe es la búsqueda piloto en OpenAlex (`ejecucion_busquedas_openalex.md`) y un cribado preliminar de un solo revisor automatizado (`cribado_preliminar.md`), que **no cuenta** como cribado PRISMA.

Roles: **R1** y **R2** son los dos revisores independientes del cribado; **R3**, el tercero, resuelve desacuerdos; el docente decide si persisten (protocolo §5). Quien ejecute las búsquedas puede ser cualquiera con acceso institucional, pero **debe registrar** su nombre en `registro_busquedas.csv`.

## 1. Preparación (una vez)

1. Crear un proyecto en **Rayyan** (o Zotero con grupo compartido) llamado «DesvioLab-PRISMA». Activar el modo ciego («blind on») **antes** de importar nada, para que R1 y R2 no vean las decisiones del otro.
2. Acordar por escrito las reglas de lectura de los criterios CI1–CI5 / CE1–CE5 (protocolo §4), con ejemplos de la semilla de este equipo, y fijar las etiquetas de motivo de exclusión: `CE1 tema`, `CE2 método`, `CE3 sin disrupción/respuesta`, `CE4 sin indicadores`, `CE5 publicación`.
3. **No** compartir `cribado_preliminar_openalex.csv` con R1 y R2 antes de que terminen el cribado (se usa solo después, para comparar; ver §6).
4. Decidir, y registrar en la tabla de desviaciones (protocolo §11), si Web of Science se incorpora como base adicional (el protocolo §2 no la nombra; ver §3.2).

## 2. Ejecución de las búsquedas institucionales

Para cada fila S01–S17 de `registro_busquedas.csv`:

1. Entrar a la base con la cuenta institucional.
2. Pegar la **cadena exacta** de §3 (sin retocarla). Si el buscador la rechaza por longitud o por número de operadores, no abreviar a ojo: dividir en subconsultas, registrar cada una como fila nueva en `registro_busquedas.csv` y anotar la desviación en el protocolo §11.
3. Aplicar los filtros del protocolo §2 (años 2019–2026; tipos de documento; idiomas inglés y español).
4. Anotar en el CSV: cadena exacta tal como se ejecutó, **fecha de ejecución**, filtros, número de resultados que informa la base, archivo de exportación y quién la ejecutó. No inventar ni redondear los números.
5. Exportar **todos** los registros (RIS o BibTeX; en Scopus, además CSV con resúmenes) y guardarlos en `docs/01_revision_prisma/exportaciones/` con el nombre `<base>_<Q>_<AAAAMMDD>.ris`. Si la base limita la exportación por lotes (por ejemplo, 2 000 registros), exportar por lotes y anotar cuántos.
6. Google Académico (S17): primeras 200 entradas por cadena, ordenadas por relevancia; registrar la fecha y las cadenas usadas (el protocolo la trata como fuente complementaria).

## 3. Cadenas exactas por base

Los bloques son los de `protocolo_prisma.md` §3.1. Para no equivocarse al copiar, cada cadena se arma con los mismos bloques:

- **B1** `( "system dynamics" OR "stock and flow" OR "causal loop" OR "continuous simulation" )`
- **B2** `( perishable* OR "cold chain" OR "fresh produce" OR "fresh food" OR "agri-food" OR meat OR strawberr* OR lettuce )`
- **B3** `( disruption* OR resilien* OR "road closure" OR delay* OR "temperature abuse" )`
- **B4** `( rerout* OR "dynamic routing" OR diversion OR "FEFO" OR "first expired first out" OR "remaining shelf life" OR "secondary market" )`
- **B5** `( "Industry 5.0" OR "human-in-the-loop" OR "human-machine collaboration" OR "trust in automation" OR "decision support" )`
- **B6** `( "large language model*" OR LLM OR "generative agent*" OR "generative AI" OR GPT )`

Combinaciones: Q1 = B1 AND B2 AND B3; Q2 = B2 AND B3 AND B4; Q3 = B2 AND (B5 OR B6) AND (B3 OR B4); Q4 = B6 AND "supply chain" AND (decision* OR agent*).

### 3.1 Scopus (filas S01–S04; búsqueda avanzada)

Q1:

```
TITLE-ABS-KEY ( ( "system dynamics" OR "stock and flow" OR "causal loop" OR "continuous simulation" ) AND ( perishable* OR "cold chain" OR "fresh produce" OR "fresh food" OR "agri-food" OR meat OR strawberr* OR lettuce ) AND ( disruption* OR resilien* OR "road closure" OR delay* OR "temperature abuse" ) ) AND PUBYEAR > 2018 AND PUBYEAR < 2027 AND ( LIMIT-TO ( LANGUAGE , "English" ) OR LIMIT-TO ( LANGUAGE , "Spanish" ) ) AND ( LIMIT-TO ( DOCTYPE , "ar" ) OR LIMIT-TO ( DOCTYPE , "cp" ) OR LIMIT-TO ( DOCTYPE , "re" ) )
```

Q2:

```
TITLE-ABS-KEY ( ( perishable* OR "cold chain" OR "fresh produce" OR "fresh food" OR "agri-food" OR meat OR strawberr* OR lettuce ) AND ( disruption* OR resilien* OR "road closure" OR delay* OR "temperature abuse" ) AND ( rerout* OR "dynamic routing" OR diversion OR "FEFO" OR "first expired first out" OR "remaining shelf life" OR "secondary market" ) ) AND PUBYEAR > 2018 AND PUBYEAR < 2027 AND ( LIMIT-TO ( LANGUAGE , "English" ) OR LIMIT-TO ( LANGUAGE , "Spanish" ) ) AND ( LIMIT-TO ( DOCTYPE , "ar" ) OR LIMIT-TO ( DOCTYPE , "cp" ) OR LIMIT-TO ( DOCTYPE , "re" ) )
```

Q3:

```
TITLE-ABS-KEY ( ( perishable* OR "cold chain" OR "fresh produce" OR "fresh food" OR "agri-food" OR meat OR strawberr* OR lettuce ) AND ( ( "Industry 5.0" OR "human-in-the-loop" OR "human-machine collaboration" OR "trust in automation" OR "decision support" ) OR ( "large language model*" OR LLM OR "generative agent*" OR "generative AI" OR GPT ) ) AND ( ( disruption* OR resilien* OR "road closure" OR delay* OR "temperature abuse" ) OR ( rerout* OR "dynamic routing" OR diversion OR "FEFO" OR "first expired first out" OR "remaining shelf life" OR "secondary market" ) ) ) AND PUBYEAR > 2018 AND PUBYEAR < 2027 AND ( LIMIT-TO ( LANGUAGE , "English" ) OR LIMIT-TO ( LANGUAGE , "Spanish" ) ) AND ( LIMIT-TO ( DOCTYPE , "ar" ) OR LIMIT-TO ( DOCTYPE , "cp" ) OR LIMIT-TO ( DOCTYPE , "re" ) )
```

Q4:

```
TITLE-ABS-KEY ( ( "large language model*" OR LLM OR "generative agent*" OR "generative AI" OR GPT ) AND "supply chain" AND ( decision* OR agent* ) ) AND PUBYEAR > 2018 AND PUBYEAR < 2027 AND ( LIMIT-TO ( LANGUAGE , "English" ) OR LIMIT-TO ( LANGUAGE , "Spanish" ) ) AND ( LIMIT-TO ( DOCTYPE , "ar" ) OR LIMIT-TO ( DOCTYPE , "cp" ) OR LIMIT-TO ( DOCTYPE , "re" ) )
```

Nota: `TITLE-ABS-KEY` incluye título, resumen y palabras clave (de autor e indexadas); es más amplio que el campo usado en la búsqueda piloto de OpenAlex, así que se esperan más resultados que los 853 de allí.

### 3.2 Web of Science Core Collection (búsqueda avanzada)

Web of Science no está en la lista de bases del protocolo §2; si se incorpora, anotarlo como desviación (§1, paso 4). Sintaxis adaptada: `TS=` (tema: título, resumen, palabras clave del autor y Keywords Plus, un campo algo más amplio que `TITLE-ABS-KEY`), `PY=` (año), `LA=` (idioma) y `DT=` (tipo). Las comillas y el comodín `*` se usan igual.

Q1:

```
TS=(("system dynamics" OR "stock and flow" OR "causal loop" OR "continuous simulation") AND (perishable* OR "cold chain" OR "fresh produce" OR "fresh food" OR "agri-food" OR meat OR strawberr* OR lettuce) AND (disruption* OR resilien* OR "road closure" OR delay* OR "temperature abuse")) AND PY=(2019-2026) AND LA=(English OR Spanish) AND DT=(Article OR Review OR "Proceedings Paper")
```

Q2:

```
TS=((perishable* OR "cold chain" OR "fresh produce" OR "fresh food" OR "agri-food" OR meat OR strawberr* OR lettuce) AND (disruption* OR resilien* OR "road closure" OR delay* OR "temperature abuse") AND (rerout* OR "dynamic routing" OR diversion OR "FEFO" OR "first expired first out" OR "remaining shelf life" OR "secondary market")) AND PY=(2019-2026) AND LA=(English OR Spanish) AND DT=(Article OR Review OR "Proceedings Paper")
```

Q3:

```
TS=((perishable* OR "cold chain" OR "fresh produce" OR "fresh food" OR "agri-food" OR meat OR strawberr* OR lettuce) AND (("Industry 5.0" OR "human-in-the-loop" OR "human-machine collaboration" OR "trust in automation" OR "decision support") OR ("large language model*" OR LLM OR "generative agent*" OR "generative AI" OR GPT)) AND ((disruption* OR resilien* OR "road closure" OR delay* OR "temperature abuse") OR (rerout* OR "dynamic routing" OR diversion OR "FEFO" OR "first expired first out" OR "remaining shelf life" OR "secondary market"))) AND PY=(2019-2026) AND LA=(English OR Spanish) AND DT=(Article OR Review OR "Proceedings Paper")
```

Q4:

```
TS=(("large language model*" OR LLM OR "generative agent*" OR "generative AI" OR GPT) AND "supply chain" AND (decision* OR agent*)) AND PY=(2019-2026) AND LA=(English OR Spanish) AND DT=(Article OR Review OR "Proceedings Paper")
```

Si WoS no se usa, omitir §3.2; las filas S01–S17 del registro no incluyen WoS y habría que añadir cuatro (S18–S21) antes de ejecutarlo.

### 3.3 ScienceDirect, IEEE Xplore y SpringerLink (filas S05–S16)

Usar los mismos bloques en el campo de título, resumen y palabras clave (ScienceDirect), «All metadata» (IEEE Xplore) o texto con filtro de disciplina (SpringerLink), con los filtros del protocolo §2. **Comprobar en cada buscador** si admite el comodín `*`, las comillas y cuántos operadores booleanos permite; esos límites cambian y **no** se afirman aquí. Si una cadena se rechaza, dividirla (por ejemplo, un bloque B2 por término) y registrar cada subconsulta y la desviación. Guardar siempre la cadena tal como el buscador la aceptó.

## 4. Deduplicación

1. Importar todas las exportaciones (RIS/BibTeX/CSV) a Zotero o a Rayyan.
2. Ejecutar la detección de duplicados por **DOI** y luego por **título + año** (protocolo §5, paso 1). Revisar a mano los pares que el programa marca como «posibles» antes de fusionar (algunas revistas publican versiones distintas con el mismo título).
3. Anotar el número de duplicados eliminados, por base si se puede, y exportar el informe de deduplicación. Ese número va en la caja «Duplicados» del diagrama (`diagrama_flujo_prisma.md`).
4. Incluir en el conjunto los 176 registros únicos de OpenAlex (`cribado_preliminar_openalex.csv`) **sin** las columnas de decisión preliminar, para que se dedupliquen junto con las demás bases. Para completar la muestra de Q3 y Q4 (673 registros no descargados), repetir la consulta en OpenAlex con paginación por cursor (`cursor=*`, `per_page=200`) y registrar la fecha, porque los números de OpenAlex cambian con el tiempo.

## 5. Cribado por título y resumen (R1 y R2, independientes)

1. **Piloto de calibración.** Sacar una muestra aleatoria de 50 registros y que R1 y R2 los criben en ciego con las etiquetas *incluir / excluir / dudoso* y, si excluyen, el criterio (CE1–CE5).
2. Calcular **κ de Cohen** sobre esa muestra. Fórmula: κ = (p_o − p_e) / (1 − p_e), con p_o la proporción de acuerdo observada y p_e la esperada por azar a partir de las frecuencias de cada revisor (matriz 3 × 3 de las tres etiquetas). Escribir el cálculo y la tabla de contingencia en una hoja del piloto.
3. Si **κ < 0,6**, refinar la redacción de los criterios con ejemplos, repetir el piloto con otros 50 registros y solo entonces pasar al cribado completo. Anotar el cambio en el protocolo §11.
4. **Cribado completo**: R1 y R2 criban todo el conjunto deduplicado, en ciego, sin consultar herramientas de IA para decidir.
5. **Desacuerdos.** Terminado el cribado, desbloquear (modo «blind off»). Resolver cada desacuerdo y cada «dudoso» por consenso entre R1 y R2; si persiste, decide R3 y, en última instancia, el docente. Registrar la decisión final y su motivo en `registro_texto_completo.csv` para lo que pase a texto completo.
6. Anotar: registros cribados, excluidos (por criterio), pasan a texto completo, y el κ del piloto. Son las cajas «Cribados», «Excluidos» y κ del diagrama.

## 6. Qué hacer con el cribado preliminar de OpenAlex

- Después de que R1 y R2 terminen y se resuelvan los desacuerdos, comparar su decisión final con `decision_preliminar` para los 176 registros: porcentaje de acuerdo y κ entre el cribado asistido y el humano. Esto dice cuánto pudo ayudar (o no) y **debe reportarse** si el cribado asistido se menciona en el artículo (declaración de uso de IA, PRISMA 2020 ítem sobre herramientas de automatización).
- Si el acuerdo es bajo, descartar el cribado asistido; si el equipo decide usarlo en el futuro, hacerlo solo como segunda lectura y con muestra validada por humanos, nunca como sustituto de R2.

## 7. Texto completo (R1 y R2)

1. Buscar el PDF de cada informe que pasó el cribado; registrar los **no recuperados** (y por qué) en `registro_texto_completo.csv`. Intentar primero la biblioteca de la universidad y los repositorios de acceso abierto; solicitar por préstamo interbibliotecario lo que falte.
2. Evaluar cada informe con la lista CI1–CI5 / CE1–CE5, por separado y en ciego. Registrar la decisión y el **motivo principal de exclusión** (uno solo) en `registro_texto_completo.csv` (columnas `decision_1`, `motivo_1`, `decision_2`, `motivo_2`, `decision_final`, `motivo_final`).
3. Resolver desacuerdos como en §5. Los estudios con `decision_final = incluir` pasan a extracción.
4. **Bola de nieve** (referencias de los incluidos y citas posteriores) con el mismo procedimiento; contarlos como «otros métodos» en el diagrama.

## 8. Extracción y calidad

1. Un integrante extrae en `matriz_extraccion.csv` y otro **verifica el 100 %** de los registros; las discrepancias van en `notas_verificacion` (protocolo §6). Las filas `P01`–`P0x` precargadas de la propuesta siguen en estado `precargado_propuesta` hasta verificarlas con el texto completo.
2. Evaluar la calidad con la lista Q1–Q6 del protocolo §7 (0, 1 o 2 por ítem) y, para estudios empíricos de confianza, con MMAT 2018. La calidad no excluye estudios; se reporta en la síntesis.
3. Si un estudio aporta mejores datos cinéticos que los de `CLAUDE.md` §4, no se cambia el parámetro directamente: se propone y se decide con el docente, y el cambio queda en `CLAUDE.md` §11.

## 9. Cierre del diagrama PRISMA

Con los números de las secciones 2 a 7, llenar `diagrama_flujo_prisma.md` caja por caja. Si el diagrama final se publica, incluir la lista de verificación PRISMA 2020 completa y declarar: bases consultadas (con fecha de cada búsqueda), la búsqueda piloto en OpenAlex, el uso (y la validación) del cribado asistido y las desviaciones del protocolo.

## 10. Lista de verificación de lo pendiente

| Paso | Responsable | Hecho |
|---|---|---|
| Crear proyecto Rayyan en ciego y acordar criterios | R1, R2 | No |
| Ejecutar S01–S17 con las cadenas de §3 y registrarlas | Quien tenga acceso | No |
| Decidir si se incluye Web of Science | Equipo y docente | No |
| Completar Q3 y Q4 de OpenAlex (673 sin descargar) | Cualquiera | No |
| Deduplicar (DOI y título + año) | R1 o R2 | No (solo OpenAlex, automático, 4 duplicados) |
| Piloto de 50 y κ ≥ 0,6 | R1, R2 | No |
| Cribado completo en ciego y resolución | R1, R2, R3, docente | No |
| Texto completo, motivos de exclusión y bola de nieve | R1, R2 | No |
| Extracción verificada al 100 % y calidad Q1–Q6 | Equipo | No |
| Comparar con el cribado preliminar y declarar el uso de IA | R1, R2 | No |
| Diagrama PRISMA 2020 y lista de verificación | Equipo | No |
