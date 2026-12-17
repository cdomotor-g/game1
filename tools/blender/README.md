# Blender model scripts

Models built from code with Blender, exported as `.glb` for the 3D world.
Each script is plain Python (`bpy`), so a model is a diff, not a binary.

## Run

Blender 5.x, headless. The portable zip needs no installer:
<https://download.blender.org/release/Blender5.3/> (Windows x64 `.zip`).

```bash
blender --background --python tools/blender/build_house.py
# or choose where it goes:
blender --background --python tools/blender/build_house.py -- --out path/to/house.glb
```

It prints `HOUSE_TRIANGLES`, `HOUSE_BYTES` and `HOUSE_OUT`.

## Where things go

| What | Where |
| --- | --- |
| Script | `tools/blender/<name>.py` |
| Shipped model | `docs/world/models/buildings/<id>.glb` (the site serves `docs/`, like `animals/` and `people/`) |

`build_house.py` writes `docs/world/models/buildings/house-timber-thatch.glb`
(about 31 KB, 554 triangles, 5 flat materials).

## Rules for a model

- Metres, standing on Z=0 (Blender), centred on its footprint. The door faces
  Blender -Y, which is +Z in glTF.
- Flat-colour materials only, no textures and no UVs. The game paints its own
  surfaces onto models (see `CLAUDE.md`).
- Keep it light for phones: boxes and prisms, no bevels, no smooth shading.
  The script triangulates itself, so the printed count is the real one.

## Not wired in yet

Nothing in `data/buildings.json` names this file as a `hero`, so the game does
not load it. A building wears a sculpted model through its `hero` field.
