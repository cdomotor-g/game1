#!/usr/bin/env node
/*
 * Flying an airship in the running 3D game with no browser (page.cjs), through the page's own button: cast off, the
 * country from the helm, over the rail and from outside, and the mast at the other end.
 *
 *   xvfb-run -a node tools/nobrowser/fly-proof.cjs <folder> [card] [home] [film] [seed] [p:place] [r:route] [hand|mate]
 *
 * `card` pilgrims-patience or sweep-of-vossgard; `home` flies it back; `film` keeps every frame as frames/00001.png for ffmpeg.
 * `hand` flies it on the page's own keys and buttons with nobody helping, `mate` the same with the mate holding the height.
 * It fails when the ship never flies, jumps, or never moors. Look at every picture.
 */
const { open } = require('./page.cjs'), fs = require('fs'), path = require('path');
const out = process.argv[2] || path.join(__dirname, '../../docs/world/proofs/fly'), args = process.argv.slice(3);
const card = args.find((a) => /-/.test(a)) || 'pilgrims-patience', home = args.includes('home'), film = args.includes('film'), hand = args.find((a) => a === 'hand' || a === 'mate'), route = args.find((a) => /^r:/.test(a)), seed = args.find((a) => /^\d+$/.test(a)) || '6', where = args.find((a) => /^p:/.test(a)), FPS = 24;
fs.mkdirSync(path.join(out, 'frames'), { recursive: true });
let bad = 0; const check = (n, ok, x) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${n}${x ? ` - ${x}` : ''}`); if (!ok) bad++; };
(async () => {
  const p = await open(`?seed=${seed}&far=1${where ? `&place=${where.slice(2)}` : ''}`, { w: 1280, h: 720, store: { 'game1.world.tutorial': '{"on":false}', 'game1.world.detail': 'normal', 'game1.world.weather': 'clear' } });
  const W = p.W, cur = () => W.World.current;
  for (let k = 0; k < 60 && !cur(); k++) await p.pump(1, 100);
  for (let k = 0; k < 40; k++) { if (cur().skipDice) cur().skipDice(); await p.pump(1, 100); }
  const me = cur().table().seats[cur().seat()], own = me.town, places = JSON.parse(fs.readFileSync(path.join(__dirname, '../../data/places.json')));
  const road = route ? places.routes.find((x) => x.id === route.slice(2)) : places.routes.filter((x) => x.between.includes(me.place)).sort((a, b) => Math.abs(a.ground.length - 4) - Math.abs(b.ground.length - 4))[0], far = road.between.find((x) => x !== me.place), n = road.ground.length;
  own.vehicles = ['airship']; own.vehicleCards = { airship: card };
  own.trader = { mode: 'airship', route: road.id, from: home ? far : me.place, to: home ? me.place : far, at: null, legsLeft: 1, plan: [road.ground.map((_, k) => k)], pack: { stock: {}, coin: 0 }, packaging: [], load: {} };
  cur().refresh();
  const worn = () => { const s = cur().airfield() && cur().airfield().ships.find((x) => x.key.startsWith(`${cur().seat()}`)); return s && s.worn; };
  for (let k = 0; k < 300 && !worn(); k++) await p.pump(1, 100);
  await p.pump(10, 100);
  console.log(road.id, 'over', n, 'hexes:', JSON.stringify(road.ground), 'worn', worn(), 'why', W.WorldPage.rideAlongWhy());
  W.WorldPage.rideAlong(); await p.pump(2, 40);
  const dr = cur().driving && cur().driving(); check('the ship is yours to fly', !!dr && dr.air); if (!dr) { console.log(p.errs.slice(0, 5)); process.exit(1); }
  check('its controls are up', !!W.document.querySelector('.helm'));
  const r = dr.run, R = cur().renderer, draw = R.render; let frame = 0, sec = 0, jump = 0, last = null; const log = [];
  /* the views in turn: from the mast outside, then the helm, over the rail, outside, the helm, and outside to moor */
  const plan = [[0, 'outside'], [9, 'helm'], [22, 'over'], [32, 'outside'], [44, 'helm']]; let near = false, view = '', moor = 0;
  if (!hand) dr.setCrew('crew');
  /* the pilot: what a player sees on the strip and the ladder, twice a second, and the keys and the button they would press */
  const down = new Set(), key = (t, k) => W.dispatchEvent(new W.KeyboardEvent(t, { key: k, bubbles: true })), tap = (k) => { key('keydown', k); key('keyup', k); };
  const hold = (k, on) => { if (on !== down.has(k)) { key(on ? 'keydown' : 'keyup', k); if (on) down.add(k); else down.delete(k); } }, press = (id) => W.document.querySelector(`.helm [data-cab="${id}"]`).click();
  let pressed = 0, want = 1; const crews = new Set();
  function pilot() {
    const s = dr.state(), a = Math.atan2(Math.sin(s.mast - s.psi), Math.cos(s.mast - s.psi));
    if (sec < 1) { tap('d'); return; }        // a touch on the wheel takes her over from the crew
    crews.add(s.crew);
    if (s.arrived || s.winch) { for (const k of [...down]) hold(k, false); return; }
    if (s.moored) { if (sec > 6) { press('rope'); pressed++; if (hand === 'hand') press('bag'); } return; }
    if (s.catchable === '' && (s.over < 1 || s.togo < 5)) { press('rope'); pressed++; return; }
    hold('d', a > 0.09); hold('a', a < -0.09);
    const near = s.togo < 60, fast = near ? Math.max(0.9, s.togo * 0.06) : 99, now = r.c.back ? -r.c.engine : r.c.engine;
    want = near ? (s.over > fast + 0.4 ? Math.max(-0.5, now - 0.2) : s.over < fast - 0.3 ? Math.min(0.8, now + 0.1) : now) : 1;
    if (want > now + 0.05) tap('w'); else if (want < now - 0.05) tap('s');
    if (hand === 'hand') { const h = s.togo < 150 ? s.cupM + 5 : sec < 40 ? 34 : 27; hold('q', s.trim > h + 1.5); if (s.trim < h - 6 && s.bags > 0) press('bag'); }
  }
  while (sec < 260 && moor < 3.5) {
    const left = Math.abs(r.T.u - r.u), want = (near = near || (left < 42 && sec > 20)) ? (left < 14 ? 'outside' : left < 30 ? 'over' : 'helm') : plan.filter((x) => x[0] <= sec).pop()[1];
    if (want !== view) { view = want; dr.setView(view); }
    const pic = film || Math.abs(sec % 5 - 2.5) < 0.5 / FPS; R.render = pic ? draw : () => {};
    if (hand && frame % 12 === 0) pilot();
    await p.pump(1, 1000 / FPS); sec += 1 / FPS; frame++;
    const f = cur().driving() ? { x: r.u, z: r.w, y: r.h } : null; if (f && last) jump = Math.max(jump, Math.hypot(f.x - last.x, f.z - last.z, f.y - last.y)); last = f;
    if (film) p.png(path.join(out, 'frames', `${String(frame).padStart(5, '0')}.png`)); else if (pic) p.png(path.join(out, `t${String(Math.round(sec)).padStart(3, '0')}-${view}.png`));
    if (frame % (FPS * 10) === 0) { const s = dr.state(); log.push(`${Math.round(sec)}s ${view} ${left.toFixed(0)}m to go, ${r.h.toFixed(0)}m up, ${(r.v * 3.6).toFixed(0)}km/h`); }
    if (r.arrived) moor += 1 / FPS;
  }
  console.log(log.join('\n')); check('it moored', !!r.arrived, `${sec.toFixed(0)} s, ${JSON.stringify(r.arrived ? r.score() : {})}`); if (hand) check('a hand flew it', pressed >= 2 && !crews.has('crew') && crews.has(hand === 'hand' ? 'me' : 'mate'), `crew: ${[...crews].join(', ')}; bags left ${dr && r.bags !== undefined ? r.bags : '?'}`); check('it never jumps', jump < 1, `${jump.toFixed(2)} m`);
  R.render = draw; await p.pump(60, 50); check('the trip ended', !W.WorldPage.riding());
  if (p.errs.length) { console.log(p.errs.slice(0, 5).map((e) => String(e.stack || e).slice(0, 400))); bad++; }
  console.log(bad ? `${bad} wrong` : 'all right'); process.exit(bad ? 1 : 0);
})();
