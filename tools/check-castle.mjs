#!/usr/bin/env node
/**
 * The middle castle (P-121, PROPOSED and in the 3D game), checked against
 * data/castle.json and docs/js/keep.js:
 *
 *   - every room, door, ladder and thing to use can be walked to from the
 *     drawbridge, with the game's own walker (docs/js/castle.js); with the secret
 *     ways shut, only what is behind them is out of reach
 *   - the ring and the cup lie in a real spot, the same one each time a seed is
 *     played, and in every one of their spots over many seeds; the clue in the
 *     castle names the right one
 *   - three searches a day, one riddle a day, one task a day from the lord, and
 *     every refusal says why and costs nothing
 *   - all five castle quests are offered, taken, played and paid
 *   - a table set without the castle refuses the move, never holds a castle card,
 *     and plays exactly as it did before the castle was written
 *   - a game kept as seed and moves replays to the same castle
 *   - what docs/js/castle.js names in the models is in the models
 *
 *   node tools/check-castle.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['bundle:docs/data/bundle.js', ...['ui', 'framing', 'data', 'engine', 'tableevents', 'clock', 'table', 'digs', 'keep', 'hero', 'battle', 'arcana', 'atlas', 'voyage', 'campaign', 'quests', 'bots', 'worldgame', 'castle'].map((f) => `x:docs/js/${f}.js`)]) {
  new Function('window', 'document', 'module', `with (this) { ${readFileSync(join(ROOT, file.split(':')[1]), 'utf8')} }`).call(shim, shim, undefined, undefined);
}
const { GameData: D, Table: T, Quests: Q, Keep: K, Castle: CS } = shim;
const C = D.raw.castle, S = D.raw.components.world.castle;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

/* ------------------------------------------------------------ on foot */
{
  const W = CS.walker(C), key = (p) => `${Math.round(p.x / 0.15)},${Math.round(p.z / 0.15)},${Math.round(p.y / 0.5)},${p.out ? 1 : 0}`;
  function flood(open) {
    const from = { x: 0, z: 31.3, y: -0.7, out: true, room: 'bridge' };
    const seen = new Map([[key(from), from]]), todo = [from], doors = new Set(), ladders = new Set();
    while (todo.length) {
      const p = todo.pop();
      const put = (n) => { const k = key(n); if (!seen.has(k)) { seen.set(k, n); todo.push(n); } };
      for (let a = 0; a < 4; a++) { const s = W.step(p, p.x + 0.15 * Math.round(Math.cos(a * Math.PI / 2)), p.z + 0.15 * Math.round(Math.sin(a * Math.PI / 2)), open); if (s.door) doors.add(s.door + (p.out ? ' in' : ' out')); put(s); }
      for (const j of C.ladders) if (!ladders.has(j.id) && p.room === j.room && Math.hypot(p.x - j.at[0], p.z - j.at[2]) < S.reach.m) { const s = W.stand(j.to[0], j.to[2], j.to[1], !!j.out, open); if (s) { ladders.add(j.id); put({ x: j.to[0], z: j.to[2], y: s.y, out: !!j.out, room: s.room }); } }
    }
    const pts = [...seen.values()], rooms = new Set(pts.map((p) => p.room));
    const near = (s) => pts.some((p) => p.room === s.room && Math.hypot(p.x - s.at[0], p.z - s.at[2]) < (s.m || S.reach.m) - 0.2);
    return { rooms, doors, ladders, spots: C.spots.filter(near).map((s) => s.id) };
  }
  const all = flood({ bookcase: true, tun: true }), shut = flood({});
  const less = (have, want) => want.filter((x) => !have.has(x));
  check('every room can be walked to from the drawbridge', !less(all.rooms, C.rooms.map((r) => r.id)).length, less(all.rooms, C.rooms.map((r) => r.id)).join(' ') || `${all.rooms.size} rooms`);
  check('every door works both ways', all.doors.size === C.doors.length * 2, `${all.doors.size} of ${C.doors.length * 2}`);
  check('every ladder is reached and lands somewhere to stand', all.ladders.size === C.ladders.length, `${all.ladders.size} of ${C.ladders.length}`);
  check('every thing in it can be reached', all.spots.length === C.spots.length, C.spots.filter((s) => !all.spots.includes(s.id)).map((s) => s.id).join(' ') || `${all.spots.length} things`);
  const hid = C.rooms.map((r) => r.id).filter((r) => !shut.rooms.has(r)), hidSpots = C.spots.map((s) => s.id).filter((s) => !shut.spots.includes(s));
  check('with the bookcase and the barrel shut, only the secret side is out of reach', hid.sort().join() === 'passage,secret,vault' && hidSpots.sort().join() === 'old_chests,strongbox,tun_back', `${hid.join(' ')}; ${hidSpots.join(' ')}`);
  const lone = flood({ bookcase: true });
  check('behind the bookcase you can reach the back of the barrel, so nobody is shut in', lone.spots.includes('tun_back') && lone.spots.includes('strongbox'));
}

/* ------------------------------------------------------------ where things are hidden */
{
  const at = { ring: new Set(), cup: new Set() }; let same = true, named = true;
  for (let seed = 1; seed <= 400; seed++) for (const w of ['ring', 'cup']) {
    const t = { seed }, a = K.hiding(t, 0, w); at[w].add(a); if (a !== K.hiding({ seed }, 0, w)) same = false;
    const s = C.spots.find((x) => x.id === a), clue = K.clue(t, 0, w);
    if (!clue.includes(w === 'ring' ? K.roomName(s.room) : C.finds.where[a]) || /[{}]/.test(clue)) named = false;
  }
  check('a seed always hides the ring and the cup in the same place', same);
  check('every suit of armour and every loose stone is used by some game', at.ring.size === C.spots.filter((s) => s.hides === 'ring').length && at.cup.size === C.spots.filter((s) => s.hides === 'cup').length, `${at.ring.size} suits, ${at.cup.size} stones`);
  check('the clue names the right room or stone', named);
}

/* ------------------------------------------------------------ at the table */
const table = (o = {}) => T.newTable({ seed: 41, heroes: true, quests: true, castle: true, seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }], ...o });
/** A castle move, and whether it was done: a refusal is logged as bad. */
const act = (t, a) => { T.act(t, 0, { kind: 'castle', ...a }); return !t.seats[0].town.log.slice(-1).some((l) => l.kind === 'bad'); };
const last = (t) => t.seats[0].town.log[t.seats[0].town.log.length - 1].text;
const tomorrow = (t) => { const r = t.round; for (let n = 0; n < 60 && !(t.round > r && t.phase === 'actions'); n++) { if (t.phase === 'actions') T.pass(t, 0); } return t.round > r; };
{
  const t = table(), s = t.seats[0], money = () => s.town.coin;
  check('the castle is on this table', t.castle === true);
  const suits = C.spots.filter((x) => x.hides === 'ring').map((x) => x.id), ring = K.hiding(t, 0, 'ring'), cup = K.hiding(t, 0, 'cup'), wrong = suits.filter((x) => x !== ring);
  const coin0 = money(), spent0 = s.town.effortSpent;
  check('nothing to give, nothing found, no torch, no dark: each is refused with a reason', !act(t, { do: 'give' }) && !act(t, { do: 'noise' }) && !act(t, { do: 'beacon' }) && !act(t, { do: 'box' }) && !act(t, { do: 'tun' }) && !act(t, { do: 'search', spot: 'altar' }) && !act(t, { do: 'juggle' }) && !act(t, { do: 'constructor' }));
  check('a refusal costs nothing', money() === coin0 && s.town.effortSpent === spent0 && K.view(t, 0).left === C.finds.perDay);
  act(t, { do: 'search', spot: wrong[0] }); act(t, { do: 'search', spot: wrong[1] });
  check('the same place is not searched twice', !act(t, { do: 'search', spot: wrong[0] }) && K.view(t, 0).left === 1);
  check('the ring is where the seed put it', act(t, { do: 'search', spot: ring }) && K.view(t, 0).carry.join() === 'ring', last(t));
  check('three searches a day, and no more', !act(t, { do: 'search', spot: cup }), last(t));
  act(t, { do: 'give' }); check('the lord pays for the ring, once', money() === coin0 + C.finds.ring.coin && !act(t, { do: 'give' }));
  const R = () => C.riddles.find((r) => r.ask === K.view(t, 0).riddle.ask);
  const r1 = R(); check('the riddle has three answers, the right one among them', K.view(t, 0).riddle.choices.length === 3 && K.view(t, 0).riddle.choices.includes(r1.answer));
  act(t, { do: 'riddle', answer: r1.others[0] });
  check('a wrong answer opens nothing and ends the guessing for the day', !K.view(t, 0).bookcase && !act(t, { do: 'riddle', answer: r1.answer }), last(t));
  check('the next day comes', tomorrow(t), `day ${t.round}`);
  check('the right answer opens the bookcase', act(t, { do: 'riddle', answer: r1.answer }) && K.view(t, 0).bookcase);
  const c1 = money(); act(t, { do: 'box' }); check('the strongbox pays once and gives the piece of map', money() === c1 + C.finds.box.coin && !act(t, { do: 'box' }) && s.castle.map === 1);
  check('the barrel opens from behind, and stays open', act(t, { do: 'tun' }) && K.view(t, 0).tun);
  act(t, { do: 'search', spot: cup }); const c2 = money(); act(t, { do: 'give' }); check('the silver cup is found and paid for', money() === c2 + C.finds.cup.coin);
  const e = s.town.effortSpent; check('waiting for the dark takes its hour, then the beacon lights', act(t, { do: 'wait' }) && s.town.effortSpent === e + C.waitHours && act(t, { do: 'beacon' }) && K.view(t, 0).beacon);
  act(t, { do: 'torch' }); check('a torch is lit, and is out the next day', K.view(t, 0).torch && tomorrow(t) && !K.view(t, 0).torch && !K.view(t, 0).beacon);
  s.town.effortSpent += 99; check('with the day\'s hours spent there is no waiting', !act(t, { do: 'wait' }), last(t));
}

/* ------------------------------------------------------------ the five quests */
{
  const paid = [];
  for (const q of C.quests) {
    const t = table({ seed: 77 }), s = t.seats[0], town = s.town;
    let got = false;
    for (let day = 0; day < 14 && !got; day++) {
      act(t, { do: 'ask' });
      if (s.quests.offers.some((x) => x.id === q.id)) { T.act(t, 0, { kind: 'quest', do: 'accept', id: q.id }); got = s.quests.held.some((h) => h.id === q.id); }
      else tomorrow(t);
    }
    if (!got) { check(`${q.cardCode} ${q.name}: the lord offers it and it can be taken`, false, last(t)); continue; }
    const coin = town.coin, points = () => Object.values(town.points).reduce((a, b) => a + b, 0), vp = points(), deeds = (s.hero && s.hero.deeds) || 0, held = () => s.quests.held.some((h) => h.id === q.id);
    let own = 0;
    if (q.goal.what === 'ring') { for (let d = 0; d < 6 && !K.view(t, 0).carry.includes('ring'); d++) { for (const x of C.spots.filter((y) => y.hides === 'ring')) act(t, { do: 'search', spot: x.id }); if (!K.view(t, 0).carry.includes('ring')) tomorrow(t); } const c = town.coin; act(t, { do: 'give' }); own = C.finds.ring.coin; paid.push(town.coin - c === q.reward.coin + own); }
    else {
      if (q.goal.what === 'feast') { for (const [g, n] of Object.entries(q.goal.goods)) town.stock[g] = 0; const no = !act(t, { do: 'feast' }); for (const [g, n] of Object.entries(q.goal.goods)) town.stock[g] = n + 1; const c = town.coin; act(t, { do: 'feast' }); paid.push(no && town.coin - c === q.reward.coin && Object.keys(q.goal.goods).every((g) => town.stock[g] === 1)); }
      if (q.goal.what === 'noise') { const no = !act(t, { do: 'noise' }); act(t, { do: 'torch' }); const c = town.coin; act(t, { do: 'noise' }); paid.push(no && town.coin - c === q.reward.coin); }
      if (q.goal.what === 'beacon') { act(t, { do: 'wait' }); const c = town.coin; act(t, { do: 'beacon' }); paid.push(town.coin - c === q.reward.coin && points() > vp); }
      if (q.goal.what === 'riddle') { const c = town.coin; act(t, { do: 'riddle', answer: C.riddles.find((r) => r.ask === K.view(t, 0).riddle.ask).answer }); paid.push(town.coin - c === q.reward.coin); }
    }
    check(`${q.cardCode} ${q.name}: taken, played, paid`, !held() && paid[paid.length - 1], `${q.reward.coin} coin${own ? ` and ${own} for the ring` : ''}`);
  }
  const t = table({ seed: 5 });
  act(t, { do: 'ask' }); check('the lord gives one task a day', !act(t, { do: 'ask' }) && t.seats[0].quests.offers.filter((o) => o.how === 'castle').length === 1, last(t));
  check('no computer player is dealt a castle card', !t.quests.computer.some((id) => C.quests.some((q) => q.id === id)));
}

/* ------------------------------------------------------------ a table without it */
{
  const ids = new Set(C.quests.map((q) => q.id)), run = (o) => { const t = table(o); for (let d = 0; d < 5; d++) tomorrow(t); return t; };
  const off = run({ castle: false }), t2 = table({ castle: undefined });
  check('a table without the castle refuses the move and keeps no trace of it', !act(t2, { do: 'torch' }) && !('castle' in t2) && !t2.seats[0].castle, last(t2));
  check('a table without the castle never holds a castle card', ![...off.quests.people, ...off.quests.computer, ...off.seats[0].quests.offers.map((o) => o.id)].some((id) => ids.has(id)));
  const deck = D.raw.castle; delete D.raw.castle; const bare = run({ castle: undefined }); D.raw.castle = deck;
  check('and plays exactly as it does with the castle\'s data taken away', JSON.stringify(bare) === JSON.stringify(run({ castle: undefined })));
  check('new games are set with it (world.castle.live)', S.live === true);
}
{
  const play = () => { const t = table({ seed: 9 }); act(t, { do: 'ask' }); act(t, { do: 'torch' }); for (const s of C.spots.filter((x) => x.hides).slice(0, 5)) act(t, { do: 'search', spot: s.id }); tomorrow(t); act(t, { do: 'wait' }); return JSON.stringify(t.seats[0]); };
  check('the same seed and the same moves make the same castle', play() === play());
}

/* ------------------------------------------------------------ the models */
{
  const nodes = (f) => { const b = readFileSync(join(ROOT, 'docs/world/models/castle', f)); return { mb: b.length / 1048576, names: new Set(JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString()).nodes.map((n) => n.name)) }; };
  const i = nodes('castle-interior.glb'), o = nodes('castle.glb');
  const want = [...C.rooms.filter((r) => !r.out).map((r) => `room_${r.id}`), ...Object.keys(S.with), ...S.hearths, 'ring', 'cup'], gone = want.filter((n) => !i.names.has(n));
  check('every room and loose piece is in the rooms\' model', !gone.length, gone.join(' ') || `${i.names.size} pieces, ${i.mb.toFixed(1)} MB`);
  const wo = ['beacon', 'torch_0', 'torch_1', 'pennant_0', 'pennant_1', 'pennant_2'].filter((n) => !o.names.has(n));
  check('the outside has its beacon, torches and pennants', !wo.length, wo.join(' ') || `${o.mb.toFixed(1)} MB`);
  const at = (l) => l.filter(([r]) => !C.rooms.some((x) => x.id === r));
  check('every spot, light and shaft is in a room there is', !C.spots.some((s) => !C.rooms.some((r) => r.id === s.room)) && !at(Object.entries(S.shafts)).length && !at(Object.entries(S.light.rooms)).length);
}

console.log(failed ? `\n${failed} FAILED` : '\nthe castle holds');
process.exit(failed ? 1 : 0);
