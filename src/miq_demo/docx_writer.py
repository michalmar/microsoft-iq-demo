"""Minimal, dependency-free and byte-deterministic DOCX writer/reader.

Blocks: ``("title", text)``, ``("h1", text)``, ``("p", text)``, ``("li", text)`` and
``("table", header_cells, rows)``. Zip timestamps and core properties are fixed so identical
input always yields identical bytes.
"""
from __future__ import annotations

import io
import re
import zipfile
from collections.abc import Sequence
from typing import Any
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

Block = tuple[Any, ...]
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_FIXED_TIME = (2000, 1, 1, 0, 0, 0)
_FIXED_ISO = "2000-01-01T00:00:00Z"

_CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>"""

_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>"""

_DOC_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>"""

_STYLES = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="{W_NS}"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri" w:eastAsia="Calibri"/><w:sz w:val="22"/><w:lang w:val="cs-CZ"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style><w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:pPr><w:jc w:val="center"/><w:spacing w:before="0" w:after="240"/></w:pPr><w:rPr><w:b/><w:sz w:val="36"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="240" w:after="80"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="26"/></w:rPr></w:style></w:styles>"""


def _t(text: str) -> str:
    return f'<w:t xml:space="preserve">{escape(text)}</w:t>'


def _para(text: str, style: str | None = None, indent: bool = False, bold: bool = False) -> str:
    ppr = ""
    if style or indent:
        ppr = "<w:pPr>" + (f'<w:pStyle w:val="{style}"/>' if style else "") + \
              ('<w:ind w:left="567" w:hanging="283"/>' if indent else "") + "</w:pPr>"
    rpr = "<w:rPr><w:b/></w:rPr>" if bold else ""
    return f"<w:p>{ppr}<w:r>{rpr}{_t(text)}</w:r></w:p>"


def _table(header: Sequence[str], rows: Sequence[Sequence[str]]) -> str:
    border = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="808080"/>'
                     for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
    out = [f'<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders>{border}</w:tblBorders></w:tblPr>']
    for i, row in enumerate([header, *rows]):
        out.append("<w:tr>")
        for cell in row:
            shade = '<w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="D9E2F3"/></w:tcPr>' if i == 0 else ""
            out.append(f"<w:tc>{shade}{_para(cell, bold=i == 0)}</w:tc>")
        out.append("</w:tr>")
    out.append("</w:tbl>" + _para(""))
    return "".join(out)


def _body(blocks: Sequence[Block]) -> str:
    parts = []
    for kind, *args in blocks:
        if kind == "title":
            parts.append(_para(args[0], "Title"))
        elif kind == "h1":
            parts.append(_para(args[0], "Heading1"))
        elif kind == "p":
            parts.append(_para(args[0]))
        elif kind == "li":
            parts.append(_para("–\u00a0" + args[0], indent=True))
        elif kind == "table":
            parts.append(_table(args[0], args[1]))
        else:
            raise ValueError(f"unknown block kind {kind!r}")
    return "".join(parts)


def build_docx(title: str, blocks: Sequence[Block]) -> bytes:
    document = (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<w:document xmlns:w="{W_NS}"><w:body>'
                f'{_body(blocks)}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
                '<w:pgMar w:top="1417" w:right="1417" w:bottom="1417" w:left="1417" w:header="708" '
                'w:footer="708" w:gutter="0"/></w:sectPr></w:body></w:document>')
    core = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<cp:coreProperties '
            'xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            f"<dc:title>{escape(title)}</dc:title><dc:creator>Contoso Moravia a.s.</dc:creator>"
            f'<dc:language>cs-CZ</dc:language><dcterms:created xsi:type="dcterms:W3CDTF">{_FIXED_ISO}</dcterms:created>'
            f'<dcterms:modified xsi:type="dcterms:W3CDTF">{_FIXED_ISO}</dcterms:modified></cp:coreProperties>')
    parts = [("[Content_Types].xml", _CONTENT_TYPES), ("_rels/.rels", _RELS),
             ("word/_rels/document.xml.rels", _DOC_RELS), ("word/document.xml", document),
             ("word/styles.xml", _STYLES), ("docProps/core.xml", core)]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, content in parts:
            info = zipfile.ZipInfo(name, _FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            z.writestr(info, content.encode("utf-8"))
    return buf.getvalue()


def extract_text(docx: bytes) -> str:
    """Visible text of a DOCX: one line per paragraph, table rows joined with `` | ``; NBSPs become spaces."""
    with zipfile.ZipFile(io.BytesIO(docx)) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    q = lambda tag: f"{{{W_NS}}}{tag}"  # noqa: E731

    def para(p: ET.Element) -> str:
        return "".join(t.text or "" for t in p.iter(q("t")))

    lines: list[str] = []
    for el in root.find(q("body")):
        if el.tag == q("p"):
            lines.append(para(el))
        elif el.tag == q("tbl"):
            for tr in el.iter(q("tr")):
                lines.append(" | ".join(" ".join(para(p) for p in tc.iter(q("p"))) for tc in tr.iter(q("tc"))))
    return re.sub(r"[\u00a0\u202f\u2009]", " ", "\n".join(lines))
