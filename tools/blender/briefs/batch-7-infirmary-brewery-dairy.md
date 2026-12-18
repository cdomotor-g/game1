# Blender brief: batch 7 — the infirmary, the brewery and the dairy

For a fresh Claude Code session on SilverDell with Blender, in the game1 repository
(`cdomotor-g/game1`). Written 18 Dec 2026. Same rules as batches 1 to 6 (farm, well, market;
town hall, bakery, granary; inn, smithy, trading house; brick house, warehouse, guildhall;
carpenter, shrine, weaver; manor, watchtower, barracks). Push straight to `main`, no pull request.

The infirmary finishes the **seat** set (`data/ports.json` `start.buildingsByRank.seat`); the
brewery and the dairy are the first of the food trades.

## Read first

1. `CLAUDE.md` in the repository root, the parts on buildings ("A building is a solid…").
2. `tools/blender/GUIDE.md`, all of it: door on a gable end, one mesh, two materials at most, one
   1024 px atlas, under 1 MB, `smoke_point` on a chimney, previews.
3. `docs/art/LOOK.md`, *The look sheet is the master*.
4. The three sheets and their specs, all approved by the designer on 18 Dec 2026 as drawn (the
   spec wins where the picture slips):
   - `docs/art/sheets/infirmary.png` and `infirmary.md` (front, right side, back)
   - `docs/art/sheets/brewery.png` and `brewery.md` (front, right side, back)
   - `docs/art/sheets/dairy.png` and `dairy.md` (front, right side, back)
5. The three cards drawn from them the same day, all from the front-left:
   `docs/art/renders/tile-infirmary.png`, `tile-brewery.png`, `tile-dairy.png`.
6. The earlier scripts as worked examples: `tools/blender/common.py`, `build_smithy.py` (rubble
   stone), `build_brick_house.py` (brick, two storeys), `build_bakery.py` (a gable door and yard
   gear), `build_guildhall.py` (small-paned windows) and `build_farm.py` (`front: "gable"`).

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
  change the built model to match the sheet, as batches 1 to 6 did, then build the Blender model
  to exactly that size. `node tools/build-models.mjs` must still pass (the STL stays on its tile
  and prints with no supports).
- **Tiles**: the infirmary and the brewery are each a **pair of 2 cells**, the dairy **1 cell**.
  Keep everything inside the tile, the herb garden, the barrels, the ramp and the well cover
  included. `node tools/tile-envelope.mjs <id>` prints the shape.
- **One 1024 px atlas per model**, JPEG quality 74. Whole file under 1 MB. Two materials at most.
  No blended (`BLEND`) material. None of the three has thatch, so no straw cutout. Window glass is
  dark glass in the atlas; the dairy's window is barred, not glazed.
- **Colours and textures from the repo, nothing downloaded.**
  - Palettes, measured on 18 Dec 2026 with `tools/blender/sheet_palette.py` from boxes added to
    `docs/art/palettes/regions.json`: `docs/art/palettes/infirmary.json` (stone, shingle, timber,
    herb, ground), `brewery.json` (brick, tile, cupola, timber, copper, stone, ground),
    `dairy.json` (stone, slate, timber, cheese, ground). Use the `linear` values in Blender. Look
    at the swatch strip `<building>.png` beside each one. All three sheets are 1552 × 656. If a
    colour looks wrong against the sheet, move its box in `regions.json` and run the script again;
    never edit the JSON by hand.
  - Painted swatches in `docs/art/swatches/` (stone, timber, tile, **shingle**), tinted to the
    palette base as GUIDE.md says. The infirmary roof uses `shingle.png`.
  - **Brick** for the brewery: made in the script with numpy, as `build_brick_house.py` does.
  - **No slate swatch.** The dairy roof is slate: make it in the script as rows of small,
    slightly uneven rectangular slates, coloured from `dairy.json` `slate`, the same way the
    barracks script makes its slate in batch 6 (reuse that code if batch 6 is already on `main`).
  - **Copper** for the brewery's mash tun: a plain warm metal made in the script from
    `brewery.json` `copper`, a little brighter on the rim.
- **Weathering you can see at game distance**: damp at the foot of every wall, moss on the north
  roof slope, soot under the infirmary's and the brewery's chimney caps, the brewery's cupola
  slats darker where the steam comes out, the dairy's flagged step worn pale, the herb path
  trodden down the middle.
- **Keep low parts low.** The herb beds, the water butt, the barrel rick, the ramp, the benches,
  the cheese press and the well cover never rise past the ground-floor window sills.
- **Keep to the plot.** The ground patch goes no more than 0.8 m past the walls, and props stay inside the plot (GUIDE.md, *Keep to the plot*). A floor that must stay (a yard, soil, a path) is laid 5 cm or more above the ground, or the game trims it away.
- **Stop for approval before wiring in.** When all three are previewed, push the scripts, the
  `.glb` files and the previews, and stop. Do not add a `hero` or touch `components.json` yet.
- **Never** download a model, texture or font, never bake a texture by hand, and never commit
  anything outside the files named here.

## The three buildings

### 1. Infirmary — model id `infirmary-stone`, script `tools/blender/build_infirmary.py`

Tile: a pair of 2 cells. Built model now: a stone hall 8.27 × 3.91 m at [-1.08, -0.18] with a
tile roof and one door (`doorAt` -2.42) on its long side, a two-storey pyramid-roofed tower at
[5.8, -0.2], and a tree.

From the spec: a **one-storey hall of grey rubble stone**, about twice as long as it is wide,
under a **steep roof of grey-brown wooden shingles**, the ridge running front to back. On the
front gable a **small gabled stone porch** stands out from the centre, a plank door inside it and
a plain bench along one inner wall; **one small window high in the gable** above the porch roof.
Right side: **three tall, narrow, small-paned windows set high in the wall**. Left side: the
same. Back gable: one small window, and **one stone stack with a clay pot on the peak**
(`smoke_point` on it). Beside the right side, a **physic garden**: four to six small board-edged
herb beds in two rows either side of a gravel path, each a different low green herb, a lidded
**water butt** at the back corner by the wall and a watering can on the path.

Slips in the sheet: the front view hides the chimney behind the ridge (it is there); the front
view shows no beds; the back view mirrors the beds and leaves out the water butt (follow the side
view); the sheet draws six beds, the spec allows four — six is fine if they fit the tile.

Built-model change: **drop the tower and the tree.** Turn the hall so its ridge runs front to
back with `front: "gable"` and the door centred on the front gable, shingles for the roof, the
porch (a small gabled box over the door, roof at most 45 degrees), the three high windows each
side, a chimney box on the back gable peak, and the garden beside the right side inside the pair.

Previews: `infirmary-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`, `-porch`,
`-herb-garden`.

### 2. Brewery — model id `brewery-brick`, script `tools/blender/build_brewery.py`

Tile: a pair of 2 cells. Built model now: a two-storey brick hall 6.27 × 3.92 m at
[-1.78, -0.16] with a tile roof and **two** doors, a brick round tower with a cone roof at
[4.4, -1.2], and three timber barrels.

From the spec: a **brewhouse of two low storeys in red brick** under a **rust-red clay pantile
roof**, the ridge running front to back. A **long louvred timber cupola** with its own little
tiled roof rides the length of the ridge (sit it straight on the ridge, not on a raised strip of
roof). On the front gable **wide double plank doors, centred, standing open**, the top of a
**copper mash tun** with a rail round it just inside on a flagged floor; one window in the gable
above the doors. Right side: **two windows on each floor**, upper over lower. Back gable: one
window on each floor. **One brick chimney stack at the back end of the ridge**, by the back gable
(`smoke_point` on it, and a little steam from the cupola if GUIDE.md allows a second point). At
the foot of the right wall a **stone ramp down to a cellar hatch**, two barrels on it, a **rick
of three barrels on their sides chocked with wedges**, a **corded hop sack** and a small heap of
**spent grain**.

Slips in the sheet: the chimney shows in the side view only (it is there in every view); the
cupola sits on a raised strip of roof (keep it on the ridge); the gable in the side view shows two
windows (one in the front gable); the front view has no ramp. The card draws the ramp rising to a
platform: follow the spec, a ramp going **down** to a hatch in the ground.

Built-model change: **drop the round tower** and keep **one** door, the double doors centred on
the front gable with `front: "gable"`. Add the cupola along the ridge (its roof at most
45 degrees), a chimney box at the back end of the ridge, the tun just inside the doorway, the
ramp and hatch, and the barrels as a rick beside the ramp. Keep it all inside the pair.

Previews: `brewery-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`, `-cupola`,
`-doorway-and-tun`, `-ramp-and-barrels`.

### 3. Dairy — model id `dairy-stone`, script `tools/blender/build_dairy.py`

Tile: a single hex. Built model now: a plaster and thatch hall 5.38 × 4.03 m at [0, -0.6]
(`doorAt` -1.23) and two timber tubs.

From the spec: a **small, low one-storey dairy with thick grey stone walls** under a **cool grey
slate roof with deep eaves** and timber bargeboards, the ridge running front to back. **No
chimney anywhere** (a dairy is kept cool). On the front gable a **plank door, centred, standing
open** on a stone-flagged step; nothing above it but the gable. To the left of the door a **cheese
press**: a squared timber frame with a round stone weight over a cheese in its hoop, a wooden
**churn** and a **pail** beside it. To the right, **two shallow metal setting pans on a low stone
bench**. Right side: **one small window high under the eave, barred with iron**, and **two rounds
of yellow cheese on a board on a low bench** against the wall. Back gable: a **barred vent** high
up. A **square stone well cover with a slab lid** in the grass near the back right corner.

Slips in the sheet: the setting pans are drawn outside rather than in the cool room (kept
outside, as drawn); a stray tub in the back view (leave it out); the front view has no well
(it is there, near the back right corner).

Built-model change: **stone walls and a slate roof, not plaster and thatch.** `front: "gable"`
with the door centred on the front gable, no chimney, deep eaves, and replace the two tubs with the
press, the churn, the pan bench, the cheese bench and the well cover, all inside the hex.

Previews: `dairy-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`, `-press-and-churn`,
`-well-cover`.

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
