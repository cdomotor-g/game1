#!/usr/bin/env node
/**
 * The quest deck on the 3D page, played in a headless browser and photographed
 * (Law 15.1, docs/js/quests.js, docs/js/questsheet.js). tools/check-quests.mjs
 * proves the rules; this looks at them: the Quests button and its badge, the
 * notice on the town hall at dawn, the sheet, a card accepted, and the Odyssey
 * accepted as a story quest - the story screen opening on its own table while
 * the town plays on.
 *
 * It FAILS if the page throws, if no notice is offered on the first morning, if
 * a button the sheet offers is refused by the table, or if the story screen
 * does not open on the story quest.
 *
 *   node tools/quest-proof.mjs            # proofs into docs/world/proofs/quests/ (git-ignored)
 *   node tools/quest-proof.mjs --phone    # the same at a phone's size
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
const OUT = join(DOCS, 'world/proofs/quests');
const phone = process.argv.includes('--phone');

let chromium;
try { ({ chromium } = createRequire(import.meta.url)('playwright')); } catch (e) {
  try { ({ chromium } = createRequire(join(process.execPath, '../../lib/node_modules/'))('playwright')); } catch (e2) { /* below */ }
}
if (!chromium) { console.log('quest-proof: Playwright is not installed here, so there is nothing to photograph with. tools/check-quests.mjs still checks the rules.'); process.exit(0); }

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.glb': 'model/gltf-binary', '.mp3': 'audio/mpeg', '.webm': 'audio/webm' };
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

async function open(query) {
  const page = await browser.newPage(size);
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.stack || e.message));
  page.on('console', (m) => { if (m.type() === 'error' && !/favicon|Failed to load resource/.test(m.text())) errors.push(m.text()); });
  await page.goto(`${base}?${query}`);
  await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 30000 });
  await page.waitForTimeout(1500);
  /* the journal's first arrival note stands over the page; close it as a player would */
  for (let k = 0; k < 3 && await page.locator('.jr-dim [data-jr="close"]').count(); k++) { await page.locator('.jr-dim [data-jr="close"]').first().click(); await page.waitForTimeout(200); }
  return { page, errors };
}

/* ---- a free-play game: the first morning's notice, the sheet, an errand accepted */
{
  const { page, errors } = await open('seed=5&place=vale&beside=1&far=1&heroes=1');
  const v = await page.evaluate(() => window.Quests.view(window.WorldPage.table(), window.WorldPage.me()));
  check('a free-play game deals the quest deck', !!v);
  check('the first morning puts a notice on your town hall', v && v.offers.length === 1 && v.offers[0].how === 'notice', v && v.offers.map((o) => o.name).join(', '));
  check('the bar has a Quests button with a badge', await page.locator('#b-quests .badge').count() === 1);
  await page.click('#b-quests');
  await page.waitForTimeout(400);
  check('the sheet opens', await page.locator('.qs-sheet').count() === 1);
  await shot(page, '1-offered');
  const accept = page.locator('.qs-card.offer button[data-qs="accept"]').first();
  if (await accept.isEnabled()) {
    await accept.click(); await page.waitForTimeout(400);
    const held = await page.evaluate(() => window.Quests.view(window.WorldPage.table(), window.WorldPage.me()).held.length);
    check('Accept takes the card, through the table', held === 1);
    await shot(page, '2-held');
  } else check('the offered card can be accepted at level 0', false, await accept.getAttribute('title'));
  check('no errors on the page', !errors.length, errors.slice(0, 3).join(' | '));
  await page.close();
}

/* ---- free play with the Odyssey as the first quest: the story beside the town */
{
  const { page, errors } = await open('seed=5&place=vale&beside=1&heroes=1&quest=the-long-way-home');
  const v = await page.evaluate(() => window.Quests.view(window.WorldPage.table(), window.WorldPage.me()));
  check('the Odyssey is the first notice when the game asks for it', v && v.offers[0] && v.offers[0].id === 'the-long-way-home');
  await page.click('#b-quests'); await page.waitForTimeout(300);
  await page.click('.qs-card.offer button[data-qs="accept"]'); await page.waitForTimeout(800);
  const st = await page.evaluate(() => ({ story: !!window.Quests.storyTable(window.WorldPage.table()), open: window.WorldPage.story().isOpen(), free: !window.WorldPage.table().campaign }));
  check('accepting it sets the story out beside the town, not instead of it', st.story && st.free);
  check('the story screen opens on it', st.open);
  await shot(page, '3-story');
  /* turn chapter 1 from the screen, the way a player does */
  const turn = page.locator('[data-move="turn"], button:has-text("Turn")').first();
  if (await turn.count()) { await turn.click(); await page.waitForTimeout(600); }
  const told = await page.evaluate(() => { const v = window.Quests.storyTable(window.WorldPage.table()); return { open: v.campaign.open.map((o) => o.chapter), told: v.campaign.told.length }; });
  check('chapter 1 is turned from the story screen', told.open.includes(1) || told.told > 0, JSON.stringify(told));
  await shot(page, '4-chapter-1');
  check('the story button is on the bar', await page.locator('#b-story').count() === 1);
  check('no errors on the page', !errors.length, errors.slice(0, 3).join(' | '));
  await page.close();
}

await browser.close();
server.close();
console.log(failed ? `\n${failed} check(s) failed` : `\nall quest proofs pass - photographs in ${OUT}`);
process.exit(failed ? 1 : 0);
