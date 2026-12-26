# On the table

Everything in the box, and what each piece means. One rule runs through all of it: a card prints a number once, as a maximum, and nothing on a card ever moves — everything that moves is a token on a board. This chapter says which board, which token, and what the letters and marks on every piece stand for.

{{fig:plate:item-lantern,tile:mill,card:TAL-01,board:minimap-hills,icon:pricing|frieze}}

## The map

The world is the real Earth, printed as boards with a hexagonal grid over them. A game is played on a **Region board**, and the first is *The Mediterranean*: the sea from the Atlantic to the Euphrates, with every coast, mountain range and river where the planet put it. Every Region board opens out of *The Atlas*, the whole planet on one sheet at one hex to a time zone. A campaign may bring a board of its own (see [Quests and campaigns](15-quests-and-campaigns.md)). Hexes are pointy-topped, and every hex has a column and a row, counted from the top-left corner and printed round the board's frame. That pair is the hex's name whenever a sheet asks for one.

{{fig:map:earth-mediterranean|wide|The Mediterranean under its hex grid: columns numbered and rows lettered round the frame, each terrain named in the key.}}

{{fig:map:earth-atlas|wide|The Atlas: the whole Earth on one sheet, which every Region board opens out of.}}

Every hex is one terrain, drawn in that terrain's colour and marks, and the key on the board names each one. Every terrain also has a one-letter **terrain code**, the key into the travel and discovery tables. Where a board prints the letter in a hex's bottom corner, the letter is the ruling when the artwork straddles a grid line.

| Code | Terrain | Kind |
| --- | --- | --- |
| {{terrain.terrains[id=grassland].code}} | Grassland | land |
| {{terrain.terrains[id=forest].code}} | Forest | land |
| {{terrain.terrains[id=hills].code}} | Hills | land |
| {{terrain.terrains[id=mountain].code}} | Mountain | land |
| {{terrain.terrains[id=marsh].code}} | Marsh | land |
| {{terrain.terrains[id=tundra].code}} | Tundra | land |
| {{terrain.terrains[id=desert].code}} | Desert | land |
| {{terrain.terrains[id=river].code}} | River | fresh water |
| {{terrain.terrains[id=lake].code}} | Lake | fresh water |
| {{terrain.terrains[id=shallow-water].code}} | Shallow water | sea |
| {{terrain.terrains[id=deep-water].code}} | Deep water | sea |

**Waterside** is never printed: a land hex with a water hex beside it is waterside, read off the map when a rule asks. Crossing costs and what waterside allows are in [The map and travel](08-the-map-and-travel.md).

{{fig:terrain:grassland,terrain:forest,terrain:hills,terrain:mountain,terrain:marsh,terrain:tundra|Six land terrains and the code letter of each.}}

What stands on the map:

- **Figures** — prospector, merchant, soldier and hero: the pieces that move rather than work. Your hero is the figure a character card belongs to.
- **Deposit tokens** — {{components.tokens.deposit.acrossFlatsMm}} mm hexagons laid face down at setup, the deposit's mark on one face and what it holds on the other. A survey turns one over. A deposit is not a commodity; it is a place a mine draws from until it is empty.
- **Tree tokens** — {{components.tokens.tree.acrossFlatsMm}} mm hexagons with a picture and no word: a grown tree on one face and a sapling on the other. A forest hex carries {{terrain.terrains[id=forest].treeTokens}}, a hex with scattered trees fewer. Felling takes a grown tree off; the trees left standing seed saplings, face up, in the places it leaves; when the last token goes, a forest is grassland. See [Commodities, recipes and buildings](06-the-economy.md).
- **Weed tokens** — {{components.tokens.weed.acrossFlatsMm}} mm hexagons with a tuft of weeds on one face and nothing on the other: up to {{flora.weeds.max}} beside each town hall, the ground nobody has tended.
- **Route tokens** — a road, a rail or a bridge is a bar laid along the line between two hex centres. Rail carries sleepers across its width; a bridge has squared ends and a parapet and lies across one water hex. Peg holes down the centre line say whose it is — one for the first player, two for the second, and so on — as well as the colour. An unmarked road belongs to nobody.
- **Building tiles**, below, with a **building marker** in your colour on the ones that are yours, and whatever a discovery roll leaves behind — a monster's card, a cave, a quest site — marked on its hex so the whole table can see it.

{{fig:token:tokens|The tree token's two faces (grown, sapling), and the weed token's two (tuft, plain).}}

## Cards

Every card is 63 × 88 mm and carries a **code**: a deck prefix and a number, CHR-01, MON-09, PLT-120, with a v2 suffix if it is ever reprinted changed. The prefix is which deck it goes back into.

### The summary strip

{{fig:card:MON-02|margin|The Ash Drake's strip: H, S, A, P, Y, then the element mark.}}

Across the top of a card is a row of lettered boxes, the letter first and the figure after it. Each figure is the most that number can ever be. Where the player board has a track with that letter, the strip is where you read the number to set the token; where it has none, the number is printed, used, and never walked.

| Letter | Means | Counted on |
| --- | --- | --- |
| H | Health — a vehicle's hull | the H track |
| S | Strength — what you swing with in a battle | the S track |
| B | Burden — the kilograms a figure can still take on | the B track |
| C | Charisma — added to a roll to befriend a monster | the C track; it does not walk |
| F | Hunger — a meal is owed every round; a missed one raises it | the F track |
| T | Thirst — rises where there is no water | the T track |
| P | Pace, in hexes of easy ground | the P track |
| M | Mana | the M track |
| I | Wisdom — what a task card tests | the I track; drink lowers it until you sleep |
| L | Level — how far a hero has come | the L track; the record sheet keeps it between games |
| W | Wear — how worn a thing is | the wear ladder beside its kit slot on the items board |
| K | Capacity — what a container still holds: arrows, draughts, meals | the capacity ladder beside its kit slot on the items board |
| A | Armour — a monster's hide, added to its battle total | nowhere; it does not change |
| Y | Mana yield — the most a slain monster gives up | nowhere; a ceiling on the purple die |
| CG | Cargo — the kilograms a vehicle's hold carries, set in tonnes (t, 1,000 kg) when it is a thousand or more | nowhere; the cargo itself sits in the kit slots |
| {{rules.currency.symbol}} | Coin — a figure's starting purse, or what a thing is worth | nowhere; coin is counted in coin |
| KG | Kilograms — what a thing weighs | nowhere; it comes off the B track when the thing is picked up |
| BP, RD, LG, J, G | A building's build points, minimum rounds, lodging, jobs, goods stored (in kilograms, set in tonnes from a thousand) | nowhere; a building walks nothing |
| V | Victory points — what a building scores the round it is finished | the V columns of the player board that owns it, added once |

| Deck | Strip |
| --- | --- |
| Characters | H, S, B, C, F, T, P, M, {{rules.currency.symbol}} — a starting value for every track, then coin |
| Monsters | the same nine, then A, Y and the element's mark |
| Vehicles | the same nine, then CG |
| Talismans | M, {{rules.currency.symbol}}, KG |
| Items, Weapons, Armour | W, then K where the thing holds something, {{rules.currency.symbol}}, KG |
| Tools | W, {{rules.currency.symbol}} |
| Modifications | {{rules.currency.symbol}}, KG — an enchantment prints M, the mana to bind it, and its element's mark |
| Spells | M, the mana to cast it, and its element's mark |
| Buildings | BP and RD, then LG, J, G and V where the building has them |
| Events, Quests, Tasks, Campaign | No strip: everything the card does is in its text |

{{fig:card:CHR-04,card:VEH-02,card:TAL-03,card:TOL-01,card:BLD-36|Five decks, five strips: a character, a vehicle, a talisman, a tool, a building.}}

A figure's strip is two rows, and every box in it but M is a starting value: set the board's markers left to right along it. M is the most the mana track may ever hold, and the marker itself starts at 0. Some boxes print 0 — Hunger and Thirst start at nothing, and Level is 0 on a hero's first road. A monster or a vehicle prints Charisma 0, and a vehicle prints Strength 0. Only a character prints I and L: they are a career's, and a monster or a vehicle has none. An element mark is one of four: ![fire](../art/icons/element-fire.svg) fire, ![earth](../art/icons/element-earth.svg) earth, ![water](../art/icons/element-water.svg) water, ![air](../art/icons/element-air.svg) air.

### The decks and their backs

Each deck has its own back: the deck's name, turned so it reads either way up, with a motif in a roundel at the centre. The word is the identification; the ink and the motif are how you tell a face-down stack from across the table.

| Deck | Code | Motif | Ink |
| --- | --- | --- | --- |
| Characters | CHR | rivet | ochre |
| Vehicles | VEH | wheel | slate |
| Monsters | MON | eye | oxide |
| Talismans | TAL | rayed | bruise |
| Modifications | MOD | wheel | verdigris |
| Spells | SPL | rayed | bruise |
| Events | EVT | rivet | oxide |
| Quests | QST | compass | ochre |
| Campaign | CAM | rayed | verdigris |
| Items | ITM | rivet | slate |
| Weapons | WPN | blade | oxide |
| Armour | ARM | mail | slate |
| Tools | TOL | socket | verdigris |
| Buildings | BLD | bond | oxide |
| Plants | PLT | leaf | verdigris |

Talismans and spells share a back apart from the word; read the word. The campaign deck is the one deck never shuffled: it is read in order, a card a chapter. Every card in every deck is printed in full in Annex II.

## The player board

{{fig:board:player|wide|The player board: the card in play, ten tracks, the V columns of the score, the round and the road.}}

One A4 sheet per player, every one identical. Print one more than there are players — the spare is the **encounter board** — and one for every vehicle anyone expects to have on the road at once. On it:

- **IN PLAY**, top left: a recess for the card this board is running — a character, a monster or a vehicle.
- **Ten tracks** up the middle, H, S, B, C, F, T, P, M, I and L, about the card in the recess.
- **The V columns**, top right: the score, one digit a column from 0 to 9, read left to right as one number, ones on the right. How to score is in [The game](01-the-game.md).
- **SCORE AT ONCE**, **ON THE ROAD** and **A CAREER**, under the V columns: what scores, what a meal and a draught do, and what a level costs, printed from the rules.
- **THE ROUND** under the card in play — the six phases in order — and under it **IN A FIGHT**, the battle sum. Turn order passes to the left.

Whatever the card in play has in play — a weapon, a suit, a lantern, a tool, a talisman; on a vehicle's board, its cargo and modifications — lies on an **items board** beside it: a second sheet of {{itemboard.slots[id=kit].count}} kit slots, with a **wear ladder and a capacity ladder**, W and K, against each slot for the thing lying in it. Print one per player and one per vehicle.

Every track and ladder runs from {{components.board.track.from}} to {{components.board.track.to}}, numbered from the bottom, every fifth rung ruled heavier. That is the game's ceiling: nothing a token walks ever runs past it. The score is the one number that is not a track: it is digits, and a digit runs 0 to 9. A {{components.tokens.bar.diameterMm}} mm **bar** walks each column and each V column; a {{components.tokens.pip.diameterMm}} mm **pip** walks each wear ladder.

| Track | Set from | Walks | At zero |
| --- | --- | --- | --- |
| H Health | the H box | Down as the figure is hurt; up under medical aid only — sleep mends nothing. A hull walks the same column, down as damaged and up as repaired | Carried to the nearest settlement, everything it carried lost. A vehicle is wrecked and spills its cargo on the hex |
| S Strength | the S box | Down a rung for every night without a camp; all of it back after one night's sleep. It is for battle only | No fighting |
| B Burden | the B box: kilograms | Down by the mass of everything picked up, worn or wielded and by the purse; up as things are put down or spent | Full: nothing more can be taken up |
| C Charisma | the C box | It does not walk; it is added to a roll to befriend a monster | Nobody takes your side: nothing is added |
| F Hunger | the F box, 0 | Up {{rules.upkeep.hunger.risePerRound}} a round, more in cold country, and down {{rules.upkeep.hunger.eased.perMeal}} for each meal eaten, so one meal a round holds it; back to 0 in a town of your own | At the top of the track, {{abs:rules.upkeep.hunger.atLimit.health}} health lost every round |
| T Thirst | the T box, 0 | Up {{rules.upkeep.thirst.risePerRound}} a round where there is no water, more in a desert; back to 0 in a settlement or by fresh water; down as a draught is drunk | At the top of the track, {{abs:rules.upkeep.thirst.atLimit.health}} health lost every round |
| P Pace | the P box, every round | Down by each hex's cost | The leg is over: roll for discovery where you stopped |
| M Mana | 0, the bottom rung | Up as a slain monster yields mana, down as spells are cast. The most it may hold is the M on the character plus the M of every talisman in a slot | Empty |
| I Wisdom | the I box, plus any rise on your record sheet | It does not walk, except that each draught of drink takes a rung off until you next sleep | Drunk: you do nothing more that round |
| L Level | 0, or the level on your record sheet | Up a rung when your deeds pay for the next level; never down | A first road |
| V Score, one column a digit | 0 in every column | Up the moment a point is scored; a column past 9 takes ten off and puts the column to its left up one. Never down | Nothing scored yet |
| W Wear, one per slot on the items board | the W box of the card in that slot, when the card goes in | Down a rung every time the thing is used; up as it is mended | Worn out: discard the card and clear the ladder |
| K Capacity, one per slot on the items board | the K box of the card in that slot, when the card goes in | Down a rung every time something is taken out of it; up as it is filled again, never above the K box | Empty: it does nothing until it is filled |

Which uses cost wear, and what mends health, strength and gear, are in [Effort and jobs](05-effort-and-jobs.md), [The map and travel](08-the-map-and-travel.md), [Monsters and battle](12-battle.md) and [Heroes, vehicles and gear](14-heroes-vehicles-and-gear.md).

One number deliberately has no track. **Armour**: a monster prints its own in the A box; a character's is whatever gear is in the kit slots. Either way it is added to a battle total and never walked.

### The encounter board

{{fig:card:MON-06|margin|The Gravel Wyrm dealt face up; H, S, P and M set from its strip, A left where it is.}}

When a discovery roll turns up a monster or a stranger, the spare board runs it:

1. Deal the card face up into the IN PLAY recess.
2. Set H, S, P and M from its strip, exactly as a player sets their own. A does not move; Y is not set anywhere.
3. Set its V columns to its bounty: its strength plus its health, as its strip prints them, times {{pts:score.monster.per}}. Every wound it deals to anybody puts its V columns up {{pts:score.monster.perWound}}, and whoever slays it scores what they read.
4. The player to the left of whoever drew it runs it, as a player who is not a person.
5. When the encounter ends, put the card away as the outcome says and take the tokens off, the V columns back to 0. Nothing is written down.

How an encounter plays out is in [Discovery and encounters](11-discovery.md) and [Monsters and battle](12-battle.md).

### A vehicle's board

{{fig:plate:vehicle-veh-03,plate:modification-compound-boiler|Old Smoke on a board of its own; the boiler lies in a kit slot on its items board.}}

A vehicle in play is dealt a board of its own and run the same way: its card in the recess, its hull on the H track, its cargo and modifications on an items board beside it, in the {{itemboard.slots[id=kit].count}} kit slots. {{score.vehicle}} CG on the card is how many kilograms the hold carries, and there is no token for it — the cargo is what is in the slots. At zero hull the vehicle is wrecked. See [Heroes, vehicles and gear](14-heroes-vehicles-and-gear.md).

## Dice

**Effort dice.** Every worker rolls one die a round and the pips are hours. Most workers roll a {{rules.effort.dieDefault}}; the ladder a die can step up or down is {{rules.effort.dieLadder}}. See [Effort and jobs](05-effort-and-jobs.md).

**The five coloured dice**, six-sided, one set for the whole table:

| Die | Colour | How many | What it does |
| --- | --- | --- | --- |
| Demand | blue | {{pricing.dice.sets[id=demand].count}} | Added: how badly the town wants the good. In a fight, your own dice |
| Supply | red | {{pricing.dice.sets[id=supply].count}} | Subtracted: how much turned up, and the most the board will sell this round. In a fight, the other side's dice |
| Volatility | green | {{pricing.dice.sets[id=volatility].count}} | Read on the market board's strip: {{pricing.volatility.steps[0].label}}, {{pricing.volatility.steps[1].label}} or {{pricing.volatility.steps[2].label}} |
| Spoil | ochre | {{pricing.dice.sets[id=spoil].count}} | Rolled at the end of every round against each perishable stack you hold; the spoil strip says how many you discard |
| Mana | purple | {{arcana.manaDie.count}} | Rolled once when a monster dies; you take the lesser of its Y and the roll |

Blue is what you want and red is what stands in your way, everywhere: a market is demand less supply and a battle is your total less theirs, with the same two colours. One player rolls the market for the whole ledger; every player rolls the spoil die for their own goods. Besides these, a **{{discovery.die}}** is rolled when a leg ends ([Discovery and encounters](11-discovery.md)) and a **{{rules.exploration.depositRevealDie}}** for a survey ([The map and travel](08-the-map-and-travel.md)).

## The market board and the depletion sheet

{{fig:board:market|wide|The market board: the roll across its head, four kinds of goods beneath.}}

The **market board** is one A4 sheet for the whole table. Nothing stands on it and it records no price: it says how a price moves. Across its head is THE ROLL — a key to the dice, the three-cell volatility strip, and the seven-cell swing ruler that turns the net of a roll into how many places a price steps. Under it are FOUR KINDS OF GOODS, a panel per kind with its mark and a worked example, and along the foot THE MARKET, the trading rules. Every commodity is exactly one of the four, and the mark is engraved in the corner of its token:

| Mark | Kind | On the swing |
| --- | --- | --- |
| ![staple](../art/icons/pricing-staple.svg) | Staple | Adds nothing; the dice are the whole story |
| ![perishable](../art/icons/pricing-perish.svg) | Perishable | Adds nothing, but every stack still held at the end of a round faces the spoil die |
| ![finite](../art/icons/pricing-deplete.svg) | Finite | Adds the lowest number still visible on its depletion grid |
| ![sought](../art/icons/pricing-hype.svg) | Sought | Adds the move it made last round, read off the ledger |

{{fig:board:depletion|wide|The depletion sheet; a pip covers a cell for every unit burnt, never traded.}}

The **depletion sheet** is a page of identical grids, one per finite commodity in play. A grid is {{pricing.depletion.per}} cells wide and runs from a row of noughts down to a row of {{pricing.depletion.top}}, under a hexagonal seat the commodity's own token stands in all game. Every time a unit of it is burnt — never when it is traded — a pip goes on the lowest uncovered cell, and it is never lifted off. The lowest number you can still see is what that commodity adds; a fresh grid reads 0. Print a fresh sheet every game. The procedure is in [Trade and the market](09-trade-and-the-market.md).

## The price ledger

{{fig:board:ledger|half|The ledger: five seated columns and the game column, a row a round, hollow figures and a move box.}}

The ledger is the only place a price lives: one A4 portrait sheet per town whose market you are trading in, printed fresh each game. Five columns run across it, each headed by a hexagonal seat — a column is not the grain column until the grain token stands in it — and a sixth, printed GAME (wild animals), that is never a market; a row runs down it for every round, 1 to {{rules.victory.gameLengthRounds}}. Each cell is three hollow seven-segment figures and a small move box.

1. Fill the figure's segments in pencil. Leave leading zeros blank: a price of 8 is a blank, a blank and an 8.
2. When the price changes, rule a line through the figure in the row above and fill the new one in this round's row.
3. Write the move in the box: how many places the price stepped, {{pricing.sought.from}} to +{{pricing.sought.to}}, or a dash if it held. A dash says the roll happened; an empty box says somebody forgot the column.

The one un-struck figure in a column is the price now. The four kind-of-good marks are printed along the foot as a key. A town trading more than five commodities takes a second sheet.

The **game column** is the town's game (the wild animals it may hunt), kept the same way ([Commodities, recipes and buildings](06-the-economy.md)):

1. At setup, write the town's starting game from Annex I, *Game*, in the START box at its head, and half of it, rounded up, in BREEDING STOCK.
2. Tick the move box once for every head of game (wild animals) taken this round.
3. In the Market phase, fill in the count: the figure above, less this round's ticks, and one more if the Production Tick grew it back. Strike the figure above through.

The one un-struck figure in the game column is the game now. A hunt is made only while that figure, less this round's ticks, stands above BREEDING STOCK.

## Mini-maps

{{fig:board:minimap-forest|wide|A forest hex opened out: the town card's pocket and the notes top and bottom left, the field of cells, and the town's three tracks on the right.}}

Some moments need more board than one hex — a battle, a settlement growing into a town. A **mini-map** is one hex of the world opened out: an A4 sheet per terrain, a hexagon of cells {{components.minimap.cellsPerSide}} to a side in that terrain's colour and mark. Each cell is exactly a world-map hex, so a figure, a route bar or a building tile moves between the two as it is. Play happens inside the sheet and the result is carried back to the big map.

A mini-map is a hard board, made the way the player board is: the printed sheet with a laser-cut frame laid over it, and nothing on it is written on. On it:

- **TOWN CARD,** top left: a pocket for the card that says which settlement this is — its town card or port card ([Trade and the market](09-trade-and-the-market.md)), with its name, its rank, what it starts with and what is cheap and dear there.
- **The notes,** under the card: the sheet's terrain and code, and how the tracks rise and fall, printed from the rules.
- **The field,** in the middle. What is built on it is the building tiles standing on its cells.
- **Three tracks** on the right, each from 0 at the bottom, walked by a marker in the notches beside its numbers as a player board's are. **U, UNREST,** runs 0 to {{rules.population.starvation.unrestCeiling}}, with the notch at {{rules.population.starvation.unrestToRiot}} filled for the riot and the notch at {{rules.population.starvation.workerLeavesAt}} for a worker leaving; unrest never goes past the top. **10 and 1** are the population, tens and units, each 0 to 9: read the two markers left to right as one number, the town's mouths — every worker, specialist and soldier living in it, and your hero when at home. Move them whenever a piece comes into the town or leaves it.

How unrest rises and clears is in [People, food and unrest](07-people.md).

**Your own town** takes the blank YOUR TOWN card in its pocket, one for each player. Write the town's name in the notes window. Set the two population tracks to your people's starting workers — humans {{peoples.peoples[id=human].startingWorkers}}, dwarves {{peoples.peoples[id=dwarf].startingWorkers}}, elves {{peoples.peoples[id=elf].startingWorkers}}, halflings {{peoples.peoples[id=halfling].startingWorkers}}, orcs {{peoples.peoples[id=orc].startingWorkers}} — and unrest at {{ports.start.unrest}}. A printed settlement's figures come from its rank instead, and its card says them.

## Building tiles

{{fig:tile:hut,tile:farm,tile:granary,tile:manor|One to four cells: a hut, a farm and its yard, a granary, a manor and its grounds.}}

A building tile is what you put down when you build. Its **face** is the finished building in colour, its name in a solid band along the lower-left edge. Its **back** is the same picture without the colour and the same name in a hollow band: the site pegged out, or a field sown. Lay a tile back up the round work starts and turn it over when the effort is paid — for a field, when the crop has stood its maturation rounds. A tile carries no number; the building's numbers are on its card, which you keep as well as the tile.

A tile is one to four cells, and a cell is a world-map hex, so it sits on the map or a mini-map without trimming. There is one shape per size, and the upper-left cell of each is the one you are told to place:

| Cells | Shape | Stands for |
| --- | --- | --- |
| 1 | single hex | A building with nothing outside it: a hut, a shop, a well, a tower |
| 2 | pair, two along a row | A building and its yard: a farm steading, a smithy with its stack |
| 3 | triad, three touching | A works: a granary, a tannery's pits and racks, a quarry, a harbour |
| 4 | rhombus, two rows of two | An estate: a manor and its grounds, a pasture and its fence, a steelworks |

A **field** is its own one-cell tile laid beside the farm, touching the farm or another of its fields, up to the farm's field slots. Road, rail and bridge are not tiles; they are the route bars above. Which building takes which tile is in Annex I, *Buildings*; every tile is pictured in Annex II.

## Tokens and coin

- **Commodity tokens** — {{components.tokens.commodity.acrossFlatsMm}} mm flat-topped hexagons carrying the family's mark and hatch, and the kind-of-good mark small in the corner. Never a number. One stands in a ledger seat to name a column, and one in a depletion seat to name a grid.
- **Coin** — round, in three sizes for {{components.tokens.coin.denominations[0].value}}, {{components.tokens.coin.denominations[1].value}} and {{components.tokens.coin.denominations[2].value}}, stamped with the figure and the mark {{rules.currency.symbol}}. Coin has weight, {{rules.carrying.coin.perKg}} to the kilogram, on the same scales as everything else a figure carries.
- **Bars** — the discs that walk the column tracks and the V columns, one for each on every player board.
- **Pips** — one walks each wear ladder and comes off when the thing is finished with; one covers each depletion cell and never comes off. A pip means one use of one thing has been spent, an axe or a coal seam alike. There is no reserve: running out of pips is running out of seam.
- **Workers, specialists and soldiers** — meeples, a specialist a different shape from a worker. Workers and specialists live in a town and roll effort there; a soldier fights, escorts and garrisons, and moves as a figure does.
- **The round marker, turn-order markers and the first-player token.**
