"""The wardrobe from model/build.py, ready to be looked at: axonometric, front, side and top views.

Room axes as in SPEC.md: X to the right from the left wall, Y forward from the rear wall, Z up from the floor.
"""
import json
import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "model"))
import build  # noqa: E402
import check  # noqa: E402

from canvas import BLACK, GREY, LIGHT, WHITE, clip_poly, num  # noqa: E402,F401

K = 0.5 * math.sqrt(0.5)                            # ГОСТ 2.317 frontal dimetric view: depth at half scale, 45 degrees


def load():
    """Model, parameters and joints. Stops when check.py finds a fault."""
    R, M, P, cases = check.run()
    if R.fails:
        raise SystemExit("model/check.py fails, no documents are made:\n  " + "\n  ".join(R.fails))
    raw = json.loads((ROOT / "model" / "params.json").read_text(encoding="utf-8"))
    for group in raw["documents"].values():
        if isinstance(group, dict):
            for name, e in group.items():
                if name in P:
                    raise SystemExit(f"params.json: '{name}' is defined twice")
                P[name] = e["value"]
                P["_meta"][name] = e
    holes = check.world_holes(M)
    screws, building = check.bracket_screws(M, P)
    sh = [i for i in M["inst"] if i["place"] == "shelf"]
    paired, unused, pins, sup = check.check_joints(check.Report(), M, P, holes, screws, sh)
    S = {"R": R, "M": M, "P": P, "cases": cases, "holes": holes, "screws": screws, "building": building, "paired": paired,
         "unused": unused, "pins": pins, "sup": sup, "raw": raw, "byid": {i["id"]: i for i in M["inst"]}}
    S["doors"] = door_boxes(M, P)
    S["door_kg"] = check.check_doors(check.Report(), M, P)
    return S


def door_boxes(M, P):
    """Closed doors, left to right. Height above the floor is drawn, not dimensioned: the rollers set it."""
    n, w = P["n_doors"], P["door_w"]
    step = (P["L_open"] - w) / (n - 1)
    y0, y1 = M["tracks"]["top"][1]
    half = (y1 - y0) / 2
    out = []
    for i in range(n):
        lane = 0 if P["tracks"][i] == P["rear_doors"] else 1
        ya = y0 + lane * half + (half - P["prof_d"]) / 2
        x = P["t_w"] + i * step
        out.append({"id": f"Дверь {i + 1}", "no": i + 1, "lane": lane, "box": [(x, x + w), (ya, ya + P["prof_d"]), (15, 15 + P["door_h"])]})
    return out


def bracket_solids(S, k):
    return check.bracket_boxes(S["M"]["brackets"][k], S["P"])


# ---------------------------------------------------------------- axonometric view

class Axo:
    def __init__(self, c, S, scale, ox, oy):
        self.c, self.S, self.P, self.scale, self.ox, self.oy = c, S, S["P"], scale, ox, oy

    def pt(self, x, y, z):
        d = K * (self.P["D"] - y)
        return self.ox + (x + d) / self.scale, self.oy - (z + d) / self.scale

    def room(self, x1=None, wall=90, light=0.13):
        """Left wall and floor cut at the front plane; the rear wall as a thin outline."""
        c, P, s = self.c, self.P, self.scale
        x1 = x1 or P["W"] + 60
        back = [self.pt(0, 0, 0), self.pt(x1, 0, 0), self.pt(x1, 0, P["H"]), self.pt(0, 0, P["H"])]
        c.poly(back, None, GREY, light)
        a, b = self.pt(0, P["D"], 0), self.pt(x1, P["D"], 0)
        c.poly([a, b, back[1], back[0]], None, GREY, light)
        top = self.pt(0, P["D"], P["H"])
        c.poly([a, top, back[3], back[0]], None, GREY, light)
        t = wall / s
        c.hatch([(a[0] - t, top[1]), (a[0], top[1]), (a[0], a[1] + 1.6), (a[0] - t, a[1] + 1.6)], 1.3, w=0.1, stroke=GREY, outline=0.13)
        c.hatch([(a[0], a[1]), (b[0], b[1]), (b[0], b[1] + 1.6), (a[0], a[1] + 1.6)], 1.3, w=0.1, stroke=GREY, outline=0.13)

    def boxes(self, items):
        """items: (box, style). Styles: old, new, ghost, metal. Drawn from the back to the front."""
        n = len(items)
        before = [[] for _ in range(n)]
        count = [0] * n
        e = 1e-6
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                a, b = items[i][0], items[j][0]
                # a hides b: a starts beyond b on some axis and is not wholly behind b on any
                if all(a[k][1] > b[k][0] + e for k in range(3)) and any(a[k][0] >= b[k][1] - e for k in range(3)):
                    before[j].append(i)
                    count[i] += 1
        ready = [i for i in range(n) if not count[i]]
        order = []
        while ready:
            i = ready.pop()
            order.append(i)
            for j in before[i]:
                count[j] -= 1
                if not count[j]:
                    ready.append(j)
        order += [i for i in range(n) if i not in set(order)]
        for i in order:
            self.box(*items[i])

    def box(self, b, style):
        (x0, x1), (y0, y1), (z0, z1) = b
        p = self.pt
        right = [p(x1, y1, z0), p(x1, y0, z0), p(x1, y0, z1), p(x1, y1, z1)]
        front = [p(x0, y1, z0), p(x1, y1, z0), p(x1, y1, z1), p(x0, y1, z1)]
        top = [p(x0, y1, z1), p(x1, y1, z1), p(x1, y0, z1), p(x0, y0, z1)]
        look = {"old": (WHITE, WHITE, WHITE, GREY, 0.13), "new": (LIGHT, WHITE, "#f2f2f2", BLACK, 0.45),
                "metal": (BLACK, BLACK, BLACK, BLACK, 0.2), "ghost": (None, None, None, GREY, 0.18)}[style]
        for f, fill in ((right, look[0]), (top, look[2]), (front, look[1])):
            self.c.poly(f, fill, look[3], look[4], (1.6, 1.0) if style == "ghost" else None)

    def move(self, a, b, width=2.4):
        self.c.block_arrow(*self.pt(*a), *self.pt(*b), width)


# ---------------------------------------------------------------- flat views and sections

AX = {"front": (0, 2, 1), "left": (1, 2, 0), "top": (0, 1, 2)}      # paper across, paper up/down, depth


class Flat:
    """front: from the room; left: from the left wall towards the entrance, so the front edge is on the right; top: from above, front edge below."""

    def __init__(self, c, S, view, scale, ox, oy, u0=0, v0=0, win=None):
        self.c, self.S, self.P, self.view, self.scale = c, S, S["P"], view, scale
        self.ox, self.oy, self.u0, self.v0, self.win = ox, oy, u0, v0, win

    def p(self, u, v):
        s = 1 if self.view == "top" else -1
        return self.ox + (u - self.u0) / self.scale, self.oy + s * (v - self.v0) / self.scale

    def uv(self, w):
        a, b, _ = AX[self.view]
        return w[a], w[b]

    def dim(self, a, b, off, **k):
        """Dimension between two room points of this view, at this view's scale."""
        return self.c.dim(*self.p(*a), *self.p(*b), off, self.scale, **k)

    def quad(self, box):
        a, b, _ = AX[self.view]
        (u0, u1), (v0, v1) = box[a], box[b]
        return [self.p(u0, v0), self.p(u1, v0), self.p(u1, v1), self.p(u0, v1)]

    def boxes(self, items, cut, hatch=1.4, lw=0.25, thin=0.13, far=None):
        """items: (box, kind[, angle]). Boxes that contain the cutting plane are hatched, those behind it are outlined."""
        d = AX[self.view][2]
        self.c.win = self.win
        if self.view == "left":                      # the eye is at a smaller x: what lies behind the cut has a larger one
            back = [i for i in items if i[0][d][0] >= cut - 1e-9 and (far is None or i[0][d][0] < far)]
            back.sort(key=lambda i: -i[0][d][0])
        else:
            back = [i for i in items if i[0][d][1] <= cut + 1e-9 and (far is None or i[0][d][1] > far)]
            back.sort(key=lambda i: i[0][d][1])
        for it in back:
            self.c.poly(self.quad(it[0]), WHITE, BLACK if it[1] == "new" else GREY, thin if it[1] != "new" else 0.4)
        for it in items:
            if it[0][d][0] < cut - 1e-9 and it[0][d][1] > cut + 1e-9:
                self.solid(it, hatch, lw)
        self.c.win = None

    def solid(self, it, hatch, lw):
        q, kind = self.quad(it[0]), it[1]
        ang = it[2] if len(it) > 2 else 45
        if kind == "wall":
            hh = (hatch or 1.0) * 1.5
            self.c.hatch(q, hh, 45, 0.13, GREY, WHITE, 0)
            self.c.hatch(q, hh, -45, 0.13, GREY, None, lw)
        elif kind == "metal":
            self.c.poly(q, BLACK, BLACK, 0.1)
        elif kind == "frame":
            self.c.poly(q, WHITE, BLACK, lw)
        elif hatch:
            self.c.hatch(q, hatch, ang, 0.13, BLACK, LIGHT if kind == "new" else WHITE, 0.45 if kind == "new" else lw)
        else:
            self.c.poly(q, "#5a5a5a" if kind != "new" else BLACK, BLACK, 0.1)

    # fasteners: drawn along their axis, true size
    def _along(self, p, d, prof, fill=WHITE, w=0.18):
        """prof: (distance along the axis, radius); mirrored about the axis."""
        a, b = self.uv(p)
        da, db = self.uv(d)
        if abs(da) + abs(db) < 0.5:
            return
        na, nb = -db, da
        up = [self.p(a + t * da + r * na, b + t * db + r * nb) for t, r in prof]
        dn = [self.p(a + t * da - r * na, b + t * db - r * nb) for t, r in reversed(prof)]
        self.c.win = self.win
        self.c.poly(up + dn, fill, BLACK, w)
        self.c.win = None

    def axis(self, p, d, t0, t1):
        a, b = self.uv(p)
        da, db = self.uv(d)
        self.c.win = self.win
        self.c.line(*self.p(a + t0 * da, b + t0 * db), *self.p(a + t1 * da, b + t1 * db), 0.13, BLACK, (3, 0.7, 0.5, 0.7))
        self.c.win = None

    def confirmat(self, h):
        P = self.P
        L, core, sh = P["cf_L"], P["cf_core"] / 2, P["cf_shank"] / 2
        thread, t = [], h["thick"] - 3
        while t < L - 4:
            thread += [(t, core), (t + 1.2, sh), (t + 2.4, core)]
            t += 3
        self._along(h["p"], h["d"], [(0, P["cf_head"] / 2), (1, P["cf_head"] / 2), (3.6, sh), (h["thick"] - 3.2, sh)] + thread + [(L - 3, core), (L, 0.4)])
        self.axis(h["p"], h["d"], -5, L + 4)

    def pin(self, h):
        """In its hole with the pocket: the collar, 1 thick, lies on the bottom of the pocket."""
        P = self.P
        r, R, t = P["pin_d"] / 2, P["pin_head"] / 2, P["pin_head_t"]
        self._along(h["p"], h["d"], [(0, R), (t, R), (t, r), (h["depth"], r)], WHITE, 0.13)
        self._along(h["p"], h["d"], [(-P["pin_out"], r), (t - 1, r), (t - 1, R - 0.5), (t, R - 0.5), (t, r), (t + 7.5, r)], "#777777")

    def screw(self, p, d, L, r, head, fill=WHITE):
        prof, t = [(-0.2, head), (0.3, head), (head - r + 0.3, r)], head - r + 0.8
        while t < L - 3:
            prof += [(t, r * 0.7), (t + 0.8, r), (t + 1.6, r * 0.7)]
            t += 2
        self._along(p, d, prof + [(L - 2.5, r * 0.7), (L, 0.2)], fill)

    def bracket(self, b, anchor=True):
        """Corner bracket with its screws; b is an entry of M['brackets']."""
        P = self.P
        for bx in check.bracket_boxes(b, P):
            self.c.win = self.win
            self.c.poly(self.quad(bx), BLACK, BLACK, 0.1)
            self.c.win = None
        for host, d, n in ((b["host1"], b["d1"], b["n1"]), (b["host2"], b["d2"], b["n2"])):
            q = check.add(check.add(b["c"], d, P["br_hole"]), n, P["br_t"])
            inward = build.neg(n)
            if host in self.S["byid"]:
                self.screw(q, inward, P["scr_L"], P["scr_d"] / 2, 3.4)
            elif anchor:
                s, r = check.add(q, inward, P["br_t"]), P["br_an_d"] / 2
                self._along(s, inward, [(0, r), (P["br_an_h"], r)], WHITE, 0.13)
                self._along(s, inward, [(0, r), (P["br_an_L"], r)], "#e6e6e6")
                self.screw(q, inward, P["br_an_scr_L"], P["br_an_scr_d"] / 2, 5.7)


def walls(P, t=140, ext=400):
    """Building around the wardrobe as boxes."""
    W, D, H = P["W"], P["D"], P["H"]
    return [([(-t, 0), (-t, D + 400), (-t, H + t)], "wall"), ([(0, W + ext), (-t, 0), (0, H)], "wall"),
            ([(0, W + ext), (-t, D + 400), (-t, 0)], "wall"), ([(0, W + ext), (-t, D + 400), (H, H + t)], "wall")]
