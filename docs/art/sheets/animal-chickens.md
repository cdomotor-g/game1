# Chickens: look sheet and spec

![Front, right side and back of the hen](animal-chickens.png)

Drawn 27 Dec 2026 with Krea 3 (ElevenLabs), one drawing. The approved [cow](animal-cow.md) sheet
was its reference, for the drawing hand and the layout only. Left to right: front, right side, back.
Drawn with the [horse](animal-horse.md), [donkey](animal-donkey.md), [pig](animal-pig.md) and [dog](animal-dog.md).

**Status: approved by the designer, 27 Dec 2026.** Modelled the same day by `tools/blender/monsters/build_hen.py` (6,000 triangles, 0.6 MB, on a small skeleton of its own).
The model waits in `tools/blender/monsters/staged/animal-hen.glb` for the designer's word before it goes into the game.

## Spec

The spec wins over the sheet. Where the picture slips, the model follows this list.

| Part | What it is |
| --- | --- |
| Who | The farm hen, a plump red-brown layer (`data/husbandry.json`, stock `chickens`). One unit of chickens is three hens, so this one body is seen three times. |
| Size | 0.36 m beak to tail, 0.32 m tall (`data/husbandry.json` form). Full breast, short back, round behind. |
| Feathers | Laid in rows like tiles, small on the neck, larger on the wing. Red-brown (about #B5582A), darker on the belly (about #8C3E1E). |
| Tail | A short, upright fan on the centre line, black at the tips. |
| Comb and wattles | Red (about #B8332B), single, upright and modest. |
| Eyes | Amber with a round black pupil, one on each side of the head. |
| Beak | Short, horn yellow (about #D9A84A). |
| Legs | Thin, scaly and yellow, three toes forward and one back. |
| Skeleton | The game draws its chickens in code today, with no skeleton. The model needs a small one of its own, with idle, walk, run, pecking and death moves. |
| Not | No rooster and no chicks. Neither was asked for. |

## Where the drawing slips

1. **Eyes, front view**: both face forward like an owl's. The model's are on the sides.
2. **Head, back view**: turned to the side. The model's looks straight ahead.
3. **Tail, front view**: off to one side. The model's is on the centre line.
4. **Size**: drawn taller for its length than the game's hen. The sizes above win.
