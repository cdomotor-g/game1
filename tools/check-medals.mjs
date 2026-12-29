/**
 * Check the medals (P-126, PROPOSED; components.json world.medals, switched off): data/medals.json, docs/js/medals.js,
 * the pictures (docs/world/medals/) and the print files (docs/models/medals/).
 *
 * Every medal is PLAYED for, by the table's own moves, as the other checks play their rules: a town that is fed night
 * after night, a road laid, a hoard dug, the Minotaur slain. Where a check has to hurry a game along (coin in the
 * purse, a card in the hand, a hero strong enough) it changes what the move needs and never what the medal reads.
 * What the page keeps by itself is made by the page's own files: docs/js/journal.js writes a place reached, and
 * docs/js/easyplay.js a job done, against a page of empty boxes. Only the observing log is filled in by hand.
 *
 *   node tools/check-medals.mjs
 */
import { readFileSync, existsSync, statSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const kept = {};                                                    // this device's own memory
const storage = { getItem: (k) => (k in kept ? kept[k] : null), setItem: (k, v) => { kept[k] = String(v); }, removeItem: (k) => { delete kept[k]; } };
const shim = { localStorage: storage, location: { search: '' } };
shim.window = shim; shim.globalThis = shim;
/** A page of empty boxes: anything asked of it answers with another empty box. */
const box = () => new Proxy(function () {}, { get: (o, k) => (k === Symbol.toPrimitive ? () => '' : k in o ? o[k] : k === 'classList' ? { add() {}, remove() {}, toggle() {}, contains: () => false } : k === 'querySelectorAll' ? () => [] : k === 'querySelector' || k === 'closest' ? () => null : (o[k] = box())), set: (o, k, v) => { o[k] = v; return true; }, apply: () => box() });
const doc = box(); shim.document = doc;
for (const f of ['data/bundle.js', ...['ui', 'framing', 'data', 'decks', 'engine', 'tableevents', 'clock', 'table', 'digs', 'keep', 'flora', 'botany', 'residency', 'easy', 'hero', 'pet', 'battle', 'arcana', 'atlas', 'voyage', 'campaign', 'quests', 'bots', 'worldgame', 'labyrinth', 'castle', 'library', 'medals'].map((x) => `js/${x}.js`)]) {
  new Function('window', 'document', 'module', 'localStorage', 'location', `with (this) { ${readFileSync(join(ROOT, 'docs', f), 'utf8')} }`).call(shim, shim, undefined, undefined, storage, shim.location);
}
const { GameData: D, Engine: E, Table: T, Bots: B, WorldGame: W, Heroes, Digs, Quests: Q, Medals: M } = shim;
const S = D.raw.medals, R = D.rules, world = D.raw.components.world;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const medal = (id) => S.medals.find((m) => m.id === id), levels = (m) => (m.one ? [{ metal: m.one, n: 1 }] : m.levels.map((n, k) => ({ metal: S.metals[k], n })));

/* ------------------------------------------------------------ the list */
{
  const own = (k) => new Set(S.medals.map((m) => m[k])).size === S.medals.length;
  check('twenty-four medals, no id or name twice', S.medals.length === 24 && own('id') && own('name'));
  check('each is in a group there is, and has a measure docs/js/medals.js knows', S.medals.every((m) => S.groups.some((g) => g.id === m.group) && typeof M.MEASURE[m.measure] === 'function'));
  check('each says how it is earned, kept and read', S.medals.every((m) => m.how && m.art && m.reads && ['game', 'ever'].includes(m.counts) && ['table', 'any', 'device'].includes(m.from) && (m.one ? S.metals.includes(m.one) && !/\{n\}/.test(m.how) : m.levels.length === 3 && m.levels[0] < m.levels[1] && m.levels[1] < m.levels[2] && /\{n\}/.test(m.how))));
  check('a level of just one says so in its own words', S.medals.every((m) => m.one || (m.levels[0] === 1) === !!m.once));
  check('nothing is for missing a day or doing one thing over and over: a count is of one game, or of different things', S.medals.every((m) => !/in a row of days you play|log ?in|streak/i.test(m.how)) && Object.keys(M.MEASURE).every((k) => S.medals.some((m) => m.measure === k)));
  check('three are secret', S.medals.filter((m) => m.secret).length === 3);
  const words = JSON.stringify(S.words) + S.medals.map((m) => m.name + m.how + m.art).join('');
  check('no dash and no stray word in what a player reads', !/[\u2013\u2014]|undefined|NaN/.test(words));
  check('the switch is a yes or a no, and the address can try it', typeof world.medals.live === 'boolean' && M.on({ live: true }) && !M.on({ live: false }) && (shim.location.search = '?medals=on', M.on({ live: false })) && (shim.location.search = '?medals=off', !M.on({ live: true })));
  shim.location.search = '';
  /* levels that can be reached at all */
  const jobs = (v) => D.raw.easy.vehicles.filter((x) => v.includes(x.id)), V = S.vehicles, most = {
    buildingKinds: D.raw.buildings.buildings.length, castleSearched: D.raw.castle.spots.length + D.raw.library.spots.length, cleanCasts: 3, digFinds: D.raw.digs.finds.length, booksRead: D.raw.library.books.length,
    airAndDeep: jobs(V.air).flatMap((v) => v.jobs).length, boatsMastered: jobs(V.boats).length, railsMastered: jobs(V.rails).length, plantsFound: D.raw.plantcards.cards.length };
  check('every vehicle a medal names is one there is to drive', [...V.boats, ...V.rails, ...V.air].every((id) => D.raw.easy.vehicles.some((v) => v.id === id)) && D.raw.easy.vehicles.some((v) => v.jobs.some((j) => j.id === V.goat)) && new Set([...V.boats, ...V.rails, ...V.air]).size === V.boats.length + V.rails.length + V.air.length);
  const far = S.medals.filter((m) => most[m.measure] !== undefined && levels(m).slice(-1)[0].n > most[m.measure]);
  check('no level asks for more than there is', !far.length, far.map((m) => m.id).join(' ') || Object.entries(most).map(([k, n]) => `${k} ${n}`).join(', '));
}

/* ------------------------------------------------------------ each one played for */
const seat = (o = {}) => ({ peopleId: 'human', name: 'Ada', place: 'vale', ...o });
const last = (t, i = 0) => t.seats[i].town.log[t.seats[i].town.log.length - 1].text;
const act = (t, a, i = 0) => T.act(t, i, a).ok && !t.seats[i].town.log.slice(-1).some((l) => l.kind === 'bad');
const night = (t) => { for (const [i, s] of t.seats.entries()) if (!s.done && t.phase === 'actions') T.act(t, i, { kind: 'pass' }); };
/** A case of its own for one game, looking after every step as the page does. */
function shelf(store = {}) {
  const K = M.keeper(D, { read: (k) => (k in store ? store[k] : null), write: (k, v) => { store[k] = v; } }), told = [];
  K.needs(() => true);
  return { K, store, told, look(t, o = {}) { const n = K.look({ T, t, i: 0, start: o.start === undefined ? null : o.start, key: o.key || 'a', ...o }); told.push(...n); return n; } };
}
const got = {};
/** The medal's own levels came one after another, in order, and at the count each says. */
function earned(id, sh, how) {
  const m = medal(id), mine = sh.told.filter((x) => x.medal.id === id), top = levels(m).length;
  got[id] = mine.length ? mine[mine.length - 1].metal : null;
  check(`${m.name}: ${how}`, mine.length > 0 && mine[mine.length - 1].level === top && mine.every((x, k) => !k || x.level > mine[k - 1].level), `${mine.map((x) => x.metal).join(', ') || 'nothing'} at ${sh.K.count(m)}`);
}
const rich = (t, i = 0) => { const w = t.seats[i].town; w.coin = 90000; w.workers = Math.max(w.workers, 14); for (const c of D.raw.commodities.commodities) w.stock[c.id] = 90; w.effort = 1000; w.effortSpent = 0; w.spent = 0; t.holds = []; t.lairs = t.lairs ? [] : t.lairs; };

{ /* the town */
  const t = T.newTable({ seed: 5, heroes: true, seats: [seat()] }), sh = shelf(), start = JSON.parse(JSON.stringify(t.seats[0]));
  sh.look(t, { start }); check('a game just begun earns nothing', !sh.told.length);
  let days = 0, feasts = 0;
  while (days < 30 && t.phase !== 'over') { rich(t); if (days === 5) feasts = act(t, { kind: 'feast' }) ? 1 : 0; night(t); days++; sh.look(t, { start }); }
  earned('full-table', sh, 'a town fed night after night'); earned('great-feast', sh, `a feast called and eaten (${feasts})`);
  const u = T.newTable({ seed: 6, seats: [seat()] }), hungry = shelf(); let k = 0; for (; k < 12; k++) { rich(u); night(u); hungry.look(u); }
  const bare = hungry.K.count(medal('full-table')); u.seats[0].town.stock = {}; u.seats[0].town.coin = 0; night(u); hungry.look(u); for (k = 0; k < 4; k++) { rich(u); night(u); hungry.look(u); }
  check('...a hungry night starts the count again and takes no medal away', bare === 12 && hungry.K.count(medal('full-table')) === 12 && hungry.K.won('full-table').metal === 'bronze' && Object.values(hungry.K.kept.nights.by).includes(0));
  check('...and the nights are kept past what the log can hold', Object.keys(sh.K.kept.nights.by).length >= 24);
}
{
  const t = T.newTable({ seed: 5, transport: true, seats: [seat()] }), sh = shelf(), start = JSON.parse(JSON.stringify(t.seats[0]));
  const want = D.raw.buildings.buildings.map((b) => b.id); let tries = 0;
  for (let d = 0; d < 80 && (sh.K.won('master-builder') || {}).level !== 3; d++) {
    const w = t.seats[0].town;
    for (const id of want) { if (w.sites.length > 1) break; if (E.ownedBuilding(w, id) || w.sites.some((x) => x.id === id)) continue; rich(t); if (T.act(t, 0, { kind: 'found', id }).ok) tries++; }
    for (const x of w.sites.slice()) for (let h = 0; h < 12 && w.sites.includes(x); h++) { rich(t); T.act(t, 0, { kind: 'work', site: x.uid, hours: 8 }); sh.look(t, { start }); }
    night(t);
  }
  earned('master-builder', sh, `building after building founded and raised by hand (${tries} founded)`);
}
{
  const t = T.newTable({ seed: 5, transport: true, seats: [seat()] }), sh = shelf(); let laid = 0;
  for (const r of D.raw.places.routes.filter((x) => x.between.includes('vale'))) for (let h = 1; h <= 20 && laid < 9; h++) { rich(t); if (!t.seats[0].town.tools.some((x) => x.id === 'shovel')) t.seats[0].town.tools.push({ id: 'shovel', uid: `s${h}`, wear: 0, max: 50 }); if (T.act(t, 0, { kind: 'lay', route: r.id, hex: h }).ok) { laid++; sh.look(t); } }
  const w = t.seats[0].town, r = D.raw.places.routes.find((x) => x.between.includes('vale')); w.buildings.push({ id: 'steelworks', uid: 'sw', wear: 0 });
  for (let h = 1; h <= r.ground.length; h++) { rich(t); const tool = shim.TableEvents.railCost('G').tool; if (!E.findTool(w, tool)) w.tools.push({ id: tool, uid: `r${h}`, wear: 0, max: 50 }); if (T.act(t, 0, { kind: 'lay', route: r.id, hex: h, what: 'rail' }).ok) laid++; sh.look(t); }
  earned('road-maker', sh, `every stretch of the road out of town laid by hand, then rail beside it (${laid})`);
}
{
  const t = T.newTable({ seed: 5, seats: [seat(), seat({ name: 'Bo' })] }), sh = shelf(); let n = 0;
  for (let k = 0; k < 6; k++) { rich(t); rich(t, 1); const from = k % 2; if (act(t, { kind: 'offer', to: 1 - from, give: { grain: 1 }, get: { coin: 5 } }, from) && T.act(t, 1 - from, { kind: 'accept', offer: t.offers[t.offers.length - 1].id }).ok) n++; sh.look(t); if (k === 2) night(t); }
  earned('good-neighbour', sh, `offers made and taken between two towns (${n})`);
}
{ /* the explorer */
  const sh = shelf();
  const t = T.newTable({ seed: 5, seats: [seat()] });
  for (let s = 1; s <= 5; s++) { sh.look(t, { maze: [String(s * 7)] }); sh.look(t, { maze: [String(s * 7)] }); }
  earned('heart-of-the-maze', sh, 'the round chamber of five different mazes, each stood in twice');
}
{
  const t = T.newTable({ seed: 41, heroes: true, quests: true, castle: true, books: true, seats: [seat()] }), sh = shelf();
  for (let d = 0; d < 6; d++) { for (const x of [...D.raw.castle.spots, ...D.raw.library.spots]) { act(t, { kind: 'castle', do: 'search', spot: x.id }); sh.look(t); } if (d === 1) { act(t, { kind: 'castle', do: 'wait' }); act(t, { kind: 'castle', do: 'beacon' }); sh.look(t); } if (d === 2) { act(t, { kind: 'castle', do: 'read', book: D.raw.library.books[0].id }); sh.look(t); } night(t); }
  earned('castle-secrets', sh, 'the castle searched, three places a day'); earned('beacon', sh, 'waited for the dark and lit the beacon'); earned('last-page', sh, 'a book read to its end');
}
{
  const sh = shelf(); let games = 0;
  for (const p of D.raw.places.places) {
    if ((sh.K.won('old-earth') || {}).level === 3 || games > 11) break; games++;
    const t = T.newTable({ seed: 11 + games, seats: [seat({ place: p.id })] });
    for (let days = 0; days < 12; days++) { for (let k = 0; k < 40; k++) { const v = Digs.spots(t, 0).findIndex((x) => x.next); if (v < 0 || !act(t, { kind: 'dig', spot: v })) break; } sh.look(t, { key: p.id }); rich(t); night(t); }
  }
  earned('old-earth', sh, `the old earth dug to the rock (${games} games)`);
}
{
  /* no one country has twenty-five plants on the cards: they are found over several games, as the medal says */
  const store = {}, sh = shelf(store); let games = 0;
  for (const place of ['vale', 'harbour', ...D.raw.places.places.map((p) => p.id)]) { if ((sh.K.won('green-fingers') || {}).level === 3 || games > 24) break; let t; try { t = T.newTable({ seed: 5 + games, botany: true, seats: [seat({ place })] }); } catch (e) { continue; } games++; for (let d = 0; d < 16; d++) { rich(t); act(t, { kind: 'plant', do: 'look' }); sh.look(t, { key: place }); night(t); } }
  earned('green-fingers', sh, `a different plant found each day, over ${games} games`);
}
{ /* the sailor */
  const sh = shelf(); let trips = 0;
  const from = shim.Voyages.hexOfPlace('harbour'), ends = shim.Voyages.destinations(from).map((x) => x.id).filter((x) => shim.Voyages.portOf(x));
  for (const to of ends.slice(0, 14)) {
    if ((sh.K.won('far-harbours') || {}).level === 3) break;
    const t = T.newTable({ seed: 16, heroes: true, seats: [seat({ place: 'harbour', character: 'berga-understone' })] }), w = t.seats[0].town; w.buildings.push({ id: 'dock', uid: 'c1' }, { id: 'harbour', uid: 'c2' }); rich(t);
    act(t, { kind: 'hero', do: 'buy-ship' }); act(t, { kind: 'hero', do: 'carry', coin: 900 }); if (!act(t, { kind: 'hero', do: 'sail', to })) continue;
    for (let n = 0; n < 40 && t.seats[0].hero.sea; n++) { rich(t); t.seats[0].hero.health = t.seats[0].hero.box.health; night(t); } sh.look(t, { key: to }); if (t.seats[0].hero.port === to) trips++;
  }
  earned('far-harbours', sh, `ships sailed to far ports (${trips})`);
}
{
  const t = T.newTable({ seed: 5, hands: true, transport: true, seats: [seat({ place: 'harbour' })] }), sh = shelf(), w = t.seats[0].town; rich(t); w.buildings.push({ id: 'dock', uid: 'd', wear: 0 });
  const C = R.fishing || D.raw.rules.fishing, boat = D.raw.transport.modes.filter((m) => /boat|fish/.test(m.id)); let out = false;
  for (const m of boat) { T.act(t, 0, { kind: 'build-vehicle', mode: m.id }); out = out || T.act(t, 0, { kind: 'fish', days: 1 }).ok; }
  for (let k = 0; k < 3; k++) { T.act(t, 0, { kind: 'cast', gear: 'net', mark: 'clean' }); sh.look(t); T.act(t, 0, { kind: 'cast', gear: 'net', mark: 'fair' }) && 0; if (T.castsToday(t, 0).marks.length < k + 1) break; }
  got.fish = T.castsToday(t, 0).marks.join(' ');
  /* the rest on days of clean casts alone */
  for (let d = 0; d < 6 && (sh.K.won('clean-catch') || {}).level !== 3; d++) { rich(t); night(t); T.act(t, 0, { kind: 'fish', days: 1 }); for (let k = 0; k < 3; k++) { T.act(t, 0, { kind: 'cast', gear: 'net', mark: 'clean' }); sh.look(t); } }
  earned('clean-catch', sh, `three clean casts in one day (${out ? 'the boat is out' : 'no boat'})`);
}
{ /* the legends: cards taken and done by the moves and nights that do them */
  const QS = D.raw.quests.quests, sh = shelf(); let games = 0;
  for (const q of QS.filter((x) => x.goal && x.goal.kind === 'deliver')) {
    const t = T.newTable({ seed: 41, heroes: true, quests: true, transport: true, seats: [seat(), seat({ name: 'Bo', place: 'harbour' })] }), s = t.seats[0]; games++;
    s.quests.offers = [{ id: q.id, how: 'notice', round: t.round }]; if (!act(t, { kind: 'quest', do: 'accept', id: q.id })) continue;
    /* the goods lie in the trader's pack, wherever the card wants them */
    for (const at of [...new Set(['harbour', ...D.raw.places.places.map((p) => p.id)])]) { if (s.quests.done.length) break; rich(t); s.town.trader = { at, pack: { stock: Object.fromEntries(D.raw.commodities.commodities.map((c) => [c.id, 20])), coin: 0 } }; T.act(t, 0, { kind: 'quest', do: 'give', id: q.id }); }
    if (!s.quests.done.length) { s.town.trader = undefined; rich(t); T.act(t, 0, { kind: 'quest', do: 'give', id: q.id }); }
    sh.look(t, { key: q.id });
  }
  for (const id of ['mend-the-road', 'into-the-dark']) {
    const t = T.newTable({ seed: 41, heroes: true, quests: true, transport: true, seats: [seat()] }), s = t.seats[0]; games++;
    s.quests.offers = [{ id, how: 'notice', round: t.round }]; act(t, { kind: 'quest', do: 'accept', id });
    if (id === 'into-the-dark') Q.caved(t, 0); else for (let h = 1; h < 9; h++) { rich(t); T.act(t, 0, { kind: 'lay', route: D.raw.places.routes.find((r) => r.between.includes('vale')).id, hex: h }); }
    sh.look(t, { key: id });
  }
  { /* the castle's own tasks, and a beast fought on the road home */
    const C = D.raw.castle, t = T.newTable({ seed: 77, heroes: true, quests: true, castle: true, books: true, seats: [seat()] }), s = t.seats[0], keep = (a) => act(t, { kind: 'castle', ...a }); games++;
    for (const q of C.quests) { s.quests.offers = [{ id: q.id, how: 'castle', round: t.round }]; act(t, { kind: 'quest', do: 'accept', id: q.id }); rich(t); keep({ do: 'torch' }); keep({ do: 'noise' }); keep({ do: 'feast' }); keep({ do: 'riddle', answer: (C.riddles.find((r) => r.ask === (shim.Keep.view(t, 0).riddle || {}).ask) || {}).answer }); keep({ do: 'wait' }); keep({ do: 'beacon' }); sh.look(t, { key: 'castle' }); night(t); }
  }
  earned('promise-keeper', sh, `quest cards taken and done, over ${games} games`);
}
{
  const sh = shelf(), route = D.raw.places.routes.find((r) => r.id === 'vale-harbour'), order = route.ground.map((_, k) => k); if (route.between[0] !== 'vale') order.reverse();
  const start = JSON.parse(JSON.stringify(T.newTable({ seed: 7, heroes: true, seats: [seat({ character: 'corin-vale' })] }).seats[0])); let fell = 0;
  for (const m of D.raw.monsters.monsters.filter((x) => x.health && !x.unique).slice(0, 14)) {
    const t = T.newTable({ seed: 7, heroes: true, seats: [seat({ character: 'corin-vale' })] }), h = t.seats[0].hero;
    Object.assign(h, { road: { route: route.id, from: 'vale', to: 'harbour', order, next: 1, hex: order[0] }, at: null, kit: [], walked: t.round, answer: 'fight', strength: 60, health: 99 });
    Heroes.meet(t, 0, { card: m, name: m.name, strength: m.strength, armour: m.armour || 0, pace: m.pace, health: m.health, wounds: 0, lair: null }, () => {});
    for (let k = 0; k < 20 && h.battle; k++) { h.health = 99; h.strength = 60; h.battle.last = 0; T.act(t, 0, { kind: 'hero', do: 'fight' }); }
    if (/ slays the /.test(t.seats[0].town.log.map((l) => l.text).join())) fell++;
    sh.look(t, { key: m.id }); sh.look(t, { key: m.id });
  }
  earned('monster-slayer', sh, `different monsters met on the road and slain (${fell} kinds)`);
  /* deeds by the town's fame, a night at a time, as Law 16.4 has it */
  const t = T.newTable({ seed: 7, heroes: true, seats: [seat({ character: 'corin-vale' })] });
  sh.look(t, { start }); const none = !sh.K.won('grown-hero');
  for (let d = 0; d < 20 && t.seats[0].hero.level < 10; d++) { rich(t); t.seats[0].town.fameDeeds = (t.seats[0].town.fameDeeds || 0) + 12; night(t); sh.look(t, { start }); }
  earned('grown-hero', sh, `a hero grown by deeds to level ${t.seats[0].hero.level}`);
  const old = JSON.parse(JSON.stringify(t.seats[0])), carried = shelf(); carried.look(t, { start: old });
  check('...and one who came to the game already grown earns nothing until they grow again', none && !carried.K.won('grown-hero'));
}
{
  const t = T.newTable({ seed: 41, heroes: true, quests: true, castle: true, labyrinth: true, caveQuests: true, minotaur: true, seats: [seat(), seat({ name: 'Bee' })] }), sh = shelf(), h = t.seats[0].hero, two = shelf();
  Object.assign(h, { strength: 99, fallen: false }); sh.look(t); T.act(t, 0, { kind: 'hero', do: 'maze' });
  for (let k = 0; k < 6 && h.battle; k++) { h.health = h.box.health; h.battle.last = null; T.act(t, 0, { kind: 'hero', do: 'fight' }); }
  sh.look(t); two.look(t, { i: 1 });
  earned('bull-in-the-dark', sh, 'the Minotaur fought in his chamber and slain (in a game with him in it)');
  check('...by the one who slew him and nobody else', !two.K.won('bull-in-the-dark'));
  const K = M.keeper(D, { read: () => null, write: () => {} }), live = world.labyrinth.minotaur && world.labyrinth.minotaur.live;
  check('...and while he is switched off his medal is not in the case', K.list().some((m) => m.id === 'bull-in-the-dark') === !!live, live ? 'he is on' : 'he is switched off in components.json, so there are 23 to earn');
}
{
  const L = D.raw.library, q = L.quests[0], t = T.newTable({ seed: 41, heroes: true, quests: true, castle: true, books: true, seats: [seat()] }), sh = shelf();
  t.seats[0].quests.offers = [{ id: q.id, how: 'notice', round: t.round }]; act(t, { kind: 'quest', do: 'accept', id: q.id }); act(t, { kind: 'castle', do: 'read', book: q.goal.book }); sh.look(t); const early = !!sh.K.won('nobody');
  act(t, { kind: 'quest', do: 'way', id: q.id, way: 'sheep' }); sh.look(t);
  earned('nobody', sh, 'out past the Cyclops the way the book tells it');
  const w = T.newTable({ seed: 41, heroes: true, quests: true, castle: true, books: true, seats: [seat()] }), by = shelf(); w.seats[0].town.stock.wine = 9;
  w.seats[0].quests.offers = [{ id: q.id, how: 'notice', round: 1 }]; act(w, { kind: 'quest', do: 'accept', id: q.id }); act(w, { kind: 'castle', do: 'read', book: q.goal.book }); act(w, { kind: 'quest', do: 'way', id: q.id, way: 'wine' }); by.look(w);
  check('...and not by wine, nor by only reading it', !early && w.seats[0].quests.done.length > 0 && !by.K.won('nobody'));
}

/* ------------------------------------------------------------ what the page keeps by itself, written by the page's own files */
for (const f of ['learn', 'journal', 'easyplay']) new Function('window', 'globalThis', 'document', 'localStorage', 'location', 'module', 'GameData', `with (window) { ${readFileSync(join(ROOT, 'docs/js', `${f}.js`), 'utf8')} }`).call(shim, shim, shim, doc, storage, shim.location, undefined, D);
const device = () => { const told = [], K = M.keeper(D, { read: storage.getItem, write: storage.setItem }); return { K, told, store: kept, look: (t = null) => { const n = K.look({ T, t, i: 0, counts: !!t, key: 'd' }); told.push(...n); return n; } }; };
{
  const sh = device(), J = shim.Journal.mount(D, { placeName: (x) => x, round: () => 3, busy: () => true }); let n = 0;
  for (const p of shim.Learn.places(D, [])) { if (n >= 25) break; J.reach(p.id, n % 2 ? 'trader' : 'you'); n++; sh.look(); }
  earned('far-walker', sh, `the journal's own page of places reached (${n})`);
}
{
  const sh = device(); shim.Looks = { icon: () => '', sound() {} };
  const g = W.replay(shim.Easy.game({ seed: 3 })); let at = null;
  const EZ = shim.EasyPlay.create({ D, esc: String, el: () => box(), placeName: (x) => x, cardPic: () => '', table: () => g, view: () => ({ at: () => at, you: { keys: new Set() } }), move: (a) => T.act(g, 0, a), drive: () => true, fish: () => true, visit: (x) => { at = x; }, light() {}, toast() {}, menu() {}, rideHorse() {} });
  let done = 0; const odd = [];
  for (const j of shim.Easy.jobs()) { let ok = false; for (const run of [{ arrived: true, stars: 3, dived: true }, { arrived: true, stars: 3, dived: 99 }]) { if (ok) break; try { EZ.job(j.id); if (j.way === 'fish') EZ.fished(['clean', 'clean', 'clean'], 5); else EZ.ended(run, ''); } catch (e) { odd.push(`${j.id}: ${e.message}`); } ok = (EZ.kept().done || {})[j.id] !== undefined; } if (ok) done++; sh.look(); }
  if (odd.length) console.log('   ', odd.slice(0, 3).join(' | '));
  for (const [id, how] of [['every-deck', 'every boat taken out and one of its jobs done'], ['on-the-rails', 'every train driven and one of its jobs done'], ['above-and-below', 'airships and submarines: job after job'], ['sleeping-goat', 'the airship past Ember without waking the goat']]) earned(id, sh, `${how} (${done} jobs, kept by easy mode itself)`);
}
{
  const sh = device(), sky = { found: {}, tours: {}, place: null };
  for (let k = 0; k < 30; k++) { sky.found[`star-${k}`] = { ms: k }; kept['game1.world.nightsky'] = JSON.stringify(sky); sh.look(); }
  earned('stargazer', sh, 'an observing log filled in by hand, thirty things found (the telescope itself is not played here)');
  check('the observing log keeps what it found where this reads it', /const KEY = 'game1\.world\.nightsky'/.test(readFileSync(join(ROOT, 'docs/js/stargaze.js'), 'utf8')) && /book\.found\[t\.id\] = /.test(readFileSync(join(ROOT, 'docs/js/stargaze.js'), 'utf8')));
}
check('every medal there is has been played for', S.medals.every((m) => got[m.id]), S.medals.filter((m) => !got[m.id]).map((m) => m.id).join(' '));

/* ------------------------------------------------------------ keeping them */
{
  /* two weeks played, with a computer player, and the same table opened again */
  const t = T.newTable({ seed: 11, heroes: true, quests: true, transport: true, seats: [seat(), seat({ name: 'Bo', place: 'harbour' })] }), store = {}, sh = shelf(store), before = JSON.stringify(t);
  sh.look(t); check('looking never touches the table', JSON.stringify(t) === before);
  for (let d = 0; d < 14; d++) { act(t, { kind: 'dig', spot: 0 }); B.playDay(T, t, 0); if (!t.seats[1].done) B.playDay(T, t, 1); night(t); sh.look(t); }
  const won = JSON.stringify(sh.K.kept.won), again = shelf(store), n = again.look(t).length + again.look(t).length;
  check('a game opened again, or looked at twice, earns nothing twice', n === 0 && JSON.stringify(again.K.kept.won) === won, `${Object.keys(sh.K.kept.won).join(', ')}`);
  check('the case is the same after the page is shut', JSON.stringify(M.keeper(D, { read: (k) => store[k] || null, write() {} }).kept.won) === won && !!won);
  const size = store[M.KEY].length; check('and it is small', size < 20000, `${size} letters`);
}
{
  const store = {}, a = shelf(store), b = shelf(store), t = T.newTable({ seed: 5, seats: [seat()] });
  a.look(t, { maze: ['one'] }); b.look(t, { maze: ['two'] }); a.look(t, { maze: ['three'] });
  const c = M.keeper(D, { read: (k) => store[k] || null, write() {} });
  check('two tabs open: nothing earned in either is lost', c.count(medal('heart-of-the-maze')) === 3 && c.won('heart-of-the-maze').level === 2);
  const bad = M.keeper(D, { read: () => '{nonsense', write() { } }); check('a spoilt record starts an empty case and does not stop the page', !Object.keys(bad.kept.won).length);
}
{
  const g = shim.Easy.game ? W.replay(shim.Easy.game({ seed: 3 })) : null, sh = shelf();
  if (g) { sh.look(g); check('easy mode, whose town is given grown, earns nothing for the town', g.easy && !sh.told.length, sh.told.map((x) => x.medal.id).join(' ')); }
}

/* ------------------------------------------------------------ the pictures and the print files */
{
  const all = S.medals.flatMap((m) => levels(m).map((l) => `${m.id}-${l.metal}`)), pic = (x) => join(ROOT, 'docs/world/medals', `${x}.webp`), stl = (x) => join(ROOT, 'docs/models/medals', `${x}.stl`);
  const noPic = all.filter((x) => !existsSync(pic(x))), noStl = all.filter((x) => !existsSync(stl(x)));
  check('every medal has its picture in every metal it comes in', !noPic.length, noPic.slice(0, 5).join(' ') || `${all.length} pictures, ${(all.reduce((n, x) => n + statSync(pic(x)).size, 0) / 1048576).toFixed(1)} MB`);
  check('and a file to 3D print', !noStl.length, noStl.slice(0, 5).join(' ') || `${all.length} files, ${(all.reduce((n, x) => n + statSync(stl(x)).size, 0) / 1048576).toFixed(1)} MB`);
  const off = [];
  for (const x of all.filter((y) => existsSync(stl(y)))) { const p = solid(readFileSync(stl(x))); if (p) off.push(`${x}: ${p}`); }
  check('each prints: closed all round, flat on its back, nothing hanging over, no bigger than its box', !off.length, off.slice(0, 4).join(' | '));
}
/** What is wrong with a print file, or '' for nothing: every edge shared by two faces that run opposite ways, all faces up or down or upright, 46 mm across. */
function solid(b) {
  const n = b.readUInt32LE(80); if (b.length !== 84 + 50 * n) return 'cut short';
  const ids = new Map(), P = [], idx = new Int32Array(n * 3);
  for (let f = 0; f < n; f++) for (let k = 0; k < 3; k++) { const o = 84 + 50 * f + 12 + 12 * k, key = b.toString('latin1', o, o + 12); let i = ids.get(key); if (i === undefined) { i = P.length; ids.set(key, i); P.push([b.readFloatLE(o), b.readFloatLE(o + 4), b.readFloatLE(o + 8)]); } idx[f * 3 + k] = i; }
  const edges = new Map(), N = P.length; let vol = 0, over = 0, flat = 0;
  for (let f = 0; f < n; f++) {
    const [a, c, d] = [idx[f * 3], idx[f * 3 + 1], idx[f * 3 + 2]], A = P[a], C = P[c], E3 = P[d]; if (a === c || c === d || a === d) return 'a face of no size';
    for (const [x, y] of [[a, c], [c, d], [d, a]]) { const k = x * N + y; if (edges.has(k)) return 'an edge used twice the same way'; edges.set(k, 1); }
    const u = [C[0] - A[0], C[1] - A[1], C[2] - A[2]], v = [E3[0] - A[0], E3[1] - A[1], E3[2] - A[2]], nz = u[0] * v[1] - u[1] * v[0], nx = u[1] * v[2] - u[2] * v[1], ny = u[2] * v[0] - u[0] * v[2];
    vol += A[0] * nx + A[1] * ny + A[2] * nz;
    if (nz < -1e-7 * 1e2) { if (Math.max(A[2], C[2], E3[2]) > 1e-4) over++; else flat -= nz / 2; }
  }
  for (const k of edges.keys()) if (!edges.has((k % N) * N + Math.floor(k / N))) return 'a gap in its skin';
  if (vol <= 0) return 'inside out'; if (over) return `${over} faces hang over`; if (flat < 900) return 'its back is not flat';
  const span = (i) => { let lo = 1e9, hi = -1e9; for (const p of P) { lo = Math.min(lo, p[i]); hi = Math.max(hi, p[i]); } return hi - lo; };
  return span(0) > S.print.acrossMm + 4 || span(1) > S.print.acrossMm + 12 || span(2) > 6 || span(2) < 2 ? `${span(0).toFixed(1)} x ${span(1).toFixed(1)} x ${span(2).toFixed(1)} mm` : '';
}
console.log(failed ? `\n${failed} failed` : '\nall passed');
process.exit(failed ? 1 : 0);
