# Kapok: look sheet and spec

![Kapok: in leaf, bare, a spray, the bark](plant-kapok.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs). The orchard card `docs/book/art/tile-orchard.jpg` was
its reference, for the drawing hand only. Left to right: in leaf, bare, a spray, the bark.

**Status: checked against the real plant and built 26 Dec 2026. In the game since 26 Dec 2026, on the designer's standing yes to batches that pass the checks ([batch log](../batches/plants-4.md)).**

## Spec

The spec wins over the sheet. Where the picture slips, the model follows this list.

| Part | What it is |
| --- | --- |
| Which | `kapok` in `data/flora.json`, form `umbrella`. No other species wears it. |
| Size | 45 m, standing clear of the forest. |
| Trunk | A straight column, bare for two thirds of its height, on tall thin plank roots. |
| Boughs | Level, in rows round the trunk like spokes. |
| Crown | Shallow and wide, all at the top. |
| Leaf | A hand of long leaflets, five to nine of them. |
| Bark | Pale grey and smooth, with thorns on young wood. |
| Colours | Worked out by the game from its own washes, never typed, and pulled a little toward the sheet (`world.flora.sculpted.models`). The pictures are painted in grey. |
| Not | Not a baobab: the trunk never bellies. |

## How it moves and changes

- **Wind**: Only the top moves.
- **Seasons**: Drops its leaves in the dry season.
- **Young and felled**: a young one is the same plant small.

## Slips in the drawing

- The plank roots are drawn thicker than the real ones.
