#!/usr/bin/env node
/**
 * Every way of carrying, seen in the 3D world: the signpost's sheet with what
 * a train still needs and the way hex by hex, the road and the rails laid from
 * it, the dock's sheet with the fishing boat, and each vehicle setting out -
 * by the page's own buttons. FAILS when a button does not do its move.
 * tools/check-transport.mjs proves the rules; this plays and photographs them.
 *
 *   node tools/transport-proof.mjs [desk|phone]     # into docs/world/proofs/transport/ (git-ignored)
 *
 * Needs Playwright and a Chromium (a machine without them gets a message, not a stack trace).
 */
import { mkdirSync, readFileSync, existsSync } from 'node:fs';
import { createServer } from 'node:http';
import { join, dirname, extname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), OUT = join(ROOT, 'docs/world/proofs/transport');
let chromium;
try { ({ chromium } = createRequire(import.meta.url)('playwright')); } catch (e) {
  try { ({ chromium } = createRequire(join(process.execPath, '../../lib/node_modules/'))('playwright')); } catch (e2) { /* below */ }
}
if (!chromium) { console.log('transport-proof: Playwright is not installed here, so there is nothing to photograph with. tools/check-transport.mjs still checks the trips.'); process.exit(0); }
mkdirSync(OUT, { recursive: true });
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.json': 'application/json', '.jpg': 'image/jpeg', '.png': 'image/png', '.glb': 'model/gltf-binary', '.woff2': 'font/woff2' };
const server = createServer((q, r) => {
  const f = join(ROOT, 'docs', decodeURIComponent(q.url.split('?')[0]).replace(/\.\./g, ''));
  if (!existsSync(f) || !extname(f)) { r.writeHead(404); r.end(); return; }
  r.writeHead(200, { 'content-type': TYPES[extname(f)] || 'application/octet-stream' }); r.end(readFileSync(f));
});
await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
const base = `http://127.0.0.1:${server.address().port}/world/index.html`;
let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const SIZES = { desk: { viewport: { width: 1280, height: 800 } }, phone: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true } };
const only = process.argv.slice(2).filter((a) => SIZES[a]);

const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
/** A page at one place with a rich town in it, the tutorial and the morning's dice put away. */
async function open(size, place) {
  const page = await browser.newPage(SIZES[size]), errors = [];
  page.setDefaultTimeout(15000);
  page.on('pageerror', (e) => errors.push(e.stack || e.message));
  /* while the sheets are pressed the world is drawn twice a second (window.__calm), or a software-drawn page never finds time to answer */
  await page.addInitScript(() => {
    const raf = window.requestAnimationFrame.bind(window);
    window.requestAnimationFrame = (f) => (window.__calm ? setTimeout(() => raf(f), 500) : raf(f));
    localStorage.setItem('game1.world.look', JSON.stringify({ look: 'brass', sound: false })); localStorage.setItem('game1.world.tutorial', JSON.stringify({ on: false, steps: false, tips: false, callouts: false, step: 99, seen: {} })); });
  await page.goto(`${base}?seed=5&place=${place}&beside=0&far=1&heroes=1`);
  /* the page may load itself afresh once (docs/js/fresh.js), so it is asked again after a moment */
  for (let k = 0; k < 2; k++) {
    await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 40000 });
    await page.waitForTimeout(1500);
  }
  await page.evaluate(() => {
    const w = window.World.current; if (w.skipDice) { w.skipDice(); w.skipDice(); }
    const t = window.WorldPage.table(), town = t.seats[0].town, D = window.GameData;
    town.coin = 20000; town.workers = 12; t.holds = [];
    for (const c of D.raw.commodities.commodities) town.stock[c.id] = 200;
    window.__calm = true;
    window.__rest = () => { town.effort = 1000; town.spent = 0; };
    window.__own = (id) => { if (!window.Engine.ownedBuilding(town, id)) town.buildings.push({ id, uid: `proof-${id}`, wear: 0 }); };
    window.__pass = () => { t.holds = []; t.lairs = []; for (const s of t.seats) s.pending = []; window.Table.pass(t, 0); town.drawn = null; town.workers = Math.max(12, town.workers); };
    window.__rest();
  });
  for (let k = 0; k < 4 && await page.locator('.jr-dim').isVisible().catch(() => false); k++) { await page.keyboard.press('Escape'); await page.waitForTimeout(250); }
  return { page, errors, shot: (n) => page.screenshot({ path: join(OUT, `${size}-${n}.png`) }) };
}
const road = (page) => page.evaluate(() => { window.__calm = true; const W = window.WorldPage, t = W.table(), r = window.GameData.raw.places.routes.find((x) => x.between.includes(t.seats[0].place)); window.__rest(); W.show({ kind: 'road', to: r.between.find((x) => x !== t.seats[0].place) }); });
/* a press as the page hears it: a software-drawn world is too busy for Playwright's own wait after a click */
const press = async (page, sel) => { await page.evaluate((q) => document.querySelector(q).click(), sel); await page.waitForTimeout(150); };
const pick = async (page, id) => { await page.evaluate((v) => { const m = document.getElementById('r-mode'); m.value = v; m.onchange(); }, id); await page.waitForTimeout(150); };
const trader = (page) => page.evaluate(() => { const tr = window.WorldPage.table().seats[0].town.trader; return tr && { mode: tr.mode, fishing: tr.fishing || null, legs: tr.legsLeft }; });
/** Stand a few metres off whatever your town has out, looking at it, once its sculpted body is on. */
const beside = async (page) => {
  await page.waitForFunction(() => { const v = window.World.current.vehicles()[0]; return v && (v.look !== 'train' || (v.vehicle && v.vehicle.userData.sculpted)); }, null, { timeout: 30000 }).catch(() => null);
  await page.evaluate(() => {
    const v = window.World.current, b = v.vehicles()[0]; if (!b) return;
    const p = new THREE.Vector3(); b.group.getWorldPosition(p);
    /* a boat is looked at from the shore side, where you may stand; a wagon and a train from the roadside, clear of the signpost */
    const d = Math.hypot(p.x, p.z) || 1, wet = !b.vehicle;
    v.you.x = wet ? p.x - p.x / d * 9 : p.x + 12; v.you.z = wet ? p.z - p.z / d * 9 : p.z + 9; v.you.yaw = Math.atan2(p.x - v.you.x, p.z - (wet ? 0 : 5) - v.you.z); v.you.pitch = -0.1;
  });
  await page.waitForTimeout(1200);
};
/** Send the trader by the sheet's own button with some of a good aboard; photograph the road; bring it home by the table. */
async function send(p, id, tag) {
  await road(p.page); await pick(p.page, id);
  await press(p.page, '[data-lplus="bread"]');
  await press(p.page, '[data-send]'); await p.page.waitForTimeout(400);
  const tr = await trader(p.page);
  check(`${tag}: the ${id} sets out from the sheet's button`, tr && tr.mode === id, JSON.stringify(tr));
  await p.page.evaluate(() => { window.__calm = false; window.WorldPage.hide(); window.World.current.refresh(); });
  await p.page.waitForTimeout(1500);
  await beside(p.page);
  check(`${tag}: and the ${id} stands in the world`, (await p.page.evaluate(() => window.World.current.vehicles().length)) > 0);
  await p.shot(`${id}-out`);
  await p.page.evaluate(() => { const t = window.WorldPage.table(); t.seats[0].town.workers += 1; t.seats[0].town.trader = null; });
}

async function run(size) {
  const p = await open(size, 'vale'), { page } = p;
  const panel = page.locator('.panel .pbody').first();
  await road(page); await pick(page, 'train');
  check(`${size}: a train a town cannot send says what it still needs`, /What it still needs/.test(await panel.textContent()), (await page.locator('.ts-needs').innerText()).replace(/\n/g, ' / '));
  check(`${size}: and has no button to send it`, (await page.locator('[data-send]').count()) === 0);
  await p.shot('train-missing');
  const wide = await page.evaluate(() => { const b = document.querySelector('.panel .pbody'); return b.scrollWidth - b.clientWidth; });
  check(`${size}: nothing on the sheet runs off its side`, wide <= 1, `${wide}px`);
  /* road, then rails, hex by hex from the sheet */
  await page.evaluate(() => { const t = window.WorldPage.table(); for (const id of ['steelworks']) window.__own(id); t.seats[0].town.tools.push(...window.GameData.raw.tools.tools.map((x, k) => ({ id: x.id, uid: `proof-tool-${k}`, wear: 0, max: 500 }))); });
  /* the first hexes by the button, the rest by the same move without redrawing the sheet each time */
  for (const what of ['road', 'rail']) {
    const presses = what === 'road' ? 1 : 3;
    for (let k = 0; k < presses; k++) {
      await road(page);
      const b = page.locator(`[data-layhex][data-what="${what}"]`);
      if (!(await b.count()) || await b.isDisabled()) { check(`${size}: ${what} can be laid`, false, await panel.innerText()); break; }
      await press(page, `[data-layhex][data-what="${what}"]`);
    }
    const laid = await page.evaluate((w) => { const t = window.WorldPage.table(), T = window.Table, r = window.GameData.raw.places.routes.find((x) => x.between.includes(t.seats[0].place)); return T[w === 'road' ? 'roadsOf' : 'railsOf'](t, r.id).filter((x) => x === 0).length; }, what);
    check(`${size}: the ${what} is laid by the sheet's button`, laid === presses, `${laid} hexes`);
    await road(page);
    if (what === 'rail') { await page.evaluate(() => document.querySelector('.ts-way').scrollIntoView({ block: 'center' })); await p.shot('rail-half-laid'); }
    await page.evaluate((w) => {
      const t = window.WorldPage.table(), T = window.Table, r = window.GameData.raw.places.routes.find((x) => x.between.includes(t.seats[0].place));
      T[w === 'road' ? 'roadsOf' : 'railsOf'](t, r.id).forEach((o, h) => { if (o === null) { window.__rest(); T.act(t, 0, { kind: 'lay', route: r.id, hex: h + 1, ...(w === 'rail' ? { what: 'rail' } : {}) }); } });
    }, what);
    await road(page);
    check(`${size}: and the sheet says when the ${what} is whole`, new RegExp(`${what === 'road' ? 'Road' : 'Rail'}: all \\d+ hexes laid`).test(await panel.textContent()));
  }
  await page.evaluate(() => { window.__own('rail-depot'); window.__own('dock'); });
  await pick(page, 'train');
  await p.shot('train-one-short');
  check(`${size}: with the rails down, only the far depot is short`, (await page.locator('.ts-needs li').count()) <= 1, await page.locator('.ts-needs').innerText().catch(() => 'nothing'));
  /* the neighbour's own ends of the line and the water */
  await page.evaluate(() => { for (const s of window.WorldPage.table().seats.slice(1)) for (const id of ['rail-depot', 'dock']) s.town.buildings.push({ id, uid: `proof-far-${id}`, wear: 0 }); });
  for (const id of ['caravan', 'train', 'barge']) {
    await road(page); await pick(page, id);
    if (await page.locator('[data-send]').count()) await send(p, id, size);
    else check(`${size}: the ${id} is ready`, false, await page.locator('.ts-needs').innerText().catch(() => ''));
  }
  /* the dock: the boat */
  await page.evaluate(() => { window.__rest(); window.WorldPage.show({ kind: 'building', id: 'dock' }); });
  await page.waitForTimeout(300);
  await page.evaluate(() => { const b = document.querySelector('[data-fish]'); if (b) b.scrollIntoView({ block: 'center' }); });
  await p.shot('dock');
  if (await page.locator('[data-fish="3"]').count()) {
    await press(page, '[data-fish="3"]'); await page.waitForTimeout(300);
    const tr = await trader(page);
    check(`${size}: the fishing boat puts out from the dock's sheet`, tr && tr.fishing, JSON.stringify(tr));
    await page.evaluate(() => { window.__calm = false; window.WorldPage.hide(); window.World.current.refresh(); }); await page.waitForTimeout(1500); await beside(page); await p.shot('fishing-out');
  } else check(`${size}: the dock offers the fishing boat`, false, (await panel.innerText()).slice(0, 300));
  check(`${size}: the page threw nothing`, !p.errors.length, p.errors.join(' | ').slice(0, 500));
  await page.close();
}
try { await Promise.all((only.length ? only : Object.keys(SIZES)).map(run)); } finally { await browser.close(); server.close(); }
console.log(failed ? `\n${failed} check(s) failed` : '\nall transport-proof checks pass; photographs in docs/world/proofs/transport/');
process.exit(failed ? 1 : 0);
