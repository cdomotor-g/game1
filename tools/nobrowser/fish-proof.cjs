#!/usr/bin/env node
/*
 * A day out in the town's fishing boat, in the running 3D game with no browser (page.cjs), through the page's own
 * button and played by hand: the keys and buttons a player presses, a little late and a little early.
 *
 *   xvfb-run -a node tools/nobrowser/fish-proof.cjs <folder> [film] [seed] [p:place] [slip:0.15] [g:net,rod,net] [w:390x844]
 *
 * `film` keeps every frame as frames/00001.png for ffmpeg, with the page's controls drawn over (a page with no browser lays
 * no flat panels out, so they are drawn again here from what the page's own panel says). It fails when the boat never puts
 * out, a cast does not reach the table, the baskets on the page and at the table differ, or the day does not end ashore.
 */
const { open } = require('./page.cjs'), fs = require('fs'), path = require('path'), C = require('@napi-rs/canvas');
const out = process.argv[2] || path.join(__dirname, '../../docs/world/proofs/fish'), args = process.argv.slice(3), opt = (k, d) => { const a = args.find((x) => x.startsWith(`${k}:`)); return a ? a.slice(k.length + 1) : d; };
const film = args.includes('film'), seed = args.find((a) => /^\d+$/.test(a)) || 7, place = opt('p', 'venice'), slip = +opt('slip', 0.15), gears = opt('g', 'net,rod,net').split(','), [w, h] = opt('w', '390x844').split('x').map(Number), FPS = 24;
fs.mkdirSync(path.join(out, 'frames'), { recursive: true });
let bad = 0; const check = (n, ok, x) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${n}${x !== undefined ? ` - ${x}` : ''}`); if (!ok) bad++; };
let q = 11; const rnd = () => { q = (q * 16807) % 2147483647; return q / 2147483647; }, off = () => (rnd() + rnd() - 1) * 1.6 * slip;
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a)), clamp = (x, a, b) => Math.max(a, Math.min(b, x));

/** The page's controls, drawn again over a picture of the world: the words, pips, bars and buttons are read off the page. */
function controls(g, W, stick) {
  const $ = (s) => W.document.querySelector(`.tackle ${s}`), txt = (s) => (($(s) || {}).textContent || '').trim(), r = 70, cx = w / 2, cy = h - 16 - r, INK = '#2b2118';
  const plate = (x, y, a, b, k, fill) => { g.beginPath(); g.roundRect(x, y, a, b, k); g.fillStyle = fill || 'rgba(255,250,240,.94)'; g.fill(); g.lineWidth = 2; g.strokeStyle = '#fff'; g.stroke(); };
  const word = (s, x, y, size, col, al, wide) => { g.fillStyle = col || INK; g.textAlign = al || 'center'; g.textBaseline = 'middle'; let z = size; do { g.font = `bold ${z}px sans-serif`; z -= 0.5; } while (wide && g.measureText(s).width > wide && z > 7); g.fillText(s, x, y); };
  const dot = (x, y, k, f) => { g.beginPath(); g.arc(x, y, k, 0, 7); g.fillStyle = f; g.fill(); };
  /* the top card */
  plate(12, 12, w - 24, 74, 18); word(txt('.casts b'), 26, 34, 14, INK, 'left'); const x0 = 32 + g.measureText(txt('.casts b')).width;
  [...W.document.querySelectorAll('.tackle .casts i')].forEach((p, k) => { const x = x0 + 8 + k * 18, c = p.className; dot(x, 34, 6.5, /clean/.test(c) ? '#4fa35a' : /fair/.test(c) ? '#d9b04a' : /gone/.test(c) ? '#e8dfd0' : '#39a08a'); g.lineWidth = 1.5; g.strokeStyle = '#8a7a62'; g.stroke(); });
  if (txt('.far span')) { g.save(); g.translate(cx + 2, 34); g.rotate((parseFloat((/rotate\(([-\d.]+)/.exec($('.bear').style.transform) || [0, 0])[1]) * Math.PI) / 180); g.beginPath(); g.moveTo(0, -9); g.lineTo(7, 8); g.lineTo(0, 4); g.lineTo(-7, 8); g.closePath(); g.fillStyle = INK; g.fill(); g.restore(); word(txt('.far span'), cx + 16, 34, 14, INK, 'left'); }
  g.save(); g.translate(w - 66, 24); g.fillStyle = INK; g.beginPath(); g.moveTo(2, 7); g.lineTo(22, 7); g.lineTo(19.5, 18.5); g.lineTo(4.5, 18.5); g.fill(); g.lineWidth = 2; g.strokeStyle = INK; g.beginPath(); g.arc(12, 7, 6.5, Math.PI, 0); g.stroke(); g.restore(); word(txt('.crates b'), w - 34, 35, 16);
  word(txt('.say'), cx, 64, 15, INK, 'center', w - 48);
  /* the ring, the big button, the bar */
  dot(cx, cy, r, 'rgba(255,250,240,.5)'); g.lineWidth = 4; g.strokeStyle = 'rgba(255,255,255,.9)'; g.stroke(); dot(cx + stick.x * 44, cy - stick.y * 44, 28, '#fffaf0');
  const go = $('.tackle-go'), by = cy - r - 14 - 46, now = go.classList.contains('now'), held = go.classList.contains('held');
  if (now) dot(cx, by, 53, 'rgba(63,143,76,.45)'); dot(cx, by, held ? 42 : 46, now ? '#3f8f4c' : 'rgba(255,250,240,.96)'); g.lineWidth = 3; g.strokeStyle = '#fff'; g.stroke(); g.globalAlpha = go.classList.contains('idle') ? 0.55 : 1; word(txt('.tackle-go b'), cx, by, 17, now ? '#fff' : INK, 'center', 78); g.globalAlpha = 1;
  if (held) dot(cx + 14, by + 16, 15, 'rgba(43,33,24,.22)');
  const G = $('.tackle-gauge'); if (!G.hidden) { const gw = Math.min(300, w - 40), gx = cx - gw / 2, gy = by - 46 - 18 - 26, pc = (n, p) => (parseFloat(n.style[p]) || 0) / 100 * gw; g.save(); g.beginPath(); g.roundRect(gx, gy, gw, 26, 13); g.fillStyle = '#cfc6de'; g.fill(); g.clip(); for (const [s, c] of [['.on', '#d9b04a'], ['.clean', '#4fa35a'], ['.red', '#b3402a'], ['.fill', '#7fc0dc']]) { const n = G.querySelector(s); if (!n.hidden) { g.fillStyle = c; g.fillRect(gx + pc(n, 'left'), gy + (s === '.fill' ? 20 : 0), pc(n, 'width'), 26); } } const m = gx + pc(G.querySelector('.now'), 'left'); g.fillStyle = '#1a1714'; g.fillRect(m - 5, gy, 10, 26); g.fillStyle = '#fff'; g.fillRect(m - 3, gy, 6, 26); g.restore(); g.beginPath(); g.roundRect(gx, gy, gw, 26, 13); g.lineWidth = G.classList.contains('over') ? 4 : 2; g.strokeStyle = G.classList.contains('over') ? '#b3402a' : '#fff'; g.stroke(); }
  /* either side of the ring */
  const kw = w / 2 - r - 24, key = (id, x, y) => { const b = $(`[data-cab=${id}]`); g.globalAlpha = b.disabled && !b.classList.contains('on') ? 0.55 : 1; plate(x, y, kw, 46, 13, b.classList.contains('on') ? '#ffd869' : '#fffaf0'); word((b.querySelector('b') || b).textContent, x + kw / 2, y + 23, 14, INK, 'center', kw - 10); g.globalAlpha = 1; };
  key('net', 12, h - 116); key('rod', 12, h - 62); key('home', w - 12 - kw, h - 62);
}

(async () => {
  const p = await open(`?seed=${seed}&fish=on&far=1&place=${place}`, { w, h, store: { 'game1.world.tutorial': '{"on":false}', 'game1.world.detail': 'normal', 'game1.world.weather': 'clear' } });
  const W = p.W, cur = () => W.World.current, press = (t, k) => W.dispatchEvent(new W.KeyboardEvent(t, { key: k, bubbles: true }));
  for (let k = 0; k < 60 && !cur(); k++) await p.pump(1, 100);
  for (let k = 0; k < 40; k++) { if (cur().skipDice) cur().skipDice(); await p.pump(1, 100); }
  const t = cur().table(), i = cur().seat(), tw = t.seats[i].town;
  check('this table fishes by hand', t.hands === true);
  tw.coin += 400; tw.workers = Math.max(tw.workers, 5); tw.stock.barrel = (tw.stock.barrel || 0) + 8; for (const id of ['dock', 'shipyard']) if (!tw.buildings.some((b) => b.id === id)) tw.buildings.push({ id, uid: `proof-${id}`, wear: 0 });
  if (!tw.vehicles.includes('fishing-boat')) tw.vehicles.push('fishing-boat');
  cur().refresh(); cur().sky('day'); await p.pump(20, 100);
  W.WorldPage.show({ kind: 'building', id: 'dock' }); await p.pump(2, 60);
  const b = W.document.querySelector('[data-gofish]'); check('the dock offers it', !!b && !b.disabled, b ? b.textContent : (W.document.body.textContent.match(/fish[^.]{0,80}/i) || [''])[0]); if (!b || b.disabled) { console.log(p.errs.slice(0, 3).map((e) => String(e.stack || e).slice(0, 300))); process.exit(1); }
  b.click(); await p.pump(4, 40);
  const f = cur().fishing(); check('you are aboard, and the controls are up', !!f && !!W.document.querySelector('.tackle')); if (!f) { console.log(W.document.querySelector('.toast, #toast') && W.document.querySelector('#toast').textContent, p.errs.slice(0, 3).map((e) => String(e.stack || e).slice(0, 300))); process.exit(1); }
  const r = f.run, spec = JSON.parse(fs.readFileSync(path.join(__dirname, '../../data/components.json'))).world.fish, you = cur().you, R = cur().renderer, draw = R.render, stick = { x: 0, y: 0 };
 let down = false, ph = '', due = 0, sec = 0, frame = 0, n = 0, after = 0, lately = 0; const seen = {}, got = [];
  const hold = (on) => { if (on !== down) { press(on ? 'keydown' : 'keyup', ' '); down = on; } };
  function thumb() {
    if (r.phase !== ph) { ph = r.phase; due = off(); lately = 0; } lately += 1 / FPS;
    let x = 0, y = 0;
    if (ph === 'sail') {
      hold(false); const near = r.nearest(), g = gears[(3 - r.casts) % gears.length]; if (r.casts > 0 && r.gear !== g && lately > 0.5) press('keydown', g === 'net' ? '1' : '2');
      if (near && r.casts > 0) { const e = wrap(Math.atan2(near.s.x - r.x, near.s.z - r.z) - r.yaw), stop = r.gear === 'net' ? 10 : 9; if (near.d < stop + 1.5 && Math.abs(r.v) < 1.4) { if (lately > 1.2 && r.gear === g) { hold(true); if (g === 'rod') hold(false); } } else { x = clamp(-e * 2.2 - r.spin * 0.8, -1, 1); y = near.d < stop + 1 ? 0 : clamp((near.d - stop) * 0.18 + 0.12, 0, 1) * (Math.abs(e) > 1 ? 0.35 : 1); } }
    } else if (ph === 'swing') { const s = r.band(), c = s ? (s.clean[0] + s.clean[1]) / 2 : 0.6, at = (Math.acos(clamp(1 - 2 * c, -1, 1)) / 6.2832) * spec.net.swingS; if (r.at >= at + due) hold(false); }
    else if (ph === 'sink') { hold(!!(r.thrown.full && r.at >= r.thrown.bulge + 0.35 + Math.abs(due))); }
    else if (ph === 'bite') { if (r.at >= 0.35 + Math.abs(due)) hold(true); }
    else if (ph === 'reel') { const hi = spec.rod.red - 0.1 + Math.abs(due) * 0.3; if (down ? r.fight.pull > hi : r.fight.pull < 0.4) hold(!down); }
    else hold(false);
    stick.x += (x - stick.x) * 0.35; stick.y += (y - stick.y) * 0.35; const P = you.pad; P.clear(); if (Math.abs(stick.x) > 0.04) P.add(stick.x > 0 ? 'turnR' : 'turnL'); you.padTurn = Math.abs(stick.x); if (stick.y > 0.04) P.add('fwd'); you.padFwd = stick.y;
  }
  const want = { sail: [0.3, 4, 8, 14], swing: [0.5], fly: [0.4], sink: [0.5, 2.6], haul: [1.2, 2.4], show: [0.9], lob: [0.4], wait: [1], bite: [0.3], reel: [0.6, 2.2] };
  while (sec < 240 && after < 1.5) {
    thumb(); const key = `${r.marks.length}${ph}`, t0 = (want[ph] || []).find((x) => lately >= x && !seen[key + x]), pic = film || t0 !== undefined; if (t0 !== undefined) seen[key + t0] = 1;
    R.render = pic ? draw : () => {}; await p.pump(1, 1000 / FPS); sec += 1 / FPS; frame++;
    if (r.marks.length > got.length) { await p.pump(1, 1); got.push(`${r.marks[r.marks.length - 1]} ${r.gear} ${JSON.stringify(f.state().got && { fish: f.state().got.fish, big: f.state().got.big, crates: f.state().got.crates })}`); }
    if (pic) { const k = film ? 2 : 1.5, c = C.createCanvas(Math.round(w * k), Math.round(h * k)), g = c.getContext('2d'); g.drawImage(p.png(), 0, 0, c.width, c.height); g.scale(k, k); controls(g, W, stick); fs.writeFileSync(path.join(out, film ? `frames/${String(frame).padStart(5, '0')}.png` : `s${String(n++).padStart(2, '0')}-${ph}.png`), c.toBuffer('image/png')); }
    if (r.casts <= 0 && r.phase === 'sail') after += 1 / FPS;
  }
  hold(false); R.render = draw; const page = +W.document.querySelector('.tackle .crates b').textContent, T = W.Table.castsToday(t, i);
  console.log(got.join('\n')); check('three casts, and the table has them', got.length === 3 && T.left === 0, `${sec.toFixed(0)} s, table ${JSON.stringify(T)}`); check('the baskets agree', page === T.crates, `${page} and ${T.crates}`);
  W.document.querySelector('.tackle [data-cab=home]').click(); await p.pump(20, 60);
  check('ashore again', !cur().fishing() && !W.document.querySelector('.tackle') && !W.document.body.classList.contains('fishing')); if (film) for (let k = 0; k < 6; k++) await p.pump(1, 40);
  const stock = tw.stock.fish || 0, day = t.day; W.WorldPage.endDay && W.WorldPage.endDay(); await p.pump(30, 100);
  console.log('after the day: fish', stock, '->', tw.stock.fish || 0, 'trader', !!tw.trader); console.log(tw.log.slice(-9).map((l) => l.text).join(' | '));
  if (p.errs.length) { console.log(p.errs.slice(0, 5).map((e) => String(e.stack || e).slice(0, 400))); bad++; }
  console.log(bad ? `${bad} wrong` : 'all right'); process.exit(bad ? 1 : 0);
})();
