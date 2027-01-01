# Quests and campaigns

A quest is a card you may take or leave; a campaign is a story the whole table plays through in order. This chapter is how a quest reaches you and what accepting it means, and the rules that every campaign shares. Each campaign's own rules, board, cast and chapters are in its annex — Campaign I, Homer's Odyssey, is Annex III.

{{fig:plate:character-chr-09,plate:monster-polyphemus,plate:monster-mire-strangler,plate:item-lantern|frieze}}

## Quests

{{fig:plate:tile-mill,plate:monster-stone-boar,plate:tile-well,tile:inn|The miller's debt, the boar of Sardinia, the well at Siwa, and the inn where a rumour costs 5 coin}}

There are {{count:quests.quests}} quests in the deck, from an errand with a wage to a campaign quest that shapes a game, and every one is in Annex II, *Quests*. A quest reaches you in one of three ways:

- a **notice** on your town hall. {{rules.quests.notice}}
- an **omen** on a discovery roll, which draws the top card of the quest deck ([Discovery and encounters](11-discovery.md));
- a **rumour** at any inn: pay {{rules.quests.rumourCoin}} coin and draw the top card ([The map and travel](08-the-map-and-travel.md)).

1. **Read the card aloud**, and accept or decline it on the spot. A declined card goes to the bottom of the deck for somebody else. A card that prints a level (*level 2* in its top line) may not be accepted below it: it goes to the bottom as a declined card does ([A hero's career](16-a-heros-career.md)).
2. **An accepted quest sits face up beside your board** until it is done or given up. It takes no kit slot. A party carrying a quest the road's owner accepted pays that owner no toll.
3. **Do what the task says.** A delivery is done when the goods change hands at the place named, carried there by your hero or your trader; a fight is done when the thing named is resolved; a task with a limit is done inside the rounds it names, counted from the round you accepted it. {{rules.quests.lapse}} *The nearest settlement that is not yours* is the one nearest your town by road.
4. **Take the reward** printed on the card: coin, victory points, mana, an item, or a standing favour — free beds at one inn, a cheaper survey, a discount — that lasts as the card says.
5. **Take the deeds.** A quest done is worth its complexity in deeds toward your next level — see [A hero's career](16-a-heros-career.md).
6. **Giving up** costs nothing but the deeds, and the card leaves the game unless it says otherwise.

A **campaign quest** has stages, taken in order, each with its own task and its own reward; the card prints the stage names and what the whole thing pays, and the tasks are in Annex I, *The campaigns, stage by stage*. Some stage rewards stand for the rest of the game — a route surveyed, a pass proved — and the card says so. Every stage done is worth the campaign quest's complexity in deeds.

A card that **shuts a monster in a cave** (*The Bull in the Hill*) puts a cave tile on the hex its task names when you accept it, or uses the cave tile already there. The monster is inside, and never comes out. End a leg on that hex and go in with a lit torch or lantern: your hero meets it in place of the draw on the cave table, and has gone in to fight. Only the hero of the player holding the card may go in. If your hero falls there, they lose what any fallen hero loses and are nursed for nothing at the settlement they are carried to; the card stays yours, the monster heals to its full health, and your hero may go in again on a later day. You may give the card up at any time but the middle of the fight. When the card is done or given up, the tile stays as an ordinary cave. If you have no hero, or no road out of your town has a hills or mountain hex, put the card on the bottom of the deck and draw again.

**The Minotaur at home.** In a game with the Labyrinth, the Minotaur stands in the round chamber from the first day. He never leaves it. A game with no maze keeps the cave rule above exactly as it is.

1. *Looking is free.* Anybody may walk in, look at him and walk out again. It costs no hours, and he does not strike first.
2. *Fighting is your choice.* Your hero must be at home and not in another fight. Any level will do, and no quest card or torch is needed. It is an ordinary battle: one round a day, the first on the day you begin.
3. *After the first blow,* only a hero faster than he is (pace 5 or more) can run. He does not follow. If you run, he heals. You may begin a fight with him once a day.
4. *If your hero falls,* they lose what any fallen hero loses, and are nursed at home for nothing, 2 health a round. He heals, and you may try again.
5. *There is one Minotaur.* Once he is slain he is gone for the rest of the game, and the chamber stays empty. Whoever slew him scores 1,900 points, 100 more for each wound he dealt, and up to 4 mana.
6. *The quest card* (*The Bull in the Hill*) puts no cave on the map in such a game, and holding it keeps nobody else out. It pays when your hero slays him. If your hero has slain him already, it pays the moment you accept it. If another player slew him, the card leaves the game and you draw another.
7. *Computer players* never go in, and are never dealt the card.

**Townsfolk with jobs.** In a game with townsfolk, {{count:townsfolk.people}} people stand about your own town, and each has two jobs to give. So far only the 3D game has them.

1. *Talk.* Talking costs nothing. Take the job or walk away. Your hero holds one job at a time, finishes at most one a round, and may put a job back for nothing and ask for it again.
2. *Do it.* A job is an errand, a puzzle, a choice, a danger or a long story, and its difficulty is marked from 1 to 4. No wrong answer ends a job: after {{townsfolk.rules.helpAfter}} wrong tries the person shows you how they would do it.
3. *What it pays.* The coin, goods and deeds the job prints, and a mark beside its kind.
4. *Grow by what you do.* The 3rd, 9th and 18th mark of a kind raise one track: errands burden by 2, puzzles wisdom by 1, choices charisma by 1, danger health by 1.
5. *Grow by what you choose.* A danger gives 1 free point and the long story 2. A rise on any track costs 1 point, the next 2, then 3, then 4.
6. *For this game.* These rises stop at {{components.board.track.to}} and are not written on the record sheet. The deeds are.

**Raiders who give warning.** In a game with raiders, they come to your own town. So far only the 3D game has them.

1. *The warning.* Between rounds 5 and 8, and then every 8 to 12 rounds, you are warned at dawn. They come the next dawn. The event card *Raiders* is such a warning too, unless it is before round {{raids.when.firstWarning[0]}} or within {{raids.when.restAfter}} rounds of their last visit.
2. *The day.* Bar the gate (1 log and 2 hours: +2 against the first wave). Arm the watch ({{raids.ready[id=watch].cost.coin}} coin: +1 against every wave). Hide the goods (2 hours: you can lose only half as much). Call in up to {{raids.ready[id=call].friends}} townsfolk you have done a job for (+1 each). Or pay them {{pct:raids.payOff.share}} of your purse, and at least {{raids.payOff.least}} coin, and there is no fight.
3. *The fight.* There are {{raids.waves.best}} waves, and you win by holding {{raids.waves.win}}. Before each you see what the raiders are doing and pick one of {{raids.choices}} answers; the right one adds {{raids.town.answer.add}}. Each side rolls a die and adds its strength, and the town holds on equal or better.
4. *Strength.* The town's is 1, and 1 more for each of these: a hero at home, that hero at strength 5 or more, a weapon in their kit, a palisade, a watchtower, any soldiers. The raiders' is {{raids.foes[id=mudlarks].strength}}, then {{raids.foes[id=saltjackets].strength}} from the second raid and {{raids.foes[id=crows].strength}} from the fourth.
5. *Win* and you take the coin they drop, {{raids.win.deeds}} deeds and a mark for danger.
6. *Lose* and they take {{pct:raids.lose.share}} of your coin and goods, your hero loses {{raids.lose.hurt}} health, and one building, never the town hall, stands idle until it is mended for half the work of building it.

{{fig:map:earth-mediterranean|wide|The Mediterranean, whose places the quest cards name}}

Place names on the quest cards are the Mediterranean's; a campaign board brings quest cards of its own or none.

### Story quests

{{fig:plate:character-chr-09|margin|Odysseus; a story quest sets his voyage out beside your town}}

A **story quest** is a whole campaign dealt as one quest card and played beside your town. {{rules.quests.story.rule}}

The first is *{{quests.quests[id=the-long-way-home].name}}*, which plays {{campaigns.campaigns[id=homers-odyssey].name}}. Played beside a town, the story's cards are turned and played exactly as in campaign mode below, its party moves on the campaign's own board, and nothing in it touches another player, their town or the event deck. If the rounds run out first, the chapters finished have paid their deeds and the story simply stops.

## Campaign mode

{{fig:plate:character-chr-21|margin|Athena; a campaign says where the party is and what happens there}}

The game has two ways to be played, chosen at setup ([The game](01-the-game.md)). **Free play** is any board, every deck shuffled, and victory points scored as you go. A **campaign** is one story chosen at setup: it names its board, deals its cast, and its cards are read in order rather than shuffled. The economy, the market, travel and battle run exactly as in free play; the campaign says where the party is and what happens there.

### Setting a campaign up

{{fig:card:CHR-09,card:CHR-19,card:MON-15,card:MON-17|A campaign's cast and monsters carry its mark beside the card code, to be found by the corner}}

1. Choose a campaign from the annexes. Set out the board it names.
2. Deal its cast as its annex says. Every character and monster a campaign brings is a card in its own deck, marked with the campaign's mark beside the card code, so it can be found by the corner; in free play those cards deal like any other.
3. Sort the campaign's cards by chapter and stack them face down, chapter 1 on top.
4. Everything else is set up as in free play and every other deck is shuffled — but the event deck is drawn only when a campaign card says so.
5. Do whatever else the campaign's own setup says: a spare board for a fleet, stores written on a ledger, a party stood at its first place.

### Playing one

{{fig:plate:monster-sirens|third|The Sirens; the dice decide the price of a chapter, never its outcome}}

- **Turn a card when the story reaches it.** The card before it says when. On a campaign board, the card before says how many legs the next takes, and no leg rolls for discovery unless a card says so. The board shows where the story is; it does not measure the journey.
- **Read the passage marked *read aloud* first**, then do what the card says under *play*. What the card costs is printed beside it.
- **A card never offers a fork the story did not take.** Where the story chose, the card says what was chosen and the table does the same. What the dice decide is the price — figures lost, health lost, rounds spent — never the outcome.
- **A chapter that goes wrong** — the hero at 0 health with the story unfinished, a ship lost that the story does not lose — is replayed from its first line, keeping the figures the party has lost; the hero stands again at half health, and the foes stand again whole. A chapter that goes wrong a second time is passed at the price it has cost: the hero stands at 1 health and the story goes on. Where a card's own replay would leave nothing to replay with, it is replayed with the ship and crew as they stood when it began. The story has one ending.
- **When the chapter is done, turn the next.**

### Winning a campaign

{{fig:plate:character-chr-16|margin|Penelope; the story has one ending, and the table brings it home together}}

A campaign is won by the table together, as its own *victory* says: the last card turned and finished within the game's {{rules.victory.gameLengthRounds}} rounds. The three free-play conditions are not scored, and nobody scores against anybody. If the rounds run out with a card unturned, the story has not been brought home.

### The campaigns

{{fig:icon:campaign-homers-odyssey|margin|The mark of Campaign I, Homer's Odyssey, as it prints on its cards}}

| | Campaign | Where |
| --- | --- | --- |
| I | {{campaigns.campaigns[id=homers-odyssey].name}} — {{campaigns.campaigns[id=homers-odyssey].subtitle}} | Annex III |

Each campaign's annex holds everything a table needs to play it: the rules it adds, its board with the regions and places the cards name, its cast and its monsters with their full pages, every chapter card in order with its passage to read aloud, and what the campaign teaches.
