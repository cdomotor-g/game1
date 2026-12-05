#!/usr/bin/env node
/**
 * Listen to the 3D world before shipping it. Every check in this repository
 * proves something about the numbers and nothing about the sound, so this
 * renders it - in a headless Chromium, through the same docs/js/soundkit.js and
 * docs/js/worldsound.js the page plays, into an OfflineAudioContext - and
 * writes WAV files to docs/world/proofs/sound/ (git-ignored: a recording of a
 * generated sound is not the sound).
 *
 *   1. every voice in data/sound.json, one file each, measured: it must make a
 *      sound, must not clip, and must end;
 *   2. scenes: the world page itself, at a real place, its own scene read off
 *      the view (what is underfoot, the buildings, the animals, the ground
 *      round you) and played through the scheduler for some seconds of game
 *      time - home at noon, a harbour at noon, the same harbour at night.
 *
 *   node tools/sound-proof.mjs            # all of it
 *   3. magic: a spell of each element and a potion, cast small, middling and
 *      big - as the game plays it, and made in the page only, to compare;
 *
 *   node tools/sound-proof.mjs moo coins  # just these voices, no scenes
 *   node tools/sound-proof.mjs magic      # just the casts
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
if (!chromium) { console.log('sound-proof: no Playwright here, so nothing was rendered.'); process.exit(0); }

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world', 'proofs', 'sound');
const only = process.argv.slice(2);
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.mp3': 'audio/mpeg' };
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

/** 16-bit stereo WAV from two channels of floats. */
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
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
const errors = [];
page.on('pageerror', (e) => errors.push(e.stack || e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });

/* ---- 1. every voice */
await page.goto(`${base}/world/sounds.html`);
await page.waitForFunction(() => window.WorldSound && window.SoundKit && window.GAME_DATA);
const ids = only.length ? only.filter((x) => x !== 'magic') : await page.evaluate(() => window.GAME_DATA.sound.voices.map((v) => v.id));
const RATE = 44100;
const table = [];
for (const id of ids) {
  const r = await page.evaluate(async ({ id, RATE }) => {
    const ctx = new OfflineAudioContext(2, RATE * 12, RATE), K = SoundKit.kitFor(ctx, { flat: true });
    const o = { ...((window.GAME_DATA.sound.voices.find((v) => v.id === id) || {}).demo || {}) };
    await K.preload([id]); /* a real recording, where there is one, is what is heard */
    const secs = WorldSound.render(K, id, o, K.bus('places'), 0.05);
    const buf = await ctx.startRendering();
    const L = buf.getChannelData(0), R = buf.getChannelData(1);
    let peak = 0, sum = 0, nan = false, last = 0;
    for (let i = 0; i < L.length; i++) { const v = Math.abs(L[i]); if (Number.isNaN(L[i])) nan = true; if (v > peak) peak = v; sum += L[i] * L[i]; if (v > 0.002) last = i; }
    const end = Math.min(L.length, last + Math.round(RATE * 0.3));
    return { secs, peak, rms: Math.sqrt(sum / Math.max(1, last)), nan, heardS: last / RATE, L: Array.from(L.subarray(0, end)), R: Array.from(R.subarray(0, end)) };
  }, { id, RATE });
  writeFileSync(join(OUT, `${id}.wav`), wav(r.L, r.R, RATE));
  const ok = !r.nan && r.peak > 0.02 && r.peak < 0.995 && r.heardS < 11.5;
  check(`voice ${id}`, ok, `${r.heardS.toFixed(2)} s heard, peak ${r.peak.toFixed(2)}, rms ${r.rms.toFixed(3)}${r.nan ? ', NaN!' : ''}`);
  table.push({ id, ...r, L: undefined, R: undefined });
}

/* ---- 3. magic: a spell of each element, and raw mana, cast small, middling and big through WorldSound.magic -
 * once as the game plays it (recordings where there are any) and once made in the page only, so the two can be
 * compared by ear. The plan is docs/js/magic.js's own, so the proof cannot disagree with the game about size. */
const casts = [];
if (!only.length || only.includes('magic')) {
  for (const src of ['../js/data.js', '../js/magic.js']) await page.addScriptTag({ url: `${base}/world/${src}` });
  const picks = await page.evaluate(() => {
    const D = window.GameData, out = [];
    for (const el of ['fire', 'earth', 'water', 'air']) { const sp = Magic.list(D).spells.find((x) => x.element === el); if (sp) out.push({ name: el, kind: 'spell', id: sp.id }); }
    const pot = Magic.list(D).potions.find((x) => !x.elements.length) || Magic.list(D).potions[0];
    if (pot) out.push({ name: 'potion', kind: 'potion', id: pot.id });
    return out;
  });
  for (const p of picks) for (const size of [0.15, 0.55, 1]) for (const made of [false, true]) {
    const r = await page.evaluate(async ({ p, size, made, RATE }) => {
      const ctx = new OfflineAudioContext(2, RATE * 9, RATE), K = SoundKit.kitFor(ctx, { flat: true });
      const plan = Magic.plan(window.GameData, p.kind, p.id, { size });
      if (!made) await K.preload([...plan.sound.voices, plan.sound.rumble, plan.sound.chime, plan.sound.drink].filter(Boolean));
      const kit = made ? { ...K, recording: () => null } : K;
      const s = WorldSound.create({ kit, now: () => 0.05 });
      s.magic(plan);
      const buf = await ctx.startRendering();
      const L = buf.getChannelData(0), R = buf.getChannelData(1);
      let peak = 0, sum = 0, last = 0;
      for (let i = 0; i < L.length; i++) { const v = Math.abs(L[i]); if (v > peak) peak = v; sum += L[i] * L[i]; if (v > 0.002) last = i; }
      const end = Math.min(L.length, last + Math.round(RATE * 0.3));
      return { peak, rms: Math.sqrt(sum / Math.max(1, last)), L: Array.from(L.subarray(0, end)), R: Array.from(R.subarray(0, end)), layers: plan.sound.layers, rumble: !!plan.sound.rumble };
    }, { p, size, made, RATE });
    const name = `magic-${p.name}-${Math.round(size * 100)}${made ? '-made' : ''}`;
    writeFileSync(join(OUT, `${name}.wav`), wav(r.L, r.R, RATE));
    check(name, r.peak > 0.05 && r.peak < 0.999, `peak ${r.peak.toFixed(2)}, rms ${r.rms.toFixed(3)}, ${r.layers} take(s)${r.rumble ? ', the ground answers' : ''}`);
    casts.push(name);
  }
}

/* ---- 2. scenes: the world page's own scene, through the scheduler */
if (!only.length) {
  await page.goto(`${base}/world/index.html?seed=7&beside=0&far=1`);
  await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current && window.World.current.heard && window.World.current.heard(), null, { timeout: 30000 });
  await page.waitForTimeout(2500);
  const scene = async (name, seconds, setup) => {
    if (setup) { await page.evaluate(setup); await page.waitForTimeout(3000); }
    const r = await page.evaluate(async ({ seconds, RATE, name }) => {
      const view = window.World.current, live = view.heard();
      const ctx = new OfflineAudioContext(2, RATE * (seconds + 4), RATE), K = SoundKit.kitFor(ctx, { flat: false });
      await K.preload(((window.GAME_DATA.recordings || {}).recordings || []).map((r) => r.voice).filter(Boolean));
      let clock = 0;
      const s = WorldSound.create({ kit: K, now: () => clock + 0.05 });
      /* walk forward for the first third, so the footsteps are heard on whatever is underfoot */
      const dt = 1 / 30;
      for (; clock < seconds; clock += dt) {
        const sc = { ...live, night: name.includes('night') ? 1 : 0, moving: clock < seconds / 3, you: { ...live.you } };
        s.update(dt, sc);
      }
      if (!name.includes('night')) s.coins(120);
      const buf = await ctx.startRendering();
      const L = buf.getChannelData(0), R = buf.getChannelData(1);
      let peak = 0;
      for (let i = 0; i < L.length; i++) peak = Math.max(peak, Math.abs(L[i]));
      return { peak, L: Array.from(L), R: Array.from(R), what: { underfoot: live.underfoot, port: live.port, site: live.site, buildings: live.buildings.map((b) => b.id), herds: live.herds.map((h) => Object.entries(h.stock).filter(([k, n]) => n > 0 && ['cattle', 'sheep', 'pig', 'chickens', 'horse'].includes(k)).map(([k, n]) => `${k} ${n}`).join(', ')), animals: live.animals.length, ground: Object.fromEntries(Object.entries(live.ground).filter(([k]) => ['water', 'wood', 'grass', 'marsh'].includes(k)).map(([k, v]) => [k, Math.round(v * 100) + '%'])) } };
    }, { seconds, RATE, name });
    writeFileSync(join(OUT, `scene-${name}.wav`), wav(r.L, r.R, RATE));
    check(`scene ${name}`, r.peak > 0.02 && r.peak < 0.999, `peak ${r.peak.toFixed(2)}; ${JSON.stringify(r.what)}`);
  };
  await scene('home-noon', 30);
  /* the same town keeping a few head, as a town that has bought them would */
  await scene('home-noon-livestock', 30, () => { const tw = window.WorldPage.table().seats[0].town; Object.assign(tw.stock, { cattle: 3, sheep: 4, chickens: 2, pig: 2, horse: 1 }); window.World.current.refresh(); });
  await scene('harbour-noon', 30, () => window.WorldPage.visit('venice'));
  await scene('harbour-night', 25);
}

check('no errors on the page', !errors.length, errors.slice(0, 3).join(' | '));
await browser.close();
server.close();
console.log(`\nwrote ${table.length} voice${only.length ? '' : 's and the scenes'} to ${OUT.replace(ROOT + '/', '')}`);
console.log(failed ? `${failed} check(s) failed` : 'all sound checks pass');
process.exit(failed ? 1 : 0);
