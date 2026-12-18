# Blender brief: batch 2 — the town hall, the bakery and the granary

For a fresh Claude Code session on SilverDell with Blender, in the game1 repository
(`cdomotor-g/game1`). Written 18 Dec 2026. Same rules as batch 1 (farm, well,
market: commits 9938cdd, 9ae7f1b, de4e79c). Push straight to `main`, no pull request.

## Read first

1. `CLAUDE.md` in the repository root, the parts on buildings ("A building is a solid…").
2. `tools/blender/GUIDE.md`, all of it. It holds the lessons of the earlier models and the
   rules for the file (door on a gable end, one mesh, two materials at most, one 1024 px atlas,
   under 1 MB, `smoke_point` on a chimney, previews).
3. `docs/art/LOOK.md`, *The look sheet is the master*.
4. The three sheets and their specs, approved by the designer on 18 Dec 2026 (the bakery's was
   redrawn the same day to bring the oven down to the ground; check its Status line before you
   start, and if it is not approved yet, model the town hall and the granary first):
   - `docs/art/sheets/town-hall.png` and `town-hall.md`
   - `docs/art/sheets/bakery.png` and `bakery.md`
   - `docs/art/sheets/granary.png` and `granary.md`
5. The batch 1 scripts, as worked examples: `tools/blender/build_farm.py`, `build_well.py`,
   `build_market.py`, `common.py`, `build_house.py`, and the preview script `preview_house.py`.

## The rules

- **The spec wins.** Each sheet's `.md` has a spec table, a list of slips in the picture, and how
  the built model differs. Where the picture and the spec disagree, follow the spec. Match every
  side of the sheet otherwise: front gable, long side, back gable.
- **One building at a time.** Build, export and preview one before you start the next.
- **Fit the built model.** Read each building's `model` in `data/buildings.json` before you start.
  The game keeps the built model's tile, room and door and fits the Blender model to them
  (`docs/js/world.js` `sculptOf`: scaled to the depth of the hall the door is in, front wall on its
  front wall, slid so the door is as near the built door as it allows). None of the three built
  models matches its sheet yet (see below), so change the built model to match the sheet, the way
  batch 1 did for the farm (de4e79c): one hall with `front: "gable"`, the sheet's materials, a
  `turn` where the tile needs the long side along x. Then build the Blender model to exactly that
  hall's size. `node tools/build-models.mjs` must still pass (the STL is the 3D print and must
  stay on its tile and print with no supports).
- **One 1024 px atlas per model**, JPEG quality 74, plus the small straw cutout PNG where there is
  thatch. Whole file under 1 MB. Two materials at most. No blended (`BLEND`) material.
- **Colours and textures from the repo, nothing downloaded.**
  - Palettes: `docs/art/palettes/town-hall.json`, `bakery.json`, `granary.json` (dark, base,
    light; use the `linear` values in Blender).
  - Painted swatches: `docs/art/swatches/` (thatch, plaster, timber, stone, shingle, tile), tinted
    to the building's palette base as GUIDE.md says.
  - There is **no slate swatch and no brick swatch**. Make those patterns in numpy (slate courses;
    stretcher-bond brick with lime joints) and colour them from the palette.
- **Weathering you can see at game distance**: soot down from a chimney, damp at the foot of the
  walls, moss on the north side of a roof, silvered timber ends.
- **Stop for approval before wiring in.** When all three are previewed, push the scripts, the
  `.glb` files and the previews, and stop. Do not add a `hero` or touch `components.json` yet.
- **Never** download a model, texture or font, never bake a texture by hand, and never commit
  anything outside the files named here.

## The three buildings

### 1. Town hall — model id `town-hall-arcade`, script `tools/blender/build_town_hall.py`

Tile: a pair (2 cells). Built model now: a 2-storey stone hall with a hip roof and a 4-storey
tower, door on the ground floor. The sheet has none of that.

From the spec: a long stone hall of one storey raised on round stone columns over an open arcade
(about six columns a side, two across each gable, a bench or two beneath). Arched oak plank door
centred on the **front** gable at the upper floor, under a small gabled slate hood, reached by an
outside stone stair with a low parapet along the left of the front gable. Four tall mullioned,
leaded windows on each long side, one floor up. Plain back gable. A stone chimney with two pots at
the peak of the **back** gable (`smoke_point` at its top). Grey slate gable roof, 35 to 40 degrees,
coped verges. A small open timber bell-cote with a bell and its own slate roof on the middle of the
ridge. Cobbled square with a stone market cross in front of the stair.

Slips in the sheet: a chimney stub at the front end in the long view (leave it out); the stair and
hood are missing from the left end of the long view (put them in).

Watch: the door is a floor up, but the game walks people in at ground level. Put the built door
(`doorAt`) at the foot of the stair, and say in your report where you put it.

Previews: `town-hall-front-corner`, `-back-corner`, `-front`, `-right-side`, `-stair-and-door`,
`-arcade`, `-bell-cote`, `-chimney`.

### 2. Bakery — model id `bakery-brick`, script `tools/blender/build_bakery.py`

Tile: a single (1 cell). Built model now: a plaster hall with its door on the long side and a
round brick oven off one corner, no lean-to, no chimney.

From the spec: a small one-storey brick bakehouse. Rust-red plank door centred on the **front**
gable, a stone step, a wooden peel leaning beside it. Right long side: one shuttered window, and an
open timber lean-to stacked with firewood over the back half, the main roof's eave carried out over
it on timber posts. Left long side: one window. Red clay tile gable roof, 35 to 40 degrees, round
ridge tiles. Swatches: tile and timber. Brick from the palette (numpy pattern).

**The oven stays low** (redrawn 18 Dec 2026 after the designer saw the first card put the oven
mouth above the roofline). On the ground, centred against the **back** gable: a squat brick dome on
a low stone base, a stone band round it. The whole oven is lower than the eaves: about 1.6 m to the
top of the dome if the eaves are about 2.2 m. Its arched mouth faces out from the back gable at
waist height (sill about 0.9 m up) over a stone sill. Nothing of the oven touches or rises past the
roof. A small brick chimney with a slate cap stands on the peak of the back gable, above the oven
(`smoke_point` at its top); the oven's flue runs up inside the wall.

Slips in the sheet: the long view lacks the chimney (put it in) and shows the oven mouth facing
sideways (it faces out from the back gable); the back view does not show the lean-to at the side.
The redrawn card (`docs/art/renders/tile-bakery.png`, 18 Dec 2026) shows the same building from the
front-left, oven low beyond the lean-to.

Previews: `bakery-front-corner`, `-back-corner`, `-front`, `-right-side`, `-oven` (low, from the back,
showing the mouth at waist height and the dome under the eaves), `-lean-to`, `-roof-ridge`.

### 3. Granary — model id `granary-staddle`, script `tools/blender/build_granary.py`

Tile: a triad (3 cells). Built model now: a stone hall with thatch and two round plaster bins.
The sheet has no bins and no stone walls.

From the spec: a long store of vertical oak boards on a timber sill, raised knee high on mushroom
staddle stones (about every 1.2 m along each long side, plus one under each gable), daylight under
the floor. Plank door centred on the **front** gable at floor level, a short wooden ladder up to
it. One slatted vent on each long side and one near the peak of the back gable. **No chimney.**
Steep golden thatch, 45 to 50 degrees, plain smooth ridge (straw cutout cards on the eaves, as the
house and farm have), barge boards crossed at each gable peak. Swatches: timber, thatch, stone.

Slips in the sheet: the door is drawn low with the ladder in front of the stones (door at floor
level, ladder from the ground to the sill); the thatch is drawn thinner on the long side (keep it
one thickness). The new card (`docs/art/renders/tile-granary.png`, 18 Dec 2026) shows it from the
front-left.

Previews: `granary-front-corner`, `-back-corner`, `-front`, `-right-side`, `-staddle-stones`,
`-door-and-ladder`, `-thatch-edge`.

## What to report, then stop

For each model: the triangle count, the `.glb` size, the atlas size, the built-model change you
made in `data/buildings.json`, and the preview pictures (attach them). Say anything in the spec
you could not do, and any colour you judged by eye because a measuring script failed. Then stop
and wait for the designer's approval.

## After approval: wire in

1. `docs/world/models/buildings/<model id>.glb` is already there.
2. Add each to `data/components.json` `buildingModel.heroes.models`: `ownLook: true`, `script`,
   `walls` ([gable width, length] in metres, exactly the hall's) and `doorAt`.
3. Name it on the building in `data/buildings.json`: `"hero": "<model id>"`.
4. Run `node tools/validate-data.mjs`, `node tools/build-models.mjs`, `node tools/build-data.mjs`,
   and `node tools/sculpt-proof.mjs <building id>` where Chromium is installed. Look at the
   pictures before you push.
5. Push to `main` and report what changed, with the run summary.
