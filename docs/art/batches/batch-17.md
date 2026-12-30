# batch-17: the Labyrinth

Kind: a maze you walk through. Started 27 Dec 2026 (*Labyrinth maze*).
**Built, and in the 3D game since 27 Dec 2026.** Every new game on the 3D page has it; `docs/world/?labyrinth=off` starts one without it. To look: `docs/world/?seed=7&stand=labyrinth`; add `&hour=night`.

![The gate](../sheets/labyrinth-rooms/1-gate.jpg)

The look is in [the gate's sheet](../sheets/labyrinth-gate.md) and [the maze's sheet](../sheets/labyrinth-maze.md).

| | |
| --- | --- |
| ![The gate at night](../sheets/labyrinth-rooms/2-gate-night.jpg) | ![The pieces, ceilings off](../sheets/labyrinth-rooms/3-pieces.jpg) |
| ![The thread behind you](../sheets/labyrinth-rooms/4-thread.jpg) | ![The round chamber](../sheets/labyrinth-rooms/5-round-chamber.jpg) |

![Two games, two mazes](../sheets/labyrinth-rooms/6-two-shuffles.jpg)

## Stops

| Stop | Date | Designer's word |
| --- | --- | --- |
| A - the two drawings, and a maze shuffled every game | 26 Dec 2026 | Approved |
| B - gate, pieces, a maze to walk, switched off | 27 Dec 2026 | *Finish it like this* |
| Print files | 27 Dec 2026 | Shown |
| Card picture | | Not asked for: it spends picture credits |
| Live | 27 Dec 2026 | *Put it live* |

No picture credits spent since the two drawings.

## What was built

| Piece | Where |
| --- | --- |
| Gate | `docs/world/models/labyrinth/gate.glb`, 28,218 triangles (`tools/blender/build_labyrinth_gate.py`) |
| Seven rooms, their ceilings, torch, jars, straw, stones | `docs/world/models/labyrinth/pieces.glb`, 20,074 triangles (`tools/blender/build_labyrinth.py`) |
| Sixteen painted bulls | `docs/world/models/labyrinth/bulls.png` (`tools/blender/labyrinth_bulls.py`) |
| The deal, the walking, the thread, the light | `docs/js/labyrinth.js`; the deck in `data/labyrinth.json` |
| Print | `docs/models/labyrinth/`: the gate and seven room tiles, [preview](../../models/labyrinth/labyrinth-sheet.jpg) (`tools/blender/labyrinth_print.py`) |
| Checks | `tools/check-labyrinth.mjs`; `tools/nobrowser/labyrinth-proof.cjs` walks it in the game and `labyrinth-look.cjs` photographs it |
| Rule | P-120, proposed; its numbers from `tools/sim-labyrinth.mjs` |

## Against the spec

- **Thread**: brighter than the sheet's #A8322C (#d8332c), because torchlight dulls it and it has to be the brightest thing on the floor.
- **Seven pieces, not six**: the fallen wall is a straight passage of its own.
- **Air shaft on the back**: it stands on the hill's top, and more than the horn tips shows from behind at a height: the roof's edge and a corner of the wall.

## Where it stands

- With one neighbour, as a new game is offered, the gate finds room at 47 of the 48 starting places. Saltmarsh Harbour has no room for it or for the castle.
- With three neighbours, the most there can be, it finds room at 43. Marseille, Saltmarsh Harbour, Tunis, Abu Qir and Nafpaktos have none.
- Easy mode and a game shared through your own server are set without it, as they are without the castle.
- The ship the story came in lies on the nearest open water, at the 18 places that have any ([vehicles-5](vehicles-5.md)).

## For whoever puts the Minotaur in

`data/labyrinth.json chamber`: he stands at `stand`, facing the only door, with 2.4 m clear all round but for the stone block behind. In the world the gate is at `view.mazeAt()`. His quest (P-122, QST-21) still shuts him in a cave on a road: the chamber is empty until he is moved in. Moving him in is built and switched off (P-125).

## Notes

- A bevelled edge where two pieces meet catches the light as a bright line. The jambs run 2 cm into the next room so the bevel is hidden.
- The torches are a pool of six lights moved to the nearest flames (four on a phone): one light a torch would be fifteen.
- The deal is thrown back until the way is long and winds. Four tries is usual.
