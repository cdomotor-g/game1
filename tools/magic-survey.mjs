#!/usr/bin/env node
/**
 * How much magic a game sees: computer players (docs/js/bots.js) play whole
 * games with heroes through Table.act, and the survey counts what Law 13 is
 * for - mana gained and how, spells cast, potions brewed and drunk, and mana
 * that blew away for want of anywhere to hold it. Nothing here is a check; it
 * is the measurement a finding cites (R-150 counted one spell in twelve games).
 *
 *   node tools/magic-survey.mjs [games=12] [--seed 1]
 */
import { loadTwin } from './lib/twin.mjs';

const { T, B, G, D } = loadTwin();
const args = process.argv.slice(2);
const games = Number(args.find((a, k) => /^\d+$/.test(a) && args[k - 1] !== "--seed") || 12);
const at = args.indexOf('--seed');
const seed0 = at >= 0 ? Number(args[at + 1]) || 1 : 1;
const LENGTH = D.rules.victory.gameLengthRounds;
/* One hero of each element, the elf and the hedge-witch among them, so a talisman and a body that holds mana are both in every batch. */
const CAST = ['sylvae-of-the-duskmere', 'mother-keswick', 'havik-coalbrand', 'corin-vale'];

const tally = { games: 0, rounds: 0, heroes: 0, spells: {}, potions: {}, brewed: {}, dawn: 0, blown: 0, slain: 0 };
const add = (m, k, n = 1) => { m[k] = (m[k] || 0) + n; };
for (let g = 0; g < games; g++) {
  const seed = seed0 + g;
  const bots = G.botsFor('vale', 2, true);
  const seats = bots.map((b, i) => ({ peopleId: b.people, name: b.name, place: b.place, character: CAST[(g + i) % CAST.length] }));
  const t = T.newTable({ seed, heroes: true, seats });
  for (let d = 0; d < LENGTH + 2 && t.phase === 'actions'; d++) for (let i = 0; i < t.seats.length; i++) B.playDay(T, t, i, (a) => { if (a.kind === 'brew') add(tally.brewed, a.id); });
  tally.games++; tally.rounds += t.round; tally.heroes += t.seats.filter((s) => s.hero).length;
  for (const c of t.casts || []) add(c.kind === 'spell' ? tally.spells : tally.potions, c.id);
  for (const s of t.seats) for (const l of s.town.log) {
    const m = /^Dawn: .* gains (\d+) /.exec(l.text); if (m) tally.dawn += Number(m[1]);
    const b = /blows away: (.*) \(M /.exec(l.text); if (b) for (const x of b[1].split(', ')) tally.blown += Number(x.split(' ')[0]) || 0;
    if (/mana/.test(l.text) && /slain|slays/i.test(l.text)) tally.slain++;
  }
}
const sum = (m) => Object.values(m).reduce((a, b) => a + b, 0);
const list = (m) => Object.entries(m).sort((a, b) => b[1] - a[1]).map(([k, n]) => `${k} ${n}`).join(', ') || 'none';
console.log(`${tally.games} games, ${tally.rounds} rounds, ${tally.heroes} heroes (computer players, seeds ${seed0}-${seed0 + games - 1})`);
console.log(`mana gained at dawn: ${tally.dawn}; blown away at night: ${tally.blown}`);
console.log(`spells cast: ${sum(tally.spells)} - ${list(tally.spells)}`);
console.log(`potions brewed: ${sum(tally.brewed)} - ${list(tally.brewed)}`);
console.log(`potions drunk: ${sum(tally.potions)} - ${list(tally.potions)}`);
console.log(`spells a hero a game: ${(sum(tally.spells) / Math.max(1, tally.heroes)).toFixed(1)}`);
