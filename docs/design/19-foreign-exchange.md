# Foreign exchange

A town on the real Earth should pay in its own coin, and a stranger who wants to buy there should have to change money first. That is the whole idea. What follows is how to make it play like the rest of this game's market: rolled, read on the same ruler, moved by what the players do, and never multiplied. It is written as a proposal, **P-61** in the review, and `data/currencies.json` holds its numbers; no chapter prints it until the designer adopts it.

{{fig:plate:tile-trading-house|margin|The money-changer sits in the market, beside the merchant.}}

## What it should teach

- **A coin is worth what people will give for it.** A rate rises when a region's goods are wanted and falls when they are not, and the players' own errands are what want them.
- **Changing money costs.** Every changer buys for a little less than it sells. A traveller who changes money and changes it straight back has paid for nothing.
- **A weak coin makes a region cheap to buy from**, and that brings buyers, and the buyers strengthen the coin. Exchange rates correct themselves, slowly and not always.
- **Printing money is borrowing from everyone who holds it.** A mint that debases its coin gets something for nothing now, and every holder of that coin, the minter included, pays for it for the rest of the game.
- **Money has a history and a place.** The drachma, the denarius, the Spanish dollar, the rupee, silver by weight in China and cowrie shells in West Africa were all real, and a market on the Atlas pays in the one that was really spent there.

## Why it can be addition

Two currencies against each other is a ratio, and a ratio is division, which nothing at this table does. The way round it is the way merchants took for centuries: compare every coin against **silver**, the metal that was in it. A rate is the silver that a **lot of 10 coin** fetches, a whole number on a printed row. Changing drachmas for denarii is two look-ups: sell the drachmas for silver, buy denarii with the silver. Whatever silver is left stays silver, which any changer takes and no market does.

The row is nine places, `6 · 7 · 8 · 9 · 10 · 11 · 12 · 13 · 14`, starting at par in the middle. A child can read it without a key: a coin at 12 fetches two more silver a lot than it did at the start.

## How a rate moves

Exactly as a price does. In every Market phase each currency in play rolls two blue dice for demand, two red for supply and the green die, adds its **pulls**, and reads the net on the swing ruler. The ruler says how many places to step along the row. A player who has rolled one market has already learnt how a rate is scored.

The pulls are what tie the rate to the game. Each is read off something already on the table for another reason, so nothing has to be remembered:

| Pull | Read off | Adds |
| --- | --- | --- |
| **The tray** | The changers' stack of that coin, which grows when players sell it and shrinks when they buy it | +2 when empty, +1 when below its start, −1 above it, −2 at double |
| **Debasement** | The leftmost figure still showing on the coin's debasement strip | 0 down to −3, for good |
| **Debt** | Debt chits on the bank ladders of the coin's towns (P-44) | −1 at two, −2 at four |
| **Trouble** | Towns of the coin at the riot line on their unrest track | −1 |

The tray is the one that makes the rate the players' own. Nobody buys a foreign coin for its looks: a player buys drachmas because Athens sells something they want. So the tray is the trade balance, read off a pile of coin.

## A worked example

Ana's town is in Greece and pays in drachmas; Ben's is in Italy and pays in denarii. Both rates stand at 10 and both trays hold 6 lots. The changer's spread is 1 silver a lot.

1. **Ana's trader wants 20 denarii of Roman goods.** At the changer in Rome she sells three lots of drachmas for silver at 10 − 1 = 9 each: 27 silver. She buys two lots of denarii at 10 + 1 = 11 each: 22 silver. She has her 20 denarii and 5 silver over. Changing money cost her the 6 silver the spread took on five lots. The drachma tray now holds 9 lots and the denarius tray 4.
2. **The Market phase.** The drachma rolls demand 7, supply 8 and a 0 on the green die: −1; its tray is above its start, −1 more; net −2 is *Soften*, one place down, to 9. The denarius rolls 6 against 6 and +2 on the green: +2; its tray is below its start, +1; net +3 is *Firm*, one place up, to 11.
3. **What it means.** A lot of drachmas now fetches 9 silver and a lot of denarii costs 12. Athenian goods are cheaper to anyone paying in silver, and Roman goods dearer. If Ben sends a trader to Athens, he gets more drachmas for his denarii than he would have, and his buying empties the drachma tray again. Nobody had to be told why.
4. **Ben debases.** Rome holds the denarius's mint. Short of coin to finish a building, Ben takes a free lot of denarii and puts a pip on the denarius's strip. The leftmost figure showing is now −1, and every Market phase for the rest of the game the denarius adds −1. Ben has 10 coin he did not have. Every denarius he holds, and every denarius Ana holds, is a little worth less from now on.

Two things the players will find without being told. A player paying a bill in a market that takes either coin pays in the worse one and keeps the better: **Gresham's law**, that bad money drives out good, which Thomas Gresham set out in 1558 and Henry Dunning Macleod named in 1858. And a player who borrows heavily (P-44) is weakening the coin their own town pays in.

## Region and period

A currency area is a set of regions on one board, in one period. Three periods are drawn up, one per board that could use them:

- **The age of heroes** (the Wine-dark Sea, about 1200 BC): no coin at all. Homer's people barter and reckon in oxen; in the *Iliad* Glaucus trades gold armour worth a hundred oxen for bronze worth nine. The first coins were struck in Lydia some five hundred years later. The Odyssey campaign is right to have no exchange.
- **Rome, Carthage and the kings after Alexander** (the Mediterranean board, about 200 BC): the Athenian drachma, the Seleucid tetradrachm, the Ptolemaic drachma, the Roman denarius and the Carthaginian shekel. Ptolemaic Egypt is the best lesson on the board: it kept a closed currency, and a foreign merchant had to change his coin for the king's to trade there at all.
- **The first world trade** (the Atlas, about 1600): the Spanish dollar, the Ottoman akçe, the Mughal rupee, silver by the tael in China and cowrie shells in West Africa. The Spice Islands spend the Spanish dollar that comes through Manila, which is what is now called dollarisation; North America and Siberia have no coin at the Atlas's scale and barter.

Each coin in `data/currencies.json` carries a line about it and the book it was checked against. A region with no coin of its own either takes a neighbour's or takes any coin at par.

## What it costs the table

A game where every player is in one currency area plays exactly as it does now: there is nothing to change, so the changer, the trays and the exchange ledger never come out of the box. The cost arrives only when two areas are in play, and it is one ledger row per currency, one tray per currency, a strip per mint, and a stack of silver. The twin (`docs/js/engine.js`) would roll the rates and keep the trays the way it keeps prices.

## What it does not do

- It does not price goods in silver. Every market still prices in its own coin, from the same printed rows; a rate only says what that coin is worth to a stranger.
- It does not let two coins be changed directly at a changer. Two players may, at any rate they agree, which is how a trade at a fair usually went.
- It does not model interest rates, central banks or paper money. Those are later ideas, and the bank (P-44) is where they would start.
