# Good to great: the online game

What would take the online game (the 3D world at [docs/world/](docs/world/index.html)) from good to great. It was written on 4 December 2026 after playing its first day, and compares it with other games, online and not. 51 ideas in 11 groups, ranked by impact.

On GitHub it is the epic [#34](https://github.com/cdomotor-g/game1/issues/34), with one epic per group and one issue per idea. It sits alongside [ROADMAP.md](ROADMAP.md), not on it; the **Together** stream is the roadmap's step 7.

**How the numbers work.** Every idea has a number like 2.3: group 2 (*Doing, not reading*), idea 3. These are this plan's own numbers, not Law clauses; a rule is still cited as Law 9.1.2. Ask for an idea, a group or a stream by its number or its name.

**Key.** Impact runs from ★ to ★★★★★. Size is a rough guess at the cost:

- **S** is one agent run, under 1% of a week.
- **M** is a solid session, 1–3% of a week.
- **L** is several sessions, 3–8% of a week.
- **XL** is its own roadmap, 10% of a week or more.

📜 means it needs a rules decision first. 🙋 means it needs you: a sign-in, money, your time or a decision.

**The rule every idea keeps.** The online game holds no rule of its own (design note 17): every move goes through `Table.act`, and anything new about the rules is a finding and a proposal in `docs/review/`, cited by Law clause first. Nothing marked 📜 is built until the designer adopts its proposal.

**Keep this file true.** When an idea lands, mark it done in its group's table and close its issue, in the same commit.

## What the online game was like on 4 December 2026

Played at The Vale with one computer player beside the town and one at the far end of the road.

- **The foundations are very strong.** One set of rules runs the game, the simulator and the server, so a cheating player gets nothing past it. Every game is stored as its seed (the number that fixes all its dice) plus its moves, so any game replays for free. There is a tutorial, three looks for the controls, real ground and sky, weather, wild animals, rooms you can walk into, and buildings you can 3D-print.
- **The start is a form.** Seven questions come before anything else, with no title, art or music.
- **The town was empty.** A flat green hex with three wooden boxes and a cart track. Your two workers are numbers on the bar, not people. (Wild animals, woods and weeds landed the same day, just after this was played.)
- **Playing means reading a list.** The Town Hall sheet has about 70 jobs and buildings, most greyed out with "short of 3 Logs".
- **The night is a log.** It printed "Market at vale: 0 of 0 lines moved" and "Wandering Wizard (#1): 1 Trade… or 2 Pass".
- **The score is not explained.** Both computer players scored 1,000 on day 1, I scored 0, and nothing said why.
- **The most unusual part is not online yet.** Heroes, monsters, quests, ships, the Atlas and the Odyssey are in the rules but not in the online game.

## Top picks, by impact

| Rank | # | Idea | Impact | Size | Stream | Issue |
|---|---|---|---|---|---|---|
| 1 | [11.1](#111-watch-five-new-players) | Watch five new players 🙋 | ★★★★★ | 🙋 | You | [#93](https://github.com/cdomotor-g/game1/issues/93) |
| 2 | [1.2](#12-always-one-goal-on-screen) | Always one goal on screen | ★★★★★ | M | Front Door | [#47](https://github.com/cdomotor-g/game1/issues/47) |
| 3 | [2.1](#21-workers-shown-as-people) | Workers shown as people | ★★★★★ | L | Living Town | [#50](https://github.com/cdomotor-g/game1/issues/50) |
| 4 | [2.2](#22-do-a-job-where-it-happens) | Do a job where it happens | ★★★★★ | L | Living Town | [#51](https://github.com/cdomotor-g/game1/issues/51) |
| 5 | [4.1](#41-a-daily-game-with-a-leaderboard) | A daily game with a leaderboard | ★★★★★ | S–M | Come Back | [#62](https://github.com/cdomotor-g/game1/issues/62) |
| 6 | [5.1](#51-put-the-server-online) | Put the server online 🙋 | ★★★★★ | M | Together | [#68](https://github.com/cdomotor-g/game1/issues/68) |
| 7 | [5.2](#52-slow-games-with-nudges) | Slow games with nudges | ★★★★★ | M | Together | [#69](https://github.com/cdomotor-g/game1/issues/69) |
| 8 | [6.2](#62-where-is-it-dearer-a-price-map) | Where is it dearer: a price map | ★★★★★ | M | Trader's Eye | [#75](https://github.com/cdomotor-g/game1/issues/75) |
| 9 | [3.2](#32-sail-the-atlas) | Sail the Atlas | ★★★★★ | XL | Adventure | [#58](https://github.com/cdomotor-g/game1/issues/58) |
| 10 | [3.5](#35-the-odyssey-as-a-story-mode) | The Odyssey as a story mode | ★★★★★ | XL | Adventure | [#61](https://github.com/cdomotor-g/game1/issues/61) |
| 11 | [2.7](#27-the-night-summary-as-a-morning-paper) | The night summary as a morning paper | ★★★★☆ | S | Front Door | [#56](https://github.com/cdomotor-g/game1/issues/56) |
| 12 | [7.1](#71-show-the-drawn-art-on-screen) | Show the drawn art on screen | ★★★★☆ | S | Front Door | [#78](https://github.com/cdomotor-g/game1/issues/78) |
| 13 | [2.5](#25-dice-you-can-see-rolling) | Dice you can see rolling | ★★★★☆ | S–M | Living Town | [#54](https://github.com/cdomotor-g/game1/issues/54) |

**Quick wins** (big change for small work): [1.1](#11-a-front-door-a-title-screen-and-one-play-button), [1.3](#13-say-why-the-score-moved), [2.7](#27-the-night-summary-as-a-morning-paper), [4.2](#42-share-a-game-as-a-link), [7.1](#71-show-the-drawn-art-on-screen), [7.4](#74-tidy-the-words-on-screen), [9.4](#94-speed-controls-in-solo).

## Streams: who can work at the same time

A stream is a set of ideas one agent chat can take on without treading on another's files. Groups say *what*; streams say *who and when*. On GitHub each stream is a label (`stream: front door` and so on).

Every stream pulls before it pushes (`git pull --rebase origin main`), puts a new screen in a new file and touches `docs/world/index.html` only to wire it in, and closes its issues as it goes.

| Stream | Ideas, in order | Start | Waits on |
|---|---|---|---|
| **Front Door** | [7.4](#74-tidy-the-words-on-screen), [2.7](#27-the-night-summary-as-a-morning-paper), [1.3](#13-say-why-the-score-moved), [7.1](#71-show-the-drawn-art-on-screen), [1.1](#11-a-front-door-a-title-screen-and-one-play-button), [9.4](#94-speed-controls-in-solo), [2.3](#23-rebuild-the-job-sheet), [1.2](#12-always-one-goal-on-screen), [1.4](#14-a-short-taster-game) | Now | Nothing. |
| **Living Town** | [2.5](#25-dice-you-can-see-rolling), [2.6](#26-every-action-leaves-a-mark), [2.1](#21-workers-shown-as-people), [2.2](#22-do-a-job-where-it-happens), [2.4](#24-a-birds-eye-view), [6.4](#64-see-trade-moving), [7.3](#73-life-in-the-scene), [7.2](#72-music-and-town-sounds) | Done: 2.5, 2.6, 2.1, 2.2, 2.4, 6.4, 7.3 and 7.2 (docs/js/townlife.js, groundwork.js, traffic.js, scenelife.js, music.js) | Nothing. |
| **Together** | [5.1](#51-put-the-server-online), [5.2](#52-slow-games-with-nudges), [5.3](#53-a-lobby), [11.3](#113-error-reports), [9.2](#92-accounts-and-saves-kept-online), [11.2](#112-anonymous-counts), [5.5](#55-talk-safely) | Now (5.1 is roadmap step 7) | Your Cloudflare sign-in to put the server online (5.1); your say on how people sign in (9.2). |
| **Come Back** | [4.2](#42-share-a-game-as-a-link), [4.3](#43-a-proper-ending-and-a-chronicle), [4.1](#41-a-daily-game-with-a-leaderboard), [11.4](#114-feed-online-games-into-the-review), [4.6](#46-seasons-and-special-weeks) | Now (the parts that live in the browser); the shared leaderboard after 5.1 | 5.1 for anything kept on the server. |
| **Trader's Eye** | [6.1](#61-a-price-board-you-can-read), [6.2](#62-where-is-it-dearer-a-price-map), [6.3](#63-a-route-planner), [5.4](#54-trade-between-players), [5.6](#56-computer-players-with-character) | Now | Nothing for the views; 5.4 is engine work and is played in text first. |
| **Adventure** ([ADVENTURE.md](ADVENTURE.md)) | [3.1](#31-your-hero-walks-the-world) ✓, [3.3](#33-unknown-ground-fills-in-as-you-walk), [3.2](#32-sail-the-atlas), [3.4](#34-monsters-and-battle-as-a-short-scene), [3.5](#35-the-odyssey-as-a-story-mode), [4.4](#44-deeds-worth-chasing), [4.5](#45-something-that-carries-between-games) | Now: its own roadmap is [ADVENTURE.md](ADVENTURE.md); 3.1 is done, 3.3 is played in text and drawn on the 3D page (steps 3 and 4 of 12), and 3.2 is played in text (step 5); the Atlas on screen next | Your say on each rule it proposes (P-46 to P-50, P-57 to P-60, P-64 and P-66 to P-81 now). |
| **Real Earth** | [8.2](#82-learn-as-you-go), [8.1](#81-play-where-you-live), [8.3](#83-real-seasons-by-latitude) | Now (8.2 first) | A person running `tools/earth/ground.py` for each new place (it needs the network). |
| **Reach** | [9.1](#91-phones-and-tablets), [9.3](#93-accessibility), [9.5](#95-other-languages) | After Front Door's quick wins land (it checks what they made) | Front Door's first run. |
| **Table Helper** | [10.1](#101-a-table-helper), [10.2](#102-print-your-town), [10.3](#103-a-scan-code-on-each-printed-card) | Now | Your say on where a scan code goes on a card (10.3). |
| **You** | [11.1](#111-watch-five-new-players) | Now | — |

What each stream is for, and where it works:

- **Front Door.** A stranger is playing within a minute, always knows what to do next, and every screen reads like a game rather than a log. Works in the 3D page's sheets and start screen: `docs/world/index.html`, `data/tutorial.json`, `docs/js/tutorial.js`, `docs/world/looks.css`, `docs/js/worldlooks.js`.
- **Living Town.** The town is a place where you see your people work, your goods pile up and your buildings rise, and where you play by acting in it. Works in the 3D scene: `docs/js/world.js` and new files beside it.
- **Together.** Two people in different houses play a whole game that fits around their lives, and the game tells them when it needs them. Works in the server: `tools/server.mjs`, its new home, `tools/check-server.mjs`, and the start sheet's "Play with another person".
- **Come Back.** Every game ends with something to keep and share, and there is a reason to come back tomorrow. Works in `docs/js/worldgame.js` and new files for the ending, the replay and the daily game.
- **Trader's Eye.** Buying cheap in one place and selling dear in another becomes the thing you learn by doing, with prices you can read at a glance. Works in new market views; `docs/js/table.js` for trade between players; `docs/js/bots.js` for computer players.
- **Adventure.** Heroes, voyages on the real winds, discovery, monsters and the Odyssey reach the online game, the same way the town did: rules played in text first, then the 3D. Works in new hero, voyage and battle parts of the engine (`docs/js/table.js` and beside it), `tools/play.mjs`, `docs/review/`.
- **Real Earth.** The real planet is the hook: real places teach as you reach them, and you can found a town where you live. Works in a journal view, `data/places.json`, `data/ground.json`; reads the maps.
- **Reach.** The game works on a phone, on a tablet, for colour-blind players and from the keyboard. Works in proofs at phone and tablet sizes, `docs/world/looks.css`, `docs/js/worldlooks.js`, a words file.
- **Table Helper.** The website helps the printed game at the table, and the online game gives back something you can print. Works in a new helper page; `tools/build-cards.mjs` for 10.3.
- **You.** The things only you can do: watch new players, sign in, and decide. Works in things only you can do: watching new players, sign-ins, money and decisions.

**Running several at once.** Front Door, Together, Trader's Eye and Table Helper share the fewest files, so they make a good first wave. Living Town and Adventure can join them; Living Town builds on the woods and weeds (`docs/js/flora.js`) that have just landed, and Adventure shares `docs/js/table.js` with Trader's Eye (5.4). Reach starts once Front Door's quick wins have landed.

## 1. The first ten minutes

A stranger is playing within a minute and knows what to do next. Epic: [#35](https://github.com/cdomotor-g/game1/issues/35).

| # | Idea | Impact | Size | Stream | Status | Issue |
|---|---|---|---|---|---|---|
| [1.1](#11-a-front-door-a-title-screen-and-one-play-button) | A front door: a title screen and one Play button | ★★★★☆ | S | Front Door | done | [#46](https://github.com/cdomotor-g/game1/issues/46) |
| [1.2](#12-always-one-goal-on-screen) | Always one goal on screen | ★★★★★ | M | Front Door | done | [#47](https://github.com/cdomotor-g/game1/issues/47) |
| [1.3](#13-say-why-the-score-moved) | Say why the score moved | ★★★★☆ | S | Front Door | done | [#48](https://github.com/cdomotor-g/game1/issues/48) |
| [1.4](#14-a-short-taster-game) | A short taster game 📜 | ★★★☆☆ | S | Front Door | proposed: P-55, waiting for your say | [#49](https://github.com/cdomotor-g/game1/issues/49) |

### 1.1 A front door: a title screen and one Play button

Impact ★★★★☆ · size S (one agent run, under 1% of a week) · stream **Front Door** · Sonnet5 / Med · [#46](https://github.com/cdomotor-g/game1/issues/46)

**The idea.** A title screen with a drawn plate and the game's name, and one big **Play** button with good defaults. The seven start questions move behind "More choices".

**Why.** Successful online games have a stranger playing within 30 seconds. A form loses people before they see the world.

**Done when:**

- Opening `docs/world/` shows a title with a drawn plate (its JPEG copy in `docs/book/art/`, never the PNG), the game's name and one Play button.
- Play starts a game on sensible defaults (the tutorial on for a first visit; computer players beside and down the road); "Carry on" shows when a game is saved.
- Every choice the start sheet has today is still there behind "More choices", and "Play with another person" still works.
- `tools/tutorial-proof.mjs` and `tools/check-world.mjs` pass, and a screenshot of the new front door is in the run's reply.

**Starts after:** Nothing. Leave a quiet slot for music (7.2).

### 1.2 Always one goal on screen

Impact ★★★★★ · size M (a solid session, 1–3% of a week) · stream **Front Door** · Sonnet5 / High · [#47](https://github.com/cdomotor-g/game1/issues/47)

**The idea.** One goal on screen at all times, such as "Sow a farm before the grain runs out", then "Sell something at the stall". The goals form a chain kept as data, and they carry on after the tutorial's first day.

**Why.** The early quests in Stardew Valley and Anno mean the player never wonders "what now?". Today the tutorial ends and the field is empty.

**Done when:**

- A goal card on screen names the next useful thing and ticks itself off when the table says it happened (read off the moves, the way the tutorial is).
- The chain is data beside `data/tutorial.json`, every number a token read off the data and every rule cited by Law clause, and it is checked in CI the way `tools/check-tutorial.mjs` checks the tutorial.
- Goals are advice, never rules: they give no points and nothing the table does not already give.
- Once the first chain is done, goals come from the town's state (food running short gives "Get food in").

**Starts after:** Nothing. It sits beside the tutorial.

### 1.3 Say why the score moved

Impact ★★★★☆ · size S (one agent run, under 1% of a week) · stream **Front Door** · Sonnet5 / Med · [#48](https://github.com/cdomotor-g/game1/issues/48)

**The idea.** When anyone's score moves, say why at once ("+1,000: Berga raised a hut"), with a breakdown on the score dial.

**Why.** On day 1 both computer players had 1,000 and I had 0, and nothing said why.

**Done when:**

- Every score change for any seat shows a short note: who, how much and why (Law 1.6.1, the V columns; `data/score.json`).
- Clicking the score dial lists your points by where they came from.
- The others' scores in the stock box say their last reason.

**Starts after:** Nothing.

### 1.4 A short taster game

Impact ★★★☆☆ · size S (one agent run, under 1% of a week) · stream **Front Door** · Sonnet5 / Med · [#49](https://github.com/cdomotor-g/game1/issues/49) 📜

**The idea.** A shorter first game (say 8 days) that ends in one sitting.

**Why.** 24 days at 15 minutes a day is six hours. A first game should finish in one sitting.

**Done when:**

- A finding and a proposal in `docs/review/` (the next free R- and P- numbers) set out a short game as a rule: its length, and what moves with it (the last night's hunger, the second event card from round 13, the score scale).
- Nothing is built until the designer adopts it. Then it becomes data, a chapter sentence, a Law amendment and a start-sheet choice.

**Starts after:** Your say on the proposal.

## 2. Doing, not reading

You play by acting in the world and watching it answer, not by reading lists. Epic: [#36](https://github.com/cdomotor-g/game1/issues/36).

| # | Idea | Impact | Size | Stream | Status | Issue |
|---|---|---|---|---|---|---|
| [2.1](#21-workers-shown-as-people) | Workers shown as people | ★★★★★ | L | Living Town | **done** | [#50](https://github.com/cdomotor-g/game1/issues/50) |
| [2.2](#22-do-a-job-where-it-happens) | Do a job where it happens | ★★★★★ | L | Living Town | **done** | [#51](https://github.com/cdomotor-g/game1/issues/51) |
| [2.3](#23-rebuild-the-job-sheet) | Rebuild the job sheet | ★★★★☆ | M | Front Door | done | [#52](https://github.com/cdomotor-g/game1/issues/52) |
| [2.4](#24-a-birds-eye-view) | A bird's-eye view | ★★★★☆ | M | Living Town | **done** | [#53](https://github.com/cdomotor-g/game1/issues/53) |
| [2.5](#25-dice-you-can-see-rolling) | Dice you can see rolling | ★★★★☆ | S–M | Living Town | **done** | [#54](https://github.com/cdomotor-g/game1/issues/54) |
| [2.6](#26-every-action-leaves-a-mark) | Every action leaves a mark | ★★★★☆ | M | Living Town | **done** | [#55](https://github.com/cdomotor-g/game1/issues/55) |
| [2.7](#27-the-night-summary-as-a-morning-paper) | The night summary as a morning paper | ★★★★☆ | S | Front Door | done | [#56](https://github.com/cdomotor-g/game1/issues/56) |

### 2.1 Workers shown as people

Impact ★★★★★ · size L (several sessions, 3–8% of a week) · stream **Living Town** · Opus5 / High · [#50](https://github.com/cdomotor-g/game1/issues/50)

**The idea.** Show your workers as people. They walk to the job, chop, dig and carry, with their hours ticking down over their heads.

**Why.** In Banished, The Settlers and RimWorld, watching your people work *is* the game. Today a worker is a number on the bar.

**Done when:**

- Every worker in your town is a figure in the world, drawn through the one slot that says how a thing looks (a cut-out now, a model later).
- When hours are spent on a job, a worker walks to where it is done and is seen doing it, with the hours left over their head.
- Idle, hungry and unhappy workers look it (standing about when unrest is high).
- No rule moves: the figures only show what the table already decided through `Table.act`. `tools/check-world.mjs` passes.

**Starts after:** Nothing; builds on the wild animals (commit 4cb6946) and the woods and weeds (commit d4720e6).

**Done.** Every worker at home is a 3D person of their people, built like the animals (`personModel` in data/components.json, `form` on each people in data/peoples.json), in their people's colour; you asked for models rather than cut-outs. When the table spends hours, the hours come off each worker's own die in turn, and those workers walk to where the job is done (the tree, the weeds, the building, the field, the site, the stall) and do it with the tool's motion (`motion` in data/tools.json), with their hours left over their heads, then carry what it made to its pile. A town with unrest or short of tonight's food stands about slumped; at the riot line they shake a fist. Your trader and the other players are people too; a hero keeps their card. In [docs/js/townlife.js](docs/js/townlife.js), photographed by `tools/townlife-proof.mjs`, checked by `tools/check-world.mjs`.

### 2.2 Do a job where it happens

Impact ★★★★★ · size L (several sessions, 3–8% of a week) · stream **Living Town** · Opus5 / High · [#51](https://github.com/cdomotor-g/game1/issues/51)

**The idea.** Walk to the thing a job is done to and start it there. Felling a tree in your wood and pulling weeds already work this way (commit d4720e6); the rest of the jobs follow. The Town Hall list stays as a shortcut.

**Why.** In Stardew Valley and Valheim the world is the menu.

**Done when:**

- Each job on the ground (gather stone, forage, dig clay, cut peat and the rest) starts from the thing it is done to, as felling, weeding and hunting already do, with the hours and what it gives shown before you press.
- A building's own jobs start at the building.
- The move is the same `Table.act` move the list makes; `tools/check-world.mjs` plays a day both ways and gets the same town.

**Starts after:** 2.1 makes it look right, but it can start alone.

**Done.** Every job on the land has the thing it is done to standing in your hex: loose stone, deadwood, a peat bank, a landing at the water, bramble and berry, a patch of herbs, dug ground. Which one is the recipe's own `mark` (data/recipes.json) and how it is drawn is `townLife.ground` in data/components.json. A mark stands only where your ground really allows its job, so a town on open grass has no stone and no peat, and the landing stands only where water is in sight. Walk up to one and the prompt names the job with its hours and what it gives; E opens it, and Do it is the same move the town's list makes. The workers walk there and do it. A tree now also offers the wood's other jobs (clearing, hewing). A building's own jobs already opened at the building. `tools/check-world.mjs` plays a day both ways (from the list, from the marks) and gets the same town. In [docs/js/groundwork.js](docs/js/groundwork.js).

### 2.3 Rebuild the job sheet

Impact ★★★★☆ · size M (a solid session, 1–3% of a week) · stream **Front Door** · Sonnet5 / High · [#52](https://github.com/cdomotor-g/game1/issues/52)

**The idea.** Fold away what you can't do, show what each job gives ("2h → 1 Log"), group the jobs by aim (Food, Build, Make, Trade), and make "short of 3 Logs" a link to where logs come from.

**Why.** The recipe books in Factorio and Minecraft. Today the sheet is about 70 rows, most of them greyed out.

**Done when:**

- The sheet opens on what you can do now; what you can't sits folded under "Not yet", each with what it is short of.
- Every job shows hours in and goods out, read off `data/recipes.json` through the engine, nothing typed.
- "Short of 3 Logs" opens the jobs and trades that would get them.
- Grouped by aim, with a search box. Screenshots before and after in the reply.

**Starts after:** Nothing.

### 2.4 A bird's-eye view

Impact ★★★★☆ · size M (a solid session, 1–3% of a week) · stream **Living Town** · Sonnet5 / High · [#53](https://github.com/cdomotor-g/game1/issues/53)

**The idea.** Lift up over the town and the road to manage it, then drop back down to walk.

**Why.** Nearly every town-building game is seen from above, because managing is easier that way. First person stays for wandering.

**Done when:**

- A key and a button lift the camera to an overview of your hex and the road; click a building or a site to open it.
- A smooth flight between the two, with the choice kept in the browser.
- Works with touch (a pinch or a button).

**Starts after:** Nothing.

**Done.** **From above** on the bar, the V key, or a pinch on a phone lifts the view straight up over where you stand in about a second, looking down the way you face; a spread of two fingers, V again or **On foot** brings you down. Up there the walking keys move you about faster, a click or a tap opens whatever it lands on (a building, a site, a crop, a mark, another player's town) and E opens what the pointer rests on. The haze is pushed back so your hex and the road show. The choice is kept in the browser. The heights are `townLife.aloft` in data/components.json; in [docs/js/world.js](docs/js/world.js).

### 2.5 Dice you can see rolling

Impact ★★★★☆ · size S–M (one or two runs, about 1% of a week) · stream **Living Town** · Sonnet5 / Med · [#54](https://github.com/cdomotor-g/game1/issues/54)

**The idea.** Each morning the labour dice tumble on a tray. At night the blue, red and green market dice roll for a good you hold.

**Why.** The dice are the game's ritual and its maths lesson (Law 1.1.3.3), and online you never see them.

**Done when:**

- The morning shows one die per worker landing on the faces the engine rolled. The seed decides; the animation only shows it.
- The night shows at least one market roll as dice, with the sum read off the swing ruler (Law 1.1.3.3).
- It can be skipped or sped up, and is off under "less motion" (9.3).

**Starts after:** Nothing.

**Done.** Each morning one die per worker at home tumbles in a tray at the foot of the view and lands on the face the table rolled; each night the blue, red and green dice of one good you hold (or the line that moved most) land the same way, with the sum read off the swing ruler, before the night sheet opens. A click, a tap or the space bar hurries them; Settings has Dice: roll, roll fast or off; under "less motion" they are shown landed, never tumbling. The engine now hands each die's face to the screen as it rolls (the same throws, so no game changes). `tools/townlife-proof.mjs` checks every face against the table.

### 2.6 Every action leaves a mark

Impact ★★★★☆ · size M (a solid session, 1–3% of a week) · stream **Living Town** · Sonnet5 / High · [#55](https://github.com/cdomotor-g/game1/issues/55)

**The idea.** A log pile grows when you fell, scaffolding rises over the build days, crops come up in stages, coins clink at the stall.

**Why.** Townscaper and Animal Crossing: cause and effect you can see teaches without words.

**Done when:**

- Stock shows in the world as piles that grow and shrink with the stockpile (logs, stone, sacks of grain).
- A building under construction shows its progress in stages; a sown crop shows how far it has grown.
- A sound and a small pop for each sale and each job done.

**Starts after:** Nothing.

**Done.** The town's stock stands in piles on an arc round the middle of the hex, one piece a unit (logs stacked, stone in blocks, grain in sacks, barrels, crates and the rest, by the good's unit, coloured by its category), growing and shrinking with the stockpile, each with its name and count. A building site rises in stages inside its scaffolding as its build points come in, and a sown crop is a bed of plants grown to the share of its rounds gone, gold when ripe. Every job and sale leaves a small rising mark where it was made (+2 Logs, +12¤) with a soft sound when sounds are on.

### 2.7 The night summary as a morning paper

Impact ★★★★☆ · size S (one agent run, under 1% of a week) · stream **Front Door** · Sonnet5 / Med · [#56](https://github.com/cdomotor-g/game1/issues/56)

**The idea.** "While you slept": what the town ate, which prices moved (with arrows), what the cards did and who scored, all in plain names.

**Why.** Frostpunk's day report, Civilization's turn summary. Today it prints lines like "Market at vale: 0 of 0 lines moved" and "(#1): 1 … or 2 …".

**Done when:**

- The night sheet is a short paper in sections (Your town, The market, The cards, The others), most important first.
- Places, goods and cards by their names: no ids, no "#1", no "1 … or 2 …". A card that asks you is a button.
- A price that moved shows an arrow and its new figure.
- `tools/check-world.mjs` passes, and a screenshot is in the reply.

**Starts after:** Nothing.

## 3. The adventure, online

The part no other game has: heroes, voyages on real winds, discovery, monsters and the Odyssey. The town engine (`docs/js/table.js`) does not play any of these yet, so each starts the way roadmap steps 1 to 4 did: rules played in text, findings in the review, then the 3D. Epic: [#37](https://github.com/cdomotor-g/game1/issues/37).

| # | Idea | Impact | Size | Stream | Status | Issue |
|---|---|---|---|---|---|---|
| [3.1](#31-your-hero-walks-the-world) | Your hero walks the world | ★★★★☆ | M–L | Adventure | done | [#57](https://github.com/cdomotor-g/game1/issues/57) |
| [3.2](#32-sail-the-atlas) | Sail the Atlas | ★★★★★ | XL | Adventure | open | [#58](https://github.com/cdomotor-g/game1/issues/58) |
| [3.3](#33-unknown-ground-fills-in-as-you-walk) | Unknown ground fills in as you walk | ★★★★☆ | L | Adventure | done | [#59](https://github.com/cdomotor-g/game1/issues/59) |
| [3.4](#34-monsters-and-battle-as-a-short-scene) | Monsters, and battle as a short scene | ★★★☆☆ | L | Adventure | open | [#60](https://github.com/cdomotor-g/game1/issues/60) |
| [3.5](#35-the-odyssey-as-a-story-mode) | The Odyssey as a story mode | ★★★★★ | XL | Adventure | open | [#61](https://github.com/cdomotor-g/game1/issues/61) |

### 3.1 Your hero walks the world

Impact ★★★★☆ · size M–L (one to several sessions, 2–6% of a week) · stream **Adventure** · Opus5 / High · [#57](https://github.com/cdomotor-g/game1/issues/57)

**The idea.** Your character card is your figure, with its tracks on screen, at home in your town or out on the road.

**Why.** Right now you are a floating camera. The design has a person with a history (Law Part 14, Heroes, vehicles and gear).

**Done when:**

- The table (`docs/js/table.js`) keeps a hero for each seat, played in text first (`tools/play.mjs`), with findings in the review.
- In the 3D world your figure is your character's plate, and the card's strip of tracks shows on screen.
- The hero eats at home, as the rules already say (`upkeep.food.atHome`).

**Starts after:** The stream's own roadmap (its first run).

**Done** (2026-12-04, Adventure steps 1 and 2 in [ADVENTURE.md](ADVENTURE.md)). The table keeps a hero for every seat ([docs/js/hero.js](docs/js/hero.js)), played in text first (`tools/play.mjs --heroes`, game 13) and checked in CI ([tools/check-heroes.mjs](tools/check-heroes.mjs)); the hero eats at home with the town and goes without on the road. On the 3D page your figure is your character's plate, in town or on the road, and the hero card shows the strip of tracks and opens the hero's sheet (Y). What the rules left unsaid is R-110 to R-115, with P-46 to P-50 for your say.

### 3.2 Sail the Atlas

Impact ★★★★★ · size XL (its own roadmap, 10% of a week or more) · stream **Adventure** · Opus5 / High · [#58](https://github.com/cdomotor-g/game1/issues/58)

**The idea.** Board a ship at a real port, spend days at sea on the real winds, and land somewhere real. The route maths already exists (`docs/js/atlas.js`).

**Why.** 80 Days and Sid Meier's Pirates! are the closest games to this one, and loved for exactly this.

**Done when:**

- A voyage is an order set by day and moved each night (design note 17), played in the text engine first.
- The Atlas and the Mediterranean board can be opened as a map in the game; a ship shows its course and the days left.
- Arriving opens the far port's market.
- The wind cost stays an example until a chapter adopts it (#22).

**Starts after:** 3.1. **Related:** [#20](https://github.com/cdomotor-g/game1/issues/20), [#22](https://github.com/cdomotor-g/game1/issues/22).

### 3.3 Unknown ground fills in as you walk

Impact ★★★★☆ · size L (several sessions, 3–8% of a week) · stream **Adventure** · Opus5 / High · [#59](https://github.com/cdomotor-g/game1/issues/59)

**The idea.** The d20 discovery tables as a hidden map that clears as you walk (Law 11.1.1).

**Why.** The hidden map in Civilization and Valheim gives you the pull of the next hill.

**Done when:**

- Each leg's end rolls on the discovery table (Law 11.1.1) in the engine, played in text first.
- The map shows hexes nobody has walked as hidden, and walked ones drawn.
- What a roll leaves behind (a lair, ruins, a trader) stands in the world where it was found.

**Starts after:** 3.1.

**Done.** Each leg a hero ends on the road rolls the discovery table in the engine (ADVENTURE.md step 3). On the 3D page the road out of a town is laid as its hexes: blank parchment, grid showing and the road dotted across, wherever your own hero has not walked, and on the ground you have walked a lair stands as its monster's card, a cave mouth as a mound with a doorway and a trace as a cairn (step 4). Each player sees only their own hero's walk; the table never hides ground, so that difference is R-128 and P-64 for the designer.

### 3.4 Monsters, and battle as a short scene

Impact ★★★☆☆ · size L (several sessions, 3–8% of a week) · stream **Adventure** · Sonnet5 / High · [#60](https://github.com/cdomotor-g/game1/issues/60)

**The idea.** The battle roll played as a short scene: blue against red, the same sum as the market (Law 1.1.3.3; Part 12, Battle).

**Why.** One rule teaching two things. Slay the Spire made a card fight gripping.

**Done when:**

- Battle is in the engine, played in text first.
- A fight is a short scene with the monster's plate, the dice and the sum shown.
- A monster met on the road is run like a player, as the board game does.

**Starts after:** 3.1.

### 3.5 The Odyssey as a story mode

Impact ★★★★★ · size XL (its own roadmap, 10% of a week or more) · stream **Adventure** · Opus5 / High · [#61](https://github.com/cdomotor-g/game1/issues/61)

**The idea.** Campaign I played online: chapter cards in order, choices, and the drawn cast.

**Why.** 80 Days and Heaven's Vault: a story on a real map is the strongest form of teaching there is.

**Done when:**

- Part 15 (Quests and campaigns) played by the engine chapter by chapter, in text first.
- A story screen reads each chapter card with its plate and its choices.
- One to five players, as Law 1.2.1 says the Odyssey seats.

**Starts after:** 3.1 and 3.2. **Related:** [#11](https://github.com/cdomotor-g/game1/issues/11).

## 4. Reasons to come back

Something to come back for tomorrow, and something to show a friend. Epic: [#38](https://github.com/cdomotor-g/game1/issues/38).

| # | Idea | Impact | Size | Stream | Status | Issue |
|---|---|---|---|---|---|---|
| [4.1](#41-a-daily-game-with-a-leaderboard) | A daily game with a leaderboard | ★★★★★ | S–M | Come Back | open | [#62](https://github.com/cdomotor-g/game1/issues/62) |
| [4.2](#42-share-a-game-as-a-link) | Share a game as a link | ★★★☆☆ | S | Come Back | open | [#63](https://github.com/cdomotor-g/game1/issues/63) |
| [4.3](#43-a-proper-ending-and-a-chronicle) | A proper ending and a chronicle | ★★★★☆ | M | Come Back | open | [#64](https://github.com/cdomotor-g/game1/issues/64) |
| [4.4](#44-deeds-worth-chasing) | Deeds worth chasing 📜 | ★★★☆☆ | M | Adventure | open | [#65](https://github.com/cdomotor-g/game1/issues/65) |
| [4.5](#45-something-that-carries-between-games) | Something that carries between games 📜 | ★★★★☆ | M–L | Adventure | open | [#66](https://github.com/cdomotor-g/game1/issues/66) |
| [4.6](#46-seasons-and-special-weeks) | Seasons and special weeks | ★★★☆☆ | M | Come Back | open | [#67](https://github.com/cdomotor-g/game1/issues/67) |

### 4.1 A daily game with a leaderboard

Impact ★★★★★ · size S–M (one or two runs, about 1% of a week) · stream **Come Back** · Sonnet5 / High · [#62](https://github.com/cdomotor-g/game1/issues/62)

**The idea.** The same seed for everyone each day, and one leaderboard. The server checks a score by replaying its moves, so it cannot be faked.

**Why.** Wordle, Slay the Spire's daily run. Almost free here, because every game is already a seed plus its moves.

**Done when:**

- A "Today's game" button starts the day's seed: the same place, people and computer players for everyone.
- Your best daily score is kept in the browser at once.
- Once the server has a home (5.1), the page sends the seed and moves, and the server replays them and records the score only if it matches.
- The seed comes from the day's date, never from the player's clock alone.

**Starts after:** 5.1, for the shared leaderboard only.

### 4.2 Share a game as a link

Impact ★★★☆☆ · size S (one agent run, under 1% of a week) · stream **Come Back** · Sonnet5 / Med · [#63](https://github.com/cdomotor-g/game1/issues/63)

**The idea.** A link that replays any finished game, day by day.

**Why.** The same seed-and-moves trick. Every shared link is free advertising.

**Done when:**

- At the end, and at any time, "Share" gives a link holding the game (its seed and moves, packed into the link, or kept on the server once 5.1 lands).
- Opening it plays the game back in watch mode, with play, pause and speed.
- Nothing private in the link; the name the player typed is optional.

**Starts after:** Nothing.

### 4.3 A proper ending and a chronicle

Impact ★★★★☆ · size M (a solid session, 1–3% of a week) · stream **Come Back** · Sonnet5 / High · [#64](https://github.com/cdomotor-g/game1/issues/64)

**The idea.** The score broken down; graphs of coin, people and prices over the 24 days; the best moment; and a short written chronicle of your town to share.

**Why.** Civilization's end graphs, and the stories Crusader Kings and Dwarf Fortress tell.

**Done when:**

- After the last night, an ending sheet: final scores, each seat's points by source, and graphs over the days.
- A chronicle of a few paragraphs, written from the game's own moves and night logs, in plain words, with nothing invented.
- It can be saved as a page or a picture to share.

**Starts after:** Nothing.

### 4.4 Deeds worth chasing

Impact ★★★☆☆ · size M (a solid session, 1–3% of a week) · stream **Adventure** · Sonnet5 / Med · [#65](https://github.com/cdomotor-g/game1/issues/65) 📜

**The idea.** Goals beside the score, such as "Fed the town through a famine" or "Sold glass in three markets".

**Why.** Achievements give a second set of goals. The rules already have deeds and fame (Law 1.6.1.7; Part 16, A hero's career).

**Done when:**

- A list of deeds kept as data, earned off the moves and shown when earned.
- A deed that gives fame or points goes through the review as a proposal first; until then it is a badge only.

**So far.** Twenty-four medals, badges only, are built and switched off ([P-126](docs/review/07-proposals.md), `?medals=on` tries them). The word is *medals*, since *deeds* already means what levels a hero.

**Starts after:** Your say, if a deed is to score.

### 4.5 Something that carries between games

Impact ★★★★☆ · size M–L (one to several sessions, 2–6% of a week) · stream **Adventure** · Opus5 / High · [#66](https://github.com/cdomotor-g/game1/issues/66) 📜

**The idea.** Your hero's career and level carried from game to game, and an album of every card you have met with its drawn plate.

**Why.** Hearthstone's card collection, a Pokédex. The art is a collection waiting to be collected.

**Done when:**

- An album of the cards met in play, each with its plate (the JPEG copy). This part needs no rule.
- A hero who carries level and deeds from game to game is a rule (Part 16): a proposal first.
- Kept in the browser until accounts land (9.2), then with the account.

**Starts after:** Your say on the carried-over hero; 9.2 for keeping it online.

### 4.6 Seasons and special weeks

Impact ★★★☆☆ · size M (a solid session, 1–3% of a week) · stream **Come Back** · Sonnet5 / Med · [#67](https://github.com/cdomotor-g/game1/issues/67)

**The idea.** A fortnight with a special card mix or a featured place, and real-calendar seasons.

**Why.** Live games keep a reason to return without new rules every week.

**Done when:**

- A season is data: its dates, a featured place, and a card mix within what the rules allow. A mix that changes a rule is a proposal.
- The front door says which season it is, and the daily game (4.1) uses it.

**Starts after:** 4.1.

## 5. Playing together

Two people in different houses play a game that fits around their lives. Epic: [#39](https://github.com/cdomotor-g/game1/issues/39).

| # | Idea | Impact | Size | Stream | Status | Issue |
|---|---|---|---|---|---|---|
| [5.1](#51-put-the-server-online) | Put the server online 🙋 | ★★★★★ | M | Together | open | [#68](https://github.com/cdomotor-g/game1/issues/68) |
| [5.2](#52-slow-games-with-nudges) | Slow games with nudges | ★★★★★ | M | Together | open | [#69](https://github.com/cdomotor-g/game1/issues/69) |
| [5.3](#53-a-lobby) | A lobby | ★★★★☆ | M | Together | open | [#70](https://github.com/cdomotor-g/game1/issues/70) |
| [5.4](#54-trade-between-players) | Trade between players | ★★★★☆ | M | Trader's Eye | done | [#71](https://github.com/cdomotor-g/game1/issues/71) |
| [5.5](#55-talk-safely) | Talk safely | ★★★☆☆ | S–M | Together | open | [#72](https://github.com/cdomotor-g/game1/issues/72) |
| [5.6](#56-computer-players-with-character) | Computer players with character | ★★★☆☆ | M | Trader's Eye | done | [#73](https://github.com/cdomotor-g/game1/issues/73) |

### 5.1 Put the server online

Impact ★★★★★ · size M (a solid session, 1–3% of a week) · stream **Together** · Sonnet5 / High · [#68](https://github.com/cdomotor-g/game1/issues/68) 🙋

**The idea.** The referee server gets an always-on home. Your pick was a Cloudflare Worker, with one Durable Object (an always-on box for a single game) per game.

**Why.** This is roadmap step 7 (#32), and most of group 5 needs it.

**Done when:**

- What `tools/server.mjs` decides (a game kept as its seed and moves, every move tried on the server's own copy, a join code and a private token per seat, the night called by the server) runs on the new home, unchanged.
- `tools/check-server.mjs`, or its twin, passes against it locally.
- Deployed once you sign in; the start sheet's "Play with another person" points at it.
- `ROADMAP.md` step 7 updated in the same commit.

**Starts after:** Your Cloudflare sign-in, to deploy. **Related:** [#32](https://github.com/cdomotor-g/game1/issues/32).

### 5.2 Slow games with nudges

Impact ★★★★★ · size M (a solid session, 1–3% of a week) · stream **Together** · Sonnet5 / High · [#69](https://github.com/cdomotor-g/game1/issues/69)

**The idea.** A day lasts a real day, and you get a nudge (in the browser, or by email if you ask) when a card asks you, your trader arrives or the day is closing.

**Why.** Words With Friends, Polytopia. Standing orders and the safety net (Law 4.5.5.1) were designed for exactly this.

**Done when:**

- A "one real day" day length on the start sheet for server games (day length is a setting, not a rule).
- Browser notifications for: a card asks you, your trader arrived, the day ends within the hour, a new day has begun.
- Email only if a player gives an address and asks for it, never otherwise.

**Starts after:** 5.1.

### 5.3 A lobby

Impact ★★★★☆ · size M (a solid session, 1–3% of a week) · stream **Together** · Sonnet5 / High · [#70](https://github.com/cdomotor-g/game1/issues/70)

**The idea.** Open games, invite by link, rematch. A computer player holds a seat until a friend arrives.

**Why.** Board Game Arena. Today you make a game's link by hand.

**Done when:**

- A page lists open games to join and your own games in progress.
- Make a game in two clicks and copy an invite link.
- A seat nobody has taken yet is played by a computer player until somebody joins.
- Rematch with the same people.

**Starts after:** 5.1.

### 5.4 Trade between players

Impact ★★★★☆ · size M (a solid session, 1–3% of a week) · stream **Trader's Eye** · Opus5 / High · [#71](https://github.com/cdomotor-g/game1/issues/71)

**The idea.** An offer window ("8 grain for 30 coin?"), as Law 9.1.2 already allows.

**Why.** Trading is Catan's social heart. It is in the rules but not on screen.

**Done when:**

- The table (`docs/js/table.js`) has offer, accept and refuse moves between two seats who can reach each other (Law 9.1.2: any goods, any coin, any price, no spread), played in text first, with findings in the review.
- The 3D page shows offers made to you and lets you make one.
- Computer players answer offers by one fixed rule in `docs/js/bots.js`.
- Works through the server, every move refereed.

**Starts after:** Nothing for the solo game; 5.1 for two people.

**Done.** Offer, accept, decline and take back are table moves (`docs/js/table.js`), played in text first; an offer lapses at nightfall. A computer player answers at once, by one fixed rule (`answerOffer` in `docs/js/bots.js`). The Markets sheet has a fourth tab, **Deals** (`docs/js/dealviews.js`). The server referees every move. Checked by `tools/check-trade.mjs` in CI and photographed in two browsers by `tools/deals-proof.mjs`. Findings R-117 to R-120. Proposals P-52 (towns at one place deal), P-53 (a trader deals where it stands) and P-54 (a gift stays a deal) wait for the designer: until P-53, the only deals are between towns at one place.

### 5.5 Talk safely

Impact ★★★☆☆ · size S–M (one or two runs, about 1% of a week) · stream **Together** · Sonnet5 / Med · [#72](https://github.com/cdomotor-g/game1/issues/72)

**The idea.** Stock phrases and a noticeboard first ("Buying stone", "Good luck"); open chat later.

**Why.** Stock phrases need no moderating (Hearthstone, Journey).

**Done when:**

- A small set of stock phrases kept as data, passed along by the server and never a rule.
- A noticeboard at the market: "Buying X", "Selling Y at Z".
- Open chat is a later decision, because it needs moderating.

**Starts after:** 5.1.

### 5.6 Computer players with character

Impact ★★★☆☆ · size M (a solid session, 1–3% of a week) · stream **Trader's Eye** · Sonnet5 / High · [#73](https://github.com/cdomotor-g/game1/issues/73)

**The idea.** Names, faces, a temperament (hoarder, merchant, builder), a difficulty setting and the odd spoken line.

**Why.** Civilization's leaders. Today the computer players share one fixed strategy.

**Done when:**

- A few temperaments, each a set of weights on the one strategy in `docs/js/bots.js` (kept once, played by the simulator and the page), never a rule of its own.
- `tools/simulate.mjs` reports how each does, so none is broken.
- Difficulty is chosen on the start sheet, and each computer player says a line now and then (kept as data).

**Starts after:** Nothing.

**Done.** Every number the one strategy in `docs/js/bots.js` weighs is read off a *mind*: the strategy's own numbers in `data/temperaments.json`, moved by the **temperament** its character card names (`characters[].temperament`) and by the **difficulty** its seat was given. Four temperaments: *steady* (the strategy as it was), *hoarder* (a deeper store of food and coin, sells late, wants the better end of a deal), *merchant* (sells spare goods as well as food, sends a trader for a smaller gain, takes a deal a little under even) and *builder* (buys what its next building is short of at its own market). Three difficulties: *gentle* (works about half of each day, once its food is safe, and never trades down the road), *fair* (three quarters, the start sheet's default) and *sharp* (every hour, how computer players always played, and what a game kept before this plays). A temperament changes how a computer player chooses, never what it may do; deals weigh it too (`dealMargin`). The faces are the characters' own drawn plates, so nothing new was drawn. On the 3D page (`docs/js/botcharacter.js`) the start sheet chooses how hard they play and shows who they are, face and temperament; now and then one of them says a line (at most one a day each, the same line for the same day and seat), with its face, and it always answers your offer in its own words. `tools/simulate.mjs` plays every temperament at every difficulty and fails if one is broken; checked by `tools/check-world.mjs` and `tools/check-trade.mjs` in CI, photographed by `tools/characters-proof.mjs`. **Follow-on, done:** computer players make offers of their own (`makeOffers` in `docs/js/bots.js`, weights `offersFood`, `offersGoods`, `offersBuy`, `offerQty`, `offerMarkup`, `offerReach` in `data/temperaments.json`): to a town at their own place, at the ledger price, each temperament by its own weights, through `Table.act`; a gentle player makes none. Checked in `tools/check-trade.mjs`, photographed in `tools/characters-proof.mjs`. **Second follow-on, done:** a computer player learns who takes what from how neighbours answered its own earlier offers (the table keeps each answered offer in `t.deals`; `learned` and `whomFor` in `docs/js/bots.js`; weights `learns`, `learnPatience`, `learnMemory`): it asks a neighbour that took that kind of offer first, one it has not tried next, and leaves alone one that refused it `learnPatience` times running in the last `learnMemory` rounds. It never looks at what a neighbour holds. Steady, hoarder and builder learn; merchant, who already asks two neighbours, does not. Over 40 games the offers taken went from 27% to 32% (the earlier "about 1 in 7" was counted from town logs, which are trimmed). Scores did not move on average. Still open: haggling (a counter-offer needs a rule decision first).

## 6. Trade at the centre

Buying cheap in one place and selling dear in another is the lesson, learned by doing. Epic: [#40](https://github.com/cdomotor-g/game1/issues/40).

| # | Idea | Impact | Size | Stream | Status | Issue |
|---|---|---|---|---|---|---|
| [6.1](#61-a-price-board-you-can-read) | A price board you can read | ★★★★☆ | M | Trader's Eye | done | [#74](https://github.com/cdomotor-g/game1/issues/74) |
| [6.2](#62-where-is-it-dearer-a-price-map) | Where is it dearer: a price map | ★★★★★ | M | Trader's Eye | done | [#75](https://github.com/cdomotor-g/game1/issues/75) |
| [6.3](#63-a-route-planner) | A route planner | ★★★★☆ | M | Trader's Eye | done | [#76](https://github.com/cdomotor-g/game1/issues/76) |
| [6.4](#64-see-trade-moving) | See trade moving | ★★★☆☆ | M | Living Town | **done** | [#77](https://github.com/cdomotor-g/game1/issues/77) |

### 6.1 A price board you can read

Impact ★★★★☆ · size M (a solid session, 1–3% of a week) · stream **Trader's Eye** · Sonnet5 / Med · [#74](https://github.com/cdomotor-g/game1/issues/74)

**The idea.** An arrow and a small line chart for each good, from the ledger's history.

**Why.** Patrician, Offworld Trading Company.

**Done when:**

- At the stall and on a market sheet, each good shows its price, this round's move as an arrow, and a small chart of the past rounds.
- Read off the table's own ledger; nothing worked out twice.
- Works for every market you know.

**Starts after:** Nothing.

### 6.2 Where is it dearer: a price map

Impact ★★★★★ · size M (a solid session, 1–3% of a week) · stream **Trader's Eye** · Sonnet5 / High · [#75](https://github.com/cdomotor-g/game1/issues/75)

**The idea.** One good's price at every place you know, shown on the map.

**Why.** This *is* the buy-cheap, sell-dear-elsewhere lesson the design wants to teach.

**Done when:**

- Pick a good, and the region board shows its price at each market you know, with the cheapest and dearest marked.
- Only prices you could know (your markets, and those your traders have reached): no hidden information.
- It opens from the stall and from the stockpile.

**Starts after:** 6.1.

### 6.3 A route planner

Impact ★★★★☆ · size M (a solid session, 1–3% of a week) · stream **Trader's Eye** · Sonnet5 / High · [#76](https://github.com/cdomotor-g/game1/issues/76)

**The idea.** Buy here, sell there: see the days on the road, the risk and the profit, from the same journey maths.

**Why.** It turns a spreadsheet chore into a decision.

**Done when:**

- Choose a good, a market to buy at and one to sell at; see the days each way, tolls, porters needed, profit at today's prices, and the risks.
- Uses the engine's travel and `docs/js/atlas.js`, with no second copy of a speed or a toll.
- One button sends the trader on that plan (the signpost's move).

**Starts after:** 6.2.

### 6.4 See trade moving

Impact ★★★☆☆ · size M (a solid session, 1–3% of a week) · stream **Living Town** · Sonnet5 / Med · [#77](https://github.com/cdomotor-g/game1/issues/77)

**The idea.** Carts on the road, porters, and sails on the sea.

**Why.** Anno's ships. Your trader walking away is already a lovely start.

**Done when:**

- Every trader, porter and escort out on the road is a figure or a cart you can see as far as the view reaches, other players' too.
- At a harbour, ships come and go.

**Starts after:** Nothing.

**Done.** Every trader on the road in view is drawn, yours and every other player's, at the share of the journey the table says is behind them, going out on one side of the road and coming in on the other, and seen from either end: a porter with a pack, a cart or a caravan walked along, a sled, an airship over the road, and a hired escort a step behind. A trader standing at the place you are looking round waits at its stall. On the water a barge or a ship is drawn sailing out, and one a town owns and is not using lies moored by the town. By your answer to "only what the town really holds", no ship comes or goes that nobody owns: a harbour with no ships owned shows none. Each way of carrying names its look in data/transport.json (`look`) and is drawn from `townLife.traffic` in data/components.json. In [docs/js/traffic.js](docs/js/traffic.js), checked by `tools/check-world.mjs`.

## 7. Look and sound

The drawn art and some music on screen, and a scene that moves. Woods, weeds and wild animals have just landed; these sit beside them. Epic: [#41](https://github.com/cdomotor-g/game1/issues/41).

| # | Idea | Impact | Size | Stream | Status | Issue |
|---|---|---|---|---|---|---|
| [7.1](#71-show-the-drawn-art-on-screen) | Show the drawn art on screen | ★★★★☆ | S | Front Door | done | [#78](https://github.com/cdomotor-g/game1/issues/78) |
| [7.2](#72-music-and-town-sounds) | Music and town sounds 🙋 | ★★★★☆ | M | Living Town | done | [#79](https://github.com/cdomotor-g/game1/issues/79) |
| [7.3](#73-life-in-the-scene) | Life in the scene | ★★★☆☆ | M | Living Town | done | [#80](https://github.com/cdomotor-g/game1/issues/80) |
| [7.4](#74-tidy-the-words-on-screen) | Tidy the words on screen | ★★★☆☆ | S | Front Door | done | [#81](https://github.com/cdomotor-g/game1/issues/81) |

### 7.1 Show the drawn art on screen

Impact ★★★★☆ · size S (one agent run, under 1% of a week) · stream **Front Door** · Sonnet5 / Med · [#78](https://github.com/cdomotor-g/game1/issues/78)

**The idea.** A card that asks you shows the card itself, the loading and night screens carry a plate, and buildings get signboards.

**Why.** The pen-and-ink plates are the game's best asset, and the online game barely shows them.

**Done when:**

- The card panel shows the built card (`docs/cards/web/<CODE>.svg`, which reads the small JPEGs) beside its answers.
- The front door, the loading screen and the night sheet each carry a plate.
- Screens read the JPEG copies in `docs/book/art/`, never the PNG.

**Starts after:** Nothing.

### 7.2 Music and town sounds

Impact ★★★★☆ · size M (a solid session, 1–3% of a week) · stream **Living Town** · Sonnet5 / Med · [#79](https://github.com/cdomotor-g/game1/issues/79) 🙋

**The idea.** Music by time of day and season, and town sounds: axes, chatter at the stall, animals.

**Why.** Half of Stardew Valley and Animal Crossing is their music. Today there is weather sound and button clicks.

**Done when:**

- You decide where the music comes from: commissioned, licensed, or made with a tool.
- Sounds are made in the page where they can be, the way the weather sound is.
- One volume for music and one for sounds, kept in the browser.

**Done so far (sounds):** the work sounds, the stall's crowd, the animals and the volumes already existed (data/sound.json); this run made them honest - a building is heard only while a worker is working a job there, and the market's crowd only while somebody is trading at the stall (docs/js/scenelife.js, `heardFor`). Each channel has its own volume slider, kept in the browser. **Done (music):** you chose public-domain recordings. Thirteen of Musopen's 2012 recordings (Grieg, Mendelssohn, Bach, Brahms, Mozart, Borodin), each with a Public Domain Mark, play on a Music slider of their own ([data/music.json](data/music.json), [docs/js/music.js](docs/js/music.js), [docs/world/music/](docs/world/music/README.md)). The music follows the game through nine moods: dawn, day, market day, the sea, the road, night, and, cutting in within seconds, something needs you (a card waiting, unrest near a riot, the sand nearly out, the last round), sorrow (the hall down, an empty larder) and danger (a storm, wildfire, quake, flood, gale or blood moon on the town, a lair close by, a riot). A calm change waits for the tune to end, tunes are separated by silence, every tune is brought to one loudness, and night, grief, rain and walls make it softer and darker. Settings names what is playing and its licence; the sound board plays every tune. Checked by [tools/check-music.mjs](tools/check-music.mjs) in CI and heard in a browser by [tools/music-proof.mjs](tools/music-proof.mjs).

**Starts after:** Nothing.

### 7.3 Life in the scene

Impact ★★★☆☆ · size M (a solid session, 1–3% of a week) · stream **Living Town** · Sonnet5 / Med · [#80](https://github.com/cdomotor-g/game1/issues/80)

**The idea.** Chimney smoke, birds, people at the stall, lit windows at dusk.

**Why.** An empty field looks like a tech demo. A little movement makes it a place.

**Done when:**

- Smoke from buildings that burn fuel while they work, lit windows at dusk where people live, birds, and people at the market stall.
- All read off what the town holds and does: nothing that lies about the state, so no smoke from an idle smithy.
- Follows the Detail setting.

**Starts after:** Nothing.

### 7.4 Tidy the words on screen

Impact ★★★☆☆ · size S (one agent run, under 1% of a week) · stream **Front Door** · Sonnet5 / Low · [#81](https://github.com/cdomotor-g/game1/issues/81)

**The idea.** "The Vale", not "vale". Drop the "#1" and the "1 … or 2 …".

**Why.** It is the difference between a game and a computer log.

**Done when:**

- Every message on the 3D page names places, goods, cards and seats by their names.
- No internal ids, card numbers or menu numbers reach the screen.
- A check fails when a place id is printed on the night sheet.

**Starts after:** Nothing.

## 8. The real Earth as the hook

The real planet teaches as you reach its places, and can start in yours. Epic: [#42](https://github.com/cdomotor-g/game1/issues/42).

| # | Idea | Impact | Size | Stream | Status | Issue |
|---|---|---|---|---|---|---|
| [8.1](#81-play-where-you-live) | Play where you live 🙋 | ★★★★☆ | L | Real Earth | open | [#82](https://github.com/cdomotor-g/game1/issues/82) |
| [8.2](#82-learn-as-you-go) | Learn as you go | ★★★★☆ | S–M | Real Earth | done | [#83](https://github.com/cdomotor-g/game1/issues/83) |
| [8.3](#83-real-seasons-by-latitude) | Real seasons by latitude | ★★☆☆☆ | M | Real Earth | done | [#84](https://github.com/cdomotor-g/game1/issues/84) |

### 8.1 Play where you live

Impact ★★★★☆ · size L (several sessions, 3–8% of a week) · stream **Real Earth** · Opus5 / High · [#82](https://github.com/cdomotor-g/game1/issues/82) 🙋

**The idea.** Found your town on a spot you choose, from a growing list of real places with their real ground.

**Why.** GeoGuessr, Pokémon Go: "my place" is the strongest hook a real-world game has.

**Done when:**

- A way to add a starting place by its latitude and longitude (`earth` on a place in `data/places.json`), with its ground fetched once by `tools/earth/ground.py` and built by `tools/build-ground.mjs`.
- The start sheet offers every place that has its ground.
- A new place has a market and routes the rules can use; a place the rules cannot handle is a proposal, never a quiet default.

**Starts after:** A person running `tools/earth/ground.py` (it needs the network).

**Progress** (2026-12-04): the start sheet lists every real place with ground and says why each one is not a start yet, read off the same list as `node tools/start-places.mjs`. A real place cannot become a start by data alone, because nothing says how its road is made: finding R-116 and proposal P-51 (a near neighbour, and a road read off the real ground) wait for a decision.

**Progress** (2026-12-04, later): P-51 is **adopted** as three layers, one per distance: a near neighbour and a road read off the real ground (built), the long road on the Mediterranean board (P-62, proposed) and harbours trading by sea (P-63, proposed). A new place is added with `read` in `data/places.json`; `tools/earth/ground.py` samples its road as well, and `tools/build-ground.mjs` writes the road's letters and the town's terrain back into that file. The first pair is **Thermo** and **Nafpaktos** in western Greece, about 24 km apart over the mountains (road `F F F H G F`), and both are starts. `tools/check-world.mjs` plays a whole game from Thermo. Still to do: a player's own town (a nearby town named in chat) is added the same way.

**Progress** (2026-12-05): every harbour on the Mediterranean board with ground was given a near neighbour and a road read off the real ground, and twenty of the twenty-one are starts: 44 real places in all. Venice is refused by the rule (its road to Padua is more than half lagoon) and waits for the sea (P-63); Alexandria's first neighbour, Kafr el-Dawwar, crossed Lake Mariout and was swapped for Abu Qir. A table now holds only the places its seats can reach by road (R-146, corrected), so a game at the Vale is the Vale and its harbour as before. The season also tints the sky's light a little (`components.json world.dome.seasonLight`, looks only). `tools/check-world.mjs` plays a whole game from Athens.

### 8.2 Learn as you go

Impact ★★★★☆ · size S–M (one or two runs, about 1% of a week) · stream **Real Earth** · Sonnet5 / Med · [#83](https://github.com/cdomotor-g/game1/issues/83)

**The idea.** Reaching a real place shows the map's own short teaching note, and a journal keeps every note you have met.

**Why.** Assassin's Creed's Discovery Tour, Civilization's encyclopedia: teaching without a lesson.

**Done when:**

- When you or your trader reach a place, its note shows once; the journal lists every note met.
- Notes are read from the map data (`regions[].learn`, `lessons`), never typed into the page.
- Places with no note are listed, so notes can be written.

**Starts after:** Nothing.

**Done** (2026-12-04): `docs/js/learn.js` reads a place's notes off the Earth boards (its own note, a lesson in its hex, and its region's from the most local board); `docs/js/journal.js` shows the new ones once, when you begin, look round a port, or your trader arrives, and keeps them in a journal (J, or Settings on a phone); `node tools/learn-list.mjs --wanting` lists the places with only their region's note, and the journal lists them too.

### 8.3 Real seasons by latitude

Impact ★★☆☆☆ · size M (a solid session, 1–3% of a week) · stream **Real Earth** · Sonnet5 / Med · [#84](https://github.com/cdomotor-g/game1/issues/84)

**The idea.** The season at the real place on the game's date, so summer falls at Christmas in the south.

**Why.** It makes the planet feel true.

**Done when:**

- The sky and the ground are painted for the season at the place's latitude.
- Weather cards still decide the weather and the rules decide the crops; the season only paints. If it would change a rule, a proposal first.

**Starts after:** Nothing.

**Note** (2026-12-04): this needs no rules decision. The game has no calendar, and the 3D plants already take a season off the round as looks only (`components.json world.flora.seasons`, `Flora.seasonOf`), the same in both hemispheres. Real seasons means giving `seasonOf` the place's latitude: half a year on south of the equator, and the tropics' own seasons. Cape Town and Stellenbosch (2026-12-05) are the first southern places with ground, so the southern year can now be played and photographed: round 1 there is autumn, round 13 spring.

**Done** (2026-12-04): `Flora.seasonOf(round, lat)` reads the season for the place's latitude. South of the equator the year is half a year on, so round 1 is autumn there. Within the tropics there are two seasons, the rains and the dry season, coming half a year apart north and south of the equator. The numbers are in `components.json world.flora.seasons` (`latitude`, `tropics`). The painted ground takes the season too: each ground cover in `data/ground.json` says whether it `grows` grass or wood, and each season tints those. These are looks only and change no rule. The sky is still painted by the weather cards, not by the season. `tools/check-flora.mjs` checks the turn; `tools/flora-proof.mjs` photographs the Vale read at three latitudes. The 16 places that had only their region's note (8.2) now each have one of their own.

## 9. Reach and comfort

Works on phones and tablets, for everyone, on any device, with games kept online. Epic: [#43](https://github.com/cdomotor-g/game1/issues/43).

| # | Idea | Impact | Size | Stream | Status | Issue |
|---|---|---|---|---|---|---|
| [9.1](#91-phones-and-tablets) | Phones and tablets | ★★★★☆ | M | Reach | open | [#85](https://github.com/cdomotor-g/game1/issues/85) |
| [9.2](#92-accounts-and-saves-kept-online) | Accounts and saves kept online 🙋 | ★★★★☆ | M | Together | open | [#86](https://github.com/cdomotor-g/game1/issues/86) |
| [9.3](#93-accessibility) | Accessibility | ★★★☆☆ | M | Reach | open | [#87](https://github.com/cdomotor-g/game1/issues/87) |
| [9.4](#94-speed-controls-in-solo) | Speed controls in solo | ★★★☆☆ | S | Front Door | done | [#88](https://github.com/cdomotor-g/game1/issues/88) |
| [9.5](#95-other-languages) | Other languages | ★★☆☆☆ | L | Reach | open | [#89](https://github.com/cdomotor-g/game1/issues/89) |

### 9.1 Phones and tablets

Impact ★★★★☆ · size M (a solid session, 1–3% of a week) · stream **Reach** · Sonnet5 / High · [#85](https://github.com/cdomotor-g/game1/issues/85)

**The idea.** Test and tune touch and speed, and let people install it to the home screen and play solo offline.

**Why.** Most casual online play happens on phones.

**Done when:**

- The proof tools run at phone and tablet sizes (Playwright's named devices), and every sheet fits with no sideways scrolling.
- A frame-rate check on the first day at "low" detail; auto steps down.
- Installable to the home screen, with an offline copy of what a solo game needs.
- Fixes for whatever the proofs show.

**Starts after:** Front Door's first run.

### 9.2 Accounts and saves kept online

Impact ★★★★☆ · size M (a solid session, 1–3% of a week) · stream **Together** · Opus5 / High · [#86](https://github.com/cdomotor-g/game1/issues/86) 🙋

**The idea.** Start on the laptop and carry on on the phone. Groups 4 and 5 need this anyway.

**Why.** Today a game lives in one browser.

**Done when:**

- A way to sign in, decided with you (for example a sign-in link sent by email).
- Saved games, the album and daily scores kept with the account; the game still plays without signing in.
- No personal details beyond what signing in needs, and a "delete my account" button.

**Starts after:** 5.1, and your say on how people sign in.

### 9.3 Accessibility

Impact ★★★☆☆ · size M (a solid session, 1–3% of a week) · stream **Reach** · Sonnet5 / Med · [#87](https://github.com/cdomotor-g/game1/issues/87)

**The idea.** Text size, dice colour-blind players can tell apart (blue, red and green need shapes too), full keyboard play, captions and less motion.

**Why.** Blue against red is a core rule (Law 1.1.3.3), and about 1 man in 12 can't tell some of these colours apart.

**Done when:**

- A text-size setting; every sheet usable from the keyboard alone; captions for sounds that carry meaning; a "less motion" setting.
- On screen, each die colour also has a shape or mark. The printed dice are a separate decision for you.
- An accessibility checker run over the page finds no serious failures.

**Starts after:** Front Door's first run.

### 9.4 Speed controls in solo

Impact ★★★☆☆ · size S (one agent run, under 1% of a week) · stream **Front Door** · Sonnet5 / Low · [#88](https://github.com/cdomotor-g/game1/issues/88)

**The idea.** Fast-forward the night, and end the day by itself when your hours run out.

**Why.** It respects the player's time.

**Done when:**

- A setting: end the day when no hours are left and no card is waiting.
- The night plays at a chosen speed, or skips straight to the morning paper (2.7).
- Solo games only; a server game keeps the server's clock.

**Starts after:** 2.7.

### 9.5 Other languages

Impact ★★☆☆☆ · size L (several sessions, 3–8% of a week) · stream **Reach** · Sonnet5 / Med · [#89](https://github.com/cdomotor-g/game1/issues/89)

**The idea.** The game's words are already data. Translate the screen first, then the cards.

**Why.** Later, but it reaches far more people.

**Done when:**

- Every word on the 3D page comes from a words file, and a check fails on a sentence typed into the code.
- One second language as proof.
- The cards and books later: they are generated, so their words need the same treatment.

**Starts after:** 9.1 and 9.3.

## 10. The board game and the screen together

The website helps the printed game, and the online game gives back something to print. Epic: [#44](https://github.com/cdomotor-g/game1/issues/44).

| # | Idea | Impact | Size | Stream | Status | Issue |
|---|---|---|---|---|---|---|
| [10.1](#101-a-table-helper) | A table helper | ★★★★☆ | M | Table Helper | open | [#90](https://github.com/cdomotor-g/game1/issues/90) |
| [10.2](#102-print-your-town) | Print your town | ★★☆☆☆ | S–M | Table Helper | open | [#91](https://github.com/cdomotor-g/game1/issues/91) |
| [10.3](#103-a-scan-code-on-each-printed-card) | A scan code on each printed card | ★★☆☆☆ | S | Table Helper | open | [#92](https://github.com/cdomotor-g/game1/issues/92) |

### 10.1 A table helper

Impact ★★★★☆ · size M (a solid session, 1–3% of a week) · stream **Table Helper** · Sonnet5 / High · [#90](https://github.com/cdomotor-g/game1/issues/90)

**The idea.** The website sits beside the printed game: it rolls the market, keeps the ledger, deals the event cards and keeps score.

**Why.** Mansions of Madness and Descent: an app that takes away the bookkeeping sells board games.

**Done when:**

- A new page for a phone or tablet at the table. Read **Publishing** in `README.md` before adding a folder under `docs/`.
- The market rolled for every column by the same `docs/js/engine.js`; the event deck dealt with its copies; labour dice; score columns per player.
- The same data and engine, with no rule of its own; it works offline once loaded.

**Starts after:** Nothing.

### 10.2 Print your town

Impact ★★☆☆☆ · size S–M (one or two runs, about 1% of a week) · stream **Table Helper** · Sonnet5 / Med · [#91](https://github.com/cdomotor-g/game1/issues/91)

**The idea.** At the end, a sheet of your building tiles, or the 3D-print files of the buildings you raised.

**Why.** A souvenir only this game can give. The models already print.

**Done when:**

- From the ending (4.3) or the town sheet, "Print my town" lays your building tiles out on an A4 sheet and offers the STL files of your buildings (`docs/models/buildings/`).

**Starts after:** 4.3 for the button on the ending; the town sheet can have it first.

### 10.3 A scan code on each printed card

Impact ★★☆☆☆ · size S (one agent run, under 1% of a week) · stream **Table Helper** · Sonnet5 / Med · [#92](https://github.com/cdomotor-g/game1/issues/92)

**The idea.** A small code on each printed card that opens its page online.

**Why.** It joins the printed game and the website cheaply.

**Done when:**

- You decide first where it goes on a card (front or back), and it is declared in `data/components.json`, not on any card's own data.
- `tools/build-cards.mjs` draws it, `tools/card-proof.mjs` shows it, and the explorer opens straight to that card.

**Starts after:** Your say on where it goes.

## 11. Knowing what works

Find out from real players what works, rather than guessing. Epic: [#45](https://github.com/cdomotor-g/game1/issues/45).

| # | Idea | Impact | Size | Stream | Status | Issue |
|---|---|---|---|---|---|---|
| [11.1](#111-watch-five-new-players) | Watch five new players 🙋 | ★★★★★ | 🙋 | You | open | [#93](https://github.com/cdomotor-g/game1/issues/93) |
| [11.2](#112-anonymous-counts) | Anonymous counts | ★★★★☆ | S–M | Together | open | [#94](https://github.com/cdomotor-g/game1/issues/94) |
| [11.3](#113-error-reports) | Error reports | ★★★☆☆ | S | Together | open | [#95](https://github.com/cdomotor-g/game1/issues/95) |
| [11.4](#114-feed-online-games-into-the-review) | Feed online games into the review | ★★★☆☆ | S | Come Back | open | [#96](https://github.com/cdomotor-g/game1/issues/96) |

### 11.1 Watch five new players

Impact ★★★★★ · size your time, not an agent's · stream **You** · you · [#93](https://github.com/cdomotor-g/game1/issues/93) 🙋

**The idea.** Watch five people who have never seen the game play their first game, without helping, and note where they stop.

**Why.** The cheapest and most useful thing on this list.

**Done when:**

- Five sessions, each written up as a playtest note: what they tried, where they stopped, what they said.
- The findings go into the review (`docs/review/06-playtest.md`) like every other game.
- An agent can draft the note-taking sheet first.

**Starts after:** Nothing; better after Front Door's quick wins, so they meet the new front door.

### 11.2 Anonymous counts

Impact ★★★★☆ · size S–M (one or two runs, about 1% of a week) · stream **Together** · Sonnet5 / High · [#94](https://github.com/cdomotor-g/game1/issues/94)

**The idea.** Where people quit, how long a first game lasts, which cards they skip. No names.

**Why.** It turns guesses into facts.

**Done when:**

- A short list of counts, decided with you; nothing that identifies a person; a plain note on the page saying what is counted, with a switch to turn it off.
- Counts go to the server's home (5.1), never to an outside tracker.

**Starts after:** 5.1.

### 11.3 Error reports

Impact ★★★☆☆ · size S (one agent run, under 1% of a week) · stream **Together** · Sonnet5 / Med · [#95](https://github.com/cdomotor-g/game1/issues/95)

**The idea.** An error in a player's browser is reported home.

**Why.** You'd hear about a broken signpost (finding R-108) the day it breaks.

**Done when:**

- An error on the page sends its message, where it happened, and the game's seed and move count to the server's home, with no personal details.
- A short list a session can read each week.

**Starts after:** 5.1.

### 11.4 Feed online games into the review

Impact ★★★☆☆ · size S (one agent run, under 1% of a week) · stream **Come Back** · Sonnet5 / Med · [#96](https://github.com/cdomotor-g/game1/issues/96)

**The idea.** Every finished online game is already a playtest file. Feed them into the simulator and the review.

**Why.** Nearly free, thanks to how games are stored.

**Done when:**

- A tool turns a finished game (from the browser or the server) into a `docs/playtests/` file that replays on its own commit.
- `tools/check-world.mjs`, or a sibling, replays it.
- Notable games become findings, written by hand.

**Starts after:** Nothing for browser games; 5.1 for server games.
