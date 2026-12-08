# Verificación de referencias (hallazgo H-13)

**Fecha de consulta:** 2026-12-08. **Método:** consulta automatizada a las API públicas de Crossref (`https://api.crossref.org/works/{doi}` y `/works?query.bibliographic=…`), OpenAlex (`https://api.openalex.org/works/doi:{doi}` y `?search=`) y, para un DOI sin registro en Crossref, DataCite. Cabecera `User-Agent: DesvioLab-verificacion/1.0` (sin datos personales). Total: ~50 peticiones, 1 s entre ellas.

**Alcance y límites (leer antes de usar la tabla).**

- «VERIFICADA» significa que el DOI (o la búsqueda bibliográfica) devuelve una obra cuyos autores, año, revista, volumen, número y páginas coinciden con la entrada de `referencias.md`. **No** significa que la obra respalde el valor de un parámetro del modelo: eso se trata aparte en la sección 2.
- Solo se compararon metadatos de Crossref/OpenAlex. No se leyó ningún texto completo.
- Los libros, normas, leyes, prensa y documentos internos se marcaron `NO_CONSULTADA` cuando no hay un registro bibliográfico estándar al que consultar (solo se intentó OpenAlex en los casos indicados). `NO_CONSULTADA` no es un hallazgo negativo.
- Esta verificación **no modifica** `referencias.md`. Las discrepancias quedan para que el equipo decida cómo corregir la entrada.

## 1. Resultado por referencia

Estados: VERIFICADA / DISCREPANCIA / NO_ENCONTRADA / NO_CONSULTADA.

| Referencia (como está en `referencias.md`) | Estado | DOI encontrado | Datos según Crossref/OpenAlex | Discrepancias | URL consultada |
|---|---|---|---|---|---|
| Barlas (1996), *System Dynamics Review, 12*(3), 183–210 | VERIFICADA | 10.1002/(SICI)1099-1727(199623)12:3<183::AID-SDR103>3.0.CO;2-4 | Mismo título, autor, 1996, vol. 12(3), 183–210 | Ninguna. Resuelve el «verificar» (la revista sí asigna DOI, que no figura en la entrada) | `https://api.crossref.org/works?rows=3&query.bibliographic=Barlas Formal aspects…` |
| Benavides et al. (2018), *Adv. J. Food Sci. Technol., 15*(SPL), 77–82 | VERIFICADA | 10.19026/ajfst.15.5875 | 4 autores; 2018; vol. 15, núm. SPL; 77–82 | Ninguna de fondo (Crossref escribe «Ceron» sin tilde en el apellido) | `https://api.crossref.org/works/10.19026/ajfst.15.5875` |
| Breque et al. (2021), Comisión Europea, *Industry 5.0* | NO_ENCONTRADA en Crossref y DataCite | 10.2777/308407 (el de la entrada; **no confirmado**) | Crossref y DataCite responden 404 para ese DOI | El prefijo 10.2777 pertenece a la Oficina de Publicaciones de la UE, cuyo registro no está en las API consultadas. No se pudo confirmar ni refutar el DOI | `https://api.crossref.org/works/10.2777/308407`; `https://api.datacite.org/dois/10.2777/308407` |
| Bruneau et al. (2003), *Earthquake Spectra, 19*(4), 733–752 | VERIFICADA | 10.1193/1.1623497 | 10 autores; 2003; 19(4); 733–752 | Ninguna | `https://api.crossref.org/works/10.1193/1.1623497` |
| Chichi y Mamad (2025), *Continuity & Resilience Review, 8*(1), 75–109 | VERIFICADA | 10.1108/CRR-05-2025-0014 | Chichi, O.; Mamad, M.; 2025; vol. 8, núm. 1; 75–109 | Ninguna: resuelve el «verificar» (volumen, número y páginas confirmados) | `https://api.crossref.org/works/10.1108/CRR-05-2025-0014` |
| Cimellaro et al. (2010), *Engineering Structures, 32*, 3639–3649 | VERIFICADA | 10.1016/j.engstruct.2010.08.008 | 3 autores; 2010; vol. 32, **núm. 11**; 3639–3649 | Falta el número 11 en la entrada (opcional en APA 7 si hay paginación continua); resuelve el «verificar» | `https://api.crossref.org/works/10.1016/j.engstruct.2010.08.008` |
| Congreso de la República (2019), Ley 1990 de 2019 | NO_CONSULTADA | — | — | Norma colombiana; no está en Crossref. Falta fuente oficial (Diario Oficial/Secretaría del Senado) | — |
| DNP (2024), noticia de 19-dic-2024 | NO_CONSULTADA | — | — | Página web; no verificada su vigencia | — |
| El Tiempo (2023), noticia de 21-feb-2023 | NO_CONSULTADA | — | — | Página web; no verificada su vigencia | — |
| Esteso et al. (2023), *Operational Research, 23*(2), Art. 28 | VERIFICADA | 10.1007/s12351-023-00769-7 | 4 autores; 2023; 23(2); número de artículo 28 | Ninguna | `https://api.crossref.org/works/10.1007/s12351-023-00769-7` |
| Forrester (1961), *Industrial dynamics*, MIT Press | NO_CONSULTADA | — | Libro sin DOI. Búsqueda en OpenAlex (año 1961) no devolvió la obra | — | `https://api.openalex.org/works?search=Industrial dynamics Forrester&filter=publication_year:1961` |
| Hernández-Sampieri y Mendoza (2018), McGraw-Hill | NO_CONSULTADA | — | Libro | — | — |
| Jedermann et al. (2014), *Phil. Trans. R. Soc. A, 372*(2017), Art. 20130302 | VERIFICADA | 10.1098/rsta.2013.0302 | 4 autores; 2014; 372(2017); 20130302 | Ninguna | `https://api.crossref.org/works/10.1098/rsta.2013.0302` |
| Labuza (1984), *J. Chem. Educ., 61*(4), 348–358 | VERIFICADA (paginación parcial) | 10.1021/ed061p348 | Autor único; 1984; 61(4); Crossref registra solo la página inicial «348» | La página final 358 no la confirma Crossref; contrastar con la revista | `https://api.crossref.org/works/10.1021/ed061p348` |
| Lee y See (2004), *Human Factors, 46*(1), 50–80 | VERIFICADA | 10.1518/hfes.46.1.50_30392 | 2 autores; 2004; 46(1); 50–80 | Ninguna | `https://api.crossref.org/works/10.1518/hfes.46.1.50_30392` |
| Limbo et al. (2010), *Meat Science, 84*(1), 129–136 | VERIFICADA | **10.1016/j.meatsci.2009.08.035** (la entrada no lo trae) | 5 autores; Crossref 2010; 84(1); 129–136 (OpenAlex indica 2009, publicación en línea) | Ninguna de fondo; **falta el DOI** en la entrada (resuelve el «verificar») | `https://api.crossref.org/works?rows=3&query.bibliographic=Limbo Torri Sinelli…` |
| Mao et al. (2026), *Trends in Food Science & Technology* | DISCREPANCIA | **10.1016/j.tifs.2026.105817** (la entrada no lo trae) | **4 autores:** Mao, Y.; Zhang, M.; **Law, C. L.**; Rui, L. Vol. 174, art. 105817, agosto 2026 | La entrada lista 3 autores (Mao, Zhang, Rui) y omite a **Law**. Faltan volumen (174), número de artículo (105817) y DOI | `https://api.crossref.org/works/10.1016/j.tifs.2026.105817` |
| Ministerio de Salud (2013), Resolución 2674 | NO_CONSULTADA | — | — | Norma; falta fuente oficial | — |
| Ministerio de Transporte (2004), Resolución 2505 | NO_CONSULTADA | — | — | Norma; falta fuente oficial | — |
| ISO 22000:2018 | NO_CONSULTADA | — | Norma de pago | — | — |
| Page et al. (2021), *BMJ, 372*, Art. n71 | DISCREPANCIA (menor) | 10.1136/bmj.n71 | **26 autores**; 2021; BMJ; artículo n71 | Lista de autores abreviada en la entrada (ya anotado en «verificar»): APA 7 pide los 19 primeros, «…» y el último (Moher). Crossref no devuelve volumen en el registro | `https://api.crossref.org/works/10.1136/bmj.n71` |
| Paredes Rodríguez y Salazar Ramos (2017), *Revista EIA, 14*(27), 43–62 | VERIFICADA | 10.24050/reia.v14i27.865 | 2 autores; 2017; 14(27); 43–62 | Ninguna | `https://api.crossref.org/works/10.24050/reia.v14i27.865` |
| Parasuraman y Riley (1997), *Human Factors, 39*(2), 230–253 | VERIFICADA | 10.1518/001872097778543886 | 2 autores; 1997; 39(2); 230–253 | Ninguna | `https://api.crossref.org/works/10.1518/001872097778543886` |
| Parasuraman et al. (2000), *IEEE Trans. SMC-A, 30*(3), 286–297 | VERIFICADA | 10.1109/3468.844354 | 3 autores; 2000; 30(3); 286–297 | Ninguna | `https://api.crossref.org/works/10.1109/3468.844354` |
| Park et al. (2023), UIST ’23 | VERIFICADA | 10.1145/3586183.3606763 | 6 autores; 2023; actas UIST; págs. 1–22 | La entrada no da páginas (1–22); opcional | `https://api.crossref.org/works/10.1145/3586183.3606763` |
| Ponomarov y Holcomb (2009), *Int. J. Logist. Manag., 20*(1), 124–143 | VERIFICADA | 10.1108/09574090910954873 | 2 autores; 2009; 20(1); 124–143 | Ninguna | `https://api.crossref.org/works/10.1108/09574090910954873` |
| Quan y Liu (2025), *InvAgent*, AAAI 2025 Workshop | DISCREPANCIA | 10.48550/arXiv.2407.11384 (preprint) | OpenAlex: preprint arXiv, **2024**, Quan, Y. y Liu, Z.; sin DOI de actas en Crossref | El año del preprint es 2024; la entrada dice 2025 por el taller. No se encontró registro de las actas del taller. Confirmar con el sitio del taller si se cita como ponencia | `https://api.openalex.org/works?search=InvAgent large language model multi-agent…` |
| Semillero GIDAC (2026), documento de ajustes metodológicos | NO_CONSULTADA | — | Documento interno | — | — |
| Sterman (2000), *Business dynamics* | NO_CONSULTADA | — | Libro. OpenAlex lo registra como «System Dynamics: Systems Thinking and Modeling for a Complex World», 2002, sin DOI (otra manifestación); no sirve para confirmar año 2000 | Confirmar año y editorial con el libro (Irwin/McGraw-Hill, 2000) | `https://api.openalex.org/works?search=Business dynamics … Sterman` |
| Torres-Sánchez et al. (2020), *Sensors, 20*(7), Art. 1860 | VERIFICADA | 10.3390/s20071860 | 5 autores; 2020; 20(7); 1860 | Ninguna | `https://api.crossref.org/works/10.3390/s20071860` |
| Vanguardia (2024), noticia de 12-nov-2024 | NO_CONSULTADA | — | — | Página web | — |
| Yan et al. (2015), *Journal of Refrigeration, 36*(5), 37–42 | NO_ENCONTRADA | 10.3969/j.issn.0253-4339.2015.05.037 (el de la entrada; **no confirmado**) | Crossref 404 y OpenAlex 404 para ese DOI | No se pudo confirmar la existencia ni los metadatos (autores, título original en chino). Los DOI con prefijo 10.3969 los registra otra agencia (no Crossref); verificar en el sitio de la revista (制冷学报) | `https://api.crossref.org/works/10.3969/j.issn.0253-4339.2015.05.037`; `https://api.openalex.org/works/doi:10.3969/j.issn.0253-4339.2015.05.037` |
| Yimenu et al. (2019), *Poultry Science, 98*(12), 6921–6930 | VERIFICADA | 10.3382/ps/pez461 | 5 autores; 2019; 98(12); 6921–6930 | Ninguna | `https://api.crossref.org/works/10.3382/ps/pez461` |
| Zomer y Bhoraskar (2021), informe TNO D2.1 | VERIFICADA parcialmente (existe en OpenAlex) | — (OpenAlex W7132126336 sin DOI) | OpenAlex: «D2.1 Business models, business and use cases of IoT-enabled QCL of perishables», 2021, G. R. Zomer y A. Bhoraskar | Sin DOI ni URL; el número «TNO 2021 P12076» no se pudo contrastar | `https://api.openalex.org/works?search=D2.1 Business models… QCL of perishables` |

**Recuento (34 entradas):** VERIFICADA 18 (16 plenas, más Labuza con paginación parcial y Zomer solo en OpenAlex); DISCREPANCIA 3 (Mao et al., Page et al., Quan y Liu); NO_ENCONTRADA 2 (Breque et al. y Yan et al.: el DOI de la entrada no responde en las API consultadas); NO_CONSULTADA 11 (normas, leyes, prensa, libros, ISO y documento interno).

Nota sobre Page et al.: Crossref devuelve 26 autores y el último es D. Moher, de modo que la lista abreviada de la entrada es coherente con el original; la discrepancia es solo de formato APA 7 (19 primeros autores, «…» y el último).

## 2. «La referencia existe» frente a «respalda el parámetro»

Los parámetros cinéticos de `CLAUDE.md` §4 son los que gobiernan todos los resultados. Con los resúmenes accesibles en OpenAlex **no es posible** comprobar Ea ni k_ref salvo en el caso de la fresa (Benavides). Todos requieren texto completo.

| Producto / fuente | Parámetro del modelo | ¿Existe? | ¿Se puede comprobar con resumen/metadatos? | Estado |
|---|---|---|---|---|
| Fresa, Yan et al. (2015) | Ea = 36,7 kJ/mol; k_ref = 0,0040 h⁻¹; vida útil 7,2 d (9 d a 0 °C, 3 d a 20 °C) | No confirmada (DOI sin respuesta, §1) | No | **Respaldo pendiente de texto completo** (y de localizar el artículo) |
| Fresa, Benavides et al. (2018) | Ea «coherente con 32,14 kJ/mol» | Sí | **Parcial.** El resumen indica explícitamente «activation energy of 32.14 kJ/mol» (cinética de pH, envase PET a 4, 18 y 30 °C, orden 1, constantes 0,0380; 0,0348; 0,0199 d⁻¹). Eso coincide con el valor citado, pero **difiere** del 36,7 usado (≈ 12 % menor). Su ecuación de vida útil (10^(−0,0115T + 1,1938), T en °C) da ≈ 14 d a 4 °C, sin relación evidente con los 7,2 d del modelo, y se basa en el pH, no en una variable de calidad global. | Coherencia de Ea parcialmente comprobada; k_ref y vida útil: **respaldo pendiente de texto completo** |
| Lechuga, Torres-Sánchez et al. (2020) | Ea = 59,5 kJ/mol; k_ref = 0,00139 h⁻¹; vida útil 20,8 d | Sí | No. El resumen habla de un modelo de regresión no lineal múltiple (temperatura–vida útil máxima), con lechuga como modelo, y no menciona Arrhenius, Ea ni k | **Respaldo pendiente de texto completo** (comprobar si el artículo da Ea o si el valor se derivó de su tabla) |
| Res molida, Limbo et al. (2010) | Ea = 87,9 kJ/mol; k_ref = 0,00325 h⁻¹; vida útil 8,9 d | Sí (DOI 10.1016/j.meatsci.2009.08.035) | No. OpenAlex no tiene resumen | **Respaldo pendiente de texto completo** |
| Pollo, Yimenu et al. (2019) | Ea = 81,7 kJ/mol; k_ref = 0,00499 h⁻¹; vida útil 5,8 d (9 d a 0 °C, 1,5 d a 15 °C) | Sí | No. El resumen indica modelo de Baranyi–Roberts y polinomio cuadrático para el crecimiento de TPC (0, 4, 10 y 15 °C) y un modelo de temperatura media cinética; **no menciona Arrhenius, Ea ni los 9 y 1,5 d** | **Respaldo pendiente de texto completo.** Posible aviso: el modelo original no es de primer orden en Q |

Conclusión: la existencia de cuatro de las cinco fuentes cinéticas está confirmada y la de Yan et al. no. **Ninguna** de las cinco queda plenamente respaldada para Ea y k_ref con la información accesible. La sección 4 de `CLAUDE.md` y `registro_parametros.md` deben tratar estos valores como «derivados de literatura, pendientes de comprobar contra el texto completo».

## 3. Acciones sugeridas (para decisión del equipo; este archivo no edita `referencias.md`)

1. Agregar DOI de Barlas, Limbo et al. y Mao et al.; completar autores (Law), volumen (174) y artículo (105817) de Mao et al.
2. Localizar el artículo de Yan et al. en el sitio de la revista y confirmar autores, título original y DOI; hasta entonces, la fresa descansa en una fuente no confirmada.
3. Pasar la lista de autores de Page et al. al formato APA 7 y comprobar el año/forma de publicación de Quan y Liu.
4. Leer el texto completo de Torres-Sánchez, Limbo y Yimenu para comprobar Ea y k_ref; documentar de dónde sale cada valor (tabla, ajuste propio).
5. Decidir si el 36,7 kJ/mol de la fresa se mantiene frente al 32,14 de Benavides (CLAUDE.md §4 lo declara «coherente»; la diferencia es de ≈ 12 %, mayor que la incertidumbre de ±10 % del modelo).
