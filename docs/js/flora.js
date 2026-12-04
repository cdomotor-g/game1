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
  function candidates(where, cover, kind) {
    const lat = where.lat, lon = where.lon, realm = realmAt(lat, lon), zone = zoneAt(lat, where.heightM || 0);
    const key = `${realm}|${zone}|${cover}|${kind}|${Math.round(lat || 0)}|${Math.round(lon || 0)}`;
    if (lists.has(key)) return lists.get(key);
    const ok = (sp) => sp.kind === kind && sp.realms.includes(realm) && sp.zones.includes(zone) &&
      (!sp.range || (lat !== null && lat !== undefined && sp.range.some((b) => inBox(b, lat, lon))));
    let list = FL().species.filter((sp) => ok(sp) && sp.covers.includes(cover));
    if (!list.length) list = FL().species.filter(ok);
    /* a plant of one corner of a realm is that corner's own: it counts twice */
    list = list.flatMap((sp) => (sp.range ? [sp, sp] : [sp]));
    lists.set(key, list);
    return list;
  }
  /** One species for a spot: `r` is a number in [0, 1) hashed off where it stands. */
  function pick(where, cover, kind, r) {
    const list = candidates(where, cover, kind);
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
      const sp = pick({ lat: o.where.lat, lon: o.where.lon, heightM: o.realHeight ? o.realHeight(x, z) : 0 }, cover, kind, hash(gx, gz, 5));
      if (!sp) continue;
      out.push({ sp, x, z, d, h: stageHeight(sp) * (1 + (hash(gx, gz, 6) - 0.5) * 2 * k.jitter.height), turn: hash(gx, gz, 7) * Math.PI * 2, shade: (hash(gx, gz, 8) - 0.5) * 2 * k.jitter.colour });
    }
    out.sort((a, b) => a.d - b.d);
    return out.slice(0, k.count[o.level] || k.count.normal);
  }

  /* ---------------------------------------------------------------- forms (THREE) */

  /** Join geometries into one non-indexed BufferGeometry of positions and normals. */
  function merge(THREE, geos) {
    const parts = geos.map((g) => (g.index ? g.toNonIndexed() : g));
    let n = 0;
    for (const g of parts) n += g.attributes.position.count;
    const pos = new Float32Array(n * 3), nor = new Float32Array(n * 3);
    let o = 0;
    for (const g of parts) {
      g.computeVertexNormals();
      pos.set(g.attributes.position.array, o * 3); nor.set(g.attributes.normal.array, o * 3);
      o += g.attributes.position.count;
    }
    const out = new THREE.BufferGeometry();
    out.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    out.setAttribute('normal', new THREE.BufferAttribute(nor, 3));
    return out;
  }
  /** The pieces of one form, at unit height: { trunk, crown, bloom } geometries (any may be null). */
  function formParts(THREE, id) {
    const f = KIT().forms[id], c = f.crown, [th, tr] = f.trunk, span = c.to - c.from, w = c.width;
    const parts = { trunk: null, crown: null, bloom: null };
    if (th > 0) {
      const t = new THREE.CylinderGeometry(tr * 0.7, tr, th + span * 0.15, 6, 1);
      t.translate(0, (th + span * 0.15) / 2, 0);
      parts.trunk = t;
    }
    const geos = [], bloom = [];
    const blob = (r, x, y, z, sy) => { const g = new THREE.IcosahedronGeometry(r, 1); g.scale(1, sy || 1, 1); g.translate(x, y, z); return g; };
    switch (c.shape) {
      case 'tiers':
        for (let k = 0; k < c.tiers; k++) {
          const lo = c.from + (span * k) / c.tiers * 0.85, hi = Math.min(c.to, lo + span / c.tiers * 1.5), r = w * (1 - k / (c.tiers + 0.6));
          const g = new THREE.ConeGeometry(r, hi - lo, 7, 1); g.translate(0, (lo + hi) / 2, 0); geos.push(g);
        }
        break;
      case 'cloud':
        geos.push(blob(w * 0.75, 0, c.from + span * 0.62, 0, 0.55), blob(w * 0.55, w * 0.5, c.from + span * 0.42, w * 0.15, 0.6), blob(w * 0.5, -w * 0.45, c.from + span * 0.5, -w * 0.2, 0.6));
        break;
      case 'ball':
        geos.push(blob(w, 0, c.from + span * 0.55, 0, (span * 0.55) / w), blob(w * 0.55, w * 0.55, c.from + span * 0.38, 0.1 * w, 0.85), blob(w * 0.5, -w * 0.5, c.from + span * 0.45, -0.2 * w, 0.85));
        break;
      case 'disc': {
        const g = new THREE.CylinderGeometry(w, w * 0.85, span * 0.55, 9, 1); g.translate(0, c.from + span * 0.55, 0);
        geos.push(g, blob(w * 0.7, 0, c.from + span * 0.75, 0, 0.35));
        break;
      }
      case 'spindle': {
        const g = new THREE.IcosahedronGeometry(1, 1); g.scale(w, span / 2, w); g.translate(0, c.from + span / 2, 0); geos.push(g);
        break;
      }
      case 'fronds':
        for (let k = 0; k < c.fronds; k++) {
          const a = (k / c.fronds) * Math.PI * 2, g = new THREE.ConeGeometry(0.06, w * 1.15, 3, 1);
          g.rotateZ(-Math.PI / 2 + 0.55); g.translate(w * 0.5, 0, 0); g.scale(1, 1, 2.2); g.rotateY(a); g.translate(0, c.from + span * 0.5, 0);
          geos.push(g);
        }
        geos.push(blob(0.06, 0, c.from + span * 0.55, 0));
        break;
      case 'skirt': {
        geos.push(blob(w * 0.8, 0, c.from + span * 0.72, 0, 0.75));
        const g = new THREE.CylinderGeometry(w * 0.75, w * 1.05, span * 0.62, 9, 1, true); g.translate(0, c.from + span * 0.38, 0); geos.push(g);
        break;
      }
      case 'dome':
        geos.push(blob(w * 0.7, 0, 0.42, 0, 0.75), blob(w * 0.5, w * 0.55, 0.32, 0.2 * w, 0.7), blob(w * 0.48, -w * 0.5, 0.34, -0.3 * w, 0.7), blob(w * 0.42, 0.1 * w, 0.32, w * 0.55, 0.7));
        for (let k = 0; k < 5; k++) { const a = k * 2.4; bloom.push(blob(0.07, Math.cos(a) * w * 0.55, 0.66 + 0.1 * Math.sin(a * 3), Math.sin(a) * w * 0.55)); }
        break;
      case 'blades':
        for (let k = 0; k < c.blades; k++) {
          const a = (k / c.blades) * Math.PI * 2 + 0.3, g = new THREE.ConeGeometry(0.05, 1, 3, 1);
          g.translate(0, 0.5, 0); g.rotateX(0.32 + 0.15 * (k % 2)); g.rotateY(a); geos.push(g);
          if (k % 2 === 0) bloom.push(blob(0.07, Math.sin(a) * 0.3, 0.95, Math.cos(a) * 0.3));
        }
        break;
    }
    parts.crown = geos.length ? merge(THREE, geos) : null;
    parts.bloom = bloom.length ? merge(THREE, bloom) : null;
    if (parts.trunk) parts.trunk = merge(THREE, [parts.trunk]);
    return parts;
  }
  const formCache = new Map();
  const formOf = (THREE, id) => { if (!formCache.has(id)) formCache.set(id, formParts(THREE, id)); return formCache.get(id); };
  let stumpGeo = null;
  function stumpOf(THREE) {
    if (!stumpGeo) { const s = KIT().stump, g = new THREE.CylinderGeometry(s.radius * 0.9, s.radius, s.height, 7, 1); g.translate(0, s.height / 2, 0); stumpGeo = merge(THREE, [g]); }
    return stumpGeo;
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
  function swayMaterial(THREE, uniforms, extra) {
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
    m.customProgramCacheKey = () => 'flora-sway';
    return m;
  }

  /**
   * Stand a list of plants up: { sp, x, y, z, h, turn, shade, grow, stump } each,
   * `grow` 0..1 (a sapling's way to grown, default 1) and `stump` for a felled
   * tree. Returns a THREE.Group of instanced meshes, one per form and part, its
   * plants coloured one by one. `uniforms` is swayUniforms(), shared so one
   * update moves every plant on the stage. `season` (seasonOf(round)) tints the
   * leaves, bares the deciduous trees in winter and shows or hides the flowers.
   */
  function plant(THREE, items, uniforms, season) {
    const group = new THREE.Group();
    const buckets = new Map();
    const add = (key, geo, item, colour, scale) => {
      if (!geo) return;
      if (!buckets.has(key)) buckets.set(key, { geo, list: [] });
      buckets.get(key).list.push({ item, colour, scale });
    };
    for (const it of items) {
      const col = colours(it.sp), shade = it.shade || 0;
      if (it.stump) { add('stump', stumpOf(THREE), it, tone(col.bark, 0.18 + shade), 1); continue; }
      const f = formOf(THREE, it.sp.form), g = it.grow === undefined ? 1 : it.grow;
      add(`${it.sp.form}|trunk`, f.trunk, it, tone(col.bark, shade), g);
      const sc = g < 1 ? { leaf: col.leaf, bare: false, bloom: null } : inSeason(it.sp, col, season);
      if (!sc.bare) add(`${it.sp.form}|crown`, f.crown, it, tone(sc.leaf, shade + (g < 1 ? 0.08 : 0)), g);
      if (sc.bloom && g >= 1 && !sc.bare) add(`${it.sp.form}|bloom`, f.bloom, it, sc.bloom, g);
    }
    const mat = swayMaterial(THREE, uniforms);
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), c = new THREE.Color();
    for (const [key, b] of buckets) {
      const mesh = new THREE.InstancedMesh(b.geo, mat, b.list.length);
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
      group.add(mesh);
    }
    return group;
  }

  global.Flora = { realmAt, zoneAt, candidates, pick, hash, colours, seasonOf, groundTints, inSeason, stageHeight, scatter, plant, swayUniforms };
})(typeof window !== 'undefined' ? window : globalThis);
