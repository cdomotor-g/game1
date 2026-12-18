# Granary: look sheet and spec

![Front gable, long side and back gable of the granary](granary.png)

Drawn 18 Dec 2026 with Krea 3 (ElevenLabs), with the approved farm sheet as its
style reference. The granary's own card was **not** used: it is not in the house
style (a woodcut look, listed in `LOOK-AUDIT.md`). The spec keeps the card's idea, a
timber granary raised on staddle stones. Left to right: front gable, long side
(the right-hand side), back gable. Drawn twice: the first try put a chimney on
the roof, in a different place in each view, and a granary has no fire.

**Status: approved by the designer, 18 Dec 2026.** The card was redrawn from this sheet
the same day. No Blender model yet: the brief is
`tools/blender/briefs/batch-2-town-hall-bakery-granary.md`.

## Spec

The spec wins over the sheet. Where the picture slips, Blender follows this list.

| Part | What it is |
| --- | --- |
| Shape | A long one-storey storehouse of vertical weathered oak boards on a timber sill, raised about knee high on rows of mushroom-shaped staddle stones (stops rats climbing in). |
| Door | Front gable, centred, at floor level. Plank door; a short wooden ladder from the ground. |
| Long sides | Vertical boards between corner posts and one rail; one small slatted vent in the middle. |
| Back gable | Boards, one small slatted vent near the peak. |
| Chimney | None. A granary has no fire. |
| Roof | Steep golden straw thatch, 45 to 50 degrees, thick rounded eaves. The barge boards cross at each gable peak and stick up a hand's width. |
| Staddle stones | Two rows along the long sides under the sill, one about every 1.2 m, plus one under the middle of each gable. |
| Ground | A patch of grass. |
| Materials | Swatches `timber` (boards, frame, ladder), `thatch` (roof), `stone` (staddle stones). |

## Slips in the sheet (the spec wins)

1. **Front gable**: the door is drawn a little low, with the ladder standing in front of the stones; Blender sets the sill on top of the stones and the ladder from the ground to the sill.
2. **Long side**: the thatch over the long wall is drawn thinner than on the gables; it is the same thickness all round.

## Where the built model differs

1. **Body**: the built model is a stone hall with a thatch roof standing on the ground, with two round plaster bins with cone roofs beside it. The spec is one timber store on staddle stones, no bins.
