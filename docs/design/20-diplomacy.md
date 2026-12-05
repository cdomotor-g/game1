# Diplomacy: embassies and the neighbours

Every town in this game already has neighbours. They share its road, charge it tolls, buy from its market and send their traders through its gate, and until now the only thing a player could feel about them was a price. This note proposes that a town can also stand to each neighbour as a **friend**, a **stranger** or an **enemy**, and that an **Embassy** is how it changes which. It is written as a proposal, **P-65** in the review, and it arrives as the game's first **expansion**, *Embassies*: `data/diplomacy.json` holds its numbers, `docs/js/diplomacy.js` plays them, and the printed book files it in its own annex so the base game does not move until the designer adopts it.

{{fig:plate:tile-trading-house|margin|The trading house reaches a neighbour along a route; the embassy reaches the neighbour itself.}}

## What it should teach

- **Talking is a thing a state does, with its own buildings and its own people.** Kings wrote to each other on clay three and a half thousand years ago, and the letters survive. Diplomacy is older than coin.
- **Trust is built a step at a time and broken in one move.** A Parley moves a stance one step; turning a neighbour hostile moves it all the way, for nothing. A table that plays a few rounds of this understands why treaties are written down and why they are kept in two copies.
- **What you bring tips the dice, but the dice are fair.** An envoy with empty hands is as likely to give offence as to make a friend. Gifts, an embassy in each capital and a trader at their gate are what make peace likely, and none of them makes it certain.
- **Be nice, hit back, forgive, be clear.** The computer players play tit for tat, the strategy that won Robert Axelrod's tournaments in 1980, so a player who deals with them learns it from the other side.
- **Nobody harms the messenger.** An envoy cannot be refused a hearing, and nothing in the rules lets one be taken. That is a rule older than any treaty.

## The three stances

Three, because the designer asked for friendly, neutral and hostile, and because a chit has two faces. A five-step ladder (allied, friendly, neutral, cool, hostile) was weighed and is two more meanings a table would have to remember for a distinction nobody would feel.

**Neutral is no chit at all.** It is the rules as printed: the spread is paid, tolls are paid, deals are made the way the base game makes them. That is the same move the market made when it gave *staple* goods a name: not a new rule but the absence of one, given a face so a player can point at it. A game that never builds an embassy is the base game exactly.

**Friendly** opens the market as if it were your own: your travellers trade there at the ledger price with no spread, and neither of you pays a toll on the other's roads. It is what a trading house does for its owner, granted to a neighbour.

**Hostile** shuts it. A hostile town's market will not trade with your travellers, nor yours with theirs; no deal is struck between you; and a leg of yours that enters their road pays that road's whole toll cap, however few of its hexes it crosses. Hostility costs both sides each other, and that is honest: most of history's quarrels between neighbours were embargoes, not battles. It gains a town one thing, and only once: **a trader caught on the wrong road**.

## Seizing a pack

A town may take up to {{diplomacy.seizure.units}} units of goods from the pack of an enemy's trader or merchant standing on its road or at its place, once a figure, and may turn a neighbour hostile and seize in the same turn. The figure then goes home empty-handed. That is the whole rule (P-65.2), and it is what makes the expansion the prisoner's dilemma its lesson names. In one round between two neighbours whose traders are on each other's roads: both keeping faith is worth 2 each (the round as friends); betraying a friend is worth 3 to the betrayer (the pack) and costs the betrayed 3; both hostile is worth nothing. Temptation beats reward beats punishment beats the sucker's loss, and keeping faith twice beats taking turns to betray. Those four numbers are checked.

It is a fixed count, not a share of the pack worked out, because nothing in this game halves. It needs no battle, because the road is the town's own and so are the people who keep it: a raid by soldiers with dice is a bigger expansion. And the answer to it is built in. The betrayer's own trader is still on its victim's road until its owner's next turn, so a victim that hits back at once takes as much as it lost. That is exactly what the computer players do.

**A stance is mutual.** One chit, between the two places, the same seen from either side. Real relations are lopsided often enough, but a chit that meant one thing to one player and another to the other is a chit two players argue over, and the lesson is clearer when what you do to a neighbour is literally done to you too.

## The Parley

The embassy's one job. An envoy speaks for your town to one neighbour, at most once a round each. It is scored the way a battle and a market are scored, so it costs a player nothing new to learn: two **blue** dice for your goodwill, two **red** for their grievance, and the table's additions on your side. Beat them by {{diplomacy.parley.margin}} or more and the stance steps one warmer; lose by as much and the envoy has given offence and it steps one colder; anything closer and nothing changes.

The additions are each read off something already on the table, because nothing on a board may remember anything: **a gift** (+1 for every full 10 coin of goods or coin handed over, priced at the neighbour's own ledger, to at most +3, and theirs whatever the dice say), **embassies exchanged** (+1 if they have one too), **a trader at their gate** (+1 if a figure of yours stands at their place) and **a wrong unmended** (−2 if your town owes them coin, a toll debt still on the table).

The odds are worked out from the dice, not sampled: `node tools/check-diplomacy.mjs` prints them and the expansion's annex prints the same table. With nothing added a Parley is about a quarter warmer, a quarter colder and half no change; with everything added it is three times in four a step warmer and almost never an insult. The margin of {{diplomacy.parley.margin}} is what sets that spread: smaller and an empty-handed envoy would make friends too easily, larger and nothing a player brings would be enough.

## The computer players, and the tournament

The computer players play tit for tat (`computerPlayers` in `data/diplomacy.json`): never turn a neighbour hostile first, court a stranger with a gift when one can be spared, hold the spears face when wronged, and send an envoy to make peace after {{diplomacy.computerPlayers.forgiveAfterRounds}} rounds. They also **reciprocate**: no second gift goes to a neighbour until that neighbour has sent an envoy back.

That last rule was not in the first draft, and the check found why it has to be. `tools/check-diplomacy.mjs` plays a small Axelrod tournament - tit for tat, always hostile, never parleys and a backstabber who turns hostile every fourth round, every one against every other over a whole game. Without reciprocity, a town that **never sent an envoy at all** won it: it let its neighbours pay for the friendship and paid nothing. That is the free-rider problem, and a real one, so it went into the review as a finding (R-129) rather than being tuned away. With reciprocity, tit for tat wins the tournament again, but the free rider still beat it head to head by a little, because turning hostile gained a town nothing and friendship is a thing two towns share.

So the tournament now has seizing in it, and two betrayers to try it: the backstabber, and one that **betrays every friend** it makes the moment it has made one. Tit for tat still wins. Both betrayers come last, because a betrayal pays once and is answered at once, and then the markets are shut. The free rider falls back a long way, because the betrayers take its packs and it never courted the friends who would answer for it. Head to head it still edges tit for tat by a point and a half: somebody has to pay for the first gift, and that is the free-rider problem as it really is, not a fault in the dice. It stays in the review as R-129.

## The lessons

Six entries in the Commonplace Book (design note 18, L-57 to L-62) go with the expansion, attached to the Embassy and to the Parley job, so the explorer's *What this teaches* fold shows them beside the thing:

- **Letters between brothers** (L-57): the Amarna letters, the foreign office files of two pharaohs, about 1360 to 1330 BC.
- **The treaty of Kadesh** (L-58): one of the oldest peace treaties whose words survive, in both kings' copies.
- **A friend of the foreigners** (L-59): the Greek *proxenos*, the ancestor of the honorary consul.
- **Guest-friends** (L-60): *xenia* in Homer, told honestly as legend around a real custom. It ties the expansion to the Odyssey campaign.
- **Do not harm the messenger** (L-61): Greek heralds, Herodotus's Spartans, and Article 29 of the Vienna Convention.
- **Tit for tat** (L-62): Axelrod and Rapoport, and the four rules that won, which are the rules the computer players play.

Each names the Australian Curriculum v9.0 outcomes it touches, read off the curriculum's own Year 7 pages when it was written: Year 7 History (AC9HH7K12, contacts and conflicts between ancient societies, "resulting in developments such as ... peace treaties", is the one most of them share) and, for tit for tat, Year 7 Probability (AC9M7P01).

## What it does not do

- **No war.** There is no battle between towns. A hostile town may seize a fixed count of goods from an enemy's trader on its own road, and nothing more; a raid with soldiers and dice is a bigger expansion.
- **No alliances of three.** A stance is between two towns. A bloc of friends is simply a set of pairs.
- **No change to the base game.** Untagged, nothing moves. A table that does not own *Embassies* never sees a chit.

## Open

- Whether seizing a pack stays (P-65.2): it makes the Parley a true prisoner's dilemma and gives the free rider something to fear, at the price of a rule that a gentle table might never want to use.
- Whether a stance should be one-sided after all, for the Atlas, where an empire and a city-state are not equals.
- What the chits look like: the olive branch and the crossed spears are named in the data and drawn nowhere yet.
