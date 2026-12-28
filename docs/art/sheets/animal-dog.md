# Dog: look sheet and spec

![Front, right side and back of the dog](animal-dog.png)

Drawn 27 Dec 2026 with Krea 3 (ElevenLabs), one drawing. The approved [cow](animal-cow.md) sheet
was its reference, for the drawing hand and the layout only. Left to right: front, right side, back.
Drawn with the [horse](animal-horse.md), [donkey](animal-donkey.md), [pig](animal-pig.md) and [chickens](animal-chickens.md).

**Status: approved by the designer, 27 Dec 2026.** Modelled the same day by `tools/blender/monsters/build_dog.py` (7,800 triangles each, 0.9 MB).
In the game since the same day as `farm-dog` and, red-brown (`--coat red`), `farm-dog-red`: worn by the town's dogs; sled dogs keep the pack's.
A hero's own dog (P-124, proposed, switched off) is the same dog with a longer, looser coat and a friendlier face: `--shaggy` makes `pet-dog` and `pet-dog-red`.
It was not drawn first. The spec's "a working dog, not a pet" is still the town's dogs.

## Spec

The spec wins over the sheet. Where the picture slips, the model follows this list.

| Part | What it is |
| --- | --- |
| Who | The farm dog, a medium shepherd of no fixed breed (`data/husbandry.json`, stock `dog`). Alert, a working dog, not a pet. |
| Size | 1.0 m nose to rump, 0.58 m at the shoulder (`data/husbandry.json` form). Lean, deep chest, tucked belly. |
| Coat | Shaggy and weatherproof, longest at the neck ruff, the back of the thighs and the tail. Grey-brown (about #6E6658), darker along the back. |
| Pale parts | Cream (about #D8D0C0): chest, belly, the lower legs and paws, the cheeks, and a small spot over each eye. |
| Head | Broad between the ears, a medium muzzle, dark face (about #3A342C), black nose, mouth shut. |
| Eyes | Dark brown, set into the skull, facing forward and a little out. |
| Ears | Set high, the tips folded over forward. |
| Tail | Bushy, carried low, about 0.34 m. |
| Paws | Cream, close-knit toes, dark claws. |
| Second coat | Suggested: the same body in red-brown and cream, since the game's dogs already come in two kinds. Not drawn. |
| Not | No collar, no sled harness. The sled team keeps its own dogs, because their harness was made to fit those bodies. |

## Where the drawing slips

1. **Eyes**: drawn amber. The model's are dark brown.
2. **Size**: drawn taller for its length than the game's dog. The sizes above win.
3. **Ears, back view**: splayed out sideways. The model's sit as in the front and side views.
4. **Belly**: the side view hints at a male dog. The model leaves that off, since one body serves both.
