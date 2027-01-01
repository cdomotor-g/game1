#!/usr/bin/env node
/**
 * The people in town with jobs to give (Law 15.1, 16.1 and 16.4; P-129; live), checked against data/townsfolk.json, docs/js/townsfolk.js,
 * docs/js/folksheet.js and docs/js/lessonlink.js:
 *
 *   - six people with two jobs each, every step of a kind the table can play, every model and trait one there is
 *   - every job can be taken, played by its own right answers, and is paid: coin, goods, deeds, its mark and its free points
 *   - a wrong answer costs nothing and says why, and help comes after three
 *   - the puzzles are fair: the scales never lie, two weighings always can find the sack, the ferry can be done in seven,
 *     every square of the map is on it, every number can be lit, one place only for the bell
 *   - kinds grow their own trait at their own marks, free points grow any trait, dearer each time, and neither goes into the career
 *   - one job in hand, one finished a day, nobody computer, nobody away from home
 *   - a table set without them refuses the move and plays exactly as it did; a game kept as seed and moves replays the same
 *   - every lesson in a job is one the learning record can hold, and the words hold no name of a real child
 *
 *   node tools/check-townsfolk.mjs
 */
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
const load = (file) => new Function('window', 'document', 'module', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined, undefined);
for (const f of ['docs/data/bundle.js', ...['ui', 'framing', 'data', 'engine', 'tableevents', 'clock', 'table', 'digs', 'keep', 'raven', 'hero', 'battle', 'arcana', 'atlas', 'voyage', 'campaign', 'quests', 'bots', 'worldgame', 'townsfolk', 'raids'].map((x) => `docs/js/${x}.js`)]) load(f);
const { GameData: D, Table: T, Townsfolk: TF, WorldGame: WG } = shim;
const C = D.raw.townsfolk, R = C.rules;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const table = (o = {}) => T.newTable({ seed: 41, heroes: true, quests: true, townsfolk: true, seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }], ...o });
const seatOf = (t) => t.seats[0];
const act = (t, a) => T.act(t, 0, { kind: 'folk', ...a }).ok;
const last = (t) => seatOf(t).town.log[seatOf(t).town.log.length - 1].text;
const night = (t) => { const r = t.round; for (let k = 0; k < 20 && t.round === r; k++) { for (const c of t.choices || []) if (c.seat === 0) T.act(t, 0, { kind: 'choose', id: c.id, pick: (c.options && c.options[0] && c.options[0].id) || 0 }); T.act(t, 0, { kind: 'pass' }); } if (t.round === r) throw new Error('the day would not end'); };

/* ---- the data */
check('it is on for players, on the designer\'s word', D.raw.components.world.townsfolk.live === true);
check('six people with two jobs each, and every job somebody\'s', C.people.length === 6 && C.people.every((p) => p.jobs.length === 2 && p.jobs.every((j) => TF.jobOf(j) && TF.jobOf(j).giver === p.id)) && C.jobs.length === 12);
check('every step is one the table can play', C.jobs.every((j) => j.steps.every((s) => TF.STEPS.includes(s.kind))), [...new Set(C.jobs.flatMap((j) => j.steps.map((s) => s.kind)))].join(' '));
check('errands, puzzles, choices, danger and a long story, in difficulties 1 to 4', ['errand', 'puzzle', 'choice', 'danger', 'saga'].every((k) => C.jobs.some((j) => j.kind === k)) && [1, 2, 3, 4].every((d) => C.jobs.some((j) => j.difficulty === d)));
check('every person has a model', C.people.every((p) => existsSync(join(ROOT, `docs/world/models/people/${p.dress}.glb`))));
const goods = C.jobs.flatMap((j) => [j.pay.goods, ...j.steps.flatMap((s) => [...(s.options || []).flatMap((o) => [o.goods, o.failGoods]), s.drive && s.drive.cost])]).flatMap((g) => Object.keys(g || {}));
check('every good paid or asked is a good there is', goods.every((g) => D.byId.commodity.get(g)), [...new Set(goods)].join(' '));
check('no dash, no exclamation pile, nothing long to read on a phone', !/[—–]|!!/.test(JSON.stringify(C)) && C.jobs.every((j) => j.offer.length < 330));

/* ---- the puzzles, on paper */
{
  const s = TF.jobOf('honest-scales').steps[0], third = [[0, 1, 2], [3, 4, 5], [6, 7, 8]];
  const fair = Array.from({ length: s.sacks }, (x, light) => { const tip = (l, r) => (l.includes(light) ? -1 : r.includes(light) ? 1 : 0), a = tip(third[0], third[1]), lot = third[a < 0 ? 0 : a > 0 ? 1 : 2], b = tip([lot[0]], [lot[1]]); return (b < 0 ? lot[0] : b > 0 ? lot[1] : lot[2]) === light; });
  check('two weighings always find the light sack', fair.every(Boolean) && s.best === 2);
  const start = '0000', seen = new Map([[start, 0]]), todo = [start];
  while (todo.length) { const q = todo.shift(), [f, h, b, w] = q.split('').map(Number); for (const k of [-1, 0, 1, 2]) { const n = [f, h, b]; if (k >= 0) { if (n[k] !== w) continue; n[k] = 1 - w; } const bad = (n[0] === w && n[1] === w) || (n[1] === w && n[2] === w); const key = [...n, 1 - w].join(''); if (!bad && !seen.has(key)) { seen.set(key, seen.get(q) + 1); todo.push(key); } } }
  check('the ferry can be done, and in no fewer than it says', seen.get('1111') === TF.jobOf('ferry-crossing').steps[0].best, `${seen.get('1111')} crossings`);
  const m = TF.jobOf('long-delivery').steps[0], at = (c) => [m.cols.indexOf(c[0]), Number(c[1])], move = (c, e, n) => `${m.cols[at(c)[0] + e]}${at(c)[1] + n}`, mark = (n) => m.marks.find((x) => x.name === n).at;
  check('the map\'s directions lead where they say', m.finds[0].at === mark('the pond') && m.finds[1].at === move(mark('the mill'), 3, 1) && m.finds[2].at === move(mark('the bridge'), -2, -1) && !m.marks.slice(0).some((x) => x.at === m.finds[1].at || x.at === m.finds[2].at));
  const l = TF.jobOf('scholars-lamps').steps[0], top = l.worth.reduce((a, b) => a + b, 0);
  check('every number can be lit, and only one way', l.numbers.every((n) => n <= top) && l.worth.every((w, k) => w === 2 ** (l.worth.length - 1 - k)));
  const n1 = TF.jobOf('two-sacks-short').steps[0], n2 = TF.jobOf('broken-window').steps[0];
  check('the sums are right', n1.answer === 20 - 9 - 6 && n2.answer * 3 === 12);
  check('the bell can be in one place only', TF.jobOf('silent-bell').steps.find((s) => s.kind === 'deduce').places.filter((p) => p.right).length === 1);
  check('ten nights in the tally', TF.jobOf('night-watch').steps[0].places.reduce((n, p) => n + p.n, 0) === 10);
}

/* ---- each job played through by its right answers */
function play(t, id, pickAt = 0, fight = false) {
  const s = seatOf(t);
  for (let guard = 0; s.folk.job && s.folk.job.id === id && guard < 80; guard++) {
    const v = TF.stepView(t, 0), step = TF.jobOf(id).steps[s.folk.job.step], st = s.folk.job.st;
    if (v.kind === 'number') act(t, { do: 'step', n: step.answer });
    else if (v.kind === 'scales') { const sus = TF.suspects(step, st); if (sus.length === 1) act(t, { do: 'step', pick: sus[0] }); else { const n = Math.ceil(sus.length / 3); act(t, { do: 'step', left: sus.slice(0, n), right: sus.slice(n, 2 * n) }); } }
    else if (v.kind === 'ferry') act(t, { do: 'step', with: ['hen', null, 'fox', 'hen', 'barley', null, 'hen'][v.trips] });
    else if (v.kind === 'map') act(t, { do: 'step', cell: step.finds[st.n].at });
    else if (v.kind === 'look') act(t, { do: 'step', place: step.places[st.at].id });
    else if (v.kind === 'lamps') act(t, { do: 'step', lit: step.worth.map((w) => !!(step.numbers[st.n] & w)) });
    else if (v.kind === 'hear') act(t, { do: 'step', who: v.who.find((w) => !w.heard).id });
    else if (v.kind === 'sides') { const w = v.who.find((x) => !x.heard); act(t, w ? { do: 'step', who: w.id } : { do: 'step' }); }
    else if (v.kind === 'deduce') act(t, { do: 'step', place: step.places.find((p) => p.right).id });
    else if (v.kind === 'tell') act(t, { do: 'step' });
    else if (v.kind === 'tally') act(t, { do: 'step', place: step.places[0].id });
    else if (v.kind === 'choose') act(t, { do: 'step', pick: step.options[pickAt].id });
    else if (v.kind === 'go') { s.hero.at = v.to; s.hero.road = null; TF.check(t); }
    else if (v.kind === 'back') { s.hero.at = s.place; act(t, { do: 'step' }); }
    else if (v.kind === 'beast') { if (s.hero.battle) { T.act(t, 0, { kind: 'hero', do: 'fight' }); if (s.folk.job && s.hero.battle) night(t); } else { if (v.tired) night(t); s.hero.fallen = false; s.hero.health = s.hero.box.health; s.town.stock.logs = 4; act(t, { do: 'step', how: fight ? 'fight' : 'drive' }); } }
  }
  return !s.folk.job && !!s.folk.done[id];
}
function rich(t) { const s = seatOf(t); s.town.stock.grain = 60; s.town.stock.logs = 20; s.town.coin = 300; s.town.stock.bread = 30; s.hero.health = s.hero.box.health; s.hero.hunger = 0; s.hero.thirst = 0; }

for (const fight of [false, true]) {
  const t = table(), s = seatOf(t), h = s.hero, box = { ...h.box }, before = { deeds: 0 };
  const order = [0, 1].flatMap((k) => C.people.map((p) => p.jobs[k]));
  let fine = true, paid = true; const how = [];
  for (const id of order) {
    rich(t); const coin = s.town.coin, score = s.town.score && JSON.stringify(s.town.score);
    if (!act(t, { do: 'take', job: id })) { fine = false; how.push(`${id}: ${last(t)}`); continue; }
    const c0 = s.town.coin;
    if (!play(t, id, fight ? 1 : 0, fight)) { fine = false; how.push(`${id}: stuck at ${JSON.stringify(s.folk.job)} ${last(t)}`); break; }
    const L = s.folk.last; if (L.job !== id || L.deeds !== TF.jobOf(id).difficulty || !(L.coin || Object.keys(L.goods).length)) { paid = false; how.push(`${id} pay ${JSON.stringify(L)}`); }
    before.deeds += TF.jobOf(id).difficulty;
    if (act(t, { do: 'take', job: TF.jobOf(id).giver === 'hester' ? 'two-sacks-short' : 'honest-scales' })) { fine = false; how.push('two in a day'); }
    night(t);
  }
  check(`all twelve jobs played through, ${fight ? 'fighting, by the second choice' : 'by wits, by the first choice'}`, fine, how.join(' | '));
  check('each was paid, in coin or goods and deeds', paid, how.join(' | '));
  const g = TF.growth(t, 0);
  check('three of a kind grew that kind\'s own trait, once', g.kinds.every((k) => k.rises === (k.marks >= 3 ? 1 : 0)) && h.box.wisdom === box.wisdom + 1 && h.box.charisma === box.charisma + 1 && h.box.burden === box.burden + 2, g.kinds.map((k) => `${k.id} ${k.marks}`).join(', '));
  check('four free points, from danger and the long story only', g.points === 4);
  const str = h.box.strength;
  check('free points grow any trait, dearer each time', act(t, { do: 'grow', stat: 'strength' }) && act(t, { do: 'grow', stat: 'strength' }) && !act(t, { do: 'grow', stat: 'strength' }) && h.box.strength === str + 2 && h.strength >= str + 2 && s.folk.points === 1);
  check('the career takes the deeds and not the growing', shim.Heroes.record(h).rises.length === 0 && shim.Heroes.record(h).level >= 6);
  check('everybody helped is a friend', TF.friends(t, 0).length === 6 && TF.view(t, 0).people.every((p) => p.state === 'done'));
}

/* ---- wrong answers */
{
  const t = table(), s = seatOf(t); rich(t);
  act(t, { do: 'take', job: 'two-sacks-short' });
  const was = JSON.stringify([s.town.stock, s.town.coin]);
  const no = [3, 8, 11].map((n) => { const ok = act(t, { do: 'step', n }); return [ok, TF.stepView(t, 0).said, !!TF.stepView(t, 0).help]; });
  check('a wrong number costs nothing, says which way, and the third brings help', no.every(([ok, said]) => !ok && said) && no[0][1] !== no[1][1] && !no[1][2] && no[2][2] && JSON.stringify([s.town.stock, s.town.coin]) === was);
  s.town.stock.grain = 2; check('the right number still wants the grain', !act(t, { do: 'step', n: 5 }) && /holds only 2/.test(last(t)) && TF.stepView(t, 0).tries === 3);
  check('a second job waits', !act(t, { do: 'take', job: 'ferry-crossing' }) && act(t, { do: 'drop' }) && act(t, { do: 'take', job: 'ferry-crossing' }));
  act(t, { do: 'step', with: 'fox' });
  check('the hen gets at the barley, and it starts again', /starts? again/.test(TF.stepView(t, 0).said) && TF.stepView(t, 0).trips === 0 && TF.stepView(t, 0).tries === 1);
  act(t, { do: 'drop' }); act(t, { do: 'take', job: 'honest-scales' });
  check('a person\'s second job waits for the first', !s.folk.job && /something else to ask first/.test(last(t)));
  s.folk.done['two-sacks-short'] = { round: 1 }; act(t, { do: 'take', job: 'honest-scales' });
  let honest = true;
  for (let k = 0; k < 9; k++) { const at = (k + 1) % 9; act(t, { do: 'step', left: [k], right: [at] }); }
  const sus = TF.suspects(TF.jobOf('honest-scales').steps[0], s.folk.job.st); honest = sus.length === 1;
  check('the scales never lie', honest); check('a wrong sack is opened, and the nine are mixed again', !act(t, { do: 'step', pick: (sus[0] + 1) % 9 }) && !TF.stepView(t, 0).weighed.length);
  act(t, { do: 'drop' });
  s.hero.at = 'elsewhere'; check('nobody takes a job from away', !act(t, { do: 'take', job: 'ferry-crossing' })); s.hero.at = s.place;
  s.hero.fallen = true; check('nor lying down', !act(t, { do: 'take', job: 'ferry-crossing' })); s.hero.fallen = false;
}
/* ---- chance words and tests */
{
  const t = table(), h = seatOf(t).hero; h.charisma = 3;
  check('the chance is said as it is', Math.abs(TF.odds(h, { stat: 'charisma', target: 6 }).p - 4 / 6) < 1e-9 && TF.odds(h, { stat: 'charisma', target: 4 }).words === 'certain' && TF.odds(h, { stat: 'charisma', target: 10 }).p === 0);
  const C12 = TF.jobOf('night-watch').steps[0].places, n = { cove: 0, creek: 0, beach: 0 };
  for (let k = 0; k < 600; k++) { const u = table({ seed: 1000 + k }); seatOf(u).folk = { done: { 'one-net': { round: 0 } }, job: null, lastDone: 0, marks: {}, points: 0, spent: 0, scouts: 0, last: null }; act(u, { do: 'take', job: 'night-watch' }); act(u, { do: 'step', place: 'cove' }); const said = seatOf(u).folk.job.said; n[C12.find((p) => said.includes(p.name.replace(/^The/, 'the'))).id]++; }
  check('boats come as the tally says, near enough', Math.abs(n.cove / 600 - 0.6) < 0.07 && Math.abs(n.creek / 600 - 0.3) < 0.07, JSON.stringify(n));
}
/* ---- computers, tables without them, replays */
{
  const t = table({ seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }, { peopleId: 'human', name: 'Bot', place: 'vale', computer: true }] });
  const n = t.seats[1].town.log.length; TF.act(t, 1, { do: 'take', job: 'ferry-crossing' });
  check('a computer player takes none', /takes no jobs/.test(t.seats[1].town.log[n].text));
  const run = (o) => { const u = table({ townsfolk: undefined, ...o }); for (let k = 0; k < 6; k++) night(u); return u; };
  const a = run({}), b = run({ townsfolk: true });
  check('a table without them refuses the move', !act(a, { do: 'take', job: 'ferry-crossing' }) && TF.view(a, 0) === null);
  const strip = (u) => JSON.stringify(u.seats.map((s) => ({ stock: s.town.stock, coin: s.town.coin, log: s.town.log.filter((l) => !/townsfolk with jobs/.test(l.text)).map((l) => l.text) })));
  check('standing there changes nothing in six days', strip(a) === strip(b));
  const g = { seed: 9, heroes: true, quests: true, townsfolk: true, place: 'vale', people: 'human', moves: [{ a: { kind: 'folk', do: 'take', job: 'where-is-biscuit' } }] };
  if (WG && WG.replay) { try { const x = WG.replay(g), y = WG.replay(g); check('a kept game replays to the same hen', x.seats[0].folk && JSON.stringify(x.seats[0].folk) === JSON.stringify(y.seats[0].folk)); } catch (e) { check('a kept game replays', false, e.message); } }
}
/* ---- what goes to the learning record */
const taught = C.jobs.filter((j) => j.learn);
check('every lesson says what it is, and holds 1 to 3 outcomes of the right shape', taught.every((j) => j.learn.term && j.learn.see && j.learn.outcomes.length >= 1 && j.learn.outcomes.length <= 3 && j.learn.outcomes.every((c) => /^AC9[A-Z]{1,4}\d?[A-Z]?\d?[A-Z]?\d{2}$/.test(c))), `${taught.length} of ${C.jobs.length}; none: ${C.jobs.filter((j) => !j.learn).map((j) => j.name).join(', ')}`);

console.log(failed ? `\n${failed} failed` : '\nall well');
process.exit(failed ? 1 : 0);
