# Blender brief: batch 5 — the carpenter's shop, the shrine and the weaver's shed

For a fresh Claude Code session on SilverDell with Blender, in the game1 repository
(`cdomotor-g/game1`). Written 18 Dec 2026. Same rules as batches 1 to 4 (farm, well, market;
town hall, bakery, granary; inn, smithy, trading house; brick house, warehouse, guildhall). Push
straight to `main`, no pull request.

## Read first

1. `CLAUDE.md` in the repository root, the parts on buildings ("A building is a solid…").
2. `tools/blender/GUIDE.md`, all of it: door on a gable end, one mesh, two materials at most, one
   1024 px atlas, under 1 MB, `smoke_point` on a chimney, previews.
3. `docs/art/LOOK.md`, *The look sheet is the master*.
4. The three sheets and their specs, all approved by the designer on 18 Dec 2026:
   - `docs/art/sheets/carpenter.png` and `carpenter.md`
   - `docs/art/sheets/shrine.png` and `shrine.md`
   - `docs/art/sheets/weaver.png` and `weaver.md`
5. The three cards drawn from them the same day, all from the front-left:
   `docs/art/renders/tile-carpenter.png`, `tile-shrine.png`, `tile-weaver.png`.
6. The earlier scripts as worked examples: `tools/blender/common.py`, `build_house.py`,
   batch 2's `build_bakery.py` (brick pattern), batch 3's `build_inn.py` (timber frame and
   plaster) and `build_smithy.py` (stone), and batch 4's `build_warehouse.py` (upright boards
   and loft door) and `build_guildhall.py` (leaded windows), if they have landed by then.

## The rules

- **The spec wins.** Each sheet's `.md` has a spec table, a list of slips in the picture, and how
  the built model differs. Where the picture and the spec disagree, follow the spec. Match every
  side of the sheet otherwise: front, long side, back.
- **One building at a time.** Build, export and preview one before you start the next.
- **Fit the built model.** Read each building's `model` in `data/buildings.json` first. The game
  keeps the built model's tile, room and door and fits the Blender model to them
  (`docs/js/world.js` `sculptOf`). Where the built model does not match the sheet (all three
  here, see below), change the built model to match the sheet, as batches 1 to 4 did. Then build
  the Blender model to exactly that size. `node tools/build-models.mjs` must still pass (the STL
  stays on its tile, prints with no supports).
- **All three are single-hex tiles** (1 cell). Keep everything inside the hex: the lean-to, the
  tenter frame, the steps and the path included.
- **One 1024 px atlas per model**, JPEG quality 74. Whole file under 1 MB. Two materials at most.
  No blended (`BLEND`) material. None of these three has thatch, so no straw cutout.
- **Colours and textures from the repo, nothing downloaded.**
  - Palettes: `docs/art/palettes/carpenter.json`, `shrine.json`, `weaver.json` (dark, base,
    light; use the `linear` values in Blender). They were measured on 18 Dec 2026 with
    `tools/blender/sheet_palette.py` from boxes added to `regions.json`; look at the swatch strip
    `<building>.png` beside each one. If a colour looks wrong against the sheet, move its box in
    `regions.json` and run the script again, never edit the JSON by hand.
  - Painted swatches in `docs/art/swatches/` (plaster, timber, stone, tile), tinted to the palette
    base as GUIDE.md says.
  - No brick swatch: reuse batch 2's numpy stretcher-bond brick, coloured from the palette.
- **Weathering you can see at game distance**: damp at the foot of every wall, moss on the north
  roof slope, silvered board ends on the carpenter's shop, soot down from the weaver's stack,
  lichen on the shrine's slabs and steps.
- **Keep low parts low.** Sawhorses, the cartwheel, the stave pile, the offerings and the tenter
  frame never rise past the eaves.
- **Stop for approval before wiring in.** When all three are previewed, push the scripts, the
  `.glb` files and the previews, and stop. Do not add a `hero` or touch `components.json` yet.
- **Never** download a model, texture or font, never bake a texture by hand, and never commit
  anything outside the files named here.

## The three buildings

### 1. Carpenter's shop — model id `carpenter-timber`, script `tools/blender/build_carpenter.py`

Tile: a single hex. Built model now: one timber hall 5.76 × 4.22 m at [0, -0.4] under tile, its
door off-centre on a long wall (`doorAt` -1.32), and a timber box 2.83 × 0.9 × 0.88 m in front.

From the spec: one storey of weathered vertical boards on a low stone plinth, under rust-red clay
tile, gabled, about 38 degrees. **No chimney.** Two broad plank doors **centred on the front
gable**, hung open on strap hinges so the bench and tool rack show inside; a small loft door
above them. A cartwheel leaning by the doors; two sawhorses with a bow saw across them on the
ground in front. Right long side: two shuttered windows, and an open lean-to on posts under its
own tiled slope, with stacked seasoning boards inside. Back gable: one shuttered window, curved
barrel staves about waist high stood against the wall.

Slips in the sheet: a small side door on the long wall (leave it out), the lean-to missing from
both gable views (it stands out past the right wall, so it shows at the side), and the staves
drawn as long poles (they are curved barrel staves).

Built-model change: the hall gets `front: "gable"` with one door centred on the front gable; the
timber box becomes a low lean-to along the right long side (a shed roof at most 45 degrees so it
prints with no supports). Leave the sawhorses and cartwheel to the Blender model.

Previews: `carpenter-front-corner`, `-back-corner`, `-front`, `-long-side`, `-open-doors`,
`-lean-to`, `-staves`.

### 2. Shrine — model id `shrine-canopy`, script `tools/blender/build_shrine.py`

Tile: a single hex. Built model now: a round stone drum at [0, -0.6], radius 2 m, 3 m high,
under a dome, with two trees (4 m high, radius 0.77 m) at [±2.06, 2.06].

From the spec: an open stone canopy on a base of **three stepped courses**: four round columns
with simple capitals and bases carry a **hipped roof of stone slabs**, with a small square finial
block on top. Open on all four sides: no door, no walls, no chimney. Under the canopy a rough
standing stone, taller than a person, rounded at the top, rougher and greyer than the dressed
stone. A shallow terracotta bowl and a tied bundle of green stems sit together on the top step in
front of the stone. A worn earth path leads to the front steps.

Slips in the sheet: the bowl and stems move about from view to view. Follow the spec: together,
on the front of the top step, in front of the stone.

Built-model change: replace the domed drum with the canopy: three square steps (each narrower
than the one below, so no overhang), four round columns, a hipped slab roof (eaves overhang at
most 45 degrees, or a chamfered underside so it prints with no supports), the finial, and the
standing stone inside. The two trees can stay behind it, if they still fit the hex.

Previews: `shrine-front-corner`, `-back-corner`, `-front`, `-side`, `-standing-stone`,
`-offerings`, `-roof-and-finial`.

### 3. Weaver's shed — model id `weaver-stone`, script `tools/blender/build_weaver.py`

Tile: a single hex. Built model now: one 2-storey plaster hall 6 × 4.8 m at [0, 0] under tile.

From the spec: two storeys, **rubble stone below**, pale lime plaster in a dark timber frame
above, under a gabled rust-red clay tile roof. A plank door **centred on the front gable**, up one
stone step, with a small window each side; two windows upstairs and one in the peak. Both long
sides: a **long continuous band of small-paned windows across the upper floor** (light for the
looms) and two small windows below. One red-brick stack with a pot at the **back** gable's peak
(`smoke_point` on it). Beside the right long side, a tenter frame on posts with a length of pale
cloth stretched on it.

Slips in the sheet: the long-side view leaves out the stack. Follow the spec: it rises at the far
(back) end of the ridge.

Built-model change: the hall gets `front: "gable"` with one door centred on it; stone walls for
the ground floor and plaster above (two parts, or the hall's materials, as the kit allows); a
brick chimney box on the back gable; a low tenter-frame box beside the long side.

Previews: `weaver-front-corner`, `-back-corner`, `-front`, `-long-side`, `-window-band`,
`-chimney`, `-tenter-frame`.

## What to report, then stop

For each model: the triangle count, the `.glb` size, the atlas size, the built-model change you
made in `data/buildings.json`, and the preview pictures (attach them, a contact sheet per model is
good, and copy them to the project folder so the designer does not have to go looking). Say
anything in the spec you could not do, and any colour you judged by eye because a measuring script
failed. Then stop and wait for the designer's approval.

## After approval: wire in

1. `docs/world/models/buildings/<model id>.glb` is already there.
2. Add each to `data/components.json` `buildingModel.heroes.models`: `ownLook: true`, `script`,
   `walls` ([gable width, length] in metres, exactly the hall's; for the shrine, the top step) and
   `doorAt` (the shrine has none: use `fit`, as the well and the market do).
3. Name it on the building in `data/buildings.json`: `"hero": "<model id>"`.
4. Run `node tools/validate-data.mjs`, `node tools/build-models.mjs`, `node tools/build-data.mjs`,
   and `node tools/sculpt-proof.mjs <building id>` where Chromium is installed. Look at the
   pictures before you push.
5. Push to `main` and report what changed, with the run summary.
