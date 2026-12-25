"""Proves, or disproves, that the wardrobe in params.json can be made, brought in, assembled and used.

    python model/check.py            the approved design; also tries the fixes when something fails
    python model/check.py --fix A    the same checks on one proposed fix

PASS  holds with the numbers shown      FAIL  does not hold; exit code 1
OPEN  holds at nominal sizes, but a site measurement or a supplier's document decides
INFO  a number worth knowing, not a check

The joints are found from geometry: every hole is moved from its part's own table into the room and must
meet a hole or a surface there. The generator's list of joints is not used, only compared at the end.
"""
import json
import sys
from itertools import combinations
from math import ceil, cos, hypot, radians, sin, sqrt, tan

sys.dont_write_bytecode = True
import build  # noqa: E402
from plate import Shelf  # noqa: E402

# Numbers printed in SPEC.md, revision 5, typed here on purpose: the model must reproduce them.
SPEC_PANELS = {  # number: (finished L, W, cut L, W, pieces)
    "Б-01": (2450, 450, 2450, 448, 1), "Б-02": (2450, 450, 2450, 448, 1), "С-01": (2450, 347, 2450, 345, 1),
    "С-02": (2450, 347, 2450, 345, 1), "С-03": (2450, 347, 2450, 345, 1), "П-01": (710, 347, 710, 345, 6),
    "П-02": (710, 347, 710, 345, 4), "П-03": (710, 347, 710, 345, 2), "П-04": (550, 347, 550, 345, 2),
    "П-05": (550, 347, 550, 345, 4), "П-06": (308, 347, 308, 345, 2), "П-07": (313, 347, 313, 345, 4),
    "Ц-01": (700, 60, 700, 60, 12), "Ц-02": (540, 70, 540, 70, 8), "З-01": (2450, 716, 2450, 716, 1),
    "З-02": (2450, 724, 2450, 724, 1), "З-03": (2450, 564, 2450, 564, 1), "З-04": (2450, 556, 2450, 556, 1)}
SPEC_LEVELS = {1: [313, 642, 971, 1301, 1631, 1960], 3: [313, 844, 1960]}
SPEC_CF = {"С-01": [316, 645, 974, 1304, 1634, 1963], "С-02": [316, 645, 974, 1304, 1634, 1963], "С-03": [316, 847, 1963]}
SPEC_HW = {"Конфирмат 7×50": 102, "Заглушка белая для конфирмата": 72, "Полкодержатель Ø5": 30,
           "Уголок для полок и опор": 24, "Уголок к полу, потолку и задней стене": 25, "Дюбель с шурупом для Б-01": 6,
           "Саморез 3,5×16": 73, "Дюбель с шурупом для уголка": 25, "Заглушка для дюбеля Б-01": 6,
           "Штанга выдвижная торцевая 300": 2, "Саморез для штанги": 8, "Комплект роликов на дверь": 4,
           "Винт сборочный для средней рамки": 16, "Стопор нижний": 4, "Стопор верхний": 2, "Зажим для шлегеля": 16}
SPEC_LOADS = {"q_p01": 30, "q_p02": 15, "q_p03": 15, "q_p04": 10, "q_p05": 12, "q_rod": 10}
SPEC_DOOR = {"door_h": 2420, "door_w": 658, "rail_L": 606, "fill_w": 621, "fill_h": 781, "L_open": 2568, "dr_low": 7.5, "dr_bot": 40.5, "dr_top": 7.5}
SPEC_MIDS = [830, 1621]                              # holes for the middle rails, from the lower end
CATALOGUE = {"vert": (26, 34), "top": (14.5, 21), "low": (14.5, 53), "mid": (14.5, 24.8), "ttop": (80, 38), "tbot": (62.3, 6)}   # sizes printed on PDF p. 3 and 4


class Report:
    def __init__(self):
        self.rows, self.count = [], {"PASS": 0, "FAIL": 0, "OPEN": 0, "INFO": 0}
        self.fails, self.opens = [], []

    def head(self, t):
        self.rows.append(f"\n{t}")

    def add(self, status, text, short=None):
        self.count[status] += 1
        self.rows.append(f"  {status}  {text}")
        if status == "FAIL":
            self.fails.append(short or text)
        if status == "OPEN":
            self.opens.append(short or text)

    def test(self, ok, text, short=None):
        self.add("PASS" if ok else "FAIL", text, short)
        return ok


def n1(v, d=1):
    s = f"{v:.{d}f}"
    return s.rstrip("0").rstrip(".") if "." in s else s


# ---------------------------------------------------------------- geometry

def add(a, b, k=1.0):
    return tuple(a[i] + k * b[i] for i in range(3))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def overlap(a, b):
    """Smallest of the three common lengths; positive when two boxes share volume."""
    return min(min(a[i][1], b[i][1]) - max(a[i][0], b[i][0]) for i in range(3))


def inside(box, p, eps=0.0):
    return all(box[i][0] - eps <= p[i] <= box[i][1] + eps for i in range(3))


def box_of(p, q, r):
    return [(min(p[i], q[i]) - (r if p[i] == q[i] else 0), max(p[i], q[i]) + (r if p[i] == q[i] else 0)) for i in range(3)]


def seg_dist(p1, q1, p2, q2):
    """Shortest distance between two segments that are parallel to the axes."""
    s = 0.0
    for i in range(3):
        a, b = sorted((p1[i], q1[i])), sorted((p2[i], q2[i]))
        s += max(0.0, a[0] - b[1], b[0] - a[1]) ** 2
    return sqrt(s)


def world_holes(M):
    """Every workshop hole of every placed part, in room coordinates."""
    out = []
    for it in M["inst"]:
        for k, h in enumerate(M["parts"][it["no"]]["holes"]):
            L, W, T = h["p"]
            p = add(add(add(it["O"], it["eL"], L), it["eW"], W), it["eT"], T)
            e = it["e" + h["dir"][1]]
            d = e if h["dir"][0] == "+" else build.neg(e)
            axis = next(i for i in range(3) if d[i])
            thick = it["box"][axis][1] - it["box"][axis][0]
            through = h["depth"] >= thick - 1e-6
            kind = ("shank" if h["dia"] == 7 else "anchor") if through else ("pin" if h["dir"][1] == "T" else "core")
            out.append({"inst": it, "k": k, "p": p, "d": d, "dia": h["dia"], "head": h["head"], "depth": h["depth"],
                        "kind": kind, "thick": thick, "mate": None})
    return out


def bracket_screws(M, P):
    """Screws that go into boards, and dowels that go into the building."""
    boards, building = [], []
    byid = {i["id"]: i for i in M["inst"]}
    for b in M["brackets"]:
        for host, d, n in ((b["host1"], b["d1"], b["n1"]), (b["host2"], b["d2"], b["n2"])):
            p = add(b["c"], d, P["br_hole"])
            row = {"p": p, "d": build.neg(n), "dia": P["scr_d"], "head": 0, "depth": P["scr_L"] - P["br_t"], "kind": "screw",
                   "inst": byid.get(host), "br": b}
            (boards if host in byid else building).append(row)
    return boards, building


def bracket_boxes(b, P):
    out = []
    w = P["br_w"] / 2
    for d, n in ((b["d1"], b["n1"]), (b["d2"], b["n2"])):
        a = add(b["c"], b["axis"], -w)
        e = add(add(add(b["c"], b["axis"], w), d, P["br_leg"]), n, P["br_t"])
        out.append([(min(a[i], e[i]), max(a[i], e[i])) for i in range(3)])
    return out


# ---------------------------------------------------------------- checks

def check_chains(R, M, P):
    R.head("1. Chains")
    ins = M["inst"]
    body = [i for i in ins if i["place"] != "back" and not i["place"].startswith("strip")]

    def chain(axis, fixed, lo, hi):
        hit = sorted((i["box"][axis] for i in body
                      if i["box"][axis][1] <= hi + 1e-6 and all(i["box"][a][0] < v < i["box"][a][1] for a, v in fixed.items())), key=lambda b: b[0])
        out, at = [], lo
        for a, b in hit:
            out += [a - at, b - a]
            at = b
        return out + [hi - at], sum(out) + hi - at

    y = M["yf"] - 100
    for name, z in (("above shelf 3", M["shelves"][1][2][1] + 100), ("through the centre supports", 100)):
        c, s = chain(0, {1: y, 2: z}, 0, P["W"])
        ok = c[0] == 0 and c[-1] == 0 and abs(s - P["W"]) < 1e-6 and min(c[1:-1]) > 0
        R.test(ok, f"Width, {name}: {' + '.join(n1(v) for v in c[1:-1])} = {n1(sum(c[1:-1]))}; габарит {P['W']}; "
                   f"difference {n1(sum(c[1:-1]) - P['W'])}")
    for s in (1, 2, 3, 4):
        x = M["sec_x"][s] + 100
        c, _ = chain(2, {0: x, 1: y}, 0, P["H"])
        R.test(min(c) > 0 and abs(sum(c) - P["H"]) < 1e-6,
               f"Height, section {s}, floor to ceiling: {' + '.join(n1(v) for v in c)} = {n1(sum(c))}; room {P['H']}; difference "
               f"{n1(sum(c) - P['H'])}")
    for s in (1, 2):
        z3 = M["shelves"][s][2][1]
        c, _ = chain(2, {0: M["sec_x"][s] + P["L_left"] / 2, 1: y}, 0, z3)
        R.test(c[0] == P["pad"] and all(abs(v) < 1e-6 for v in c[2::2]) and len(c) == 11,
               f"Height, section {s}, stack under shelf 3: pad {n1(c[0])} + {' + '.join(n1(v) for v in c[1:] if v > 1e-6)} = {n1(sum(c))}; "
               f"shelf 3 underside {n1(z3)}")
    ver = [i for i in ins if i["place"] == "vertical"]
    ok = all(i["box"][2] == (P["pad"], P["H"] - P["gap_top"]) for i in ver)
    R.test(ok, f"Height, all {len(ver)} verticals: {P['pad']} + {n1(P['H_vert'])} + {P['gap_top']} = {n1(P['pad'] + P['H_vert'] + P['gap_top'])}")
    c03 = next(i for i in ins if i["id"] == "С-03")["box"][1]
    b02 = next(i for i in ins if i["id"] == "Б-02")["box"][1]
    layers = [c03[0], c03[1] - c03[0], P["D"] - c03[1]]
    R.test(abs(sum(layers) - P["D"]) < 1e-6 and b02[1] == P["D"] and layers[0] == P["t_hdf"],
           f"Depth: ХДФ {n1(layers[0])} + shelf {n1(layers[1])} + door zone {n1(layers[2])} = {n1(sum(layers))}; габарит {P['D']}")
    back = sorted((i["box"][0] for i in ins if i["place"] == "back"), key=lambda b: b[0])
    joints = [back[i + 1][0] - back[i][1] for i in range(3)]
    mids = [v + P["t_w"] / 2 for v in M["x_verticals"][1:4]]
    off = max(abs((back[i][1] + back[i + 1][0]) / 2 - mids[i]) for i in range(3))
    R.test(min(joints) == P["hdf_gap"] and off < 1e-6,
           f"ХДФ: joints of {n1(joints[0])} fall on the middle of С-01, С-02, С-03 (offset {n1(off)}); ends {n1(back[0][0] - M['sec_x'][1])} clear")
    w = P["door_w"]
    lap = (P["n_doors"] * w - P["L_open"]) / (P["n_doors"] - 1)
    R.test(0 < lap <= P["prof_w"], f"Doors: {P['n_doors']} × {w} − {P['n_doors'] - 1} × {n1(lap)} overlap = {n1(P['n_doors'] * w - (P['n_doors'] - 1) * lap)}; opening {P['L_open']}")
    n = P["n_rails"] + 1
    tot = n * P["fill_h"] + P["n_rails"] * P["mid_const"] + P["fill_h_const"]
    R.test(0 <= P["door_h"] - tot < n,
           f"Door height: {n} × {n1(P['fill_h'])} + {P['n_rails']} × {P['mid_const']} + {P['fill_h_const']} = {n1(tot)}; door {n1(P['door_h'])}, rounding "
           f"{n1(P['door_h'] - tot)}; + {P['dh_const']} = {n1(P['door_h'] + P['dh_const'])} floor to ceiling")


def solids(M, P):
    out = [(i["id"], i["box"]) for i in M["inst"]]
    for k, b in enumerate(M["brackets"]):
        out += [(f"bracket {b['kind']} {b['host1']}/{b['host2']}", bx) for bx in bracket_boxes(b, P)]
    out += [(r["id"], r["box"]) for r in M["rods"]]
    return out + [("Н-01", M["tracks"]["top"]), ("Н-02", M["tracks"]["bottom"])]


def check_overlap(R, M, P, holes):
    R.head("2. Overlaps and shelf ends")
    sol = solids(M, P)
    for h in holes:
        if h["kind"] == "pin":
            sol.append((f"pin {h['inst']['id']}", box_of(h["p"], add(h["p"], h["d"], -P["pin_out"]), P["pin_d"] / 2)))
    bad = [(a[0], b[0], overlap(a[1], b[1])) for a, b in combinations(sol, 2)
           if overlap(a[1], b[1]) > 1e-6 and not (a[0].startswith("bracket") and a[0] == b[0])]
    R.test(not bad, f"{len(sol)} solids (panels, strips, brackets, pins, rods, tracks), {len(sol) * (len(sol) - 1) // 2} pairs: "
                    f"{len(bad)} overlaps" + "".join(f"; {a} and {b} by {n1(v, 2)}" for a, b, v in bad[:4]))
    ver = [i for i in M["inst"] if i["place"] == "vertical"]
    sh = [i for i in M["inst"] if i["place"] == "shelf"]
    worst, miss = 0.0, []
    for s in sh:
        for side in (0, 1):
            x = s["box"][0][side]
            gap = min((abs(x - v["box"][0][1 - side]) for v in ver
                       if v["box"][1][0] <= s["box"][1][0] and v["box"][1][1] >= s["box"][1][1]
                       and v["box"][2][0] <= s["box"][2][0] and v["box"][2][1] >= s["box"][2][1]), default=999)
            worst = max(worst, gap)
            if gap > 0.5:
                miss.append(f"{s['id']} {'left' if side == 0 else 'right'} ({n1(gap)})")
    R.test(not miss, f"{2 * len(sh)} shelf ends meet a panel over their full depth; largest gap {n1(worst)}" + "".join("; " + m for m in miss[:4]))
    band = P["e_thin"]
    R.add("INFO", f"The {band} edging is not deducted, so П-06 is really {n1(M['parts']['П-06']['L'] + band)} high: its pads must be "
                  f"{n1(P['pad'] - band)}, not {P['pad']}, or shelf 1 is pushed up by {band}")
    return sh


def check_joints(R, M, P, holes, screws, sh):
    R.head("3. Joints and holes")
    cores = [h for h in holes if h["kind"] == "core"]
    shanks = [h for h in holes if h["kind"] == "shank"]
    pins = [h for h in holes if h["kind"] == "pin"]
    lost, worst, short = [], 0.0, []
    for s in shanks:
        out = add(s["p"], s["d"], s["depth"])
        near = [(max(abs(out[i] - c["p"][i]) for i in range(3)), c) for c in cores
                if c["d"] == s["d"] and c["inst"] is not s["inst"] and c["mate"] is None]
        off, c = min(near, key=lambda t: t[0]) if near else (999, None)
        if off > 0.3:
            lost.append(f"{s['inst']['id']} hole {s['k'] + 1}")
            continue
        worst = max(worst, off)
        s["mate"], c["mate"] = c, s
        s["grip"] = P["cf_L"] - s["thick"]
        if s["grip"] < 30 or c["depth"] < s["grip"]:
            short.append(f"{c['inst']['id']}: grip {n1(s['grip'])}, hole {n1(c['depth'])}")
    paired = [s for s in shanks if s["mate"]]
    R.test(not lost, f"Конфирматы: {len(paired)} of {len(shanks)} through holes Ø7 meet a blind hole Ø5 in the next part; "
                     f"largest offset {n1(worst, 2)}" + "".join("; no mate: " + m for m in lost[:4]))
    R.test(not short, f"Конфирматы: grip in the end {n1(min(s['grip'] for s in paired))} or more, every blind hole deeper than the screw"
                      + "".join("; " + m for m in short[:4]))
    unused = [c for c in cores if not c["mate"]]
    hidden = [c for c in unused if any(i is not c["inst"] and inside(i["box"], add(c["p"], c["d"], -1)) for i in M["inst"])]
    R.test(len(hidden) == len(unused), f"Spare end holes: {len(unused)} in {', '.join(sorted({c['inst']['id'] for c in unused})) or 'no part'}; "
                                       f"all {len(hidden)} covered by Б-02. They keep every П-04 and every П-05 interchangeable")
    # полкодержатели and brackets under each shelf end
    stray = []
    sup = {}
    for p in pins:
        tgt = [s for s in sh if abs(p["p"][2] + P["pin_off"] - s["box"][2][0]) < 0.3
               and abs(s["box"][0][0] - p["p"][0]) < 0.6 and s["box"][1][0] + 5 < p["p"][1] < s["box"][1][1] - 5]
        if len(tgt) == 1:
            sup.setdefault((tgt[0]["id"], "left"), []).append(("pin", M["yf"] - p["p"][1]))
        else:
            stray.append(p["inst"]["id"])
    R.test(not stray, f"Полкодержатели: {len(pins)} holes Ø{P['pin_d']}, each {P['pin_off']} below the underside of exactly one shelf"
                      + "".join("; stray in " + s for s in stray[:4]))
    for s in paired:
        c = s["mate"]["inst"]
        if c["place"] == "shelf":
            sup.setdefault((c["id"], "right"), []).append(("cf", M["yf"] - s["p"][1]))
    for b in M["brackets"]:
        if b["kind"] == "shelf":
            side = "left" if b["n1"][0] > 0 else "right"
            sup.setdefault((b["host2"], side), []).append(("br", M["yf"] - b["c"][1]))
    poor = [f"{s['id']} {e}" for s in sh for e in ("left", "right") if len({round(y) for _, y in sup.get((s["id"], e), [])}) < 2]
    R.test(not poor, f"Every shelf end rests on at least 2 fixings: {2 * len(sh) - len(poor)} of {2 * len(sh)}" + "".join("; " + m for m in poor[:4]))
    held = [s["id"] for s in sh if not any(k != "pin" for k, _ in sup.get((s["id"], "left"), []))]
    R.add("INFO", f"{len(held)} shelves only lie on their left pins, with no screw there: {', '.join(held)}")

    # each fixing against the faces of its own panel, and against every other fixing in it
    every = holes + screws
    side, skin = (99, ""), (99, "")
    for h in every:
        ax = next(i for i in range(3) if h["d"][i])
        bx = h["inst"]["box"]
        r = max(h["dia"], h["head"]) / 2
        for i in range(3):
            if i != ax:
                side = min(side, (min(h["p"][i] - bx[i][0], bx[i][1] - h["p"][i]) - r, h["inst"]["id"]))
        if h["kind"] not in ("shank", "anchor"):
            skin = min(skin, (bx[ax][1] - bx[ax][0] - h["depth"], f"{h['inst']['id']}, {h['kind']} Ø{h['dia']}"))
    R.test(side[0] >= P["web_min"] - 1e-6, f"No hole breaks out sideways: least board beside a hole {n1(side[0], 2)} ({side[1]}), at least {P['web_min']} wanted")
    R.test(skin[0] >= P["skin_min"], f"No blind hole breaks through: least board left under one {n1(skin[0], 2)} ({skin[1]}), at least {P['skin_min']} wanted")
    byinst = {}
    for h in every:
        byinst.setdefault(h["inst"]["id"], []).append(h)
    near, npairs, both = (999, ""), 0, (999, "")
    for uid, hs in byinst.items():
        for a, b in combinations(hs, 2):
            npairs += 1
            d = seg_dist(a["p"], add(a["p"], a["d"], a["depth"]), b["p"], add(b["p"], b["d"], b["depth"]))
            web = d - max(a["dia"], a["head"]) / 2 - max(b["dia"], b["head"]) / 2
            near = min(near, (web, uid))
            if a["inst"]["place"] == "vertical" and (a["d"] != b["d"] or a["kind"] != b["kind"]):
                both = min(both, (web, uid))
    R.test(near[0] >= P["web_min"], f"Fixings in one panel, {npairs} pairs in 3D: closest two leave {n1(near[0])} of board ({near[1]})")
    R.test(both[0] >= P["web_min"], f"Fixings from both sides of one vertical: closest two leave {n1(both[0])} ({both[1]})")
    R.test(P["pin_head_t"] >= 1 and P["pin_head"] >= 7 and P["pin_depth"] >= P["pin_head_t"] + 7.5 and P["pin_off"] == P["pin_d"] / 2,
           f"Полкодержатель P101ZN.56 (Ø4.9, collar Ø7 × 1, 7.5 on each side): the collar lies in a pocket Ø{P['pin_head']} × {P['pin_head_t']}, the pin goes {n1(P['pin_head_t'] + 7.5)} "
           f"deep into a hole of {P['pin_depth']}, the shelf lies on it {P['pin_off']} above the axis")
    return paired, unused, pins, sup


def pack(items, SL, SW, kerf):
    """Rows along the sheet, widest first. items: (length along the sheet, width). Returns the number of sheets."""
    sheets = []
    for L, W in sorted(items, key=lambda t: (-t[1], -t[0])):
        for sh in sheets:
            row = next((r for r in sh["rows"] if r["w"] >= W and r["used"] + kerf + L <= SL), None)
            if row:
                row["used"] += kerf + L
                break
            if sh["w"] + kerf + W <= SW:
                sh["rows"].append({"w": W, "used": L})
                sh["w"] += kerf + W
                break
        else:
            sheets.append({"w": W, "rows": [{"w": W, "used": L}]})
    return len(sheets)


def check_make_and_move(R, M, P, holes, screws, paired):
    R.head("4. Sheets, carrying in, raising, assembly order")
    groups = {}
    for q in M["parts"].values():
        if q["W"] and q["material"].startswith(("ЛДСП", "ХДФ")):
            mat = "ЛДСП 10 декор" if q["no"] == "Д-01" else q["material"].split(",")[0] + f" {q['T']}"
            groups.setdefault(mat, []).append(q)
    for mat, qs in groups.items():
        S = P["sheet_hdf"] if "ХДФ" in mat else P["sheet_door"] if q_is_door(qs) else P["sheet_d"] if "декор" in mat else P["sheet_w"]
        SL, SW = S[0] - 2 * P["trim"], S[1] - 2 * P["trim"]
        big = max(qs, key=lambda q: q["cut_L"])
        ok = all(q["cut_L"] <= SL and q["cut_W"] <= SW for q in qs)
        items = [(q["cut_L"], q["cut_W"]) for q in qs for _ in range(q["qty"])]
        area = sum(a * b for a, b in items) / 1e6
        R.test(ok, f"{mat}: {len(items)} pcs, longest {big['no']} {n1(big['cut_L'])} × {n1(big['cut_W'])}, usable sheet {SL} × {SW}; "
                   f"{n1(area, 2)} m², sheets of {S[0]} × {S[1]}: {max(1, ceil(area / (SL * SW / 1e6)))} by area, "
                   f"{pack(items, SL, SW, P['kerf']) if ok else '–'} by plain row cutting")
    need = max(q["cut_L"] for q in M["parts"].values() if q["W"]) + 2 * P["trim"]
    R.add("OPEN", f"Sheets must be at least {n1(need)} long: a 2440 sheet is too short for all five verticals and the ХДФ",
          f"Sheet length of the chosen board: at least {n1(need)}")

    # raising: the real panel includes both 0.4 edgings
    H, real = P["H"], P["H_vert"] + 2 * P["e_thin"]
    for nm, t in (("Vertical 16 thick", P["t_w"]), ("ХДФ", P["t_hdf"])):
        dg = hypot(real if t > 5 else P["H_vert"], t)
        R.test(H - dg >= P["raise_min"], f"{nm}, raised over its short edge: diagonal {n1(dg, 2)} under {H}, clear by {n1(H - dg, 2)}")
    R.test(H - P["pad"] - real > 0, f"Lifted on to its pads: {P['pad']} + {n1(real)} = {n1(P['pad'] + real)}, clear by {n1(H - P['pad'] - real)}")
    side, whole = hypot(real, P["D"]), hypot(P["H_vert"], P["D"])
    R.add("INFO", f"Raised over its long edge, Б-01 would need {n1(side)}; the whole body tipped up, {n1(whole)}. The room has {H}, so the body is built upright, in place")
    over = {n: M["x_verticals"][i] + P["t_w"] + real - P["W"] for i, n in ((1, "С-01"), (2, "С-02"), (3, "С-03"))}
    R.add("OPEN", f"Free floor for raising: {n1(real)} long. Laid along the wall, С-01 / С-02 / С-03 stick out past the right end by "
                  f"{' / '.join(n1(v, 0) for v in over.values())}, so they are raised in front and walked in upright", "Free floor of 2450 and an even ceiling along the way")
    corner = (real + 2 * P["t_w"]) / (2 * sqrt(2))
    track = P["L_open"] / (2 * sqrt(2))
    R.add("OPEN", f"Carried on its long edge, a vertical turns a right-angled corner between two corridors {n1(corner, 0)} wide or wider; the {P['L_open']} tracks "
                  f"need {n1(track, 0)}. Lift and stairs are unknown", "Route in: lift, stairs, corridor corners of about 0.9 m or more")
    heavy = max((q for q in M["parts"].values() if q["W"]), key=lambda q: q["L"] * q["W"] * q["T"])
    kg = heavy["L"] * heavy["W"] * heavy["T"] * P["rho_max"] / 1e9
    R.test(kg <= 25, f"Heaviest part {heavy['no']}: {n1(kg)} kg at {P['rho_max']} kg/m³, a load for one or two people")

    # assembly order
    rank = {uid: k for k, uid in enumerate(M["order"])}
    ins = {i["id"]: i for i in M["inst"]}
    for i in M["inst"]:
        if i["place"].startswith("strip"):
            rank[i["id"]] = rank[i["place"][6:]]
    lift = max(P["strip_h_l"], P["strip_h_r"]) + P["pin_out"]
    bad = []
    shelves = [i for i in M["inst"] if i["place"] in ("shelf", "support")]
    for s in shelves:
        group = [s] + [i for i in M["inst"] if i["place"] == "strip:" + s["id"]]
        up = lift if s["place"] == "shelf" else 0
        for g in group:
            b = g["box"]
            path = [b[0], (b[1][0], b[1][1] + P["slide_in"]), (b[2][0] + up, b[2][1] + up)]
            drop = [b[0], b[1], (b[2][0], b[2][1] + up)]
            for o in M["inst"]:
                if rank[o["id"]] < rank[s["id"]] and max(overlap(path, o["box"]), overlap(drop, o["box"])) > 1e-6:
                    bad.append(f"{g['id']} hits {o['id']}")
    R.test(not bad, f"{len(shelves)} shelves and supports slide in from the front {lift} high and are lowered on to the pins; collisions with parts already standing: "
                    f"{len(bad)}" + "".join("; " + b for b in bad[:3]))
    blocked, n = [], 0
    site = [s for s in paired if not s["mate"]["inst"]["place"].startswith("strip")] + screws
    for s in site:
        if s["kind"] == "screw":
            t = max(rank.get(s["br"]["host1"], 0), rank.get(s["br"]["host2"], 0))
        else:
            t = max(rank[s["inst"]["id"]], rank[s["mate"]["inst"]["id"]])
        n += 1
        out = build.neg(s["d"])
        ray = box_of(add(s["p"], out, 1), add(s["p"], out, P["tool_L"]), P["tool_r"])
        hit = [o["id"] for o in M["inst"] if rank[o["id"]] <= t and overlap(ray, o["box"]) > 1e-6]
        if hit or ray[2][0] < 0 or ray[2][1] > P["H"]:
            blocked.append(f"{s['inst']['id']} blocked by {hit[0] if hit else 'floor or ceiling'}")
    R.test(not blocked, f"{n} screws driven on site: {P['tool_L']} free in line with each at the moment it is driven; blocked: {len(blocked)}"
                        + "".join("; " + b for b in blocked[:4]))
    R.add("INFO", "Order: ХДФ, Б-01, С-01, section 1 bottom to top, С-02, section 2, С-03, section 3, Б-02, section 4, rods, caps, tracks, doors")


def q_is_door(qs):
    return any(q["no"] == "Д-01" for q in qs)


def E_of(t, P):
    for lo, hi, E in P["E_table"]:
        if lo < t <= hi:
            return E
    raise SystemExit(f"No modulus for a board {t} thick")


def sag_cases(M, P, sup, holes):
    """One entry per different shelf: fields of deflection per load, new and long-term."""
    done, out = {}, []
    g, q_of = P["g"], {"П-01": P["q_p01"], "П-02": P["q_p02"], "П-03": P["q_p03"], "П-04": P["q_p04"], "П-05": P["q_p05"]}
    for s in (i for i in M["inst"] if i["place"] == "shelf"):
        no = s["no"]
        L, B, t = s["size"]
        pts = []
        for e, x in (("left", 0), ("right", L)):
            rows = sup[(s["id"], e)]
            strong = [y for k, y in rows if k != "br"] or [y for _, y in rows]
            pts += [(x, round(y, 3)) for y in strong]
        mid = tuple(sorted({round(h["p"][0] - s["box"][0][0], 3) for h in holes if h["inst"] is s and h["kind"] == "shank" and h["mate"]
                            and h["mate"]["inst"]["place"] == "support"}))
        beams, own = [], P["rho"] * L * B * t / 1e9
        for st in (i for i in M["inst"] if i["place"] == "strip:" + s["id"]):
            y = M["yf"] - sum(st["box"][1]) / 2
            a, h = st["box"][1][1] - st["box"][1][0], st["box"][2][1] - st["box"][2][0]
            x0, x1 = P["strip_gap"] + P["strip_cf_inset"], L - P["strip_gap"] - P["strip_cf_inset"]
            beams.append((y, x0, x1, E_of(a, P) * a * h ** 3 / 12))
            own += P["rho"] * st["size"][0] * a * h / 1e9
        rod = P["q_rod"] if no == "П-04" else 0
        key = (no, tuple(pts), mid, tuple(beams))
        if key in done:
            done[key]["ids"].append(s["id"])
            continue
        y1, y2 = P["rod_screw_y"]
        ys = [y1 + (y2 - y1) * k / 3 for k in range(4)]
        closed = [(L / 2, y, g / 4) for y in ys]
        # clothes sit on the moving part; its middle is half the travel in front of the closed front end
        ahead = P["rod_travel"] / 2 - (M["yf"] - (P["t_hdf"] + P["t_w"] + P["rod_L"]))
        r1 = g * (ahead + y2) / (y2 - y1)
        opened = [(L / 2, y1, r1), (L / 2, y2, g - r1)]
        res = {"no": no, "ids": [s["id"]], "L": L, "span": L / (len(mid) + 1), "kg": q_of[no], "rod": rod, "own": own, "area": L * B / 1e6}
        for label, k in (("new", 1.0), ("long", 1 + P["k_def"])):
            E = E_of(t, P) / k
            bm = [(y, a, b, EI / k) for y, a, b, EI in beams]
            sh = Shelf(L, B, t, E, P["nu"], pts, bm, closed + opened, mid)
            f = {"own": sh.solve(q=own * g / (L * B)).u[0::3], "kg": sh.solve(q=g / (L * B)).u[0::3]}
            if rod:
                f["rod"] = sh.solve(points=closed).u[0::3]
                if label == "new":
                    f["out"] = sh.solve(points=opened).u[0::3]
            res[label] = f
            # point а of ГОСТ 19882, 8.2: middle of the length, at the front edge
            xa = sh._near(sh.xs, L / 2 if not mid else L / 4)
            res["ia"] = xa * sh.ny
        res["limit"] = P["sag_per_m"] * (res["span"] - (P["t_w"] / 2 if mid else 0)) / 1000
        done[key] = res
        out.append(res)
    return out


def sag_at(c, when, kg, rod=0.0, rod_key="rod"):
    f = c[when]
    r = f.get(rod_key)
    w = [o + kg * k + (rod * r[i] if r else 0) for i, (o, k) in enumerate(zip(f["own"], f["kg"]))]
    return max(w), w[c["ia"]]


def rating(c, when, rod):
    f = c[when]
    r = f.get("rod")
    best = min((c["limit"] - o - (rod * r[i] if r else 0)) / k for i, (o, k) in enumerate(zip(f["own"], f["kg"])) if k > 1e-9)
    return best


WHAT = {"П-01": "sections 1–2, shelves 1–3", "П-02": "sections 1–2, shelves 4–5", "П-03": "sections 1–2, mezzanine",
        "П-04": "mezzanine", "П-05": "lower and upper shelf"}


def check_sag(R, M, P, cases):
    R.head("5. Shelf sag (limit 5.0 mm per metre: ГОСТ 16371-2014, table 3)")
    s = Shelf(700, 350, 16, 1600, 0.0, [], line_x=(0, 700)).solve(q=1e-3)
    ref = 5e-3 * 350 * 700 ** 4 / (384 * 1600 * 350 * 16 ** 3 / 12)
    a = 600
    s2 = Shelf(a, a, 16, 1600, 0.3, [(a * k / 16, y) for k in range(17) for y in (0, a)], line_x=(0, a)).solve(q=1e-3)
    ref2 = 0.00406 * 1e-3 * a ** 4 / s2.D
    e1, e2 = s.w(350, 0) / ref - 1, s2.w(300, 300) / ref2 - 1
    R.test(abs(e1) < 0.01 and abs(e2) < 0.01, f"The plate solver against textbook cases: beam {e1 * 100:+.2f} %, square plate {e2 * 100:+.2f} %")
    for c in cases:
        sec = "" if c["no"] in ("П-01", "П-02", "П-03") else f"section {c['ids'][0].split('/')[1][0]}, "
        load = f"{c['kg']} kg" + (f" + {c['rod']} kg on the rod" if c["rod"] else "")
        new, _ = sag_at(c, "new", c["kg"], c["rod"])
        lng, front = sag_at(c, "long", c["kg"], c["rod"])
        rt = rating(c, "long", c["rod"])
        c.update(new_mm=new, long_mm=lng, rt=rt)
        ok = lng <= c["limit"]
        name = f"{c['no']}, {sec}{WHAT[c['no']]}"
        R.test(ok, f"{name}, {load}: new {n1(new, 2)}, after years {n1(lng, 2)} (front edge {n1(front, 2)}); limit {n1(c['limit'], 2)}; "
                   + (f"load that stays inside for good: {n1(rt)} kg" if rt > 0 else "no box load stays inside while the rod is loaded"),
               f"{name}: {n1(lng, 2)} against {n1(c['limit'], 2)}")
    c = next(c for c in cases if c["no"] == "П-04")
    R.add("INFO", f"П-04 with the loaded rod pulled out, for that moment: {n1(sag_at(c, 'new', c['kg'], c['rod'], 'out')[0], 2)}")
    for no, q, what in (("П-01", P["g_books"], "books"), ("П-02", P["g_linen"], "linen"), ("П-05", P["g_linen"], "linen")):
        c = next(c for c in cases if c["no"] == no)
        kg = q * 10 * c["area"] / P["g"]
        w0, w1 = sag_at(c, "new", kg)[0], sag_at(c, "long", kg)[0]
        R.add("INFO", f"ГОСТ 19882-91, 1.6, {what} {q} даН/м²: {n1(kg)} kg on {no} (label says {c['kg']}); sag new {n1(w0, 2)}, after years {n1(w1, 2)}, "
                      f"limit {n1(c['limit'], 2)}")
    room = {}
    for c in cases:
        room[c["no"]] = min(room.get(c["no"], 9), c["limit"] / c["new_mm"] - 1)
    R.add("INFO", "How much creep each shelf can take before it passes the limit: " + ", ".join(f"{no} {v * 100:.0f} %" for no, v in room.items())
                  + f". Assumed over the years: {P['k_def'] * 100:.0f} %. ГОСТ 19882-91, 8.5 holds the load for 7 days; no source found for 7-day creep")


def best_open(P, x0, x1):
    """Widest free window over [x0, x1]; each track pushes some doors left and the rest right."""
    lo, hi, w = P["t_w"], P["t_w"] + P["L_open"], P["door_w"]
    left, right = x0, x1
    pos = []
    for tr in sorted(set(P["tracks"])):
        n = P["tracks"].count(tr)
        a, b, k = max(((max(x0, lo + k * w), min(x1, hi - (n - k) * w), k) for k in range(n + 1)), key=lambda t: t[1] - t[0])
        left, right = max(left, a), min(right, b)
        pos.append(k)
    return max(0, right - left), pos, left, right


def check_doors(R, M, P):
    R.head("6. Opening")
    for s in (1, 2, 3, 4):
        x0, L = M["sec_x"][s], M["sec_L"][s]
        w, pos, a, b = best_open(P, x0, x0 + L)
        park = ", ".join(f"track {i + 1}: {k} door(s) left, {P['tracks'].count(i) - k} right" for i, k in enumerate(pos))
        need = L
        txt = f"Section {s}: open {n1(w)} of {n1(L)} ({park})"
        if s in (3, 4):
            xr = next(r["x"] for r in M["rods"] if r["section"] == s)
            txt += f"; rod and {P['hanger_w']} hanger pass with {n1(min(xr - P['hanger_w'] / 2 - a, b - xr - P['hanger_w'] / 2))} on each side"
        R.test(w >= need - 1e-6, txt)
    front = P["H"] - P["track_top_h"] - M["shelves"][1][5][1] - M["tk"]["П-03"]
    over = [i["box"][2][1] - i["box"][2][0] for i in M["inst"] if i["no"][0] == "Ц" and i["place"].startswith("strip:П-04") and i["box"][2][0] >= P["z_mezz"]]
    R.add("INFO", f"Mezzanine, height at the front under the track: {n1(front)}" + (f"; sections 3 and 4 over the strip: {n1(front - max(over))}" if over else ""))

    R.head("7. Door limits (TANDEM «Стандарт» 2026, PDF p. 7; weight: the roller set of the estimate)")
    h, w = P["door_h"], P["door_w"]
    kg = P["fill_h"] * P["fill_w"] * P["t_door"] * 3 * P["rho_max"] / 1e9 + (2 * h + 4 * P["rail_L"]) / 1000 * P["prof_kg_m"]
    R.test(h <= P["lim_h"], f"Height {n1(h)}, at most {P['lim_h']}")
    R.test(P["lim_w"][0] <= w <= P["lim_w"][1], f"Width {n1(w)}, {P['lim_w'][0]} to {P['lim_w'][1]}")
    R.test(kg <= P["lim_kg"], f"Weight about {n1(kg)} kg on the high side (board at {P['rho_max']} kg/m³, frame {P['prof_kg_m']} kg/m), at most {P['lim_kg']}")
    R.test(h / w <= P["lim_ratio"], f"Height to width {n1(h / w, 2)}, at most {P['lim_ratio']} (kept from the Aristo catalogue, where {P['adv_ratio']} is advised; TANDEM gives no such limit): the doors are slim but allowed")
    c = M["tracks"]["top"][1]
    R.test(c[0] >= M["yf"], f"Tracks fit the door zone: {n1(P['track_top_d'])} deep, {n1(c[0] - M['yf'])} clear behind, {n1(P['D'] - c[1])} in front")
    R.add("OPEN", "Doors are ordered from the opening measured after the body stands", "Door opening, measured after the body stands; exact place of the bottom track; fit of the stoppers")
    return kg


def check_rod(R, M, P):
    R.head("8. Rod, hanger, clothes")
    r = M["rods"][0]
    room = M["yf"] - r["box"][1][0]
    R.test(room >= P["rod_L"], f"Closed rod {P['rod_L']} in {n1(room)} between rib and shelf front: {n1(room - P['rod_L'])} spare")
    face = M["tracks"]["top"][1][0] + P["top_lane"][0] - P["prof_d"] / 2
    front = r["box"][1][1] - P["hook_inset"] + P["garment_half"]
    R.test(front < face, f"Front garment reaches Y {n1(front)}, back of the inner door Y {n1(face)}: {n1(face - front)} clear. A coat over "
                         f"{n1(2 * (face - r['box'][1][1] + P['hook_inset']), 0)} thick would touch")
    side = (P["L_right"] - P["hanger_w"]) / 2
    R.test(side > 0, f"Hanger {P['hanger_w']} in {P['L_right']}: {n1(side)} on each side")
    low = P["z_upper"] + M["tk"]["П-05"]
    free = P["z_mezz"] - P["rod_h"] - P["hook_h"] - low - P["garment_bottom"]
    R.test(free >= P["garment_L"], f"Garment length: {n1(P['z_mezz'] - low)} − rod {P['rod_h']} − hook {P['hook_h']} − {P['garment_bottom']} above the shelf = {n1(free)}; "
                                   f"jackets and shirts need {P['garment_L']}. Long coats do not fit")
    kg = P["g_rod"] * 10 * 0.3 / P["g"]
    R.test(P["q_rod"] >= kg, f"Rod load {P['q_rod']} kg; ГОСТ 19882-91 asks {P['g_rod']} даН/m, {n1(kg)} kg for 300 mm")
    R.add("OPEN", "Rod model: dealers list 300 mm rods at 3 to 20 kg and 50 to 90 high. Needed: 10 kg, closed length 302 or less, maker's hole pattern. The rod of the estimate (SKM 1779) is sold without a rating or a drawing",
          "Rod model: load rating, closed length, hole pattern")


def check_stability(R, M, P, cases, door_kg):
    R.head("9. Tipping, fixings, concrete")
    g = P["g"]
    # tilt of a стойка about its front foot until it touches the ceiling
    B, Hv, room = P["B_shelf"], P["H_vert"], P["H"] - P["pad"]
    lo, hi = 0.0, 0.14
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if B * sin(m) + Hv * cos(m) < room else (lo, m)
    R.test(hypot(B, Hv) > room, f"Under this ceiling it cannot fall: a стойка is {n1(hypot(B, Hv))} corner to corner, {room} is free, so it jams after its top moves "
                                f"{n1(Hv * sin(lo), 0)}")
    mass = sum(i["size"][0] * i["size"][1] * i["size"][2] for i in M["inst"] if i["place"] != "back") * P["rho"] / 1e9
    cg = sum((M["yf"] - sum(i["box"][1]) / 2) * i["size"][0] * i["size"][1] * i["size"][2] for i in M["inst"] if i["place"] != "back") * P["rho"] / 1e9 / mass
    ahead = P["rod_travel"] / 2 - (M["yf"] - M["rods"][0]["box"][1][1])
    tip, hold = 2 * P["q_rod"] * P["dyn"] * g * ahead / 1000, mass * g * cg / 1000
    R.test(hold > tip, f"Empty body, no fixings, both loaded rods out and jerked (×{P['dyn']}): tipping {n1(tip)} N·m, held by its own {n1(mass, 0)} kg with "
                       f"{n1(hold)} N·m")
    zr = P["fix_rear_h"][1]
    T = (P["pull"] * P["pull_z"] + 1000 * tip / 2) / zr
    dem = T * P["pry"]
    R.test(dem <= P["br_an_N"], f"One стойка pulled forward with {P['pull']} N at {P['pull_z']}: its top rear bracket holds {n1(T, 0)} N, ×{P['pry']} prying = {n1(dem, 0)} N; "
                             f"the bracket dowel in concrete allows {P['br_an_N']} N")
    pk = P["br_an_scr_L"] - P["br_an_L"] - P["br_t"] - 5
    R.test(P["br_an_h"] >= max(45, P["br_an_scr_L"] - P["br_t"]), f"Hole for the bracket dowel {P['br_an_h']} deep: the maker asks for 45, the screw without a packer reaches {n1(P['br_an_scr_L'] - P['br_t'])}")
    R.test(pk >= 0, f"Bracket dowel {P['br_an_d']}×{P['br_an_L']} with a screw {P['br_an_scr_d']}×{P['br_an_scr_L']}: long enough with packers up to {n1(pk)}; thicker ones, up to {P['br_pack_max']}, need a screw of "
                    f"{ceil((P['br_an_L'] + P['br_t'] + 5 + P['br_pack_max']) / 10) * 10}")
    fh = 65 * P["scr_d"] ** -0.7 * (P["scr_L"] - P["br_t"]) ** 0.1
    Rk = 0.4 * fh * P["scr_d"] * (P["scr_L"] - P["br_t"])                      # EN 1995-1-1, (8.22) and (8.9a)
    shear, long_ = Rk * P["k_short"] / P["gam_M"], Rk * P["k_perm"] / P["gam_M"]
    pull = P["f_face"] * (P["scr_L"] - P["br_t"])
    R.test(T * P["gam_F"] <= shear, f"The same pull on the bracket's screw in the board: {n1(T * P['gam_F'], 0)} N with safety {P['gam_F']}; allowed {n1(shear, 0)} N")
    c4 = [c for c in cases if c["no"] == "П-04"][-1]
    y1, y2 = P["br_s4_y"]
    boxes, own, rod = c4["kg"] * g, c4["own"] * g, P["q_rod"] * g
    perm = (boxes + own + rod) / 4 * P["gam_F"]
    R.test(perm <= long_, f"П-04 in section 4 hangs on 4 brackets: {n1(perm, 0)} N on a screw for years, allowed {n1(long_, 0)} N")
    mid = P["B_shelf"] / 2
    front = (rod * P["dyn"] * (ahead + y2) + (boxes + own) * (y2 - mid)) / (y2 - y1) / 2 * P["gam_F"]
    lift = max(0.0, (rod * P["dyn"] * (ahead + y1) - own * (mid - y1)) / (y2 - y1) / 2)
    R.test(front <= shear and lift * P["gam_F"] <= pull,
           f"The same shelf with the rod out and jerked: front brackets {n1(front, 0)} N each (allowed {n1(shear, 0)}), rear ones pulled up with "
           f"{n1(lift * P['gam_F'], 0)} N (screw pulls out at {n1(pull, 0)})")
    p1, ye = P["pin_edge"], P["br_extra_y"]
    up = max(0.0, (rod * P["dyn"] * (ahead + p1) - own * (mid - p1)) / (ye - p1) / 2)
    R.test(up * P["gam_F"] <= pull, f"П-04 in section 3 rests on pins at the left: the rod would lift its rear with {n1(up * P['gam_F'], 0)} N; the extra bracket holds "
                                    f"{n1(pull, 0)} N. Without that bracket the shelf tips off its pins")
    check_pins(R, M, P, cases, ahead, shear, long_)
    E = 0.5 * door_kg * P["door_v"] ** 2
    F = E / (P["door_stop"] / 1000)
    n = sum(b["host1"] == "Б-02" for b in M["brackets"])
    R.test(F * P["gam_F"] <= n * pull, f"Door of {n1(door_kg)} kg thrown against Б-02 at {P['door_v']} m/s: {n1(F, 0)} N, with safety {n1(F * P['gam_F'], 0)}; "
                                       f"its {n} bracket screws hold {n1(n * pull, 0)}")
    used = P["t_w"] + P["packer_max"] + P["an_embed"]
    R.test(used <= P["an_L"], f"Б-01 dowel: panel {P['t_w']} + packer {P['packer_max']} + concrete {P['an_embed']} = {used}, dowel length {P['an_L']}")
    left = (3 * P["q_p01"] + 2 * P["q_p02"] + P["q_p03"]) * g / 2 / (len(P["an_h"]) * len(P["an_y"]))
    R.test(left <= P["an_V"], f"If a pad under Б-01 settles, its 6 dowels carry section 1: {n1(left, 0)} N each, allowed {P['an_V']}")
    sp = min(abs(P["an_y"][1] - P["an_y"][0]), P["an_y"][0], abs(P["fix_floor_y"][1] - P["fix_floor_y"][0]))
    R.test(sp >= P["an_edge_min"], f"Dowels at least {n1(sp)} apart and from the corner; DuoXpand 8 needs {P['an_edge_min']}")
    R.add("OPEN", f"The dowel values hold in solid concrete at least {P['an_wall_min']} thick. The left partition and the ceiling slab (hollow or solid) must be checked. "
                  f"The rear wall needs {n1(dem, 0)} N per dowel: the bracket dowel gives {P['br_an_N_brick']} in solid brick, no value for hollow brick (there even DuoXpand 8 holds only {P['an_N_weak']})", f"Left partition at least {P['an_wall_min']} thick; ceiling slab solid or hollow; rear wall material")
    R.add("INFO", "ГОСТ 19882-91 exempts furniture fixed to floor, wall or ceiling from the tipping test")


def check_pins(R, M, P, cases, ahead, shear, long_):
    """The maker rates the полкодержатели per pair; every left end on pins must stay inside that, or have brackets for the rest."""
    g, worst, over = P["g"], (0, ""), []
    for c in cases:
        for uid in c["ids"]:
            if uid.split("/")[1][0] == "4":
                continue
            share = 3 / 16 if c["span"] < c["L"] else 1 / 2                    # a middle support takes 5/8 of an even load
            kg = (c["kg"] + c["rod"] + c["own"]) * share
            br = sum(b["kind"] == "shelf" and b["host2"] == uid for b in M["brackets"])
            if kg > P["pin_pair_kg"]:
                over.append((uid, kg, br))
            worst = max(worst, (kg, uid)) if kg <= P["pin_pair_kg"] else worst
    ok = all((kg - P["pin_pair_kg"]) * g * P["gam_F"] <= br * long_ for _, kg, br in over)
    R.test(ok, f"Полкодержатели are rated {P['pin_pair_kg']} kg a pair: the most on one pair is {n1(worst[0])} kg ({worst[1]})"
           + "".join(f"; {u} puts {n1(kg)} kg on its left end, {br} brackets take the rest" for u, kg, br in over))
    c = next(c for c in cases if c["no"] == "П-04")
    f, r, mid = P["pin_edge"], P["B_shelf"] - P["pin_edge"], P["B_shelf"] / 2
    at = lambda k: ((c["rod"] * k * (ahead + r)) + (c["kg"] + c["own"]) * (r - mid)) / (r - f) / 2
    F = at(P["dyn"]) * g * P["gam_F"]
    front = [b for b in M["brackets"] if b["kind"] == "shelf" and b["host2"].startswith("П-04/3") and M["yf"] - b["c"][1] < mid]
    R.test(front and F <= shear, f"П-04 in section 3 with the loaded rod out: {n1(at(1))} kg at the front of its left end, more than the {n1(P['pin_pair_kg'] / 2)} of one pin. "
                                 f"The front bracket holds it alone: jerked and with safety {n1(F, 0)} N, allowed {n1(shear, 0)}")


def check_site(R, M, P):
    """The deviations that the documents accept on site must leave a wardrobe that can still be put together."""
    R.head("10. Site norms of the instruction")
    raw = json.loads((build.HERE / "params.json").read_text(encoding="utf-8"))["documents"]
    D = {k: e["value"] for g in raw.values() if isinstance(g, dict) for k, e in g.items()}
    real = P["H_vert"] + 2 * P["e_thin"]
    R.test(P["pad"] + real < P["H"] - D["room_h_low"], f"Lowest room accepted, smallest a + smallest b = {n1(P['H'] - D['room_h_low'])}: a panel on its pads is {n1(P['pad'] + real)}")
    gaps = {"floor": P["pad"] + D["level_dev"], "ceiling": P["gap_top"] + D["room_h_max"], "rear wall": D["rear_dev"] + D["back_free"]}
    pack = {"floor": gaps["floor"] - P["pad"], "ceiling": gaps["ceiling"] - P["gap_top"], "rear wall": gaps["rear wall"]}
    R.test(max(pack.values()) <= P["br_pack_max"], "Bracket screws stay in the board at the largest gap: " + ", ".join(f"{k} {n1(gaps[k])}, packer {n1(pack[k])}" for k in gaps)
           + f"; at most {P['br_pack_max']}. Without a packer the screw would be {n1(gaps['floor'] - P['br_hole'])} outside the panel at the floor")
    axis = P["br_hole"] - P["pad"]
    R.test(axis - P["scr_d"] / 2 >= P["web_min"], f"With the packer the screw axis is always {n1(axis)} from the end of the panel")
    R.test(D["cut_tol"] >= 0 and D["tol_gap"] > 0, f"Просвет accepted while panels are set: +{D['tol_gap']}/-0; shelf +0/-{D['cut_tol']}: it goes in, and is at most {n1(D['tol_gap'] + D['cut_tol'])} short")
    diag = (D["square_a"] ** 2 + D["square_b"] ** 2) ** 0.5
    skew = D["tol_mark"] * diag / (D["square_a"] * D["square_b"])
    stagger = skew * max(M["sec_L"].values())
    R.test(stagger <= D["tol_shelf"], f"Right angle of the floor lines, {n1(D['square_a'])} / {n1(D['square_b'])} / {n1(diag)} within {n1(D['tol_mark'])}: the front corners of a shelf leave the front line by at most {stagger:.2f}")
    a, b = D["square_small"]
    small = D["square_small_tol"] * (a * a + b * b) ** 0.5 / (a * b) * max(M["sec_L"].values())
    R.test(small <= D["tol_shelf"], f"The same with {a} / {b} within {D['square_small_tol']} in a narrow hallway: at most {small:.2f}")
    need = P["track_top_d"] + P["track_setback"]
    R.test(P["door_zone"] - D["zone_dev"] >= need, f"Smallest door zone accepted {n1(P['door_zone'] - D['zone_dev'])}; the top track and its setback need {n1(need)}")
    R.add("INFO", f"Floor and ceiling that slope together by {D['level_dev']} leave a + b unchanged at every point, but the usable height is {D['level_dev']} less. "
                  "So panels and doors are both sized from smallest a + smallest b")
    R.add("OPEN", f"The bottom track follows the floor, the top one is level within {D['tol_track']}. How to level Н-02 on a floor that is further out at the door line must come from the supplier",
          f"Floor at the door line out of level by more than {D['tol_track']}: how to level Н-02")


def check_counts(R, M, P, paired, unused, pins, screws, building, holes):
    R.head("11. Quantities, and agreement with SPEC.md")
    # heads that nothing covers
    seen = 0
    for s in paired:
        q = add(s["p"], s["d"], -1)
        seen += not any(i is not s["inst"] and inside(i["box"], q) for i in M["inst"])
    br = [b["kind"] for b in M["brackets"]]
    found = {"Конфирмат 7×50": len(paired), "Заглушка белая для конфирмата": seen,
             "Полкодержатель Ø5": len(pins), "Уголок для полок и опор": br.count("shelf") + br.count("foot"),
             "Уголок к полу, потолку и задней стене": br.count("floor") + br.count("ceiling") + br.count("rear"),
             "Саморез 3,5×16": len(screws), "Дюбель с шурупом для уголка": len(building),
             "Дюбель с шурупом для Б-01": sum(h["kind"] == "anchor" for h in holes), "Заглушка для дюбеля Б-01": sum(h["kind"] == "anchor" for h in holes),
             "Штанга выдвижная торцевая 300": len(M["rods"]), "Саморез для штанги": sum(len(r["screws"]) for r in M["rods"]),
             "Комплект роликов на дверь": P["n_doors"],
             "Винт сборочный для средней рамки": P["n_doors"] * sum(not s["set"] for s in M["leaf"]["screws"]), "Стопор нижний": P["n_doors"], "Стопор верхний": P["n_doors"] - 2, "Зажим для шлегеля": 2 * (M["parts"]["Д-02"]["qty"] + M["parts"]["Д-06"]["qty"])}
    listed = {h["name"]: h["qty"] for h in M["hardware"]}
    diff = [f"{k}: list {listed.get(k, 0)}, joints {found.get(k, 0)}" for k in {**found, **listed} if listed.get(k, 0) != found.get(k, 0)]
    R.test(not diff, "Hardware list against joints found in the geometry: " + (", ".join(f"{k} {v}" for k, v in found.items() if v and k in SPEC_HW) if not diff
                                                                         else "; ".join(diff)))
    n = sum(q["qty"] for no, q in M["parts"].items() if q["W"] and no != "Д-01")
    R.test(n == len(M["inst"]), f"Panels: {n} in the list, {len(M['inst'])} placed; every piece of a number has one size and one hole pattern")
    bad = [q["no"] for q in M["parts"].values() if q["W"] and abs(q["cut_W"] + (P["e_main"] if q["edges"].get("перед") == P["e_main"] else 0) - q["W"]) > 1e-6]
    R.test(not bad, f"Cutting size + {P['e_main']} mm front edging = finished size for all panels")
    if P["_nominal"]:
        d = [no for no, (L, W, cl, cw, q) in SPEC_PANELS.items()
             if (M["parts"][no]["L"], M["parts"][no]["W"], M["parts"][no]["cut_L"], M["parts"][no]["cut_W"], M["parts"][no]["qty"]) != (L, W, cl, cw, q)]
        d += [f"levels, section {s}" for s, z in SPEC_LEVELS.items() if [v for _, v in M["shelves"][s]] != z]
        for no, hs in SPEC_CF.items():
            got = sorted({h["p"][0] for h in M["parts"][no]["holes"] if h["dia"] == 7})
            if got != hs or {h["p"][1] for h in M["parts"][no]["holes"] if h["dia"] == 7} != {60, 287}:
                d.append("holes " + no)
        d += [k for k, v in SPEC_DOOR.items() if P[k] != v]
        d += ["holes for the middle rails"] if M["leaf"]["mids"] != SPEC_MIDS else []
        d += [f"{k} {found[k]} instead of {v}" for k, v in SPEC_HW.items() if found[k] != v]
        d += [f"load {k} {P[k]} instead of {v}" for k, v in SPEC_LOADS.items() if P[k] != v]
        R.test(not d, f"SPEC.md: {len(SPEC_PANELS)} panels, 9 shelf levels, 15 rows of конфирматы, {len(SPEC_DOOR) + len(SPEC_MIDS)} door sizes and hole heights, {len(SPEC_HW)} hardware counts and {len(SPEC_LOADS)} loads are reproduced" + "".join("; differs: " + x for x in d))
        on_disk = build.HERE / "parts.json"
        same = on_disk.exists() and json.loads(on_disk.read_text(encoding="utf-8")) == json.loads(json.dumps(build.export(M, P["_product"])))
        R.test(same, "parts.json is up to date with params.json" if same else "parts.json is missing or old: run python model/build.py")


def cuts(loops, axis, v):
    """Where the line «coordinate `axis` = v» crosses a section, as sorted positions along the line."""
    out = []
    for p in loops:
        for a, b in zip(p, p[1:] + p[:1]):
            if (a[axis] > v) != (b[axis] > v):
                out.append(a[1 - axis] + (v - a[axis]) / (b[axis] - a[axis]) * (b[1 - axis] - a[1 - axis]))
    return sorted(out)


def area(loops):
    """Outline without its cavities."""
    one = lambda p: abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))) / 2
    return one(loops[0]) - sum(one(p) for p in loops[1:])


def screw_channel(loop, near):
    """Centre of the round screw channel of a rail: least-squares circle through the points of its wall."""
    pts = [(x - 7.25, y - near) for x, y in loop if 2.2 < hypot(x - 7.25, y - near) < 2.8]
    a = [[sum(f(p) * g(p) for p in pts) for g in (lambda p: p[0], lambda p: p[1], lambda p: 1)] + [sum(f(p) * (p[0] ** 2 + p[1] ** 2) for p in pts)]
         for f in (lambda p: p[0], lambda p: p[1], lambda p: 1)]
    for i in range(3):
        for j in range(3):
            if i != j:
                k = a[j][i] / a[i][i]
                a[j] = [u - k * v for u, v in zip(a[j], a[i])]
    return 7.25 + a[0][3] / a[0][0] / 2, near + a[1][3] / a[1][1] / 2


def measure_sections(P):
    """The sizes typed in doors.leaf, measured again in the traced sections."""
    s = P["_profiles"]
    low, top, mid, vert = s["low"], s["top"], s["mid"], s["vert"]
    H = max(y for _, y in top[0])
    ring = {"low": screw_channel(low[0], 41), "top": screw_channel(top[0], 14.4), "mid": screw_channel(mid[0], 12.4)}
    x = cuts(vert, 1, 8.35)
    slot = cuts(vert, 0, 2.5)
    lane = lambda k, z, i: sum(cuts(s[k], 1, z)[i:i + 2]) / 2
    got = {"low_seat": max(cuts(low, 0, 7.25)), "low_ch": ring["low"][1], "top_seat": H - min(cuts(top, 0, 7.25)), "top_ch": H - ring["top"][1],
           "mid_lo": min(y for px, y in mid[0] if 4 < px < 10.5), "mid_ch": ring["mid"][1], "mid_up": max(cuts(mid, 0, 7.25)), "wall_in": x[:2], "wall_out": x[2:4],
           "slot_y": [max(v for v in slot if v < 8), min(v for v in slot if v > 8)], "top_lane": [lane("ttop", 5, 1), lane("ttop", 5, 3)], "bot_lane": [lane("tbot", 5.5, 1), lane("tbot", 5.5, 5)]}
    band = cuts(vert, 0, 25.5)
    got["dr_y"] = sum(band[1:3]) / 2
    grooves = {"bottom rail": cuts(low, 1, 48)[1:3], "middle rail, below": cuts(mid, 1, 1)[1:3], "middle rail, above": cuts(mid, 1, 23.8)[1:3], "top rail": cuts(top, 1, 5)[1:3]}
    return got, {k: b - a for k, (a, b) in grooves.items()}, band[2] - band[1]


def check_leaf(R, M, P):
    """One sliding door put together from the parts list: seats, screws, order, rollers. Its frame is that of build.leaf()."""
    R.head("12. Assembly of a sliding door (TANDEM «Стандарт» 2026, PDF p. 3, 4, 9, 10, 28; sections traced from the vector drawings)")
    raw = json.loads((build.HERE / "params.json").read_text(encoding="utf-8"))["documents"]
    D = {k: e["value"] for g in raw.values() if isinstance(g, dict) for k, e in g.items()}
    L, W, H, sec, tr = M["leaf"], P["door_w"], P["door_h"], P["_profiles"], P["trace_tol"]
    size = {k: tuple(max(p[i] for p in v[0]) - min(p[i] for p in v[0]) for i in (0, 1)) for k, v in sec.items()}
    off = max(abs(size[k][i] - v[i]) for k, v in CATALOGUE.items() for i in (0, 1))
    R.test(off <= 0.1, f"{len(CATALOGUE)} traced sections still have the overall sizes printed in the catalogue, to which they were scaled")
    got, grooves, band = measure_sections(P)
    pairs = [(k, a, b) for k, v in got.items() for a, b in (zip(v, P[k]) if isinstance(v, list) else [(v, P[k])])]
    worst = max(pairs, key=lambda q: abs(q[1] - q[2]))
    R.test(abs(worst[1] - worst[2]) <= 0.15, f"{len(pairs)} typed seat, channel, wall and lane sizes measured again in the sections: largest difference {n1(abs(worst[1] - worst[2]), 2)} ({worst[0]})")
    low, top = P["dr_bot"] - P["low_ch"], P["dr_top"] - P["top_ch"]
    R.test(abs(low) <= tr + 0.1 and -tr <= top <= 1.5, f"The maker's holes at {n1(P['dr_bot'])} and {n1(P['dr_top'])} meet the traced screw channels: the bottom rail ends {n1(abs(low))} "
                                                      f"{'below' if low < 0 else 'above'} the vertical profile, the top rail {n1(top)} below its end")

    # heights
    boards = sorted((q["box"] for q in L["pieces"] if q["no"] == "Д-01"), key=lambda b: b[2][0])
    rails = sorted((q for q in L["pieces"] if q["no"] in ("Д-03", "Д-04", "Д-05")), key=lambda q: q["box"][2][0])
    under = [q["box"][2][0] + got[{"low": "low_seat", "mid": "mid_up"}[q["sec"]]] for q in rails[:-1]]
    over = [q["box"][2][0] + got["mid_lo"] if q["sec"] == "mid" else q["box"][2][1] - got["top_seat"] for q in rails[1:]]
    clear = [b - a - P["fill_h"] for a, b in zip(under, over)]
    stands = max(abs(b[2][0] - a) for b, a in zip(boards, under))
    chain = " + ".join([n1(under[0])] + [f"{n1(P['fill_h'])} + {n1(c)}" + (f" + {n1(u - o)}" if u else "") for c, o, u in zip(clear, over, under[1:] + [0])])
    R.test(stands <= 0.15 and abs(over[-1] - (H - P["dr_top"] - got["top_seat"] + got["top_ch"])) <= 0.15,
           f"Height: {chain} + {n1(H - over[-1])} = {n1(H)} (seat, board + play + middle rail, …, top rail); door {n1(H)}")
    tol = D["cut_tol"] + D["hole_tol"] + tr
    R.test(min(clear) >= tol, f"Middle rail holes at {' and '.join(n1(z) for z in L['mids'])} leave {' / '.join(n1(c) for c in clear)} above the boards; saw {n1(D['cut_tol'])}, drill {n1(D['hole_tol'])} "
                              f"and tracing {n1(tr)} may take {n1(tol)}")
    depth = [got["mid_lo"] if q["sec"] == "mid" else got["top_seat"] for q in rails[1:]]
    hold = min(d - c - tol for d, c in zip(depth, clear))
    R.test(hold >= P["hold_min"], f"The upper edges stay in their grooves: at least {n1(hold)} deep with every tolerance against them, {P['hold_min']} wanted. The lower edges rest on the rails")

    if P["_nominal"]:                                                                   # the doors are cut to the opening that is measured later
        least, n = 99, 0
        for h in range(-30, 31):
            Q = build.load(None, {"H_door_line": P["H_door_line"] + h})
            q = build.leaf(Q)
            n += 1
            least = min([least] + [b - a - Q["fill_h"] for a, b in zip(q["seats"], q["tops"])])
        R.test(least >= tol, f"The same rule for every opening from {n1(P['H_door_line'] - 30)} to {n1(P['H_door_line'] + 30)} high: at least {n1(least)} above a board in all {n} cases")

    # width
    wall = got["wall_in"][0]
    side = P["fill_w"] / 2 - (W / 2 - P["prof_w"])                                      # how far a board reaches into the vertical profile
    play = wall - side
    R.test(abs(P["rail_L"] + 2 * P["prof_w"] - W) < 1e-6 and play >= D["cut_tol"] / 2, f"Width: {n1(P['prof_w'])} + {n1(P['rail_L'])} + {n1(P['prof_w'])} = {n1(P['rail_L'] + 2 * P['prof_w'])}; "
           f"a board of {n1(P['fill_w'])} stands between inner walls {n1(P['fill_w'] + 2 * play)} apart, {n1(play)} free on each side")
    lip = 1.1                                                                           # both lips of the slot begin within this distance from the edge
    R.test(side - play - lip >= P["hold_min"], f"A board pushed over to one side is still {n1(side - play - lip)} behind the lips of the other profile, {P['hold_min']} wanted")

    # screws
    ch = {"low": got["low_ch"], "mid": got["mid_ch"], "top": size["top"][1] - got["top_ch"]}
    gap_z = max(min(abs(s["p"][2] - q["box"][2][0] - ch[q["sec"]]) for q in rails if q["no"] == s["to"]) for s in L["screws"])
    gap_y = abs(P["dr_y"] - L["rail_y"])
    R.test(len(L["screws"]) == 2 * len(rails) and gap_z <= 0.15 and gap_y <= tr, f"{len(L['screws'])} assembly screws, 2 to each of {len(rails)} rails: every hole faces its screw channel within "
                                                                               f"{n1(gap_z, 2)} in height and {n1(gap_y, 2)} in depth")
    grip = P["as_L"] - got["wall_in"][1]
    R.test(grip >= P["thread_min"], f"Screw {P['as_d']}×{P['as_L']}: its head rests on the inner wall, {n1(got['wall_in'][1])} from the rail, so {n1(grip)} of it turn into the rail; {P['thread_min']} wanted")
    R.test(P["as_head"] < P["dr_out"] <= band and P["dr_in"] > P["as_d"], f"Head Ø{n1(P['as_head'])} passes the hole Ø{n1(P['dr_out'])} and stops at Ø{n1(P['dr_in'])}; the шлегель groove is {n1(band)} wide, so the hole stays inside it "
                                                                         "and the шлегель covers it")
    near = min(min(abs(s["p"][2] - z) - P["as_d"] / 2 for b in boards for z in b[2]) for s in L["screws"] if not s["set"])
    ends = min(under[0] - P["dr_bot"], H - P["dr_top"] - boards[-1][2][1]) - P["as_d"] / 2
    R.test(near >= tr and ends >= 0, f"The screws pass between the boards: {n1(near)} from the nearest edge at the middle rails, {n1(ends)} at the ends, where the maker sets the holes")
    a, b = ([(h["z"], h["y"]) for h in L["holes"] if h["no"] == no] for no in ("Д-02", "Д-06"))
    turned = {round(H - z, 3) for z, _ in a}
    R.test(a == b and turned != {round(z, 3) for z, _ in b}, f"Д-02 and Д-06: the same {len(a)} heights, drilled from opposite edges. A left profile turned end for end does not become a right one: its two lower holes would be at the top")

    # making it
    edge = max(x for x, _ in sec["vert"][0])
    tip = P["dr_out"] / 2 / tan(radians(59))
    opened, short = D["leaf_stop"] - tip - (edge - got["wall_out"][0]), edge - got["wall_in"][1] - D["leaf_stop"]
    R.test(opened > 0 and short > 0, f"Drill Ø{P['dr_out']} stopped at {D['leaf_stop']} from the outer edge: its full diameter goes {n1(opened)} past the outer wall, its tip stays {n1(short)} short of the inner one")
    hit = [f"{p['name']} / {q['name']}" for p, q in combinations(L["pieces"], 2) if (p["sec"] is None) == (q["sec"] is None) and overlap(p["box"], q["box"]) > 1e-6]
    R.test(not hit, f"{len(L['pieces'])} parts of a door do not run into each other" + "".join("; " + h for h in hit))
    lean = 2 * play / P["fill_h"] * H
    far = hypot(H, W)
    R.test(D["leaf_diag"] * far / (2 * W) < lean, f"Until the screws are tight the frame can lean {n1(lean)} over its height, the boards do not square it: the diagonals ({n1(far)}) must be measured. "
                                                  f"A difference of {D['leaf_diag']} is a lean of {n1(D['leaf_diag'] * far / (2 * W))}, taken out by {n1(D['leaf_diag'] * far / (2 * H))} at one roller")
    R.test(D["bench"][0] > H and D["bench"][1] > W, f"The table of {D['bench'][0]} × {D['bench'][1]} holds the door of {n1(H)} × {n1(W)}; {P['tool_L']} must be free beyond both long edges for the driver")
    body = P["roll_body"]
    cave = cuts(sec["low"], 1, 20)
    R.test(body[1] <= cave[2] - cave[1] and body[2] <= min(y for x, y in sec["low"][0] if 3 < x < 11.5) and 2 * body[0] < P["rail_L"], f"Lower roller {' × '.join(str(v) for v in body)} goes into the bottom rail from below: "
           f"{n1(cave[2] - cave[1])} wide, {n1(min(y for x, y in sec['low'][0] if 3 < x < 11.5))} high under the screw channel")
    frame = (2 * H * area(sec["vert"]) + P["rail_L"] * (area(sec["low"]) + area(sec["top"]) + P["n_rails"] * area(sec["mid"]))) * P["rho_alu"] / 1e9
    used = (2 * H + 4 * P["rail_L"]) / 1000 * P["prof_kg_m"]
    fill = P["fill_h"] * P["fill_w"] * P["t_door"] * (P["n_rails"] + 1) * P["rho_max"] / 1e9
    R.test(frame <= used, f"Weight: the frame is {n1(frame)} kg by its sections, section 7 counts {n1(used)}. A door will weigh about {n1(fill + frame, 0)} kg: a load for two people")
    bar = next(i["bar"] for i in json.loads((build.HERE / "prices.json").read_text(encoding="utf-8"))["items"] if "bar:Д-02" in i["need"])
    bars = {no: int((bar + P["kerf"]) // (M["parts"][no]["L"] + P["kerf"])) for no in ("Д-02", "Д-06")}
    n = sum(M["parts"][no]["qty"] for no in bars)
    R.test(min(bars.values()) >= 2, f"A bar of {bar} gives {min(bars.values())} vertical profiles, a left and a right one: {ceil(n / min(bars.values()))} bars for {n}")

    # in the wardrobe
    room = P["H_door_line"]
    R.test(hypot(H, P["prof_d"]) <= room - P["raise_min"], f"Raised over its short edge a door needs {n1(hypot(H, P['prof_d']))}, the ceiling is at {n1(room)}")
    t0, b0 = M["tracks"]["top"][1][0], M["tracks"]["bottom"][1][0]
    back = [t0 + c - P["prof_d"] / 2 for c in P["top_lane"]]
    miss = [y + L["rail_y"] - b0 - c for y, c in zip(back, P["bot_lane"])]
    R.test(max(abs(v) for v in miss) <= 1, f"Bottom track with its rear edge {n1(b0 - t0)} forward of the top one: the rollers of a plumb door stand {' and '.join(n1(abs(v)) for v in miss)} from the middle of their grooves; "
                                           f"{n1(P['D'] - M['tracks']['bottom'][1][1])} to the front edges of the боковины")
    c = cuts(sec["ttop"], 1, 25)
    free = [min(y - t0 - a, b - y - P["prof_d"] + t0) for y, a, b in zip(back, (c[1], c[3]), (c[2], c[4]))]
    R.test(min(free) >= 0.5, f"A door {P['prof_d']} deep stands in its channel of the top track with {' and '.join(n1(v) for v in free)} free on the tighter side; the doors of the two tracks pass {n1(back[1] - back[0] - P['prof_d'])} apart")
    lift = P["door_z"] + H + P["track_bot_h"]
    R.test(lift < room - 2, f"Hanging: raised by {P['track_bot_h']} over the bottom track the door reaches {n1(lift)}, {n1(room - lift)} under the ceiling; the upper rollers have to fit into that")
    R.add("INFO", f"On its rollers the upper assembly screws stand at {n1(P['door_z'] + H - P['dr_top'])}, the top track begins at {n1(room - P['track_top_h'])}: they cannot be reached any more, so the frame is tightened before the door is hung. "
                  f"The adjusting screws stand at {n1(P['door_z'] + P['dr_low'])}, above the bottom track; a door is moved away from the боковина first")
    R.add("OPEN", f"Fit of real parts: a board of {P['t_door']} in grooves traced as {n1(min(grooves.values()))} to {n1(max(grooves.values()))}, the head of the bought screw in Ø{P['dr_out']}, the seats of the middle rail. "
                  "The catalogue makes these profiles for ЛДСП 10 and gives no tolerances: one door is made and measured first",
          "First door: board in the profiles, screw head, seats of the middle rail")
    R.add("OPEN", "Travel of the adjusting screw and height of the upper roller are in no document of the maker", "Rollers: travel of the adjusting screw, height of the upper roller")


def run(fix=None, override=None):
    P = build.load(fix, override)
    M = build.build(P)
    R = Report()
    if P["L_left"] < P["L_left_min"]:
        R.add("FAIL", f"Left sections would be {P['L_left']} wide, under {P['L_left_min']}: stop and ask the designer (SPEC 9.2)")
    holes = world_holes(M)
    screws, building = bracket_screws(M, P)
    check_chains(R, M, P)
    sh = check_overlap(R, M, P, holes)
    paired, unused, pins, sup = check_joints(R, M, P, holes, screws, sh)
    check_make_and_move(R, M, P, holes, screws, paired)
    cases = sag_cases(M, P, sup, holes)
    check_sag(R, M, P, cases)
    kg = check_doors(R, M, P)
    check_rod(R, M, P)
    check_stability(R, M, P, cases, kg)
    check_site(R, M, P)
    check_counts(R, M, P, paired, unused, pins, screws, building, holes)
    check_leaf(R, M, P)
    return R, M, P, cases


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    fix = sys.argv[sys.argv.index("--fix") + 1] if "--fix" in sys.argv else None
    R, M, P, cases = run(fix)
    print(f"Шкаф-купе {P['W']} × {P['H']} × {P['D']}: " + (f"proposed fix {fix}, {P['_fixes'][fix]['title']}" if fix else "design of SPEC.md, revision 5") + f". Изделие {P['_product']}")
    print("\n".join(R.rows))
    print("\nResult")
    print(f"  {R.count['PASS']} passed, {R.count['FAIL']} failed, {R.count['OPEN']} open")
    for f in R.fails:
        print(f"  FAILED  {f}")
    for o in R.opens:
        print(f"  open    {o}")
    if R.fails and P["_fixes"] and fix is None and P["_nominal"]:
        print("\nProposed fixes, each put through all the checks above (none is applied)")
        for k, v in P["_fixes"].items():
            r, m, p, cs = run(k)
            worst = {}
            for c in cs:
                worst[c["no"]] = max(worst.get(c["no"], (0, 0)), (c["long_mm"], c["limit"]))
            print(f"  {k}  {v['title']}: {r.count['PASS']} passed, {r.count['FAIL']} failed")
            print("     sag after years / limit: " + ", ".join(f"{no} {n1(a, 2)} / {n1(b, 2)}" for no, (a, b) in worst.items()))
            for f in r.fails:
                print(f"     FAILED  {f}")
    code = 1 if R.fails else 0
    print(f"\nExit code {code}")
    return code


if __name__ == "__main__":
    sys.exit(main())
