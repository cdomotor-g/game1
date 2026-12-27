#!/usr/bin/env node
/*
 * The Labyrinth in the running 3D game with no browser (page.cjs), through the page's own keys (P-120, proposed):
 * up the gate's steps, in at the doors, the thread behind you, on to the round chamber, and out again.
 *
 *   xvfb-run -a node tools/nobrowser/labyrinth-proof.cjs <folder> [part:gate|walk|solid|off] [seed:7] [w:1280x800] [hour:night] [phone]
 *
 * gate: pictures of the gate in your own valley. walk: in on the W key alone, along the maze to the chamber and back to daylight.
 * solid: walked at from all round, its walls and its hill keep you out. off: ?labyrinth=off, no Labyrinth. The page is opened as a player has it.
 */
const { open } = require('./page.cjs'), fs = require('fs'), path = require('path');
const out = process.argv[2] || '/tmp/labyrinth-proof', args = process.argv.slice(3), opt = (k, d) => { const a = args.find((x) => x.startsWith(`${k}:`)); return a ? a.slice(k.length + 1) : d; };
const part = opt('part', 'walk'), seed = opt('seed', '7'), [w, h] = opt('w', '1280x800').split('x').map(Number), night = opt('hour', '') === 'night'; fs.mkdirSync(out, { recursive: true });
let bad = 0; const check = (n, ok, x) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${n}${x !== undefined ? ` - ${x}` : ''}`); if (!ok) bad++; };
(async () => {
  const p = await open(`?seed=${seed}&heroes=1${part === 'off' ? '&labyrinth=off' : '&stand=labyrinth'}${night ? '&hour=night' : ''}`, { w, h, store: { 'game1.world.tutorial': '{"on":false}', 'game1.world.detail': args.includes('phone') ? 'low' : 'normal', 'game1.world.weather': 'clear' } });
  const W = p.W, cur = () => W.World.current, $ = (s) => W.document.querySelector(s), end = () => { if (p.errs.length) { bad++; console.log('page errors:', p.errs.slice(0, 5)); } console.log(bad ? `${bad} bad` : 'all good'); process.exit(bad ? 1 : 0); };
  if (args.includes('why')) W.addEventListener('error', (e) => console.log('ERR', e.message, e.error && e.error.stack));
  for (let k = 0; k < 60 && !cur(); k++) await p.pump(1, 100);
  for (let k = 0; k < 20; k++) { if (cur().skipDice) cur().skipDice(); await p.pump(1, 40); }
  if ($('#p-close')) $('#p-close').click();
  const V = cur(), you = V.you, still = (n) => p.png(path.join(out, `${n}.png`));
  if (part === 'off') { await p.pump(20, 40); check('switched off, there is no labyrinth beside the village', !V.maze() && !V.mazeAt()); check('and the table is set without it', !V.table().labyrinth); end(); }
  for (let k = 0; k < 200 && !(V.maze() && V.maze().outside); k++) await p.pump(1, 60);
  const L = V.maze(), A = V.mazeAt(), C = V.castleAt(); check('the gate stands beside the village', !!L && L.outside && !!A, A && `hex ${A.k}, ${Math.hypot(A.x, A.z).toFixed(0)} m from the middle`); if (!L) end();
  check('in another hex than the castle', !C || C.k !== A.k, C ? `castle in ${C.k}` : 'no castle');
  for (let k = 0; k < 300 && !L.ready; k++) await p.pump(1, 50);
  check('and its rooms come when you are near', L.ready, JSON.stringify(L.state()));
  const M = L.matrix.clone(), out3 = (x, z) => new W.THREE.Vector3(x, 0, z).applyMatrix4(M), here = () => new W.THREE.Vector3(you.x, 0, you.z).applyMatrix4(M.clone().invert());
  const face = (tx, tz) => { const b = out3(tx, tz); you.yaw = Math.atan2(b.x - you.x, b.z - you.z); }, put = (x, z, tx, tz, pitch) => { const q = out3(x, z); you.x = q.x; you.z = q.z; face(tx, tz); you.pitch = pitch; };
  /** W held towards a point of the gate's metres until you are there, or have been at it `most` frames */
  const go = async (tx, tz, near = 0.35, most = 90) => { let was = null, stuck = 0; for (let k = 0; k < most; k++) { const q = here(); if (Math.hypot(q.x - tx, q.z - tz) < near) break; face(tx, tz); you.keys.add('w'); await p.pump(1, 60); const r = here(); stuck = was && Math.hypot(r.x - was.x, r.z - was.z) < 0.005 ? stuck + 1 : 0; was = r; if (stuck > 6) break; } you.keys.clear(); return here(); };

  if (part === 'gate') {
    const S = { front: [0.6, 15, 0, 0, 0.10], corner: [12, 14, 0, -2, 0.09], door: [1.0, 6.4, 0, 0, 0.13], far: [-9, 30, 0, -3, 0.06] };
    for (const [n, v] of Object.entries(S)) { put(...v); await p.pump(6, 40); still(`${night ? 'night-' : ''}${n}`); }
    end();
  }
  if (part === 'solid') {
    let deep = 99, got = 0; for (let k = 0; k < 14; k++) { const g = 0.7 + (k * (Math.PI * 2 - 1.4)) / 13; put(Math.sin(g) * 13, -3 + Math.cos(g) * 13, 0, -3, 0); const e = await go(0, -3, 0.6, 45); if (V.hall()) { got++; break; } deep = Math.min(deep, Math.hypot(e.x, e.z + 3)); }
    for (const x of [-4, 4]) { put(x, 8, x, 0, 0); const e = await go(x, 0, 0.3, 45); check('nor through its front', e.z > 1.7 && !V.hall(), `${e.z.toFixed(2)} m`); }
    check('you cannot walk in through the hill or a wall', deep > 4 && !got, `closest ${deep.toFixed(1)} m from its middle`);
    end();
  }
  const T = L.maze, way = W.Labyrinth.wayTo ? W.Labyrinth.wayTo(T.cells, T.cells.find((c) => c.kind === 'chamber').id) : [];
  put(0, 9, 0, 0, 0.05); await go(0, 1.5, 0.2); check('up the steps', L.lift(here().x, here().z) > 0.6, `${L.lift(here().x, here().z).toFixed(2)} m up`);
  await go(0, -0.6, 0.2); check('in at the bronze doors on the W key', !!V.hall() && !!V.inside() && V.inside().id === 'labyrinth', JSON.stringify(L.at)); await p.pump(4, 40); still('1-inside');
  /* on through the middle of every room of the way */
  for (const id of way.slice(1)) {
    const c = T.cells[id && id.id !== undefined ? id.id : id], [cx, , cz] = L.walker.centre(c), from = here(), dx = cx - from.x, dz = cz - from.z;
    if (c.kind === 'chamber') { const l = Math.hypot(dx, dz); await go(cx - dx / l * 3.6, cz - dz / l * 3.6); } else { await go(cx, cz, 0.5); }
  }
  check('the way leads to the round chamber', L.state().kindOf === 'chamber', `${way.length} rooms, ${L.thread.toFixed(0)} m of thread`); await p.pump(4, 40); still('2-chamber');
  const long = L.thread;
  for (const id of way.slice(0, -1).reverse()) { const c = T.cells[id && id.id !== undefined ? id.id : id], [cx, , cz] = L.walker.centre(c); await go(cx, cz, 0.5); }
  check('the thread is wound in as you follow it back', L.thread < long * 0.3, `${long.toFixed(0)} m, then ${L.thread.toFixed(0)} m`);
  await go(0, 1, 0.3); check('and out again into the day', !V.hall() && !V.inside(), JSON.stringify(here())); await p.pump(4, 40); still('3-out');
  end();
})().catch((e) => { console.error(e); process.exit(1); });
