"""Reads the numbers back out of the finished documents and compares them with the model.

    python docgen/verify.py               compare out/*.docx and *.pdf with model/, write docgen/verification.txt
    python docgen/verify.py --selftest    plant errors in copies of the documents; every one must be found
    python docgen/verify.py --selftest 1/3   every third of them, to run the parts side by side

Nothing is imported from the scripts that wrote the documents. Expected values come from model/params.json, build.py and check.py.
Tables and text are read from word/document.xml, drawings from the SVG files inside the .docx: printed numbers, the length
of every dimension line, and the positions of holes and panels measured on paper.
"""
import json
import math
import re
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "model"))
import build  # noqa: E402
import check  # noqa: E402

A, B = "Инструкция по сборке", "Производственная спецификация"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
NUM = r"\d+(?:,\d+)?"


def val(s):
    return float(s.replace(",", ".").replace("−", "-").replace(" ", ""))


def nums(s):
    return [val(x) for x in re.findall(NUM, s)]


def show(v):
    return f"{v:g}".replace(".", ",")


# ---------------------------------------------------------------- reading
class Svg:
    def __init__(self, s, title, file):
        self.title, self.file = title, file
        self.texts = [{"x": float(m[1]) / 10, "y": float(m[2]) / 10, "s": m[3].replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")}
                      for m in re.finditer(r'<text x="([-\d.]+)" y="([-\d.]+)"[^>]*>([^<]*)</text>', s)]
        self.dims = [{"a": (float(m[1]), float(m[2])), "b": (float(m[3]), float(m[4])), "k": float(m[5]), "real": m[6] == "1", "s": m[7]}
                     for m in re.finditer(r"<!--dim (\S+) (\S+) (\S+) (\S+) (\S+) (\d) (.*?)-->", s)]
        self.circles = [{"x": float(m[1]) / 10, "y": float(m[2]) / 10, "r": float(m[3]) / 10, "w": float(m[4]) / 10}
                        for m in re.finditer(r'<circle cx="([-\d.]+)" cy="([-\d.]+)" r="([-\d.]+)"[^>]*?stroke-width="([\d.]+)"', s)]
        self.paths = []
        for m in re.finditer(r'<path d="M([^"]*?)(Z?)" fill="([^"]*)"([^>]*)/>', s):
            w = re.search(r'stroke-width="([\d.]+)"', m[4])
            self.paths.append({"p": [tuple(float(v) / 10 for v in q.split()) for q in m[1].split("L")], "closed": bool(m[2]), "fill": m[3],
                               "w": float(w[1]) / 10 if w else 0, "dash": "dasharray" in m[4]})

    def rects(self, w, dash=False):
        out = []
        for p in self.paths:
            if p["closed"] and len(p["p"]) == 4 and abs(p["w"] - w) < 0.005 and p["dash"] == dash:
                xs, ys = [q[0] for q in p["p"]], [q[1] for q in p["p"]]
                out.append((min(xs), min(ys), max(xs), max(ys)))
        return out


class Doc:
    def __init__(self, path):
        z = zipfile.ZipFile(path)
        rel = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("word/_rels/document.xml.rels"))}
        self.figs, self.links = [], []

        def text(e):
            out = []
            for n in e.iter():
                if n.tag == W + "t":
                    out.append(n.text or "")
                elif n.tag == W + "noBreakHyphen":
                    out.append("-")
                elif n.tag.endswith("}inline"):
                    title = next(x for x in n if x.tag.endswith("docPr")).get("descr")
                    rid = next(v for x in n.iter() if x.tag.endswith("svgBlip") for k, v in x.attrib.items() if k.endswith("embed"))
                    self.figs.append(Svg(z.read("word/" + rel[rid]).decode("utf-8"), title, "word/" + rel[rid]))
                    out.append(f"\x01{len(self.figs) - 1}\x01")
            return "".join(out).replace("\u00a0", " ")
        for h in ET.fromstring(z.read("word/document.xml")).iter(W + "hyperlink"):
            rid = next((v for k, v in h.attrib.items() if k.endswith("}id")), None)
            if rid:
                self.links.append(("".join(t.text or "" for t in h.iter(W + "t")).replace("\u00a0", " "), rel[rid]))
        self.blocks = []
        for e in ET.fromstring(z.read("word/document.xml")).find(W + "body"):
            if e.tag == W + "p":
                st = e.find(f"{W}pPr/{W}pStyle")
                t = text(e)
                if t:
                    self.blocks.append(("p", t, st.get(W + "val") if st is not None else ""))
            elif e.tag == W + "tbl":
                self.blocks.append(("t", [["\n".join(text(p) for p in c.findall(W + "p")) for c in r.findall(W + "tc")] for r in e.findall(W + "tr")], ""))

    def tables(self, *head):
        """Tables whose first row starts with these cells."""
        return [b[1] for b in self.blocks if b[0] == "t" and [c.strip() for c in b[1][0][:len(head)]] == list(head)]

    def after(self, heading):
        """Blocks from one heading to the next of the same or a higher level."""
        out, lv = [], None
        for b in self.blocks:
            m = re.fullmatch(r"Heading(\d)", b[2])
            if m and b[1] == heading:
                lv = int(m[1])
            elif lv and m and int(m[1]) <= lv:
                break
            elif lv:
                out.append(b)
        return out

    def words(self):
        for b in self.blocks:
            for t in ([b[1]] if b[0] == "p" else [c for r in b[1] for c in r]):
                yield re.sub("\x01\\d+\x01", " ", t)


class Result:
    def __init__(self):
        self.rows = []

    def add(self, name, n, bad):
        self.rows.append((name, n, bad))

    @property
    def bad(self):
        return sum(len(b) for _, _, b in self.rows)


class Cmp:
    """Counts comparisons and keeps the differences."""
    def __init__(self, R, name):
        self.R, self.name, self.n, self.bad = R, name, 0, []

    def eq(self, where, got, want):
        self.n += 1
        same = abs(got - want) < 1e-6 if isinstance(got, (int, float)) and isinstance(want, (int, float)) else got == want
        if not same:
            self.bad.append(f"{where}: document {got}, model {want}")

    def ok(self, cond, msg):
        self.n += 1
        if not cond:
            self.bad.append(msg)

    def __enter__(self):
        return self

    def __exit__(self, t, e, tb):
        if t is not None:                            # a table that cannot be read is a difference too
            self.bad.append(f"cannot be read: {t.__name__}: {e}")
        self.R.add(self.name, self.n, self.bad)
        return True


# ---------------------------------------------------------------- the model
class Model:
    def __init__(self):
        self.R, self.M, self.P, _ = check.run()
        if self.R.fails:
            raise SystemExit("model/check.py fails")
        self.raw = json.loads((ROOT / "model" / "params.json").read_text(encoding="utf-8"))
        self.D = {k: e["value"] for g in self.raw["documents"].values() if isinstance(g, dict) for k, e in g.items()}
        self.parts = self.M["parts"]
        self.hw = {h["name"]: h["qty"] for h in self.M["hardware"]} if isinstance(self.M["hardware"][0], dict) else {h[0]: h[1] for h in self.M["hardware"]}
        self.shop = json.loads((ROOT / "model" / "prices.json").read_text(encoding="utf-8"))
        self.body = [n for n, q in self.parts.items() if q["W"] and n != "Д-01"]
        self.door = [n for n in self.parts if n not in self.body]


def holes(q):
    """Holes of a part as (direction, along, from the front, through the thickness, diameter, depth, countersink)."""
    c = Counter()
    for h in q["holes"]:
        L, w, T = h["p"]
        d = h["dir"]
        c[(d, None if d == "-L" else L, None if d == "+W" else w, None if d[1] == "T" else T, h["dia"], h["depth"], h["head"])] += 1
    return c


FACES = {"правая пласть": "-T", "верхняя пласть": "-T", "нижняя пласть": "+T", "верхний торец": "-L", "правый торец": "-L", "кромка к полке": "+W"}


# ---------------------------------------------------------------- the workshop document
def workshop(R, m, d):
    P, parts = m.P, m.parts
    with Cmp(R, "Cut list: sizes, quantities, edging, grain, holes") as c:
        t = d.tables("№", "Деталь", "Материал", "Готовый размер")[0]
        c.eq("parts listed", sorted(r[0] for r in t[1:]), sorted(m.body))
        for r in t[1:]:
            q = parts[r[0]]
            c.eq(f"{r[0]} name", r[1], q["name"])
            c.eq(f"{r[0]} finished size", nums(r[3]), [q["L"], q["W"]])
            c.eq(f"{r[0]} cutting size", nums(r[4]), [q["cut_L"], q["cut_W"]])
            c.eq(f"{r[0]} thickness", nums(r[5]), [q["T"]])
            c.eq(f"{r[0]} quantity", nums(r[6]), [q["qty"]])
            names = lambda t: sorted({"левый торец": "оба торца", "правый торец": "оба торца", "свободная кромка": "низ", "перед": "перёд"}.get(k, k) for k, v in q["edges"].items() if v == t)
            thick = [x for x in r[7].split(", ") if x not in ("—", "декор")]
            c.eq(f"{r[0]} edging 2", thick, names(P["e_main"]))
            c.eq(f"{r[0]} edging 0.4", sorted(x for x in r[8].split(", ") if x != "—"), sorted(set(names(P["e_thin"]))))
            c.eq(f"{r[0]} grain", r[9] == "вдоль", q["grain"].startswith("вдоль"))
            c.eq(f"{r[0]} holes", nums(r[10]) or [0], [len(q["holes"])])
            c.eq(f"{r[0]} cut + edge = finished", q["cut_W"] + sum(v for k, v in q["edges"].items() if v == P["e_main"]), q["W"])
    with Cmp(R, "Doors and tracks: sizes, bars, formulas") as c:
        t = d.tables("№", "Деталь", "Материал", "Размер")[0]
        c.eq("parts listed", sorted(r[0] for r in t[1:]), sorted(m.door))
        for r in t[1:]:
            q = parts[r[0]]
            c.eq(f"{r[0]} size", nums(r[3]), [q["L"], q["W"], q["T"]] if q["W"] else [q["L"]])
            c.eq(f"{r[0]} quantity", nums(r[4]), [q["qty"]])
            bar = next((x["bar"] for x in m.shop["items"] if f"bar:{r[0]}" in x["need"]), None)
            c.eq(f"{r[0]} cut from", nums(r[5]), [bar, (bar + P["kerf"]) // (q["L"] + P["kerf"])] if bar else P["sheet_door"])
        t = d.tables("Размер", "Формула")[0]
        w, h = P["W"] - 2 * P["t_w"], P["H"]
        dh, dw = h - 40, math.floor((w + 65) / 4)      # constants typed from the TANDEM catalogue, PDF p. 7, not taken from the model
        c.eq("rows", len(t) - 1, 11)
        rows = {x[0][0]: nums(x[2])[0] for x in letters(d)}
        mids, exact = middle(rows, dh)
        for r, want in zip(t[1:], [w, h, w, dh, dw, dw - 52, dw - 37, dh - 58 - 18, math.floor((dh - 58 - 18) / 3), *mids]):
            c.eq(r[0], nums(r[2]), [want])
        c.eq("formula constants", [nums(re.sub(r"[А-Я]\w*", "", r[1])) for r in t[4:9]], [[40], [65, 4], [52], [37], [58, 2, 9]])
        c.eq("formulas of the middle holes", [nums(r[1]) for r in t[10:12]], [[3, round(exact[0], 2), 0.5], [2, 3, round(exact[1], 2), 0.5]])
    with Cmp(R, "Edging in metres") as c:
        need = Counter()
        for n, q in parts.items():
            for e, v in q["edges"].items():
                if v:
                    deco = n == "Б-02" or (n == "Б-01" and e == "перед")
                    need[(v, "декор" if deco else "белая")] += (q["L"] if e in ("перед", "зад", "свободная кромка") else q["W"]) * q["qty"] / 1000
        t = d.tables("Кромка", "Цвет")[0]
        c.eq("kinds", len(t) - 1, len(need))
        for r in t[1:]:
            v = need[(val(r[0]), r[1])]
            c.ok(abs(val(r[2]) - v) <= 0.05 + 1e-9, f"{r[0]} {r[1]}: document {r[2]}, model {v:.2f}")
            c.eq(f"{r[0]} {r[1]} to order", val(r[3]), float(math.ceil(v * (1 + m.D["reserve"] / 100))))
    layouts(R, m, d)
    drilling(R, m, d)
    leaf(R, m, d)
    with Cmp(R, "Ribs on shelves") as c:
        f = {x.title: x for x in d.figs}
        s = Counter(x["s"] for x in f["Сборка полок с рёбрами"].dims)
        st = m.M["strips"]
        want = Counter(show(x["h"]) for n in ("П-02", "П-04", "П-05") for x in st[n]) + Counter(show(x["y0"]) for n in ("П-02", "П-04", "П-05") for x in st[n] if x["y0"] + x["th"] < P["B_shelf"])
        for k in set(s) | set(want):
            c.eq(f"dimension {k}: times", s[k], want[k])
        s = Counter(x["s"] for x in f["Места рёбер и конфирматов по длине полки"].dims)
        want = Counter(show(L) for n in ("П-02", "П-05") for L in {h["p"][0] for h in parts[n]["holes"] if h["use"].startswith("в Ц")}) + Counter({show(P["strip_gap"]): 4})
        for k in set(s) | set(want):
            c.eq(f"screws and ends {k}: times", s[k], want[k])
    orders(R, m, d)
    labels(R, m, d)


def letters(d):
    """The table of step Д1: sizes А–Ж of the bought profiles."""
    return d.tables("Размер", "Где", "По чертежу")[0][1:]


def middle(s, H):
    """Heights of the holes for the two middle rails, stacked up here from the sizes printed in step Д1 and the maker's 7,5 and 40,5.
    Returns the heights to 0,5 and what is added to a third and two thirds of the door."""
    seat, stop = 40.5 - s["Б"] + s["А"], 7.5 - s["Ж"] + s["Е"]      # where the lowest panel stands; how far below the top the highest one ends
    rail = s["Д"] - s["В"]
    room = (H - seat - stop - 2 * rail) / 3
    z = [seat + room - s["В"] + s["Г"], seat + 2 * room + rail - s["В"] + s["Г"]]
    return [math.floor(v * 2 + 0.5) / 2 for v in z], [z[0] - H / 3, z[1] - 2 * H / 3]


def leaf(R, m, d):
    """Chapter «Сборка двери-купе» and the drilling page of the two uprights, against model/build.py leaf()."""
    P, parts, L, n = m.P, m.parts, m.M["leaf"], m.P["n_doors"]
    per = Counter(q["no"] for q in L["pieces"])
    rows = {no: sorted(h["z"] for h in L["holes"] if h["no"] == no) for no in ("Д-02", "Д-06")}
    mid = m.hw["Винт сборочный для средней рамки"] // n
    want = {"ролик нижний": 2, "ролик верхний": 2, "регулировочный винт": 2, "сборочный винт из комплекта роликов": 4, "сборочный винт 6×35 для средней рамки": mid}      # two corners, one roller and one adjusting screw in each; the set holds 2 + 2 + 4 + 4
    with Cmp(R, "Door: parts, fasteners, holes, steps") as c:
        t = d.tables("№", "Деталь", "Размер", "На дверь")[0]
        c.eq("parts of one door", {r[0]: [r[1], nums(r[2]), int(r[3]), int(r[4])] for r in t[1:]},
             {no: [parts[no]["name"], [float(v) for v in ((parts[no]["L"], parts[no]["W"], parts[no]["T"]) if parts[no]["W"] else (parts[no]["L"],))], k, k * n] for no, k in per.items()})
        c.eq("four doors use up every part", {no: k * n for no, k in per.items()}, {no: parts[no]["qty"] for no in per})
        t = d.tables("Крепёж и ролики", "На дверь")[0]
        c.eq("fasteners of one door and of four", [[int(r[1]), int(r[2])] for r in t[1:]], [[v, v * n] for v in (2, 2, 2, 4, mid)])
        c.eq("assembly screws in the model", Counter(s["set"] for s in L["screws"]), Counter({True: 4, False: mid}))
        c.eq("both uprights are drilled at the same heights", rows["Д-02"], rows["Д-06"])
        t = d.tables("Отверстие", "От нижнего торца")[0]
        c.eq("holes from the lower end", [nums(r[1])[0] for r in t[1:]], [float(z) for z in rows["Д-02"]])
        c.eq("top hole from the upper end", nums(t[-1][1])[1:], [P["door_h"] - rows["Д-02"][-1]])
        for r in t[1:]:
            c.eq(f"hole {r[0]}: outer and inner wall", [nums(r[2])[0], nums(r[3])[0]], [10.0, 6.5])      # catalogue, PDF p. 10
        heads = [b[1] for b in d.blocks if b[0] == "p" and b[2] == "Heading2" and re.match(r"Шаг Д\d", b[1])]
        c.eq("steps numbered", [h.split(".")[0] for h in heads], [f"Шаг Д{i}" for i in range(1, 10)])
        used, put = Counter(), Counter()
        for h in heads:
            bl, no = d.after(h), h.split(".")[0][4:]
            meta = next(b[1] for b in bl if b[2] == "Meta" and b[1].startswith("Сборщиков"))
            fast = re.search(r"Крепёж: (.*?)\.$", meta)
            for k, v in re.findall(r"([^,(][^(]*?) \((\d+) шт\.\)", fast[1]) if fast else []:
                used[k.strip(", ")] += int(v)
            if no in ("Д4", "Д5"):
                put.update({k: int(v) for k, v in re.findall(r"([А-Я]-\d\d) \((\d+) шт\.\)", meta)})
            c.ok(any("\x01" in b[1] for b in bl if b[0] == "p"), f"step {no} has no drawing")
            c.ok(any(b[1].startswith(f"Рис. {no}. ") for b in bl if b[0] == "p"), f"step {no}: the caption has another number")
            c.ok(any(b[0] == "t" and b[1][0][0].startswith("Контроль:") for b in bl), f"step {no} has no check")
        c.eq("steps use", dict(used), want)
        c.eq("steps Д4 and Д5 put together", dict(put), dict(per))
        text = lambda no: flat(" ".join(b[1] for b in d.after(next(h for h in heads if h.startswith(f"Шаг {no}."))) if b[2] == "Steps"))
        low, up = re.search(r"От нижнего торца отметьте (.+?), от верхнего — ([\d,]+)", text("Д3")).groups()
        c.eq("step Д3: heights", nums(low) + [P["door_h"] - val(up)], [float(z) for z in rows["Д-02"]])
        c.eq("step Д3: from the rear side", val(re.search(r"([\d,]+) от задней стороны", text("Д3"))[1]), L["holes"][0]["y"])
        c.eq("step Д2: lengths", [val(re.search(p, text("Д2"))[1]) for p in (r"Д-06 по (\d+)", r"рамки по (\d+)")], [float(parts["Д-02"]["L"]), float(parts["Д-05"]["L"])])
        c.eq("step Д4: panel past the rail", {val(x) for x in re.findall(r"по ([\d,]+)\.", text("Д4")) + re.findall(r"на (\d+,\d+)\.", text("Д4"))} - {250.0}, {(parts["Д-01"]["W"] - parts["Д-05"]["L"]) / 2})
        far = round(math.hypot(P["door_w"], P["door_h"]))
        c.eq("step Д6: diagonal", val(re.search(r"по (\d+)\.", text("Д6"))[1]), far)
        t = {r[0]: r[1] for r in d.tables("Что измерить", "Норма")[0][1:]}
        g = lambda s: nums(next(v for k, v in t.items() if k.startswith(s)))
        c.eq("step Д9: width, height, diagonal, difference, screws", [g("Ш1"), g("В1"), g("Диагонали"), g("Диагональ 1"), g("Винты")], [[P["door_w"], m.D["leaf_tol"]], [P["door_h"], m.D["leaf_tol"]], [far], [m.D["leaf_diag"]], [len(L["screws"])]])
    with Cmp(R, "Door: holes of the uprights measured on paper, the right one a mirror image") as c:
        f = next(x for x in d.figs if x.title == "Присадка Д-02 и Д-06")
        bars = sorted(f.rects(0.45), key=lambda r: r[1])
        c.eq("uprights drawn", len(bars), 2)
        for no, (x0, y0, x1, y1) in zip(("Д-02", "Д-06"), bars):
            c.ok(abs((x1 - x0) * 10.6 - parts[no]["L"]) < 0.2, f"{no} drawn {(x1 - x0) * 10.6:.1f}")
            at = sorted((q for q in f.circles if abs(q["r"] - 1.25) < 0.01 and y0 < q["y"] < y1), key=lambda q: q["x"])
            c.eq(f"{no}: holes", len(at), len(rows[no]))
            for q, z in zip(at, rows[no]):
                c.ok(abs((q["x"] - x0) * 10.6 - z) < 0.2, f"{no}: hole {show(z)} is drawn at {(q['x'] - x0) * 10.6:.1f}")
                deep = (q["y"] - y0 if no == "Д-02" else y1 - q["y"]) / (y1 - y0) * P["prof_d"]
                c.ok(abs(deep - L["holes"][0]["y"]) < 0.15, f"{no}: hole {show(z)} is {deep:.1f} from the rear side on paper")
        printed = {x["s"] for x in f.dims} | {t["s"] for t in f.texts}
        for z in rows["Д-02"]:
            c.ok(show(z) in printed, f"height {show(z)} is not on the drawing")


def layouts(R, m, d):
    P, parts = m.P, m.parts
    size = {"ЛДСП 16 белая": P["sheet_w"], "ЛДСП 16 декор": P["sheet_d"], "ХДФ 3": P["sheet_hdf"], "ЛДСП 10 декор": P["sheet_door"]}
    got, sheets = Counter(), Counter()
    with Cmp(R, "Sheet layout, measured on the drawings: sizes, saw cut, trim, all parts") as c:
        for i, b in enumerate(d.blocks):
            m1 = re.match(r"(.+?): лист(ы?) (.+?)(?: из |,|$)", b[1]) if b[0] == "p" and b[2] == "Heading3" else None
            if not m1 or m1[1] not in size:
                continue
            copies = 1 if not m1[2] else len(re.findall(r"\d+", m1[3])) if "–" not in m1[3] else 1 + int(m1[3].split("–")[1]) - int(m1[3].split("–")[0])
            k = int(re.search(r"1:(\d+)", d.blocks[i + 1][1])[1])
            here_ = list(d.blocks[i + 1:i + 6])
            at = next(j for j, x in enumerate(here_) if x[0] == "p" and "\x01" in x[1])
            f = d.figs[int(here_[at][1].strip("\x01"))]
            sheets[m1[1]] += copies
            (x0, y0, x1, y1), = f.rects(0.5)
            c.ok(abs((x1 - x0) * k - size[m1[1]][0]) < 0.1 and abs((y1 - y0) * k - size[m1[1]][1]) < 0.1, f"{b[1]}: sheet drawn {(x1 - x0) * k:.1f} × {(y1 - y0) * k:.1f}")
            cells = f.rects(0.4)
            here = Counter()
            for r in cells:
                t = " ".join(x["s"] for x in f.texts if r[0] < x["x"] < r[2] and r[1] < x["y"] < r[3] + 0.01)
                no = re.search(r"[А-Я]-\d\d", t)[0]
                sz = nums(t.replace(no, ""))
                q = parts[no]
                a, h = (r[2] - r[0]) * k, (r[3] - r[1]) * k
                c.eq(f"{b[1]}, {no} printed size", sz, [q["cut_L"], q["cut_W"]])
                straight = abs(a - q["cut_L"]) < 0.1 and abs(h - q["cut_W"]) < 0.1
                turned = abs(h - q["cut_L"]) < 0.1 and abs(a - q["cut_W"]) < 0.1 and q["grain"].startswith("нет")
                c.ok(straight or turned, f"{b[1]}: {no} drawn {a:.1f} × {h:.1f}")
                c.ok(min(r[0] - x0, r[1] - y0, x1 - r[2], y1 - r[3]) * k >= P["trim"] - 0.1, f"{b[1]}: {no} is inside the trimmed edge")
                here[no] += 1
            meet = lambda a, e: min(a[3], e[3]) - max(a[1], e[1]) > 0.01
            over = [a for a in cells if any(meet(a, p) and meet(a, q) and not meet(p, q) for p in cells for q in cells if p is not a and q is not a)]
            text = " ".join(str(x[1]) for x in here_[:at])
            c.ok(bool(over) == ("Порядок резов" in text), f"{b[1]}: {len(over)} parts stand across the strips, cutting order {'is' if 'Порядок резов' in text else 'is not'} given")
            for a in range(len(cells)):
                for e in cells[a + 1:]:
                    g = max(e[0] - cells[a][2], cells[a][0] - e[2], e[1] - cells[a][3], cells[a][1] - e[3]) * k
                    c.ok(g >= P["kerf"] - 0.1, f"{b[1]}: two parts are {g:.1f} apart")
            said = {n: int(v) for n, v in re.findall(r"([А-Я]-\d\d) — (\d+)", d.blocks[i + 1][1])}
            c.eq(f"{b[1]}: parts named", said, dict(here))
            for n, v in here.items():
                got[n] += v * copies
        c.eq("all parts placed", dict(got), {n: q["qty"] for n, q in parts.items() if q["W"]})
        t = d.tables("Материал", "Лист", "Листов")[0]
        for r, name in zip(t[1:], size):
            c.eq(f"{name}: sheets", int(r[2]), sheets[name])
            c.eq(f"{name}: sheet size", nums(r[1]), [float(v) for v in size[name]])


def seen_right(m, no, face, top):
    """Can a person see this part the way it is drawn: bottom or left end on the left, datum edge on top or below?
    Worked out from how the part stands in the room. The model's axes are left-handed (Y comes towards the viewer), so Y is turned round first."""
    it = next(i for i in m.M["inst"] if i["no"] == no)
    v = lambda e, s=1: (s * e[0], -s * e[1], s * e[2])
    right, up = v(it["eL"]), v(it["eW"], -1 if top else 1)
    eye = v(it["eT"], 1 if face == "-T" else -1)      # drilled along -T: the face at the far end of T looks at the driller; ribs are drawn from their front face, T = 0
    cross = tuple(right[(i + 1) % 3] * up[(i + 2) % 3] - right[(i + 2) % 3] * up[(i + 1) % 3] for i in range(3))
    return cross == eye


def drilling(R, m, d):
    P, parts = m.P, m.parts
    want_parts = [n for n in parts if parts[n]["holes"]]
    seen = []
    with Cmp(R, "Drilling tables: every hole, face, Ø, depth, countersink") as c:
        for b in d.blocks:
            if b[0] == "p" and b[2] == "Heading2" and b[1].startswith("Присадка") and "Д-" not in b[1]:      # the uprights of the doors: see leaf()
                nos = re.findall(r"[А-Я]-\d\d", b[1])
                seen += nos
                t = next(x[1] for x in d.after(b[1]) if x[0] == "t" and any("Откуда сверлить" in y for y in x[1][0]))
                got = {n: Counter() for n in nos}
                for r in t[1:]:
                    n = nos[0]
                    if len(nos) > 1:
                        n, r = r[0], r[1:]
                    _, face, L, w, T, dia, dep, hd, qty, _ = r
                    dr = FACES[face]
                    dep = parts[n]["T"] if dep == "насквозь" else val(dep)
                    Ls, ws = nums(L) or [None], nums(w) or [None]
                    c.eq(f"{n} {face} Ø{dia}: quantity", int(qty), len(Ls) * len(ws))
                    for a in Ls:
                        for e in ws:
                            got[n][(dr, a, e, nums(T)[0] if nums(T) else None, nums(dia)[0], dep, nums(hd)[0] if nums(hd) else 0)] += 1
                for n in nos:
                    want = holes(parts[n])
                    for key in set(want) | set(got[n]):
                        c.eq(f"{n} {key}", got[n][key], want[key])
        c.eq("drilled parts", sorted(seen), sorted(want_parts))
    with Cmp(R, "Drilling drawings: hole positions measured on paper") as c:
        for f in d.figs:
            nos = re.findall(r"[А-Я]-\d\d", f.title) if f.title.startswith("Присадка") and "Д-" not in f.title else []
            if not nos:
                continue
            k = 10 if nos[0][0] in "БС" else 5 if nos[0][0] == "П" else 4
            datum = sorted((q for q in f.circles if abs(q["r"] - 1.5) < 0.01), key=lambda q: q["x"])
            outline = f.rects(0.45)
            body = sorted((r for r in outline if (r[2] - r[0]) * k > 150), key=lambda r: r[0])
            c.eq(f"{f.title}: views", len(datum), len(body))
            got = {n: Counter() for n in nos}
            for i, (o, r) in enumerate(zip(datum, body)):
                n = nos[i] if len(nos) > 1 else nos[0]
                q = parts[n]
                c.ok(abs((r[2] - r[0]) * k - q["L"]) < 0.1 and abs((r[3] - r[1]) * k - q["W"]) < 0.1, f"{n}: drawn {(r[2] - r[0]) * k:.1f} × {(r[3] - r[1]) * k:.1f}")
                c.ok(abs(o["x"] - r[0]) < 0.01 and min(abs(o["y"] - r[1]), abs(o["y"] - r[3])) < 0.01, f"{n}: the datum is not on a corner")
                top = abs(o["y"] - r[1]) < 0.01      # the datum edge is above
                c.ok(seen_right(m, n, "+T" if n[0] == "Ц" or (i == 1 and len(nos) == 1) else "-T", top), f"{n}: the drawing is a mirror image of the face it names")
                inside = lambda x, y: r[0] - 0.01 <= x <= r[2] + 0.01 and r[1] - 0.01 <= y <= r[3] + 0.01
                across = lambda y: (y - o["y"]) * k if top else (o["y"] - y) * k
                for h in f.circles:
                    if inside(h["x"], h["y"]) and h["r"] in (1.05, 0.75):
                        dia = P["pin_d"] if h["r"] == 0.75 else P["cf_shank"] if h["w"] < 0.25 else P["an_d"]
                        got[n][("+T" if i == 1 and len(nos) == 1 else "-T", round((h["x"] - o["x"]) * k, 1), round(across(h["y"]), 1), dia)] += 1
                for e in f.rects(0.22, True):
                    if not inside((e[0] + e[2]) / 2, (e[1] + e[3]) / 2) or (i == 1 and len(nos) == 1):
                        continue
                    if n[0] == "Ц":
                        got[n][("+W", round(((e[0] + e[2]) / 2 - o["x"]) * k, 1), round((e[3] - e[1]) * k, 1), P["cf_core"])] += 1
                    else:
                        got[n][("-L", round((e[2] - e[0]) * k, 1), round(across((e[1] + e[3]) / 2), 1), P["cf_core"])] += 1
            for n in nos:
                want = Counter()
                for h in parts[n]["holes"]:
                    L, w, T = h["p"]
                    want[(h["dir"], round(float(h["depth"] if h["dir"] == "-L" else L), 1), round(float(h["depth"] if h["dir"] == "+W" else w), 1), h["dia"])] += 1
                for key in set(want) | set(got[n]):
                    c.eq(f"{n} {key}", got[n][key], want[key])
                printed = {x["s"] for x in f.dims}
                for h in parts[n]["holes"]:
                    L, w, T = h["p"]
                    for v in ([L, w] if h["dir"][1] == "T" else [w, h["depth"]] if h["dir"] == "-L" and n != "П-04" else [w] if h["dir"] == "-L" else [L, h["depth"], T]):
                        c.ok(show(v) in printed, f"{n}: coordinate {show(v)} is not on the drawing")


def needs(m, d):
    """What the wardrobe needs of every product, counted here from the model and the sheet layouts, not taken from estimate.py."""
    P, D, parts, A = m.P, m.D, m.parts, {k: v["value"] for k, v in m.shop["assumptions"].items()}
    edge, out = Counter(), {}
    for n, q in parts.items():
        for e, v in q["edges"].items():
            if v:
                edge[f"{v:g}:" + ("декор" if n == "Б-02" or (n == "Б-01" and e == "перед") else "белая")] += (q["L"] if e in ("перед", "зад", "свободная кромка") else q["W"]) * q["qty"] / 1000
    listed = d.tables("Материал", "Лист", "Листов")[0][1:]
    sheets = {k[6:]: int(next(r[2] for r in listed if r[0].replace(",", "").startswith(k[6:]))) for x in m.shop["items"] for k in x["need"] if k.startswith("sheet:")}
    glue = sum((math.ceil((parts[n]["W"] - 2 * D["glue_edge"]) / D["glue_step"]) + 1) * (parts[n]["L"] - 2 * D["glue_edge"]) for n in parts if n[0] == "З") * math.pi * A["bead"] ** 2 / 4 / 1000
    calc = {"one": 1, "glue": glue, "pads": A["pads_each"] * 7, "brush": round(2 * P["n_doors"] * P["door_h"] / 1000, 2), "tape": 2 * P["L_open"] / 1000, "track": math.ceil((P["L_open"] - 2 * D["track_end"]) / D["track_step"]) + 1}
    for x in m.shop["items"]:
        n, pack = 0, x["pack"]
        for k in x["need"]:
            kind, _, w = k.partition(":")
            n += {"hw": m.hw.get(w), "sheet": sheets.get(w), "edge": round(edge.get(w, 0), 2), "bar": parts[w]["qty"] if kind == "bar" else 0, "calc": calc.get(w)}[kind]
            if kind == "bar":
                pack = (x["bar"] + P["kerf"]) // (parts[w]["L"] + P["kerf"])
            if w == "glue":
                pack = A["tube"]
        out[x["id"]] = (n, max(math.ceil(round(n * (1 + D["reserve"] / 100 * x["reserve"]) / pack, 6)), x.get("minimum", 0)))
    return out


def rub(v):
    s = f"{v:,.2f}".replace(",", " ").replace(".", ",")
    return s[:-3] if s.endswith(",00") else s


def flat(s):
    return re.sub(r"\s+", " ", s)


def orders(R, m, d):
    hw, items, need = m.hw, m.shop["items"], needs(m, d)
    with Cmp(R, "Order lists: quantities, products, links, prices, sums") as c:
        rows = [r for t in d.tables("Позиция", "По модели", "Товар, артикул, магазин") for r in t[1:]]
        goods = [r for r in rows if r[0] != "Итого"]
        c.eq("products listed", len(goods), len(items))
        links = Counter(d.links)
        stage, shop = Counter(), Counter()
        for x in items:
            n, buy = need[x["id"]]
            r = next((r for r in goods if flat(r[2]).startswith(x["name"] + ",")), None)
            c.ok(r is not None, f"{x['name']} is not in the order lists")
            if r is None:
                continue
            total = round(buy * x["price"], 2)
            stage[x["stage"]] += total
            shop[x["supplier"]] += total
            c.ok(links[(x["name"], x["url"])] > 0, f"{x['name']}: the link does not lead to the card in prices.json")
            c.ok(x["art"] == "—" or f"арт. {x['art']}" in flat(r[2]), f"{x['name']}: article {x['art']} is not printed")
            c.ok(m.shop["suppliers"][x["supplier"]]["name"] in flat(r[2]), f"{x['name']}: the shop is not named")
            if x["need"][0].startswith("bar:"):
                c.eq(f"{x['name']}: needed", nums(r[1]), [sum(m.parts[k[4:]]["qty"] for k in x["need"]), m.parts[x["need"][0][4:]]["L"]])
                c.eq(f"{x['name']}: parts cut from it are equally long", len({m.parts[k[4:]]["L"] for k in x["need"]}), 1)
            else:
                c.eq(f"{x['name']}: needed", nums(r[1]), [round(n, 1)])
            c.eq(f"{x['name']}: to buy", int(nums(r[3])[0]), buy)
            c.eq(f"{x['name']}: price", r[4], rub(x["price"]))
            c.eq(f"{x['name']}: sum", r[5], rub(total))
            for k in x["need"]:
                if k.startswith("hw:") and len(x["need"]) > 1:
                    c.ok(f"{k[3:]} — {hw[k[3:]]}" in flat(r[0]), f"{x['name']}: the share of «{k[3:]}» is not {hw[k[3:]]}")
        c.eq("hardware without a product", sorted(set(hw) - {k[3:] for x in items for k in x["need"] if k[:3] == "hw:"}), [])
        c.eq("sums of the lists", [r[1] for r in rows if r[0] == "Итого"], [rub(stage[k]) for k in ("корпус", "объект", "двери")])
        t = d.tables("Раздел сметы", "Сумма, ₽")[0]
        c.eq("sums by stage and the total", [r[1] for r in t[1:]], [rub(stage[k]) for k in ("корпус", "объект", "двери")] + [rub(sum(stage.values()))])
        t = d.tables("Магазин", "Адрес")[0]
        for r, (k, s) in zip(t[1:], m.shop["suppliers"].items()):
            c.eq(f"{s['name']}: name, positions, sum", [r[0], r[3], r[4]], [s["name"], str(sum(x["supplier"] == k for x in items)), rub(shop[k])])
        t = d.tables("№", "Деталь", "Шт.", "За штуку, ₽")[0]
        cells = [q for r in t[1:] for q in (r[:5], r[5:]) if q[1]]
        c.eq("parts with a cost", sorted(q[0] for q in cells if q[0] != "—"), sorted(m.parts))
        whole = sum(val(q[4]) for q in cells)
        c.ok(abs(whole - sum(stage.values())) <= len(cells) / 2, f"parts and hardware together {whole:g}, the estimate {sum(stage.values()):.2f}")
        for q in cells:
            if q[0] != "—":
                c.eq(f"{q[0]}: pieces", int(q[2]), m.parts[q[0]]["qty"])
                c.ok(abs(val(q[3]) * int(q[2]) - val(q[4])) <= int(q[2]) / 2 + 0.5, f"{q[0]}: {q[3]} × {q[2]} is not {q[4]}")
        row = lambda t: next(flat(r[6]) for r in goods if flat(r[2]).startswith(t))
        c.eq("pull on a rear dowel, N", nums(row("Дюбель нейлоновый"))[0], val(re.search(r"×2 prying = (\d+) N", "\n".join(m.R.rows))[1]))
        c.eq("rod: load and longest closed length", nums(row("Штанга"))[:2], [m.P["q_rod"], m.P["rod_L"]])
    with Cmp(R, "«Смета.xlsx»: the same quantities, prices, links and total") as c:
        from openpyxl import load_workbook
        f = ROOT / "out" / "Смета.xlsx"
        ws = load_workbook(f, data_only=True)["Смета"]
        got = {ws.cell(r, 2).value: r for r in range(1, ws.max_row + 1) if ws.cell(r, 2).value}
        for x in items:
            r = got.get(x["name"])
            c.ok(r is not None, f"{x['name']} is not in the workbook")
            if r:
                n, buy = need[x["id"]]
                c.eq(f"{x['name']}: to buy, price", [ws.cell(r, 9).value, float(ws.cell(r, 11).value)], [buy, float(x["price"])])
                c.ok(abs(ws.cell(r, 12).value - buy * x["price"]) < 0.006, f"{x['name']}: sum {ws.cell(r, 12).value}")
                link = ws.cell(r, 14).hyperlink
                c.ok(link and link.target + ("#" + link.location if link.location else "") == x["url"], f"{x['name']}: another link in the workbook")
        c.ok(abs(ws.cell(got["ВСЕГО МАТЕРИАЛЫ"], 12).value - sum(need[x["id"]][1] * x["price"] for x in items)) < 0.006, "the total of the workbook")


def labels(R, m, d):
    with Cmp(R, "Labels: one for every part, number, size, count") as c:
        got = {}
        for f in d.figs:
            if f.title != "Бирки деталей":
                continue
            cells = {}
            for t in f.texts:
                cells.setdefault((int(t["x"] // 66), int(t["y"] // 38.1)), []).append(t["s"])
            for s in cells.values():
                no = next(x for x in s if re.fullmatch(r"[А-Я]-\d\d", x))
                q = m.parts[no]
                i, of = map(int, re.fullmatch(r"(\d+) из (\d+)", next(x for x in s if " из " in x)).groups())
                got.setdefault(no, []).append(i)
                c.eq(f"label {no}: of", of, q["qty"])
                size = next(x for x in s if re.match(r"\d+ (×|длина)", x) or re.fullmatch(r"\d+ длина", x))
                c.eq(f"label {no}: size", nums(size), [q["L"], q["W"], q["T"]] if q["W"] else [q["L"]])
                c.ok(f"{m.P['_product']} / {no}" in s and m.P["_product"] in s, f"label {no}: the strip names another part")
                if m.P["_nominal"]:
                    c.ok(any("номинал" in x for x in s), f"label {no}: not marked as nominal")
        for n, q in m.parts.items():
            c.eq(f"labels of {n}", sorted(got.get(n, [])), list(range(1, q["qty"] + 1)))


# ---------------------------------------------------------------- the assembly instruction
KEYS = {"конфирмат 7×50": "Конфирмат 7×50", "полкодержатель Ø5": "Полкодержатель Ø5", "уголок для полок": "Уголок для полок и опор", "уголок к полу, потолку и стене": "Уголок к полу, потолку и задней стене",
        "саморез 3,5×16": "Саморез 3,5×16", "дюбель с шурупом для уголка": "Дюбель с шурупом для уголка", "дюбель с шурупом для Б-01": "Дюбель с шурупом для Б-01", "заглушка белая для конфирмата": "Заглушка белая для конфирмата",
        "заглушка для дюбеля Б-01": "Заглушка для дюбеля Б-01", "штанга Ш-01": "Штанга выдвижная торцевая 300", "саморез для штанги": "Саморез для штанги",
        "стопор нижний": "Стопор нижний", "стопор верхний": "Стопор верхний", "зажим для шлегеля": "Зажим для шлегеля"}


def assembly(R, m, d):
    P, M, parts = m.P, m.M, m.parts
    in_ribs = sum(1 for n in M["strips"] for h in parts[n]["holes"] if h["use"].startswith("в Ц")) and sum(parts[n]["qty"] * sum(h["use"].startswith("в Ц") for h in parts[n]["holes"]) for n in M["strips"])
    want = dict(m.hw)
    want["Конфирмат 7×50"] -= in_ribs
    with Cmp(R, "Parts list: sizes and quantities") as c:
        t = d.tables("Контур", "№", "Деталь")[0]
        c.eq("parts listed", sorted(r[1] for r in t[1:]), sorted(n for n in m.body if n[0] != "Ц"))
        for r in t[1:]:
            q = parts[r[1]]
            c.eq(f"{r[1]} name", r[2], q["name"])
            c.eq(f"{r[1]} size", nums(r[4]), [q["L"], q["W"], q["T"]])
            c.eq(f"{r[1]} quantity", int(r[5]), q["qty"])
            if q["T"] > 5:
                kg = P["rho_max"] / 1e9 * (q["L"] * q["W"] * q["T"] + sum(parts[s["no"]]["L"] * s["h"] * s["th"] for s in M["strips"].get(r[1], [])))
                c.eq(f"{r[1]} weight", int(r[6]), math.ceil(kg))
        t = d.tables("Контур", "№", "Что")[0]
        for r, w in zip(t[1:], ([parts["Н-01"]["L"]], [parts["Н-02"]["L"]], [P["door_h"], P["door_w"]])):
            c.eq(r[1], nums(r[3]), w)
    with Cmp(R, "Hardware list and the sum of all steps") as c:
        t = d.tables("Крепёж", "По чертежу")[0]
        for r in t[1:]:
            key = r[0][0].lower() + r[0][1:]
            c.eq(r[0], int(r[1]), want[KEYS[key]])
            mine = [x for x in m.shop["items"] if f"hw:{KEYS[key]}" in x["need"]]
            c.eq(f"{r[0]}: prices", r[4].split("\n"), [f"{rub(x['price'])} / {x['unit']}" for x in mine])
            for x in mine:
                c.ok(x["name"] in flat(r[3]) and (x["art"] == "—" or x["art"] in flat(r[3])) and (x["name"], x["url"]) in d.links, f"{r[0]}: product, article or link of «{x['name']}»")
        c.eq("items listed", len(t) - 1, len(KEYS))
        steps = [b for b in d.blocks if b[0] == "p" and b[2] == "Heading2" and b[1].startswith("Шаг ")]
        c.eq("steps numbered", [int(re.match(r"Шаг (\d+)", s[1])[1]) for s in steps], list(range(1, len(steps) + 1)))
        used, put = Counter(), Counter()
        for s in steps:
            bl = d.after(s[1])
            meta = next(b[1] for b in bl if b[2] == "Meta" and b[1].startswith("Сборщиков"))
            fast = re.search(r"Крепёж: (.*?)\.(?: Материал|$)", meta)
            for n, v in re.findall(r"([^,(][^(]*?) \((\d+) шт\.\)", fast[1]) if fast else []:
                used[KEYS[n.strip(", ")]] += int(v)
            det = re.search(r"Детали: (.*?)(?:\. Крепёж|\. Материал|\.$)", meta)
            if det and "по 1 шт." in det[1]:
                put.update(re.findall(r"[А-Я]-\d\d", det[1]))
            elif det:
                put.update({n: int(v) for n, v in re.findall(r"([А-Я]-\d\d) \((\d+) шт\.\)", det[1])})
            k = re.match(r"Шаг (\d+)", s[1])[1]
            c.ok(any("\x01" in b[1] for b in bl if b[0] == "p"), f"step {k} has no drawing")
            c.ok(any(b[1].startswith(f"Рис. {k}. ") for b in bl if b[0] == "p"), f"step {k}: the caption has another number")
            c.ok(any(b[0] == "t" and b[1][0][0].startswith("Контроль:") for b in bl), f"step {k} has no check")
        for n, v in want.items():
            if n in KEYS.values():
                c.eq(f"steps use {n}", used[n], v)
        for n in m.body:
            if n[0] != "Ц":
                c.eq(f"steps install {n}", put[n], parts[n]["qty"])
    with Cmp(R, "Shelf heights, widths, acceptance limits") as c:
        t = d.tables("Высота низа полок от пола")[0]
        left, right = [z for _, z in M["shelves"][1]], [z for _, z in M["shelves"][3]]
        base = val(re.search(r"Базовая горизонталь — (\d+)", " ".join(d.words()))[1])
        row = lambda r: [val(x) for x in r[1:] if x != "—"]
        c.eq("sections 1 and 2", row(t[1]), [float(v) for v in left])
        c.eq("sections 3 and 4", row(t[2]), [float(v) for v in right])
        c.eq("from the base line, 1 and 2", row(t[3]), [float(v - base) for v in left])
        c.eq("from the base line, 3 and 4", row(t[4]), [float(v - base) for v in right])
        c.eq("base line = middle dowel of Б-01 + pads", base, P["an_h"][1] + P["pad"])
        c.eq("base line = rear brackets of the стойки", base, min(b["c"][2] for b in M["brackets"] if b["kind"] == "rear" and b["host1"][0] == "С"))
        t = {r[1]: r for r in d.tables("№", "Что проверить", "Чем")[0][1:]}
        g = lambda s: nums(next(r[3] for k, r in t.items() if k.startswith(s)))
        c.eq("overall size", g("Габарит"), [P["W"], P["D"], m.D["tol_overall"]])
        sec = [float(M["sec_L"][s]) for s in (1, 2, 3, 4)]
        c.eq("section widths", g("Просветы секций"), sec + [m.D["tol_gap"]])
        c.eq("shelf heights 1 and 2", g("Низ полок"), left + [m.D["tol_mark"] + m.D["tol_shelf"]])
        c.eq("shelf heights 3 and 4", g("То же"), right + [m.D["tol_mark"] + m.D["tol_shelf"]])
        c.eq("brackets", g("Уголки"), [m.hw["Уголок для полок и опор"], m.hw["Уголок к полу, потолку и задней стене"]])
        c.eq("caps", g("Заглушки"), [m.hw["Заглушка белая для конфирмата"], m.hw["Заглушка для дюбеля Б-01"], 1])
        c.eq("opening", g("Открывание"), sec)
        c.eq("door force", g("Усилие")[0], m.D["door_force"])
        t = d.tables("№", "Что проверить", "Как измерить")[0]
        want_n = {1: [P["H"] - m.D["room_h_low"]], 2: [P["H"] + m.D["room_h_max"], 5, P["H"] + m.D["room_h_high"]], 3: [m.D["level_dev"]], 4: [m.D["tol_track"]], 5: [m.D["width_need"]], 6: [P["packer_max"]], 7: [m.D["rear_dev"]], 8: [m.D["corner_dev"]], 9: [P["an_wall_min"]], 14: [P["H_vert"]]}
        for r in t[1:]:
            if int(r[0]) in want_n:
                c.eq(f"site check {r[0]}", nums(r[3]), want_n[int(r[0])])
        shown = 0
        for x in d.figs:                             # right face of a panel: whoever looks at it from the entrance has the front edge on the left
            t = {re.sub(r"\s", " ", y["s"]): y["x"] for y in x.texts}
            if x.title.startswith("Установка ") and "перёд" in t and "зад" in t:
                shown += 1
                c.ok(t["перёд"] < t["зад"], f"{x.title}: the panel is drawn as a mirror image")
        c.eq("panels shown from the right", shown, 4)
        t = d.tables("Где", "От левой стены")[0]     # places to scan for wires, against the brackets and dowels of the model
        fix = [b for b in M["brackets"] if b["kind"] in ("floor", "ceiling", "rear")]
        at = lambda b: b["c"][0] + b["d2"][0] * P["br_hole"]
        rear = {(round(at(b)), b["c"][2]) for b in fix if b["kind"] == "rear"}
        c.eq("dowels of Б-01", {(y, z) for y in nums(t[1][2]) for z in nums(t[1][3])}, {(float(y), float(z + P["pad"])) for y in P["an_y"] for z in P["an_h"]})
        c.eq("dowels in the rear wall", {(x, z) for r in t[2:4] for x in nums(r[1]) for z in nums(r[3])}, rear)
        c.eq("dowels in floor and ceiling", {(x, y) for x in nums(t[4][1]) for y in nums(t[4][2])}, {(round(at(b)), b["c"][1]) for b in fix if b["kind"] == "floor"})
        f = next(x for x in d.figs if x.title.startswith("Вид спереди без дверей"))
        gaps = lambda sh: [b - a for a, b in zip([0] + [z + M["tk"][n] for n, z in sh], [z for _, z in sh] + [P["H"]])]
        want_d = Counter(show(v) for v in gaps(M["shelves"][1]) + gaps(M["shelves"][4]) + sec + [P["H"], P["W"], P["z_mezz"]] + [(sec[0] - P["t_w"]) / 2] * 2)
        c.eq("front view dimensions", dict(Counter(x["s"] for x in f.dims)), dict(want_d))
    with Cmp(R, "Rod length, everywhere it is named") as c:
        text = " ".join(d.words())
        found = [val(x) for p in (r"штанг\w* длиннее (\d+)", r"должна быть не длиннее (\d+)", r"не длиннее (\d+) в закрытом") for x in re.findall(p, text)]
        c.ok(len(found) == 3, f"named {len(found)} times, expected 3")
        for x in found:
            c.eq("longest closed rod", x, P["rod_L"])
    with Cmp(R, "Allowed loads on the client's page") as c:
        f = next(x for x in d.figs if "груз" in x.title.lower() or "нагруз" in x.title.lower())
        q = {"П-01": "q_p01", "П-02": "q_p02", "П-03": "q_p03", "П-04": "q_p04", "П-05": "q_p05"}
        w = Counter()
        for s in (1, 2, 3, 4):
            for n, _ in M["shelves"][s]:
                w[show(P[q[n]]) + " кг"] += 1
        w[show(P["q_rod"]) + " кг"] += len(M["rods"])
        c.eq("weights", dict(Counter(x["s"] for x in f.texts if x["s"].endswith(" кг"))), dict(w))
        heads = [(x["x"], int(x["s"][-1])) for x in f.texts if re.fullmatch(r"Секция \d", x["s"])]
        c.eq("sections", sorted(n for _, n in heads), [1, 2, 3, 4])
        rods = {r["section"] for r in M["rods"]}
        for _, sec in heads:                         # the weights of one section, read from the floor up
            mine = [x for x in f.texts if x["s"].endswith(" кг") and min(heads, key=lambda h: abs(h[0] - x["x"]))[1] == sec]
            up = [nums(x["s"])[0] for x in sorted(mine, key=lambda x: -x["y"])]
            exp = [float(P[q[n]]) for n, _ in M["shelves"][sec]]
            if sec in rods:
                exp.insert(-1, float(P["q_rod"]))
            c.eq(f"section {sec}, from the floor up", up, exp)


# ---------------------------------------------------------------- both documents
def drawings(R, name, d):
    with Cmp(R, f"{name}: every dimension = length on paper × scale") as c:
        for f in d.figs:
            have = Counter(t["s"] for t in f.texts)
            for x in f.dims:
                v = nums(x["s"])[-1]
                L = max(abs(x["a"][0] - x["b"][0]), abs(x["a"][1] - x["b"][1])) * x["k"]
                dec = len(x["s"].split(",")[1]) if re.fullmatch(NUM, x["s"]) and "," in x["s"] else 0
                if not x["real"]:
                    c.ok(abs(L - v) <= 0.5 * 10 ** -dec + 0.01, f"{f.title}: {x['s']} is drawn {L:.2f}")
                c.ok(have[x["s"]] > 0, f"{f.title}: the drawing does not show «{x['s']}»")
                have[x["s"]] -= 1
    with Cmp(R, f"{name}: text inside the frame of its drawing") as c:
        for f in d.figs:
            for t in f.texts:
                c.ok(t["x"] > -0.1 and t["y"] > 0, f"{f.title}: «{t['s']}» lies outside")


FIXED = [r"ШК-\d+-\d+", r"ГОСТ \d+-\d+(?:, [\d.]+(?: и [\d.]+)?)?", r"001\.22\.485", r"арт\. \S+", r"\+7 \(\d+\) [\d-]+", r"DuoXpand 8×80", r"D1441", r"\d\d\.\d\d\.\d{4}", r"1:\d+(?:,\d+)?", r"[А-Я]-\d\d",
         r"[Шш]аг\w* \d+(?:[–,и ]+\d+)*", r"[Рр]ис\. \w+", r"стр\. \d+", r"SPEC, ред\. \d+", r"раздел \d+ SPEC", r"A4"]


def known(m):
    """Every value the documents may use: model, documents block, and the sums made from them."""
    P, M, D = m.P, m.M, m.D
    K = {}

    def put(v, why):
        if isinstance(v, bool) or v is None:
            return
        if isinstance(v, (int, float)):
            K.setdefault(round(float(v), 3), why)
        elif isinstance(v, (list, tuple)):
            for x in v:
                put(x, why)
    for k, v in P.items():
        put(v, k)
    for k, v in D.items():
        put(v, k)
    for n, q in m.parts.items():
        for k in ("L", "W", "T", "cut_L", "cut_W", "qty"):
            put(q[k], f"{n} {k}")
        for h in q["holes"]:
            put([h["p"], h["depth"], h["dia"], h["head"]], f"{n} hole")
        rows = {}
        for h in q["holes"]:
            rows.setdefault(h["dia"], []).append(h["p"][0])
        for L in rows.values():
            put(q["L"] - max(L), f"{n}: last row to the upper end")
    for v in m.hw.values():
        put(v, "hardware")
    for x in m.shop["items"]:
        put([x["price"], x.get("bar")], "prices.json")
    put(P["scr_L"] - P["br_t"], "bracket screw past the bracket")
    vert = sorted({i["box"][0] for i in M["inst"] if i["no"][0] in "БС"}) if isinstance(M["inst"][0]["box"][0], tuple) else []
    for a, b in vert:
        put([a, b, (a + b) / 2], "panel position")
    for s in M["shelves"].values():
        for n, z in s:
            put([z, z + M["tk"][n], z - P["pad"], P["H"] - z - M["tk"][n], P["H"] - P["track_top_h"] - z - M["tk"][n], P["H"] - P["track_top_h"] - z - M["tk"][n] - P["strip_h_r"], z + M["tk"][n] / 2], "shelf level")
            put([abs(z - P["an_h"][1] - P["pad"])], "shelf level from the base line")
        zs = [0] + [z + M["tk"][n] for n, z in s]
        put([b[1] - a for a, b in zip(zs, s)], "gap between shelves")
    return K


def trace(R, m, name, d):
    """Free text and tables: every number of three digits or with a fraction must come from the model."""
    P, M, D = m.P, m.M, m.D
    K = known(m)
    H, hv, pad = P["H"], P["H_vert"], P["pad"]
    n = math.ceil((P["L_open"] - 2 * D["track_end"]) / D["track_step"]) + 1
    base = P["an_h"][1] + pad
    low, strips = M["shelves"][3], [x for v in M["strips"].values() for x in v]
    for w, why in ([(base, "base line: middle dowel of Б-01 + pads"), (H - D["room_h_low"], "lowest ceiling"), (H - D["room_h_low"] - base, "the same from the base line"),
                   (round(math.hypot(hv + 2 * P["e_thin"], P["t_w"])), "panel on edge"), (round(math.hypot(hv + 2 * P["e_thin"], P["D"])), "panel tilted flat"), (hv + 2 * P["trim"], "shortest sheet"),
                   (round((P["L_open"] - 2 * D["track_end"]) / (n - 1)), "pitch of the track fixings"), (low[0][1] + P["t_w"], "top of the lowest shelf"), (P["B_shelf"] - P["t_w"], "depth before the rear rib"),
                   (P["D"] - 1 - P["track_top_d"] - P["B_shelf"] - P["t_hdf"], "shelf to track"), (round(sum(m.parts[q]["qty"] * m.parts[q]["L"] for q in ("Д-02", "Д-06")) / 1000, 1), "brush seal, m"), (P["door_h"] - 58 - 18, "door filling height"),
                   (sum(len(q["holes"]) * q["qty"] for q in m.parts.values()), "all holes"), (P["L_right"] / 2, "middle of a right section"), (H + D["room_h_max"], "largest smallest a + largest b"), (P["B_shelf"] + D["back_free"], "front line of the стойки from the ХДФ"),
                   (P["door_zone"] - D["zone_dev"], "door zone, least"), (P["door_zone"] + D["zone_dev"], "door zone, most")] + [(v + D["tol_gap"], "просвет, most") for v in M["sec_L"].values()] + [(z + P["pad"], "dowel above the floor") for z in P["an_h"]]
                   + [(round(b["c"][0] + b["d2"][0] * P["br_hole"]), "bracket dowel from the left wall") for b in M["brackets"]] + [(b["c"][1], "bracket from the rear wall") for b in M["brackets"]] + [(b["c"][2], "bracket above the floor") for b in M["brackets"] if b["kind"] == "rear"]
                   + [(round(P["t_w"] + D["track_end"] + i * (P["L_open"] - 2 * D["track_end"]) / (n - 1)), "track fixing from the left wall") for i in range(n)] + [(round(M["tracks"]["top"][1][0] + P["track_top_d"] * q), "track fixing from the rear wall") for q in (0.25, 0.75)]
                   + [(abs(low[0][1] + P["t_p05"] - base), "brackets set one board too high")] + [(abs(v - P["an_h"][1]), "dowel or bracket row from the base line") for v in list(P["an_h"]) + list(P["fix_rear_h_b02"])] + [(D["ref_line"] + D["square_a"], "reach of the right-angle check from the rear wall"), (math.hypot(*D["square_small"]), "small triangle, third side")] + [(f(sum(m.parts[q]["cut_W"] for q in ("Б-01", "С-01", "С-02", "С-03")) + 3 * P["kerf"]), "block of the uprights on the sheet, saw cuts included") for f in (float, math.floor)] + [
                   (int(re.search(r"×2 prying = (\d+) N", "\n".join(m.R.rows))[1]), "check.py: pull on a rear dowel")] + [(x["y0"], "rib position") for x in strips] + [(math.ceil(v * (1 + D["reserve"] / 100) - 1e-9), "order with reserve") for v in m.hw.values()]):
        K.setdefault(round(float(w), 3), why)
    lf, top = M["leaf"], check.cuts(P["_profiles"]["ttop"], 1, 25)
    panels = sorted(q["box"][2] for q in lf["pieces"] if q["no"] == "Д-01")
    for w, why in ([(h["z"], "hole of a door upright") for h in lf["holes"]] + [(round(math.hypot(P["door_w"], P["door_h"])), "diagonal of a door"), (round(P["leaf_play"], 1), "door: free height over a panel"), (math.floor((top[2] - top[1]) * 10) / 10, "clear width of a channel of Н-01 at its ribs")]
                   + [(round(c, 2), "door: what is added to a third of the height") for c in middle({"А": P["low_seat"], "Б": P["low_ch"], "В": P["mid_lo"], "Г": P["mid_ch"], "Д": P["mid_up"], "Е": P["top_seat"], "Ж": P["top_ch"]}, P["door_h"])[1]]
                   + [(round(t - b[1], 1), "door: free height over this panel") for t, b in zip(lf["tops"], panels)] + [(round(P["as_L"] - P["wall_in"][1], 1), "assembly screw past the inner wall")]):
        K.setdefault(round(float(w), 3), why)
    # quoted from SPEC.md or belonging to the paper, not to the wardrobe
    given = {0.6: "tool: level 0.6 m", 420: "SPEC 9.3: second depth on the left wall", 2440: "SPEC 4: common sheet that is too short", 1200: "SPEC 9.2", 2400: "SPEC 9.2", 100: "SPEC 9.2", 15.7: "SPEC 9.4", 16.3: "SPEC 9.4", 63.5: "label sheet", 38.1: "label sheet",
             410: "SPEC 10: measuring line at the doors, from the rear wall", 1500: "height of the plan section", 150: "SPEC 6", 200: "SPEC 6", 350: "SPEC 6"}
    K.update({float(k): v for k, v in given.items() if float(k) not in K})
    lay = {}
    if name == B:                                    # areas and metres are compared in their own tables
        for t in d.tables("Материал", "Лист", "Листов") + d.tables("Кромка", "Цвет") + d.tables("Позиция", "По модели", "Товар, артикул, магазин") + d.tables("Раздел сметы") + d.tables("Магазин") + d.tables("№", "Деталь", "Шт.", "За штуку, ₽"):
            for r in t[1:]:
                for x in r:
                    for v in nums(x):
                        lay[v] = 1
    with Cmp(R, f"{name}: numbers in text and tables found in the model") as c:
        src = list(d.words()) + [t["s"] for f in d.figs if f.title not in ("Бирки деталей",) and not f.title.startswith("Карта раскроя") for t in f.texts]
        goods = sorted((x["name"] for x in m.shop["items"]), key=len, reverse=True)
        for t in src:
            t = flat(t)
            for g in goods:
                t = t.replace(g, " ")
            for p in FIXED:
                t = re.sub(p, " ", t)
            for x in re.findall(NUM, t):
                v = val(x)
                if v < 100 and v == int(v):
                    continue
                c.ok(v in K or v in lay, f"«{x}» in «{t.strip()[:80]}»")


def drawn(path):
    """Words of the PDF as they are drawn: glyph numbers turned into characters with the Arial fonts, not with the PDF's own table."""
    import pymupdf
    glyph = []
    for f in ("arial.ttf", "arialbd.ttf"):
        F = pymupdf.Font(fontfile="C:/Windows/Fonts/" + f)
        glyph.append({F.has_glyph(u): chr(u) for u in reversed(F.valid_codepoints())})
    out, end, way = [], None, None
    with pymupdf.open(path) as doc:
        for p in doc:
            out.append(" ")
            for s in p.get_texttrace():
                dx, dy = (round(v) for v in s["dir"])
                for u, g, o, bb in s["chars"]:
                    c = glyph["Bold" in s["font"]].get(g, " ") if "Arial" in s["font"] else chr(u)
                    if end is None or way != (dx, dy) or math.dist(end, o) > 0.2 * s["size"]:
                        out.append(" ")
                    out.append(c)
                    end, way = (bb[2] if dx > 0 else bb[0] if dx < 0 else o[0], bb[1] if dy < 0 else bb[3] if dy > 0 else o[1]), (dx, dy)
    return re.sub("[\u2010\u2011\u00ad]", "-", "".join(out).replace("\u00a0", " "))


def overlaps(path):
    """Characters printed on top of the character before them: (page, characters)."""
    import pymupdf
    font = [pymupdf.Font(fontfile="C:/Windows/Fonts/" + f) for f in ("arial.ttf", "arialbd.ttf")]
    out = []
    with pymupdf.open(path) as doc:
        for i, p in enumerate(doc, 1):
            last = None
            for s in p.get_texttrace():
                (dx, dy), z = s["dir"], s["size"]
                for u, _, o, _ in s["chars"]:
                    if last and last[3] == s["dir"] and last[1] != 32:
                        a, b = o[0] - last[0][0], o[1] - last[0][1]
                        if abs(a * dy - b * dx) < 0.1 and 0 < a * dx + b * dy < last[2] - 0.13 * z:
                            out.append((i, chr(last[1]) + chr(u)))
                    last = (o, u, font["Bold" in s["font"]].glyph_advance(u) * z, s["dir"])
    return out


def pdf(R, name, d, path):
    with Cmp(R, f"{name}: no letters printed over each other") as c:
        bad = overlaps(path)
        c.ok(not bad, f"page, letters: {bad[:10]}")
    with Cmp(R, f"{name}: every number of text and drawings stands in the PDF") as c:
        have = Counter(re.findall(NUM, drawn(path)))
        need = Counter(x for s in list(d.words()) + [t["s"] for f in d.figs for t in f.texts] for x in re.findall(NUM, s))
        for x, n in need.items():
            c.ok(have[x] >= n, f"«{x}»: {n} in the .docx, {have[x]} in the .pdf")


# ---------------------------------------------------------------- planted errors
def plant(src, dst, member, change):
    with zipfile.ZipFile(src) as a, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as b:
        for i in a.infolist():
            data = a.read(i)
            if i.filename == member:
                s = data.decode("utf-8")
                t = change(s)
                if s == t:
                    raise SystemExit(f"the planted error changed nothing in {member}")
                data = t.encode("utf-8")
            b.writestr(i.filename, data)


def after(anchor, old, new):
    """Changes the first `old` behind `anchor` in the XML."""
    def f(s):
        i = s.index(old, s.index(anchor))
        return s[:i] + new + s[i + len(old):]
    return f


def selftest(m, fa, fb):
    docs = {A: Doc(fa), B: Doc(fb)}
    fig = lambda n, t: next(f for f in docs[n].figs if f.title == t)
    text = "word/document.xml"
    s01, sheet = fig(B, "Присадка С-01"), next(f for f in docs[B].figs if f.title.startswith("Карта раскроя: ЛДСП 16 белая, лист 2"))
    hole = next(q for q in s01.circles if q["r"] == 1.05)
    cx = lambda q, d=0: f'<circle cx="{q["x"] * 10 + d:g}" cy="{q["y"] * 10:g}" r="10.5"'
    r = min(sheet.rects(0.4))
    load = next(f for f in docs[A].figs if "груз" in f.title.lower() or "нагруз" in f.title.lower())
    mirr = fig(A, "Установка С-02")
    step = fig(A, "Крепление Б-02 к полу, потолку и задней стене")
    label = next(f for f in docs[B].figs if f.title == "Бирки деталей")
    N = "\u00a0"
    cases = [
        ("cutting width of a side panel 448 -> 446", B, text, after("Размер раскроя", "448<", "446<")),
        ("edging to order 24 m -> 34 m", B, text, after("Заказать, +", ">24<", ">34<")),
        ("hole row 645 -> 654 in a drilling table", B, text, after("Откуда сверлить", "; 645;", "; 654;") if "; 645;" in zipfile.ZipFile(fb).read(text).decode("utf-8") else after("Откуда сверлить", "645", "654")),
        ("hole drawn 1 mm off on the drawing of С-01", B, s01.file, lambda s: s.replace(cx(hole), cx(hole, 1), 1)),
        ("dimension 316 printed as 361", B, s01.file, lambda s: s.replace(" 316-->", " 361-->").replace(">316</text>", ">361</text>")),
        ("dimension number changed, its line kept", B, s01.file, lambda s: s.replace(">316</text>", ">361</text>")),
        ("panel on the sheet drawn 9 mm wider", B, sheet.file, lambda s: s.replace(f'M{r[0] * 10:g} {r[1] * 10:g}L{r[2] * 10:g} {r[1] * 10:g}L{r[2] * 10:g}', f'M{r[0] * 10:g} {r[1] * 10:g}L{r[2] * 10 + 5:g} {r[1] * 10:g}L{r[2] * 10 + 5:g}', 1)),
        ("size on one label 450 -> 540", B, label.file, lambda s: s.replace(" × 450 ×", " × 540 ×", 1).replace(f"{N}×{N}450{N}×", f"{N}×{N}540{N}×", 1)),
        ("two labels with the same count", B, label.file, lambda s: s.replace(">2 из ", ">1 из ", 1)),
        ("confirmats to order 113 -> 103", B, text, after("Ведомость заказа: корпус", ">113"+N, ">103"+N)),
        ("rod length 302 -> 331", B, text, after("на карточке нет нагрузки", "302", "331")),
        ("fasteners in one step 6 -> 5", A, text, lambda s: re.sub(r"\(6(.{0,3})шт\.\)", r"(5\1шт.)", s, count=1)),
        ("shelf height 1301 -> 1310", A, text, after("Высота низа полок", ">1301<", ">1310<")),
        ("dimension 2200 in a step drawing -> 2250", A, step.file, lambda s: s.replace(" 2200-->", " 2250-->").replace(">2200</text>", ">2250</text>")),
        ("load on the client's page 30 kg -> 35 kg", A, load.file, lambda s: s.replace(">30 кг<", ">35 кг<", 1).replace(f">30{N}кг<", f">35{N}кг<", 1)),
        ("front and rear edge swapped on a panel", A, mirr.file, lambda s: s.replace(">перёд<", ">@<").replace(">зад<", ">перёд<").replace(">@<", ">зад<")),
        ("cutting order removed from the sheet that needs it", B, text, lambda s: s.replace("Порядок резов", "Раскладка", 1).replace("Порядок"+N+"резов", "Раскладка", 1)),
        ("price of the white board 2 750 -> 2 570", B, text, after("Ведомость заказа: корпус", f">2{N}750<", f">2{N}570<")),
        ("total of the estimate changed by a rouble", B, text, lambda s: (lambda i: s[:i] + re.sub(r"(\d)(,\d\d<)", lambda k: str((int(k[1]) + 1) % 10) + k[2], s[i:], count=1))(s.index("Всего материалы"))),
        ("a product link leads to another card", B, "word/_rels/document.xml.rels", lambda s: s.replace("8940", "8941", 1)),
        ("price of a bracket in the assembler's table 26 -> 62", A, text, after("Уголок для полок", f">26{N}/", f">62{N}/") if f">26{N}/" in zipfile.ZipFile(fa).read(text).decode("utf-8") else after("Уголок для полок", ">26 /", ">62 /")),
        ("number in running text 1968 -> 1986", B, text, after("Обрезка листа", "1968", "1986")),
    ]
    posts = fig(B, "Присадка Д-02 и Д-06")
    low, up = (min(q["y"] for q in posts.circles if abs(q["r"] - 1.25) < 0.01), max(q["y"] for q in posts.circles if abs(q["r"] - 1.25) < 0.01))
    bar = max(posts.rects(0.45), key=lambda r: r[1])
    same = bar[1] + bar[3] - up                      # where the holes of the right upright would be if it were drilled like the left one
    cases += [
        ("door: hole 1621 -> 1612 in the table of the uprights", B, text, after("Наружная стенка", ">1621<", ">1612<")),
        ("door: hole 830 -> 803 in step Д3", B, text, after("торца отметьте", "; 830;", "; 803;")),
        ("door: right upright drilled like the left one", B, posts.file, lambda s: s.replace(f'cy="{up * 10:g}" r="12.5"', f'cy="{same * 10:g}" r="12.5"')),
        ("door: a middle hole drawn 16 mm off", B, posts.file, lambda s: re.sub(r'(<circle cx=")([\d.]+)(" cy="%g" r="12\.5")' % (low * 10), lambda k: k[1] + f"{float(k[2]) + 15:g}" + k[3], s, count=1)),
        ("door: size А of the lower rail 44,2 -> 42,4", B, text, after("По чертежу", ">44,2<", ">42,4<")),
        ("door: constant 23,57 -> 25,37 in the recalculation", B, text, after("Отверстие под среднюю рамку", "23,57", "25,37")),
        ("door: one roller less in step Д7", B, text, lambda s: re.sub(r"(ролик нижний \()2(.{0,3}шт)", r"\g<1>1\2", s, count=1)),
        ("door: width in the acceptance table 658 -> 685", B, text, after("Ш1, Ш2, Ш3", "658", "685")),
    ]
    part = re.fullmatch(r"(\d)/(\d)", sys.argv[-1])
    last = not part or part[1] == part[2]
    if part:
        cases = cases[int(part[1]) - 1::int(part[2])] if not last else cases[int(part[1]) - 1::int(part[2])] + ([] if (len(cases) - int(part[1])) % int(part[2]) == 0 else cases[-1:])
    missed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for i, (what, name, member, change) in enumerate(cases, 1):
            f = Path(tmp) / f"{i}.docx"
            plant(fa if name == A else fb, f, member, change)
            R = Result()
            d = Doc(f)
            (assembly if name == A else workshop)(R, m, d)
            drawings(R, name, d)
            trace(R, m, name, d)
            hit = [n for n, _, bad in R.rows if bad]
            missed += not hit
            print(f"{'found ' if hit else 'MISSED'}  {what}  <-  {'; '.join(hit)}")
        if last:
            R = Result()                             # the last case against the unchanged PDF: text and PDF differ
            pdf(R, B, d, Path(fb).with_suffix(".pdf"))
            missed += not R.bad
            print(f"{'found ' if R.bad else 'MISSED'}  the Word file and the PDF differ in one number")
    print(f"\n{len(cases) + last - missed} of {len(cases) + last} planted errors found")
    sys.exit(1 if missed else 0)


def run(m, fa, fb, pdfs=True):
    R = Result()
    a, b = Doc(fa), Doc(fb)
    workshop(R, m, b)
    assembly(R, m, a)
    for n, d, f in ((A, a, fa), (B, b, fb)):
        drawings(R, n, d)
        trace(R, m, n, d)
        if pdfs:
            pdf(R, n, d, Path(f).with_suffix(".pdf"))
    return R


def report(R, m):
    out = ["Numbers read from the finished documents, compared with model/params.json", ""]
    w = max(len(n) for n, _, _ in R.rows)
    for n, k, bad in R.rows:
        out.append(f"{'OK  ' if not bad else 'DIFF'}  {n:<{w}}  {k:>5} compared  {len(bad):>3} different")
        out += [f"        {x}" for x in bad[:12]] + ([f"        … and {len(bad) - 12} more"] if len(bad) > 12 else [])
    out += ["", "Whole numbers below 100 in running text are not traced: almost any of them could be found in the model by chance.",
            "In tables, steps and drawings they are compared like the others.", "", f"{sum(k for _, k, _ in R.rows)} comparisons, {R.bad} differences.  model/check.py: {m.R.count['PASS']} passed, {m.R.count['FAIL']} failed, {m.R.count['OPEN']} open."]
    return "\n".join(out)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    m = Model()
    fa, fb = ROOT / "out" / f"{A}.docx", ROOT / "out" / f"{B}.docx"
    if "--selftest" in sys.argv:
        return selftest(m, fa, fb)
    R = run(m, fa, fb)
    t = report(R, m)
    print(t)
    Path(__file__).with_name("verification.txt").write_text(t + "\n", encoding="utf-8")
    sys.exit(1 if R.bad else 0)


if __name__ == "__main__":
    main()
