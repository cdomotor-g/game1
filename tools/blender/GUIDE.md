# Making a building in Blender: the guide

How to make the next building model for the 3D world, written from what the
thatched timber house (`build_house.py`, December 2026) taught us over seven
rounds. `README.md` beside this file says how to run the scripts; this says how
to do the job well.

## Before you start

A **vehicle** follows this guide too, except that it is a few named pieces that turn
(wheels, front axle, pole), not one mesh: `tools/blender/vehicles/README.md`.

A **person** does not follow this guide: `tools/blender/characters/README.md`.

**Choose its age before you paint it**: anything established looks weathered, never factory new (`WEATHERING.md`).

0. **The look sheet is the master.** Start from the building's approved look sheet and
   spec in `docs/art/sheets/<building>.png` and `.md`: front, side and back, drawn in the
   card style. Match every side of it, and where the picture and the spec disagree, follow
   the spec. No approved sheet yet means the building is not ready to model: ask for one
   (`docs/art/LOOK.md`, *The look sheet is the master*).
1. **One building at a time.** The designer looks at each one and approves it
   before the next is started. Do not batch.
2. **Read the building's built model first.** `data/buildings.json` gives every
   building a `model` (its parts, sizes, storeys and door). Build the Blender
   model to **that** footprint, storey count and door position. The game keeps
   the built model's tile, door and room, and fits the Blender one to them
   (`docs/js/world.js` `sculptOf`):
   - it is scaled to the depth of the hall the door is in, never wider than it;
   - its front wall goes on the hall's front wall;
   - it is slid along the front so its door is as near the built door as the hall allows.

   The timber house was modelled at hut size (5 x 4 m, one storey, door in the
   middle) against a built hall of 9.34 x 4.25 m, two storeys, door 2.4 m left
   of centre. So in the game it stands on one half of its plot with its door
   0.4 m off the built door. Measure first and that cannot happen.

   **The rule: the model's walls are the hall's size.** Before modelling, write down
   the hall the door is in (`node tools/build-models.mjs` prints every room's size,
   and `docs/models/buildings/index.js` keeps it) and give the model's `walls` in
   `data/components.json buildingModel.heroes.models` exactly that [width, depth].
   If the look sheet wants another shape, change the built model first, then build
   to it. `node tools/build-models.mjs` **fails** a model whose walls, fitted, fill
   less than `heroes.fillMin` (97%) of the hall either way, and says how much it
   fills, so a short or narrow model cannot be wired in. Put the hall's size and
   door at the top of every brief (`briefs/TEMPLATE.md`).
3. **Budget:** a few thousand triangles (the house is about 5,100) and **under
   1 MB a file** (a model with a 1024 px atlas comes to 0.3 to 0.8 MB). Phones load these.

## What makes it look right

Each of these was a round of feedback. Get them right the first time.

| Lesson | What to do |
| --- | --- |
| Blocky boxes with flat colour look like a placeholder (round 1). | Bevel beams and stones. Generate textures in the script (wood, plaster, thatch, stone) into the model's one 1024 px atlas (the house and hut still have 512). Add the small things: shutters, a plank door with hinge straps, door steps, a chimney cap. |
| A thatch edge of plain triangles reads as "zigzag scissors". | Use **cutout straw cards**: a second material with an RGBA PNG, `alphaMode: MASK`, cutoff 0.5, double sided. Vary each card's width, length, skew and overlap. A few short irregular spikes add depth. |
| Weathering that is right up close is invisible at game distance. | Make soot, damp and moss **clearly** visible. Streak soot down from the chimney top, darken the base with damp, silver the timber ends. Vertex colours carry it, so it costs no texture. |
| New straw cards on an old roof look like trim. | Use the same palette for the cards and the roof, mixing in old dark strands and sun-bleached ones on both, so the edge reads as the same thatch, weathered. |
| Hard seams where the cards meet the roof, and stripes on the ridge. | Step the thatch courses in shallow, even steps and hang each card from the lip corner so it drapes over the step. Run the ridge texture **along** the ridge. Check every ridge and lip close up. |
| A colour measured by script can fail on SilverDell. | It did once. If the measuring script fails, judge the colour match by eye from the previews and say so. |

## Rules for the file

- **Doors go on a gable end, never under a low eave.** The model's front (glTF +z) is its gable end, centred, so the ridge runs front to back. The built hall says the same with `front: "gable"` in `data/buildings.json` (ridge to the front, windows on the long walls); where its tile needs the long side along x, turn the part (`turn: -90`) and the world swings the building so the door faces the path. A model is centred on its footprint and `walls` is [gable width, length], exactly the hall's size.
- **Keep to the plot.** A model's flat ground patch (the earth, cobbles or grass under it, drawn for the previews) goes **no more than 0.8 m past its walls**, and every prop (stair, hoist, yard wall, fence, tenter frame, lean-to) stays **inside the plot**: the hall's own tile, as `node tools/tile-envelope.mjs <id>` and `node tools/build-models.mjs` show it. The game fits the model by its `walls`, never by its whole box, and when a model loads it trims any flat ground patch past walls + 0.8 m (`docs/js/world.js` `trimGround`) so a patch cannot spill onto a neighbour; `node tools/sculpt-proof.mjs <id>` checks the walls' footprint and that no flat ground is left past the margin. The patch is flat, up-facing and lower than 4 cm: **a floor that is meant to stay (a yard, a garden's soil, a path) is laid higher, at 5 cm or more**, or the trim removes it.
- Metres. Standing on Z=0 in Blender, centred on its footprint. The door faces
  Blender -Y, which is glTF +Z, the game's front.
- One mesh. Two materials at most: the atlas material (`house`: JPEG atlas plus
  vertex colours) and the cutout (`straw`: PNG, MASK). Never a blended
  (`BLEND`) material: it has to be sorted and flickers on phones.
- Textures are generated in the script with numpy, or read from the repo's own
  painted swatches and palettes (below). Nothing is downloaded and nothing is
  baked by hand, so the model is a diff, not a binary.
- `finish_glb` fixes what the exporter gets wrong: the cutout set to MASK and
  double sided, the atlas embedded as JPEG (the exporter writes PNG, ten times
  the size), vertex colours stored as bytes.
- A chimney gets an empty node named `smoke_point` at the top centre of the
  flue. The game puts its smoke there; never bake smoke into the model.
- BMesh reuses freed face slots: mark every face in a custom layer, never find
  new faces by index.

## Colours and swatches from the look sheet

The approved look sheet is the master, so read its colours and its painting
instead of guessing them. Both live in the repo; read them from there.

- **Palette:** `docs/art/palettes/<building>.json`, one per approved sheet
  (`timber-house`, `hut`, `well`, `market`, `farm`).
  - Each material (thatch, plaster, timber, logs, stone, shingle, tile, ground...) has a
    `dark`, `base` and `light` colour.
  - Each colour is given as `hex`, as `srgb` (0 to 1) and as `linear`.
  - Blender colour sockets and vertex colours take **linear** values.
  - Use `base` for the material's colour, `dark` for soot, damp and the
    hatching, and `light` for sun-bleached ends and worn edges.
  - `<building>.png` beside each file shows the swatches to check by eye.
- **Re-reading a sheet:** `python3 tools/blender/sheet_palette.py [building...]`.
  It samples the boxes in `docs/art/palettes/regions.json` and ignores the
  paper. When a sheet is redrawn, move its boxes and run it again.
- **Painted swatches:** `docs/art/swatches/` holds twenty-one square textures in
  the card style. For buildings: thatch, plaster, timber, stone, shingle,
  tile, rock, clay, sand and iron repeat with no join, and endgrain is one log
  end to lay on each round cut face (its README says how). For monsters: fur,
  embers, bone, hide, boulder, moss, armour, troll-skin and scales. For vehicles: canvas.
  - Use a swatch for every material that has one. A material with no swatch
    made flat in code comes out flatter than its sheet; if a building needs a
    material none of them covers, say so in the report rather than
    faking it.
  - Use one for a material's pattern in place of a numpy pattern.
  - Tint it to the building's palette: multiply by `base` over the swatch's
    average colour, which is listed in its README.
  - **The atlas rule: one atlas per model, 1024 px square** (the designer's
    rule, 18 Dec 2026, so the painted lines stay crisp). Every material of the
    model is a cell of that one image, plus the straw cutout's own small PNG.
    The older house and hut still carry 512 px atlases; rebuild them at 1024
    when they are next touched. `common.layout` lays the cells out on a 512 grid
    and scales them to the atlas for you.
  - A swatch packed into the atlas does not repeat, so size each cell for the
    face it covers. If a material has to repeat across a long wall or roof, say
    so in the report and ask the designer before adding a second atlas.
  - The atlas is saved as a JPEG at quality 74; say the file size in the
    report.
  - A new swatch must pass the offset test. `tools/blender/swatch_tile.py`
    fixes a join.
  - **A new swatch is drawn before the model, not during it.** When a building
    or monster needs a material that no swatch covers, the swatch is made first
    (Krea 3, 1:1, 1K, no reference picture, the shared text in
    `.claude/skills/art-pipeline/prompts.md`, *Swatch*), run through `swatch_tile.py`, checked
    four copies edge to edge, added to the README with its average colour, and
    shown to the designer on a strip. Only then does the Blender work use it.
  - **A swatch-textured model is checked against its sheet for lightness, not
    just colour.** Painted swatches come out pale; before the previews go to the
    designer, set the model's front-corner render beside its look sheet and
    darken until the two match, and keep anything that glows on an emissive map
    strong enough to read as a glow.

## Previews: what the designer looks at

Run `preview_house.py` (or the new building's own preview script) and commit
the pictures to `docs/world/models/buildings/previews/`:

- `front-corner`, `back-corner`, `front-slope`, `close-up` and `thatch-edge`
  (or the building's own detail);
- **one close-up for each fix asked for**, so each piece of feedback can be
  seen to be done.

Report the triangle count and file size with them.

## Putting it in the game

1. Write the file to `docs/world/models/buildings/<model id>.glb`.
2. Add the model to `data/components.json` `buildingModel.heroes.models`:
   `ownLook: true`, `script` (the Blender script), `walls` ([width, depth] of
   its walls in metres) and `doorAt` (its door's x).
3. Name it on the building in `data/buildings.json` as `"hero": "<model id>"`.
4. Run `node tools/validate-data.mjs` and `node tools/build-data.mjs`, then
   `node tools/sculpt-proof.mjs <building id>` where a Chromium is installed:
   it photographs the building in the world, with `?sculpt=off` beside it and
   on a phone, and checks it keeps its textures, its cutout is alpha tested and
   it stands on its plot. Look at the pictures before you push.

The game keeps our own Blender models' textures and materials as they are
(`ownLook`); only a CC0 pack's model is repainted with the game's surfaces.
The cutout loads as an alpha test with no blending, so nothing needs sorting.
`?sculpt=off` still draws the built model, which also stays the interior and the
fallback. The 3D print is made from this Blender model, below.

## The printable STL: a required part of every building

**A building is not finished until its STL is made from its Blender model.** The
job has two more steps after the previews:

1. **Make it.** `blender --background --python tools/blender/print_solid.py -- <building id> --report docs/models/buildings/blender/<id>.report.json`
   (the notes at the top of the script say what it does). It stands the model on the
   tile's own base, drops what cannot print, thickens what is too thin, leans every
   overhang no more than 45 degrees and writes
   `docs/models/buildings/blender/<id>.stl`. **It must pass its own checks**: the last
   line, `PRINT_REPORT`, says `ok` (one watertight piece, nothing off the tile,
   nothing in mid-air, on the bed). A building that fails is not done.
2. **Look at it.** `print_sheet.py` and `print_sheet_compose.py` make
   `docs/models/buildings/blender/<id>-sheet.jpg`: the **game model, the old STL, the
   new STL, and a close-up of anything special** (a stair, an arcade, the roof edge, the
   name under the base). Look at every panel yourself before the designer does.

**Say when the building needs its own `OVERRIDES` entry** in `print_solid.py` (keyed by
the model's id; the town hall's is the worked example). It needs one for a **long
outside stair**, an **open undercroft or arcade** under a floor, eaves or galleries that
stand out past the walls, or a building on stilts or piers: things no rule can read off
a mesh. Say in the report which it has and why, or that it needs none. Plan for it while
modelling: a stair up the outside wall or a hall on posts is cheaper to model solid than
to rescue afterwards.

At the designer's yes the new STL is moved over `docs/models/buildings/<id>.stl` and
`node tools/build-models.mjs` keeps it (it never overwrites a file made from a Blender
model, and `--check` never calls it stale). **Interiors never go into an STL.**

## Cost

The house took about 2% of a week's allowance over its seven rounds. Planning
from the built model's size and getting the lessons above right in the first
round should bring the next one down. The STL step adds one run of `print_solid.py`
(the town hall's took about 95 seconds) and its sheet, more if the building needs an
`OVERRIDES` entry worked out.
