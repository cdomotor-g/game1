# Athena, as old Mentor: look sheet and spec

![Front, right side and back of Athena as old Mentor](character-athena-mentor.png)

Drawn 25 Dec 2026 with Krea 3 (ElevenLabs), from her own card plate
`docs/book/art/character-chr-21.jpg` as its reference (LOOK.md: a thing with an approved card
takes its card as the sheet's reference). Left to right: front, right side, back. One of two
sheets for the same hero; the other is [Athena as herself](character-athena-herself.md), and
the designer picks one.

**Status: approved by the designer, 25 December 2026** ("Can we do both? That would allow the play to change between the two"). Both sheets were approved together; Mentor is modelled first.

## Spec

The spec wins over the sheet. Where the picture slips, Blender follows this list.

| Part | What it is |
| --- | --- |
| Who | Athena (CHR-21) in the disguise her card draws: Mentor, an old man of Ithaca. From the neck down he is entirely an old islander; the eyes are hers. |
| Size and build | 1.78 m, a hand taller than an ordinary human figure in the game (1.7 m). Lean, wide-shouldered, straight-backed: no stoop, no old man's shuffle. On the man's ranger body (`ranger-man`), like Corin. |
| Face | Weathered brown skin, deep lines across the brow and round the eyes, a strong nose, a kindly mouth. **The eyes are grey, clear and young**, the one thing that gives her away. |
| Hair | Wild wavy grey hair to the collar, thin and high at the forehead, loose curls standing off the sides. A short grey beard and moustache, close to the jaw. Bushy grey brows. |
| Cloak | Long hooded wool cloak, dusty grey-green, hood down on the back, open at the front, to mid-calf. Square stitched patches of rust and brown: one on the right shoulder, one on the hood, four down the back. Ragged, frayed hem. |
| Neck | A rust-red wool scarf, knotted, its frayed end hanging to mid-chest. |
| Body | Rough brown wool tunic, sleeveless, crossed over at the chest, belted with knotted rope, its pleated skirt ending in a ragged hem just above the knee. Cream linen shirt under it, sleeves rolled to the elbow. |
| Belt | Rope, knotted at the **right** front with two ends hanging. A small brown leather flap pouch on the **right** hip. |
| Legs | Loose brown breeches gathered below the knee, a round rust patch on the **right** knee. Faded grey-blue rags wound round the shins. |
| Feet | Old brown laced leather boots to just above the ankle, scuffed. |
| Staff | A plain knotty wooden staff in the **right** hand, its top level with the top of his head. The card and the printed figure (`tools/minis/athena.py`) put it in the left; the game holds everything in the right, as Corin does. |
| Colours | Cloak #6B7378 (the colour the game already gives her), scarf and patches #8C4A36, tunic #7A6248, breeches #6E5A42, shirt #D8CCB4, shin rags #71797E, leather #5A4230, hair and beard #A39C90, staff #8A6A48. |
| Not | No armour, helmet, owl or glow. The swallow, the doorway and the quay belong to the card, not to him. |

## How it moves

- **Tunic skirt**: follows both thighs, half to each leg, so the knee lifts it in the walk and the jog instead of coming through it. Kneeling, the front rides up over the raised knee.
- **Cloak**: a cloth laid over the shoulders and skinned to the arms (what fixed Corin's), swinging from the hips down. Kneeling, its hem folds on the ground behind him.
- **Scarf end, rope ends, pouch**: follow the chest and hips stiffly; short enough not to need more.
- **Hair and beard**: fixed to the head.

## What differs from Corin

The body, the staff, the boots, the sleeves and the way the cloak is made can start from Corin's.
New: the face (old, lined), the hair, a beard, a tunic with a skirt in place of the waistcoat,
the rope belt, the pouch in place of the satchel, a longer scarf, more patches.
Swatches: `timber` for the staff and `canvas` for the shirt are here; wool, leather and rope are not in
`docs/art/swatches/` and would have to be made, or taken from Corin's own atlas.

## Slips in the drawing

- The staff reaches only his chin, and is smoother than the card's. The spec keeps it head-high and knotty.
- The eyes are drawn a clear blue. They are grey.
- The hair is neater and paler than the card's. Keep the card's wilder, darker grey.
- The head is a little large for the body. Use the body's own proportions.
- The patches sit in different places from view to view. The table says where they go.
- Do not pick colours off the picture: it is washed over warm paper, so every colour measures browner than it looks. Use the colours above.
