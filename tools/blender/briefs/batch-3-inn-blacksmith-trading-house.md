# Blender brief: batch 3 — the inn, the smithy and the trading house

For a fresh Claude Code session on SilverDell with Blender, in the game1 repository
(`cdomotor-g/game1`). Written 18 Dec 2026. Same rules as batches 1 and 2 (farm, well, market;
town hall, bakery, granary). Push straight to `main`, no pull request.

## Read first

1. `CLAUDE.md` in the repository root, the parts on buildings ("A building is a solid…").
2. `tools/blender/GUIDE.md`, all of it: door on a gable end, one mesh, two materials at most, one
   1024 px atlas, under 1 MB, `smoke_point` on a chimney, previews.
3. `docs/art/LOOK.md`, *The look sheet is the master*.
4. The three sheets and their specs, all approved by the designer on 18 Dec 2026:
   - `docs/art/sheets/inn.png` and `inn.md`
   - `docs/art/sheets/blacksmith.png` and `blacksmith.md`
   - `docs/art/sheets/trading-house.png` and `trading-house.md`
5. The three cards drawn from them the same day, all from the front-left:
   `docs/art/renders/tile-inn.png`, `tile-blacksmith.png`, `tile-trading-house.png`.
6. The earlier scripts as worked examples: `tools/blender/common.py`, `build_house.py`,
   `build_farm.py`, and batch 2's `build_town_hall.py`, `build_bakery.py`, `build_granary.py`
   where they have landed (slate and brick patterns are made there first).

## The rules

- **The spec wins.** Each sheet's `.md` has a spec table, a list of slips in the picture, and how
  the built model differs. Where the picture and the spec disagree, follow the spec. Match every
  side of the sheet otherwise: front, long side, back.
- **One building at a time.** Build, export and preview one before you start the next.
- **Fit the built model.** Read each building's `model` in `data/buildings.json` first. The game
  keeps the built model's tile, room and door and fits the Blender model to them
  (`docs/js/world.js` `sculptOf`). None of the three built models matches its sheet (see each
  building below), so change the built model to match the sheet, as batch 1 did for the farm
  (de4e79c): halls with `front: "gable"` where the door is on a gable, the sheet's materials, a
  `turn` where the tile needs it. Then build the Blender model to exactly that size.
  `node tools/build-models.mjs` must still pass (the STL stays on its tile, prints with no supports).
- **One 1024 px atlas per model**, JPEG quality 74, plus the small straw cutout PNG where there is
  thatch. Whole file under 1 MB. Two materials at most. No blended (`BLEND`) material.
- **Colours and textures from the repo, nothing downloaded.**
  - Palettes: `docs/art/palettes/inn.json`, `blacksmith.json`, `trading-house.json` (dark, base,
    light; use the `linear` values in Blender).
  - Painted swatches in `docs/art/swatches/` (thatch, plaster, timber, stone, shingle, tile),
    tinted to the palette base as GUIDE.md says.
  - No slate or brick swatch: reuse batch 2's numpy patterns (slate courses; stretcher-bond brick
    with lime joints), coloured from the palette.
- **Weathering you can see at game distance**: soot down from a chimney (heavy on the smithy),
  damp at the foot of the walls, moss on the north roof slope, silvered timber ends.
- **Keep low parts low.** A lean-to, a trough, a bench or a yard never rises past the eaves.
- **Stop for approval before wiring in.** When all three are previewed, push the scripts, the
  `.glb` files and the previews, and stop. Do not add a `hero` or touch `components.json` yet.
- **Never** download a model, texture or font, never bake a texture by hand, and never commit
  anything outside the files named here.

## The three buildings

### 1. Inn — model id `inn-timber`, script `tools/blender/build_inn.py`

Tile: a pair (2 cells). Built model now: a 2-storey plaster hall 6.27 × 4.22 m with thatch and its
door on the long side (`doorAt` -1.76), a separate shed-roofed timber stable hall, a timber trough.
No chimney.

From the spec: a two-storey timber-framed house, dark oak frame with pale plaster panels, on a low
stone plinth. Steep golden thatch, 45 to 50 degrees, with a patterned ridge (straw cutout cards on
the eaves). Plank door centred on the **front** gable, a blank hanging sign on an iron bracket over
it and a bench beside it. Three windows down and three up on each long side, small leaded panes.
A stable lean-to over the back half of the **right** long side: open timber front, thatched, its
roof well under the main eaves, a plank trough in front. A tall stone chimney against the **back**
gable, standing clear above the ridge (`smoke_point` at its top).

Slip in the card: the chimney rises out of the back roof slope, with a small window at its foot.
Follow the spec: the chimney stands against the back gable wall, from the ground up.

Built-model change: one 2-storey hall with `front: "gable"` and the stable as a lean-to (or a low
hall) on the right long side, its roof below the main eaves; keep the trough.

Previews: `inn-front-corner`, `-back-corner`, `-front`, `-right-side`, `-door-and-sign`,
`-stable`, `-chimney`, `-thatch-ridge`.

### 2. Smithy — model id `smithy-stone`, script `tools/blender/build_smithy.py`

Tile: a pair (2 cells). Built model now: a stone hall 4.89 × 3.46 m with slate and its door on the
long side (`doorAt` -1.43), a chimney box near the front, an iron anvil box in the yard, a fence and
an iron heap.

From the spec: one storey of rubble stone with dressed quoins, grey slate gable roof at 35 to 40
degrees. Wide double plank doors centred on the **front** gable, standing open on the glow of the
forge inside (an emissive-looking ember colour painted in the atlas, not a light), horseshoes nailed
by them, an anvil on a wooden block just outside. Two shuttered windows on the right long side, one
on the left. A broad stone chimney breast built against the **back** gable, rising above the ridge,
heavily sooted (`smoke_point` at its top). A low fenced yard on the right with a pile of scrap iron
and a plank quench trough.

The sheet and card were redrawn on 18 Dec 2026 after the designer said the first card's roof and
chimney looked wrong (that card broke the far end of the roof into a second slope round the
chimney). The roof is ONE gable with one straight ridge, the same height end to end, both slopes
unbroken. The chimney is the broad breast on the outside of the back gable, from the ground up,
narrowing to a capped stack above the ridge: the back view of the sheet is right, and the long view
still draws the stack on the ridge, which is a slip. Nothing touches the roof slopes.

Note from the card: the yard is drawn on the near (left) long side and the anvil sits low at the
front corner. Follow the spec: yard on the right. Keep the anvil small and low.

Built-model change: one hall with `front: "gable"`; move the chimney box to the back gable; anvil
by the front doors; fence, scrap heap and a trough on the right.

Previews: `smithy-front-corner`, `-back-corner`, `-front`, `-right-side`, `-forge-doors`,
`-chimney`, `-yard`.

### 3. Trading house — model id `trading-house-brick`, script `tools/blender/build_trading_house.py`

Tile: a pair (2 cells). Built model now: one 3-storey stone hall 9.4 × 4.2 m with a hip tile roof
and two doors. The sheet has none of that.

From the spec: two storeys of red brick with stone quoins and a stone string course between the
floors, grey slate gable roof. A brick chimney with two pots on **each** gable peak
(`smoke_point` on both, or the back one if only one is allowed). The street front is a **long
side** (allowed: two storeys, LOOK.md): a panelled door at the left with a stone surround and three
stone steps; a round-arched carriage passage through the middle; a shuttered bay window to the
right; three sash windows above. Outside: bales, a strong chest and a beam scale on cobbles.

Built-model change: one 2-storey brick hall with a gable roof, one door, and the arch as a gap in
the ground floor if `build-models` allows it (it must still print with no supports: an arch is
fine, a flat lintel over a wide gap is not). If it does not, leave the arch to the Blender model
and say so.

Previews: `trading-house-front-corner`, `-back-corner`, `-front`, `-gable`, `-door-and-steps`,
`-arch`, `-bay`, `-chimneys`.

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
