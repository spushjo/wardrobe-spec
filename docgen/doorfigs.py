"""Drawings for the assembly of a sliding door in the workshop.

Profiles are the maker's sections from params.json, places are those of build.leaf(). Only the two rollers and the hand
tools are symbols: the catalogue shows them without sizes, and the drawings say so.
"""
from canvas import BLACK, GREY, LIGHT, WHITE, Canvas, num, text_w

METAL, BOARD = "#a8a8a8", "#ececec"
FW, FH = 176, 119


class Place:
    """Millimetres of a view on to the paper: u to the right, v up."""

    def __init__(self, c, ox, oy, k, u0=0, v0=0, turn=False):
        self.c, self.ox, self.oy, self.k, self.u0, self.v0, self.turn = c, ox, oy, k, u0, v0, turn

    def p(self, u, v):
        a, b = (u - self.u0) / self.k, (v - self.v0) / self.k
        return (self.ox + a, self.oy - b)

    def poly(self, pts, *a, **k):
        self.c.poly([self.p(*q) for q in pts], *a, **k)

    def rect(self, u0, u1, v0, v1, *a, **k):
        self.poly([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], *a, **k)

    def dim(self, a, b, off, **k):
        return self.c.dim(*self.p(*a), *self.p(*b), off, self.k, **k)

    def section(self, loops, put, fill=METAL, w=0.22):
        """A profile cut across: outline, then its cavities in white. put maps a point of the section to (u, v)."""
        for i, loop in enumerate(loops):
            self.poly([put(*q) for q in loop], fill if i == 0 else WHITE, BLACK, w)

    def board(self, u0, u1, v0, v1, step=1.7, ang=45):
        self.c.hatch([self.p(u0, v0), self.p(u1, v0), self.p(u1, v1), self.p(u0, v1)], step, ang, 0.12, BLACK, BOARD, 0.25)

    def axis(self, a, b):
        self.c.line(*self.p(*a), *self.p(*b), 0.13, BLACK, (3, 0.7, 0.5, 0.7))


class DoorFigs:
    def __init__(self, S):
        self.S, self.P, self.M, self.L, self.sec = S, S["P"], S["M"], S["M"]["leaf"], S["P"]["_profiles"]
        self.rails = sorted((q for q in self.L["pieces"] if q["no"] in ("Д-03", "Д-04", "Д-05")), key=lambda q: q["box"][2][0])
        self.boards = sorted((q for q in self.L["pieces"] if q["no"] == "Д-01"), key=lambda q: q["box"][2][0])

    # ------------------------------------------------ parts of the drawings
    def frame(self, c, x, y, w, h, title, k=None, note=None):
        c.rect(x, y, w, h, WHITE, BLACK, 0.3)
        c.line(x, y + 5, x + w, y + 5, 0.18)
        c.text(x + 1.5, y + 3.6, title, 8, True, halo=False)
        c.text(x + w - 1.5, y + 3.6, note or f"{num(1 / k)}:1" if (k and k < 1) or note else f"1:{num(k)}", 7.5, anchor="r", halo=False)
        c.win = None
        return x, y + 5, x + w, y + h

    def rail_yz(self, o, q, dz=0.0):
        """Rail cut across: depth of the door to the right, height up."""
        (y0, _), (z0, _) = q["box"][1], q["box"][2]
        o.section(self.sec[q["sec"]], lambda a, b: (y0 + a, z0 + b + dz))

    def post_xy(self, o, left, dx=0.0, fill=METAL):
        """Vertical profile cut across, seen from above: width of the door to the right, front down on the paper."""
        W = self.P["door_w"]
        f = (lambda a, b: (self.P["prof_w"] - a - dx, -b)) if left else (lambda a, b: (W - self.P["prof_w"] + a + dx, -b))
        o.section(self.sec["vert"], f, fill)

    def screw(self, o, s, f, out=0.0, fill=WHITE):
        """Assembly screw along the width; f turns (along the axis, radius) into (u, v)."""
        P = self.P
        r, R, L, h = P["as_d"] / 2, P["as_head"] / 2, P["as_L"], P["as_d"]
        prof = [(-h, R), (0, R), (0, r)]
        t = 6.0
        while t < L - 3:
            prof += [(t, r), (t + 0.8, r * 0.78), (t + 1.6, r)]
            t += 2.0
        prof += [(L - 2, r * 0.8), (L, 0.5)]
        o.poly([f(a - out, b) for a, b in prof] + [f(a - out, -b) for a, b in reversed(prof)], fill, BLACK, 0.22)
        o.poly([f(-h - out, 2.2), f(-h - out + 3, 2.2), f(-h - out + 3, -2.2), f(-h - out, -2.2)], BLACK, None, 0)

    def flat(self, c, x, y, k, dz=None, posts=(0, 0), holes=False):
        """Door lying on the table, seen from its front side: lower end on the left, so its left side is the far one.

        dz: how far each layer is moved along the door; posts: how far the two vertical profiles are moved out."""
        P, W, H = self.P, self.P["door_w"], self.P["door_h"]
        X = lambda z: x + z / k
        Y = lambda u: y + u / k
        c.win = None
        for i, q in enumerate(self.boards):
            (a, b), (z0, z1) = q["box"][0], q["box"][2]
            d = dz[1 + 2 * i] if dz else 0
            c.rect(X(z0 + d), Y(a), (z1 - z0) / k, (b - a) / k, BOARD, BLACK, 0.3)
            for j in range(1, 7):                              # grain runs along the door
                yy = Y(a) + (b - a) / k * j / 7
                c.line(X(z0 + d) + 4, yy, X(z1 + d) - 4, yy, 0.1, GREY, (6, 1.6))
        for i, q in enumerate(self.rails):
            (a, b), (z0, z1) = q["box"][0], q["box"][2]
            d = dz[2 * i] if dz else 0
            c.rect(X(z0 + d), Y(a), max((z1 - z0) / k, 1.1), (b - a) / k, METAL, BLACK, 0.35)
        for (u0, u1), s, d in (((0, P["prof_w"]), -1, posts[0]), ((W - P["prof_w"], W), 1, posts[1])):
            if d is None:
                continue
            top, w = Y(u0) + s * d, (u1 - u0) / k
            c.rect(X(0), top, H / k, w, WHITE, BLACK, 0.45)
            g = top + w * (0.28 if s < 0 else 0.72)
            c.line(X(0), g, X(H), g, 0.18)
            if holes:
                e = top if s < 0 else top + w
                for h in self.L["holes"]:
                    if h["no"] == "Д-02":
                        c.poly([(X(h["z"]) - 0.8, e + s * 2.2), (X(h["z"]) + 0.8, e + s * 2.2), (X(h["z"]), e + s * 0.5)], BLACK, None, 0)
        return X, Y

    def ends(self, c, X, Y, y=None):
        """«низ» and «верх» at the ends of the lying door."""
        m = (Y(0) + Y(self.P["door_w"])) / 2 if y is None else y
        c.text(X(0) - 2.4, m, "низ", 8.5, True, "m", "mid", rot=-90)
        c.text(X(self.P["door_h"]) + 2.6, m, "верх", 8.5, True, "m", "mid", rot=-90)

    # ------------------------------------------------ Д1. sizes of the bought profiles
    def sizes(self):
        """Letters of the measuring table: name, value, what it is."""
        P = self.P
        return [("А", P["low_seat"], "рамка нижняя", "от нижнего края до дна паза, где стоит вставка"), ("Б", P["low_ch"], "рамка нижняя", "от нижнего края до оси канала под винт"),
                ("В", P["mid_lo"], "рамка средняя", "от нижнего края до упора нижней вставки"), ("Г", P["mid_ch"], "рамка средняя", "от нижнего края до оси канала"),
                ("Д", P["mid_up"], "рамка средняя", "от нижнего края до дна верхнего паза"), ("Е", P["top_seat"], "рамка верхняя", "от верхнего края до упора вставки"),
                ("Ж", P["top_ch"], "рамка верхняя", "от верхнего края до оси канала")]

    def sample(self):
        c = Canvas(FW, 112, "Проверка купленного профиля: семь размеров рамок и паз вертикального профиля")
        P, k, sec = self.P, 1 / 1.5, self.sec
        v = {a: b for a, b, _, _ in self.sizes()}
        # bottom rail
        x0, y0, x1, y1 = self.frame(c, 0.5, 0.5, 57, 111, "Д-04 · рамка нижняя", k)
        o = Place(c, x0 + 17, y1 - 8, k)
        o.board(7.25 - 5, 7.25 + 5, P["low_seat"], P["low_seat"] + 15)
        o.section(sec["low"], lambda a, b: (a, b))
        o.axis((-2, P["low_ch"]), (18, P["low_ch"]))
        o.dim((0, 0), (0, P["low_seat"]), -8, pre="А ")
        o.dim((14.5, 0), (14.5, P["low_ch"]), 8, pre="Б ")
        c.leader(*o.p(7.25, P["low_seat"] + 12), x0 + 34, y0 + 5, "вставка ЛДСП 10", 7.5)
        c.text(o.p(7.25, 0)[0], o.p(0, 14)[1], "место", 7.5, anchor="m")
        c.text(o.p(7.25, 0)[0], o.p(0, 14)[1] + 3.6, "ролика", 7.5, anchor="m")
        # middle rail
        x0, y0, x1, y1 = self.frame(c, 60, 0.5, 58, 64, "Д-05 · рамка средняя", k)
        o = Place(c, x0 + 23, y1 - 9, k)
        o.board(2.25, 12.25, P["mid_up"], P["mid_up"] + 13)
        o.board(2.25, 12.25, -5, P["mid_lo"] - P["leaf_play"])
        o.section(sec["mid"], lambda a, b: (a, b))
        o.axis((-2, P["mid_ch"]), (17, P["mid_ch"]))
        o.dim((0, 0), (0, P["mid_ch"]), -5, pre="Г ")
        o.dim((0, 0), (0, P["mid_up"]), -11.5, pre="Д ")
        o.dim((14.5, 0), (14.5, P["mid_lo"]), 6, pre="В ")
        c.lines(x0 + 1.5, y0 + 5, ["канал винта —", "под перемычкой"], 7.5)
        # top rail
        x0, y0, x1, y1 = self.frame(c, 60, 67, 58, 44.5, "Д-03 · рамка верхняя", k)
        o = Place(c, x0 + 23, y1 - 5, k)
        o.board(2.25, 12.25, -1.5, 21 - P["top_seat"] - P["leaf_play"])
        o.section(sec["top"], lambda a, b: (a, b))
        o.axis((-2, 21 - P["top_ch"]), (17, 21 - P["top_ch"]))
        o.dim((0, 21), (0, 21 - P["top_seat"]), -7, pre="Е ")
        o.dim((14.5, 21), (14.5, 21 - P["top_ch"]), 7, pre="Ж ")
        # vertical profile
        x0, y0, x1, y1 = self.frame(c, 120.5, 0.5, 55, 111, "Профиль вертикальный", k, note="правый, 1,5:1")
        o = Place(c, x0 + 9, y0 + 16, k)
        a, b = P["slot_y"]
        o.board(-5, P["wall_in"][0] - 1.2, -b, -a)
        o.section(sec["vert"], lambda u, w: (u, -w))
        o.axis((8, -P["dr_y"]), (29, -P["dr_y"]))
        o.dim((0, -34), (26, -34), 7)
        o.dim((26, 0), (26, -P["dr_y"]), 4.6)
        c.lines(x0 + 3, y1 - 25, ["Паз: вставка входит до внутренней", "стенки. Канавка справа — место", "шлегеля. Отверстия сверлят по её", f"середине, {num(P['dr_y'])} от задней стороны."], 7.5)
        c.text(x0 + 11, y0 + 13, "задняя сторона двери", 7.5)
        return c

    # ------------------------------------------------ Д2. bars
    def bars(self, E):
        """What is cut from which bar, for all doors."""
        P, parts = self.P, self.M["parts"]
        n = P["n_doors"]
        c = Canvas(FW, 62, "Раскрой хлыстов на все двери")
        rows = [("Д-02 и Д-06", ["Д-02", "Д-06"], E["by"]["bar:Д-02"]["bar"], f"{n} хлыста"), ("Д-05", ["Д-05"] * parts["Д-05"]["qty"], E["by"]["bar:Д-05"]["bar"], "1 хлыст"),
                ("Д-03", ["Д-03"] * n, E["by"]["bar:Д-03"]["bar"], "1 хлыст"), ("Д-04", ["Д-04"] * n, E["by"]["bar:Д-04"]["bar"], "1 хлыст")]
        k = 42.0
        for i, (name, nos, bar, count) in enumerate(rows):
            y = 7 + i * 14.5
            c.text(1, y + 2.6, name, 8.5, True)
            c.text(1, y + 6.6, count, 7.5)
            x = 25.0
            c.rect(x, y, bar / k, 5, WHITE, GREY, 0.18, (1.6, 1))
            at = 0
            for j, no in enumerate(nos):
                L = parts[no]["L"]
                c.rect(x + at / k, y, L / k, 5, METAL if len(set(nos)) == 1 or j == 0 else LIGHT, BLACK, 0.35)
                if len(nos) < 3:
                    c.text(x + (at + L / 2) / k, y + 2.5, no, 8, True, "m", "mid")
                if j == 0:
                    c.dim(x, y + 5, x + L / k, y + 5, 4, k, 7.5)
                at += L + P["kerf"]
            rest = bar - at
            c.text(x + (at + rest / 2) / k, y + 2.5, "остаток", 7.5, anchor="m", v="mid", halo=False)
            c.dim(x, y, x + bar / k, y, -1.8, k, 7.5) if i == 0 else c.text(x + bar / k + 1.5, y + 3.4, num(bar), 7.5)
        return c

    # ------------------------------------------------ drilling
    def drilling(self, wide=277):
        """Workshop drawing of both vertical profiles, seen on the шлегель groove."""
        P, H = self.P, self.P["door_h"]
        c = Canvas(wide, 126, "Присадка Д-02 и Д-06")
        k = 10.6
        x = 21.0
        hs = {no: [h for h in self.L["holes"] if h["no"] == no] for no in ("Д-02", "Д-06")}
        d = P["prof_d"] * 2.0 / 10                             # the profile is drawn wider than it is: 34 would be 3 mm on paper
        for no, y, up in (("Д-02", 20.0, False), ("Д-06", 41.0, True)):
            f = lambda v: y + d * 1.4 * (v / 34 if not up else 1 - v / 34)
            c.rect(x, y, H / k, d * 1.4, WHITE, BLACK, 0.45)
            for v in (3.4, 13.9):
                c.line(x, f(v), x + H / k, f(v), 0.18)
            for h in hs[no]:
                X = x + h["z"] / k
                c.circle(X, f(P["dr_y"]), 1.25, WHITE, BLACK, 0.3)
                c.circle(X, f(P["dr_y"]), 0.55, BLACK, None, 0)
            c.text(x - 13, y + d * 0.7, no, 11, True, "m", "mid")
            c.text(x + H / k / 2 - 10, f(24), f"{'левый' if no == 'Д-02' else 'правый'} · ручка на этой стороне", 8, anchor="m", v="mid")
        c.ordinate([(x + h["z"] / k, 20.0) for h in hs["Д-02"]], x, True, 11, k, 8, sign=-1)
        c.text(x - 2.4, 35.5, "низ", 8.5, True, "m", "mid", rot=-90)
        c.text(x + H / k + 2.6, 35.5, "верх", 8.5, True, "m", "mid", rot=-90)
        c.dim(x, 41.0 + d * 1.4, x + H / k, 41.0 + d * 1.4, 5, k, 8)
        # the stepped hole, twice: seen along the profile and across it
        k2 = 1 / 1.5
        o = Place(c, 78, 73, k2)
        c.text(62, 66.5, "Отверстие в разрезе, 1,5:1 (правый профиль, вид сверху)", 8.5, True)
        self.post_drill(c, o)
        c.lines(155, 74, ["Все размеры — от нижнего торца, не цепочкой. По ширине —", f"середина канавки под шлегель, {num(P['dr_y'])} от задней стороны.", "",
                         f"1. Ø{num(P['dr_in'])} насквозь через обе стенки: наружную и внутреннюю.",
                         f"2. Ø{num(P['dr_out'])} только в наружной стенке, с упором {num(P['leaf_stop'])} от торца сверла.",
                         "", "Левый и правый профиль — зеркальные. Одинаково просверленная", "пара — брак: повёрнутый профиль встанет двумя отверстиями вверх."], 9, lead=1.3)
        return c

    def post_drill(self, c, o):
        P = self.P
        o.section(self.sec["vert"], lambda u, w: (u, -w))
        y, (a0, a1), (b0, b1) = P["dr_y"], P["wall_in"], P["wall_out"]
        for u0, u1, r in ((a0 - 0.1, a1 + 0.1, P["dr_in"] / 2), (b0 - 0.1, b1 + 0.2, P["dr_out"] / 2)):
            o.rect(u0, u1, -y - r, -y + r, WHITE, None, 0)
            for s in (-1, 1):
                c.line(*o.p(u0, -y + s * r), *o.p(u1, -y + s * r), 0.35)
        o.axis((-3, -y), (33, -y))
        o.dim((a0, -y + P["dr_in"] / 2), (a0, -y - P["dr_in"] / 2), -11, pre="Ø")
        o.dim((b1, -y + P["dr_out"] / 2), (b1, -y - P["dr_out"] / 2), 9, pre="Ø")
        c.leader(*o.p(a0 + 0.5, -14.3), o.p(-3, 0)[0] - 2, o.p(0, -19)[1], ["внутренняя", "стенка"], 7.5, anchor="r")
        c.leader(*o.p(25.6, -13.2), o.p(30, 0)[0], o.p(0, -21)[1], ["канавка", "под шлегель"], 7.5)

    def pair(self):
        """Д3: the two profiles on the bench, and how a pair is compared."""
        P, H = self.P, self.P["door_h"]
        c = Canvas(FW, 108, "Сверление Д-02 и Д-06: разметка, ступенчатое отверстие, проверка пары")
        x0, y0, x1, y1 = self.frame(c, 0.5, 0.5, 175, 49, "А · разметка от нижнего торца, вид на канавку под шлегель", note="длина 1:16,5")
        k, x = 16.5, x0 + 14
        hs = [h for h in self.L["holes"] if h["no"] == "Д-02"]
        for no, y, up in (("Д-02", y0 + 19, False), ("Д-06", y0 + 30, True)):
            f = lambda v, y=y, up=up: y + 7.2 * (v / 34 if not up else 1 - v / 34)
            c.rect(x, y, H / k, 7.2, WHITE, BLACK, 0.45)
            for v in (3.4, 13.9):
                c.line(x, f(v), x + H / k, f(v), 0.18)
            for h in hs:
                c.circle(x + h["z"] / k, f(P["dr_y"]), 1.05, WHITE, BLACK, 0.28)
                c.circle(x + h["z"] / k, f(P["dr_y"]), 0.45, BLACK, None, 0)
            c.text(x - 7, y + 3.6, no, 9.5, True, "m", "mid")
            c.text(x + H / k * 0.5, f(24), "левый" if no == "Д-02" else "правый", 7.5, anchor="m", v="mid")
        c.ordinate([(x + h["z"] / k, y0 + 19) for h in hs], x, True, y0 + 13, k, 8, sign=-1)
        c.text(x - 1.9, y0 + 28, "низ", 7.5, True, "m", "mid", rot=-90)
        c.text(x + H / k + 2.4, y0 + 28, "верх", 7.5, True, "m", "mid", rot=-90)
        c.lines(x, y1 - 3.0, ["отверстия смотрят на вас; ручки — в разные стороны"], 7.5)
        x0, y0, x1, y1 = self.frame(c, 0.5, 52, 98, 55.5, "Б · отверстие в разрезе (правый профиль)", k=1 / 1.3)
        o = Place(c, x0 + 40, y0 + 4, 1 / 1.3)
        self.post_drill(c, o)
        x0, y0, x1, y1 = self.frame(c, 101, 52, 74.5, 55.5, "В · проверка пары", note="схема")
        for i, (good, t) in enumerate(((True, "верно: отверстия сошлись"), (False, "брак: просверлены одинаково"))):
            y = y0 + 9 + i * 22
            for j in (0, 1):
                yy = y + j * 5.4
                c.rect(x0 + 6, yy, 62, 5, LIGHT if j else WHITE, BLACK, 0.35)
                for u in (2.0, 7.0, 25.0, 43.0, 60.0):
                    v = 62 - u if (j and not good) else u
                    c.line(x0 + 6 + v, yy + (2.5 if j == 0 else 0), x0 + 6 + v, yy + (5 if j == 0 else 2.5), 0.7)
            c.text(x0 + 6, y + 14.3, t, 8, True)
            c.text(x0 + 6, y - 1, "нижние торцы здесь", 7.5) if i == 0 else None
        return c

    # ------------------------------------------------ Д4. boards and rails
    def stack(self):
        P = self.P
        c = Canvas(FW, FH, "Полотно: три вставки и четыре рамки, порядок сборки")
        n = len(self.rails)
        gap = 75
        dz = [i * gap for i in range(2 * n - 1)]
        k = 19.4
        x0, y0, x1, y1 = self.frame(c, 0.5, 0.5, 175, 53, "А · вид на лежащую дверь спереди: задняя сторона — вниз, на столе", k)
        X, Y = self.flat(c, x0 + 11, y0 + 4, k, dz, (None, None))
        for i, q in enumerate(self.rails):
            z = (q["box"][2][0] + q["box"][2][1]) / 2 + dz[2 * i]
            c.text(X(z), Y(P["door_w"]) + 4.6, q["no"], 8.5, True, "m")
        mid = (Y(0) + Y(P["door_w"])) / 2
        for i, q in enumerate(self.boards):
            z = sum(q["box"][2]) / 2 + dz[1 + 2 * i]
            c.text(X(z), mid, "Д-01", 10, True, "m", "mid")
        for i in range(n):
            a = X(self.rails[i]["box"][2][1] + dz[2 * i]) + 0.7
            c.block_arrow(a + 7, mid + 9, a, mid + 9, 1.7)
        c.text(x0 + 5, mid, "низ", 8.5, True, "m", "mid", rot=-90)
        c.text(X(P["door_h"] + dz[-1]) + 5, mid, "верх", 8.5, True, "m", "mid", rot=-90)
        # three joints
        w = 56.5
        for i, (t, q, z0, z1) in enumerate((("Б · нижняя рамка", self.rails[0], 26, 72), ("В · средняя рамка", self.rails[1], None, None), ("Г · верхняя рамка", self.rails[-1], None, None))):
            x0, y0, x1, y1 = self.frame(c, 0.5 + i * (w + 2.75), 56.5, w, 62, t, 1)
            zm = sum(q["box"][2]) / 2
            if i == 0:
                zm = 45
            o = Place(c, x0 + 13, (y0 + y1) / 2, 1, 0, zm)
            c.win = (x0, y0, x1, y1)
            for b in self.boards:
                (a0, a1), (b0, b1) = b["box"][1], b["box"][2]
                o.board(a0, a1, max(b0, zm - 40), min(b1, zm + 40)) if b1 > zm - 40 and b0 < zm + 40 else None
            self.rail_yz(o, q)
            c.win = None
            if i == 0:
                b0 = self.boards[0]["box"][2][0]
                c.leader(*o.p(8.3, b0 + 0.3), x0 + 33, y0 + 24, ["вставка стоит", "на рамке"], 7.5)
                c.leader(*o.p(8.3, P["dr_bot"]), x0 + 33, y0 + 38, ["канал винта"], 7.5)
            elif i == 1:
                lo, up = self.boards[0]["box"][2][1], self.boards[1]["box"][2][0]
                c.leader(*o.p(8.3, up + 0.3), x0 + 33, y0 + 14, ["верхняя стоит"], 7.5)
                c.leader(*o.p(8.3, self.L["mids"][0]), x0 + 33, y0 + 27, ["канал винта —", "снизу"], 7.5)
                c.leader(*o.p(8.3, (lo + self.L["tops"][0]) / 2), x0 + 33, y0 + 41, ["запас над нижней", f"{num(self.L['tops'][0] - lo)}"], 7.5)
            else:
                hi = self.boards[-1]["box"][2][1]
                c.leader(*o.p(8.3, P["door_h"] - P["dr_top"]), x0 + 33, y0 + 16, ["канал винта"], 7.5)
                c.leader(*o.p(8.3, (hi + self.L["tops"][-1]) / 2), x0 + 33, y0 + 33, ["запас над верхней", f"{num(self.L['tops'][-1] - hi)}"], 7.5)
        return c

    # ------------------------------------------------ Д5. vertical profiles
    def posts(self):
        P, W = self.P, self.P["door_w"]
        c = Canvas(FW, FH, "Установка вертикальных профилей на кромки вставок")
        x0, y0, x1, y1 = self.frame(c, 0.5, 0.5, 175, 65, "А · вид на лежащую дверь спереди: ручки — вверх, к вам", 20)
        X, Y = self.flat(c, x0 + 26, y0 + 13, 20, None, (4, 4), holes=True)
        self.ends(c, X, Y)
        for z in (780, 1410, 2030):
            c.block_arrow(X(z), Y(0) - 10.6, X(z), Y(0) - 6.8, 1.9)
            c.block_arrow(X(z), Y(W) + 10.6, X(z), Y(W) + 6.8, 1.9)
        c.text(x0 + 2, Y(0) - 3.2, "Д-02, левый", 8.5, True)
        c.text(x0 + 2, Y(W) + 3.6, "Д-06, правый", 8.5, True)
        c.text(X(70), Y(0) - 7.6, "два отверстия — у низа", 7.5)
        # horizontal section, both sides
        k = 1
        for i, left in enumerate((True, False)):
            x0, y0, x1, y1 = self.frame(c, 0.5 + i * 88.75, 68, 86.25, 50.5, ("Б · левая сторона" if left else "В · правая сторона") + ", вид сверху", k)
            u0 = -3 if left else W + 3
            o = Place(c, x0 + 7 if left else x1 - 7, y0 + 5, k, u0, 0)
            c.win = (x0, y0, x1, y1)
            fx = (W - P["fill_w"]) / 2
            f0, f1 = P["fill_y"], P["fill_y"] + P["t_door"]
            self.post_xy(o, left)
            o.board(fx if left else W - 60, 60 if left else W - fx, -f1, -f0)
            c.win = None
            rail = P["prof_w"] if left else W - P["prof_w"]
            c.line(*o.p(rail, 2), *o.p(rail, -38), 0.3, BLACK, (2, 1))
            a, b = (0, rail) if left else (rail, W)
            o.dim((a, -34), (b, -34), 4.5)
            wall = (P["prof_w"] - P["wall_in"][0]) if left else W - P["prof_w"] + P["wall_in"][0]
            if left:
                o.dim((wall, -f1), (fx, -f1), 5.2, side=1)
                c.leader(*o.p(38, -8), x0 + 52, y0 + 23, ["вставка Д-01"], 7.5)
                c.lines(x0 + 45, y0 + 30, ["штрихи — торец", "рамки: прижат", "к профилю"], 7.5)
            else:
                c.lines(x0 + 4, y0 + 30, [f"зазор {num(abs(fx - (P['prof_w'] - P['wall_in'][0])))} — от вставки", "до внутренней стенки,", "с каждой стороны"], 7.5)
        return c

    # ------------------------------------------------ Д6. screws and diagonals
    def tighten(self):
        P, W, H = self.P, self.P["door_w"], self.P["door_h"]
        c = Canvas(FW, FH, "Сборочные винты и диагонали")
        x0, y0, x1, y1 = self.frame(c, 0.5, 0.5, 175, 65, "А · порядок и диагонали, вид спереди", 20)
        X, Y = self.flat(c, x0 + 26, y0 + 11, 20, None, (0, 0), holes=True)
        self.ends(c, X, Y)
        c.text(x0 + 2, Y(0) - 1.5, "Д-02, левый", 8.5, True)
        c.text(x0 + 2, Y(W) + 4, "Д-06, правый", 8.5, True)
        for a, b in (((0, 0), (H, W)), ((0, W), (H, 0))):
            c.line(X(a[0]), Y(a[1]), X(b[0]), Y(b[1]), 0.22, BLACK, (4, 1.2))
        far = (H * H + W * W) ** 0.5
        c.text(X(H * 0.25), Y(W * 0.25), "диаг. 1", 9, True, "m", "mid")
        c.text(X(H * 0.25), Y(W * 0.75), "диаг. 2", 9, True, "m", "mid")
        c.text(X(H * 0.5), Y(W * 0.5), f"по {num(far, 0)}", 8.5, True, "m", "mid")
        order = {"Д-04": 1, "Д-05": 2, "Д-03": 3}
        for s in self.L["screws"]:
            t = str(order[s["to"]])
            left = s["no"] == "Д-02"
            c.flag(X(min(max(s["p"][2], 70), H - 70)), Y(0) - 5.2 if left else Y(W) + 5.2, t, 2.2, 7.5)
        c.text(X(1210), Y(W) + 12.6, "1, 2 — затянуть; 3 — оставить слабо до установки верхних роликов", 7.5, anchor="m")
        k = 1
        x0, y0, x1, y1 = self.frame(c, 0.5, 68, 104, 50.5, "Б · винт в разрезе, вид сверху", k)
        s = next(s for s in self.L["screws"] if s["no"] == "Д-06" and s["to"] == "Д-05")
        o = Place(c, x1 - 36, y0 + 6, k, W, 0)
        c.win = (x0, y0, x1, y1)
        self.post_xy(o, False)
        y, (a0, a1), (b0, b1) = P["dr_y"], P["wall_in"], P["wall_out"]
        base = W - P["prof_w"]
        for u0, u1, r in ((a0 - 0.1, a1 + 0.1, P["dr_in"] / 2), (b0 - 0.1, b1 + 0.2, P["dr_out"] / 2)):
            o.rect(base + u0, base + u1, -y - r, -y + r, WHITE, None, 0)
        q = self.rails[1]["box"][1]
        o.rect(base - 60, base, -q[1], -q[0], METAL, BLACK, 0.3)
        o.rect(base - 60, base, -y - 2.5, -y + 2.5, WHITE, BLACK, 0.18)
        self.screw(o, s, lambda t, r: (s["p"][0] - t, -y + r))
        c.win = None
        tip = s["p"][0] - P["as_L"]
        o.dim((tip, -y - 3), (base, -y - 3), 9.5)
        c.line(*o.p(W + 2, -y), *o.p(W + 26, -y), 0.9)
        c.line(*o.p(W + 26, -y), *o.p(W + 26, -y - 12), 0.9)
        c.text(o.p(W + 14, 0)[0], o.p(0, -y)[1] - 2, f"ключ {num(P['as_key'])}", 8, True, "m")
        c.leader(*o.p(s["p"][0] + 3, -y), o.p(W + 3, 0)[0], y1 - 11, ["головка — на", "внутренней стенке"], 7.5)
        c.text(x0 + 3, y1 - 3, "рамка Д-05", 8, True)
        x0, y0, x1, y1 = self.frame(c, 107.5, 68, 68, 50.5, "В · сколько и откуда", note="на дверь")
        rows = [("1", "нижняя рамка: 2 винта", "из комплекта роликов"), ("2", "средние рамки: 4 винта", f"отдельные, {num(P['as_d'])}×{num(P['as_L'])}"), ("3", "верхняя рамка: 2 винта", "из комплекта роликов")]
        for i, (a, t, u) in enumerate(rows):
            yy = y0 + 8 + i * 13.5
            c.flag(x0 + 6, yy, a, 2.6, 8.5)
            c.text(x0 + 12, yy + 0.4, t, 8.5, True)
            c.text(x0 + 12, yy + 4.6, u, 8)
        return c

    # ------------------------------------------------ Д7. lower roller
    WHEEL, WHEEL_Z = 13, -1                                    # a symbol, standing in the bottom track: the maker gives no size of the wheel

    def low_view(self, c, o, left, key=True):
        """Corner at Д-06 cut lengthwise, from the front. u is measured from the outer edge of the profile towards the middle of the door, drawn to the left."""
        P, U, rail = self.P, lambda u: -u, self.rails[0]["box"][2]
        o.rect(U(P["prof_w"]), 0, 0, 52, WHITE, BLACK, 0.4)
        self.walls(o, 0, 52, (P["dr_low"], P["dr_bot"]))
        o.rect(U(left), U(P["prof_w"]), rail[0], rail[1], WHITE, BLACK, 0.35)
        seat = rail[0] + P["low_seat"]
        o.board(U(left), U((P["door_w"] - P["fill_w"]) / 2), seat, 52)
        o.rect(U(left), U(P["prof_w"]), rail[0] + 43.2, seat, METAL, BLACK, 0.2)
        o.rect(U(left), U(P["prof_w"]), P["dr_bot"] - 2.5, P["dr_bot"] + 2.5, WHITE, BLACK, 0.18, (1.6, 1))
        L, _, h = P["roll_body"]
        a, r, i0 = P["prof_w"] + 1, self.WHEEL, P["prof_w"] - P["wall_in"][1]
        o.poly([(U(a), 1), (U(a + L), 1), (U(a + L - 4), h - 2), (U(a), h - 2)], LIGHT, BLACK, 0.4)
        cx, cz = a + L - 14, self.WHEEL_Z
        for q, f, w in ((r, WHITE, 0.45), (r - 2.6, None, 0.18), (2, BLACK, 0)):
            c.circle(*o.p(U(cx), cz), q / o.k, f, BLACK if w else None, w)
        pts = [(U(a + 6 + i * 5), h - 2 + 7.5 * (1 - ((i - 4.5) / 4.5) ** 2)) for i in range(10)]
        for p, q in zip(pts, pts[1:]):
            c.line(*o.p(*p), *o.p(*q), 0.7)
        z = P["dr_low"]
        o.rect(U(a + 16), U(i0), z - 2.5, z + 2.5, WHITE, BLACK, 0.25)
        o.rect(U(i0), U(i0 - 5), z - 4.2, z + 4.2, WHITE, BLACK, 0.25)
        if key:
            c.line(*o.p(U(i0 - 3), z), *o.p(9, z), 0.9)
            c.line(*o.p(9, z), *o.p(9, z + 14), 0.9)
            c.text(*o.p(9.5, z + 16), f"ключ {num(P['adj_key'])}", 8, True, "m")
        return a, cx, cz, h

    def walls(self, o, z0, z1, holes):
        """Inner and outer wall of the right profile, cut lengthwise, with the stepped holes."""
        P = self.P
        for (a, b), r in ((P["wall_in"], P["dr_in"] / 2), (P["wall_out"], P["dr_out"] / 2)):
            u0, u1 = a - P["prof_w"], b - P["prof_w"]
            o.rect(u0, u1, z0, z1, METAL, BLACK, 0.18)
            for z in holes:
                o.rect(u0, u1, z - r, z + r, WHITE, BLACK, 0.18)

    def low_roller(self):
        P, U = self.P, lambda u: -u
        c = Canvas(FW, 96, "Нижний ролик в нижней рамке")
        x0, y0, x1, y1 = self.frame(c, 0.5, 0.5, 112, 95, "А · угол у Д-06, продольный разрез, вид спереди", note="1:1, ролик — условно")
        o = Place(c, x1 - 19, y1 - 20, 1, 0, 0)
        c.win = (x0, y0, x1, y1)
        a, cx, cz, h = self.low_view(c, o, 120)
        c.win = None
        c.block_arrow(*o.p(U(a + 26), -12), *o.p(U(a + 26), -2), 2.6)
        o.dim((0, 0), (0, P["dr_low"]), 15, side=1)
        c.leader(*o.p(U(a + 22), h + 4.8), *o.p(U(78), 56), ["пружина — вверх, в рамку"], 7.5)
        c.leader(*o.p(U(cx - 7), cz - 8), *o.p(U(46), -14), ["колесо — к середине двери"], 7.5)
        for u, v, q in ((13, 56, "Д-06"), (44, 48, "Д-01"), (84, 33, "Д-04")):
            c.text(*o.p(U(u), v), q, 8.5, True, "m", "mid")
        x0, y0, x1, y1 = self.frame(c, 115, 0.5, 60.5, 95, "Б · рамка с роликом, разрез", 1, note="1:1")
        o = Place(c, x0 + 12, y1 - 21, 1)
        c.win = (x0, y0, x1, y1)
        b = self.boards[0]["box"]
        o.board(b[1][0], b[1][1], b[2][0], b[2][0] + 14)
        self.rail_yz(o, self.rails[0])
        w, m, r = P["roll_body"][1], self.L["rail_y"], self.WHEEL
        o.rect(m - w / 2, m + w / 2, 1, h - 2, LIGHT, BLACK, 0.35)
        o.rect(m - 2.5, m + 2.5, cz - r, cz + r, WHITE, BLACK, 0.4)
        c.win = None
        c.lines(x0 + 32, y0 + 22, ["ролик входит", "снизу и должен", "пружинить"], 7.5)
        c.lines(x0 + 32, y1 - 40, ["оба колеса —", "на одной линии,", "посередине рамки"], 7.5)
        return c

    # ------------------------------------------------ Д8. upper roller
    def top_view(self, c, o, left, up=0.0, out=0.0):
        """Corner at Д-06 cut lengthwise, from the front; up: how far the roller is lifted out, out: how far the screw is turned back."""
        P, H, U = self.P, self.P["door_h"], lambda u: -u
        z, i0, i1 = H - P["dr_top"], P["prof_w"] - P["wall_in"][1], P["prof_w"] - P["wall_in"][0]
        o.rect(U(P["prof_w"]), 0, H - 60, H, WHITE, BLACK, 0.4)
        self.walls(o, H - 60, H, (z,))
        rail, bd = self.rails[-1]["box"][2], self.boards[-1]["box"][2]
        o.board(U(left), U((P["door_w"] - P["fill_w"]) / 2), H - 60, bd[1])
        o.rect(U(left), U(P["prof_w"]), rail[0], rail[1], METAL, BLACK, 0.3)
        o.rect(U(left), U(P["prof_w"]), z - 2.5, z + 2.5, WHITE, BLACK, 0.18, (1.6, 1))
        s = next(s for s in self.L["screws"] if s["no"] == "Д-06" and s["to"] == "Д-03")
        self.screw(o, s, lambda t, r: (U(P["door_w"] - s["p"][0] + t), z + r), out=out)
        g, y = i0 - 1.4, (4 if up else 0) + up                 # plane of the fork, between the head and the inner wall
        o.rect(U(g + 1.2), U(g), z - 5 + up, H + y, BLACK, None, 0)
        o.rect(U(i1 + 2), U(4), H + y, H + y + 2, BLACK, None, 0)
        for u in (i1 - 1.5, 7.5):
            o.rect(U(u + 5.5), U(u - 5.5), H + y + 3.5, H + y + 9.5, WHITE, BLACK, 0.4)
        return z, g

    def top_roller(self):
        P, H, U = self.P, self.P["door_h"], lambda u: -u
        c = Canvas(FW, 92, "Верхний ролик в торце вертикального профиля")
        x0, y0, x1, y1 = self.frame(c, 0.5, 0.5, 112, 91, "А · угол у Д-06, продольный разрез, вид спереди", note="1:1, ролик — условно")
        o = Place(c, x1 - 24, y0 + 36, 1, 0, H)
        c.win = (x0, y0, x1, y1)
        z, g = self.top_view(c, o, 120, 13, 2)
        c.win = None
        c.block_arrow(*o.p(U(g + 10), H + 14), *o.p(U(g + 10), H + 3.5), 2.4)
        c.line(*o.p(-0.5, z), *o.p(13, z), 0.9)
        c.line(*o.p(13, z), *o.p(13, z - 14), 0.9)
        c.text(*o.p(12, z - 19), f"ключ {num(P['as_key'])}", 8, True, "m")
        o.dim((0, z), (0, H), 19, side=-1)
        c.flag(*o.p(7, z - 8), "1", 2.4, 8)
        c.flag(*o.p(U(g + 18), H + 9), "2", 2.4, 8)
        c.lines(x0 + 4, y0 + 7, ["1 — ослабьте винт", "2 — вилку вниз, под головку", "3 — затяните винт"], 8)
        for u, v, q in ((13, H - 45, "Д-06"), (60, H - 41, "Д-01"), (76, H - 15.8, "Д-03")):
            c.text(*o.p(U(u), v), q, 8.5, True, "m", "mid")
        x0, y0, x1, y1 = self.frame(c, 115, 0.5, 60.5, 91, "Б · вилка на винте", note="схема")
        cx, cy = x0 + 22, y0 + 40
        c.rect(cx - 13, cy - 16, 26, 42, WHITE, BLACK, 0.4)
        c.circle(cx, cy, 8.4, WHITE, BLACK, 0.35)
        for s_ in (-1, 1):
            c.rect(cx + (4.4 if s_ > 0 else -8.8), cy - 22, 4.4, 30, METAL, BLACK, 0.35)
        c.rect(cx - 8.8, cy - 25, 17.6, 5, METAL, BLACK, 0.35)
        c.circle(cx, cy, 3.4, WHITE, BLACK, 0.45)
        c.leader(cx + 6.6, cy + 5, x0 + 36, cy + 6, ["вилка по обе", "стороны винта"], 7.5)
        c.leader(cx, cy, x0 + 36, cy - 12, ["винт"], 7.5)
        c.lines(x0 + 3, y1 - 13, ["затяните — и потяните ролик вверх:", "не выходит — вилка на винте"], 7.5)
        return c

    # ------------------------------------------------ on site, before the doors are hung
    def inspect(self):
        P, W, H = self.P, self.P["door_w"], self.P["door_h"]
        c = Canvas(FW, FH, "Готовая дверь: что проверить до навески")
        x0, y0, x1, y1 = self.frame(c, 0.5, 0.5, 175, 65, "А · дверь лежит задней стороной вниз, вид спереди", 20)
        X, Y = self.flat(c, x0 + 26, y0 + 11, 20, None, (0, 0), holes=True)
        self.ends(c, X, Y)
        for a, b in (((0, 0), (H, W)), ((0, W), (H, 0))):
            c.line(X(a[0]), Y(a[1]), X(b[0]), Y(b[1]), 0.22, BLACK, (4, 1.2))
        c.text(X(H * 0.25), Y(W * 0.25), "Д1", 9, True, "m", "mid")
        c.text(X(H * 0.25), Y(W * 0.75), "Д2", 9, True, "m", "mid")
        c.text(X(H * 0.5), Y(W * 0.5), f"по {num((H * H + W * W) ** 0.5, 0)}", 8.5, True, "m", "mid")
        for s in self.L["screws"]:
            c.flag(X(min(max(s["p"][2], 70), H - 70)), Y(0) - 5.2 if s["no"] == "Д-02" else Y(W) + 5.2, "1", 2.2, 7.5)
        c.text(X(1210), Y(W) + 12.6, f"1 — восемь сборочных винтов, ключ {num(P['as_key'])}. Самое нижнее отверстие — регулировочный винт, ключ {num(P['adj_key'])}", 7.5, anchor="m")
        for i, (t, low) in enumerate((("Б · верхний ролик не вынимается", False), ("В · нижний ролик пружинит", True))):
            x0, y0, x1, y1 = self.frame(c, 0.5 + i * 88.75, 68, 86.25, 50.5, t, note="ролик условно")
            c.win = (x0, y0, x1, y1)
            if low:
                o = Place(c, x1 - 16, y1 - 13, 1.35, 0, 0)
                self.low_view(c, o, 160)
                u, v0, v1 = 73, -9, 3
            else:
                o = Place(c, x1 - 16, y0 + 18, 1.35, 0, H)
                z, _ = self.top_view(c, o, 160)
                c.line(*o.p(-0.5, z), *o.p(12, z), 0.9)
                c.line(*o.p(12, z), *o.p(12, z - 14), 0.9)
                c.text(*o.p(10, z - 20), f"ключ {num(P['as_key'])}", 8, True, "m")
                u, v0, v1 = 34, H + 3, H + 15
            c.win = None
            c.block_arrow(*o.p(-u, v0 - (8 if low else 0)), *o.p(-u, v1 - (4 if low else 0)), 2.2)
        return c

    # ------------------------------------------------ Д9. finished door
    def finished(self):
        P, W, H = self.P, self.P["door_w"], self.P["door_h"]
        c = Canvas(FW, 74, "Готовая дверь: что измерить")
        k = 17.2
        X, Y = self.flat(c, 17, 13, k, None, (0, 0), holes=False)
        self.ends(c, X, Y)
        for z, t in ((40, "Ш1"), (H / 2, "Ш2"), (H - 40, "Ш3")):
            c.line(X(z), Y(0), X(z), Y(W), 0.3)
            c.head(X(z), Y(0), 1.5708, 2)
            c.head(X(z), Y(W), -1.5708, 2)
            c.text(X(z) + (4 if z < H - 100 else -4), Y(W / 2) + (0 if z != H / 2 else 0), t, 9, True, "m", "mid")
        c.dim(X(0), Y(0), X(H), Y(0), -6, k, 8, pre="В1 ")
        c.dim(X(0), Y(W), X(H), Y(W), 6, k, 8, pre="В2 ")
        c.dim(X(H), Y(0), X(H), Y(W), 8, k, 8)
        for a, b in (((0, 0), (H, W)), ((0, W), (H, 0))):
            c.line(X(a[0]), Y(a[1]), X(b[0]), Y(b[1]), 0.18, BLACK, (4, 1.2))
        c.text(X(H * 0.25), Y(W * 0.25), "диаг. 1", 9, True, "m", "mid")
        c.text(X(H * 0.25), Y(W * 0.75), "диаг. 2", 9, True, "m", "mid")
        c.text(17, 70, "В1 — по левому профилю Д-02, В2 — по правому Д-06. Диагонали — между наружными углами профилей.", 8)
        return c
