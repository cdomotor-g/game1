# Gullwing (VEH-04): look sheet and spec

![Front, side and back of Gullwing](gullwing.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs), first drawing, from its own card plate (`docs/art/renders/vehicle-veh-04.png`), with the approved sheet of The Pilgrim's Patience as the layout. Left to right: bow, side (bow to the left), stern.

**Status: approved by the designer, 26 Dec 2026.**

## Spec

The spec wins over the sheet.

| Part | What it is |
| --- | --- |
| Shape | A courier: slim, low and sharp, two raked masts, everything given to sail. |
| Size | Hull 14 m long, 3.4 m wide, 1.9 m from keel to rail amidships. 11 m from keel to the top of the front lantern. The bowsprit runs 2.2 m past the bow. |
| Waterline | 1.0 m up from the bottom of the keel; about 0.9 m of side stands above the water. Origin on the waterline, amidships. |
| Hull | Tarred grey-black planks with the grain showing, one broad honey-timber strake under the rail, honey-timber keel, stem and stern post. |
| Masts and sails | Two masts, the front one 0.8 m taller. A four-cornered cream sail behind each, held between a boom and a slanting spar; one three-cornered sail in front of the rear mast and two in front of the front mast. Stitched seams, few patches. |
| Lanterns | A big iron-and-glass lantern on the top of each mast. They are what lets her sail at night, so they glow in the dark. |
| Deck | One long lashed bale and four crates between the masts: a small, light load. Iron deadeyes along the sides where the shroud ladders land. |
| Steering | A tiller on a plain timber rudder. |
| Materials | Swatches in `docs/art/swatches/`: `timber`, `iron`, `canvas`. Tar black and honey from the card. |
| Moving pieces | `sail-fore`, `sail-main` (each with its boom and spar, turning on the mast), `jib-1`, `jib-2`, `staysail`, `rudder`, `tiller` (child of `rudder`), `cargo`. Empties: `helm`, `lantern-1`, `lantern-2`, `gangway`, `bow`, `stern`. |
| Weight | Near: 13,000 triangles at most and 1.25 MB, one 1024 px atlas, as the airships. Far: a second, light copy under 1,500 triangles on the same atlas, without rigging or deck cargo detail, for a ship seen across the water. |
| Print | Same scale as the airships, 4.175 mm to the metre. The bottom is cut flat along the keel so she stands on the plate; masts at least 2 mm thick; the sails are solid slabs joined to mast and boom, their lower edges cut to 45 degrees. Rigging, ropes and shroud ladders are left out. One piece, no supports. |

## Slips in the sheet (the spec wins)

1. **One mast from the ends**: the bow and stern views show one lantern. The second mast stands exactly behind the first; there are two.
2. **Tiller**: not drawn. She has one, on top of the rudder.
3. **Rope ends**: a few stop in mid-air. Every rope runs from a spar to the rail or the deck.

## Not in this model

The people on the plate, the water, spray and smoke: those are the game's.
