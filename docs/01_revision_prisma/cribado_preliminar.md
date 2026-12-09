# Cribado preliminar asistido de los resultados de OpenAlex

**Fecha:** 2026-12-08. **Archivo de decisiones:** `cribado_preliminar_openalex.csv` (176 filas). **Entrada:** `resultados_openalex.csv` (180 filas; búsquedas Q1–Q4 de `ejecucion_busquedas_openalex.md`).

> **Advertencia de uso (leer primero).** Este cribado lo hizo **un solo revisor, un modelo de lenguaje** (Claude), leyendo el título y, cuando OpenAlex lo tiene, el resumen. **No es el cribado de PRISMA 2020 del protocolo** (`protocolo_prisma.md` §5): no hay dos revisores humanos independientes y ciegos, no hay piloto de 50 registros ni κ de Cohen, y no se resolvieron desacuerdos. Sus decisiones son **propuestas** que los revisores humanos deben validar. No sustituye ni acorta el procedimiento de `procedimiento_revisores_humanos.md`. Las cifras de aquí **no** deben copiarse al informe como «estudios incluidos».

## 1. Qué se hizo, paso a paso

1. **Deduplicación.** Sobre las 180 filas: se eliminaron 3 repeticiones por DOI (`10.1007/s12008-026-02582-w`, `10.5281/zenodo.18408966`, `10.5863/1551-6776-29.2.200`, en las que queda la primera aparición) y 1 por título normalizado (minúsculas, sin tildes ni signos, espacios colapsados: «Evaluating large language models for complex supply chain optimisation: a focus on routing problems», dos identificadores OpenAlex sin DOI). Quedan **176 registros únicos**. Esto mejora la deduplicación solo por DOI de `ejecucion_busquedas_openalex.md` (177), pero sigue siendo automática y limitada a los 180 guardados.
2. **Resúmenes.** Se pidieron a OpenAlex (`filter=openalex_id:…`, campo `abstract_inverted_index`, reconstruido en texto). Hay resumen para **153 de 176**; los otros **23** se cribaron solo por título y quedan marcados con `resumen_disponible = no` y confianza baja o media.
3. **Criterios.** Los del protocolo §4 (CI1–CI5 / CE1–CE5), sin cambiar nada: CE1 tema (cadena de perecederos), CE2 método (modelo cuantitativo, simulación, optimización o estudio empírico de confianza; revisión con método explícito), CE3 disrupción o estrategia de respuesta, CE4 indicadores de resultado, CE5 publicación (arbitrada, 2019–2026; sin preprints ni repositorios sin revisión, salvo B6). Para Q4 se aplicó la excepción de CE1 (estudios metodológicos de LLM en cadenas de suministro, aunque no traten perecederos).
4. **Decisión por registro**, con tres valores y un motivo en lenguaje llano:
   - `incluir_provisional`: parece cumplir CI1–CI4 con el título y el resumen; **no** significa incluido, solo que pasa a texto completo.
   - `dudoso`: falta información (sin resumen, método poco claro) o es un caso límite; pasa a la fase de revisión humana, como lo pide el protocolo para los «dudosos».
   - `excluir`: incumple claramente un criterio. Se anota el criterio (`CE1`…`CE5`) y la razón. Cuando falla más de uno, se listan los más claros. Los motivos «Fuera de tema» son coincidencias por palabras sueltas del buscador (por ejemplo, «diversion» en urología o «meat» en cirugía).
5. **Confianza del cribado** (`alta`/`media`/`baja`): `alta` para las exclusiones evidentes y las inclusiones muy cercanas al proyecto; `baja` cuando no había resumen o el título es ambiguo.
6. Todas las filas llevan `validacion_humana = pendiente`.

## 2. Resultados del cribado preliminar

| Decisión | Registros | Con resumen | Solo título |
|---|---|---|---|
| `incluir_provisional` | 26 | 26 | 0 |
| `dudoso` | 50 | 35 | 15 |
| `excluir` | 100 | 92 | 8 |
| **Total** | **176** | 153 | 23 |

Por búsqueda de **primera aparición** (los duplicados se cuentan en la primera búsqueda): Q1 35 registros (9 incluir provisional, 5 dudosos, 21 excluidos), Q2 44 (2, 11, 31), Q3 49 (7, 14, 28), Q4 48 (8, 20, 20). Los excluidos se reparten, por criterio (un registro puede citar dos), en CE1 66, CE3 32, CE2 22 y CE5 5; CE4 no se usó como único motivo, porque con título y resumen casi nunca se puede juzgar si hay indicadores de resultado.

Lectura cualitativa (no es una conclusión de la revisión):

- Q1 y Q2 contienen pocos estudios de DS o simulación sobre perecederos con disrupción (11 propuestos), con ruido de medicina («diversion»), cirugía y ganadería por coincidencia de términos.
- Los estudios más cercanos al proyecto en esta muestra son el de redirección de envíos cárnicos por vida útil remanente (n.º 45) y el de apoyo a la decisión con IoT y reruteo de fruta (n.º 122); ambos son candidatos a revisar primero.
- Q4 mezcla muchos estudios de LLM en cadenas de suministro sin perecederos; solo 8 se propusieron por su interés metodológico (LLM como decisor, humano–IA o simulación con disrupciones).
- Varios `dudoso` son candidatos a **fuente de parámetros o de calidad en tránsito**, no estudios de la síntesis (por ejemplo, vida útil de carne al vacío, n.º 63, y simulación del contenedor refrigerado, n.º 67).

## 3. Registros propuestos para texto completo (`incluir_provisional`)

| n | Título | Año | DOI | Búsqueda |
|---|---|---|---|---|
| 1 | Managing a Sustainable and Resilient Perishable Food Supply Chain (PFSC) after an Outbreak | 2020 | 10.3390/su12125004 | Q1 |
| 2 | System dynamics model for improving the robustness of a fresh agri-food supply chain to disruptions | 2023 | 10.1007/s12351-023-00769-7 | Q1 |
| 3 | Towards a More Resilient and Cost-efficient Fresh Agri-food Supply Chain: A Collaborative Optimization via System Dynamics Methodology | 2026 | 10.21078/jssi-2025-0009 | Q1 |
| 4 | RFID-enabled traceability for perishables: evidence from a system dynamics–Taguchi study | 2026 | 10.1007/s12008-026-02582-w | Q1|Q2 |
| 5 | Disruption and Recovery Strategies for Fresh Agricultural Product Supply Chains under Extreme Heat: A System Dynamics Study | 2026 | 10.54097/zybbav37 | Q1 |
| 6 | Institutional frictions as drivers of food loss: a system dynamics simulation of the Sino-Kazakhstan agri-food corridor | 2026 | 10.1108/jadee-03-2026-0208 | Q1 |
| 7 | Dynamic evaluation of distribution channels in a fresh food supply chain from a sustainability and resilience approach | 2024 | 10.1016/j.aej.2024.06.091 | Q1 |
| 10 | Dynamic System Analysis of Vannamei Shrimp Supply Chain: Evaluation of Distribution Delays in Cold Chain Logistics at Exporting Companies | 2025 | sin DOI | Q1 |
| 18 | Partial Disruptions and Recovery Strategies in Vegetable Supply Chains under Heavy Rainfall: The Role of Irrational Purchasing Decisions | 2026 | 10.54097/pnzb8x53 | Q1 |
| 36 | Building “First Expire, First Out” models to predict food losses at retail due to cold chain disruption in the last mile | 2022 | 10.3389/fsufs.2022.1018807 | Q2 |
| 45 | Risk Mitigation in a Meat Supply Chain with Options of Redirection | 2020 | 10.3390/su12208690 | Q2 |
| 80 | Generative AI and Blockchain-Integrated Multi-Agent Framework for Resilient and Sustainable Fruit Cold-Chain Logistics | 2025 | 10.3390/foods14173004 | Q3 |
| 82 | Cold-Chain Resilience for Perishable Dairy: A Simulation-Based Sourcing, Inventory, and Location Decisions | 2026 | 10.65069/jessd21202618 | Q3 |
| 87 | A predictive–prescriptive analytics framework for resilient institutional food supply chains under climate disruptions | 2026 | 10.1016/j.dajour.2026.100759 | Q3 |
| 90 | Incorporating industry 5.0 into the agri-food supply chain: a systematic literature network analysis of sustainability, resilience, human-centricity, and implementation barriers | 2026 | 10.1016/j.clscn.2026.100347 | Q3 |
| 92 | Artificial Intelligence for Agri-Food Supply Chain Resilience: A Systematic Review of Forecasting, Traceability, Risk Detection, and Decision Support | 2025 | 10.68159/d012425876 | Q3 |
| 102 | Digital Twin (DT)-Driven Real-Time Optimization and Resilience Framework for Perishable Supply Chains Using MIP and Agile Quality Tools | 2026 | 10.17270/j.log.001323 | Q3 |
| 122 | Internet of Things based Decision Support System for Green Logistics | 2022 | 10.3390/su142214756 | Q3 |
| 130 | Leveraging large language models to enhance multi-agent risk assessment in supply chain networks | 2026 | 10.1080/00207543.2026.2619562 | Q4 |
| 132 | Agentic LLMs in the supply chain: towards autonomous multi-agent consensus-seeking | 2025 | 10.1080/00207543.2025.2604311 | Q4 |
| 133 | The Role of Large Language Models in Supply-Chain Decisions: A Systematic Review and Research Agenda | 2026 | 10.3390/systems14111478 | Q4 |
| 137 | Assessing Large Language Models for Decision Support in Novel Circular Supply Chains: A Case of Hotel Linen | 2026 | 10.1109/tem.2026.3667718 | Q4 |
| 141 | Policy Shocks, Agent Adaptation, and Resilience Reconstruction in Nickel Supply Chains: A Large-Language-Model-Empowered Agent-Based Simulation | 2026 | 10.3390/su18136761 | Q4 |
| 144 | Large Language Models for Intelligent Decision Support in Inventory and Supply Chain Operations: A Systematic Literature Review | 2026 | 10.63158/journalisi.v8i2.1540 | Q4 |
| 145 | Large language models in supply chain management: a systematic literature review and application framework | 2026 | 10.1080/00207543.2026.2641103 | Q4 |
| 146 | Inventory optimization under supply chain disruptions: Leveraging large language models for human-AI collaborative decision-making | 2026 | 10.1007/s44443-025-00458-9 | Q4 |

## 4. Números del diagrama de flujo PRISMA 2020 para lo que realmente se hizo

Estos son los valores que pueden llenarse **hoy** (todo lo demás sigue `pendiente`). El diagrama oficial, `diagrama_flujo_prisma.md`, no se modificó (sigue siendo una plantilla): copiar a él solo cuando el equipo decida cómo reportar la ejecución parcial.

| Caja PRISMA 2020 | Valor | Estado y salvedad |
|---|---|---|
| Registros identificados: OpenAlex | 853 (Q1 35, Q2 45, Q3 184, Q4 589; `meta.count` de la API el 2026-12-08) | Real, pero **se descargaron 180** (todos los de Q1 y Q2 y los 50 primeros de Q3 y Q4); 673 no se recuperaron |
| Registros identificados: Scopus, ScienceDirect, IEEE Xplore, SpringerLink, Web of Science | pendiente | Requieren acceso institucional (`procedimiento_revisores_humanos.md`, §3) |
| Registros identificados: Google Académico y bola de nieve | pendiente | No ejecutados |
| Duplicados eliminados antes del cribado | 4 (de las 180 filas descargadas) | Automático (DOI y título normalizado); la deduplicación del total multi-base queda pendiente |
| Eliminados por herramientas de automatización | 0 | No se usó ninguna herramienta para filtrar; el cribado preliminar de abajo no está validado, así que no se declara aquí como exclusión PRISMA |
| Registros cribados (título y resumen) | **176 en el cribado preliminar asistido** | **No es el cribado PRISMA.** Cribado PRISMA (dos revisores humanos): pendiente |
| Registros excluidos en el cribado | 100 (preliminar, propuesta) | Pendiente de validación humana |
| Registros que pasan a texto completo | 76 (26 `incluir_provisional` más 50 `dudoso`) | Propuesta; no se buscó ningún texto completo |
| Informes no recuperados | pendiente | — |
| Informes evaluados para elegibilidad | pendiente | — |
| Informes excluidos con motivos (CE1–CE5) | pendiente | — |
| Estudios incluidos | pendiente | No hay ningún estudio «incluido» todavía |
| κ de Cohen | pendiente | Requiere dos revisores humanos; ver `procedimiento_revisores_humanos.md` §4 |

## 5. Límites del cribado preliminar

- **Un solo revisor automatizado**: sin ciego, sin segundo juicio, sin consenso. Los criterios se aplicaron con una lectura rápida del título y el resumen; un revisor humano puede decidir distinto, sobre todo en los 50 `dudoso`.
- **23 registros sin resumen** se cribaron por título.
- **Muestra truncada**: solo se vieron 180 de 853 resultados (Q3 y Q4 incompletos) y OpenAlex no equivale a Scopus: la cobertura y la relevancia son otras (`ejecucion_busquedas_openalex.md`).
- **Revistas de baja visibilidad**: la política de CE5 (revisión por pares) no se pudo comprobar para todas las revistas; algunas parecen publicaciones de baja exigencia y se marcaron con confianza `baja` o `media`. Verificar la indexación de la revista antes de aceptar.
- **Algunos estudios de LLM sin perecederos** se propusieron por la excepción de Q4; si el equipo decide que no aplica a su pregunta, deben pasar a `excluir`.
- No se hicieron comprobaciones de retractaciones ni de fecha de publicación más allá del año que informa OpenAlex.
