# Events

Every round opens with the event deck. Each player turns a card, and the card says whose problem it is, what it does, and — on the disaster cards — what you could have bought to blunt it. This chapter is how the deck is drawn and how a card is read.

{{fig:plate:event-hard-frost,plate:event-raiders,plate:event-storms,plate:event-glut,plate:event-ley-surge|frieze}}

## Drawing

{{fig:plate:event-tax-levy|margin|A tax levy turned at the top of the round, before any hour is spent.}}

The Events phase is the first phase of the round ([The round](04-the-round.md)).

1. In turn order, each player reveals the top card of the event deck and resolves it in full before the next player draws.
2. From round {{events.deck.lateGame.round}}, the first player reveals and resolves a second card after their first.
3. When the deck runs out, shuffle the discard pile and carry on.

The deck is {{events.deck.totalCards}} cards; some cards are in it more than once, and a card's number of copies is printed on its page in Annex II, *Events*.

## Reading a card

{{fig:card:EVT-01,card:EVT-05,card:EVT-09,card:EVT-13|Four scopes: a global frost, a local flood, a heist for the leader, a smuggler's offer.}}

A card carries its name, its category, its **scope**, a line of story, and then one or more sentences saying what happens, in order. Do what the sentences say, in that order.

| Scope | Who it hits |
| --- | --- |
| Global | {{events.scopes[id=global].summary}} |
| Local | {{events.scopes[id=local].summary}} |
| Targeted | {{events.scopes[id=targeted].summary}} |
| Offer | {{events.scopes[id=offer].summary}} |

- **A global card** is everyone's, whoever turned it.
- **A local card** hits one place: roll a die among the places where somebody has a town and take the one it picks. Where that place holds more than one town, the card hits only one of them: the drawer's, if the drawer's town is there, or else one rolled among them. Towns that share a place share its market, not each other's weather. A global card hits every place once.
- **A card that names a region** — a wolf pack in it, a fever through it — hits one of the board's land regions; a sea is never one. Number the land regions the board names in alphabetical order and roll the discovery d20, rolling again on a number above the count. A board with more than twenty land regions, the Mediterranean among them, rolls the survey d6 beside it: on a 4, 5 or 6, add twenty to the d20.
- **A targeted card** hits the player who drew it — except a crime card, which hits the leader whoever drew it.
- **An offer** is a chance rather than a blow. The player who drew it decides first; if they pass, it goes round the table in turn order until somebody takes it or everyone has passed. An offer for a player with a ship or an airship is discarded as soon as it is turned when nobody has one; a card that says when it comes back is set beside the deck until that round, and then goes on the discard pile.
- **A choice** on a card names its branches. The player the card hits picks one and does what that branch says. A choice is not an offer and never goes round the table. One left unanswered at nightfall takes the first branch the card prints that the town can pay for and that leaves it no worse off than doing nothing; a town with no such branch takes what the card does to a town that does nothing.

**The leader** is the player whose V columns read highest the moment the card is turned; a tie goes to the fuller purse, then to the first player. Every score is on the table in front of its player, so nobody has to count — see [The game](01-the-game.md).

{{fig:plate:event-iron-shortage|margin|An iron shortage stands face up beside the deck until its rounds have passed.}}

A card that lasts — a frost for a round, a shortage for three, a widened monster band for two — stays face up in front of whoever turned it, with one coin on it for every round it has left. A coin comes off at the end of every night, in the Market phase's last step. When the last coin is off, the effect ends and the card goes to the discard pile. A card whose text names no number of rounds happens once, and the market's own dice bring any price it moved back.

A card that takes cargo says which it takes: a *fraction* of the tokens carried, rounded up so that a thief takes the odd token, or a number of *tokens*. Either way the highest-value token goes first.

## What a card can do

{{fig:plate:event-wolf-pack,plate:event-caravan-robbery,plate:event-mine-collapse|Three things a card does: a fight started, cargo taken, a building brought down.}}

Cards do one or more of these, and each card's sentences say which:

- change how many hours workers roll, or step their dice;
- take commodities from a stockpile, or give some;
- move a family of commodities along its price row for some rounds;
- damage, halt or destroy a building;
- add wear to tools, or break them;
- add or take workers, or add unrest;
- block a route or slow travel;
- take or spoil cargo in transit;
- start a fight — raiders at a town, a wolf pack in a region, a dragon on a mountain;
- stall or advance growing crops;
- hurt or heal characters and figures on the road;
- widen or shrink the monster bands of the discovery tables.

A price move from a card is taken in the Events phase and written in the ledger's move box like any other ([Trade and the market](09-trade-and-the-market.md)). A fight from a card is run on the encounter board like any other ([Monsters and battle](12-battle.md)). A widened or shrunk monster band is applied to every discovery roll while the card stands ([Discovery and encounters](11-discovery.md)).

**A fire leaves a ruin.** A building a card burns down stands as a ruin: a site with all its build points still to do. Work hours into it like any site; it asks for no materials, and when it stands again it scores nothing a second time ([The game](01-the-game.md)). A house rebuilt from its ruin has its beds back empty, and they fill as empty beds do ([People, food and unrest](07-people.md)). A town hall never burns. A crop in the ground burns with its farm; a town with another farm still standing keeps its crops.

A monster a card leaves standing — a wolf pack in a region, a dragon on a mountain — is a **lair** ([Discovery and encounters](11-discovery.md)). A pack lairs on the first hex of a road out of the place the card hit; where more than one road leaves it, roll among them. A dragon lairs on a mountain hex that a road crosses, rolled among them; where no road crosses a mountain, it settles beyond the roads, and nobody meets it unless they go looking. A lair stays until it is killed. Soldiers in the place beside it go out to it every morning, one exchange a morning, and one exchange won kills it.

## Categories

{{fig:plate:event-impure-smelt|margin|Industry has one card, and it is the bad smelt.}}

{{fig:plate:event-drought,plate:event-flood,plate:event-piracy,plate:event-dragon-sighting,plate:event-strike,plate:event-curdled-brew|Weather, disaster, crime, wildlife, people and arcane: one card of each.}}

| Category | What it brings |
| --- | --- |
| Weather | Frost, drought, storms and long summers: the seasons turning |
| Natural disaster | Flood, earthquake, wildfire, a mine collapsing |
| Crime | Heists, robbery on road and rail, piracy, a smuggler's offer |
| Wildlife | A wolf pack, a boar in the crops, a dragon sighted, the Quiet Season |
| Conflict | Raiders, a border dispute, mercenaries for hire |
| People | Plague and the other illnesses, migrants, strikes, festivals |
| Market | Shortages, a glut, foreign demand, a tax levy |
| Industry | A bad smelt |
| Arcane | Ley surges, a curdled brew, a wandering wizard, the Blood Moon |

Weather and market cards are the common ones. Crime hits whoever is ahead.

## Illness

{{fig:flow:infirmary|third|Tend the Sick, the healer's job at the infirmary, cures a marker after the fact.}}

{{fig:plate:character-chr-06|margin|Doctor Elspeth Marrow, the physician who shrugs off Camp Fever.}}

{{fig:plate:event-camp-fever,plate:event-marsh-ague,plate:event-grey-pox,plate:event-plague|The four illnesses in order of reach: a party, a region, every town, a region hard.}}

Four cards make people sick, in order of reach: Camp Fever hits one travelling party, Marsh Ague one region, the Grey Pox every sizeable town on the map, and Plague a region hard. Each one names what blunts it, and it is always one of three things:

- a **Healing Draught** or a **Physic Tonic** in stock, spent;
- an **infirmary** with a fed **healer** in the town, which loses no worker to Marsh Ague or the Grey Pox and one worker fewer to any illness;
- the right **character** in the party — a physician shrugs off Camp Fever.

Tend the Sick, the healer's job at the infirmary, cures an illness marker after the fact ([People, food and unrest](07-people.md)).

## What could have prevented it

{{fig:tile:brick-house,tile:well,tile:watchtower,tile:palisade,tile:barracks|Brick houses, a well, a watchtower, a palisade and a garrison: what the cards name.}}

Every disaster card lists at least one thing a player could have bought in advance: brick houses ignore a frost, a well rides out a drought, a watchtower cancels one heist a game, an escort turns a robbery, a palisade and a garrison meet raiders at the gate. Those mitigations are not printed on the card. They are printed with every card in Annex II, *Events*, and gathered into one table in Annex I, *What could have prevented it*. If a card wipes you out, that table is where you find the name of the building you did not put up.
