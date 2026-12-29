#!/usr/bin/env node
/*
 * Where a town's boats lie, and what stands in the way, in the running 3D game with no browser (page.cjs): at each place, for each ship,
 * everything drawn in the scene whose box meets her hull's is named. No picture, unless a folder is given.
 *
 *   xvfb-run -a node tools/nobrowser/berth-proof.cjs <place,place,...> <card,card,...|all> [seed,seed] [folder]
 *
 * A site is stood up in every town first, so that there is always one to keep clear of. It fails when anything is met, or a ship that floats has no berth.
 */
const { open } = require('./page.cjs'), fs = require('fs'), path = require('path');
const C = JSON.parse(fs.readFileSync(path.join(__dirname, '../../data/components.json'), 'utf8')), M = C.vehicleModel.heroes.models, eye = C.world.eyeHeight;
const ALL = Object.keys(C.world.rove.kinds.sail.ships), places = process.argv[2].split(','), cards = !process.argv[3] || process.argv[3] === 'all' ? ALL : process.argv[3].split(','), seeds = (process.argv[4] || '6').split(','), out = process.argv[5];
if (out) fs.mkdirSync(out, { recursive: true });
let slow = 0, met = 0, none = 0, lain = 0;
(async () => {
  for (const place of places) for (const seed of seeds) {
    const p = await open(`?seed=${seed}&place=${place}&far=1&beside=1`, { w: 1280, h: 800, store: { 'game1.world.tutorial': '{"on":false}', 'game1.world.detail': 'normal', 'game1.world.weather': 'clear' } });
    const W = p.W, T = W.THREE, cur = () => W.World.current;
    for (let k = 0; k < 60 && !cur(); k++) await p.pump(1, 100);
    const R = cur().renderer, draw = R.render; R.render = () => {};
    for (let k = 0; k < 60 && !(cur().hasGround() && k > 8); k++) { if (cur().skipDice) cur().skipDice(); await p.pump(1, 100); }
    const t = cur().table(), me = t.seats[cur().seat()], own = me.town;
    if (!own.sites.length) own.sites.push({ uid: 'proof', id: 'school', points: 1, need: 6 });
    for (const card of cards) {
      own.vehicles = ['ship', 'barge']; own.vehicleCards = { ship: card }; own.trader = null; { const t0 = performance.now(); cur().refresh(); slow = Math.max(slow, performance.now() - t0); } await p.pump(4, 100);
      const boats = cur().vehicles().filter((v) => /ship|barge|galley|smack|black-sail/.test(v.look || '')), roots = new Set(boats.map((b) => b.group)), box = new T.Box3(), hits = {};
      const hulls = boats.map((b) => { const id = b.look === 'ship' ? card : b.look === 'black-sail' ? C.world.labyrinth.ship.look.hero : C.townLife.traffic.looks[b.look].hero, m = M[id] || { lengthM: 8, beamM: 3 }; b.group.updateMatrixWorld(true); const e = new T.Euler().setFromQuaternion(b.group.quaternion, 'YXZ'); return { id, x: b.group.position.x, y: b.group.position.y, z: b.group.position.z, yaw: e.y, L: m.lengthM, B: m.beamM || 3, mine: b.vehicle }; });
      const mine = hulls.filter((h) => h.id === card)[0]; lain += hulls.length; if (!mine) none++;
      const meets = (h, b) => { /* the corners and middle of the thing's box in the hull's own frame */ if (b.max.y < h.y - 0.4 || b.min.y > h.y + 2.2) return false;
        const n = Math.max(1, Math.ceil(Math.max(b.max.x - b.min.x, b.max.z - b.min.z) / 0.8)), s = Math.sin(h.yaw), c = Math.cos(h.yaw);
        for (let i = 0; i <= n; i++) for (let j = 0; j <= n; j++) { const dx = b.min.x + (b.max.x - b.min.x) * i / n - h.x, dz = b.min.z + (b.max.z - b.min.z) * j / n - h.z; if (Math.abs(dx * s + dz * c) < h.L / 2 && Math.abs(dx * c - dz * s) < h.B / 2) return true; } return false; };
      /* a big thing by its own corners, not its box: a T of a building leaves room beside it */
      const touches = (h, o) => { const P = o.geometry.attributes.position, v = new T.Vector3(), s = Math.sin(h.yaw), c = Math.cos(h.yaw); for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(o.matrixWorld); if (v.y > h.y - 0.4 && v.y < h.y + 2.2 && Math.abs((v.x - h.x) * s + (v.z - h.z) * c) < h.L / 2 && Math.abs((v.x - h.x) * c - (v.z - h.z) * s) < h.B / 2) return true; } return false; };
      const nameOf = (o) => { const n = []; for (let q = o; q; q = q.parent) { if (q.name) n.push(q.name); if (q.userData && (q.userData.label || q.userData.kind)) n.push(q.userData.label || q.userData.kind); } return n.slice(0, 3).join(' < ') || `${o.geometry.type} ${o.material && o.material.color ? '#' + o.material.color.getHexString() : ''}`; };
      const walk = (o) => {
        if (roots.has(o) || o.visible === false || o.isSprite || o.isLine || o.isPoints) return;
        if (o.isMesh && o.geometry && o.material && o.material.visible !== false) {
          if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
          const each = o.isInstancedMesh ? o.count : 1, at = new T.Matrix4();
          for (let k = 0; k < each; k++) { box.copy(o.geometry.boundingBox); if (o.isInstancedMesh) { o.getMatrixAt(k, at); box.applyMatrix4(at); } box.applyMatrix4(o.matrixWorld);
            /* a plant is met at its stem: a branch may hang over the water */
            if (/\.(leaf|wood|bloom)$/.test(o.name)) { box.min.x = box.max.x = (box.min.x + box.max.x) / 2; box.min.z = box.max.z = (box.min.z + box.max.z) / 2; }
            if (box.max.x - box.min.x > 25 || box.max.z - box.min.z > 25) continue;
            for (const h of hulls) if (meets(h, box) && (each > 1 || box.max.x - box.min.x < 4 || touches(h, o))) { const key = `${h.id} on ${nameOf(o)} at ${((box.min.x + box.max.x) / 2).toFixed(1)},${((box.min.z + box.max.z) / 2).toFixed(1)} ${(box.max.x - box.min.x).toFixed(1)} wide`; hits[key] = (hits[key] || 0) + 1; } }
        }
        o.children.forEach(walk);
      };
      cur().scene.updateMatrixWorld(true); walk(cur().scene);
      const bad = Object.entries(hits); met += bad.length;
      console.log(`${place} ${seed} ${hulls.map((h) => `${h.id} ${h.x.toFixed(1)},${h.z.toFixed(1)} @${Math.round(h.yaw * 57.3)}`).join(' | ') || 'no berth'}${bad.length ? '  MEETS ' + bad.map(([a, b]) => `${a} x${b}`).join('; ') : ''}`);
      if (out && mine) { R.render = draw; for (let k = 0; k < 60 && !mine.mine; k++) await p.pump(1, 60); const g = (x, z) => cur().heightAt(x, z);
        for (const [n, side, up] of [['top', 16, 26], ['side', 20, 5]]) { const x = mine.x + Math.cos(mine.yaw) * side, z = mine.z - Math.sin(mine.yaw) * side, y = mine.y + up; cur().camera.fov = 55; cur().camera.updateProjectionMatrix();
          for (let k = 0; k < 3; k++) { Object.assign(cur().you, { x, z, yaw: Math.atan2(mine.x - x, mine.z - z), pitch: Math.atan2(mine.y + 2 - y, side), lift: y - g(x, z) - eye }); await p.pump(1, 60); } p.png(path.join(out, `${place}-${card}-${n}.png`)); }
        R.render = () => {}; }
    }
  }
  console.log(`${lain} boats lying, ${met} things met, ${none} ships with no berth, the slowest redraw ${slow.toFixed(0)} ms`); process.exit(met ? 1 : 0);
})();
