# Horse: look sheet and spec

![Front, right side and back of the horse](animal-horse.png)

Drawn 27 Dec 2026 with Krea 3 (ElevenLabs), one drawing. The approved [cow](animal-cow.md) sheet
was its reference, for the drawing hand and the layout only. Left to right: front, right side, back.
Drawn with the [donkey](animal-donkey.md), [pig](animal-pig.md), [dog](animal-dog.md) and [chickens](animal-chickens.md).

**Status: approved by the designer, 27 Dec 2026.** Modelled the same day by `tools/blender/monsters/build_horse.py` (7,800 triangles each, about 1 MB).
In the game since the same day as `farm-horse` and, grey-white (`--coat grey`), `farm-horse-grey`: worn by the town's horses, the wagon teams and the horse you ride; feral horses keep the pack's.

## Spec

The spec wins over the sheet. Where the picture slips, the model follows this list.

| Part | What it is |
| --- | --- |
| Who | The farm horse, a sturdy working cob (`data/husbandry.json`, stock `horse`). One body for mares and stallions. The same horse is seen in harness in front of a wagon. |
| Size | 2.1 m nose to rump, 1.45 m at the shoulder (`data/husbandry.json` form). Deep barrel, strong neck with a natural arch, round quarters, solid legs. |
| Coat | Short and smooth. Bay: a warm brown (about #7A5236 base, lighter on the flank, darker in the folds). |
| Dark parts | Mane, forelock, tail and the legs from the knee and hock down, near black (about #2A1F18). The edge on the legs is soft. |
| Head | Long and straight-faced, calm, with a flat cheek and a dark, soft muzzle. |
| Eyes | Dark brown, set into the skull at the sides, under a brow. |
| Ears | Small, upright, turned a little forward. |
| Mane | Falls on the horse's left side of the neck, in heavy locks, with a forelock between the ears. |
| Tail | Full and long, to just below the hock. |
| Legs | Light feathering at the back of the fetlocks, never over the hoof. |
| Hooves | Dark grey-brown, round, not cloven. |
| Second coat | Suggested: the same body painted grey-white with a grey mane and tail, since the game's horses already come in two colours. Not drawn. |
| Not | No bridle, no saddle, no brand. The game puts its own halter, saddle and wagon collar on. |

## Where the drawing slips

1. **Colour**: the coat is drawn a brighter orange. The model's is the quieter brown above.
2. **Eyes**: drawn amber. The model's are dark brown.
3. **Mane**: the three views disagree about which side it falls on. The model's falls on the left.
4. **Belly**: the side view draws a stallion. The model leaves that off, since one body serves both.
