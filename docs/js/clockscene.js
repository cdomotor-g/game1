/*
 * game1 clockscene - the abandoned castle in the deep woods, on screen (docs/art/sheets/abandoned-castle.md; P-131, PROPOSED).
 *
 * Stood by docs/js/world.js for a table set with `clockwork: true` (docs/js/clockwork.js holds the rules, and the switch).
 * Where it stands is found as the ruined castle's place is (docs/js/ruin.js site), further out and off the road, with a ring
 * of tall trees round it. Every room is walked in the world's own scene, by the castles' walker (docs/js/castle.js).
 *
 * What moves here moves as the numbers say (data/clockwork.json `moves`), never by a made film:
 *   the beam    turns about its foot as the pole goes down, and a stone holds it up after
 *   the gears   the ones you fitted hang on the board's own pins, turned so their teeth meet, and turn as Clockwork.train says
 *   the door    rolls aside on the same turn, as far as its own rim goes round
 *   the clock   keeps time; the model windmill and the little crane move when somebody has tried them
 *
 *   ClockScene.woods(spec, seat)     where the trees stand thick round it, in its own metres: [{ x, z, h, turn, shade }]
 *   ClockScene.create(THREE, opts)   the model, the rooms and what E is at
 */
(function (global) {
  'use strict';
  const D2R = Math.PI / 180, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), ease = (k) => k * k * (3 - 2 * k);
  const hash = (a, b) => { const s = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return s - Math.floor(s); };

  /** A ring of trees round it, close together: none on the way in, and a gap before the gate so that it can be seen from there. `gate` is where the way comes in. */
  function woods(spec) {
    const W = spec.woods, G = spec.site.gate, out = [], [r0, r1] = W.ringM;
    for (let r = r0, n = 0; r <= r1; r += W.apartM, n++) {
      const many = Math.floor((Math.PI * 2 * r) / W.apartM);
      for (let k = 0; k < many; k++) {
        const a = ((k + (n % 2) / 2) / many) * Math.PI * 2, j = (q) => (hash(k + 1, n * 17 + q) - 0.5) * W.apartM * 0.7;
        const x = Math.cos(a) * r + j(1), z = Math.sin(a) * r + j(2) + 1;
        if (z > G[1] - 2 && Math.abs(x - G[0]) < W.gapM) continue;
        out.push({ x, z, h: W.heightM[0] + (W.heightM[1] - W.heightM[0]) * hash(k + 3, n + 7), turn: hash(k, n) * Math.PI * 2, shade: (hash(n, k) - 0.5) * 0.16 });
      }
    }
    return out;
  }

  /** `opts`: C (data/clockwork.json), spec (world.clockwork), base, weathered(m), onOutside. */
  function create(THREE, opts) {
    const C = opts.C, S = opts.spec, L = S.light, MV = C.moves, V3 = THREE.Vector3, W = global.Castle.walker(C), CW = global.Clockwork;
    const group = new THREE.Group(), mat = new THREE.Matrix4(), inv = new THREE.Matrix4(), N = {}, H = {}, picks = [], board = new THREE.Group();
    group.name = 'clockwork'; group.visible = false; group.matrixAutoUpdate = false;
    const rooms = new Map(C.rooms.map((r) => [r.id, r]));
    const st = { ready: false, failed: false, at: null, view: {}, seen: false, t: 0, lamp: 0, beam: 0, door: 0, mill: 0, sail: 0, crane: 0, paused: false, gears: [] };
    const U = { uClockLamp: { value: 0 }, uClockHand: { value: new THREE.Color(L.lantern.colour) }, uClockFar: { value: L.lantern.farM } };
    const got = (f) => new Promise((ok, no) => new THREE.GLTFLoader().load(f, ok, undefined, no));

    /** Its own paint: the light each corner sees was worked out in Blender (tools/blender/ruin_light.py), and your lantern is added to it. */
    function paint(m) {
      m.envMapIntensity = 0;
      m.onBeforeCompile = (sh) => {
        Object.assign(sh.uniforms, U);
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 uv2; varying vec2 vSeen;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvSeen = uv2;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vSeen; uniform float uClockLamp, uClockFar; uniform vec3 uClockHand;')
          .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
{
  float sky = pow(clamp(vSeen.x, 0.0, 1.0), ${Number(L.skyPower).toFixed(3)}), sun = smoothstep(${Number(L.sun[0]).toFixed(3)}, ${Number(L.sun[1]).toFixed(3)}, vSeen.y);
  reflectedLight.indirectDiffuse *= sky; reflectedLight.indirectSpecular *= sky;
  reflectedLight.directDiffuse *= sun; reflectedLight.directSpecular *= sun;
  float far = length(vViewPosition), face = 0.35 + 0.65 * clamp(dot(geometry.normal, normalize(vViewPosition)), 0.0, 1.0);
  reflectedLight.directDiffuse += material.diffuseColor * uClockHand * uClockLamp * face / (1.0 + (far * far) / (uClockFar * uClockFar));
}`);
      };
      m.customProgramCacheKey = () => 'clockwork';
      return opts.weathered ? opts.weathered(m) : m;
    }
    function dress(root, m) {
      root.updateMatrixWorld(true);
      root.traverse((o) => { if (o.name) N[o.name] = o; if (o.isMesh) { o.geometry.computeBoundingBox(); o.geometry.computeBoundingSphere(); o.material = m; o.castShadow = o.receiveShadow = true; o.userData = { ...o.userData, kind: 'clockwork', do: 'far' }; } });
    }
    /** Hang a part of the model on the point it turns about: `at` in the castle's own metres. */
    function hang(name, at) { const g = new THREE.Group(); g.position.set(...at); group.add(g); g.updateMatrixWorld(true); if (N[name]) g.attach(N[name]); return (H[name] = g); }

    let sent = false;
    async function send() {
      if (sent) return; sent = true;
      try {
        const [a, b] = await Promise.all([got(`${opts.base}clockwork.glb`), got(`${opts.base}clockwork-rooms.glb`)]);
        let m = null; a.scene.traverse((o) => { if (o.isMesh && !m) m = paint(o.material); });
        dress(a.scene, m); dress(b.scene, m);
        a.scene.traverse((o) => { if (o.isMesh) picks.push(o); });
        /* hung while the castle stands at nothing: then a point of its own metres is a point of the world's */
        const was = group.matrix.clone(); group.matrix.identity(); group.updateMatrixWorld(true);
        group.add(a.scene); st.inside = b.scene; group.add(b.scene); group.updateMatrixWorld(true);
        for (const k of ['beam', 'door', 'pole', 'sails', 'mill_a', 'mill_b', 'arm', 'pendulum']) hang(k, MV[k].at);
        for (const [k, side] of [['pan_l', -1], ['pan_r', 1]]) hang(k, [MV.arm.at[0] + side * MV.arm.armM, MV.arm.at[1], MV.arm.at[2]]);
        /* a gear of every size hangs at the big wheel's place in the model: they are lent to the pins from there */
        const B = MV.board; st.mould = {};
        for (const g of [8, 12, 16, 20, 24]) { const o = N[`g${g}`]; if (!o) continue; const q = new THREE.Group(); q.position.set(B.eastM, B.upM, B.z); group.add(q); q.updateMatrixWorld(true); q.attach(o); group.remove(q); st.mould[g] = q; }
        if (N.handle) { const h = C.gears.handle.at; hang('handle', [B.eastM - h[0] * B.m, B.upM + h[1] * B.m, B.z]); }
        group.add(board); if (N.jug) st.jugY = N.jug.position.y;
        group.matrix.copy(was); group.updateMatrixWorld(true);
        st.ready = true; sync(st.view, true); if (opts.onOutside) opts.onOutside();
      } catch (e) { st.failed = true; st.why = String(e && e.message); }
    }

    /** The gears on the board: the handle's, the big wheel's, and the ones on the pins. */
    function fitGears(set) {
      const key = JSON.stringify(set || {}); if (st.set === key) return; st.set = key;
      while (board.children.length) board.remove(board.children[0]);
      const B = MV.board; st.gears = [];
      for (const g of CW.train(set || { handle: 0, pins: {} }).gears) {
        const from = st.mould[g.teeth]; if (!from) continue;
        const o = from.clone(); o.visible = true; o.traverse((x) => { x.visible = true; }); o.position.set(B.eastM - g.at[0] * B.m, B.upM + g.at[1] * B.m, B.z); board.add(o);
        st.gears.push({ o, phase: g.phase || 0, speed: g.speed || 0 });
      }
      turnGears();
    }
    /** You look at the board from the side its z grows away from, so a turn to the left on the board is a turn the other way about z. */
    const turnGears = () => { const k = st.hand || 0; for (const g of st.gears) g.o.rotation.z = -(g.phase + g.speed * k); if (H.handle) H.handle.rotation.z = -k; };

    /** What the table says of it (docs/js/clockwork.js view). What was done before you came stands done; what you do now is seen to happen. */
    function sync(v, now) {
      st.view = v || {}; if (!st.ready) return; const q = st.view;
      if (now || !st.seen) { st.beam = q.beam ? 1 : 0; st.door = q.door ? 1 : 0; st.hand = q.door ? turnsToOpen(q.set) : 0; st.seen = !!v; }
      const has = (id) => (q.got || []).includes(id);
      for (const g of C.gears.list) { const o = N[`find_${g.id}`]; if (o) o.visible = !has(g.id); }
      if (N.jug) N.jug.position.y = st.jugY - (has('g12') ? 0.077 : 0);
      if (N.bird) N.bird.visible = !q.bird;
      fitGears(q.door ? q.set : null); pose();
    }
    /** How far round the handle goes, in radians, to roll the door its whole way: the big wheel turns it once round. */
    const turnsToOpen = (set) => { const w = set ? CW.train(set).wheel : 1; return (Math.PI * 2) / Math.max(0.2, Math.abs(w || 1)); };

    /** Stand everything that moves where it is now. */
    function pose() {
      const b = ease(st.beam), d = ease(st.door);
      const about = (g, axis, a) => g && g.quaternion.setFromAxisAngle(new V3(...axis).normalize(), a);
      about(H.beam, MV.beam.axis, b * MV.beam.liftDeg * D2R);
      if (H.pole) { const P = MV.pole; about(H.pole, P.axis, b * P.deg * D2R); H.pole.position.set(P.at[0] + P.slide[0] * b, P.at[1] + P.slide[1] * b, P.at[2] + P.slide[2] * b); }
      if (N.prop) N.prop.visible = st.beam >= 0.97;
      if (H.door) { const P = MV.door; H.door.position.z = P.at[2] - P.roll * d; H.door.rotation.x = -(P.roll * d) / P.at[1]; }
      if (st.view.door) { st.hand = turnsToOpen(st.view.set) * d; turnGears(); }
      if (H.pendulum) about(H.pendulum, MV.pendulum.axis, Math.sin((st.t * Math.PI) / MV.pendulum.beatS) * MV.pendulum.deg * D2R);
      if (H.mill_a) { H.mill_a.rotation.z = st.sail; H.mill_b.rotation.z = (-st.sail * MV.mill_a.teeth) / MV.mill_b.teeth + Math.PI / MV.mill_b.teeth; }
      if (H.sails) H.sails.rotation.z = st.sail;
      if (H.arm) {
        const a = Math.sin(st.t * 1.7) * 0.11 * clamp(st.crane / 6, 0, 1); H.arm.rotation.z = a;
        for (const [g, side] of [[H.pan_l, -1], [H.pan_r, 1]]) { g.position.x = MV.arm.at[0] + side * MV.arm.armM * Math.cos(a); g.position.y = MV.arm.at[1] + side * MV.arm.armM * Math.sin(a); }
      }
    }

    /* ---- the frame: `dark` 0 by day to 1 by night, `far` how far off you are */
    function update(dt, dark, far) {
      if (!st.ready || !group.visible) return;
      st.t += dt; const near = far < S.nearM; st.inside.visible = board.visible = near; for (const k in H) H[k].visible = near;
      const night = clamp((dark - 0.3) * 2, 0, 1), R = L.lantern, want = st.at ? Math.max(R.rooms[st.at.room] || 0, R.night * night) : near ? R.yard * night : 0;
      st.lamp += (want - st.lamp) * Math.min(1, dt * 2.5);
      U.uClockLamp.value = st.lamp * (1 + 0.05 * Math.sin(st.t * 9.1) + 0.04 * Math.sin(st.t * 15.7 + 1));
      if (!near) return;
      /* nothing moves behind a puzzle's sheet: it waits until you are looking */
      if (!st.paused) {
        st.beam = clamp(st.beam + (st.view.beam ? dt / 1.8 : -1), 0, 1); st.door = clamp(st.door + (st.view.door ? dt / 4.5 : -1), 0, 1);
        if (st.mill > 0) { st.mill -= dt; st.sail += dt * 1.5 * clamp(st.mill / 4, 0, 1); }
        if (st.crane > 0) st.crane -= dt;
      }
      pose();
    }

    /* ---- where you are, and what E is at */
    function stand(p) { st.at = { x: p.x, y: p.y, z: p.z, out: true, room: p.room }; return st.at; }
    /* the way under the beam and through the door is there once each is out of the way, not before */
    const open = () => ({ beam: st.view.beam && st.beam > 0.6, door: st.view.door && st.door > 0.75 });
    const walk = (x, z) => (st.at = W.step(st.at, x, z, open()));
    function reach(camera) {
      if (!st.at || !st.ready) return null; inv.copy(mat).invert();
      const c = camera.position.clone().applyMatrix4(inv), look = camera.getWorldDirection(new V3()).transformDirection(inv), R = S.reach; let best = null;
      for (const x of C.spots) {
        if (x.room !== st.at.room || (x.when && !st.view[x.when]) || (x.when_not && st.view[x.when_not])) continue;
        const name = CW.nameOf(x, st.view); if (!name) continue;
        const d = new V3(...x.at).sub(c), far = Math.hypot(d.x, d.z), off = d.normalize().angleTo(look) / D2R, m = x.m || R.m, deg = x.deg || R.deg, wide = far < 1.4 ? deg * 1.7 : deg;
        if (far < m && off < wide && (!best || off / wide + far / m < best.off)) best = { off: off / wide + far / m, x, name };
      }
      return best ? { kind: 'clockwork', do: best.x.do, id: best.x.id, name: best.name } : null;
    }

    return {
      group, picks, words: C.words, reach, walk, stand, update, sync, send, walker: W, matrix: mat, open,
      get ready() { return st.ready; }, get outside() { return st.ready; }, get failed() { return st.failed; }, get at() { return st.at; }, get view() { return st.view; },
      place(s) { mat.makeRotationY(s.yaw).setPosition(s.x, s.level + S.site.overPadM, s.z); group.matrix.copy(mat); group.updateMatrixWorld(true); },
      quit() { st.at = null; },
      /** While a sheet lies over the castle nothing in it moves, so that what you did is seen when you look up. */
      pause(on) { st.paused = !!on; },
      /** Somebody has tried one of the toys: it goes on moving a while. */
      play(id) { if (id === 'windmill') st.mill = 24; if (id === 'crane') st.crane = 14; },
      solid: (x, z) => { const k = S.keep; return (x > k[0] && x < k[1] && z > k[2] && z < k[3]) || W.blocked('yard', C.zones[0].y, x, z); },
      spotOf: (id) => C.spots.find((s) => s.id === id) || null, name: (id) => (rooms.get(id) || {}).name || '',
      state: () => ({ kind: 'clockwork', ready: st.ready, failed: st.failed, why: st.why, at: st.at, room: st.at && st.at.room, lamp: st.lamp, beam: st.beam, door: st.door, nodes: Object.keys(N) }),
    };
  }

  global.ClockScene = { woods, create };
  if (typeof module !== 'undefined' && module.exports) module.exports = global.ClockScene;
})(typeof window !== 'undefined' ? window : globalThis);
