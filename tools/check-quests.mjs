#!/usr/bin/env node
/**
 * The quest deck in free play, checked against what docs/js/quests.js says it
 * plays and the rules it cites (Law 15.1, rules.json quests):
 *
 *   - a table set with quests deals the deck, on its own dice, so every other
 *     die in the game rolls as it did without it; a table set without it has none
 *   - a notice goes up on every town hall at dawn while its hero holds no quest;
 *     one left unanswered is declined at night, to the bottom of the deck
 *   - accepting, declining, the level gate, giving up
 *   - a delivery is done when the goods arrive where it is due, by hero or trader;
 *     a task with a limit lapses; road laid, a cave entered and a monster slain count
 *   - the reward and the deeds are paid (Law 16.2), and every deed scores
 *   - computer players draw from a deck of their own and never take a person's card,
 *     and never a story quest
 *   - two people at one table share one deck: a card one holds is offered to nobody else
 *   - a story quest plays the Odyssey beside a free-play town (the towns are not held
 *     still, the event deck still turns), a deed for every chapter finished
 *   - a game kept as seed and moves replays to the same quests
 *
 *   node tools/check-quests.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/hero.js', 'docs/js/battle.js', 'docs/js/arcana.js', 'docs/js/atlas.js', 'docs/js/voyage.js', 'docs/js/campaign.js', 'docs/js/quests.js', 'docs/js/bots.js', 'docs/js/worldgame.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { GameData: D, Table: T, Quests: Q, Bots: B, WorldGame: W } = shim;
const R = D.rules;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const qOf = (id) => D.raw.quests.quests.find((q) => q.id === id);
const quest = (t, i, d, id) => T.act(t, i, { kind: 'quest', do: d, ...(id ? { id } : {}) });
const seats = (extra = []) => [{ peopleId: 'human', name: 'Ada', place: 'vale' }, ...extra];
const table = (o = {}) => T.newTable({ seed: 41, heroes: true, quests: true, seats: seats(o.extra), ...o });
const passAll = (t) => { for (const [i, s] of t.seats.entries()) if (!s.done && t.phase === 'actions') T.act(t, i, { kind: 'pass' }); };

/* ------------------------------------------------------------ the data */
{
  const kinds = ['deliver', 'carry', 'slay', 'cave', 'lay', 'story'];
  for (const q of D.raw.quests.quests) {
    if (q.stages) continue;
    check(`${q.cardCode} says its task again as data (a goal of a known kind)`, q.goal && kinds.includes(q.goal.kind), q.goal ? q.goal.kind : 'none');
  }
  check('rules.json prints the rumour\'s price, the notice and the lapse', R.quests && R.quests.rumourCoin > 0 && /dawn/.test(R.quests.notice) && /limit/.test(R.quests.lapse));
  const story = D.raw.quests.quests.filter((q) => q.story);
  check('the Odyssey is a story quest in the deck', story.some((q) => q.story === 'homers-odyssey' && q.goal.kind === 'story'));
}

/* ------------------------------------------------------------ dealt, on its own dice */
{
  const a = T.newTable({ seed: 41, heroes: true, seats: seats() });
  const b = table();
  check('a table set without quests deals none', !a.quests && !a.seats[0].quests);
  check('a table set with them deals the deck', b.quests && b.quests.people.length > 0);
  check('...and every other die rolled as it would have: the same labour, the same market', JSON.stringify(a.seats[0].town.dice) === JSON.stringify(b.seats[0].town.dice) && JSON.stringify(a.markets.vale.prices || a.markets.vale) === JSON.stringify(b.markets.vale.prices || b.markets.vale));
  check('the deck leaves out what cannot be done at this table, and says so', b.gaps.some((g) => g.kind === 'quest-deck') && !b.quests.people.includes('millers-debt'));
  check('a notice is up on the first morning (rules.json quests.notice)', b.seats[0].quests.offers.length === 1 && b.seats[0].quests.offers[0].how === 'notice');
}

/* ------------------------------------------------------------ answering */
{
  const t = table();
  const first = t.seats[0].quests.offers[0].id;
  quest(t, 0, 'decline', first);
  check('a declined card goes to the bottom of the deck', t.quests.people[t.quests.people.length - 1] === first && !t.seats[0].quests.offers.length);
  passAll(t);
  check('a notice goes up again the next dawn while the hero holds no quest', t.round === 2 && t.seats[0].quests.offers.length === 1);
  passAll(t);
  check('a notice left unanswered is declined at night, and the next dawn brings one more', t.seats[0].quests.offers.length === 1 && t.log.length > 0);
  const id = t.seats[0].quests.offers[0].id;
  check('accepting takes it into your hand', quest(t, 0, 'accept', id).ok && t.seats[0].quests.held.some((h) => h.id === id));
  passAll(t);
  check('no notice goes up while your hero holds a quest', t.seats[0].quests.offers.length === 0);
  check('giving it up costs nothing and the card leaves the game', quest(t, 0, 'abandon', id).ok && t.seats[0].quests.gone.includes(id) && !t.quests.people.includes(id));
}

/* ------------------------------------------------------------ the level gate (rules.json level.questGate) */
{
  const t = table();
  const s = t.seats[0];
  s.quests.offers = [{ id: 'strangler-in-the-mire', how: 'omen', round: t.round }];
  const no = Q.refusal(t, 0, 'strangler-in-the-mire');
  check('a card printing a level above the hero\'s may not be accepted', !!no && !quest(t, 0, 'accept', 'strangler-in-the-mire').ok, no);
}

/* ------------------------------------------------------------ doing it: deliveries, laying, caves, monsters, limits */
function holding(id, o) {
  const t = table(o);
  const s = t.seats[0];
  s.quests.offers = [{ id, how: 'notice', round: t.round }];
  quest(t, 0, 'accept', id);
  return t;
}
{
  const t = holding('seed-corn');
  const s = t.seats[0], at = Q.nearestOf(t, 0), coin0 = s.town.coin, deeds0 = s.hero.deeds + s.hero.level, pts0 = D.raw.score.points.find((p) => p.id === 'deed').scores;
  check('"the nearest settlement" is the place at the other end of your road', at === 'harbour');
  s.town.trader = { at, pack: { stock: { grain: 4 }, coin: 0 } };
  T.act(t, 0, { kind: 'quest' });
  check('a delivery is done when the goods arrive where it is due (by trader)', s.quests.done.includes('seed-corn') && !s.town.trader.pack.stock.grain);
  check('...the card\'s coin is paid into the town', s.town.coin === coin0 + qOf('seed-corn').reward.coin);
  check('...and its deeds, each scoring (score.json deed)', s.hero.deeds + s.hero.level > deeds0 && (s.town.points.renown || 0) >= pts0);
}
{
  const t = holding('meat-for-the-wake');
  const s = t.seats[0], within = qOf('meat-for-the-wake').goal.within;
  for (let k = 0; k < within; k++) passAll(t);
  check('a task with a limit lapses when its rounds run out (rules.json quests.lapse)', s.quests.gone.includes('meat-for-the-wake') && !s.quests.held.length);
}
{
  const t = holding('mend-the-road');
  Q.laid(t, 0, D.raw.places.routes.find((r) => r.between.includes('vale')).id);
  Q.laid(t, 0, D.raw.places.routes.find((r) => r.between.includes('vale')).id);
  check('two hexes of road laid on a road out of your town finish Mend the Road', t.seats[0].quests.done.includes('mend-the-road'));
}
{
  const t = holding('into-the-dark');
  Q.caved(t, 0);
  check('a cave entered finishes Into the Dark', t.seats[0].quests.done.includes('into-the-dark'));
}
{
  const t = holding('beast-on-the-road');
  Q.slain(t, 0, 'dust-devil', 'cape-town-stellenbosch');
  check('a monster slain on somebody else\'s road does not count', !t.seats[0].quests.done.length);
  Q.slain(t, 0, 'dust-devil', D.raw.places.routes.find((r) => r.between.includes('vale')).id);
  check('a monster slain on a road out of your town does', t.seats[0].quests.done.includes('beast-on-the-road'));
}

/* ------------------------------------------------------------ computer players, and two people */
{
  const t = table({ extra: [{ peopleId: 'human', name: 'Bot', place: 'vale', computer: true }, { peopleId: 'human', name: 'Bee', place: 'vale' }] });
  const dealt = D.raw.quests.quests.filter((q) => Q.playable(t, q));
  check('a computer player draws from a deck of its own', t.seats[1].quests.offers.length === 1 && t.quests.computer.length + 1 === dealt.filter((q) => q.goal.kind !== 'story').length && t.quests.people.length + 2 === dealt.length);
  check('...which holds no story quest', !t.quests.computer.some((id) => qOf(id).goal.kind === 'story'));
  const people = () => [...t.quests.people, ...[0, 2].flatMap((i) => [...t.seats[i].quests.offers.map((o) => o.id), ...t.seats[i].quests.held.map((h) => h.id), ...t.seats[i].quests.gone])].sort().join();
  const peopleBefore = people();
  for (let r = 0; r < 8 && t.phase === 'actions'; r++) { B.playDay(T, t, 1, null); passAll(t); }
  check('nothing a computer player does takes a card from the people\'s deck', people() === peopleBefore);
  const a = t.seats[0].quests.offers.map((o) => o.id), b = t.seats[2].quests.offers.map((o) => o.id);
  check('two people at one table share one deck: a card offered to one is offered to nobody else', !a.some((id) => b.includes(id)));
  t.seats[1].quests.offers = [{ id: 'the-long-way-home', how: 'notice', round: t.round }];
  check('a computer player never takes a story quest', !!Q.refusal(t, 1, 'the-long-way-home'));
}

/* ------------------------------------------------------------ the Odyssey as a story quest */
{
  const t = table({ questFirst: 'the-long-way-home', extra: [{ peopleId: 'human', name: 'Bot', place: 'vale', computer: true }] });
  check('a game may put a story quest on top of the deck', t.seats[0].quests.offers[0].id === 'the-long-way-home');
  quest(t, 0, 'accept', 'the-long-way-home');
  const v = Q.storyTable(t);
  check('accepting it sets the campaign out beside the town, not instead of it', !!(v && v.campaign) && !t.campaign);
  check('...on a table of one seat: yours, with the story\'s hero on it', v.seats.length === 1 && v.seats[0].hero.id === D.raw.campaigns.campaigns[0].cast.odysseus && t.seats[0].hero.id !== v.seats[0].hero.id);
  const story = (d, more = {}) => T.act(t, 0, { kind: 'story', do: d, ...more });
  const labour = [];
  let cards = 0;
  for (let guard = 0; guard < 400 && t.phase === 'actions'; guard++) {
    const ca = v.campaign;
    for (let k = 0; k < 6; k++) {
      let any = false;
      if (ca.ready && story('turn').ok) any = true;
      for (const d of ['roll', 'fight', 'choose', 'say']) if (story(d).ok) any = true;
      for (const f of Object.values(ca.figures)) if (f.seat == null && !f.out) for (const d of ['roll', 'fight', 'say']) if (story(d, { as: f.id }).ok) any = true;
      if (!any) break;
    }
    labour.push(t.seats[0].town.effort);
    B.playDay(T, t, 1, null);
    passAll(t);
  }
  cards = t.log.filter((l) => /^Event:|turns /.test(l.text)).length;
  const ca = v.campaign;
  check('the towns are not held still: the labour roll goes on every morning', labour.filter((e) => e > 0).length > 20);
  check('the story is played beside the game for all its rounds', t.phase === 'over' && ca.told.length >= 5, `${ca.told.length} chapters in ${t.round} rounds`);
  check('a deed for every chapter finished (rules.json quests.story)', t.seats[0].hero.level > 0 || t.seats[0].hero.deeds > 0);
  check('the story never touches another seat', t.seats[1].hero.id !== ca.figures[Object.keys(ca.figures)[0]].hero.id && !t.seats[1].hero.party);
}

/* ------------------------------------------------------------ replayed from its moves */
{
  const g = { seed: 77, name: 'Ada', people: 'human', place: 'vale', dayMinutes: 0, bots: [{ name: 'Bo', people: 'human', place: 'vale' }], heroes: true, quests: true, moves: [] };
  const t = W.replay(g);
  const rec = (s) => (a) => g.moves.push({ s, a });
  for (let r = 0; r < 6 && t.phase === 'actions'; r++) {
    for (const o of t.seats[0].quests.offers.slice()) { const a = { kind: 'quest', do: 'accept', id: o.id }; if (T.act(t, 0, a).ok) g.moves.push({ a }); }
    B.playDay(T, t, 1, rec(1));
    if (!t.seats[0].done) { T.act(t, 0, { kind: 'pass' }); g.moves.push({ a: { kind: 'pass' } }); }
  }
  const again = W.replay(g);
  check('a game kept as its seed and moves replays to the same quests', JSON.stringify(t.seats.map((s) => s.quests)) === JSON.stringify(again.seats.map((s) => s.quests)) && JSON.stringify(t.quests.people) === JSON.stringify(again.quests.people));
  check('a kept game marks its computer players for the quest deck', !t.seats[0].computer && t.seats[1].computer);
}

console.log(failed ? `\n${failed} check(s) failed` : '\nall quest checks pass');
process.exit(failed ? 1 : 0);
