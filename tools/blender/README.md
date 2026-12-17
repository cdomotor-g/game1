# Blender model scripts

Models built from code with Blender, exported as `.glb` for the 3D world.
Each script is plain Python (`bpy` + `numpy`), so a model is a diff, not a binary.

## Run

Blender 5.x, headless. The portable zip needs no installer:
<https://download.blender.org/release/Blender5.3/> (Windows x64 `.zip`).

```bash
# build and export the model (prints HOUSE_TRIANGLES, HOUSE_BYTES, HOUSE_OUT)
blender --background --python tools/blender/build_house.py
blender --background --python tools/blender/build_house.py -- --out path/to/house.glb --dump-atlas atlas.png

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

About 5,070 triangles, 580 KB, one mesh, one material, one 512 x 512 atlas
(JPEG inside the GLB, about 25 KB) plus a vertex-colour layer for weathering.
Bevelled beams and stones, layered thatch with a feathered straw-end fringe on
every lip and on the gable edges, a rounded ridge bound with crossed spars and a
slight sag, window frames and shutters, plank door with hinge straps, door
steps, stone chimney with a cap. Weathering (vertex colours, multiplied into the
atlas): ground contact, rising damp and moss at the base of plaster and stone,
soot on the chimney top, silvered timber ends.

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
- Straw fringes are plain triangles (no alpha cards), so there is no transparency to sort on phones.
- Gotcha: BMesh reuses freed face slots, so never find a primitive's new faces
  by index. The builder marks every face in a custom layer first.

## Not wired in yet

Nothing in `data/buildings.json` names this file as a `hero`, so the game does
not load it. A building wears a sculpted model through its `hero` field.

`CLAUDE.md` says sculpted models carry no textures of their own and the game
paints its own surfaces. This house deliberately ships a baked atlas (asked for
by the designer), so wiring it in means deciding whether the page keeps the
atlas or repaints it.
