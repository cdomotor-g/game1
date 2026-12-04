#!/usr/bin/env node
/**
 * Unknown ground on the 3D page, looked at in a browser (docs/js/unknownground.js;
 * ADVENTURE.md step 4, GOOD-TO-GREAT 3.3). Nothing else draws it, so this does:
 *
 *   1. a new game: every hex of the road out of town is blank parchment, the grid
 *      showing and the road dotted across it;
 *   2. the hero's first leg walked through the page's own act(): the hexes walked
 *      are ground again, and the hero stands on the one they reached;
 *   3. a lair, a cave mouth and a trace on the walked hex (laid on the table for
 *      the photograph only, since which a roll gives is the dice's say), and a lair
 *      on a hex not yet walked, which must not be drawn;
 *   4. the same table seen from the other seat's town: nothing of the first
 *      seat's walk shows there.
 *
 * Writes docs/world/proofs/unknown/ (git-ignored, like every proof). Needs the
 * pre-installed Chromium.
 *
 *   node tools/unknown-proof.mjs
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
if (!chromium) { console.log('unknown-proof: no Playwright here, so nothing was photographed.'); process.exit(0); }

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world', 'proofs', 'unknown');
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
page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });
await page.addInitScript(() => { try { localStorage.setItem('game1.world.tutorial', JSON.stringify({ on: false })); localStorage.setItem('game1.world.detail', 'low'); localStorage.setItem('game1.world.dice', 'off'); } catch (e) { /* none */ } });
await page.goto(`${base}?seed=6&hero=corin-vale&far=1&beside=1`);
await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 30000 });
await page.evaluate(() => { if (window.WorldPage.tutorial && window.WorldPage.tutorial.setOn) window.WorldPage.tutorial.setOn(false); });
const quiet = () => page.evaluate(() => { document.querySelectorAll('[data-jr="close"]').forEach((b) => b.click()); try { World.current.skipDice(); World.current.skipDice(); } catch (e) { /* none */ } });
const shot = async (name) => { await quiet(); await page.waitForTimeout(900); return page.screenshot({ path: join(OUT, `${name}.png`) }); };
const camera = (x, z, yaw, pitch, lift) => page.evaluate(([x, z, yaw, pitch, lift]) => { Object.assign(World.current.you, { x, z, yaw, pitch, lift }); }, [x, z, yaw, pitch, lift || 0]);
const road = () => page.evaluate(() => World.current.roadKnown().map((x) => ({ step: x.step, hex: x.hex, known: x.known, lair: !!x.lair, finds: x.finds.map((f) => f.kind) })));
/* looking up the road from the town, raised a little, so the column of hexes reads */
const upTheRoad = () => camera(70, 10, Math.PI * 1.17, -0.42, 70);

const heroes = await page.evaluate(() => !!WorldPage.table().heroes);
check('a game started with a hero has heroes', heroes);

{ // 1. a new game: the road is blank
  const r = await road();
  check('every hex of the road out of town starts blank', r.length > 0 && r.every((x) => !x.known), JSON.stringify(r.map((x) => x.known)));
  const sheets = await page.evaluate(() => { let n = 0; World.current.scene.traverse((o) => { if (o.userData && o.userData.kind === 'unknown') n++; }); return n; });
  check('...and one parchment sheet is drawn for each', sheets === r.length, `${sheets} sheets`);
  await upTheRoad();
  await shot('1-new-game-road-blank');
}

{ // 2. the hero walks the first leg through the page's own act()
  const ok = await page.evaluate(() => WorldPage.act({ kind: 'hero', do: 'go', to: WorldPage.table().seats[WorldPage.me()].place === 'vale' ? 'harbour' : 'vale' }));
  const r = await road();
  const walked = await page.evaluate(() => { const h = WorldPage.table().seats[WorldPage.me()].hero; return h.road ? h.road.next : 0; });
  check('the first leg is walked through Table.act', !!ok && walked > 0);
  check('...the hexes walked are known ground, the rest still blank', r.filter((x) => x.known).length === walked && r.slice(0, walked).every((x) => x.known), JSON.stringify(r.map((x) => x.known)));
  const fig = await page.evaluate(() => { const g = World.current.heroFigure(); return g ? { z: g.position.z, to: null } : null; });
  check('...and the hero is drawn on the road', !!fig);
  await upTheRoad();
  await shot('2-first-leg-walked');
}

{ // 3. what a roll leaves, standing where it was found (laid for the photograph only)
  const laid = await page.evaluate(() => {
    const t = WorldPage.table(), i = WorldPage.me(), h = t.seats[i].hero, rt = h.road.route;
    const walked = h.road.order.slice(0, h.road.next), unwalked = h.road.order[h.road.next];
    t.finds = [{ kind: 'cave', route: rt, hex: walked[0], round: t.round, seat: i, by: h.name, spent: false }, { kind: 'trace', route: rt, hex: walked[0], round: t.round, seat: i, by: h.name, spent: false }];
    t.lairs = (t.lairs || []).concat([{ id: 'proof-a', name: 'Cinder Wolf', monster: 'cinder-wolf', strength: 2, armour: 1, pace: 6, route: rt, hex: walked[0], place: null, from: h.name }, { id: 'proof-b', name: 'Barrow Troll', monster: 'barrow-troll', strength: 5, route: rt, hex: unwalked, place: null, from: 'nobody' }]);
    World.current.refresh();
    return { first: walked[0], unwalked };
  });
  const r = await road();
  const first = r.find((x) => x.hex === laid.first), next = r.find((x) => x.hex === laid.unwalked);
  check('a lair, a cave mouth and a trace stand on the walked hex', first.lair && first.finds.includes('cave') && first.finds.includes('trace'));
  check('...and a lair on a hex not yet walked is not drawn', !next.lair);
  const drawn = await page.evaluate(() => { const k = []; World.current.scene.traverse((o) => { if (o.userData && (o.userData.kind === 'find' || o.userData.kind === 'lair')) k.push(o.userData.find || o.userData.lair); }); return k; });
  check('...three things stand on the stage for them, the unwalked lair not among them', drawn.includes('cave') && drawn.includes('trace') && drawn.includes('proof-a') && !drawn.includes('proof-b'), drawn.join(','));
  const c = await page.evaluate((step) => World.current.roadCentre(step), first.step);
  await camera(c.x + 34, c.z + 26, Math.atan2(-34, -26), -0.36, 18);
  await shot('3-finds-where-found');
  const cv = await page.evaluate(() => { let p = null; World.current.scene.traverse((o) => { if (o.userData && o.userData.find === 'cave') p = { x: o.position.x, z: o.position.z }; }); return p; });
  await camera(cv.x + 14, cv.z + 4, Math.atan2(-14, -4), -0.2, 4);
  await shot('3c-cave-close');
  await upTheRoad();
  await shot('3b-finds-from-town');
}

{ // 4. the other seat's town: nothing of this walk shows there
  const other = await page.evaluate(() => { const t = WorldPage.table(); return t.seats.findIndex((s, i) => i !== WorldPage.me() && s.place !== t.seats[WorldPage.me()].place); });
  if (other < 0) console.log('skip the other seat: every seat shares one town in this game');
  else {
    const seen = await page.evaluate((o) => { const t = WorldPage.table(), s = t.seats[o]; return UnknownGround.road(t, o, t.seats[WorldPage.me()].hero.road.route, s.place).filter((x) => x.known || x.lair || x.finds.length).length; }, other);
    check('the other seat knows none of the road this hero walked', seen === 0);
  }
}

check('the page raised no error', errors.length === 0, errors.slice(0, 3).join(' | '));
await browser.close();
server.close();
console.log(failed ? `\n${failed} check(s) failed.` : `\nAll unknown-ground proofs pass; photographs in ${OUT}`);
process.exit(failed ? 1 : 0);
