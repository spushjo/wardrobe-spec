"""Builds «Модель шкафа.html»: the wardrobe in 3D, one file that works without a network.

    pip install pymupdf
    python docgen/model3d.py              writes out/Модель шкафа.html
    python docgen/model3d.py --data FILE  writes only the data of the page, as JSON

Geometry comes from model/build.py, joints from model/check.py, step texts from steps.py: the same StepBook that writes
«Инструкция по сборке». The page itself (docgen/viewer/) holds no sizes. Nothing is written while model/check.py fails.
Every fastener is given to the step that puts it in; the build stops when a step's count differs from its text.
Check the result with docgen/verify3d.py.
"""
import base64
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import assembly  # noqa: E402
import doorsteps  # noqa: E402
import estimate  # noqa: E402
import scene  # noqa: E402
import stepfigs  # noqa: E402
import steps  # noqa: E402
from canvas import num  # noqa: E402
from scene import build, check  # noqa: E402
from steps import BR, BRF, CF, DOW, DOWB, PIN, SCR  # noqa: E402

ONE = 2                                                  # the door that the page puts together step by step: all four are alike, this one hangs in front
STAND = 700                                              # how far in front of the wardrobe a finished door is looked over

VIEWER = Path(__file__).resolve().parent / "viewer"
TARGET = scene.ROOT / "out" / "Модель шкафа.html"
FIX = ("floor", "ceiling", "rear")


def r3(v):
    """Numbers short, tuples as lists."""
    if isinstance(v, (list, tuple)):
        return [r3(x) for x in v]
    if isinstance(v, float):
        v = round(v, 3)
        return int(v) if v == int(v) else v
    return v


class Book(steps.StepBook):
    """The steps of the instruction, plus what stands before and after each of them."""

    def add(self, *a, new=(), **k):
        before = list(self.done)
        super().add(*a, new=new, **k)
        self.steps[-1].update(new=list(new), before=before)


class Probe(scene.Flat):
    """Takes the outlines that the printed drawings use, instead of drawing them."""

    def __init__(self, S):
        self.S, self.P, self.win, self.c, self.got = S, S["P"], None, self, []

    def p(self, u, v):
        return [u, v]

    def poly(self, pts, *_, **__):
        self.got.append(r3(pts))

    def _along(self, p, d, prof, *_, **__):
        self.got.append(r3(prof))

    def axis(self, *_):
        pass

    def take(self, draw, *a):
        self.got = []
        draw(*a)
        return self.got


# ---------------------------------------------------------------- fasteners

def fasteners(S, F, B):
    """Every fastener with its place in the room, the parts it joins and the step that puts it in."""
    M, P, by = S["M"], S["P"], S["byid"]
    out = []

    def put(kind, step, p, d, hosts, **more):
        out.append({"kind": kind, "step": step, "p": r3(p), "d": r3(d), "hosts": hosts, **more})

    step_of = {i: s["no"] for s in B.steps for i in s["new"]}
    pinned = set()
    boards, building = S["screws"], S["building"]
    for s in B.steps:
        no, before, now, fast = s["no"], set(s["before"]), set(s["before"]) | set(s["new"]), s["fast"]
        n0 = len(out)
        for h in S["paired"]:
            a, b = h["inst"]["id"], h["mate"]["inst"]["id"]
            if not h["mate"]["inst"]["place"].startswith("strip") and {a, b} <= now and not {a, b} <= before:
                put(CF, no, h["p"], h["d"], [a, b])
        ks = [k for k in F.br_of(now, ("shelf", "foot")) if k not in F.br_of(before, ("shelf", "foot"))]
        if fast.get(BRF):
            uid = [i for i in s["before"] if by[i]["place"] == "vertical"][-1]
            ks += [k for k, b in enumerate(M["brackets"]) if b["host1"] == uid and b["kind"] in FIX]
        for k in ks:
            b = M["brackets"][k]
            hosts = [h for h in (b["host1"], b["host2"]) if h in by]
            put(BRF if b["kind"] in FIX else BR, no, b["c"], build.neg(b["n1"]), hosts, d1=list(b["d1"]), d2=list(b["d2"]), to=b["host2"])
            for q in boards:
                if q["br"] is b:
                    put(SCR, no, check.add(q["p"], q["d"], -P["br_t"]), q["d"], [q["inst"]["id"]], of=hosts)
            for q in building:
                if q["br"] is b:
                    put(DOW, no, q["p"], q["d"], hosts, to=b["host2"])
        if fast.get(PIN):
            host = next(i for i in s["before"] if i not in pinned and any(h["inst"]["id"] == i for h in S["pins"]))
            pinned.add(host)
            for h in S["pins"]:
                if h["inst"]["id"] == host:
                    shelf = next(i["id"] for i in M["inst"] if i["place"] == "shelf" and abs(i["box"][0][0] - h["p"][0]) < 0.6
                                 and abs(i["box"][2][0] - h["p"][2] - P["pin_off"]) < 0.3)
                    put(PIN, no, h["p"], h["d"], [host], shelf=shelf)
        if fast.get(DOWB):
            for h in S["holes"]:
                if h["kind"] == "anchor":
                    put(DOWB, no, h["p"], h["d"], [h["inst"]["id"]], to="левая стена")
        if fast.get("cap"):
            for hs in F.cap_groups().values():
                for h in hs:
                    put("cap", no, h["p"], h["d"], [h["inst"]["id"]])
        if fast.get("capb"):
            for h in S["holes"]:
                if h["kind"] == "anchor":
                    put("capb", no, h["p"], h["d"], [h["inst"]["id"]])
        if fast.get("rodscr"):
            for r in M["rods"]:
                for p in r["screws"]:
                    put("rodscr", no, check.add(p, (0, 0, 1), -P["br_t"]), (0, 0, 1), [r["id"], r["shelf"]])
        if fast.get("stop"):
            for d in S["doors"]:
                (x0, x1), lane = d["box"][0], F.lanes()[d["lane"]]
                left = d["no"] <= P["n_doors"] / 2
                put("stop", no, (x0 + 70 if left else x1 - 70, lane, M["tracks"]["bottom"][2][1] / 2), (1 if left else -1, 0, 0), ["Н-02"])
        if fast.get("stopu"):
            y0, y1 = M["tracks"]["top"][1]
            n = P["n_doors"] // 2
            for d in S["doors"]:
                if d["no"] in (n, n + 1):                  # the middle doors
                    x = d["box"][0][0] + 70 if d["no"] == n else d["box"][0][1] - 70
                    put("stopu", no, (x, y0 + (y1 - y0) * (0.25 if d["lane"] == 0 else 0.75), P["H"] - 6), (1, 0, 0), ["Н-01"])
        if fast.get("clip"):
            frame = [(k, q) for k, q in enumerate(door_pieces(S)) if q["no"] in ("Д-02", "Д-06")]
            for d in S["doors"]:
                for k, q in frame:
                    left = q["box"][0][0] == 0
                    for z in (d["box"][2][0] + 14, d["box"][2][1] - 14):
                        put("clip", no, (d["box"][0][0 if left else 1], sum(d["box"][1]) / 2, z), (1 if left else -1, 0, 0), [f"Дверь {d['no']}/{k}"])
        got = Counter(f["kind"] for f in out[n0:])
        want = Counter({k: v for k, v in fast.items() if k != "rod"})
        if got != want:
            raise SystemExit(f"step {no}: the text counts {dict(want)}, the model has {dict(got)}")
        if s["title"].startswith("Верхняя направляющая"):
            y0, y1 = M["tracks"]["top"][1]
            for i, x in enumerate(F.track_points()):
                put("trackdow", no, (P["t_w"] + x, y0 + (y1 - y0) * (0.25 if i % 2 == 0 else 0.75), P["H"] - 1.4), (0, 0, 1), ["Н-01"], to="потолок")
    leaf_fasteners(S, put)
    # ribs come from the workshop already screwed on
    for h in S["paired"]:
        if h["mate"]["inst"]["place"].startswith("strip"):
            a, b = h["inst"]["id"], h["mate"]["inst"]["id"]
            put(CF, step_of[a], h["p"], h["d"], [a, b], shop=True)
    total = Counter(f["kind"] for f in out)
    if total[CF] != B.want[CF] + B.shop_cf:
        raise SystemExit("конфирматы: the page does not hold as many as the hardware list")
    return out


# ---------------------------------------------------------------- words for the part card

def where_is(i, M):
    """Place of one piece, in words."""
    uid, no, place = i["id"], i["no"], i["place"]
    fixed = {"Б-01": "слева, к бетонной стене", "Б-02": "справа, со стороны входа", "С-01": "между секциями 1 и 2", "С-02": "между секциями 2 и 3", "С-03": "между секциями 3 и 4"}
    if uid in fixed:
        return fixed[uid]
    if place == "back":
        return f"секция {no[-1]}, к задней стене"
    s, k = uid.split("/")[1][0], int(uid.split("/")[1][2])
    top = len(M["shelves"][int(s)])
    level = "антресоль" if k == top else f"полка {k}" if int(s) < 3 else {1: "нижняя полка", 2: "верхняя полка"}[k]
    if place == "shelf":
        return f"секция {s}, {level}"
    if place == "support":
        return f"секция {s}, " + ("на полу, под полкой 1" if k == 1 else f"между полками {k - 1} и {k}")
    shelf = next(j for j in M["inst"] if j["id"] == place[6:])
    y = sum(i["box"][1]) / 2 - sum(shelf["box"][1]) / 2
    side = "посередине глубины" if abs(y) < 5 else "спереди" if y > 0 else "сзади"
    return f"секция {s}, {level}, {side}, {'снизу' if i['box'][2][0] < shelf['box'][2][0] else 'сверху'}"


def joined(uid, fast, names, by):
    """Fasteners that hold one piece: [name, count, where]."""
    no = lambda i: by[i]["no"] if i in by else i
    rows = Counter()
    for f in fast:
        k, hosts = f["kind"], f["hosts"]
        if k == PIN and f["shelf"] == uid:
            rows[(k, f"слева, на {hosts[0]}")] += 1
        elif k == SCR and uid in f["of"]:
            rows[(k, "в уголки")] += 1
        elif uid not in hosts:
            continue
        elif k == CF:
            other = no(hosts[1] if hosts[0] == uid else hosts[0])
            rows[(k, f"с {other}" + (", завёрнуты в цехе" if f.get("shop") else ""))] += 1
        elif k == PIN:
            rows[(k, f"под {no(f['shelf'])}, секция {f['shelf'].split('/')[1][0]}")] += 1
        elif k in (BR, BRF):
            other = no(hosts[1] if hosts[0] == uid else hosts[0]) if len(hosts) == 2 else f["to"]
            rows[(k, {"пол": "к полу", "потолок": "к потолку", "задняя стена": "к задней стене"}.get(other, f"с {other}"))] += 1
        elif k == DOWB:
            rows[(k, "в бетонную стену")] += 1
        elif k == DOW:
            rows[(k, "в пол, потолок и стену")] += 1
        elif k == "rodscr":
            rows[(k, "штанга Ш-01" if uid in by else "в П-04")] += 1
        elif k == "trackdow":
            rows[(k, "в потолок")] += 1
        elif k in ("cap", "capb", "stop", "stopu"):
            rows[(k, "")] += 1
    # the same kind towards several parts of one number goes in one row
    return [[names[k], n, w] for (k, w), n in rows.items()]


# ---------------------------------------------------------------- dimensions

class Dims:
    """Pairs of points. The page prints the distance between them, so a label cannot disagree with the geometry."""

    def __init__(self):
        self.rows = []

    def add(self, kind, a, b, off=(0, 0, 0), **k):
        self.rows.append({"kind": kind, "a": r3(a), "b": r3(b), "off": r3(off), **k})
        return self


def general_dims(S):
    P, M = S["P"], S["M"]
    W, H, D, yf, d = P["W"], P["H"], P["D"], M["yf"], Dims()
    d.add("габарит", (0, D, 0), (W, D, 0), (0, 0, -170))
    d.add("габарит", (W, D, 0), (W, D, H), (190, 0, 0))
    d.add("габарит", (W, 0, 0), (W, D, 0), (190, 0, 0))
    d.add("размер", (W, P["t_hdf"], H), (W, yf, H), (0, 0, 130), pre="полки ")
    d.add("размер", (W, yf, H), (W, D, H), (0, 0, 130), pre="двери ")
    for s in (1, 2, 3, 4):
        x0, L, sh = M["sec_x"][s], M["sec_L"][s], M["shelves"][s]
        top = sh[-1][1] + M["tk"][sh[-1][0]]
        d.add("просвет", (x0, yf, (top + H) / 2 + 60), (x0 + L, yf, (top + H) / 2 + 60), sec=s)
        x, z = x0 + L * (0.25 if s < 3 else 0.2), 0
        for no, zz in sh:
            d.add("просвет", (x, yf, z), (x, yf, zz), sec=s)
            z = zz + M["tk"][no]
        d.add("просвет", (x, yf, z), (x, yf, H), sec=s)
        if s < 3:
            half, zc = (L - P["t_w"]) / 2, sh[0][1] * 0.3
            d.add("просвет", (x0, yf, zc), (x0 + half, yf, zc), sec=s)
            d.add("просвет", (x0 + half + P["t_w"], yf, zc), (x0 + L, yf, zc), sec=s)
    b = S["doors"][1]["box"]
    zc = b[2][0] + (b[2][1] - b[2][0]) * 0.22
    d.add("размер", (b[0][0], b[1][1], zc), (b[0][1], b[1][1], zc), pre="дверь ", door=True)
    x = b[0][0] + (b[0][1] - b[0][0]) * 0.16
    d.add("размер", (x, b[1][1], b[2][0]), (x, b[1][1], b[2][1]), pre="дверь ", door=True)
    return d.rows


def step_dims(S, F, B, s):
    """What the drawing of this step dimensions."""
    P, M, by = S["P"], S["M"], S["byid"]
    H, D, yf, base, pad = P["H"], P["D"], M["yf"], B.base, P["pad"]
    d, new, t = Dims(), s["new"], s["title"]
    kinds = {by[i]["place"] for i in new}
    shelves = [by[i] for i in new if by[i]["place"] == "shelf"]
    verticals = [i for i in s["before"] + new if by[i]["place"] == "vertical"]
    front = lambda uid: by[uid]["box"][1][1]
    if s["no"] == 1:
        for i, uid in enumerate(("С-01", "С-02", "С-03", "Б-02")):
            z = 560 - i * 130
            d.add("размер", (0, 2, z), (by[uid]["box"][0][0], 2, z))
        d.add("луч", (P["W"] + 60, 2, 0), (P["W"] + 60, 2, base))
    elif "back" in kinds:
        for i in new:
            x0, x1 = by[i]["box"][0]
            d.add("размер", (x0, P["t_hdf"], base + 180), (x1, P["t_hdf"], base + 180))
    elif "vertical" in kinds:
        uid = new[0]
        x0, x1 = by[uid]["box"][0]
        if uid == "Б-01":
            d.add("размер", (x1, 0, 700), (x1, D, 700))
        else:
            left = by[verticals[-2]]["box"][0][1]
            for z in (260, 1300, 2300):
                d.add("просвет", (left, yf, z), (x0, yf, z))
        d.add("луч", (x1, front(uid), pad), (x1, front(uid), pad + P["an_h"][1]), (70, 0, 0))
    elif t.startswith("Крепление Б-01"):
        x = by["Б-01"]["box"][0][1]
        for i, h in enumerate(P["an_h"]):
            d.add("размер", (x, D, pad), (x, D, pad + h), (90 + 130 * i, 0, 0))
        ys, z = P["an_y"], pad + P["an_h"][1]
        d.add("размер", (x, 0, z), (x, ys[0], z), (0, 0, 60)).add("размер", (x, 0, z), (x, ys[1], z), (0, 0, 130))
    elif s["fast"].get(BRF):
        uid = verticals[-1]
        side = 1 if uid != "Б-02" else -1
        x = by[uid]["box"][0][1 if side > 0 else 0]
        rear = [b["c"][2] for b in M["brackets"] if b["host1"] == uid and b["kind"] == "rear"]
        for i, z in enumerate(rear):
            d.add("размер", (x, P["t_hdf"], pad), (x, P["t_hdf"], z), (side * (90 + 120 * i), 0, 0))
        for i, y in enumerate(P["fix_floor_y"]):
            d.add("размер", (x, yf, 0), (x, yf - y, 0), (side * (60 + 60 * i), 0, 0))
        left = by[verticals[-2]]["box"][0][1]
        d.add("просвет", (left, yf, 260), (by[uid]["box"][0][0], yf, 260))
    elif s["fast"].get(PIN):
        rows = [f for f in S["pins"] if f["inst"]["id"] == s["pin_host"]]
        x, y1 = rows[0]["p"][0], front(s["pin_host"])
        for i, z in enumerate(sorted({h["p"][2] for h in rows})):
            d.add("размер", (x, y1, pad), (x, y1, z), (60 + 62 * i, 0, 0))
        z = max(h["p"][2] for h in rows)
        for i, y in enumerate(sorted({h["p"][1] for h in rows}, reverse=True)):
            d.add("размер", (x, y1, z), (x, y, z), (0, 0, 60 + 70 * i))
    elif shelves:
        for sh in shelves:
            sec, k = (int(v) for v in sh["id"].split("/")[1].split("."))
            x0, L, z = M["sec_x"][sec], M["sec_L"][sec], sh["box"][2][0]
            low = 0 if k == 1 else M["shelves"][sec][k - 2][1] + M["tk"][M["shelves"][sec][k - 2][0]]
            x = x0 + L * 0.2
            d.add("просвет", (x, yf, low), (x, yf, z))
            d.add("луч", (x0 + L * 0.9, yf, base), (x0 + L * 0.9, yf, z))
            if k == len(M["shelves"][sec]):
                d.add("просвет", (x, yf, sh["box"][2][1]), (x, yf, H))
            if k == 1 and sec < 3:
                half = (L - P["t_w"]) / 2
                d.add("просвет", (x0, yf, z * 0.25), (x0 + half, yf, z * 0.25)).add("просвет", (x0 + L - half, yf, z * 0.25), (x0 + L, yf, z * 0.25))
            if sec < 4:                              # screws through the стойка on the right
                xr, zc = x0 + L + P["t_w"], z + sh["size"][2] / 2
                for i, y in enumerate((P["cf_edge"], P["B_shelf"] - P["cf_edge"])):
                    d.add("размер", (xr, yf, zc), (xr, yf - y, zc), (0, 0, 60 + 70 * i))
            else:
                for i, y in enumerate(P["br_s4_y"]):
                    d.add("размер", (x0 + L / 2 + 70 * i, yf, z), (x0 + L / 2 + 70 * i, yf - y, z))
    elif s["fast"].get("rod"):
        for r in M["rods"]:
            x0, L = M["sec_x"][r["section"]], M["sec_L"][r["section"]]
            z = r["box"][2][0] - 60
            d.add("размер", (x0, yf, z), (r["x"], yf, z)).add("размер", (r["x"], yf, z), (x0 + L, yf, z))
    elif s["form"]:
        x0, x1 = by["Б-01"]["box"][0][1], by["Б-02"]["box"][0][0]
        for i, z in enumerate((H * 0.05, H * 0.46, H * 0.93)):
            d.add("замер", (x0, D, z), (x1, D, z), name=f"Ш{i + 1}")
        for i, u in enumerate(("Б-01", "С-01", "С-02", "С-03", "Б-02")):
            x = by[u]["box"][0][1] + 60 if u != "Б-02" else x1 - 60
            d.add("замер", (x, D - 40, 1060), (x, D - 40, 0), name=f"а{i + 1}").add("замер", (x, D - 40, 1060), (x, D - 40, H), name=f"б{i + 1}")
        lo, hi = pad, pad + P["H_vert"]              # corners of the panels: the floor may slope, the panels stand level
        d.add("замер", (x0, D, lo), (x1, D, hi), name="Д1", dash=True).add("замер", (x0, D, hi), (x1, D, lo), name="Д2", dash=True)
    elif t.startswith("Осмотр"):                       # the finished door stands in front of the wardrobe
        (x0, x1), (_, y), (z0, z1) = next(q for q in S["doors"] if q["no"] == ONE)["box"]
        d.add("замер", (x0, y + STAND, z0), (x1, y + STAND, z1), pre="Д1 ", d=0, dash=True).add("замер", (x0, y + STAND, z1), (x1, y + STAND, z0), pre="Д2 ", d=0, dash=True)
    elif t.startswith("Верхняя направляющая"):
        b = M["tracks"]["top"]
        d.add("размер", (b[0][0], b[1][1], b[2][0]), (b[0][1], b[1][1], b[2][0]), (0, 0, -90))
        pts = [P["t_w"] + x for x in F.track_points()]
        d.add("размер", (b[0][0], b[1][1], b[2][1]), (pts[0], b[1][1], b[2][1]), (0, 0, 110))
        for a, c in zip(pts, pts[1:]):
            d.add("шаг", (a, b[1][1], b[2][1]), (c, b[1][1], b[2][1]), (0, 0, 110), d=0, pre="≈ ")
    elif t.startswith("Нижняя направляющая"):
        b = M["tracks"]["bottom"]
        d.add("размер", (b[0][1], b[1][1], 0), (b[0][1], D, 0), (90, 0, 0), d=0)
    return d.rows


# ---------------------------------------------------------------- doors

def door_pieces(S):
    """Frame and panels of one door in its own frame: X from the left edge, Y from the rear face, Z from the lower end (build.leaf)."""
    return [{"no": q["no"], "name": q["name"], "sec": q["sec"], "box": r3(q["box"])} for q in S["M"]["leaf"]["pieces"]]


def leaf_fasteners(S, put):
    """Rollers of all doors; screws only of the door that the page puts together: in the others they cannot be seen."""
    P, L = S["P"], S["M"]["leaf"]
    index = {}
    for k, q in enumerate(L["pieces"]):
        index.setdefault(q["no"], []).append(k)
    W, H, rx, edge = P["door_w"], P["door_h"], P["prof_w"], P["prof_w"] - P["wall_in"][1]
    for d in S["doors"]:
        o = [d["box"][k][0] for k in range(3)]
        at = lambda x, y, z: (o[0] + x, o[1] + y, o[2] + z)
        name = lambda no, i=0: f"Дверь {d['no']}/{index[no][i]}"
        if d["no"] == ONE:
            for s in L["screws"]:
                rail = 0 if s["to"] != "Д-05" else min(range(P["n_rails"]), key=lambda i: abs(L["mids"][i] - s["p"][2]))
                put(doorsteps.SET if s["set"] else doorsteps.MID, "Д6", at(*s["p"]), s["d"], [name(s["no"]), name(s["to"], rail)], leaf=True)
            for no, x, way in (("Д-02", edge, 1), ("Д-06", W - edge, -1)):
                put(doorsteps.ADJ, "Д7", at(x, P["dr_y"], P["dr_low"]), (way, 0, 0), [name(no)], leaf=True)
        for no, x, way in (("Д-02", 0, 1), ("Д-06", W, -1)):
            put(doorsteps.LOW, "Д7", at(x + way * (rx + 1), L["rail_y"], 0), (0, 0, 1), [name("Д-04")], leaf=True, d1=[way, 0, 0], d2=[0, 0, 1])
            put(doorsteps.UP, "Д8", at(x + way * edge, P["prof_d"] / 2, H), (0, 0, -1), [name(no)], leaf=True, d1=[way, 0, 0], d2=[0, 0, 1])


def leaf_words(S):
    """What holds each piece of a door, for its card."""
    n, L = doorsteps.NAMES, S["M"]["leaf"]
    k = Counter((s["no"], s["to"]) for s in L["screws"])
    post = lambda no: [[n[doorsteps.SET], k[no, "Д-03"] + k[no, "Д-04"], "в Д-03 и Д-04"], [n[doorsteps.MID], k[no, "Д-05"], "в Д-05"], [n[doorsteps.ADJ], 1, "самое нижнее отверстие"], [n[doorsteps.UP], 1, "под верхним винтом"]]
    rail = lambda no: k["Д-02", no] + k["Д-06", no]
    return {"Д-02": post("Д-02"), "Д-06": post("Д-06"), "Д-03": [[n[doorsteps.SET], rail("Д-03"), "через Д-02 и Д-06"]], "Д-04": [[n[doorsteps.SET], rail("Д-04"), "через Д-02 и Д-06"], [n[doorsteps.LOW], 2, "внутри рамки"]],
            "Д-05": [[n[doorsteps.MID], rail("Д-05") // S["P"]["n_rails"], "через Д-02 и Д-06"]]}


def thin(loop, tol):
    """The same closed outline with fewer points: none of the dropped ones lies further than tol from what is left."""
    def run(p):
        (x0, y0), (x1, y1) = p[0], p[-1]
        n = math.hypot(x1 - x0, y1 - y0) or 1
        far = [abs((x - x0) * (y1 - y0) - (y - y0) * (x1 - x0)) / n for x, y in p[1:-1]]
        if not far or max(far) <= tol:
            return [p[0], p[-1]]
        i = far.index(max(far)) + 1
        return run(p[:i + 1])[:-1] + run(p[i:])
    a = min(range(len(loop)), key=lambda i: loop[i][0] + loop[i][1])
    loop = loop[a:] + loop[:a]
    b = max(range(len(loop)), key=lambda i: math.dist(loop[0], loop[i]))
    return run(loop[:b + 1])[:-1] + run(loop[b:] + loop[:1])[:-1]


def ridges(loop):
    """Corners of the outline that are seen as an edge along the whole bar: sharp ones on its convex hull."""
    def half(p):
        h = []
        for q in p:
            while len(h) > 1 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(q)
        return h[:-1]
    p = sorted(set(map(tuple, thin(loop, 0.6))))
    h = half(p) + half(p[::-1])
    return [h[i] for i in range(len(h)) if turn(h[i - 1], h[i], h[(i + 1) % len(h)]) > math.radians(35)]


def turn(a, b, c):
    """How sharply an outline a, b, c turns at b."""
    return abs((math.atan2(c[1] - b[1], c[0] - b[0]) - math.atan2(b[1] - a[1], b[0] - a[0]) + math.pi) % (2 * math.pi) - math.pi)


def lips(loop):
    """Edges of a groove in the face that is furthest from the panel: the brush goes there. The groove is 1 mm deep, without lines its side breaks up into dashes."""
    far = max(a for a, _ in loop) - 0.15
    return [loop[i] for i in range(len(loop)) if loop[i][0] > far and turn(loop[i - 1], loop[i], loop[(i + 1) % len(loop)]) > math.radians(60)]


def section(loops, groove=False):
    """A profile for the page: outline and cavities to be extruded, the lines at its ends, the edges along it."""
    drawn = [thin(l, 0.12) for l in loops]
    return {"loops": r3(drawn), "wire": r3([thin(l, 0.4) for l in loops]), "ridge": r3(sorted({tuple(min(drawn[0], key=lambda p: math.dist(p, q))) for q in ridges(loops[0])} | {tuple(q) for q in (lips(drawn[0]) if groove else [])}))}      # an edge lies on the surface that is drawn, or it would show in dashes


def door_dims(S):
    """What each step of the door is measured by. on: the piece the size belongs to; the page moves the size with it."""
    P, L = S["P"], S["M"]["leaf"]
    o = [next(d for d in S["doors"] if d["no"] == ONE)["box"][k][0] for k in range(3)]
    at = lambda x, y, z: (o[0] + x, o[1] + y, o[2] + z)
    k = {}
    for i, q in enumerate(L["pieces"]):
        k.setdefault(q["no"], []).append((f"Дверь {ONE}/{i}", q["box"]))
    W, H, dep, rx = P["door_w"], P["door_h"], P["prof_d"], P["prof_w"]
    out = [Dims() for _ in range(9)]
    sizes = {n: v for n, v, _, _ in doorsteps.DoorFigs(S).sizes()}
    for no, names in (("Д-04", "АБ"), ("Д-05", "ВГД"), ("Д-03", "ЕЖ")):
        uid, b = k[no][0]
        for i, n in enumerate(names):
            z = b[2][0] if no != "Д-03" else b[2][1]
            y, way = (b[1][1], 1) if i % 2 == 0 else (b[1][0], -1)
            out[0].add("размер", at(b[0][1], y, z), at(b[0][1], y, z + sizes[n] * (1 if no != "Д-03" else -1)), (0, way * (9 + 7 * (i // 2)), 0), pre=n + " ", on=uid)
    post, right = k["Д-02"][0][0], k["Д-06"][0][0]                              # heights of the holes in step Д3: the page draws them from the list of holes
    rail = k["Д-05"][0]
    face = rail[1][1][1]                                                        # the front of the rails stands back from that of the uprights
    out[1].add("размер", at(0, dep, 0), at(0, dep, H), (-70, 0, 0), on=post).add("размер", at(rail[1][0][0], face, rail[1][2][0]), at(rail[1][0][1], face, rail[1][2][0]), (0, 0, -40), on=rail[0])
    fx = (W - P["fill_w"]) / 2
    out[3].add("размер", at(fx, face, rail[1][2][0]), at(rx, face, rail[1][2][0]), (0, 0, -9), on=rail[0])
    for z in (0.03, 0.5, 0.97):
        out[4].add("размер", at(0, dep, H * z), at(W, dep, H * z), on=post)
    for n, (a, b) in enumerate(((0, H), (H, 0)), 1):
        out[5].add("замер", at(0, dep, a), at(W, dep, b), pre=f"диаг. {n}: ", d=0, dash=True, on=post)
    out[6].add("размер", at(W, dep, 0), at(W, dep, P["dr_low"]), (22, 0, 0), on=right)
    out[7].add("размер", at(W, dep, H - P["dr_top"]), at(W, dep, H), (22, 0, 0), on=right)
    out[8].add("размер", at(0, dep, H), at(W, dep, H), (0, 0, 60), on=post).add("размер", at(0, dep, 0), at(0, dep, H), (-70, 0, 0), on=post).add("размер", at(W, dep, 0), at(W, dep, H), (70, 0, 0), on=right)
    return [d.rows for d in out]


# ---------------------------------------------------------------- everything for the page

def data():
    S = scene.load()
    F = stepfigs.Figs(S)
    B = Book(S, F)
    P, M, by, raw = S["P"], S["M"], S["byid"], S["raw"]
    names = {**B.names, "trackdow": "дюбель-гвоздь для Н-01", **doorsteps.NAMES}
    fast = fasteners(S, F, B)
    probe = Probe(S)
    rev = re.search(r"revision (\d+), (\d{4})-(\d\d)-(\d\d)", raw["about"]["spec"])
    rho = P["rho_max"]
    E = estimate.load(S, len(F.track_points()))
    prof = P["_profiles"]
    leaf_steps = doorsteps.data(doorsteps.DoorBook(S, E))
    for s, rows in zip(leaf_steps, door_dims(S), strict=True):
        s["dims"] = rows
    room = lambda which: section([F.track_section(which)])

    def kg(no):
        """As in the parts table of the instruction: on the high side, shelves with their ribs."""
        own = [M["parts"][no]] + [M["parts"][r["no"]] for r in M["strips"].get(no, [])]
        return math.ceil(sum(q["L"] * q["W"] * q["T"] for q in own) * rho / 1e9)

    parts = {}
    for no, q in M["parts"].items():
        parts[no] = {k: r3(q[k]) for k in ("no", "name", "qty", "material", "L", "W", "T", "cut_L", "cut_W", "edges", "grain", "note")}
        parts[no]["mark"] = build.mark_of(q)
        parts[no]["kg"] = kg(no) if q["W"] and q["T"] > 5 else None
        parts[no]["holes"] = [[*r3(h["p"]), h["dir"], h["dia"], h["head"], h["depth"] >= q["T"] - 1e-6 and h["dir"][1] == "T"] for h in q["holes"]]
        parts[no]["decor"] = "декор" in q["material"] and no != "Б-01"
        parts[no]["goods"] = [r["id"] for r in estimate.part_goods(E, no, q)]
        parts[no]["cost"] = estimate.money(round(E["cost"][no]))
    step_of = {i: s["no"] for s in B.steps for i in s["new"]}
    inst = []
    for i in M["inst"]:
        sec = None if "/" not in i["id"] else int(i["id"].split("/")[1][0])
        lev = None if sec is None else int(i["id"].split("/")[1][2])
        inst.append({"id": i["id"], "no": i["no"], "place": i["place"].split(":")[0], "of": i["place"][6:] if i["place"].startswith("strip") else None,
                     "box": r3(i["box"]), "O": r3(i["O"]), "e": [i["eL"], i["eW"], i["eT"]], "sec": sec or (int(i["no"][-1]) if i["place"] == "back" else None), "lev": lev,
                     "step": step_of[i["id"]], "where": where_is(i, M), "fast": joined(i["id"], fast, names, by)})

    first_door = next(s["no"] for s in B.steps if s["where"].startswith("Выезд 2"))
    step = lambda t: next(s["no"] for s in B.steps if s["title"].startswith(t))
    st = []
    seen = set()
    for s in B.steps:
        if s["fast"].get(PIN):
            s["pin_host"] = next(f["hosts"][0] for f in fast if f["step"] == s["no"] and f["kind"] == PIN)
        st.append({"no": s["no"], "where": s["where"].split(" · "), "title": s["title"], "parts": s["parts"], "people": s["people"], "tools": s["tools"], "extra": s["extra"], "do": s["do"],
                   "check": s["check"], "stop": s["stop"], "mistake": s["mistake"], "form": s["form"],
                   "fast": [[k, names[k], n] for k, n in s["fast"].items()], "new": s["new"], "dims": step_dims(S, F, B, s)})
        seen |= set(s["new"])
    parts["Ш-01"] = {"no": "Ш-01", "name": "Штанга выдвижная торцевая", "qty": len(M["rods"]), "material": "металл, хром; нагрузку, длину и отверстия уточнить у поставщика", "L": r3(P["rod_L"]), "W": 0, "T": 0, "cut_L": 0, "cut_W": 0, "edges": {},
                     "grain": "—", "note": "длина в закрытом виде, не больше", "mark": "бирка", "kg": None, "holes": [], "decor": False,
                      "goods": [r["id"] for r in estimate.goods(E, "hw:Штанга выдвижная торцевая 300")], "cost": estimate.money(sum(r["price"] for r in estimate.goods(E, "hw:Штанга выдвижная торцевая 300")))}
    kind_of = {n: k for k, n in B.hw_name.items()}
    hardware = [{**h, "goods": [r["id"] for r in estimate.goods(E, "hw:" + h["name"])], "kind": kind_of.get(h["name"]), "steps": assembly.rng(sorted({f["step"] for f in fast if f["kind"] == kind_of.get(h["name"]) and not f.get("shop")}))} for h in M["hardware"]]

    # doors: how far each section opens, from check.best_open
    lo, hi, w = P["t_w"], P["t_w"] + P["L_open"], P["door_w"]
    opening = {}
    for s in (1, 2, 3, 4):
        x0, L = M["sec_x"][s], M["sec_L"][s]
        _, pos, a, b = check.best_open(P, x0, x0 + L)
        xs = {}
        for tr, kl in zip(sorted(set(P["tracks"])), pos):
            nos = [i for i, t in enumerate(P["tracks"]) if t == tr]
            for j, i in enumerate(nos):
                xs[i] = lo + j * w if j < kl else hi - (len(nos) - j) * w
        opening[s] = {"free": r3(b - a), "x": [r3(xs[i]) for i in range(P["n_doors"])]}

    # glue beads behind each sheet, as in the drawing of step 2
    glue = []
    for i in stepfigs.BACK:
        x0, x1 = by[i]["box"][0]
        n = int((x1 - x0 - 2 * P["glue_edge"]) // P["glue_step"]) + 1
        glue += [[r3(x0 + P["glue_edge"] + (x1 - x0 - 2 * P["glue_edge"]) / n * j), i] for j in range(n + 1)]

    t = M["tracks"]
    keep = ("W", "H", "D", "t_w", "t_hdf", "pad", "gap_top", "B_shelf", "H_vert", "L_open", "door_w", "door_h", "rod_L", "rod_w", "rod_h", "rod_travel", "cf_L", "cf_head", "pin_d", "pin_head", "pin_head_t", "pin_out",
            "scr_d", "scr_L", "br_t", "br_leg", "br_w", "an_d", "an_L", "br_an_d", "br_an_L", "br_an_scr_d", "br_an_scr_L", "tr_an_d", "tr_an_L", "as_d", "as_L", "as_head", "prof_w", "prof_d", "wall_in", "wall_out", "roll_body", "slide_in", "tol_diag", "tol_track", "e_main", "e_thin")
    return {
        "about": {"order": f"Шкаф-купе {num(P['W'])} × {num(P['H'])} × {num(P['D'])}", "product": P["_product"], "issue": f"Выпуск {raw['about']['issue']} от {rev[4]}.{rev[3]}.{rev[2]}, по SPEC, ред. {rev[1]}", "nominal": P["_nominal"], "status": assembly.status(P),
                  "visits": [[1, first_door - 1, "Выезд 1. Корпус"], [first_door, len(B.steps), "Выезд 2. Двери-купе"]]},
        "P": {k: r3(P[k]) for k in keep}, "base": B.base, "yf": M["yf"], "lift": max(P["strip_h_l"], P["strip_h_r"]) + P["pin_out"],
        "parts": parts, "inst": inst, "fast": fast, "names": names, "hardware": hardware, "steps": st, "dims": general_dims(S), "glue": glue,
        "key": {"mark": 1, "back": step("Приклейка"), "dowels": step("Крепление Б-01"), "rods": step("Две выдвижные"), "caps": step("Заглушки"), "form": step("Проверка корпуса"), "top": step("Верхняя направляющая"),
                "bottom": step("Нижняя направляющая"), "plumb": step("Выставление"), "rear": step("Навеска дальних"), "front": step("Навеска ближних"), "adjust": step("Регулировка"), "final": step("Шлегель"), "check": step("Осмотр")},
        "sections": [{"no": s, "x": r3(M["sec_x"][s]), "L": r3(M["sec_L"][s])} for s in (1, 2, 3, 4)],
        "verticals": [[u, r3(by[u]["box"][0])] for u in ("Б-01", "С-01", "С-02", "С-03", "Б-02")],
        "rods": [{"id": r["id"], "sec": r["section"], "x": r3(r["x"]), "box": r3(r["box"]), "shelf": r["shelf"], "step": step("Две выдвижные"), "where": f"секция {r['section']}, под антресольной полкой П-04",
                  "fast": joined(r["id"], fast, names, by)} for r in M["rods"]],
        "tracks": {"top": {"box": r3(t["top"]), **room("top"), "fast": joined("Н-01", fast, names, by)},
                   "bottom": {"box": r3(t["bottom"]), **room("bottom"), "fast": joined("Н-02", fast, names, by)}},
        "doors": {"kg": math.ceil(S["door_kg"]), "list": [{"no": d["no"], "lane": d["lane"], "x": r3(d["box"][0][0]), "y": r3(d["box"][1]), "z": r3(d["box"][2][0])} for d in S["doors"]],
                  "pieces": door_pieces(S), "open": opening, "lo": lo, "hi": hi, "words": leaf_words(S), "holes": r3([[h["no"], h["y"], h["z"], h["out"], h["in"]] for h in S["M"]["leaf"]["holes"]])},
        "leaf": {"door": ONE - 1, "stand": STAND, "probe": P["leaf_probe"], "steps": leaf_steps, "sections": {k: section(prof[k], k == "vert") for k in ("vert", "top", "low", "mid")}},
        "shop": {"date": E["date"], "total": estimate.money(E["total"]),
                 "stages": [[t, estimate.money(E["stage"][s]), [r["id"] for r in E["rows"] if r["stage"] == s]] for s, t in estimate.STAGES],
                 "goods": {r["id"]: {"name": r["name"], "art": r["art"], "shop": r["shop"], "url": r["url"], "price": estimate.money(r["price"]), "unit": r["unit"], "buy": estimate.count(r["buy"], r["unit"]), "sum": estimate.money(r["sum"]), "stock": r["stock"],
                                     "note": r["note"], "instead": r["instead"]} for r in E["rows"]}},
        "shape": {"confirmat": probe.take(probe.confirmat, {"p": (0, 0, 0), "d": (1, 0, 0), "thick": P["t_w"]})[0]},
    }


def page(D):
    read = lambda p: (VIEWER / p).read_text(encoding="utf-8")
    b64 = lambda p: base64.b64encode((VIEWER / p).read_bytes()).decode()
    fonts = "".join(f"@font-face{{font-family:'{fam}';font-weight:{wght};font-display:block;src:url(data:font/woff2;base64,{b64(f'vendor/{f}')}) format('woff2');unicode-range:{rng}}}\n"
                    for fam, f, wght, rng in (("Golos", "golos-cyrillic.woff2", "400 900", "U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116"), ("Golos", "golos-latin.woff2", "400 900", "U+0000-00FF,U+2000-206F,U+20AC,U+2122,U+2212"),
                                              ("Sofia", "sofia-cyrillic.woff2", "1 1000", "U+0301,U+0400-045F,U+0490-0491,U+04B0-04B1,U+2116"), ("Sofia", "sofia-latin.woff2", "1 1000", "U+0000-00FF,U+2000-206F,U+20AC,U+2122,U+2212")))
    js = "\n".join(read(f"app/{f}") for f in ("core.js", "stage.js", "parts.js", "batch.js", "motion.js", "overlay.js", "ui.js"))
    safe = lambda s: s.replace("</script", "<\\/script").replace("<!--", "<\\!--")
    out = read("page.html")
    for mark, text in (("{{TITLE}}", f"Модель шкафа {D['about']['product']}"), ("/*{{FONTS}}*/", fonts), ("/*{{CSS}}*/", read("style.css")), ("/*{{THREE}}*/", safe(read("vendor/three.vendor.js"))),
                       ("{{DATA}}", json.dumps(D, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")), ("/*{{APP}}*/", safe(js))):
        if out.count(mark) != 1:
            raise SystemExit(f"page.html must hold {mark} once")
        out = out.replace(mark, text)
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    D = data()
    if "--data" in sys.argv:
        Path(sys.argv[sys.argv.index("--data") + 1]).write_text(json.dumps(D, ensure_ascii=False, indent=1), encoding="utf-8")
        return
    html = page(D)
    TARGET.parent.mkdir(exist_ok=True)
    TARGET.write_text(html, encoding="utf-8", newline="\n")
    print(f"out/{TARGET.name}: {len(D['steps'])} steps, {len(D['inst'])} panels, {len(D['fast'])} fasteners, {len(html.encode()) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
