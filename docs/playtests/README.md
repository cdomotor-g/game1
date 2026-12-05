# Playtests

A playtest here is a whole game played through `tools/play.mjs`, the text
version of the game, and kept as **the list of moves that were played**, not
as a saved position. Every time the tool opens a game it plays the moves again
from the seed, so the file is both the save and the record. Anybody can follow
a game move by move and see exactly what the dice did.

What a game found goes into the review (`docs/review/`, Addendum I in the
book), as findings and proposals, never straight into the rules. This folder
keeps the games themselves.

## Playing one

```bash
node tools/play.mjs new docs/playtests/<date>-game-N.json --seats human,dwarf --names Ada,Bo --seed 11
node tools/play.mjs new docs/playtests/<date>-game-N.json --seats human,dwarf --places vale,harbour --seed 21
node tools/play.mjs docs/playtests/<date>-game-N.json "1 job fell-timber" "2 found farm" "1 pass" "2 pass"
node tools/play.mjs docs/playtests/<date>-game-N.json "jobs 1" "builds 2" prices gaps
```

Seats are numbered from 1. `--mode turns` plays the Actions phase as Book I
prints it today, one turn each. The default, `simultaneous`, plays it the way
proposal P-20 would: everybody at once, first come first served at the board.
`--places` stands each seat's town at one of the places in `data/places.json`; each place has a market of its own. A seat lays one hex of a route's road (`1 lay vale-harbour 3`; `roads` shows what a hex costs and what a road does to the days). A seat sends a trader with cargo (`1 trip harbour porter grain:2,coin:20`), trades with the board where the trader stands (`1 sell grain 2 at harbour`) and sends them home (`1 return`). How many days the road takes is worked out from the ground, never typed. `--minutes` overrides the length of the day in `data/clock.json`; a day's length is a setting that no rule reads, so the tool prints it and never enforces it. `time` is the hourglass running out. `note <text>` writes a note into the file
against the round it was made in. The full list of moves is at the top of
`tools/play.mjs`.

**Heroes.** `--heroes` deals every seat a hero from the character deck (`--chars corin-vale,berga-understone` picks them instead), and `1 hero go harbour 20`, `1 hero walk`, `1 hero shop`, `1 hero buy-item torch`, `1 hero fill`, `1 hero drink` and the rest play them (docs/js/hero.js; ADVENTURE.md step 1). `hero` shows every hero's card, tracks, kit and record sheet. A game made without `--heroes` has none and plays as it always did. Game 13 (`2026-12-04-game-13.json`) is the first played with them: ten rounds, two towns that only forage, and two heroes walking the road; it found R-110 to R-115. Where a hero's leg ends on the road the table rolls the discovery die (ADVENTURE.md step 3): `1 hero walk 2` stops short after two hexes, `1 hero answer fight` (or `flee`, the default) says how the hero meets a monster it could outrun, `1 hero cave` goes into a cave tile with a torch or lantern, and the table's closing lines list every lair, trace and cave mouth. Games 14 and 15 are the first played with it and found R-123 to R-126. Game 13 was played before the roll existed and replays only on its own commit.

**Voyages.** A hero at a harbour buys a ship (`1 hero buy-ship`), loads it at home (`1 hero load grain 6`, `1 hero unload grain 2`), lists the Atlas ports and how many rounds each is (`1 hero ports`) and sails (`1 hero sail lisbon`); the ship sails each night on the Atlas's winds, and at a port the hero buys and sells from the hold (ADVENTURE.md step 5; docs/js/voyage.js). No opening reaches a harbour (R-133), so `--grant "1:dock,harbour,coin=400"` stands buildings and coin in a seat's town before round 1. The file says it is a playtest scenario, not a start any rule prints. Game 16 is the first played with it and found R-130 to R-137; the ship and travel chapters read against the data found R-138 to R-145.

**Magic.** `1 hero cast <spell> [on]` casts a spell (on a seat, numbered from 1, or on what it falls on: `fuel`, `tool`, `building`, `ship`, `illness`); `1 brew <potion>` brews one at an alchemist; `1 hero take <potion>` puts one the town holds into a kit slot; `1 hero quaff <potion>` drinks it; `1 potion <potion>` has the town drink one it holds. `hero` shows each hero's mana by element and anything readied. Game 17 is a whole game of it. `node tools/magic-survey.mjs [games] [--seed n]` plays a batch of computer-player games with heroes and counts the mana gained and blown away, the spells cast and the potions brewed and drunk; R-155 cites it.

**The Odyssey.** `--campaign homers-odyssey` plays Homer's Odyssey, the first campaign (Law 15.2, Annex III; docs/js/campaign.js; ADVENTURE.md step 9), for one to five seats: Odysseus is dealt to seat 1 and a companion to each of the others, and the board is the campaign's own, the Wine-Dark Sea. `1 story turn` turns the next card when the story reaches it; `1 story roll`, `1 story fight`, `1 story choose scylla` and `1 story say` make the moves a card asks for, and `as eurylochus` moves a figure nobody holds (the one voice at the table). `story` shows where the party is, the fleet, the hold, the card open and every figure's health. `--from 13` begins at a later chapter, everything before it as the poem had it: a playtest scenario, and the file says so. Games 19 to 23 are the first played with it and found R-165 to R-186; `node tools/check-odyssey.mjs` plays the whole story at every table size.

## A game played in the 3D world

The 3D page (`docs/world/`) keeps a game the same way, as its seed and its
moves, in the browser. Its file here says `"tool": "docs/world"` and holds the
page's own save under `game`, with the computer players' moves kept beside the
player's as `{ s, a }`. `node tools/check-world.mjs` replays every such file and
fails if it no longer ends where it says it did, which is the same promise the
text tool's fingerprint makes.

## A game is tied to the rules it was played on

The file records the commit it was played on and a fingerprint of the
finished position. Change the data or the engine and an old game plays out
differently, and the tool will say so rather than quietly show you a
different game. To look at an old game, check out its commit. This is
deliberate: the point of keeping the moves is that the same moves under new
rules are a new game.

## What the tool will not settle

Wherever Book I does not say what happens, or the engine cannot yet do what
the book says, the table does the least it can and writes it down. `gaps`
lists them. Two kinds:

- **The rules are silent.** Who is first player, who the leader is, which
  region a local card hits, who seats a ledger token. These became findings.
- **The engine cannot do it yet.** Most event cards' effects (a raid, a
  plague, an offer), the worker who leaves at 5 unrest, a riot that lasts
  until unrest is cleared, a Strike halving effort. These are the digital
  twin's to-do list, not the rulebook's.

## The games

| Game | Seats | Mode | Commit | Result | What it found |
| --- | --- | --- | --- | --- | --- |
| [2026-12-01 game 1](2026-12-01-game-1.json) | human (Ada), dwarf (Bo), one market | simultaneous | `63ae1d6` | Ada 35, Bo 19 | R-40 to R-48 in Addendum I |
| [2026-12-02 game 2](2026-12-01-game-2.json) | human (Ada, the Vale), dwarf (Bo, Saltmarsh Harbour), two markets and a six-hex road | simultaneous | `fa8c2c6` | Ada −10, Bo −15 | R-49 to R-57, P-24, P-25; three arbitrage trips, two of which paid |
| [2026-12-02 game 3](2026-12-02-game-3.json) | human (Ada, the Vale), dwarf (Bo, Saltmarsh Harbour), a road laid on all six hexes | simultaneous | `201f8ee` | stopped at round 10: Ada 8, Bo −5 | R-58 to R-63, P-26; the cart goes from five days to one; a trip, a toll and a short pack |
| [2026-12-02 game 4](2026-12-02-game-4.json) | human (Ada, the Vale), dwarf (Bo, Saltmarsh Harbour), no road | simultaneous | `fe29f2a` | stopped at round 10: Ada 12, Bo 8 | R-67 to R-71; the opening is no longer a famine for a human town, but a dwarf's harvest is still half |
| [2026-12-02 game 5](2026-12-02-game-5.json) | human (Ada, the Vale), dwarf (Bo, Saltmarsh Harbour), no road | simultaneous | the commit after `b2fc993` (the kilogram change) | stopped at round 12: Ada 8, Bo 9 | R-72 to R-74; a short test of weight in kilograms: a porter cannot lift a load of logs, packaging now weighs, a trip packs its food both ways |
| [2026-12-03 game 6](2026-12-03-game-6.json) | human (Ada, the Vale), dwarf (Bo, Saltmarsh Harbour), three hexes of road laid in round 15 | simultaneous | `9bdbaaa` (Sun-shy played as printed) | all 24 rounds: Ada 11, Bo 4 | R-75 to R-78, P-32; four trips: every one that paid carried herbs, and the one cart of logs lost money; an unpaid road toll forgotten |
| [2026-12-03 game 8](2026-12-03-game-8.json) | you (the Vale) on the 3D page, a dwarf computer player beside you, an elf computer player at Saltmarsh Harbour | simultaneous | the commit after `84046d9` (step 6 begins) | all 24 rounds: you −5, Berga 18, Sylvae 16 | R-88 to R-92; the first trader needed sacks from the market, five herbs sold at the harbour for 85 coin, three days away on standing orders |
| [2026-12-04 game 11](2026-12-04-game-11.json) | you (the Vale) on the 3D page, two computer players beside you at the Vale (`?seed=61&beside=2`) | simultaneous | the commit after `f4d95ad` | all 24 rounds: you 14,000, Sylvae 11,000, Berga 6,000 | R-96 to R-107; four Wildfires burnt 22 buildings at the Vale, the tithe took the last grain, eight huts in the last four rounds won it; the page mended from round 11 |
| [2026-12-04 game 12](2026-12-04-game-12.json) | seat 0 played by a script through the page, two computer players beside it (`?seed=7&beside=2`) | simultaneous | the commit after `f4d95ad` | all 24 rounds: you 3,000, Sylvae 10,000, Berga 5,000 | checks the mended page holds: no card lapsed on the player, every card panel printed its answers |
| [2026-12-04 game 14](2026-12-04-game-14.json) | human (Ada, the Vale, Sylvae of the Duskmere), dwarf (Bo, Saltmarsh Harbour, Havik Coalbrand), heroes walking the road | simultaneous | the commit after `3ad8016` (discovery for heroes) | all 24 rounds: Ada −1,000, Bo −400 | R-123 to R-126; 21 legs ended on the road, 17 rolls, a cinder wolf slain for 600 renown, nothing ever outrun but an event's wolves |
| [2026-12-04 game 15](2026-12-04-game-15.json) | human (Ada, the Vale, Tilly Goodbarrel), dwarf (Bo, Saltmarsh Harbour, Ruk of the Red Road) | simultaneous | the commit after `3ad8016` | stopped at round 11 | R-125: Tilly, pace 3, could run from nothing and fell to a stone boar in round 6 |
| [2026-12-05 game 16](2026-12-05-game-16.json) | human (Ada, Saltmarsh Harbour, Berga Understone, given a dock, a harbour and 400 coin), dwarf (Bo, the Vale, Corin Vale) | simultaneous | `1c3c3e5` | stopped at round 14 | R-130 to R-137: bought The Carrion Queen, seven rounds to Lisbon on the winds, seven grain sold for 30 coin, home hungry at health 8 of 12 |
| [2026-12-05 game 19](2026-12-05-game-19.json) | one player (Ada as Odysseus), the Odyssey from chapter 1 | simultaneous | the commit after `dd78d59` | all 24 rounds: not brought home, chapter 4 open | R-177: the fleet rows Troy to Ismarus in 5 rounds and Ismarus to Malea in 9; R-184 |
| [2026-12-05 game 20](2026-12-05-game-20.json) | three players, the Odyssey from chapter 4 (a scenario) | simultaneous | the commit after `dd78d59` | all 24 rounds: chapter 7 unturned | R-173, R-174: Cy plays on as a man of the crew after the Cyclops |
| [2026-12-05 game 21](2026-12-05-game-21.json) | two players, the Odyssey from chapter 7 (a scenario) | simultaneous | the commit after `dd78d59` | all 24 rounds: chapter 11 unturned | R-165, R-169, R-180, R-182: the Laestrygonians' stones, Circe's pigs, the Sirens with no honey |
| [2026-12-05 game 22](2026-12-05-game-22.json) | four players, the Odyssey from chapter 10 (a scenario) | simultaneous | the commit after `dd78d59` | all 24 rounds: on the raft to Scheria | R-168, R-172, R-175, R-185: Scylla's side, the cattle killed, Thrinacia's inland mark, the household dealt |
| [2026-12-05 game 23](2026-12-05-game-23.json) | five players, the Odyssey from chapter 13 (a scenario) | simultaneous | the commit after `dd78d59` | won together in round 21 | R-184: Irus, Melanthius caught by Penelope, the hall fought in turn |

Game 1 also turned up three faults in the digital twin itself, all fixed:
storage overflow ran before the town ate (most of why the simulator said every
game ended in riots), modifiers earned at night were spent before the morning
roll, and the engine traded at the bare product of base and band (grain at
2.5) rather than at the six figures the annex prints. The last fix came after
the game, which is why game 1 replays only on its own commit.

Game 2 was played on `fa8c2c6`, and a later change to the data or
the engine will stop it replaying, as the note above says. Game 1 stopped
replaying when game 2's engine landed (a second market changes how the dice are
dealt); check out `63ae1d6` to look at it.

## After the games: P-20 to P-23 and the starting grain were adopted

Games 1 to 3 were played on the rules before this change: one global card a
round, huts filling at the end of the round, a riot that ends below the line,
Raiders as a crime card, Foreign Demand once, and 20 starting grain (20 free stockpile slots to hold it), a trader who packs one grain a road-day and eats nothing at home while away (P-24). None of
the three records replays on the new engine; check out the commit in the table
to look at one. The tool plays the sharing rule at the board (one unit at a time
in turn order) only in turn mode, because moves here are typed one at a time and
two players cannot reach for the same unit at the same instant.

## After game 6: P-27 and P-28 were adopted

A road toll the pack cannot pay is now a debt the town pays at the next Feeding
(P-27), and a dwarf town starts with 2 lumber and 1 ironware beside the common
stock (P-28). Game 6 was played before both and does not replay on the engine
after them; check out `9bdbaaa` to look at it. Replayed move for move on the new
engine, nothing about the game changes except that Bo's town pays Ada the 3
coin it walked past in round 19.

## After games 11 and 12: the event deck is dealt from its copies

From this change the twin deals the event cards the way Law 10.1.1 and 10.1.2
say a table does: one deck of every card's copies, shuffled, turned from the
top, and the discard pile shuffled back when it runs out (R-100). Before it,
every card was picked at random from the 52 with every turn, so a single card
could come round again at once. Every kept game turns different cards under the
new deal, so **games 1 to 12 replay only on their own commits**: games 1 to 7
and 10 on the commit printed in their files (`tools/play.mjs` already says so),
and the four games kept by the 3D page (8, 9, 11 and 12) on `7477603`, which
their files name as `replaysOn`. `tools/check-world.mjs` skips a file that
names one and says where to look at it. The same change brings in what the
designer settled on games 11 and 12 (P-35 to P-39): a local card hits one town
at a crowded place, a fire leaves a ruin, the town hall never burns, the tithe
spares the larder, a town trades only through its own market, and the last
night's hunger costs points.
