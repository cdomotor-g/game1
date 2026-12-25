# fishing-1: the small fishing boat, its net, its rod and the fish

Kind: vehicle (the *Old Tunny*, the boat a town's own dock sends fishing; no card) and the gear a player fishes with.
Started 26 Dec 2026. The designer asked for a boat to go fishing on and picked *Full fishing*: step aboard, sail, find
a shoal, cast the net or the rod, haul in. The rule is P-118, proposed. Building, and putting it in the game, each
wait for a yes.

![The plan on one page](fishing-1-plan.png)

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - sheets and plan | 26 Dec 2026 | *Excellent, go* (with the plan's three picks: better river and lake catches, up to half as much again by hand, one kind of fish crate) |
| B - the boat, the gear and the fish built | 26 Dec 2026 | |

## Sizes

| | Size |
| --- | --- |
| [Old Tunny](../sheets/old-tunny.md) | 7 x 2.4 m, yard top 6.2 m above the keel |
| [Net, rod, basket and fish](../sheets/fishing-gear.md) | net 3 m across, rod 3.5 m, basket 0.7 m |

## Credits

| Picture | Credits | US cents |
| --- | --- | --- |
| Boat sheet, gear sheet, the trip in four pictures (Krea 3, 21:9 1K, one reference each) | 3 x 294 | 16.1 |
| **Total** | 882 | 16.1 |

## Notes

- Nothing was redrawn. What is wrong in each sheet is in its spec's slips. In the [trip picture](../sheets/fishing-trip.png)
  the shoal lies astern in the second panel; in the game the boat sails up to it.
- The plan page was laid out in code from the sheets; its bars are P-118's figures.
- **For the game step:** the play goes in switched off, the way driving and flying did (`components.json world.drive`, `world.fly`).
- **Built:** `tools/blender/boats/` (`fish_kit.py`, `build_old_tunny.py`, `build_fishing_gear.py`). The boat is 7.0 m, about 8,000
  triangles, 0.9 MB; the gear and five fish about 2,800 triangles, 0.4 MB. Both are marked `with: fish` in `components.json`, so
  nobody sees either until `world.fish.live` or `?fish=on`.
- A hidden lid at the waterline keeps the sea out of the open hull. A Blender preview has no such mask: put its ground at
  -0.27 (`preview.py --ground`) or the water shows over the floor boards.
- Fish are cut from the gear sheet. The sheet's own paper at the fins' edges is painted out in `fish_kit.cut`.
- **The 3D print:** `docs/models/boats/old-tunny.stl`, made from the Blender model by `tools/blender/boats/boat_print.py`: one piece, watertight, 13 x 34 x 27 mm, no supports.

- **In hand:** the rod is held in both hands and a big fish hangs by the tail beside the fisher (`arms` in `docs/js/fishing.js`), after the first pictures showed the rod floating and the tunny hiding the man.
