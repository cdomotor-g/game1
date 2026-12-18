# Blender model scripts

Models built from code with Blender, exported as `.glb` for the 3D world.
Each script is plain Python (`bpy` + `numpy`), so a model is a diff, not a binary.
Before making a new one, read [GUIDE.md](GUIDE.md): what the first house taught us.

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
- Textures are generated in the script (numpy noise) into one atlas, so there is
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
