/*
 * game1 digs - dig and discover (P-105, design note 21; PROPOSED, played by the
 * online game first). Every place has data/digs.json `spotsPerPlace` dig spots,
 * and under each spot the same layers, newest on top. A dig takes the NEXT layer
 * of one spot and never a lower one first (the law of superposition), and turns
 * up what that layer holds there. What a spot holds is fixed by the game's seed,
 * the place, the spot and the layer, so a game replays to the same finds and no
 * other die in the game moves for it. A spot dug by one seat is dug for all.
 *
 * A seat carries what it has found in `seat.dig`: { round, today, finds,
 * handed, standing }. Handing finds in at your own town pays the coin printed on
 * each and the standing printed on each: coin to a resident's purse (P-109) or
 * to the town's chest, and standing to the seat - a town's owner also scores it
 * as renown (digs.json pointsPerStanding). Nothing multiplies.
 *
 * Moves (through Table.act):
 *   dig {spot}   dig the next layer of that spot at your own place
 *   hand-in      hand every find you carry to the antiquary at home
 *
 * No DOM. Read by docs/js/table.js, the 3D page and tools/check-digs.mjs.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const G = () => D.raw.digs;

  /* A number in [0, 1) fixed by its parts: FNV-1a over the joined text, then mixed. */
  function hash01(...parts) {
    let h = 2166136261 >>> 0;
    const s = parts.join('|');
    for (let k = 0; k < s.length; k++) { h ^= s.charCodeAt(k); h = Math.imul(h, 16777619) >>> 0; }
    h ^= h >>> 15; h = Math.imul(h, 0x2c1b3c6d) >>> 0; h ^= h >>> 12; h = Math.imul(h, 0x297a2d39) >>> 0; h ^= h >>> 15;
    return (h >>> 0) / 4294967296;
  }

  const layers = () => G().layers;
  const findDef = (id) => G().finds.find((f) => f.id === id);

  /** How deep each spot at `place` has been dug: one number a spot, the layers taken off it. */
  function depths(t, place) {
    t.digs = t.digs || {};
    if (!t.digs[place]) t.digs[place] = Array.from({ length: G().spotsPerPlace }, () => 0);
    return t.digs[place];
  }

  /** What layer `layer` (0 = the top) of `spot` at `place` holds in this game: a find id, 'soil' for nothing. */
  function findAt(t, place, spot, layer) {
    const L = layers()[layer];
    if (!L) return null;
    const total = L.finds.reduce((n, [, w]) => n + w, 0);
    let r = hash01(t.seed, place, spot, layer) * total;
    for (const [id, w] of L.finds) { if (r < w) return id; r -= w; }
    return L.finds[L.finds.length - 1][0];
  }

  function bag(seat, round) {
    seat.dig = seat.dig || { round: 0, today: 0, finds: [], handed: [], standing: 0 };
    if (seat.dig.round !== round) { seat.dig.round = round; seat.dig.today = 0; }
    return seat.dig;
  }

  const say = (town, round, kind, text) => { town.log.push({ round, kind, text }); return kind !== 'bad'; };

  /** The spots at a seat's own place, as the page shows them: how deep each is, and the layer a dig would take next. */
  function spots(t, i) {
    const place = t.seats[i].place, d = depths(t, place);
    return d.map((depth, spot) => ({ spot, depth, next: layers()[depth] || null, bedrock: depth >= layers().length }));
  }

  /** Digs left to a seat today. */
  function left(t, i) { return Math.max(0, G().digsPerDay - bag(t.seats[i], t.round).today); }

  function dig(t, i, a) {
    const seat = t.seats[i], town = seat.town, b = bag(seat, t.round);
    const spot = Number(a.spot), d = depths(t, seat.place);
    if (!Number.isInteger(spot) || spot < 0 || spot >= d.length) return say(town, t.round, 'bad', `There is no dig spot ${a.spot} here.`);
    if (b.today >= G().digsPerDay) return say(town, t.round, 'bad', `You have dug your ${G().digsPerDay} layers today. Dig again tomorrow.`);
    const depth = d[spot];
    if (depth >= layers().length) return say(town, t.round, 'bad', G().bedrock);
    const L = layers()[depth], id = findAt(t, seat.place, spot, depth), f = findDef(id);
    d[spot] = depth + 1; b.today++;
    if (id === 'soil') return say(town, t.round, '', `Dug the ${L.name.toLowerCase()} at spot ${spot + 1}: nothing but soil.`);
    b.finds.push({ id, layer: L.id, spot, round: t.round });
    return say(town, t.round, 'good', `Dug the ${L.name.toLowerCase()} at spot ${spot + 1} and found: ${f.name} (${L.era}).`);
  }

  function handIn(t, i) {
    const seat = t.seats[i], town = seat.town, b = bag(seat, t.round);
    if (!b.finds.length) return say(town, t.round, 'bad', 'You have no finds to hand in.');
    let coin = 0, standing = 0;
    for (const x of b.finds) { const f = findDef(x.id); coin += f.coin; standing += f.standing; b.handed.push(x); }
    const n = b.finds.length;
    b.finds = [];
    b.standing += standing;
    const resident = seat.resident && !seat.mayor;
    if (resident) seat.resident.purse += coin; else town.coin += coin;
    if (!resident && standing && global.Engine && global.Engine.addPoints) global.Engine.addPoints(town, standing * G().pointsPerStanding, 'renown', `${n} find${n === 1 ? '' : 's'} handed in`);
    return say(town, t.round, 'good', `Handed ${n} find${n === 1 ? '' : 's'} to the antiquary: ${coin} coin to your ${resident ? 'purse' : 'chest'} and ${standing} standing.`);
  }

  global.Digs = { hash01, depths, findAt, findDef, layers, spots, left, dig, handIn, bag };
})(typeof window !== 'undefined' ? window : globalThis);
