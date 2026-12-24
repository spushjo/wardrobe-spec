"""Drawings of the assembly steps. Every position and size is read from the model."""
from canvas import BLACK, GREY, LIGHT, WHITE, Canvas, num, text_w
from scene import Axo, Flat, bracket_solids, check, walls
from stepfig import DW, DX, FH, FW, Step

BACK = ["З-01", "З-02", "З-03", "З-04"]


class Figs:
    def __init__(self, S):
        self.S, self.P, self.M, self.by = S, S["P"], S["M"], S["byid"]
        self.pos = {i: self.by[i]["box"][0] for i in ("Б-01", "С-01", "С-02", "С-03", "Б-02")}
        self.host_l = {1: "Б-01", 2: "С-01", 3: "С-02", 4: "С-03"}
        self.host_r = {1: "С-01", 2: "С-02", 3: "С-03", 4: "Б-02"}
        self.yf = self.M["yf"]

    # ------------------------------------------------ helpers
    def br_of(self, ids, kinds=None):
        """Numbers of the brackets whose hosts are all in ids (building counts as present)."""
        out = []
        for k, b in enumerate(self.M["brackets"]):
            hosts = [h for h in (b["host1"], b["host2"]) if h in self.by]
            if all(h in ids for h in hosts) and (kinds is None or b["kind"] in kinds):
                out.append(k)
        return out

    def start(self, title, done, new, fixed=(), ghost=(), new_br=None, extra=(), extra_old=(), extra_new=(), **k):
        """fixed: verticals already screwed to the building (their brackets are drawn grey)."""
        inside = self.br_of(done, ("shelf", "foot"))
        build_br = [k_ for k_, b in enumerate(self.M["brackets"]) if b["kind"] in ("floor", "ceiling", "rear") and b["host1"] in fixed]
        nb = new_br if new_br is not None else [k_ for k_ in self.br_of(done + new, ("shelf", "foot")) if k_ not in inside]
        f = Step(self.S, title, done, new, nb, inside + build_br, extra_old, list(extra_new) + list(extra), ghost, **k)
        f._state = done + new
        f.nb = nb
        return f

    def group(self, uid):
        """A shelf with the ribs that the workshop has screwed to it."""
        return [uid] + [i["id"] for i in self.M["inst"] if i["place"] == "strip:" + uid]

    def shelf_id(self, s, k):
        return f"{self.M['shelves'][s][k - 1][0]}/{s}.{k}"

    def z(self, s, k):
        return self.M["shelves"][s][k - 1][1]

    def slide(self, f, s, z):
        x = self.M["sec_x"][s] + (0.50 if s < 3 else 0.64) * self.M["sec_L"][s]
        f.a.move((x, self.P["D"] + 720, z), (x, self.P["D"] + 90, z))

    # ------------------------------------------------ 1. marking
    def marking(self):
        P, M = self.P, self.M
        c = Canvas(FW, 90, "Разметка на стене: вертикали стоек, нуль и базовая горизонталь")
        o = Flat(c, self.S, "front", 32, 8, 84, 0, 0)
        L, R = o.p(0, 0), o.p(P["W"], P["H"])
        c.rect(L[0], R[1], R[0] - L[0], L[1] - R[1], None, GREY, 0.18)
        c.hatch([(L[0] - 6, R[1] - 2.5), (L[0], R[1] - 2.5), (L[0], L[1] + 2.5), (L[0] - 6, L[1] + 2.5)], 1.8, stroke=GREY, w=0.1, outline=0.18)
        c.hatch([(L[0], L[1]), (R[0] + 5, L[1]), (R[0] + 5, L[1] + 2.5), (L[0], L[1] + 2.5)], 1.8, stroke=GREY, w=0.1, outline=0.18)
        c.hatch([(L[0], R[1] - 2.5), (R[0] + 5, R[1] - 2.5), (R[0] + 5, R[1]), (L[0], R[1])], 1.8, stroke=GREY, w=0.1, outline=0.18)
        zb = P["pad"] + P["an_h"][1]
        a, b = o.p(0, zb), o.p(P["W"] + 90, zb)
        c.line(*a, *b, 0.5, BLACK, (6, 1.2, 1, 1.2))
        c.text(o.p(1700, 0)[0], b[1] - 1.4, "базовая горизонталь (лазер)", 8.5, True, "m")
        o.dim((P["W"] + 60, 0), (P["W"] + 60, zb), 6.5, pt=9, bold=True)
        c.lines(112, 77, ["1144 и все другие высоты —".replace("1144", num(zb)), "от самой высокой точки пола"], 8)
        for uid in ("С-01", "С-02", "С-03", "Б-02"):
            x = self.pos[uid][0]
            u = o.p(x, 0)[0]
            c.line(u, L[1], u, R[1], 0.5)
            for zz in (2230, 760):
                q = o.p(x + 45, zz)
                c.line(q[0] - 1.1, q[1] - 1.1, q[0] + 1.1, q[1] + 1.1, 0.35)
                c.line(q[0] - 1.1, q[1] + 1.1, q[0] + 1.1, q[1] - 1.1, 0.35)
            c.text(u + 1.2, o.p(0, 1950)[1], uid, 9, True, "l")
        c.line(L[0], L[1], L[0], R[1], 0.6)
        c.text(L[0] + 1.2, o.p(0, 1950)[1], "нуль", 9, True)
        c.leader(L[0], o.p(0, 1700)[1], L[0] + 5, o.p(0, 1560)[1], ["отвес через самую", "выступающую", "точку левой стены"], 7.5)
        # running coordinates from zero, each on its own line above the floor
        for i, uid in enumerate(("С-01", "С-02", "С-03", "Б-02")):
            o.dim((0, 560 - i * 130), (self.pos[uid][0], 560 - i * 130), 1e-9, pt=9, bold=True, ext=False)
        # plan of the floor: everything is square to one line, not to the walls
        k, px, py = 50, 115, 12
        Xp, Yp = lambda x: px + x / k, lambda y: py + y / k
        c.hatch([(px - 3, py - 2.5), (Xp(P["W"]) + 5, py - 2.5), (Xp(P["W"]) + 5, py), (px, py), (px, Yp(700)), (px - 3, Yp(700))], 1.8, stroke=GREY, w=0.1, outline=0.18)
        r, a, b = P["ref_line"], P["square_a"], P["square_b"]
        x1 = self.pos["С-01"][0]
        for uid in ("С-01", "С-02", "С-03", "Б-02"):
            c.line(Xp(self.pos[uid][0]), py, Xp(self.pos[uid][0]), Yp(P["D"]), 0.4)
        c.line(px, Yp(r), Xp(P["W"]) + 5, Yp(r), 0.45, BLACK, (5, 1, 0.8, 1))
        c.line(Xp(x1), Yp(P["D"]), Xp(x1), Yp(r + a), 0.25)
        c.line(Xp(x1), Yp(r + a), Xp(x1 + b), Yp(r), 0.25, BLACK, (2, 1))
        c.text(Xp(x1) - 1, Yp(r + a / 2) + 1, num(a), 8, anchor="r")
        c.text(Xp(x1 + b / 2) + 2, Yp(r + a / 2) + 3, num((a * a + b * b) ** 0.5), 8)
        c.text(Xp(x1 + b / 2), Yp(r) + 3.6, num(b), 8, anchor="m")
        c.text(px - 3, py - 4.5, "Пол, вид сверху, 1:50", 8.5, True)
        c.lines(112, Yp(r + a) + 6, [f"штрихпунктир — опорная линия,", f"{num(r)} от задней стены", "", "нуль и линии панелей —", "под прямым углом к ней", "", f"угол проверяют: {num(a)}, {num(b)}, {num((a * a + b * b) ** 0.5)}"], 8)
        return c

    # ------------------------------------------------ 2. back sheets
    def back(self):
        f = self.start("Приклейка задней стенки: четыре листа ХДФ", [], BACK)
        P, M, S = self.P, self.M, self.S
        for i in BACK:
            b = self.by[i]["box"]
            f.name(sum(b[0]) / 2, 0, 1500, i)
            f.a.move((sum(b[0]) / 2, 640, 1050), (sum(b[0]) / 2, 90, 1050))
        for i in BACK:
            b = self.by[i]["box"]
            f.xdim(*b[0], 1330, 0, y=3)
        v1, v2 = self.by["З-01"]["box"], self.by["З-02"]["box"]
        o = f.detail("А · стык листов, вид сверху", "top", 1, v1[0][1] + 1, 3, 1000, anchor=(0.5, 0.42), items=[(v1, "new"), (v2, "new", -45)], pins=False)
        c = f.c
        o.dim((v1[0][1], 3), (v2[0][0], 3), 9, pt=9, side=1)
        ax = o.p(v1[0][1] + 1, 0)[0]
        c.line(ax, o.p(0, -14)[1], ax, o.p(0, 9)[1], 0.18, BLACK, (3, 0.8, 0.6, 0.8))
        c.text(DX + 3, o.p(0, -13.5)[1], "З-01", 8.5, True, v="mid")
        c.text(DX + DW - 3, o.p(0, -13.5)[1], "З-02", 8.5, True, "r", "mid")
        c.leader(ax, o.p(0, 7)[1], DX + 5, o.p(0, 27)[1], [f"ось стойки С-01: {num(self.pos['С-01'][0] + P['t_w'] / 2)} от нуля"], 7.5)
        (u0, w0), (u1, _) = f.a.pt(0, self.yf, 0), f.a.pt(P["W"], self.yf, 0)
        c.line(u0, w0, u1, w0, 0.45, BLACK, (5, 1, 0.8, 1))
        c.leader((u0 + u1) / 2, w0, 38, FH - 1.5, "линия передних краёв стоек", 8)
        # glue beads on one sheet
        y = 1 + (FH - 2) / 2 + 1.5
        h = (FH - 2) / 2 - 1.5
        c.rect(DX, y, DW, h, WHITE, BLACK, 0.3)
        c.line(DX, y + 5, DX + DW, y + 5, 0.18)
        c.text(DX + 1.5, y + 3.6, "Б · клей на листе З-01", 8, True)
        c.text(DX + DW - 1.5, y + 3.6, "1:50", 7.5, anchor="r")
        Lh, Lw = (v1[2][1] - v1[2][0]) / 50, (v1[0][1] - v1[0][0]) / 50
        sx, sy = DX + 3.8, y + 5 + (h - 5 - Lw) / 2 + 1.5
        c.rect(sx, sy, Lh, Lw, WHITE, BLACK, 0.3)
        n = int((v1[0][1] - v1[0][0] - 2 * P["glue_edge"]) // P["glue_step"]) + 1
        rest = (v1[0][1] - v1[0][0] - 2 * P["glue_edge"]) / n
        ys = [sy + (P["glue_edge"] + rest * i) / 50 for i in range(n + 1)]
        for yy in ys:
            c.line(sx + 1, yy, sx + Lh - 1, yy, 0.7, "#555555")
        c.text(sx, sy - 5.6, f"полосы клея: шаг не более {num(P['glue_step'])},", 7.5)
        c.text(sx, sy - 2.1, f"от края {num(P['glue_edge'])}; лист показан лёжа", 7.5)
        c.text(sx, sy + Lw + 4.5, "низ", 7.5)
        c.text(sx + Lh, sy + Lw + 4.5, "верх", 7.5, anchor="r")
        return c

    # ------------------------------------------------ 3, 4. left side panel
    def raise_scheme(self, f, title):
        """Side view of a panel being raised: over its short edge it fits, over its long edge it does not."""
        P, c = self.P, f.c
        h = (FH - 2) / 2 - 1.5
        y = 1 + f.nd * (h + 3)
        f.nd += 1
        c.rect(DX, y, DW, h, WHITE, BLACK, 0.3)
        c.line(DX, y + 5, DX + DW, y + 5, 0.18)
        c.text(DX + 1.5, y + 3.6, title, 8, True)
        c.text(DX + DW - 1.5, y + 3.6, "1:60", 7.5, anchor="r")
        k = 60
        y0, y1 = y + h - 4, y + h - 4 - P["H"] / k
        c.line(DX + 0.5, y0, DX + DW - 0.5, y0, 0.4)
        c.line(DX + 0.5, y1, DX + DW - 0.5, y1, 0.4)
        L, t = P["H_vert"] / k, 0.55
        import math
        px = DX + 7
        c.poly([(px, y0), (px + L, y0), (px + L, y0 - t), (px, y0 - t)], WHITE, GREY, 0.18)
        for a, col, w in ((38, GREY, 0.18), (90, BLACK, 0.45)):
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            c.poly([(px, y0), (px + L * ca, y0 - L * sa), (px + L * ca - t * sa, y0 - L * sa - t * ca), (px - t * sa, y0 - t * ca)], WHITE, col, w)
        r, pts = L * 0.80, []
        for i in range(0, 13):
            a = math.radians(14 + i * 5.2)
            pts.append((px + r * math.cos(a), y0 - r * math.sin(a)))
        c.poly(pts, None, BLACK, 0.5, close=False)
        c.head(*pts[-1], math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0]), 3)
        diag = check.hypot(P["H_vert"] + 2 * P["e_thin"], P["t_w"])
        c.text(DX + DW - 2, y1 + 5, f"потолок {num(P['H'])}", 7.5, anchor="r")
        c.lines(DX + DW - 2, y1 + 11.5, [f"диагональ {num(diag, 0)}:", "проходит"], 7.5, anchor="r")
        c.text(DX + 2, y0 + 3.1, "поворот вокруг нижнего торца", 7.5)

    def b01(self):
        P = self.P
        f = self.start("Установка левой боковины Б-01", BACK, ["Б-01"])
        c = f.c
        f.a.move((560, P["D"] + 700, 1700), (150, P["D"] + 130, 1500))
        f.note(16, 300, 1900, 38, 42, ["Б-01, кромка 2 мм", "в цвет декора вперёд"], True)
        f.note(8, P["D"], 5, 30, 103, f"подкладка {num(P['pad'])}")
        hb = P["an_h"][1]
        f.zdim(16, P["pad"], P["pad"] + hb, 12, pt=9)
        (u, v), (u2, _) = f.a.pt(0, P["D"], P["pad"] + hb), f.a.pt(900, P["D"], 0)
        c.line(u, v, u2, v, 0.4, BLACK, (5, 1, 0.8, 1))
        c.text(u2 + 1, v, "базовая горизонталь", 8, v="mid")
        o = f.detail("А · угол, вид сверху", "top", 10, 0, 0, 1000, anchor=(0.32, 0.09), hatch=0.9)
        o.dim((16, 0), (16, P["D"]), 9, pt=8)
        c.leader(*o.p(250, 2), DX + 46, o.p(0, 90)[1], "З-01", 7.5)
        c.text(*o.p(-80, 250), "стена", 8, anchor="m", rot=-90)
        c.leader(*o.p(8, 330), DX + 34, o.p(0, 400)[1], "Б-01", 8.5, True)
        self.raise_scheme(f, "Б · подъём плашмя")
        return c

    def b01_fix(self):
        P = self.P
        f = self.start("Крепление боковины Б-01 к бетонной стене", BACK, ["Б-01"])
        c = f.c
        pts = [(16, P["D"] - 0 - (P["D"] - y), P["pad"] + h) for h in P["an_h"] for y in P["an_y"]]
        f.dots([(16, y, P["pad"] + h) for h in P["an_h"] for y in P["an_y"]], 0.8)
        x0 = 16
        for i, h in enumerate(P["an_h"]):
            f.zdim(x0, P["pad"], P["pad"] + h, 9 + 6.5 * i, pt=9)
        f.note(16, P["an_y"][0], P["pad"] + P["an_h"][2], 40, 16, ["дюбель с шурупом, 6 шт.:", f"{num(P['an_y'][0])} и {num(P['an_y'][1])} от задней кромки"])
        f.name(420, P["D"], 2420, "Б-01", 0, 0)
        # section through a dowel
        o = f.detail("А · узел дюбеля, вид спереди", "front", 2, 16, P["pad"] + P["an_h"][1], P["an_y"][1], anchor=(0.86, 0.42), h=66)
        p, d = (16, P["an_y"][1], P["pad"] + P["an_h"][1]), (-1, 0, 0)
        o._along(p, d, [(0, P["an_d"] / 2), (P["an_h2"], P["an_d"] / 2)], "#ffffff", 0.13)
        o._along(p, d, [(0, P["an_d"] / 2), (P["an_L"], P["an_d"] / 2)], LIGHT, 0.25)
        o.screw(p, d, P["an_L"] + 3, 2.6, 5.6)
        o.axis(p, d, -8, P["an_h2"] + 6)
        zc = p[2]
        o.dim((16 - P["an_h2"], zc - 4), (16, zc - 4), 11, pt=8, pre="отверстие ≥ ")
        o.dim((16 - P["an_L"], zc + 4), (16, zc + 4), -7, pt=8, pre="дюбель ")
        o.dim((0, zc - 36), (16, zc - 36), 7, pt=8, side=-1)
        c.text(DX + 3, o.p(0, zc + 40)[1] + 0.5, "бетон", 8)
        y = 1 + 66 + 3
        h = FH - 1 - y
        c.rect(DX, y, DW, h, WHITE, BLACK, 0.3)
        c.line(DX, y + 5, DX + DW, y + 5, 0.18)
        c.text(DX + 1.5, y + 3.6, "Б · порядок затяжки", 8, True)
        c.text(DX + DW - 1.5, y + 3.6, "вид справа, 1:75", 7.5, anchor="r")
        k = 75
        sx, sy = DX + 8, y + h - 3
        c.rect(sx, sy - P["H_vert"] / k, P["D"] / k, P["H_vert"] / k, WHITE, BLACK, 0.3)
        c.text(sx - 1.2, sy - P["H_vert"] / k * 0.75, "перёд", 7.5, anchor="m", rot=-90)
        for n, hh in ((1, P["an_h"][1]), (2, P["an_h"][0]), (3, P["an_h"][2])):
            for yy in P["an_y"]:
                c.circle(sx + (P["D"] - yy) / k, sy - hh / k, 0.55, BLACK, None, 0)
            c.flag(sx + P["D"] / k + 5, sy - hh / k, n, 2.2, 8)
        c.lines(sx + P["D"] / k + 10.5, sy - P["an_h"][1] / k + 1, ["средний ряд,", "отвес, нижний,", "верхний ряд"], 8)
        return c

    # ------------------------------------------------ verticals
    def section_top(self, f, title, uid, s, done):
        """Plan of one section: where the panel stands and which gap to hold."""
        c, P = f.c, self.P
        L, x0 = self.M["sec_L"][s], self.M["sec_x"][s]
        k = 15
        o = f.detail(title, "top", k, x0 + L / 2, 0, 200, anchor=(0.5, 0.14), h=50, hatch=0, pins=False, cfs=False, brackets=False,
                     state=[i for i in f._state if self.by[i]["place"] in ("vertical", "back")])
        yy = self.yf - 130
        o.dim((x0, yy), (x0 + L, yy), 1e-9, pt=10, bold=True, pre="просвет ")
        xl = self.pos[uid][0]
        w = o.win
        c.text(*o.p(self.pos[uid][0] + 8, P["D"] + 45), uid, 8.5, True, "m", "mid")
        c.text(*o.p(self.pos[self.host_l[s]][0] + (24 if s == 1 else 8), P["D"] + 45), self.host_l[s], 8, False, "m", "mid")
        return o

    def panel_face(self, f, uid, title):
        """Right face of the panel with its rows of holes, 1:50."""
        P, c = self.P, f.c
        y, h = 54.5, FH - 1 - 54.5
        c.rect(DX, y, DW, h, WHITE, BLACK, 0.3)
        c.line(DX, y + 5, DX + DW, y + 5, 0.18)
        c.text(DX + 1.5, y + 3.6, title, 8, True)
        k = 50
        c.text(DX + DW - 1.5, y + 3.6, f"1:{k}", 7.5, anchor="r")
        q = self.M["parts"][uid]
        sx, sy = DX + 13, y + h - 4.8
        c.rect(sx, sy - q["L"] / k, q["W"] / k, q["L"] / k, WHITE, BLACK, 0.4)
        c.line(sx + 0.5, sy - q["L"] / k, sx + 0.5, sy, 0.6)
        cf, pins = set(), set()
        for hh in q["holes"]:
            X, Y = sx + hh["p"][1] / k, sy - hh["p"][0] / k
            if hh["dia"] == P["cf_shank"]:
                c.circle(X, Y, 0.55, BLACK, None, 0)
                cf.add(hh["p"][0])
            elif hh["dia"] == P["pin_d"]:
                c.circle(X, Y, 0.45, WHITE, BLACK, 0.18)
                pins.add(hh["p"][0])
        c.text(sx + q["W"] / k / 2, sy - q["L"] / k - 1, "верх", 7.5, anchor="m")
        c.text(sx + q["W"] / k / 2, sy + 3.2, "низ", 7.5, anchor="m")
        c.text(sx - 1.2, sy - q["L"] / k / 2, "перёд, кромка 2", 7.5, anchor="m", rot=-90)
        xr = sx + q["W"] / k
        c.text(xr + 3, sy - q["L"] / k / 2, "зад", 7.5, anchor="m", rot=-90)
        if cf:
            top = max(cf)
            c.circle(xr + 5, sy - q["L"] / k + 5.4, 0.55, BLACK, None, 0)
            c.lines(xr + 7, sy - q["L"] / k + 6.2, [f"Ø{num(P['cf_shank'])}, {len(cf)} рядов" if len(cf) > 4 else f"Ø{num(P['cf_shank'])}, {len(cf)} ряда", "зенковка справа"], 7.5)
        if pins:
            c.circle(xr + 5, sy - q["L"] / k + 15.4, 0.45, WHITE, BLACK, 0.18)
            c.lines(xr + 7, sy - q["L"] / k + 16.2, [f"Ø{num(P['pin_d'])}, {len(pins)} рядов" if len(pins) > 4 else f"Ø{num(P['pin_d'])}, {len(pins)} ряда", "полкодержатели"], 7.5)
        if not cf and not pins:
            c.lines(xr + 5, sy - q["L"] / k + 8, ["отверстий нет,", "декор с двух", "сторон"], 7.5)
        c.lines(xr + 5, sy - q["L"] / k / 2 + 8, ["правая пласть:", "вид справа,", "от входа"], 7.5)

    def vertical(self, uid, s, done, fixed):
        P = self.P
        f = self.start(f"Установка {uid}", done, [uid], fixed)
        x = self.pos[uid][0]
        f.a.move((x + 8, P["D"] + 900, 1400), (x + 8, P["D"] + 100, 1400))
        u, v = f.a.pt(x + 16, P["D"], 2050)
        dx = 7 if uid != "Б-02" else 0
        if uid == "Б-02":
            f.name(x + 16, 200, 1750, uid)
        else:
            f.name(x + 16, 60, 1750, uid, 1.5)
        x0 = self.M["sec_x"][s]
        f.xdim(x0, x, 0, 6.6, pt=9)
        hb = P["an_h"][1]
        xl = 0 if s == 1 else self.pos[self.host_l[s]][1]
        (u1, vv), (u2, _) = f.a.pt(x0, P["D"], P["pad"] + hb), f.a.pt(min(x + 330, P["W"] + 90), P["D"], 0)
        if uid != "Б-02":
            u2 = f.a.pt(x + 420, P["D"], 0)[0]
            f.c.line(u1, vv, u2, vv, 0.4, BLACK, (5, 1, 0.8, 1))
            if s < 3:
                f.c.text(u2 + 1, vv, "базовая горизонталь", 7.5, v="mid")
            f.zdim(x + 16, P["pad"], P["pad"] + hb, 10, pt=9)
        else:
            f.c.line(u1, vv, u2, vv, 0.4, BLACK, (5, 1, 0.8, 1))
            f.zdim(x0 + 200, P["pad"], P["pad"] + hb, pt=9)
        self.section_top(f, "А · место, вид сверху", uid, s, done)
        self.panel_face(f, uid, f"Б · панель {uid}")
        return f.c

    def vertical_fix(self, uid, s, done, fixed):
        P = self.P
        ks = [k for k, b in enumerate(self.M["brackets"]) if b["host1"] == uid and b["kind"] in ("floor", "ceiling", "rear")]
        f = self.start(f"Крепление {uid} к полу, потолку и задней стене", done, [uid], fixed, new_br=ks, ghost=())
        c = f.c
        x = self.pos[uid][1] if uid != "Б-02" else self.pos[uid][0]
        b_rear = [b for b in (self.M["brackets"][k] for k in ks) if b["kind"] == "rear"]
        sg = 1 if uid != "Б-02" else -1
        hs = [b["c"][2] - P["pad"] for b in b_rear]
        if uid != "Б-02":
            pts = [(x + 6, b["c"][1] if b["kind"] != "rear" else 14, b["c"][2] + (0 if b["kind"] == "rear" else 12 if b["kind"] == "floor" else -12)) for b in (self.M["brackets"][k] for k in ks)]
            f.dots(pts, 0.7)
            for i, h in enumerate(hs):
                f.zdim(x, P["pad"], P["pad"] + h, 10 + 6.5 * i, pt=9)
            f.name(x, 60, 1750, uid, 1.5)
            tx = f.a.pt(x, 0, 0)[0] + 16 if uid != "С-03" else f.a.pt(x, 0, 0)[0] - 46
            if uid == "С-01":
                c.lines(66, 14, [f"уголков {len(ks)}: 2 к потолку,", "2 к задней стене, 2 к полу"], 8)
            elif uid == "С-02":
                c.lines(80, 14, [f"уголков {len(ks)}: 2 к", "потолку, 2 к задней", "стене, 2 к полу"], 8)
        else:
            f.name(x + 16, 200, 1750, uid)
            pts = [(x - 6, b["c"][1] if b["kind"] != "rear" else 14, b["c"][2] + (0 if b["kind"] == "rear" else 12 if b["kind"] == "floor" else -12)) for b in (self.M["brackets"][k] for k in ks)]
            f.dots(pts, 0.7)
            for i, h in enumerate(hs):
                f.zdim(x - 90 - 125 * i, P["pad"], P["pad"] + h, pt=9)
        # floor joint in section
        y1 = self.yf - P["fix_floor_y"][0]
        x_c = self.pos[uid][1] if uid != "Б-02" else self.pos[uid][0]
        o = f.detail("А · у пола, вид спереди", "front", 2, x_c, 0, y1, anchor=(0.36 if sg > 0 else 0.64, 0.60), h=62)
        pad = [(self.pos[uid]), (0, 1), (0, P["pad"])]
        c.win = o.win
        c.poly(o.quad(pad), "#777777", BLACK, 0.18)
        c.win = None
        c.text(*o.p(sum(self.pos[uid]) / 2, 62), uid, 9, True, "m", "mid")
        side = lambda dx: x_c + sg * dx
        dw = f"дюбель {P['br_an_d']}×{P['br_an_L']}"
        an = "l" if sg > 0 else "r"
        c.leader(*o.p(side(2), P["br_hole"]), *((DX + DW - 2 - text_w(f"саморез 3,5×{num(P['scr_L'])}", 8), o.p(0, 38)[1]) if sg > 0 else (DX + 2, o.p(0, 38)[1])), f"саморез 3,5×{num(P['scr_L'])}", 8)
        c.leader(*o.p(side(P["br_hole"]), -22), *((DX + DW - 2 - text_w(dw, 8), o.p(0, -14)[1]) if sg > 0 else (DX + 2, o.p(0, -14)[1])), dw, 8)
        o.dim((x_c - sg * 16, 0), (x_c - sg * 16, P["pad"]), -7 if sg > 0 else 7, pt=8, side=1)
        o.dim((x_c - sg * 16, P["pad"]), (x_c - sg * 16, P["br_hole"]), -10.5 if sg > 0 else 10.5, pt=8, side=-1)
        o.dim((x_c, P["br_leg"] - 25), (side(P["br_hole"]), P["br_leg"] - 25), 17, pt=8, side=1 if sg > 0 else -1)
        # positions along the depth
        y = 1 + 62 + 3
        h = FH - 1 - y
        o2 = f.detail("Б · вид сверху", "top", 10, x_c, 3, P["pad"] + hs[0], anchor=(0.36 if sg > 0 else 0.64, 0.10), h=h, y=y, hatch=0.8, brackets=True,
                      anchor_dowels=True)
        for k in ks:
            if self.M["brackets"][k]["kind"] == "floor":
                for bx in bracket_solids(self.S, k):
                    c.poly(o2.quad(bx), BLACK if bx[0][1] - bx[0][0] < 5 else LIGHT, BLACK, 0.2)
        fy = P["fix_floor_y"]
        e = self.pos[uid][0] if sg > 0 else self.pos[uid][1]
        o2.dim((e, self.yf), (e, self.yf - fy[0]), -5 * sg, pt=8, side=1)
        o2.dim((e, self.yf), (e, self.yf - fy[1]), -10.5 * sg, pt=8)
        c.lines(DX + DW - 2 if sg > 0 else DX + 2, o2.p(0, 205)[1], ["размеры от", "переднего края", "стоек;", "у потолка —", "так же"], 7.5, anchor="r" if sg > 0 else "l")
        return c

    # ------------------------------------------------ shelf pins
    def pins(self, s, done, fixed):
        P = self.P
        host = self.host_l[s]
        f = self.start(f"Полкодержатели секции {s}", done, [], fixed)
        c = f.c
        rows = [h for h in self.S["pins"] if h["inst"]["id"] == host]
        f.dots([(h["p"][0] + 6, h["p"][1], h["p"][2]) for h in rows], 0.75)
        x = self.pos[host][1]
        for zz in sorted({h["p"][2] for h in rows}):
            u, v = f.a.pt(x, P["D"], zz)
            u2 = f.a.pt(x, 40, 0)[0]
            c.line(u2 + 0.5, f.a.pt(x, 40, zz)[1], u2 + 5, f.a.pt(x, 40, zz)[1], 0.13)
            c.text(u2 + 5.5, f.a.pt(x, 40, zz)[1], num(zz - P["pad"]), 9, True, v="mid")
        u, v = f.a.pt(x, 40, 2330)
        c.text(u + 5.5, v + 0.8, "высота оси от низа панели:", 8)
        zz = min(h["p"][2] for h in rows)
        front = self.yf - P["pin_edge"]
        o = f.detail("А · посадка, вид спереди", "front", 1, x, zz, front, anchor=(0.42, 0.5))
        o.dim((x - P["pin_depth"], zz), (x, zz), 12, pt=8, side=-1)
        o.dim((x, zz), (x + P["pin_out"], zz), 12, pt=8, side=1)
        c.leader(*o.p(x + 8, zz + 1), DX + 30, o.p(0, zz + 14)[1], f"полкодержатель Ø{num(P['pin_d'])}", 8)
        c.text(*o.p(x - 8, zz + 18), host, 8.5, True, "m", "mid", rot=-90)
        o = f.detail("Б · глубина, вид сверху", "top", 10, x, 0, zz + 0.1, anchor=(0.3, 0.12), hatch=0.8, cfs=False, brackets=False)
        ys = [P["pin_edge"], self.P["B_shelf"] - P["pin_edge"]]
        edge = self.by[host]["box"][1][1]
        o.dim((x + P["pin_out"], edge), (x + P["pin_out"], self.yf - ys[0]), 7, pt=8)
        o.dim((x + P["pin_out"], edge), (x + P["pin_out"], self.yf - ys[1]), 13, pt=8)
        c.lines(DX + DW - 2, o.p(0, 60)[1], ["размеры", "от переднего", f"края {host}"], 7.5, anchor="r")
        return c

    # ------------------------------------------------ shelves of sections 1 and 2
    def left_end(self, f, s, k, title, bracket=False, h=None):
        P, x, z = self.P, self.M["sec_x"][s], self.z(s, k)
        cut = self.yf - (P["br_extra_y"] if bracket else P["pin_edge"])
        o = f.detail(title, "front", 2 if bracket else 1, x, z, cut, anchor=(0.36, 0.40), pins=not bracket)
        c = f.c
        c.text(*o.p(x - 8, z + (30 if bracket else 12)), self.host_l[s], 8.5, True, "m", "mid", rot=-90)
        no = self.M["shelves"][s][k - 1][0]
        if bracket:
            c.text(*o.p(x + 46, z + 8), no, 9, True, "m", "mid")
            c.leader(*o.p(x + 2, z - P["br_hole"]), DX + 24, o.p(0, z - 34)[1], ["уголок, 2 самореза", f"3,5×{num(P['scr_L'])}"], 8)
            c.lines(DX + 24, o.p(0, z - 53)[1], [f"{num(P['br_rod_y'])} и {num(P['br_extra_y'])}", "от переднего края"] if no == "П-04" else [f"{num(P['br_extra_y'])} от переднего края"], 7.5)
        else:
            c.text(*o.p(x + 24, z + 8), no, 9, True, "m", "mid")
            c.leader(*o.p(x + 6, z - 3), DX + 27, o.p(0, z - 15)[1], f"полкодержатель Ø{num(P['pin_d'])}", 8)
        return o

    def right_end(self, f, s, k, title):
        P, x, z = self.P, self.pos[self.host_r[s]][0], self.z(s, k)
        o = f.detail(title, "front", 2, x, z + 8, self.yf - P["cf_edge"], anchor=(0.56, 0.40), pins=False, brackets=False)
        c = f.c
        c.text(*o.p(x + 8, z + 42), self.host_r[s], 8.5, True, "m", "mid", rot=-90)
        c.leader(*o.p(x - 24, z + 8), DX + 2.5, o.p(0, z - 26)[1], [f"конфирмат 7×{num(P['cf_L'])},", f"2 шт.: {num(P['cf_edge'])} и {num(P['B_shelf'] - P['cf_edge'])}", "от переднего края"], 7.5)
        a, b = o.p(x + 50, z + 8), o.p(x + 22, z + 8)
        c.block_arrow(*a, *b, 2.2)
        return o

    def support_shelf(self, s, k, done, fixed):
        P = self.P
        sid = f"{'П-06' if k == 1 else 'П-07'}/{s}.{k}"
        uid = self.shelf_id(s, k)
        f = self.start(f"Средняя опора и полка {k}, секция {s}", done, [sid, uid], fixed)
        c = f.c
        z, x0, L = self.z(s, k), self.M["sec_x"][s], self.M["sec_L"][s]
        self.slide(f, s, z)
        b = self.by[sid]["box"]
        f.name(x0 + L * 0.76, P["D"], (b[2][0] + b[2][1]) / 2, sid.split("/")[0])
        f.name(x0 + L * 0.40, 200, z + 16, uid.split("/")[0], 0, -0.2)
        heads = [(self.pos[self.host_r[s]][1], self.yf - y, z + 8) for y in (P["cf_edge"], P["B_shelf"] - P["cf_edge"])]
        f.dots(heads)
        f.dots([(x0 + L / 2, self.yf - y, z + 16) for y in (P["cf_edge"], P["B_shelf"] - P["cf_edge"])])
        ty = f.a.pt(0, 0, z)[1]
        tx = f.a.pt(self.pos[self.host_r[s]][1], 0, 0)[0] + 5
        f.note(*heads[1], tx, ty - 4, ["конфирмат, 2 шт.", "через стойку"], pt=8)
        zl = 0 if k == 1 else self.by[self.shelf_id(s, k - 1)]["box"][2][1]
        f.zdim(x0 + 70, zl, z, pt=9)
        if k == 1:
            o = f.detail("А · опора и полка, вид спереди", "front", 2, x0 + L / 2, z, self.yf - P["cf_edge"], anchor=(0.36, 0.42), pins=False, brackets=False)
            c.leader(*o.p(x0 + L / 2 + 2, z + 14), DX + 27, o.p(0, z + 30)[1], f"конфирмат 7×{num(P['cf_L'])}", 8, dot=False)
            c.text(*o.p(x0 + L / 2 + 44, z + 8), "П-01", 9, True, "m", "mid")
            c.leader(*o.p(x0 + L / 2 + 7, z - 42), DX + 34, o.p(0, z - 36)[1], "П-06", 9, True)
            self.right_end(f, s, k, "Б · правый конец полки")
        elif k == 2:
            zf = b[2][0]
            o = f.detail("А · низ опоры, вид спереди", "front", 2, x0 + L / 2, zf, self.yf - P["br_foot_y"], anchor=(0.32, 0.62), pins=False, cfs=False)
            c.text(*o.p(x0 + L / 2, zf + 46), "П-07", 9, True, "m", "mid", rot=-90)
            c.leader(*o.p(x0 + L / 2 + 10, zf + P["br_hole"]), DX + 28, o.p(0, zf + 34)[1], ["уголок, 2 самореза", f"3,5×{num(P['scr_L'])}"], 8)
            c.text(DX + 28, o.p(0, zf - 28)[1], f"{num(P['br_foot_y'])} от переднего края", 7.5)
            self.left_end(f, s, k, "Б · левый конец полки")
        else:
            self.left_end(f, s, k, "А · левый конец: уголок", True)
            self.right_end(f, s, k, "Б · правый конец полки")
        return c

    def ribs_view(self, f, uid, title, h=None):
        """Cross-section through a shelf with its ribs, front edge on the right."""
        P, c = self.P, f.c
        b = self.by[uid]["box"]
        s = int(uid.split("/")[1][0])
        x = b[0][0] + 100
        ids = self.group(uid)
        o = f.detail(title, "left", 7.5, (b[1][0] + b[1][1]) / 2, b[2][0], x, anchor=(0.46, 0.55 if uid.startswith("П-04") else 0.42), state=ids, cfs=False, pins=False, brackets=False, h=h, hatch=1.0)
        strips = [self.by[i]["box"] for i in ids[1:]]
        no = uid.split("/")[0]
        cn = self.by[ids[1]]["no"]
        c.text(*o.p((b[1][0] + b[1][1]) / 2, b[2][1] + 24), no, 9, True, "m")
        for st in strips:
            up = st[2][0] >= b[2][1] - 1e-6
            zz = st[2][1] + 24 if up else st[2][0] - 30
            c.text(*o.p(sum(st[1]) / 2 + (18 if st[1][0] < 10 else -12), zz), cn, 8, False, "m", "mid")
        st = strips[-1]
        yy = st[1][1]
        if len(strips) > 1:
            up = st[2][0] >= b[2][1] - 1e-6
            edge = b[2][1] if up else b[2][0]
            o.dim((yy, st[2][1] if up else st[2][0]), (b[1][1], st[2][1] if up else st[2][0]), -9 if up else 13, pt=8, side=-1 if up else 1)
        o.dim((strips[0][1][1], strips[0][2][0]), (strips[0][1][1], strips[0][2][1]), 6, pt=8)
        w = o.win
        c.text(w[0] + 1.5, w[3] - 1.6, "зад", 7.5)
        c.text(w[2] - 1.5, w[3] - 1.6, "перёд", 7.5, anchor="r")
        return o

    def shelves45(self, s, done, fixed):
        ids = [self.shelf_id(s, 4), self.shelf_id(s, 5)]
        f = self.start(f"Полки 4 и 5, секция {s}", done, self.group(ids[0]) + self.group(ids[1]), fixed)
        c, P = f.c, self.P
        x0, L = self.M["sec_x"][s], self.M["sec_L"][s]
        for k in (4, 5):
            z = self.z(s, k)
            self.slide(f, s, z - 100)
            f.name(x0 + L * 0.78, 200, z + 16, "П-02", 0, -0.2)
            heads = [(self.pos[self.host_r[s]][1], self.yf - y, z + 8) for y in (P["cf_edge"], P["B_shelf"] - P["cf_edge"])]
            f.dots(heads)
            f.zdim(x0 + 70, self.z(s, k - 1) + 16, z, pt=9)
        tx = f.a.pt(self.pos[self.host_r[s]][1], 0, 0)[0] + 5
        f.note(*heads[1], tx, f.a.pt(0, 0, z)[1] - 4, ["конфирмат, по 2 шт.", "на полку"], pt=8)
        self.ribs_view(f, ids[0], "А · рёбра вниз, вид слева")
        self.right_end(f, s, 4, "Б · правый конец полки")
        return c

    def mezz_left(self, s, done, fixed):
        uid = self.shelf_id(s, 6)
        f = self.start(f"Антресольная полка, секция {s}", done, self.group(uid), fixed)
        c, P = f.c, self.P
        x0, L, z = self.M["sec_x"][s], self.M["sec_L"][s], self.z(s, 6)
        self.slide(f, s, z - 100)
        f.name(x0 + L * 0.40, 200, z + 16, "П-03", 0, -0.2)
        heads = [(self.pos[self.host_r[s]][1], self.yf - y, z + 8) for y in (P["cf_edge"], P["B_shelf"] - P["cf_edge"])]
        f.dots(heads)
        tx = f.a.pt(self.pos[self.host_r[s]][1], 0, 0)[0] + 5
        f.note(*heads[1], tx, f.a.pt(0, 0, z)[1] - 4, ["конфирмат, 2 шт.", "через стойку"], pt=8)
        f.zdim(x0 + 70, self.z(s, 5) + 16, z, pt=9)
        f.zdim(x0 + 70, z + 16, P["H"], pt=9)
        self.left_end(f, s, 6, "А · левый конец: уголок", True)
        self.right_end(f, s, 6, "Б · правый конец полки")
        return c

    # ------------------------------------------------ shelves of sections 3 and 4
    def right_shelf(self, s, k, done, fixed):
        P = self.P
        uid = self.shelf_id(s, k)
        f = self.start(f"Полка {uid.split('/')[0]}, секция {s}", done, self.group(uid), fixed)
        c = f.c
        x0, L, z = self.M["sec_x"][s], self.M["sec_L"][s], self.z(s, k)
        self.slide(f, s, z - (110 if k == 3 else 0))
        f.name(x0 + L * 0.42, 180, z + 16, uid.split("/")[0], 0, -0.2 if k < 3 else -3.4)
        if k == 1:
            f.zdim(x0 + 60, 0, z, pt=9)
        else:
            f.zdim(x0 + 60, self.z(s, k - 1) + 16, z, pt=9)
        if s == 3:
            heads = [(self.pos["С-03"][1], self.yf - y, z + 8) for y in (P["cf_edge"], P["B_shelf"] - P["cf_edge"])]
            f.dots(heads)
            tx = f.a.pt(self.pos["С-03"][1], 0, 0)[0] + 2.6
            tx = f.a.pt(self.pos["С-03"][1], 0, 0)[0] - 1
            vv = f.a.pt(0, P["D"], z)[1]
            f.note(*heads[0], f.a.pt(2070, P["D"], 0)[0], vv + 9 if k > 1 else vv + 6.5, ["конфирмат, 2 шт."], pt=7.5)
            if k == 3:
                self.ribs_view(f, uid, "А · рёбра П-04, вид слева")
                self.left_end(f, s, k, "Б · левый конец: 2 уголка", True)
            elif k == 1:
                self.left_end(f, s, k, "А · левый конец: уголок", True)
                self.right_end(f, s, k, "Б · правый конец полки")
            else:
                self.ribs_view(f, uid, "А · ребро вниз, вид слева")
                self.left_end(f, s, k, "Б · левый конец: уголок", True)
        else:
            if k == 3:
                self.ribs_view(f, uid, "А · рёбра П-04, вид слева")
            else:
                x, cut = self.pos["С-03"][1], self.yf - P["br_s4_y"][0]
                o = f.detail("А · левый конец, вид спереди", "front", 2, x, z, cut, anchor=(0.32, 0.42), pins=False, cfs=False)
                c.text(*o.p(x - 8, z + 30), "С-03", 8.5, True, "m", "mid", rot=-90)
                c.text(*o.p(x + 46, z + 8), uid.split("/")[0], 9, True, "m", "mid")
                c.leader(*o.p(x + 2, z - P["br_hole"]), DX + 24, o.p(0, z - 34)[1], ["уголок, 2 самореза", f"3,5×{num(P['scr_L'])}"], 8)
            x, x2 = x0, x0 + L
            o = f.detail("Б · 4 уголка снизу, вид сверху", "top", 12.5, x0 + L / 2, 0, z + 30, anchor=(0.5, 0.13), cfs=False, brackets=False, pins=False, hatch=0.7,
                         state=["З-04", "С-03", "Б-02", uid])
            for kk in f.nb:
                b = self.M["brackets"][kk]
                for bx in bracket_solids(self.S, kk):
                    if bx[0][1] - bx[0][0] > 5:
                        c.poly(o.quad(bx), "#777777", BLACK, 0.2)
            y1, y2 = P["br_s4_y"]
            xm = x0 + 90
            o.dim((xm, self.yf), (xm, self.yf - y1), 1e-9, pt=8, side=1, ext=False)
            o.dim((xm + 90, self.yf), (xm + 90, self.yf - y2), 1e-9, pt=8, ext=False)
            c.text(*o.p(x0 + L / 2 + 70, 150), uid.split("/")[0], 9, True, "m", "mid")
            c.text(*o.p(self.pos["С-03"][0] + 8, P["D"] + 40), "С-03", 7.5, anchor="m", v="mid")
            c.text(*o.p(self.pos["Б-02"][0] + 8 - 20, P["D"] + 40), "Б-02", 7.5, anchor="m", v="mid")
        return c

    # ------------------------------------------------ rods, caps, opening
    def rods(self, done, fixed):
        P, S = self.P, self.S
        rods = self.M["rods"]
        f = self.start("Две выдвижные торцевые штанги", done, [], fixed, extra=[r["box"] for r in rods])
        c = f.c
        for r in rods:
            x = r["x"]
            f.a.move((x + 10, P["D"] + 60, 1420), (x + 10, P["D"] + 60, 1800), 2.2)
            f.name(x, P["D"], 1330, "Ш-01")
        r = rods[0]
        uid = r["shelf"]
        b = self.by[uid]["box"]
        o = f.detail("А · штанга под П-04, вид слева", "left", 7.5, (b[1][0] + b[1][1]) / 2, b[2][0], r["x"], anchor=(0.46, 0.30), state=self.group(uid),
                     cfs=False, pins=False, brackets=False, hatch=1.0)
        self.rod_side(o, r)
        c.text(*o.p((b[1][0] + b[1][1]) / 2, b[2][1] + 24), "П-04", 9, True, "m")
        o.dim((r["box"][1][0], r["box"][2][0]), (r["box"][1][1], r["box"][2][0]), 7, pt=8, pre="до ")
        o.dim((r["box"][1][1], r["box"][2][0]), (b[1][1], r["box"][2][0]), 14, pt=8, side=1)
        s = r["section"]
        x0, L = self.M["sec_x"][s], self.M["sec_L"][s]
        ids = self.group(uid) + [self.host_l[s], self.host_r[s]]
        o = f.detail("Б · вид спереди", "front", 12.5, x0 + L / 2, b[2][0], b[1][1] - 100, anchor=(0.5, 0.36), state=ids, cfs=False, pins=False, brackets=False, hatch=0.8)
        q = o.quad(r["box"])
        c.poly(q, "#777777", BLACK, 0.35)
        c.text(*o.p(r["x"], r["box"][2][0] - 24), "Ш-01", 8.5, True, "m", "mid")
        zz = r["box"][2][0] - 90
        o.dim((x0, zz), (r["x"], zz), 1e-9, pt=9)
        o.dim((r["x"], zz), (x0 + L, zz), 1e-9, pt=9)
        c.line(*o.p(r["x"], b[2][0] + 40), *o.p(r["x"], zz - 30), 0.18, BLACK, (3, 0.8, 0.6, 0.8))
        c.text(*o.p(x0 - 8, zz - 90), self.host_l[s], 8, anchor="m", v="mid")
        c.text(*o.p(x0 + L + 8, zz - 90), self.host_r[s], 8, anchor="m", v="mid")
        return c

    def rod_side(self, o, r):
        """Pull-out rod from the side; the shape is typical, the envelope comes from the model."""
        c, (y0, y1), (z0, z1) = o.c, r["box"][1], r["box"][2]
        c.win = o.win
        c.poly([o.p(y0, z1), o.p(y1, z1), o.p(y1, z1 - 14), o.p(y0, z1 - 14)], "#777777", BLACK, 0.3)
        c.poly([o.p(y0 + 8, z0 + 16), o.p(y1, z0 + 16), o.p(y1, z0), o.p(y0 + 8, z0)], WHITE, BLACK, 0.35)
        for y in (y0 + 14, y1 - 12):
            c.poly([o.p(y - 5, z1 - 14), o.p(y + 5, z1 - 14), o.p(y + 5, z0 + 16), o.p(y - 5, z0 + 16)], WHITE, BLACK, 0.3)
        c.win = None

    def cap_groups(self):
        """Heads that nothing covers, grouped by where the assembler finds them."""
        g = {}
        for h in self.S["paired"]:
            q = check.add(h["p"], h["d"], -1)
            if any(i is not h["inst"] and check.inside(i["box"], q) for i in self.M["inst"]):
                continue
            no, down = h["inst"]["no"], h["d"][2] > 0
            g.setdefault((no, "снизу" if down else "сбоку" if h["d"][2] == 0 else "сверху"), []).append(h)
        return g

    def caps(self, done, fixed):
        P = self.P
        f = self.start("Заглушки на видимые головки", done, [], fixed, extra_old=[r["box"] for r in self.M["rods"]])
        c = f.c
        for (no, side), hs in self.cap_groups().items():
            if side == "снизу":
                continue
            f.dots([(h["p"][0], h["p"][1], h["p"][2]) for h in hs], 0.55)
        f.dots([(16, y, P["pad"] + h) for h in P["an_h"] for y in P["an_y"]], 0.55)
        h = next(h for h in self.S["paired"] if h["inst"]["id"] == "С-02" and abs(h["p"][2] - self.z(2, 3) - 8) < 1)
        x, z = h["p"][0], h["p"][2]
        o = f.detail("А · заглушка на С-02, секция 3", "front", 1, x, z, h["p"][1], anchor=(0.45, 0.45), pins=False, brackets=False)
        c.poly([o.p(x, z - 6), o.p(x + 1.6, z - 5), o.p(x + 1.6, z + 5), o.p(x, z + 6)], BLACK, BLACK, 0.2)
        c.leader(*o.p(x + 1, z + 3), DX + 34, o.p(0, z + 14)[1], "заглушка", 8.5, True)
        b = self.pos["Б-02"]
        top = P["H"] - P["gap_top"]
        o = f.detail("Б · верх Б-02 у потолка", "front", 1, b[0], top, self.yf - 170, anchor=(0.35, 0.62), pins=False, brackets=False)
        o.dim((b[1], top), (b[1], P["H"]), 8, pt=8, side=-1)
        c.leader(*o.p(b[0] + 8, P["H"] - 2.5), DX + 41, o.p(0, top - 6)[1], ["герметик", "или планка"], 8)
        c.text(DX + 3, o.p(0, P["H"] + 12)[1], "потолок", 8)
        return c

    def opening(self):
        """Front view of the finished body with the places where the door opening is measured."""
        P = self.P
        c = Canvas(FW, 99, "Замер проёма под двери")
        o = Flat(c, self.S, "front", 27.5, 14, 95, 0, 0)
        o.boxes([(i["box"], "old") for i in self.M["inst"]] + walls(P, 60, 40), self.yf - 100, 0)
        x0, x1 = self.pos["Б-01"][1], self.pos["Б-02"][0]
        for i, z in enumerate((2290, 1130, 130)):
            a, b = o.p(x0, z), o.p(x1, z)
            c.arrow(*a, *b, 0.5, 2.6, both=True)
            c.text((a[0] + b[0]) / 2 - 8, a[1] - 0.9, f"Ш{3 - i}", 9, True, "m")
        zl = 1060
        c.line(*o.p(x0, zl), *o.p(x1 + 90, zl), 0.35, BLACK, (5, 1, 0.8, 1))
        for i, x in enumerate((60, 734 + 60, 1460 + 50, 2026 + 60, 2540)):
            for z, zt, nm in ((0, 420, "а"), (P["H"], 1790, "б")):
                a, b = o.p(x, zl), o.p(x, z)
                c.arrow(*a, *b, 0.5, 2.6, both=True)
                c.text(a[0] + (0.8 if i < 4 else -0.8), o.p(0, zt)[1], f"{nm}{i + 1}", 9, True, "l" if i < 4 else "r")
        c.lines(124, 12, ["Ш1, Ш2, Ш3 — ширина проёма", "между боковинами по линии дверей", "у пола, посередине и у потолка"], 8.5)
        c.lines(124, 30, ["штрихпунктир — луч лазера;", "а1…а5 — от луча до пола,", f"б1…б5 — до потолка, в {num(P['D'] - 40)}", "от задней стены"], 8.5)
        c.lines(124, 51, [f"Номинал: ширина {num(P['L_open'])},", f"высота {num(P['H_door_line'])}"], 8.5)
        # diagonals as a sketch
        k = 75
        bx, by = 130, 96
        w, h = P["L_open"] / k, P["H_vert"] / k
        c.rect(bx, by - h, w, h, WHITE, BLACK, 0.3)
        c.line(bx, by, bx + w, by - h, 0.25, BLACK, (2, 1))
        c.line(bx, by - h, bx + w, by, 0.25, BLACK, (2, 1))
        c.text(bx + 5.5, by - h + 8.3, "Д2", 9, True, "m", "mid")
        c.text(bx + w - 5.5, by - h + 8.3, "Д1", 9, True, "m", "mid")
        c.text(bx, by - h - 1.5, "диагонали: углы боковин", 8.5)
        return c

    # ------------------------------------------------ doors
    def track_top(self, o):
        """Two-channel top track, envelope from the catalogue, wall thickness for the picture only."""
        c, (y0, y1), (z0, z1), t = o.c, self.M["tracks"]["top"][1], self.M["tracks"]["top"][2], 1.4
        ym = (y0 + y1) / 2
        c.win = o.win
        c.poly([o.p(*q) for q in ((y0, z0), (y0, z1), (y1, z1), (y1, z0), (y1 - t, z0), (y1 - t, z1 - t), (ym + t / 2, z1 - t), (ym + t / 2, z0), (ym - t / 2, z0),
                                  (ym - t / 2, z1 - t), (y0 + t, z1 - t), (y0 + t, z0))], BLACK, BLACK, 0.1)
        c.win = None

    def track_bottom(self, o, dy=0.0):
        c, (y0, y1), (z0, z1) = o.c, self.M["tracks"]["bottom"][1], self.M["tracks"]["bottom"][2]
        c.win = o.win
        t = 1.4
        c.poly([o.p(y + dy, z) for y, z in ((y0, z0), (y1, z0), (y1, z0 + t), (y0, z0 + t))], BLACK, BLACK, 0.1)
        for yc in self.lanes():
            for s in (-1, 1):
                pts = ((yc + s * 11, t), (yc + s * 7.5, z1), (yc + s * 4, z1), (yc + s * 4, z1 - 1.4), (yc + s * 6.4, z1 - 1.4), (yc + s * 8.6, t))
                c.poly([o.p(y + dy, z) for y, z in pts], BLACK, BLACK, 0.1)
        c.win = None

    def lanes(self):
        """Middle of the rear and of the front running channel of the bottom track."""
        (y0, y1) = self.M["tracks"]["bottom"][1]
        w = (y1 - y0) / 2
        return [y0 + w / 2 - 1.5, y1 - w / 2 + 1.5]

    def door_side(self, o, lane, dy=0.0, part=None):
        """Door seen from its edge: profile and filling; rollers as symbols."""
        c = o.c
        d = next(d for d in self.S["doors"] if d["lane"] == lane)
        (y0, y1), (z0, z1) = d["box"][1], d["box"][2]
        c.win = o.win
        c.poly([o.p(y + dy, z) for y, z in ((y0, z0), (y1, z0), (y1, z1), (y0, z1))], LIGHT, BLACK, 0.4)
        ym = (y0 + y1) / 2 + dy
        for y in (ym - 5, ym + 5):
            c.line(*o.p(y, z0), *o.p(y, z1), 0.18)
        c.win = None
        return y0 + dy, y1 + dy, z0, z1

    def full(self, title, done, new_doors=(), old_doors=(), tracks="old", ghost=()):
        """Finished body with tracks and doors."""
        fixed = ["С-01", "С-02", "С-03", "Б-02"]
        old, new = [d["box"] for d in self.S["doors"] if d["no"] in old_doors], [d["box"] for d in self.S["doors"] if d["no"] in new_doors]
        tr = self.M["tracks"]
        rods = [r["box"] for r in self.M["rods"]]
        eo, en = rods + old, list(new)
        if tracks == "top":
            en.append(tr["top"])
        elif tracks == "bottom":
            eo.append(tr["top"])
            en.append(tr["bottom"])
        elif tracks == "old":
            eo += [tr["top"], tr["bottom"]]
        f = self.start(title, done, [], fixed, extra_old=eo, extra_new=en, ghost=ghost)
        for d in self.S["doors"]:
            if d["no"] in new_doors or d["no"] in old_doors:
                b = d["box"]
                for h in (1, 2):
                    z = b[2][0] + (b[2][1] - b[2][0]) * h / 3
                    nw = d["no"] in new_doors
                    a, e = f.a.pt(b[0][0] + 26, b[1][1], z), f.a.pt(b[0][1] - 26, b[1][1], z)
                    f.c.line(*a, *e, 0.35 if nw else 0.13, BLACK if nw else GREY)
        return f

    def track_points(self):
        P = self.P
        n = check.ceil((P["L_open"] - 2 * P["track_end"]) / P["track_step"]) + 1
        st = (P["L_open"] - 2 * P["track_end"]) / (n - 1)
        return [P["track_end"] + i * st for i in range(n)]

    def top_track(self, done):
        P = self.P
        f = self.full("Верхняя направляющая", done, tracks="top")
        c = f.c
        b = self.M["tracks"]["top"]
        f.a.move((1300, P["D"], 1750), (1300, P["D"], 2270), 2.6)
        f.name(1300, P["D"], 1650, "Н-01")
        o = f.detail("А · под потолком, вид слева", "left", 2, (b[1][0] + b[1][1]) / 2, P["H"], self.pos["С-03"][1] + 200, anchor=(0.46, 0.26), state=["Б-02"],
                     items=[], cfs=False, pins=False, brackets=False, h=66)
        self.track_top(o)
        ym = b[1][0] + (b[1][1] - b[1][0]) / 4
        for y in (ym,):
            r, L = P["tr_an_d"] / 2, P["tr_an_L"]
            o._along((0, y, P["H"]), (0, 0, 1), [(0, r), (P["tr_an_h"], r)], WHITE, 0.13)
            o._along((0, y, P["H"] - 1.4), (0, 0, 1), [(0, r), (L, r)], LIGHT)
            o.screw((0, y, P["H"] - 1.4), (0, 0, 1), L, r * 0.6, 5)
        o.dim((b[1][0], b[2][0]), (b[1][1], b[2][0]), 5, pt=8)
        o.dim((b[1][0], b[2][0]), (b[1][0], b[2][1]), -3.5, pt=8)
        c.win = o.win
        yb = P["D"]
        c.line(*o.p(yb, P["H"] - P["gap_top"]), *o.p(yb, 0), 0.4)
        c.win = None
        o.dim((b[1][1], b[2][0] - 12), (yb, b[2][0] - 12), 11, pt=8, side=-1)
        c.lines(DX + 3, o.p(0, b[2][0] - 36)[1], ["справа — передняя", "кромка боковины"], 7.5)
        # fixing points along the track
        y, h = 1 + 66 + 3, FH - 1 - 70
        c.rect(DX, y, DW, h, WHITE, BLACK, 0.3)
        c.line(DX, y + 5, DX + DW, y + 5, 0.18)
        c.text(DX + 1.5, y + 3.6, "Б · точки крепления", 8, True)
        c.text(DX + DW - 1.5, y + 3.6, "1:50", 7.5, anchor="r")
        k = 50
        sx, sy = DX + (DW - P["L_open"] / k) / 2, y + 16
        c.rect(sx, sy, P["L_open"] / k, 3, WHITE, BLACK, 0.3)
        c.line(sx, sy + 1.5, sx + P["L_open"] / k, sy + 1.5, 0.13)
        pts = self.track_points()
        for i, x in enumerate(pts):
            c.circle(sx + x / k, sy + (0.75 if i % 2 == 0 else 2.25), 0.5, BLACK, None, 0)
        c.dim(sx, sy + 3, sx + pts[0] / k, sy + 3, 5, k, pt=8, side=1)
        c.dim(sx + pts[1] / k, sy + 3, sx + pts[2] / k, sy + 3, 5, k, pt=8, d=0, pre="≈ ")
        c.dim(sx, sy, sx + P["L_open"] / k, sy, -2, k, pt=8)
        c.lines(DX + 3, sy + 17, [f"{len(pts)} точек, шаг не более {num(P['track_step'])};", "поочерёдно в двух каналах.", "До крепления — по одному верхнему", "стопору в каждый канал"], 7.5)
        return c

    def bottom_track(self, done):
        P = self.P
        f = self.full("Нижняя направляющая: предварительная укладка", done, tracks="bottom")
        c = f.c
        b = self.M["tracks"]["bottom"]
        f.a.move((1080, P["D"] + 480, 0), (1080, P["D"] + 40, 0), 2.4)
        f.name(1800, P["D"], 120, "Н-02")
        o = f.detail("А · у пола, вид слева", "left", 2, (b[1][0] + b[1][1]) / 2, 0, 1000, anchor=(0.42, 0.62), items=[], cfs=False, pins=False, brackets=False)
        self.track_bottom(o)
        c.win = o.win
        c.line(*o.p(P["D"], 0), *o.p(P["D"], 300), 0.4)
        c.win = None
        o.dim((b[1][0], 8), (b[1][1], 8), -6, pt=8)
        o.dim((b[1][1], 0), (P["D"], 0), 8, pt=8, side=-1, d=0)
        c.lines(DX + 3, 12, ["линия справа — передняя", "кромка боковины; точное", "место — по двери"], 7.5)
        y, h = 1 + (FH - 2) / 2 + 1.5, (FH - 2) / 2 - 1.5
        c.rect(DX, y, DW, h, WHITE, BLACK, 0.3)
        c.line(DX, y + 5, DX + DW, y + 5, 0.18)
        c.text(DX + 1.5, y + 3.6, "Б · нижние стопоры, сверху", 8, True)
        c.text(DX + DW - 1.5, y + 3.6, "схема", 7.5, anchor="r")
        sx, sy, w = DX + 6, y + 18, DW - 12
        for q in (0, 7):
            c.rect(sx, sy + q, w, 4.6, WHITE, BLACK, 0.3)
            c.line(sx, sy + q + 1.6, sx + w, sy + q + 1.6, 0.13)
            c.line(sx, sy + q + 3.0, sx + w, sy + q + 3.0, 0.13)
            for xx in (sx + 0.6, sx + w - 7.6):
                c.rect(xx, sy + q + 1.7, 7, 1.2, BLACK, None, 0)
        c.arrow(sx - 5, sy + 2.3, sx + 3.6, sy + 2.3, 0.45, 2.6)
        c.arrow(sx + w + 5, sy + 9.3, sx + w - 3.6, sy + 9.3, 0.45, 2.6)
        c.text(sx, sy - 2, "дальняя дорожка", 7.5)
        c.text(sx, sy + 15, "ближняя дорожка", 7.5)
        c.lines(DX + 3, sy + 22, ["по 2 нижних стопора в дорожку", "заводят с торцов до укладки:", "потом к торцам не подойти"], 7.5)
        return c

    def track_by_door(self, done):
        """The bottom track is set by a plumb door, not by a number."""
        P = self.P
        c = Canvas(FW, 100, "Выставление нижней направляющей по двери")

        def frame(x, w, title, sc):
            c.rect(x, 1, w, 98, WHITE, BLACK, 0.3)
            c.line(x, 6, x + w, 6, 0.18)
            c.text(x + 1.5, 4.6, title, 8, True)
            c.text(x + w - 1.5, 4.6, sc, 7.5, anchor="r")
            return (x, 6, x + w, 99)
        for x, tilt, title in ((0, 24, "А · неверно: дверь наклонена"), (59.5, 0, "Б · верно: дверь по отвесу")):
            win = frame(x, 57, title, "1:30")
            o = Flat(c, self.S, "left", 30, x + 18, 93, 0, 0, win)
            o.boxes(walls(P, 60), 1000, 1.0)
            c.win = win
            d = next(d for d in self.S["doors"] if d["lane"] == 0)
            (y0, y1), (z0, z1) = d["box"][1], d["box"][2]
            c.poly([o.p(y0 + tilt * 3, z0), o.p(y1 + tilt * 3, z0), o.p(y1, z1), o.p(y0, z1)], LIGHT, BLACK, 0.4)
            t = self.M["tracks"]
            c.poly(o.quad((None, t["top"][1], t["top"][2])), None, BLACK, 0.4)
            by = (t["bottom"][1][0] + tilt * 3, t["bottom"][1][1] + tilt * 3)
            c.poly(o.quad((None, by, (0, 14))), BLACK, BLACK, 0.2)
            # level against the face of the door
            zl = 650
            f0 = lambda z: y1 + tilt * 3 * (1 - (z - z0) / (z1 - z0))
            c.poly([o.p(f0(zl) + 4, zl), o.p(f0(zl) + 44, zl), o.p(f0(zl + 1100) + 44, zl + 1100), o.p(f0(zl + 1100) + 4, zl + 1100)], WHITE, BLACK, 0.35)
            c.circle(*o.p((f0(zl + 550) + 24), zl + 550), 0.75, BLACK, None, 0)
            c.win = None
            c.leader(*o.p(f0(1700) + 30, 1700), x + 38, 30, "уровень", 8)
            if tilt:
                a, b = o.p(by[1] + 330, 60), o.p(by[1] + 60, 60)
                c.block_arrow(*a, *b, 2.6)
                c.lines(x + 34.5, 76, ["сдвиньте", "направляющую", "к стене"], 8)
            else:
                c.lines(x + 34.5, 76, ["обведите", "направляющую", "карандашом"], 8)
        win = frame(119, 57, "В · двухсторонняя лента", "1:2")
        b = self.M["tracks"]["bottom"]
        o = Flat(c, self.S, "left", 2, 119 + 24, 62, (b[1][0] + b[1][1]) / 2, 0, win)
        o.boxes(walls(P, 60), 1000, 1.4)
        c.win = win
        for yc in self.lanes():
            c.poly([o.p(yc - 12, 1.4), o.p(yc + 12, 1.4), o.p(yc + 12, 0), o.p(yc - 12, 0)], "#777777", BLACK, 0.1)
        c.win = None
        keep = self.M["tracks"]["bottom"]
        self.M["tracks"]["bottom"] = [keep[0], keep[1], (1.4, keep[2][1] + 1.4)]
        c.win = win
        y0, y1 = keep[1]
        c.poly([o.p(y0, 1.4), o.p(y1, 1.4), o.p(y1, 2.8), o.p(y0, 2.8)], BLACK, BLACK, 0.1)
        for yc in self.lanes():
            for s in (-1, 1):
                pts = ((yc + s * 11, 2.8), (yc + s * 7.5, 9.4), (yc + s * 4, 9.4), (yc + s * 4, 8), (yc + s * 6.4, 8), (yc + s * 8.6, 2.8))
                c.poly([o.p(y, z) for y, z in pts], BLACK, BLACK, 0.1)
        c.win = None
        self.M["tracks"]["bottom"] = keep
        c.leader(*o.p(self.lanes()[0], 0.8), 125, 76, "две полосы ленты по всей длине", 8)
        c.lines(123, 20, ["Пол под направляющей —", "чистый, сухой, без пыли.", "", "Лента держит только", "на гладком покрытии."], 8.5)
        c.text(*o.p((y0 + y1) / 2, 20), "Н-02", 9, True, "m")
        return c

    def hang(self, lane, done):
        """Doors of one track going in: top first, then the lower rollers."""
        P = self.P
        nos = [d["no"] for d in self.S["doors"] if d["lane"] == lane]
        old = [] if lane == 0 else [d["no"] for d in self.S["doors"] if d["lane"] == 0]
        f = self.full("Навеска дверей " + " и ".join(map(str, nos)), done, new_doors=nos, old_doors=old)
        c = f.c
        for d in self.S["doors"]:
            if d["no"] in nos:
                x = sum(d["box"][0]) / 2
                f.name(x, d["box"][1][1], 1220, f"Дверь {d['no']}", pt=10)
                f.a.move((x + 60, P["D"] + 760, 640), (x + 60, P["D"] + 120, 640))
        t = self.M["tracks"]
        yc = (t["top"][1][0] + t["top"][1][1]) / 2
        o = f.detail("А · 1. верх в направляющую", "left", 2.5, yc, P["H"], 1000, anchor=(0.45, 0.2), items=[], cfs=False, pins=False, brackets=False)
        self.track_top(o)
        if lane == 1:
            self.door_side(o, 0)
        a = self.door_side(o, lane)
        ym = (a[0] + a[1]) / 2
        c.win = o.win
        for yy in (ym - 10, ym + 10):
            c.circle(*o.p(yy, a[3] + 7), 5 / 2.5, WHITE, BLACK, 0.35)
        c.win = None
        c.block_arrow(*o.p(ym, a[3] - 66), *o.p(ym, a[3] - 16), 2.4)
        c.leader(*o.p(ym + 10, a[3] + 7), DX + DW - 24, o.p(0, P["H"] - 66)[1], "верхние ролики", 7.5) if lane == 0 else c.leader(*o.p(ym - 10, a[3] + 7), DX + 2, o.p(0, P["H"] - 96)[1], "верхние ролики", 7.5)
        c.text(DX + DW - 2, o.p(0, P["H"] - 98)[1], "дверь вверх", 7.5, anchor="r")
        yc = (t["bottom"][1][0] + t["bottom"][1][1]) / 2
        o = f.detail("Б · 2. низ на дорожку", "left", 2.5, yc, 0, 1000, anchor=(0.45, 0.8), items=[], cfs=False, pins=False, brackets=False)
        self.track_bottom(o)
        if lane == 1:
            self.door_side(o, 0)
        a = self.door_side(o, lane)
        yl = self.lanes()[lane]
        c.win = o.win
        c.poly([o.p(yl - 3, 40), o.p(yl + 3, 40), o.p(yl + 3, 3), o.p(yl - 3, 3)], WHITE, BLACK, 0.35)
        c.win = None
        c.block_arrow(*o.p((a[0] + a[1]) / 2, 100), *o.p((a[0] + a[1]) / 2, 52), 2.4)
        c.leader(*o.p(yl + 2, 30), DX + DW - 2, o.p(0, 82)[1], "нижний ролик", 7.5, anchor="r") if lane == 1 else c.leader(*o.p(yl - 2, 30), DX + 2, o.p(0, 82)[1], "нижний ролик", 7.5)
        return c

    def adjust(self, done):
        P = self.P
        f = self.full("Регулировка роликов", done, new_doors=[4], old_doors=[1, 2, 3])
        c = f.c
        d = self.S["doors"][3]["box"]
        f.name(sum(d[0]) / 2, d[1][1], 1220, "Дверь 4", pt=10)
        # wedge gaps against the side panel, exaggerated
        h = (FH - 2) / 2 - 1.5
        for i, (title, top) in enumerate((("А · щель шире вверху", True), ("Б · щель шире внизу", False))):
            y = 1 + i * (h + 3)
            c.rect(DX, y, DW, h, WHITE, BLACK, 0.3)
            c.line(DX, y + 5, DX + DW, y + 5, 0.18)
            c.text(DX + 1.5, y + 3.6, title, 8, True)
            c.text(DX + DW - 1.5, y + 3.6, "схема", 7.5, anchor="r")
            y0, y1, xr = y + h - 8, y + 9, DX + 24
            w, dx = 13, 2.2
            c.rect(xr, y1 - 1, 1.6, y0 - y1 + 2.5, WHITE, BLACK, 0.35)
            c.line(DX + 3, y0 + 1.5, DX + 28, y0 + 1.5, 0.5)
            up, dn = (dx, 0.3) if top else (0.3, dx)
            c.poly([(xr - up, y1), (xr - dn, y0), (xr - dn - w, y0 + (0.9 if top else -0.9)), (xr - up - w, y1 + (0.9 if top else -0.9))], LIGHT, BLACK, 0.45)
            px = xr - dn - w + 2.2 if top else xr - dn - 2.2
            c.block_arrow(px, y0 + 7.2, px, y0 + 1.9, 2.2)
            c.lines(xr + 5, y1 + 8, ["поднимите ролик,", "дальний от Б-02" if top else "ближний к Б-02"], 8)
            c.lines(xr + 5, y1 + 20, ["винт — ключ 4 мм:", "полоборота, затем", "проверьте щель"], 8)
            c.text(xr + 3, y0 + 0.6, "Б-02", 7.5)
        return c

    def open_plans(self, c, x, y, k=50, step=None, names=True, two=False):
        """Where to push the doors so that a section opens fully; positions from check.best_open."""
        P, M = self.P, self.M
        lo, hi, w = P["t_w"], P["t_w"] + P["L_open"], P["door_w"]
        step = step or 27
        for s in (1, 2, 3, 4):
            x0, L = M["sec_x"][s], M["sec_L"][s]
            _, pos, a, b = check.best_open(P, x0, x0 + L)
            px, py = (x, y + (s - 1) * step) if not two else (x + ((s - 1) % 2) * (P["W"] / k + 12), y + ((s - 1) // 2) * step)
            for n, v in enumerate(M["x_verticals"]):
                dep = P["D"] if n in (0, 4) else M["yf"]
                c.rect(px + v / k, py, P["t_w"] / k, dep / k, "#777777", None, 0)
            c.line(px, py, px + P["W"] / k, py, 0.25)
            c.rect(px + x0 / k, py + 0.4, L / k, M["yf"] / k - 0.4, LIGHT, None, 0)
            lanes = sorted(set(P["tracks"]))
            for tr, kl in zip(lanes, pos):
                nos = [i + 1 for i, t in enumerate(P["tracks"]) if t == tr]
                yy = py + (370 if tr == P["rear_doors"] else 412) / k
                for j, no in enumerate(nos):
                    dx = lo + j * w if j < kl else hi - (len(nos) - j) * w
                    c.rect(px + dx / k, yy, w / k, 34 / k, BLACK if tr != P["rear_doors"] else WHITE, BLACK, 0.18)
                    if names:
                        c.text(px + (dx + w / 2) / k, py + (P["D"] / k + 3.1 if tr != P["rear_doors"] else M["yf"] / k - 1.2), str(no), 7.5, True, "m")
            c.text(px, py - 1.2, f"Секция {s}: открыто {num(b - a)} из {num(L)}", 8, True)

    def final(self, done):
        P = self.P
        f = self.full("Готовый шкаф: проверка хода и открывания", done, old_doors=[1, 2, 3, 4])
        c = f.c
        for d in self.S["doors"]:
            f.name(sum(d["box"][0]) / 2, d["box"][1][1], 1220, f"Дверь {d['no']}", pt=9)
        c.rect(DX, 1, DW, FH - 2, WHITE, BLACK, 0.3)
        c.line(DX, 6, DX + DW, 6, 0.18)
        c.text(DX + 1.5, 4.6, "Куда сдвинуть двери, вид сверху", 8, True)
        self.open_plans(c, DX + 2.5, 13.5, 50, 27)
        return c
