#!/usr/bin/env node
/*
 * A hero changing from one form to the other in the running 3D game (docs/js/formchange.js),
 * photographed with no browser (page.cjs): the change frame by frame from the bar's own
 * button, back again with its key, at night, kept over a reload, on another player's hero,
 * and nothing of it to be seen while it is switched off. Look at every picture.
 *
 *   xvfb-run -a node tools/nobrowser/forms-proof.cjs <character id> <folder for the pictures>
 */
const { open } = require('./page.cjs'), fs = require('fs'), path = require('path');
const id = process.argv[2] || 'athena', out = process.argv[3] || path.join(__dirname, '../../docs/world/proofs/forms');
const DATA = path.join(__dirname, '../../data'), json = (f) => JSON.parse(fs.readFileSync(path.join(DATA, f)));
const who = json('characters.json').characters.find((c) => c.id === id), FM = json('components.json').personModel.heroes.forms, models = json('components.json').personModel.heroes.models;
if (!who || !who.figure.forms) { console.error(`no character ${id} with forms`); process.exit(1); }
fs.mkdirSync(out, { recursive: true });
const [A, B] = who.figure.forms, eye = json('components.json').world.eyeHeight;
let bad = 0; const check = (n, ok, x) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${n}${x ? ` - ${x}` : ''}`); if (!ok) bad++; };
const base = { 'game1.world.tutorial': '{"on":false}', 'game1.world.detail': 'high' };

async function start(query, store, size) {
  const p = await open(query, { w: 1280, h: 800, ...(size || {}), store: { ...base, ...(store || {}) } }), W = p.W, cur = () => W.World.current;
  if (!/seed=/.test(query)) { await p.pump(3, 60); W.document.getElementById('s-load').click(); }   // a kept game waits to be taken up
  for (let k = 0; k < 60 && !cur(); k++) await p.pump(1, 100);
  for (let k = 0; k < 40; k++) { if (cur().skipDice) cur().skipDice(); await p.pump(1, 100); }
  const wears = (m) => { let g = null; cur().scene.traverse((o) => { if (!g && o.userData && o.userData.hero === m) { let v = true, q = o; for (; q; q = q.parent) if (!q.visible) v = false; if (v) g = o; } }); return g; };
  const until = async (f, n = 200, ms = 100) => { for (let k = 0; k < n && !f(); k++) await p.pump(1, ms); return f(); };
  /* stand in front of a figure and look at it */
  const stand = (g, back = 3.6, turn = 0) => { const T = W.THREE, at = new T.Vector3(), q = new T.Quaternion(); g.getWorldPosition(at); g.getWorldQuaternion(q); const f = new T.Vector3(0, 0, 1).applyQuaternion(q), a = Math.atan2(f.x, f.z) + turn; cur().camera.fov = 38; cur().camera.updateProjectionMatrix(); Object.assign(cur().you, { x: at.x + Math.sin(a) * back, z: at.z + Math.cos(a) * back, yaw: a + Math.PI, pitch: 0, lift: 1.0 - eye }); return at; };
  const head = (g) => { const T = W.THREE, b = new T.Vector3(), r = new T.Vector3(); let y = 0; g.getWorldPosition(r); g.traverse((o) => { if (o.isBone && /^head$/i.test(o.name)) { o.getWorldPosition(b); y = b.y - r.y; } }); return y; };
  const table = () => cur().table(), hero = (i = 0) => table().seats[i].hero;
  return { p, W, D: W.document, cur, wears, until, stand, head, table, hero };
}
const ON = FM.live === true ? '' : 'forms=on';   // live: the page as everybody has it, with nothing asked for
const flat = (t) => JSON.stringify(t, (k, v) => (k === 'form' ? undefined : v));

(async () => {
  const Q = `?seed=6&hero=${id}&far=1&beside=1`;
  let g = await start(`${Q}&${ON}`);
  check(`${who.name} starts ${A.as}`, !!await g.until(() => g.wears(A.model)));
  const label = () => (g.D.getElementById('b-form') || { textContent: '' }).textContent;
  check('the bar offers the other form', label().includes(B.name), label());
  const before = flat(g.table()), first = g.wears(A.model); g.stand(first); await g.p.pump(3, 40);
  g.p.png(path.join(out, 'change-0.png'));
  g.D.getElementById('b-form').click();
  check('the table has the other form', g.hero().form === B.id);
  check('and nothing else on the table moved', flat(g.table()) === before);
  check('a second press waits for the first', (() => { g.D.getElementById('b-form').click(); return g.hero().form === B.id; })());
  for (let k = 1; k <= 14; k++) { g.stand(g.wears(B.model) || g.wears(A.model) || first); for (let n = 0; n < 5; n++) await g.p.pump(1, 50); g.p.png(path.join(out, `change-${k}.png`)); }
  check(`the figure stands ${B.as}`, !!await g.until(() => g.wears(B.model)) && !g.wears(A.model));
  await g.until(() => !g.cur().forms().playing); check('the effect clears away', !g.cur().forms().playing);
  g.stand(g.wears(B.model)); await g.p.pump(3, 40); g.p.png(path.join(out, 'change-15.png'));
  check('the button now offers the first form', label().includes(A.name), label());
  const hB = g.head(g.wears(B.model));
  /* kept with the game: the same browser opened again */
  const kept = g.W.localStorage.getItem('game1.world');
  let r = await start(`?${ON}`, { 'game1.world': kept });
  check('opened again, the game remembers the form', r.hero().form === B.id && !!await r.until(() => r.wears(B.model)));
  check('and plays no change on opening', !r.cur().forms().playing);
  /* back, with the key, at night */
  g.cur().sky('night'); await g.p.pump(12, 60);
  g.W.dispatchEvent(new g.W.KeyboardEvent('keydown', { key: FM.key, bubbles: true }));
  check('the key changes back', g.hero().form === A.id);
  for (let k = 0; k < 8; k++) { g.stand(g.wears(A.model) || g.wears(B.model) || first); for (let n = 0; n < 6; n++) await g.p.pump(1, 50); g.p.png(path.join(out, `night-${k}.png`)); }
  check(`the figure stands ${A.as} again`, !!await g.until(() => g.wears(A.model)));
  const hA = g.head(g.wears(A.model));
  check('each form stands at its own height', Math.abs((hB - hA) - 0) < 0.25 && hA > models[A.model].heightM * 0.75 && hB > models[B.model].heightM * 0.75, `head bone ${hA.toFixed(2)} m and ${hB.toFixed(2)} m`);
  check('no page errors', !g.p.errs.length && !r.p.errs.length, [...g.p.errs, ...r.p.errs].slice(0, 3).join(' | '));

  /* another player's hero, seen from yours */
  { const s = JSON.parse(kept); s.moves = []; s.character = 'corin-vale'; s.bots[0].character = id;
    const o = await start(`?${ON}`, { 'game1.world': JSON.stringify(s) });
    check('another player has the hero', o.hero(1).id === id && o.hero(0).id === 'corin-vale');
    check('a hero with one look has no button', !o.D.getElementById('b-form'));
    o.cur().walkTo(1, { kind: 'pass' }); await o.until(() => o.wears(A.model));
    check(`their hero is seen ${A.as}`, !!o.wears(A.model));
    o.W.Table.act(o.table(), 1, { kind: 'form', id: B.id }); o.cur().refresh();
    const shots = async (k) => { const f = o.wears(B.model) || o.wears(A.model); if (f) o.stand(f, 4.2); for (let n = 0; n < 6; n++) await o.p.pump(1, 50); o.p.png(path.join(out, `other-${k}.png`)); };
    for (let k = 0; k < 6; k++) await shots(k);
    check(`and changes ${B.as} in front of you`, !!await o.until(() => o.wears(B.model)) && !o.wears(A.model));
    await shots(6);
    check('no page errors there', !o.p.errs.length, o.p.errs.slice(0, 3).join(' | ')); }

  /* switched off: as it is for everybody until `live` says so, and on one screen with ?forms=off after */
  { const n = await start(`${Q}&forms=off`);
    check('switched off: no button, and the hero stands as they always did', !n.D.getElementById('b-form') && !!await n.until(() => n.wears(who.figure.model)) && !n.wears(A.model));
    n.W.dispatchEvent(new n.W.KeyboardEvent('keydown', { key: FM.key, bubbles: true }));
    check('switched off: the key does nothing', n.hero().form === undefined);
    check('no page errors with it off', !n.p.errs.length, n.p.errs.slice(0, 3).join(' | ')); }
  console.log(`pictures in ${out}`); process.exit(bad ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
