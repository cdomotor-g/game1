# A hero's career

A hero is not dealt fresh every game. What they know and how far they have come is written on a character record sheet at the end of one game and carried into the next; what they own is not.

{{fig:board:record,card:CHR-08,card:CHR-21,plate:item-waterskin|frieze}}

## Wisdom and level

{{fig:card:CHR-08|margin|Old Mother Keswick: as wise as any card a player can be dealt.}}

Two tracks on the player board belong to a hero's career, and only a character card prints them.

| Track | What it is | What moves it |
| --- | --- | --- |
| I Wisdom | What you know and notice. Task cards test it | Nothing in play but drink, and only until you sleep. It rises at a milestone, and for one game by puzzles done for townsfolk or by a free point ([Quests and campaigns](15-quests-and-campaigns.md)) |
| L Level | How far you have come, {{rules.level.from}} to {{rules.level.to}} | Deeds. It never comes down |

## Tests

{{fig:plate:monster-stone-boar|margin|Befriending is a test of Charisma; most task cards test Wisdom.}}

A card that asks whether you manage something names a characteristic and a number. Roll a {{rules.test.die}}, add the characteristic, and pass on the number or over it. Befriending a monster is a test of Charisma at {{rules.charisma.befriend.threshold}}; a task card prints its own.

## Task cards

{{fig:tile:inn|margin|A task can be swapped at any inn.}}

There are {{count:tasks.tasks}} task cards, all in Annex II.

1. **Hold {{tasks.hand}} task at a time,** face down beside your board. You are dealt one at setup.
2. **Do what it says.** A task with a test is done when you meet its condition and pass the test; fail the test and you may try again whenever you meet the condition again.
3. **Take its deeds,** put it at the bottom of the deck, and draw the next.
4. **Swap it** at any inn for {{tasks.swap.coin}} coin: bottom of the deck, draw another. Nobody knew you had promised anything.

## Deeds and levels

{{fig:board:player|wide|The L track, the V columns whose ten-thousands column pays a deed of fame, and A CAREER under them.}}

- **A mini quest done** is worth its complexity in deeds. **Each stage of a campaign quest** done is worth the campaign quest's complexity.
- **A task card done** is worth the deeds it prints, and so is a job done for townsfolk. Raiders beaten off are worth {{raids.win.deeds}} ([Quests and campaigns](15-quests-and-campaigns.md)).
- **Fame.** In free play, {{score.fame.rule}} A player whose town is the talk of the coast has a hero people have heard of.
- **A deed scores.** Every deed a quest or a task pays scores {{pts:score.points[id=deed].scores}} on your V columns as well, the moment you take it. A deed of fame scores nothing, so the two never feed each other round in a circle.
- **Count deeds on your record sheet,** never on the board: tick a box on the deeds ladder for each one.
- **To reach a level costs as many deeds as the level.** Level 1 costs 1 deed, level 2 two more, level 3 three more. When the ticks reach the level you are rising to, move the L marker up a rung, clear the ladder and carry anything left over. From {{rules.level.from}} to {{rules.level.to}} is {{rules.level.toTop}} deeds.
- **Every {{rules.level.milestones.every}}th level is a milestone.** Choose one rise and write it on your record sheet: health +1, strength +1, wisdom +1, charisma +1 or burden +2. Raise that track now, and that box in every game after. A rise that would take a number past {{components.board.track.to}} is chosen again.

- **A level opens quests.** {{rules.level.questGate}} A level adds nothing to a test.

## Drink

{{fig:plate:item-waterskin|margin|A wineskin is a waterskin filled at an inn: three draughts, each one company and folly.}}

Ale, wine and mead are drink. A draught comes from a wineskin or a cup at an inn, {{rules.drink.coinPerCup}} coin.

1. **Each draught** puts your Charisma up {{rules.drink.perDraught.charisma}} and your Wisdom down {{abs:rules.drink.perDraught.wisdom}}, and takes {{rules.upkeep.thirst.eased.perDraught}} rungs off Thirst as water does.
2. **It lasts until you next sleep,** at a camp or in a bed. Then put Charisma back to its box and Wisdom back up by as many rungs as drink took off.
3. **Wisdom stops at 0.** A hero whose Wisdom reaches 0 by drinking is drunk: they do nothing else that round — no leg, no job, no task — fight only if something attacks them, and sleep where they stand.

## The record sheet

{{fig:board:record|wide|The character record sheet: what lasts, the rises, the deeds ladder, what each level costs, and the games played.}}

One sheet per hero, kept between games, filled in pencil.

**At the end of a game**, write on the next row of the log: the deeds earned, the level reached, the deeds left over, and any rise taken. Write Wisdom as it stands after a night's sleep.

**At the start of the next**, set up from the card and then from the sheet, as [Setting up](03-setting-up.md) says: level from the sheet, every rise added to its box.

**What carries:** level, the deeds toward the next one, every rise taken. **What does not:** coin, kit and cards, health or strength lost, hunger, thirst, and drink. A veteran walks into a new game with what they are and nothing they own.
