#!/usr/bin/env node
/*
 * The Observatory's own room played in the running 3D game with no browser (page.cjs), through the page's own keys:
 * walk in, look about, swing the telescope and dome with a wheel, put your eye to it, step back, walk out.
 *
 *   xvfb-run -a node tools/nobrowser/observatory-proof.cjs <folder> [w:1280x800] [town:<place id>] [off]
 *
 * It fails when the room is not the Observatory's, a thing in reach is not offered, a wall or the telescope lets you
 * through, the telescope does not get to what it was swung to, or stepping back does not give the room back.
 * It opens the page as a player has it, with no switch in the address. `off`: the same building with the switch off, which must be the ordinary furnished room and fetch none of the sky.
 */
const { open } = require('./page.cjs'), fs = require('fs'), path = require('path'), C = require('@napi-rs/canvas');
const out = process.argv[2] || '/tmp/observatory-proof', args = process.argv.slice(3), opt = (k, d) => { const a = args.find((x) => x.startsWith(`${k}:`)); return a ? a.slice(k.length + 1) : d; };
const off = args.includes('off'), [w, h] = opt('w', '1280x800').split('x').map(Number), town = opt('town', ''); fs.mkdirSync(out, { recursive: true });
let bad = 0; const check = (n, ok, x) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${n}${x !== undefined ? ` - ${x}` : ''}`); if (!ok) bad++; };
(async () => {
  const p = await open(`?seed=7&stand=observatory${off ? '&observatory=off' : ''}${town ? `&place=${town}` : ''}`, { w, h, store: { 'game1.world.tutorial': '{"on":false}', 'game1.world.detail': 'normal', 'game1.world.weather': 'clear' } });
  const W = p.W, cur = () => W.World.current, $ = (s) => W.document.querySelector(s), press = (k) => { W.dispatchEvent(new W.KeyboardEvent('keydown', { key: k, bubbles: true })); W.dispatchEvent(new W.KeyboardEvent('keyup', { key: k, bubbles: true })); };
  for (let k = 0; k < 60 && !cur(); k++) await p.pump(1, 100);
  for (let k = 0; k < 20; k++) { if (cur().skipDice) cur().skipDice(); await p.pump(1, 40); }
  if ($('#p-close')) $('#p-close').click();
  const V = cur(), you = V.you, still = (n) => p.png(path.join(out, `${n}.png`));
  for (let k = 0; k < 150; k++) { V.goInside('observatory'); await p.pump(1, 60); if (V.hall() ? V.hall().ready : off && V.inside && V.inside()) break; }
  if (off) { await p.pump(20, 40); check('switched off, the hall is not used', !V.hall()); check('and nothing of the sky was fetched', !W.NightSky && !W.SkyStars && !W.Stargaze); still('off'); console.log(p.errs.slice(0, 3)); process.exit(bad ? 1 : 0); }
  const H = V.hall(); check('through the red door is the Observatory\'s own room', !!H && H.ready && H.state().kind === 'observatory', H && JSON.stringify(H.state())); if (!H) { console.log(p.errs.slice(0, 5)); process.exit(1); }
  const inv = new W.THREE.Matrix4().copy(H.holder.matrix), local = () => new W.THREE.Vector3(you.x, 0, you.z).applyMatrix4(inv.clone().invert());
  /** stand at (x, z) of the room's own metres, looking at (tx, ty, tz) */
  const at = (x, z, tx, ty, tz) => { const a = new W.THREE.Vector3(x, 0, z).applyMatrix4(inv), b = new W.THREE.Vector3(tx, 0, tz).applyMatrix4(inv); you.x = a.x; you.z = a.z; you.yaw = Math.atan2(b.x - a.x, b.z - a.z); you.pitch = Math.atan2(ty - 1.65, Math.hypot(tx - x, tz - z)); };
  if (args.includes('why')) W.addEventListener('error', (e) => console.log('ERR', e.message, e.error && e.error.stack));
  const hold = async (n = 6) => { for (let k = 0; k < n; k++) { you.keys.clear(); await p.pump(1, 45); } };
  const shot = async (n, ...a) => { at(...a); await hold(); still(n); };
  await hold(10); still('1-in-at-the-door');
  await shot('2-telescope', 0.9, 3.2, 0, 2.5, 0); check('at the telescope E is to look through it', /Look through/.test($('#prompt').textContent), $('#prompt').textContent);
  const b = [-3.57, 0.94, 0.63]; await shot('3-desk', -1.9, 1.6, ...b); check('at the desk E is the logbook', /logbook/i.test($('#prompt').textContent), $('#prompt').textContent);
  await shot('4-wheels', 1.6, 2.0, 2.85, 1.3, 0.4);
  at(1.75, 1.75, 2.82, 1.28, 1.0); await hold(8); const say = $('#prompt').textContent; check('at a wheel E is to swing the telescope', /Turn the telescope to/.test(say), say);
  const was = H.state(); press('e'); let top = 0; const t0 = Date.now(); for (let k = 0; k < 3000; k++) { await p.pump(1, 1); const s = H.state(); top = Math.max(top, Math.abs(s.az - s.dome) > 180 ? 360 - Math.abs(s.az - s.dome) : Math.abs(s.az - s.dome)); if (k > 10 && !s.moving) break; }
  const now = H.state(); check('and it swings there, the dome after it', now.target !== was.target && !now.moving && Math.abs(now.az - was.az) + Math.abs(now.alt - was.alt) > 2, `${was.target} to ${now.target} in ${((Date.now() - t0) / 1000).toFixed(1)} s, the dome at most ${top.toFixed(0)} deg behind`);
  const a = now.alt * Math.PI / 180, z = (now.dome - now.north) * Math.PI / 180, d = [Math.sin(z) * Math.cos(a), Math.sin(a), -Math.cos(z) * Math.cos(a)], back = Math.hypot(d[0], d[2]);
  await shot('5-the-slit', -d[0] / back * 3.6, -d[2] / back * 3.6, d[0] * 4, 3.2 + d[1] * 4, d[2] * 4);
  /* walls */
  const push = (x, z, dx, dz) => { let q = { x, z }; for (let k = 0; k < 400; k++) q = H.walk(q, { x: q.x + dx * 0.05, z: q.z + dz * 0.05 }); return q; };
  let far = 0, close = 9; for (let k = 0; k < 24; k++) { const g = k * Math.PI / 12, q = push(Math.sin(g) * 2.75, Math.cos(g) * 2.75, Math.sin(g), Math.cos(g)); if (!q.exit) far = Math.max(far, Math.hypot(q.x, q.z)); const i = push(Math.sin(g) * 2.75, Math.cos(g) * 2.75, -Math.sin(g), -Math.cos(g)); close = Math.min(close, Math.hypot(i.x, i.z)); }
  check('you cannot walk through the wall or the telescope', far < 4.2 && close > 1.5, `out to ${far.toFixed(2)} m, in to ${close.toFixed(2)} m`);
  check('and the red door lets you out', push(0, 3, 0, 1).exit);
  /* the eye */
  at(0.9, 3.2, 0, 2.5, 0); await hold(); press('e'); await p.pump(12, 60); const g = $('.gaze'); check('E puts your eye to it, over the whole screen', !!g && H.state().gazing); const cv = g && g.querySelector('canvas'); if (cv && cv.__cv) fs.writeFileSync(path.join(out, '6-eye.png'), cv.__cv.toBuffer('image/png'));
  const yaw = you.yaw; W.dispatchEvent(new W.KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true })); await p.pump(12, 60); W.dispatchEvent(new W.KeyboardEvent('keyup', { key: 'ArrowLeft', bubbles: true })); await p.pump(4, 40); check('the arrow keys turn the telescope and not you', you.yaw === yaw);
  const e = [...W.document.querySelectorAll('.gaze button')].find((x) => /Step back/.test(x.textContent + (x.title || '') + (x.getAttribute('aria-label') || ''))); check('there is a way back', !!e); if (e) e.click(); await p.pump(8, 60);
  check('and stepping back gives the room back', !$('.gaze') && !H.state().gazing && !!V.hall(), JSON.stringify(H.state()));
  at(0, 5.9, 0, 1.6, 9); for (let k = 0; k < 60 && V.hall(); k++) { you.keys.add('w'); await p.pump(1, 40); } you.keys.clear(); check('and the red door leads out to the town', !V.hall());
  if (p.errs.length) { bad++; console.log('page errors:', p.errs.slice(0, 5)); } console.log(bad ? `${bad} bad` : 'all good'); process.exit(bad ? 1 : 0);
})();
