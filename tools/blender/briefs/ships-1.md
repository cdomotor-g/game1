# Blender brief: ships 1. The river barge and the Gullwing, and their prints

Batch log `docs/art/batches/ships-1.md`. The designer picked these two of the six sheets first, on 26 Dec 2026 (*Barge and Gullwing*). This job makes
the models, a light far copy of each and the STLs, and then **stops**: nothing goes into the game until the designer has seen the pictures.

Specs: `docs/art/sheets/{gullwing,river-barge}.md`. **The spec wins where the picture slips.** The designer's rule for vehicles: no less detail
than the covered wagon.

## Fit

Metres. A boat's bow faces Blender **-Y** (glTF +Z) and its port (left) side is **+X**. **Z = 0 is the water**, not the keel: the hull hangs below it.

| | Long | Keel or bottom | Deck | Top | Triangles, under | File, under |
| --- | --- | --- | --- | --- | --- | --- |
| River barge | 11 m | -0.6 | 1.0 | 3.4 | 8,000 | 1.25 MB |
| Gullwing | 14 m, 16.2 with the bowsprit | -1.0 | 0.45 | 10.0 | 13,000 | 1.25 MB |
| Either far copy | the same | the same | the same | the same | 1,500 | in the same file |

One 1024 px JPEG atlas each, no blended material, no two faces in one plane.

## The far copy

`<id>-far` is a second node in the same file, on the same atlas, so it costs nothing to fetch. It carries `extras.far = true`. Whoever shows the model
hides it, or shows it and hides everything else past a distance.

## Named pieces

Each has its origin on its pivot; empties mark places. The specs' *Moving pieces* rows are the list. The sails are set to port, about 8 degrees out;
turn a `sail-*` about its mast (the raked axis is within 4 degrees of upright, so a turn about Z will do) to swing it.

## Commands (from the repository's root, Blender 5.3 as `bpy`)

```bash
python tools/blender/ships/build_river_barge.py      # and build_gullwing.py: writes staged/<id>.glb and checks it
python tools/blender/ships/shots.py render && python tools/blender/ships/shots.py sheet
python tools/blender/ships/ship_print.py river-barge gullwing
```

## Stop here

Staged files stay in `tools/blender/ships/staged/`, never in `docs/world/models/`: a file nothing names there fails `build-animals --check`.
