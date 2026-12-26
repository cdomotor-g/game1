# Stables: look sheet and spec

![Front, right side and back of the stables](stables.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs), from a written spec, with the approved bakery
sheet as the style and layout reference. Left to right: front, right side, back. First drawing.

**Status: approved by the designer, 26 Dec 2026** (*Build all four, brass*), with the rule below. **In the game
since the same day** (*Put all four in*).

## The rule

In the Law (6.6, civic, military and arcane) and in `data/buildings.json` and `data/recipes.json`.

| | |
| --- | --- |
| What it does | Holds four horses or donkeys. Once a round, one cart, wagon or rider that passes through swaps to fresh horses and gets 1 more pace that day. |
| Why build it | A hitched horse already gives 1 more pace. A stable on the road adds another, like the old post roads. |
| Cost | 8 lumber, 2 stone; 10 build points; tier 2. |
| Workers | 2, the ostlers. |
| Tile | 3 hexes, with its yard. |

## Spec

The spec wins over the sheet. Where the picture slips, Blender follows this list.

| Part | What it is |
| --- | --- |
| Shape | One long timber-framed building with a hay loft, its ridge running front to back. |
| Size | 12 m long, 5.5 m wide, 2.6 m to the eaves, 5.6 m to the ridge. First guesses. |
| Walls | Dark oak beams with pale plaster between them, on a low rough stone base. |
| Roof | Steep straw thatch with a thick rounded edge and a bound ridge. No chimney, for the hay's sake. |
| Door | A wide pair of plank wagon doors, centred on the front gable, standing half open on a straw-floored aisle. |
| Front | A square hay hatch in the gable, open and full of hay, under a short beam with an iron pulley and rope; a horseshoe over the doors. |
| Right side | Four stalls in a row, evenly spaced, each with a rust-red half door, its top half open; a long stone trough and a separate hitching rail in front. |
| Back | A small shuttered window high in the gable; a heap of straw with a pitchfork upright in it; a saddle over a short rail. |
| Animals | The horse and the donkey are for the picture. The model's stalls stand empty, so that an empty stable does not look full. |
| Materials | Swatches to be measured once approved (`beams`, `plaster`, `thatch`, `planks`, `stone`, `straw`). |
| Moving pieces | `door-l`, `door-r`. |
| Plot | Keep to the plot (`tools/blender/GUIDE.md`): the ground patch goes no more than 0.8 m past the yard props, every prop stays inside the tile, and a floor meant to stay is laid at 5 cm or more. |

## Slips in the sheet (the spec wins)

1. **Right side**: drawn at a three-quarter angle instead of straight on, with a shut hatch and no wagon doors on the front gable. Blender takes the front from the front view.
2. **Hitching rail**: shrunk to a pipe on the end of the trough. It is a rail of its own, 2 m long.
3. **Hay beam**: the pulley hangs inside the hatch. The beam sticks out over it, so a bale can be hauled up.
