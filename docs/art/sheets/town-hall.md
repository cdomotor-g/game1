# Town hall: look sheet and spec

![Front gable, long side and back gable of the town hall](town-hall.png)

Drawn 18 Dec 2026 with Krea 3 (ElevenLabs), from the town hall's own tile plate
`docs/art/renders/tile-town-hall.png` as its reference. Left to right: front gable,
long side (the right-hand side), back gable.

**Status: approved by the designer, 18 Dec 2026.** No Blender model yet: the brief is
`tools/blender/briefs/batch-2-town-hall-bakery-granary.md`. The card already matches this sheet.

## Spec

The spec wins over the sheet. Where the picture slips, Blender follows this list.

| Part | What it is |
| --- | --- |
| Shape | A long stone hall of one storey, raised on a row of round stone columns over an open arcade (the market hall beneath). |
| Door | Front gable, centred, at the upper floor. Arched oak plank door under a small gabled slate hood. |
| Stair | An outside stone stair with a low parapet, rising along the left of the front gable to the door. |
| Long sides | Four tall mullioned windows with leaded panes on each long side, evenly spaced, one floor up. |
| Arcade | Round stone columns with simple caps, about six along each long side, two across each gable. Open beneath; a bench or two under it. |
| Back gable | Plain stone, no openings. |
| Chimney | A stone stack rising from the peak of the **back** gable, with two pots. Never on the front gable. |
| Roof | Grey slate, gabled, 35 to 40 degrees, plain gable ends with coped verges. |
| Bell-cote | A small open timber bell-cote with a bell, on the middle of the ridge, with its own slate roof. |
| Ground | Cobbled square; a stone market cross standing in front of the stair. |
| Materials | Swatch `stone` (walls, columns, stair). The roof is slate: no swatch yet, so it takes its base colour from the palette. |

## Slips in the sheet (the spec wins)

1. **Long side**: a small chimney stub shows at the **front** (left) end of the roof and none at the back end. The chimney is on the back gable only.
2. **Long side**: the stair and the door hood are not drawn at the left end; they should show there, end-on.

## Where the built model differs

The built model in `data/buildings.json` (the print, and the screen until a Blender model exists):

1. **Tower**: the built model has a four-storey square tower with a pyramid roof beside the hall. The sheet and the card have no tower, only the bell-cote.
2. **Arcade**: the built hall is two storeys of solid wall; it has no open columns.
3. **Roof**: the built hall has a hip roof; the spec has gables (the door is on a gable).
4. **Door**: the built door is on the ground floor; the spec's is one floor up, reached by the stair.
