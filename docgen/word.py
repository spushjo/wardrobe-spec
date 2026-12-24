"""Small .docx writer: headings, paragraphs, lists, tables, vector drawings, sections, live page references.

Markup inside strings: **bold**, [text](https://link). A cell may be a string, a list of strings, a Canvas,
or a dict: {"t": text, "b": bold, "al": "l|c|r", "fill": "E6E6E6", "span": 2, "pt": 9, "img": Canvas, "vm": "start|cont", "rot": True}.
"""
import datetime
import re
import zipfile
from xml.sax.saxutils import escape

FONT = "Arial"
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'


def tw(mm):
    return round(mm * 1440 / 25.4)


def attr(s):
    return escape(s, {'"': "&quot;"})


class Doc:
    def __init__(self, title, subject, footer, product):
        self.title, self.subject, self.footer, self.product = title, subject, footer, product
        self.body, self.media, self.links, self.heads, self.nums = [], [], {}, [], []
        self.sections, self.hf = [], []
        self.pages = {}                            # bookmark -> page, filled from the first PDF pass
        self.nid = 0
        self.sect = None

    # ------------------------------------------------ text
    def runs(self, s, bold=False, pt=None, color=None, italic=False):
        out = []
        for m in re.finditer(r"\[([^\]]+)\]\((https?://[^)]+)\)|\*\*(.+?)\*\*|([^*\[]+|[\[*])", s):
            if m.group(1):
                rid = self.links.setdefault(m.group(2), f"rL{len(self.links) + 1}")
                out.append(f'<w:hyperlink r:id="{rid}" w:history="1">{self.run(m.group(1), bold, pt, "000000", True, italic)}</w:hyperlink>')
            elif m.group(3):
                out.append(self.run(m.group(3), True, pt, color, False, italic))
            else:
                out.append(self.run(m.group(4), bold, pt, color, False, italic))
        return "".join(out)

    def run(self, t, bold=False, pt=None, color=None, under=False, italic=False):
        pr = ("<w:b/>" if bold else "") + ("<w:i/>" if italic else "") + (f'<w:color w:val="{color}"/>' if color else "")
        pr += (f'<w:sz w:val="{round(pt * 2)}"/><w:szCs w:val="{round(pt * 2)}"/>' if pt else "") + ('<w:u w:val="single"/>' if under else "")
        t = re.sub(r"(?<=\d) (?=(?:шт|мм|кг|м|ч|л|Н|даН|м²|%|из|×)(?![а-яё]))|(?<=×) (?=\d)|(?<=[+±−≈№]) (?=\d)", "\u00a0", t)
        x = "<w:noBreakHyphen/>".join(f'<w:t xml:space="preserve">{escape(p)}</w:t>' if p else "" for p in re.split(r"(?<=[А-Я])-(?=\d\d)", t))
        return f'<w:r>{f"<w:rPr>{pr}</w:rPr>" if pr else ""}{x}</w:r>'

    def para(self, inner, style=None, al=None, before=None, after=None, keep=False, brk=False, num=None, extra=""):
        pr = f'<w:pStyle w:val="{style}"/>' if style else ""
        pr += "<w:keepNext/>" if keep else ""
        pr += "<w:pageBreakBefore/>" if brk else ""
        pr += f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{num}"/></w:numPr>' if num else ""
        pr += extra
        if before is not None or after is not None:
            pr += "<w:spacing" + (f' w:before="{round(before * 20)}"' if before is not None else "") + (f' w:after="{round(after * 20)}"' if after is not None else "") + "/>"
        pr += f'<w:jc w:val="{ {"l": "left", "c": "center", "r": "right"}[al] }"/>' if al else ""
        return f'<w:p>{f"<w:pPr>{pr}</w:pPr>" if pr else ""}{inner}</w:p>'

    def p(self, s, style=None, bold=False, pt=None, color=None, italic=False, **k):
        self.body.append(self.para(self.runs(s, bold, pt, color, italic), style, **k))

    def heading(self, s, level=1, brk=False, kicker=None, chapter=None):
        """kicker: small line above the heading; chapter: the same line, but a level 1 heading for the outline."""
        if chapter:
            n = len(self.heads) + 1
            self.heads.append((f"_h{n:03d}", chapter, 1))
            inner = f'<w:bookmarkStart w:id="{n}" w:name="_h{n:03d}"/>{self.run(chapter, False, 8.5, "404040")}<w:bookmarkEnd w:id="{n}"/>'
            plain = '<w:pBdr><w:bottom w:val="nil"/></w:pBdr>'
            self.body.append(self.para(inner, "Heading1", brk=brk, extra=plain, before=0, after=2))
            brk = False
        elif kicker:
            self.body.append(self.para(self.runs(kicker), "Kicker", brk=brk, keep=True))
            brk = False
        n = len(self.heads) + 1
        name = f"_h{n:03d}"
        self.heads.append((name, s, level))
        inner = f'<w:bookmarkStart w:id="{n}" w:name="{name}"/>{self.run(s)}<w:bookmarkEnd w:id="{n}"/>'
        self.body.append(self.para(inner, f"Heading{level}", brk=brk))
        return name

    def pageref(self, mark, pt=None):
        z = f'<w:rPr><w:sz w:val="{round(pt * 2)}"/></w:rPr>' if pt else ""
        r = lambda x: f"<w:r>{z}{x}</w:r>"
        return (r('<w:fldChar w:fldCharType="begin"/>') + r(f'<w:instrText xml:space="preserve"> PAGEREF {mark} \\h </w:instrText>')
                + r('<w:fldChar w:fldCharType="separate"/>') + r(f"<w:t>{self.pages.get(mark, '00')}</w:t>") + r('<w:fldChar w:fldCharType="end"/>'))

    def numbered(self, items, style="Steps"):
        self.nums.append("dec")
        k = len(self.nums) + 1                      # numId 1 is the bullet list
        for s in items:
            self.body.append(self.para(self.runs(s), style, num=k))

    def bullets(self, items, style="Bullets"):
        for s in items:
            self.body.append(self.para(self.runs(s), style, num=1))

    # ------------------------------------------------ pictures
    def picture(self, c, w=None):
        """Inline drawing: SVG with a PNG copy for programs that cannot show SVG."""
        self.media.append(c)
        k = len(self.media)
        f = (w / c.w) if w else 1
        cx, cy = round(c.w * f * 36000), round(c.h * f * 36000)
        return (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{k}" name="Рисунок {k}" descr="{attr(c.title)}"/>'
                '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                f'<pic:pic><pic:nvPicPr><pic:cNvPr id="{k}" name="fig{k}"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="rP{k}"><a:extLst><a:ext uri="{{96DAC541-7B7A-43D3-8B79-37D633B846F1}}">'
                f'<asvg:svgBlip xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main" r:embed="rS{k}"/></a:ext></a:extLst></a:blip><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
                f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>')

    def figure(self, c, caption=None, before=2, after=2, al="c"):
        self.body.append(self.para(self.picture(c), "Figure", al=al, before=before, after=0 if caption else after, keep=bool(caption)))
        if caption:
            self.p(caption, "Caption")

    # ------------------------------------------------ tables
    def cell(self, v, w, pt, al, bold=False, fill=None, valign="center", pad=None):
        d = v if isinstance(v, dict) else {"t": v}
        t = d.get("t", "")
        al, pt, bold, fill = d.get("al", al), d.get("pt", pt), d.get("b", bold), d.get("fill", fill)
        pr = f'<w:tcW w:w="{w}" w:type="dxa"/>' + (f'<w:gridSpan w:val="{d["span"]}"/>' if d.get("span", 1) > 1 else "")
        pr += {"start": '<w:vMerge w:val="restart"/>', "cont": "<w:vMerge/>"}.get(d.get("vm"), "")
        pr += d.get("borders", "")
        pr += f'<w:shd w:val="clear" w:color="auto" w:fill="{fill}"/>' if fill else ""
        if d.get("rot"):
            pr += '<w:textDirection w:val="btLr"/>'
        pr += f'<w:vAlign w:val="{d.get("va", valign)}"/>'
        img = d.get("img") or (t if hasattr(t, "svg") else None)
        ps = []
        if img is not None and not isinstance(t, str):
            t = ""
        if img is not None:
            ps.append(self.para(self.picture(img), "Cell", al="c"))
        if t or img is None:
            for s in (t if isinstance(t, list) else [t]):
                ps.append(self.para(s[1:] if s.startswith("\x00") else self.runs(str(s), bold, pt), "Cell", al=al))
        return f'<w:tc><w:tcPr>{pr}</w:tcPr>{"".join(ps)}</w:tc>'

    def table(self, rows, widths, head=1, pt=9, al=None, fill="E6E6E6", line=4, height=None, exact=False, after=6, pad=(0.6, 1.4), keep=False, borders=None,
              split=False, valign="center", zebra=False, indent=0):
        """rows: lists of cells; widths in mm; the first `head` rows repeat on every page."""
        W = [tw(w) for w in widths]
        al = al or ["l"] * len(W)
        sides = "".join(f'<w:{s} w:val="single" w:sz="{line}" w:space="0" w:color="000000"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
        out = [f'<w:tbl><w:tblPr><w:tblW w:w="{sum(W)}" w:type="dxa"/>' + (f'<w:tblInd w:w="{tw(indent)}" w:type="dxa"/>' if indent else "") + f'<w:tblBorders>{borders if borders is not None else sides}</w:tblBorders><w:tblLayout w:type="fixed"/>'
               f'<w:tblCellMar><w:top w:w="{tw(pad[0])}" w:type="dxa"/><w:left w:w="{tw(pad[1])}" w:type="dxa"/><w:bottom w:w="{tw(pad[0])}" w:type="dxa"/><w:right w:w="{tw(pad[1])}" w:type="dxa"/></w:tblCellMar>'
               '</w:tblPr><w:tblGrid>' + "".join(f'<w:gridCol w:w="{w}"/>' for w in W) + "</w:tblGrid>"]
        for i, row in enumerate(rows):
            h = height[i] if isinstance(height, (list, tuple)) else height
            pr = "" if split else "<w:cantSplit/>"
            pr += f'<w:trHeight w:val="{tw(h)}" w:hRule="{"exact" if exact else "atLeast"}"/>' if h else ""
            pr += "<w:tblHeader/>" if i < head else ""
            cells, k = [], 0
            for v in row:
                sp = v.get("span", 1) if isinstance(v, dict) else 1
                cells.append(self.cell(v, sum(W[k:k + sp]), pt, "c" if i < head and not (isinstance(v, dict) and "al" in v) else al[k], i < head, fill if i < head else ("F4F4F4" if zebra and i % 2 == 0 else None), valign))
                k += sp
            assert k == len(W), f"{k} cells for {len(W)} columns: {row}"
            r = f'<w:tr><w:trPr>{pr}</w:trPr>{"".join(cells)}</w:tr>'
            if (keep and i < len(rows) - 1) or i < head:
                r = r.replace('<w:pStyle w:val="Cell"/>', '<w:pStyle w:val="Cell"/><w:keepNext/>')
            out.append(r)
        out.append("</w:tbl>")
        self.body.append("".join(out))
        self.body.append(self.para("", "Gap", extra=f'<w:spacing w:before="0" w:after="0" w:line="{max(20, round(after * 20))}" w:lineRule="exact"/>'))

    def box(self, label, items, width=176, kind="check", pt=10, after=4):
        """Control, stop or mistake box: thick bar on the left, label on top."""
        bar = {"check": 36, "stop": 48, "warn": 18, "note": 12}[kind]
        style = {"check": "single", "stop": "single", "warn": "single", "note": "single"}[kind]
        b = f'<w:left w:val="{style}" w:sz="{bar}" w:space="0" w:color="000000"/>'
        if kind == "stop":
            b = "".join(f'<w:{s} w:val="single" w:sz="12" w:space="0" w:color="000000"/>' for s in ("top",)) + b + "".join(
                f'<w:{s} w:val="single" w:sz="12" w:space="0" w:color="000000"/>' for s in ("bottom", "right"))
        rows = items if isinstance(items, list) else [items]
        ps = [f"**{label}** {rows[0]}"] + rows[1:]
        fill = {"check": "F0F0F0", "stop": None, "warn": None, "note": "F7F7F7"}[kind]
        self.table([[{"t": ps, "fill": fill}]], [width], head=0, pt=pt, borders=b, pad=(1.0, 2.4), after=after)

    # ------------------------------------------------ sections
    def section(self, land=False, margins=(17, 14, 15, 20), header=True, head_right=""):
        """Starts a section. margins: top, right, bottom, left in mm."""
        if self.sect is not None:
            self.body.append(f"<w:p><w:pPr><w:pStyle w:val=\"Gap\"/>{self.sectpr(self.sect)}</w:pPr></w:p>")
        self.sect = {"land": land, "m": margins, "header": header, "right": head_right}
        self.hf.append(self.sect)
        self.sect["k"] = len(self.hf)

    def sectpr(self, s):
        w, h = (297, 210) if s["land"] else (210, 297)
        t, r, b, l = s["m"]
        k = s["k"]
        refs = f'<w:headerReference w:type="default" r:id="rH{k}"/><w:footerReference w:type="default" r:id="rF{k}"/>'
        return (f'<w:sectPr>{refs}<w:type w:val="nextPage"/><w:pgSz w:w="{tw(w)}" w:h="{tw(h)}"{" w:orient=" + chr(34) + "landscape" + chr(34) if s["land"] else ""}/>'
                f'<w:pgMar w:top="{tw(t)}" w:right="{tw(r)}" w:bottom="{tw(b)}" w:left="{tw(l)}" w:header="{tw(7)}" w:footer="{tw(6)}" w:gutter="0"/></w:sectPr>')

    def hdr(self, s):
        w = tw((297 if s["land"] else 210) - s["m"][1] - s["m"][3])
        if not s["header"]:
            return "<w:p><w:pPr><w:pStyle w:val=\"Gap\"/></w:pPr></w:p>", "<w:p><w:pPr><w:pStyle w:val=\"Gap\"/></w:pPr></w:p>"
        tab = f'<w:tabs><w:tab w:val="clear" w:pos="4677"/><w:tab w:val="clear" w:pos="9355"/><w:tab w:val="right" w:pos="{w}"/></w:tabs>'
        fld = lambda c: f'<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> {c} </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>'
        h = f'<w:p><w:pPr><w:pStyle w:val="Header"/>{tab}</w:pPr>{self.runs("**" + self.product + "** · " + self.title)}<w:r><w:tab/></w:r>{self.runs(s["right"])}</w:p>'
        f = f'<w:p><w:pPr><w:pStyle w:val="Footer"/>{tab}</w:pPr>{self.runs(self.footer)}<w:r><w:tab/></w:r>{self.runs("стр. ")}{fld("PAGE")}{self.runs(" из ")}{fld("NUMPAGES")}</w:p>'
        return h, f

    # ------------------------------------------------ file
    def save(self, path, png=True):
        ct = [f'<Default Extension="{e}" ContentType="{t}"/>' for e, t in (("rels", "application/vnd.openxmlformats-package.relationships+xml"), ("xml", "application/xml"), ("png", "image/png"), ("svg", "image/svg+xml"))]
        W = "application/vnd.openxmlformats-officedocument.wordprocessingml."
        parts = {"document": "document.main", "styles": "styles", "numbering": "numbering", "settings": "settings", "fontTable": "fontTable"}
        ct += [f'<Override PartName="/word/{n}.xml" ContentType="{W}{t}+xml"/>' for n, t in parts.items()]
        rel = [f'<Relationship Id="r{n}" Type="{REL}/{n}" Target="{n}.xml"/>' for n in ("styles", "numbering", "settings", "fontTable")]
        rel += [f'<Relationship Id="{i}" Type="{REL}/hyperlink" Target="{attr(u)}" TargetMode="External"/>' for u, i in self.links.items()]
        files = {}
        for s in self.hf:
            k = s["k"]
            h, f = self.hdr(s)
            for tag, x, name, rid in (("hdr", h, f"header{k}", f"rH{k}"), ("ftr", f, f"footer{k}", f"rF{k}")):
                files[f"word/{name}.xml"] = f"{HEAD}<w:{tag} {NS}>{x}</w:{tag}>"
                kind = "header" if tag == "hdr" else "footer"
                ct.append(f'<Override PartName="/word/{name}.xml" ContentType="{W}{kind}+xml"/>')
                rel.append(f'<Relationship Id="{rid}" Type="{REL}/{kind}" Target="{name}.xml"/>')
        for k in range(1, len(self.media) + 1):
            rel += [f'<Relationship Id="rP{k}" Type="{REL}/image" Target="media/fig{k:03d}.png"/>', f'<Relationship Id="rS{k}" Type="{REL}/image" Target="media/fig{k:03d}.svg"/>']
        ct += ['<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>',
               '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>']
        now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        files["[Content_Types].xml"] = f'{HEAD}<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">{"".join(ct)}</Types>'
        files["_rels/.rels"] = (f'{HEAD}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="{REL}/officeDocument" Target="word/document.xml"/>'
                                '<Relationship Id="r2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
                                f'<Relationship Id="r3" Type="{REL}/extended-properties" Target="docProps/app.xml"/></Relationships>')
        files["docProps/core.xml"] = (f'{HEAD}<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
                                      f'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"><dc:title>{escape(self.title)}</dc:title><dc:subject>{escape(self.subject)}</dc:subject><dc:language>ru-RU</dc:language>'
                                      f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created><dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified></cp:coreProperties>')
        files["docProps/app.xml"] = f'{HEAD}<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Application>docgen</Application></Properties>'
        files["word/_rels/document.xml.rels"] = f'{HEAD}<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{"".join(rel)}</Relationships>'
        last = self.body[-1:]
        files["word/document.xml"] = f'{HEAD}<w:document {NS}><w:body>{"".join(self.body)}{self.sectpr(self.sect)}</w:body></w:document>'
        files["word/styles.xml"] = styles()
        files["word/numbering.xml"] = numbering(self.nums)
        files["word/settings.xml"] = (f'{HEAD}<w:settings {NS}><w:zoom w:percent="100"/><w:defaultTabStop w:val="708"/><w:characterSpacingControl w:val="doNotCompress"/>'
                                      '<w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat><w:themeFontLang w:val="ru-RU"/><w:decimalSymbol w:val=","/><w:listSeparator w:val=";"/></w:settings>')
        files["word/fontTable.xml"] = f'{HEAD}<w:fonts {NS}><w:font w:name="{FONT}"><w:panose1 w:val="020B0604020202020204"/><w:charset w:val="CC"/><w:family w:val="swiss"/><w:pitch w:val="variable"/></w:font></w:fonts>'
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            for n in ["[Content_Types].xml"] + [f for f in files if f != "[Content_Types].xml"]:
                z.writestr(n, files[n])
            for k, c in enumerate(self.media, 1):
                z.writestr(f"word/media/fig{k:03d}.svg", c.svg())
                z.writestr(f"word/media/fig{k:03d}.png", c.png(200 if png else 40))


def styles():
    f = f'<w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:eastAsia="{FONT}" w:cs="{FONT}"/>'

    def st(i, name, pt, before=0, after=0, line=None, bold=False, extra="", based="Normal", nxt=None, rpr="", q=True, color=None):
        ln = f' w:line="{line}" w:lineRule="auto"' if line else ""
        # order inside pPr is fixed by the schema: extra carries keepNext, borders, indents already in order
        a, b = (extra + "||").split("||")[:2]
        return (f'<w:style w:type="paragraph" w:styleId="{i}"{" w:customStyle=" + chr(34) + "1" + chr(34) if i in CUSTOM else ""}><w:name w:val="{name}"/>' + (f'<w:basedOn w:val="{based}"/>' if based else "")
                + (f'<w:next w:val="{nxt}"/>' if nxt else "") + ("<w:qFormat/>" if q else "")
                + f'<w:pPr>{a}<w:spacing w:before="{round(before * 20)}" w:after="{round(after * 20)}"{ln}/>{b}</w:pPr><w:rPr>{f if not based else ""}{"<w:b/><w:bCs/>" if bold else ""}{rpr}{f"<w:color w:val={chr(34)}{color}{chr(34)}/>" if color else ""}<w:sz w:val="{round(pt * 2)}"/><w:szCs w:val="{round(pt * 2)}"/></w:rPr></w:style>')
    CUSTOM = {"Kicker", "Steps", "Bullets", "Cell", "Figure", "Gap", "Meta", "Small", "Lead"}
    line = lambda side, sz, sp: f'<w:pBdr><w:{side} w:val="single" w:sz="{sz}" w:space="{sp}" w:color="000000"/></w:pBdr>'
    s = [f'{HEAD}<w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr>{f}<w:sz w:val="20"/><w:szCs w:val="20"/><w:lang w:val="ru-RU" w:eastAsia="ru-RU" w:bidi="ar-SA"/></w:rPr></w:rPrDefault><w:pPrDefault/></w:docDefaults>',
         '<w:style w:type="character" w:default="1" w:styleId="DefaultParagraphFont"><w:name w:val="Default Paragraph Font"/><w:uiPriority w:val="1"/><w:semiHidden/></w:style>',
         '<w:style w:type="table" w:default="1" w:styleId="TableNormal"><w:name w:val="Normal Table"/><w:uiPriority w:val="99"/><w:semiHidden/><w:tblPr><w:tblInd w:w="0" w:type="dxa"/><w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="0" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>',
         st("Normal", "Normal", 10, 0, 4, 264, based=None).replace('w:styleId="Normal"', 'w:default="1" w:styleId="Normal"'),
         st("Title", "Title", 24, 0, 2, bold=True, nxt="Normal"),
         st("Heading1", "heading 1", 17, 0, 6, bold=True, extra="<w:keepNext/><w:keepLines/>" + line("bottom", 12, 3) + "||" + '<w:outlineLvl w:val="0"/>', nxt="Normal"),
         st("Heading2", "heading 2", 14, 0, 4, bold=True, extra="<w:keepNext/><w:keepLines/>" + line("bottom", 8, 3) + "||" + '<w:outlineLvl w:val="1"/>', nxt="Normal"),
         st("Heading3", "heading 3", 11, 7, 3, bold=True, extra="<w:keepNext/><w:keepLines/>||" + '<w:outlineLvl w:val="2"/>', nxt="Normal"),
         st("Kicker", "Kicker", 8.5, 0, 2, rpr='<w:caps/><w:color w:val="404040"/><w:spacing w:val="16"/>', nxt="Heading2"),
         st("Lead", "Lead", 11, 0, 5, 264),
         st("Meta", "Meta", 10, 0, 2, 252),
         st("Steps", "Steps", 11.5, 0, 3, 259), st("Bullets", "Bullets", 10, 0, 2, 259),
         st("Cell", "Cell", 9, 0, 0, 250), st("Small", "Small", 8.5, 0, 3, 250),
         st("Figure", "Figure", 10, 2, 0), st("Gap", "Gap", 1, 0, 0),
         st("Caption", "caption", 9, 1.5, 5, extra="||<w:jc w:val=\"center\"/>", color="000000"),
         st("Header", "header", 8, extra=line("bottom", 4, 2) + "||", q=False), st("Footer", "footer", 8, extra=line("top", 4, 2) + "||", q=False), "</w:styles>"]
    return "".join(s)


def numbering(nums):
    lvl = lambda fmt, txt, ind, hang, rpr="": (f'<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/><w:lvlText w:val="{txt}"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="{tw(ind)}" w:hanging="{tw(hang)}"/></w:pPr>{rpr}</w:lvl>')
    s = [f'{HEAD}<w:numbering {NS}>',
         '<w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="singleLevel"/>' + lvl("bullet", "–", 5, 5, f'<w:rPr><w:rFonts w:ascii="{FONT}" w:hAnsi="{FONT}" w:cs="{FONT}"/></w:rPr>') + "</w:abstractNum>",
         '<w:abstractNum w:abstractNumId="1"><w:multiLevelType w:val="singleLevel"/>' + lvl("decimal", "%1.", 7, 7, "<w:rPr><w:b/></w:rPr>") + "</w:abstractNum>",
         '<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>']
    for k in range(len(nums)):
        s.append(f'<w:num w:numId="{k + 2}"><w:abstractNumId w:val="1"/><w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>')
    return "".join(s) + "</w:numbering>"
