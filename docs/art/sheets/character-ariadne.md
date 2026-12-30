# Ariadne: look sheet and spec

![Front, right side and back of Ariadne](character-ariadne.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs), from a written spec, with Odysseus's sheet as the style and layout
reference. First drawing. Left to right: front, right side, back.

**Status: approved by the designer, 26 Dec 2026.** Modelled 29 Dec 2026 ("Build Ariadne") and in
the game the same day ("Put her in the game"), as CHR-24 in `data/characters.json`: a hero to choose in free play. That is
before her story: her card's plate is not painted yet (it shows this sheet's front view as a stand-in, `tools/standin-plate.py`), and her numbers and traits are a first draft. She holds the ball of thread,
as drawn; it is a look only, until the Labyrinth's story makes a rule of it.

## Spec

The spec wins over the sheet. Where the picture slips, Blender follows this list.

| Part | What it is |
| --- | --- |
| Who | Princess of Crete, in her twenties. The clever one: the thread is her answer to the maze. |
| Size and build | 1.66 m. On the woman's ranger body (`ranger-woman`). |
| Face and hair | Olive skin, dark eyes, steady. Long black ringlets to the shoulder blades, thin gold band. |
| Bodice | Ochre, plain round neck, sleeves to the elbow edged in slate blue. |
| Sash | Rust red, tied at the front, ends to the knee. |
| Skirt | To the ankle, in **five** flounced tiers from the top: ochre, cream, rust red, cream, slate blue. |
| Pendant | A small gold double axe. |
| Thread | A ball of red thread in her **right** hand, one end hanging. A piece by itself. |
| Feet | Plain leather slippers. |
| Colours | Ochre #A8823E, cream #D8CCB4, rust #8C4A36, slate #5E6E7A, hair #221C1A, gold #B0903C, thread #A8322C. |
| Not | No crown, no weapon. Not the bare-breasted dress of the Knossos figurines. |

Age: established. A good dress worn for a few summers: the dyes a little faded, the cream yellowed, each hem dusty and just
starting to fray. The gold is kept bright. The thread is new. Painted, never shaped.

## How it moves

- **Skirt**: five tiers of one closed skirt, each sewn over the top of the next and moving with it, following the hips and legs.
- **Sash**: the band rides the waist; its two ends lie on the skirt and go where it goes.
- **Ringlets**: turn with her head at the top and lie with her back lower down.
- **Pendant**: rides the bodice on one cord.
- **Thread**: its own piece, `Ariadne_Thread`, riding the right hand. With it left out the hand is empty.

## What there is to reuse

The tiered skirt, long loose ringlets under a thin band, a knotted sash with hanging ends, a pendant on a cord, wide elbow
sleeves with a coloured edge, plain slippers.

## Slips in the drawing

- The pendant's cord is drawn twice in the front view. It is one cord.
- The side view leaves out the thread's hanging end. It is there.
- Small gold earrings are drawn and not in the list above. They are on the model, because the sheet was approved with them.
