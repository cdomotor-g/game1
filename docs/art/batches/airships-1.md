# airships-1: both airships, a mooring mast and a hangar

Kind: vehicles (The Pilgrim's Patience VEH-16, The Sweep of Vossgard VEH-17), and two pieces of an
airfield that no rule, card or tile has yet (mooring mast, airship hangar). Started 25 Dec 2026. The
designer asked for "Air ships and air port" and picked the whole of it: *3, fly them* - sheets, then
models with prints, then the game, then players flying them against the wind.

![The four look sheets](airships-1-sheets.png)

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - sheets | 25 Dec 2026 | *Build all four*: all four sheets approved, models and prints. |
| B - models and prints | 25 Dec 2026 | *Fix models first.* |
| B, round 2 | 25 Dec 2026 | *Free. Wire them in.* |
| C - the flying | | Being built; stays off until the designer has seen it. |

## Models

Built from [the brief](../../../tools/blender/briefs/airships-1.md) in `tools/blender/airships/`, staged there and in nothing the game reads.

| | Triangles | File | Print, 4.175 mm to the metre |
| --- | --- | --- | --- |
| The Pilgrim's Patience | 12,858 | 1.22 MB | 77 x 20 x 37 mm |
| The Sweep of Vossgard | 10,738 | 1.12 MB | 61 x 20 x 37 mm |
| Mooring mast | 6,102 | 0.63 MB | 21 x 18 x 45 mm |
| Airship hangar | 15,155 | 1.40 MB | 114 x 52 x 52 mm |

![True scale](../../../tools/blender/airships/previews/airfield-fit.jpg)
![Prints](../../../tools/blender/airships/previews/airfield-prints.jpg)

The designer asked for the models to be fixed before the game (25 Dec 2026). What changed, all four rebuilt:

- **Colours** sampled off the sheets and matched patch by patch (`colour_check.py`), and pictured in the game's own light
  (`preview.py`): the first pictures were lit brighter than the game is.
- **Glass** in the Pilgrim's cabin, seen from outside and clear from the helm (a one-sided second material, `glazing`).
- **Hangar**: greyer boards, bluer slate, orange brick, and a pointed doorway arch, 9.6 m to the point.
- **Smaller things nearer the sheets**: both nose caps, four blue propeller blades on the Sweep, 24 sandbags in threes on
  the Pilgrim (eight pieces still drop), a wider ring on the mast's head.
- **Prints**: finer, and drawn back onto the model's own skin (`true_skin` in `air_print.py`), so a gasbag is no longer lumpy.
  Same scale for all four. Room each side in the printed hangar: 1.9 mm for the Pilgrim (was 0.6), 2.4 mm for the Sweep (was 1.1).

What is still off: the Sweep's bag is cleaner than the sheet's worn, patched one; the Pilgrim's bag narrows more evenly than the
drawing's blunt nose; some print ropes still have a small knob where a thin rope was thickened; the prints leave out rigging, rope
ladders, levers and the windsock, and the ships stand on posts, because a printer cannot hang a gasbag in the air. Nothing has
been printed on a real printer yet.

## Credits

| Picture | Credits | US cents |
| --- | --- | --- |
| Sheet: The Pilgrim's Patience (Krea 3, 21:9 1K) | 294 | 5.3 |
| Sheet: The Sweep of Vossgard (Krea 3, 21:9 1K) | 294 | 5.3 |
| Sheet: mooring mast (Krea 3, 21:9 1K) | 294 | 5.3 |
| Sheet: airship hangar (Krea 3, 21:9 1K) | 294 | 5.3 |
| **Total** | 1,176 | 21.4 |

## Notes

- References: each ship from its own card plate, the mast from the approved railway signal sheet, the
  hangar from the approved rail depot sheet. One drawing each, none redrawn.
- Slips are written into each spec. The Sweep's sheet has the most (a second sail, crossways skids, no tiller).
- Everything the flying needs is in the specs: a helm for the player to stand at (`helm`), levers for engine,
  gas and ballast, sandbags that drop, a swinging outrigger or a rudder and tiller to steer, oars that row, and
  a nose ring (`nose`) that goes into the mast's cup (`cup`). One cup height, 6.8 m, takes both ships.
- Settled by the designer (*Free. Wire them in*): the mast and hangar are scenery that comes with owning an
  airship. No cost, no rule: an airship may still moor at any settlement (`requires: "none"`).

## In the game

- A trader's airship wears the ship on its town's dealt card, as an engine does (`docs/js/vehicleform.js wearAirship`).
- A town that owns an airship gets a field of its own beside it: the mast, and the hangar where there is room
  (`docs/js/airfield.js`, numbers in `components.json world.airfield`). The spot is looked for clear of buildings,
  plots, roads, the railway, neighbours, steep ground and water, and the ground under it is levelled and cleared.
- **No room for both:** the hangar goes first and the mast stands alone. **No room for either:** nothing is built
  and the ship hovers over its town, nose to the wind.
- At home a ship rides at the mast by its nose ring. When a visitor calls, the visitor has the mast and the
  town's own ship goes into the hangar. Leaving, it backs off, climbs, turns onto its road and flies on.
- `node tools/check-airfield.mjs` looks for a field beside every town on the map; `tools/nobrowser/airfield-proof.cjs`
  plays a trip out and home in the running game with no browser and photographs it.
