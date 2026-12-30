/**
 * Is the University and the Library sound to walk, and do their sums come out? (docs/js/college.js, data/college.json)
 *
 *   node tools/check-college.mjs
 *
 * The students and readers (docs/js/crowd.js) are in while it walks. Off for players until components.json world.college.live says otherwise; every room, door, ladder and spot reached on foot
 * from the gate, by the walker the page itself uses; every model a file under 2 MB; the six experiments' sums; every lesson told and credited.
 */
import { createRequire } from 'node:module';
import { readFileSync, statSync } from 'node:fs';
const need = createRequire(import.meta.url), at = (p) => new URL(`../${p}`, import.meta.url), json = (p) => JSON.parse(readFileSync(at(p), 'utf8'));
globalThis.window = globalThis; need('../docs/js/castle.js'); const Crowd = need('../docs/js/crowd.js') && globalThis.Crowd, College = need('../docs/js/college.js') && globalThis.College;
const C = json('data/college.json'), K = json('data/components.json'), B = json('data/buildings.json').buildings, R = json('data/commodities.json').commodities;
let bad = 0; const no = (t) => { bad++; console.log(`  not right: ${t}`); }, ok = (t) => console.log(`  ok: ${t}`), want = (v, t) => (v ? ok(t) : no(t));

globalThis.location = { search: '' };
const sw = K.world.college; want(College.on(sw) === !!sw.live, sw.live ? 'live for players' : 'switched off for players');
globalThis.location = { search: '?college=on' }; want(College.on({ live: false }), '?college=on shows it on one page');
globalThis.location = { search: '?college=off' }; want(!College.on({ live: true }), '?college=off shuts it on one page');
const M = K.buildingModel.heroes.models, REC = Object.entries(C.houses).map(([id, H]) => { const b = B.find((x) => x.id === id), i = b && M[b.hero] && M[b.hero].inside; want(b && b.hero === H.hero && i && i.kind === 'college' && i.house === id && `${i.enterAt}` === `${H.enterAt}` && i.doorZ === H.doorZ, `${id}: its record in buildings.json opens this house`); return b; }).filter(Boolean);
const goods = new Set(R.map((r) => r.id)); for (const b of REC) for (const c of b.cost || []) if (!goods.has(c.commodity)) no(`${b.id} costs ${c.commodity}, which is no commodity`);

globalThis.location = { search: '?crowd=off' }; want(!Crowd.on({ live: true }), `?crowd=off empties the rooms on one page (${C.crowd.live ? 'the people are there for players' : 'the people are switched off for players'})`); globalThis.location = { search: '' };
for (const [id, H] of Object.entries(C.houses)) {
  /* the students and readers stand where the rule puts them, and the rooms are walked with them in */
  const folk = Crowd.place(H, C), K2 = C.crowd.clear, planned = H.crowd.reduce((n, g) => n + g.people.length, 0), far = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
  want(folk.length === planned, `${id}: ${folk.length} of ${planned} people have a place`); want(JSON.stringify(folk) === JSON.stringify(Crowd.place(H, C)), `${id}: the same places every time`);
  for (const d of H.doors) for (const p of [d.outAt, d.inAt]) for (const f of folk) if (Math.abs(f.y - p[1]) < 1 && Math.hypot(f.x - p[0], f.z - p[2]) < K2.door) no(`${id}: somebody (${f.room}, ${f.do}) stands in the door ${d.id}`);
  folk.forEach((f, i) => folk.slice(i + 1).forEach((g) => { if (f.room === g.room && Math.abs(f.y - g.y) < 1 && far(f, g) < K2.each * Math.min(f.small, g.small) - 1e-6) no(`${id}: two people in one place (${f.room})`); }));
  for (const g of H.crowd) { if (!g.name || !g.lines || !g.lines.length) no(`${id}: the people at ${g.of || g.along} say nothing`); for (const p of g.people) if (!C.crowd.poses[p.do]) no(`${id}: no pose ${p.do}`); }
  const talk = Crowd.spots(folk, H, C), look = (c, x, m, deg, by) => { const at = by ? Crowd.aim(x, [c.x, c.y + 1.62, c.z], by) : x.at, e = [at[0] - c.x, at[1] - c.y - 1.62, at[2] - c.z], n = Math.hypot(...e); return { flat: Math.hypot(e[0], e[2]), e: e.map((v) => v / n), m: x.m || m, deg: x.deg || deg }; };
  /* looked straight at from the nearest place, the thing is what E is at, not the person beside it (docs/js/college.js reach) */
  const { cells } = Crowd.floor({ ...H, blocks: [...H.blocks, ...Crowd.blocks(folk, C)] }, C);
  for (const x of H.spots) {
    const c = cells.filter((s) => s.room === x.room && (x.y === undefined || Math.abs(s.y - x.y) < 1)).sort((a, b) => Math.hypot(a.x - x.at[0], a.z - x.at[2]) - Math.hypot(b.x - x.at[0], b.z - x.at[2])).find((s) => Math.hypot(s.x - x.at[0], s.z - x.at[2]) > 0.7); if (!c) continue;
    const L = look(c, x, C.reach.m, C.reach.deg), mine = L.flat / L.m; for (const t of talk) { if (t.room !== x.room || Math.abs(t.y - c.y) > 1) continue; const q = look(c, t, 0, 0, L.e), off = Math.acos(Math.min(1, q.e.reduce((s, v, i) => s + v * L.e[i], 0))) * 180 / Math.PI, wide = q.flat < 1.4 ? q.deg * 1.7 : q.deg; if (q.flat < q.m && off < wide && off / wide + q.flat / q.m < mine) no(`${id}: at ${x.id} you would talk to ${t.name} instead`); }
  }
  /* and somebody on a seat can be talked to without looking down (a small one on a cushion, you look down at) */
  for (const t of talk) if (t.tall[1] - t.y > 0.9 && !cells.some((s) => { if (s.room !== t.room || Math.abs(s.y - t.y) > 1) return false; const e = [t.at[0] - s.x, 0, t.at[2] - s.z], n = Math.hypot(e[0], e[2]); if (n > t.m || n < 0.5) return false; const q = look(s, t, 0, 0, e.map((v) => v / n)); return Math.acos(Math.min(1, (q.e[0] * e[0] + q.e[2] * e[2]) / n)) * 180 / Math.PI < (n < 1.4 ? t.deg * 1.7 : t.deg); })) no(`${id}: ${t.name} (${t.room}) can only be talked to looking down`);
  for (const t of talk) if (!cells.some((s) => s.room === t.room && Math.abs(s.y - t.y) < 1 && Math.hypot(s.x - t.at[0], s.z - t.at[2]) < t.m - 0.3)) no(`${id}: ${t.name} (${t.room}) cannot be come near`);
  const W = globalThis.Castle.walker({ rooms: H.rooms, step: C.step, zones: H.zones, blocks: [...H.blocks, ...Crowd.blocks(folk, C)], doors: H.doors }), start = H.rooms.find((r) => r.id === H.start), q0 = W.stand(H.enterAt[0], H.enterAt[1], 0, !!start.out);
  if (!q0) { no(`${id}: nowhere to stand at the gate`); continue; }
  const G = 0.15, key = (s) => `${s.room}|${Math.round(s.x / G)}|${Math.round(s.z / G)}|${Math.round(s.y)}`, seen = new Map(), go = [{ x: H.enterAt[0], z: H.enterAt[1], y: q0.y, out: !!start.out, room: H.start }]; seen.set(key(go[0]), go[0]);
  const add = (s) => { const k = key(s); if (!seen.has(k)) { seen.set(k, s); go.push(s); } }; let left = false;
  while (go.length && seen.size < 60000) {
    const a = go.pop();
    for (const [dx, dz] of [[G, 0], [-G, 0], [0, G], [0, -G]]) { const x = a.x + dx, z = a.z + dz, s = W.step({ ...a }, x, z, null); if (s.room === H.exit.room && x >= H.exit.rect[0] && x <= H.exit.rect[1] && z >= H.exit.rect[2] && z <= H.exit.rect[3]) { left = true; continue; } add({ x: s.x, y: s.y, z: s.z, out: !!s.out, room: s.room }); }
    for (const l of H.ladders) if (a.room === l.room && Math.abs(a.y - l.y) < 1 && Math.hypot(a.x - l.at[0], a.z - l.at[2]) < 1.6) { const q = W.stand(l.to[0], l.to[2], l.to[1], false, null); if (!q) no(`${id}: ladder ${l.id} ends in the air`); else add({ x: l.to[0], z: l.to[2], y: q.y, out: false, room: q.room || a.room }); }
  }
  const all = [...seen.values()]; want(left, `${id}: you can walk out again`);
  for (const r of H.rooms) want(all.some((s) => s.room === r.id), `${id}: ${r.name} (${all.filter((s) => s.room === r.id).length} places to stand)`);
  for (const l of H.ladders) want(all.some((s) => Math.abs(s.x - l.to[0]) < 0.3 && Math.abs(s.z - l.to[2]) < 0.3 && Math.abs(s.y - l.to[1]) < 0.3), `${id}: ladder ${l.id}`);
  for (const x of H.spots) { const near = Math.min(...all.filter((s) => s.room === x.room && (x.y === undefined || Math.abs(s.y - x.y) < 1)).map((s) => Math.hypot(s.x - x.at[0], s.z - x.at[2]))); if (!(near < (x.m || C.reach.m) - 0.15)) no(`${id}: ${x.id} is ${near.toFixed(2)} m from the nearest place to stand, and reaches ${x.m || C.reach.m}`); }
  ok(`${id}: ${H.spots.length} things to use, each looked for from where you can stand`);
  for (const f of [`docs/world/models/college/${H.model}.glb`, `docs/world/models/buildings/${H.hero}.glb`]) { const n = statSync(at(f)).size; want(n < (f.includes('/buildings/') ? 1e6 : 2e6), `${f} ${(n / 1e6).toFixed(2)} MB`); }
  for (const x of H.spots) if (x.do === 'words' ? !x.words : x.do === 'talk' ? !C.words[x.id] : false) no(`${id}: ${x.id} says nothing`);
}
const { bladder, mercury, bean, shadows, dice } = College.sums, near = (a, b, t) => Math.abs(a - b) <= t;
want(bladder(1) === 1 && near(bladder(0.5), 1.26, 0.01) && bladder(0.01) <= 2.1, 'the bladder: twice the room at half the push');
want(near(mercury(0).up, 0.76, 1e-9) && near(mercury(30).up, 0.76, 1e-9) && mercury(30).along > 0.87 && !mercury(40).full && mercury(41).full && mercury(50).up < 0.65, 'the mercury: one height however it leans, full past 40 degrees');
{ const rnd = dice(1), n = 20000, s = new Array(11).fill(0); for (let i = 0; i < n; i++) s[bean(10, rnd).slot]++; const p = [1, 10, 45, 120, 210, 252, 210, 120, 45, 10, 1].map((x) => (x / 1024) * n); const chi = s.reduce((a, x, i) => a + (x - p[i]) ** 2 / p[i], 0); want(chi < 23.2, `the beans: 20,000 fall as the sum says (chi-squared ${chi.toFixed(1)}, under 23.2)`); }
{ const f = shadows(20, 0, 0.12), n = shadows(0, 7.2, 1); want(f[0] === f[1] && n[0] === 0 && near(n[1], 0.126, 0.001) && near(360 / 7.2, 50, 1e-9), 'the two sticks: alike on flat ground; none and an eighth of a stick when the ground bends 7.2 degrees'); }
for (const l of C.lessons) if (!l.see || !l.term || !l.deeper || !l.credit) no(`lesson ${l.id} is not all told`); ok(`${C.lessons.length} lessons, each with what you see, its name, the reason and its source`);
if (/[\u2013\u2014]/.test(JSON.stringify([C.words, C.lessons, C.houses]))) no('a dash in the words a player reads');
console.log(bad ? `\n${bad} not right` : '\nAll sound'); process.exit(bad ? 1 : 0);
