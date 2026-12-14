#!/usr/bin/env node
/**
 * A household table, checked against what docs/js/clock.js, docs/js/engine.js
 * and docs/js/table.js say it does (Addendum I, P-111 and P-112, and R-90):
 * the morning assembly, idle hands by unrest, a feast, a larder set for
 * variety, forage by hand, and a trader who leaves two workers at home. A
 * table set without `household` plays as it always did. Nothing here is a game.
 *
 *   node tools/check-household.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { Engine: E, GameData: D, Table: T } = shim;
const R = D.rules, AS = D.raw.clock.assembly;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const fresh = (household = true, seed = 11) => T.newTable({ seed, ...(household ? { household: true } : {}), seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }, { peopleId: 'human', name: 'Bo', place: 'harbour' }] });
const act = (t, i, a) => T.act(t, i, a).ok;
const said = (town, re, round) => town.log.some((l) => (round === undefined || l.round === round) && re.test(l.text));

{ // the data is whole
  for (const id of [...AS.food, ...AS.chores]) check(`assembly job ${id} is a recipe`, !!D.byId.recipe.get(id));
  const riot = R.population.starvation.unrestToRiot;
  check('idle hands down tools at the riot line', AS.shares.every((b) => b.upTo < riot));
}
{ // a table without it is the table it always was
  const t = fresh(false);
  check('a table set without household has no assembly', !act(t, 0, { kind: 'assembly', jobs: ['forage'] }));
  check('and its towns are not household towns', !t.household && !t.seats[0].town.household);
}
{ // the morning assembly
  const t = fresh(), s = t.seats[0], town = s.town;
  check('an assembly naming no such job is refused', !act(t, 0, { kind: 'assembly', jobs: ['dig-to-the-moon'] }));
  check('an empty assembly is refused', !act(t, 0, { kind: 'assembly', jobs: [] }));
  check('there is no yesterday to repeat on the first day', !act(t, 0, { kind: 'assembly', same: true }));
  const before = E.remainingEffort(town);
  check('an assembly runs the day\'s jobs in one move', act(t, 0, { kind: 'assembly', jobs: [{ id: 'forage', n: 1 }] }) && E.remainingEffort(town) < before && said(town, /morning assembly: Forage x1/));
  check('and is kept for tomorrow', s.assembly && s.assembly[0].id === 'forage' && s.assembly[0].n === 1);
  act(t, 0, { kind: 'pass' }); act(t, 1, { kind: 'pass' });
  check('the next morning "the same" runs it again', t.round === 2 && act(t, 0, { kind: 'assembly', same: true }) && said(town, /morning assembly: Forage/, 2));
}
{ // idle hands by unrest
  const t = fresh(), s = t.seats[0], town = s.town;
  town.unrest = 0;
  const idle = E.remainingEffort(town);
  act(t, 0, { kind: 'pass' }); act(t, 1, { kind: 'pass' });
  check('a calm town\'s idle hours find their own work', said(town, new RegExp(`^${idle}h nobody set to work\\. They found their own`), 1), town.log.filter((l) => l.round === 1).map((l) => l.text).join(' | '));
  const u = fresh(), tw = u.seats[0].town;
  tw.unrest = R.population.starvation.unrestToRiot;
  act(u, 0, { kind: 'pass' }); act(u, 1, { kind: 'pass' });
  check('a rioting town\'s idle hours wander off', said(tw, /nobody bothers\); \d+h wandered off/, 1));
  check('idle shares: all at 0, half at 2, none at the riot line', T && shimShare(0) === 1 && shimShare(2) === 0.5 && shimShare(R.population.starvation.unrestToRiot) === 0);
}
function shimShare(u) { return shim.Clock.idleShare(u); }
{ // hungry idle hands feed the town first
  const t = fresh(), town = t.seats[0].town;
  for (const k of Object.keys(town.stock)) { const c = D.byId.commodity.get(k); if (c && (c.category === 'food' || c.category === 'drink')) delete town.stock[k]; }
  town.unrest = 0;
  act(t, 0, { kind: 'pass' }); act(t, 1, { kind: 'pass' });
  const line = town.log.find((l) => l.round === 1 && /nobody set to work/.test(l.text));
  check('an empty larder sends idle hands for food', line && AS.food.some((id) => line.text.includes(D.name('recipe', id))), line && line.text);
}
{ // a feast
  const t = fresh(), town = t.seats[0].town;
  town.stock = { grain: 40 }; town.unrest = 4;
  const need = E.feastTonight(town).need;
  check('a feast is twice the food', need === E.foodNeed(town) * R.population.starvation.feastFoodPerWorker / R.population.foodPerWorkerPerRound);
  check('a feast is called in the day', act(t, 0, { kind: 'feast' }) && town.feast === town.round);
  act(t, 0, { kind: 'pass' }); act(t, 1, { kind: 'pass' });
  const ate = town.log.find((l) => l.round === 1 && /^A feast:/.test(l.text));
  check('and eaten at night, clearing more unrest', ate && ate.text.endsWith(`Unrest eases to ${4 - R.population.starvation.clearedByFeast}.`), ate && ate.text);
  const u = fresh(), tw = u.seats[0].town;
  tw.stock = { grain: 1 };
  check('a larder that cannot hold a feast refuses one', !act(u, 0, { kind: 'feast' }));
}
{ // a varied table
  const t = fresh(), town = t.seats[0].town;
  town.stock = { grain: 20, berries: 3, mushrooms: 3, vegetables: 3 };
  act(t, 0, { kind: 'pass' }); act(t, 1, { kind: 'pass' });
  check('a household larder is set for variety, and the bonus comes', said(town, /A varied table/, 1), town.log.filter((l) => l.round === 1 && /Fed/.test(l.text)).map((l) => l.text).join(' | '));
  const u = fresh(false), tw = u.seats[0].town;
  tw.stock = { grain: 20, berries: 3, mushrooms: 3, vegetables: 3 };
  act(u, 0, { kind: 'pass' }); act(u, 1, { kind: 'pass' });
  check('an older table still eats cheapest first', !said(tw, /A varied table/, 1) || tw.workers >= 3);
}
{ // forage by hand, and a resident may
  const t = fresh(), town = t.seats[0].town;
  check('forage by hand is a move', act(t, 0, { kind: 'forage' }) && said(town, /^Forage \(rolled \d\)/));
}
{ // R-90: a trader leaves two workers at home
  const t = fresh(), town = t.seats[0].town;
  town.workers = 2;
  check('a two-worker household town cannot send its trader', !act(t, 0, { kind: 'trip', to: 'harbour', mode: 'porter', load: {} }) && said(town, /keeps 2 workers at home/));
}

console.log(failed ? `\n${failed} check(s) failed.` : '\nAll household checks pass.');
process.exit(failed ? 1 : 0);
