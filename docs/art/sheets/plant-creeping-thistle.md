# Creeping thistle: look sheet and spec

![Creeping thistle: the whole plant, a flower head, a leaf](plant-creeping-thistle.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs). The orchard card `docs/book/art/tile-orchard.jpg` was
its reference, for the drawing hand only. Left to right: the whole plant, a flower head, a leaf.

**Status: checked against the real plant and built 26 Dec 2026. In the game since 26 Dec 2026, on the designer's standing yes to batches that pass the checks. ([batch log](../batches/plants-3.md)).**

## Spec

The spec wins over the sheet. Where the picture slips, the model follows this list.

| Part | What it is |
| --- | --- |
| Which | `creeping-thistle` in `data/flora.json`, form `tuft`. The same model dresses the milk thistle. |
| Size | 1 m. |
| Stems | Several, upright, forking near the top. |
| Leaf | Deeply lobed, every lobe drawn out to a spine, largest at the foot. |
| Flower | A purple brush standing out of a dark scaly cup, one on every fork. |
| Colours | Worked out by the game from its own washes, never typed, and pulled a little toward the sheet (`world.flora.sculpted.models`). The pictures are painted in grey. |
| Not | Not a tuft of grass, and never a single flower on a single stem. |

## How it moves and changes

- **Wind**: Sways from the foot, like the grasses.
- **Seasons**: Dies back with the other weeds.
- **Young and felled**: a young one is the same plant small.

## Slips in the drawing

- The heads are drawn a little large. The model keeps them a little larger than life so they can be seen from standing height.
