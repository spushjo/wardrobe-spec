"""Cutting layouts. Every sheet is ripped into strips along its length, then the strips are cut across.

Strips are filled with the longest parts first. Free ends of equal length in neighbouring strips are kept as one offcut.
Parts of the last sheet go into the offcuts of the earlier ones where they fit; only parts without grain may turn.
verify() tests the result without using anything from the packing.
"""


def pieces(parts, nos):
    out = []
    for no in nos:
        q = parts[no]
        out += [(q["cut_L"], q["cut_W"], no)] * q["qty"]
    return out


def strips(items, usable, kerf):
    """First fit, longest first, separately for every strip width."""
    rows = []
    for L, w, no in sorted(items, key=lambda i: (-i[1], -i[0], i[2])):
        for r in rows:
            if r["w"] == w and r["used"] + kerf + L <= usable + 1e-9:
                r["cells"].append((r["used"] + kerf, 0, L, w, no))
                r["used"] += kerf + L
                break
        else:
            rows.append({"w": w, "used": L, "cells": [(0, 0, L, w, no)]})
    return rows


def on_sheets(rows, usable_w, kerf):
    sheets = []
    for r in sorted(rows, key=lambda r: -r["w"]):
        for s in sheets:
            if s["used"] + kerf + r["w"] <= usable_w + 1e-9:
                s["rows"].append(dict(r, y=s["used"] + kerf))
                s["used"] += kerf + r["w"]
                break
        else:
            sheets.append({"used": r["w"], "rows": [dict(r, y=0)]})
    return sheets


def merge(off, kerf):
    """Free ends of the same length, one above another, become one offcut: the strips are cut across together."""
    off = sorted(off, key=lambda o: (o["x"], o["y"]))
    out = []
    for o in off:
        a = out[-1] if out else None
        if a and abs(a["x"] - o["x"]) < 1e-6 and abs(a["L"] - o["L"]) < 1e-6 and abs(a["y"] + a["W"] + kerf - o["y"]) < 1e-6:
            a["W"] = o["y"] + o["W"] - a["y"]
        else:
            out.append(dict(o))
    return out


def refill(sheets, parts, kerf):
    """Move parts of the last sheet into the offcuts of the earlier ones."""
    last = sheets[-1]
    for c in sorted(last["cells"], key=lambda c: (-c["L"] * c["W"], c["x"])):
        turns = [(c["L"], c["W"], False)] + ([(c["W"], c["L"], True)] if free(parts[c["no"]]) else [])
        best = None
        for s in sheets[:-1]:
            for o in s["off"]:
                for a, b, t in turns:
                    if a <= o["L"] + 1e-9 and b <= o["W"] + 1e-9 and (best is None or o["L"] * o["W"] < best[0]):
                        best = (o["L"] * o["W"], s, o, a, b, t)
        if not best:
            continue
        _, s, o, a, b, t = best
        s["cells"].append({"x": o["x"], "y": o["y"], "L": a, "W": b, "no": c["no"], "turn": t})
        s["off"].remove(o)
        above = {"x": o["x"], "y": o["y"] + b + kerf, "L": o["L"], "W": o["W"] - b - kerf}
        right = {"x": o["x"] + a + kerf, "y": o["y"], "L": o["L"] - a - kerf, "W": b}
        s["off"] += [q for q in (above, right) if q["L"] > 0 and q["W"] > 0]
        last["cells"].remove(c)


def repack(cells, off, UL, UW, t, kerf):
    """What is left on the last sheet goes to its corner, so the offcut is as large as possible."""
    x, w = t, max(c["W"] for c in cells)
    out = []
    for c in sorted(cells, key=lambda c: -c["L"] * c["W"]):
        out.append(dict(c, x=x, y=t))
        x += c["L"] + kerf
    if x > t + UL + kerf:
        return cells, off
    return out, [q for q in ({"x": x, "y": t, "L": t + UL - x, "W": w}, {"x": t, "y": t + w + kerf, "L": UL, "W": UW - w - kerf}) if q["L"] > 0 and q["W"] > 0]


def free(q):
    return q["grain"].startswith("нет")


def layout(P, parts, nos, size, name, mat):
    SL, SW = size
    t, k = P["trim"], P["kerf"]
    UL, UW = SL - 2 * t, SW - 2 * t
    items = pieces(parts, nos)
    sheets = on_sheets(strips(items, UL, k), UW, k)
    out = []
    for s in sheets:
        cells, off = [], []
        for r in s["rows"]:
            for x, y, L, w, no in r["cells"]:
                cells.append({"x": t + x, "y": t + r["y"] + y, "L": L, "W": w, "no": no, "turn": False})
            tail = UL - r["used"] - k
            if tail > 0:
                off.append({"x": t + r["used"] + k, "y": t + r["y"], "L": tail, "W": r["w"]})
        rest = UW - s["used"] - k
        if rest > 0:
            off.append({"x": t, "y": t + s["used"] + k, "L": UL, "W": rest})
        out.append({"cells": cells, "off": merge(off, k), "rows": [(t + r["y"], r["w"]) for r in s["rows"]]})
    if len(out) > 1:
        n = len(out[-1]["cells"])
        refill(out, parts, k)
        if not out[-1]["cells"]:
            out.pop()
        elif len(out[-1]["cells"]) < n:
            out[-1]["cells"], out[-1]["off"] = repack(out[-1]["cells"], out[-1]["off"], UL, UW, t, k)
    for s in out:
        net = sum(c["L"] * c["W"] for c in s["cells"])
        s["net"], s["use"], s["len"] = net / 1e6, net / (SL * SW), SL
        s["order"], s["spare"] = order(P, parts, s), spare(P, parts, s, SW)
    lay = {"name": name, "mat": mat, "size": size, "sheets": out, "nos": nos}
    verify(P, parts, lay)
    return lay


def order(P, parts, s):
    """Cutting order of a sheet whose parts cannot all be freed by ripping first: some of them stand across the strips.
    None when ripping first is right. Otherwise the block that must be cut across before it is ripped."""
    k, rows = P["kerf"], s["rows"]
    over = [c for c in s["cells"] if not any(y - 1e-6 <= c["y"] and c["y"] + c["W"] <= y + w + 1e-6 for y, w in rows)]
    if not over:
        return None
    x0 = min(c["x"] for c in over)
    end = lambda y, w: max(c["x"] + c["L"] for c in s["cells"] if c not in over and y - 1e-6 <= c["y"] < y + w)
    block = [(y, w) for y, w in rows if abs(end(y, w) + k - x0) < 1e-6]
    lo, hi = min(y for y, _ in block), max(y + w for y, w in block)
    assert all(lo - 1e-6 <= c["y"] and c["y"] + c["W"] <= hi + 1e-6 for c in over), "a part across the strips leaves the block"
    nos = [c["no"] for y, w in block for c in s["cells"] if c not in over and y - 1e-6 <= c["y"] < y + w]
    return {"width": hi - lo, "across": x0 - k - P["trim"], "strips": [w for _, w in block], "nos": nos, "edges": sum(1 for n in nos for e in ("перед", "зад") if parts[n]["edges"].get(e)), "rest": (lay_len(P, s) - x0, hi - lo), "over": [c["no"] for c in over]}


def lay_len(P, s):
    return s["len"] - P["trim"]


def spare(P, parts, s, width):
    """Pre-milling allowance per edged side that still fits this layout (it is added to every cutting size)."""
    t, k, out = P["trim"], P["kerf"], []
    side = lambda q, c: sum(bool(q["edges"].get(e)) for e in (("перед", "зад", "свободная кромка") if not c["turn"] else ("левый торец", "правый торец", "верх", "низ")))
    along = lambda q, c: sum(bool(q["edges"].get(e)) for e in (("левый торец", "правый торец", "верх", "низ") if not c["turn"] else ("перед", "зад", "свободная кромка")))
    inrow = lambda y, w: [c for c in s["cells"] if y - 1e-6 <= c["y"] and c["y"] + c["W"] <= y + w + 1e-6]
    used = max(y + w for y, w in s["rows"])
    n = sum(max([side(parts[c["no"]], c) for c in inrow(y, w)] or [0]) for y, w in s["rows"])
    if n:
        out.append((width - t - used) / n)
    for y, w in s["rows"]:
        cs = inrow(y, w)
        n = sum(along(parts[c["no"]], c) for c in cs)
        if n:
            out.append((s["len"] - t - max(c["x"] + c["L"] for c in cs)) / n)
    return min(out) if out else None


def verify(P, parts, lay):
    """Independent of the packing: inside the usable field, a saw cut between neighbours, every part placed."""
    SL, SW = lay["size"]
    t, k = P["trim"], P["kerf"]
    count = {}
    for s in lay["sheets"]:
        for i, a in enumerate(s["cells"]):
            q = parts[a["no"]]
            count[a["no"]] = count.get(a["no"], 0) + 1
            size = (a["W"], a["L"]) if a["turn"] else (a["L"], a["W"])
            assert size == (q["cut_L"], q["cut_W"]), f"{a['no']}: wrong size"
            assert not a["turn"] or free(q), f"{a['no']}: turned across its grain"
            assert a["x"] >= t - 1e-6 and a["y"] >= t - 1e-6 and a["x"] + a["L"] <= SL - t + 1e-6 and a["y"] + a["W"] <= SW - t + 1e-6, f"{a['no']} leaves the sheet"
            for b in s["cells"][i + 1:] + [dict(o, no="offcut") for o in s["off"]]:
                gx = max(b["x"] - a["x"] - a["L"], a["x"] - b["x"] - b["L"])
                gy = max(b["y"] - a["y"] - a["W"], a["y"] - b["y"] - b["W"])
                assert max(gx, gy) >= k - 1e-6, f"{a['no']} and {b['no']} are closer than the saw cut"
        assert sawable(s["cells"], k), "this layout needs a cut that stops inside the sheet"
    want = {no: parts[no]["qty"] for no in lay["nos"]}
    assert count == want, f"placed {count}, needed {want}"


def sawable(cells, k):
    """True if straight cuts from edge to edge separate all parts."""
    if len(cells) < 2:
        return True
    for lo, size in (("x", "L"), ("y", "W")):
        run = sorted(cells, key=lambda c: c[lo])
        end = run[0][lo] + run[0][size]
        for i in range(1, len(run)):
            if run[i][lo] >= end + k - 1e-6:
                return sawable(run[:i], k) and sawable(run[i:], k)
            end = max(end, run[i][lo] + run[i][size])
    return False


def all_layouts(P, M):
    parts = M["parts"]
    by = lambda f: [no for no, q in parts.items() if q["W"] and f(q)]
    return [layout(P, parts, by(lambda q: q["material"].startswith("ЛДСП белая")), P["sheet_w"], "ЛДСП 16 белая", "ЛДСП 16, белая, плита Р2"),
            layout(P, parts, by(lambda q: q["material"].startswith("ЛДСП декор")), P["sheet_d"], "ЛДСП 16 декор", "ЛДСП 16, декор с двух сторон"),
            layout(P, parts, by(lambda q: q["material"].startswith("ХДФ")), P["sheet_hdf"], "ХДФ 3", "ХДФ 3, белая"),
            layout(P, parts, by(lambda q: q["material"].startswith("ЛДСП 10")), P["sheet_door"], "ЛДСП 10 декор", "ЛДСП 10, декор, вставки дверей")]
