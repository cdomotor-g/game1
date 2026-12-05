#!/usr/bin/env node
/**
 * The sculpted people (components.json personModel.heroes), looked at in a browser:
 *
 *   1. all six models, a worker and a leader of each of the five peoples, on a metre rule;
 *   2. one worker close up doing each motion (walk, run, bend, swing, idle) with a
 *      town's tool in the hand;
 *   3. the same line-up with ?sculpt=off, the built figures, for comparison.
 *
 * Writes docs/world/proofs/people/ (git-ignored, like every proof). Needs the
 * pre-installed Chromium.   node tools/people-proof.mjs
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
if (!chromium) { console.log('people-proof: no Playwright here, so nothing was photographed.'); process.exit(0); }

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world', 'proofs', 'people');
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
const errors = [];

async function open(query) {
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  page.on('pageerror', (e) => errors.push(e.stack || e.message));
  page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });
  await page.addInitScript(() => { try { localStorage.setItem('game1.world.tutorial', JSON.stringify({ on: false })); localStorage.setItem('game1.world.detail', 'low'); } catch (e) { /* none */ } });
  await page.goto(`${base}?seed=7${query}`);
  await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 30000 });
  await page.evaluate(() => { for (const el of document.querySelectorAll('[data-jr="close"]')) el.click(); for (const id of ['hud', 'bar', 'tut']) { /* leave the page's own chrome; the proof stands far above it */ } });
  return page;
}
const camera = (page, x, z, yaw, pitch, lift) => page.evaluate(([x, z, yaw, pitch, lift]) => { Object.assign(World.current.you, { x, z, yaw, pitch, lift }); }, [x, z, yaw, pitch, lift || 0]);
const hide = (page) => page.evaluate(() => { for (const el of document.querySelectorAll('body > *:not(canvas):not(script)')) if (!el.querySelector('canvas') && el.tagName !== 'CANVAS') el.style.visibility = 'hidden'; });

/* 1 and 3: the line-up, sculpted and then built */
for (const [tag, q] of [['sculpted', ''], ['built', '&sculpt=off']]) {
  const page = await open(q);
  await page.evaluate(() => {
    const W = World.current, THREE = window.THREE, TL = window.TownLife;
    const g = new THREE.Group();
    const bodies = [];
    GameData.peoples.forEach((p, i) => {
      for (const [j, role] of [[0, 'worker'], [1, 'leader']]) {
        for (let k = 0; k < 3; k++) {
          const m = TL.person(THREE, { people: p.id, role, seed: k + (role === 'leader' ? 0 : 0) });
          m.position.set(-9 + i * 4 + k * 1.1, 0, j * 1.8);
          g.add(m); bodies.push(m);
        }
      }
    });
    for (let m = 0; m <= 2; m++) { const b = new THREE.Mesh(new THREE.BoxGeometry(24, 0.02, 0.02), new THREE.MeshBasicMaterial({ color: '#2a2622' })); b.position.set(-2, m, -0.6); g.add(b); }
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(30, 8), new THREE.MeshLambertMaterial({ color: '#EDE4D1' })); floor.rotation.x = -Math.PI / 2; floor.position.set(-2, 0.01, 1); g.add(floor);
    g.position.set(0, 300, 0); W.scene.add(g); window.__lineup = g; window.__bodies = bodies;
    let t = 0; window.__tick = setInterval(() => { for (const b of bodies) TL.animate(b, { walking: false }, 0.05); }, 50);
  });
  await page.waitForTimeout(3500);
  await page.evaluate(() => document.querySelectorAll('[data-jr="close"]').forEach((b) => b.click()));
  const n = await page.evaluate(() => ({ hero: window.__bodies.filter((b) => b.userData.hero).length, all: window.__bodies.length }));
  if (tag === 'sculpted') check('every person in the line-up is in a sculpted body', n.hero === n.all, `${n.hero} of ${n.all}`);
  else check('?sculpt=off keeps the built figures', n.hero === 0, `${n.hero} sculpted`);
  await camera(page, -2, 15, Math.PI, -0.05, 300 - 0.4);
  await page.waitForTimeout(400);
  await page.screenshot({ path: join(OUT, `1-lineup-${tag}.png`) });
  await page.close();
}

/* 2: one worker doing each thing, close up */
{
  const page = await open('');
  await page.evaluate(() => {
    const W = World.current, THREE = window.THREE, TL = window.TownLife;
    const g = new THREE.Group(), figs = [];
    const states = [['idle', { walking: false }, null], ['walk', { walking: true, speed: 2.4 }, null], ['run', { walking: true, speed: 4.6 }, null], ['chop', { walking: false, motion: 'chop' }, 'axe'], ['dig', { walking: false, motion: 'dig' }, 'spade'], ['hammer', { walking: false, motion: 'build' }, 'hammer'], ['carry', { walking: false, carry: true }, 'load'], ['slump', { walking: false, mood: 'slump' }, null]];
    states.forEach(([name, st, held], i) => {
      const m = TL.person(THREE, { people: 'human', role: 'worker', seed: 0 });
      m.position.set(-7 + i * 2, 0, 0); g.add(m); figs.push({ m, st, held, name });
    });
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(30, 8), new THREE.MeshLambertMaterial({ color: '#EDE4D1' })); floor.rotation.x = -Math.PI / 2; floor.position.y = 0.01; g.add(floor);
    g.position.set(0, 300, 0); W.scene.add(g); window.__figs = figs;
    window.__tick = setInterval(() => { for (const f of figs) { if (f.m.userData.hero && f.held !== undefined && !f.set) { TL.hold(THREE, f.m, f.held, '#8a6a3a'); f.set = true; } TL.animate(f.m, f.st, 0.05); } }, 50);
  });
  await page.waitForTimeout(3000);
  await page.evaluate(() => document.querySelectorAll('[data-jr="close"]').forEach((b) => b.click()));
  await camera(page, -1, 9, Math.PI, -0.05, 300 - 0.3);
  await page.waitForTimeout(500);
  await page.screenshot({ path: join(OUT, '2-motions.png') });
  await page.waitForTimeout(450);
  await page.screenshot({ path: join(OUT, '2-motions-b.png') });
  await camera(page, 0, 4.2, Math.PI, 0, 300 - 0.4);
  await page.waitForTimeout(300);
  await page.screenshot({ path: join(OUT, '2-motions-close.png') });
  await page.close();
}

await browser.close(); server.close();
check('no page errors', errors.length === 0, errors.slice(0, 3).join(' | '));
console.log(`people-proof: pictures in ${OUT}`);
process.exit(failed ? 1 : 0);
