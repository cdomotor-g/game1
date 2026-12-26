# The map and travel

The world is a drawn map with a hexagonal grid over it, and everything that moves on it — a figure, a party, a cart, a ship — moves in legs. This chapter is the ground, what it costs to cross, what a road and a rail line do for you, and what a party spends by being out on it.

{{fig:plate:character-chr-01,plate:vehicle-veh-08,plate:item-travelling-cloak,plate:event-wolf-pack|frieze}}

## The ground

{{fig:map:earth-mediterranean|wide|The Mediterranean under its hex grid; each hex is one terrain, named in the key.}}

Every hex is one terrain, read off its colour and marks and the board's key. Where a board prints a terrain letter in a hex's corner, the letter is the ruling when the drawing straddles a line. The eleven terrains, their codes and what each one offers are in [On the table](02-on-the-table.md) and in Annex I, *Terrain*; each has a page in Annex II.

**Waterside.** A land hex with any water hex beside it is waterside. It is never printed; read it off the map when a rule asks for it. A dock goes on any waterside hex — a river bank, a lake rim and a sea shore all do. A harbour needs the sea beside it, and a dock already there.

**Fresh water** is a river, a lake, or a marsh, and any hex beside a river or a lake. Water can be drawn there without a well, and a town there ignores a Drought.

## Exploring

{{fig:plate:item-binoculars|margin|Binoculars in the party add 1 to the survey roll.}}

On a drawn map the whole country is in view from the first round. What is hidden is under it: the deposit tokens laid face down at setup ([Setting up](03-setting-up.md)). Finding one is a **survey**, and only a prospector can make one.

1. Stand a prospector on the hex. A survey is a job: {{recipes.recipes[id=survey-deposit].effortHours}} hour of the prospector's own effort, with a surveyor's kit.
2. Roll a {{rules.exploration.depositRevealDie}}. Add 1 on hills or mountain, 1 if the prospector is a dwarf, 2 if a trace tile lies on the hex, and 1 if the party carries binoculars.
3. On a 1 or 2 there is nothing here. On a 3, traces: survey the hex again next round at +1. On a 4 or 5, turn the hex's deposit token face up, if it has one. On a 6, turn it up and it starts with 2 more yield than it prints.

A revealed deposit belongs to nobody until somebody builds on it. Its yield is the number on the token; when that many units have been drawn, turn the token over and the mine on it is a shed. Which deposits hide under which ground, and how many units each holds, is in [Commodities, recipes and buildings](06-the-economy.md).

A table playing on loose hex tiles instead of a drawn map deals them face down, and a prospector entering one turns it up for {{rules.exploration.revealCost.effortHours}} hour; the deposit under it still needs a survey.

## Figures

{{fig:plate:character-chr-03,plate:character-chr-07,plate:character-chr-08,plate:character-chr-02|Heroes: the figure a character card belongs to, one a player, free at setup.}}

A figure is a piece that moves rather than works. Your **hero** is the figure your character card belongs to, one per player, free at setup. The other three are bought in the Actions phase at a town of yours and appear on its hex:

| Figure | Costs | Pace | Does |
| --- | --- | --- | --- |
| Prospector | {{transport.figures[id=prospector].cost}} coin | {{transport.figures[id=prospector].pace}} | Surveys deposits and plans routes; carries the surveyor's kit |
| Merchant | {{transport.figures[id=merchant].cost}} coin | {{transport.figures[id=merchant].pace}} | Trades without the spread wherever it stands, and reaches other players' merchants and trading houses |
| Soldier | {{transport.figures[id=soldier].cost}} coin | {{transport.figures[id=soldier].pace}} | Fights, escorts, garrisons; eats every round whether it fights or not |

Figures that travel together are a **party**, and a party moves as one on the pace of its slowest member. A vehicle carries figures as passengers where its card says so.

## Legs

{{fig:plate:vehicle-veh-10,plate:vehicle-veh-07,plate:vehicle-veh-05,plate:vehicle-veh-03,plate:vehicle-veh-17|Mounted, caravan, ship, train and airship; each card prints its pace, and each mode pays its own cost for each ground.}}

Every moving figure, party or vehicle gets one **day leg** a round, in the Actions phase. At the start of the round, set the P track to the **pace** on the card in the recess: your character's, or a vehicle's on that vehicle's own board. Pace is how many hexes of easy ground it covers in a round.

A party on foot moves together on the lowest pace among its figures. A figure aboard a vehicle spends none of its own pace; the vehicle's board does the walking. Anything with no card of its own moves on the pace its mode is given in the table below, and a hired figure on the pace in its entry above.

Every hex you enter takes its **cost** off the P track: the cost for your way of travelling on that hex's ground, from the table. You may not enter a hex that costs more than you have left, with one exception: a hex that costs more than your whole pace may be entered as the whole of a leg, begun with a full track. A hero of pace 3 can still climb a mountain; it takes the day. When the track reaches 0, or you choose to stop, the leg is over.

| Ground | On foot | Mounted | Cart | Caravan | Barge | Ship | Sled | Airship |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Pace with no card** | {{travel.modes.list[id=on-foot].pace}} | {{travel.modes.list[id=mounted].pace}} | {{travel.modes.list[id=cart].pace}} | {{travel.modes.list[id=caravan].pace}} | {{travel.modes.list[id=barge].pace}} | {{travel.modes.list[id=ship].pace}} | {{travel.modes.list[id=sled].pace}} | {{travel.modes.list[id=airship].pace}} |
| Grassland | {{travel.modes.list[id=on-foot].hexCost.G}} | {{travel.modes.list[id=mounted].hexCost.G}} | {{travel.modes.list[id=cart].hexCost.G}} | {{travel.modes.list[id=caravan].hexCost.G}} | — | — | {{travel.modes.list[id=sled].hexCost.G}} | {{travel.modes.list[id=airship].hexCost.G}} |
| Forest | {{travel.modes.list[id=on-foot].hexCost.F}} | {{travel.modes.list[id=mounted].hexCost.F}} | {{travel.modes.list[id=cart].hexCost.F}} | {{travel.modes.list[id=caravan].hexCost.F}} | — | — | {{travel.modes.list[id=sled].hexCost.F}} | {{travel.modes.list[id=airship].hexCost.F}} |
| Hills | {{travel.modes.list[id=on-foot].hexCost.H}} | {{travel.modes.list[id=mounted].hexCost.H}} | {{travel.modes.list[id=cart].hexCost.H}} | {{travel.modes.list[id=caravan].hexCost.H}} | — | — | {{travel.modes.list[id=sled].hexCost.H}} | {{travel.modes.list[id=airship].hexCost.H}} |
| Mountain | {{travel.modes.list[id=on-foot].hexCost.M}} | {{travel.modes.list[id=mounted].hexCost.M}} | — | — | — | — | {{travel.modes.list[id=sled].hexCost.M}} | {{travel.modes.list[id=airship].hexCost.M}} |
| Marsh | {{travel.modes.list[id=on-foot].hexCost.B}} | {{travel.modes.list[id=mounted].hexCost.B}} | — | — | — | — | {{travel.modes.list[id=sled].hexCost.B}} | {{travel.modes.list[id=airship].hexCost.B}} |
| Tundra | {{travel.modes.list[id=on-foot].hexCost.T}} | {{travel.modes.list[id=mounted].hexCost.T}} | {{travel.modes.list[id=cart].hexCost.T}} | {{travel.modes.list[id=caravan].hexCost.T}} | — | — | {{travel.modes.list[id=sled].hexCost.T}} | {{travel.modes.list[id=airship].hexCost.T}} |
| Desert | {{travel.modes.list[id=on-foot].hexCost.D}} | {{travel.modes.list[id=mounted].hexCost.D}} | {{travel.modes.list[id=cart].hexCost.D}} | {{travel.modes.list[id=caravan].hexCost.D}} | — | — | — | {{travel.modes.list[id=airship].hexCost.D}} |
| River, lake | — | — | — | — | {{travel.modes.list[id=barge].hexCost.R}} | — | {{travel.modes.list[id=sled].hexCost.R}}, frozen only | {{travel.modes.list[id=airship].hexCost.R}} |
| Shallow water | — | — | — | — | {{travel.modes.list[id=barge].hexCost.S}} | {{travel.modes.list[id=ship].hexCost.S}} | {{travel.modes.list[id=sled].hexCost.S}}, frozen only | {{travel.modes.list[id=airship].hexCost.S}} |
| Deep water | — | — | — | — | — | {{travel.modes.list[id=ship].hexCost.O}} | — | {{travel.modes.list[id=airship].hexCost.O}} |
| On a road | {{travel.modes.list[id=on-foot].road}} | {{travel.modes.list[id=mounted].road}} | {{travel.modes.list[id=cart].road}} | {{travel.modes.list[id=caravan].road}} | — | — | — | — |

A dash is ground that mode cannot enter at all. A fishing boat, a galley, a paddle steamer and a submarine pay their own costs for water, in [The sea](17-the-sea.md). Mounted travel needs a horse, either the commodity ridden or a horse card, and a horse card prints its own pace. A train runs only on rail, depot to depot, and a hex of rail costs it {{travel.modes.list[id=train].rail}} whatever the ground; a train card prints its pace and one with no card has {{travel.modes.list[id=train].pace}}. A pump cart runs on rail too, a hex of it for {{travel.modes.list[id=pump-cart].rail}} at pace {{travel.modes.list[id=pump-cart].pace}}, and needs no depot at either end. On a road, use the road cost whatever lies under it.

Gear and peoples change the cost of ground. A dwarf pays 1 less for mountain and hills, and an elf pays 1 for forest. Boots take 1 off marsh and mountain, and a party with a coil of rope pays 1 less for hills and mountain. Fresh horses from a town's stables give a cart, a caravan or a rider {{buildings.buildings[id=stables].relay.addsPace}} more pace for a day ([The economy](06-the-economy.md)). A travelling cloak, a staff, a map between two printed settlements and a Fair Wind each add pace as their cards say. Nothing makes a hex cost less than 1.

Every hex a leg enters that carries another player's road or rail pays that player a toll, below. When the leg ends, roll for discovery where you stopped — [Discovery and encounters](11-discovery.md).

**Riding with your trader.** A hero standing where your trader sets out from, on the day it sets out, may ride with it instead of walking. The hero spends none of their own pace and keeps the trader's: the two travel as one party and arrive together, and the hero gets down where the trader comes in, at the far place or at home. A hero who is riding cannot walk a leg of their own until they get down.

### Night legs

{{fig:plate:item-torch,plate:item-lantern|A torch spends its one use; a lantern takes a wear and goes on half your pace.}}

After its day leg a party may push on into the dark, and only with a light:

| Light | The night leg |
| --- | --- |
| None | No travel at all, even on a road |
| A torch | {{travel.night.torch.hexesPerNightLeg}} hex, or {{travel.night.torch.hexesOnRoad}} on a road, whatever the mode. The torch's one use is spent |
| A lantern | Set the P track again to half your pace, rounded up, and spend it as by day; the lantern takes 1 wear |
| A lantern and a compass | Your full pace, and the second discovery roll is made at the ordinary monster band |
| An Owl's Eye potion | As a lantern, for one round |
| Your own lighthouse, its lamp lit | A boat of yours whose day leg ends within {{buildings.buildings[id=lighthouse].light.hexes}} hexes of it: your full pace, with nothing in hand |

A train with a lantern fitted runs at night on its full pace; a ship with one rigged sails on half. A night leg is never free: where it ends the party makes a second discovery roll with the monster band widened by 1, and every figure in it loses 1 strength for the night without a camp (below).

### Caves

{{fig:plate:monster-barrow-troll|margin|What a cave mouth on the hills may hold; the draw is on the cave table.}}

A discovery roll on hills or mountain can leave a **cave mouth** on the hex. A party may go in only with a lit torch or lantern — a torch spends one use, a lantern nothing — and going in resolves one draw on the cave table ([Discovery and encounters](11-discovery.md)). A cave that has been emptied is marked spent, and from then on it is a known camp: resting in it counts as an inn that costs no coin.

### Wind

{{fig:plate:vehicle-veh-16,plate:modification-sweep-rig,plate:spell-fair-wind|An airship, a sweep rig and a Fair Wind; the last two change the wind roll.}}

An airship pays no heed to the ground and every heed to the wind. Roll a d6 before each of its day legs: on a 1 the wind is foul and the ship moves 1 hex in a direction the player on your left chooses; on a 2 or 3 it is contrary and the ship sets half its pace, rounded down; on a 4 or 5 its full pace; on a 6 its full pace and 2 more. A sweep rig, a Fair Wind and an Aeronaut's Draught each change that roll as their cards say.

### Winter

{{fig:plate:event-hard-frost,plate:vehicle-veh-13|Under a Hard Frost the water freezes and only a sled team crosses it.}}

While a Hard Frost card is in play, and on tundra and mountain at any time, marsh, river, lake and shallow water are frozen. A sled crosses frozen water at the cost in the table; no other land mode may enter it, and no barge or ship may. When the frost lifts, a sled standing on a marsh or a water hex is lost with its cargo, so move it before the round ends.

## Roads, rail and bridges

{{fig:plate:tile-steelworks,plate:tile-rail-depot|Rail wants a steelworks to own it and a depot to board it.}}

A road, a rail line or a bridge is built onto a hex rather than into a town, and it belongs to the player who paid for it for the rest of the game. Lay a route token along the hex's edge as it is finished; the token is the record, and an unmarked road belongs to nobody.

- A **road** costs {{buildings.buildings[id=road].cost[0].qty}} stone and {{buildings.buildings[id=road].buildPoints}} build points a hex. Carts may use it, and a road hex costs anything on it 1.
- A **rail line** costs {{buildings.buildings[id=rail].cost[0].qty}} steel and {{buildings.buildings[id=rail].cost[1].qty}} lumber and {{buildings.buildings[id=rail].buildPoints}} build points a hex, and you must own a steelworks. Only trains use it, and they board and leave it at a rail depot. Every hex of rail scores {{buildings.buildings[id=rail].victoryPointsPerTile}} victory point as it is laid.
- A **bridge** costs {{buildings.buildings[id=bridge].cost[0].qty}} stone, {{buildings.buildings[id=bridge].cost[1].qty}} lumber, {{buildings.buildings[id=bridge].cost[2].qty}} ironware and {{buildings.buildings[id=bridge].buildPoints}} build points, and carries a road or a rail across one river, lake or shallow-water hex. Deep water is never bridged.

The ground multiplies the build points: a road through hills costs twice its points, through mountain four times, and rail six times through mountain. The multipliers are in Annex I, *Terrain*. A prospector's Plan Route job marks a surveyed line across up to three hexes, and road or rail built along it costs 1 build point a hex less. The construction jobs themselves are in [Effort and jobs](05-effort-and-jobs.md).

**Laying a line.** A town at either end of a route lays it, one hex at a time and in any order, with its own hours, tool and goods. Rail may lie beside a road on the same hex. A **rail depot** needs rail first: a hex your town has laid, or anybody's rail on the hex beside your town.

### The toll

Every hex of your road that another player's leg enters pays you {{rules.infrastructure.toll.roadPerHex}} coin; every hex of your rail, {{rules.infrastructure.toll.railPerHex}}. It is collected from the moving player the moment the leg ends, and no leg pays more than {{rules.infrastructure.toll.capPerLeg}} coin however long it is. Nobody pays for their own roads, for a hex where their own road shares the line with yours, or while carrying a quest you accepted. A player may decline to pay and go round; they may not decline to pay and go through.

A trader who reaches a toll with less coin than is owed pays what the pack holds and goes through owing the rest. A toll on the way in is paid this way as a rule, because a trader sets out with goods and no coin; nothing obliges a trader to pack coin for gates it knows of. Their town pays the debt to the road's owner out of its own coin in the next Feeding phase, before anybody eats. For every full {{rules.infrastructure.toll.debt.unrestPerCoin}} coin it still cannot pay, the town takes 1 unrest, and the debt is cleared.

### Haulage

Cargo that starts or ends its journey in a settlement your own road or rail reaches sells for {{rules.infrastructure.haulage.bonusPercent}}% more than the town price. Towns joined by routes you built also score at the end of the game ([The game](01-the-game.md)).

## Food and sleep on the road

{{fig:plate:item-rations-3-day|margin|Three-day rations: a meal a rung off the K ladder, filled again at any inn or market.}}

A party out of town keeps itself. Food and water are spent differently and cost you differently: hunger and thirst are two clocks, and at the top of either you bleed. You must eat one meal every round; water is only a worry where there is none. Food is never free away from your own town; water is free wherever there is water.

- **Hunger rises {{rules.upkeep.hunger.risePerRound}} rungs every round**, and {{terrain.terrains[id=tundra].upkeep.hunger}} more on tundra or a mountain, where the cold is hungry work and one meal no longer covers it. In a town of your own your hero eats with the workers, from the town's stock, and Hunger goes back to 0.
- **Eat one meal every round.** A meal takes {{rules.upkeep.hunger.eased.perMeal}} rungs off Hunger, so one a round holds it where it is. Away from home, knock a ration card's capacity ladder down a rung in the Feeding phase. Eat more than one in a round to work Hunger down. It never goes below 0.
- **Thirst rises {{rules.upkeep.thirst.risePerRound}} rung every round** you end away from water, and {{terrain.terrains[id=desert].upkeep.thirst}} more on a desert hex. End a round in a settlement or on a river, lake or marsh hex and you drink for nothing: Thirst back to 0 and your waterskin filled. Sea water is not drink.
- **A night without a camp costs 1 strength** from every figure — a night leg, or a round ended without stopping. It stacks night on night, and at 0 strength a figure does not fight.
- **One night's sleep gives all the strength back**, wherever it is taken: a camp on open ground, a spent cave, or a bed. A camp costs nothing.
- **Sleep mends no health at all.** Health comes back only under medical aid: {{rules.rest.medicalAid.healerPerRound}} a round from a healer or at an infirmary, {{rules.rest.medicalAid.physicianPerRound}} a round from a physician character standing there, or a potion, drunk. Care costs {{rules.rest.medicalAid.cost.coin}} coin a round, waived in your own town. A resting figure does nothing else that round.
- **At the top of Hunger** (rung {{rules.upkeep.hunger.limit}}) the figure loses {{abs:rules.upkeep.hunger.atLimit.health}} health every round it is still there, and eating it back down stops the losing without putting the health back.
- **Fill a ration card** at any inn or market, {{rules.upkeep.food.refill.coinPerMeal}} coin a meal, up to its K box. In your own town a unit of food from stock fills one meal. Other food a party carries is a commodity, and a perishable one rolls the spoil die every round it is in the pack.
- **A draught takes {{rules.upkeep.thirst.eased.perDraught}} rungs off Thirst** — from a waterskin, a wineskin, or a cup at an inn. Thirst never goes below 0.
- **At the top of Thirst** (rung {{rules.upkeep.thirst.limit}}) the figure loses {{abs:rules.upkeep.thirst.atLimit.health}} health every round it is still there, and drinking again stops the losing without putting the health back.

A figure at 0 health is carried to the nearest settlement and stays there until healed to half, and everything it was carrying is lost on the way — see [Heroes, vehicles and gear](14-heroes-vehicles-and-gear.md).

## Settlements and inns

{{fig:tile:inn|margin|The inn tile; every printed settlement has one of its rank.}}

The map prints settlements in four ranks — village, town, city and seat — and they belong to nobody. Every printed settlement has an inn of its rank; a town of your own has one when you build it. An inn does four things:

| At the inn | The rule |
| --- | --- |
| A bed | {{rules.rest.cost.coin}} coin a night, free in your own town. Restores strength in full and mends nothing |
| Hirelings | At any settlement of village rank or better: a thug, a militiaman or a hired blade escorts one journey — a party or a cargo — for a flat fee, eats nothing, and goes home. See [Monsters and battle](12-battle.md) |
| Rumours | Pay {{rules.quests.rumourCoin}} coin and draw a quest card; accept it or decline it. See [Quests and campaigns](15-quests-and-campaigns.md) |
| Drinks | Serve ale or wine to clear the town's unrest. See [People, food and unrest](07-people.md). Or buy a cup for yourself, {{rules.drink.coinPerCup}} coin, and drink it — see [A hero's career](16-a-heros-career.md) |
| Meals | Fill a ration card, {{rules.upkeep.food.refill.coinPerMeal}} coin a meal |

{{fig:plate:event-mercenaries-for-hire|margin|Hirelings escort one journey for a flat fee, eat nothing, and go home.}}

A settlement is also where you shop and sell: what a merchant deals, and how a town's rank sets its stock, is in [Trade and the market](09-trade-and-the-market.md). A vehicle is repaired at any settlement of town rank or better.
