# Blender brief: batch 6 — the manor, the watchtower and the barracks

For a fresh Claude Code session on SilverDell with Blender, in the game1 repository
(`cdomotor-g/game1`). Written 18 Dec 2026. Same rules as batches 1 to 5 (farm, well, market;
town hall, bakery, granary; inn, smithy, trading house; brick house, warehouse, guildhall;
carpenter, shrine, weaver). Push straight to `main`, no pull request.

These three are the **seat** set: the buildings a seat town starts with
(`data/ports.json` `start.buildingsByRank.seat`, with the infirmary, which comes in batch 7).

## Read first

1. `CLAUDE.md` in the repository root, the parts on buildings ("A building is a solid…").
2. `tools/blender/GUIDE.md`, all of it: door on a gable end (and the two exceptions below), one
   mesh, two materials at most, one 1024 px atlas, under 1 MB, `smoke_point` on a chimney,
   previews.
3. `docs/art/LOOK.md`, *The look sheet is the master*, and its rule on when a door may be on a
   long side.
4. The three sheets and their specs, all approved by the designer on 18 Dec 2026:
   - `docs/art/sheets/manor.png` and `manor.md` (front, right end, back)
   - `docs/art/sheets/watchtower.png` and `watchtower.md` (front, right side, back)
   - `docs/art/sheets/barracks.png` and `barracks.md` (**front and back only**: the designer had
     the end view cut out, so the spec sets the ends)
5. The three cards drawn from them the same day, all from the front-left:
   `docs/art/renders/tile-manor.png`, `tile-watchtower.png`, `tile-barracks.png`.
6. The earlier scripts as worked examples: `tools/blender/common.py`, `build_smithy.py` (rubble
   stone), `build_guildhall.py` (small-paned windows), `build_town_hall.py` (stair and steps),
   `build_shrine.py` (round columns and steps) and `build_brick_house.py` (two storeys).

## The rules

- **The spec wins.** Each sheet's `.md` has a spec table, a list of slips in the picture, and how
  the built model differs. Where the picture and the spec disagree, follow the spec. Match every
  side of the sheet otherwise.
- **One building at a time.** Build, export and preview one before you start the next.
- **Two doors on a long side, and both are allowed.** The manor's and the barracks' front doors
  are centred on a long wall. `LOOK.md` allows that when the eave above is a full storey higher
  (both are two storeys) or the door has its own little roof (the manor's gabled porch, the
  barracks' slate hood). Keep them where they are: do **not** give these halls
  `front: "gable"`. The watchtower's door is on its front face.
- **Fit the built model.** Read each building's `model` in `data/buildings.json` first. The game
  keeps the built model's tile, room and door and fits the Blender model to them
  (`docs/js/world.js` `sculptOf`). All three built models differ from their sheets (see below):
  change the built model to match the sheet, as batches 1 to 5 did, then build the Blender model
  to exactly that size. `node tools/build-models.mjs` must still pass (the STL stays on its tile
  and prints with no supports).
- **Tiles**: the manor is a rhombus of **4 cells**, the barracks a triad of **3 cells** (two on
  top, one below), the watchtower **1 cell**. Keep everything inside the tile: the manor's garden
  wall and the barracks' yard wall included. `node tools/tile-envelope.mjs <id>` prints the shape.
- **One 1024 px atlas per model**, JPEG quality 74. Whole file under 1 MB. Two materials at most.
  No blended (`BLEND`) material. None of the three has thatch, so no straw cutout. The manor's
  windows are glazed: dark glass in the atlas, not a second transparent material.
- **Colours and textures from the repo, nothing downloaded.**
  - Palettes, measured on 18 Dec 2026 with `tools/blender/sheet_palette.py` from boxes added to
    `docs/art/palettes/regions.json`: `docs/art/palettes/manor.json` (stone, dressed, tile,
    chimney, pot, timber, ground), `watchtower.json` (stone, dressed, tile, timber, shutter,
    ground), `barracks.json` (stone, slate, timber, shutter, yard, ground). Use the `linear`
    values in Blender. Look at the swatch strip `<building>.png` beside each one. The barracks
    sheet is 2197 × 1536, not 1552 × 656 like the others, and its boxes are in those pixels. If a
    colour looks wrong against the sheet, move its box in `regions.json` and run the script again;
    never edit the JSON by hand.
  - Painted swatches in `docs/art/swatches/` (stone, timber, tile), tinted to the palette base as
    GUIDE.md says.
  - **No slate swatch.** The barracks roof and door hood are slate: make it in the script as rows
    of small, slightly uneven rectangular slates, coloured from `barracks.json` `slate`, the same
    way batch 2 made brick with numpy. Do not download one or paint one by hand.
- **Weathering you can see at game distance**: damp at the foot of every wall, moss on the north
  roof slope, soot under each chimney cap, lichen on the watchtower's merlons, the barracks
  yard's earth worn darker in a ring round the practice post and in a path from gate to door.
- **Keep low parts low.** The garden wall, the yard wall (knee high), the spear rack and the
  practice post never rise past the ground-floor window sills.
- **Keep to the plot.** The ground patch goes no more than 0.8 m past the walls, and props stay inside the plot (GUIDE.md, *Keep to the plot*). A floor that must stay (a yard, soil, a path) is laid 5 cm or more above the ground, or the game trims it away.
- **Stop for approval before wiring in.** When all three are previewed, push the scripts, the
  `.glb` files and the previews, and stop. Do not add a `hero` or touch `components.json` yet.
- **Never** download a model, texture or font, never bake a texture by hand, and never commit
  anything outside the files named here.

## The three buildings

### 1. Manor — model id `manor-stone`, script `tools/blender/build_manor.py`

Tile: a rhombus of 4 cells. Built model now: a two-storey stone hip-roof hall 9.34 × 5.1 m at
[-1.9, -2.47] (one door, `doorAt` -2.42), a one-storey wing 4.08 × 4.9 m at [3.42, 1.14] turned
90 degrees, a three-storey tower at [-5.32, -0.85], and three trees.

From the spec: **two storeys of dressed pale stone, symmetrical**, stone quoins, under a red tile
**hip roof** at about 38 degrees with a short ridge. An oak door **centred on the front long
side**, up three stone steps under a small **gabled stone porch on two round columns**. Front:
two tall small-paned windows each side of the door below; upstairs a **blank carved stone panel**
over the door and two windows each side (four upstairs, not five). **Two tall stone stacks with
clay pots**, one near each end of the ridge (`smoke_point` on each). Right end: two windows on
each floor. Back: five windows upstairs, four below. **Kitchen wing**: one storey, joined at the
back right corner, running back under its own tiled gable roof, a plank back door and a small
chimney on its **far** gable. A **low stone wall** round a kitchen garden of vegetable rows,
beside the wing.

Slips in the sheet: the back view shows only three ground-floor windows because the wing hides
part of the wall (keep four), and the wing's chimney reads as standing behind its gable peak (it
belongs on the far gable, the one with the door).

Built-model change: **drop the tower.** Keep the main hall and its door. Move the wing to the back
right corner with its gable running back, a chimney box on its far gable and its door in that
gable. Two chimney boxes on the main ridge, the porch (a small gabled box over the door, roof at
most 45 degrees), and the garden wall beside the wing. The trees can stay if they still fit the
tile clear of the wall and wing.

Previews: `manor-front-corner`, `-back-corner`, `-front`, `-right-end`, `-back`, `-porch`,
`-kitchen-wing`, `-garden`.

### 2. Watchtower — model id `watchtower-stone`, script `tools/blender/build_watchtower.py`

Tile: a single hex. Built model now: one four-storey crenellated tower at [0, 0], size 4 m.

From the spec: a **square tower of grey rubble stone, four storeys, tapering slightly towards the
top**, dressed stone quoins at every corner. A crenellated parapet with square merlons; **inside
it an open timber bell frame under a small red tile pyramid roof**, a bronze bell hanging in it.
A **round-arched studded plank door centred on the front**, up two stone steps. Front: one arrow
slit on each of the two middle storeys, in a line above the door; a red-brown shuttered window on
the top storey. Right side: slits climbing in a **staggered diagonal** (the stair inside), and a
shuttered top window. Back: one slit on each storey below the top, a ground-floor slit included,
and a shuttered top window. The left side mirrors the right.

Slips in the sheet: the back has three slits where the front has two. Kept: the back has no door,
so it has a ground-floor slit as well.

Built-model change: add the bell frame (four posts, braces) and its pyramid roof inside the
parapet, the arched door with its two steps, and the slits. The taper must stay inside 45 degrees
(it is only a few degrees). The bell frame's roof overhangs its posts: give it a chamfered
underside, or keep the overhang inside 45 degrees, so it prints with no supports. Keep the bell
inside the frame.

Previews: `watchtower-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`,
`-bell-frame`, `-door`.

### 3. Barracks — model id `barracks-stone`, script `tools/blender/build_barracks.py`

Tile: a triad of 3 cells (two on top, one below). Built model now: a two-storey slate hall
9.34 × 3.91 m at [0.26, -2.32] with **two** doors, a three-storey tower at [0, 3.2], and two
fences.

From the spec: a **long, plain two-storey range of grey rubble stone** under a **grey slate gable
roof** at about 38 degrees. A plank door **centred on the front long side**, up one stone step,
under a small **slate hood on timber brackets**. Front: two shuttered windows each side of the
door; **five small square windows upstairs**; a row of small, low arched openings at the foot of
the wall (cellar vents). A plain stone **stack at the peak of each end gable** (`smoke_point` on
each). **Ends** (not on the sheet, so this is the spec alone): plain rubble with one small window
on each floor under the stack. Back: five small windows upstairs, five shuttered below, the row
of vents, no door. **Drill yard** in front: bare trodden earth inside a **low, knee-high drystone
wall** that starts at the two front corners and runs straight out, the yard as deep as the front
view shows. A **gateway in line with the door**, with a stone pier each side. Inside, a spear
rack (an A-frame of timber with spears stood in it) and a wooden practice post with a worn ring
of earth round it.

Slips in the sheet: none left that matter; the end view, which disagreed with the front, was cut
out. On the card the gateway sits right of the door and each end gable shows two windows per
floor: follow the spec (gateway in line, one window per floor).

Built-model change: **drop the tower** and keep **one** door, centred on the long front, under a
hood (at most 45 degrees). Add a chimney box at each end gable's peak, the low yard wall with its
gateway in line with the door, the spear rack and the practice post. The yard must fit the triad:
the wall's far corners may not leave the tile, so make the yard shallower before you let the wall
cross the tile edge.

Previews: `barracks-front-corner`, `-back-corner`, `-front`, `-end`, `-back`, `-yard-and-gate`,
`-spear-rack`, `-practice-post`.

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
   long front for the manor and the barracks, on the front face for the watchtower).
3. Name it on the building in `data/buildings.json`: `"hero": "<model id>"`.
4. Run `node tools/validate-data.mjs`, `node tools/build-models.mjs`, `node tools/build-data.mjs`,
   and `node tools/sculpt-proof.mjs <building id>` where Chromium is installed. Look at the
   pictures before you push.
5. Push to `main` and report what changed, with the run summary.
