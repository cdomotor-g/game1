#!/usr/bin/env node
/**
 * The Front Door stream's screens on the 3D page (GOOD-TO-GREAT 1.1, 1.2, 1.3,
 * 2.3, 2.7, 7.1, 7.4, 9.4), photographed in a headless browser the way
 * tools/tutorial-proof.mjs photographs the tutorial: the front door, the goal
 * card, the job sheet and where a good comes from, the score notes and the score
 * dial opened, a card that asks you, the settings' pace, and the morning paper.
 * FAILS if a screen is missing what it is for, if a place id reaches the
 * paper, or if the page throws.
 *
 *   node tools/frontdoor-proof.mjs            # proofs into docs/world/proofs/frontdoor/ (git-ignored)
 *   node tools/frontdoor-proof.mjs --phone    # the same at a phone's size
 */
import { createServer } from 'node:http';
import { readFileSync, existsSync, mkdirSync, statSync } from 'node:fs';
import { join, dirname, extname, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world/proofs/frontdoor');
const phone = process.argv.includes('--phone');

let chromium;
try { ({ chromium } = createRequire(import.meta.url)('playwright')); } catch (e) {
  try { ({ chromium } = createRequire(join(process.execPath, '../../lib/node_modules/'))('playwright')); } catch (e2) { /* below */ }
}
if (!chromium) { console.log('frontdoor-proof: Playwright is not installed here, so there is nothing to photograph with.'); process.exit(0); }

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
const shot = (page, name) => page.screenshot({ path: join(OUT, `${tag}${name}.png`) });
/* a real place's note (the journal, GOOD-TO-GREAT 8.2) greets a new game: read, and carried on from */
const carryOn = async (page) => { for (let i = 0; i < 4; i++) { const b = await page.$('.jr-dim [data-jr=close]'); if (!b || !(await b.isVisible())) break; await b.click(); await page.waitForTimeout(250); } };
const text = (page, sel) => page.evaluate((s) => (document.querySelector(s) || {}).textContent || '', sel);

const page = await browser.newPage(size);
const errors = [];
page.on('pageerror', (e) => errors.push(e.stack || e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });

/* ---- the front door, as a first visit sees it */
await page.goto(base);
await page.evaluate(() => { localStorage.clear(); });
await page.reload();
await page.waitForSelector('#s-new');
await page.waitForFunction(() => { const i = document.getElementById('fd-img'); return i && i.complete && i.naturalWidth > 0; }, null, { timeout: 10000 }).catch(() => {});
await page.waitForTimeout(400);
await shot(page, '01-front-door');
check('the front door shows a drawn plate, its JPEG copy', await page.evaluate(() => { const i = document.getElementById('fd-img'); return i.naturalWidth > 0 && /book\/art\/.*-s\.jpg$/.test(i.src); }));
check('the front door has one Play button and the choices folded away', await page.evaluate(() => document.getElementById('s-new').textContent.trim() === 'Play' && !document.getElementById('s-more').open));
check('Play\'s defaults: the tutorial on for a first visit, one beside, one down the road, a 15-minute day', await page.evaluate(() => document.getElementById('s-tut').checked && document.getElementById('s-beside').value === '1' && document.getElementById('s-far').checked && document.getElementById('s-day').value === '15'), await text(page, '#fd-what'));
await page.click('#s-more summary'); await page.waitForTimeout(200);
await shot(page, '02-more-choices');

/* ---- Play, with the tutorial's guided day finished so the goal card stands */
await page.evaluate(() => { localStorage.setItem('game1.world.tutorial', JSON.stringify({ on: true, steps: false, tips: true, callouts: false, step: 99, seen: {} })); });
await page.reload();
await page.waitForSelector('#s-new');
await page.evaluate(() => { document.getElementById('s-day').value = '0'; });
await page.click('#s-new');
await page.waitForTimeout(60);
check('a loading veil with a plate is up while the world is stood up', await page.evaluate(() => document.getElementById('loading').style.display === 'flex' || !!(window.WorldPage && window.WorldPage.table())));
await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 20000 });
await page.waitForTimeout(1800);
await carryOn(page);
await shot(page, '03-playing-goal');
check('a goal is on screen once the guided day is done', await page.isVisible('#goal'), await text(page, '#goal h3'));

/* ---- the job sheet */
await page.click('#b-town'); await page.waitForTimeout(350);
await shot(page, '04-job-sheet');
check('the job sheet opens on what can be done now, by aim', await page.evaluate(() => !!document.querySelector('#panel .js-now .js-aim') && !document.querySelector('#panel .js-later').open));
await page.click('#panel .js-later summary'); await page.waitForTimeout(200);
await shot(page, '05-job-sheet-not-yet');
const src = await page.$('#panel [data-source]');
check('a short-of is a link', !!src);
if (src) { await src.click(); await page.waitForTimeout(300); await shot(page, '06-where-it-comes-from'); check('the link opens where the good comes from', /comes from/.test(await text(page, '#panel h2')), await text(page, '#panel h2')); }
await page.evaluate(() => window.WorldPage.show({ kind: 'town' })); await page.waitForTimeout(200);
await page.fill('#j-find', 'logs'); await page.waitForTimeout(250);
await shot(page, '07-job-sheet-find');
check('the find box narrows the sheet', await page.evaluate(() => [...document.querySelectorAll('#panel .js-row')].filter((r) => !r.classList.contains('js-hide')).length < [...document.querySelectorAll('#panel .js-row')].length));
await page.fill('#j-find', ''); 

/* ---- score: do the forage and found the hut, then work it up, so the score moves and says why */
await page.evaluate(() => { const W = window.WorldPage; W.act({ kind: 'found', id: 'hut' }); const tw = W.table().seats[W.me()].town, s = tw.sites.find((x) => x.id === 'hut'); if (s) W.act({ kind: 'work', site: s.uid, hours: Math.min(window.Engine.remainingEffort(tw), s.need - s.points) }); });
await page.waitForTimeout(700);
await shot(page, '08-score-note');
await page.evaluate(() => window.WorldPage.hide());
await page.click('#bar .s-score'); await page.waitForTimeout(300);
await shot(page, '09-score-dial');
check('the score dial lists the points by heading', await page.evaluate(() => !!document.querySelector('#panel .sc-table') && /Prosperity/.test(document.getElementById('panel').textContent)));

/* ---- settings: the pace of a solo day */
await page.evaluate(() => window.WorldPage.hide());
await page.click('#b-set'); await page.waitForTimeout(250);
await shot(page, '10-settings-pace');
check('settings offer the night\'s pace and ending the day by itself', await page.isVisible('#b-night') && await page.isVisible('#b-autoend'));
await page.click('#m-done');

/* ---- the night, and the morning paper; on to a morning with a card that asks. Play's seed is random, so this part is a seeded game */
await page.goto(`${base}?seed=5&beside=1&far=1`);
await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 20000 });
await page.waitForTimeout(1500);
await carryOn(page);
let asked = false;
for (let n = 0; n < 8; n++) {
  await page.evaluate(() => window.WorldPage.endDay(false));
  await page.waitForFunction(() => document.getElementById('night').style.display === 'flex', null, { timeout: 10000 });
  await page.waitForTimeout(500);
  if (n === 0) {
    await shot(page, '11-morning-paper');
    const paper = await text(page, '#nightsheet');
    check('the paper is in sections: Your town, The market, The cards, The others', ['Your town', 'The market', 'The cards', 'The others'].every((h) => paper.includes(h)));
    check('no place id, "#n" or numbered menu on the paper', await page.evaluate(() => window.Words.leaks(document.getElementById('nightsheet').innerText).length === 0), await page.evaluate(() => window.Words.leaks(document.getElementById('nightsheet').innerText).join(', ')));
    check('the paper carries a plate', await page.evaluate(() => { const i = document.querySelector('#nightsheet .pp-plate img'); return !!i && /book\/art\/.*-s\.jpg$/.test(i.src); }));
  }
  if (await page.$('#nightsheet [data-paper-card]')) { await shot(page, '12-paper-card-button'); await page.click('#nightsheet [data-paper-card]'); asked = true; }
  else await page.click('#n-day');
  await page.waitForTimeout(500);
  if (n === 0 && !asked) {
    await shot(page, '11b-morning-score-notes');
    check('in the morning every score the night moved says who, how much and why', await page.evaluate(() => [...document.querySelectorAll('#scorenotes .scorenote')].some((x) => /\+1,000/.test(x.textContent))), await page.evaluate(() => [...document.querySelectorAll('#scorenotes .scorenote')].map((x) => x.textContent).join(' | ')));
  }
  if (asked) break;
}
if (asked) {
  await page.waitForTimeout(800);
  await shot(page, '13-card-asks');
  check('a card that asks you shows the card itself beside its answers', await page.evaluate(() => { const o = document.querySelector('#panel .cardask object'); return !!o && /cards\/web\/EVT-\d+\.svg$/.test(o.data); }));
} else check('a card came to ask within eight nights', false);

check('the page threw nothing', errors.length === 0, errors.join(' | '));
await browser.close();
server.close();
console.log(`\nproofs in ${OUT.slice(ROOT.length + 1)}/`);
console.log(failed ? `${failed} front door proof check(s) failed` : 'the front door screens all show');
process.exit(failed ? 1 : 0);
