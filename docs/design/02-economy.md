# 02 — The economy

{{fig:plate:tile-smelter,plate:tile-mill,plate:vehicle-veh-08,plate:talisman-tal-04|frieze}}
## Commodities

66 of them, in eleven categories. Every commodity carries five numbers that matter:

- **massKg** — what one unit weighs, which is what it costs to store and to ship
- **baseValue** — coin at price band 1.0
- **perishRounds** — how well it keeps, if it perishes at all. It used to be a countdown
  and it is now a threshold: below 3 the stack keeps *poorly* and reads the harsher column
  of the spoil strip. Milk and fish are one column over from apples and bread, and that is
  the whole of the difference it makes
- **category** — what it is, and what an event card shoves when it shoves a family
- **pricing** — which of the **four kinds of good** it is, and so what its own nature adds
  to the market roll: a **staple**, which adds nothing; a **perishable**, which adds
  nothing either and instead rots in your hands at the end of the round; a **finite**
  resource, which gets dearer every time a unit of it is burnt and never gets cheaper
  again; or a **sought** good, which adds whatever it did last round and so runs after its
  own price. The count is 34 · 11 · 14 · 7. See
  [04-trade.md](04-trade.md#what-kind-of-good-it-is).

{{fig:icon:pricing-staple,icon:pricing-perish,icon:pricing-deplete,icon:pricing-hype|The four marks; the staple's level balance is the only one that does not lean.}}

**The largest of the four is the one where nothing special happens**, and that is worth a
name and worth a mark. Thirty-six of the sixty-eight are staples — stone, lumber, cloth,
rope, ale — and their price is the crowd wanting them against the amount that turned up,
with no story underneath it at all.

Naming an absence looks like bookkeeping until you try leaving it out. A blank corner on a
token is ambiguous in exactly the wrong way: it reads as *this good has no special rule* and
as *nobody has drawn this good's mark yet*, and over sixty-eight pieces one of those gets
mistaken for the other, every time, by whoever picked the piece up. A mark that says
*nothing happens here* is unambiguous, and it costs one engraving. The other reason is that
the three interesting models only mean anything against a majority that behaves ordinarily
— a game where every good has a special rule is a game where no good does — and a rule you
can watch more than half the box decline to use is a rule with a shape. The staple's mark
is a balance hanging level. It is the only symmetrical one in the set, because the other
three all lean.

The interesting derived number is **value per kilogram**: `baseValue / massKg`. Logs are
0.04 coin a kilogram; jewellery is 55. That ratio is the entire logistics game. Nobody ships
raw logs across the map; everybody ships jewellery.

**One scale of weight.** Goods used to cost *bulk points* — logs 2, grain 1, gems 0.5 — to
store and ship, while a figure's back was counted in kilograms, and the two were said
never to convert. That was fine until coin went on the scales at 25 g a piece: a trader's
purse then had a weight in kilograms and a cart had a capacity in points, and nothing
joined them. So bulk went. Every unit of every commodity has a real weight, a stockpile and
a hold are measured in kilograms, and a load is just its weights added up. The figures are
round and roughly real — a 25 kg sack of grain, a 100 kg load of logs, a 500 kg cow, a 2 kg
case of jewellery — and storage was set at about 100 kg for each old slot, so a town holds
much what it held before. The cost of realism is that light goods got much lighter against
heavy ones than the old 0.5-to-2 bulk scale said, which makes the luxury and arcane trades
easier to carry: that is a balance change on purpose, and a playtest should watch it.

## Recipes

{{fig:flow:blacksmith|third|One recipe's shape at the smithy: site, tool, hours, inputs, output.}}

83 recipes. The shape is always the same:

```
site + tool + effort hours + input commodities  →  output commodities
```

Categories: extraction, agriculture, husbandry, processing, crafting, brewing, arcane,
civic, works. Construction labour is a recipe like any other — it just outputs
build-points instead of goods, which keeps one vocabulary for everything a worker can
be told to do.

### Variants

{{fig:flow:butcher|third|Butchery is one job at one site, whichever animal goes in.}}

Some jobs accept different inputs for different results. Spinning takes wool, flax or
cotton; butchery takes cattle, pigs, sheep or chickens. These are `alternatives` on the
recipe rather than separate recipes, because they are one job at one site — the player
just decides what goes in.

### Fuel

{{fig:plate:tile-charcoal-kiln|margin|The charcoal kiln: two of its output stand in for one coal.}}

Furnace recipes name a fuel *bundle* rather than a specific fuel, and the player pays
any one option:

- **standard** — 1 coal, or 2 charcoal, or 3 logs (−1 output), or 3 peat (−1 output)
- **hot** — 2 coal, or 3 charcoal (−1 output), or 1 crude oil (+1 output, steelworks only)

This is what makes coal strategically valuable without making it mandatory. You can run
a brickworks on peat forever; you will just always be one brick behind the player who
found a coal seam.

## The tiers

{{fig:plate:tile-quarry,plate:tile-sawmill,plate:tile-steelworks,plate:item-plate-harness|Tiers rising left to right: stone off the ground, lumber, steel, and a harness at the end.}}

Tier is computed from the recipe graph, not authored. It is the depth of the tree
behind one unit.

| Tier | Examples | What it takes |
| --- | --- | --- |
| 0 | logs, stone, clay, grain, water | Terrain and a tool |
| 1 | lumber, charcoal, flour, brick, wool | One building |
| 2 | pig-iron, cloth, bread, leather, ale | A building fed by another building |
| 3 | steel, glass, fine cloth, ironware | A chain three deep, and usually fuel |
| 4 | jewellery, plate harness, potions | Everything above, plus a specialist |

The Chains view in the explorer draws this tree for any commodity, and reports the
total effort hours per unit all the way down.

## Buildings

51 of them, in eight categories. The ones that shape the game most:

**Housing** is how you get workers: hut 1, timber house 2, brick house 3, manor 4.
Every worker is a die every round forever, which makes housing the strongest
compounding investment in the game and the reason the first thing anyone builds is a hut.

{{fig:tile:hut,tile:timber-house,tile:brick-house,tile:manor|Housing, one to four workers; the tile grows with the beds.}}

**Storage** is the quiet constraint. A town starts with 1,000 kg of room plus 600 from its
town hall. A load of logs is 100 kg. You will hit the cap sooner than you expect, and overflow
spoils half of what is over. Warehouses hold 1,200 kg of anything; granaries hold 1,000 kg of
food and drink and slow it perishing.

{{fig:plate:tile-warehouse|margin|A warehouse holds twelve hundred kilograms of anything.}}

**Extraction** sits on terrain or on a deposit. Mines are the gate to the industrial
half of the game, and they exhaust: a coal seam holds 30 coal and then it is done.

{{fig:board:depletion|half|The depletion sheet: a pip for every unit burnt, and the seam's price climbs behind them.}}

**Production** turns things into other things. The dependency spine is:

```
quarry/clay-pit ─┐
lumber-camp ─→ sawmill ─→ [lumber] ─┬─→ blacksmith ─→ [tools, ironware]
                                     └─→ carpenter  ─→ [ploughs, looms, barrels]
mine ─→ [ore] ─→ smelter ─→ [pig-iron] ─→ steelworks ─→ [steel] ─→ rail
```

{{fig:plate:tile-market|margin|Minding the market is a job, and it competes for the same hours.}}

{{fig:flow:sawmill|third|The sawmill, the first joint in the spine: logs in, lumber out to two shops.}}

**Civic** buildings cost effort like anything else: minding a market is a job, brokering
a trade is a job, training a specialist is a job. This keeps trade competing with
production for the same scarce hours instead of being free.

## Where the money is

{{fig:plate:tile-brewery,plate:tile-mine,plate:talisman-tal-05,plate:tile-rail-depot|Four livings: drink, ore, a jewel, and the rail that taxes the other three.}}

Three broad strategies fall out of the numbers, and they are meant to:

**Food and drink.** Bread feeds two workers per unit; ale and wine are worth 24–40 coin
a barrel and buy morale. Cheap to start, and the only strategy that solves feeding
permanently rather than round by round.

**Metal.** Coal plus iron plus two buildings gets you steel at 26 coin an ingot, and
steel is the only route to rail. High capital cost, and it depends on a deposit you
have to find first.

**Luxury.** Gold plus gems plus a smith gets jewellery at 110 coin for a 2 kg case — 55
coin a kilogram, the densest value in the game. Slow, deposit-dependent, and
the single most attractive thing on the board for a thief.

**Roads.** New, and the only strategy that takes money off other players rather than off
the board. A road hex costs a stone and three build points; every hex of it another
player's leg enters pays you a coin, rail pays two, and cargo that starts or ends on your
own network sells for a tenth more. It is slow, it is cheap, and it compounds with every
other strategy on this list — see
[03-map-and-movement.md](03-map-and-movement.md#a-road-is-yours-and-it-pays).

## Balancing status

Nothing here is balanced. What the simulator can currently say is in
[12-what-simulation-found.md](12-what-simulation-found.md); the short version is that a
competent single town reaches about ten buildings and five workers in 24 rounds without
starving, and the deep chains are reachable but rarely worth it yet at that pace.
