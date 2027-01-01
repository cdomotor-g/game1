# Ruined castle (the simple one): look sheet, spec and plan

![The ruined castle from its fallen corner](ruined-castle/01-outside.jpg)

**Status: approved 1 Jan 2027 (*build the ruined castle like you had it and wire it in*), built, and in the 3D game since
1 Jan 2027.** Every new game on the 3D page has it (`?ruin=off` starts one without it), and a game kept from before plays on
as it was. The rule is P-128, proposed. *Ruined castle* is a working name.

The designer asked for three castles, simple, medium and complex, with treasures hidden in rooms and tasks that send the
player there, and said that the starting village should not have all of them. This is the simple one. *Ruined castle* is a
working name, and every detail below is proposed.

Age: ruined. An old keep, left two hundred years ago.

The sketch is a model, made by [build_ruin.py](../../../tools/blender/build_ruin.py) from the middle castle's own parts
(`castle_stone.py`, `castle_kit.py`) and pictured by [preview_ruin.py](../../../tools/blender/preview_ruin.py) in the
castle's light. No picture credits were spent. [Beside the middle castle](ruined-castle/11-beside-the-middle-castle.jpg) it
is the same stone and slate, greyer.

## What it is

![Floor plan](ruined-castle/09-floor-plan.jpg)

| Room | What is in it |
| --- | --- |
| [Fallen hall](ruined-castle/04-fallen-hall.jpg) | No roof, and a birch growing inside. Fallen beams, a fireplace high on the wall where the floor above is gone, a hole in the floor, the stair down. |
| [Old kitchen](ruined-castle/05-old-kitchen.jpg) | A cold hearth, a table, pots, barrels, and a straw bed with a red blanket: somebody slept here lately. The stair up. |
| [High chamber](ruined-castle/06-high-chamber.jpg) | Half its slates left, part of its floor gone, a broken bed, a crow's nest, and the clue: a torn red banner with the lord's raven. |
| [Cellar](ruined-castle/07-cellar.jpg) | A vault lit through the hole above, with barrels and a shelf. The same raven is cut in its east wall over loose, paler stones. |

[The chest](ruined-castle/08-hidden-chest.jpg) is behind those stones: coins, and the second piece of the map to the epic
castle (P-107; the first is in the middle castle's strongbox, and three make a whole map).

## Where it stands, and the quest

![Where it stands, and the quest](ruined-castle/10-where-and-the-quest.jpg)

On a hill beside the road from the starting village to the next town, not in the village. One new quest card, *The raven's
secret*, given by the lord of the middle castle: find what their grandparent hid in the old keep.

## Spec

Measures are the sketch's, in metres.

| Part | What it is |
| --- | --- |
| Keep | 16.8 by 11.2, walls 1.2 thick, up to 11.9 high at the kitchen's gable. The south-west corner has fallen. |
| Turret | Round, 4.4 across, on the north-east corner, open at the top. Solid: nobody climbs it. |
| Roof | Blue-grey slate with red ridge tiles over the high chamber only, half of it down to bare rafters. |
| Cellar | 8.2 by 6.9 under the hall, with a stair from the hall's north wall. |
| Round it | A gate arch standing alone, tumbled outer walls, the stump of a round corner tower, ivy, nettles, wild oats, hawthorns. |

## In the game

| Part | Where |
| --- | --- |
| The outside and the yard, `ruin.glb` (2.7 MB) and the rooms, `ruin-rooms.glb` (0.6 MB) | `docs/models/ruin/`, drawn by `docs/js/ruin.js` |
| What is done in it: the banner, the stones, the chest, the letter | `docs/js/raven.js`; rooms, spots, find, quest and words in `data/ruin.json` |
| Its hill, its light and its switch | `data/components.json` `world.ruin` |
| The quest card QST-23 and the find CAS-04 | `data/ruin.json` |
| The print, 78 mm square | [docs/models/ruin](../../models/README.md) |
| The check | `tools/check-ruin.mjs` |

A hill is found beside the road out of every one of the 48 towns, whichever neighbour it leads to. Where the ground is low
the hill is land where there was water, and a bank of earth carries the path across the shallows. To look at it:
`docs/world/?seed=7&stand=ruin` (and `&hour=night`).

## Still to do

- A card picture: none was drawn, as no picture credits were to be spent.
- A test print, and a look on a phone.
- A shared game on a server of your own (`tools/server.mjs`) and the easy mode are set without it, as they are without the middle castle.
- The third piece of the map, and the epic castle it leads to.
