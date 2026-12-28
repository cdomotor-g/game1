#!/usr/bin/env node
/**
 * The plant cards played (P-119; docs/js/botany.js), checked without a browser: a table without them never
 * hears of them; every card's USE is one the table can do; finding takes the hour, once a round, and only what grows
 * there; a set of one region scores once; one plant a round is used and does what its card says; a tree starts a
 * wood in its own climate and dies in the wrong one, a shrub keeps weeds off, a plant run wild brings them until the
 * ground is pulled clean; naming gives a leaf and no number; a game replays the same and no die moves. Computer
 * players leave the cards alone while their switch is off, and with it on play them only by a person's own moves.
 *
 *   node tools/check-botany.mjs
 */
import { loadTwin } from './lib/twin.mjs';

const { T, D, E, B, Botany: X, Flora, H } = loadTwin();
const C = X.deck(), P = C.play, F = D.raw.flora, by = (id) => C.cards.find((c) => c.id === id);
let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra !== '' ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const game = (o = {}) => T.newTable({ seed: 5, botany: true, heroes: true, seats: [{ peopleId: 'human', name: 'Ada', place: o.place || 'vale' }], ...o });
const act = (t, a) => T.act(t, 0, { kind: 'plant', ...a }), town = (t) => t.seats[0].town, bag = (t) => X.bag(t.seats[0]);
const hold = (t, ...ids) => { for (const id of ids) if (!bag(t).found.includes(id)) bag(t).found.push(id); return t; };
const next = (t) => { T.pass(t, 0); if (t.phase !== 'actions') throw new Error('no new day'); };
const say = (r) => r.lines.slice(-1)[0];
const withEffect = (e) => C.cards.find((c) => c.effect === e).id;

{ // the data
  check('a card for every plant, and a plant for every card', C.cards.length === F.species.length && C.cards.every((c) => X.species(c.id)));
  const bad = C.cards.filter((c) => { const e = X.read(c.effect); return !e || ('good' in e && !e.good) || (e.job && !D.byId.recipe.has(e.job)) || (e.sell && e.sell !== 'any' && !X.goodId(e.sell)) || (e.ground && !(D.raw.terrain.terrains.some((x) => x.id === e.ground))); });
  check('every USE is one the table can do', !bad.length, bad.map((c) => `${c.id}: ${c.effect}`).join('; '));
  check('three clues each, and none of them the name', C.cards.every((c) => c.clues.length === 3 && !c.clues.some((q) => q.toLowerCase().includes(X.species(c.id).name.toLowerCase()))), C.cards.filter((c) => c.clues.some((q) => q.toLowerCase().includes(X.species(c.id).name.toLowerCase()))).map((c) => c.id).join(', '));
  const spares = C.cards.filter((c) => { const e = X.read(c.effect); if (!e.job || !e.less) return false; const r = D.byId.recipe.get(e.job); const all = [...D.variants(r), ...D.fuelOptions(r)].flatMap((v) => v.inputs.map((i) => i.commodity)); return e.good !== 'fuel' && !all.includes(e.good); });
  check('a card that spares a job a good names one the job takes', !spares.length, spares.map((c) => `${c.id}: ${c.effect}`).join('; '));
}
{ // off
  const t = T.newTable({ seed: 5, heroes: true, seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }] });
  check('a table set without them refuses a plant move', !act(t, { do: 'look' }).ok && !t.seats[0].botany);
  check('the live page has them on', !!D.raw.components.world.botany && D.raw.components.world.botany.live === true);
}
{ // find
  const t = game(), tw = town(t), h0 = E.remainingEffort(tw), here = F.species.filter((s) => X.growsAt(s, 'vale')), away = F.species.find((s) => !X.growsAt(s, 'vale'));
  check('plants grow at the first town', here.length >= 10, `${here.length} kinds`);
  check('a plant that does not grow here is refused', !act(t, { do: 'find', id: away.id }).ok);
  const r = act(t, { do: 'find', id: here[0].id, leaf: true });
  check('finding takes the card, the hour and the leaf', r.ok && bag(t).found.length === 1 && bag(t).leaf.length === 1 && E.remainingEffort(tw) === h0 - P.findHours, say(r));
  check('once a round', !act(t, { do: 'find', id: here[1].id }).ok);
  next(t); check('and again the next', act(t, { do: 'find', id: here[1].id }).ok);
  next(t); check('never the same plant twice', !act(t, { do: 'find', id: here[1].id }).ok);
  const pts = E.score(tw).total; let last = 0;
  const own = here.filter((s) => X.homes(s).includes('palearctic') && !bag(t).found.includes(s.id));
  for (let k = 0; bag(t).found.length < P.setOf; k++) { act(t, { do: 'find', id: own[k].id }); last = tw.log.filter((l) => l.text.includes('points.')).length; next(t); }
  check(`${P.setOf} of one region score ${P.setPoints}, once`, last === 1 && bag(t).sets.length >= 1 && E.score(tw).total >= pts + P.setPoints, bag(t).sets.join(', '));
  const u = game({ heroes: false }); check('looking round turns one up off the pile', act(u, { do: 'look' }).ok && bag(u).found.length === 1, X.species(bag(u).found[0]).name);
  const two = T.newTable({ seed: 5, botany: true, seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }, { peopleId: 'human', name: 'Bo', place: 'vale' }] });
  T.act(two, 0, { kind: 'plant', do: 'look' }); T.act(two, 1, { kind: 'plant', do: 'look' }); check('one card of each: a neighbour turns up another', two.seats[0].botany.found[0] !== two.seats[1].botany.found[0]);
}
{ // use, every card of the deck, on a table where what it does can be seen
  let odd = [];
  for (const c of C.cards) {
    const t = hold(game(), c.id), tw = town(t), h = t.seats[0].hero, e = X.read(c.effect);
    tw.unrest = 3; h.hunger = 3; h.thirst = 3; tw.tools.forEach((x) => { x.wear = 2; }); tw.sites.push({ uid: 9001, id: 'house', need: 9, points: 1 });
    const before = JSON.stringify([tw.unrest, h.hunger, h.thirst, tw.tools.map((x) => x.wear), tw.sites.map((x) => x.points), tw.stock, tw.boon]);
    const r = act(t, { do: 'use', id: c.id });
    if (!r.ok || JSON.stringify([tw.unrest, h.hunger, h.thirst, tw.tools.map((x) => x.wear), tw.sites.map((x) => x.points), tw.stock, tw.boon]) === before || act(t, { do: 'use', id: c.id }).ok) odd.push(`${c.id} (${e.do}): ${say(r)}`);
  }
  check('every card can be used, changes something, and once a round', !odd.length, odd.join('; '));
  const t = hold(game(), 'holm-oak', 'english-oak'), tw = town(t); act(t, { do: 'use', id: 'english-oak' });
  check('one plant a round, not one of each', !act(t, { do: 'use', id: 'holm-oak' }).ok); next(t); check('the card stands up again at dawn', act(t, { do: 'use', id: 'english-oak' }).ok);
}
{ // the help that waits for a job, a sale or a walk
  const jobs = (id, before) => { const e = X.read(by(id).effect), run = (on) => { const t = hold(game(), id), tw = town(t), r = D.byId.recipe.get(e.job); tw.effort = 99; before(tw, r); if (on) act(t, { do: 'use', id }); const at = { ...tw.stock }, ok = E.runJob(tw, e.job); const g = e.good === 'fuel' ? null : e.good; return { ok, d: g ? (tw.stock[g] || 0) - (at[g] || 0) : null, tw }; }; return { a: run(false), b: run(true), e }; };
  const wet = jobs(withEffect('job draw-water +3 water'), (tw) => { if (!tw.buildings.some((b) => b.id === 'well')) tw.buildings.push({ id: 'well', uid: 77, wear: 0 }); });
  check('a job gives what the card says more, once', wet.a.ok && wet.b.ok && wet.b.d === wet.a.d + 3, `${wet.a.d} then ${wet.b.d}`);
  { const t = hold(game(), withEffect('job draw-water +3 water')), tw = town(t); tw.effort = 99; tw.buildings.push({ id: 'well', uid: 77, wear: 0 }); act(t, { do: 'use', id: bag(t).found[0] }); E.runJob(tw, 'draw-water'); tw.stock.barrel = 9; check('and only for the first batch', E.runJob(tw, 'draw-water') && tw.log.filter((l) => /: 3 more water/.test(l.text)).length === 1); }
  const bread = jobs(withEffect('job bake-bread needs 1 less flour'), (tw, r) => { tw.buildings.push({ id: r.site.building, uid: 78, wear: 0 }); for (const i of [...D.variants(r)[0].inputs, ...(D.fuelOptions(r)[0] || { inputs: [] }).inputs]) tw.stock[i.commodity] = 9; if (r.specialist) tw.specialists = (tw.specialists || []).concat({ id: r.specialist }); if (r.tool) tw.tools.push({ id: r.tool, uid: 79, wear: 0, max: 5, size: 'medium' }); });
  check('a job takes one less', bread.a.ok && bread.b.ok && bread.b.d === bread.a.d + 1, `${bread.a.ok ? '' : town ? bread.a.tw.log.slice(-1)[0].text : ''} ${bread.a.d} then ${bread.b.d}`);
  const sale = (id, good, n) => { const run = (on) => { const t = hold(game(), id), tw = town(t); if (!E.ownedBuilding(tw, 'market')) tw.buildings.push({ id: 'market', uid: 80, wear: 0 }); tw.stock[good] = 9; if (on) act(t, { do: 'use', id }); const c = tw.coin; E.trade(tw, good, n, 'sell'); return tw.coin - c; }; return run(true) - run(false); };
  check('one sale brings what the card says, however much is sold', sale(withEffect('sell meat +8'), 'meat', 3) === 8, sale(withEffect('sell meat +8'), 'meat', 3));
  check('and a card for any sale does it for any good', sale(withEffect('sell any +5'), 'stone', 3) === 5);
  const walk = (id) => { const t = hold(game(), ...(id ? [id] : [])); if (id) act(t, { do: 'use', id }); const to = D.raw.places.routes.filter((r) => r.between.includes('vale')).map((r) => r.between.find((x) => x !== 'vale')); return to.map((x) => H.legPlan(t, 0, { to: x }).steps.length).reduce((a, b) => a + b, 0); };
  check('a boat or a bridge on foot is a hex more', walk('paper-birch') > walk(null), `${walk(null)} then ${walk('paper-birch')}`);
}
{ // plant
  const t = hold(game(), 'english-oak', 'aleppo-pine', 'hazel', 'rosemary', 'dandelion', 'scots-pine', 'siberian-larch'), tw = town(t); tw.stock.water = 9; tw.effort = 99;
  const zone = tw.zone, good = bag(t).found.find((id) => X.species(id).kind === 'tree' && X.species(id).zones.includes(zone)), wrong = bag(t).found.find((id) => X.species(id).kind === 'tree' && !X.species(id).zones.includes(zone));
  check('nobody plants a weed', !act(t, { do: 'plant', id: 'dandelion' }).ok);
  const w0 = tw.woods.length; const r = act(t, { do: 'plant', id: good });
  check('a tree in its own climate starts a wood of one sapling', r.ok && tw.woods.length === w0 + 1 && E.saplingsIn(tw.woods[w0]) === 1 && !E.grownIn(tw.woods[w0]), say(r));
  const r2 = act(t, { do: 'plant', id: wrong }); check('in the wrong one it dies, and the hours and water are gone', tw.woods.length === w0 + 1 && /died/.test(say(r2)) && tw.stock.water === 7, say(r2));
  const z = F.zones.find((x) => x.id === zone).saplingRounds; for (let k = 0; k < z; k++) { tw.stock.water = 9; next(t); } check('the sapling is a grown tree after its rounds, and alone it seeds nothing', E.tokensIn(tw.woods[w0]) === 1 && E.grownIn(tw.woods[w0]) >= 1, `${z} rounds`);
  tw.effort = 99; tw.stock.water = 9; const second = bag(t).found.find((id) => X.species(id).kind === 'tree' && id !== good && X.species(id).zones.includes(zone)) || (hold(t, 'cork-oak'), 'cork-oak'); act(t, { do: 'plant', id: second }); check('a second goes in beside it', tw.woods.length === w0 + 1 && E.tokensIn(tw.woods[w0]) === 2); for (let k = 0; k < z + 1; k++) { tw.stock.water = 9; next(t); } check('and two seed the rest', E.tokensIn(tw.woods[w0]) > 2, `${E.tokensIn(tw.woods[w0])} trees`);
  const shrub = bag(t).found.find((id) => X.species(id).kind === 'shrub' && X.species(id).zones.includes(zone)), u = hold(game(), shrub), ut = town(u); ut.stock.water = 9; ut.effort = 99; ut.weeds = 3; const plain = game(), pt = town(plain); pt.weeds = 3;
  check('a shrub is planted', act(u, { do: 'plant', id: shrub }).ok); next(u); next(plain); check('and keeps a weed a round off', ut.weeds === Math.max(0, pt.weeds - P.shrubKeepsWeeds), `${pt.weeds} without, ${ut.weeds} with`);
  const wild = C.cards.find((c) => c.wild && X.species(c.id).kind === 'shrub' && X.species(c.id).zones.includes(zone) && !X.homes(X.species(c.id)).includes('palearctic')) || C.cards.find((c) => c.wild && X.species(c.id).kind === 'tree' && X.species(c.id).zones.includes(zone) && !X.homes(X.species(c.id)).includes('palearctic'));
  const v = hold(game(), wild.id), vt = town(v); vt.stock.water = 9; vt.effort = 99; const r3 = act(v, { do: 'plant', id: wild.id }); check(`a plant known to run wild does so away from home (${wild.id})`, r3.ok && vt.runWild.length === 1, say(r3));
  { next(v); check('a weed a night comes with it', vt.weeds === P.wildWeeds, vt.weeds); vt.effort = 99; vt.tools.push({ id: D.byId.recipe.get('pull-weeds').tool || 'sickle', uid: 90, wear: 0, max: 9, size: 'medium' }); E.runJob(vt, 'pull-weeds'); check('until the ground is pulled clean', !vt.weeds && !vt.runWild.length); }
  const home = C.cards.find((c) => c.wild && X.species(c.id).kind !== 'weed' && X.species(c.id).zones.includes(zone) && X.homes(X.species(c.id)).includes('palearctic')), q = hold(game(), home.id), qt = town(q); qt.stock.water = 9; qt.effort = 99; act(q, { do: 'plant', id: home.id }); check(`and not at home (${home.id})`, !(qt.runWild || []).length);
}
{ // name, replay, dice
  const c = X.choices('english-oak', 'vale'); check('three to choose from, itself among them, always the same', c.length === 3 && c.includes('english-oak') && new Set(c).size === 3 && c.join() === X.choices('english-oak', 'vale').join(), c.join(', '));
  const run = (leaf) => { const t = game(); act(t, { do: 'find', id: 'holm-oak', leaf }); act(t, { do: 'use', id: 'holm-oak' }); next(t); const s = JSON.stringify([town(t).stock, town(t).coin, E.score(town(t)).total, t.markets]); return { s, r: t.rng() }; };
  check('a leaf changes no number', run(true).s === run(false).s); check('a game replays the same', run(true).s === run(true).s);
  const a = game(), b = game(); act(a, { do: 'look' }); check('no die moves', a.rng() === b.rng());
}
{ // computer players (docs/js/bots.js plantMoves, components.json world.botany.bots)
  const W = D.raw.components.world.botany, was = W.bots, own = (o) => ({ seats: [{ peopleId: 'human', name: 'Ada', place: 'vale', ...o }, { peopleId: 'dwarf', name: 'Bo', place: 'harbour', ...o }], household: true, transport: true });
  const fresh = (seed, o = {}, botany = true) => T.newTable({ seed, botany, heroes: true, ...own(o) });
  const play = (seed, bots, o, botany) => {
    W.bots = bots; const t = fresh(seed, o, botany), moves = [], odd = [];
    for (let d = 0; d < 40 && t.phase === 'actions'; d++) for (let i = 0; i < 2; i++) {
      const day = { find: 0, use: 0 }, round = t.round;
      B.playDay(T, t, i, (a) => {
        moves.push([i, a]); if (a.kind !== 'plant') return;
        const l = t.seats[i].town.log.slice(-1)[0]; if (l.kind === 'bad') odd.push(`${a.do} ${a.id}: ${l.text}`);
        if (a.do in day && ++day[a.do] > 1) odd.push(`two ${a.do} on day ${round}`);
      });
    }
    W.bots = was; return { t, moves, odd };
  };
  const state = (t) => JSON.stringify([t.round, t.seats.map((s) => [s.town.stock, s.town.coin, s.botany, E.score(s.town).total])]), plants = (g) => g.moves.filter(([, a]) => a.kind === 'plant');
  const off = play(5, false), none = play(5, true, {}, false);
  check('switched off, a computer player leaves the plant cards alone', !plants(off).length && off.t.seats.every((s) => !(s.botany && s.botany.found.length)));
  check('and plays the same moves it plays with no plant cards on the table', JSON.stringify(off.moves) === JSON.stringify(none.moves), `${off.moves.length} moves`);
  const ons = [1, 2, 3, 4, 5, 6, 7, 8].map((k) => play(k, true, { difficulty: 'sharp' })), all = ons.flatMap(plants), n = (what) => all.filter(([, a]) => a.do === what).length;
  check('switched on, it finds, uses and plants', n('find') > 0 && n('use') > 0 && n('plant') > 0, `${n('find')} found, ${n('use')} used, ${n('plant')} planted in ${ons.length} games of two`);
  check('never a plant move the table refuses, and one find and one use a day at most', !ons.flatMap((g) => g.odd).length, ons.flatMap((g) => g.odd).slice(0, 3).join('; '));
  check('it plants nothing that dies here or runs wild', ons.every((g) => g.t.seats.every((s) => X.bag(s).planted.every((p) => p.alive && !p.wild))));
  check('it names some plants right and some wrong', all.some(([, a]) => a.do === 'find' && a.leaf) && all.some(([, a]) => a.do === 'find' && !a.leaf));
  const again = fresh(5, { difficulty: 'sharp' }); for (const [i, a] of ons[4].moves) T.act(again, i, a);
  check('a game kept as its moves plays again the same with the switch off', state(again) === state(ons[4].t));
  const found = (difficulty) => [1, 2, 3, 4, 5, 6].reduce((k, seed) => k + play(seed, true, { difficulty }).t.seats.reduce((q, s) => q + X.bag(s).found.length, 0), 0), g = found('gentle'), sh = found('sharp');
  check('a gentle one goes out for plants less often than a sharp one', g > 0 && g < sh, `${g} and ${sh}`);
}
console.log(failed ? `${failed} failed` : 'all good'); process.exit(failed ? 1 : 0);
