# Blender brief: batch 13 — the lumber camp, the quarry and the clay pit

For a fresh Claude Code session on SilverDell with Blender, in the game1 repository
(`cdomotor-g/game1`). Written 20 Dec 2026. Same rules as batches 1 to 12. Push straight to `main`,
no pull request.

## Read first

1. `CLAUDE.md` in the repository root, the parts on buildings ("A building is a solid…").
2. `tools/blender/GUIDE.md`, all of it: door on a gable end, one mesh, two materials at most, one
   1024 px atlas, under 1 MB, previews, *Keep to the plot*.
3. `docs/art/LOOK.md`, *The look sheet is the master*.
4. The three sheets and their specs, all approved by the designer on 20 Dec 2026 as drawn (the
   spec wins where the picture slips):
   - `docs/art/sheets/lumber-camp.png` and `lumber-camp.md` (front, right side, back)
   - `docs/art/sheets/quarry.png` and `quarry.md` (front, right side, back)
   - `docs/art/sheets/clay-pit.png` and `clay-pit.md` (front, right side, back)
5. **The cards, to look at:** approved and landed on 20 Dec 2026 -
   `docs/art/renders/tile-lumber-camp.png`, `tile-quarry.png` and `tile-clay-pit.png`. The sheet
   wins wherever a card disagrees.
6. The earlier scripts as worked examples: `tools/blender/common.py`, `build_hut.py` (round logs,
   log ends with growth rings, `tex_endgrain`, thatch with cutout straw), `build_carpenter.py`
   (vertical planks), and batch 12's `build_charcoal_kiln.py` (rough boards, thatch, billets) if it
   has landed.

## The rules

- **The spec wins.** Each sheet's `.md` has a spec table, a list of slips in the picture, and how
  the built model differs. Where the picture and the spec disagree, follow the spec. Match every
  side of the sheet otherwise.
- **One building at a time.** Build, export and preview one before you start the next.
- **All three doors are centred on the front gable end**, the ridge running front to back. Give
  each main hall `front: "gable"` in its built model. All three sheets draw the door a little left
  of the middle: centre it.
- **No chimneys and no smoke.** None of the three has a chimney or a `smoke_point`.
- **Fit the built model.** Read each building's `model` in `data/buildings.json` first. The game
  keeps the built model's tile, room and door and fits the Blender model to them
  (`docs/js/world.js` `sculptOf`). All three built models differ from their sheets (see below):
  change the built model to match the sheet, then build the Blender model to exactly that size.
  `node tools/build-models.mjs` must still pass (the STL stays on its tile and prints with no
  supports, and the sculpted walls fill at least 97% of the hall).
- **Tiles**: the lumber camp is a **triad of 3 cells**, the quarry a **triad of 3 cells**, the clay
  pit a **pair of 2 cells**. Keep everything inside the tile. `node tools/tile-envelope.mjs <id>`
  prints the shape.
- **Tall parts print with no supports.** The quarry's derrick is a little taller than the ridge.
  Build it from the ground up, three poles meeting at the top, never starting in mid-air, and keep
  every overhang at 45 degrees or less (the pulley, the hook, the hanging block: hang the block on
  a rope that reaches it from above, and let it rest on or just over the ground).
- **One 1024 px atlas per model**, JPEG quality 74. Whole file under 1 MB. Two materials at most.
  No blended (`BLEND`) material: the clay pit's thatch uses cutout straw (alpha test, glTF `MASK`)
  as on the hut. Window glass, where a window is open, is dark glass in the atlas; all three
  sheets show shuttered windows, so shutters closed is fine.
- **Colours and textures from the repo, nothing downloaded.**
  - Palettes, measured on 20 Dec 2026 with `tools/blender/sheet_palette.py` from boxes added to
    `docs/art/palettes/regions.json`: `docs/art/palettes/lumber-camp.json` (logs, endgrain,
    shingle, door, ground), `quarry.json` (stone, slate, rock, timber, ground), `clay-pit.json`
    (boards, thatch, clay, water, timber, ground). Use the `linear` values in Blender. Look at the
    swatch strip `<building>.png` beside each one. All three sheets are 1552 × 656. If a colour
    looks wrong against the sheet, move its box in `regions.json` and run the script again; never
    edit the JSON by hand.
  - **Painted swatches for every surface**, from `docs/art/swatches/`, tinted to the palette
    base as GUIDE.md and the swatches' README say. Five were added on 20 Dec 2026 for this batch,
    so nothing here is made flat in code:
    - `timber.png` for the cabin logs, boards, door, derrick, ramp and moulds;
    - `shingle.png` for the lumber camp roof; `stone.png` for the quarry hut;
    - `rock.png` for the quarry's rock face and dressed blocks (tint by `rock`);
    - `clay.png` for the pit's stepped sides, the clay heap and wet ground (tint by `clay`);
    - `thatch.png` for the clay pit roof (with the cutout straw edge);
    - `endgrain.png` on every round cut face: the cabin's corner log ends, the trunk pile, the
      chopping block, the stumps (tint by `endgrain`);
    - `iron.png` for the wedges, pulley, hook, axe head, saw blade, spade, the barrow's wheel band
      and the bucket's hoops (no palette swatch: use it at its own colour, darkened a little if
      it reads too light);
    - the quarry's slate roof has no painted swatch: slates in courses as on batch 12.
  - The clay pit's reeds are a dull green-brown judged from the sheet; say so.
  - **Log ends show growth rings** (the designer asked for this on the hut), with bark on the long
    sides: the lumber camp's corner log ends, the trunk pile's ends, the chopping block's top and the
    fresh stumps all use the hut's end-grain texture. The cabin's wall logs are round, with a slightly
    wavy grain and a knot here and there, as on the hut.
  - **Wooden shingles** on the lumber camp roof: small, slightly uneven rectangles in overlapping
    courses, from `shingle`.
  - **Dark slate** on the quarry roof: small, slightly uneven rectangular slates in courses.
  - **Rough grey stone** for the quarry hut, in irregular courses; the **rock face** paler, from
    `rock`, cut in two square steps with clean split faces, drill holes and iron wedges down one edge.
  - **Weathered grey vertical boards** for the clay pit hut, from `boards`, as on the carpenter.
  - **The clay pit**: its two stepped sides wet grey-brown clay (`clay.png` tinted by `clay`), a shallow brown water
    surface from `water` in the bottom (flat and opaque, no blending), reeds in clumps at the edges.
- **Weathering you can see at game distance**: damp at the foot of every wall, moss on the north
  roof slope, wood chips and bark scattered round the lumber camp's block and pile, stone dust
  paling the ground round the quarry's blocks and barrow, wet dark clay smeared on the ground round
  the clay pit's heap and ramp.
- **Keep low parts low.** The trunk pile stays below the lumber camp's window sill, the quarry's
  blocks and barrow and the clay heap and moulds below the eaves, and the quarry's rock face below
  the ridge.
- **Keep to the plot.** The ground patch goes no more than 0.8 m past the walls and yard props
  (past the pit's edge for the clay pit, past the rock face for the quarry), and props stay inside
  the plot (GUIDE.md, *Keep to the plot*). A floor that must stay (the clay pit's plank ramp, the
  quarry's door step) is laid 5 cm or more above the ground, or the game trims it away. The clay
  pit's pit is dug into the ground patch, not cut through the base of the print: keep the STL
  solid under it.
- **Stop for approval before wiring in.** When all three are previewed, push the scripts, the
  `.glb` files and the previews, and stop. Do not add a `hero` or touch `components.json` yet.
- **Never** download a model, texture or font, never bake a texture by hand, and never commit
  anything outside the files named here.

## The three buildings

### 1. Lumber camp — model id `lumber-camp-log`, script `tools/blender/build_lumber_camp.py`

Tile: a triad of 3 cells. Built model now: a shed-roofed timber hall 4.5 × 3.5 m, two timber
boxes for log piles, three trees and a small heap.

From the spec: a **small one-storey cabin of round horizontal logs**, the **corner ends showing
growth rings**, the ridge running front to back, under **steep rough wooden shingles**, and **no
chimney**. On the front gable a **plank door, centred**; a **chopping block with an axe** left of
the door; a **two-man crosscut saw hung on the wall** right of it. Right side: **one small shuttered
window in the middle**, and a **long pile of felled trunks the length of the wall below the sill**,
held by **upright stakes at the ends and the middle**, the trunk ends showing growth rings; the
chopping block at the front end. Back: a **small shuttered window high in the back gable**, a few
**fresh stumps at the foot of the wall**, the pile's ends at the left edge. Ground of grass and
wood chips. **No standing trees**, fence, cart or wagon.

Slips in the sheet: the door sits left of the middle (centre it); the saw may hang beside the door
or nearer the corner.

Built-model change: make the hall a gabled log cabin with `front: "gable"` and the door centred;
replace the two timber boxes with one long trunk pile against the right wall between stakes; drop
the three trees and the heap (a chopping block and stumps take its place).

Previews: `lumber-camp-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`,
`-log-pile`, `-endgrain`.

### 2. Quarry — model id `quarry-stone`, script `tools/blender/build_quarry.py`

Tile: a triad of 3 cells. Built model now: a big stone heap, three stone boxes and a three-legged
timber derrick with a crown, and **no hut**.

From the spec: a **small one-storey hut of rough grey stone**, the ridge running front to back,
under **dark slate at about 38 degrees**, and **no chimney**. Against the **back gable a low, pale
grey rock face cut in two square steps**, lower than the ridge and wider than the hut, with **drill
holes and iron wedges down one edge**. A **three-pole timber derrick with rope, pulley and hook**, a
little taller than the ridge, beside the right wall. On the front gable a **plank door on a stone
step, centred**; **dressed blocks stacked** left of the door and a **wheelbarrow of chippings**
right of it; the rock face showing behind on both sides. Right side: **one shuttered window in the
middle**; the derrick at the middle with **a block hanging from its hook**; the blocks at the front
end; the rock face rising at the back. Back: the rock face fills the view, the roof and peak above
it, the wedges at one edge; the derrick at the left edge.

Slips in the sheet: the door sits left of the middle (centre it); the side view leaves out the
wheelbarrow (keep it at the front); the wedges run down the middle-left of the rock (either is
fine).

Built-model change: add the stone hut as a `hall` with `front: "gable"` and the door centred;
replace the round stone heap with the two-step rock face against the back gable; keep the blocks
at the front left and the derrick by the right wall, moved to the middle of that wall. A triad has
one lobe, so check that the rock face and the derrick both land inside the shape.

Previews: `quarry-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`,
`-rock-face`, `-derrick`.

### 3. Clay pit — model id `clay-pit-boards`, script `tools/blender/build_clay_pit.py`

Tile: a pair of 2 cells. Built model now: an earth slab 9 × 4.2 m, two brick-coloured heaps, a
thatched shed-roofed hall 3 × 3 m and a timber box.

From the spec: a **small one-storey hut of grey weathered vertical boards**, the ridge running
front to back, under **steep straw thatch with a bound ridge**, and **no chimney**. Along the
**right side, close against the hut, a shallow pit its length**, the sides **cut in two steps of
wet grey-brown clay**, **brown water and reeds in the bottom**. On the front gable a **plank door,
centred**; a **squared clay heap on planks** left of the door with **a spade upright in it**; at the
right, the pit's near end with a **plank ramp and a wheelbarrow running up out of it**. Right side:
**one shuttered window in the middle**; the pit along the whole wall; the ramp, barrow and clay heap
at the front end. Back: a **shuttered window high in the back gable**; a **stack of wooden brick
moulds and a bucket** at the foot of the wall; the pit's far end at the left edge.

Slips in the sheet: the right side is drawn at a three-quarter angle, so take its angles from the
spec and use it only for what is there; the heap is drawn rough (square it); the spade does not
show in the side view (keep it).

Built-model change: make the hall a gabled, thatched board hut with `front: "gable"` and the door
centred; replace the two brick-coloured heaps with one squared clay heap at the front left and the
stepped pit along the right wall; keep a small timber part for the moulds at the back. The pair is
long and narrow, so the hut and pit lie along it; keep the ramp and barrow whole inside the tile.

Previews: `clay-pit-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`,
`-pit`, `-ramp`.

## What to report, then stop

For each model: the triangle count, the `.glb` size, the atlas size, the built-model change you
made in `data/buildings.json`, and the preview pictures (attach them, a contact sheet per model is
good, and copy them to the project folder so the designer does not have to go looking). Say
anything in the spec you could not do, and any colour you judged by eye. Then stop and wait for the
designer's approval.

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
