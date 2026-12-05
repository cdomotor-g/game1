#!/usr/bin/env node
/**
 * A battle on the 3D page, looked at in a browser (docs/js/battlescene.js;
 * ADVENTURE.md step 8, GOOD-TO-GREAT 3.4), and passage on the Atlas sheet
 * (docs/js/atlassheet.js, Law 14.5.2A). Nothing else draws them, so this does,
 * playing every move through the page's own act() and its own end of the day:
 *
 *   1. a Stone Boar met on the road: the scene opens by itself on its plate,
 *      both boards, the meeting's dice and the sum; enslave greyed (its card
 *      does not allow it), fight greyed until tomorrow;
 *   2. the next day, Fight: one exchange, the dice tumbled and summed;
 *   3. the gift laid down and Befriend: the offer, and fought on to an ending;
 *   4. a Gravel Wyrm, slower than the hero: Flee, and the scene says how it ended;
 *   5. a Barrow Troll: Fight to enslave;
 *   6. a Cinder Wolf, faster than the hero, at a phone's width: flee greyed;
 *   7. the Atlas sheet at a dock: passage to Lisbon, its fare, and the hero
 *      a passenger at sea.
 *
 * A monster is met by hand where the hero stands (Heroes.meet, after the
 * footrace), and a dock stood at home by hand (R-133): the photographs are of
 * the screen, not of the luck of a discovery roll. Writes docs/world/proofs/battle/
 * (git-ignored, like every proof). Needs the pre-installed Chromium.
 *
 *   node tools/battle-proof.mjs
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
if (!chromium) { console.log('battle-proof: no Playwright here, so nothing was photographed.'); process.exit(0); }

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world', 'proofs', 'battle');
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
const errors = [], plates = [];
page.on('pageerror', (e) => errors.push(e.stack || e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });
page.on('response', (r) => { if (/book\/art\/monster-/.test(r.url())) plates.push(`${r.status()} ${r.url().split('/').pop()}`); });
await page.addInitScript(() => { try { localStorage.setItem('game1.world.tutorial', JSON.stringify({ on: false, steps: false, tips: false, callouts: false, step: 99, seen: {} })); localStorage.setItem('game1.world.detail', 'low'); localStorage.setItem('game1.world.dice', 'off'); } catch (e) { /* none */ } });
await page.goto(`${base}?seed=6&hero=corin-vale&far=1&beside=1`);
await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 30000 });
await page.evaluate(() => { if (WorldPage.tutorial && WorldPage.tutorial.setOn) WorldPage.tutorial.setOn(false); });

const main = await page.evaluate(() => GameData.raw.manifest.maps.main);
const shot = async (name) => { await page.evaluate(() => document.querySelectorAll('[data-jr="close"]').forEach((b) => b.click())); await page.waitForTimeout(900); return page.screenshot({ path: join(OUT, `${name}.png`) }); };
const scene = () => page.evaluate(() => {
  const s = document.getElementById('battlescene'), btn = (k) => { const b = s.querySelector(`[data-bs="${k}"]`); return b ? !b.disabled : null; };
  const plate = s.querySelector('.bs-plate');
  return { open: s.style.display === 'block', text: s.innerText, plate: plate ? plate.style.backgroundImage : '', blue: s.querySelectorAll('.bs-roll .bs-sum:first-child .bs-die').length, red: s.querySelectorAll('.bs-roll .bs-sum:last-child .bs-die').length,
    fight: btn('fight'), enslave: btn('enslave'), flee: btn('flee'), befriend: btn('befriend') };
});
const battle = () => page.evaluate(() => { const h = WorldPage.table().seats[WorldPage.me()].hero; return { battle: h.battle, fought: h.fought, health: h.health, pack: h.pack }; });
const night = async () => {
  await page.evaluate(() => { WorldPage.battle().close(); WorldPage.endDay(false); });
  await page.waitForFunction(() => document.getElementById('night').style.display === 'flex', null, { timeout: 20000 }).catch(() => {});
  await page.waitForTimeout(500);
  const btn = await page.$('#n-day');
  if (btn) await btn.click();
  await page.waitForFunction(() => document.getElementById('night').style.display !== 'flex', null, { timeout: 20000 }).catch(() => {});
  await page.waitForTimeout(400);
};
/* seat me's hero on the first hex of a road out of town and the monster met there (Heroes.meet, after the footrace); `arm` sets the hero's health and
   strength by hand where a scene needs the fight to last a round or two, and the proof says so: it photographs the screen, not the dice */
const meet = (id, arm = {}) => page.evaluate(([id, arm]) => {
  const t = WorldPage.table(), i = WorldPage.me(), s = t.seats[i], h = s.hero;
  const route = GameData.raw.places.routes.find((r) => r.between.includes(s.place));
  const order = route.ground.map((_, k) => k); if (route.between[0] !== s.place) order.reverse();
  h.road = { route: route.id, from: s.place, to: route.between.find((p) => p !== s.place), order, next: 1, hex: order[0] };
  h.at = null; h.walked = t.round; h.box.health = Math.max(h.box.health, arm.health || 0); h.health = h.box.health; h.answer = 'fight'; h.fallen = false; h.fought = null;
  if (arm.strength !== undefined) { h.strength = arm.strength; h.kit = []; }
  const m = GameData.raw.monsters.monsters.find((x) => x.id === id);
  Heroes.meet(t, i, { card: m, name: m.name, strength: m.strength, armour: m.armour || 0, pace: m.pace, health: m.health, wounds: 0, lair: null }, (seat, kind, text) => t.gaps.push({ round: t.round, seat, kind, text }));
  WorldPage.hero().render(); WorldPage.battle().render();
  return !!h.battle;
}, [id, arm]);
const clear = () => page.evaluate(() => { const t = WorldPage.table(), h = t.seats[WorldPage.me()].hero; if (h.battle) { t.lairs = (t.lairs || []).filter((l) => l.id !== h.battle.lair); h.battle = null; } h.road = null; h.at = t.seats[WorldPage.me()].place; h.fought = null; WorldPage.battle().close(); });

{ // 1. met
  check('a Stone Boar met on the road begins a battle (the hero bare-handed at strength 1, so it lasts)', await meet('stone-boar', { strength: 1, health: 20 }));
  const s = await scene();
  check('the scene opens by itself', s.open);
  check('...on the monster\'s plate, the JPEG copy in docs/book/art/', /book\/art\/monster-stone-boar\.jpg/.test(s.plate), s.plate);
  check('...its board: H S A P and the bounty (Law 11.3.1.2)', /Red · Stone Boar/i.test(s.text) && /\bV\s*\d+/.test(s.text.replace(/\n/g, ' ')));
  check('...the meeting\'s dice and the sum, blue and red', s.blue >= 2 && s.red >= 2 && /= \d+/.test(s.text));
  check('...fight greyed today: the meeting was the round\'s exchange (Law 12.2.1)', s.fight === false && /exchange has been fought/i.test(s.text));
  check('...flee offered: the hero runs faster than its P (Law 12.1.5.1)', s.flee === true);
  check('...enslave greyed: its card does not allow it (Law 12.1.2)', s.enslave === false);
  check('...and every screen reads THE map, never Korvane Reach', main !== 'korvane-reach' && !/Korvane/.test(s.text));
  await shot('1-boar-met');
}
{ // 2. fight the next day
  await night();
  let b = await battle();
  if (b.battle) {
    await page.evaluate(() => WorldPage.battle().open());
    const before = b.battle.exchanges;
    await page.click('[data-bs="fight"]');
    await page.waitForTimeout(250);
    await shot('2a-boar-fight-dice-tumbling');
    b = await battle();
    const s = await scene();
    check('Fight is one exchange through the hero\'s move', (b.battle ? b.battle.exchanges === before + 1 : !!b.fought) && s.open, b.battle ? `${b.battle.exchanges} exchanges` : `ended: ${b.fought && b.fought.how}`);
    await shot('2b-boar-after-fight');
  } else check('the boar\'s battle lasted to the next day', false, b.fought ? b.fought.how : 'gone');
}
{ // 3. befriend, then fight it out
  let b = await battle();
  if (b.battle) {
    await night();
    b = await battle();
  }
  if (b.battle) {
    await page.evaluate(() => { const h = WorldPage.table().seats[WorldPage.me()].hero; h.pack.vegetables = (h.pack.vegetables || 0) + 2; WorldPage.battle().open(); });
    let s = await scene();
    check('with the gift in the pack, Befriend is offered (Law 12.1.3)', s.befriend === true);
    await page.click('[data-bs="befriend"]');
    await page.waitForTimeout(400);
    b = await battle();
    check('...and the offer is the hero\'s move: the gift is gone', !(b.pack && b.pack.vegetables), JSON.stringify(b.pack));
    s = await scene();
    await shot(b.battle ? '3a-boar-offer-refused' : '3a-boar-befriended');
    let n = 0;
    while ((await battle()).battle && n < 8) { await night(); n++; if ((await battle()).battle) { await page.evaluate(() => WorldPage.battle().open()); const f = await scene(); if (f.fight) await page.click('[data-bs="fight"]'); } }
    b = await battle();
    s = await scene();
    check('the ending opens the scene and says how it ended', s.open && !!b.fought && /The Stone Boar is|got away|down|broken off/i.test(s.text), b.fought ? b.fought.how : 'still fighting');
    await shot('3b-boar-ending');
  }
  await clear();
}
{ // 4. flee
  check('a Gravel Wyrm met: a battle', await meet('gravel-wyrm'));
  let s = await scene();
  check('...it is slower than the hero, so Flee is offered', s.flee === true, s.text.match(/You run at[^\n]*/) ? '' : '');
  await shot('4a-wyrm-flee-offered');
  if (s.flee) {
    await page.click('[data-bs="flee"]');
    await page.waitForTimeout(400);
    const b = await battle();
    s = await scene();
    check('...Flee is the hero\'s move: the battle is over, and the scene says so', !b.battle && b.fought && b.fought.how === 'fled' && /You got away/i.test(s.text));
    check('...the wyrm stays, a lair, healed when its board is cleared (Law 12.2.7)', /heals when its board is cleared/i.test(s.text));
    await shot('4b-wyrm-fled');
  }
  await clear();
}
{ // 5. enslave
  check('a Barrow Troll met: a battle (the hero at health 40, so it lasts)', await meet('barrow-troll', { health: 40 }));
  await night();
  const b = await battle();
  if (b.battle) {
    await page.evaluate(() => WorldPage.battle().open());
    let s = await scene();
    check('its card allows enslaving: Fight to enslave is offered', s.enslave === true);
    await page.click('[data-bs="enslave"]');
    await page.waitForTimeout(400);
    s = await scene();
    check('...declared before the dice, and the roll says so', /an enslaving declared/i.test(s.text));
    await shot('5-troll-fight-to-enslave');
  } else check('the troll\'s battle lasted to the next day', false, b.fought ? b.fought.how : '');
  await clear();
}
{ // 6. a phone
  check('a Cinder Wolf met again, for the phone', await meet('cinder-wolf', { strength: 1, health: 20 }));
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(300);
  const wide = await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1);
  check('at a phone\'s width the scene does not scroll sideways', wide);
  const w = await scene();
  check('...and the wolf is faster than the hero: flee greyed, with the reason in words (Law 12.1.5.1)', w.flee === false && /equal is not greater/i.test(w.text));
  await shot('6-phone');
  await page.setViewportSize({ width: 1360, height: 860 });
  await clear();
}
{ // 7. passage on the Atlas sheet
  await page.evaluate(() => { const t = WorldPage.table(), tw = t.seats[WorldPage.me()].town; tw.buildings.push({ id: 'dock', uid: 9101 }); tw.coin += 900; const h = t.seats[WorldPage.me()].hero; h.walked = -1; h.health = h.box.health; });
  await page.keyboard.press('o');
  await page.waitForFunction(() => document.querySelectorAll('#atlassheet svg image').length > 0, null, { timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(800);
  let text = await page.evaluate(() => document.getElementById('atlassheet').innerText);
  check('the Atlas sheet offers passage from the dock, with each port\'s fare (Law 14.5.2A)', /Passage/i.test(text) && /a round/i.test(text) && !!(await page.$('[data-apass="lisbon"]')));
  await page.evaluate(() => WorldPage.atlas().pick('lisbon'));
  await page.waitForTimeout(1500);
  await shot('7a-atlas-passage-offered');
  const coin = await page.evaluate(() => WorldPage.table().seats[WorldPage.me()].town.coin);
  const fare = await page.evaluate(() => (Voyages.passageFrom(WorldPage.table(), WorldPage.me()).dests.find((d) => d.id === 'lisbon') || {}).fare);
  await page.click('[data-apass="lisbon"]');
  await page.waitForTimeout(1500);
  const v = await page.evaluate(() => Voyages.voyageOf(WorldPage.table(), WorldPage.me()));
  text = await page.evaluate(() => document.getElementById('atlassheet').innerText);
  const paid = coin - await page.evaluate(() => WorldPage.table().seats[WorldPage.me()].town.coin);
  check('Passage is the hero\'s move: aboard a merchantman, at sea, the fare paid', v && v.ship.passage && v.sea && paid === fare, `${paid} paid, fare ${fare}`);
  check('...and the sheet shows a passenger, not a hull', /Passage on a merchantman/i.test(text) && !/Hull null/i.test(text));
  await shot('7b-atlas-passenger-at-sea');
}

check('the monster plates loaded', plates.length > 0 && plates.every((p) => p.startsWith('200')), plates.slice(0, 4).join(', '));
check('the page raised no error', errors.length === 0, errors.slice(0, 3).join(' | '));
await browser.close();
server.close();
console.log(failed ? `\n${failed} check(s) failed.` : `\nAll battle proofs pass; photographs in ${OUT}`);
process.exit(failed ? 1 : 0);
