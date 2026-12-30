# vehicles-5: the Labyrinth's black-sailed ship

Kind: vehicle. No card. Started 29 Dec 2026, from a sheet the designer had already approved, in the no-credit work.

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - sheet | 26 Dec 2026 | approved |
| B - model, print and video | 29 Dec 2026 | *Put it live*, moored on the shore nearest the Labyrinth, not sailable yet |
| C - in the running game | 29 Dec 2026 | live on that same word |

## Where things are

| | |
| --- | --- |
| Spec | [black-sail-ship.md](../sheets/black-sail-ship.md) |
| Brief, and how she moves | `tools/blender/briefs/vehicles-5.md` |
| Model, live | `docs/world/models/vehicles/black-sail-ship.glb`, built to `tools/blender/black-sail-ship/staged/` |
| Where she lies | `components.json world.labyrinth.ship`, `docs/js/world.js mazeShip` |
| Print | `tools/blender/black-sail-ship/print/black-sail-ship.stl` |
| Pictures | `tools/blender/black-sail-ship/previews/black-sail-ship-contact-sheet.jpg` |

## In the game

- She lies on the nearest open water to the Labyrinth's gate, or on the town's own shore where the gate has none in reach, clear of the towns' own ships. Oars shipped, black sail set. Nobody owns, boards or sails her, and no rule knows of her.
- Every game with the maze has her: new ones, and kept ones begun since 27 Dec 2026. Easy mode and a game shared through your own server have no maze, so no ship.
- 18 of the 48 starting places have water wide enough: the Vale, Nafpaktos, Istanbul, Cape Town, Alexandria, Abu Qir, Barcelona, Marseille, Tunis, Algiers, Lisbon, Naples, Venice, Tripoli, Beirut, Thessaloniki, Benghazi and Palermo. The Nile at Cairo is too narrow for her, and Saltmarsh Harbour has no gate.
- `tools/check-labyrinth.mjs` checks her model and her switch; `tools/nobrowser/berth-proof.cjs` lays every ship beside her and names anything that meets.

## Credits

None. No picture was drawn for this batch.
