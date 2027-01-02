# Proposals

Every finding marked *Proposed* or *Open* points here. Each proposal is written as the rule it would become — present tense, second person, ready to be pasted into a chapter — followed by what has to change in the data for the chapter to print it. A proposal is a recommendation and not a rule: a table may play it tonight, but Book I does not say it until the data does.

{{fig:plate:tile-barracks,plate:tile-granary,plate:item-lantern,plate:event-migrants|frieze}}

### P-01 · A scoring schedule (R-01, R-22) — amends Law 1.6.1.5 · adopted

{{fig:plate:tile-harbour|margin|The harbour, scored at its printed points under Network.}}

**Adopted, and turned round.** The designer asked for a score a player keeps as they go, so the schedule became the rule with every line scored the moment it is earned rather than counted at the end, and walked onto the **V columns** that took the player board's kit card's place: one digit a column, read as one number. What was proposed and what was adopted differ in five places. Workers and specialists score nothing of their own any more — the housing that holds them scores as a building — because a count of mouths at the end has no moment to be scored at, and a bed refilled after a famine would otherwise score twice. Goods score when they are *made*, not held, so nothing can be bought back for points. Coin scores nothing, as the first chapter always said ("Coin is not the score"). Unrest takes nothing off, because a score that only climbs is a column that only moves one way. And a fourth heading, **Renown**, scores {{pts:score.points[id=deed].scores}} for every deed a hero earns and a monster's bounty — its strength plus its health times {{pts:score.monster.per}}, up {{pts:score.monster.perWound}} for every wound it deals, kept on the encounter board's own V columns — while every {{pts:score.fame.every}} points gives the hero a deed of fame. The tie is as proposed.

**Then scaled up.** The board prints six columns, and a score in the tens left four of them blank, so every figure was multiplied up until a game reaches into them: a cheap building is {{pts:score.points[id=building].perTier}} a tier, a manor {{pts:buildings.buildings[id=manor].victoryPoints}}, a settlement joined {{pts:score.points[id=joined].scores}}. A test game played by hand to the last round (2026-12-03, game 10), both towns hungry from the middle rounds on, scored only tier-one buildings — the low end of the field. The four buildings that print a V box now print a thousand more than their tier would give them, where two of them used to print less. Fame moved to the ten-thousands column. R-01 is marked Corrected, and the leader half of R-22 with it.

**The data.** `data/score.json`, one row for each way to score, which the chapter prints as tokens and the digital twin scores from; a fourth condition in the victory rules; the V track in the player board's data.

**The rule as first proposed.** At the end of round {{rules.victory.gameLengthRounds}}, after the last Feeding phase, count:

| Condition | Points |
| --- | --- |
| Prosperity | 2 for every worker and 3 for every specialist fed in the last Feeding phase; every finished building at its printed points, or its tier where it prints none; 3 for every unit of luxury goods held |
| Industry | 2 for every unit of tier-three goods held; the tier of the highest-tier building you have run a job at this game |
| Network | 1 for every hex of rail you own; 3 for every printed settlement joined to one of your towns by road or rail you own, counted once each; a harbour's printed points |
| Coin | 1 for every 50 coin |
| Enchantments | 1 for every 4 mana bound into things you hold |
| Unrest | 2 off for every point of unrest in your towns |

The highest total wins. A tie goes to the fuller purse, then to whoever was first player least recently.

**The data, as first proposed.** A `points` block under the victory rules with one line per row above, so the chapter prints it as tokens and the digital twin scores the same table; the twin already scores every line but Network.

### P-02 · One way of moving (R-02) — amends Law 8.4, 3.2.5.1.4C

{{fig:terrain:grassland,terrain:forest,terrain:hills,terrain:mountain,terrain:marsh|The five grounds a figure pays move points to enter, dearest last.}}

**Adopted.** This proposal is now the rule in *The map and travel*, and R-02 is marked Corrected. As adopted it went one step past what was proposed here: vehicles do not keep the old table either. Every card prints a pace, from {{characters.characters[id=berga-understone].start.pace}} for a dwarf to {{vehicles.vehicles[id=bay-courser].start.pace}} for the Bay Courser; the P track is set to it at the start of every round; every hex takes its ground's cost for that mode off the track; and a figure or vehicle with no card moves on its mode's pace — {{travel.modes.list[id=on-foot].pace}} on foot, {{travel.modes.list[id=cart].pace}} for a cart.

**The data.** `characters.json` and `vehicles.json` print `start.pace`; `travel.json` holds a `pace` block and a `modes` table of pace and hex costs in place of hexes per leg, its on-foot row held to `terrain.json` move costs by the validator; `transport.json` figures carry a pace and the modes carry none of their own.

### P-03 · Muster (R-03) — amends Law 7.5.2

**The rule.** Muster is a job at a barracks: 1 hour and {{transport.figures[id=soldier].cost}} coin, and one worker of that town is a soldier from the next round. Stand Down is the same job in reverse and costs nothing. A soldier is bought nowhere else.

**The data.** One civic recipe naming the barracks; the soldier's price comes off the figure table, which then lists what a soldier does and not what it costs.

### P-04 · Deposits are drawn, not hidden (R-04, R-36) — amends Law 3.3.4, 6.5.3.3

{{fig:plate:tile-mine|margin|A mine stands on a token drawn from a stack, not found under the hex.}}

**The rule.** At setup, sort the deposit tokens by kind into face-down stacks beside the map; nothing goes on the map. A survey is a job as printed. On a 1 or 2 the hex is barren: mark it and never survey it again. On a 3, traces: survey again next round at +1. On a 4 or more, draw the top token of a kind this ground can hold, choosing among kinds if more than one can. If the roll reached the token's survey difficulty, it is revealed on the hex; if not, it lies face down on the hex as a trace and is surveyed again next round at +1. A 6 adds 2 yield to a revealed token. When a stack is empty that kind is found nowhere else.

**The data.** Each deposit already names its difficulty and its ground; each needs a count of tokens in the box, and a mana vein's is two.

### P-05 · Housing brings its people (R-05) — amends Law 7.1.3, 6.6.4.1

**The rule.** When a housing building is finished, put a worker in the town for every bed it adds. A bed empties only when its worker leaves, dies or is taken; a Migrants card fills empty beds and nothing else.

**The data.** One field on the population rules saying so, and the chapter already reads it that way.

### P-06 · A town has a board (R-06) — amends Law 5.4.1, 3.2.5.1

{{fig:board:player|half|The player board, dealt once more for every town founded.}}

**The rule.** Every town you found is dealt a player board of its own. Its town hall card lies in the recess, its tools lie in the four kit slots, and their wear is walked on the ladders beside them. A tool a figure takes on the road moves to that figure's board. A town owns at most four tools in play; more lie in the stockpile, unworn and unused.

**The data.** The board's own summary says one per player, one per vehicle and one spare. Add one per town.

### P-07 · Bandits and pirates get a card (R-07) — amends Law 11.2.13 · adopted for pirates 2026-12-31

{{fig:plate:event-piracy|third|Pirates, henceforth H 8, S 3, A 1, dealt onto the encounter board.}}

**The rule.** Bandits: H 6, S 2 (+1 for every full 500 kg of cargo the party carries), A 0, P 4, no mana. Pirates: H 8, S 3, A 1, P 5, no mana. Both are dealt onto the encounter board like a monster. The toll stands as printed and is paid at base value.

**Adopted for pirates only** (designer, 31 December 2026), with the boarding fights. The pirates' five numbers are Law 11.2.10.3 and `data/pirates.json foe`. The bandits' card is still proposed: they fight as Law 11.2.13 says until it is adopted.

**The data, still to do.** The bandits' five numbers, and a ceiling check that reads them.

### P-08 · Text that says the old rule (R-08 to R-13, R-15) — amends Law 5.7.4, 5.4.6.1, 8.4.6.3, 7.7, 8.6.1.5, 9.6.1

{{fig:card:BLD-36,card:ITM-02,card:TOL-01|Three cards whose rules text is rewritten; nothing on their strips moves.}}

Seven edits to card and job text, none of them a decision:

1. The granary's summary: "Ten slots for food and drink only. A stack inside it reads one row up the spoil strip."
2. Repair Tool's effect: "Mend up to {{rules.wear.repair.wearPerRound}} wear on one tool, {{rules.wear.repair.coinPerPoint}} coin a point, never above its W." The tools rules' own repair block goes.
3. The lantern's text: strike "does not wear out".
4. The orc trait: "Tools take 2 wear per job instead of 1."
5. The fourteen strings in R-12, to the right-hand column of that table.
6. The hero's summary: "One per player, free at setup. The figure your character card belongs to; it carries and fights on the card's own numbers."
7. The merchant-stock note: "Tools are sold at any settlement of town rank or better."

### P-09 · Haulage is earned by hauling (R-16) — amends Law 8.5.4.1

{{fig:plate:tile-rail-depot|margin|The rail depot; three hexes of your own rail before the tenth is paid.}}

**The rule.** Cargo sells for a tenth over the town price only if it has moved at least three hexes over your own road or rail, between two different settlements, on the journey that brought it to market.

**The data.** A minimum-hexes field on the haulage rule, read by the chapter and by the twin.

### P-10 · The board buys up to demand (R-17) — amends Law 9.1.1

{{fig:plate:tile-market|margin|The market, which now buys at full price only up to the blue dice.}}

**The rule.** The board buys at the ledger price, less the spread, up to as many units of a commodity as this round's blue dice rolled for it. Every unit past that sells one figure down the row. Trade between players is unlimited, as it is now.

**The data.** A `demand` cap beside the supply cap, mirrored: supply caps what the board sells, demand caps what it buys at full price.

### P-11 · A bed is worth five coin (R-19) — amends Law 8.6

**The rule.** A camp on open ground restores every figure's strength to one under the number printed on its card. A bed restores it in full.

**The data.** One number on the night rule: a camp's shortfall of 1.

### P-12 · First player, leader, region (R-21, R-22) — amends Law 3.6.2, 4.2.3, 10.2.8

**The rule.** In round one the first player is whoever's character card prints the least coin, then the least health. The leader, whenever a card names one, is the player with the most points by P-01 counted now, ties to the fuller purse. A card's region is rolled among the board's land regions only, numbered alphabetically, on the discovery d20, rerolling above the count; a board with more than twenty adds the survey d6, twenty more on a 4 to 6. The region sentence and the leader sentence are adopted and are in the chapter (Events, *What a card says*) — the leader is read straight off the V columns now that P-01 keeps the score as it goes, ties to the fuller purse and then the first player; the first-player sentence is still proposed.

**The data.** Two sentences in the constants; the map already names its regions.

### P-13 · The M track is the cap (R-23) — amends Law 13.1.1.2

{{fig:plate:people-elf|margin|The elf, who holds the most mana of anybody and no more than fourteen.}}

**The rule.** No character holds more than {{components.board.track.to}} mana, whatever it is carrying. A talisman past that holds nothing more, and mana with nowhere to go blows away at the end of the round.

**The data.** The arcane rules state the cap as the board's ceiling, and the ceiling sweep learns to add a body's mana to the largest talisman's.

### P-14 · How a side fights (R-18, R-24, R-25) — amends Law 12.2, 12.6, 10.3.1.9

{{fig:plate:tile-palisade|margin|The palisade adds two armour to the defending fighter, and no die.}}

**The rule.** Each exchange, each side names one figure to fight before the dice are rolled. That figure's strength, gear and two dice are the side's total, plus 1 for every other figure of that side able to fight. The wound lands on the fighter. An escort — a soldier or a hireling — is the fighter in the first exchange. A town's defenders are its garrison and whatever soldiers or heroes stand there; a town with none is raided without a roll, and the attacker takes {{pct:rules.conflict.lootFraction}} of its stockpile unless a watchtower cancels it. A palisade adds 2 armour to a defending fighter, and no die.

**The data.** The battle rule gains the *one fighter, plus one a figure* clause; the palisade's text changes from a die to armour so the two sides of R-12 agree.

### P-15 · Hirelings can fall (R-18) — amends Law 12.5.1

{{fig:plate:event-mercenaries-for-hire,plate:tile-town-hall|Mercenaries for hire, and the town hall that pays them; each now has a health.}}

**The rule.** A thug has H 5, a militiaman H 6, a hired blade H 7. A party or a cargo may hire at most one. A hireling at 0 health is dead and its fee is spent; a thug who refuses a monster goes home and keeps the fee.

**The data.** A health and a cap on the hirelings block.

### P-16 · Small rulings (R-26 to R-32, R-35, R-39) — amends Law 11.3.3, 11.2.11, 9.7.3, 14.4.1, 7.1.4, 14.2.1, 7.5.1, 9.5.1, 11.2.4

- **A stranger.** The player running one rolls a d6: 1–2, a pedlar — deal {{rules.market.merchantStock.roadside}} items for sale as a merchant on the road; 3–4, a bearer of news — draw a quest card and offer it; 5, in need — give 1 food and 1 coin or lose nothing but the chance, and a fed stranger tells you the next event card; 6, a robber — fight as bandits (P-07), the card's own strength standing in for theirs.
- **Flotsam.** Roll the discovery d20 for the tens and a d6 for the units, and count that many rows down the *Commodities* table, rerolling past the end and rerolling livestock.
- **In use.** A vehicle pays upkeep in any round it moves or holds cargo.
- **Two weapons.** One weapon is swung in an exchange and one weapon wears. A dagger in the slot beside a sword is the weapon you swing when the sword is at 0.
- **The manor.** Lodges five, and one of the five must be a specialist.
- **Carries.** A figure may shoulder goods only within its Burden, in kilograms, beside its kit and its coin; the goods are robbed as cargo. Anything more goes on a vehicle. (Amended 2026-12-14, when the designer ruled that everything carried has a mass in kilograms: the figure table's unitless *carries* number is gone.)
- **A fifth soldier.** A soldier beyond a barracks' garrison keeps the bed it had as a worker.
- **Trade at a distance.** Coin changes hands at once; goods change owner where they lie, and the buyer hauls them.
- **Tolls.** A bandits' or pirates' toll is reckoned at base value.

### P-17 · Vehicles and lairs (R-33, R-34) — amends Law 14.5.3, 12.2.7

{{fig:plate:monster-hoarwyrm|margin|The Hoarwyrm as a lair, mending one health a round up to its printed H.}}

**The rule.** A player building or buying a vehicle names which card of that mode it is, from those not in play. A monster left unresolved on its hex is a lair: it mends 1 health a round up to its printed H, and it is met again by whoever ends a leg there, without a discovery roll.

**The data.** The vehicle *Open* note goes; a `lairHealsPerRound` of 1 on the encounter rules.

### P-18 · Two numbers the notes are carrying (R-37, R-38) — amends Law 6.5.4.2, 5.2.3

**The rule.** A job on a bare hex or on a figure takes at most {{rules.construction.workersPerSiteDefault}} workers. Cut Peat is a job on a peat bog and Dig Sand a job on a sand bar; neither draws the deposit down, and a hex with one is worth finding.

**The data.** A worker cap for open ground on the construction rules; the two recipes name their deposit as their site; the two deposits carry no yield.

### P-19 · A token is seated by the first trade (R-40) — amends Law 3.5.3, 3.5.4, 9.2.2

**The rule.** The first time anybody buys or sells a good at a market, stand its token in the next empty seat of that town's ledger. It trades at the figure its row stands on, which is its base value until the first Market phase it is rolled in, and the board rolls {{pricing.dice.sets[id=supply].count}} red dice for its stock at once, whatever the round. A ledger with no empty seat starts a second sheet. A good nobody has traded at a market is not rolled for there.

**The data.** A `seating` line in the market rules saying so. Setting up already prints the round-one case, and this extends it to every round.

### P-20 · The day is played at once (R-44) — amends Law 9.1.2, 4.5.1

**Adopted.** This proposal is now the rule, and the findings it answers are marked Corrected.

{{fig:plate:tile-market|margin|The board's stall, where a short stock is shared out one unit at a time}}

This one comes from the designer, not from a defect: the Actions phase is to be played by everyone at once, against a timer, with turns kept as a variant. R-44 is the one place the printed rules stop working once that is done.

**The rule.** When the Labour Roll is done, turn the hourglass. Every player spends their hours, coin and goods in their own town at the same time, in whatever order they like. A player who has finished says so. When every player has finished, or the sand runs out, the Actions phase ends and any hours not spent are gone. A deal between two players can be struck at any moment in the phase. The board serves whoever asks first. When two or more players want a good the board has less of than they want together, they take it one unit at a time in turn order until each has had enough or it is gone. Turn order still decides the Events phase, who rolls the market, and every tie.

*Variant: in turn.* A table that would rather wait its turn plays the Actions phase one turn each, in turn order, with no hourglass, as the book prints it now.

> **Open.** How long the sand runs. Five minutes is the guess to try first (P-25 makes it a setting); play should settle it.

**The data.** A `round.actions` block in the rules: the mode (`simultaneous`, with `turns` as the variant), the hourglass, and the sharing rule, so the chapter prints them as tokens and the digital twin plays both. The twin already does: the playtest record that found R-44 was played at once.

### P-21 · Weather comes once a round (R-41) — amends Law 4.3.1, 4.3.2

**Adopted.** This proposal is now the rule, and the findings it answers are marked Corrected.

{{fig:plate:event-hard-frost|margin|Hard Frost, turned twice in two rounds by the same player, stalled both towns twice}}

**The rule.** The first player turns the round's first card, and it resolves by its scope as printed. Every other player then turns a card of their own. If that card is global, lay it on the discard pile unresolved and turn another. A table therefore meets one global card a round however many sit at it, two from round {{events.deck.lateGame.round}}, when the first player turns a second.

**The data.** A `globalPerRound` count on the event deck rules, and the Events phase steps printed from it.

### P-22 · Beds fill in the morning; a riot ends at the line (R-42, R-43) — amends Law 4.6, 7.3.1.1, 7.3.1.2

**Adopted.** This proposal is now the rule, and the findings it answers are marked Corrected.

**The rule.** When a housing building is finished, its new workers move in at the end of the round, after the Market phase. They roll in the next Labour Roll and eat in the next Feeding phase. A riot ends as soon as the town's unrest falls below {{rules.population.starvation.unrestToRiot}}. When a Feeding phase takes a town's unrest from below 5 to 5 or more, one worker leaves the town for good. A town that stays at 5 or more loses nobody else until its unrest has fallen below 5 and risen past it again.

**The data.** A `workerLeavesAt` figure beside `unrestToRiot` in the starvation rules, printed as a token where the chapter now types 5. A `movesIn` timing on housing.

### P-23 · Two event cards say what they mean (R-45, R-46) — amends Law 10.2.5, 10.3.1.3, 10.3.2

**Adopted.** This proposal is now the rule, and the findings it answers are marked Corrected.

**The rule.** Raiders is a crime card: it hits the leader, as its text has always said. Foreign Demand sends the family it rolls up two bands once, and the market's own dice bring it back.

**The data.** In `events.json`: Raiders' category becomes `crime`; Foreign Demand loses its `rounds`, and its text reads "it goes up two bands".

### P-24 · A place keeps one market, and a trader carries their own food (R-49, R-50, R-53, R-54, R-55) — amends Law 9.5.1, 9.5.2, 9.7.4, 10.2.8

**Adopted** in full, 2026-12-14: the designer confirmed that coin has its real weight and that everything carried has a mass in kilograms, with no other unit anywhere. A trader packs one grain for every {{transport.trader.daysPerMeal}} days of the road there and back.

{{fig:plate:tile-harbour|margin|A harbour town: a second market, a few days over the hill}}

**The rule.** Every place has one market, one board and one ledger, whoever built it, and the ledger lies open on the table for everyone to read. A good that has no column on it yet is read at the middle figure of its row. A trader is one worker, who leaves with cargo for another place and eats nothing at home until home again; they carry one meal of grain for each day of the road, packed with the cargo and counted in its kilograms. At a place that is not their own a trader buys and sells at the board with the spread, and a merchant specialist or a trading house of their own does without it. Coin in a trader's pack weighs what coin weighs everywhere, {{rules.currency.massKgEach}} kg a piece, and counts against the hold with the cargo. A local event card hits one place, chosen by a die among the places where somebody has a town; global cards hit every place once.

**The data.** `places.json` already holds the places and their routes; `transport.json trader.daysPerMeal` gives the meals and `rules.json currency.massKgEach` the weight of a coin, and the chapter prints both.

### P-25 · A day is a setting, and the table may end it early (R-56) — amends Law 4.5.1

**Adopted,** and a pass is final: the designer ruled 2026-12-14 that a pass cannot be taken back. The scale below stays a thing to try and is not a rule.

**The rule.** How long the sand runs is a setting, announced when the game begins, and it is {{clock.dayMinutes}} minutes unless the table agrees otherwise. When every player has passed, the Actions phase ends at once. A table playing in turns, or playing slowly over days, uses the same rules with a different clock.

**A scale to try, not a rule.** A fixed day will not fit every game: a first game of two small towns wants less than a game of five large ones. Two things a table can read off its own boards vary with the size of the game: the most hours any one player has to spend this round, and the number of players. A day of the base length plus a fixed time for each of the most hours any one player has this round, rounded up to a whole minute, grows with the biggest town and not with the number of players, which is right because everybody acts at once. Whether the number of players should add anything, because there are more deals to strike, is what a five-player game will say. Game 2 gives one figure to start from: about three actions a round, one to two minutes of thinking each at a first table, against the five minutes set.

**The data.** `clock.json` holds the base length and whether the day ends early; a `perHour` figure joins it only if play shows the scale is wanted.

**Settled.** A pass cannot be taken back while the sand still runs. Book I, *The round*, says so.

### P-26 · A card that lasts says how long, and says it where the table can see it (R-46, R-61, R-62) — amends Law 10.2.5, 10.3.1, 10.3.2

**Adopted,** with Foreign Demand playing once (P-23) and Glut and Iron Shortage keeping their rounds, now shown by coins on the card. One more card found by the new check, Ley Drought, said "2 rounds" in its text without carrying them; fixed.

**The rule.** A card whose effect lasts more than the round it was turned stays face up in front of whoever turned it, with one coin on it for every round it has left, and a coin comes off at the end of every night. When the last coin is off, the effect ends and the card is discarded. A card's effect says whether a figure is a fraction of what is carried or a number of tokens, and a shove that is meant to last says for how many rounds: a card that says nothing about rounds happens once, and the market's own dice bring it back.

**The data.** In `events.json`: every effect that lasts carries `rounds`; every `value` on a `cargo` effect is joined by `unit` (`fraction` or `tokens`), so the table never has to guess; Guild Embargo's text changes to "everybody sells it one band better", or it becomes a targeted card that hits the drawer's own sales only if a trader's pack is ever sold to a person.

> **Open.** Whether Foreign Demand, Glut and Iron Shortage lose their rounds (P-23's answer for Foreign Demand) or keep them under this rule. The engine plays either.

### P-27 · A trader who cannot pay a toll owes it (R-63, R-75) — amends Law 8.5.3.2 (new) and Law 4.7.1 · adopted

**The rule.** A trader who reaches a toll with less coin than is owed pays what the pack holds, writes the rest down as a debt to the road's owner, and goes through. The debt is paid from the trader's town stockpile at the next Feeding phase, before food; what that cannot pay becomes 1 unrest in the town for every full 5 coin still owed.

**The data.** A `debt` clause on the toll rule. Not adopted: it wants a game that crosses a toll with an empty pack to say whether it is too soft.

**Game 6.** It happened (R-75): a porter with an empty purse owed 3 coin on a rival's road and the debt was forgotten. Under this rule the home town would have paid 3 of its 15 coin the next night. That is not too soft, and without it an empty purse is a free pass. **Adopted** by the designer on 2026-12-03, as written. The data is `rules.json infrastructure.toll.debt`: `{ "paidAt": "feeding", "unrestPerCoin": 5 }` and a sentence; the chapter's toll section gains a paragraph printed from it, and the Feeding phase says the debt is paid before food. The twin keeps the debt on the town and settles it in the night; replayed on game 6's moves, Bo's town paid Ada the 3 coin that night.

### P-28 · A dwarf town starts with the makings of its first mine (R-48, R-77) — amends Law 3.2.6.4 · adopted

**The rule.** A dwarf town starts with 2 lumber and 1 ironware beside the common stock, which are what a first mine asks for beyond what the town can make.

**The data.** A `startingStock` addition on the dwarf people. Not adopted: one game saw it twice, but the twin plays a dwarf's traits as multipliers rather than die steps, so a game played with the printed steps should confirm it first.

**Game 6.** Played with Sun-shy as printed (R-77). The dwarf town fed itself as well as the human one, so food is no longer the case for this. The case is the mine: in twenty-four rounds neither town came near one, because a mine is four lumber and an ironware and a new town can make neither without three more buildings. **Adopted** by the designer on 2026-12-03, as written. The data is `peoples.json` dwarf `startingStock: { "lumber": 2, "ironware": 1 }`, added to the common stock by the engine, and the Annex I table of peoples prints it in an *Also starts with* column. The setting-up chapter says it in one sentence.

### P-29 · A road is tried with a heavy cargo (R-58, R-59) · closed

**The rule.** None yet. The next playtest lays a road, switches on the haulage bonus of P-09, and carries a full cart of a dear good both ways, to settle whether a road earns its 32 hours.

**Game 6.** Half tried. Three hexes of road (three stone and seven hours) took the cart from five days to three and earned their owner 6 coin in tolls over nine rounds, a third of what the stone cost. The cart carried the only heavy cargo of the game and lost money, but that was the price of logs (R-73), not the road. No dear heavy good exists between two places that can both make it. **Recommended: close P-29 with no rule.** The designer has kept it open for now. The question it asked becomes R-73's: a road pays when it joins a place that has something to another place that lacks it. The next game that wants to test a road should seat a town where its neighbour cannot fell timber or quarry stone.

**Game 7.** Tried, and the answer is no. The harbour stood on meadow and salt marsh, with no forest and no hill, and it never needed the Vale: its own board sold logs at 5 coin all game (R-81). A board rolls its supply whatever its town can make, so a place with no wood buys timber at the price a forest pays. Ada laid two hexes of road and no cart went. A road will not pay while every board sells everything. **Recommended, again: close P-29 with no rule.** If heavy trade is wanted, the rule that would make it is a different one — a board seats only goods its place can make or a route has brought — and it would be a proposal of its own.

**Closed with no rule** by the designer on 2026-12-03. A road pays where one place has what another lacks, and while every board sells everything no place lacks anything. R-81 stays as the record of why; a market that seats only what its place can make would be a new proposal.

### P-30 · One list of what the inn's drink clears (R-66) — amends Law 7.3.2 · adopted

**The rule.** Served at the inn, one barrel a round: ale clears {{buildings.buildings[id=inn].drink.serves[commodity=ale].clearsUnrest}} and ends any Strike on the town, wine clears {{buildings.buildings[id=inn].drink.serves[commodity=wine].clearsUnrest}}, mead clears {{buildings.buildings[id=inn].drink.serves[commodity=mead].clearsUnrest}}. The inn's list is the one place this is said; the chapter's table and the mini-map's notes print from it.

**The data.** Adopted with wine left at 1 in `buildings.json` inn `drink.serves`, which keeps mead the inn's own trade. The Serve Drinks job's `effect` text no longer carries figures of its own, and the chapter's rows print each figure from the list.

### P-31 · A trader that cannot pay for its meals goes home hungry (R-67) — amends Law 9.7.4

**The rule.** A trader starts for home on whatever the pack holds. For every day of the road home that the pack cannot feed, add 1 unrest to the trader's home town in the Feeding phase of the night they reach it.

**The data.** A `shortMealUnrest` of 1 beside the trader's meal rate in `transport.json`; the chapter reads it as a token. **Not needed.** When weight went to kilograms the trader began packing the food for the whole trip, there and back, before setting out (`transport.json trader`), so a trader is never stranded for want of meals and this rule has nothing left to do.

### P-32 · A wild patch gives one dig a round (R-72) — amends Law 13.5.1.2

**The rule.** The four wild jobs, Harvest Arcane Herbs, Dig Ember Root, Scrape Frost Lichen and Pick Moon Blossom, may each be run once a round by a town. The patch is a patch, not a mine. A town that wants more of a wild good buys it, or sends somebody to another patch.

**Not adopted** (designer, 2026-12-03): it stays a proposal.

**Why.** In game 6 a wild good was the best-paid work in the game from round one: about eight coin an hour, with no building, no seed and nothing ever running out. Both players dug herbs with every spare hour from round 14. One dig a round keeps them a welcome side income, about a herb's price a round, and stops them being the whole economy. Their weight is left alone, so the luxury trade still travels light, which was the point of kilograms.

**The data.** `perRound: 1` on those four recipes in `recipes.json`, read by the twin's job list and printed as one sentence after Law 13.5.1.2 in the chapter on magic. The validator learns that `perRound` is a whole number of at least 1.

### P-33 · Standing orders, catching up and the safety net (R-82) — a rule for a game played over days · adopted

**The rule.** In a game whose day is longer than a sitting (a day a calendar day, played online), a player may leave **standing orders** for their town: things to buy, up to a number held, at no more than a price; jobs to run, in order, round and round while the hours last; things to sell, down to a number kept, at no less than a price. Every day the player makes no move, the town plays its orders and nothing else, through the same rules as any move, and whatever the night brings it takes. A town whose player has made no move for {{clock.safetyNet.quietAfterDays}} days running goes **quiet**: it turns no card, rolls no labour, grows nothing, eats nothing, spoils nothing and pays nothing until its player makes a move. If every town is quiet, no day turns. Days missed while nobody looked are played one at a time, every town together, before anybody moves.

**One choice left open.** The twin plays orders at **dawn**, so a player who comes back later that day finds the hours spent (R-82, round 22). Playing them at **dusk**, only if the player has not moved that day, fixes that, at the price that a table playing face to face waits for the hourglass every day somebody is away. Recommended: dusk.

**Why.** Design note 17 promised both: a town that runs while you are away, where things can go wrong, and a holiday that cannot wipe it out. Game 7 is the first test, and both held: two days with nobody at the table left both towns fed, and two quiet days left Bo's town exactly as it was. Nothing in Book I needs it while the table sits face to face, which is why it is a rule for the online game and not a chapter of its own yet.

**The data.** `clock.json`: `safetyNet.quietAfterDays` (already there, read by the twin) and a sentence on standing orders. The twin is `docs/js/clock.js`. On adoption, a section in Book I's chapter on the round, after the Actions phase.

**Adopted** by the designer on 2026-12-03, with orders at **dusk**: on a day its player makes no move, a town keeps its hours until everybody present has finished, or the sand runs out, or (in a calendar game) the day ends, and then plays its orders. Book I prints it as *Away from the table*, a subsection of the Actions phase in *The round*. The twin plays it the same way: an away seat keeps its hours, and `dusk` in `docs/js/table.js` runs its orders when the last present seat passes or time is called. Writing orders while away resets the safety net's count but is not a move for dusk. R-82 is marked Corrected.

### P-34 · An empty bed fills again, one a round (R-79) — amends Law 7.1.1 · adopted

**The rule.** At the end of a round in which the town ate in full, one empty bed fills: one worker moves in. A bed is empty when a card took its worker, or sickness, or a soldier left it. New housing still fills all its beds at once, as now.

**Why.** In game 7 Press Gang took half of a starting town in round 5, and that town never recovered: workers come only from new housing, and a town on one die cannot spare the hours to build. A card is meant to hurt, not to end the game for one player in the first quarter. One worker a round, and only in a fed town, means a loss costs a few rounds of labour rather than the rest of the game, and a starving town still cannot grow its way out.

**The data.** `rules.json population.refillPerRound: 1`, read by the twin in the Feeding phase and printed as one sentence after Law 7.1.1.

**Adopted** by the designer on 2026-12-03, as written, with hunger added to what empties a bed. The data is `rules.json population.refillPerRound: 1`. The engine counts a town's beds (its starting workers, and every bed a finished house adds), and at the end of a round in which the town ate in full fills one that a card, sickness or hunger emptied. Migrants count the same beds. Book I prints it as a paragraph after Law 7.1.1, *An empty bed fills again*. R-79 is marked Corrected.

### P-35 · A local card hits one town at a crowded place (R-99) — amends Law 10.2.4 and 4.3.2 · adopted

**The rule.** A local card hits one place, rolled among the places where somebody has a town. Where that place holds more than one town, the card hits only one of them: the drawer's, if the drawer's town is there, or else one rolled among them.

**Why.** In game 11 three towns at the Vale took every local card three times a round, and four Wildfires burnt 22 buildings between them. Towns that share a place share its market; they should not also triple each other's weather.

**Adopted** by the designer on 2026-12-04, as written. Book I prints it in *Events*, *Reading a card*, and *The round* points to it. The twin plays it in `turnCard` in docs/js/table.js; tools/check-table-events.mjs checks that three floods turned by three towns at one place hit each town once.

### P-36 · A fire leaves a ruin, and the last night costs (R-102) — amends Law 1.6.1.6, 4.7.2 and 10.3.2A (new) · adopted

**The rule.** A building a card burns down stands as a ruin: a site with all its build points still to do, worked like any site, needing no materials, and scoring nothing when it stands again. A house rebuilt from its ruin has its beds back empty. In the last round's Feeding phase, every mouth a town cannot feed takes {{pts:score.lastNight.perMouth}} off its V columns: the one time points come off.

**Why.** Game 11 was won by eight huts in the last four rounds, five of them on ground a fire had cleared, and by a last night that starved six mouths at no cost. A mouth is a cheap building's worth, so a last day spent raising huts instead of feeding the town costs as much as it scores.

**The data.** `score.json lastNight: { perMouth }` and `kept` saying the one exception; Wildfire's destroy effect in `events.json` carries `leaves: "ruin"`. The twin keeps a ruin as a repair site (`ruin: true`) and takes the points in `feed` in docs/js/engine.js.

**Adopted** by the designer on 2026-12-04, as written. Book I prints it in *The game* (*Once* and *The last night*), *The round* (Feeding, step 2) and *Events* (*A fire leaves a ruin*).

### P-37 · A town trades through its own market (R-97) — amends Law 9.1.1 and 9.5.1 · adopted

**The rule.** At your own market you may buy from and sell to the board. A town trades with its own place's board only through a market of its own: a market a neighbour built at the place your towns share is theirs. A trader, a hero or a merchant away from home trades at whatever market stands where they are, with the spread.

**Why.** It is what the twin already played, and what Law 6.6.7.1 says the market is for; Book I said "at any market" and "whoever built the market", which read the other way. A market is worth building, and a neighbour's market is a reason to trade with the neighbour.

**Adopted** by the designer on 2026-12-04, as written. Nothing in the data changes.

### P-38 · The Dragon's Tithe spares the larder (R-98) — amends the card · adopted

**The rule.** A player with no gold, gems or jewellery hands over their dearest stack that is not food or drink; only a town holding nothing else loses a stack of food.

**Why.** For a young town the tithe was a famine or a dragon, and the card's own lesson, to pay, was the famine.

**Adopted** by the designer on 2026-12-04, as written. The card's text in `events.json` says it, and the twin pays it in `payTithe` in docs/js/tableevents.js. The line of story no longer names the shelved Reach (R-106).

### P-39 · Wildfire spares the town hall and burns a farm's crop (R-101) — amends the card and Law 10.3.2A · adopted

**The rule.** Wildfire rolls for every timber building in the region except a town hall. A crop in the ground burns with its farm; a town with another farm still standing keeps its crops.

**Why.** A town without its town hall had nowhere to found a building on the page and 600 kg less room, and nothing in Book I said what a town was without one. A crop left ripe on a farm that had burnt could never be harvested.

**Adopted** by the designer on 2026-12-04, as written. The card's effect in `events.json` carries `spares: ["town-hall"]` and `crops: "burn"`; Book I says both under *A fire leaves a ruin* in *Events*.

### P-40 · Game (wild animals) is counted, and a hunt takes only the surplus (R-109) — amends Law 6.3.3.1.2, inserts Law 6.3.3.1A, 2.6.3 and 4.6.1.6 · adopted

**The rule.** Every place keeps a count of its game: the three kinds of quarry and the one kind kept wild that its region holds. A kind starts at its **carrying**, the number the ground there holds. Half of a kind's carrying, rounded up, is its **breeding stock**, and a hunt never takes from it: Hunt Game takes one head from a kind standing above its breeding stock, and when none is, the game is let be. A kind **kept wild** is counted and is never hunted. At every dawn each kind below its carrying gains {{wildlife.fairTake.regrowPerRound}} head. A hunt that wounds an animal and loses it spends its hours, takes the head off the count and brings nothing home. Every head taken brings home its meat and its hide.

**Why.** R-109: as printed a wood is endless. Counted, a town that hunts its woods hard finds them thin within a round or two and full again a few days later, which is what a real wood does, and a game about building a town on real ground gains a reason to share the hills with what lived there first. Nothing here is a number typed for a place. A kind's carrying is its real density (head per square kilometre, from field counts) over the ground a town ranges over, by the share of that ground it lives on, divided by the same {{ground.stage.realMetresPerStageMetre}} the 3D world shrinks the land by, and then half as much again so that a player meets what a real walker would only hear. The {{count:wildlife.species}} kinds, and which region holds which, are `data/wildlife.json`; a place's region is the one the Mediterranean board itself puts it in.

**What it needs on the table.** A count per place is a number a table has to keep, and no printed piece keeps it yet. Two ways: a column of small cubes on the place's mini-map sheet, one per head, taken off as it is hunted and put back at dawn; or a row on the ledger beside the round. Until one is chosen this is a rule for the digital game, played by the twin (`docs/js/table.js`, Table.wild) and on the 3D page, where you can watch, stalk and hunt the animals by hand under the hunter's code the data writes down: never a kind kept wild, never a young one or a mother with young at foot, only a still animal at a clean range, and a wounded one followed and finished before anything else.

**The data.** `data/wildlife.json`: the species with their densities, ground and herds; three quarry and one kept wild per region; `count.boost`; and `fairTake` (`breedingShare`, `regrowPerRound`, and the recipes that take from the count). On adoption, a paragraph after Law 6.3.3.1.2 and a row for game in the features table, printed from those tokens.

**Adopted** by the designer on 2026-12-04, with the count kept in a column of the ledger rather than in cubes on the mini-map, and changed in one way on the way in: the table counts a town's game (wild animals) as ONE number, its three quarry kinds together, not one count a kind, because one ledger column holds one figure. The breeding stock is half the town's starting game, rounded up. Every use of the word in the printed rules says *game (wild animals)*, so nobody reads it as the game being played. What moved:

- `data/wildlife.json` counts a place's game as the rounded sum of its quarry; Annex I, *Game*, prints that figure for a town on the common start in each region, worked out by the twin's own sum (`Table.wild.starting`), so the page and the screen cannot disagree.
- The price ledger's last column is printed GAME (wild animals), with START and BREEDING STOCK boxes at its head (`data/ledger.json gameColumn`); it costs the sheet a market, five seated columns and the game.
- Growing back moved from dawn to the Production Tick, beside the woods: the same moment between one round's actions and the next.
- The Mediterranean board was put right on the way: France's centre moved to France's true middle, so Barcelona is Iberian, and Tunisia was given a region of its own, with a short reach so Tripoli stays Libyan; Tunis had been counted as Italian.
- The 3D world keeps two things of its own, as part of the hunter's code rather than the count: a young animal or a mother with young is never offered a shot, and nor is the last of a kind at a place.

### P-41 · Lessons are one system: the Commonplace Book (design note 18) — new; inserts one paragraph under *What the game is* in Part 1 · adopted

{{fig:plate:tile-alchemist|margin|The alembic, the alchemist and alcohol are all Arabic words beginning al-: one line of the Commonplace Book.}}

**The rule.** Book I gains one paragraph, at the end of *What the game is*: Much of what is in this game is real: the winds, the trees and the animals of each country, the plagues, the way a price moves. **The Commonplace Book** at the back of the Almanac says what each thing teaches, three ways: *See it*, in a sentence a child can follow; *Name it*, as a school would call it; and *Go deeper*, with the people who found it out. Nothing in it is a rule, and nothing in the game asks you a question about it.

**Why.** The designer asked for the game to teach far more than it does, across every subject and to every age, without turning into a lesson (design note 18, *Lessons in play*; epic #97, ideas L-01 to L-61). Lessons already live in three places that do not know about each other: the map's `lessons`, the campaign's `teaches` and each chapter card's `lesson`, and the 3D world's field book. A fourth and a fifth would be the same mistake the data was split into one file per system to avoid. One file, with one record per lesson pointing at the thing it is about, lets the explorer, the Almanac and the 3D world show the same words, and lets the validator refuse a lesson about a card that does not exist.

**The data.** A new file, `data/lessons.json`, with a `manifest.json` entry. One record per lesson: `id`; `at`, the thing it is attached to, as a reference the validator resolves (an event card, a building, a tool, a commodity, a recipe, a map lesson, a campaign chapter, or a scene in the 3D world); `subject`, one of the eight in design note 18; `see`, `name` and `deeper`; `credit` (who, where, when); `source`, which every `deeper` must have; and `legend`, true when the story told is the famous one rather than the true one, with a sentence saying which is which. The map's lessons and the campaign's lines are referenced, not copied. A line in `references.checks` teaches the validator, and so the graph, that a lesson points at its thing. On adoption: an annex of the Almanac, *The Commonplace Book*, printed by subject and by thing; a *What this teaches* fold in the explorer's side sheet; and the 3D world's field book (B) writing down every lesson a player meets. No card face changes.

**Adopted** by the designer on 2026-12-04, as written, with two changes on the way in. The paragraph says the Commonplace Book is *among the reference tables at the back of the Almanac*, because that is where it now prints: a chapter of Annex I, by subject and then by thing, written from `data/lessons.json` by the same tool as every other reference table. And each lesson also carries `outcomes`, the school curriculum outcomes it touches, one framework at a time (the Australian Curriculum v9.0 first, which Queensland teaches), each code checked against the framework's own published list when it was written; the three readings are stored as `see`, `term` and `deeper`, because every record's `name` is its title. The book starts with six lessons from the quick wins (L-12, L-15, L-27, L-52, L-55, L-56). Still to come, as issues: the *What this teaches* fold in the explorer's side sheet, and the 3D world's field book writing down every lesson a player meets.

### P-42 · The University, the Library and the studies (design note 18) — new clauses after Law 6.6.7 · proposed

{{fig:plate:tile-harbour|margin|A harbour with a diving bell: what knowing how air behaves under water was for.}}

**The rule.** The **University** is a civic building, and its specialist is a **scholar**. While it stands, its town may run the job **Study** there: a worker and the scholar spend the study's hours and its parchment, and begin a study from the STUDIES deck. A study is finished when it wins its trial (P-43). A finished study lies face up beside the town's board for the rest of the game and does what its card says, and **what a study does is always the thing its discovery was for**, never a bonus to a number:

| Study | What it unlocks |
| --- | --- |
| The spring of the air (Boyle) | The Diving Bell job at a harbour: salvage a wreck in a sea hex beside it, at more hours for a deeper wreck |
| The weight of the air (Torricelli) | A force pump: a well may stand on hills or dry ground |
| Scurvy (Lind) | The citrus ration: a long voyage costs a crew no strength |
| Cowpox (Jenner) | The town is spared Grey-pox |
| Germs (Pasteur, Semmelweis) | Scald, at a dairy: one batch skips one spoil roll; soap in an infirmary heals one more |
| The size of the Earth (Eratosthenes) | With an Observatory and a second town, a chart that shortens a sea lane |

The deck also holds **false studies**, cures that do not work, such as bloodletting. A false study looks like any other until it is tried.

A **Library** keeps a copy of every study finished in its town: a finished study that a card or a fire would take is not lost while the library stands, and a town that can reach a library may copy a study finished there for the study's parchment, with no trial.

**Why.** Design note 18. A University that sold +1s would be a shop. One whose studies unlock what each discovery was really for gives a player a reason to want the knowledge before they know the lesson in it: a player who wants the wreck off Antikythera learns Boyle's law to get there. The Library teaches the other half, that knowledge is not used up when it is shared, which is why copying a study costs parchment and not a trial.

**The data.** `buildings.json`: `university` and `library` (category `civic`; yard `walls`; cost, build points and worker slots for the designer, with the footprint, the tile and the model all derived as every building's are); `peoples.json professions`: `scholar` at the university and `copyist` at the library; `recipes.json`: `study`, `diving-bell`, and the scald and soap jobs; a new file, `data/studies.json`, with a manifest entry and a STUDIES deck in `components.json decks`: each study names its hours, its parchment, its effect for the trial (P-43), what it unlocks, and the lesson it is (P-41). On adoption, two paragraphs after Law 6.6.7 and a row each in the buildings table.

### P-43 · Proof by trial (design note 18) — new clauses after the University's in Part 6 · proposed

{{fig:plate:event-marsh-ague|margin|Draining a marsh cured the ague for the wrong reason: a lesson in what a trial can and cannot show.}}

**The rule.** A study is proven by a **trial**. The player who began it does not touch the dice: the player on their left reads the study's **effect** from the sealed table at the back of the Commonplace Book, and rolls three pairs behind their hand. In each pair one die is the **treated** die, with the effect added, and one is the **control**. The treated die must beat the control, a tie going to the control, in two pairs of the three. The player on the left says only which side won each pair. If the treated die wins two, the study is finished; if not, its hours and parchment are spent and it may be tried again in a later round. A true study's effect is 2; a false study's is 0, and it can still pass. A false study that has passed does nothing when it is used, and that is how its town finds out.

**One choice left open.** How long a trial is. The odds are worked out exactly:

| Trial | A true study passes | A false study passes |
| --- | --- | --- |
| Three pairs, two to win | 81 in 100 | 38 in 100 |
| Five pairs, four to win | 57 in 100 | 10 in 100 |

Recommended: three pairs. It is quick, and it fools a town often enough that every table meets a false cure that passed, which is the lesson. The long trial is the right rule for a later study that does more.

**Why.** The designer asked how to teach statistics, and correlation against causation (design note 18, *Statistics, cause and chance*). The game's dice are real chance, so the trial makes a player meet noise, a control, a blind and a false positive by doing them rather than reading about them. In the digital game, the same note adds a page at the end of a game that shows two things that rose together in the player's own game and the third thing behind both (L-35); that needs no rule, only the record the twin already keeps.

**The data.** `studies.json`: each study's `effect`, which the Almanac prints only in the sealed answer table and the digital game never shows; `rules.json`: `trial.pairs` and `trial.toWin`. The twin plays the trial in `docs/js/table.js` and hides the effect. On adoption, a paragraph after the University's in Part 6.

### P-44 · The Bank: deposit, letter of credit and a loan that climbs (design note 18) — new section after Law 9.6; amends the tie in Part 1 · adopted

**Adopted** by the designer on 2026-12-05, with R-127's answer in place of the last sentence of *Borrow* below: the bank lends only before round {{events.deck.lateGame.round}}, and in the last Market phase every debt is called in, paid off the deposit, then the purse, then goods sold to the board; a debt still unpaid bars its owner from winning a tie. No point is taken off, so the ladder prints no points. This proposal is now the rule in *Trade and the market* (*The bank*, after *Shopping*), with the tie in *The game*, and R-127 is marked Corrected. As adopted it also gives each player {{rules.bank.chitsEach}} debt chits, and no more loans at once, so a tie lost is not the whole price of a fortune borrowed in the last round the bank lends; makes the letter of credit a job, *Write a Letter of Credit*, one hour at the bank; and lets a banker write one for nothing. The ladder runs across the foot of the market rules sheet. The proposal is kept below as it was made.

{{fig:plate:tile-trading-house|margin|The trading house deals in goods; the bank deals in coin and time.}}

**The rule.** The **Bank** is a civic building, and its specialist is a **banker**. While it stands, a player at its place may:

- **Deposit** coin. Coin on deposit is safe from any card that takes coin, a heist, a robbery or a raid, and is drawn out at the bank.
- **Write a letter of credit** for coin on deposit, for a fee of 1 coin. The letter is paid out at any other bank, and nothing on the road can take it.
- **Borrow** a loan of 20 coin. Put a debt chit on the foot of the interest ladder. In every Market phase every debt chit steps up one figure. To repay, pay the figure the chit stands on and take it off. A chit still on the ladder at the end of the game takes the points printed beside its figure off its owner's V columns.

The ladder, at five in a hundred a round: 20 · 21 · 22 · 23 · 24 · 26 · 27 · 28 · 30 · 31 · 33 · 34 · 36 · 38 · 40 · 42 · 44 · 46 · 48 · 51 · 53 · 56 · 59 · 61 · 65.

**Why.** Design note 18. Interest is charged on interest, which is multiplication, and nothing at this table multiplies. Printing the answer as a ladder keeps the sum to one step a round and makes the lesson visible: the steps are 1 at the foot, 2 by the middle and 3 at the top, so the debt grows faster the longer it is left, and it has doubled by the fourteenth step. Deposits and letters teach what banks were first for, keeping coin safe and moving value without moving coin, which is what the Medici's letters did across Europe. A player who borrows to raise a building early and repays in a few rounds has learnt leverage.

**The data.** `buildings.json`: `bank` (category `civic`, everything else derived); `peoples.json professions`: `banker`; `rules.json`: a `bank` block with `loan`, `letterFee`, `ladder` and the points beside each figure; the ladder printed down one edge of the market rules sheet (`marketboard.json` and `components.json marketBoard`), and a debt chit in `components.json tokens`. The twin keeps deposits and debts in `docs/js/table.js`. Insurance and general average (L-40) and the assayer's test of gold (L-04) are later jobs at the same building. On adoption, a section *The bank* after Law 9.6, and the cards that take coin say that coin on deposit is safe.

### P-45 · The Theatre and its repertory (design note 18) — new clauses after Law 6.6.7 and a row in Law 7.3 · proposed

{{fig:plate:event-festival|margin|A festival lifts every spirit for a week; a theatre does it on purpose.}}

**What is in the game already.** The Theatre itself, since 26 December 2026: a play once a round for 1 cloth clears the town's unrest (Law 6.6). The repertory below is still proposed.

**The rule.** The **Theatre** is a civic building. Once a round, while it stands, its town may run the job **Stage a play**: workers spend the play's hours and the cloth for its costumes, and draw the top card of the REPERTORY deck. Staging a play clears unrest, as the table in *Unrest* says, and the card may do one more small thing, as it says. A play staged goes to the bottom of the deck. The first repertory, each card the real play and what it might do:

| Play | Where and when | What it might do |
| --- | --- | --- |
| *The Persians*, Aeschylus | Athens, 472 BC: the oldest play that survives, told from the enemy's side | A Border Dispute this round ends without a fight |
| *Antigone*, Sophocles | Athens, about 441 BC: a law against a conscience | A Tax Levy this round takes one less |
| *Lysistrata*, Aristophanes | Athens, 411 BC: the women strike to end a war | No player may start a battle at this place this round |
| *Shakuntala*, Kalidasa | India, about the 400s: a lost ring found inside a fish | The next fishing job here finds a coin |
| *Atsumori*, Zeami | Japan, the 1400s: a warrior mourns the boy he killed | Clears one more unrest |
| *The Merchant of Venice*, Shakespeare | London, about 1597: a loan and its bond | No debt at a bank here climbs this round (P-44) |
| *The Government Inspector*, Gogol | St Petersburg, 1836: a town takes a nobody for the inspector | The next Tax Levy here may be refused |
| *An Enemy of the People*, Ibsen | Norway, 1882: a doctor finds the baths are poisoned, and the town turns on him | Clears one less; a well here may be closed at no cost |

**Why.** Design note 18. The inn already clears unrest with drink (P-30); Juvenal's complaint was that Rome's people traded their vote for bread *and circuses*, and the theatre is the other half of his line, with the question of whether that is a fair way to govern left for the table. Every card is a real play from somewhere in the world, so a town that stages one meets it, and the Commonplace Book (P-41) says what it is.

**The data.** `buildings.json`: `theatre` (category `civic`, everything else derived); `recipes.json`: `stage-play`; `rules.json`: a row in the unrest-clearing table; a new file, `data/repertory.json`, with a manifest entry and a REPERTORY deck in `components.json decks`, each card's plate commissioned like any other. On adoption, a paragraph after Law 6.6.7 and a row in the table under Law 7.3.
### P-46 · A people's feet and a card's pace in the data (R-110) — amends Law 8.4.4B · proposed

**The rule.** Unchanged in words: a dwarf pays 1 less for hills and mountain, an elf 1 for forest; boots take 1 off marsh and mountain, a coil of rope 1 off hills and mountain; a travelling cloak and a staff add 1 to your pace; nothing makes a hex cost less than 1. What changes is where it is written: each is a number on the people or the card it belongs to, and the chapter prints it from there.

**Why.** R-110: a rule written only as a sentence is one the twin cannot play and two players can sum two ways. Once the numbers are on the record, Law 8.4.4B prints them as tokens like every other cost in the chapter, and the twin walks a dwarf the way a dwarf walks.

**The data.** `peoples.json`: a `travel` block on a people, `{ "hexCost": { "H": -1, "M": -1 } }` for dwarves and `{ "hexCostSet": { "F": 1 } }` for elves. `items.json`: a `travel` block on boots `{ "hexCost": { "B": -1, "M": -1 } }`, the coil of rope `{ "hexCost": { "H": -1, "M": -1 } }`, the travelling cloak and the staff `{ "pace": 1 }`. `travel.json legs`: `"hexCostFloor": 1`. A character's traits stay words for now; making them data is a larger piece of work, one trait at a time, and each that changes a number will come back as its own proposal.

### P-47 · A provision card has no wear: its K ladder is its meals (R-111) — amends Law 14.4.3 · proposed

**The rule.** A provision card's K ladder is its meals. A meal eaten takes a rung off; a meal bought at an inn or a market, or filled from your own town's stock, puts one back, up to the K box. It has no W box and never wears out.

**Why.** R-111: the card printed two ladders for one thing, and one of them made the other's refill a thing nobody could ever buy. A ration card is a sack you fill, and the sack lasts.

**The data.** `items.json`: drop `wear` from `rations-3-day` and `rations-10-day`. The class table in Law 14.4.3 says, for a provision, "never: its K ladder is its meals".

### P-48 · A fallen hero is carried to care (R-112) — amends Law 14.3.1 and 8.6.2 · proposed

**The rule.** At 0 health a character falls. It is carried to the nearest settlement that gives medical aid — a healer, an infirmary, or a physician character standing there — or, if none is nearer than its own town, home. In its own town it is tended for nothing at {{rules.rest.medicalAid.physicianPerRound}} health a round even with no healer, and stays until healed to half its H. It loses everything it was carrying on the way, as now.

**Why.** R-112: as printed, a hero who falls in a young town lies there for the rest of the game, and nothing a player can do in a round brings care to them. Home is where somebody will sit up with them, and {{rules.rest.medicalAid.physicianPerRound}} a round is the slowest care the rules already have, so a healer and an infirmary are still worth building.

**The data.** `rules.json rest.medicalAid`: `"home": { "perRound": "physicianPerRound", "note": "A fallen hero in its own town with no healer is tended at the physician's rate, free." }`. Law 14.3.1 and 8.6.2 print it.

### P-49 · The town keeps its purse; the card's coin is the hero's (R-113) — amends Law 3.2.4.1 · proposed

**The rule.** Every town starts with {{rules.currency.startingAmount}} coin, hero or no hero. The coin box on your character card is the hero's own purse: it starts in their purse, weighs as coin does, and goes into the town's coin when the hero is next at home.

**Why.** R-113: dealt at random, the card's coin box decided a town's opening more than the people chosen did, from {{characters.characters[id=elpenor].startingGold}} to {{characters.characters[id=penelope].startingGold}}. Kept as the hero's purse it is still a difference between characters — Penelope arrives a richer woman than Elpenor — but one that adds to a fair start rather than replacing it, and it puts real coin in the purse a hero takes out of town on the first day, which is when a merchant's card is worth having.

**The data.** None: `characters.json startingGold` and `rules.json currency.startingAmount` already say both numbers. Law 3.2.4.1 is reworded; `docs/js/hero.js` deals the purse instead of setting the town's coin.

### P-50 · A hero eats what they carry, and a merchant is always in town (R-114, R-115) — amends Law 8.6.1.1A and 9.6.1 · proposed

**The rule.**

1. **Away from home, a figure may eat a unit of food it carries as a meal**, where it would knock a rung off a ration card. Food in a pack is a commodity and weighs as one; a ration card is lighter for the meals it holds, which is what it is for.
2. **A player's own town deals a merchant's stock as a village does** ({{rules.market.merchantStock.village}} cards), and a town with a market as a town does ({{rules.market.merchantStock.town}}).

**Why.** R-114: the one thing that made a hero's food a decision was the ration card, and two cards in the items deck is not a thing a player can plan on. Letting a hero pack the town's own grain makes the decision the weight, which is the decision Book I already asks of a trader. R-115: a player's town is a settlement with no printed rank, and a market is what makes it more than a village.

**The data.** `rules.json upkeep.food`: `"carried": "A unit of food carried in a figure's pack is one meal, eaten in the Feeding phase as a ration card's rung would be."` `rules.json market.merchantStock`: `"playerTown": "village", "playerTownWithMarket": "town"`. Law 8.6.1.1A and 9.6.1 print them.

### P-51 · A town where you live: a real place, its near neighbour, and a road read off the real ground (R-116) — the online game's places; no clause of the Law changes · adopted

**The rule.** In the online game a town may be founded at any real place that has four things: its real latitude and longitude; its ground, fetched once; the terrain and waters its town stands on, read off that ground; and a road to a near neighbour. The neighbour is a real town a few days' walk away, and it stands there as a free town (Law 9.5A.1.1A) unless a player claims it. Its ground is fetched like any other place's. The road's ground is **read**, never typed: the straight line between the two is cut into stretches of about {{ground.roads.stretchKm}} km, each sampled, classified the way the 3D world already classifies ground, cleared of what people built, and named by the cover most of its middle {{ground.roads.corridorM}} metres either side crosses, as one hex of road in the terrain letters a route uses (Law 9.7.4.3). A stretch more than half water cannot be walked: that pair is not offered, and a different neighbour is chosen. Deposits cannot be seen from above, so a read town keeps the common ones.

**Why.** R-116. "My place" is the strongest hook a game about the real Earth has, and it is only worth having if the place plays like the two that already do: a market, a road and a far town to trade with. Three ways were weighed, and the designer asked for all three rather than one, because each is right at its own distance. So the rule is **three layers, one per distance**, and only the first is built now:

- **Layer 1, near: a neighbour and a road read off the real ground** (the rule above; was P-51.2). A road of a few days keeps the game's own scale, about four kilometres a hex, the scale of the road between The Vale and Saltmarsh Harbour.
- **Layer 2, far by land: the long road on the big board** (P-62; was P-51.1). Honest about distance, played on the Mediterranean board's own hexes so nobody walks fifty small ones.
- **Layer 3, far by sea: a harbour ships across the board** (P-63; was P-51.3). Fits the ports best and needs the online game to sail a ship first.

**The data.** `data/places.json`: a new place carries `earth`, `rank` and `read`, and so does its road; `node tools/build-ground.mjs` writes the place's `ground` (terrain and waters) and the road's letters back into that file and fails in CI if they drift. `data/ground.json roads` (the stretch, the corridor, the water limit and which road letter each cover counts as: meadow and dry grass G, forest F, scrub and rock H, marsh B, sand D, snow T) and `placeGround`. `tools/earth/ground.py` samples each road's stretches into `data/earth/roads/` as well as each place; a person runs it, or a session with the network. `node tools/start-places.mjs` lists every real place and what it still lacks, and the start sheet reads the same list.

**Adopted** by the designer on 2026-12-04 as the three layers above, layer 1 built now. The first pair is in western Greece near the Vale: **Thermo**, above Lake Trichonida, and **Nafpaktos** on the Gulf of Corinth, about 24 km apart over the mountains. Their road read as six stretches, three of forest, a rocky rise, a meadow and forest down to the harbour (`F F F H G F`), and both are starts on the start sheet. Two coastal pairs were tried first and refused by the rule, as it should: the lines from Amfilochia to Vonitsa and from Astakos to Mytikas each cross open water.

### P-62 · The long road: a real place reaches the far harbours on the big board (R-116) — the online game's travel; no clause of the Law changes · proposed

**The rule.** P-51 layer 2. A trader leaving a real town for a place beyond its near neighbour goes onto the Mediterranean board: the journey runs over that board's own hexes, from the hex the town stands in to the hex of the far place, and takes rounds the way a ship's voyage on the Atlas does, while the town carries on without the trader. The cost of each big hex is read off the board's own terrain, so a road over the Pindus is slower than one along the plain.

**Why.** The near road gives a town a neighbour; this gives it the rest of the sea's coast. A Mediterranean hex is about 140 km, so walked at the near road's scale The Vale to Athens would be some fifty hexes; on the big board it is a handful, and the clock already knows how to let a traveller be away for several rounds.

**The data.** A `far` entry beside `routes` in `data/places.json`, or nothing at all if the far journey is worked out from the Mediterranean board and `docs/js/atlas.js` the way the Atlas lanes are; what a big hex costs on foot and by cart in `data/travel.json`. Not built: it waits for the online game's clock (Roadmap step 4) to carry a traveller across rounds.

### P-63 · Harbours trade by sea (R-116) — the online game's travel; no clause of the Law changes · proposed

**The rule.** P-51 layer 3. A real town whose ground has water and which stands at a harbour on the Mediterranean board may send a ship from it: the voyage runs over the board's sea hexes on its winds the way the Atlas sails its lanes (`docs/js/atlas.js`), to any other harbour, and the ship's hold is its cargo.

**Why.** Every harbour the 3D world has ground for (Athens, Alexandria, Venice and the rest) is a port first. Their far trade went by sea, and inland towns are better served by layer 2.

**The data.** Ships are already vehicles (`data/vehicles.json`) and the winds are already grown over the Atlas (`data/earth/winds.json`); this needs the Mediterranean board's own winds, grown the same way, and the online game to sail a ship. Not built.

### P-64 · Unknown ground, and what shows through it (R-128) — new clause after Law 11.1.3 · proposed

**The rule.** Law 11.1.3A: *Playing with unknown ground.* The table may agree to play with the ground hidden: every hex a player's own hero has not walked is face down to that player. A lair shows through it to everybody, as a monster card on a blank hex, because it attacks any party that ends a leg there; a trace and a cave stay face down until that player's hero walks the hex. Without the agreement, everything on the board is in plain sight, as now.

**Why.** R-128: the online game hides ground the rules never hide, and a lair hidden with it springs on a player who at the table would have seen it and stopped short (Law 8.4.3). Hiding the ground keeps the pull of the next hill; showing the lairs through it keeps the warning the table gives. A trace or a cave is a reward, not a danger, so it can wait to be found.

**The data.** `rules.json discovery.unknownGround`: `{ "optional": true, "showsThrough": ["lair"] }`; Law 11.1.3A prints it, and `docs/js/unknownground.js` reads `showsThrough` rather than hiding every find on a blank hex.

### P-52 · Towns at one place can always deal (R-117) — amends Law 9.1.2 · proposed

**The rule.** Law 9.1.2 reads: Two players trade whenever they can reach each other: **towns that stand at the same place**, heroes or merchants standing in the same hex or settlement, or trading houses joined by a route, below.

**Why.** It is what the twin has always played, and what a shared market means: the people of two towns at one place meet at it every day. Without it nobody can deal with anybody until a merchant is trained or a trading house is built, which is most of the game.

**The data.** None. The twin already plays it (`Table.canReach`).

### P-53 · A trader may deal where it stands (R-118) — amends Law 9.1.2 and inserts Law 9.5.1A · proposed

**The rule.** After Law 9.5.1: **A trader** away from home may deal with any town at the place where it stands, and with any other player's trader there, from its pack and into it, with no spread. It is still not a merchant: with the board it trades at the spread. Law 9.1.2 adds "a trader at the other's place" to who can reach whom.

**Why.** Deals between towns at one place are worth only the spread (R-118). The deals that teach buying cheap here and selling dear there are between places, and a trader is the piece that goes there. A merchant figure keeps what makes it worth training: no spread at the board, and reach at any distance through a trading house.

**The data.** None. In the twin, `Table.canReach` gains the trader's case and a deal made by a trader takes from and puts into its pack, the way its trades with the board already do.

### P-54 · A gift stays a deal (R-120) — no clause of the Law changes · proposed

**The rule.** Law 9.1.2 stands as written: any price includes nothing. Nobody enforces a bargain but the table, and that includes a gift.

**Why.** Any rule against a gift is beaten by a price of one coin, so a rule would only make the table check prices without stopping anything. What stops kingmaking at a table is that everybody sees it. The twin keeps the same answer: every deal is a move in the game's record, which anybody can play back, and a server seat is joined by its own code. The other way, if the designer wants one, is that a deal must move something each way; it is listed here so that it is a decision, not an oversight.

**The data.** None.
### P-55 · A taster game of eight rounds (R-121) — amends Law 1.3.1, 4.3.3 and 4.10.1 · proposed

**The rule.** A game is {{rules.victory.gameLengthRounds}} rounds, or 8 for a **taster**: a first game for a new table, or one that has an evening and no more. Choose the length at setup and announce it with the hourglass. Everything that hangs on the length of the game hangs on the length chosen:

- **The last round** is the eighth. Its Feeding phase is the last night, and every mouth a town cannot feed costs {{pts:score.lastNight.perMouth}} as it always does (Law 1.6.1.6A). The game ends when its Market phase is done (Law 4.10.1).
- **The second event card** comes from the round after half the game: round {{events.deck.lateGame.round}} in a full game, round 5 in a taster (Law 4.3.3). The late game is the second half of whatever game is played.
- **The score** is kept exactly as in a full game, and a taster is won on it the same way. It is not comparable with a full game's score and is never set against one.
- **Nothing else moves.** A crop still ripens in the rounds its table prints, a sapling still takes the rounds its climate says, and game (wild animals) still grows back as fast. In eight rounds that is two harvests from a farm sown early, which is the lesson: sow on the first day.

**Why.** R-121: a first game that cannot be finished in one sitting teaches everything but how a game ends and who wins it. Eight rounds is two evenings' play at the table's own hourglass of {{clock.dayMinutes}} minutes, or two hours at fifteen, and it is long enough for a hut, a farm, two harvests, a market and a trader to come home. The cost is that the late game (two cards a round) lasts four rounds instead of twelve, and a strategy that needs twenty rounds to pay, a mine and a smelter and steel, does not pay in a taster at all. That is the point of a taster, and it is why the full game stays the default.

**What it needs on the table.** Nothing printed. A ledger's rows run 1 to {{rules.victory.gameLengthRounds}} and a taster uses the first eight; the player board's round track is the same track.

**The data.** `rules.json victory`: a `lengths` list, `{ "id": "full", "rounds": 24 }` and `{ "id": "taster", "rounds": 8 }`, with `gameLengthRounds` kept as the full length, so every chapter token that prints it still prints 24. `events.json deck.lateGame`: `fromHalf: true` beside `round`, so the round is worked out as half the chosen length plus one, which is 13 for a full game as it is now. The twin takes the length at `Table.newTable` (a `rounds` option, the full length when none is given) and reads it wherever it reads `gameLengthRounds` today: the last night, the end of the game, the late game and the bar's "day 3 of 24". The front door of the online game offers *A taster: 8 days* under More choices. On adoption, one sentence in *The game*, *Length*, and one in *The round*, *Events*, printed from those tokens, and a Law amendment to 1.3.1, 4.3.3 and 4.10.1.

### P-56 · Animals caught alive and tamed (R-122) — new clauses after Law 6.3.3.1A; amends Law 6.6.5.1 · adopted

**Adopted.** This proposal is now the rule, in *Commodities, recipes and buildings* (after the game, and in *Extraction and production*), and R-122 is marked Corrected. The printed pasture card and the recipe count carry the three jobs. The proposal is kept below as it was made.

**The rule.**

1. **Room.** A pasture holds {{buildings.buildings[id=pasture].livestockSlots}} head, and every pasture a town owns adds its own. Every animal in it takes a place: each head of livestock (a coop of chickens is one), each head of new stock, each animal on the rope on its way there, and the young a Graze Livestock is still raising. Nothing is caught or bred past the room. A head bought at a market is never refused, but a town that buys past its room breeds nothing until it has room again.
2. **What can be caught.** {{count:husbandry.kinds}} kinds of animal can be caught alive and tamed, and each becomes a kind of livestock, as the table below says. A deer, a gazelle and a kind kept wild are never caught. A **feral herd** (horses or cattle gone wild) is counted apart from a town's game and is never hunted, only caught.
3. **The catch.** *Lasso an Animal* ({{recipes.recipes[id=lasso-animal].effortHours}} hours, a lasso, at a town with a pasture) ropes one animal. *Muster a Herd* ({{recipes.recipes[id=muster-herd].effortHours}} hours, a lasso and a horse to ride) drives a herd. Either way, roll two BLUE dice for you against two RED dice and the kind's wildness, and take the red from the blue. Nought or better and it is held; worse and it is away, the hours spent and the lasso worn. A muster brings in one head, and one more for every point the roll is over nought, but never more than the kind's largest herd, than stands above its breeding stock, or than the pasture has room for. A catch takes only from above the breeding stock, as a hunt does: a mouflon or a wild boar from the town's game, a feral horse or cow from its own herd.
4. **Taming.** An animal caught is **new stock** in the pasture. In every Feeding phase, after the town has eaten, each head of new stock eats {{husbandry.tame.fodder[commodity=grain].qty}} grain and is one night tamer; one the stockpile cannot feed breaks out that night and goes back to the wild. *Gentle the New Stock* ({{recipes.recipes[id=gentle-stock].effortHours}} hour at the pasture, once a round) makes every head of new stock {{husbandry.tame.gentle.adds}} night tamer at once. A head tamed for its kind's nights is livestock: bred, sheared, milked, butchered and sold like any other.

| Wild kind | Becomes | Wildness | Nights to tame |
| --- | --- | --- | --- |
| Mouflon | Sheep | {{husbandry.kinds[id=mouflon].wildness}} | {{husbandry.kinds[id=mouflon].tameNights}} |
| Wild boar | Pig | {{husbandry.kinds[id=wild-boar].wildness}} | {{husbandry.kinds[id=wild-boar].tameNights}} |
| Feral horse | Horse | {{husbandry.kinds[id=feral-horse].wildness}} | {{husbandry.kinds[id=feral-horse].tameNights}} |
| Feral cattle | Cattle | {{husbandry.kinds[id=feral-cattle].wildness}} | {{husbandry.kinds[id=feral-cattle].tameNights}} |

**Why.** R-122: a pasture had one door, the market, and a limit that nothing counted. Every animal a farm keeps was caught once, and the game already counts the wild animals at every place; catching them alive is the other thing a town can do with that count, and the breeding stock protects it the same way whichever way an animal leaves. The roll is the market's and the battle's own: blue is what you want, red what stands in your way, so a player who has rolled one market already knows how a catch is scored. Taming costs grain every night, so a herd is a cost before it is a gain, and a town that cannot feed it loses it.

**What it needs on the table.** New stock is a number a table has to keep for each head: how many nights it has been fed. One way is the livestock token laid face down in its pasture slot with a pip for each night, turned face up when it is tame; another is a row on the mini-map sheet's HOLDINGS panel. A feral herd also needs a count of its own beside the game column of the ledger. Until one is chosen this is a rule for the digital game, played by the twin (`docs/js/engine.js`, `docs/js/table.js`) and by hand in the 3D world: walk up to a still animal and throw the loop (R), muster a herd from horseback (U), lead it home on the rope and pen it (E), or let it go (L). The herder's code, as the hunter's code does for a hunt, says what a player is held to by hand.

**The data.** `data/husbandry.json` (new): the kinds, the catch, the taming, the room, the herder's code and how each kind of livestock looks in the 3D world. `data/wildlife.json`: feral horse and feral cattle (`feral: true`) and each region's `feral` list. `data/tools.json`: the lasso, made at the weaver from {{tools.tools[id=lasso].craft.inputs[commodity=rope].qty}} rope. `data/recipes.json`: Lasso an Animal, Muster a Herd and Gentle the New Stock. On adoption, a paragraph after Law 6.3.3.1A and a sentence in Law 6.6.5.1, printed from those tokens.

### P-57 · The road's results as data (R-123) — amends Law 11.2.4, 11.2.9 to 11.2.13 · adopted for pirates 2026-12-31

**The rule.** Unchanged in words, with one thing settled: what bandits and pirates take is a share of the goods carried at their base value *and* of the coin carried, because coin weighs and is carried like any other load. Every number in the five results is printed from the data, and a beast an event card lays fights and runs on the card that lays it.

**Why.** R-123: five results printed their numbers only as words, so a table could not check them against anything and the twin could not play them; and an event's beast with no pace was outrun by everybody.

**The data.** `discovery.json results`: `bandits` `{ "strength": 2, "perKg": 500, "toll": 0.25 }`; `hazard` `{ "damage": 1, "orWear": 4, "orDiscard": "coil-of-rope" }`; `pirates` `{ "strength": 3, "toll": 0.3, "run": { "paceNextRound": 0.5 } }`; `flotsam` `{ "units": 2, "rerollCategory": "livestock" }`; `hoard` `{ "coin": 20, "items": 1 }`; and `"tollOf": ["goods", "coin"]` on the two that take a toll. `events.json`: a `pace` on every `spawn` effect (the Wolf Pack's wolves at a cinder wolf's {{monsters.monsters[id=cinder-wolf].pace}}). Law 11.2.4 and 11.2.9 to 11.2.12 print the tokens, and 11.2.13 stays as it is.

**Adopted for pirates only** (designer, 31 December 2026), with the boarding fights: their toll falls on the goods and the coin aboard, and running costs half the next leg (Law 11.2.10.1 and 11.2.10.2; `data/pirates.json toll`, `tollOf` and `run`). Bandits, hazards, flotsam, hoards and an event's beast are still proposed, and nothing about them has changed.

### P-58 · No roll in a settlement (R-124) — amends Law 11.1.1 · proposed

**The rule.** When a leg ends on a hex of the map, roll for discovery there. A leg that ends in a settlement makes no roll: the place is walked, lit and watched, and what it holds is its market and its merchant.

**Why.** R-124: no table is read by a settlement, so "every leg" asked a question the tables could not answer. The monster band already shrinks within a hex of a settlement (Law 11.1.5.1); the settlement itself is the end of that slope.

**The data.** None. `discovery.json`'s `$comment` says "a leg that ends in a settlement rolls nothing". Law 11.1.1 gains the sentence.

### P-59 · The open road deals only what a hero can meet (R-125) — amends Law 11.2.5 and 12.1.5.1 · proposed

**The rule.** Two changes.

1. **Not every monster walks the open road.** A monster card marked *named* is dealt only by the card, quest or chapter that names it, never by a discovery roll. Vhalrik the Cinder-Crowned and the Hoarwyrm are named.
2. **Anybody may run, at a price.** A party that cannot outpace what it has met may still withdraw: the monster takes one free exchange first, as it does against a fleeing cargo vehicle (Law 12.1.5.2). A party that outpaces it goes free, as now.

**Why.** R-125: a starting hero on foot could neither beat nor outrun most of the deck, so a monster roll was a death the player had no say in. The first change keeps the two greatest monsters for the stories written about them. The second turns "may not decline" into a choice with a cost, using a rule the chapter already has.

**The data.** `monsters.json`: `"named": true` on `vhalrik-the-cinder-crowned` and `hoarwyrm`, and the discovery draw skips a named card. `rules.json conflict`: `"withdrawUnderPursuit": { "freeExchanges": 1 }`, which Law 12.1.5.1 and 12.1.5.2 print, and which the free exchange against a cargo vehicle then reads too.

### P-60 · A cave holds one hoard (R-126) — amends Law 8.4.7.1 and 11.2.7 · proposed

**The rule.** A cave is spent when its draw turns up the hoard or nothing, or when a monster drawn in it is slain. A monster drawn in a cave and left standing lairs at its mouth. A spent cave is a known camp, as now.

**Why.** R-126: "once emptied" named no event, so a cave was a well a lantern could draw from once a round for the whole game. Spending a cave on its hoard, or on a draw that finds nothing, ends that, and leaves a trace or a hazard as a reason to go back.

**The data.** `discovery.json tables[id=cave]`: `"spentOn": ["hoard", "nothing", "monster-slain"]`; `travel.json caves.inside` reads it. Law 8.4.7.1 and 11.2.7 print it.

### P-61 · Foreign exchange: a coin for every region and period (design note 19) — new section after *The four kinds of good* in Part 9 · proposed

{{fig:plate:tile-trading-house|margin|The money-changer sits in the market, beside the merchant.}}

**The rule.** When towns in two or more **currency areas** are in play, every market prices in its own area's coin, and a player buys there only in that coin. Your town's coin box holds your area's coin. Nothing else changes for a game played in one area.

- **Changing money.** Every market has a **money-changer**, who deals in lots of {{currencies.lot}} coin and in **silver**, which any changer takes and no market does. The changer buys a lot of a coin for its **rate** less {{currencies.changer.spread}} silver, and sells one for its rate plus {{currencies.changer.spread}}. To change one coin into another, sell it for silver and buy the other with the silver. Two players may change money between themselves at any rate they agree.
- **The rate.** A currency's rate is the silver a lot of it fetches, on a printed row of nine figures with par, 10, in the middle. In every Market phase each currency in play rolls as a commodity does, two BLUE for demand, two RED for supply and the GREEN die, adds its **pulls**, and steps along its row as the swing ruler says. It never steps off either end.
- **The pulls**, each read off the table: **the tray**, the changers' stack of that coin, adds +2 when it is empty, +1 below its starting {{currencies.tray.startLots}} lots, −1 above, −2 at double; **debasement**, the leftmost figure still showing on the coin's strip; **debt**, −1 for two debt chits on the bank ladders of its towns and −2 for four (P-44); **trouble**, −1 while any of its towns stands at the riot line.
- **The mint.** A currency's mint is a job at a Bank (P-44) in its area, held by the town whose Bank was built first. Once a round, in its Production phase, that town may **debase**: take a lot of its coin for nothing and put a pip on the coin's debasement strip, on the leftmost figure. The pip never comes off.
- **Region and period.** Which coin a region pays in is set by the board and its period: the Mediterranean board about 200 BC, the Atlas about 1600, and the Wine-dark Sea, where there is no coin at all. A region with no coin of its own takes the one its period names, or any coin at par.

**Why.** Design note 19. Exchange is the one part of money the game does not teach, and it is a lesson the market already knows how to play: a rate moves on the same dice and the same ruler as a price, so a player who has rolled one market has learnt it. Every pull is something the players did, so the rate is theirs: buying a region's goods empties its tray and firms its coin, borrowing weakens it, a riot frightens it, and debasing it is free money now paid for by every holder for ever. Changing through silver in lots of ten keeps it to two look-ups and a subtraction, which is how merchants compared coins for centuries; nothing multiplies. Gresham's law, that bad money drives out good, arrives without a rule.

Three ways to bring it in, for the designer to choose:

- **P-61.1 Whenever two areas are in play** (the rule above). Realistic, and a cost only to the games that have a reason to pay it.
- **P-61.2 An optional module**, chosen at setup like a campaign. Lighter for a first game, and a table can leave it out on purpose.
- **P-61.3 The online game first.** The twin rolls the rates and keeps the trays, and the table learns it by watching; the printed version follows once it has been played.

**The data.** `data/currencies.json` (new, with a manifest entry and validator checks): the lot, the silver, the rate row, the spread, the tray, the debasement strip, the four pulls with what each is read off, the three periods with their boards, and every coin with its regions, a line about it and its source. On adoption: an exchange ledger in `ledger.json` and `components.json ledger` (one row per currency), a tray and a strip per currency and a silver token in `components.json tokens`, the strip on the market rules sheet (`marketboard.json`); `docs/js/engine.js` rolls a rate as it rolls a price; a section *Foreign exchange* in Part 9; and a lesson in `data/lessons.json` for the money-changer, the debasement strip and Gresham's law.

### P-65 · Embassies: friendly, neutral and hostile neighbours (design note 20, R-129) — Expansion I; a new Part of the Law on adoption · proposed

{{fig:plate:tile-trading-house|margin|The trading house reaches a neighbour along a route; the embassy reaches the neighbour itself.}}

**The rule.** Every other town you can reach, each other player's and each free town, is your **neighbour**, and each pair of neighbours has one **stance**, the same from either side: **friendly**, **neutral** or **hostile**. Neutral is no chit and the rules as printed. Friendly is a chit olive branch up: your travellers trade at a friend's market with no spread, and neither pays a toll on the other's roads. Hostile is the same chit spears up: the two markets will not trade with each other's travellers, no deal is struck, and a leg into a hostile town's road pays the road's whole toll cap.

- **The Embassy** (BLD-51) is a civic building that needs a Town Hall. Its one job is **Parley**, {{recipes.recipes[id=parley].effortHours}} hours: an envoy to one neighbour, at most once a round each.
- **The Parley** is two blue dice against two red. Add +1 for every full 10 coin of gift, to at most +3; +1 if they have an embassy too; +1 if a trader of yours stands at their place; −2 if you owe them coin. Win by {{diplomacy.parley.margin}} or more and the stance steps one warmer; lose by as much and it steps one colder.
- **Turning hostile** is free, needs no roll, and is done in your own turn. Coming back is a Parley a step at a time.
- **Seizing a pack** (P-65.2, built): in your own turn, take up to {{diplomacy.seizure.units}} units of goods from the pack of each trader or merchant of an enemy town on your road or at your place. A seized figure goes home empty-handed. You may turn hostile and seize in the same turn.
- **Free towns** never parley or turn hostile, but may be parleyed.
- **Computer players** play tit for tat with reciprocity: never hostile first, a gift only when it is their turn to give, a seizure from an enemy's trader still on their road when a neighbour turns on them, and an envoy to make peace {{diplomacy.computerPlayers.forgiveAfterRounds}} rounds after a neighbour turns hostile.

**Why.** Design note 20. It is the game's first lesson in diplomacy and it is played, not read: trust is slow to build and quick to break, gifts tip fair dice, and the strategy that wins is the one Axelrod found. It costs a table one building, one job and a handful of chits, and the base game is untouched without it.

Three ways to go on, for the designer to choose:

- **P-65.1 Keep it an expansion** (as built). Printed in its own annex, played by tables that want it, and the base game exactly as it was.
- **P-65.2 Give hostility a temptation** (built, and kept by the designer as part of the expansion, with P-65.1): an enemy's trader on your road gives up {{diplomacy.seizure.units}} units of its pack, a fixed count with no battle, so a round between neighbours is a true prisoner's dilemma (betray 3, keep faith 2, both hostile 0, betrayed −3). In the tournament tit for tat still wins, the two betraying strategies come last, and the free rider falls back but still edges tit for tat head to head (R-129). A seizure by force, through battle (Part 12), is left for a later expansion.
- **P-65.3 Adopt it into the base game** as a new Part of the Law after *Trade and the market*, with the chits in the box.

**The data.** `data/diplomacy.json` (new, a manifest entry, reference checks and validator checks that the Parley job's own words carry the data's numbers, and that the seizure's rule carries its count and only the hostile stance may seize); the Embassy in `data/buildings.json` and Parley in `data/recipes.json`, both tagged `expansion: embassies`; the expansion in `data/expansions.json`; six lessons, L-57 to L-62, in `data/lessons.json`; the model in `docs/js/diplomacy.js`, checked by `tools/check-diplomacy.mjs` in CI. On adoption as P-65.3: a chapter in `docs/rules/`, the stance chits in `components.json tokens` with their two marks drawn by `build-icons`, and `docs/js/table.js` calling the model where it now charges the spread and the toll.

### P-66 · Sailing the Atlas (R-130) — new subsection after Law 8.4.8, *Wind* · proposed

**The rule.** Law 8.4.8A, *On the Atlas.* A ship on the Atlas moves one Atlas hex a leg. Every Atlas hex prints its wind as an arrow. Before a ship leaves a hex, read the arrow against the side she leaves by. **With the wind** (the arrow points out through that side or either side next to it), the step costs one leg. **Across it**, also one leg. **Into the wind** (the arrow points in through that side or either side next to it), two legs. In a **calm** hex (no arrow), roll a d6: on 1 or 2 she makes no way this round. A ship's card pace does not count on the Atlas. It counts on a Region board, where Law 8.4.4 prints the ground.

**Why.** R-130: the Atlas's own wind rule is a cosine a table cannot work out, and it is marked an example. This keeps what it teaches, that the trade winds make one way round the world quick and the other slow, in a reading a table can make off a printed arrow. It also keeps the d6 the airship already uses for weather. The two scales still disagree, and that is the second decision. **P-66.1** accepts it: the Atlas is a board of its own, and its rounds are its own. **P-66.2** brings the Atlas's move down to one hex every two legs, which matches the Region board's 700 km a round and doubles every voyage: Lisbon would take fourteen rounds out of a game of {{rules.victory.gameLengthRounds}}.

**The data.** `data/earth/winds.json exampleRule` becomes `rule`, with `withWind 1`, `across 1`, `againstWind 2` and `calm` read as a d6 face list, and `status: adopted`. `docs/js/atlas.js stepCost` reads whole numbers, and `build-atlas` prints the arrow on every hex (it already draws `winds.svg`). The lanes re-sail on the new costs.

### P-67 · Eating, drinking and sleeping aboard (R-131) — amends Law 8.6.1.1A, 8.6.1.2 and 8.6.1.3 · proposed

**The rule.** Law 8.6.1.1A adds: *aboard a vehicle, a meal may be eaten from food in its hold, one unit a meal.* Law 8.6.1.2 adds: *water carried in a hold is drink: one unit puts every figure aboard back to Thirst 0.* Law 8.6.1.3 adds: *a ship's deck is a camp for whoever is aboard, unless the ship fought that round.*

**Why.** R-131: on a voyage of seven rounds or more, the rule as printed starves and parches every figure aboard while the hold carries tonnes of grain and water. Ships carried their stores, and that is what the hold is for.

**The data.** `data/rules.json upkeep.aboard`: `{ "mealPerUnitOf": "food", "drinkFrom": "water", "camp": true }`. The chapter prints it, and `docs/js/hero.js night` reads it.

### P-68 · Straits, and where a Region board meets the Atlas (R-132) — amends Law 8.4.4A, new clause after Law 2.1.1 · proposed

**The rule.** Law 8.4.4A adds: *a **strait** printed on a board is water to a ship or a barge, whatever the hex beneath it, at the cost of shallow water.* Law 2.1.1A: *a ship on a Region board reaches the Atlas at the harbour the Atlas names for that board, and goes on from there on the Atlas; a ship on the Atlas comes onto the board the same way.*

**Why.** R-132: the Mediterranean board shuts the Strait of Gibraltar and the Bosphorus because each is narrower than a hex, and its own lesson says a fleet has to pass both. A strait marked on the board is the smallest change that lets a voyage from Greece go west, past Lisbon and onto the Atlas, instead of over Europe. P-63 needs it too.

**The data.** `commission.straits` on `data/maps/earth-mediterranean.json`: a list of `{ id, name, lat, lon, toLat, toLon }`, as real places, never hexes. `tools/draw-map.mjs` lays the strait's hexes and draws a channel mark, and `docs/js/atlas.js` counts a strait hex as water. The Atlas already says which port opens onto which board (`atlas.ports[].board`).

### P-69 · A ship within reach (R-133) — new clause after Law 14.5.2, and amends the waterside ladder · adopted

**Adopted.** This proposal is now the rule, in *Heroes, vehicles and gear* (Vehicles, *Passage*) and *Trade and the market* (Port cards: a harbour from town rank by the water), and R-133 is marked Corrected. The fare is its own figure, `transport.json ship passagePerRound`, set at the mode's upkeep. A merchantman has no card and so no hull: what a fight at sea does to one is R-163. The proposal is kept below as it was made.

**The rule.** Law 14.5.2A, *Passage.* At any settlement with a harbour, or a dock on the sea, a hero may buy **passage** on a merchantman to any harbour a ship could sail to. It costs {{transport.modes[id=ship].upkeep}} coin a round of the voyage, paid before she sails. The merchantman sails as a ship with no card, at the mode's pace, carries the hero and their pack, and is gone when she arrives. Separately, a free town of town rank by the sea has a harbour standing.

**Why.** R-133: no opening reaches a ship, and every seaside start is a village or a town. Passage is what a person without a ship did, and it puts the Atlas, the sea results and the Odyssey's voyages within reach of any hero who can pay. Owning a ship stays the bigger step and the one with a hold.

**The data.** `data/transport.json` ship `passagePerRound` (the mode's upkeep figure, or its own). `data/ports.json start.waterside.town` gains `harbour`.

### P-70 · Port cards for the Atlas (R-134) — amends Law 9.5A.1 · proposed

**The rule.** Law 9.5A.1 reads: *every board with harbours on it has a port card for each*, the Atlas included. A port card of the Atlas prints its berth, two goods cheap and two dear, and a line about the place, as the Mediterranean's do.

**Why.** R-134: with no card, every far market starts where home does, and a voyage costs rounds and coin for nothing. Cheap and dear on the card are what make a voyage worth taking: spices cheap in Mumbai and dear in London, furs the other way. The card is the one place a far port's character can be printed without a rule of its own.

**The data.** `data/ports.json ports[]` gains a card for each port in `earth-atlas.json settlements`, with `map: "earth-atlas"`, a `trait`, and `cheap` and `dear` steps, exactly as the Mediterranean's. `docs/js/voyage.js` opens a far port's market on the card's steps and charges its berth.

### P-71 · Who comes ashore from a wreck (R-135) — amends Law 14.5.4.5 · proposed

**The rule.** Law 14.5.4.5 adds: *Every figure aboard is carried to the nearest settlement, as a fallen figure is (Law 14.3.1), and loses its pack and purse to the sea; its kit stays with it. Each takes 1 damage, and one brought to 0 falls.*

**Why.** R-135: the rule says what happens to the cargo and not to the people. Keeping the kit and losing the coin is the story of every shipwreck worth telling. Odysseus came ashore naked and alive, and a hero who loses the ship should lose a voyage and not the game.

**The data.** `data/rules.json wreck.aboard`: `{ "damage": 1, "keeps": "kit", "loses": ["purse", "pack"] }`. Law 14.5.4.5 prints it.

### P-72 · A fight at sea (R-136) — amends Law 14.5.4.4 and 12.2.1.1 · adopted for pirates 2026-12-31

**The rule.** Law 14.5.4.4 adds: *In a fight at sea, the party aboard fights as on land; the side's losses come off the hull until it is at 0, then off the figures.* Law 12.2.1.1 adds: *a ship with nobody aboard fights at the S on its card.*

**Why.** R-136: who fights and who bleeds at sea is not said, and a ship at strength 0 loses to every pirate. A crew fighting from its deck while the hull takes the blows is what a sea fight is. The ship's own strength is for the ship that sails with nobody aboard (Law 14.5.4.6), which the rules already allow.

**The data.** `data/vehicles.json`: each ship card's `start.strength` is given a figure (all are 0 now). `data/rules.json conflict.atSea.woundsHullFirst: true`.

**Adopted for pirates only** (designer, 31 December 2026), with the boarding fights: your hero fights from the deck and the hull takes the wounds (Law 11.2.10.3). At hull 0 the ship is wrecked, as Law 14.5.4.5 already says, so no wound passes on to the hero as was proposed here. The same words for every other fight at sea, and a ship with nobody aboard fighting at its own strength, are still proposed. The data above is still to do.

### P-73 · Upkeep (R-137, R-28) — amends Law 9.7.3 · proposed

**The rule.** Law 9.7.3 reads: *Upkeep is coin, paid in the Night phase for each round the vehicle made a leg or lay loaded, out of the purse of the figure aboard, or the town's if nobody is. A vehicle whose upkeep is not paid makes no leg the next round.* The column in Law 9.7.2 is headed "Upkeep, coin a round".

**Why.** R-137: the clause names no phase, no purse, and no cost for not paying. A crew that is not paid does not sail. That is a cost a table can feel and play.

**The data.** None beyond the column's heading. `docs/js/voyage.js` already pays at night from the purse, and stops instead of sailing on.

### P-74 · A ship's slots are her hold (R-138) — amends Law 14.5.4.2 · proposed

**The rule.** Law 14.5.4.2 reads: *Its modifications are tucked under its card (Law 14.6.2). Its cargo lies in the four kit slots of an items board beside it, each slot one **lot** of a quarter of its CG, one good to a lot.*

**Why.** R-138: the clause puts both fittings and cargo in four slots and the clause after says fittings take none. Fittings under the card and lots in the slots is what Law 14.6.2 already says, and a lot gives the event cards something to count (R-141).

**The data.** None typed. A lot is derived from the card's CG over the slot count (`itemboard.json slots[id=kit].count`), the same way a building tile's size is derived.

### P-75 · The quay (R-139) — amends Law 9.7.4.5 · proposed

**The rule.** Law 9.7.4.5 adds: *Cargo landed at a harbour may lie on its quay, up to one ship's hold, until it is sold or carried inland; it does not spoil there for want of room.*

**Why.** R-139: a hold of 30 to 80 tonnes against a stockpile of one or two cannot be loaded or landed. A quay is what a harbour is for, and the clause keeps the stockpile rule whole for every other mode.

**The data.** `data/buildings.json` harbour `quayKg`, read off the largest ship hold in `vehicles.json`, never typed.

### P-76 · Storms hurt a hull (R-140) — amends the Storms at Sea card · proposed

**The rule.** Storms at Sea adds: *Every ship at sea takes 1 damage on its hull.* Law 14.5.4.4 already says an event walks the hull down.

**Why.** R-140: three cards and two fittings guard against storm damage that no card deals. One point of hull a storm makes them mean something, and makes a ship's hull a number a player watches.

**The data.** `data/events.json storms.effects` gains `{ "type": "hull", "op": "damage", "value": 1, "modes": ["ship"] }`. `docs/js/tableevents.js` plays it through the voyage.

### P-77 · Cargo tokens on a carded vehicle (R-141) — amends Law 10.2.10 · proposed

**The rule.** Law 10.2.10 adds: *on a vehicle's own board a token is one unit of a good, counted from the most valuable down.* (With P-74 adopted, a token is one lot.)

**Why.** R-141: the cards that take cargo from a ship have nothing to count on the ship a hero owns. A unit is what the twin already counts for a trader's pack.

**The data.** None.

### P-78 · Going aboard (R-142) — amends Law 8.3.3 · proposed

**The rule.** Law 8.3.3 adds: *A ship or an airship carries any figures whose burden its hold has room for. A figure goes aboard or ashore at a settlement where the vehicle lies, at no cost of pace, before the vehicle's leg.*

**Why.** R-142: as printed only one train card carries a passenger, and a hero cannot sail. The Atlas and the Odyssey both need a hero aboard.

**The data.** None. `transport.json` modes may carry a `passengers` count where a card means to limit it.

### P-79 · A ship at night (R-143) — amends Law 8.4.6.3 and Gullwing's quirk · proposed

**The rule.** Law 8.4.6.3 reads: *A ship makes no night leg on a torch. With a lantern rigged, she sails half her pace; with a lantern and a compass, her full pace.* Gullwing's quirk reads: *Full pace at night, and her lantern never wears.*

**Why.** R-143: three lines give a ship three different nights, and Gullwing's quirk gives her nothing every other ship lacks.

**The data.** `data/travel.json night.ships` rewritten to say the three cases. `data/vehicles.json` VEH-04 `quirk`.

### P-80 · Three quirks in the game's own terms (R-144) — amends VEH-06, VEH-14 and VEH-15 · proposed

**The rule.** *Ember Coast Trader:* she sells one place better on the ledger row, and pays no berth, at a harbour on the African shore of the Mediterranean. *The Red Lantern:* she may burn 1 coal a round for +2 pace, and a storm does not slow her. *The Carrion Queen:* at a harbour she does not own she pays twice the berth; at the end of her leg, a ship in her hex hands her one token or fights her.

**Why.** R-144: as printed the three quirks multiply a price, name a coast no board marks, read a wind roll ships do not make, and burn a fuel ships do not have. Each rewording keeps the card's character and uses only a rule that exists. The Compound Boiler, the Salamander Grate and the Spinnaker wait on P-66 and a ship fuel.

**The data.** `data/vehicles.json` three `quirk` lines. The "African shore" is the board's own `regions`, read and never listed.

### P-81 · Hard Frost on the water (R-145) — amends Law 8.4.9.1 and the Hard Frost card · proposed

**The rule.** Law 8.4.9.1 reads: *While a Hard Frost card is in play, marsh, river, lake and shallow water are frozen everywhere; on a tundra or mountain hex, and any water beside one, at any time.* It adds: *a ship or barge on a hex that freezes is held there until it thaws.* The card prints the freeze.

**Why.** R-145: the card says nothing of ice, the clause's second half has no reading, and a ship caught in a frost has no rule at all.

**The data.** `data/events.json hard-frost.effects` gains `{ "type": "movement", "op": "freeze", "terrain": ["marsh", "river", "lake", "shallow-water"] }`. `docs/js/tableevents.js` plays it.

### P-82 · What a character can see (R-147) — amends Law 13.3.2 and Stormcall · adopted

**Adopted.** This proposal is now the rule, in *Mana, talismans, spells and potions* (Spells), and `arcana.json casting.sight` carries the sentence; R-147 is marked Corrected. Stormcall's card is left as printed: the chapter's sentence is where "you can see" is defined, and the card keeps its window. The proposal is kept below as it was made.

**The rule.** A character can see anything on the hex they stand on, on any hex of a road they stand on, on any road out of the place they stand in, and anything within one hex at sea. Stormcall's card says "one party, vehicle or cargo you can see (Law 13.3)".

**Why.** R-147: the spell's reach rests on a word nobody has defined. These are the twin's reading, which needs no new counting: a road and a place are already on every board.

**The data.** `arcana.json casting.sight`, one sentence; `docs/js/arcana.js` `sees` already plays it.

### P-83 · A potion or a spell for the morning is taken the night before (R-148) — amends Law 13.6.1 · adopted

**Adopted.** This proposal is now the rule, in *Mana, talismans, spells and potions* (Spells), and R-148 is marked Corrected. The proposal is kept below as it was made.

**The rule.** A potion or spell that works on the Labour Roll or against an event card is drunk or cast in the Actions phase, and works at the next round's Events and Labour Roll. Where its card says "this round", read "the next round".

**Why.** R-148: the round gives no moment before the card and the dice for a player to act, so as printed these potions and Deep Draught's ward can never be used.

**The data.** None. The chapter sentence is all; the twin already plays it.

### P-84 · Mana a player can plan for (R-150) — amends Law 13.1.1.1 · adopted

**Adopted, in another form.** The designer chose two different ways from the two below: **every hero gains {{arcana.mana.dawn.n}} mana of their own element at dawn** (`arcana.json mana.dawn`, and `characters.json manaElement`, printed on the card), and **every market sells arcane herbs** from the start (`rules.json market.alwaysSeated`), which a new potion, the **Wellspring Draught**, turns into {{items.items[id=potion-wellspring].play.n}} mana of the drinker's own element (`items.json potion-wellspring`). Both are in *Mana, talismans, spells and potions* and *Setting up*, and R-150 is marked Corrected. A starting M full and the attuned crystal below were not adopted; R-155 is what the adopted form did in forty games. Since P-115 (19 Dec 2026) mana is one kind: the dawn's mana and the Draught's are plain mana, and the hero's element makes a spell of it cheaper. The proposal is kept below as it was made.

**The rule.** Two more ways to come by mana. A character with an M of their own (an elf, and the few characters who print one) starts the game with it full, in the element printed beside it on their card. And an alchemist specialist may break a mana crystal (Attune, 1 hour, at an alchemist) for 1 mana of an element the alchemist chooses, given to a character in that town who can hold it.

**Why.** R-150: in twelve games a hero cast one spell. Monsters stay the big source, and the die still decides how much; a crystal is a trade good a town can plan around, which is what the rest of this game is made of.

**The data.** `characters.json manaElement` on each character with a `manaCapacity`; a recipe `attune` in `recipes.json` with `"gives": { "mana": 1 }`; `docs/js/arcana.js` plays both.

### P-85 · Who brews, and for how long (R-151, R-152) — amends Law 13.6.1 · adopted

**Adopted.** This proposal is now the rule, in *Mana, talismans, spells and potions* (Potions): Brew Potion needs no specialist, and a town with an alchemist specialist brews with them, for the extra round (`arcana.json brewing.specialist`). R-151 and R-152 are marked Corrected. The proposal is kept below as it was made.

**The rule.** A potion is brewed at an alchemist with an alembic, for the hours the potion prints, and 1 water and its ingredients. A potion whose card names a specialist needs one. A potion brewed by an alchemist specialist lasts one round longer than its card says.

**Why.** R-151 and R-152: as printed every brewed potion needs the specialist, so the extra round is everybody's, and the job's hours disagree with every potion's.

**The data.** `recipes.json brew-potion` loses `specialist`; Ley Tincture and Dragonsbane keep the one they name. The chapter's hours token becomes the potion's own.

### P-86 · The dawn's mana is kept (R-155) — amends Law 3 (*Setting up*, heroes) and Law 13.1.1.2 · adopted

**Adopted.** This proposal is now the rule, in *Setting up* (Take a character) and *Mana, talismans, spells and potions* (Held): every hero is dealt a bone charm unless their card already names one or holds as much mana (`rules.json heroes.startTalisman`, dealt by `docs/js/hero.js`). The designer chose it from the four ways offered. R-155 is marked Corrected. The proposal is kept below as it was made.

**The rule.** Every hero starts the game with a Bone Charm in a kit slot, as well as what their card names, unless their card already holds {{items.items[id=talisman-bone-charm].manaCapacity}} mana or more. A hero who sells, loses or swaps it plays on without it.

**Why.** R-155: of the mana the dawn gave in forty games, six parts in seven blew away, because a hero with no talisman keeps nothing overnight and every spell but Kindle costs {{arcana.spells[id=mend-stone].cost}} or more. A charm that holds {{items.items[id=talisman-bone-charm].manaCapacity}} lets every hero save two dawns for a spell of the cheaper kind, and still leaves the dearer ones to a monster, a crystal or a Wellspring Draught. It keeps the body rule as it is - a human holds nothing in the flesh - and costs a kit slot, which is a choice a player makes.

**Other ways the designer may prefer.** Every hero's body holds {{arcana.mana.dawn.n}} mana more than their people's (`characters.json manaCapacity`), which keeps the slot but changes what a human is; or one spell of each element at a cost of 1, which is new cards.

**The data.** `rules.json heroes.startTalisman: "talisman-bone-charm"`; `docs/js/hero.js` deals it with the card.


### P-87 · A monster stays (R-157) — amends Law 12.2.6 · adopted

**Adopted.** This proposal is now the rule, in *The battle roll* (Law 12.2.6): a monster stays until it is slain, enslaved or befriended, or the party leaves it, unless its card says otherwise, and whoever runs it only rolls its dice. `docs/js/battle.js` already played it and no longer writes it down as a gap. R-157 is marked Corrected. The proposal is kept below as it was made.

**The rule.** A monster stays in a battle until it is slain, enslaved or befriended, or the party leaves it, unless its card says otherwise. The player running it rolls its dice and makes no other choice for it.

**Why.** R-157: the player to the left is a rival, and a choice in their hands is a lever on somebody else's hero. A beast that always stays is honest, needs no judgement from anyone, and is what the twin already plays. Running away stays the hero's choice, and a card that wants a monster to flee (the Great Squid's ink) says so.

**The data.** None. The chapter sentence is all; `docs/js/battle.js` already plays it.

### P-88 · A lair heals (R-158) — settles the Open note under Law 12.2.7 · adopted

**Adopted.** This proposal is now the rule, in *The battle roll* (Law 12.2.7, which was the Open note): a monster left standing goes back to its full H when its board is cleared. `docs/js/hero.js foeOfLair` and `voyage.js` meet a lair at its card's H, and `docs/js/battle.js` heals it when a battle ends. The designer chose it over a damage marker. R-158 is marked Corrected. The proposal is kept below as it was made.

**The rule.** A monster left standing goes back to its full H when its board is cleared. Nothing is written down; a lair met again starts again at its S plus its H, and at its H.

**Why.** R-158: the two clauses disagree, and only one of them can be kept without writing a number down. Nothing on any board here remembers anything, and a party that runs from a wounded beast and comes back for it the next day is doing something the rules should not reward with a cheap kill.

**Other ways the designer may prefer.** Keep the Open note's reading, and print a damage marker that stays on the lair; that is a new token.

**The data.** None. `docs/js/hero.js foeOfLair` and `voyage.js` stop reading the lair's health.

### P-89 · An enslaving pulls the blow (R-159) — amends Law 12.1.3 · proposed

**The rule.** If you said you would enslave it and win by {{monsters.encounterOptions.thrall.beatBy}} or more, it is enslaved, whatever the difference, and loses no health.

**Why.** R-159: as printed, a declared enslaving that rolls too well kills the monster, so the better the fighter the harder it is to enslave anything. Saying so before you roll is already the price; the dice decide whether you beat it, not whether you beat it too much.

**The data.** None. `docs/js/battle.js exchange` drops its health check.

### P-90 · What a won monster eats, and how it comes home (R-160) — amends Law 12.1.3 · proposed

**The rule.** An enslaved or befriended monster that is to go to one of your towns walks there with the party that won it, at its own P. A thrall's unrest is held while it lives there: the town's unrest does not clear below {{monsters.encounterOptions.thrall.unrest}} for each one. A befriended monster eats {{monsters.encounterOptions.thrall.foodPerRound}} food a round, from the town of the hero who befriended it, wherever it is; it leaves the first round that town cannot feed it. To domesticate one, bring it home and keep it at a pasture in your town for two rounds in a row.

**Why.** R-160: each of these is a gap a table will fill differently. These are the least new numbers: a friend eats what a thrall eats, a thrall's unrest means what "while it lives there" says, and taming happens where the pastures are.

**The data.** `monsters.json encounterOptions.friend.foodPerRound`; `docs/js/battle.js` and `docs/js/engine.js` (a friend's food in `foodNeed`).

### P-91 · An offer is instead of a blow (R-161) — amends Law 12.1.3 · proposed

**The rule.** Befriending is your round's exchange: lay down the gift and roll instead of fighting. The gift is gone whether or not it works. One offer a round.

**Why.** R-161: as the twin reads it a player can offer and swing in the same round, which makes an offer free. Making it the round's action gives it a price, and a failed offer is a round in which nobody was hurt.

**The data.** None. `docs/js/battle.js befriend` marks the round's exchange as spent.

### P-92 · A monster's card rules as data (R-162) — no change to any rule · adopted

**Adopted.** Every special, enslaved and befriended rule on a monster card now has its data beside its prose: `specialDoes`, `enslavedDoes` and `befriendedDoes` in `monsters.json`, each of a kind listed in `encounterOptions.cardRules`, and `validate-data` fails a card whose words have no data or whose data has no words. The same was done for the Odyssey's chapter cards: each card's *play* has its steps beside it (`campaigns.json`, `does`). `docs/js/battle.js` plays the Great Squid's ink, the Laestrygonians' range and the Barrow Troll's d8; `docs/js/campaign.js` plays the Odyssey's monsters. The rest is written down where it falls (R-166). The designer chose it first, ahead of step 9. R-162 is marked Corrected. The proposal is kept below as it was made.


**The rule.** None changes. Each special, enslaved and befriended rule on a monster card is written as data beside its prose, the way its gift now is: an escape roll (`flees: { die, atLeast, after: "loss" }`), a worker die and the sites it works (`thrall: { die, at }`), a range that strips gear, a no-fight, and so on.

**Why.** R-162: a rule the twin cannot read is a rule the online game cannot play. The base game has three such cards; the Odyssey (ADVENTURE.md step 9) is mostly made of them.

**The data.** `monsters.json`, one field per rule, checked by `validate-data` the way `giftTakes` is.

### P-93 · A passenger takes the wound (R-163) — amends Law 14.5.2A · proposed

**The rule.** A fight at sea aboard a merchantman is fought by the passengers. A wound is theirs, and a merchantman is never wrecked by a fight.

**Why.** R-163: she has no card and so no hull track. This is what the twin plays, and it keeps passage the cheap and dangerous way to cross the sea, where owning a ship is the dear and safer one.

**The data.** None.

### P-94 · A unique monster is not met on the road (R-164) — amends Law 11.2.5 · adopted

**Adopted.** This proposal is now the rule, in *The results* (Law 11.2.5, Monster): a unique monster card is set aside from the deck a discovery roll draws from. `docs/js/hero.js outcome` and `voyage.js` leave the unique cards out of the draw. The designer chose it over letting a low-level hero run from anything. R-164 is marked Corrected. The proposal is kept below as it was made.

**The rule.** A monster card marked unique is not in the deck a discovery roll draws from. It is met only where a quest, a campaign card or an event card names it.

**Why.** R-164: Vhalrik took a starting hero out of game 18 on an ordinary roll in the hills, in a fight she could neither run from nor win. A unique monster is a story's last chapter and should be found on purpose.

**Other ways the designer may prefer.** Keep uniques in the deck but let a hero of level below 2 run from anything; that changes the flee rule instead.

**The data.** None: `unique` is already on the cards. `docs/js/hero.js outcome` and `voyage.js` leave them out of the draw.

### P-95 · The Odyssey sails in the legs its cards print (R-176, R-177, R-178) — amends Law 15.2.3.1; changes the Odyssey's cards · adopted

**Adopted.** This proposal is now the rule, in *Playing one* (Law 15.2.3.1): on a campaign board the card before says how many legs the next takes, and no leg rolls for discovery unless a card says so. Every Odyssey card that sails on now prints its legs in its words and its `does` (`campaigns.json`): one leg a crossing, two from Ismarus to Cape Malea as the proposal printed it; Circe's card turns the Land of the Dead at once, because that card makes its own crossing. `docs/js/campaign.js sail` plays them, and `tools/check-odyssey.mjs` checks every crossing is counted and none rolls. The owner chose it, with the legs the proposal prints. R-176 and R-178 are marked Corrected. R-177 is not: the cards' own costs still come to about twice 24 rounds, and that is P-104. The proposal is kept below as it was made.


**The rule.** On a campaign board, the party moves from card to card in the legs the card prints, not at its pace across the hexes: "Sail for Cape Malea: 2 legs." A campaign leg rolls no discovery unless its card says it does. The board shows where the story is; it does not measure the journey. Law 15.2.3.1 gains one sentence: "On a campaign board, the card before says how many legs the next takes, and no leg rolls for discovery unless a card says so."

**Why.** R-177: as printed, the Odyssey cannot be won. The fleet's own pace takes about 73 rounds to row Act I and the game has 24. Five cards already print their legs (Aeolus, the Land of the Dead, the raft, the Phaeacians, the peace), and they are the ones that play well. Printing the rest the same way lets the designer hit the length note's "about fourteen" rounds for Act I by choosing the numbers, and keeps the board's 32 by 24 hexes as a picture of the voyage. It also answers R-176 (how the party gets there) and R-178 (a leg rolling on a board with no discovery table).

**Other ways the designer may prefer.** Give the campaign its own length: the Odyssey at 96 rounds, which the twin finishes in 85 to 99. That keeps the sailing and quadruples the game. Or keep the hexes and let the fleet sail every hex as 1 at sea, with a pace of 12: about half as long, and still too long.

**The data.** Each `does` step that sails to the next card gets `legs`; `docs/js/campaign.js sail` already plays a step with `legs`. The twin's length check in `tools/check-odyssey.mjs` would then expect a win inside the printed rounds.

### P-96 · A campaign sets up no towns (R-167) — amends Law 15.2.2.4 · proposed

**The rule.** "Everything else is set up as in free play — but no towns are founded, and the event deck is drawn only when a campaign card says so." A player's board holds their figure; the market stands at each place a card names.

**Why.** R-167: a town nobody visits is a town that starves, and the Odyssey is a story about being away from home. The twin already holds every town still for the whole campaign; this says so.

**Other ways the designer may prefer.** Keep one town, Ithaca, run by the household in Act II: it has its herds on the ledger already. That is a bigger change, and the cards would need to say what it does.

**The data.** None. `docs/js/table.js` would stop founding the towns rather than holding them still.

### P-97 · The party eats where a card says (R-168) — amends Law 8.6.1 for a campaign · proposed

**The rule.** In a campaign the party's hunger and thirst are not tracked. It eats only where a card says it does, from the hold.

**Why.** R-168: Homer's crew eat every day and the poem never counts it, except on Thrinacia, where counting it is the whole chapter. Tracking hunger as printed would starve the party a dozen times before the cattle, and the card that is about food would mean nothing.

**Other ways the designer may prefer.** Keep hunger, and put provisions in the hold at setup and at every host's table. That makes the Cattle of the Sun a real choice, and adds a step to every card.

**The data.** None. `docs/js/campaign.js heroNight` already plays it.

### P-98 · The Odyssey's cards say what the story chose (R-172) — changes three cards; no change to any rule · proposed

**The rule.** None changes. Law 15.2.3.3 stands, and three cards are rewritten to keep it:
- *Scylla and Charybdis*: "Row under Scylla: she takes six men — FLEET P −1 — with no roll offered, and the ship passes." Charybdis comes on the next card, where the poem meets her.
- *The Telemachy*: "Telemachus and Athena sail home by night, past Antinous's ambush." No day leg.
- *The Bow and the Axes*: "Telemachus tries the bow three times and on the fourth stops himself at a sign from his father." No roll.

**Why.** R-172: each of the three offers a choice the poem did not make, and none says what the other branch costs. A card that tells what was chosen costs nothing at the table.

**Other ways the designer may prefer.** Amend Law 15.2.3.3 to allow a fork whose other branch costs more and comes back to the story. Charybdis's side already works that way; the ambush would still need its price printed.

**The data.** The three cards' `play` and `does` lose their `choose` and `roll` steps.

### P-99 · Who plays whom (R-174, R-175) — changes the Odyssey's cast · proposed

**The rule.** None changes in Book I. The Odyssey's cast says:
- A man of the crew is H 8, S 3, P 4, printed on a card of his own in the cast, so a player who runs out of named companions has a card to play.
- A companion at 0 health is put away. He does not fall to a settlement, and his fall does not replay the chapter; only Odysseus's does.
- Act II's cards are dealt to the players who hold no figure, in seat order. Any the players cannot take are run by the one voice, as Act I's companions are.

**Why.** R-174 and R-175: each of these is what the twin plays already, and each is a question every table of one, two or five players will ask.

**The data.** `campaigns.json cast.crew` (the man of the crew's numbers); `docs/js/campaign.js` reads it instead of the companion he replaces.

### P-100 · A party fights one board (R-184) — amends Law 12.2.1 · proposed

**The rule.** When a card has a party fight one board, each figure in the party makes one exchange against it each round, in seat order unless the card says "in turn". A foe with no health prints how many exchanges it fights, or that the party must win one. A roll a card asks for in the middle of a battle (Melanthius) is that figure's exchange for the round. A figure that loses an exchange loses health as Law 12.2.1.3 says, and nothing more unless the card says so.

**Why.** R-184: Book I has heroes meet monsters one at a time, and the Odyssey's landing at Ismarus and the slaughter in the hall are fights of the whole party. The twin plays this already; written down, the hall becomes the fight of four figures it is in the poem.

**The data.** Each foe with no health gets `exchanges` or `mustWin` on its card's `does` step (the Cicones, the suitors' hall, Irus).

### P-101 · A chapter replayed twice is passed (R-183, R-186) — amends Law 15.2.3.4 · adopted

**Adopted.** This proposal is now the rule, in *Playing one* (Law 15.2.3.4), in the words below. `docs/js/campaign.js falls` replays a chapter once and passes it the second time, with Odysseus at 1 health and the foe gone from the board; Charybdis's own replay keeps the ship and crew as they stood. The owner chose it. R-183 and R-186 are marked Corrected. The proposal is kept below as it was made.


**The rule.** "A chapter that goes wrong is replayed from its first line, keeping the figures the party has lost; the hero stands again at half health, and the foes stand again whole. A chapter that goes wrong a second time is passed at the price it has cost: the hero stands at 1 health and the story goes on." Where a card's own replay (Charybdis) would leave nothing to replay with, it is replayed with the ship and crew as they stood when it began.

**Why.** R-186: as printed, the slaughter can be lost for ever, each try harder than the last, and "the story has one ending" never comes. R-183: "keeping whatever the party has already lost" read strictly leaves Charybdis's replay with no ship. Passing the chapter at a price keeps the rule's promise that the dice decide the price, never the outcome.

**The data.** None. `docs/js/campaign.js falls` counts the replays already.

### P-102 · A won monster's work at home (R-166) — amends Law 12.1.3 · proposed

**The rule.** A thrall whose card names sites works only at those sites: its die is rolled for a job at one of them, and is idle otherwise. A friend's card rule is played where the friend stands; a friend that works in a town (the Forge-Wight) walks there first, as P-90 has it.

**Why.** R-166: the cards say where these monsters work, and the twin can now read it (P-92). The town's dice need to know which job a thrall's die belongs to.

**The data.** None in the cards; `docs/js/engine.js` rolls a thrall's die per site.

### P-103 · The Odyssey's cards, said exactly (R-165, R-169, R-170, R-171, R-173, R-179, R-180, R-181, R-182, R-185) — changes the Odyssey's cards and board; no change to any rule · proposed

**The rule.** None changes. These are the card and board fixes, each the reading the twin already plays:
- *The Laestrygonians* (R-165): "the first exchange is thrown stones: the hero's gear counts for nothing; the Laestrygonian's armour is its hide and counts". And (R-169): "every companion is aboard Odysseus's ship".
- *The Telemachy* (R-170): Penelope's loom "undoes one suitor's claim a round" or comes off the card; a herd eaten to nothing stays at nothing.
- *Aeolus*, *Circe*, *Calypso* (R-171): each rest says "all health back" or "no health back", not strength, which a night's sleep already gives.
- *The Cave of the Cyclops* (R-173, R-181, R-179): "he eats Antiphus and Polites"; "1 wine puts him to sleep"; "blind him with 2 blue dice, 8 or more; a miss is tried again the next round".
- *The Storm off Malea* (R-179): "the green die read on its strip (−2, 0 or +2), plus 4".
- *Circe of Aeaea* (R-180): "Perimedes and Elpenor are turned to pigs; Eurylochus waits by the ship".
- *The Sirens* (R-182): "Circe gives the wax", in place of 1 honey.
- *The Wine-Dark Sea* (R-185): move Thrinacia's mark to its shore, or say the ship lands at its nearest shore.

**Why.** Each one is a question a table has to stop and settle, and each answer here is the poem's.

**The data.** The cards' `play` and `does` in `campaigns.json`; Thrinacia's region in `commission.earth.regions` of `data/maps/earth-wine-dark-sea.json`, where the board is now drawn on the real sea.


### P-104 · The Odyssey's length (R-177) — changes the Odyssey's length, or its cards; no change to any rule · proposed

**The rule.** None changes. One of these, or both:

- **A. The Odyssey is played over 60 rounds.** The campaign's own `length` already says how many rounds it is meant to take; make it 60, and Law 15.2.4.1's "within the game's rounds" reads the campaign's. The twin brings it home in rounds 39 to 55 across 200 games, so 60 leaves room for a bad night at Charybdis without making the end a formality.
- **B. The cards cost fewer rounds.** Every card's fixed price is shortened as far as the poem allows: no round lost at the Lotus Shore beyond the roll, Aeolus sends the fleet on at once, Circe hosts one round not two, the cattle are killed after one round of storm, the raft sails 2 legs not 5 and Odysseus swims 1 round not 3, and Odysseus walks from the Phaeacians' ship to the steading and from the steading to the hall in the same round. Measured, this brings the story to about 33 rounds: still not 24.

**Why.** R-177. P-95 took the hexes out of the voyage and halved its length, from about 90 rounds to about 45, but the cards' own costs - rests, waits, rolls, the raft and the swims - are about 41 rounds before a leg is sailed. Only a longer game (A) brings it inside the printed rounds without rewriting chapters; B alone does not, and it shortens the poem's beats that the length note keeps on purpose.

**Other ways the designer may prefer.** Both: B for a brisker story and A at about 40 rounds. Or keep 24 and rewrite the Odyssey's chapters so each costs one round, which is a new campaign rather than an edit.

**The data.** A: `campaigns.json` `length.rounds` and a reading of it in `docs/js/campaign.js` where the game's own `gameLengthRounds` is read now, and the length note rewritten. B: the `rounds` and `legs` on the named steps and the words of those cards. `tools/check-odyssey.mjs` then checks a win inside the campaign's rounds.
### P-105 · Dig and discover (design note 21) — new section after Law 9.5A on adoption · proposed

**The rule.** Every place has {{digs.spotsPerPlace}} **dig spots**. In the Actions phase a player may **Dig** one of the spots at their own place: they take its next layer down, never a lower one first, and turn up what that layer holds there. The layers, from the top, are topsoil, a medieval layer, a Greek and Roman layer, a Bronze Age layer and a Stone Age layer; under them is bedrock, which cannot be dug. A player digs at most {{digs.digsPerDay}} layers a day, and a dig costs no hours. What each layer holds at each spot is fixed by the game's seed, so a dig rolls no die. A **find** is handed in to the antiquary at the player's own town hall, as one move for everything carried: it pays the coin printed on it and gains the standing printed on it, and a town that is its own scores each standing as {{digs.pointsPerStanding}} points of renown.

**Why.** The designer's idea, *archeology, dig and discover*. It teaches the law of superposition (the deeper, the older) and why where a thing was found matters; it gives the 3D world something to find on foot; and a dig that moves no dice cannot change anyone else's night.

**The data.** `data/digs.json` (proposed): spots, digs a day, points a standing, the layers with their finds and weights, the finds with coin, standing and a note, and the lesson. Played by `docs/js/digs.js` as the Table moves `dig` and `hand-in`; checked by `tools/check-digs.mjs`; on the 3D page as the Dig sheet (key X).

### P-106 · Tunnels, boring machines and trains (design note 21) — amends Law 11 (roads and rail) on adoption · proposed

**The rule.** A **tunnel** is a site laid on a hill or mountain hex that a road or rail crosses. Hours are put into it from either end, and it opens when the hours from both ends together reach its cost; a tunnel worked from both ends in the same round counts each end's hours. A **boring machine** is a late building (needs iron and a workshop) that puts a fixed number of hours into one tunnel each night. A **train** is a way of carrying on rail only, the largest load and the fewest days, burning coal for each leg. A *Mouth of an old tunnel* find (P-105) puts a printed number of hours into a tunnel at that place for nothing.

**Why.** The designer's idea, *tunnels and boring machines, trains*. Rail is already built (the Railroad, the rail depot, rail in the Network score); what it lacks is ground in the way and a reason to beat a road. Eupalinos's tunnel on Samos (about 530 BC) and Brunel's tunnelling shield (1818) are the lesson.

**The data.** A `tunnel` recipe with `bothEnds: true` in `data/recipes.json`, a `boring-machine` building, and a `train` mode in `data/transport.json` with `requires: "rail"` and a fuel cost.

### P-107 · Treasure maps and discovery missions (design note 21) — new section after P-105 on adoption · proposed

**The rule.** A *Piece of a map* is a find (P-105). Three pieces make a whole map, which names one hex fixed by the seed; a trader of yours who stands there may dig it once for a hoard of printed coin and standing. A **discovery mission** is a card dealt at dawn to a player who asks for one: it names something to find (a Bronze Age layer, three coins from three eras, a place never reached, bedrock) and a reward, paid when it is done; the next is dealt then.

**Why.** The designer's idea, *treasure hunts and other discovery missions*. It gives walking about the board a goal, and each mission is a lesson in disguise.

**The data.** A `maps` block in `data/digs.json` (pieces, hoard) and a new `data/missions.json` deck, each card with `does` and `reward`, checked as the goals deck is.

### P-108 · Savings that grow (design note 21) — amends Law 9.6A (the bank) · proposed

**The rule.** At a bank a player may buy a **savings bond** for 20 coin. It steps up its own printed ladder every Market phase, as a debt chit does, at 3% a round: 20, 21, 21, 22, 23, 23, 24, 25, 25, 26, 27, 28, 29, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 41. It is cashed at the bank for the figure it stands on, and it is safe from every card that takes coin.

**Why.** The designer's idea, *compound interest is good, debt is bad, banks*. The bank already prints the debt ladder at 5% a round (20 to 65 over the game); a deposit earns nothing. Savings growing slower than debt is how it is in life, and the two printed ladders side by side are the lesson, with the rule of 72 to read either.

**The data.** A `savings` block beside `loan` in `rules.json`'s `bank`: `bond`, `ratePerRound` and `ladder`, which `tools/validate-data.mjs` recomputes from the rate as it does the debt ladder.

### P-109 · Start as a resident of a town the game runs (design note 21) — amends Law 9.5A.1.1A (the free town) on adoption · proposed

**The rule.** A player may begin as a **resident**. Their town is founded already at the size of a {{residency.established}} (the free town's buildings for that rank) and belongs to the game: its **council** plays it with the computer players' strategy. The resident keeps a purse of their own ({{residency.purse}} coin to begin with) and may dig and hand in finds (P-105), hunt, play their hero and pass; finds they hand in pay into their purse. When their standing reaches {{residency.mayor.standing}} they may **stand for mayor**: the town is theirs from then on, their purse goes into its chest, and every rule applies.

- **P-109.1** The council's moves are made at the player's seat and kept with theirs, so a game replays exactly.
- **P-109.2** A mayor may later be crowned: a royal level with powers of its own, to be written when the designer wants it.

**Why.** The designer's idea: *start in an established town that does not belong to you, a bot town owned by the game itself; remove the burden of town management; easier to start; later a mayor or royal level up.*

**Open question.** The free town's buildings are given, not built, so as the rules stand they score nothing, and the council does not rebuild them. In one measured game the council's town ended with 9 buildings and 1,000 points; the same seed from the ordinary start ended with 7 buildings and 5,000 points. Either a resident's game is scored apart, or a mayor's inherited buildings score from the day the mayor takes office.

**The data.** `data/residency.json` (proposed). Played by `docs/js/residency.js` and the page's council; checked by `tools/check-digs.mjs`; on the 3D page as *Start as a resident* on the start sheet, or `&resident=1`.

### P-110 · A notice on the town hall, errands from home, and the story quest — amends Law 15.1 (Quests) · adopted

**The rule.** A quest reaches you in a third way, a **notice**: {{rules.quests.notice}} {{rules.quests.lapse}} A **story quest** is a campaign dealt as one quest card and played beside your town. {{rules.quests.story.rule}}

- **P-110.1** Six errands join the deck (QST-09 to QST-14): grain, lumber and meat delivered to the nearest settlement that is not yours, road laid on a road out of your town, a monster slain on one, and a cave entered.
- **P-110.2** One story quest joins it (QST-15, *The Long Way Home*): Homer's Odyssey, a deed for every chapter finished and {{quests.quests[id=the-long-way-home].reward.vp}} victory points for bringing it home.
- **P-110.3** Computer players, which only the online game has, draw from a deck of their own, so none ever takes a card a person could have had; and never a story quest.

**Why.** The designer's ask, after a player met no quest in free play: *can we incorporate the big quests such as the Odyssey into one game ... let's not have computer players take away the quests from the human players.* R-187.

**Open question.** The Odyssey's chapters cost more rounds than a free-play game has (R-177, P-104): played beside a town, the twin finishes about half of it in 24 rounds. That is why a story quest pays by the chapter.

**The data.** `rules.json quests`, `quests.json goal` on every card and the seven new cards. Played by `docs/js/quests.js`, checked by `tools/check-quests.mjs`, on the 3D page as the *Quests* button (N) and the start sheet's *Free play, with Homer's Odyssey as your first quest*.

### P-111 · Food from the land, and the table it makes (R-188, R-189) — amends Book I, *People, food and unrest* (Feeding) and *The economy* (Forage) · adopted

**Adopted** as built (P-111.1), 2026-12-14. Book I, *People, food and unrest* and *The round*, now print it.

**The rule.** Anyone may feed the town from the land. Forage, Hunt Game, Net Fish and Angle need no building; a resident may forage by hand like anyone else. The forage table plays its own modifiers: a forest or a marsh by the town adds 1 and tundra or desert takes 2 off. In the Feeding phase the town eats one of each kind of food it holds before it eats more of any one, so a mixed larder earns the variety bonus. A **feast** is called during the day, while the larder holds {{rules.population.starvation.feastFoodPerWorker}} food a mouth; it is eaten that night and clears {{rules.population.starvation.clearedByFeast}} unrest instead of {{rules.population.starvation.clearedByFullFeeding}}.

- **P-111.1 (recommended, built)** As above: the workers feed the town through the ordinary jobs, a resident may forage by hand, and when the larder is short the hours nobody gave a job go foraging and hunting first (P-112).
- **P-111.2** P-111.1, and a hero may forage at a bramble mark from their own hours, so the walk in the woods feeds the town without spending the workers' day.
- **P-111.3** P-111.1, and a **gatherer's hut**, a small building that sends one worker out every day for a steady meal or two, for a town that wants food from the land without asking each morning.

**Why.** The designer: *we should definitely make sure players can hunt and gather to feed their people or send workers to do such*, and *I thought we already had some rule about multiple food types and/or feasts*. The rules were there (R-188); the online game had walled them off, and a resident could not forage at all (R-189).

**Open question.** Whether one of each kind first is the right way for a table to eat. It is what a cook does, and it is the only way the bonus is ever earned, but a player short of a dear food may want to keep it back. The online game could ask; a table simply chooses.

**The data.** Nothing new in the rules: `rules.json population` already holds the feast and the variety bonus, and `recipes.json rollTables.forage` the modifiers. Played on tables set with the household rules (`household`, every new online game) by `docs/js/engine.js` (`feed`, `feastTonight`) and `docs/js/table.js` (the `feast` and `forage` moves); checked by `tools/check-household.mjs`.

### P-112 · The morning assembly, and idle hands (R-90) — amends Book I, *The round* (Actions) and *People, food and unrest* (Unrest) · adopted

**Adopted** as built (P-112.1), 2026-12-14. Book I, *The round*, now prints the morning assembly and idle hands.

**The rule.** At the start of the Actions phase the town's workers gather in one place and the player sets every one of them at once: a list of jobs, each run as many times as the player says or as the hours last. *Same as yesterday* repeats the last list. Hours nobody gave a job do not simply vanish at nightfall. The town's unrest decides what they do: at {{clock.assembly.shares[0].upTo}} unrest or less every idle hour finds its own work; at {{clock.assembly.shares[1].upTo}} only half of them bother; at the riot line, {{rules.population.starvation.unrestToRiot}}, nobody does, and the hours are lost. Idle hands feed the town first, by foraging, hunting and fishing, while the larder holds less than the next Feeding wants; otherwise they do the chores, pulling weeds and gathering deadwood.

- **P-112.1 (recommended, built)** As above.
- **P-112.2** The assembly only: hours nobody gave a job are lost, whatever the unrest. Simplest, and harsh on a player who forgets.
- **P-112.3** The assembly, and every idle hour always finds work, whatever the unrest. Gentlest, but it takes away the one thing that makes a calm town worth more than a rioting one in a player's absence.

**Why.** The designer: *please make some kind of worker assembly mechanism such that a player need not search for their workers to assign tasks at the start of a day. If no task is assigned then the workers should progressively find their own work, or wander off doing nothing depending on the level of unrest in the town.* A board player sets their workers on the board in one go already; the online player had to find each building in the 3D world first.

**Open question.** Whether the board game wants idle hands at all, or only the online game. At the table it is one more sum at nightfall; online it costs nothing.

**The data.** `clock.json assembly`: the unrest bands and their shares, and the food and chore lists in the order they are tried. Played by `docs/js/clock.js` (`assemble`, `idleHands`) on tables set with the household rules; checked by `tools/check-household.mjs`; on the 3D page as the *Assembly* button, which opens by itself each morning.

### P-113 · The squeezed road (R-190) — amends Law 8.4, *Legs*, and Law 4.5.5.1, standing orders · adopted

**Adopted** as built, 2026-12-18: P-113.1a, 2a, 3a, 5a and 7a, and 4a in part. The designer: *build P-113 with all the recommended choices.* Book I, *Legs* and *Away from the table*, now print what changed. Two pieces are chosen and not built yet: in a shared game (P-113.6a) the Walk button says it is not there yet, and the discovery roll at the end of a leg (P-113.4a) is made and printed in the morning paper but not yet stood on the road ahead as a figure.

**Answers to the open questions** (the designer, 18 Dec 2026). Orders from the road: *not without a magic spell*, drafted as P-114. A game with no heroes: there is nobody to walk, so it keeps the ride-along only. Riding home: *you can ride home with your trader*, built.


**The rule, as recommended.** On the 3D page your hero may set out on foot down any road from the town they stand in. The road is the real road between the two places, shortened so that each hex of it is one hex of the 3D world, {{components.world.hexRadius}} m from its middle to a corner: a road of six hexes is a walk of a few minutes. Walking it is your hero's day leg (Law 8.4.1). Each hex you walk into takes its cost off the P track, the cost for your way of travelling on that hex's ground (Law 8.4.3), so a hero on foot with no card walks {{travel.modes.list[id=on-foot].pace}} hexes of meadow or road in a day and fewer in a wood or over a rise. When the track reaches 0, or the sand runs out, or you choose to stop, the leg is over: you roll for discovery where you stand (Law 11.1.1), the night falls, and you camp there (Law 8.6). Next morning you walk on from where you camped. While you are on the road your town plays its standing orders (Law 4.5.5.1), as it does when you ride along with your trader. Reaching the far town ends the journey there, and you may look round, trade at its market and walk home the same way.

Nothing in that is a new cost. A leg, its pace, its hexes and its night are the rules the board already plays; the page only lets you walk them yourself instead of moving a figure. The choices below are where it could go another way, with the one recommended first.

**1. How short the road gets.**

- **P-113.1a (recommended)** One map hex is one 3D hex, whatever the map's own scale. It is the size the ride-along already draws, so the two are one road seen two ways, and every road is as many hexes long as the Law counts. A long road is a long walk, but never longer than its days.
- **P-113.1b** Every road the same length on screen, say a few minutes, whatever it counts on the map. Quick, but the walk stops telling you how far the place is.
- **P-113.1c** Real distance. A day's walk of real kilometres, which nobody would sit through on a phone.

**2. What the clock does while you walk.**

- **P-113.2a (recommended)** The pace is the clock. Each hex costs pace as Law 8.4.3 says, and the day ends when the pace is spent or the sand runs out, whichever comes first. Your town's hours are not touched: the town plays its standing orders, so walking is a kind of going away.
- **P-113.2b** Each hex walked costs some of the town's hours too. It makes the walk dearer than sending a trader, and it is a new cost the board game would have to print.
- **P-113.2c** The hourglass alone: walk as far as you like until the sand runs out. Simple, but a fast thumb would beat a slow one, and the board game could not play it.

**3. Who walks.**

- **P-113.3a (recommended)** Your hero, alone or beside your trader's cart. Beside the cart you are one party and move on its slower pace (Law 8.4.2), so the cart and you arrive together; alone you go at your own.
- **P-113.3b** Your hero alone. The trader keeps its own road, and the ride-along stays the way to go with it.

**4. What is on the road.**

- **P-113.4a (recommended)** The discovery roll where each leg ends (Law 11.1.1), shown as what it finds standing on the road ahead: a traveller, a wolf, a trace. The country either side is the region map's ground, dressed as the ride-along dresses it, and nothing else is new.
- **P-113.4b** Things to find on every hex as you walk, beyond the discovery roll. More to do on the road, but every one of them is a new rule.

**5. Loading it on a phone.**

- **P-113.5a (recommended)** The road is loaded in pieces round you, a few hexes behind and a few ahead, the pieces the ride-along already draws. Where the real ground along a road has been sampled, its piece takes the place of the drawn sheet.
- **P-113.5b** The whole road loaded at once when you set out. Easier, but a long road would not fit in a phone's memory.

**6. Shared games.**

- **P-113.6a (recommended)** Allowed. A day's walk is that day's leg in the Actions phase, which every player plays at once. When you have camped you have passed, and the night turns when everybody has. The ride-along waits for the same thing and could come with it.
- **P-113.6b** Played alone only, like the ride-along today.

**7. Growing towards open land.**

- **P-113.7a (recommended)** Build the walk round the hex, not the road. A hex on the road costs the road's cost; a hex off it costs its ground's cost, exactly as Law 8.4.3 prices it. So stepping off the road later needs no new rule of cost, only the land either side loaded in pieces and a rule for where a hero who has left the road may camp.
- **P-113.7b** Build the road on its own, and work out open land when it comes.

**Why.** The designer, after the ride-along: *I definitely want to move on to the squeezed road as the next step. And I'm not ruling out going to full open world* (18 Dec 2026). A young tester wanted to walk to the next town and could not; the ride-along lets them watch the road, and this lets them walk it.

**Open questions.**

- Whether a hero on the road may still give the town orders for the day, or only the standing orders left before setting out.
- Whether a hero with no character card walks at all, or whether a game played without heroes keeps the ride-along only.
- Whether walking the road home, after arriving, takes the same days back, or whether a hero may ride home with their own trader instead.

**The data.** Nothing new for the rule itself: the paces and hex costs are `travel.json`, the road's hexes `places.json routes[].ground`, the discovery tables as now. The page would need a walk setting beside `world.rideAlong` in `components.json` (how many hexes to keep loaded either side) and would reuse `docs/js/journey.js`, which already knows a road's hexes in order and where on it anybody is.

### P-114 · Word home (R-191) — amends Book I, *Magic* (the spells) and *Away from the table* · adopted

**Adopted** as built, 2026-12-19: P-114.1, made to reach anywhere in the world, with the mana growing with the distance. The designer: *fast beak reaching home sounds great. Let's have it reach anywhere in the world, I suppose. Maybe distance could be proportional to the amount of mana required.* Book I, *Magic* (*How far Farspeak reaches*) and *Away from the table*, now print the rule.

**The distance rule, as built.** Count the Atlas hexes (about 1,400 km each) between your hero and who you speak to, or your own town, the shortest way round the world. Farspeak costs its own {{arcana.spells[id=farspeak].cost}} air within one Atlas hex, and {{arcana.spells[id=farspeak].play.distance.mana}} more for every {{arcana.spells[id=farspeak].play.distance.hexes}} Atlas hexes, or part of {{arcana.spells[id=farspeak].play.distance.hexes}}. Two places on one region board are one Atlas hex, so speaking across a region (the Vale to the Harbour) costs what it always did. From Greece: London 3, Cairo 3, Cape Town 6, Beijing or New York 5, Sydney 8; the far side of the world from a middle row 10, which a full Crystal Phylactery just pays, and 11 at the very most. It is counted on the Atlas, not on a road or a region board, so it does not care how a hero got where they are: riding with the trader, the squeezed road and a walk across open country all count the same, from wherever the hero stands.

**The open questions, as built.** A day played by hand this way is a day the player came to the table, so the town does not play its orders that day and the safety net counts it. A hero with no air still has no other way to send word; a paid messenger stays open.


**The rule, as recommended.** *Farspeak* reaches your own town as well as another character. Cast on the road, wherever your hero stands, it lets you play that day's moves for your town by hand, as if you were at home: set its workers, trade at its market, build, write or change its standing orders. Your hero stays where they are and walks or rides on as before. The spell lasts the day it is cast; the next day the town is back on its standing orders unless it is cast again. It costs what Farspeak costs now, {{arcana.spells[id=farspeak].cost}} mana.

The designer: *orders from the road, not without a magic spell (that we need to write into rules)* (18 Dec 2026). Without the spell a hero away from home can only leave standing orders before setting out (P-113.2a). Nothing here is a rule until it is adopted.

- **P-114.1 (recommended)** Farspeak, as above. It is already the air spell that speaks across any distance, so the board gains no new card, and a caster who knows it can already bargain with another player from the road. Reaching home is the same act pointed the other way.
- **P-114.2** A new spell, *Word Home*, of its own: {{arcana.spells[id=farspeak].cost}} mana, reach *home*, that only rewrites the standing orders, without playing the day by hand. Cheaper in what it lets you do, and one more card in the spell deck.
- **P-114.3** A new spell that hands the town back for several days at once, so one cast covers a long road. Strong: it takes away most of what going away costs.

**Why one day.** Going away is a choice with a price: the town runs on the orders you left. A spell that lasts one day keeps that price for every day it is not cast, and a hero who wants to run the town every day must spend the mana every day.

**Open questions.**

- Whether a hero with no air at all, who cannot cast Farspeak, has any other way to send word: a paid messenger at an inn, say.
- Whether a town played by hand this way still counts as away for the safety net (Book I, *Away from the table*). Recommended: no, a day played by hand is a day the player came to the table.

**The data.** For P-114.1, one word on Farspeak in `arcana.json`: its `play` gains a `home: true`, and its `effect` a sentence. The table would let a seat whose hero has cast it that round make town moves while away without bringing the town back, which is one condition in `docs/js/table.js act()`. On the 3D page, the road panel and the walk card would show a *Speak home* button while the spell holds.

### P-115 · One kind of mana (R-192) — amends Law 13.1 and 13.3 · adopted

**Adopted** 2026-12-19, as option B of three the designer was offered. The designer: *Option 2 sounds good. Go with that one, please. So, sorry, option B.*

**The rule.** There is one kind of mana: one marker on the M track, whatever it came from, and any mana casts any spell. Fire, earth, water and air stay, as what a spell, a monster or a hero is. A spell of the caster's own element costs {{arcana.mana.affinity.own}} less; a spell cast on a hex of its element's home ground costs {{arcana.mana.affinity.home}} less; both may hold, a price for distance is added first, and no spell costs less than {{arcana.mana.affinity.floor}}. A ward against fire monsters and a harpoon against water monsters read the element as before.

**The other two ways, not adopted.** A: one mana and nothing else, the elements only colour and story. C: one mana, and the hero's own element buys a free re-roll or a stronger effect instead of a cheaper price.

**Why.** R-192: four counts beside one track, four kinds in a talisman and in an elf's body was bookkeeping a table would not keep. The discounts keep the element worth having without one new thing to track.

**The data.** `arcana.json mana.affinity` (own, home, floor) and `elements[].home` (terrains); `mana.element` and every "of its element" sentence gone from `arcana.json`, `items.json`, `quests.json`, `characters.json` and `monsters.json`. `docs/js/arcana.js` holds one number and prices a cast with `costTo`; an old game's mana by element is summed into one the first time it is read.

**A gap in the twin.** At a settlement the digital game knows no terrain under the hero yet, so it gives no home-ground discount there; on a road, at sea or with a party it does.

### P-116 · Every way of carrying (R-193, R-194) — amends Law 8.7, 9.5A, 9.7 and 17 · adopted

**Adopted** as built, 2026-12-24. The designer: *Make the game have trains*, and then *Build it all*, choosing caravans and boats as well as trains. The designer left the details open, so each one below is the simplest that fits the rules already printed, and any of them can still be changed.

**The rule.** A vehicle sets out when three things hold: the way will carry it from end to end, its building stands at both ends, and its fuel, packaging and food are in the stockpile.

- **The way.** A caravan needs a road on every hex, a train rail on every hex, a boat water it can enter on every hex. A route between two towns the water joins has a water way beside its land way.
- **Both ends.** A barge and a galley load at a dock, a ship and a submarine at a harbour, a train at a rail depot, there and here.
- **A free town's end.** It opens a rail depot when an unbroken line reaches it, and a harbour when a town the sea joins it to finishes one.
- **Another player's end.** Theirs to build. Anybody's rail on the hex beside a town lets that town found a depot.
- **Laying.** Rail is laid as road is: from either end, a hex at a time, in any order, beside a road if there is one.
- **Fuel** for there and back is packed at home and weighs against the hold.
- **Upkeep** comes out of the town's purse each night the vehicle is out; what it cannot pay is owed like a toll.
- **The fishing boat** is a trip that goes nowhere: one worker, some days on the town's own water, a roll for the catch each night.
- **One trader.** A town still sends one at a time, whatever it goes by.

**Not adopted.** Buying a depot in a free town with coin (one more price to set); refuelling at the far end (a train that arrives with no coal to buy would be stuck there).

**Left for later.** A donkey led by a porter, the haulage price where your own road or rail reaches (Law 8.7), shoal tiles at a town's own water, and the numbers on a vehicle's own card: the digital table plays the mode's printed figures.

**The data.** `places.json` routes gain `water`, a terrain code for each hex of the water way; `transport.json` says what a hitched team adds (`addsPace`). A game kept from before this plays on as it was.

### P-117 · Freight at the dock, the harbour and the depot (R-196) — amends Law 9.7 · adopted

**Adopted** as built, 2026-12-25. The designer: *Yes, trade more*. How much more was left open; the amounts below were settled by trying them.

**The rule.** At a place with a market, a dock keeps {{transport.freight.extra.dock}} more of every good that market trades, a harbour {{transport.freight.extra.harbour}} and a rail depot {{transport.freight.extra.rail-depot}}, for a trader who came by that building's own vehicle. It sells at the board's price, is shared by everybody who comes that way in the round, and fills again when the good is next rolled. Nobody else may buy it.

**What it earns.** 240 pairs of boards traded there and back with a purse of 800¤, the coin earned after coal and upkeep: a cart 47 and a caravan 37, as before; a barge 121, where it was 42; a ship 169, where it was 32; a train 88, where it lost 67. With 2,000¤ a train earns 170. With 300¤ it still loses 24: a train is for a rich town, and its coal and upkeep are the reason.

**What it leaves alone.** The price, because the supply roll is still the supply roll. The cart, the caravan, the porter and the sled, because they need no building. In 180 games between computer players the towns finished as rich as before: they send porters, and none grew rich enough in 24 days to want freight.

**Not adopted.** Raising the supply roll where a dock stands: it would push the price down for everybody in the town, whether they own a boat or not. A better price at the dock: it would pay the same for one crate as for a full hold, so a bigger hull would still earn nothing.

**Left for later.** A caravan earns no more than a cart (Law 9.7), because a road needs no building to load at.

**The data.** `transport.json freight.extra`, tokens of each good by the building a mode requires. A game kept from before this plays on without it.

### P-118 · A day's fishing by your own hand (R-195) — amends Law 17 · adopted 2026-12-29

**The rule.** A player whose boat is out may fish a day by hand. The day's d6 is rolled first, and the catch for that face stays the water's own. The player then makes three casts, each with the net or with the rod. A fair haul brings a third of the catch, a clean haul half of it, and a lost cast nothing. A cast the player leaves to the crew counts as a fair one, so a day left to them is the die. Add them and round to the nearest crate; a day with any haul brings at least one crate if there were any fish. Three clean hauls are half as much again as the die, and nothing brings more. A player who would rather not lets the crew fish, and the die alone decides, as now.

**The river and the lake.** They catch more, by hand or by the die: 1, 2, 2, 3, 4 and 4 crates on a river for a roll of 1 to 6, and 1, 2, 3, 4, 4 and 5 on a lake. The shallow water and the open sea keep the catch they have.

**What it earns.** Worked out from every roll and every mix of casts, in crates a day, for a poor hand (half the casts lost), a middling hand (one in five) and a good one (one in ten, and most of the rest clean): river 1.5, 2.6 and 3.2; lake 1.8, 3.1 and 3.9; shallow water 2.0, 3.4 and 4.3; open sea 2.8, 4.8 and 6.0. The die alone gives 2.7, 3.2, 3.5 and 5.0. A worker with a net at the dock gets 3.5 or so. So a middling hand does about as well as the die, and a good one earns the walk to the dock. Then it was played: 2,400 games of {{rules.victory.gameLengthRounds}} days between computer players (`tools/fish-balance.mjs`), a hundred for each water and each way of fishing. The catch came out within about a quarter of a crate of the sums everywhere: river 1.6, 2.6 and 3.2; lake 1.9, 3.1 and 3.8; shallow water 2.0, 3.4 and 4.2; open sea 3.0, 4.9 and 6.2. The price of fish stayed between 8.7 and 9.1¤ whichever way the town fished, against 8.8 with no fishing at all. Hungry nights, people and points at the end moved by no more than they do between one hundred games and the next. So a good hand brings home more fish, and nobody wins the game with a rod.

**What it leaves alone.** The order from the menu, the boat's price and upkeep, the worker who goes and what they eat, the days it takes, the shoal tile and the storm cards. The kinds of fish a player sees, carp, trout, sardine, sea bream and tunny, are all landed as the one good, Fish. The weather on the screen makes a cast easier or harder and is never a rule. In a shared game the table rolls the die and holds the limit, so a screen can only say how three casts went.

**Not adopted.** A good for each kind of fish: five more cards, prices and rows on the ledger for the same dinner. Skill worth twice the die: a perfect hand on the open sea would bring home ten crates a day from one worker. The net at the dock made worse: it is what a poor town eats.

**Left for later.** The table with no screen, which keeps the die.

**The data.** `sea.json catch.byHand`: the casts in a day, and what a fair and a clean haul are worth. `catch.byGround` has the river's and the lake's new lines, and `catch.before` the old ones, for a game kept from before. The chapter is `docs/rules/17-the-sea.md`, *Fishing*. The switch is `components.json world.fish.live`, and `?fish=off` on the 3D page starts a game without it. The designer, on 29 December 2026, asked for the finished work waiting on them to go ahead.

### P-119 · A card for every plant (R-197) — amends Law 6.4.4 and 6.4.5, adds Law 18 · adopted 2026-12-26

**The rule.** *Find it.* The plant cards are sorted into six piles by the part of the Earth each grows in. Once a round, a hero on a land hex may spend 1 hour looking round: turn over that region's pile until a plant grows in the hex's climate, keep it face up, and put the rest back underneath. Each player looks once in a hex. On a screen, a player walks up to a plant they have not met and picks it out. *Use it.* Once a round a player turns one plant card sideways and does its USE; the cards stand up again at dawn. *Plant it.* A town job: 2 hours and 1 water, on grassland beside the town, with a tree or a shrub the player has found. In its own climate a tree starts a wood as one sapling, on ground that never had one or where the last was felled, and the next goes in beside it: one tree alone seeds nothing, and two seed the rest (Law, What the ground offers); a shrub keeps one weed a round off the town. In the wrong climate it dies. A plant whose card says WILD, set where its card warns of, adds one weed a round to the town until somebody spends a Pull Weeds job on it. *Name it.* One player reads a card's clues, hardest first: named on the first it is worth 3 points of this small game, on the second 2, on the last 1. Little ones choose between three pictures. Alone, name ten and beat your best.

**What it earns.** Five cards from one region are 1,000 points, once for each region: what a cheap building is worth. Naming a plant on the 3D page before its card turns puts a gold leaf on the card and nothing else. Every USE is worth 3 to 12 coins at the prices a game starts with (`tools/plant-balance.mjs`). The first sizes were not: a price added to every unit sold had no ceiling, so a card for a sale now pays once a sale; mending a ship or a cart helped nobody without one, so it mends a tool as well; and a boat on a road with no river is a hex more. The computer players that measured it use few of these jobs, so a person's game has still to be watched.

**What it leaves alone.** Felling, seeding and growing, weeds coming up by themselves, prices, goods and every other deck. A table can leave the plant cards in the box.

**The designer's.** One plant a round, or every plant found: one is proposed, because a player with twenty cards would otherwise stop the table to read them. A gold leaf, or a stronger power, for naming: the leaf, so a child who cannot yet name plants is not playing with weaker cards. Which plants run wild: only the ones known to, because most plants taken abroad do no harm.

**Not adopted.** Medicine as a power: a card says so where a plant was used as one, and never what to take. A poisonous plant's card says so plainly.

**Played.** All four are in the game (`docs/js/botany.js`, `docs/js/herbarium.js`; `components.json world.botany.live`), and each player keeps their own cards. `?botany=off` on the 3D page is a new game without them, and a game kept from before plays on as it was. The computer players play them too, by a person's own four moves (`docs/js/bots.js` plantMoves), since 29 December 2026 when the designer said *Switch it on* (`components.json world.botany.bots`; `?plantbots=off` for one screen without): a gentle one goes out for a plant every four days, a fair one every three and a sharp one every two, `tools/plant-balance.mjs players` measures them. `tools/check-botany.mjs` checks the rules and `tools/nobrowser/botany-proof.cjs` films them.

**The data.** `data/plantcards.json`, with the deck in `components.json`; the chapter is `docs/rules/18-plants.md`. The designer, on 26 December 2026: *Put in the cards and rules now*.

### P-120 · The Labyrinth: a maze shuffled every game, and a thread to find the way out — a new law · proposed

**The rule.** *The maze.* Fifteen square room tiles, shuffled face down, with the round chamber put back among the last four. *Going in.* A hero goes in at the gate with a ball of thread, which is twelve lengths. A step is one room: turn up a tile, lay it any way round against the doorway, and pay out one length. In a dead end, wind the thread back to the nearest doorway not yet tried. A tile that would shut the whole maze goes under the pile. *The chamber.* Find the Minotaur before the thread runs out, and fight. *Coming out.* Follow the thread: no rolls. *Without a thread.* A hero with none rolls a d6 at every fork, in and out. On a 1 or 2 they are lost: back a room, and one health.

**What the numbers do.** 20,000 mazes laid by `tools/sim-labyrinth.mjs`. *Fifteen tiles, twelve lengths:* the thread reaches him 94 times in 100, and the day is about 25 steps in and out.

| Tiles | Rooms to the chamber, usual | Steps in and out | Lengths that nearly always reach him (94 in 100 or better) | Health lost with no thread, usual |
| --- | --- | --- | --- | --- |
| 9 | 6 | 14 | 8 | 1.6 |
| 12 | 7 | 19 | 10 | 2.4 |
| **15** | **9** | **25** | **12** | **3.3** |
| 18 | 10 | 30 | 14 | 4.1 |

A hero of ten health who goes in with no thread leaves about a third of it on the walls before the Minotaur has moved. Lost on 1, 2 or 3 costs twice that, and is too much.

**What it leaves alone.** Everything else. The 3D maze is dealt by the same idea with 26 rooms, because walking is quicker than laying tiles, and its thread does not run out.

**The designer's.** The maze shuffled every game, and the look. The numbers are first guesses nobody has played.

**Not adopted.** Theseus failing for good: he pays in health, hours and thread.

**Left for later.** What a length of thread costs, and how often the round chamber, three rooms wide, finds no room on the table.

**Played.** The gate and the maze have been in the 3D game since 27 December 2026 (`docs/js/labyrinth.js`; `components.json world.labyrinth.live`). Every new game on the 3D page has them, `?labyrinth=off` starts one without them, and a game kept from before plays on as it was. `tools/check-labyrinth.mjs` checks the deal and the walking. The tile rule is not in the game. The tiles and the gate can be printed (`docs/models/labyrinth/`); nobody has yet.

**The data.** `data/labyrinth.json`.

### P-121 · The middle castle: finds, and quests that send you there — amends Law 15.1 (Quests) · proposed

**The rule.** *Go there.* A castle that belongs to a lord stands on open ground in the hex beside the starting village. Nobody builds it and nobody owns it. Its gate is open from the first day, and walking there and looking round it costs no hours. *Look for things.* A player may look in three places a day, whatever they find. Three things are hidden for each player, so what one finds is still there for the next: the lord's ring in one of the suits of armour, the silver cup under one of the loose stones, and the founder's strongbox, always in the vault. The game's seed says which suit and which stone, so they lie somewhere new each game. The ring and the cup are the lord's: brought to his chair they earn 12 and 25 coin. The strongbox holds 40 coin and the first piece of a map (P-107). *The secret way.* A bookcase in the library opens to the right answer to the steward's riddle, one guess a day, and behind it a stair goes down to the vault. *Quests.* Five cards join the quest deck: The Lost Ring (35 coin), A Feast for the Lord (60 coin for 3 meat and 2 grain), A Noise in the Dungeon (30 coin), Light the Beacon (30 coin and 1,000 points) and The Steward's Riddle (55 coin).

**What it earns.** Everything hidden comes to 77 coin, once a game, and all five cards to 210 coin and 1,000 points. That is about the size of the other small quests, and the finds are worth one good day's trade. It has been played through by hand and by a check, not yet in whole games between players.

**What it leaves alone.** The board, the hexes, building, trade and every other card. A table without the castle deals the quest deck it always had. The computer players do not go to the castle, and the five cards are never dealt to them.

**The designer's.** The names, the prices and the riddles are first guesses. Whether the castle stands beside every player's village or once on the board: beside each, because a player who has to walk past a rival's town to look for a ring will not go.

**Not adopted.** A guard to fight, and a room that can only be opened once by one player: this is the castle for the first days of a game. Both suit the big castle.

**Left for later.** The table with no screen, which needs the floor plan on a sheet and cards for the hiding places. The simple castle, the big one, and the rest of the map.

**Played.** In the 3D game since 27 December 2026 (`docs/js/keep.js`, `docs/js/castle.js`; `components.json world.castle.live`). Every new game on the 3D page has it, `?castle=off` starts one without it, and a game kept from before plays on as it was. `tools/check-castle.mjs` checks the rules and the walking, and `tools/nobrowser/castle-proof.cjs` walks it and photographs it.

**The data.** `data/castle.json`, with the switch and the colours in `components.json`. The five cards stay out of `quests.json` until this is adopted, so the printed deck does not change.

### P-122 · The Bull in the Hill: a monster shut in a cave — amends Law 15.1 (Quests) · adopted 2026-12-27

**The rule.** *The cave.* A card that shuts a monster in a cave puts a cave tile on the hex its task names when a player accepts it, or uses the cave tile already there. For *The Bull in the Hill* that is the hills or mountain hex furthest out on a road from the player's town. *Going in.* A hero who ends a leg there with a lit torch or a lantern goes in and meets the monster in place of the draw on the cave table. They have gone in to fight. Only the hero of the player holding the card may go in, and the monster never comes out. *Falling there.* The hero loses what any fallen hero loses and is nursed for nothing at the settlement they are carried to, 2 health a round. The card stays with the player, the monster heals, and the hero may go in again on a later day. *Giving up.* At any time but the middle of the fight; the tile then stays as an ordinary cave. *Who draws it.* A player with no hero, or with no hills or mountain hex on a road out of their town, draws again.

**Why.** The Minotaur is a unique monster, and P-94 keeps those off the discovery roll, so nobody could meet him. This is the first card that names one in free play. The nursing is there because a fallen hero mends only under medical aid, and one carried with an empty purse to a town that charges for it never gets up (R-112). A card a hero could try only once would be a poor one.

**What it earns.** 120 coin, 2,000 points and 5 deeds, beside the 1,900 points of the monster's own bounty, from level 4.

**What it leaves alone.** Every other quest, the cave table and the discovery roll. R-112 stands for a hero who falls anywhere else (P-48).

**The designer's.** The name, the story, the task and the pay were shown to the designer and approved: *Put the quest in*. The wording of the rule was not, and neither was the nursing. The Minotaur's card says he is shut in a maze; he lives in a cave in a game without the Labyrinth (P-120), and at home in a game with it (P-125).

**Played.** In the 3D game since 27 December 2026 (`docs/js/quests.js`, `docs/js/hero.js`, `docs/js/battle.js`). Every new game has the card in its deck, and a game kept from before deals the deck it had. The computer players are never dealt it. `tools/check-quests.mjs` checks each part of the rule; it has not been watched on the page or played through by people. A trader's discovery roll could turn up a unique monster, against P-94: it no longer turns up the Minotaur.

**The data.** `data/quests.json`, QST-21: `cave: true` on a `slay` goal.

### P-123 · The library's picture books: read a story, know another way through — amends Law 15.1 (Quests) · proposed

**The rule.** *Read there.* The castle's library (P-121) has a reading stand with a picture book on it, open to every player whose way in the castle is open. Reading costs no hours and nothing else, and a book may be read as often as you like. *What stays with you.* A player who reads a book to its last page keeps what they learnt: a card in the field book, for good. *One card that reading helps with.* *The Shepherd with One Eye* (QST-22) puts the Cyclops on the road out of the player's town with a salt cart waiting behind him. The hero may fight him, or give him a barrel of wine. A player who has read the book may also go out under the sheep, which costs nothing. The card pays the same whichever way is taken, and it says on its face that there is a third way for anybody who has read about him.

**What it earns.** 40 coin, about the price of the barrel of wine, so the wine is a way out of the job rather than a trade. The fight earns the Cyclops's own bounty as well, as any fight with him does. There is no payment for reading.

**On paper too.** The designer asked for *hard copies of them so we could read to the kids in real life*. *Print this story*, on the first and last page of the reader, opens the book as a file to print: an A5 booklet (four sheets of A4, both sides, folded once) or big pages, one to a sheet, on white paper or on the old parchment. It is free to anybody and is no move in the game. `tools/build-printbook.py` makes all four from the book's own data, so the next book has them too.

**What it leaves alone.** Everything else. A table without the books deals the deck it had, and nobody is asked a question about what they read. That is the rule of [note 18](../design/18-lessons-in-play.md) kept here: never a quiz, never a gate. The computer players do not read, and are never dealt the card.

**The designer's.** The idea is the designer's: *read abridged versions graphic novels of classic texts*, in the castle's library or one of its own, to *feed into quests etc as a research step*. So is starting with *One book first*, and the look: ink on old parchment with *Faint colour*. The book's words, the quest and its pay are first guesses the designer has not played.

**Not adopted.** Questions at the end of the book, or a quest that cannot be done without reading: both turn a story into homework. Paying coin for reading, which would have players turning pages for money.

**Left for later.** More books, and the Library building (P-42) with a shelf of its own.

**Played.** In the game since 27 December 2026, on the designer's word: every new game on the 3D page that has the castle has the book and its quest (`components.json world.library.live`). A game kept from before plays on as it was, `?books=off` starts one without them, and `docs/world/book.html` opens the book by itself. `tools/check-library.mjs` plays all three ways through the quest, reads the book, walks to the shelf, and checks that the printed copies say what the book says.

**The data.** `data/library.json` holds the book's words, the place it is read, and the card; the sixteen drawn pages are `docs/world/books/cyclops/`, and the reader is `docs/js/library.js`. The card stays out of `quests.json` until this is adopted, so the printed deck does not change.

### P-124 · A dog of your own — a new law 14.1.3; amends Laws 6.3.3.1DA (Catching) and 12.1.5.1 (Fleeing) · adopted 2026-12-31

**The rule, as Law 14 now prints it.**

1. Each player may have one dog, a pup given free by their home town. Take it at setup, or later whenever your hero is at home. Name it, and choose its coat: grey-brown or red-brown. The name and the coat change nothing else.
2. The dog goes where your hero goes, at your hero's pace. It takes no kit slot and no Burden, and needs no food or water from you. It rides aboard a vehicle or a ship beside you, and waits outside a cave.
3. It is a companion and not livestock. It takes no place in the pasture, and is never sold, bred or butchered. It takes no part in a battle and cannot be hurt. If your hero falls, it goes with them to the settlement.
4. *Warning.* When your hero's own leg on land ends on a monster, the dog barks before the monster reaches you: add 2 to your running pace for that meeting. It does not warn from aboard a vehicle or a ship, or in a cave.
5. *Catching.* While your hero is at home, the dog adds 1 to the blue dice of every catch your town makes alive. One dog works the rope: if the town keeps a dog too, the two together still add 1.

**What it changes.** Law 6.3.3.1DA gains one sentence: *A hero's own dog does the same while it is at home, and the two together add no more than one.* Law 12.1.5.1 gains one: *A hero warned by a dog of their own adds 2.*

**What it earns.** No coin and no points. A hero on foot can outrun 13 in 100 of the land monsters they meet as things stand, and 44 in 100 with a dog. A catch of an animal of wildness 1 goes from 44 in 100 to 56, of wildness 2 from 34 to 44, and of wildness 3 from 24 to 34: what a town that already keeps a dog has now.

**What it leaves alone.** The town's own dogs and the sled team, the kit, the pack, the battle board, and every dice roll. A dog throws no dice, so a game kept without one replays move for move.

**The designer's.** That there is a dog to have; that it follows you, is named, has its coat chosen, warns you and helps with a catch; that it helps at all, rather than only keeping you company; and the rule as written. Chosen by Claude and approved with it: the pup is free, one each, two coats, no food, it cannot be hurt, the 2 and the 1, that two dogs do not add up, and that it does nothing aboard or in a cave.

**Not adopted.** A dog that fights, or that can die. Earning the pup first by the town owning a dog. Two dogs adding 2.

**Left for later.** A dog for the computer players, who take none. Teaching it anything, and a card for the table with no screen.

**Played.** In the 3D game since 31 December 2026, on the designer's word (`components.json world.pet.live`). Every new game has it, a kept game may take a pup too, and `?dog=off` starts or carries on a game without it. The rule is `docs/js/pet.js`, called from `docs/js/hero.js`, `docs/js/battle.js` and `docs/js/engine.js`; the pup is offered on the hero's sheet (`docs/js/herocard.js`) and walks beside you in the 3D world (`docs/js/world.js stepPet`). `tools/check-dog.mjs` plays every part of it, replays six kept games of 1,342 moves with it off, on and taken away, and walks the dog behind you. Watched on the page on 29 December 2026: a pup named and taken from the hero's sheet, standing and walking beside you in the town. The bark and the catch have not been watched there.

**The data.** `data/pet.json`; its bark is in `data/sound.json pet`. Its two bodies are the farm dog's with a longer, looser coat and a friendlier face (`docs/world/models/animals/pet-dog.glb`, `pet-dog-red.glb`). The rule is in chapters 6, 12 and 14.

### P-125 · The Minotaur at home: he waits in the Labyrinth's round chamber — amends Laws 11.2.5 (Discovery) and 15.1 (Quests) · adopted 2026-12-31

**The rule, as printed (15.1.7C).** In a game with the Labyrinth, the Minotaur stands in the round chamber from the first day. He never leaves it.

1. *Looking is free.* Anybody may walk in, look at him and walk out again. It costs no hours, and he does not strike first.
2. *Fighting is your choice.* Your hero must be at home and not in another fight. Any level will do, and no quest card or torch is needed. It is an ordinary battle: one round a day, the first on the day you begin.
3. *After the first blow,* only a hero faster than he is (pace 5 or more) can run. He does not follow. If you run, he heals. You may begin a fight with him once a day.
4. *If your hero falls,* they lose what any fallen hero loses, and are nursed at home for nothing, 2 health a round. He heals, and you may try again.
5. *There is one Minotaur.* Once he is slain he is gone for the rest of the game, and the chamber stays empty. Whoever slew him scores 1,900 points, 100 more for each wound he dealt, and up to 4 mana.
6. *The quest card* (*The Bull in the Hill*) puts no cave on the map in such a game, and holding it keeps nobody else out. It pays when your hero slays him. If your hero has slain him already, it pays the moment you accept it. If another player slew him, the card leaves the game and you draw another.
7. *Computer players* never go in, and are never dealt the card.

A game with no maze keeps the cave rule (15.1.7B) exactly as it is.

**What it changes.** Law 11.2.5 gains one sentence: *The Minotaur is also met at home, in the round chamber of the Labyrinth.* He is still never met on the road. In a game with the maze the cave of P-122 is not dug, no lantern is needed, and level 4 is asked for the card and not for the fight. His numbers, the card's name, its level and its pay stay as they are.

**No maze, so a cave.** A game saved before this, easy mode, a game shared through your own server, `?labyrinth=off`, and a town whose gate finds no room. Saltmarsh Harbour never has room; Marseille, Tunis, Abu Qir and Nafpaktos have none beside a full table. `data/labyrinth.json minotaur.noGate` lists them, and `tools/check-labyrinth.mjs` works the list out again from the ground itself. Where one player at a table has a gate and another has none, he is at home, and the player with no gate is not dealt the card. In a story he can be looked at and not fought.

**The designer's.** That he is always home, in every new game with a maze; that you may turn back before the fight; that the quest pays for beating him; and the rule and the words above, as written. Chosen by Claude and approved with them: he stays dead, the card pays afterwards, no level for the fight, one try a day, the nursing, and that pace 5 can run.

**Played.** In the 3D game since 31 December 2026, on the designer's word (`components.json world.labyrinth.minotaur.live`): every new game on the 3D page that has the maze has him, `?minotaur=off` starts one without him, and a game kept from before plays on as it was. The rule is in `docs/js/hero.js` (`mazeView`, `enterMaze`), `docs/js/battle.js` and `docs/js/quests.js`; the figure in the chamber is `docs/js/world.js stepBull`. `tools/check-quests.mjs` plays the looking, the fight, running, falling, winning and the card, and `tools/check-labyrinth.mjs` walks round him. Walked through on the page in Chrome on 29 December 2026: looking at him, turning back, a second visit, a fight, his fall and the empty chamber after, and a plain game with nobody in it. Nobody has played a whole game with it yet.

**The data.** `data/labyrinth.json minotaur`. The rule is in chapters 11 and 15.

### P-126 · Medals: a keepsake for things well done — changes no law · proposed

**The rule, as it would be printed.** None. A medal is no part of the game's law: it scores nothing, pays no coin and lends no power, and a table that never looks at one plays the same game.

1. *What there is.* Twenty-four medals in six groups: Town, Explorer, Sailor and pilot, Scholar, Legends and Secret. Eighteen come in bronze, silver and gold, each harder than the last; the rest come in one metal.
2. *How they are earned.* Each is tied to something the game already records: moves at the table, or, for the sky, the maze's heart, the picture books and the jobs worked by hand, what your own device already keeps.
3. *What there is not.* No medal for playing every day, for missing one, or for doing one thing over and over. Where a number is asked for, it is a number of different things.
4. *Shown once.* A new medal comes up for a few seconds at the top of the screen, never in a battle or on top of another window. A game that has already earned several says so in one line.
5. *Kept.* The medal case stays on the device from one game to the next. Medals in it are not taken away, and a lost case can be earned again.
6. *Secret ones* show as a covered place with no name until they are won.
7. *Printed.* Every medal has a file for a 3D printer, offered in the case once it is won, so that a child can wear what they earned.

**What it changes.** No law, no number and no move. It answers the first half of [4.4](../../GOOD-TO-GREAT.md#44-deeds-worth-chasing), a list of deeds that are a badge only. The word is *medal* because a *deed* already means what a hero does to gain a level (Law 16).

**The designer's.** That there are medals; that they are badges for show; the full set with a print file each; bronze, silver and gold in worn metal, chosen from three finished ones. Chosen by Claude: which twenty-four, their names, how many each metal asks for, the ribbons and the words.

**Not adopted.** Medals that score. Ideas the game could not tell apart from ordinary play were changed for ones it can.

**Waiting on nothing now.** *The bull in the dark* needs the Minotaur at home (P-125). He was switched on on 31 December 2026, so that medal is in the case and there are twenty-four.

**Played.** Built and **live** since 30 December 2026 on the designer's word, *"Put them live"* (`components.json world.medals.live`; `?medals=off` hides them on one screen). `tools/check-medals.mjs` earns every medal at its top metal through played moves, but for two things it is handed: the sights already found through the telescope, and word that the maze's heart was reached. It checks that a hungry night breaks the run, that two tabs do not lose each other's medals, that a spoilt case starts afresh, and that every print file is a closed solid with a flat back and nothing hanging over. Nobody has earned all of them in one long run of ordinary play, and nobody has printed one.

**The data.** `data/medals.json`. The rule is `docs/js/medals.js`; the pictures are in `docs/world/medals/` and the print files in `docs/models/medals/`, both made by `tools/medals/` from one height map each.

### P-127 · Cut the ropes: getting away from pirates once they are alongside — amends Laws 11.2.10 and 12.1.5.1 · adopted 2026-12-31

**The rule.** Law 11.2.10.4 prints it in short. Pirates who fight you hold your ship with grapnels, and nobody sails away from a ship they are tied to. While the fight lasts you may **cut the ropes**, on any day, whether or not that day's exchange has been fought.

1. *It always works.* No roll is made to see whether the ropes part.
2. *They get one free swing.* Your back is to them while you cut. Roll one exchange as usual, gear, armour and magic and all, but if you win it you wound nobody. If they win it your hull takes the wounds, as in P-72, or you take them yourself aboard a ship that is not yours.
3. *Then you are clear.* If your ship is still afloat, and you are still standing, the fight is over. You win nothing and lose none of your cargo, and your next leg is sailed at half pace, exactly as if you had run (P-57).
4. *A faster ship goes free.* If your ship's running pace (Law 12.1.5.1) beats the pirates' 5, there is no swing and no half pace. Today that is only the Gullwing, and only in deep water.

**Why.** A fight at sea could be broken off for nothing between exchanges, which made the first day of every fight free to try. With hooks in the rail that also looks wrong. The price is not a new one: P-59 already says that anybody may run from a fight for one free exchange, and that whoever is faster goes free, and P-57 already sets half pace for running from pirates. So the only thing added is that both prices are paid, because you ran late.

**What it changes.** Law 11.2.10 gains clause 4, and Law 12.1.5.2 one sentence that points to it. Running before the fight begins, paying, and running from anything that is not a pirate crew stay as they are.

**What the swing costs, worked out over every roll.** With no gear, a hero of strength 1 is hit 76 times in 100 and loses 4.4 on average when hit; strength 3, 56 in 100 and 3.5; strength 6, 24 in 100 and 2.5; strength 10, 3 in 100. Hulls run from 8 to 12, so a sound ship is seldom lost to it and a battered one can be.

**The designer's.** That she comes alongside on grapnel hooks; that the crew are seen swinging, throwing and hauling them; and that the player can cut the ropes to get away. Chosen by Claude and approved with it: that it always works, the free swing, the half pace after it, and that a faster ship goes free.

**Not adopted.** Having to win a roll to cut free. A hero of strength 1 would have got clear 24 times in 100, which leaves a new player tied to a fight they cannot win. Cutting for nothing. A knife or an axe that has to be bought first.

**Played.** In the 3D game since 31 December 2026, with the boarding fights, on the designer's word (`components.json world.pirates.live`). Every new game on the 3D page has the pirates, a game kept from before plays on as it was, and `?pirates=off` starts one without them. Games played online pass pirates by. `docs/js/battle.js cut` and `docs/js/pirates.js` hold the rule, and `docs/js/boarding.js` acts it out. `tools/check-pirates.mjs` plays the swing, the half pace, the faster ship in deep and shallow water, a ship sunk while cutting and a passenger wounded. Drawn frame by frame outside a browser; nobody has watched it on a real screen yet.

**The data.** `data/pirates.json cut`. The rule is in chapters 11 and 12.

### P-128 · The ruined castle: a clue, a hidden chest and a letter — amends Law 15.1 (Quests) · proposed

**The rule.** *Go there.* An old keep stands in ruins on a hill beside the road from the starting village to the next town. Nobody builds it and nobody owns it, and looking round it costs no hours. *Find the clue.* A red banner with a raven on it hangs in the high chamber. A player who has read it may pull down the loose stones under the raven cut in the cellar wall. *Open the chest.* Behind them is a chest with 30 coin, the second piece of the map to the third castle (P-107) and a sealed letter. The letter is the lord's: brought to the chair in the castle's great hall (P-121), it earns 10 coin. Each player's finds are their own, so what one finds is still there for the next. *The quest.* One card, *The Raven's Secret* (QST-23), goes into the deck and pays 50 coin to the player who holds it when the letter is handed over.

**Why.** The designer asked for three castles, simple, medium and complex, with treasures hidden in rooms and tasks that send the player there. This is the simple one, and it gives the road out of town something to stop for.

**What it earns.** 40 coin once a game, and 90 with the card. That is less than the middle castle, as it is found in one visit with no roll and no guess.

**What it leaves alone.** The board, the hexes, building, trade and every other card. A table without the ruin, or without the middle castle, deals the quest deck it had. The computer players do not go there and are never dealt the card.

**The designer's.** The castle, its four rooms, the hidden chest, the hill by the road and the raven quest were shown as sketches and approved: *build the ruined castle like you had it and wire it in*. The prices and the words are first guesses.

**Not adopted.** A way to open the stones without the clue. A player who walks straight to the cellar is told only that there may be another raven that says more, so the banner is worth climbing to.

**Left for later.** The table with no screen, and the third piece of the map.

**Played.** In the 3D game since 1 January 2027 (`docs/js/raven.js`, `docs/js/ruin.js`; `components.json world.ruin.live`). Every new game on the 3D page has it, `?ruin=off` starts one without it, and a game kept from before plays on as it was. Played through by hand once, from the card to the lord's chair, and by `tools/check-ruin.mjs`; not yet in whole games between players.

**The data.** `data/ruin.json`, with the switch and the light in `components.json`. The card stays out of `quests.json` until this is adopted, so the printed deck does not change.

### P-129 · Townsfolk with jobs, and two more ways to grow — amends Laws 15.1 (Quests), 16.1 (Wisdom and level) and 16.4 (Deeds and levels) · adopted 2027-01-02

**The rule.** Law 15.1 prints it in short, with a line each in Laws 16.1 and 16.4. *Talk.* Six people stand about each player's own town: a stallholder, a smith, a carter, a child, a scholar and a fisher. Each has two jobs to give. Talking costs nothing, and a hero may always walk away. *One in hand.* A hero carries one job at a time and finishes at most one in a round. Putting a job back costs nothing and it may be asked for again. *Twelve jobs.* Three errands, three puzzles, three choices, two of danger and one long story, marked for difficulty from one to four. A job pays coin or goods as it says, and 1 to 4 deeds toward the hero's level. No wrong answer ends a job: after three wrong tries the person shows how they would do it. *What a job grows.* Each finished job puts a mark beside its kind. The third, ninth and eighteenth mark of a kind raise one track: errands burden by 2, puzzles wisdom, choices charisma, danger health. *What you choose.* Danger gives one free point and the long story two. They buy a rise on any track, for 1 point, then 2, then 3, then 4. *For this game.* These rises last for this game and are not written on the record sheet; the deeds are.

**Why.** The designer asked for tasks of different difficulty that come from talking to somebody in a town, may be refused, and pay in items, money and character. Asked whether the tracks should grow by what a hero does or by what the player chooses, the answer was *"Both"*.

**What it changes.** Law 16.1 raises wisdom only at a level milestone. Under this rule puzzles raise it too, and so can a free point, for this game only. The ceiling of a track stays where it is.

**What the figures do, by simulation** (`node tools/townsfolk-balance.mjs`). A hero who finishes all twelve jobs earns 27 deeds and reaches level 7, and has about 6 rises: one from the level, three from the kinds and two from free points. With a dagger that hero beats a wolf 95 to 100 times in 100, against 90 as dealt, and an Ash Drake 13 times in 100 with the points on health or 60 with them on strength, against 9 as dealt. The first figures tried (a rise for every three jobs, and a free point for every choice) beat the Ash Drake every time, so they were cut.

**The designer's.** People in a town, a job that comes out of the talk, accept or walk away, and growing both ways. The people, the twelve stories and every figure are Claude's, and were approved with it.

**Also teaches.** The designer asked for more that links to the homeschool app. Eleven of the twelve jobs are built so that doing the job is the thinking: sharing 12 between 3, grid squares, binary lamps, telling what was seen from what was guessed. Each carries the curriculum code it honestly meets (`data/townsfolk.json`, `learn`). The wolf hunt carries none. It is never a quiz: a job can be finished without getting anything right first time.

**Left for later.** The table with no screen, online games, jobs in other players' towns, and a mark toward the kinds from older quest cards.

**Played.** In the 3D game since 2 January 2027, on the designer's word (`components.json world.townsfolk.live`). Every new game on the 3D page has the townsfolk, a game kept from before plays on as it was, and `?townsfolk=off` starts one without them. `data/townsfolk.json`; `docs/js/townsfolk.js` (the table), `docs/js/folksheet.js` (the sheets) and `docs/js/folkscene.js` (the people in the town). Nobody has watched it on a real screen yet.

### P-130 · Raiders: a day to get ready, then three waves — amends Law 15.1 (Quests) · adopted 2027-01-02

**The rule.** Law 15.1 prints it in short. *The warning.* Once between rounds 5 and 8, and every 8 to 12 rounds after, a player at home is warned at dawn that raiders come the next dawn. Each player's raids are their own. *The day.* The player may bar the gate (1 log, 2 hours, +2 to the first wave), arm the watch (12 coin, +1 to every wave), hide the goods (2 hours, and only half as much is lost), and call in friends (free, +1 each, up to two townsfolk they have done a job for, P-129). Or they may pay the raiders 15 coin, or three tenths of their purse if that is more, and there is no fight. *The fight.* Three waves, and the town must hold two. Before each wave the player is told what the raiders are doing and picks one of three answers; the right one adds 2. Each side then rolls a die and adds its strength, and the town holds on equal or better. *The town's strength.* 1, and 1 each for a hero at home, a hero of strength 5, a weapon, a palisade, a watchtower and any soldiers. *The raiders'.* 5 for the first crew, 6 from the second raid and 8 from the fourth. *Winning.* The coin they drop (24, 32 or 40), 2 deeds, and a mark for danger. *Losing is a setback.* A quarter of the coin and goods is taken, or an eighth if they were hidden, the hero loses 1 health, and one building is damaged. It does nothing until it is mended, which takes half the work of building it. The town hall is never the one.

**Why.** The designer wanted raiders *"that players have to defeat and fend off and save the town"*, and, asked what losing should cost, picked *"A setback"*.

**What the figures do, by simulation.** Two waves of three held, with the player guessing, getting some right, or getting all right: the first raid with nothing done, 33, 50 and 63 times in 100; with the gate barred and the watch armed, 65, 81 and 89; with two friends as well, 94, 98 and 99. The second raid with gate and watch, 45, 61 and 73. The fourth with nothing done, 1, 4 and 7, and with everything done and a palisade up, 93, 98 and 99. So a raid is won by getting ready, and by watching what the raiders do.

**For young players.** Nobody is killed. Raiders are knocked over, lose their boots and run away, and the worst of a lost raid is a broken hut and a smaller store.

**Room for dragons.** A foe is a row of data with its strength, its crew and its tries, so the Ash Drake (MON-02) can be added as a foe of its own later. Nothing of it is built.

**Left for later.** The table with no screen, online games, and towns other than the player's own.

**Played.** In the 3D game since 2 January 2027, on the designer's word (`components.json world.raids.live`). Every new game on the 3D page has the raiders, a game kept from before plays on as it was, and `?raids=off` starts one without them. `data/raids.json`; `docs/js/raids.js` (the table), `docs/js/raidscene.js` (the sheets and the fight) and the damage in `docs/js/folkscene.js`. Nobody has watched it on a real screen yet.

### P-131 · The Clockwork Door: an abandoned castle and a door that opens with gears — amends Law 15.1 (Quests) · proposed 2027-01-02

**The rule.** *The job.* Barnaby the smith (P-129) has a second job, a saga. He gives the player a brass gear and half a story. Three townsfolk each say one thing, and together they place the castle: deep in the woods, well off the road. Nothing marks it on a map. *The castle.* It is beside every starting town that has room for it, and whoever wanders in may play it, with the job or without. *The beam.* A fallen beam lies across the long gallery, with a pole and a stone beside it. The player says where the stone goes. The beam's end weighs as much as four of them, and it lifts when their push times their steps beats its weight times its steps. It pays 24 coin and 1 wisdom, once. *The gears.* Three gears are in the rooms, and a twin of Barnaby's is on a bench. The player fits them on a board by a round door and turns the handle. *Three levels,* changed at any time. Easy: the gears must meet. Middle: the last wheel must also go the other way from the handle. Hard: it must also go round once for three turns of the handle, so the teeth are counted. *Behind the door* is the inventor's workshop, with a small crane and a model windmill to play with, as often as they like. *The rewards.* A set of small gears, so that a mill job of theirs grinds 1 flour more; a clockwork bird, which lives on the roof of their house and sings at dawn; and 16 coin from Barnaby at the end.

**Why.** The designer asked for *"an abandoned castle"* where *"the players have to unlock a chamber with a doorway that is locked with some sort of special geared puzzle"*, with *"an educational outcome around something to do with gears and levers"*, heard of from a villager and then looked for. They picked an *"Inventor's workshop"* behind the door, and all three of the rewards offered: *"Can we make it all of those?"*

**It is true to life.** A gear's size follows its teeth, so the pins stand where real gears of those sizes would mesh, two neighbours always turn opposite ways, and the turns follow from the teeth alone. The pole is a lever, and the end that gets stronger moves less, which is what the hard level asks about.

**Never a test.** No wrong answer ends anything. A wrong fit clunks and says what it did, and a hint follows. After the third, somebody's old drawing on the wall shows the way. Nothing else in the game waits on it, and it needs no reading beyond the story.

**Why the castle was left is not said.** The table is set, the beds are made, a trunk stands packed by the door, and a drawing on the wall has a corner torn off. That is left for the designer.

**What the figures do.** The job pays 40 coin and 1 wisdom in all, against 45 coin for the best paid of the other townsfolk jobs, and counts as a saga does in P-129. The gears are worth one flour each time a mill is worked. The computer players do not play it.

**Left for later.** The table with no screen, online games, a card picture, a print, and why everybody left.

**Played.** Switched off (`components.json world.clockwork.live`), waiting for the designer to see it; `?clockwork=on` starts a game with it. A game kept from before plays on as it was. `data/clockwork.json`; `docs/js/clockwork.js` (the table), `docs/js/clockplay.js` (the puzzles) and `docs/js/clockscene.js` (the castle); [the sheet](../art/sheets/abandoned-castle.md).
