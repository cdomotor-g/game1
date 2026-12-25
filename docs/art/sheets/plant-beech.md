# Beech: look sheet and spec

![Beech: in leaf, bare, a spray, the bark](plant-beech.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs). The orchard card `docs/book/art/tile-orchard.jpg` was
its reference, for the drawing hand only. Left to right: in leaf, bare, a spray, the bark.

**Status: checked against the real plant and built 26 Dec 2026. In the game since 26 Dec 2026, on the designer's standing yes to batches that pass the checks. ([batch log](../batches/plants-3.md)).**

## Spec

The spec wins over the sheet. Where the picture slips, the model follows this list.

| Part | What it is |
| --- | --- |
| Which | `beech` in `data/flora.json`, form `ovoid`. The same model dresses the tall woodland trees: ash, alder, maple, poplar, teak, sal, banj oak, southern beech and yellowwood. |
| Size | 30 m, and about two thirds as wide. |
| Trunk | Straight, smooth and bare for the lower quarter, then several steep leaders side by side. |
| Boughs | Leave the leaders almost level, and lie in shelves. |
| Crown | An egg, widest a third of the way up, with dark gaps between the shelves. |
| Leaf | Oval and pointed, in two flat ranks along a zigzag twig. |
| Bark | Smooth silver grey, with fine rings across it and an eye where a bough was lost. |
| Colours | Worked out by the game from its own washes, never typed, and pulled a little toward the sheet (`world.flora.sculpted.models`). The pictures are painted in grey. |
| Not | Not a ball on a stick, and never rough bark. |

## How it moves and changes

- **Wind**: The shelves lift and settle; the trunk stands still.
- **Seasons**: Turns and drops its leaves, and the leaders show. The evergreens that wear it keep theirs.
- **Young and felled**: a young one is the same plant small.

## Slips in the drawing

- The leaves are drawn a brighter green than life. The model takes the middle green of the species.
