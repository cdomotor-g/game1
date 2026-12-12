/*
 * game1 residency - a resident's start (P-109, design note 21; PROPOSED, played
 * by the online game when a game is set up with it). A seat set up as a
 * RESIDENT does not run its town. The town is an established one the game owns:
 * it starts with a free town's buildings of data/residency.json `established`
 * rank standing (data/ports.json start.buildingsByRank, Table.freeTown), and the
 * people to fill their beds - nobody built them, so nobody scored them. Its
 * COUNCIL runs it: the page plays the seat's town with the computer players'
 * strategy (docs/js/bots.js), holding its pass until the person ends their day.
 *
 * The resident has a purse of their own (`seat.resident.purse`), digs for
 * standing (docs/js/digs.js) and, once their standing reaches
 * `mayor.standing`, may stand for mayor: the town is theirs from then on, and
 * their purse goes into its chest.
 *
 * Moves (through Table.act):
 *   mayor        stand for mayor
 *
 * Which moves a resident may make by hand is data (`council.allowed`); the page
 * keeps to it, since the council's own moves go through the same seat.
 *
 * No DOM. Read by docs/js/table.js, the 3D page and tools/check-digs.mjs.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const RS = () => D.raw.residency;

  /** Set seat i up as a resident: the town established, the purse given. */
  function setUp(t, i) {
    const seat = t.seats[i], town = seat.town, r = RS();
    const waterside = !!(town.waters && town.waters.length);
    const free = global.Table.freeTown(r.established, waterside);
    let added = 0;
    for (const b of free.buildings) {
      const def = D.byId.building.get(b.id);
      if (!def) continue;
      if (def.unique === 'per-town' && town.buildings.some((x) => x.id === b.id)) continue;
      town.buildings.push({ uid: ++town.uid, id: b.id });
      if (def.housing) { town.beds = (town.beds == null ? town.workers : town.beds) + def.housing; town.workers += def.housing; added += def.housing; }
    }
    seat.resident = { purse: r.purse, since: t.round };
    seat.mayor = false;
    town.log.push({ round: t.round, kind: 'good', text: `You live in this town as a resident. The council runs it; you have ${r.purse} coin of your own.${added ? ` ${added} more people live here.` : ''}` });
  }

  const standing = (seat) => (seat.dig && seat.dig.standing) || 0;
  /** Whether seat i is a resident the council still runs for. */
  const councilRuns = (t, i) => !!(t.seats[i] && t.seats[i].resident && !t.seats[i].mayor);
  /** Why seat i cannot stand for mayor now, or null. */
  function whyNot(t, i) {
    const seat = t.seats[i];
    if (!seat.resident) return 'You already run your own town.';
    if (seat.mayor) return 'You are already the mayor.';
    const need = RS().mayor.standing, have = standing(seat);
    if (have < need) return `You need ${need} standing to stand for mayor, and you have ${have}.`;
    return null;
  }

  function mayor(t, i) {
    const seat = t.seats[i], town = seat.town, why = whyNot(t, i);
    if (why) { town.log.push({ round: t.round, kind: 'bad', text: why }); return false; }
    seat.mayor = true; seat.mayorSince = t.round;
    const purse = seat.resident.purse;
    town.coin += purse; seat.resident.purse = 0;
    town.log.push({ round: t.round, kind: 'good', text: `You are the mayor. The council hands you the town${purse ? `, and your ${purse} coin goes into its chest` : ''}. It is yours to run from now on.` });
    return true;
  }

  /** Whether a move made BY HAND (not the council's) is one a resident may make. */
  const mayMake = (t, i, kind) => !councilRuns(t, i) || RS().council.allowed.includes(kind);

  global.Residency = { setUp, mayor, whyNot, councilRuns, mayMake, standing };
})(typeof window !== 'undefined' ? window : globalThis);
