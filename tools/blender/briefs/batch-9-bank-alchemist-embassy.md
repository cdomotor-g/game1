# Blender brief: batch 9 — the bank, the alchemist and the embassy

For a fresh Claude Code session on SilverDell with Blender, in the game1 repository
(`cdomotor-g/game1`). Written 20 Dec 2026. Same rules as batches 1 to 8. Push straight to `main`,
no pull request.

## Read first

1. `CLAUDE.md` in the repository root, the parts on buildings ("A building is a solid…").
2. `tools/blender/GUIDE.md`, all of it: door on a gable end, one mesh, two materials at most, one
   1024 px atlas, under 1 MB, `smoke_point` on a chimney, previews, *Keep to the plot*.
3. `docs/art/LOOK.md`, *The look sheet is the master*.
4. The three sheets and their specs, all approved by the designer on 18 Dec 2026 as drawn (the
   spec wins where the picture slips):
   - `docs/art/sheets/bank.png` and `bank.md` (front, right side, back)
   - `docs/art/sheets/alchemist.png` and `alchemist.md` (front, right side, back)
   - `docs/art/sheets/embassy.png` and `embassy.md` (front, right side, back)
5. The three cards, approved by the designer and landed on 20 Dec 2026:
   `docs/art/renders/tile-bank.png`, `tile-alchemist.png` and `tile-embassy.png`. They show
   each building from the front-left as it should look in the game. Where a card and its sheet
   disagree, the sheet wins.
6. The earlier scripts as worked examples: `tools/blender/common.py`, `build_smithy.py` (rubble
   stone), `build_guildhall.py` (small-paned windows), `build_barracks.py` and `build_dairy.py`
   (slate), `build_butcher.py` (a pentice and a back-gable stack), `build_tailor.py` (a jetty),
   `build_mill.py` (a second part on a pair tile).

## The rules

- **The spec wins.** Each sheet's `.md` has a spec table, a list of slips in the picture, and how
  the built model differs. Where the picture and the spec disagree, follow the spec. Match every
  side of the sheet otherwise.
- **One building at a time.** Build, export and preview one before you start the next.
- **All three doors are centred on the front gable end**, the ridge running front to back. Give
  each main hall `front: "gable"` in its built model.
- **Fit the built model.** Read each building's `model` in `data/buildings.json` first. The game
  keeps the built model's tile, room and door and fits the Blender model to them
  (`docs/js/world.js` `sculptOf`). All three built models differ from their sheets (see below):
  change the built model to match the sheet, then build the Blender model to exactly that size.
  `node tools/build-models.mjs` must still pass (the STL stays on its tile and prints with no
  supports).
- **Tiles**: the bank and the alchemist are a **pair of 2 cells**; the embassy is **1 cell**.
  Keep everything inside the tile. `node tools/tile-envelope.mjs <id>` prints the shape.
- **One 1024 px atlas per model**, JPEG quality 74. Whole file under 1 MB. Two materials at most.
  No blended (`BLEND`) material. None of the three has thatch. Window glass is dark glass in the
  atlas.
- **Colours and textures from the repo, nothing downloaded.**
  - Palettes, measured on 20 Dec 2026 with `tools/blender/sheet_palette.py` from boxes added to
    `docs/art/palettes/regions.json`: `docs/art/palettes/bank.json` (stone, rubble, tile, timber,
    iron, ground), `alchemist.json` (stone, slate, timber, clay, herb, ground), `embassy.json`
    (stone, tile, timber, pennant, ground). Use the `linear` values in Blender. Look at the swatch
    strip `<building>.png` beside each one. All three sheets are 1552 × 656. If a colour looks
    wrong against the sheet, move its box in `regions.json` and run the script again; never edit
    the JSON by hand.
  - **The embassy's pennant** measures a faded grey-blue (`#969ca6`) off the sheet. Lift its
    saturation a little towards a clear mid blue so it reads as a flag at game distance; say what
    you used.
  - Painted swatches in `docs/art/swatches/` (stone, timber, tile, plaster), tinted to the palette
    base as GUIDE.md says.
  - **Slate** for the alchemist's roof: rows of small, slightly uneven rectangular slates, as the
    batch 6 and 7 slate code makes them, coloured from `alchemist.json` `slate`.
  - **Ashlar** (the bank's and the embassy's dressed stone): the stone swatch laid in regular
    courses with thin pale joints, not rubble. The bank's strongroom and the alchemist's walls are
    rubble (`bank.json` `rubble`, `alchemist.json` `stone`).
- **Weathering you can see at game distance**: damp at the foot of every wall, moss on the north
  roof slope, soot under every chimney top (the alchemist's pots stained dark and a little green
  round their mouths), rust streaks under the bank's grilles, the embassy's steps worn pale in the
  middle.
- **Keep low parts low.** The coin chest, the scales table, the mortar, the crock, the plant bed,
  the table, the stools and the bay tub never rise past the ground-floor window sills. The
  embassy's pennant pole is the exception.
- **Keep to the plot.** The ground patch goes no more than 0.8 m past the walls, and props stay
  inside the plot (GUIDE.md, *Keep to the plot*). A floor that must stay (a step, a flagged
  threshold) is laid 5 cm or more above the ground, or the game trims it away.
- **Stop for approval before wiring in.** When all three are previewed, push the scripts, the
  `.glb` files and the previews, and stop. Do not add a `hero` or touch `components.json` yet.
- **Never** download a model, texture or font, never bake a texture by hand, and never commit
  anything outside the files named here.

## The three buildings

### 1. Bank — model id `bank-stone`, script `tools/blender/build_bank.py`

Tile: a pair of 2 cells. Built model now: a two-storey stone hall 7.2 × 3.8 m at [-0.9, -0.1]
under tile with one door, and a one-storey stone hall 3 × 3.2 m at [5.2, -0.1] under tile.

From the spec: a **two-storey bank of pale ashlar**, the ridge running front to back, under
**red clay tile at about 38 degrees**, with a **low rubble strongroom built on in line against its
back gable** under its own lower tile roof. A **stone chimney stack on the peak of the bank's back
gable** (`smoke_point` on it); its top shows over the ridge in every view. On the front gable a
**studded oak door, centred, under a stone head**, with an **iron grille folded back** beside it,
on stone steps; **barred windows** on both storeys, upper over lower; a **coin chest** left of the
steps and a **table with scales** right of them. The strongroom's own iron door is on **its back
gable**.

Slips in the sheet: the front shows one upper window (keep one, as drawn); the door head is a flat
lintel (keep it, as drawn); the scales are hidden in the side view (keep them right of the steps).

Built-model change: `front: "gable"` on the bank hall with the door centred on the front gable,
the strongroom hall set behind the bank in line with it (same ridge line, lower), and the coin
chest, the scales table and the stack added, all inside the pair.

Previews: `bank-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`, `-doorway`,
`-strongroom`.

### 2. Alchemist — model id `alchemist-stone`, script `tools/blender/build_alchemist.py`

Tile: a pair of 2 cells. Built model now: a two-storey stone hall 4.9 × 4.08 m at [-3.04, -0.38]
under a slate pyramid roof with its door off centre, a round stone tower (r 1.7 m, 8 m tall, a
slate cone) at [3.6, -0.6], and a box chimney.

From the spec: a **narrow, tall house of two storeys and an attic**, a touch crooked, in **grey
rubble stone with pale dressed corners**, the ridge running front to back, under **cool grey slate
at about 40 degrees**. A **stack of four open-ended clay pots on a short stone base, on the peak of
the back gable** (`smoke_point` on the top pot); its top shows over the ridge in every view. On the
front gable an **iron-studded plank door, centred, on a stone step**; a **glazed oriel jettied out
over the door on timber brackets**, with a slate hood and a copper alembic and a retort in the
glass; **one small attic window** above it; a **stone mortar on a block** left of the door, a
**covered clay crock** right of it. Right side: two small-paned windows on each floor, upper over
lower; a **long low board-edged bed of tall strange-leaved plants** along the wall foot. Back: the
pot chimney, one small window on each floor; the plant bed end-on at the left foot.

Slips in the sheet: the front view draws the pot chimney off to the right and the side view two
thirds back (keep it on the back gable peak); the crock stands right of the door (kept as drawn).

Built-model change: one tall narrow gabled hall with `front: "gable"` and the door centred;
**drop the round tower and the box chimney**; add the pot chimney on the back gable, the oriel
(its underside at most 45 degrees so it prints with no supports), the plant bed, the mortar and
the crock. The narrow house leaves room on the pair: keep the house on one cell's worth of the
pair with the plant bed along its right side, everything inside the tile.

Previews: `alchemist-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`, `-oriel`,
`-pot-chimney`.

### 3. Embassy — model id `embassy-stone`, script `tools/blender/build_embassy.py`

Tile: a single hex. Built model now: a two-storey stone hall 5.2 × 3.6 m at [0, -0.5] under a hip
roof of tile with one door, and a tree.

From the spec: a **limestone town house** with a **string course** between the storeys, the ridge
running front to back, under **red clay tile at about 38 degrees**. A **chimney up the middle of
the back gable** (`smoke_point` on it); its top shows over the ridge in every view. On the front
gable a **panelled door, centred, at the top of three steps, under a small gabled porch hood**;
**sash windows**, upper over lower; a **blue pennant on a pole leaning out over the porch**; a
**table with two stools, a scroll and a chest** right of the steps; a **bay tree in a tub** left
of them.

Slips in the sheet: the front view draws the pennant pole upright (lean it out, as the side view
does); the side view's chimney sits a little in from the gable (keep it on the back gable); the
back has two windows per floor (kept as drawn).

Built-model change: change the hip roof to a gable with `front: "gable"` and the door centred on
it; add the porch hood (roof at most 45 degrees), the steps, the stack, the pennant pole, the table
group and the bay tub; drop the free-standing tree (the bay tub takes its place), all inside the hex.

Previews: `embassy-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`, `-porch`,
`-pennant`.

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
