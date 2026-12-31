# Lessons in play

The game already teaches without saying so ([design note 17](17-the-world-in-three-dimensions.md)). Nobody reads a paragraph about supply and demand: they roll blue against red and watch grain climb. Nobody is told what arbitrage is: they buy where a good is cheap, walk it down the road and sell it dear. This note asks how far that can go: into every subject, not only economics, and for every reader, from a child who has just learnt to count to an adult who never did science at school. It was asked for by the designer, who said they do not know what they do not know, and wanted the list to go broad.

It is a catalogue of ideas, not rules. Five of them are written out as proposals for the designer to take or refuse, **P-41 to P-45** in the review. Every idea, those five included, has an issue numbered **L-01 to L-61** under the epic [#97](https://github.com/cdomotor-g/game1/issues/97), so an idea can be picked up, argued over or closed on its own.

{{fig:plate:tile-alchemist,plate:tile-apiary,plate:event-grey-pox,plate:event-blood-moon|frieze}}

## What the game already teaches

Before adding anything it is worth seeing how much is already there, because every idea below is meant to sit beside these and work the same way.

| Lesson | Where it is now |
| --- | --- |
| Supply and demand | The market: blue dice for demand, red for supply, and the price steps along its row |
| Arbitrage | Many markets, each with its own ledger, and the road between them |
| Things that run out | The finite goods and their depletion grids, which fill as a fuel is burnt |
| Risk and spoilage | The ochre spoil die on every perishable stack still held |
| Momentum | Sought goods, which add last round's move to this one |
| Living within a yield | Woods that seed only from the trees left standing; game counted at each place (P-40) |
| Things that spread | Weeds, which spread once there are three |
| How the land works | The map's own lessons: the rain shadow, where two plates meet, the shallow sea |
| The winds and the globe | The Atlas: grown winds, lanes sailed on them, airships on great circles, columns an hour of time apart |
| Prevention | Every disaster card's *What could have prevented it* (Law 10.6) |
| Story and ethics | The Odyssey campaign, told in order and judged by xenia |

What is missing is most of the rest of human knowledge. There is no bank, university, library, observatory, theatre or court among the game's buildings, and those are the places a town learns, keeps its money, remembers and argues.

## Eight rules for a lesson

1. **The lesson is the rule.** The best lessons in this game are not explained, they are played: you learn compound interest because your debt climbed. An idea where the rule *is* the lesson ranks above one where the lesson only rides along on a rule, and that above one that is words only. The catalogue marks every idea 3, 2 or 1 for this.
2. **Three readings of one fact.** Every lesson is written three times: **See it**, a sentence a child can follow; **Name it**, the thing a school would call it; and **Go deeper**, the history, the person and the twist an adult would enjoy. A reader takes the one they want, and nobody is told which one is theirs.
3. **Never a quiz, never a gate.** No lesson stops play, and nothing asks a player a question and marks the answer. A player who never reads a word still plays the same game.
4. **Shown where it happens, never on a card face.** A deck shares one window and the wordiest card sets it ([design note 15](15-campaign.md)), so a lesson lives in the explorer, the Almanac and the 3D world's field book, beside the thing it is about.
5. **True, and honest about legends.** Every *Go deeper* is checked against a source before it ships, and a famous story that turns out to be wrong is told *as* wrong: Archimedes probably did not use the bath, the smithy's hammers cannot have taught Pythagoras the octave, the Library of Alexandria faded rather than burned, and nobody has shown that Roman soldiers were paid in salt. Finding out that a good story is not true is a lesson too.
6. **Still addition.** Nothing at the table multiplies (`data/pricing.json`). Where the real thing multiplies, as interest does, the game prints the answer as a ladder and the player steps along it, the way a price steps along its row.
7. **The whole world's knowledge.** The credit goes where it belongs: zero to Brahmagupta, code-breaking to Al-Kindi, the force pump to Ctesibius, inoculation to Ottoman Istanbul and to Onesimus in Boston, the Pacific to the Polynesian navigators.
8. **Real people are credited, never played.** The people met in the buildings below are invented. The lesson they demonstrate names the real person who found it out.

## How a lesson gets in

**The Commonplace Book** (P-41). A commonplace book was what a reader kept before there were search engines: a notebook of things worth remembering, copied out under headings. Here it is one data file, `data/lessons.json`, with one record per lesson: what it is attached to (an event card, a building, a tool, a hex on a map, a scene in the 3D world), its three readings, who found it out and where, its source, and whether it is a legend. The explorer shows a thing's lesson in its side sheet; the Almanac prints the whole book as an annex, by subject and by thing; and in the 3D world the field book, which already writes down every animal a player watches quietly, grows into the commonplace book and writes down every lesson a player meets. The map's lessons and the campaign's *teaches* stay where they are, and the book points at them rather than copying them.

**What a lesson covers at school.** Each lesson also names the school curriculum outcomes it touches, one framework at a time: the Australian Curriculum v9.0 first, which is what Queensland teaches, and another country's or state's later as a second list of codes beside it. Every code is checked against the framework's own published list when it is written. A lesson may touch more than one stage of school: its codes run from the youngest year up, a primary year is named only where its own words fit, and where two years share the same words the later year stands for both. That lets a family that teaches at home keep a lesson met in play as a record of learning: the game will send a *draft* record to the family's own learning-record app, which a parent approves or throws away (epic [#173](https://github.com/cdomotor-g/game1/issues/173)). The game never knows a child's name and never claims learning on its own. As built (`docs/js/lessonlink.js`, checked by `tools/check-lessons.mjs`): the side sheet in every look shows a *What this teaches* fold under any thing a lesson is attached to; a parent's pass link (`#pass=…&to=…`, the inbox's address carried in the link, never in this public repository) is kept on the device and leaves the address bar at once, with a badge that says lessons are being recorded and a *Stop*; and opening a fold queues one record per lesson per day, sent when online and dropped for good if the pass is cancelled. In the 3D world, the field book (#172) is the other place a lesson is met: opening a building a lesson is attached to, or drawing its event card, writes the lesson in the field book the first time, under *Lessons met* at its three depths, and queues it for the learning record exactly as a fold does. A lesson on a job (a recipe) is met at the building the job is done in, so opening the Embassy meets the three on the Parley; a lesson on a thing the world never shows (a tool) would be met in the explorer only, and `tools/check-lessons.mjs` fails until it has a place in the world.

**The rest of what the 3D world teaches sends the same record** (31 Dec 2026), each with its words and its curriculum codes read off its own data file: a University or Library bench, when its card opens (`data/college.json`); a layer dug up, for the law of superposition, once a day (`data/digs.json`); the find in that layer, as history, once for each pass and not once a day, because a tenth iron nail teaches nothing new; and a picture book, when it is read to its last page (`data/library.json`). A book that lands with its `outcomes` joins with no code. The piece of an old map is the game's own and has no history behind it, so it names no outcome and is never sent.

{{fig:plate:tile-well|margin|The well: a suction pump cannot lift water more than about ten metres, and the game can say so.}}

**Residents.** Each new building of learning has someone in it at a bench, mid-experiment. At the table, beginning a study reads the Resident's demonstration aloud from the Commonplace Book. In the 3D world, a player who walks into the University finds the natural philosopher working an air pump over a glass jar with a limp, tied-off bladder inside, and the bladder swelling as the air around it is drawn out, which is Boyle's own demonstration. The player can take the handle. The field book writes down what happened and why, at three depths, and the next time a diving bell is mentioned the player already knows why its air shrinks. The Residents are a natural philosopher at the University, a copyist at the Library, an astronomer at the Observatory, a money-changer at the Bank, a company manager at the Theatre and a clerk at the Courthouse, with the healer who is already in the Infirmary.

**Your own game as the data.** The digital game keeps every roll and every move, so a player's own games can be the data set a statistics lesson is drawn from (L-35): at the end, a page shows two things that rose together in *their* game and asks which caused which.

## Six new buildings

| Building | What it does in play | What it teaches | Where |
| --- | --- | --- | --- |
| University | A town studies a discovery, and the study unlocks the thing the discovery was for | Science, medicine, method | P-42, P-43 |
| Library | Keeps a copy of every study, so a fire cannot take it, and lets another town copy one without its trial | Why shared knowledge is not used up | P-42, L-59 |
| Observatory (built, Law 6.6) | Foretells: a look at the top event card once a round; with another town, measures the Earth | Astronomy, geometry, navigation | L-19, L-22 |
| Bank | Keeps coin safe, carries it by letter, lends it on a ladder that climbs | Interest, credit, insurance, density | P-44, L-04, L-40 |
| Theatre (built, Law 6.6; its repertory still to come) | Stages a play from the world's repertory and clears unrest | Drama, history, power | P-45 |
| Courthouse | Hears a dispute; whoever makes a claim must prove it | Law, evidence, reasoning | L-50 |

Every one of them is an ordinary building to the rest of the game. Its footprint, its tile, its model and its plate come out of the same systems as the granary's, and nothing about its size is typed.

## The University and its studies

The rule that makes the University more than a shelf of facts is this: **a study never unlocks a bonus, it unlocks the thing the discovery made possible.** Boyle's law does not give a town +1 to anything. It gives it the diving bell, because that is what knowing how air behaves under water was for, and a player who wants to salvage the wreck off Antikythera has a reason to learn it.

| Study | The Resident's demonstration | What it unlocks | Found out by |
| --- | --- | --- | --- |
| The spring of the air | A bladder in a jar swells as the air round it is pumped out | The diving bell: salvage a wreck beside a harbour (L-01) | Robert Boyle, 1662 |
| The weight of the air | A glass tube of mercury stands at the same height whatever its slope | The force pump: a well on dry ground or hills (L-03) | Torricelli, 1643; the pump by Ctesibius |
| Scurvy | Six pairs of sick sailors, six remedies | The citrus ration: a long voyage costs no strength (L-10) | James Lind, 1747 |
| Cowpox | The milkmaids' clear skin | The town is spared Grey-pox (L-11) | Lady Mary Wortley Montagu, Onesimus, Edward Jenner |
| Germs | Broth in a swan-necked flask that never spoils | Scalding milk against the spoil die; soap in the Infirmary (L-13) | Pasteur, Semmelweis |
| The size of the Earth | A stick's noon shadow, read in two towns | With an Observatory, a chart that shortens sea lanes (L-19) | Eratosthenes, about 240 BC |

**Some studies are false.** The deck also holds cures that do not work: bloodletting, which doctors trusted for two thousand years, and a fenland remedy of moon-blossom against the ague. A false study looks exactly like a true one until it is tried, and it can pass its trial by luck. That is the whole of the next section.

A finished study is a card lying face up by the town's board, like an accepted quest, so the rule that no board remembers anything still holds: the card is on the table, and the table can see it.

## Statistics, cause and chance

The designer wanted to teach statistics, and correlation against causation, and did not yet see how. The game has two things that make it unusually good at this. Its dice are real chance, so a lesson about luck happens to the player rather than being described. And the digital game keeps a full record of every game, so the data a lesson is drawn from can be the player's own.

**Proof by trial** (P-43) is the core. A study is proven by rolling a **treated** die against a **control** die, three pairs at a time: a true cure adds to its treated die, a false one adds nothing, and the treated die must beat the control (a tie goes to the control) in two pairs of the three. The player who began the study does not touch the dice: the player on their left reads the study's hidden effect, rolls behind their hand and calls only who won each pair. So the trial is blind, which is the second thing it teaches. The odds are worked out, not guessed:

| Trial | A true cure (+2) passes | A false cure (0) passes |
| --- | --- | --- |
| Three pairs, two to win | 81 in 100 | 38 in 100 |
| Five pairs, four to win | 57 in 100 | 10 in 100 |

The short trial is quick and fools you often; the long one is slow and fools you seldom, and misses good cures more. That trade is the whole of a statistician's job, and the table meets it as a choice between two rows. A false cure that passes does nothing when it is used, and that is how a town finds out it was fooled, which is how bloodletting was finally found out.

**Correlation is not causation** comes in three ways, from the gentlest to the deepest:

- **A common cause, on a card.** The Festival card lifts ale and bread together. A player who sees ale climb and buys bread has read a correlation that the card caused, and next round, with no festival, it is gone.
- **A map.** In *The pump on Broad Street* (L-14) the fever's cases are marked on the mini-map round several wells, and the player chooses one to close. Snow's map taught London the difference between where people were sick and why.
- **The player's own game** (L-35). At the end of a digital game a page picks two things that rose together in that game, asks whether one caused the other, and then shows the third thing behind both: the towns with the most inns had the most fever, because ports have both.

Around those sit the other ways reasoning goes wrong, each a small rule or a quest: the ships that came home (survivorship, L-36), the watchman who cries wolf (base rates, L-37), the lucky captain (regression to the mean, L-30), the dice that do not remember (L-29) and the rumour at the inn (sources, L-38).

## The Bank: compound interest you can see

{{fig:plate:tile-trading-house|margin|The trading house deals in goods; the bank would deal in coin and time.}}

Interest is the one thing the game cannot do by addition, because interest is charged on interest. So the Bank (P-44) prints the answer: a loan is a fixed sum, its chit stands at the foot of a ladder of figures, and in every Market phase it steps up one. At five in a hundred a round the ladder runs:

20 · 21 · 22 · 23 · 24 · 26 · 27 · 28 · 30 · 31 · 33 · 34 · 36 · 38 · **40** · 42 · 44 · 46 · 48 · 51 …

Nobody multiplies, and everybody sees it: the steps are 1 at the foot and 2 by the middle and 3 at the top, so the debt grows faster the longer it is left, and it has doubled by the fourteenth step. A player who borrows to raise a manor early and pays it back in six rounds has learnt leverage. One who forgets the chit has learnt the rest.

The Bank also keeps coin safe from the cards that take it, and writes letters of credit, so value can travel a road that robbers watch without any coin on it, as the Medici's letters did. Insurance and general average (L-40) and the assayer's test of gold (L-04) are later jobs at the same building. A run on the bank, where everybody wants their coin back at once and a bank that lent it out cannot pay, is a card for later still.

## The Theatre and its repertory

{{fig:plate:event-festival|margin|A festival lifts every spirit for a week; a theatre does it on purpose.}}

The inn already clears unrest with drink (P-30). Juvenal's complaint was that Rome's people had sold their vote for bread *and circuses*, and the Theatre (P-45) is the other half of his line. Staging a play clears unrest, and every play is a card from the real repertory of the world, chosen so that its story echoes in play: *The Persians* (Athens, 472 BC, the oldest play that survives, told from the enemy's side), *Antigone*, *Lysistrata*, Kalidasa's *Shakuntala* (India), Zeami's *Atsumori* (Japan), *The Merchant of Venice*, Gogol's *The Government Inspector* and Ibsen's *An Enemy of the People*, in which a doctor finds the town's baths are poisoning the visitors and the town turns on him. That last one sits beside the Broad Street quest and Semmelweis on purpose.

The Resident is the company's manager, who shows a player why the stepped seats at Epidaurus let a voice on the stage carry to the back row. The seats themselves filter out the low murmur of a crowd.

## The catalogue

Every idea, by subject. **Fit** says how much of the lesson is the rule: 3, the lesson is the rule; 2, the lesson rides on a rule; 1, words only. **Size** is S for an afternoon's work, M for a few days and L for a week or more. Each issue holds the idea's three readings in full.

### Air, water and fire

*Physics and chemistry.*

| Idea | What it teaches, and where | Fit | Size | Issue |
| --- | --- | --- | --- | --- |
| **L-01** Boyle's air: the diving bell (P-42) | A squeezed gas takes less room, and the sea squeezes harder the deeper you go. A University study; unlocks a Diving Bell job at a Harbour that salvages a wreck in a sea hex next to it. | 3 | M | [#98](https://github.com/cdomotor-g/game1/issues/98) |
| **L-02** Morning lift: airships and warm air | Warm air is thinner than cold air, so it holds up less. Airship cargo on the Atlas: its capacity, by the band of latitude and the season. | 3 | S | [#99](https://github.com/cdomotor-g/game1/issues/99) |
| **L-03** Ten metres of water: the force pump (P-42) | The air's weight pushes water up a pipe, but only about ten metres. The Well. A University study (Torricelli) unlocks a force pump. | 3 | S | [#100](https://github.com/cdomotor-g/game1/issues/100) |
| **L-04** Eureka: the assayer's bath | Density: the same weight can take up a different amount of room. A job at the Bank (P-44), on gold and jewellery; the Clipped Coin card. | 2 | M | [#101](https://github.com/cdomotor-g/game1/issues/101) |
| **L-05** The load line: overloaded ships | Buoyancy, and how a safety law came about. Ships and cargo; the Storms and Gale cards. | 3 | S | [#102](https://github.com/cdomotor-g/game1/issues/102) |
| **L-06** Every tool is a simple machine | The six simple machines. The TOOLS deck: one lesson line per tool. | 1 | S | [#103](https://github.com/cdomotor-g/game1/issues/103) |
| **L-07** Fire needs three things | The fire triangle, and why building rules exist. The Wildfire card and fire in a town (P-36, ruins). | 2 | M | [#104](https://github.com/cdomotor-g/game1/issues/104) |
| **L-08** The furnace's chemistry: lime, carbon and tin | Chemical change: the lime cycle, steel, bronze. The Brickworks, Charcoal Kiln, Smelter and Steelworks; the Impure Smelt card. | 1 | S | [#105](https://github.com/cdomotor-g/game1/issues/105) |
| **L-09** Count the thunder | Light is almost instant; sound takes about three seconds to cover a kilometre. The 3D world's lightning; the field book. | 3 | S | [#106](https://github.com/cdomotor-g/game1/issues/106) |

### Living things

*Biology, medicine and ecology.*

| Idea | What it teaches, and where | Fit | Size | Issue |
| --- | --- | --- | --- | --- |
| **L-10** Lind's lemons: scurvy at sea (P-43) | Diet, vitamins, and the first controlled trial. Long voyages on the Atlas; rations; a University study proven by trial. | 3 | M | [#107](https://github.com/cdomotor-g/game1/issues/107) |
| **L-11** The milkmaid's secret: vaccination (P-42) | How vaccines work, and that the idea came from many places. The Grey-pox card; Dairy, Infirmary and University. | 3 | M | [#108](https://github.com/cdomotor-g/game1/issues/108) |
| **L-12** Bad air: the right cure for the wrong reason | A theory can give the right answer and still be wrong. The Marsh Ague card; marsh hexes; a new Drain job. | 3 | S | [#109](https://github.com/cdomotor-g/game1/issues/109) |
| **L-13** Germs: yeast, the spoil die and dirty hands | Microbes spoil food, make bread and ale, and spread disease. The ochre spoil die; Dairy, Brewery; the Curdled Brew and Camp Fever cards; the Infirmary. | 2 | S | [#110](https://github.com/cdomotor-g/game1/issues/110) |
| **L-14** The pump on Broad Street: map the fever | Finding a cause from where people fall ill. The Plague card, wells and the mini-map; a quest card. | 3 | M | [#111](https://github.com/cdomotor-g/game1/issues/111) |
| **L-15** Bees for the orchard | Pollination: what nature does for farms. Apiary next to an Orchard or Farm. | 3 | S | [#112](https://github.com/cdomotor-g/game1/issues/112) |
| **L-16** Beans feed the soil: crop rotation | Nitrogen, soil and rotation. The Farm. It must be read off a piece already on the farm, because nothing on a board may remember. | 2 | M | [#113](https://github.com/cdomotor-g/game1/issues/113) |
| **L-17** Wolves and saplings: the food web | Predators shape the land through what they eat. Game counted at each place (P-40); the kind kept wild; saplings in a wood. | 2 | M | [#114](https://github.com/cdomotor-g/game1/issues/114) |
| **L-18** The one-eyed giant's skull | Island evolution, fossils, and where myths may come from. The Odyssey campaign's Cyclops chapter; a discovery result on Sicily or Crete. | 3 | S | [#115](https://github.com/cdomotor-g/game1/issues/115) |

### Earth and sky

*Geography, astronomy and climate.*

| Idea | What it teaches, and where | Fit | Size | Issue |
| --- | --- | --- | --- | --- |
| **L-19** The measure of the world | Geometry, shadows, and how the Earth was first measured. An Observatory; a two-player quest that reads the real latitudes on the Mediterranean board (Alexandria and Syene). | 3 | M | [#116](https://github.com/cdomotor-g/game1/issues/116) |
| **L-20** Longitude needs a clock | Latitude, longitude, time zones and the sea clock. Long Atlas voyages. The Atlas columns are already 15 degrees, an hour of time each. | 3 | M | [#117](https://github.com/cdomotor-g/game1/issues/117) |
| **L-21** Why the winds go round | Global winds, and why sailing routes loop. The Atlas's grown winds and printed lanes. | 3 | S | [#118](https://github.com/cdomotor-g/game1/issues/118) |
| **L-22** The red moon: eclipses and the Antikythera find | Eclipses, light, and the oldest known geared computer. The Blood Moon card; an Observatory; a wreck off Antikythera that the diving bell can reach. | 2 | M | [#119](https://github.com/cdomotor-g/game1/issues/119) |
| **L-23** Woods upstream, silt below | Erosion: a cause far away from its effect. Felling woods (Law 6.4.4) and Harbours. | 3 | M | [#120](https://github.com/cdomotor-g/game1/issues/120) |
| **L-24** The year without a summer | Volcanic winter, and how weather reaches into art. A new event card, or a lesson line on Hard Frost. | 2 | S | [#121](https://github.com/cdomotor-g/game1/issues/121) |
| **L-25** Smoke on the grids: the greenhouse effect | Burning fuel warms the world, and the cost is shared. The depletion grids already get a pip for every unit of coal, peat or oil that is burnt. | 2 | L | [#122](https://github.com/cdomotor-g/game1/issues/122) |
| **L-26** Flat maps lie | Map projections and great circles. The Atlas's airship lines, which already fly great circles and so look curved on the flat sheet. | 3 | S | [#123](https://github.com/cdomotor-g/game1/issues/123) |

### Numbers and chance

*Maths and probability.*

| Idea | What it teaches, and where | Fit | Size | Issue |
| --- | --- | --- | --- | --- |
| **L-27** Shapes that save wall: hexagons and Dido's oxhide | Area against perimeter. The Palisade; the hex itself; the Apiary. | 3 | S | [#124](https://github.com/cdomotor-g/game1/issues/124) |
| **L-28** Seven is the commonest: the bean machine | Adding dice makes a hump in the middle. The market's two blue and two red dice; a bean machine on a bench at the University or the Inn. | 3 | S | [#125](https://github.com/cdomotor-g/game1/issues/125) |
| **L-29** The dice don't remember (sought goods do) | Independent chances, against momentum. The market's staple goods against its sought goods; a dice game at the Inn. | 3 | S | [#126](https://github.com/cdomotor-g/game1/issues/126) |
| **L-30** The lucky captain: regression to the mean | Why the best this year is usually ordinary next year. Hiring a specialist; a guild prize. | 2 | M | [#127](https://github.com/cdomotor-g/game1/issues/127) |
| **L-31** How many deer? Mark and recapture | Estimating something you cannot count. The 3D field book; the game count at each place (P-40). | 3 | M | [#128](https://github.com/cdomotor-g/game1/issues/128) |
| **L-32** The merchant's numbers | Place value, zero and double-entry bookkeeping. The price ledger; the Bank. | 2 | S | [#129](https://github.com/cdomotor-g/game1/issues/129) |
| **L-33** Secret letters: ciphers | Codes, and breaking them by counting letters. Quests that carry a sealed letter; a cipher-wheel item. | 2 | M | [#130](https://github.com/cdomotor-g/game1/issues/130) |

### How we know

*Statistics, evidence and doubt.*

| Idea | What it teaches, and where | Fit | Size | Issue |
| --- | --- | --- | --- | --- |
| **L-34** Proof by trial (P-43) | Controls, chance, false positives and repeating a test. Every University study is proven by a trial before it works. | 3 | M | [#131](https://github.com/cdomotor-g/game1/issues/131) |
| **L-35** Same cause, two effects: what your game shows (P-43) | Correlation is not causation. A page at the end of a digital game, built from that game's own record; the Festival card, which lifts ale and bread together. | 3 | M | [#132](https://github.com/cdomotor-g/game1/issues/132) |
| **L-36** The holes in the ships that came home | Survivorship bias. The Dock, after pirate and sea-monster encounters; a quest card. | 3 | S | [#133](https://github.com/cdomotor-g/game1/issues/133) |
| **L-37** The watchman who cried wolf: base rates | Why most alarms about rare things are false. The Watchtower; the Wolf Pack and Raiders cards. | 2 | M | [#134](https://github.com/cdomotor-g/game1/issues/134) |
| **L-38** Rumours at the inn: weighing a source | Asking who said it and how they know. The Inn, where a rumour already costs coin; sought goods. | 2 | M | [#135](https://github.com/cdomotor-g/game1/issues/135) |

### Money and markets

*Economics and finance.*

| Idea | What it teaches, and where | Fit | Size | Issue |
| --- | --- | --- | --- | --- |
| **L-39** The Bank: deposit, loan, letter of credit (P-44) | Interest that grows on itself, safe keeping, and credit. A new building. | 3 | L | [#136](https://github.com/cdomotor-g/game1/issues/136) |
| **L-40** Thrown overboard together: general average | Insurance, shared risk and expected value. Ships carrying more than one player's cargo; the Storms card; cover sold at the Bank. | 3 | M | [#137](https://github.com/cdomotor-g/game1/issues/137) |
| **L-41** What coin is worth: too much gold, clipped coin | Inflation, and why bad money drives out good. Treasure from monsters and hoards; the Boom Town and Clipped Coin cards. | 3 | M | [#138](https://github.com/cdomotor-g/game1/issues/138) |
| **L-42** Why money? Barter's double want | Why money exists, and a textbook story that may be wrong. Trade between two towns where neither has a market. | 2 | M | [#139](https://github.com/cdomotor-g/game1/issues/139) |
| **L-43** Wine for cloth: comparative advantage | Why trade helps even the side that is better at everything. Winery and Weaver; a two-town Trade Pact task. | 2 | M | [#140](https://github.com/cdomotor-g/game1/issues/140) |
| **L-44** The commons: Hardin and Ostrom | Shared resources, and how communities keep them. Towns sharing one place: its game count (P-40), its woods; a compact signed at a Guildhall. | 3 | M | [#141](https://github.com/cdomotor-g/game1/issues/141) |
| **L-45** Bubbles: tulips and sought goods | How momentum and rumour make a bubble, and how it bursts. Sought goods, which already add last round's move; rumours at the Inn. | 3 | S | [#142](https://github.com/cdomotor-g/game1/issues/142) |
| **L-46** Someone else's smoke: externalities | Costs that land on people who did not choose them. Tannery, Smelter and Charcoal Kiln standing next to houses and farms. | 2 | M | [#143](https://github.com/cdomotor-g/game1/issues/143) |
| **L-47** Famine amid plenty | Famines are about who can buy food, not only how much there is. Drought, the Granary, and prices. | 3 | M | [#144](https://github.com/cdomotor-g/game1/issues/144) |
| **L-48** The price fixers: the prisoner's dilemma | Why agreements break when each side gains by cheating. The Guild Embargo card; the Guildhall. | 2 | M | [#145](https://github.com/cdomotor-g/game1/issues/145) |

### People and power

*History, law, civics and philosophy.*

| Idea | What it teaches, and where | Fit | Size | Issue |
| --- | --- | --- | --- | --- |
| **L-49** How a town decides: votes, lots and shards | Voting systems, sortition and ostracism. The Town Hall; towns sharing one place. | 2 | M | [#146](https://github.com/cdomotor-g/game1/issues/146) |
| **L-50** The Courthouse: who must prove it | Evidence, burden of proof and the rule of law. A new building; the Border Dispute card. | 2 | L | [#147](https://github.com/cdomotor-g/game1/issues/147) |
| **L-51** The ship of Theseus | Identity: what makes a thing the same thing. A ship's hull, walked down by damage and mended a rung at a time. | 3 | S | [#148](https://github.com/cdomotor-g/game1/issues/148) |
| **L-52** The frame-breakers | Who wins and who loses when a machine arrives. The Frame-Breakers card, already in the deck. | 3 | S | [#149](https://github.com/cdomotor-g/game1/issues/149) |
| **L-53** Two tellings: flood stories and both sides of a raid | Myths shared across peoples; history told by each side. The Flood and Raiders cards. | 2 | S | [#150](https://github.com/cdomotor-g/game1/issues/150) |
| **L-57** Letters between brothers | The Amarna letters: diplomacy by clay tablet, gifts and complaints. The Embassy (Expansion I, design note 20). | 2 | S | — |
| **L-58** The treaty of Kadesh | A peace treaty kept in both kings' copies. The Parley job. | 2 | S | — |
| **L-59** A friend of the foreigners | The Greek proxenos, ancestor of the honorary consul. The Embassy. | 2 | S | — |
| **L-60** Guest-friends | Xenia in Homer, legend around a real custom. The Embassy; the Odyssey campaign. | 2 | S | — |
| **L-61** Do not harm the messenger | Heralds, Herodotus and the Vienna Convention: diplomatic immunity. The Parley job. | 2 | S | — |
| **L-62** Tit for tat | Axelrod's tournaments and the repeated prisoner's dilemma, played by the computer players and the stances themselves. The Parley job. | 3 | S | — |

### Words, stories and art

*Language, literature, art, music and theatre.*

| Idea | What it teaches, and where | Fit | Size | Issue |
| --- | --- | --- | --- | --- |
| **L-54** The Theatre: bread, circuses and the repertory (P-45) | The world's drama, and what entertainment does for those in power. A new building; unrest. | 3 | M | [#151](https://github.com/cdomotor-g/game1/issues/151) |
| **L-55** Words with a past (P-41) | Etymology: the Mediterranean is in our words. Every commodity, building and tool: one line in its lesson. | 3 | S | [#152](https://github.com/cdomotor-g/game1/issues/152) |
| **L-56** Aesop on the cards | Fables and their morals. Granary, Watchtower, Vineyard, hunting, travel. | 3 | S | [#153](https://github.com/cdomotor-g/game1/issues/153) |
| **L-57** Pythagoras's hammers: music is ratios | Pitch, octaves and fifths, and a legend that is wrong. The Blacksmith in the 3D world; a lyre at the Inn. | 2 | S | [#154](https://github.com/cdomotor-g/game1/issues/154) |
| **L-58** How pictures are made: colours and depth | Pigments, trade, and perspective. New sought goods (Tyrian purple, ultramarine) at a Dyer; the ochre die. | 2 | M | [#155](https://github.com/cdomotor-g/game1/issues/155) |
| **L-59** The library that burned: copies keep knowledge (P-42) | Knowledge is not used up when it is shared. A new building beside the University. | 3 | M | [#156](https://github.com/cdomotor-g/game1/issues/156) |
| **L-60** Many tongues: interpreters and the Rosetta Stone | Language, translation and the common tongues of trade. The five peoples; ports. | 2 | M | [#157](https://github.com/cdomotor-g/game1/issues/157) |
| **L-61** More voyages: new campaigns | History and story beyond the Odyssey, from the whole world. Campaigns, like the Odyssey. | 3 | L | [#158](https://github.com/cdomotor-g/game1/issues/158) |

## Where to start

**First, the five proposals,** because they are the frame everything else hangs on: one place for lessons to live (P-41), the University and the way it unlocks things (P-42), the trial that teaches chance (P-43), the Bank (P-44) and the Theatre (P-45).

**Then the quick wins**: small, fit 3, and mostly words on things that already exist: *Morning lift: airships and warm air* (L-02), *The load line: overloaded ships* (L-05), *Count the thunder* (L-09), *Bad air: the right cure for the wrong reason* (L-12), *Bees for the orchard* (L-15), *The one-eyed giant's skull* (L-18), *Why the winds go round* (L-21), *Flat maps lie* (L-26), *Shapes that save wall: hexagons and Dido's oxhide* (L-27), *Seven is the commonest: the bean machine* (L-28), *The dice don't remember (sought goods do)* (L-29), *The holes in the ships that came home* (L-36), *Bubbles: tulips and sought goods* (L-45), *The ship of Theseus* (L-51), *The frame-breakers* (L-52) and *Aesop on the cards* (L-56).

**Then the big ones worth their size**: *The measure of the world* (L-19), *The pump on Broad Street: map the fever* (L-14), *Same cause, two effects: what your game shows* (L-35), *The commons: Hardin and Ostrom* (L-44), *Woods upstream, silt below* (L-23), *Longitude needs a clock* (L-20) and *More voyages: new campaigns* (L-61).

**And the ones to take with care.** *Smoke on the grids* (L-25) is real physics and the most important lesson on the list, and it is also the one a table may feel is being preached at; how it is worded is the designer's call. *Famine amid plenty* (L-47) asks a player to choose between their town's coin and its hungry, which is the point and is also heavy. Every *Go deeper* that names a death, an enslaved person or a famine should be read once more before it ships.

## Open

- **Where the hidden effect lives at the table.** P-43 has the player on the left read it from a sealed table at the back of the Commonplace Book. A deck of face-down truth cards would do the same with no book.
- **Whether the Residents are cards.** They could be a deck of their own, with plates, or only a voice in the Commonplace Book and a figure in the 3D world.
- **Whether a lesson says what age it is for.** It does not, on purpose: the three readings are there for whoever wants them.
- **How many studies.** Six true and two false is enough to teach the trial; the deck can grow one discovery at a time, each with the thing it was for.
