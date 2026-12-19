# Blender brief: batch 10 — the sawmill, the tannery and the winery

For a fresh Claude Code session on SilverDell with Blender, in the game1 repository
(`cdomotor-g/game1`). Written 20 Dec 2026. Same rules as batches 1 to 9. Push straight to `main`,
no pull request.

## Read first

1. `CLAUDE.md` in the repository root, the parts on buildings ("A building is a solid…").
2. `tools/blender/GUIDE.md`, all of it: door on a gable end, one mesh, two materials at most, one
   1024 px atlas, under 1 MB, `smoke_point` on a chimney, previews, *Keep to the plot*.
3. `docs/art/LOOK.md`, *The look sheet is the master*.
4. The three sheets and their specs, all approved by the designer on 20 Dec 2026 as drawn (the
   spec wins where the picture slips):
   - `docs/art/sheets/sawmill.png` and `sawmill.md` (front, right side, back)
   - `docs/art/sheets/tannery.png` and `tannery.md` (front, right side, back)
   - `docs/art/sheets/winery.png` and `winery.md` (front, right side, back)
5. **The cards, to look at:** approved and landed on 20 Dec 2026 -
   `docs/art/renders/tile-sawmill.png`, `tile-tannery.png` and `tile-winery.png`. The sheet
   wins wherever a card disagrees (the sawmill's hatch shows hay, which the sheet lets slip).
6. The earlier scripts as worked examples: `tools/blender/common.py`, `build_mill.py` (a water
   wheel as tall as the eaves, spoked and paddled), `build_hut.py` (log ends with growth rings,
   `tex_endgrain`), `build_carpenter.py` (vertical planks, stacked boards), `build_farm.py` and
   `build_infirmary.py` (thatch with a straw cutout), `build_smithy.py` (rubble stone),
   `build_well.py` (shingles), `build_bakery.py` and `build_butcher.py` (a back-gable stack).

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
  supports, and the sculpted walls fill at least 97% of the hall).
- **Tiles**: the sawmill and the tannery are a **triad of 3 cells**; the winery is a **pair of 2
  cells**. Keep everything inside the tile. `node tools/tile-envelope.mjs <id>` prints the shape.
- **One 1024 px atlas per model**, JPEG quality 74. Whole file under 1 MB. Two materials at most.
  No blended (`BLEND`) material. **The tannery has thatch**: its straw fringe is a cutout, an alpha
  test (glTF `MASK`) in the second material, never blended. Window glass is dark glass in the
  atlas.
- **Colours and textures from the repo, nothing downloaded.**
  - Palettes, measured on 20 Dec 2026 with `tools/blender/sheet_palette.py` from boxes added to
    `docs/art/palettes/regions.json`: `docs/art/palettes/sawmill.json` (timber, shingle, stone,
    water, logs, ground), `tannery.json` (plaster, timber, thatch, stone, hide, ground),
    `winery.json` (stone, tile, timber, vine, ground). Use the `linear` values in Blender. Look at
    the swatch strip `<building>.png` beside each one. All three sheets are 1552 × 656. If a colour
    looks wrong against the sheet, move its box in `regions.json` and run the script again; never
    edit the JSON by hand.
  - **Water** (the sawmill's channel, the tannery's pits) measures a dull grey (`#66655c`) off the
    sawmill sheet. Darken it and cool it a little towards slate blue so it reads as water at game
    distance; say what you used. The tannery's pit water is darker still.
  - **Grapes** have no swatch of their own: a dark purple, judged by eye against the winery sheet;
    say what you used.
  - Painted swatches in `docs/art/swatches/` (stone, timber, tile, plaster), tinted to the palette
    base as GUIDE.md says.
  - **Log ends show growth rings** (the designer asked for this on the hut): the sawmill's log
    stack uses the hut's end-grain texture, and the long sides of the logs are bark, not ruled
    lines.
  - **Shingles** for the sawmill's roof: rows of small overlapping wooden shingles, slightly uneven,
    coloured from `sawmill.json` `shingle`.
  - **Rubble with dressed corners** for the winery: the stone swatch in uneven courses, the corner
    stones larger, squarer and a little paler.
- **Weathering you can see at game distance**: damp at the foot of every wall, moss on the north
  roof slope, soot under every chimney top, the sawmill's planks greyer and wetter near the wheel
  and the channel, the tannery's plaster stained brown below the rack, the winery's threshold worn
  pale and a dark purple stain round the grape tub.
- **Keep low parts low.** The log and board stacks, the hide stack, the scraping beam, the barrels
  and the grape tub never rise past the ground-floor window sills. The sawmill's wheel is the
  exception: it is as tall as the eaves.
- **Keep to the plot.** The ground patch goes no more than 0.8 m past the walls, and props stay
  inside the plot (GUIDE.md, *Keep to the plot*). A floor that must stay (a step, a pit rim, the
  channel's floor) is laid 5 cm or more above the ground, or the game trims it away. The tannery's
  pits and the sawmill's channel are sunk in look only: model them as stone or plank rims standing
  on the ground with the dark water just below their tops, so the STL needs no hole in the ground.
- **Stop for approval before wiring in.** When all three are previewed, push the scripts, the
  `.glb` files and the previews, and stop. Do not add a `hero` or touch `components.json` yet.
- **Never** download a model, texture or font, never bake a texture by hand, and never commit
  anything outside the files named here.

## The three buildings

### 1. Sawmill — model id `sawmill-timber`, script `tools/blender/build_sawmill.py`

Tile: a triad of 3 cells. Built model now: one timber hall 8 × 5 m under a shed roof, its door off
centre, with a disc wheel, log boxes and a water slab.

From the spec: a **long two-storey timber mill of dark weathered vertical planks on a low stone
footing**, the ridge running front to back, under **steep ochre-brown wooden shingles at about 40
degrees**. A **short square stone stack on the peak of the back gable** (`smoke_point` on it); its
top shows over the ridge in every view. On the front gable a **pair of wide plank doors, centred**,
under a **small hayloft hatch with a short hoist beam and pulley**; a **stack of five round logs
on two chocks** left of the doors, their ends showing growth rings; a **neat stack of sawn boards**
right of them. Right side: a **big undershot timber waterwheel, as tall as the eaves, at the
middle of the wall**, its lower rim in a **narrow plank-lined water channel along the whole foot of
the wall**; one small shuttered window each side of the wheel on each floor, upper over lower.
Back: the stack on the peak, one shuttered window on each floor, the wheel edge-on and the channel
end at the left foot.

Slips in the sheet: the hoist beam is short (keep it short, as drawn); the hatch shows a bale of
hay (keep it, as drawn).

Built-model change: change the shed roof to a gable with `front: "gable"` and the doors centred on
it; replace the disc wheel with a spoked wheel at the middle of the right wall and the water slab
with the channel along its foot; replace the log boxes with the log stack and the board stack either
side of the doors; add the stack, all inside the triad. The wheel's paddles and spokes must print
with no supports: give every overhang 45 degrees or less, or stand the wheel's lower rim in the
channel.

Previews: `sawmill-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`, `-wheel`,
`-logs`.

### 2. Tannery — model id `tannery-plaster`, script `tools/blender/build_tannery.py`

Tile: a triad of 3 cells. Built model now: one timber hall 5.28 × 3.84 m under thatch with its
door off centre, a water slab for the pits, an earth slab and two fences as racks.

From the spec: a **long low one-storey workshop of timber framing with pale lime-washed plaster
panels**, the ridge running front to back, under **steep shaggy ochre thatch at about 45 degrees**.
**No chimney.** On the front gable a **plank door, centred, on a stone step**, with **one small
shuttered window high in the gable** above it; a **tall stack of folded hides on a board** left of
the door; a **scraping beam** (a smooth log sloped on two legs, a hide over it) right of it. Right
side: two small shuttered windows; a **long timber drying rack under the eave, fixed to the wall,
with five stretched hides**; **three square stone-lined soaking pits side by side along the wall
foot**, dark water in each, a **paddle** leaning in one. Back: one small shuttered window, plain
thatch; the rack and the end pit end-on at the left foot.

Slips in the sheet: the side view draws four pits (keep three); it draws the hide stack right of
the door (keep it left of the door); it leaves out the scraping beam (keep it right of the door).

Built-model change: `front: "gable"` with the door centred; drop the two fences and fix one rack to
the right wall under the eave; replace the water slab with the three pit rims along that wall's
foot; drop the earth slab; add the hide stack and the scraping beam, all inside the triad. The
hides on the rack hang straight down from the rail, so they print with no supports.

Previews: `tannery-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`, `-rack`,
`-pits`.

### 3. Winery — model id `winery-stone`, script `tools/blender/build_winery.py`

Tile: a pair of 2 cells. Built model now: one stone hall 4.65 × 3.2 m under tile with its door off
centre, vine rows and two round vats.

From the spec: a **squat, broad press house of one and a half storeys in warm honey-coloured rubble
stone with dressed corners**, the ridge running front to back, under **low-pitched muted red clay
tile at about 30 degrees**. A **short square stone stack on the peak of the back gable**
(`smoke_point` on it); its top shows over the ridge in every view. On the front gable a **wide
arched double door of ochre planks, centred, under a round stone arch**, with **one small round
window in the gable** above it; **two big oak barrels lying on a timber cradle** left of the door;
a **shallow wooden grape tub on legs heaped with dark grapes** right of it. Right side: **two small
arched windows**; a **low arched cellar hatch with a wooden flap at the wall foot, in the middle**;
**grapevines trained flat on a wooden trellis between the windows**. Back: the stack on the peak,
one small window; the trellised vine end-on at the left edge.

Slips in the sheet: the side view shows one barrel on a cradle and two standing up (keep two lying
on the cradle, as the front view has them).

Built-model change: `front: "gable"` with the arched door centred; drop the vine rows and the two
vats; add the trellised vine on the right wall (flat against it, so it prints with no supports), the
cellar hatch, the barrels on their cradle, the grape tub and the stack, all inside the pair.

Previews: `winery-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`, `-doorway`,
`-vine`.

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
