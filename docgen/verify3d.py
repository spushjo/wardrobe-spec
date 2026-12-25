"""Opens «Модель шкафа.html» in browsers with the network off and compares what the page shows with the model.

    npm install playwright && npx playwright install      once, anywhere; NODE_PATH points to that node_modules
    python docgen/verify3d.py                     everything, writes docgen/verification3d.txt
    python docgen/verify3d.py --shots DIR         also keeps the pictures of every step and every action
    python docgen/verify3d.py --only model,phone  some of the jobs
    python docgen/verify3d.py --no-docx           in a copy of the project whose instruction was not built again

Expected values come from model/build.py, check.py, prices.json and the two finished Word documents, not from model3d.py.
Geometry is read back from the triangles of the 3D scene, texts from the page itself. Taps, drags and pinches go through
the browser's own touch input (docgen/verify3d.cjs).
"""
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify  # noqa: E402
from verify import Cmp, ROOT, check, show  # noqa: E402

PAGE = ROOT / "out" / "Модель шкафа.html"
JOBS = ("model", "phone", "steps", "door", "desktop", "phone1", "phone2", "phone3", "desk1", "desk2", "desk3", "desk4", "screens", "speed", "still", "webkit", "firefox")
NOTICE = re.compile("is incurring lazy initialization|After reporting 32, no further warnings")   # Firefox only, see the NOTE in the report


def run(job, shots):
    r = subprocess.run(["node", str(Path(__file__).with_suffix(".cjs")), job, str(PAGE), str(shots)], capture_output=True, text=True, encoding="utf-8", timeout=170)
    try:
        return json.loads(r.stdout)
    except ValueError:
        return {"job": job, "checks": [[f"job «{job}» started", False, (r.stderr or r.stdout)[-600:]]], "console": [], "requests": [], "data": {}, "shots": []}


def near(a, b, tol=0.05):
    return len(a) == len(b) and all(abs(x - y) <= tol for x, y in zip(a, b))


def geometry(R, m, d):
    M, P = m.M, m.P
    model = json.loads((ROOT / "model" / "parts.json").read_text(encoding="utf-8"))
    with Cmp(R, "3D: every panel has the place and size of model/parts.json") as c:
        for q in model["placement"]:
            lo, hi = d["boxes"][q["id"]]
            c.ok(near(lo + hi, [q[a][k] for k in (0, 1) for a in "xyz"]), f"{q['id']}: scene {lo} {hi}, model {q['x']} {q['y']} {q['z']}")
        n = Counter(w["no"] for w in d["where"].values())
        for no, q in m.parts.items():
            c.eq(f"{no} pieces in the scene", n[no], q["qty"])
    with Cmp(R, "3D: doors, tracks, rods") as c:
        for r in M["rods"]:
            lo, hi = d["boxes"][r["id"]]
            c.ok(near(lo + hi, [float(v[k]) for k in (0, 1) for v in r["box"]], 0.6), f"{r['id']}: scene {lo} {hi}, model {r['box']}")
        for no, key in (("Н-01", "top"), ("Н-02", "bottom")):
            lo, hi = d["boxes"][no]
            c.ok(near(lo + hi, [float(v[k]) for k in (0, 1) for v in M["tracks"][key]], 0.6), f"{no}: scene {lo} {hi}, model {M['tracks'][key]}")
        for no in range(1, P["n_doors"] + 1):
            b = [v for k, v in d["boxes"].items() if k.startswith(f"Дверь {no}/")]
            lo, hi = [min(v[0][k] for v in b) for k in range(3)], [max(v[1][k] for v in b) for k in range(3)]
            c.ok(near([hi[0] - lo[0], hi[2] - lo[2]], [P["door_w"], P["door_h"]], 0.6), f"door {no}: {hi[0] - lo[0]} × {hi[2] - lo[2]}, model {P['door_w']} × {P['door_h']}")
            c.ok(lo[0] >= P["t_w"] - 0.6 and hi[0] <= P["t_w"] + P["L_open"] + 0.6, f"door {no} leaves the opening")
    leaf(R, m, d)
    with Cmp(R, "3D: every конфирмат and полкодержатель stands in a drilled hole") as c:
        for f in d["fast"]:
            if f["kind"] not in ("конфирмат", "полкодержатель"):
                continue
            hit = [h for h in f["hosts"] if h in d["discs"] and any(near(f["at"], q, 0.3) for q in d["discs"][h])]
            c.ok(hit, f"{f['kind']} at {f['at']}: no hole in {f['hosts']}")
        got, want = Counter(f["kind"] for f in d["fast"]), m.hw
        for k, n in (("конфирмат", "Конфирмат 7×50"), ("полкодержатель", "Полкодержатель Ø5"), ("уголок для полок", "Уголок для полок и опор"), ("уголок к стене", "Уголок к полу, потолку и задней стене"), ("cap", "Заглушка белая для конфирмата"), ("capb", "Заглушка для дюбеля Б-01"), ("stop", "Стопор нижний"), ("stopu", "Стопор верхний"), ("clip", "Зажим для шлегеля")):
            c.eq(n, got[k], want[n])
    with Cmp(R, "Dimensions on the picture are sizes of the model") as c:
        c.eq("overall size in the heading", verify.nums(d["order"]), [float(P[k]) for k in ("W", "H", "D")])
        for t in d["seen"]:
            c.ok(abs(verify.val(re.search(verify.NUM, t["text"].replace("−", ""))[0]) - t["real"]) <= 0.5, f"{t}")
        texts = {t["text"] for t in d["seen"]}
        for v in (P["W"], P["H"], P["D"], *M["sec_L"].values(), *(b - a - P["t_w"] for s in (1, 3) for (_, a), (_, b) in zip(M["shelves"][s], M["shelves"][s][1:]))):
            c.ok(show(v) in texts, f"size {v} is not shown")


def leaf(R, m, d):
    """Every piece, hole, screw and roller of the doors against model/build.py leaf()."""
    P, L = m.P, m.M["leaf"]
    n = P["n_doors"]
    at = {no: d["boxes"][f"Дверь {no}/0"][0] for no in range(1, n + 1)}         # the left upright begins at the corner of the door
    with Cmp(R, "3D: pieces and holes of every door stand where the drilling drawing puts them") as c:
        for no, o in at.items():
            c.eq(f"door {no}: pieces", sum(k.startswith(f"Дверь {no}/") for k in d["boxes"]), len(L["pieces"]))
            for k, q in enumerate(L["pieces"]):
                uid = f"Дверь {no}/{k}"
                lo, hi = d["boxes"][uid]
                c.eq(f"{uid} number", d["where"][uid]["no"], q["no"])
                c.ok(near([v - o[i % 3] for i, v in enumerate(lo + hi)], [float(q["box"][a][k]) for k in (0, 1) for a in range(3)], 0.6), f"{uid} {q['no']}: scene {lo} {hi}, model {q['box']}")
                want = [(h["y"], h["z"]) for h in L["holes"] if h["no"] == q["no"]]
                got = [[v - o[i] for i, v in enumerate(p)] for p in d["discs"].get(uid, [])]
                for left in (True, False):                                      # the wide hole in the outer wall, the narrow one in the inner
                    x = P["prof_w"] - (P["wall_out"][1] if left else P["wall_in"][0])
                    x = x if q["no"] == "Д-02" else P["door_w"] - x
                    side = [p for p in got if abs(p[0] - x) < 0.3]
                    c.eq(f"{uid} {q['no']}: holes in the {'outer' if left else 'inner'} wall", len(side), len(want))
                    for y, z in want:
                        c.ok(any(near(p[1:], [y, z], 0.2) for p in side), f"{uid} {q['no']}: no hole at {z}")
    with Cmp(R, "3D: screws and rollers of the doors") as c:
        f = [q for q in d["fast"] if q["kind"] in ("dset", "dmid", "dadj", "dlow", "dup")]
        got = Counter(q["kind"] for q in f)
        c.eq("rollers of all doors, screws of one", got, Counter(dlow=2 * n, dup=2 * n, dset=sum(s["set"] for s in L["screws"]), dmid=sum(not s["set"] for s in L["screws"]), dadj=2))
        no = next(int(re.search(r"\d", q["hosts"][0])[0]) for q in f if q["kind"] == "dset")
        o = at[no]
        for s in L["screws"]:
            hit = [q for q in f if q["kind"] == ("dset" if s["set"] else "dmid") and near([v - o[i] for i, v in enumerate(q["at"])], [float(v) for v in s["p"]], 0.2)]
            c.eq(f"screw {s['no']} into {s['to']} at {s['p'][2]}", [[d["where"][h]["no"] for h in q["hosts"]] for q in hit], [[s["no"], s["to"]]])
        for q in f:
            if q["kind"] in ("dlow", "dup"):
                o = at[int(re.search(r"\d", q["hosts"][0])[0])]
                x, _, z = [v - o[i] for i, v in enumerate(q["at"])]
                c.ok(abs(z - (0 if q["kind"] == "dlow" else P["door_h"])) < 0.2 and 0 < min(x, P["door_w"] - x) < P["prof_w"] + 2, f"{q['kind']} at {x:.0f}, {z:.0f}")
            if q["kind"] == "dadj":
                c.ok(abs(q["at"][2] - at[no][2] - min(h["z"] for h in L["holes"])) < 0.2, "the adjusting screw is not in the lowest hole")


def cards(R, m, d):
    with Cmp(R, "Part cards: number, name, size, edging, fasteners") as c:
        c.eq("cards", sorted(d["cards"]), sorted([*m.parts, "Ш-01"]))
        c.eq("Ш-01 longest", verify.nums(d["cards"]["Ш-01"]["size"]), [float(m.P["rod_L"])])
        for no, q in m.parts.items():
            k = d["cards"].get(no)
            if not k:
                continue
            c.eq(f"{no} number", k["no"], no)
            c.eq(f"{no} name", k["name"], q["name"])
            c.eq(f"{no} size", verify.nums(k["size"]), [float(v) for v in ((q["L"], q["W"], q["T"]) if q["W"] else (q["L"],))])
            if no in m.body:
                on = {re.match(r"(.+?) — ", e)[1]: verify.nums(e.split(" — ")[1])[0] for e in k["edges"] if e.endswith("мм")}
                c.eq(f"{no} edging", on, {a: float(v) for a, v in q["edges"].items() if v})
            c.ok(k["fix"], f"{no}: nothing is said about fasteners")


def prices(R, m, d, doc):
    """Products, links and prices of the page against prices.json; how many to buy is counted by verify.needs(), not by estimate.py."""
    items, need, rub = m.shop["items"], verify.needs(m, doc), verify.rub
    line = lambda x: [x["name"], x["url"], f"{rub(x['price'])} ₽ / {x['unit']} · {m.shop['suppliers'][x['supplier']]['name']}" + ("" if x["art"] == "—" else f", арт. {x['art']}")]
    cost = {x["id"]: round(need[x["id"]][1] * x["price"], 2) for x in items}
    with Cmp(R, "Prices: products, links, quantities, sums") as c:
        c.eq("total on the button", d["costs"]["button"], f"Смета материалов: {rub(sum(cost.values()))} ₽")
        c.eq("total on the page", d["costs"]["total"], f"{rub(sum(cost.values()))} ₽")
        c.eq("sums by stage", d["costs"]["stages"], [f"{s}: {rub(sum(cost[x['id']] for x in items if x['stage'] == k))} ₽" for s, k in zip([h.rsplit(":", 1)[0] for h in d["costs"]["stages"]], ("корпус", "объект", "двери"))])
        got = {r["id"]: r for r in d["costs"]["rows"]}
        c.eq("products", sorted(got), sorted(x["id"] for x in items))
        for x in items:
            r = got.get(x["id"], {"buy": None, "em": "0: 0"})
            c.eq(f"{x['name']}: name, link, price, shop", r["buy"], line(x))
            c.eq(f"{x['name']}: how many, sum", [verify.nums(r["em"].split(":")[0])[0], r["em"].split(": ")[1]], [need[x["id"]][1], f"{rub(cost[x['id']])} ₽"])
        for no, q in m.parts.items():
            kind, colour = q["material"].split()[0], "декор" if "декор" in q["material"].split(",")[0] else "белая"
            keys = {f"bar:{no}", f"sheet:{kind} {q['T']:g}" + ("" if kind == "ХДФ" else f" {colour}")}
            keys |= {f"edge:{v:g}:" + ("декор" if colour == "декор" or (no == "Б-01" and e == "перед") else "белая") for e, v in q["edges"].items() if v}
            want = [line(x) for x in items if keys & set(x["need"])]
            c.ok(want, f"{no}: no product in prices.json")
            c.eq(f"{no}: products on its card", d["cards"][no]["buy"], want)
        c.eq("Ш-01: products on its card", d["cards"]["Ш-01"]["buy"], [line(x) for x in items if "hw:Штанга выдвижная торцевая 300" in x["need"]])
        t = doc.tables("№", "Деталь", "Шт.", "За штуку, ₽")[0]
        each = {q[0]: q[3] for r in t[1:] for q in (r[:5], r[5:]) if q[1] and q[0] != "—"}
        for no in m.parts:
            c.eq(f"{no}: price of one piece, as in the specification", verify.val(d["cards"][no]["cost"].split(" ₽")[0]), verify.val(each[no]))
        for name, n, buy in d["hardware"]:
            c.eq(f"{name}: quantity", verify.nums(n)[0], m.hw[name])
            c.eq(f"{name}: products", buy, [line(x) for x in items if f"hw:{name}" in x["need"]])
        c.ok(len(d["hardware"]) >= 13, f"only {len(d['hardware'])} fasteners are listed")


def flat(s):
    return re.sub(r"\s+", " ", s).strip()


def workshop_steps(R, m, d, doc):
    """The mode «Дверь» against the chapter «Сборка двери-купе» of the specification, word for word."""
    heads = [b[1] for b in doc.blocks if b[0] == "p" and b[2] == "Heading2" and re.match(r"Шаг Д\d", b[1])]
    P, L = m.P, m.M["leaf"]
    with Cmp(R, "Door steps: every word is that of «Производственная спецификация»") as c:
        c.eq("number of steps", len(d["leaf"]), len(heads))
        for h, s in zip(heads, d["leaf"]):
            bl, n = doc.after(h), h.split(".")[0]
            meta, box = [flat(b[1]) for b in bl if b[2] == "Meta"], [flat(b[1][0][0]) for b in bl if b[0] == "t" and len(b[1][0]) == 1]
            c.eq(f"{n} title", s["title"], flat(h))
            c.eq(f"{n} people, parts, fasteners", s["meta"], meta[0])
            c.eq(f"{n} tools", s["tools"], meta[1])
            c.eq(f"{n} note", s["extra"], next((flat(b[1]) for b in bl if b[2] == "Small"), ""))
            c.eq(f"{n} actions", s["items"], [flat(b[1]) for b in bl if b[2] == "Steps"])
            for name, key in (("Контроль:", "check"), ("Стоп:", "stop"), ("Частая ошибка:", "mistake")):
                c.eq(f"{n} {name}", s[key], next((b for b in box if b.startswith(name)), ""))
            t = next((b[1] for b in bl if b[0] == "t" and len(b[1][0]) > 1), None)
            want = [] if not t else [[flat(f"{r[0]} — {r[1]}"), flat(f"{r[2]} {r[3]}")] if t[0][0] == "Размер" else [flat(r[0]), flat(r[1])] for r in t[1:]]
            c.eq(f"{n} what to measure", s["norms"], want)
    with Cmp(R, "Door steps: the picture shows the parts, fasteners and sizes of the text") as c:
        no = Counter(q["no"] for q in L["pieces"])
        frame, posts = {k: v for k, v in no.items() if k not in ("Д-02", "Д-06")}, {"Д-02": 1, "Д-06": 1}
        want = [{"Д-04": 1, "Д-05": 1, "Д-03": 1, "Д-02": 1, "Д-01": 1}, {k: v for k, v in no.items() if k != "Д-01"}, posts, frame] + [dict(no)] * 5
        for i, (s, w) in enumerate(zip(d["leaf"], want), 1):
            c.eq(f"step Д{i}: parts on the table", s["parts"], dict(w))
            for k, t in s["names"].items():
                c.eq(f"step Д{i}: {t}", s["fast"].get(k, 0), int(re.search(r"\((\d+) шт\.\)", t)[1]))
        far = round((P["door_w"] ** 2 + P["door_h"] ** 2) ** 0.5)
        shown = lambda i: {verify.val(re.findall(verify.NUM, t)[-1]) for t in d["leaf"][i - 1]["dims"]}
        c.eq("step Д1: seven sizes", shown(1), {verify.val(r[2]) for r in doc.tables("Размер", "Где", "По чертежу")[0][1:]})
        c.eq("step Д2: lengths", shown(2), {float(P["door_h"]), float(P["rail_L"])})
        c.eq("step Д3: heights of the holes, whole view", {verify.val(t) for t in d["heights"]}, {float(h["z"]) for h in L["holes"]})
        c.eq("step Д3: close up, the lower two", shown(3), set(sorted(float(h["z"]) for h in L["holes"] if h["no"] == "Д-02")[:2]))
        c.eq("step Д4: panel past the rail", shown(4), {(P["fill_w"] - P["rail_L"]) / 2})
        c.eq("steps Д5, Д6, Д9: width, diagonals, height", [shown(5), shown(6), shown(9)], [{float(P["door_w"])}, {float(far)}, {float(P["door_w"]), float(P["door_h"])}])
        c.eq("steps Д7, Д8: lowest and highest hole from the ends", [shown(7), shown(8)], [{float(P["dr_low"])}, {float(P["dr_top"])}])


def texts(R, m, d, doc):
    heads = [b[1] for b in doc.blocks if b[0] == "p" and b[2] == "Heading2" and b[1].startswith("Шаг ")]
    with Cmp(R, "Steps: every word is that of «Инструкция по сборке»") as c:
        c.eq("number of steps", len(d["steps"]), len(heads))
        for h, s in zip(heads, d["steps"]):
            bl, n = doc.after(h), re.match(r"Шаг \d+", h)[0]
            meta, box = [flat(b[1]) for b in bl if b[2] == "Meta"], [flat(b[1][0][0]) for b in bl if b[0] == "t" and len(b[1][0]) == 1]
            c.eq(f"{n} title", s["title"], flat(h))
            c.eq(f"{n} people, parts, fasteners", s["meta"], meta[0])
            c.eq(f"{n} tools", s["tools"], meta[1])
            c.eq(f"{n} actions", s["items"], [flat(b[1]) for b in bl if b[2] == "Steps"])
            for name, key in (("Контроль:", "check"), ("Стоп:", "stop"), ("Частая ошибка:", "mistake")):
                c.eq(f"{n} {name}", s[key], next((b for b in box if b.startswith(name)), ""))
            grid = [cell for b in bl if b[0] == "t" and len(b[1][0]) > 1 for row in b[1][::2] for cell in row[1:] if cell and cell not in ("Наименьшая", "Разница", "Норма")]
            c.eq(f"{n} form", s["form"], grid)


def progress(R, m, d):
    title = lambda t: next(i for i, s in enumerate(d["steps"], 1) if t in s["title"])
    away = {title("Осмотр готовых дверей") + 1, title("Выставление") + 1}        # a door stands there for this step only and is taken away again
    with Cmp(R, "Steps: parts and fasteners in the picture match the text") as c:
        seen = set()
        for i, s in enumerate(d["steps"], 1):
            for k, t in s["names"].items():
                c.eq(f"step {i}: {t}", s["fast"].get(k, 0), int(re.search(r"\((\d+) шт\.\)", t)[1]))
            now, new = set(s["visible"]), Counter()
            c.ok(seen <= now or i in away, f"step {i}: {sorted(seen - now)} disappeared")
            for u in now - seen:
                new[d["where"][u]["no"]] += 1
            put = re.search(r"Детали: (.*?)\.(?: Крепёж| Материал|$)", s["meta"])
            for no, v in re.findall(r"([А-Я]-\d\d) \((\d+) шт\.\)", put[1]) if put else []:
                c.eq(f"step {i}: new {no}", new[no], int(v))
            c.ok(not s["given"] or s["dims"], f"step {i}: has sizes, none is drawn")
            seen = now
        c.eq("in the last step everything is in place", len(seen), len(d["where"]))


def opening(R, m, d):
    M, P = m.M, m.P
    with Cmp(R, "Doors: every section opens as far as model/check.py says") as c:
        for s in (1, 2, 3, 4):
            x, L = M["sec_x"][s], M["sec_L"][s]
            want = check.best_open(P, x, x + L)[0]
            free, xs, text = d["open"][s - 1]
            c.ok(abs(free - want) < 0.6, f"section {s}: page {free}, model {want}")
            c.eq(f"section {s}, printed", verify.nums(text)[0], float(want))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    arg = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
    only = set((arg("--only") or "").split(",")) - {""}
    tmp = tempfile.TemporaryDirectory()
    shots = Path(arg("--shots") or tmp.name).resolve()
    shots.mkdir(parents=True, exist_ok=True)
    jobs = [j for j in JOBS if not only or j in only]
    with ThreadPoolExecutor(5) as ex:                # five browsers at a time: they share one graphics card
        got = dict(zip(jobs, ex.map(lambda j: run(j, shots), jobs)))
    m, R = verify.Model(), verify.Result()
    html = PAGE.read_text(encoding="utf-8")
    with Cmp(R, "One file: nothing is loaded from outside") as c:
        c.ok(not re.search(r"<(?:script|link|img|iframe)[^>]+(?:src|href)=[\"'](?!data:)", html), "a tag refers to another file")
        c.ok(not re.search(r"url\((?!data:)[^)]*\)", html.split("</style>")[0]), "a style refers to another file")
        for j, r in got.items():
            c.ok(not r["requests"], f"{j}: {r['requests'][:3]}")
    if "model" in got and got["model"]["data"].get("steps"):
        d = got["model"]["data"]
        geometry(R, m, d)
        cards(R, m, d)
        if "--no-docx" not in sys.argv:
            shop = verify.Doc(ROOT / "out" / "Производственная спецификация.docx")
            texts(R, m, d, verify.Doc(ROOT / "out" / "Инструкция по сборке.docx"))
            workshop_steps(R, m, d, shop)
            prices(R, m, d, shop)
        progress(R, m, d)
    if len(got.get("desktop", {}).get("data", {}).get("open", [])) == 4:
        opening(R, m, got["desktop"]["data"])
    for j, r in got.items():
        with Cmp(R, f"Browser job «{j}»") as c:
            for name, ok, text in r["checks"]:
                c.ok(ok, f"{name}: {text}")
    with Cmp(R, "Console: no errors, no warnings, no messages at all") as c:
        notes = [t for r in got.values() for t in r["console"] if NOTICE.search(t)]
        for j, r in got.items():
            left = [t for t in r["console"] if not NOTICE.search(t)]
            c.ok(not left, f"{j}: {left[:4]}")
    lines = [f"{'PASS' if not bad else 'FAIL'}  {name}: {n} compared" + (f", {len(bad)} differ" if bad else "") + "".join(f"\n        {b}" for b in bad[:12]) for name, n, bad in R.rows]
    if notes:
        lines.append(f"NOTE  Firefox printed {len(notes)} performance notices («Tex image ... is incurring lazy initialization») while three.js prepares its light texture. Not errors; Chromium and WebKit print nothing")
    if "--time" in sys.argv:
        lines.append("\nSeconds: " + ", ".join(f"{j} {r.get('ms', 0) / 1000:.0f}" for j, r in got.items()))
    lines.append(f"\n{sum(n for _, n, _ in R.rows)} comparisons, {R.bad} differences. Page: {len(html.encode()) / 1e6:.2f} MB, opens in " + ", ".join(f"{j} {r['data'].get('load', '?')} ms" for j, r in got.items() if j in ("phone", "desktop", "webkit", "firefox")))
    text = "\n".join(lines)
    print(text)
    if not only and "--no-docx" not in sys.argv:
        (ROOT / "docgen" / "verification3d.txt").write_text(text + "\n", encoding="utf-8")
    sys.exit(1 if R.bad else 0)


if __name__ == "__main__":
    main()
