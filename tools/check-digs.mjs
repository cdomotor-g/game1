#!/usr/bin/env node
/**
 * Dig and discover (P-105) and a resident's start (P-109), checked without a
 * browser: a dig takes the next layer and never a lower one first, three a day,
 * bedrock stops it, what a spot holds is the seed's and replays the same, a
 * spot dug by one seat is dug for all, handing finds in pays the printed coin
 * and standing (to a resident's purse, or to the chest and as renown); a
 * resident's town starts established and is run by the council (the computer
 * players' strategy) without starving, a resident cannot stand for mayor short
 * of the mark, and how many days of digging the mark takes is measured.
 *
 *   node tools/check-digs.mjs
 */
import { readFileSync } from 'node:fs';
import { loadTwin } from './lib/twin.mjs';

const { T, D, E, B, G, Digs, Residency } = loadTwin();
const DG = D.raw.digs, RS = D.raw.residency;
let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const place = D.raw.places.places[0].id;

{ // the data hangs together
  const ids = new Set(DG.finds.map((f) => f.id));
  const named = DG.layers.flatMap((L) => L.finds.map(([id]) => id));
  check('every find a layer names is in the finds list', named.every((id) => ids.has(id)), named.filter((id) => !ids.has(id)).join(', '));
  check('every find is in some layer', DG.finds.every((f) => named.includes(f.id)));
  check('layers are deeper as they go down', DG.layers.every((L, k) => !k || L.depthM > DG.layers[k - 1].depthM));
  check('every find prints whole coin and standing', DG.finds.every((f) => Number.isInteger(f.coin) && f.coin >= 0 && Number.isInteger(f.standing) && f.standing >= 0));
  /* read off docs/js/table.js's own act switch, so a renamed move fails here and not on the page */
  const known = new Set([...readFileSync(new URL('../docs/js/table.js', import.meta.url), 'utf8').matchAll(/case '([a-z-]+)':/g)].map((m) => m[1]));
  check('the allowed resident moves are moves the table knows', RS.council.allowed.every((k) => known.has(k)), RS.council.allowed.filter((k) => !known.has(k)).join(', '));
}

{ // digging
  const t = T.newTable({ seed: 11, seats: [{ peopleId: 'human', name: 'Ada', place }, { peopleId: 'human', name: 'Bo', place }] });
  const d = Digs.depths(t, place);
  check(`${DG.spotsPerPlace} spots at a place, none dug`, d.length === DG.spotsPerPlace && d.every((x) => x === 0));
  let r = T.act(t, 0, { kind: 'dig', spot: 0 });
  check('a dig takes the top layer', r.ok && d[0] === 1, r.lines.join(' '));
  check('a spot dug by one is dug for all', Digs.spots(t, 1)[0].depth === 1 && Digs.spots(t, 1)[0].next.id === DG.layers[1].id);
  T.act(t, 0, { kind: 'dig', spot: 0 }); T.act(t, 0, { kind: 'dig', spot: 0 });
  r = T.act(t, 0, { kind: 'dig', spot: 0 });
  check(`no more than ${DG.digsPerDay} digs a day`, !r.ok && d[0] === DG.digsPerDay, r.lines.join(' '));
  check('no such spot is refused', !T.act(t, 1, { kind: 'dig', spot: 99 }).ok);
  /* the same game replays to the same finds */
  const u = T.newTable({ seed: 11, seats: [{ peopleId: 'human', name: 'Ada', place }, { peopleId: 'human', name: 'Bo', place }] });
  for (let k = 0; k < 3; k++) T.act(u, 0, { kind: 'dig', spot: 0 });
  check('a spot holds the same finds in a replay', JSON.stringify(t.seats[0].dig.finds) === JSON.stringify(u.seats[0].dig.finds));
  const a1 = T.newTable({ seed: 11, seats: [{ peopleId: 'human', name: 'Ada', place }] }), a2 = T.newTable({ seed: 11, seats: [{ peopleId: 'human', name: 'Ada', place }] });
  T.act(a1, 0, { kind: 'dig', spot: 2 });
  check('a dig moves none of the table\'s dice', a1.rng() === a2.rng());
  /* bedrock */
  d[3] = DG.layers.length;
  check('bedrock stops a dig', !T.act(t, 1, { kind: 'dig', spot: 3 }).ok);
  /* handing in, as a town's owner */
  const tw = t.seats[0].town, c0 = tw.coin, p0 = E.score(tw).total, finds = t.seats[0].dig.finds.slice();
  const coin = finds.reduce((n, x) => n + Digs.findDef(x.id).coin, 0), st = finds.reduce((n, x) => n + Digs.findDef(x.id).standing, 0);
  r = T.act(t, 0, { kind: 'hand-in' });
  if (finds.length) check('an owner\'s finds pay the chest and score renown', r.ok && tw.coin === c0 + coin && E.score(tw).total === p0 + st * DG.pointsPerStanding && t.seats[0].dig.standing === st, r.lines.join(' '));
  else check('nothing to hand in is refused', !r.ok);
}

{ // the finds, across many spots: what a day's digging is worth
  let digs = 0, standing = 0, coin = 0, found = 0;
  for (let seed = 1; seed <= 200; seed++) for (let spot = 0; spot < DG.spotsPerPlace; spot++) for (let L = 0; L < DG.layers.length; L++) {
    const f = Digs.findDef(Digs.findAt({ seed }, place, spot, L)); digs++; standing += f.standing; coin += f.coin; if (f.id !== 'soil') found++;
  }
  const perDay = (standing / digs) * DG.digsPerDay, days = RS.mayor.standing / perDay;
  console.log(`     a dig finds something ${Math.round((100 * found) / digs)}% of the time, ${(standing / digs).toFixed(2)} standing and ${(coin / digs).toFixed(2)} coin on average`);
  console.log(`     so ${RS.mayor.standing} standing for mayor is about ${days.toFixed(1)} days of digging, if a resident digs nothing but the next layer`);
  check('the mayoralty takes between 3 and 12 days of digging', days >= 3 && days <= 12, `${days.toFixed(1)} days`);
}

{ // a resident's start, played to the end with the council running the town
  const g = { seed: 21, name: 'You', people: 'human', place, dayMinutes: 0, resident: true, bots: [], moves: [] };
  const t = G.replay(g), s = t.seats[0], tw = s.town;
  check('a resident seat is a resident, not the mayor', !!s.resident && s.mayor === false && Residency.councilRuns(t, 0));
  const free = T.freeTown(RS.established, !!(tw.waters && tw.waters.length)).buildings.map((b) => b.id).filter((id) => id !== 'town-hall');
  check('the town starts established, with a free town\'s buildings', free.every((id) => tw.buildings.some((b) => b.id === id)), tw.buildings.map((b) => b.id).join(', '));
  check('nobody scored the buildings already standing', E.score(tw).total === 0);
  check(`the resident has a purse of ${RS.purse}`, s.resident.purse === RS.purse);
  check('a resident cannot stand for mayor short of the mark', !T.act(t, 0, { kind: 'mayor' }).ok);
  const rec = (a) => g.moves.push({ s: 0, a });
  let mayorDay = null, hungry = 0;
  for (let day = 0; day < 40 && t.phase === 'actions'; day++) {
    if (!s.mayor) {
      /* the resident's day: dig the shallowest spot three times, hand in, stand for mayor if the mark is reached */
      for (let k = 0; k < DG.digsPerDay; k++) {
        const sp = Digs.spots(t, 0).filter((x) => !x.bedrock).sort((a, b) => a.depth - b.depth)[0];
        if (!sp) break;
        const a = { kind: 'dig', spot: sp.spot }; if (T.act(t, 0, a).ok) rec(a);
      }
      if (s.dig && s.dig.finds.length) { const a = { kind: 'hand-in' }; if (T.act(t, 0, a).ok) rec(a); }
      if (!Residency.whyNot(t, 0)) { const a = { kind: 'mayor' }; if (T.act(t, 0, a).ok) { rec(a); mayorDay = t.round; } }
    }
    /* the council (or, once mayor, a player playing the same strategy) plays the town's day and passes */
    B.playDay(T, t, 0, rec, { computer: () => true });
    hungry += tw.log.filter((l) => l.round === t.round - 1 && /starv|hungry|went hungry/i.test(l.text)).length;
  }
  check('the game reaches its end with the council running the town', t.phase === 'over', `phase ${t.phase}, round ${t.round}`);
  check('the resident becomes mayor during the game', mayorDay !== null, mayorDay ? `round ${mayorDay}` : 'never');
  check('the mayor\'s purse went into the chest', s.mayor && s.resident.purse === 0);
  check('the council kept the town fed most nights', hungry <= 4, `${hungry} hungry nights`);
  const again = G.replay({ ...g, moves: g.moves.slice() });
  check('the resident\'s game replays to the same end', again.seats[0].mayor === s.mayor && E.score(again.seats[0].town).total === E.score(tw).total && JSON.stringify(again.digs) === JSON.stringify(t.digs), `${E.score(tw).total} points`);
  console.log(`     the town ended on ${E.score(tw).total} points, ${tw.buildings.length} buildings`);
}

{ // a game kept before residents replays as it was
  const g = { seed: 21, name: 'You', people: 'human', place, dayMinutes: 0, bots: [], moves: [] };
  const t = G.replay(g);
  check('a game without a resident has none', !t.seats[0].resident && !Residency.councilRuns(t, 0));
}

console.log(failed ? `\n${failed} check(s) failed` : '\nall dig and resident checks passed');
process.exit(failed ? 1 : 0);
