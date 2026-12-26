#!/usr/bin/env node
/*
 * The grown plants (tools/plants/) in the running 3D game beside the ones built in the
 * page, photographed with no browser (page.cjs): each plant beside today's, standing in
 * the game's own light; the land's own wood, before and after, from the same spots; and
 * what each costs to draw at every detail level. Look at every picture before showing anybody.
 *
 *   xvfb-run -a node tools/nobrowser/plants-proof.cjs <folder for the pictures> [live|pairs|small|close|species|wood|weigh ...]
 */
const { open } = require('./page.cjs'), fs = require('fs'), path = require('path');
const out = process.argv[2] || path.join(__dirname, '../../docs/world/proofs/plants'), jobs = process.argv.slice(3);
const doing = (j) => !jobs.length || jobs.includes(j);
fs.mkdirSync(out, { recursive: true });
let bad = 0; const check = (n, ok, x) => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${n}${x ? ` - ${x}` : ''}`); if (!ok) bad++; };
const DATA = path.join(__dirname, '../../data'), json = (f) => JSON.parse(fs.readFileSync(path.join(DATA, f)));
const EYE = json('components.json').world.eyeHeight, MODELS = Object.keys(json('components.json').world.flora.sculpted.models).filter((id) => !/^crop-/.test(id) && (!process.env.ONLY || process.env.ONLY.split(',').includes(id))); // ONLY=beech,baobab looks at those alone

async function game(plants, detail) {
  const p = await open(`?seed=6&hero=athena${plants ? `&plants=${plants}` : ''}`, { w: 1280, h: 800, store: { 'game1.world.tutorial': '{"on":false}', 'game1.world.detail': detail || 'normal', 'game1.world.weather': 'clear' } });
  const W = p.W, cur = () => W.World.current;
  for (let k = 0; k < 60 && !cur(); k++) await p.pump(1, 100);
  for (let k = 0; k < 40; k++) { if (cur().skipDice) cur().skipDice(); await p.pump(1, 60); }
  const woods = () => { const l = []; cur().scene.traverse((o) => { if (o.userData.sculpted) l.push(o); }); return l; };
  if (plants !== 'built') for (let k = 0; k < 100 && new Set(woods().map((g) => g.userData.sculpted)).size < 3; k++) await p.pump(1, 100);
  await p.pump(5, 50);
  const look = async (x, z, yaw, up, pitch, fov, file) => {
    const put = () => { cur().camera.fov = fov; cur().camera.updateProjectionMatrix(); Object.assign(cur().you, { x, z, yaw, pitch: pitch || 0, lift: (up || EYE) - EYE }); };
    for (let k = 0; k < 4; k++) { put(); await p.pump(1, 40); } put(); await p.pump(1, 20);
    if (file) p.png(path.join(out, file));
  };
  return { p, W, T: W.THREE, cur, woods, look };
}

/* Somewhere open near a point, and the way to look from it that sees furthest between the trunks. */
function open_(at, x, z) {
  let best = null;
  for (let k = 0; k < 400; k++) { const a = k * 2.4, r = 0.9 * Math.sqrt(k), px = x + Math.cos(a) * r, pz = z + Math.sin(a) * r, d = Math.min(...at.map(([u, v]) => Math.hypot(u - px, v - pz))) - r * 0.08; if (!best || d > best.d) best = { d, x: px, z: pz }; }
  let way = null;
  for (let k = 0; k < 48; k++) { const yaw = (k / 48) * Math.PI * 2, fx = Math.sin(yaw), fz = Math.cos(yaw); let clear = 30; for (const [u, v] of at) { const f = (u - best.x) * fx + (v - best.z) * fz, s = Math.abs((u - best.x) * fz - (v - best.z) * fx); if (f > 0 && f < clear && s < 0.22 * f + 1.6) clear = f; } if (!way || clear > way.clear) way = { clear, yaw }; }
  return [best.x, best.z, way.yaw];
}

(async () => {
  if (doing('live')) { // the game exactly as a player gets it: no word after the address
    const g = await game(''), at = g.woods().flatMap((w) => w.userData.at), ids = [...new Set(g.woods().map((w) => w.userData.sculpted))], waiting = json('components.json').world.flora.sculpted.models;
    check('a player sees the grown plants', at.length > 0, `${at.length} plants: ${ids.join(', ')}`); check('and none still waiting for a yes', !ids.some((id) => waiting[id].waiting));
    await g.look(0, 26, 0, 1.7, 0.06, 62, 'live-town.png'); const [x, z, yaw] = open_(at, 60, 30); await g.look(x, z, yaw, 1.7, 0.06, 62, 'live-wood.png');
    check('no page errors (live)', !g.p.errs.length, g.p.errs.slice(0, 3).join(' | '));
  }
  if (doing('wood')) {
    const near = { wood: [60, 30], edge: [-40, 60], far: [10, 90] }; let spots = null;
    for (const which of ['new', 'built']) {
      const g = await game(which);
      if (!spots) { const at = g.woods().flatMap((w) => w.userData.at); spots = Object.entries(near).map(([n, p]) => [n, ...open_(at, ...p)]).concat([['town', 0, 26, 0]]); }
      for (const [name, x, z, yaw] of spots) await g.look(x, z, yaw, 1.7, 0.06, 62, `${name}-${which}.png`);
      if (which === 'new') { const t = g.woods().flatMap((w) => w.userData.tally()); check('the grown plants stand', t.length > 0, `${t.length} draws, ${Math.round(t.reduce((n, m) => n + m.plants * m.triangles, 0) / 1000)}k triangles`); }
      check(`no page errors (${which})`, !g.p.errs.length, g.p.errs.slice(0, 3).join(' | '));
    }
  }
  if (doing('pairs')) {
    const g = await game('new'), F = g.W.Flora, flora = json('flora.json').species, x0 = -4, z0 = 28, evergreen = (id) => { const sp = flora.find((s) => s.id === id); return sp.evergreen || sp.kind === 'weed'; };
    /* every one in the first round's leaf, and those that lose their leaves again in winter */
    const years = Array.from({ length: json('rules.json').victory.gameLengthRounds }, (_, k) => F.seasonOf(k + 1, 40)), summer = years[0], winter = years.find((s) => s.id === 'winter');
    for (const [id, season] of [...MODELS.map((id) => [id, summer]), ...MODELS.filter((id) => !evergreen(id)).map((id) => [id, winter])]) {
      const sp = flora.find((s) => s.id === id), h = F.stageHeight(sp), U = F.swayUniforms(g.T);
      const wide = Math.max(h, 0.7) * ({ lentisk: 1.75, rosemary: 1.5, oleander: 1.35, 'stone-pine': 1.15, baobab: 1.1 }[id] || 1.02), dist = wide * 2.05, eye = Math.max(0.5, Math.min(1.7, h * 0.55));
      const item = (s, k) => ({ sp: s, x: x0 + k * wide * 0.52, z: z0, y: 0, h, turn: 0.7, d: 5 }), group = new g.T.Group();
      g.W.FloraForm.arrive(id);
      group.add(F.plant(g.T, [item({ ...sp, model: undefined }, -1)], U, season, 'normal'), F.plant(g.T, [item(sp, 1)], U, season, 'normal'));
      await g.look(x0, z0, 0, eye, 0, 44); group.position.y = g.cur().camera.position.y - eye; // on the ground there
      g.cur().scene.add(group); for (let k = 0; k < 10; k++) await g.p.pump(1, 60);
      await g.look(x0, z0 - dist, 0, eye, Math.atan((h * 0.5 - eye) / dist), 44, `pair-${id}${season === winter ? '-winter' : ''}.png`); g.cur().scene.remove(group);
    }
    check('no page errors (pairs)', !g.p.errs.length, g.p.errs.slice(0, 3).join(' | '));
  }
  if (doing('small')) { // the two files of every model: the whole one on the LEFT, the small one a phone wears on the RIGHT
    const g = await game('new'), F = g.W.Flora, FF = g.W.FloraForm, flora = json('flora.json').species, x0 = -4, z0 = 28, summer = F.seasonOf(1, 40);
    for (const id of MODELS) {
      const sp = flora.find((s) => s.id === id), h = F.stageHeight(sp), U = F.swayUniforms(g.T), wide = Math.max(h, 0.7) * (sp.kind === 'shrub' ? 1.6 : 1.1), dist = wide * 2.05, eye = Math.max(0.5, Math.min(1.7, h * 0.55)), group = new g.T.Group();
      for (const [level, k] of [['normal', 1], ['low', -1]]) { FF.arrive(`${id}|${level}`); group.add(F.plant(g.T, [{ sp, x: x0 + k * wide * 0.52, z: z0, y: 0, h, turn: 0.7, d: 5 }], U, summer, level)); for (let k2 = 0; k2 < 12; k2++) await g.p.pump(1, 60); }
      await g.look(x0, z0, 0, eye, 0, 44); group.position.y = g.cur().camera.position.y - eye; g.cur().scene.add(group);
      await g.look(x0, z0 - dist, 0, eye, Math.atan((h * 0.5 - eye) / dist), 44, `small-${id}.png`); g.cur().scene.remove(group);
    }
    check('no page errors (small)', !g.p.errs.length, g.p.errs.slice(0, 3).join(' | '));
  }
  if (doing('close')) for (const which of ['', 'new']) { // a leaf's length away, as the game has it now and as it would be: look for streaks and cards seen edge-on
    const g = await game(which), F = g.W.Flora, flora = json('flora.json').species, x0 = -4, z0 = 28, summer = F.seasonOf(1, 40);
    for (const id of MODELS.filter((m) => which || !json('components.json').world.flora.sculpted.models[m].waiting)) {
      const sp = flora.find((s) => s.id === id), h = F.stageHeight(sp), up = h > 4 ? h * 0.72 : h * 0.6, group = new g.T.Group(); g.W.FloraForm.arrive(id); group.add(F.plant(g.T, [{ sp, x: x0, z: z0, y: 0, h, turn: 0.7, d: 5 }], F.swayUniforms(g.T), summer, 'normal'));
      await g.look(x0, z0, 0, 1.7, 0, 44); group.position.y = g.cur().camera.position.y - 1.7; g.cur().scene.add(group); for (let k = 0; k < 10; k++) await g.p.pump(1, 60);
      await g.look(x0, z0 - (h > 4 ? h * 0.62 : h * 1.1), 0, up, 0, 44, `close-${id}${which ? '-new' : ''}.png`); g.cur().scene.remove(group);
    }
    check(`no page errors (close ${which || 'today'})`, !g.p.errs.length, g.p.errs.slice(0, 3).join(' | '));
  }
  if (doing('species')) { // every species in each waiting model, four to a picture, in leaf and in winter: a model that suits its own species may not suit another
    const g = await game('new'), F = g.W.Flora, flora = json('flora.json').species, x0 = -4, z0 = 28, S = json('components.json').world.flora.sculpted.models;
    const years = Array.from({ length: json('rules.json').victory.gameLengthRounds }, (_, k) => F.seasonOf(k + 1, 40)), show = async (name, list, season) => {
      const hs = list.map((sp) => F.stageHeight(sp)), top = Math.max(...hs), wide = Math.max(...list.map((sp, k) => hs[k] * (/shrub/.test(sp.form) ? 1.5 : sp.form === 'umbrella' ? 1.1 : 0.62))), all = wide * list.length, dist = Math.max(all / 1.29, top / 0.7), eye = Math.max(0.5, Math.min(1.7, top * 0.55)), group = new g.T.Group();
      g.W.FloraForm.arrive(name);
      group.add(F.plant(g.T, list.map((sp, k) => ({ sp, x: x0 + (k - (list.length - 1) / 2) * wide, z: z0, y: 0, h: hs[k], turn: 0.7 + k, d: 5 })), F.swayUniforms(g.T), season, 'normal'));
      await g.look(x0, z0, 0, eye, 0, 44); group.position.y = g.cur().camera.position.y - eye; g.cur().scene.add(group); for (let k = 0; k < 10; k++) await g.p.pump(1, 60);
      await g.look(x0, z0 - dist, 0, eye, Math.atan((top * 0.5 - eye) / dist), 44, `species-${name}.png`); g.cur().scene.remove(group); console.log(`species-${name}: right to left ${list.map((s) => s.id).join(', ')}`);
    };
    for (const id of MODELS.filter((m) => S[m].waiting || process.env.ONLY)) {
      const wear = flora.filter((s) => s.model === id), drop = wear.filter((s) => !s.evergreen);
      for (let k = 0; k < wear.length; k += 4) await show(`${id}-${k / 4 + 1}`, wear.slice(k, k + 4), years[0]);
      if (drop.length) await show(`${id}-winter`, drop.slice(0, 4), years.find((s) => s.id === 'winter'));
    }
    check('no page errors (species)', !g.p.errs.length, g.p.errs.slice(0, 3).join(' | '));
  }
  // what a thing costs to draw: how many separate things, and how many triangles, counting only the copy that is showing
  const cost = (o) => { let draws = 0, tri = 0; o.updateMatrixWorld(true); o.traverseVisible((m) => { if (!m.isMesh || m.material.visible === false) return; for (let q = m.parent; q; q = q.parent) if (q.isLOD && q.levels[0].object !== m.parent && q.levels.some((l) => l.object === m.parent)) return; draws++; tri += (m.isInstancedMesh ? m.count : 1) * (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3; }); return { draws, tri }; };
  if (doing('crops')) for (const detail of ['normal', 'low']) { // every crop's bed as a seedling, half grown and ripe, today's beside the built one, and what each costs to draw
    const g = await game('', detail), TL = g.W.TownLife, F = g.W.GameData.raw.components.townLife.field, all = F.crops, x0 = -4, z0 = 28;
    for (const id of Object.keys(all).filter((c) => !c.startsWith('$') && (!process.env.ONLY || process.env.ONLY.split(',').includes(c)))) for (const [name, left] of [['seedling', 5], ['half', 2.4], ['ripe', 0]]) {
      const crop = { crop: id, rounds: 6, roundsLeft: left }, group = new g.T.Group(), fresh = TL.field(g.T, crop); fresh.position.x = 3; F.crops = {}; const old = TL.field(g.T, crop); F.crops = all; old.position.x = -3; group.add(fresh, old);
      await g.look(x0, z0, 0, 1.7, 0, 44); group.position.set(x0, g.cur().camera.position.y - 1.7, z0); g.cur().scene.add(group); for (let k = 0; k < 10; k++) await g.p.pump(1, 60);
      const tall = (fresh.userData.topM || 1) > 2; const a = cost(fresh), b = cost(old);
      if (detail === 'normal' || name === 'ripe') { await g.look(x0, z0 - (tall ? 9.5 : 8), 0, tall ? 2 : 2.4, tall ? -0.05 : -0.24, 44, `crop-${id}-${name}${detail === 'low' ? '-low' : ''}.png`); if (detail === 'normal') await g.look(x0 + 3, z0 - 3.6, 0, tall ? 1.8 : 1.2, tall ? 0 : -0.22, 44, `crop-${id}-${name}-close.png`); }
      check(`${detail} ${id} ${name}: grown bed takes no more separate draws than the built one`, fresh.children.length && a.draws <= b.draws, `${a.draws} draws ${Math.round(a.tri)} triangles, was ${b.draws} draws ${Math.round(b.tri)}`); g.cur().scene.remove(group);
    }
    check(`no page errors (crops ${detail})`, !g.p.errs.length, g.p.errs.slice(0, 3).join(' | '));
  }
  const total = {};
  if (doing('weigh')) for (const detail of ['low', 'normal', 'high']) for (const which of ['built', 'new']) {
    const g = await game(which, detail); let count = 0, tri = 0, draws = 0, pic = new Set(); const plants = new Set();
    g.cur().scene.traverse((o) => { if (o.userData.count && o.type === 'Group') { count = o.userData.count; plants.add(o); } });
    await g.look(0, 26, 0, 1.7, 0, 62);
    for (const p of plants) p.traverse((m) => { if (!m.isInstancedMesh || !m.count) return; draws++; tri += m.count * (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3; const t = m.material.map; if (t) pic.add(t); });
    const bytes = [...pic].reduce((n, t) => n + t.image.width * t.image.height * ({ 1028: 1, 1030: 2 }[t.format] || 4) * 1.33, 0);
    const t0 = process.hrtime.bigint(); for (let k = 0; k < 5; k++) await g.p.pump(1, 16); const ms = Number(process.hrtime.bigint() - t0) / 5e6;
    const kinds = Object.keys(g.W.GameData.raw.components.townLife.field.crops).filter((c) => !c.startsWith('$')), bed = (crop) => g.W.TownLife.field(g.T, { crop, rounds: 6, roundsLeft: 0 }); kinds.forEach(bed);
    for (let k = 0; k < 30; k++) { await new Promise((r) => setTimeout(r, 100)); await g.p.pump(1, 60); }
    const beds = kinds.map((crop) => cost(bed(crop))).reduce((n, c) => ({ draws: n.draws + c.draws, tri: n.tri + c.tri }), { draws: 0, tri: 0 });
    total[which] = { draws: draws + beds.draws, tri: tri + beds.tri };
    console.log(`${detail.padEnd(6)} ${which.padEnd(5)} five ripe beds: ${beds.draws} draws, ${Math.round(beds.tri)} triangles; wood and beds together ${total[which].draws} draws, ${Math.round(total[which].tri / 1000)}k triangles`);
    console.log(`${detail.padEnd(6)} ${which.padEnd(5)} ${count} plants, ${draws} draws, ${Math.round(tri / 1000)}k triangles, ${(bytes / 1048576).toFixed(1)} MB of pictures, ${ms.toFixed(0)} ms a picture here (no graphics card)`);
    if (which === 'new') check(`${detail}: the wood and all five beds are no heavier grown than built`, total.new.draws <= total.built.draws && total.new.tri <= total.built.tri, `${total.new.draws} draws and ${Math.round(total.new.tri / 1000)}k triangles, was ${total.built.draws} and ${Math.round(total.built.tri / 1000)}k`);
    check(`no page errors (${detail} ${which})`, !g.p.errs.length, g.p.errs.slice(0, 3).join(' | '));
  }
  console.log(`pictures in ${out}`); process.exit(bad ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
