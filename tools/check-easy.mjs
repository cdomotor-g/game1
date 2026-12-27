#!/usr/bin/env node
/**
 * Easy mode (live since 27 December 2026; ?easy=off hides it), checked against data/easy.json,
 * docs/js/easy.js and the game itself:
 *
 *   - every vehicle that can be driven in the 3D game is in it, and nothing else is,
 *     each with its picture and its two jobs
 *   - the town stands grown on the first morning, and every vehicle can set off,
 *     come in, go home and set off again with no coin, fuel, hours or night
 *   - every job can be done, and is not done by a trip that falls short of it
 *   - the town grows as the jobs are done
 *   - a game kept as set-up and moves replays the same, and a game that is not easy
 *     refuses its moves and plays as it does with easy mode's data taken away
 *
 *   node tools/check-easy.mjs
 */
import { readFileSync, existsSync, statSync } from 'node:fs';
import { join } from 'node:path';
import { ROOT, loadTwin, fingerprint } from './lib/twin.mjs';

const { D, T, G, Easy } = loadTwin();
const S = D.raw.easy, W = D.raw.components.world, home = S.town.place, far = Easy.farOf(home);
let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

/* ------------------------------------------------------------ which vehicles */
const g = { location: { search: '' }, GameData: D }; g.window = g;
for (const f of ['journey', 'rove', 'traffic']) new Function('window', 'globalThis', 'document', readFileSync(join(ROOT, `docs/js/${f}.js`), 'utf8'))(g, g, undefined);
const models = D.raw.components.vehicleModel.heroes.models, cards = D.raw.vehicles.vehicles;
/** Can this card be driven by hand: a train, an airship, one of docs/js/rove.js's, or the
    fishing boat whose model carries the nets - in a model of its own. (The Lupa goes to sea in the Concordia's, so she waits for hers.) */
function drives(c) {
  if (!models[c.id]) return false;
  const spec = g.Traffic.specOf(D, g.Traffic.lookOf(D, c.mode), { vehicleCards: { [c.mode]: c.id } });
  return !!g.Rove.kindOf(spec) || g.Traffic.onRails(spec) || spec.shape === 'airship' || models[c.id].with === 'fish';
}
const want = cards.filter(drives).map((c) => c.id).sort(), have = S.vehicles.map((v) => v.id).sort();
check('every vehicle that can be driven is in it, and no other', JSON.stringify(want) === JSON.stringify(have), `${have.length} of ${cards.length} cards${want.join() === have.join() ? '' : `: wanted ${want.join(' ')}`}`);
const noPic = S.vehicles.filter((v) => !existsSync(join(ROOT, 'docs/world', v.picture)));
check('each has its picture', !noPic.length, noPic.map((v) => v.id).join(' ') || `${Math.round(S.vehicles.reduce((n, v) => n + statSync(join(ROOT, 'docs/world', v.picture)).size, 0) / 1024)} KB`);
check('each stands in a group the sheet shows', S.vehicles.every((v) => S.groups.includes(v.group)) && S.groups.every((x) => S.vehicles.some((v) => v.group === x)));
const jobs = Easy.jobs();
check('each has two jobs, every job with a name of its own', S.vehicles.every((v) => v.jobs.length === 2) && new Set(jobs.map((j) => j.id)).size === jobs.length && new Set(jobs.map((j) => j.name)).size === jobs.length, `${jobs.length} jobs`);

/* ------------------------------------------------------------ the town */
const set = Easy.game(), t = G.replay(set), town = () => t.seats[0].town, move = (a) => { const r = T.act(t, 0, a); if (r.ok) set.moves.push({ a }); return r; };
const free = T.freeTown(S.town.rank, true).buildings.map((b) => b.id), stands = town().buildings.map((b) => b.id);
check(`${home} stands grown on the first morning`, free.every((id) => stands.includes(id)) && S.town.also.every((id) => stands.includes(id)), `${stands.length} buildings, ${town().workers} people`);
check('one of every kind of vehicle waits in it', S.vehicles.every((v) => town().vehicles.includes(Easy.cardOf(v.id).mode)));
check('the other town has somewhere for each to come in', S.town.far.every((id) => t.free[far].buildings.some((b) => b.id === id)));
check('the road and the railway are laid the whole way', [t.roads, t.rails].every((x) => x[S.town.route].length === Easy.route().ground.length && x[S.town.route].every((i) => i !== null && i !== undefined)));

/* ------------------------------------------------------------ out and home, free, twice over */
const before = JSON.stringify([town().coin, town().stock, t.round, t.phase]), bad = [];
for (let k = 0; k < 2; k++) for (const v of S.vehicles) for (const way of v.jobs[0].way === 'fish' ? ['fish'] : ['out', 'home']) {
  const r = move({ kind: 'easy', do: 'take', vehicle: v.id, way }), tr = town().trader;
  if (!r.ok || !tr || tr.to !== (way === 'out' ? far : home) || town().vehicleCards[tr.mode] !== v.id) { bad.push(`${v.id} ${way}: ${r.lines}`); continue; }
  if (way === 'fish') { if (T.castWhy(t, 0)) bad.push(`${v.id}: ${T.castWhy(t, 0)}`); if (!move({ kind: 'easy', do: 'done' }).ok) bad.push(`${v.id} ashore`); continue; }
  if (!move({ kind: 'easy', do: 'arrive' }).ok) bad.push(`${v.id} ${way} in`);
  if (way === 'home' ? town().trader : town().trader.at !== far) bad.push(`${v.id} ${way} stands`);
}
check('every vehicle goes out and home, and again', !bad.length, bad.join('; '));
check('and none of it costs anything or turns a night', JSON.stringify([town().coin, town().stock, t.round, t.phase]) === before);
check('a vehicle that is not one of these stays where it is', !T.act(t, 0, { kind: 'easy', do: 'take', vehicle: 'gullwing', way: 'out' }).ok && !T.act(t, 0, { kind: 'easy', do: 'take', vehicle: 'old-tunny', way: 'out' }).ok);

/* ------------------------------------------------------------ the jobs */
const best = { arrived: true, stars: 3, dived: true, marks: ['clean', 'clean', 'clean'] }, worst = { arrived: false, stars: 3, dived: true, marks: ['lost', 'lost', 'lost'] };
check('every job can be done, and is not done by a trip that never came in', jobs.every((j) => Easy.met(j, best) && !Easy.met(j, worst)));
check('a job that wants stars or a dive is not done without them', jobs.filter((j) => j.goal.kind === 'stars').every((j) => !Easy.met(j, { ...best, stars: j.goal.n - 1 })) && jobs.filter((j) => j.goal.kind === 'dived').every((j) => !Easy.met(j, { ...best, dived: false })));
check('only a vehicle that dives is asked to', jobs.filter((j) => j.goal.kind === 'dived').every((j) => Easy.cardOf(j.vehicle).mode === 'submarine'));

/* ------------------------------------------------------------ the town grows */
const steps = S.grows.steps;
check('what the town puts up is new to it, one at a time, before the last job', steps.every((x, i) => D.byId.building.has(x.building) && !stands.includes(x.building) && x.jobs <= jobs.length && (!i || x.jobs > steps[i - 1].jobs)), steps.map((x) => `${x.jobs}: ${x.building}`).join(', '));
check('and it stands once it is up', steps.every((x) => move({ kind: 'easy', do: 'grow', building: x.building }).ok && town().buildings.some((b) => b.id === x.building)) && !T.act(t, 0, { kind: 'easy', do: 'grow', building: 'cathedral-of-nothing' }).ok);

/* ------------------------------------------------------------ kept games, and every other game */
check('a game kept as set-up and moves replays the same', fingerprint(G.replay(JSON.parse(JSON.stringify(set)))) === fingerprint(t), `${set.moves.length} moves`);
const plain = { ...Easy.game(), easy: undefined, dayMinutes: 15 }, p1 = G.replay(plain);
check('a game that is not easy refuses its moves', !T.act(p1, 0, { kind: 'easy', do: 'take', vehicle: 'old-smoke', way: 'out' }).ok && p1.seats[0].town.buildings.length < stands.length);
const kept = D.raw.easy; delete D.raw.easy; const p2 = G.replay(plain); D.raw.easy = kept;
check('and starts as it does without easy mode\'s data', fingerprint(p2) === fingerprint(G.replay(plain)));
check('it is switched off, or the designer has said yes', typeof W.easy.live === 'boolean', W.easy.live ? 'live' : 'switched off (?easy=on)');

console.log(failed ? `\n${failed} FAILED` : '\nEasy mode holds.');
process.exit(failed ? 1 : 0);
