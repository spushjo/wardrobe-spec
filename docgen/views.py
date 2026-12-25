"""General drawings: front view, sections, plan, enlarged joints, site check, safety, loads, outlines of the parts."""
import math

from canvas import BLACK, GREY, LIGHT, WHITE, Canvas, num, text_w
from scene import Axo, Flat, bracket_solids, build, check, walls

W0 = 176


class Views:
    def __init__(self, S, figs):
        self.S, self.P, self.M, self.F, self.by = S, S["P"], S["M"], figs, S["byid"]
        self.yf = self.M["yf"]
        self.ver = ["Б-01", "С-01", "С-02", "С-03", "Б-02"]
        self.track_step = "…"                      # number of the step that sets the bottom track

    def body(self, kinds=("vertical", "shelf", "support", "back")):
        return [(i["box"], "old") for i in self.M["inst"] if i["place"] in kinds or (i["place"].startswith("strip") and "strip" in kinds)]

    def front(self, c, k, ox, oy, rods=True, wall=60, clothes=False, hatch=0):
        o = Flat(c, self.S, "front", k, ox, oy, 0, 0)
        o.boxes(self.body(("vertical", "shelf", "support", "back", "strip")) + walls(self.P, wall, 40), self.yf - 100, hatch)
        if rods:
            for r in self.M["rods"]:
                c.poly(o.quad(r["box"]), "#777777", BLACK, 0.2)
        if clothes:
            P = self.P
            for r in self.M["rods"]:
                x, z = r["x"], r["box"][2][0]
                top, w = z - P["hook_h"], P["hanger_w"] / 2
                c.line(*o.p(x, z), *o.p(x, top + 30), 0.25)
                low = top - P["garment_L"] + 150
                c.poly([o.p(x, top + 30), o.p(x + w, top - 60), o.p(x + w - 20, low), o.p(x - w + 20, low), o.p(x - w, top - 60)], WHITE, BLACK, 0.25)
        return o

    # ------------------------------------------------ page 1
    def overview(self):
        P, M = self.P, self.M
        c = Canvas(W0, 124, "Общий вид: секции без дверей и шкаф с закрытыми дверями")
        o = self.front(c, 25, 10, 106, clothes=True)
        for s in (1, 2, 3, 4):
            x = M["sec_x"][s] + M["sec_L"][s] / 2
            c.text(*o.p(x, P["H"] - 170), f"Секция {s}", 9.5, True, "m", "mid")
            c.text(*o.p(x, P["H"] - 330), "антресоль", 7.5, False, "m", "mid")
            if s < 3:
                c.text(*o.p(x, 1810), "одежда, сумки", 7.5, False, "m", "mid")
                c.text(*o.p(M["sec_x"][s] + 177, 810), "книги,", 7.5, False, "m", "mid")
                c.text(*o.p(M["sec_x"][s] + 535, 810), "банки", 7.5, False, "m", "mid")
            else:
                c.text(*o.p(x, 1330), "штанга", 7.5, False, "m", "mid")
                c.text(*o.p(x, 640), "сумки, обувь", 7.5, False, "m", "mid")
        o.dim((0, -60), (P["W"], -60), 6, pt=9, bold=True)
        o.dim((P["W"], 0), (P["W"], P["H"]), 6, pt=9, bold=True)
        # closed doors
        k = 50
        ox, oy = 121.5, 60
        q = Flat(c, self.S, "front", k, ox, oy, 0, 0)
        c.rect(ox, oy - P["H"] / k, P["W"] / k, P["H"] / k, WHITE, BLACK, 0.35)
        for d in sorted(self.S["doors"], key=lambda d: d["lane"]):
            b = d["box"]
            c.poly(q.quad(b), WHITE, BLACK, 0.3)
            for h in (1, 2):
                z = b[2][0] + (b[2][1] - b[2][0]) * h / 3
                c.line(*q.p(b[0][0] + 26, z), *q.p(b[0][1] - 26, z), 0.18)
            c.text(*q.p(sum(b[0]) / 2, 1230), str(d["no"]), 10, True, "m", "mid")
        c.poly(q.quad(([P["t_w"], P["W"] - P["t_d"]], None, M["tracks"]["top"][2])), "#777777", BLACK, 0.2)
        c.text(ox, oy - P["H"] / k - 2, "Двери закрыты", 9, True)
        c.text(ox, oy + 4.5, "двери 1 и 3 — дальние, 2 и 4 — ближние", 7.5)
        # plan
        y = 74
        c.text(ox, y, "Вид сверху", 9, True)
        q = Flat(c, self.S, "top", k, ox, y + 3, 0, 0)
        for u in self.ver:
            c.poly(q.quad(self.by[u]["box"]), "#777777", None, 0)
        c.line(*q.p(0, 0), *q.p(P["W"], 0), 0.5)
        c.line(*q.p(0, -20), *q.p(0, P["D"] + 60), 0.5)
        for d in self.S["doors"]:
            c.poly(q.quad(d["box"]), BLACK if d["lane"] else WHITE, BLACK, 0.18)
        q.dim((P["W"], 0), (P["W"], P["D"]), 2.2, pt=8, side=0)
        c.arrow(ox + P["W"] / k + 0.5, y + 21, ox + P["W"] / k - 12, y + 21, 0.45, 2.8)
        c.text(ox + P["W"] / k - 13, y + 22, "вход в квартиру справа", 8, anchor="r")
        c.lines(ox, y + 30, ["Крепится к левой бетонной стене,", "к полу, потолку и задней стене.", "Днища и крышки нет: снизу пол,", "сверху потолок."], 8.5)
        return c

    # ------------------------------------------------ general views
    def front_dims(self):
        P, M = self.P, self.M
        c = Canvas(W0, 164, "Вид спереди без дверей, размеры и номера деталей")
        o = self.front(c, 20, 23, 139)
        left, right = M["shelves"][1], M["shelves"][4]
        tk = M["tk"]

        def chain(sh, x, off):
            z = 0
            for no, zz in sh:
                o.dim((x, z), (x, zz), off, pt=8, ext=False)
                z = zz + tk[no]
            o.dim((x, z), (x, P["H"]), off, pt=8, ext=False)
            for zz in [0] + [v for no, u in sh for v in (u, u + tk[no])] + [P["H"]]:
                a = o.p(x, zz)
                c.line(a[0] + (0.6 if off > 0 else -0.6), a[1], a[0] + off + (1 if off > 0 else -1), a[1], 0.1)
        chain(left, 0, -6)
        chain(right, P["W"], 6)
        o.dim((0, 0), (0, P["H"]), -13, pt=9, bold=True)
        # heights of the shelf undersides from the floor
        o.dim((P["W"], 0), (P["W"], M["shelves"][4][2][1]), 12.5, pt=8)
        # widths
        x = 0
        for u in self.ver:
            b = self.by[u]["box"][0]
            if b[0] > x:
                o.dim((x, -65), (b[0], -65), 12, pt=9)
            x = b[1]
        o.dim((0, -65), (P["W"], -65), 18, pt=9, bold=True)
        xs = M["sec_x"][1]
        b = self.by["П-06/1.1"]["box"][0]
        o.dim((xs, 75), (b[0], 75), 1e-9, pt=8, ext=False)
        o.dim((b[1], 75), (xs + P["L_left"], 75), 1e-9, pt=8, ext=False)
        self.numbers(c, o)
        for x, a in ((self.cut_x(1), "А"), (self.cut_x(3), "Б")):      # section planes, seen from the left
            for y, up in ((o.p(0, P["H"] + 60)[1] - 0.8, -1), (o.p(0, -60)[1] + 0.8, 1)):
                u = o.p(x, 0)[0]
                c.line(u, y, u, y + up * 4.2, 0.6)
                c.arrow(u, y + up * 3.2, u + 4.6, y + up * 3.2, 0.25, 2)
                c.text(u + 5.4, y + up * 3.2, a, 10, True, "l", "mid")
        return c

    def numbers(self, c, o, small=False):
        """Part number beside every part of the front view."""
        P, M, tk = self.P, self.M, self.M["tk"]
        for s in (1, 2, 3, 4):
            x0, L = M["sec_x"][s], M["sec_L"][s]
            for k, (no, zz) in enumerate(M["shelves"][s], 1):
                rib = [i for i in M["inst"] if i["place"] == f"strip:{no}/{s}.{k}"]
                up = any(i["box"][2][0] >= zz + 1 for i in rib)
                c.text(*o.p(x0 + L * (0.27 if s < 3 else 0.25), zz + tk[no] + (112 if up else 40)), no, 8, True, "m", "mid")
                if rib:
                    c.text(*o.p(x0 + L * (0.73 if s < 3 else 0.75), min(i["box"][2][0] for i in rib) - 38), rib[0]["no"], 7.5, False, "m", "mid")
                if s < 3 and k <= 3:
                    sb = self.by[f"{'П-06' if k == 1 else 'П-07'}/{s}.{k}"]["box"]
                    c.text(*o.p(sb[0][1] + 75, (sb[2][0] + sb[2][1]) / 2 + 45), "П-06" if k == 1 else "П-07", 7.5, False, "m", "mid")
            c.text(*o.p(x0 + L / 2, P["H"] - 130), f"Секция {s}", 9, True, "m", "mid")
            c.text(*o.p(x0 + L / 2, P["H"] - 230), f"З-0{s}" if small else f"задняя стенка З-0{s}", 7.5, False, "m", "mid")
        for r in M["rods"]:
            c.leader(*o.p(r["x"] - 10, r["box"][2][0] + 20), o.p(r["x"] - 60, 0)[0], o.p(0, r["box"][2][0] - 110)[1], "Ш-01", 8, True, anchor="r")
        for u in self.ver:
            x = sum(self.by[u]["box"][0]) / 2
            c.text(o.p(x, 0)[0], o.p(0, P["H"] + 60)[1] - 1.6, u, 9, True, "m")

    def key(self):
        """Small front view for the workshop: which part stands where."""
        c = Canvas(W0, 93, "Где какая деталь стоит")
        self.numbers(c, self.front(c, 30, 45, 89.5), True)
        return c

    def cut_x(self, s):
        """Section planes: А–А left of the centre supports, Б–Б through the rod."""
        return self.M["sec_x"][1] + 120 if s == 1 else self.M["rods"][0]["x"]

    def sections(self):
        P, M = self.P, self.M
        c = Canvas(W0, 156, "Разрезы А–А и Б–Б, вид слева")
        for n, (s, title, ox) in enumerate(((1, "А–А, секция 1 (2 — так же)", 14), (3, "Б–Б, секция 3 (4 — так же)", 101))):
            x = self.cut_x(s)
            win = (ox - 5, 14, ox + 27.5, 146)
            o = Flat(c, self.S, "left", 20, ox, 142, 0, 0, win)
            items = self.body(("shelf", "back", "strip", "support")) + [(self.by["С-01" if s == 1 else "С-03"]["box"], "old")]
            o.boxes(items + walls(P, 70), x, 0, far=M["sec_x"][s] + M["sec_L"][s] + 8)
            c.win = win
            for d in (0, 1):
                dd = next(q for q in self.S["doors"] if q["lane"] == d)["box"]
                c.poly(o.quad(dd), WHITE, BLACK, 0.3)
            c.win = None
            self.F.track_top(o)
            self.F.track_bottom(o)
            if s == 3:
                self.F.rod_side(o, M["rods"][0])
            c.text(ox - 5, 8.5, title, 9.5, True)
            o.dim((0, -70), (P["D"], -70), 6.5, pt=9, bold=True)
            z = 0
            for no, u in M["shelves"][s]:
                o.dim((P["D"], z), (P["D"], u), 6, pt=8, ext=False)
                z = u + M["tk"][no]
            o.dim((P["D"], z), (P["D"], P["H"]), 6, pt=8, ext=False)
            for u in [0] + [v for no, w in M["shelves"][s] for v in (w, w + M["tk"][no])] + [P["H"]]:
                a = o.p(P["D"], u)
                c.line(a[0] + 0.6, a[1], a[0] + 7, a[1], 0.1)
            o.dim((P["D"], 0), (P["D"], P["H"]), 12, pt=9, bold=True)
            tx = o.p(P["D"], 0)[0] + 17
            fr = P["H"] - P["track_top_h"] - M["shelves"][s][-1][1] - M["tk"][M["shelves"][s][-1][0]]
            strip = [i for i in M["inst"] if i["place"] == f"strip:П-04/{s}.3" and i["box"][2][0] > M["shelves"][s][-1][1]] if s == 3 else []
            up = fr - (strip[0]["box"][2][1] - strip[0]["box"][2][0]) if strip else fr
            c.leader(*o.p(P["D"] - 60, P["H"] - 20), tx, 22, ["верхняя направляющая", f"{num(P['track_top_d'])} × {num(P['track_top_h'])}, Н-01"], 8)
            c.leader(*o.p(self.yf - 30, P["H"] - P["track_top_h"] - up / 2), tx, 33, ["в свету спереди:", f"{num(up)} над " + ("ребром" if strip else "полкой")], 8)
            d0 = next(q for q in self.S["doors"] if q["lane"] == 0)["box"]
            c.leader(*o.p(d0[1][0] + 17, 1130), tx, o.p(0, 1130)[1], ["двери-купе"], 8)
            if s == 1:
                st = [i for i in M["inst"] if i["place"] == "strip:П-02/1.4"]
                c.leader(*o.p(st[1]["box"][1][1], st[1]["box"][2][0] + 20), tx, o.p(0, 1290)[1], ["рёбра Ц-01"], 8)
                c.leader(*o.p(200, 500), tx, o.p(0, 480)[1], ["средняя опора", "П-06, П-07"], 8)
            else:
                c.leader(*o.p(150, M["rods"][0]["box"][2][0] + 20), tx, o.p(0, 1700)[1], ["штанга Ш-01"], 8)
                st = [i for i in M["inst"] if i["place"] == "strip:П-05/3.2"]
                c.leader(*o.p(sum(st[0]["box"][1]) / 2, st[0]["box"][2][0] + 20), tx, o.p(0, 760)[1], ["ребро Ц-02"], 8)
            c.leader(*o.p(P["D"] - 45, 6), tx, o.p(0, 60)[1], ["нижняя направляющая", f"{num(P['track_bot_d'])} × {num(P['track_bot_h'])}, Н-02"], 8)
        return c

    def plan(self):
        P, M = self.P, self.M
        c = Canvas(W0, 159, "План и слои по глубине")
        c.text(0.5, 5, "План на высоте 1500, двери закрыты", 9.5, True)
        c.text(W0 - 0.5, 5, "1:15", 8, anchor="r")
        k, ox, oy = 15, 2, 17
        o = Flat(c, self.S, "top", k, ox, oy, 0, 0)
        items = [i for i in self.body(("vertical", "back"))]
        c.hatch([(ox - 1.8, oy - 3), (ox + P["W"] / k + 0.5, oy - 3), (ox + P["W"] / k + 0.5, oy), (ox, oy), (ox, oy + P["D"] / k + 4), (ox - 1.8, oy + P["D"] / k + 4)], 1.5, stroke=GREY, w=0.1)
        for b, _ in items:
            c.poly(o.quad(b), "#5a5a5a", BLACK, 0.1)
        for d in self.S["doors"]:
            c.poly(o.quad(d["box"]), LIGHT if d["lane"] else WHITE, BLACK, 0.3)
        for r in M["rods"]:
            c.poly(o.quad(r["box"]), WHITE, BLACK, 0.25, (1.5, 0.8))
            c.text(*o.p(r["x"], 90), "Ш-01", 7.5, False, "m", "mid")
        for d in self.S["doors"]:
            c.leader(*o.p(sum(d["box"][0]) / 2, sum(d["box"][1]) / 2), o.p(sum(d["box"][0]) / 2, 0)[0] + 4, oy + P["D"] / k + 6.5, f"дверь {d['no']}", 8, True)
        x = 0
        for u in self.ver:
            b = self.by[u]["box"][0]
            if b[0] > x:
                o.dim((x, 235), (b[0], 235), 1e-9, pt=9, ext=False)
            x = b[1]
            c.text(o.p(sum(b) / 2, 0)[0] + (0 if 0 < b[0] < 2500 else 1.9 if b[0] == 0 else -3.2), oy - 4, u, 8, True, "m")
        d1 = self.S["doors"][0]["box"]
        o.dim((0, P["D"]), (P["W"], P["D"]), 19, pt=9, bold=True)
        o.dim((d1[0][0], P["D"]), (d1[0][1], P["D"]), 12.5, pt=8, pre="дверь ")
        # right end enlarged
        y = 82
        c.text(0.5, y, "Правый край, вид сверху", 9.5, True)
        c.text(85.5, y, "1:7,5", 8, anchor="r")
        win = (0.3, y + 3, 86, y + 72)
        o = Flat(c, self.S, "top", 7.5, 58, y + 9, 2584, 0, win)
        o.boxes([(b, "old") for b, _ in self.body(("vertical", "back"))] + [([(1500, 2640), (-60, 0), (0, 2460)], "wall")], 1500, 1.2)
        c.win = win
        for d in self.S["doors"]:
            c.poly(o.quad(d["box"]), LIGHT if d["lane"] else WHITE, BLACK, 0.35)
        c.win = None
        c.text(*o.p(2584 - 210, 200), "секция 4", 8.5, False, "m", "mid")
        c.text(*o.p(2584 + 8, P["D"] + 32), "Б-02", 8.5, True, "m", "mid")
        d4 = self.S["doors"][3]["box"]
        c.text(*o.p(2584 - 200, sum(d4[1]) / 2), "дверь 4, ближняя", 7.5, False, "m", "mid")
        o.dim((2600, 0), (2600, P["D"]), 9, pt=8, bold=True)
        o.dim((2600, self.yf), (2600, P["D"]), 3.5, pt=8)
        # layers of the depth
        c.text(94, y, "Слои по глубине, от стены вперёд", 9.5, True)
        rows = [("ХДФ", P["t_hdf"]), ("полки, стойки, опоры", P["B_shelf"]), ("зона дверей", P["door_zone"])]
        x, yy = 96.5, y + 20
        for (nm, v), fill in zip(rows, ("#5a5a5a", WHITE, LIGHT)):
            w = v / 6
            c.rect(x, yy, w, 14, fill, BLACK, 0.3)
            if v > 50:
                c.text(x + w / 2, yy + 7, nm, 8, False, "m", "mid", halo=False)
            c.dim(x, yy + 14, x + w, yy + 14, 5, 6, pt=9, side=-1)
            x += w
        c.dim(96.5, yy + 14, x, yy + 14, 11, 6, pt=9, bold=True)
        c.leader(96.75, yy + 1, 100, yy - 5, "задняя стенка ХДФ", 8)
        c.text(W0 - 0.5, y, "1:6", 8, anchor="r")
        c.lines(94, yy + 34, [f"В зоне дверей — верхняя направляющая {num(P['track_top_d'])} мм", f"и запас {num(P['track_reserve'])} мм. Боковины Б-01 и Б-02 идут на всю",
                             f"глубину {num(P['D'])} мм, стойки и полки — на {num(P['B_shelf'])} мм."], 8.5)
        return c

    def nodes(self):
        """Enlarged joints: wall, ceiling, tracks, rod."""
        P, M, F = self.P, self.M, self.F
        c = Canvas(W0, 226, "Узлы: крепление к стене, потолок, направляющие, штанга")

        def frame(i, title, sc, h=110, note=0):
            x, y = (i % 2) * 90, (i // 2) * 114
            c.rect(x, y + 0.3, 86, h, WHITE, BLACK, 0.3)
            c.line(x, y + 6.3, x + 86, y + 6.3, 0.18)
            c.text(x + 1.5, y + 4.6, title, 9, True)
            c.text(x + 84.5, y + 4.6, sc, 8, anchor="r")
            if note:                                   # the text stands below the drawing, not on it
                c.line(x, y + 0.3 + h - note, x + 86, y + 0.3 + h - note, 0.18)
            return x, y, (x, y + 6.3, x + 86, y + 0.3 + h - note)

        # 1 wall
        x, y, win = frame(0, "Узел 1. Б-01 к бетонной стене", "1:2", note=18.5)
        zc = P["pad"] + P["an_h"][1]
        o = Flat(c, self.S, "front", 2, x + 64, y + 52, 16, zc, win)
        items = [(self.by["Б-01"]["box"], "old")]
        o.boxes(items + walls(P), P["an_y"][1], 1.6)
        p, d = (16, P["an_y"][1], zc), (-1, 0, 0)
        o._along(p, d, [(0, P["an_d"] / 2), (P["an_h2"], P["an_d"] / 2)], WHITE, 0.13)
        o._along(p, d, [(0, P["an_d"] / 2), (P["an_L"], P["an_d"] / 2)], LIGHT, 0.25)
        o.screw(p, d, P["an_L"] + 3, 2.6, 5.6)
        o.axis(p, d, -10, P["an_h2"] + 6)
        o.dim((16 - P["an_h2"], zc - 5), (16, zc - 5), 9, pt=9, pre="отверстие не менее ")
        o.dim((16 - P["an_L"], zc + 5), (16, zc + 5), -7, pt=9, pre="дюбель ")
        o.dim((0, zc - 42), (16, zc - 42), 8, pt=9, side=-1)
        c.text(*o.p(8, zc + 66), "Б-01", 9, True, "m", "mid", rot=-90)
        c.text(x + 4, y + 14, "бетон", 9)
        c.leader(*o.p(17, zc + 2), x + 68, y + 30, "заглушка", 8.5)
        c.lines(x + 3, y + 96.5, [f"Если стена завалена, между панелью и стеной у каждого", f"дюбеля ставят прокладку до {num(P['packer_max'])} мм. В бетоне остаётся", f"не менее {num(P['an_embed'])} мм дюбеля. Дюбель DuoXpand {num(P['an_d'])}×{num(P['an_L'])}, стена —", f"бетон толщиной от {num(P['an_wall_min'])} мм."], 8)
        # 2 ceiling
        x, y, win = frame(1, "Узел 2. Стойка к потолку", "1:2", note=15)
        b = self.by["С-01"]["box"]
        yc = self.yf - P["fix_floor_y"][0]
        o = Flat(c, self.S, "front", 2, x + 30, y + 40, b[0][1], P["H"], win)
        o.boxes([(b, "old")] + walls(P), yc, 1.6)
        for br in M["brackets"]:
            if br["host1"] == "С-01" and br["kind"] == "ceiling" and abs(br["c"][1] - yc) < 5:
                o.bracket(br)
        top = b[2][1]
        o.dim((b[0][0], top), (b[0][0], P["H"]), -6, pt=9, side=-1)
        c.text(*o.p(b[0][0] + 8, top - 90), "С-01", 9, True, "m", "mid", rot=-90)
        c.text(x + 4, y + 14, "потолок, бетон", 9)
        c.leader(*o.p(b[0][1] + 2, P["H"] - 15), x + 50, y + 62, f"саморез 3,5×{num(P['scr_L'])}", 8.5)
        c.leader(*o.p(b[0][1] + 15, P["H"] + 26), x + 50, y + 26, [f"дюбель {P['br_an_d']}×{P['br_an_L']},", f"шуруп {P['br_an_scr_d']}×{P['br_an_scr_L']}"], 8.5)
        o.dim((b[0][1], P["H"] - 26), (b[0][1] + P["br_hole"], P["H"] - 26), 8, pt=9, side=1)
        c.lines(x + 3, y + 100, [f"Зазор {num(P['gap_top'])} мм нужен, чтобы панель встала под потолок.", f"Уголки — в {num(P['fix_floor_y'][0])} и {num(P['fix_floor_y'][1])} мм от переднего края стойки.", "У пола узел такой же, под панелью подкладка."], 8)
        # 3 tracks
        x, y, win = frame(2, "Узел 3. Направляющие, вид слева", "1:2")
        t = M["tracks"]
        ym = (t["top"][1][0] + t["top"][1][1]) / 2
        wt = (x, y + 6.3, x + 86, y + 53)
        o = Flat(c, self.S, "left", 2, x + 36, y + 17, ym, P["H"], wt)
        o.boxes(walls(P), 1000, 1.6)
        F.track_top(o)
        F.door_side(o, 0)
        F.door_side(o, 1)
        c.win = wt
        c.line(*o.p(P["D"], P["H"] - P["gap_top"]), *o.p(P["D"], 0), 0.4)
        c.line(*o.p(self.yf, P["H"] - P["gap_top"]), *o.p(self.yf, 0), 0.3, GREY)
        c.win = None
        o.dim((t["top"][1][0], P["H"] - 45), (t["top"][1][1], P["H"] - 45), 4, pt=9)
        o.dim((self.yf, P["H"] - 40), (t["top"][1][0], P["H"] - 40), 14, pt=9, side=-1)
        o.dim((t["top"][1][1], P["H"] - 40), (P["D"], P["H"] - 40), 14, pt=9, side=1)
        c.text(x + 62, y + 47, "кромка Б-02", 8)
        c.leader(*o.p(t["top"][1][1] - 0.7, P["H"] - 20), x + 64, y + 24, "Н-01", 9, True)
        wb = (x, y + 55, x + 86, y + 110.3)
        o = Flat(c, self.S, "left", 2, x + 36, y + 92, ym, 0, wb)
        o.boxes(walls(P), 1000, 1.6)
        F.track_bottom(o)
        F.door_side(o, 0)
        F.door_side(o, 1)
        c.win = wb
        c.line(*o.p(P["D"], 400), *o.p(P["D"], 0), 0.4)
        c.win = None
        d0, d1 = (next(q for q in self.S["doors"] if q["lane"] == i)["box"][1] for i in (0, 1))
        c.text(o.p(sum(d0) / 2, 0)[0], y + 62, "дальняя", 8, False, "m")
        c.text(o.p(sum(d1) / 2, 0)[0], y + 67, "ближняя", 8, False, "m")
        o.dim((t["bottom"][1][0], 0), (t["bottom"][1][1], 0), 6, pt=9)
        c.leader(*o.p(t["bottom"][1][1] - 3, 2), x + 64, y + 86, "Н-02", 9, True)
        c.text(x + 3, y + 107.5, f"Н-02 ставят по отвесу двери, см. шаг {self.track_step}", 8)
        c.line(x, y + 54, x + 86, y + 54, 0.18)
        # 4 rod
        x, y, win = frame(3, "Узел 4. Выдвижная штанга, вид слева", "1:5", note=18.5)
        r = M["rods"][0]
        uid = r["shelf"]
        b = self.by[uid]["box"]
        o = Flat(c, self.S, "left", 5, x + 8, y + 40, 0, b[2][0], win)
        ids = F.group(uid)
        o.boxes([(self.by[i]["box"], "old", -45) for i in ids] + [(self.by["З-03"]["box"], "old")] + walls(P), r["x"], 1.4)
        F.rod_side(o, r)
        o.dim((r["box"][1][0], r["box"][2][0]), (r["box"][1][1], r["box"][2][0]), 7, pt=9, pre="до ")
        o.dim((r["box"][1][1], r["box"][2][0]), (b[1][1], r["box"][2][0]), 14, pt=9, side=-1)
        c.text(*o.p(150, b[2][1] + 14), "П-04", 9, True)
        fr = [self.by[i]["box"] for i in ids[1:]]
        c.leader(*o.p(sum(fr[0][1]) / 2, fr[0][2][0] + 15), x + 14, y + 74, "Ц-02 сзади", 8.5)
        c.leader(*o.p(sum(fr[1][1]) / 2, fr[1][2][1] - 12), x + 45, y + 17, "Ц-02 спереди, сверху", 8.5)
        o.dim((b[1][1], fr[1][2][0]), (b[1][1], fr[1][2][1]), 5, pt=9)
        c.lines(x + 3, y + 96.5, ["Форма штанги условная. Крепят саморезами снизу по", f"отверстиям самой штанги, в плиту не глубже {num(P['scr_L'] - P['br_t'])} мм.", f"На штангу — не более {num(P['q_rod'])} кг или меньше, если так", "указано в паспорте штанги."], 8)
        return c

    # ------------------------------------------------ site check, safety
    def site_points(self):
        P, M = self.P, self.M
        c = Canvas(W0, 84, "Где измерять: точки на полу и потолке, ширина")
        k, ox, oy = 25, 10, 12
        c.text(0.5, 5, "Вид сверху: точки а и б", 9, True)
        c.hatch([(ox - 5, oy - 4), (ox + P["W"] / k + 14, oy - 4), (ox + P["W"] / k + 14, oy), (ox, oy), (ox, oy + 26), (ox - 5, oy + 26)], 1.7, stroke=GREY, w=0.1)
        c.rect(ox, oy, P["W"] / k, P["D"] / k, None, BLACK, 0.3, (2, 1))
        xs = [sum(self.by[u]["box"][0]) / 2 for u in self.ver]
        for x in xs:
            for y in (30, 410):
                c.circle(ox + x / k, oy + y / k, 0.9, BLACK, None, 0)
        for i, x in enumerate(xs):
            c.text(ox + x / k + (2.2 if i < 4 else -2.2), oy + 10.4, f"т. {i + 1}", 8.5, True, "l" if i < 4 else "r")
        c.ordinate([(ox + x / k, oy + 19) for x in xs], ox, True, oy + 30, k, 8.5, sign=1)
        c.text(ox + P["W"] / k + 3, oy + 36, "от левой стены, мм", 8)
        # height at one point
        bx, by = 139, 48
        c.text(128, 5, "В каждой точке", 9, True)
        c.line(bx - 6, 12, bx + 30, 12, 0.6)
        c.line(bx - 6, by, bx + 30, by, 0.6)
        c.line(bx - 6, 32, bx + 30, 32, 0.4, BLACK, (5, 1, 0.8, 1))
        c.arrow(bx + 4, 32, bx + 4, 12, 0.3, 2.4, both=True)
        c.arrow(bx + 4, 32, bx + 4, by, 0.3, 2.4, both=True)
        c.text(bx + 6, 23.5, "б — вверх до потолка", 8.5)
        c.text(bx + 6, 41.5, "а — вниз до пола", 8.5)
        c.text(bx + 30, 30.8, "луч лазера", 7.5, anchor="r")
        # width
        c.text(0.5, 58, "Ширина: от отвеса у левой стены до первого препятствия справа, на трёх высотах и двух глубинах", 9, True)
        y0 = 66
        c.hatch([(ox - 5, y0 - 3), (ox, y0 - 3), (ox, y0 + 14), (ox - 5, y0 + 14)], 1.7, stroke=GREY, w=0.1)
        xr = ox + P["width_need"] / k + 1.5
        c.hatch([(xr, y0 - 3), (xr + 8, y0 - 3), (xr + 8, y0 + 14), (xr, y0 + 14)], 1.7, stroke=GREY, w=0.1)
        c.arrow(ox, y0 + 1.5, xr, y0 + 1.5, 0.35, 2.6, both=True)
        c.text((ox + xr) / 2, y0 + 0.6, f"не менее {num(P['width_need'])}", 9.5, True, "m")
        c.rect(ox, y0 + 5, P["W"] / k, 5, WHITE, BLACK, 0.3)
        c.text(ox + P["W"] / k / 2, y0 + 8.7, f"шкаф {num(P['W'])}", 8.5, anchor="m", halo=False)
        c.text(xr + 10, y0 + 4, "угол, наличник,", 8)
        c.text(xr + 10, y0 + 7.4, "открытая дверь", 8)
        return c

    def safety_lift(self):
        """Raising a panel: allowed and forbidden way."""
        P = self.P
        c = Canvas(W0, 66, "Подъём высоких панелей: как можно и как нельзя")
        k = 50
        real = P["H_vert"] + 2 * P["e_thin"]
        for i, (title, t, ok) in enumerate((("Можно: плашмя, через нижний торец", P["t_w"], True), ("Нельзя: с ребра, через длинную кромку", P["D"], False))):
            x = i * 90
            c.rect(x, 0.3, 86, 65, WHITE, BLACK, 0.3)
            c.text(x + 2, 5.2, title, 9, True)
            y0, y1 = 61, 61 - P["H"] / k
            c.line(x + 2, y0, x + 84, y0, 0.5)
            c.line(x + 2, y1, x + 84, y1, 0.5)
            px = x + 12
            a = math.radians(64 if ok else 79.6)
            ca, sa, L, T = math.cos(a), math.sin(a), real / k, max(t / k, 0.7)
            if ok:
                c.poly([(px, y0), (px + L, y0), (px + L, y0 - T), (px, y0 - T)], WHITE, GREY, 0.18, (1.6, 1))
                c.poly([(px, y0), (px + L * ca, y0 - L * sa), (px + L * ca - T * sa, y0 - L * sa - T * ca), (px - T * sa, y0 - T * ca)], LIGHT, BLACK, 0.45)
            else:
                q = [(px + 6, y0), (px + 6 + L * ca, y0 - L * sa), (px + 6 + L * ca - T * sa, y0 - L * sa - T * ca), (px + 6 - T * sa, y0 - T * ca)]
                c.poly(q, LIGHT, BLACK, 0.45)
                c.line(q[0][0], q[0][1], q[2][0], q[2][1], 0.3, BLACK, (1.5, 1))
                cx, cy = q[2][0], y1
                c.line(cx - 2.4, cy - 2.4, cx + 2.4, cy + 2.4, 0.8)
                c.line(cx - 2.4, cy + 2.4, cx + 2.4, cy - 2.4, 0.8)
            dg = math.hypot(real, t)
            c.lines(x + 46, 22 if ok else 26, [f"диагональ {num(dg, 0)} мм,", f"потолок {num(P['H'])} мм:", f"запас {num(P['H'] - dg, 0)} мм" if ok else f"не хватает {num(dg - P['H'], 0)} мм"], 9)
        return c

    def loads(self):
        """Front view with the allowed load of every shelf, for the client."""
        P, M = self.P, self.M
        c = Canvas(W0, 108, "Допустимая нагрузка на полки, антресоль и штанги")
        o = self.front(c, 25, 36, 104, wall=40)
        q = {"П-01": P["q_p01"], "П-02": P["q_p02"], "П-03": P["q_p03"], "П-04": P["q_p04"], "П-05": P["q_p05"]}
        for s in (1, 2, 3, 4):
            x0, L = M["sec_x"][s], M["sec_L"][s]
            for k, (no, zz) in enumerate(M["shelves"][s], 1):
                top = zz + M["tk"][no]
                lift = 170 if no == "П-04" else 95
                xx = x0 + L / 2 if not (no == "П-01" and k < 3) else x0 + L * 0.25
                c.text(*o.p(xx, top + lift), f"{num(q[no])} кг", 11, True, "m", "mid")
        for r in M["rods"]:
            c.text(*o.p(r["x"], r["box"][2][0] - 110), "штанга", 8, False, "m", "mid")
            c.text(*o.p(r["x"], r["box"][2][0] - 230), f"{num(P['q_rod'])} кг", 11, True, "m", "mid")
            c.text(*o.p(r["x"], 120), "обувь", 8, False, "m", "mid")
        c.text(33, o.p(0, P["H"] - P["H"] * 0.1)[1], "антресоль", 8.5, anchor="r")
        for s, t in ((1, "Секция 1"), (2, "Секция 2"), (3, "Секция 3"), (4, "Секция 4")):
            c.text(*o.p(M["sec_x"][s] + M["sec_L"][s] / 2, P["H"] - 60), t, 8, False, "m", "mid")
        c.lines(146, 40, ["на каждую", "полку, если", "груз лежит", "ровно по", "всей полке"], 8.5)
        return c

    def open_row(self):
        """Four small plans: where to push the doors to open a section."""
        P, M = self.P, self.M
        k, c = 64, Canvas(W0, 19, "Куда сдвинуть двери, чтобы открыть секцию, вид сверху")
        lo, hi, w = P["t_w"], P["t_w"] + P["L_open"], P["door_w"]
        for s in (1, 2, 3, 4):
            x0, L = M["sec_x"][s], M["sec_L"][s]
            _, pos, a, b = check.best_open(P, x0, x0 + L)
            px, py = 0.8 + (s - 1) * (P["W"] / k + 4.2), 5.5
            c.text(px, py - 1.6, f"Секция {s}", 8.5, True)
            for n, v in enumerate(M["x_verticals"]):
                c.rect(px + v / k, py, P["t_w"] / k, (P["D"] if n in (0, 4) else M["yf"]) / k, "#777777", None, 0)
            c.rect(px + x0 / k, py + 0.3, L / k, M["yf"] / k - 0.3, LIGHT, None, 0)
            c.line(px, py, px + P["W"] / k, py, 0.3)
            for tr, kl in zip(sorted(set(P["tracks"])), pos):
                nos = [i + 1 for i, t in enumerate(P["tracks"]) if t == tr]
                rear = tr == P["rear_doors"]
                for j, no in enumerate(nos):
                    dx = lo + j * w if j < kl else hi - (len(nos) - j) * w
                    c.rect(px + dx / k, py + (366 if rear else 410) / k, w / k, 36 / k, WHITE if rear else BLACK, BLACK, 0.18)
                    c.text(px + (dx + w / 2) / k, py + (P["D"] / k + 3.2 if not rear else M["yf"] / k - 1.0), str(no), 8, True, "m")
        return c

    def legend(self):
        """What the lines and signs of the step drawings mean."""
        c = Canvas(W0, 17, "Условные обозначения на рисунках")
        c.rect(0.5, 2, 14, 5, WHITE, GREY, 0.13)
        c.text(17, 5.8, "тонкая серая линия — уже собрано", 8.5)
        c.rect(0.5, 10, 14, 5, LIGHT, BLACK, 0.45)
        c.text(17, 13.8, "толстая чёрная линия — деталь этого шага", 8.5)
        c.block_arrow(90, 4.5, 102, 4.5, 2.4)
        c.text(105, 5.8, "куда двигать деталь", 8.5)
        for x in (92, 96, 100):
            c.circle(x, 12.5, 0.75, BLACK, WHITE, 0.2)
        c.text(105, 13.8, "места крепежа", 8.5)
        return c

    # ------------------------------------------------ outlines for the parts list
    def outline(self, no, w=34, h=13.5):
        """Small outline of a part, own scale, true proportions, with its holes."""
        q = self.M["parts"][no]
        c = Canvas(w, h, f"Контур детали {no}")
        if not q["W"]:
            return self.profile(no, w, h)
        L, Wd = q["L"], q["W"]
        k = max(L / (w - 2), Wd / (h - 2))
        a, b = L / k, max(Wd / k, 0.6)
        x, y = (w - a) / 2, (h - b) / 2
        dec = "ЛДСП декор" in q["material"]
        c.rect(x, y, a, b, LIGHT if dec else WHITE, BLACK, 0.35)
        up = build.kind_of(no) == "up"               # right face up, bottom end on the left: the front edge is on top
        Y = (lambda w_: y + w_ / k) if up else (lambda w_: y + b - w_ / k)
        if q["edges"].get("перед"):
            ye = y + 0.35 if up else y + b - 0.35
            c.line(x, ye, x + a, ye, 0.6)
        for hh in q["holes"]:
            if hh["dir"][1] == "T":
                c.circle(x + hh["p"][0] / k, Y(hh["p"][1]), 0.42 if hh["dia"] > 5 else 0.3, BLACK, None, 0)
            elif hh["dir"][1] == "L":
                X, yh = x + hh["p"][0] / k, Y(hh["p"][1])
                c.line(X, yh, X - 2.4, yh, 0.3, BLACK, (0.7, 0.4))
            else:
                X = x + hh["p"][0] / k
                c.line(X, y, X, y + 1.6, 0.3)
        return c

    def door_outline(self, w=34, h=12):
        """Door lying on its side, with its two rails."""
        P, c = self.P, Canvas(w, h, "Контур двери")
        k = max(P["door_h"] / (w - 2), P["door_w"] / (h - 1.5))
        a, b = P["door_h"] / k, P["door_w"] / k
        x, y = (w - a) / 2, (h - b) / 2
        c.rect(x, y, a, b, LIGHT, BLACK, 0.4)
        for i in (1, 2):
            c.line(x + a * i / 3, y, x + a * i / 3, y + b, 0.3)
        return c

    def profile(self, no, w, h):
        c = Canvas(w, h, f"Контур детали {no}")
        q = self.M["parts"][no]
        L = q["L"]
        k = 2600 / (w - 2)
        a = L / k
        x, y = (w - a) / 2, h / 2
        t = {"Д-02": 1.4, "Д-06": 1.4, "Д-03": 1.0, "Д-04": 2.4, "Д-05": 1.2, "Н-01": 2.4, "Н-02": 0.8}[no]
        c.rect(x, y - t / 2, a, t, WHITE, BLACK, 0.35)
        if t > 1.1:
            c.line(x, y, x + a, y, 0.13)
        return c
