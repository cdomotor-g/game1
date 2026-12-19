#!/usr/bin/env node
/**
 * Magic, played - checked against what docs/js/arcana.js says it plays (Law 13,
 * Mana, talismans, spells and potions). Every spell and every potion is cast or
 * drunk on a real table through Table.act, the way a page or a server sends it,
 * and the check reads what changed. A spell or potion the twin cannot play yet
 * is checked to REFUSE, spend nothing and write its gap down.
 *
 *   node tools/check-arcana.mjs
 */
import { readFileSync } from 'node:fs';
import { loadTwin } from './lib/twin.mjs';

const { T, D, E, H: Heroes, A: Arcana } = loadTwin();
let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

const seats = (a, b) => [{ peopleId: 'human', name: 'Ada', place: 'vale', character: a }, { peopleId: 'dwarf', name: 'Bo', place: 'harbour', character: b }];
const fresh = (a = 'sylvae-of-the-duskmere', b = 'corin-vale', seed = 21) => T.newTable({ seed, heroes: true, seats: seats(a, b) });
const act = (t, i, a) => T.act(t, i, a);
const hero = (t, i, a) => act(t, i, { kind: 'hero', ...a });
const day = (t) => { for (const [i, s] of t.seats.entries()) if (!s.done) act(t, i, { kind: 'pass' }); };
const said = (r, re) => r.lines.some((l) => re.test(l));
/* One kind of mana (19 Dec 2026): `el` is only what the check is about to spend it on, kept so each line reads as before. */
const give = (h, el, n) => { h.mana = (h.mana || 0) + n; };
const spell = (id) => D.raw.arcana.spells.find((s) => s.id === id);
const item = (id) => D.raw.items.items.find((x) => x.id === id);
const potions = D.raw.items.items.filter((x) => x.class === 'potion');
/* Most checks below count mana given by hand, so the dawn's own gain (P-84) is held off for them and checked on its own at the end. */
const DAWN = D.raw.arcana.mana.dawn.n;
D.raw.arcana.mana.dawn.n = 0;
/* ...and the affinity discounts (own element, home ground) too, so every price below is the card's; they are checked on their own after the dawn. */
const AFF = { ...D.raw.arcana.mana.affinity };
D.raw.arcana.mana.affinity.own = 0; D.raw.arcana.mana.affinity.home = 0;

{ // every play block is a verb the table plays, and the module is loaded wherever heroes are
  const t = fresh();
  check('the table knows the hero cast move', !said(hero(t, 0, { do: 'cast', spell: 'kindle' }), /Unknown|no play/));
  const verbs = new Set(Object.keys(D.raw.arcana.spells.reduce((m, s) => ({ ...m, [s.play.does]: 1 }), {})).concat(potions.map((p) => p.play.does)));
  check('every spell and potion carries a play block', D.raw.arcana.spells.every((s) => s.play && s.play.does) && potions.every((p) => p.play && p.play.does));
  check('...naming a verb', verbs.size > 0, [...verbs].join(', '));
}

{ // mana is one number, held up to the card's M and every talisman's
  const t = fresh('mother-keswick');
  const h = t.seats[0].hero;
  check('a hero starts with no mana, one kind (no shares by element)', h.mana === 0 && !h.manaBy);
  check("Mother Keswick's bone charm is room on her M track (Law 13.1.1.2)", !D.raw.characters.characters.find((c) => c.id === 'mother-keswick').manaCapacity && h.kit.some((k) => k.id === 'talisman-bone-charm'));
  give(h, 'fire', 5);
  day(t); day(t);
  check('...and what will not fit blows away at night, down to the charm', h.mana === item('talisman-bone-charm').manaCapacity, `M ${h.mana}`);
  const m = Heroes.strip(h).find((x) => x.key === 'M');
  check('...and the M track shows the number and the room, with no note beside it', m.box === item('talisman-bone-charm').manaCapacity && m.now === h.mana && !m.note, `${m.now}/${m.box} ${m.note}`);
}

{ // one spell a round, any mana casting any spell, paid off the track
  const t = fresh();
  const h = t.seats[0].hero;
  const r0 = hero(t, 0, { do: 'cast', spell: 'kindle' });
  check('with no mana nothing is cast', !r0.ok && said(r0, /holds 0/) && h.mana === 0, r0.lines.join(' | '));
  give(h, 'air', 4);
  const r1 = hero(t, 0, { do: 'cast', spell: 'kindle' });
  check('any mana casts any spell: Kindle (fire) is cast off mana given as "air"', r1.ok && h.mana === 4 - spell('kindle').cost, r1.lines.join(' | '));
  check('...and lights the hero until dawn', h.light && h.light.until === t.round);
  const r2 = hero(t, 0, { do: 'cast', spell: 'fair-wind' });
  check('a second spell in one round is refused (Law 13.3)', !r2.ok && said(r2, /one spell per character per round/) && h.mana === 4 - spell('kindle').cost);
  check('the cast is written where a screen can show it', (t.casts || []).some((c) => c.kind === 'spell' && c.id === 'kindle' && c.seat === 0));
  day(t);
  const air = h.mana;
  const r3 = hero(t, 0, { do: 'cast', spell: 'fair-wind' });
  check('next round Fair Wind is cast', r3.ok && h.mana === air - spell('fair-wind').cost, r3.lines.join(' | '));
  check('...and the pace is the card P and its +2', h.boost && h.boost.add === spell('fair-wind').play.add);
}

{ // Kindle on a furnace: one batch without fuel
  const t = fresh();
  const s = t.seats[0], h = s.hero;
  give(h, 'fire', 1);
  const r = hero(t, 0, { do: 'cast', spell: 'kindle', on: 'fuel' });
  check('Kindle on the town fire', r.ok && s.town.kindled === s.town.round, r.lines.join(' | '));
  const fuelled = D.recipes.find((x) => D.fuelOptions(x).length);
  const job = E.jobs(s.town).find((j) => j.recipe.id === fuelled.id);
  check(`...and ${fuelled.name} no longer asks for fuel`, job && !job.blockers.includes('no fuel'));
}

{ // combat spells are readied and paid when the battle comes; potions are drunk and wait for it
  const t = fresh();
  const s = t.seats[0], h = s.hero;
  give(h, 'fire', 3);
  const r = hero(t, 0, { do: 'cast', spell: 'ember-lash' });
  check('Ember Lash is readied, nothing spent yet', r.ok && h.ready && h.ready.spell === 'ember-lash' && h.mana === 3 && h.castRound !== t.round);
  hero(t, 0, { do: 'answer', how: 'fight' });
  hero(t, 0, { do: 'go', to: 'harbour' });
  h.mana = 3; h.ready = { spell: 'ember-lash', round: t.round };
  const before = (t.casts || []).length;
  Heroes.meet(t, 0, { card: D.raw.monsters.monsters[0], name: 'test wolf', strength: 1, armour: 0, pace: 0, health: 1, wounds: 0, lair: null }, () => {});
  check('...and paid when the battle comes', !h.ready && (t.casts || []).length === before + 1 && h.castRound === t.round);
}

{ // the battle boons, read straight off the module
  const t = fresh();
  const h = t.seats[0].hero, B = Arcana;
  const foe = (el, st) => ({ card: { element: el }, strength: st });
  h.boons = [{ ignore: spell('bulwark').play.n, from: 'Bulwark' }];
  let res = { wounded: 'you', damage: 5 }; B.battle(t, 0).after(res, foe('earth', 2));
  check('Bulwark: 2 of the hits ignored', res.damage === 3 && !h.boons.length);
  h.boons = [{ all: true, from: 'Stonehide' }];
  res = { wounded: 'you', damage: 5 }; B.battle(t, 0).after(res, foe('earth', 2));
  check('Stonehide: every hit ignored', res.damage === 0 && res.wounded === null);
  h.boons = [{ element: 'fire', from: 'Emberguard' }];
  res = { wounded: 'you', damage: 4 }; B.battle(t, 0).after(res, foe('water', 2));
  check('Emberguard: a water monster still hurts', res.damage === 4);
  h.boons = [{ element: 'fire', from: 'Emberguard' }];
  res = { wounded: 'you', damage: 4 }; B.battle(t, 0).after(res, foe('fire', 2));
  check('...a fire monster does not', res.damage === 0);
  h.boons = [{ halveFrom: 5, from: 'Dragonsbane' }];
  res = { wounded: 'you', damage: 5 }; B.battle(t, 0).after(res, foe('fire', 6));
  check('Dragonsbane: a great monster\'s hits halved, rounded up', res.damage === 3);
  h.boons = [{ dice: 2, from: 'Ember Lash' }];
  check('Ember Lash: two more dice', B.battle(t, 0).extraDice === 2);
}

{ // Mist Veil, cast after the roll
  const t = fresh(), h = t.seats[0].hero, B = Arcana;
  give(h, 'water', 4);
  const r = hero(t, 0, { do: 'cast', spell: 'mist-veil' });
  check('Mist Veil is readied', r.ok && h.ready && h.mana === 4);
  check('...a merchant on the road is left alone', B.veil(t, 0, 'merchant') === 'merchant' && h.mana === 4);
  check('...a monster becomes Nothing, and the veil is paid then', B.veil(t, 0, 'monster') === 'nothing' && h.mana === 0 && h.castRound === t.round);
}

{ // the spells that fall on a person, a town or a tool
  const t = fresh(), s = t.seats[0], h = s.hero;
  give(h, 'water', 2); h.health = h.box.health - 3;
  let r = hero(t, 0, { do: 'cast', spell: 'cleanse' });
  check('Cleanse mends 2 health', r.ok && h.health === h.box.health - 1, r.lines.join(' | '));
  day(t);
  give(h, 'earth', 2);
  const tool = s.town.tools[0]; tool.wear = 5;
  r = hero(t, 0, { do: 'cast', spell: 'mend-stone', on: 'tool' });
  check('Mend Stone restores 4 wear to a town tool', r.ok && tool.wear === 1, r.lines.join(' | '));
  day(t);
  give(h, 'earth', 2);
  const m0 = h.mana;
  r = hero(t, 0, { do: 'cast', spell: 'mend-stone', on: 'building' });
  check('...and refuses with nothing damaged, spending nothing', !r.ok && h.mana === m0);
  s.town.sites.push({ uid: 999, id: 'granary', points: 1, need: 6, rounds: 0, minRounds: 0, repair: true });
  r = hero(t, 0, { do: 'cast', spell: 'mend-stone', on: 'building' });
  check('...a damaged building mends 2', r.ok && s.town.sites.find((x) => x.uid === 999).points === 3);
  day(t);
  give(h, 'water', 2);
  s.town.modifiers.push({ dieStep: -1, roundsLeft: 2, from: D.raw.events.cards ? D.raw.events.cards.find((c) => /pox|plague|ague/i.test(c.name)).id : 'grey-pox' });
  r = hero(t, 0, { do: 'cast', spell: 'cleanse', on: 'illness' });
  check('Cleanse cures an illness marker in the town', r.ok && !s.town.modifiers.some((m) => m.dieStep < 0), r.lines.join(' | '));
  day(t);
  give(h, 'water', 2);
  r = hero(t, 0, { do: 'cast', spell: 'deep-draught' });
  check('Deep Draught: the town ignores Drought', r.ok && Arcana.watered(s.town));
  check('...and its barrels are written down as a gap', (t.gaps || []).some((g) => g.kind === 'spell-barrels') || JSON.stringify(t).includes('spell-barrels'));
}

{ // the spells that fall on another party: Stormcall, Root-Snare, Farspeak
  const t = fresh(), a = t.seats[0].hero, b = t.seats[1].hero;
  hero(t, 1, { do: 'go', to: 'vale', hexes: 1 });
  give(a, 'air', 5);
  let r = hero(t, 0, { do: 'cast', spell: 'stormcall', on: 1 });
  check('Stormcall on a party you can see on your road', r.ok && b.stalled, r.lines.join(' | '));
  day(t);
  r = hero(t, 1, { do: 'walk' });
  check('...it loses its next leg', !r.ok && said(r, /Stormcall/) && !b.stalled);
  day(t);
  const hexBefore = b.road ? b.road.hex : null;
  give(a, 'earth', 3);
  b.road.hex = b.road.order[b.road.order.length - 1];
  r = hero(t, 0, { do: 'cast', spell: 'root-snare', on: 1 });
  check('Root-Snare on a party beside your hex', r.ok && b.snared === t.round + 1, r.lines.join(' | '));
  day(t);
  r = hero(t, 1, { do: 'walk' });
  check('...it may not move next round', !r.ok && said(r, /Root-Snare/));
  const u = fresh();
  give(u.seats[0].hero, 'air', 2);
  const far = act(u, 0, { kind: 'offer', to: 1, give: { coin: 1 }, get: {} });
  check('an offer cannot reach another place', !far.ok);
  r = hero(u, 0, { do: 'cast', spell: 'farspeak', on: 1 });
  const near = act(u, 0, { kind: 'offer', to: 1, give: { coin: 1 }, get: {} });
  check('Farspeak: today it can', r.ok && near.ok);
}

{ // Farspeak home, anywhere in the world, and the mana grows with the distance (P-114)
  const fs = spell('farspeak'), far = fs.play.distance;
  const t = fresh(), h = t.seats[0].hero;
  give(h, 'air', 20);
  check('Farspeak names a distance rule and reaches home', far && far.measure === 'atlas-hexes' && far.hexes > 0 && far.mana > 0 && fs.play.home === true);
  let r = hero(t, 0, { do: 'cast', spell: 'farspeak', on: 0 });
  check('...a hero at home cannot speak home', !r.ok && said(r, /at home already/) && h.mana === 20, r.lines.join(' | '));
  check('...the Vale and the Harbour share an Atlas hex, so speaking there costs the card', Arcana.costTo(t, 0, fs, 1).cost === fs.cost && Arcana.costTo(t, 0, fs, 1).hexes === 0);
  h.at = 'cape-town';
  const p = Arcana.costTo(t, 0, fs, 0), want = fs.cost + Math.ceil(p.hexes / far.hexes) * far.mana;
  check('...from Cape Town the voice crosses Atlas hexes, and costs more', p.hexes > 0 && p.cost === want && p.cost > fs.cost, `${p.hexes} hexes, ${p.cost} mana`);
  const poor = fresh(), ph = poor.seats[0].hero;
  give(ph, 'air', fs.cost); ph.at = 'cape-town';
  r = hero(poor, 0, { do: 'cast', spell: 'farspeak', on: 0 });
  check('...short of the far price, nothing is cast or spent', !r.ok && said(r, /Atlas hexes away/) && ph.mana === fs.cost, r.lines.join(' | '));
  r = hero(t, 0, { do: 'cast', spell: 'farspeak', on: 0 });
  check('...cast home from Cape Town: the far price is paid', r.ok && h.mana === 20 - p.cost && said(r, /reaches home/), r.lines.join(' | '));
  check('...and the town is the hero\'s to play by hand today', Arcana.speakingHome(t, 0) && !Arcana.speakingHome(t, 1) && !Arcana.speaking(t, 0, 0));
  day(t);
  check('...for that day only', !Arcana.speakingHome(t, 0));
  let most = 0;
  const G = JSON.parse(readFileSync(new URL('../data/maps/earth-atlas.json', import.meta.url))).grid;
  for (let c = 0; c < G.cols; c++) for (let rr = 0; rr < G.rows; rr++) most = Math.max(most, Arcana.atlasHexes({ col: 0, row: 7 }, { col: c, row: rr }));
  check('...and the far side of the world is never past what a full crystal can pay', fs.cost + Math.ceil(most / far.hexes) * far.mana <= Math.max(...D.raw.items.items.filter((x) => x.manaCapacity).map((x) => x.manaCapacity)), `${most} hexes at most from a middle row`);
}

{ // Wayfire on forest ahead
  const t = fresh();
  const h = t.seats[0].hero;
  hero(t, 0, { do: 'go', to: 'harbour', hexes: 2 });
  day(t);
  give(h, 'fire', 3);
  const r = hero(t, 0, { do: 'cast', spell: 'wayfire' });
  const route = D.raw.places.routes.find((x) => x.id === h.road.route);
  const next = route.ground[h.road.order[h.road.next]];
  check(`Wayfire on the road (next hex ${next})`, next === 'F' ? r.ok && (t.scorched || []).length === 1 : !r.ok, r.lines.join(' | '));
}

{ // Seam-Sense reads what the table holds; Loft and Aeronaut's Nerve refuse and write the gap
  const t = fresh(), h = t.seats[0].hero;
  give(h, 'earth', 3);
  let r = hero(t, 0, { do: 'cast', spell: 'seam-sense' });
  check('Seam-Sense looks under the town', r.ok && h.mana === 3 - spell('seam-sense').cost, r.lines.join(' | '));
  day(t);
  give(h, 'air', 4);
  const m0 = h.mana;
  r = hero(t, 0, { do: 'cast', spell: 'loft' });
  check('Loft refuses with no vehicle to lift, and spends nothing', !r.ok && h.mana === m0);
  check('...and the gap is written down', JSON.stringify(t).includes('spell-loft'));
}

{ // brewing, holding and drinking
  const t = fresh(), s = t.seats[0], town = s.town, h = s.hero;
  const r0 = act(t, 0, { kind: 'brew', id: 'potion-healing' });
  check('a potion is not brewed without an alchemist', !r0.ok, r0.lines.join(' | '));
  town.buildings.push({ uid: 900, id: 'alchemist' });
  town.specialists.push('alchemist');
  town.tools.push({ uid: 901, id: 'alembic', size: 'small', wear: 0, max: E.toolMax({ id: 'alembic', size: 'small' }) });
  for (const c of [{ commodity: 'water', qty: 1 }, ...item('potion-healing').inputs]) town.stock[c.commodity] = (town.stock[c.commodity] || 0) + c.qty;
  const spent = town.effortSpent;
  const r1 = act(t, 0, { kind: 'brew', id: 'potion-healing' });
  check('Brew Potion: water and the listed ingredients, the potion\'s hours', r1.ok && town.items.includes('potion-healing') && town.effortSpent - spent === item('potion-healing').effortHours, r1.lines.join(' | '));
  check('...brewed by a specialist, noted', (town.brewed || []).includes('potion-healing'));
  check('...the job list says how to brew one', E.jobs(town).find((j) => j.recipe.id === 'brew-potion').blockers.some((b) => /brew <id>/.test(b)));
  const r2 = hero(t, 0, { do: 'take', id: 'potion-healing' });
  check('the hero takes it into a kit slot at home', r2.ok && h.kit.some((k) => k.id === 'potion-healing' && k.brewed) && !town.items.includes('potion-healing'));
  h.health = 1;
  const r3 = hero(t, 0, { do: 'quaff', id: 'potion-healing' });
  check('Healing Draught mends 3', r3.ok && h.health === 4 && !h.kit.some((k) => k.id === 'potion-healing'), r3.lines.join(' | '));
  check('...and is written where a screen can show it', t.casts.some((c) => c.kind === 'potion' && c.id === 'potion-healing'));
}

{ // a worker's potion, drunk by the town, at the next labour roll - a round longer when a specialist brewed it
  const t = fresh(), s = t.seats[0], town = s.town;
  town.items = ['potion-crew']; town.brewed = ['potion-crew'];
  const r = act(t, 0, { kind: 'potion', id: 'potion-crew' });
  const m = town.modifiers.find((x) => x.from === 'potion-crew');
  check("Brewmaster's Round: +1 for every worker at the next roll", r.ok && m && m.flat === 1, r.lines.join(' | '));
  check('...for two rounds, brewed by a specialist', m && m.roundsLeft === 1 + D.raw.arcana.brewing.specialistRounds);
  town.items = ['potion-vigour'];
  act(t, 0, { kind: 'potion', id: 'potion-vigour' });
  day(t);
  check('Draught of Vigour: one worker\'s die stepped up two sizes', town.dice[0].die === E.stepDie(D.byId.people.get(town.peopleId).effortDie, 2) && town.dice.slice(1).every((d) => d.die === D.byId.people.get(town.peopleId).effortDie));
  town.items = ['potion-toil'];
  check('Tireless Toil: one worker rolls twice', act(t, 0, { kind: 'potion', id: 'potion-toil' }).ok && town.modifiers.some((x) => x.oneReroll));
}

{ // the potions a character drinks
  const t = fresh(), s = t.seats[0], town = s.town, h = s.hero;
  const drink = (id, on) => { town.items = [id]; return hero(t, 0, { do: 'quaff', id, on }); };
  let r = drink('potion-swiftness');
  check('Swiftfoot doubles the pace', r.ok && Arcana.paceOf(t, h) === h.box.pace * 2);
  day(t);
  r = drink('potion-nightsight');
  check("Owl's Eye: lit for the round", r.ok && Arcana.lit(t, h));
  r = drink('potion-fortitude');
  check('Stonehide waits for the next battle', r.ok && h.boons.some((b) => b.all));
  r = drink('potion-ley-tincture');
  const top = Arcana.room(t, h);
  check('Ley Tincture: 3 more mana held this round', r.ok && top === h.box.mana + 3);
  give(h, 'fire', top);
  const hp = h.health;
  day(t);
  check('...and at night what it held blows away, and bites', h.mana === h.box.mana && h.health === hp - 1, `M ${h.mana} H ${h.health}`);
  r = drink('potion-long-ration');
  hero(t, 0, { do: 'go', to: 'harbour' });
  const hunger = h.hunger;
  day(t);
  check('Long Ration: no hungrier on the road', h.hunger === hunger, `${hunger} -> ${h.hunger}`);
}

{ // the potions a town drinks
  const t = fresh(), s = t.seats[0], town = s.town;
  town.unrest = 3;
  town.items = ['potion-forbearance'];
  let r = act(t, 0, { kind: 'potion', id: 'potion-forbearance' });
  check("Innkeeper's Forbearance: 1 unrest away from an inn", r.ok && town.unrest === 2);
  town.items = ['potion-physic'];
  r = act(t, 0, { kind: 'potion', id: 'potion-physic' });
  check('Physic Tonic refuses when nobody is sick, and is kept', !r.ok && town.items.includes('potion-physic'));
  town.buildings.push({ uid: 950, id: 'market' });
  const c = D.commodities.find((x) => (town.stock[x.id] || 0) > 0 && E.isSeated(town, x.id));
  if (c) {
    const plain = E.quote(town, c.id, 1, 'sell');
    town.items = ['potion-fortune'];
    r = act(t, 0, { kind: 'potion', id: 'potion-fortune', on: c.category });
    const coin = town.coin;
    act(t, 0, { kind: 'sell', id: c.id, qty: 1 });
    check(`Merchant's Fortune: a sale of ${c.name} at a better band`, r.ok && town.coin - coin > plain && !town.fortune, `${plain} -> ${town.coin - coin}`);
  } else check("Merchant's Fortune", false, 'no seated good in stock to sell');
  town.items = ['potion-aeronaut'];
  r = act(t, 0, { kind: 'potion', id: 'potion-aeronaut' });
  check("Aeronaut's Nerve refuses with no airship, and is kept", !r.ok && town.items.includes('potion-aeronaut'));
}

{ // every spell and every potion has been tried above
  const tried = ['kindle', 'ember-lash', 'mend-stone', 'bulwark', 'cleanse', 'mist-veil', 'fair-wind', 'stormcall', 'wayfire', 'seam-sense', 'root-snare', 'deep-draught', 'farspeak', 'loft'];
  check('every spell is checked', D.raw.arcana.spells.every((s) => tried.includes(s.id) || s.id === 'bulwark'), D.raw.arcana.spells.map((s) => s.id).filter((x) => !tried.includes(x)).join(', '));
}

{ // P-84: mana every hero can plan for
  D.raw.arcana.mana.dawn.n = DAWN;
  check('every character is born to an element', D.raw.characters.characters.every((c) => D.raw.arcana.elements.some((e) => e.id === c.manaElement)));
  const t = fresh('corin-vale', 'mother-keswick'), a = t.seats[0].hero, b = t.seats[1].hero;
  const elA = D.raw.characters.characters.find((c) => c.id === 'corin-vale').manaElement;
  check(`at dawn of round 1 every hero gains ${DAWN} mana (Law 13.1.1.1)`, a.mana === DAWN && b.mana === DAWN && !a.manaBy && !!elA, `${Arcana.manaText(a)} / ${Arcana.manaText(b)}`);
  check('every hero is dealt a bone charm to keep the dawn\'s mana in (Law 3, Law 13.1.1.2, P-86 adopted)', a.kit.some((k) => k.id === D.rules.heroes.startTalisman) && Arcana.room(t, a) === item(D.rules.heroes.startTalisman).manaCapacity);
  a.kit = a.kit.filter((k) => k.id !== D.rules.heroes.startTalisman);   // put down, to see a hero with none
  check('...with no talisman it is still the hero\'s for the round', a.mana === DAWN && Arcana.room(t, a) === 0);
  day(t);
  check('...and blows away that night, and the next dawn brings more', a.mana === DAWN, `M ${a.mana}`);
  day(t);
  check("Mother Keswick's bone charm keeps it, dawn on dawn", b.mana === Math.min(item('talisman-bone-charm').manaCapacity, 2 * DAWN) + DAWN, `M ${b.mana}`);
  const fallen = fresh(); fallen.seats[0].hero.fallen = true; const m0 = fallen.seats[0].hero.mana; Arcana.dawn(fallen);
  check('a fallen hero gains nothing at dawn', fallen.seats[0].hero.mana === m0);

  const t2 = fresh();
  check('every market seats arcane herbs from the start, with stock (rules.json market.alwaysSeated)', Object.values(t2.markets).every((m) => D.rules.market.alwaysSeated.every((id) => E.isSeated(m, id))) && Object.values(t2.markets).some((m) => m.stock['arcane-herb'] > 0));

  const s = t2.seats[0], town = s.town, h = s.hero;
  const well = item('potion-wellspring');
  town.buildings.push({ uid: 960, id: 'alchemist' });
  town.tools.push({ uid: 961, id: 'alembic', size: 'small', wear: 0, max: 10 });
  town.stock['arcane-herb'] = 2; town.stock.water = 1;
  const r = act(t2, 0, { kind: 'brew', id: well.id });
  check('Brew Potion needs no specialist for a potion that names none (P-85)', r.ok && town.items.includes(well.id), r.lines.join(' | '));
  const before = h.mana;
  const q = hero(t2, 0, { do: 'quaff', id: well.id });
  check(`a Wellspring Draught gives ${well.play.n} mana`, q.ok && h.mana === before + well.play.n, q.lines.join(' | '));
  town.stock['arcane-herb'] = 2; town.stock.water = 1;
  const r2 = act(t2, 0, { kind: 'brew', id: 'potion-ley-tincture' });
  check('...but a potion that names a specialist still needs one', !r2.ok && said(r2, /needs a/));
}

{ // one kind of mana: the element is a trait, and the hero's own element and its home ground make a spell cheaper (arcana.json mana.affinity)
  Object.assign(D.raw.arcana.mana.affinity, AFF);
  const aff = D.raw.arcana.mana.affinity;
  const el = (id) => D.raw.arcana.elements.find((e) => e.id === id);
  check('every element names its home ground, in real terrains', D.raw.arcana.elements.every((e) => (e.home || []).length && e.home.every((x) => D.raw.terrain.terrains.some((y) => y.id === x))));
  check('the affinity names a discount for the own element, for home ground, and a floor', aff.own > 0 && aff.home > 0 && aff.floor >= 1);
  const t = fresh('corin-vale'), h = t.seats[0].hero;   // Corin is born to air, and stands in a settlement (no terrain under them)
  const fw = spell('fair-wind'), kd = spell('kindle'), sc = spell('stormcall');
  check('a spell of the hero\'s own element costs less', Arcana.costTo(t, 0, fw, null).cost === Math.max(aff.floor, fw.cost - aff.own) && Arcana.costTo(t, 0, fw, null).own);
  check('...a spell of another element costs its card', Arcana.costTo(t, 0, sc.element === 'air' ? spell('ember-lash') : sc, null).cost === (sc.element === 'air' ? spell('ember-lash').cost : sc.cost));
  check('...and never less than the floor', Arcana.costTo(t, 0, { ...kd, element: 'air' }, null).cost === Math.max(aff.floor, Math.min(kd.cost, aff.floor)));
  give(h, 'air', 10);
  const m0 = h.mana;
  const r = hero(t, 0, { do: 'cast', spell: 'fair-wind' });
  check('...and the cast pays the lower price, and says why', r.ok && h.mana === m0 - (fw.cost - aff.own) && said(r, /own element/), r.lines.join(' | '));
  // on home ground: the twin reads the terrain under the hero off Heroes.groundHere; stand Corin on a mountain (home to fire and to air)
  const real = Heroes.groundHere;
  Heroes.groundHere = () => ({ settlement: false, terrain: 'mountain' });
  const el2 = spell('ember-lash'), cl = spell('cleanse');
  check('on a mountain a fire spell costs 1 less, its home ground', Arcana.costTo(t, 0, el2, null).cost === el2.cost - aff.home && Arcana.costTo(t, 0, el2, null).home && !Arcana.costTo(t, 0, el2, null).own);
  check('...an air spell, Corin\'s own on its own ground, costs both less', Arcana.costTo(t, 0, sc, null).cost === sc.cost - aff.own - aff.home);
  check('...never below the floor', Arcana.costTo(t, 0, fw, null).cost === aff.floor);
  check('...and a water spell there costs its card', Arcana.costTo(t, 0, cl, null).cost === cl.cost);
  const fs = spell('farspeak'); h.at = 'cape-town';
  const pr = Arcana.costTo(t, 0, fs, 0);
  check('...Farspeak\'s price for distance is added first, and the discount comes off the whole', pr.cost === Math.max(aff.floor, fs.cost + pr.extra - aff.own - aff.home) && pr.extra > 0, `${pr.cost} (card ${fs.cost} + ${pr.extra} far)`);
  h.at = t.seats[0].place;
  Heroes.groundHere = real;
  // a game saved when mana had four kinds is summed into one
  const old = fresh().seats[0].hero; old.manaBy = { fire: 2, air: 3 }; old.mana = 5;
  check('an old game\'s mana by element is summed into one number', Arcana.pool(old) === 5 && !old.manaBy && old.mana === 5);
}

{ // a game with magic replays exactly (the server sends only the moves)
  const setup = { seed: 33, heroes: true, seats: seats('sylvae-of-the-duskmere', 'corin-vale') };
  const play = (moves) => { const t = T.newTable(setup); for (const [i, a] of moves) act(t, i, a); return t; };
  const moves = [[0, { kind: 'hero', do: 'cast', spell: 'mist-veil' }], [0, { kind: 'hero', do: 'go', to: 'harbour' }], [0, { kind: 'pass' }], [1, { kind: 'pass' }]];
  const a = play(moves), b = play(moves);
  check('a game with a cast in it replays the same', JSON.stringify(a.seats.map((s) => s.town.log)) === JSON.stringify(b.seats.map((s) => s.town.log)));
}

console.log(failed ? `\n${failed} arcana check${failed === 1 ? '' : 's'} failed.` : '\nAll arcana checks pass.');
process.exit(failed ? 1 : 0);
