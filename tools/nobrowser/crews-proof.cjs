#!/usr/bin/env node
/*
 * The people who keep a place, and a ship's company, in the running 3D game with no browser (page.cjs), with the crews on
 * and off (components.json personModel.crews; docs/js/crews.js).
 *
 *   xvfb-run -a node tools/nobrowser/crews-proof.cjs <folder> <castle|cathedral|observatory|airfield|station|ship:<card>> [off|plain] [w:1280x800] [place:<town>]
 *
 * The same views either way, so the two folders are a now and a new. The camera is set by hand, in the place's own metres.
 * `plain` adds nothing to the address, so it shows what a player gets.
 * It fails when a file is refused, somebody never comes, or the page throws. `off`: none of their files may be fetched.
 * Prints what a frame draws. Says nothing of speed on a phone.
 */
const { open } = require('./page.cjs'), fs = require('fs'), path = require('path');
const [out, what, ...args] = process.argv.slice(2), opt = (k, d) => { const a = args.find((x) => x.startsWith(`${k}:`)); return a ? a.slice(k.length + 1) : d; };
const off = args.includes('off'), [w, h] = opt('w', '1280x800').split('x').map(Number), [where, card] = what.split(':');
fs.mkdirSync(out, { recursive: true }); let bad = 0; const check = (n, ok, x) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${n}${x !== undefined ? ` - ${x}` : ''}`); if (!ok) bad++; };
const VIEWS = {   // name: eye, looked at, degrees up and down
  castle: { gate: [[-0.7, 1.7, 21.5], [0.7, 1.2, 14.6], 42, 'court', [0, 0, 12]], hall: [[4.6, 1.9, -9.6], [8.2, 1.2, -11.2], 42, 'hall', [4.6, 0, -9]], kitchen: [[9.9, 2, 0.4], [12.4, 1, 2.8], 48, 'kitchen', [9.3, 0, 5]] },
  cathedral: { nave: [[0, 1.65, -2], [0, 6.6, 10], 50], organ: [[-1.9, 8.4, 7.6], [0, 7, 10.3], 45], transept: [[2.2, 4.4, -1.5], [5, 3.3, -4], 45], bellows: [[-4.4, 1.6, 12.8], [-3.5, 1, 11], 65] },
  observatory: { desk: [[-0.3, 1.9, 2.4], [-3, 1.05, 0.7], 52], door: [[0, 1.65, 4.4], [-1.4, 1.5, 0], 62] },
  airfield: { winch: [[-1.2, 1.9, 4.6], [0.5, 1, 1], 48], mast: [[9, 3, 13], [0, 3, 0], 55], hangar: [[1, 2.2, 21], [0, 1.4, 11], 48] },
  station: { platform: [[-5.5, 1.75, 0.2], [-2.6, 1.35, -0.1], 72], along: [[-4.3, 1.9, 4.9], [-2.7, 1.3, -0.4], 50] },
  ship: { port: [[0.6, 0.22, 0.25], [0, 0.08, 0], 45], stern: [[-0.2, 0.3, -0.62], [0, 0.08, 0], 45] },
};
(async () => {
  const town = opt('place', where === 'ship' ? 'harbour' : ''), q = { castle: '&stand=castle', cathedral: '&stand=cathedral', observatory: '&stand=observatory', airfield: '&far=1&beside=1', station: '&stand=rail-depot', ship: '&far=1&beside=1' }[where];
  const p = await open(`?seed=${/castle|cathedral|observatory/.test(where) ? 7 : 6}${q}${town ? `&place=${town}` : ''}${off ? "&crews=off" : args.includes("plain") ? "" : "&crews=on"}`, { w, h, store: { 'game1.world.tutorial': '{"on":false}', 'game1.world.detail': 'normal', 'game1.world.weather': 'clear' } });
  const W = p.W, T = W.THREE, cur = () => W.World.current, $ = (s) => W.document.querySelector(s), got = new Set(), was = T.GLTFLoader.prototype.load;
  T.GLTFLoader.prototype.load = function (u, ok, on, no) { const n = String(u).split('/').pop(); got.add(n); return was.call(this, u, ok, on, (e) => { if (/crew-|pirate-|folk-|low\.glb/.test(n)) check(`${n} came`, false, e && e.message); if (no) no(e); }); };
  for (let k = 0; k < 60 && !cur(); k++) await p.pump(1, 100);
  for (let k = 0; k < 20; k++) { if (cur().skipDice) cur().skipDice(); await p.pump(1, 40); }
  if ($('#p-close')) $('#p-close').click();
  const V = cur(), end = () => { check('the page throws nothing', !p.errs.length, p.errs.slice(0, 3).join(' | ') || undefined); process.exit(bad ? 1 : 0); };
  /* the camera is put by hand after the page has set it, and before the crews look where it is */
  let eye = null; const step = W.Crews.step; W.Crews.step = (dt, cam) => { if (eye) { cam.position.copy(eye.from); cam.up.set(0, 1, 0); cam.lookAt(eye.to); cam.fov = eye.fov; cam.updateProjectionMatrix(); cam.updateMatrixWorld(true); } step(dt, cam); };
  const settle = async (n) => { for (let k = 0; k < n; k++) { V.you.keys.clear(); await p.pump(1, 45); } };
  const here = () => W.Crews.state(), views = async (matrix, list, scale = 1) => {
    for (const [name, v] of Object.entries(list)) {
      if (v[3]) V.castleGo(v[3], v[4], v[1]);
      const m = typeof matrix === 'function' ? matrix(name) : matrix, at = (a) => new T.Vector3(...a).multiplyScalar(scale).applyMatrix4(m);
      eye = { from: at(v[0]), to: at(v[1]), fov: v[2] }; V.you.x = eye.from.x; V.you.z = eye.from.z; if (v[3]) V.castleGo(v[3], v[4], v[1]);
      for (let k = 0; k < 60 && V.camera.position.distanceTo(eye.from) > 0.5; k++) await settle(1);
      await settle(14); for (let k = 0; k < 60 && !off && here().some((d) => d.d < 12 && d.d > 0 && !d.ready); k++) await p.pump(1, 60); await settle(4);
      const R = V.renderer, draw = R.render, n = { calls: 0, tris: 0 }; R.render = function (...a) { const r = draw.apply(this, a); n.calls += R.info.render.calls; n.tris += R.info.render.triangles; return r; }; await p.pump(1, 45); R.render = draw;
      p.png(path.join(out, `${what.replace(':', '-')}-${name}.png`)); console.log(`     ${name} (${n.calls} draws, ${(n.tris / 1000).toFixed(0)}k triangles):`, here().filter((d) => d.d < 60).map((d) => `${d.who.map((q) => q.replace('extra-', '')).join(', ')} ${d.d.toFixed(1)} m ${d.near ? 'full' : d.far ? 'light' : 'unseen'}`).join(' | ') || 'nobody');
    } };
  if (where === 'castle') {
    for (let k = 0; k < 300 && !(V.castle() && V.castle().outside && V.castle().ready); k++) await p.pump(1, 60);
    const C = V.castle(); check('the castle came', !!C && C.ready); if (!C) end(); await views(C.matrix.clone(), VIEWS.castle);
  } else if (where === 'cathedral' || where === 'observatory') {
    for (let k = 0; k < 200; k++) { V.goInside(where); await p.pump(1, 60); if (V.hall() && V.hall().ready) break; }
    const H = V.hall(); check('its hall came', !!H && H.ready); if (!H) end(); await views(new T.Matrix4().copy(H.holder.matrix), VIEWS[where]);
  } else if (where === 'airfield') {
    const own = V.table().seats[V.seat()].town; own.vehicles = ['airship']; own.vehicleCards = { airship: card || 'pilgrims-patience' }; own.trader = null; V.refresh();
    const part = (n) => { let g = null; V.scene.traverse((o) => { if (!g && o.userData.airfield && o.userData.airfield.part === n) g = o; }); return g; };
    for (let k = 0; k < 200 && !(part('mast') && part('hangar')); k++) await p.pump(1, 100);
    check('the field is laid', !!part('mast') && !!part('hangar')); if (bad) end(); await settle(20);
    await views((n) => { const g = part(n === 'hangar' ? 'hangar' : 'mast'); g.updateMatrixWorld(true); return g.matrixWorld.clone(); }, VIEWS.airfield);
  } else if (where === 'station') {
    const find = () => { let g = null; V.scene.traverse((o) => { if (!g && o.userData.trackside === 'station') g = o; }); return g; };
    for (let k = 0; k < 150 && !find(); k++) await p.pump(1, 100);
    const g = find(); check('the station stands', !!g, JSON.stringify(V.trackside())); if (!g) end(); g.updateMatrixWorld(true); await views(g.matrixWorld.clone(), VIEWS.station);
  } else {
    const M = JSON.parse(fs.readFileSync(path.join(__dirname, '../../data/components.json'))).vehicleModel.heroes.models[card], own = V.table().seats[V.seat()].town;
    const kind = /lantern-fish|drebbels-folly/.test(card) ? 'submarine' : 'ship'; own.vehicles = [kind]; own.vehicleCards = { [kind]: card }; own.trader = null; V.refresh();
    const find = () => { let g = null; V.scene.traverse((o) => { const v = o.userData && o.userData.vehicle; if (!g && v && v.worn && v.worn.includes(card)) g = o; }); return g; };
    for (let k = 0; k < 150 && !find(); k++) await p.pump(1, 100);
    const g = find(); check(`${card} lies at the quay`, !!g); if (!g) end(); await settle(8); await views(() => { const s = find(); s.updateMatrixWorld(true); return s.matrixWorld.clone(); }, VIEWS.ship, M.lengthM);
  }
  const theirs = [...got].filter((n) => /extra-(crew|pirate|folk)-|low\.glb/.test(n)); if (off) check('switched off, none of their files is fetched', !theirs.length, theirs.join(' ')); else check('their files came', theirs.length > 0, theirs.join(' '));
  end();
})();
