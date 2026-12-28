# The sea

The sea is worked as well as crossed. This chapter is the three boats that do more than carry — the fishing boat, the galley and the submarine — and the sea floor under every sea hex, which only a diver or a submarine ever sees.

{{fig:plate:vehicle-veh-05,plate:monster-reef-serpent,plate:monster-deepwater-maw,plate:modification-iron-ram|frieze}}

## Boats

{{fig:plate:vehicle-veh-06|margin|A coasting trader; a galley and a fishing boat keep closer to the land than she does.}}

A **fishing boat** is a small open boat with a net, built at a dock. It carries little and goes anywhere there is water. A **galley** is a long, low hull rowed by its crew, built at a dock: it hugs a coast, goes up a river, and is slower than a ship out of sight of land. A **paddle steamer** is a flat river boat with a wheel on each side, built at a dock: it burns coal, keeps to rivers, lakes and the shallows, and puts its cargo off on any bank. A **submarine** is a sealed hull built at a harbour that can go under the sea and come up again. Each is run like any other vehicle — [Heroes, vehicles and gear](14-heroes-vehicles-and-gear.md) — and every one is in Annex II, *Vehicles*.

Each pays its own cost for each kind of water, in legs exactly as on land ([The map and travel](08-the-map-and-travel.md)). The barge and the ship are here to compare.

| Water | Barge | Paddle steamer | Ship | Fishing boat | Galley | Submarine |
| --- | --- | --- | --- | --- | --- | --- |
| **Pace with no card** | {{travel.modes.list[id=barge].pace}} | {{travel.modes.list[id=paddle-steamer].pace}} | {{travel.modes.list[id=ship].pace}} | {{travel.modes.list[id=fishing-boat].pace}} | {{travel.modes.list[id=galley].pace}} | {{travel.modes.list[id=submarine].pace}} |
| River | {{travel.modes.list[id=barge].hexCost.R}} | {{travel.modes.list[id=paddle-steamer].hexCost.R}} | — | {{travel.modes.list[id=fishing-boat].hexCost.R}} | {{travel.modes.list[id=galley].hexCost.R}} | — |
| Lake | {{travel.modes.list[id=barge].hexCost.L}} | {{travel.modes.list[id=paddle-steamer].hexCost.L}} | — | {{travel.modes.list[id=fishing-boat].hexCost.L}} | {{travel.modes.list[id=galley].hexCost.L}} | — |
| Shallow water | {{travel.modes.list[id=barge].hexCost.S}} | {{travel.modes.list[id=paddle-steamer].hexCost.S}} | {{travel.modes.list[id=ship].hexCost.S}} | {{travel.modes.list[id=fishing-boat].hexCost.S}} | {{travel.modes.list[id=galley].hexCost.S}} | {{travel.modes.list[id=submarine].hexCost.S}} |
| Deep water | — | — | {{travel.modes.list[id=ship].hexCost.O}} | {{travel.modes.list[id=fishing-boat].hexCost.O}} | {{travel.modes.list[id=galley].hexCost.O}} | {{travel.modes.list[id=submarine].hexCost.O}} |

A dash is water that boat cannot enter. No boat enters land.

### Oars

{{fig:plate:event-storms|margin|Storms at Sea stop every boat on the surface; a submarine below goes on.}}

A galley is rowed, so the wind does not hold it back. A **Gale** halves the pace of a ship, a barge and a fishing boat for a round, and a galley rows on at its full pace. A galley's crew eats: its upkeep is {{transport.modes[id=galley].upkeep}} a round, against a ship's {{transport.modes[id=ship].upkeep}}. Storms at Sea stop a galley like any boat on the surface, and pirates take from it like any other. A boat within {{buildings.buildings[id=lighthouse].light.hexes}} hexes of its owner's lit lighthouse is stopped by the storm but loses none of its cargo.

## Fishing

{{fig:plate:tool-fishing-line|margin|A line feeds whoever holds it; a fishing boat's net is a day's work at sea.}}

{{sea.catch.rule}}

| Face of the d6 | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- |
| River | {{sea.catch.byGround.R[0]}} | {{sea.catch.byGround.R[1]}} | {{sea.catch.byGround.R[2]}} | {{sea.catch.byGround.R[3]}} | {{sea.catch.byGround.R[4]}} | {{sea.catch.byGround.R[5]}} |
| Lake | {{sea.catch.byGround.L[0]}} | {{sea.catch.byGround.L[1]}} | {{sea.catch.byGround.L[2]}} | {{sea.catch.byGround.L[3]}} | {{sea.catch.byGround.L[4]}} | {{sea.catch.byGround.L[5]}} |
| Shallow water | {{sea.catch.byGround.S[0]}} | {{sea.catch.byGround.S[1]}} | {{sea.catch.byGround.S[2]}} | {{sea.catch.byGround.S[3]}} | {{sea.catch.byGround.S[4]}} | {{sea.catch.byGround.S[5]}} |
| Deep water | {{sea.catch.byGround.O[0]}} | {{sea.catch.byGround.O[1]}} | {{sea.catch.byGround.O[2]}} | {{sea.catch.byGround.O[3]}} | {{sea.catch.byGround.O[4]}} | {{sea.catch.byGround.O[5]}} |

Each figure is crates of **fish** taken into the hold. On a hex with a **shoal** tile the boat takes {{sea.catch.shoal}} more, and when a catch roll there comes up 1 the tile comes off. Fish spoils fast, so a catch wants a market soon ([Trade and the market](09-trade-and-the-market.md)).

**A town's boat.** A town with a dock may send one worker out in its fishing boat, as it sends a trader: the same food, packaging, hours and upkeep, and one of the two away at a time. Say how many days before it goes. It fishes the water beside the town each night, never longer than its hold could carry on the best rolls, and comes home with the catch.

**Fishing it yourself.** Where the game is played on a screen, the player may go out with the boat and fish the day by hand. Roll the day's d6 first: it says what the water holds. Then make {{sea.catch.byHand.casts}} casts, each with the net or the rod. Count the day's fish in {{sea.catch.byHand.parts}} equal parts: a fair haul lands {{sea.catch.byHand.marks.fair}} of them, a clean haul {{sea.catch.byHand.marks.clean}}, and a lost cast none. Add the casts together, to the nearest crate; if there were fish and any cast landed some, bring home at least one. A cast left to the crew is a fair haul, so a day left to them is the die and nothing else.

## Under the sea

{{fig:plate:monster-reef-serpent|margin|What the shelf may hold; a monster below is drawn for the hex's own water.}}

Under every sea hex is the **sea floor**: one more layer of the same hex, never a second map. Under shallow water it is the **shelf**, which a diver can reach. Under deep water it is the **deep**, which only a submarine reaches. Whoever ends a leg on the sea floor rolls on that layer's table, not on the water's.

### Diving in a submarine

1. **Going down.** {{sea.dive.when}}
2. **Below.** {{sea.dive.below}}
3. **Out of reach.** {{sea.dive.untouched}}
4. **Coming up.** {{sea.dive.surface}}

### A diver from a boat

{{fig:plate:modification-copper-sheathing|margin|Copper, glass and rope go into a diving bell, fitted like any other modification.}}

{{sea.diver.rule}} A diving bell is a modification, fitted like any other — [Heroes, vehicles and gear](14-heroes-vehicles-and-gear.md) — and it fits a fishing boat, a galley, a ship or a barge.

### The sea-floor tables

Roll a d20. A monster is drawn as on the surface, until its ground includes the hex's own water, and the bands move exactly as on land ([Discovery and encounters](11-discovery.md)).

| On the shelf | Result |
| --- | --- |
| {{discovery.tables[id=sea-shelf].entries[0].roll}} | Hazard |
| {{discovery.tables[id=sea-shelf].entries[1].roll}} | Nothing |
| {{discovery.tables[id=sea-shelf].entries[2].roll}} | Shoal |
| {{discovery.tables[id=sea-shelf].entries[3].roll}} | Pearl bed |
| {{discovery.tables[id=sea-shelf].entries[4].roll}} | Wreck |
| {{discovery.tables[id=sea-shelf].entries[5].roll}} | Monster |
| {{discovery.tables[id=sea-shelf].entries[6].roll}} | Drowned ruin |
| {{discovery.tables[id=sea-shelf].entries[7].roll}} | Omen |

| In the deep | Result |
| --- | --- |
| {{discovery.tables[id=sea-deep].entries[0].roll}} | Hazard |
| {{discovery.tables[id=sea-deep].entries[1].roll}} | Nothing |
| {{discovery.tables[id=sea-deep].entries[2].roll}} | Wreck |
| {{discovery.tables[id=sea-deep].entries[3].roll}} | Monster |
| {{discovery.tables[id=sea-deep].entries[4].roll}} | Drowned ruin |
| {{discovery.tables[id=sea-deep].entries[5].roll}} | Omen |

### What lies on the floor

{{fig:plate:monster-deepwater-maw|margin|The deep keeps its oldest wrecks, and worse company.}}

Hazard, nothing, monster and omen are as on land. The rest are only found below:

**Shoal.** {{discovery.results[id=shoal].summary}}

**Pearl bed.** {{discovery.results[id=pearl-bed].summary}}

**Wreck.** {{discovery.results[id=wreck].summary}}

**Drowned ruin.** {{discovery.results[id=drowned-ruin].summary}}

> **Open.** What a hazard costs below is the land's: 1 damage to each figure unless the party spends a rope or 4 wear on a tool. What a submarine's hull takes from it, if anything, is not settled; until it is, the hull takes nothing.
