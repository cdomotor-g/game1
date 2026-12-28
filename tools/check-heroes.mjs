#!/usr/bin/env node
/**
 * The heroes, checked against what docs/js/hero.js says it plays and the
 * rules it cites (ADVENTURE.md step 1, GOOD-TO-GREAT 3.1): dealt from the
 * card, walking a leg on the card's pace, eating at home and going without on
 * the road, a purse that weighs, a career that counts deeds - and a table set
 * without heroes playing exactly as it did. Nothing here is a game.
 *
 *   node tools/check-heroes.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/decks.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/hero.js', 'docs/js/battle.js', 'docs/js/arcana.js', 'docs/js/atlas.js', 'docs/js/voyage.js', 'docs/js/unknownground.js', 'docs/js/bots.js', 'docs/js/worldgame.js', 'docs/js/journey.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { Engine: E, GameData: D, Table: T, Heroes: H, WorldGame: G, UnknownGround: U, Journey: JY } = shim;
const R = D.rules;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const seats = (a, b) => [{ peopleId: 'human', name: 'Ada', place: 'vale', ...(a ? { character: a } : {}) }, { peopleId: 'dwarf', name: 'Bo', place: 'harbour', ...(b ? { character: b } : {}) }];
const fresh = (a = 'corin-vale', b = 'berga-understone', seed = 21) => T.newTable({ seed, heroes: true, seats: seats(a, b) });
const act = (t, i, a) => T.act(t, i, a).ok;
const hero = (t, i, a) => act(t, i, { kind: 'hero', ...a });
const day = (t) => { for (const [i, s] of t.seats.entries()) if (!s.done) act(t, i, { kind: 'pass' }); };
const ch = (id) => D.raw.characters.characters.find((c) => c.id === id);

{ // a table without heroes is the table it always was
  const a = T.newTable({ seed: 21, seats: seats() }), b = T.newTable({ seed: 21, seats: seats() });
  check('a table set without heroes has none', !a.heroes && a.seats.every((s) => !s.hero));
  check('...and its towns start with the purse a town starts with', a.seats.every((s) => s.town.coin === R.currency.startingAmount));
  check('...and a hero move is refused', !act(a, 0, { kind: 'hero', do: 'shop' }));
  day(a); day(b);
  check('...and two of them play alike', JSON.stringify(a.seats.map((s) => s.town.stock)) === JSON.stringify(b.seats.map((s) => s.town.stock)));
}
{ // Law 3.2.3.1 - 3.2.5.1: the card is the hero
  const t = fresh();
  const h = t.seats[0].hero, c = ch('corin-vale');
  check('a picked character is the hero', h.id === 'corin-vale' && t.seats[1].hero.id === 'berga-understone');
  check('every marker is set from the strip', h.health === c.health && h.strength === c.strength && h.charisma === c.start.charisma && h.wisdom === c.start.wisdom && h.pace === c.start.pace && h.level === 0 && h.hunger === 0 && h.thirst === 0);
  const charm = R.heroes.startTalisman, cloak = h.kit.find((k) => k.id === 'travelling-cloak');
  check('what came with the card is in a kit slot, with the bone charm every hero is dealt (Law 3, P-86 adopted)', h.kit.length === 2 && cloak && cloak.wear === H.itemOf('travelling-cloak').wear && h.kit.some((k) => k.id === charm));
  check('the card\'s coin box is the town\'s purse (Law 3.2.4.1)', t.seats[0].town.coin === c.startingGold);
  check('burden counts the kit (Law 14.2.1.2)', Math.abs(H.burdenLeft(h) - (c.start.burden - H.itemOf('travelling-cloak').massKg - H.itemOf(charm).massKg)) < 1e-9);
  const d1 = T.newTable({ seed: 5, heroes: true, seats: seats() }), d2 = T.newTable({ seed: 5, heroes: true, seats: seats() });
  check('dealt heroes are the seed\'s, and two seats never share one', d1.seats[0].hero.id === d2.seats[0].hero.id && d1.seats[0].hero.id !== d1.seats[1].hero.id);
  /* a card added to the end of the deck changes no game already kept (characters.json $heroDeckNote) */
  const CH = D.raw.characters, all = CH.characters.map((c) => c.id), late = all.slice(CH.heroDeckBefore);
  const dealt = (o) => [...Array(400).keys()].map((k) => G.replay({ seed: k + 1, name: 'You', people: 'human', place: 'vale', bots: [], heroes: true, moves: [], ...o }).seats[0].hero.id);
  const before = dealt({}), whole = CH.characters; CH.characters = whole.slice(0, CH.heroDeckBefore);
  const then = dealt({}); CH.characters = whole;
  check('a game kept from before a hero was added deals the hero it always dealt, and one set now may deal the new one', late.length > 0 && before.join() === then.join() && dealt({ heroDeck: all.length }).some((id) => late.includes(id)));
  check('a hero whose portrait is not drawn yet is known by it, and can still be picked', late.every((id) => { const x = fresh(id).seats[0].hero; return x.id === id && H.drawn(x) === !!D.raw.art.renders[x.plate]; }) && H.drawn(t.seats[0].hero));
  const rec = T.newTable({ seed: 5, heroes: true, seats: [{ ...seats('corin-vale')[0], record: { level: 5, deeds: 2, rises: ['health'] } }, seats()[1]] });
  check('a record sheet sets the level and adds its rises (Law 3.2.5A.1)', rec.seats[0].hero.level === 5 && rec.seats[0].hero.box.health === c.health + 1 && rec.seats[0].hero.health === c.health + 1);
}
{ // Law 3.2 Choose your starting kit (rules.json heroes.startingKit)
  const K = R.heroes.startingKit, offer = H.kitOffer();
  check('the kit offers a card from every deck it names, and only cards', K.decks.every((d) => offer[d] && offer[d].length && offer[d].every((r) => r.cardCode)));
  const pick = { items: 'lantern', weapons: 'dagger', armour: 'shield', tools: 'hammer' };
  const t = T.newTable({ seed: 21, heroes: true, seats: [{ ...seats('corin-vale')[0], kit: pick }, { ...seats('berga-understone')[1], kit: { weapons: 'dagger', tools: 'saw' } }] });
  const h = t.seats[0].hero, town = t.seats[0].town;
  const has = (id) => h.kit.some((k) => k.id === id) || (town.kept || []).some((k) => k.id === id);
  check('every card chosen is the hero\'s, in a kit slot or kept at home', has('lantern') && has('dagger') && has('shield'));
  check('...never more than the kit slots hold', h.kit.length <= H.kitSlots());
  check('...and what did not fit is kept at home', h.kit.length + (town.kept || []).length === 5);
  check('the tool chosen is the town\'s, at the kit\'s size', town.tools.some((x) => x.id === 'hammer' && x.size === K.toolSize && x.max > 0));
  check('a card one seat took is gone for the next (turn order)', !t.seats[1].hero.kit.some((k) => k.id === 'dagger') && !(t.seats[1].town.kept || []).some((k) => k.id === 'dagger') && t.seats[1].town.tools.some((x) => x.id === 'saw'));
  const left = (town.kept || [])[0];
  if (left) {
    const put = h.kit.find((k) => k.id !== left.id).id;
    check('at home a hero puts a card down and it is kept', hero(t, 0, { do: 'drop', id: put }) && town.kept.some((k) => k.id === put));
    check('...and takes up what was kept', hero(t, 0, { do: 'take-up', id: left.id }) && h.kit.some((k) => k.id === left.id));
  }
  const auto = T.newTable({ seed: 21, heroes: true, seats: [{ ...seats('corin-vale')[0], kit: { weapons: 'sword' } }, { ...seats('berga-understone')[1], autoKit: true }] });
  const bot = auto.seats[1], botHas = (id) => bot.hero.kit.some((k) => k.id === id) || (bot.town.kept || []).some((k) => k.id === id);
  check('a computer player takes the first card it prefers that nobody took', botHas(K.botPrefers.items[0]) && !botHas('sword') && botHas(K.botPrefers.weapons.find((x) => x !== 'sword')));
  const worth = (x) => x.reduce((n, [d, id]) => n + H.kitWorth(d, id), 0);
  const botPicks = Object.entries(H.botKit(new Set()));
  check('a computer player\'s kit comes in under the cap', worth(botPicks) <= K.valueCap && botPicks.length === K.decks.length, `${worth(botPicks)} of ${K.valueCap}`);
  const rich = T.newTable({ seed: 21, heroes: true, seats: [{ ...seats('corin-vale')[0], kit: { armour: 'plate-harness' } }, seats('berga-understone')[1]] });
  check('a card worth more than the cap is not taken (Law 3.2.3A)', !rich.seats[0].hero.kit.some((k) => k.id === 'plate-harness') && !(rich.seats[0].town.kept || []).some((k) => k.id === 'plate-harness'));
  const two = T.newTable({ seed: 21, heroes: true, seats: [{ ...seats('corin-vale')[0], kit: { items: 'binoculars', weapons: 'sword' } }, seats('berga-understone')[1]] });
  const twoHas = (id) => two.seats[0].hero.kit.some((k) => k.id === id) || (two.seats[0].town.kept || []).some((k) => k.id === id);
  check('...and a pick that would go past it is the one left, in deck order', twoHas('binoculars') && !twoHas('sword'));
  check('"choose for me" fills in round a person\'s own pick, under the cap', (() => { const k = H.botKit(new Set(['weapons:sword']), { weapons: 'sword' }); return !k.weapons && worth([...Object.entries(k), ['weapons', 'sword']]) <= K.valueCap; })());
  const plain = fresh();
  check('a table with no kit chosen deals as it always did', plain.seats.every((x) => !x.town.kept) && plain.seats[0].town.tools.length === 2);
}
{ // Law 8.4.1, 8.4.3: a day leg on the card's pace
  const t = fresh();
  const h = t.seats[0].hero, route = D.raw.places.routes[0], foot = D.raw.travel.modes.list.find((m) => m.id === 'on-foot');
  check('a hero sets out with coin from the town, and it weighs', hero(t, 0, { do: 'go', to: 'harbour', coin: 40 }) && h.purse === 40 && t.seats[0].town.coin === ch('corin-vale').startingGold - 40);
  let left = h.box.pace, n = 0;
  for (const code of route.ground) { const c = foot.hexCost[code]; if (c > left) break; left -= c; n += 1; if (!left) break; }
  check('the first leg enters as many hexes as the pace pays for', h.road.next === n, `${h.road.next} vs ${n}`);
  check('one leg a round', !hero(t, 0, { do: 'walk' }));
  check('a purse too heavy for the burden is refused', !hero(T.newTable({ seed: 2, heroes: true, seats: seats('mother-keswick') }), 0, { do: 'carry', coin: 1000 }));
  day(t);
  check('a hero away does not eat at home (upkeep.food.atHome)', !t.seats[0].town.heroAtHome);
  check('a hero on the road with no provision goes hungry (Law 8.6.1.1)', h.hunger === R.upkeep.hunger.risePerRound);
  check('...and thirsty away from water (Law 8.6.1.2)', h.thirst === R.upkeep.thirst.risePerRound);
  let guard = 0;
  while (h.road && guard++ < 10) { hero(t, 0, { do: 'walk' }); if (h.road) day(t); }
  check('the hero reaches the far place', h.at === 'harbour' && !h.road);
  day(t);
  check('a settlement is water: thirst back to 0', h.thirst === 0);
  guard = 0;
  hero(t, 0, { do: 'go', to: 'vale' });
  while (h.road && guard++ < 10) { day(t); hero(t, 0, { do: 'walk' }); }
  const coin = t.seats[0].town.coin;
  check('home again, the purse goes back into the town', h.at === 'vale' && h.purse === 0 && coin >= ch('corin-vale').startingGold - 40 + 40 - 0);
  day(t);
  check('a hero at home eats with the town and hunger is 0 (upkeep.hunger.atHome)', h.hunger === 0 && t.seats[0].town.heroAtHome);
}
{ // a meal off a provision card, and a fill
  const t = fresh();
  const h = t.seats[0].hero;
  h.kit.push({ id: 'rations-3-day', wear: 3, uses: 3 });
  hero(t, 0, { do: 'go', to: 'harbour' });
  day(t);
  check('a meal off the card holds hunger where it is', h.hunger === 0 && h.kit.find((k) => k.id === 'rations-3-day').uses === 2);
  check('a provision is not filled on the road', !hero(t, 0, { do: 'fill' }));
}
{ // Law 14.3.1: at 0 health a hero falls and loses what they carry
  const t = fresh();
  const h = t.seats[0].hero;
  hero(t, 0, { do: 'go', to: 'harbour', coin: 10 });
  h.health = 1; h.hunger = R.upkeep.hunger.limit;
  day(t);
  check('a hero bled to nothing falls and is carried to a settlement', h.fallen && !h.road && ['vale', 'harbour'].includes(h.at));
  check('...losing the purse and the kit', h.purse === 0 && h.kit.length === 0);
  check('...and does nothing until healed', !hero(t, 0, { do: 'walk' }));
}
{ // Law 16.4: fame is deeds, deeds are levels, a milestone is a rise
  const t = fresh();
  const h = t.seats[0].hero;
  t.seats[0].town.fameDeeds = 15; // levels 1..5 cost 1+2+3+4+5 = 15
  day(t);
  check('the town\'s fame becomes the hero\'s deeds and levels', h.level === 5 && h.deeds === 0, `level ${h.level}, ${h.deeds} deeds`);
  check('level 5 is a milestone, and a rise is owed', h.owed.length === 1);
  check('a rise past the ceiling is refused', !(() => { h.box.health = D.raw.components.board.track.to; return hero(t, 0, { do: 'rise', stat: 'health' }); })());
  check('a rise is taken onto its box', hero(t, 0, { do: 'rise', stat: 'charisma' }) && h.box.charisma === ch('corin-vale').start.charisma + 1 && !h.owed.length);
  check('the record sheet carries level, deeds and rises', JSON.stringify(H.record(h)) === JSON.stringify({ id: 'corin-vale', level: 5, deeds: 0, rises: ['charisma'] }));
}
{ // Law 9.6: a merchant deals the items deck, base value and a tenth
  const t = fresh();
  hero(t, 0, { do: 'shop' });
  const cards = t.shops.vale.cards, items = ['talisman', 'weapon', 'armour'];
  check('a town\'s merchant deals its rank\'s count', cards.length === R.market.merchantStock[D.raw.places.places[0].rank]);
  check('...from the items and potions decks only', cards.every((id) => !items.includes(H.itemOf(id).class)));
  const cheap = cards.map(H.itemOf).filter((it) => H.priceOfItem(it) <= t.seats[0].town.coin && it.massKg <= H.burdenLeft(t.seats[0].hero))[0];
  if (cheap) check('a card bought goes in a kit slot at its price', hero(t, 0, { do: 'buy-item', id: cheap.id }) && t.seats[0].hero.kit.some((k) => k.id === cheap.id) && t.seats[0].town.coin === ch('corin-vale').startingGold - H.priceOfItem(cheap));
}
{ // Law 11: a roll where a hero's leg ends on the road, on the hero's own dice (ADVENTURE.md step 3)
  const route = D.raw.places.routes[0];
  const a = fresh(), b = fresh();
  b.heroRolls = 1000;
  hero(a, 0, { do: 'go', to: 'harbour' }); hero(b, 0, { do: 'go', to: 'harbour' });
  check('a leg that ends on the road rolls the discovery die (Law 11.1.1)', a.heroRolls === 1 && a.seats[0].town.log.some((l) => /leg ends on hex \d+, .* \(rolled \d+/.test(l.text)));
  check('...on the hero\'s own dice: the table\'s dice are where they would be without it', a.rng() === b.rng());
  check('...read by the hex\'s terrain letter (Law 11.1.2)', H.tableFor(a, route, 3).code === route.ground[3]);
  a.roads = a.roads || {};
  const laid = shim.TableEvents.roadsOf(a, route.id); laid[3] = 0;
  check('...or by the road table where a road is laid', H.tableFor(a, route, 3).id === 'road');
  const c = fresh();
  hero(c, 0, { do: 'go', to: 'harbour', hexes: 1 });
  check('a walker may choose to stop short (Law 8.4.3)', c.seats[0].hero.road.next === 1);
  const d = fresh();
  hero(d, 0, { do: 'go', to: 'harbour', hexes: 1 });
  let g = 0; while (d.seats[0].hero.road && g++ < 12) { day(d); hero(d, 0, { do: 'walk' }); }
  check('a leg that ends in a settlement rolls nothing, and says so (R-124)', d.gaps.some((x) => x.kind === 'hero-discovery-settlement'));
}
{ // Law 11.2.2: a travelling merchant on the road, today, here
  const t = fresh(), h = t.seats[0].hero;
  hero(t, 0, { do: 'go', to: 'harbour', coin: 40 });
  const route = D.raw.places.routes[0];
  H.outcome(t, 0, 'merchant', { route, hex: h.road.hex, gap: () => {}, cave: false });
  const cards = t.roadside[0].cards;
  check('a travelling merchant deals the roadside stock', cards.length === R.market.merchantStock.roadside);
  const cheap = cards.map(H.itemOf).find((it) => H.priceOfItem(it) <= h.purse && it.massKg <= H.burdenLeft(h));
  if (cheap) check('...and a card is bought out of the purse, there and then', hero(t, 0, { do: 'buy-item', id: cheap.id }) && h.purse === 40 - H.priceOfItem(cheap));
  day(t);
  check('...and he is gone by the next round', !hero(t, 0, { do: 'shop' }));
}
{ // Law 11.2.5, 11.3.2, 12: a monster met, fought or run from, and its lair
  const route = D.raw.places.routes[0];
  const t = fresh(), h = t.seats[0].hero;
  hero(t, 0, { do: 'answer', how: 'fight' });
  hero(t, 0, { do: 'go', to: 'harbour' });
  const hex = h.road.hex, before = (t.lairs || []).length;
  h.health = 99; // the check is of the lair, not of the hero's luck
  H.outcome(t, 0, 'monster', { route, hex, gap: () => {}, cave: false });
  const lair = (t.lairs || []).find((l) => l.route === route.id && l.hex === hex && l.monster);
  const slain = (t.seats[0].town.points || {}).renown > 0;
  check('a monster met is drawn for this hex\'s ground (Law 11.2.5)', slain || (lair && D.raw.monsters.monsters.find((m) => m.id === lair.monster).terrains.includes(D.raw.terrain.terrains.find((x) => x.code === route.ground[hex]).id)));
  check('...fought one exchange, and either slain or standing on the hex as a lair (Law 11.3.1.5, 12.2.1)', slain ? t.lairs.length === before : t.lairs.length === before + 1);
  if (lair) {
    const m = D.raw.monsters.monsters.find((x) => x.id === lair.monster);
    const more = []; for (let k = 0; k < 40; k++) { const u = T.newTable({ seed: 21, heroes: true, seats: seats('corin-vale', 'berga-understone') }); u.lairs = [{ ...lair, route: 'elsewhere' }]; u.heroRolls = k * 7; hero(u, 0, { do: 'go', to: 'harbour' }); u.seats[0].hero.health = 99; hero(u, 0, { do: 'answer', how: 'fight' }); H.outcome(u, 0, 'monster', { route, hex: u.seats[0].hero.road.hex, gap: () => {} }); more.push(...u.lairs.filter((l) => l.route === route.id).map((l) => l.monster)); }
    check('...and a card standing in a lair is not drawn again (Law 11.3.1.5)', !more.includes(m.id), m.id);
    /* walk off and back onto the lair's hex: no roll, the lair attacks. The hero first leaves the battle the meeting began (how a battle is left is tools/check-battle.mjs). */
    check('...and a monster that is not slain holds the hero in a battle (Law 12.2.1)', !!h.battle && h.battle.lair === lair.id);
    delete lair.battle; h.battle = null;
    const k = t.seats[0].town.log.length;
    h.road.next -= 1; h.walked = 0;
    hero(t, 0, { do: 'walk', hexes: 1 });
    const after = t.seats[0].town.log.slice(k);
    check('a lair attacks a party that ends a leg on it, and no roll is made (Law 11.3.2)', after.some((l) => /on a lair/.test(l.text)) && !after.some((l) => /\(rolled \d+/.test(l.text)) && t.lairs.filter((l) => l.route === route.id && l.hex === hex).length === 1);
  }
  const u = fresh(), w = u.seats[0].hero;
  hero(u, 0, { do: 'go', to: 'harbour' });
  const at = w.road.next, hx = w.road.hex;
  H.outcome(u, 0, 'monster', { route, hex: hx, gap: () => {} });
  const ran = u.seats[0].town.log.some((l) => /gets away/.test(l.text));
  const stood = u.seats[0].town.log.some((l) => /must stand/.test(l.text));
  check('a hero who will run, runs only if faster than the monster (Law 12, Running away)', ran !== stood);
  if (ran) check('...back the way they came, and the monster stays a lair', w.road && w.road.next === at - 1 && u.lairs.some((l) => l.hex === hx));
  /* running from the first hex of a road turned back: one hex back towards where the walker turned, never across the road */
  const fast = { id: 'slow', name: 'slowcoach', strength: 1, armour: 0, pace: 0, route: route.id, place: null, from: 'check' };
  const q = fresh(), qh = q.seats[0].hero;
  hero(q, 0, { do: 'go', to: 'harbour', hexes: 3 }); day(q);
  const turnedAt = qh.road.hex;
  q.lairs = [{ ...fast, hex: turnedAt - 1 }];
  hero(q, 0, { do: 'back', hexes: 1 });
  check('running from the first hex of a turned-back road goes one hex back, not across the road (Law 12.1.5.2)', qh.road && qh.road.hex === turnedAt && q.seats[0].town.log.some((l) => /gets away, back the way they came/.test(l.text)), `at ${qh.road ? qh.road.hex : qh.at}`);
  const o = fresh(), oh = o.seats[0].hero;
  o.lairs = [{ ...fast, hex: 0 }];
  hero(o, 0, { do: 'go', to: 'harbour', hexes: 1 });
  check('...and from the first hex out of a town, back into that town', !oh.road && oh.at === 'vale');
  const v = fresh(), x = v.seats[0].hero;
  hero(v, 0, { do: 'go', to: 'harbour' });
  v.lairs = [{ id: 'beast', name: 'wolves', strength: 2, route: route.id, hex: x.road.hex, place: null, from: 'Wolf Pack' }];
  x.walked = 0; x.road.next -= 1;
  hero(v, 0, { do: 'walk', hexes: 1 });
  check('an event\'s beast has no pace, so a hero outruns it (R-123)', v.seats[0].town.log.some((l) => /gets away/.test(l.text)) && v.gaps.some((g) => g.kind === 'hero-beast-pace'));
}
{ // Law 11.2.6, 11.2.7: a trace and a cave mouth stay on the hex; a cave is entered with a light
  const route = D.raw.places.routes[0];
  const t = fresh(), h = t.seats[0].hero;
  hero(t, 0, { do: 'go', to: 'harbour' });
  const hex = h.road.hex, at = { route, hex, gap: () => {} };
  H.outcome(t, 0, 'commodity-trace', at); H.outcome(t, 0, 'commodity-trace', at);
  H.outcome(t, 0, 'cave-mouth', at);
  check('a trace and a cave mouth are marked on the hex, once each (Law 11.1.3)', H.finds(t).finds.filter((f) => f.hex === hex).map((f) => f.kind).join() === 'trace,cave');
  check('a cave is not entered without a lit torch or lantern', !hero(t, 0, { do: 'cave' }));
  h.kit.push({ id: 'torch', wear: 1, uses: 2 });
  check('...a torch goes in and spends a use', hero(t, 0, { do: 'cave' }) && h.kit.find((k) => k.id === 'torch').uses === 1);
  check('...once a round', !hero(t, 0, { do: 'cave' }));
  check('a cave is drawn on the cave table', t.seats[0].town.log.some((l) => /goes into the cave by torchlight .* draws \d+/.test(l.text)));
  /* a monster met in the cave and run from: out of the cave, onto the same hex; one lair to a hex */
  const c2 = fresh(), ch2 = c2.seats[0].hero;
  hero(c2, 0, { do: 'go', to: 'harbour' });
  const where = { next: ch2.road.next, hex: ch2.road.hex };
  c2.lairs = [];
  H.outcome(c2, 0, 'monster', { route, hex: where.hex, gap: () => {}, cave: true });
  check('a monster met in a cave and run from leaves the hero on the cave\'s hex (Law 11.2.7)', ch2.road && ch2.road.hex === where.hex && ch2.road.next === where.next);
  H.outcome(c2, 0, 'monster', { route, hex: where.hex, gap: () => {}, cave: true });
  check('...and a hex holds one lair', c2.lairs.filter((l) => l.route === route.id && l.hex === where.hex).length <= 1);
}
{ // what a roll leaves unplayed is written down, never guessed
  const route = D.raw.places.routes[0];
  const t = fresh(), h = t.seats[0].hero;
  hero(t, 0, { do: 'go', to: 'harbour', coin: 10 });
  const kinds = [];
  for (const r of ['bandits', 'hazard', 'flotsam', 'hoard', 'quest-omen']) H.outcome(t, 0, r, { route, hex: h.road.hex, gap: (i, kind) => kinds.push(kind) });
  check('bandits, a hazard, flotsam, a hoard and an omen are passed by and written down (R-123)', kinds.join() === 'hero-bandits,hero-hazard,hero-flotsam,hero-hoard,hero-omen' && h.purse === 10 && h.health === h.box.health);
}

{ // unknown ground (ADVENTURE.md step 4): each seat knows only the hexes its own hero has walked
  const route = D.raw.places.routes.find((r) => r.between.includes('vale') && r.between.includes('harbour'));
  const t = fresh(), n = route.ground.length;
  const known = (i, from) => U.road(t, i, route.id, from).filter((x) => x.known).map((x) => x.hex);
  check('at the start every hex of the road is blank for both seats', known(0, 'vale').length === 0 && known(1, 'harbour').length === 0);
  hero(t, 0, { do: 'go', to: 'harbour', hexes: 2 });
  const walked = t.seats[0].hero.road.order.slice(0, t.seats[0].hero.road.next);
  check('a hero\'s walk is known ground for its own seat', JSON.stringify(known(0, 'vale').sort()) === JSON.stringify(walked.slice().sort()), `${known(0, 'vale')} / ${walked}`);
  check('...and still blank for the other seat (each player sees only what their own hero walked)', known(1, 'harbour').length === 0);
  check('...read the same from either end of the road', JSON.stringify(known(0, 'harbour').sort()) === JSON.stringify(known(0, 'vale').sort()));
  check('...and the step out from a place counts from that place', U.road(t, 0, route.id, 'vale')[0].hex === (route.between[0] === 'vale' ? 0 : n - 1));
  /* what a roll leaves stands only on ground the seat has walked */
  t.finds = [{ kind: 'cave', route: route.id, hex: walked[0], round: t.round, seat: 0, by: 'test', spent: false }];
  t.lairs = [{ id: 'x', name: 'Cinder Wolf', monster: 'cinder-wolf', route: route.id, hex: walked[walked.length - 1], place: null }, { id: 'y', name: 'Barrow Troll', monster: 'barrow-troll', route: route.id, hex: route.between[0] === 'vale' ? n - 1 : 0, place: null }];
  const mine = U.road(t, 0, route.id, 'vale'), theirs = U.road(t, 1, route.id, 'harbour');
  check('a cave mouth and a lair on a walked hex stand there for the walker', mine.some((x) => x.finds.some((f) => f.kind === 'cave')) && mine.filter((x) => x.lair).length === 1);
  check('...a lair on a hex the walker has not reached is not shown to them', !mine.some((x) => x.lair && x.lair.id === 'y'));
  check('...and the other seat sees none of it', theirs.every((x) => !x.lair && !x.finds.length));
  const heard = U.heard(mine, (k) => ({ x: 0, z: -k }), D.raw.components.world.unknown);
  check('what is heard on the road is what is shown on it', heard.filter((x) => x.kind === 'lair').length === 1 && heard.filter((x) => x.kind === 'cave').length === 1);
  const c = U.tally(mine);
  check('the tally counts known and blank hexes', c.known === walked.length && c.hidden === n - walked.length && c.lairs === 1 && c.caves === 1);
  /* once the other hero walks there too, it is theirs to see */
  t.seats[1].hero.trod = { [route.id]: [walked[0]] };
  check('a find shows to another seat once its own hero has walked that hex', U.road(t, 1, route.id, 'harbour').some((x) => x.finds.some((f) => f.kind === 'cave')));
}

{ // P-113: the leg plan the 3D page walks by is the leg walk() takes
  const a = fresh(), b = fresh();
  const plan = H.legPlan(a, 0, { to: 'harbour' });
  check('a leg can be planned before setting out, from where the hero stands', plan && plan.from === 'vale' && plan.to === 'harbour' && plan.steps.length > 0 && plan.steps.every((p) => p.cost >= 0));
  check('...and its pace left falls hex by hex from the card\'s P', plan.full === a.seats[0].hero.box.pace && plan.steps.every((p, k) => p.left === (k ? plan.steps[k - 1].left : plan.full) - p.cost || (k === 0 && p.cost > plan.full && p.left === 0)));
  hero(b, 0, { do: 'go', to: 'harbour' });
  check('...and walk() takes exactly that leg', b.seats[0].hero.road && b.seats[0].hero.road.next === plan.steps.length && b.seats[0].hero.pace === plan.pace);
  const short = H.legPlan(a, 0, { to: 'harbour', hexes: 1 });
  check('...and a leg stopped short is planned short', short.steps.length === 1 && (plan.steps.length === 1 || short.stop.why === 'chosen'));
  check('...and planning changed nothing', !a.seats[0].hero.road && a.seats[0].hero.at === 'vale');
}
{ // P-113: the day's walk laid out on the 3D road (docs/js/journey.js footLeg), from either end
  const WK = D.raw.components.world.walkRoad, t = fresh(), h = t.seats[0].hero;
  const plan = H.legPlan(t, 0, { to: 'harbour' }), out = JY.footLeg(D, plan, 'vale', null, WK.endHexes);
  check('setting out, you start at the edge of the place you leave', out.d0 === 0 && out.from === 'vale' && out.to === 'harbour');
  check('...each hex entered is a line further out, in order', out.entries.length === plan.steps.length && out.entries.every((e, k) => e === k));
  check('...and the pace stops you inside the last hex it pays for', plan.arrives ? out.dMax === out.n : out.dMax > out.entries[out.entries.length - 1] && out.dMax < out.entries.length);
  hero(t, 0, { do: 'go', to: 'harbour', hexes: 1 });
  const p2 = H.legPlan(t, 0, {});
  check('...and the next leg starts in the middle of the hex you camped in', p2 && JY.footLeg(D, { ...p2, steps: [] }, 'vale', h.road.hex, WK.endHexes).d0 === 0.5);
  const far = JY.footLeg(D, plan, 'harbour', null, WK.endHexes);
  check('seen from the far town, the same leg comes toward you, hex by hex', far.d0 === far.n && far.entries.every((e, k) => e === far.n - k));
  check('the walk settings are sane', WK.speedTimes > 0 && WK.corridorRadii > 0 && WK.corridorRadii < 1 && WK.endHexes > 0 && WK.endHexes < 0.5 && WK.backHexes >= 0 && WK.updateMs > 0);
}
{ // P-113.2a: the hero walks on while the town keeps its orders
  const t = fresh(), s = t.seats[0];
  hero(t, 0, { do: 'go', to: 'harbour' });
  act(t, 0, { kind: 'away' }); day(t);
  const r0 = t.round;
  check('away on the road, a new day comes', s.away && t.round > 1);
  const ok = hero(t, 0, { do: 'walk' });
  check('a hero\'s walk while away keeps the town away, on its orders', ok && s.away && !s.live, `away ${s.away}, live ${s.live}`);
  act(t, 1, { kind: 'pass' });
  check('...and the day turns without the player at the table', t.round > r0);
  act(t, 0, { kind: 'pass' });
  check('...and a move of the town\'s brings the player back', !s.away);
}
{ // P-113.3a: riding with the trader, out and home
  const t = fresh(), s = t.seats[0], h = s.hero;
  check('a hero cannot ride when no trader is setting out', !hero(t, 0, { do: 'ride' }));
  check('the trader sets out', act(t, 0, { kind: 'trip', to: 'harbour', mode: 'porter', load: { grain: 1 } }));
  check('a hero at home rides with the trader', hero(t, 0, { do: 'ride' }) && h.with && h.at === null && /riding with the trader/.test(H.whereText(t, 0)));
  check('...and cannot walk while riding', !hero(t, 0, { do: 'walk' }));
  let n = 0;
  while (h.with && n++ < 12) { for (const [i, x] of t.seats.entries()) if (!x.done) act(t, i, { kind: 'pass' }); }
  check('...and gets down at the far place when the trader comes in', !h.with && h.at === 'harbour' && s.town.trader && s.town.trader.at === 'harbour', `at ${h.at}`);
  check('the trader sets off home', act(t, 0, { kind: 'return' }));
  check('...and the hero rides home with it', hero(t, 0, { do: 'ride' }) && h.with && h.with.to === 'vale');
  n = 0;
  while (h.with && n++ < 12) { for (const [i, x] of t.seats.entries()) if (!x.done) act(t, i, { kind: 'pass' }); }
  check('...and is home when the trader is', !h.with && h.at === 'vale' && !s.town.trader && H.home(t, 0));
}

{ // the 3D world's game: a kept game with heroes replays to the same heroes
  const g = { seed: 8, heroes: true, name: 'You', people: 'human', place: 'vale', character: 'corin-vale', bots: G.botsFor('vale', 1, true), moves: [] };
  const a = G.replay(g), b = G.replay(g);
  check('a kept game names its heroes, and replays them', a.seats[0].hero.id === 'corin-vale' && a.seats.map((s) => s.hero.id).join() === b.seats.map((s) => s.hero.id).join());
  check('a computer player\'s hero is the character it is named after', a.seats.slice(1).every((s) => s.hero.name === s.name));
  const old = G.replay({ seed: 8, name: 'You', people: 'human', place: 'vale', bots: G.botsFor('vale', 1, true), moves: [] });
  check('a game kept before heroes replays without them', !old.heroes);
}

{ // a hero with more than one look (characters.json figure.forms, docs/js/formchange.js): changing is looks only, and is kept with the game
  const flat = (t) => JSON.stringify(t, (k, v) => (k === 'form' ? undefined : v));
  const t = fresh('athena', 'corin-vale'), was = flat(t), first = act(t, 0, { kind: 'form', id: 'goddess' });
  check('a hero with two forms changes to the other, and nothing else on the table moves', first && t.seats[0].hero.form === 'goddess' && flat(t) === was);
  check('the form they stand in, one nobody has, and a hero with one look are refused', !act(t, 0, { kind: 'form', id: 'goddess' }) && !act(t, 0, { kind: 'form', id: 'owl' }) && !act(t, 1, { kind: 'form', id: 'mentor' }) && flat(t) === was);
  act(t, 0, { kind: 'pass' });
  const passed = flat(t);
  check('it is allowed when your day is done, and does not open it again', act(t, 0, { kind: 'form', id: 'mentor' }) && t.seats[0].done && flat(t) === passed);
  const g = { seed: 8, heroes: true, name: 'You', people: 'human', place: 'vale', character: 'athena', bots: G.botsFor('vale', 1, true), moves: [{ a: { kind: 'form', id: 'goddess' } }, { a: { kind: 'pass' } }] };
  const plain = { ...g, moves: g.moves.slice(1) }, a = G.replay(g), b = G.replay(plain);
  check('a kept game remembers the form, and plays the same without it', a.seats[0].hero.form === 'goddess' && b.seats[0].hero.form === undefined && flat(a) === flat(b));
}

console.log(failed ? `\n${failed} check(s) failed.` : '\nAll hero checks pass.');
process.exit(failed ? 1 : 0);
