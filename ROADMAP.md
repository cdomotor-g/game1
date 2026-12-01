# Roadmap: the world in three dimensions

Where the work stands on building a first-person, three-dimensional twin of the game. The order is fixed by [design note 17, "The order of work"](docs/design/17-the-world-in-three-dimensions.md#the-order-of-work). The tracking issue is the epic [#25](https://github.com/cdomotor-g/game1/issues/25); each step has one sub-issue.

**Epic: #25.** Eight steps. Status words: done, under way, next, later.

| # | Step | Status | Issue | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Finish the rules by playing them in text | **under way** | [#26](https://github.com/cdomotor-g/game1/issues/26) | Text play tool [tools/play.mjs](tools/play.mjs); game 1 in [docs/playtests](docs/playtests/2026-12-01-game-1.json); findings R-40 to R-48 in [the playtest findings](docs/review/06-playtest.md); proposals P-19 to P-23 in [Proposals](docs/review/07-proposals.md), awaiting the designer |
| 2 | Several markets and travel between them, playtested | **next** | [#27](https://github.com/cdomotor-g/game1/issues/27) | A second market and travel between them; not started |
| 3 | The event cards, which the engine mostly cannot play yet | later | [#28](https://github.com/cdomotor-g/game1/issues/28) | |
| 4 | The clock: day length, standing orders, catching up on missed days, the safety net | later | [#29](https://github.com/cdomotor-g/game1/issues/29) | |
| 5 | The 3D world for one player: one hex, buildings as cut-outs, day and night, the market as a stall | later | [#30](https://github.com/cdomotor-g/game1/issues/30) | |
| 6 | Computer-controlled players walking about in it | later | [#31](https://github.com/cdomotor-g/game1/issues/31) | |
| 7 | Two players on a server | later | [#32](https://github.com/cdomotor-g/game1/issues/32) | |
| 8 | Low-poly models | later | [#33](https://github.com/cdomotor-g/game1/issues/33) | |

The 3D work starts at step 5, once the engine can play a whole game across more than one market and the review's open proposals on the round have been settled.

**Now: step 1 of 8.** **Next: step 2 of 8.**

Keep this file true: when a step moves, change its status and evidence here in the same commit.
