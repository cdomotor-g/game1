#!/usr/bin/env node
/**
 * Raiders who come to a town (Law 15.1; P-130; live), checked against data/raids.json and docs/js/raids.js:
 *
 *   - a warning, a day to get ready, then the raid; the days between are the ones in the data
 *   - each way of getting ready costs what it says, once, only on the day of the warning, and counts where it says
 *   - the best of three waves, each with one right answer among three, and every sum as printed in the log
 *   - winning pays coin, deeds and a mark of danger; losing takes a quarter, or half as much when hidden, and one
 *     building, never the town hall, which ordinary work mends; nobody ever falls
 *   - paying them off, nobody answering, a computer's town, an away player
 *   - the raid event card is the warning; a table set without raiders refuses the move and plays exactly as it did
 *
 *   node tools/check-raids.mjs
 */
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
const load = (file) => new Function('window', 'document', 'module', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined, undefined);
for (const f of ['docs/data/bundle.js', ...['ui', 'framing', 'data', 'engine', 'tableevents', 'clock', 'table', 'digs', 'keep', 'raven', 'hero', 'battle', 'arcana', 'atlas', 'voyage', 'campaign', 'quests', 'bots', 'worldgame', 'townsfolk', 'raids'].map((x) => `docs/js/${x}.js`)]) load(f);
const { GameData: D, Table: T, Raids: RA, Townsfolk: TF, TableEvents: TE, WorldGame: WG } = shim;
const C = D.raw.raids;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const table = (o = {}) => T.newTable({ seed: 41, heroes: true, townsfolk: true, raids: true, seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }], ...o });
const act = (t, a, i = 0) => T.act(t, i, { kind: 'raid', ...a }).ok;
const night = (t) => { const r = t.round; for (let k = 0; k < 20 && t.round === r; k++) { for (const c of (t.choices || []).slice()) T.act(t, c.seat || 0, { kind: 'choose', id: c.id, pick: (c.options && c.options[0] && c.options[0].id) || 0 }); T.act(t, 0, { kind: 'pass' }); } if (t.round === r) throw new Error('the day would not end'); };
const right = (v) => C.tries.find((x) => x.sees === v.sees).answer;
const wrong = (v) => v.answers.find((a) => a.id !== right(v)).id;
const warned = (t) => { for (let k = 0; k < 30; k++) { const v = RA.view(t, 0); if (v && v.state === 'warned') return v; night(t); } return null; };

/* ---- the data */
check('it is on for players, on the designer\'s word', D.raw.components.world.raids.live === true);
check('every try has one answer, and every answer a try', C.tries.every((x) => C.answers.some((a) => a.id === x.answer)) && C.answers.every((a) => C.tries.filter((x) => x.answer === a.id).length === 1));
check('every raider has a model', C.foes.every((f) => f.crew.every((c) => existsSync(join(ROOT, `docs/world/models/people/${c}.glb`)))));
check('no word in it is too hard for a child', !/kill|dead|blood|slaughter|murder|corpse/i.test(JSON.stringify([C.foes, C.tries, C.win, C.lose, C.payOff])));

/* ---- the days */
{
  const first = [], gaps = [];
  for (let seed = 1; seed <= 60; seed++) {
    const t = table({ seed }); const v = warned(t); first.push(t.round);
    const at = t.round; night(t);
    if (!RA.view(t, 0) || RA.view(t, 0).state !== 'here' || t.round !== at + 1) { first.push(-1); continue; }
    act(t, { do: 'leave' }); gaps.push(t.seats[0].raid.next - t.round);
  }
  check('the first warning comes on days 5 to 8', Math.min(...first) >= 5 && Math.max(...first) <= 8, `days ${Math.min(...first)} to ${Math.max(...first)}`);
  check('and the next is 8 to 12 days after', Math.min(...gaps) >= 8 && Math.max(...gaps) <= 12);
}
/* ---- getting ready */
{
  const t = table(), s = t.seats[0]; const v = warned(t);
  s.town.stock.logs = 5; s.town.coin = 100; s.town.effortSpent = 0; s.folk = undefined;
  check('no wave before they come', !act(t, { do: 'wave', answer: 'brace' }));
  check('no friends, nobody to call', !act(t, { do: 'ready', what: 'call' }));
  TF.act(t, 0, { do: 'take', job: 'ferry-crossing' }); s.folk.job = null; s.folk.done = { 'ferry-crossing': { round: 1 }, 'one-net': { round: 1 }, 'scholars-lamps': { round: 1 } };
  const b0 = RA.view(t, 0).first, hrs = s.town.effortSpent;
  const did = ['gate', 'watch', 'hide', 'call'].map((what) => act(t, { do: 'ready', what }));
  check('four ways to get ready, each costing what it says', did.every(Boolean) && s.town.stock.logs === 4 && s.town.coin === 88 && s.town.effortSpent === hrs + 4, did.join(' '));
  check('each once', !act(t, { do: 'ready', what: 'gate' }));
  const now = RA.view(t, 0);
  check('the gate counts on the first wave only, the watch and two friends on all', now.first === b0 + 2 + 1 + 2 && RA.stands(t, 0, 1).reduce((n, x) => n + x.add, 0) === b0 + 3);
  night(t);
  check('they come the next dawn, and it is too late to get ready', RA.view(t, 0).state === 'here' && !act(t, { do: 'ready', what: 'hide' }));
  const coin = s.town.coin, level = [s.hero.level, s.hero.deeds].join();
  for (let k = 0; k < 3 && s.raid.now; k++) act(t, { do: 'wave', answer: right(RA.view(t, 0)) });
  const last = s.raid.last;
  check('a ready town that answers well wins, and is paid', last.won === true && s.town.coin === coin + C.foes[0].coin && [s.hero.level, s.hero.deeds].join() !== level && s.folk.marks.danger === 1);
  check('every sum is right', last.waves.every((w) => w.held === (w.yours + w.strong >= w.theirs + w.foe) && w.yours >= 1 && w.yours <= 6));
}
/* ---- losing */
function lose(t, prep = []) {
  const s = t.seats[0]; warned(t);
  for (const p of prep) act(t, { do: 'ready', what: p });
  night(t); s.hero.strength = 0; s.hero.kit = []; s.hero.health = 2;
  s.town.stock = { grain: 40, logs: 8, water: 20, bread: 10 }; s.town.coin = 100;
  s.town.buildings.push({ uid: 901, id: 'bakery' });
  for (let k = 0; k < 3 && s.raid.now; k++) act(t, { do: 'wave', answer: wrong(RA.view(t, 0)) });
  return s;
}
{
  let t, s; for (let seed = 1; seed < 40; seed++) { t = table({ seed }); s = lose(t); if (s.raid.last.won === false) break; }
  const L = s.raid.last;
  check('losing takes a quarter', L.won === false && L.lost.coin === 25 && s.town.coin === 75 && L.lost.goods.grain === 10 && s.town.stock.grain === 30, JSON.stringify(L.lost));
  check('nobody falls', s.hero.health >= 1 && !s.hero.fallen);
  const site = s.town.sites.find((x) => x.raid);
  check('one building stands damaged, and not the town hall', !!L.building && !!site && site.repair && site.id !== 'town-hall' && !s.town.buildings.some((b) => b.uid === site.uid), site && `${site.id} ${site.points}/${site.need}`);
  let worked = 0; for (let k = 0; k < 12 && s.town.sites.some((x) => x.raid); k++) { s.town.stock.water = 20; s.town.stock.bread = 20; while (s.town.sites.some((x) => x.raid && x.points < x.need) && T.act(t, 0, { kind: 'work', site: site.uid, hours: 1 }).ok) worked++; night(t); }
  check('ordinary work mends it', s.town.buildings.some((b) => b.id === site.id) && !s.town.sites.some((x) => x.raid), `${worked} hours`);
  for (let seed = 1; seed < 40; seed++) { t = table({ seed }); s = lose(t, ['hide']); if (s.raid.last.won === false) break; }
  check('hidden goods halve it', s.raid.last.won === false && s.raid.last.lost.coin === 12, JSON.stringify(s.raid.last.lost));
}
/* ---- the other ways it can end */
{
  let t = table(), s = t.seats[0]; warned(t); s.town.coin = 100;
  check('they can be paid to go', act(t, { do: 'pay' }) && s.town.coin === 70 && !s.raid.now && s.raid.last.won === null);
  t = table(); s = t.seats[0]; warned(t); night(t); night(t);
  check('nobody meets them, and the town does its best alone', !s.raid.now && s.raid.last && s.town.log.some((l) => l.text === C.words.alone));
  t = table(); s = t.seats[0]; s.away = true; for (let k = 0; k < 3; k++) { s.raid.next = 1; RA.dawn(t); }
  check('a town whose player is away is left alone', !s.raid.now);
  t = table({ seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }, { peopleId: 'human', name: 'Bot', place: 'vale', computer: true }] });
  for (let k = 0; k < 14; k++) { if (RA.view(t, 0) && RA.view(t, 0).state === 'here') act(t, { do: 'leave' }); if (t.seats[1].done === false) T.act(t, 1, { kind: 'pass' }); night(t); }
  check('a computer\'s town meets its own', !!t.seats[1].raid.last && t.seats[1].raid.last.won !== undefined, `won ${t.seats[1].raid.last && t.seats[1].raid.last.won}`);
  const u = table(); u.seats[0].raid.next = 99; u.seats[0].raid.now = null;
  RA.early(u, 0, { name: 'Raiders' }); const soon = RA.view(u, 0); u.round = 6; RA.early(u, 0, { name: 'Raiders' });
  check('the raid event card is the warning, and no warning comes in the first four days', soon === null && RA.view(u, 0).state === 'warned');
}
/* ---- a table without them */
{
  const run = (o) => { const t = T.newTable({ seed: 5, heroes: true, quests: true, seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }], ...o }); for (let k = 0; k < 4; k++) night(t); return t; };
  const a = run({}), b = run({ raids: true });
  check('a table without them refuses the move, and has nothing of theirs', !act(a, { do: 'pay' }) && RA.view(a, 0) === null && !a.seats[0].raid);
  check('before the first warning a table with them has played the same', JSON.stringify(a.seats[0].town.stock) === JSON.stringify(b.seats[0].town.stock) && a.seats[0].town.coin === b.seats[0].town.coin);
}
console.log(failed ? `\n${failed} failed` : '\nall well');
process.exit(failed ? 1 : 0);
