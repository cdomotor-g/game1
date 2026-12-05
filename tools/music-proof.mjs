#!/usr/bin/env node
/**
 * The 3D world's music, heard in a real browser: the page is served, a game
 * started and clicked (a browser plays nothing before a press), and then
 *
 *   - a tune from the day starts and its playhead moves;
 *   - a storm card's weather is put on the town and danger cuts in within seconds;
 *   - clearing it brings the calm back;
 *   - the Settings sheet names what is playing, its composer and its licence;
 *   - the Music slider at nothing stops it.
 *
 * Screenshots go to docs/world/proofs/music/ (git-ignored), like every proof.
 *
 *   node tools/music-proof.mjs
 */
import { createServer } from 'node:http';
import { readFileSync, existsSync, mkdirSync, statSync } from 'node:fs';
import { join, dirname, extname, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world/proofs/music');
let chromium;
try { ({ chromium } = createRequire(import.meta.url)('playwright')); } catch (e) {
  console.log('music-proof needs Playwright and a Chromium; nothing here depends on it.');
  process.exit(0);
}
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.webm': 'audio/webm', '.bin': 'application/octet-stream' };

/* a file server that answers a range, the way GitHub Pages does, so the audio can stream */
const server = createServer((req, res) => {
  const path = normalize(decodeURIComponent(req.url.split('?')[0])).replace(/^(\.\.[/\\])+/, '');
  let file = join(DOCS, path);
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, 'index.html');
  if (!file.startsWith(DOCS) || !existsSync(file)) { res.writeHead(404); res.end(); return; }
  const body = readFileSync(file), type = TYPES[extname(file)] || 'application/octet-stream', m = /bytes=(\d+)-(\d*)/.exec(req.headers.range || '');
  if (m) {
    const a = Number(m[1]), b = m[2] ? Number(m[2]) : body.length - 1;
    res.writeHead(206, { 'content-type': type, 'content-range': `bytes ${a}-${b}/${body.length}`, 'accept-ranges': 'bytes', 'content-length': b - a + 1 });
    res.end(body.subarray(a, b + 1));
  } else { res.writeHead(200, { 'content-type': type, 'accept-ranges': 'bytes', 'content-length': body.length }); res.end(body); }
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const base = `http://127.0.0.1:${server.address().port}/world/index.html`;
mkdirSync(OUT, { recursive: true });

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
const errors = [];
page.on('pageerror', (e) => errors.push(e.stack || e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });
await page.goto(`${base}?seed=7&beside=1&tutorial=0`);
await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 30000 });
await page.waitForTimeout(1500);
await page.evaluate(() => { window.SoundKit.volume('music', 0.5); window.SoundKit.volume('master', 1); });
await page.mouse.click(640, 400);
const st = () => page.evaluate(() => window.WorldPage.music().state());
/* past the first minute's dawn, so the day is an ordinary day */
await page.waitForTimeout(3000);
let s = await st();
check('a tune starts once the page has been pressed', !!s.track && s.playing, JSON.stringify(s));
/* the first tune may take a few seconds to arrive while the world is still being stood up */
for (let k = 0; k < 30 && !(s.at > 1); k++) { await page.waitForTimeout(500); s = await st(); }
check('and its playhead moves (the browser is really playing it)', s.at > 1, `${s.at.toFixed(2)} s into ${s.track}`);
const calm = s.mood;

await page.evaluate(() => window.World.current.setWeather('card:storm'));
await page.waitForTimeout(3500);
s = await st();
check('a storm on the town cuts in as danger within seconds', s.mood === 'danger', JSON.stringify(s));
await page.screenshot({ path: join(OUT, '01-storm.png') });

await page.evaluate(() => window.World.current.setWeather('auto'));
await page.waitForTimeout(9000);
s = await st();
check('and when it clears the calm comes back', s.mood !== 'danger', `${calm} -> ${s.mood}`);

await page.evaluate(() => { const b = [...document.querySelectorAll('#bar button')].find((x) => /settings/i.test(x.textContent + x.title)); if (b) b.click(); });
await page.waitForTimeout(400);
await page.evaluate(() => { const d = document.querySelector('#menu details.mix'); if (d) d.open = true; });
await page.waitForTimeout(200);
const line = await page.evaluate(() => (document.querySelector('#menu .playing') || {}).textContent || '');
check('the Settings sheet says what is playing and why it is free', /Public Domain/.test(line), line);
const box = await page.evaluate(() => { const m = document.querySelector('#menu'); if (!m) return null; const r = m.getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height }; });
if (box && box.width) await page.screenshot({ path: join(OUT, '02-settings.png'), clip: box });

await page.evaluate(() => window.SoundKit.volume('music', 0));
await page.waitForTimeout(1200);
s = await st();
check('the Music slider at nothing stops it', !s.playing && s.mood === null, JSON.stringify(s));
check('no errors on the page', errors.length === 0, errors.slice(0, 3).join(' | '));

await browser.close();
server.close();
console.log(failed ? `\n${failed} check(s) failed` : `\nall music proofs pass; screenshots in ${OUT}`);
process.exit(failed ? 1 : 0);
