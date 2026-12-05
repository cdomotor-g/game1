#!/usr/bin/env node
/**
 * Battle in text, checked against what docs/js/battle.js says it plays and the
 * rules it cites (ADVENTURE.md step 7, GOOD-TO-GREAT 3.4): blue against red as
 * rules.json conflict.battle prints it; a monster met and not outrun dealt onto
 * its own board, run by the player to the left; one exchange a round while both
 * sides stay, fought at nightfall when nobody moves by day; running, slaying,
 * enslaving and befriending as hero moves through Table.act; a fight at sea that
 * holds the ship; a hero who falls; and passage on a merchantman (P-69, adopted).
 *
 * Nothing here is a game. Where a check needs a fight to last, it sets the
 * monster's health on its board by hand and says so: the check is of the rule,
 * not of the dice.
 *
 *   node tools/check-battle.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/hero.js', 'docs/js/battle.js', 'docs/js/arcana.js', 'docs/js/atlas.js', 'docs/js/voyage.js', 'docs/js/campaign.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { GameData: D, Engine: E, Table: T, Heroes: H, Battles: B, Voyages: V } = shim;
const R = D.rules;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const seats = () => [{ peopleId: 'human', name: 'Ada', place: 'vale', character: 'corin-vale' }, { peopleId: 'human', name: 'Bo', place: 'harbour', character: 'berga-understone' }];
const fresh = (seed = 7) => T.newTable({ seed, heroes: true, seats: seats() });
const hero = (t, i, a) => T.act(t, i, { kind: 'hero', ...a }).ok;
const day = (t) => { for (const [i, s] of t.seats.entries()) if (!s.done) T.act(t, i, { kind: 'pass' }); };
const gapOf = (t) => (seat, kind, text) => { if (!t.gaps.some((g) => g.kind === kind && g.round === t.round)) t.gaps.push({ round: t.round, seat, kind, text }); };
const monster = (id) => D.raw.monsters.monsters.find((m) => m.id === id);
const foeOf = (id) => { const m = monster(id); return { card: m, name: m.name, strength: m.strength, armour: m.armour || 0, pace: m.pace, health: m.health, wounds: 0, lair: null }; };
const route = D.raw.places.routes.find((r) => r.id === 'vale-harbour');
const sc = D.raw.score.monster;
const opts = D.raw.monsters.encounterOptions;
const logSince = (t, i, k) => t.seats[i].town.log.slice(k).map((l) => l.text).join(' / ');

/** Seat 0's hero stands on the first hex of the road out of the Vale, bare-handed, so the dice are the only gear. */
function onRoad(t, i = 0) {
  const h = t.seats[i].hero, s = t.seats[i];
  const order = route.ground.map((_, k) => k);
  if (route.between[0] !== s.place) order.reverse();
  h.road = { route: route.id, from: s.place, to: route.between.find((p) => p !== s.place), order, next: 1, hex: order[0] };
  h.at = null; h.kit = []; h.walked = t.round;
  return h;
}
/** A monster met where the hero stands, the hero standing whatever the footrace says. */
function meet(t, id, i = 0) {
  const h = t.seats[i].hero;
  h.answer = 'fight';
  H.meet(t, i, foeOf(id), gapOf(t));
  return h;
}

{ // rules.json conflict.battle: one subtraction, blue against red
  const fixed = (u) => ({ rng: () => u });
  const face = (u) => 1 + Math.floor(u * R.conflict.battleDice.faces);
  const r = E.battle(fixed(0.5), { strength: 4 }, { strength: 2, armour: 1 });
  const dice = R.conflict.battleDice.count * face(0.5);
  check('yours = strength + gear + 2 blue; theirs = strength + armour + 2 red', r.yours === 4 + dice && r.theirs === 2 + 1 + dice);
  check('...and the lower loses the difference', r.wounded === 'them' && r.damage === 1);
  const tie = E.battle(fixed(0.5), { strength: 3 }, { strength: 2, armour: 1 });
  check('a tie wounds nobody (Law 12.2.1.3)', tie.wounded === null && tie.damage === 0);
  let k = 0; const seq = [0.99, 0, 0.5];
  const three = E.battle({ rng: () => seq[k++ % 3] }, { strength: 0, extraDie: true }, { strength: 0 });
  check('a third die is rolled and the best two kept (Law 12.2.3)', three.yours === face(0.99) + face(0.5));
}

{ // Law 11.3.1: the encounter board, the runner, the first exchange
  const t = fresh();
  const h = onRoad(t);
  h.health = 99; h.strength = 0;
  meet(t, 'cinder-wolf');
  const b = h.battle, m = monster('cinder-wolf');
  check('a monster met and not run from begins a battle held on the hero', !!b && b.monster === 'cinder-wolf');
  check('its board is set from its strip: H, S, P and M; A printed (Law 11.3.1.2)', b.healthBox === m.health && b.strength === m.strength && b.pace === m.pace && b.mana === (m.start.mana || 0) && b.armour === m.armour);
  check('...every number on it inside the board\'s 0 to ceiling', [b.healthBox, b.strength, b.pace, b.mana].every((n) => n >= 0 && n <= D.raw.components.board.track.to));
  check('the player to the left runs it (Law 11.3.1.3)', b.runBy === 1);
  check('the meeting is the battle\'s first exchange (Law 12.2.1)', b.exchanges === 1 && b.last === t.round);
  check('its bounty is its S plus its H, up 100 for every wound it dealt (Law 11.3.1.2, 11.3.1.4)', b.bounty === (m.strength + m.health) * sc.per + b.wounds * sc.perWound);
  const lair = t.lairs.find((l) => l.id === b.lair);
  check('it stands on its hex as a lair, its health on the record (Law 12.2.7)', lair && lair.route === route.id && lair.hex === h.road.hex && lair.health === b.health && lair.battle === 0);
  const sp = fresh(); const sh = onRoad(sp); sh.health = 99; sh.strength = 0;
  meet(sp, 'great-squid');
  /* A card's special rule is data now (P-92, adopted): the squid that loses an exchange and still stands inks on its die and is gone (Law 12.1.4). */
  const ink = monster('great-squid').specialDoes;
  check('a card\'s special rule is data beside its words (P-92): the great squid flees on a loss', ink && ink.kind === 'flees' && ink.after === 'loss');
  check('...so its rule is played, not written down as a gap (Law 12.1.4)', !sp.gaps.some((g) => g.kind === 'battle-special'));
  sp.seats[0].hero.battle.health = 60; sp.seats[0].hero.battle.last = 0;
  let inked = false;
  for (let k = 0; k < 30 && !inked; k++) {
    const sb = sp.seats[0].hero.battle; if (!sb) break;
    sh.strength = 40; sh.health = 99; sb.last = 0; sb.health = 60;
    hero(sp, 0, { do: 'fight' });
    inked = !sp.seats[0].hero.battle;
  }
  check(`...it loses, rolls its ${ink.die}, and on ${ink.atLeast} or more inks and is gone: no lair, no spoils`, inked && !sp.lairs.some((l) => l.monster === 'great-squid') && /it is gone/.test(logSince(sp, 0, 0)));
  /* The Laestrygonians throw from the cliffs: the first exchange is fought with no gear on the hero (P-92). */
  const lt = fresh(); const lh = onRoad(lt); lh.health = 99;
  lh.kit = [{ id: 'sword', wear: 0 }];
  meet(lt, 'laestrygonian');
  const lr = lh.battle && lh.battle.roll;
  check('the Laestrygonians\' first exchange is at range: the hero\'s gear counts for nothing (P-92)', !!lr && lr.blue.gear === 0);
  /* while the battle stands */
  check('a hero in a battle cannot walk on', !hero(t, 0, { do: 'walk' }));
  check('...nor fight twice in one round', !hero(t, 0, { do: 'fight' }));
  check('...and may read where it stands', hero(t, 0, { do: 'battle' }));
  check('a wolf the card does not let you enslave is refused (Law 12.1.2)', !hero(t, 0, { do: 'fight', enslave: true }));
  check('the wolf is faster than the hero, so the hero may not run (Law 12.1.5.1)', !hero(t, 0, { do: 'flee' }) && !!h.battle);
  /* a round with no move: both stayed, so the exchange is fought at nightfall */
  b.health = 50; lair.health = 50;   // the check is of the rounds, not of the wolf's luck
  day(t);
  check('the meeting was the round\'s exchange: no second one that night (Law 12.2.1)', h.battle && h.battle.exchanges === 1);
  const round = t.round;
  day(t);
  check('a round with no blow struck by day is fought at nightfall (Law 12.2.1)', h.battle && h.battle.exchanges === 2 && h.battle.last === round);
  check('the monster stays every round, and it is no longer a gap (Law 12.2.6, P-87 adopted)', !t.gaps.some((g) => g.kind === 'battle-monster-stays'));
  check('...and the fight is fought by day when the hero moves', hero(t, 0, { do: 'fight' }) && h.battle.exchanges === 3 && h.battle.last === t.round);
  const bounty = h.battle.bounty, wounds = h.battle.wounds;
  check('every wound it deals adds to its bounty (Law 11.3.1.4)', bounty === (m.strength + m.health) * sc.per + wounds * sc.perWound);
  /* slay */
  const renown = (t.seats[0].town.points || {}).renown || 0, mana = h.mana;
  day(t);
  h.strength = 60;
  check('slain: the hero fights it to 0', hero(t, 0, { do: 'fight' }) && !h.battle);
  check('...its bounty onto the slayer\'s V columns (Law 12.4.1)', (t.seats[0].town.points.renown - renown) >= bounty);
  check('...the lair is gone from its hex', !t.lairs.some((l) => l.id === lair.id));
  check('...and its mana is the lesser of its Y and the purple die (Law 12.4.2)', h.mana - mana >= 0 && h.mana - mana <= m.manaYield);
}

{ // Law 12.1.5, 12.2.6, 12.2.7: running, and what is left behind
  const t = fresh();
  const h = onRoad(t);
  h.health = 99; h.strength = 0;
  meet(t, 'gravel-wyrm');
  const b = h.battle;
  b.health = 5;
  const id = b.lair, hex = h.road.hex;
  check('a hero faster than the monster may run in the middle of a battle (Law 12.2.6)', hero(t, 0, { do: 'flee' }) && !h.battle);
  const lair = t.lairs.find((l) => l.id === id);
  check('...the monster stays on its hex, a lair healed to its full H as its board is cleared (Law 12.2.7, P-88 adopted)', lair && lair.hex === hex && lair.health === monster('gravel-wyrm').health && lair.battle === undefined);
  check('...and the hero is back the way they came (Law 12.1.5.2)', !h.road || h.road.hex !== hex || h.at === 'vale');
  /* met again */
  const u = fresh();
  const w = onRoad(u);
  u.lairs = [{ ...lair }];
  w.health = 99; w.strength = 0; w.answer = 'fight';
  w.road.next = 0; w.walked = 0;
  hero(u, 0, { do: 'walk', hexes: 1 });
  check('a lair met again starts again at its full H (Law 12.2.7, P-88 adopted)', w.battle && w.battle.healthBox === monster('gravel-wyrm').health && w.battle.health > 5, `${w.battle && w.battle.health} of ${monster('gravel-wyrm').health}`);
  check('...and its bounty starts again at its S plus its H (Law 11.3.1.5)', w.battle && w.battle.bounty === (monster('gravel-wyrm').strength + monster('gravel-wyrm').health) * sc.per + w.battle.wounds * sc.perWound);
  check('not in a battle: fight, flee and befriend are refused', !hero(fresh(), 0, { do: 'fight' }) && !hero(fresh(), 0, { do: 'flee' }) && !hero(fresh(), 0, { do: 'befriend' }));
}

{ // what a screen reads (docs/js/battlescene.js, ADVENTURE.md step 8): readers only, the rules stay here
  const t = fresh();
  const h = onRoad(t);
  h.health = 99; h.strength = 0;
  meet(t, 'cinder-wolf');
  const b = h.battle, r = b.roll;
  check('every exchange keeps its dice as plain data: blue and red, best first, two counted', r && r.blue.dice.length >= 2 && r.red.dice.length >= 2 && r.blue.kept === R.conflict.battleDice.count && r.blue.dice.every((d, k, a) => k === 0 || a[k - 1] >= d));
  const sum = (p) => p.strength + p.gear + p.dice.slice(0, p.kept).reduce((n, d) => n + d, 0);
  check('...and the sum on each side is strength + gear + the dice kept (Law 12.2.1)', sum(r.blue) === r.yours && sum(r.red) === r.theirs, `${r.yours} vs ${r.theirs}`);
  const v = B.view(t, 0);
  check('Battles.view gives the board, the card\'s plate and the moves', v && v.board.bounty === b.bounty && v.monster.plate === 'monster-cinder-wolf' && v.runBy === t.seats[1].name);
  check('...fight refused today, with the reason (Law 12.2.1)', !v.can.fight && /fought/.test(v.why.fight));
  check('...enslave refused by the card (Law 12.1.2)', !v.can.enslave && /does not allow enslaving/.test(v.why.enslave));
  check('...flee refused: the wolf is faster (Law 12.1.5.1)', !v.can.flee && /equal is not greater/.test(v.why.flee));
  check('...befriend refused without the gift, and offered with it', !v.can.befriend && (h.pack.meat = 2, B.view(t, 0).can.befriend));
  check('...and the reader moved nothing', JSON.stringify(B.view(t, 0).board) === JSON.stringify(B.view(t, 0).board) && h.pack.meat === 2 && h.battle === b);
  check('what the reader allows, Table.act allows: flee refused there too', !hero(t, 0, { do: 'flee' }));
  day(t); h.strength = 60;
  hero(t, 0, { do: 'fight' });
  check('when it ends, how it ended is kept on the hero for the screen', !h.battle && h.fought && h.fought.how === 'slain' && h.fought.name === 'Cinder Wolf' && !!h.fought.roll);
  check('...and Battles.view reads nothing once it is over', B.view(t, 0) === null);
  /* passage as the Atlas sheet offers it */
  const u = fresh(), uh = u.seats[0].hero, ut = u.seats[0].town;
  check('Voyages.passageFrom: no harbour and no dock, no fares', V.passageFrom(u, 0) && V.passageFrom(u, 0).where === null && !V.passageFrom(u, 0).dests.length);
  ut.buildings.push({ id: 'dock', uid: 'c1' }); ut.coin = 400;
  const p = V.passageFrom(u, 0), lis = p.dests.find((d) => d.id === 'lisbon');
  const mode = D.raw.transport.modes.find((m) => m.id === 'ship');
  check('...at a dock, every port with its fare: the passage fare a round of the voyage (Law 14.5.2A)', p.where === 'dock' && lis && lis.fare === mode.passagePerRound * lis.rounds);
  const coin = ut.coin;
  check('...and the fare it shows is the fare Table.act takes', hero(u, 0, { do: 'passage', to: 'lisbon' }) && coin - ut.coin === lis.fare && uh.ship.passage);
  check('...and once aboard it offers nothing', V.passageFrom(u, 0) === null);
}

{ // Law 11.2.5 (P-94 adopted): a unique monster is not in the deck a discovery roll draws from
  const uniques = D.raw.monsters.monsters.filter((m) => m.unique);
  const ground = new Set(uniques.flatMap((m) => m.terrains || []));
  const r = D.raw.places.routes.find((x) => x.ground.some((g) => { const tr = D.raw.terrain.terrains.find((y) => y.code === g || y.id === g); return tr && ground.has(tr.id); }));
  let drawn = 0, unique = 0;
  for (let seed = 1; r && seed <= 120; seed++) {
    const t = fresh(seed), h = onRoad(t); h.health = 99; h.strength = 0; h.answer = 'fight';
    const hex = r.ground.findIndex((g) => { const tr = D.raw.terrain.terrains.find((y) => y.code === g || y.id === g); return tr && ground.has(tr.id); });
    h.road = { ...h.road, route: r.id, hex };
    H.outcome(t, 0, 'monster', { route: r, hex, gap: gapOf(t), cave: false });
    if (h.battle) { drawn++; if (monster(h.battle.monster) && monster(h.battle.monster).unique) unique++; }
  }
  check('a hundred and twenty monster rolls on ground a unique monster walks: none of them unique', !!r && drawn > 0 && unique === 0, `${drawn} met, ${unique} unique`);
}

{ // Law 12.1.3, Enslave
  const t = fresh();
  const h = onRoad(t);
  h.health = 99; h.strength = 0;
  meet(t, 'barrow-troll');
  h.battle.health = 60;   // so a win by 2 or more leaves it standing
  const town = t.seats[0].town, unrest = town.unrest;
  day(t);
  h.strength = 30;
  check('a card that allows it: enslave declared before the dice, and a win by 2 or more that leaves it standing', hero(t, 0, { do: 'fight', enslave: true }) && !h.battle);
  const own = monster('barrow-troll').enslavedDoes;
  check('...it goes to the town as a worker on its card\'s own die (P-92)', (town.thralls || []).length === 1 && town.thralls[0].die === own.die);
  const held = town.thralls; town.thralls = [];
  const food = E.foodNeed(town); town.thralls = held;
  check('...eating the food its card names each round', E.foodNeed(town) === food + own.foodPerRound);
  check('...and adding its unrest while it lives there', town.unrest === Math.min(R.population.starvation.unrestCeiling, unrest + opts.thrall.unrest));
  check('...and it leaves no lair', !t.lairs.some((l) => l.monster === 'barrow-troll'));
  const dice = town.dice ? town.dice.length : 0;
  day(t);
  check('the next labour roll has a die for it', town.dice.some((d) => d.thrall === 'barrow-troll' && d.die === own.die));
  check('unrest does not ease below what it holds up (R-160)', town.unrest >= opts.thrall.unrest);
  check('the sites its card keeps it to are written down: the town\'s thralls roll one pool of hours', t.gaps.some((g) => g.kind === 'battle-thrall-sites'));
  void dice;
}

{ // Law 12.1.3, Befriend
  const t = fresh();
  const h = onRoad(t);
  h.health = 99; h.strength = 0;
  meet(t, 'cinder-wolf');
  h.battle.health = 50;
  day(t);
  check('without the gift its card names, no offer (Law 12.1.3)', !hero(t, 0, { do: 'befriend' }) && !!h.battle);
  h.pack.meat = 3; h.charisma = -20;
  check('an offer that fails takes the gift, and the fight goes on (R-161)', hero(t, 0, { do: 'befriend' }) && !!h.battle && h.pack.meat === 1 && t.gaps.some((g) => g.kind === 'battle-befriend-fails'));
  check('...one offer a round', !hero(t, 0, { do: 'befriend' }));
  day(t);
  h.pack.meat = 2; h.charisma = 20;
  const hex = h.road.hex;
  check('the gift given and a d6 plus Charisma at the threshold: befriended', hero(t, 0, { do: 'befriend' }) && !h.battle && !h.pack.meat);
  const lair = t.lairs.find((l) => l.monster === 'cinder-wolf');
  check('...it guards its hex for its friend', lair && lair.friend === 0 && lair.hex === hex);
  check('...what it eats is written down, not invented (R-160)', t.gaps.some((g) => g.kind === 'battle-friend-food'));
  /* its friend passes; another seat's hero is attacked */
  h.road.next = h.road.order.indexOf(hex); h.walked = 0; h.answer = 'fight';
  const k = t.seats[0].town.log.length;
  hero(t, 0, { do: 'walk', hexes: 1 });
  check('its friend ending a leg there is let by', /keeps guard and lets them by/.test(logSince(t, 0, k)) && !h.battle);
  lair.hex = 2;   // a hex in the middle of the road, so the other walker ends a leg on it rather than walking through into town
  const o = t.seats[1].hero, ord = route.ground.map((_, x) => x);
  if (route.between[0] !== 'harbour') ord.reverse();
  o.road = { route: route.id, from: 'harbour', to: 'vale', order: ord, next: ord.indexOf(2), hex: ord[ord.indexOf(2) - 1] };
  o.at = null; o.health = 99; o.answer = 'fight'; o.walked = 0;
  const k1 = t.seats[1].town.log.length;
  hero(t, 1, { do: 'walk', hexes: 1 });
  check('...and it guards the hex against anybody else (Law 12.1.3)', /guards the hex for/.test(logSince(t, 1, k1)) && (!!o.battle || o.fallen || /slays|runs at/.test(logSince(t, 1, k1))));
  /* a card that does not allow it */
  const u = fresh(); const w = onRoad(u); w.health = 99; w.strength = 0;
  meet(u, 'gravel-wyrm'); w.pack.meat = 5; w.charisma = 20;
  check('a card that allows no befriending is refused (Law 12.1.2)', w.battle ? !hero(u, 0, { do: 'befriend' }) : true);
}

{ // Law 12.3.1: a hero at nothing
  const t = fresh();
  const h = onRoad(t);
  h.health = 1; h.strength = 0;
  let k = 0;
  while (h.health > 0 && k < 30) { const u = fresh(7 + k); const w = onRoad(u); w.health = 1; w.strength = 0; meet(u, 'storm-roc'); if (w.health <= 0) { Object.assign(t, u); break; } k++; }
  const w = t.seats[0].hero;
  check('a hero taken to 0 leaves the battle, and the monster stays on its hex', w.health <= 0 && !w.battle && t.lairs.some((l) => l.monster === 'storm-roc' && l.battle === undefined));
  day(t);
  check('...and falls that night, carried to a settlement (Law 14.3.1)', w.fallen && !w.road);
}

{ // a fight at sea holds the ship (ADVENTURE.md step 5, 7)
  const t = fresh();
  const tw = t.seats[0].town; tw.buildings.push({ id: 'dock', uid: 'c1' }, { id: 'harbour', uid: 'c2' }); tw.coin += 600;
  const h = t.seats[0].hero;
  hero(t, 0, { do: 'buy-ship' }); hero(t, 0, { do: 'carry', coin: 60 });
  hero(t, 0, { do: 'sail', to: 'london' });
  day(t);
  h.health = 99; h.strength = 0; h.kit = []; h.answer = 'fight';
  if (h.battle) { delete (t.lairs.find((l) => l.id === h.battle.lair) || {}).battle; h.battle = null; }
  const at = h.sea.next, hull = h.ship.hull;
  H.meet(t, 0, foeOf('deepwater-maw'), gapOf(t), false, V.seaSite(t, 0, gapOf(t)));
  check('a monster met at sea and not outrun begins a battle there', h.battle && h.battle.site.kind === 'sea');
  if (h.battle) h.battle.health = 80;
  day(t);
  check('...the ship makes no way while it lasts', h.sea && h.sea.next === at);
  check('...and a wound walks the hull down (Law 14.5.4.4)', h.ship.hull <= hull);
  const id = h.battle && h.battle.lair;
  h.ship.pace = 20;   // the check is of running at sea, not of this ship's speed
  check('a ship faster than the monster may run (Law 12.1.5.1)', hero(t, 0, { do: 'flee' }) && !h.battle);
  check('...leaving it a lair on the Atlas', t.lairs.some((l) => l.id === id && l.atlas));
  const next = h.sea.next;
  day(t);
  check('...and she sails on that night', h.sea ? h.sea.next > next : !!h.port);
}

{ // P-69 adopted, Law 14.5.2A: passage, and a harbour in a seaside town
  const town = T.freeTown('town', true), village = T.freeTown('village', true), dry = T.freeTown('town', false);
  check('a free town by the water has a harbour standing; a village a dock; a town inland neither', town.buildings.some((b) => b.id === 'harbour') && !village.buildings.some((b) => b.id === 'harbour') && village.buildings.some((b) => b.id === 'dock') && !dry.buildings.some((b) => b.id === 'harbour'));
  const t = fresh(), h = t.seats[0].hero, tw = t.seats[0].town;
  check('no harbour and no dock: no passage', !hero(t, 0, { do: 'passage', to: 'lisbon' }));
  tw.buildings.push({ id: 'dock', uid: 'c1' });
  tw.coin = 400;
  const mode = D.raw.transport.modes.find((m) => m.id === 'ship');
  const coin = tw.coin;
  check('at a dock, passage is bought for the fare a round of the voyage, paid before she sails', hero(t, 0, { do: 'passage', to: 'lisbon' }) && h.ship && h.ship.passage && tw.coin === coin - mode.passagePerRound * h.sea.rounds, `${coin - tw.coin} for ${h.sea && h.sea.rounds} rounds`);
  const rounds = h.sea.rounds;
  h.purse = 50; const purse = h.purse;
  h.health = 99;
  let n = 0;
  while (h.sea && n < 40) { if (h.battle) { h.battle.health = 0; h.strength = 99; hero(t, 0, { do: 'fight' }); } day(t); n++; }
  check('...no upkeep is paid at sea: the fare was the crew\'s wage', h.purse === purse);
  check('...she makes the port, sets the hero ashore, and is gone', h.port === 'lisbon' && !h.ship, `${n} of ${rounds} rounds`);
  check('...and from an Atlas port, passage home', hero(t, 0, { do: 'passage', to: 'vale' }) || /purse holds/.test(logSince(t, 0, 0)));
  const u = fresh(); const ut = u.seats[0].town; ut.buildings.push({ id: 'dock', uid: 'c1' }, { id: 'harbour', uid: 'c2' }); ut.coin = 900;
  hero(u, 0, { do: 'buy-ship' });
  check('a hero with a ship of their own sails her and buys no passage', !hero(u, 0, { do: 'passage', to: 'lisbon' }));
}

{ // the screen holds no rule (ADVENTURE.md: every move goes through Table.act), and reads THE map
  const src = readFileSync(join(ROOT, 'docs/js/battlescene.js'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '');
  const rules = ['Engine', 'Table.', 'Heroes.', 'canFlee', 'runningPace', '.battle(', 'conflict', 'Math.random', 'threshold'].filter((x) => src.includes(x));
  check('docs/js/battlescene.js decides nothing: no engine, no table, no rule numbers read', !rules.length, rules.join(', '));
  check('...every move it makes is a hero move through the page\'s act()', /ctx\.act\(\{ kind: 'hero'/.test(src) && (src.match(/ctx\.act\(/g) || []).length === 1);
  const map = ['docs/js/battlescene.js', 'docs/js/atlassheet.js'].filter((f) => /korvane/i.test(readFileSync(join(ROOT, f), 'utf8')));
  check('...and neither battle nor Atlas screen names Korvane Reach (maps.main is the map)', !map.length, map.join(', '));
}

console.log(failed ? `\n${failed} check(s) failed.` : '\nAll battle checks pass.');
process.exit(failed ? 1 : 0);
