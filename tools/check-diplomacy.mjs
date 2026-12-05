#!/usr/bin/env node
/**
 * Diplomacy (P-65, proposed: Expansion I, Embassies), checked against what
 * docs/js/diplomacy.js and data/diplomacy.json say it does. The odds are worked
 * out exactly from the dice, never sampled; the tournament at the end plays the
 * computer players' tit for tat against three other ways of treating a
 * neighbour, the way Axelrod's tournament did, and fails if it stops doing well.
 *
 *   node tools/check-diplomacy.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = {};
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/diplomacy.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const raw = shim.GAME_DATA ?? shim.GAMEDATA ?? Object.values(shim).find((v) => v && v.diplomacy && v.pricing);
const D = shim.Diplomacy.make(raw.diplomacy, raw.pricing);
const dip = raw.diplomacy;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const pct = (x) => `${Math.round(x * 100)}%`;
function mulberry32(a) { return () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

{ // the odds: fair dice, tipped only by what is brought
  const bare = D.odds(0);
  check('an envoy with empty hands is as likely to give offence as to make a friend', Math.abs(bare.warmer - bare.colder) < 1e-12, `${pct(bare.warmer)} warmer, ${pct(bare.colder)} colder`);
  let last = -1, rising = true;
  for (let x = -2; x <= 5; x++) { const o = D.odds(x); if (o.warmer < last) rising = false; last = o.warmer; }
  check('every addition makes a friend likelier', rising);
  const most = (dip.parley.additions.filter((a) => a.add > 0).reduce((s, a) => s + (a.max ?? a.add), 0));
  const best = D.odds(most);
  check(`an envoy bringing everything (+${most}) usually comes home with a treaty`, best.warmer > 0.6 && best.colder < 0.05, `${pct(best.warmer)} warmer, ${pct(best.colder)} colder`);
  for (let x = 0; x <= most; x++) { const o = D.odds(x); console.log(`     +${x}: ${pct(o.warmer)} warmer · ${pct(o.same)} no change · ${pct(o.colder)} colder`); }
}
{ // what is added, read off the table
  const sumOf = (ctx) => D.additions(ctx).reduce((s, a) => s + a.add, 0);
  check('a gift of 25 coin adds +2', sumOf({ giftCoin: 25 }) === 2);
  check('a gift is capped', sumOf({ giftCoin: 400 }) === dip.parley.additions.find((a) => a.id === 'gift').max);
  check('a debt unpaid costs the envoy', sumOf({ oweThem: true }) < 0);
  check('nothing on the table adds nothing', sumOf({}) === 0);
}
{ // the stance and its effects
  const rel = D.relations();
  check('every pair of towns starts at the start stance, with no chit', D.stanceOf(rel, 'vale', 'harbour') === dip.start && Object.keys(rel.stance).length === 0);
  const won = D.parley(rel, 'vale', 'harbour', 1, {}, null, { blue: [6, 6], red: [1, 1] });
  check('a Parley that wins by the margin steps one warmer', won.ok && won.now === 'friendly' && won.moved === 1);
  check('the stance is the same seen from either side', D.stanceOf(rel, 'harbour', 'vale') === 'friendly');
  check('the same neighbour cannot be parleyed twice in a round', !D.parley(rel, 'vale', 'harbour', 1, {}, null, { blue: [6, 6], red: [1, 1] }).ok);
  check('but the other town may parley back the same round', D.parley(rel, 'harbour', 'vale', 1, {}, null, { blue: [3, 3], red: [3, 3] }).ok);
  check('friends trade with no spread and pay no toll', D.mayTrade(rel, 'vale', 'harbour') && !D.spreadApplies(rel, 'vale', 'harbour') && D.toll(rel, 'vale', 'harbour', 2, 5) === 0);
  D.turnHostile(rel, 'harbour', 'vale');
  check('turning hostile is one move, from any stance', D.stanceOf(rel, 'vale', 'harbour') === 'hostile');
  check('an enemy market is shut, and an enemy road charges its cap', !D.mayTrade(rel, 'vale', 'harbour') && D.toll(rel, 'vale', 'harbour', 2, 5) === 5);
  D.parley(rel, 'vale', 'harbour', 2, {}, null, { blue: [6, 6], red: [1, 1] });
  check('mending takes a step at a time: one good Parley leaves strangers, not friends', D.stanceOf(rel, 'vale', 'harbour') === 'neutral' && Object.keys(rel.stance).length === 0);
  const lost = D.parley(rel, 'vale', 'harbour', 3, {}, null, { blue: [1, 1], red: [6, 6] });
  check('an envoy who gives offence steps it colder', lost.now === 'hostile' && lost.moved === -1);
  const close = D.parley(rel, 'vale', 'harbour', 4, {}, null, { blue: [4, 3], red: [3, 3] });
  check('a near thing changes nothing', close.moved === 0 && close.now === 'hostile');
  check('nothing may be seized from a stranger', !D.seize(D.relations(), 'vale', 'harbour').ok);
  const took = D.seize(rel, 'vale', 'harbour');
  check('an enemy\'s trader may be seized from, a fixed count of units', took.ok && took.units === dip.seizure.units);
  const floor = D.parley(rel, 'vale', 'harbour', 5, {}, null, { blue: [1, 1], red: [6, 6] });
  check('there is nothing colder than hostile', floor.now === 'hostile' && floor.moved === 0);
}

// The tournament: two neighbours, 24 rounds, every strategy against every other,
// scored by the rounds their markets were open to each other - 2 a round as
// friends, 1 as strangers, nothing as enemies - less 1 for every gift given
// (a point is the gift's own step of coin). Each town keeps a trader on the
// other's road while they are not enemies; when they are, it walks home in its
// owner's next turn, and until then it may be seized from (P-65.2): the taker
// gains the units' worth and the owner loses it. A unit is reckoned at
// UNIT_WORTH coin - a tournament's assumption, not a rule.
const ROUNDS = raw.rules?.victory?.gameLengthRounds ?? 24;
const UNIT_WORTH = 15;
const SEIZED = (dip.seizure.units * UNIT_WORTH) / dip.parley.additions.find((a) => a.id === 'gift').per;
const strategies = {
  'tit for tat': (rel, me, them, r, mind, here) => D.titForTat(rel, me, [{ id: them }], r, mind, () => 10, here),
  'always hostile': (rel, me, them) => [{ kind: 'hostile', to: them }, { kind: 'seize', to: them }],
  'never parleys': () => [],
  'backstabber': (rel, me, them, r) => (r % 4 === 0 ? [{ kind: 'hostile', to: them }, { kind: 'seize', to: them }] : D.stanceOf(rel, me, them) !== 'friendly' ? [{ kind: 'parley', to: them, gift: 10 }] : []),
  'betrays friends': (rel, me, them) => (D.stanceOf(rel, me, them) === 'friendly' ? [{ kind: 'hostile', to: them }, { kind: 'seize', to: them }] : [{ kind: 'parley', to: them, gift: 10 }]),
};
function match(a, b, seed) {
  const rng = mulberry32(seed);
  const rel = D.relations();
  const minds = [{}, {}], score = [0, 0], names = [a, b], ids = ['p0', 'p1'];
  const onRoad = [true, true]; // onRoad[i]: town i's trader stands on the other town's road, pack full
  for (let r = 1; r <= ROUNDS; r++) {
    for (let i = 0; i < 2; i++) {
      // Town i's own trader moves first: home off an enemy's road, out onto a friend's or a stranger's.
      onRoad[i] = D.stanceOf(rel, ids[0], ids[1]) !== 'hostile';
      const here = () => onRoad[1 - i];
      for (const m of strategies[names[i]](rel, ids[i], ids[1 - i], r, minds[i], here)) {
        if (m.kind === 'hostile') D.turnHostile(rel, ids[i], m.to);
        else if (m.kind === 'seize') {
          if (onRoad[1 - i] && D.seize(rel, ids[i], m.to).ok) { score[i] += SEIZED; score[1 - i] -= SEIZED; onRoad[1 - i] = false; }
        } else { D.parley(rel, ids[i], m.to, r, { giftCoin: m.gift ?? 0 }, rng); if (m.gift) score[i] -= 1; }
      }
    }
    const s = D.stanceOf(rel, 'p0', 'p1'), v = s === 'friendly' ? 2 : s === 'neutral' ? 1 : 0;
    score[0] += v; score[1] += v;
  }
  return score;
}
{ // P-65.2: one round between two neighbours is a prisoner's dilemma
  const R = 2, P = 0, T = SEIZED, S = -SEIZED; // friends both get R; the betrayer gets the pack (markets shut), the betrayed loses it
  check('betraying a friend pays more in the round than keeping faith, and both keeping faith beats taking turns to betray', T > R && R > P && P > S && 2 * R > T + S, `T ${T} > R ${R} > P ${P} > S ${S}`);
}
const names = Object.keys(strategies);
const total = Object.fromEntries(names.map((n) => [n, 0]));
console.log(`\n     tournament, ${ROUNDS} rounds, 200 seeds a pairing (average score of the row against the column); a seized pack is worth ${SEIZED}`);
console.log(`     ${''.padEnd(15)}${names.map((n) => n.padStart(15)).join('')}`);
for (const a of names) {
  const row = [];
  for (const b of names) {
    let s = 0;
    for (let seed = 1; seed <= 200; seed++) s += match(a, b, seed * 7919 + a.length * 31 + b.length)[0];
    row.push(s / 200); total[a] += s / 200;
  }
  console.log(`     ${a.padEnd(15)}${row.map((x) => x.toFixed(1).padStart(15)).join('')}`);
}
const ranked = names.slice().sort((x, y) => total[y] - total[x]);
console.log(`     totals: ${ranked.map((n) => `${n} ${total[n].toFixed(1)}`).join(' · ')}`);
check('tit for tat does best in the tournament, as it did for Axelrod', ranked[0] === 'tit for tat');
let friends = 0;
for (let seed = 1; seed <= 200; seed++) { const [s] = match('tit for tat', 'tit for tat', seed); if (s >= ROUNDS) friends++; }
check('two tit-for-tat neighbours spend most of a game as friends', friends >= 190, `${friends} of 200 games`);

console.log(failed ? `\n${failed} check(s) failed` : '\nall diplomacy checks pass');
process.exit(failed ? 1 : 0);
