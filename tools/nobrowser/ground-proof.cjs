#!/usr/bin/env node
/*
 * The ground of the 3D game, photographed with no browser (page.cjs) from the same few spots every
 * time, so a change can be set beside what stood before it. The first run finds the spots (open ground
 * of each kind near the town, a shore, the town's own paths) and keeps them in spots.json beside the
 * pictures; a later run given the same folder's file stands in the same places.
 *
 *   GL2=<folder>/node_modules/gl xvfb-run -a node tools/nobrowser/ground-proof.cjs <folder> [view ...]
 *
 * A view is a line of VIEWS below by its name; with none, all of them. Q=ground=old photographs the ground
 * as it was, LEVEL=high another detail level, SPOTS=<file> another run's spots. Look at every picture.
 */
const { open } = require('./page.cjs'), fs = require('fs'), path = require('path');
const out = process.argv[2], want = process.argv.slice(3);
if (!out) { console.error('Say which folder the pictures go in.'); process.exit(1); }
fs.mkdirSync(out, { recursive: true });
/* place, what lies underfoot (a cover, shore, path or town), and the light and weather */
const VIEWS = {
  meadow: { place: 'vale', of: 'meadow' }, forest: { place: 'vale', of: 'forest' }, path: { place: 'vale', of: 'path' }, shore: { place: 'vale', of: 'shore' }, town: { place: 'vale', of: 'town' },
  'meadow-low': { place: 'vale', of: 'meadow', low: true },
  'rain-path': { place: 'vale', of: 'path', weather: 'rain' }, 'rain-meadow': { place: 'vale', of: 'meadow', weather: 'rain' }, 'dusk-town': { place: 'vale', of: 'town', sky: 'dusk' }, 'night-path': { place: 'vale', of: 'path', sky: 'night' }, 'snow-meadow': { place: 'vale', of: 'meadow', weather: 'snow' },
  dry: { place: 'athens', of: 'dry-grass' }, hill: { place: 'athens', of: 'hill' },
  sand: { place: 'benghazi', of: 'sand' }, beach: { place: 'benghazi', of: 'shore' },
  rock: { place: 'zaghouan', of: 'rock' }, scrub: { place: 'stellenbosch', of: 'scrub' }, marsh: { place: 'nafpaktos', of: 'marsh' },
  phone: { place: 'vale', of: 'path', phone: true }, 'phone-sand': { place: 'benghazi', of: 'shore', phone: true }, 'phone-rain': { place: 'vale', of: 'path', phone: true, weather: 'rain' },
};
const keep = process.env.SPOTS || path.join(out, 'spots.json'), spots = fs.existsSync(keep) ? JSON.parse(fs.readFileSync(keep)) : {};
const names = (want.length ? want : Object.keys(VIEWS)).filter((n) => VIEWS[n]);
let bad = 0;

/** Open ground of this kind near the town, clear of trees, looking the way it runs furthest. */
function find(of, sg, clear, trees) {
  if (of === 'town') return [0, 22, 0, -0.1];
  if (of === 'path') return [1.2, -9, 0.12, -0.3];
  const id = (x, z) => sg.covers[sg.coverAt(x, z)].id, H = sg.heightAt, all = [];
  for (let k = 0; k < 9000; k++) {
    const a = k * 2.39996, r = (of === 'meadow' ? 14 : 30) + 80 * Math.sqrt(k / 9000), x = Math.cos(a) * r, z = Math.sin(a) * r;
    if (Math.abs(x) < 6 && z < 10) continue;
    const here = id(x, z); if (of === 'shore' || of === 'hill' ? here === 'water' : here !== of) continue;
    const near = Math.min(99, ...trees.map((t) => Math.hypot(t.x - x, t.z - z))); if (near < 2.2) continue;
    for (let w = 0; w < 12; w++) {
      const yaw = (w / 12) * Math.PI * 2, fx = Math.sin(yaw), fz = Math.cos(yaw), at = (d) => id(x + fx * d, z + fz * d); let s = 0;
      if (of === 'shore') { if ([1, 2.5].some((d) => at(d) === 'water') || ![7, 9, 12, 18, 26].every((d) => at(d) === 'water')) continue; s = 20 - Math.abs(H(x, z) - sg.seaY) * 2; }
      else if (of === 'hill') s = H(x + fx * 25, z + fz * 25) - H(x, z);
      else { for (let d = 1; d < 22; d++) { if (at(d) !== of) break; s = d; } }
      for (const t of trees) { const dx = t.x - x, dz = t.z - z, f = dx * fx + dz * fz, sd = Math.abs(dx * fz - dz * fx); if (f > 0 && f < 9 && sd < 1.2 + f * 0.35) s -= 3; }
      s -= r * 0.02; all.push({ s, v: [x, z, yaw, of === 'hill' ? 0.02 : of === 'shore' ? -0.22 : -0.34] });
    }
  }
  /* the first of the best that nothing stands in: the ground, not a wall or a yard, is what the eye meets */
  const best = all.sort((a, b) => b.s - a.s).filter((_, k) => k % 7 === 0).slice(0, 400).find((q) => clear(...q.v));
  return best && best.v.map((v) => Math.round(v * 100) / 100);
}

async function game(v) {
  const store = { 'game1.world.tutorial': '{"on":false}', 'game1.world.weather': v.weather || 'clear' }; if (!v.phone) store['game1.world.detail'] = process.env.LEVEL || 'normal';
  const p = await open(`?seed=6&hero=athena&place=${v.place}${process.env.Q ? `&${process.env.Q}` : ''}`, v.phone ? { w: 390, h: 780, dpr: 1.25, touch: true, store } : { w: 1280, h: 800, store });
  const W = p.W, cur = () => W.World.current; let sg = null; const was = W.Ground.stage; W.Ground.stage = (...a) => { const s = was(...a); sg = sg || s; return s; };
  for (let k = 0; k < 80 && !cur(); k++) await p.pump(1, 60);
  for (let k = 0; k < 14; k++) { cur().skipDice(); await p.pump(1, 30); }
  const sig = () => { let n = 0; cur().scene.traverse((o) => { if (o.userData.sculpted) n++; }); return n; };
  for (let k = 0, last = -1; k < 25 && sig() !== last; k++) { last = sig(); await p.pump(2, 60); }
  const clear = (x, z, yaw) => {
    const T = W.THREE, y = sg.heightAt(x, z) + 1.6, list = []; cur().scene.traverse((o) => { if (o.isMesh && !o.isInstancedMesh && o.visible) list.push(o); });
    return [[0, 0.9], [0, 0.35], [-0.35, 0.3], [0.35, 0.3], [0, 0.15]].every(([side, down]) => {
      const h = new T.Raycaster(new T.Vector3(x, y, z), new T.Vector3(Math.sin(yaw + side), -down, Math.cos(yaw + side)).normalize(), 0, 60).intersectObjects(list, false).filter((q) => q.object.material.visible !== false)[0];
      return h && h.object.receiveShadow && h.object.geometry.attributes.position.count > 30000;
    });
  };
  return { p, W, cur, sg: () => sg, clear };
}
/** What a view costs: the middle of 15 draws in milliseconds, its triangles and its draw calls. The machine draws without a graphics card, so only two runs side by side mean anything. */
async function time(g, n) {
  const R = g.cur().renderer, was = R.render, gl = R.getContext(), px = new Uint8Array(4), ms = []; let tri = 0, calls = 0;
  R.render = function (...a) { const t = process.hrtime.bigint(); was.apply(R, a); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); ms.push(Number(process.hrtime.bigint() - t) / 1e6); tri = R.info.render.triangles; calls = R.info.render.calls; };
  await g.p.pump(13, 20); R.render = was;
  console.log(`cost ${n}: ${ms.sort((x, y) => x - y)[ms.length >> 1].toFixed(0)} ms, ${Math.round(tri / 1000)}k triangles, ${calls} calls, ${R.info.memory.textures} textures`);
}
const groups = new Map();
for (const n of names) { const v = VIEWS[n], g = [v.place, !!v.phone].join(); groups.set(g, [...(groups.get(g) || []), n]); }
(async () => {
  for (const list of groups.values()) {
    const g = await game({ ...VIEWS[list[0]], weather: 'clear' });
    for (const n of list) {
      const v = VIEWS[n], key = `${v.place}|${v.of}`, sg = g.sg();
      if (!spots[key]) spots[key] = find(v.of, sg, g.clear, g.cur().wildList());
      if (!spots[key]) { console.log(`FAIL no ${v.of} at ${v.place}`); bad++; continue; }
      const [x, z, yaw, pitch] = spots[key], put = () => Object.assign(g.cur().you, { x, z, yaw, pitch: v.low ? -0.5 : pitch, lift: v.low ? -0.9 : 0 });
      g.cur().setWeather(v.weather || 'clear'); g.cur().sky(v.sky || 'day');
      for (let k = 0; k < (v.sky || v.weather ? 26 : 6); k++) { put(); const s = g.cur().sky3().state; if (s) { s.wet = v.weather === 'rain' ? 1 : 0; s.lying = v.weather === 'snow' ? 0.75 : 0; } await g.p.pump(1, 25); }
      put(); await g.p.pump(1, 20); g.p.png(path.join(out, `${n}.png`)); console.log('ok  ', n, spots[key].join(' '));
      if (process.env.TIME) await time(g, n);
      if (v.sky) { g.cur().sky('day'); await g.p.pump(20, 20); }
    }
    if (g.p.errs.length) { bad++; console.log('FAIL page errors:', g.p.errs.slice(0, 3).join(' | ')); }
  }
  if (!process.env.SPOTS) fs.writeFileSync(keep, JSON.stringify(spots, null, 1) + '\n');
  process.exit(bad ? 1 : 0);
})();
