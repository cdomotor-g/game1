# The ship with the black sail: look sheet and spec

![Bow, side and stern of the black-sailed ship](black-sail-ship.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs), from a written spec, with the Concordia's sheet as the style and layout reference. First drawing. She is the ship of the Labyrinth's story, sent out under a black sail; no card yet.

**Status: approved by the designer, 26 Dec 2026.** Modelled 29 Dec 2026, and **in the 3D game since that day**, moored on the shore nearest the Labyrinth's gate, to look at and not to sail (`components.json world.labyrinth.ship`; `?blacksail=off` puts her away).

## Spec

The spec wins over the sheet.

| Part | What it is |
| --- | --- |
| Shape | An early Greek open galley: long, slender and low. |
| Size | Hull 18 m by 3 m. As built: 9.2 m across the oars, 12.7 m from keel to masthead. |
| Oars | One row, **fifteen a side**, thirty in all. |
| Hull | Plain timber above, tarred black below, a thin rust-red line, a painted eye on each side of the bow. |
| Bow | A tall upright post with a small curl. A plain forefoot, **no ram**. |
| Stern | Curls up and inward. One steering oar, on the left. |
| Sail | One mast, one wide square sail. Black going out. The white one lies folded on the stern deck, forgotten. |
| Age | Age: established. She has made this crossing before and will be sent again. Sun-greyed rails, benches and decks, hand-worn oar grips, chips in the red line, one new plank, one patch on the black sail, tar rubbed off under the keel. |
| Moving pieces | `oars-left`, `oars-right` (each side rows, or backs water, by itself), `steer`, `sail-black`, `sail-white`. `lid` is no part of her: an unseen sheet under the rail that keeps the sea out of the picture inside her. Empties: `helm`, `steer-axis` (with `steer` it gives the line the steering oar turns about), `gangway`, `bow`, `stern`. |
| Colours | Timber #8E6E44, tar #2E2A28, rust #8C4A36, sail black #232122, sail white #DDD3BE. |
| Not | No shields, fan, towers or awning. |
| Weight | Near: 14,000 triangles at most and 1.25 MB, one 1024 px atlas. Far: a copy under 1,500 triangles on the same atlas, oars shipped. |
| Print | 4.175 mm to the metre, as the ships: 82 mm with its base. |

## Slips in the drawing (the spec wins)

1. **Bow and stern**: the sail is drawn rolled up and ochre. It is set and black, as in the side view.
2. **Stern**: this is the bow drawn again, eyes and all. No eyes behind; one steering oar.
3. **Side**: fewer than fifteen oars are drawn, and the forefoot looks like a ram.
4. **White sail**: drawn propped up like an awning. It is a tied, folded pile on the deck.
5. **Age**: she is drawn clean. The model is in use, by `tools/blender/WEATHERING.md`.

## Added to the drawing

Things a ship like this would carry, for the designer to keep or drop: mooring posts, two stone anchors, water jars, sacks, a boarding ladder, foot braces under the benches.

## Not in this model

The rowers, the helmsman (both are in the film only) and the wake.
