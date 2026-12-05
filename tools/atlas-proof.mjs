#!/usr/bin/env node
/**
 * The Atlas on the 3D page, looked at in a browser (docs/js/atlassheet.js;
 * ADVENTURE.md step 6, GOOD-TO-GREAT 3.2). Nothing else draws it, so this does,
 * playing one voyage through the page's own act() and its own end of the day:
 *
 *   1. the sheet opened at home with no ship: THE map (maps.main), drawn from its
 *      own relief layers, your harbour marked;
 *   2. a ship bought and goods put aboard, each a hero move;
 *   3. a port picked: the course weighed and the rounds it would take;
 *   4. the course set: she sails tonight;
 *   5. a night or two later: the ship moved on along her course, sailed part solid,
 *      the rounds left fallen - once caught while she is still sailing on screen,
 *      and once on the whole Earth;
 *   6. making port: the sheet opens on the quay, and the hold sells there;
 *   7. the same sheet at a phone's width.
 *
 * No opening reaches a harbour (R-133), so this stands one in the town by hand,
 * as tools/check-voyages.mjs does. Writes docs/world/proofs/atlas/ (git-ignored,
 * like every proof). Needs the pre-installed Chromium.
 *
 *   node tools/atlas-proof.mjs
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
if (!chromium) { console.log('atlas-proof: no Playwright here, so nothing was photographed.'); process.exit(0); }

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world', 'proofs', 'atlas');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.glb': 'model/gltf-binary', '.webm': 'audio/webm' };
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
const page = await browser.newPage({ viewport: { width: 1360, height: 860 } });
const errors = [];
page.on('pageerror', (e) => errors.push(e.stack || e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });
await page.addInitScript(() => { try { localStorage.setItem('game1.world.tutorial', JSON.stringify({ on: false, steps: false, tips: false, callouts: false, step: 99, seen: {} })); localStorage.setItem('game1.world.detail', 'low'); localStorage.setItem('game1.world.dice', 'off'); } catch (e) { /* none */ } });
await page.goto(`${base}?seed=6&hero=corin-vale&far=1&beside=1`);
await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 30000 });
await page.evaluate(() => { if (WorldPage.tutorial && WorldPage.tutorial.setOn) WorldPage.tutorial.setOn(false); });

/* the board is drawn once its layers have loaded */
const loaded = () => page.waitForFunction(() => { const im = [...document.querySelectorAll('#atlassheet svg image')]; return im.length > 0; }, null, { timeout: 15000 }).then(() => page.waitForTimeout(1200));
const shot = async (name) => { await page.evaluate(() => document.querySelectorAll('[data-jr="close"]').forEach((b) => b.click())); await page.waitForTimeout(300); return page.screenshot({ path: join(OUT, `${name}.png`) }); };
const sheet = () => page.evaluate(() => { const s = document.getElementById('atlassheet'); return { open: s.style.display === 'block', text: s.innerText, layers: [...s.querySelectorAll('svg image')].map((i) => i.getAttribute('href')), course: s.querySelectorAll('svg path.as-course.ahead').length, sailed: s.querySelectorAll('svg path.as-course:not(.ahead)').length, ship: !!s.querySelector('#as-ship') }; });
const voyage = () => page.evaluate(() => Voyages.voyageOf(WorldPage.table(), WorldPage.me()));
const night = async () => {
  await page.evaluate(() => WorldPage.endDay(false));
  await page.waitForFunction(() => document.getElementById('night').style.display === 'flex', null, { timeout: 20000 }).catch(() => {});
  await page.waitForTimeout(500);
  const btn = await page.$('#n-day');
  if (btn) await btn.click();
  await page.waitForFunction(() => document.getElementById('night').style.display !== 'flex', null, { timeout: 20000 }).catch(() => {});
};

/* a harbour at home, stood by hand (R-133), and coin and grain to sail with */
await page.evaluate(() => { const t = WorldPage.table(), tw = t.seats[WorldPage.me()].town; tw.buildings.push({ id: 'dock', uid: 9001 }, { id: 'harbour', uid: 9002 }); tw.coin += 600; tw.stock.grain = (tw.stock.grain || 0) + 20; });
const main = await page.evaluate(() => GameData.raw.manifest.maps.main);

{ // 1. home, no ship
  await page.keyboard.press('o');
  await loaded();
  const s = await sheet();
  check('O opens the Atlas', s.open);
  check(`it is THE map (${main}), drawn from its own relief layers`, s.layers.length >= 3 && s.layers.every((h) => h.includes(`map/layers/${main}/`)), s.layers.map((h) => h.split('/').pop()).join(', '));
  check('...and offers a ship at the harbour (Law 14.5.2)', /Buy a ship here/i.test(s.text));
  await shot('1-home-no-ship');
}
{ // 2. a ship bought, goods aboard
  await page.click('[data-ado="buy-ship"]');
  await loaded();
  const v = await voyage();
  check('a ship is bought through the hero\'s move', !!v && !!v.ship && v.aboard && v.stow);
  await page.fill('[data-aqty="grain"]', '8');
  await page.click('[data-aload="grain"]');
  await loaded();
  const v2 = await voyage();
  check('...and grain goes aboard through the hero\'s move', v2.ship.hold.grain === 8);
  await shot('2-ship-bought-grain-aboard');
}
{ // 3. a course weighed
  await page.evaluate(() => WorldPage.atlas().pick('london'));
  await loaded();
  const s = await sheet();
  check('picking London draws the course weighed', s.course >= 1 && /London/.test(s.text));
  await shot('3-course-weighed-london');
}
let rounds0 = 0;
{ // 4. the course set
  await page.click('[data-asail="london"]');
  await loaded();
  const v = await voyage();
  rounds0 = v && v.sea ? v.sea.left : 0;
  const expect = await page.evaluate(() => { const p = Voyages.plan(Voyages.destOf(WorldPage.table().seats[WorldPage.me()].place), Voyages.destOf('london')); return p.rounds; });
  check('Sail sets the course; she sails tonight', !!(v && v.sea) && v.sea.next === 0);
  check('...for the rounds the Atlas says (Voyages.plan)', rounds0 === expect, `${rounds0} vs ${expect}`);
  const s = await sheet();
  check('...and the sheet says the rounds to go, on the example wind rule', new RegExp(`${rounds0} rounds? to go`).test(s.text) && /P-66/.test(s.text));
  await shot('4-course-set');
}
{ // 5. round by round
  /* a night may make no new hex - she beats against the wind (the log says so) - so sail until one does,
     with the sheet open, and catch her while the night's sailing is still being drawn */
  const shipXY = () => page.evaluate(() => { const g = document.querySelector('#as-ship > g'); return g ? g.getAttribute('transform') : null; });
  let nights = 0, mid = null, end = null;
  do {
    if (!(await page.evaluate(() => WorldPage.atlas().isOpen()))) await page.keyboard.press('o');
    await night(); nights += 1;
    if (!(await page.evaluate(() => WorldPage.atlas().isOpen()))) await page.keyboard.press('o');
    await page.waitForTimeout(250);
    mid = await shipXY();
    await shot('5a-night-sailing-on-screen');
    await page.waitForTimeout(2000);
    end = await shipXY();
  } while ((await voyage()).sea && !(await voyage()).sea.next && nights < 4);
  check('on screen she sails the night\'s hexes, not jumps them', mid && end && mid !== end, `${mid} -> ${end}`);
  await loaded();
  await page.waitForTimeout(1800);
  const v = await voyage(), s = await sheet();
  check('the nights move her along her course', v && v.sea && v.sea.next > 0, v && v.sea ? `${v.sea.next} hexes made in ${nights} night(s)` : 'not at sea');
  check('...the course sailed drawn solid, the rest dashed', s.sailed >= 1 && s.course >= 1);
  check('...and the rounds left come down', v && v.sea && v.sea.left < rounds0, v && v.sea ? `${v.sea.left} of ${rounds0}` : '');
  await shot('5b-first-night-settled');
  await page.click('[data-frame="earth"]');
  await loaded();
  await shot('5c-whole-earth');
  await page.click('[data-frame="course"]');
}
{ // 6. making port
  let n = 0;
  while ((await voyage()).sea && n < 30) { await night(); n += 1; }
  await page.waitForTimeout(600);
  await loaded();
  const h = await page.evaluate(() => WorldPage.table().seats[WorldPage.me()].hero);
  const s = await sheet();
  check('she makes London', h.port === 'london', `${n + 1} nights`);
  check('...and the Atlas opens on the quay', s.open && /The quay at London/i.test(s.text));
  await shot('6a-arrived-quay-market');
  const mk = await page.evaluate(() => Voyages.portMarket(WorldPage.table(), WorldPage.me()));
  const grain = mk.rows.find((r) => r.id === 'grain');
  check('the quay lists what the hold carries, at the engine\'s quote', grain && grain.carried > 0 && grain.sell > 0, grain ? `${grain.carried} grain at ${grain.sell}` : '');
  if (grain && grain.carried) {
    const purse = mk.purse;
    await page.click('[data-asell="grain"]');
    await loaded();
    const after = await page.evaluate(() => Voyages.portMarket(WorldPage.table(), WorldPage.me()));
    check('...and the hold sells there through the hero\'s move', after.purse > purse && !(after.rows.find((r) => r.id === 'grain') || {}).carried, `purse ${purse} -> ${after.purse}`);
  }
  await shot('6b-hold-sold');
}
{ // 7. a phone
  await page.setViewportSize({ width: 390, height: 844 });
  await page.evaluate(() => WorldPage.atlas().pick('lisbon'));
  await loaded();
  const wide = await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1);
  check('at a phone\'s width the sheet does not scroll sideways', wide);
  await shot('7-phone');
}

check('the page raised no error', errors.length === 0, errors.slice(0, 3).join(' | '));
await browser.close();
server.close();
console.log(failed ? `\n${failed} check(s) failed.` : `\nAll Atlas proofs pass; photographs in ${OUT}`);
process.exit(failed ? 1 : 0);
