#!/usr/bin/env node
/**
 * The 3D world's goals (data/goals.json, docs/js/goals.js; GOOD-TO-GREAT 1.2),
 * checked without a browser, the way tools/check-tutorial.mjs checks the tutorial:
 *
 *  - every Law clause a goal cites is in the register, not repealed, and has its
 *    anchor in law.html;
 *  - every {{token}} resolves against the bundle and every {{live.x}} is a
 *    figure goals.js knows; no rule number is typed where a token belongs;
 *  - every goal of the chain names a `done` that goals.js knows, every state
 *    goal a `when` it knows, every `when` is used, and the last state goal
 *    always holds, so there is always a goal on screen;
 *  - goals are advice, never rules: goals.js makes no move and scores nothing;
 *  - over whole games of computer players every condition runs without failing,
 *    a goal is picked at every moment, and the chain's goals do tick off.
 *
 *   node tools/check-goals.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/bots.js', 'docs/js/worldgame.js', 'docs/js/tutorial.js', 'docs/js/goals.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { Engine: E, GameData: D, Table: T, Bots: B, WorldGame: G, Tutorial: TU, Goals: GO } = shim;
const GOALS = D.raw.goals;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const all = [...GOALS.chain.map((g) => [`chain ${g.id}`, g]), ...GOALS.then.map((g) => [`state ${g.id}`, g])];

{ // the Law
  const reg = JSON.parse(readFileSync(join(ROOT, 'docs/book/law-register.json'), 'utf8'));
  const live = new Set();
  for (const p of Object.values(reg.parts)) for (const n of p.nodes) if (!n.rep) live.add(n.num);
  const bad = all.flatMap(([w, g]) => (g.law || []).filter((c) => !live.has(c)).map((c) => `${w}: Law ${c}`));
  check('every Law clause a goal cites is in the register and not repealed', bad.length === 0, bad.join('; '));
  check('every goal cites the Law', all.every(([, g]) => (g.law || []).length > 0), all.filter(([, g]) => !(g.law || []).length).map(([w]) => w).join(', '));
  const law = readFileSync(join(ROOT, 'docs/book/law.html'), 'utf8');
  const unlinked = [...new Set(all.flatMap(([, g]) => g.law || []))].filter((c) => !law.includes(`id="s${c}"`));
  check('every clause cited has its anchor in law.html, so the link lands', unlinked.length === 0, unlinked.join(', '));
}
{ // no number typed
  const bad = [], typed = [];
  for (const [w, g] of all) for (const s of [g.name, g.text]) {
    for (const [, , path] of TU.tokensOf(s)) {
      if (/^live\./.test(path)) { if (!GO.LIVE[path.slice(5)]) bad.push(`${w}: {{${path}}}`); }
      else if (TU.getPath(D.raw, path) === undefined) bad.push(`${w}: {{${path}}}`);
    }
    const plain = s.replace(/\{\{[^}]+\}\}/g, '');
    const m = plain.match(/\b(24 rounds|round 24|\d+ unrest|\d+ hours?\b|\d+ food|\d+ points?|\d+ workers?)/i);
    if (m) typed.push(`${w}: "${m[0]}"`);
  }
  check('every {{token}} resolves, against the bundle or the table', bad.length === 0, bad.join('; '));
  check('no rule number is typed where a token belongs', typed.length === 0, typed.join('; '));
}
{ // conditions both ways
  const badDone = GOALS.chain.filter((g) => !GO.doneKey(g.done)).map((g) => g.id);
  check('every goal of the chain names a done that goals.js knows', badDone.length === 0, badDone.join(', '));
  const badWhen = GOALS.then.filter((g) => typeof GO.WHEN[g.when] !== 'function').map((g) => `${g.id}: ${g.when}`);
  check('every state goal names a condition goals.js knows', badWhen.length === 0, badWhen.join('; '));
  const unused = Object.keys(GO.WHEN).filter((w) => !GOALS.then.some((g) => g.when === w));
  check('every condition goals.js knows is used by a goal', unused.length === 0, unused.join(', '));
  check('the last state goal always holds, so a goal is always on screen', GOALS.then[GOALS.then.length - 1].when === 'always');
  const ids = all.map(([, g]) => g.id);
  check('every goal has its own id', new Set(ids).size === ids.length);
  const built = new Set(D.raw.buildings.buildings.map((b) => b.id));
  const badB = GOALS.chain.filter((g) => (g.done.owns && !built.has(g.done.owns)) || (g.done.founded && !built.has(g.done.founded))).map((g) => g.id);
  check('every building a goal names is a building', badB.length === 0, badB.join(', '));
  const badR = GOALS.chain.filter((g) => g.done.moved === 'job' && g.done.id && !D.recipes.some((r) => r.id.startsWith(g.done.id))).map((g) => g.id);
  check('every job a goal names is a recipe', badR.length === 0, badR.join(', '));
}
{ // advice, never a rule
  const src = readFileSync(join(ROOT, 'docs/js/goals.js'), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '').replace(/\/\/.*$/gm, '');
  check('goals.js makes no move and scores nothing', !/\b(act|pass|callTime|wait|addPoints)\s*\(/.test(src.replace(/\.(some|filter|find|map)\(/g, '')));
}
{ // whole games: every condition runs, a goal at every moment, and the chain ticks
  const ticked = new Set();
  let picks = 0, errors = [];
  for (const seed of [1, 4, 9]) {
    const bots = G.botsFor('vale', 1, true);
    const seats = [{ peopleId: 'human', name: 'You', place: 'vale' }].concat(bots.map((b) => ({ peopleId: b.people, name: b.name, place: b.place })));
    const t = T.newTable({ seed, seats });
    const moves = [];
    for (let day = 0; day < D.rules.victory.gameLengthRounds + 2 && t.phase === 'actions'; day++) {
      for (let i = 0; i < t.seats.length; i++) {
        B.playDay(T, t, i, (a) => moves.push(i ? { s: i, a } : { a }));
        try {
          const c = { D, E, t, me: 0, tw: t.seats[0].town, moves };
          for (const k of Object.keys(GO.WHEN)) GO.WHEN[k](c);
          for (const k of Object.keys(GO.LIVE)) GO.LIVE[k](c);
          const p = GO.pick(c);
          if (p && p.goal) picks++;
          GO.fill(p.goal.text, c);
          for (const id of GO.doneIds(c)) ticked.add(id);
        } catch (e) { errors.push(`seed ${seed} round ${t.round}: ${e.message}`); }
      }
    }
  }
  check('every condition and figure runs over three whole games without failing', errors.length === 0, errors.slice(0, 3).join('; '));
  check('a goal is picked at every moment', picks > 0 && errors.length === 0, `${picks} picks`);
  check('the chain ticks off in play: a computer player\'s town meets most of it', ticked.size >= Math.ceil(GOALS.chain.length / 2), [...ticked].join(', '));
}
{ // the page mounts the card
  const page = readFileSync(join(ROOT, 'docs/world/index.html'), 'utf8');
  check('the page loads goals.js and mounts the goal card', page.includes('src="../js/goals.js"') && page.includes('Goals.mount('));
}

console.log(failed ? `\n${failed} goal check(s) failed` : '\nall goal checks pass');
process.exit(failed ? 1 : 0);
