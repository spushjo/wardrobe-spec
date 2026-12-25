"""Derives every part of the wardrobe from params.json.

    python model/build.py            writes model/parts.json and prints the parts list
    python model/build.py --fix A    prints the list for a proposed fix; writes nothing

Each part has its own frame: L along the length, W across it, T through the thickness.
    panels standing up   L from the bottom end up, W from the front edge back, T from the left face
    shelves              L from the left end,      W from the front edge back, T from the underside
    strips               L from the left end,      W from the joint edge,      T from the front face
    door profiles        only a length; their holes ("drill") are measured from the lower end and from the rear face
The sliding door has a frame of its own, see leaf(): X from its left edge, Y from its rear face, Z from the lower end of
the vertical profiles.
Hole tables are written in that frame, because that is how the workshop measures them.
check.py puts the parts back into the room and tests whether the holes meet.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)


def neg(v):
    return tuple(-c for c in v)


# ---------------------------------------------------------------- parameters

def load(fix=None, override=None):
    """Flat {name: value}. Formulas are evaluated in file order."""
    raw = json.loads((HERE / "params.json").read_text(encoding="utf-8"))
    if fix and fix not in raw["fixes"]:
        raise SystemExit(f"params.json has no fix '{fix}'")
    patch = dict(raw["fixes"][fix]["set"]) if fix else {}
    patch.update(override or {})
    site = {k: v for k, v in raw["site"].items() if k != "note"}
    site.update({k: patch.pop(k) for k in list(patch) if k in site})
    # SPEC section 9 rules
    if site["room_h_min"] is not None:
        patch["H"] = site["room_h_min"]
        patch.setdefault("H_door_line", site["room_h_min"])
    if site["door_line_h_min"] is not None:
        patch["H_door_line"] = site["door_line_h_min"]
    if site["width_min"] is not None and site["width_min"] < 2605:
        patch["W"] = site["width_min"] - 5
    for key, name in (("rear_gap_b01", "r_b01"), ("rear_gap_b02", "r_b02")):
        if site[key] is not None:
            patch[name] = site[key]
    for key, names in (("t_white", ("t_w", "t_p01", "t_p02", "t_p03", "t_p04", "t_p05")), ("t_decor", ("t_d",))):
        if site[key] is not None and not 15.7 <= site[key] <= 16.3:
            for n in names:
                patch.setdefault(n, site[key])
    if site["door_opening_w"] is not None:
        patch["L_open"] = site["door_opening_w"]

    P, meta = {}, {}
    for block in ("sizes", "joints", "hanging", "doors", "loads", "logistics"):
        for group in raw[block].values():
            for name, e in group.items():
                if name in P:
                    raise SystemExit(f"params.json: '{name}' is defined twice")
                if name in patch:
                    v = patch.pop(name)
                elif "formula" in e:
                    v = eval(e["formula"], {"__builtins__": {}}, {**P, "floor": math.floor})
                else:
                    v = e["value"]
                P[name] = int(v) if isinstance(v, float) and v == int(v) else v
                meta[name] = e
    if patch:
        raise SystemExit(f"Unknown parameters: {sorted(patch)}")
    P["_nominal"] = fix is None and not override and all(v is None for v in site.values())
    P["_meta"], P["_site"], P["_fixes"] = meta, site, raw["fixes"]
    P["_profiles"] = {k: v["loops"] for k, v in raw["profiles"].items() if k != "note"}
    P["_product"] = raw["about"]["product_no"]["value"]
    return P


# ---------------------------------------------------------------- building blocks

def num(v):
    v = round(v, 3)
    return int(v) if v == int(v) else v


def hole(L, W, T, d, dia, depth, head=0, use=""):
    """Entry point in the part's frame, drilling direction, diameter, depth."""
    return {"p": [num(L), num(W), num(T)], "dir": d, "dia": dia, "depth": num(depth), "head": head, "use": use}


def inst(uid, no, size, O, eL, eW, eT, place):
    L, W, T = size
    far = [O[i] + eL[i] * L + eW[i] * W + eT[i] * T for i in range(3)]
    box = [(min(O[i], far[i]), max(O[i], far[i])) for i in range(3)]
    return {"id": uid, "no": no, "size": size, "O": O, "eL": eL, "eW": eW, "eT": eT, "box": box, "place": place}


def build(P):
    parts, insts = {}, []
    B, D, pad, Hv = P["B_shelf"], P["D"], P["pad"], P["H_vert"]
    yf = P["t_hdf"] + B                                   # front edge of shelves and стойки
    tw, td = P["t_w"], P["t_d"]
    cf_ys = [P["cf_edge"], B - P["cf_edge"]]
    pin_ys = [P["pin_edge"], B - P["pin_edge"]]
    e2, e04 = P["e_main"], P["e_thin"]

    def part(no, name, mat, size, edges, grain, holes, note="", order_later=False):
        L, W, T = size
        cut_W = W - (e2 if edges.get("перед") == e2 else 0)
        parts[no] = {"no": no, "name": name, "qty": 0, "material": mat, "L": num(L), "W": num(W), "T": num(T),
                     "cut_L": num(L), "cut_W": num(cut_W), "edges": edges, "grain": grain, "holes": holes,
                     "note": note, "order_after_body": order_later}

    def put(uid, no, O, eL, eW, eT, place):
        q = parts[no]
        q["qty"] += 1
        insts.append(inst(uid, no, (q["L"], q["W"], q["T"]), O, eL, eW, eT, place))

    # ---- positions
    x_b01 = 0
    x_s1 = tw
    x_c01 = x_s1 + P["L_left"]
    x_s2 = x_c01 + tw
    x_c02 = x_s2 + P["L_left"]
    x_s3 = x_c02 + tw
    x_c03 = x_s3 + P["L_right"]
    x_s4 = x_c03 + tw
    x_b02 = x_s4 + P["L_right"]
    sec_x = {1: x_s1, 2: x_s2, 3: x_s3, 4: x_s4}
    sec_L = {1: P["L_left"], 2: P["L_left"], 3: P["L_right"], 4: P["L_right"]}

    g = P["gap_base"]
    gaps = [g, g, g, g + P["gap_extra"], g + P["gap_extra"], g]
    z, left = 0, []
    for no, gap in zip(("П-01", "П-01", "П-01", "П-02", "П-02", "П-03"), gaps):
        z += gap
        left.append((no, z))
        z += P["t_" + {"П-01": "p01", "П-02": "p02", "П-03": "p03"}[no]]
    right = [("П-05", left[0][1]), ("П-05", P["z_upper"]), ("П-04", P["z_mezz"])]
    shelves = {1: left, 2: left, 3: right, 4: right}
    tk = {"П-01": P["t_p01"], "П-02": P["t_p02"], "П-03": P["t_p03"], "П-04": P["t_p04"], "П-05": P["t_p05"]}

    # ---- strips under or over the shelves
    strip_no = {"L": "Ц-01", "R": "Ц-02"}
    strip_h = {"L": P["strip_h_l"], "R": P["strip_h_r"]}
    strips = {}
    for no, key in (("П-02", "strips_p02"), ("П-03", "strips_p03"), ("П-04", "strips_p04"), ("П-05", "strips_p05")):
        rows = []
        for y, side in P[key]:
            lr = "L" if no in ("П-02", "П-03") else "R"
            y0 = {"rear": B - tw, "mid": (B - tw) / 2}.get(y, y)
            rows.append({"y0": y0, "th": tw, "h": strip_h[lr], "side": side, "no": strip_no[lr]})
        strips[no] = rows

    def strip_L(no):
        return (P["L_left"] if no == "Ц-01" else P["L_right"]) - 2 * P["strip_gap"]

    def strip_x(no):
        L, i = strip_L(no), P["strip_cf_inset"]
        return [i, L / 2, L - i]

    # ---- shelves
    names = {"П-01": "Полка на средней опоре", "П-02": "Полка", "П-03": "Полка антресольная",
             "П-04": "Полка антресольная со штангой", "П-05": "Полка"}
    where = {"П-01": "секции 1 и 2, полки 1–3", "П-02": "секции 1 и 2, полки 4–5", "П-03": "секции 1 и 2",
             "П-04": "секции 3 и 4", "П-05": "секции 3 и 4, нижняя и верхняя"}
    for no in names:
        L, t = (P["L_left"] if no in ("П-01", "П-02", "П-03") else P["L_right"]), tk[no]
        hs = [hole(L, y, t / 2, "-L", P["cf_core"], P["cf_L"] - tw + P["cf_over"], use="правый торец, конфирмат из стойки")
              for y in cf_ys]
        if no == "П-01":
            hs += [hole(L / 2, y, t, "-T", P["cf_shank"], t, P["cf_head"], "в среднюю опору") for y in cf_ys]
        for s in strips.get(no, []):
            down = s["side"] == "below"
            for x in strip_x(s["no"]):
                hs.append(hole(x + P["strip_gap"], s["y0"] + tw / 2, t if down else 0, "-T" if down else "+T",
                               P["cf_shank"], t, P["cf_head"], "в " + s["no"]))
        part(no, names[no], "ЛДСП белая", (L, B, t), {"перед": e2, "зад": 0, "левый торец": 0, "правый торец": 0},
             "нет (белая)", hs, where[no])

    # ---- centre supports
    xc = P["L_left"] / 2
    end = lambda L: [hole(L, y, tw / 2, "-L", P["cf_core"], P["cf_L"] - tk["П-01"] + P["cf_over"],
                          use="верхний торец, конфирмат из полки") for y in cf_ys]
    part("П-06", "Опора средняя нижняя", "ЛДСП белая", (gaps[0] - pad, B, tw),
         {"перед": e2, "зад": 0, "низ": e04, "верх": 0}, "нет (белая)", end(gaps[0] - pad), "на полу, секции 1 и 2")
    part("П-07", "Опора средняя", "ЛДСП белая", (gaps[1], B, tw),
         {"перед": e2, "зад": 0, "низ": 0, "верх": 0}, "нет (белая)", end(gaps[1]), "между полками 1–2 и 2–3")

    # ---- strips
    used = {s["no"]: s for rows in strips.values() for s in rows}
    for no in ("Ц-01", "Ц-02"):
        if no not in used:
            continue
        s, L = used[no], strip_L(no)
        t_out = max(tk[p] for p, rows in strips.items() for r in rows if r["no"] == no)
        hs = [hole(x, 0, tw / 2, "+W", P["cf_core"], P["cf_L"] - t_out + P["cf_over"], use="конфирмат из полки") for x in strip_x(no)]
        part(no, "Ребро жёсткости", "ЛДСП белая", (L, s["h"], tw),
             {"к полке": 0, "свободная кромка": e04, "левый торец": e04, "правый торец": e04}, "нет (белая)", hs,
             "к полкам секций " + ("1 и 2" if no == "Ц-01" else "3 и 4"))

    # ---- verticals
    def side_holes(left_of, right_of):
        hs = []
        for no, zz in (shelves[left_of] if left_of in (1, 2, 3) else []):
            hs += [hole(zz + tk[no] / 2 - pad, y, tw, "-T", P["cf_shank"], tw, P["cf_head"],
                        f"конфирмат в {no}, секция {left_of}") for y in cf_ys]
        for no, zz in (shelves[right_of] if right_of in (1, 2, 3) else []):
            hs += [hole(zz - P["pin_off"] - pad, y + (D - yf if right_of == 1 else 0), tw, "-T", P["pin_d"], P["pin_depth"], P["pin_head"],
                        f"полкодержатель под {no}, секция {right_of}") for y in pin_ys]
        return hs

    ends = {"верх": e04, "низ": e04}
    hs = side_holes(None, 1) + [hole(h, D - y, tw, "-T", P["an_d"], tw, use="дюбель в бетонную стену")
                                for h in P["an_h"] for y in P["an_y"]]
    part("Б-01", "Боковина левая", "ЛДСП белая, кромка 2 мм в цвет декора", (Hv, D + P["r_b01"], tw),
         {"перед": e2, "зад": e04, **ends}, "нет (белая)", hs, "к бетонной стене")
    part("Б-02", "Боковина правая", "ЛДСП декор с двух сторон", (Hv, D + P["r_b02"], td),
         {"перед": e2, "зад": e04, **ends}, "вдоль длины, вертикально", [], "видимый торец шкафа; сквозных отверстий нет")
    for no, l, r in (("С-01", 1, 2), ("С-02", 2, 3), ("С-03", 3, 4)):
        part(no, "Стойка", "ЛДСП белая", (Hv, B, tw), {"перед": e2, "зад": 0, **ends}, "нет (белая)", side_holes(l, r),
             f"между секциями {l} и {r}; присадка у каждой стойки своя")

    # ---- back
    mids = [x_s1, x_c01 + tw / 2, x_c02 + tw / 2, x_c03 + tw / 2, x_b02]
    hg = P["hdf_gap"] / 2
    for i in range(4):
        part(f"З-0{i + 1}", "Задняя стенка", "ХДФ белая", (Hv, mids[i + 1] - mids[i] - 2 * hg, P["t_hdf"]), {},
             "нет (белая)", [], f"секция {i + 1}")

    # ---- into the room
    up = lambda uid, no, x, y, zz, place: put(uid, no, (x, y, zz), Z, neg(Y), X, place)
    for i in range(4):
        put(f"З-0{i + 1}", f"З-0{i + 1}", (mids[i] + hg, P["t_hdf"], pad), Z, X, neg(Y), "back")
    up("Б-01", "Б-01", x_b01, D, pad, "vertical")
    order, brackets = ["З-01", "З-02", "З-03", "З-04", "Б-01"], []

    def bracket(kind, host1, corner, d1, n1, host2, d2, n2, axis):
        """Leg 1 lies on host1 along d1, leg 2 on host2 along d2; n1, n2 are the outward normals."""
        brackets.append({"kind": kind, "host1": host1, "host2": host2, "c": corner, "d1": d1, "n1": n1,
                         "d2": d2, "n2": n2, "axis": axis, "after": len(order)})

    def fix_vertical(uid, x, n, y_front, heights, d2):
        for y in P["fix_floor_y"]:
            bracket("floor", uid, (x, y_front - y, 0), Z, n, "пол", d2, Z, Y)
        for y in P["fix_floor_y"]:
            bracket("ceiling", uid, (x, y_front - y, P["H"]), neg(Z), n, "потолок", d2, neg(Z), Y)
        for h in heights:
            bracket("rear", uid, (x, P["t_hdf"], h + pad), Y, n, "задняя стена", d2, Y, Z)

    def fill_section(s):
        x0, L = sec_x[s], sec_L[s]
        host_l = {1: "Б-01", 2: "С-01", 3: "С-02", 4: "С-03"}[s]
        host_r = {1: "С-01", 2: "С-02", 3: "С-03", 4: "Б-02"}[s]
        for k, (no, zz) in enumerate(shelves[s], 1):
            if s in (1, 2) and k <= 3:
                sup = "П-06" if k == 1 else "П-07"
                sid = f"{sup}/{s}.{k}"
                z0 = pad if k == 1 else shelves[s][k - 2][1] + tk["П-01"]
                up(sid, sup, x0 + xc - tw / 2, yf, z0, "support")
                order.append(sid)
                if k > 1:
                    bracket("foot", sid, (x0 + xc + tw / 2, yf - P["br_foot_y"], z0), Z, X,
                            f"П-01/{s}.{k - 1}", X, Z, Y)
            uid = f"{no}/{s}.{k}"
            put(uid, no, (x0, yf, zz), X, neg(Y), Z, "shelf")
            order.append(uid)
            for j, st in enumerate(strips.get(no, [])):
                below = st["side"] == "below"
                put(f"{st['no']}/{s}.{k}{'абв'[j]}", st["no"],
                    (x0 + P["strip_gap"], yf - st["y0"], zz if below else zz + tk[no]),
                    X, neg(Z) if below else Z, neg(Y), "strip:" + uid)
            if s == 4:
                for y in P["br_s4_y"]:
                    bracket("shelf", host_l, (x0, yf - y, zz), neg(Z), X, uid, X, neg(Z), Y)
                    bracket("shelf", host_r, (x0 + L, yf - y, zz), neg(Z), neg(X), uid, neg(X), neg(Z), Y)
            elif s == 3 or k in (3, 6):
                for y in ([P["br_rod_y"]] if no == "П-04" else []) + [P["br_extra_y"]]:
                    bracket("shelf", host_l, (x0, yf - y, zz), neg(Z), X, uid, X, neg(Z), Y)

    for s, no, x in ((1, "С-01", x_c01), (2, "С-02", x_c02), (3, "С-03", x_c03)):
        up(no, no, x, yf, pad, "vertical")
        order.append(no)
        fix_vertical(no, x + tw, X, yf, P["fix_rear_h"], X)
        fill_section(s)
    up("Б-02", "Б-02", x_b02, D, pad, "vertical")
    order.append("Б-02")
    fix_vertical("Б-02", x_b02, neg(X), yf, P["fix_rear_h_b02"], neg(X))
    fill_section(4)

    rods = []
    for s in (3, 4):
        x, y1 = sec_x[s] + P["L_right"] / 2, P["t_hdf"] + (0 if not strips["П-04"] else tw)
        rods.append({"id": f"Ш-01/{s}", "section": s, "x": x, "shelf": f"П-04/{s}.3",
                     "box": [(x - P["rod_w"] / 2, x + P["rod_w"] / 2), (y1, y1 + P["rod_L"]), (P["z_mezz"] - P["rod_h"], P["z_mezz"])],
                     "screws": [(x + dx, yf - y, P["z_mezz"]) for y in P["rod_screw_y"] for dx in (-P["rod_screw_dx"], P["rod_screw_dx"])]})

    y_tr = D - P["track_setback"] - P["track_top_d"]       # rear edge of the top track; the bottom one follows from the rollers
    tracks = {"top": [(x_s1, x_b02), (y_tr, y_tr + P["track_top_d"]), (P["H"] - P["track_top_h"], P["H"])],
              "bottom": [(x_s1, x_b02), (y_tr + P["track_bot_off"], y_tr + P["track_bot_off"] + P["track_bot_d"]), (0, P["track_bot_h"])]}

    # ---- doors: ordered after the body stands
    n = P["n_doors"]
    late = dict(order_later=True)
    part("Д-01", "Вставка двери-купе", "ЛДСП 10 декор", (P["fill_h"], P["fill_w"], P["t_door"]), {}, "вдоль длины, вертикально", [],
         "три вставки в двери; кромки закрыты профилем", **late)
    parts["Д-01"]["qty"] = n * (P["n_rails"] + 1)
    door = leaf(P)
    for no, name, L, q in (
            ("Д-02", "Профиль вертикальный левый", P["door_h"], n),
            ("Д-03", "Рамка верхняя", P["rail_L"], n),
            ("Д-04", "Рамка нижняя", P["rail_L"], n),
            ("Д-05", "Рамка средняя под винт", P["rail_L"], n * P["n_rails"]),
            ("Д-06", "Профиль вертикальный правый", P["door_h"], n),
            ("Н-01", "Направляющая верхняя", P["L_open"], 1),
            ("Н-02", "Направляющая нижняя", P["L_open"], 1)):
        part(no, name, "Алюминий, TANDEM «Стандарт», серебро", (L, 0, 0), {}, "—", [], **late)
        parts[no]["qty"] = q
        if no in ("Д-02", "Д-06"):                               # the same bar, drilled as a mirror image
            parts[no]["drill"] = [{k: h[k] for k in ("z", "y", "out", "in", "use")} for h in door["holes"] if h["no"] == no]
            parts[no]["note"] = f"канавка под шлегель — {'слева' if no == 'Д-02' else 'справа'}, ручка вперёд, два отверстия у нижнего торца"

    # ---- hardware, counted from the joint rules (check.py counts it again from the holes)
    n_strip = sum(len(rows) * {"П-02": 4, "П-03": 2, "П-04": 2, "П-05": 4}[p] for p, rows in strips.items())
    shelf_ends = 2 * sum(len(shelves[s]) for s in (1, 2, 3))
    br = lambda *k: sum(b["kind"] in k for b in brackets)
    lv_right = {zz for _, zz in right}
    bare = 2 * sum(zz not in lv_right for _, zz in left)         # heads on С-02 that no shelf of section 3 covers
    hw = [("Конфирмат 7×50", shelf_ends + 3 * n_strip + 12, "полки, рёбра, средние опоры"),
          ("Заглушка белая для конфирмата", bare + 3 * n_strip + 4, "видимые головки"),
          ("Полкодержатель Ø5", shelf_ends, "левые концы полок, секции 1–3"),
          ("Уголок для полок и опор", br("shelf", "foot"), "по 1 саморезу в каждое плечо"),
          ("Уголок к полу, потолку и задней стене", br("floor", "ceiling", "rear"), "1 саморез в панель, 1 дюбель"),
          ("Саморез 3,5×16", 2 * br("shelf", "foot") + br("floor", "ceiling", "rear"), f"в плиту 16 мм через уголок {str(P['br_t']).replace('.', ',')} мм"),
          ("Дюбель с шурупом для уголка", br("floor", "ceiling", "rear"), f"дюбель {P['br_an_d']}×{P['br_an_L']}, шуруп {P['br_an_scr_d']}×{P['br_an_scr_L']}; нагрузку уточнить у поставщика"),
          ("Дюбель с шурупом для Б-01", len(P["an_h"]) * len(P["an_y"]), "длина 80 при прокладке до 10 мм"),
          ("Заглушка для дюбеля Б-01", len(P["an_h"]) * len(P["an_y"]), "видимые шляпки"),
          ("Штанга выдвижная торцевая 300", len(rods), "нагрузку, длину и отверстия уточнить у поставщика"),
          ("Саморез для штанги", len(rods) * P["rod_screws"], "не длиннее 14 мм в плите"),
          ("Комплект роликов на дверь", n, "TANDEM, для открытого профиля; по карточке в комплекте 2 нижних и 2 верхних ролика, 4 регулировочных и 4 сборочных винта"),
          ("Винт сборочный для средней рамки", n * P["n_rails"] * P["rail_screws"], f"TANDEM {num(P['as_d'])}×{num(P['as_L'])}, по 2 на рамку; в комплект роликов не входит"),
          ("Стопор нижний", n, "по 1 на дверь"),
          ("Стопор верхний", P["up_stop_doors"], "по 1 на среднюю дверь"),
          ("Зажим для шлегеля", n * P["clips_door"], "по 4 на дверь")]
    hardware = [{"name": a, "qty": q, "note": c} for a, q, c in hw if q]

    return {"parts": parts, "inst": insts, "brackets": brackets, "rods": rods, "tracks": tracks, "hardware": hardware,
            "order": order, "shelves": shelves, "sec_x": sec_x, "sec_L": sec_L, "tk": tk, "strips": strips, "gaps": gaps,
            "leaf": door, "yf": yf, "x_verticals": [x_b01, x_c01, x_c02, x_c03, x_b02]}


# ---------------------------------------------------------------- one sliding door

def leaf(P):
    """One door in its own frame: parts, holes, assembly screws and roller places. All doors are alike.

    The bottom and the top rail stand where the maker drills their screws; the middle rails share the free height evenly."""
    W, H, rx, ry = P["door_w"], P["door_h"], P["prof_w"], (P["slot_y"][0] + P["slot_y"][1]) / 2
    n, sec = P["n_rails"], P["_profiles"]
    size = lambda k: (max(x for x, _ in sec[k][0]), max(y for _, y in sec[k][0]))
    pieces, holes, screws = [], [], []

    def rail(no, name, kind, z0):
        d, h = size(kind)
        pieces.append({"no": no, "name": name, "sec": kind, "box": [(rx, W - rx), (ry - d / 2, ry + d / 2), (z0, z0 + h)]})
        return z0

    for no, name, x in (("Д-02", "левый профиль", 0), ("Д-06", "правый профиль", W - rx)):
        pieces.append({"no": no, "name": name, "sec": "vert", "box": [(x, x + rx), (0, P["prof_d"]), (0, H)]})
    mids = [math.floor((P["dr_mid"] + i * P["dr_mid_step"]) * 2 + 0.5) / 2 for i in range(n)]      # to 0.5
    low = rail("Д-04", "нижняя рамка", "low", P["dr_bot"] - P["low_ch"])
    seats, tops = [low + P["low_seat"]], []
    for i, z in enumerate(mids):
        z0 = rail("Д-05", f"средняя рамка {i + 1}" if n > 1 else "средняя рамка", "mid", z - P["mid_ch"])
        tops.append(z0 + P["mid_lo"])
        seats.append(z0 + P["mid_up"])
    top = rail("Д-03", "верхняя рамка", "top", H - P["dr_top"] + P["top_ch"] - size("top")[1])
    tops.append(top + size("top")[1] - P["top_seat"])
    fx = (W - P["fill_w"]) / 2
    names = {3: ["нижняя вставка", "средняя вставка", "верхняя вставка"]}.get(n + 1, [f"вставка {i + 1}" for i in range(n + 1)])
    for i, z in enumerate(seats):
        pieces.append({"no": "Д-01", "name": names[i], "sec": None, "box": [(fx, W - fx), (P["fill_y"], P["fill_y"] + P["t_door"]), (z, z + P["fill_h"])]})
    rows = [(P["dr_low"], "регулировочный винт нижнего ролика", None), (P["dr_bot"], "сборочный винт, рамка нижняя", "Д-04")]
    rows += [(z, f"сборочный винт, рамка средняя {i + 1}", "Д-05") for i, z in enumerate(mids)] + [(H - P["dr_top"], "сборочный винт, рамка верхняя", "Д-03")]
    for no, x, d in (("Д-02", 0, 1), ("Д-06", W, -1)):
        for z, use, to in rows:
            z = num(z)
            holes.append({"no": no, "x": x, "y": P["dr_y"], "z": z, "out": P["dr_out"], "in": P["dr_in"], "use": use, "to": to})
            if to:                                                       # the head rests on the inner wall, seen from the edge
                screws.append({"p": (x + d * (rx - P["wall_in"][1]), P["dr_y"], z), "d": (d, 0, 0), "no": no, "to": to, "set": to != "Д-05"})
    return {"pieces": pieces, "holes": holes, "screws": screws, "seats": seats, "tops": tops, "mids": mids, "rail_y": ry}


# ---------------------------------------------------------------- output

FACE = {"up": {"T0": "левая пласть", "T1": "правая пласть", "L1": "верхний торец", "L0": "нижний торец"},
        "shelf": {"T0": "нижняя пласть", "T1": "верхняя пласть", "L1": "правый торец", "L0": "левый торец"},
        "strip": {"W0": "кромка к полке"}}


MARK = {"up": "верхний торец", "shelf": "правый торец", "strip": "кромка к полке", "back": "сторона к стене",
        "door": "торец вставки, закрыт профилем", "metal": "бирка"}


def mark_of(q):
    """Where the part number goes (ГОСТ 16371-2014, 5.4.4): a place that is hidden once the part is in."""
    no = q["no"]
    return MARK["back" if no[0] == "З" else "door" if no == "Д-01" else "metal" if not q["W"] else kind_of(no)]


def kind_of(no):
    return "strip" if no[0] == "Ц" else "shelf" if no in ("П-01", "П-02", "П-03", "П-04", "П-05") else "up"


def export(M, product):
    """Workshop view: each hole as face + two dimensions."""
    out = []
    for q in M["parts"].values():
        q = dict(q)
        rows = []
        for h in q["holes"]:
            L, W, T = h["p"]
            axis, sign = h["dir"][1], h["dir"][0]
            face = FACE[kind_of(q["no"])][axis + ("0" if sign == "+" else "1")]
            dims = {"T": {"по длине": L, "от переднего края": W}, "L": {"по толщине": T, "от переднего края": W},
                    "W": {"по длине": L, "по толщине": T}}[axis]
            rows.append({"пласть или торец": face, **dims, "Ø": h["dia"], "глубина": "сквозное" if h["dia"] in (7, 8) else h["depth"],
                         "зенковка Ø": h["head"], "назначение": h["use"]})
        q["holes"] = rows
        q["mark"] = {"номер": f"{product} / {q['no']}", "место": mark_of(q)}
        out.append(q)
    marks = []
    names = {"shelf": "под полкой", "foot": "у низа опоры", "floor": "к полу", "ceiling": "к потолку", "rear": "к задней стене"}
    for b in M["brackets"]:
        marks.append({"уголок": names[b["kind"]], "на детали": b["host1"], "к": b["host2"],
                      "x": num(b["c"][0]), "y": num(b["c"][1]), "z": num(b["c"][2])})
    return {"generated_by": "model/build.py from model/params.json; do not edit", "product_no": product,
            "part_frame": "Размеры отверстий: 'по длине' у стоек, боковин и опор — от нижнего торца вместе с кромкой, у полок и рёбер — от левого торца",
            "parts": out, "hardware": M["hardware"],
            "door": {"note": "Одна дверь: X от левого края, Y от задней стороны двери, Z от нижнего торца вертикального профиля. Отверстия — в строках «drill» деталей Д-02 и Д-06",
                     "pieces": [{"no": q["no"], "name": q["name"], **{a: [num(v) for v in b] for a, b in zip("xyz", q["box"])}} for q in M["leaf"]["pieces"]],
                     "screws": [{"в": s["to"], "сквозь": s["no"], "z": num(s["p"][2]), "из комплекта роликов": s["set"]} for s in M["leaf"]["screws"]]},
            "bracket_marks": {"note": "Уголки сверлят по месту через уголок. Координаты угла уголка в комнате.", "items": marks},
            "placement": [{"id": i["id"], "no": i["no"], "x": [num(v) for v in i["box"][0]], "y": [num(v) for v in i["box"][1]],
                           "z": [num(v) for v in i["box"][2]]} for i in M["inst"]]}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    fix = sys.argv[sys.argv.index("--fix") + 1] if "--fix" in sys.argv else None
    P = load(fix)
    M = build(P)
    data = export(M, P["_product"])
    if fix is None:
        (HERE / "parts.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    fm = lambda v: str(v)
    print(f"{'№':5} {'Наименование':32} {'Готовый размер':>19} {'Раскрой':>13} {'Шт.':>4} {'Отв.':>4}  Кромка / текстура")
    for q in data["parts"]:
        size = f"{fm(q['L'])} × {fm(q['W'])} × {fm(q['T'])}" if q["W"] else f"{fm(q['L'])}"
        cut = f"{fm(q['cut_L'])} × {fm(q['cut_W'])}" if q["W"] else ""
        ed = ", ".join(f"{k} {v}" for k, v in q["edges"].items() if v)
        print(f"{q['no']:5} {q['name']:32} {size:>19} {cut:>13} {q['qty']:>4} {len(q['holes']) + len(q.get('drill', [])):>4}  {ed or '—'} / {q['grain']}")
    print()
    for h in data["hardware"]:
        print(f"{h['qty']:>4}  {h['name']} ({h['note']})")
    if fix is None:
        print("\nWritten: model/parts.json")


if __name__ == "__main__":
    main()
