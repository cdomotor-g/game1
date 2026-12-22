# batch-14: sand pit, mine, oil derrick

Kind: building. Started 21 Dec 2026. All three have landed cards (`docs/art/renders/tile-<id>.png`),
so each sheet is drawn with its own card as the reference and no new card is drawn.

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - sheets | 22 Dec 2026 | Drawn; the designer's word on them was not asked for before going on (instruction: stop before wiring only). Status lines stay `waiting for the designer`. |
| B - models | 22 Dec 2026 | Built and previewed, waiting for the designer. Not wired in. |
| Wired in | | |

## Credits

| Picture | Credits | US cents |
| --- | --- | --- |
| Sheet: sand pit (Krea 3, 21:9 1K) | 441 | 8.0 |
| Sheet: mine (Krea 3, 21:9 1K) | 441 | 8.0 |
| Sheet: oil derrick (Krea 3, 21:9 1K) | 441 | 8.0 |
| Swatch: grass (Krea 3, 1:1 1K) | 301 | 5.5 |
| **Total** | 1,624 | 29.6 |

## Notes

- 22 Dec 2026: the Hugging Face / image-to-3D troll test is paused by the designer and skipped.
- Sheet spec for the sand pit adds a small plank tool shed (the card has none) so the building has a room and a door; the mine's door is its timber portal.
- 22 Dec 2026: models built in `tools/blender/build_{sand_pit,mine,oil_derrick}.py`, staged in `tools/blender/staged/<id>.glb`: sand pit 4,692 triangles / 0.57 MB, mine 8,130 / 0.90 MB, oil derrick 7,116 / 0.74 MB (each one 1024 px atlas). Built models in `data/buildings.json` reshaped to the sheets (halls 3.0 x 4.0, 3.4 x 3.6, 3.2 x 4.0, gable fronts); `build-models` passes. `sculpt-proof` was not run (wiring step; props' fit to the tiles is by eye).
- Round-1 weak spots to look at: the sand pit is shallow and its sand lumps read as hexagons; the mine's head-frame stands against the hill's right flank; the derrick's crown is crude.
