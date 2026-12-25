# Blender brief: airships 1. Two airships, a mooring mast and a hangar, and their prints

Batch log `docs/art/batches/airships-1.md`. The designer approved all four look sheets on 25 Dec 2026 (*Build all four*). This job makes the
models and the STLs and then **stops**: nothing goes into the game until the designer has seen the pictures.

Specs: `docs/art/sheets/{pilgrims-patience,sweep-of-vossgard,mooring-mast,airship-hangar}.md`. **The spec wins where the picture slips.**
The designer's rule for vehicles: no less detail than the covered wagon.

## Fit

Metres. A ship's nose faces Blender **-Y** (glTF +Z), Z = 0 is the ground under its skids, and its own right is **-X**. The mast's cup is
at 6.8 m and takes both ships' noses; a moored ship hangs 0.4 m (Sweep) or 0.8 m (Pilgrim) off the ground and swings with the wind, so the mast wants 20 m clear.
Both ships pass the hangar's doors with about half a metre to spare, the Sweep with its oars stowed (75 degrees back).

| | Triangles, under | File, under |
| --- | --- | --- |
| A ship | 13,000 | 1.25 MB |
| Mooring mast | 9,000 | 0.9 MB |
| Hangar (23 m long, walked into) | 15,500 | 1.45 MB |

One 1024 px JPEG atlas each, no blended material, no two faces in one plane.

## Named pieces

Each has its origin on its pivot; empties mark places. The specs' *Moving pieces* rows are the list. Shut the hangar's great doors by turning `door-l` -90 and `door-r` +90 degrees about the upright.

## Commands (from the repository's root, Blender 5.3 as `bpy`)

```bash
python tools/blender/airships/build_pilgrims_patience.py     # and the other three: writes staged/<id>.glb and checks it
python tools/blender/airships/shots.py render && python tools/blender/airships/shots.py sheet
python tools/blender/airships/air_print.py pilgrims-patience sweep-of-vossgard mooring-mast airship-hangar
python tools/blender/airships/air_print.py fit               # the room round a printed ship in the printed hangar
python tools/blender/airships/print_shots.py render && python tools/blender/airships/print_shots.py sheet
```

## Stop here

Staged files stay in `tools/blender/airships/staged/`, never in `docs/world/models/`: a file nothing names there fails `build-animals --check`.
After the designer's yes, the wiring job names them in `data/components.json`, copies them out, and puts the prints on the models page.
