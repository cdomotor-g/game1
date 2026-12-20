# Blender brief: batch 12 — the charcoal kiln, the steelworks and the rail depot

For a fresh Claude Code session on SilverDell with Blender, in the game1 repository
(`cdomotor-g/game1`). Written 20 Dec 2026. Same rules as batches 1 to 11. Push straight to `main`,
no pull request.

## Read first

1. `CLAUDE.md` in the repository root, the parts on buildings ("A building is a solid…").
2. `tools/blender/GUIDE.md`, all of it: door on a gable end, one mesh, two materials at most, one
   1024 px atlas, under 1 MB, `smoke_point` on a chimney, previews, *Keep to the plot*.
3. `docs/art/LOOK.md`, *The look sheet is the master*.
4. The three sheets and their specs, all approved by the designer on 20 Dec 2026 as drawn (the
   spec wins where the picture slips):
   - `docs/art/sheets/charcoal-kiln.png` and `charcoal-kiln.md` (front, right side, back)
   - `docs/art/sheets/steelworks.png` and `steelworks.md` (front, right side, back)
   - `docs/art/sheets/rail-depot.png` and `rail-depot.md` (front, right side, back)
5. **The cards, to look at:** approved and landed on 20 Dec 2026 -
   `docs/art/renders/tile-charcoal-kiln.png`, `tile-steelworks.png` and `tile-rail-depot.png`.
   The sheet wins wherever a card disagrees (the kiln card puts a small smoke vent on the hut's
   peak, and the rail depot card puts the crane at the back end and five upper windows: follow the
   sheet and spec).
6. The earlier scripts as worked examples: `tools/blender/common.py`, `build_hut.py` (thatch with
   cutout straw, log ends with growth rings, `tex_endgrain`), `build_carpenter.py` (vertical
   planks), and batch 11's `build_brickworks.py`, `build_glassworks.py` and `build_smelter.py`
   (brick in courses, a back-gable stack, dark slate) if they have landed.

## The rules

- **The spec wins.** Each sheet's `.md` has a spec table, a list of slips in the picture, and how
  the built model differs. Where the picture and the spec disagree, follow the spec. Match every
  side of the sheet otherwise.
- **One building at a time.** Build, export and preview one before you start the next.
- **All three doors are centred on the front gable end**, the ridge running front to back. Give
  each main hall `front: "gable"` in its built model.
- **Chimneys and smoke.** The steelworks has exactly one chimney, on the back gable, with
  `smoke_point` at its top. The charcoal kiln's hut has **no chimney**; its smoke comes from the
  small iron vent on top of each of the two stacks, so put a `smoke_point` on each vent. The rail
  depot has no chimney and no `smoke_point`.
- **Fit the built model.** Read each building's `model` in `data/buildings.json` first. The game
  keeps the built model's tile, room and door and fits the Blender model to them
  (`docs/js/world.js` `sculptOf`). All three built models differ from their sheets (see below):
  change the built model to match the sheet, then build the Blender model to exactly that size.
  `node tools/build-models.mjs` must still pass (the STL stays on its tile and prints with no
  supports, and the sculpted walls fill at least 97% of the hall).
- **Tiles** differ this time: the charcoal kiln is a **pair of 2 cells**, the steelworks a
  **rhombus of 4 cells**, the rail depot a **triad of 3 cells**. Keep everything inside the tile.
  `node tools/tile-envelope.mjs <id>` prints the shape.
- **Tall parts print with no supports.** The steelworks chimney rises to about twice the ridge and
  the rail depot's water tower a little above it. Build each up from the ground, never starting in
  mid-air, and keep every overhang at 45 degrees or less (the chimney's cap, the tower's cone lip,
  the platform canopy, the crane's jib).
- **One 1024 px atlas per model**, JPEG quality 74. Whole file under 1 MB. Two materials at most.
  No blended (`BLEND`) material: the kiln's thatch uses cutout straw (alpha test, glTF `MASK`) as on
  the hut. Window glass is dark glass in the atlas.
- **Colours and textures from the repo, nothing downloaded.**
  - Palettes, measured on 20 Dec 2026 with `tools/blender/sheet_palette.py` from boxes added to
    `docs/art/palettes/regions.json`: `docs/art/palettes/charcoal-kiln.json` (thatch, timber,
    door, earth, logs, endgrain, charcoal, basket, ground), `steelworks.json` (brick, slate,
    chimney, door, iron, coal, ground), `rail-depot.json` (brick, slate, ridge, planks, timber,
    door, ground). Use the `linear` values in Blender. Look at the swatch strip `<building>.png`
    beside each one. All three sheets are 1552 × 656. If a colour looks wrong against the sheet,
    move its box in `regions.json` and run the script again; never edit the JSON by hand.
  - **Iron with no swatch of its own**: the rail depot's rails, the crane hook and the steelworks'
    bars and downpipes. Use `steelworks.json` `iron` for all of them; say if it looks wrong.
  - Painted swatches in `docs/art/swatches/` (stone, timber, tile, plaster), tinted to the palette
    base as GUIDE.md says.
  - **Brick in courses** for both brick buildings, the steelworks chimney, the furnace and the water
    tower, coloured from each building's own `brick` (the steelworks is darker than the depot).
  - **Dark slate** for the steelworks and depot roofs, the depot's canopy and the tower's cone:
    small, slightly uneven rectangular slates in courses. The depot's ridge has a row of rounded
    terracotta ridge tiles from `rail-depot.json` `ridge`.
  - **Log ends show growth rings** (the designer asked for this on the hut): the kiln's billet pile
    and the upright log ring round each stack's foot use the hut's end-grain texture, with bark on
    their long sides.
  - **The stacks' domes** are dark earth and turf from `earth`, lumpy, with a few green tufts.
- **Weathering you can see at game distance**: damp at the foot of every wall, moss on the north
  roof slope, soot round the top of the steelworks chimney and down its flank and over the
  furnace's hood, soot on the kiln hut's boards nearest the stacks, coal dust darkening the ground
  round the steelworks' coal heap, the depot's platform boards worn paler along the doors.
- **Keep low parts low.** The coal heap, the iron bars, the billet pile, the basket, the crates and
  the kiln's stacks stay below the eaves. The depot's canopy sits below the main eave.
- **Keep to the plot.** The ground patch goes no more than 0.8 m past the walls (past the stacks
  for the kiln), and props stay inside the plot (GUIDE.md, *Keep to the plot*). A floor that must
  stay (the depot's platform, a step) is laid 5 cm or more above the ground, or the game trims it
  away. The depot's rails run out of the front opening to the tile's edge and no further.
- **Stop for approval before wiring in.** When all three are previewed, push the scripts, the
  `.glb` files and the previews, and stop. Do not add a `hero` or touch `components.json` yet.
- **Never** download a model, texture or font, never bake a texture by hand, and never commit
  anything outside the files named here.

## The three buildings

### 1. Charcoal kiln — model id `charcoal-kiln-timber`, script `tools/blender/build_charcoal_kiln.py`

Tile: a pair of 2 cells. Built model now: two round iron-coloured heaps, a timber box and a small
shed-roofed timber hut 2.04 × 1.73 m at one end.

From the spec: a **small colliers' hut of rough grey-brown boards** in the middle of the plot, the
ridge running front to back, under **steep straw thatch with a bound ridge**, and **no chimney**.
**Two charcoal stacks, one close against each long side**, the same size and lower than the eaves:
a **ring of upright logs round the foot** and a **dome of dark earth and turf** above, a **small
iron vent on top** (`smoke_point` on each). On the front gable a **plank door, centred**; a **neat
pile of cut billets** left of it, ends showing growth rings; a **long-handled rake** leaning right
of it. Right side: the right stack nearest, a **small shuttered window** in the hut above it. Back:
a **small shuttered window high in the back gable** and a **wicker basket of charcoal** at the foot
of the wall.

Slips in the sheet: the right side leaves out the rake at the front end (keep it).

Built-model change: make the hut a gabled hut with `front: "gable"` and the door centred, in the
middle of the pair, with one round stack against each long side; drop the timber box. The pair is
long and narrow, so the stacks may need to sit a little toward the ends; keep both whole inside the
tile.

Previews: `charcoal-kiln-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`,
`-stack`, `-billets`.

### 2. Steelworks — model id `steelworks-brick`, script `tools/blender/build_steelworks.py`

Tile: a rhombus of 4 cells. Built model now: a two-storey brick hall 7.94 × 4.69 m under slate
with two doors, two round brick chimneys (13 m and 11 m), an iron heap and a small domed iron round.

From the spec: a **tall two-storey hall of dark red brick**, the ridge running front to back,
under **dark slate at about 38 degrees** with **iron gutters and downpipes at the corners**. **One
very tall square brick chimney**, about twice the ridge height, rising from the **middle of the
back gable** (`smoke_point` at its top); from the front it stands exactly behind the peak. On the
front gable a **pair of big plank doors under a brick arch, centred**, with **one round window high
in the gable**; a **heap of black coal** left of the doors and a **stack of grey iron bars on timber
chocks** right of them. Right side: **two rows of tall arched windows, four on each floor**; a
**squat round brick furnace with a domed iron hood** against the wall at the back end, an **iron
pipe** from the hood into the wall. Back: the chimney in the middle, **a small arched window either
side of its foot**, the furnace at the left edge.

Slips in the sheet: the side view leaves out the iron bars and draws three windows a floor (keep
the bars and four windows); the side view has the chimney just in front of the back gable (stand
it on the gable).

Built-model change: `front: "gable"` with one pair of doors centred; replace the two round
chimneys with one square chimney on the back gable; replace the iron heap with the coal heap and
the bar stack either side of the doors; move the domed round against the right wall at the back
end as the furnace. A rhombus keeps its upper-left and lower-right lobes, so check the chimney
and the furnace land inside the shape.

Previews: `steelworks-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`,
`-chimney`, `-furnace`.

### 3. Rail depot — model id `rail-depot-brick`, script `tools/blender/build_rail_depot.py`

Tile: a triad of 3 cells. Built model now: a two-storey brick hall 9.4 × 4.22 m under slate with
two doors, a round brick tower with a cone roof, and two iron slabs for rails.

From the spec: a **two-storey goods shed of red brick**, the ridge running front to back, under
**dark slate at about 38 degrees**. On the front gable **one big round-arched opening, centred**,
with a **pair of plank doors folded back**, and a **round window high in the gable**; a **pair of
iron rails on timber sleepers** runs straight out of the opening. Along the whole right long side a
**low timber platform** under a **slate lean-to canopy on timber posts**, with **two plank sliding
doors** onto it. A **timber jib crane with an iron hook on the front end of the platform**. A
**round brick water tower with a cone slate roof, a little taller than the ridge**, at the back end
of the right side; from the front its top shows behind the shed at the right. Back: a **pair of
tall arched plank doors, centred**, a round window high in the gable; the platform, canopy and
tower at the left edge.

Slips in the sheet: the side view leaves out the crane (keep it at the front end); the front view
leaves out the tower behind the shed (keep it); the back view shows the crane at the back end
(keep it only at the front); the back doors are tall and arched (kept as drawn).

Built-model change: `front: "gable"` with the arched opening centred and the rails running out of
it; replace the iron slabs with that track; add the platform, canopy and crane along the right wall
and move the cone-roofed tower to the platform's back end, all inside the triad.

Previews: `rail-depot-front-corner`, `-back-corner`, `-front`, `-right-side`, `-back`,
`-platform`, `-water-tower`.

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
