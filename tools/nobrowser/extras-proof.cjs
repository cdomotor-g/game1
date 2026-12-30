#!/usr/bin/env node
/*
 * The people of the University and the Library, looked at in the running 3D game with no browser (page.cjs), with the
 * extras on and off (components.json personModel.heroes.extras; tools/blender/extras/README.md).
 *
 *   xvfb-run -a node tools/nobrowser/extras-proof.cjs <folder> <university|library|town> [off] [w:1280x800] [each] [walk:<seconds>] [crew:<workers>]
 *
 * It fails when a file is refused, when someone is missing or still drawn by the code, or when two in one house are the same
 * person. `off`: the same views with the extras off, which must fetch none of their files. `each`: a close look at every one.
 * It counts what is drawn, and says nothing of speed or of a phone.
 */
const { open } = require('./page.cjs'), fs = require('fs'), path = require('path');
const [out, where, ...args] = process.argv.slice(2), opt = (k, d) => { const a = args.find((x) => x.startsWith(`${k}:`)); return a ? a.slice(k.length + 1) : d; };
const off = args.includes('off'), [w, h] = opt('w', '1280x800').split('x').map(Number), VIEWS = {
  university: [['hall', 'hall'], ['air', 'air'], ['dark', 'dark'], ['court', 'court']], library: [['read', 'read'], ['maps', 'maps'], ['story', 'story'], ['copy', 'copy'], ['porch', 'porch']] };
fs.mkdirSync(out, { recursive: true }); let bad = 0; const check = (n, ok, x) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${n}${x !== undefined ? ` - ${x}` : ''}`); if (!ok) bad++; };
(async () => {
  const t0 = Date.now(), p = await open(`?seed=7&stand=${where === 'town' ? 'university,library' : where}&extras=${off ? 'off' : 'on'}`, { w, h, store: { 'game1.world.tutorial': '{"on":false}', 'game1.world.detail': 'normal', 'game1.world.weather': 'clear' } });
  const W = p.W, T3 = W.THREE, cur = () => W.World.current, $ = (s) => W.document.querySelector(s), got = new Set(), was = W.THREE.GLTFLoader.prototype.load;
  W.THREE.GLTFLoader.prototype.load = function (u, ok, on, no) { const n = String(u).split('/').pop(); got.add(n); return was.call(this, u, ok, on, (e) => { if (/extra-|rooms/.test(n)) { bad++; console.log('refused', n, e && e.message); } if (no) no(e); }); };
  /* a town grown to crew:<n> workers, for the look alone: the game's own count is not touched */
  const big = +opt('crew', 0), make = W.TownLife.crew; if (big) W.TownLife.crew = (...a) => { const c = make(...a), sync = c.sync; c.sync = (i, tw, at) => sync(i, new Proxy(tw, { get: (o, k) => (k === 'workers' ? big + (o.trader ? 1 : 0) : o[k]) }), at); return c; };
  for (let k = 0; k < 60 && !cur(); k++) await p.pump(1, 100);
  for (let k = 0; k < 20; k++) { if (cur().skipDice) cur().skipDice(); await p.pump(1, 40); }
  if ($('#p-close')) $('#p-close').click();
  const V = cur(), you = V.you, still = (n) => p.png(path.join(out, `${n}.png`)), hold = async (n = 6) => { for (let k = 0; k < n; k++) { you.keys.clear(); await p.pump(1, 45); } };
  const drawn = (root = V.scene) => { let tri = 0, calls = 0; root.traverse((o) => { if (!o.isMesh) return; for (let q = o; q; q = q.parent) if (!q.visible) return; const g = o.geometry; tri += (g.index ? g.index.count : g.attributes.position.count) / 3; calls++; }); return `${Math.round(tri / 1000)}k triangles, ${calls} meshes`; };
  if (where === 'town') {
    const crew = () => { const L = []; V.scene.traverse((o) => { if (o.userData && o.userData.person && o.userData.person.legs && o.visible) L.push(o); }); return L; };
    await hold(40); for (let k = 0; k < 60 && crew().some((g) => g.userData.person.wait); k++) await p.pump(1, 60);
    const F = crew(), near = F.map((g) => ({ g, at: g.getWorldPosition(new T3.Vector3()) })).map((q) => ({ ...q, d: Math.hypot(q.at.x - you.x, q.at.z - you.z) })).sort((a, b) => a.d - b.d);
    console.log('people', F.length, 'nearest', near.slice(0, 14).map((q) => `${(q.g.userData.person.hero || {}).id || 'drawn'}@${q.d.toFixed(0)}`).join(' '), '|', drawn()); still('town-0');
    { const L = near.filter((q) => q.d < 60), m = L.reduce((s, q) => ({ x: s.x + q.at.x / L.length, z: s.z + q.at.z / L.length }), { x: 0, z: 0 }), group = async (n, yaw, back) => { you.x = m.x + Math.sin(yaw) * back; you.z = m.z + Math.cos(yaw) * back; you.yaw = yaw + Math.PI; you.pitch = -0.06; await hold(6); still(n); }; if (L.length) for (let k = 0; k < 6; k++) await group(`town-all-${k}`, L[0].g.rotation.y + k * Math.PI / 3, 7.5); }
    const mine = near.filter((q) => q.d < 60).slice(0, 14), look = async (q, n, back, side) => { const y = q.g.rotation.y + side, a = q.g.getWorldPosition(new T3.Vector3()); you.x = a.x + Math.sin(y) * back; you.z = a.z + Math.cos(y) * back; you.yaw = Math.atan2(a.x - you.x, a.z - you.z); you.pitch = -0.08; await hold(3); still(n); };
    for (let k = 0; k < mine.length; k++) await look(mine[k], `town-${k + 1}`, 3.4, 0.35);
    await p.pump(+opt('walk', 0) * 20, 50); for (let k = 0; k < 4 && +opt('walk', 0); k++) await look(mine[k], `town-walk-${k + 1}`, 4, 0.5);
  } else {
    for (let k = 0; k < 150; k++) { V.goInside(where); await p.pump(1, 60); if (V.hall() && V.hall().ready) break; }
    const H = V.hall(); if (!H) { console.log('no hall', p.errs.slice(0, 5)); process.exit(1); } await hold(30);
    const inv = new T3.Matrix4().copy(H.holder.matrix), at = (x, y, z, tx, ty, tz) => { const a = new T3.Vector3(x, 0, z).applyMatrix4(inv), b = new T3.Vector3(tx, 0, tz).applyMatrix4(inv); you.x = a.x; you.z = a.z; you.yaw = Math.atan2(b.x - a.x, b.z - a.z); you.pitch = Math.atan2(ty - y - 1.65, Math.hypot(b.x - a.x, b.z - a.z)); };
    const C = W.World.current.raw ? W.World.current.raw.college : null, folk = []; H.holder.traverse((o) => { if (o.userData && o.userData.folk && o.parent === H.holder) folk.push(o); });
    const named = H.holder.children.filter((o) => o.userData && o.userData.person), rooms = [...new Set([...folk.map((o) => o.userData.room), ...named.map((o) => o.userData.room)])];
    console.log(where, 'crowd', folk.length, 'named', named.length, 'rooms', rooms.join(' '), H.state().crowdWhy || '');
    const foot = (x, z, y, room) => { for (const o of [false, true]) { const st = H.walker.stand(x, z, y, o, null); if (st && st.room === room) return st; } return null; };
    for (const room of rooms) {
      const L = [...folk, ...named].filter((o) => o.userData.room === room), y = L[0].position.y, mx = L.reduce((s, o) => s + o.position.x, 0) / L.length, mz = L.reduce((s, o) => s + o.position.z, 0) / L.length;
      /* stood where the walker may stand in this room, seeing most of their faces */
      let best = null; for (let i = -14; i <= 14; i++) for (let j = -14; j <= 14; j++) {
        const x = mx + i * 0.45, z = mz + j * 0.45, st = foot(x, z, y, room); if (!st || Math.abs(st.y - y) > 0.4 || L.some((o) => Math.hypot(o.position.x - x, o.position.z - z) < 1.5)) continue;
        for (const o of L) { const yaw = Math.atan2(o.position.x - x, o.position.z - z); let v = 0; for (const f of L) { const dx = x - f.position.x, dz = z - f.position.z, d = Math.hypot(dx, dz), turn = Math.atan2(-dx, -dz) - yaw; if (Math.abs(Math.atan2(Math.sin(turn), Math.cos(turn))) < 0.62) v += (1 + (Math.sin(f.rotation.y) * dx + Math.cos(f.rotation.y) * dz) / d) * (1 - d * 0.07); } if (!best || v > best.v) best = { v, x, z, tx: o.position.x, tz: o.position.z }; }
      }
      if (!best) best = { x: mx, z: mz + 3, tx: mx, tz: mz }; H.show(room); Object.assign(H.at, { x: best.x, y, z: best.z, room });
      const set = async () => { at(best.x, y, best.z, best.tx, y + 1.0, best.tz); await hold(4); }; await set();
      for (let k = 0; k < 90 && !off && [...folk.filter((o) => o.userData.room === room && !o.userData.folk.R), ...named.filter((o) => !o.userData.person.hero)].length; k++) await p.pump(1, 60);
      await set(); still(`${where}-${room}`); console.log(`${room}: ${L.length} people, ${drawn(H.scene || H.holder)}`);
      if (args.includes('each')) for (const o of L) { const q = o.userData.folk, up = q ? q.headY - o.position.y : 1.5, oy = o.position.y; let eye = null;
        for (const back of [1.9, 1.5, 1.2, 2.6]) for (const da of [0.45, -0.45, 0.8, -0.8, 0.1, 1.2, -1.2, 1.7, -1.7]) { const x = o.position.x + Math.sin(o.rotation.y + da) * back, z = o.position.z + Math.cos(o.rotation.y + da) * back; if (!eye && foot(x, z, oy, room) && !L.some((f) => f !== o && Math.hypot(f.position.x - x, f.position.z - z) < 0.9)) eye = [x, z]; }
        if (!eye) { console.log('no place to look from', L.indexOf(o)); continue; } Object.assign(H.at, { x: eye[0], y: oy, z: eye[1], room }); at(eye[0], oy, eye[1], o.position.x, oy + up * 0.62, o.position.z); await hold(3); still(`${where}-${room}-${L.indexOf(o)}${q ? `-${q.f.do}${q.f.seat ? '-sit' : ''}` : '-named'}`); }
    }
    const who = [...folk, ...named].map((o) => { let id = null; o.traverse((c) => { const h = c.userData.person && c.userData.person.hero; if (h) id = h.id; }); return id; });
    console.log(who.join(' ')); if (!off) { check('everyone is a finished person', who.every(Boolean)); const X = who.filter((n) => /^extra-/.test(n || '')); check('and no two are the same person', new Set(X).size === X.length); } else check('nothing of the extras was fetched', ![...got].some((n) => /extra-/.test(n)));
  }
  console.log([...got].filter((n) => /glb/.test(n)).join(' '), `${((Date.now() - t0) / 1000).toFixed(0)} s`); if (p.errs.length) { bad++; console.log('page errors:', p.errs.slice(0, 5)); } console.log(bad ? `${bad} bad` : 'all good'); process.exit(bad ? 1 : 0);
})();
