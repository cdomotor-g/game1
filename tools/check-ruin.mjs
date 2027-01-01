#!/usr/bin/env node
/**
 * The ruined castle by the road (P-128, PROPOSED), checked against data/ruin.json, docs/js/raven.js and docs/js/ruin.js:
 *
 *   - every room, and every thing to use, can be walked to from the gate arch and back, with the game's own walker;
 *     before the loose stones are down only the space behind them is out of reach
 *   - every move does what it says, once, and every refusal says why and costs nothing
 *   - the quest is offered, taken, played and paid, and never to a computer player
 *   - a table set without it refuses the move, never holds its card, and plays exactly as it did before it was written
 *   - a game kept as seed and moves replays to the same ruin
 *   - it finds its hill in every town, clear of the road, the castle and the Labyrinth
 *   - what docs/js/ruin.js names in the models is in the models
 *
 *   node tools/check-ruin.mjs
 */
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
const load = (file) => new Function('window', 'document', 'module', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined, undefined);
for (const f of ['docs/data/bundle.js', ...['ui', 'framing', 'data', 'engine', 'tableevents', 'clock', 'table', 'digs', 'keep', 'raven', 'hero', 'battle', 'arcana', 'atlas', 'voyage', 'campaign', 'quests', 'bots', 'worldgame', 'ground', 'airfield', 'castle', 'ruin'].map((x) => `docs/js/${x}.js`), 'docs/world/ground/index.js']) load(f);
const { GameData: D, Table: T, Raven: V, Castle: CS, Ruin: RU, Ground: G, Airfield: AF } = shim;
const C = D.raw.ruin, w = D.raw.components.world, S = w.ruin;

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
  const all = flood(gate, { stones: true }), shut = flood(gate, {});
  const lost = C.rooms.map((r) => r.id).filter((r) => !all.rooms.has(r));
  check('every room can be walked to from the gate arch', !lost.length, lost.join(' ') || `${all.rooms.size} rooms`);
  check('every patch of floor is used', C.zones.every((z) => all.zones.has(z.id)), C.zones.filter((z) => !all.zones.has(z.id)).map((z) => z.id).join(' ') || `${C.zones.length} patches`);
  check('no step is higher than a stair', all.drop < C.step[1] + 1e-6, `${all.drop.toFixed(2)} m`);
  check('every thing in it can be reached', all.spots.length === C.spots.length, C.spots.filter((s) => !all.spots.includes(s.id)).map((s) => s.id).join(' ') || `${all.spots.length} things`);
  check('before the stones are down only the space behind them is shut', !shut.zones.has('niche') && C.zones.every((z) => z.id === 'niche' || shut.zones.has(z.id)));
  const back = C.rooms.map((r) => r.id).filter((r) => { const p = [...all.pts].reverse().find((q) => q.room === r); return !flood(p, { stones: true }).out; });
  check('from every room there is a way back out', !back.length, back.join(' '));
  check('every spot and zone is in a room there is', [...C.spots, ...C.zones, ...C.blocks].every((s) => C.rooms.some((r) => r.id === s.room)));
}

/* ------------------------------------------------------------ at the table */
const table = (o = {}) => T.newTable({ seed: 41, heroes: true, quests: true, castle: true, ruin: true, seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }], ...o });
const act = (t, a) => { const n = t.seats[0].town.log.length; T.act(t, 0, { kind: 'ruin', ...a }); return !t.seats[0].town.log.slice(n).some((l) => l.kind === 'bad'); };
const last = (t) => t.seats[0].town.log[t.seats[0].town.log.length - 1].text;
const tomorrow = (t) => { const r = t.round; for (let n = 0; n < 60 && !(t.round > r && t.phase === 'actions'); n++) { if (t.phase === 'actions') T.pass(t, 0); } return t.round > r; };
const F = C.find, quest = C.quests[0];
{
  const t = table(), s = t.seats[0], coin0 = s.town.coin;
  check('the ruin is on this table', t.ruin === true);
  check('without the clue the raven is only a bird, the chest is not seen, and there is no letter', !act(t, { do: 'stones' }) && !act(t, { do: 'chest' }) && !act(t, { do: 'give' }) && !act(t, { do: 'dance' }) && !act(t, { do: 'constructor' }), last(t));
  check('a refusal costs nothing and finds nothing', s.town.coin === coin0 && !V.view(t, 0).stones && !V.view(t, 0).chest);
  check('the banner tells of the raven, as often as it is read', act(t, { do: 'banner' }) && act(t, { do: 'banner' }) && V.view(t, 0).banner, last(t));
  check('then the stones come down, once', act(t, { do: 'stones' }) && !act(t, { do: 'stones' }) && V.view(t, 0).stones);
  check('the chest pays once and holds the second piece of the map and a letter', act(t, { do: 'chest' }) && s.town.coin === coin0 + F.coin && !act(t, { do: 'chest' }) && s.town.coin === coin0 + F.coin && V.view(t, 0).map === 2 && V.view(t, 0).carry);
  check('the lord pays for the letter, once', act(t, { do: 'give' }) && s.town.coin === coin0 + F.coin + F.givenCoin && !act(t, { do: 'give' }) && !V.view(t, 0).carry);
  check('what was found is still there another day', tomorrow(t) && V.view(t, 0).stones && V.view(t, 0).chest);
}
{
  const t = table({ seed: 77 }), s = t.seats[0]; let got = false;
  for (let day = 0; day < 25 && !got; day++) {
    T.act(t, 0, { kind: 'castle', do: 'ask' });
    if (s.quests.offers.some((x) => x.id === quest.id)) { T.act(t, 0, { kind: 'quest', do: 'accept', id: quest.id }); got = s.quests.held.some((h) => h.id === quest.id); } else tomorrow(t);
  }
  check(`${quest.cardCode} ${quest.name}: the lord offers it and it can be taken`, got, `day ${t.round}`);
  const c = s.town.coin; ['banner', 'stones', 'chest', 'give'].forEach((x) => act(t, { do: x }));
  check(`${quest.cardCode} ${quest.name}: played and paid`, !s.quests.held.some((h) => h.id === quest.id) && s.town.coin === c + F.coin + F.givenCoin + quest.reward.coin, `${quest.reward.coin} coin, ${F.coin} in the chest and ${F.givenCoin} for the letter`);
  check('no computer player is dealt its card', !t.quests.computer.some((id) => id === quest.id));
}
/* ------------------------------------------------------------ a table without it */
{
  const run = (o) => { const t = table(o); for (let d = 0; d < 6; d++) { T.act(t, 0, { kind: 'castle', do: 'ask' }); tomorrow(t); } return t; };
  const off = run({ ruin: undefined }), t2 = table({ ruin: undefined });
  check('a table without the ruin refuses the move and keeps no trace of it', !act(t2, { do: 'banner' }) && !('ruin' in t2) && !t2.seats[0].ruin, last(t2));
  check('it needs the castle, whose lord wants the letter', !('ruin' in table({ castle: undefined })));
  check('a table without the ruin never holds its card', ![...off.quests.people, ...off.quests.computer, ...off.seats[0].quests.offers.map((o) => o.id)].includes(quest.id));
  const kept = D.raw.ruin; delete D.raw.ruin; const bare = run({ ruin: undefined }); D.raw.ruin = kept;
  check('and plays exactly as it does with the ruin\'s data taken away', JSON.stringify(bare) === JSON.stringify(off));
  const play = () => { const t = table({ seed: 9 }); ['banner', 'stones', 'chest'].forEach((x) => act(t, { do: x })); tomorrow(t); act(t, { do: 'give' }); return JSON.stringify(t.seats[0]); };
  check('the same seed and the same moves make the same game', play() === play());
  check('its switch says what a new game is set with', typeof S.live === 'boolean', S.live ? 'on' : 'off');
}

/* ------------------------------------------------------------ its hill, found as docs/js/world.js ruinSite() finds it */
{
  const R = D.raw, HR = w.hexRadius, places = R.places.places.filter((q) => existsSync(join(ROOT, `docs/world/ground/${q.id}.js`))), none = [], far = [], lift = []; let tried = 0, wettest = 0; const wets = [];
  const centreOf = (k) => ({ x: Math.cos(-Math.PI / 2 + k * Math.PI / 3) * HR * Math.sqrt(3), z: Math.sin(-Math.PI / 2 + k * Math.PI / 3) * HR * Math.sqrt(3) });
  const earth = (id) => { const q = R.places.places.find((x) => x.id === id); if (q && q.earth) return q.earth; const x = shim.GroundIndex.find((y) => y.site === id); return x ? { lat: x.lat, lon: x.lon } : null; };
  for (const { id } of places) {
    load(`docs/world/ground/${id}.js`);
    const g = G.unpack(shim.GroundSites[id]), road = R.places.routes.find((r) => r.between.includes(id)), a = earth(id), b = road && earth(road.between.find((x) => x !== id));
    const bearing = a && b ? G.bearing(a, b) : g.waterBearing != null ? (g.waterBearing + 180) % 360 : 0;
    for (let n = 0; n <= 5; n++) {
      const plots = [{ x: 0, z: 0 }, ...Array.from({ length: n }, (_, k) => centreOf(k + 1))], gr = G.stage(g, R.ground, { bearing, hexRadius: HR, plots }), H = gr.heightAt, dry = gr.seaY + 0.6;
      const wet = (x, z) => H(x, z) < gr.seaY + 0.3 || (gr.covers[gr.coverAt(x, z)] || {}).id === 'water', free = (list, not) => list.filter((k) => k > n && k !== not);
      const c = CS.site({ spec: w.castle.site, free: free([1, 5, 2, 4, 3]), centreOf, H, wet, taken: () => false, dry }); if (c) c.box = AF.box(c.x, c.z, w.castle.site.padHalfM, w.castle.site.padHalfM, c.yaw);
      const m = CS.site({ spec: w.labyrinth.site, free: free([4, 2, 5, 3, 1], c && c.k), centreOf, H, wet, taken: (x, z) => !!c && AF.outside(c.box, x, z) < w.castle.site.blendM, dry }); if (m) m.box = AF.box(m.x, m.z, w.labyrinth.site.padHalfM, w.labyrinth.site.padHalfM, m.yaw);
      tried++;
      const s = RU.site({ spec: S.site, H, wet, dry: gr.seaY + 1.2, away: c, taken: (x, z) => Math.abs(x) < S.site.roomM + w.road.width || plots.some((p) => Math.hypot(x - p.x, z - p.z) < HR) || [c, m].some((q) => q && AF.outside(q.box, x, z) < S.site.roomM + 4) });
      if (!s) { none.push(`${id} ${n}`); continue; }
      const gx = s.x + Math.sin(s.yaw) * S.site.gate[1] + Math.cos(s.yaw) * S.site.gate[0], gz = s.z + Math.cos(s.yaw) * S.site.gate[1] - Math.sin(s.yaw) * S.site.gate[0];
      if (Math.hypot(gx, gz) > HR * w.walkRadii - 3) far.push(`${id} ${n}`); wettest = Math.max(wettest, s.wet); if (s.wet > 0.1 || s.way > 0.3) wets.push(`${id} ${n}: ${Math.round(s.wet * 100)}%, way ${Math.round(s.way * 100)}%`); lift.push(s.level - H(0, gz));
    }
  }
  check('it finds its hill in every town, beside 0 to 5 others', !none.length, none.length ? `${none.length} of ${tried} without: ${none.slice(0, 40).join(', ')}` : `${tried} tried, the wettest ${Math.round(wettest * 100)}% on water`);
  check('its gate is as near as you may walk', !far.length, far.join(', '));
  console.log(`     a tenth or more of its ground made from water, or its way in wet, at ${wets.length}: ${wets.join('; ')}`);
  lift.sort((a, b) => a - b); console.log(`     the hill stands ${lift[0].toFixed(1)} to ${lift[lift.length - 1].toFixed(1)} m over the road, ${lift[lift.length >> 1].toFixed(1)} in the middle; over 8 m in ${lift.filter((x) => x > 8).length}, under 0 in ${lift.filter((x) => x < 0).length}`);
}

/* ------------------------------------------------------------ the models */
{
  const read = (f) => { const b = readFileSync(join(ROOT, 'docs/world/models/ruin', f)), j = JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString()); return { mb: b.length / 1048576, names: j.nodes.map((n) => n.name), lit: j.meshes.every((m) => m.primitives.every((p) => 'TEXCOORD_1' in p.attributes)) }; };
  const o = read('ruin.glb'), r = read('ruin-rooms.glb'), gone = [...S.below, 'rooms'].filter((n) => !r.names.includes(n));
  check('every loose piece is in the rooms\' model', !gone.length, gone.join(' ') || `${r.names.length} pieces; ${o.mb.toFixed(1)} and ${r.mb.toFixed(1)} MB`);
  check('every piece carries its light', o.lit && r.lit);
}

console.log(failed ? `\n${failed} FAILED` : '\nthe ruin stands');
process.exit(failed ? 1 : 0);
