# Bull: look sheet and spec

![Front, right side and back of the bull](animal-bull.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs), one drawing. The approved [cow](animal-cow.md) sheet was
its reference, for the breed, the drawing hand and the layout. Left to right: front, right side, back.

**Status: approved by the designer 26 Dec 2026 and modelled** by `tools/blender/monsters/build_bull.py` (7,800 triangles, 0.96 MB).
The model is staged at `tools/blender/monsters/staged/animal-bull.glb` and waits for the designer's yes. Until then every bull in the game
still wears the pack's `bull`.

## Spec

The spec wins over the sheet. Where the picture slips, the model follows this list.

| Part | What it is |
| --- | --- |
| Who | The farm bull, the cow's mate and the same old, hardy breed (`data/husbandry.json`, stock `cattle`, male). Calm, heavy, sure of himself. |
| Size | 2.1 m nose to rump, 1.3 m at the shoulder, as the cow (`data/husbandry.json` form): he looks bigger by bulk, not length. The crest of the neck stands above the shoulder. |
| Build | The front half clearly heavier than the back: massive neck with a high arched crest, deep wide chest, thick shoulders. Flat muscled back, round thighs, firm belly tucked up behind. Hip bones and ribs do not show. |
| Coat | Short and smooth. The cow's russet brown (about #B47A51 lit, #935A34 base), darkening to deep red-brown (about #6A3A22) over the crest, neck and shoulders. |
| Pale parts | Cream (about #E6D8C2), where the cow has it: the face, throat and chest, belly, inside of the back legs, and the legs from the knee and hock down. Soft, uneven edges. |
| Head | Shorter, broader and blockier than the cow's, wide between the eyes, with a wide square muzzle. Nostrils are real hollows, not paint. Damp pinkish-grey nose. |
| Eyes | Small, dark and calm, set into the skull under a heavy brow. Never standing out from the head. |
| Forehead | A close mat of tight pale curls between the horns, lying on the skull. Not a tuft or a cap. |
| Ears | Brown, furry inside, held out sideways under the horns. |
| Horns | Shorter than the cow's and much thicker at the base, pale (about #DDD0B8) with dark tips: out sideways, then curving forward and a little up. |
| Dewlap | A loose, soft fold from the throat to the chest, deeper than the cow's. |
| Male parts | A small sheath and scrotum, plain and discreet, as in an old livestock breed plate. |
| Tail | Thin and brown, hanging to the hock, ending in a dark brush. |
| Hooves | Dark grey-brown, cloven, a little broader than the cow's. |
| Not | No nose ring, no halter, no brand. The game puts its own halter on new stock. |

## Where the drawing slips

1. **Neck, side view**: the long hair lines read as a mane with an edge behind the ears. The model's is smooth muscle that runs into the head, with a few soft folds.
2. **Colour**: the coat is drawn a brighter orange over warm paper, and the neck barely darker than the rest. The model's is the quieter russet above, with the darker neck.
3. **Horns**: drawn pinkish near the head. The model's are pale all along to the dark tips.
4. **Chest, front view**: the fold under the throat is drawn as a hard ridge. The model's is soft, loose skin.
