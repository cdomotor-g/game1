# Blender brief: batch 4 — the brick house, the warehouse and the guildhall

For a fresh Claude Code session on SilverDell with Blender, in the game1 repository
(`cdomotor-g/game1`). Written 18 Dec 2026. Same rules as batches 1 to 3 (farm, well, market;
town hall, bakery, granary; inn, smithy, trading house). Push straight to `main`, no pull request.

## Read first

1. `CLAUDE.md` in the repository root, the parts on buildings ("A building is a solid…").
2. `tools/blender/GUIDE.md`, all of it: door on a gable end, one mesh, two materials at most, one
   1024 px atlas, under 1 MB, `smoke_point` on a chimney, previews.
3. `docs/art/LOOK.md`, *The look sheet is the master*.
4. The three sheets and their specs, all approved by the designer on 18 Dec 2026:
   - `docs/art/sheets/brick-house.png` and `brick-house.md`
   - `docs/art/sheets/warehouse.png` and `warehouse.md`
   - `docs/art/sheets/guildhall.png` and `guildhall.md`
5. The three cards drawn from them the same day, all from the front-left:
   `docs/art/renders/tile-brick-house.png`, `tile-warehouse.png`, `tile-guildhall.png`.
6. The earlier scripts as worked examples: `tools/blender/common.py`, `build_house.py`,
   batch 2's `build_town_hall.py` and `build_bakery.py` (slate and brick patterns), and batch 3's
   `build_inn.py` (timber frame and plaster) and `build_trading_house.py` (brick under slate, a
   stack on each gable).

## The rules

- **The spec wins.** Each sheet's `.md` has a spec table, a list of slips in the picture, and how
  the built model differs. Where the picture and the spec disagree, follow the spec. Match every
  side of the sheet otherwise: front, long side, back.
- **One building at a time.** Build, export and preview one before you start the next.
- **Fit the built model.** Read each building's `model` in `data/buildings.json` first. The game
  keeps the built model's tile, room and door and fits the Blender model to them
  (`docs/js/world.js` `sculptOf`). Where the built model does not match the sheet (see each
  building below), change the built model to match the sheet, as batches 1 to 3 did: halls with
  `front: "gable"` where the door is on a gable, the sheet's materials, a `turn` where the tile
  needs it. Then build the Blender model to exactly that size. `node tools/build-models.mjs` must
  still pass (the STL stays on its tile, prints with no supports).
- **One 1024 px atlas per model**, JPEG quality 74. Whole file under 1 MB. Two materials at most.
  No blended (`BLEND`) material. None of these three has thatch, so no straw cutout.
- **Colours and textures from the repo, nothing downloaded.**
  - Palettes: `docs/art/palettes/brick-house.json`, `warehouse.json`, `guildhall.json` (dark,
    base, light; use the `linear` values in Blender). They were measured on 18 Dec 2026 with
    `tools/blender/sheet_palette.py` from boxes added to `regions.json`; look at the swatch strip
    `<building>.png` beside each one. If a colour looks wrong against the sheet, move its box in
    `regions.json` and run the script again, never edit the JSON by hand.
  - Painted swatches in `docs/art/swatches/` (plaster, timber, stone, tile), tinted to the palette
    base as GUIDE.md says.
  - No slate or brick swatch: reuse batch 2's numpy patterns (slate courses; stretcher-bond brick
    with lime joints), coloured from the palette.
- **Weathering you can see at game distance**: soot down from each chimney, damp at the foot of the
  walls, moss on the north roof slope, silvered board ends on the warehouse.
- **Keep low parts low.** A porch, a door hood, crates, barrels or a water butt never rise past the
  eaves.
- **Stop for approval before wiring in.** When all three are previewed, push the scripts, the
  `.glb` files and the previews, and stop. Do not add a `hero` or touch `components.json` yet.
- **Never** download a model, texture or font, never bake a texture by hand, and never commit
  anything outside the files named here.

## The three buildings

### 1. Brick house — model id `brick-house-terrace`, script `tools/blender/build_brick_house.py`

Tile: a pair (2 cells). Built model now: one 2-storey brick hall 9.38 × 3.97 m under slate, two
doors, and a brick chimney box high at each end. That already matches the sheet.

From the spec: a long plain two-storey red-brick terrace, two homes under one roof. The street
front is a **long side** (allowed: two storeys, LOOK.md): two slate-blue plank doors, one near each
end of the ground floor, each up one stone step under a small gabled tiled hood on brackets; two
sash windows between the doors; four sash windows upstairs, each above a door or a lower window,
tops in a line. Stone sills and lintels. End gables plain brick with one small window per floor.
A tall brick stack with three clay pots at the peak of **each** end gable, built up the gable wall
(`smoke_point` on both, or one if only one is allowed). None anywhere else. Back: four upper sash
windows, two small ground-floor windows, a wooden water butt. Grey slate roof at 35 to 40 degrees.

Slips in the sheet: the street-front view draws only the left stack, and the back view has five
upper windows and a back door. Follow the spec: two stacks, four windows, no back door.

Built-model change: none needed. Keep the two doors on the long side and the two end stacks.

Previews: `brick-house-front-corner`, `-back-corner`, `-front`, `-gable`, `-doors-and-hoods`,
`-chimneys`, `-back`.

### 2. Warehouse — model id `warehouse-timber`, script `tools/blender/build_warehouse.py`

Tile: a triad (3 cells). Built model now: one 2-storey timber hall 9.34 × 5.42 m under tile with two
doors on a long side, and three crate boxes.

From the spec: a big plain two-storey storehouse of weathered dark upright timber boards on a low
stone plinth, rust-red clay tile gable roof at 35 to 40 degrees, **no chimney**. A wide pair of
plank cart doors centred on the **front** gable, iron strap hinges and a heavy padlock; above them
a smaller plank loading door on the upper floor; above that a stout **hoist beam** sticking
straight out from the peak of the front gable with an iron pulley block and a rope hanging down.
This is what says warehouse. Long sides: small barred windows, four high on the upper floor and
two on the ground floor. Back gable: plain boards, one small barred window high up. By the cart
doors: three crates (one roped) and two barrels.

Slips in the sheet: the long view has three windows on each floor and leaves out the hoist. The
card has three and three too. Follow the spec: four above, two below, and the hoist at the peak.

Built-model change: the hall gets `front: "gable"` with one door (the cart doors) centred on that
gable; add the hoist beam as a small box at the peak (it must still print with no supports: a beam
out from a wall is fine up to 45 degrees of overhang, so give it a sloping strut underneath or
leave it to the Blender model and say so); keep the crates by the cart doors, and add two barrels.

Previews: `warehouse-front-corner`, `-back-corner`, `-front`, `-long-side`, `-cart-doors`,
`-hoist`, `-crates`.

### 3. Guildhall — model id `guildhall-timber`, script `tools/blender/build_guildhall.py`

Tile: a pair (2 cells). Built model now: a 2-storey timber hall 7.03 × 3.83 m under tile with two
doors on a long side, and a 3-storey square timber tower (2.6 m) with a pyramid roof at its east
end.

From the spec: two parts. A two-storey timber-framed hall, dark oak frame with curved braces and
pale lime plaster between, the upper floor jettied a little, on a stone plinth, under rust-red
clay tile at 35 to 40 degrees. A broad oak double door **centred on the front gable**, up three
stone steps, under a small gabled tiled porch on two oak posts. A tall leaded window each side of
the door; two tall leaded windows upstairs; a plain carved board with no lettering between them; a
small round window in the peak. Long sides: three tall leaded windows on each floor, one above the
other. One brick stack through the ridge in the back half of the roof, near the tower
(`smoke_point` on it). Against the **back** gable, centred on it, a square three-storey
timber-framed tower, same frame and plaster, one small leaded window on each floor, a steep tiled
pyramid roof rising well above the hall's ridge, a plain iron arrow weathervane on its point (no
compass letters).

Slips: the sheet's front view shows the tower off to the right behind the ridge, and draws small
compass letters on the vane. The card stands the tower against the back corner of the long side.
Follow the spec: tower centred on the back gable, plain arrow.

Built-model change: the hall gets `front: "gable"` with one door, on the gable away from the tower;
the tower stays where it is, on the hall's axis at the back gable. Add the porch as a low part in
front of the door and the chimney box in the back half of the ridge.

Previews: `guildhall-front-corner`, `-back-corner`, `-front`, `-long-side`, `-porch-and-door`,
`-tower`, `-weathervane`, `-jetty`.

## What to report, then stop

For each model: the triangle count, the `.glb` size, the atlas size, the built-model change you
made in `data/buildings.json`, and the preview pictures (attach them, a contact sheet per model is
good, and copy them to the project folder so the designer does not have to go looking). Say
anything in the spec you could not do, and any colour you judged by eye because a measuring script
failed. Then stop and wait for the designer's approval.

## After approval: wire in

1. `docs/world/models/buildings/<model id>.glb` is already there.
2. Add each to `data/components.json` `buildingModel.heroes.models`: `ownLook: true`, `script`,
   `walls` ([gable width, length] in metres, exactly the hall's) and `doorAt`.
3. Name it on the building in `data/buildings.json`: `"hero": "<model id>"`.
4. Run `node tools/validate-data.mjs`, `node tools/build-models.mjs`, `node tools/build-data.mjs`,
   and `node tools/sculpt-proof.mjs <building id>` where Chromium is installed. Look at the
   pictures before you push.
5. Push to `main` and report what changed, with the run summary.
