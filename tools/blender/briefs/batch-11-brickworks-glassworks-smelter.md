# Blender brief: batch 11 — the brickworks, the glassworks and the smelter

For a fresh Claude Code session on SilverDell with Blender, in the game1 repository
(`cdomotor-g/game1`). Written 20 Dec 2026. Same rules as batches 1 to 10. Push straight to `main`,
no pull request.

## Read first

1. `CLAUDE.md` in the repository root, the parts on buildings ("A building is a solid…").
2. `tools/blender/GUIDE.md`, all of it: door on a gable end, one mesh, two materials at most, one
   1024 px atlas, under 1 MB, `smoke_point` on a chimney, previews, *Keep to the plot*.
3. `docs/art/LOOK.md`, *The look sheet is the master*.
4. The three sheets and their specs, all approved by the designer on 20 Dec 2026 as drawn (the
   spec wins where the picture slips):
   - `docs/art/sheets/brickworks.png` and `brickworks.md` (front, right side, back)
   - `docs/art/sheets/glassworks.png` and `glassworks.md` (front, right side, back)
   - `docs/art/sheets/smelter.png` and `smelter.md` (front, right side, back)
5. **The cards, to look at:** approved and landed on 20 Dec 2026 -
   `docs/art/renders/tile-brickworks.png`, `tile-glassworks.png` and `tile-smelter.png`. The
   sheet wins wherever a card disagrees.
6. The earlier scripts as worked examples: `tools/blender/common.py`, `build_carpenter.py`
   (vertical planks, stacked boards), `build_smithy.py` (rubble stone), `build_bakery.py` and
   `build_butcher.py` (a back-gable stack), `build_hut.py` (log ends with growth rings,
   `tex_endgrain`), and batch 10's `build_sawmill.py`, `build_tannery.py` and `build_winery.py`
   if they have landed.

## The rules

- **The spec wins.** Each sheet's `.md` has a spec table, a list of slips in the picture, and how
  the built model differs. Where the picture and the spec disagree, follow the spec. Match every
  side of the sheet otherwise.
- **One building at a time.** Build, export and preview one before you start the next.
- **All three doors are centred on the front gable end**, the ridge running front to back. Give
  each main hall `front: "gable"` in its built model.
- **The kiln, the cone and the furnace are each building's only chimney**, joined to the back
  gable. Put `smoke_point` at the top of each. No other stack, on any roof.
- **Fit the built model.** Read each building's `model` in `data/buildings.json` first. The game
  keeps the built model's tile, room and door and fits the Blender model to them
  (`docs/js/world.js` `sculptOf`). All three built models differ from their sheets (see below):
  change the built model to match the sheet, then build the Blender model to exactly that size.
  `node tools/build-models.mjs` must still pass (the STL stays on its tile and prints with no
  supports, and the sculpted walls fill at least 97% of the hall).
- **Tiles**: all three are a **triad of 3 cells**. Keep everything inside the tile.
  `node tools/tile-envelope.mjs <id>` prints the shape.
- **Tall parts print with no supports.** The chimney, the cone and the furnace all rise well above
  the ridge. Build each up from the ground or from the kiln's crown, never starting in mid-air,
  and keep every overhang at 45 degrees or less (the cone's lip, the furnace's coping, the
  chimney's cap).
- **One 1024 px atlas per model**, JPEG quality 74. Whole file under 1 MB. Two materials at most.
  No blended (`BLEND`) material. None of the three has thatch. Window glass is dark glass in the
  atlas.
- **Colours and textures from the repo, nothing downloaded.**
  - Palettes, measured on 20 Dec 2026 with `tools/blender/sheet_palette.py` from boxes added to
    `docs/art/palettes/regions.json`: `docs/art/palettes/brickworks.json` (planks, timber, tile,
    brick, unfired, ground), `glassworks.json` (stone, tile, brick, timber, sand, straw, logs,
    ground), `smelter.json` (stone, slate, timber, ore, iron, charcoal, leather, ground). Use the
    `linear` values in Blender. Look at the swatch strip `<building>.png` beside each one. All
    three sheets are 1552 × 656. If a colour looks wrong against the sheet, move its box in
    `regions.json` and run the script again; never edit the JSON by hand.
  - **The glow** in the glassworks cone's door and the smelter's hearth is a faint ochre painted
    into the atlas, not a light and not an emissive material. Judge it by eye against each sheet;
    say what you used.
  - **The slag heap** at the smelter's back has no swatch of its own: a mid grey between `stone`
    and `iron`, judged by eye; say what you used.
  - Painted swatches in `docs/art/swatches/` (stone, timber, tile, plaster), tinted to the palette
    base as GUIDE.md says.
  - **Brick in courses** for the kiln, the chimney, the cone and the fired-brick stacks, coloured
    from `brick`; the unfired bricks pale and matt from `unfired`, with no mortar lines.
  - **Log ends show growth rings** (the designer asked for this on the hut): the glassworks
    woodstore's split logs use the hut's end-grain texture, with bark on their long sides.
  - **Dark slate** for the smelter's roof: small, slightly uneven rectangular slates in courses,
    coloured from `smelter.json` `slate`.
- **Weathering you can see at game distance**: damp at the foot of every wall, moss on the north
  roof slope, soot round the top of the chimney, the cone and the furnace and down their flanks,
  the brickworks' planks greyer near the kiln, red brick dust on the ground round the brickworks'
  stacks, the smelter's stone darkened by soot round the hearth and the charcoal lean-to.
- **Keep low parts low.** The brick stacks, the sand bin, the crates, the ore heap, the iron bars,
  the charcoal heap, the slag heap and the bellows never rise past the window sills. The lean-tos
  sit below the main eave.
- **Keep to the plot.** The ground patch goes no more than 0.8 m past the walls, and props stay
  inside the plot (GUIDE.md, *Keep to the plot*). A floor that must stay (a step, a hearth sill)
  is laid 5 cm or more above the ground, or the game trims it away.
- **Stop for approval before wiring in.** When all three are previewed, push the scripts, the
  `.glb` files and the previews, and stop. Do not add a `hero` or touch `components.json` yet.
- **Never** download a model, texture or font, never bake a texture by hand, and never commit
  anything outside the files named here.

## The three buildings

### 1. Brickworks — model id `brickworks-timber`, script `tools/blender/build_brickworks.py`

Tile: a triad of 3 cells. Built model now: a round domed brick kiln with a 9 m chimney beside it,
a timber hall 4.8 × 3.84 m under a shed roof with its door off centre, and two brick boxes in the
yard.

From the spec: a **long low one-storey works shed of dark weathered vertical timber planks on a low
brick footing**, the ridge running front to back, under **rust-red clay tiles at about 38
degrees**. Against the back gable a **round squat brick kiln with a low dome**, a **small arched
stoking door** at its foot, and from the top of the dome a **tall square brick chimney** rising
well above the ridge (`smoke_point` on it); from the front it stands right behind the peak, centred
over the doors. On the front gable a **pair of wide plank doors, centred**; a **neat stack of fired
rust-red bricks** left of them and a **stack of pale unfired bricks** right of them. Right side:
**two small shuttered windows**; a **low open lean-to along the whole wall under its own tiled
roof**, with **rows of pale unfired bricks drying** under it. The lean-to's end shows at the left
edge of the front view and the right edge of the back view.

Slips in the sheet: none.

Built-model change: change the shed roof to a gable with `front: "gable"` and the doors centred on
it; move the kiln against the back gable and stand the chimney on the dome's crown, not beside it;
replace the two yard boxes with the two brick stacks either side of the doors; add the lean-to
along the right wall, all inside the triad.

Previews: `brickworks-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`, `-kiln`,
`-lean-to`.

### 2. Glassworks — model id `glassworks-stone`, script `tools/blender/build_glassworks.py`

Tile: a triad of 3 cells. Built model now: a round brick cone (3 m wall, 6.5 m cone and a stack
on top) on the left and a stone hall 4 × 3.6 m under tile on the right, side by side, and a straw
heap.

From the spec: a **one-storey workshop hall of grey dressed stone**, the ridge running front to
back, under **rust-red clay tiles at about 38 degrees**. Joined to the back gable a **tall tapering
round brick glass cone, like a great bottle, about twice the height of the hall**, open at its
narrow top (`smoke_point` there); from the front its upper part shows above the peak, centred over
the door. On the front gable a **plank door, centred, on a stone step**, with **one small shuttered
window in the gable** above it; a **low timber bin heaped with pale sand** left of the door and a
**short stack of small wooden crates packed with straw** right of it. Right side: **two shuttered
windows**, and between them a **lean-to woodstore stacked with split logs, under its own little
tiled roof**. Back: the cone in the middle of the gable, with a **small arched door at its foot
glowing faint ochre**, and the woodstore's end at the right edge.

Slips in the sheet: the front view draws the crates as straw bales (make straw-packed crates); the
back view leaves out the woodstore's end (keep it); the side view shows a second small arched door
on the cone's flank (keep it, as drawn).

Built-model change: one gabled hall with `front: "gable"` and the door centred; join the cone to
the back gable instead of standing it beside the hall, and drop the separate stack on its top (the
cone's open neck is the chimney); replace the straw heap with the sand bin and the crates either
side of the door; add the woodstore on the right wall, all inside the triad.

Previews: `glassworks-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`, `-cone`,
`-woodstore`.

### 3. Smelter — model id `smelter-stone`, script `tools/blender/build_smelter.py`

Tile: a triad of 3 cells. Built model now: a round stone furnace with a brick stack on it, a stone
hall 4.61 × 3.69 m under slate with its door off centre, an earth heap and an iron heap.

From the spec: a **one-storey casting house of rough grey stone**, the ridge running front to back,
under **dark slate at about 38 degrees**. Against the back gable a **square stone blast furnace**,
a **stout tower that tapers as it rises to about one and a half times the ridge height**, open at
the top (`smoke_point` there); from the front its top shows above the peak, centred over the doors.
At its foot a **lower projecting block with its own small gable**, holding a **big round-arched
hearth glowing faint ochre**, and a **small grey slag heap** at its left foot. On the front gable a
**pair of plank doors, centred**; a **heap of rust-red ore stones** left of them and a **stack of
dark iron bars on two timber chocks** right of them. Right side: **two small shuttered windows**; a
**low open lean-to along the front half of the wall sheltering a heap of black charcoal**; a **big
leather bellows on a timber frame near the back end**.

Slips in the sheet: the back view leaves out the bellows at the right edge (keep it).

Built-model change: `front: "gable"` with the doors centred; replace the round furnace and its brick
stack with the square tapering stone furnace against the back gable and its hearth block; replace
the earth and iron heaps with the ore heap and the bar stack either side of the doors; add the
charcoal lean-to, the bellows and the slag heap, all inside the triad.

Previews: `smelter-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`, `-furnace`,
`-bellows`.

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
