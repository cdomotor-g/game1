#!/usr/bin/env node
/**
 * The wild animals of the 3D world, looked at in a browser (data/wildlife.json,
 * docs/js/wildlife.js). Nothing else here draws them, so this does:
 *
 *   1. every kind in a line-up, side on, with a metre rule, so a shape is judged
 *      against the others and against its real size;
 *   2. the Vale with its animals standing where the table counted them;
 *   3. a hunt played through the page: refused at a young one, a kept-wild kind
 *      and an animal too far off; a still animal shot; thanked and carried home
 *      as the same Table move a computer player makes; the count down by one,
 *      and the breeding stock refused the next shot.
 *
 * Writes docs/world/proofs/wildlife/ (git-ignored, like every proof). Needs the
 * pre-installed Chromium.
 *
 *   node tools/wildlife-proof.mjs
 */
import { createServer } from 'node:http';
import { readFileSync, existsSync, statSync, mkdirSync } from 'node:fs';
import { join, dirname, normalize, extname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

let chromium;
try { ({ chromium } = createRequire(import.meta.url)('playwright')); } catch (e) {
  try { ({ chromium } = createRequire(join(process.execPath, '../../lib/node_modules/'))('playwright')); } catch (e2) { /* below */ }
}
if (!chromium) { console.log('wildlife-proof: no Playwright here, so nothing was photographed.'); process.exit(0); }

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world', 'proofs', 'wildlife');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.gltf': 'model/gltf+json', '.glb': 'model/gltf-binary' };
const server = createServer((req, res) => {
  const path = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)).replace(/^(\.\.[/\\])+/, '');
  let file = join(DOCS, path);
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, 'index.html');
  if (!file.startsWith(DOCS) || !existsSync(file)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'content-type': TYPES[extname(file)] || 'application/octet-stream' });
  res.end(readFileSync(file));
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const base = `http://127.0.0.1:${server.address().port}/world/index.html`;
mkdirSync(OUT, { recursive: true });

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
const errors = [];
page.on('pageerror', (e) => errors.push(e.stack || e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });
await page.goto(`${base}?seed=7&beside=0&far=1`);
await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 30000 });
await page.waitForTimeout(2500);
const shot = (name) => page.screenshot({ path: join(OUT, `${name}.png`) });

{ // 1. the line-up: every kind, side on, on a ruled floor
  await page.evaluate(() => {
    const THREE = window.THREE, D = window.GameData.raw, kit = D.components.animalModel;
    const c = document.createElement('canvas'); c.id = 'lineup'; c.width = 2400; c.height = 1500;
    Object.assign(c.style, { position: 'fixed', left: 0, top: 0, width: '1280px', height: '800px', zIndex: 99, background: '#EDE4D1' });
    document.body.appendChild(c);
    const r = new THREE.WebGLRenderer({ canvas: c, antialias: true, preserveDrawingBuffer: true }); r.setSize(2400, 1500, false); r.outputEncoding = THREE.sRGBEncoding;
    const scene = new THREE.Scene(); scene.background = new THREE.Color('#EDE4D1');
    scene.add(new THREE.HemisphereLight(0xffffff, 0x444033, 0.55)); const sun = new THREE.DirectionalLight(0xffffff, 0.5); sun.position.set(-3, 6, 8); scene.add(sun);
    const list = D.wildlife.species, per = 7, gapX = 2.9, gapZ = 2.9;
    const labels = [];
    list.forEach((k, i) => {
      const col = i % per, row = Math.floor(i / per), x = (col - (per - 1) / 2) * gapX, z = row * gapZ;
      const g = window.Wildlife.form(THREE, k, false, kit, true); g.position.set(x, 0, -z); g.rotation.y = Math.PI / 2; scene.add(g);
      const y = window.Wildlife.form(THREE, k, true, kit, false); y.position.set(x + 0.9, 0, -z + 0.6); y.rotation.y = Math.PI / 2; scene.add(y);
      const rule = new THREE.Mesh(new THREE.BoxGeometry(1, 0.01, 0.04), new THREE.MeshBasicMaterial({ color: '#1A1714' })); rule.position.set(x, 0.005, -z + 0.9); scene.add(rule);
      labels.push({ name: k.name + (k.quarry ? '' : ' (kept wild)'), x, z });
    });
    const cam = new THREE.OrthographicCamera(-11, 11, 6.9, -6.9, 0.1, 200);
    cam.position.set(0, 9, 14); cam.lookAt(0, 0, -5.8);
    r.render(scene, cam);
    const cv = document.createElement('div'); cv.id = 'lineup-labels'; Object.assign(cv.style, { position: 'fixed', left: 0, top: 0, width: '1280px', height: '800px', zIndex: 100, pointerEvents: 'none', font: '11px Georgia, serif', color: '#1A1714' });
    for (const l of labels) { const v = new THREE.Vector3(l.x + 0.3, 0, -l.z + 1.05).project(cam); const d = document.createElement('div'); d.textContent = l.name; Object.assign(d.style, { position: 'absolute', left: `${(v.x * 0.5 + 0.5) * 1280 - 60}px`, top: `${(-v.y * 0.5 + 0.5) * 800}px`, width: '120px', textAlign: 'center' }); cv.appendChild(d); }
    const head = document.createElement('div'); head.textContent = 'Every wild animal, adult and young, side on. The black rule under each is one metre.'; Object.assign(head.style, { position: 'absolute', left: '20px', top: '12px', font: 'bold 15px Georgia, serif' }); cv.appendChild(head);
    document.body.appendChild(cv);
  });
  await page.waitForTimeout(300);
  await shot('01-lineup');
  await page.evaluate(() => { document.getElementById('lineup').remove(); document.getElementById('lineup-labels').remove(); });
}

{ // 2. the Vale's animals, where the table counted them
  const st = await page.evaluate(() => {
    const v = window.World.current, t = window.WorldPage.table(), here = t.wild[t.seats[0].place];
    const counted = Object.values(here.kinds).reduce((n, c) => n + c.n, 0), drawn = v.wild.animals().length;
    return { counted, drawn, kinds: here.kinds, region: here.region };
  });
  check('the animals stood on the page are the ones the table counts', st.counted === st.drawn, `${st.drawn} drawn, ${st.counted} counted in ${st.region}: ${Object.entries(st.kinds).map(([k, c]) => `${k} ${c.n}`).join(', ')}`);
  /* stand a little way off the nearest herd, facing it, low */
  const near = await page.evaluate(() => {
    const v = window.World.current, a = v.wild.animals().filter((x) => !x.young).sort((p, q) => Math.hypot(p.x, p.z) - Math.hypot(q.x, q.z))[0];
    if (!a) return null;
    const d = Math.hypot(a.x, a.z) || 1;
    v.you.x = a.x - (a.x / d) * 9; v.you.z = a.z - (a.z / d) * 9; v.you.yaw = Math.atan2(a.x - v.you.x, a.z - v.you.z); v.you.pitch = -0.12;
    return a.kind.id;
  });
  await page.waitForTimeout(600);
  await shot('02-near-a-herd');
  check('an animal stands somewhere on the ground', !!near, near || 'none');
  await page.evaluate(() => { const v = window.World.current; v.you.x = 0; v.you.z = 30; v.you.yaw = Math.PI; v.you.pitch = -0.25; });
  await page.waitForTimeout(400);
  await shot('03-the-vale');
}

{ // 3. a hunt, played through the page
  const r = await page.evaluate(async () => {
    const P = window.WorldPage, v = window.World.current, t = P.table(), place = t.seats[0].place;
    const out = {};
    const face = (a, dist) => { const dx = v.you.x - a.x, dz = v.you.z - a.z, d = Math.hypot(dx, dz) || 1; v.you.x = a.x + (dx / d) * dist; v.you.z = a.z + (dz / d) * dist; v.you.yaw = Math.atan2(a.x - v.you.x, a.z - v.you.z); v.you.pitch = Math.atan2(a.g.position.y + 0.4 - (v.heightAt(v.you.x, v.you.z) + 1.7), dist); a.state = 'graze'; a.speed = 0; a.stillT = 5; a.to = null; };
    const aimAt = (a, dist) => { face(a, dist); v.camera.position.set(v.you.x, v.heightAt(v.you.x, v.you.z) + 1.7, v.you.z); v.camera.lookAt(a.x, a.g.position.y + a.g.userData.animal.Hh * 0.6, a.z); v.camera.updateMatrixWorld(); return v.wild.aim(v.camera, { tableWhy: P.huntWhy }); };
    const alone = (a) => !v.wild.animals().some((b) => b !== a && Math.hypot(b.x - a.x, b.z - a.z) < 6);
    const animals = v.wild.animals();
    const young = animals.find((a) => a.young);
    if (young) out.young = aimAt(young, 12).why;
    const takeable = (a) => a.kind.quarry && !a.young && !a.hasYoung && !window.Table.wild.why(t, place, a.kind.id) && t.wild[place].kinds[a.kind.id].n > 1;
    const lastOne = animals.find((a) => a.kind.quarry && !a.young && t.wild[place].kinds[a.kind.id].n === 1);
    if (lastOne) { t.seats[0].town.tools.push({ uid: 9000, id: 'knife', size: 'small', wear: 0, max: 10 }); out.last1 = aimAt(lastOne, 8).why; t.seats[0].town.tools = t.seats[0].town.tools.filter((x) => x.uid !== 9000); }
    const roe = animals.find((a) => takeable(a) && alone(a)) || animals.find(takeable);
    /* no knife yet: the table says so before any arrow is loosed */
    const near0 = aimAt(roe, 8); out.noKnife = near0 && near0.why;
    /* The Vale has no market on the first day, so a knife is handed over for the proof - not a move, and not kept */
    t.seats[0].town.tools.push({ uid: 9001, id: 'knife', size: 'small', wear: 0, max: 10 });
    const far = aimAt(roe, 40); out.far = far && far.why;
    const before = t.wild[place].kinds[roe.kind.id].n;
    const w = aimAt(roe, 8);
    out.offer = w && w.offer; out.offerWhy = w && w.why;
    out.kind = roe.kind.id; out.before = before;
    if (w && w.offer) {
      const outcome = await new Promise((ok) => v.wild.loose(w.a, w.d, v.camera, (o) => ok(o)));
      out.outcome = outcome;
      v.you.x = roe.x + 2; v.you.z = roe.z + 2;
      out.down = !!v.wild.downInReach(v.you, 9);
      const meat = t.seats[0].town.stock.meat || 0;
      out.dressed = P.dress();
      out.meat = (t.seats[0].town.stock.meat || 0) - meat;
      out.after = t.wild[place].kinds[roe.kind.id].n;
      out.drawn = v.wild.animals().filter((a) => a.kind.id === roe.kind.id).length;
      out.next = window.Table.wild.why(t, place, roe.kind.id);
      out.total = t.wild[place].n; out.stock = window.Table.wild.breedingStock(t.wild[place].carry);
      out.last = t.seats[0].town.log.slice(-3).map((l) => l.text);
    }
    return out;
  });
  check('a young animal is never offered a shot', !young(r) || /young/i.test(r.young || ''), r.young || 'no young here this game');
  function young(x) { return x.young !== undefined; }
  check('an animal too far off is let be', /too far/.test(r.far || ''), r.far);
  check('without a knife the page says so before a shot', /Knife/.test(r.noKnife || ''), r.noKnife);
  check('a still animal in range is offered a shot once a knife is bought', !!r.offer, r.offerWhy || `${r.kind}`);
  check('a close shot is clean', r.outcome === 'clean', r.outcome);
  check('the animal lies within reach to be thanked', !!r.down);
  check('thanking it is the Table move, and its meat comes home', r.dressed && r.meat === 1, `meat +${r.meat}; ${(r.last || []).join(' / ')}`);
  check('the count is one less, and so is what stands on the ground', r.after === r.before - 1 && r.drawn === r.after, `${r.before} -> ${r.after}, ${r.drawn} drawn`);
  check('the last of a kind here is never offered a shot', !r.last1 || /last/.test(r.last1), r.last1 || 'no kind down to one here this game');
  check('down to the breeding stock, the next is refused', r.total > r.stock ? !r.next : /breeding stock/.test(r.next || ''), r.next || `game (wild animals) ${r.total} above its breeding stock of ${r.stock}`);
  await page.waitForTimeout(400);
  await shot('04-after-the-hunt');
}

{ // the field book
  await page.evaluate(() => window.WorldPage.show({ kind: 'fieldbook' }));
  await page.waitForTimeout(300);
  await shot('05-field-book');
  check('the field book lists the region\'s kinds, its feral herds, and both codes', await page.evaluate(() => {
    const t = window.WorldPage.table(), n = Object.keys(t.wild[t.seats[0].place].kinds).length, txt = document.getElementById('panel').textContent;
    return document.querySelectorAll('#panel .row').length === n && /hunter's code/i.test(txt) && /herder's code/i.test(txt);
  }));
}

{ // 8. caught alive (data/husbandry.json, P-56): refused, roped, led home on the rope, penned with E, fed until tame
  /* the journal's first note and the tutorial would stand in front of every photograph: put them away, as a player would */
  const clear = () => page.evaluate(() => { window.WorldPage.hide(); for (const sel of ['[data-jr="close"]', '[data-tc="off"]']) { const b = document.querySelector(sel); if (b) b.click(); } });
  await clear();
  /* where the pasture stands, and a camera on its new stock from outside the fence */
  const pasture = () => page.evaluate(() => {
    const v = window.World.current, THREE = window.THREE;
    const m = v.picks().find((o) => o.userData && o.userData.kind === 'building' && o.userData.id === 'pasture');
    if (!m) return null;
    const b = new THREE.Box3().setFromObject(m), c = b.getCenter(new THREE.Vector3());
    return { x: c.x, z: c.z, r: Math.max(b.max.x - b.min.x, b.max.z - b.min.z) / 2 };
  });
  const lookInPen = (c) => page.evaluate((c) => {
    const v = window.World.current, g = v.wild.penGroup.children[0];
    if (!g) return false;
    const bx = g.position.x, bz = g.position.z;
    let dx = bx - c.x, dz = bz - c.z, d = Math.hypot(dx, dz);
    if (d < 0.5) { dx = 1; dz = 0; d = 1; }
    /* from above the rail: a lift is the page's own way to raise the eye */
    v.you.x = bx + (dx / d) * 7; v.you.z = bz + (dz / d) * 7; v.you.lift = 3.5;
    v.you.yaw = Math.atan2(bx - v.you.x, bz - v.you.z);
    v.you.pitch = Math.atan2(g.position.y + 0.6 - (v.heightAt(v.you.x, v.you.z) + 1.7 + 3.5), 7);
    return true;
  }, c);
  const face = `(a, dist) => { const v = window.World.current; const dx = v.you.x - a.x, dz = v.you.z - a.z, d = Math.hypot(dx, dz) || 1; v.you.x = a.x + (dx / d) * dist; v.you.z = a.z + (dz / d) * dist; v.you.yaw = Math.atan2(a.x - v.you.x, a.z - v.you.z); for (const b of v.wild.animals()) if (b === a || (b.state !== 'led' && Math.hypot(b.x - a.x, b.z - a.z) < 12)) { b.state = 'graze'; b.speed = 0; b.stillT = 5; b.to = null; } v.camera.position.set(v.you.x, v.heightAt(v.you.x, v.you.z) + 1.7, v.you.z); v.camera.lookAt(a.x, a.g.position.y + a.g.userData.animal.Hh * 0.6, a.z); v.camera.updateMatrixWorld(); return v.wild.aimCatch(v.camera, { tableWhy: window.WorldPage.catchWhy }); }`;
  const pre = await page.evaluate((f) => {
    const face = eval(f), P = window.WorldPage, v = window.World.current, list = v.wild.animals();
    const horse = list.find((a) => a.kind.id === 'feral-horse' && !a.young), deer = list.find((a) => a.kind.id === 'roe-deer' && !a.young);
    const out = { horse: !!horse };
    if (deer) out.deer = face(deer, 8);
    if (horse) { const c = face(horse, 8); out.bare = c && (c.lassoWhy || (c.lasso ? 'offered' : '')); }
    /* the Vale has no pasture, lasso or grain on the first day, so they are handed over for the proof - not moves */
    const tw = P.table().seats[P.me()].town;
    tw.buildings.push({ uid: 9100, id: 'pasture' }); tw.tools.push({ uid: 9101, id: 'lasso', size: 'small', wear: 0, max: 99 });
    tw.stock.grain = (tw.stock.grain || 0) + 30; tw.effort = Math.max(tw.effort, 40);
    v.refresh();
    return out;
  }, face);
  check('a deer is never offered the lasso: it cannot be tamed', pre.deer === null, String(pre.deer));
  check('with no pasture the lasso is refused, and the page says why', /Pasture/.test(pre.bare || ''), pre.bare);
  /* throw until one holds: the roll is the market's, so it fails too, and a missed animal runs */
  let held = null, throws = 0;
  for (; throws < 12 && !held; throws++) {
    const ok = await page.evaluate((f) => {
      const face = eval(f), v = window.World.current, all = v.wild.animals(), list = all.filter((a) => a.kind.id === 'feral-horse' && !a.young && !a.led && !all.some((y) => y.mother === a));
      if (!list.length) return `no feral horse without young standing: ${all.map((a) => `${a.kind.id}${a.young ? '(young)' : ''}:${a.state}`).join(', ')}`;
      const c = face(list[0], 7);
      if (!c || !c.lasso) return c ? c.lassoWhy : 'nothing under the crosshair';
      window.__catches = window.WorldPage.table().seats[window.WorldPage.me()].town.catches || 0;
      window.WorldPage.lasso('one'); return true;
    }, face);
    if (ok !== true) { held = { why: ok }; break; }
    await page.waitForFunction(() => (window.WorldPage.table().seats[window.WorldPage.me()].town.catches || 0) > window.__catches, null, { timeout: 15000 });
    await page.waitForTimeout(300);
    held = await page.evaluate(() => { const tw = window.WorldPage.table().seats[window.WorldPage.me()].town; return tw.led.length ? { n: tw.led.length, toast: document.getElementById('toast').textContent } : null; });
  }
  check('a thrown loop holds as the roll says, and the horse is on the rope', held && held.n === 1, held ? (held.why || `${throws} throw(s): ${held.toast}`) : `${throws} throws, none held`);
  /* lead it home: walk out onto the open ground before the pasture, let it come up behind, and turn round to look at it */
  const at = await pasture();
  await page.evaluate((c) => { const v = window.World.current, dx = v.you.x - c.x, dz = v.you.z - c.z, d = Math.hypot(dx, dz) || 1; v.you.x = c.x + (dx / d) * (c.r + 14); v.you.z = c.z + (dz / d) * (c.r + 14); }, at);
  await page.waitForFunction(() => { const v = window.World.current, a = v.wild.animals().find((x) => x.led); return a && Math.hypot(a.x - v.you.x, a.z - v.you.z) < 5; }, null, { timeout: 30000 }).catch(() => {});
  await clear();
  await page.evaluate(() => { const v = window.World.current, a = v.wild.animals().find((x) => x.led); if (a) { let d = Math.hypot(a.x - v.you.x, a.z - v.you.z) || 1; const back = Math.max(0, 6 - d); v.you.x -= ((a.x - v.you.x) / d) * back; v.you.z -= ((a.z - v.you.z) / d) * back; d = Math.hypot(a.x - v.you.x, a.z - v.you.z); v.you.yaw = Math.atan2(a.x - v.you.x, a.z - v.you.z); v.you.pitch = Math.atan2(a.g.position.y + 0.5 - (v.heightAt(v.you.x, v.you.z) + 1.7), d); } });
  await page.waitForTimeout(500);
  await shot('08-on-the-rope');
  /* walk to the pasture and press E */
  await page.evaluate((c) => {
    const v = window.World.current, reach = window.GameData.raw.components.world.reach;
    const dx = v.you.x - c.x, dz = v.you.z - c.z, d = Math.hypot(dx, dz) || 1;
    v.you.x = c.x + (dx / d) * (c.r + reach * 0.4); v.you.z = c.z + (dz / d) * (c.r + reach * 0.4);
    v.you.yaw = Math.atan2(c.x - v.you.x, c.z - v.you.z); v.you.pitch = -0.35;
  }, at);
  await page.waitForTimeout(2500);
  await page.keyboard.press('e');
  await page.waitForTimeout(800);
  const pen = await page.evaluate(() => {
    const P = window.WorldPage, tw = P.table().seats[P.me()].town, v = window.World.current;
    return { led: tw.led.length, taming: tw.taming.map((h) => `${h.kind} ${h.nights}/${h.need}`), drawn: v.wild.penned(), toast: document.getElementById('toast').textContent };
  });
  check('E at the pasture pens it: new stock, drawn in the pasture in a halter', at && pen.led === 0 && pen.taming.length === 1 && pen.drawn === 1, `${pen.toast} ${pen.taming.join(', ')}; ${pen.drawn} drawn`);
  await clear(); await lookInPen(at);
  await page.waitForTimeout(800);
  await shot('09-in-the-pen');
  await page.evaluate(() => { window.World.current.you.lift = 0; });
  await page.evaluate(() => window.WorldPage.show({ kind: 'building', id: 'pasture', uid: 9100 }));
  await page.waitForTimeout(300);
  await shot('10-the-pasture-sheet');
  await page.evaluate(() => window.WorldPage.hide());
  /* the nights: fed, and tame */
  const need = await page.evaluate(() => { const tw = window.WorldPage.table().seats[window.WorldPage.me()].town; return tw.taming[0] ? tw.taming[0].need - tw.taming[0].nights : 0; });
  for (let k = 0; k < need; k++) {
    const r0 = await page.evaluate(() => { window.WorldPage.endDay(); return window.WorldPage.table().round; });
    await page.waitForFunction((r) => window.WorldPage.table().round > r && document.getElementById('n-day'), r0, { timeout: 15000 });
    await page.waitForTimeout(300);
    if (k === 0) await shot('11-the-night');
    await page.evaluate(() => document.getElementById('n-day').click());
    await page.waitForTimeout(900);
  }
  const tame = await page.evaluate(() => {
    const P = window.WorldPage, tw = P.table().seats[P.me()].town;
    return { taming: tw.taming.length, horse: tw.stock.horse || 0, drawn: window.World.current.wild.penned(), log: tw.log.filter((l) => /Tame:/.test(l.text)).map((l) => l.text) };
  });
  check('fed through its nights, it is tame: a horse in the stockpile, drawn without its halter', tame.taming === 0 && tame.horse === 1 && tame.drawn === 1, `${tame.log.join(' ')} (${tame.drawn} drawn)`);
  await clear(); await lookInPen(at);
  await page.waitForTimeout(800);
  await shot('12-tame');
  await page.evaluate(() => { window.World.current.you.lift = 0; });
}

{ // a port on the region board: counted off its own real ground, its region's own kinds
  await page.evaluate(() => { window.WorldPage.hide(); window.World.current.visit('fez', null); });
  await page.waitForFunction(() => window.World.current.hasGround() && window.World.current.at() === 'fez', null, { timeout: 20000 });
  await page.waitForTimeout(800);
  const p = await page.evaluate(() => {
    const v = window.World.current, list = v.wild.animals();
    const a = list.filter((x) => !x.young).sort((q, r) => Math.hypot(q.x, q.z) - Math.hypot(r.x, r.z))[0];
    if (a) { const d = Math.hypot(a.x, a.z) || 1; v.you.x = a.x - (a.x / d) * 10; v.you.z = a.z - (a.z / d) * 10; v.you.yaw = Math.atan2(a.x - v.you.x, a.z - v.you.z); v.you.pitch = -0.1; }
    return { n: list.length, kinds: [...new Set(list.map((x) => x.kind.id))] };
  });
  await page.waitForTimeout(600);
  await shot('06-fez');
  check('a port is counted off its own ground, with its own region\'s animals', p.n > 0 && p.kinds.every((k) => ['barbary-sheep', 'wild-boar', 'rabbit', 'barbary-macaque'].includes(k)), `${p.n} at Fez: ${p.kinds.join(', ')}`);
}

{ // Tunis: its own region now, with Tunisia's animals (it was counted as Italian before the board was put right)
  await page.evaluate(() => window.World.current.visit('tunis', null));
  await page.waitForFunction(() => window.World.current.hasGround() && window.World.current.at() === 'tunis', null, { timeout: 20000 });
  await page.waitForTimeout(800);
  const p = await page.evaluate(() => {
    const v = window.World.current, list = v.wild.animals();
    const a = list.filter((x) => !x.young).sort((q, r) => Math.hypot(q.x, q.z) - Math.hypot(r.x, r.z))[0];
    if (a) { const d = Math.hypot(a.x, a.z) || 1; v.you.x = a.x - (a.x / d) * 9; v.you.z = a.z - (a.z / d) * 9; v.you.yaw = Math.atan2(a.x - v.you.x, a.z - v.you.z); v.you.pitch = -0.1; }
    return { n: list.length, region: window.Table.wild.regionOf(v.earth()).id, kinds: [...new Set(list.map((x) => x.kind.id))] };
  });
  await page.waitForTimeout(600);
  await shot('07-tunis');
  check('Tunis is Tunisia\'s, with Tunisia\'s animals', p.region === 'tunisia' && p.kinds.every((k) => ['wild-boar', 'cape-hare', 'barbary-partridge', 'barbary-stag'].includes(k)), `${p.n} at Tunis (${p.region}): ${p.kinds.join(', ')}`);
}

{ // 4. the sculpted bodies (components.json animalModel.heroes): every kind that wears one, built beside it
  const m = await page.evaluate(async () => {
    const THREE = window.THREE, D = window.GameData.raw, kit = D.components.animalModel;
    const kinds = [...D.wildlife.species.filter((k) => k.hero), ...D.husbandry.stock.filter((k) => k.hero).map((k) => ({ ...k, name: `${k.id[0].toUpperCase()}${k.id.slice(1)} (kept)` }))];
    const W = 2800, Hh = 1800, cols = 3, rows = Math.ceil(kinds.length / cols), cw = W / cols, ch = Hh / rows;
    const c = document.createElement('canvas'); c.id = 'sculpt'; c.width = W; c.height = Hh;
    Object.assign(c.style, { position: 'fixed', left: 0, top: 0, width: '1400px', height: '900px', zIndex: 99 });
    document.body.appendChild(c);
    const r = new THREE.WebGLRenderer({ canvas: c, antialias: true, preserveDrawingBuffer: true }); r.setSize(W, Hh, false); r.outputEncoding = THREE.sRGBEncoding;
    r.setScissorTest(true); r.autoClear = false; r.setClearColor('#E8E1CF'); r.clear();
    const t0 = performance.now();
    const get = async (k, young, male, roll, look) => { for (let i = 0; i < 600; i++) { const h = window.Wildlife.hero(THREE, k, young, kit, look || 'fur', 'models/animals/', male, roll); if (h) return h; await new Promise((s) => setTimeout(s, 100)); } return null; };
    const info = (g) => { let meshes = 0, tris = 0; g.traverse((o) => { if (o.isMesh) { meshes++; const gg = o.geometry; tris += (gg.index ? gg.index.count : gg.attributes.position.count) / 3; } }); return { meshes, tris: Math.round(tris) }; };
    const out = { kinds: [], missing: [] }, labels = [];
    for (let i = 0; i < kinds.length; i++) {
      const k = kinds[i], col = i % cols, row = Math.floor(i / cols);
      const sc = new THREE.Scene(); sc.add(new THREE.HemisphereLight(0xffffff, 0x556644, 0.65)); const sn = new THREE.DirectionalLight(0xfff2d8, 0.85); sn.position.set(-3, 7, 8); sc.add(sn);
      const built = window.Wildlife.form(THREE, k, false, kit, true);
      const items = [built, await get(k, false, true, 0.1), await get(k, false, false, 0.9), await get(k, true, false, 0.4)];
      if (items.some((g) => !g)) out.missing.push(k.id);
      let x = 0; const gap = k.form.length * 1.25;
      items.forEach((g) => { if (!g) return; g.position.set(x, 0, 0); g.rotation.y = Math.PI / 2; sc.add(g); const A = g.userData.animal.hero; if (A) { A.act.idle.play(); A.cur = A.act.idle; A.mixer.update(1); } x += gap; });
      const rule = new THREE.Mesh(new THREE.BoxGeometry(1, 0.01, 0.03), new THREE.MeshBasicMaterial({ color: '#1A1714' })); rule.position.set(-0.3, 0.005, 0.8); sc.add(rule);
      const half = (x + gap * 0.3) / 2, hh = half / (cw / ch), cx = x / 2 - gap * 0.45;
      const cam = new THREE.OrthographicCamera(-half, half, hh, -hh, 0.1, 100); cam.position.set(cx, hh * 0.8, 20); cam.lookAt(cx, hh * 0.8, 0);
      r.setViewport(col * cw, Hh - (row + 1) * ch, cw, ch); r.setScissor(col * cw, Hh - (row + 1) * ch, cw, ch); r.render(sc, cam);
      labels.push({ t: `${k.name}: built · then sculpted male · female · young`, x: (col * cw) / 2, y: (row * ch) / 2 });
      if (items[1]) out.kinds.push({ id: k.id, built: info(built), sculpted: info(items[1]), model: items[1].userData.animal.hero.id });
    }
    out.loadMs = Math.round(performance.now() - t0);
    const box = document.createElement('div'); box.id = 'sculpt-label';
    for (const l of labels) { const d = document.createElement('div'); d.textContent = l.t; Object.assign(d.style, { position: 'fixed', zIndex: 100, left: `${l.x + 8}px`, top: `${l.y + 6}px`, font: 'bold 12px Georgia, serif', color: '#1A1714' }); box.appendChild(d); }
    const head = document.createElement('div'); head.textContent = 'Every kind that wears a sculpted body. The black rule under each is one metre.'; Object.assign(head.style, { position: 'fixed', zIndex: 100, left: '8px', bottom: '8px', font: 'bold 14px Georgia, serif' }); box.appendChild(head);
    document.body.appendChild(box);
    /* the clip a body plays, stepped hard, for its cost */
    const s = await get(kinds[0], false, true, 0.1), A = s.userData.animal.hero; A.act.walk.play(); A.cur = A.act.walk;
    const t1 = performance.now(); for (let i = 0; i < 2000; i++) A.mixer.update(0.016); out.mixerMs = (performance.now() - t1) / 2000;
    out.clips = Object.keys(A.act);
    return out;
  });
  check('every kind with a sculpted body gets one, male, female and young', m.missing.length === 0 && m.kinds.length > 0, m.missing.length ? `missing: ${m.missing.join(', ')}` : `${m.kinds.length} kinds: ${m.kinds.map((k) => `${k.id} (${k.model})`).join(', ')}; ${m.loadMs} ms to fetch and read`);
  check('each plays every clip the data names', ['idle', 'walk', 'run', 'graze', 'down'].every((c) => m.clips.includes(c)), m.clips.join(', '));
  const heavier = m.kinds.filter((k) => k.sculpted.meshes >= k.built.meshes);
  check('a sculpted body is fewer pieces to draw than the built one', heavier.length === 0, `${m.kinds.map((k) => `${k.id} ${k.built.meshes}->${k.sculpted.meshes}`).join(', ')}; a moving body costs ${m.mixerMs.toFixed(3)} ms a frame`);
  await page.waitForTimeout(300);
  await page.setViewportSize({ width: 1400, height: 900 });
  await shot('13-sculpted');
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.evaluate(() => { document.getElementById('sculpt').remove(); document.getElementById('sculpt-label').remove(); });

  /* in the world: on by default, every kind that has one wears it and plays the clip for what it is doing; ?sculpt=off draws them all built */
  for (const q of ['', '&sculpt=off']) {
    const p2 = await browser.newPage({ viewport: { width: 1280, height: 800 } });
    const errs2 = [];
    p2.on('pageerror', (e) => errs2.push(e.stack || e.message));
    p2.on('console', (c) => { if (c.type() === 'error' && !/favicon/.test(c.text())) errs2.push(c.text()); });
    await p2.goto(`${base}?seed=7&beside=0&far=1${q}`);
    await p2.waitForFunction(() => window.World && window.World.current && window.World.current.wild.animals().length > 0, null, { timeout: 90000 });
    await p2.waitForTimeout(1500);
    const w = await p2.evaluate(async (off) => {
      const v = window.World.current, sculpted = (a) => !!a.g.userData.animal.hero;
      /* the page settles its own animals for a moment after it starts, so ask again until they stay */
      const want = { 'red-deer': 8, 'feral-horse': 4 };
      for (let i = 0; i < 300; i++) { if (i % 10 === 0) v.wild.sync(want); const list = v.wild.animals().filter((a) => a.kind.hero); if (list.length && (off ? i > 40 : list.every(sculpted))) break; await new Promise((s) => setTimeout(s, 100)); }
      const list = v.wild.animals(), heroKinds = list.filter((a) => a.kind.hero), plain = list.filter((a) => !a.kind.hero);
      const out = { withHero: heroKinds.length, worn: heroKinds.filter(sculpted).length, plainWorn: plain.filter(sculpted).length, models: [...new Set(heroKinds.filter(sculpted).map((a) => a.g.userData.animal.hero.id))].sort().join(',') };
      /* the stag if one stands here, else any sculpted body: every model plays the same clips (heroes.clips) */
      const stag = heroKinds.find((a) => sculpted(a) && a.male && a.kind.id === 'red-deer') || heroKinds.find(sculpted);
      if (stag) {
        const kit = window.GameData.raw.components.animalModel, P = window.Wildlife.poseHero, H = stag.g.userData.animal.hero;
        for (let i = 0; i < 20; i++) v.wild.update(0.05, { you: { x: stag.x, z: stag.z - 60 }, H: (x, z) => v.heightAt(x, z) });
        const play = (a, grazing) => { P(stag.g.userData.animal, a, grazing, 0.05, kit); return H.cur.getClip().name; };
        out.clips = [play({ state: 'walk', speed: 1 }, false), play({ state: 'flee', speed: 8 }, false), play({ state: 'graze', speed: 0 }, true), play({ state: 'alert', speed: 0 }, false), play({ state: 'down', speed: 0 }, false)].join(',');
      }
      return out;
    }, !!q);
    if (!q) {
      check('by default every animal whose kind has one wears its sculpted body, and no other does', w.withHero > 0 && w.worn === w.withHero && w.plainWorn === 0, `${w.worn} of ${w.withHero} (${w.models})`);
      check('the clip follows what the animal is doing', w.clips === 'Walk,Gallop,Eating,Idle,Death', `walking, fleeing, grazing, alert, down play ${w.clips}`);
    } else check('with ?sculpt=off every animal is built', w.withHero > 0 && w.worn === 0, `${w.worn} of ${w.withHero} sculpted`);
    check(`no errors on the page${q ? ' with ?sculpt=off' : ' with the sculpted bodies on'}`, errs2.length === 0, errs2.slice(0, 3).join(' | '));
    await p2.close();
  }
}

check('no errors on the page', errors.length === 0, errors.slice(0, 3).join(' | '));
await browser.close();
server.close();
console.log(failed ? `\n${failed} check(s) failed` : '\nall wildlife proofs pass');
console.log(`photographs in ${OUT}`);
process.exit(failed ? 1 : 0);
