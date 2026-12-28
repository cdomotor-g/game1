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
 *   - a card that shuts a monster in a cave (P-122): who may hold it, where the tile
 *     goes, nobody else let in, nobody met on the road, losing and trying again,
 *     winning, giving up, and a game kept from before it untouched
 *   - the Minotaur at home in the Labyrinth (P-125): looking, fighting, running,
 *     falling, slain once for everybody, his card paid or gone, and the cave where there is no gate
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
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/hero.js', 'docs/js/battle.js', 'docs/js/arcana.js', 'docs/js/atlas.js', 'docs/js/voyage.js', 'docs/js/campaign.js', 'docs/js/quests.js', 'docs/js/bots.js', 'docs/js/worldgame.js', 'docs/js/unknownground.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { GameData: D, Table: T, Quests: Q, Bots: B, WorldGame: W, Heroes, TableEvents: TE, UnknownGround: UG } = shim;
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

/* ------------------------------------------------------------ a monster shut in a cave (Law 15.1, P-122): The Bull in the Hill */
{
  const BULL = 'the-bull-in-the-hill', card = qOf(BULL), HILLS = ['H', 'M'];
  const bull = D.raw.monsters.monsters.find((m) => m.id === 'minotaur');
  const hero = (t, i, a) => T.act(t, i, { kind: 'hero', ...a });
  const said = (t, i) => t.seats[i].town.log.map((l) => l.text).join('\n');
  const day = (t) => passAll(t);
  /* a table set with the card, its seat 0 at level 4 and holding it */
  const bullTable = (o = {}) => {
    const t = table({ caveQuests: true, ...o }), s = t.seats[0];
    s.hero.level = 4; s.quests.held = [];
    t.quests.people = t.quests.people.filter((id) => id !== BULL);
    for (const x of t.seats) x.quests.offers = x.quests.offers.filter((q) => q.id !== BULL);
    s.quests.offers = [{ id: BULL, how: 'notice', round: t.round }];
    return t;
  };
  const armed = (h, x = {}) => { h.kit = [{ id: 'lantern', wear: null, uses: null }, { id: 'dagger', wear: null, uses: null }]; Object.assign(h, x); };
  /* onto the cave's hex by the hero's own moves, a day at a time, stopping short on it; whatever the road turns up on the way is put aside */
  const walkTo = (t, i, hex) => {
    const s = t.seats[i], h = s.hero, r = D.raw.places.routes.find((x) => x.between.includes(s.place)), far = r.between.find((x) => x !== s.place);
    for (let k = 0; k < 12 && !(h.road && h.road.hex === hex); k++) {
      if (h.walked === t.round) { day(t); continue; }
      const n = Heroes.legPlan(t, i, { to: far }).steps.findIndex((x) => x.hex === hex) + 1;
      hero(t, i, h.road ? { do: 'walk', hexes: n || undefined } : { do: 'go', to: far, hexes: n || undefined });
      if (h.battle) { t.lairs = (t.lairs || []).filter((l) => l.id !== h.battle.lair); h.battle = null; }
      h.health = h.box.health; h.fallen = false;
    }
    return !!(h.road && h.road.hex === hex);
  };

  check('the card pays 120 coin and 2,000 points at level 4, and names the Minotaur', card.minLevel === 4 && card.reward.coin === 120 && card.reward.vp === 2000 && card.goal.monster === 'minotaur' && !!bull && bull.unique);

  /* he turned up in this seat's log, other than by name on the quest card itself */
  const fell = (x) => x.town.log.some((l) => /Minotaur/.test(l.text) && !/QST-21/.test(l.text));

  /* who is dealt it */
  const plain = table(), set = table({ caveQuests: true });
  check('a table set with it deals the card', [...set.quests.people, ...set.seats[0].quests.offers.map((o) => o.id)].includes(BULL));
  check('...and one kept from before does not, and deals the deck it always had', ![...plain.quests.people, ...plain.quests.computer].includes(BULL) && !plain.gaps.some((g) => /QST-21/.test(g.text || '')));
  const wants = (place) => D.raw.places.routes.filter((r) => r.between.includes(place)).some((r) => r.ground.some((c) => HILLS.includes(c)));
  const towns = [...new Set(D.raw.places.routes.flatMap((r) => r.between))];
  const dealtAt = (place) => { const t = T.newTable({ seed: 3, heroes: true, quests: true, caveQuests: true, seats: [{ peopleId: 'human', name: 'Ada', place }] }); return [...t.quests.people, ...t.seats[0].quests.offers.map((o) => o.id)].includes(BULL); };
  check('every town with hills or a mountain on its road is dealt it, and no other', towns.every((p) => dealtAt(p) === wants(p)), `${towns.filter(wants).length} of ${towns.length} towns`);
  {
    const flat = towns.find((p) => !wants(p));
    const t = T.newTable({ seed: 3, heroes: true, quests: true, caveQuests: true, seats: [{ peopleId: 'human', name: 'Ada', place: 'vale' }, { peopleId: 'human', name: 'Bee', place: flat }] });
    let got = false;
    for (let k = 0; k < 40; k++) { t.seats[1].quests.offers = []; Q.omen(t, 1); got = got || t.seats[1].quests.offers.some((o) => o.id === BULL); t.quests.people.push(...t.seats[1].quests.offers.map((o) => o.id)); }
    check('at a shared table, the town with no hills never draws it, and may not accept it', !got && (t.seats[1].quests.offers = [{ id: BULL, how: 'omen', round: 1 }], t.seats[1].hero.level = 4, !!Q.refusal(t, 1, BULL)), flat);
  }
  {
    const t = bullTable({ extra: [{ peopleId: 'human', name: 'Bot', place: 'vale', computer: true }] });
    check('a computer player is never dealt it, and never takes it', !t.quests.computer.includes(BULL) && (t.seats[1].quests.offers = [{ id: BULL, how: 'omen', round: 1 }], t.seats[1].hero.level = 4, !!Q.refusal(t, 1, BULL)));
    t.seats[0].hero.level = 3;
    check('a hero below level 4 may not accept it', /level 4/.test(Q.refusal(t, 0, BULL) || '') && !quest(t, 0, 'accept', BULL).ok && !(t.finds || []).length);
    const h = t.seats[0].hero; t.seats[0].hero = null;
    check('nor may a town with no hero', /no hero/.test(Q.refusal(t, 0, BULL) || '') && !quest(t, 0, 'accept', BULL).ok && !(t.finds || []).length);
    t.seats[0].hero = h;
  }

  /* the cave */
  const t = bullTable({ extra: [{ peopleId: 'human', name: 'Bee', place: 'vale' }] }), s = t.seats[0], h = s.hero, bee = t.seats[1];
  const road = D.raw.places.routes.find((r) => r.between.includes('vale')), far = road.ground.map((c, k) => (HILLS.includes(c) ? k : -1)).filter((k) => k >= 0).pop();
  check('accepted at level 4', quest(t, 0, 'accept', BULL).ok && s.quests.held.some((q) => q.id === BULL));
  const cave = () => (t.finds || []).find((f) => f.kind === 'cave' && f.route === road.id && f.hex === far);
  check('...it puts a cave tile on the furthest hills hex of the road out of town', !!cave() && cave().quest === BULL && cave().holder === 0 && t.finds.length === 1, `hex ${far + 1}`);
  check('...and its progress says where', new RegExp(`hex ${far + 1} of the road`).test(Q.view(t, 0).held.find((q) => q.id === BULL).progress));
  const seen = (seat) => UG.road(t, seat, road.id, 'vale').find((x) => x.hex === far).finds.length;
  check('the holder sees the cave on the road before walking there, and nobody else does', seen(0) === 1 && seen(1) === 0);
  check('the Minotaur is not on the road: no lair until somebody goes in', !(t.lairs || []).some((l) => l.monster === 'minotaur'));

  /* nobody else */
  armed(h, { answer: 'flee' }); armed(bee.hero); bee.hero.level = 9;
  check('another player\'s hero walks to the hex', walkTo(t, 1, far));
  const inBefore = bee.hero.kit.length;
  check('...and may not go in while the card is held', !hero(t, 1, { do: 'cave' }).ok && !bee.hero.battle && bee.hero.caved !== t.round && bee.hero.kit.length === inBefore && /nobody else may go in/.test(said(t, 1)));
  check('no light, no way in (Law 11.2.7)', walkTo(t, 0, far) && (h.kit = [], !hero(t, 0, { do: 'cave' }).ok));

  /* in, and losing */
  armed(h, { health: h.box.health, strength: 1, armour: 0 });
  check('the holder goes in with a lantern and meets the Minotaur, no card drawn, even one who would rather run', hero(t, 0, { do: 'cave' }).ok && /No card is drawn/.test(said(t, 0)) && ((h.battle && h.battle.monster === 'minotaur') || h.health <= 0));
  let fought = !!h.battle;
  if (h.battle) {
    check('the card cannot be given up in the middle of the fight', !quest(t, 0, 'abandon', BULL).ok && s.quests.held.some((q) => q.id === BULL));
    check('...nor is he seen from the road by anybody else', !UG.road(t, 1, road.id, 'vale').some((x) => x.lair));
  }
  h.health = 1; h.strength = 0; h.kit = h.kit.filter((k) => k.id === 'dagger' || k.id === 'lantern');
  for (let k = 0; k < 12 && !h.fallen; k++) { if (h.battle) { h.health = Math.min(h.health, 1); h.strength = 0; hero(t, 0, { do: 'fight' }); } day(t); }
  check('a hero who loses falls, is carried to a settlement and keeps only a dagger (Law 14.3.1)', fought && h.fallen && !h.road && h.kit.every((k) => k.id === 'dagger'), h.at);
  check('...the card is still held, the cave still theirs', s.quests.held.some((q) => q.id === BULL) && cave().holder === 0);
  check('...and he has not come out after them', !(t.lairs || []).some((l) => l.monster === 'minotaur'));
  let days = 0;
  while (h.fallen && days < 20) { day(t); days++; }
  check('...somebody tends the hero, who is up again in a few days (R-112)', !h.fallen && days <= 6 && !h.tended, `${days} days`);

  /* the hex itself is ordinary ground: a hundred legs end there, by heroes and by traders, and none meets him */
  {
    let met = 0, legs = 0;
    for (let k = 0; k < 150; k++) {
      const v = bullTable({ seed: 1000 + k, extra: [{ peopleId: 'human', name: 'Bee', place: 'vale' }] });
      quest(v, 0, 'accept', BULL);
      const b = v.seats[1];
      armed(b.hero); b.hero.road = { route: road.id, from: 'vale', to: 'harbour', order: road.ground.map((_, q) => q), next: far, hex: far - 1 }; b.hero.at = null; b.hero.walked = 0; b.hero.pace = 9;
      hero(v, 1, { do: 'walk', hexes: 1 });
      if (b.hero.road && b.hero.road.hex === far) legs++;
      if ((b.hero.battle && b.hero.battle.monster === 'minotaur') || fell(b)) met++;
      const tr = { route: road.id, mode: 'cart', at: null, from: 'vale', to: 'harbour', pack: { stock: { grain: 2 }, coin: 5 } };
      for (let q = 0; q < 4; q++) TE.discover(v, 1, tr, far);
      if (fell(b)) met++;
    }
    check('a leg that ends on the cave\'s hex, a hero\'s or a trader\'s, never meets him', legs > 100 && met === 0, `${legs} heroes' legs, 600 traders' rolls`);
  }
  {
    let met = 0, rolls = 0;
    for (const id of ['hills', 'mountain']) for (let k = 0; k < 400; k++) {
      const v = table({ seed: 5000 + k }), b = v.seats[0];
      b.hero.road = { route: road.id, from: 'vale', to: 'harbour', order: road.ground.map((_, q) => q), next: far, hex: far - 1 }; b.hero.at = null;
      hero(v, 0, { do: 'walk', hexes: 1 }); rolls++;
      if (fell(b)) met++;
      if (id === 'mountain') break;
    }
    check('a new hero in the hills never stumbles into him, card or no card (Law 11.2.5)', met === 0, `${rolls} heroes`);
  }

  /* and trying again, and winning */
  h.health = h.box.health; h.owed = []; h.at = 'vale'; h.road = null; h.walked = 0;
  armed(h, { armour: 0 });
  const sum = () => Object.values(s.town.points).reduce((a, b) => a + b, 0), back = walkTo(t, 0, far);
  s.quests.offers = [];
  const coin0 = s.town.coin, pts0 = sum(), level0 = h.level, deeds0 = h.deeds;
  check('the hero may go back and try again', back && (armed(h, { health: h.box.health, strength: bull.armour + 1 }), hero(t, 0, { do: 'cave' }).ok) && /Minotaur/.test(said(t, 0)));
  check('...and he is whole again: 12 health, less only what this visit has cost him', !!h.battle && h.battle.healthBox === bull.health && h.battle.exchanges === 1);
  /* the last blow, struck the same day so that nothing but the card moves the town's purse */
  h.battle.last = null; h.strength = 99; h.health = h.box.health;
  hero(t, 0, { do: 'fight' });
  const deedPts = D.raw.score.points.find((p) => p.id === 'deed').scores;
  check('slain: the card is done, once', s.quests.done.filter((id) => id === BULL).length === 1 && !s.quests.held.some((q) => q.id === BULL));
  check('...it pays its 120 coin', s.town.coin - coin0 === 120, `${s.town.coin - coin0} coin`);
  check('...its 2,000 points and 5 deeds, beside the bounty on him', sum() - pts0 === 2000 + 5 * deedPts + h.fought.bounty && h.fought.bounty >= 1900 && (h.level > level0 || h.deeds === deeds0 + 5), `${sum() - pts0} points in all, level ${level0} to ${h.level}`);
  check('...and the cave is an ordinary one, open to anybody', !!cave() && !cave().quest && !(t.lairs || []).some((l) => l.monster === 'minotaur'));

  /* giving up */
  {
    const v = bullTable({ extra: [{ peopleId: 'human', name: 'Bee', place: 'vale' }] });
    quest(v, 0, 'accept', BULL);
    check('given up before going in: free, and the card leaves the game', quest(v, 0, 'abandon', BULL).ok && v.seats[0].quests.gone.includes(BULL) && !v.quests.people.includes(BULL) && !v.seats.some((x) => x.quests.offers.some((o) => o.id === BULL)));
    check('...and the cave tile stays, an ordinary cave', v.finds.length === 1 && !v.finds[0].quest);
  }
  {
    const v = bullTable();
    v.finds = [{ kind: 'cave', route: road.id, hex: far, round: 1, seat: 0, by: 'Ada', spent: false }];
    quest(v, 0, 'accept', BULL);
    check('a cave tile already on that hex is the one used', v.finds.length === 1 && v.finds[0].quest === BULL);
  }
  /* kept as seed and moves */
  {
    const g = { seed: 77, name: 'Ada', people: 'human', place: 'vale', dayMinutes: 0, bots: [], heroes: true, quests: true, caveQuests: true, questFirst: BULL, moves: [{ a: { kind: 'quest', do: 'accept', id: BULL } }, { a: { kind: 'pass' } }] };
    const a = W.replay(g), b = W.replay({ ...g, caveQuests: undefined, questFirst: undefined, moves: [] });
    check('a game kept with it replays with it, and one kept without it without', a.caveQuests && a.quests.people.concat(a.seats[0].quests.offers.map((o) => o.id)).includes(BULL) && !b.quests.people.includes(BULL));
  }
}

/* ------------------------------------------------------------ the Minotaur at home (P-125): the same card in a game with the Labyrinth */
{
  const BULL = 'the-bull-in-the-hill', M = D.raw.labyrinth.minotaur, bull = D.raw.monsters.monsters.find((m) => m.id === M.monster);
  const home = (o = {}) => table({ castle: true, labyrinth: true, caveQuests: true, minotaur: true, ...o });
  const enter = (t, i = 0) => T.act(t, i, { kind: 'hero', do: 'maze' }), hero = (t, i, a) => T.act(t, i, { kind: 'hero', ...a });
  const at = (t, i = 0) => Heroes.mazeView(t, i), said = (t, i = 0) => t.seats[i].town.log.map((l) => l.text).join('\n');
  const give = (t, i, how) => { const s = t.seats[i]; t.quests.people = t.quests.people.filter((id) => id !== BULL); for (const x of t.seats) { x.quests.offers = x.quests.offers.filter((q) => q.id !== BULL); } s.quests.held = []; s.hero.level = Math.max(4, s.hero.level); s.quests.offers = [{ id: BULL, how: 'notice', round: t.round }]; return how === 'held' ? quest(t, i, 'accept', BULL) : null; };
  const bare = (h, x = {}) => { h.kit = []; h.health = h.box.health; h.fallen = false; Object.assign(h, x); };
  const kill = (t, i = 0) => { const h = t.seats[i].hero; bare(h, { strength: 99 }); if (!h.battle) enter(t, i); for (let k = 0; k < 4 && h.battle; k++) { h.health = h.box.health; h.battle.last = null; hero(t, i, { do: 'fight' }); } return !h.battle && !!t.minotaurSlain; };
  const sum = (t, i) => Object.values(t.seats[i].town.points).reduce((a, b) => a + b, 0), purse = (t, i) => t.seats[i].town.coin;
  const bee = { peopleId: 'human', name: 'Bee', place: 'vale' }, bot = { peopleId: 'human', name: 'Bot', place: 'vale', computer: true };

  /* the switch, and who has the gate */
  check('a table set without him has nobody in the chamber, and no such move', at(table({ labyrinth: true, caveQuests: true })) === null && !enter(table({ labyrinth: true, caveQuests: true })).ok);
  check('nor has one without the Labyrinth, whatever else it says', !table({ caveQuests: true, minotaur: true }).minotaur);
  check('a town whose gate finds no room has no way in, and keeps the cave (15.1.7B)', at(T.newTable({ seed: 3, heroes: true, quests: true, castle: true, labyrinth: true, caveQuests: true, minotaur: true, seats: [{ peopleId: 'human', name: 'Ada', place: 'harbour' }] })) === null);
  {
    const t = T.newTable({ seed: 3, heroes: true, quests: true, castle: true, labyrinth: true, caveQuests: true, minotaur: true, seats: [{ peopleId: 'human', name: 'Ada', place: 'nafpaktos' }, ...[1, 2].map((k) => ({ peopleId: 'human', name: `B${k}`, place: 'nafpaktos', computer: true }))] });
    give(t, 0, 'held');
    check('...whose card still digs one', !Heroes.gateAt(t, 0) && Q.view(t, 0).held[0].cave && !Q.view(t, 0).held[0].maze && (t.finds || []).length === 1 && t.finds[0].quest === BULL);
  }

  /* looking is free */
  {
    const t = home({ extra: [bee] }), before = JSON.stringify(t), v = at(t);
    check('he is there on the first day, and looking changes nothing', v.state === 'ready' && v.monster.id === 'minotaur' && JSON.stringify(t) === before, v.choice);
    const h = t.seats[0].hero, g = h.kit.reduce((n, k) => { const it = D.byId.item.get(k.id); return n + (it.battle || 0) + (it.armour || 0); }, 0);
    check('the choice prints both sides before the dice', v.choice.includes(`Strength ${bull.strength}, armour ${bull.armour}, health ${bull.health}`) && v.choice.includes(`he has ${bull.strength + bull.armour},`) && v.choice.includes(`has ${h.strength + g}.`) && !/[{}]/.test(v.choice));
    h.at = null; h.road = { route: 'x' }; check('a hero away from home may only look', at(t).state === 'away' && !enter(t).ok && !h.battle); h.road = null; h.at = 'vale';
    h.fallen = true; check('nor may one who is down', at(t).state === 'down' && !enter(t).ok); h.fallen = false;
    t.campaign = {}; check('nor one in a story', at(t).state === 'story'); delete t.campaign;
    check('he is no lair on any road', !(t.lairs || []).length);
  }

  /* the fight, any level, no card, no light */
  {
    const t = home({ extra: [bee] }), h = t.seats[0].hero, r = (bare(h, { strength: bull.armour + 1 }), enter(t));
    check('any hero at home may fight him: level 0, no card, no torch, the first exchange today', r.ok && h.level === 0 && !!h.battle && h.battle.exchanges === 1 && h.battle.site.kind === 'maze' && !(t.lairs || []).length);
    check('...one round a day', !hero(t, 0, { do: 'fight' }).ok && at(t).state === 'ongoing');
    check('...and nobody else goes in with them', at(t, 1).state === 'other' && at(t, 1).line.includes(h.name) && !enter(t, 1).ok && !t.seats[1].hero.battle);
    h.box.pace = 4; const slow = hero(t, 0, { do: 'flee' }).ok, still = !!h.battle; h.box.pace = 5; h.battle.health = 3;
    check('pace 4 cannot run, pace 5 can', !slow && still && hero(t, 0, { do: 'flee' }).ok && !h.battle && h.fought.how === 'fled' && h.at === 'vale' && !h.road);
    check('...he does not follow, and once a day is all', !(t.lairs || []).length && at(t).state === 'done' && !enter(t).ok);
    passAll(t); bare(h, { strength: bull.armour + 1 });
    check('...tomorrow he is whole again', enter(t).ok && h.battle && h.battle.healthBox === bull.health && h.battle.health > 3);
    h.strength = 0; for (let k = 0; k < 12 && !h.fallen; k++) { if (h.battle) { h.health = 1; hero(t, 0, { do: 'fight' }); } passAll(t); }
    check('a hero who falls is at home, with only a dagger', h.fallen && h.at === 'vale' && h.kit.every((k) => k.id === 'dagger') && !t.minotaurSlain);
    const coin = purse(t, 0), was = h.health; let days = 0; passAll(t); const up = h.health - was;
    while (h.fallen && days < 20) { passAll(t); days++; }
    check('...nursed for nothing, 2 health a round, and may try again', up === R.rest.medicalAid.physicianPerRound && !h.fallen && days < 8 && at(t).state === 'ready' && !/paid.*care/i.test(said(t)), `${days + 1} days, ${purse(t, 0) - coin} coin`);
  }

  /* winning, once for everybody */
  {
    const t = home({ extra: [bee] }); give(t, 0); t.seats[0].quests.offers = [];
    const pts = sum(t, 0), coin = purse(t, 0);
    check('slain without the card: his bounty and no more', kill(t) && sum(t, 0) - pts === t.seats[0].hero.fought.bounty && t.seats[0].hero.fought.bounty === 1900 + D.raw.score.monster.perWound * t.seats[0].hero.fought.wounds && purse(t, 0) === coin, `${sum(t, 0) - pts} points`);
    check('...he is gone for the rest of the game, for everybody', at(t).state === 'after' && at(t, 1).state === 'after' && !enter(t).ok && !enter(t, 1).ok);
    const h = t.seats[0].hero, d0 = h.deeds + h.level * 100; give(t, 0, 'held');
    check('the card pays his slayer the moment it is taken', t.seats[0].quests.done.includes(BULL) && purse(t, 0) - coin === 120 && h.deeds + h.level * 100 !== d0);
  }
  {
    const t = home({ extra: [bee] }); give(t, 0, 'held');
    const c = Q.view(t, 0).held[0];
    check('the card puts no cave on the map, and says where he is', c && c.maze && !c.cave && !(t.finds || []).length && c.hook === M.quest.hook && c.task === M.quest.task && /round chamber of the Labyrinth/.test(c.progress));
    const pts = sum(t, 0), coin = purse(t, 0), deed = D.raw.score.points.find((p) => p.id === 'deed').scores;
    check('...and pays when its holder slays him: 120 coin, 2,000 points, 5 deeds', kill(t) && purse(t, 0) - coin === 120 && sum(t, 0) - pts === 2000 + 5 * deed + t.seats[0].hero.fought.bounty && t.seats[0].quests.done.filter((x) => x === BULL).length === 1);
  }
  {
    const t = home({ extra: [bee] }); give(t, 0, 'held');
    check('holding it keeps nobody else out', kill(t, 1) && t.minotaurSlain.seat === 1);
    check('...and another player\'s kill takes it out of the game, with another card drawn', !t.seats[0].quests.held.length && t.seats[0].quests.gone.includes(BULL) && t.seats[0].quests.offers.length === 1 && t.seats[0].quests.offers[0].id !== BULL && !t.seats[1].quests.done.includes(BULL));
    let got = false; for (let k = 0; k < 40; k++) { t.seats[0].quests.offers = []; Q.omen(t, 0); const o = t.seats[0].quests.offers[0]; got = got || (o && o.id === BULL); if (o) t.quests.people.push(o.id); }
    check('...nor is it ever dealt to them again', !got);
  }
  {
    const t = home(); give(t, 0, 'held');
    check('given up, it leaves the game and he stays', quest(t, 0, 'abandon', BULL).ok && at(t).state === 'ready');
    const v = home({ extra: [bot] });
    check('a computer player never goes in, and is never dealt it', !enter(v, 1).ok && !v.quests.computer.includes(BULL) && (v.seats[1].quests.offers = [{ id: BULL, how: 'omen', round: 1 }], v.seats[1].hero.level = 4, !!Q.refusal(v, 1, BULL)));
  }

  /* kept as seed and moves */
  {
    const g = { seed: 77, name: 'Ada', people: 'human', place: 'vale', dayMinutes: 0, bots: [], heroes: true, quests: true, castle: true, labyrinth: true, caveQuests: true, moves: [{ a: { kind: 'pass' } }] };
    const strip = (t) => JSON.stringify(t, (k, v) => (k === 'minotaur' ? undefined : v));
    const old = W.replay(g), a = W.replay({ ...g, minotaur: true, moves: [{ a: { kind: 'hero', do: 'maze' } }, { a: { kind: 'pass' } }] }), b = W.replay({ ...g, minotaur: true, moves: [{ a: { kind: 'hero', do: 'maze' } }, { a: { kind: 'pass' } }] });
    check('a game kept from before him is as it was: the cave card, and an empty chamber', !old.minotaur && Heroes.mazeView(old, 0) === null && Q.view(old, 0) && strip(old) === strip(W.replay(g)));
    check('a game kept with him replays to the same fight', a.minotaur && !!a.seats[0].hero.fought === !!b.seats[0].hero.fought && strip(a) === strip(b) && /round chamber/.test(a.seats[0].town.log.map((l) => l.text).join(' ') + JSON.stringify(a.log || '')));
  }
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
