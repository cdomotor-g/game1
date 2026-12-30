#!/usr/bin/env node
/**
 * The Labyrinth (draft rule P-120, PROPOSED; in every new 3D game, ?labyrinth=off starts one without it), checked against data/labyrinth.json and
 * docs/js/labyrinth.js:
 *
 *   - every deal lays the whole deck: no room on top of another, no doorway on to nothing, the round chamber among
 *     the last few, and a way to it that is long and turns
 *   - a game's maze is the same every time that game is opened, and other games get other mazes
 *   - every room can be walked to from the gate and back, with the game's own walker, whatever stands in the way
 *   - the Minotaur's place in the round chamber is clear all round, and he has only one door to watch
 *   - no two rooms have the same painted bull, and there is dark between the torches
 *   - at home (P-125) the Minotaur takes up his own floor, there is a way round him, and the towns with no room for the
 *     gate are the ones data/labyrinth.json names, worked out again from the ground itself
 *   - every piece the script names is in the models, and it is off until somebody turns it on
 *   - the black-sailed ship moored nearby (world.labyrinth.ship) wears a registered model that has its pieces and marks, and is off when told
 *
 *   node tools/check-labyrinth.mjs [deals:300]
 */
import { existsSync, readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), shim = {}; shim.window = shim;
for (const f of ['digs', 'labyrinth']) new Function('window', 'module', `with (this) { ${readFileSync(join(ROOT, `docs/js/${f}.js`), 'utf8')} }`).call(shim, shim, undefined);
const L = shim.Labyrinth, D = JSON.parse(readFileSync(join(ROOT, 'data/labyrinth.json'), 'utf8')), W = JSON.parse(readFileSync(join(ROOT, 'data/components.json'), 'utf8')).world.labyrinth;
const deals = Number((process.argv.find((a) => a.startsWith('deals:')) || 'deals:300').slice(6)), GO = { n: [0, 1], s: [0, -1], e: [1, 0], w: [-1, 0] }, OTHER = { n: 's', s: 'n', e: 'w', w: 'e' };
let failed = 0; const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const all = Array.from({ length: deals }, (_, i) => L.deal(i + 1, D)), good = all.filter(Boolean), rooms = 1 + Object.values(D.deck).reduce((a, b) => a + b, 0);
const mid = (a) => [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)], span = (f) => { const v = good.map(f); return `${Math.min(...v)} to ${Math.max(...v)}, ${mid(v)} in the middle`; };

/* ------------------------------------------------------------ the deal */
check('every game is dealt a maze', good.length === deals, `${good.length} of ${deals}`);
check('of the whole deck', good.every((m) => m.cells.length === rooms), `${rooms} rooms`);
const lies = (m) => { const at = new Map(); for (const c of m.cells) { const b = c.kind === 'chamber' ? 1 : 0; for (let x = -b; x <= b; x++) for (let z = -b; z <= b; z++) { const k = `${c.x + x},${c.z + z}`; if (at.has(k)) return null; at.set(k, c.id); } } return at; };
check('no room lies on another', good.every(lies));
check('no doorway opens on to nothing or a wall', good.every((m) => { const at = lies(m); return m.cells.every((c) => c.open.every((s) => { if (c.id === 0 && s === 's') return true; const n = c.kind === 'chamber' ? 2 : 1, o = at.get(`${c.x + GO[s][0] * n},${c.z + GO[s][1] * n}`); return o !== undefined && m.cells[o].open.includes(OTHER[s]) && c.links[s] === o && m.cells[o].links[OTHER[s]] === c.id; })); }));
check('the round chamber is among the last few laid', good.every((m) => m.chamber >= rooms - D.deal.chamberAmongLast - 1));
check('the way to it is long', good.every((m) => m.way.length - 1 >= D.deal.wayMin), span((m) => m.way.length - 1));
check('and turns and turns again', good.every((m) => m.turns >= D.deal.turnsMin), `turns ${span((m) => m.turns)}`);
const plan = (m) => m.cells.map((c) => `${c.kind}${c.x},${c.z},${c.turn}`).join(' ');
check('a game opened again has the maze it had', good.slice(0, 40).every((m) => JSON.stringify(L.deal(m.seed, D)) === JSON.stringify(m)));
check('and every other game has another', new Set(good.map(plan)).size === good.length, `${good.length} different`);
check('no two rooms have the same painted bull', good.every((m) => { const b = m.cells.flatMap((c) => c.bulls).map((x) => `${x.pic}${x.flip}${x.paint}`); return new Set(b).size === b.length; }), `${good[0].cells.flatMap((c) => c.bulls).length} bulls`);
const lit = good.map((m) => m.cells.filter((c) => c.torch).length / rooms); check('there is dark between the torches', lit.every((x) => x > 0.15 && x < 0.65), `${Math.round(100 * Math.min(...lit))}% to ${Math.round(100 * Math.max(...lit))}% of rooms have one`);

/* ------------------------------------------------------------ on foot */
const step = 0.2; let missed = [], stuck = 0;
for (const m of good.slice(0, 60)) {
  const w = L.walker(m, D), from = { x: 0, y: w.floor(0, -0.4), z: -0.4, room: 0 }, key = (p) => `${Math.round(p.x / step)},${Math.round(p.z / step)}`, seen = new Set([key(from)]), todo = [from], been = new Set();
  while (todo.length) { const p = todo.pop(); been.add(p.room); for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const q = w.step(p, p.x + a * step, p.z + b * step), k = key(q); if (!seen.has(k)) { seen.add(k); todo.push(q); const r = w.step(q, p.x, p.z); if (Math.hypot(r.x - p.x, r.z - p.z) > 1e-6) stuck++; } } }
  if (been.size !== rooms) missed.push(m.seed);
}
check('every room can be walked to from the gate', !missed.length, missed.length ? `not in games ${missed.join(' ')}` : 'every room of 60 mazes');
check('and no step in cannot be stepped back', !stuck, `${stuck} one-way steps`);
const H = D.chamber; let clear = true;
for (const m of good.slice(0, 60)) { const w = L.walker(m, D), c = m.cells[m.chamber]; for (let a = 0; a < 24; a++) for (const r of [0, 0.8, 1.6, H.clearM]) { const x = H.stand[0] + r * Math.cos(a * Math.PI / 12), z = H.stand[2] + r * Math.sin(a * Math.PI / 12); if (Math.hypot(x - H.block[0], z - H.block[2]) < 1.6) continue; const [X, , Z] = w.world(c, x, z); if (w.floor(X, Z) === null) clear = false; } }
check('the Minotaur has room to stand and to fight', clear && Math.hypot(H.stand[0] - H.block[0], H.stand[2] - H.block[2]) > 1.24 + 1.2, `${H.clearM} m clear about him but for the stone block behind`);
check('and one door to watch', good.every((m) => m.cells[m.chamber].open.length === 1));

/* ------------------------------------------------------------ the Minotaur at home (P-125) */
const M = D.minotaur, round = good.slice(0, 60).map((m) => {
  const w = L.walker(m, D), c = m.cells[m.chamber], on = () => { const [X, , Z] = w.world(c, H.stand[0], H.stand[2]); return w.floor(X, Z) !== null; }, empty = on(); w.guest = M.bodyM;
  const him = on(), ring = Array.from({ length: 48 }, (_, k) => k * Math.PI / 24).filter((a) => { const r = M.bodyM + 0.45, [X, , Z] = w.world(c, H.stand[0] + r * Math.sin(a), H.stand[2] + r * Math.cos(a)); return w.floor(X, Z) !== null; }).length;
  w.guest = 0; return { empty, him, ring, back: on() };
});
check('at home, he takes up the floor he stands on, and you can walk all round him', round.every((r) => r.empty && !r.him && r.back && r.ring === 48), `${M.bodyM} m of it`);
check('his switch says what a new game is set with', typeof W.minotaur.live === 'boolean' && L.homeOn(W) === (W.live && W.minotaur.live), W.minotaur.live ? 'on' : 'off');
{
  /* the gate's place, found as docs/js/world.js mazeSite() finds it, at every place and beside every number of neighbours */
  const s = {}; s.window = s; s.localStorage = { getItem: () => null, setItem() {} };
  const load = (file) => new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(s, s, undefined);
  for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/ground.js', 'docs/js/castle.js', 'docs/js/airfield.js', 'docs/world/ground/index.js']) load(file);
  const R = s.GameData.raw, w = R.components.world, G = s.Ground, HR = w.hexRadius, places = R.places.places.filter((q) => existsSync(join(ROOT, `docs/world/ground/${q.id}.js`)));
  const centreOf = (k) => ({ x: Math.cos(-Math.PI / 2 + k * Math.PI / 3) * HR * Math.sqrt(3), z: Math.sin(-Math.PI / 2 + k * Math.PI / 3) * HR * Math.sqrt(3) });
  const earth = (id) => { const q = R.places.places.find((x) => x.id === id); if (q && q.earth) return q.earth; const x = s.GroundIndex.find((y) => y.site === id); return x ? { lat: x.lat, lon: x.lon } : null; };
  const wrong = [];
  for (const { id } of places) {
    load(`docs/world/ground/${id}.js`);
    const g = G.unpack(s.GroundSites[id]), road = R.places.routes.find((r) => r.between.includes(id)), a = earth(id), b = road && earth(road.between.find((x) => x !== id));
    const bearing = a && b ? G.bearing(a, b) : g.waterBearing != null ? (g.waterBearing + 180) % 360 : 0;
    for (const [name, keep] of [['castle', true], ['plain', false]]) for (let n = 0; n <= 5; n++) {
      const gr = G.stage(g, R.ground, { bearing, hexRadius: HR, plots: [{ x: 0, z: 0 }, ...Array.from({ length: n }, (_, k) => centreOf(k + 1))] }), at = gr.heightAt, dry = gr.seaY + 0.6;
      const wet = (x, z) => at(x, z) < gr.seaY + 0.3 || (gr.covers[gr.coverAt(x, z)] || {}).id === 'water', free = (list, not) => list.filter((k) => k > n && k !== not);
      const C = keep ? s.Castle.site({ spec: w.castle.site, free: free([1, 5, 2, 4, 3]), centreOf, H: at, wet, taken: () => false, dry }) : null, box = C && s.Airfield.box(C.x, C.z, w.castle.site.padHalfM, w.castle.site.padHalfM, C.yaw);
      const gate = s.Castle.site({ spec: w.labyrinth.site, free: free([4, 2, 5, 3, 1], C && C.k), centreOf, H: at, wet, taken: (x, z) => !!box && s.Airfield.outside(box, x, z) < w.castle.site.blendM, dry });
      const list = M.noGate[name][id] || M.noGate[name]['*'];
      if (!!gate === list.includes(n)) wrong.push(`${id} ${name} ${n}`);
    }
  }
  check('the towns with no room for the gate are the ones the rules know of', !wrong.length, wrong.length ? wrong.join(', ') : `${places.length} places, beside 0 to 5 others, with the castle and without`);
}

/* ------------------------------------------------------------ the models, and the switch */
const names = (f) => { const b = readFileSync(join(ROOT, 'docs/world/models/labyrinth', f)); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString('utf8')).nodes.map((n) => n.name); };
const p = names('pieces.glb'), g = names('gate.glb'), want = [...Object.keys(D.pieces).flatMap((k) => [`room_${k}`, `roof_${k}`]), 'torch', 'jars', 'jar', 'hay', 'stones'];
check('every piece is in the models', want.every((n) => p.includes(n)), want.filter((n) => !p.includes(n)).join(' ') || `${want.length} pieces`);
check('and the gate has its two doors and two torches', ['model', 'leaf_0', 'leaf_1', 'torch_0', 'torch_1'].every((n) => g.includes(n)));
const print = ['gate', ...Object.keys(D.pieces).map((k) => `room-${k}`)].map((id) => { const f = join(ROOT, 'docs/models/labyrinth', id); const r = JSON.parse(readFileSync(`${f}.report.json`, 'utf8')); return { id, r, tris: readFileSync(`${f}.stl`).readUInt32LE(80) }; });
check('every print is one sound piece', print.every(({ r, tris }) => r.ok && r.watertight && r.pieces === 1 && r.triangles === tris && r.overhangShare < 0.001), print.filter(({ r }) => !r.ok).map((x) => x.id).join(' ') || `${print.length} pieces`);
check('and the printed rooms fit together', Object.entries(D.pieces).every(([k, p]) => { const want = (p.cells || 1) * D.cellM * print[0].r.ownMmPerM, [w, d] = print.find((x) => x.id === `room-${k}`).r.sizeMm; return w === d && want - w > 0.1 && want - w < 0.4; }));
check('new games are set with it (world.labyrinth.live)', W.live === true);
const S = W.ship, hero = JSON.parse(readFileSync(join(ROOT, 'data/components.json'), 'utf8')).vehicleModel.heroes.models[S.look.hero], file = join(ROOT, 'docs/world/models/vehicles', `${S.look.hero}.glb`);
const ship = existsSync(file) ? (() => { const b = readFileSync(file); return JSON.parse(b.subarray(20, 20 + b.readUInt32LE(12)).toString('utf8')).nodes.map((n) => n.name); })() : [], need = hero ? [...hero.pieces, ...hero.marks, ...hero.sleep, hero.lid] : ['a model'];
check('the black-sailed ship wears a model that is there, with every piece and mark', need.every((n) => ship.includes(n)), need.filter((n) => !ship.includes(n)).join(' ') || `${need.length} names`);
check('and she lies there unless told not to', L.shipOn(W) === S.live && L.shipOn({ ship: { ...S, live: false } }) === false && L.shipOn({}) === false);
console.log(failed ? `\n${failed} FAILED` : '\nall good'); process.exit(failed ? 1 : 0);
