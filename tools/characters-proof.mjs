#!/usr/bin/env node
/**
 * Computer players with character on the 3D page (Good to great 5.6),
 * photographed in a headless browser the way tools/deals-proof.mjs photographs
 * the Deals tab: the start sheet's choice of how hard they play and who they
 * are, a computer player saying a line with its face as it plays, and one
 * answering your offer in its own words. FAILS if any of those is missing or
 * the page throws.
 *
 *   node tools/characters-proof.mjs            # proofs into docs/world/proofs/characters/ (git-ignored)
 *   node tools/characters-proof.mjs --phone    # the same at a phone's size
 */
import { createServer } from 'node:http';
import { readFileSync, existsSync, mkdirSync, statSync } from 'node:fs';
import { join, dirname, extname, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world/proofs/characters');
const phone = process.argv.includes('--phone');

let chromium;
try { ({ chromium } = createRequire(import.meta.url)('playwright')); } catch (e) {
  try { ({ chromium } = createRequire(join(process.execPath, '../../lib/node_modules/'))('playwright')); } catch (e2) { /* below */ }
}
if (!chromium) { console.log('characters-proof: Playwright is not installed here, so there is nothing to photograph with.'); process.exit(0); }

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
const size = phone ? { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true } : { viewport: { width: 1280, height: 800 }, deviceScaleFactor: 2 };
const tag = phone ? 'phone-' : '';
const shot = (page, name) => page.screenshot({ path: join(OUT, `${tag}${name}.png`) });
const carryOn = async (page) => { for (let i = 0; i < 4; i++) { const b = await page.$('.jr-dim [data-jr=close]'); if (!b || !(await b.isVisible())) break; await b.click(); await page.waitForTimeout(250); } };

/* the start sheet at twice the pixels, for a person to read; the 3D game at one, because swiftshader takes longer to draw a frame at two than the speech card stays up */
const page = await browser.newPage(size);
const errors = [];
page.on('pageerror', (e) => errors.push(e.stack || e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });

/* ---- the start sheet: how hard they play, and who they are */
await page.goto(base);
await page.evaluate(() => { localStorage.clear(); localStorage.setItem('game1.world.tutorial', JSON.stringify({ on: false, steps: false, tips: false, callouts: false, step: 99, seen: {} })); });
await page.reload();
await page.waitForSelector('#s-new');
await page.click('#s-more summary');
await page.selectOption('#s-beside', '2');
await page.waitForTimeout(400);
await page.evaluate(() => document.getElementById('s-diff').scrollIntoView({ block: 'center' }));
await page.waitForTimeout(200);
await shot(page, '01-start-sheet');
const diffs = await page.evaluate(() => [...document.querySelectorAll('#s-diff option')].map((o) => o.value));
check('the start sheet offers every difficulty, fair first', JSON.stringify(diffs) === JSON.stringify(['gentle', 'fair', 'sharp']) && await page.evaluate(() => document.getElementById('s-diff').value === 'fair'), diffs.join(', '));
check('the difficulty choice fits inside the sheet', await page.evaluate(() => { const a = document.getElementById('s-diff').getBoundingClientRect(), b = document.querySelector('#start .sheet').getBoundingClientRect(); return a.right <= b.right && a.left >= b.left; }));
const roster = await page.evaluate(() => [...document.querySelectorAll('.bc-roster .bc-who')].map((x) => x.textContent));
check('the start sheet names each computer player with its temperament', roster.length === 3 && roster.every((x) => /Steady|Hoarder|Merchant|Builder/.test(x)), roster.join(' | '));
check('each has a face: its card\'s plate, the small JPEG', await page.evaluate(() => [...document.querySelectorAll('.bc-roster .bc-face')].every((f) => /book\/art\/character-chr-\d+-s\.jpg/.test(f.style.backgroundImage))));
check('what Play starts says how hard they play', /playing fair/.test(await page.evaluate(() => document.getElementById('fd-what').textContent)));

/* ---- a game: a computer player says a line now and then, with its face */
await page.close();
const game = await browser.newPage({ ...size, deviceScaleFactor: 1 });
game.on('pageerror', (e) => errors.push(e.stack || e.message));
game.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });
await game.goto(base);
await game.evaluate(() => { localStorage.clear(); localStorage.setItem('game1.world.tutorial', JSON.stringify({ on: false, steps: false, tips: false, callouts: false, step: 99, seen: {} })); });
await game.goto(`${base}?seed=4&beside=2&far=1&diff=fair`);
await game.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 20000 });
await game.waitForTimeout(1200);
await carryOn(game);
check('a seat keeps the difficulty it was given', await game.evaluate(() => window.WorldPage.table().seats.slice(1).every((s) => s.difficulty === 'fair')));
/* a line is said now and then, as the computer players play: wait for one in daylight, ending days until one comes */
let spoke = false;
for (let day = 0; day < 6 && !spoke; day++) {
  if (day) {
    await game.evaluate(() => window.WorldPage.endDay(false));
    await game.waitForFunction(() => document.getElementById('night').style.display === 'flex', null, { timeout: 10000 }).catch(() => {});
    await game.waitForTimeout(600);
    await game.evaluate(() => document.querySelector('.bc-say').classList.remove('on'));
    const btn = (await game.$('#nightsheet [data-paper-card]')) || (await game.$('#n-day'));
    if (btn) await btn.click();
    await game.waitForTimeout(300);
    await carryOn(game);
  }
  /* polled on a timer, not on frames: the 3D view can hold a frame back for seconds under a software renderer */
  spoke = await game.waitForFunction(() => { const e = document.querySelector('.bc-say.on'), f = e && e.querySelector('.bc-face'); return e ? { text: e.textContent, face: f ? f.style.backgroundImage : '' } : false; }, null, { timeout: 15000, polling: 100 }).then((h) => h.jsonValue(), () => false);
}
const faced = !!spoke && /character-chr-\d+-s\.jpg/.test(spoke.face);
/* the photograph: the same line, said again with nothing open over the view, and taken at once */
if (spoke) { await game.evaluate(() => { const W = window.WorldPage, l = W.talk.last(); W.hide(); W.talk.said(l.seat, l.moment, true); }); await shot(game, '02-a-line-as-it-plays'); }
check('a computer player says a line as it plays, with its face', faced, spoke ? spoke.text : 'nothing said in six days');
if (process.env.DBG) await game.evaluate(() => { const el = document.querySelector('.bc-say'); window.__cls = []; new MutationObserver(() => window.__cls.push([performance.now() | 0, el.className, el.textContent.slice(0, 30)])).observe(el, { attributes: true, childList: true }); });
const once = await game.evaluate(() => { const W = window.WorldPage, t = W.table(); return t.seats.map((s, i) => i).filter((i) => i !== W.me()).every((i) => { W.talk.said(i, 'found'); return W.talk.said(i, 'sell') === null; }); });
check('one line a day each, at most', once);

/* ---- an offer to a computer player it cannot take: its answer, in its own words */
const asked = await game.evaluate(() => {
  const W = window.WorldPage, t = W.table(), me = W.me();
  const to = t.seats.findIndex((s, i) => i !== me && s.place === t.seats[me].place);
  const ok = W.act({ kind: 'offer', to, give: { coin: 1 }, get: { coin: Math.max(2, Math.min(t.seats[to].town.coin, 20)) } });
  return { ok, phase: t.phase, to, name: t.seats[to].name, line: W.talk.line(to, 'decline') };
});
await game.evaluate(() => window.WorldPage.hide());
const said = await game.evaluate(() => (document.querySelector('.bc-say.on q') || {}).textContent || '');
await shot(game, '03-answering-your-offer');
if (process.env.DBG) console.log(await game.evaluate(() => JSON.stringify(window.__cls)), await game.evaluate(() => [...document.querySelectorAll('.bc-say')].map((e) => e.outerHTML.slice(0, 300) + ' ' + getComputedStyle(e).display)));
check('a computer player answers your offer in its own words, by its temperament', said && said === asked.line, `${asked.name}: ${said || JSON.stringify(asked)}`);

/* ---- a computer player's own offer: made through the table, said in its own words, waiting in your Deals tab */
const own = await game.evaluate(() => {
  const W = window.WorldPage, t = W.table(), me = W.me();
  /* a neighbour whose temperament offers spare food, since it is spare food the proof gives it */
  const here = (i) => i !== me && t.seats[i].place === t.seats[me].place;
  const from = t.seats.findIndex((s, i) => here(i) && window.Bots.mindOf(t, i).w.offersFood);
  const town = t.seats[from].town; town.stock = { ...town.stock, grain: 400 };
  t.offers = t.offers.filter((o) => o.from !== from);
  t.deals = []; /* a bot that has been refused by you before leaves you alone (it learns): stage a fresh table */
  const kept = [];
  /* it asks one neighbour a day, in turn from a place that changes with the day: take the days until it is you */
  const round = t.round; let made = 0, offer;
  for (let d = 0; d < t.seats.length && !offer; d++) {
    t.round = round + d; t.offers = t.offers.filter((o) => o.from !== from);
    made = window.Bots.makeOffers(window.Table, t, from, (a) => kept.push(a), { computer: (j) => j !== me });
    offer = t.offers.find((o) => o.from === from && o.to === me);
  }
  t.round = round;
  const mine = W.talk.said(from, 'offer', true);
  return { from, name: town && t.seats[from].name, made, offer: !!offer, said: mine, line: W.talk.line(from, 'offer') };
});
await game.evaluate(() => window.WorldPage.hide());
await game.evaluate((o) => window.WorldPage.talk.said(o.from, 'offer', true), own);
await shot(game, '05-its-own-offer');
check('a computer player makes an offer of its own, to you, through the table', own.made > 0 && own.offer, `${own.name}: ${own.made} made`);
check('it says so in its own words, by its temperament', !!own.line && own.said === own.line, own.line || 'no line');
await game.keyboard.press('m');
await game.waitForTimeout(300);
await game.click('.panel.prices [data-tab="deals"]').catch(() => {});
await game.waitForTimeout(300);
const dealsText = await game.evaluate(() => (document.querySelector('.panel.prices') || { textContent: '' }).textContent);
await shot(game, '06-its-offer-in-deals');
check('its offer waits in your Deals tab, to accept or decline', /offers/.test(dealsText) && /Accept/.test(dealsText), (dealsText.match(/[A-Z][^.]{0,40} offers[^.]{0,60}/) || [''])[0]);

/* ---- their town's sheet says how they play */
await game.evaluate((to) => window.WorldPage.show({ kind: 'theirs', seat: to }), asked.to);
await game.waitForTimeout(300);
const theirs = await game.evaluate(() => document.getElementById('panel').textContent);
await shot(game, '04-their-town');
check('their town\'s sheet says how they play', /Way of playing: Builder/.test(theirs) && /Playing fair/.test(theirs), (theirs.match(/Way of playing[^.]*\./) || [''])[0]);

check('the page threw nothing', errors.length === 0, errors.slice(0, 3).join(' | '));
await browser.close(); server.close();
console.log(failed ? `\n${failed} check(s) failed` : `\nall character proofs pass - ${OUT}`);
process.exit(failed ? 1 : 0);
