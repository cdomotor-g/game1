#!/usr/bin/env node
/**
 * The Odyssey on the 3D page, looked at in a browser (docs/js/storyscreen.js;
 * ADVENTURE.md step 10, GOOD-TO-GREAT 3.5). Nothing else draws it, so this
 * does, playing every move through the screen's own buttons - each a story move
 * sent through the page's act() - and the page's own end of the day:
 *
 *   1. a new game of the Odyssey: the screen opens by itself on chapter 1's
 *      card back, the campaign's own board (the Wine-Dark Sea, Law 15.2.2.1)
 *      with the party at Troy; Turn: the card read aloud and played, the fleet
 *      set; two nights rowed, and the party has moved on the board;
 *   2. the slaughter in the hall (chapter 20): a battle fought in turn, Odysseus
 *      fights, the dice and the sum; his button then greyed with the rule's
 *      reason, and the next in turn's offered; at a phone's width;
 *   3. the Lotus-Eaters (chapter 4): a roll asked of each companion ashore;
 *   4. Scylla or Charybdis (chapter 11): the choice, the poem's side marked;
 *   5. the Phaeacian court (chapter 16): each player names a card of Act I, said aloud;
 *   6. the peace (chapter 22), played to the end: the story brought home.
 *
 * A chapter is begun with `from`, a playtest scenario (Campaigns.setUp; no rule
 * prints it), so the photographs are of the screen and not of how long the
 * Odyssey takes to sail (R-177). Writes docs/world/proofs/story/ (git-ignored,
 * like every proof). Needs the pre-installed Chromium.
 *
 *   node tools/story-proof.mjs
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
if (!chromium) { console.log('story-proof: no Playwright here, so nothing was photographed.'); process.exit(0); }

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world', 'proofs', 'story');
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
const errors = [], boards = [], missing = [];
page.on('pageerror', (e) => errors.push(e.stack || e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });
page.on('response', (r) => { if (/\/map\//.test(r.url())) boards.push(r.url().split('/map/').pop()); if (r.status() >= 400 && /book\/art|map\/|icons\/|cards\//.test(r.url())) missing.push(`${r.status()} ${r.url().split('/').slice(-2).join('/')}`); });
await page.addInitScript(() => { try { localStorage.setItem('game1.world.tutorial', JSON.stringify({ on: false, steps: false, tips: false, callouts: false, step: 99, seen: {} })); localStorage.setItem('game1.world.detail', 'low'); localStorage.setItem('game1.world.dice', 'off'); } catch (e) { /* none */ } });

const main = async () => {
  /** Open a new game of the Odyssey, from chapter `from` (a playtest scenario) or the first. */
  const begin = async (from) => {
    await page.goto(`${base}?seed=19&campaign=homers-odyssey${from ? `&from=${from}` : ''}`);
    await page.waitForFunction(() => window.WorldPage && WorldPage.table() && window.World && window.World.current, null, { timeout: 40000 });
    await page.evaluate(() => { if (WorldPage.tutorial && WorldPage.tutorial.setOn) WorldPage.tutorial.setOn(false); document.querySelectorAll('[data-jr="close"]').forEach((b) => b.click()); });
    await page.waitForTimeout(600);
  };
  const shot = async (name) => { await page.evaluate(() => document.querySelectorAll('[data-jr="close"]').forEach((b) => b.click())); await page.waitForTimeout(900); return page.screenshot({ path: join(OUT, `${name}.png`) }); };
  const screen = () => page.evaluate(() => {
    const s = document.getElementById('storyscreen'), img = s.querySelector('.st-board img'), ring = s.querySelector('.st-board svg circle:last-child');
    return { open: s.style.display === 'block', text: s.innerText, board: img ? img.getAttribute('src') : '', boardLoaded: !!(img && img.complete && img.naturalWidth > 0), ring: ring ? `${ring.getAttribute('cx')},${ring.getAttribute('cy')}` : '',
      buttons: [...s.querySelectorAll('[data-st]')].map((b) => ({ k: b.dataset.st, label: b.textContent, can: !b.disabled, why: b.title })) };
  });
  const view = () => page.evaluate(() => Campaigns.view(WorldPage.table(), WorldPage.me()));
  const press = async (re) => {
    const s = await screen(), b = s.buttons.find((x) => x.can && re.test(x.label));
    if (!b) return null;
    await page.click(`#storyscreen [data-st="${b.k}"]`);
    await page.waitForTimeout(300);
    return b.label;
  };
  const night = async () => {
    await page.evaluate(() => { WorldPage.story().close(); WorldPage.endDay(false); });
    await page.waitForFunction(() => document.getElementById('night').style.display === 'flex', null, { timeout: 20000 }).catch(() => {});
    await page.waitForTimeout(400);
    const btn = await page.$('#n-day');
    if (btn) await btn.click();
    await page.waitForFunction(() => document.getElementById('night').style.display !== 'flex', null, { timeout: 20000 }).catch(() => {});
    await page.waitForTimeout(300);
    await page.evaluate(() => WorldPage.story().open());
  };
  /** Nights until the story asks a move of kind `kind` (or n nights). */
  const until = async (kind, n = 12) => { for (let k = 0; k < n; k++) { const v = await view(); if (v.moves.some((m) => m.can && m.do === kind) || v.won || v.lost) return true; await night(); } return false; };
  const korvane = (s) => !/korvane/i.test(s.text) && !/korvane/i.test(s.board);

  { // 1. a new game of the Odyssey
    await begin(0);
    let s = await screen();
    check('a new game of the Odyssey: the story screen opens by itself', s.open);
    check('...on chapter 1, the card the story has reached, with Turn offered (Law 15.2.3.1)', /Twelve Ships from Troy/i.test(s.text) && s.buttons.some((b) => b.can && /Turn chapter 1/.test(b.label)));
    check('...the campaign\'s own board, the Wine-Dark Sea, never the main map or Korvane Reach (Law 15.2.2.1)', /earth-wine-dark-sea\/ground\.jpg$/.test(s.board) && korvane(s), s.board);
    await page.waitForFunction(() => { const i = document.querySelector('#storyscreen .st-board img'); return i && i.complete && i.naturalWidth > 0; }, null, { timeout: 20000 }).catch(() => {});
    s = await screen();
    check('...and the board\'s picture loads, the party ringed on it', s.boardLoaded && !!s.ring, s.ring);
    await shot('1a-odyssey-begins');
    check('Turn is a story move: the card is read aloud and played (Law 15.2.3.2)', !!(await press(/Turn chapter 1/)));
    s = await screen();
    const v = await view();
    check('...the card open with the story read aloud and what it plays', /Read aloud/.test(s.text) && /Play\./.test(s.text) && v.open.some((o) => o.chapter === 1));
    check('...the fleet board set: H 12 ships, P 6 rowers', /12 ships/.test(s.text) && /6 rowers/.test(s.text));
    check('...the companions dealt, the one voice moving every one nobody holds', v.figures.length > 1 && v.figures.every((f) => f.mine));
    check('...and the card says the party sails at nightfall in the legs it prints, where it is bound dashed on the board (Law 15.2.3.1)', /At nightfall/i.test(s.text) && /sails for Ismarus/i.test(s.text) && /dashed line/.test(s.text));
    await shot('1b-chapter-1-turned');
    const ring = s.ring;
    await night(); await night();
    s = await screen();
    check('two nights rowed: the party has moved on the board', !!s.ring && s.ring !== ring, `${ring} to ${s.ring}`);
    await shot('1c-two-legs-rowed');
  }

  { // 2. the slaughter in the hall: a battle fought in turn
    await begin(20);
    await press(/Turn chapter 20/);
    const ok = await until('fight');
    let s = await screen();
    check('the slaughter (chapter 20): a battle fought in turn, Odysseus first, the others greyed with why', ok && /A battle with the suitors/i.test(s.text) && s.buttons.some((b) => b.can && /^Odysseus fights/.test(b.label)) && s.buttons.some((b) => !b.can && /it is Odysseus's/.test(b.why)));
    await press(/^Odysseus fights/);
    s = await screen();
    const dice = await page.evaluate(() => document.querySelectorAll('#storyscreen .st-roll .st-die').length);
    check('...Odysseus fights: one exchange, the blue and red dice and the sum (Law 12.2.1)', dice >= 4 && /The last exchange/.test(s.text) && /= \d+/.test(s.text), `${dice} dice`);
    const greyed = s.buttons.find((b) => /^Odysseus fights/.test(b.label));
    check('...and his button is greyed, with the rule\'s reason in words', !!greyed && !greyed.can && /had this round's exchange/.test(greyed.why), greyed ? greyed.why : 'no button');
    check('...the next in turn offered: Telemachus', s.buttons.some((b) => b.can && /^Telemachus/.test(b.label)));
    await shot('2a-hall-battle');
    await page.setViewportSize({ width: 390, height: 844 });
    await page.waitForTimeout(400);
    const wide = await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1 && document.getElementById('storyscreen').scrollWidth <= document.getElementById('storyscreen').clientWidth + 1);
    check('at a phone\'s width the story screen does not scroll sideways', wide);
    await shot('2b-phone');
    await page.setViewportSize({ width: 1360, height: 860 });
  }

  { // 3. the Lotus-Eaters: a roll
    await begin(4);
    await press(/Turn chapter 4/);
    const ok = await until('roll');
    let s = await screen();
    check('the Lotus-Eaters (chapter 4): a roll asked of each companion ashore', ok && /A roll/i.test(s.text) && /lotus/i.test(s.text) && s.buttons.some((b) => b.can && /^Roll for/.test(b.label)));
    const label = await press(/^Roll for/);
    s = await screen();
    check('...a roll is a story move, and the one rolled is no longer asked', !!label && !s.buttons.some((b) => b.label === label && b.can), label);
    await shot('3-lotus-roll');
  }

  { // 4. Scylla or Charybdis: a choice
    await begin(11);
    await press(/Turn chapter 11/);
    const ok = await until('choose');
    const s = await screen();
    check('Scylla or Charybdis (chapter 11): the choice put to Odysseus, the poem\'s side marked', ok && /A choice/i.test(s.text) && s.buttons.some((b) => b.can && /Choose scylla, as the poem did/.test(b.label)) && s.buttons.some((b) => b.can && /Choose charybdis/.test(b.label)));
    await shot('4a-scylla-or-charybdis');
    await press(/Choose scylla/);
    const v = await view();
    check('...choosing is a story move: Scylla takes her men, the fleet\'s P falls', !v.open.some((o) => o.wait === 'choose') && v.fleet.rowers < 6, `P ${v.fleet.rowers}`);
    await shot('4b-chose-scylla');
  }

  { // 5. the Phaeacians: said aloud
    await begin(16);
    await press(/Turn chapter 16/);
    const ok = await until('say');
    const s = await screen();
    check('the Phaeacian court (chapter 16): each player names a card of Act I, said aloud', ok && /Said aloud/i.test(s.text) && s.buttons.some((b) => b.can && /^Name /.test(b.label)));
    await shot('5a-phaeacians-say');
    await press(/^Name /);
    const v = await view();
    check('...and saying it is a story move: the card plays on', !v.open.some((o) => o.chapter === 16 && o.wait === 'say'));
  }

  { // 6. the peace, played to the end
    await begin(22);
    await press(/Turn chapter 22/);
    let v = await view();
    for (let k = 0; k < 30 && !v.won && !v.lost; k++) {
      while (await press(/fights|^Roll for|rolls for|says|^Name |^Choose |^Turn chapter/)) { /* every move the story asks today */ }
      v = await view();
      if (!v.won && !v.lost) await night();
      v = await view();
    }
    const s = await screen();
    check('the peace (chapter 22), played to its end through the screen: the story brought home (Law 15.2.4.1)', !!v.won && s.open && /brought home/i.test(s.text), v.won ? `won in round ${v.won}` : v.lost ? `lost in round ${v.lost}` : 'still playing');
    check('...the last card marked done in the chapter strip', v.told.includes(22));
    await shot('6-story-brought-home');
  }

  check('the campaign\'s board was the only map the screen loaded', boards.length > 0 && boards.every((b) => /^layers\/earth-wine-dark-sea\//.test(b)), [...new Set(boards)].join(', '));
  check('every picture the screen asked for was there (plates, the board, the mark, the card back)', missing.length === 0, missing.slice(0, 4).join(', '));
  check('the page raised no error', errors.length === 0, errors.slice(0, 3).join(' | '));
};

try { await main(); } catch (e) { check('the proof ran to its end', false, e.message); }
await browser.close();
server.close();
console.log(failed ? `\n${failed} check(s) failed.` : `\nAll story proofs pass; photographs in ${OUT}`);
process.exit(failed ? 1 : 0);
