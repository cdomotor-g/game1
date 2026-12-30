#!/usr/bin/env node
/*
 * Sailing one of the ships in the running 3D game with no browser (page.cjs), through the page's own button: out from
 * the landing, from the helm and from outside, and in beside the planks at the other end.
 *
 *   xvfb-run -a node tools/nobrowser/sail-proof.cjs <folder> [card] [easy] [home] [hand] [film] [seed] [p:place] [r:route] [tall] [rove]
 *
 * `card` saltreach-pride, ember-coast-trader, red-lantern, carrion-queen or gullwing (`rove` opens the page with ?rove=on, for one whose `live` is still false); `easy` takes her from easy mode's own card
 * instead of an ordinary game; `home` sails her back; `hand` sails her on the page's own keys with nobody helping, or the
 * crew do; `film` keeps every frame as frames/00001.png for ffmpeg; without it a picture every five seconds.
 * It fails when she never wears her model, jumps, never comes in or the page throws. Look at every picture.
 */
const { open } = require('./page.cjs'), fs = require('fs'), path = require('path');
const out = process.argv[2] || path.join(__dirname, '../../docs/world/proofs/sail'), args = process.argv.slice(3), has = (x) => args.includes(x);
const CARDS = Object.keys(JSON.parse(fs.readFileSync(path.join(__dirname, '../../data/components.json'), 'utf8')).world.rove.kinds.sail.ships), card = args.find((a) => CARDS.includes(a)) || 'saltreach-pride', easy = has('easy'), home = has('home'), hand = has('hand'), film = has('film'), tall = has('tall'), pick = (k) => { const a = args.find((x) => x.startsWith(`${k}:`)); return a && a.slice(2); }, seed = args.find((a) => /^\d+$/.test(a)) || '6', FPS = 24;
fs.mkdirSync(path.join(out, 'frames'), { recursive: true });
let bad = 0; const check = (n, ok, x) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${n}${x ? ` - ${x}` : ''}`); if (!ok) bad++; };
(async () => {
  const p = await open(easy ? `?easy=on${has('rove') ? '&rove=on' : ''}` : `?${has('rove') ? 'rove=on&' : ''}seed=${seed}&far=1&place=${pick('p') || 'harbour'}`, { w: tall ? 430 : 1280, h: tall ? 860 : 720, touch: tall, store: { 'game1.world.tutorial': '{"on":false}', 'game1.world.detail': 'normal', 'game1.world.weather': 'clear' } });
  const W = p.W, cur = () => W.World.current, $ = (q) => W.document.querySelector(q);
  if (easy) { await p.pump(3, 100); const b = [...W.document.querySelectorAll('button')].find((x) => /easy mode/i.test(x.textContent)); check('easy mode is on the front page', !!b); b.click(); }
  for (let k = 0; k < 80 && !cur(); k++) await p.pump(1, 100);
  for (let k = 0; k < 40; k++) { if (cur().skipDice) cur().skipDice(); await p.pump(1, 100); }
  const t = cur().table(), me = t.seats[cur().seat()], own = me.town, places = JSON.parse(fs.readFileSync(path.join(__dirname, '../../data/places.json')));
  if (easy) {
    check('she is one of easy mode\'s vehicles', !!W.Easy.entry(card)); const press = async (what, id) => { const b = $(`[data-ez="${what}"]${id ? `[data-id="${id}"]` : ''}`); check(`the page has its button: ${what} ${id || ''}`, !!b); if (b) b.click(); await p.pump(4, 60); };
    await press('vehicles'); p.png(path.join(out, 'easy-list.png')); await press('pick', card); await press('job', W.Easy.entry(card).jobs[home ? 1 : 0].id); if (!(cur().driving && cur().driving())) { if ($('[data-ridealong]')) $('[data-ridealong]').click(); }
  } else {
    const roads = places.routes.filter((x) => x.between.includes(me.place) && x.ground && x.ground.length), road = pick('r') ? places.routes.find((x) => x.id === pick('r')) : roads.sort((a, b) => a.ground.length - b.ground.length)[0], far = road.between.find((x) => x !== me.place), n = road.ground.length;
    own.vehicles = ['ship']; own.vehicleCards = { ship: card };
    own.trader = { mode: 'ship', route: road.id, from: home ? far : me.place, to: home ? me.place : far, at: null, legsLeft: 1, progress: 0, plan: [road.ground.map((_, k) => k)], pack: { stock: {}, coin: 0 }, packaging: [], load: { crate: 4, cloth: 20 } };
    cur().refresh(); await p.pump(20, 100); console.log(road.id, 'over', n, 'hexes, why not:', W.WorldPage.rideAlongWhy());
    W.WorldPage.rideAlong();
  }
  await p.pump(3, 60);
  const dr = cur().driving && cur().driving(); check('she is yours to sail', !!dr && dr.kind === 'sail', dr && dr.kind); if (!dr) { console.log(p.errs.slice(0, 5)); process.exit(1); }
  check('her controls are up', !!$('.rove-sail') && !!$('.rove-trim .best')); const v = () => { let g = null; cur().scene.traverse((o) => { const q = o.userData && o.userData.vehicle; if (q && q.hero === card && q.helm) g = q; }); return g; };
  for (let k = 0; k < 200 && !(v() && v().worn); k++) await p.pump(1, 60); check('she wears her own model', !!(v() && v().worn && v().worn.includes(card)));
  const r = dr.run, R = cur().renderer, draw = R.render; let frame = 0, sec = 0, jump = 0, last = null, view = '', after = 0, shot = 0;
  check('she has her own numbers', r.K.halfLongM === W.Rove.kitOf(W.GameData.raw.components.world.rove, 'sail', card).halfLongM);
  if (!hand) dr.setCrew('crew');
  /* the player: reads the line of advice and the green band twice a second, and presses the page's own keys */
  const down = new Set(), key = (type, k) => W.dispatchEvent(new W.KeyboardEvent(type, { key: k, bubbles: true })), tap = (k) => { key('keydown', k); key('keyup', k); };
  const hold = (k, on) => { if (on !== down.has(k)) { key(on ? 'keydown' : 'keyup', k); if (on) down.add(k); else down.delete(k); } };
  function player() {
    if (r.arrived) { hold('a', false); hold('d', false); return; }
    const near = r.togo() < 60, to = near ? r.o.target.w : r.mid(r.u + 22), e = Math.atan2(to - r.w, near ? Math.max(14, r.togo()) : 24) - r.psi - r.turn * 1.5;
    hold('d', e > 0.07); hold('a', e < -0.07);
    const say = W.Rove.advice(r), want = say === 'back' ? -0.6 : say === 'stopHere' ? 0 : r.togo() < 10 ? (r.v > 1 ? -0.4 : 0.2) : r.togo() < 30 ? (r.v > 1.8 ? 0 : 0.4) : 1;
    if (want > r.c.cloth + 0.15) tap('w'); else if (want < r.c.cloth - 0.15) tap('s'); if (r.s.best > r.c.trim + 0.08) tap('ArrowUp'); else if (r.s.best < r.c.trim - 0.08) tap('ArrowDown');
  }
  const plan = [[0, 'outside'], [9, 'seat'], [24, 'outside'], [38, 'seat']], seen = {};
  while (sec < 420 && after < 3) {
    const want = r.togo() < 22 ? 'outside' : plan.filter((x) => x[0] <= sec).pop()[1]; if (want !== view) { view = want; dr.setView(view); }
    const pic = film ? true : sec % 5 < 1 / FPS; R.render = pic ? draw : () => {};
    if (hand && frame % 12 === 0) player();
    await p.pump(1, 1000 / FPS); sec += 1 / FPS; frame++;
    if (last !== null && Math.hypot(r.u - last[0], r.w - last[1]) > 1.2) jump++; last = [r.u, r.w];
    if (pic) p.png(path.join(out, 'frames', `${String(film ? frame : ++shot).padStart(5, '0')}.png`));
    if (r.arrived) after += 1 / FPS;
    if (frame % 240 === 0) console.log(`${sec.toFixed(0)} s: u ${r.u.toFixed(0)} w ${r.w.toFixed(1)} v ${r.v.toFixed(1)} psi ${r.psi.toFixed(2)} fit ${r.s.fit.toFixed(2)} trim ${r.c.trim.toFixed(2)}/${r.s.best.toFixed(2)} "${W.Rove.advice(r)}"`);
    if (easy && !cur().driving()) break;
  }
  R.render = draw; for (const k of [...down]) hold(k, false);
  check('she comes in', r.arrived, `${sec.toFixed(0)} s, ${JSON.stringify(r.score())}`); check('she never jumps', !jump, `${jump}`); check('the page throws nothing', !p.errs.length, p.errs.slice(0, 3).join(' | '));
  await p.pump(30, 60); const said = easy ? '' : W.document.getElementById('night').textContent.replace(/\s+/g, ' ').trim(); check('the page says she is in, by her name', easy || (/the [A-Z]/.test(said) && !/[{}]/.test(said)), said.slice(0, 120)); p.png(path.join(out, 'after.png')); console.log(bad ? `${bad} wrong` : 'all right'); process.exit(bad ? 1 : 0);
})();
