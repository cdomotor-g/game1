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

const camera = (page, x, z, yaw, pitch, lift) => page.evaluate(([x, z, yaw, pitch, lift]) => { Object.assign(World.current.you, { x, z, yaw, pitch, lift }); }, [x, z, yaw, pitch, lift || 0]);

const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1000, height: 1000 } });
page.on('pageerror', (e) => console.log('ERR', e.message));
await page.addInitScript(() => { try { localStorage.setItem('game1.world.tutorial', JSON.stringify({ on: false })); localStorage.setItem('game1.world.detail', 'low'); } catch (e) {} });
await page.goto(`${base}?seed=7`);
await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 30000 });
const people = (process.argv[2] || 'orc'), role = process.argv[3] || 'worker', dist = +(process.argv[4] || 0.7), eye = +(process.argv[5] || 1.6);
await page.evaluate(([people, role]) => {
  const W = World.current, THREE = window.THREE, TL = window.TownLife;
  const g = new THREE.Group();
  const m = TL.person(THREE, { people, role, seed: 0 }); g.add(m);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(30, 8), new THREE.MeshLambertMaterial({ color: '#EDE4D1' })); floor.rotation.x = -Math.PI / 2; floor.position.y = 0.01; g.add(floor);
  g.position.set(0, 300, 0); W.scene.add(g);
  setInterval(() => TL.animate(m, { walking: false }, 0.05), 50);
}, [people, role]);
await page.waitForTimeout(3500);
await page.evaluate(() => document.querySelectorAll('[data-jr="close"]').forEach((b) => b.click()));
await page.evaluate(() => { for (const el of document.querySelectorAll('body > *:not(canvas):not(script)')) if (!el.querySelector('canvas') && el.tagName !== 'CANVAS') el.style.visibility = 'hidden'; });
for (const [name, x, z, yaw] of [['front', 0, dist, Math.PI], ['side', dist, 0, -Math.PI / 2], ['three', dist * 0.7, dist * 0.7, -Math.PI * 0.75]]) {
  await camera(page, x, z, yaw, 0, 300 - 1.7 + eye);
  await page.waitForTimeout(400);
  await page.screenshot({ path: join(OUT, `face-${people}-${name}.png`) });
}
await browser.close(); server.close();
