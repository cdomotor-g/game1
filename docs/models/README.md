# Building models

Every building in the game as a solid. The same model is used in two places:

- **On screen.** The 3D world (`docs/world/`) stands each building up as this model, painted in the house washes and outlined in soot.
- **On the table.** A 3D printer prints the `.stl` in `buildings/` to stand on the building's own tile. The base is the tile's own hexes, so the model sits exactly on the tile.

`proof.html` shows them all on one page.

## Where a model comes from

Nothing here is drawn by hand. Each building lists its **parts** in its own record (`data/buildings.json`, the `model` field): a hall with a roof, a tower, a round kiln, a heap, a tree, a wheel, a fence, rows of vines. How each part is made is `data/components.json buildingModel`: the storey height, the roof pitch, the door and window shapes, and the materials. `docs/js/buildingform.js` turns the parts into solids, and `node tools/build-models.mjs` writes the files.

How big a model is comes from the building's tile, never from the building. The footprint is the tile's cells (`tools/lib/tiles.mjs`), and one cell is `buildingModel.cellM` stage metres on screen and one world hex (16.7 mm) when printed. That is about 2 mm to the metre: a hut stands about 12 mm tall and the town hall about 31 mm.

## Printing with no supports

Every model prints straight off the bed with no supports. This is checked, not hoped for: `build-models` fails a building that breaks any of these rules.

- **Nothing leans out more than 45 degrees over nothing.** Roofs are pitched at 45 degrees and have no eaves. Doors have pointed heads. Windows are diamonds. A water wheel is an octagon standing on a flat side. A tree's crown slopes out of its trunk at 45 degrees.
- **Nothing starts in mid-air.** Every part rests on the bed or on another part. A chimney stands inside its roof, and a bollard stands on its quay.
- **Nothing is thinner than 0.6 mm** once scaled, so fences, posts and crenels survive the nozzle.
- **Nothing leaves the tile.**

Each part is a convex solid. A model is several solids that overlap, and every slicer (PrusaSlicer, Cura, Bambu Studio, Orca) prints them as one piece. A resin printer prints them as they are.

If a building fails, change its parts. Never add supports.

## Later

The models are solid. Going inside a building, which is planned for the digital game, needs hollow models with floors. That is a later step on `ROADMAP.md` step 8.
