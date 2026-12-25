#!/usr/bin/env node
/*
 * A town's ship and barge in the running 3D game, photographed with no browser (page.cjs): moored off the town, out on
 * the water laden and coming home, near and far, by day and after dark.
 *
 *   xvfb-run -a node tools/nobrowser/ships-proof.cjs <folder for the pictures> [place] [card, or none for the barge alone] [seed] [moored]
 *
 * It fails when a boat never wears its model, lies on dry ground or off the level of the water, or the page throws.
 * Look at every picture.
 */
const { open } = require('./page.cjs'), fs = require('fs'), path = require('path');
const out = process.argv[2] || path.join(__dirname, '../../docs/world/proofs/ships'), place = process.argv[3] || 'harbour', card = process.argv[4] || 'gullwing', seed = process.argv[5] || '6';
const read = (f) => JSON.parse(fs.readFileSync(path.join(__dirname, '../../data', f))), C = read('components.json'), eye = C.world.eyeHeight, B = C.vehicleModel.boat;
const BARGE = C.townLife.traffic.looks.barge.hero;
fs.mkdirSync(out, { recursive: true });
let bad = 0; const check = (n, ok, x) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${n}${x ? ` - ${x}` : ''}`); if (!ok) bad++; };
(async () => {
  const p = await open(`?seed=${seed}&place=${place}&far=1&beside=1`, { w: 1280, h: 800, store: { 'game1.world.tutorial': '{"on":false}', 'game1.world.detail': 'normal', 'game1.world.weather': 'clear' } });
  const W = p.W, cur = () => W.World.current;
  for (let k = 0; k < 60 && !cur(); k++) await p.pump(1, 100);
  for (let k = 0; k < 40; k++) { if (cur().skipDice) cur().skipDice(); await p.pump(1, 100); }
  const t = cur().table(), me = t.seats[cur().seat()], own = me.town;
  own.vehicles = card === 'none' ? ['barge'] : ['ship', 'barge']; own.vehicleCards = card === 'none' ? {} : { ship: card }; own.trader = null; cur().refresh();
  const boats = () => { const o = []; cur().scene.traverse((g) => { const v = g.userData && g.userData.vehicle; if (v && v.kind === 'boat') { const at = new W.THREE.Vector3(), e = new W.THREE.Euler().setFromQuaternion(g.getWorldQuaternion(new W.THREE.Quaternion()), 'YXZ'); g.getWorldPosition(at); o.push({ v, g, x: at.x, y: at.y, z: at.z, yaw: e.y, id: (v.worn || [])[0] || null }); } }); return o; };
  const of = (id) => boats().find((b) => b.id === id);
  for (let k = 0; k < 150 && !(boats().length && boats().every((b) => b.id)); k++) await p.pump(1, 100);
  await p.pump(10, 100);
  console.log(place, 'home', me.place, '-', boats().map((b) => `${b.id} ${[b.x, b.y, b.z].map((n) => n.toFixed(1))}`).join(' | '));
  const put = (from, to, fov) => { cur().camera.fov = fov || 55; cur().camera.updateProjectionMatrix(); const g = cur().heightAt ? cur().heightAt(from.x, from.z) : 0;
    Object.assign(cur().you, { x: from.x, z: from.z, yaw: Math.atan2(to.x - from.x, to.z - from.z), pitch: Math.atan2(to.y - from.y, Math.hypot(to.x - from.x, to.z - from.z)), lift: from.y - g - eye }); };
  const look = async (name, from, to, fov) => { for (let k = 0; k < 3; k++) { put(from, to, fov); await p.pump(1, 60); } p.png(path.join(out, `${name}.png`)); };
  /* `side` metres to its port, `fore` ahead of it, `up` over its water line, looking at its middle */
  const near = (b, side, fore, up, aim) => [{ x: b.x + Math.cos(b.yaw) * side + Math.sin(b.yaw) * fore, z: b.z - Math.sin(b.yaw) * side + Math.cos(b.yaw) * fore, y: b.y + up }, { x: b.x, z: b.z, y: b.y + (aim === undefined ? 3 : aim) }];
  /* how well it sits: the ground under it, end to end */
  const sits = (id, say) => { const b = of(id); check(`${id} ${say}`, !!b); if (!b) return null; const L = C.vehicleModel.heroes.models[id].lengthM / 2, g = cur().heightAt ? [-1, -0.5, 0, 0.5, 1].map((k) => cur().heightAt(b.x + Math.sin(b.yaw) * L * k, b.z + Math.cos(b.yaw) * L * k) - b.y) : [];
    console.log(`     bed under it, stern to bow, against its water line: ${g.map((n) => n.toFixed(2)).join(' ')}`); check(`${id} ${say}: nothing of it on the bank`, g.every((n) => n < 0.45));
    /* the water is drawn on the ground, which climbs to the shore: none of it may stand over her deck, under either side */
    const M = C.vehicleModel.heroes.models[id], hw = (M.beamM || 3) * 0.4, side = [-0.4, -0.2, 0, 0.2, 0.4].flatMap((k) => [-hw, hw].map((w) => cur().heightAt(b.x + Math.sin(b.yaw) * M.lengthM * k + Math.cos(b.yaw) * w, b.z + Math.cos(b.yaw) * M.lengthM * k - Math.sin(b.yaw) * w) - b.y)), most = Math.max(...side);
    check(`${id} ${say}: no water over her deck`, most <= (M.deckM === undefined ? 0.3 : M.deckM), `the highest under her sides is ${most.toFixed(2)} m over her water line`); return b; };
  let b = card === 'none' ? null : sits(card, 'moored');
  if (b) { await look('moored-side', ...near(b, 20, 6, 4)); await look('moored-other', ...near(b, -18, 12, 5)); await look('moored-top', ...near(b, 16, 0, 26, 0)); await look('moored-stern', ...near(b, 7, -19, 3)); }
  b = sits(BARGE, 'moored');
  if (b) { await look('barge-side', ...near(b, 12, 5, 3.5, 1)); await look('barge-other', ...near(b, -11, 7, 4, 1)); await look('barge-top', ...near(b, 9, 0, 18, 0)); }

  if (process.argv[6] === 'moored') { if (p.errs.length) console.log(p.errs.slice(0, 5)); console.log(bad ? `${bad} wrong` : 'all right'); process.exit(bad ? 1 : 0); }
  /* under way: out laden, home light */
  const rt = W.WorldPage.route ? W.WorldPage.route() : null, road = rt || read('places.json').routes.find((x) => x.between.includes(me.place)), far = road.between.find((x) => x !== me.place);
  const trip = (mode, left, home, load) => { own.trader = left === null ? null : { mode, route: road.id, from: home ? far : me.place, to: home ? me.place : far, at: null, legsLeft: left, plan: [1, 1, 1, 1], load: load || {} }; cur().refresh(); };
  const R = cur().renderer, draw = R.render, run = async (sec) => { R.render = () => {}; await p.pump(sek(sec), 50); R.render = draw; }, sek = (s) => Math.round(s * 20);
  const sail = async (mode, id, full, name) => {
    trip(mode, 3, false, full); await run(6); let q = sits(id, `${name}, out laden`); if (q) await look(`${name}-out`, ...near(q, 15, 11, 4, 2));
    trip(mode, 2, true, { lumber: 4 }); await run(12); q = sits(id, `${name}, coming home light`); if (q) { await look(`${name}-home`, ...near(q, -13, 13, 5, 2)); if (q.v.lod) { await look(`${name}-far`, ...back(q, B.farM + 12), 22); check(`${name}: the light copy is drawn past ${B.farM} m`, q.v.lod.levels[1].object.visible && !q.v.lod.levels[0].object.visible); await look(`${name}-close`, ...back(q, B.farM - 12), 26); check(`${name}: and the full one nearer`, q.v.lod.levels[0].object.visible); } }
  };
  await sail('barge', BARGE, { stone: 60, lumber: 60, grain: 40 }, 'barge'); await sail('ship', card, { crate: 4, cloth: 20 }, 'ship'); trip(null, null); await run(3);
  b = of(card); if (b) { cur().sky('dusk'); await p.pump(12, 60); await look('dusk', ...near(b, 18, 9, 4)); cur().sky('night'); await p.pump(20, 60); await look('night', ...near(b, 16, 8, 4)); cur().sky('day'); await p.pump(10, 60); await look('from-town', { x: spots0().x, z: spots0().z, y: 6 }, { x: b.x, z: b.z, y: b.y + 3 }, 60); }
  function back(q, d) { const l = Math.hypot(q.x, q.z) || 1; return [{ x: q.x * (1 - d / l), z: q.z * (1 - d / l), y: 7 }, { x: q.x, z: q.z, y: q.y + 2 }]; }
  function spots0() { const d = Math.hypot(b.x, b.z) || 1; return { x: b.x * (1 - 45 / d), z: b.z * (1 - 45 / d) }; }
  if (p.errs.length) { console.log(p.errs.slice(0, 5)); bad++; }
  console.log(bad ? `${bad} wrong` : 'all right'); process.exit(bad ? 1 : 0);
})();
