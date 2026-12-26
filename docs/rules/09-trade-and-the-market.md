# Trade and the market

A price is written on a ledger, moved once a round by dice, and read off a printed row of six figures. This chapter is the two ways to trade, how the Market phase fixes a price, what the four kinds of good do to it, who may deal with whom, and how goods are moved across the map.

{{fig:plate:event-piracy,plate:vehicle-veh-06,plate:tile-warehouse,plate:tile-dock|frieze}}

## Two kinds of trade

{{fig:plate:tile-market|margin|A market is yours once built; every printed settlement keeps one.}}

**With the board.** At your own market you may buy or sell a commodity at the price the ledger shows, paying the house cut: buying costs {{pct:rules.market.buySpread}} over the price and selling pays {{pct:rules.market.sellSpread}} under it. The board sells at most as many units of a commodity as this round's red dice rolled for it, first come first served through the Actions phase. When two or more players want more of a good than the board has left, they take it one unit at a time in turn order until each has had enough or it is gone. The board buys any quantity. Every place has one board and one ledger. A town trades with its own place's board only through a market of its own: a market a neighbour built at the place your towns share is theirs, and a town without one has no board to trade with. A trader, a hero or a merchant away from home trades at whatever market stands where they are, with the spread. Every printed settlement keeps one.

**With another player.** Any goods, any coin, any price the two of you agree, with no spread and no limit. Two players trade whenever they can reach each other — heroes or merchants standing in the same hex or settlement, or trading houses joined by a route, below. Nobody enforces a bargain but the table.

Trading is an action, taken in the Actions phase at the price everyone can already see. Nobody trades in the Market phase; that phase only fixes the price for next round.

## The price ledger

{{fig:board:ledger|half|The price ledger: a column a commodity, a row a round; the last unstruck figure is the price.}}

Every place with a market has a ledger, and it lies open on the table for everyone to read: one column per commodity, headed by that commodity's token, one row per round. The figure in the last row that has not been struck through is the price now. Every commodity's six possible prices are printed as one row in Annex I, *Every price in the game* — grain's row is 3 · 4 · 5 · 6 · 8 · 10 — and a price is always one of those six figures. A good that has no column on a ledger yet is read at the middle figure of its row. Nothing is ever multiplied at the table.

At setup every good stands on the middle figure of its row, its base value, and nothing is written. How the ledger is filled in, struck through and read is in [On the table](02-on-the-table.md).

## The Market phase

{{fig:board:market|wide|The market rules sheet: the swing ruler and one panel for each kind of good.}}

In the Market phase one player rolls for every column on every ledger in use. For each column:

1. **Roll** {{pricing.dice.sets[id=demand].count}} blue dice for demand, {{pricing.dice.sets[id=supply].count}} red for supply and {{pricing.dice.sets[id=volatility].count}} green for volatility.
2. **Add up the swing:** demand minus supply, plus what the green die says, plus what the kind of good adds.
3. **Find the net on the swing ruler** and step the price that many places along the commodity's printed row. A price at the top of its row told to go up stays where it is; the same at the foot.
4. **Write the new figure** in this round's row, strike last round's through, and write the move in the move box: how many places it stepped, or a dash if it held.

| Green die | Season | Adds |
| --- | --- | --- |
| 1–2 | Slack | {{pricing.volatility.steps[id=slack].label}} |
| 3–4 | Even | {{pricing.volatility.steps[id=even].label}} |
| 5–6 | Rough | {{pricing.volatility.steps[id=rough].label}} |

| Net | {{pricing.ruler.bins[id=crash].label}} | {{pricing.ruler.bins[id=slump].label}} | {{pricing.ruler.bins[id=soften].label}} | {{pricing.ruler.bins[id=hold].label}} | {{pricing.ruler.bins[id=firm].label}} | {{pricing.ruler.bins[id=rally].label}} | {{pricing.ruler.bins[id=spike].label}} |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Places | {{pricing.ruler.bins[id=crash].move}} | {{pricing.ruler.bins[id=slump].move}} | {{pricing.ruler.bins[id=soften].move}} | hold | +{{pricing.ruler.bins[id=firm].move}} | +{{pricing.ruler.bins[id=rally].move}} | +{{pricing.ruler.bins[id=spike].move}} |

The whole sum is addition, and the dice are the same two colours a battle uses: blue is what you want, red is what stands in your way. A commodity is not rolled for until its token stands in a ledger seat, and a town rolls only for the goods on its own ledger.

{{fig:plate:event-iron-shortage,plate:event-glut,plate:event-foreign-demand|Three cards that step a price along its row in the Events phase.}}

An event card that moves a price — an iron shortage, a glut, a festival — steps it along the row as the card says, in the Events phase, and the move goes in the move box like any other. A card that holds a price for some rounds keeps it there through the Market phases in between.

## The four kinds of good

Every commodity is exactly one of four kinds, and the mark in the corner of its token says which. Which commodity is which is in Annex I, *Commodities*.

### ![staple](../art/icons/pricing-staple.svg) Staple

{{fig:plate:tile-quarry|margin|Stone is a staple; the dice are the whole story.}}

Adds nothing. The dice are the whole story, and more than half the goods in the game are staples: stone, lumber, cloth, rope, ale, salted meat.

### ![perishable](../art/icons/pricing-perish.svg) Perishable

{{fig:plate:tile-granary|margin|A stack in a granary reads one row up the spoil strip.}}

Adds nothing to the swing either. Instead, at the end of every Feeding phase, every player rolls the ochre **spoil die** once for each stack of a perishable they hold — in a town, in a hold, in a pack — and discards what the strip says:

| Ochre | Keeps well | Keeps poorly |
| --- | --- | --- |
| 1–2 | {{pricing.spoil.steps[0].keepsWell}} | {{pricing.spoil.steps[0].keepsPoorly}} |
| 3–4 | {{pricing.spoil.steps[1].keepsWell}} | {{pricing.spoil.steps[1].keepsPoorly}} |
| 5–6 | {{pricing.spoil.steps[2].keepsWell}} | {{pricing.spoil.steps[2].keepsPoorly}} |

Bread, vegetables and apples keep well; milk, fish, meat, eggs, berries, mushrooms, grapes and moon blossom keep poorly — the *Commodities* table in Annex I says which column each reads. You cannot lose more than you hold. A stack in a **granary** reads one row up the strip: a 5 or a 6 costs what a 3 or a 4 costs, and a 1 or a 2 costs nothing. The board's own stock never spoils, and spoilage never touches a price.

### ![finite](../art/icons/pricing-deplete.svg) Finite

{{fig:board:depletion|half|The depletion sheet: a pip for every unit burnt, and the lowest figure showing is what the good adds.}}

Adds the lowest number still visible on its **depletion grid**. Stand the commodity's token in an empty grid's seat the first time a unit of it is burnt. Every time a unit is burnt — as fuel, as an input consumed by a recipe — the player who burnt it covers the lowest uncovered cell with a pip, in the Actions phase, as it happens. Pips never come off. Every {{pricing.depletion.per}} pips the grid reads {{pricing.depletion.step}} higher, up to {{pricing.depletion.top}}; a fresh grid reads 0. Trading a finite good moves it and covers nothing: only burning counts.

### ![sought](../art/icons/pricing-hype.svg) Sought

Adds the move it made last round: the figure in the move box on the row above, from {{pricing.sought.from}} to +{{pricing.sought.to}}. A dash adds nothing. Nothing has moved at setup, so the first round is played on the dice alone; a rise feeds a rise and a fall feeds a fall, and two quiet rounds bring it back to nothing.

## Who may trade with whom

{{fig:plate:tile-trading-house|margin|A trading house drops the spread for good and reaches along any built route.}}

- **A market** lets its own town, and any traveller from another place who stands there, buy from and sell to the board at the ledger price, with the spread. A town that shares the place does not trade through it.
- **A merchant figure** trades without the spread wherever it stands, and may deal with any player whose merchant or trading house is in or beside the same settlement.
- **A trading house** removes the spread for its owner in that town for good, and reaches any other player's trading house or merchant along a built route, at any distance. Broker a Trade is the job that does it, one hour at the trading house.
- **A merchant specialist**, trained at a trading house, may also broker a deal between two other players and take a tenth of the coin. A merchant wearing fine robes gets a tenth more on every sale.

## Port cards

{{fig:plate:port-venice|margin|A port card's picture is the map itself, cut around the harbour.}}

The Mediterranean board has a port card for each harbour on it and a **town card** for each settlement with no harbour, so every settlement on it has one. None of them is dealt or played. A port card lies beside the board and is read when a ship ties up; a town card stands in the pocket of a mini-map, top left, and says which settlement that sheet is ([On the table](02-on-the-table.md)). A card says:

- **What the place starts with.** When a printed settlement is first opened onto a mini-map, set its tracks from the card: its population by its rank — a village {{ports.start.populationByRank.village}}, a town {{ports.start.populationByRank.town}}, a city {{ports.start.populationByRank.city}}, a seat {{ports.start.populationByRank.seat}} — and unrest {{ports.start.unrest}}.
- **What already stands there.** A printed settlement that no player claims at the start is a **free town**: its buildings are already up, more of them the higher its rank, with a dock if it lies by the water, and a harbour as well from town rank. Every free town has a market, so a trader can trade there from the first round. Its buildings belong to nobody. They are not scored, nobody works them, and nobody builds on them. A free town opens two more by itself: a rail depot when an unbroken line of rail reaches it, and a harbour when a town that the sea joins it to finishes a harbour of its own.
- **The berth,** on a harbour's card only. What the quay charges a ship that lies at it. A port's rank gives a base figure; the berth starts on one of the six places along that base's printed row, and the card prints the figure it lands on. A quiet quay starts low on its row and a chokepoint at the top.
- **Cheap and dear.** The goods the place makes and sells for little, and the goods it lacks and pays well for. Each is a starting place along that commodity's own printed row, and the card prints the price at that place. They are where the price begins at this place; from the first Market phase the ledger owns it, and moves it as it moves any other.
- **A line about the place,** and the lanes and roads that start or end there.

The berth is paid in coin, once, when a ship arrives.

> **Open.** Whether the berth is charged once on arrival or again every round a ship lies in port is undecided, and so is what moves a berth after the game starts. The card prints it fixed. The options are listed with the port deck in the annex and none of them is a rule until a chapter adopts it.

## Shopping

{{fig:card:ITM-04,card:ITM-01,card:ITM-06,card:ITM-08|A roadside merchant's stock: item cards dealt face up at base value plus a tenth.}}

Items are bought from **merchants**, met on the road or visited in any settlement. Shuffle the items deck and the potions deck together and deal cards face up: that is the stock this visit, at base value plus a tenth.

| Where | Cards dealt |
| --- | --- |
| A merchant met on the road | {{rules.market.merchantStock.roadside}} |
| A village | {{rules.market.merchantStock.village}} |
| A town | {{rules.market.merchantStock.town}} |
| A city | {{rules.market.merchantStock.city}} |
| The seat | {{rules.market.merchantStock.seat}} |

Weapons, armour and talismans are dealt from their own decks the same way. Tools are bought at any settlement of town rank or better with a blacksmith: deal from the tools deck instead. A vehicle is bought where its kind is built — [Heroes, vehicles and gear](14-heroes-vehicles-and-gear.md).

## The bank

{{fig:board:market|wide|The interest ladder runs across the foot of the market sheet: a debt chit climbs one figure every Market phase.}}

A **bank** is a civic building, and its specialist is a **banker**. While your bank stands, you may do four things at it in the Actions phase, and none of them costs an hour:

- **Deposit** coin. Coin on deposit is not in your purse, so a card that takes coin, a heist, a robbery or a raid cannot touch it.
- **Draw out** any of it, back into your purse.
- **Borrow** a loan of {{rules.bank.loan}} coin. Take it from the bank, and put one of your **debt chits** on the first figure of the interest ladder. You have {{rules.bank.chitsEach}} debt chits, so you may owe that many loans at once and no more. The bank lends only before round {{events.deck.lateGame.round}}, the round the second event card starts, so every loan has time to be repaid.
- **Repay** a loan: pay the figure its chit stands on, and take the chit off the ladder.

**Write a Letter of Credit** is a job at the bank, one hour: a letter for coin on deposit, for a fee of {{rules.bank.letterFee}} coin, or nothing with a banker. Any other bank pays it out, and nothing on the road can take it.

**The ladder climbs.** In every Market phase, after the market is rolled, step every debt chit up one figure. The ladder is a loan at {{pct:rules.bank.ratePerRound}} a round, with the interest on the interest already worked out, so you read a figure and never work one out: {{rules.bank.ladder}}.

**The last Market phase calls every debt in.** In round {{rules.victory.gameLengthRounds}}'s Market phase, after the chits have stepped, every debt is called in. Pay the figure each chit stands on: first off your deposit, then from your purse, then by selling goods to the board at its buy price until it is paid. Nothing is scored for those sales, and no point is taken off. A debt still unpaid after that bars you from winning a tie.

## Moving goods

{{fig:plate:vehicle-veh-09,plate:vehicle-veh-14,plate:vehicle-veh-02,plate:vehicle-veh-16|Caravan, ship, train and airship; capacity is kilograms and reach is pace.}}

A commodity moves between towns as cargo, on a route, by one of ten modes. Capacity is kilograms: everything aboard counts, the goods, the coin and the trader's food, at its own weight. How far it goes is the mode's pace, spent on what each hex costs it, in [The map and travel](08-the-map-and-travel.md); a porter walks.

| Mode | Carries | Needs | Costs to buy | Eats a round |
| --- | --- | --- | --- | --- |
| Porter | {{kg:transport.modes[id=porter].capacity}} | a worker, gone for the whole journey; a donkey led carries {{kg:transport.modes[id=porter].upgrade.addsKg}} more | nothing | — |
| Cart | {{kg:transport.modes[id=cart].capacity}} | nothing; a horse hitched adds 1 pace | {{transport.modes[id=cart].buyCost}} | — |
| Caravan | {{kg:transport.modes[id=caravan].capacity}} | a road; two horses add 1 pace | {{transport.modes[id=caravan].buyCost}} | {{transport.modes[id=caravan].upkeep}} |
| Barge | {{kg:transport.modes[id=barge].capacity}} | a dock at both ends | {{transport.modes[id=barge].buyCost}} | {{transport.modes[id=barge].upkeep}} |
| Paddle steamer | {{kg:transport.modes[id=paddle-steamer].capacity}} | a dock where it loads, and any bank to unload; {{transport.modes[id=paddle-steamer].fuelPerTile[0].qty}} coal a hex | {{transport.modes[id=paddle-steamer].buyCost}} | {{transport.modes[id=paddle-steamer].upkeep}} |
| Ship | {{kg:transport.modes[id=ship].capacity}} | a harbour at both ends | {{transport.modes[id=ship].buyCost}} | {{transport.modes[id=ship].upkeep}} |
| Train | {{kg:transport.modes[id=train].capacity}} | a rail depot at both ends; {{transport.modes[id=train].fuelPerTile[0].qty}} coal a hex | {{transport.modes[id=train].buyCost}} | {{transport.modes[id=train].upkeep}} |
| Pump cart | {{kg:transport.modes[id=pump-cart].capacity}} | rail the whole way, and no depot | {{transport.modes[id=pump-cart].buyCost}} | — |
| Sled | {{kg:transport.modes[id=sled].capacity}} | nothing; the team eats 2 meat a round on the road | {{transport.modes[id=sled].buyCost}} | {{transport.modes[id=sled].upkeep}} |
| Airship | {{kg:transport.modes[id=airship].capacity}} | nothing; {{transport.modes[id=airship].fuelPerTile[0].qty}} charcoal a hex | {{transport.modes[id=airship].buyCost}} | {{transport.modes[id=airship].upkeep}} |

**A porter is for light, dear goods.** A sack of grain is {{kg:commodities.commodities[id=grain].massKg}}, so once a trader's own food and sacks are packed a porter brings home a sack or two at most. Grain, the food a hungry town most wants, needs a cart.

**Freight.** A market sells only what its supply roll put on the board, and a cart carries all of that. A dock, a harbour and a rail depot put more by. At a place with a market, each keeps extra tokens of every good that market trades, for a trader who came by its own vehicle:

| Loads at | Keeps of each good | For a trader who came by |
| --- | --- | --- |
| Dock | {{transport.freight.extra.dock}} | barge, paddle steamer or galley |
| Harbour | {{transport.freight.extra.harbour}} | ship or submarine |
| Rail depot | {{transport.freight.extra.rail-depot}} | train |

Freight sells at the board's price, and never moves it. A trader takes the freight first and the board's own goods after. Everybody who comes that way in the round shares it, and it fills again when the good is next rolled. Nobody else may buy it, the town it stands in included.

Upkeep is coin, paid each round the vehicle is in use, out of its town's purse. What the purse cannot pay is owed and settled as a toll is. A named vehicle card runs as its mode with its own hull and hold: [Heroes, vehicles and gear](14-heroes-vehicles-and-gear.md).

### Loading and routes

{{fig:flow:town-hall|third|Load Cargo is a job at the town hall, one hour plus the mode's own loading effort.}}

1. **Load Cargo** is a job at the town hall: one hour, plus the mode's own loading effort — {{transport.modes[id=porter].effortToLoad}} for a porter or a cart, {{transport.modes[id=caravan].effortToLoad}} for a caravan, {{transport.modes[id=ship].effortToLoad}} for a ship. The goods leave the stockpile and go on the vehicle's board, or on a cargo token for a mode with no card.
2. **Packaging goes with it.** Every mode needs crates or sacks from the stockpile — two sacks for a porter, two crates and two sacks for a cart, twelve crates for a ship; the full list is in Annex I, *Transport modes*. They travel with the cargo, weigh against the load like the cargo does, and come back with the empty vehicle.
3. **Choose a route.** A route starts and ends at a settlement, and every hex on it must be one the mode can cross. A road hex costs a cart or a caravan 1 whatever lies under it; a train or a pump cart needs rail on every hex, a caravan a road on every hex, and a boat water it can enter the whole way. A galley loads at a dock and a submarine at a harbour, and both ends need one. A paddle steamer loads at a dock and puts its cargo off on any bank, so only the town it sets out from needs one. A pump cart is lifted on and off the line, and needs no depot at either end. A route that meets water needs a bridge, or the cargo changes to a barge or a ship at a dock or a harbour.
4. **Move it a leg a round.** Cargo in transit is on the map for everyone to see, and can be robbed by event cards and raided by players. Where it ends a leg it rolls for discovery like any traveller.
5. **Arriving cargo goes into the destination's stockpile** at the Production Tick. If there is no room for it, it spoils.

{{fig:plate:event-caravan-robbery|margin|Cargo in transit is on the map for everyone, and cards rob it; an escort drops the risk to nothing.}}

**Fuel** for the whole journey, there and back, is packed before a train, a paddle steamer, an airship or a submarine sets out, and it weighs against the hold like the cargo.

An escort — a soldier, or a hireling from an inn — drops a cargo's theft risk to nothing, and eats every round of the journey. A porter is a worker, and it rolls no effort until it is home.

**A trader eats on the road.** A trader is one worker who leaves with cargo for another place. They eat nothing at home while away. They pack one grain for every {{transport.trader.daysPerMeal}} days of the road there and back, rounded up, and it counts against the hold like the cargo. Nothing more is needed to start home. A town sends its trader only if {{transport.trader.keepHome}} workers stay at home. At a place that is not their own, a trader buys and sells at the board with the spread; a merchant specialist, or a trading house of their own, does without it.

Coin is cargo too, and weighs the same everywhere: {{rules.carrying.coin.perKg}} to the kilogram, on a figure's back, in a trader's pack or in a strongbox on a wagon ([Heroes, vehicles and gear](14-heroes-vehicles-and-gear.md)). It counts against the hold with everything else, and it is stolen like anything else on the road.
