# SPEC: шкаф-купе 2600 × 2460 × 450

Design for this order. It overrides `brief.md`. Revision 5, 2026-12-24. Revision 2 is approved; the changes of revisions 3, 4 and 5 below are **not approved yet**. Product number: **ШК-2612-01** (`принято`).

All geometry lives in `model/params.json`; `python model/check.py` tests it and compares it with this document.

**Changed in revision 5** (2026-12-24, assembly of the doors written out, section 5): no body panel, door size or order quantity of profiles changed.

| Changed | Was | Now | Why |
|---|---|---|---|
| Vertical profiles of the doors | Д-02, 8 pcs | Д-02 left, 4 pcs, and Д-06 right, 4 pcs | The profile is asymmetric and gets two holes below and one above, so a left one cannot be used on the right. The bars and their number stay the same |
| Holes in the vertical profiles | Not given | Table in section 5 | The workshop had no drilling pattern for the doors |
| Bottom track | Offset asked from the supplier | Rear edges of both tracks in one plane, 18 behind the front edges of the боковины | Computed from the sections in the catalogue (3). A starting position: the plumb door on site decides |
| Assembly screw of the middle rails | Boyard 12229, length unknown | TANDEM 6×35, to order | The maker's own screw, the same as in the roller set: [shop card](https://chelyabinsk.skm-mebel.ru/product/samorez_6kh35_dlya_profilya_tandem/). Doors and tracks cost 19.08 ₽ less (12) |
| Second visit | 7 steps | 8 steps | Step 35 is new: the finished doors are checked before the first one is hung |

**Changed in revision 4** (2026-12-24, products chosen in Chelyabinsk, section 12): no body panel changed its size.

| Changed | Was | Now | Why |
|---|---|---|---|
| Door system | Aristo СТАНДАРТ | TANDEM «Стандарт», open profile | Bought by the bar in Chelyabinsk with prices and stock on the shop's page. All door sizes change (5, 9.1) |
| Полкодержатель | Any Ø5, hole 12 deep | Boyard P101ZN.56, hole 10 deep with a pocket Ø8 × 1.5 for its collar | Question 3 is closed (4, 10) |
| Corner bracket | 25 × 20 × 2, screw 15 from the corner | 25 × 25 × 25 × 1.5, screw 20 from the corner | The part on sale (4, 6) |
| Brackets under П-04 in section 3, left end | 1 | 2 | With the loaded rod pulled out, the front pin would carry 10.9 kg; its maker allows 10 for a pair, so 5 each (4, 7) |
| Dowels | fischer SXR 8×80 T as a reference | Б-01: fischer DuoXpand 8×80 T. Brackets: Sormat NAT 8×40 with a 6×60 screw | On sale in Chelyabinsk (6) |
| ХДФ sheet | 2750 × 1830 | 2800 × 2070 | The sheet on sale; still 2 sheets |

**Changed in revision 3** (2026-12-24, after an independent review of the documents): no panel size, hole position or hardware quantity changed. Changed are site rules: panels and doors are both sized from smallest a + smallest b (5, 9.1); the стойки stand on a straight front line, not hard against an uneven back (6); packers go under brackets where the gap is larger than nominal (6); Б-01 is not trimmed on site (9.3); the wardrobe is set out from one floor line and not from the walls (6); the dowel holes of Б-01 wait for the dowel (6, 10); the floor is checked at the door line (9.1, 10). Added are the screw positions on the centre supports (4) and the rule for hole heights when the board is not 16 thick (9.4).

**Changed in revision 2** (approved 2026-12-24, reasons in `model/feasibility.md`): 12 more ribs, because the shelves sagged past the limit over the years; Ц-02 is 70 high instead of 60; loads raised to 30 kg on shelves 1 to 3 and 12 kg on П-05; missing screws, dowels, bracket positions and door part numbers added; two items added to the measurement sheet. No section, shelf level or panel other than Ц-01 and Ц-02 changed.

**Status: do not cut yet.** The site has not been measured. Every size below is nominal until the measurement sheet (section 9) is filled in and its rules are applied. Doors are ordered later still, after the body is standing.

All sizes are in millimetres.

**Origin of numbers**

| Mark | Meaning |
|---|---|
| `задано` | Given in the brief, on the sketch, or by you in the interview |
| `рассчитано` | Computed by code from other values |
| `принято` | Engineering assumption, with the reason |
| `замерить` | Must be measured on site before cutting |

**Axes.** X runs from the left concrete wall to the right. Z runs up from the highest point of the finished floor. Y runs forward from the most protruding point of the rear wall.

---

## 1. Overall sizes

| Size | Value | Origin |
|---|---|---|
| Width, габарит | 2600 | `задано`, `замерить` |
| Height, floor to ceiling | 2460 | `задано`, `замерить` |
| Depth, габарит, doors included | 450 | `задано` |
| Board thickness | 16 | `задано` (handwritten on the sketch) |
| Sections | 4 | `задано` |
| Verticals | 5, including a left боковина | `задано` |

### Width chain

| Element | Size | X from | X to | Origin |
|---|---|---|---|---|
| Б-01 боковина левая | 16 | 0 | 16 | `задано` |
| Section 1, просвет | 710 | 16 | 726 | `задано` |
| С-01 стойка | 16 | 726 | 742 | `задано` |
| Section 2, просвет | 710 | 742 | 1452 | `задано` |
| С-02 стойка | 16 | 1452 | 1468 | `задано` |
| Section 3, просвет | 550 | 1468 | 2018 | `задано` |
| С-03 стойка | 16 | 2018 | 2034 | `задано` |
| Section 4, просвет | 550 | 2034 | 2584 | `задано` |
| Б-02 боковина правая | 16 | 2584 | 2600 | `задано` |

Sum: 16 + 710 + 16 + 710 + 16 + 550 + 16 + 550 + 16 = 2600.

Inside sections 1 and 2, below the third shelf: 347 + 16 + 347 = 710.

---

## 2. Front view, section by section

Heights are clear gaps (просвет), listed from the ceiling down.

### Sections 1 and 2 (identical, 710 wide)

| Element | Size | Underside at Z | Contents | Origin |
|---|---|---|---|---|
| Антресоль | 484 | – | Light boxes | `задано` |
| Mezzanine shelf, with rear and front ribs | 16 | 1960 | – | `задано` |
| Gap 6 | 313 | – | Clothes, bags | `рассчитано` |
| Shelf 5, with rear and front ribs | 16 | 1631 | – | `рассчитано` |
| Gap 5 | 314 | – | Clothes, bags | `рассчитано` |
| Shelf 4, with rear and front ribs | 16 | 1301 | – | `рассчитано` |
| Gap 4 | 314 | – | Clothes, bags | `рассчитано` |
| Shelf 3, on centre support | 16 | 971 | – | `рассчитано` |
| Gap 3, split 347 / 347 | 313 | – | Tools, books, jars | `рассчитано` |
| Shelf 2, on centre support | 16 | 642 | – | `рассчитано` |
| Gap 2, split 347 / 347 | 313 | – | Tools, books, jars | `рассчитано` |
| Shelf 1, on centre support | 16 | 313 | – | `рассчитано` |
| Gap 1, split 347 / 347 | 313 | – | Tools, books, jars | `рассчитано` |

Sum: 484 + 16 + 313 + 16 + 314 + 16 + 314 + 16 + 313 + 16 + 313 + 16 + 313 = 2460.

### Sections 3 and 4 (identical, 550 wide)

| Element | Size | Underside at Z | Contents | Origin |
|---|---|---|---|---|
| Антресоль | 484 | – | Light boxes | `задано` |
| Mezzanine shelf, rear rib underneath, front rib on top | 16 | 1960 | Rod fixed underneath | `задано` |
| Hanging space | 1100 | – | Jackets, shirts | `задано` |
| Upper shelf, with middle rib | 16 | 844 | – | `рассчитано` |
| Gap 2 | 515 | – | Bags, shoes | `рассчитано` |
| Lower shelf, with middle rib, level with shelf 1 on the left | 16 | 313 | – | `принято`: drawn level on the sketch |
| Gap 1 | 313 | – | Shoes | `рассчитано` |

Sum: 484 + 16 + 1100 + 16 + 515 + 16 + 313 = 2460.

### Notes

- There is no bottom panel and no цоколь. The lowest compartments stand on the room floor, as on the printed page. There is no top panel either: the ceiling closes the mezzanine.
- The верхняя направляющая hangs 40 below the ceiling, so the front opening of the mezzanine is 484 − 40 = 444. In sections 3 and 4 the front rib stands on the shelf and leaves 444 − 70 = 374. Boxes must be lower than that. `рассчитано`
- The front ribs lower the front opening of gaps 4, 5 and 6 on the left to 254, 254 and 253. On the right, the middle ribs leave 243 under the lower shelf and 445 under the upper one, at mid-depth only. `рассчитано`
- The 850 written on the sketch became 515 + 16 + 313 = 844, because 1100 was kept clear and the shelf thickness has to fit.

---

## 3. Depth budget

| Layer, from the wall forward | Size | Origin |
|---|---|---|
| Задняя стенка, ХДФ | 3 | `задано` |
| Shelves, стойки, centre supports | 347 | `рассчитано` |
| Door zone | 100 | `принято`: 80 track plus 20 reserve |

Sum: 3 + 347 + 100 = 450.

- The door zone holds a top track 80 deep and a bottom track 63 deep ([TANDEM catalogue](https://mebelre.ru/upload/iblock/b49/97pk57yb09mbeihq9702wznnrusd0oe6.pdf), PDF p. 3; the shop cards give 76 and 63, and the larger value is used).
- The 20 reserve covers mounting tolerance and lets the track sit 1 behind the front edges of the боковины.
- Along the depth the top track takes Y 369 to 449 and the bottom track Y 369 to 432 (`рассчитано`, from the middle of the channels traced in the same catalogue, PDF p. 4). The rollers of a plumb door then stand 0.2 and 0.6 from the middle of their grooves. The rollers run under the board, 8.35 from the rear face of the door, and not under the middle of its 34 depth: that is why the two tracks do not share a centre line.
- Боковины Б-01 and Б-02 are the full 450 deep and close the ends of the door zone. The three стойки stop at the door zone.
- Rod: closed length up to 302. In front of the rear rib there is 347 − 16 = 331, so 29 is left over. `рассчитано`
- Any other door system must fit within the same 100. If it needs more, the 347 panels change and this spec must be reissued.

---

## 4. Materials, edging, joints, hardware

### Boards

| Where | Material | Origin |
|---|---|---|
| Б-01, стойки, shelves, supports, ribs | ЛДСП 16 on type Р2 board, white | `задано`; type Р2 `принято`, needed for the loads in section 7 |
| Б-02 | ЛДСП 16, décor on both faces | `задано` |
| Door panels | ЛДСП 10, décor | `задано` |
| Задняя стенка | ХДФ 3, white | `задано`; colour `принято` to match the inside |

Brands and articles of the estimate are in section 12. The décor is still open (section 10): the estimate uses «Бодега светлый» D1441 as a working choice.

### Edge banding

| Edge | Кромка | Origin |
|---|---|---|
| Front edge of every panel and shelf | 2 | `принято`: takes knocks and hand contact |
| Front edge of Б-01 | 2, in the décor colour | `принято`: visible beside the closed doors |
| Top and bottom ends of all verticals; floor end of П-06 | 0.4 | `принято`: keeps out moisture |
| Rear edge of Б-01 and Б-02 | 0.4 | `принято` |
| Free edge and both ends of the ribs | 0.4 | `принято` |
| Shelf ends, tops and bottoms of supports hidden in a joint | none | Hidden joint surfaces are exempt: ГОСТ 16371-2014, 5.3.2 |
| Rear edges of shelves and стойки against the ХДФ | none | `принято`: covered by the back panel |

Clause 5.3.2 was read at [meganorm.ru](https://meganorm.ru/mega_doc/norm/gost_gosudarstvennyj-standart/18/gost_16371-2014_mezhgosudarstvennyy_standart_mebel_obshchie.html).

### Panels

Finished sizes include the edging. Cut size is the finished size minus the 2 mm edge; the 0.4 edge is not deducted (`принято`: it falls only on edges with clearance). If the edge bander pre-mills, the machine setting must add that allowance.

| No. | Panel | Finished size | Cut size | Pcs | Changes with site measurements |
|---|---|---|---|---|---|
| Б-01 | Боковина левая, white | 2450 × 450 | 2450 × 448 | 1 | Height, depth |
| Б-02 | Боковина правая, décor | 2450 × 450 | 2450 × 448 | 1 | Height, depth |
| С-01, С-02, С-03 | Стойка (each drilled differently) | 2450 × 347 | 2450 × 345 | 3 | Height |
| П-01 | Shelves 1, 2, 3, sections 1 and 2 | 710 × 347 | 710 × 345 | 6 | Length, if width changes |
| П-02 | Shelves 4, 5, sections 1 and 2 | 710 × 347 | 710 × 345 | 4 | Length, if width changes |
| П-03 | Mezzanine shelf, sections 1 and 2 | 710 × 347 | 710 × 345 | 2 | Length, if width changes |
| П-04 | Mezzanine shelf, sections 3 and 4 | 550 × 347 | 550 × 345 | 2 | No |
| П-05 | Upper and lower shelf, sections 3 and 4 | 550 × 347 | 550 × 345 | 4 | No |
| П-06 | Centre support, on the floor | 308 × 347 | 308 × 345 | 2 | No |
| П-07 | Centre support, between shelves | 313 × 347 | 313 × 345 | 4 | No |
| Ц-01 | Rib under П-02 and П-03, one at the rear and one at the front | 700 × 60 | 700 × 60 | 12 | Length, if width changes |
| Ц-02 | Rib for П-04 (rear, and on top at the front) and П-05 (middle) | 540 × 70 | 540 × 70 | 8 | No |
| З-01 | ХДФ, section 1 | 2450 × 716 | same | 1 | Height, width |
| З-02 | ХДФ, section 2 | 2450 × 724 | same | 1 | Height, width |
| З-03 | ХДФ, section 3 | 2450 × 564 | same | 1 | Height |
| З-04 | ХДФ, section 4 | 2450 × 556 | same | 1 | Height |

- **Net area:** white ЛДСП 16 is 9.21 m², décor ЛДСП 16 is 1.10 m², ХДФ is 6.27 m². `рассчитано`
- **Shelf length tolerance:** +0 / −0.5. `принято`: longer shelves would push the стойки out of plumb.
- **Ribs** are 10 shorter than their shelf, 5 at each end, so they never jam. `принято`
- **Rib positions:** rear ribs are flush with the rear edge. Front ribs have their front face 10 behind the front edge of the shelf, so the screw heads stay clear of the edging. The rib of П-05 is on the middle of its depth, 165.5 from the front edge. `принято`
- **Height of Ц-02:** at 60, П-04 passes or fails the sag limit depending on where the rod is screwed on; at 70 it passes for every position tried. `рассчитано`
- **Marking:** every part carries the product number and its part number, for example «ШК-2612-01 / П-01», in a place that ends up hidden (ГОСТ 16371-2014, 5.4.4). The places are in `model/parts.json`.
- **ХДФ joints** fall on the middle of each стойка, with 2 per sheet for clearance: 716 + 724 + 564 + 556 + 4 × 2 = 2568. `рассчитано`
- **ХДФ sheets** must be at least 2450 long. If the supplier has only 2440, split each sheet at Z 1968, behind the mezzanine shelf.

### Joints

The body is built upright in place, from left to right. Lying down and tipped up, it would need about 2491 of height (2450 × 450 diagonal), and the room has 2460. A single vertical needs only 2450.05 to be raised, plus about 2450 of free floor.

Shelves on both sides of a стойка sit at the same heights, so a конфирмат can be driven from one side only. This gives one rule:

| Shelf end | Joint |
|---|---|
| Left end, sections 1 to 3 | 2 полкодержатели Ø5 |
| Right end, sections 1 to 3 | 2 конфирматы 7×50, driven through the стойка from the right |
| Both ends, section 4 | 2 corner brackets per end, underneath, 45 and 300 from the front edge; nothing shows on the outside of Б-02 |
| Left end of both mezzanine shelves and shelf 3 (sections 1 and 2), and of all shelves in section 3 | 1 extra corner bracket, 250 from the front edge, so the стойки cannot spread. In section 3 it also keeps П-04 on its pins when the loaded rod is pulled out |
| Left end of П-04 in section 3 | A second extra bracket, 75 from the front edge: it takes the load of the pulled-out rod off the front pin |
| Rib to its shelf | 3 конфирматы 7×50 through the shelf, in the middle of the rib and 50 from each end, fitted in the workshop. From above; the front rib of П-04 from below |
| Shelf to the centre support below it | 2 конфирматы 7×50 from above, 60 and 287 from the front edge, on the middle of the shelf length (355) (`принято`: the same distances as at the стойки) |
| Foot of each П-07 | 1 corner bracket, 320 from the front edge |

Конфирмат holes are Ø5 blind in the end, Ø7 through, Ø10 countersink: [Häfele step drill 001.22.485](https://files.hafele.co.uk/catalogfiles/www/14CFC416A.pdf) for 38 and 50 mm confirmats. Depth in the end is at least 50 − 16 = 34; 36 is used (`принято`).

**Конфирмат positions on the стойки.** Heights are from the bottom of the panel. The panel stands on 5 mm pads, so height = underside of shelf − 5 + 8. `рассчитано`

| Стойка | Heights of hole axes | Distance from front edge | Holes |
|---|---|---|---|
| С-01 | 316, 645, 974, 1304, 1634, 1963 | 60 and 287 | 12 |
| С-02 | 316, 645, 974, 1304, 1634, 1963 | 60 and 287 | 12 |
| С-03 | 316, 847, 1963 | 60 and 287 | 6 |

- Distances from the front edge are `принято`. They keep the screws clear of the rib and of the полкодержатели.
- Полкодержатели sit at 37 and 310 from the front edge of С-01 and С-02, and at 137 and 410 from the front edge of Б-01. The axis is 2.5 below the underside of the shelf. Hole Ø5, 10 deep, with a pocket Ø8 × 1.5: the pin [Boyard P101ZN.56](https://www.boyard.biz/catalog/shelf/p101zn.56.html) has a collar Ø7 × 1, which would otherwise hold the shelf end 1 away from the panel. Pin and collar are from the maker's drawing, the pocket is `принято`.
- П-04 and П-05 get the same two end holes in sections 3 and 4, so the pieces cannot be mixed up. In section 4 they stay empty, hidden against Б-02.
- Corner brackets are drilled on site through the bracket itself, because the hole pattern has to be measured on the bought part (section 10, item 9).
- Eight screw heads stay visible on С-02 inside section 3. They get white caps. All the others are covered by the next shelf.

### Hardware

| Item | Qty | Note | Origin |
|---|---|---|---|
| Конфирмат 7×50 | 102 | 30 shelf ends + 60 ribs + 12 centre supports | `рассчитано` |
| White caps for конфирматы | 72 | 8 on С-02, 60 at the ribs, 4 on top of shelf 3 | `рассчитано` |
| Полкодержатель Ø5 | 30 | Boyard P101ZN.56, 10 kg a pair | `рассчитано` |
| Corner bracket for shelves | 24 | 8 left ends + 12 section 4 + 4 support feet | `рассчитано` |
| Corner bracket for floor, ceiling and rear wall | 25 | Section 6. One leg drilled up to Ø6.5 for the dowel screw | `рассчитано` |
| Screw 3.5×16 for brackets | 73 | 24 × 2 + 25 × 1 | `рассчитано` |
| Dowel and screw for brackets | 25 | 1 per floor, ceiling or wall bracket: 8×40 with 6×60 | `рассчитано` |
| Dowel and screw for Б-01 | 6 | Section 6 | `рассчитано` |
| Cap for the dowels of Б-01 | 6 | – | `рассчитано` |
| Выдвижная торцевая штанга, 300 | 2 | Rating, closed length and holes: `уточнить у поставщика` | `задано` |
| Screw for the rod | 8 | 4 per rod, at most 14.5 into the board; confirm with the rod model | `рассчитано` |
| Roller set per door | 4 | 2 upper and 2 lower rollers with screws, for the open profile | `рассчитано` |
| Assembly screw 6×35 for the middle rails | 16 | 2 per rail. The roller set holds 4 more per door, for the top and bottom rail | `рассчитано` |
| Стопор нижний | 4 | 1 per door | `рассчитано` |
| Стопор верхний | 2 | For the two middle doors | `рассчитано` |
| Зажим для шлегеля | 16 | 4 per door | `рассчитано` |
| Plastic pads under verticals and П-06 | by site | 5 nominal; 4.6 under П-06, because its 0.4 edging is not deducted | `принято` |

---

## 5. Doors

| Item | Value | Origin |
|---|---|---|
| Number of doors | 4 | `задано` |
| System | TANDEM «Стандарт», open vertical profile, silver | `принято`: replaces the Aristo СТАНДАРТ you gave (`задано`), **needs your approval** |
| Tracks | 2, doors alternating between them | `принято`: every section opens fully |
| Filling | ЛДСП 10, two middle rails, three equal panels | `задано` |
| Шлегель | Yes | `принято`: seals against dust and softens closing |

**Formulas** from the [TANDEM catalogue](https://mebelre.ru/upload/iblock/b49/97pk57yb09mbeihq9702wznnrusd0oe6.pdf): «Стандарт», open profile, 4 alternating doors with шлегель, no soft-close, PDF p. 7; filling ЛДСП 10, PDF p. 8. All results are nominal.

| Size | Formula | Result |
|---|---|---|
| Opening width Lпр | 2600 − 2 × 16 | 2568 |
| Opening height Нпр | smallest a + smallest b at the door line (9.1) | 2460 |
| Track length | Lпр | 2568 |
| Door height | Нпр − 40 | 2420 |
| Door width, 4 alternating, with шлегель | (Lпр + 65) / 4 = 658.25 | 658 |
| Horizontal rail length | Lдв − 52 | 606 |
| Panel width, ЛДСП 10 | Lдв − 37 | 621 |
| Panel height, all three together | Ндв − 58 − 2 × 9 | 2344 |
| Each panel, 12 pcs | 2344 / 3, rounded down | 781 |

**Part numbers** (`принято`)

| No. | Part | Length or size | Pcs | Bought as | Pieces from one bar |
|---|---|---|---|---|---|
| Д-01 | Вставка двери-купе, ЛДСП 10 | 781 × 621, décor vertical | 12 | Sheet 2750 × 1830, 2 pcs | – |
| Д-02 | Профиль вертикальный открытый, левый | 2420 | 4 | Bar 5400, 4 pcs together with Д-06 | 2: one Д-02 and one Д-06 |
| Д-06 | Профиль вертикальный открытый, правый | 2420 | 4 | See Д-02 | – |
| Д-03 | Рамка верхняя | 606 | 4 | Bar 6000, 1 pc | 9 |
| Д-04 | Рамка нижняя | 606 | 4 | Bar 6000, 1 pc | 9 |
| Д-05 | Рамка средняя, with a screw | 606 | 8 | Bar 6000, 1 pc | 9 |
| Н-01 | Направляющая верхняя | 2568 | 1 | Bar 3000, 1 pc | 1 |
| Н-02 | Направляющая нижняя | 2568 | 1 | Bar 3000, 1 pc | 1 |

The shop gives no article numbers for these profiles, so they are ordered by name and link (section 12).

**Assembly in the workshop.** The doors are put together in the workshop and come finished on the second visit. The nine steps Д1 to Д9 are in «Производственная спецификация» and on the 3D page under «Дверь». Order and tools follow the 13 assembly drawings of the [catalogue](https://mebelre.ru/upload/iblock/b49/97pk57yb09mbeihq9702wznnrusd0oe6.pdf), PDF p. 10. One door takes three Д-01, one each of Д-02, Д-06, Д-03, Д-04 and two Д-05, eight assembly screws 6×35, two lower and two upper rollers, two adjusting screws, four clips and one lower стопор.

**Holes in Д-02 and Д-06.** Drilled through the шлегель groove, 8.6 from the rear face: Ø6.5 through both walls, then Ø10 through the outer wall only. Both profiles get the same heights and are mirror images. Heights are measured from the lower end of the profile.

| Hole | Height | Origin |
|---|---|---|
| Adjusting screw of the lower roller | 7.5 | Maker, PDF p. 9 and 10 |
| Bottom rail | 40.5 | Maker, same |
| Middle rail 1 | Ндв / 3 + 23.57, to the nearest 0.5: 830 | `рассчитано` |
| Middle rail 2 | 2 × Ндв / 3 + 7.83, to the nearest 0.5: 1621 | `рассчитано` |
| Top rail | 7.5 from the upper end | Maker, same |

- The maker gives no height for the middle rails. It follows from the three equal boards and the seats of the rails, which were traced from the sections on PDF p. 3 and 4, where they are not dimensioned. With these holes 1.7 / 2 / 2.1 stay free above the boards; saw, drill and tracing may take 1.2 of it.
- Both heights are calculated again for the measured opening and rounded to 0.5. Whole millimetres are too coarse: at one opening out of three they leave less than that 1.2 above a board.
- Before any part is cut, 50 is cut from every bought profile and the seats are measured (step Д1). If one differs from the traced size by more than 0.5, the two middle heights are recalculated.
- The adjusting screw needs a key of 4, the assembly screw a key of 5.
- The upper assembly screws cannot be reached once the door hangs in the top track, so the frame is tightened and its diagonals are measured before that.

**Maker's limits** (PDF p. 7)

| Limit | Maker | This design |
|---|---|---|
| Height | up to 2750 | 2420 |
| Width | 500 to 1300 | 658 |
| Weight | up to 35 kg, from the shop card of the roller set | 20.6 kg counted on the high side; about 15 kg expected from the sections of the profiles |
| Height to width | TANDEM gives none; the [Aristo catalogue 2024](https://aristo.expert/upload/iblock/dd8/waqwbayyl599msdlsw17kg4649srmnk5/Katalog_ARISTO_Rus_2024_20_03_web.pdf), PDF p. 19, allows 4:1 and advises 3:1 | 3.68:1, so slimmer than advised |
| Full-height 8 or 10 mm board | not recommended by Aristo, same page | avoided by the two rails |

**Стопоры and шлегель clips.** Lower stops for every door, upper ones only for the two middle doors, 4 clips per door: [TANDEM kitting instruction](https://mebelre.ru/upload/iblock/dff/c3qegcjtdf1vepitdzf7vjad618y59is.pdf), p. 2. Stops, clips and шлегель in the estimate are made by others; try them on a piece of the profile before ordering (section 10, item 7).

**Full opening, by section.** Four doors: 710, 710, 550, 550, all complete. With three doors the first hanging section would open by only 263 of 550.

**Order the doors only after the body is standing and the real opening has been measured.**

---

## 6. Fixing to the building

| Part | To what | How | Points | Origin |
|---|---|---|---|---|
| Б-01 | Left concrete wall | Screws and dowels through the panel from inside, with packers so it stands plumb | 6: heights 150, 1139 and 2200 from the bottom of the panel, two per height, at 100 and 300 from the rear edge | `принято`: clear of all shelf levels |
| С-01, С-02, С-03 | Floor | Corner brackets | 2 each | `принято` |
| С-01, С-02, С-03 | Concrete ceiling | Corner brackets | 2 each | `принято` |
| С-01, С-02, С-03 | Rear wall, through the ХДФ | Corner brackets | 2 each | `принято` |
| Б-02 | Floor and ceiling | Corner brackets on the inside | 2 + 2 | `принято` |
| Б-02 | Rear wall | Corner brackets on the inside | 3 | `принято`: this panel takes the impact of the doors |
| ХДФ | Rear wall | Mounting adhesive, before the verticals go up | – | `принято` |
| Верхняя направляющая | Concrete ceiling, solid only | Nail plugs 6×40 in holes Ø6, 50 deep, packed level | 6: 50 from the ends, at most 500 apart | `принято` |
| Нижняя направляющая | Floor | Double-sided tape | – | `принято`: advised for Aristo tracks ([catalogue 2024](https://aristo.expert/upload/iblock/dd8/waqwbayyl599msdlsw17kg4649srmnk5/Katalog_ARISTO_Rus_2024_20_03_web.pdf), PDF p. 25); confirm for TANDEM |

Brackets: 3 × 6 + 4 + 3 = 25.

**Bracket positions** (`принято`). Floor and ceiling: 80 and 270 from the front edge of the стойки; on Б-02 at the same depth. Rear wall: 1139 and 2200 from the bottom of the panel, the same laser line as the dowels of Б-01; Б-02 has a third one at 600. All sit on the right face of the стойки and the inner face of Б-02.

**Setting out in plan.** Everything is set out from one floor line, 500 from the rear wall at both ends of the wardrobe and so parallel to it. X = 0 and the lines of all panels are at a right angle to that line, not to the walls. Checked with 900 / 1200 / 1500 within 1: the shelf corners then leave the front line by at most 1. `принято`: the corner may be out by 5 on 450, which is 29 over the width of the wardrobe.

**Front line.** The front edges of the стойки stand on one straight line, parallel to that floor line, 348 forward of the most protruding point of the glued ХДФ: 347 of panel and 1 free. The front edges of Б-01 and Б-02 are 100 ± 5 ahead of it. Where the wall falls back, the gap stays behind the стойки. `принято`: the shelves are 347 deep as well, so a стойка pushed into a hollow of the wall would leave the shelf in front of its neighbours.

**Packers under brackets.** The screw of a bracket sits 20 from its corner. At the floor the panel stands on 5, so the screw is 15 from the end of the panel. Where the gap is larger, a packer as thick as the difference (gap − 5; at the rear wall, the whole gap) goes between the bracket and the building, and the screw stays 15 from the end. At most 16; beyond that, stop. `принято`: without a packer the screw comes out of the board at a gap of 20.

**Holes for the bracket dowels.** Ø8, 60 deep, measured from the floor, the ceiling or the face of the ХДФ. The dealer's card asks for 45, but without a packer the 6×60 screw goes 58.5 deep and would hit the bottom. The 6×60 is long enough with packers up to 13; thicker ones, up to 16, need a 6×70. `принято`

**Dowel holes of Б-01.** Position is settled; Ø8 is for the DuoXpand 8×80 T of the estimate. Drill and countersink them only after the left wall has been examined and the dowel is confirmed (section 10, item 5). The heads must sit flush, or the caps do not close.

**Dowel strength.** The most loaded rear-wall dowel needs 451 N. `рассчитано`

| Dowel | Concrete | Solid brick | Perforated brick | Source |
|---|---|---|---|---|
| Б-01: fischer DuoXpand 8×80 T | 1390 N in tension, 4230 N in shear, from 80 thick | 860 N | 210 N | [fischer load table](https://fiproductmedia.azureedge.net/media/Load%20Tables/Load%20Tables%20fischer/LT_DUOXPAND_EN.pdf) |
| Brackets: Sormat NAT 8×40, screw 6×60 | 700 N | 600 N | no value | [dealer's card](https://srrf.ru/product/9640075008/); the maker's page did not open, so `уточнить у поставщика` |

A rear wall of perforated or hollow brick needs another dowel: neither of these reaches 451 N there.

**Height chain of a vertical:** 5 pads + 2450 panel + 5 gap = 2460. `принято`: 5 below keeps the board off a wet floor and takes up its slope; 5 above lets the panel stand up. The gap above Б-02 is visible, so it is closed with sealant up to 5 and with a décor strip, cut in the workshop to the measurement, above that.

Before drilling concrete, check for hidden wiring and pipes. If the floor is heated, don't drill it: brackets are glued instead, and the ceiling and wall brackets carry the fixing.

---

## 7. Allowed loads

Evenly spread. These figures go on the drawings.

| Place | Allowed load | Sag when new | Limit | After years of constant full load |
|---|---|---|---|---|
| Sections 1 and 2, shelves 1 to 3 | 30 kg each | 0.23 | 1.73 | 0.74 |
| Sections 1 and 2, shelves 4 and 5 | 15 kg each | 0.91 | 3.55 | 2.97 |
| Sections 1 and 2, mezzanine | 15 kg each | 0.91 | 3.55 | 2.97 |
| Sections 3 and 4, shelves | 12 kg each | 0.60 | 2.75 | 1.94 |
| Sections 3 and 4, mezzanine | 10 kg boxes + 10 kg on the rod | 0.69 | 2.75 | 2.24 |

- **Limit:** ГОСТ 16371-2014, table 3 (5.2.30): at most 5.0 mm per metre for loose shelves.
- **Loads:** ГОСТ 19882-91 with amendment 1, 1.6 ([text](https://files.stroyinf.ru/Data2/1/4294833/4294833545.htm)) tests book shelves with 120 даН/м², linen shelves with 60 and clothes rods with 30 даН/м. Here that is 30.1 kg on shelves 1 to 3, 15.1 kg on shelves 4 and 5, 11.7 kg on П-05 and 9.2 kg on a rod. The standard holds the load for 7 days (8.5); this design keeps to the limit over years. These are engineering values, not a certificate.
- **Calculation:** thin plate on its real supports, `model/plate.py`, own weight included (700 kg/m³, `принято`), E = 1600 MPa. That modulus is the minimum for type Р2 boards over 13 and up to 20 mm: [ГОСТ 10632-2014, 4.4.2 and table 4](https://sveza.ru/upload/iblock/7a1/1hy6v8sebwrhl9v7p9qg5ynghp53m3by.pdf). The board must therefore be type Р2.
- **Long-term column:** the new value × 3.25, from a creep factor of 2.25 for structural chipboard types P4 and P5 in dry rooms ([EN 1995-1-1, table 3.2](https://www.phd.eng.br/wp-content/uploads/2015/12/en.1995.1.1.2004.pdf)). Applying it to furniture board is an extrapolation (`принято`). Real use, with shelves partly empty, gives less.
- **Полкодержатели:** the maker allows 10 kg per pair. The most loaded pair carries 9.4 kg (П-03). П-04 in section 3 puts 11.5 kg on its left end; two brackets take the rest. `рассчитано`
- **Rod:** sellers list 300 mm pull-out rods at anywhere from 3 to 20 kg, so the lower of 10 kg and the maker's rating applies. With the rod pulled out and fully loaded, the shelf dips by about 0.9 for that moment. The rod of the estimate (SKM 1779) is sold without a rating.

---

## 8. What each main decision came from

| Decision | Source |
|---|---|
| Four doors | You, round 1 |
| Left боковина, 710 / 710 / 550 / 550 | You, round 1 |
| 1100 clear hanging in both sections | You, round 1, and the sketch |
| 450 including doors | You, round 1 |
| Rear rib under the undivided shelves | You, round 2 |
| Rib also under the mezzanine in sections 3 and 4 | `рассчитано`: without it, 3.3 of sag against a limit of 2.75 |
| 3 mm ХДФ back, fixed to the wall first | You, round 2 |
| Hand drilling, конфирматы and полкодержатели | You, round 2 |
| Board doors, two rails | You, rounds 2 and 3 |
| Clean outer face of Б-02 | You, round 3 |
| Heavy items on the left, centre support under shelves 1 to 3 | You, rounds 3 and 4 |
| White inside, décor outside | You, round 4 |
| Five shelves on the left | Sketch: five bold lines, and the replacement line drawn about 280 above the floor on the printed page |
| Front ribs on П-02 to П-04, middle rib on П-05 | You, 2026-12-24: fix A in `model/feasibility.md` |
| 30 kg on shelves 1 to 3, 12 kg on П-05 | You, 2026-12-24, from the ГОСТ 19882-91 test loads |
| Products in stock in Chelyabinsk, or an analogue; estimate with links and prices | You, 2026-12-24 |
| Product number ШК-2612-01 | `принято`, 2026-12-24: year, month, order in the month |
| Wardrobe tight to the left wall | You, round 3. The separate vertical line on the sketch is taken to be the wall |

---

## 9. Site-measurement sheet

Tools: laser level, tape, 2 m straightedge, square, detector for wiring. Remove skirting first where the wardrobe will stand.

Measured by: ____________  Date: ____________

### 9.1 Floor and ceiling

Set the laser horizontal at about 1 m. At each point measure down to the floor (**a**) and up to the ceiling (**b**).

| X from the left wall | a, 30 from rear wall | b, 30 from rear wall | a, 410 from rear wall | b, 410 from rear wall |
|---|---|---|---|---|
| 8 | | | | |
| 734 | | | | |
| 1460 | | | | |
| 2026 | | | | |
| 2592 | | | | |

| Rule | Nominal | Affects |
|---|---|---|
| Vertical length = smallest a + smallest b − 10 | 2450 | Б-01, Б-02, С-01 to С-03, all ХДФ |
| Mezzanine clear height = smallest a + smallest b − 1976 | 484 | No panel; note it on the drawing |
| Check before unpacking, with panels already cut to length Lв: smallest a + smallest b at least Lв + 8 | 2458 | Lower: stop. The sum at a single point is not enough, because floor and ceiling can slope together |
| Same check: smallest a + largest b at most Lв + 25; at X = 2592, smallest a + b there at most Lв + 20 | 2475; 2470 | Higher: stop. Ceiling brackets with packers up to 16; the gap above Б-02. At the first measurement a larger difference means asking the designer, because all verticals have one length |
| Door height = smallest a + smallest b at 410 − 40 | 2420 | Doors, only after assembly. Both tracks are straight, so a slope takes height away although a + b stays the same |
| Largest minus smallest a at 410, over 2 | – | Not a stop for the body. The bottom track needs levelling: section 10, item 7 |
| Pads under each vertical = 5 + (its a − smallest a) | 5 | Pads only |
| Shelf heights and drilling | unchanged | – |
| Difference between largest and smallest a, or b, over 15 | – | Stop and ask the designer |

### 9.2 Width

Measure from a plumb line through the most protruding point of the left wall (X = 0) to the first obstacle on the right (wall corner, door frame, open entrance door). Not from the wall itself: where it falls back, the value would come out too large.

| Height | 30 from rear wall | 450 from rear wall |
|---|---|---|
| 100 | | |
| 1200 | | |
| 2400 | | |

| Rule | Affects |
|---|---|
| Smallest value 2605 or more: width stays 2600 | Nothing |
| Smaller: new width W = smallest value − 5, and left shelf length L = (W − 80 − 1100) / 2 | П-01, П-02, П-03 = L; Ц-01 = L − 10; З-01 = L + 6; З-02 = L + 14; each half beside the centre support = (L − 16) / 2 |
| L comes out under 650 | Stop and ask the designer |

Check with nominal values: (2600 − 80 − 1100) / 2 = 710.

### 9.3 Left wall and rear wall

| What | Where | Result |
|---|---|---|
| Left wall: gap to a plumb laser line at a right angle to the rear laser line | Heights 100, 1200, 2400; at 30 and 420 from the rear wall | |
| Rear wall: gap to a laser line parallel to it, 500 from it at X = 8 and X = 2592 | X = 8, 734, 1460, 2026, 2592 and between them; heights 100, 1200, 2400 | |
| Corner between left and rear wall | Square, 450 along each side | |

| Rule | Affects |
|---|---|
| Left wall out of plumb by up to 10: Б-01 stands plumb against the highest point, packers behind, gap covered | No panel. The dowel must be longer by the packer |
| Corner: gap at the end of the square over 5 | Stop and ask the designer. Up to 5, Б-01 stands square to the front line, with packers at its dowels |
| Left wall out by more than 10 | Stop and ask the designer: a filler strip is needed and the width chain changes |
| Rear wall: depth of Б-01 = 450 + r at X = 8; depth of Б-02 = 450 + r at X = 2592. Here r is the smallest of the three gaps (heights 100, 1200, 2400) minus the smallest gap on the whole wall. Set in the workshop before cutting; nothing is trimmed on site. Set r to 0 if in doubt: the gap at the back is hidden | Б-01, Б-02 |
| Rear wall uneven by more than 15 (largest minus smallest gap) | Stop and ask the designer |

### 9.4 Boards on delivery

| What | Rule | Affects |
|---|---|---|
| Actual thickness of white ЛДСП and of décor ЛДСП | 15.7 to 16.3: no change. Otherwise L = (W − sum of the five verticals − 1100) / 2, with W from 9.2 (2600 if the width stays) | П-01, П-02, П-03, Ц-01, З-01, З-02 |
| The same, white board outside 15.7 to 16.3 | The shelves change the heights too: П-06, П-07, shelf levels and every hole height. Enter the real thickness in `model/params.json` and regenerate; don't correct by hand | П-06, П-07, drilling of Б-01 and the стойки |
| Example: the décor exists only in 18 | L = (2600 − 4 × 16 − 18 − 1100) / 2 = 709 | Same |

### 9.5 Write down as well

| Question | Answer | Why it matters |
|---|---|---|
| Rear wall material (concrete, block, brick, plasterboard) | | Dowel type |
| Left concrete partition: thickness | | The DuoXpand dowel needs at least 80 |
| Ceiling: bare slab, stretch or plasterboard; hollow slab or solid | | Brackets need concrete; the nail plugs of the top track need it solid |
| Wiring, pipes, sockets or switches behind or above the wardrobe | | Drilling, cut-outs in the ХДФ |
| Floor covering, and is the floor heated | | Whether brackets may be screwed down |
| Skirting and cornice: height, thickness, can they be removed | | Must be removed, or the panels notched |
| Free floor of 2450 in front of the wardrobe to raise a panel; ceiling even along the way | | С-01 to С-03 are walked in upright with 9 to spare |
| Route in: size of the lift, stairs, width of both corridors at each corner | | A 2450 × 450 panel needs about 0.9 m at a right-angled corner |
| Passage left in front of the wardrobe | | Pulling out the rods |

---

## 10. Open questions

None of these changes a panel size in section 4, except where section 9 gives the rule for it.

| No. | Question | Who answers | What it blocks | Default until answered |
|---|---|---|---|---|
| 1 | Closed 2026-12-24: ribs added to all twelve undivided shelves, see section 4 | – | – | – |
| 2 | Décor, 16 and 10 mm: the client has not chosen it. Board type Р2 is to be shown by its quality passport | You and the client; supplier | Ordering boards and edging; check thickness by 9.4. Sheets must be at least 2470 long. The cutting layouts are drawn for the sheets of section 12: any other sheet needs a new layout | «Бодега светлый» D1441 in the estimate |
| 3 | Closed 2026-12-24: полкодержатель Boyard P101ZN.56, see section 4 | – | – | – |
| 4 | Pull-out rod SKM 1779: load rating, hole spacing; the shop shows neither. Closed length 302 or less, as in section 3 (331 is the room there, but 29 of it is the reserve to the doors) | Supplier | Marking П-04, load label | Rating: the lower of 10 kg and the maker's |
| 5 | Do the chosen dowels suit the walls, and does the supplier confirm the 700 N of the NAT 8×40? DuoXpand comes to order: stock to be asked | Supplier, after 9.5 | Buying the dowels; drilling the 6 dowel holes of Б-01. Not cutting | Dowels of section 6 |
| 6 | TANDEM «Стандарт» instead of Aristo СТАНДАРТ: do you and the client accept it? | You and the client | Ordering doors. Not cutting | TANDEM |
| 7 | Is the bottom track placed as in section 3? Travel of the adjusting screw, diameters of the rollers, height of the upper roller and thickness of its fork: the maker's documents give none of them. How to level the bottom track when the floor at the door line is out by more than 2 (it is only taped down); tape or screws for it. Do the стопоры and clips of other makers fit the TANDEM profiles, and can a roller pass over a stop? Is the price of the шлегель per metre? | Supplier; trial on a piece of profile | Ordering and installing doors | `уточнить у поставщика` |
| 8 | Does the rest of the Stage 1 document (variants A and B) contradict four board doors? The caption on page 5 says both variants share the same filling, so they probably differ in the doors | You | Ordering doors. Not cutting | Doors as in section 5 |
| 9 | Corner bracket: thickness and hole positions of a bought sample. The 20 from the corner was read from the shop's photo | Workshop | Buying the brackets, drilling them up to Ø6.5 | 20 |
| 10 | Fit of the real door parts: board 10 in grooves traced as 9.5 to 10.1, head of the bought screw through Ø10 (9 is taken from another maker's screw), seats of the rails | Workshop: step Д1 on the samples, then one finished door | Drilling Д-02 and Д-06; doors 2 to 4 wait for door 1 | Sizes of section 5 |

---

## 11. Numbers added by the documents

Added 2026-12-24 with the first issue of the assembly instruction and the workshop specification. **Not yet approved.** No panel size or hole depends on them: `model/build.py` does not read this block (`documents` in `model/params.json`). `model/check.py` tests that a room within these limits still takes the wardrobe.

| Number | Value | Origin | Why |
|---|---|---|---|
| People | 2 | `принято` | A 2450 panel is raised and held by two |
| Time for the body, first visit | 9 h | `принято` | My estimate for two people and 34 steps, not a measured time. Correct it after the first wardrobe |
| Time for the doors, second visit | 3 h | `принято` | My estimate for two people and 8 steps, not a measured time |
| Room lower than nominal, by smallest a + smallest b: stop beyond | 2 | `принято` | Panels stand on 5 pads with 4.2 free when they are raised; a lower room leaves too little |
| Room higher than nominal, smallest a + largest b: stop beyond | 15 | `принято` | A ceiling bracket would need a packer over 16 |
| The same at Б-02: stop beyond | 10 | `принято` | The gap above Б-02 becomes too wide to close with sealant or a strip |
| Free width needed for 2600 | 2605 | `принято` | 9.2 |
| Floor or ceiling out of level: stop beyond | 15 | `принято` | 9.1: largest minus smallest a, or b |
| Rear wall out of line: stop beyond | 15 | `принято` | 9.3 |
| Floor line for setting out, from the rear wall | 500 | `принято` | Clear of the wardrobe, which is 450 deep |
| Right-angle check on the floor | 900 / 1200 / 1500, ±1 | `принято` | 3 : 4 : 5; reaches 1400 from the rear wall. In a narrower hallway 600 / 800 / 1000, ±0.5 |
| Left corner: gap at the end of a square with sides of 450 | 5 | `принято` | 9.3. Taken up with packers; nothing is trimmed |
| Thickest packer under a bracket | 16 | `принято` | Section 6. This one is in the model (`br_pack_max`) |
| Door zone, front line of the стойки to the front edge of Б-01 and Б-02 | 100 ± 5 | `принято` | The top track with its setback needs 81 |
| Free behind the shelves, at the most protruding point of the ХДФ | 1 | `принято` | Shelves and стойки are both 347 deep, so without it nothing is free |
| Overall size | ±5 | `принято` | ГОСТ 16371-2014, 5.2.1, table 1: over 2000 to 3150, ±5 |
| Просвет of a section | +1/-0 while the panels are set; ±1 at the final check | `принято` | A просвет under nominal does not let the shelf in. Shelves are cut +0/-0.5; a wider просвет pulls the стойки out of plumb when the конфирматы are tightened |
| Marking, height of a panel against the base line | ±1 | `принято` | As close as a pencil line on a laser beam can be drawn and read with a tape |
| Out of plumb over 2 m | 2 | `принято` | About one line of the bubble on a 2 m level; more shows as a wedge beside the closed door |
| Shelf out of level over its length | 1 | `принято` | A longer slope shows against the straight front edge of the стойка |
| Diagonals between the corners of Б-01 and Б-02 differ by | 3 | `принято` | Not measured floor to ceiling, because a floor that slopes by 5 alone gives 3.5. A door of 2420 can still be set straight with its rollers; their travel is to be confirmed by the supplier |
| Top track out of level; door gap uneven | 2 | `принято` | The rollers can still even out the doors; ГОСТ 16371-2014, 5.2.2 allows gaps up to 2 at doors |
| Force to slide a door | 3 даН | `принято` | ГОСТ 16371-2014, 5.2.30, table 3: force to slide a door, at most 3.0 даН |
| Cutting, any part except shelf length | ±0.5 | `принято` | Usual for a panel saw; shelves are cut +0/-0.5, because a long shelf pushes the стойки apart (section 4) |
| Position of a hole | ±0.3 | `принято` | check.py joins holes that are up to 0.3 apart, so a larger error may keep a конфирмат from entering |
| Depth of the hole for the dowels of Б-01, from the face of the panel | 90 or more | `принято` | fischer DuoXpand 8×80 T: least drill hole depth for through fixing, measured from the face of the panel ([maker](https://www.fischer-international.com/en/products/frame-fixings/frame-fixing-duoxpand/frame-fixing-duoxpand-with-countersunk-head-screw/562149-duoxpand-8-x-80-t)) |
| Nail plug of the top track, hole | Ø6 × 50 | `принято` | DILWIS 6×40: the plug and 10 for dust. Solid concrete only |
| Pilot hole for a 3.5 screw, diameter | Ø2.5 | `принято` | Smaller than the 3.5 thread, so the screw still bites; keeps the ЛДСП from swelling |
| Pilot hole, depth | 10 | `принято` | Shorter than the 14.5 the screw needs, so the tip still cuts and the drill cannot break through a 16 board |
| Distance between beads of adhesive on the ХДФ | 300 | `принято` | Holds the ХДФ flat between beads. The instructions on the tube have priority |
| First bead from the edge | 50 | `принято` | Keeps adhesive from being pressed out into the joint between two sheets |
| Largest distance between fixings of the top track | 500 | `принято` | Lower end of the 500 to 600 in the Petrovich guide, until the supplier answers |
| First fixing from the end of the track | 50 | `принято` | Far enough from the end not to tear the profile; the supplier may give another value |
| Doors on the rear track | 1 and 3 | `принято` | Agrees with the order of hanging: rear doors first. The supplier's drawing may ask for the opposite |
| Diagonals of one finished door differ by | 2 | `принято` | Leaves the vertical profiles 3.8 out of square over the height; one roller set 1 higher than the other makes them plumb again |
| Height and width of a finished door | ±1 | `принято` | Two saw cuts of ±0.5 |
| Lengths of the four rails of one door differ by | 0.3 | `принято` | They decide whether the vertical profiles are parallel |
| Traced seat against the bought profile: recalculate beyond | 0.5 | `принято` | At least 1.7 is free above a board, saw and drill use 0.8 of it |
| Sample cut from every bought profile | 50 | `принято` | Long enough to put the parts together by hand |
| Depth stop on the Ø10 drill, from its tip | 10 | `принято` | Opens the outer wall and stays 6 short of the inner one, on which the screw head rests |
| Top screws turned back for the fork of the upper roller | 2 to 3 turns | `принято` | The thickness of the fork is in no document |
| Table for one door | 2600 × 900 | `принято` | Holds 2420 × 658 lying flat |
| Lower end of a hanging door above the floor | 15 | `принято` | For the drawings only. The maker takes 40 off the opening and does not say how it is shared |
| Reserve when ordering edging and small fasteners | 10 % | `принято` | For trimming, lost and spoiled pieces; always rounded up |

---

## 12. Products and prices

Products, links, prices, shops and stock are kept in `model/prices.json` and nowhere else. `docgen/estimate.py` takes the quantities from the model and builds «Смета»; the two documents and the 3D page read the same lines. Every price is the one on the shop's page on 2026-12-24. The prices and the stock change daily: check them on the day of ordering.

| Stage | Sum, ₽ | Origin |
|---|---|---|
| Body: boards, edging, fasteners, hardware | 17 889.88 | `рассчитано` |
| Consumables for the site | 1 959.00 | `рассчитано` |
| Doors and tracks, second stage | 23 984.14 | `рассчитано` |
| **All materials** | **43 833.02** | `рассчитано` |

Labour, delivery and tools are not in it: there are no rates for them. The shop's own price list for sawing, edging and drilling is shown in the workbook for information only.

**Shops:** СКМ-Мебель (boards, edging, TANDEM profiles, small hardware), Боярд Челябинск (stops, clips, шлегель, screws), Лемана ПРО (brackets, dowels, adhesives, pads), Крепком (the DuoXpand dowels, to order, about 2026-12-28).

**Assumptions of the quantities**

| Number | Value | Origin | Why |
|---|---|---|---|
| Bead of adhesive on the ХДФ | Ø5 | `принято` | Gives 646 ml, three tubes of 280 with the reserve; the instructions on the tube have priority |
| Pads under each vertical and each П-06 | 2 | `принято` | Front and rear |
| Pads in a pack of 5 mm pads | 5 | `принято` | Taken from the weight; the shop's page does not give the number |
| Шлегель, unit of the price | metre | `принято` | The shop's page does not name the unit |

**Working décor:** Swiss Krono D1441 «Бодега светлый», because the same décor is in stock in 16 and in 10 mm. The edging «Бодега светлая» is made by another firm: compare it with the board before buying. Other décors with both thicknesses are listed in the workbook.
