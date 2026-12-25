# Baobab: look sheet and spec

![Baobab: in leaf, bare in the dry season, a hand of leaves, the bark](plant-baobab.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs). The orchard card `docs/book/art/tile-orchard.jpg` was
its reference, for the drawing hand only. Left to right: in leaf, bare in the dry season, a hand of leaves, the bark.

**Status: checked against the real plant and built 26 Dec 2026. In the game since 26 Dec 2026, on the designer's standing yes to batches that pass the checks. ([batch log](../batches/plants-3.md)).**

## Spec

The spec wins over the sheet. Where the picture slips, the model follows this list.

| Part | What it is |
| --- | --- |
| Which | `baobab` in `data/flora.json`, form `bottle`. The same model dresses the boab. |
| Size | 22 m, and nearly as wide. |
| Trunk | A bottle for half its height, a quarter as wide as the tree is tall, folded where it meets the ground. |
| Boughs | A few thick crooked limbs, held up like roots. |
| Crown | Tufts of leaf at the ends of the limbs, with sky between. |
| Leaf | A hand of five to seven fingers. |
| Bark | A smooth hide, creased and dimpled, pinkish grey. |
| Colours | Worked out by the game from its own washes, never typed, and pulled a little toward the sheet (`world.flora.sculpted.models`). The pictures are painted in grey. |
| Not | Not a tree with a thick trunk: the bottle is the tree, and the crown is what is left over. |

## How it moves and changes

- **Wind**: Only the leaves move.
- **Seasons**: Bare for the dry season, which is when it looks like itself.
- **Young and felled**: a young one is the same plant small.

## Slips in the drawing

- The bark is drawn pinker than life. The model is greyer.
