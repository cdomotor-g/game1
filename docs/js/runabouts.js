/**
 * What makes some of the town's ways of carrying move: the pump cart's bar and the two people on it, the paddle
 * steamer's wheels, the galley's banks of oars, a ship's sails and the dog sled's ten galloping dogs in their harness.
 *
 * docs/js/vehicleform.js builds and wears every vehicle and calls in here for the parts that are only theirs.
 * Every number is on the vehicle's own entry in data/components.json (vehicleModel.heroes.models: `pump`, `paddles`,
 * `banks`, `sails`, `team`), and each sculpted file says where its pieces are (tools/blender/vehicles-3/README.md).
 *
 *   Runabouts.pumpCart(THREE, spec, kit, o)   a cart on the rails and two people at the bar (the look `pump-cart`)
 *   Runabouts.sled(THREE, out, h, o)          the sculpted sled and its team, worn over the built one
 *   Runabouts.boat(THREE, v, m, h)            paddles, oars or sails made ready on a sculpted hull; v.works moves them
 *   Runabouts.hold(THREE, person, grips, o)   a person's hands put on two points, with a bow and a bend of the knees
 *   Runabouts.stand(THREE, vehicle, body)     the driver on the sled's runners, hands on the bar
 */
(function (global) {
  'use strict';

  const DEG = Math.PI / 180, clamp = (v, a, b) => (v < a ? a : v > b ? b : v), mix = (a, b, t) => a + (b - a) * t;
  const VF = () => global.VehicleForm, KIT = () => global.GameData.raw.components.vehicleModel;

  /* ------------------------------------------------------------ a person holding on */

  const parts = new WeakMap();
  /** A sculpted person's bones by name; looked up again if the body came in since. */
  function bonesOf(person) {
    const p = person.userData.person, root = p && p.hero && p.hero.root; if (!root) return null;
    let B = parts.get(root); if (B) return B;
    B = {}; root.traverse((o) => { if (o.isBone && !B[o.name]) B[o.name] = o; });
    parts.set(root, B); return B;
  }
  let S = null;
  const scratch = (THREE) => (S = S || { a: new THREE.Vector3(), b: new THREE.Vector3(), c: new THREE.Vector3(), d: new THREE.Vector3(), e: new THREE.Vector3(), f: new THREE.Vector3(), l: new THREE.Vector3(), r: new THREE.Vector3(), qa: new THREE.Quaternion(), qb: new THREE.Quaternion() });
  /** Turn a bone by a turn given in the world. */
  function turn(q, B) { B.parent.getWorldQuaternion(S.qb); B.quaternion.premultiply(S.qb).premultiply(q).premultiply(S.qb.invert()); B.updateMatrixWorld(true); }
  function swing(B, from, to) { turn(S.qa.setFromUnitVectors(from.normalize(), to.normalize()), B); }
  /** Two bones and what is at the end of them: `end` brought to `to`, the joint between them pointing along `pole`. */
  function limb(end, to, pole) {
    const lo = end && end.parent, hi = lo && lo.parent; if (!hi || !hi.isBone) return;
    const A = hi.getWorldPosition(S.a), E = lo.getWorldPosition(S.b), W = end.getWorldPosition(S.c), a = A.distanceTo(E), b = E.distanceTo(W), aim = S.d.copy(to).sub(A);
    const c = clamp(aim.length(), Math.abs(a - b) + 0.02, a + b - 0.004), x = (a * a - b * b + c * c) / (2 * c), y = Math.sqrt(Math.max(0, a * a - x * x)); aim.normalize();
    const out = S.e.copy(pole).addScaledVector(aim, -pole.dot(aim)); if (out.lengthSq() < 1e-6) out.set(0, 0, 1); out.normalize();
    const knee = S.f.copy(A).addScaledVector(aim, x).addScaledVector(out, y), last = out.copy(A).addScaledVector(aim, c);
    swing(hi, E.sub(A), knee.sub(A)); lo.getWorldPosition(S.b); end.getWorldPosition(S.c); swing(lo, S.c.sub(S.b), last.sub(S.b));
  }
  /**
   * Put a person's hands on `grips` ({ l, r }, points in the world), after TownLife.animate has stood them there. `bow` (0 to 1)
   * bends the back and the knees with the feet kept where they are. Undone by itself before the next frame: `loose`.
   */
  function hold(THREE, person, grips, o) {
    scratch(THREE); const B = bonesOf(person), k = clamp((o && o.bow) || 0, 0, 1), P = KIT().hands || { palmM: 0.09 }; if (!B || !B.hand_l) return false;
    const undo = person.userData.held = person.userData.held || []; undo.length = 0;
    const keep = (b) => { if (b) undo.push([b, b.quaternion.clone(), b === B.pelvis ? b.position.clone() : null]); return b; };
    person.updateMatrixWorld(true);
    const side = new THREE.Vector3(1, 0, 0).applyQuaternion(person.getWorldQuaternion(new THREE.Quaternion())), fwd = new THREE.Vector3(0, 0, 1).applyQuaternion(person.getWorldQuaternion(S.qa)), q = new THREE.Quaternion();
    if (k && B.pelvis && B.foot_l && B.foot_r) {
      const fl = B.foot_l.getWorldPosition(new THREE.Vector3()), fr = B.foot_r.getWorldPosition(new THREE.Vector3()); for (const s of ['l', 'r']) { keep(B[`foot_${s}`]); keep(B[`foot_${s}`].parent); keep(B[`foot_${s}`].parent.parent); }
      keep(B.pelvis); const at = B.pelvis.getWorldPosition(S.a).addScaledVector(fwd, -P.backM * k); at.y -= P.dropM * k; B.pelvis.position.copy(B.pelvis.parent.worldToLocal(at)); B.pelvis.updateMatrixWorld(true);
      turn(q.setFromAxisAngle(side, P.hipDeg * DEG * k), B.pelvis); limb(B.foot_l, fl, fwd); limb(B.foot_r, fr, fwd);
    }
    for (const n of ['spine_01', 'spine_02', 'spine_03']) if (k && B[n]) { keep(B[n]); turn(q.setFromAxisAngle(side, P.spineDeg * DEG * k), B[n]); }
    if (k && B.neck_01) { keep(B.neck_01); turn(q.setFromAxisAngle(side, -P.neckDeg * DEG * k), B.neck_01); }
    for (const s of ['l', 'r']) {
      const H = B[`hand_${s}`], to = S[s].copy(grips[s]); keep(H.parent); keep(H.parent.parent);
      const from = H.parent.parent.getWorldPosition(S.a), d = S.b.copy(to).sub(from), n = d.length(); to.addScaledVector(d.normalize(), -Math.min(P.palmM, n * 0.5));
      const pole = new THREE.Vector3().copy(side).multiplyScalar(s === 'l' ? 0.7 : -0.7).addScaledVector(fwd, -0.4); pole.y -= 0.7; limb(H, to, pole.normalize());
    }
    return true;
  }
  /** Give back what `hold` turned, before the body is moved again. */
  function loose(person) { for (const [b, q, p] of person.userData.held || []) { b.quaternion.copy(q); if (p) b.position.copy(p); } if (person.userData.held) person.userData.held.length = 0; }
  /** Both hands on a bar `half` metres either side of `at`, a mark on a model. */
  function onBar(THREE, person, mark, half, o) {
    const c = mark.getWorldPosition(new THREE.Vector3()), x = new THREE.Vector3(half, 0, 0).applyQuaternion(person.getWorldQuaternion(new THREE.Quaternion()));
    return hold(THREE, person, { l: c.clone().add(x), r: c.clone().sub(x) }, o);
  }

  /* ------------------------------------------------------------ the pump cart */

  /** The beam's angle and the rod's for a crank turned `t` (radians): the rod is as long as it is, so one follows from the other. */
  function linkage(P, t) {
    const [cz, cy] = P.crankAt, q = [cz + P.throwM * Math.cos(t), cy + P.throwM * Math.sin(t)], len = Math.hypot(P.pinY - cy, P.armM - cz - P.throwM);
    let lo = -0.6, hi = 0.6; for (let k = 0; k < 24; k++) { const m = (lo + hi) / 2; if (Math.hypot(P.armM * Math.cos(m) - q[0], P.pinY + P.armM * Math.sin(m) - q[1]) < len) lo = m; else hi = m; }
    const p = [P.armM * Math.cos(lo), P.pinY + P.armM * Math.sin(lo)];
    return { beam: lo, rod: Math.atan2(q[1] - p[1], q[0] - p[0]) - Math.atan2(cy - P.pinY, cz + P.throwM - P.armM), p };
  }
  /** Two people who work the bar, as TownLife makes them: the town's own workers. */
  function pumpers(o) {
    const TL = global.TownLife; if (!TL || !TL.person || o.nobody) return [];
    return [0, 1].map((k) => { try { return TL.person(o.THREE, { people: o.people, role: 'worker', seed: (o.seed || 0) + 3 + k * 4 }); } catch (e) { return null; } }).filter(Boolean);
  }
  function pumpCart(THREE, spec, kit, o) {
    const out = new THREE.Group(), v = out.userData.vehicle = { kind: 'pump', wheels: [], team: [], lead: null, props: [], smoke: null, glows: [], lamps: [], length: spec.lengthM, beat: 0 }, up = 0.21 + kit.train.railM, H = VF().wears(spec);
    const mat = (c) => new THREE.MeshLambertMaterial({ color: c, flatShading: true }), box = (w, h, d, c, x, y, z) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat(c)); m.position.set(x, y, z); return m; };
    /* the plain one: a deck, four wheels, a post and a bar, until the sculpted cart is in */
    const g = new THREE.Group(); g.position.set(0, up, -spec.lengthM / 2); out.add(g);
    g.add(box(1.6, 0.12, spec.lengthM * 0.94, spec.colour, 0, 0.58, 0), box(0.12, 1.0, 0.3, spec.trim, 0, 1.1, 0));
    const bar = new THREE.Group(); bar.position.y = 1.65; bar.add(box(0.08, 0.08, 1.9, spec.iron, 0, 0, 0), box(0.9, 0.05, 0.05, spec.colour, 0, 0, 0.95), box(0.9, 0.05, 0.05, spec.colour, 0, 0, -0.95)); g.add(bar);
    for (const sx of [-1, 1]) for (const z of [0.66, -0.66]) { const w = new THREE.Mesh(new THREE.CylinderGeometry(0.25, 0.25, 0.1, 14), mat(spec.iron)); w.geometry.rotateZ(Math.PI / 2); w.position.set(sx * 0.75, 0.25, z); w.userData.r = 0.25; g.add(w); v.wheels.push(w); }
    v.works = (dt, speed) => { v.beat += (speed * dt) / 0.5; bar.rotation.x = Math.sin(v.beat) * 0.3; };
    if (H) VF().load(THREE, H, (root) => {
      if (out.userData.sculpted) return;
      const m = root.clone(true), P = H.spec.pump, at = (n) => m.getObjectByName(n); m.position.set(0, up, -H.spec.frontM); g.visible = false; out.add(m); out.userData.sculpted = true; v.model = m; v.worn = [H.id];
      v.wheels = []; const roll = P.wheels.map(at).filter(Boolean), crank = at('crank'), gear = at('gear'), beam = at('beam'), rod = at('rod'), brake = at('brake'), bell = at('bell'), was = { rod: rod && rod.position.clone() };
      const men = o.people === null ? [] : pumpers({ THREE, people: o.people, seed: o.seed, nobody: o.nobody });
      men.forEach((q, k) => { const spot = at(k ? 'pumper-rear' : 'pumper-front'); q.position.copy(spot.position); q.rotation.y = k ? 0 : Math.PI; m.add(q); });
      v.men = men; v.crank = 0;
      /* two turns of the wheels to a turn of the crank, a turn of the crank to a stroke of the bar */
      v.works = (dt, speed) => {
        const a = (speed * dt) / P.wheelR; for (const w of roll) w.rotation.x += a;
        v.crank += a / P.wheelTurns; const L = linkage(P, v.crank);
        if (crank) crank.rotation.x = v.crank; if (gear) gear.rotation.x = -v.crank * 2; if (beam) beam.rotation.x = L.beam;
        if (rod) { rod.position.set(was.rod.x, L.p[1], -L.p[0]); rod.rotation.x = L.rod; }
        const c = v.helm || {}; if (brake) brake.rotation.x = -(c.brake || 0) * 0.35; if (bell) bell.rotation.z = c.ring ? Math.sin(c.ring * 40) * 0.35 * Math.min(1, c.ring) : 0;
        if (!men.length || (v.far && !v.helm)) return;
        men.forEach((q, k) => {
          if (!q.userData.bare && bonesOf(q)) { q.userData.bare = true; for (const c of q.children) if (c.geometry && c.geometry.type === 'TorusGeometry') c.visible = false; }   // the team's ring is for people on the ground
          loose(q); global.TownLife.animate(q, { walking: false }, dt);
          const mark = at(k ? 'hands-rear' : 'hands-front'), h = P.pinY + (k ? 1 : -1) * P.barM * Math.sin(L.beam) - P.deckY;
          onBar(THREE, q, mark, P.gripM, { bow: 1 - clamp((h - P.lowM) / (P.highM - P.lowM), 0, 1) });
        });
      };
      VF().lights(THREE, v, root, m, H); v.works(0, 0);
      if (v.onWorn) v.onWorn(m);
    });
    return out;
  }

  /* ------------------------------------------------------------ paddles and oars */

  /** One pull of an oar at `t` (0 to 1): sweep +1 with the blade forward, -1 aft; lift 0 in the water, 1 high. */
  function stroke(t, drive) {
    t = ((t % 1) + 1) % 1; if (t < drive) { const u = t / drive; return [Math.cos(Math.PI * u), -0.1 * Math.sin(Math.PI * u)]; }
    const u = (t - drive) / (1 - drive); return [-Math.cos(Math.PI * u), Math.pow(Math.max(0, Math.sin(Math.PI * u)), 0.6)];
  }
  /** Set a bank of oars to `t`; `out` 0 trails them, blades just clear of the water. */
  function pull(THREE, b, t, out, B) {
    const [sw, li] = stroke(t, B.drive), side = b.side, lift = mix(B.restLift, li, out), sweep = mix(B.restSweep, sw, out), a = (lift > 0 ? B.upRad : B.downRad) * lift * side, s = side * sweep * B.reach;
    /* lifted about its port, then slid fore and aft by how far out each part of it is, so the blades keep together */
    const M = b.o.matrix; M.makeRotationZ(a); b.shear.set(1, 0, 0, 0, 0, 1, 0, 0, s, 0, 1, 0, 0, 0, 0, 1); M.premultiply(b.shear); M.setPosition(b.at); b.o.matrixWorldNeedsUpdate = true;
  }
  /** The working parts of a sculpted hull. `v.helm` ({ left, right } metres a second each side is going) says how, and with nobody at the helm both sides go as fast as she does. */
  function boat(THREE, v, m, h) {
    const P = h.spec.paddles, B = h.spec.banks, at = (n) => m.getObjectByName(n);
    if (h.spec.dives) { submarine(THREE, v, m, h); return; }
    if (h.spec.sails) { sails(THREE, v, m, h); return; }
    if (!P && !B) return;
    const rud = [].concat(h.spec.rudders || []).map(at).filter(Boolean), base = rud.map((r) => r.rotation.y);
    const side = (k, s) => (v.helm && v.helm[k] !== undefined ? v.helm[k] : s), steer = () => rud.forEach((r, i) => { r.rotation.y = base[i] + ((v.helm && v.helm.rudder) || 0); });
    if (P) { const L = at(P.left), R = at(P.right); v.works = (dt, s) => { L.rotation.x += (side('left', s) * dt * Math.PI * 2) / P.turnM; R.rotation.x += (side('right', s) * dt * Math.PI * 2) / P.turnM; steer(); }; }
    if (B) {
      const banks = ['left', 'right'].map((k) => B[k].map(at).filter(Boolean).map((o) => { o.updateMatrix(); o.matrixAutoUpdate = false; return { o, at: o.position.clone(), side: Math.sign(o.position.x) || 1, shear: new THREE.Matrix4() }; }));
      const at0 = [0, 0], out = [0, 0];
      v.works = (dt, s) => {
        ['left', 'right'].forEach((k, i) => { const sp = side(k, s), on = Math.abs(sp) > 0.08 ? 1 : 0; out[i] += clamp(on - out[i], -dt / 0.8, dt / 0.8); at0[i] += (sp * dt) / B.strokeM; for (const b of banks[i]) pull(THREE, b, at0[i], out[i], B); });
        v.stroke = at0[0]; steer();
      };
      v.works(0, 0);
    }
  }

  /**
   * A ship under sail (heroes `sails`). `turn`: the pieces that swing to the wind and how many degrees each goes at the most;
   * `set` the sails let down and `rolled` the same ones rolled up, one shown at a time, or `fold` how small a battened sail
   * folds; `wheel` and `tiller` go with the rudder; `swing` hangs and sways. `v.helm`: { sail } how much is set, { trim } where
   * you have swung them, { fit } how well they draw, { rudder }. Nobody at the helm: rolled at her mooring, set when she sails.
   */
  function sails(THREE, v, m, h) {
    const S = h.spec.sails, at = (n) => (n ? m.getObjectByName(n) : null), yards = Object.entries(S.turn).map(([id, deg]) => ({ o: at(id), deg: deg * DEG })).filter((y) => y.o);
    for (const y of yards) { y.o.rotation.order = 'YXZ'; y.base = y.o.rotation.y; y.at = y.o.position; }
    const set = at(S.set), rolled = at(S.rolled), rud = [].concat(h.spec.rudders || []).map(at).filter(Boolean), wheel = at(S.wheel), tiller = at(S.tiller), hung = [].concat(S.swing || []).map(at).filter(Boolean), cloth = [];
    /* the set sails are one piece: each is hung from its own yard, so it swings with it and lets down from it */
    if (set) { for (const y of yards) { const g = new THREE.Group(); g.name = 'cloth'; y.o.add(g); cloth.push(g); y.cloth = g; } set.updateMatrix(); const list = []; set.traverse((x) => { if (x.isMesh) list.push(x); }); for (const x of list) share(THREE, x, yards); set.visible = false; }
    let up = S.set ? 0 : 1, trim = 0, time = 0; const sw = { x: 0, vx: 0, z: 0, vz: 0 };
    v.works = (dt, s) => {
      const H = v.helm || {}, driven = H.sail !== undefined, want = driven ? clamp(Math.abs(H.sail) * 1.5, 0, 1) : S.set ? (Math.abs(s) > 0.05 ? 1 : 0) : 1; time += dt;
      up += clamp(want - up, -dt / 1.6, dt / 1.6); trim += ((H.trim || 0) - trim) * Math.min(1, dt / 0.5);
      const flap = driven ? (1 - H.fit) * up * 0.05 * Math.sin(time * 10) : 0; for (const y of yards) y.o.rotation.y = y.base + (trim * (S.set ? up : 1) + flap) * y.deg;
      if (set) { const shown = up > 0.12; for (const g of cloth) { g.visible = shown; g.scale.y = Math.max(0.12, up); } if (rolled) rolled.visible = !shown; }
      else if (S.fold) for (const y of yards) y.o.scale.y = mix(S.fold, 1, up);
      for (const r of rud) r.rotation.y = H.rudder || 0; if (tiller) tiller.rotation.y = H.rudder || 0; if (wheel) wheel.rotation.z = (H.rudder || 0) * 6;
      if (hung.length) for (const [a, w] of [['x', -v.hull.rotation.x], ['z', -v.hull.rotation.z]]) { const k = `v${a}`; sw[k] += ((w - sw[a]) * 9 - sw[k] * 0.8) * dt; sw[a] += sw[k] * dt; for (const q of hung) q.rotation[a] = clamp(sw[a], -0.4, 0.4); }
    };
    v.works(0, 0);
  }
  const cuts = new Map();      // a sail mesh's triangles, shared out once by the yard each hangs from
  function share(THREE, mesh, yards) {
    let parts = cuts.get(mesh.geometry); const G = mesh.geometry;
    if (!parts) {
      const p = G.attributes.position, ix = G.index, n = ix ? ix.count : p.count, lists = yards.map(() => []), id = (i) => (ix ? ix.getX(i) : i);
      for (let i = 0; i < n; i += 3) { const a = id(i), b = id(i + 1), c = id(i + 2), z = (p.getZ(a) + p.getZ(b) + p.getZ(c)) / 3; let best = 0; yards.forEach((y, k) => { if (Math.abs(y.at.z - z) < Math.abs(yards[best].at.z - z)) best = k; }); lists[best].push(a, b, c); }
      parts = lists.map((l) => { const g = new THREE.BufferGeometry(); for (const [k, q] of Object.entries(G.attributes)) g.setAttribute(k, q); g.setIndex(l); g.computeBoundingSphere(); return g; }); cuts.set(G, parts);
    }
    yards.forEach((y, i) => { const q = new THREE.Mesh(parts[i], mesh.material); q.position.copy(y.at).negate(); q.castShadow = q.receiveShadow = true; y.cloth.add(q); });
  }

  /**
   * A submarine (heroes `dives`, with `sculls` or a `screw`). `v.helm`: { deep } metres down, { lid } 1 with the hatch shut,
   * { pitch, planes } her nose and her fins, and the rest as any boat. Lying at her mooring she has her hatch shut and her oars in.
   */
  function submarine(THREE, v, m, h) {
    const at = (n) => m.getObjectByName(n), S = h.spec.sculls, W = h.spec.screw, D = h.spec.dives, first = (n) => (n ? at(n) : null);
    const rud = [].concat(h.spec.rudders || []).map(at).filter(Boolean), lids = Object.entries(D.lids || {}).map(([id, deg]) => ({ o: at(id), open: -deg * DEG })).filter((x) => x.o), fins = Object.entries(D.planes || {}).map(([id, k]) => ({ o: at(id), k })).filter((x) => x.o);
    const tubes = first(D.tubes), floats = first(D.floats), floatY = floats ? floats.position.y : 0, screw = W && at(W.piece), hung = first(D.hung);
    const oars = S ? ['left', 'right'].map((k) => { const o = at(S[k]); o.updateMatrix(); o.matrixAutoUpdate = false; return { o, at: o.position.clone(), side: Math.sign(o.position.x), t: 0, out: 0, shear: new THREE.Matrix4() }; }) : null, sw = { x: 0, vx: 0, z: 0, vz: 0 };
    v.works = (dt, s) => {
      const H = v.helm || {}, deep = H.deep || 0, lid = H.lid === undefined ? 1 : H.lid, open = 1 - lid;
      for (const l of lids) l.o.rotation.x = l.open * (3 * open * open - 2 * open * open * open);
      for (const f of fins) f.o.rotation.x = (H.planes || 0) * f.k; for (const r of rud) r.rotation.y = H.rudder || 0;
      /* her floats stay on the water while she goes down under them, and the tubes stretch between */
      const up = floats ? Math.max(0, deep - floatY + 0.02) : 0; if (floats) { floats.position.y = floatY + up; if (tubes) tubes.scale.y = 1 + up / D.tubeM; }
      if (screw) screw.rotation.z += ((H.left === undefined ? s : H.left) * dt * Math.PI * 2) / W.turnM;
      if (hung) for (const [a, w] of [['x', -v.hull.rotation.x], ['z', -v.hull.rotation.z]]) { const k = `v${a}`; sw[k] += ((w - sw[a]) * 11 - sw[k] * 1.1) * dt; sw[a] += sw[k] * dt; hung.rotation[a] = clamp(sw[a], -0.6, 0.6); }
      if (oars) {
        const below = clamp(deep, 0, 1), up2 = mix(S.upRad, S.deepRad, below), rest = mix(S.restLift, 0.12, below);
        oars.forEach((b, i) => {
          const sp = H[i ? 'right' : 'left'] === undefined ? s : H[i ? 'right' : 'left'], on = Math.abs(sp) > 0.08 ? 1 : 0; b.out += clamp(on - b.out, -dt / 0.8, dt / 0.8); b.t += (sp * dt) / S.strokeM;
          const [sweep, li] = stroke(b.t, S.drive), lift = mix(rest, li, b.out), k = mix(0, sweep, b.out) * S.reach, e = b.shear.elements;
          b.o.matrix.makeRotationZ((lift > 0 ? up2 : S.downRad) * lift * b.side); b.shear.identity(); e[2] = k * S.along * b.side; e[6] = -k * S.drop; b.o.matrix.premultiply(b.shear); b.o.matrix.setPosition(b.at); b.o.matrixWorldNeedsUpdate = true;
        });
      }
    };
    v.works(0, 0);
  }

  /* ------------------------------------------------------------ the dog sled */

  const fitted = new Map();     // the harness, cut to the dog's skin once
  /** The harness hangs on the dog's own bones: every point of it takes the weights of the skin nearest to it. */
  function harness(THREE, dog, root) {
    let skin = null; const list = []; dog.traverse((o) => { if (o.isSkinnedMesh) list.push(o); }); if (!list.length) return null; skin = list[0];
    const src = root.getObjectByName('dog-harness'); if (!src) return null;
    if (!fitted.has(src)) {
      const V = THREE.Vector3, P = [], at = new V();
      for (const s of list) { const p = s.geometry.attributes.position, si = s.geometry.attributes.skinIndex, sw = s.geometry.attributes.skinWeight; for (let i = 0; i < p.count; i += 2) { at.fromBufferAttribute(p, i).applyMatrix4(s.bindMatrix); P.push([at.x, at.y, at.z, [si.getX(i), si.getY(i), si.getZ(i), si.getW(i)], [sw.getX(i), sw.getY(i), sw.getZ(i), sw.getW(i)]]); } }
      const inv = skin.bindMatrix.clone().invert(), meshes = [];
      src.traverse((o) => {
        if (!o.isMesh) return; const g = o.geometry.clone(), p = g.attributes.position, I = new Uint16Array(p.count * 4), W = new Float32Array(p.count * 4);
        for (let i = 0; i < p.count; i++) {
          at.fromBufferAttribute(p, i); const best = []; for (const q of P) { const d = (q[0] - at.x) ** 2 + (q[1] - at.y) ** 2 + (q[2] - at.z) ** 2; if (best.length < 5 || d < best[4][0]) { best.push([d, q]); best.sort((a, b) => a[0] - b[0]); if (best.length > 5) best.pop(); } }
          const sum = new Map(); for (const [d, q] of best) q[3].forEach((b, k) => { if (q[4][k]) sum.set(b, (sum.get(b) || 0) + q[4][k] / (d + 1e-3)); });
          const top = [...sum].sort((a, b) => b[1] - a[1]).slice(0, 4), all = top.reduce((a, x) => a + x[1], 0) || 1; top.forEach(([b, w], k) => { I[i * 4 + k] = b; W[i * 4 + k] = w / all; });
        }
        g.applyMatrix4(inv); g.setAttribute('skinIndex', new THREE.BufferAttribute(I, 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(W, 4)); meshes.push([g, o.material]);
      });
      fitted.set(src, meshes);
    }
    return fitted.get(src).map(([g, mat]) => { const s = new THREE.SkinnedMesh(g, mat); s.castShadow = true; s.frustumCulled = false; s.name = 'dog-harness'; skin.parent.add(s); s.position.copy(skin.position); s.quaternion.copy(skin.quaternion); s.scale.copy(skin.scale); s.bind(skin.skeleton, skin.bindMatrix); return s; });
  }
  /** The sculpted sled in place of the built one, its nose dog where the built team's was, and a dog on every trace once the dog's own file is in. */
  function sled(THREE, out, h, o) {
    VF().load(THREE, h, (root) => {
      if (out.userData.sculpted) return;
      const v = out.userData.vehicle, T = h.spec.team, m = root.clone(true), at = (n) => m.getObjectByName(n), g = new THREE.Group(), L = h.spec.loads, load = o.hold === undefined ? 'full' : o.hold;
      for (const c of out.children) c.visible = false;
      g.position.z = -T.noseM; g.add(m); out.add(g); out.userData.sculpted = true; v.model = m; v.worn = [h.id]; v.body = g;
      if (L) for (const id of new Set(Object.values(L))) { const p = at(id); if (p) p.visible = L[load] === id; }
      const d = at('driver'); v.lead = { x: d.position.x, y: d.position.y, z: g.position.z + d.position.z }; v.rides = true; v.length = T.noseM + h.spec.lengthM / 2 + 0.6;
      v.team = []; v.gallopMps = T.gallopMps; v.spots = [];
      const kind = VF().teamForm('dog', KIT()), W = global.Wildlife, trace = at('trace').position, line = new THREE.MeshLambertMaterial({ color: T.line }), up = new THREE.Vector3(0, 1, 0), ropes = [];
      /* a line from `a` to `b`, each asked where it is again whenever the team bends round a turn */
      const rope = (a, b, r) => { const q = new THREE.Mesh(new THREE.CylinderGeometry(r, r, 1, 5), line); g.add(q); ropes.push(() => { const p = a(), e = b(), n = p.distanceTo(e); q.scale.y = n; q.position.copy(p).add(e).multiplyScalar(0.5); q.quaternion.setFromUnitVectors(up, e.sub(p).normalize()); }); };
      v.lash = () => { for (const r of ropes) r(); };
      const on = T.at.slice(0, o.team === undefined ? T.at.length : o.team), V = (x, y, z) => new THREE.Vector3(x, y, z), led = on.filter((p) => !p[3]);
      /* where the gangline is, z metres ahead of the sled's middle: down the middle of the pairs, wherever they have got to */
      const mid = (z) => { const rows = [...new Set(led.map((p) => p[1]))].sort((a, b) => a - b).map((r) => { const all = v.team.filter((_, i) => !on[i][3] && on[i][1] === r), n = all.length || 1; return V(all.reduce((a, d) => a + d.position.x, 0) / n, all.reduce((a, d) => a + d.position.y, 0) / n + T.lineY, all.reduce((a, d) => a + d.position.z, 0) / n + T.lineAheadM); }); rows.unshift(trace.clone()); const at0 = [trace.z, ...[...new Set(led.map((p) => p[1]))].sort((a, b) => a - b).map((r) => r + T.lineAheadM)]; let k = 0; while (k < rows.length - 2 && z > at0[k + 1]) k++; return rows[k].clone().lerp(rows[k + 1], clamp((z - at0[k]) / (at0[k + 1] - at0[k]), 0, 1)); };
      if (led.length) { const rows = [...new Set(led.map((p) => p[1]))].sort((a, b) => a - b); rows.forEach((r, k) => rope(() => mid(k ? rows[k - 1] + T.lineAheadM : trace.z), () => mid(r + T.lineAheadM), 0.012)); }
      const tug = { y: T.tug[0], z: T.tug[1] };
      on.forEach(([x, z, deg, spare], i) => {
        const [coat, belly] = T.coats[i % T.coats.length], slot = new THREE.Group(), form = { ...kind.form, height: T.heightM, length: T.lengthM, coat, belly };
        slot.position.set(x, 0, z); slot.rotation.y = (deg || 0) * DEG; g.add(slot); v.team.push(slot); v.spots.push({ x, z, i });
        slot.userData.team = { phase: (i * 0.37) % 1, nod: i * 1.3, swish: i * 2.1 };
        if (!spare && x) rope(() => V(0, tug.y, tug.z).applyQuaternion(slot.quaternion).add(slot.position), () => mid(Math.max(trace.z + 0.1, z + tug.z - 0.75)), 0.009);
        const put = (b) => {
          for (const c of [...slot.children]) slot.remove(c); slot.add(b); slot.userData.animal = b.userData.animal; if (!b.userData.animal.hero) return;
          b.userData.animal.hero.mixer.update(i * 0.137);       // so no two are in step
          VF().load(THREE, { id: T.harness, base: h.base }, (r2) => { b.updateMatrixWorld(true); harness(THREE, b, r2); });
        };
        put(W.wear(THREE, { id: 'dog', form, hero: 'husky' }, { male: true, roll: 0.5, onArrive: put }));
      });
      v.lash();
      VF().lights(THREE, v, root, m, h);
      if (v.onLead) v.onLead(v.lead);
      if (v.onWorn) v.onWorn(m);
    });
  }
  /** The driver on the runners: feet on the footboards, hands on the bar, a little lean. Called after the body has been stood there. */
  function stand(THREE, vehicle, body) {
    const v = vehicle.userData.vehicle, mark = v && v.model && v.model.getObjectByName('hands'); if (!mark) return false;
    return onBar(THREE, body, mark, 0.22, { bow: (v.helm && v.helm.crouch) || 0.12 });
  }

  global.Runabouts = { pumpCart, sled, boat, hold, loose, onBar, stand, linkage, stroke };
})(typeof window !== 'undefined' ? window : globalThis);
