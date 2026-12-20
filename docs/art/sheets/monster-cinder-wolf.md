# Cinder Wolf (MON-01): look sheet and spec

![Front, right side and back of the Cinder Wolf](monster-cinder-wolf.png)

The sheet is drawn from the wolf's own card plate, `docs/book/art/monster-cinder-wolf.jpg`, as
its reference (LOOK.md: a thing with an approved card takes its card as the sheet's reference).
Left to right: front, right side, back. For the first monster model
(`tools/blender/briefs/monster-1-cinder-wolf-stone-boar.md`).

**Status: drawn, waiting for the designer's approval** (krea-3, 20 Dec 2026, from the card plate). Model from it only once this line says the
designer has approved it.

## Spec

The spec wins over the sheet. Where the picture slips, Blender follows this list.

| Part | What it is |
| --- | --- |
| Who | The Cinder Wolf (MON-01), a fire beast: "a lean grey wolf with coals banked behind its ribs". |
| Size | 1.6 m nose to rump (tail not counted), 0.95 m to the top of the head standing (`data/monsters.json` figure form). Lean: deep chest, tucked belly, long legs. |
| Fur | Shaggy, ragged grey fur, warm grey on the legs and face (about #8A8178), darkening to charred soot (about #3A3532) along the back and the top of the tail; paler underneath (about #7A6A5C). Tufts and singed ends, not smooth. |
| The ribs | On **both** flanks, behind the shoulder, an open burnt patch the size of a hand span: pale bone ribs (about #E8DCC4) over glowing orange-red coals (about #D2541E to #FF8A3A). The coals are **emissive** in the model so they glow at dusk. |
| Head | Long muzzle, black nose, pricked ears, amber eyes (about #D9A441), a hard stare. |
| Tail | Bushy, held low, the tip singed dark. |
| Smoke | Not modelled. The game draws the smoke and the floating embers itself (`monsterFigure.extras`); leave an empty node `smoke_point` on the spine above the ribs. |
| Not | No ash rings, no staff, no ground scene: those are the card's picture, not the wolf. |
