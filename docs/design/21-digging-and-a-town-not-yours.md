# Digging, tunnels, treasure, savings, and a town that is not yours

Five ideas from the designer, written up together because they share one aim: **the web game should be easy to start and full of things to find**. This note proposes all five, as **P-105 to P-109** in the review, and builds two of them into the 3D page so they can be played and judged: **dig and discover** (P-105) and **the resident's start** (P-109). The other three are written as proposals only. Nothing here is adopted; the designer adopts or turns each down, and until then the base game and the Law do not move.

The designer's own words were: *archeology, dig and discover; tunnels and boring machines, trains; treasure hunts and other discovery missions; compound interest is good, debt is bad, banks; start in an established town that does not belong to you, a "bot" town owned by the game itself, to remove the burden of town management and make it easier to start, with a later "mayor/royal" level up.*

## What they should teach

- **The ground is a history book read from the top.** The deeper the layer, the older it is, unless something has disturbed it. That is Nicolas Steno's **law of superposition** (1669), and it is the first thing an archaeologist learns.
- **Where a thing was found matters as much as the thing.** A coin in a Roman layer tells you when that layer was laid; the same coin in a drawer tells you nothing. Archaeologists call this *context*.
- **A tunnel is the hardest road there is, and the oldest engineering puzzle.** The Tunnel of Eupalinos on Samos, about 530 BC, was dug from both ends at once and the two crews met in the middle. Marc Brunel's tunnelling shield (patented 1818) made it possible to dig under the Thames, and every tunnel boring machine since works on the same idea.
- **Interest on savings is multiplication working for you; interest on debt is the same multiplication working against you.** The rule of 72 says how fast: divide 72 by the rate, and that is roughly how many rounds a sum takes to double.
- **Running a town is a job you can grow into.** A newcomer lives in a town first, earns standing, and is trusted with it later. That is how most real towns were governed, by people who had lived in them.

## P-105 · Dig and discover (built)

Every place has a handful of **dig spots**. A player may dig a spot a layer at a time, **top layer first**: topsoil, then a medieval layer, a Greek and Roman layer, a Bronze Age layer and a Stone Age layer, then bedrock. Each layer holds one thing at each spot, fixed by the game's seed: mostly soil, sometimes a find. A find is a card with its name, its era, the coin the antiquary pays for it, the **standing** it earns and one true sentence about it (a clay pipe, a pilgrim's badge, a silver denarius, an ostrakon, a hoard, a bronze axe, a flint blade, a hand axe).

Three digs a day, and they cost no hours, so digging is something to do alongside the town's work and not instead of it. Finds are handed in to the antiquary at your own town hall for coin and standing. A town that owns itself also scores the standing as renown.

**Why it is fixed by the seed and not rolled.** A dig moves none of the table's dice, so it can never change what the night brings for anyone else, and the same game replays the same way. It also means a spot's layers are a real history that two players digging the same place would find the same.

**The data.** `data/digs.json` (proposed): the layers, the finds with their weights per layer, the digs a day, the points a standing is worth, and the lesson. Played by `docs/js/digs.js` as two Table moves, `dig` and `hand-in`; checked by `tools/check-digs.mjs`.

**On the 3D page.** The **Dig** button on the bar (key **X**) opens the dig sheet: the spots at your place with how deep each is and what layer comes next, the finds you carry with their notes, a button to hand them in, and the lesson (see it, name it, go deeper).

**Measured.** About one dig in two finds something; a dig is worth about 1 standing and 2 coin on average.

## P-106 · Tunnels, boring machines and trains (proposed)

Rail is already in the game (the Railroad and the rail depot, and rail hexes count in the Network score). What is missing is **the ground in the way**. The proposal:

- A **tunnel** is a site, like a building site, laid on a hill or mountain hex that a road or rail must cross. It takes hours put in from **both ends**, and it opens when the two ends meet. A tunnel dug from both ends at once is finished in half the days, as Eupalinos's was.
- A **boring machine** is a late-game building (needs iron and a workshop) that puts a fixed number of hours into a tunnel each night by itself.
- A **train** is a way of carrying, on rail only: the most it can carry and the fewest days, but it needs coal for each leg.
- The dig's *Mouth of an old tunnel* find (already in `data/digs.json`) gives a free start on a tunnel at that place.

**Why.** It puts the hardest engineering problem in history on the board, and it gives rail a reason to be built that a road cannot match.

**The data.** A `tunnel` recipe in `data/recipes.json` with `bothEnds: true`, a `boring-machine` building, and a `train` mode in `data/transport.json` with `requires: "rail"` and a fuel cost.

## P-107 · Treasure hunts and discovery missions (proposed)

- **Treasure maps.** A *Piece of a map* is one of the finds a dig can turn up. Three pieces make a whole map, which names one hex on the board, fixed by the seed. A trader who walks there and digs finds a hoard (coin and standing).
- **Discovery missions.** A mission card names something to find and a reward: *Find a Bronze Age layer*, *Hand in three coins from three eras*, *Reach a place you have never been*, *Dig to bedrock*. One is dealt at dawn to a player who asks; finishing it pays its reward and deals the next.

**Why.** It turns walking about the 3D world into a goal, and the missions are lessons in disguise: finding three coins from three eras is learning that coins date layers.

**The data.** A `maps` block in `data/digs.json` (pieces needed, hoard reward) and a new `data/missions.json` deck, each card with `does` and `reward`, checked the way the goals deck is.

## P-108 · Savings that grow (proposed)

The bank (Law 9.6A, adopted from P-44) already lends: a debt chit steps up a printed ladder at 5% a round, from 20 to 65 over the game. A deposit earns nothing. The proposal is the other half of the lesson:

- A player may buy a **savings bond** at the bank for 20 coin. It steps up its own printed ladder every Market phase, at **3% a round**: 20, 21, 21, 22, 23, 23, 24, 25, 25, 26, 27, 28, 29, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 41.
- A bond is cashed at the bank for the figure it stands on. It is safe from every card that takes coin, as a deposit is.
- Savings grow **slower** than debt, as they do in life: 20 coin saved for the whole game becomes 41, and 20 borrowed for the whole game becomes 65.

**Why.** Interest on interest is multiplication, and nothing at this table multiplies, so it is printed as a ladder just as the debt is. The two ladders side by side, on the foot of the market sheet, are the whole lesson: the same arithmetic, one working for you and one against you, and the rule of 72 to read either.

**The data.** A `savings` block beside `loan` in `rules.json`'s `bank`: `bond`, `ratePerRound` and a `ladder` that `tools/validate-data.mjs` recomputes from the rate, as it does the debt ladder.

## P-109 · Start as a resident of a town the game runs (built)

A new choice when a game starts: **start as a resident**. Your town is founded already, at the size of a village (the free town's buildings, Law 9.5A.1.1A: market, two huts, a well, a farm, and a dock by water), and it belongs to the game. Its **council** runs it with the computer players' own strategy: it works the jobs, buys and sells, answers the cards and feeds everyone. You do not have to manage anything.

You live there with **a purse of your own** (20 coin to begin with), and you may do what a resident may: dig and hand in finds, walk and hunt, drink a potion, play your hero, and read the story. Writing standing orders and going away stay with the council until the town is yours. Finds you hand in pay into your purse, and the standing they earn is yours.

When your standing reaches **20** you may **stand for mayor**. From then on the town is yours: you play it yourself, your purse goes into the town's chest, and every rule of the base game applies.

- **P-109.1, the council's moves.** The council plays your seat, so its moves are kept with yours and the game replays exactly.
- **P-109.2, the crown (later).** A mayor who has earned another level of standing, or whose town reaches a city, may be crowned: a royal level with its own powers, to be written when the designer wants it.

**An open question for the designer: the score of a town you did not build.** The free town's buildings are given, not built, so as the rules stand they score nothing, and the council does not rebuild them. In one measured game a town run by the council from a resident's start ended with 9 buildings and 1,000 points, while the same seed played by a computer player from the ordinary start ended with 7 buildings and 5,000 points. Either a resident's game is scored apart from the ordinary game (it is meant to be easier, not a race), or the buildings a mayor inherits score from the day the mayor takes office.

**The data.** `data/residency.json` (proposed): the purse, the size of the established town, the standing a mayor needs and the moves a resident may make while the council runs the town. Played by `docs/js/residency.js`; the council is the page playing your seat with `docs/js/bots.js`. Checked by `tools/check-digs.mjs`, which plays a whole resident's game to round 24: the council keeps everyone fed, the player stands for mayor in about the seventh round, and the replay comes out the same.

**On the 3D page.** Tick *Start as a resident of a town the game runs (easier)* on the start sheet, or add `&resident=1` to a seeded address. The bar shows your standing towards mayor and your purse; a move the council makes for you is refused with one line saying so; and when you have the standing, the Dig button becomes **Stand for mayor**.

## How the five fit together

Digging is what a resident does while the council runs the town, so the two built ideas are one way in: a new player starts with nothing to manage, walks out and digs, learns the layers, earns standing, and takes the town when they are ready. The tunnel mouth and the map pieces are finds, so tunnels (P-106) and treasure (P-107) come out of digging too. Savings (P-108) is what a careful mayor does with the coin. None of the five needs the others, and each can be adopted alone.
