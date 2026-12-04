#!/usr/bin/env node
/**
 * Headless playthrough. Runs the same engine the web sandbox runs, with a
 * simple "feed everyone, then build, then produce" strategy, and reports what
 * the economy actually did.
 *
 * This is a balance instrument, not a test of correctness. If the report says
 * a competent opening still starves in round 4, the numbers in data/ are wrong.
 *
 * Usage:
 *   node tools/simulate.mjs                  # one game, human, 24 rounds
 *   node tools/simulate.mjs --people dwarf --rounds 16 --seed 7
 *   node tools/simulate.mjs --games 20       # aggregate over many seeds
 *   node tools/simulate.mjs --temperament hoarder --difficulty gentle
 *
 * Every run also plays each temperament at each difficulty (data/temperaments.json,
 * Good to great 5.6) over the same seeds and checks that none of them is broken.
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

const arg = (name, fallback) => {
  const i = process.argv.indexOf('--' + name);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : fallback;
};

/* Load the browser modules into a minimal global shim. */
const sandboxGlobal = { localStorage: { getItem: () => null, setItem: () => {} } };
sandboxGlobal.window = sandboxGlobal;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/bots.js']) {
  const src = readFileSync(join(ROOT, file), 'utf8');
  new Function('window', 'document', 'UI', 'Engine', 'GameData',
    `with (this) { ${src} }`
  ).call(sandboxGlobal, sandboxGlobal, undefined, sandboxGlobal.UI, sandboxGlobal.Engine, sandboxGlobal.GameData);
}
const { Engine, GameData: D, Bots } = sandboxGlobal;
const R = D.rules;

/* ----------------------------------------------------------------- policy

   The strategy - feed everyone, then build, then produce - is docs/js/bots.js,
   the same one the 3D world's computer players play (ROADMAP step 6). Here its
   moves go straight into the engine; at a table they go through Table.act. */

const { foodHeld } = Bots;

function playRound(s, mind) {
  Engine.startRound(s);
  let guard = 0;
  while (Engine.remainingEffort(s) > 0 && guard++ < 60) {
    if (!Bots.step(s, (a) => Bots.applyToEngine(s, a), mind)) break;
  }
  Engine.endRound(s);
}

function runGame(peopleId, rounds, seed, mind) {
  const s = Engine.newGame({ peopleId, seed });
  const history = [];
  for (let i = 0; i < rounds; i++) {
    playRound(s, mind);
    history.push({
      round: s.round,
      workers: s.workers,
      effort: s.effort,
      unrest: s.unrest,
      buildings: s.buildings.length,
      coin: s.coin,
      food: foodHeld(s),
      score: Engine.score(s).total,
    });
  }
  return { state: s, history };
}

/* ----------------------------------------------------------------- report */

const rounds = parseInt(arg('rounds', String(R.victory.gameLengthRounds)), 10);
const peopleId = arg('people', 'human');
const games = parseInt(arg('games', '1'), 10);
const MIND = Bots.mind(arg('temperament'), arg('difficulty'));

if (games > 1) {
  const results = [];
  for (let i = 0; i < games; i++) results.push(runGame(peopleId, rounds, 1000 + i, MIND));

  const avg = (fn) => (results.reduce((n, r) => n + fn(r), 0) / results.length).toFixed(1);
  const starved = results.filter((r) => r.history.some((h) => h.unrest > 0)).length;

  console.log(`${games} games · ${peopleId} · ${rounds} rounds · ${MIND.temperament}, ${MIND.difficulty}\n`);
  console.log(`  final score       ${avg((r) => Engine.score(r.state).total)}`);
  console.log(`  workers           ${avg((r) => r.state.workers)}`);
  console.log(`  buildings         ${avg((r) => r.state.buildings.length)}`);
  console.log(`  coin              ${avg((r) => r.state.coin)}`);
  console.log(`  ending unrest     ${avg((r) => r.state.unrest)}`);
  console.log(`  games with unrest ${starved}/${games}`);
} else {
  const seed = parseInt(arg('seed', '42'), 10);
  const { state, history } = runGame(peopleId, rounds, seed, MIND);

  console.log(`${D.byId.people.get(peopleId).name} · seed ${seed} · ${rounds} rounds · ${MIND.temperament}, ${MIND.difficulty}\n`);
  console.log('  rnd  workers  effort  food  unrest  bldgs  coin  score');
  for (const h of history) {
    console.log(
      `  ${String(h.round).padStart(3)}  ${String(h.workers).padStart(7)}  ${String(h.effort).padStart(6)}` +
      `  ${String(h.food).padStart(4)}  ${String(h.unrest).padStart(6)}  ${String(h.buildings).padStart(5)}` +
      `  ${String(h.coin).padStart(4)}  ${String(h.score).padStart(5)}`
    );
  }

  const score = Engine.score(state);
  console.log(`\n  built:      ${state.buildings.map((b) => D.name('building', b.id)).sort().join(', ')}`);
  console.log(`  stockpile:  ${Object.entries(state.stock).map(([k, v]) => `${v} ${D.name('commodity', k)}`).join(', ') || 'empty'}`);
  console.log(`  tools:      ${state.tools.map((t) => `${D.name('tool', t.id)} ${t.max - t.wear}/${t.max}`).join(', ') || 'none'}`);
  console.log(`  score:      ${score.total} (prosperity ${score.prosperity}, industry ${score.industry}, network ${score.network}, renown ${score.renown}); ${state.fameDeeds || 0} deed(s) of fame`);

  const deepest = Object.keys(state.stock).map((id) => D.tierOf(id));
  console.log(`  deepest chain reached: tier ${deepest.length ? Math.max(...deepest) : 0}`);
}

/* ------------------------------------------------------- computer players with character

   Every temperament at every difficulty (data/temperaments.json, Good to great
   5.6), each played over the same seeds by every people, so the only thing that
   differs between two rows is the weights. A temperament is a way of playing,
   not a handicap: each must hold its own against the plain strategy. A
   difficulty is: gentle must score less than fair, and fair less than sharp. */

const characterReport = (() => {
  const TM = D.raw.temperaments;
  const N = 5;
  const peoples = D.peoples.map((p) => p.id);
  const rows = [];
  for (const tm of TM.temperaments) {
    for (const df of TM.difficulties) {
      const m = Bots.mind(tm.id, df.id);
      const res = [];
      for (const pid of peoples) for (let k = 0; k < N; k++) res.push(runGame(pid, rounds, 2000 + k, m));
      const mean = (fn) => res.reduce((n, r) => n + fn(r), 0) / res.length;
      rows.push({
        temperament: tm.id, difficulty: df.id,
        score: mean((r) => Engine.score(r.state).total),
        buildings: mean((r) => r.state.buildings.length),
        workers: mean((r) => r.state.workers),
        coin: mean((r) => r.state.coin),
        hungry: res.filter((r) => r.history.some((h) => h.unrest > 0)).length / res.length,
        games: res.length,
      });
    }
  }
  return rows;
})();
{
  const n = characterReport[0].games;
  console.log(`\n  computer players with character: every temperament at every difficulty, ${n} games each (every people, the same seeds)`);
  console.log('  temperament  difficulty   score  bldgs  workers  coin  went hungry');
  for (const r of characterReport) {
    console.log(`  ${r.temperament.padEnd(11)}  ${r.difficulty.padEnd(10)}  ${String(Math.round(r.score)).padStart(6)}  ${r.buildings.toFixed(1).padStart(5)}  ${r.workers.toFixed(1).padStart(7)}  ${String(Math.round(r.coin)).padStart(4)}  ${(r.hungry * 100).toFixed(0).padStart(10)}%`);
  }
}

/* ---------------------------------------------------------------- the checks

   A simulation that only prints a table proves that the engine RAN. These are
   the four things the redesign could break silently, each of them a claim the
   printed components make and none of them visible in a diff:

     1. the swing ruler can read every net the dice and the modifiers can produce
     2. a price never steps off the printed row of six
     3. a finite commodity's modifier only ever goes UP - the whole model
     4. a battle never deals a negative wound, and a tie deals none

   They run on every invocation, because a check you have to remember to run is
   a check that is not run. */

const checks = [];
const claim = (ok, what) => checks.push({ ok, what });

/* 0. COMPUTER PLAYERS WITH CHARACTER (Good to great 5.6): none of them is broken.
   A temperament may trade score for coin or for a safe store, but not by much;
   a difficulty must be easier the gentler it is; and no way of playing goes
   hungry in most of its games. */
{
  const row = (tm, df) => characterReport.find((r) => r.temperament === tm && r.difficulty === df);
  const TM = D.raw.temperaments;
  const order = TM.difficulties.map((d) => d.id);
  for (const df of order) {
    const base = row('steady', df).score;
    const weak = TM.temperaments.filter((tm) => row(tm.id, df).score < base * 0.85).map((tm) => `${tm.id} ${Math.round(row(tm.id, df).score)}`);
    claim(!weak.length, `at ${df}, every temperament scores at least 85% of steady's ${Math.round(base)}${weak.length ? ` - not ${weak.join(', ')}` : ''}`);
  }
  /* the gentlest scores less than the next; past that, more hours may buy nothing more, but never less */
  const unordered = TM.temperaments.filter((tm) => order.some((df, k) => k > 0 && (k === 1 ? row(tm.id, order[0]).score >= row(tm.id, df).score : row(tm.id, order[k - 1]).score > row(tm.id, df).score)));
  claim(!unordered.length, `every temperament scores less the gentler it plays (${order[0]} < ${order.slice(1).join(' ≤ ')})${unordered.length ? ` - not ${unordered.map((x) => x.id).join(', ')}` : ''}`);
  const starving = characterReport.filter((r) => r.hungry > 2 / 3).map((r) => `${r.temperament}/${r.difficulty} ${(r.hungry * 100).toFixed(0)}%`);
  claim(!starving.length, `no temperament at any difficulty goes hungry in more than two games of three${starving.length ? ` - ${starving.join(', ')}` : ''}`);
  const small = characterReport.filter((r) => r.buildings < 5).map((r) => `${r.temperament}/${r.difficulty} ${r.buildings.toFixed(1)}`);
  claim(!small.length, `every temperament at every difficulty ends with five buildings or more on average${small.length ? ` - ${small.join(', ')}` : ''}`);
}

/* 1. THE RULER, swept over every reachable net rather than sampled. */
{
  const P = D.pricing;
  const demand = P.dice.sets.find((x) => x.id === 'demand');
  const supply = P.dice.sets.find((x) => x.id === 'supply');
  const adds = P.volatility.steps.map((x) => x.add);
  const lo = demand.range[0] - supply.range[1] + Math.min(...adds) + P.modifier.from;
  const hi = demand.range[1] - supply.range[0] + Math.max(...adds) + P.modifier.to;
  let holes = [];
  for (let net = lo; net <= hi; net++) {
    if (!P.ruler.bins.some((b) => net >= b.from && net <= b.to)) holes.push(net);
  }
  claim(holes.length === 0, `the swing ruler reads every net from ${lo} to ${hi}${holes.length ? ` — no cell for ${holes.join(', ')}` : ''}`);
}

/* 2, 3. A LONG MARKET, watched. Twelve hundred rolls of every line, with the
   price checked against the ladder and the depletion modifier checked against
   its own history on every one of them. */
{
  const state = Engine.newGame('human', 7);
  const top = D.rules.market.priceBands.length - 1;
  let offLadder = 0;
  let wentDown = 0;
  const seen = {};
  for (const c of D.commodities) seen[c.id] = 0;
  for (let round = 0; round < 200; round++) {
    /* burn a little of everything finite, so the grids actually fill */
    for (const c of D.commodities) {
      if (c.pricing === 'deplete' && round % 3 === 0) Engine.spend(state, c.id, 1);
    }
    Engine.rollMarket(state);
    for (const c of D.commodities) {
      const band = state.market.bands[c.id];
      if (band < 0 || band > top) offLadder += 1;
      if (c.pricing === 'deplete') {
        const m = Engine.marketOf(state, c.id).modifier;
        if (m < seen[c.id]) wentDown += 1;
        seen[c.id] = m;
      }
    }
  }
  claim(offLadder === 0, `no price stepped off the ${top + 1}-band row in 200 rounds of every line`);
  claim(wentDown === 0, 'a finite commodity\'s modifier never once went down');
  const worked = D.commodities.filter((c) => c.pricing === 'deplete' && Engine.marketOf(state, c.id).modifier >= D.pricing.depletion.top).length;
  claim(worked > 0, `${worked} seams reached the bottom of their grid, so the ladder is reachable`);
}

/* 4. A THOUSAND BATTLES. */
{
  const state = Engine.newGame('human', 7);
  let bad = 0;
  let ties = 0;
  const chr = D.characters[0];
  for (const m of D.monsters) {
    for (let i = 0; i < 80; i++) {
      const r = Engine.battle(state, { strength: chr.strength, items: chr.startsWith || [] }, m);
      if (r.damage < 0) bad += 1;
      if (r.wounded === null && r.damage !== 0) bad += 1;
      if (r.wounded === null) ties += 1;
    }
  }
  claim(bad === 0, `no battle in ${D.monsters.length * 80} dealt a negative or unassigned wound (${ties} ties)`);
}

/** How many V columns the player board prints - the sum tools/build-board.mjs
    and tools/validate-data.mjs both do, done a third time from the same data. */
function boardDigits() {
  const C = D.raw.components, B = C.board, FR = B.frame;
  const mark = C.tokens.pip.diameterMm + FR.clearanceMm, aim = FR.wallMm;
  const slotW = C.stock.card.widthMm + 2 * B.slot.clearanceMm;
  const span = B.sheet.widthMm - 2 * B.marginMm - slotW;
  const cols = D.raw.playerboard.tracks.filter((t) => (t.place ?? 'column') === 'column').length;
  return Math.floor((span - B.gutterMm - aim) / (2 * mark + aim)) - cols;
}

/* 5. A HUNDRED CAREERS. Levelling is meant to be slow - a few levels in a
   first game, one or two in a tenth, and 20 only after a long run of games
   (rules.json level). This plays careers out against the real decks: a hero
   holds one task (data/tasks.json) and up to two quests (quests.json), meets
   the conditions on a task or a quest some rounds and not others, and earns the
   deeds the rules say. The play is a model, not a strategy - a round
   either gives a hero the chance a card wants or it does not - so the numbers
   are a ruler for the CURVE, not a prediction of any one table. */
{
  const rng = (seed) => { let x = seed >>> 0; return () => ((x = (x * 1664525 + 1013904223) >>> 0) / 4294967296); };
  const TASKS = D.tasks || [];
  const QUESTS = D.quests || [];
  const ROUNDS = R.victory.gameLengthRounds;
  const CHANCE = { task: 0.25, questArrives: 0.2, questRoundsPer: 2, questFinished: 0.8 };
  /* THE SCORE FEEDS THE LEVEL (score.json fame): every deed is a point, and every
     fame.every points is a deed that scores nothing. The town's own points are
     played by score.json `model` - a table drawn between the measured lean game
     and a strong one, finishing buildings, making goods, laying rail, joining
     settlements and slaying monsters at rates between the two - so the claims
     about the SCALE are made against the same games the career is played in. */
  const SC = D.raw.score;
  const M = SC.model;
  const pts = (id) => SC.points.find((p) => p.id === id);
  const DEED_POINTS = pts('deed').scores;
  const PER_TIER = pts('building').perTier;
  const RAIL = D.raw.buildings.buildings.find((b) => b.id === 'rail').victoryPointsPerTile;
  const lerp = (a, b, t) => a + (b - a) * t;
  const shuffle = (r, a) => { const b = a.slice(); for (let i = b.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [b[i], b[j]] = [b[j], b[i]]; } return b; };
  /* A whole number of things from a rate: the whole part, and one more on the fraction. */
  const count = (r, rate) => { const n = Math.floor(rate); return n + (r() < rate - n ? 1 : 0); };
  const hero = D.characters[0];

  function townOf(r) {
    const skill = r() ** M.skillCurve * M.skillTop;
    const at = (k) => Math.max(0, lerp(M.lean[k], M.strong[k], skill));
    const mix = M.lean.tierMix.map((v, i) => Math.max(0, lerp(v, M.strong.tierMix[i], Math.min(1, skill))));
    const total = mix.reduce((a, b) => a + b, 0);
    const tier = () => { let x = r() * total; for (let i = 0; i < mix.length; i++) { x -= mix[i]; if (x < 0) return i + 1; } return mix.length; };
    return (round) => {
      let n = 0;
      for (let k = count(r, at('buildingsPerRound')); k > 0; k--) n += tier() * PER_TIER;
      if (round >= M.secondHalfFrom) {
        for (let k = count(r, at('goodsPerRound')); k > 0; k--) n += r() < at('luxuryShare') ? pts('luxury').scores : pts('tier3').scores;
        n += count(r, at('railPerRound')) * RAIL;
      }
      n += count(r, at('joinsPerGame') / ROUNDS) * pts('joined').scores;
      n += count(r, at('monstersPerGame') / ROUNDS) * Math.round(at('monsterBounty')) * SC.monster.per;
      return n;
    };
  }

  function careersOf(withFame) {
    const careers = [];
    const games = [];
    let bestFirstGame = 0, bestGameDeeds = 0, bestGameFame = 0;
    for (let c = 0; c < 100; c++) {
      const r = rng(7000 + c);
      let rec = { level: 0, deeds: 0, rises: [] };
      let wisdom = hero.start.wisdom;
      let gamesTo20 = null;
      for (let g = 1; g <= 60 && gamesTo20 === null; g++) {
        const tasks = shuffle(r, TASKS);
        const quests = shuffle(r, QUESTS);
        let task = tasks.shift();
        const held = [];
        const town = townOf(r);
        let deedsThisGame = 0, points = 0, fameThisGame = 0;
        for (let round = 1; round <= ROUNDS; round++) {
          let earned = 0;
          let scored = town(round);
          if (task && r() < CHANCE.task) {
            const ok = task.test ? Engine.test(r, wisdom, task.test.at).passed : true;
            if (ok) { earned += task.deeds; tasks.push(task); task = tasks.shift(); }
          }
          if (held.length < 2 && quests.length && r() < CHANCE.questArrives) {
            let q = quests.shift();
            /* A quest above the hero's level goes to the bottom, as a declined card does. */
            for (let k = 0; k < quests.length && !Engine.canAccept(rec.level, q); k++) { quests.push(q); q = quests.shift(); }
            if (Engine.canAccept(rec.level, q)) held.push({ q, due: round + q.complexity * CHANCE.questRoundsPer * Math.max(1, (q.stages || []).length) });
            else quests.push(q);
          }
          for (const h of held.slice()) {
            if (round >= h.due) {
              held.splice(held.indexOf(h), 1);
              if (r() < CHANCE.questFinished) earned += Engine.questDeeds(h.q);
            }
          }
          scored += earned * DEED_POINTS;
          const fame = withFame ? (Math.floor((points + scored) / SC.fame.every) - Math.floor(points / SC.fame.every)) * SC.fame.deeds : 0;
          points += scored;
          fameThisGame += fame;
          earned += fame;
          if (earned) {
            deedsThisGame += earned;
            const res = Engine.addDeeds(rec, earned);
            rec = res.record;
            for (const _ of res.milestones) { rec.rises = [...rec.rises, 'wisdom']; wisdom += 1; }
          }
        }
        games.push(points);
        bestGameDeeds = Math.max(bestGameDeeds, deedsThisGame);
        bestGameFame = Math.max(bestGameFame, fameThisGame);
        if (g === 1) bestFirstGame = Math.max(bestFirstGame, rec.level);
        if (rec.level >= R.level.to) gamesTo20 = g;
      }
      careers.push(gamesTo20);
    }
    const done = careers.filter((g) => g !== null).sort((a, b) => a - b);
    return { careers, done, median: done.length ? done[Math.floor(done.length / 2)] : null, games: games.sort((a, b) => a - b), bestFirstGame, bestGameDeeds, bestGameFame };
  }

  const plain = careersOf(false);
  const run = careersOf(true);
  const { done, median, games, bestFirstGame, bestGameDeeds, bestGameFame } = run;
  const at = (q) => games[Math.min(games.length - 1, Math.floor(q * games.length))];
  const rare = games.filter((p) => p >= M.rareAbove).length / games.length;
  const best = games[games.length - 1];
  console.log(`\n  careers: a first game reaches level ${bestFirstGame} at best; the best single game earned ${bestGameDeeds} deeds of the ${R.level.toTop} to the top;`);
  console.log(`  level ${R.level.to} took ${done[0] ?? '-'} games at the quickest, ${median ?? '-'} at the median, ${done[done.length - 1] ?? '-'} at the slowest (${done.length}/100 careers got there in 60 games); without fame, ${plain.median ?? '-'} at the median.`);
  console.log(`  score over ${games.length} games: lowest ${games[0]}, a tenth ${at(0.1)}, median ${at(0.5)}, nine tenths ${at(0.9)}, best ${best}; ${(rare * 100).toFixed(1)}% reached ${M.rareAbove}; at most ${bestGameFame} deeds of fame in a game. The board's V columns read to ${10 ** boardDigits() - 1}.`);
  claim(best <= 10 ** boardDigits() - 1, `a whole game's score fits the V columns (best ${best})`);
  claim(at(0.5) >= M.typical.from && at(0.5) <= M.typical.to, `the median game ends in the five figures, ${M.typical.from} to ${M.typical.to} (median ${at(0.5)})`);
  claim(rare > 0 && rare <= M.rareAtMost, `${M.rareAbove} is reached, and rarely: no more than ${M.rareAtMost * 100}% of games (${(rare * 100).toFixed(1)}%)`);
  claim(plain.median !== null && median !== null && plain.median - median <= plain.median / 4, `fame shortens the median career by no more than a quarter (${plain.median} games without it, ${median} with)`);
  claim(bestFirstGame < R.level.to && bestGameDeeds < R.level.toTop, `no single game takes a fresh hero to level ${R.level.to} (best first game: level ${bestFirstGame})`);
  claim(done.length === run.careers.length, `every career reaches level ${R.level.to} - the top is a long road, not a wall`);
  claim(median !== null && median >= 5 && median <= 20, `level ${R.level.to} takes a career of games, 5 to 20 at the median (median ${median})`);
}

const failed = checks.filter((c) => !c.ok);
console.log('');
for (const c of checks) console.log(`  ${c.ok ? 'ok  ' : 'FAIL'}  ${c.what}`);
if (failed.length) {
  console.error(`\n${failed.length} check(s) failed — the printed components and the engine disagree.`);
  process.exit(1);
}
