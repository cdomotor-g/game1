#!/usr/bin/env node
/*
 * The middle castle played in the running 3D game with no browser (page.cjs), through the page's own keys (P-121):
 * up the path, over the bridge, in at a door, a find, the lord, the riddle, down the secret stair, the beacon, and out.
 *
 *   xvfb-run -a node tools/nobrowser/castle-proof.cjs <folder> [part:walk|rooms|play|off] [w:1280x800] [town:<place id>] [hour:night]
 *
 * walk: from the path through the gate, the great hall and back out, on the W key alone, and the walls keep you out.
 * rooms: a picture of every room. play: the finds, the quests and the ways that open. off: ?castle=off, no castle. The page is opened as a player has it.
 * It fails when the castle does not come, a door does not let you through, a thing is not offered, or a move does not show.
 */
const { open } = require('./page.cjs'), fs = require('fs'), path = require('path');
const out = process.argv[2] || '/tmp/castle-proof', args = process.argv.slice(3), opt = (k, d) => { const a = args.find((x) => x.startsWith(`${k}:`)); return a ? a.slice(k.length + 1) : d; };
const part = opt('part', 'walk'), [w, h] = opt('w', '1280x800').split('x').map(Number), town = opt('town', ''), night = opt('hour', '') === 'night'; fs.mkdirSync(out, { recursive: true });
let bad = 0; const check = (n, ok, x) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${n}${x !== undefined ? ` - ${x}` : ''}`); if (!ok) bad++; };
/* a room of data/castle.json, where to stand in it and what to look at, in the castle's own metres */
const VIEWS = {
  court: [[3.5, 0, 9.5], [-2.5, 4, -8]], hall: [[0, 0, -7.4], [2.5, 1.9, -13]], chair: [[6.4, 0, -9], [8, 1.9, -11.2]], chapel: [[-11.2, 0, -3.9], [-12.4, 1.6, 6]], kitchen: [[9.3, 0, 5], [14, 1.3, -1.5]],
  armoury: [[14.8, 0, 14.6], [9.8, 1.2, 10]], library: [[-9.8, 4, 5.2], [-13.4, 5.6, -2]], chamber: [[9.4, 4, 5], [14, 5.2, -3]], cellar: [[9.6, -4, 4.6], [13, -2.8, -4]], dungeon: [[14.6, -4, 14], [11, -2.9, 9.5]],
  secret: null, vault: [[2.4, -4, -8], [-1.5, -3, -13]], passage: null, tower: null, wall: null, towertop: [[15.2, 22, -14.6], [-10, 2, 22]],
};
(async () => {
  const p = await open(`?seed=7${part === 'off' ? '&castle=off' : '&heroes=1'}&stand=castle${night ? '&hour=night' : ''}${town ? `&place=${town}` : ''}`, { w, h, store: { 'game1.world.tutorial': '{"on":false}', 'game1.world.detail': 'normal', 'game1.world.weather': 'clear' } });
  const W = p.W, cur = () => W.World.current, $ = (s) => W.document.querySelector(s), press = (k) => { W.dispatchEvent(new W.KeyboardEvent('keydown', { key: k, bubbles: true })); W.dispatchEvent(new W.KeyboardEvent('keyup', { key: k, bubbles: true })); };
  if (args.includes('why')) W.addEventListener('error', (e) => console.log('ERR', e.message, e.error && e.error.stack));
  for (let k = 0; k < 60 && !cur(); k++) await p.pump(1, 100);
  for (let k = 0; k < 20; k++) { if (cur().skipDice) cur().skipDice(); await p.pump(1, 40); }
  if ($('#p-close')) $('#p-close').click();
  const V = cur(), you = V.you, still = (n) => p.png(path.join(out, `${n}.png`)), end = () => { if (p.errs.length) { bad++; console.log('page errors:', p.errs.slice(0, 5)); } console.log(bad ? `${bad} bad` : 'all good'); process.exit(bad ? 1 : 0); };
  if (part === 'off') { await p.pump(20, 40); check('switched off, there is no castle beside the village', !V.castle() && !V.castleAt()); check('and the table is set without it', !V.table().castle); still('off'); end(); }
  for (let k = 0; k < 200 && !(V.castle() && V.castle().outside); k++) await p.pump(1, 60);
  const C = V.castle(), A = V.castleAt(); check('the castle stands beside the village', !!C && C.outside && !!A, A && `hex ${A.k}, ${Math.hypot(A.x, A.z).toFixed(0)} m from the middle`); if (!C) end();
  await p.pump(60, 60); check('and you are stood on the path before it', Math.hypot(V.you.x - A.x, V.you.z - A.z) < 50);
  for (let k = 0; k < 400 && !C.ready; k++) await p.pump(1, 60);
  check('and its rooms come when you are near', C.ready, JSON.stringify(C.state()));
  const M = C.matrix.clone(), out3 = (x, z) => new W.THREE.Vector3(x, 0, z).applyMatrix4(M), here = () => new W.THREE.Vector3(you.x, 0, you.z).applyMatrix4(M.clone().invert());
  const hold = async (n = 6) => { for (let k = 0; k < n; k++) { you.keys.clear(); await p.pump(1, 45); } };
  const face = (tx, tz) => { const b = out3(tx, tz); you.yaw = Math.atan2(b.x - you.x, b.z - you.z); }, on = () => C.state().at;
  /** W held towards a point of the castle's metres until you are there, or have been at it `most` frames */
  const go = async (tx, tz, near = 0.35, most = 160) => { let was = null, stuck = 0; for (let k = 0; k < most; k++) { const q = here(); if (Math.hypot(q.x - tx, q.z - tz) < near) break; face(tx, tz); you.keys.add('w'); await p.pump(1, 40); const r = here(); stuck = was && Math.hypot(r.x - was.x, r.z - was.z) < 0.005 ? stuck + 1 : 0; was = r; if (stuck > 6) break; } you.keys.clear(); return here(); };
  const at = (room, a, b) => V.castleGo(room === 'chair' ? 'hall' : room, a, b);
  const walker = C.walker, zones = walker.zones;
  /** The middle of a room's own zone, and a look down its length */
  const anyView = (room) => { const z = zones.filter((q) => q.room === room).sort((a, b) => (b.rect ? (b.rect[1] - b.rect[0]) * (b.rect[3] - b.rect[2]) : 9) - (a.rect ? (a.rect[1] - a.rect[0]) * (a.rect[3] - a.rect[2]) : 9))[0]; if (!z) return null; const r = z.rect || [z.circle[0] - 1, z.circle[0] + 1, z.circle[1] - 1, z.circle[1] + 1], long = r[1] - r[0] > r[3] - r[2], cx = (r[0] + r[1]) / 2, cz = (r[2] + r[3]) / 2, y = z.slope ? (z.slope[2] + z.slope[4]) / 2 : z.y; return [[long ? r[0] + 0.5 : cx, z.slope ? z.slope[2] : y, long ? cz : r[2] + 0.5], [long ? r[1] : cx, y + 1.4, long ? cz : r[3]]]; };

  if (part === 'walk') {
    const q = out3(0, 44); you.x = q.x; you.z = q.z; face(0, 0); you.pitch = 0.1; await hold(); still('1-the-path');
    await go(0, 29); check('W up the path and on to the bridge', on() && on().room === 'bridge', JSON.stringify(on())); still('2-the-bridge');
    await go(0, 16); await go(1.6, 9.5); check('through the gate into the courtyard', on() && on().room === 'court', JSON.stringify(on())); face(-1, -8); you.pitch = 0.12; await hold(); still('3-the-courtyard');
    const d = C.walker.zones && W.GameData.raw.castle.doors.find((x) => x.id.includes('hall') || (x.outAt[2] < -5 && Math.abs(x.outAt[0]) < 3)), r = d.out, dx = (r[0] + r[1]) / 2, dz = (r[2] + r[3]) / 2;
    await go(4, 5); await go(4, -2); await go(dx, dz + 2); await go(dx, dz - 3.2, 0.3); check('in at the door of the great hall', !!V.hall() && on() && !on().out && on().room === 'hall', JSON.stringify(on())); await hold(); still('4-the-hall');
    const i = d.inside, ix = (i[0] + i[1]) / 2, iz = (i[2] + i[3]) / 2; await go(ix, iz - 1.6); await go(ix, iz + 3.4, 0.3); check('and out again into the courtyard', !V.hall() && on() && on().out, JSON.stringify(on()));
    await go(4, -2); await go(4, 7); await go(0, 14); await go(0, 17); await go(0, 36, 1); check('and back over the bridge to the path', !V.inKeep() && !on(), JSON.stringify(here())); await hold(); still('5-out');
    /* its walls: walked at from all round */
    let deep = 99; for (let k = 0; k < 16; k++) { const g = (k * Math.PI) / 8 + 0.2, a = out3(Math.sin(g) * 38, Math.cos(g) * 38); you.x = a.x; you.z = a.z; await p.pump(1, 40); const e = await go(0, 0, 1, 60); if (!on()) deep = Math.min(deep, Math.max(Math.abs(e.x), Math.abs(e.z))); else { const b = out3(0, 40); you.x = b.x; you.z = b.z; await p.pump(1, 40); } }
    check('you cannot walk in through the ditch or a wall', deep > 24, `closest ${deep.toFixed(1)} m from its middle`);
    end();
  }
  if (part === 'rooms') {
    const P2 = W.GameData.raw.components.world.castle.people, folk = new Set(); C.scene.traverse((o) => { for (const k of ['lord', 'cook']) if (o.userData && o.userData.rooms === P2[k].rooms) folk.add(k); });   // the built ones
    if (W.Crews && W.Crews.on()) for (const d of W.Crews.state()) for (const q of d.who) if (/folk-(lord|cook)$/.test(q)) folk.add(q);   // the sculpted ones (docs/js/crews.js)
    check('the lord and the cook are in', folk.size === 2, [...folk].join(' '));
    const only = opt('only', '').split(',').filter(Boolean);
    for (const [k, v] of Object.entries(VIEWS)) { if (only.length && !only.includes(k)) continue; const q = v || anyView(k); if (/library|secret|vault|passage/.test(k)) C.sync({ bookcase: k !== 'library', tun: k !== 'library', find: {}, searched: [] }); const ok = q && at(k, ...q); check(`into ${k}`, !!ok, q && JSON.stringify(q)); if (!ok) continue; await hold(k === 'vault' ? 14 : 8); still(k); }
    end();
  }
  /* play */
  const K = W.Keep, t = V.table(), me = V.seat(), v = () => K.view(t, me), prompt = () => $('#prompt').textContent, say = () => $('#toast').textContent, sheet = () => ($('#panel').style.display === 'block' ? $('#panel').textContent : '');
  const spots = W.GameData.raw.castle.spots, close = () => { if ($('#panel').style.display === 'block') $('#p-close').click(); };
  /** Stand where you may within reach of a spot, looking at it, and let the page offer it */
  const by = async (id) => {
    close(); const s = spots.find((x) => x.id === id), r = W.GameData.raw.castle.rooms.find((x) => x.id === s.room);
    for (const d of [1.2, 0.9, 1.5, 1.8, 0.6, 2]) for (let k = 0; k < 16; k++) { const g = (k * Math.PI) / 8, x = s.at[0] + Math.sin(g) * d, z = s.at[2] + Math.cos(g) * d; if (!V.castleGo(s.room, [x, r.floor === undefined ? s.at[1] - 1 : r.floor, z], s.at)) continue; if (C.state().at.room !== s.room) continue; V.camera.updateMatrixWorld(); await hold(2); const o = V.inReach(); if (o && o.id === id) { await hold(6); return true; } }
    return false;
  };
  const ring = K.hiding(t, me, 'ring'), coin = () => t.seats[me].town.coin;
  check('a suit of armour is offered', await by(ring), prompt()); press('e'); await hold(3);
  check('and the lord\'s ring is in it', v().carry.includes('ring'), sheet() || say()); close(); await hold(4); still('a-the-ring');
  check('the lord is offered', await by('chair'), prompt()); press('e'); await hold(3); check('and has something to say', /lord of the castle/i.test(sheet())); still('b-the-lord');
  const c0 = coin(), give = $('#panel [data-castle="give"]'); check('the ring can be handed over', !!give); if (give) give.click(); await hold(2); check('and is paid for', coin() > c0 && v().given.ring, `${c0} to ${coin()}`); close();
  await by('chair'); press('e'); await hold(2); const ask = $('#panel [data-castle="ask"]'); check('a task can be asked for', !!ask && !ask.disabled); if (ask) ask.click(); await hold(3); check('and comes on the quest sheet', t.seats[me].quests.offers.some((o) => o.how === 'castle')); still('c-a-task'); press('escape');
  check('the fire is offered', await by('hearth'), prompt()); press('e'); await hold(2); check('and lights a torch', v().torch, say());
  check('the last cell is offered', await by('noise'), prompt()); press('e'); await hold(4); check('and the noise is found out', v().noise, sheet() || say()); close(); await hold(3); still('d-the-kittens');
  check('the steward\'s book is offered', await by('book'), prompt()); press('e'); await hold(2); const bs = [...W.document.querySelectorAll('#panel [data-castle="riddle"]')], right = W.GameData.raw.castle.riddles.find((r) => r.ask === v().riddle.ask).answer; check('with three answers', bs.length === 3, bs.map((b) => b.textContent).join(' / ')); still('e-the-riddle');
  const b = bs.find((x) => x.textContent === right); if (b) b.click(); await hold(2); close(); check('the right one opens the bookcase', v().bookcase); at('library', [-13.2, 4, 3.4], [-15.4, 5.4, 1.2]); await hold(30); still('f-the-bookcase');
  at('library', [-13.4, 4, 1.5], [-15, 5.2, 1.5]); await go(-16.6, 1.5, 0.3, 80); check('and you walk in behind it', on() && on().room === 'secret', JSON.stringify(on())); await hold(); still('g-the-secret-stair');
  check('the strongbox is offered', await by('strongbox'), prompt()); const c1 = coin(); press('e'); await hold(30); check('and pays, with a piece of the map', coin() > c1 && /map/.test(sheet()), sheet()); close(); await hold(2); still('h-the-strongbox');
  check('the back of the barrel is offered', await by('tun_back'), prompt()); press('e'); await hold(30); check('and it opens', v().tun); still('i-the-barrel');
  check('a ladder is climbed', at('cellar', [10.7, -4, 4.4], [10.7, -2, 6]) && V.castleClimb('ladder-cellar') && on().room === 'kitchen', JSON.stringify(on()));
  check('the hatch leads out on the tower', at('tower', ...((q) => [q[0], q[1]])(anyView('tower'))) && V.castleClimb('hatch') && on().room === 'towertop' && !V.hall(), JSON.stringify(on()));
  check('the beacon is offered', await by('beacon'), prompt()); press('e'); await hold(4); check('waiting brings the dark', v().dark, say()); await by('beacon'); press('e'); await hold(6); check('and the beacon burns', v().beacon, sheet() || say()); close(); at('towertop', [14.6, 22, -14.6], [17.2, 23.6, -17.2]); await hold(); still('j-the-beacon');
  V.leave(); const q = out3(-14, 46); you.x = q.x; you.z = q.z; you.keys.clear(); await hold(3); V.sky('night'); face(8, -6); you.pitch = 0.16; await hold(); still('k-the-beacon-from-below'); check('out of the castle again', !V.inKeep());
  end();
})();
