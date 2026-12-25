# Blender model scripts

Models built from code with Blender, exported as `.glb` for the 3D world.
Each script is plain Python (`bpy` + `numpy`), so a model is a diff, not a binary.
Before making a new one, read [GUIDE.md](GUIDE.md): what the first house taught us.
A person: [characters/README.md](characters/README.md). A creature: [monsters/README.md](monsters/README.md). A vehicle: [vehicles/README.md](vehicles/README.md).

**No Blender on this machine?** `bpy_run.py` runs any of these scripts with only Python and the `bpy` package, so a cloud session can do it.

## Run

Blender 5.x, headless. The portable zip needs no installer:
<https://download.blender.org/release/Blender5.3/> (Windows x64 `.zip`).

```bash
# build and export the model (prints HOUSE_TRIANGLES, HOUSE_BYTES, HOUSE_OUT)
blender --background --python tools/blender/build_house.py
blender --background --python tools/blender/build_house.py -- --out path/to/house.glb --dump-atlas atlas.png

# the hut: blender --background --python tools/blender/build_hut.py
# lit preview renders of the exported GLB -> docs/world/models/buildings/previews/
blender --background --python tools/blender/preview_house.py
blender --background --python tools/blender/preview_house.py -- --samples 16 --scale 0.5 --only close-up   # quick draft
```

## Where things go

| What | Where |
| --- | --- |
| Script | `tools/blender/<name>.py` |
| Shipped model | `docs/world/models/buildings/<id>.glb` (the site serves `docs/`, like `animals/` and `people/`) |
| Preview pictures | `docs/world/models/buildings/previews/` |

## `house-timber-thatch`

Built to its look sheet and spec (`docs/art/sheets/timber-house.png` and `.md`: the sheet is the master, the
spec wins where they differ). Two storeys, three bays along each long side, door on the front gable,
centred, red-painted planks in an oak frame with one low stone threshold, a small leaded three-light window
over it; two shuttered windows below and one above on each long side; one leaded window on the back gable;
a short square stone stack built inside the back gable, centred, showing only above the ridge;
steep golden thatch with a plain ridge; silvered grey-brown oak frame with curved braces at the corners and
beside the door; lime-washed cream infill; a low dressed-stone base. About 5,600 triangles, 530 KB, one mesh,
two materials (`house` atlas + weathering vertex colours, `straw` cutout), and a `smoke_point` marker at the
top of the flue.

## How a model is made

- Metres, standing on Z=0 (Blender), centred on its footprint. The door faces
  Blender -Y, which is +Z in glTF.
- Textures are generated in the script (numpy noise), or read from the painted swatches, into the model's one atlas (1024 px; the house and hut still 512), so there is
  nothing to download or bake. Faces are box-mapped into a tile of the atlas;
  the bottom strip holds a few solid colours (iron, glass, dark).
- Everything is flat-shaded low poly with real bevels; only the ridge is smooth.
- Straw fringes are alpha-cutout cards (MASK, never blended), so there is no transparency to sort on phones.
- The exporter names both images alike and writes generated images as PNG, so `finish_glb` renames them, embeds the atlas as JPEG, sets the straw material to MASK and stores vertex colours as bytes.
- Gotcha: BMesh reuses freed face slots, so never find a primitive's new faces
  by index. The builder marks every face in a custom layer first.

## In the game

The timber house wears it: `data/buildings.json` names it as `timber-house`'s
`hero`, and `data/components.json` `buildingModel.heroes.models` says how to fit it
(`walls`, `doorAt`) and that it keeps its own look (`ownLook`). `?sculpt=off`
draws the built model. `node tools/sculpt-proof.mjs` photographs it in the world.

Making the next one: read [GUIDE.md](GUIDE.md) first.

## `hut-log-thatch` (building id `hut`)

Built to its look sheet and spec (`docs/art/sheets/hut.png` and `.md`). One storey, 4 m wide at the gable and
5 m long, exactly the built hall (`front: "gable"`). Weathered grey-brown round logs with knots, wavy grain and
saddle-notched corners whose round ends show growth rings; both gable ends are logs to the ridge; the door is
a plank door in a squared timber frame, centred, with one flat stone step; one small shuttered window,
centred on the right-hand long side; no openings on the left side or the back; no chimney, one round smoke hole in the
right-hand roof slope near the ridge in the back half; steep golden thatch with a plain ridge; flat field
stones under the corners and along the sill. About 3,500 triangles, 420 KB; `smoke_point` sits above the hole.

For the game (`GUIDE.md`, "Putting it in the game"), once approved:
`components.json` `buildingModel.heroes.models["hut-log-thatch"]` =
`{ownLook: true, script: "tools/blender/build_hut.py", walls: [4.0, 5.0], doorAt: 0}`
and `"hero": "hut-log-thatch"` on the hut in `data/buildings.json`.

Previews: `preview_house.py -- --model hut` writes `hut-*.png` beside the house's.

## `farm-longhouse` (building id `farm`)

Built to its look sheet and spec (`docs/art/sheets/farm.png` and `.md`). One long one-storey longhouse, 11.5 m
long and 4.25 m across the gables (the width the farm tile's waist allows), and nothing else: no chimney, no cart shed.
Vertical weathered oak planks, a low plinth of field stones, a centred rust-red plank door in a squared frame with one
flat stone step on the front gable (planks to the peak, no other opening), a back gable of planks, a left side with one
shuttered window in the front half, and on the right side a pair of wide plank wagon doors with iron strap hinges under
their own small thatched gable with a shuttered window each side. Steep golden thatch with crossed ridge rods.
Textures are the painted swatches tinted to `docs/art/palettes/farm.json` (timber for the planks and frames, thatch, stone for the
plinth); the door reds and the straw cards come straight from the palette. Built with `build_farm.py`; modelled with the ridge along X and turned so the door gable is the front. The shared
`build_house.py` thatch has a `GAP` hook so the wagon gable can break the eave. For the game:
`walls [4.25, 11.5]`, `doorAt 0`, hall `front: "gable"`, turned -90 in its pair tile like the timber house.

## `well-stone` (building id `well`)

Built to its look sheet and spec (`docs/art/sheets/well.png` and `.md`). A round kerb of dressed grey stone in five
courses with a flat coping, two upright square oak posts on it, a small steep shingled gable roof whose ridge runs from
post to post (round log ridge piece), a wooden windlass with rope and a dark iron crank on the right post, a wooden
bucket on the rope, a long stone trough joined on the right (running away along +X) with a little water spilling from its
far end, trodden earth and tufts of grass. About 1,450 triangles, 196 KB. Painted swatches tinted to `well.json`: timber for the posts, shingle for the roof, stone for the
kerb and trough (with the dressed blocks' joints laid over it). The windlass is seen broadside from the front.
For the game: the well is a round part with no room, so the game fits the model's whole box into the built footprint.

## `market-pavilion` (building id `market`)

Built to its look sheet and spec (`docs/art/sheets/market.png` and `.md`). One open square pavilion: four oak posts
on stone pads with curved knee braces, a hipped roof of red-brown clay tiles with hip ridge tiles and a turned finial, a
paving square a little larger than the roof, two plank trestle tables (baskets and crates on one), a balance scale hung
from the front tie beam right of centre, a bronze bell under its left end, a tall pennant pole lashed to the front right
post with a hanging pale pennant, and two grain sacks against the front left post. About 2,100 triangles, 277 KB. Painted swatches tinted to `market.json`: tile for the roof (two rows of tiles a course),
timber for the posts and tables, stone under the paving slabs. The front (scale, bell, pennant) is Blender -Y (glTF +z).

## `cathedral-stone`

`build_cathedral.py`, built to `docs/art/sheets/cathedral.png` and `.md`. Exterior only (the vault, organ cases and bellows room
are not modelled yet). Nave, aisles, transept, apse with ambulatory and three chapels, two west towers with spires, a lantern
tower, flying buttresses, a west rose window and pointed oak door up two steps. About 9,600 triangles, 980 KB, one 1024 px atlas,
one mesh. Door faces Blender -Y. Not wired into the game. `preview_house.py -- --model cathedral` makes its previews.

## Shared code

`common.py` holds what these three share beyond the house: palettes (`palette`, `ratio`), the painted swatches as atlas cells
(`swatch_cell`: area-averaged down to fit, tinted to the palette's `base`), an atlas layout per model, the extra textures (planks,
shingles, clay tiles, paving, earth, rope, wicker, burlap), a ring-of-stone, frustum and curved-brace builder, and the
export (`finish_glb`, vertex colours, optional straw cutout). `preview_house.py -- --model farm|well|market` writes
`farm-*.png`, `well-*.png` and `market-*.png`.
