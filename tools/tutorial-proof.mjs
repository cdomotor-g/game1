#!/usr/bin/env node
/**
 * The 3D world's tutorial, played through in a headless browser and photographed
 * at every step. tools/check-tutorial.mjs proves the words and the wiring; this
 * looks at them, the way card-proof looks at a card: nothing else here sees the
 * coach, the rings, the markers in the world, the tips or the handbook.
 *
 * It plays the guided day as a new player would - next, look, walk, find the
 * town hall, use it, forage, found a hut, work the site, the stall, the road,
 * end the day, the morning - and FAILS if a step does not pass on the move it
 * asks for, or if the page throws. It also opens a game whose round-1 Wildfire
 * burns the town hall (seed 105), to see its call-out and the town's sheet still open, and the
 * tutorial switched off, to see that the page is as it was.
 *
 *   node tools/tutorial-proof.mjs            # proofs into docs/world/proofs/tutorial/ (git-ignored)
 *   node tools/tutorial-proof.mjs --phone    # the same at a phone's size
 *
 * Needs Playwright and a Chromium (a machine without them gets a message, not a stack trace).
 */
import { createServer } from 'node:http';
import { readFileSync, existsSync, mkdirSync, statSync } from 'node:fs';
import { join, dirname, extname, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world/proofs/tutorial');
const phone = process.argv.includes('--phone');

let chromium;
try { ({ chromium } = createRequire(import.meta.url)('playwright')); } catch (e) {
  try { ({ chromium } = createRequire(join(process.execPath, '../../lib/node_modules/'))('playwright')); } catch (e2) { /* below */ }
}
if (!chromium) { console.log('tutorial-proof: Playwright is not installed here, so there is nothing to photograph with. Nothing is wrong with the tutorial for that; tools/check-tutorial.mjs still checks it.'); process.exit(0); }

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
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
const size = phone ? { viewport: { width: 390, height: 844 }, deviceScaleFactor: 1, isMobile: true, hasTouch: true } : { viewport: { width: 1280, height: 800 } };
const tag = phone ? 'phone-' : '';

async function open(query) {
  const page = await browser.newPage(size);
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.stack || e.message));
  page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });
  await page.goto(`${base}?${query}`);
  await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 20000 });
  await page.waitForTimeout(1500);
  return { page, errors };
}
const shot = (page, name) => page.screenshot({ path: join(OUT, `${tag}${name}.png`) });
const stepOf = (page) => page.evaluate(() => window.WorldPage.tutorial.step());
/** Stand the player a few metres from the nearest thing of a kind, facing it. */
const standBy = (page, kind, id) => page.evaluate(([kind, id]) => {
  const v = window.World.current, o = v.picks().find((x) => x.userData.kind === kind && (!id || x.userData.id === id) && !x.userData.faceCamera);
  if (!o) return false;
  const P = new window.THREE.Vector3(); o.getWorldPosition(P);
  const dx = v.you.x - P.x, dz = v.you.z - P.z, d = Math.hypot(dx, dz) || 1;
  v.you.x = P.x + (dx / d) * 6; v.you.z = P.z + (dz / d) * 6; v.you.yaw = Math.atan2(-dx, -dz); v.you.pitch = -0.05;
  return true;
}, [kind, id]);

{ // the guided day, step by step
  const { page, errors } = await open('seed=7&beside=1&far=1&tutorial=1');
  await page.evaluate(() => { try { localStorage.removeItem('game1.world.tutorial'); } catch (e) { /* */ } });
  await page.reload();
  await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World.current, null, { timeout: 20000 });
  await page.waitForTimeout(1500);
  const expect = async (want, name, why) => { await page.waitForTimeout(350); const got = await stepOf(page); await shot(page, name); check(`${why}: on to "${want}"`, got === want, `step is ${got}`); };
  await expect('welcome', '01-welcome', 'a new game opens the guided day');
  await page.click('.tut-coach [data-tc=next]');
  await expect('bar', '02-bar', 'Next');
  await page.hover('[data-tip=hours]'); await page.waitForTimeout(250); await shot(page, '02b-tip');
  check('a tip shows under the pointer on the bar', await page.isVisible('.tut-tip'));
  await page.click('.tut-coach [data-tc=next]');
  await expect('look', '03-look', 'Next');
  await page.evaluate(() => { window.World.current.you.yaw += 1.2; });
  await expect('walk', '04-walk', 'looking round');
  await page.evaluate(() => { window.World.current.you.z -= 6; });
  await expect('hall', '05-hall', 'walking');
  check('the marker points at the town hall', await page.isVisible('.tut-mark:not(.call)'));
  await standBy(page, 'building', 'town-hall');
  await expect('use', '06-use', 'reaching the town hall');
  await page.keyboard.press('e');
  await expect('job', '07-job', 'opening it');
  await page.click('#panel [data-job="forage"]');
  await expect('found', '08-found', 'foraging');
  await page.click('#panel [data-found="hut"]');
  await expect('site', '09-site', 'founding a hut');
  await page.keyboard.press('Escape');
  await standBy(page, 'site');
  await page.keyboard.press('e'); await page.waitForTimeout(200);
  await page.click('#panel [data-work="1"]');
  await expect('stock', '10-stock', 'working the site');
  await page.keyboard.press('Escape');
  await page.click('.tut-coach [data-tc=next]');
  await expect('market', '11-market', 'Next');
  await standBy(page, 'stall'); await page.keyboard.press('e');
  await expect('road', '12-road', 'opening the stall');
  check('the stall with no market says so and offers no trade', await page.evaluate(() => /no market of your own/.test(document.getElementById('panel').textContent) && !document.querySelector('#panel [data-buy]')));
  await shot(page, '11b-stall');
  await page.keyboard.press('Escape');
  await standBy(page, 'road'); await page.keyboard.press('e');
  await expect('end', '13-end', 'opening the signpost');
  check('the signpost says what setting out costs, and holds the button when the hours are not there', await page.evaluate(() => /Loading and setting out take/.test(document.getElementById('panel').textContent) && (window.Engine.remainingEffort(window.WorldPage.table().seats[0].town) >= 2 || document.querySelector('#panel [data-send]').disabled)));
  await page.keyboard.press('Escape');
  await page.click('#b-end'); await page.waitForTimeout(1500);
  await expect('night', '14-night', 'ending the day');
  await page.click('#n-day');
  await expect('done', '15-done', 'the morning');
  /* a new day's hours: the signpost sends a trader, a pack of grain by porter */
  await standBy(page, 'road'); await page.keyboard.press('e'); await page.waitForTimeout(300);
  await page.click('#panel [data-lplus="grain"]');
  await page.click('#panel [data-send]'); await page.waitForTimeout(300);
  await shot(page, '15b-trader-sent');
  check('the signpost sends a trader', await page.evaluate(() => !!window.WorldPage.table().seats[0].town.trader), await page.evaluate(() => document.getElementById('toast').textContent));
  await page.keyboard.press('Escape');
  await page.click('#b-help');
  await expect(null, '16-handbook', 'opening the handbook finishes the guided day');
  await page.click('.tut-help nav [data-tab=words]'); await shot(page, '17-words');
  await page.click('.tut-help nav [data-tab=settings]'); await shot(page, '18-switches');
  await page.click('.tut-help [data-pref=on]'); await page.waitForTimeout(200);
  check('the switch turns the tutorial off', !(await page.evaluate(() => window.WorldPage.tutorial.isOn())));
  await page.click('.tut-help [data-th=close]');
  await page.hover('[data-tip=hours]'); await page.waitForTimeout(250);
  check('with the tutorial off no tip is drawn (the browser\'s own title is)', !(await page.isVisible('.tut-tip')));
  await shot(page, '19-off');
  check('the guided day threw nothing', errors.length === 0, errors.join(' | '));
  await page.close();
}
{ // a round-1 Wildfire that burns the town hall: its call-out, and the town's sheet from the bar
  const { page, errors } = await open('seed=105&beside=1&far=1&tutorial=1');
  await page.evaluate(() => { localStorage.setItem('game1.world.tutorial', JSON.stringify({ on: true, steps: false, tips: true, callouts: true, step: 99, seen: {} })); });
  await page.reload();
  await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World.current, null, { timeout: 20000 });
  await page.waitForTimeout(1500);
  for (let i = 0; i < 6 && (await page.evaluate(() => window.WorldPage.tutorial.callout())) !== 'no-hall'; i++) {
    if (await page.isVisible('.tut-call [data-tk]')) await page.click('.tut-call [data-tk]');
    await page.waitForTimeout(600);
  }
  await shot(page, '20-burnt-hall');
  check('the burnt hall has its call-out', (await page.evaluate(() => window.WorldPage.tutorial.callout())) === 'no-hall');
  await page.click('#b-town'); await page.waitForTimeout(300);
  await shot(page, '21-your-town');
  check('Your town opens the ground work and the founding with the hall gone', await page.evaluate(() => /burnt down/.test(document.getElementById('panel').textContent) && !!document.querySelector('#panel [data-found="town-hall"]')));
  check('the burnt-hall game threw nothing', errors.length === 0, errors.join(' | '));
  await page.close();
}

await browser.close();
server.close();
console.log(`\nproofs in ${OUT.slice(ROOT.length + 1)}/`);
console.log(failed ? `${failed} tutorial proof check(s) failed` : 'the tutorial plays through');
process.exit(failed ? 1 : 0);
