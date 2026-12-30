/**
 * The people in a room you walk into: students at the University's experiments, readers in the Library.
 *
 * Nobody is stood by hand. data/college.json says which thing a group gathers at and what each of them is doing;
 * `place` works out where they stand from the same floor you walk on (docs/js/castle.js walker): near the thing and
 * facing it, clear of every door, of the way you walk to each thing, and of the place you stand to use it. A seat is a
 * fact about the furniture, listed beside the rooms. tools/check-college.mjs runs `place` and walks the rooms with them in.
 *
 * `build` makes one: the town's own person (docs/js/townlife.js), bent at the knees and elbows into a pose, then joined
 * into a few pieces so that a full room is quick to draw. Only the head moves afterwards. Looks and words only.
 *
 * With the extras on (components.json personModel.heroes.extras, TownLife.extras) they are sculpted people instead: `pose`
 * bends the model's own bones into the same poses, and the code-drawn one stands in only where a file is late.
 */
(function (global) {
  'use strict';
  const D2R = Math.PI / 180, clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  /** Is it on? `live` in the data, or ?crowd=on / off in the address. */
  function on(spec) {
    let asked = null; try { asked = new URLSearchParams(global.location.search).get('crowd'); } catch (e) { /* no address: a test */ }
    return !!spec && (asked === 'on' || (asked !== 'off' && !!spec.live));
  }

  /* ------------------------------------------------------------ where they stand */

  /** Everywhere you can walk in house H, on a grid, and the way you came to each place. */
  function floor(H, C) {
    const W = global.Castle.walker({ rooms: H.rooms, step: C.step, zones: H.zones, blocks: H.blocks, doors: H.doors }), G = C.crowd.gridM;
    const out0 = !!H.rooms.find((r) => r.id === H.start).out, q = W.stand(H.enterAt[0], H.enterAt[1], 0, out0);
    const key = (s) => `${s.room}|${Math.round(s.x / G)}|${Math.round(s.z / G)}|${Math.round(s.y)}`, seen = new Map(), go = [];
    const add = (s, from) => {   // the shorter way to a place wins
      const k = key(s), was = seen.get(k), long = from ? from.long + Math.hypot(s.x - from.x, s.z - from.z) : 0;
      if (!was) { s.from = from; s.long = long; seen.set(k, s); go.push(s); } else if (long < was.long - 1e-6) { was.from = from; was.long = long; go.push(was); }
    };
    if (q) add({ x: H.enterAt[0], z: H.enterAt[1], y: q.y, out: out0, room: H.start }, null);
    for (let i = 0; i < go.length; i++) {
      const a = go[i];
      for (const [dx, dz] of [[G, 0], [-G, 0], [0, G], [0, -G], [G, G], [G, -G], [-G, G], [-G, -G]]) {
        const s = W.step(a, a.x + dx, a.z + dz, null); if (!s.door && (Math.abs(s.x - a.x - dx) > 1e-6 || Math.abs(s.z - a.z - dz) > 1e-6)) continue;   // it slid: not that way
        add({ x: s.x, y: s.y, z: s.z, out: !!s.out, room: s.room }, a);
      }
      for (const l of H.ladders) if (a.room === l.room && Math.abs(a.y - l.y) < 1 && Math.hypot(a.x - l.at[0], a.z - l.at[2]) < 1.6) { const p = W.stand(l.to[0], l.to[2], l.to[1], false, null); if (p) add({ x: l.to[0], z: l.to[2], y: p.y, out: false, room: p.room }, a); }
    }
    return { W, cells: [...seen.values()] };
  }

  /** Who is where in house H: [{ group, n, do, room, x, y, z, yaw, seat, small, look }]. The same answer every time. */
  function place(H, C) {
    const S = C.crowd, K = S.clear, { cells } = floor(H, C), far = (a, x, z) => Math.hypot(a.x - x, a.z - z), level = (a, y) => Math.abs(a.y - y) < 1;
    const base = (room) => H.zones.find((z) => z.room === room).y;
    /* the place you use each thing from, and the way you walk there */
    const front = new Map(), ways = [];
    for (const s of [...H.spots, ...H.ladders]) {
      const y = s.y === undefined ? base(s.room) : s.y, side = (H.crowd.find((g) => g.of === s.id) || {}).side; let best = null, d = Infinity;
      for (const c of cells) if (c.room === s.room && level(c, y)) { if (side && (c.x - s.at[0]) * side[0] + (c.z - s.at[2]) * side[1] <= 0) continue; const e = far(c, s.at[0], s.at[2]); if (e < d - 1e-6) { d = e; best = c; } }
      if (!best) continue; front.set(s.id, best); for (let c = best; c; c = c.from) ways.push(c);
    }
    const doors = H.doors.flatMap((d) => [d.outAt, d.inAt]).map(([x, y, z]) => ({ x, y, z })), folk = [], taken = new Set();
    const clear = (c, room, k) => !ways.some((w) => w.room === room && level(w, c.y) && far(w, c.x, c.z) < k)
      && !doors.some((w) => level(w, c.y) && far(w, c.x, c.z) < K.door) && !folk.some((w) => w.room === room && level(w, c.y) && far(w, c.x, c.z) < K.each * Math.min(w.small, c.small || 1));
    H.crowd.forEach((g, gi) => {
      const spot = H.spots.find((s) => s.id === g.of), zone = H.zones.find((z) => z.id === g.along), room = (spot || zone).room, y = spot ? (spot.y === undefined ? base(room) : spot.y) : zone.y;
      g.people.forEach((p, n) => {
        const put = (c, yaw, look, seat) => folk.push({ group: gi, n, do: p.do, small: p.small || 1, room, x: c.x, y: c.y, z: c.z, yaw, look, seat });
        if (p.sit) {
          const near = H.seats.map((q, i) => ({ q, i, d: spot ? Math.hypot(q.at[0] - spot.at[0], q.at[2] - spot.at[2]) : 0 })).filter(({ q, i }) => q.room === room && !taken.has(i) && (!p.of || q.kind === p.of) && clear({ x: q.at[0], y, z: q.at[2], small: p.small }, room, K.seat)).sort((a, b) => a.d - b.d || a.i - b.i)[0];
          if (!near) return; const q = near.q; taken.add(near.i); put({ x: q.at[0], y, z: q.at[2] }, Math.atan2(q.to[0] - q.at[0], q.to[1] - q.at[2]) / D2R, spot ? spot.at : null, q.at[1]); return;
        }
        let best = null, least = Infinity;
        for (const c of cells) {
          if (c.room !== room || !level(c, y)) continue; let cost, yaw, look = null;
          if (zone) {   // along a wall of books, face to it: the slanting walls first, since the straight ones have the archways
            const r = zone.ring, w = Math.round(Math.atan2(c.x - r[0], c.z - r[1]) / D2R / 45) * 45, out = Math.max(Math.abs(c.x - r[0]), Math.abs(c.z - r[1]), (Math.abs(c.x - r[0]) + Math.abs(c.z - r[1])) * Math.SQRT1_2);
            if (r[3] - out > S.shelfM) continue; yaw = w; cost = (w % 90 ? 0 : 3) + Math.abs(Math.sin((Math.atan2(c.x - r[0], c.z - r[1]) / D2R - w) * D2R)) * 2 - Math.min(3, ...folk.filter((f) => f.room === room && level(f, c.y)).map((f) => far(c, f.x, f.z))) * 0.3;
          } else {   // round a thing, face to it: beside where you would stand, a little further off
            const f = front.get(spot.id), d = far(c, spot.at[0], spot.at[2]), d0 = far(f, spot.at[0], spot.at[2]); const R = g.ringM || S.ringM; if (d < R[0] || d > R[1] || far(c, f.x, f.z) < K.front) continue;
            const a = Math.atan2(c.x - spot.at[0], c.z - spot.at[2]) - Math.atan2(f.x - spot.at[0], f.z - spot.at[2]), turn = Math.abs(Math.atan2(Math.sin(a), Math.cos(a))) / D2R;
            if (turn < S.turnDeg[0]) continue; cost = Math.abs(d - Math.max(R[0], d0 + 0.2)) + Math.max(0, turn - S.turnDeg[1]) / 60; yaw = Math.atan2(spot.at[0] - c.x, spot.at[2] - c.z) / D2R; look = spot.at;
          }
          if (cost < least - 1e-6 && clear(c, room, K.way)) { least = cost; best = { c, yaw, look }; }
        }
        if (best) put(best.c, best.yaw, best.look, null);
      });
    });
    return folk;
  }
  /** What you walk round: one small block a person. */
  const blocks = (folk, C) => folk.map((f) => { const h = C.crowd.halfM * Math.max(0.8, f.small), k = f.seat ? 0.16 : 0, x = f.x + Math.sin(f.yaw * D2R) * k, z = f.z + Math.cos(f.yaw * D2R) * k; return { room: f.room, y: f.y, rects: [[x - h, x + h, z - h, z + h]] }; });

  /* ------------------------------------------------------------ one of them */

  /** What lies past a knee or an elbow, on a joint of its own. */
  function joint(THREE, limb, at) { const j = new THREE.Group(), low = limb.children.filter((c) => c.userData.low); j.position.copy(at); limb.add(j); for (const c of low) { c.position.sub(at); j.add(c); } return j; }

  /** Join every mesh under `root` (not under `skip`) into one a surface, coloured corner by corner, in `into`'s own frame. */
  function weld(THREE, root, into, skip, mats, thin) {
    const lots = new Map(), inv = new THREE.Matrix4().copy(into.matrixWorld).invert(), m4 = new THREE.Matrix4(), n3 = new THREE.Matrix3(), v = new THREE.Vector3(), col = new THREE.Color();
    (function each(o) {
      if (o === skip) return; for (const c of o.children) each(c); if (!o.isMesh) return;
      const m = o.material, u = m.userData || {}, s = ({ cloth: 'cloth', leather: 'leather', fur: 'fur', paper: 'paper' })[u.surface] || 'skin', g = thin(o.geometry), P = g.attributes.position, Q = g.attributes.normal, U = g.attributes.uv, I = g.index;
      if (!lots.has(s)) lots.set(s, { p: [], n: [], u: [], c: [], i: [], m }); const L = lots.get(s), from = L.p.length / 3; if (u.surface) L.m = m;
      if (u.hex === undefined) col.copy(m.color).convertSRGBToLinear(); else { col.set(u.hex); const by = Math.max(m.color.r, m.color.g, m.color.b) / (Math.max(col.r, col.g, col.b) || 1); col.convertSRGBToLinear().multiplyScalar(by); }   // as docs/js/college.js does for the scholar
      m4.multiplyMatrices(inv, o.matrixWorld); n3.getNormalMatrix(m4);
      for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i).applyMatrix4(m4); L.p.push(v.x, v.y, v.z); v.fromBufferAttribute(Q, i).applyMatrix3(n3).normalize(); L.n.push(v.x, v.y, v.z); L.u.push(U ? U.getX(i) : 0, U ? U.getY(i) : 0); L.c.push(col.r, col.g, col.b); }
      if (I) for (let i = 0; i < I.count; i++) L.i.push(from + I.getX(i)); else for (let i = 0; i < P.count; i++) L.i.push(from + i);
    })(root);
    for (const [s, L] of lots) {
      if (!mats.has(s)) mats.set(s, new THREE.MeshStandardMaterial({ map: L.m.map || null, bumpMap: L.m.bumpMap || null, bumpScale: L.m.bumpScale, roughness: s === 'paper' ? 0.85 : L.m.roughness, metalness: 0, vertexColors: true, side: s === 'cloth' ? THREE.DoubleSide : THREE.FrontSide }));
      const g = new THREE.BufferGeometry(); for (const [k, a, w] of [['position', L.p, 3], ['normal', L.n, 3], ['uv', L.u, 2], ['color', L.c, 3]]) g.setAttribute(k, new THREE.Float32BufferAttribute(a, w)); g.setIndex(L.i);
      const o = new THREE.Mesh(g, mats.get(s)); o.castShadow = o.receiveShadow = true; into.add(o);
    }
  }

  /* ------------------------------------------------------------ one of them, sculpted */

  /** The bones a pose moves, by the skeleton's own names. */
  const BONES = ['pelvis', 'spine_02', 'neck_01', 'Head', ...['l', 'r'].flatMap((s) => ['upperarm', 'lowerarm', 'hand', 'thigh', 'calf', 'foot', 'ball', 'index_01', 'index_02', 'index_03'].map((b) => `${b}_${s}`))];
  /**
   * Bend a sculpted person into pose `P` (data/college.json crowd.poses) for the place `f`. `g`: the person, standing at rest and
   * unturned; every angle means what it means for the code-drawn figure. Returns { neck, spine, hands, up }.
   */
  function pose(THREE, g, root, P, f) {
    const V3 = THREE.Vector3, Q4 = THREE.Quaternion, B = {}, at = (b) => b.getWorldPosition(new V3()), turned = (b) => b.getWorldQuaternion(new Q4());
    root.traverse((o) => { if (o.isBone && BONES.includes(o.name)) B[o.name] = o; }); g.updateMatrixWorld(true);
    /* turn a bone, in the figure's own frame, by q */
    const turn = (b, q) => { const up = turned(b.parent); b.quaternion.copy(up.clone().invert().multiply(q).multiply(up).multiply(b.quaternion)); b.updateMatrixWorld(true); };
    const aim = (b, to, dir) => turn(b, new Q4().setFromUnitVectors(at(to).sub(at(b)).normalize(), dir.clone().normalize()));
    const X = new V3(1, 0, 0), about = (axis, deg) => new Q4().setFromAxisAngle(axis, deg * D2R);
    turn(B.spine_02, about(X, P.lean || 0));
    for (const n of ['l', 'r']) {
      const arm = B[`upperarm_${n}`], low = B[`lowerarm_${n}`], hand = B[`hand_${n}`], s = at(arm).x > 0 ? 1 : -1, [fwd, out, bend, turnIn] = P.arms[s > 0 ? 1 : 0], down = new V3(0, -1, 0);
      const q = new Q4().setFromEuler(new THREE.Euler(-fwd * D2R, -s * turnIn * D2R, s * out * D2R)), palm = turned(low).invert().multiply(turned(hand));
      aim(arm, low, down.clone().applyQuaternion(q)); aim(low, hand, down.clone().applyQuaternion(new Q4().setFromEuler(new THREE.Euler(-bend * D2R, 0, 0))).applyQuaternion(q)); hand.quaternion.copy(palm); hand.updateMatrixWorld(true);
      if (f.do === 'point' && s > 0) for (const k of ['01', '02', '03']) { const b = B[`index_${k}_${n}`]; if (b && b.children[0]) aim(b, b.children[0], at(hand).sub(at(low))); }
    }
    let up = 0;
    if (f.seat) {
      const hipY = (at(B.thigh_l).y + at(B.thigh_r).y) / 2, floor = at(B.foot_l).y, thigh = at(B.calf_l).distanceTo(at(B.thigh_l)), shin = at(B.foot_l).distanceTo(at(B.calf_l)), hip = f.seat + thigh * 0.24, small = shin < 0.27 && f.seat < 0.3, low = small || f.seat < (thigh + shin) * 0.35;   // small: a little one on a cushion wider than their thighs
      up = hip - hipY;
      for (const n of ['l', 'r']) {
        const a = B[`thigh_${n}`], k = B[`calf_${n}`], t = B[`foot_${n}`], s = at(a).x > 0 ? 1 : -1, sole = turned(t), c = clamp((hip - shin - floor) / thigh, -0.25, 0.7);
        const go = low ? new V3(s * 0.42, 0.12, 1).normalize() : new V3(s * 0.1, -c, Math.sqrt(1 - c * c)).normalize(); aim(a, k, go);
        const fall = low ? clamp((hip + go.y * thigh - floor * 1.2 - 0.04) / shin, -1, small ? 0.55 : 0.86) : 1;   // a foot clears the soft shade on the floor (0.03)
        aim(k, t, low ? new V3(-s * 0.35, -fall, Math.sqrt(Math.max(0.01, 1 - fall * fall))) : new V3(0, -1, 0.02));
        const was = turned(t); turn(t, sole.multiply(was.invert())); if (low) turn(t, about(X, -35));
      }
    }
    g.updateMatrixWorld(true);
    const still = (b) => ({ b, q: b.quaternion.clone(), up: turned(b.parent) });
    return { neck: [still(B.neck_01), still(B.Head)], spine: still(B.spine_02), hands: [at(B.hand_l), at(B.hand_r)], face: at(B.Head), up };
  }
  const _q = [], _e = [];
  /** Turn a bone kept by `pose` by (x, y, z), in the figure's own frame, from how the pose left it. */
  function sway(THREE, k, x, y, z) { const q = _q[0] || (_q[0] = new THREE.Quaternion()), e = _e[0] || (_e[0] = new THREE.Euler()); q.setFromEuler(e.set(x, y, z, 'YXZ')); k.b.quaternion.copy(k.up).invert().multiply(q).multiply(k.up).multiply(k.q); }

  /** A maker of people for one house. `opts`: { TownLife, BodyForm, crowd (the data), shade (a soft dark spot, painted), people (whose town it is), peoples (data/peoples.json) } */
  function maker(THREE, opts) {
    const S = opts.crowd, BF = opts.BodyForm, mats = new Map(), geos = new Map();
    const spare = (k, f) => { if (!geos.has(k)) geos.set(k, f()); return geos.get(k); };
    /* a rounded part of a person in a crowd needs fewer sides than one you meet out of doors */
    const thin = (fine) => (g) => { const p = g.parameters || {}, [w, h] = fine ? S.sides.head : S.sides.body; return g.type === 'SphereGeometry' ? spare(`s${w}`, () => new THREE.SphereGeometry(p.radius, w, h)) : g.type === 'CylinderGeometry' && p.openEnded ? spare(`c${w}|${p.radiusTop}`, () => new THREE.CylinderGeometry(p.radiusTop, p.radiusBottom, p.height, w, 1, true)) : g; };
    /* the dark under them: without it they float */
    const shade = opts.shade ? { g: new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), m: new THREE.MeshBasicMaterial({ map: opts.shade, transparent: true, depthWrite: false, fog: false }) } : null;
    const plain = (hex, surface) => { const m = new THREE.MeshStandardMaterial({ color: hex }); m.userData = { hex, surface }; return m; };

    /** A book lying open, 1 across, facing +z, its spine upright. */
    function book(size, cover) {
      const g = new THREE.Group();
      for (const q of [-1, 1]) for (const [w, h, d, z, m] of [[0.5, 0.72, 0.03, 0, plain(cover, 'leather')], [0.47, 0.66, 0.05, 0.035, plain(S.page, 'paper')]]) { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(q * w * 0.48, 0, z + 0.075); o.rotation.y = -q * 0.3; g.add(o); }
      g.scale.setScalar(size); return g;
    }

    const pick = (seed, k, list) => list[Math.floor(((Math.sin(seed * 12.9898 + k * 78.233) * 43758.5453) % 1 + 1) % 1 * list.length)];
    /* two in three are the town's own people; the rest have come from further off, since the doors are open to all */
    const whose = (f, seed) => { const others = opts.peoples.map((q) => q.id).filter((p) => p !== opts.people); return seed % 3 === 2 && f.small === 1 ? others[Math.floor(seed / 3) % others.length] : opts.people; };
    const X = opts.TownLife.extras && opts.TownLife.extras(), met = { rooms: 0, children: 0 }, order = {}; let first = null;
    /** Which extra: the people of the rooms first and then those of the street, each list from a place of this house's own, so that nobody is in it twice while there are enough. */
    const extra = (f, seed) => {
      if (first === null) first = seed; const from = (list) => list.map((_, i) => list[(first + i) % list.length]), kind = f.small < 1 ? 'children' : 'rooms';
      if (!order[kind]) order[kind] = kind === 'children' ? from(X.children) : [...from(X.rooms.filter((x) => !Object.values(X.named).includes(x))), ...from(X.streets.filter((x) => !X.rooms.includes(x)))];
      return order[kind][met[kind]++ % order[kind].length];
    };

    /** A sculpted one at `f`. Their file is asked for when their room is first seen; the code-drawn one stands in after `lateS` seconds without it. */
    function real(f, seed) {
      const P = S.poses[f.do] || S.poses.stand, who = whose(f, seed), one = new THREE.Group(), id = X.people.includes(who) ? extra(f, seed) : null;
      one.position.set(f.x, f.y, f.z); one.rotation.y = f.yaw * D2R; one.userData.room = f.room;
      const q = one.userData.folk = { f, seed, nod: (P.head || 0) * D2R, turn: 0, dip: (P.head || 0) * D2R, headY: f.y + (f.seat ? f.seat + 0.65 : 1.5) * (f.small < 1 ? 0.75 : 1), age: 0 };
      q.ask = () => {
        q.ask = null; const T = opts.TownLife.person(THREE, { people: who, role: 'worker', seed, dress: id ? { model: id } : null, onHero: (root) => {
          const g = root.parent, h = g.userData.person.hero, body = new THREE.Group(), H = g.userData.person.H; for (const c of [...g.children]) if (c !== root) g.remove(c);
          h.act.idle.play(); h.mixer.update((seed * 0.37) % 1); g.position.set(0, 0, 0); g.rotation.set(0, 0, 0); if (g.parent) g.parent.remove(g);
          const R = pose(THREE, g, root, P, f), stuff = new THREE.Group(); g.position.y = R.up; body.add(g);
          if (P.book) { const at = R.hands[0].clone().add(R.hands[1]).multiplyScalar(0.5), b = book(H * P.book, pick(seed, 10, S.covers)); at.y += R.up + H * 0.035; at.z += H * 0.05; b.position.copy(at); stuff.add(b); b.lookAt(R.face.x, R.face.y + R.up, R.face.z - H * 0.02); stuff.updateMatrixWorld(true); weld(THREE, stuff, body, null, mats, (o) => o); }
          if (q.late) { one.remove(q.late); q.late = null; }
          if (shade) { const o = new THREE.Mesh(shade.g, shade.m); o.position.set(0, 0.03, f.seat ? H * 0.08 : 0); o.scale.setScalar(H * 0.62); o.renderOrder = 1; body.add(o); }
          one.add(body); q.R = R; q.headY = f.y + R.up + R.face.y; q.THREE = THREE;
        } }); q.waiting = T;
      };
      q.drawn = () => { const o = drawn(f, seed); o.position.set(0, 0, 0); o.rotation.set(0, 0, 0); one.add(o); return o; };
      return one;
    }
    /** The one who stands at `f` (place), drawn by the code. `seed`: which of them. */
    const build = X ? real : drawn; return build;
    function drawn(f, seed) {
      const any = (list, k) => pick(seed, k, list), P = S.poses[f.do] || {}, who = whose(f, seed), human = who === 'human';
      const skin = any(S.skins, 1), hairs = S.skins.indexOf(skin) >= S.skins.length - 2 ? S.hairs.slice(0, 2) : f.small < 1 ? S.hairs.slice(0, -1) : S.hairs;
      const form = { ...(human ? { skin, hair: any(hairs, 2), beard: f.small === 1 && any([false, false, false, true], 3) } : {}) }, tall = any(S.tall, 4) * f.small, tunic = any(S.tunics, 5);
      const g = opts.TownLife.person(THREE, { people: who, role: 'worker', seed, built: true, dress: { tunic, trousers: any(S.trousers, 6), form } }), p = g.userData.person, H = p.H;
      const knees = p.legs.map((l) => joint(THREE, l, l.userData.joint)), elbows = p.arms.map((a) => joint(THREE, a, a.userData.joint));
      /* a small reader has a bigger head for their size; some wear their hair long */
      if (f.small < 1) p.head.scale.setScalar(1.28);
      if (any([true, false], 7) && !form.beard) { const long = BF.blob(THREE, H * 0.125, H * 0.2, H * 0.06, form.hair || ((opts.peoples.find((q) => q.id === who) || {}).form || {}).hair || S.hairs[0], 'fur'); long.position.set(0, H * 0.045, -H * 0.05); p.head.add(long); }
      /* a scholar's short cape, on some */
      if (f.small === 1 && any([true, false, false], 8)) { const c = BF.blob(THREE, H * 0.29, H * 0.17, H * 0.19, any(S.capes, 9), 'cloth'); c.position.set(0, H * 0.25, -H * 0.005); p.torso.add(c); }

      /* the arms, the back and the neck, in degrees: [forward, out, the elbow, turned in] */
      p.arms.forEach((a, i) => { const s = i ? 1 : -1, [fwd, out, bend, turn] = (P.arms || S.poses.stand.arms)[i]; a.rotation.set(-fwd * D2R, -s * turn * D2R, s * out * D2R); elbows[i].rotation.x = -bend * D2R; });
      p.torso.rotation.x = (P.lean || 0) * D2R; let up = 0;
      if (f.seat) {
        /* hips on the seat, and the knees as high as the shins are long, or feet off the floor on a high stool; on a cushion the legs go out in front */
        const r = p.legH * 0.09, hip = f.seat / tall + r, half = p.legH * 0.5, low = f.seat / tall < half * 0.6, a = low ? Math.acos(clamp((hip - r) / p.legH, 0, 1)) : Math.acos(clamp((hip - half) / half, -0.25, 0.7));
        up = hip - p.legH; p.legs.forEach((l, i) => { l.rotation.x = -a; l.rotation.y = 0; l.rotation.z = (i ? 1 : -1) * (low ? 0.16 : 0.07); knees[i].rotation.x = low ? 0.1 : a; });
      } else p.legs.forEach((l, i) => { l.rotation.x = (i ? -1 : 1) * 0.05; l.rotation.z = (i ? 1 : -1) * 0.05; });

      const body = new THREE.Group(); body.add(g); g.position.y = up; body.updateMatrixWorld(true);
      if (P.book) { const hands = p.arms.map((a) => a.userData.grip.getWorldPosition(new THREE.Vector3())), at = hands[0].clone().add(hands[1]).multiplyScalar(0.5), face = p.head.getWorldPosition(new THREE.Vector3()), b = book(H * P.book, any(S.covers, 10)); at.y += H * 0.03; at.z += H * 0.02; b.position.copy(at); body.add(b); b.lookAt(face.x, face.y + H * 0.05, face.z - H * 0.02); }
      body.updateMatrixWorld(true);

      const one = new THREE.Group(), neck = new THREE.Group(), sway = new THREE.Group(); one.add(sway); sway.add(neck); p.head.getWorldPosition(neck.position); neck.scale.setScalar(1); one.updateMatrixWorld(true);
      weld(THREE, body, sway, p.head, mats, thin(false)); weld(THREE, p.head, neck, null, mats, thin(true));
      if (shade) { const o = new THREE.Mesh(shade.g, shade.m); o.position.set(0, 0.03, f.seat ? H * 0.08 : 0); o.scale.setScalar(H * 0.62); o.renderOrder = 1; one.add(o); }
      one.scale.setScalar(tall); one.position.set(f.x, f.y, f.z); one.rotation.y = f.yaw * D2R; one.userData.room = f.room;
      one.userData.folk = { f, neck, sway, seed, nod: (P.head || 0) * D2R, turn: 0, dip: (P.head || 0) * D2R, headY: neck.position.y * tall + f.y };
      return one;
    }
  }

  /** One frame of one of them: the head goes slowly about, and comes round to you when you are near. `me` in the house's frame. */
  function live(one, me, t, dt) {
    const q = one.userData.folk, f = q.f; if (q.ask) q.ask();
    if (q.drawn && !q.R) { q.age += dt; if (!q.late && q.age > 4) q.late = q.drawn(); if (q.late) live(q.late, me, t, dt); return; }
    const dx = me.x - f.x, dz = me.z - f.z, d = Math.hypot(dx, dz), a = Math.atan2(dx, dz) - f.yaw * D2R, to = Math.atan2(Math.sin(a), Math.cos(a)), you = d < 1.7 && Math.abs(me.y - q.headY) < 1.2 && Math.abs(to) < 1.9;
    const turn = you ? clamp(to, -1.1, 1.1) : Math.sin(t * 0.31 + q.seed * 2.1) * 0.13 + Math.sin(t * 0.83 + q.seed) * 0.05, dip = you ? clamp(Math.atan2(q.headY + 0.1 - me.y, d), -0.45, 0.3) : q.nod + Math.sin(t * 0.47 + q.seed * 1.3) * 0.035, k = Math.min(1, dt * 3);
    q.turn += (turn - q.turn) * k; q.dip += (dip - q.dip) * k;
    if (q.R) { const T = q.THREE; sway(T, q.R.spine, Math.sin(t * 1.5 + q.seed) * 0.007, 0, f.seat ? 0 : Math.sin(t * 0.6 + q.seed * 1.9) * 0.01); for (const n of q.R.neck) sway(T, n, q.dip * 0.5, q.turn * 0.5, 0); return; }   // breath, neck and head
    q.neck.rotation.set(q.dip, q.turn, 0, 'YXZ'); if (!f.seat) q.sway.rotation.z = Math.sin(t * 0.6 + q.seed * 1.9) * 0.008;
  }

  /** Something to talk to for each of them, as the rooms' own spots are. */
  const spots = (folk, H, C) => folk.map((f, i) => { const g = H.crowd[f.group], S = C.crowd; return { id: `folk-${i}`, room: f.room, y: f.y, at: [f.x, f.y + (f.seat ? f.seat + 0.6 * f.small : 1.45 * f.small), f.z], m: S.talkM, deg: S.talkDeg, do: 'talk', name: g.name, lines: g.lines, next: f.n, tall: [f.y + (f.seat ? f.seat + 0.2 * f.small : 0.9 * f.small), f.y + (f.seat ? f.seat + 0.95 * f.small : 1.75 * f.small)] }; });
  /** Where on a spot you are looking from `c` along `look`: a thing is one point, a person is a height, so you need not look down at somebody sitting. */
  const aim = (x, c, look) => (x.tall ? [x.at[0], Math.min(x.tall[1], Math.max(x.tall[0], c[1] + look[1] / (Math.hypot(look[0], look[2]) || 1e-6) * Math.hypot(x.at[0] - c[0], x.at[2] - c[2]))), x.at[2]] : x.at);

  global.Crowd = { on, spots, aim, floor, place, blocks, maker, live, pose, sway };
  if (typeof module !== 'undefined' && module.exports) module.exports = global.Crowd;
})(typeof window !== 'undefined' ? window : globalThis);
