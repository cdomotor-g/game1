# People, food and unrest

Workers are the game: every one of them is a die every round, and every one of them eats. This chapter is where workers come from, what they cost to keep, what happens when you cannot feed them, and how a worker becomes a specialist or a soldier.

{{fig:plate:event-migrants,plate:character-chr-06,plate:event-festival,plate:character-chr-04|frieze}}

## Workers

{{fig:plate:tile-hut,plate:tile-timber-house,plate:tile-brick-house,plate:tile-manor|The four housings, hut to manor; beds are the only source of workers.}}

A worker lives in a town and rolls one effort die there every Labour Roll. Workers come from housing and only from housing: when a housing building is finished, its new workers move in at the end of the round, after the Market phase: put worker pieces in the town up to the beds it adds. They roll in the next Labour Roll and eat in the next Feeding phase, never the night the hut is finished. A town can never hold more workers than its housing lodges, and a migrant card only brings people you have beds and food for.

**An empty bed fills again.** At the end of a round in which your town ate in full, {{rules.population.refillPerRound}} empty bed fills: put a worker piece back in the town and move its POPULATION tracks up one. A bed is empty when a card, sickness or hunger took its worker. A town that went hungry that round fills none. New housing still fills all its beds at once.

| Housing | Lodges |
| --- | --- |
| Hut | {{buildings.buildings[id=hut].housing}} worker |
| Timber house | {{buildings.buildings[id=timber-house].housing}} workers |
| Brick house | {{buildings.buildings[id=brick-house].housing}} workers |
| Manor | {{buildings.buildings[id=manor].housing}} workers and {{buildings.buildings[id=manor].specialistHousing}} specialist |

What each costs to raise is on its card and in Annex I, *Buildings*. A worker cannot be moved from one town to another; it rolls where it lives.

Three kinds of piece live in a town:

- A **worker** rolls one die and eats {{rules.population.foodPerWorkerPerRound}} food a round.
- A **specialist** is a worker trained in a profession. It rolls the same die and eats the same food, and it unlocks the jobs its profession gates.
- A **soldier** is a worker under arms. It rolls no die, eats {{rules.population.foodPerWorkerPerRound}} food a round, and fights.

## Feeding

{{fig:plate:tile-farm,plate:tile-orchard,plate:tile-dairy,plate:tile-bakery|Four food trades; a town fed from several of them earns the variety bonus.}}

The Feeding phase is the fifth phase of the round ([The round](04-the-round.md)). In it every town pays {{rules.population.foodPerWorkerPerRound}} food for every worker, specialist and soldier living in it, out of the stock held in that town. Food lying in another town does not count, and neither does food on a cart between the two.

1. Count the mouths in the town: the number on its POPULATION tracks.
2. Pay that much food and drink out of the town's stockpile, one of each kind you hold before more of any one, so a mixed larder earns the variety bonus below. Any food commodity feeds one mouth per unit; bread feeds two; any drink feeds one, and a drink may lift a worker as well — ale gives one worker 1 extra hour next round, and a dwarf fed mead rolls one die size up.
3. A halfling town pays 2 extra food, whatever else lives in it.
4. Every mouth you could not feed adds {{rules.population.starvation.unrestPerUnfedWorker}} unrest to the town.
5. Then, still in this phase, goods above the town's storage spoil ([Effort and jobs](05-effort-and-jobs.md)) and every perishable stack you hold anywhere rolls the spoil die ([Trade and the market](09-trade-and-the-market.md)).

**The variety bonus.** Feed a town from {{rules.population.foodVarietyBonus.threshold}} or more different food or drink commodities in one Feeding phase, and every worker in it rolls 1 extra hour next round. A town fed on nothing but grain gets no bonus, however much grain it has.

**A feast** is {{rules.population.starvation.feastFoodPerWorker}} food per mouth. Call one during the Actions phase, while your larder holds that much; it is eaten in that night's Feeding phase in place of the ordinary meal. It clears more unrest, below, and nothing else. A larder that no longer holds enough by then feeds the town as usual and the feast is off.

A specialist that is not fed cannot work its profession: a town whose only smith went hungry cannot forge anything this round, even if the smith is still there.

## Unrest

{{fig:plate:event-strike|margin|A Strike halves the effort of any town carrying unrest.}}

Unrest is a count on the town, kept by a bar on the UNREST track of the town's mini-map. It starts at 0 and rises {{rules.population.starvation.unrestPerUnfedWorker}} for every unfed mouth in a Feeding phase, and event cards can add to it.

- **At {{rules.population.starvation.unrestToRiot}} unrest the town riots.** Every worker in it rolls a d4 instead of its own die. The riot ends the moment unrest falls below {{rules.population.starvation.unrestToRiot}}.
- **When unrest rises to {{rules.population.starvation.workerLeavesAt}} or past it, a worker leaves,** for good: take one worker piece off the town and move its POPULATION tracks down one. This happens when a Feeding phase takes unrest from below {{rules.population.starvation.workerLeavesAt}} to {{rules.population.starvation.workerLeavesAt}} or more. A town that stays at {{rules.population.starvation.workerLeavesAt}} or more loses nobody else until its unrest has fallen below {{rules.population.starvation.workerLeavesAt}} and risen to it again.
- **{{rules.population.starvation.unrestCeiling}} is the top of the track.** Unrest never rises past it; a rise that would take it higher is lost.
- A Strike card halves the effort of any town with unrest on it for a round.

Unrest clears slowly:

| Doing what | Clears |
| --- | --- |
| Feeding the town fully in a later round | {{rules.population.starvation.clearedByFullFeeding}} |
| A feast — {{rules.population.starvation.feastFoodPerWorker}} food per mouth | {{rules.population.starvation.clearedByFeast}} |
| Serving ale at the town's inn | {{buildings.buildings[id=inn].drink.serves[commodity=ale].clearsUnrest}}, and any Strike on the town ends at once |
| Serving wine, or mead, at the inn | {{buildings.buildings[id=inn].drink.serves[commodity=wine].clearsUnrest}}, or {{buildings.buildings[id=inn].drink.serves[commodity=mead].clearsUnrest}} |
| A Draught of Forbearance broached at the inn | 2 |
| A play at the town's theatre, once a round, for {{recipes.recipes[id=put-on-play].inputs[0].qty}} cloth | all of it, but what an enslaved monster holds up |
| Each night the town is fed, while it has a finished cathedral | {{buildings.buildings[id=cathedral].calm}} more |

{{fig:flow:inn|third|Serve Drinks at the inn, one hour and one barrel, is how unrest clears.}}

Serve Drinks is a job at an inn: one hour and one barrel. Every printed settlement has an inn; your own town needs the building.

## Specialists

{{fig:flow:guildhall|third|Train Specialist at the guildhall: one worker, the profession's coin, one training a round.}}

A specialist is trained at a **guildhall**. Train Specialist is a job there, one training per guildhall per round: name a worker in the town and pay the profession's coin, and from the next round that worker is a smith, a weaver, a merchant, a healer or whatever you paid for. The professions, what each costs to train and what each one does are in Annex I, *Professions*. Every profession belongs to one building — a smith to the blacksmith, a farmer to the farm, an engineer to the rail depot — and gives its bonus there.

- A job that names a profession cannot be run without a fed specialist of that profession in the town.
- A specialist still rolls an ordinary effort die and may be allocated anywhere.
- There are {{count:peoples.professions}} professions.

## Soldiers

{{fig:plate:tile-barracks|margin|A barracks garrisons soldiers without spending a bed of housing.}}

A soldier is a worker under arms. It stops rolling effort, keeps eating, and can fight, escort a cargo or a party, and garrison a town. A **barracks** holds {{buildings.buildings[id=barracks].garrison}} soldiers without using a bed of housing, and a soldier on the map moves as a figure does ([The map and travel](08-the-map-and-travel.md)). What a soldier is worth in a fight is in [Monsters and battle](12-battle.md).

> **Open.** No job yet says what it costs, in hours, to arm a worker. Until one does: at a town with a barracks, pay {{transport.figures[id=soldier].cost}} coin and take a worker off the labour roll; it is a soldier from the next round.

## Healers and illness

{{fig:plate:event-camp-fever,plate:event-marsh-ague,plate:event-grey-pox,plate:event-plague|The four illnesses; each names the healer or infirmary that would have blunted it.}}

Some event cards make people sick or take workers away: Camp Fever, Marsh Ague, the Grey Pox and Plague. Every one of them names what would have blunted it. The building is the **infirmary** and the profession is the **healer**: a town with an infirmary and a fed healer loses no worker to Marsh Ague or the Grey Pox, and a healer's town loses one worker fewer to any illness card. Tend the Sick is the healer's job at the infirmary: cure one illness marker, or mend 2 health on a character resting there; spend a Physic Tonic with it and the whole town is cured. The cards themselves are in [Events](10-events.md).

## The five peoples

{{fig:plate:people-human,plate:people-dwarf,plate:people-elf,plate:people-halfling|Humans, dwarves, elves and halflings; each sets the die its workers roll.}}

Your people sets the die your workers roll, how many you start with, what they like to eat, and a handful of traits that apply to every worker and figure of yours all game. The full trait list is in Annex I, *Peoples*, and each people's page is in Annex II.

| People | Die | Start with | In a sentence |
| --- | --- | --- | --- |
| Humans | {{peoples.peoples[id=human].effortDie}} | {{peoples.peoples[id=human].startingWorkers}} | {{peoples.peoples[id=human].summary}} |
| Dwarves | {{peoples.peoples[id=dwarf].effortDie}} | {{peoples.peoples[id=dwarf].startingWorkers}} | {{peoples.peoples[id=dwarf].summary}} |
| Elves | {{peoples.peoples[id=elf].effortDie}} | {{peoples.peoples[id=elf].startingWorkers}} | {{peoples.peoples[id=elf].summary}} |
| Halflings | {{peoples.peoples[id=halfling].effortDie}} | {{peoples.peoples[id=halfling].startingWorkers}} | {{peoples.peoples[id=halfling].summary}} |
| Orcs | {{peoples.peoples[id=orc].effortDie}} | {{peoples.peoples[id=orc].startingWorkers}} | {{peoples.peoples[id=orc].summary}} |

{{fig:plate:character-chr-05|margin|Ruk of the Red Road, an orc; the fifth people, drawn as one of its heroes.}}

How a trait is applied:

- A trait that changes a **die** — a dwarf at a mine or quarry rolls a d8, an elf in any mine but a mana vein rolls a d4 — is a die step, taken in the order given in [Effort and jobs](05-effort-and-jobs.md).
- A trait that changes **hours** — a dwarf on a farm, orchard or vineyard rolls 1 less — is a flat modifier, and counts against the cap of {{rules.effort.maxFlatBonusPerWorker}} extra hours a worker can gain.
- A trait that changes a **cost** — huts for halflings, housing for humans, tools for dwarven smiths — is applied when the job is run or the building founded.
- A trait about **ground** — surefooted dwarves, longstriding elves — is applied to that people's figures and parties on the map.
- A trait about **food** — a halfling town's second breakfast, a dwarf fed mead — is applied in the Feeding phase.

A people's **strength** is what every figure of that people, other than a character, swings with in a battle: {{peoples.peoples[id=human].strength.base}} for a human, {{peoples.peoples[id=dwarf].strength.base}} for a dwarf, {{peoples.peoples[id=elf].strength.base}} for an elf, {{peoples.peoples[id=halfling].strength.base}} for a halfling and {{peoples.peoples[id=orc].strength.base}} for an orc. Its **burden** is the kilograms it can still take on, {{peoples.peoples[id=human].burden.base}} for a human, {{peoples.peoples[id=dwarf].burden.base}} for a dwarf, {{peoples.peoples[id=elf].burden.base}} for an elf, {{peoples.peoples[id=halfling].burden.base}} for a halfling and {{peoples.peoples[id=orc].burden.base}} for an orc. A character uses the strength and burden on its own card instead. Only an elf holds mana in the body, up to {{peoples.peoples[id=elf].manaStorage.innate}}; everyone else needs a talisman ([Mana, talismans, spells and potions](13-magic.md)).
