#!/usr/bin/env node
/**
 * Two people on a server (ROADMAP step 7), seen in two browsers. tools/check-server.mjs
 * proves the referee; this opens docs/world/ twice - two separate browser profiles, one
 * game server - each at its own seat by its own link, makes a move in each, passes in each,
 * and FAILS unless both pages stand at the same game as the server after the night. It
 * photographs both, the way tutorial-proof photographs the tutorial.
 *
 *   node tools/server-proof.mjs     # proofs into docs/world/proofs/server/ (git-ignored)
 *
 * Needs Playwright and a Chromium (a machine without them gets a message, not a stack trace).
 */
import { mkdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
import { makeServer } from './server.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const OUT = join(ROOT, 'docs/world/proofs/server');
let chromium;
try { ({ chromium } = createRequire(import.meta.url)('playwright')); } catch (e) {
  try { ({ chromium } = createRequire(join(process.execPath, '../../lib/node_modules/'))('playwright')); } catch (e2) { /* below */ }
}
if (!chromium) { console.log('server-proof: Playwright is not installed here, so there is nothing to photograph with. tools/check-server.mjs still checks the server.'); process.exit(0); }
mkdirSync(OUT, { recursive: true });

const s = makeServer({ tick: 0 });
await new Promise((ok) => s.server.listen(0, '127.0.0.1', ok));
const base = `http://127.0.0.1:${s.server.address().port}`;
let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
try {
  /* the game is made from the start sheet, the way a person would: the other person is sent a link */
  const sheet = await (await browser.newContext({ viewport: { width: 1100, height: 700 } })).newPage();
  await sheet.goto(`${base}/world/index.html`);
  await sheet.waitForSelector('#s-share', { state: 'attached' });
  await sheet.evaluate(() => { document.getElementById('s-two').open = true; });
  await sheet.fill('#s-srv', base); await sheet.fill('#s-name', 'Ada'); await sheet.fill('#s-name2', 'Bo');
  await sheet.selectOption('#s-people', 'human'); await sheet.selectOption('#s-people2', 'dwarf');
  await sheet.click('#s-share');
  await sheet.waitForSelector('#s-theirs', { timeout: 10000 });
  await sheet.screenshot({ path: join(OUT, 'start-sheet-links.png') });
  const links = [await sheet.getAttribute('#s-mine', 'href'), await sheet.inputValue('#s-theirs')];
  const id = new URL(links[0]).searchParams.get('game');
  const made = { id };
  check('the start sheet makes a game and hands out a link for each person', links.every((l) => /[?&]game=/.test(l) && /[?&]code=/.test(l)) && links[0] !== links[1] && s.games.has(id));
  const link = (seat) => links[seat];
  const open = async (seat) => {
    const ctx = await browser.newContext({ viewport: { width: 1100, height: 700 } }); /* its own storage: a different house */
    const page = await ctx.newPage(), errors = [];
    page.on('pageerror', (e) => errors.push(e.stack || e.message));
    page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });
    await page.goto(link(seat));
    await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 30000 });
    await page.waitForTimeout(1200);
    return { page, errors };
  };
  const ada = await open(0), bo = await open(1);
  const who = (p) => p.page.evaluate(() => { const w = window.WorldPage; return { me: w.me(), name: w.table().seats[w.me()].name, hud: document.getElementById('hud') ? document.getElementById('hud').textContent : '' }; });
  const a0 = await who(ada), b0 = await who(bo);
  check('each page plays its own seat', a0.me === 0 && a0.name === 'Ada' && b0.me === 1 && b0.name === 'Bo', `${a0.name}, ${b0.name}`);
  check('the computer player played its first day on the server', (await ada.page.evaluate(() => window.WorldPage.game().moves.some((m) => m.s === 2))));
  await ada.page.screenshot({ path: join(OUT, 'ada-dawn.png') });
  await bo.page.screenshot({ path: join(OUT, 'bo-dawn.png') });

  /* Ada forages; Bo's page is told without being asked */
  await ada.page.evaluate(() => window.WorldPage.act({ kind: 'job', id: 'forage' }));
  await bo.page.waitForFunction(() => window.WorldPage.game().moves.some((m) => m.s === 0 && m.a && m.a.id === 'forage'), null, { timeout: 15000 }).catch(() => {});
  check('a move made in one house reaches the other page by itself', await bo.page.evaluate(() => window.WorldPage.game().moves.some((m) => m.s === 0 && m.a && m.a.id === 'forage')));
  await bo.page.evaluate(() => window.WorldPage.act({ kind: 'job', id: 'forage' }));
  await ada.page.waitForTimeout(800);

  /* both end the day: the night falls on both */
  await ada.page.evaluate(() => window.WorldPage.endDay());
  await ada.page.waitForTimeout(1500);
  check('one person passing does not end the day', (await ada.page.evaluate(() => window.WorldPage.table().round)) === 1);
  await bo.page.evaluate(() => window.WorldPage.endDay());
  const night = (p) => p.page.waitForFunction(() => document.getElementById('night').style.display === 'flex' && window.WorldPage.table().round === 2, null, { timeout: 20000 }).then(() => true, () => false);
  const [na, nb] = await Promise.all([night(ada), night(bo)]);
  check('when both have passed the night sheet comes up on both pages', na && nb);
  await ada.page.waitForTimeout(600);
  await ada.page.screenshot({ path: join(OUT, 'ada-night.png') });
  await bo.page.screenshot({ path: join(OUT, 'bo-night.png') });
  for (const p of [ada, bo]) await p.page.evaluate(() => document.getElementById('n-day').click());
  await ada.page.waitForTimeout(1500);

  const srv = s.games.get(made.id).table;
  const mark = (p) => p.page.evaluate(() => { const t = window.WorldPage.table(); return JSON.stringify({ round: t.round, n: window.WorldPage.game().moves.length, towns: t.seats.map((x) => [x.name, x.town.coin, x.town.workers, x.town.buildings.length, Object.entries(x.town.stock).filter(([, n]) => n > 0).sort().join()]) }); });
  const [ma, mb] = [await mark(ada), await mark(bo)];
  const want = JSON.stringify({ round: srv.round, n: s.games.get(made.id).setup.moves.length, towns: srv.seats.map((x) => [x.name, x.town.coin, x.town.workers, x.town.buildings.length, Object.entries(x.town.stock).filter(([, n]) => n > 0).sort().join()]) });
  check('both pages stand where the server stands after the day', ma === want && mb === want, ma === want ? '' : `\n  ada ${ma}\n  bo  ${mb}\n  srv ${want}`);
  const here = await ada.page.evaluate(() => window.WorldPage.me());
  check('the page is seated by its link: Ada is seat 0 after the day as before', here === 0);
  await ada.page.screenshot({ path: join(OUT, 'ada-day2.png') });
  await bo.page.screenshot({ path: join(OUT, 'bo-day2.png') });
  check('neither page threw', !ada.errors.length && !bo.errors.length, [...ada.errors, ...bo.errors].join(' | ').slice(0, 400));
} finally {
  await browser.close(); s.close();
}
console.log(failed ? `\n${failed} check(s) failed` : `\nall server-proof checks pass; photographs in docs/world/proofs/server/`);
process.exit(failed ? 1 : 0);
