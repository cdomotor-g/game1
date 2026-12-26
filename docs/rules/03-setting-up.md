# Setting up

Free play is set up in three passes. The table lays out a board and the shared sheets; each player chooses a people, takes a character, founds a town and sets a hero on a player board; then every deck is shuffled. Nothing but each town's starting game (wild animals) is written on a ledger until the first Market phase. A campaign begins with the same setup and then follows its own chapter, [Quests and campaigns](15-quests-and-campaigns.md).

{{fig:plate:character-chr-04,plate:tile-hut,plate:item-bag,plate:tile-well|frieze}}

## The table

{{fig:board:market,board:depletion,board:ledger|The shared sheets laid out fresh: market board, depletion sheet, a ledger with every seat empty but the arcane herb's.}}

{{fig:map:earth-mediterranean|wide|The Mediterranean and its printed settlements, belonging to nobody.}}

1. **Choose a board and lay it out.** Any board will do in free play. The first is *The Mediterranean*: the real sea from Iberia to Anatolia and from the Alps to the Sahara, carrying {{count:maps.[id=earth-mediterranean].settlements}} printed settlements — Rome the seat, cities round the coast, a few towns, and villages at the desert oases, most of them harbours. Printed settlements belong to nobody. They are where you rest, hire, shop and sell; what each rank offers is in [The map and travel](08-the-map-and-travel.md) and [Trade and the market](09-trade-and-the-market.md).
2. **Read the ground off the board.** On a drawn map every hex's terrain is printed in its colour and marks, named in the board's key; where a board prints a letter in the corner of a hex, the letter is the ruling. Nothing on a drawn map is face down except the deposit tokens, below. A table playing on loose hex tiles instead deals every tile beyond the starting clusters face down; a prospector flips them, as chapter 08 describes.
3. **Lay the market board where everyone can read it,** with a fresh depletion sheet beside it. Nothing ever stands on the market board. The depletion sheet takes pips that are never lifted off, so it is printed new for every game.
4. **Lay a price ledger for each town.** A ledger names no commodity: a column belongs to a good only once its token stands in the seat at the head of that column. Leave every seat empty for now but one: stand the arcane herb token in the first seat, because every market sells arcane herbs ([Mana, talismans, spells and potions](13-magic.md)). Its last column is the town's game (wild animals): write the town's starting game from Annex I, *Game*, and its breeding stock in the two boxes at its head. Ledgers are written on, so use fresh sheets and keep a spare.
5. **Put the dice in the middle.** The market dice are two blue, two red, one green, one ochre and one purple. The effort dice are a d6 for every worker at the table and a d8 for every orc worker, with a shared d4, d8, d10 and d12 for anything that steps a die up or down. Keep a d6 for surveys and a d20 for discovery.
6. **Sort the tokens:** commodity tokens by kind, coin by size, bars and pips, route tokens by player colour, and the building tiles by building.

## Each player

Take these steps in order. Each one reads off the step before it.

### Choose a people

{{fig:plate:people-human,plate:people-dwarf,plate:people-elf,plate:people-halfling|Humans, dwarves, elves and halflings; the orc's plate is not yet drawn.}}

Your people decides how many workers you start with and what die each of them rolls, and its traits apply to every worker and figure of yours for the whole game. The full trait list is in Annex I, *Peoples, traits and professions*; the two numbers you need now are here.

| People | Starting workers | Effort die |
| --- | --- | --- |
| Humans | {{peoples.peoples[id=human].startingWorkers}} | {{peoples.peoples[id=human].effortDie}} |
| Dwarves | {{peoples.peoples[id=dwarf].startingWorkers}} | {{peoples.peoples[id=dwarf].effortDie}} |
| Elves | {{peoples.peoples[id=elf].startingWorkers}} | {{peoples.peoples[id=elf].effortDie}} |
| Halflings | {{peoples.peoples[id=halfling].startingWorkers}} | {{peoples.peoples[id=halfling].effortDie}} |
| Orcs | {{peoples.peoples[id=orc].startingWorkers}} | {{peoples.peoples[id=orc].effortDie}} |

Take that many worker pieces in your colour, your route tokens, and four bars and four pips for your board.

### Take a character

{{fig:plate:character-chr-01,plate:item-travelling-cloak,plate:character-chr-05,plate:item-war-axe,plate:character-chr-08|Corin Vale with his cloak, Ruk with his war axe, Old Mother Keswick.}}

Deal one card from the character deck, or pick one; the table decides which way before anyone looks. Every card in the deck is playable in free play, including the cast a campaign brought with it. The card gives your hero a name, a face, a calling, their traits and a summary strip across the top: **H** health, **S** strength, **B** the kilograms your hero can take on, **C** charisma, **F** hunger, **T** thirst, **P** pace, **M** mana held in the body, **I** wisdom, **L** level and **{{rules.currency.symbol}}** coin. Set a marker on each track to the figure in its box, left to right.

Some characters are dealt an item with the card — Corin Vale's travelling cloak, Ruk's war axe, Old Mother Keswick's bone charm. Find it in the items, weapons or talismans deck and take it now. Then shuffle the rest of the character deck and set it aside face down: strangers met on the road are dealt from it.

Every hero is also dealt a **{{items.items[id=talisman-bone-charm].name}}** from the talismans deck into a kit slot, unless their card already names one or holds {{items.items[id=talisman-bone-charm].manaCapacity}} mana or more in the body. It holds {{items.items[id=talisman-bone-charm].manaCapacity}} mana, so a hero can keep two dawns' mana overnight for a spell. A hero who sells, loses or swaps it plays on without it.

### Choose your starting kit

{{fig:card:ITM-02,card:WPN-01,card:ARM-01,card:TOL-03|A lantern, a sword, a leather jerkin and a pick: one choice from each of the four decks.}}

You may also start with **a kit of your choosing**: one card from each of {{count:rules.heroes.startingKit.decks}} decks — the items deck, the weapons deck, the armour deck and the tools deck. Any card in the deck will do, and you may leave any of the four untaken. The starting-kit sheet shows every card on offer, with its picture and what it does, so the table can choose without turning the decks over.

1. **Choose in turn order,** from the first seat clockwise. Each player takes all their picks before the next player begins.
2. **A card somebody has taken is gone.** The box holds one of each card, so a player after them chooses another.
3. **Your picks may be worth no more than {{rules.heroes.startingKit.valueCap}} coin together,** counting the worth the starting-kit sheet prints for each card. Coin left under that figure is not paid out.
4. **An item, a weapon or a piece of armour** goes in a kit slot when you set your player board, below. A hero has {{itemboard.slots[id=kit].count}} kit slots and its B track counts what is in them; what does not fit stays in your town's stockpile, and your hero takes it up whenever they are home.
5. **A tool** is your town's, like the axe and shovel it starts with: lay it in a kit slot on your items board if one is free, else keep it beside the board, and put its pip on the ladder at its **W**.

### Take your coin

{{fig:card:CHR-01|margin|Corin Vale's card; the coin box in the strip is the purse you take.}}

Take coin equal to the **{{rules.currency.symbol}}** box on your card. Corin Vale starts with {{characters.characters[id=corin-vale].startingGold}}, Tilly Goodbarrel with {{characters.characters[id=tilly-goodbarrel].startingGold}}, Old Mother Keswick with {{characters.characters[id=mother-keswick].startingGold}}. That box stands in for the {{rules.currency.startingAmount}} coin a town begins with when no hero is in play. Coin is one pool: it lies in your town until your hero carries it out, and from then on it weighs like everything else on their back — see [Heroes, vehicles and gear](14-heroes-vehicles-and-gear.md).

### Set your player board

{{fig:board:player|wide|The board set: card in the recess, every marker set from the strip, mana at nought.}}

Take a player board. Every board is identical; who is sitting behind it is printed on the card in the recess.

1. Lay the character card in the IN PLAY recess.
2. **H** — put a bar on the health track at the figure in the H box.
3. **S** — put a bar on the strength track at the figure in the S box.
4. **B** — put a bar on the burden track at the kilograms in the B box. It walks down as you pick things up.
5. **C** — put a bar on the charisma track at the figure in the C box. It stays there.
6. **F** and **T** — put a bar on the hunger and thirst tracks at the figure in each box, 0 on every card. Hunger climbs every round; thirst climbs where there is no water.
7. **P** — put a bar on the pace track at the figure in the P box. It goes back there every round, and each hex entered takes its cost off.
8. **M** — put a bar on the mana track at 0. Nobody starts holding mana; it is won from slain monsters and from some quests. The M box on your card, plus the M box of every talisman in a kit slot, is the most the track may ever climb to.
9. **I** and **L** — put a bar on the wisdom track at the I box, and on the level track at 0. A hero who has played before sets these from their character record sheet instead — see below.
10. **V** — put a bar at 0 on every V column. Your score starts at nothing.
11. Take an items board and lay any card dealt with your character, and any card you chose for your starting kit, in a kit slot on it. What does not fit waits in your town's stockpile. If it has a **W** box, put a pip on the wear ladder beside that slot at the W figure — the travelling cloak's is {{items.items[id=travelling-cloak].wear}}, the war axe's {{items.items[id=war-axe].wear}}. A potion has no W box and takes no pip; a talisman never wears.

Deal yourself **{{tasks.hand}} task card** and keep it face down beside your board. Nobody else needs to know what it asks.

### A hero who has played before

{{fig:board:record|margin|The character record sheet: what a hero carries from one game to the next.}}

If you bring a **character record sheet**, the hero on it is the same hero as last time. Take their card as usual, then:

1. Put the **L** marker at the level on the sheet.
2. Add every rise the sheet shows to its box: health, strength, wisdom, charisma or burden. Set those markers from the raised figures.
3. Put the **R** marker at the number of milestones the sheet shows passed — one for every {{rules.level.milestones.every}} levels.
4. Everything else starts fresh, from the card: coin, kit, health, hunger, thirst. A hero carries home what they are, never what they own.

A table may agree to start everybody at level 0 for a game; then nobody's sheet is written on. The whole of it is in [A hero's career](16-a-heros-career.md).

Print one board more than there are players and leave it empty. That is the encounter board: a monster or a stranger turned up by a discovery roll is dealt onto it and run like a player, as [Discovery and encounters](11-discovery.md) describes. A vehicle in play is dealt a board of its own too; nobody starts with one.

### Found your town

{{fig:plate:tool-axe|margin|The axe from the tools deck; its W figure sets the pip on the ladder.}}

{{fig:plate:tile-town-hall|margin|The town hall stands face up with its solid band; nothing is owed for it.}}

1. **Choose a start hex.** It must be marked **G** or **F**, and at least three hexes from any other player's starting cluster. Your starting cluster is that hex and two hexes touching it.
2. **Stand your town hall on the start hex,** face up — the finished picture, with the solid name band — and a hut with it. Both are already built; no materials and no build points are owed for them.
3. **Put your workers in the town.**
4. **Put the starting stock in the stockpile:** {{rules.population.startingStock.logs}} logs, {{rules.population.startingStock.grain}} grain, {{rules.population.startingStock.water}} water, {{rules.population.startingStock.barrel}} barrel and {{rules.population.startingStock.sack}} sacks. The grain is there to feed two or three workers until a first harvest comes in, and it is meant to be spent; the sacks are the packaging a first porter needs, so a town can send a trader before it has a weaver or a market. A dwarf town also starts with {{peoples.peoples[id=dwarf].startingStock.lumber}} lumber and {{peoples.peoples[id=dwarf].startingStock.ironware}} ironware, the makings of a first mine that a new town cannot make for itself. It all fits inside the {{kg:rules.storage.stockpileFreeKgPerTown}} every town has plus the town hall's {{kg:buildings.buildings[id=town-hall].storage}}.
5. **Take an axe and a shovel from the tools deck.** A tool is a card with a W box like anything else. Lay each in a kit slot on your items board and put a pip on the ladder beside it: {{tools.tools[id=axe].baseWear}} for the axe, {{tools.tools[id=shovel].baseWear}} for the shovel.
6. **Stand your hero figure on the town hall's hex.** It is the only figure you start with. Prospectors, merchants and soldiers are bought during play — see [The map and travel](08-the-map-and-travel.md).

## The deposits

{{fig:plate:tile-clay-pit,plate:tile-sand-pit,plate:tile-mine,plate:tile-oil-derrick|What is built over a deposit once surveyed: clay pit, sand pit, mine, derrick.}}

A deposit is a source under a hex, never a commodity. Its tokens go down face down at setup and stay hidden until a prospector surveys the hex — the survey is in [The map and travel](08-the-map-and-travel.md). The tokens of one kind are not all the same: two coal seams are two different prospects, and a survey tells you which one you found. There are {{count:deposits.deposits}} kinds.

| Deposit | Tokens |
| --- | --- |
| Clay Bed | {{count:deposits.deposits[id=clay-bed].tokenYields}} |
| Sand Bar | {{count:deposits.deposits[id=sand-bar].tokenYields}} |
| Peat Bog | {{count:deposits.deposits[id=peat-bog].tokenYields}} |
| Coal Seam | {{count:deposits.deposits[id=coal-seam].tokenYields}} |
| Iron Deposit | {{count:deposits.deposits[id=iron-deposit].tokenYields}} |
| Copper Deposit | {{count:deposits.deposits[id=copper-deposit].tokenYields}} |
| Gold Deposit | {{count:deposits.deposits[id=gold-deposit].tokenYields}} |
| Gem Vein | {{count:deposits.deposits[id=gem-vein].tokenYields}} |
| Salt Dome | {{count:deposits.deposits[id=salt-dome].tokenYields}} |
| Mana Vein | {{count:deposits.deposits[id=mana-vein].tokenYields}} |
| Oil Field | {{count:deposits.deposits[id=oil-field].tokenYields}} |

Each kind hides only under certain ground; which terrains hold which deposit is in Annex I, *Terrain*. A deposit you reveal is not yours: it belongs to whoever builds on it first.

> **Open.** On a drawn map three things are not yet settled: how far a starting town must stand from a printed settlement; which hexes take deposit tokens, and how many; and how a token stays hidden on a hex with no tile to slide it under. Until they are, agree a method at the table before anyone looks — tokens face down, on land hexes whose terrain can hold that kind, and well mixed, so that nobody knows which figure lies where.

## The decks

{{fig:card:EVT-01,card:WPN-01,card:ARM-03,card:SPL-02,card:VEH-01|Shuffled and stacked face down: events, weapons, armour, spells, vehicles.}}

1. **Shuffle each of these and stack it face down:** events, quests, monsters, items, weapons, armour, talismans, spells, vehicles, modifications and tools — what is left of each once everyone has chosen a starting kit — and the characters left over after everyone has chosen. The event deck is {{events.deck.totalCards}} cards. Nobody is dealt one; the first is turned in the Events phase of round 1, and nobody starts with a quest or a vehicle either.
2. **Lay the buildings deck face up where everyone can reach it.** It is a reference, one card for every building, and is never shuffled or dealt.
3. **Sort the plants deck into its piles** and stack each face down ([Plants](18-plants.md)). A table that wants a shorter game may leave the plants in the box.
4. **Leave the campaign deck in the box.** It is read in order, and only in campaign mode.

## Prices at the start

{{fig:plate:tile-market|margin|A market; every good opens at its base value with nothing written.}}

1. **Every good begins at its base value.** A commodity's six prices are printed as one row of six figures in Annex I, *The market and every price*, at ×{{rules.market.priceBands}} of its base value; the base value is the third figure of the row. No price is filled in on any ledger at setup. Until the first Market phase every good trades at its base value, and the first roll steps from that figure into row 1.
2. **Sought goods start on nothing.** There is no move box above row 1, so the first round is played on the dice alone. The mark in a token's corner says which kind of good it is — ![staple](../art/icons/pricing-staple.svg) staple, ![perishable](../art/icons/pricing-perish.svg) perishable, ![finite](../art/icons/pricing-deplete.svg) finite, ![sought](../art/icons/pricing-hype.svg) sought — and each kind's rule is in [Trade and the market](09-trade-and-the-market.md).
3. **The board has stock in round 1.** The first time a commodity's token is stood in a ledger seat before the first Market phase, roll two red dice: that is how many units of it the board will sell until the market has been rolled.
4. **A fresh depletion grid reads 0.** Stand a finite good's token in the seat of an empty grid the first time a unit of it is burnt.

## Turn order and the first round

{{fig:plate:event-long-summer|margin|Round 1 opens on the Events phase and the first card is turned.}}

Turn order runs clockwise, and the first seat passes one player to the left at the end of every round, so over {{rules.victory.gameLengthRounds}} rounds everyone leads about equally. Put the round marker on 1 and begin with the Events phase — [The round](04-the-round.md).

> **Open.** How the first player is chosen is not decided. Until it is, choose one any way the table agrees and give them the first-player token.

## Setup at a glance

| | Ready when |
| --- | --- |
| Board | one, chosen by the table, printed settlements belonging to nobody |
| Shared sheets | market board, a fresh depletion sheet, a fresh ledger for every town, every seat empty but the arcane herb's, and its game (wild animals) written in |
| Dice | two blue, two red, one green, one ochre, one purple; a d6 per worker; the d4–d12 set; a d6 and a d20 |
| Each player | a people; a character and what came with it; the {{rules.currency.symbol}} box in coin; a board with H and S set, P and M at 0 and every V column at 0; an items board; a town hall and a hut on a G or F hex; workers; a blank YOUR TOWN card in the pocket of a mini-map; {{rules.population.startingStock.logs}} logs, {{rules.population.startingStock.grain}} grain, {{rules.population.startingStock.water}} water, {{rules.population.startingStock.barrel}} barrel, {{rules.population.startingStock.sack}} sacks; an axe and a shovel; one hero figure |
| Spare | one empty player board for encounters |
| Deposits | every token face down and hidden |
| Decks | every deck shuffled, except the buildings deck (reference, face up) and the campaign deck (in the box); the plants in one pile for each part of the world |
| Prices | base value everywhere, nothing written |
| Round | marker on 1, a first player chosen, Events phase first |
