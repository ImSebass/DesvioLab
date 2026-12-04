"""Genera los entregables en Word (APA 7, formato de estudiante) a partir de los Markdown del repositorio.

Los .md son la fuente; los .docx y .pdf se regeneran con este comando y no se versionan (T-53):

    python scripts/generar_documentos.py            # los cinco documentos, con PDF si hay Word
    python scripts/generar_documentos.py --sin-pdf  # solo .docx
    python scripts/generar_documentos.py --solo adenda

Requiere ``pypandoc_binary`` (pandoc 3) y ``python-docx``. El PDF, la actualización de la tabla de contenido
y el conteo de páginas usan Microsoft Word por COM (solo en Windows); sin Word, el .docx pide actualizar los
campos al abrirlo. No llama a ninguna API externa.

Proceso:
1. ``crear_plantilla`` toma la plantilla por defecto de pandoc y le aplica los estilos APA 7 (Times New Roman
   12, doble espacio, sangría de 1,27 cm, encabezados de los niveles 1 a 5, tamaño carta y márgenes de 2,54 cm).
2. ``preparar_markdown`` une las fuentes de cada documento y convierte los rótulos de tablas y figuras, las
   ecuaciones numeradas y los diagramas a bloques con estilo propio; numera tablas y figuras por documento.
3. pandoc convierte el Markdown a .docx con la plantilla.
4. ``postprocesar`` añade la portada, la tabla de contenido, el número de página, los encabezados de los
   niveles 4 y 5 en línea con el texto, los bordes de tabla APA y la numeración de ecuaciones a la derecha.
5. ``verificar`` revisa estilos, numeración, saltos de página y que no queden marcas de Markdown.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import docx
import pypandoc
from docx.enum.section import WD_SECTION_START
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

RAIZ = Path(__file__).resolve().parents[1]
ENTREGABLES = RAIZ / "docs" / "05_entregables"
FUENTES = ENTREGABLES / "fuentes"
PLANTILLA = ENTREGABLES / "plantilla" / "referencia_apa7.docx"
REFERENCIAS = FUENTES / "referencias.md"
POR_VERIFICAR = FUENTES / "referencias_por_verificar.md"

FUENTE = "Times New Roman"
ANCHO_TEXTO_TWIPS = 9360  # 21,59 cm − 2 × 2,54 cm = 16,51 cm

# ---------------------------------------------------------------------------------------------------------
# Portada. Los nombres salen de la propuesta aprobada (Propuesta Final.docx), con el semillero y el docente
# corregidos (adenda, cambio 1). La propuesta no nombra la universidad ni un curso: quedan vacíos a propósito
# y no se imprimen hasta que el equipo los confirme.
# ---------------------------------------------------------------------------------------------------------
AUTORES = ["Jorge Amilkar Bolívar Mora", "Julio Sebastian Carrillo Reyes", "Yarly Melitza Guerrero Berbesi"]
PROGRAMA = (
    "Programa de Ingeniería de Sistemas, Facultad de Ingenierías y Arquitecturas, sede Villa del Rosario"
)
UNIVERSIDAD = ""  # no figura en la propuesta
CURSO = ""  # la propuesta no indica un curso
SEMILLERO = "Semillero de Investigación GIDAC, Grupo de Investigación en Automatización y Control (A&C)"
DOCENTE = "Jesus Enrique Duran"
FECHA = "26 de noviembre de 2026"
TITULO_PROYECTO = (
    "Modelo de simulación para la resiliencia operativa: estrategias de desvío inteligente de productos "
    "perecederos bajo el enfoque de la Industria 5.0"
)
TITULO_ARTICULO = (
    "¿Cuándo conviene desviar un lote perecedero? Simulación de estrategias de desvío automático y "
    "colaborativo humano–IA ante disrupciones viales"
)

SALTO = '```{=openxml}\n<w:p><w:r><w:br w:type="page"/></w:r></w:p>\n```'


@dataclass
class Fuente:
    ruta: str  # relativa a RAIZ
    nivel_h1: int | None = None  # nivel que recibe el título (#) del archivo; None = se descarta
    nivel_h2: int = 1  # nivel que reciben los ## del archivo
    quitar_preambulo: bool = False  # descarta el texto entre el título y el primer ##


@dataclass
class Parte:
    titulo: str | None  # encabezado de nivel 1 que abre la parte (anexos), con salto de página
    fuentes: list[Fuente]


@dataclass
class Documento:
    id: str
    salida: str
    titulo: str
    subtitulo: str | None
    partes: list[Parte]
    indice: bool = False
    articulo: bool = False
    extra: dict = field(default_factory=dict)


def _anexo(letra: str, titulo: str, rutas: list[str]) -> Parte:
    if len(rutas) == 1:
        return Parte(f"Anexo {letra}. {titulo}", [Fuente(rutas[0], None, 2)])
    return Parte(f"Anexo {letra}. {titulo}", [Fuente(r, 2, 3) for r in rutas])


DOCUMENTOS = [
    Documento(
        "informe_final",
        "01_informe_final.docx",
        TITULO_PROYECTO,
        "Informe final de investigación",
        [Parte(None, [Fuente("docs/04_resultados_articulo/informe_final.md", quitar_preambulo=True)])],
        indice=True,
    ),
    Documento(
        "articulo",
        "02_articulo.docx",
        TITULO_ARTICULO,
        None,
        [Parte(None, [Fuente("docs/04_resultados_articulo/articulo_borrador.md", quitar_preambulo=True)])],
        articulo=True,
    ),
    Documento(
        "documento_docente",
        "03_documento_para_el_docente.docx",
        TITULO_PROYECTO,
        "Resumen ejecutivo para el docente",
        [Parte(None, [Fuente("docs/05_entregables/fuentes/documento_docente.md")])],
    ),
    Documento(
        "adenda",
        "04_adenda_a_la_propuesta.docx",
        TITULO_PROYECTO,
        "Adenda a la propuesta aprobada",
        [Parte(None, [Fuente("docs/05_entregables/fuentes/adenda_propuesta.md")])],
    ),
    Documento(
        "anexos",
        "05_anexos_tecnicos.docx",
        TITULO_PROYECTO,
        "Anexos técnicos",
        [
            _anexo(
                "A",
                "Protocolo de revisión sistemática PRISMA 2020",
                [
                    "docs/01_revision_prisma/protocolo_prisma.md",
                    "docs/01_revision_prisma/diagrama_flujo_prisma.md",
                    "docs/01_revision_prisma/matriz_vacios.md",
                ],
            ),
            _anexo(
                "B",
                "Modelo matemático",
                [
                    "docs/02_modelo_matematico/modelo_matematico.md",
                    "docs/02_modelo_matematico/guia_vensim.md",
                ],
            ),
            _anexo(
                "C", "Arquitectura tecnológica", ["docs/03_arquitectura_hitl/arquitectura_tecnologica.md"]
            ),
            _anexo(
                "D", "Protocolo de interacción humano–IA", ["docs/03_arquitectura_hitl/protocolo_hitl.md"]
            ),
            _anexo(
                "E",
                "Calibración del agente de recomendación",
                ["docs/03_arquitectura_hitl/calibracion_agente.md"],
            ),
            _anexo("F", "Manual de instalación y uso", ["README.md", "web/README.md"]),
            _anexo("G", "Verificación y validación", ["docs/05_entregables/fuentes/anexo_verificacion.md"]),
        ],
        indice=True,
    ),
]


# =========================================================================================================
# Referencias
# =========================================================================================================
@dataclass
class Referencia:
    cita: re.Pattern
    ref: str
    verificar: str | None


def leer_referencias() -> list[Referencia]:
    texto = re.sub(r"<!--.*?-->", "", REFERENCIAS.read_text(encoding="utf-8"), flags=re.S)
    refs = []
    for bloque in re.split(r"\n\s*\n", texto.strip()):
        campos = {}
        for linea in bloque.splitlines():
            clave, _, valor = linea.partition(":")
            campos[clave.strip()] = valor.strip()
        refs.append(Referencia(re.compile(campos["cita"]), campos["ref"], campos.get("verificar")))
    return sorted(refs, key=lambda r: _clave_orden(r.ref))


def _clave_orden(ref: str) -> str:
    import unicodedata

    base = unicodedata.normalize("NFKD", ref.lower())
    return "".join(c for c in base if not unicodedata.combining(c))


def escribir_por_verificar(refs: list[Referencia]) -> None:
    lineas = [
        "# Referencias por verificar",
        "",
        "Lista generada por `scripts/generar_documentos.py` a partir de `referencias.md`. Ninguna referencia de "
        "los entregables se comprobó contra su fuente original: todas se transcribieron de la propuesta "
        "aprobada. Estas, además, tienen datos incompletos o dudosos que el equipo debe completar antes de "
        "entregar los documentos.",
        "",
        "| Referencia | Qué verificar |",
        "|---|---|",
    ]
    for r in refs:
        if r.verificar:
            lineas.append(f"| {r.ref.replace('|', '/')} | {r.verificar} |")
    POR_VERIFICAR.write_text("\n".join(lineas) + "\n", encoding="utf-8", newline="\n")


PATRON_CITA = re.compile(r"\(([^()]*?(?:19|20)\d{2}[a-z]?)\)")
PATRON_NARRATIVA = re.compile(
    r"([A-ZÁÉÍÓÚÑ][\wáéíóúñ-]+(?: et al\.| y [A-ZÁÉÍÓÚÑ][\wáéíóúñ-]+)?) \(((?:19|20)\d{2})\)"
)


def citas_sin_referencia(texto: str, refs: list[Referencia]) -> list[str]:
    candidatos = []
    for m in PATRON_CITA.finditer(texto):
        for parte in m.group(1).split(";"):
            parte = parte.strip()
            if re.match(r"^[A-ZÁÉÍÓÚÑ][a-záéíóúñ]", parte) and re.search(r",? (19|20)\d{2}[a-z]?$", parte):
                candidatos.append(parte)
    faltan = {c for c in candidatos if not any(r.cita.search(c) for r in refs)}
    for m in PATRON_NARRATIVA.finditer(texto):
        contexto = texto[max(0, m.start() - 40) : m.end()]
        if not any(r.cita.search(contexto) for r in refs):
            faltan.add(f"{m.group(1)} ({m.group(2)})")
    return sorted(faltan)


# =========================================================================================================
# Plantilla
# =========================================================================================================
def _fijar_fuente(rpr, tamano: float | None = None) -> None:
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for atributo in list(rfonts.attrib):
        del rfonts.attrib[atributo]
    for atributo in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(atributo), FUENTE)
    for color in rpr.findall(qn("w:color")):
        rpr.remove(color)
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "000000")
    rpr.append(color)
    if tamano is not None:
        for etiqueta in ("w:sz", "w:szCs"):
            for e in rpr.findall(qn(etiqueta)):
                rpr.remove(e)
            e = OxmlElement(etiqueta)
            e.set(qn("w:val"), str(int(tamano * 2)))
            rpr.append(e)


def _estilo(doc, nombre: str, tipo=WD_STYLE_TYPE.PARAGRAPH, base: str = "Normal"):
    try:
        return doc.styles[nombre]
    except KeyError:
        estilo = doc.styles.add_style(nombre, tipo)
        if tipo == WD_STYLE_TYPE.PARAGRAPH:
            estilo.base_style = doc.styles[base]
        estilo.quick_style = True
        return estilo


def _parrafo(
    estilo,
    *,
    doble: bool = True,
    sangria: bool = False,
    alineacion=WD_ALIGN_PARAGRAPH.LEFT,
    negrita: bool | None = False,
    cursiva: bool | None = False,
    tamano: float = 12,
    unir_siguiente: bool = False,
    izquierda: float = 0,
    francesa: bool = False,
) -> None:
    _fijar_fuente(estilo.element.get_or_add_rPr(), tamano)
    estilo.font.bold = negrita
    estilo.font.italic = cursiva
    pf = estilo.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.DOUBLE if doble else WD_LINE_SPACING.SINGLE
    pf.space_before = Pt(0)
    pf.space_after = Pt(0)
    pf.alignment = alineacion
    pf.left_indent = Cm(izquierda + (1.27 if francesa else 0))
    pf.first_line_indent = Cm(-1.27) if francesa else (Cm(1.27) if sangria else Cm(0))
    pf.keep_with_next = unir_siguiente
    pf.widow_control = True


def crear_plantilla(destino: Path) -> None:
    pandoc = pypandoc.get_pandoc_path()
    datos = subprocess.run(
        [pandoc, "--print-default-data-file", "reference.docx"], capture_output=True, check=True
    ).stdout
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "base.docx"
        base.write_bytes(datos)
        doc = docx.Document(str(base))

    estilos = doc.styles.element
    defaults = estilos.find(qn("w:docDefaults"))
    rpr = defaults.find(qn("w:rPrDefault")).find(qn("w:rPr"))
    _fijar_fuente(rpr, 12)
    for lang in rpr.findall(qn("w:lang")):
        rpr.remove(lang)
    lang = OxmlElement("w:lang")
    lang.set(qn("w:val"), "es-CO")
    lang.set(qn("w:eastAsia"), "es-CO")
    lang.set(qn("w:bidi"), "ar-SA")
    rpr.append(lang)

    C = WD_ALIGN_PARAGRAPH.CENTER
    for nombre in ("Normal", "Body Text", "First Paragraph"):
        _parrafo(_estilo(doc, nombre), sangria=nombre != "Normal")
    _parrafo(_estilo(doc, "Compact"))
    _parrafo(_estilo(doc, "Block Text"), izquierda=1.27)
    _parrafo(_estilo(doc, "Heading 1"), alineacion=C, negrita=True, unir_siguiente=True)
    _parrafo(_estilo(doc, "Heading 2"), negrita=True, unir_siguiente=True)
    _parrafo(_estilo(doc, "Heading 3"), negrita=True, cursiva=True, unir_siguiente=True)
    _parrafo(_estilo(doc, "Heading 4"), sangria=True, negrita=True)
    _parrafo(_estilo(doc, "Heading 5"), sangria=True, negrita=True, cursiva=True)
    _parrafo(_estilo(doc, "Heading 6"), sangria=True, negrita=True, cursiva=True)
    for nombre in ("Title", "Subtitle", "Author", "Date", "Abstract"):
        _parrafo(_estilo(doc, nombre), alineacion=C, negrita=nombre in ("Title", "Subtitle"))
    _parrafo(_estilo(doc, "Portada"), alineacion=C)
    _parrafo(_estilo(doc, "Titulo especial"), alineacion=C, negrita=True, unir_siguiente=True)
    _parrafo(_estilo(doc, "Sin sangria"))
    _parrafo(_estilo(doc, "Palabras clave"), sangria=True)
    _parrafo(_estilo(doc, "Rotulo"), negrita=True, unir_siguiente=True)
    _parrafo(_estilo(doc, "Titulo rotulo"), cursiva=True, unir_siguiente=True)
    _parrafo(_estilo(doc, "Figura"), alineacion=C, unir_siguiente=True)
    _parrafo(_estilo(doc, "Nota"))
    _parrafo(_estilo(doc, "Celda"), doble=False, tamano=10)
    _parrafo(_estilo(doc, "Referencia"), francesa=True)
    _parrafo(_estilo(doc, "Ecuacion"))
    for nombre in ("Bibliography", "Footnote Text", "Table Caption", "Image Caption", "Captioned Figure"):
        _parrafo(_estilo(doc, nombre))
    tabs = _estilo(doc, "Ecuacion").paragraph_format.tab_stops
    tabs.add_tab_stop(Cm(16.51 / 2), alignment=1)  # centro
    tabs.add_tab_stop(Cm(16.51), alignment=2)  # derecha

    codigo = _estilo(doc, "Source Code")
    _parrafo(codigo, doble=False, tamano=9)
    codigo.paragraph_format.left_indent = Cm(0.5)
    rfonts = codigo.element.get_or_add_rPr().find(qn("w:rFonts"))
    for atributo in ("w:ascii", "w:hAnsi", "w:cs"):
        rfonts.set(qn(atributo), "Consolas")
    verbatim = _estilo(doc, "Verbatim Char", WD_STYLE_TYPE.CHARACTER)
    vr = verbatim.element.get_or_add_rPr()
    _fijar_fuente(vr, 10.5)
    for atributo in ("w:ascii", "w:hAnsi", "w:cs"):
        vr.find(qn("w:rFonts")).set(qn(atributo), "Consolas")
    for estilo in doc.styles:
        rpr_estilo = estilo.element.rPr
        rf = rpr_estilo.find(qn("w:rFonts")) if rpr_estilo is not None else None
        if rf is not None and any("Theme" in a for a in rf.attrib):
            _fijar_fuente(rpr_estilo)
    hip = _estilo(doc, "Hyperlink", WD_STYLE_TYPE.CHARACTER)
    hip.font.color.rgb = RGBColor(0x1F, 0x3A, 0x93)
    _configurar_pagina(doc)
    destino.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(destino))


def _configurar_pagina(doc) -> None:
    for seccion in doc.sections:
        seccion.page_width = Inches(8.5)
        seccion.page_height = Inches(11)
        for lado in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
            setattr(seccion, lado, Cm(2.54))
        seccion.header_distance = Cm(1.27)
        seccion.footer_distance = Cm(1.27)
        seccion.different_first_page_header_footer = False
        cabecera = seccion.header
        cabecera.is_linked_to_previous = False
        p = cabecera.paragraphs[0]
        for hijo in list(p._p):
            if hijo.tag != qn("w:pPr"):
                p._p.remove(hijo)
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        campo = OxmlElement("w:fldSimple")
        campo.set(qn("w:instr"), "PAGE")
        r = OxmlElement("w:r")
        rpr = OxmlElement("w:rPr")
        _fijar_fuente(rpr, 12)
        r.append(rpr)
        t = OxmlElement("w:t")
        t.text = "1"
        r.append(t)
        campo.append(r)
        p._p.append(campo)


# =========================================================================================================
# Markdown
# =========================================================================================================
PATRON_TITULO = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
PATRON_IMAGEN = re.compile(r"^!\[(.*?)\]\((.*?)\)\s*$")
PATRON_ROTULO_TABLA = re.compile(r"^\*\*Tabla (\d+)\.\*\*\s*(.*)$")
PATRON_ROTULO_FIGURA = re.compile(r"^\*\*Figura (\d+)\.\*\*\s*(.*)$")
PATRON_ECUACION = re.compile(r"^\s*\$\$(.+)\$\$\s*$")
PATRON_ENLACE = re.compile(r"(?<!!)\[([^\]]+)\]\((?!https?:)([^)]+)\)")


def _div(estilo: str, texto: str) -> str:
    return f'::: {{custom-style="{estilo}"}}\n{texto}\n:::'


def _sin_numero(titulo: str) -> str:
    return re.sub(r"^[\d.]+\s+", "", titulo).strip()


def _limpiar_titulo(texto: str) -> str:
    return texto.replace("**", "").strip()


def _nota_figura(ruta: str) -> str:
    nombre = Path(ruta).name
    if nombre == "diagrama_causal.png":
        return "*Nota.* Figura 1 de la propuesta aprobada del proyecto (diagrama de bucles causales)."
    if nombre == "forrester.png":
        return "*Nota.* Figura 2 de la propuesta aprobada del proyecto (diagrama de Forrester)."
    return (
        "*Nota.* Elaboración propia con el simulador DesvioLab (caso principal, semilla base 42). "
        f"Archivo: `docs/04_resultados_articulo/figuras/{nombre}`."
    )


class Numerador:
    def __init__(self) -> None:
        self.tablas = 0
        self.figuras = 0


def _ecuaciones(expr: str) -> list[tuple[str, str]]:
    trozos = re.split(r"\\tag\{([^}]*)\}", expr)
    if len(trozos) == 1:
        return [(expr.strip(), "")]
    pares = []
    for i in range(0, len(trozos) - 1, 2):
        cuerpo = re.sub(r"^\s*(\\qquad|\\quad|,)\s*", "", trozos[i]).strip()
        pares.append((cuerpo, trozos[i + 1]))
    resto = trozos[-1].strip()
    if resto:
        pares.append((resto, ""))
    return pares


def procesar_fuente(fuente: Fuente, num: Numerador, ultimo_titulo: list[str], articulo: bool) -> str:
    ruta = RAIZ / fuente.ruta
    lineas = ruta.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    directorio = ruta.parent.relative_to(RAIZ)
    salida: list[str] = []
    mapa = {"Tabla": {}, "Figura": {}}
    i = 0
    preambulo = False
    en_codigo = False
    en_comentario = False
    seccion_resumen = False
    while i < len(lineas):
        linea = lineas[i]
        i += 1
        if en_comentario:
            en_comentario = "-->" not in linea
            continue
        if not en_codigo and linea.lstrip().startswith("<!--"):
            en_comentario = "-->" not in linea
            continue
        valla = re.match(r"^(\s*)```+\s*(\S*)", linea)
        if valla and not en_codigo:
            lenguaje = valla.group(2).lower()
            bloque = []
            while i < len(lineas) and not re.match(r"^\s*```", lineas[i]):
                bloque.append(lineas[i])
                i += 1
            i += 1
            if preambulo:
                continue
            cuerpo = "\n".join(bloque)
            if lenguaje == "mermaid":
                num.figuras += 1
                salida += [
                    "",
                    _div("Rotulo", f"**Figura {num.figuras}**"),
                    "",
                    _div("Titulo rotulo", f"*{_sin_numero(ultimo_titulo[0])}: diagrama*"),
                    "",
                    "```text\n" + cuerpo + "\n```",
                    "",
                    _div(
                        "Nota",
                        "*Nota.* Diagrama en notación Mermaid. Esta versión del documento transcribe su código sin "
                        f"dibujarlo; la fuente es `{fuente.ruta}`.",
                    ),
                    "",
                ]
            else:
                salida += ["", "```text\n" + cuerpo + "\n```", ""]
            continue
        m = PATRON_TITULO.match(linea)
        if m:
            nivel_md = len(m.group(1))
            texto = _limpiar_titulo(m.group(2))
            if nivel_md == 1:
                preambulo = fuente.quitar_preambulo
                if fuente.nivel_h1 is None:
                    continue
                nivel = fuente.nivel_h1
            else:
                preambulo = False
                if texto == "Referencias":
                    break
                nivel = nivel_md - 2 + fuente.nivel_h2
            if preambulo:
                continue
            nivel = min(nivel, 5)
            ultimo_titulo[0] = texto
            if articulo:
                if texto in ("Resumen", "Abstract"):
                    salida += ["", SALTO, ""]
                    seccion_resumen = True
                elif seccion_resumen:
                    seccion_resumen = False
                    salida += ["", SALTO, "", _div("Titulo especial", f"**{TITULO_ARTICULO}**"), ""]
            salida += ["", "#" * nivel + " " + texto, ""]
            continue
        if preambulo:
            continue
        if re.match(r"^\s*(---+|\*\*\*+)\s*$", linea):
            continue
        if linea.startswith("|"):
            tabla = [linea]
            while i < len(lineas) and lineas[i].startswith("|"):
                tabla.append(lineas[i])
                i += 1
            titulo = None
            j = len(salida) - 1
            while j >= 0 and not salida[j].strip():
                j -= 1
            if j >= 0:
                mr = PATRON_ROTULO_TABLA.match(salida[j])
                if mr:
                    titulo = mr.group(2).rstrip(".")
                    mapa["Tabla"][mr.group(1)] = str(num.tablas + 1)
                    del salida[j:]
            num.tablas += 1
            titulo = titulo or _sin_numero(ultimo_titulo[0])
            salida += [
                "",
                _div("Rotulo", f"**Tabla {num.tablas}**"),
                "",
                _div("Titulo rotulo", f"*{titulo}*"),
                "",
                *[_marcar_referencias(f) for f in tabla],
                "",
            ]
            continue
        m = PATRON_IMAGEN.match(linea)
        if m:
            alt, ruta_img = m.groups()
            titulo = re.sub(r"^Figura \d+\.?\s*", "", alt).strip()
            k = i
            while k < len(lineas) and not lineas[k].strip():
                k += 1
            if k < len(lineas):
                mr = PATRON_ROTULO_FIGURA.match(lineas[k])
                if mr:
                    titulo = mr.group(2).strip()
                    i = k + 1
            ma = re.match(r"Figura (\d+)", alt)
            num.figuras += 1
            if ma:
                mapa["Figura"][ma.group(1)] = str(num.figuras)
            imagen = _normalizar((directorio / ruta_img).as_posix())
            partes = re.split(r"(?<=\.)\s+(?=[A-ZÁÉÍÓÚÑ«])", titulo.strip(), maxsplit=1)
            nota = _nota_figura(ruta_img)
            if len(partes) == 2:
                nota = "*Nota.* " + partes[1].strip() + " " + nota.removeprefix("*Nota.* ")
            salida += [
                "",
                _div("Rotulo", f"**Figura {num.figuras}**"),
                "",
                _div("Titulo rotulo", f"*{partes[0].rstrip('.')}*"),
                "",
                _div("Figura", f"![]({imagen}){{width=95%}}"),
                "",
                _div("Nota", nota),
                "",
            ]
            continue
        m = PATRON_ECUACION.match(linea)
        if m:
            for cuerpo, etiqueta in _ecuaciones(m.group(1)):
                salida += ["", _div("Ecuacion", f"${cuerpo}$⟦EQ:{etiqueta}⟧"), ""]
            continue
        if linea.startswith("*Nota.*"):
            salida += ["", _div("Nota", _marcar_referencias(linea)), ""]
            continue
        linea = PATRON_ENLACE.sub(r"\1", linea)
        linea = re.sub(r"(?<![<(])(https?://[^\s)>|]+[^\s)>|.,;])", r"<\1>", linea)
        linea = _marcar_referencias(linea)
        if seccion_resumen and linea.strip():
            if re.match(r"^\*(Palabras clave|Keywords):\*", linea):
                salida.append(_div("Palabras clave", linea))
            else:
                salida.append(_div("Sin sangria", linea))
            continue
        salida.append(linea)
    texto = "\n".join(salida)

    def resolver(m: re.Match) -> str:
        tipo, n = m.group(1), m.group(2)
        return f"{tipo} {mapa[tipo].get(n, n)}"

    return re.sub(r"⟦REF:(Tabla|Figura):(\d+)⟧", resolver, texto)


def _normalizar(ruta: str) -> str:
    partes: list[str] = []
    for p in ruta.split("/"):
        if p == "..":
            partes.pop()
        elif p not in ("", "."):
            partes.append(p)
    return "/".join(partes)


def _marcar_referencias(linea: str) -> str:
    return re.sub(r"\b(Tabla|Figura) (\d+)\b", r"⟦REF:\1:\2⟧", linea)


def preparar_markdown(
    documento: Documento, refs: list[Referencia]
) -> tuple[str, list[Referencia], list[str]]:
    num = Numerador()
    ultimo = [documento.subtitulo or documento.titulo]
    trozos = []
    for parte in documento.partes:
        if parte.titulo:
            trozos += [SALTO, "", f"# {parte.titulo}", ""]
            ultimo[0] = parte.titulo
        for fuente in parte.fuentes:
            trozos.append(procesar_fuente(fuente, num, ultimo, documento.articulo))
    cuerpo = "\n".join(trozos)
    texto_plano = re.sub(r"```.*?```", "", cuerpo, flags=re.S)
    citadas = [r for r in refs if r.cita.search(texto_plano)]
    faltan = citas_sin_referencia(texto_plano, refs)
    if citadas:
        lista = []
        for r in citadas:
            entrada = re.sub(r"(https?://\S+)$", r"<\1>", r.ref)
            lista += [_div("Referencia", entrada), ""]
        cuerpo += "\n\n" + SALTO + "\n\n# Referencias\n\n" + "\n".join(lista)
    return cuerpo, citadas, faltan


# =========================================================================================================
# Posprocesado
# =========================================================================================================
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _estilo_de(p) -> str | None:
    ppr = p.find(qn("w:pPr"))
    if ppr is None:
        return None
    ps = ppr.find(qn("w:pStyle"))
    return ps.get(qn("w:val")) if ps is not None else None


def _poner_estilo(p, estilo_id: str) -> None:
    ppr = p.find(qn("w:pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        p.insert(0, ppr)
    ps = ppr.find(qn("w:pStyle"))
    if ps is None:
        ps = OxmlElement("w:pStyle")
        ppr.insert(0, ps)
    ps.set(qn("w:val"), estilo_id)


def _texto(p) -> str:
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


def _nuevo_parrafo(estilo_id: str, texto: str = "", negrita: bool = False):
    p = OxmlElement("w:p")
    _poner_estilo(p, estilo_id)
    if texto:
        r = OxmlElement("w:r")
        if negrita:
            rpr = OxmlElement("w:rPr")
            rpr.append(OxmlElement("w:b"))
            r.append(rpr)
        t = OxmlElement("w:t")
        t.text = texto
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        r.append(t)
        p.append(r)
    return p


def _salto_pagina():
    p = OxmlElement("w:p")
    r = OxmlElement("w:r")
    br = OxmlElement("w:br")
    br.set(qn("w:type"), "page")
    r.append(br)
    p.append(r)
    return p


def _ids_estilos(doc) -> dict[str, str]:
    return {s.name: s.style_id for s in doc.styles}


def _portada(doc, documento: Documento, ids: dict[str, str]) -> list:
    pid = ids["Portada"]
    elementos = [_nuevo_parrafo(pid) for _ in range(3)]
    elementos.append(_nuevo_parrafo(pid, documento.titulo, negrita=True))
    if documento.subtitulo:
        elementos.append(_nuevo_parrafo(pid, documento.subtitulo, negrita=True))
    elementos.append(_nuevo_parrafo(pid))
    autores = ", ".join(AUTORES[:-1]) + " y " + AUTORES[-1]
    for linea in (autores, PROGRAMA, UNIVERSIDAD, SEMILLERO, CURSO, f"Docente: {DOCENTE}", FECHA):
        if linea:
            elementos.append(_nuevo_parrafo(pid, linea))
    elementos.append(_salto_pagina())
    return elementos


def _indice(ids: dict[str, str]) -> list:
    titulo = _nuevo_parrafo(ids["Titulo especial"], "Tabla de contenido")
    p = OxmlElement("w:p")
    _poner_estilo(p, ids["Sin sangria"])

    def run(hijo):
        r = OxmlElement("w:r")
        r.append(hijo)
        p.append(r)

    inicio = OxmlElement("w:fldChar")
    inicio.set(qn("w:fldCharType"), "begin")
    inicio.set(qn("w:dirty"), "true")
    run(inicio)
    instr = OxmlElement("w:instrText")
    instr.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    instr.text = ' TOC \\o "1-3" \\h \\z \\u '
    run(instr)
    sep = OxmlElement("w:fldChar")
    sep.set(qn("w:fldCharType"), "separate")
    run(sep)
    t = OxmlElement("w:t")
    t.text = "Actualice la tabla de contenido (clic derecho → Actualizar campos)."
    run(t)
    fin = OxmlElement("w:fldChar")
    fin.set(qn("w:fldCharType"), "end")
    run(fin)
    return [titulo, p, _salto_pagina()]


def _encabezados_en_linea(cuerpo, ids: dict[str, str]) -> None:
    niveles = {ids["Heading 4"]: False, ids["Heading 5"]: True}
    if "Heading 6" in ids:
        niveles[ids["Heading 6"]] = True
    texto_ids = {ids[n] for n in ("Body Text", "First Paragraph") if n in ids}
    for p in list(cuerpo.iterchildren(qn("w:p"))):
        estilo = _estilo_de(p)
        if estilo not in niveles:
            continue
        cursiva = niveles[estilo]
        if not re.search(r"[.:?!]$", _texto(p).strip()):
            r = OxmlElement("w:r")
            t = OxmlElement("w:t")
            t.text = "."
            r.append(t)
            p.append(r)
        siguiente = p.getnext()
        if siguiente is None or siguiente.tag != qn("w:p") or _estilo_de(siguiente) not in texto_ids:
            continue
        r = OxmlElement("w:r")
        t = OxmlElement("w:t")
        t.text = " "
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        r.append(t)
        p.append(r)
        for hijo in list(siguiente):
            if hijo.tag == qn("w:pPr"):
                continue
            for run in [hijo] if hijo.tag == qn("w:r") else hijo.iter(qn("w:r")):
                rpr = run.find(qn("w:rPr"))
                if rpr is None:
                    rpr = OxmlElement("w:rPr")
                    run.insert(0, rpr)
                if rpr.find(qn("w:b")) is None:
                    b = OxmlElement("w:b")
                    b.set(qn("w:val"), "0")
                    rpr.append(b)
                if cursiva and rpr.find(qn("w:i")) is None:
                    it = OxmlElement("w:i")
                    it.set(qn("w:val"), "0")
                    rpr.append(it)
            p.append(hijo)
        cuerpo.remove(siguiente)


def _borde(nombre: str, valor: str = "single", tamano: int = 8):
    e = OxmlElement(f"w:{nombre}")
    e.set(qn("w:val"), valor)
    if valor != "nil":
        e.set(qn("w:sz"), str(tamano))
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), "000000")
    return e


def _tablas(cuerpo, ids: dict[str, str]) -> None:
    celda = ids["Celda"]
    for tbl in cuerpo.iter(qn("w:tbl")):
        tblpr = tbl.find(qn("w:tblPr"))
        for etiqueta in ("w:tblBorders", "w:tblW", "w:tblLayout", "w:jc", "w:tblInd"):
            for e in tblpr.findall(qn(etiqueta)):
                tblpr.remove(e)
        tblw = OxmlElement("w:tblW")
        tblw.set(qn("w:w"), str(ANCHO_TEXTO_TWIPS))
        tblw.set(qn("w:type"), "dxa")
        tblpr.append(tblw)
        bordes = OxmlElement("w:tblBorders")
        bordes.append(_borde("top"))
        bordes.append(_borde("left", "nil"))
        bordes.append(_borde("bottom"))
        bordes.append(_borde("right", "nil"))
        bordes.append(_borde("insideH", "nil"))
        bordes.append(_borde("insideV", "nil"))
        tblpr.append(bordes)
        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        tblpr.append(layout)
        filas = tbl.findall(qn("w:tr"))
        ncol = max(len(f.findall(qn("w:tc"))) for f in filas)
        largos = [[0] for _ in range(ncol)]
        for f in filas:
            for j, tc in enumerate(f.findall(qn("w:tc"))):
                largos[j].append(len(_texto(tc)))
        pesos = [max(6.0, min(55.0, 0.6 * max(lj) + 0.4 * sum(lj) / len(lj))) for lj in largos]
        anchos = [int(ANCHO_TEXTO_TWIPS * w / sum(pesos)) for w in pesos]
        grid = tbl.find(qn("w:tblGrid"))
        if grid is not None:
            tbl.remove(grid)
        grid = OxmlElement("w:tblGrid")
        for a in anchos:
            gc = OxmlElement("w:gridCol")
            gc.set(qn("w:w"), str(a))
            grid.append(gc)
        tblpr.addnext(grid)
        for k, f in enumerate(filas):
            if k == 0:
                trpr = f.find(qn("w:trPr"))
                if trpr is None:
                    trpr = OxmlElement("w:trPr")
                    f.insert(0, trpr)
                if trpr.find(qn("w:tblHeader")) is None:
                    trpr.append(OxmlElement("w:tblHeader"))
            for j, tc in enumerate(f.findall(qn("w:tc"))):
                tcpr = tc.find(qn("w:tcPr"))
                if tcpr is None:
                    tcpr = OxmlElement("w:tcPr")
                    tc.insert(0, tcpr)
                for etiqueta in ("w:tcW", "w:tcBorders"):
                    for e in tcpr.findall(qn(etiqueta)):
                        tcpr.remove(e)
                tcw = OxmlElement("w:tcW")
                tcw.set(qn("w:w"), str(anchos[min(j, ncol - 1)]))
                tcw.set(qn("w:type"), "dxa")
                tcpr.insert(0, tcw)
                if k == 0:
                    tb = OxmlElement("w:tcBorders")
                    tb.append(_borde("bottom", tamano=4))
                    tcpr.append(tb)
                for p in tc.iter(qn("w:p")):
                    _poner_estilo(p, celda)


def _espacio_tras_tablas(cuerpo, ids: dict[str, str]) -> None:
    nota = ids["Nota"]
    objetivos = list(cuerpo.iterchildren(qn("w:tbl")))
    objetivos += [
        p
        for p in cuerpo.iterchildren(qn("w:p"))
        if _estilo_de(p) == nota and (p.getprevious() is None or p.getprevious().tag != qn("w:tbl"))
    ]
    for e in objetivos:
        destino = e
        siguiente = e.getnext()
        if e.tag == qn("w:tbl") and siguiente is not None and _estilo_de(siguiente) == nota:
            destino = siguiente
        destino.addnext(_nuevo_parrafo(ids["Sin sangria"]))


def _listas_doble_espacio(cuerpo) -> None:
    for p in cuerpo.iterchildren(qn("w:p")):
        ppr = p.find(qn("w:pPr"))
        if ppr is None or ppr.find(qn("w:numPr")) is None:
            continue
        sp = ppr.find(qn("w:spacing"))
        if sp is None:
            sp = OxmlElement("w:spacing")
            ppr.append(sp)
        sp.set(qn("w:line"), "480")
        sp.set(qn("w:lineRule"), "auto")
        sp.set(qn("w:before"), "0")
        sp.set(qn("w:after"), "0")


def _ecuaciones_docx(cuerpo) -> None:
    for p in cuerpo.iter(qn("w:p")):
        ts = [t for t in p.iter(qn("w:t")) if t.text and "⟦EQ:" in t.text]
        if not ts:
            continue
        ppr = p.find(qn("w:pPr"))
        tab = OxmlElement("w:r")
        tab.append(OxmlElement("w:tab"))
        if ppr is not None:
            ppr.addnext(tab)
        else:
            p.insert(0, tab)
        for t in ts:
            m = re.search(r"⟦EQ:(.*?)⟧", t.text)
            etiqueta = m.group(1)
            t.text = t.text.replace(m.group(0), f"({etiqueta})" if etiqueta else "")
            if etiqueta:
                r = t.getparent()
                rt = OxmlElement("w:r")
                rt.append(OxmlElement("w:tab"))
                r.addprevious(rt)


def postprocesar(ruta: Path, documento: Documento) -> None:
    doc = docx.Document(str(ruta))
    ids = _ids_estilos(doc)
    cuerpo = doc.element.body
    primero = cuerpo[0]
    inicio = _portada(doc, documento, ids)
    if documento.indice:
        inicio += _indice(ids)
    for e in inicio:
        primero.addprevious(e)
    # Un salto de página justo después de la portada o del índice sobra si el cuerpo empieza con otro.
    for p in list(cuerpo.iterchildren(qn("w:p"))):
        siguiente = p.getnext()
        if _es_salto(p) and siguiente is not None and siguiente.tag == qn("w:p") and _es_salto(siguiente):
            cuerpo.remove(siguiente)
    _encabezados_en_linea(cuerpo, ids)
    _tablas(cuerpo, ids)
    _listas_doble_espacio(cuerpo)
    _ecuaciones_docx(cuerpo)
    _espacio_tras_tablas(cuerpo, ids)
    _configurar_pagina(doc)
    for seccion in doc.sections:
        seccion.start_type = WD_SECTION_START.NEW_PAGE
    props = doc.core_properties
    props.title = documento.subtitulo or documento.titulo
    props.author = "; ".join(AUTORES)
    props.language = "es-CO"
    props.comments = "Generado con scripts/generar_documentos.py (T-53)."
    doc.save(str(ruta))


def _es_salto(p) -> bool:
    if _texto(p).strip():
        return False
    return any(br.get(qn("w:type")) == "page" for br in p.iter(qn("w:br")))


# =========================================================================================================
# Verificación
# =========================================================================================================
MARCAS = re.compile(r"\*\*|(^|\s)#{1,6}\s|^\s*\|.*\||```|\]\(|⟦|:::|\{=openxml\}|custom-style")


def verificar(ruta: Path, documento: Documento) -> list[str]:
    doc = docx.Document(str(ruta))
    ids = _ids_estilos(doc)
    nombre_de = {v: k for k, v in ids.items()}
    errores = []
    cuerpo = doc.element.body
    tablas = cuerpo.findall(f".//{W}tbl")
    rotulos = [
        _texto(p) for p in cuerpo.iter(qn("w:p")) if nombre_de.get(_estilo_de(p) or "", "") == "Rotulo"
    ]
    for tipo in ("Tabla", "Figura"):
        nums = [int(r.split()[1]) for r in rotulos if r.startswith(tipo + " ")]
        if nums != list(range(1, len(nums) + 1)):
            errores.append(f"{tipo}s mal numeradas: {nums}")
    n_tablas_rot = sum(1 for r in rotulos if r.startswith("Tabla "))
    if n_tablas_rot != len(tablas):
        errores.append(f"{len(tablas)} tablas y {n_tablas_rot} rótulos de tabla")
    for tbl in tablas:
        previo = tbl.getprevious()
        if previo is None or nombre_de.get(_estilo_de(previo) or "") != "Titulo rotulo":
            errores.append("tabla sin título en cursiva justo antes")
    for p in cuerpo.iter(qn("w:p")):
        estilo = nombre_de.get(_estilo_de(p) or "", "")
        if estilo == "Source Code":
            continue
        texto = _texto(p)
        if MARCAS.search(texto):
            errores.append(f"marca de Markdown en «{texto[:80]}» ({estilo})")
    encabezados = [
        nombre_de.get(_estilo_de(p) or "", "")
        for p in cuerpo.iterchildren(qn("w:p"))
        if nombre_de.get(_estilo_de(p) or "", "").startswith("Heading")
    ]
    for p in cuerpo.iterchildren(qn("w:p")):
        if _texto(p).strip() == "Referencias" and nombre_de.get(_estilo_de(p) or "") == "Heading 1":
            previo = p.getprevious()
            if previo is None or not _es_salto(previo):
                errores.append("«Referencias» no empieza en página nueva")
    for estilo in doc.styles:
        if estilo.type != WD_STYLE_TYPE.PARAGRAPH or estilo.name in ("Source Code",):
            continue
        rpr = estilo.element.rPr
        rfonts = rpr.find(qn("w:rFonts")) if rpr is not None else None
        if rfonts is not None and any("Theme" in a for a in rfonts.attrib):
            errores.append(f"el estilo {estilo.name} usa una fuente del tema")
    print(
        f"  {ruta.name}: {len(tablas)} tablas, {sum(1 for r in rotulos if r.startswith('Figura'))} figuras, "
        f"encabezados por nivel { {n: encabezados.count(n) for n in sorted(set(encabezados))} }"
    )
    return errores


# =========================================================================================================
# Word: tabla de contenido, PDF y páginas
# =========================================================================================================
SCRIPT_WORD = r"""
$ErrorActionPreference = 'Stop'
$antes = @(Get-Process WINWORD -ErrorAction SilentlyContinue | ForEach-Object { $_.Id })
$w = New-Object -ComObject Word.Application
$w.Visible = $false
$w.DisplayAlerts = 0
$id = (Get-Process WINWORD | Where-Object { $antes -notcontains $_.Id } | Select-Object -First 1).Id
Write-Output "PID=$id"
try {
  $d = $w.Documents.Open('{docx}', $false, $false, $false)
  foreach ($t in $d.TablesOfContents) { $t.Update() }
  $d.Fields.Update() | Out-Null
  $n = $d.ComputeStatistics(2)
  $d.Save()
  $d.ExportAsFixedFormat('{pdf}', 17)
  $d.Close(0)
  Write-Output "PAGINAS=$n"
} finally {
  $w.NormalTemplate.Saved = $true
  $w.Quit(0)
  [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($w)
  # Quit() no siempre termina el proceso: se cierra solo la instancia que abrió este script.
  if ($id) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
}
"""


def word_pdf(ruta: Path) -> int | None:
    """Actualiza la tabla de contenido, cuenta las páginas y exporta el PDF con Word, sobre una copia temporal.

    La copia evita los bloqueos de la carpeta sincronizada (OneDrive). Si Word no termina en 5 minutos, se
    cierra solo el proceso que abrió este script.
    """
    with tempfile.TemporaryDirectory() as tmp:
        copia = Path(tmp) / ruta.name
        shutil.copy2(ruta, copia)
        pdf = copia.with_suffix(".pdf")
        script = SCRIPT_WORD.replace("{docx}", str(copia)).replace("{pdf}", str(pdf))
        proceso = subprocess.Popen(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            salida, error = proceso.communicate(timeout=300)
        except subprocess.TimeoutExpired:
            proceso.kill()
            salida, error = proceso.communicate()
            m = re.search(r"PID=(\d+)", salida or "")
            if m:
                subprocess.run(["taskkill", "/PID", m.group(1), "/F"], capture_output=True)
            print("  Word no terminó en 5 minutos; sin PDF.")
            return None
        m = re.search(r"PAGINAS=(\d+)", salida)
        if not m or not pdf.exists():
            print(f"  Word falló: {error.strip()[:300]}")
            return None
        shutil.copy2(copia, ruta)
        shutil.copy2(pdf, ruta.with_suffix(".pdf"))
        return int(m.group(1))


def _pedir_actualizar_campos(ruta: Path) -> None:
    doc = docx.Document(str(ruta))
    ajustes = doc.settings.element
    e = OxmlElement("w:updateFields")
    e.set(qn("w:val"), "true")
    ajustes.append(e)
    doc.save(str(ruta))


# =========================================================================================================
def generar(documento: Documento, refs: list[Referencia], con_pdf: bool) -> tuple[list[str], int | None]:
    markdown, citadas, faltan = preparar_markdown(documento, refs)
    salida = ENTREGABLES / documento.salida
    with tempfile.TemporaryDirectory() as tmp:
        md = Path(tmp) / f"{documento.id}.md"
        md.write_text(markdown, encoding="utf-8")
        subprocess.run(
            [
                pypandoc.get_pandoc_path(),
                str(md),
                "--from=markdown+lists_without_preceding_blankline+hard_line_breaks-implicit_figures-smart"
                "-auto_identifiers",
                "--to=docx",
                f"--output={salida}",
                f"--reference-doc={PLANTILLA}",
                f"--resource-path={RAIZ}",
                "--syntax-highlighting=none",
                "--wrap=none",
            ],
            check=True,
            cwd=str(RAIZ),
        )
    postprocesar(salida, documento)
    errores = verificar(salida, documento)
    for f in faltan:
        print(f"  aviso: cita sin entrada en referencias.md: {f}")
    print(f"  {len(citadas)} referencias citadas")
    paginas = word_pdf(salida) if con_pdf else None
    if paginas is None:
        _pedir_actualizar_campos(salida)
    return errores, paginas


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sin-pdf", action="store_true", help="no usar Word (sin PDF ni conteo de páginas)")
    parser.add_argument("--solo", choices=[d.id for d in DOCUMENTOS], help="generar un solo documento")
    args = parser.parse_args(argv)
    crear_plantilla(PLANTILLA)
    refs = leer_referencias()
    escribir_por_verificar(refs)
    total = 0
    for documento in DOCUMENTOS:
        if args.solo and documento.id != args.solo:
            continue
        print(f"{documento.salida}")
        errores, paginas = generar(documento, refs, not args.sin_pdf)
        if paginas:
            print(f"  {paginas} páginas")
        for e in errores:
            print(f"  ERROR: {e}")
        total += len(errores)
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
