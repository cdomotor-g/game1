#!/usr/bin/env node
/**
 * The town seen working, looked at in a browser (docs/js/townlife.js; Good to
 * great 2.1, 2.5 and 2.6). Nothing else draws it, so this does:
 *
 *   1. the five peoples as workers and as leaders, side by side on a metre rule;
 *   2. the morning: the labour dice tumbling, then landed - and each die's top
 *      face is the number the table rolled for that worker;
 *   3. a job made through the page: the workers whose dice it took walk to where
 *      it is done and are seen doing it, with their hours over their heads, and
 *      a pop where it was made;
 *   4. the stock in piles, a site going up in stages inside its scaffolding, and
 *      a sown crop;
 *   5. a slumped town (unrest set for the photograph only);
 *   6. the night: the market dice of one line landing on the faces the table
 *      rolled, and the swing ruler lit where their sum falls.
 *
 * Writes docs/world/proofs/townlife/ (git-ignored, like every proof). Needs the
 * pre-installed Chromium.
 *
 *   node tools/townlife-proof.mjs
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
if (!chromium) { console.log('townlife-proof: no Playwright here, so nothing was photographed.'); process.exit(0); }

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world', 'proofs', 'townlife');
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
/* the tutorial is put away first, so it does not stand in front of what is photographed */
/* low detail, so a software-drawn browser keeps a few frames a second */
await page.addInitScript(() => { try { localStorage.setItem('game1.world.tutorial', JSON.stringify({ on: false })); localStorage.setItem('game1.world.detail', 'low'); } catch (e) { /* none */ } });
await page.goto(`${base}?seed=7&beside=1`);
await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 30000 });
await page.evaluate(() => { const t = document.querySelector('.tut, #tut, .tutorial'); if (t) t.style.display = 'none'; if (window.WorldPage.tutorial && window.WorldPage.tutorial.setOn) window.WorldPage.tutorial.setOn(false); });
/* anything that pops up over the view (a journal note on reaching a place) is closed before a photograph */
const shot = async (name) => { await page.evaluate(() => document.querySelectorAll('[data-jr="close"]').forEach((b) => b.click())); await page.waitForTimeout(120); return page.screenshot({ path: join(OUT, `${name}.png`) }); };
/* stand at (x, z), looking at (tx, tz) */
const aim = (x, z, tx, tz, pitch, lift) => camera(x, z, Math.atan2(tx - x, tz - z), pitch, lift);
const camera = (x, z, yaw, pitch, lift) => page.evaluate(([x, z, yaw, pitch, lift]) => { const y = World.current.you; Object.assign(y, { x, z, yaw, pitch, lift }); }, [x, z, yaw, pitch, lift || 0]);

{ // 2. the morning's dice
  await page.waitForTimeout(500);
  await shot('2a-morning-tumbling');
  /* a click settles them, as it does for a player: the faces must be the table's either way */
  await page.evaluate(() => { if (!World.current.diceLanded()) World.current.skipDice(); });
  await page.waitForTimeout(600);
  await shot('2b-morning-landed');
  const d = await page.evaluate(() => ({ ...World.current.diceUp(), rolled: WorldPage.table().seats[0].town.dice.map((x) => x.value) }));
  check('the morning shows one die a worker at home', d.up.length === d.rolled.length, `${d.up.length} dice, ${d.rolled.length} rolled`);
  check('each labour die lands with the face the table rolled on top', JSON.stringify(d.up) === JSON.stringify(d.rolled), `up ${d.up.join(',')} / rolled ${d.rolled.join(',')}`);
  await page.evaluate(() => { World.current.skipDice(); World.current.skipDice(); });
}

{ // 1. the line-up: every people, a worker and a leader, on a ruled floor
  await page.evaluate(() => {
    const W = World.current, THREE = window.THREE, TL = window.TownLife;
    const g = new THREE.Group(); g.name = 'lineup';
    const peoples = GameData.peoples;
    peoples.forEach((p, i) => {
      for (const [j, role] of [[0, 'worker'], [1, 'leader']]) {
        const m = TL.person(THREE, { people: p.id, role, seed: i });
        m.position.set(-8 + i * 3.6 + j * 1.5, 0, 0);
        g.add(m);
      }
    });
    for (let m = 0; m <= 2; m++) { const b = new THREE.Mesh(new THREE.BoxGeometry(18, 0.02, 0.02), new THREE.MeshBasicMaterial({ color: '#2a2622' })); b.position.set(-1, m, -0.5); g.add(b); }
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(26, 8), new THREE.MeshLambertMaterial({ color: '#EDE4D1' })); floor.rotation.x = -Math.PI / 2; floor.position.set(-1, 0.01, 0); g.add(floor);
    g.position.set(0, 300, 0);
    W.scene.add(g);
    window.__lineup = g;
  });
  await camera(-1, 13, Math.PI, -0.04, 300 - 0.6);
  await page.waitForTimeout(600);
  await shot('1-peoples-lineup');
  await page.evaluate(() => { World.current.scene.remove(window.__lineup); });
}

{ // 3. a job made through the page: the workers walk to it and do it
  const made = await page.evaluate(() => {
    const t = WorldPage.table(), tw = t.seats[0].town;
    const w = (tw.woods || []).find((x) => !x.camp && x.slots.includes(0));
    const slot = w ? w.slots.indexOf(0) : -1;
    const before = tw.effortSpent;
    const ok = w ? WorldPage.act({ kind: 'job', id: 'fell-timber', wood: w.uid, slot }) : false;
    return { ok, spent: tw.effortSpent - before, crew: World.current.crew(0) };
  });
  check('a job made through the page spends hours off the workers\' own dice', made.ok && Math.abs(made.crew.workers.reduce((n, w) => n + w.used, 0) - made.spent) < 1e-6, JSON.stringify(made.crew.workers.map((w) => `${w.used}/${w.hours}`)));
  await page.waitForTimeout(300);
  /* stand behind the hall looking out at the wood */
  const at = await page.evaluate(() => { const c = World.current.crew(0); return c.workers.find((w) => w.used > 0); });
  { const d = Math.hypot(at.x, at.z) || 1; await aim(at.x - (at.x / d) * 8 + 3, at.z - (at.z / d) * 8, at.x, at.z, -0.12, 1.2); }
  await shot('3a-walking-to-the-job');
  let working = null;
  for (let k = 0; k < 400 && !working; k++) { await page.waitForTimeout(250); working = await page.evaluate(() => World.current.crew(0).workers.find((w) => /^work:/.test(w.doing))); }
  check('a worker the job took is seen doing it', !!working, working ? `${working.doing} holding ${working.held}` : 'nobody reached it');
  if (working) { await aim(working.x - 4, working.z + 5, working.x, working.z, -0.15, 0.6); await page.waitForTimeout(200); await shot('3b-felling-a-tree'); }
}

{ // 4. the stock, a site going up, and a sown crop
  await page.evaluate(() => {
    const t = WorldPage.table(), tw = t.seats[0].town;
    /* a town starts with no farm: one is stood up for the photograph only, so a crop can be sown through the page */
    if (!tw.buildings.some((b) => b.id === 'farm')) tw.buildings.push({ id: 'farm', uid: 'proof-farm' });
    const sow = window.Engine.jobs(tw).find((j) => j.runnable && j.recipe.cropStage);
    if (sow) WorldPage.act({ kind: 'job', id: sow.recipe.id });
    for (const id of ['granary', 'hut', 'storehouse', 'workshop', 'shrine']) { if (WorldPage.act({ kind: 'found', id })) break; }
    const s = tw.sites.slice(-1)[0];
    if (s) WorldPage.act({ kind: 'work', site: s.uid, hours: Math.max(1, Math.min(2, tw.effort - tw.effortSpent)) });
  });
  const st = await page.evaluate(() => { const tw = WorldPage.table().seats[0].town; return { sites: tw.sites.map((x) => `${x.id} ${x.points}/${x.need}`), crops: tw.pending.filter((p) => p.kind === 'crop').map((p) => `${p.crop} ${p.roundsLeft}/${p.rounds}`), stock: tw.stock }; });
  console.log('     ', JSON.stringify(st));
  check('a sown crop knows how many rounds it was sown for', st.crops.length > 0 && st.crops.every((c) => !/undefined/.test(c)), st.crops.join(', '));
  await page.waitForTimeout(1500);
  await camera(-2, 22, Math.PI + 0.55, -0.42, 14);
  await page.waitForTimeout(400);
  await shot('4a-the-yard-from-above');
  const site = await page.evaluate(() => WorldPage.table().seats[0].town.sites.slice(-1)[0] || null);
  if (site) {
    const p = await page.evaluate(() => { let best = null; World.current.picks().forEach((m) => { if (m.userData && m.userData.kind === 'site') { const v = new window.THREE.Vector3(); m.getWorldPosition(v); best = { x: v.x, z: v.z }; } }); return best; });
    if (p) { await aim(p.x + 4, p.z + 12, p.x, p.z, -0.2, 3); await page.waitForTimeout(300); await shot('4b-site-in-scaffolding'); }
  }
  const crop = await page.evaluate(() => { let best = null; World.current.picks().forEach((m) => { if (m.userData && m.userData.kind === 'crop') { const v = new window.THREE.Vector3(); m.getWorldPosition(v); best = { x: v.x, z: v.z }; } }); return best; });
  if (crop) { await aim(crop.x + 4, crop.z + 6, crop.x, crop.z, -0.35, 2); await page.waitForTimeout(300); await shot('4c-a-sown-field'); }
}

{ // 5. a slumped town: unrest set for the photograph only, then put back
  const back = await page.evaluate(() => { const tw = WorldPage.table().seats[0].town, u = tw.unrest; tw.unrest = 2; World.current.refresh(); return u; });
  await page.waitForTimeout(2500);
  const c = await page.evaluate(() => World.current.crew(0));
  check('a town with unrest stands about slumped', c.mood === 'slump', c.mood);
  /* every worker straight to the end of their day's walking, standing still */
  await page.evaluate(() => World.current.settleCrew(0));
  await page.waitForTimeout(800);
  const h = await page.evaluate(() => World.current.crew(0).workers[0]);
  await aim(h.x - 3, h.z + 4, h.x, h.z, -0.12, 0);
  await page.waitForTimeout(400);
  await shot('5-slumped');
  await page.evaluate((u) => { WorldPage.table().seats[0].town.unrest = u; World.current.refresh(); }, back);
}

{ // 6. the night: the market dice of one line, and the ruler
  /* a market rolls only the goods seated on its ledger, and on the first day none are: grain is seated for the photograph only */
  await page.evaluate(() => { const t = WorldPage.table(), m = t.markets[t.seats[0].place]; if (m.seated && !m.seated.includes('grain')) m.seated.push('grain'); WorldPage.endDay(true); });
  await page.waitForFunction(() => World.current.diceActive(), null, { timeout: 30000 });
  await camera(0, 10.5, Math.PI, -0.05, 0);
  await page.waitForTimeout(500);
  await shot('6a-night-tumbling');
  await page.evaluate(() => { if (!World.current.diceLanded()) World.current.skipDice(); });
  await page.waitForTimeout(600);
  await shot('6b-night-landed');
  const d = await page.evaluate(() => {
    const t = WorldPage.table(), mr = t.marketRolls, tw = t.seats[0].town, rolls = mr[t.seats[0].place];
    const held = rolls.lines.filter((l) => (tw.stock[l.id] || 0) > 0).sort((a, b) => (tw.stock[b.id] || 0) - (tw.stock[a.id] || 0));
    const pick = held[0] || rolls.lines.slice().sort((a, b) => Math.abs(b.moved) - Math.abs(a.moved))[0];
    return { ...World.current.diceUp(), faces: [...pick.faces.demand, ...pick.faces.supply, ...pick.faces.volatility], sum: [pick.demand, pick.supply, pick.green], id: pick.id };
  });
  check('the night shows a market line\'s five dice on the faces the table rolled', JSON.stringify(d.up) === JSON.stringify(d.faces), `${d.id}: up ${d.up.join(',')} / rolled ${d.faces.join(',')}`);
  check('the faces add up to the sums the market moved on', d.faces[0] + d.faces[1] === d.sum[0] && d.faces[2] + d.faces[3] === d.sum[1] && d.faces[4] === d.sum[2]);
  await page.evaluate(() => World.current.skipDice());
  await page.evaluate(() => World.current.skipDice());
  await page.waitForTimeout(400);
  check('the night sheet follows once the dice are put away', await page.evaluate(() => document.getElementById('night').style.display === 'flex'));
}

{ // less motion: the dice are shown landed, never tumbling
  const p2 = await browser.newPage({ viewport: { width: 900, height: 600 }, reducedMotion: 'reduce' });
  await p2.addInitScript(() => { try { localStorage.setItem('game1.world.tutorial', JSON.stringify({ on: false })); } catch (e) { /* none */ } });
  await p2.goto(`${base}?seed=7`);
  await p2.waitForFunction(() => window.World && window.World.current && window.WorldPage.table(), null, { timeout: 30000 });
  await p2.waitForFunction(() => World.current.diceActive(), null, { timeout: 10000 });
  const still = await p2.evaluate(() => ({ life: World.current.diceLife(), mounts: document.querySelectorAll('canvas').length, reduce: matchMedia('(prefers-reduced-motion: reduce)').matches, active: World.current.diceActive(), landed: World.current.diceLanded(), ...World.current.diceUp(), rolled: WorldPage.table().seats[0].town.dice.map((x) => x.value) }));
  check('under less motion the dice do not tumble: they are already landed', still.active && still.landed && JSON.stringify(still.up) === JSON.stringify(still.rolled), JSON.stringify(still));
  await p2.evaluate(() => { localStorage.setItem('game1.world.dice', 'off'); });
  await p2.reload();
  await p2.waitForFunction(() => window.World && window.World.current && window.WorldPage.table(), null, { timeout: 30000 });
  check('with dice set off, none are thrown', !(await p2.evaluate(() => World.current.diceActive())));
  await p2.close();
}

check('no errors on the page', errors.length === 0, errors.slice(0, 3).join(' | '));
await browser.close();
server.close();
console.log(failed ? `\n${failed} townlife check(s) failed` : `\nall townlife checks pass - proofs in ${OUT}`);
process.exit(failed ? 1 : 0);
