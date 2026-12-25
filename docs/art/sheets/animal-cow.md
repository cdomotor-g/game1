# Cow: look sheet and spec

![Front, right side and back of the cow](animal-cow.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs), one drawing. The approved Stone Boar sheet
(`monster-stone-boar.png`) was its reference, for the drawing hand and the layout only. Left to right:
front, right side, back. Drawn with the [sheep](animal-sheep.md).

**Status: approved by the designer, 26 Dec 2026.** Modelled the same day by `tools/blender/monsters/build_cow.py`; the model waits in `tools/blender/monsters/staged/animal-cow.glb` for the designer's word before it goes into the game.

## Spec

The spec wins over the sheet. Where the picture slips, the model follows this list.

| Part | What it is |
| --- | --- |
| Who | The farm cow, a grown milker of an old, hardy breed (`data/husbandry.json`, stock `cattle`, female). Quiet and lived-in. |
| Size | 2.1 m nose to rump, 1.3 m at the shoulder (`data/husbandry.json` form). Deep belly, straight back, square hips. |
| Coat | Short and smooth, lying flat. Russet brown (about #B47A51 lit, #935A34 base, #6E4024 in the folds). |
| Pale parts | Cream (about #E6D8C2): the whole face, the throat and chest, the belly, the inside of the back legs, and all four legs from the knee and hock down. The edge between brown and cream is soft and uneven. |
| Shape | Hip bones and the last ribs just show. Soft folds of skin on the neck, and a light loose fold under the throat down to the chest. |
| Head | Long and broad, cream, with a damp pinkish-grey muzzle, dark gentle eyes, and a short curly tuft of pale hair between the horns. |
| Ears | Brown, wide, furry inside, held out sideways just under the horns. |
| Horns | Two, pale (about #DDD0B8) with dark tips, about 0.3 m: out, then up, the tips turning slightly in. |
| Udder | Small and pink (about #D9A48E), four teats, between the back legs. |
| Tail | Thin and brown, hanging to the hock, ending in a dark brush. |
| Hooves | Dark grey-brown, cloven. |
| Not | No bell, no halter, no brand. The game puts its own halter on new stock. |

## Where the drawing slips

1. **Chest, front view**: the fold under the throat is drawn as a hard ridge. The model's is soft, loose skin.
2. **Colour**: the coat is drawn a brighter orange over warm paper. The model's is the quieter russet above.
3. **Size**: the drawing stands taller for its length than the game's cow. The sizes above win.
