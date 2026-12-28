#!/usr/bin/env node
/**
 * A dog of your own (P-124, PROPOSED and switched off; ?dog=on starts or carries on a 3D game with it), checked
 * against data/pet.json, docs/js/pet.js and the places it reaches into (hero.js, battle.js, engine.js, table.js):
 *
 *   - one pup each, taken at home, named, in one of the coats there are; never a computer player
 *   - it barks at a monster met on foot and adds to the running pace for that meeting and no other,
 *     not in a cave, not for a shut den, not at sea
 *   - it adds to a catch made while its hero is at home, and never on top of the town's own dog
 *   - switched off, or at a table set without it, everything plays exactly as it did
 *   - a saved game replays the same, and a game kept from before can take a pup
 *   - in the 3D world it keeps to your side, falls in behind where there is no room, and never jumps about
 *
 *   node tools/check-dog.mjs
 */
import { readFileSync, existsSync, statSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} }, location: { search: '' } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', ...['ui', 'framing', 'data', 'decks', 'engine', 'tableevents', 'clock', 'table', 'digs', 'keep', 'flora', 'botany', 'residency', 'easy', 'hero', 'pet', 'battle', 'arcana', 'atlas', 'voyage', 'campaign', 'quests', 'bots', 'worldgame', 'wildlife'].map((f) => `docs/js/${f}.js`)]) {
  new Function('window', 'document', 'module', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined, undefined);
}
const { GameData: D, Table: T, Heroes: H, Battles: BT, Bots: B, WorldGame: G, Pet } = shim;
const P = D.raw.pet, W = P.words, SW = D.raw.components.world.pet;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

const table = (o = {}) => T.newTable({ seed: 41, heroes: true, dogs: true, seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }], ...o });
const last = (t, i = 0) => t.seats[i].town.log[t.seats[i].town.log.length - 1].text;
const pup = (t, name = 'Biscuit', coat = 'grey', i = 0) => T.act(t, i, { kind: 'hero', do: 'dog', name, coat }).ok;

/* ------------------------------------------------------------ the data */
{
  const models = D.raw.components.animalModel.heroes.models;
  const gone = P.coats.filter((c) => !models[c.hero] || !existsSync(join(ROOT, 'docs/world/models/animals', `${c.hero}.glb`)));
  check('every coat has its body', P.coats.length === 2 && !gone.length, P.coats.map((c) => `${c.name}: ${c.hero}, ${(statSync(join(ROOT, 'docs/world/models/animals', `${c.hero}.glb`)).size / 1e6).toFixed(2)} MB`).join('; '));
  const pics = P.coats.filter((c) => !c.pic || !existsSync(join(ROOT, 'docs/world', c.pic)));
  check('and its picture on the hero\'s sheet', !pics.length, pics.map((c) => c.id).join(', '));
  check('its bark is a voice there is', D.raw.sound.voices.some((v) => v.id === D.raw.sound.pet.voice));
}

/* ------------------------------------------------------------ taking a pup */
{
  const t = table(), h = t.seats[0].hero, coin = t.seats[0].town.coin, spent = t.seats[0].town.effortSpent, kit = JSON.stringify(h.kit), room = H.burdenLeft(h);
  check('no name, no pup', !pup(t, '  <> ') && last(t) === W.noName);
  check('a coat there is not is refused', !pup(t, 'Biscuit', 'green'), last(t));
  check('a pup is taken at home, on the first day, named and in its coat', pup(t, '  Sir   Biscuit <b>', 'red') && h.dog.name === 'Sir Biscuit b' && h.dog.coat === 'red', last(t));
  check('it costs nothing, takes no kit slot and no burden', t.seats[0].town.coin === coin && t.seats[0].town.effortSpent === spent && JSON.stringify(h.kit) === kit && H.burdenLeft(h) === room);
  check('one dog each', !pup(t, 'Two') && h.dog.name === 'Sir Biscuit b', last(t));
  check('a long name is cut, an accented one kept', [...Pet.clean('Bartholomew the Second of Vale')].length <= P.name.max && Pet.clean('Zoë O’Brien') === 'Zoë O’Brien', Pet.clean('Bartholomew the Second of Vale'));
  check('it is not the town\'s livestock', !(t.seats[0].town.stock.dog > 0));
  const away = table(); T.act(away, 0, { kind: 'hero', do: 'go', to: D.raw.places.routes.find((r) => r.between.includes('vale')).between.find((x) => x !== 'vale') });
  check('not away from home', !pup(away) && !away.seats[0].hero.dog, last(away));
  const two = table({ quests: true, seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }, { peopleId: 'dwarf', name: 'Berga', place: 'vale', computer: true }] });
  check('a computer player takes none', !pup(two, 'Rex', 'grey', 1) && !two.seats[1].hero.dog, last(two, 1));
}

/* ------------------------------------------------------------ the bark */
const foeOf = (m, o = {}) => ({ card: m, name: m.name, strength: m.strength, armour: m.armour || 0, pace: m.pace, health: m.health, wounds: 0, lair: null, ...o });
const route = D.raw.places.routes.find((r) => r.between.includes('vale') && r.ground.length > 3);
const onRoad = (t, hex = 1) => { const h = t.seats[0].hero, back = route.between[0] !== 'vale', order = route.ground.map((_, k) => k); if (back) order.reverse(); h.road = { route: route.id, from: 'vale', to: route.between.find((x) => x !== 'vale'), order, next: hex + 1, hex: order[hex] }; h.at = null; return h; };
const quiet = () => {};
{
  const land = D.raw.monsters.monsters.filter((m) => m.pace !== undefined && !m.unique);
  const ran = (dog, o = {}, cave = false) => land.filter((m) => { const t = table(); if (dog) pup(t); const h = onRoad(t); H.meet(t, 0, foeOf(m, o), quiet, cave); return !h.battle; }).length;
  const plain = ran(false), with2 = ran(true);
  check('a barked warning lets a hero outrun more of what they meet', with2 > plain, `${plain} of ${land.length} without a dog, ${with2} with one, seed 41's hero`);
  check('not in a cave, where it waits outside', ran(true, {}, true) === ran(false, {}, true));
  let exact = true, one = null;
  for (const m of land) {
    const t = table(); pup(t); const h = onRoad(t), run = H.runningAt(t, 0, route.id, h.road.hex), n0 = t.seats[0].town.log.length;
    H.meet(t, 0, foeOf(m), quiet);
    if (!h.battle !== run + P.warns.adds > (m.pace || 0)) exact = false;
    const said = t.seats[0].town.log.slice(n0).filter((l) => l.text.includes('barks')).length; if (said !== 1 || h.dog.barks !== 1) exact = false;
    if (h.battle && h.battle.site.warned !== P.warns.adds) exact = false;
    if (!one && !h.battle && !(run > (m.pace || 0))) one = `${m.name}: ran at ${run} + ${P.warns.adds} against ${m.pace}`;
  }
  check(`exactly ${P.warns.adds} on the running pace, one bark a meeting`, exact, one || '');
  /* who stands, may still run on that pace while the meeting lasts, and not at the next */
  const m = land.find((x) => { const t = table(); const h = onRoad(t), run = H.runningAt(t, 0, route.id, h.road.hex); return run <= x.pace && run + P.warns.adds > x.pace && x.health > 5; });
  const t = table(); pup(t); const h = onRoad(t); h.answer = 'fight'; H.meet(t, 0, foeOf(m), quiet);
  const was = h.battle && BT.view(t, 0); const got = T.act(t, 0, { kind: 'hero', do: 'flee' });
  check('one who stands and fights may still run on it, while that meeting lasts', !!was && !was.why.flee && got.ok && !h.battle, `${m.name}: ${last(t)}`);
  const u = table(); const g = onRoad(u); g.answer = 'fight'; H.meet(u, 0, foeOf(m), quiet);
  check('and without a dog may not', !!g.battle && !T.act(u, 0, { kind: 'hero', do: 'flee' }).ok && !('warned' in g.battle.site));
  const den = table(); pup(den); const k = onRoad(den); H.meet(den, 0, foeOf(m, { shut: true }), quiet, true);
  check('no bark at a monster shut in its cave', k.dog.barks === 0);
  const sea = table(); pup(sea); const v = onRoad(sea); v.sea = { at: [0, 0] };
  H.meet(sea, 0, foeOf(m), quiet, false, { where: 'off the cape', pace: 9, cost: 1, flee: () => {}, lair: () => {} });
  check('nor from aboard a ship', v.dog.barks === 0);
  const down = table(); pup(down, 'Biscuit'); down.seats[0].hero.fallen = true;
  check('a fallen hero keeps their dog', Pet.dogOf(down, 0).name === 'Biscuit');
}

/* ------------------------------------------------------------ the catch */
{
  const fresh = (seed, own, kept, away) => {
    const t = table({ seed }), town = t.seats[0].town; if (own) pup(t);
    town.buildings.push({ uid: 900, id: 'pasture', name: 'Pasture' }); town.tools.push({ uid: 901, id: 'lasso', size: 'small', wear: 0, max: 99 });
    town.stock.grain = 40; town.effort = 9; if (kept) town.stock.dog = 1; if (away) onRoad(t);
    const kind = D.raw.husbandry.kinds.find((x) => t.wild.vale.kinds[x.id] && t.wild.vale.kinds[x.id].n > 1);
    T.act(t, 0, { kind: 'catch', animal: kind.id });
    return { t, town, c: town.lastCatch, said: (town.log.filter((l) => / against red /.test(l.text)).slice(-1)[0] || {}).text || '' };
  };
  const seeds = Array.from({ length: 200 }, (_, k) => k + 1), run = (...o) => seeds.map((s) => fresh(s, ...o)).filter((x) => x.c);
  const plain = run(), own = run(true), kept = run(false, true), both = run(true, true), away = run(true, false, true), net = (l) => l.map((x) => x.c.net).join(), ok = (l) => l.filter((x) => x.c.ok).length;
  check('at home it adds exactly one to the blue dice of a catch', plain.length > 100 && own.length === plain.length && own.every((x, k) => x.c.net === plain[k].c.net + P.catch.adds), `${ok(plain)} of ${plain.length} held without, ${ok(own)} with; ${own[0].said}`);
  check('the same as the town\'s own dog, and the two together add no more than one', net(kept) === net(own) && net(both) === net(own));
  check('and nothing while its hero is away', net(away) === net(plain));
}

/* ------------------------------------------------------------ switched off */
{
  check('it is off for players until the designer says so, and ?dog=on and ?dog=off choose', SW.live === false && !Pet.on(SW));
  shim.location.search = '?dog=on'; check('?dog=on', Pet.on(SW)); shim.location.search = '?dog=off'; check('?dog=off', !Pet.on({ live: true })); shim.location.search = '';
  const t = table({ dogs: undefined });
  check('a table without dogs refuses the move and keeps no trace', !pup(t) && !('dogs' in t) && !('dog' in t.seats[0].hero) && !/P-124|pup/.test(last(t)), last(t).slice(0, 40));
  check('nor is there one without heroes', !('dogs' in table({ heroes: false })));
}

/* ------------------------------------------------------------ saved games */
{
  /* the table as it stands, less what was said to a move it refused: a kept game holds only the moves that were played
     (nor a road's rails, written out empty the first time anybody asks after them) */
  const stand = (t) => JSON.stringify(t, (k, v) => (k === 'log' && Array.isArray(v) ? v.filter((l) => l.kind !== 'bad') : k === 'rails' && v ? Object.fromEntries(Object.entries(v).filter(([, r]) => r.some((x) => x !== null))) : v));
  /* a game kept from before: seed and moves, a person and a computer player both played by the simulator's hand, out on the road too */
  const to = route.between.find((x) => x !== 'vale');
  const go = (g, t, a) => { const ok = T.act(t, 0, a).ok; if (ok) g.moves.push({ a }); return ok; };
  const night = (g, t) => {
    const r = t.round, done = (s) => (a) => { g.moves.push({ s, a }); };
    t.seats.forEach((_, i) => { if (i && t.round === r && !t.seats[i].done) B.playDay(T, t, i, done(i), { computer: (j) => j > 0, recordFor: done }); });
    for (let n = 0; n < 9 && t.round === r && t.phase === 'actions'; n++) if (!go(g, t, { kind: 'pass' })) break;
  };
  const keep = (seed) => {
    const g = { seed, name: 'Ada', people: 'human', place: 'vale', dayMinutes: 0, bots: G.botsFor('vale', 1, true), heroes: true, household: true, transport: true, freight: true, quests: true, caveQuests: true, moves: [] };
    const t = G.replay(g);
    for (let day = 0; day < 9; day++) { const h = t.seats[0].hero; go(g, t, h.battle ? { kind: 'hero', do: 'fight' } : h.road ? { kind: 'hero', do: 'walk' } : { kind: 'hero', do: 'go', to: h.at === 'vale' ? to : 'vale' }); night(g, t); }
    return { g, was: stand(t), met: t.seats[0].town.log.filter((l) => / \(S\d+ A\d+/.test(l.text)).length, moves: g.moves.length };
  };
  const kept = [3, 7, 12, 19, 25, 41].map(keep), plain = (g) => stand(G.replay(g)), noFlag = (s) => s.replace('"dogs":true,', '').replace(',"dogs":true', '');
  check('games kept without it replay as they were', kept.every((k) => plain(JSON.parse(JSON.stringify(k.g))) === k.was), `${kept.length} games, ${kept.reduce((n, k) => n + k.moves, 0)} moves, ${kept.reduce((n, k) => n + k.met, 0)} meetings`);
  check('and play the same to the last coin when the dogs are switched on for them', kept.every((k) => noFlag(plain({ ...k.g, dogs: true })) === k.was));
  const raw = D.raw.pet; delete D.raw.pet; const bare = kept.every((k) => plain(k.g) === k.was); D.raw.pet = raw;
  check('and with the dog\'s data taken away', bare);
  /* carried on: the pup is taken now, kept as a move, and the game opens again with it */
  let took = 0, barks = 0, same = true;
  for (const k of kept) {
    const g = { ...JSON.parse(JSON.stringify(k.g)), dogs: true }, t = G.replay(g);
    for (let n = 0; n < 40 && !(H.home(t, 0) && !t.seats[0].done && !t.seats[0].hero.fallen); n++) { const h = t.seats[0].hero; go(g, t, h.battle ? { kind: 'hero', do: 'fight' } : h.road ? { kind: 'hero', do: h.road.to === 'vale' ? 'walk' : 'back' } : { kind: 'hero', do: 'go', to: 'vale' }); night(g, t); }
    if (!go(g, t, { kind: 'hero', do: 'dog', name: 'Biscuit', coat: 'red' })) continue;
    took++;
    for (let n = 0; n < 6; n++) { go(g, t, { kind: 'hero', do: t.seats[0].hero.battle ? 'fight' : t.seats[0].hero.road ? 'walk' : 'go', to: t.seats[0].hero.at === 'vale' ? to : 'vale' }); night(g, t); }
    barks += Pet.dogOf(t, 0).barks;
    const again = G.replay(JSON.parse(JSON.stringify(g)));
    if (stand(again) !== stand(t) || Pet.dogOf(again, 0).name !== 'Biscuit') same = false;
  }
  check('a kept game carried on can take a pup, and opens again with it, move for move', took >= 3 && same, `${took} of ${kept.length} heroes came home and took one, and it barked ${barks} times after`);
}

/* ------------------------------------------------------------ at your side in the 3D world */
{
  const m = { exports: {} }; new Function('module', 'exports', readFileSync(join(ROOT, 'docs/world/vendor/three.min.js'), 'utf8'))(m, m.exports);
  const THREE = m.exports.Scene ? m.exports : globalThis.THREE, scene = new THREE.Scene(), K = P.heel, H0 = (x, z) => 0.2 * Math.sin(x * 0.1) + 0.1 * z * 0.05;
  const dog = Pet.heel(THREE, scene, { name: 'Biscuit', coat: 'grey', kit: D.raw.components.animalModel });
  const you = { x: 0, z: 0, yaw: 0, speed: 0 }, dt = 1 / 60, v = D.raw.components.world.walkSpeed;
  let far = 0, jump = 0, under = 0, wall = null, seen = 0, frames = 0, still = 0;
  const step = (go, turn, waits = false) => { you.yaw += turn * dt; you.speed = go ? v : 0; you.x += Math.sin(you.yaw) * you.speed * dt; you.z += Math.cos(you.yaw) * you.speed * dt; const a = dog.state(); dog.update(dt, you, { H: H0, waits, clear: wall }); const b = dog.state(); if (a.visible) jump = Math.max(jump, Math.hypot(a.x - b.x, a.z - b.z)); if (Math.abs(dog.group.position.y - H0(b.x, b.z)) > 1e-6) under++; return Math.hypot(b.x - you.x, b.z - you.z); };
  dog.update(dt, you, { H: H0 }); jump = 0;
  for (let k = 0; k < 60 * 40; k++) { const d = step(k % 900 < 700, k % 600 < 120 ? 1.2 : 0); if (k > 120) { far = Math.max(far, d); frames++; const b = dog.state(), off = Math.atan2(b.x - you.x, b.z - you.z) - you.yaw; if (Math.abs(Math.atan2(Math.sin(off), Math.cos(off))) < 1) seen++; } }
  check('it keeps up with you, over the ground, without a jump', far < 7 && jump < K.topMps * dt + 1e-6 && !under, `never more than ${far.toFixed(1)} m off at ${v} m a second, ${Math.round((100 * seen) / frames)}% of the time where you can see it`);
  for (let k = 0; k < 180; k++) { step(false, 0); if (k > 150 && dog.state().speed > 0) still++; }
  check('it stands when you stand', still === 0);
  wall = (a, b) => { const off = Math.atan2(b.x - a.x, b.z - a.z) - a.yaw; return Math.abs(Math.atan2(Math.sin(off), Math.cos(off))) > 2; };
  for (let k = 0; k < 240; k++) step(true, 0);
  const s = dog.state(), behind = Math.sin(you.yaw) * (s.x - you.x) + Math.cos(you.yaw) * (s.z - you.z);
  check('with no room beside you it falls in behind', s.blocked && behind < -1, `${(-behind).toFixed(1)} m behind`);
  wall = null; const at = dog.state(); for (let k = 0; k < 120; k++) step(true, 0, true); const now = dog.state();
  check('at a door it waits where it is', Math.hypot(at.x - now.x, at.z - now.z) < 0.5);
  dog.update(dt, null, { H: H0 }); check('and with nobody to follow it is not there', !dog.state().visible);
  dog.gone(); check('nothing of it is left behind', !scene.children.length);
}

console.log(failed ? `\n${failed} FAILED` : '\nthe dog holds');
process.exit(failed ? 1 : 0);
