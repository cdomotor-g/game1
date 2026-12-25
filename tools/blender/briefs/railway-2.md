# Blender brief: railway 2. Five carriages and wagons, the truck's four loads, and their prints

Batch log `docs/art/batches/railway-2.md`. The designer approved all five look sheets on 25 Dec 2026
(*All five kinds*), models **and** STLs. This job makes both and then **stops**: nothing goes into the game
until the designer has seen the pictures (*Stop here*, at the end). Boats are not in it.

They are looks: no rule, no card, no tile. `node tools/art-pipeline.mjs` does not know them, so work from this
page. One at a time, in this order: **goods truck** with its loads (the plainest body, and it proves the shared kit and the
print), goods van, mail van, guard's van, carriage. The designer's rule for vehicles: **no less detail than the covered wagon**.

## Read first

1. `CLAUDE.md`, "A vehicle is built from parts" and "A building is a solid, and it prints with no supports".
2. `tools/blender/vehicles/README.md` (named pieces, origins, empties, the atlas) and `tools/blender/GUIDE.md` (the darkness check).
3. Each spec and sheet: `docs/art/sheets/{carriage,mail-van,goods-van,goods-truck,guards-van}.md`. **The spec wins where the
   picture slips**; each lists its slips, and the ones easiest to miss are repeated below.
4. `docs/models/README.md` (the print rules) and the top of `tools/blender/print_solid.py`.
5. Working examples: `tools/blender/vehicles/train_kit.py` with `build_old_smoke.py` (wheels, chains, studs, `run`, `check`),
   `build_wagon.py` (boards, cloth, straps), and for the prints `tools/blender/railway/rail_print.py`.

## Fit first

Metres. The front faces Blender **-Y** (glTF +Z), the **front buffer faces at Y = 0**, the body running back to +Y; X = 0 is the
middle of the track and **Z = 0 the top of the rail**, as the engines are.

**"Right" is the vehicle's own right looking forward, Blender -X**, as in the engines' scripts. It is the side the town sees when a train stands at its platform,
nose out, so the mail van's open door and the guard's van's door go there. The sheets draw that side with the front to the **left**, which is how a
left side looks: build it turned over like a reflection, so that looking at the right side the front is to the right. Hold it in one constant, `RIGHT = -1`.

| | Goods truck | Goods van | Mail van | Guard's van | Carriage |
| --- | --- | --- | --- | --- | --- |
| Over the buffers | 5.9 | 5.9 | 5.9 | 5.4 | 8.0 |
| Beam to beam | 5.1 | 5.1 | 5.1 | 4.6 | 7.2 |
| Width of the body | 2.4 | 2.5 | 2.5 | 2.4 | 2.5 |
| Tops above the rail | sides 2.1, load 2.7 | roof 3.2, walkway 3.3 | roof 3.2, ventilators 3.5 | roof 2.9, lookout 3.4, stovepipe 3.7 | roof 3.4, ventilators 3.6 |
| Between the axles | 2.9 | 2.9 | 2.9 | 2.6 | 4.0 |
| Triangles, under | 6,000 empty, 1,500 a load | 7,000 | 7,000 | 8,000 | 9,000 |
| Id | `goods-truck` | `goods-van` | `mail-van` | `guards-van` | `carriage` |

Nothing, steps, eaves and door handles included, stands more than 1.4 m from the middle of the track, the widest engine's own reach: the station's platform edge is 1.6 m from it. Each is one `.glb` under **1 MB** with one 1024 px JPEG atlas. A MASK cutout only where nothing else will do; never a blended material.

**The lengths fit the platforms.** Checked against the game on 25 Dec 2026: with these lengths both of the Reach Flyer's carriages stand at
the platforms of the depot and the station, and its mail van and engine stand beyond, as every train does now. Its nose ends about 1.5 m past the signal, so the
wiring job moves the signal out. Do not shorten anything here to help.

Everything goes in `tools/blender/railway/`, beside the first railway batch: `cars_kit.py`, `build_<id>.py` (with `_` for `-`), `staged/<id>.glb`,
`print/` and `previews/`. **Not** in `docs/world/models/`: a file nothing names there fails `build-animals --check`, and the site stops deploying.

## The shared kit, once

`cars_kit.py` draws everything the five have in common, from one set of numbers, so that any two couple.

- **Wheels**: two pairs, spoked iron, 0.8 m across, treads 1.435 m apart (as the engines', `GAUGE_X` 0.75). Each **pair with its axle is one piece**,
  `wheel_F` and `wheel_B`, origin on the axle's middle at Z = 0.4, custom property `r` = 0.4. It turns about X, so nothing on it may be off centre but the spokes.
- **Springs and axle boxes** outside the wheels, in `body`. Nothing in `body` touches a wheel as it turns.
- **Buffers**: iron, 1.7 m apart, centres at Z = 1.0, heads 0.34 across; every one the same at both ends. That height sits between the Reach Flyer's (0.98)
  and the Steppe Hauler's (1.05). Old Smoke's timber blocks are lower (0.8) and closer together, which suits it: look at the join in the picture, and change no engine.
- **Coupling**: a hook in the middle of each beam and a short chain hanging from it, at both ends, reaching no further than the buffer faces.
- **Empties** on each: `hitch_front` (0, 0, 1.0) and `hitch_back` (0, length, 1.0).

## The pieces

Every model has `body`, `wheel_F`, `wheel_B` and the two hitches. Lit windows and lamps are their own pieces, because the game brightens or hides a whole piece.
Glass is opaque paint with a bright spot.

**Goods truck.** Adds `load_stone`, `load_logs`, `load_coal`, `load_crates`, and an empty `light` at the lantern.
- Five thick boards a side between riveted uprights and corner plates, two diagonal braces, a chain with a ring at each corner. A brake lever along the right side.
- The middle third of each side is the door, shut: strap hinges **along its foot**, a pin at each top corner. (The sheet hinges it at the side.)
- Front: plain boards and two uprights. Back: the same, with an iron lantern on a bracket.
- **The inside is real**: a board floor and board inner faces, seen when it is empty.
- **The loads change, so each is a separate piece.** All four share one origin, the middle of the board floor, and stand inside the sides with 3 cm to spare. The game shows
  one or none. The sheet mixes stone and logs: they are two loads.
  1. `load_stone`: cut blocks and rough ore in a heap, pale stone.
  2. `load_logs`: logs lying lengthways in a stack with cut ends showing, two ropes over them.
  3. `load_coal`: a black heap, a few big lumps on top, a faint shine.
  4. `load_crates`: plank crates, two barrels and three or four sacks, packed close, the tallest at 2.7 m.

**Goods van.** Adds the empty `light` at the lantern.
- Horizontal brown boards in a riveted iron frame: corner plates, two uprights and two diagonal braces a side; one sliding plank door in the middle on a top rail, hasp and chain, **shut**, both sides. A brake lever along the right.
- Dark tarred cloth roof with **one flat plank walkway along the ridge**, on short blocks, stopping short of both ends. (The end views bend it over the roof: wrong.)
- Front: iron ladder and one small grilled vent. Back: a brake wheel on an iron post, and an iron lantern. The buffers are iron, not brass.

**Mail van.** Adds the empty `light` at the lantern.
- Upright boards in the carriage's own red, golden corner posts, a thin brass line at the foot, red end beams, two brass ventilators on a dark grey curved roof.
- Right side: **one** sliding door on a top rail, slid open to the rear; inside, cream mail sacks and two brown trunks against a dark back, so no empty floor shows. A long step under it, a small barred window, a brass letter slot, a brass lantern.
- Left side: the same door **shut**, the same window, slot, lantern and step.
- Front: an iron ladder and a small round window in a red ring. Back: a ladder only, no window and no lantern.

**Guard's van.** Adds `glass` (every window pane), `tail_lamps` (the two red lamps), and the empties `smoke` (the stovepipe's mouth) and `light` (the porch lantern).
- Faded slate-blue upright boards between rusty brown iron-strapped posts. Right side: two square four-paned windows with a plank door between them and two steps. Left side: the two windows, **no door**.
- A lookout box on the roof with windows all round and its own curved roof, the capped stovepipe beside it.
- Back porch under the main roof: a plank door, a bench with a coil of rope, a bucket, the brake wheel on its post, an ordinary **warm** lantern (the sheet's is red: wrong). An iron
  railing runs right across the back and along the sides, with a gap each side where the two steps go down.
- Front: plain boards with one lit window and **no lamps**. The two red lamps are on the **back** beam only.

**Carriage.** Adds `glass` (every pane, curtains and all), `tail_lamps`, and the empties `light_front` and `light_back` at the porch lamps.
- Deep red upright boards below, golden varnished boards above, a thin brass line between. Seven tall round-topped windows a side, each in its own frame, cream curtains tied back.
- An open porch at each end: iron posts, railings, a gate in the middle, **two** steps down each side, a glazed door into the saloon, a brass lamp hung over it.
- Dark grey curved roof reaching over both porches, its raised middle with louvred openings along it and five brass ventilators. A truss rod under the frame; red end beams.
- `tail_lamps`: two brass lamps with red glass standing on the **back** beam, their own piece because the game hides them on a carriage that is not last.

Print each piece's name, origin, size and triangles, and the file's size, at the end of every script.

## Colours

Palettes are made: `docs/art/palettes/<id>.json`. `timber`, `iron`, `stone`, `endgrain` and `canvas` are painted swatches; use `canvas` for sacks, curtains and the tarred roof, tinted. No new swatch. Three to set by hand:

- **The guard's van's blue** reads as grey off the warm paper. Use `#74818f`, dark `#55606b`, light `#93a0ac`, faded unevenly, browner near the foot.
- **Red**: one red for the carriage and the mail van, the mail van's (`#a24f43`), taken a little deeper so it does not come out pink. Check it beside the Reach Flyer.
- **Brass** samples too dark on lines this thin: use the Reach Flyer's own brass on the carriage and the mail van. **Coal** is `#24211f`, light `#4b4742`. Red glass is `#a01c14` with a bright spot, warm glass the guard's van's `glow` light.

## The prints

No engine has a print yet, so these are the first rolling stock. The rules are the buildings' (`components.json buildingModel.print`): base 3 mm, foot 0.6 mm, chamfer
0.35 mm, nothing under 0.6 mm, nothing leaning past 45 degrees over nothing, no supports, one watertight solid a file, a plain rectangular base.

**Scale 4.175 mm to the metre**, twice the town's, the same as the printed signal and buffer stop, so a train stands on the shelf with them. At the town's own scale a carriage would be 5 mm wide.

| Files in `print/` | Size, about |
| --- | --- |
| `carriage.stl` | 33 x 10 x 15 mm and the base |
| `mail-van.stl`, `goods-van.stl`, `goods-truck.stl` | 25 x 10 x 14 mm (the truck 9 high) |
| `guards-van.stl` | 23 x 10 x 15 mm |
| `goods-truck-load-stone.stl`, `-logs`, `-coal`, `-crates` | drop into the truck |

- Each stands upright on a base with the two rails and the sleepers raised on it. The bases end exactly at the buffer faces, so prints set end to end make a train.
- Under the frame, one solid block between the wheels down to the base; the wheels and springs are raised on its sides. The frame, the eaves, the buffers and the steps are wedged back at 45 degrees underneath.
- The porches are filled solid behind their posts and railings, with a shallow pointed-arch recess where the opening is. Railings and window frames stand at least 0.6 mm proud, or are cut 0.4 mm in.
- Leave off chains, hooks, lanterns, tail lamps, ladders' rungs thinner than the limit, brake levers and the sacks. The stovepipe is a post at least 1.6 mm thick.
- The truck prints **open**, its walls at least 1.2 mm thick, its floor flat. Each load is a flat-bottomed block with the load modelled on top, 0.25 mm smaller all round than the hole, and must lift out.
- The name cut underneath if 2.4 mm letters fit; if not, leave it off and say so.

Use `rail_print.py`'s way (solids from the script's own numbers) or `print_solid.py --scenery`, whichever gives the cleaner print. Run `check_solid` on **all nine**, save each `PRINT_REPORT`
as `<file>.report.json`, and each must read `"ok": true`. Check each load against its truck in one picture.

## The pictures

In `previews/`, looked at before they are pushed, and matched against the sheet for colour: painted swatches tend to come out pale.

- One contact sheet a kind, `<id>-contact-sheet.png`: front, both sides, back, two corners and the approved look sheet beside them, with a 1.75 m person for size
  (`assets/models/quaternius-universal-people/peasant-man.glb`). The truck's also shows it empty and with each of its four loads. The guard's van and the carriage also show their windows and lamps lit.
- **Each engine with its whole train**, on track, buffers touching: `train-reach-flyer.jpg` (mail van, carriage, carriage; tail lamps on the last only), `train-steppe-hauler.jpg` (goods van, truck
  with logs, guard's van), `train-old-smoke.jpg` (truck with coal, goods van, guard's van). The engines are `docs/world/models/vehicles/<id>.glb`: read them, change nothing. One long side view and one front corner view each.
- A close-up of one join behind each engine, where the heights differ.
- One print sheet a kind, `<id>-print-sheet.jpg`: the game model, the STL from the front, behind and below, a close-up of the thinnest part, the size in millimetres and the check's numbers.

## Stop here

Push straight to `main`, no pull request (`git pull --rebase origin main` first): scripts, models, STLs, reports, pictures and the batch log's row "B - models" reading *Waiting*.
Run `node tools/validate-data.mjs`, `node tools/validate-art.mjs` and `node tools/build-animals.mjs --check` before the push. If the job has to stop part way, push the kinds that are finished and say which are left.

Do **not** touch `data/components.json`, `docs/js/`, `docs/world/models/` or `docs/models/`. End the report with the commit, the paths of the pictures, triangles, file sizes, print sizes
and checks, and one question: are the five models and their prints approved?

On the roadmap this is alongside the eight steps and moves none of them (`ROADMAP.md`, the paragraph on trade by boat and train).

## After the designer's yes (another job, not this one)

- `docs/js/vehicleform.js` `train()` wears the five in place of the plain boxes, a different three behind each engine (the table in the batch log), spaced by their own lengths with the buffers touching.
- `load_*` follows what the trader has aboard; `tail_lamps` show on the last vehicle only; `glass` and the lamps light after dark; the guard's van smokes.
- The signal moves out about 3 m (`components.json world.station.props.models.railway-signal.z`, -40 to about -43), and `tools/station-proof.mjs` photographs the longest train at both ends.
- `tools/check-vehicles.mjs` learns their pieces, wheel sizes and lengths. The STLs move to the site's models page.
