# Sand pit: look sheet and spec

![Front, right side and back of the sand pit](sand-pit.png)

Drawn 22 Dec 2026 with Krea 3 (ElevenLabs), from a written spec, with the sand pit's own card
(`docs/art/renders/tile-sand-pit.png`) and the approved bakery sheet as the style and layout
references. Left to right: front, right side, back. First drawing.

**Status: approved** (22 Dec 2026, with the built models: "I think they are fine to wire in").

## Spec

The spec wins over the sheet. Where the picture slips, Blender follows this list.

| Part | What it is |
| --- | --- |
| Shape | A small open-fronted tool shed of weathered plank, one storey, the ridge running front to back, with a plank door centred on the front gable. The card has no hut; the shed is added so the building has a room and a door. Everything else is the card's. |
| Roof | Low thatch of pale straw with a bound ridge. No chimney. |
| Pit | Along the right side, a wide shallow pit dug into pale yellow sand, its two walls cut in rough steps, loose sand and pebbles at the foot. |
| Sieve | A timber screening table with wire mesh, a cone of sand on it and a heap of screened sand under it, left of the door; a long-handled spade leaning on it. |
| Walkway | A plank walkway over the pit's near end with a wheelbarrow of sand on it. |
| Front | The door centred; the sieve and heap at the left; the walkway and barrow at the right. |
| Right side | One shuttered window in the middle; the pit along the whole wall. |
| Back | A shuttered window high in the gable; a stack of sacks at the wall's foot; the pit's far end at the left edge. |
| Materials | `timber`, `thatch`, `sand`, `iron` swatches, tinted to the palette once approved. |
| Plot | Keep to the plot (`tools/blender/GUIDE.md`): ground patch no more than 0.8 m past the yard props, every prop inside the tile, a floor meant to stay laid at 5 cm or more. |

## Slips in the sheet (the spec wins)

1. **Right side**: drawn at a three-quarter angle, so the front gable and door show; the pit lies in front of the wall, not along it. Blender takes the side from the spec: the pit runs along the right wall.
2. **Back**: the walkway and barrow show at the left instead of the pit's far end. Blender puts the pit's far end there and keeps the sacks.
3. **Front**: the door is a little left of centre in the drawing: centre it.

## Where the built model differs

The built model is a 9 x 4.2 m straw slab, two heaps and a 3 x 3 m shed-roofed timber hut. Make the hall
a gabled thatched plank shed with `front: "gable"` and the door centred, dig the pit along its right
wall, and add the sieve table with its heap at the front left.
