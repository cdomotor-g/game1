# Commodities, recipes and buildings

Everything you make, move or sell is a commodity; every way of spending effort is a recipe; and a recipe runs at a site, which is usually a building. This chapter says what those three things are and what each one asks of you. How many hours a job costs you, and what a tool does to it, is in [Effort and jobs](05-effort-and-jobs.md); what a good fetches is in [Trade and the market](09-trade-and-the-market.md).

{{fig:plate:tile-sawmill,plate:tile-steelworks,plate:tile-mine,plate:item-coil-of-rope,plate:tile-farm|frieze}}

## Commodities

A commodity is a good you can hold in a stockpile, load on a cart, sell at a market or lose to a thief. There are {{count:commodities.commodities}} of them, in {{count:commodities.categories}} families. Effort is not a commodity: it cannot be kept, carried or sold. Neither is a tool or an item, which you own one at a time and which wear out. Every commodity is listed with its numbers in Annex I, *Commodities*.

| Family | What it is |
| --- | --- |
| Raw | Pulled straight out of the land: logs, stone, clay, ore, salt, water |
| Fuel | Burned to drive furnaces and kilns: coal, peat, charcoal, crude oil |
| Material | Processed stock other things are made from: lumber, brick, metal, glass, rope, leather |
| Textile | Fibre, yarn and cloth, and raw hide |
| Food | Counts towards the Feeding phase |
| Drink | Counts as food, and most drinks lift a worker's effort as well |
| Livestock | Living animals. They breed, they eat, and they yield |
| Container | Barrels, crates and sacks. A liquid needs a barrel |
| Luxury | Light, high value, and scores at the end of the game |
| Arcane | Herbs, roots, lichen and mana crystal: what potions and enchantments are made of |
| Manufactured | Finished goods of several materials: ironware and parchment |

{{fig:plate:tile-warehouse|margin|A commodity is whatever a warehouse will hold and a thief will take.}}

An event card that shoves a family shoves every commodity in it.

### Weight

Every weight in the game is in **kilograms**, and there is only one scale: a unit of a commodity, an item on a figure's back, a coin, a stockpile's room, a cart's hold and a figure's Burden are all kilograms, and they add together. Every commodity's unit has a weight, printed in Annex I, *Commodities*. A few to learn, because they decide what is worth carrying:

- **Heavy:** a load of logs, stone, clay, sand, any ore, coal or peat is {{kg:commodities.commodities[id=logs].massKg}}; a barrel of ale, mead or wine {{kg:commodities.commodities[id=ale].massKg}}; a head of cattle {{kg:commodities.commodities[id=cattle].massKg}} and a horse {{kg:commodities.commodities[id=horse].massKg}}.
- **Middling:** a sack of grain or flour is {{kg:commodities.commodities[id=grain].massKg}}, an ingot of steel {{kg:commodities.commodities[id=steel].massKg}}, a bolt of cloth {{kg:commodities.commodities[id=cloth].massKg}}.
- **Light:** a chest of spices is {{kg:commodities.commodities[id=spices].massKg}}, a case of jewellery {{kg:commodities.commodities[id=jewellery].massKg}}, a pouch of gems {{kg:commodities.commodities[id=gems].massKg}}, and the arcane goods {{kg:commodities.commodities[id=mana-crystal].massKg}} to {{kg:commodities.commodities[id=arcane-herb].massKg}}.

A coin weighs {{rules.currency.massKgEach}} kg, {{rules.carrying.coin.perKg}} to the kilogram, wherever it is carried: see [Heroes, vehicles and gear](14-heroes-vehicles-and-gear.md).

### Value

{{fig:plate:talisman-tal-05|margin|Gems and jewellery: the most value for the least weight, so the thing worth shipping.}}

Every commodity has a **base value** in coin ({{rules.currency.symbol}}), and the price a town pays is that value stepped along its price row: see [Trade and the market](09-trade-and-the-market.md). Value for its weight is what a stockpile or a cart is really carrying. A load of logs is worth {{commodities.commodities[id=logs].baseValue}} for {{kg:commodities.commodities[id=logs].massKg}}; a case of jewellery is worth {{commodities.commodities[id=jewellery].baseValue}} for {{kg:commodities.commodities[id=jewellery].massKg}}. Nobody ships raw logs across the map.

### Containers and animals

A liquid cannot be held without a **barrel**: water, milk, oil, ale, mead and wine all take one as an input, and the barrel comes back empty when the liquid is used. Crates and sacks are reusable in the same way and are what cargo travels in: see *Moving goods* in [Trade and the market](09-trade-and-the-market.md). **Livestock** lives in a pasture, breeds there, and can be sheared, milked or butchered; buy your first animal at a market.

### The four kinds of good

{{fig:board:market|half|The market board's rules sheet, one panel per kind of good.}}

Every commodity is one of four kinds, and the mark in the corner of its token says which. A ![staple](../art/icons/pricing-staple.svg) **staple** adds nothing to the market roll: its price is the dice and nothing else, and more than half the goods in the game are staples. A ![perishable](../art/icons/pricing-perish.svg) **perishable** adds nothing either, but every stack of it you are still holding at the end of a round faces the spoil die. A ![finite](../art/icons/pricing-deplete.svg) **finite** good gets dearer every time a unit of it is burnt, and never cheaper again. A ![sought](../art/icons/pricing-hype.svg) **sought** good adds whatever move its price made last round, and so chases its own price. The whole rule for each is in [Trade and the market](09-trade-and-the-market.md).

## Tiers and chains

Almost nothing in the game is made in one step. Logs become lumber at a sawmill; lumber and ironware become barrels at a carpenter's; ore and fuel become pig iron at a smelter, and pig iron and hot fuel become steel at a steelworks. A commodity's **tier** is how deep that chain runs behind one unit of it: a good pulled straight from the land is tier 0, and every step of processing adds one, counting the fuel a furnace burns as a step. The dependency spine of the whole game is short:

- Quarry, clay pit and lumber camp give the stone, clay and logs that a sawmill and a brickworks turn into the lumber and brick every later building is made of.
- Lumber feeds the blacksmith, which forges ironware and every tool, and the carpenter's shop, which makes ploughs, looms, barrels and crates.
- A mine gives ore, a smelter turns it into pig iron, a steelworks turns that into steel, and steel is the only road to rail.
- Gold and gems, smelted and cut, become jewellery at a blacksmith: the densest value in the game.

{{fig:flow:steelworks|half|The steelworks: pig iron and hot fuel in, tier-three steel out, walk left for the ore.}}

Three goods sit at the top of the tree and are marked **tier three**: steel, fine cloth and jewellery. Every unit of them counts towards your industry score, and so does the depth of your longest completed chain: see [The game](01-the-game.md). Every chain is drawn out, one diagram per building, in Annex I, *The flows of work*: find the thing you want on the right of a diagram and walk left until every input is something you can gather.

## Recipes

A recipe is one job you can allocate a worker to. Every recipe has the same shape: a **site** where it runs, usually a **tool**, a number of **effort hours**, and the commodities that go in and come out. There are {{count:recipes.recipes}} of them, and everything a worker can be told to do is one, including construction work, which pays out in build-points instead of goods. One run of a recipe is a batch; you pay all of it and receive all of it, and the hours, worker slots and legality of a batch are in [Effort and jobs](05-effort-and-jobs.md).

The recipes fall into nine categories: extraction, agriculture, husbandry, processing, crafting, brewing, arcane, civic and works. Civic jobs are trade, training and logistics, and they cost effort like any other job; works are construction and infrastructure labour.

### Where a job runs

A recipe names one of six kinds of site:

- **A building**, finished, in a town you own. Most recipes.
- **Bare ground** of a named terrain: felling in a forest, cutting peat on a marsh or tundra, hunting on any hex with game (wild animals).
- **A deposit**, revealed, under the mine or derrick built on it.
- **Waterside**: a land hex beside water. Angling for fish needs nothing built at all.
- **A construction site**, for building work.
- **A figure** on the map: a prospector surveys and plans routes wherever it stands.

**Game (wild animals) is counted.** Every town keeps one count of its game (the wild animals it may hunt), in the game column of its price ledger. It starts at the figure for the town's region in Annex I, *Game*: each of the {{count:wildlife.regions}} regions of the Mediterranean board has three kinds that make up its game, and a fourth kind kept wild, which is never hunted and never counted. Half the starting figure, rounded up, is the town's **breeding stock**, and it is never hunted:

- A hunt takes one head of game (wild animals), and only while the count stands above the breeding stock. When it does not, the game is let be.
- Every head taken brings home its meat and its hide.
- In every Production Tick the count grows back by {{wildlife.fairTake.regrowPerRound}}, never past its starting figure.

> **Open.** Only the regions of the Mediterranean board have a figure for their game (wild animals) yet. A town on any other board hunts uncounted until its board's regions are given one.

**Animals can be caught alive.** {{count:husbandry.kinds}} kinds of wild animal can be taken alive instead of dead, and each becomes a kind of livestock once it is tame. A deer, a gazelle and a kind kept wild are never caught. Horses and cattle gone wild are a **feral herd**: counted apart from the town's game, never hunted, only caught.

1. **Catch.** *Lasso an Animal* ({{recipes.recipes[id=lasso-animal].effortHours}} hours, a lasso, at a town with a pasture) ropes one animal. *Muster a Herd* ({{recipes.recipes[id=muster-herd].effortHours}} hours, a lasso and a horse to ride) drives a herd. Roll two BLUE dice for you against two RED dice and the kind's wildness, and take the red from the blue; a town that keeps a dog adds {{husbandry.catch.dog.adds}} to the blue. Nought or better and it is held; worse and it is away, the hours spent and the lasso worn. A muster brings in one head, and one more for every point the roll is over nought, never more than the kind's largest herd, than stands above its breeding stock, or than the pasture has room for. A catch takes only from above the breeding stock, as a hunt does.
2. **New stock.** An animal caught is **new stock** in the pasture. In every Feeding phase, after the town has eaten, each head of new stock eats {{husbandry.tame.fodder[commodity=grain].qty}} grain and is one night tamer; one the stockpile cannot feed breaks out that night and goes back to the wild. *Gentle the New Stock* ({{recipes.recipes[id=gentle-stock].effortHours}} hour at the pasture, once a round) makes every head of new stock {{husbandry.tame.gentle.adds}} night tamer at once. A head tamed for its kind's nights is livestock like any other.
3. **Room.** Every animal in a pasture takes a place: each head of livestock (a coop of chickens is one), each head of new stock, each animal on the rope on its way there, and the young a Graze Livestock is still raising. Every pasture a town owns adds its own room. Nothing is caught or bred past it. A head bought at a market is never refused, but a town that buys past its room breeds nothing until it has room again.

| Wild kind | Becomes | Wildness | Nights to tame |
| --- | --- | --- | --- |
| Mouflon | Sheep | {{husbandry.kinds[id=mouflon].wildness}} | {{husbandry.kinds[id=mouflon].tameNights}} |
| Wild boar | Pig | {{husbandry.kinds[id=wild-boar].wildness}} | {{husbandry.kinds[id=wild-boar].tameNights}} |
| Feral horse | Horse | {{husbandry.kinds[id=feral-horse].wildness}} | {{husbandry.kinds[id=feral-horse].tameNights}} |
| Feral cattle | Cattle | {{husbandry.kinds[id=feral-cattle].wildness}} | {{husbandry.kinds[id=feral-cattle].tameNights}} |

**Two kinds of livestock work rather than yield.** A **donkey** is the pack animal: led beside a porter it carries {{kg:transport.modes[id=porter].upgrade.addsKg}} of its own, and it costs much less than a horse and breeds on half the grain. A **dog** is the herder's: while your town keeps one, every catch it makes alive adds {{husbandry.catch.dog.adds}} to the blue dice. A hero's own dog does the same while it is at home, and the two together add no more than one. Neither is ridden, milked or shorn, and like any head each takes a place in the pasture.

Keep a head's nights fed on its livestock token laid face down in its pasture slot with a pip for each night, turned face up when it is tame, and keep a feral herd's count beside the game column. The herder's code says what a player is held to by hand, as the hunter's code does for a hunt.

A few recipes take either of two sites: felling timber runs on a forest hex or at a lumber camp, and drawing water runs at a well, on a marsh, or beside fresh water.

### Tools and specialists

If a recipe names a tool, a worker without one cannot run it. Some recipes name a tool as a bonus instead: a plough halves the hours of sowing, and a scythe doubles a harvest. Some name a **specialist**: fine cloth takes a trained weaver, jewellery and tools take a smith, garments a tailor, potions an alchemist, brokering a merchant and nursing a healer. Training is in [People, food and unrest](07-people.md).

{{fig:plate:character-chr-06|margin|A healer is a specialist; nursing runs only with one present and fed.}}

You can always work with your hands. Gathering deadwood, foraging, and angling for fish with a line need no building; gathering field stone and cutting peat need only a shovel; and hewing timber with an axe gives you lumber before you own a saw. These are slow, and they are the way back for a player who has lost everything.

### Variants

Some jobs take different inputs for different results, and you choose which when you allocate. Spinning takes wool, flax or cotton; butchery takes cattle, a pig, a sheep or chickens; grazing breeds whichever animal you put in; serving drinks pours ale, mead or wine. A furnace recipe names a **fuel bundle** rather than a fuel, and you pay any one option in it: the bundles are in [Effort and jobs](05-effort-and-jobs.md).

### Things that take time

Some recipes pay out later. A sown crop sits on one of a farm's {{buildings.buildings[id=farm].fieldSlots}} field slots with a growth track, and is harvested by a second job when the track runs out. Livestock breeds in a pasture: one head and a sack of grain become two head after {{recipes.recipes[id=graze-livestock].maturationRounds}} rounds, chickens become three, a horse takes two sacks, and a dog is bred on a crate of meat instead of grain. Wine sits in its barrel for {{recipes.recipes[id=make-wine].maturationRounds}} rounds before it can be sold or drunk; sold early, it fetches half. An orchard and a vineyard, once built, crop every round without re-sowing.

| Crop | Sow | Grows | Harvest |
| --- | --- | --- | --- |
| Grain | {{recipes.recipes[id=sow-grain].effortHours}} h and {{recipes.recipes[id=sow-grain].inputs[0].qty}} grain as seed | {{recipes.recipes[id=sow-grain].maturationRounds}} rounds | {{recipes.recipes[id=harvest-grain].effortHours}} h for {{recipes.recipes[id=harvest-grain].outputs[0].qty}} grain |
| Vegetables | {{recipes.recipes[id=sow-vegetables].effortHours}} h and {{recipes.recipes[id=sow-vegetables].inputs[0].qty}} vegetables | {{recipes.recipes[id=sow-vegetables].maturationRounds}} rounds | {{recipes.recipes[id=harvest-vegetables].effortHours}} h for {{recipes.recipes[id=harvest-vegetables].outputs[0].qty}} vegetables |
| Flax | {{recipes.recipes[id=sow-flax].effortHours}} h and {{recipes.recipes[id=sow-flax].inputs[0].qty}} flax | {{recipes.recipes[id=sow-flax].maturationRounds}} rounds | {{recipes.recipes[id=harvest-flax].effortHours}} h for {{recipes.recipes[id=harvest-flax].outputs[0].qty}} flax |
| Cotton (warm ground only) | {{recipes.recipes[id=sow-cotton].effortHours}} h and {{recipes.recipes[id=sow-cotton].inputs[0].qty}} cotton | {{recipes.recipes[id=sow-cotton].maturationRounds}} rounds | {{recipes.recipes[id=harvest-cotton].effortHours}} h for {{recipes.recipes[id=harvest-cotton].outputs[0].qty}} cotton |
| Hops | {{recipes.recipes[id=sow-hops].effortHours}} h and {{recipes.recipes[id=sow-hops].inputs[0].qty}} hops | {{recipes.recipes[id=sow-hops].maturationRounds}} rounds | {{recipes.recipes[id=harvest-hops].effortHours}} h for {{recipes.recipes[id=harvest-hops].outputs[0].qty}} hops |

{{fig:plate:tile-orchard|margin|An orchard, once built, crops every round without re-sowing.}}

A plough halves the sowing hours; a scythe doubles the harvest. Tending an orchard gives {{recipes.recipes[id=tend-orchard].outputs[0].qty}} apples, one more if an apiary stands on the next hex; a vineyard gives {{recipes.recipes[id=harvest-grapes].outputs[0].qty}} grapes; an apiary gives {{recipes.recipes[id=collect-honey].outputs[0].qty}} honey.

### Jobs that roll a die

Two recipes roll instead of paying out a fixed amount. **Forage** needs no tool and no building: roll a die on the forage table for berries, mushrooms, vegetables or, on a 6, an arcane herb; a forest or a marsh adds 1, an elf adds 1, and tundra or desert takes 2 off. **Survey** is below.

### Jobs that do something

Some recipes make nothing and do something instead. At a blacksmith a smith forges any tool, paying its own craft cost, and anyone with a hammer repairs one; a tailor sews garments and an alchemist brews potions the same way, each paying the item's listed inputs. Minding a market, brokering a trade and loading cargo are in [Trade and the market](09-trade-and-the-market.md); training a specialist and serving drinks against unrest are in [People, food and unrest](07-people.md); tending the sick is in [Events](10-events.md).

## What the ground offers

Bare ground is a site in its own right. Each terrain carries one or more features, and a feature says which jobs run there with nothing built. The terrain letter codes are in [On the table](02-on-the-table.md) and in Annex I, *Terrain*.

| Feature | Where | What it allows |
| --- | --- | --- |
| Dense trees | F | A wood of {{terrain.terrains[id=forest].treeTokens}} tree tokens. Felling removes a grown tree; the trees left standing seed saplings, and when the last goes, the hex becomes grassland. See *Woods* below |
| Scattered trees | G | Two tree tokens |
| Exposed stone | H, M | A quarry may be built here |
| Fresh water | B, and any hex beside a river or lake | Draw water without a well |
| Fishing ground | R, L, S, O | A dock on the land beside it nets fish; a line from the bank catches half as much with nothing built |
| Game (wild animals) | F, H, M, T | Hunting, while the town's game stands above its breeding stock |
| Herbs | F, M, B | Arcane herbs may be harvested |
| Reeds | B, R, L | Count as flax for rope-making, at 1 per 2 hours |
| Sand | D | A sand pit may be built here |
| Salt flat | D | Salt may be raked with a shovel, 1 per 2 hours, no mine needed |
| Caves | H, M | A discovery roll here can reveal a cave mouth: see [Discovery and encounters](11-discovery.md) |

{{fig:terrain:forest,terrain:grassland,terrain:hills,terrain:marsh,terrain:desert|The letters the feature table names: F, G, H, B and D.}}

### Woods

A forest hex is a **wood**: {{terrain.terrains[id=forest].treeTokens}} tree tokens, each a grown tree on one face and a **sapling** on the other. A wood grows back by itself, as long as enough of it is left standing.

- **Felling** takes one grown tree off a wood and pays its logs. A sapling is never felled.
- **Seeding.** In the Production Tick, every wood puts one sapling, face up, on an empty place in it for every {{flora.woods.seedTrees}} grown trees still standing there. A wood never holds more than its {{terrain.terrains[id=forest].treeTokens}} tokens, grown and saplings together, and a wood with fewer than {{flora.woods.seedTrees}} grown trees seeds nothing.
- **Growing.** A sapling turns over into a grown tree once it has stood as many Production Ticks as its climate takes, in the table below.
- **The last tree.** Take the last token off a wood and its hex is {{flora.woods.becomes}} for good. Nothing seeds bare ground. The one way back is to plant a tree you hold the card of ([Plants](18-plants.md)).
- **Clearing** a forest with an axe is a job of its own: it takes every token off one wood at once, saplings too, pays its logs, and makes the hex {{flora.woods.becomes}} for good.

So a wood felled no faster than it seeds lasts the whole game, a wood felled down to one tree stands still, and a wood felled to its last tree is gone. Fell a little from several woods rather than all of one.

A wood's climate is read off the latitude printed round the board at its hex, north or south alike. A mountain hex, and any place more than {{flora.montane.fromM}} m up, counts one climate colder, and one more for every {{flora.montane.stepM}} m above that.

| Climate | Latitude up to | Production Ticks a sapling takes |
| --- | --- | --- |
| {{flora.zones[id=tropical].name}} | {{flora.zones[id=tropical].maxLat}}° | {{flora.zones[id=tropical].saplingRounds}} |
| {{flora.zones[id=warm].name}} | {{flora.zones[id=warm].maxLat}}° | {{flora.zones[id=warm].saplingRounds}} |
| {{flora.zones[id=temperate].name}} | {{flora.zones[id=temperate].maxLat}}° | {{flora.zones[id=temperate].saplingRounds}} |
| {{flora.zones[id=boreal].name}} | {{flora.zones[id=boreal].maxLat}}° | {{flora.zones[id=boreal].saplingRounds}} |
| {{flora.zones[id=polar].name}} | {{flora.zones[id=polar].maxLat}}° | No tree grows |

On a board with no latitude round it, every wood is {{flora.zones[id=temperate].name}}.

### Weeds

Ground nobody tends grows **weeds**. A town keeps its weeds as tokens beside its town hall, from none to {{flora.weeds.max}}.

- **When nobody tends it.** At the end of the round, a town whose player made no move of their own that day gains {{flora.weeds.perUntendedDay}} weed. A town that played its standing orders still gains it; somebody has to be there.
- **When they spread.** A town that already has {{flora.weeds.spreadFrom}} or more weeds gains one more at the end of every round, whoever was at the table.
- **Grazing.** Then every pasture the town owns takes {{flora.weeds.grazedPerPasture}} off.
- **What they cost.** Every harvest the town reaps pays {{flora.weeds.harvestLossPerWeed}} fewer of each thing it gives for every weed, but never fewer than one.
- **Pulling them.** *Pull Weeds* is a job of {{recipes.recipes[id=pull-weeds].effortHours}} hour that runs anywhere in the town, needs no tool, and takes {{flora.weeds.pullPerJob}} weeds off; a worker with a scythe takes twice as many. It may be written into standing orders.
- **Plants.** A shrub planted as a hedge keeps weeds off, and a plant run wild brings them ([Plants](18-plants.md)).

## Deposits and surveys

{{fig:plate:tile-oil-derrick|margin|An oil field yields nothing until a derrick stands on it and hours are spent.}}

A deposit is a source hidden under a hex: a coal seam, an iron deposit, a gem vein. It is not a commodity and never enters a stockpile. It is a place that yields one when the right building stands on it and somebody spends the hours. Deposits are face-down tokens laid under the map at setup ([Setting up](03-setting-up.md)), and each one carries its own **yield**: the number of units it holds before it is worked out. Two coal seams are not the same prospect, and what a survey tells you is which one you found.

| Deposit | Yields | Hides under | Worked by | Tokens, richest first |
| --- | --- | --- | --- | --- |
| Clay bed | clay | G, F, B | clay pit | {{deposits.deposits[id=clay-bed].tokenYields}} |
| Sand bar | sand | — | sand pit | {{deposits.deposits[id=sand-bar].tokenYields}} |
| Peat bog | peat | B, T | a shovel, nothing built | {{deposits.deposits[id=peat-bog].tokenYields}} |
| Coal seam | coal | G, H, M, T | mine | {{deposits.deposits[id=coal-seam].tokenYields}} |
| Iron deposit | iron ore | G, F, H, M, T | mine | {{deposits.deposits[id=iron-deposit].tokenYields}} |
| Copper deposit | copper ore | H, M | mine | {{deposits.deposits[id=copper-deposit].tokenYields}} |
| Gold deposit | gold ore | G, H, M | mine | {{deposits.deposits[id=gold-deposit].tokenYields}} |
| Gem vein | gems | H, M, D | mine | {{deposits.deposits[id=gem-vein].tokenYields}} |
| Salt dome | salt | G, D | mine | {{deposits.deposits[id=salt-dome].tokenYields}} |
| Mana vein | mana crystal | F, H, M | mine | {{deposits.deposits[id=mana-vein].tokenYields}} |
| Oil field | crude oil | G, B, T, D | oil derrick | {{deposits.deposits[id=oil-field].tokenYields}} |

### Surveying

A prospector entering a face-down hex turns it over, and that reveals the terrain at once. What is under it takes a survey: a job run by a prospector figure carrying a surveyor's kit, for {{recipes.recipes[id=survey-deposit].effortHours}} hour, on the hex it stands on.

1. Roll one die. Add 1 on hills or mountain, add 1 if the prospector is a dwarf, and add 2 if a trace tile lies on the hex.
2. On a 1 or 2 the ground is bad: no deposit is revealed.
3. On a 3 you find traces: you may survey this hex again next round at +1.
4. On a 4 or 5, turn the hex's deposit token face up, if it has one.
5. On a 6, turn it face up and it starts with 2 more yield than it prints.

A trace tile is placed by a discovery roll ([Discovery and encounters](11-discovery.md)) and stays until the deposit is found or ruled out. A deposit you reveal is not yours: it belongs to whoever builds on it first.

> **Open.** Every deposit also carries a survey difficulty, from {{deposits.deposits[id=clay-bed].surveyDifficulty}} for a clay bed to {{deposits.deposits[id=mana-vein].surveyDifficulty}} for a mana vein, and whether that number replaces the 4 in step 4 for that deposit is not yet settled. Until it is, play the table above as written.

### Working a deposit

A mine goes on a revealed mineral deposit and an oil derrick on a revealed oil field, one building per deposit, and what it produces is whatever lies under it. Every mining job draws units off the deposit: {{recipes.recipes[id=mine-coal].depletesDeposit}} per batch of coal, iron ore, copper ore or salt, and {{recipes.recipes[id=mine-gold-ore].depletesDeposit}} per batch of gold ore, gems, mana crystal or oil. When the total drawn reaches the token's yield, the deposit is exhausted: turn the token over, and the mine runs no more jobs. A clay pit digs its bed without drawing it down. Dwarves cut mana crystal an hour faster, and elves will not work a mana vein at all.

> **Open.** A peat bog and a sand bar are dealt as deposit tokens, but cutting peat and digging sand need no deposit and draw none down, so finding one changes nothing yet. Until that is settled, treat one as a sign of good ground and nothing more.

{{fig:flow:mine|third|The mine's jobs; every batch draws units off the deposit beneath it.}}

Drawing a finite good out of the ground is not what makes it dearer; burning it is. Each unit of coal, ore or any other finite good that a furnace consumes puts a pip on that good's depletion grid, and the pip never comes off: see [Trade and the market](09-trade-and-the-market.md).

## Buildings

{{fig:tile:hut,tile:quarry,tile:smelter,tile:warehouse,tile:town-hall,tile:barracks|Six of the eight categories as hex counters; the ladder, not the building, sets their size.}}

A building stands on a hex, costs commodities to raise, takes build-points of work and a minimum number of rounds to finish, and then is a site where recipes run. There are {{count:buildings.buildings}}, in eight categories. Costs, build-points and how construction is paid for are in [Effort and jobs](05-effort-and-jobs.md); every building's numbers are in Annex I, *Buildings*, and its full card in Annex II.

| Category | What it does |
| --- | --- |
| Housing | Brings workers into a town |
| Extraction | Sits on a feature or a deposit and pulls raw goods out of it |
| Production | Turns commodities into other commodities |
| Storage | Adds room, in kilograms, to a town's stockpile |
| Civic | Trade, order and the machinery of a town |
| Military | Raising, housing and hiding behind soldiers |
| Arcane | Where the strange work happens |
| Infrastructure | Built onto hexes and water crossings rather than into a town |

### What a building needs

- **A town.** Every building except an inn or a piece of infrastructure stands in a town, and a town begins with a town hall: one per town, and always the first thing placed.
- **Ground.** Most buildings name the terrain they will stand on; a building that names none goes on any land hex. Nothing is built on water, and no housing goes on a mountain. A quarry wants hills or mountain, a farm grassland, a lumber camp forest, a clay pit marsh or grassland, a sand pit desert.
- **Waterside.** A dock needs a land hex beside any water; a harbour needs one beside the sea. A sand pit may stand beside any water instead of on desert. Waterside is defined in [The map and travel](08-the-map-and-travel.md).
- **A deposit.** A clay pit stands on a revealed clay bed, a mine on any revealed mineral deposit, an oil derrick on a revealed oil field.
- **A building you already have.** A steelworks needs a smelter; a tailor needs a weaver's shed; a trading house needs a market; a harbour needs a dock; rail needs a steelworks and a rail depot needs rail. A winery must stand on or beside a vineyard.
- **The open road.** An inn alone may stand outside a town, on any hex carrying a road, rail or a route you have travelled, for {{buildings.buildings[id=inn].roadside.extraCost[0].qty}} extra lumber. It founds no town and stores nothing, and you may own {{buildings.buildings[id=inn].roadside.cap}} such inns.

### Housing

{{fig:plate:tile-brick-house|margin|Workers in a brick house ignore a cold snap; every one of them is a die a round.}}

A hut houses {{buildings.buildings[id=hut].housing}} worker, a timber house {{buildings.buildings[id=timber-house].housing}}, a brick house {{buildings.buildings[id=brick-house].housing}}, and a manor {{buildings.buildings[id=manor].housing}} workers and {{buildings.buildings[id=manor].specialistHousing}} specialist. Workers in a brick house ignore Cold Snap events. A manor scores {{buildings.buildings[id=manor].victoryPoints}} at the end of the game. Every worker is an effort die every round, which is why the first thing anyone builds is a hut.

### Extraction and production

Extraction buildings are where the land is worked: the lumber camp lets you fell on any forest hex within one, and stores {{kg:buildings.buildings[id=lumber-camp].storage}} of logs on site; the quarry, clay pit, sand pit, mine and derrick dig; the well draws water; the farm sows on its {{buildings.buildings[id=farm].fieldSlots}} field slots; the pasture holds {{buildings.buildings[id=pasture].livestockSlots}} head, counting new stock and young still being raised, and every pasture a town owns adds its own; the orchard, vineyard and apiary crop; and the dock nets fish. Production buildings turn one thing into another, and two of them work harder for where they stand: a sawmill on a waterside hex gives one extra lumber per batch, and a mill on hills or waterside gives extra flour. The steelworks only really works on coal. What each one takes and gives is in Annex I, *The flows of work*.

### Storage

A town holds {{kg:rules.storage.stockpileFreeKgPerTown}} of its own and {{kg:buildings.buildings[id=town-hall].storage}} more in its town hall. A warehouse adds {{kg:buildings.buildings[id=warehouse].storage}} for anything, and a granary {{kg:buildings.buildings[id=granary].storage}} for food and drink only, where a perishable stack reads the spoil die one row kinder. Both are what a thief looks for first. What happens above the cap is in [Effort and jobs](05-effort-and-jobs.md).

### Civic, military and arcane

{{fig:plate:tile-town-hall,plate:tile-barracks,plate:tile-alchemist,plate:tile-shrine|The machinery of a town: hall, barracks, alchemist and a shrine that re-rolls one die.}}

The market lets a town trade with the board; the trading house removes the spread for its owner and opens trade with other players; the guildhall trains one specialist a round; the inn serves drink against unrest, rests travellers and hires escorts; the infirmary tends the sick. The barracks turns fed workers into soldiers and holds {{buildings.buildings[id=barracks].garrison}} of them; the watchtower cancels one theft or raid event per game against its town and reveals the face-down hexes beside it; the palisade gives defenders an extra die: see [Monsters and battle](12-battle.md). The alchemist brews potions and needs an alembic ([Mana, talismans, spells and potions](13-magic.md)); the shrine lets you re-roll one effort die in its town each round and scores {{buildings.buildings[id=shrine].victoryPoints}}.

Four more each have one job, and each job is done once a round at most.

- **The lighthouse** stands on a hex with sea beside it. *Tend the Light* is {{recipes.recipes[id=tend-light].effortHours}} hour, and the lamp then burns through that night and the Events phase after it. While it burns, a boat of its owner's within {{buildings.buildings[id=lighthouse].light.hexes}} hexes sails on through the night with no lantern (*Night legs* in [The map and travel](08-the-map-and-travel.md)) and loses no cargo in Storms at Sea. With no keeper the lamp is out and does nothing.
- **The observatory** keeps a *Night Watch*, {{recipes.recipes[id=night-watch].effortHours}} hour: look at the top card of the event deck and put it back where it was.
- **The stables** have stalls for {{buildings.buildings[id=stables].stalls}} horses or donkeys, which take none of the pasture's room. *Swap the Team*, {{recipes.recipes[id=swap-team].effortHours}} hour, needs a horse or a donkey standing in the town, and gives one cart, caravan or rider that sets out from the town or passes through it that round {{buildings.buildings[id=stables].relay.addsPace}} more pace for the day.
- **The theatre** puts on a play: {{recipes.recipes[id=put-on-play].effortHours}} hours and {{recipes.recipes[id=put-on-play].inputs[0].qty}} cloth for the costumes, and all the unrest in the town is gone, except what an enslaved monster kept there holds up.

### Infrastructure

A road costs {{buildings.buildings[id=road].cost[0].qty}} stone and {{buildings.buildings[id=road].buildPoints}} build-points per hex, halves land movement through it and carries carts. Rail costs {{buildings.buildings[id=rail].cost[0].qty}} steel and {{buildings.buildings[id=rail].cost[1].qty}} lumber per hex, scores {{buildings.buildings[id=rail].victoryPointsPerTile}} per hex, and trains load only at a rail depot. Both are multiplied by the terrain they cross. A bridge carries either across one hex of shallow water; a harbour lets ships load and unload. What they cost to cross, and what they pay their owner, is in [The map and travel](08-the-map-and-travel.md).
