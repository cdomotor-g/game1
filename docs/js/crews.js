/**
 * Who works aboard, and who keeps a place: sailors, pirates, engine crews, the people of the station, the airfield, the
 * castle, the cathedral and the observatory. Looks only: nobody here is counted by the table or can be spoken to.
 *
 * data/components.json personModel.crews says who stands where (`vessels`, `places`), in the model's own metres, and how
 * (`poses`, angles as in data/college.json crowd.poses). `live` turns them on for everybody; ?crews=on / off in the address
 * turns them on or off on one screen. The people are made by tools/blender/extras/ (README.md there).
 *
 *   Crews.on()                                  are they on?
 *   Crews.board(THREE, v, m, h)                 the company of a vessel, once its model is worn (docs/js/vehicleform.js)
 *   Crews.stand(THREE, parent, list, opts)      anybody, anywhere: `list` is [{ who, at: [x, y, z], yaw, do, ... }] in `parent`'s frame
 *   Crews.place(THREE, parent, id, opts)        the people of a place (`places`), or null when there are none or they are off
 *   Crews.step(dt, camera)                      once a frame, before the picture
 *
 * A company is drawn two ways. Far off it is one mesh in one draw call, joined once from the light copies in
 * models/crews/low.glb. Within `nearM` each of them is the full person, whose file is asked for only then; no more than
 * `most` of those are drawn at once, the nearest companies first. Past `lowM` nobody is drawn.
 */
(function (global) {
  'use strict';
  const D2R = Math.PI / 180, raw = () => global.GameData && global.GameData.raw, PM = () => raw() && raw().components.personModel, K = () => PM() && PM().crews;

  function on() {
    let q = null; try { q = new URLSearchParams(global.location.search); } catch (e) { /* no address: a test */ }
    const S = K(), asked = q && q.get('crews'), sculpt = q && q.get('sculpt');
    return !!(S && global.Crowd && global.TownLife && PM().heroes && PM().heroes.look && sculpt !== 'off' && sculpt !== 'built' && (asked === 'on' || (asked !== 'off' && S.live)));
  }

  /* ------------------------------------------------------------ the light copies */

  let low = null;   // { ready, who: id -> { group, bones: [[bone, q, p]], mesh, sizeM } }
  function light(THREE, cb) {
    if (!low) {
      low = { ready: false, wait: [], who: {} };
      new THREE.GLTFLoader().load(K().file, (f) => {
        for (const g of [...f.scene.children]) {
          const bones = []; let mesh = null;
          /* every one of them has a bone called pelvis: the loader numbers a name it has met, and keeps the first as userData.name */
          g.traverse((o) => { if (o.userData.name) o.name = o.userData.name; if (o.isBone) bones.push([o, o.quaternion.clone(), o.position.clone()]); if (o.isMesh) mesh = o; });
          low.who[(g.userData.name || g.name)] = { group: g, bones, mesh, sizeM: g.userData.sizeM };
        }
        low.ready = true; for (const w of low.wait.splice(0)) w();
      }, undefined, () => { low.failed = true; });
    }
    if (low.ready) cb(); else if (!low.failed) low.wait.push(cb);
  }

  /* ------------------------------------------------------------ into the pose */

  const poseOf = (q) => K().poses[q.do] || K().poses.stand;
  /** `q.rope` in the body's own frame, and two hands on the line from it, in heights. */
  function tied(THREE, q) { return new THREE.Vector3(...q.rope).sub(new THREE.Vector3(...q.at)).applyAxisAngle(new THREE.Vector3(0, 1, 0), -(q.yaw || 0) * D2R); }
  function onRope(THREE, q, tall) { const b = new THREE.Vector3(0.02, 0.6, 0.2), a = tied(THREE, q).divideScalar(tall).sub(b).normalize().multiplyScalar(0.21).add(b); return { l: a.toArray(), r: b.toArray() }; }
  /** Bend a body standing at rest at the origin (`g`, its bones under `root`) into what `q` is doing. */
  function bend(THREE, g, root, q) {
    const P = poseOf(q), R = global.Crowd.pose(THREE, g, root, P, { do: q.do, seat: q.seat }); g.position.y = R.up; g.updateMatrixWorld(true);
    const up = q.rope ? onRope(THREE, q, (g.userData.person.H || 1.8) * PM().heroes.height.of) : P.hands, tall = (g.userData.person.H || 1.8) * PM().heroes.height.of, own = (s) => (q.hold && q.hold[s] ? q.hold[s] : null);
    if ((q.hold || up) && global.Runabouts) {   // hands on a wheel or a tiller: points in the same frame as `at`. A pose's own `hands` (a brow, a hip) are in the body's frame, in heights
      const inv = new THREE.Matrix4().makeRotationY((q.yaw || 0) * D2R).setPosition(q.at[0], q.at[1], q.at[2]).invert(), palm = raw().components.vehicleModel.hands, k = palm ? palm.palmM : 0.09, to = {};
      const B = {}; root.traverse((o) => { if (o.isBone) B[o.name] = o; });
      for (const s of ['l', 'r']) {
        if (own(s)) { to[s] = new THREE.Vector3(...own(s)).applyMatrix4(inv); continue; }
        if (up && up[s]) { to[s] = new THREE.Vector3(...up[s]).multiplyScalar(tall); continue; }
        const h = B[`hand_${s}`].getWorldPosition(new THREE.Vector3()), a = B[`upperarm_${s}`].getWorldPosition(new THREE.Vector3()); to[s] = h.clone().add(h.clone().sub(a).normalize().multiplyScalar(k));   // the free hand stays where the pose left it
      }
      const held = g.userData.held; g.userData.held = []; global.Runabouts.hold(THREE, g, to, { bow: q.bow || 0 }); g.userData.held = held || [];
      const still = (b) => ({ b, q: b.quaternion.clone(), up: b.parent.getWorldQuaternion(new THREE.Quaternion()) });
      R.spine = still(R.spine.b); R.neck = R.neck.map((n) => still(n.b));
    }
    return R;
  }

  /** Everybody in `list` as one mesh, in the frame their places are given in. */
  function weld(THREE, list) {
    const P = [], N = [], C = [], I = [], v = new THREE.Vector3(), n = new THREE.Vector3(), a = new THREE.Vector3(), H = PM().heroes, m3 = new THREE.Matrix3(), all = new THREE.Matrix4(), M = [];
    for (const q of list) {
      const L = low.who[q.who]; if (!L) continue;
      for (const [b, r, p] of L.bones) { b.quaternion.copy(r); b.position.copy(p); }
      const g = new THREE.Group(), root = L.group, own = (H.models[q.who] || {}).heightM || L.sizeM; root.scale.setScalar((own * H.height.of) / L.sizeM); g.add(root); g.userData.person = { hero: { root }, H: own };
      bend(THREE, g, root, q); g.position.x += q.at[0]; g.position.z += q.at[2];
      const turn = new THREE.Matrix4().makeRotationY((q.yaw || 0) * D2R), up = g.position.y; g.position.set(0, up, 0); g.updateMatrixWorld(true); turn.setPosition(q.at[0], q.at[1], q.at[2]);
      const S = L.mesh.skeleton, G = L.mesh.geometry, A = G.attributes, from = P.length / 3;
      S.bones.forEach((b, i) => { M[i] = (M[i] || new THREE.Matrix4()).multiplyMatrices(b.matrixWorld, S.boneInverses[i]).multiply(L.mesh.bindMatrix).premultiply(turn); });
      for (let i = 0; i < A.position.count; i++) {
        const E = all.elements; E.fill(0); let sum = 0;
        for (let k = 0; k < 4; k++) { const w = [A.skinWeight.getX(i), A.skinWeight.getY(i), A.skinWeight.getZ(i), A.skinWeight.getW(i)][k]; if (!w) continue; sum += w; const e = M[[A.skinIndex.getX(i), A.skinIndex.getY(i), A.skinIndex.getZ(i), A.skinIndex.getW(i)][k]].elements; for (let j = 0; j < 16; j++) E[j] += e[j] * w; }
        for (let j = 0; j < 16; j++) E[j] /= sum || 1;
        v.fromBufferAttribute(A.position, i).applyMatrix4(all); n.fromBufferAttribute(A.normal, i).applyMatrix3(m3.setFromMatrix4(all)).normalize();
        P.push(v.x, v.y, v.z); N.push(n.x, n.y, n.z); C.push(A.color.getX(i), A.color.getY(i), A.color.getZ(i));
      }
      for (let i = 0; i < G.index.count; i++) I.push(from + G.index.getX(i));
      g.remove(root);
    }
    const G = new THREE.BufferGeometry(); G.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); G.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); G.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); G.setIndex(I); G.computeBoundingSphere();
    return G;
  }
  const joined = new Map(); let cloth = null;
  function mass(THREE, list, key) {
    if (key && joined.has(key)) return joined.get(key);
    const G = weld(THREE, list); if (key) joined.set(key, G); return G;
  }

  /* ------------------------------------------------------------ a company */

  const decks = new Set(); let clock = 0, looked = 0;
  /**
   * Stand `list` in `parent`. opts: { key (the same list always, so its far mesh is made once), v (the vessel: whoever is in the
   * driver's way steps back while somebody drives it), model (what `grip` looks in), dress(o) (called on what is drawn, for a hull with a lid),
   * here() (are they to be seen at all? asked every frame: a room whose neighbours are not drawn) }.
   * Each: { who: a model id, or the id without its "extra-"; at; yaw in degrees, 0 looking along +z; do: a pose; seat: metres, to
   * sit; hold: { l, r } points for the hands; grip: { l: [piece, x, y, z], r } the same on a piece of `model` that moves; rope: a
   * point to haul on; helm: true, at the driver's own place }.
   */
  function stand(THREE, parent, list, opts) {
    if (!on() || !parent || !list || !list.length) return null;
    const o = opts || {}, id = (w) => (PM().heroes.models[w] ? w : `extra-${w}`), all = list.map((q) => ({ ...q, who: id(q.who) })).filter((q) => PM().heroes.models[q.who]);
    const group = new THREE.Group(); group.name = 'crew'; parent.add(group);
    const mid = new THREE.Vector3(); for (const q of all) mid.add(new THREE.Vector3(...q.at)); mid.divideScalar(all.length || 1); mid.y += 0.9;
    const d = { THREE, group, all, o, mid, reach: Math.max(...all.map((q) => Math.hypot(q.at[0] - mid.x, q.at[2] - mid.z))), near: null, far: [null, null], away: 0, at: new THREE.Vector3(), d: Infinity, seed: all.length * 7 + Math.round(mid.z * 3) };
    decks.add(d); d.stop = () => { decks.delete(d); if (group.parent) group.parent.remove(group); };
    return d;
  }

  /** The people of a place: personModel.crews.places[id], in `parent`'s frame. */
  const place = (THREE, parent, id, opts) => stand(THREE, parent, K() && K().places && K().places[id], { key: `place-${id}`, model: parent, ...(opts || {}) });

  const taken = (d) => { const v = d.o.v; return !!(v && (v.kind === 'train' ? v.works : v.helm)); };
  /** The far mesh, with or without whoever is in the driver's way. */
  function farOf(d, k) {
    if (d.far[k] || d.asked) return d.far[k];
    d.asked = true; const T = d.THREE;
    light(T, () => {
      d.asked = false; const list = k ? d.all.filter((q) => !q.helm) : d.all; if (!list.length) { d.far[k] = new T.Group(); return; }
      if (!cloth) { cloth = new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.9, metalness: 0, side: T.DoubleSide }); cloth.name = 'Crew'; }
      const m = new T.Mesh(mass(T, list, d.o.key && `${d.o.key}|${k}`), cloth); m.name = 'crew-far'; m.castShadow = m.receiveShadow = true; m.visible = false; if (d.o.dress) d.o.dress(m); d.group.add(m); d.far[k] = m;
    });
    return d.far[k];
  }
  /** The full people: asked for once, shown when all of them are in. */
  function nearOf(d) {
    if (d.near) return d.near;
    const T = d.THREE, N = d.near = { group: new T.Group(), folk: [], ready: false }; N.group.visible = false; d.group.add(N.group); let left = d.all.length;
    d.all.forEach((q, i) => {
      global.TownLife.person(T, { people: 'human', role: 'worker', seed: i, dress: { model: q.who }, onHero: (root) => {
        const g = root.parent, h = g.userData.person.hero, body = new T.Group(); for (const c of [...g.children]) if (c !== root) g.remove(c);
        if (g.parent) g.parent.remove(g); g.position.set(0, 0, 0); g.rotation.set(0, 0, 0); h.act.idle.play(); h.mixer.update((i * 0.37) % 1);
        const R = bend(T, g, root, q); body.add(g); body.position.set(...q.at); body.rotation.y = (q.yaw || 0) * D2R; if (d.o.dress) d.o.dress(body);
        const f = { q, body, g, R, seed: d.seed + i * 2.3, turn: 0, P: poseOf(q), grip: q.grip && ['l', 'r'].map((s) => { const n = d.o.model && d.o.model.getObjectByName(q.grip[s][0]); return n && [n, new T.Vector3(...q.grip[s].slice(1))]; }) };
        if (f.grip && !(f.grip[0] && f.grip[1])) f.grip = null; if (q.rope || f.P.tool) gear(T, f, d);
        N.group.add(body); N.folk.push(f); if (!--left) N.ready = true;
      } });
    });
    return N;
  }

  /**
   * What is in their hands, for the full people only. `rope`: where a line is made fast, in the frame of `at`; it runs from there
   * through both hands to the deck. A pose's `tool` "shovel": a shaft through both hands and a blade at its end; "spear": one stood upright in the right hand.
   */
  let hemp = null, iron = null, rod = null, blade = null, point = null;
  function gear(THREE, f, d) {
    if (!hemp) {
      const m = (c, n) => { const x = new THREE.MeshStandardMaterial({ color: c, roughness: 1, metalness: 0 }); x.name = n; return x; }; hemp = m(K().rope, 'Crew rope'); iron = m(K().iron, 'Crew iron');
      rod = new THREE.CylinderGeometry(1, 1, 1, 6, 1, true).translate(0, 0.5, 0); blade = new THREE.BoxGeometry(0.2, 0.26, 0.02).translate(0, 0.13, 0); point = new THREE.ConeGeometry(0.045, 0.26, 4).scale(1, 1, 0.4).translate(0, 0.13, 0);
    }
    const add = (g, m) => { const x = new THREE.Mesh(g, m); x.castShadow = true; f.body.add(x); if (d.o.dress) d.o.dress(x); return x; };
    f.fists = []; f.g.traverse((o) => { if (/^middle_01_[lr]$/.test(o.name)) f.fists[o.name.endsWith('l') ? 0 : 1] = o; });
    if (f.q.rope) { f.tied = tied(THREE, f.q); f.gear = [0, 1, 2].map(() => add(rod, hemp)); } else f.gear = [add(rod, hemp), add(f.P.tool === 'spear' ? point : blade, iron)];
  }
  function carry(THREE, f) {
    if (!f.fists[0] || !f.fists[1]) return; const Y = up || (up = new THREE.Vector3(0, 1, 0)), [a, b] = f.fists.map((o) => f.body.worldToLocal(o.getWorldPosition(new THREE.Vector3())));
    const run = (m, s, e, w) => { const v = e.clone().sub(s), n = v.length() || 1; m.position.copy(s); if (w) m.scale.set(w, n, w); m.quaternion.setFromUnitVectors(Y, v.multiplyScalar(1 / n)); };
    if (f.tied) { run(f.gear[0], a, f.tied, 0.014); run(f.gear[1], a, b, 0.014); run(f.gear[2], b, new THREE.Vector3(b.x - 0.1, 0.02, b.z + 0.02), 0.014); return; }
    if (f.P.tool === 'spear') { const top = new THREE.Vector3(b.x + 0.01, 2.15, b.z + 0.04); run(f.gear[0], new THREE.Vector3(b.x, 0.01, b.z + 0.02), top, 0.017); run(f.gear[1], top, top.clone().add(Y)); f.gear[1].scale.set(1, 1, 1); return; }
    const v = b.clone().sub(a).normalize(), end = b.clone().addScaledVector(v, 0.62), top = a.clone().addScaledVector(v, -0.16); run(f.gear[0], top, end, 0.017); run(f.gear[1], end, end.clone().add(v));
  }

  let eye = null, tmp = null, up = null;
  /** One of them for a frame: breath, the work in the back, and a head that looks about, and at you when you are close. */
  function live(THREE, f, t, dt) {
    if (f.held) { global.Runabouts.loose(f.g); f.held = false; }
    const Q = f.R, P = f.P, w = P.work, sway = global.Crowd.sway, s = w ? Math.sin((t / w.s + f.q.at[2] * (w.along || 0)) * Math.PI * 2) * w.deg * D2R : 0;
    tmp.copy(eye); f.body.worldToLocal(tmp); const near = Math.hypot(tmp.x, tmp.z) < 2.2 && Math.abs(tmp.y - 1.4) < 1.2, to = Math.atan2(tmp.x, tmp.z), you = near && Math.abs(to) < 1.7;
    const want = you ? Math.max(-1.1, Math.min(1.1, to)) : Math.sin(t * 0.31 + f.seed * 2.1) * (P.look || 0.22) + Math.sin(t * 0.83 + f.seed) * 0.05; f.turn += (want - f.turn) * Math.min(1, dt * 3);
    sway(THREE, Q.spine, Math.sin(t * 1.5 + f.seed) * 0.007 + s, 0, f.q.seat || f.q.hold || f.q.rope ? 0 : Math.sin(t * 0.6 + f.seed * 1.9) * 0.01);
    const dip = (P.head || 0) * D2R + Math.sin(t * 0.47 + f.seed * 1.3) * 0.03; for (const n of Q.neck) sway(THREE, n, dip * 0.5 - s * 0.4, f.turn * 0.5, 0);
    if (f.grip) {   // hands that go where a moving thing goes: an oar. One that is swung away from them is let go
      const to = f.grip.map(([n, p]) => n.localToWorld(p.clone())), c = f.body.localToWorld(new THREE.Vector3(0, (f.q.seat || 0.9) + 0.45, 0)); if (to.every((p) => p.distanceTo(c) < 0.8)) f.held = global.Runabouts.hold(THREE, f.g, { l: to[0], r: to[1] }, { bow: 0 });
    }
    if (f.gear) carry(THREE, f);
  }

  function step(dt, camera) {
    if (!decks.size || !camera) return; const S = K(), any = decks.values().next().value.THREE; clock += dt; eye = eye || new any.Vector3(); tmp = tmp || new any.Vector3(); camera.getWorldPosition(eye);
    let turned = false; for (const d of decks) if (d.o.here) { const h = !!d.o.here(); if (h !== d.group.visible) { d.group.visible = h; turned = true; } }
    const slow = clock - looked > 0.5, check = slow || turned; if (slow) looked = clock;
    const seen = [];
    for (const d of decks) {
      if (check) { let r = d.group, shown = true; while (r.parent) { if (!r.visible) shown = false; r = r.parent; } d.stood = !!r.isScene; d.shown = shown && r.visible; d.away = d.stood ? 0 : d.away + (slow ? 0.5 : 0); if (d.away > S.forgetS) { decks.delete(d); continue; } }
      if (!d.stood) continue; d.group.updateWorldMatrix(true, false); d.at.copy(d.mid).applyMatrix4(d.group.matrixWorld); d.d = Math.max(0, d.at.distanceTo(eye) - d.reach); if (d.shown) seen.push(d);
    }
    seen.sort((a, b) => a.d - b.d); let room = S.most;
    for (const d of seen) {
      const k = taken(d) ? 1 : 0, close = d.d < S.nearM * (d.close ? 1.25 : 1) && room >= d.all.length; d.close = close; if (close) room -= d.all.length;
      const N = close ? nearOf(d) : d.near, full = close && N.ready, F = d.d < S.lowM && !full ? farOf(d, k) : null;
      if (N) { N.group.visible = full; if (full) for (const f of N.folk) { f.body.visible = !(k && f.q.helm); if (f.body.visible) live(d.THREE, f, clock, dt); } }
      d.far.forEach((m, i) => { if (m) m.visible = !!F && i === k; });
    }
  }

  /** The company of a vessel. The far boat's own light copy keeps them too: they stand on the hull, not in the model. */
  function board(THREE, v, m, h) {
    const S = K(), list = S && S.vessels[h.id]; if (!list || !on()) return null;
    const F = global.VehicleForm; return stand(THREE, v.kind === 'boat' ? v.hull : m, list, { key: h.id, v, model: m, dress: h.spec.lid && F ? F.aboard : null });
  }

  global.Crews = { on, stand, place, board, step, state: () => [...decks].map((d) => ({ who: d.all.map((q) => q.who), d: d.d, near: !!(d.near && d.near.group.visible), ready: !!(d.near && d.near.ready), far: d.far.some((m) => m && m.visible), stood: d.stood })) };
  if (typeof module !== 'undefined' && module.exports) module.exports = global.Crews;
})(typeof window !== 'undefined' ? window : globalThis);
