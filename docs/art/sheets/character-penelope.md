# Penelope: look sheet and spec

![Front, right side and back of Penelope](character-penelope.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs), from her own card plate
`docs/book/art/character-chr-16.jpg` as its reference (LOOK.md: a thing with an approved card
takes its card as the sheet's reference). Left to right: front, right side, back.

**Status: approved by the designer, 26 Dec 2026** ("Build Penelope next"). She is in the game since the same day
("Put her in the game"), after one touch-up round. She is drawn with Odysseus and Telemachus so the family belongs together.

## Spec

The spec wins over the sheet. Where the picture slips, Blender follows this list.

| Part | What it is |
| --- | --- |
| Who | Penelope (CHR-16), queen of Ithaca, dressed as her card draws her: for work at the loom, not for a throne. About forty, composed, circumspect. |
| Size and build | 1.66 m, a little under an ordinary human figure in the game (1.7 m). Slender, straight-backed. On the woman's ranger body (`ranger-woman`), like Athena as herself. |
| Face | Calm, thoughtful, fine lines at the eyes, clear hazel eyes. No smile, no frown, no eye liner. |
| Hair | Dark brown with a few grey strands, drawn back into a loose round bun low on the back of the head, soft wisps at the temples and nape. |
| Shawl | Rust-red woven wool with a short fringe, round both shoulders, knotted at the breast, coming to a point at the waist behind. |
| Gown | Plain slate blue-grey wool, fitted at the waist, sleeves to the elbow, a full skirt in soft folds to the ankle, closed all round. |
| Undersleeves | Cream linen, rolled in a thick band at the elbow. Bare forearms, no jewellery. |
| Apron | Long oat-coloured linen from the breast to the shin, frayed hem, a cord at the waist tied in a bow behind. One square slate-blue patch, low on her **right** side. |
| Feet | Plain low brown leather shoes. |
| Hands | Empty. |
| Colours | Shawl #8A3E2E (the colour the game already gives her), gown #5E6E7A, apron #C9B48E, linen #DDD0B6, hair #43332A with grey #9A9084, shoes #6B4A32. |
| Not | No crown, veil, jewels or marble-statue drapery. The loom, lamp and wool basket belong to the card. |

## How it moves

- **Skirt**: a closed gown to the ankle, the hardest cloth yet: Athena's is open down one side and this one is not. Drape and teach it (`skirt`, `over_knees`), with extra fullness at the front for the jog and the kneel.
- **Apron**: lies on the skirt and follows it exactly, a finger's width in front.
- **Shawl**: laid close over the gown with her arms down, and moved by the gown's own weights.
- **Hair**: fixed to the head; the bun must clear the shawl when she looks up.

## What there is to reuse

Athena's gown, bodice, woman's face and scalp, bare arms (`athena_goddess_*.py`). New: the bun, the
closed skirt, the shawl's knot and fringe, the apron, the rolled undersleeves.

## Slips in the drawing

- She is drawn a little stocky. Use the body's own slender build.
- The side view leaves the blue patch off the apron. It is on her right.
- The gown is drawn a stronger blue than the card's. Keep it a greyed slate.
- The apron wraps further round the hips in the back view than in the side view. It stops at the side seams.
- Do not pick colours off the picture: it is washed over warm paper, so every colour measures browner than it looks. Use the colours above.
