# Sheep: look sheet and spec

![Front, right side and back of the sheep](animal-sheep.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs), one drawing. The approved Stone Boar sheet
(`monster-stone-boar.png`) was its reference, for the drawing hand and the layout only. Left to right:
front, right side, back. The first farm animal to get a sheet, with the [cow](animal-cow.md).

**Status: approved by the designer, 26 Dec 2026.** Modelled the same day by `tools/blender/monsters/build_sheep.py`; the model waits in `tools/blender/monsters/staged/animal-sheep.glb` for the designer's word before it goes into the game.

## Spec

The spec wins over the sheet. Where the picture slips, the model follows this list.

| Part | What it is |
| --- | --- |
| Who | The farm sheep, a grown ewe (`data/husbandry.json`, stock `sheep`). Calm and sturdy, a little grubby, well kept. |
| Size | 1.3 m nose to rump, 0.75 m at the shoulder (`data/husbandry.json` form). A round barrel of wool on slim legs. |
| Fleece | Dense small curled locks, about a hand deep, all over the body, neck and thighs. Warm cream (about #E8DFCF lit, #D9CDB8 base, #A89A82 between the locks), greyer and a little dirty along the belly. The rounded, lumpy outline is real shape in the model, not only painted. |
| Hem | The wool stops in a soft ragged edge above the knee and hock and along the belly. |
| Head | Smooth, short-haired and dark brown (about #4E3C2E), with a slightly bowed nose, a small pale streak above the nostrils and a dark nose. Amber eyes. No horns. |
| Ears | Dark brown, leaf-shaped, about 0.13 m, held out sideways and a little down. |
| Topknot | A cap of the same wool between the ears, down to the brow. |
| Legs | Slim, smooth, dark brown like the face, bare from the knee and hock down. Small dark cloven hooves. |
| Tail | Woolly, hanging, about 0.25 m, tapering to a point. |
| Not | No bell, no collar, no paint mark. |

## Where the drawing slips

1. **Colour**: face and legs are drawn a mid brown over warm paper. The model's are the darker brown above.
2. **Size**: the drawing stands taller for its length than the game's sheep. The sizes above win.
3. **Mouth**: the front and side views give a slight smile. The model's mouth is a plain, level line.
