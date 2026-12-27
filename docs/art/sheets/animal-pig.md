# Pig: look sheet and spec

![Front, right side and back of the pig](animal-pig.png)

Drawn 27 Dec 2026 with Krea 3 (ElevenLabs), one drawing. The approved [cow](animal-cow.md) sheet
was its reference, for the drawing hand and the layout only. Left to right: front, right side, back.
Drawn with the [horse](animal-horse.md), [donkey](animal-donkey.md), [dog](animal-dog.md) and [chickens](animal-chickens.md).

**Status: approved by the designer, 27 Dec 2026.** Modelled the same day by `tools/blender/monsters/build_pig.py` (7,800 triangles, 0.8 MB).
The model waits in `tools/blender/monsters/staged/animal-pig.glb` for the designer's word before it goes into the game.

## Spec

The spec wins over the sheet. Where the picture slips, the model follows this list.

| Part | What it is |
| --- | --- |
| Who | The farm pig, a grown sow of an old, long-bodied breed (`data/husbandry.json`, stock `pig`). |
| Size | 1.3 m nose to rump, 0.72 m at the shoulder (`data/husbandry.json` form). Long and heavy, low belly, slightly arched back, short legs. |
| Skin | Dusty pink (about #D9A894), darker pink-brown (about #C99582) on the face, belly and in the folds. |
| Bristles | Thin, short and pale all over, so the skin shows through, with a thicker line along the back. |
| Head | Wedge-shaped, with full cheeks and a flat, round, damp pink snout. The mouth is level. |
| Eyes | Small and dark, set into the skull, with pale lashes. |
| Ears | Large and thin, standing up and out with the tips leaning a little forward, as drawn. |
| Teats | Two short rows, small. |
| Tail | Thin, one curl. |
| Trotters | Cloven, grey-brown, with dried mud up to the ankle. |
| Not | No ring, no tag, no spots. |

## Where the drawing slips

1. **Mouth**: drawn with a clear smile. The model's is level.
2. **Colour**: drawn a brighter pink. The model's is the dusty pink above.
3. **Moves**: the skeleton has no eating move, so the pig stands while the others graze, as it does today.
