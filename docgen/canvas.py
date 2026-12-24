"""Drawing sheet: millimetres on paper in, SVG (for Word) and PNG (for phones) out.

Shapes keep their order; texts always go on top. Every dimension takes its number from the distance it
measures, so a label cannot disagree with the drawing. check() reports labels that overlap or leave the sheet.
"""
import math
import re
from pathlib import Path

import pymupdf

PT = 25.4 / 72                                     # one point in mm
FONTS = {}
for _b, _names in ((False, ("arial.ttf", "LiberationSans-Regular.ttf")), (True, ("arialbd.ttf", "LiberationSans-Bold.ttf"))):
    for _dir in ("C:/Windows/Fonts", "/usr/share/fonts/truetype/liberation", "/Library/Fonts"):
        for _n in _names:
            if _b not in FONTS and (Path(_dir) / _n).exists():
                FONTS[_b] = str(Path(_dir) / _n)
_FONT = {b: pymupdf.Font(fontfile=f) for b, f in FONTS.items()}

BLACK, GREY, LIGHT, WHITE = "#000000", "#808080", "#e4e4e4", "#ffffff"


def num(v, d=1):
    """17.5 -> 17,5 ; 710.0 -> 710"""
    s = f"{round(v + 0.0, d):.{d}f}"
    return (s.rstrip("0").rstrip(".") if "." in s else s).replace(".", ",").replace("-", "−")


def text_w(s, pt, bold=False):
    return _FONT[bold].text_length(s, fontsize=pt) * PT


def clip_poly(pts, win):
    """Polygon against a rectangle (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = win
    for ax, lim, keep in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
        out = []
        for i, p in enumerate(pts):
            q = pts[i - 1]
            pin, qin = (p[ax] - lim) * keep >= 0, (q[ax] - lim) * keep >= 0
            if pin != qin:
                t = (lim - q[ax]) / (p[ax] - q[ax])
                out.append((q[0] + t * (p[0] - q[0]), q[1] + t * (p[1] - q[1])))
            if pin:
                out.append(p)
        pts = out
        if not pts:
            return []
    return pts


def clip_seg(a, b, win):
    x0, y0, x1, y1 = win
    t0, t1 = 0.0, 1.0
    d = (b[0] - a[0], b[1] - a[1])
    for p, q in ((-d[0], a[0] - x0), (d[0], x1 - a[0]), (-d[1], a[1] - y0), (d[1], y1 - a[1])):
        if abs(p) < 1e-12:
            if q < 0:
                return None
        else:
            r = q / p
            if p < 0:
                t0 = max(t0, r)
            else:
                t1 = min(t1, r)
    if t0 >= t1:
        return None
    return (a[0] + t0 * d[0], a[1] + t0 * d[1]), (a[0] + t1 * d[0], a[1] + t1 * d[1])


class Canvas:
    def __init__(self, w, h, title="", scale=None):
        self.w, self.h, self.title, self.scale = w, h, title, scale
        self.shapes, self.texts, self.dims = [], [], []
        self.win = None                            # clipping window for the shapes that follow

    # ------------------------------------------------ shapes
    def poly(self, pts, fill=None, stroke=BLACK, w=0.25, dash=None, close=True):
        if self.win:
            if close:
                pts = clip_poly(list(pts), self.win)
            else:
                for a, b in zip(pts, pts[1:]):
                    s = clip_seg(a, b, self.win)
                    if s:
                        self.shapes.append(("poly", list(s), None, stroke, w, dash, False))
                return
            if len(pts) < 3:
                return
        self.shapes.append(("poly", list(pts), fill, stroke, w, dash, close))

    def line(self, x1, y1, x2, y2, w=0.25, stroke=BLACK, dash=None):
        self.poly([(x1, y1), (x2, y2)], None, stroke, w, dash, close=False)

    def rect(self, x, y, w, h, fill=None, stroke=BLACK, lw=0.25, dash=None):
        self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], fill, stroke, lw, dash)

    def circle(self, x, y, r, fill=None, stroke=BLACK, w=0.25, dash=None):
        if self.win and not (self.win[0] <= x <= self.win[2] and self.win[1] <= y <= self.win[3]):
            return
        self.shapes.append(("circle", x, y, r, fill, stroke, w, dash))

    def hatch(self, pts, step=1.4, angle=45, w=0.13, stroke=BLACK, fill=WHITE, outline=0.25):
        """Section hatching of a convex or concave polygon."""
        if self.win:
            pts = clip_poly(list(pts), self.win)
            if len(pts) < 3:
                return
        keep, self.win = self.win, None
        if fill:
            self.poly(pts, fill, None, 0)
        a = math.radians(angle)
        ux, uy = math.cos(a), -math.sin(a)
        nx, ny = -uy, ux
        ds = [p[0] * nx + p[1] * ny for p in pts]
        k = math.ceil(min(ds) / step + 1e-9)
        while k * step < max(ds) - 1e-9:
            d, hits = k * step, []
            for i, p in enumerate(pts):
                q = pts[i - 1]
                dp, dq = p[0] * nx + p[1] * ny - d, q[0] * nx + q[1] * ny - d
                if (dp > 0) != (dq > 0):
                    t = dq / (dq - dp)
                    x, y = q[0] + t * (p[0] - q[0]), q[1] + t * (p[1] - q[1])
                    hits.append((x * ux + y * uy, x, y))
            hits.sort()
            for m, n in zip(hits[::2], hits[1::2]):
                self.line(m[1], m[2], n[1], n[2], w, stroke)
            k += 1
        if outline:
            self.poly(pts, None, stroke, outline)
        self.win = keep

    def arrow(self, x1, y1, x2, y2, w=0.25, size=2.2, stroke=BLACK, both=False):
        a = math.atan2(y2 - y1, x2 - x1)
        self.line(x1, y1, x2 - 0.7 * size * math.cos(a), y2 - 0.7 * size * math.sin(a), w, stroke)
        self.head(x2, y2, a, size, stroke)
        if both:
            self.head(x1, y1, a + math.pi, size, stroke)

    def head(self, x, y, a, size=2.2, fill=BLACK, half=0.17):
        c, s = math.cos(a), math.sin(a)
        self.poly([(x, y), (x - size * c + size * half * s, y - size * s - size * half * c),
                   (x - size * c - size * half * s, y - size * s + size * half * c)], fill, None, 0)

    def block_arrow(self, x1, y1, x2, y2, width=2.6, fill=BLACK, stroke=WHITE):
        """Fat arrow: the direction in which the new part moves."""
        L, a = math.hypot(x2 - x1, y2 - y1), math.atan2(y2 - y1, x2 - x1)
        h, b, t = min(L * 0.55, width * 1.7), width / 2, width
        pts = [(0, -b), (L - h, -b), (L - h, -t), (L, 0), (L - h, t), (L - h, b), (0, b)]
        c, s = math.cos(a), math.sin(a)
        self.poly([(x1 + px * c - py * s, y1 + px * s + py * c) for px, py in pts], fill, stroke, 0.35)

    # ------------------------------------------------ text
    def text(self, x, y, s, pt=8, bold=False, anchor="l", v="base", rot=0, color=BLACK, halo=True, free=False):
        """v: base, mid or top. free=True leaves the label out of the overlap check."""
        s = str(s)
        w, em = text_w(s, pt, bold), pt * PT
        dx = {"l": 0, "m": -w / 2, "r": -w}[anchor]
        dy = {"base": 0, "mid": 0.36 * em, "top": 0.73 * em}[v]
        a = math.radians(rot)
        c, n = math.cos(a), math.sin(a)
        ox, oy = x + dx * c - dy * n, y + dx * n + dy * c
        box = [(ox + px * c - py * n, oy + px * n + py * c)
               for px, py in ((-0.35, -0.80 * em), (w + 0.35, -0.80 * em), (w + 0.35, 0.24 * em), (-0.35, 0.24 * em))]
        self.texts.append({"x": ox, "y": oy, "s": s, "pt": pt, "bold": bold, "rot": rot, "color": color, "halo": halo, "box": box, "free": free})
        return w

    def lines(self, x, y, rows, pt=8, lead=1.25, **k):
        for i, r in enumerate(rows):
            self.text(x, y + i * pt * PT * lead, r, pt, **k)

    def leader(self, x, y, tx, ty, s, pt=8, bold=False, anchor="l", dot=True, w=0.18, lead=1.2):
        """Callout: a thin line from the point (x, y) to a text standing on a shelf at (tx, ty)."""
        rows = s if isinstance(s, (list, tuple)) else [s]
        wide = max(text_w(r, pt, bold) for r in rows)
        x2 = tx + wide if anchor == "l" else tx - wide
        near, far = (tx, x2) if abs(tx - x) <= abs(x2 - x) else (x2, tx)
        self.line(x, y, near, ty, w)
        self.line(near, ty, far, ty, w)
        if dot:
            self.circle(x, y, 0.45, BLACK, None, 0)
        for i, r in enumerate(rows):
            up = len(rows) == 1 or i == 0
            yy = ty - 0.7 if up else ty + (i * lead - 0.25) * pt * PT + 0.35
            self.text(tx, yy, r, pt, bold, anchor=anchor)

    def flag(self, x, y, s, r=2.6, pt=8, fill=WHITE, color=BLACK):
        """Letter in a circle."""
        self.shapes.append(("circle", x, y, r, fill, BLACK, 0.3, None))
        self.text(x, y, s, pt, True, "m", "mid", halo=False, color=color)

    # ------------------------------------------------ dimensions
    def dim(self, x1, y1, x2, y2, off, scale=None, pt=7.5, ext=True, pre="", post="", bold=False, side=0, gap=0.8, w=0.13, real=None, d=1):
        """Dimension between two points on a horizontal or vertical measuring line.

        off: signed distance of the line from the points (down or right is positive).
        real: true length, only where an axonometric axis is shortened."""
        scale = scale or self.scale
        if not scale:
            raise ValueError("a dimension needs the scale of its own view")
        horiz = abs(y1 - y2) < 1e-6 or abs(x1 - x2) > abs(y1 - y2)
        if horiz:
            if x1 > x2:
                x1, y1, x2, y2 = x2, y2, x1, y1
            L = x2 - x1
            yy = (max(y1, y2) if off > 0 else min(y1, y2)) + off
            a, b = (x1, yy), (x2, yy)
            exts = [((x1, y1), a), ((x2, y2), b)]
        else:
            if y1 > y2:
                x1, y1, x2, y2 = x2, y2, x1, y1
            L = y2 - y1
            xx = (max(x1, x2) if off > 0 else min(x1, x2)) + off
            a, b = (xx, y1), (xx, y2)
            exts = [((x1, y1), a), ((x2, y2), b)]
        val = real if real is not None else L * scale
        s = pre + num(val, d) + post
        if ext:
            for p, q in exts:
                d = math.hypot(q[0] - p[0], q[1] - p[1])
                if d > gap:
                    ux, uy = (q[0] - p[0]) / d, (q[1] - p[1]) / d
                    self.line(p[0] + ux * gap, p[1] + uy * gap, q[0] + ux * 1.2, q[1] + uy * 1.2, 0.13)
        tw = text_w(s, pt, bold)
        inside = L >= tw + 1.6 if horiz or side else L >= tw + 1.6
        head = 1.7
        if L > 2.6 * head:
            self.arrow(*a, *b, w, head, both=True)
        else:                                       # short: arrows from outside
            e = 2.6
            if horiz:
                self.line(a[0] - e, a[1], b[0] + e, b[1], w)
                self.head(*a, 0, head)
                self.head(*b, math.pi, head)
            else:
                self.line(a[0], a[1] - e, b[0], b[1] + e, w)
                self.head(*a, math.pi / 2, head)
                self.head(*b, -math.pi / 2, head)
        if horiz:
            if inside:
                self.text((a[0] + b[0]) / 2, a[1] - 0.6, s, pt, bold, "m")
            elif side >= 0:
                self.text(b[0] + 2.8, a[1] - 0.6, s, pt, bold, "l")
            else:
                self.text(a[0] - 2.8, a[1] - 0.6, s, pt, bold, "r")
        else:
            if inside:
                self.text(a[0] - 0.6, (a[1] + b[1]) / 2, s, pt, bold, "m", rot=-90)
            elif side >= 0:
                self.text(a[0] - 0.6, a[1] - 2.9, s, pt, bold, "l", rot=-90)
            else:
                self.text(a[0] - 0.6, b[1] + 2.9, s, pt, bold, "r", rot=-90)
        self.dims.append({"a": a, "b": b, "scale": scale, "s": s, "val": val, "real": real is not None})
        return val

    def ordinate(self, pts, base, horiz, at, scale=None, pt=7.5, min_step=3.1, sign=1, tail=2.2, grey=False):
        """Row of coordinates measured from one base. pts: paper positions along the axis with their feet.

        horiz=True: coordinates along x, labels stand on a row at y=at. Labels are spread so they never touch."""
        scale = scale or self.scale
        rows = sorted(pts, key=lambda p: p[0])
        want = [p[0] for p in rows]
        pos = list(want)
        for _ in range(400):
            moved = False
            for i in range(len(pos) - 1):
                d = pos[i + 1] - pos[i]
                if d < min_step - 1e-6:
                    pos[i] -= (min_step - d) / 2
                    pos[i + 1] += (min_step - d) / 2
                    moved = True
            if not moved:
                break
        for (c, foot), q in zip(rows, pos):
            val = abs(c - base) * scale
            s = num(val)
            kink = at - sign * tail
            if horiz:
                self.line(c, foot, c, kink - sign * tail, 0.13)
                self.line(c, kink - sign * tail, q, kink, 0.13)
                self.line(q, kink, q, at, 0.13)
                self.text(q, at + sign * 0.5, s, pt, anchor="r" if sign > 0 else "l", v="mid", rot=-90)
            else:
                self.line(foot, c, kink - sign * tail, c, 0.13)
                self.line(kink - sign * tail, c, kink, q, 0.13)
                self.line(kink, q, at, q, 0.13)
                self.text(at + sign * 0.5, q, s, pt, anchor="l" if sign > 0 else "r", v="mid")
            self.dims.append({"a": (base, 0) if horiz else (0, base), "b": (c, 0) if horiz else (0, c), "scale": scale, "s": s, "val": val, "real": False})

    # ------------------------------------------------ checks
    def check(self):
        bad = []
        for t in self.texts:
            if t["free"]:
                continue
            for x, y in t["box"]:
                if x < -0.05 or y < -0.05 or x > self.w + 0.05 or y > self.h + 0.05:
                    bad.append(f"outside the sheet: «{t['s']}»")
                    break
        live = [t for t in self.texts if not t["free"]]
        for i, a in enumerate(live):
            for b in live[i + 1:]:
                if _hit(a["box"], b["box"]):
                    bad.append(f"overlap: «{a['s']}» and «{b['s']}»")
        for t in self.texts:
            if t["pt"] < 7:
                bad.append(f"too small ({t['pt']} pt): «{t['s']}»")
        return bad

    # ------------------------------------------------ output
    def svg(self):
        k = 10                                      # units of 0.1 mm: Word rounds very small type
        f = lambda v: f"{v * k:.2f}".rstrip("0").rstrip(".") if abs(v) > 1e-9 else "0"
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}mm" height="{self.h}mm" viewBox="0 0 {f(self.w)} {f(self.h)}">',
               f'<rect x="0" y="0" width="{f(self.w)}" height="{f(self.h)}" fill="#ffffff"/>']

        def paint(fill, stroke, w, dash):
            s = f' fill="{fill or "none"}"'
            if stroke and w:
                s += f' stroke="{stroke}" stroke-width="{f(w)}" stroke-linejoin="round" stroke-linecap="butt"'
                if dash:
                    s += f' stroke-dasharray="{" ".join(f(d) for d in dash)}"'
            return s
        for s in self.shapes:
            if s[0] == "poly":
                _, pts, fill, stroke, w, dash, close = s
                d = "M" + "L".join(f"{f(x)} {f(y)}" for x, y in pts) + ("Z" if close else "")
                out.append(f'<path d="{d}"{paint(fill, stroke, w, dash)}/>')
            else:
                _, x, y, r, fill, stroke, w, dash = s
                out.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(r)}"{paint(fill, stroke, w, dash)}/>')
        for t in self.texts:
            if t["halo"]:
                d = "M" + "L".join(f"{f(x)} {f(y)}" for x, y in t["box"]) + "Z"
                out.append(f'<path d="{d}" fill="#ffffff"/>')
        for t in self.texts:
            b = ' font-weight="bold"' if t["bold"] else ""
            a = math.radians(t["rot"] or 0)
            # Word draws Cyrillic letters a little wide and then sets the comma where it should have been, on top of the last letter.
            # Text with such punctuation is therefore written word by word, every word and every mark at its own place.
            by_word = re.search(r"\w[,.:;]+(\s|$)", t["s"])
            for m in re.finditer(r"[,.:;]+(?=\s|$)|\S+?(?=[,.:;]*(?:\s|$))" if by_word else r".+", t["s"]):
                esc = m[0].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                w = text_w(t["s"][:m.start()], t["pt"], t["bold"]) if m.start() else 0
                x, y = t["x"] + w * math.cos(a), t["y"] + w * math.sin(a)
                r = f' transform="rotate({t["rot"]} {f(x)} {f(y)})"' if t["rot"] else ""
                out.append(f'<text x="{f(x)}" y="{f(y)}" font-family="Arial, Liberation Sans, sans-serif" font-size="{f(t["pt"] * PT)}"{b}{r} fill="{t["color"]}">{esc}</text>')
        for d in self.dims:                         # for verify.py: what was measured, where, at which scale
            out.append(f'<!--dim {d["a"][0]:.4f} {d["a"][1]:.4f} {d["b"][0]:.4f} {d["b"][1]:.4f} {d["scale"]} {int(d["real"])} {d["s"]}-->')
        return "\n".join(out) + "\n</svg>\n"

    def png(self, dpi=200):
        doc = pymupdf.open()
        m = 1 / PT
        page = doc.new_page(width=self.w * m, height=self.h * m)
        col = lambda c: None if not c else tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
        P = lambda p: pymupdf.Point(p[0] * m, p[1] * m)

        def finish(sh, fill, stroke, w, dash, close):
            sh.finish(fill=col(fill), color=col(stroke) if w else None, width=w * m if stroke else 0, closePath=close, lineJoin=1,
                      dashes=("[" + " ".join(f"{d * m:.2f}" for d in dash) + "] 0") if dash else None)
        sh = page.new_shape()
        for s in self.shapes:
            if s[0] == "poly":
                _, pts, fill, stroke, w, dash, close = s
                sh.draw_polyline([P(p) for p in pts])
                finish(sh, fill, stroke, w, dash, close)
            else:
                _, x, y, r, fill, stroke, w, dash = s
                sh.draw_circle(P((x, y)), r * m)
                finish(sh, fill, stroke, w, dash, True)
        for t in self.texts:
            if t["halo"]:
                sh.draw_polyline([P(p) for p in t["box"]])
                sh.finish(fill=(1, 1, 1), color=None, width=0, closePath=True)
        sh.commit()
        for t in self.texts:
            o = P((t["x"], t["y"]))
            page.insert_text(o, t["s"], fontsize=t["pt"], fontname="ab" if t["bold"] else "ar", fontfile=FONTS[t["bold"]], color=col(t["color"]),
                             morph=(o, pymupdf.Matrix(-t["rot"])) if t["rot"] else None)
        return page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY).tobytes("png")


def _hit(a, b):
    """Two rectangles, possibly rotated, share more than a hair."""
    for poly in (a, b):
        for i in range(4):
            ex, ey = poly[i][0] - poly[i - 1][0], poly[i][1] - poly[i - 1][1]
            n = math.hypot(ex, ey) or 1
            nx, ny = -ey / n, ex / n
            pa = [x * nx + y * ny for x, y in a]
            pb = [x * nx + y * ny for x, y in b]
            if min(max(pa), max(pb)) - max(min(pa), min(pb)) < 0.12:
                return False
    return True
