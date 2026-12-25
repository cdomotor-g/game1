# Stone pine: look sheet and spec

![Stone pine: with its needles, showing its branches, a tuft and a cone, the bark](plant-stone-pine.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs). The orchard card `docs/book/art/tile-orchard.jpg` was
its reference, for the drawing hand only. Left to right: with its needles, showing its branches, a tuft and a cone, the bark.

**Status: checked against the real plant and built 26 Dec 2026. Waiting for the designer's word on the pictures; only `?plants=new` shows it ([batch log](../batches/plants-2.md)).**

## Spec

The spec wins over the sheet. Where the picture slips, the model follows this list.

| Part | What it is |
| --- | --- |
| Which | `stone-pine` in `data/flora.json`, form `umbrella`. The same model dresses the umbrella pine of a Mediterranean shore, and the parana pine. |
| Size | 20 m, drawn about 7 m high in the world. The crown is about nine tenths as wide as the tree is tall. |
| Trunk | Stout, a little crooked, **bare for the lower three fifths**. |
| Boughs | Leave the trunk near one height and spread up and out like the ribs of an umbrella. |
| Crown | A flat dome, thin from top to bottom, bumpy on top and level underneath, with the ribs showing from below. |
| Leaf | Long needles in tufts at the ends of the shoots. |
| Bark | Deep red-brown plates with dark cracks between. |
| Colours | Worked out by the game from its own washes, never typed, and pulled a little toward the sheet (`world.flora.sculpted.models`). The pictures are painted in grey. |
| Not | Not a flat disc and not a mushroom. Not bright green. |

## How it moves and changes

- **Wind**: The whole crown rocks together, slowly.
- **Seasons**: Green all year.
- **Young and felled**: a young one is the same plant small.

## Slips in the drawing

- The green is too bright. The spec wants a dull grey-green.
- The cone looks like a chestnut. No cone is modelled.
- The trunk has knobbly shoulders and the second tree leans. Neither is copied.
