"""Prices and the estimate: model/prices.json holds the products, this file counts them from the model.

    pip install openpyxl
    python docgen/estimate.py             writes out/Смета.xlsx and out/Смета.pdf (Microsoft Excel recalculates and prints)

load(S) gives every line with its quantity, packs and sum; the documents and the 3D page read the same lines.
"""
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene  # noqa: E402
from nesting import all_layouts  # noqa: E402
from steps import n_of  # noqa: E402

FILE = scene.ROOT / "model" / "prices.json"
STAGES = [("корпус", "Корпус: плита, кромка, крепёж, фурнитура"), ("объект", "Расходные материалы на объект"), ("двери", "Двери-купе и направляющие (второй этап)")]
EPS = 1e-6


def edging(parts):
    """Metres of edging by thickness and colour, from the finished edges."""
    out = {}
    for no, q in parts.items():
        for (t, c), m in edge_of(no, q).items():
            out[(t, c)] = out.get((t, c), 0) + m * q["qty"]
    return dict(sorted(out.items(), key=lambda i: (-i[0][0], i[0][1])))


def edge_of(no, q):
    """The same for one piece."""
    out = {}
    for e, t in q["edges"].items():
        if t:
            colour = "декор" if "декор" in q["material"] and (no != "Б-01" or e == "перед") else "белая"
            out[(t, colour)] = out.get((t, colour), 0) + (q["L"] if e in ("перед", "зад", "свободная кромка") else q["W"]) / 1000
    return out


def track_points(P):
    """Fixings of the top track: the same rule as in the drawings, step at most track_step."""
    return math.ceil((P["L_open"] - 2 * P["track_end"]) / P["track_step"]) + 1


def money(v):
    """1234.5 -> «1 234,50», whole roubles without kopecks."""
    s = f"{v:,.2f}".replace(",", "\u00a0").replace(".", ",")
    return s[:-3] if s.endswith(",00") else s


FORMS = {"лист": ("лист", "листа", "листов"), "хлыст": ("хлыст", "хлыста", "хлыстов"), "комплект": ("комплект", "комплекта", "комплектов"), "туба": ("туба", "тубы", "туб"), "рулон": ("рулон", "рулона", "рулонов")}


def count(n, unit):
    """3, «лист» -> «3 листа»; short units stay as they are."""
    return n_of(n, *FORMS[unit]) if unit in FORMS else f"{n} {unit}"


def load(S, points=None):
    P, M = S["P"], S["M"]
    D = json.loads(FILE.read_text(encoding="utf-8"))
    parts, hw = M["parts"], {h["name"]: h["qty"] for h in M["hardware"]}
    lays = {l["name"]: l for l in all_layouts(P, M)}
    ed = edging(parts)
    A = {k: v["value"] for k, v in D["assumptions"].items()}
    back = [q for n, q in parts.items() if n[0] == "З"]
    beads = [(math.ceil((q["W"] - 2 * P["glue_edge"]) / P["glue_step"] - EPS) + 1) * (q["L"] - 2 * P["glue_edge"]) / 1000 for q in back]
    calc = {"one": (1, "шт."), "glue": (sum(beads) * math.pi * A["bead"] ** 2 / 4, "мл"),
            "pads": (A["pads_each"] * (sum(q["qty"] for n, q in parts.items() if n[0] in "БС") + parts["П-06"]["qty"]), "шт."),
            "brush": (sum(parts[n]["qty"] * parts[n]["L"] for n in ("Д-02", "Д-06")) / 1000, "м"), "track": (points or track_points(P), "шт."), "tape": (2 * P["L_open"] / 1000, "м")}
    seen, rows = set(), []
    for it in D["items"]:
        need, unit, pack, uses = 0, it["unit"], it["pack"], []
        for key in it["need"]:
            kind, _, what = key.partition(":")
            seen.add(key)
            if kind == "sheet":
                need, uses = need + len(lays[what]["sheets"]), uses + lays[what]["nos"]
            elif kind == "edge":
                t, c = what.split(":")
                need, unit = need + ed[(float(t), c)], "м"
                uses += [n for n, q in parts.items() if (float(t), c) in edge_of(n, q)]
            elif kind == "hw":
                need, unit = need + hw[what], "шт."
            elif kind == "bar":
                need, unit, pack = need + parts[what]["qty"], "шт.", math.floor((it["bar"] + P["kerf"]) / (parts[what]["L"] + P["kerf"]))
                uses.append(what)
                if pack < 1:
                    raise SystemExit(f"prices.json: {it['id']}: a bar of {it['bar']} is too short for {what}")
            else:
                need, unit = need + calc[what][0], calc[what][1]
                pack = A["tube"] if what == "glue" else pack
        r = P["reserve"] / 100 if it["reserve"] else 0
        if it["pack"] == 1 and unit == it["unit"] == "м":
            need = round(need, 2)
        buy = max(math.ceil(round(need * (1 + r) / pack, 6)), it.get("minimum", 0))
        rows.append(dict(it, qty=need, qty_unit=unit, per=pack, r=r, buy=buy, sum=round(buy * it["price"], 2), uses=list(dict.fromkeys(uses)), shop=D["suppliers"][it["supplier"]]["name"]))
    # nothing of the model may be left without a price, and no price without a use
    must = {f"sheet:{n}" for n in lays} | {f"edge:{t:g}:{c}" for t, c in ed} | {f"hw:{n}" for n in hw} | {f"bar:{n}" for n, q in parts.items() if not q["W"]}
    if must - seen or {k for k in seen if not k.startswith("calc:")} - must:
        raise SystemExit(f"prices.json does not match the model: no price for {sorted(must - seen)}, no use for {sorted(k for k in seen - must if not k.startswith('calc:'))}")
    by = {k: r for r in rows for k in r["need"]}
    E = {"D": D, "rows": rows, "by": by, "id": {r["id"]: r for r in rows}, "lays": lays, "edging": ed, "A": A,
         "date": "{2}.{1}.{0}".format(*D["date"].split("-")), "stage": {s: round(sum(r["sum"] for r in rows if r["stage"] == s), 2) for s, _ in STAGES}}
    E["total"] = round(sum(E["stage"].values()), 2)
    E["cost"] = part_costs(E, parts, P)
    return E


def goods(E, key):
    """Lines of the estimate bought for one need: «hw:…» may take two, a dowel and its screw."""
    return [r for r in E["rows"] if key in r["need"]]


def part_goods(E, no, q):
    """Lines of the estimate that one numbered part is cut from: sheet, edging or bar."""
    edges = {f"edge:{t:g}:{c}" for t, c in edge_of(no, q)}
    return [r for r in E["rows"] if any(k in edges or k == f"bar:{no}" or (k.startswith("sheet:") and no in E["lays"][k[6:]]["nos"]) for k in r["need"])]


def part_costs(E, parts, P):
    """Material in one piece of each part, offcuts included: a sheet, a bar or a roll is shared out among the parts cut from it.
    So the parts and the hardware together give the total of the estimate."""
    out = {}
    for no, q in parts.items():
        c = 0
        for r in E["rows"]:
            for key in r["need"]:
                kind, _, what = key.partition(":")
                if kind == "sheet" and no in E["lays"][what]["nos"]:
                    lay = E["lays"][what]
                    c += r["sum"] * q["cut_L"] * q["cut_W"] / 1e6 / sum(s["net"] for s in lay["sheets"])
                elif kind == "edge":
                    t, col = what.split(":")
                    c += r["sum"] * edge_of(no, q).get((float(t), col), 0) / E["edging"][(float(t), col)]
                elif kind == "bar" and what == no:
                    c += r["sum"] / sum(parts[k[4:]]["qty"] for k in r["need"])       # a bar may hold two numbers of the same length
        out[no] = c
    return out


# ---------------------------------------------------------------- workbook

def short(v):
    return f"{v:g}".replace(".", ",")


def workbook(E, S, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter as L

    P, M, D = S["P"], S["M"], E["D"]
    wb = Workbook()
    ws = wb.active
    ws.title = "Смета"
    font = lambda **k: Font(name="Arial", size=k.pop("size", 9), **k)
    thin = Side(style="thin", color="999999")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    grey, light, yellow = (PatternFill("solid", fgColor=c) for c in ("D9D9D9", "F2F2F2", "FFFF99"))
    blue = "0000FF"
    RUB = '#,##0.00'

    def put(w, ref, v, fmt=None, bold=False, color=None, fill=None, al="left", size=9, border=True, wrap=True, link=None, italic=False):
        c = w[ref]
        c.value = v
        c.font = font(size=size, bold=bold, italic=italic, color=color or ("0563C1" if link else "000000"), underline="single" if link else None)
        c.alignment = Alignment(horizontal=al, vertical="center", wrap_text=wrap)
        if fmt:
            c.number_format = fmt
        if fill:
            c.fill = fill
        if border:
            c.border = box
        if link:
            c.hyperlink = link
        return c

    head = ["№", "Позиция", "Артикул", "Для чего", "По модели", "Ед.", "В одной покупке", "Запас", "Купить", "Ед. покупки", "Цена, ₽", "Сумма, ₽", "Магазин", "Карточка товара", "Наличие", "Замена и примечание"]
    width = [4.5, 41, 13, 25, 9, 5.5, 9.5, 7, 8, 10, 10.5, 12, 14, 10, 14, 46]
    for i, w in enumerate(width, 1):
        ws.column_dimensions[L(i)].width = w
    last = L(len(head))
    put(ws, "A1", f"Смета материалов. Шкаф-купе {short(P['W'])} × {short(P['H'])} × {short(P['D'])}, изделие {P['_product']}", bold=True, size=14, border=False, wrap=False)
    put(ws, "A2", f"{D['city']}, цены с карточек товаров на {E['date']}. Количество — из модели, по номинальным размерам до замера. Выпуск {S['raw']['about']['issue']}.", border=False, wrap=False)
    put(ws, "A3", "Синим — исходные числа, чёрным — формулы. Измените цену, запас или количество, и сумма пересчитается. Жёлтые ячейки заполните сами: этих чисел в проекте нет.", border=False, wrap=False)
    put(ws, "A4", "Запас на мелкий крепёж и кромку", border=False, wrap=False)
    put(ws, "E4", P["reserve"] / 100, "0%", color=blue, al="center")
    HEAD = 6
    for i, h in enumerate(head, 1):
        put(ws, f"{L(i)}{HEAD}", h, bold=True, fill=grey, al="center")
    ws.row_dimensions[HEAD].height = 27
    names = {k: n for k, n in STAGES}
    r, n, first, totals = HEAD + 1, 0, {}, {}
    for key, title in STAGES:
        put(ws, f"A{r}", title, bold=True, fill=light, size=10, wrap=False)
        for i in range(2, len(head) + 1):
            put(ws, f"{L(i)}{r}", None, fill=light)
        r += 1
        first[key] = r
        for x in (x for x in E["rows"] if x["stage"] == key):
            n += 1
            x["row"] = r
            note = "; ".join(t for t in (f"вместо {x['instead']}" if x["instead"] else "", f"цена со скидкой, без неё {money(x['full'])}" if x.get("full") else "", x["note"]) if t)
            put(ws, f"A{r}", n, al="center")
            put(ws, f"B{r}", x["name"])
            put(ws, f"C{r}", x["art"], al="center")
            put(ws, f"D{r}", purpose(x))
            put(ws, f"E{r}", x["qty"] if x["qty"] == int(x["qty"]) else round(x["qty"], 2), "#,##0.##" if x["qty"] != int(x["qty"]) else "#,##0", color=blue, al="center")
            put(ws, f"F{r}", x["qty_unit"], al="center")
            put(ws, f"G{r}", x["per"], "#,##0", color=blue, al="center")
            put(ws, f"H{r}", "=$E$4" if x["reserve"] else 0, '0%;-0%;"—"', al="center", color=None if x["reserve"] else blue)
            f = f"ROUNDUP(ROUND(E{r}*(1+H{r})/G{r},6),0)"
            put(ws, f"I{r}", f"=MAX({x['minimum']},{f})" if x.get("minimum") else "=" + f, "#,##0", bold=True, al="center")
            put(ws, f"J{r}", x["unit"], al="center")
            put(ws, f"K{r}", x["price"], RUB, color=blue, al="right")
            put(ws, f"L{r}", f"=I{r}*K{r}", RUB, al="right")
            put(ws, f"M{r}", x["shop"])
            put(ws, f"N{r}", "открыть", link=x["url"], al="center")
            put(ws, f"O{r}", x["stock"], al="center")
            put(ws, f"P{r}", note)
            lines = max(math.ceil(len(x["name"]) / 40), math.ceil(len(note) / 46), math.ceil(len(purpose(x)) / 24), math.ceil(len(x["stock"]) / 13), 1)
            ws.row_dimensions[r].height = 12.5 * lines + 2.5
            r += 1
        totals[key] = r
        for i in range(1, len(head) + 1):
            put(ws, f"{L(i)}{r}", None)
        put(ws, f"B{r}", f"Итого: {names[key].split(':')[0].split(' (')[0].lower()}", bold=True)
        put(ws, f"L{r}", f"=SUM(L{first[key]}:L{r - 1})", RUB, bold=True, al="right")
        r += 1
    grand = r
    for i in range(1, len(head) + 1):
        put(ws, f"{L(i)}{r}", None, fill=grey)
    put(ws, f"B{r}", "ВСЕГО МАТЕРИАЛЫ", bold=True, fill=grey, size=11)
    put(ws, f"L{r}", "=" + "+".join(f"L{v}" for v in totals.values()), RUB, bold=True, fill=grey, al="right", size=11)
    ws.row_dimensions[r].height = 18
    E["cells"] = {"total": f"L{grand}", "stage": {k: f"L{v}" for k, v in totals.items()}}

    def frame(a, z):
        """A table under the main one: the name takes two columns, the columns it does not use are joined."""
        for y in range(a, z + 1):
            for i in range(2, len(head) + 1):
                ws[f"{L(i)}{y}"].border = box
            ws.merge_cells(f"B{y}:C{y}")
            ws.merge_cells(f"G{y}:J{y}")
            ws.merge_cells(f"N{y}:O{y}")

    # ---- work and delivery: no rates in the project
    r += 2
    put(ws, f"B{r}", "Работы и доставка", bold=True, size=11, border=False)
    r += 1
    frame(r, r + 5)
    for i, h in ((2, "Работа"), (4, "Объём"), (5, "Кол-во"), (6, "Ед."), (11, "Ставка, ₽"), (12, "Сумма, ₽"), (16, "Примечание")):
        put(ws, f"{L(i)}{r}", h, bold=True, fill=grey, al="center")
    w0 = r + 1
    holes = sum(len(q["holes"]) * q["qty"] for q in M["parts"].values())
    for what, vol, qty, unit, note in (
            ("Цех: раскрой, кромление, присадка", f"{sum(len(l['sheets']) for l in E['lays'].values())} листов, {short(round(sum(E['edging'].values()), 1))} м кромки, {holes} отверстий", 1, "усл.", "расценки СКМ для сравнения — на листе «Варианты»"),
            ("Сборка корпуса, выезд 1", f"{P['people']} чел. × {P['hours_body']} ч", P["people"] * P["hours_body"], "чел.-ч", "оценка конструктора, не хронометраж"),
            ("Монтаж дверей, выезд 2", f"{P['people']} чел. × {P['hours_doors']} ч", P["people"] * P["hours_doors"], "чел.-ч", "оценка конструктора, не хронометраж"),
            ("Доставка плиты и деталей", "магазин — цех — объект", 1, "рейс", "зависит от адреса, этажа и лифта")):
        r += 1
        put(ws, f"B{r}", what)
        put(ws, f"D{r}", vol)
        put(ws, f"E{r}", qty, "#,##0", color=blue, al="center")
        put(ws, f"F{r}", unit, al="center")
        put(ws, f"K{r}", None, RUB, color=blue, fill=yellow, al="right")
        put(ws, f"L{r}", f"=E{r}*K{r}", '#,##0.00;-#,##0.00;"—"', al="right")
        put(ws, f"P{r}", note)
        ws.row_dimensions[r].height = 26
    r += 1
    put(ws, f"B{r}", "ВСЕГО С РАБОТАМИ И ДОСТАВКОЙ", bold=True, fill=grey)
    put(ws, f"L{r}", f'=IF(COUNT(K{w0}:K{r - 1})<{r - w0},"заполните ставки",L{grand}+SUM(L{w0}:L{r - 1}))', RUB, bold=True, fill=grey, al="right")
    ws.row_dimensions[r].height = 26

    # ---- shops
    r += 2
    put(ws, f"B{r}", "Где покупать", bold=True, size=11, border=False)
    r += 1
    frame(r, r + len(D["suppliers"]) + 1)
    for i, h in ((2, "Магазин и адрес"), (4, "Телефон, часы"), (11, "Позиций"), (12, "Сумма, ₽"), (13, "Сайт"), (16, "Примечание")):
        put(ws, f"{L(i)}{r}", h, bold=True, fill=grey, al="center")
    rng = lambda c: f"${c}${HEAD + 1}:${c}${grand - 1}"
    s0 = r + 1
    for s in D["suppliers"].values():
        r += 1
        put(ws, f"B{r}", f"{s['name']}, {s['address']}")
        put(ws, f"D{r}", ", ".join(t for t in (s["phone"], s["hours"]) if t) or "—")
        put(ws, f"K{r}", f'=COUNTIF({rng("M")},"{s["name"]}")', "0", al="center")
        put(ws, f"L{r}", f'=SUMIF({rng("M")},"{s["name"]}",{rng("L")})', RUB, al="right")
        put(ws, f"M{r}", "открыть", link=s["url"], al="center")
        put(ws, f"P{r}", s["note"])
        ws.row_dimensions[r].height = 26
    r += 1
    put(ws, f"B{r}", "Проверка: сумма по магазинам равна итогу", italic=True)
    put(ws, f"L{r}", f'=IF(ABS(SUM(L{s0}:L{r - 1})-L{grand})<0.005,"сходится","НЕ СХОДИТСЯ")', al="right")
    end = r

    ws.freeze_panes = f"C{HEAD + 1}"
    ws.print_title_rows = f"{HEAD}:{HEAD}"
    ws.print_area = f"A1:{last}{end}"
    page(ws)

    # ---------------------------------------------------- second sheet
    w2 = wb.create_sheet("Варианты")
    for i, w in enumerate([17, 50, 13, 11, 8, 11, 62], 1):
        w2.column_dimensions[L(i)].width = w
    put(w2, "A1", "Варианты замены и справочные расценки", bold=True, size=14, border=False, wrap=False)
    put(w2, "A2", f"В смету не входят. {D['city']}, {E['date']}.", border=False, wrap=False)
    for i, h in enumerate(["Что меняется", "Товар", "Артикул", "Цена, ₽", "Ед.", "Карточка", "Когда брать"], 1):
        put(w2, f"{L(i)}4", h, bold=True, fill=grey, al="center")
    r = 4
    for v in D["variants"]:
        r += 1
        put(w2, f"A{r}", v["group"], bold=True)
        put(w2, f"B{r}", f"{v['name']} ({D['suppliers'][v['supplier']]['name']})")
        put(w2, f"C{r}", v["art"], al="center")
        put(w2, f"D{r}", v["price"], RUB, color=blue, al="right")
        put(w2, f"E{r}", v["unit"], al="center")
        put(w2, f"F{r}", "открыть", link=v["url"], al="center")
        put(w2, f"G{r}", v["text"])
        w2.row_dimensions[r].height = 26
    r += 2
    sv = D["services"]
    put(w2, f"A{r}", "Если раскрой, кромление и присадку заказать в СКМ", bold=True, size=11, border=False, wrap=False)
    put(w2, f"G{r}", "прайс на услуги", link=sv["url"], border=False)
    r += 1
    for i, h in ((1, "Операция"), (2, "Объём из модели"), (3, "Кол-во"), (4, "Цена, ₽"), (5, "Ед."), (6, "Сумма, ₽")):
        put(w2, f"{L(i)}{r}", h, bold=True, fill=grey, al="center")
    a = r + 1
    dia = {}
    for q in M["parts"].values():
        for h in q["holes"]:
            dia[h["dia"]] = dia.get(h["dia"], 0) + q["qty"]
    lines = [("Раскрой", f"{n}, листов", len(E["lays"][n]["sheets"]), v, "лист") for n, v in sv["saw"].items()]
    lines += [("Кромление", f"кромка {t.replace('.', ',')}, без запаса", round(sum(m for (x, _), m in E["edging"].items() if x == float(t)), 1), v, "м") for t, v in sv["edge"].items()]
    lines += [("Присадка", f"отверстия Ø{d}" + (", вместе с Ø7" if d == "8" else ""), dia.get(int(d), 0) + (dia.get(7, 0) if d == "8" else 0), v, "шт.") for d, v in sv["hole"].items() if dia.get(int(d), 0) or d == "8"]
    for op, what, q, v, u in lines:
        r += 1
        put(w2, f"A{r}", op)
        put(w2, f"B{r}", what)
        put(w2, f"C{r}", q, "#,##0.##" if q != int(q) else "#,##0", color=blue, al="center")
        put(w2, f"D{r}", v, RUB, color=blue, al="right")
        put(w2, f"E{r}", u, al="center")
        put(w2, f"F{r}", f"=C{r}*D{r}", RUB, al="right")
    r += 1
    put(w2, f"A{r}", "Итого", bold=True, fill=grey)
    for c in "BCDE":
        put(w2, f"{c}{r}", None, fill=grey)
    put(w2, f"F{r}", f"=SUM(F{a}:F{r - 1})", RUB, bold=True, fill=grey, al="right")
    put(w2, f"A{r + 1}", "Зенковка, цековка Ø8 под буртик и криволинейные работы не входят: уточняйте при заказе. Отверстий Ø7 в прайсе нет, взята цена Ø8.", border=False, wrap=False, italic=True)
    w2.print_area = f"A1:G{r + 1}"
    page(w2)
    wb.properties.title, wb.properties.creator = f"Смета, изделие {P['_product']}", "docgen"
    wb.save(path)


def purpose(x):
    """What the product is for, in the words of the documents."""
    kind, _, what = x["need"][0].partition(":")
    if kind in ("sheet", "bar") or (kind == "edge" and len(x["uses"]) <= 3):
        u = x["uses"]
        return spans(u)
    if kind == "edge":
        return {"2": "передние кромки белых деталей", "0.4": "остальные видимые кромки"}[what.split(":")[0]]
    if x["id"] == "br":
        return "полки, опоры, пол, потолок, стена"
    if x["id"] == "scr":
        return "уголки и штанга Ш-01"
    return {"hdf": "", "cf": "полки, рёбра, опоры", "cap": "видимые головки", "pin": "левые концы полок", "dow": "уголки к полу, потолку, стене", "dowscr": "к дюбелям уголков", "dowb": "Б-01 к бетонной стене", "capb": "шляпки дюбелей Б-01", "rod": "Ш-01, секции 3 и 4",
            "glue": "ХДФ к задней стене", "seal": "щели у Б-02", "pad5": "под панели и П-06", "pad3": "уголки, левая стена", "roll": "по 1 на дверь", "rscr": "Д-05, по 2 на рамку", "slo": "Н-02, по 1 на дверь", "sup": "Н-01, двери 2 и 3", "brush": "Д-02 и Д-06, на всю высоту",
            "clip": "концы шлегеля, 4 на дверь", "trfix": "Н-01 к потолку", "tape": "Н-02 к полу, 2 полосы", "clean": "пол и профили дверей перед клейкой"}[x["id"]]


def spans(nos):
    """П-01, П-02, П-03 -> «П-01 … П-03»."""
    out, run = [], []
    for n in sorted(nos, key=lambda n: ("БСПЦЗДН".index(n[0]), n)):
        if run and n[0] == run[-1][0] and int(n[2:]) == int(run[-1][2:]) + 1:
            run.append(n)
        else:
            out, run = out + [run], [n]
    out = (out + [run])[1:]
    return ", ".join(r[0] if len(r) == 1 else f"{r[0]}, {r[1]}" if len(r) == 2 else f"{r[0]} … {r[-1]}" for r in out)


def page(w):
    w.page_setup.orientation, w.page_setup.paperSize, w.page_setup.fitToWidth, w.page_setup.fitToHeight = "landscape", 9, 1, 0
    w.sheet_properties.pageSetUpPr.fitToPage = True
    w.page_margins.left = w.page_margins.right = 0.35
    w.page_margins.top, w.page_margins.bottom = 0.45, 0.5
    w.oddFooter.left.text, w.oddFooter.right.text = "&8&A", "&8стр. &P из &N"
    w.sheet_view.showGridLines = False


def excel(src, xlsx, pdf):
    """Excel recalculates the workbook, so every program shows the sums, and prints it to PDF."""
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(Path(__file__).with_name("toxlsx.ps1")), "-in", str(src), "-out", str(xlsx), "-pdf", str(pdf)], capture_output=True)
    if r.returncode or not Path(pdf).exists():
        raise SystemExit("Excel could not finish " + str(src) + "\n" + r.stderr.decode("cp866", "replace"))


def test(E, path):
    """The sums Excel computed against the sums computed here."""
    from openpyxl import load_workbook
    w = load_workbook(path, data_only=True)
    ws = w["Смета"]
    bad = [f"{x['id']}: buy {ws[f'I{x["row"]}'].value} / {x['buy']}, sum {ws[f'L{x["row"]}'].value} / {x['sum']}" for x in E["rows"]
           if ws[f"I{x['row']}"].value != x["buy"] or abs(ws[f"L{x['row']}"].value - x["sum"]) > 0.005]
    bad += [f"{k}: {ws[c].value} / {E['stage'][k]}" for k, c in E["cells"]["stage"].items() if abs(ws[c].value - E["stage"][k]) > 0.005]
    bad += [] if abs(ws[E["cells"]["total"]].value - E["total"]) < 0.005 else [f"total {ws[E['cells']['total']].value} / {E['total']}"]
    for s in w:
        bad += [f"{s.title}!{c.coordinate}: {c.value}" for row in s.iter_rows() for c in row if isinstance(c.value, str) and re.match(r"#(REF|DIV|VALUE|NAME|N/A|NUM|NULL)", c.value) or c.value == "НЕ СХОДИТСЯ"]
    if bad:
        raise SystemExit("the workbook and the model disagree:\n  " + "\n  ".join(bad))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    E = load(S := scene.load())
    out = scene.ROOT / "out"
    out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        workbook(E, S, t / "a.xlsx")
        excel(t / "a.xlsx", t / "b.xlsx", t / "b.pdf")
        test(E, t / "b.xlsx")
        for ext in ("xlsx", "pdf"):
            (out / f"Смета.{ext}").write_bytes((t / f"b.{ext}").read_bytes())
    for r in E["rows"]:
        print(f"{r['id']:8} {r['qty']:>8.2f} {r['qty_unit']:4} /{r['per']:<4} -> {r['buy']:>4} {r['unit']:9} × {r['price']:>8} = {r['sum']:>9.2f}  {r['name'][:60]}")
    print({k: v for k, v in E["stage"].items()}, "total", E["total"])


if __name__ == "__main__":
    main()
