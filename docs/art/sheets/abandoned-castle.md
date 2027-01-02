# Abandoned castle and The Clockwork Door: look sheet, spec and plan

![The abandoned castle from outside](abandoned-castle/00-outside.jpg)

**Status: built 2 Jan 2027 at the designer's word (*Whole quest*), and switched off.** `world.clockwork.live` is `false` in
`data/components.json`, so no game is set with it until the designer has seen these pictures and says so. `?clockwork=on` starts one
with it on your own screen. The rule is P-131, proposed.

The designer asked for a building like the ruined castle, but abandoned, with the reason left open, and a chamber locked with a
geared puzzle that teaches gears and levers, heard of from a villager and then looked for. They chose what is behind the door (the
inventor's workshop) and all three rewards. Every other detail here is proposed.

Age: old. It still stands and nobody lives in it: worn stone, moss at the foot and where water lies, lichen, ivy finding its way in.
The roof is whole. Indoors is gentler, with dust where it lies flat. [Beside the middle castle](abandoned-castle/03-beside-the-castle.jpg)
it is the same stone, older.

It is a model, made by [build_clockwork.py](../../../tools/blender/build_clockwork.py) from the castle's own parts and the gears of
[gearwork.py](../../../tools/blender/gearwork.py); the bird by [build_clockbird.py](../../../tools/blender/build_clockbird.py).
No picture credits were spent.

## What it is

![Floor plan](abandoned-castle/05-floor-plan.jpg)

![Room by room, in the game](abandoned-castle/01-look-round.jpg)

| Room | What is in it |
| --- | --- |
| The yard | A well with the bucket still down, a handcart, a stack of logs, a clock tower that stopped at five to four. |
| The hall | A table laid for a meal nobody ate, leaves blown in at the door, a lost gear. |
| The kitchen | Logs in the hearth that were never lit, a gear among the ladles. The stair goes up from here. |
| The bedchamber | Two beds, both made, slippers beside them, a lost gear. |
| The long gallery | A fallen roof beam across the way, a pole, the plate of pins and the round door. |
| The inventor's workshop | Benches, drawings (one with its corner torn off), a clock still ticking, a little crane and a little mill to play with, a packed trunk, and a brass bird on a perch. |

Nothing in it says why they left, on purpose.

## Where it stands, and the quest

![Where it stands, and the quest](abandoned-castle/06-where-and-the-quest.jpg)

Barnaby the smith gives the job, *The Clockwork Door*, second in his list. It is one of the townsfolk's jobs (P-129) and keeps their
rules: one job in hand, no wrong answer ends it, and after three wrong tries the person shows how. Nobody is ever sent out of a
room by a puzzle, and nothing else in the game waits on it.

![The puzzles on a phone](abandoned-castle/02-puzzles-on-a-phone.jpg)

| Puzzle | Easy | Middle | Hard |
| --- | --- | --- | --- |
| The beam | The near place for the stone does it. | The sums of both sides show. | The steps are counted, and the end must rise far enough as well. |
| The gear door | Two gears whose teeth meet. | The same, and the big wheel must turn the other way. | Three turns of the handle to one of the wheel: 8 teeth drive 24. |

The level is the player's own choice, at any time. The physics is true: push times steps on both sides of the lever, and two gears
mesh only when their pins stand half the sum of their sizes apart.

| Reward | For what |
| --- | --- |
| 24 coins and a point of wisdom | the beam |
| A set of gears for your mill: 4 flour a job where others grind 3 | the gear door |
| The clockwork bird, which lives on your roof and sings at dawn | the workshop |
| 16 coins, 4 deeds and 2 free points | telling Barnaby |

![The clockwork bird](abandoned-castle/04-the-clockwork-bird.jpg)

## Spec

Measures are in metres.

| Part | What it is |
| --- | --- |
| House | 18 by 16 over all, an L: hall, kitchen with the bedchamber over it, gallery, and the workshop behind. |
| Wall round it | 32 by 32, with a gate between two slate-capped turrets, always open. |
| Clock tower | Round, on the south-east corner, 20 high to its tip. Solid: nobody climbs it. |
| Woods | A ring of tall trees, 9 to 15 high, with one gap at the gate. |
| Gears | 8, 12, 16, 20 and 24 teeth, all cut to one size of tooth, so any two would mesh. |

## In the game

| Part | Where |
| --- | --- |
| What is seen from outside, `clockwork.glb` (2.6 MB); the rooms and all that moves, `clockwork-rooms.glb` (2.4 MB); `clockbird.glb` (0.2 MB) | `docs/world/models/clockwork/`, drawn by `docs/js/clockscene.js` |
| The rules, the move, the rewards | `docs/js/clockwork.js` |
| The lever and the gears under a finger | `docs/js/clockplay.js` |
| Rooms, things, levels, words and Barnaby's job | `data/clockwork.json` |
| Its place, its woods, its light and its switch | `data/components.json` `world.clockwork` |
| The check | `tools/check-clockwork.mjs` |
| The pictures | `tools/blender/preview_clockwork.py` |

It is looked for off the road out of every town, or behind the town where the near side has no room. Of 192 town layouts tried, 190
have a place for it; in the other two, both by the sea, Barnaby's job opens the puzzles without the walk. It is not on the map until
it is found. To look at it: `docs/world/?seed=7&heroes=1&clockwork=on&stand=clockwork`.

## Still to do

- The designer's yes, and then `live` to `true`.
- A look on a real phone.
- The drawing with the torn corner: where the other piece is, and what the inventor was building next.
- A shared game on a server of your own (`tools/server.mjs`) and the easy mode are set without it, as they are without the ruined castle.
