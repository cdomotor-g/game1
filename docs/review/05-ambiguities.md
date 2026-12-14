# Ambiguities and edge cases

Places where two careful tables would rule two ways. None of these stops a game; every one of them starts an argument, and an argument at the table is a rule the book failed to print. The *Open* notes the chapters already carry are re-examined here, because an interim rule is only worth printing if it holds.

{{fig:plate:monster-cinder-wolf,plate:tile-manor,plate:event-raiders,plate:talisman-tal-06|frieze}}

### R-20 · How much the board sells in round one

**Severity** unclear · **Where** Law 3.5, 3.5.3: Setting up, *Prices at the start* · **Status** Corrected

**As printed.** The board sells at most what this round's red dice rolled, and the dice are first rolled in the Market phase at the end of round one. Before that, the cap was undefined: nothing, or anything.

**Fix.** The setup chapter now rolls two red dice for each commodity the first time its token is seated, before the first Market phase, and that is the board's stock until the market has been rolled. It is what the digital twin has always done.

### R-21 · Who goes first

{{fig:card:CHR-01,card:CHR-02,card:CHR-03,card:CHR-04|Four character cards; the strip prints the coin and health the proposal reads.}}

**Severity** unclear · **Where** Law 3.6, 3.6.2: Setting up; Law 4.2, 4.2.3: The round · **Status** Open, with a proposal

**As printed.** Two chapters say the first player is not decided and tell the table to agree one. The first player draws the first event, spends hours first, buys from the board first — and from round {{events.deck.lateGame.round}} draws a second event card.

**Fix.** The poorest purse goes first: the character card printing the least coin, then the least health. It costs nothing and pays the player the deal handed the hardest start — P-12.

### R-22 · The leader, and the region a card hits

{{fig:map:earth-mediterranean|wide|The Mediterranean names its regions, seas among them; the d20 is rolled against them.}}

**Severity** unclear · **Where** Law 10.2, 10.2.8: Events, *What a card says* · **Status** Corrected

**As printed.** A crime card hits the leader; a local card hits a region, rolled for. Neither is defined. The interim rule counts victory points by the first chapter's count, which R-01 found does not exist yet, and numbers "the board's regions", which the drawn map prints. The Mediterranean, the board now played, names {{count:maps.[id=earth-mediterranean].regions}} counting its seas — more than a d20 has faces. (When this was first read the board was the Korvane Reach, which names thirteen.)

**Fix.** The leader is the player with the most points under P-01, ties to the fuller purse. A region is rolled on the discovery d20 against the regions the map prints, rerolling above the count — P-12. The region half is now in the chapter: a card that names a region rolls among the land regions only, numbered alphabetically, on the d20 — with the survey d6 beside it on a board with more than twenty, the Mediterranean among them, adding twenty on a 4 to 6. The leader half is in the chapter too, now that P-01 keeps the score on the V columns as it is earned: the leader is whoever's columns read highest, ties to the fuller purse, then the first player.

### R-23 · Mana held past the top of the M track

{{fig:plate:talisman-tal-01,plate:talisman-tal-02,plate:talisman-tal-03,plate:talisman-tal-04,plate:talisman-tal-05|The talismans, each adding its own M to a track that stops at fourteen.}}

**Severity** unclear · **Where** Law 13.1, 13.1.1.2: Mana, talismans, spells and potions, *Mana* · **Status** Proposed

**As printed.** Your M track may climb to the M on your card plus the M of every talisman in your slots. An elf holds {{peoples.peoples[id=elf].manaStorage.innate}}; a crystal phylactery holds {{items.items[id=talisman-crystal-phylactery].manaCapacity}}; there are four slots. An elf with four phylacteries may hold 43 on a track that stops at {{components.board.track.to}}.

**The problem.** The board is the game's ceiling, and every other number in the game was cut down to fit under it. This one was not, and the chapter tells a player to walk a token off the top of a printed track.

**Fix.** The top of the M track is the most mana any character holds, however many talismans it carries — P-13.

### R-24 · How a party fights

{{fig:plate:event-wolf-pack|third|A party meets a wolf, and the chapter does not say who fights it.}}

**Severity** unclear · **Where** Law 12.2: Monsters and battle, *The battle roll*; Law 12.6: *Fighting other players* · **Status** Proposed

**As printed.** Against a monster, "you" add up your strength, your gear and two dice, and the wound comes off "the loser's H track". Against another player, "each side totals its figures". A party of a hero, a soldier and a hireling meets a wolf: whether all three strengths are added, or one figure fights, and whose track takes the wound, the chapter does not say. The bandits result says an escort "rolls first", which is a third reading.

**The problem.** Under the totalling reading a party of four is unbeatable by anything in the deck, and hirelings become the whole of the combat game (R-18). Under the single-fighter reading an escort is a second body and nothing more. The two readings are not close.

**Fix.** One figure fights each exchange, named before the dice; every other fighting figure in the party adds one to the total; the wound lands on the fighter. An escort is the fighter in the first exchange, which is what "rolls first" meant — P-14.

### R-25 · Raiding a town with nobody in it

{{fig:tile:watchtower|margin|The watchtower cancels the raid whether or not anybody is home.}}

**Severity** unclear · **Where** Law 12.6, 12.6.2: Monsters and battle, *Fighting other players*; Law 10.3.1.9: Events, *Raiders* · **Status** Proposed

**As printed.** Each side totals its figures; the winner takes {{pct:rules.conflict.lootFraction}} of the loser's stockpile. A town with no garrison and no hero totals nothing and rolls two red dice; a town has no H track for the wound to come off; and whether it can lose the roll at all, and what its attackers lose if it wins, is unsaid.

**Fix.** An undefended town is raided without a roll, and the wound of a defended one lands on the defending figure, as P-14 has it. A watchtower cancels the raid either way.

### R-26 · A stranger on the road

**Severity** unclear · **Where** Law 11.3, 11.3.3: Discovery and encounters, *Strangers* · **Status** Proposed

**As printed.** A stranger dealt from the character deck is run by the player to the left, and "what they want of you is theirs to say". That player may choose to have the stranger attack, rob, trade, or walk on, and nothing bounds the choice.

**Fix.** A short table for what a stranger is doing there, rolled by the player who runs them — P-16.

### R-27 · Flotsam

**Severity** nit · **Where** Law 11.2, 11.2.11: Discovery and encounters, *The results* · **Status** Proposed

**As printed.** Two bulk of one commodity "chosen at random" from a table of {{count:commodities.commodities}} rows, with no die named that reaches sixty-six.

**Fix.** Roll the discovery d20 for the tens and a d6 for the units, and read down the table, rerolling past its end — P-16.

### R-28 · A vehicle "in use"

{{fig:plate:vehicle-veh-05|margin|A ship at harbour with a full hold; in use, or laid up.}}

**Severity** unclear · **Where** Law 9.7, 9.7.3: Trade and the market, *Moving goods* · **Status** Proposed

**As printed.** Upkeep is paid each round the vehicle is in use. A ship that sits at a harbour with a hold full of wine is either in use or laid up, and {{transport.modes[id=ship].upkeep}} coin a round turns on the word.

**Fix.** In use is any round it moves or holds cargo — P-16.

### R-29 · A dagger beside a sword

{{fig:plate:item-sword,plate:item-dagger|Sword and dagger in one slot; one is swung and one wears.}}

**Severity** unclear · **Where** Law 14.4, 14.4.1: Heroes, vehicles and gear, *Kit* · **Status** Proposed

**As printed.** A dagger sits in a slot with another weapon. Gear is "your weapon's battle number", singular; nothing says whether the dagger's +{{items.items[id=dagger].battle}} is added to the sword's, or whether both wear.

**Fix.** One weapon is swung in an exchange and one weapon wears; the dagger is the one you swing when the sword breaks — P-16.

### R-30 · The manor's fifth bed

{{fig:tile:manor|margin|The manor tile; four beds and a specialist's, or five in all.}}

**Severity** nit · **Where** Law 7.1, 7.1.4: People, food and unrest, *Workers*; Law 6.6.4.1: housing · **Status** Proposed

**As printed.** A manor lodges {{buildings.buildings[id=manor].housing}} workers and {{buildings.buildings[id=manor].specialistHousing}} specialist. A specialist is a trained worker, who already had a bed. Whether a manor lodges five, or four of whom one may be a specialist, is not said.

**Fix.** Five, and one of them must be a specialist — P-16.

### R-31 · What a figure carries

**Severity** unclear · **Where** Law 14.2, 14.2.1: Heroes, vehicles and gear, *Burden: what a figure carries* · **Status** Corrected · the designer ruled that everything carried has a mass in kilograms and no other unit, 2026-12-14

**As printed.** A figure's Burden, printed on its card, is the kilograms of items and coin it can take on. The figure table also gave every figure a *carries* number — a hero 3, a merchant 4 — in units of nothing the chapter names. It is bulk, the measure of cargo, but no rule says a figure may carry cargo at all.

**Fix.** A figure may shoulder that much bulk of goods as cargo, beside its kit — P-16.

**Corrected.** The *carries* number is gone. What a figure carries is its Burden and nothing else: kilograms, off its card, or off its people for a figure with no card. Goods past that are cargo on a vehicle, weighed in the same kilograms — P-16 as amended.

### R-32 · A fifth soldier

**Severity** nit · **Where** Law 7.5, 7.5.1: People, food and unrest, *Soldiers* · **Status** Proposed

**As printed.** A barracks holds {{buildings.buildings[id=barracks].garrison}} soldiers without a bed of housing. Where the fifth lives, and whether a soldier on the road needs a bed at home, is not said.

**Fix.** A soldier past the garrison keeps the bed it had as a worker — P-16.

### R-33 · Which vehicle card

{{fig:card:VEH-07,card:VEH-08,card:VEH-09|Three cards of the vehicle deck, not equal, drawn blind for the same inputs.}}

**Severity** unclear · **Where** Law 14.5, 14.5.3: Heroes, vehicles and gear, *Vehicles* · **Status** Open, with a proposal

**As printed.** Build a cart and draw from the vehicle deck until a cart turns up. The deck is small and its cards are not equal, so the draw hands one player a better cart than another for the same inputs.

**Fix.** Choose. The cards of a mode are the models a yard can build; a player building one names it — P-17.

### R-34 · The monster nobody finished

{{fig:plate:monster-ash-drake|margin|A drake left on its hex is a lair, and mends a health a round.}}

**Severity** unclear · **Where** Law 12.2, 12.2.7: Monsters and battle, *The battle roll* · **Status** Open; the interim rule holds

**As printed.** A monster neither fled nor felled waits on its hex at the health it has, as a lair.

**The reading.** The interim rule is the right one and should be promoted from an *Open* note to the rule, with one addition: a lair mends one health a round, so a dragon cannot be worn down over ten rounds by a party that walks away whenever it loses — P-17.

### R-35 · A trade across the map moves coin, and then what

**Severity** unclear · **Where** Law 9.5, 9.5.1: Trade and the market, *Who may trade with whom* · **Status** Proposed

**As printed.** Trading houses joined by a route trade "at any distance", and Farspeak strikes a bargain across the whole board. Whether the goods change hands where they lie, or arrive in the buyer's town, is not said, and a hundred bulk of stone that teleports is a haulage rule with a hole in it.

**Fix.** Coin moves at once; goods change owner where they stand, and the buyer hauls them — P-16.

### R-36 · The survey difficulty nobody rolls against

{{fig:plate:tile-mine|margin|A mine on a deposit whose survey difficulty no rule has read.}}

**Severity** unclear · **Where** Law 6.5, 6.5.3.3: The economy, *Deposits*; Law 8.2, 8.2.1.2: The map and travel, *Surveying* · **Status** Open, with a proposal

**As printed.** Every deposit carries a survey difficulty, from {{deposits.deposits[id=clay-bed].surveyDifficulty}} for a clay bed to {{deposits.deposits[id=mana-vein].surveyDifficulty}} for a mana vein; the survey rule rolls a d6 against fixed thresholds and never reads it.

**Fix.** Once deposits are drawn at survey (P-04) the difficulty has a job: a drawn token whose difficulty the roll did not reach goes face down on the hex as a trace, to be surveyed again — P-04.

### R-37 · Peat bogs and sand bars

**Severity** unclear · **Where** Law 6.5, 6.5.4.2: The economy, *Deposits* · **Status** Open, with a proposal

**As printed.** Both are dealt as deposit tokens, and the jobs that cut peat and dig sand need no deposit and draw none down, so finding one changes nothing.

**Fix.** Make them the site of those two jobs, with no yield to draw down — P-18.

### R-38 · Workers on bare ground

**Severity** unclear · **Where** Law 5.2, 5.2.2.3, 5.2.3: Effort and jobs, *Worker slots* · **Status** Open; the interim rule holds

**As printed.** No worker cap is given for a job on a bare hex or on a figure; the interim rule allows a bare hex the {{rules.construction.workersPerSiteDefault}} workers a construction site takes.

**The reading.** The interim rule is sound and should become the rule, as a number in the data rather than a sentence in a note — P-18.

### R-39 · A quarter of the value of what you are carrying

{{fig:plate:event-caravan-robbery|third|Bandits take a quarter of the cargo; at which ledger is the question.}}

**Severity** nit · **Where** Law 11.2.4: Discovery and encounters, *Bandits* · **Status** Proposed

**As printed.** The toll is a quarter of the cargo's value; pirates take three tenths. Value at which ledger — the last town's, the next one's, or the base — is not said, and the three can differ by half.

**Fix.** Base value, the figure printed on the token's row in Annex I — P-16.

### R-64 · Unrest had no top

{{fig:board:minimap-hills|third|The unrest track on a town's mini-map: 0 to its ceiling, with the riot and leaving rungs marked.}}

**Severity** unclear · **Where** Law 7.3.1: People, food and unrest, *Unrest* · **Status** Corrected

**As printed.** Unrest rose one for every unfed mouth and nothing said how high it could go. Game 3 ran one town up to 7 (R-60). A count kept on a table needs a track, and a track needs a top.

**Fix.** The town's unrest is kept by a bar on its mini-map, and the track runs 0 to {{rules.population.starvation.unrestCeiling}}: a rise that would take it higher is lost. That is the same height as a population digit, so the two sides of the sheet stand level. Who leaves and when is the rule P-22 settled and is unchanged; above {{rules.population.starvation.workerLeavesAt}} the only thing more unrest does is take longer to clear. The engine stops at the same rung.

### R-65 · A hard board with pencil lines on it

**Severity** unclear · **Where** Law 2.7: On the table, *Mini-maps* · **Status** Corrected

**As printed.** The mini-map's two panels were ruled rows to write in — ORDER, ROUND and MORALE for a fight, BUILT, GARRISON and STORES for a town — and the footer had a pencil blank for the map hex. The sheet is meant to be a hard board like the player board, which nobody writes on, and every row copied something the table already had: a fight runs on the encounter board, what is built is the tiles on the cells, soldiers are pieces; and no rule anywhere uses morale. Nothing on the sheet said which settlement it was.

**Fix.** The mini-map is made the way the player board is, with the player board's own laser-cut frame. A pocket top left takes the settlement's town card or port card, which says which settlement it is and what it starts with; a window under it shows the notes; the field is cut round its own edge; and three notched tracks run down the right, UNREST 0 to {{rules.population.starvation.unrestCeiling}} and two population digits, tens and units — as many as the biggest town a sheet can lodge needs. The field is {{components.minimap.cellsPerSide}} cells a side, the largest that fits between the card and the tracks; the cell is still exactly a world-map hex. Every printed settlement on the Korvane Reach now has a card. The Mediterranean's all have one too — R-87.

### R-87 · The main board has no town cards

{{fig:map:earth-mediterranean|wide|The Mediterranean: a port card for each harbour, and no card for an inland settlement}}

**Severity** unclear · **Where** Law 9.5A, 9.5A.1: Trade and the market, *Port cards* · **Status** Corrected

**As printed.** A settlement is opened onto a mini-map with its card in the pocket, and the card says what it starts with. Every settlement on the Korvane Reach had one — a port card or a town card. Since that board was shelved and the Mediterranean became the board played, eight of its settlements have no card at all: the inland ones (Madrid, Ankara, Damascus, Belgrade and the two desert oases), and Milan and Fez, which the board marks as harbours. Nothing says what they start with or which sheet is which, and the chapter's "a port card for each real harbour" is two cards short.

**Fix.** Town cards for the Mediterranean's six settlements with no harbour — Madrid, Ankara, Damascus, Belgrade, Siwa Oasis and Ghadames — and port cards for Milan and Fez, each written from the place's rank and what it really makes and lacks. Milan and Fez really stand inland; at the board's scale each one's hex touches the sea, so the board makes them harbours, and their cards give them a quiet quay and say where the real city is. The chapter now says every settlement on the board has a card, and its Open note is gone.

### R-122 · A pasture fills only from a market, and nothing says what its head are a limit on

{{fig:plate:tile-pasture|margin|The pasture: the one building that holds animals.}}

**Severity** unclear · **Where** Law 6.6.5.1, *Extraction and production* (the pasture holds its head); Law 6.3.3.1A, the game (wild animals); Annex I, *The flows of work* (Graze Livestock) · **Status** Corrected · P-56

**As printed.** The pasture holds {{buildings.buildings[id=pasture].livestockSlots}} head, and Graze Livestock breeds "up to the pasture's livestock slots". Nothing says whether a head bought at a market past that room is refused, whether the young that Graze Livestock is still raising take a slot, or whether a second pasture adds its own. And the only way into a pasture is a market: the wild animals Law 6.3.3.1A counts can be taken only dead, with a knife, though every sheep, pig, horse and cow in the game was a wild animal once. The digital twin bred past the pasture's room without noticing, because nothing it read said where the room stopped.

**Fix.** P-56: a pasture's room counts everything in it, and a town can catch a wild or feral animal alive with a lasso, pen it, and feed it until it is tame.
