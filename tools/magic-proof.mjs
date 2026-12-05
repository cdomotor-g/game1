#!/usr/bin/env node
/**
 * Look at and listen to the magic before shipping it (docs/js/magic.js,
 * docs/world/magic.html). Every check in this repository proves something about
 * the numbers; this renders the thing itself, in a headless Chromium, through
 * the same page and the same scripts the 3D world runs:
 *
 *   1. every magic voice at the smallest, a middling and the biggest size, as
 *      WAV files - each must sound, not clip and end, and the big one must be
 *      longer and carry more than the small one;
 *   2. whole casts, each as the world plays it (drink, element, the ground
 *      answering, the chime of a chain): the smallest and biggest spell, a
 *      potion, and one spell cast three times in a row;
 *   3. a contact sheet of the light: every element small and big, a far spell
 *      coming down, a potion, and a chain - docs/world/proofs/magic/sheet.png.
 *
 * Writes to docs/world/proofs/magic/ (git-ignored: a recording or a photograph
 * of a generated effect is not the effect).
 *
 *   node tools/magic-proof.mjs
 *
 * Not in the build, like card-proof: a machine without Playwright gets a
 * message, not a failure.
 */
import { createServer } from 'node:http';
import { readFileSync, existsSync, statSync, mkdirSync, writeFileSync } from 'node:fs';
import { join, dirname, normalize, extname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

let chromium;
try { ({ chromium } = createRequire(import.meta.url)('playwright')); } catch (e) {
  try { ({ chromium } = createRequire(join(process.execPath, '../../lib/node_modules/'))('playwright')); } catch (e2) { /* below */ }
}
if (!chromium) { console.log('magic-proof: no Playwright here, so nothing was rendered.'); process.exit(0); }

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world', 'proofs', 'magic');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml' };
const server = createServer((req, res) => {
  const path = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)).replace(/^(\.\.[/\\])+/, '');
  let file = join(DOCS, path);
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, 'index.html');
  if (!file.startsWith(DOCS) || !existsSync(file)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'content-type': TYPES[extname(file)] || 'application/octet-stream' });
  res.end(readFileSync(file));
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const base = `http://127.0.0.1:${server.address().port}`;
mkdirSync(OUT, { recursive: true });

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

function wav(L, R, rate) {
  const n = L.length, buf = Buffer.alloc(44 + n * 4);
  buf.write('RIFF', 0); buf.writeUInt32LE(36 + n * 4, 4); buf.write('WAVE', 8); buf.write('fmt ', 12);
  buf.writeUInt32LE(16, 16); buf.writeUInt16LE(1, 20); buf.writeUInt16LE(2, 22); buf.writeUInt32LE(rate, 24);
  buf.writeUInt32LE(rate * 4, 28); buf.writeUInt16LE(4, 32); buf.writeUInt16LE(16, 34); buf.write('data', 36); buf.writeUInt32LE(n * 4, 40);
  for (let i = 0; i < n; i++) {
    buf.writeInt16LE(Math.round(Math.max(-1, Math.min(1, L[i])) * 32767), 44 + i * 4);
    buf.writeInt16LE(Math.round(Math.max(-1, Math.min(1, R[i])) * 32767), 46 + i * 4);
  }
  return buf;
}

const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
const page = await browser.newPage({ viewport: { width: 1200, height: 900 } });
const errors = [];
page.on('pageerror', (e) => errors.push(e.stack || e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });
await page.goto(`${base}/world/magic.html`);
await page.waitForFunction(() => window.MagicPage && window.WorldSound && window.SoundKit, null, { timeout: 20000 });

const RATE = 44100;
/** Render in the page: `body` gets (K, ws) and schedules into an offline context; returns both channels and measures. */
async function offline(seconds, body, arg) {
  return page.evaluate(async ({ seconds, RATE, body, arg }) => {
    const ctx = new OfflineAudioContext(2, Math.round(RATE * seconds), RATE), K = SoundKit.kitFor(ctx, { flat: true });
    const ws = WorldSound.create({ kit: K, now: () => 0.05 });
    new Function('K', 'ws', 'arg', body)(K, ws, arg);
    const buf = await ctx.startRendering(), L = buf.getChannelData(0), R = buf.getChannelData(1);
    let peak = 0, sum = 0, nan = false, last = 0;
    for (let i = 0; i < L.length; i++) { const v = Math.max(Math.abs(L[i]), Math.abs(R[i])); if (Number.isNaN(L[i])) nan = true; if (v > peak) peak = v; sum += L[i] * L[i] + R[i] * R[i]; if (v > 0.002) last = i; }
    const end = Math.min(L.length, last + Math.round(RATE * 0.3));
    return { peak, energy: sum / RATE, nan, heardS: last / RATE, L: Array.from(L.subarray(0, end)), R: Array.from(R.subarray(0, end)) };
  }, { seconds, RATE, body, arg });
}

/* ---- 1. every magic voice, small, middling and big */
const voices = await page.evaluate(() => window.GAME_DATA.sound.voices.filter((v) => v.channel === 'magic').map((v) => v.id));
for (const id of voices) {
  const got = {};
  for (const [name, size] of [['small', 0], ['middle', 0.5], ['big', 1]]) {
    const r = await offline(10, "WorldSound.render(K, arg.id, { size: arg.size }, K.bus('magic'), 0.05);", { id, size });
    writeFileSync(join(OUT, `${id}-${name}.wav`), wav(r.L, r.R, RATE));
    got[name] = r;
    check(`voice ${id} ${name}`, !r.nan && r.peak > 0.02 && r.peak < 0.995 && r.heardS < 9.5, `${r.heardS.toFixed(2)} s, peak ${r.peak.toFixed(2)}`);
  }
  if (id !== 'draught') check(`voice ${id} grows with its size`, got.big.heardS >= got.small.heardS && got.big.energy > got.small.energy, `${got.small.heardS.toFixed(2)} s -> ${got.big.heardS.toFixed(2)} s, energy ${got.small.energy.toFixed(3)} -> ${got.big.energy.toFixed(3)}`);
}

/* ---- 2. whole casts, as the world plays them */
const list = await page.evaluate(() => { const L = Magic.list(window.GameData); const s = L.spells.slice().sort((a, b) => a.size - b.size), p = L.potions.slice().sort((a, b) => a.size - b.size); return { small: s[0].id, big: s[s.length - 1].id, potion: p[p.length - 1].id, cheapPotion: p[0].id }; });
const cast = (kind, id, times = 1) => offline(14, `const c = Magic.Chain(window.GameData); for (let i = 0; i < arg.times; i++) { const p = Magic.plan(window.GameData, arg.kind, arg.id, { chain: c, now: i * 0.7 }); const o = { now: () => 0.05 + i * 0.7 }; const w = WorldSound.create({ kit: K, now: o.now }); w.magic(p); }`, { kind, id, times });
const casts = {};
for (const [name, kind, id, times] of [['smallest-spell', 'spell', list.small, 1], ['biggest-spell', 'spell', list.big, 1], ['cheapest-potion', 'potion', list.cheapPotion, 1], ['dearest-potion', 'potion', list.potion, 1], ['chain-of-three', 'spell', list.small, 3]]) {
  const r = await cast(kind, id, times);
  writeFileSync(join(OUT, `cast-${name}.wav`), wav(r.L, r.R, RATE));
  casts[name] = r;
  check(`cast ${name} (${id}${times > 1 ? ` x${times}` : ''})`, !r.nan && r.peak > 0.02 && r.peak < 0.999, `${r.heardS.toFixed(2)} s, peak ${r.peak.toFixed(2)}`);
}
check('the biggest spell is heard longer and fuller than the smallest', casts['biggest-spell'].heardS > casts['smallest-spell'].heardS && casts['biggest-spell'].energy > casts['smallest-spell'].energy * 2, `${casts['smallest-spell'].energy.toFixed(3)} -> ${casts['biggest-spell'].energy.toFixed(3)}`);
check('three in a row carry more than one', casts['chain-of-three'].energy > casts['smallest-spell'].energy * 2.5);

/* ---- 3. the light: a contact sheet */
const shots = await page.evaluate(async () => {
  const P = window.MagicPage, D = window.GameData, L = Magic.list(D), out = [];
  const byEl = (e) => L.spells.filter((s) => s.element === e).sort((a, b) => a.size - b.size);
  const pick = [];
  for (const e of D.raw.arcana.elements) { const s = byEl(e.id); pick.push(['spell', s[0].id, 1]); pick.push(['spell', s[s.length - 1].id, 1]); }
  const potions = L.potions.slice().sort((a, b) => a.size - b.size);
  pick.push(['potion', potions[0].id, 1], ['potion', potions[potions.length - 1].id, 1]);
  const far = L.spells.find((s) => s.reach === 'far' && s.size < 1) || L.spells.find((s) => s.reach === 'far');
  pick.push(['spell', far.id, 1], ['spell', L.spells.sort((a, b) => a.size - b.size)[0].id, 3]);
  for (const [kind, id, times] of pick) {
    P.magic.clear(); P.chain.clear();
    let p;
    for (let i = 0; i < times; i++) { p = P.cast(kind, id); if (i < times - 1) for (let k = 0; k < 20; k++) P.step(0.035); }
    P.setFar(p.reach === 'far' ? 1 : 0);
    /* the moment a spell is at its fullest: a third of the way through */
    const T = p.look.seconds * (p.reach === 'far' ? 0.22 : 0.33);
    for (let t = 0; t < T; t += 1 / 30) P.step(1 / 30);
    P.camera.position.set(0, 3.2 + (p.reach === 'far' ? 5 : 0), -(7 + (p.reach === 'far' ? 10 : 0)));
    P.camera.lookAt(0, 1.4 + (p.reach === 'far' ? 2 : 0), 6 + (p.reach === 'far' ? 16 : 0));
    P.render();
    out.push({ label: `${p.name} - size ${Math.round(p.size * 100)}%${times > 1 ? `, x${times} built to ${Math.round(p.power * 100)}%` : ''}`, url: P.renderer.domElement.toDataURL('image/png'), power: p.power, motes: P.magic.state().reduce((n, f) => n + f.motes, 0) });
  }
  /* lay them on one sheet, labelled */
  const w = 480, h = 240, cols = 3, rows = Math.ceil(out.length / cols), sheet = document.createElement('canvas');
  sheet.width = cols * w; sheet.height = rows * (h + 28);
  const g = sheet.getContext('2d'); g.fillStyle = '#EDE4D1'; g.fillRect(0, 0, sheet.width, sheet.height);
  for (let i = 0; i < out.length; i++) {
    const img = new Image(); img.src = out[i].url; await img.decode();
    const x = (i % cols) * w, y = Math.floor(i / cols) * (h + 28);
    g.drawImage(img, x + 4, y + 4, w - 8, h - 8);
    g.fillStyle = '#1A1714'; g.font = '15px Georgia, serif'; g.fillText(out[i].label, x + 8, y + h + 16);
  }
  return { sheet: sheet.toDataURL('image/png'), shots: out.map((o) => ({ label: o.label, power: o.power, motes: o.motes })) };
});
writeFileSync(join(OUT, 'sheet.png'), Buffer.from(shots.sheet.split(',')[1], 'base64'));
for (const s of shots.shots) check(`seen: ${s.label}`, s.motes > 0, `${s.motes} motes showing`);

check('no errors on the page', !errors.length, errors.slice(0, 3).join(' | '));
await browser.close();
server.close();
console.log(`\nwrote ${voices.length * 3} voices, 5 casts and sheet.png to ${OUT.replace(ROOT + '/', '')}`);
console.log(failed ? `${failed} check(s) failed` : 'all magic checks pass');
process.exit(failed ? 1 : 0);
