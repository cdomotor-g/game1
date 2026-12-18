# Bakery: look sheet and spec

![Front gable, long side and back gable of the bakery](bakery.png)

Drawn 18 Dec 2026 with Krea 3 (ElevenLabs), from the bakery's own tile plate
`docs/art/renders/tile-bakery.png` as its reference. Left to right: front gable,
long side (the right-hand side), back gable. The card puts its door on the long
side under the eave, which the guide does not allow, so the spec moves it to the
front gable.

**Status: approved by the designer, 18 Dec 2026.** The card was redrawn from this sheet
the same day. No Blender model yet: the brief is
`tools/blender/briefs/batch-2-town-hall-bakery-granary.md`.

## Spec

The spec wins over the sheet. Where the picture slips, Blender follows this list.

| Part | What it is |
| --- | --- |
| Shape | A small one-storey brick bakehouse, a round bread oven built onto its back gable, a firewood lean-to on its right side. |
| Door | Front gable, centred. Rust-red plank door in a timber frame, one flat stone step. A wooden baker's peel leans beside it. |
| Front gable | Brick to the peak, a timber beam over the door. No other opening. |
| Right long side | One small shuttered window in the front half. An open timber lean-to under its own low roof along the back half, full of stacked firewood. |
| Left long side | One small shuttered window. |
| Back gable | The bread oven: a round domed brick oven built against the wall, an arched mouth with a stone sill, a band of stone round its middle. |
| Chimney | A small brick chimney with a slate cap, rising from the **back** gable above the oven. Never on the front gable. |
| Roof | Red clay tiles, gabled, 35 to 40 degrees, round ridge tiles, timber bargeboards. |
| Ground | Trodden earth, tufts of grass. |
| Materials | Swatches `tile` (roof), `timber` (frame, lean-to, door); the walls are brick (no swatch yet, base colour from the palette). |

## Slips in the sheet (the spec wins)

1. **Long side**: the bread oven and the chimney are not drawn at the right-hand (back) end; they should show there, side-on.
2. **Long side**: the lean-to runs a little past the back gable; it ends level with it.

## Where the built model differs

1. **Oven**: the built model puts the oven as a low brick dome off the back corner of the tile, not against the back gable.
2. **Lean-to and chimney**: none in the built model.
3. **Walls**: plaster in the built model; the spec has brick.
