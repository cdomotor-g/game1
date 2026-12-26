# Blender brief: vehicles 4. Drebbel's Folly and The Lantern Fish, and their prints

Batch log `docs/art/batches/vehicles-4.md`. The designer approved both sheets on 27 Dec 2026 (*Yes, build both*). This job makes the models, a film of each one moving and the STLs, and then
**stops**: nothing goes into the game until the designer has seen the pictures.

Specs: `docs/art/sheets/{drebbels-folly,lantern-fish}.md`. **The spec wins where the picture slips.** The designer's rule for vehicles: no less detail than the covered wagon.

## Fit

Metres. The bow faces Blender **-Y** (glTF +Z), port is **+X**, **Z = 0** is the water when she is on the surface.

| | Triangles, under | File, under | Print |
| --- | --- | --- | --- |
| Drebbel's Folly | 13,000, far copy 1,500 | 1.25 MB | 4.175 mm to the metre, on her stones |
| The Lantern Fish | 13,000, far copy 1,500 | 1.25 MB | 4.175 mm to the metre, in water |

One 1024 px JPEG atlas each, no blended material. `<id>-far` is a second node in the same file, with `extras.far = true`. No people, smoke, bubbles or foam in the models.

## How each one moves

- **Drebbel's Folly.** Each bank of six oars is one piece. A stroke is a turn about Y (dip and lift, about 38 degrees to clear the water) and a lean along the oars, so every oar swings about its own
  sleeve; `scene_drebbels_folly.py` (`Sub.pose`) has the sums. In three.js set the matrix by hand (`matrixAutoUpdate = false`). One stroke is 4 m. Give one side the stroke backwards and she turns.
  Going down: `hatch` shuts, then from 2.5 m down the corks (`floats`) stay on the water while she sinks on, and `tubes` stretches in Z to reach them (its own length is 0.7245 m). She can go about 3.4 m down.
- **The Lantern Fish.** `propeller` turns about Y. `rudder` turns about Z. `planes-bow` and `planes-stern` turn about X, opposite ways, to go down and up. `lantern` hangs from its hook: take off the
  hull's own pitch and roll, then add a little swing. `hatch` and `funnel-lid` are modelled shut; minus turns open them (105 and 112 degrees). Shut both before the deck is awash.

## Commands (from the repository's root, Blender 5.3 as `bpy`)

```bash
python tools/blender/vehicles-4/build_drebbels_folly.py     # and build_lantern_fish.py: staged/<id>.glb, checked
python tools/blender/vehicles-4/look.py lantern-fish out.png          # a quick turntable
python tools/blender/vehicles-4/show.py lantern-fish still hero under
python tools/blender/vehicles-4/show.py lantern-fish film dive        # frames into $TEMP/film/lantern-fish/dive: shots run, dive, under (the Folly: row, sink, under)
python tools/blender/vehicles-4/print_submarines.py
python tools/blender/vehicles-4/contact.py                  # the drawing above, the model below
```

`depths.py` holds the sea from above (you can see a metre or so down) and from below (sand, weed, fish, light, bubbles).

## Stop here

Passed: the designer said *Both, to drive* on 27 Dec 2026, and copies of both went to `docs/world/models/vehicles/`.

Staged files stay in `tools/blender/vehicles-4/staged/`, never in `docs/world/models/`: a file nothing names there fails `build-animals --check`.
