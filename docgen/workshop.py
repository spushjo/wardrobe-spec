"""«Производственная спецификация.docx»: cutting, edging, drilling, ordering with prices, labels."""
import math
import re

import doorsteps
from assembly import BLANK, product, size
from canvas import num as N
from estimate import STAGES, count, edging, money
from nesting import all_layouts
from scene import build
from steps import n_of
from workfigs import DRILLED

HAFELE = "https://files.hafele.co.uk/catalogfiles/www/14CFC416A.pdf"
G10632 = "https://sveza.ru/upload/iblock/7a1/1hy6v8sebwrhl9v7p9qg5ynghp53m3by.pdf"
G16371 = "https://meganorm.ru/mega_doc/norm/gost_gosudarstvennyj-standart/18/gost_16371-2014_mezhgosudarstvennyy_standart_mebel_obshchie.html"
CHANGES = {"Б-01": "высота, глубина", "Б-02": "высота, глубина", "С-01": "высота", "С-02": "высота", "С-03": "высота", "П-01": "длина", "П-02": "длина", "П-03": "длина", "Ц-01": "длина",
           "З-01": "высота, ширина", "З-02": "высота, ширина", "З-03": "высота", "З-04": "высота"}
MAT = {"ЛДСП белая": "ЛДСП 16 белая", "ЛДСП белая, кромка 2 мм в цвет декора": "ЛДСП 16 белая", "ЛДСП декор с двух сторон": "ЛДСП 16 декор", "ХДФ белая": "ХДФ 3 белая", "ЛДСП 10 декор": "ЛДСП 10 декор"}
BODY = ["Б-01", "Б-02", "С-01", "С-02", "С-03", "П-01", "П-02", "П-03", "П-04", "П-05", "П-06", "П-07", "Ц-01", "Ц-02", "З-01", "З-02", "З-03", "З-04"]
DOOR = ["Д-01", "Д-02", "Д-06", "Д-03", "Д-04", "Д-05", "Н-01", "Н-02"]


def drill_table(doc, W, nos, width, nominal_pins=True):
    """Rows of holes under the drawing."""
    P = W.P
    multi = len(nos) > 1
    head = (["Деталь"] if multi else []) + ["Знак", "Откуда сверлить", "По длине", "От переднего края", "По толщине", "Ø", "Глубина", "Зенковка, цековка", "Шт.", "Что входит"]
    rows = [head]
    for no in nos:
        kd = build.kind_of(no)
        groups = []
        for r in W.rows(no):
            key = (r["dir"], r["dia"], r["depth"], r["head"], tuple(r["W"]), r["T"], re.sub(r" под П.*| в П.*", "", r["use"]))
            if groups and groups[-1][0] == key:
                groups[-1][1].append(r)
            else:
                groups.append((key, [r]))
        for (d, dia, dep, hd, ws, T, use), rs in groups:
            face = {("up", "-T"): "правая пласть", ("shelf", "-T"): "верхняя пласть", ("shelf", "+T"): "**нижняя** пласть", ("up", "-L"): "верхний торец", ("shelf", "-L"): "правый торец", ("strip", "+W"): "кромка к полке"}[(kd, d)]
            through = dep >= W.parts[no]["T"] - 1e-6 and d[1] == "T"
            L = "; ".join(N(r["L"]) for r in rs if r["L"] is not None) or "в торец"
            names = [m.group(0) for r in rs for m in [re.search(r"П-\d\d", r["use"])] if m]
            seen = list(dict.fromkeys(names))
            what = {"полкодержатель": "полкодержатель под " + ", ".join(seen), "дюбель в бетонную стену": "дюбель в бетонную стену", "конфирмат": "конфирмат в торец " + ", ".join(seen)}.get(use)
            if use.startswith("в Ц"):
                what = "конфирмат в ребро " + use[2:]
            elif use.startswith("в "):
                what = "конфирмат " + use
            elif "конфирмат из" in use:
                what = "конфирмат " + use[use.index("из"):]
            wait = d[1] == "T" and dia == P["an_d"]              # drilled only when the wall behind the panel is known
            sink = "—" if not hd else f"Ø{N(hd)}" + (f" × {N(P['pin_head_t'])}" if dia == P["pin_d"] else "")
            row = ([{"t": no, "b": True}] if multi else []) + [{"fill": None, "img": W.sign({"dia": dia, "dir": d})}, face, L, "; ".join(N(w) for w in ws) if ws else "—", N(T) if T is not None else "—", {"t": f"Ø{N(dia)}", "b": True},
                                                          "насквозь" if through else N(dep), sink, {"t": str(sum(r["n"] for r in rs)), "b": True}, what + (" — **после замера стены**" if wait else "")]
            rows.append([({"t": v, "fill": "E9E9E9"} if isinstance(v, str) else v if "img" in v else dict(v, fill="E9E9E9")) for v in row] if wait else row)
    w = ([16] if multi else []) + [13, 30, 62 if not multi else 54, 30, 20, 13, 18, 18, 11, 62 if not multi else 54]
    k = width / sum(w)
    doc.table(rows, [v * k for v in w], pt=9, al=(["c"] if multi else []) + ["c", "l", "l", "c", "c", "c", "c", "c", "c", "l"], pad=(0.5, 1.2), after=3)
    return sum(len(W.parts[n]["holes"]) for n in nos)


def turned(W, nos):
    """A check that shows a panel drilled from the wrong end or from the wrong face."""
    q = W.parts[nos[0]]
    P, kd = W.P, build.kind_of(nos[0])
    if kd == "up" and q["L"] > 1000:
        d = P["cf_shank"] if any(h["dia"] == P["cf_shank"] for h in q["holes"]) else P["an_d"]
        L = [h["p"][0] for h in q["holes"] if h["dia"] == d]
        s = f"от нижнего торца до первого ряда Ø{N(d)} — {N(min(L))}, от последнего ряда до верхнего торца — {N(q['L'] - max(L))}. "
        side = f"зенковкой Ø{N(P['cf_head'])}" if d == P["cf_shank"] else f"глухими отверстиями Ø{N(P['pin_d'])}"
        return s + f"**Сторона:** поставьте панель нижним торцом вниз, {side} к себе — кромка {N(P['e_main'])} должна быть слева. Если она справа, деталь просверлена зеркально."
    if kd == "shelf":
        two = any(h["dir"] == "+T" for h in q["holes"])
        return ("положите полку передним краем к себе, верхней пластью вверх: глухие отверстия — в правом торце, " +
                ("зенковки сверху — у дальнего края. Переверните: зенковки снизу — у переднего." if two else "все зенковки — сверху.") + " Левый торец без отверстий.")
    if kd == "up":
        return "поставьте опору: глухие отверстия — в верхнем торце, на пластях отверстий нет. Высота П-06 и П-07 разная, сверьте размер до сверления."
    return f"отверстия — в длинной кромке, которую не кромили, по середине толщины. Крайние — в {N(P['strip_cf_inset'])} от торцов."


def write(doc, S, W, V, B, issue, E):
    P, M = S["P"], S["M"]
    parts = M["parts"]
    lays = all_layouts(P, M)
    hw = {h[0] if isinstance(h, (list, tuple)) else h["name"]: h[1] if isinstance(h, (list, tuple)) else h["qty"] for h in M["hardware"]}
    nominal = P["_nominal"]
    TW = 176
    DB = doorsteps.DoorBook(S, E)
    doc.section(margins=(17, 14, 15, 20), head_right=issue)

    # ------------------------------------------------ 1. first page
    doc.heading("Производственная спецификация", 1, kicker=f"Изделие {P['_product']} · для цеха")
    n_body = sum(parts[n]["qty"] for n in BODY)
    ribs = parts["Ц-01"]["qty"] + parts["Ц-02"]["qty"]
    doc.p(f"**Шкаф-купе {N(P['W'])} × {N(P['H'])} × {N(P['D'])}** (ширина × высота × глубина, габарит). Встроенный, четыре секции, четыре двери-купе. Все размеры — в миллиметрах.", "Lead")
    if nominal:
        doc.box("Не кроить.", ["Объект не измерен, все размеры номинальные. По этому выпуску проверяют состав, считают плиту и запрашивают цены. Кроить, сверлить и печатать бирки можно только по выпуску с размерами по замеру."], kind="stop", pt=10.5, after=5)
    doc.heading("Что можно делать сейчас", 3)
    yes, no = {"t": "можно", "b": True}, {"t": "нельзя", "b": True, "fill": "E6E6E6"}
    doc.table([["Работа", "Сейчас", "Чего ждём"],
               ["Закупка крепежа со статусом «можно»", yes, "—"],
               ["Заказ плиты и кромки", no, "замер, декор, паспорт на тип Р2; лист " + " × ".join(N(v) for v in P["sheet_w"])],
               ["Раскрой корпуса и ХДФ", no if nominal else yes, "замер и толщину привезённой плиты" if nominal else "толщину привезённой плиты"],
               ["Кромление; отверстия, кроме дюбельных", no if nominal else yes, "раскрой по замеру" if nominal else "—"],
               ["Шесть отверстий под дюбели в Б-01", no, f"замер: левая стена — бетон толщиной от {N(P['an_wall_min'])}"],
               ["Сборка полок с рёбрами", no if nominal else yes, "присадку"],
               ["Заказ и сборка дверей, направляющие", no, "собранный корпус, замер проёма, вопрос 3"]], [72, 18, 86], pt=9.5, al=["l", "c", "l"], after=3)
    doc.heading("Состав", 3)
    white, deco, hdf, door = lays
    doc.table([["Корпус", "Рёбра", "Задняя стенка", "Двери", "Отверстий в панелях"],
               [f"{n_body - ribs - 4} панелей", f"{ribs} шт., на {sum(1 for i in M['inst'] if i['place'] == 'shelf' and M['strips'].get(i['no']))} полках", "4 листа ХДФ", f"{P['n_doors']}, второй этап",
                str(sum(len(parts[n]["holes"]) * parts[n]["qty"] for n in DRILLED))]], [34, 38, 32, 28, 44], pt=9.5, al=["c"] * 5, after=3)
    key = V.key()
    if key.check():
        raise SystemExit(f"key drawing: {key.check()}")
    doc.figure(key, after=2)
    doc.heading("Содержание", 3)
    slot = len(doc.body)

    # ------------------------------------------------ 2. datum
    doc.heading("База, кромка и отверстия", 1, brk=True)
    doc.p("Одно правило для всех деталей. **База — угол готовой детали, уже с кромкой:** нижний (или левый) торец и передний край. Все размеры на чертежах присадки идут от него, а не цепочкой. **У боковин, стоек и опор передний край лежит от вас, у полок — к вам.**")
    doc.figure(W.datum(), after=4)
    doc.p(f"Передний край — тот, где кромка {N(P['e_main'])}. Правая и левая стороны — если смотреть на шкаф спереди. У рёбер база лежит на кромке, которая прижимается к полке.")
    doc.heading("Порядок работы с деталью", 3)
    doc.numbered([f"**Раскрой.** Размер раскроя меньше готового на кромку {N(P['e_main'])}. Кромка {N(P['e_thin'])} не вычтена. Если станок снимает припуск фрезой, прибавьте его к размеру раскроя и проверьте предел на карте раскроя: больше него карта не годится.",
                  f"**Кромление.** Сначала {N(P['e_thin'])}, затем {N(P['e_main'])}, чтобы передняя кромка закрыла концы тонкой.",
                  "**Бирка.** Наклейте сразу после кромления, на место из таблицы раскроя.",
                  "**Присадка.** Сверлите только после кромления. Положите деталь базовым углом, как на рисунке, и сверьте номер на бирке.",
                  "**Контроль.** Проверьте первую деталь каждого номера: размеры, все отверстия, зенковку. Потом сверлите остальные."], "Bullets")
    doc.heading("Типовые отверстия", 3)
    doc.figure(W.typical(), after=3)
    doc.table([["Допуск", "Значение"],
               ["Длина полок П-01 … П-05", f"+0 / −{N(P['cut_tol'])}: длинная полка раздвинет стойки"],
               ["Остальные размеры деталей", f"±{N(P['cut_tol'])}, у каждого торца и у каждого края"],
               ["Положение отверстия от базы", f"±{N(P['hole_tol'])}"],
               ["Гнездо под полкодержатель", f"Ø{N(P['pin_d'])} × {N(P['pin_depth'])}, цековка Ø{N(P['pin_head'])} × {N(P['pin_head_t'])}: буртик должен утонуть"],
               ["Глубина под конфирмат", f"{N(P['cf_L'] - P['t_w'] + P['cf_over'])}, не меньше {N(P['cf_L'] - P['t_w'])}; пласть не должна вспучиться"]], [62, 114], pt=9.5, after=3)
    doc.p(f"Сверло под конфирмат — ступенчатое Ø{N(P['cf_core'])}/Ø{N(P['cf_shank'])}/Ø{N(P['cf_head'])}, например [Häfele 001.22.485]({HAFELE}). Допуски назначил конструктор.", "Small")

    # ------------------------------------------------ 3. cut list
    doc.section(land=True, margins=(16, 10, 13, 10), head_right=issue)
    LW = 277
    doc.heading("Таблица раскроя: корпус", 1)
    first = [["№", "Деталь", "Материал", "Готовый размер", "Размер раскроя", "Толщ.", "Шт.", f"Кромка {N(P['e_main'])}", f"Кромка {N(P['e_thin'])}", "Текстура", "Отв.", "Изменится по замеру", "Где номер"]]
    nm = {"перед": "перёд", "зад": "зад", "верх": "верх", "низ": "низ", "свободная кромка": "низ", "левый торец": "оба торца", "правый торец": ""}
    rows = list(first)
    for n in BODY:
        q = parts[n]
        e = lambda t: ", ".join(nm[k] for k, v in q["edges"].items() if v == t and nm[k]) or "—"
        two = e(P["e_main"])
        if n in ("Б-01", "Б-02"):
            two += ", декор"
        rows.append([{"t": n, "b": True, "pt": 10.5}, q["name"], MAT[q["material"]], {"t": f"{N(q['L'])} × {N(q['W'])}", "pt": 10}, {"t": f"{N(q['cut_L'])} × {N(q['cut_W'])}", "b": True, "pt": 10}, N(q["T"]), {"t": str(q["qty"]), "b": True, "pt": 10},
                     two, e(P["e_thin"]), "вдоль" if q["grain"].startswith("вдоль") else "нет", str(len(q["holes"])) if q["holes"] else "—", CHANGES.get(n, "нет"), build.mark_of(q)])
    doc.table(rows, [14, 44, 25, 25, 25, 11, 9, 21, 25, 17, 9, 26, 26], pt=8.5, al=["c", "l", "l", "c", "c", "c", "c", "l", "l", "l", "c", "l", "l"], pad=(0.5, 1.0), after=3)
    doc.p(f"Готовый размер — вместе с кромкой. Торцы, которых нет в столбцах кромки, не кромят. «Отв.» — отверстий в одной детали. Полки П-02 и П-03 одинаковы по размеру и присадке, П-04 и П-05 — только по размеру. "
          f"Б-01: передняя кромка в цвет декора, остальная белая. Б-02: вся кромка в цвет декора, текстура вертикальная. У рёбер «низ» — длинная кромка без отверстий.", "Small")
    doc.heading("Кромка", 3)
    ed = edging(parts)
    k = 1 + P["reserve"] / 100
    doc.table([["Кромка", "Цвет", "По деталям, м", f"Заказать, +{N(P['reserve'])} %, м", "Куда"]] +
              [[N(t), c, N(v), {"t": str(math.ceil(v * k)), "b": True}, {(P["e_main"], "белая"): "передний край стоек, полок и опор", (P["e_main"], "декор"): "передний край Б-01 и Б-02",
                                                                       (P["e_thin"], "белая"): "торцы Б-01 и стоек, зад Б-01, низ П-06, рёбра", (P["e_thin"], "декор"): "зад, верх и низ Б-02"}[(t, c)]] for (t, c), v in ed.items()],
              [20, 24, 36, 44, 100], pt=9, al=["c", "c", "c", "c", "l"], after=3, keep=True)
    doc.heading("Таблица раскроя: двери и направляющие", 1, brk=True)
    doc.box("Второй этап.", ["Заказывайте и кроите только после сборки корпуса, по измеренному проёму. Ниже — номинальные размеры и формулы, чтобы пересчитать их."], width=LW, kind="stop", pt=10)
    rows = [["№", "Деталь", "Материал", "Размер", "Шт.", "Из чего кроить", "Текстура", "Где номер"]]
    for n in DOOR:
        q = parts[n]
        g = E["by"].get(f"bar:{n}")
        stock = f"{g['unit']} {N(g['bar'])}: {g['per']} шт." if g else "лист " + " × ".join(N(v) for v in lays[3]["size"])
        rows.append([{"t": n, "b": True, "pt": 10.5}, q["name"], MAT.get(q["material"], q["material"]), {"t": (f"{N(q['L'])} × {N(q['W'])} × {N(q['T'])}" if q["W"] else N(q["L"])), "b": True, "pt": 10}, {"t": str(q["qty"]), "b": True, "pt": 10},
                     stock, "вдоль длины, вертикально" if q["grain"].startswith("вдоль") else "—", build.mark_of(q)])
    doc.table(rows, [14, 52, 68, 32, 10, 33, 38, 30], pt=9, al=["c", "l", "l", "c", "c", "c", "l", "l"], after=4)
    doc.p(f"Кромки вставок Д-01 закрывает профиль, кромить их не нужно. Размер вставки одинаков для раскроя и готовой детали.", "Small")
    doc.heading("Пересчёт дверей после замера проёма", 2, brk=True)
    blank = {"t": "", "fill": None}
    f = [["Размер", "Формула", "Номинал", "По замеру"],
         ["Ширина проёма Lпр", f"между Б-01 и Б-02, наименьшая из трёх высот", N(P["L_open"]), blank],
         ["Высота проёма Нпр", "по линии дверей: наименьшее от луча до пола плюс наименьшее от луча до потолка", N(P["H_door_line"]), blank],
         ["Длина направляющих", "Lпр", N(P["L_open"]), blank],
         ["Высота двери Ндв", f"Нпр − {N(P['dh_const'])}", N(P["door_h"]), blank],
         ["Ширина двери Lдв", f"(Lпр + {N(P['dw_const'])}) / {P['n_doors']}, вниз до целого", N(P["door_w"]), blank],
         ["Длина рамок", f"Lдв − {N(P['rail_const'])}", N(P["rail_L"]), blank],
         ["Ширина вставки", f"Lдв − {N(P['fill_w_const'])}", N(P["fill_w"]), blank],
         ["Высота трёх вставок вместе", f"Ндв − {N(P['fill_h_const'])} − {P['n_rails']} × {N(P['mid_const'])}", N(P["door_h"] - P["fill_h_const"] - P["n_rails"] * P["mid_const"]), blank],
         ["Высота одной вставки", f"то же, разделить на {P['n_rails'] + 1}, вниз до целого", N(P["fill_h"]), blank]]
    n = P["n_rails"] + 1
    f += [[f"Отверстие под среднюю рамку {i + 1}, от низа Д-02 и Д-06", f"{f'{i + 1} × ' if i else ''}Ндв / {n} + {N(round(c, 2), 2)}, округлить до 0,5", N(DB.L["mids"][i]), blank] for i, c in enumerate(DB.mid_const)]
    doc.table(f, [62, 105, 40, 70], pt=9.5, al=["l", "l", "c", "c"], height=5.4, after=2)
    doc.p(f"Формулы — [каталог TANDEM]({E['D']['docs']['tandem']}), стр. 7 файла: система «Стандарт», открытый профиль, четыре двери через одну по двум дорожкам, со шлегелем, вставка ЛДСП 10.", "Small")
    doc.p(f"Отверстия {N(P['dr_low'])} и {N(P['dr_bot'])} от низа и {N(P['dr_top'])} от верха от проёма не зависят. Формулы отверстий под средние рамки вывел конструктор из сечений профилей: у изготовителя этих размеров нет. Чертёж — «Присадка Д-02 и Д-06», порядок — «Сборка двери-купе».", "Small")

    # ------------------------------------------------ 4. sheet layouts
    doc.section(margins=(17, 14, 13, 20), head_right=issue)
    doc.heading("Карта раскроя", 1)
    n_sheets = [len(l["sheets"]) for l in lays]
    rows = [["Материал", "Лист", "Листов", "Деталей", "Площадь деталей, м²", "Использовано"]]
    for l in lays:
        rows.append([l["mat"], f"{N(l['size'][0])} × {N(l['size'][1])}", {"t": str(len(l["sheets"])), "b": True}, str(sum(len(s["cells"]) for s in l["sheets"])), f"{sum(s['net'] for s in l['sheets']):.2f}".replace(".", ","),
                     "; ".join(f"{s['use'] * 100:.0f} %" for s in l["sheets"])])
    doc.table(rows, [56, 28, 16, 18, 30, 28], pt=9.5, al=["l", "c", "c", "c", "c", "c"], after=4)
    last = white["sheets"][-1]["cells"]
    doc.bullets([f"Обрезка листа — {N(P['trim'])} с каждой стороны, пропил — {N(P['kerf'])}. Пропил показан между деталями.",
                 "Размеры на деталях — **размеры раскроя**. Все резы сквозные, от края до края: сначала полосы вдоль листа, потом поперёк. **Если у листа указан другой порядок резов, соблюдайте его.** Справа указана ширина широких полос.",
                 "Заштриховано — остаток, его размер округлён вниз. Белая плита без текстуры, поэтому два ребра Ц-01 повёрнуты." if sum(c["turn"] for c in white["sheets"][0]["cells"]) == 2 else "Заштриховано — остаток, его размер округлён вниз.",
                 f"Карта годится только для листа {' × '.join(N(v) for v in P['sheet_w'])}. Другой лист — запросите новую карту; короче {N(P['H_vert'] + 2 * P['trim'])} не берите. На листе длиной 2440 не помещаются боковины и стойки. ХДФ длиной 2440 делят на высоте {N(P['z_mezz'] + P['t_p03'] / 2)} от пола, за антресольной полкой."])
    if len(last) == 1:
        q = parts[last[0]["no"]]
        doc.box("Третий белый лист.", [f"На нём одна деталь {last[0]['no']}, {N(q['cut_L'])} × {N(q['cut_W'])}. Если в цеху есть остаток белой ЛДСП 16 того же оттенка на плите Р2, вырежьте её из него и заказывайте {len(white['sheets']) - 1} листа."], kind="note", pt=10, after=4)
    order = []
    for l in lays:
        for i, s in enumerate(l["sheets"]):
            if order and order[-1][0] is l and l["sheets"][order[-1][1]]["cells"] == s["cells"]:
                order[-1][2] = i                     # the same layout again: one drawing for both sheets
            else:
                order.append([l, i, i])
    for j, (l, i, i2) in enumerate(order):
        s = l["sheets"][i]
        late = ", второй этап" if l is door else ""
        nn = f"лист {i + 1}" if i == i2 else f"листы {i + 1} и {i2 + 1}, одинаковые" if i2 == i + 1 else f"листы {i + 1}–{i2 + 1}, одинаковые"
        doc.heading(f"{l['name']}: {nn} из {len(l['sheets'])}{late}" if i == i2 else f"{l['name']}: {nn}{late}", 3, brk=j % 2 == 1)
        cnt = {}
        for c in s["cells"]:
            cnt[c["no"]] = cnt.get(c["no"], 0) + 1
        k = 18 if l["size"][1] <= 1830 else 20               # two sheets to a page
        doc.p(f"Масштаб 1:{k}. Детали" + (": " if i == i2 else " на каждом листе: ") + ", ".join(f"{n} — {v}" for n, v in sorted(cnt.items(), key=lambda t: BODY.index(t[0]) if t[0] in BODY else 99)) + ".", "Small")
        q = s["order"]
        if q:
            doc.box("Порядок резов на этом листе:", [f"1) вдоль отделите целый блок шириной {N(q['width'])} ({', '.join(q['nos'])}); 2) **блок целиком отрежьте поперёк на {N(q['across'])}**; 3) только потом распустите его вдоль на {' / '.join(N(v) for v in q['strips'])}; "
                    f"4) из остатка {int(q['rest'][0])} × {int(q['rest'][1])} вырежьте {', '.join(f'{n} — {q["over"].count(n)}' for n in dict.fromkeys(q['over']))}. Если начать с полос, пила разрежет эти детали. Кромочник снимает припуск — прибавьте его к каждой полосе и к ширине блока: на блок {q['edges']} припусков по ширине и 2 по длине."], kind="stop", pt=10, after=3)
        if s["spare"] is not None and s["spare"] < 1:
            doc.p(f"**Припуск под фрезу кромочника на этом листе — не больше {N(math.floor(s['spare'] * 10) / 10)} на каждую кромку.** Нужен больше — не кроите, запросите новую карту: последняя полоса не поместится.", "Small")
        doc.figure(W.sheet(l, i, k), after=5)

    # ------------------------------------------------ 5. drilling
    doc.section(land=True, margins=(16, 10, 13, 10), head_right=issue)
    pages = [[n] for n in DRILLED if n[0] in "БСП" and n not in ("П-06", "П-07")] + [["П-06", "П-07"], ["Ц-01", "Ц-02"]]
    total = 0
    for j, nos in enumerate(pages):
        q = parts[nos[0]]
        t = f"Присадка {' и '.join(nos)}"
        doc.heading(t, 2 if j else 2, brk=j > 0, chapter=None if j else "Чертежи присадки", kicker=None if not j else "Чертежи присадки")
        if len(nos) == 1:
            sec = {"up": "нижний торец слева, **передний край вверху, дальше от вас**, правая пласть вверх", "shelf": "левый торец слева, передний край внизу, верхняя пласть вверх"}[build.kind_of(nos[0])]
            doc.p(f"**{q['name']}, {q['qty']} шт.** Готовый размер {size(q)}. Положение: {sec}. Масштаб 1:{10 if q['L'] > 1000 else 5}.", "Meta", after=3)
        else:
            doc.p("; ".join(f"**{n}** — {parts[n]['name'].lower()}, {parts[n]['qty']} шт., {size(parts[n])}" for n in nos) + f". Масштаб 1:{5 if nos[0][0] == 'П' else 4}.", "Meta", after=3)
        if nos[0] == "П-06":
            figs = [W.supports()]
        else:
            figs = [W.drilling(n) for n in nos]
        for n, c in zip(nos, figs):
            bad = c.check()
            if bad:
                raise SystemExit(f"{nos}: {bad}")
            if nos[0][0] == "Ц":
                doc.p(f"**{n}**", "Meta")
            doc.figure(c, after=2)
        total += drill_table(doc, W, nos, LW)
        doc.box("Контроль:", [turned(W, nos)], width=LW, kind="check", pt=10, after=3)
        if nos == ["Б-01"]:
            doc.p(f"Б-02 не сверлят: на лицевой стороне не должно быть отверстий. Шесть отверстий под дюбели — сквозные, Ø{N(P['an_d'])} под DuoXpand {N(P['an_d'])}×{N(P['an_L'])}. Не сверлите, пока замер не подтвердил, что левая стена — бетон толщиной от {N(P['an_wall_min'])}. Потай под шляпку сборщик делает на объекте, зенковкой, под выбранный шуруп.", "Small")
        if nos[0] in ("С-01", "С-02", "С-03"):
            doc.p("У каждой стойки своя присадка. Все отверстия — с правой пласти. На торцах отверстий нет: уголки сборщик сверлит по месту.", "Small")
        if nos == ["П-04"]:
            s = M["strips"]["П-04"]
            doc.p(f"Зенковка сверху — у заднего ряда, снизу — у переднего: переднее ребро стоит на полке. Отверстия в правом торце: {N(P['cf_edge'])} и {N(P['B_shelf'] - P['cf_edge'])} от переднего края, по середине толщины.", "Small")

    doorsteps.drilling_page(doc, DB, LW)

    # ------------------------------------------------ 6. ribs
    doc.heading("Сборка полок с рёбрами", 1, brk=True)
    ncf = B.shop_cf
    doc.p(f"Двенадцать полок уходят на объект уже с рёбрами: {ribs} рёбер, {ncf} конфирматов 7×{N(P['cf_L'])}, {ncf} белых заглушек — заглушки ставят на объекте.".replace("Двенадцать полок", n_of(sum(parts[n]['qty'] for n in M['strips']), "полка", "полки", "полок")), "Meta", after=3)
    for c in (W.ribs(), W.ribs_plan()):
        doc.figure(c, after=2)
    doc.numbered([f"Приложите ребро просверлённой кромкой к полке. От каждого торца полки до ребра — {N(P['strip_gap'])}.",
                  f"Заднее ребро — заподлицо с задним краем. Переднее — {N(M['strips']['П-02'][1]['y0'])} от переднего края. У П-05 ребро одно, {N(M['strips']['П-05'][0]['y0'])} от переднего края. У П-04 переднее ребро стоит **сверху** полки.",
                  f"Заверните три конфирмата: сначала средний, затем крайние. Момент — до посадки головки заподлицо, без проворота.",
                  "**Контроль:** щели между ребром и полкой нет, угол 90°, головки не выступают, номер на полке читается."], "Bullets")

    doc.section(margins=(17, 14, 13, 20), head_right=issue)
    doorsteps.chapter(doc, DB, E["D"]["docs"]["tandem"], E["D"]["docs"]["tandem_kit"])

    # ------------------------------------------------ 7. order
    doc.section(land=True, margins=(16, 10, 13, 10), head_right=issue)
    orders(doc, S, B, lays, hw, E)
    doc.section(margins=(17, 14, 15, 20), head_right=issue)
    questions(doc, S)
    doc.heading("Бирки", 1, brk=True)
    n1 = [(n, i + 1, parts[n]["qty"]) for n in BODY for i in range(parts[n]["qty"])]
    n2 = [(n, i + 1, parts[n]["qty"]) for n in DOOR for i in range(parts[n]["qty"])]
    p1, p2 = math.ceil(len(n1) / 21), math.ceil(len(n2) / 21)
    doc.p(f"Следующие {p1 + p2} страниц — бирки: {len(n1)} на корпус и рёбра, {len(n2)} на двери и направляющие (последние {p2} страницы, второй этап).".replace(f"{p1 + p2} страниц ", n_of(p1 + p2, "страница", "страницы", "страниц") + " "))
    doc.numbered(["Печатайте в масштабе 100 %, без подгонки под страницу. Бумага — самоклеящиеся листы A4 на 21 этикетку 63,5 × 38,1 или обычный лист, который режут по серым линиям.",
                  "Проверьте линейкой ширину одной бирки на первом листе: 63,5.",
                  "Разрежьте бирку по пунктиру. Верхнюю часть клейте на пласть, которую видно при сборке; её снимут после приёмки.",
                  "Нижнюю полоску клейте туда, где она останется навсегда и не будет видна: место указано в таблице и в столбце «Где номер» таблицы раскроя."], "Bullets")
    rows = [["Детали", "Куда клеить нижнюю полоску"]]
    g = {}
    for n in BODY + DOOR:
        g.setdefault(build.mark_of(parts[n]), []).append(n)
    rows += [[", ".join(v), k] for k, v in g.items()]
    doc.table(rows, [106, 70], pt=9.5, after=4)
    if nominal:
        doc.box("Стоп.", ["На бирках номинальные размеры и пометка «номинал». Для работы печатайте бирки из выпуска с размерами по замеру."], kind="stop", pt=10)
    doc.p(f"Номер изделия и детали на каждой детали требует [ГОСТ 16371-2014, 5.4.4]({G16371}).", "Small")
    revisions(doc, S, issue)
    doc.section(margins=(15.15, 5, 8, 7.25), header=False)
    items = [n1[i:i + 21] for i in range(0, len(n1), 21)] + [n2[i:i + 21] for i in range(0, len(n2), 21)]
    for c in (W.labels(v) for v in items):
        bad = c.check()
        if bad:
            raise SystemExit(f"labels: {bad}")
        doc.figure(c, before=0, after=0, al="l")

    # contents, on the first page
    keep, doc.body = doc.body, []
    ch = [(m, t) for m, t, lv in doc.heads if lv == 1 and t != "Производственная спецификация"]
    half = (len(ch) + 1) // 2
    ref = lambda m: "\x00" + doc.pageref(m, 9.5)
    doc.table([[ch[i][1], ref(ch[i][0])] + ([ch[i + half][1], ref(ch[i + half][0])] if i + half < len(ch) else ["", ""]) for i in range(half)], [74, 14, 74, 14], head=0, pt=9.5, al=["l", "c", "l", "c"], after=0)
    ins, doc.body = doc.body, keep
    doc.body[slot:slot] = ins


CALC = {"glue": "Монтажный клей для ХДФ", "seal": "Герметик белый", "pad5": "Подкладки 5 мм", "pad3": "Подкладки 3 мм", "brush": "Шлегель", "trfix": "Дюбель-гвоздь для Н-01", "tape": "Лента под Н-02", "clean": "Обезжириватель"}


def position(r, hw, parts):
    """What the document calls the product, with the quantity when it serves two places."""
    out = []
    for key in r["need"]:
        kind, _, what = key.partition(":")
        if kind == "edge":
            t, c = what.split(":")
            out.append(f"Кромка {N(float(t))}, {'в цвет декора' if c == 'декор' else c}")
        elif kind == "hw":
            out.append("Шуруп к этому дюбелю" if r["id"] == "dowscr" else what + (f" — {hw[what]}" if len(r["need"]) > 1 else ""))
        elif kind == "bar":
            out.append(f"**{what}** {parts[what]['name']}")
        elif kind == "sheet":
            out.append({"ХДФ 3": "ХДФ 3 белая"}.get(what, what))
        else:
            out.append(CALC[r["id"]])
    return out


def orders(doc, S, B, lays, hw, E):
    """Order lists: what the model needs, the product found for it, its price and what to check before paying."""
    P, M, D = S["P"], S["M"], E["D"]
    parts = M["parts"]
    white = lays[0]
    pull = pulled(S)
    LW = 277
    yes, ask, wait, late = "можно", {"t": "уточнить", "b": True, "fill": "E6E6E6"}, {"t": "после замера", "fill": "E6E6E6"}, {"t": "2-й этап", "fill": "E6E6E6"}
    n3 = len(white["sheets"])
    spare = f"; хватит {n3 - 1} листов и остатка {N(parts['П-06']['cut_L'])} × {N(parts['П-06']['cut_W'])}" if len(white["sheets"][-1]["cells"]) == 1 else ""
    check = {
        "white": (f"в паспорте качества — тип Р2 ([ГОСТ 10632-2014, 4.4.2]({G10632})): на ней посчитаны нагрузки; толщина 15,7–16,3; лист не короче {N(P['H_vert'] + 2 * P['trim'])}{spare}", ask),
        "decor16": ("декор предварительный, его выбирает заказчик; рисунок с двух сторон; толщина как у белой", ask),
        "hdf": (f"лист не короче {N(P['H_vert'])}", wait),
        "e2w": ("покупать вместе с белой плитой", wait), "e04w": ("покупать вместе с белой плитой", wait),
        "e2d": ("сверить с декором по образцу", ask), "e04d": ("сверить с декором по образцу", ask),
        "cf": (f"{B.shop_cf} в рёбра, {hw['Конфирмат 7×50'] - B.shop_cf} на объект", yes), "cap": ("под шестигранник 4", yes),
        "pin": (f"[чертёж]({E['id']['pin']['docs']}): Ø4,9, буртик Ø7 × 1, {N(P['pin_pair_kg'])} кг на пару", yes),
        "br": (f"сначала купите один и измерьте: отверстие в {N(P['br_hole'])} от угла, толщина {N(P['br_t'])}", ask), "scr": ("длиннее нельзя: пройдёт плиту насквозь", yes),
        "dow": (f"нужно не меньше {pull} Н на вырыв; у [дилера]({E['id']['dow']['docs']}) в бетоне {N(P['br_an_N'])} Н, документ изготовителя не открылся; материал стен и потолка — из замера", ask),
        "dowscr": (f"при прокладке толще {B.packer} — такой же {N(P['br_an_scr_d'])}×{B.longer}", ask),
        "dowb": (f"[таблица нагрузок]({E['id']['dowb']['docs']}): {N(P['an_N'])} Н в бетоне толщиной от {N(P['an_wall_min'])}; наличие спросить", ask), "capb": ("под шляпку шурупа Б-01", yes),
        "rod": (f"на карточке нет нагрузки и чертежа. Нужно: не меньше {N(P['q_rod'])} кг, не длиннее {N(P['rod_L'])} в сложенном виде, отверстия под 4 самореза", ask),
        "roll": (f"до {P['lim_kg']} кг на дверь; дверь весит до {math.ceil(S['door_kg'])}", late), "rscr": (f"родной винт TANDEM; диаметра головки на карточке нет: она должна проходить в Ø{N(P['dr_out'])}", ask),
        "slo": ("другой изготовитель: проверить посадку в Н-02", ask), "sup": ("другой изготовитель: проверить посадку в Н-01", ask), "brush": ("на карточке нет единицы цены, принят метр", ask),
        "trfix": ("только для потолка из сплошного бетона", ask), "tape": ("только для гладкого пола", ask), "decor10": ("тот же декор, что у ЛДСП 16", ask), "clip": ("", late),
        "pad5": (f"в упаковке {E['id']['pad5']['per']} шт. — принято по весу", yes), "pad3": ("под уголки до " + N(P["br_pack_max"]) + ", к левой стене до " + N(P["packer_max"]), yes), "glue": ("расход посчитан при валике 5 мм", yes), "seal": ("", yes), "clean": ("", late)}
    head = [["Позиция", "По модели", "Товар, артикул, магазин", "Купить", "Цена, ₽", "Сумма, ₽", "Что проверить до покупки", "Статус"]]
    al = ["l", "c", "l", "c", "r", "r", "l", "c"]
    W = [47, 20, 75, 24, 18, 21, 52, 20]

    def lines(stage):
        rows = []
        for r in (r for r in E["rows"] if r["stage"] == stage):
            text, state = check.get(r["id"], ("", late))
            need = count(int(r["qty"]), r["qty_unit"]) if r["qty"] == int(r["qty"]) else f"{N(round(r['qty'], 1))} {r['qty_unit']}"
            if r["need"][0].startswith("sheet:"):
                need = count(r["qty"], "лист")
            size_ = [f"{sum(parts[u]['qty'] for u in r['uses'])} × {N(parts[r['uses'][0]]['L'])}"] if r["need"][0].startswith("bar:") else []
            t = [product(r)] + ([f"вместо {r['instead']}"] if r["instead"] and stage != "двери" else [])
            rows.append([{"t": position(r, hw, parts)}, {"t": size_ or [need]}, {"t": t}, {"t": count(r["buy"], r["unit"]), "b": True}, money(r["price"]), money(r["sum"]), text or "—", state])
        rows.append([{"t": "Итого", "b": True, "span": 5, "fill": "EFEFEF", "al": "l"}, {"t": money(E["stage"][stage]), "b": True, "fill": "EFEFEF"}, {"t": "", "span": 2, "fill": "EFEFEF"}])
        return rows
    doc.heading("Ведомость заказа: корпус", 1)
    doc.p(f"Товары найдены в Челябинске, цены с карточек магазинов на {E['date']}. Название — ссылка на карточку. «По модели» — точное количество. «Купить» — с запасом {N(P['reserve'])} % на мелкий крепёж и кромку. "
          "Строки со статусом «уточнить» не оплачивайте, пока не закрыт вопрос. Тот же расчёт с формулами — в файле «Смета.xlsx».", "Small")
    doc.table(head + lines("корпус"), W, pt=8.5, al=al, pad=(0.45, 1.1), after=3)
    fix = hw["Уголок к полу, потолку и задней стене"]
    doc.box("Подготовьте уголки.", [f"В {fix} уголках к полу, потолку и задней стене рассверлите одно дальнее от угла отверстие до Ø{N(P['br_hole_d'])}: в него входит шуруп {N(P['br_an_scr_d'])}×{N(P['br_an_scr_L'])}. Упакуйте их отдельно и подпишите «к стенам»."], width=LW, kind="note", pt=9.5, after=4)
    doc.heading("Расходные материалы на объект", 3)
    doc.table(head + lines("объект"), W, pt=8.5, al=al, pad=(0.45, 1.1), after=3)
    doc.p(f"Ещё положите в комплект: планку в цвет декора из остатка ЛДСП 16, если над Б-02 или за ней щель шире {N(P['gap_top'])}; ветошь; на второй выезд — пакет к дверям из шага Д9 и стр. 10 [каталога TANDEM]({D['docs']['tandem']}).", "Small")

    doc.heading("Ведомость заказа: двери", 1, brk=True)
    doc.box("Второй этап.", ["Заказ — только после замера проёма в собранном корпусе. Количество хлыстов посчитано по номинальным размерам. Вся система — TANDEM «Стандарт» вместо Aristo СТАНДАРТ: замена ещё не согласована."], width=LW, kind="stop", pt=10)
    doc.table(head + lines("двери"), W, pt=8.5, al=al, pad=(0.45, 1.1), after=3)
    doc.p(f"Профили — [каталог TANDEM]({D['docs']['tandem']}), стр. 3 и 4 файла; ролики — стр. 25; стопоры и шлегель — стр. 27. Сколько стопоров, зажимов и шлегеля нужно на дверь — [инструкция по комплектации]({D['docs']['tandem_kit']}), стр. 2.", "Small")

    doc.heading("Стоимость материалов", 1, brk=True)
    total = [["Раздел сметы", "Сумма, ₽"]] + [[t, money(E["stage"][k])] for k, t in STAGES] + [[{"t": "Всего материалы", "b": True}, {"t": money(E["total"]), "b": True}]]
    doc.table(total, [110, 30], pt=9.5, al=["l", "r"], after=3)
    doc.p("Без работ цеха, сборки и доставки: расценок в проекте нет, место для них — в файле «Смета.xlsx».", "Small")
    doc.heading("Где покупать", 3)
    rows = [["Магазин", "Адрес", "Телефон, часы", "Позиций", "Сумма, ₽", "Примечание"]]
    for x in D["suppliers"].values():
        mine = [r for r in E["rows"] if r["shop"] == x["name"]]
        rows.append([f"[{x['name']}]({x['url']})", x["address"], ", ".join(t for t in (x["phone"], x["hours"]) if t) or "—", str(len(mine)), money(round(sum(r["sum"] for r in mine), 2)), x["note"]])
    doc.table(rows, [36, 72, 60, 17, 26, 66], pt=9, al=["l", "l", "l", "c", "r", "l"], after=4)
    doc.heading("Материал в каждой детали", 3)
    doc.p("Цена плиты, кромки и профиля вместе с обрезками, разделена между деталями по площади и длине. Крепёж — отдельной строкой.", "Small")
    cost = E["cost"]
    cells = [[{"t": n, "b": True}, q["name"], str(q["qty"]), money(round(cost[n])), money(round(cost[n] * q["qty"]))] for n, q in ((n, parts[n]) for n in BODY + DOOR)]
    own = sum(cost[n] * q["qty"] for n, q in parts.items())
    cells += [["—", "Крепёж, фурнитура, расходные материалы", "—", "—", money(round(E["total"] - own))]]
    half = (len(cells) + 1) // 2
    cells += [[""] * 5] * (2 * half - len(cells))
    h = ["№", "Деталь", "Шт.", "За штуку, ₽", "Всего, ₽"]
    doc.table([h + h] + [a + b for a, b in zip(cells[:half], cells[half:])], [14, 62, 11, 25, 25] * 2, pt=8.5, al=["c", "l", "c", "r", "r"] * 2, pad=(0.35, 1.1), after=0)


def pulled(S):
    """Load on one bracket dowel, from the check."""
    return next(m.group(1) for r in S["R"].rows for m in [re.search(r"prying = (\d+) N; the bracket dowel", r)] if m)


def questions(doc, S):
    P = S["P"]
    doc.heading("Открытые вопросы", 1)
    doc.p("Ни один вопрос не закрыт догадкой. Пока ответа нет, указанная работа стоит.")
    rows = [["№", "Вопрос", "Кто отвечает", "Что стоит", "Ответ, дата"],
            ["1", "Замер объекта: высоты, ширина, стены, пол, потолок (лист замера, раздел 9 SPEC)", "замерщик", "раскрой, присадка, бирки", ""],
            ["2", f"Декор: в смете «Бодега светлый» D1441, заказчик его не выбирал. Плита: тип Р2 по паспорту, фактическая толщина, лист {' × '.join(N(v) for v in P['sheet_w'])}", "заказчик, поставщик", "заказ плиты и кромки", ""],
            ["3", "Система дверей: TANDEM «Стандарт» вместо Aristo СТАНДАРТ — согласовать замену", "заказчик", "заказ дверей", ""],
            ["4", f"Штанга: нагрузка не меньше {N(P['q_rod'])} кг, длина до {N(P['rod_L'])}, отверстия. На карточке магазина этих данных нет", "поставщик", "покупка штанги, памятка клиенту", ""],
            ["5", f"Дюбели уголков: нагрузка не меньше {pulled(S)} Н в стенах и потолке объекта. Левая стена: бетон толщиной от {N(P['an_wall_min'])}", "поставщик, после замера", "покупка дюбелей, отверстия Ø8 в Б-01", ""],
            ["6", f"Уголок: измерить купленный образец — отверстие в {N(P['br_hole'])} от угла, толщина {N(P['br_t'])}", "цех", "покупка уголков", ""],
            ["7", f"Ход регулировки и высота верхнего ролика: в документах изготовителя их нет. Чем выровнять Н-02, если пол по линии дверей не ровнее {N(P['tol_track'])}; лента или шурупы", "поставщик", "монтаж дверей", ""],
            ["8", f"Стопоры другого изготовителя: входят ли в профили TANDEM. Головка сборочного винта: проходит ли в Ø{N(P['dr_out'])}. Семь размеров профилей — проба, шаг Д1. Цена шлегеля — за метр или за другую единицу", "поставщик, проба на образце", "заказ дверей", ""],
            ["9", "Потолок по линии Н-01: сплошной бетон или пустотная плита", "замерщик", "монтаж дверей", ""],
            ["10", "Наполнение дверей в вариантах A и B первого этапа: подтвердить четыре двери из ЛДСП", "заказчик", "заказ дверей", ""]]
    doc.table(rows, [8, 70, 28, 34, 36], pt=10.5, al=["c", "l", "l", "l", "l"], pad=(1.0, 1.3), height=[8] + [16] * 10, after=3)


def revisions(doc, S, issue):
    P = S["P"]
    date = re.search(r"(\d{4})-(\d\d)-(\d\d)", S["raw"]["about"]["spec"])
    d = f"{date[3]}.{date[2]}.{date[1]}"
    rev = re.search(r"revision (\d+)", S["raw"]["about"]["spec"])[1]
    doc.heading("Лист изменений", 1, brk=True)
    doc.p("В работе действует только последний выпуск. Старые листы и бирки уничтожьте.")
    rows = [["Выпуск", "Дата", "Что изменено", "Листы", "Основание", "Подпись"],
            ["1", d, "Первый выпуск. " + ("Размеры номинальные, до замера." if P["_nominal"] else "Размеры по замеру."), "все", "SPEC, ред. 2", ""],
            ["2", d, "Исправлены чертежи присадки Б-01, С-01, С-02, С-03, П-06, П-07: в выпуске 1 они были зеркальными. Добавлены порядок резов на белом листе 1 и предел припуска под фрезу. Отверстия под дюбели в Б-01 ждут дюбель. Высота дверей — по сумме наименьших размеров до пола и до потолка.", "все", "SPEC, ред. 3", ""],
            ["3", d, f"Двери — TANDEM «Стандарт» вместо Aristo: высота двери {N(P['door_h'])}, рамки и вставки пересчитаны. Полкодержатель выбран: цековка Ø{N(P['pin_head'])}. Второй уголок слева под П-04 в секции 3. Дюбели Б-01 — DuoXpand. Добавлены товары, ссылки и цены.", "все", "SPEC, ред. 4", ""],
            ["4", d, "Добавлена сборка двери-купе: проба профиля, присадка, девять шагов, лист контроля. Правый вертикальный профиль получил свой номер Д-06: он зеркален левому Д-02. Рассчитаны отверстия под средние рамки. "
             f"Н-02 — на {N(P['D'] - S['M']['tracks']['bottom'][1][1], 0)} глубже передних кромок боковин. Сборочный винт — родной TANDEM.", "двери, заказ", f"SPEC, ред. {rev}", ""]]
    rows += [["", "", "", "", "", ""] for _ in range(2)]
    doc.table(rows, [17, 23, 66, 18, 28, 24], pt=9.5, al=["c", "c", "l", "c", "l", "l"], height=[7] + [10] * 6, after=4)
    doc.heading("Что изменилось в проекте", 3)
    s = M_changes(S)
    doc.table([["Редакция SPEC", "Дата", "Изменение"], ["1", d, "первый проект"], ["2", d, s], ["3", d, "после проверки выпуска 1: правила замера и допуски на объекте; размеры деталей не изменились"],
               ["4", d, "подбор товаров в Челябинске: другая система дверей, полкодержатель, уголки и дюбели; размеры панелей корпуса не изменились"],
               [rev, d, "сборка двери по сечениям профилей TANDEM, положение нижней направляющей; размеры панелей корпуса и дверей не изменились"]], [30, 24, 122], pt=9.5, al=["c", "c", "l"], after=6)
    doc.table([["", "Фамилия, инициалы", "Подпись", "Дата"], [{"t": "Конструктор", "b": True}, "", "", ""], [{"t": "Мастер цеха", "b": True}, "", "", ""]], [42, 66, 38, 30], pt=9.5, height=[6, 9, 9], after=0)


def M_changes(S):
    P = S["P"]
    return (f"добавлены рёбра у всех полок без опоры; высота Ц-02 — {N(P['strip_h_r'])}; нагрузка полок 1–3 — {N(P['q_p01'])} кг, П-05 — {N(P['q_p05'])} кг; "
            "добавлены саморезы, дюбели, места уголков и номера деталей дверей")
