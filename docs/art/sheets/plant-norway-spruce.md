# Norway spruce: look sheet and spec

![Norway spruce: in needle, showing its boughs, one bough, the bark](plant-norway-spruce.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs). The orchard card `docs/book/art/tile-orchard.jpg` was
its reference, for the drawing hand only. Left to right: in needle, showing its boughs, one bough, the bark.

**Status: checked against the real plant and built 26 Dec 2026. Waiting for the designer's word on the pictures; only `?plants=new` shows it ([batch log](../batches/plants-2.md)).**

## Spec

The spec wins over the sheet. Where the picture slips, the model follows this list.

| Part | What it is |
| --- | --- |
| Which | `norway-spruce` in `data/flora.json`, form `cone`. The same model dresses all nine firs, spruces, larches and their like. |
| Size | 35 m, drawn about 9 m high in the world. A narrow spire, widest at the foot, about a third as wide as it is tall. |
| Trunk | One, dead straight from the ground to the tip, thin for its height. Boughs start almost at the ground. |
| Boughs | Whorls all the way up, longest at the foot. Each dips from the trunk and turns up at its end, with the side shoots **hanging** from it like a curtain. |
| Crown | Tiers that show as steps down the outline, close together at the foot, with sky between them near the top. |
| Leaf | Short stiff needles all round the shoot. The card is a whole bough seen from the side, and from above, not a twig. |
| Bark | Thin, small, roundish red-brown scales. |
| Colours | Worked out by the game from its own washes, never typed, and pulled a little toward the sheet (`world.flora.sculpted.models`). The pictures are painted in grey. |
| Not | Not a stack of solid cones. Not blue. Not perfectly even. |

## How it moves and changes

- **Wind**: Stiff: the spire sways a little, the boughs hardly.
- **Seasons**: The evergreens keep their needles. The larch and the bald cypress wear the same model, turn, and stand bare in winter.
- **Young and felled**: a young one is the same plant small.

## Slips in the drawing

- The bark patch is drawn as a pine's big plates. The spec's small round scales win.
- The tiers are a little too regular. The model spaces them unevenly.
