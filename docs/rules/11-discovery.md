# Discovery and encounters

The land does something back. Every time a figure, a party or a vehicle ends a leg, a d20 on the table for the ground it stopped on says what: nothing, most often; a merchant, a traveller, bandits, a trace worth surveying, a cave, a monster, or an omen. This chapter is the roll, every result, and how a living thing you meet is run.

{{fig:plate:monster-gravel-wyrm,plate:vehicle-veh-08,plate:item-binoculars,plate:character-chr-04|frieze}}

## The roll

{{fig:board:minimap-marsh|half|A marsh sheet: the hex the leg ends on is the one rolled for, never each hex crossed.}}

{{fig:terrain:grassland,terrain:forest,terrain:desert,terrain:mountain,terrain:marsh,terrain:river|Read the table by the terrain letter; desert, mountain and marsh grow monsters.}}

1. When a leg ends — a day leg or a night leg — roll a {{discovery.die}} on the discovery table for the hex you stopped in. One roll for the leg, never one per hex crossed.
2. Read the table by the hex's terrain letter. A hex with a road or a rail line on it uses the road or rail table instead of its ground.
3. Do what the result says. A result that persists — a monster, a trace, a cave, a quest site — is marked on the hex with a tile or a figure so the whole table can see the world filling in.

The tables are in Annex I, *Discovery tables*. Roads grow merchants, travellers and bandits; desert, mountain and marsh grow monsters; a trace is rare everywhere, because discovery is what you find when you are not looking. Surveying, foraging and hunting are jobs of their own, and a discovery roll never stands in for one.

### Moving the bands

{{fig:plate:item-lantern|margin|A lit lantern under a Blood Moon lets a party withdraw before the encounter begins.}}

Each table's monster band can be widened or shrunk. A band widens by claiming that many rolls below its printed bottom; it never claims 1 and never claims 20, which is always the omen. A band shrunk past its own top simply does not occur. The modifiers stack.

| When | The monster band |
| --- | --- |
| The roll after a night leg | widens by 1 |
| Within one hex of any settlement | shrinks by 2 |
| While Blood Moon is in play | widens by 3 |
| While the Quiet Season is in play | shrinks by 2 |

A party with binoculars may re-roll one discovery roll a round and keep the second. A party with a lit lantern under a Blood Moon may always withdraw before a monster encounter begins.

## The results

{{fig:plate:monster-mire-strangler|margin|A mire strangler, drawn until the monster's ground includes the hex.}}

{{fig:plate:event-caravan-robbery,plate:item-torch,plate:item-coil-of-rope,plate:event-piracy|Bandits on the road, a cave entered by torchlight, rope spent on a hazard, pirates.}}

**Nothing.** {{discovery.results[id=nothing].summary}}

**Travelling merchant.** Shuffle the items deck and the potions deck together and deal {{rules.market.merchantStock.roadside}} cards face up; that is his stock, at base value plus a tenth. He has also heard prices: learn the current price of one commodity family in the nearest settlement.

**Traveller.** News on the road. Look at the top card of the event deck and put it back, or look at the top card of the quest deck.

**Bandits.** Strength 2, plus 1 for every full 500 kg of cargo the party carries. Fight them, or pay a toll of a quarter of the value of what you are carrying. An escort — a soldier or a hireling — rolls first.

**Monster.** Draw from the monster deck until the drawn monster's ground includes this hex's terrain, shuffling the others back. A monster card marked unique is not in the deck this roll draws from: set the unique cards aside when you build the deck. A unique monster is met only where a quest, a campaign card or an event card names it. The Minotaur is also met at home, in the round chamber of the Labyrinth. Deal the drawn monster onto the encounter board and resolve it — [Monsters and battle](12-battle.md).

**Trace.** Something worth digging showed in a cutting or a stream bed. Put a trace tile on the hex: a survey here is at +2 until the deposit is found or ruled out.

**Cave mouth.** Put a cave tile on the hex. A party with a lit torch or lantern may enter, now or on any later visit; entering resolves one draw on the cave table — hazard, nothing, a trace, a monster, a hoard or an omen. A cave once emptied is marked spent and becomes a known camp ([The map and travel](08-the-map-and-travel.md)).

**Omen.** Something stranger than the road. Draw the top card of the quest deck; accept it or put it on the bottom ([Quests and campaigns](15-quests-and-campaigns.md)).

**Hazard.** A washed-out track, a sand-slip, rotten ice. The leg ends here, and each character takes 1 damage unless the party discards a coil of rope or lets one tool take 4 wear.

**Pirates.** A black flag at sea. Before your next leg you answer it one way: pay, run or fight.

1. *Pay.* They take {{pct:pirates.toll}} of what you carry aboard: that share of the goods at base value, and that share of the coin. Goods go as whole tokens, the dearest that fit the share first, and coin makes up what they fall short.
2. *Run.* You get away, and your next leg is sailed at half pace.
3. *Fight.* Deal the crew onto the encounter board like a monster: H {{pirates.foe.health}}, S {{pirates.foe.strength}}, A {{pirates.foe.armour}}, P {{pirates.foe.pace}}. Your hero fights from the deck, and the wounds you take come off the hull; aboard a ship that is not yours, you take them yourself. Beaten, the crew scores its bounty as a monster does. It gives no mana.
4. *Cut the ropes.* Their grapnels hold your ship, and once a fight has begun a ship leaves it only by cutting them. You may do so on any day, whether or not that day's exchange has been fought, and it always works. First they get one free swing: roll an exchange as usual, but if you win it you wound nobody. Then, if your ship is afloat and you are standing, you are clear: you win nothing, lose none of your cargo, and your next leg is sailed at half pace. A ship whose running pace beats theirs goes free at once, with no swing and no half pace.

**Flotsam.** A wreck, or the leavings of one. Gain 2 units of one commodity, chosen at random from the *Commodities* table in Annex I, and rolled again if it is livestock.

**Hoard.** Something laired here once and left in a hurry. Gain 20 coin and one card dealt from the items deck and the potions deck shuffled together.

> **Open.** Bandits print a strength and nothing else. Until they are given a card: they fight with armour 0, one exchange settles it, and a party that loses the exchange pays the toll as well as the wound.

## Running an encounter

{{fig:card:MON-05|margin|Set the tracks from the strip, H, S, P and M; A is printed and does not move.}}

{{fig:board:player|wide|The encounter board is a spare player board; the card goes in the IN PLAY recess.}}

A discovery roll that turns up a living thing hands it to the **encounter board**, the spare player board every table prints ([On the table](02-on-the-table.md)):

1. Shuffle the deck the result names — monsters for a beast, characters for a stranger on the road — and deal one card face up into the board's IN PLAY recess.
2. Set the board's tracks from the card's strip, exactly as a player sets their own: H, S, P and M. Armour is printed and does not move. A monster's V columns are its **bounty**: set them to its S plus its H, times {{pts:score.monster.per}}.
3. The player to the left of whoever drew it runs it, as a player who is not a person. It now has everything a player has.
4. Every wound a monster deals to anybody puts its V columns up {{pts:score.monster.perWound}}, so a beast that has been savaging a party is worth more to whoever finally brings it down.
5. When the encounter ends, put the card away: back into its deck; onto the hex as a lair, if the monster is left unresolved; or into the winner's hand, if it was befriended, enslaved or domesticated. Clear the board, its V columns back to 0. Nothing is written down; a lair met again starts again at its S plus its H.

A monster left on its hex is a **lair**. It attacks any party that ends a leg there, and event cards may move it. The wild accumulates.

**A trader alone.** A porter, a carter or any worker sent with cargo is not a party. Met by a monster, it fights one exchange at strength 0 on its two dice; if it loses, the monster scatters {{pct:rules.conflict.lootFraction}} of the cargo, the dearest token first, and goes on its way. That is the road's cost, and a cheap cargo is the way to risk little. An **escort** — a soldier, or a hireling from an inn — turns the monster away before the fight begins, as it turns a thief away, and eats every round of the journey for it.

{{fig:plate:character-chr-17|margin|A stranger off the character deck, run by the player to the left.}}

A stranger dealt from the character deck is a character like any other, run by the player to the left for the length of the encounter. What they want of you is theirs to say.
