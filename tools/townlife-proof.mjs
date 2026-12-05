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

{ // 7. a job done where it happens (docs/js/groundwork.js, 2.2): the marks the town's ground allows, a panel opened at one, and the job made there
  const marks = await page.evaluate(() => { const out = []; World.current.picks().forEach((m) => { if (m.userData && m.userData.kind === 'ground' && m.userData.seat === 0) { const v = new window.THREE.Vector3(); m.getWorldPosition(v); out.push({ mark: m.userData.mark, x: v.x, z: v.z }); } }); return out; });
  const allowed = await page.evaluate(() => window.GroundWork.marksOf(GameData, window.Engine, WorldPage.table().seats[0].town).map((m) => m.mark));
  /* the landing stands only where water is in sight, so it alone may be missing */
  check('your hex stands a mark for every kind of work its ground allows, and no other', marks.every((m) => allowed.includes(m.mark)) && allowed.every((a) => a === 'water' || marks.some((m) => m.mark === a)), `${marks.map((m) => m.mark).join(', ')} / ${allowed.join(', ')}`);
  for (const m of marks) for (const n of marks) if (m !== n && Math.hypot(m.x - n.x, m.z - n.z) < 4) check(`marks stand apart: ${m.mark} and ${n.mark}`, false);
  for (const m of marks) {
    await aim(m.x + 5, m.z + 5, m.x, m.z, -0.3, 1.2); await page.waitForTimeout(250); await shot(`7-mark-${m.mark}`);
  }
  const one = marks.find((m) => m.mark !== 'herbs') || marks[0];
  if (one) {
    await aim(one.x + 3, one.z + 3, one.x, one.z, -0.35, 0);
    await page.waitForTimeout(250);
    const here = await page.evaluate(() => World.current.inReach());
    await page.waitForTimeout(600);
    const said = await page.evaluate(() => document.getElementById('prompt').textContent);
    check('walked up to a mark, it is what is in reach, and E names its job with hours and take', here && here.kind === 'ground' && /\dh/.test(said), `${JSON.stringify(here)} "${said}"`);
    await page.evaluate((mk) => WorldPage.show({ kind: 'ground', mark: mk, seat: 0 }), one.mark);
    await page.waitForTimeout(200);
    await shot('7b-the-panel-at-a-mark');
    /* the day's hours were spent above: some given back for the photograph only, and the panel drawn again */
    await page.evaluate((mk) => { const tw = WorldPage.table().seats[0].town; tw.dice = tw.dice.map((d) => ({ ...d, value: 6 })); tw.effort = 6 * tw.dice.length; tw.effortSpent = 0; World.current.refresh(); WorldPage.show({ kind: 'ground', mark: mk, seat: 0 }); }, one.mark);
    await page.waitForTimeout(300);
    const did = await page.evaluate(() => { const tw = WorldPage.table().seats[0].town, b = document.querySelector('#panel [data-job]:not([disabled])'); if (!b) return null; const id = b.dataset.job, before = tw.effortSpent; b.click(); return { id, spent: tw.effortSpent - before }; });
    check('pressing Do it at the mark makes the job', did && did.spent > 0, JSON.stringify(did));
    if (did) {
      /* a software-drawn browser walks a few centimetres a frame: the walk is watched for a moment, then hurried to its end */
      await page.waitForTimeout(1500);
      const walking = await page.evaluate(() => World.current.crew(0).workers.find((x) => x.used > 0 && x.doing === 'walk'));
      check('the workers the job took set off for the mark', !!walking, JSON.stringify(walking));
      await page.evaluate(() => World.current.hurryCrew(0));
      let at = null;
      for (let k = 0; k < 40 && !at; k++) { await page.waitForTimeout(250); at = await page.evaluate((id) => { const mo = window.TownLife.motionOf({ kind: 'job', id }); return World.current.crew(0).workers.find((x) => x.doing === `work:${mo}`) || null; }, did.id); }
      const d = at ? Math.hypot(at.x - one.x, at.z - one.z) : null;
      check('the workers walk to the mark and do it there', at && d < 6, at ? `${at.doing}, ${d.toFixed(1)} m from the mark` : 'nobody got there');
      if (at) { await aim(at.x + 4, at.z + 5, at.x, at.z, -0.2, 1); await page.waitForTimeout(300); await shot('7c-working-at-the-mark'); }
    }
    await page.evaluate(() => WorldPage.hide());
  }
}

{ // 8. the bird's-eye view (2.4): up over your hex, a click opening what it lands on, and back down
  await camera(0, 8, Math.PI, -0.05, 0);
  await page.evaluate(() => { World.current.setAloft(true); World.current.settleAloft(); });
  await page.waitForTimeout(700);
  await shot('8a-from-above');
  const kept = await page.evaluate(() => localStorage.getItem('game1.world.aloft'));
  check('the lift is kept in the browser', kept === '1', kept);
  /* click on your town hall from above */
  const pt = await page.evaluate(() => {
    const W = World.current, c = W.renderer.domElement.getBoundingClientRect();
    let best = null;
    W.picks().forEach((m) => { if (best || !m.userData || m.userData.kind !== 'building') return; const v = new window.THREE.Vector3(); m.getWorldPosition(v); v.project(W.camera); if (Math.abs(v.x) < 0.8 && Math.abs(v.y) < 0.8 && v.z < 1) best = { x: c.left + (v.x + 1) / 2 * c.width, y: c.top + (1 - v.y) / 2 * c.height, id: m.userData.id }; });
    return best;
  });
  if (pt) {
    const hit = await page.evaluate(([x, y]) => World.current.pickAt(x, y), [pt.x, pt.y]);
    await page.mouse.click(pt.x, pt.y);
    await page.waitForTimeout(300);
    const open = await page.evaluate(() => document.getElementById('panel').style.display !== 'none' && document.querySelector('#panel h2') && document.querySelector('#panel h2').textContent);
    check('a click from above opens what it lands on', !!open && hit && hit.kind === 'building', `${pt.id}: ${open}`);
    await shot('8b-clicked-from-above');
    await page.evaluate(() => WorldPage.hide());
  } else check('a click from above opens what it lands on', false, 'no building on screen');
  await page.keyboard.press('v');
  await page.waitForTimeout(1500);
  check('V comes back down', await page.evaluate(() => !World.current.aloft()));
}

{ // 9. trade seen moving (docs/js/traffic.js, 6.4): yours with a cart and an escort, a neighbour's porter, on the road
  const sent = await page.evaluate(() => {
    const t = WorldPage.table(), out = [];
    /* for the photograph only: goods, coin, crates and hours to send with, and the computer player let back into the day */
    t.seats.forEach((s, i) => { s.done = false; s.town.stock.grain = (s.town.stock.grain || 0) + 4; s.town.stock.crate = (s.town.stock.crate || 0) + 2; s.town.coin += 80; s.town.effort = Math.max(s.town.effort, s.town.effortSpent + 8); });
    t.seats[0].town.vehicles.push('cart');
    for (let i = 0; i < Math.min(2, t.seats.length); i++) { const r = window.Table.act(t, i, { kind: 'trip', to: 'harbour', mode: i === 0 ? 'cart' : 'porter', load: { grain: 1 } }); out.push(r.ok || r.lines.join(' ')); }
    /* for the photograph only: each partway along the road, and yours with a hireling */
    t.seats.forEach((s, i) => { const tr = s.town.trader; if (tr) { tr.legsLeft = Math.max(1, Math.ceil((tr.plan || [1, 1]).length * (i ? 0.3 : 0.6))); if (i === 0) tr.escort = { id: 'guard', name: 'A hired guard', strength: 1 }; } });
    World.current.refresh();
    return out;
  });
  await page.waitForTimeout(3500);
  const seen = await page.evaluate(() => window.Traffic.onRoad(GameData, WorldPage.table(), 'vale', GameData.raw.places.routes[0].id).map((x) => `${x.seat}:${x.look}@${x.d.toFixed(2)}`));
  check('every trader sent is seen on the road, the other player\'s too', sent.every((x) => x === true) && seen.length === sent.length, `${sent.join(',')} / ${seen.join(', ')}`);
  const sign = await page.evaluate(() => { let p = null; World.current.picks().forEach((m) => { if (m.userData && m.userData.kind === 'road') { const v = new window.THREE.Vector3(); m.getWorldPosition(v); p = { x: v.x, z: v.z }; } }); return p; });
  const reach = await page.evaluate(() => GameData.raw.components.world.hexRadius * GameData.raw.components.world.trader.roadReach);
  if (sign) {
    await aim(9, sign.z - reach * 0.3, 0, sign.z - reach * 0.47, -0.12, 2.5); await page.waitForTimeout(500); await shot('9a-trade-on-the-road');
    await camera(0, sign.z - reach * 0.45, Math.PI, -0.05, 0);
    await page.evaluate(() => { World.current.setAloft(true); World.current.settleAloft(); });
    await page.waitForTimeout(600); await shot('9b-trade-from-above');
    await page.evaluate(() => { World.current.setAloft(false); World.current.settleAloft(); });
  }
}

{ // 10. life in the scene (docs/js/scenelife.js, 7.3): smoke while a fuel job is worked, windows lit at dusk where somebody lives, gulls at a dock, rooks on a ripe field
  await page.evaluate(() => { if (World.current.diceActive()) { World.current.skipDice(); World.current.skipDice(); } });
  const set = await page.evaluate(() => {
    const t = WorldPage.table(), tw = t.seats[0].town;
    /* for the photograph only: a smelter, a dock, houses, a ship at its mooring, a ripe field, hours and ore to work with */
    let uid = 900;
    for (const id of ['smelter', 'dock', 'timber-house', 'blacksmith']) if (!tw.buildings.some((b) => b.id === id)) tw.buildings.push({ uid: ++uid, id });
    tw.vehicles = ['ship'];
    tw.pending.push({ kind: 'crop', crop: 'grain', roundsLeft: 0, rounds: 3, label: 'Grain ripe' });
    tw.workers = Math.max(tw.workers, 4);
    tw.effort = 24; tw.stock['iron-ore'] = 6; tw.stock.coal = 6;
    World.current.refresh();
    return tw.buildings.map((b) => b.id).join(',');
  });
  await page.waitForTimeout(800);
  const cold = await page.evaluate(() => World.current.life());
  check('before any work, a smelter stands with no smoke - and the town has its lit-able houses and its birds', cold.smokers.includes('smelter') && cold.smoking.length === 0 && cold.windows.length >= 1 && cold.birds.some((b) => b.kind === 'gulls') && cold.birds.some((b) => b.kind === 'rooks'), JSON.stringify(cold));
  const sound0 = await page.evaluate(() => World.current.heard().buildings.filter((b) => b.worked && b.working === false).map((b) => b.id));
  check('and an idle smelter is not heard at work (no anvil from an idle smithy)', sound0.includes('smelter') && !sound0.includes('inn'), sound0.join(','));
  /* smelt iron through the page, as a player would */
  const did = await page.evaluate(() => { const r = WorldPage.act ? WorldPage.act({ kind: 'job', id: 'smelt-iron' }) : null; return r && r.ok !== undefined ? r.ok : r; });
  await page.waitForTimeout(300);
  await page.evaluate(() => World.current.hurryCrew(0));
  await page.waitForFunction(() => World.current.life().smoking.length > 0, null, { timeout: 15000 }).catch(() => {});
  await page.waitForTimeout(300);
  const hot = await page.evaluate(() => World.current.life());
  check('smelting iron through the page sets the smelter smoking, and nothing else', did !== null && hot.smoking.length >= 1 && hot.smoking.every((x) => x.id === 'smelter'), `${did} ${JSON.stringify(hot.smoking)}`);
  /* stand back from the smelter's chimney and look up at what rises from it */
  const ch = await page.evaluate(() => World.current.life().chimneys.find((c) => c.id === 'smelter'));
  await page.evaluate(() => World.current.skipDice());
  await camera(ch.x, ch.z + 20, Math.PI, 0.3, 0); await page.waitForTimeout(150); await shot('10a-smelter-smoking');
  const heardNow = await page.evaluate(() => World.current.heard().buildings.filter((b) => b.worked).map((b) => `${b.id}:${b.working}`));
  check('a smelter that is being worked is heard at work', heardNow.includes('smelter:true'), heardNow.join(','));
  /* dusk, and the houses' windows */
  await page.evaluate(() => { World.current.sky('dusk'); });
  /* the sky eases into dusk over a few seconds */
  await page.waitForFunction(() => World.current.life().windows.some((w) => w.glow > 0.3), null, { timeout: 20000 }).catch(() => {});
  await page.waitForTimeout(500);
  const dusk = await page.evaluate(() => World.current.life());
  check('at dusk the windows of a house with somebody in it glow, and day left them dark', dusk.windows.some((w) => w.glow > 0.3) && cold.windows.every((w) => w.glow === 0), JSON.stringify([cold.windows, dusk.windows]));
  const hs = await page.evaluate(() => { const b = World.current.picks().find((m) => m.userData && m.userData.kind === 'building' && m.userData.id === 'timber-house'); const v = new window.THREE.Vector3(); if (b) b.getWorldPosition(v); return b ? { x: v.x, z: v.z } : null; });
  if (hs) { await aim(hs.x - 1, hs.z + 11, hs.x, hs.z, 0.12, 2.2); await page.waitForTimeout(500); await shot('10b-windows-at-dusk'); }
  await page.evaluate(() => { World.current.sky('night'); });
  await page.waitForFunction(() => World.current.life().windows.some((w) => w.glow > 1.2), null, { timeout: 20000 }).catch(() => {});
  await page.waitForTimeout(400);
  if (hs) await shot('10c-windows-at-night');
  const dk = await page.evaluate(() => { const L = World.current.life(); return L.windows.filter((w) => w.glow > 0.3).length; });
  check('at night they are lit', dk >= 1);
  await page.evaluate(() => { World.current.sky('day'); });
  /* the birds: gulls by the dock, rooks on the ripe field */
  const dk2 = await page.evaluate(() => { const b = World.current.picks().find((m) => m.userData && m.userData.kind === 'building' && m.userData.id === 'dock'); const v = new window.THREE.Vector3(); if (b) b.getWorldPosition(v); return b ? { x: v.x, z: v.z } : null; });
  await page.waitForTimeout(1200);
  if (dk2) { await aim(dk2.x, dk2.z + 16, dk2.x, dk2.z, 0.45, 4); await page.waitForTimeout(500); await shot('10d-gulls-over-the-dock'); }
  await page.evaluate(() => { World.current.setAloft(true); World.current.settleAloft(); });
  await page.waitForTimeout(700); await shot('10e-the-town-from-above');
  await page.evaluate(() => { World.current.setAloft(false); World.current.settleAloft(); });
  /* the Detail setting: low shows no more birds than high */
  const n = await page.evaluate(() => { const c = () => World.current.life().birds.reduce((a, b) => a + b.n, 0); World.current.setDetail('high'); const hi = c(); World.current.setDetail('low'); const lo = c(); return { hi, lo }; });
  check('the Detail setting sets how many birds fly', n.lo <= n.hi && n.lo >= 1, JSON.stringify(n));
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
