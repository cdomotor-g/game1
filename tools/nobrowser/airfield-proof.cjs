#!/usr/bin/env node
/*
 * A town's airfield and its airship in the running 3D game, photographed with no browser (page.cjs): the field from
 * above and from walking height, by day and night, a ship at its mast, in its hangar, on its way and coming in.
 *
 *   xvfb-run -a node tools/nobrowser/airfield-proof.cjs <folder for the pictures> [seed] [card]
 *
 * It fails when a ship never wears its card's model, never lies where it should, or the page throws. Look at every picture.
 */
const { open } = require('./page.cjs'), fs = require('fs'), path = require('path');
const out = process.argv[2] || path.join(__dirname, '../../docs/world/proofs/airfield'), seed = process.argv[3] || '6', card = process.argv[4] || 'pilgrims-patience';
const C = JSON.parse(fs.readFileSync(path.join(__dirname, '../../data/components.json'))).world, eye = C.eyeHeight;
fs.mkdirSync(out, { recursive: true });
let bad = 0; const check = (n, ok, x) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${n}${x ? ` - ${x}` : ''}`); if (!ok) bad++; };
(async () => {
  const p = await open(`?seed=${seed}&far=1&beside=1`, { w: 1280, h: 800, store: { 'game1.world.tutorial': '{"on":false}', 'game1.world.detail': 'normal', 'game1.world.weather': 'clear' } });
  const W = p.W, cur = () => W.World.current;
  for (let k = 0; k < 60 && !cur(); k++) await p.pump(1, 100);
  for (let k = 0; k < 40; k++) { if (cur().skipDice) cur().skipDice(); await p.pump(1, 100); }
  const t = cur().table(), own = t.seats[cur().seat()].town, D = W.WorldPage.data ? W.WorldPage.data() : null;
  own.vehicles = ['airship']; own.vehicleCards = { airship: card }; own.trader = null;
  cur().refresh();
  const A = () => cur().airfield(), ship = () => (A() ? A().ships[0] : null);
  for (let k = 0; k < 200 && !(ship() && ship().worn && A().fields && A().fields.every((f) => f.worn !== false)); k++) await p.pump(1, 100);
  await p.pump(20, 100);
  console.log(JSON.stringify(A()));
  check('the ship wears its card', !!ship() && !!ship().worn, ship() && String(ship().worn));
  check('the ship is at its mast', !!ship() && ship().at === 'mast');
  /* stand at x,z and look at a point up metres above the ground there */
  const look = async (name, from, to, fov) => {
    const put = () => { cur().camera.fov = fov || 60; cur().camera.updateProjectionMatrix(); const back = Math.hypot(to.x - from.x, to.z - from.z);
      Object.assign(cur().you, { x: from.x, z: from.z, yaw: Math.atan2(to.x - from.x, to.z - from.z), pitch: Math.atan2(to.y - from.y, back), lift: from.y - eye }); };
    for (let k = 0; k < 3; k++) { put(); await p.pump(1, 60); } p.png(path.join(out, `${name}.png`));
  };
  const s = ship(); if (!s || !s.fly) { console.log(p.errs.slice(0, 4)); process.exit(1); }
  const f = { x: s.fly.x, z: s.fly.z }, r = Math.hypot(f.x, f.z), u = { x: f.x / r, z: f.z / r }, side = { x: -u.z, z: u.x };
  const at = (a, b, y) => ({ x: f.x + u.x * a + side.x * b, z: f.z + u.z * a + side.z * b, y });
  /* the side with the clearest view of `c`: a ray to the ship, the mast and the hangar from every way round, at `d` metres and `h` up */
  const H = A().fields.find((x) => x.seat === cur().seat()).hangar, T = W.THREE;
  const clear = (c, d, h, seen, prefer) => { let best = null; cur().scene.updateMatrixWorld(true);
    for (let k = 0; k < 24; k++) { const a = (k / 24) * Math.PI * 2, e = { x: c.x + Math.sin(a) * d, z: c.z + Math.cos(a) * d, y: h }, g = cur().ground ? cur().ground(e.x, e.z) : 0; let n = prefer ? 1.2 * (1 - Math.cos(a - prefer)) : 0;
      for (const q of seen) for (const dy of [-2, 2]) { const o = new T.Vector3(e.x, g + e.y, e.z), v = new T.Vector3(q.x, g + q.y + dy, q.z).sub(o), len = v.length(), R = new T.Raycaster(o, v.normalize(), 0.1, len - 9); R.camera = cur().camera; n += new Set(R.intersectObject(cur().scene, true).filter((x) => x.object.visible).map((x) => x.object.uuid)).size; }
      if (!best || n < best.n) best = { n, ...e }; } return best; };
  const ends = [{ ...f, y: 7 }, ...(H ? [{ x: H[0], z: H[1], y: 6 }] : [])], mid = { x: (ends[0].x + ends[ends.length - 1].x) / 2, z: (ends[0].z + ends[ends.length - 1].z) / 2 }, open_ = H ? H[2] : 0;
  const by = clear(mid, 44, 9, ends, open_), foot = clear(f, 24, eye, [{ ...f, y: 5 }], open_);
  await look('town', at(-95, 45, 42), at(-22, 0, 2), 62);
  await look('field', by, { ...mid, y: 5 }, 58);
  await look('walk', foot, { ...f, y: 6 }, 66);
  await look('back', at(34, 20, 14), at(0, 0, 4), 62);
  cur().sky('night'); await p.pump(20, 60);
  await look('night', by, { ...mid, y: 5 }, 58);
  await look('night-town', at(-95, 45, 42), at(-22, 0, 2), 62);
  cur().sky('day'); await p.pump(12, 60);
  /* a trip: out along the road, home again, and a guest at the mast while your own waits in the hangar */
  const me = t.seats[cur().seat()], rt = W.WorldPage.route ? W.WorldPage.route() : null, places = JSON.parse(fs.readFileSync(path.join(__dirname, '../../data/places.json')));
  const road = rt || places.routes.find((x) => x.between.includes(me.place)), far = road.between.find((x) => x !== me.place);
  const trip = (left, home) => { own.trader = left === null ? null : { mode: 'airship', route: road.id, from: home ? far : me.place, to: home ? me.place : far, at: null, legsLeft: left, plan: [1, 1, 1, 1], load: {} }; cur().refresh(); };
  const mine = () => A().ships.find((x) => x.key.startsWith(`${cur().seat()}`));
  trip(4, false); await p.pump(3, 40);
  const s1 = mine(); check('it leaves from its mast, not from the road', Math.hypot(s1.fly.x - f.x, s1.fly.z - f.z) < 4, JSON.stringify(s1.fly));
  /* the seconds between two pictures are not drawn, which is most of the work */
  const film = [], R = cur().renderer, draw = R.render; let last = null, jump = 0, away = 0;
  const run = async (sec) => { R.render = () => {}; for (let k = 0; k < sec * 20; k++) { await p.pump(1, 50); const q = mine(); if (!q) continue; if (last) jump = Math.max(jump, Math.hypot(q.fly.x - last.x, q.fly.z - last.z, q.fly.y - last.y)); last = { ...q.fly }; away = Math.max(away, Math.hypot(q.fly.x - f.x, q.fly.z - f.z)); if (k % 60 === 0) film.push([q.fly.x, q.fly.z, q.fly.y, q.fly.yaw].map((v) => +v.toFixed(1)).join(' ')); } R.render = draw; };
  const watch = async (name, dx, dz, y, fov) => { last = null; const q = mine().fly; await look(name, { x: q.x + dx, z: q.z + dz, y }, { x: q.x, z: q.z, y: q.y - 1 }, fov || 62); };
  await run(5); await watch('leaving', 24, 22, 7);
  trip(3, false); await run(45); console.log('out:', film.splice(0).join(' | '));
  await watch('road', 20, 24, 14); await watch('road-ground', 14, 30, eye, 66); await watch('road-side', 26, 0, 20, 52);
  trip(1, true); await run(30); trip(null); last = null; await run(22); await watch('coming', -26, 20, 9); await run(40);
  console.log('home:', film.join(' | ')); check('it moors again', mine().at === 'mast', JSON.stringify(mine())); check('it went somewhere', away > 40, `${away.toFixed(0)} m from its mast`); check('it never jumps', jump < 1.2, `${jump.toFixed(2)} m in a twentieth of a second`);
  /* a guest calls: it has the mast, and your own goes into the hangar */
  const g = t.seats.findIndex((x, k) => k !== cur().seat() && x.town); const guest = t.seats[g], was = guest.place;
  guest.place = far; guest.town.vehicleCards = { airship: card === 'sweep-of-vossgard' ? 'pilgrims-patience' : 'sweep-of-vossgard' }; guest.town.vehicles = ['airship'];
  guest.town.trader = { mode: 'airship', route: road.id, from: far, to: me.place, at: me.place, legsLeft: 0, plan: [1], load: {} }; cur().refresh(); await run(8);
  console.log(JSON.stringify(A().ships)); check('a guest has the mast and your own the hangar', A().ships.some((x) => x.at === 'mast' && x.key === `${g}`) && mine().at === 'hangar');
  const h = A().fields.find((x) => x.seat === cur().seat()).hangar;
  if (h) { const e = { x: Math.sin(h[2]), z: Math.cos(h[2]) }; await look('hangar', { x: h[0] + e.x * 30 + e.z * 9, z: h[1] + e.z * 30 - e.x * 9, y: 5 }, { x: h[0] + e.x * 6, z: h[1] + e.z * 6, y: 5 }, 60); const g = clear(mid, 44, 9, ends, open_); await look('guest', g, { ...mid, y: 5 }, 58); }
  if (p.errs.length) { console.log(p.errs.slice(0, 5)); bad++; }
  console.log(bad ? `${bad} wrong` : 'all right'); process.exit(bad ? 1 : 0);
})();
