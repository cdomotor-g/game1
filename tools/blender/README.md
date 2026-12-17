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

About 5,120 triangles, 520 KB, one mesh, two materials, one node marker.

- `house`: 512 x 512 atlas (JPEG, 42 KB) and a vertex-colour weathering layer.
- `straw`: 512 x 128 RGBA cutout (PNG, 8 KB) for the feathered thatch edges.

Bevelled beams and stones, layered thatch whose lips and gable edges carry ragged
straw-tuft cards (about 470 triangles, random width, length, skew and overlap) plus
a few short irregular spikes for depth, a rounded ridge bound with crossed spars and
a slight sag, window frames and shutters, plank door with hinge straps, door steps,
stone chimney with a cap. Weathering (vertex colours): ground contact, rising damp
and moss at the base, heavy soot streaked down from the chimney top, silvered timber
ends.

**What the game must do for the cutout (three.js):** the `straw` material is
`alphaMode: MASK`, `alphaCutoff: 0.5`, `doubleSided: true`. GLTFLoader turns that
into `alphaTest` with no blending, so there is no sorting and no `depthWrite`
change. Leave `transparent` off. The mesh has `COLOR_0` (normalised bytes); the
loader multiplies it in automatically. Nothing to do for the atlas.

**Marker for the game:** an empty node named `smoke_point` sits at the top centre
of the chimney flue (glTF Y-up, model space: about 2.92, 5.33, 0). The game
starts chimney smoke there; no smoke is baked into the model.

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

About 4,440 triangles, 470 KB. Built to the hut's own built model (one hall 5 x 4 m,
one storey, door at x = 0). The door is on the gable end, which is the model's front: it is 4 m wide and
5 m deep, its front wall stands on the hall's front wall and the rest runs behind it. The game scales it by exactly 1.0.
A log hut with notched corner ends, a plank door that does not fit, one unglazed window
with a shutter, a smoke hole in the +X gable (`smoke_point` sits just outside it), a
woodpile, and a patched, soot-stained thatch roof. It reuses the house's atlas generator,
straw cards and thatch roof through `build_house.py`.

For the game (`GUIDE.md`, "Putting it in the game"), once approved:
`components.json` `buildingModel.heroes.models["hut-log-thatch"]` =
`{ownLook: true, script: "tools/blender/build_hut.py", walls: [4.0, 4.0], doorAt: 0}`
and `"hero": "hut-log-thatch"` on the hut in `data/buildings.json`.

Previews: `preview_house.py -- --model hut` writes `hut-*.png` beside the house's.
