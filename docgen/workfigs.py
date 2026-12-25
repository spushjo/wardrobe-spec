"""Workshop drawings: datum corner, typical holes, drilling of every part, rib sub-assembly, sheet layouts."""
from collections import OrderedDict

from canvas import BLACK, GREY, LIGHT, WHITE, Canvas, num, text_w
from scene import Flat, build

LW = 277                                             # width of a landscape drawing
DRILLED = ["Б-01", "С-01", "С-02", "С-03", "П-01", "П-02", "П-03", "П-04", "П-05", "П-06", "П-07", "Ц-01", "Ц-02"]


def kind(no):
    return build.kind_of(no)


ENDS = {"up": ("нижний торец", "верхний торец", "от нижнего торца"), "shelf": ("левый торец", "правый торец", "от левого торца"), "strip": ("левый торец", "правый торец", "от левого торца")}
FACE = {("up", "-T"): "правая пласть", ("shelf", "-T"): "верхняя пласть", ("shelf", "+T"): "нижняя пласть", ("up", "-L"): "верхний торец", ("shelf", "-L"): "правый торец", ("strip", "+W"): "кромка к полке"}


class Work:
    def __init__(self, S):
        self.S, self.P, self.M, self.parts = S, S["P"], S["M"], S["M"]["parts"]

    # ------------------------------------------------ hole symbols
    def mark(self, c, x, y, h, s=1.0):
        """Through hole with a countersink, through hole for a dowel, blind hole for a pin."""
        P = self.P
        if h["dia"] == P["cf_shank"]:
            c.circle(x, y, 1.05 * s, WHITE, BLACK, 0.22)
            c.circle(x, y, 0.5 * s, BLACK, None, 0)
        elif h["dia"] == P["an_d"]:
            c.circle(x, y, 1.05 * s, WHITE, BLACK, 0.3)
            c.line(x - 1.05 * s, y, x + 1.05 * s, y, 0.18)
            c.line(x, y - 1.05 * s, x, y + 1.05 * s, 0.18)
        else:
            c.circle(x, y, 0.75 * s, WHITE, BLACK, 0.3)

    def sign(self, h):
        """The same symbol for the table."""
        c = Canvas(9, 3.6, "Знак отверстия")
        if h["dir"][1] == "T":
            self.mark(c, 4.5, 1.8, h, 1.15)
        else:
            c.poly([(0.6, 1), (8, 1), (8, 2.6), (0.6, 2.6)], None, BLACK, 0.22, (0.9, 0.5))
        return c

    def rows(self, no):
        """Holes grouped by face, distance along the part, diameter and depth."""
        g = OrderedDict()
        for h in self.parts[no]["holes"]:
            L, W, T = h["p"]
            along, across = (None, W) if h["dir"][1] == "L" else (L, W) if h["dir"][1] == "T" else (L, None)
            g.setdefault((h["dir"], along, h["dia"], h["depth"], h["head"], h["use"], T if h["dir"][1] != "T" else None), []).append(across)
        out = []
        for (d, L, dia, dep, head, use, T), ws in g.items():
            out.append({"dir": d, "L": L, "dia": dia, "depth": dep, "head": head, "use": use, "T": T, "W": sorted(w for w in ws if w is not None), "n": len(ws)})
        order = {"-T": 0, "+T": 1, "-L": 2, "+W": 2}
        return sorted(out, key=lambda r: (order[r["dir"]], r["dia"] != self.P["cf_shank"], r["dia"], r["L"] or 0))

    # ------------------------------------------------ one view of a part
    def view(self, c, no, x, y, k, under=False, title=None):
        """Part lying flat, bottom or left end on the left. Shelf from above: front edge below. Right face of a panel, shelf from below, rib: front (joint) edge on top."""
        P, q, kd = self.P, self.parts[no], kind(no)
        a, b = q["L"] / k, q["W"] / k
        up = under or kd in ("strip", "up")                   # datum edge is drawn on top
        X = lambda L: x + L / k
        Y = (lambda W: y + W / k) if up else (lambda W: y + b - W / k)
        c.rect(x, y, a, b, WHITE, BLACK, 0.45)
        e = q["edges"].get("перед")
        yf = Y(0)
        if e:
            c.line(x, yf + (0.45 if up else -0.45), x + a, yf + (0.45 if up else -0.45), 0.8)
        face = "+T" if under else "-T"
        hs = [h for h in q["holes"] if h["dir"] == face]
        for h in hs:
            self.mark(c, X(h["p"][0]), Y(h["p"][1]), h)
        for h in q["holes"]:
            if h["dir"] == "-L":
                w = max(h["dia"] / k / 2, 0.6)
                c.poly([(X(q["L"]), Y(h["p"][1]) - w), (X(q["L"] - h["depth"]), Y(h["p"][1]) - w), (X(q["L"] - h["depth"]), Y(h["p"][1]) + w), (X(q["L"]), Y(h["p"][1]) + w)], None, BLACK, 0.22, (0.9, 0.5))
            elif h["dir"] == "+W":
                w = max(h["dia"] / k / 2, 0.6)
                s = 1 if up else -1
                c.poly([(X(h["p"][0]) - w, Y(0)), (X(h["p"][0]) - w, Y(0) + s * h["depth"] / k), (X(h["p"][0]) + w, Y(0) + s * h["depth"] / k), (X(h["p"][0]) + w, Y(0))], None, BLACK, 0.22, (0.9, 0.5))
        # datum corner
        s = 1 if up else -1
        c.poly([(x, yf), (x + 5, yf), (x, yf + s * 5)], BLACK, None, 0)
        c.circle(x, yf, 1.5, WHITE, BLACK, 0.45)
        c.circle(x, yf, 0.45, BLACK, None, 0)
        return X, Y, a, b

    def names(self, c, no, x, y, a, b, pt=8, up=False, face=None):
        kd = kind(no)
        l, r, _ = ENDS[kd]
        if b > 25:
            c.text(x + 3.2, y + b / 2, l, pt, anchor="m", rot=-90)
            c.text(x + a - 2, y + b / 2, r, pt, anchor="m", rot=-90)
        if face:
            c.text(x + a * 0.3, y + b * 0.36, face, pt + 1.5, True, "m", "mid")

    def drilling(self, no):
        """The drilling drawing of one part, with every coordinate from the datum corner."""
        P, q, kd = self.P, self.parts[no], kind(no)
        if kd == "up" and q["L"] > 1000:
            return self.vertical(no)
        if kd == "strip":
            return self.strip(no)
        two = any(h["dir"] == "+T" for h in q["holes"])
        k = 5
        a, b = q["L"] / k, q["W"] / k
        top = [h for h in q["holes"] if h["dir"] == "-T"]
        low_row = any(h["p"][1] < q["W"] / 2 for h in top)      # coordinates under the part or above it
        x, y = 24, 26 if not low_row else 19
        c = Canvas(LW, y + b + (26 if low_row else 11), f"Присадка {no}")
        views = [(x, False)] + ([(x + a + 32, True)] if two else [])
        for vx, under in views:
            X, Y, _, _ = self.view(c, no, vx, y, k, under)
            hs = [h for h in q["holes"] if h["dir"] == ("+T" if under else "-T")]
            ends = [h for h in q["holes"] if h["dir"] == "-L"]
            if under:
                self.names(c, no, vx, y, a, b, up=True, face="вид снизу")
                c.text(vx + a / 2, y + b - 2, "задний край", 8, anchor="m")
            else:
                self.names(c, no, vx, y, a, b, face={"shelf": "вид сверху", "up": "правая пласть"}[kd])
                self.front_name(c, vx, y + b, hs, X, Y)
                c.text(vx + a * 0.72, y + 3.6, "задний край", 8, anchor="m")
            base_y = y if under else y + b
            # along the part: each row of holes has its own line of coordinates
            by_w = OrderedDict()
            for h in hs:
                by_w.setdefault(h["p"][1], set()).add(h["p"][0])
            for i, (wv, Ls) in enumerate(sorted(by_w.items())):
                low = (Y(wv) > y + b / 2)
                if len(by_w) > 1 and len({frozenset(v) for v in by_w.values()}) == 1 and i > 0:
                    continue                         # both rows share the same coordinates: one line is enough
                low = low if not under else False
                at = y + b + 13 if low else y - 13
                foot = Y(wv)
                c.ordinate([(X(L), foot + (1.3 if low else -1.3)) for L in Ls], X(0), True, at, k, 8.5, sign=1 if low else -1)
            # across the part
            off = -6
            for wv in sorted({h["p"][1] for h in hs}):
                c.dim(vx, base_y, vx, Y(wv), off, k, 8.5)
                off -= 6
            if ends and not under:
                off = 6
                for wv in sorted({h["p"][1] for h in ends}):
                    c.dim(X(q["L"]), base_y, X(q["L"]), Y(wv), off, k, 8.5)
                    off += 6
            c.dim(X(0), y + b, X(q["L"]), y + b, 23.5 if low_row else 8.5, k, 9, bold=True)
            if not under:
                c.dim(X(q["L"]), y, X(q["L"]), y + b, 18.5, k, 9, bold=True)
        ends = [h for h in q["holes"] if h["dir"] == "-L"]
        if ends and not two:
            self.end_detail(c, 205, y, ends[0], ENDS[kd][1], q["T"], {"shelf": ("нижняя пласть", "верхняя пласть"), "up": ("левая пласть", "правая пласть")}[kd])
        return c

    def front_name(self, c, x, yb, hs, X, Y, top=False):
        """Name of the datum edge, set where no hole is."""
        taken = [X(h["p"][0]) for h in hs if abs(Y(h["p"][1]) - yb) < 9]
        w = text_w("передний край", 8)
        u = x + 9
        while any(t - 2.5 < u + w and t + 2.5 > u for t in taken):
            u += 2
        c.text(u, yb + 3.9 if top else yb - 1.9, "передний край", 8)

    def end_detail(self, c, x, y, h, name, T, faces, k=1):
        """Blind hole in an end, true size."""
        P = self.P
        c.text(x, y - 12.5, f"Отверстие в торце, 1:{k}", 9, True)
        c.text(x, y - 8, name + " — справа", 8)
        L = 50
        c.hatch([(x, y), (x + L, y), (x + L, y + T), (x, y + T)], 1.6, w=0.13)
        yc = y + T - h["p"][2]
        d, dep = h["dia"], h["depth"]
        c.poly([(x + L, yc - d / 2), (x + L - dep, yc - d / 2), (x + L - dep - 1.4, yc), (x + L - dep, yc + d / 2), (x + L, yc + d / 2)], WHITE, BLACK, 0.3)
        c.line(x + L - dep - 4, yc, x + L + 3, yc, 0.13, BLACK, (3, 0.7, 0.5, 0.7))
        c.dim(x + L - dep, y + T, x + L, y + T, 6, k, 9)
        c.dim(x + L, y + T, x + L, yc, 6, k, 9)
        c.dim(x, y, x, y + T, -5, k, 9)
        c.text(x + 1, y - 1.2, faces[1], 8)
        c.text(x + L - dep / 2, yc + 1.1, f"Ø{num(d)}", 8.5, True, "m", halo=False)

    def vertical(self, no):
        P, q = self.P, self.parts[no]
        k = 10
        a, b = q["L"] / k, q["W"] / k
        x, y = 15, 24
        c = Canvas(LW, y + b + 25, f"Присадка {no}")
        X, Y, _, _ = self.view(c, no, x, y, k)
        g = {}
        for h in q["holes"]:
            g.setdefault(h["dia"], []).append(h)
        cf, pins, dow = g.get(P["cf_shank"], []), g.get(P["pin_d"], []), g.get(P["an_d"], [])
        low, high = (cf, pins) if cf else (dow, pins)
        for hs, at, sign in ((low, y + b + 12, 1), (high, y - 12, -1)):
            if not hs:
                continue
            edge = max(h["p"][1] for h in hs) if sign > 0 else min(h["p"][1] for h in hs)
            c.ordinate([(X(L), Y(edge) + sign * 1.4) for L in sorted({h["p"][0] for h in hs})], X(0), True, at, k, 9, sign=sign, min_step=3.6)
        for hs, side in ((low, -1), (high, 1)):
            off = 5
            for wv in sorted({h["p"][1] for h in hs}):
                xx = X(0) if side < 0 else X(q["L"])
                c.dim(xx, y, xx, Y(wv), side * off, k, 8.5)
                off += 5.5
        c.dim(X(q["L"]), y, X(q["L"]), y + b, 16, k, 9, bold=True)
        c.text(x + a / 2 - 4, y + b / 2, "правая пласть", 9.5, True, "m", "mid")
        c.text(x + 3.4, y + b / 2, "нижний торец", 8, anchor="m", rot=-90) if b > 40 else c.text(x + 3.4, y + b / 2, "низ", 8, anchor="m", rot=-90)
        c.text(x + a - 1.8, y + b / 2, "верхний торец" if b > 40 else "верх", 8, anchor="m", rot=-90)
        self.front_name(c, x, y, q["holes"], X, Y, True)
        c.text(x + 40, y + b - 1.6, "задний край", 8) if not any(abs(X(h["p"][0]) - (x + 48)) < 11 and h["p"][1] > q["W"] - 70 for h in q["holes"]) else c.text(x + a / 2 + 12, y + b - 1.6, "задний край", 8)
        c.dim(X(0), y + b, X(q["L"]), y + b, 21.5, k, 9, bold=True)
        return c

    def strip(self, no):
        P, q = self.P, self.parts[no]
        k = 4
        a, b = q["L"] / k, q["W"] / k
        x, y = 14, 21
        c = Canvas(LW, 57, f"Присадка {no}")
        X, Y, _, _ = self.view(c, no, x, y, k)
        hs = q["holes"]
        c.ordinate([(X(h["p"][0]), Y(0) - 0.6) for h in hs], X(0), True, y - 12, k, 9, sign=-1)
        c.text(x + a / 2 + 16, y - 1.2, "кромка к полке", 8, True)
        c.text(x + a / 2 + 22, y + b / 2, "передняя пласть", 8, False, "m", "mid")
        c.dim(X(0), y + b, X(q["L"]), y + b, 8, k, 9, bold=True)
        c.dim(X(q["L"]), y, X(q["L"]), y + b, 6, k, 9, bold=True)
        h = hs[0]
        # section through the joint edge, true size
        xx, yy, T, L = 226, 14, q["T"], 41
        c.text(xx - 8, 5, "Отверстие в кромке, 1:1", 9, True)
        c.hatch([(xx, yy), (xx + T, yy), (xx + T, yy + L), (xx, yy + L)], 1.6, w=0.13)
        xc, d, dep = xx + h["p"][2], h["dia"], h["depth"]
        c.poly([(xc - d / 2, yy), (xc - d / 2, yy + dep), (xc, yy + dep + 1.4), (xc + d / 2, yy + dep), (xc + d / 2, yy)], WHITE, BLACK, 0.3)
        c.line(xc, yy - 2, xc, yy + dep + 4, 0.13, BLACK, (3, 0.7, 0.5, 0.7))
        c.dim(xx, yy, xc, yy, -3, 1, 9, side=-1)
        c.dim(xx + T, yy, xx + T, yy + dep, 6, 1, 9)
        c.leader(xc + 1, yy + 20, xx + T + 13, yy + 34, f"Ø{num(d)}", 9, True)
        return c

    def supports(self):
        """П-06 and П-07 side by side: the same holes, different heights."""
        P, k = self.P, 5
        c = Canvas(LW, 117, "Присадка П-06 и П-07")
        y = 26
        for no, x in (("П-06", 14), ("П-07", 112)):
            q = self.parts[no]
            X, Y, a, b = self.view(c, no, x, y, k)
            c.text(x, y - 4, no, 11, True)
            c.text(x + a, y - 4, "правая пласть", 8.5, anchor="r")
            self.names(c, no, x, y, a, b)
            c.text(x + 9, y + 3.9, "передний край", 8)
            c.text(x + a / 2, y + b - 1.9, "задний край", 8, anchor="m")
            off = 6
            for wv in sorted({h["p"][1] for h in q["holes"]}):
                c.dim(X(q["L"]), y, X(q["L"]), Y(wv), off, k, 8.5)
                off += 6
            c.dim(X(q["L"]), y, X(q["L"]), y + b, 18.5, k, 9, bold=True)
            c.dim(X(0), y + b, X(q["L"]), y + b, 9, k, 9, bold=True)
        q = self.parts["П-06"]
        self.end_detail(c, 215, 26, q["holes"][0], "верхний торец", q["T"], ("левая пласть", "правая пласть"))
        return c

    # ------------------------------------------------ labels
    def labels(self, items):
        """One sheet of 21 labels, 63.5 × 38.1. items: (part, n, of). The strip below goes on the hidden end of the panel."""
        P = self.P
        w, h, gx = 63.5, 38.1, 2.5
        c = Canvas(3 * w + 2 * gx, 7 * h, "Бирки деталей")
        for i, (no, n, of) in enumerate(items):
            x, y = (i % 3) * (w + gx), (i // 3) * h
            q = self.parts[no]
            c.rect(x, y, w, h, None, GREY, 0.1)
            c.text(x + 2.5, y + 5.2, P["_product"], 9, True)
            c.text(x + w - 2.5, y + 5.2, f"{n} из {of}", 9, anchor="r")
            tw_ = c.text(x + 2.5, y + 14.6, no, 23, True)
            nm = q["name"].split(" ")
            rows, cur = [], ""
            for t in nm:
                if cur and text_w(cur + " " + t, 8.5) > w - tw_ - 8:
                    rows.append(cur)
                    cur = t
                else:
                    cur = (cur + " " + t).strip()
            rows.append(cur)
            c.lines(x + tw_ + 5.5, y + (11.4 if len(rows) > 1 else 13.6), rows[:3], 8.5)
            size = num(q["L"]) + (f" × {num(q['W'])} × {num(q['T'])}" if q["W"] else " длина")
            c.text(x + 2.5, y + 21.6, size, 13, True)
            e = q["edges"]
            s = "номинал · " if P["_nominal"] else ""
            s += f"перёд — кромка {num(e['перед'])}" if e.get("перед") else "без отверстий" if no[0] == "З" else "кромка с отверстиями — к полке" if no[0] == "Ц" else "текстура вдоль длины" if no == "Д-01" else {"Д-02": "канавка слева; два отверстия — низ", "Д-06": "канавка справа; два отверстия — низ"}.get(no, q["note"])
            c.text(x + 2.5, y + 26, s, 7.5)
            c.line(x, y + 28.6, x + w, y + 28.6, 0.13, BLACK, (1.5, 1))
            c.text(x + 2.5, y + 34.6, f"{P['_product']} / {no}", 11, True)
            c.text(x + w - 2.5, y + 34.4, "на торец" if q["W"] and no[0] not in "ЗЦ" else "к стене" if no[0] == "З" else "на кромку" if no[0] == "Ц" else "на бирку", 7.5, anchor="r")
        return c

    # ------------------------------------------------ typical holes and datum
    def datum(self):
        """Three ways a part lies on the bench, always with the datum corner at the same hand."""
        c = Canvas(176, 62, "Базовый угол детали")
        items = (("Боковины, стойки, опоры", "правая пласть вверх", "низ", "верх", "передний край", True), ("Полки", "верхняя пласть вверх", "левый торец", "правый торец", "передний край", False),
                 ("Рёбра", "передняя пласть вверх", "левый торец", "правый торец", "кромка к полке", True))
        for i, (t, f, l, r, e, top) in enumerate(items):
            x, w = i * 60 + 3, 50
            c.text(x, 5, t, 9.5, True)
            y, h = 14, (11 if e[0] == "к" else 20)
            y = y + (0 if not top else 4)
            c.rect(x, y, w, h, LIGHT, BLACK, 0.45)
            yf = y if top else y + h
            s = 1 if top else -1
            if e[0] == "п":
                c.line(x, yf + s * 0.45, x + w, yf + s * 0.45, 0.8)
            c.poly([(x, yf), (x + 5, yf), (x, yf + s * 5)], BLACK, None, 0)
            c.circle(x, yf, 1.5, WHITE, BLACK, 0.45)
            c.circle(x, yf, 0.45, BLACK, None, 0)
            c.text(x + w / 2, y + h / 2, f, 8.5, False, "m", "mid", halo=False)
            c.text(x + w / 2 + 3, yf + (-1.2 if top else 3.8), e, 8, True, "m")
            c.arrow(x + 2, (y + h + 9), x + 20, (y + h + 9), 0.3, 2.4)
            c.text(x + 21.5, y + h + 10, "по длине", 8)
            xa = x + w + 2.5
            c.arrow(xa, yf, xa, yf + s * min(h, 12), 0.3, 2.4)
            c.text(x + 1.8, y + h + 14.5, l + " — слева", 8)
        c.circle(5, 58, 1.5, WHITE, BLACK, 0.45)
        c.circle(5, 58, 0.45, BLACK, None, 0)
        c.text(8.5, 59.1, "база: от этого угла все размеры. Стрелка справа — «от переднего края», у рёбер — глубина от кромки.", 8.5)
        return c

    def typical(self):
        """Typical holes in section, true size."""
        P = self.P
        c = Canvas(176, 66, "Типовые отверстия, масштаб 1:1")
        T = P["t_w"]
        # confirmat joint
        x, y = 8, 14
        c.text(1, 5, "1. Конфирмат: сквозное и глухое", 9, True)
        c.hatch([(x, y), (x + T, y), (x + T, y + 34), (x, y + 34)], 1.6, w=0.13)
        yc, dep = y + 17, P["cf_L"] - T + P["cf_over"]
        c.hatch([(x + T + 1, yc - 8), (x + T + 46, yc - 8), (x + T + 46, yc + 8), (x + T + 1, yc + 8)], 1.6, angle=-45, w=0.13)
        r1, r2, r3 = P["cf_head"] / 2, P["cf_shank"] / 2, P["cf_core"] / 2
        c.poly([(x, yc - r1), (x + r1 - r2, yc - r2), (x + T, yc - r2), (x + T, yc + r2), (x + r1 - r2, yc + r2), (x, yc + r1)], WHITE, BLACK, 0.3)
        x2 = x + T + 1
        c.poly([(x2, yc - r3), (x2 + dep, yc - r3), (x2 + dep + 1.4, yc), (x2 + dep, yc + r3), (x2, yc + r3)], WHITE, BLACK, 0.3)
        c.line(x - 4, yc, x2 + dep + 5, yc, 0.13, BLACK, (3, 0.7, 0.5, 0.7))
        c.dim(x, yc - r1, x, yc + r1, -3.5, 1, 8.5, pre="Ø")
        c.text(x + T / 2 + 1, yc + 1.1, f"Ø{num(P['cf_shank'])}", 8.5, True, "m", halo=False)
        c.text(x2 + dep / 2, yc + 1.1, f"Ø{num(P['cf_core'])}", 8.5, True, "m", halo=False)
        c.dim(x2, yc + 8, x2 + dep, yc + 8, 5, 1, 9)
        c.dim(x2 + 45, yc, x2 + 45, yc + 8, 4, 1, 9)
        c.dim(x, y + 34, x + T, y + 34, 5, 1, 9)
        # pin
        x = 98
        c.text(88, 5, "2. Полкодержатель", 9, True)
        c.hatch([(x, y), (x + T, y), (x + T, y + 34), (x, y + 34)], 1.6, w=0.13)
        d, dp, hd, ht = P["pin_d"] / 2, P["pin_depth"], P["pin_head"] / 2, P["pin_head_t"]
        c.poly([(x + T, yc - hd), (x + T - ht, yc - hd), (x + T - ht, yc - d), (x + T - dp, yc - d), (x + T - dp, yc + d), (x + T - ht, yc + d), (x + T - ht, yc + hd), (x + T, yc + hd)], WHITE, BLACK, 0.3)
        c.dim(x + T, yc - hd, x + T, yc + hd, 4.5, 1, 8.5, pre="Ø")
        c.line(x - 1, yc, x + T + 5, yc, 0.13, BLACK, (3, 0.7, 0.5, 0.7))
        c.dim(x + T - dp, y + 34, x + T, y + 34, 5, 1, 9)
        c.text(x + T - dp / 2, yc + 1.1, f"Ø{num(P['pin_d'])}", 8.5, True, "m", halo=False)
        c.lines(88, 59, [f"цековка Ø{num(P['pin_head'])} глубиной {num(ht)}:", "в неё садится буртик"], 8)
        # dowel
        x = 146
        c.text(136, 5, "3. Дюбель, только Б-01", 9, True)
        c.hatch([(x, y), (x + T, y), (x + T, y + 34), (x, y + 34)], 1.6, w=0.13)
        d = P["an_d"] / 2
        c.poly([(x, yc - d), (x + T, yc - d), (x + T, yc + d), (x, yc + d)], WHITE, BLACK, 0.3)
        c.line(x - 5, yc, x + T + 5, yc, 0.13, BLACK, (3, 0.7, 0.5, 0.7))
        c.text(x + T / 2, yc + 1.1, f"Ø{num(P['an_d'])}", 8.5, True, "m", halo=False)
        c.dim(x, y + 34, x + T, y + 34, 5, 1, 9)
        c.lines(136, 59, ["сквозное под дюбель;", "потай — на объекте"], 8)
        c.lines(1, 59, [f"сквозное с зенковкой Ø{num(P['cf_head'])} — в стойке, полке;", "глухое — в торце полки и опоры, в кромке ребра"], 8)
        return c

    # ------------------------------------------------ ribs on the shelves
    def ribs(self):
        """Side view of the three kinds of shelf with ribs, and the plan of the screws."""
        S, P, M = self.S, self.P, self.M
        c = Canvas(LW, 84, "Сборка полок с рёбрами")
        by = S["byid"]
        for n, (uid, title) in enumerate((("П-02/1.4", "П-02 и П-03 + 2 ребра Ц-01"), ("П-04/3.3", "П-04 + 2 ребра Ц-02"), ("П-05/3.1", "П-05 + ребро Ц-02"))):
            x = n * 93
            c.text(x + 1, 5, title, 9.5, True)
            c.text(x + 89, 5, "1:5", 8, anchor="r")
            b = by[uid]["box"]
            o = Flat(c, S, "left", 5, x + 10, 48, b[1][0], b[2][0])
            ids = [i for i in M["inst"] if i["place"] == "strip:" + uid]
            c.hatch(o.quad(b), 1.4, angle=-45, w=0.13, outline=0.3)
            for i in ids:
                q = i["box"]
                c.hatch(o.quad(q), 1.4, w=0.13, outline=0.45)
                up = q[2][0] >= b[2][1] - 1e-6
                xc = o.p(sum(q[1]) / 2, 0)[0]
                y0, y1 = o.p(0, b[2][0 if up else 1])[1], o.p(0, b[2][0 if up else 1] + (50 if up else -50))[1]
                c.line(xc, y0, xc, y1, 0.9)
                c.line(xc - 1, y0, xc + 1, y0, 0.6)
                c.text(o.p(q[1][1], 0)[0] + (1.5 if q[1][0] < 100 else 1.5 if len(ids) == 1 else 0) - (0 if q[1][0] < 200 else 5), o.p(0, sum(q[2]) / 2)[1], i["no"], 8, True, "l" if q[1][0] < 200 else "r", "mid")
                o.dim((q[1][0] if q[1][0] < 200 else q[1][1], q[2][0]), (q[1][0] if q[1][0] < 200 else q[1][1], q[2][1]), -4 if q[1][0] < 200 else 5, pt=8.5)
            top = max(i["box"][2][1] for i in ids + [by[uid]])
            low = min(i["box"][2][0] for i in ids)
            fr = max(ids, key=lambda i: i["box"][1][1])["box"]
            if len(ids) > 1:
                o.dim((fr[1][1], fr[2][0 if fr[2][0] < b[2][0] else 1]), (b[1][1], fr[2][0 if fr[2][0] < b[2][0] else 1]), 6 if fr[2][0] < b[2][0] else -6, pt=8.5, side=-1)
            else:
                o.dim((fr[1][1], low), (b[1][1], low), 6, pt=8.5)
            c.text(*o.p((b[1][0] + b[1][1]) / 2, b[2][1] + 12), uid.split("/")[0], 9, True, "m")
            c.text(x + 8, 76, "задний край", 8)
            c.text(x + 82, 76, "передний край", 8, anchor="r")
        return c

    def ribs_plan(self):
        """Ribs seen from above: ends of the ribs and screws from the ends of the shelf."""
        P, M = self.P, self.M
        c = Canvas(LW, 40, "Места рёбер и конфирматов по длине полки")
        for (no, rib, x, k) in (("П-02", "Ц-01", 14, 6), ("П-05", "Ц-02", 160, 6)):
            q, r = self.parts[no], self.parts[rib]
            a = q["L"] / k
            y = 18
            c.rect(x, y, a, 16 / k, WHITE, BLACK, 0.45)
            c.rect(x + P["strip_gap"] / k, y + 16 / k, r["L"] / k, r["W"] / k, LIGHT, BLACK, 0.45)
            xs = sorted({h["p"][0] for h in q["holes"] if h["use"] == "в " + rib})
            for v in xs:
                c.line(x + v / k, y, x + v / k, y + 50 / k, 0.8)
            c.ordinate([(x + v / k, y - 0.4) for v in xs], x, True, y - 6.5, k, 8.5, sign=-1)
            c.dim(x, y + 16 / k + r["W"] / k, x + P["strip_gap"] / k, y + 16 / k + r["W"] / k, 5, k, 8.5, side=-1)
            c.dim(x + (q["L"] - P["strip_gap"]) / k, y + 16 / k + r["W"] / k, x + a, y + 16 / k + r["W"] / k, 5, k, 8.5, side=1)
            c.text(x + a / 2, y + 16 / k + r["W"] / k + 5, f"{rib}, вид спереди", 8, anchor="m")
            c.text(x + a + 2, y + 2.6, ("П-02, П-03" if no == "П-02" else "П-04, П-05"), 8.5, True)
        return c

    # ------------------------------------------------ sheet layouts
    def sheet(self, lay, n, k=18, w=176):
        """One sheet: strips from the bottom, parts with number and cutting size, offcuts hatched."""
        P, (SL, SW), s = self.P, lay["size"], lay["sheets"][n]
        ox, oy = 5.5, 5.5
        c = Canvas(w, SW / k + 13.5, f"Карта раскроя: {lay['name']}, лист {n + 1}")
        c.rect(ox, oy, SL / k, SW / k, WHITE, BLACK, 0.5)
        t = P["trim"] / k
        c.rect(ox + t, oy + t, SL / k - 2 * t, SW / k - 2 * t, None, GREY, 0.13)
        y1 = oy + SW / k
        for o in s["off"]:
            if min(o["L"], o["W"]) < 30:
                continue
            q = [(ox + o["x"] / k, y1 - o["y"] / k), (ox + (o["x"] + o["L"]) / k, y1 - o["y"] / k), (ox + (o["x"] + o["L"]) / k, y1 - (o["y"] + o["W"]) / k), (ox + o["x"] / k, y1 - (o["y"] + o["W"]) / k)]
            c.hatch(q, 3.2, w=0.1, stroke=GREY, outline=0.13)
            if o["L"] / k > 15 and o["W"] / k > 7:
                txt = f"{int(o['L'])} × {int(o['W'])}"
                rot = 0 if o["L"] / k > text_w(txt, 7.5) + 2 else -90
                c.text((q[0][0] + q[1][0]) / 2 + (1 if rot else 0), (q[0][1] + q[2][1]) / 2 + (0 if rot else 1), txt, 7.5, anchor="m", rot=rot)
        for p in s["cells"]:
            x, y, a, b = ox + p["x"] / k, y1 - (p["y"] + p["W"]) / k, p["L"] / k, p["W"] / k
            c.rect(x, y, a, b, WHITE, BLACK, 0.4)
            sz = f"{num(p['W'])} × {num(p['L'])}" if p["turn"] else f"{num(p['L'])} × {num(p['W'])}"
            if p["turn"] and a < 11:
                c.text(x + a / 2, y + b / 2, f"{p['no']}  {sz}", 7.5, True, "m", "mid", rot=-90, halo=False)
            elif b > 11:
                if a > text_w(sz, 8.5) + 1.5:
                    c.text(x + a / 2, y + b / 2 - 0.6, p["no"], 11, True, "m")
                    c.text(x + a / 2, y + b / 2 + 4, sz, 8.5, anchor="m")
                else:
                    c.text(x + a / 2 - 0.6, y + b / 2, p["no"], 10, True, "m", rot=-90)
                    c.text(x + a / 2 + 3.6, y + b / 2, sz, 8, anchor="m", rot=-90)
            else:
                c.text(x + a / 2, y + b / 2, f"{p['no']}  {sz}", 8 if b > 3.9 else 7.5, True, "m", "mid", halo=False)
        rx = ox + SL / k
        for y, wd in s["rows"]:
            if wd >= 200:
                c.dim(rx, y1 - y / k, rx, y1 - (y + wd) / k, 5, k, 8.5)
        c.dim(ox, y1, ox + SL / k, y1, 5, k, 8.5, bold=True)
        c.dim(ox, oy, ox, y1, -2.2, k, 8.5, bold=True)
        if "декор" in lay["mat"]:
            c.arrow(ox + 118, oy - 2.4, ox + 150, oy - 2.4, 0.4, 2.6, both=True)
            c.text(ox + 116, oy - 1.4, "текстура — вдоль длины листа", 8.5, anchor="r")
        return c
