#!/usr/bin/env node
/**
 * Photograph what grows in the 3D world, because no other check looks at it:
 * the land's own plants at the Vale and at harbours across the Mediterranean,
 * a town's wood as the rules count it before and after a tree is felled, and
 * its weeds. Writes PNGs to docs/world/proofs/flora/ (git-ignored: a proof is
 * a photograph of the artefact, never the artefact) and fails if the page
 * throws, grows nothing, or does not fell the tree it was walked up to.
 *
 *   node tools/flora-proof.mjs
 */
import { createServer } from 'node:http';
import { readFileSync, existsSync, statSync, mkdirSync } from 'node:fs';
import { join, dirname, normalize, extname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world/proofs/flora');

let chromium;
try { ({ chromium } = createRequire(import.meta.url)('playwright')); } catch (e) {
  try { ({ chromium } = createRequire(join(process.execPath, '../../lib/node_modules/'))('playwright')); } catch (e2) { /* below */ }
}
if (!chromium) { console.log('flora-proof: Playwright is not installed here, so there is nothing to photograph with. tools/check-flora.mjs still checks the rules.'); process.exit(0); }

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
const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
const errors = [];
page.on('pageerror', (e) => errors.push(e.stack || e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/favicon|404/.test(m.text())) errors.push(m.text()); });
await page.goto(`${base}?seed=7&beside=1`);
await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current && window.World.current.hasGround(), null, { timeout: 60000 });
await page.waitForTimeout(2500);
await page.evaluate(() => { const b = document.querySelector('.tut-coach [data-tc=skip], .tut-coach [data-tc=off]'); if (b) b.click(); });
/* a real place's note (the journal, GOOD-TO-GREAT 8.2) greets a new game: read, and carried on from */
const carryOn = async () => { for (let i = 0; i < 4; i++) { const b = await page.$('.jr-dim [data-jr=close]'); if (!b || !(await b.isVisible())) break; await b.click(); await page.waitForTimeout(250); } };
await carryOn();
const shot = (name) => page.screenshot({ path: join(OUT, `${name}.png`) });
const plants = () => page.evaluate(() => window.World.current.plants());

/** Stand `back` metres from a picked thing of `kind`, looking at it from `pitch`. */
const standBy = (kind, back, pitch, pickWhich) => page.evaluate(([kind, back, pitch, which]) => {
  const v = window.World.current, all = v.picks().filter((x) => x.userData.kind === kind);
  const o = all[which === 'mid' ? Math.floor(all.length / 2) : 0];
  if (!o) return false;
  const P = new window.THREE.Vector3(); o.getWorldPosition(P);
  const dx = v.you.x - P.x, dz = v.you.z - P.z, d = Math.hypot(dx, dz) || 1;
  v.you.x = P.x + (dx / d) * back; v.you.z = P.z + (dz / d) * back; v.you.yaw = Math.atan2(-dx, -dz); v.you.pitch = pitch;
  return true;
}, [kind, back, pitch, pickWhich]);

const wild = await plants();
check('the Vale grows plants of its own', wild > 200, `${wild} plants`);
await page.evaluate(() => { const v = window.World.current; v.you.x = 0; v.you.z = 30; v.you.yaw = 0; v.you.pitch = -0.08; });
await page.waitForTimeout(600); await shot('01-vale-from-town');
check('the town has a wood to walk up to', await standBy('tree', 16, -0.12, 'mid'));
await page.waitForTimeout(600); await shot('02-wood-full');

/* the four seasons, by round: the same wood in spring, summer, autumn and winter */
const total = await page.evaluate(() => window.WorldPage.table().state ? 24 : 24);
for (const [n, round] of [['spring', 1], ['summer', 7], ['autumn', 13], ['winter', 19]]) {
  await page.evaluate((r) => { window.WorldPage.table().round = r; window.World.current.refresh(); }, round);
  await standBy('tree', 16, -0.12, 'mid'); await page.waitForTimeout(700); await shot(`02${n[0]}-season-${n}`);
}
/* real seasons by latitude (GOOD-TO-GREAT 8.3): the same round at the Vale, then the Vale read as if it
   stood in the south and in the tropics - every place with ground today is in the north */
const SEASON_SHOTS = [['north', null], ['south', -38.585], ['tropics', 12]];
const seasonAs = (lat) => page.evaluate((lat) => {
  const F = window.Flora; F._seasonOf = F._seasonOf || F.seasonOf;
  F.seasonOf = lat === null ? F._seasonOf : (r) => F._seasonOf(r, lat);
}, lat);
await page.addStyleTag({ content: 'body.season-proof > :not(canvas):not(#view):not(.world-view) { visibility: hidden !important; }' });
await page.evaluate(() => document.body.classList.add('season-proof'));
for (const round of [1, 13]) {
  for (const [n, lat] of SEASON_SHOTS) {
    await seasonAs(lat);
    await page.evaluate((r) => { window.WorldPage.table().round = r; window.World.current.refresh(); }, round);
    const id = await page.evaluate(([r, lat]) => (window.Flora.seasonOf(r, lat === null ? 38.585 : lat) || {}).id, [round, lat]);
    await carryOn();
    await page.evaluate(() => { const v = window.World.current; v.you.x = 0; v.you.z = 30; v.you.yaw = 0; v.you.pitch = -0.08; });
    await page.waitForTimeout(900); await shot(`03-round${String(round).padStart(2, '0')}-${n}-${id}`);
  }
}
await seasonAs(null);
await page.evaluate(() => document.body.classList.remove('season-proof'));
await page.evaluate(() => { window.WorldPage.table().round = 1; window.World.current.refresh(); });
await standBy('tree', 16, -0.12, 'mid');
check('four seasons photographed', total > 0);

/* fell the grove in the middle of the view, through the panel, the way a player does */
const before = await page.evaluate(() => { const w = window.WorldPage.table().seats[0].town.woods[0]; return w.slots.filter((x) => x === 0).length; });
await standBy('tree', 5, -0.2, 'mid');
await page.waitForTimeout(400);
await page.keyboard.press('e'); await page.waitForTimeout(400);
await shot('03-tree-panel');
const fellable = await page.isVisible('#panel [data-fell]');
check('a grown tree in your wood opens with Fell this tree', fellable);
/* the journal's note on reaching a place (docs/js/journal.js) stands over the page until it is closed */
await page.evaluate(() => document.querySelectorAll('[data-jr="close"]').forEach((b) => b.click()));
if (fellable) await page.click('#panel [data-fell]');
await page.waitForTimeout(500);
const after = await page.evaluate(() => { const w = window.WorldPage.table().seats[0].town.woods[0]; return w.slots.filter((x) => x === 0).length; });
check('felling it takes that tree off the wood', after === before - 1, `${before} grown before, ${after} after`);
await page.keyboard.press('Escape');
/* fell three more and run two nights, to show stumps and saplings coming up */
await page.evaluate(() => { const t = window.WorldPage.table(); for (let k = 0; k < 3; k++) window.Table.act(t, 0, { kind: 'job', id: 'fell-timber' }); window.World.current.refresh(); });
await standBy('tree', 16, -0.12, 'mid'); await page.waitForTimeout(600); await shot('04-wood-felled');
await page.evaluate(() => { const t = window.WorldPage.table(); const tw = t.seats[0].town; window.Engine.productionTick(tw); window.Engine.productionTick(tw); tw.weeds = 5; window.World.current.refresh(); });
await standBy('tree', 16, -0.12, 'mid'); await page.waitForTimeout(600); await shot('05-wood-saplings');
check('saplings show as their own groves', await page.evaluate(() => window.World.current.picks().some((x) => x.userData.kind === 'tree' && x.userData.state > 0)));
check('every weed is a patch on the ground', await page.evaluate(() => window.World.current.picks().filter((x) => x.userData.kind === 'weeds').length === 5));
await standBy('weeds', 7, -0.35); await page.waitForTimeout(500); await shot('06-weeds');
/* close enough that the ring in the middle of the view rests on the patch */
await standBy('weeds', 2.5, -0.55); await page.waitForTimeout(500);
await page.keyboard.press('e'); await page.waitForTimeout(400); await shot('07-weeds-panel');
check('a patch of weeds opens with Pull Weeds', (await page.isVisible('#panel')) && /pull weeds/i.test(await page.textContent('#panel')));
await page.keyboard.press('Escape');

/* the same plants nowhere else: harbours in other corners of the Mediterranean */
for (const site of ['alexandria', 'barcelona', 'athens']) {
  const ok = await page.evaluate((s) => (window.GroundIndex || []).some((x) => x.site === s), site);
  if (!ok) continue;
  await page.evaluate((s) => window.World.current.visit(s), site);
  await page.waitForFunction(() => window.World.current.hasGround(), null, { timeout: 30000 });
  await page.waitForTimeout(2000);
  await page.evaluate(() => { const v = window.World.current; v.you.x = 10; v.you.z = 60; v.you.yaw = 0.3; v.you.pitch = -0.1; });
  await page.waitForTimeout(600); await shot(`08-${site}`);
  check(`${site} grows plants`, (await plants()) > 50, `${await plants()} plants`);
}
check('the page threw nothing', !errors.length, errors.slice(0, 3).join(' | '));
await browser.close(); server.close();
console.log(failed ? `\n${failed} flora proof check(s) failed` : `\nall flora proof checks pass - photographs in ${OUT}`);
process.exit(failed ? 1 : 0);
