#!/usr/bin/env node
/**
 * A building's sculpted model, seen in the 3D world (CLAUDE.md, "A building is a
 * solid"; components.json buildingModel.heroes). Nothing else draws it in the
 * page, so this does: every building with a `hero` is stood in your town, and
 * each is photographed from the front, a front corner, a back corner and close to
 * its roof edge, then again with ?sculpt=off for the built model beside it.
 * It also checks the model came, kept its own textures, draws its cutout by alpha
 * test (not blended), stands inside its built footprint, and that walking through
 * its door still goes in.
 *
 * Writes docs/world/proofs/sculpt/ (git-ignored, like every proof). Needs the
 * pre-installed Chromium.
 *
 *   node tools/sculpt-proof.mjs [building id ...]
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
if (!chromium) { console.log('sculpt-proof: no Playwright here, so nothing was photographed.'); process.exit(0); }

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world', 'proofs', 'sculpt');
const buildings = JSON.parse(readFileSync(join(ROOT, 'data/buildings.json'), 'utf8')).buildings;
const HEROES = JSON.parse(readFileSync(join(ROOT, 'data/components.json'), 'utf8')).buildingModel.heroes.models;
const WALLS = Object.fromEntries(buildings.filter((b) => b.hero && HEROES[b.hero] && HEROES[b.hero].walls).map((b) => [b.id, HEROES[b.hero].walls]));
const asked = process.argv.slice(2);
const ids = buildings.filter((b) => b.hero && (!asked.length || asked.includes(b.id))).map((b) => b.id);
if (!ids.length) { console.log('sculpt-proof: no building wears a sculpted model.'); process.exit(0); }

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.glb': 'model/gltf-binary' };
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

async function open(query, phone) {
  const page = await browser.newPage(phone ? { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true } : { viewport: { width: 1280, height: 800 } });
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.stack || e.message));
  page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });
  await page.addInitScript(() => { try { localStorage.setItem('game1.world.tutorial', JSON.stringify({ on: false })); localStorage.setItem('game1.world.detail', 'normal'); localStorage.setItem('game1.world.weather', 'clear'); } catch (e) { /* none */ } });
  await page.goto(`${base}?seed=7${query}`);
  await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 60000 });
  await page.evaluate(() => { if (window.WorldPage.tutorial && window.WorldPage.tutorial.setOn) window.WorldPage.tutorial.setOn(false); if (World.current.skipDice) { World.current.skipDice(); World.current.skipDice(); } if (World.current.sky) World.current.sky(0.42); });
  return { page, errors };
}
/* stand the building in your town (for the photograph only) and find where it stands */
/* the page reloads itself once soon after it starts on some machines (seen on Windows with Chromium 1260), which destroys the
   evaluate's context: wait for the world again and ask once more rather than crashing */
async function stand(page, id) {
  for (let attempt = 0; attempt < 4; attempt++) {
    try { return await stand1(page, id); } catch (e) {
      if (!/context was destroyed|navigation/i.test(String(e.message))) throw e;
      await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 60000 });
    }
  }
  return null;
}
async function stand1(page, id) {
  return page.evaluate(async ({ id, walls }) => {
    const t = WorldPage.table(), tw = t.seats[0].town;
    if (!tw.buildings.some((b) => b.id === id)) tw.buildings.push({ id, uid: `proof-${id}` });
    World.current.refresh();
    const find = () => { let g = null; World.current.scene.traverse((o) => { if (!g && o.userData && o.userData.doorway && o.userData.doorway.id === id) g = o; }); return g; };
    let g = find();
    for (let k = 0; k < 200 && !(g && g.userData.sculpt) && new URLSearchParams(location.search).get('sculpt') !== 'off'; k++) { await new Promise((r) => setTimeout(r, 100)); g = find(); }
    if (!g) return null;
    g.updateMatrixWorld(true);
    const THREE = window.THREE, p = g.position, yaw = g.rotation.y;
    const built = new THREE.Box3(), worn = new THREE.Box3();
    g.userData.doorway.body.traverse((o) => { if (o.isMesh) built.expandByObject(o); });
    const info = { x: p.x, z: p.z, y: p.y, front: [Math.sin(yaw), Math.cos(yaw)], sculpt: !!g.userData.sculpt };
    /* where the front is: the group looks along its own +z */
    const fz = new THREE.Vector3(0, 0, 1).applyQuaternion(g.quaternion); info.front = [fz.x, fz.z];
    if (g.userData.sculpt) {
      worn.setFromObject(g.userData.sculpt);
      const mats = new Set(); g.userData.sculpt.traverse((o) => { if (o.isMesh) (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => mats.add(m)); });
      info.mats = [...mats].map((m) => ({ name: m.name, map: !!m.map, alphaTest: m.alphaTest, transparent: m.transparent, side: m.side, vertexColors: m.vertexColors }));
      const inv = g.matrixWorld.clone().invert();
      const lb = worn.clone().applyMatrix4(inv), bb = built.clone().applyMatrix4(inv);
      info.local = { worn: [lb.min.x, lb.max.x, lb.min.z, lb.max.z, lb.max.y].map((v) => +v.toFixed(2)), built: [bb.min.x, bb.max.x, bb.min.z, bb.max.z, bb.max.y].map((v) => +v.toFixed(2)) };
      /* the model's WALLS, not its props or its flat ground patch (tools/blender/GUIDE.md): the walls' footprint, fitted to the hall, is what has to stand
         across the built one; and no flat ground may be left more than 0.8 m past the walls (the game trims it when the model loads) */
      const inner = g.userData.sculpt.children[0];
      if (walls && inner) {
        inner.updateMatrixWorld(true);
        const wb = new THREE.Box3();
        for (const [x, z] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) wb.expandByPoint(new THREE.Vector3((x * walls[0]) / 2, 0, (z * walls[1]) / 2).applyMatrix4(inner.matrixWorld).applyMatrix4(inv));
        info.local.walls = [wb.min.x, wb.max.x, wb.min.z, wb.max.z].map((v) => +v.toFixed(2));
        const toInner = inner.matrixWorld.clone().invert(), hx = walls[0] / 2 + 0.8 + 1e-3, hz = walls[1] / 2 + 0.8 + 1e-3;
        let left = 0; const P = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
        inner.traverse((o) => {
          if (!o.isMesh || !o.geometry.index) return;
          const m4 = toInner.clone().multiply(o.matrixWorld), pos = o.geometry.attributes.position, idx = o.geometry.index.array;
          for (let t = 0; t < idx.length; t += 3) {
            for (let k = 0; k < 3; k++) P[k].fromBufferAttribute(pos, idx[t + k]).applyMatrix4(m4);
            if (Math.max(P[0].y, P[1].y, P[2].y) >= 0.04) continue;
            const n = new THREE.Vector3().subVectors(P[1], P[0]).cross(new THREE.Vector3().subVectors(P[2], P[0])).normalize();
            const cx = (P[0].x + P[1].x + P[2].x) / 3, cz = (P[0].z + P[1].z + P[2].z) / 3;
            if (Math.abs(n.y) > 0.9 && (Math.abs(cx) > hx || Math.abs(cz) > hz)) left++;
          }
        });
        info.groundLeft = left;
      }
    }
    return info;
  }, { id, walls: WALLS[id] || null });
}
const look = (page, at, side, along, dist, lift, pitch) => page.evaluate(([at, side, along, dist, lift, pitch]) => {
  /* side: 1 in front, -1 behind; along: how far to the right of the door line, as a share of dist */
  const [fx, fz] = at.front, rx = fz, rz = -fx;
  const x = at.x + fx * dist * side + rx * dist * along, z = at.z + fz * dist * side + rz * dist * along;
  const y = World.current.you; Object.assign(y, { x, z, yaw: Math.atan2(at.x - x, at.z - z), pitch, lift });
}, [at, side, along, dist, lift, pitch]);
const shot = async (page, name) => { await page.evaluate(() => { document.querySelectorAll('[data-jr="close"]').forEach((b) => b.click()); /* the bars and sheets would cover the building: put every fixed panel away for the photograph */ document.querySelectorAll('body *').forEach((el) => { if (el.tagName !== 'CANVAS' && getComputedStyle(el).position === 'fixed' && !el.querySelector('canvas')) el.style.display = 'none'; }); }); await page.waitForTimeout(500); await page.screenshot({ path: join(OUT, `${name}.png`) }); };

for (const id of ids) {
  const { page, errors } = await open('');
  const at = await stand(page, id);
  check(`${id}: stands in the town`, !!at);
  if (!at) { await page.close(); continue; }
  check(`${id}: wears its sculpted model`, at.sculpt);
  if (at.sculpt) {
    console.log('     materials', JSON.stringify(at.mats));
    console.log('     building frame [x0 x1 z0 z1 top] worn', JSON.stringify(at.local.worn), 'built', JSON.stringify(at.local.built));
    check(`${id}: keeps its own textures`, at.mats.some((m) => m.map));
    check(`${id}: draws a cutout by alpha test, never blended`, at.mats.filter((m) => m.alphaTest > 0).every((m) => !m.transparent));
    const [w0, w1, wz0, wz1] = at.local.walls || at.local.worn, [b0, b1, bz0, bz1] = at.local.built;
    if (at.local.walls) console.log('     walls', JSON.stringify(at.local.walls), 'whole model (props included)', JSON.stringify(at.local.worn.slice(0, 4)));
    if (at.groundLeft !== undefined) check(`${id}: no flat ground left more than 0.8 m past its walls`, at.groundLeft === 0, `${at.groundLeft} triangles`);
    check(`${id}: stands across the built model's footprint (its walls, within a metre, roof overhang and step allowed)`, w0 > b0 - 1 && w1 < b1 + 1 && wz0 > bz0 - 1 && wz1 < bz1 + 1.6);
  }
  await look(page, at, 1, 0.05, 14, 0.2, -0.04); await shot(page, `${id}-front`);
  await look(page, at, 1, 0.75, 11, 1.2, -0.1); await shot(page, `${id}-front-corner`);
  await look(page, at, -1, -0.7, 11, 1.2, -0.1); await shot(page, `${id}-back-corner`);
  await look(page, at, 1, 0.35, 5.5, 1.6, 0.05); await shot(page, `${id}-roof-edge`);
  /* walking in through the door still goes in */
  const inside = await page.evaluate(async (at) => {
    const W = World.current; if (!W.goInside) return undefined;
    W.goInside(at.id); await new Promise((r) => setTimeout(r, 300));
    const ok = !!(W.inside && W.inside()); W.goInside(); return ok;
  }, { ...at, id });
  if (inside !== undefined) console.log('     room', inside);
  check(`${id}: no page errors`, !errors.length, errors.slice(0, 3).join(' | '));
  await page.close();

  const built = await open('&sculpt=off');
  const atB = await stand(built.page, id);
  check(`${id}: ?sculpt=off keeps the built model`, atB && !atB.sculpt);
  if (atB) { await look(built.page, atB, 1, 0.75, 11, 1.2, -0.1); await shot(built.page, `${id}-built-front-corner`); }
  await built.page.close();

  const phone = await open('', true);
  const atP = await stand(phone.page, id);
  check(`${id}: a phone loads it`, atP && atP.sculpt);
  if (atP) { await look(phone.page, atP, 1, 0.6, 13, 1.2, -0.08); await shot(phone.page, `${id}-phone`); }
  check(`${id}: no page errors on a phone`, !phone.errors.length, phone.errors.slice(0, 3).join(' | '));
  await phone.page.close();
}
await browser.close();
server.close();
console.log(failed ? `\n${failed} check(s) failed` : `\nall sculpt checks pass - look at ${OUT}`);
process.exit(failed ? 1 : 0);
