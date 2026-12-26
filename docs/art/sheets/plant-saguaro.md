# Saguaro: look sheet and spec

![Saguaro: the cactus, a second cactus, the flowers, the ribs](plant-saguaro.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs). The orchard card `docs/book/art/tile-orchard.jpg` was
its reference, for the drawing hand only. Left to right: the cactus, a second cactus, the flowers, the ribs.

**Status: checked against the real plant and built 26 Dec 2026. In the game since 26 Dec 2026, on the designer's standing yes to batches that pass the checks ([batch log](../batches/plants-4.md)).**

## Spec

The spec wins over the sheet. Where the picture slips, the model follows this list.

| Part | What it is |
| --- | --- |
| Which | `saguaro` in `data/flora.json`, form `cactus`. No other species wears it. |
| Size | About 12 m. |
| Trunk | One ribbed green column. |
| Boughs | A few thick arms that come out level and turn straight up. |
| Crown | None. |
| Leaf | None: rows of spines along each rib. |
| Bark | Green and pleated, grey at the foot. |
| Colours | Worked out by the game from its own washes, never typed, and pulled a little toward the sheet (`world.flora.sculpted.models`). The pictures are painted in grey. |
| Not | Not a pole with sticks: the arms are nearly as thick as the trunk. |

## How it moves and changes

- **Wind**: Stands still.
- **Seasons**: White flowers crown the tips.
- **Young and felled**: a young one is the same plant small.

## Slips in the drawing

- None that matter: the model follows the drawing closely.
