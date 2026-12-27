# Donkey: look sheet and spec

![Front, right side and back of the donkey](animal-donkey.png)

Drawn 27 Dec 2026 with Krea 3 (ElevenLabs), one drawing. The approved [cow](animal-cow.md) sheet
was its reference, for the drawing hand and the layout only. Left to right: front, right side, back.
Drawn with the [horse](animal-horse.md), [pig](animal-pig.md), [dog](animal-dog.md) and [chickens](animal-chickens.md).

**Status: approved by the designer, 27 Dec 2026.** Modelled the same day by `tools/blender/monsters/build_donkey.py` (7,800 triangles, 0.95 MB).
The model waits in `tools/blender/monsters/staged/animal-donkey.glb` for the designer's word before it goes into the game.

## Spec

The spec wins over the sheet. Where the picture slips, the model follows this list.

| Part | What it is |
| --- | --- |
| Who | The farm donkey, a small, patient pack animal (`data/husbandry.json`, stock `donkey`). One body for jennies and jacks. |
| Size | 1.6 m nose to rump, 1.15 m at the shoulder (`data/husbandry.json` form). Round belly, straight back, slim legs, a head large for the body. |
| Coat | Short but a little rough. Grey-brown (about #7C756C). |
| Pale parts | Cream-grey (about #C9C2B6): the muzzle, rings round the eyes, the belly and the inside of the legs. The edges are soft. |
| Dark marks | A dark stripe down the back, crossed by one over the shoulders (about #2E2A26). |
| Head | Long, with a broad straight face and a pale muzzle with dark nostrils. The mouth is level. |
| Eyes | Dark brown, set into the skull at the sides, inside the pale rings. |
| Ears | Very long, upright, dark at the rims and tips, pale and furry inside. |
| Mane | Short, dark, standing up like a brush from the poll to the shoulder. |
| Tail | Thin and grey, ending in a dark tuft at the hock. |
| Hooves | Small, narrow, dark grey, not cloven. |
| Not | No halter, no pack, no blanket. The game puts its own load on. |

## Where the drawing slips

1. **Mouth**: drawn with a slight smile. The model's is level.
2. **Colour**: an orange tint round the eyes, behind the ears and at the edge of the muzzle. The model's is the pale cream-grey above.
3. **Coat**: drawn a little darker and browner than the grey-brown above.
