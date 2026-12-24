# Blender brief: railway 1. Passenger station, railway signal, buffer stop, and their prints

Batch log `docs/art/batches/railway-1.md`. The designer approved all three look sheets on 25 Dec 2026
(*Approve all three*), models **and** STLs. This job makes both and then **stops**: nothing goes into the
game until the designer has seen the pictures (*Stop here*, at the end). Wagons and boats are not in it.

All three are scenery: no rule, no card, no tile, no room to walk into. `node tools/art-pipeline.mjs`
does not know them, so work from this page. One at a time, in this order: buffer stop (the
smallest, and it proves the folder and the print check), railway signal, station.

## Read first

1. `CLAUDE.md`, "A building is a solid, and it prints with no supports".
2. `tools/blender/GUIDE.md` (*Keep to the plot*, atlas, the darkness check) and
   `tools/blender/vehicles/README.md` (named pieces, origins, empties).
3. Each spec and sheet: `docs/art/sheets/{station,railway-signal,buffer-stop}.md`. **The spec wins where
   the picture slips**; each lists its slips.
4. `docs/models/README.md` (the print rules) and the top of `tools/blender/print_solid.py`.
5. Working examples: `tools/blender/build_rail_depot.py` with `brick_kit.py` (the station's brick, slate,
   arched windows, platform and canopy), `tools/blender/vehicles/build_wagon.py` (named pieces).

Palettes are made: `docs/art/palettes/{station,railway-signal,buffer-stop}.json`. Brick courses and slate
come from the depot's kit in the palette's colours; `timber` and `iron` are painted swatches; red and white paint are
tints of `timber`. No new swatch. The signal's glasses are too small to sample well: use `#a01c14` for the
red and `#1c6a2c` for the green, with a small bright spot on each.

## Fit first

Metres, standing on Z = 0, **front towards Blender -Y** (glTF +Z). "Left" and "right" are the viewer's, looking at the front.

| | Buffer stop | Railway signal | Station |
| --- | --- | --- | --- |
| Origin | the middle of the track, under the beam | the middle of the post's foot, on the ground | the middle of the hall, on the ground |
| The front is | the buffers, towards the train coming in | the red face of the arm | the gable with the clock, towards the town |
| Size | 2.6 wide; post tops 1.4 over the rail head; frame and braces 1.8 deep | post 5.5 high, 0.25 square at the foot, tapering | hall 3.6 wide x 8 deep, 2.8 to the eaves; platform 8 x 1.6 x 0.6 |
| Must stay inside | 3.2 wide, 4 deep (with its 2 m of rail in front) | 1.4 m each way of the post, but for the arm | hall and platform 5.4 wide |
| Script | `build_buffer_stop.py` | `build_railway_signal.py` | `build_station.py` |
| Model | `staged/buffer-stop.glb` | `staged/railway-signal.glb` | `staged/station.glb` |
| Budget | under 2,500 triangles, 512 px atlas, 300 KB | under 3,000 triangles, 512 px atlas, 300 KB | under 8,000 triangles, 1024 px atlas, 1 MB |

Everything goes in a new folder, `tools/blender/railway/`: the scripts, `staged/` (models), `print/` (STLs and
reports) and `previews/`. **Not** in `docs/world/models/`: a file nothing names there fails
`build-animals --check`, and the site stops deploying.

## The pieces

**Buffer stop.** One mesh, `body`, and an empty `light` in the lantern.
- Its rails must meet the game's own track without a step (`track` in `docs/js/vehicleform.js`, `vehicleModel.train`):
  rail centres 1.435 m apart, rails 0.07 x 0.07, sleepers 2.4 x 0.24 x 0.12 with their tops at Z = 0.21,
  sleepers 0.7 m apart, so the **rail head is at Z = 0.28**. The beam's middle is 1 m over that, at Z = 1.28.
- The rails run 2 m out in front of the posts, straight and level, on three sleepers. A post stands on each rail.
- Beam red with a white stripe at each end; two round iron buffers 1.7 m apart on short stems; a sloping
  brace behind each post with iron straps and bolts; a low heap of gravel behind.
- A **square** iron lantern with red glass on the middle of the beam, not the storm lantern in the picture.

**Railway signal.** Two meshes, `body` and `arm`, and an empty `light` at the lamp.
- `arm` is the board, its fishtail end, and the red and green glasses on its root, with its **origin on
  the pivot**. Exported level (stop). Turned 45 degrees about the pivot, along the front's own axis, it drops (go) and must touch
  nothing: preview both.
- Red with a white band on the front, white with a black band on the back. It reaches out to the left, seen from the front.
- The lamp is still, on the post behind the glasses. Level, the red glass is in front of it; dropped, the green one is.
- One ladder, straight up the **back** of the post, with one foot plate at the **top**. Turned iron finial. One
  lever on the brick base and a wire up to the arm, both in `body`.

**Station.** One mesh, and the empties `smoke_point` (the chimney's mouth), `light_front` and `light_back`
(the two lanterns), and `name` (the middle of the name board's face, for the game to write on).
- **The platform goes on the LEFT, seen from the front, the other way round from the sheet.** The station stands
  between the road and the line with its clock towards the town, and there the train is on its left. Everything else
  is as drawn, turned over like a reflection. Hold the side in one constant, `PLATFORM_SIDE = -1` (Blender -X); `+1` gives the sheet's.
- Platform under a slate lean-to canopy on four timber posts with curved brackets and iron collars; one plank door in the
  middle of that wall, a round-arched window either side; a bench, two trunks, a lantern at **each end** of the canopy.
- The other long wall, not on the sheet: three round-arched windows, evenly spaced, no door.
- Front gable: one round-arched opening with a pair of plank doors, the clock high above, a **blank** plank name board between them.
- Back gable: one round-arched window, the chimney above it. Bare timber bargeboards, red ridge tiles, slate at about 38 degrees.
- Ground patch no more than 0.8 m past the walls and the platform. Any floor meant to show stands at 5 cm or higher.

Never a blended material: a glass is opaque paint with a bright spot. Print each piece's name, origin, size, triangles and file size.

## The prints

One STL set per thing, made **from its Blender model or from the same numbers in its script**, printing with no supports.
The print rules are the buildings' (`components.json buildingModel.print`): base 3 mm, foot 0.6 mm, chamfer 0.35 mm, nothing under
0.6 mm, nothing leaning past 45 degrees over nothing, one watertight solid a file. The base is a plain rectangle here, not a hexagon.

| | Scale | Files in `print/` | How |
| --- | --- | --- | --- |
| Station | the town's own, 2.0875 mm to the metre, so it stands beside the printed depot | `station.stl` | `print_solid.py`, as below |
| Buffer stop | **twice** that, 4.175 mm to the metre | `buffer-stop.stl` | a few plain solids from the script's own numbers (`--print`) |
| Railway signal | **twice** that | `railway-signal.stl`, `railway-signal-base.stl` | the same (`--print`) |

The two small ones are doubled because at the town's scale the signal's post is half a millimetre thick, thinner than the printer makes.

- **Station.** `print_solid.py` only knows buildings with a tile. Give it one new option, `--scenery SPEC.json`, which takes the
  model's path, the scale, the base and the area the model may stand on from a file instead of asking
  `build-models.mjs`, and changes nothing without it: run one finished building (the hut) before and after with `--out` and
  `--report` in a temporary folder, and show that the two reports agree. Never overwrite `docs/models/buildings/blender/`.
  Fill the space under the canopy solid, with shallow pointed-arch recesses between the posts (45 degrees at the top). Leave off
  the lanterns, bench and trunks; the clock is a raised disc, the name board a raised plate. "STATION" cut into the underside, letters 2.4 mm or taller.
- **Buffer stop.** Stands upright. Close the space under the beam between the posts with a wall that has one pointed-arch recess, wedge the
  buffers' undersides back to the beam at 45 degrees, make the braces solid down to the base, raise the rails and sleepers on
  the base. No lantern. Its name cut underneath if 2.4 mm letters fit; if not, leave it off and say so.
- **Signal.** Two parts. The post prints **lying on its back**, flat on the bed, with the arm level (stop) and the lamp as a plain lump beside it, all
  at least 1.6 mm thick and flat behind; leave off the ladder, wire and lever; the finial becomes a flat-backed point; a square peg 3 mm long at the foot.
  The base prints upright: a plate about 10 mm square with the brick block on it, widened to leave 1.2 mm of wall round a square hole 0.2 mm wider all round than the peg.

Run `check_solid` from `print_solid.py` on every file (give the two small ones a spec with their own scale and base; the lying post has no base, so say what the
check cannot see and check its flat back yourself). Save each `PRINT_REPORT` beside its STL as `<id>.report.json`, and it must read `"ok": true`.

## The pictures

In `previews/`, looked at before they are pushed, and matched against the sheet for colour: painted swatches tend to come out pale.

- One contact sheet a thing, `<id>-contact-sheet.png`: front, both sides, back, two corners, and the approved look sheet beside them. A
  1.75 m person (`assets/models/quaternius-universal-people/peasant-man.glb`) stands beside each for size. The signal
  also shows the arm dropped; the buffer stop also shows its rails joined to a length of the game's track.
- One print sheet a thing, `<id>-print-sheet.jpg`: the game model, the STL from the front and from behind, a close-up of the thinnest part, and
  the size in millimetres with the check's numbers. There is no old STL to compare with. `print_sheet.py` is the pattern.

## Stop here

Push straight to `main`, no pull request (`git pull --rebase origin main` first): scripts, models, STLs, reports, pictures and the batch log's
row "B - models" reading *Waiting*. Run `node tools/validate-data.mjs` and `node tools/build-animals.mjs --check` before the push.

Do **not** touch `data/components.json`, `docs/js/world.js`, `docs/world/models/` or `docs/models/`. End the report with the commit, the paths of
the pictures, triangles, file sizes, print sizes and checks, and one question: are the three models and their prints approved?

On the roadmap this is alongside the eight steps and moves none of them (`ROADMAP.md`, the paragraph on trade by boat and train).

## After the designer's yes (another job, not this one)

The game stands them: the station between the road and the line, a little further out than the depot, clock to the town; the signal
where the line leaves the town, its arm dropping for a train; the buffer stop where the rails end (`components.json world.station.endZ`), its front to the train.
The STLs move to the site's models page.
