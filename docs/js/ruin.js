/*
 * game1 ruin - the ruined castle on its hill by the road, on screen (docs/art/sheets/ruined-castle.md; P-128, PROPOSED).
 *
 * Switched by data/components.json world.ruin.live; `?ruin=on` starts a game with it and `?ruin=off` one without it
 * on one screen, and a table then has to be set with it (docs/js/raven.js), which it is only with the castle.
 *
 * It stands on a hill made for it in the hex the road runs out through, its gate arch to the road. It has no roof, so
 * there is no scene of its own: every room is walked in the world's own, under its sun and its weather. Where you may
 * stand is data (data/ruin.json), walked by the castle's own walker (docs/js/castle.js).
 *
 * Three things are its own:
 *   the cellar   the ground is one sheet and has no holes, so the cellar is drawn first, then two lids nobody sees
 *                are laid over the stair and the hole in the floor: the land behind them is not drawn
 *   the light    how much open sky each corner sees is worked out in Blender (tools/blender/ruin_light.py) and kept in
 *                the models' second set of picture coordinates; the sun and the sky are turned down by it
 *   a lantern    yours, lit by itself in the cellar and after dark; worked out in the ruin's own paint, not a lamp
 *
 *   Ruin.on(spec)                 is it switched on
 *   Ruin.site(q)                  where it stands: { x, z, yaw, level, side } or null
 *   Ruin.create(THREE, opts)      the model, the rooms and what E is at
 */
(function (global) {
  'use strict';
  const D2R = Math.PI / 180, clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  function on(spec) {
    let q = null; try { q = new URLSearchParams(global.location.search).get('ruin'); } catch (e) { /* no page */ }
    return q ? q === 'on' : !!(spec && spec.live);
  }

  /** The middle of its levelled ground, and its turned half sizes, for a ruin stood at (x, z) turned by `yaw`. */
  const middle = (F, x, z, yaw) => ({ x: x + Math.cos(yaw) * F.padAt[0] + Math.sin(yaw) * F.padAt[1], z: z - Math.sin(yaw) * F.padAt[0] + Math.cos(yaw) * F.padAt[1] });

  /**
   * A place beside the road, either side of it, the gate to the road: `q.spec` world.ruin.site, `q.H` the ground,
   * `q.wet(x, z)`, `q.taken(x, z)` for what is there already, `q.away` { x, z } of the castle, to stand clear of it.
   */
  function site(q) {
    const F = q.spec; let best = null;
    for (const side of [1, -1]) for (const out of F.outM) for (const along of F.alongM) {
      const x = side * out, z = -along, yaw = -side * Math.PI / 2, m = middle(F, x, z, yaw), s = Math.sin(yaw), c = Math.cos(yaw);
      let sum = 0, n = 0, lo = Infinity, hi = -Infinity, wet = 0, taken = false;
      for (let a = -1; a <= 1.01 && !taken; a += 0.25) for (let b = -1; b <= 1.01 && !taken; b += 0.25) {
        const px = m.x + c * a * F.halfM[0] + s * b * F.halfM[1], pz = m.z - s * a * F.halfM[0] + c * b * F.halfM[1], h = q.H(px, pz);
        sum += h; n++; lo = Math.min(lo, h); hi = Math.max(hi, h); if (q.wet(px, pz)) wet++; if (q.taken(px, pz)) taken = true;
      }
      if (taken || wet / n > F.wetMost) continue;
      /* and a dry way in from the road */
      let way = 0; for (let k = 1; k <= 8; k++) if (q.wet(x - side * (F.gate[1] + (out - F.gate[1]) * k / 9), z - side * F.gate[0])) way++;
      const score = (wet / n) * 90 + (way / 8) * 30 + (hi - lo) + Math.abs(out - F.likeM[0]) * 0.15 + Math.abs(along - F.likeM[1]) * 0.1 + Math.max(0, Math.abs(sum / n + F.hillM - q.H(0, m.z) - 3) - 1.5) * 1.2 - (q.away ? Math.min(90, Math.hypot(x - q.away.x, z - q.away.z)) * 0.1 : 0);
      if (!best || score < best.score) best = { x, z, yaw, side, score, wet: wet / n, way: way / 8, level: sum / n, m };
    }
    if (!best) return null;
    best.level = Math.max(best.level + F.hillM, q.dry === undefined ? -Infinity : q.dry);
    return best;
  }

  /* ------------------------------------------------------------ on screen */

  /** `opts`: C (data/ruin.json), spec (world.ruin), base, weathered(m), onOutside. */
  function create(THREE, opts) {
    const C = opts.C, S = opts.spec, L = S.light, V3 = THREE.Vector3, W = global.Castle.walker(C);
    const group = new THREE.Group(), mat = new THREE.Matrix4(), inv = new THREE.Matrix4(), N = {}, picks = [];
    group.name = 'ruin'; group.visible = false; group.matrixAutoUpdate = false;
    const rooms = new Map(C.rooms.map((r) => [r.id, r]));
    const st = { ready: false, outside: false, failed: false, at: null, view: {}, t: 0, lid: 0, lamp: 0, show: 0 };
    const U = { uRuinLamp: { value: 0 }, uRuinHand: { value: new THREE.Color(L.lantern.colour) }, uRuinFar: { value: L.lantern.farM } };
    const got = (f) => new Promise((ok, no) => new THREE.GLTFLoader().load(f, ok, undefined, no));

    /** The ruin's own paint: the light of the open sky and the sun turned down by what each corner can see, and the lantern. */
    function paint(m) {
      m.envMapIntensity = 0;
      m.onBeforeCompile = (sh) => {
        Object.assign(sh.uniforms, U);
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 uv2; varying vec2 vRuin;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvRuin = uv2;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec2 vRuin; uniform float uRuinLamp, uRuinFar; uniform vec3 uRuinHand;')
          .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
{
  float sky = pow(clamp(vRuin.x, 0.0, 1.0), ${Number(L.skyPower).toFixed(3)}), sun = smoothstep(${Number(L.sun[0]).toFixed(3)}, ${Number(L.sun[1]).toFixed(3)}, vRuin.y);
  reflectedLight.indirectDiffuse *= sky; reflectedLight.indirectSpecular *= sky;
  reflectedLight.directDiffuse *= sun; reflectedLight.directSpecular *= sun;
  float far = length(vViewPosition), face = 0.35 + 0.65 * clamp(dot(geometry.normal, normalize(vViewPosition)), 0.0, 1.0);
  reflectedLight.directDiffuse += material.diffuseColor * uRuinHand * uRuinLamp * face / (1.0 + (far * far) / (uRuinFar * uRuinFar));
}`);
      };
      m.customProgramCacheKey = () => 'ruin';
      return opts.weathered ? opts.weathered(m) : m;
    }

    /** What nobody sees and the land is not drawn behind: one over the stair down, one over the hole in the floor. */
    function lids() {
      const m = new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.FrontSide, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8 });
      for (const [x0, x1, z0, z1] of S.holes) {
        const g = new THREE.PlaneGeometry(x1 - x0, z1 - z0); g.rotateX(-Math.PI / 2); g.translate((x0 + x1) / 2, S.holeY, (z0 + z1) / 2);
        const o = new THREE.Mesh(g, m); o.renderOrder = -9; o.name = 'lid'; group.add(o);
      }
    }
    function dress(root, m) {
      root.updateMatrixWorld(true);
      root.traverse((o) => { if (o.name) N[o.name] = o; if (o.isMesh) { o.geometry.computeBoundingBox(); o.geometry.computeBoundingSphere(); o.material = m; o.castShadow = o.receiveShadow = true; o.userData = { ...o.userData, kind: 'ruin', do: 'far' }; } });
    }
    let sent = false;
    /** Send for it: the castle beside the village comes first, and the town before either. */
    async function send() {
      if (sent) return; sent = true;
      try {
        const [a, b] = await Promise.all([got(`${opts.base}ruin.glb`), got(`${opts.base}ruin-rooms.glb`)]);
        let m = null; a.scene.traverse((o) => { if (o.isMesh && !m) m = paint(o.material); });
        dress(a.scene, m); dress(b.scene, m);
        for (const k of S.below) if (N[k]) N[k].traverse((o) => { if (o.isMesh) { o.renderOrder = -10; o.castShadow = false; } });
        /* its walls go down a little into the two holes, so they are drawn before the lids as well */
        for (const q of [a.scene, N.rooms]) q.traverse((o) => { if (o.isMesh) o.renderOrder = -10; });
        a.scene.traverse((o) => { if (o.isMesh) picks.push(o); });
        group.add(a.scene); group.add(b.scene); lids();
        /* the lid was made standing open: hung on its hinge, it is shut by turning that */
        st.hinge = new THREE.Group(); st.hinge.position.set(...S.lid.hinge); group.add(st.hinge); group.updateMatrixWorld(true); st.hinge.attach(N.lid); group.updateMatrixWorld(true);
        st.ready = st.outside = true; sync(st.view); if (opts.onOutside) opts.onOutside();
      } catch (e) { st.failed = true; st.why = String(e && e.message); }
    }

    /** What the table says of it (docs/js/raven.js view): whether the stones are down, and the chest open. */
    function sync(v) {
      /* opened in front of you, the chest shows what is in it for a moment before it is yours */
      if (v && v.chest && st.ready && st.seen === false) st.show = S.lid.showS;
      st.view = v || {}; if (v) st.seen = !!v.chest; if (!st.ready) return;
      N.shut.visible = !st.view.stones; N.opened.visible = !!st.view.stones;
      N.treasure.visible = !st.view.chest || st.show > 0;
    }

    /* ---- the frame: `dark` 0 by day to 1 by night, `far` how far off you are */
    function update(dt, dark, far) {
      if (!st.ready || !group.visible) return;
      st.t += dt;
      if (st.show > 0 && (st.show -= dt) <= 0) N.treasure.visible = false;
      const near = far < S.nearM;
      for (const k of S.below) if (N[k] && k !== 'shut' && k !== 'opened' && k !== 'treasure') N[k].visible = near;
      const want = st.at ? Math.max(L.lantern.rooms[st.at.room] || 0, L.lantern.night * clamp((dark - 0.3) * 2, 0, 1)) : near ? L.lantern.yard * clamp((dark - 0.3) * 2, 0, 1) : 0;
      st.lamp += (want - st.lamp) * Math.min(1, dt * 2.5);
      U.uRuinLamp.value = st.lamp * (1 + 0.05 * Math.sin(st.t * 9.1) + 0.04 * Math.sin(st.t * 15.7 + 1));
      st.lid += ((st.view.chest ? 1 : 0) - st.lid) * Math.min(1, dt * 1.8);
      if (st.hinge) st.hinge.rotation.z = (1 - st.lid) * S.lid.shutDeg * D2R;
    }

    /* ---- where you are, and what E is at */
    function stand(p) { st.at = { x: p.x, y: p.y, z: p.z, out: true, room: p.room }; return st.at; }
    const walk = (x, z) => (st.at = W.step(st.at, x, z, st.view));
    function reach(camera) {
      if (!st.at || !st.ready) return null; inv.copy(mat).invert();
      const c = camera.position.clone().applyMatrix4(inv), look = camera.getWorldDirection(new V3()).transformDirection(inv), R = S.reach; let best = null;
      for (const x of C.spots) {
        if (x.room !== st.at.room || (x.when && !st.view[x.when]) || (x.do === 'stones' && st.view.stones)) continue;
        const d = new V3(...x.at).sub(c), far = Math.hypot(d.x, d.z), off = d.normalize().angleTo(look) / D2R, m = x.m || R.m, deg = x.deg || R.deg, wide = far < 1.4 ? deg * 1.7 : deg;
        if (far < m && off < wide && (!best || off / wide + far / m < best.off)) best = { off: off / wide + far / m, x };
      }
      return best ? { kind: 'ruin', do: best.x.do, id: best.x.id, name: global.Raven ? global.Raven.nameOf(best.x, st.view) : best.x.name } : null;
    }

    return {
      group, picks, words: C.words, reach, walk, stand, update, sync, send, walker: W, matrix: mat,
      get ready() { return st.ready; }, get outside() { return st.outside; }, get failed() { return st.failed; }, get at() { return st.at; }, get view() { return st.view; },
      place(s) { mat.makeRotationY(s.yaw).setPosition(s.x, s.level + S.site.overPadM, s.z); group.matrix.copy(mat); group.updateMatrixWorld(true); },
      quit() { st.at = null; },
      /** Whether a thing on a horse, or put down from above, would stand in its walls: in the ruin's own metres. */
      solid: (x, z) => { const k = S.keep; return (x > k[0] && x < k[1] && z > k[2] && z < k[3]) || W.blocked('yard', C.zones[0].y, x, z); },
      spotOf: (id) => C.spots.find((s) => s.id === id) || null, name: (id) => (rooms.get(id) || {}).name || '',
      state: () => ({ kind: 'ruin', ready: st.ready, failed: st.failed, why: st.why, at: st.at, room: st.at && st.at.room, lamp: st.lamp, nodes: Object.keys(N) }),
    };
  }

  global.Ruin = { on, site, middle, create };
  if (typeof module !== 'undefined' && module.exports) module.exports = global.Ruin;
})(typeof window !== 'undefined' ? window : globalThis);
