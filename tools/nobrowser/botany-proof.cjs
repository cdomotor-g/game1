#!/usr/bin/env node
/*
 * The plant cards played in the running 3D game with no browser (page.cjs), through the page's own keys and buttons:
 * walk up to a plant, name it from its clues, pick its card, use one, plant one and watch it grow (Addendum I, P-119).
 *
 *   xvfb-run -a node tools/nobrowser/botany-proof.cjs <folder> [film] [seed] [p:place] [id:hawthorn] [cards:<folder of card PNGs, PLT-001.png>] [w:540x960]
 *
 * `film` keeps every frame as frames/00001.jpg for ffmpeg, with the page's sheets drawn over (a page with no browser lays
 * no flat panels out, so they are drawn again here from the words the page's own sheet holds). It fails when a plant in
 * reach is not offered, the sheet does not ask, the card does not reach the hand, or the wood does not stand and grow.
 */
const { open } = require('./page.cjs'), fs = require('fs'), path = require('path'), C = require('@napi-rs/canvas');
const ROOT = path.join(__dirname, '../..'), out = process.argv[2] || path.join(ROOT, 'docs/world/proofs/botany'), args = process.argv.slice(3), opt = (k, d) => { const a = args.find((x) => x.startsWith(`${k}:`)); return a ? a.slice(k.length + 1) : d; };
const film = args.includes('film'), seed = args.find((a) => /^\d+$/.test(a)) || 7, place = opt('p', 'vale'), want = opt('id', 'hawthorn'), cards = opt('cards', ''), [w, h] = opt('w', '540x960').split('x').map(Number), FPS = 20, S = w / 540;
fs.mkdirSync(path.join(out, 'frames'), { recursive: true });
let bad = 0; const check = (n, ok, x) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${n}${x !== undefined ? ` - ${x}` : ''}`); if (!ok) bad++; };
const INK = '#2b2118', PAPER = 'rgba(255,250,240,.96)', ease = (k) => k * k * (3 - 2 * k);
const pics = new Map(), pic = async (f) => { if (!pics.has(f)) pics.set(f, fs.existsSync(f) ? await C.loadImage(f) : null); return pics.get(f); };

/* ---- the sheets, drawn over */
const plate = (g, x, y, a, b, r, fill) => { g.save(); g.shadowColor = 'rgba(0,0,0,.35)'; g.shadowBlur = 18 * S; g.beginPath(); g.roundRect(x, y, a, b, r); g.fillStyle = fill || PAPER; g.fill(); g.restore(); };
function words(g, s, x, y, size, o = {}) { g.font = `${o.bold ? 'bold ' : ''}${size}px sans-serif`; g.fillStyle = o.col || INK; g.textAlign = o.al || 'left'; g.textBaseline = 'alphabetic'; let line = '', n = 0; const most = o.wide || 1e9; for (const p of s.split(' ')) { if (line && g.measureText(`${line} ${p}`).width > most) { g.fillText(line, x, y + n * size * 1.32); n++; line = p; } else line = line ? `${line} ${p}` : p; } g.fillText(line, x, y + n * size * 1.32); return (n + 1) * size * 1.32; }
function leaf(g, x, y, k) { g.save(); g.translate(x, y); g.scale(k, k); g.beginPath(); g.moveTo(0, -10); g.bezierCurveTo(-6, -6, -8, -1, -6, 4); g.bezierCurveTo(-5, 7, -2, 8, 0, 8); g.bezierCurveTo(2, 8, 5, 7, 6, 4); g.bezierCurveTo(8, -1, 6, -6, 0, -10); g.fillStyle = '#e0a81c'; g.fill(); g.strokeStyle = '#8a6510'; g.lineWidth = 1.2; g.stroke(); g.beginPath(); g.moveTo(0, 11); g.lineTo(0, -4); g.stroke(); g.restore(); }
function caption(g, s) { g.font = `bold ${30 * S}px sans-serif`; const b = g.measureText(s).width + 44 * S; plate(g, (w - b) / 2, 26 * S, b, 56 * S, 28 * S, 'rgba(43,33,24,.82)'); words(g, s, w / 2, 64 * S, 30 * S, { bold: 1, col: '#fffaf0', al: 'center' }); }
function button(g, s, x, y, b, o = {}) { plate(g, x, y, b, 46 * S, 12 * S, o.on ? '#3f8f4c' : '#efe5d2'); words(g, s, x + b / 2, y + 30 * S, 18 * S, { bold: 1, al: 'center', col: o.on ? '#fff' : INK }); if (o.tap) { g.beginPath(); g.arc(x + b / 2, y + 25 * S, 30 * S * o.tap, 0, 7); g.strokeStyle = `rgba(255,200,60,${1.2 - o.tap})`; g.lineWidth = 5 * S; g.stroke(); } }

(async () => {
  const p = await open(`?seed=${seed}&botany=on&place=${place}`, { w, h, store: { 'game1.world.tutorial': '{"on":false}', 'game1.world.detail': 'normal', 'game1.world.weather': 'clear' } });
  const W = p.W, cur = () => W.World.current, $ = (s) => W.document.querySelector(s), $$ = (s) => [...W.document.querySelectorAll(s)], press = (k) => W.dispatchEvent(new W.KeyboardEvent('keydown', { key: k, bubbles: true }));
  for (let k = 0; k < 60 && !cur(); k++) await p.pump(1, 100);
  for (let k = 0; k < 40; k++) { if (cur().skipDice) cur().skipDice(); await p.pump(1, 100); }
  const t = cur().table(), me = cur().seat(), tw = t.seats[me].town, you = cur().you, X = W.Botany, bag = () => X.bag(t.seats[me]);
  check('this table is set with the plant cards', t.botany === true && !!X.deck());
  cur().sky('day'); let n = 0, over = null, cap = '';
  const code = (id) => X.cardOf(id).cardCode, card = (id) => pic(path.join(cards || '/nowhere', `${code(id)}.png`)), art = (id) => pic(path.join(ROOT, 'docs/cards/staged/art', `${id}.jpg`));
  async function frame(k = 0) { await p.pump(1, 1000 / FPS); if (!film) return; const c = p.png(), g = c.getContext('2d'); if (over) await over(g, k); if (cap) caption(g, cap); fs.writeFileSync(path.join(out, 'frames', `${String(++n).padStart(5, '0')}.jpg`), c.toBuffer('image/jpeg', 88)); }
  const roll = async (s, f) => { const m = Math.round(s * FPS); for (let k = 1; k <= (film ? m : Math.min(4, m)); k++) { const q = film ? k / m : k / Math.min(4, m); if (f) f(q); await frame(q); } };
  const still = (name) => { p.png(path.join(out, `${name}.png`)); };
  const look = (x, z, yaw) => { you.x = x; you.z = z; you.yaw = yaw; };
  const turnTo = (a, b, k) => a + Math.atan2(Math.sin(b - a), Math.cos(b - a)) * k;

  if ($('#p-close')) $('#p-close').click();   // the morning assembly
  /* ---- find it: the nearest of the plant wanted that has open ground in front of it */
  const list = cur().wildList(), near = (x, z, r) => list.filter((q) => Math.hypot(q.x - x, q.z - z) < r).length;
  const spots = list.filter((q) => q.sp.id === want).map((q) => { const a = Math.atan2(q.x, q.z), best = [0, 0.5, -0.5, 1, -1, 1.5, -1.5].map((d) => a + d).map((b) => ({ b, c: [4, 7, 10, 13].reduce((s, m) => s + near(q.x - Math.sin(b) * m, q.z - Math.cos(b) * m, 3.4), 0) })).sort((u, v) => u.c - v.c)[0]; return { q, ...best, far: Math.hypot(q.x, q.z) }; }).sort((u, v) => u.c - v.c || u.far - v.far);
  check(`${want} grows here`, spots.length > 0, spots.length); if (!spots.length) process.exit(1);
  if (args.includes('why')) console.log($('#prompt').outerHTML.slice(0, 200), $('#panel').style.display, p.errs.slice(0, 3)); const { q: plant, b: way } = spots[0], stand = plant.sp.kind === 'tree' ? 6.5 : 3.4, at = (m) => look(plant.x - Math.sin(way) * m, plant.z - Math.cos(way) * m, way);
  cap = 'Find it';
  const prompt = (g) => { const s = W.document.querySelector('#prompt'), say = s && s.textContent && s.style.display !== 'none' ? s.textContent : ''; if (!say) return; const word = say.replace(/^E/, '').replace(/or Use$/, ''); g.font = `bold ${19 * S}px sans-serif`; const b = g.measureText(word).width + 84 * S; plate(g, (w - b) / 2, h - 170 * S, b, 54 * S, 27 * S); plate(g, (w - b) / 2 + 12 * S, h - 160 * S, 34 * S, 34 * S, 8 * S, '#ffd869'); words(g, 'E', (w - b) / 2 + 29 * S, h - 136 * S, 20 * S, { bold: 1, al: 'center' }); words(g, word, (w - b) / 2 + 60 * S, h - 136 * S, 19 * S, { bold: 1 }); };
  over = prompt; you.pitch = plant.sp.kind === 'tree' ? 0.12 : -0.1; await roll(3.4, (k) => at(stand + 9 * (1 - ease(k)))); at(stand); await roll(0.4); if (!film) await p.pump(12, 60);
  for (let k = 0; k < 20 && !/know/.test($('#prompt').textContent); k++) { await p.pump(1, 60); await new Promise((r) => setTimeout(r, 60)); } await roll(1);
  check('the plant in front of you is offered', /plant you do not know/i.test($('#prompt').textContent), $('#prompt').textContent); still('1-found');

  /* ---- name it */
  press('e'); await p.pump(1, 40); check('and E asks what it is', !!$('.hb-pick') && $$('[data-hb-guess]').length === 3);
  if (!$('.hb-pick')) { console.log($('#panel').textContent.slice(0, 200)); process.exit(1); }
  const id = $$('[data-hb-guess]').map((b) => b.getAttribute('data-hb-guess')).find((x) => X.species(x).id === cur().wildList && 0) || want;
  const guesses = $$('[data-hb-guess]').map((b) => b.getAttribute('data-hb-guess')); check('the plant is one of the three', guesses.includes(id), guesses.join(', '));
  cap = 'Name it'; let tap = 0;
  const ask = (rise) => async (g, k) => { const y = h - (rise ? ease(Math.min(1, k * 1.6)) : 1) * 640 * S, clues = $$('.hb-clues li').map((x) => x.textContent); plate(g, 14 * S, y, w - 28 * S, 700 * S, 24 * S); words(g, 'What is this plant?', w / 2, y + 50 * S, 30 * S, { bold: 1, al: 'center' }); let yy = y + 92 * S; clues.forEach((c, m) => { yy += words(g, `${m + 1}  ${c}`, 40 * S, yy, 22 * S, { wide: w - 90 * S }); }); yy += 4 * S; for (let m = 0; m < 3; m++) { const im = await art(guesses[m]), a = (w - 72 * S), b = 146 * S, x = 36 * S, zy = yy + m * (b + 10 * S); g.save(); g.beginPath(); g.roundRect(x, zy, a, b, 14 * S); g.clip(); const sc = a / im.width; g.drawImage(im, x, zy + (b - im.height * sc) / 2, a, im.height * sc); g.restore(); if (tap && guesses[m] === id) { g.beginPath(); g.roundRect(x, zy, a, b, 14 * S); g.lineWidth = 7 * S; g.strokeStyle = '#3f8f4c'; g.stroke(); } } };
  over = ask(true); await roll(0.8); over = ask(false); await roll(2.4); $('[data-hb-clue]').click(); await roll(2.2); tap = 1; await roll(0.6);
  $(`[data-hb-guess="${id}"]`).click(); await p.pump(1, 40); check('right first time earns the leaf', !!$('#panel .hb-leaf') && /gold leaf/i.test($('#panel').textContent));
  const face = await card(id), back = await pic(path.join(cards || '/nowhere', 'back-PLT.png'));
  const shown = (phase) => async (g, k) => { g.fillStyle = 'rgba(20,16,10,.45)'; g.fillRect(0, 0, w, h); const big = 0.78 * w, tall = big * (face ? face.height / face.width : 1.4), turn = phase === 'turn' ? ease(k) : 1, c = Math.cos(turn * Math.PI), im = c > 0 ? back : face, cx = w / 2, cy = h * 0.46, out2 = phase === 'pick' ? ease(k) : 0; g.save(); g.translate(cx + out2 * w * 0.3, cy + out2 * h * 0.42); g.scale((phase === 'turn' ? Math.max(0.02, Math.abs(c)) : 1) * (1 - 0.86 * out2), 1 - 0.86 * out2); if (im) { g.beginPath(); g.roundRect(-big / 2, -tall / 2, big, tall, 22 * S); g.clip(); g.drawImage(im, -big / 2, -tall / 2, big, tall); } g.restore(); if (c < 0 && !out2) { leaf(g, cx + big / 2 - 26 * S, cy - tall / 2 + 26 * S, 3.4 * S * (phase === 'turn' ? turn : 1)); button(g, 'Pick its card (1 hour)', w / 2 - 130 * S, cy + tall / 2 + 26 * S, 260 * S, { on: 1, tap: phase === 'tap' ? k : 0 }); } };
  if (!film) { over = null; } else { over = shown('turn'); await roll(1.1); over = shown('hold'); await roll(3); over = shown('tap'); await roll(0.4); }
  $('[data-hb-find]').click(); await p.pump(1, 40); check('its card is in your hand, and an hour gone', bag().found.includes(id) && bag().leaf.includes(id) && tw.effortSpent >= X.deck().play.findHours);
  if (film) { over = shown('pick'); await roll(0.7); }
  $('#p-close') && $('#p-close').click();

  /* ---- the herbarium: a few found on earlier days, one used */
  const held = ['lentisk', 'aleppo-pine', 'carob', 'rosemary'].filter((x) => x !== id); bag().found.unshift(...held); bag().leaf.push('carob'); tw.unrest = 0;
  press('n'); await p.pump(1, 40); check('the herbarium lists what you hold', $$('#panel .cv-row').length === bag().found.length);
  cap = 'Use it'; const rows = bag().found.slice().reverse(), used = opt('use', id); let turned = 0, press2 = 0;
  const book = (rise) => async (g, k) => { const y = h - (rise ? ease(Math.min(1, k * 1.6)) : 1) * 760 * S; plate(g, 14 * S, y, w - 28 * S, 820 * S, 24 * S); words(g, 'Your herbarium', w / 2, y + 48 * S, 30 * S, { bold: 1, al: 'center' }); words(g, `${rows.length} of 128 plants · Old World ${rows.length}/5`, w / 2, y + 78 * S, 18 * S, { al: 'center' }); for (let m = 0; m < rows.length; m++) { const r = rows[m], im = await card(r), ry = y + 98 * S + m * 128 * S, cw = 84 * S, ch = cw * 1.362; g.save(); g.translate(76 * S, ry + ch / 2); if (r === used && turned) { g.rotate(turned * Math.PI / 2); g.scale(1 - 0.18 * turned, 1 - 0.18 * turned); } if (im) g.drawImage(im, -cw / 2, -ch / 2, cw, ch); g.restore(); words(g, X.species(r).name, 138 * S, ry + 30 * S, 22 * S, { bold: 1 }); if (bag().leaf.includes(r)) { g.font = `bold ${22 * S}px sans-serif`; leaf(g, 156 * S + g.measureText(X.species(r).name).width, ry + 23 * S, 1.2 * S); } const use = X.cardOf(r).use; words(g, use[0].toUpperCase() + use.slice(1), 138 * S, ry + 56 * S, 17 * S, { wide: 240 * S }); button(g, 'Use it', w - 134 * S, ry + 28 * S, 96 * S, { on: !turned, tap: r === used && press2 ? press2 : 0 }); } };
  over = book(true); await roll(0.8); over = book(false); await roll(1.8); await roll(0.35, (k) => { press2 = k; }); press2 = 0;
  const b0 = JSON.stringify([tw.boon, tw.stock]); $(`[data-hb-use="${used}"]`).click(); await p.pump(1, 40); check('a card is used, and once a day', JSON.stringify([tw.boon, tw.stock]) !== b0 && $$('[data-hb-use]').every((x) => x.disabled), tw.log.slice(-1)[0].text);
  await roll(0.6, (k) => { turned = ease(k); }); turned = 1; await roll(1.4); $('#p-close') && $('#p-close').click();

  /* ---- plant it, and the days go by */
  cap = 'Plant it'; over = null; tw.stock.water = Math.max(3, tw.stock.water || 0); tw.effort += 6;
  const trees = [id, 'carob', ...bag().found].filter((x, k, l) => l.indexOf(x) === k && X.species(x).kind === 'tree' && X.fate(t, me, x).grows).slice(0, 2), tree = trees[0];
  for (const x of trees) { press('n'); await p.pump(1, 40); const pb = $(`[data-hb-plant="${x}"]`); check(`${x} may be planted`, !!pb && !pb.disabled, pb && pb.title); pb.click(); await p.pump(2, 40); check('and is', bag().planted.some((y) => y.id === x && y.alive), tw.log.slice(-1)[0].text); $('#p-close') && $('#p-close').click(); }
  const wood = tw.woods.find((x) => x.planted); check('a new wood of two saplings', !!wood && W.Engine.saplingsIn(wood) === 2);
  const grove = () => { const g = []; cur().scene.traverse((o) => { const u = o.userData || {}; if (u.kind === 'tree' && u.wood === wood.uid) g.push(o); }); return g.sort((a, b) => a.userData.slot - b.userData.slot); };
  const G = grove(), mid = G[0] ? G[0].position : { x: 0, z: 0 }; check('it stands in the world', G.length > 0, `${G.length} tokens`);
  const m2 = G[1] ? G[1].position : mid, gx = (mid.x + m2.x) / 2, gz = (mid.z + m2.z) / 2, eye = 16;
  const ga = Math.atan2(gx, gz) + 0.06;
  const post = (k = 0) => { you.pitch = 0.12; look(gx - Math.sin(ga) * (eye - 2 * k), gz - Math.cos(ga) * (eye - 2 * k), ga); }; post();
  let day = ''; over = (g) => { if (day) { g.font = `bold ${20 * S}px sans-serif`; const b = g.measureText(day).width + 40 * S; plate(g, (w - b) / 2, 96 * S, b, 42 * S, 21 * S); words(g, day, w / 2, 124 * S, 20 * S, { bold: 1, al: 'center' }); } };
  day = 'Day 1: two saplings'; cur().refresh(); await roll(2); still('4-planted');
  const zone = W.GameData.raw.flora.zones.find((z) => z.id === tw.zone).saplingRounds;
  for (let d = 0; d < zone + 6; d++) { tw.stock.grain = 40; tw.coin += 20; W.Table.pass(t, me); for (let k = 0; k < 3 && t.phase !== 'actions'; k++) W.Table.callTime(t); cur().refresh(); cur().sky('day'); day = `Day ${d + 2}`; post(); await roll(d < zone ? 0.9 : 0.45); }
  check('the saplings have grown, and seeded the rest', W.Engine.grownIn(wood) >= 2 && W.Engine.tokensIn(wood) > 2, `${W.Engine.grownIn(wood)} grown, ${W.Engine.saplingsIn(wood)} saplings`); await roll(1.8); still('5-grown');
  check('the page threw nothing', !p.errs.length, p.errs.slice(0, 2).join(' | '));
  console.log(bad ? `${bad} failed` : `all good, ${n} frames`); process.exit(bad ? 1 : 0);
})().catch((e) => { console.log('FAIL', e.stack); process.exit(1); });
