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
const sheets = {
  sky: { rows: ['clear', 'cloudy', 'rain', 'snow', 'mist'], cols: ['day', 'dusk', 'night'] },
  scenes: { list: Object.keys(world.weather.scenes).filter((k) => !k.startsWith('$')) },
};
const nightScenes = new Set(['bloodmoon', 'ley']);

const page = `<!doctype html><meta charset=utf8><body style="margin:0;background:#222">
<canvas id=c width=${W} height=${H}></canvas><script>${three}</script><script>${sky}</script><script>
const spec = ${JSON.stringify(world)};
const r = new THREE.WebGLRenderer({ canvas: document.getElementById('c'), preserveDrawingBuffer: true, antialias: true });
r.outputEncoding = THREE.sRGBEncoding;
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(62, ${W}/${H}, 0.1, 1200);
const hAt = (x, z) => Math.sin(x * 0.045) * 1.6 + Math.cos(z * 0.06 + 1) * 1.2 + Math.sin((x + z) * 0.02) * 2 - 0.6;
const wxU = { value: new THREE.Vector4() };
const geo = new THREE.PlaneGeometry(800, 800, 160, 160); geo.rotateX(-Math.PI / 2);
const pos = geo.attributes.position; for (let i = 0; i < pos.count; i++) pos.setY(i, hAt(pos.getX(i), pos.getZ(i))); geo.computeVertexNormals();
const ground = new THREE.Mesh(geo, Sky.weatherize(THREE, new THREE.MeshLambertMaterial({ color: 0x6f7d4a }), wxU, spec.weather)); scene.add(ground);
for (const [x, z, c] of [[-9, 22, 0x8a5a3a], [4, 26, 0x7a6a50], [14, 19, 0x6a4a3a]]) {
  const y = hAt(x, z);
  const body = new THREE.Mesh(new THREE.BoxGeometry(5, 3.5, 5), Sky.weatherize(THREE, new THREE.MeshLambertMaterial({ color: c }), wxU, spec.weather)); body.position.set(x, y + 1.75, z); scene.add(body);
  const roof = new THREE.Mesh(new THREE.ConeGeometry(4.4, 2.6, 4), Sky.weatherize(THREE, new THREE.MeshLambertMaterial({ color: 0x8b3a2a }), wxU, spec.weather)); roof.position.set(x, y + 4.8, z); roof.rotation.y = Math.PI / 4; scene.add(roof);
}
const hemi = new THREE.HemisphereLight(0xffffff, 0x444033, 0.55), sun = new THREE.DirectionalLight(0xffffff, 0.5); scene.add(hemi, sun);
scene.fog = new THREE.Fog(0xffffff, 90, 300);
const dome = Sky.create(THREE, scene, spec, { ground: wxU });
dome.setPlace('proof', 48);
dome.setFlood(Sky.floodLevel(hAt, 0, 25, 63, -20, spec.weather.flood), -6);
let shotN = 0;
window.shoot = (phase, mode, scn, yaw, pitch, keep) => {
  if (!keep) dome.setPlace('proof' + (shotN++), 48);
  dome.sky(phase); dome.setMode(mode); dome.setScene(scn);
  cam.position.set(0, hAt(0, 0) + 1.7, 0);
  cam.rotation.set(pitch, yaw, 0, 'YXZ');
  const step = () => { dome.update(0.05, { camera: cam, ground: hAt, fog: scene.fog }); };
  for (let i = 0; i < 900; i++) step();
  if (scn === 'storm') for (let i = 0; i < 4000 && dome.flash < 0.5; i++) step();
  scene.background = dome.horizon; scene.fog.color.copy(dome.horizon); scene.fog.far = 300 * dome.fogScale; scene.fog.near = 90 * Math.min(1, dome.fogScale + 0.15);
  hemi.intensity = 0.55 * dome.light * dome.lightScale + dome.flash * 0.9; sun.intensity = 0.5 * dome.light * dome.lightScale * (1 - 0.7 * dome.overcast);
  sun.position.copy(dome.sunDir).multiplyScalar(80);
  r.render(scene, cam);
  return document.getElementById('c').toDataURL('image/png');
};
</script>`;

const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'] });
const pg = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
const errors = []; pg.on('pageerror', (e) => errors.push(String(e))); pg.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
await pg.setContent(page);
const az = world.dome.sunAzimuthDeg * Math.PI / 180;
async function sheet(name, shots, cols) {
  const pg2 = await browser.newPage({ viewport: { width: W * cols, height: (H + 22) * Math.ceil(shots.length / cols) } });
  await pg2.setContent(`<body style="margin:0;background:#1b1b1b;color:#ddd;font:13px sans-serif"><div style="display:grid;grid-template-columns:repeat(${cols},${W}px)">${shots.map((s) => `<div><div style="padding:3px 6px">${s.label}</div><img src="${s.url}" width=${W} height=${H}></div>`).join('')}</div>`);
  const out = join(ROOT, `docs/world/proofs/${name}.png`);
  await pg2.screenshot({ path: out });
  console.log('->', out);
}
mkdirSync(join(ROOT, 'docs/world/proofs'), { recursive: true });
const shoot = (phase, mode, scn, yaw, pitch) => pg.evaluate((a) => window.shoot(...a), [phase, mode, scn, yaw, pitch, false]);
{
  const shots = [];
  for (const mode of sheets.sky.rows) for (const phase of sheets.sky.cols) shots.push({ label: `${mode} · ${phase}`, url: await shoot(phase, mode, null, az + Math.PI + 0.3, 0.12) });
  await sheet('sky', shots, 3);
}
{
  const shots = [];
  for (const scn of sheets.scenes.list) {
    const phase = nightScenes.has(scn) ? 'night' : scn === 'wildfire' ? 'dusk' : 'day';
    const yaw = scn === 'wildfire' ? world.weather.fire.azimuthDeg * Math.PI / 180 + Math.PI : scn === 'bloodmoon' ? az + Math.PI * 1.85 : Math.PI + 0.3;
    shots.push({ label: `scene: ${scn} · ${phase}`, url: await shoot(phase, 'auto', scn, yaw, scn === 'ley' || scn === 'bloodmoon' ? 0.35 : 0.05) });
  }
  shots.push({ label: 'rainbow (after a shower) · dusk', url: await pg.evaluate((az) => { dome.setPlace('bow', 48); dome.setScene(null); dome.setMode('rain'); dome.sky('dusk'); for (let i = 0; i < 1200; i++) dome.update(0.05, { camera: cam, ground: hAt }); dome.setMode('clear'); for (let i = 0; i < 300; i++) dome.update(0.05, { camera: cam, ground: hAt }); return window.shoot("dusk", "clear", null, az, 0.22, true); }, az) });
  await sheet('sky-scenes', shots, 3);
}
if (errors.length) console.log('Page errors:\n' + errors.join('\n'));
await browser.close();
console.log(errors.length ? 'drew with errors' : 'drew clean');
process.exit(errors.length ? 1 : 0);
