# Bakery: look sheet and spec

![Front gable, long side and back gable of the bakery](bakery.png)

Drawn 18 Dec 2026 with Krea 3 (ElevenLabs), from the bakery's own tile plate
`docs/art/renders/tile-bakery.png` as its reference, then redrawn the same day
with the oven brought down to the ground: on the first sheet and card it sat
high against the gable, and the card showed its mouth above the roofline. Left to right: front gable,
long side (the right-hand side), back gable. The card puts its door on the long
side under the eave, which the guide does not allow, so the spec moves it to the
front gable.

**Status: waiting for the designer's approval of the redraw (18 Dec 2026).** The first
sheet was approved, but its oven came out on the card above the roofline, so the oven is
now a low dome on the ground. The card was redrawn from this sheet. No Blender model yet:
the brief is `tools/blender/briefs/batch-2-town-hall-bakery-granary.md`.

## Spec

The spec wins over the sheet. Where the picture slips, Blender follows this list.

| Part | What it is |
| --- | --- |
| Shape | A small one-storey brick bakehouse, a low round bread oven on the ground against its back gable, a firewood lean-to on its right side. |
| Door | Front gable, centred. Rust-red plank door in a timber frame, one flat stone step. A wooden baker's peel leans beside it. |
| Front gable | Brick to the peak, a timber beam over the door. No other opening. |
| Right long side | One small shuttered window in the front half. An open timber lean-to along the back half, the main roof's eave carried out over it on timber posts, full of stacked firewood. |
| Left long side | One small shuttered window. |
| Back gable | The bread oven: a squat domed brick oven on a low stone base, on the ground against the wall, centred on it. **It stays low**: the whole oven is lower than the eaves, never on or above the roof. Its arched mouth faces out from the back gable at waist height (about 0.9 m), over a stone sill; a band of stone round the dome. |
| Chimney | A small brick chimney with a slate cap on the peak of the **back** gable, above the oven (the oven's flue runs up inside the wall). Never on the front gable. |
| Roof | Red clay tiles, gabled, 35 to 40 degrees, round ridge tiles, timber bargeboards. |
| Ground | Trodden earth, tufts of grass. |
| Materials | Swatches `tile` (roof), `timber` (frame, lean-to, door); the walls are brick (no swatch yet, base colour from the palette). |

## Slips in the sheet (the spec wins)

1. **Long side**: the chimney on the back gable is not drawn.
2. **Long side**: the oven's mouth is drawn facing sideways; it faces out from the back gable, as the back view shows.
3. **Back gable**: the lean-to does not show at the side.

## Where the built model differs

1. **Oven**: the built model puts the oven as a low brick dome off the back corner of the tile, not centred on the back gable.
2. **Lean-to and chimney**: none in the built model.
3. **Walls**: plaster in the built model; the spec has brick.
