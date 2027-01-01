# Castle (the middle one): look sheet, spec and plan

![Front, right side and back of the castle](castle.png)

Drawn 26 Dec 2026 with Krea 3 (ElevenLabs), from [a plain massing model](castle-massing.png) made by
[castle_massing.py](../../../tools/blender/castle_massing.py) and the observatory sheet as the style reference. Left to
right: front, right side, back. Second drawing: in the first the three views did not agree on where the towers stood.

**Status: approved 26 Dec 2026 (*Build it like this*), built, weathered, and in the 3D game since 27 Dec 2026.** Every new game on the 3D page has it (`?castle=off` starts one without it); the rule is P-121, proposed. *Castle* is a working name.

The designer asked for three castles, simple, medium and complex, *a location with multiple internal locations*, with
treasures hidden inside and tasks that send the player there, and said *Middle castle first*. The simple one, [a ruin](ruined-castle.md), is in the game too (P-128). The epic one is not drawn.

## What it is (all of it proposed)

A landmark that belongs to a lord, not something a player builds. It stands on open ground in a hex beside the starting
village, about 70 m from the village's middle, with a path to it. The gate is open from the first day.

![Floor plan](castle-rooms/plan.png)

| Floor | Rooms |
| --- | --- |
| Ground | Gatehouse, great hall, chapel, kitchen, armoury, round a courtyard with a well and a stable |
| Upstairs | Library (over the chapel, by the hall's left stair), lord's chamber (over the kitchen, by the hall's right stair), tower top with the beacon (along the wall from the lord's chamber) |
| Below | Wine cellar (a trapdoor in the kitchen), dungeon (a trapdoor in the armoury), the hidden vault (under the great hall) |

**Secret passage**: a bookcase in the library, a narrow stair down inside the west wall, the vault, a false barrel, the
wine cellar.

## Finds and quests (proposed)

![Finds, quests and where it stands](castle-rooms/finds-quests-map.png)

| Find | How hard | Where |
| --- | --- | --- |
| The lord's ring | Easy | In a suit of armour. A new hiding place each game, fixed by the game's seed. |
| The silver cup | Middling | Under a loose floor stone in the chapel. A new hiding place each game, the same way. |
| The strongbox | Hard | Always in the vault: coin, and the first piece of the map to the epic castle (it goes with P-107). |

| Quest | Goal |
| --- | --- |
| The lost ring | Find the ring and bring it to the lord. |
| A feast for the lord | Carry 3 meat and 2 grain to the castle kitchen. |
| A noise in the dungeon | Go down with a lit torch and see what it is. |
| Light the beacon | Climb the tall tower after dark and light the fire. |
| The steward's riddle | Solve it, and the bookcase opens. |

The cards are QST-16 to QST-20 in `data/castle.json`, and the rule is P-121 (P-120 is held for the Labyrinth).

## Spec

The spec wins over the drawings. Measures are first guesses, and the massing model holds them all.

| Part | What it is |
| --- | --- |
| Size | 36 m square inside a dry ditch 6 m wide. Walls 8 m high and 2 m thick, with battlements. |
| Walls | Pale honey limestone in small coursed blocks, worn by weather (see [Weathering](#weathering)). |
| Corner towers | Three round ones, 8 m across, 11.8 m to the battlements, under blue-grey slate cones to 20 m, each with a red pennant. |
| Tall tower | One, at the back right seen from the gate: 9.2 m across, 22 m to a flat battlemented top with an iron fire basket. No pennant. |
| Gate | Two battlemented turrets, 12.2 m, with an arch between; rust-red double doors standing open; an iron portcullis, raised; a plank drawbridge on two chains. |
| Great hall | Across the back, 24 x 10 m, 15 m to the ridge. Blue-grey slate, red ridge tiles. Four tall windows in the back wall. |
| Wings | Chapel and library on the left, with a small bell gable. Kitchen and lord's chamber on the right, with a stone chimney and two red pots. 12.5 m to the ridge. |
| Courtyard | Sand-coloured earth, one well under a little roof, a thatched lean-to stable inside the front left corner. |
| Rooms | Built from one set of wall, floor, door and stair pieces on a 4 m grid, so the other castles and the Labyrinth can use them. |
| Moving pieces | Drawbridge, gate doors, portcullis, the bookcase, the barrel's front, the loose floor stone, the strongbox's lid, the beacon's fire. |

## Slips in the drawings (the spec wins)

1. **Slate** is drawn too blue, as Krea always does.
2. **From the air**: two wells and a stable outside the walls. There is one well, and the stable is inside.
3. **Front**: a red panel over the portcullis. It is plain limestone.
4. **Library**: the secret stair seems to climb. It goes down.
5. **Great hall**: the windows are on the back wall, so on the left as you look towards the lord's chair.
6. **Tower top**: the village is drawn as a small town. It is as big as the player's village is.

## Weathering

Asked for on 27 Dec 2026: *lets just do a bit of work to make the castle look a bit weathered. Texture?* So it is all paint, and the
shapes, the rooms and the print are as they were (no surface moved more than 2 cm). It is an old castle that is lived in, not a ruin.

| Where | What the weather did |
| --- | --- |
| Every wall | Uneven stones with worn corners, open joints and pits; a few greyer or warmer stones. |
| Under the battlements | Dark streaks where rain runs off. None under the eaves, which keep the wall dry. |
| At the foot, outside and round the courtyard | Moss in the joints and damp on the stones, up to about 2 m. |
| Battlements, sills, ledges and wall tops | Grey and ochre lichen. |
| Slate roofs | Lichen and stains, very light. |
| Rooms | The same stone, less worn, with no moss, streaks or lichen. |

[castle_stone.py](../../../tools/blender/castle_stone.py) paints it: eight stone tiles 3 m square that share their courses and their
sides, so any may stand beside any, laid in rows up each wall. The ruined keep can use the same painter with more wear. The outside's
sheet is 2048 px, not the usual 1024 px: the castle is 36 m across, and at 1024 px the eight tiles would blur beside a player.
The card picture was drawn before this and its stone is cleaner.
