/*
 * game1 airfield - where a town that owns an airship keeps it: a mooring mast
 * the ship swings from by the nose, and a hangar with its doors open. Our own
 * Blender models (tools/blender/airships/, docs/art/sheets/) with their own
 * baked look, so nothing here paints them. Scenery only: it comes free with
 * the ship, and no rule, card, tile or room knows of it.
 *
 * WHERE it stands is worked out, never typed. `site` is pure (no THREE), so
 * tools/check-airfield.mjs walks it round every town: open ground outside the
 * town's own rings and every neighbour's, clear of the road, the railway, the
 * woods and the water, near the town and away from the road. The ship lies down
 * the wind from the mast, so the berth is part of the room the mast asks for.
 * Uneven ground is levelled under each piece (`pads`, read by docs/js/ground.js).
 *
 * Short of room, the hangar goes first and the mast alone stands; with no
 * room for a mast either there is no field, and the ship hovers over its town.
 *
 *   Airfield.site(q)     -> { mast, hangar | null, pads } or null
 *   const F = Airfield.create(THREE, props, { load, H, onLoad })
 *   F.stand([{ seat, mast, hangar }])   F.berth(seat, 'mast' | 'hangar', now)
 *   F.update(now, night, eye)
 */
(function (global) {
  'use strict';

  /** A box turned on the ground: middle, half sizes across and along, and which way along points (0 is +z). */
  const box = (x, z, hw, hl, yaw) => ({ x, z, hw, hl, yaw, s: Math.sin(yaw), c: Math.cos(yaw) });
  /** How far a point is outside a turned box, 0 within it. */
  function outside(b, x, z) {
    const dx = x - b.x, dz = z - b.z, along = dx * b.s + dz * b.c, across = dx * b.c - dz * b.s;
    return Math.hypot(Math.max(0, Math.abs(along) - b.hl), Math.max(0, Math.abs(across) - b.hw));
  }
  const corners = (b) => [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([u, v]) => ({ x: b.x + b.c * b.hw * u + b.s * b.hl * v, z: b.z - b.s * b.hw * u + b.c * b.hl * v }));
  /** Whether two turned boxes touch: no line along any side keeps them apart. */
  function touch(a, b) {
    const A = corners(a), B = corners(b);
    for (const q of [a, b]) for (const [ux, uz] of [[q.s, q.c], [q.c, -q.s]]) {
      const pa = A.map((p) => p.x * ux + p.z * uz), pb = B.map((p) => p.x * ux + p.z * uz);
      if (Math.max(...pa) <= Math.min(...pb) || Math.max(...pb) <= Math.min(...pa)) return false;
    }
    return true;
  }
  /** Points all over a turned box, no more than `step` apart. */
  function over(b, step) {
    const out = [], n = Math.max(1, Math.ceil((b.hw * 2) / step)), m = Math.max(1, Math.ceil((b.hl * 2) / step));
    for (let i = 0; i <= n; i++) for (let j = 0; j <= m; j++) { const u = -b.hw + (2 * b.hw * i) / n, v = -b.hl + (2 * b.hl * j) / m; out.push({ x: b.x + b.c * u + b.s * v, z: b.z - b.s * u + b.c * v }); }
    return out;
  }

  /**
   * The spot for one town's field.
   * q: { c, away, edge, wind: { x, z }, circles: [{ x, z, r }], boxes: [box], H(x, z), wet(x, z), props }
   * `away` is the way (an angle, x to z) the town has open country; `edge` how far from the middle of the view the ground can be walked.
   */
  function site(q) {
    const P = q.props, S = P.search, M = P.mast, G = P.hangar, wyaw = Math.atan2(q.wind.x, q.wind.z);
    /* the hangar's room is its floor and the ground before its doors, the mast's is itself and the ship lying down the wind from it */
    const roomOfMast = (x, z) => { const hl = (M.backM + M.berthM) / 2, k = (M.berthM - M.backM) / 2; return box(x + q.wind.x * k, z + q.wind.z * k, M.halfM, hl, wyaw); };
    const roomOfHangar = (x, z, yaw) => { const k = G.apronM / 2; return box(x + Math.sin(yaw) * k, z + Math.cos(yaw) * k, G.halfM[0], G.halfM[1] + k, yaw); };
    /* the ground is asked once for each square metre or two of it, whatever stands there after: its height, or null where it is wet */
    const known = new Map(), ground = (x, z) => {
      const i = Math.round(x / 1.5), j = Math.round(z / 1.5), k = i * 4096 + j;
      if (!known.has(k)) known.set(k, q.wet(i * 1.5, j * 1.5) ? null : q.H(i * 1.5, j * 1.5));
      return known.get(k);
    };
    /** How rough a box of ground is, in metres from its lowest to its highest, or null where it cannot be stood on. */
    function free(b) {
      for (const p of corners(b)) if (Math.hypot(p.x, p.z) > q.edge) return null;
      for (const o of q.circles) if (outside(b, o.x, o.z) < o.r) return null;
      for (const o of q.boxes) if (touch(b, o)) return null;
      let lo = Infinity, hi = -Infinity;
      for (const p of over(box(b.x, b.z, b.hw + 1, b.hl + 1, b.yaw), S.stepM)) { const h = ground(p.x, p.z); if (h === null) return null; lo = Math.min(lo, h); hi = Math.max(hi, h); }
      if (hi - lo > S.maxRiseM) return null;
      /* a shore can run between two samples: the corners themselves are asked */
      for (const k of [1, 0.8]) for (const p of corners(box(b.x, b.z, b.hw * k, b.hl * k, b.yaw))) if (q.wet(p.x, p.z)) return null;
      return hi - lo;
    }
    const near = [];
    for (let r = S.fromM; r <= S.toM; r += S.stepM) {
      const n = Math.max(8, Math.round((Math.PI * 2 * r) / S.stepM));
      for (let k = 0; k < n; k++) {
        const a = q.away + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * ((Math.PI * 2) / n), turn = Math.min(Math.PI, Math.ceil(k / 2) * ((Math.PI * 2) / n));
        near.push({ x: q.c.x + Math.cos(a) * r, z: q.c.z + Math.sin(a) * r, cost: r + turn * S.turnCostM });
      }
    }
    near.sort((a, b) => a.cost - b.cost);
    near.forEach((p, n) => { p.n = n; });
    const spots = new Map();
    const masts = [];
    for (const p of near) { const b = roomOfMast(p.x, p.z), rough = free(b); if (rough !== null) masts.push({ ...p, room: b, cost: p.cost + rough * S.roughCostM }); }
    masts.sort((a, b) => a.cost - b.cost);
    const pad = (x, z, hw, hl, yaw) => ({ ...box(x, z, hw + P.pad.spareM, hl + P.pad.spareM, yaw), blend: P.pad.blendM, level: q.H(x, z) });
    const mastOf = (m) => ({ x: m.x, z: m.z, yaw: wyaw, room: m.room });
    const berthPad = (m) => pad(m.room.x, m.room.z, M.halfM, m.room.hl, wyaw);
    for (const m of masts.slice(0, S.tries)) {
      let best = null;
      const clear = box(m.room.x, m.room.z, m.room.hw + P.pad.spareM * 1.6, m.room.hl + P.pad.spareM * 1.6, wyaw);   // so neither's levelled ground runs under the other
      for (const p of near) {
        const far = Math.hypot(p.x - m.room.x, p.z - m.room.z);
        if (far > S.hangarWithinM) continue;
        for (let k = 0; k < 8; k++) {
          const yaw = wyaw + (k * Math.PI) / 4;
          /* its doors look across the field at the berth */
          const dx = m.room.x - p.x, dz = m.room.z - p.z, facing = (dx * Math.sin(yaw) + dz * Math.cos(yaw)) / (far || 1);
          const cost = far + p.cost * 0.5 + (1 - facing) * S.doorCostM;
          if (best && cost >= best.cost) continue;
          /* a spot is judged against everything but the mast once, however many masts are tried */
          const spot = p.n * 8 + k;
          if (!spots.has(spot)) { const b = roomOfHangar(p.x, p.z, yaw); spots.set(spot, { b, rough: free(b) }); }
          const { b, rough: bare } = spots.get(spot), rough = bare !== null && !touch(b, clear) ? bare : null;
          if (rough !== null && (!best || cost + rough * S.roughCostM < best.cost)) best = { x: p.x, z: p.z, yaw, room: b, cost: cost + rough * S.roughCostM };
        }
      }
      if (best) return { mast: mastOf(m), hangar: { x: best.x, z: best.z, yaw: best.yaw, room: best.room }, pads: [berthPad(m), pad(best.x, best.z, G.halfM[0], G.halfM[1], best.yaw)] };
    }
    return masts.length ? { mast: mastOf(masts[0]), hangar: null, pads: [berthPad(masts[0])] } : null;
  }

  function create(THREE, props, o) {
    const group = new THREE.Group(), lamps = [], swivels = [];
    let key = null, stood = 0, fields = [];

    /** The slow swing of a ship riding at its mast, in radians: the same sum turns the mast's cup. */
    const sway = (now, seat) => Math.sin(((now / props.mast.swayS) + seat * 0.37) * Math.PI * 2) * props.mast.swayDeg * Math.PI / 180;

    /** @param {{ seat, mast, hangar }[]} list the fields on view, each off `site` */
    function stand(list) {
      const k = (list || []).map((f) => [f.seat, f.mast.x, f.mast.z, f.hangar ? f.hangar.x + ',' + f.hangar.z + ',' + f.hangar.yaw : '-'].join()).join('|');
      fields = list || [];
      if (k === key) return;
      key = k; stood++; while (group.children.length) group.remove(group.children[0]); lamps.length = 0; swivels.length = 0;
      if (!o.load) return;
      const mine = stood;
      for (const f of fields) for (const part of ['mast', 'hangar']) {
        const at = f[part], spec = props[part];
        if (!at) continue;
        o.load({ id: spec.model, base: props.base }, (root) => {
          if (mine !== stood) return;                 // the view has moved on while the file came
          const m = root.clone(true);
          m.position.set(at.x, o.H(at.x, at.z), at.z); m.rotation.y = at.yaw;
          m.userData.airfield = { part, seat: f.seat };
          group.add(m);
          for (const [id, l] of Object.entries(spec.lamps || {})) { const e = m.getObjectByName(id); if (e && global.Trackside) { const s = global.Trackside.glow(THREE, l); e.add(s); lamps.push(s); } }
          /* what the wind turns: the sock and the vane, built pointing across, look down it */
          for (const id of spec.vanes || []) { const e = m.getObjectByName(id); if (e) e.rotation.y = -Math.PI / 2; }
          const s = spec.swivel && m.getObjectByName(spec.swivel); if (s) swivels.push({ s, seat: f.seat });
          if (global.Crews) global.Crews.place(THREE, m, part);   // whoever works there
          if (o.onLoad) o.onLoad(spec.model);
        });
      }
    }

    /** Where seat's ship lies: { x, y, z, yaw } of its NOSE at the mast (y the cup's height), or of its keel's middle in the hangar. */
    function berth(seat, where, now) {
      const f = fields.find((x) => x.seat === seat), at = f && f[where];
      if (!at) return null;
      if (where === 'hangar') return { where, x: at.x, y: o.H(at.x, at.z) + props.hangar.floorM, z: at.z, yaw: at.yaw };
      const a = at.yaw + sway(now || 0, seat), M = props.mast;
      return { where, x: at.x + Math.sin(a) * M.cupM[0], y: o.H(at.x, at.z) + M.cupM[1], z: at.z + Math.cos(a) * M.cupM[0], yaw: a + Math.PI };
    }

    const v = new THREE.Vector3();
    /** @param {number} now seconds  @param {number} night 0 to 1  @param {{x,y,z}} [eye] */
    function update(now, night, eye) {
      for (const w of swivels) w.s.rotation.y = sway(now, w.seat);
      const k = Math.max(0, Math.min(1, (night - props.lampsFrom) / (1 - props.lampsFrom)));
      for (const s of lamps) {
        s.visible = k > 0.01; s.material.opacity = k * props.lampGlow;
        if (eye && s.visible) { s.parent.worldToLocal(v.copy(eye)); s.position.copy(v.setLength(props.lampOutM || 0)); }
      }
    }

    return { group, stand, berth, update, fields: () => fields,
      state: () => ({ fields: fields.map((f) => ({ seat: f.seat, mast: [f.mast.x, f.mast.z], hangar: f.hangar && [f.hangar.x, f.hangar.z, f.hangar.yaw] })), stood: group.children.length, lamps: lamps.length }) };
  }

  global.Airfield = { site, create, box, outside, touch };
})(typeof window !== 'undefined' ? window : globalThis);
