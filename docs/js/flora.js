/*
 * game1 flora - what grows in the 3D world, and how it is drawn.
 *
 * WHAT a plant is and WHERE it grows is data/flora.json: a place's realm off
 * its longitude and latitude, its zone off its latitude (a high place counts
 * colder), and a species for every realm, zone and ground cover it grows in.
 * HOW one is drawn is data/components.json world.flora: a closed list of low-
 * poly forms of unit height, scaled to the species. This file only joins the
 * two. It holds no rule - the woods and the weeds are docs/js/engine.js - and
 * no species: nothing below names one.
 *
 * Two halves. The first is pure and runs in node too (tools/check-flora.mjs):
 * realmAt, zoneAt, candidates, pick, colours. The second needs THREE and is
 * the 3D world's: forms as geometry, and plant(), which stands a list of
 * plants up as a handful of instanced meshes that lean and sway in the wind.
 * Everything is picked by a hash of where it stands, never by the game's dice,
 * so the same spot always grows the same plant and nothing a screen draws can
 * move a game.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const FL = () => D.raw.flora;
  const KIT = () => D.raw.components.world.flora;

  /* ---------------------------------------------------------------- where */

  const inBox = (b, lat, lon) => lat >= b[0] && lat <= b[1] && lon >= b[2] && lon <= b[3];
  /** The realm a place is in: the first whose box holds it (the Old World's holds everything). */
  function realmAt(lat, lon) {
    const realms = FL().realms;
    if (lat === null || lat === undefined) return realms[realms.length - 1].id;
    return (realms.find((r) => r.boxes.some((b) => inBox(b, lat, lon))) || realms[realms.length - 1]).id;
  }
  /** The zone a place is in, and colder for every montane step its height climbs (flora.json montane). */
  function zoneAt(lat, heightM) {
    const zones = FL().zones, m = FL().montane;
    let k = lat === null || lat === undefined ? zones.findIndex((z) => z.id === 'temperate') : zones.findIndex((z) => Math.abs(lat) <= z.maxLat);
    if (k < 0) k = zones.length - 1;
    if (heightM >= m.fromM) k += 1 + Math.floor((heightM - m.fromM) / m.stepM);
    return zones[Math.min(zones.length - 1, k)].id;
  }

  const lists = new Map();
  /**
   * The species that grow at `where` ({lat, lon, heightM}) on `cover`, of `kind`.
   * A species with a range grows only inside it. Where nothing matches the cover
   * the kind's others of that realm and zone stand in, so a cover is never bare
   * for want of a list; where nothing of the kind grows in that zone at all, none.
   */
  function candidates(where, cover, kind, wild) {
    const lat = where.lat, lon = where.lon, realm = realmAt(lat, lon), zone = zoneAt(lat, where.heightM || 0);
    const key = `${realm}|${zone}|${cover}|${kind}|${Math.round(lat || 0)}|${Math.round(lon || 0)}|${wild ? 'w' : 't'}`;
    if (lists.has(key)) return lists.get(key);
    const ok = (sp) => sp.kind === kind && sp.realms.includes(realm) && sp.zones.includes(zone) &&
      (!sp.range || (lat !== null && lat !== undefined && sp.range.some((b) => inBox(b, lat, lon))));
    let list = FL().species.filter((sp) => ok(sp) && sp.covers.includes(cover));
    if (!list.length) list = FL().species.filter(ok);
    /* wild ground away from a town grows the realm's own: a weed farming carried here stands only where nothing native would */
    if (wild) { const native = list.filter((sp) => !(sp.introduced || []).includes(realm)); if (native.length) list = native; }
    /* a plant of one corner of a realm is that corner's own: it counts twice */
    list = list.flatMap((sp) => (sp.range ? [sp, sp] : [sp]));
    lists.set(key, list);
    return list;
  }
  /** One species for a spot: `r` is a number in [0, 1) hashed off where it stands. */
  function pick(where, cover, kind, r, wild) {
    const list = candidates(where, cover, kind, wild);
    return list.length ? list[Math.min(list.length - 1, Math.floor(r * list.length))] : null;
  }

  /** A repeatable number in [0, 1) for a point and a salt: the same spot always grows the same thing. */
  function hash(x, z, salt) {
    const v = Math.sin(x * 127.1 + z * 311.7 + (salt || 0) * 74.7) * 43758.5453;
    return v - Math.floor(v);
  }

  /* ---------------------------------------------------------------- colour */

  const hexRgb = (h) => [parseInt(h.slice(1, 3), 16) / 255, parseInt(h.slice(3, 5), 16) / 255, parseInt(h.slice(5, 7), 16) / 255];
  const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
  const tone = (c, t) => (t >= 0 ? mix(c, [1, 1, 1], t) : mix(c, [0, 0, 0], -t));
  const hexOf = (v, dflt) => (typeof v === 'string' ? v : (v && v.hex) || dflt);
  function ink(id) {
    const p = D.raw.palette || {};
    if (id === 'paper') return hexRgb(hexOf((p.paper || {}).white, '#FFFFFF'));
    return hexRgb(hexOf((p.inks || {})[id], '#4C7A61'));
  }
  const wash = (terrainId) => hexRgb(((D.raw.terrain.terrains || []).find((t) => t.id === terrainId) || {}).colour || '#3f6b3a');
  const colourCache = new Map();
  /** A species' colours as [r, g, b] in 0..1: its leaves, its bark, its flowers (null if it has none). */
  function colours(sp) {
    if (colourCache.has(sp.id)) return colourCache.get(sp.id);
    const k = KIT(), l = sp.leaf || {}, b = sp.bark || {};
    let leaf = wash('forest');
    if (l.toward) leaf = mix(leaf, ink(l.toward), l.by || 0);
    leaf = tone(leaf, l.tone || 0);
    let bark = tone(wash(k.barkWash), k.barkTone);
    if (b.toward) bark = mix(bark, ink(b.toward), b.by || 0);
    bark = tone(bark, b.tone || 0);
    const out = { leaf, bark, bloom: sp.bloom ? ink(sp.bloom) : null };
    colourCache.set(sp.id, out);
    return out;
  }
  /**
   * The season of a round at a latitude (looks only): the game's rounds cut into equal runs, one per
   * season in components.json world.flora.seasons, round 1 the north's spring; south of the equator
   * the year is `latitude.southTurn` on, and within the tropics the four become the tropics' own.
   * `lat` null or left out reads as the north.
   */
  function seasonOf(round, lat) {
    const S = KIT().seasons || {}, list = S.list || [];
    if (!list.length) return null;
    const total = ((D.raw.rules || {}).victory || {}).gameLengthRounds || 24;
    const r = Math.max(1, Math.min(total, Math.round(round) || 1));
    let k = Math.min(list.length - 1, Math.floor(((r - 1) / total) * list.length));
    const south = typeof lat === 'number' && lat < 0;
    if (south) k = (k + Math.round(list.length * ((S.latitude || {}).southTurn || 0))) % list.length;
    const tr = S.tropics;
    if (tr && typeof lat === 'number' && Math.abs(lat) < tr.withinDeg) {
      const own = (tr.list || []).find((x) => x.id === (tr.from || {})[list[k].id]);
      if (own) return own;
    }
    return list[k];
  }
  /**
   * How the season tints the painted ground: for each of data/ground.json covers, its season rule
   * ({ toward: '#rrggbb', by, tone }) by what the cover `grows`, or null where it keeps its wash.
   */
  function groundTints(season, covers) {
    return (covers || []).map((cv) => {
      const r = season && season.ground && cv.grows ? season.ground[cv.grows] : null;
      if (!r || (!r.toward && !r.tone)) return null;
      const hex = (c) => '#' + c.map((v) => Math.round(v * 255).toString(16).padStart(2, '0')).join('');
      return { toward: r.toward ? hex(ink(r.toward)) : null, by: r.by || 0, tone: r.tone || 0 };
    });
  }
  /** A plant's leaf colour in a season, and whether its crown stands at all (false when the tree is bare). */
  function inSeason(sp, col, season) {
    if (!season) return { leaf: col.leaf, bare: false, bloom: col.bloom };
    const rule = sp.kind === 'weed' ? season.weed : sp.evergreen ? season.evergreen : season.deciduous;
    const r = rule || {};
    let leaf = col.leaf;
    if (r.toward) leaf = mix(leaf, ink(r.toward), r.by || 0);
    leaf = tone(leaf, r.tone || 0);
    return { leaf, bare: !!r.bare && sp.kind !== 'weed', bloom: season.bloom === false ? null : col.bloom };
  }
  /** A plant's stage height: its species' real height scaled down part of the way, kept between the kit's bounds. */
  const stageHeight = (sp) => Math.max(KIT().minHeight, Math.min(KIT().maxHeight, sp.heightM * KIT().heightScale));

  /* ---------------------------------------------------------------- scatter */

  /**
   * The plants the land grows round a place, as a list of
   * { sp, x, z, h, turn, shade }. `o` = { where: {lat, lon}, coverAt(x, z) ->
   * cover id, realHeight(x, z) -> metres, clear(x, z) -> true where nothing may
   * stand, level } - all the stage's own. Laid on a jittered grid at the forest's
   * spacing, each cell keeping a plant in proportion to its cover's own spacing,
   * nearest first and no more than the detail level's count.
   */
  function scatter(o) {
    const k = KIT(), step = Math.min(...Object.values(k.spacing)), reach = k.reach;
    const out = [];
    for (let gz = -reach; gz <= reach; gz += step) for (let gx = -reach; gx <= reach; gx += step) {
      const x = gx + (hash(gx, gz, 1) - 0.5) * step, z = gz + (hash(gx, gz, 2) - 0.5) * step;
      const d = Math.hypot(x, z);
      if (d > reach || o.clear(x, z)) continue;
      const cover = o.coverAt(x, z), sp0 = k.spacing[cover];
      if (!sp0 || hash(gx, gz, 3) > (step / sp0) ** 2) continue;
      const mixes = k.mix[cover] || {};
      let r = hash(gx, gz, 4), kind = null;
      for (const [kk, share] of Object.entries(mixes)) { if (r < share) { kind = kk; break; } r -= share; }
      if (!kind) continue;
      const sp = pick({ lat: o.where.lat, lon: o.where.lon, heightM: o.realHeight ? o.realHeight(x, z) : 0 }, cover, kind, hash(gx, gz, 5), true);
      if (!sp) continue;
      out.push({ sp, x, z, d, h: stageHeight(sp) * (1 + (hash(gx, gz, 6) - 0.5) * 2 * k.jitter.height), turn: hash(gx, gz, 7) * Math.PI * 2, shade: (hash(gx, gz, 8) - 0.5) * 2 * k.jitter.colour });
    }
    out.sort((a, b) => a.d - b.d);
    return out.slice(0, k.count[o.level] || k.count.normal);
  }

  /* ---------------------------------------------------------------- forms (THREE) */

  /**
   * A plant is built, never downloaded, from its form in components.json
   * world.flora.forms: a trunk, limbs or whorls or fronds grown off it the way
   * that kind of plant grows, and foliage at the ends - a solid leaf mass, and
   * near the eye "leaf cards" (crossed squares painted with leaves, needles,
   * scales or a frond, drawn in the page) whose ragged edges break the outline.
   * Every form is built a few times over with a different seed (its VARIANTS),
   * so a wood is not one tree copied; and once LITE, with fewer sides and no
   * cards, for plants far off and for a phone. All at unit height.
   */
  const rngOf = (seed) => { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
  const between = (rand, ab) => (Array.isArray(ab) ? ab[0] + (ab[1] - ab[0]) * rand() : ab);

  /** Join geometries into one non-indexed BufferGeometry of positions and normals (and uvs, when `uv`). */
  function merge(THREE, geos, uv) {
    const parts = geos.map((g) => (g.index ? g.toNonIndexed() : g));
    let n = 0;
    for (const g of parts) n += g.attributes.position.count;
    const pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), uvs = uv ? new Float32Array(n * 2) : null;
    let o = 0;
    for (const g of parts) {
      g.computeVertexNormals();
      pos.set(g.attributes.position.array, o * 3); nor.set(g.attributes.normal.array, o * 3);
      if (uvs && g.attributes.uv) uvs.set(g.attributes.uv.array, o * 2);
      o += g.attributes.position.count;
    }
    const out = new THREE.BufferGeometry();
    out.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    out.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
    if (uvs) out.setAttribute('uv', new THREE.BufferAttribute(uvs, 2));
    return out;
  }

  /**
   * One form, built: { wood, mass, cards, bloom } geometries, any of them null.
   * `wood` takes the bark colour, `mass` and `cards` the leaves', `bloom` the
   * flowers'. `seed` picks the variant; `lite` drops the cards and the sides.
   */
  function buildForm(THREE, id, seed, lite) {
    const f = KIT().forms[id], rand = rngOf(seed * 7919 + id.length * 131 + id.charCodeAt(0));
    const V = THREE.Vector3, UP = new V(0, 1, 0), sides = lite ? 4 : 6;
    const wood = [], mass = [], cards = [], bloom = [];
    const quat = (dir) => new THREE.Quaternion().setFromUnitVectors(UP, dir.clone().normalize());
    /** A tapered piece of wood from `a` along `dir`, `len` long; returns where it ends. */
    const limb = (a, dir, len, r0, r1) => {
      if (len <= 0 || r0 <= 0) return a.clone();
      const g = new THREE.CylinderGeometry(Math.max(r1, 0.002), r0, len, sides, 1, false);
      g.translate(0, len / 2, 0); g.applyQuaternion(quat(dir)); g.translate(a.x, a.y, a.z);
      wood.push(g);
      return a.clone().addScaledVector(dir.clone().normalize(), len);
    };
    /** Leaves painted on a square, `s` across, at `c`, turned at random. */
    const card = (c, s, tilt) => {
      const g = new THREE.PlaneGeometry(s, s);
      g.rotateX((rand() - 0.5) * (tilt === undefined ? 1.4 : tilt)); g.rotateY(rand() * Math.PI); g.rotateZ((rand() - 0.5) * 0.6);
      g.translate(c.x, c.y, c.z); cards.push(g);
    };
    /** A mass of leaves: a lumpy ball (its surface pushed in and out by where it is, so its seams hold) and two cards through it. */
    const clump = (c, r, sy) => {
      const g = new THREE.IcosahedronGeometry(r * (lite ? 1 : 0.86), lite ? 0 : 1), p = g.attributes.position, s = seed + 1;
      for (let i = 0; i < p.count; i++) {
        const x = p.getX(i), y = p.getY(i), z = p.getZ(i), k = 0.78 + 0.44 * hash(x * 41 + s, y * 37 + z * 19, s);
        p.setXYZ(i, x * k, y * k * (sy || 1), z * k);
      }
      g.translate(c.x, c.y, c.z); mass.push(g);
      if (!lite) { card(c, r * 2.5); card(c, r * 2.3); }
      return g;
    };
    const flower = (c, r) => { const g = new THREE.IcosahedronGeometry(r, 0); g.translate(c.x, c.y, c.z); bloom.push(g); };
    const around = (k, n) => (k / n) * Math.PI * 2 + (rand() - 0.5) * (Math.PI * 2 / n) * 0.7;
    const dirAt = (az, riseDeg) => { const e = (riseDeg * Math.PI) / 180; return new V(Math.cos(az) * Math.cos(e), Math.sin(e), Math.sin(az) * Math.cos(e)); };

    /* the trunk: a few pieces, leaning a little more each, so it is never a ruled line */
    const [th, tr, topK] = f.trunk || [0, 0, 1];
    let top = new V(0, 0, 0), dir = UP.clone();
    if (th > 0 && tr > 0) {
      const n = lite ? 2 : 3, lean = ((f.lean || 3) * Math.PI) / 180;
      for (let k = 0; k < n; k++) {
        const r0 = tr * (1 - (1 - topK) * (k / n)), r1 = tr * (1 - (1 - topK) * ((k + 1) / n));
        dir = new V(Math.sin(lean * (rand() - 0.5) * 2), 1, Math.sin(lean * (rand() - 0.5) * 2)).normalize();
        top = limb(top, dir, th / n, r0, r1);
      }
      if (f.buttress && !lite) for (let k = 0; k < 4; k++) {
        const az = around(k, 4), g = new THREE.BoxGeometry(tr * 2.6, th * 0.16, tr * 0.25);
        g.translate(tr * 1.1, th * 0.08, 0); g.rotateY(az); wood.push(g);
      }
    }
    const trunkR = tr * topK;

    if (f.build === 'limbs') {
      const L = f.limbs, C = f.crown, n = Math.round(between(rand, L.count)), tips = [];
      for (let k = 0; k < n; k++) {
        const az = around(k, n), base = th > 0 ? new V(top.x * (L.from || 1), th * (L.from || 1) + (th * (1 - (L.from || 1))) * rand(), top.z * (L.from || 1)) : new V(Math.cos(az) * (L.spread || 0) * rand(), 0, Math.sin(az) * (L.spread || 0) * rand());
        const r0 = th > 0 ? trunkR * (L.radius || 0.5) : L.base, len = between(rand, L.length), rise = between(rand, L.rise);
        /* a shrub's stems hide in its own leaves, so far off they are not drawn */
        const end = lite && !(th > 0) ? base.clone().addScaledVector(dirAt(az, rise), len) : limb(base, dirAt(az, rise), len * (L.fork ? (lite ? 0.9 : 0.6) : 1), r0, r0 * 0.6);
        if (L.fork && !lite) for (let j = 0; j < 2; j++) tips.push(limb(end, dirAt(az + (j ? 0.45 : -0.45) + (rand() - 0.5) * 0.3, Math.min(85, rise + 12 + rand() * 15)), len * 0.5, r0 * 0.55, r0 * 0.25));
        else tips.push(end);
        if (C.along) for (let j = 1, na = lite ? Math.ceil(C.along / 2) : C.along; j <= na; j++) { const t = 0.45 + (0.55 * j) / na, p = base.clone().lerp(end, t); clump(p, C.clump * (0.7 + 0.3 * rand()), C.squash); }
      }
      for (const t of tips) {
        clump(t, C.clump * (lite ? 1.35 : 1) * (0.8 + 0.4 * rand()), C.squash);
        if (C.hang) { /* weeping: curtains of leaves hung from every tip */
          const hang = C.hang * (0.7 + 0.5 * rand()), w = C.clump * 1.7;
          for (let j = 0; j < (lite ? 1 : 2); j++) {
            const g = new THREE.PlaneGeometry(w, hang, 1, 2), p = g.attributes.position;
            for (let i = 0; i < p.count; i++) { const y = p.getY(i); p.setZ(i, (y / hang) * (y / hang) * w * 0.4); }
            g.translate(0, -hang / 2, 0); g.rotateY(rand() * Math.PI); g.translate(t.x, t.y, t.z);
            (lite ? mass : cards).push(g);
          }
        }
        if (rand() < 0.45) flower(new V(t.x + (rand() - 0.5) * C.clump, t.y + C.clump * 0.6 * (C.squash || 1), t.z + (rand() - 0.5) * C.clump), C.clump * 0.28);
      }
      const coreY = th > 0 ? top.y + (C.coreLift || 0) : (C.coreAt || 0.4);
      if (C.core) clump(new V(top.x, coreY, top.z), C.core, C.squash);
      const fill = lite ? Math.ceil((C.fill || 0) / 2) : C.fill || 0;
      for (let k = 0; k < fill; k++) { /* fill the crown's own outline, so it reads whole */
        const az = around(k, fill), y = coreY + (C.top - coreY) * (0.2 + 0.7 * rand()), r = C.width * Math.sqrt(1 - Math.pow((y - coreY) / Math.max(0.01, C.top - coreY + 0.02) * 0.8, 2));
        clump(new V(top.x + Math.cos(az) * r * 0.75, y, top.z + Math.sin(az) * r * 0.75), C.clump * 1.1, C.squash);
      }
    } else if (f.build === 'whorls') {
      /* a conifer: one straight leader, and tiers of branches round it, widest at the foot */
      const W = f.whorls, n = lite ? Math.max(3, Math.round(W.count / 2)) : W.count;
      for (let k = 0; k < n; k++) {
        const t = k / Math.max(1, n - 1), h = ((W.to - W.from) / n) * (W.profile === 'spindle' ? 2.2 : 1.7), y = W.from + (W.to - h - W.from) * t;
        const prof = W.profile === 'spindle' ? Math.pow(Math.sin(Math.PI * Math.min(0.98, 0.12 + t * 0.88)), 0.7) : Math.pow(1 - t, 0.9) * 0.92 + 0.08;
        const r = W.width * prof * (0.88 + 0.24 * rand());
        const g = new THREE.ConeGeometry(r, h, lite ? 5 : 7, 1), p = g.attributes.position;
        for (let i = 0; i < p.count; i++) { const x = p.getX(i), z = p.getZ(i), q = 0.8 + 0.4 * hash(x * 31 + k, z * 29, seed); p.setX(i, x * q); p.setZ(i, z * q); }
        /* a drooping tier hangs its skirt a little below where it leaves the leader */
        g.translate(0, y + h * 0.5 - h * (W.droop || 0) * 0.3 * (1 - t), 0); mass.push(g);
        if (!lite && k > 0 && W.profile !== 'spindle') for (let j = 0; j < 3; j++) card(new V(0, y + h * 0.3, 0), Math.min(r * 1.7, y * 1.6), 0.5);
        if (!lite && W.profile === 'spindle' && k % 2 === 1) card(new V(0, y + h * 0.5, 0), Math.min(r * 2.4, y * 1.6), 0.3);
      }
      if (rand() < 0.5) flower(new V(W.width * 0.3, W.to * 0.8, 0), W.width * 0.08);
    } else if (f.build === 'fronds') {
      /* a palm or tree fern: a crown of arching fronds, each a bent strip of leaflets */
      const P = f.fronds, n = lite ? Math.ceil(P.count * 0.6) : P.count, segs = lite ? 2 : 4;
      for (let k = 0; k < n; k++) {
        const az = around(k, n), len = P.length * (0.8 + 0.35 * rand()), w = P.width * (0.85 + 0.3 * rand());
        const rise = ((P.rise - (k % 3) * 18 + (rand() - 0.5) * 20) * Math.PI) / 180;
        const pos = [], uv = [];
        let px = 0, py = 0, a = rise;
        const pts = [[0, 0]];
        for (let s = 1; s <= segs; s++) { px += Math.cos(a) * len / segs; py += Math.sin(a) * len / segs; a -= (P.arch * 1.6) / segs; pts.push([px, py]); }
        for (let s = 0; s < segs; s++) {
          const [x0, y0] = pts[s], [x1, y1] = pts[s + 1], w0 = w * (s === 0 ? 0.4 : 1 - s / segs * 0.6), w1 = w * (1 - (s + 1) / segs * 0.85), u0 = s / segs, u1 = (s + 1) / segs;
          const quad = [[x0, y0, -w0 / 2, u0, 0], [x1, y1, -w1 / 2, u1, 0], [x1, y1, w1 / 2, u1, 1], [x0, y0, -w0 / 2, u0, 0], [x1, y1, w1 / 2, u1, 1], [x0, y0, w0 / 2, u0, 1]];
          for (const [x, y, z, u, v] of quad) { pos.push(x, y + w * 0.15 * Math.abs(z / Math.max(w0, 0.001)), z); uv.push(u, v); }
        }
        const g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
        g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
        g.rotateY(-az); g.translate(top.x, top.y, top.z);
        (lite ? mass : cards).push(g);
      }
      clump(new V(top.x, top.y, top.z), P.width * 0.45, 0.9);
      if (P.flowers) for (let k = 0; k < 3; k++) flower(new V(top.x + (rand() - 0.5) * 0.1, top.y - 0.03, top.z + (rand() - 0.5) * 0.1), 0.035);
    } else if (f.build === 'blades') {
      /* a grass or a herb: a fan of curved blades, and a seed head on some */
      const B = f.blades, n = lite ? Math.ceil(B.count / 2) : B.count;
      for (let k = 0; k < n; k++) {
        const az = around(k, n), h = 0.7 + 0.3 * rand(), lean = 0.15 + B.arch * rand(), w = B.width, pos = [];
        const pts = [[0, 0], [lean * 0.25 * h, h * 0.5], [lean * 0.7 * h, h * 0.85], [lean * h, h]];
        for (let s = 0; s < 3; s++) {
          const [x0, y0] = pts[s], [x1, y1] = pts[s + 1], w0 = w * (1 - s / 3), w1 = w * (1 - (s + 1) / 3) * 0.6;
          pos.push(x0, y0, -w0 / 2, x1, y1, -w1 / 2, x1, y1, w1 / 2, x0, y0, -w0 / 2, x1, y1, w1 / 2, x0, y0, w0 / 2);
        }
        const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
        g.rotateY(az); mass.push(g);
        if (k % 3 === 0) flower(new V(Math.cos(-az) * lean * h, h, Math.sin(-az) * lean * h), 0.06);
      }
    } else if (f.build === 'cactus') {
      /* a column cactus: the stem, and arms that go out and turn up - all of it green */
      const K = f.cactus, r = K.radius, n = Math.round(between(rand, K.arms)), body = (a, d, len, r0) => { const g = new THREE.CylinderGeometry(r0 * 0.92, r0, len, lite ? 6 : 10, 1); g.translate(0, len / 2, 0); g.applyQuaternion(quat(d)); g.translate(a.x, a.y, a.z); mass.push(g); return a.clone().addScaledVector(d.clone().normalize(), len); };
      const topP = body(new V(0, 0, 0), UP, 0.97, r);
      mass.push(new THREE.SphereGeometry(r * 0.92, lite ? 6 : 10, 4, 0, Math.PI * 2, 0, Math.PI / 2).translate(topP.x, topP.y, topP.z));
      flower(topP.clone().add(new V(0, r * 0.8, 0)), r * 0.35);
      for (let k = 0; k < n; k++) {
        const az = around(k, n), y = 0.35 + 0.3 * rand(), out = dirAt(az, 10), a0 = body(new V(0, y, 0), out, r * 2.6, r * 0.72);
        const up = body(a0, UP, 0.18 + 0.25 * rand(), r * 0.72);
        mass.push(new THREE.SphereGeometry(r * 0.66, lite ? 6 : 8, 3, 0, Math.PI * 2, 0, Math.PI / 2).translate(up.x, up.y, up.z));
      }
    }
    return {
      wood: wood.length ? merge(THREE, wood) : null,
      mass: mass.length ? merge(THREE, mass) : null,
      cards: cards.length ? merge(THREE, cards, true) : null,
      bloom: bloom.length ? merge(THREE, bloom) : null,
    };
  }
  /** How a detail level draws plants: { variants, nearM, cards, texturePx } off components.json world.flora.lod. */
  const lodOf = (level) => (KIT().lod || {})[level] || (KIT().lod || {}).normal || { variants: 1, nearM: 0, cards: false, texturePx: 128 };
  const formCache = new Map();
  /** A form's variant `v`, built once: lite or full. */
  const formOf = (THREE, id, v, lite) => { const key = `${id}|${v}|${lite ? 'l' : 'f'}`; if (!formCache.has(key)) formCache.set(key, buildForm(THREE, id, v + 1, lite)); return formCache.get(key); };
  let stumpGeo = null;
  function stumpOf(THREE) {
    if (!stumpGeo) { const s = KIT().stump, g = new THREE.CylinderGeometry(s.radius * 0.9, s.radius, s.height, 7, 1); g.translate(0, s.height / 2, 0); stumpGeo = merge(THREE, [g]); }
    return stumpGeo;
  }

  /* ---------------------------------------------------------------- leaves, drawn in the page */

  /**
   * The texture a leaf card is painted with, by what its form says its leaves
   * are: broad leaves, needles, a cypress's scales, a palm's frond. Drawn once
   * in grey on a clear ground, so each plant's own leaf colour tints it, and
   * never an image file. Nothing here belongs to one species.
   */
  const leafTextures = new Map();
  function leafTexture(THREE, kind, px) {
    const key = `${kind}|${px}`;
    if (leafTextures.has(key)) return leafTextures.get(key);
    const cv = document.createElement('canvas'); cv.width = cv.height = px;
    const g = cv.getContext('2d'), r = rngOf(kind.length * 977 + px), S = px / 256;
    const grey = (lo, hi) => { const v = Math.round(lo + (hi - lo) * r()); return `rgb(${v},${v},${v})`; };
    g.clearRect(0, 0, px, px);
    if (kind === 'frond') {
      /* along the card: a midrib, and leaflets slanting toward the tip, shorter as they go */
      g.strokeStyle = grey(185, 205); g.lineWidth = 3 * S; g.beginPath(); g.moveTo(0, px / 2); g.lineTo(px, px / 2); g.stroke();
      for (let x = 4 * S; x < px; x += 5 * S) {
        const len = (px / 2) * (1 - (x / px) * 0.7) * 0.95;
        for (const side of [-1, 1]) { g.strokeStyle = grey(195, 250); g.lineWidth = 2.6 * S; g.beginPath(); g.moveTo(x, px / 2); g.lineTo(x + len * 0.55, px / 2 + side * len); g.stroke(); }
      }
    } else if (kind === 'needle') {
      /* twigs out from the middle, every one bristling with needles */
      for (let k = 0; k < 16; k++) {
        const a = r() * Math.PI * 2, L = px * (0.25 + 0.22 * r()), cx = px / 2, cy = px / 2;
        g.strokeStyle = grey(170, 195); g.lineWidth = 1.6 * S; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(a) * L, cy + Math.sin(a) * L); g.stroke();
        for (let s = 0.15; s < 1; s += 0.06) {
          const x = cx + Math.cos(a) * L * s, y = cy + Math.sin(a) * L * s, n = 9 * S;
          for (const side of [-1, 1]) { const b = a + side * 0.8; g.strokeStyle = grey(195, 255); g.lineWidth = 1.3 * S; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(b) * n, y + Math.sin(b) * n); g.stroke(); }
        }
      }
    } else if (kind === 'scale') {
      /* a cypress's sprays: little overlapping scales, packed into a ragged blot */
      for (let k = 0; k < 520; k++) {
        const a = r() * Math.PI * 2, d = Math.sqrt(r()) * px * 0.46, x = px / 2 + Math.cos(a) * d, y = px / 2 + Math.sin(a) * d;
        g.fillStyle = grey(185, 255); g.beginPath(); g.arc(x, y, (3 + 3 * r()) * S, 0, Math.PI * 2); g.fill();
      }
    } else {
      /* broad leaves: pointed ovals at every angle, thicker in the middle, thinning to a ragged edge */
      for (let k = 0; k < 150; k++) {
        const a = r() * Math.PI * 2, d = Math.pow(r(), 0.6) * px * 0.44, x = px / 2 + Math.cos(a) * d, y = px / 2 + Math.sin(a) * d;
        const L = (9 + 7 * r()) * S, W = L * (0.38 + 0.2 * r()), t = r() * Math.PI * 2;
        g.save(); g.translate(x, y); g.rotate(t); g.fillStyle = grey(180, 255);
        g.beginPath(); g.moveTo(-L, 0); g.quadraticCurveTo(0, -W * 1.6, L, 0); g.quadraticCurveTo(0, W * 1.6, -L, 0); g.fill(); g.restore();
      }
    }
    const tex = new THREE.CanvasTexture(cv);
    tex.encoding = THREE.sRGBEncoding; tex.anisotropy = 2;
    leafTextures.set(key, tex);
    return tex;
  }

  /* ---------------------------------------------------------------- sway */

  /** One set of uniforms every plant's material shares: the wind, the time, how hard. */
  function swayUniforms(THREE) {
    return { uFTime: { value: 0 }, uFWind: { value: new THREE.Vector2(0, 1) }, uFAmount: { value: KIT().sway.amount }, uFSpeed: { value: KIT().sway.speed } };
  }
  /**
   * A Lambert material whose vertices lean and sway with the wind: the swing is
   * the height above the root squared, in the plant's own unit height, so the
   * root never moves and the crown moves with its trunk; each plant's phase is
   * where it stands, so a wood moves as a wood and not in step.
   */
  function swayMaterial(THREE, uniforms, extra, tag) {
    const m = new THREE.MeshLambertMaterial({ flatShading: true, ...(extra || {}) });
    m.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, uniforms);
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nuniform float uFTime; uniform vec2 uFWind; uniform float uFAmount; uniform float uFSpeed;')
        .replace('#include <project_vertex>', `
vec4 mvPosition = vec4( transformed, 1.0 );
#ifdef USE_INSTANCING
  mvPosition = instanceMatrix * mvPosition;
  float fH = length(instanceMatrix[1].xyz);
  vec2 fAt = instanceMatrix[3].xz;
  float fY = clamp(transformed.y, 0.0, 1.2);
  float fPh = fAt.x * 0.37 + fAt.y * 0.23;
  float fSw = (0.6 + 0.4 * sin(uFTime * uFSpeed + fPh)) + 0.25 * sin(uFTime * uFSpeed * 2.7 + fPh * 1.7);
  mvPosition.xz += uFWind * (fY * fY) * fH * uFAmount * fSw;
#endif
mvPosition = modelViewMatrix * mvPosition;
gl_Position = projectionMatrix * mvPosition;`);
    };
    m.customProgramCacheKey = () => 'flora-sway' + (tag || '');
    return m;
  }

  /**
   * Stand a list of plants up: { sp, x, y, z, h, turn, shade, grow, stump } each,
   * `grow` 0..1 (a sapling's way to grown, default 1) and `stump` for a felled
   * tree. Returns a THREE.Group of instanced meshes, one per form, variant, near
   * or far, and part, its plants coloured one by one. `uniforms` is
   * swayUniforms(), shared so one update moves every plant on the stage.
   * `season` (seasonOf(round)) tints the leaves, bares the deciduous trees in
   * winter and shows or hides the flowers. `level` is the detail level: how many
   * variants of each form, how near a plant must be to get its leaf cards, and
   * how fine their texture (components.json world.flora.lod).
   */
  /** A grown plant's leaves: the species' own colour, taken as far toward its look sheet as its model says (sculpted.models[id].leaf), less what the species already leans that way itself. */
  const tinted = (leaf, sp, id) => { const l = modelInk(id, 'leaf'), own = sp.leaf || {}; return l ? tone(l.toward ? mix(leaf, ink(l.toward), Math.max(0, (l.by || 0) - (own.toward === l.toward ? own.by || 0 : 0))) : leaf, l.tone || 0) : leaf; };
  const modelInk = (id, part) => ((KIT().sculpted.models || {})[id] || {})[part];
  /** Its bark or blossom, pulled toward its look sheet the same way. */
  const pulled = (c, id, part, leaf) => { const l = c && modelInk(id, part); return l ? tone([[l.leaf && leaf, l.leaf], [l.toward && ink(l.toward), l.by || 0]].reduce((d, [to, by]) => (to ? mix(d, to, by) : d), c), l.tone || 0) : c; };  // `leaf`: a green stem (bamboo, a cactus) takes that share of the leaf's colour
  function plant(THREE, items, uniforms, season, level) {
    const group = new THREE.Group(), lod = lodOf(level || 'normal');
    const buckets = new Map(), FF = global.FloraForm, worn = new Map(); // worn: model -> the plants that wear it
    let wears = null;
    if (FF) { const many = {}; for (const it of items) { const id = !it.stump && FF.modelOf(it.sp); if (id) many[id] = (many[id] || 0) + 1; } FF.choose(many, level || 'normal'); }
    const add = (key, geo, item, colour, scale, leafKind) => {
      if (!geo) return;
      if (wears) key = `${wears}>${key}`;
      if (!buckets.has(key)) buckets.set(key, { geo, leafKind, wears, list: [] });
      buckets.get(key).list.push({ item, colour, scale });
    };
    for (const it of items) {
      const col = colours(it.sp), shade = it.shade || 0;
      wears = null;
      if (it.stump) { add('stump', stumpOf(THREE), it, tone(col.bark, 0.18 + shade), 1); continue; }
      const form = it.sp.form, def = KIT().forms[form] || {}, g = it.grow === undefined ? 1 : it.grow;
      const d = it.d !== undefined ? it.d : Math.hypot(it.x, it.z);
      const lite = !lod.cards || d > lod.nearM || g < 0.5, v = Math.min(lod.variants - 1, Math.floor(hash(it.x, it.z, 9) * lod.variants));
      const f = formOf(THREE, form, v, lite), at = `${form}|${v}|${lite ? 'l' : 'f'}`;
      const sc = g < 1 ? { leaf: col.leaf, bare: false, bloom: null } : inSeason(it.sp, col, season);
      const leaf = tone(sc.leaf, shade + (g < 1 ? 0.08 : 0));
      /* a species with a model of its own wears it once its file is here (floraform.js); until then it stands as built */
      wears = FF ? FF.modelOf(it.sp) : null;
      if (wears) {
        if (!worn.has(wears)) worn.set(wears, []);
        worn.get(wears).push({ item: it, leaf: tinted(leaf, it.sp, wears), wood: tone(pulled(col.bark, wears, 'wood', leaf), shade), bloom: g >= 1 ? pulled(sc.bloom, wears, 'bloom') : null, scale: g, bare: sc.bare });
        if (FF.isReady(wears)) continue;
      }
      /* a cactus is built all of leaf mass, so its body takes the leaf colour */
      add(`${at}|wood`, f.wood, it, tone(col.bark, shade), g);
      const kind = (it.sp.leaf && it.sp.leaf.kind) || def.leaf || 'broad';
      if (!sc.bare) { add(`${at}|mass`, f.mass, it, leaf, g); add(`${at}|cards|${kind}`, f.cards, it, leaf, g, kind); }
      if (sc.bloom && g >= 1 && !sc.bare) add(`${at}|bloom`, f.bloom, it, sc.bloom, g);
    }
    const mat = swayMaterial(THREE, uniforms), cardMats = new Map();
    const cardMat = (kind) => {
      if (!cardMats.has(kind)) cardMats.set(kind, swayMaterial(THREE, uniforms, { flatShading: false, side: THREE.DoubleSide, alphaTest: 0.5, map: leafTexture(THREE, kind, lod.texturePx || 128) }, 'cards'));
      return cardMats.get(kind);
    };
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), c = new THREE.Color();
    for (const [key, b] of buckets) {
      const mesh = new THREE.InstancedMesh(b.geo, b.leafKind ? cardMat(b.leafKind) : mat, b.list.length);
      b.list.forEach(({ item, colour, scale }, n) => {
        const h = key === 'stump' ? 1 : item.h * scale;
        q.setFromAxisAngle(up, item.turn || 0);
        m4.compose(new THREE.Vector3(item.x, item.y, item.z), q, new THREE.Vector3(h, h, h));
        mesh.setMatrixAt(n, m4);
        mesh.setColorAt(n, c.setRGB(colour[0], colour[1], colour[2]).convertSRGBToLinear());
      });
      mesh.instanceMatrix.needsUpdate = true;
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
      mesh.frustumCulled = false;
      mesh.userData.standsFor = b.wears;
      group.add(mesh);
    }
    for (const [id, list] of worn) FF.load(THREE, id, (file) => {
      group.children.filter((m) => m.userData.standsFor === id).forEach((m) => { group.remove(m); m.dispose(); });
      group.add(FF.stand(THREE, id, file, list, uniforms, level || 'normal', hash));
    });
    return group;
  }

  global.Flora = { realmAt, zoneAt, candidates, pick, hash, colours, seasonOf, groundTints, inSeason, stageHeight, scatter, plant, swayUniforms, buildForm, lodOf };
})(typeof window !== 'undefined' ? window : globalThis);
