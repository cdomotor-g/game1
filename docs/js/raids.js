/*
 * game1 raids - raiders who come to a town, with a day to get ready, played by the table
 * (P-130, PROPOSED: only at a table set with `raids: true`).
 * Everything it knows is in data/raids.json; docs/js/raidscene.js draws it.
 *
 * At a dawn the town is warned. That day is for getting ready. They come the next dawn and are met that
 * day, in the best of three waves: you see what they are about to do and choose what the town does about
 * it, then each side rolls one die and adds its strength. Nobody meets them by nightfall and the town does
 * its best alone. Losing is a setback: goods and coin lost, and one building damaged until it is repaired
 * (a repair site, the same as a storm leaves). A foe is data, so something other than raiders could come.
 *
 * A seat keeps `seat.raid`: { n, next, now: { foe, warned, due, done: {...}, waves: [...] } | null, last }.
 * Its dice are its own, numbered off the table's seed.
 *
 * Moves (through Table.act, kind `raid`):
 *   ready {what}        gate, watch, hide or call, on the day of the warning
 *   pay                 pay them to go away
 *   wave {answer}       meet the next wave, on the day they come
 *   leave               let the town do its best without you
 *
 * No DOM. Read by docs/js/table.js, docs/js/tableevents.js, the 3D page and tools/check-raids.mjs.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const E = global.Engine;
  const C = () => D.raw.raids;
  const on = (t) => !!(t && t.raids && C());
  const foeOf = (id) => C().foes.find((f) => f.id === id);
  const fill = (text, by) => String(text).replace(/\{(\w+)\}/g, (x, k) => (by[k] === undefined ? x : by[k]));
  const sym = () => D.raw.rules.currency.symbol;
  const say = (town, round, kind, text) => { town.log.push({ round, kind, text }); return kind !== 'bad'; };
  const purseOf = (seat) => (seat.resident && !seat.mayor ? { get: () => seat.resident.purse, add: (n) => { seat.resident.purse += n; } } : { get: () => seat.town.coin, add: (n) => { seat.town.coin += n; } });

  /** A number in [0, 1) that is the same every time for the same table, seat and words. */
  function chance(t, i, ...words) {
    let a = 2166136261 >>> 0;
    for (const ch of `${t.seed}|raid|${i}|${words.join('|')}`) { a ^= ch.charCodeAt(0); a = Math.imul(a, 16777619) >>> 0; }
    a = (a + 0x6d2b79f5) >>> 0;
    let x = Math.imul(a ^ (a >>> 15), 1 | a);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  }
  const between = (t, i, [lo, hi], ...words) => lo + Math.floor(chance(t, i, ...words) * (hi - lo + 1));

  function bag(t, i) {
    const s = t.seats[i];
    return (s.raid = s.raid || { n: 0, next: between(t, i, C().when.firstWarning, 'first'), now: null, last: null });
  }

  /* ------------------------------------------------------------ when they come */

  function warn(t, i) {
    const s = t.seats[i], r = bag(t, i), pool = C().foes.filter((f) => f.from <= r.n + 1), foe = pool[pool.length - 1];
    r.now = { foe: foe.id, warned: t.round, due: t.round + C().when.noticeDays, done: {}, waves: [] };
    return say(s.town, t.round, 'bad', `${foe.warn} They will be here in the morning: today is for getting ready.`);
  }

  /** Dawn: whoever nobody met is met by the town alone; whoever is due is at the gate; a town whose day it is is warned. */
  function dawn(t) {
    if (!on(t)) return;
    t.seats.forEach((s, i) => {
      const r = bag(t, i), w = C().words;
      if (r.now && t.round > r.now.due) alone(t, i);
      if (r.now && t.round === r.now.due) {
        if (s.computer) alone(t, i); else say(s.town, t.round, 'bad', fill(w.here, { foe: foeOf(r.now.foe).name.replace(/^the/, 'The') }));
      } else if (!r.now && t.round >= r.next && !s.quiet && !s.away) {
        warn(t, i);
        if (s.computer) prepare(t, i);
      }
    });
  }

  /** The raid event card (docs/js/tableevents.js): the warning comes that morning. */
  function early(t, i, card) {
    const s = t.seats[i], r = bag(t, i);
    if (r.now) return say(s.town, t.round, 'good', `${card.name}: you know. They are on their way already.`);
    const r0 = s.raid && s.raid.last;
    if (t.round < C().when.firstWarning[0] || (r0 && t.round - r0.round < C().when.restAfter)) return say(s.town, t.round, 'good', `${card.name}: ${C().words.tooSoon}`);
    warn(t, i);
    if (s.computer) prepare(t, i);
    return true;
  }

  /* ------------------------------------------------------------ how strong each side is */

  const friendsOf = (t, i) => (global.Townsfolk ? global.Townsfolk.friends(t, i) : []);
  const readyOf = (id) => C().ready.find((x) => x.id === id);

  /** What stands with the town for wave n: [{ id, name, add }], the answer left out. */
  function stands(t, i, n) {
    const s = t.seats[i], h = s.hero, T = C().town, r = bag(t, i).now, out = [{ id: 'town', name: 'The town', add: T.base }];
    if (h && h.health > 0 && !h.fallen && global.Heroes.home(t, i) && !h.battle) {
      const armed = h.kit.some((c) => (global.Heroes.itemOf(c.id) || {}).class === 'weapon');
      out.push({ id: 'hero', name: h.name, add: T.hero.add + (h.strength >= T.hero.strongAt ? T.hero.strongAdd : 0) + (armed ? T.hero.armedAdd : 0) });
    }
    for (const [id, add] of Object.entries(T.buildings)) if (E.ownedBuilding(s.town, id)) out.push({ id, name: D.name('building', id), add });
    if ((s.town.soldiers || []).some((x) => x.n > 0)) out.push({ id: 'soldiers', name: 'Your soldiers', add: T.soldiers.add });
    for (const x of C().ready) {
      if (!r || !r.done[x.id]) continue;
      if (x.friends) out.push({ id: x.id, name: 'Friends', add: r.done[x.id].length });
      else if (x.add && (x.wave === undefined || x.wave === n)) out.push({ id: x.id, name: x.name, add: x.add });
    }
    if (s.folk && s.folk.scouts && (r ? s.folk.scouts <= r.due : true) && !(s.folk.scouted)) out.push({ id: 'scouts', name: 'You watched their scouts', add: C().scouts.add });
    return out;
  }
  const total = (list) => list.reduce((n, x) => n + x.add, 0);

  /** What they try in wave n, and the three things the town could do about it. */
  function tryOf(t, i, n) {
    const r = bag(t, i), list = C().tries.slice(), order = [];
    for (let k = 0; k < C().waves.best; k++) order.push(list.splice(Math.floor(chance(t, i, 'try', r.n, k) * list.length), 1)[0]);
    const it = order[n], pool = C().answers.filter((a) => a.id !== it.answer), pick = [C().answers.find((a) => a.id === it.answer)];
    for (let k = 1; k < C().choices; k++) pick.push(pool.splice(Math.floor(chance(t, i, 'choice', r.n, n, k) * pool.length), 1)[0]);
    const at = Math.floor(chance(t, i, 'place', r.n, n) * pick.length);
    [pick[0], pick[at]] = [pick[at], pick[0]];
    return { it, answers: pick };
  }

  /* ------------------------------------------------------------ what a player sees */

  function why(t, i, x) {
    const s = t.seats[i], r = bag(t, i).now, W = C().words, c = x.cost || {};
    if (!r) return W.none;
    if (t.round >= r.due) return W.late;
    if (r.done[x.id]) return W.twice;
    if (x.friends && !friendsOf(t, i).length) return W.nobody;
    for (const [k, n] of Object.entries(c.goods || {})) if ((s.town.stock[k] || 0) < n) return `That takes ${n} ${D.name('commodity', k).toLowerCase()}, and the store has ${s.town.stock[k] || 0}.`;
    if (c.coin && purseOf(s).get() < c.coin) return `That takes ${c.coin}${sym()}, and you have ${purseOf(s).get()}${sym()}.`;
    if (c.hours && E.remainingEffort(s.town) < c.hours) return `That takes ${c.hours} hours of work, and the town has ${E.remainingEffort(s.town)} left today.`;
    return null;
  }
  const price = (t, i) => Math.max(C().payOff.least, Math.round(purseOf(t.seats[i]).get() * C().payOff.share));

  /** What seat i sees of raiders, changing nothing: null when there is nothing about them. */
  function view(t, i) {
    if (!on(t)) return null;
    const s = t.seats[i], r = bag(t, i);
    if (!r.now) return r.last ? { state: 'over', last: r.last } : null;
    const now = r.now, foe = foeOf(now.foe), n = now.waves.length, here = t.round >= now.due, strong = stands(t, i, n), tr = here ? tryOf(t, i, n) : null;
    return {
      state: here ? 'here' : 'warned', foe, n, wave: C().waveAt[n], waves: now.waves, last: r.last, hero: s.hero ? s.hero.name : null,
      stands: strong, yours: total(strong), theirs: foe.strength, first: total(stands(t, i, 0)),
      ready: C().ready.map((x) => ({ id: x.id, name: x.name, sign: x.sign, does: x.does, cost: x.cost, done: !!now.done[x.id], why: why(t, i, x), names: x.friends ? friendsOf(t, i).slice(0, x.friends).map((p) => global.Townsfolk.personOf(p).name) : null })),
      pay: { coin: price(t, i), can: purseOf(s).get() >= price(t, i), label: C().payOff.label },
      sees: tr ? tr.it.sees : null, trying: tr ? tr.it.id : null, answers: tr ? tr.answers : null, friends: Array.isArray(now.done.call) ? now.done.call : [],
      won: now.waves.filter((w) => w.held).length, lost: now.waves.filter((w) => !w.held).length,
    };
  }

  /* ------------------------------------------------------------ getting ready, and the fight */

  function doReady(t, i, x) {
    const s = t.seats[i], r = bag(t, i).now, c = x.cost || {};
    for (const [k, n] of Object.entries(c.goods || {})) E.take(s.town, k, n);
    if (c.coin) purseOf(s).add(-c.coin);
    if (c.hours) s.town.effortSpent += c.hours;
    const names = x.friends ? friendsOf(t, i).slice(0, x.friends) : null;
    r.done[x.id] = names || true;
    return say(s.town, t.round, 'good', fill(x.done, { names: names ? names.map((p) => global.Townsfolk.personOf(p).name).join(', ').replace(/, ([^,]*)$/, ' and $1') : '' }));
  }
  /** A computer's town does what it can afford, cheapest first. */
  function prepare(t, i) { for (const x of C().ready) if (!why(t, i, x)) doReady(t, i, x); }

  function wave(t, i, answer) {
    const s = t.seats[i], r = bag(t, i), now = r.now, foe = foeOf(now.foe), n = now.waves.length, { it } = tryOf(t, i, n);
    const faces = C().waves.die, right = answer === it.answer, strong = total(stands(t, i, n)) + (right ? C().town.answer.add : 0);
    const yours = 1 + Math.floor(chance(t, i, 'yours', r.n, n) * faces), theirs = 1 + Math.floor(chance(t, i, 'theirs', r.n, n) * faces);
    const held = yours + strong >= theirs + foe.strength;
    now.waves.push({ at: C().waveAt[n].id, tried: it.id, answer, right, yours, strong, theirs, foe: foe.strength, held });
    say(s.town, t.round, held ? 'good' : 'bad', `${C().waveAt[n].name}: ${yours} and ${strong} makes ${yours + strong}, against ${theirs} and ${foe.strength}, ${theirs + foe.strength}. ${held ? it.won : it.lost}`);
    const h = s.hero, there = h && stands(t, i, n).some((x) => x.id === 'hero');
    if (!held && there && h.health > 1) h.health = Math.max(1, h.health - C().lose.hurt);   // nobody falls in a raid
    const won = now.waves.filter((w) => w.held).length;
    if (won >= C().waves.win) return over(t, i, true);
    if (now.waves.length - won > C().waves.best - C().waves.win) return over(t, i, false);
    return true;
  }

  function alone(t, i) {
    const s = t.seats[i], r = bag(t, i);
    if (!s.computer) say(s.town, t.round, 'bad', C().words.alone);
    while (r.now) { const n = r.now.waves.length, { answers } = tryOf(t, i, n); wave(t, i, answers[Math.floor(chance(t, i, 'alone', r.n, n) * answers.length)].id); }
  }

  /** It is over: what they left behind, or what they took. */
  function over(t, i, won) {
    const s = t.seats[i], r = bag(t, i), now = r.now, foe = foeOf(now.foe), W = C().words, L = C().lose, last = { foe: foe.id, name: foe.name, won, round: t.round, waves: now.waves, lost: null, building: null, coin: 0, rises: [] };
    if (won) {
      purseOf(s).add(foe.coin); last.coin = foe.coin;
      last.words = fill(C().win.words, { leader: foe.leader, hero: s.hero ? s.hero.name : 'the town' });
      say(s.town, t.round, 'good', `${last.words} ${fill(W.gone, { foe: foe.name.replace(/^the/, 'The'), coin: `${foe.coin}${sym()}` })}`);
      if (!s.computer && global.Townsfolk && global.Townsfolk.on(t) && s.hero) { global.Townsfolk.deeds(t, i, C().win.deeds); last.rises = global.Townsfolk.mark(t, i, 'danger', C().win.marks); last.deeds = C().win.deeds; }
    } else {
      last.words = fill(L.words, { leader: foe.leader });
      const share = L.share * (now.done.hide ? readyOf('hide').hides : 1), gone = {};
      for (const [id, n] of Object.entries(s.town.stock)) { const q = Math.floor(n * share); if (q) { E.take(s.town, id, q); gone[id] = q; } }
      const coin = Math.floor(purseOf(s).get() * share); if (coin) purseOf(s).add(-coin);
      last.lost = { goods: gone, coin };
      const list = Object.entries(gone).map(([id, n]) => `${n} ${D.name('commodity', id).toLowerCase()}`).concat(coin ? [`${coin}${sym()}`] : []);
      say(s.town, t.round, 'bad', `${last.words} ${fill(W.lost, { lost: list.join(', ') || 'nothing worth counting' })}`);
      last.building = damage(t, i);
    }
    if (s.folk && s.folk.scouts) s.folk.scouted = true;
    r.n += 1; r.now = null; r.last = last; r.next = t.round + between(t, i, C().when.every, 'next', r.n);
    return true;
  }

  /** One building, never the town hall, stands damaged: a repair site, as a storm leaves (docs/js/tableevents.js damageBuildings). */
  function damage(t, i) {
    const town = t.seats[i].town, L = C().lose;
    const list = town.buildings.filter((b) => { const def = D.byId.building.get(b.id); return def && def.buildPoints && !L.never.includes(b.id) && !['road', 'rail', 'bridge'].includes(b.id); });
    if (!list.length) return null;
    const b = list[Math.floor(chance(t, i, 'broken', bag(t, i).n) * list.length)], def = D.byId.building.get(b.id), lost = Math.ceil(def.buildPoints * L.buildingShare);
    town.buildings = town.buildings.filter((x) => x.uid !== b.uid);
    town.sites.push({ uid: b.uid, id: b.id, points: def.buildPoints - lost, need: def.buildPoints, rounds: 0, minRounds: 0, repair: true, raid: t.round });
    say(town, t.round, 'bad', `${fill(C().words.broken, { building: `The ${def.name.toLowerCase()}` })} ${lost} point${lost === 1 ? '' : 's'} of work will mend it.`);
    return { uid: b.uid, id: b.id, name: def.name, points: lost };
  }

  /* ------------------------------------------------------------ the moves */

  const MOVES = {
    ready(t, i, a, bad) {
      const x = readyOf(a.what);
      if (!x) return bad(`A town gets ready by one of: ${C().ready.map((r) => r.id).join(', ')}.`);
      const no = why(t, i, x);
      return no ? bad(no) : doReady(t, i, x);
    },
    pay(t, i, a, bad) {
      const s = t.seats[i], r = bag(t, i), coin = price(t, i), foe = foeOf(r.now.foe);
      if (r.now.waves.length) return bad('It is too late to pay: they have started.');
      if (purseOf(s).get() < coin) return bad(`They want ${coin}${sym()}, and you have ${purseOf(s).get()}${sym()}.`);
      purseOf(s).add(-coin);
      const words = fill(C().payOff.words, { leader: foe.leader });
      r.last = { foe: foe.id, name: foe.name, won: null, round: t.round, waves: [], lost: { goods: {}, coin }, building: null, coin: 0, rises: [], words };
      r.n += 1; r.now = null; r.next = t.round + between(t, i, C().when.every, 'next', r.n);
      return say(s.town, t.round, 'good', `${words} ${coin}${sym()} paid.`);
    },
    wave(t, i, a, bad) {
      const now = bag(t, i).now;
      if (t.round < now.due) return bad(C().words.notYet);
      if (!tryOf(t, i, now.waves.length).answers.some((x) => x.id === a.answer)) return bad('Choose one of the three.');
      return wave(t, i, a.answer);
    },
    leave(t, i, a, bad) { if (t.round < bag(t, i).now.due) return bad(C().words.notYet); alone(t, i); return true; },
  };

  function act(t, i, a) {
    const s = t.seats[i], bad = (text) => say(s.town, t.round, 'bad', text);
    if (!on(t)) return bad(C() ? C().words.table : 'No raiders at this table.');
    if (!Object.keys(MOVES).includes(a.do)) return bad(`A move against raiders is one of: ${Object.keys(MOVES).join(', ')}.`);
    if (!bag(t, i).now) return bad(C().words.none);
    return MOVES[a.do](t, i, a, bad);
  }

  /** Whether the page sets the table with them: the switch in data/components.json, or the address. */
  const live = (spec) => { const asked = typeof location === 'undefined' ? null : new URLSearchParams(location.search).get('raids'); return asked === 'on' || (asked !== 'off' && !!(spec && spec.live)); };

  global.Raids = { on, live, act, dawn, early, view, stands, warn, MOVES: Object.keys(MOVES) };
})(typeof window !== 'undefined' ? window : globalThis);
