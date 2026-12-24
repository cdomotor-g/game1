#!/usr/bin/env node
/**
 * The ways of carrying in the 3D world, and riding your town's horse, looked at
 * in a browser (docs/js/vehicleform.js, components.json vehicleModel and
 * townLife.traffic.looks, world.ride). Nothing else here draws them, so this does:
 *
 *   1. the showroom (docs/world/vehicles.html): every one side by side, then each
 *      on its own, moving, with a metre grid under it - a cart and a caravan
 *      both with their horses and pulled by hand, the sled's dogs, the train on
 *      its track, smoking, and the airship with its propellers turning;
 *   2. the horse ridden at a walk, a trot and a canter, side on;
 *   3. the 3D world: a train and a caravan out on the road, the train on rails
 *      beside it and the caravan with as many horses as the town keeps;
 *   4. riding, played through the page: refused with no horse, allowed with one,
 *      a trot and then a canter held, Shift back to a walk, the hooves heard
 *      instead of footsteps, the view from the saddle and from above, and going
 *      through a door getting you down.
 *
 * Writes docs/world/proofs/vehicles/ (git-ignored, like every proof). Needs the
 * pre-installed Chromium.
 *
 *   node tools/vehicle-proof.mjs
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
if (!chromium) { console.log('vehicle-proof: no Playwright here, so nothing was photographed.'); process.exit(0); }

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world', 'proofs', 'vehicles');
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.gltf': 'model/gltf+json', '.glb': 'model/gltf-binary' };
const server = createServer((req, res) => {
  const path = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)).replace(/^(\.\.[/\\])+/, '');
  let file = join(DOCS, path);
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, 'index.html');
  if (!file.startsWith(DOCS) || !existsSync(file)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'content-type': TYPES[extname(file)] || 'application/octet-stream' });
  res.end(readFileSync(file));
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const root = `http://127.0.0.1:${server.address().port}`;
mkdirSync(OUT, { recursive: true });

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1200, height: 760 } });
const errors = [];
page.on('pageerror', (e) => errors.push(e.stack || e.message));
page.on('console', (m) => { if (m.type() === 'error' && !/favicon/.test(m.text())) errors.push(m.text()); });
const shot = (name) => page.screenshot({ path: join(OUT, `${name}.png`) });

{ // 1 and 2. the showroom
  await page.goto(`${root}/world/vehicles.html?panel=0&all=1`);
  await page.waitForFunction(() => window.Showroom, null, { timeout: 30000 });
  await page.waitForTimeout(1200);
  await shot('01-all-of-them');
  const ids = await page.evaluate(() => window.Showroom.choices());
  let n = 2;
  for (const id of ids.filter((x) => x !== 'all')) {
    const [look, team] = id.split(':');
    const q = look === 'ride' ? `ride=${team}&view=side` : `look=${look}${team !== undefined ? (look === 'train' ? `&card=${team}` : `&team=${team}`) : ''}&speed=${look === 'airship' ? 4 : 2.5}`;
    await page.goto(`${root}/world/vehicles.html?panel=0&${q}`);
    await page.waitForFunction(() => window.Showroom, null, { timeout: 30000 });
    await page.waitForTimeout(1400);
    const st = await page.evaluate(() => {
      const t = window.Showroom.thing(), v = t.userData.vehicle;
      return v ? { kind: v.kind, team: v.team.length, wheels: v.wheels.length, props: v.props.length, smoke: !!v.smoke, length: v.length, turned: v.wheels.length ? Math.abs(v.wheels[0].rotation.x) : null } : { ride: !!t.userData.ride };
    });
    if (look === 'ride') check(`the horse ridden at a ${team} is built with you on it`, st.ride);
    else {
      const want = look === 'train' ? 0 : team !== undefined ? Number(team) : look === 'sled' ? await page.evaluate(() => GameData.raw.components.vehicleModel.teams.dog.count) : 0;
      check(`${id}: built, ${st.length.toFixed(1)} m long, with ${st.team} pulling`, st.length > 0 && st.team === want, JSON.stringify(st));
      if (st.wheels) check(`${id}: its wheels turn as it goes`, st.turned > 0.5, `${st.turned.toFixed(2)} radians`);
      if (look === 'train') check('the train smokes', st.smoke);
      if (look === 'airship') check('the airship turns its propellers', st.props >= 2);
    }
    await shot(`${String(n++).padStart(2, '0')}-${id.replace(':', '-')}`);
  }
}

{ // 1b. the sculpted horse: in the shafts and under you, as in the pasture; ?sculpt=off keeps the built one
  const sculpted = async (q) => {
    await page.goto(`${root}/world/vehicles.html?panel=0&${q}`);
    await page.waitForFunction(() => window.Showroom, null, { timeout: 30000 });
    await page.waitForFunction(() => { const t = window.Showroom.thing(), v = t.userData.vehicle; const list = v ? v.team.map((a) => a.userData.animal) : [t.userData.ride.A]; return list.length && list.every((A) => A.hero); }, null, { timeout: 20000 }).catch(() => null);
    await page.waitForTimeout(1200);
    return page.evaluate(() => { const t = window.Showroom.thing(), v = t.userData.vehicle; const list = v ? v.team.map((a) => a.userData.animal) : [t.userData.ride.A]; return { n: list.length, hero: list.filter((A) => A.hero).length, ids: list.map((A) => (A.hero ? A.hero.id : 'built')) }; });
  };
  const looks = await page.evaluate(() => Object.entries(GameData.raw.components.townLife.traffic.looks).filter(([, s]) => s.shape === 'wagon').map(([id]) => id));
  const modes = await page.evaluate(() => GameData.raw.transport.modes.map((m) => ({ look: m.look, qty: m.upgrade && m.upgrade.commodity === 'horse' ? m.upgrade.qty : 0 })));
  let k = 40;
  for (const look of looks) {
    const qty = Math.max(1, ...modes.filter((m) => m.look === look).map((m) => m.qty));
    const st = await sculpted(`look=${look}&team=${qty}&speed=2`);
    check(`${look}: every horse in its team wears the sculpted body, as in the pasture`, st.n === qty && st.hero === st.n, JSON.stringify(st));
    await shot(`${k++}-sculpted-${look}-${qty}`);
  }
  for (const g of ['walk', 'canter']) {
    const st = await sculpted(`ride=${g}&view=side`);
    check(`the horse ridden at a ${g} wears the sculpted body`, st.n === 1 && st.hero === 1, JSON.stringify(st));
    await shot(`${k++}-sculpted-ride-${g}`);
  }
  await page.goto(`${root}/world/vehicles.html?panel=0&sculpt=off&look=${looks[looks.length - 1]}&team=2&speed=2`);
  await page.waitForFunction(() => window.Showroom, null, { timeout: 30000 });
  await page.waitForTimeout(2500);
  const off = await page.evaluate(() => window.Showroom.thing().userData.vehicle.team.map((a) => !!a.userData.animal.hero));
  check('?sculpt=off keeps the built horses', off.length > 0 && off.every((x) => !x), JSON.stringify(off));
  await shot(`${k++}-sculpt-off`);
}

{ // 2b. the three engines: each card's own sculpted model, its wheels rolling, its smoke from the chimney's mouth
  const cards = await page.evaluate(() => GameData.raw.vehicles.vehicles.filter((v) => v.mode === 'train').map((v) => v.id));
  let k = 60;
  for (const id of cards) {
    await page.goto(`${root}/world/vehicles.html?panel=0&look=train&card=${id}&speed=3&view=side`);
    await page.waitForFunction(() => window.Showroom, null, { timeout: 30000 });
    await page.waitForTimeout(3500);
    const st = await page.evaluate((id) => {
      const t = window.Showroom.thing(), v = t.userData.vehicle, m = GameData.raw.components.vehicleModel.heroes.models[id];
      const rolling = v.wheels.filter((w) => /^wheel_/.test(w.name));
      return { sculpted: !!t.userData.sculpted, wheels: v.wheels.length, named: rolling.length, expect: m.pieces.filter((p) => /^wheel_/.test(p)).length, rods: (v.rods || []).length, length: v.length, mouth: v.smoke.at.y };
    }, id);
    check(`${id}: the train look wears the card's sculpted engine, every wheel rolling and no built rods left`, st.sculpted && st.named === st.expect && st.rods === 0, JSON.stringify(st));
    await shot(`${k++}-engine-${id}`);
  }
  await page.goto(`${root}/world/vehicles.html?panel=0&sculpt=off&look=train&card=${cards[0]}&speed=3&view=side`);
  await page.waitForFunction(() => window.Showroom, null, { timeout: 30000 });
  await page.waitForTimeout(2500);
  check('?sculpt=off keeps the built engine', !(await page.evaluate(() => !!window.Showroom.thing().userData.sculpted)));
}

{ // 3. the 3D world: a train and a caravan out on the road
  await page.goto(`${root}/world/index.html?seed=7&beside=0&far=1`);
  await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 30000 });
  await page.waitForTimeout(2500);
  await page.waitForLoadState('load');
  for (let k = 0; k < 5; k++) { try { await page.addStyleTag({ content: 'body > *:not(canvas) { visibility: hidden !important; }' }); break; } catch (e) { await page.waitForTimeout(1500); } }
  const st = await page.evaluate(() => {
    const v = window.World.current, t = window.WorldPage.table(), rt = GameData.raw.places.routes.find((r) => r.between.includes(t.seats[0].place));
    for (let k = 0; k < 20; k++) v.skipDice();
    const modes = ['train', 'caravan'];
    t.seats.forEach((s, k) => { if (k < modes.length) { s.town.stock.horse = k === 1 ? 1 : 0; if (k === 0) s.town.vehicleCards = { train: 'steppe-hauler' }; s.town.trader = { mode: modes[k], route: rt.id, to: rt.between.find((x) => x !== s.place), from: s.place, legsLeft: 3, plan: [1, 2, 3, 4], at: null }; } });
    v.refresh();
    const list = v.vehicles().map((x) => ({ look: x.look, team: x.vehicle.userData.vehicle.team.length }));
    const rails = v.scene.getObjectByProperty('type', 'Scene') && (() => { let n = 0; v.scene.traverse((o) => { if (o.isMesh && o.geometry && o.geometry.parameters && o.geometry.parameters.width === 0.07) n++; }); return n; })();
    return { list, rails, want: window.Traffic.teamOf(GameData, 'caravan', t.seats[1].town) };
  });
  await page.waitForFunction(() => window.World.current.vehicles().some((x) => x.look === 'train' && x.vehicle.userData.sculpted), null, { timeout: 30000 }).catch(() => null);
  check('the train on the road wears the engine of the card its town drew (the Steppe Hauler)', await page.evaluate(() => window.World.current.vehicles().some((x) => x.look === 'train' && x.vehicle.userData.sculpted)));
  const train = st.list.find((x) => x.look === 'train'), cara = st.list.find((x) => x.look === 'caravan');
  check('a train on the road in view is drawn, on rails laid beside the road', !!train && st.rails > 4, `${st.rails} lengths of rail`);
  check('a caravan is drawn with the one horse its town keeps, not the pair its upgrade could hitch', !!cara && cara.team === 1 && st.want === 1, JSON.stringify(cara));
  /* between days it creeps: half the day's hours spent puts it half a leg on, and it rolls there at a walking pace */
  const creep = await page.evaluate(async () => {
    const v = window.World.current, t = window.WorldPage.table(), me = t.seats[window.WorldPage.me()].town;
    const car = () => { const b = v.vehicles().find((x) => x.look === 'caravan'); return b ? b.group.position.z : null; };
    const z0 = car(), spent = me.effortSpent;
    me.effortSpent = Math.round(me.effort / 2); v.refresh();
    await new Promise((r) => setTimeout(r, 400));
    const z1 = car();
    /* the software-drawn page's clock runs slow, so wait for it to stop rather than for a time */
    let z2 = z1;
    for (let k = 0; k < 90; k++) { await new Promise((r) => setTimeout(r, 1000)); const z = car(); if (Math.abs(z - z2) < 0.01) break; z2 = z; }
    me.effortSpent = spent; v.refresh();
    return { z0, z1, z2, reach: GameData.raw.components.townLife.traffic.creep };
  });
  check('between days a caravan creeps along the road as the hours are spent, at a walking pace', creep.z0 !== null && Math.abs(creep.z2 - creep.z0) > 1 && Math.abs(creep.z1 - creep.z0) < Math.abs(creep.z2 - creep.z0), JSON.stringify(creep));
  for (const [k, look] of [[0, 'train'], [1, 'caravan']]) {
    await page.evaluate(([i]) => { const v = window.World.current, b = v.vehicles()[i]; if (!b) return; const p = new THREE.Vector3(); b.group.getWorldPosition(p); v.you.x = p.x + 12; v.you.z = p.z + 9; v.you.yaw = Math.atan2(p.x - v.you.x, p.z - 5 - v.you.z); v.you.pitch = -0.1; }, [k]);
    await page.waitForTimeout(900);
    await shot(`${String(20 + k)}-world-${look}-on-the-road`);
  }
}

{ // 4. riding, played through the page
  const r = await page.evaluate(() => {
    const v = window.World.current, t = window.WorldPage.table(), tw = t.seats[0].town;
    v.you.x = 0; v.you.z = 22; v.you.yaw = Math.PI; v.you.pitch = -0.12;
    const out = {};
    const had = tw.stock.horse || 0; delete tw.stock.horse;
    out.noHorse = v.rideWhy(); out.upWithout = v.setRide(true);
    tw.stock.horse = Math.max(1, had);
    out.why = v.rideWhy(); out.up = v.setRide(true); out.eye = v.rideState().eye;
    return out;
  });
  check('with no horse in the town you cannot get up, and are told why', !r.upWithout && /horse/.test(r.noHorse || ''), r.noHorse);
  check('with one you can, and your eyes are a rider\'s height', r.up && r.why === null && r.eye > 2.1, `eyes at ${r.eye.toFixed(2)} m`);
  const btn = await page.evaluate(() => { const b = document.getElementById('b-ride'); return b ? b.textContent : null; });
  check('the bar has a button to get down again, for a finger as well as the Q key', !!btn && /Get down/.test(btn), btn);
  /* the page's own clock runs slower than the wall's in a software-drawn browser, so wait for the gait rather than for a time */
  const until = (gait) => page.waitForFunction((g) => window.World.current.rideState().gait === g, gait, { timeout: 20000 }).catch(() => null);
  await page.keyboard.down('w'); await until('trot');
  const trot = await page.evaluate(() => ({ ...window.World.current.rideState(), heard: window.World.current.heard() }));
  check('forward trots', trot.gait === 'trot', `${trot.gait} at ${trot.speed.toFixed(1)} m/s`);
  check('and the hooves are heard instead of footsteps', !!(trot.heard && trot.heard.riding && trot.heard.riding.beats === 2), JSON.stringify(trot.heard && trot.heard.riding));
  await until('canter');
  const canter = await page.evaluate(() => window.World.current.rideState());
  check('held, it canters', canter.gait === 'canter' && canter.speed > trot.speed, `${canter.gait} at ${canter.speed.toFixed(1)} m/s`);
  await shot('30-riding-from-the-saddle');
  await page.keyboard.down('Shift'); await until('walk');
  const walk = await page.evaluate(() => window.World.current.rideState());
  check('Shift brings it back to a walk', walk.gait === 'walk', `${walk.gait} at ${walk.speed.toFixed(1)} m/s`);
  await page.keyboard.up('Shift'); await page.keyboard.up('w');
  await page.evaluate(() => { const v = window.World.current; v.setAloft(true); v.settleAloft(); });
  await page.waitForTimeout(900);
  await shot('31-riding-from-above');
  const door = await page.evaluate(() => {
    const v = window.World.current; v.setAloft(false); v.settleAloft();
    const ids = v.doorways();
    if (!ids.length) return { skipped: true };
    const went = v.goInside(ids[0]);
    return { went, riding: v.riding(), inside: !!v.inside() };
  });
  if (door.skipped) console.log('skip going through a door: no building with a room stands here');
  else check('going through a door gets you down', door.went && !door.riding && door.inside, JSON.stringify(door));
}

check('no errors on the pages', errors.length === 0, errors.slice(0, 3).join(' | '));
console.log(`\nphotographs in ${OUT}`);
await browser.close();
server.close();
if (failed) { console.log(`${failed} check(s) failed`); process.exit(1); }
console.log('all vehicle checks pass');
