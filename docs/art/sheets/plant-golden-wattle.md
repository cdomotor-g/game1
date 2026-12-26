# Golden wattle: look sheet and spec

![Golden wattle: in leaf, bare, a spray, the bark](plant-golden-wattle.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs). The orchard card `docs/book/art/tile-orchard.jpg` was
its reference, for the drawing hand only. Left to right: in leaf, bare, a spray, the bark.

**Status: checked against the real plant and built 26 Dec 2026. In the game since 26 Dec 2026, on the designer's standing yes to batches that pass the checks ([batch log](../batches/plants-4.md)).**

## Spec

The spec wins over the sheet. Where the picture slips, the model follows this list.

| Part | What it is |
| --- | --- |
| Which | `golden-wattle` in `data/flora.json`, form `ovoid`. The same model dresses the Broad-leaved paperbark. |
| Size | 8 m, a small tree or tall bush. |
| Trunk | Short, often several from the ground. |
| Boughs | Thin and climbing. |
| Crown | Loose and rounded, almost to the ground. |
| Leaf | A long flat sickle, not feathery. |
| Bark | Dark grey-brown, fairly smooth. |
| Colours | Worked out by the game from its own washes, never typed, and pulled a little toward the sheet (`world.flora.sculpted.models`). The pictures are painted in grey. |
| Not | Not a feathery acacia: the grown plant has sickle leaves. |

## How it moves and changes

- **Wind**: Light; the whole crown moves.
- **Seasons**: Covered in small gold balls of flower at the end of winter; never bare.
- **Young and felled**: a young one is the same plant small.

## Slips in the drawing

- Flowers ring a hole in the drawn crown, and the bare view keeps its leaves. The model scatters the flowers.
