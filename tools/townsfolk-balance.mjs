#!/usr/bin/env node
/**
 * How fast the townsfolk's jobs grow a hero, and how often a town beats raiders (P-129, P-130), by playing them.
 * The figures in data/townsfolk.json `growth` and data/raids.json were settled with it.
 *
 *   node tools/townsfolk-balance.mjs [games]
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
const load = (file) => new Function('window', 'document', 'module', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined, undefined);
for (const f of ['docs/data/bundle.js', ...['ui', 'framing', 'data', 'engine', 'tableevents', 'clock', 'table', 'digs', 'hero', 'battle', 'arcana', 'atlas', 'voyage', 'campaign', 'quests', 'bots', 'worldgame', 'townsfolk', 'raids'].map((x) => `docs/js/${x}.js`)]) load(f);
const { GameData: D, Engine: E, Raids: RA, Townsfolk: TF } = shim;
const games = Number(process.argv[2]) || 4000, pc = (x) => `${Math.round(x * 100)}%`;
const G = D.raw.townsfolk.growth, jobs = D.raw.townsfolk.jobs;

/* ---- what all twelve jobs give, in the order of the people */
let marks = {}, points = 0, deeds = 0, spent = 0;
const rec = { level: 1, deeds: 0 }; let owed = 0;
console.log('jobs done   rises by kind   free points   free rises   level   rises owed by level');
jobs.forEach((j, n) => {
  if (G.kinds[j.kind]) marks[j.kind] = (marks[j.kind] || 0) + 1;
  points += j.points || 0; deeds += j.difficulty;
  const r = E.addDeeds({ level: rec.level, deeds: rec.deeds }, j.difficulty); rec.level = r.record.level; rec.deeds = r.record.deeds; owed += r.milestones.length;
  while (points >= TF.costOf(spent)) { points -= TF.costOf(spent); spent++; }
  if ([2, 5, 8, 11].includes(n)) console.log(`${String(n + 1).padStart(9)}   ${String(Object.values(marks).reduce((a, m) => a + TF.risesAt(m), 0)).padStart(13)}   ${String(points).padStart(11)}   ${String(spent).padStart(10)}   ${String(rec.level).padStart(5)}   ${owed}`);
});
console.log(`all twelve: ${deeds} deeds; marks ${JSON.stringify(marks)}`);

/* ---- what a few rises are worth in a fight to the end */
let seed = 7; const rng = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
const fight = (hero, m) => { let h = hero.health, f = m.health; for (let k = 0; k < 60 && h > 0 && f > 0; k++) { const r = E.battle({ rng }, { strength: hero.strength, items: hero.items }, { strength: m.strength, armour: m.armour || 0 }); if (r.wounded === 'you') h -= r.damage; else if (r.wounded === 'them') f -= r.damage; } return h > 0 && f <= 0; };
console.log('\nhero (with a dagger)                 ' + ['cinder-wolf', 'rime-harpy', 'ash-drake'].map((x) => x.padStart(12)).join(''));
for (const [name, h] of [['as dealt: strength 3, health 9', [3, 9]], ['all 12 jobs, points on health: 3, 12', [3, 12]], ['all 12 jobs, points on strength: 5, 10', [5, 10]], ['if every guess had stood: 8, 12', [8, 12]]]) {
  const row = ['cinder-wolf', 'rime-harpy', 'ash-drake'].map((id) => { const m = D.raw.monsters.monsters.find((x) => x.id === id); let w = 0; for (let k = 0; k < games; k++) if (fight({ strength: h[0], health: h[1], items: ['dagger'] }, m)) w++; return pc(w / games).padStart(12); });
  console.log(name.padEnd(38) + row.join(''));
}

/* ---- raids: played on a real table, one seat */
function raid(s, o) {
  const t = { seed: s, round: 10, raids: true, townsfolk: true, heroes: true, seats: [{ place: 'vale', town: { stock: { logs: 3, grain: 20 }, coin: 60, buildings: [{ uid: 1, id: 'town-hall' }, { uid: 2, id: 'hut' }, ...(o.buildings || []).map((id, k) => ({ uid: 9 + k, id }))], sites: [], log: [], effortSpent: 0, soldiers: [] }, hero: { name: 'H', health: 9, box: { health: 9 }, strength: o.strength || 3, kit: [{ id: 'dagger' }], at: 'vale', level: 1, deeds: 0, owed: [] }, folk: { done: Object.fromEntries((o.friends || []).map((id) => [id, { round: 1 }])), marks: {}, scouts: o.scouts ? 1 : 0, points: 0, spent: 0 }, raid: { n: o.n || 0, next: 99, now: null, last: null } }] };
  const seat = t.seats[0];
  RA.warn(t, 0);
  for (const x of o.ready || []) seat.raid.now.done[x] = x === 'call' ? (TF.friends(t, 0).slice(0, 3)) : true;
  t.round += 1;
  while (seat.raid.now) { const v = RA.view(t, 0), right = D.raw.raids.tries.find((x) => x.sees === v.sees).answer, a = rng() < o.skill ? right : v.answers[Math.floor(rng() * 3)].id; RA.act(t, 0, { do: 'wave', answer: a }); }
  return seat.raid.last.won;
}
const friends = ['two-sacks-short', 'prentices-secret', 'ferry-crossing'];
console.log('\nraids won, by how ready the town is        guessing   some right   all right');
for (const [name, o] of [['first raid, nothing done', {}], ['first raid, gate and watch', { ready: ['gate', 'watch'] }], ['first raid, gate, watch, two friends', { ready: ['gate', 'watch', 'call'], friends: friends.slice(0, 2) }], ['first raid, two friends and scouts', { ready: ['gate', 'watch', 'call'], friends, scouts: true }], ['second raid, gate and watch', { n: 1, ready: ['gate', 'watch'] }], ['fourth raid, nothing done', { n: 3 }], ['fourth raid, all of it, palisade', { n: 3, ready: ['gate', 'watch', 'call'], friends, buildings: ['palisade'], strength: 5 }]]) {
  const row = [0, 0.6, 1].map((skill) => { let w = 0; for (let k = 0; k < games; k++) if (raid(k * 7 + 1, { ...o, skill })) w++; return pc(w / games).padStart(11); });
  console.log(name.padEnd(40) + row.join(''));
}
