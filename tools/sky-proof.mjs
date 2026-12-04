#!/usr/bin/env node
/**
 * The sky, photographed. Nothing else in the build looks at it: the weather is
 * checked as numbers (tools/check-world.mjs) and the dome is a shader, which only
 * a browser can show. This draws docs/js/sky.js on a bare ground in a headless
 * Chromium - each phase of the day, in clear, cloudy and rainy weather - onto one
 * sheet, docs/world/proofs/sky.png (git-ignored: a picture of the artefact, never
 * the artefact).
 *
 *   node tools/sky-proof.mjs [--scale 1]
 */
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
import { createRequire } from 'node:module';
import { execSync } from 'node:child_process';
const req = createRequire(import.meta.url);
let chromium;
for (const where of [null, () => execSync('npm root -g', { encoding: 'utf8' }).trim()]) {
  try { chromium = req(where ? req.resolve('playwright', { paths: [where()] }) : 'playwright').chromium; break; } catch { /* try the next place */ }
}
if (!chromium) { console.log('No playwright here, so there is nothing to photograph with.'); process.exit(0); }

const world = JSON.parse(readFileSync(join(ROOT, 'data/components.json'), 'utf8')).world;
const three = readFileSync(join(ROOT, 'docs/world/vendor/three.min.js'), 'utf8');
const sky = readFileSync(join(ROOT, 'docs/js/sky.js'), 'utf8');
const scale = Number(process.argv[process.argv.indexOf('--scale') + 1]) || 1;
const W = 520, H = 330;
const rows = ['clear', 'cloudy', 'rain'], cols = ['day', 'dusk', 'night'];

const page = `<!doctype html><meta charset=utf8><body style="margin:0;background:#222;color:#ddd;font:12px sans-serif">
<canvas id=c width=${W} height=${H}></canvas><script>${three}</script><script>${sky}</script><script>
const spec = ${JSON.stringify(world)};
const r = new THREE.WebGLRenderer({ canvas: document.getElementById('c'), preserveDrawingBuffer: true, antialias: true });
r.outputEncoding = THREE.sRGBEncoding;
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(62, ${W}/${H}, 0.1, 1200);
cam.position.set(0, 1.7, 0);
const ground = new THREE.Mesh(new THREE.CircleGeometry(400, 48), new THREE.MeshLambertMaterial({ color: 0x6f7d4a }));
ground.rotation.x = -Math.PI / 2; scene.add(ground);
const hemi = new THREE.HemisphereLight(0xffffff, 0x444033, 0.55), sun = new THREE.DirectionalLight(0xffffff, 0.5); scene.add(hemi, sun);
scene.fog = new THREE.Fog(0xffffff, 90, 300);
const dome = Sky.create(THREE, scene, spec);
window.shoot = (phase, mode, yaw) => {
  dome.sky(phase); dome.setPlace('proof', 48); dome.setMode(mode);
  const wx = dome.weather(); if (mode === 'auto') wx.state.cover = 0.3;
  cam.rotation.set(0.28, yaw, 0, 'YXZ');
  for (let i = 0; i < 400; i++) dome.update(0.05, { camera: cam, ground: () => 0 });
  scene.background = dome.horizon; scene.fog.color.copy(dome.horizon); scene.fog.far = 300 * dome.fogScale;
  hemi.intensity = 0.55 * dome.light * dome.lightScale; sun.intensity = 0.5 * dome.light * dome.lightScale * (1 - 0.7 * dome.overcast);
  sun.position.copy(dome.sunDir).multiplyScalar(80);
  r.render(scene, cam);
  return document.getElementById('c').toDataURL('image/png');
};
</script>`;

const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'] });
const pg = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
const errors = []; pg.on('pageerror', (e) => errors.push(String(e))); pg.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
await pg.setContent(page);
const shots = [];
for (const mode of rows) for (const phase of cols) {
  const yaw = 0.9 - 0.0 * 1;   // looking toward the sun
  shots.push({ mode, phase, url: await pg.evaluate(([p, m, y]) => window.shoot(p, m, y), [phase, mode, yaw]) });
}
if (errors.length) { console.log('Page errors:\n' + errors.join('\n')); }
const sheet = await browser.newPage({ viewport: { width: W * cols.length, height: (H + 22) * rows.length } });
await sheet.setContent(`<body style="margin:0;background:#1b1b1b;color:#ddd;font:13px sans-serif"><div style="display:grid;grid-template-columns:repeat(${cols.length},${W}px)">${shots.map((s) => `<div><div style="padding:3px 6px">${s.mode} · ${s.phase}</div><img src="${s.url}" width=${W} height=${H}></div>`).join('')}</div>`);
mkdirSync(join(ROOT, 'docs/world/proofs'), { recursive: true });
const out = join(ROOT, 'docs/world/proofs/sky.png');
await sheet.screenshot({ path: out });
await browser.close();
console.log(errors.length ? 'drew with errors' : 'drew clean', '->', out);
process.exit(errors.length ? 1 : 0);
