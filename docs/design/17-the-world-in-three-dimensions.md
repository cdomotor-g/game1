# The world in three dimensions

The board game is meant to have a twin you can walk around in: the same world, seen from inside, in first person, played by the same rules. This note sets down what that twin is for, what it must never be allowed to do, and the order it gets built in. It was written before any of it was built, so that the work leading up to it would be shaped for it; the one-player world (step 5 below) now stands, and its computer players have begun.

{{fig:plate:tile-market,plate:tile-farm,plate:character-chr-01,plate:vehicle-veh-08|frieze}}

## What it is for

The same thing the board game is for: a game that teaches without saying so. That means geography from walking and sailing a real-shaped world with real winds, economics from markets whose prices move in front of you, and the arithmetic of dice from rolling them. The campaigns teach history and story, starting with the Odyssey. Between one and four players, at first one or two at home, and computer-controlled players for anyone short of a table.

## The one rule it must keep

**The rules exist once.** The 3D world is a view of the game, the way the cards, the book and the boards are views of the data. It never holds a rule of its own. Every price, every harvest and every fight is settled by the same engine the simulator and the playtest tool run, reading the same data. If walking around the world needs something the rules do not say, the answer is a finding in the review and a rule in the book, never a number typed into the 3D code.

That is why ready-made voxel games were set aside. Minecraft and Luanti (an open-source Minecraft-like engine) would each mean writing the rules a second time inside them, in a second language, and building square blocks on top of hexes. Minecraft also needs a paid licence per player. The world is built instead in the browser, with a free 3D library such as Three.js or Babylon.js, so it runs the engine as it is and can be served from the same website as everything else.

## Time: the day is played, the night is not

Of the six phases of a round, only the Actions phase asks anybody to choose anything. So in the 3D world **the Actions phase is the day** and the other five are **the night**. You walk around your town during the day, the rules settle everything else overnight, and nobody ever plays through a night or waits for one.

The rules count days and hours of effort, never seconds, so **how long a day lasts is a setting, not a rule**. At the table it is an hourglass (P-20). Online, with players together, it might be fifteen minutes. In a slow game played whenever people have a moment, it might be one real day. The rules are the same in every case.

- **Travel is an order, not a walk.** "Sail to Ithaca, three days" is set during the day and moves on each night. You can play the encounters along the way, and the voyage holds nobody up.
- **Time passes while you are away.** A town left alone runs on **standing orders**: the jobs it was given, what to sell and at what price. Each night it plays them, and things can go wrong. Food spoils, unrest rises, a card hits. When you come back you put it right.
- **There is a safety net.** A town left alone for about a week goes quiet and stops changing, so a holiday never wipes out a player's town.
- **Days are the same length for everybody**, because the markets are shared.

Because the engine's dice can be replayed from a seed, a server does not have to run the world around the clock. It keeps the game and the time it was last brought up to date, and whenever somebody opens it, it works out the missing days, all towns together, one day at a time. The playtest tool already keeps a game this way.

## Markets, plural

There will be many markets, so that a player can buy where a good is cheap and sell where it is dear, and learn arbitrage by doing it. The engine already treats a market as a place rather than as part of a town. Travel between markets is now in the engine and was played once (game 2, step 2 of the order of work): each place keeps its own ledger and board, and a trader walks the road a day leg a night. The first game found that the road, not the price, is what decides whether a trade pays, so the 3D world will need the same worked-out journey times the engine already gives it.

## Players you can meet

Computer-controlled players make their decisions the way the simulator's bots do: with fixed strategies that are free to run and cannot cheat. The first of them is now in the world: the simulator's own strategy, kept once and played by both, says what it wants to do as the moves a person makes, and the table says yes or no to them exactly as it does to a person. One that shares your place stands its town in the hex beside yours and walks to the building, the site or the stall where its next move is made, so you can watch a strategy work; one at the far end of the road is what gives your trader a market to sell in. Talking to people in the world (a quest-giver, a merchant, a god in a doorway) could be done with an AI language model. That costs money per conversation and needs a small server, so the key that pays for it stays private.

## How it looks

At first, the drawn plates are stood up as paper cut-outs in a 3D world. This is cheap, it matches the house style, and it needs no modelling. Later come simple low-poly 3D models (built from a small number of flat faces), and the miniatures tools already turn a character's plate into a 3D figure. Every person and building is drawn through one slot that says how it looks, so changing cut-outs for models is a change in one place.

The first walkable slice keeps both halves of that promise. The slot hands back the same plate the building tile is drawn from, cut with the same crop the tiles and cards use, so a building in the world and its tile on the table are one picture. And the world holds no rule of its own: every hour spent, every sale at the stall and every card answered is a move put to the same table the playtest tool plays, so the 3D view and the text game cannot disagree about what happened.

Then the cut-outs became models, and the models got insides. A building is a handful of simple solids read off its own record, the same solid on screen and on the 3D printer. Walking through its door takes you into the room the outside promised: the same walls made hollow, the same windows, and the furniture its numbers already say it has - a bed for each worker it houses, a bench for each worker slot, crates for its storage. Nobody furnishes a room by hand, for the reason nobody types a footprint: the building already carries the numbers, and a second copy of them would drift. The inside is a view, like looking round another town, so the rules never learn that you went in; and the printed model stays solid, because a hollow building is a print that needs supports.

## Where it lives

One player and the bots fit entirely in the website as it is published now, free of charge. Two players in different houses need somewhere to keep the shared game and pass moves between them, such as a small database or a small always-on server. Supabase and Cloudflare are both already connected to this project, and both have free tiers.

**The server is a referee, not a world.** Because a game is its seed and its list of moves, the server never has to send anybody a position. It keeps the list, and each player's page replays it on the same rules code and arrives at the same game. The server's one job is to say yes or no to a move: it plays the move on its own copy first, keeps it if the table accepts it and refuses it if not. That is the whole defence against a page that cheats, and it costs nothing, because the table already refuses anything the rules do not allow. The computer players are played on the server, a whole day at dawn, so every page sees the same computer moves. A day ends when everybody has passed or, in a game with a day length, when the day's time runs out; how long that is stays a setting.

The first server is about two hundred lines of plain Node with nothing to install (`tools/server.mjs`). A game is made with a seat for each person and each computer player; each person gets a join code for their own seat, and joining swaps it for a private token that moves that seat and no other. A page asks for the moves after the last one it has, and may wait for the next one to come. It keeps each game in a file of its own, so a server that stops and starts again opens every game where it was. `tools/check-server.mjs` plays two people and a computer player through it and checks that both people's copies stand exactly where the server stands.

The 3D page joins a game on a server with `?server=<url>&game=<id>&seat=<n>&code=<c>`. It plays the seat in its link, not seat 0; joining swaps the code for a token kept in the browser; every move its player makes is sent to the server first and played on the page only when the server's list of moves comes back with it, so two pages can never disagree about the order. The page waits on the server for everybody else's moves and plays each through the same table code, and a night that the server turns (when the last seat has passed, or the day's time has run out) shows its sheet on every page. The page moves no computer player: those are played on the server. The start sheet's *Play with another person* makes a game on a server and gives a link for each person. Going away sends one move, `away`, which passes today; the server plays the days. `tools/server-proof.mjs` opens two browsers on one server and checks that both pages stand where the server stands after a day.

What is left of step 7 is two things, in order: a home that is always on, then a game played by two people.

**The home: a Cloudflare Worker with one Durable Object per game** (the designer's pick, kept). A Durable Object is a small always-available box that holds one game and runs one thing at a time, so two people's moves can never arrive in the same instant and the order of moves is the order they reached the box. What changes from `tools/server.mjs` is how it is kept and woken, never what it decides:

- *Keeping.* The seed, the moves, the join codes and the tokens go into the object's own storage instead of a file, and every move is saved before it is answered.
- *The clock.* The object sets an alarm for the day's end instead of a ten-second timer, and sleeps between.
- *Waiting for the next move.* A page's long wait is capped at about twenty-five seconds so a sleeping object is not held awake; the page asks again. (A web socket that lets the object sleep is the later upgrade and is not needed for two people.)
- *The rules code.* The server now loads the twin by running the page's files with `new Function`, which a Worker refuses. The files run fine as ordinary strict code (checked), so the Worker is given them as one bundle made at build time, the same files the pages load.
- *The site.* Pages stays where it is, free; the Worker serves only `/api/games`, and the start sheet is given its address.

Cost, at list price and to be confirmed when signing in: the free plan covers games for a handful of friends (it has a daily allowance of requests and of box-time, and a game of two people uses a small part of it); the paid plan is about US$5 a month if it is ever outgrown. The alternatives were a small paid always-on machine running `tools/server.mjs` as it is (about US$4 to 6 a month, no code to change, but a machine to look after) and Supabase (already connected, but its stateless functions would need the referee rewritten around a table, and a free project pauses when idle). The Worker costs the most to build and the least to keep.

**How two people join.** The first person opens *Play with another person* on the start sheet, picks a seat and the day length, and gets two links, one for each seat. They keep theirs and send the other by any message. Opening a link swaps its code for a token kept in that browser (it moves that seat and no other), and the page waits for the other seat to arrive. Nobody makes an account. Losing the browser's storage loses the seat until the link is opened again, which is why a link can be opened again. A lobby of open games is a separate later idea (Good to great 5.3).

**Then the game.** Two people play a whole game on it, and what they find goes into the review like every other game.

## Going between towns: ride along, then the road, then open land

A young tester walked to the edge of their town and stopped, and could not see how to reach the next one. The designer chose three steps, in this order, and asked that each one be built so the next can grow from it rather than replace it (18 Dec 2026):

1. **Ride along.** When a trader sets out, the player can go with the cart and watch it travel the real road to the other town, then arrive and look round there. The rules do not change: the trip is still an order, and the cart moves at the share of the way the day's hours have paid for.
2. **The squeezed road.** The player walks or rides the road themselves, a shortened copy of the real road between neighbouring towns, with the day's clock running while they go. Built as proposal P-113 (below).
3. **Open land.** Leaving the road, anywhere. Not ruled out. It needs land loaded in pieces as you go, a clock rule for wandering, and a way for a shared game to agree where everybody is.

What keeps them one piece of work rather than three:

- **One journey, three views.** A trip is the real road between two places and the share of it done, worked out from the game's own hours. The ride-along shows that share; the squeezed road lets the player move it; open land lets the path leave the road. Nothing about a trip is a film made for one step and thrown away.
- **The land comes in pieces along the road.** Each piece is the real ground at that point, classified and cleared the way a town's ground is. The ride-along loads the pieces the cart passes; the road walk loads the same pieces under the player's feet; open land loads pieces either side of the road too.
- **The clock is the game's, never the screen's.** How far along the road anyone is comes from hours spent, so the board game, the 3D page and a shared game all agree, whichever view is on.

How the ride-along was built (18 Dec 2026):

- **Riding along is going away.** The first night of the ride is the same move as going away, so your town plays its standing orders while you are on the road, and every night after it is a day waited. The rules did not change for it.
- **Skip spends the same days.** The designer asked for a Skip button that jumps to arriving but still takes the time. Skip turns the nights left at once, the same nights the ride would have turned, so the clock reads the same either way.
- **The trip is one model, and the page only looks at it.** `docs/js/journey.js` reads the trip off the table: which road, which way, the days in each leg, and how far along the cart is from the day's hours. The squeezed road will move the same number by walking; open land will let the same path leave the road.
- **The road is drawn in pieces from the region map.** Each hex the cart is near is a draped sheet in its terrain's colour with trees, rocks, bushes or reeds by terrain (`world.rideAlong.props` in `data/components.json`), and the ground of the town you set out from stays real until you leave it. When the real ground along a road is sampled, it will take the place of these sheets one piece at a time.
- **Land only, and not in shared games yet.** A boat, an airship or a train is not ridden. A shared game would need every player to agree when the nights turn, which waits for the shared clock.
- **A compass and the Atlas help you find your way.** A small compass points to the signpost, or while riding to the town you are going to, with north on its rim where the ground is real. The Atlas has its own button on the bar.

How the squeezed road was built (18 Dec 2026, proposal P-113, every recommended choice):

- **One map hex is one hex on the ground.** The road you walk is the same strip of hexes the ride-along draws, so a road of six hexes is a walk of a few minutes.
- **The pace track is the clock.** `Heroes.legPlan` in `docs/js/hero.js` works out today's leg before a step is taken, from the same costs `walk()` charges, and the page will not let you walk past where the track runs out. *Camp here*, ending the day or the sand running out makes the day's move for the hexes you crossed. `walk()` now plays the plan, so the two cannot disagree.
- **Walking is going away.** A hero's move no longer brings the town back from its standing orders (Book I, *Away from the table*). The first night you camp is the 'away' move, every night after is a day waited, as with the ride-along. Next morning you stand where you camped.
- **You can ride with your trader, out and home.** A hero standing where the trader sets out from gets up on the cart when you ride along (the hero move `ride`), and gets down where it comes in.
- **Built round the hex, not the road.** A hex on a laid road costs the road's cost and any other hex its ground's, so stepping off the road later needs no new rule of cost.
- **How it is laid out on screen** is `Journey.footLeg` (one function the page and `tools/check-heroes.mjs` share), and how wide the strip is and how close to the end counts as there is `world.walkRoad` in `data/components.json`.
- **Not yet.** Shared games, and the discovery roll shown as a figure on the road ahead (it is made, and printed in the morning paper). Giving the town orders from the road waits on a spell, proposal P-114.

## The order of work

1. **Finish the rules by playing them in text.** The engine grows to cover the whole game, and games are played through the playtest tool, with findings going into the review. This is happening now.
2. **Several markets and travel between them**, playtested.
3. **The event cards**, which the engine mostly cannot play yet.
4. **The clock**: the day-length setting, standing orders, catching up on missed days, and the safety net.
5. **The 3D world for one player**: one hex of ground, buildings as cut-outs, the day and the night, and the market as a stall.
6. **Computer-controlled players** walking about in it.
7. **Two players on a server.**
8. **Low-poly models.**

The 3D work starts at step 5, once the engine can play a whole game across more than one market and the review's open proposals on the round have been settled. Starting earlier would mean building a world on rules that are still moving.
