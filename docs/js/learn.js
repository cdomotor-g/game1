/* Learn as you go (GOOD-TO-GREAT 8.2): what the maps teach about a real place.
 *
 * Every word here is read off the Earth boards in data/maps/ - a region's `learn`, a lesson's
 * `text`, a city's own `note` in its commission - and none is typed into a page. A place is
 * anything the online game can stand at with real degrees: a place in data/places.json with
 * `earth`, or a port the 3D world has ground for (docs/world/ground/index.js).
 *
 * Which region a point is in follows the board's own rule (tools/draw-map.mjs, and Table.wild's
 * regionOf, so the journal and the field book agree): the nearest region centre whose reach it is
 * inside, else the nearest anywhere. A region's note is read off the most local board that reaches
 * the place - the Mediterranean's Greece, not the planet's Europe - because a continent's centre is
 * too far off to settle a coast (the Atlas would put Algiers in Europe). A city's own note and a
 * lesson are read off every board. Which hex a point is in is the board's own grid
 * (Atlas.create(map).hexOf, docs/js/atlas.js); a lesson is met in its own hex and nowhere else.
 *
 * It also says where a town can be founded (starts, below), off the same list of places.
 * It knows nothing about any one map and holds no rule of the game: it only reads.
 * Loaded by docs/world/index.html (after docs/js/atlas.js) and by tools/learn-list.mjs.
 */
(function (global) {
  'use strict';

  var RAD = Math.PI / 180;
  function kmBetween(a, b) {
    var x = Math.pow(Math.sin(((b.lat - a.lat) * RAD) / 2), 2) +
      Math.cos(a.lat * RAD) * Math.cos(b.lat * RAD) * Math.pow(Math.sin(((b.lon - a.lon) * RAD) / 2), 2);
    return 2 * 6371 * Math.asin(Math.sqrt(x));
  }
  var hexId = function (h) { return 'c' + String(h.col).padStart(2, '0') + 'r' + String(h.row).padStart(2, '0'); };

  /** The Earth boards: every map with real degrees under it, the most local (the smallest hex) first. */
  function boards(D) {
    return (D.raw.maps || []).filter(function (m) { return m.commission && m.commission.earth && m.plate && m.plate.geo && m.rows && m.rows.length; })
      .sort(function (a, b) { return a.plate.geo.hexLon - b.plate.geo.hexLon; });
  }

  var grids = {};
  /** The hex a point falls in on a board, or null when the board does not reach it. */
  function hexOn(map, earth) {
    var g = grids[map.id] || (grids[map.id] = global.Atlas.create(map));
    var h = g.hexOf(earth.lat, earth.lon);
    if (!h) return null;
    /* Atlas.hexOf always answers with the nearest hex, even for a point far off a board's edge. */
    var c = g.latLonOf(h.col, h.row), geo = map.plate.geo;
    var dLon = Math.abs(((earth.lon - c.lon + 540) % 360) - 180);
    return Math.abs(earth.lat - c.lat) <= geo.rowLat && dLon <= geo.hexLon ? h : null;
  }

  /** The land region of a board a point belongs to, by the board's own rule. */
  function regionOn(map, earth) {
    var best = null, any = null;
    (map.commission.earth.regions || []).forEach(function (r) {
      var d = kmBetween(earth, r);
      if (!any || d < any.d) any = { d: d, r: r };
      if (d <= (r.reachKm == null ? Infinity : r.reachKm) && (!best || d < best.d)) best = { d: d, r: r };
    });
    return (best || any || {}).r || null;
  }

  /**
   * Everything the maps teach at a point, the place's own first.
   * Each note: { key, map, mapName, kind: 'place' | 'lesson' | 'region', title, text }.
   * `key` is what the journal remembers it by, so a note met at two places is met once.
   */
  function notesAt(D, earth, id) {
    if (!earth) return [];
    var own = [], wide = null;
    boards(D).forEach(function (map) {
      var h = hexOn(map, earth);
      if (!h) return;
      var mapName = map.name;
      var city = (map.commission.earth.places || []).filter(function (p) { return p.id === id && p.note; })[0];
      if (city) own.push({ key: map.id + '/place/' + city.id, map: map.id, mapName: mapName, kind: 'place', title: city.name, text: city.note });
      var at = hexId(h);
      (map.lessons || []).forEach(function (l) {
        if (l.hex === at) own.push({ key: map.id + '/lesson/' + l.id, map: map.id, mapName: mapName, kind: 'lesson', title: l.title, text: l.text });
      });
      var r = !wide && regionOn(map, earth);
      if (r && r.learn) wide = { key: map.id + '/region/' + r.id, map: map.id, mapName: mapName, kind: 'region', title: r.name, text: r.learn };
    });
    return wide ? own.concat([wide]) : own;
  }

  /** Every place the online game can stand at with real degrees: the table's places, then the ports it has ground for. */
  function places(D, groundIndex) {
    var out = [], seen = {};
    (D.raw.places.places || []).forEach(function (p) {
      if (p.earth) { seen[p.id] = 1; out.push({ id: p.id, name: p.name, earth: p.earth, kind: 'place' }); }
    });
    (groundIndex || []).forEach(function (g) {
      if (!seen[g.site]) { seen[g.site] = 1; out.push({ id: g.site, name: g.name, earth: { lat: g.lat, lon: g.lon }, kind: g.kind || 'port' }); }
    });
    return out;
  }

  /** The places with no note of their own - only their region's - so a note can be written for each. */
  function wanting(D, groundIndex) {
    return places(D, groundIndex).filter(function (p) {
      return !notesAt(D, p.earth, p.id).some(function (n) { return n.kind !== 'region'; });
    });
  }

  /**
   * Where a town can be founded (GOOD-TO-GREAT 8.1), and why not where it cannot. Every real place the
   * 3D world has ground for is listed; one is a start only when the table can play it: it is a place
   * in data/places.json (so it has a market, Table.newTable), its ground has been fetched and built
   * (docs/world/ground/index.js), and a road leads from it to another place, so a trader can go. A
   * port that is not a table place is listed as waiting for the rules (Addendum I, R-116 and P-51):
   * nothing here makes one up.
   * Each: { id, name, kind, start: bool, why: '' | the reason it is not a start yet }.
   */
  function starts(D, groundIndex) {
    var grounded = {};
    (groundIndex || []).forEach(function (g) { grounded[g.site] = 1; });
    var roads = D.raw.places.routes || [];
    var table = {};
    var out = (D.raw.places.places || []).map(function (p) {
      table[p.id] = 1;
      var mine = roads.filter(function (r) { return r.between.indexOf(p.id) >= 0; });
      var walked = mine.some(function (r) { return r.ground && r.ground.length; });
      var why = !p.earth ? 'it has no real latitude and longitude' : !grounded[p.id] ? 'its ground has not been fetched yet (tools/earth/ground.py)' :
        !mine.length ? 'no road leads from it yet' : !walked ? 'its road has not been read off the real ground yet, or crosses water (P-51)' : '';
      return { id: p.id, name: p.name, kind: 'place', start: !why, why: why };
    });
    (groundIndex || []).forEach(function (g) {
      if (!table[g.site]) out.push({ id: g.site, name: g.name, kind: g.kind || 'port', start: false, why: 'it has no near neighbour and road yet: add it to data/places.json with `read` (P-51)' });
    });
    return out;
  }

  global.Learn = { starts: starts, notesAt: notesAt, places: places, wanting: wanting, boards: boards, hexOn: hexOn, regionOn: regionOn, kmBetween: kmBetween };
})(typeof window !== 'undefined' ? window : this);
