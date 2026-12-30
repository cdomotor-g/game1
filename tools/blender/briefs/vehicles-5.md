# Blender brief: vehicles 5. The Labyrinth's black-sailed ship, and her print

Batch log `docs/art/batches/vehicles-5.md`. Spec `docs/art/sheets/black-sail-ship.md`: **the spec wins where the picture slips.** This job makes the model, a film of her rowing and the STL, and then
**stops**: nothing goes into the game until the designer has said so.

## Fit

Metres. The bow faces Blender **-Y** (glTF +Z), the left side is **+X**, **Z = 0** is the water. Under 14,000 triangles and 1.25 MB; `black-sail-ship-far` is a second node in the same file, under 1,500.

## How she moves

- **Oars.** `oars-left` and `oars-right` are one piece each, origin at the row of ports. A stroke is a turn about Y (dip and lift) and a lean along Y that grows away from the ports:
  `y' = y + k (x - port)`, as on the Concordia, so in three.js set the matrix by hand (`matrixAutoUpdate = false`). One stroke is 5.6 m of sea. Give one side the stroke backwards and she turns.
- **Steering oar.** `steer` turns about its own shaft: the line from its origin to the empty `steer-axis`. The film uses 24 degrees each way. The helmsman stands at `helm`.
- **Sails.** `sail-black` hangs from the yard and `sail-white` lies on the stern deck. Hide either by itself.

`scene_black_sail_ship.py` has the sums. Its rowers and helmsman are the game's own townsfolk, for pictures only.

## Commands (from the repository's root, Blender 5.3 as `bpy`)

```bash
python tools/blender/black-sail-ship/build_black_sail_ship.py        # staged/black-sail-ship.glb, checked
python tools/blender/black-sail-ship/show.py still hero side
python tools/blender/black-sail-ship/show.py film oars               # and bow, stern: frames into $TEMP/film/black-sail-ship
python tools/blender/black-sail-ship/print_black_sail_ship.py
python tools/blender/black-sail-ship/contact.py                      # the drawing above, the model below
```

## In the game

The designer put her live on 29 Dec 2026, moored to look at. After a rebuild, copy the staged file over `docs/world/models/vehicles/black-sail-ship.glb`. Sailing her is a job of its own: she has no card, and her oars and `steer` wait for it.

`lid` is an unseen sheet under the rail (`vehicleModel.heroes`, `lid`) that keeps the sea out of the picture inside her. Hide it in any render.
