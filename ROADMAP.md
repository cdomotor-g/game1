# Roadmap: the world in three dimensions

Where the work stands on building a first-person, three-dimensional twin of the game. The order is fixed by [design note 17, "The order of work"](docs/design/17-the-world-in-three-dimensions.md#the-order-of-work). The tracking issue is the epic [#25](https://github.com/cdomotor-g/game1/issues/25); each step has one sub-issue.

**Epic: #25.** Eight steps. Status words: done, under way, next, later.

| # | Step | Status | Issue | Evidence |
| --- | --- | --- | --- | --- |
| 1 | Finish the rules by playing them in text | **done** (P-29 and P-32 stay open for the designer) | [#26](https://github.com/cdomotor-g/game1/issues/26) | Text play tool [tools/play.mjs](tools/play.mjs); game 1 in [docs/playtests](docs/playtests/2026-12-01-game-1.json); findings R-40 to R-48 in [the playtest findings](docs/review/06-playtest.md); proposals P-19 to P-23 in [Proposals](docs/review/07-proposals.md), P-20 to P-26 and a starting grain of 20 adopted, game 4 in docs/playtests (R-67 to R-71); every weight in kilograms, coin included (R-55, R-67 corrected, P-31 no longer needed), tried in game 5 (R-72 to R-74); game 6 played all 24 rounds on them with the dwarf's Sun-shy trait as printed (R-75 to R-78, P-32); P-27 (an unpaid toll is a debt) and P-28 (a dwarf town's mine makings) adopted; P-29 and P-32 still awaiting the designer |
| 2 | Several markets and travel between them, playtested | **done** (awaiting the designer's say on P-24, P-25) | [#27](https://github.com/cdomotor-g/game1/issues/27) | Places and routes in [data/places.json](data/places.json), the day-length setting in [data/clock.json](data/clock.json); a market per place and a trader on the road in [docs/js/table.js](docs/js/table.js); game 2 in [docs/playtests](docs/playtests/2026-12-01-game-2.json); findings R-49 to R-57 in [the playtest findings](docs/review/06-playtest.md); P-24 and P-25 in [Proposals](docs/review/07-proposals.md) |
| 3 | The event cards, which the engine mostly cannot play yet | **under way** (movement, market, offer and some targeted cards played; strike, mine collapse, warehouse heist, camp fever, raiders, wandering wizard and the four prose-only offers still to do) | [#28](https://github.com/cdomotor-g/game1/issues/28) | Road and market cards in [docs/js/tableevents.js](docs/js/tableevents.js), every card checked by [tools/check-table-events.mjs](tools/check-table-events.mjs); roads laid hex by hex; game 3 in [docs/playtests](docs/playtests/2026-12-02-game-3.json); findings R-58 to R-63 and P-26 in [the playtest findings](docs/review/06-playtest.md) and [Proposals](docs/review/07-proposals.md) |
| 4 | The clock: day length, standing orders, catching up on missed days, the safety net | later | [#29](https://github.com/cdomotor-g/game1/issues/29) | |
| 5 | The 3D world for one player: one hex, buildings as cut-outs, day and night, the market as a stall | later | [#30](https://github.com/cdomotor-g/game1/issues/30) | |
| 6 | Computer-controlled players walking about in it | later | [#31](https://github.com/cdomotor-g/game1/issues/31) | |
| 7 | Two players on a server | later | [#32](https://github.com/cdomotor-g/game1/issues/32) | |
| 8 | Low-poly models | later | [#33](https://github.com/cdomotor-g/game1/issues/33) | |

The 3D work starts at step 5, once the engine can play a whole game across more than one market and the review's open proposals on the round have been settled.

**Now: steps 1 and 2 of 8 done (P-29, P-32, P-24 and P-25 await the designer); step 3 under way (movement, market and the four branch offers are played, with curdled brew and press gang; the rest of the targeted cards are not).** The last runs were a side job, the town mini-map board and its cards, including the blank YOUR TOWN card for each player (PRT-39); they moved no roadmap step. **Next: finish step 3 of 8 (the cards named above, and the R-76 and R-78 twin fixes), then step 4.**

Keep this file true: when a step moves, change its status and evidence here in the same commit.
