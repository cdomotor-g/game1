#!/usr/bin/env node
/**
 * A town with a railway, seen: the station with the town's name on it, the
 * signal and the buffer stop (docs/js/trackside.js), with no train, with one at
 * the platform, with one leaving and at night, and each of the three engines
 * with its own carriages and wagons, whole. FAILS when a model does not come,
 * a train is not the length its models make, its wheels do not roll, the arm is not where it should be, or the lamps stay dark at night.
 *
 *   node tools/station-proof.mjs [desk|phone]     # into docs/world/proofs/station/ (git-ignored)
 *
 * Needs Playwright and a Chromium (a machine without them gets a message, not a stack trace).
 */
import { mkdirSync, readFileSync, existsSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { join, dirname, extname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), OUT = join(ROOT, 'docs/world/proofs/station');
let chromium;
try { ({ chromium } = createRequire(import.meta.url)('playwright')); } catch (e) {
  try { ({ chromium } = createRequire(join(process.execPath, '../../lib/node_modules/'))('playwright')); } catch (e2) { /* below */ }
}
if (!chromium) { console.log('station-proof: Playwright is not installed here, so there is nothing to photograph with. tools/check-vehicles.mjs still checks the files.'); process.exit(0); }
mkdirSync(OUT, { recursive: true });
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.glb': 'model/gltf-binary', '.woff2': 'font/woff2' };
const server = createServer((q, r) => {
  const f = join(ROOT, 'docs', decodeURIComponent(q.url.split('?')[0]).replace(/\.\./g, ''));
  if (!existsSync(f) || !extname(f)) { r.writeHead(404); r.end(); return; }
  r.writeHead(200, { 'content-type': TYPES[extname(f)] || 'application/octet-stream' }); r.end(readFileSync(f));
});
await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const base = `http://127.0.0.1:${server.address().port}/world/index.html`;
let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const SIZES = { desk: { viewport: { width: 1280, height: 800 } }, phone: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true } };
const only = process.argv.slice(2).filter((a) => SIZES[a]);
const KIT = JSON.parse(readFileSync(join(ROOT, 'data/components.json'), 'utf8')), HEROES = KIT.vehicleModel.heroes.models, P = KIT.world.station, props = P.props.models, drop = props['railway-signal'].arm.dropDeg;

const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
async function run(size) {
  const page = await browser.newPage(SIZES[size]), errors = [];
  page.setDefaultTimeout(60000);
  page.on('pageerror', (e) => errors.push(e.stack || e.message));
  await page.addInitScript(() => {
    localStorage.setItem('game1.world.look', JSON.stringify({ look: 'brass', sound: false }));
    localStorage.setItem('game1.world.tutorial', JSON.stringify({ on: false, steps: false, tips: false, callouts: false, step: 99, seen: {} }));
  });
  await page.route('**/fresh.js*', (r) => r.fulfill({ contentType: 'text/javascript', body: '' }));   // it reloads a page it has not seen before, in the middle of the proof
  await page.goto(`${base}?seed=5&place=vale&beside=0&far=1&heroes=1`);
  await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current); await page.waitForTimeout(1500);
  /* a town with a depot, a finished line and a dozen buildings round it */
  await page.evaluate(() => {
    const w = window.World.current, t = window.WorldPage.table(), T = window.Table, D = window.GameData; if (w.skipDice) { w.skipDice(); w.skipDice(); }
    t.holds = [];
    const r = D.raw.places.routes.find((x) => x.between.includes(t.seats[0].place)), own = t.seats[0].town;
    for (const s of t.seats) if (!window.Engine.ownedBuilding(s.town, 'rail-depot')) s.town.buildings.push({ id: 'rail-depot', uid: `proof-${s.name}`, wear: 0 });
    T.railsOf(t, r.id).fill(0); T.roadsOf(t, r.id).fill(0);
    for (const b of D.raw.buildings.buildings.filter((x) => x.id !== 'rail-depot' && !x.requiresTerrain).slice(0, 12)) own.buildings.push({ id: b.id, uid: `proof-${b.id}`, wear: 0 });
    own.vehicles = []; own.trader = null; window.WorldPage.hide(); w.refresh();
    window.__run = (share, home, load) => {
      const far = r.between.find((x) => x !== t.seats[0].place), n = T.railsOf(t, r.id).length;
      own.trader = share === null ? null : { mode: 'train', route: r.id, from: home ? far : t.seats[0].place, to: home ? t.seats[0].place : far, at: null, legsLeft: Math.max(1, Math.round(n * share)), plan: Array(n).fill(1), load: load || {} };
      w.refresh();
    };
  });
  const state = () => page.evaluate(() => window.World.current.trackside());
  /** Wait for the arm to be where it is going: a slow machine draws few frames, and it moves by frames. */
  const armAt = (deg) => page.waitForFunction((d) => { const a = window.World.current.trackside(); return a && Math.abs(a.arm - d) < 0.5; }, deg).catch(() => null);
  /** Stand somewhere and look at a point. */
  const from = async (x, z, tx, tz, up = 0) => { await page.evaluate(([a, b, c, d, u]) => { const y = window.World.current.you; y.x = a; y.z = b; y.yaw = Math.atan2(c - a, d - b); y.pitch = u; }, [x, z, tx, tz, up]); await page.waitForTimeout(900); };
  const shot = async (n) => {
    await page.evaluate(() => { const b = [...document.querySelectorAll('button')].find((x) => x.textContent.trim() === 'Carry on' && x.offsetParent); if (b) b.click(); window.WorldPage.hide(); });   // the page's own word about the place, over the picture
    await page.waitForTimeout(400); await page.screenshot({ path: join(OUT, `${size}-${n}.png`) });
  };
  /** From above, by a camera of its own. */
  const above = async (n, cam, look) => {
    const d = await page.evaluate(([c, l]) => { const w = window.World.current, k = new window.THREE.PerspectiveCamera(45, 1.6, 0.1, 600); k.position.set(...c); k.lookAt(...l); w.renderer.render(w.scene, k); return w.renderer.domElement.toDataURL('image/png'); }, [cam, look]);
    writeFileSync(join(OUT, `${size}-${n}.png`), Buffer.from(d.split(',')[1], 'base64'));
  };
  /** The train on view: which models it wears, its length and where it stands; null while files are coming. */
  const train = () => page.evaluate(() => { let g = null; window.World.current.scene.traverse((o) => { const v = o.userData && o.userData.vehicle; if (v && v.kind === 'train' && o.visible) g = o; }); if (!g) return null; const v = g.userData.vehicle, p = g.getWorldPosition(new window.THREE.Vector3()); return { worn: v.worn || [], length: v.length, x: p.x, z: p.z, wheels: v.wheels.length, turned: v.wheels.map((w) => w.rotation.x), glow: v.glows.length ? v.glows[0].emissiveIntensity : 0 }; });
  const worn = () => page.waitForFunction(() => { let n = 0; window.World.current.scene.traverse((o) => { const v = o.userData && o.userData.vehicle; if (v && v.kind === 'train') n = (v.worn || []).length; }); return n >= 4; }).catch(() => null);
  const X = P.trackX, S = props.station, G = props['railway-signal'];
  await page.waitForFunction((n) => { const s = window.World.current.trackside(); return s && s.stood === n; }, Object.keys(props).length).catch(() => null);
  let s = await state();
  check(`${size}: all three models stand`, s && s.stood === Object.keys(props).length, JSON.stringify(s));
  check(`${size}: with no train the signal's arm is level`, s && s.arm === 0);
  await from(0, 0, X + 3, S.z, 0.02); await shot('town');
  await from(X, P.endZ + 8, X, P.endZ - 6, -0.12); await shot('buffer-stop');
  await from(X + 6, G.z + 11, X + G.fromTrackM, G.z, 0.16); await shot('signal-stop');
  await above('above', [18, 26, 14], [X + 4, 0, -20]);
  await page.evaluate(() => { const o = window.WorldPage.table().seats[0].town; o.vehicles = ['train']; o.vehicleCards = { train: 'reach-flyer' }; window.World.current.refresh(); });
  await worn();
  await from(X + 1.4, P.endZ + 5, X + 1, S.z, 0.0); await shot('platform');
  await above('at-platform', [X - 7, 7, 4], [X + 1, 1.5, -16]);
  await page.evaluate(() => window.__run(0.75, false)); await armAt(drop); await page.waitForTimeout(1500);
  s = await state();
  check(`${size}: a train on the line drops it`, s && Math.abs(s.arm - drop) < 0.5, JSON.stringify(s));
  await from(X + 6, G.z + 11, X + G.fromTrackM, G.z, 0.16); await shot('signal-go');
  await above('leaving', [X + 16, 9, G.z + 22], [X, 2, G.z]);
  /* each engine with its own train: whole at the platform, then out on the line; the load is what its trader carries */
  for (const [id, load] of [['reach-flyer', {}], ['steppe-hauler', { logs: 6, bread: 1 }], ['old-smoke', { coal: 5 }]]) {
    const m = HEROES[id], want = m.lengthM + m.cars.reduce((a, c) => a + HEROES[c].lengthM, 0);
    await page.evaluate((e) => { window.__run(null); window.WorldPage.table().seats[0].town.vehicleCards = { train: e }; window.World.current.refresh(); }, id);
    await page.waitForTimeout(500); await worn(); await page.waitForTimeout(1200);
    let v = await train();
    check(`${size}: ${id} stands with its own ${m.cars.length} behind it`, v && v.worn.slice().sort().join() === [id, ...m.cars].sort().join(), v && v.worn.join(', '));
    check(`${size}: ${id} is as long as its models`, v && Math.abs(v.length - want) < 0.05, v && `${v.length.toFixed(2)} of ${want.toFixed(2)} m, nose at ${v.z.toFixed(1)}, signal at ${G.z}`);
    if (v) { const mid = v.z + v.length / 2; await above(`${id}-platform`, [X - 17, 5.5, mid + 2], [X, 1.4, mid]); await above(`${id}-cars`, [X - 9, 3.6, P.endZ - 8], [X, 1.5, P.endZ - 10.5]); }
    await page.evaluate(([l]) => window.__run(0.75, false, l), [load]); await page.waitForTimeout(500); await worn();
    const a = await train(); await page.waitForTimeout(2500); const b = await train();
    check(`${size}: ${id}'s wheels roll`, a && b && a.wheels === b.wheels && (a.z === b.z || b.turned.every((r, i) => r !== a.turned[i])), b && `${b.wheels} wheels, moved ${(b.z - a.z).toFixed(1)} m`);
    await page.waitForTimeout(6000); v = await train();
    if (v) { const mid = v.z + v.length / 2; await above(`${id}-line`, [X + 17, 5.5, mid - 4], [X, 1.4, mid]); }
  }
  await page.evaluate(() => { window.WorldPage.table().seats[0].town.vehicleCards = { train: 'reach-flyer' }; window.__run(null); window.World.current.sky('night'); }); await armAt(0); await worn(); await page.waitForTimeout(4000);
  { const v = await train(); check(`${size}: the train's windows light after dark`, v && v.glow > 0.3, v && `${v.glow}`); if (v) await above('night-train', [X - 11, 3.5, P.endZ + 2], [X, 1.5, P.endZ - 11]); }
  await from(0, -2, X + 3, S.z, 0.02); await shot('night');
  await from(X, P.endZ + 8, X, P.endZ - 6, 0.02); await shot('night-lamps');
  check(`${size}: and when it is in, the arm is level again`, (await state()).arm === 0);
  check(`${size}: the page threw nothing`, !errors.length, errors.join(' | ').slice(0, 500));
  await page.close();
}
try { await Promise.all((only.length ? only : Object.keys(SIZES)).map(run)); } finally { await browser.close(); server.close(); }
console.log(failed ? `\n${failed} check(s) failed` : '\nall station-proof checks pass; photographs in docs/world/proofs/station/');
process.exit(failed ? 1 : 0);
