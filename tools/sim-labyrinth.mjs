#!/usr/bin/env node
/**
 * The Labyrinth and the thread (draft rule P-120, PROPOSED), played on the table by dice nobody loads:
 * a pile of square room tiles shuffled face down, the round chamber among its last few; a room a step, a
 * length of thread a room. Tiles are really laid on a grid, a door against a wall is shut, and a hero who
 * meets a dead end winds the thread back to the nearest door not tried.
 *
 *   node tools/sim-labyrinth.mjs [games:20000]
 *
 * It prints, for each size of pile: how far in the chamber lies, how many steps the day takes, how much thread finds it,
 * and what the same maze costs a hero who has none and rolls a d6 at every fork, in and out.
 */
const games = Number((process.argv.find((a) => a.startsWith('games:')) || 'games:20000').slice(6));
let s = 20261227; const rnd = () => { s = (s + 0x6D2B79F5) | 0; let x = Math.imul(s ^ (s >>> 15), 1 | s); x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x; return ((x ^ (x >>> 14)) >>> 0) / 4294967296; };
const pick = (a) => a[Math.floor(rnd() * a.length)], shuffle = (a) => { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
/* the 3D game's own shares of straight, corner, T and dead end (data/labyrinth.json) */
const OPEN = { straight: [0, 2], corner: [0, 1], tee: [0, 1, 3], dead: [0] }, SHARE = [['corner', 0.38], ['tee', 0.27], ['straight', 0.20], ['dead', 0.15]];
const GO = [[0, -1], [1, 0], [0, 1], [-1, 0]];
function pile(n, last) { const p = []; for (const [k, f] of SHARE) for (let i = 0; i < Math.round(f * (n - 1)); i++) p.push(k); while (p.length < n - 1) p.push('corner'); p.length = n - 1; shuffle(p); p.splice(n - 1 - Math.floor(rnd() * last), 0, 'chamber'); return p; }

/** One maze explored to its chamber. `lost`: chance a fork is missed; a miss is a step the wrong way and back, and a hurt. */
function game(n, last, lost = 0) {
  const p = pile(n, last), at = new Map(), key = (x, z) => `${x},${z}`;
  const first = { x: 0, z: 0, from: null, deep: 0, doors: [2], ways: 1 }; at.set('0,0', first);
  let here = first, steps = 0, thread = 0, hurt = 0, turned = 0;
  const roll = () => { while (lost && rnd() < lost) { hurt++; steps += 2; } };
  while (p.length) {
    const left = here.doors.filter((d) => !at.has(key(here.x + GO[d][0], here.z + GO[d][1])));
    if (!left.length) { if (!here.from) { return null; } here = here.from; steps++; turned = 1; continue; }
    const d = pick(left), x = here.x + GO[d][0], z = here.z + GO[d][1];
    /* the whole maze would be shut by this tile: it goes under the pile and another is drawn */
    const others = [...at.values()].some((c) => c.doors.some((q) => { const a = c.x + GO[q][0], b = c.z + GO[q][1]; return !at.has(key(a, b)) && !(a === x && b === z); }));
    let k = p.shift(), cell = null;
    for (let tries = 0; tries < 40 && !cell; tries++) {
      if (k === 'chamber') { cell = { chamber: true, doors: [] }; break; }
      const back = (d + 2) % 4, turn = pick(OPEN[k]), doors = OPEN[k].map((o) => (o - turn + back + 8) % 4).filter((q) => q !== back), out = doors.filter((q) => !at.has(key(x + GO[q][0], z + GO[q][1])));
      if (!out.length && !others) { p.push(k); if (p.every((q) => q === 'dead' || q === 'chamber') && k === 'dead') { k = 'corner'; continue; } k = p.shift(); continue; }
      cell = { doors, ways: doors.length + 1 };
    }
    if (!cell) return null;
    Object.assign(cell, { x, z, from: here, deep: here.deep + 1 }); at.set(key(x, z), cell); here = cell; steps++; thread = Math.max(thread, cell.deep);
    if (cell.chamber) break;
    if (cell.ways > 2) roll();
  }
  if (!here.chamber) return null;
  const inside = steps; let forks = 0; for (let c = here.from; c; c = c.from) if (c.ways > 2) { forks++; roll(); }
  return { rooms: at.size - 1, deep: here.deep, inside, day: steps + here.deep, thread, forks, hurt, turned };
}
const q = (a, f) => [...a].sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(f * a.length))], mean = (a) => a.reduce((x, y) => x + y, 0) / a.length;
console.log(`${games} mazes a row. The chamber is among the last 4 tiles.\n`);
console.log('tiles | rooms laid | rooms deep (half; nine in ten) | steps in and out | thread that finds him 6/8/10/12/14/16 lengths     | no thread, d6: hurts at 3+ / 4+');
for (const n of [9, 12, 15, 18, 22, 26]) {
  const run = (l) => { const r = []; for (let i = 0; i < games; i++) { const g = game(n, 4, l); if (g) r.push(g); } return r; };
  const a = run(0), b = run(1 / 3), c = run(1 / 2), t = a.map((g) => g.thread);
  console.log(`${String(n).padStart(5)} | ${mean(a.map((g) => g.rooms)).toFixed(1).padStart(10)} | ${String(q(a.map((g) => g.deep), 0.5)).padStart(12)}; ${String(q(a.map((g) => g.deep), 0.9)).padEnd(16)} | ${mean(a.map((g) => g.day)).toFixed(0).padStart(16)} | ${[6, 8, 10, 12, 14, 16].map((L) => `${Math.round((100 * t.filter((x) => x <= L).length) / t.length)}%`.padStart(5)).join(' ')}             | ${mean(b.map((g) => g.hurt)).toFixed(1)} (one in ten: ${q(b.map((g) => g.hurt), 0.9)}+) / ${mean(c.map((g) => g.hurt)).toFixed(1)} (${q(c.map((g) => g.hurt), 0.9)}+)   ${a.length === games ? '' : `[${games - a.length} not finished]`}`);
}
