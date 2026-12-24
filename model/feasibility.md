# Feasibility: шкаф-купе 2600 × 2460 × 450

Date: 2026-12-24. Checked: `SPEC.md` revision 2, at nominal sizes. All sizes in mm. Product number: ШК-2612-01.

## Verdict

**The design passes.** 72 checks pass, none fail, and `python model/check.py` exits with 0. Seven items stay open until the site is measured or a supplier answers.

**Still do not cut.** The sizes are nominal until the measurement sheet in `SPEC.md`, section 9 is filled in.

## What failed first, and the fix

Revision 1 failed one of your ten checks. Every shelf without a centre support sagged past the limit after years under its rated load. Limit: 5.0 mm per metre of length (ГОСТ 16371-2014, table 3). "After years" includes creep of 225 % (EN 1995-1-1, table 3.2).

| Shelf | Limit | After years, revision 1 | After years, now | Load now |
|---|---|---|---|---|
| П-01, sections 1 and 2, shelves 1 to 3 | 1.74 | 0.63 at 25 kg | 0.74 | 30 kg |
| П-02, sections 1 and 2, shelves 4 and 5 | 3.55 | **8.77** at 15 kg | 2.97 | 15 kg |
| П-03, sections 1 and 2, mezzanine | 3.55 | **8.77** at 15 kg | 2.97 | 15 kg |
| П-05, sections 3 and 4, both shelves | 2.75 | **4.62** at 10 kg | 1.94 | 12 kg |
| П-04, sections 3 and 4, mezzanine | 2.75 | **7.78** at 10 + 10 kg | 2.24 | 10 kg + 10 kg on the rod |

You chose fix A on 2026-12-24: 12 more ribs from the same white board.

- **П-02 and П-03:** a second Ц-01 underneath, 10 behind the front edge.
- **П-05:** one Ц-02 underneath, at mid-depth.
- **П-04:** one Ц-02 on top at the front, clear of the rod that slides out below.
- **Ц-02 is 70 high instead of 60.** With 60, П-04 passed or failed depending on where the rod is screwed on, which we don't know yet. With 70 it stays between 2.14 and 2.41 for every position tried.

**What it costs in use:** on the left, the front opening of gaps 4 to 6 drops from 313–314 to 253–254. On the right, the mezzanine opening drops from 444 to 374.

**Rejected:** 25 mm shelves (all levels and drilling move, mezzanine drops from 484 to 475, an extra sheet) and steel tubes (slimmer, but cut and painted by another supplier). Both also passed every check.

## What passed

| Your check | Result |
|---|---|
| Chains | Width, height and depth close to 0 in every section, as do the ХДФ and the doors |
| Overlaps, shelf ends | 183 solids, no overlap; all 36 shelf ends meet a panel |
| Joints and holes | 102 of 102 конфирматы and 30 of 30 полкодержатели line up. Least board beside a hole 3, under a blind hole 2, between fixings on two sides of a panel 17.8 |
| Sheet, raising, assembly | Everything fits a 2750 × 1830 sheet. A vertical needs 2450.9 to be raised and the room has 2460. All 113 screws driven on site can be reached |
| Opening | Every section opens fully: 710, 710, 550, 550. Rod and hanger pass with 50 on each side |
| Door limits | 2415 × 658, about 21 kg, ratio 3.67. Allowed up to 4; the maker advises 3 |
| Rod and clothes | Garments up to 900 long; 20 clear of the doors. A coat thicker than about 120 would touch the inner door |
| Tipping and fixings | The body jams under the ceiling after 37 of lean, and stands even without fixings. The most loaded dowel takes 451 N; the reference dowel allows 990 N in concrete |
| Quantities | The hardware list matches the joints, and matches SPEC |

I also planted 12 errors in the model, such as a hole 3 mm off, a short shelf and a missing bracket. The checker caught all of them, before and after the fix.

## What I added or decided

Revision 1 left these out or left them open. They are now in `SPEC.md`:

1. **Missing hardware.** There were no screws or dowels for the brackets. Added: 71 screws 3.5×16, 25 dowels with screws, 8 rod screws, 6 dowel caps.
2. **Bracket positions.** In section 4 they sit 45 and 300 from the front edge. The extra left-end bracket sits at 250, near the rear: without it, П-04 in section 3 tips off its pins when the loaded rod is pulled out.
3. **Spare holes.** П-04 and П-05 get the same end holes in sections 3 and 4, so nobody can mix them up. The six unused holes are hidden against Б-02.
4. **Numbers for the door parts:** Д-01 to Д-05, and Н-01 and Н-02 for the tracks.
5. **Blind holes for конфирматы** are 36 deep; at least 34 is needed.
6. **Pads under П-06** should be 4.6, not 5. Its edging is not deducted, so it would push shelf 1 up by 0.4.
7. **Product number** ШК-2612-01: year, month, order in the month. My choice; if you number orders differently, change `product_no` in `params.json` and the header of `SPEC.md`.

## New from the standards

I read ГОСТ 19882-91 with amendment 1 ([text](https://files.stroyinf.ru/Data2/1/4294833/4294833545.htm)), which revision 1 had not used:

- **Test loads (1.6).** Books on shelves 1 to 3: 30.1 kg. Linen on shelves 4 and 5: 15.1 kg; on П-05: 11.7 kg. You raised the labels to 30 kg and 12 kg to match.
- **The test lasts 7 days (8.5), not years.** Your criterion is stricter, and the design now meets it.
- **Furniture fixed to the building is exempt** from the tipping test.

ГОСТ 16371-2014, 5.4.4 wants the part number and the product number on every part. `parts.json` gives both, with a hidden place for each part.

## What still depends on the site or a supplier

| Open item | Needed | What it can change |
|---|---|---|
| Left partition (added to the measurement sheet) | At least 100 thick, for the reference dowel SXR 8×80 | Dowels of Б-01 |
| Rear wall material | 451 N per dowel. Solid brick gives 570, perforated brick only 170 | Dowels of the rear brackets |
| Ceiling slab | Solid, or hollow | Dowels of the brackets and the top track |
| Width, height, walls | SPEC section 9 | Panels, by the rules there. Enter the results under `site` in `params.json` |
| Route in (added to the measurement sheet) | Corridor corners of about 0.9 m or wider; lift or stairs for 2450 × 450 | Whether the verticals get in |
| Free floor | 2450 in front of the wardrobe, and an even ceiling on the way: С-01 to С-03 are walked in upright with 9 to spare | Assembly |
| Board | Sheet at least 2470 long; a 2440 sheet does not work | Choice of board |
| Полкодержатель model | Hole axis below the shelf; 2.5 assumed | Pin holes in Б-01, С-01, С-02. **Don't drill them yet** |
| Rod model | 10 kg, closed length up to 302, hole pattern | Marking on П-04. Dealers list 3 to 20 kg |
| Doors | The opening, measured after the body stands; a current Aristo catalogue | All door parts |

## Limits of this proof

- Creep of 225 % is a figure for structural board, applied to furniture board.
- Bracket, pin and rod shapes are typical ones until the models are chosen. The rod's own screw holes are not checked against other holes.

## Files

| File | What it is |
|---|---|
| `params.json` | Every size with its origin; the product number; the site measurements |
| `build.py` | Derives the parts and writes `parts.json` |
| `parts.json` | Parts, marking, cutting sizes, edging, grain, hole tables, hardware, placement. Generated |
| `check.py` | All checks |
| `plate.py` | Shelf sag calculation, used by `check.py` |
