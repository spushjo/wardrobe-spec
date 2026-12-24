"""One drawing per assembly step: the whole wardrobe 1:25 on the left, enlarged joints on the right."""
from canvas import BLACK, GREY, WHITE, Canvas, num, text_w
from scene import Axo, Flat, walls, check, bracket_solids

FW, FH = 176, 119                                    # sheet of a step drawing, mm
DX, DW = 118.5, 57.0                                 # column of details


class Step:
    """Drawing of one step. done: parts that already stand; new: parts of this step."""

    def __init__(self, S, title, done, new, new_br=(), old_br=(), extra_old=(), extra_new=(), ghost=(), scale=25):
        self.S, self.P, self.M = S, S["P"], S["M"]
        self.c = c = Canvas(FW, FH, title)
        self.a = a = Axo(c, S, scale, 5.2, 110.2)
        a.room()
        by = S["byid"]
        items = [(by[i]["box"], "ghost" if i in ghost else "old") for i in done] + [(by[i]["box"], "new") for i in new]
        for ks, st in ((old_br, "old"), (new_br, "metal")):
            for k in ks:
                items += [(b, st) for b in bracket_solids(S, k)]
        items += [(b, "old") for b in extra_old] + [(b, "new") for b in extra_new]
        a.boxes(items)
        self.nd = 0
        for i in done:                               # names of the standing panels, under the floor line
            if by[i]["place"] == "vertical":
                x = sum(by[i]["box"][0]) / 2
                c.text(a.pt(x, self.P["D"], 0)[0], a.oy + 4.4, i, 7, anchor="m", color="#555555")
        self.new = new

    def name(self, x, y, z, s, dx=0, dy=0, pt=9, anchor="m"):
        """Part number set at a point of the room."""
        u, v = self.a.pt(x, y, z)
        self.c.text(u + dx, v + dy, s, pt, True, anchor, "mid")

    def note(self, x, y, z, tx, ty, s, bold=False, anchor="l", pt=8):
        self.c.leader(*self.a.pt(x, y, z), tx, ty, s, pt, bold, anchor)

    def dots(self, pts, r=0.62):
        for p in pts:
            self.c.circle(*self.a.pt(*p), r, BLACK, WHITE, 0.2)

    def zdim(self, x, z0, z1, off=0, y=None, pt=7.5, pre=""):
        y = self.P["D"] if y is None else y
        (u, v0), (_, v1) = self.a.pt(x, y, z0), self.a.pt(x, y, z1)
        self.c.dim(u, v0, u, v1, off or 1e-9, self.a.scale, pt, ext=bool(off), pre=pre)

    def xdim(self, x0, x1, z, off=0, y=None, pt=7.5, pre=""):
        y = self.P["D"] if y is None else y
        (u0, v), (u1, _) = self.a.pt(x0, y, z), self.a.pt(x1, y, z)
        self.c.dim(u0, v, u1, v, off or 1e-9, self.a.scale, pt, ext=bool(off), pre=pre)

    # ---------------------------------------------- details
    def detail(self, title, view, scale, u, v, cut, h=None, y=None, anchor=(0.5, 0.5), items=None, far=None, hatch=1.4, w=None, x=None,
               pins=True, brackets=True, cfs=True, state=None, anchor_dowels=True):
        """Section in a frame. (u, v): room point placed at the fraction `anchor` of the frame."""
        c, S = self.c, self.S
        w = w or DW
        x = DX if x is None else x
        n = 2
        h = h or (FH - 2) / n - 1.5
        y = 1 + self.nd * (h + 3) if y is None else y
        self.nd += 1
        top = y + 5
        win = (x, top, x + w, y + h)
        c.rect(x, y, w, h, WHITE, None, 0)
        o = Flat(c, S, view, scale, x + anchor[0] * w, top + anchor[1] * (h - 5), u, v, win)
        by = S["byid"]
        state = state if state is not None else self.state()
        if items is None:
            items = []
            for i in state:
                b = by[i]
                items.append((b["box"], "new" if i in self.new else "old", 45 if b["place"] in ("vertical", "support") else -45))
        d = {"front": 1, "right": 0, "top": 2}[view]
        o.boxes(items + walls(self.P), cut, hatch, far=far)
        near = 14
        if cfs:
            for hh in S["paired"]:
                if hh["inst"]["id"] in state and hh["mate"]["inst"]["id"] in state and abs(hh["p"][d] - cut) < near:
                    o.confirmat(hh)
        if pins:
            for hh in S["pins"]:
                if hh["inst"]["id"] in state and abs(hh["p"][d] - cut) < near:
                    o.pin(hh)
        if brackets:
            for k, b in enumerate(self.M["brackets"]):
                hosts = [q for q in (b["host1"], b["host2"]) if q in by]
                if all(q in state for q in hosts) and abs(b["c"][d] - cut) < near:
                    o.bracket(b, anchor_dowels)
        c.rect(x, y, w, h, None, BLACK, 0.3)
        c.line(x, top, x + w, top, 0.18)
        c.text(x + 1.5, y + 3.6, title, 8, True, halo=False)
        c.text(x + w - 1.5, y + 3.6, f"1:{num(scale)}", 7.5, anchor="r", halo=False)
        return o

    def state(self):
        return self._state

    def fin(self):
        return self.c
