#!/usr/bin/env node
/**
 * Trade between players (Good to great 5.4), seen in two browsers on one game
 * server: Ada and Bo at the Vale, with Berga, a computer player, beside them.
 * Ada opens Markets, Deals, and offers Bo grain for coin through the form; Bo's
 * page is told, opens Deals and accepts; Ada offers Berga a deal and Berga
 * answers at once. FAILS unless both pages and the server agree afterwards.
 * tools/check-trade.mjs proves the moves; this photographs the sheet.
 *
 *   node tools/deals-proof.mjs     # proofs into docs/world/proofs/deals/ (git-ignored)
 *
 * Needs Playwright and a Chromium (a machine without them gets a message, not a stack trace).
 */
import { mkdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
import { makeServer } from './server.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const OUT = join(ROOT, 'docs/world/proofs/deals');
let chromium;
try { ({ chromium } = createRequire(import.meta.url)('playwright')); } catch (e) {
  try { ({ chromium } = createRequire(join(process.execPath, '../../lib/node_modules/'))('playwright')); } catch (e2) { /* below */ }
}
if (!chromium) { console.log('deals-proof: Playwright is not installed here, so there is nothing to photograph with. tools/check-trade.mjs still checks the deals.'); process.exit(0); }
mkdirSync(OUT, { recursive: true });

const s = makeServer({ tick: 0 });
await new Promise((ok) => s.server.listen(0, '127.0.0.1', ok));
const base = `http://127.0.0.1:${s.server.address().port}`;
let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const post = async (path, body) => (await fetch(base + path, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) })).json();

const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
try {
  const made = await post('/api/games', { seed: 21, seats: [
    { name: 'Ada', people: 'human', place: 'vale', who: 'person' },
    { name: 'Bo', people: 'dwarf', place: 'vale', who: 'person' },
    { name: 'Berga', people: 'dwarf', place: 'vale', who: 'computer' },
  ] });
  const link = (seat) => `${base}/world/index.html?game=${made.id}&seat=${seat}&code=${made.codes.find((c) => c.seat === seat).code}`;
  const open = async (seat) => {
    const ctx = await browser.newContext({ viewport: { width: 1100, height: 760 } });
    const page = await ctx.newPage(), errors = [];
    page.on('pageerror', (e) => errors.push(e.stack || e.message));
    page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });
    await page.goto(link(seat));
    await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 30000 });
    await page.waitForTimeout(1200);
    /* the tutorial's call-outs would stand over the sheet: a returning player has them closed */
    await page.evaluate(() => { const tut = window.WorldPage.tutorial; if (tut && tut.stop) tut.stop(); document.querySelectorAll('.tut, .callout, .tip-pop').forEach((x) => { x.style.display = 'none'; }); });
    /* a real place's note may open the journal at dawn (docs/js/journal.js): read, and put away */
    await page.waitForTimeout(800);
    for (let k = 0; k < 3 && await page.locator('.jr-dim').isVisible().catch(() => false); k++) { await page.keyboard.press('Escape'); await page.waitForTimeout(300); }
    return { page, errors };
  };
  const ada = await open(0), bo = await open(1);
  const sheet = (p) => p.page.locator('.panel.prices');

  /* Ada: Markets, Deals, the form */
  await ada.page.keyboard.press('m');
  await ada.page.click('.panel.prices [data-tab="deals"]');
  await ada.page.selectOption('#dv-to', '1');
  await ada.page.fill('[data-q="give:grain"]', '4'); await ada.page.locator('[data-q="give:grain"]').dispatchEvent('change');
  await ada.page.fill('[data-q="get:coin"]', '14'); await ada.page.locator('[data-q="get:coin"]').dispatchEvent('change');
  await ada.page.waitForTimeout(200);
  check('Ada\'s Deals tab weighs the offer before it is sent', /at your market's prices/.test(await sheet(ada).textContent()));
  await sheet(ada).screenshot({ path: join(OUT, 'ada-make-an-offer.png') });
  await ada.page.click('#dv-send');
  await bo.page.waitForFunction(() => (window.WorldPage.table().offers || []).some((o) => o.to === 1), null, { timeout: 15000 }).catch(() => {});
  check('the offer reaches Bo\'s page by itself', await bo.page.evaluate(() => window.WorldPage.table().offers.some((o) => o.to === 1)));
  await bo.page.waitForTimeout(400);
  check('Bo\'s Markets button carries the count', (await bo.page.locator('#b-markets .badge').count()) === 1);
  await bo.page.screenshot({ path: join(OUT, 'bo-told.png') });

  /* Bo: Markets opens on Deals while an offer waits; accept */
  await bo.page.keyboard.press('m');
  check('Markets opens on Deals while an offer waits', (await bo.page.getAttribute('.panel.prices', 'data-tab')) === 'deals');
  await sheet(bo).screenshot({ path: join(OUT, 'bo-offer-to-you.png') });
  const coinBefore = await ada.page.evaluate(() => window.WorldPage.table().seats[0].town.coin);
  await bo.page.click('.panel.prices [data-deal^="accept:"]');
  await ada.page.waitForFunction((c) => window.WorldPage.table().seats[0].town.coin === c + 14, coinBefore, { timeout: 15000 }).catch(() => {});
  check('Bo accepts, and Ada\'s page sees the coin arrive', (await ada.page.evaluate(() => window.WorldPage.table().seats[0].town.coin)) === coinBefore + 14);

  /* Ada offers Berga, a computer player: answered at once */
  await ada.page.selectOption('#dv-to', '2');
  await ada.page.fill('[data-q="get:coin"]', '1'); await ada.page.locator('[data-q="get:coin"]').dispatchEvent('change');
  await ada.page.fill('[data-q="give:grain"]', '2'); await ada.page.locator('[data-q="give:grain"]').dispatchEvent('change');
  await ada.page.waitForTimeout(200);
  check('the tab says how a computer player answers', /computer player and answers at once/.test(await sheet(ada).textContent()));
  await sheet(ada).screenshot({ path: join(OUT, 'ada-offer-to-computer.png') });
  await ada.page.click('#dv-send');
  await ada.page.waitForTimeout(1200);
  const log = await ada.page.evaluate(() => window.WorldPage.table().seats[0].town.log.slice(-3).map((l) => l.text));
  check('Berga answers at once', log.some((l) => /Berga (declines|.*struck)|struck with Berga/.test(l)), log.join(' / '));
  await ada.page.screenshot({ path: join(OUT, 'ada-after.png') });

  const srv = s.games.get(made.id).table;
  const mark = (t) => JSON.stringify(t.seats.map((x) => [x.town.coin, Object.entries(x.town.stock).filter(([, n]) => n > 0).sort().join()]));
  const [ma, mb] = await Promise.all([ada, bo].map((p) => p.page.evaluate(() => JSON.stringify(window.WorldPage.table().seats.map((x) => [x.town.coin, Object.entries(x.town.stock).filter(([, n]) => n > 0).sort().join()])))));
  check('both pages hold what the server holds after the deals', ma === mark(srv) && mb === mark(srv));
  check('neither page threw', !ada.errors.length && !bo.errors.length, [...ada.errors, ...bo.errors].join(' | ').slice(0, 400));
} finally {
  await browser.close(); s.close();
}
console.log(failed ? `\n${failed} check(s) failed` : `\nall deals-proof checks pass; photographs in docs/world/proofs/deals/`);
process.exit(failed ? 1 : 0);
