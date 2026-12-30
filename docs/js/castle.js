/*
 * game1 castle - the middle castle on screen (docs/art/sheets/castle.md; P-121, PROPOSED).
 *
 * On for every new game (data/components.json world.castle.live): `?castle=off` starts one without it
 * on one screen, and a table then has to be set with it (docs/js/keep.js).
 *
 * It stands on a levelled pad in a free hex beside the village. The bridge, the
 * courtyard, the wall walk and the tower top are out of doors, in the world's own
 * scene (docs/world/models/castle/castle.glb). The rooms are one model in a scene
 * of its own (castle-interior.glb), in the same metres and the same place, and
 * you pass from one to the other at a door. Where you may stand is data
 * (data/castle.json zones, blocks, doors, ladders), walked by `step` below, which
 * needs no page: tools/check-castle.mjs walks every room with it.
 *
 *   Castle.on(spec)               is it switched on
 *   Castle.walker(C)              { step, stand, spot, door } over data/castle.json
 *   Castle.site(q)                where it stands: { x, z, yaw, level, k } or null
 *   Castle.create(THREE, opts)    the model, the rooms and what E is at
 */
(function (global) {
  'use strict';
  const D2R = Math.PI / 180, clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  function on(spec) {
    let q = null; try { q = new URLSearchParams(global.location.search).get('castle'); } catch (e) { /* no page */ }
    return q ? q === 'on' : !!(spec && spec.live);
  }

  /* ------------------------------------------------------------ where you may stand */

  function walker(C) {
    const outOf = new Map(C.rooms.map((r) => [r.id, !!r.out])), [UP, DOWN] = C.step;
    const zones = C.zones.map((z) => ({ ...z, out: outOf.get(z.room) }));
    const flat = (x, y) => { x = Math.abs(x); y = Math.abs(y); return Math.max(x, y, (x + y) * Math.SQRT1_2); };   // how far out of an eight-sided room, measured to the flat of its sides
    const holds = (z, x, y) => (z.ring ? ((d) => d >= z.ring[2] && d <= z.ring[3])(flat(x - z.ring[0], y - z.ring[1])) : z.circle ? Math.hypot(x - z.circle[0], y - z.circle[1]) <= z.circle[2] : x >= z.rect[0] && x <= z.rect[1] && y >= z.rect[2] && y <= z.rect[3]);
    const heightOf = (z, x, zz) => {
      if (!z.slope) return z.y;
      const [axis, a, ya, b, yb] = z.slope, k = clamp(((axis === 'x' ? x : zz) - a) / (b - a), 0, 1);
      return ya + (yb - ya) * k;
    };
    const within = (r, x, z) => x >= r[0] && x <= r[1] && z >= r[2] && z <= r[3];
    const blocked = (room, y, x, z) => C.blocks.some((b) => b.room === room && Math.abs(b.y - y) < 1.5 && b.rects.some((r) => within(r, x, z)));
    /** The zone you would stand in at (x, z), stepping from height `y`, out of doors or in: { room, y, id } or null. `open`: the secret ways that are. */
    function stand(x, z, y, out, open) {
      let best = null;
      for (const q of zones) {
        if (q.out !== !!out || (q.when && !(open && open[q.when])) || !holds(q, x, z)) continue;
        const h = heightOf(q, x, z);
        if (h - y > UP || y - h > DOWN || (best && best.y >= h)) continue;
        best = { room: q.room, y: h, id: q.id };
      }
      return best && !blocked(best.room, best.y, x, z) ? best : null;
    }
    /** A step from `a` { x, y, z, out } towards (x, z): where it ends, sliding along what it meets; `door` when it went through one. */
    function step(a, x, z, open) {
      for (const [bx, bz] of [[x, z], [x, a.z], [a.x, z]]) {
        const s = stand(bx, bz, a.y, a.out, open);
        if (!s) continue;
        const d = (bx !== a.x || bz !== a.z) && door(bx, s.y, bz, a.out);
        if (d) { const [ix, iy, iz] = a.out ? d.inAt : d.outAt, r = stand(ix, iz, iy, !a.out, open); return { x: ix, y: iy, z: iz, out: !a.out, room: r ? r.room : s.room, door: d.id }; }
        return { x: bx, y: s.y, z: bz, out: a.out, room: s.room };
      }
      return { x: a.x, y: a.y, z: a.z, out: a.out, room: a.room };
    }
    const door = (x, y, z, out) => C.doors.find((d) => Math.abs((out ? d.outAt : d.inAt)[1] - y) < 1.2 && within(out ? d.out : d.inside, x, z)) || null;
    return { step, stand, door, zones, outOf, blocked };
  }

  /* ------------------------------------------------------------ where it stands */

  /**
   * A free hex beside the village: `q.free` its numbers in the order to try, `q.centreOf`, `q.H` the ground,
   * `q.wet(x, z)`, `q.taken(x, z)` for what is there already, `q.R`. The gate looks at the village.
   */
  function site(q) {
    const F = q.spec, half = F.padHalfM, best = [];
    q.free.forEach((k, order) => {
      const c = q.centreOf(k), yaw = Math.atan2(-c.x, -c.z);
      let sum = 0, n = 0, lo = Infinity, hi = -Infinity, wet = 0, taken = 0;
      for (let a = -half; a <= half + 0.01; a += half / 4) for (let b = -half; b <= half + 0.01; b += half / 4) {
        const x = c.x + a, z = c.z + b, h = q.H(x, z); sum += h; n++; lo = Math.min(lo, h); hi = Math.max(hi, h);
        if (q.wet(x, z)) wet++; if (q.taken(x, z)) taken++;
      }
      if (taken) return;
      best.push({ x: c.x, z: c.z, yaw, k, level: sum / n, wet: wet / n, score: (wet / n) * 40 + (hi - lo) + order * F.orderM });
    });
    best.sort((a, b) => a.score - b.score);
    const s = best[0];
    if (!s || s.wet > F.wetMost) return null;
    s.level = Math.max(s.level, q.dry === undefined ? -Infinity : q.dry);
    return s;
  }

  /* ------------------------------------------------------------ on screen */

  /** `opts`: C (data/castle.json), spec (world.castle), base, renderer, TownLife, people, weathered(m), phone. */
  function create(THREE, opts) {
    const C = opts.C, S = opts.spec, LS = S.light, V3 = THREE.Vector3, W = walker(C);
    const group = new THREE.Group(), scene = new THREE.Scene(), holder = new THREE.Group(), inv = new THREE.Matrix4(), mat = new THREE.Matrix4();
    group.name = 'castle'; group.visible = false; group.matrixAutoUpdate = false; holder.matrixAutoUpdate = false; scene.add(holder);
    const rooms = new Map(C.rooms.map((r) => [r.id, r])), O = {}, N = {}, M = {}, picks = [];
    const st = { ready: false, failed: false, outside: false, t: 0, at: null, room: null, view: {}, day: 1, light: new THREE.Color(), wait: [] };
    const got = (f) => new Promise((ok, no) => new THREE.GLTFLoader().load(f, ok, undefined, no));
    const flick = (t, seed) => (global.Cathedral && global.Cathedral.flicker ? global.Cathedral.flicker(LS.flicker, t, seed) : 1);

    const disc = (stops) => {
      const cv = document.createElement('canvas'); cv.width = cv.height = 64; const c = cv.getContext('2d'), g = c.createRadialGradient(32, 32, 1, 32, 32, 31);
      for (const [k, col] of stops) g.addColorStop(k, col);
      c.fillStyle = g; c.fillRect(0, 0, 64, 64); const t = new THREE.CanvasTexture(cv); if (THREE.sRGBEncoding) t.encoding = THREE.sRGBEncoding; return t;
    };
    const glow = disc([[0, 'rgba(255,244,214,1)'], [0.18, 'rgba(255,200,110,.8)'], [0.5, 'rgba(255,140,60,.22)'], [1, 'rgba(255,120,40,0)']]);
    const flame = (() => {
      const cv = document.createElement('canvas'); cv.width = 64; cv.height = 96; const c = cv.getContext('2d');
      for (const [w, h, col] of [[27, 86, 'rgba(255,110,30,.34)'], [20, 70, 'rgba(255,170,60,.7)'], [11, 46, 'rgba(255,244,200,1)']]) { c.fillStyle = col; c.beginPath(); c.moveTo(32, 92 - h); c.bezierCurveTo(32 + w * 0.5, 92 - h * 0.62, 32 + w * 1.15, 92 - h * 0.3, 32, 92); c.bezierCurveTo(32 - w * 1.15, 92 - h * 0.3, 32 - w * 0.5, 92 - h * 0.62, 32, 92 - h); c.fill(); }
      const t = new THREE.CanvasTexture(cv); if (THREE.sRGBEncoding) t.encoding = THREE.sRGBEncoding; return t;
    })();
    const sprite = (map, x, y, z, w, h) => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false })); s.position.set(x, y, z); s.scale.set(w, h || w, 1); return s; };
    const fires = [];
    const fire = (into, x, y, z, big, room) => { const f = { room, seed: fires.length * 1.7, big, s: sprite(flame, x, y + big * 0.3, z, big * 0.62, big), g: sprite(glow, x, y + big * 0.25, z, big * 3.2) }; into.add(f.g); into.add(f.s); fires.push(f); return f; };

    /** Sculpted people where the data has them (docs/js/crews.js), or null: then the plain ones stand there. */
    const folk = (into, id, here) => (global.Crews && opts.people === 'human' ? global.Crews.place(THREE, into, `castle-${id}`, { here }) : null);

    /* ---- out of doors */
    function dressOut(root) {
      if (global.GroundForm && S.earth) { st.wear = global.GroundForm.earth(THREE, root, S.earth); st.wear(st.land); }
      root.updateMatrixWorld(true);
      root.traverse((o) => { if (o.name) O[o.name] = o; if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.userData = { ...o.userData, kind: 'castle', do: 'far' }; picks.push(o); if (o.material) { o.material.envMapIntensity = 0; if (opts.weathered) opts.weathered(o.material); } } });
      group.add(root);
      for (const k of ['torch_0', 'torch_1']) if (O[k]) fire(group, ...O[k].position.toArray(), LS.outside.torchM, 'gate');
      if (O.beacon) { st.beacon = fire(group, ...O.beacon.position.toArray(), LS.outside.beaconM, 'beacon'); st.halo = sprite(glow, O.beacon.position.x, O.beacon.position.y + 1.5, O.beacon.position.z, LS.outside.haloM); st.halo.material.opacity = 0; group.add(st.halo); }
      const pane = new THREE.PlaneGeometry(0.26, 1.7);                     // the slits, lit from inside after dark
      st.lit = new THREE.MeshBasicMaterial({ color: LS.outside.colour, transparent: true, opacity: 0, fog: false });
      st.warm = S.outside.map(([x, y, z, yaw]) => { const m = new THREE.Mesh(pane, st.lit), n = [Math.sin(yaw * D2R), Math.cos(yaw * D2R)]; m.position.set(x + n[0] * 0.12, y, z + n[1] * 0.12); m.rotation.y = yaw * D2R; const g = sprite(glow, x + n[0] * 0.4, y, z + n[1] * 0.4, LS.outside.glowM); g.material.opacity = 0; group.add(m); group.add(g); return { m, g }; });
      if (!folk(group, 'gate')) try {
        const g = opts.TownLife.person(THREE, { people: opts.people, role: 'worker', seed: 71, built: true });
        g.position.set(...S.people.guard.at); g.rotation.y = S.people.guard.yaw * D2R; group.add(g); st.guard = g;
      } catch (e) { /* nobody at the gate */ }
    }

    /* ---- the rooms */
    const hemi = new THREE.HemisphereLight(LS.hemi.sky, LS.hemi.ground, 0.4); holder.add(hemi);
    const pool = Array.from({ length: opts.phone ? LS.pool.phone : LS.pool.desk }, () => { const l = new THREE.PointLight(LS.fire.colour, 0, LS.fire.distanceM, LS.fire.decay); holder.add(l); return l; });
    const hand = new THREE.PointLight(LS.torch.colour, 0, LS.torch.distanceM, LS.torch.decay); scene.add(hand);
    const lamps = [];
    let shafts = [];
    function surround() {
      if (!opts.renderer || !THREE.PMREMGenerator) return;
      try {
        const es = new THREE.Scene(), g = new THREE.SphereGeometry(10, 24, 12), top = new THREE.Color(LS.env.top), bot = new THREE.Color(LS.env.bottom), col = [], p = g.attributes.position;
        for (let i = 0; i < p.count; i++) { const k = (new V3().fromBufferAttribute(p, i).normalize().y + 1) / 2, c = bot.clone().lerp(top, k * k); col.push(c.r, c.g, c.b); }
        g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); es.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
        const pm = new THREE.PMREMGenerator(opts.renderer); scene.environment = pm.fromScene(es, 0.03).texture; pm.dispose();
      } catch (e) { /* no surround: the lights alone */ }
    }
    /** A shaft of daylight from a window: crossed sheets, brightest at the glass. */
    function shaft(room, at, dir) {
      const cv = document.createElement('canvas'); cv.width = 32; cv.height = 64; const c = cv.getContext('2d'), im = c.createImageData(32, 64);
      for (let y = 0; y < 64; y++) for (let x = 0; x < 32; x++) { const u = Math.sin((x / 31) * Math.PI), v = 1 - y / 63, k = (y * 32 + x) * 4; im.data[k] = 255; im.data[k + 1] = 240; im.data[k + 2] = 210; im.data[k + 3] = 255 * Math.pow(u, 1.5) * Math.pow(v, 1.2); }
      c.putImageData(im, 0, 0); const map = new THREE.CanvasTexture(cv);
      const g = new THREE.Group(), long = at[1] - rooms.get(room).floor + 1.2, d = new V3(dir[0], -1, dir[1]).normalize();
      for (const t of [0, 90]) { const m = new THREE.Mesh(new THREE.PlaneGeometry(1.7, long / -d.y), new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, opacity: 0 })); m.rotation.y = t * D2R; g.add(m); }
      g.position.set(...at).addScaledVector(d, long / -d.y / 2); g.quaternion.setFromUnitVectors(new V3(0, -1, 0), d); g.userData.room = room; holder.add(g); return g;
    }
    function dressIn(root) {
      root.updateMatrixWorld(true);
      root.traverse((o) => {
        if (o.name) N[o.name] = o;
        if (!o.isMesh) return;
        o.castShadow = o.receiveShadow = false;
        if (o.material) o.material.envMapIntensity = LS.env[o.material.name] === undefined ? 0.4 : LS.env[o.material.name];
      });
      for (const [k, o] of Object.entries(N)) {
        const m = /^(flame|candle|glim)_([a-z]+)_/.exec(k); if (!m) continue;
        const at = o.position.toArray();
        if (m[1] === 'glim') lamps.push({ room: m[2], at, day: true });
        else { const big = m[1] === 'flame' ? (S.hearths.includes(k) ? 1.1 : 0.42) : 0.13; fire(holder, ...at, big, m[2]); if (m[1] === 'flame') lamps.push({ room: m[2], at: [at[0], at[1] + 0.35, at[2]], big: S.hearths.includes(k) ? LS.hearthTimes : 1, seed: lamps.length * 2.1 }); }
      }
      for (const [k, o] of Object.entries(N)) if (k.startsWith('glass_')) o.traverse((q) => { if (q.isMesh) { q.material = new THREE.MeshBasicMaterial({ map: q.material.map, side: THREE.DoubleSide, vertexColors: !!q.geometry.attributes.color }); M[k] = q.material; } });
      for (const [room, list] of Object.entries(S.shafts)) for (const [at, dir] of list) shafts.push(shaft(room, at, dir));
      for (const k of ['bookcase', 'tun', 'lid', 'slab', 'cat', 'bellrope']) if (N[k]) N[k].userData.rest = { p: N[k].position.clone(), r: N[k].rotation.clone() };
      holder.add(root);
      for (const f of opts.furniture || []) { N[f.name] = f.make(THREE); N[f.name].userData.rooms = f.rooms; holder.add(N[f.name]); }   // what else stands in a room: the library's reading stand (P-123)
      const stand = (key, role) => { const q = S.people[key]; try { const g = opts.TownLife.person(THREE, { people: opts.people, role, seed: q.seed, built: true, ...(q.dress ? { dress: q.dress } : {}) }); g.position.set(...q.at); g.rotation.y = q.yaw * D2R; g.userData.rooms = q.rooms; indoorCloth(g); if (q.scale) g.scale.multiplyScalar(q.scale); holder.add(g); N[`who_${key}`] = g; } catch (e) { /* an empty room */ } };
      for (const [id, key, role] of [['hall', 'lord', 'leader'], ['kitchen', 'cook', 'worker']]) if (!folk(holder, id, () => st.at && !st.at.out && S.people[key].rooms.some((x) => st.seen.has(x)))) stand(key, role);
      show('hall');
    }
    /** People are painted for the open world's light; in here the light is worked out the long way, so their colours are turned to match. */
    function turned(m) {
      const hex = m.userData.hex, k = new THREE.MeshStandardMaterial({ map: m.map || null, bumpMap: m.bumpMap || null, bumpScale: m.bumpScale, roughness: m.roughness, metalness: m.metalness, side: m.side, vertexColors: !!m.vertexColors });
      k.color.copy(m.color); if (hex === undefined) { k.color.convertSRGBToLinear(); return k; }
      const c = new THREE.Color(hex), most = Math.max(c.r, c.g, c.b) || 1, by = Math.max(m.color.r, m.color.g, m.color.b) / most;   // a cloth's drawing is grey and its colour is raised to suit
      k.color.copy(c.convertSRGBToLinear()).multiplyScalar(by); return k;
    }
    function indoorCloth(g) {
      const had = new Map(), of = (m) => { if (!had.has(m)) had.set(m, turned(m)); return had.get(m); };
      g.traverse((o) => { if (o.isMesh) o.material = Array.isArray(o.material) ? o.material.map(of) : of(o.material); });
    }
    /** Only the room you are in and those you can see from it are drawn. */
    function show(room) {
      const r = rooms.get(room); if (!r || r.out) return;
      st.room = room; st.seen = new Set([room, ...(r.sees || [])]);
      for (const [k, o] of Object.entries(N)) {
        const m = /^(?:room|glass)_([a-z]+)$/.exec(k) || /^suit_\d_([a-z]+)$/.exec(k);
        if (m) o.visible = st.seen.has(m[1]);
        else if (k.startsWith('who_') || k.startsWith('put_')) o.visible = o.userData.rooms.some((x) => st.seen.has(x));
        else if (S.with[k]) o.visible = S.with[k].some((x) => st.seen.has(x));
      }
      for (const f of fires) if (rooms.has(f.room) && !rooms.get(f.room).out) f.s.visible = f.g.visible = st.seen.has(f.room);
      for (const g of shafts) g.visible = st.seen.has(g.userData.room);
      sync(st.view);
    }
    /** What the table says of it (docs/js/keep.js view): which ways are open, what has been found, whether the beacon burns. */
    function sync(v) {
      st.view = v || {}; const f = st.view.find || {};
      if (st.beacon) st.beacon.s.visible = st.beacon.g.visible = st.halo.visible = !!st.view.beacon;
      if (!st.ready) return;
      const seen = (k) => (S.with[k] || []).some((x) => st.seen.has(x));
      N.coins.visible = !f.box && seen('coins');
      N.kittens.visible = seen('kittens') && !!st.view.torch; N.eyes.visible = seen('eyes');
      for (const k of ['ring', 'cup']) { const p = st.show === k && st.showAt; N[k].visible = !!p; if (p) N[k].position.set(...p); }
    }

    (async () => {
      surround();
      try { dressOut((await got(`${opts.base}castle.glb`)).scene); st.outside = true; sync(st.view); if (opts.onOutside) opts.onOutside(); } catch (e) { st.failed = true; st.why = String(e && e.message); }
    })();
    /** You are near enough to go in: the rooms are sent for, once. */
    async function near() {
      if (st.sent || !st.outside) return; st.sent = true;
      try { dressIn((await got(`${opts.base}castle-interior.glb`)).scene); st.ready = true; sync(st.view); show(st.room); const w = st.wait; st.wait = []; for (const f of w) f(); } catch (e) { st.failed = true; st.why = String(e && e.message); }
    }

    /* ---- the frame */
    const ease = (o, k, to, dt, rate) => { o[k] = (o[k] || 0) + ((to ? 1 : 0) - (o[k] || 0)) * Math.min(1, dt * (rate || 1.6)); return o[k]; };
    function burn(dt) {
      for (const f of fires) { if (!f.s.visible) continue; const k = flick(st.t * (f.big > 1 ? 0.8 : 1), f.seed); f.s.scale.set(f.big * 0.62 * (0.9 + 0.12 * k), f.big * (0.78 + 0.24 * k), 1); f.g.material.opacity = 0.5 * k; }
    }
    /** Out of doors, every frame it can be seen: pennants, the gate torches by dark, the beacon. */
    function outdoors(dt, dark, wind) {
      if (!st.outside || !group.visible) return;
      st.t += dt; st.dark = dark;
      for (let i = 0; i < 3; i++) if (O[`pennant_${i}`]) O[`pennant_${i}`].rotation.y = (S.moves.flagDeg * Math.sin(st.t * 1.7 + i * 2.1) + S.moves.flagDeg * 0.4 * Math.sin(st.t * 4.3 + i)) * D2R;
      for (const f of fires) if (f.room === 'gate') { f.s.visible = f.g.visible = dark > 0.25; }
      const lit = clamp((dark - 0.25) * 2.5, 0, 1); st.lit.opacity = lit; for (const w of st.warm) { w.m.visible = w.g.visible = lit > 0; w.g.material.opacity = 0.3 * lit; }
      if (st.halo && st.halo.visible) st.halo.material.opacity = st.at ? 0 : (0.15 + 0.5 * lit) * flick(st.t * 0.8, 3);   // seen from afar only
      if (st.at && st.at.out) burn(dt); else for (const f of fires) if (f.room === 'gate' || f.room === 'beacon') { const k = flick(st.t, f.seed); f.g.material.opacity = 0.5 * k; }
    }
    /** Indoors, every frame. `ctx.light`: how much day there is. */
    function update(dt, ctx) {
      st.t += dt; if (!st.ready) return;
      const day = st.day = clamp(ctx.light === undefined ? 1 : ctx.light, 0, 1) * (1 - 0.35 * (ctx.overcast || 0)), r = rooms.get(st.room), low = LS.rooms[st.room] || {};
      hemi.intensity = (low.fill === undefined ? LS.hemi.at : low.fill) * (low.under ? 1 : 0.55 + 0.45 * day);
      scene.background.copy(new THREE.Color(LS.night).lerp(new THREE.Color(LS.sky), low.under ? 0 : day));
      /* the nearest few lamps are real lights; the rest only glow */
      inv.copy(holder.matrix).invert(); const me = ctx.camera.position.clone().applyMatrix4(inv);
      const near = lamps.filter((l) => st.seen.has(l.room)).map((l) => ({ l, d: Math.hypot(l.at[0] - me.x, (l.at[1] - me.y) * 1.5, l.at[2] - me.z) + (l.room === st.room ? 0 : 6) - (l.big > 1 ? 3 : 0) })).sort((a, b) => a.d - b.d);
      pool.forEach((p, i) => {
        const q = near[i]; if (!q) { p.intensity = 0; return; }
        const l = q.l; p.position.set(...l.at);
        const fade = i === pool.length - 1 && near[i + 1] ? clamp((near[i + 1].d - q.d) / 1.5, 0.15, 1) : 1;
        if (l.day) { p.color.set(low.under ? LS.cold.colour : LS.window.colour); p.intensity = (low.under ? LS.cold.intensity : LS.window.intensity * day) * fade; p.distance = LS.window.distanceM; } else { p.color.set(LS.fire.colour); p.intensity = LS.fire.intensity * (low.torch || 1) * (l.big || 1) * flick(st.t, l.seed) * fade; p.distance = LS.fire.distanceM * Math.sqrt(l.big || 1); }
      });
      const torch = !!st.view.torch; hand.intensity = torch ? LS.torch.intensity * (low.under ? LS.torch.under : 1) * flick(st.t, 5) : 0;
      if (torch) { const d = ctx.camera.getWorldDirection(new V3()); hand.position.copy(ctx.camera.position).addScaledVector(d, 0.4); hand.position.y -= 0.15; }
      for (const m of Object.values(M)) m.color.setScalar(LS.glass.night + (LS.glass.day - LS.glass.night) * day);
      for (const g of shafts) if (g.visible) for (const m of g.children) m.material.opacity = LS.shaft * day;
      burn(dt);
      /* the pieces that move */
      const mv = S.moves, b = N.bookcase, t = N.tun, l = N.lid, s = N.slab;
      b.rotation.y = b.userData.rest.r.y + ease(b.userData, 'k', st.view.bookcase, dt) * mv.bookcaseDeg * D2R;
      t.rotation.y = t.userData.rest.r.y + ease(t.userData, 'k', st.view.tun, dt) * mv.tunDeg * D2R;
      l.rotation.x = l.userData.rest.r.x + ease(l.userData, 'k', (st.view.find || {}).box, dt) * mv.lidDeg * D2R;
      const up = ease(s.userData, 'k', (st.view.searched || []).includes('stone_0'), dt); s.position.set(s.userData.rest.p.x + mv.slab[0] * up, s.userData.rest.p.y + mv.slab[1] * Math.sin(up * Math.PI) + mv.slab[2] * up, s.userData.rest.p.z);
      if (st.bell) { st.bell = Math.max(0, st.bell - dt / 3); N.bellrope.position.y = N.bellrope.userData.rest.p.y - 0.35 * Math.abs(Math.sin(st.bell * 14)) * st.bell; }
      if (st.show && N[st.show].visible) N[st.show].rotation.y = st.t * 1.4;
      const w = N.who_lord, c = N.who_cook; for (const q of [w, c]) if (q && q.visible && opts.TownLife.animate) opts.TownLife.animate(q, { walking: false }, dt);
    }
    function render(renderer, camera) {
      const tm = renderer.toneMapping, te = renderer.toneMappingExposure; if (THREE.ACESFilmicToneMapping !== undefined) { renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = LS.exposure * ((LS.rooms[st.room] || {}).under ? LS.under : 1); }
      renderer.render(scene, camera); renderer.toneMapping = tm; renderer.toneMappingExposure = te;
    }
    scene.background = new THREE.Color(LS.night);

    /* ---- where you are, and what E is at */
    /** Take your place at a spot in the castle's own metres. */
    function stand(p) { st.at = { x: p.x, y: p.y, z: p.z, out: p.out, room: p.room }; if (!p.out) show(p.room); return st.at; }
    function walk(x, z) {
      const was = st.at, s = W.step(was, x, z, st.view);
      if (!s.out && was.out && !st.ready) return was;   // the rooms are not here yet: the door waits
      st.at = s; if (!s.out && (s.room !== st.room || s.door)) show(s.room);
      return s;
    }
    function reach(camera) {
      if (!st.at || !st.outside) return null; inv.copy(holder.matrix).invert();
      const c = camera.position.clone().applyMatrix4(inv), look = camera.getWorldDirection(new V3()).transformDirection(inv), R = S.reach; let best = null;
      const tryIt = (x, kind) => {
        if (x.room !== st.at.room) return;
        if (x.when === false) return;
        const d = new V3(...x.at).sub(c), far = Math.hypot(d.x, d.z), off = d.normalize().angleTo(look) / D2R, m = x.m || R.m, deg = x.deg || R.deg;
        /* what is at your feet or against your chest counts from any angle that faces it */
        const wide = far < 1.4 ? deg * 1.7 : deg;
        if (far < m && off < wide && (!best || off / wide + far / m < best.off)) best = { off: off / wide + far / m, x, kind };
      };
      for (const x of C.spots) if (S.gone[x.id] ? !(st.view[S.gone[x.id]]) : true) tryIt(x, 'spot');
      for (const x of C.ladders) tryIt(x, 'ladder');
      if (!best) return null;
      const x = best.x;
      if (best.kind === 'ladder') return { kind: 'castle', do: 'ladder', id: x.id, name: x.name };
      return { kind: 'castle', do: x.do, id: x.id, name: global.Keep && global.Keep.nameOf ? global.Keep.nameOf(x, st.view) : x.name };
    }
    const spotOf = (id) => C.spots.find((s) => s.id === id) || null;
    function climb(id) {
      const j = C.ladders.find((x) => x.id === id); if (!j) return null;
      const out = !!j.out, s = W.stand(j.to[0], j.to[2], j.to[1], out, st.view);
      return { x: j.to[0], y: j.to[1], z: j.to[2], out, room: s ? s.room : j.room, yaw: j.yaw * D2R };
    }

    return {
      scene, holder, group, picks, spec: { organ: false }, words: C.words, reach, walk, stand, climb, update, render, outdoors, sync, show, spotOf, walker: W,
      get room() { const r = rooms.get(st.room) || {}; return { inner: r.size || [8, 8], h: r.h || 5 }; },
      get ready() { return st.ready; }, get outside() { return st.outside; }, get failed() { return st.failed; }, get at() { return st.at; },
      onReady(cb) { if (st.ready) cb(); else if (!st.failed) st.wait.push(cb); },
      /** Stand it on its place: `level` is the height of the pad. */
      /** Its own banks and slopes in the land's material, or, given nothing, as they were made (docs/js/groundform.js earth). */
      wear(m) { st.land = m || null; if (st.wear) st.wear(st.land); },
      place(s) { mat.makeRotationY(s.yaw).setPosition(s.x, s.level + S.site.overPadM, s.z); group.matrix.copy(mat); holder.matrix.copy(mat); group.updateMatrixWorld(true); holder.updateMatrixWorld(true); },
      matrix: mat, near, get view() { return st.view; },
      quit() { st.at = null; st.show = null; },
      ring() { st.bell = 1; },
      /** Hold a find up in front of whatever hid it. */
      hold(what, spot) { const x = spotOf(spot); st.show = what; if (what && x) { const y = x.at[1] + (what === 'cup' ? 0.55 : 0.1), k = what === 'ring' && st.at ? 0.35 : 0; st.showAt = [x.at[0] + ((st.at ? st.at.x : x.at[0]) - x.at[0]) * k, y, x.at[2] + ((st.at ? st.at.z : x.at[2]) - x.at[2]) * k]; } sync(st.view); },
      name: (id) => (rooms.get(id) || {}).name || '',
      state: () => ({ kind: 'castle', ready: st.ready, outside: st.outside, failed: st.failed, why: st.why, at: st.at, room: st.at && st.at.room, open: { bookcase: !!st.view.bookcase, tun: !!st.view.tun }, lights: pool.filter((p) => p.intensity > 0).length, nodes: Object.keys(N).length }),
    };
  }

  global.Castle = { on, walker, site, create };
  if (typeof module !== 'undefined' && module.exports) module.exports = global.Castle;
})(typeof window !== 'undefined' ? window : globalThis);
