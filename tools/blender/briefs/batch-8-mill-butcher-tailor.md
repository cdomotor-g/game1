# Blender brief: batch 8 — the mill, the butcher and the tailor

For a fresh Claude Code session on SilverDell with Blender, in the game1 repository
(`cdomotor-g/game1`). Written 18 Dec 2026. Same rules as batches 1 to 7 (farm, well, market;
town hall, bakery, granary; inn, smithy, trading house; brick house, warehouse, guildhall;
carpenter, shrine, weaver; manor, watchtower, barracks; infirmary, brewery, dairy). Push straight
to `main`, no pull request.

## Read first

1. `CLAUDE.md` in the repository root, the parts on buildings ("A building is a solid…").
2. `tools/blender/GUIDE.md`, all of it: door on a gable end, one mesh, two materials at most, one
   1024 px atlas, under 1 MB, `smoke_point` on a chimney, previews, *Keep to the plot*.
3. `docs/art/LOOK.md`, *The look sheet is the master*.
4. The three sheets and their specs, all approved by the designer on 18 Dec 2026 as drawn (the
   spec wins where the picture slips):
   - `docs/art/sheets/mill.png` and `mill.md` (front, right side, back; the side view is
     mirrored so it agrees with the other two — the wheel is on the **right** wall)
   - `docs/art/sheets/butcher.png` and `butcher.md` (front, right side, back)
   - `docs/art/sheets/tailor.png` and `tailor.md` (front, right side, back)
5. The three cards drawn from them the same day, all from the front-left:
   `docs/art/renders/tile-mill.png`, `tile-butcher.png`, `tile-tailor.png`.
6. The earlier scripts as worked examples: `tools/blender/common.py`, `build_smithy.py` (rubble
   stone), `build_brick_house.py` (brick, two storeys), `build_bakery.py` (a gable door and yard
   gear), `build_guildhall.py` (small-paned windows), `build_farm.py` (`front: "gable"`) and the
   batch 6 and 7 scripts for slate (`build_barracks.py`, `build_dairy.py`, once they are on `main`).

## The rules

- **The spec wins.** Each sheet's `.md` has a spec table, a list of slips in the picture, and how
  the built model differs. Where the picture and the spec disagree, follow the spec. Match every
  side of the sheet otherwise.
- **One building at a time.** Build, export and preview one before you start the next.
- **All three doors are centred on the front gable end**, the ridge running front to back. Give
  each hall `front: "gable"` in its built model, as batch 1 did for the farm.
- **Fit the built model.** Read each building's `model` in `data/buildings.json` first. The game
  keeps the built model's tile, room and door and fits the Blender model to them
  (`docs/js/world.js` `sculptOf`). All three built models differ from their sheets (see below):
  change the built model to match the sheet, as batches 1 to 7 did, then build the Blender model
  to exactly that size. `node tools/build-models.mjs` must still pass (the STL stays on its tile
  and prints with no supports).
- **Tiles**: the mill is a **pair of 2 cells**; the butcher and the tailor are **1 cell** each.
  Keep everything inside the tile, the wheel, the channel, the trough and the hide frame included.
  `node tools/tile-envelope.mjs <id>` prints the shape.
- **One 1024 px atlas per model**, JPEG quality 74. Whole file under 1 MB. Two materials at most.
  No blended (`BLEND`) material. None of the three has thatch, so no straw cutout. Window glass is
  dark glass in the atlas; the butcher's window has no glass, only an open shutter.
- **Colours and textures from the repo, nothing downloaded.**
  - Palettes, measured on 18 Dec 2026 with `tools/blender/sheet_palette.py` from boxes added to
    `docs/art/palettes/regions.json`: `docs/art/palettes/mill.json` (stone, tile, timber, water,
    ground), `butcher.json` (plaster, slate, ridge, stone, timber, ground), `tailor.json` (brick,
    plaster, timber, tile, cloth, ground). Use the `linear` values in Blender. Look at the swatch
    strip `<building>.png` beside each one. All three sheets are 1552 × 656. If a colour looks
    wrong against the sheet, move its box in `regions.json` and run the script again; never edit
    the JSON by hand.
  - Painted swatches in `docs/art/swatches/` (stone, timber, tile, plaster), tinted to the palette
    base as GUIDE.md says.
  - **Brick** for the tailor's ground floor and chimney: made in the script with numpy, as
    `build_brick_house.py` does.
  - **No slate swatch.** The butcher's roof is slate: make it in the script as rows of small,
    slightly uneven rectangular slates, coloured from `butcher.json` `slate` (reuse the batch 6 or
    7 slate code if it is on `main`). The ridge is capped with red clay ridge tiles from
    `butcher.json` `ridge`.
  - **Water** for the mill's channel: a flat dark wash from `mill.json` `water`, a little lighter
    where the wheel churns it.
- **Weathering you can see at game distance**: damp at the foot of every wall, moss on the north
  roof slope, flour dust pale round the mill's door and loading door, wet dark stone along the
  channel's inner edge, soot under the butcher's and the tailor's chimney caps, the butcher's step
  and block stained darker.
- **Keep low parts low.** The sacks, the spare millstone, the chopping block, the salting trough
  and the step never rise past the ground-floor window sills. The mill wheel is the exception: it
  stands as tall as the eaves, as the spec says.
- **Keep to the plot.** The ground patch goes no more than 0.8 m past the walls, and props stay
  inside the plot (GUIDE.md, *Keep to the plot*). A floor that must stay (the channel's coping, a
  flagged step) is laid 5 cm or more above the ground, or the game trims it away.
- **Stop for approval before wiring in.** When all three are previewed, push the scripts, the
  `.glb` files and the previews, and stop. Do not add a `hero` or touch `components.json` yet.
- **Never** download a model, texture or font, never bake a texture by hand, and never commit
  anything outside the files named here.

## The three buildings

### 1. Mill — model id `mill-stone`, script `tools/blender/build_mill.py`

Tile: a pair of 2 cells. Built model now: a two-storey stone hall 4.33 × 3.47 m at
[-2.25, -0.45] with a tile roof and its door (`doorAt` -1.32) on a long side, a disc for a wheel
(r 2.2 m, 0.8 m thick) at [0.3, 0], and a water slab 4.4 × 4 m at [4.8, 0].

From the spec: a **two-storey water mill with thick grey stone walls**, the ridge running front
to back, under **muted red clay tile at about 38 degrees** with deep eaves. **No chimney.** On the
front gable a **wide plank door, centred, on a stone step**; above it a **small loading door** in
the upper storey and a **timber hoist beam under the gable peak** with a rope and hook, reaching
well out past the gable (the side view wins over the front view here). **Two grain sacks** by the
door and a **spare millstone leaning flat against the wall** to the left. Right side: a **wooden
water wheel as tall as the eaves**, spoked and paddled, on a stout axle at the middle of the wall,
its lower third in a **narrow stone-lined channel** running the full length of the wall and
**stopping at the corners**; small square windows on both storeys either side of the wheel (as
drawn). Back gable: plain stone, **one small window high in the gable**.

Slips in the sheet: the side view was drawn mirrored (fixed in the committed sheet); the channel
runs a little past the back corner round a pier (stop it at the corners); the front view's hoist
beam is short (make it reach out as the side view does). The card draws the hoist beam coming out
from the left of the gable rather than under the peak: follow the spec, under the peak.

Built-model change: `front: "gable"` with the door centred on the front gable. **Drop the water
slab**; make the wheel a spoked and paddled wheel against the right wall (not a plain disc) and
add the stone channel the length of that wall, the loading door, the hoist beam, the sacks and the
spare millstone. No chimney. Keep it all inside the pair.

Previews: `mill-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`, `-wheel-and-channel`,
`-hoist-and-loading-door`.

### 2. Butcher — model id `butcher-plaster`, script `tools/blender/build_butcher.py`

Tile: a single hex. Built model now: a one-storey plaster hall 5.4 × 4.4 m at [0, -0.4] under
slate, and a timber box 2.4 × 0.9 × 0.8 m at [0, 3.0].

From the spec: a **small one-storey shop, whitewashed plaster walls in a dark timber frame**, the
ridge running front to back, under **cool grey slate at about 38 degrees** with a red clay ridge
cap. **One squat stone stack up the middle of the back gable, just above the ridge**, with a clay
pot and a little smoke (`smoke_point` on it); its top shows over the ridge in every view. On the
front gable a **plank door, centred, standing open** on a flagstone step, a few flagstones leading
off it; over the door a **short slate pentice roof on two brackets**; a **timber rail with three
iron hooks** each side under it, a ham on one and sausages on another; a **round chopping block on
short legs with a cleaver** to the left; a **long low timber salting trough heaped with salt** to
the right. Right side: **one wide window with a timber shutter propped open, no glass**, and a
**timber frame near the back corner with a hide stretched to dry**. Back gable: the stack, and
**one small shuttered vent** beside it.

Slips in the sheet: the side view puts the chimney on the ridge just back of the middle (keep it
on the back gable, as the front and back views and the redrawn card have it).

Built-model change: `front: "gable"` with the door centred on the front gable. Add the chimney box
on the back gable peak, turn the timber box into the salting trough by the door, and add the
pentice (roof at most 45 degrees), the hook rails, the block, the shuttered window and the hide
frame, all inside the hex.

Previews: `butcher-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`, `-doorway`,
`-hide-frame`.

### 3. Tailor — model id `tailor-brick`, script `tools/blender/build_tailor.py`

Tile: a single hex. Built model now: a two-storey plaster hall 5.6 × 4.6 m at [0, 0] under tile,
with 2 windows.

From the spec: a **tall, narrow two-storey shop**: **red brick ground floor**, **pale plaster
upper storey in a dark timber frame, jettied out a little on every side**, the ridge running front
to back, under **muted red clay tile at about 40 degrees**. **One slim brick stack up the middle
of the back gable, above the ridge**, with a pot and a little smoke (`smoke_point` on it); its top
shows over the ridge in every view. On the front gable a **plank door, centred, with a small
glazed top panel, on a stone step**; a **blank wooden sign board on an iron bracket** beside the
door (no lettering); a **wide many-paned window across most of the upper storey**, a bolt of cloth
and a dressmaker's form just inside. Right side: a **long low ground-floor window** showing a
**cutting table with cloth laid out and shears**, and **two small upper windows**. Back gable: the
stack, one small ground-floor window beside it, and the extra small upper window the sheet draws.
A thin **downpipe** down the back right corner (as drawn).

Slips in the sheet: the front view puts the chimney on the left roof slope (keep it up the middle
of the back gable, as the side and back views have it); the card draws the door a little left of
centre (centre it, as the spec says).

Built-model change: `front: "gable"` with the door centred on the front gable; make the ground
floor brick and the upper storey timber-framed and jettied (the jetty a small overhang, at most
45 degrees underneath so it prints with no supports), add the back-gable chimney, the sign bracket,
the big upper window and the long cutting-table window, inside the hex.

Previews: `tailor-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`, `-shop-window`,
`-jetty`.

## What to report, then stop

For each model: the triangle count, the `.glb` size, the atlas size, the built-model change you
made in `data/buildings.json`, and the preview pictures (attach them, a contact sheet per model is
good, and copy them to the project folder so the designer does not have to go looking). Say
anything in the spec you could not do, and any colour you judged by eye because a measuring script
failed. Then stop and wait for the designer's approval.

## After approval: wire in

1. `docs/world/models/buildings/<model id>.glb` is already there.
2. Add each to `data/components.json` `buildingModel.heroes.models`: `ownLook: true`, `script`,
   `walls` ([gable width, length] in metres, exactly the hall's) and `doorAt` (the door on the
   front gable).
3. Name it on the building in `data/buildings.json`: `"hero": "<model id>"`.
4. Run `node tools/validate-data.mjs`, `node tools/build-models.mjs`, `node tools/build-data.mjs`,
   and `node tools/sculpt-proof.mjs <building id>` where Chromium is installed. Look at the
   pictures before you push.
5. Push to `main` and report what changed, with the run summary.
