# Blender brief: railway 3. Fix the five carriages and wagons before they go in the game

**First: `git pull origin main`.** The copy on the PC can be behind, and this page is newer than the models.

Batch log `docs/art/batches/railway-2.md`. The five were built in `59cf6938` and are staged, not in the game. The designer looked at the pictures on 25 Dec 2026 and said
***Fix them first***. This job mends what is listed here, makes the affected prints and **all** the pictures again, pushes, and **stops** for the designer's word on the new pictures.
Sizes, piece names and prints were set by `tools/blender/briefs/railway-2.md` and still hold; read its *Fit first*, *The prints* and *The pictures*, and nothing else first.

Every cause below was read in the scripts, so go straight to the line. One was read and not tried, and says so.
Nothing here needs a new shape or a new swatch. Everything is in `tools/blender/railway/`.

In the end-wall loops `for yo, sg in ((Y0, -1), (Y1, 1))`, **`+sg` is outward and `-sg` is into the wagon**. Three of the faults are that sign.

## 1. The black walls: two faces in one plane

`boarded()` lays its boards exactly on the plane it is given, with the joints `groove` behind it. Wherever the slab behind has a face in that same plane, the two fight: black in Cycles, flicker in the game.
The rule for all five: **a core slab stops 2 to 3 cm short of every boarded face, ends and tops included, and stands at least 1 cm behind the bottom of the joints.**

| Where | Cause | Fix |
| --- | --- | --- |
| Mail van, both end walls (4 m² each: the black back) | `body_walls()`: the core box and the right-side core pieces run the whole `Y0..Y1`, so their ends lie in the end boards' plane | End them 3 cm short, front and back. Their tops lie in the wall-top plane at Z = 3.0 too: 2 cm lower |
| Mail van, sides | `CORE` 1.235 is 3 mm behind the joints | About 1.22 |
| Goods van, the black corners | `walls()`: the side slab's ends lie in the end boards' plane, the end slab's sides (`2*HW` wide) in the side boards' plane | Shorten both by 2 to 3 cm. The end slab's outer face is 3 mm behind the joints: 2 cm or more |
| Goods truck, floor (9 m²) | The floor slab's top is exactly at `DECK`, where the floor boards lie | Drop the slab 2 cm |
| Goods truck, sides and ends | The side core (1.15, 0.076 thick) stands 2 mm **in front** of the joints on both faces; the end slabs too | Thin it to about 0.05 |
| Carriage, porch and saloon floor (7 m² in sight) | The deck slab's top is exactly at `DECK`, under the floor boards | Drop the slab 2 cm |
| Carriage, saloon corners | End slabs are `2*HW` wide and side slabs run the whole `SY0..SY1` | Shorten both by 2 to 3 cm. The red side slab stands level with the joints: 1 cm back |
| Guard's van, porch floor (2 m²) | The slab's top is exactly at the boards' height | Drop it 2 cm |
| Guard's van, walls | The core slabs stand level with the bottom of the joints | 1 cm back |

**The check:** `python tools/blender/railway/check_flush.py --list 9` (plain Python and numpy, half a minute; without numpy, `blender --background --python tools/blender/railway/check_flush.py -- --list 9`) reads the staged `.glb`s and lists every such place, in Blender's axes. All five fail today. Export, run it, and mend until all
five read **ok**. It also finds the small ones not listed here (the end beams' undersides, corner posts, the round window's ring). Thicken or move a part by 1 cm; never move the boards.

## 2. The reds, and why everything looks dim and orange: it is the pictures, not the paint

**Do not darken the red.** The atlas holds `#a34e43`; the sheet's red measures `#a24f43`. It turns `#541405` in the right-side picture because of `cars_preview.py`:

- The view transform is *Khronos PBR Neutral*, which takes a little of every channel away. On a dim face with no shine that leaves only the red. Worked out by hand, the sheet's red comes out of it as `#4f1304`.
  It does the same to the varnish (orange), the iron (brown) and the guard's blue. **The game uses no tone mapping: set `Standard`.**
- The sun comes from the front left, so the **right side and the back, the two the designer most needs, are photographed in shade**. Turn the sun for each view so it stands behind the camera's shoulder, and lift the sky.

Then judge colour, on a lit wall, against the sheet beside it. Lit red should land near `#995043`, varnish near `#a17140`, the goods van's boards near `#876b4f`.

Some paint **is** too pale, because `cars_kit.begin()` tints each swatch with the palette's *light* tone:

| Paint | Atlas now | Sheet | Do |
| --- | --- | --- | --- |
| Iron, all five | `#726556` to `#7f7469` (guard's van fine) | `#544c3f` to `#685e54` | Tint with *base*: it should read as dark iron, not timber |
| Goods van and truck boards | `#a58c75` | `#947151` | Browner and a step darker |
| Varnish | `#c79458` | `#b88349` | *Base* tone |
| Guard's blue | `#8c9195` | brief's `#74818f`, light `#93a0ac` | Less grey: ease the `soften(..., 0.55, 0.92)` |

If the red still looks hot in a lit `Standard` picture, tint it with *base* as well, and say so.

## 3. Gaps, missing parts and wrong-way parts

| Kind | Fault and cause | Fix |
| --- | --- | --- |
| Carriage | The raised roof is open at both ends: its box stops at Z 3.25 and the curved roof over it peaks at 3.36 | Close both ends with an arched head, as `roof()` does on the goods van |
| Carriage | The raised roof is a short box (Y 1.9 to 6.1). The sheet's reaches past the saloon at both ends and **sweeps down to it** at each end | Make it about 5.6 m with a sloped, curved end each way; louvres between, five ventilators along it. Under 3.6 m |
| Carriage, mail van | Ventilators are plain pointed or pale lumps | The sheet's: a round brass base, a louvred drum, a small cap and knob |
| Carriage, mail van, guard's van | Tail lamps and lanterns are boxes with a point | Round: a drum, a round glass, a cap, a ring handle. Eight sides is enough |
| Guard's van | The lookout is open under its curved roof: the plate stops at Z 3.285, the roof's underside is at 3.34 | An arched head at both ends |
| Guard's van | Patchy boards: `panel()` is called for each piece under, between and over the windows, and each call draws new random tones and its own board width. The foot, below Z 1.45, is a third set | One board grid a wall and **one tone a board**, used by every piece it runs through. Tones 0.93 to 1.07. The foot only a touch browner, no hard line |
| Guard's van | Windows are flat orange by day (`glow`); tail lamps wash out white at dusk | A dark warm glass by day, `glow` only in the lit pictures (the game lights them itself); red glass `#a01c14`, the bright spot weaker |
| Mail van | Golden corner posts end 1 cm **behind** the end boards, so they show on the sides only | Stand them 1 to 2 cm proud on the ends as well |
| Mail van | The brass line at the foot of each end is sunk in the wall (`yo - sg*0.09`) | `yo + sg*0.012` |
| Mail van | The sacks look like barrels: straight eight-sided turnings, stacked | Slumped, wider than tall, each its own size, a tied neck, leaning on each other |
| Goods van | Iron corner plates on the sides only (`ironwork`) | Wrap them round on to the ends, with rivets. They also cover the board ends |
| Goods truck | The ends' iron uprights, rivets and foot plate are sunk in the wall (`- sg`) | `+ sg`, rivets facing out. Add the plate round each corner that the comment promises; it hides the raw core ends |
| Goods truck | The stone load is pale sharp shards (`load_stone()`, `jit=0.28`) | Blunter blocks, corners knocked off, less jitter, stone's *base* and *dark* tones |

## 4. The prints

- **Carriage**: see-through slits stand beside each corner post. In `cars_print.py` the porch fills reach only X ±1.05 and start at Y 0.72, but the posts and railings are at X ±1.2, Y 0.62. Fill out to them, both ends, so posts, railings
  and gate stand **0.6 mm proud of a solid face**. Keep the shallow arch over the door.
- **Guard's van**: its porch fill (X ±1.0, posts at 1.14) may have the same slits. Not tried: look in the slicer view or a close-up.
- Make these again whatever changed: `carriage`, `guards-van`, `goods-truck-load-stone`. The other six only if a wall, roof or corner that `cars_print.py` reads has moved. Every report must read `"ok": true`, and every load must still lift out.

## What must not change

Lengths, widths and heights (the table in `railway-2.md`), nothing past 1.4 m from the track's middle, wheels, buffers and couplings, the hitches, and every piece name: `body`, `wheel_F`, `wheel_B`, `glass`, `tail_lamps`, the four `load_*` and the empties.
Triangles stay under the old limits: carriage 9,000 (now 6,438), mail van 7,000 (5,884), goods van 7,000 (5,412), truck 6,000 and 1,500 a load (7,706 in all), guard's van 8,000 (now 7,634, so save some first). One 1024 px atlas, under 1 MB each, `CARS_CHECKS PASS`.

## In this order

1. Mend `cars_preview.py` first (section 2) and take one picture of the mail van as it stands, so you judge true colours from the start.
2. Mail van, goods van, goods truck, guard's van, carriage: mend, export, `check_flush.py <id>`, front and back corners photographed and **looked at**.
3. The prints and their reports, then `make_cars_print_previews.sh`.
4. After the last change to any model, and not before: every contact sheet and print sheet (`compose_cars.py all`), the lit pictures of the carriage and guard's van, and the three trains (`train --id reach-flyer`, `steppe-hauler`, `old-smoke`, side, front
   corner and join). The last trains were rendered before the last mends, so none of them can be kept. Add a **back corner** of each train: that is where the black was.
5. Look at every picture beside its sheet. No black wall, no gap with sky in it, boards even, iron dark.

## Stop here

`node tools/validate-data.mjs`, `node tools/validate-art.mjs`, `node tools/build-animals.mjs --check`, then `git pull --rebase origin main` and push straight to `main`: scripts, models, STLs, reports, pictures, and a line in the batch log's Stops table reading *Fixed, waiting*.
If the job has to stop part way, push the kinds that are finished and say which are left.

Do **not** touch `data/components.json`, `docs/js/`, `docs/world/models/` or `docs/models/`, and do not move the signal: the wiring is the next job, after the designer's yes. End the report with the commit, the pictures' paths, what `check_flush.py` prints, triangles,
file sizes and print checks, anything in this list you left and why, and one question: are the five models and their prints approved?

On the roadmap this is alongside the eight steps and moves none of them.
