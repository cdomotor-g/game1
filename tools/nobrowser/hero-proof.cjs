#!/usr/bin/env node
/*
 * A hero standing and walking in the running 3D game, photographed with no browser
 * (page.cjs): day, dusk and night, from every side, close up, on the move, and beside
 * a plain worker and a plain ranger in all three lights. Look at every picture before showing anybody.
 *
 *   xvfb-run -a node tools/nobrowser/hero-proof.cjs <character id> <folder for the pictures>
 *
 * It fails when the hero never wears the model data/characters.json names, when what
 * they carry is not stood upright at the hand, or when the page throws.
 */
const page = require('./page.cjs'), { open } = page, fs = require('fs'), path = require('path');
const id = process.argv[2] || 'corin-vale', out = process.argv[3] || path.join(__dirname, '../../docs/world/proofs/hero');
const DATA = path.join(__dirname, '../../data');
const who = JSON.parse(fs.readFileSync(path.join(DATA, 'characters.json'))).characters.find((c) => c.id === id);
if (!who || !who.figure) { console.error(`no character ${id} with a figure`); process.exit(1); }
fs.mkdirSync(out, { recursive: true });
let bad = 0; const check = (n, ok, x) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${n}${x ? ` - ${x}` : ''}`); if (!ok) bad++; };

(async () => {
  const p = await open(`?seed=6&hero=${id}&far=1&beside=1`, { w: 1280, h: 800, store: { 'game1.world.tutorial': '{"on":false}', 'game1.world.detail': 'normal', 'game1.world.weather': 'clear' } });
  const W = p.W, T = W.THREE, cur = () => W.World.current;
  for (let k = 0; k < 60 && !cur(); k++) await p.pump(1, 100);
  if (cur().skipDice) cur().skipDice();
  const hero = () => { let g = null; cur().scene.traverse((o) => { if (!g && o.userData && o.userData.hero === who.figure.model) g = o; }); return g; };
  for (let k = 0; k < 150 && !hero(); k++) await p.pump(1, 100);
  let g = hero();
  check(`${who.name} wears ${who.figure.model}`, !!g); if (!g) { console.log(p.errs.slice(0, 5)); process.exit(1); }
  const P = g.userData.person;
  /* the figure stands inside a group the game moves: walk up to the one that is moved */
  let mover = g; while (mover.parent && !(mover.userData && mover.userData.kind === 'figure') && mover.parent.parent !== cur().scene) mover = mover.parent;
  const base = new T.Vector3(); g.getWorldPosition(base);
  const eye = JSON.parse(fs.readFileSync(path.join(DATA, 'components.json'))).world.eyeHeight;
  const sizes = {};
  /* turn: degrees round from the front, back: metres off, up: height looked at */
  const shot = async (name, turn, back, up, fov, opts) => {
    const at = new T.Vector3(), q = new T.Quaternion(), o = opts || {};
    const put = () => { g.getWorldPosition(at); g.getWorldQuaternion(q); if (o.beside) at.x += o.beside; const f = new T.Vector3(0, 0, 1).applyQuaternion(q), a = Math.atan2(f.x, f.z) + turn * Math.PI / 180, rise = o.rise || 0;
      const x = at.x + Math.sin(a) * back, z = at.z + Math.cos(a) * back;
      cur().camera.fov = fov; cur().camera.updateProjectionMatrix();
      Object.assign(cur().you, { x, z, yaw: a + Math.PI, pitch: -Math.atan2(rise, back), lift: up + rise - eye }); };
    for (let k = 0; k < (o.frames || 3); k++) { put(); await p.pump(1, 60); }
    put(); await p.pump(1, 20);
    p.png(path.join(out, `${name}.png`)); sizes[name] = 1;
  };
  const sky = async (s) => { cur().sky(s); await p.pump(12, 60); };
  /* the morning's dice float in front of the camera until they are read; the name tag is not the figure */
  for (let k = 0; k < 40; k++) { if (cur().skipDice) cur().skipDice(); await p.pump(1, 100); }
  mover.traverse((o) => { if (o.userData && o.userData.faceCamera) o.visible = false; });
  /* a figure standing still turns to face you: hold this one, so it can be seen from behind */
  const turnTo = mover.lookAt; const hold = (on) => { mover.lookAt = on ? () => {} : turnTo; };
  { const b = new T.Vector3(), top = []; g.traverse((o) => { if (o.isBone && /^head$/i.test(o.name)) { o.getWorldPosition(b); top.push(b.y - g.getWorldPosition(new T.Vector3()).y); } });
    const people = JSON.parse(fs.readFileSync(path.join(DATA, 'peoples.json'))).peoples.find((x) => x.id === who.people), own = JSON.parse(fs.readFileSync(path.join(DATA, 'components.json'))).personModel.heroes.models[who.figure.model],
      H = (own && own.heightM) || ((people && people.form) || { height: 1.7 }).height; // an immortal is of no people; a hero may have a height of their own
    if (top.length) check('stands as tall as they should', top[0] > H * 0.78 && top[0] < H * 0.97, `head bone (they stand with a stoop) at ${top[0].toFixed(2)} m of ${H} m`); }
  /* the camera itself: a model file's paint has to be turned into light here as a browser does it, or everybody comes out pale and misted over */
  { let map = null; g.traverse((o) => { if (!map && o.isMesh) map = [].concat(o.material).map((m) => m.map).find((m) => m && m.image) || null; });
    const mean = (i) => { const c = i.__cv || i, r = page.C.createCanvas(i.width, i.height), x = r.getContext('2d'); if (i.data && i.data.length) return i.data.reduce((n, v, k) => n + (k % 4 === 1 ? v : 0), 0) / (i.data.length / 4); x.drawImage(c, 0, 0); return x.getImageData(0, 0, i.width, i.height).data.reduce((n, v, k) => n + (k % 4 === 1 ? v : 0), 0) / (i.width * i.height); };
    const before = map && mean(map.image), after = map && mean(T.ImageUtils.sRGBToLinear(map.image));
    check('a model file\'s paint is read as a browser reads it', !!map && map.encoding === T.sRGBEncoding && after < before * 0.8, map ? `green ${before.toFixed(0)} as painted, ${after.toFixed(0)} as light` : 'no picture'); }
  hold(true);
  if (P.hero.carried) { const n = P.hero.carried.node, h = new T.Vector3(), s = new T.Vector3(); P.hero.carried.hand.getWorldPosition(h); n.getWorldPosition(s);
    const up = new T.Vector3(0, 1, 0).applyQuaternion(n.getWorldQuaternion(new T.Quaternion()));
    check(`the ${P.hero.carried.what} stands upright at the hand`, up.y > 0.95 && Math.hypot(h.x - s.x, h.z - s.z) < 0.15, `lean ${(Math.acos(Math.min(1, up.y)) * 180 / Math.PI).toFixed(0)} deg, ${(100 * Math.hypot(h.x - s.x, h.z - s.z)).toFixed(0)} cm from the hand`); }
  await sky('day');
  await shot('day-front', 25, 3.6, 0.95, 36); await shot('day-side', 95, 3.6, 0.95, 36); await shot('day-back', 200, 3.6, 0.95, 36);
  await shot('day-close', 25, 1.5, 1.5, 34); await shot('day-close-back', 190, 1.6, 1.4, 34);
  await shot('town', 20, 9, 1.2, 50, { rise: 0.5 });
  await sky('night'); await shot('night-front', 25, 3.6, 0.95, 36); await shot('night-back', 200, 3.6, 0.95, 36);
  await sky('dusk'); await shot('dusk-front', 25, 3.6, 0.95, 36);
  await sky('day');
  /* beside others: a plain worker and a plain ranger, made by the page itself */
  const others = [['worker', -1.0, 0], ['leader', 1.0, 0]].map(([role, dx, seed]) => { const m = W.TownLife.person(T, { people: 'human', role, seed }); const f = new T.Quaternion(); g.getWorldQuaternion(f); const v = new T.Vector3(dx, 0, 0).applyQuaternion(f); g.getWorldPosition(base); m.position.set(base.x + v.x, base.y, base.z + v.z); m.quaternion.copy(f); cur().scene.add(m); return m; });
  for (let k = 0; k < 60 && others.some((m) => !m.userData.hero); k++) await p.pump(1, 100);
  for (let k = 0; k < 6; k++) { others.forEach((m) => W.TownLife.animate(m, { walking: false }, 0.05)); await p.pump(1, 20); }
  check('a worker and a ranger stand beside', others.every((m) => m.userData.hero), others.map((m) => m.userData.hero).join(', '));
  await shot('beside-front', 0, 4.4, 0.95, 38); await shot('beside-back', 180, 4.4, 0.95, 38);
  await sky('dusk'); await shot('beside-dusk', 0, 4.4, 0.95, 38); await sky('night'); await shot('beside-night', 0, 4.4, 0.95, 38); await sky('day');
  others.forEach((m) => cur().scene.remove(m)); hold(false);
  /* on the move: put back a way, and the game takes the hero home by itself, at a jog */
  const home = mover.position.clone();
  for (const [name, turn] of [['jog-front', 35], ['jog-side', 90], ['jog-back', 200]]) {
    mover.position.set(home.x - 40, home.y, home.z + 12); const from = mover.position.clone(); await p.pump(4, 40);
    await shot(name, turn, 3.6, 0.95, 36, { frames: 2 });
    const went = mover.position.distanceTo(from); check(`${name}: the hero is on the move`, went > 0.2 && went < 38, `${went.toFixed(1)} m so far`);
    for (let k = 0; k < 400 && mover.position.distanceTo(home) > 0.3; k++) await p.pump(1, 100);
  }
  /* at a walk: a second copy, made the way the page makes one, stepped here */
  mover.visible = false; const real = g, two = W.TownLife.person(T, { people: who.people, role: 'leader', dress: who.figure, seed: 0 });
  two.position.copy(home); cur().scene.add(two);
  for (let k = 0; k < 60 && !two.userData.hero; k++) await p.pump(1, 100);
  g = two;
  for (const [name, turn, n] of [['walk-front', 35, 9], ['walk-side', 90, 5], ['walk-back', 200, 5], ['walk-back-2', 160, 5]]) {
    for (let k = 0; k < n; k++) W.TownLife.animate(two, { walking: true, speed: 1.4 }, 0.07);
    await shot(name, turn, 3.6, 0.95, 36);
  }
  g = real;
  check('no page errors', !p.errs.length, p.errs.slice(0, 3).join(' | '));
  console.log(`${Object.keys(sizes).length} pictures in ${out}`); process.exit(bad ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
