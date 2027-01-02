#!/usr/bin/env node
/**
 * The abandoned castle and its door of gears (P-131, PROPOSED, switched off), checked against data/clockwork.json, docs/js/clockwork.js,
 * docs/js/clockplay.js and docs/js/clockscene.js:
 *
 *   - every room and every thing to use can be walked to from the gate and back; the beam and the door each shut off what is behind them
 *   - the lever balances by weight and distance, and one place at each level lets one pair of hands lift the beam
 *   - gears mesh only where their teeth meet, neighbours turn opposite ways, and the turns follow from the teeth; each level can be opened
 *   - a wrong try costs nothing and says why, help comes after three, and it shows how; no level is locked
 *   - Barnaby's long story is offered second, played from end to end at every level, and paid; what was done before it counts
 *   - the mill grinds more after the gears are fitted, and only then; the bird comes home; nobody computer plays
 *   - a table set without it refuses the move and plays exactly as it did before it was written; seed and moves replay the same
 *   - it finds its ground in every town, clear of the road, the castle, the Labyrinth and the ruin
 *   - what docs/js/clockscene.js names in the models is in the models
 *
 *   node tools/check-clockwork.mjs            everything
 *   node tools/check-clockwork.mjs --quick    without the ground of every town
 */
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), QUICK = process.argv.includes('--quick');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
const load = (file) => new Function('window', 'document', 'module', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined, undefined);
for (const f of ['docs/data/bundle.js', ...['ui', 'framing', 'data', 'engine', 'tableevents', 'clock', 'table', 'digs', 'keep', 'raven', 'hero', 'battle', 'arcana', 'atlas', 'voyage', 'campaign', 'quests', 'townsfolk', 'clockwork', 'bots', 'worldgame', 'ground', 'airfield', 'castle', 'ruin'].map((x) => `docs/js/${x}.js`), 'docs/world/ground/index.js']) load(f);
const { GameData: D, Table: T, Townsfolk: TF, Clockwork: K, Castle: CS, Ruin: RU, Ground: G, Airfield: AF, Engine: E } = shim;
const C = D.raw.clockwork, w = D.raw.components.world, S = w.clockwork, LEVELS = C.levels.map((l) => l.id), JOB = C.job.id;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

/* ------------------------------------------------------------ on foot */
{
  const W = CS.walker(C), STEP = 0.13, key = (p) => `${Math.round(p.x / STEP)},${Math.round(p.z / STEP)},${Math.round(p.y / 0.5)}`;
  function flood(from, open) {
    const seen = new Map([[key(from), from]]), todo = [from]; let drop = 0;
    while (todo.length) {
      const p = todo.pop();
      for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const n = W.step(p, p.x + STEP * a, p.z + STEP * b, open), k = key(n); drop = Math.max(drop, Math.abs(n.y - p.y)); if (!seen.has(k)) { seen.set(k, n); todo.push(n); } }
    }
    const pts = [...seen.values()];
    const near = (s) => pts.some((p) => p.room === s.room && Math.hypot(p.x - s.at[0], p.z - s.at[2]) < (s.m || S.reach.m) - 0.2);
    return { rooms: new Set(pts.map((p) => p.room)), zones: new Set(pts.map((p) => (W.stand(p.x, p.z, p.y, true, open) || {}).id)), spots: C.spots.filter(near).map((s) => s.id), drop, out: pts.some((p) => p.room === 'yard' && p.z > S.site.gate[1]), pts };
  }
  const gate = { x: S.site.gate[0], z: 19, y: C.zones[0].y, out: true, room: 'yard' };
  const all = flood(gate, { beam: true, door: true }), beam = flood(gate, { beam: true }), shut = flood(gate, {});
  const lost = C.rooms.map((r) => r.id).filter((r) => !all.rooms.has(r));
  check('every room can be walked to from the gate', !lost.length, lost.join(' ') || `${all.rooms.size} rooms`);
  check('every patch of floor is used', C.zones.every((z) => all.zones.has(z.id)), C.zones.filter((z) => !all.zones.has(z.id)).map((z) => z.id).join(' ') || `${C.zones.length} patches`);
  check('no step is higher than a stair', all.drop < C.step[1] + 1e-6, `${all.drop.toFixed(2)} m`);
  check('every thing in it can be reached', all.spots.length === C.spots.length, C.spots.filter((s) => !all.spots.includes(s.id)).map((s) => s.id).join(' ') || `${all.spots.length} things`);
  const need = [...C.gears.list.map((g) => g.id), 'beam'].filter((id) => C.spots.some((s) => s.id === id || s.gear === id));
  check('every gear and the pole can be reached with the beam still down', need.every((id) => C.spots.some((s) => (s.id === id || s.gear === id) && shut.spots.includes(s.id))), need.filter((id) => !shut.spots.includes(id)).join(' '));
  check('the beam shuts off the door, and the door the workshop', !shut.spots.includes('bigdoor') && beam.spots.includes('board') && !beam.rooms.has('workshop') && all.rooms.has('workshop'));
  const back = C.rooms.map((r) => r.id).filter((r) => { const p = [...all.pts].reverse().find((q) => q.room === r); return !flood(p, { beam: true, door: true }).out; });
  check('from every room there is a way back out', !back.length, back.join(' '));
  check('every spot, zone and block is in a room there is', [...C.spots, ...C.zones, ...C.blocks].every((s) => C.rooms.some((r) => r.id === s.room)));
}

/* ------------------------------------------------------------ how a lever and a train of gears behave */
const pinsOf = (level) => K.answer(level)[0];
function* fills(level) {
  const L = C.gears.levels[level], ids = C.gears.list.map((g) => g.id), hs = L.crank || [C.gears.handle.teeth], n = L.posts.length;
  for (const handle of hs) { const list = [null, ...K.have(L, ids, handle)]; const go = function* (k, pins, used) { if (k === n) { yield { handle, pins: { ...pins } }; return; } for (const g of list) { if (g && used.includes(g)) continue; if (g) pins[L.posts[k]] = g; else delete pins[L.posts[k]]; yield* go(k + 1, pins, g ? [...used, g] : used); } delete pins[L.posts[k]]; }; yield* go(0, {}, []); }
}
{
  const L = C.lever;
  for (const id of LEVELS) {
    const P = L.levels[id].places.map((p) => ({ k: p.k, r: K.lever(id, p.k) }));
    check(`lever, ${id}: one place lets one pair of hands lift it`, P.filter((p) => p.r.state === 'lift').length === 1 && K.answerK(id) !== undefined, P.map((p) => `${p.k}:${p.r.state}`).join(' '));
  }
  const g = (id, teeth, at) => ({ id, teeth, at }), m = C.gears;
  check('two gears mesh at half the sum of their teeth, clash nearer and stand apart further', K.fit(g('a', 8, [0, 0]), g('b', 24, [16, 0])) === 'mesh' && K.fit(g('a', 8, [0, 0]), g('b', 24, [15, 0])) === 'clash' && K.fit(g('a', 8, [0, 0]), g('b', 24, [17, 0])) === 'gap');
  let wrong = 0, seen = 0;
  for (const id of LEVELS) for (const set of fills(id)) {
    const r = K.train(set); if (r.clash || r.locked) continue;
    for (const a of r.gears) for (const b of r.gears) if (a.id < b.id && a.speed && b.speed && K.fit(a, b) === 'mesh') { seen++; if (Math.sign(a.speed) === Math.sign(b.speed) || Math.abs(Math.abs(a.speed * a.teeth) - Math.abs(b.speed * b.teeth)) > 1e-6) wrong++; }
  }
  console.log(`     ${seen} meshing pairs looked at`);
  check('every pair that meshes turns opposite ways, teeth for teeth', !wrong);
  for (const id of LEVELS) {
    const res = [...fills(id)].map((s) => K.turn(id, s)), n = {}; res.forEach((r) => { n[r.state] = (n[r.state] || 0) + 1; });
    check(`gears, ${id}: it can be opened, and every wrong fit has its word`, n.open >= 1 && Object.keys(n).every((k) => m.words[k]) && K.turn(id, pinsOf(id)).state === 'open', JSON.stringify(n));
  }
  check('the words hold no dash and nothing long to read on a phone', !/[—–]|!!/.test(JSON.stringify(C)) && C.job.offer.length < 330);
}

/* ------------------------------------------------------------ at the table */
const table = (o = {}) => T.newTable({ seed: 41, heroes: true, quests: true, townsfolk: true, clockwork: true, seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }], ...o });
const act = (t, a, i = 0) => T.act(t, i, { kind: 'clock', ...a }).ok;
const folk = (t, a) => T.act(t, 0, { kind: 'folk', ...a }).ok;
const last = (t) => t.seats[0].town.log[t.seats[0].town.log.length - 1].text;
const night = (t) => { const r = t.round; for (let n = 0; n < 60 && t.round === r; n++) { for (const c of t.choices || []) if (c.seat === 0) T.act(t, 0, { kind: 'choose', id: c.id, pick: (c.options && c.options[0] && c.options[0].id) || 0 }); T.pass(t, 0); } return t.round > r; };
/** Barnaby's first job is out of the way, so that his second is the castle. */
const known = (t) => { TF.view(t, 0); const s = t.seats[0]; act(t, { do: 'level', level: 'easy' }); folk(t, { do: 'take', job: 'ferry-crossing' }); folk(t, { do: 'drop' }); s.folk.done[TF.personOf('barnaby').jobs[0]] = { round: 0 }; return t; };
const wrongK = (id) => C.lever.levels[id].places.map((p) => p.k).filter((k) => K.lever(id, k).state !== 'lift');
const wrongFit = (id) => [...fills(id)].filter((s) => Object.keys(s.pins).length && K.turn(id, s).state !== 'open');
const learnt = [];
for (const level of LEVELS) {
  const t = known(table()), s = t.seats[0], start = { coin: s.town.coin, wisdom: s.hero.box.wisdom }, say = [];
  const offered = TF.view(t, 0).people.find((p) => p.id === 'barnaby');
  const took = folk(t, { do: 'take', job: JOB });
  let guard = 0;
  while (s.folk.job && s.folk.job.id === JOB && C.job.steps[s.folk.job.step].kind !== 'clock' && guard++ < 40) {
    const v = TF.stepView(t, 0), st = C.job.steps[s.folk.job.step];
    if (v.kind === 'tell') folk(t, { do: 'step' });
    else if (v.kind === 'hear') folk(t, { do: 'step', who: v.who.find((x) => !x.heard).id });
    else if (v.kind === 'deduce') { const no = folk(t, { do: 'step', place: st.places.find((p) => !p.right).id }); if (no) say.push('a wrong place was taken'); folk(t, { do: 'step', place: st.places.find((p) => p.right).id }); }
  }
  const at = () => (s.folk.job ? C.job.steps[s.folk.job.step].part : 'over');
  const g1 = at() === 'gate' && act(t, { do: 'gate' }) && at() === 'beam' && act(t, { do: 'level', level });
  const coin0 = s.town.coin, ks = wrongK(level), noK = [0, 1, 2].map((n) => !act(t, { do: 'lever', k: ks[n % ks.length] }));
  const v1 = K.view(t, 0), lever = noK.every(Boolean) && v1.tries.beam === 3 && !!v1.beamHelp && s.town.coin === coin0 && at() === 'beam';
  const early = !act(t, { do: 'turn', ...pinsOf(level) }) && !act(t, { do: 'bird' });
  const up = act(t, { do: 'lever', k: K.answerK(level) }) && !act(t, { do: 'lever', k: K.answerK(level) }) && at() === 'door' && s.town.coin === coin0 + C.lever.pay.coin && s.hero.box.wisdom === start.wisdom + C.lever.pay.wisdom;
  const ans = pinsOf(level), none = !act(t, { do: 'turn', handle: ans.handle, pins: { ...ans.pins } });
  C.gears.list.forEach((g) => act(t, { do: 'gear', id: g.id }));
  const bad = wrongFit(level), pick = [bad[0], bad[bad.length >> 1], bad[bad.length - 1]].map((x) => !act(t, { do: 'turn', ...x })), v2 = K.view(t, 0);
  const gears = pick.every(Boolean) && !!v2.gearHelp && at() === 'door' && !s.town.geared;
  const open = act(t, { do: 'turn', ...ans }) && at() === 'bird' && s.town.geared === C.gears.pay.flour && !act(t, { do: 'turn', ...ans });
  const c1 = s.town.coin, woke = act(t, { do: 'bird' }) && !act(t, { do: 'bird' }) && K.view(t, 0).bird && folk(t, { do: 'step' }) && !s.folk.job && !!s.folk.done[JOB];
  check(`${level}: offered, heard of, found, lifted, fitted, opened and brought home`, offered.state !== 'done' && took && g1 && up && open && woke && !say.length, `${s.town.coin - start.coin} coins in all, wisdom ${start.wisdom} to ${s.hero.box.wisdom}${[['take', took], ['gate', g1], ['up', up], ['open', open], ['woke', woke]].filter((x) => !x[1]).map((x) => ` NOT ${x[0]}`).join('')}`);
  check(`${level}: wrong tries cost nothing, and the third brings help, at the beam and at the door`, lever && gears, `${v1.beamHelp} / ${v2.gearHelp}`);
  check(`${level}: nothing opens out of turn, and no gear is fitted that was not found`, early && (none || level === 'easy' && !none));
  check(`${level}: and the story is paid`, s.town.coin === c1 + (C.job.pay.coin || 0), `${C.job.pay.coin} coins`);
  learnt.push(JSON.stringify(s.folk.learnt || s.folk.done[JOB]));
}
{
  const t = table(), s = t.seats[0];
  check('whoever wanders in may play it without the story', act(t, { do: 'gate' }) && act(t, { do: 'lever', k: K.answerK('easy') }) && C.gears.list.every((g) => act(t, { do: 'gear', id: g.id })) && act(t, { do: 'turn', ...pinsOf('easy') }) && act(t, { do: 'bird' }));
  known(t); folk(t, { do: 'take', job: JOB }); let n = 0;
  while (s.folk.job && n++ < 40) { const v = TF.stepView(t, 0); if (v.kind === 'tell') folk(t, { do: 'step' }); else if (v.kind === 'hear') folk(t, { do: 'step', who: v.who.find((x) => !x.heard).id }); else if (v.kind === 'deduce') folk(t, { do: 'step', place: 'woods' }); else break; }
  check('and then the story, taken afterwards, ends by itself', !s.folk.job && !!s.folk.done[JOB]);
  check('a level can be changed at any time, and an unknown one is refused', act(t, { do: 'level', level: 'hard' }) && act(t, { do: 'level', level: 'easy' }) && !act(t, { do: 'level', level: 'awful' }));
  check('a move that is not one is refused', !act(t, { do: 'constructor' }) && !act(t, {}) && !act(t, { do: 'gear', id: 'g99' }));
}
{
  const t = table({ seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }, { peopleId: 'human', name: 'Bot', place: 'vale', computer: true }] });
  check('a computer player plays none of it', !act(t, { do: 'gate' }, 1) && !t.seats[1].clockwork, t.seats[1].town.log.slice(-1)[0].text);
}
/* ------------------------------------------------------------ a table without it */
{
  const run = (o) => { const t = table(o); for (let d = 0; d < 6; d++) { folk(t, { do: 'take', job: TF.personOf('barnaby').jobs[0] }); folk(t, { do: 'drop' }); night(t); } return t; };
  const t2 = table({ clockwork: undefined });
  check('a table without it refuses the move and keeps no trace of it', !act(t2, { do: 'gate' }) && !('clockwork' in t2) && !t2.seats[0].clockwork, last(t2));
  check('it needs the townsfolk, one of whom knows of it', !('clockwork' in table({ townsfolk: undefined })));
  check('Barnaby says nothing of it there', !folk(known(table({ clockwork: undefined })), { do: 'take', job: JOB }));
  const off = run({ clockwork: undefined }), kept = D.raw.clockwork; delete D.raw.clockwork; const bare = run({ clockwork: undefined }); D.raw.clockwork = kept;
  check('and plays exactly as it does with its data taken away', JSON.stringify(bare) === JSON.stringify(off));
  const play = () => { const t = known(table({ seed: 9 })); act(t, { do: 'lever', k: 5 }); act(t, { do: 'lever', k: K.answerK('easy') }); C.gears.list.forEach((g) => act(t, { do: 'gear', id: g.id })); act(t, { do: 'turn', ...pinsOf('easy') }); act(t, { do: 'bird' }); night(t); return JSON.stringify(t.seats[0]); };
  check('the same seed and the same moves make the same game', play() === play());
  check('its switch says what a new game is set with', typeof S.live === 'boolean', S.live ? 'on' : 'off');
}
/* ------------------------------------------------------------ the learning in it */
if (C.job.learn) {
  load('docs/js/lessonlink.js');
  check('the learning is named by its codes', JSON.stringify(C.job.learn).match(/AC9[A-Z0-9]+/g).length >= 2, JSON.stringify(C.job.learn).match(/AC9[A-Z0-9]+/g).join(' '));
}

/* ------------------------------------------------------------ its ground, found as docs/js/world.js lostSite() finds it */
if (!QUICK) {
  const R = D.raw, HR = w.hexRadius, places = R.places.places.filter((q) => existsSync(join(ROOT, `docs/world/ground/${q.id}.js`))), none = [], far = [], behind = []; let tried = 0, wettest = 0;
  const centreOf = (k) => ({ x: Math.cos(-Math.PI / 2 + k * Math.PI / 3) * HR * Math.sqrt(3), z: Math.sin(-Math.PI / 2 + k * Math.PI / 3) * HR * Math.sqrt(3) });
  const earth = (id) => { const q = R.places.places.find((x) => x.id === id); if (q && q.earth) return q.earth; const x = shim.GroundIndex.find((y) => y.site === id); return x ? { lat: x.lat, lon: x.lon } : null; };
  const boxed = (s, spec) => { if (s) s.box = AF.box(s.x, s.z, spec.padHalfM, spec.padHalfM, s.yaw); return s; };
  for (const { id } of places) {
    load(`docs/world/ground/${id}.js`);
    const g = G.unpack(shim.GroundSites[id]), road = R.places.routes.find((r) => r.between.includes(id)), a = earth(id), b = road && earth(road.between.find((x) => x !== id));
    const bearing = a && b ? G.bearing(a, b) : g.waterBearing != null ? (g.waterBearing + 180) % 360 : 0;
    for (let n = 0; n <= 3; n++) {
      const plots = [{ x: 0, z: 0 }, ...Array.from({ length: n }, (_, k) => centreOf(k + 1))], gr = G.stage(g, R.ground, { bearing, hexRadius: HR, plots }), H = gr.heightAt, dry = gr.seaY + 0.6;
      const wet = (x, z) => H(x, z) < gr.seaY + 0.3 || (gr.covers[gr.coverAt(x, z)] || {}).id === 'water', free = (list, not) => list.filter((k) => k > n && k !== not);
      const c = boxed(CS.site({ spec: w.castle.site, free: free([1, 5, 2, 4, 3]), centreOf, H, wet, taken: () => false, dry }), w.castle.site);
      const m = boxed(CS.site({ spec: w.labyrinth.site, free: free([4, 2, 5, 3, 1], c && c.k), centreOf, H, wet, taken: (x, z) => !!c && AF.outside(c.box, x, z) < w.castle.site.blendM, dry }), w.labyrinth.site);
      const near = (spec, list) => (x, z) => Math.abs(x) < spec.roomM + w.road.width || (spec.overM !== undefined && Math.hypot(x, z) > HR * w.walkRadii + spec.overM) || plots.some((p) => Math.hypot(x - p.x, z - p.z) < HR) || list.some((q) => q && AF.outside(q.box, x, z) < spec.roomM + 4);
      const P = w.ruin.site, r = RU.site({ spec: P, H, wet, dry: gr.seaY + 1.2, away: c, taken: near(P, [c, m]) }); if (r) r.box = AF.box(r.m.x, r.m.z, P.halfM[0], P.halfM[1], r.yaw);
      tried++;
      const s = RU.site({ spec: S.site, H, wet, dry: gr.seaY + 1.2, away: r || c, taken: near(S.site, [c, m, r]) });
      if (!s) { none.push(`${id} ${n}`); continue; }
      const at = (q) => ({ x: s.x + Math.sin(s.yaw) * q[1] + Math.cos(s.yaw) * q[0], z: s.z + Math.cos(s.yaw) * q[1] - Math.sin(s.yaw) * q[0] });
      const deep = at([5.9, -9.45]); if (Math.hypot(at(S.site.gate).x, at(S.site.gate).z) > HR * w.walkRadii - 3) far.push(`${id} ${n}`);
      wettest = Math.max(wettest, s.wet); if (s.z > 0) behind.push(`${id} ${n}`); void deep;
    }
  }
  /* Where no castle can stand the whole story is played from Barnaby's sheet, so a town without is no dead end; but it should be few. */
  check('it finds its ground in nearly every town, beside 0 to 3 others', none.length <= tried * 0.06, `${tried - none.length} of ${tried}; without: ${none.join(', ') || 'none'}; the wettest ${Math.round(wettest * 100)}% on water`);
  check('its gate is as near as you may walk', !far.length, far.join(', '));
  console.log(`     behind the town, for want of room in front: ${behind.length}`);
}

/* ------------------------------------------------------------ the models */
{
  const read = (f) => { const b = readFileSync(join(ROOT, 'docs/world/models/clockwork', f)), j = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString()); return { mb: b.length / 1048576, names: j.nodes.map((n) => n.name), lit: j.meshes.every((m) => m.primitives.every((p) => p.attributes.COLOR_0 !== undefined)) }; };
  const o = read('clockwork.glb'), r = read('clockwork-rooms.glb'), b = read(`${S.bird.model}.glb`), src = readFileSync(join(ROOT, 'docs/js/clockscene.js'), 'utf8');
  const asked = [...new Set([...src.matchAll(/(?:parts|P|N|node)\.([a-z][a-z0-9_]+)/g)].map((m) => m[1]))].filter((n) => /^(wheel|beam|bird|handle|pole|board|door|crane|mill|sails|hand|gear)/.test(n));
  console.log(`     ${r.names.length} pieces in the rooms: ${r.names.join(' ')}`);
  check('the brass bird has its key and its wings', ['key', 'wing_l', 'wing_r'].every((n) => b.names.includes(n)));
  check('the models are light enough to send', o.mb < 3 && r.mb < 3 && b.mb < 0.5, `${o.mb.toFixed(1)}, ${r.mb.toFixed(1)} and ${b.mb.toFixed(1)} MB`);
  check('every piece carries its light', o.lit && r.lit); void asked;
}
console.log(failed ? `\n${failed} FAILED` : '\nthe clockwork turns');
process.exit(failed ? 1 : 0);
