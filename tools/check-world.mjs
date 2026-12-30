#!/usr/bin/env node
/**
 * The 3D world's game, checked without a browser (ROADMAP steps 5 and 6):
 * a game kept by docs/world/ replays to the same end, computer players
 * (docs/js/bots.js) play a whole game through the table, and going away on
 * standing orders turns exactly the days asked for. Nothing here is a game.
 *
 *   node tools/check-world.mjs
 */
import { readFileSync, readdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/bots.js', 'docs/js/worldgame.js', 'docs/js/botcharacter.js', 'docs/js/surfaces.js', 'docs/js/sky.js', 'docs/js/words.js', 'docs/js/scorenotes.js', 'docs/js/paper.js', 'docs/js/jobsheet.js', 'docs/js/townlife.js', 'docs/js/groundwork.js', 'docs/js/traffic.js', 'docs/js/journey.js', 'docs/js/scenelife.js', 'docs/js/magic.js', 'docs/js/monsterform.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { Engine: E, GameData: D, Table: T, Bots: B, WorldGame: G, BotCharacter: BC, Surfaces: S, Sky: K, Words: W, ScoreNotes: SN, Paper: P, JobSheet: J, TownLife: TL, GroundWork: GW, Traffic: TF, Journey: JY, SceneLife: SL, Magic: MG, MonsterForm: MF } = shim;
const LENGTH = D.rules.victory.gameLengthRounds;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

{ // every game kept by the 3D page replays to the end it recorded
  const dir = join(ROOT, 'docs/playtests');
  for (const f of readdirSync(dir).filter((x) => x.endsWith('.json'))) {
    const rec = JSON.parse(readFileSync(join(dir, f), 'utf8'));
    if (rec.tool !== 'docs/world') continue;
    /* A game played before a rule it would now meet changed (the event deck, R-100) is kept,
       and replays only on the commit it names (docs/playtests/README.md). */
    if (rec.replaysOn) { console.log(`kept ${f} - replays only on commit ${rec.replaysOn}`); continue; }
    const t = G.replay(rec.game);
    const got = T.scores(t).map((s) => [s.name, s.total]);
    check(`${f} replays to the recorded end`, JSON.stringify(got) === JSON.stringify(rec.result.scores) && t.round === rec.result.round && t.phase === rec.result.phase, JSON.stringify(got));
  }
}
{ // computer players play a whole game through Table.act, three at two places
  const bots = G.botsFor('vale', 2, true);
  /* Seed 8 (seed 4 until every market seated arcane herbs from the start, P-84, which moved the dice): whether a computer player at the far place gets a market up, sells
     there and lays road is a matter of the dice - about a third of the seeds
     since the deck is dealt from its copies (R-100), and since each computer
     player plays its character's temperament (5.6) - and this checks that it CAN
     happen through the table, not that it always does. */
  const t = T.newTable({ seed: 8, seats: bots.map((b) => ({ peopleId: b.people, name: b.name, place: b.place })) });
  let moves = 0, refused = 0;
  const kinds = {};
  for (let day = 0; day < LENGTH + 2 && t.phase === 'actions'; day++) {
    for (let i = 0; i < t.seats.length; i++) moves += B.playDay(T, t, i, (a) => { kinds[a.kind] = (kinds[a.kind] || 0) + 1; });
  }
  for (const s of t.seats) refused += s.town.log.filter((l) => l.kind === 'bad' && /Unknown action/.test(l.text)).length;
  check(`three computer players play all ${LENGTH} rounds`, t.phase === 'over' && t.round === LENGTH, `round ${t.round}, ${t.phase}`);
  check('every computer player made moves and built something', t.seats.every((s) => s.town.buildings.length > 2), t.seats.map((s) => s.town.buildings.length).join(','));
  check('no computer player made a move the table does not know', refused === 0);
  check('a market was built at the far place, so a trader has a board there', t.seats.some((s) => s.place === 'harbour' && E.ownedBuilding(s.town, 'market')));
  /* R-92: a computer player answers the cards put to it, rather than letting every one lapse */
  const answered = t.seats.flatMap((s) => s.town.log).filter((l) => /^[^(]*: [^(]*$/.test(l.text) && !/not answered by nightfall/.test(l.text) && /^(Smuggling Ring|Boar in the Fields|Border Dispute|Mercenaries for Hire|Migrants|Travelling Master|Wandering Wizard|Letter of Marque|The Aerial Post|The Sign of the Green Man|Mead Run|The Frame-Breakers|The Dragon's Tithe): /.test(l.text));
  check('computer players answer cards', (kinds.choose || 0) > 0 && answered.length > 0, `${kinds.choose || 0} answers`);
  /* and sends a trader with a light, dear good and sells it at the far board (seed 8) */
  const soldAway = t.seats.some((s) => s.town.log.some((l) => new RegExp(`^${t.seats.find((x) => x.place !== s.place).place}: Sold`).test(l.text)));
  check('a computer player sends a trader and sells at the far board', (kinds.trip || 0) > 0 && soldAway, `${kinds.trip || 0} trips tried`);
  check('a computer player lays road on the route it trades along (R-84)', (kinds.lay || 0) > 0 && (t.roads['vale-harbour'] || []).some((o) => o !== null), `${kinds.lay || 0} hexes`);
}
{ // a lair where a leg ends: no inn, the bot founds one; with an inn and the fee, the trader goes with an escort and the lair turns away (Law 11.3.2A)
  const mk = () => {
    const t = T.newTable({ seed: 2, seats: [{ peopleId: 'human', name: 'A', place: 'vale' }, { peopleId: 'human', name: 'B', place: 'harbour' }] });
    t.round = 3; /* a market at each end */
    for (const s of t.seats) { s.town.buildings.push({ id: 'market', uid: 'm' + s.place }); s.town.workers = 4; s.town.unrest = 0; s.town.stock = { grain: 30, 'arcane-herb': 20, sack: 2, barrel: 1, lumber: 10, stone: 4, ironware: 1, water: 1 }; s.town.coin = 200; }
    t.seats[0].town.buildings = t.seats[0].town.buildings.filter((b) => b.id !== 'market'); /* no board at home: any price will do */
    t.lairs = [{ id: 'x', name: 'wolves', strength: 2, route: 'vale-harbour', hex: 2, place: 'vale', from: 'test' }];
    return t;
  };
  let t = mk(), s = t.seats[0];
  s.town.buildings = s.town.buildings.filter((b) => b.id !== 'inn');
  check('with no inn a bot does not send a trader into a lair', B.tripPlan(T, t, 0) === null);
  s.town.sites = [];
  const moved = B.roadMoves(T, t, 0);
  check('a bot founds an inn when a lair stands where a leg ends', moved > 0 && s.town.sites.some((x) => x.id === 'inn'), JSON.stringify(s.town.sites.map((x) => x.id)));
  t = mk(); s = t.seats[0];
  s.town.buildings.push({ id: 'inn', uid: 'i1' });
  const plan = B.tripPlan(T, t, 0);
  check('with an inn and the fee a bot hires an escort for the lair', plan && plan.escort === 'thug', JSON.stringify(plan));
  const r = T.act(t, 0, plan), out = s.town.trader;
  check('the table plays the trip with the hireling, who is paid and goes along', r.ok && out && out.escort && out.escort.id === 'thug' && s.town.coin === 200 - 20, `coin ${s.town.coin}`);
  shim.TableEvents.discover(t, 0, out, 2);
  check('an escort turns the lair away, and the pack is whole', /turns away from the Thug/.test(s.town.log[s.town.log.length - 1].text) && t.lairs.length === 1);
}
{ // a bot's answer to an offer follows its one rule: take it when it can pay and is short of what it gives
  const t = T.newTable({ seed: 3, seats: [{ peopleId: 'human', name: 'A', place: 'vale' }, { peopleId: 'dwarf', name: 'B', place: 'vale' }] });
  const town = t.seats[0].town;
  town.coin = 200; town.specialists = []; town.workers = 3;
  check('a bot with coin and no specialist takes the travelling master', B.answer(t, 0, { card: 'master-craftsman' }) === 1);
  town.coin = 10;
  check('a bot that cannot pay passes it', B.answer(t, 0, { card: 'master-craftsman' }) === 2);
  check('a forced choice takes the first branch (R-83)', B.answer(t, 0, { card: 'dragons-tithe', forced: true }) === 1);
  check('a bot passes a ship\'s contract it cannot use', B.answer(t, 0, { card: 'letter-of-marque' }) === 2);
}
{ // the simulator and a computer player at a table play the same strategy
  const a = E.newGame({ peopleId: 'human', seed: 5 });
  E.startRound(a);
  const want = B.intent(a);
  check('a computer player says what it wants before it does it', want && typeof want.kind === 'string', JSON.stringify(want));
}
{ // going away for three days with a computer player beside you turns three days, and the next move brings you back
  const t = T.newTable({ seed: 12, seats: [{ peopleId: 'human', name: 'You', place: 'vale' }, { peopleId: 'dwarf', name: 'Bot', place: 'vale' }] });
  T.act(t, 0, { kind: 'orders', jobs: ['forage'] });
  const from = t.round;
  T.act(t, 0, { kind: 'away' });
  /* each day the page plays the others' day, and the last pass brings the night */
  for (let d = 0; d < 3 && t.phase === 'actions'; d++) B.playDay(T, t, 1);
  check('three days away is three nights', t.round === from + 3, `round ${from} to ${t.round}`);
  check('the orders were played at dusk', t.seats[0].town.log.some((l) => /standing orders played/.test(l.text)));
  T.act(t, 0, { kind: 'job', id: 'forage' });
  check('the first move back clears away', t.seats[0].away === false);
}

{ // every building surface draws, at every detail level's size, and far off is still its own wash
  const kit = D.raw.components.buildingModel, surf = Object.entries(kit.surfaces).filter(([k]) => k[0] !== '$');
  const used = new Set(D.raw.buildings.buildings.flatMap((b) => (b.model?.parts || []).flatMap((p) => [p.mat, p.roofMat]).filter(Boolean)));
  check('every surface names a material with a wash and a pattern surfaces.js draws', surf.every(([m, s]) => kit.materials[m] && S.PATTERNS.includes(s.pattern)), surf.filter(([m, s]) => !kit.materials[m] || !S.PATTERNS.includes(s.pattern)).map(([m]) => m).join(', '));
  check('every material a building is made of has a surface', [...used].every((m) => m === 'ink' || kit.surfaces[m]), [...used].filter((m) => m !== 'ink' && !kit.surfaces[m]).join(', '));
  /* The mipmap a far wall is drawn with is the texture's average: it must stay the material's own wash, or a town changes colour as you walk away from it. */
  const far = [];
  for (const [m, s] of surf) {
    const out = S.draw(s, kit.materials[m], 64), sum = [0, 0, 0];
    for (let i = 0; i < out.colour.length; i += 4) for (let k = 0; k < 3; k++) sum[k] += out.colour[i + k];
    const want = [1, 3, 5].map((i) => parseInt(kit.materials[m].slice(i, i + 2), 16)), got = sum.map((x) => x / (out.colour.length / 4));
    const off = Math.max(...got.map((g, k) => Math.abs(g - want[k])));
    if (off > 24) far.push(`${m} ${Math.round(off)}`);
  }
  check('far off, every surface averages to within 24/255 of its own wash', far.length === 0, far.join(', '));
}
{ // the animals' and people's bodies (docs/js/bodyform.js): each surface draws, carries no pen, and far off is its own grey, which a part's colour tints
  const bs = D.raw.components.bodySurfaces, entries = Object.entries(bs).filter(([k, v]) => k[0] !== '$' && v && v.pattern);
  check('every body surface names a pattern surfaces.js draws and says how often it repeats', entries.every(([, v]) => S.PATTERNS.includes(v.pattern) && Array.isArray(v.repeat) && v.repeat.length === 2));
  check('every detail level says how round a body is', Object.keys(D.raw.components.buildingModel.detail.levels).every((l) => Array.isArray(bs.segments[l]) && bs.segments[l].length === 2));
  { const dt = D.raw.components.buildingModel.detail, ph = dt.auto.phone, names = Object.keys(dt.levels);
    check('a phone starts auto at a real detail level, lower than a computer\'s', ph && dt.levels[ph.startAt] && names.indexOf(ph.startAt) < names.indexOf(dt.auto.startAt), ph && ph.startAt);
    check('a phone never draws sharper than the sharpest level, and auto climbs only when it keeps up with the screen', ph.maxPixelRatio > 0 && ph.maxPixelRatio <= Math.max(...names.map((n) => dt.levels[n].pixelRatio)) && dt.auto.fastFrameMs < dt.auto.slowFrameMs);
    const src = readFileSync(join(ROOT, 'docs/js/world.js'), 'utf8');
    check('auto trims the pixels of a huge window before it gives up the real ground, and never a phone\'s or a full HD one\'s', dt.auto.enoughMegapixels > 1920 * 1080 / 1e6 && D.raw.ground.real.tooSlowMs > dt.auto.slowFrameMs * 2 && src.indexOf('!trimmed && avg >') > 0 && src.indexOf('!trimmed && avg >') < src.indexOf('crawls + 1'));
    check('the world spots a phone and starts it at its own level', /auto\.phone/.test(src) && /autoStart/.test(src) && /fellFrom/.test(src)); }
  check('every detail level says how fine the sun\'s shadow is', Object.values(D.raw.components.buildingModel.detail.levels).every((l) => Number.isInteger(l.shadowPx)));
  const far = [], GREY = '#B4B4B4';
  for (const [k, v] of entries) {
    const out = S.draw(v, GREY, 64, { hatch: false }), sum = [0, 0, 0];
    for (let i = 0; i < out.colour.length; i += 4) for (let c = 0; c < 3; c++) sum[c] += out.colour[i + c];
    const off = Math.max(...sum.map((x) => Math.abs(x / (out.colour.length / 4) - 0xB4)));
    if (off > 24) far.push(`${k} ${Math.round(off)}`);
  }
  check('far off, every body surface averages to within 24/255 of the grey it is drawn in', far.length === 0, far.join(', '));
}
{ // a `$note` in data/ is written for whoever builds the game: no panel or view reads one out to a player
  const seen = ['docs/world/index.html', ...readdirSync(join(ROOT, 'docs/js')).filter((f) => f.endsWith('.js')).map((f) => `docs/js/${f}`)].filter((f) => /\w\.\$note\b/.test(readFileSync(join(ROOT, f), 'utf8')));
  check('no page shows a player a $note', seen.length === 0, seen.join(', '));
}
{ // the sculpted bodies cost no more than they must: one skeleton a body, and a ball round each skin the renderer can leave out by (docs/js/bodyform.js)
  const m = { exports: {} }; new Function('module', 'exports', readFileSync(join(ROOT, 'docs/world/vendor/three.min.js'), 'utf8')).call(globalThis, m, m.exports);
  const T = m.exports.Scene ? m.exports : globalThis.THREE, box = {}; new Function('window', readFileSync(join(ROOT, 'docs/js/bodyform.js'), 'utf8'))(box);
  const root = new T.Group(), bones = [new T.Bone(), new T.Bone()]; bones[0].add(bones[1]); bones[1].position.y = 1; root.add(bones[0]); root.updateMatrixWorld(true);
  const skin = (y, own) => { const g = new T.BoxGeometry(100, 100, 100).translate(0, y, 0), n = g.attributes.position.count; g.setAttribute('skinIndex', new T.Uint16BufferAttribute(new Uint16Array(n * 4), 4)); g.setAttribute('skinWeight', new T.Float32BufferAttribute(new Float32Array(n * 4).map((v, i) => (i % 4 ? 0 : 1)), 4));
    const s = new T.SkinnedMesh(g); s.scale.setScalar(0.01); s.frustumCulled = false; root.add(s); s.updateMatrixWorld(true); const k = new T.Skeleton(bones); if (own) k.boneInverses[1].makeTranslation(0, 5, 0); s.bind(k, s.matrixWorld); return s; };
  const a = skin(50), b = skin(150), c = skin(50, true);
  box.BodyForm.sculpted(T, root); box.BodyForm.oneSkeleton(root);
  check('the skins of one sculpted body share a skeleton, and one at another rest keeps its own', a.skeleton === b.skeleton && c.skeleton !== a.skeleton);
  const ball = a.geometry.boundingSphere.clone().applyMatrix4(a.matrixWorld);
  check('a sculpted body has a ball round all of it, twice its width, to be left out by when it is out of sight', a.frustumCulled && Math.abs(ball.center.y - 1) < 1e-6 && Math.abs(ball.radius - Math.sqrt(6)) < 1e-6, `${ball.center.y} ${ball.radius}`);
  check('every animal and person is loaded and cloned through them', ['wildlife', 'townlife'].every((f) => { const src = readFileSync(join(ROOT, `docs/js/${f}.js`), 'utf8'); return /BodyForm\.sculpted\(THREE, gltf\.scene\)/.test(src) && src.split('SkeletonUtils.clone(').length === src.split('oneSkeleton(THREE.SkeletonUtils.clone(').length; }));
}
{ // the realistic ground (docs/js/groundform.js): every cover has its surface, its pictures and its say on what stands on it, and every Detail level its size
  const g = D.raw.ground, R = g.real, dir = join(ROOT, 'docs/world/ground/surfaces'), shelf = readdirSync(dir), levels = Object.keys(D.raw.components.buildingModel.detail.levels), box = {};
  new Function('window', readFileSync(join(dir, 'surfaces.js'), 'utf8'))(box);
  const ids = [...g.covers.filter((c) => !c.developed && c.id !== 'water').map((c) => c.id), 'track'], sizes = [...new Set(levels.flatMap((l) => [R.levels[l].colour, R.levels[l].relief]))];
  const lost = ids.flatMap((id) => sizes.flatMap((px) => [`${id}-colour-${px}.webp`, `${id}-height-${px}.webp`])).filter((f) => !shelf.includes(f));
  check('every kind of ground has its pictures at every size a detail level asks for', lost.length === 0, lost.join(', '));
  check('every kind of ground says how it looks, how high it stands and what grows on it', ids.every((id) => R.covers[id] && R.bits.covers[id] && box.GroundSurfaces[id] && box.GroundSurfaces[id].metres > 0), ids.filter((id) => !(R.covers[id] && R.bits.covers[id] && box.GroundSurfaces[id])).join(', '));
  check('every detail level sizes the realistic ground and what stands on it, the lightest least', levels.every((l) => R.levels[l] && R.bits.levels[l]) && R.levels[levels[0]].colour <= R.levels[levels[levels.length - 1]].colour && R.bits.levels[levels[0]].reachM < R.bits.levels[levels[levels.length - 1]].reachM);
  const heavy = levels.map((l) => [l, ids.reduce((sum, id) => sum + [`${id}-colour-${R.levels[l].colour}.webp`, `${id}-height-${R.levels[l].colour}.webp`].reduce((t, f) => t + (shelf.includes(f) ? readFileSync(join(dir, f)).length : 0), 0), 0)]);
  /* the banks a model brings with it wear the land: the square named in components.json is still the one its builder paints `ground` in */
  const W = D.raw.components.world, tile = (f) => { const [a, b, c, d] = readFileSync(join(ROOT, 'tools/blender', f), 'utf8').match(/"ground": \((\d+), (\d+), (\d+), (\d+)\)/).slice(1).map((v) => v / 512); return [a, 1 - d, c, 1 - b].join(); };
  check('the castle\'s banks and the hill over the maze know which part of their picture is ground', W.castle.earth.join() === tile('build_castle.py') && W.labyrinth.earth.join() === tile('labyrinth_kit.py'), `${tile('build_castle.py')} | ${tile('labyrinth_kit.py')}`);
  check('a blank sheet of the road frays into the land well inside its own middle', W.unknown.fray.reachM > 0 && W.unknown.fray.softM > 0 && W.unknown.fray.reachM + W.unknown.fray.softM < (W.hexRadius || 30) / 2, JSON.stringify(W.unknown.fray));
  check('all nine surfaces together weigh under 1.2 MB on a phone', heavy[0][1] < 1.2e6, `${(heavy[0][1] / 1e6).toFixed(2)} MB`);
}
{ // the ground's surfaces, and the road's track: each draws, and far off is still the wash it is laid over
  const g = D.raw.ground, terrains = D.raw.terrain.terrains, road = D.raw.components.world.road;
  for (const f of ['docs/js/ground.js']) new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, f), 'utf8')} }`).call(shim, shim, undefined);
  const wash = shim.Ground.washes(g, terrains), hex = (rgb) => '#' + rgb.map((v) => Math.round(v).toString(16).padStart(2, '0')).join('');
  const laid = g.covers.map((c, k) => [c, k]).filter(([c]) => c.surface);
  check('every cover but the built-over has a surface underfoot', g.covers.every((c) => c.developed || c.surface), g.covers.filter((c) => !c.developed && !c.surface).map((c) => c.id).join(', '));
  check('every ground surface, and the road\'s, names a pattern surfaces.js draws', [...laid.map(([c]) => c.surface), road.surface].every((s) => S.PATTERNS.includes(s.pattern)));
  check('every detail level of the world says how many times the ground lays its surfaces', Object.keys(D.raw.components.buildingModel.detail.levels).every((l) => Number.isInteger(g.detail.levels[l])));
  const far = [];
  const away = (s, w, name) => {
    const out = S.draw(s, w, 64, { hatch: false }), sum = [0, 0, 0];
    for (let i = 0; i < out.colour.length; i += 4) for (let k = 0; k < 3; k++) sum[k] += out.colour[i + k];
    const want = [1, 3, 5].map((i) => parseInt(w.slice(i, i + 2), 16)), got = sum.map((x) => x / (out.colour.length / 4));
    const off = Math.max(...got.map((v, k) => Math.abs(v - want[k])));
    if (off > 24) far.push(`${name} ${Math.round(off)}`);
  };
  for (const [c, k] of laid) away(c.surface, hex(wash[k]), c.id);
  away({ ...road.surface, tileM: road.width * road.surface.spread }, road.colour, 'road');
  check('far off, every ground surface averages to within 24/255 of the cover it lies on', far.length === 0, far.join(', '));
  const sg = { spec: g, covers: g.covers, half: 10, ground: { cn: 8 }, coverAt: (x) => (x < 0 ? 3 : 6) };
  const sp = shim.Ground.splat(sg, 16), row = 8 * 16, share = (i, k) => sp.layers[k >> 2][(row + i) * 4 + (k & 3)];
  check('the splat gives each texel its covers\' shares, all of one at either end and a blend between', share(0, 3) === 255 && share(15, 6) === 255 && share(7, 3) > 0 && share(8, 6) > 0, `${share(0, 3)} ${share(15, 6)} ${share(7, 3)} ${share(8, 6)}`);
}
{ // the sky: weather follows the climate, is seeded, and rain needs thick cloud
  const wx = D.raw.components.world.weather, dome = D.raw.components.world.dome;
  const wet = (lat, seed) => { const w = K.weather(seed, K.climateOf(lat, wx), wx, 'auto'); let n = 0, N = 40000, bad = 0; for (let i = 0; i < N; i++) { const st = w.step(1); if (st.rain > 0.05) n++; if (st.rain > 0 && st.cover < wx.rain.minCover - 0.13) bad++; } return { frac: n / N, bad }; };
  const tropic = wet(2, 'a'), desert = wet(25, 'a'), mild = wet(48, 'a');
  check('climates are read off latitude: the tropics, the dry belts, the temperate and the cold', ['tropic', 'dry', 'temperate', 'cold'].join() === [3, 25, 48, 75].map((l) => K.climateOf(l, wx).id).join() && K.climateOf(-48, wx).id === 'temperate');
  check('it rains most in the tropics, least in the dry belts, with some showers between', tropic.frac > mild.frac && mild.frac > desert.frac && desert.frac < 0.08 && mild.frac > 0.03, `tropic ${tropic.frac.toFixed(2)}, temperate ${mild.frac.toFixed(2)}, dry ${desert.frac.toFixed(2)}`);
  check('rain only falls under thick cloud', tropic.bad + desert.bad + mild.bad === 0);
  const a = K.weather('same', K.climateOf(48, wx), wx, 'auto'), b = K.weather('same', K.climateOf(48, wx), wx, 'auto');
  let same = true; for (let i = 0; i < 500; i++) { a.step(1); b.step(1); if (a.state.cover !== b.state.cover) same = false; }
  check('one place and hour gives one sky', same);
  const m = K.weather('m', K.climateOf(48, wx), wx, 'auto'); m.setMode('clear'); for (let i = 0; i < 90; i++) m.step(1);
  const clear = { ...m.state }; m.setMode('rain'); for (let i = 0; i < 90; i++) m.step(1);
  check('a reader can hold the sky clear or rainy, and it gets there within a minute and a half', clear.rain === 0 && clear.cover < 0.3 && m.state.rain > 0.5, `clear ${clear.cover.toFixed(2)}, rain ${m.state.rain.toFixed(2)}`);
  { // the cold snows, the dry blows dust, frost settles only on clear nights, and a storm card thunders
    const run = (lat, seed, n, night) => { const w = K.weather(seed, K.climateOf(lat, wx), wx, 'auto'); const acc = { snow: 0, dust: 0, frost: 0, bolts: 0 }; for (let i = 0; i < n; i++) { const st = w.step(1, { night: night(i) }); acc.snow += st.snow > 0.05; acc.dust += st.dust > 0.2; acc.frost = Math.max(acc.frost, st.frost); acc.bolts += st.bolts.length; } return acc; };
    const cold = run(72, 'c', 30000, (i) => (i % 1200 > 600 ? 1 : 0)), tropic = run(3, 'c', 30000, () => 0), dry = run(24, 'c', 30000, () => 0);
    check('it snows in the cold and never in the tropics; dust blows in the dry belts and nowhere wet', cold.snow > 1000 && tropic.snow === 0 && dry.dust > 300 && tropic.dust === 0, `cold snow ${cold.snow}s, dry dust ${dry.dust}s`);
    check('frost forms on cold nights and never in the tropics', cold.frost > 0.5 && tropic.frost === 0);
    const s = K.weather('s', K.climateOf(24, wx), wx, 'clear'); s.setScene('storm'); let bolts = 0; for (let i = 0; i < 600; i++) bolts += s.step(1).bolts.length;
    check('a storm card thunders even in a dry country and a clear-weather pick', bolts > 20 && s.state.rain > 0.8, `${bolts} strikes in ten minutes`);
    s.setScene(null); for (let i = 0; i < 200; i++) s.step(1);
    check('when the card goes, the reader\'s weather comes back', s.state.rain < 0.05);
    const f = K.weather('f', K.climateOf(48, wx), wx, 'auto'); f.setScene('flood'); for (let i = 0; i < 120; i++) f.step(1);
    check('a flood card brings the water up', f.state.flood > 0.95 && f.state.wet > 0.9);
    const hAt = (x, z) => Math.sin(x * 0.05) * 3 + z * 0.02;
    const lv = K.floodLevel(hAt, 0, 0, 60, -10, wx.flood);
    check('floodwater fills the low ground first and stands no deeper than ankle-height on the town\'s own plot', lv <= wx.flood.maxAboveBaseM && lv > -10, `level ${lv.toFixed(2)} m`);
  }
  { // every card's scene is drawn, and the table records it on the towns it reaches
    const scenes = wx.scenes, cards = D.raw.events.cards.filter((c) => c.scene);
    check('every event card that names a scene names one the sky draws', cards.length >= 10 && cards.every((c) => scenes[c.scene]), `${cards.length} cards`);
    const bots = G.botsFor('vale', 2, true), seen = new Set();
    for (const seed of [1, 2, 3]) {
      const tb = T.newTable({ seed, seats: bots.map((b) => ({ peopleId: b.people, name: b.name, place: b.place })) });
      for (let day = 0; day < LENGTH + 2 && tb.phase === 'actions'; day++) {
        for (const st of tb.seats) if (st.town.skies && st.town.skies.round === tb.round) st.town.skies.cards.forEach((c) => seen.add(c));
        for (let i = 0; i < tb.seats.length; i++) B.playDay(T, tb, i, () => {});
      }
    }
    check('the table writes down which weather card reached which town', seen.size >= 3, [...seen].join(', '));
  }
  check('every phase has a wash, a sun and a moon, and the climates cover every latitude', ['day', 'dusk', 'night'].every((p) => dome.phases[p] && dome.phases[p].horizon && dome.sunColour[p]) && wx.climates[wx.climates.length - 1].maxLat >= 90);
}

{ // the wild (data/wildlife.json, P-40): counted from real densities, a fair take, and kept wild
  const W = D.raw.wildlife, wildOf = T.wild;
  const t = T.newTable({ seed: 7, seats: [{ name: 'A', peopleId: 'human', place: 'vale' }] });
  const here = t.wild.vale, town = t.seats[0].town;
  const greece = W.regions.find((r) => r.id === 'greece');
  check('every place is counted in the region its real latitude and longitude falls in', here && here.region === 'greece' && Object.keys(here.kinds).length === 4 + (greece.feral || []).length, here && `${here.region}: ${Object.keys(here.kinds).join(', ')}`);
  const ground = [...E.startingGround.terrain, ...E.startingGround.waters], k = D.raw.ground.stage.realMetresPerStageMetre;
  const quarry = W.species.filter((x) => W.regions.find((r) => r.id === 'greece').quarry.includes(x.id));
  const sum = quarry.reduce((n, q) => n + (q.density * wildOf.rangeKm2() * wildOf.share(q, ground) * W.count.boost) / k, 0);
  check('the game (wild animals) is the quarry kinds\' real densities over the ground ranged, added and rounded once', here.carry === Math.round(sum) && here.n === here.carry, `${here.carry} for ${sum.toFixed(2)} over ${wildOf.rangeKm2().toFixed(1)} km², ÷${k}, ×${W.count.boost}`);
  check('the game is the figure Annex I prints for the region, and its kinds\' shares add up to it', here.carry === wildOf.starting(wildOf.regionOf(D.raw.places.places.find((p) => p.id === 'vale').earth)) && quarry.reduce((n, q) => n + here.kinds[q.id].carry, 0) === here.carry, quarry.map((q) => `${q.id} ${here.kinds[q.id].carry}`).join(', '));
  const at = (lat, lon) => wildOf.regionOf({ lat, lon }).id;
  check('a place is in the region the board puts it in: Algiers keeps the mainland\'s animals, Ajaccio is Corsica\'s', at(36.75, 3.06) === 'maghreb' && at(41.92, 8.74) === 'corsica');
  check('Barcelona is Iberian, Tunis is Tunisian, and Tripoli and Marseille stay Libyan and French', at(41.39, 2.17) === 'iberia' && at(36.8, 10.18) === 'tunisia' && at(32.89, 13.19) === 'libya' && at(43.3, 5.37) === 'france', [at(41.39, 2.17), at(36.8, 10.18), at(32.89, 13.19), at(43.3, 5.37)].join(', '));
  check('a kind kept wild is never hunted', /kept wild/.test(T.act(t, 0, { kind: 'hunt', animal: 'golden-jackal' }).lines.join(' ')));
  town.tools.push({ uid: 999, id: 'knife', size: 'small', wear: 0, max: 99 });
  town.effort = 99;
  const takes = [];
  for (let i = 0; i < 12; i++) { const r = T.act(t, 0, { kind: 'job', id: 'hunt-game' }); if (!r.ok) { takes.push(r.lines.slice(-1)[0]); break; } takes.push('took'); }
  check('workers hunt down to the breeding stock and no further', here.n === wildOf.breedingStock(here.carry) && /breeding stock/.test(takes[takes.length - 1]), `${takes.filter((x) => x === 'took').length} taken, then "${takes[takes.length - 1]}"`);
  const before = here.n, kinds0 = Object.values(here.kinds).map((c) => c.n);
  T.act(t, 0, { kind: 'pass' });
  const grew = Object.values(here.kinds).map((c, i) => c.n - kinds0[i]);
  check('at dawn the game grows back by one, to the kind furthest below its share', here.n - before === W.fairTake.regrowPerRound && grew.reduce((n, d) => n + d, 0) === W.fairTake.regrowPerRound, `${before} -> ${here.n}; by kind ${grew.join(',')}`);
  town.effort = 99;
  const n0 = here.kinds['brown-hare'].n, meat = town.stock.meat || 0;
  const lost = T.act(t, 0, { kind: 'hunt', animal: 'brown-hare', lost: true });
  check('a hunt that wounds and loses its animal spends the hours, takes the head and brings nothing home', lost.ok && here.kinds['brown-hare'].n === n0 - 1 && (town.stock.meat || 0) === meat, lost.lines.slice(-1)[0]);
  check('a town on its own, with no table, hunts as it always has', !E.newGame({ peopleId: 'human' }).wild);
  const sp = W.species.map((s) => s.id), plans = Object.keys(D.raw.components.animalModel.plans);
  check('every kind is drawn from a body plan the kit has', W.species.every((s) => plans.includes(s.form.plan)), `${sp.length} kinds on ${plans.length} plans`);
}

{ // the morning paper (GOOD-TO-GREAT 2.7, 7.4): every place, card and good by its name, never an id, a "#n" or a numbered menu
  const bots = G.botsFor('vale', 1, true);
  const leaks = [];
  let papers = 0, arrows = 0;
  for (const seed of [1, 5, 11]) {
    const t = T.newTable({ seed, seats: [{ peopleId: 'human', name: 'You', place: 'vale' }].concat(bots.map((b) => ({ peopleId: b.people, name: b.name, place: b.place }))) });
    for (let day = 0; day < LENGTH && t.phase === 'actions'; day++) {
      for (let i = 0; i < t.seats.length; i++) B.playDay(T, t, i, () => {});
      /* the night is the last pass, so measure the next one from the morning */
      const snap = P.snap(E, t, 0), from = t.seats[0].town.log.length, fromT = t.log.length;
      for (let i = 0; i < t.seats.length; i++) B.playDay(T, t, i, () => {});
      const text = P.build({ D, E, t, me: 0, snap, from, fromT, title: 'The night' }).html.replace(/<[^>]+>/g, '\n');
      papers++; arrows += (text.match(/[▲▼]/g) || []).length;
      for (const line of text.split('\n')) for (const l of W.leaks(line)) leaks.push(`seed ${seed} round ${t.round}: ${l} in "${line.trim().slice(0, 90)}"`);
    }
  }
  check('no place id, "#n" or numbered menu is printed on the night\'s paper', leaks.length === 0, leaks.slice(0, 3).join('; '));
  check('the paper shows prices that moved with an arrow', arrows > 0, `${papers} papers, ${arrows} arrows`);
  check('a line the table writes for its books is tidied away', W.tidy('Market at vale: 0 of 0 lines moved.') === '' && W.tidy('Sylvae may choose on Migrants (#1): 1 Take them in or 2 Turn them away.') === 'Sylvae may choose on Migrants: Take them in, or Turn them away.');
}
{ // why a score moved (GOOD-TO-GREAT 1.3): every score change of every seat is given a reason off its own log
  const bots = G.botsFor('vale', 2, true);
  const t = T.newTable({ seed: 3, seats: bots.map((b) => ({ peopleId: b.people, name: b.name, place: b.place })) });
  const tr = SN.tracker(E); tr.seen(t);
  let notes = 0, bare = 0;
  for (let day = 0; day < 8 && t.phase === 'actions'; day++) for (let i = 0; i < t.seats.length; i++) { B.playDay(T, t, i, () => {}); for (const n of tr.seen(t)) { notes++; if (!n.why.length) bare++; } }
  check('every score that moves says why', notes > 0 && bare === 0, `${notes} notes, ${bare} without a reason`);
  const b = SN.breakdown(E, t.seats[0].town);
  check('the score dial\'s headings add up to the score', b.parts.reduce((n, x) => n + x.points, 0) === b.total, `${b.total}`);
}
{ // the job sheet (GOOD-TO-GREAT 2.3): every job is on it once, its figures the engine's, and every short-of a link
  const t = T.newTable({ seed: 5, seats: [{ peopleId: 'human', name: 'You', place: 'vale' }] });
  const tw = t.seats[0].town, html = J.town({ D, E, tw });
  const jobs = E.jobs(tw).filter((j) => !(j.recipe.site && j.recipe.site.constructionSite));
  const missing = jobs.filter((j) => (html.match(new RegExp(`data-job="${j.recipe.id}"`, 'g')) || []).length !== 1).map((j) => j.recipe.id);
  check('every job the town knows is on the sheet exactly once', missing.length === 0, missing.join(', '));
  const shorts = jobs.filter((j) => !j.runnable && /^short of /.test(j.blockers[0])).length;
  check('every "short of" is a link to where the good comes from', (html.match(/data-source="/g) || []).length >= shorts && shorts > 0, `${shorts} short`);
  check('the sheet opens on what can be done now and folds the rest under Not yet', /class="js-now"/.test(html) && /<details class="js-later"><summary>Not yet/.test(html));
  check('every job is sorted into one of the four aims', jobs.every((j) => J.AIMS.some((a) => a.id === J.aimOf(D, j))));
}

{ // caught alive and tamed (data/husbandry.json, P-56): the lasso, the muster, the rope, the pasture's room, new stock fed until tame
  const HB = D.raw.husbandry, W = D.raw.wildlife;
  /* a town at the Vale with a pasture, a lasso, grain and hours: the state a player reaches by building and buying, set straight */
  const fresh = (seed) => {
    const t = T.newTable({ seed, seats: [{ name: 'A', peopleId: 'human', place: 'vale' }] }), town = t.seats[0].town;
    town.buildings.push({ uid: 900, id: HB.room.building });
    town.tools.push({ uid: 901, id: 'lasso', size: 'small', wear: 0, max: 99 });
    town.effort = 99; town.stock.grain = 40;
    return { t, town, w: t.wild.vale };
  };
  const { t, town, w } = fresh(7);
  const feral = Object.keys(w.kinds).filter((id) => W.species.find((x) => x.id === id).feral);
  check('a feral herd is counted apart from the game, and never hunted', feral.length > 0 && feral.every((id) => !w.kinds[id].quarry) && /never hunted/.test(T.act(t, 0, { kind: 'hunt', animal: feral[0] }).lines.join(' ')), feral.join(', '));
  check('a deer cannot be tamed, and a kind kept wild is never caught', /cannot be tamed/.test(T.act(t, 0, { kind: 'catch', animal: 'roe-deer' }).lines.join(' ')) && /cannot be tamed/.test(T.act(t, 0, { kind: 'catch', animal: 'golden-jackal' }).lines.join(' ')));
  const lone = E.newGame({ peopleId: 'human' }); lone.effort = 9; lone.buildings.push({ uid: 900, id: 'pasture' }); lone.tools.push({ uid: 901, id: 'lasso', size: 'small', wear: 0, max: 99 });
  check('a town on its own, with no count, catches nothing', /only where the wild is counted/.test(E.jobs(lone).find((j) => j.recipe.id === HB.catch.lasso).blockers.join(' ')));
  const bare = T.newTable({ seed: 7, seats: [{ name: 'B', peopleId: 'human', place: 'vale' }] });
  check('a lasso needs a pasture to bring the animal to', /needs a Pasture/.test(T.act(bare, 0, { kind: 'job', id: HB.catch.lasso }).lines.join(' ')));
  /* workers catch from what stands above each herd's breeding stock, and pen it at once */
  let tries = 0, tries0 = Object.fromEntries(Object.entries(w.kinds).map(([id, c]) => [id, c.n]));
  for (; tries < 40; tries++) { const r = T.act(t, 0, { kind: 'job', id: HB.catch.lasso }); if (!r.ok) break; }
  const floor = feral.every((id) => w.kinds[id].n === T.wild.breedingStock(w.kinds[id].carry)) && w.n >= T.wild.breedingStock(w.carry);
  check('workers catch down to each herd\'s breeding stock and no further, and pen what they catch', floor && town.taming.length > 0 && town.led.length === 0, `${tries} tries, ${town.taming.length} penned: ${feral.map((id) => `${id} ${tries0[id]}->${w.kinds[id].n}`).join(', ')}`);
  /* the catch is the market's roll: two blue against two red and the wildness */
  let held = 0, thrown = 0;
  for (let seed = 1; seed <= 300; seed++) { const f = fresh(seed); const r = T.act(f.t, 0, { kind: 'catch', animal: 'feral-horse' }); if (!r.ok || !f.town.lastCatch) continue; thrown++; if (f.town.lastCatch.ok) held++; }
  const wildness = HB.kinds.find((k) => k.id === 'feral-horse').wildness, faces = HB.catch.dice.faces;
  let win = 0, all = 0;
  for (let a = 1; a <= faces; a++) for (let b = 1; b <= faces; b++) for (let c = 1; c <= faces; c++) for (let d = 1; d <= faces; d++) { all++; if (a + b - c - d - wildness >= 0) win++; }
  check('a catch holds as often as two blue dice beat two red and the wildness', thrown > 250 && Math.abs(held / thrown - win / all) < 0.08, `${held} of ${thrown} held, ${(100 * win / all).toFixed(0)}% expected at wildness ${wildness}`);
  /* by hand: on the rope, penned, let go, slipped at night */
  let f = fresh(11), seed = 11;
  while (!(T.act(f.t, 0, { kind: 'catch', animal: 'feral-horse' }), f.town.lastCatch && f.town.lastCatch.ok)) { seed++; f = fresh(seed); }
  const n1 = f.w.kinds['feral-horse'].n;
  check('one caught by hand is on the rope, and off the count', f.town.led.length === 1 && f.town.taming.length === 0 && n1 === f.w.kinds['feral-horse'].carry - 1);
  const room = E.pastureRoom(f.town);
  check('penned, it is new stock in the pasture, in the room it was caught into', T.act(f.t, 0, { kind: 'pen' }).ok && f.town.led.length === 0 && f.town.taming.length === 1 && E.pastureRoom(f.town) === room);
  const g = fresh(seed); T.act(g.t, 0, { kind: 'catch', animal: 'feral-horse' });
  const l = T.act(g.t, 0, { kind: 'let-go' });
  check('let go, it goes back to the wild and the count has it again', l.ok && g.town.led.length === 0 && g.w.kinds['feral-horse'].n === g.w.kinds['feral-horse'].carry);
  const h = fresh(seed); T.act(h.t, 0, { kind: 'catch', animal: 'feral-horse' }); T.act(h.t, 0, { kind: 'pass' });
  check('one still on the rope at nightfall slips it and goes home', h.town.led.length === 0 && h.town.taming.length === 0 && h.town.log.some((x) => /still on the rope/.test(x.text)));
  /* fed every night until tame; gentled once a day; hungry, it breaks out */
  const need = HB.kinds.find((k) => k.id === 'feral-horse').tameNights, grain0 = f.town.stock.grain;
  const gentle = T.act(f.t, 0, { kind: 'job', id: HB.tame.gentle.recipe }), twice = T.act(f.t, 0, { kind: 'job', id: HB.tame.gentle.recipe });
  check('gentling makes new stock a night tamer, once a day', gentle.ok && !twice.ok && f.town.taming[0].nights === HB.tame.gentle.adds);
  let nights = 0;
  while (f.town.taming.length && nights < 10) { T.act(f.t, 0, { kind: 'pass' }); f.town.effort = 99; nights++; }
  const ate = grain0 - f.town.stock.grain;
  check('fed every night after the town eats, new stock is tame after its nights, and is livestock', (f.town.stock.horse || 0) === 1 && nights === need - HB.tame.gentle.adds, `${nights} nights for ${need} with one gentling, horse ${f.town.stock.horse || 0}, grain ${grain0} -> ${f.town.stock.grain}`);
  const k = fresh(seed); T.act(k.t, 0, { kind: 'catch', animal: 'feral-horse' }); T.act(k.t, 0, { kind: 'pen' });
  for (const c of D.commodities.filter((x) => x.category === 'food')) k.town.stock[c.id] = 99;
  for (const f of HB.tame.fodder) k.town.stock[f.commodity] = 0;
  T.act(k.t, 0, { kind: 'pass' });
  check('new stock the stockpile cannot feed breaks out, and the count has it back', k.town.taming.length === 0 && k.town.log.some((x) => /went hungry, broke out/.test(x.text)) && k.w.kinds['feral-horse'].n === k.w.kinds['feral-horse'].carry, `${k.w.kinds['feral-horse'].n} of ${k.w.kinds['feral-horse'].carry}`);
  /* a muster needs a horse, and brings in what the roll, the herd, the breeding stock and the room allow */
  const m = fresh(3);
  check('a muster needs a horse to ride round the herd', /no Horse/.test(T.act(m.t, 0, { kind: 'job', id: HB.catch.muster }).lines.join(' ')));
  m.town.stock.horse = 1;
  let mustered = null;
  for (let i = 0; i < 12 && !mustered; i++) { const r = T.act(m.t, 0, { kind: 'muster', animal: 'feral-cattle' }); if (!r.ok) break; if (m.town.lastCatch.ok) mustered = m.town.lastCatch; }
  const cattle = W.species.find((x) => x.id === 'feral-cattle');
  check('a muster brings in 1 + the net head, within the herd, the breeding stock and the room', mustered && mustered.n === Math.max(1, Math.min(1 + mustered.net * HB.catch.headPerNet, cattle.herd[1], m.w.kinds['feral-cattle'].carry - T.wild.breedingStock(m.w.kinds['feral-cattle'].carry), E.pastureRoom(m.town) + mustered.n)) && m.town.led.length === mustered.n, mustered ? `net ${mustered.net}: ${mustered.n} head` : 'no muster held in 12 tries');
  /* breeding stops at the pasture's room, Graze Livestock's own "up to the pasture's livestock slots" */
  const b = fresh(5), slots = D.byId.building.get(HB.room.building).livestockSlots;
  b.town.stock.sheep = slots;
  check('a full pasture breeds nothing', /pasture is full/.test(E.jobs(b.town).find((j) => j.recipe.id === 'graze-livestock').blockers.join(' ')));
  b.town.stock.sheep = slots - 1;
  check('a pasture with room breeds up to it', E.jobs(b.town).find((j) => j.recipe.id === 'graze-livestock').runnable);
  /* the same seed and the same moves give the same catch, move for move */
  const play = () => { const x = fresh(21); const moves = [{ kind: 'catch', animal: 'feral-horse' }, { kind: 'job', id: HB.catch.lasso }, { kind: 'pen' }, { kind: 'pass' }, { kind: 'catch', animal: 'feral-cattle' }]; for (const a of moves) T.act(x.t, 0, a); return JSON.stringify([x.town.taming, x.town.led, x.w, x.town.stock.grain]); };
  check('a catch replays: the same seed and moves catch the same animals', play() === play());
  const plans = Object.keys(D.raw.components.animalModel.plans);
  check('every head of livestock has a look in a pen, on a plan the kit has', D.commodities.filter((c) => c.category === 'livestock').every((c) => (HB.stock.find((x) => x.id === c.id) || {}).form && plans.includes(HB.stock.find((x) => x.id === c.id).form.plan)));
}

{ // the town seen working (docs/js/townlife.js, Good to great 2.1, 2.5, 2.6): it shows the table's dice and moves, and holds no rule
  const t = T.newTable({ seed: 11, seats: [{ peopleId: 'human', name: 'A', place: 'vale' }] });
  const m = t.markets.vale;
  if (m.seated) for (const id of ['grain', 'logs', 'stone']) if (!m.seated.includes(id)) m.seated.push(id);
  T.act(t, 0, { kind: 'pass' });
  const lines = (t.marketRolls && t.marketRolls.vale && t.marketRolls.vale.lines) || [];
  check('the night keeps every market line\'s dice for the screen to show', lines.length >= 3, `${lines.length} lines`);
  check('each line\'s faces are its dice: blue and red two each, green one, adding to what moved the price', lines.length > 0 && lines.every((l) => l.faces.demand.length === 2 && l.faces.supply.length === 2 && l.faces.volatility.length === 1 && l.faces.demand[0] + l.faces.demand[1] === l.demand && l.faces.supply[0] + l.faces.supply[1] === l.supply && l.faces.volatility[0] === l.green));
  /* keeping the faces moves nothing: a table played again from the same seed ends the same */
  const again = T.newTable({ seed: 11, seats: [{ peopleId: 'human', name: 'A', place: 'vale' }] });
  const m2 = again.markets.vale; if (m2.seated) for (const id of ['grain', 'logs', 'stone']) if (!m2.seated.includes(id)) m2.seated.push(id);
  T.act(again, 0, { kind: 'pass' });
  check('the same seed rolls the same market', JSON.stringify(again.marketRolls) === JSON.stringify(t.marketRolls));
  const used = [0, 0, 0];
  const took = TL.allocate([4, 2, 5], used, 5);
  check('a job\'s hours come off the workers\' own dice in turn', JSON.stringify(took) === JSON.stringify([{ k: 0, h: 4 }, { k: 1, h: 1 }]) && JSON.stringify(used) === '[4,1,0]', JSON.stringify(took));
  const pm = D.raw.components.personModel, tl = D.raw.components.townLife;
  check('every tool is seen used with a motion the body plan has', D.raw.tools.tools.every((x) => pm.motions[x.motion]), D.raw.tools.tools.filter((x) => !pm.motions[x.motion]).map((x) => x.id).join(', '));
  check('every recipe category and every move is seen done somehow', D.raw.recipes.recipes.every((r) => pm.motions[TL.motionOf({ kind: 'job', id: r.id })]) && Object.values(pm.actionMotion).every((x) => pm.motions[x]));
  check('every people has a body the plan can draw', D.peoples.every((p) => p.form && p.form.height > 0 && pm.builds[p.form.build] && /^#/.test(p.form.skin) && /^#/.test(p.form.hair)), D.peoples.filter((p) => !p.form || !pm.builds[p.form.build]).map((p) => p.id).join(', '));
  const shapes = ['heap', 'logs', 'blocks', 'sacks', 'barrels', 'bundles', 'bars', 'crates', 'coils', 'rolls', 'baskets', 'wheels', 'jars', 'pen'];
  check('every good\'s stock has a pile shape townlife.js draws', D.commodities.every((c) => shapes.includes(TL.pileShape(c))), D.commodities.filter((c) => !shapes.includes(TL.pileShape(c))).map((c) => `${c.id} (${c.unit})`).join(', '));
  check('every die colour the tray names is in the palette', Object.values(tl.dice.colours).every((p) => TL.paint(p) !== '#888888') && D.raw.pricing.dice.sets.filter((x) => ['demand', 'supply', 'volatility'].includes(x.id)).every((x) => tl.dice.colours[x.colour]));
  /* the walking ring (the designer, Dec 2026): one ring at the bottom centre in every look; a push up walks, from a
     slow walk near the middle to a run at the rim; a push to the side turns, harder the further, and never steps
     sideways; a pull down steps back slowly, to get off a wall; a touch in the middle does nothing */
  {
    const lk = { localStorage: shim.localStorage };
    new Function('window', `${readFileSync(join(ROOT, 'docs/js/worldlooks.js'), 'utf8')}`)(lk);
    const st = lk.Looks.steerFrom, pace = lk.Looks.paceFrom, cfg = D.raw.components.world.walkPad, max = 55, has = (r, ...k) => k.every((x) => r.keys.includes(x)) && r.keys.length === k.length;
    const R = cfg && cfg.reach, up = st(0, -40, max, R), upNear = st(0, -14, max, R), upFar = st(0, -55 * R, max, R), upPast = st(0, -55 * R - 80, max, R), upRim = st(0, -55, max, R), back = st(0, 40, max), backFar = st(0, 55, max), left = st(-30, 0, max), rightFar = st(55, 0, max), rightNear = st(20, 0, max), upLeft = st(-35, -35, max), still = st(5, -5, max);
    check('the ring walks up, steps back on a pull down, turns to the side and never steps sideways',
      has(up, 'fwd') && has(back, 'back') && has(left, 'turnL') && has(rightFar, 'turnR') && has(upLeft, 'fwd', 'turnL') && has(still) && !Object.values({ up, back, left, rightFar, upLeft }).some((r) => r.keys.includes('left') || r.keys.includes('right')) && rightFar.hard === 1 && rightNear.hard > 0 && rightNear.hard < rightFar.hard,
      `turn ${rightNear.hard.toFixed(2)} near, ${rightFar.hard} at the rim`);
    const pNear = pace('fwd', upNear.push, cfg), pMid = pace('fwd', up.push, cfg), pRim = pace('fwd', upFar.push, cfg), bNear = pace('back', back.push, cfg), bRim = pace('back', backFar.push, cfg);
    check('a short push up is a slow walk, further a walk, and reach rims up a run', cfg && pNear < 1 && pNear >= cfg.slowest && pNear < pMid && pMid < pRim && pRim === cfg.run && pace('fwd', upPast.push, cfg) === cfg.run && cfg.run > 1.5 && pace('fwd', cfg.walkAt, cfg) === 1, `${pNear.toFixed(2)}, ${pMid.toFixed(2)}, ${pRim}`);
    /* the speed builds over a long drag (the designer, Dec 2026: too much change for a small thumb movement): the
       thumb travels at least three rims for a run, and the ring's own rim is no more than a brisk walk */
    const pRingRim = pace('fwd', upRim.push, cfg), perRim = (cfg.run - cfg.slowest) / (R - 0.12);
    check('the run builds slowly over a long drag, well past the ring', R >= 3 && pRingRim <= 1.3 && perRim <= 0.7, `${R} rims to a run; ${pRingRim.toFixed(2)} at the ring's rim; ${perRim.toFixed(2)} per rim`);
    check('a pull down steps back slowly, never faster than a walk', cfg && bNear > 0 && bNear <= bRim && bRim === cfg.back && cfg.back < 1, `${bNear.toFixed(2)} to ${bRim}`);
    const html = readFileSync(join(ROOT, 'docs/world/index.html'), 'utf8');
    check('the ring has no arrows and no corner setting: Use is its own button on it', !/data-m="/.test(html) && !/id="b-side"/.test(html) && !/id="b-steer"/.test(html) && /<div class="pad" id="pad"[\s\S]*?id="use"/.test(html) && typeof lk.Looks.setSide !== 'function');
    const wsrc = readFileSync(join(ROOT, 'docs/js/world.js'), 'utf8');
    check('walking and riding both turn on the ring', (wsrc.match(/p\.has\('turnR'\)/g) || []).length >= 2);
    check('walking and riding both go as fast as the ring is pushed', (wsrc.match(/padPush\(\)/g) || []).length >= 3);
  }
  /* the tray's bed is burgundy velvet (the designer's choice; the first, brighter red read as pink): a wine red (blue at least equal to green, so it never turns orange or pink-brown), darker than every die thrown on it so each still stands out, with a sheen no stronger than full */
  {
    const lum = (hex) => { const c = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)); return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]; };
    const f = tl.dice.felt || {}, bed = TL.paint(f.colour), rgb = [1, 3, 5].map((i) => parseInt(bed.slice(i, i + 2), 16));
    const dice = Object.values(tl.dice.colours).map((x) => TL.paint(x));
    check('the dice tray\'s bed is burgundy velvet (a wine red, not pink), darker than every die thrown on it', /^#[0-9a-f]{6}$/i.test(bed) && bed !== '#888888' && rgb[0] > 2 * rgb[1] && rgb[0] > 2 * rgb[2] && dice.every((d) => (lum(d) + 0.05) / (lum(bed) + 0.05) >= 1.5) && TL.paint(f.sheen) !== '#888888' && f.nap >= 0 && f.nap < 0.3 && (f.sheenStrength === undefined || (f.sheenStrength >= 0 && f.sheenStrength <= 1)) && rgb[2] >= rgb[1],
      `${bed}; dice ${dice.map((d) => `${d} ${((lum(d) + 0.05) / (lum(bed) + 0.05)).toFixed(2)}:1`).join(', ')}`);
  }
  /* a sown crop remembers how many rounds it was sown for, so its field can show how far it has grown */
  const tw = E.newGame({ peopleId: 'human', seed: 3 });
  tw.buildings.push({ id: 'farm', uid: 'f' });
  E.labourRoll(tw); tw.effort = Math.max(tw.effort, 8);
  const sow = E.jobs(tw).find((j) => j.runnable && j.recipe.cropStage);
  if (sow) E.runJob(tw, sow.recipe.id);
  const crop = tw.pending.find((p) => p.kind === 'crop');
  check('a sown crop keeps the rounds it was sown for', !!crop && crop.rounds === crop.roundsLeft && crop.rounds > 0, crop ? `${crop.crop} ${crop.roundsLeft}/${crop.rounds}` : 'nothing sown');
}

{ // computer players with character (Good to great 5.6): one strategy, weighted; a difficulty kept on the seat; lines as data
  const TM = D.raw.temperaments;
  const plain = B.mind();
  check('a computer player with no character plays the strategy\'s own numbers, moved by the default temperament only', Object.entries({ ...TM.strategy, ...TM.temperaments.find((x) => x.id === TM.defaults.temperament).weights }).filter(([k]) => !k.startsWith('$')).every(([k, v]) => plain.w[k] === v) && plain.w.hours === 1 && plain.w.trades === true, JSON.stringify(plain));
  check('every temperament weighs only numbers the strategy has', TM.temperaments.every((tm) => Object.keys(tm.weights).every((k) => k in TM.strategy)), TM.temperaments.map((tm) => Object.keys(tm.weights).filter((k) => !(k in TM.strategy)).join(',')).join(' '));
  check('every difficulty weighs only how much of a day it works and whether it trades', TM.difficulties.every((d) => Object.keys(d.weights).every((k) => k === 'hours' || k === 'trades')));
  const bots = G.botsFor('vale', 2, true, 'gentle');
  check('botsFor keeps the difficulty on every computer player', bots.every((b) => b.difficulty === 'gentle'));
  const t = G.replay({ seed: 3, name: 'You', people: 'human', place: 'vale', dayMinutes: 0, bots, moves: [] });
  check('a seat keeps its difficulty, and its mind reads its character\'s temperament', t.seats.slice(1).every((s, k) => { const m = B.mindOf(t, k + 1), c = B.characterOf(s); return s.difficulty === 'gentle' && m.difficulty === 'gentle' && m.temperament === c.temperament; }), t.seats.slice(1).map((s, k) => `${s.name}: ${B.mindOf(t, k + 1).temperament}`).join(', '));
  check('your own seat has no difficulty', t.seats[0].difficulty === undefined);
  const old = G.replay({ seed: 3, name: 'You', people: 'human', place: 'vale', dayMinutes: 0, bots: G.botsFor('vale', 1, false), moves: [] });
  check('a game kept before difficulties plays its computer players sharp', B.mindOf(old, 1).difficulty === TM.defaults.difficulty && TM.defaults.difficulty === 'sharp');
  /* a gentle computer player rests part of its day; a sharp one works it all */
  const day = (diff) => { const tb = T.newTable({ seed: 9, seats: [{ peopleId: 'human', name: 'Berga Understone', place: 'vale', difficulty: diff }] }); const tw = tb.seats[0].town; tw.stock.grain = 40; tw.effort = 10; const m = B.mindOf(tb, 0); for (let g = 0; g < 60 && B.step(tw, (a) => T.act(tb, 0, a).ok, m); g++); return E.remainingEffort(tw); };
  check('a gentle computer player leaves hours unworked on a fed day; a sharp one leaves none it could use', day('gentle') > day('sharp'), `gentle leaves ${day('gentle')}, sharp ${day('sharp')}`);
  const hungry = T.newTable({ seed: 9, seats: [{ peopleId: 'human', name: 'Berga Understone', place: 'vale', difficulty: 'gentle' }] });
  for (const k of Object.keys(hungry.seats[0].town.stock)) if ((D.byId.commodity.get(k) || {}).category === 'food') hungry.seats[0].town.stock[k] = 0;
  check('a gentle computer player still works its whole day when its town is short of food', B.intent(hungry.seats[0].town, B.mindOf(hungry, 0)) !== null);
  /* the lines: one set per temperament, a line for every moment, no numbers, the same line for the same day and seat */
  const moments = TM.talk.moments.map((m) => m.id);
  check('every temperament has a line for every moment', TM.temperaments.every((tm) => moments.every((m) => (tm.lines[m] || []).length > 0)), TM.temperaments.map((tm) => `${tm.id}: ${moments.filter((m) => !(tm.lines[m] || []).length).join(',')}`).join(' '));
  check('no line carries a number (a number belongs to the data, never to a line)', TM.temperaments.every((tm) => Object.values(tm.lines).flat().every((l) => !/\d/.test(l))));
  const berga = D.raw.characters.characters.find((c) => c.id === 'berga-understone');
  check('a line is read off the day and the seat: the same game says the same things', BC.pick(D, berga, 'found', 4, 1) === BC.pick(D, berga, 'found', 4, 1) && TM.temperaments.find((x) => x.id === berga.temperament).lines.found.includes(BC.pick(D, berga, 'found', 4, 1)));
  check('a moment with no lines says nothing', BC.pick(D, berga, 'job', 4, 1) === null);
  check('every character that can sit at a town names a temperament', D.raw.characters.characters.filter((c) => D.peoples.some((p) => p.id === c.people)).every((c) => TM.temperaments.some((tm) => tm.id === c.temperament)));
}

{ // a job done where it happens (docs/js/groundwork.js, Good to great 2.2): the same move as the list, and only what the ground holds
  const GK = D.raw.components.townLife.ground, marks = [...Object.keys(GK.marks), 'grove'];
  const shapes = ['rocks', 'logs', 'bank', 'landing', 'bushes', 'tufts', 'mound'];
  check('every mark a recipe names is one the scene draws (or the wood)', D.raw.recipes.recipes.every((r) => !r.mark || marks.includes(r.mark)), D.raw.recipes.recipes.filter((r) => r.mark && !marks.includes(r.mark)).map((r) => r.id).join(', '));
  check('every mark is drawn in a shape groundwork.js knows', Object.values(GK.marks).every((m) => shapes.includes(m.shape) && m.name));
  /* every job on the land - no building, done on a kind of ground or at water - starts from a thing, apart from the three that already do (hunting is the wild's, weeding the weeds') */
  const land = D.raw.recipes.recipes.filter((r) => { const st = r.site || {}; return !st.building && (st.terrain || st.waterside) && !r.weeds && !(D.raw.wildlife && D.raw.wildlife.hunt && D.raw.wildlife.hunt.recipe === r.id) && r.id !== 'hunt-game'; });
  check('every job on the land has the thing it is done to', land.every((r) => r.mark), land.filter((r) => !r.mark).map((r) => r.id).join(', '));
  /* a town on hills and in a wood: its marks are only those its ground allows */
  const seats = [{ peopleId: 'human', name: 'A', place: 'vale' }];
  const a = T.newTable({ seed: 5, seats }), b = T.newTable({ seed: 5, seats });
  for (const x of [a, b]) { const tw = x.seats[0].town; for (const tr of ['hills', 'marsh']) if (!tw.terrain.includes(tr)) tw.terrain.push(tr); tw.effort = 24; }
  const at = GW.marksOf(D, E, a.seats[0].town);
  check('the town\'s ground stands its marks: stone on hills, peat on the marsh', at.some((m) => m.mark === 'stones') && at.some((m) => m.mark === 'peat'), at.map((m) => m.mark).join(', '));
  const bare = E.newGame({ peopleId: 'human', seed: 3 }); bare.terrain = ['grassland']; bare.waters = [];
  check('a mark stands only where the ground has its thing: no stone and no peat on open grass', !GW.marksOf(D, E, bare).some((m) => m.mark === 'stones' || m.mark === 'peat'), GW.marksOf(D, E, bare).map((m) => m.mark).join(', '));
  /* the day played both ways: from the town's list on one table, from the marks on the other */
  const fromList = J.town({ D, E, tw: a.seats[0].town }), want = ['gather-stone', 'cut-peat', 'gather-deadwood'];
  const listIds = want.filter((id) => fromList.includes(`data-job="${id}"`));
  for (const id of listIds) T.act(a, 0, { kind: 'job', id });
  const markIds = [];
  for (const id of want) {
    const r = D.byId.recipe.get(id), html = GW.sheet({ D, E, tw: b.seats[0].town, mark: r.mark });
    const m = new RegExp(`data-job="${id}"(?![^>]*disabled)`).exec(html);
    if (m) { markIds.push(id); T.act(b, 0, { kind: 'job', id }); }
  }
  check('each job opens at its mark with its hours and its take shown', want.every((id) => { const j = E.jobs(b.seats[0].town).find((x) => x.recipe.id === id); return GW.say(D, E, b.seats[0].town, D.byId.recipe.get(id).mark).includes(`${j.hours}h`); }));
  check('a day of jobs from the marks makes the same town as from the list', listIds.length === want.length && JSON.stringify(listIds) === JSON.stringify(markIds) && JSON.stringify(a.seats[0].town) === JSON.stringify(b.seats[0].town), `${listIds.join(',')} | ${markIds.join(',')}`);
  check('a building\'s own jobs open at the building', D.raw.buildings.buildings.filter((x) => D.raw.recipes.recipes.some((r) => (r.site || {}).building === x.id)).every((x) => { const tw = E.newGame({ peopleId: 'human', seed: 3 }); tw.buildings.push({ id: x.id, uid: 'z' }); return D.raw.recipes.recipes.filter((r) => (r.site || {}).building === x.id).every((r) => J.building({ D, E, tw, id: x.id }).includes(`data-job="${r.id}"`)); }));
}

{ // trade seen moving (docs/js/traffic.js, Good to great 6.4): every trader on the road, and only the ships a town owns
  const K = D.raw.components.townLife.traffic;
  check('every way of carrying has a look the scene draws', D.raw.transport.modes.every((m) => K.looks[m.look]), D.raw.transport.modes.filter((m) => !K.looks[m.look]).map((m) => m.id).join(', '));
  const t = T.newTable({ seed: 2, seats: [{ peopleId: 'human', name: 'A', place: 'vale' }, { peopleId: 'human', name: 'B', place: 'vale' }] });
  const rt = D.raw.places.routes.find((r) => r.between.includes('vale'));
  for (const i of [0, 1]) { const tw = t.seats[i].town; tw.effort = 24; tw.stock.grain = (tw.stock.grain || 0) + 6; tw.coin += 50; }
  const sent = [0, 1].map((i) => T.act(t, i, { kind: 'trip', to: 'harbour', mode: 'porter', load: { grain: 1 } }).ok);
  const home = TF.onRoad(D, t, 'vale', rt.id), far = TF.onRoad(D, t, 'harbour', rt.id);
  check('both players\' traders are seen on the road from home, the other player\'s too', sent.every(Boolean) && home.length === 2 && home.every((x) => x.where === 'road' && x.d >= 0 && x.d <= 1 && !x.coming), JSON.stringify(home.map((x) => [x.seat, x.where, x.d])));
  check('and from the far end, coming in, at the other end of the same road', far.length === 2 && far.every((x, k) => x.coming && Math.abs(x.d + home[k].d - 1) < 1e-9));
  t.seats[0].town.vehicles = ['ship', 'cart'];
  const moor = TF.moored(D, t, 'vale');
  check('a ship a town owns and is not sailing lies moored; a cart is not a boat', moor.length === 1 && moor[0].seat === 0 && moor[0].mode.id === 'ship');
  check('no ship is moored that nobody owns', TF.moored(D, T.newTable({ seed: 2, seats: [{ peopleId: 'human', name: 'A', place: 'harbour' }] }), 'harbour').length === 0);
  /* what pulls it is read off the table (docs/js/vehicleform.js, components.json vehicleModel): the town's own horses, as many as the mode's upgrade hitches */
  const tw = { stock: {} }, cart = D.raw.transport.modes.find((m) => m.id === 'cart'), cara = D.raw.transport.modes.find((m) => m.id === 'caravan');
  check('a cart with no horse in the town is drawn with none: a person walks it', TF.teamOf(D, 'cart', tw) === 0);
  tw.stock.horse = 5;
  check('a cart is drawn with as many horses as its upgrade hitches, and no more than the town keeps', TF.teamOf(D, 'cart', tw) === cart.upgrade.qty && TF.teamOf(D, 'caravan', tw) === cara.upgrade.qty && TF.teamOf(D, 'caravan', { stock: { horse: 1 } }) === 1, `cart ${TF.teamOf(D, 'cart', tw)}, caravan ${TF.teamOf(D, 'caravan', tw)}`);
  check('a sled always has its dogs, and a train, an airship and a porter pull with nothing', TF.teamOf(D, 'sled', {}) === D.raw.components.vehicleModel.teams.dog.count && ['train', 'airship', 'porter', 'ship'].every((m) => TF.teamOf(D, m, tw) === 0));
  /* a bought train is one card of the train mode (Law 14.5.3, Open): dealt from the seed and the seat, never twice, and worn by the look (docs/js/table.js dealCard).
     A town cannot send a train yet (a rail depot cannot be built), so the card is dealt as table.js deals it on a purchase and the trader set on the road by hand. */
  {
    const mk = () => T.newTable({ seed: 5, seats: [{ peopleId: 'human', name: 'A', place: 'vale' }, { peopleId: 'human', name: 'B', place: 'vale' }, { peopleId: 'human', name: 'C', place: 'vale' }] });
    const train = D.raw.transport.modes.find((m) => m.id === 'train'), rtv = D.raw.places.routes.find((r) => r.between.includes('vale'));
    const deal = (t) => t.seats.map((s, i) => { const c = T.dealCard(t, i, train); if (c) s.town.vehicleCards.train = c.id; s.town.vehicles.push('train'); s.town.trader = { mode: 'train', route: rtv.id, to: rtv.between.find((x) => x !== 'vale'), from: 'vale', legsLeft: 3, plan: [1, 2, 3], at: null }; return c && c.id; });
    const t1 = mk(), cards = deal(t1), engines = D.raw.vehicles.vehicles.filter((v) => v.mode === 'train').map((v) => v.id);
    check('a train is dealt a card of the train mode that a model is made for', cards.every((c) => engines.includes(c)), cards.join(','));
    check('no two towns hold the same card', new Set(cards).size === 3, cards.join(','));
    const t2 = mk();
    check('the same seed and seats deal the same cards, so a game still replays', JSON.stringify(deal(t2)) === JSON.stringify(cards));
    check('a fourth train finds no card left and keeps its built engine', T.dealCard(t1, 0, train) === null);
    const seen = TF.onRoad(D, t1, 'vale', rtv.id).filter((x) => x.look === 'train');
    check('the train on the road wears the engine of its own card', seen.length === 3 && seen.every((x) => x.spec.hero === t1.seats[x.seat].town.vehicleCards.train), JSON.stringify(seen.map((x) => [x.seat, x.spec.hero])));
    for (const s of t1.seats) s.town.vehicleCards = {};
    check('a train with no card keeps its built engine', !TF.onRoad(D, t1, 'vale', rtv.id).some((x) => x.spec.hero));
  }
  check('a train and a pump cart run on rails, beside the road; nothing else does', TF.onRails(K.looks.train) && Object.entries(K.looks).filter(([, L]) => TF.onRails(L)).map(([k]) => k).sort().join() === 'pump-cart,train');
}

{ // a real place given its town by the rule (P-51 layer 1): Thermo plays, its trader takes the road that was READ to Nafpaktos
  const route = D.raw.places.routes.find((r) => r.id === 'thermo-nafpaktos');
  check('the road from Thermo to Nafpaktos was read, not typed', !!(route && route.read && route.ground.length), route ? route.ground.join('') : 'missing');
  const bots = G.botsFor('thermo', 2, true);
  check('a computer player at Thermo has one down the road at Nafpaktos', bots.some((b) => b.place === 'nafpaktos'), bots.map((b) => b.place).join(','));
  const t = T.newTable({ seed: 8, seats: bots.map((b) => ({ peopleId: b.people, name: b.name, place: b.place })) });
  const kinds = {};
  for (let day = 0; day < LENGTH + 2 && t.phase === 'actions'; day++) for (let i = 0; i < t.seats.length; i++) B.playDay(T, t, i, (a) => { kinds[a.kind] = (kinds[a.kind] || 0) + 1; });
  check(`a game started at Thermo plays all ${LENGTH} rounds`, t.phase === 'over' && t.round === LENGTH, `round ${t.round}, ${t.phase}`);
  const home = t.seats.find((x) => x.place === 'thermo');
  check('the town at Thermo stands on the ground read off the real ground', JSON.stringify(home.town.terrain) === JSON.stringify(D.raw.places.places.find((p) => p.id === 'thermo').ground.terrain), home.town.terrain.join(','));
  check('the town at Thermo can sow: it stands on the plot it clears (ground.json stage.plotCover)', home.town.terrain[0] === 'grassland');
  /* seed 4, as at the Vale above: a trader CAN go and road CAN be laid on a read road, not that it always is */
  check('a computer player at Thermo sends a trader and lays road on the read road', (kinds.trip || 0) > 0 && (t.roads['thermo-nafpaktos'] || []).some((o) => o !== null), `${kinds.trip || 0} trips, ${kinds.lay || 0} hexes`);
  /* a table holds the places its seats can reach by road, never the whole list (R-146) */
  check('the table at Thermo holds Thermo and Nafpaktos and no market further off', Object.keys(t.markets).sort().join(',') === 'nafpaktos,thermo', Object.keys(t.markets).join(','));
  check('a table at the Vale holds the Vale and its harbour, as every playtest before Thermo did', Object.keys(T.newTable({ seed: 1 }).markets).join(',') === 'vale,harbour');
}
{ // every harbour on the Mediterranean board with a near neighbour whose road was read (P-51 layer 1)
  const harbours = D.raw.places.places.filter((p) => p.read && D.raw.places.routes.some((r) => r.between[0] === p.id && r.read));
  const walked = harbours.filter((p) => D.raw.places.routes.some((r) => r.between.includes(p.id) && r.ground.length));
  check('at least twenty harbours have a near neighbour and a road read off the real ground', walked.length >= 20, `${walked.length} of ${harbours.length}`);
  check('Venice\'s road to Padua crosses the lagoon and is refused, so Venice is not a start', !D.raw.places.routes.find((r) => r.id === 'venice-padua').ground.length);
  const bots = G.botsFor('athens', 2, true);
  check('a computer player at Athens has one down the road at Marathon', bots.some((b) => b.place === 'marathon'), bots.map((b) => b.place).join(','));
  const t = T.newTable({ seed: 6, seats: bots.map((b) => ({ peopleId: b.people, name: b.name, place: b.place })) });
  for (let day = 0; day < LENGTH + 2 && t.phase === 'actions'; day++) for (let i = 0; i < t.seats.length; i++) B.playDay(T, t, i, () => {});
  check(`a game started at Athens plays all ${LENGTH} rounds`, t.phase === 'over' && t.round === LENGTH, `round ${t.round}, ${t.phase}`);
}
{ // the season's light (components.json world.dome.seasonLight): looks only, one entry for every season a place can have
  const S = D.raw.components.world.flora.seasons, L = D.raw.components.world.dome.seasonLight || {};
  const ids = [...S.list, ...((S.tropics || {}).list || [])].map((s) => s.id);
  check('every season, the tropics\' two as well, has its light', ids.every((id) => L[id] && /^#[0-9A-Fa-f]{6}$/.test(L[id].toward)), ids.filter((id) => !L[id]).join(','));
  check('a season only eases the light a little (by under a third, light within 15%)', ids.every((id) => L[id].by > 0 && L[id].by < 0.34 && Math.abs(L[id].light - 1) <= 0.15));
}
{ // life in the scene (docs/js/scenelife.js, Good to great 7.3): only what the town holds and does
  const LK = D.raw.components.townLife.life;
  const fuelJobs = D.raw.recipes.recipes.filter((r) => SL.burns(D, r.id)), calm = D.raw.recipes.recipes.filter((r) => r.site && r.site.building && !SL.burns(D, r.id));
  check('every job that burns fuel smokes at a building, and the charcoal kiln burns', fuelJobs.length >= 8 && fuelJobs.every((r) => SL.buildingOf(D, r.id)) && SL.burns(D, 'burn-charcoal'), fuelJobs.map((r) => r.id).join(','));
  check('a job that burns nothing never smokes (no smoke from the quarry or the bakery\'s idle oven)', ['quarry-stone', 'weave-cloth'].filter((id) => D.byId.recipe.get(id)).every((id) => !SL.burns(D, id)) && calm.length > 10);
  const spot = { x: 1, z: 2 };
  const w1 = SL.workedAt(D, [{ action: { kind: 'job', id: 'smelt-iron' }, face: {} }, { action: { kind: 'sell' }, face: spot }, { action: { kind: 'job', id: 'gather-stone' }, face: {} }], spot);
  check('what a crew is doing is read off its own work: the smelter, one at the stall, and a job on the land that is no building', w1.working.length === 1 && w1.working[0].id === 'smelter' && w1.working[0].burns && w1.stall === 1, JSON.stringify(w1));
  check('nobody working means nothing worked and nobody at the stall', SL.workedAt(D, [], spot).working.length === 0 && SL.workedAt(D, [], spot).stall === 0);
  const H = SL.Heat(D);
  H.step(0.1, []); check('a building that has not been worked is cold and not heard', H.heat('a') === 0 && !H.worked('a', 20));
  for (let k = 0; k < 40; k++) H.step(0.1, [{ key: 'a', burns: true }, { key: 'b', burns: false }]);
  check('worked, a burning building heats to full and one that burns nothing stays cold', H.heat('a') === 1 && H.heat('b') === 0 && H.worked('b', 20));
  for (let k = 0; k < 100; k++) H.step(0.1, []);
  check('when the work stops the smoke dies away, over heatDownS, and the sound outlasts it only for heardFor', H.heat('a') < 1 && H.heat('a') > 0 && H.worked('a', D.raw.sound.heardFor));
  for (let k = 0; k < 200; k++) H.step(0.1, []);
  check('and an idle smithy has no smoke and is not heard', H.heat('a') === 0 && !H.worked('a', D.raw.sound.heardFor));
  const t = T.newTable({ seed: 3, seats: [{ peopleId: 'human', name: 'A', place: 'vale' }] }), tw = t.seats[0].town;
  tw.buildings = [{ id: 'hut', uid: 'h1' }, { id: 'timber-house', uid: 'h2' }, { id: 'smelter', uid: 's1' }, { id: 'brick-house', uid: 'h3' }];
  tw.workers = 3; tw.trader = null;
  let live = SL.occupancy(D, tw);
  check('workers are put into houses in the order built: the hut\'s one, then the timber house\'s two; the smelter and the empty brick house stay dark', live.h1 === 1 && live.h2 === 2 && !live.s1 && !live.h3, JSON.stringify(live));
  tw.workers = 1; live = SL.occupancy(D, tw);
  check('one worker lights one house only', Object.keys(live).length === 1 && live.h1 === 1);
  tw.workers = 2; tw.trader = { at: null }; live = SL.occupancy(D, tw);
  check('a worker away on the road is not at home to light a window', live.h1 === 1 && !live.h2);
  tw.buildings = [{ id: 'smelter', uid: 's1' }]; tw.workers = 3; tw.trader = null;
  check('workers with no house light nothing', Object.keys(SL.occupancy(D, tw)).length === 0);
  const holders = [{ kind: 'building', id: 'dock', x: 1, z: 1 }, { kind: 'moored', x: 2, z: 2 }, { kind: 'ripe', x: 3, z: 3 }, { kind: 'building', id: 'smelter', x: 4, z: 4 }];
  const fl = SL.birdsFor(D, holders, 'normal');
  check('gulls come for a dock and a moored ship, rooks for a ripe field, and nothing for a smelter', fl.filter((f) => f.kind === 'gulls').length === 2 && fl.filter((f) => f.kind === 'rooks').length === 1 && fl.length === 3, JSON.stringify(fl));
  check('no dock, no ship, no ripe crop: no birds', SL.birdsFor(D, [{ kind: 'building', id: 'smelter', x: 0, z: 0 }], 'normal').length === 0);
  const most = (lv) => Math.max(...['gulls', 'rooks'].map((k) => SL.birdsFor(D, Array.from({ length: 30 }, () => ({ kind: k === 'gulls' ? 'moored' : 'ripe', x: 0, z: 0 })), lv).filter((f) => f.kind === k).reduce((n, f) => n + f.n, 0)));
  check('the Detail setting sets how many birds there are, and more detail never shows fewer', most('low') <= most('normal') && most('normal') <= most('high') && most('low') === LK.birds.byDetail.low.most, `${most('low')}/${most('normal')}/${most('high')}`);
  check('the Detail setting sets how many puffs, in all three of its levels', ['low', 'normal', 'high'].every((l) => LK.smoke.byDetail[l] && LK.birds.byDetail[l]));
  check('the work sounds follow the same list: only buildings somebody does a job at are gated', SL.jobBuildings(D).has('smelter') && !SL.jobBuildings(D).has('shrine') && !SL.jobBuildings(D).has('inn'));
}

{ // magic (docs/js/magic.js): as big as its cost or its worth, building when cast hard on itself, and the eye and the ear read one figure
  const L = MG.list(D), cheap = L.spells.reduce((a, b) => (a.cost <= b.cost ? a : b)), dear = L.spells.reduce((a, b) => (a.cost >= b.cost ? a : b));
  check('the cheapest spell is the smallest and the dearest the biggest', MG.sizeOf(D, 'spell', cheap.id) === 0 && MG.sizeOf(D, 'spell', dear.id) === 1, `${cheap.id} ${dear.id}`);
  check('a dearer spell is never drawn smaller than a cheaper one', L.spells.every((a) => L.spells.every((b) => a.cost <= b.cost ? a.size <= b.size : true)));
  check('a dearer potion is never drawn smaller than a cheaper one, and every potion sits 0 to 1', L.potions.every((a) => a.size >= 0 && a.size <= 1 && L.potions.every((b) => a.baseValue <= b.baseValue ? a.size <= b.size : true)));
  const sm = MG.plan(D, 'spell', cheap.id), bg = MG.plan(D, 'spell', dear.id);
  const grows = ['radiusM', 'seconds', 'riseM', 'light', 'motes', 'glowM'].filter((k) => !(bg.look[k] > sm.look[k]));
  check('everything about a big spell is bigger: its reach, its length, its light and its motes', !grows.length, grows.join(','));
  check('a big spell is heard louder and lower, and the ground answers it; a small one it does not', bg.sound.gain > sm.sound.gain && bg.sound.pitch < sm.sound.pitch && bg.sound.rumble && !sm.sound.rumble);
  check('only a big spell shakes the view', bg.look.shake > 0 && sm.look.shake === 0);
  check('every element and raw mana is heard in its own voice', ['fire', 'earth', 'water', 'air'].every((e) => D.raw.sound.magic.elements.some((x) => x.element === e)) && !!D.raw.sound.magic.mana);
  check('a potion is drunk first; a spell is not', MG.plan(D, 'potion', L.potions[0].id).sound.drink && !sm.sound.drink);
  check('a potion is the element of its elemental ingredients, raw mana without any, and both when two tie', MG.elementsOf(D, 'potion', 'potion-emberguard').join() === 'fire' && MG.elementsOf(D, 'potion', 'potion-vigour').join() === 'mana' && MG.elementsOf(D, 'potion', 'potion-dragonsbane').length === 2);
  const C = MG.Chain(D), first = MG.plan(D, 'spell', cheap.id, { chain: C, now: 0 }), second = MG.plan(D, 'spell', cheap.id, { chain: C, now: 0.5 }), third = MG.plan(D, 'spell', cheap.id, { chain: C, now: 1 });
  check('magic cast on magic builds: each cast in quick succession is bigger than the last, and knows what it chained onto', first.power < second.power && second.power < third.power && third.links === 2 && third.sound.chimes === 2, [first, second, third].map((x) => x.power.toFixed(2)).join(' < '));
  const later = MG.plan(D, 'spell', cheap.id, { chain: C, now: 60 });
  check('a cast long after the last builds on nothing', later.power === later.size && later.links === 0);
  const C2 = MG.Chain(D); for (let i = 0; i < 12; i++) MG.plan(D, 'spell', dear.id, { chain: C2, now: i * 0.1 });
  check('however hard it is cast, magic never grows past the biggest', MG.plan(D, 'spell', dear.id, { chain: C2, now: 1.3 }).power === 1);
  const lv = (d) => MG.plan(D, 'spell', dear.id, { detail: d }).look.motes;
  check('the Detail setting sets how many motes, and more detail never shows fewer', lv('low') < lv('normal') && lv('normal') < lv('high'), `${lv('low')}/${lv('normal')}/${lv('high')}`);
  check('every spell falls somewhere the world can draw', D.raw.arcana.spells.every((s) => D.raw.components.world.magic.reach[s.reach]));
  check('air is drawn in its own ink, a tint of soot, resolved like the cards resolve it', MG.inkOf(D, 'air') === D.raw.palette.ink.tints['40'].hex && MG.inkOf(D, 'fire') === D.raw.palette.inks.oxide.hex);
}

{ // the ways worn between a town's buildings (components.json world.paths, TownLife.paths): looks only
  const P = D.raw.components.world.paths, R = D.raw.components.world.hexRadius;
  const ring = (c, r, n, gap = 0.35) => Array.from({ length: n }, (_, k) => { const a = -Math.PI / 2 + gap + ((Math.PI * 2 - 2 * gap) * (k + 0.5)) / n; return { x: c.x + Math.cos(a) * r, z: c.z + Math.sin(a) * r }; });
  const home = { c: { x: 0, z: 0 }, onRoad: true, rows: [ring({ x: 0, z: 0 }, 17, 6), ring({ x: 0, z: 0 }, 32, 9)] };
  const away = { c: { x: R * 1.5, z: R * 0.87 }, onRoad: false, rows: [ring({ x: R * 1.5, z: R * 0.87 }, 17, 4)] };
  const road = { half: 2.25, top: R * 0.1 };
  const ways = TL.paths([home, away], road, { step: P.stepM, wobble: P.wobble });
  const lanes = ways.filter((x) => x.kind === 'lane'), links = ways.filter((x) => x.kind === 'link');
  check('every ring of buildings gets a lane, and a town off the road one link', lanes.length === 3 && links.length === 1, `${lanes.length} lanes, ${links.length} links`);
  check('every point of every way is a real number', ways.every((x) => x.pts.every((p) => Number.isFinite(p.x) && Number.isFinite(p.z))));
  const onEdge = (p) => Math.abs(Math.abs(p.x) - road.half) < 1e-6 && p.z <= road.top + 1e-6;
  check('a lane of the town on the road runs onto the road at both ends', lanes.slice(0, 2).every((x) => onEdge(x.pts[0]) && onEdge(x.pts[x.pts.length - 1])));
  const near = (p, list) => Math.min(...list.map((q) => Math.hypot(p.x - q.x, p.z - q.z)));
  check('a lane passes every door it serves', home.rows.every((row, k) => row.every((d) => near(d, lanes[k].pts) < 0.05)));
  const L = links[0].pts, ends = [L[0], L[L.length - 1]];
  check('the link joins a door of the town off the road to a door of the town on it', near(ends[0], away.rows.flat()) < 1e-6 && near(ends[1], home.rows.flat()) < 1e-6);
  const gapMax = Math.max(...ways.flatMap((x) => x.pts.slice(1).map((p, i) => Math.hypot(p.x - x.pts[i].x, p.z - x.pts[i].z))));
  check('a way is sampled finely enough to follow the ground', gapMax < P.stepM * 2.5 + P.wobble * 2, `${gapMax.toFixed(2)} m`);
  const coarse = TL.paths([home, away], road, { step: P.flatStepM, wobble: P.wobble });
  const count = (w) => w.reduce((n, x) => n + x.pts.length, 0);
  check('the flat look on a phone lays fewer points', count(coarse) < count(ways) * 0.6, `${count(coarse)} against ${count(ways)}`);
  check('the detail levels drawn flat are real levels', P.flatAt.every((l) => D.raw.components.buildingModel.detail.levels[l]));
  check('a town with no buildings wears no ways', TL.paths([{ c: { x: 0, z: 0 }, onRoad: true, rows: [[]] }], road).length === 0);
}

{ // riding along with your trader (docs/js/journey.js, design note 17): the trip read off the table, and the cart's place on it
  const RA = D.raw.components.world.rideAlong;
  const t = T.newTable({ seed: 2, seats: [{ peopleId: 'human', name: 'A', place: 'vale' }] });
  const tw = t.seats[0].town; tw.effort = 24; tw.stock.grain = (tw.stock.grain || 0) + 6; tw.coin += 50;
  check('no trip is read while the trader is at home', JY.trip(D, t, 0) === null);
  const ok = T.act(t, 0, { kind: 'trip', to: 'harbour', mode: 'porter', load: { grain: 1 } }).ok, tp = JY.trip(D, t, 0);
  check('a trader sent out is a trip, from home to the far place, a day a leg', ok && tp && tp.from === 'vale' && tp.to === 'harbour' && tp.plan.length === tp.legsLeft && JY.daysLeft(tp) === tw.trader.legsLeft, tp ? JSON.stringify([tp.from, tp.to, tp.plan, tp.legsLeft]) : 'none');
  check('the legs cover the whole road between them, every hex once', tp && JY.along(tp, tp.total) === tp.n && tp.hexes.length === tp.n && JY.along(tp, 0) === 0);
  check('half a day is half a leg, and the cart never goes back', tp && Math.abs(JY.along(tp, 0.5) - tp.plan[0] / 2) < 1e-9 && JY.along(tp, 0.25) <= JY.along(tp, 0.75));
  check('the day spent so far moves the cart into today\'s leg, and no further', tp && JY.legsDone(tp, 0) === tp.total - tp.legsLeft && JY.legsDone(tp, 5) === tp.total - tp.legsLeft + 1);
  check('seen from either end the cart is the same hex from the other side', tp && [0, 1, 2.5].every((s) => JY.fromHere(tp, tp.from, s) + JY.fromHere(tp, tp.to, s) === tp.n) && JY.fromHere(tp, 'nowhere', 1) === null);
  const ps = tp ? JY.pieces(tp, tp.from, 1.4, RA.piecesBehind, RA.piecesAhead) : [], back = tp ? JY.pieces(tp, tp.to, tp.n - 1.4, RA.piecesBehind, RA.piecesAhead) : [];
  check('the road is drawn in pieces round the cart, and only hexes the route has', ps.length > 0 && ps.every((p) => p.step >= 0 && p.step < tp.n && p.code) && ps.some((p) => p.step === 1));
  check('the same pieces seen from the far end are the same hexes', back.length === ps.length && back.every((p) => ps.some((q) => q.hex === p.hex && q.step === tp.n - 1 - p.step)), JSON.stringify([ps.map((p) => p.step), back.map((p) => p.step)]));
  const ids = new Set(D.raw.terrain.terrains.map((x) => x.id));
  check('every terrain the road is dressed for is a terrain', Object.keys(RA.props).every((id) => ids.has(id)), Object.keys(RA.props).filter((id) => !ids.has(id)).join(', '));
  check('Skip has a key nothing else uses on the page', /^[a-z]$/.test(RA.skipKey) && !['e', 'm', 'h', 'b', 'k', 'j', 'y', 'n', 'o', 'f', 'r', 'u', 'l', 'q', 't', 'c', 'g', 'x', 'w', 'a', 's', 'd'].includes(RA.skipKey));
  /* riding is going away: the days on the road are the nights the table turns, whether watched or skipped */
  const from = t.round; T.act(t, 0, { kind: 'away' });
  let n = 0; while (JY.trip(D, t, 0) && t.phase === 'actions' && n < tp.legsLeft + RA.slackDays) { const r = t.round; T.wait(t, 1); if (t.round === r) break; n++; }
  check('the ride ends in the far place after as many nights as the road had days', !JY.trip(D, t, 0) && tw.trader && tw.trader.at === 'harbour' && t.round - from === tp.legsLeft, `round ${from} to ${t.round}, ${tp.legsLeft} days`);
}

{ // a monster on its lair's hex (docs/js/monsterform.js, components.json monsterFigure): its blows follow the battle's exchanges, and nothing else
  const K = D.raw.components.monsterFigure, AM = D.raw.components.animalModel;
  const figs = D.raw.monsters.monsters.filter((m) => m.figure);
  check('the Cinder Wolf and the Stone Boar stand as bodies', ['cinder-wolf', 'stone-boar'].every((id) => figs.some((m) => m.id === id)));
  check('every figure wears a body that can strike and fall', figs.every((m) => { const md = AM.heroes.models[m.figure.hero]; const c = Object.assign({}, AM.heroes.clips, md.clips || {}); return c.attack && c.down; }));
  let p = { seenEx: null, clipLeft: 0 };
  const w0 = MF.want(p, { is: 'fight', exchanges: 0 }, K);
  check('a battle starts with it standing ready, not striking', w0.clip === 'idle' && w0.seenEx === 0);
  const w1 = MF.want({ seenEx: 0, clipLeft: 0 }, { is: 'fight', exchanges: 1, wounded: 'you' }, K);
  const w2 = MF.want({ seenEx: 1, clipLeft: 0 }, { is: 'fight', exchanges: 2, wounded: 'them' }, K);
  const w3 = MF.want({ seenEx: 2, clipLeft: 0 }, { is: 'fight', exchanges: 3, wounded: null }, K);
  check('an exchange it won strikes, one it lost flinches, and a standoff is a strike', w1.clip === 'attack' && w2.clip === 'hit' && w3.clip === 'attack' && w1.hold === K.strikeHoldS);
  const w4 = MF.want({ seenEx: 1, clipLeft: 0.5 }, { is: 'fight', exchanges: 1 }, K);
  check('no new exchange plays nothing new until the blow has played out', w4.clip === null && w4.hold === 0.5);
  check('slain, it falls; befriended, it grazes; left alone, it waits', MF.want(p, { is: 'fallen' }, K).clip === 'down' && MF.want(p, { is: 'friend' }, K).clip === 'graze' && MF.want(p, { is: 'wait' }, K).clip === 'idle');
  const t = { seats: [{ hero: { battle: { exchanges: 2, roll: { wounded: 'them' } } } }] };
  const st = MF.state(t, { id: 'x', battle: 0 }, {});
  check('what it is doing is read off the table: the lair being fought and the seat fighting it', st.is === 'fight' && st.seat === 0 && st.exchanges === 2 && st.wounded === 'them' && MF.state(t, { id: 'x', friend: 0 }, {}).is === 'friend' && MF.state(t, null, {}).is === 'gone' && MF.state(t, { id: 'x' }, { fallen: 1 }).is === 'fallen');
}

console.log(failed ? `\n${failed} check(s) failed` : '\nall world checks pass');
process.exit(failed ? 1 : 0);
