# Blender brief: vehicles 3. The pump cart, the paddle steamer, the dog sled and The Concordia, and their prints

Batch log `docs/art/batches/vehicles-3.md`. The designer approved all four sheets on 26 Dec 2026 (*Yes, all four*). This job makes the models, a film of each one moving and the STLs, and then
**stops**: nothing goes into the game until the designer has seen the pictures.

Specs: `docs/art/sheets/{hob-and-nob,reed-duchess,nine-and-the-drum,concordia}.md`. **The spec wins where the picture slips.** The designer's rule for vehicles: no less detail than the covered
wagon.

## Fit

Metres. The front faces Blender **-Y** (glTF +Z), the left side is **+X**. **Z = 0** is the top of the rail for the cart, the snow for the sled and the water for the two boats.

| | Triangles, under | File, under | Print |
| --- | --- | --- | --- |
| Hob and Nob | 10,000 | 1 MB | 20 mm to the metre, on a piece of track |
| The Reed Duchess | 13,000, far copy 1,500 | 1.25 MB | 4.175 mm to the metre, in water |
| Nine and the Drum | 10,000, and 1,000 for a dog's harness | 1 MB, harness 0.25 MB | 20 mm to the metre |
| The Concordia | 14,000, far copy 1,500 | 1.25 MB | 4.175 mm to the metre, in water |

One 1024 px JPEG atlas each, no blended material, no two faces in one plane. `<id>-far` is a second node in the same file, with `extras.far = true`.

## How each one moves

- **Hob and Nob.** `beam` rocks 20 degrees about X. The crank turns once a stroke and the wheels twice; `rod` follows both pins. `scene_hob_and_nob.py` has the sums, and `hands-front` and
  `hands-rear` ride on the bars so the pumpers' hands stay on them.
- **The Reed Duchess.** `paddle-left` and `paddle-right` turn about X, each by itself. One turn is 8 m of river.
- **Nine and the Drum.** The dogs are the game's own `animals/husky.glb` at a gallop, one bound to 2.4 m. `dog-harness.glb` is fitted to that model standing still and has to be tied to its skin
  (`scene_nine_and_the_drum.py` copies the weights of the nearest point of the coat). The lines run from its `tug` to the sled's `trace`.
- **The Concordia.** Each bank of fourteen oars is one piece. A stroke is a turn about Y (dip and lift) and a lean along Y that grows away from the ports, so each oar swings about its own port:
  `y' = y - side x sweep x 0.5 x (x - port)`. In three.js set the matrix by hand (`matrixAutoUpdate = false`). One stroke is 9 m. Give one side the stroke backwards and she turns.

## Commands (from the repository's root, Blender 5.3 as `bpy`)

```bash
python tools/blender/vehicles-3/build_hob_and_nob.py        # and build_reed_duchess.py, build_nine_and_the_drum.py, build_concordia.py: staged/<id>.glb, checked
python tools/blender/vehicles-3/show.py hob-and-nob still hero side
python tools/blender/vehicles-3/show.py hob-and-nob film    # frames into $TEMP/film/hob-and-nob
python tools/blender/vehicles-3/print_vehicles.py hob-and-nob
python tools/blender/vehicles-3/contact.py                  # the drawing above, the model below
```

## Stop here

Staged files stay in `tools/blender/vehicles-3/staged/`, never in `docs/world/models/`: a file nothing names there fails `build-animals --check`.
