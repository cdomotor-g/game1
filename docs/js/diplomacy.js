/*
 * game1 diplomacy - the EMBASSIES expansion (P-65, proposed; design note 20).
 * No DOM and no number of its own: the stances, the ladder, the Parley's dice,
 * margin and additions are data/diplomacy.json, and a die's faces are the
 * market's own blue and red dice in data/pricing.json, so a Parley is rolled
 * with the dice a player already owns.
 *
 * The state is a RELATIONS object, the table's chits written down:
 *
 *   { stance: { 'a|b': 'friendly' | 'hostile' },   // no entry is the start stance
 *     spoke:  { 'round:from>to': true } }           // who has parleyed whom this round
 *
 * A stance is mutual, so the key is the two town ids sorted. Neutral is the
 * absence of a chit and the absence of an entry. Nothing in here remembers a
 * grievance: every addition to a Parley is read off the table as it stands now.
 *
 * Until P-65 is adopted nothing in docs/js/table.js calls this; it is played by
 * tools/check-diplomacy.mjs and shown by the explorer, the way docs/js/atlas.js
 * was a voyage planner before any chapter adopted its wind cost.
 */
(function (global) {
  'use strict';

  const key = (a, b) => [a, b].sort().join('|');

  function make(raw, pricing) {
    const dip = raw;
    const sets = pricing?.dice?.sets ?? [];
    const faces = (colour) => sets.find((s) => s.colour === colour)?.faces ?? 6;
    const BLUE = faces('blue');
    const RED = faces('red');
    const byId = new Map(dip.stances.map((s) => [s.id, s]));
    const ladder = dip.ladder;
    const P = dip.parley;

    const relations = () => ({ stance: {}, spoke: {} });
    const stanceOf = (rel, a, b) => rel.stance[key(a, b)] ?? dip.start;
    const effects = (rel, a, b) => byId.get(stanceOf(rel, a, b)).effects;
    function setStance(rel, a, b, id) {
      if (!byId.has(id)) throw new Error(`no stance "${id}"`);
      if (id === dip.start) delete rel.stance[key(a, b)];
      else rel.stance[key(a, b)] = id;
    }
    function step(rel, a, b, by) {
      const i = ladder.indexOf(stanceOf(rel, a, b));
      const j = Math.max(0, Math.min(ladder.length - 1, i + by));
      setStance(rel, a, b, ladder[j]);
      return ladder[j];
    }

    /** What the table adds to a Parley, read off it now. ctx: { giftCoin, embassyThere, traderThere, oweThem }. */
    function additions(ctx = {}) {
      const out = [];
      for (const a of P.additions) {
        let n = 0;
        if (a.id === 'gift') n = Math.min(a.max, Math.floor((ctx.giftCoin ?? 0) / a.per) * a.add);
        else if (a.id === 'embassies') n = ctx.embassyThere ? a.add : 0;
        else if (a.id === 'at-their-gate') n = ctx.traderThere ? a.add : 0;
        else if (a.id === 'a-wrong-unmended') n = ctx.oweThem ? a.add : 0;
        else throw new Error(`diplomacy.js does not know how to read the "${a.id}" addition`);
        if (n) out.push({ id: a.id, name: a.name, add: n });
      }
      return out;
    }

    const roll = (rng, n, f) => Array.from({ length: n }, () => 1 + Math.floor(rng() * f));
    const sum = (xs) => xs.reduce((s, x) => s + x, 0);

    /**
     * One envoy from `from` to `to`. Returns what happened, or { ok:false, why }.
     * `dice` may be given as { blue:[..], red:[..] } to replay a table's roll.
     */
    function parley(rel, from, to, round, ctx = {}, rng = Math.random, dice = null) {
      if (from === to) return { ok: false, why: 'A town cannot send an envoy to itself.' };
      const once = `${round}:${from}>${to}`;
      if (rel.spoke[once]) return { ok: false, why: 'That neighbour has already been parleyed this round.' };
      rel.spoke[once] = true;
      const blue = dice?.blue ?? roll(rng, P.blue, BLUE);
      const red = dice?.red ?? roll(rng, P.red, RED);
      const adds = additions(ctx);
      const yours = sum(blue) + sum(adds.map((a) => a.add));
      const theirs = sum(red);
      const net = yours - theirs;
      const was = stanceOf(rel, from, to);
      const moved = net >= P.margin ? 1 : net <= -P.margin ? -1 : 0;
      const now = moved ? step(rel, from, to, moved) : was;
      return { ok: true, from, to, blue, red, additions: adds, yours, theirs, net, was, now, moved: now === was ? 0 : moved };
    }

    /** Any town may turn a neighbour hostile in its own turn, for nothing. */
    function turnHostile(rel, a, b) {
      const was = stanceOf(rel, a, b);
      setStance(rel, a, b, ladder[0]);
      return { was, now: ladder[0] };
    }

    /**
     * Seizing a pack (P-65.2): `taker` takes goods from a trader of `victim`'s
     * standing on its road or at its place. Only between enemies, and the most
     * it may take is the data's fixed count of units - nothing here halves.
     */
    function seize(rel, taker, victim) {
      if (taker === victim) return { ok: false, why: 'A town cannot seize from itself.' };
      if (!effects(rel, taker, victim).seize) return { ok: false, why: 'Goods may be seized only from an enemy.' };
      return { ok: true, taker, victim, units: dip.seizure.units };
    }

    /** May a traveller from `mover` trade at `owner`'s market? And does the spread apply? */
    const mayTrade = (rel, mover, owner) => effects(rel, mover, owner).trade;
    const spreadApplies = (rel, mover, owner) => effects(rel, mover, owner).spread;
    /** The toll a leg pays on `owner`'s road, given what the printed rule would charge and the cap. */
    function toll(rel, mover, owner, printed, cap) {
      const t = effects(rel, mover, owner).toll;
      return t === 'none' ? 0 : t === 'cap' ? cap : printed;
    }

    /**
     * The exact chances of a Parley, from the dice and what is added:
     * { warmer, same, colder } as fractions. Nothing is simulated.
     */
    function odds(extra = 0) {
      const dist = (n, f) => {
        let d = new Map([[0, 1]]);
        for (let i = 0; i < n; i++) {
          const nd = new Map();
          for (const [s, c] of d) for (let k = 1; k <= f; k++) nd.set(s + k, (nd.get(s + k) ?? 0) + c);
          d = nd;
        }
        return d;
      };
      const b = dist(P.blue, BLUE), r = dist(P.red, RED);
      let all = 0, warmer = 0, colder = 0;
      for (const [x, cx] of b) for (const [y, cy] of r) {
        const n = x + extra - y, w = cx * cy;
        all += w;
        if (n >= P.margin) warmer += w; else if (n <= -P.margin) colder += w;
      }
      return { warmer: warmer / all, same: (all - warmer - colder) / all, colder: colder / all };
    }

    /**
     * A computer player's diplomacy: tit for tat (data/diplomacy.json computerPlayers).
     * `mind` is the computer player's own memory - a player may remember, a board may not:
     * { wronged: { neighbourId: theRoundItFirstSawThemHostile } }.
     * `theirTraderHere(id)` says whether a trader of that neighbour stands on our road now.
     * Returns the moves it wants this round: [{ kind:'hostile'|'parley'|'seize', to, gift }].
     */
    function titForTat(rel, me, neighbours, round, mind, canGift = () => 0, theirTraderHere = () => false) {
      const cp = dip.computerPlayers;
      const moves = [];
      mind.wronged ??= {};
      // The last round `from` sent an envoy to `to`, read off the round's record of who spoke.
      const lastSpoke = (from, to) => Math.max(0, ...Object.keys(rel.spoke).filter((k) => k.endsWith(`:${from}>${to}`)).map((k) => +k.split(':')[0]));
      for (const n of neighbours) {
        const s = stanceOf(rel, me, n.id);
        // Reciprocate: a gift goes only when it is our turn to give - we have never
        // sent one, or they have sent an envoy since ours. A neighbour who never
        // answers gets one gift and then courtesy, never a stream of presents.
        const ourTurn = lastSpoke(me, n.id) === 0 || lastSpoke(n.id, me) >= lastSpoke(me, n.id);
        if (s === ladder[0]) {
          // Hit back at once: a hostile chit shuts both markets, and a trader of
          // theirs still on our road is seized, as theirs may have been from ours.
          mind.wronged[n.id] ??= round;
          if (theirTraderHere(n.id)) moves.push({ kind: 'seize', to: n.id });
          // Forgive soon: after the quiet rounds, an envoy goes to make peace.
          if (round - mind.wronged[n.id] >= cp.forgiveAfterRounds && ourTurn) moves.push({ kind: 'parley', to: n.id, gift: canGift(n.id) });
          continue;
        }
        delete mind.wronged[n.id];
        // Be nice: never turn hostile first, and court a stranger when it is our turn and a gift can be spared.
        if (s === dip.start && ourTurn) {
          const gift = canGift(n.id);
          if (gift > 0) moves.push({ kind: 'parley', to: n.id, gift });
        }
      }
      return moves;
    }

    return { key, relations, stanceOf, effects, setStance, step, additions, parley, turnHostile, seize, mayTrade, spreadApplies, toll, odds, titForTat, ladder, stances: dip.stances, margin: P.margin };
  }

  global.Diplomacy = { make };
})(typeof window !== 'undefined' ? window : globalThis);
