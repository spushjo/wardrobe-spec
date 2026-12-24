"""Builds both Word documents from the model and exports them to PDF.

    pip install pymupdf
    python docgen/make.py                 both documents, .docx and .pdf, into out/
    python docgen/make.py --pages DIR     also turns every page into an image in DIR
    python docgen/make.py --only 1|2      one document only

Products, links and prices come from model/prices.json through estimate.py, which also writes «Смета».
Nothing is written while model/check.py fails. The PDF export needs Microsoft Word on Windows.
The first PDF tells on which page every heading stands; the document is built again when a page number has changed.
"""
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pymupdf  # noqa: E402

import assembly  # noqa: E402
import canvas  # noqa: E402
import estimate  # noqa: E402
import scene  # noqa: E402
import steps  # noqa: E402
import stepfigs  # noqa: E402
import views  # noqa: E402
import word  # noqa: E402
import workfigs  # noqa: E402
import workshop  # noqa: E402

OUT = scene.ROOT / "out"


def to_pdf(docx, pdf):
    ps = Path(__file__).with_name("topdf.ps1")
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps), "-in", str(docx), "-out", str(pdf)], capture_output=True)
    if r.returncode or not Path(pdf).exists():
        raise SystemExit("Word could not export " + str(docx) + "\n" + r.stderr.decode("cp866", "replace"))


def readable(src, dst):
    """Word leaves gaps in the PDF table "glyph -> character": the page looks right, but searching for «С-01» finds nothing.
    The table is written again from the Arial fonts themselves; what is drawn does not change."""
    with pymupdf.open(src) as d:
        used, fonts = {0: set(), 1: set()}, {}
        for p in d:
            for s in p.get_texttrace():
                used[int("Bold" in s["font"])] |= {c[1] for c in s["chars"]}
            fonts.update({f[0]: int("Bold" in f[3]) for f in p.get_fonts() if "Arial" in f[3] and f[5] == "Identity-H"})
        cmap = {}
        for b in used:
            F = pymupdf.Font(fontfile=canvas.FONTS[b])
            ch = {F.has_glyph(u): u for u in reversed(F.valid_codepoints()) if u < 0x10000}
            rows = [f"<{g:04X}> <{ch[g]:04X}>" for g in sorted(used[b]) if g in ch]
            blocks = "".join(f"{len(r)} beginbfchar\n" + "\n".join(r) + "\nendbfchar\n" for r in (rows[i:i + 100] for i in range(0, len(rows), 100)))
            cmap[b] = ("/CIDInit /ProcSet findresource begin 12 dict begin begincmap\n/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n"
                       "/CMapName /Adobe-Identity-UCS def /CMapType 2 def\n1 begincodespacerange\n<0000> <FFFF>\nendcodespacerange\n" + blocks
                       + "endcmap CMapName currentdict /CMap defineresource pop end end").encode("ascii")
        for x, b in fonts.items():
            kind, ref = d.xref_get_key(x, "ToUnicode")
            if kind == "xref":
                d.update_stream(int(ref.split()[0]), cmap[b])
        d.save(dst, garbage=1, deflate=True)


def heading_pages(doc, pdf):
    """Bookmark -> page number, read from the PDF outline (Word writes it from the headings, in order)."""
    with pymupdf.open(pdf) as d:
        toc = d.get_toc()
    norm = lambda s: re.sub(r"\s+", " ", re.sub("[\u2010\u2011\u00ad]", "-", s)).strip()
    got, want = [norm(t[1]) for t in toc], [norm(h[1]) for h in doc.heads]
    if got != want:
        k = next((i for i, (a, b) in enumerate(zip(got, want)) if a != b), min(len(got), len(want)))
        raise SystemExit(f"the PDF outline does not match the headings of the document at entry {k + 1}: {got[k:k + 3]} / {want[k:k + 3]}")
    return {h[0]: t[2] for h, t in zip(doc.heads, toc)}


def build(name, make, pages_dir=None):
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        cache = Path(tempfile.gettempdir()) / f"docgen-pages-{len(name)}.json"
        known = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
        for _ in range(3):                       # one pass when the page numbers of the last build still hold
            doc = make(known)
            doc.save(tmp / "final.docx")
            to_pdf(tmp / "final.docx", tmp / "final.pdf")
            found = heading_pages(doc, tmp / "final.pdf")
            if found == known:
                break
            known = found
        else:
            raise SystemExit("page numbers keep moving")
        cache.write_text(json.dumps(known), encoding="utf-8")
        readable(tmp / "final.pdf", tmp / "out.pdf")
        (tmp / "out.pdf").replace(tmp / "final.pdf")
        for ext in ("docx", "pdf"):
            (OUT / f"{name}.{ext}").write_bytes((tmp / f"final.{ext}").read_bytes())
    pdf = pymupdf.open(OUT / f"{name}.pdf")
    n = len(pdf)
    if pages_dir:
        d = Path(pages_dir)
        d.mkdir(parents=True, exist_ok=True)
        for old in d.glob("*.png"):
            old.unlink()
        for i, p in enumerate(pdf, 1):
            p.get_pixmap(dpi=100).save(d / f"{i:02d}.png")
    print(f"out/{name}.docx, .pdf: {n} pages")
    return doc


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    arg = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
    only, pages = arg("--only"), arg("--pages")
    S = scene.load()
    F = stepfigs.Figs(S)
    V = views.Views(S, F)
    B = steps.StepBook(S, F)
    P = S["P"]
    E = estimate.load(S, len(F.track_points()))      # products, links and prices
    rev = re.search(r"revision (\d+), (\d{4})-(\d\d)-(\d\d)", S["raw"]["about"]["spec"])
    issue = f"Выпуск {S['raw']['about']['issue']} от {rev[4]}.{rev[3]}.{rev[2]} · по SPEC, ред. {rev[1]}" + (" · размеры номинальные" if P["_nominal"] else " · размеры по замеру")
    order = S["raw"]["about"]["order"]

    def one(pg):
        d = word.Doc("Инструкция по сборке", order, issue, P["_product"])
        d.pages = pg
        d.legend = V.legend()
        assembly.write(d, S, F, V, B, order, E)
        return d
    if only != "2":
        build("Инструкция по сборке", one, pages and Path(pages) / "1")

    def two(pg):
        d = word.Doc("Производственная спецификация", order, issue, P["_product"])
        d.pages = pg
        workshop.write(d, S, workfigs.Work(S), V, B, order, E)
        return d
    if only != "1":
        build("Производственная спецификация", two, pages and Path(pages) / "2")


if __name__ == "__main__":
    main()
