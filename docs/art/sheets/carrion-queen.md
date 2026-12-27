# The Carrion Queen (VEH-15): look sheet and spec

![Front, side and back of The Carrion Queen](carrion-queen.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs), first drawing, from its own card plate (`docs/art/renders/vehicle-veh-15.png`), with the approved sheet of The Pilgrim's Patience as the layout. Left to right: bow, side (bow to the right), stern.

**Status: approved by the designer; built, and in the game since 27 Dec 2026.**

## Spec

The spec wins over the sheet.

| Part | What it is |
| --- | --- |
| Shape | A black three-masted pirate steamer: square sails in ribbons, a tall funnel, a gun in her bow. |
| Size | Hull 19 m long, 4.4 m wide, 2.8 m from keel to rail amidships. 15 m from keel to the top of the middle mast. The bowsprit runs 3 m past the bow. |
| Waterline | 1.2 m up from the keel, 0.2 m under the top of the red. Origin on the waterline, amidships. |
| Hull | Tarred black planks, one white stripe with eight square gunports a side, dull red below the water. |
| Masts and sails | Three masts, three square black sails on each, torn to rags along their lower edges. Two pale patches on the middle mast's sails. |
| Funnel | A thin black iron funnel, 5 m high, between the middle and rear masts, held by four stays. |
| Gun | One long bronze-black gun through the bow, under the bowsprit, with chains. |
| Deck | Four iron grapnels in a rack along the rail behind the funnel, coiled chain, a wheel on the stern deck. Little cargo (45 t). |
| Materials | Swatches: `timber`, `iron`, `canvas`. Black, white and red from the card. The torn edges are holes cut in the picture (an alpha test), not modelled. |
| Moving pieces | `yards-fore`, `yards-main`, `yards-mizzen` (each mast's three spars and sails together), `gun`, `rudder`, `wheel`, `grapnel-1` to `grapnel-4`. Empties: `helm`, `funnel` (smoke), `gun-muzzle`, `gangway`, `bow`, `stern`. |
| Weight | Near: 14,000 triangles at most and 1.25 MB, one 1024 px atlas, as the airships. Far: a second, light copy under 1,500 triangles on the same atlas, without rigging or deck cargo detail, for a ship seen across the water. |
| Print | Same scale as the airships, 4.175 mm to the metre. The bottom is cut flat along the keel so she stands on the plate; masts and funnel at least 2 mm thick; the sails are solid slabs with a cut, ragged lower edge at 45 degrees; the grapnels are a raised pattern on the rail. Rigging, ropes and shroud ladders are left out. One piece, no supports. |

## Slips in the sheet (the spec wins)

1. **Gun from the bow**: drawn far too wide, like a cannon seen close up. Its muzzle is 0.35 m across.
2. **Ports**: eight on the side view and two on the stern. Eight a side; the stern has two, and a small row of dark windows above them.
3. **Funnel from the ends**: hidden behind the sails. It stands on the middle line.
4. **Grapnels**: drawn as rods with rings. They are four-hooked grapnels, as on the card.

## Not in this model

The people on the plate, the water, spray and smoke: those are the game's.
