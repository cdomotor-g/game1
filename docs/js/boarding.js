/*
 * game1 boarding - pirates met at sea, seen (docs/js/pirates.js; draft rules P-07, P-57 and P-72, PROPOSED and switched off:
 * components.json world.pirates).
 *
 * The meeting on a screen of its own, in 3D: the pirates' ship runs yours down, you fight, pay or run, and a fight is fought
 * with swords on the deck, one pirate at a time.
 *
 * THE RULES EXIST ONCE. Every button is a hero move (`{ kind: 'hero', do }`) sent through the page's own act(); what each
 * answer costs is Pirates.view, what a fight allows is Battles.view, and who falls is the health the dice took (`roll`). The
 * swords only act out what the dice have already said, so a skipped scene ends the same. Nothing here is a rule.
 *
 *   Boarding.mount(D, ctx)      the screen: render() whenever the table may have moved, open, close, isOpen, handles(hero)
 *   Boarding.stage(THREE, o)    the scene alone, with no page: tools/check-pirates.mjs and docs/world/pirates.html use it too
 *
 * The scene is the two ships' own models (VehicleForm.load), the people's (TownLife.person), and the moves and two swords of
 * models/moves/boarding.glb, made by tools/moves/bake.py. There are two sets of the moves, `mixed` and `given`: the
 * people come from two families whose legs hang differently. Your ship stands still at the middle and the sea goes by; whoever
 * is aboard a ship is a child of her hull, so they ride her.
 *
 * Numbers and colours are components.json world.pirates.scene; which deck has room for a fight is its `decks`.
 */
(function (global) {
  'use strict';

  const raw = () => global.GameData.raw, S = () => raw().components.world.pirates.scene, P = () => raw().pirates;
  const D2R = Math.PI / 180, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), mix = (a, b, k) => a + (b - a) * k, ease = (a) => a * a * (3 - 2 * a);

  /* ============================================================ the scene */

  /**
   * o: { ship, foe: model ids; crew: people model ids, in the order they fall; hero: { people, seed, dress }; base }
   * -> { scene, camera, ready(cb), step(dt), size(w, h, foot), busy(), skip(), dispose() } and the plays, each with a callback
   *    for when it is over: chase, alongside, exchange(roll, left, cb), pay(n, cb), run(cb), leave(how, cb).
   */
  function stage(THREE, o) {
    const K = S(), F = K.fight, base = o.base || '', scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(K.fov, 1.6, 0.1, 400);
    const V3 = (x, y, z) => new THREE.Vector3(x, y, z), hue = (c) => new THREE.Color(c).convertSRGBToLinear();
    scene.background = hue(K.sky); scene.fog = new THREE.Fog(hue(K.sky), K.fog[0], K.fog[1]);
    scene.add(new THREE.HemisphereLight(hue(K.over), hue(K.under), K.hemi));
    const sun = new THREE.DirectionalLight(hue(K.sunTint), K.sun); sun.position.set(...K.sunAt); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.02;
    Object.assign(sun.shadow.camera, { left: -13, right: 13, top: 13, bottom: -13, near: 1, far: 60 }); scene.add(sun, sun.target);

    let left = 0, waiting = [], dead = false, now = 0, speed = 0, sea = 0;
    const want = () => { left += 1; let once = false; return () => { if (once) return; once = true; left -= 1; if (!left && !dead) setTimeout(() => { if (!left && !dead) { settle(); for (const f of waiting.splice(0)) f(); } }, 0); }; };

    /* ---------------------------------------------------------- the sea */
    const N = K.waves.cells, W = K.waves.wideM, water = new THREE.PlaneGeometry(W, W, N, N).rotateX(-Math.PI / 2), wp = water.attributes.position, wn = water.attributes.normal;
    const seaM = new THREE.Mesh(water, new THREE.MeshStandardMaterial({ color: hue(K.sea), roughness: 0.42, metalness: 0.05, flatShading: false })); seaM.receiveShadow = true; seaM.name = 'sea'; scene.add(seaM);
    const far = new THREE.Mesh(new THREE.RingGeometry(W * 0.48, 390, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: hue(K.seaFar) })); far.position.y = -0.35; far.name = 'sea-far'; scene.add(far);
    function swell(x, z) { let y = 0; for (const [a, kx, kz, w] of K.waves.of) y += a * Math.sin(kx * x + kz * (z + sea) + w * now); return y; }
    function wet() {
      for (let i = 0; i < wp.count; i++) {
        const x = wp.getX(i), z = wp.getZ(i); let y = 0, dx = 0, dz = 0;
        for (const [a, kx, kz, w] of K.waves.of) { const q = kx * x + kz * (z + sea) + w * now; y += a * Math.sin(q); const c = a * Math.cos(q); dx += c * kx; dz += c * kz; }
        const n = Math.hypot(dx, 1, dz); wp.setY(i, y); wn.setXYZ(i, -dx / n, 1 / n, -dz / n);
      }
      wp.needsUpdate = wn.needsUpdate = true;
    }
    /** The white water at a ship's bow, along her sides and astern, thinning as it goes. */
    function foam(L, B) {
      const p = [], c = [], idx = [], n = 22, w = hue(K.foam); for (const s of [-1, 1]) for (let i = 0; i <= n; i++) {
        const a = i / n, z = mix(L * 0.46, -L * 1.1, a), side = B * 0.5 * Math.min(1, Math.sqrt(Math.max(0, L * 0.46 - z) / (L * 0.42))) * (z < -L * 0.35 ? clamp(1 - (-L * 0.35 - z) / (L * 0.9), 0.35, 1) : 1), rag = 1 + 0.35 * Math.sin(i * 2.4 + s);
        const wide = (0.12 + a * 0.75) * rag, thin = (i === 0 ? 0 : Math.pow(1 - a, 1.3)); for (const [x, k] of [[side * 0.86, 0.15], [side + wide * 0.3, 0.9], [side + wide, 0]]) { p.push(s * x, 0, z); c.push(w.r, w.g, w.b, k * thin); }
      }
      for (const k of [0, 1]) for (let i = 0; i < n; i++) for (const j of [0, 1]) { const q = (k * (n + 1) + i) * 3 + j; idx.push(q, q + 1, q + 3, q + 1, q + 4, q + 3); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(c, 4)); g.setIndex(idx); g.computeVertexNormals();
      const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false })); m.name = 'foam'; return m;
    }

    /* ---------------------------------------------------------- a ship */
    function vessel(id) {
      const spec = raw().components.vehicleModel.heroes.models[id] || {}, g = new THREE.Group(), hull = new THREE.Group(); g.add(hull); scene.add(g);
      const v = { id, spec, g, hull, L: spec.lengthM || 18, B: spec.beamM || 4, way: 0, sink: 0, heel: 0, tris: null, seed: id.length }; v.foam = foam(v.L, v.B); v.foam.position.y = 0.16; g.add(v.foam);
      const got = want(), H = raw().components.vehicleModel.heroes;
      global.VehicleForm.load(THREE, { id, spec, base: base + (H.base || 'models/vehicles/') }, (root) => {
        const m = root.clone(true), off = m.getObjectByName(`${id}-far`); if (off) off.removeFromParent();
        for (const n of [...(K.decks[id] || {}).hide || [], ...(spec.sleep || []), spec.lid]) { const x = n && m.getObjectByName(n); if (x) x.removeFromParent(); }
        m.traverse((x) => { if (x.isMesh) x.castShadow = x.receiveShadow = true; });
        hull.add(m); v.model = m; got();
      });
      return v;
    }
    const sails = (v, set) => { const s = v.spec.sails || {}; if (!v.model) return; for (const [n, on] of [[s.set, set], [s.rolled, !set]]) { const x = n && v.model.getObjectByName(n); if (x) x.visible = on; } for (const n of (K.decks[v.id] || {}).lower || []) { const x = v.model.getObjectByName(n); if (x) x.visible = set; } };
    /** Every triangle of a ship's model in the hull's own frame, once: what `deck` asks. `seen`: only what shows with her sails in. */
    function solid(v, seen) {
      if (v.tris && !seen) return v.tris; const out = [], p = V3(0, 0, 0), inv = new THREE.Matrix4(), M = new THREE.Matrix4(); if (!v.model) return new Float32Array(0);
      v.hull.updateMatrixWorld(true); inv.copy(v.hull.matrixWorld).invert();
      v.model.traverse((m) => { if (!m.isMesh) return; if (seen) for (let q = m; q; q = q.parent) if (!q.visible) return; const G = m.geometry, A = G.attributes.position, I = G.index; M.multiplyMatrices(inv, m.matrixWorld); for (let i = 0, n = I ? I.count : A.count; i < n; i++) { p.fromBufferAttribute(A, I ? I.getX(i) : i).applyMatrix4(M); out.push(p.x, p.y, p.z); } });
      const F32 = new Float32Array(out); if (!seen) v.tris = F32; return F32;
    }
    /** How high the deck is at a point of a ship: the lowest boards with a person's room above them. Null where nobody could stand. */
    function deck(v, x, z) {
      const T = solid(v), hit = [];
      for (let i = 0; i < T.length; i += 9) {
        const ax = T[i], az = T[i + 2], bx = T[i + 3], bz = T[i + 5], cx = T[i + 6], cz = T[i + 8];
        if ((ax < x && bx < x && cx < x) || (ax > x && bx > x && cx > x) || (az < z && bz < z && cz < z) || (az > z && bz > z && cz > z)) continue;
        const d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz); if (Math.abs(d) < 1e-9) continue;
        const u = ((bz - cz) * (x - cx) + (cx - bx) * (z - cz)) / d, w = ((cz - az) * (x - cx) + (ax - cx) * (z - cz)) / d; if (u < -1e-6 || w < -1e-6 || u + w > 1 + 1e-6) continue;
        hit.push(u * T[i + 1] + w * T[i + 4] + (1 - u - w) * T[i + 7]);
      }
      hit.sort((a, b) => a - b);
      for (const y of hit) if (y > K.deckY[0] && y < K.deckY[1] && !hit.some((q) => q > y + 0.12 && q < y + K.headroomM)) return y;
      return null;
    }
    const mine = vessel(o.ship), theirs = vessel(o.foe), lane = (K.decks[o.ship] || {}).duel || K.decks.any.duel, apart = mine.B / 2 + theirs.B / 2 + K.gapM;
    const spot = { x: -apart, z: lane[1] - K.gate[1] };   // where she lies when she is alongside: her gate abreast of the fight

    /* ---------------------------------------------------------- the people and their moves */
    let moves = null; { const got = want(); new THREE.GLTFLoader().load(`${base}models/moves/boarding.glb`, (g) => { const m = g.scene.getObjectByName('moves'), by = {}; for (const c of g.animations) by[c.name] = c; moves = { by, hipY: m.userData.hipY, hilts: m.userData.hilts, cutlass: m.getObjectByName('cutlass'), sword: m.getObjectByName('sword'), hook: m.getObjectByName('hook'), coil: m.getObjectByName('coil'), thrown: m.userData.thrown, hewn: m.userData.hewn, shank: m.userData.shank }; got(); }); }

    /** Cloth that would hang through the boards when somebody kneels lies on them instead: what is under the deck is laid just over it. One small push in the vertex shader, on this one person's own copy of the cloth. */
    function drape(mat, U) {
      const m = mat.clone(), dye = mat.onBeforeCompile, key = mat.customProgramCacheKey(); m.onBeforeCompile = (s, r) => {
        if (dye) dye.call(mat, s, r); s.uniforms.uDeck = U; s.vertexShader = 'uniform vec4 uDeck;\n' + s.vertexShader.replace('#include <project_vertex>', `#include <project_vertex>
          { vec4 wDeck = modelMatrix * vec4(transformed, 1.0); float hDeck = dot(uDeck.xyz, wDeck.xyz) - uDeck.w;
            if (hDeck < ${LAY}) { mvPosition.xyz += (viewMatrix * vec4(uDeck.xyz * (${LAY} * exp((hDeck - ${LAY}) / ${LAY}) - hDeck), 0.0)).xyz; gl_Position = projectionMatrix * mvPosition; } }`);
      };
      m.customProgramCacheKey = () => `boarding-drape ${key}`; m.userData.drape = true; return m;
    }
    function actor(model, who, ship) {
      const a = { model, ship, at: V3(0, 0, 0), yaw: 0, up: 0, pivot: new THREE.Group(), acts: {}, cur: null, sword: null, deck: { value: new THREE.Vector4(0, 1, 0, -1e4) }, on: true, armed: true }, got = want();
      a.pivot.visible = false; ship.hull.add(a.pivot);
      global.TownLife.person(THREE, { ...who, base: `${base}models/people/`, onHero: (root) => {
        const g = root.parent; for (const c of [...g.children]) if (c !== root) g.remove(c);
        if (g.parent) g.parent.remove(g); g.position.set(0, 0, 0); a.pivot.add(g); a.body = g; a.root = root; a.hero = g.userData.person.hero; got();
      } });
      return a;
    }
    /** Once everything is in: the moves are laid on each body, a sword goes in the hand, and the hilt at the hip is left off when its sword is drawn. */
    function dress(a) {
      const B = {}; a.root.traverse((x) => { if (x.isBone) B[x.name] = x; }); a.bones = B;
      const set = Math.abs(B.thigh_l.position.z) < 0.02 ? 'given' : 'mixed'; a.set = set;
      a.body.updateMatrixWorld(true); const hip = a.body.worldToLocal(B.pelvis.getWorldPosition(V3(0, 0, 0))).y / a.root.scale.y, k = hip / moves.hipY[set];
      for (const [name, c] of Object.entries(moves.by)) {
        if (!name.startsWith(`${set}|`)) continue; const own = c.clone(); own.tracks = own.tracks.filter((t) => B[t.name.split('.')[0]]);
        for (const t of own.tracks) if (t.name === 'pelvis.position') t.values = t.values.map((v) => v * k);
        const act = a.hero.mixer.clipAction(own), n = name.split('|')[1]; if (!['guard', 'swing', 'haul'].includes(n)) { act.setLoop(THREE.LoopOnce, 1); act.clampWhenFinished = true; } a.acts[n] = act;
      }
      for (const n of ['idle', 'walk', 'run']) if (a.hero.act[n]) a.acts[n] = a.hero.act[n];
      const cuts = moves.hilts[a.model] || [];
      a.root.traverse((m) => {
        if (!m.isMesh) return; m.frustumCulled = false; m.material = Array.isArray(m.material) ? m.material.map((x) => drape(x, a.deck)) : drape(m.material, a.deck);
        const I = m.geometry.index; if (!cuts.length || !I || I.count < Math.max(...cuts.map(([s, n]) => (s + n) * 3))) return;
        const keep = []; for (let i = 0; i < I.count; i++) { const t = Math.floor(i / 3); if (!cuts.some(([s, n]) => t >= s && t < s + n)) keep.push(I.getX(i)); }
        a.whole = m.geometry; a.drawn = m.geometry.clone(); a.drawn.setIndex(keep); a.skin = m;
      });
      const w = (a.isHero ? moves.sword : moves.cutlass).clone(); w.castShadow = true; w.traverse((x) => { x.castShadow = true; }); B.hand_r.add(w); a.sword = w; arm(a, a.armed);
      play(a, a.isHero ? 'idle' : 'guard', { fade: 0 }); a.hero.mixer.update(a.seed || 0);
    }
    function arm(a, yes) { a.armed = yes; if (a.sword) a.sword.visible = yes; if (a.skin) a.skin.geometry = yes ? a.drawn : a.whole; }
    function play(a, name, q = {}) {
      const act = a.acts[name], fade = q.fade === undefined ? F.fadeS : q.fade; if (!act) return 0;
      if (a.cur && a.cur !== act) a.cur.fadeOut(fade); if (a.cur === act && q.keep) return act.getClip().duration;
      act.reset(); act.setEffectiveTimeScale(q.rate || 1); act.setEffectiveWeight(1); if (a.cur && a.cur !== act && fade) act.fadeIn(fade); act.play(); a.cur = act; return act.getClip().duration;
    }
    /** A move played out, and the guard taken again after it. */
    function move(a, name, t, back = 'guard') { at(t, () => { const d = play(a, name); if (back) at(d - F.fadeS, () => { if (a.cur === a.acts[name]) play(a, back, { fade: F.backS }); }); }); }

    const hero = actor(null, { people: 'human', role: 'leader', seed: 0, ...o.hero }, mine); hero.isHero = true;
    const crew = o.crew.map((id, i) => { const a = actor(id, { people: 'human', role: 'worker', seed: i, dress: { model: id } }, theirs); a.seed = 0.3 + i * 0.61; return a; });
    let places = [], fallen = 0, foe = null, count = 0;

    /** Where eight of them can stand along her rail: the nearest place to each of `rail` with boards under it. */
    function line() {
      const side = 1, fit = (z) => { for (let d = 0; d < 1.2; d += 0.2) for (const s of [1, -1]) for (let x = Math.min(K.railM, theirs.B / 2 - 0.5); x > 0; x -= 0.15) { const y = deck(theirs, side * x, z + s * d), y2 = y !== null && deck(theirs, side * (x - 0.15), z + s * d); if (y !== null && y2 !== null && Math.abs(y - y2) < 0.1 && !places.some((p) => p && Math.hypot(p.x - side * x, p.z - z - s * d) < 0.55)) return { x: side * x, z: z + s * d }; } return { x: 0.4 * side, z }; };
      places = []; for (const z of K.rail) places.push(fit(z));
    }
    function stand(a, ship, x, z, yaw) { if (a.ship !== ship) { a.ship = ship; ship.hull.add(a.pivot); } a.at.set(x, 0, z); a.yaw = yaw; a.up = 0; a.air = null; const y = deck(ship, x, z); a.floor = y === null ? (a.floor || 1) : y; }
    function settle() {
      for (const a of [hero, ...crew]) dress(a);
      line(); crew.forEach((a, i) => { const p = places[i % places.length]; stand(a, theirs, p.x, p.z, 90 + (i % 3 - 1) * 14); a.pivot.visible = true; });
      stand(hero, mine, lane[0], lane[1] - F.lungeM / 2, 180); hero.pivot.visible = true; arm(hero, false);
      sails(theirs, true); sails(mine, false); pick(); rig(); chaseFrom(0); step(0);
    }

    /* ---------------------------------------------------------- the grapnels: a hook, its line, and who has hold of it */
    const G = K.hooks, PALM = V3(-0.03, 0.088, 0.006), UP = V3(0, 1, 0), hooks = [], tv = V3(0, 0, 0), tu = V3(0, 0, 0), tw = V3(0, 0, 0);
    /** A laid line drawn through points in the world: `set([[point, sag of the piece after it], ...])`. */
    function cord() {
      const n = 26, m = 6, g = new THREE.BufferGeometry(), P1 = new Float32Array(n * m * 3), N1 = new Float32Array(n * m * 3), C1 = new Float32Array(n * m * 3), idx = [], a1 = hue(G.line), b1 = hue(G.lineDark), pts = Array.from({ length: n }, () => V3(0, 0, 0));
      for (let i = 0; i < n; i++) for (let k = 0; k < m; k++) { const c = (i + k) % 3 ? a1 : b1; C1.set([c.r, c.g, c.b], (i * m + k) * 3); if (i < n - 1) { const l = (k + 1) % m, q = i * m; idx.push(q + k, q + l, q + m + l, q + k, q + m + l, q + m + k); } }
      for (const [k, A] of [['position', P1], ['normal', N1], ['color', C1]]) g.setAttribute(k, new THREE.BufferAttribute(A, 3)); g.setIndex(idx);
      const mesh = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.96, side: THREE.DoubleSide })); mesh.frustumCulled = false; mesh.castShadow = true; mesh.visible = false; mesh.name = 'line'; mesh.userData.own = true; scene.add(mesh);
      return { mesh, set(way) {
        const legs = way.length - 1; for (let i = 0; i < n; i++) { const f = i / (n - 1) * legs, j = Math.min(legs - 1, Math.floor(f)), k = f - j; pts[i].lerpVectors(way[j][0], way[j + 1][0], k).y -= (way[j][1] || 0) * 4 * k * (1 - k); }
        for (let i = 0; i < n; i++) { tv.subVectors(pts[Math.min(n - 1, i + 1)], pts[Math.max(0, i - 1)]); if (tv.lengthSq() < 1e-10) tv.set(0, 1, 0); tv.normalize(); tu.set(0.31, 0.2, 0.93).addScaledVector(tv, -tu.dot(tv)).normalize(); tw.crossVectors(tv, tu);
          for (let k = 0; k < m; k++) { const t = k / m * Math.PI * 2, c = Math.cos(t), s = Math.sin(t), q = (i * m + k) * 3; for (let x = 0; x < 3; x++) { const o1 = c * tu.getComponent(x) + s * tw.getComponent(x); N1[q + x] = o1; P1[q + x] = pts[i].getComponent(x) + o1 * G.lineR; } } }
        g.attributes.position.needsUpdate = g.attributes.normal.needsUpdate = true; mesh.visible = true;
      } };
    }
    /** The top of a ship's rail at `z`, on her `side`: going out from the deck, the first thing that stands up at her edge, as high as it goes, and its inner and outer edges. */
    function railAt(v, side, z) {
      const y0 = deck(v, side * (v.B / 2 - 1), z), T = solid(v), base1 = y0 === null ? 1 : y0, tops = []; let rise = null;
      for (let x = v.B / 2 - 0.95; x < v.B / 2 + 0.25 && (rise === null || x < rise + 0.3); x += 0.03) {
        const px = side * x; let y = -9; for (let i = 0; i < T.length; i += 9) {
          const ax = T[i], az = T[i + 2], bx = T[i + 3], bz = T[i + 5], cx = T[i + 6], cz = T[i + 8]; if ((ax < px && bx < px && cx < px) || (ax > px && bx > px && cx > px) || (az < z && bz < z && cz < z) || (az > z && bz > z && cz > z)) continue;
          const d = (bz - cz) * (ax - cx) + (cx - bx) * (az - cz); if (Math.abs(d) < 1e-9) continue; const u = ((bz - cz) * (px - cx) + (cx - bx) * (z - cz)) / d, w = ((cz - az) * (px - cx) + (ax - cx) * (z - cz)) / d; if (u < 0 || w < 0 || u + w > 1) continue;
          const h = u * T[i + 1] + w * T[i + 4] + (1 - u - w) * T[i + 7]; if (h > y && h < base1 + G.railUpM[1] && h > base1 + G.railUpM[0]) y = h;
        }
        if (y > -9) { if (rise === null) rise = x; tops.push([x, y]); } else if (rise !== null) break;
      }
      if (!tops.length) return null;
      const y = Math.max(...tops.map((q) => q[1])), on = tops.filter((q) => q[1] > y - 0.05).map((q) => q[0]); return { x: side * Math.min(...on), out: side * Math.max(...on), y, z };
    }
    /** The rail about there: of a few looks along it, the one of middling height, so that a post, a cleat or a shroud is not taken for it. */
    function rail1(v, side, z) { const all = [0, 0.14, -0.14, 0.27, -0.27, 0.4, -0.4, 0.6, -0.6].map((s) => railAt(v, side, z + s)).filter(Boolean).sort((p, q) => p.y - q.y); return all[(all.length - 1) >> 1] || null; }
    /** Who throws, and what each hook will bite: the pirate at her rail nearest to each of `hooks.at`, and your rail straight across. */
    function rig() {
      const free = crew.map((a, i) => i); const dye = (c) => new THREE.MeshStandardMaterial({ vertexColors: true, metalness: c ? 0.3 : 0, roughness: c ? 0.78 : 0.96 }), iron = dye(1), hemp = dye(0);
      for (const d of (K.decks[o.ship] || {}).hooks || G.at) {
        const by = free.filter((i) => Math.abs(places[i].z + spot.z - lane[1]) > G.clearM).sort((p, q) => Math.abs(places[p].z + spot.z - lane[1] - d) - Math.abs(places[q].z + spot.z - lane[1] - d))[0]; if (by === undefined) continue; free.splice(free.indexOf(by), 1);
        const z = places[by].z + spot.z; let bite = rail1(mine, -1, z), post = rail1(theirs, 1, places[by].z); if (!bite) continue; if (!post) post = { x: theirs.B / 2 - 0.1, out: theirs.B / 2, y: (deck(theirs, places[by].x, places[by].z) || 1) + 0.9, z: places[by].z };
        const iron1 = moves.hook.clone(), coil1 = moves.coil.clone(); iron1.material = iron; coil1.material = hemp; iron1.castShadow = coil1.castShadow = true; iron1.name = 'hook'; iron1.visible = coil1.visible = false; scene.add(iron1); crew[by].bones.hand_l.add(coil1);
        hooks.push({ by, a: crew[by], bite, post, iron: iron1, coil: coil1, line: cord(), end: cord(), how: 'away', t0: 0, spin: by * 1.3, p: V3(0, 0, 0), from: V3(0, 0, 0) });
      }
      hooks.sort((p, q) => p.bite.z - q.bite.z);
    }
    const inW = (v, p, dx = 0, dy = 0, dz = 0) => v.hull.localToWorld(V3(p.x + dx, p.y + dy, p.z + dz)), palm = (a, s) => a.bones[`hand_${s}`].localToWorld(PALM.clone());
    /** The hook turned so its ring points along `to`, rolled so that one point is under it. */
    function aim(h, to, roll = 0) { tv.copy(to).normalize(); tu.copy(UP).addScaledVector(tv, -tv.y); if (tu.lengthSq() < 1e-6) tu.set(1, 0, 0); tu.normalize(); tw.crossVectors(tu, tv); h.iron.matrixWorld.makeBasis(tw, tu, tv); h.iron.quaternion.setFromRotationMatrix(h.iron.matrixWorld); if (roll) h.iron.rotateZ(roll); }
    const ringOf = (h) => { h.iron.updateMatrixWorld(true); return h.iron.localToWorld(V3(0, 0, moves.shank + 0.14)); }, hang = (h, how) => { h.how = how; h.t0 = now; };
    /** Where every hook and line is this instant, from what is being done with it. */
    function lines() {
      for (const h of hooks) {
        const a = h.a, t = now - h.t0, how = h.how; if (how === 'away') { h.iron.visible = h.coil.visible = h.line.mesh.visible = h.end.mesh.visible = false; continue; }
        a.pivot.updateWorldMatrix(true, true); h.iron.visible = true; h.coil.visible = how === 'whirl' || how === 'fly'; h.end.mesh.visible = false;
        if (how === 'whirl') {
          const r = palm(a, 'r'), k = clamp(t / 0.35, 0, 1), w = h.spin + t * G.whirlRps * 2 * Math.PI, f = a.yaw * D2R, R = G.whirlR * k; h.p.set(r.x + R * Math.cos(w), r.y + 0.05 - (1 - k) * 0.35 + R * 0.34 * Math.sin(w - f), r.z - R * Math.sin(w));
          aim(h, tv.subVectors(r, h.p)); h.iron.position.copy(h.p); h.line.set([[ringOf(h), 0], [r, 0.12], [palm(a, 'l'), 0]]); h.from.copy(h.p);
        } else if (how === 'fly') {
          const k = clamp(t / G.flyS, 0, 1), to = inW(mine, h.bite, G.overM, 0.12); h.p.lerpVectors(h.from, to, k); h.p.y += G.arcM * 4 * k * (1 - k); const l = palm(a, 'l'); aim(h, tv.subVectors(l, h.p), t * 9 * (1 - k)); h.iron.position.copy(h.p); h.line.set([[ringOf(h), 0.35 + 0.5 * k], [l, 0]]);
        } else {
          /* bitten: dragged back to the rail, its points down behind it, and held from their side: by hands, then made fast */
          const k = how === 'drag' ? ease(clamp(t / G.biteS, 0, 1)) : 1, at1 = inW(mine, h.bite, mix(G.overM, G.insideM, k), mix(0.12, G.aboveM, k)); h.iron.position.copy(at1);
          const post = inW(theirs, h.post, 0, 0.03), far1 = how === 'drag' || how === 'haul' ? palm(a, 'r') : post; aim(h, tv.subVectors(far1, at1)); const ring1 = ringOf(h);
          if (how === 'drag') h.line.set([[ring1, mix(0.8, 0.05, k)], [palm(a, 'r'), 0], [palm(a, 'l'), 0]]);
          else if (how === 'haul') { const l = palm(a, 'l'), r = palm(a, 'r'), near1 = tu.copy(l).distanceTo(ring1) < r.distanceTo(ring1), f = near1 ? l : r, b = near1 ? r : l; h.line.set([[ring1, 0.03], [f, 0], [b, 0], [V3(b.x - 0.12, b.y - 0.75, b.z + 0.1), 0]]); }
          else if (how === 'fast') h.line.set([[ring1, 0.05 + 0.03 * Math.sin(now * 1.3 + h.by)], [post, 0]]);
          else {
            /* parted: `cut` on your rail, `cast` off from theirs; each end falls to hang from what still holds it */
            const c = how === 'cut' ? G.stubM : 1, q = clamp(t / 0.55, 0, 1), e = q * q, m1 = h.at1, side = inW(mine, h.bite, h.bite.out - h.bite.x - 0.06, -(how === 'cut' ? 0.28 : 1.35)), lip = inW(mine, h.bite, h.bite.out - h.bite.x - 0.03, 0.04);
            h.line.set([[ring1, 0], [lip, 0], [tw.copy(m1).lerp(side, e).clone(), 0]]); if (c < 1) h.end.set([[post, 0], [inW(theirs, h.post, 0.12, -0.1), 0], [tw.copy(m1).lerp(inW(theirs, h.post, 0.2, -1.5), e).clone(), 0]]);
          }
        }
      }
    }
    /** The line parted, or let go: where it breaks is where its two ends start to fall from. */
    function part(h, how) { if (h.how === 'away' || h.how === 'cut' || h.how === 'cast') return; const r = inW(mine, h.bite, G.insideM, G.aboveM), p = inW(theirs, h.post, 0, 0.03); h.at1 = r.lerp(p, how === 'cut' ? 0.4 : 0.98); hang(h, how); }

    /* ---------------------------------------------------------- the clock */
    let queue = [], order = 0;
    const at = (t, fn) => { queue.push({ t: now + t, fn, k: order++ }); }, over = (t, d, fn) => { queue.push({ t: now + t, d, fn, k: order++ }); };
    const glide = (t, d, obj, to) => { let from = null; over(t, d, (a) => { if (!from) from = Object.fromEntries(Object.keys(to).map((k) => [k, obj[k]])); for (const k of Object.keys(to)) obj[k] = mix(from[k], to[k], ease(a)); }); };
    let shot = null, cut = true, seat = { x: 4.3, z: 0.5, near: 2.2 }; const eye = V3(0, 0, 0), look = V3(0, 0, 0);
    /** Where the camera is and what it looks at, in your ship's frame, or a function of time that says so. `hard` jumps there. */
    const film = (s, hard) => { shot = s; if (hard) cut = true; };
    const D0 = () => deck(mine, lane[0], lane[1]) || 1;
    /** `near`: what stands closer to the camera than this (her own rigging and rail, on the side we look from) is left out of the picture. */
    const SHOT = {
      chase: () => ({ at: [-mine.B * 0.5 - 5.2, 4.6, mine.L * 0.5 + 3], to: [-mine.B * 0.5 - 2.4, 3.4, -mine.L * 0.7] }),
      wide: () => ({ at: [-mine.B * 0.5 - 1.6, 6.6, mine.L * 0.5 + 9], to: [-mine.B * 0.5 - 0.4, 2.7, lane[1] - 2], near: 0.4 }),
      rail: () => { const y = D0(); return { at: [lane[0] + seat.x + 0.2, y + 2.4, lane[1] + seat.z + 1], to: [lane[0] - 2.2, y + 0.85, lane[1] - 0.2], near: seat.near }; },
      duel: () => { const y = D0(); return { at: [lane[0] + seat.x, y + 1.6, lane[1] + seat.z + Math.sin(now * 0.21) * 0.3], to: [lane[0] - 0.4, y + 0.9, lane[1]], near: seat.near }; },
    };

    /** The hooks: `hooks` across your own rail to the pirates who whirl and throw them, `bite` along the rail as they come over it and the lines draw tight. */
    const midZ = (k) => (hooks.length ? hooks.reduce((n, h) => n + h[k].z, 0) / hooks.length + (k === 'post' ? spot.z : 0) : lane[1] + 1);
    SHOT.hooks = () => { const y = D0(), z = midZ('bite'); return { at: [-mine.B / 2 + 1.15, y + 2.1, z + 1.7], to: [-mine.B / 2 - G.offM, y + 1.15, z - 0.1], near: G.pastM }; };
    SHOT.bite = () => { const y = D0(), z = hooks.length ? hooks[hooks.length - 1].bite.z : lane[1] + 3; return { at: [-mine.B / 2 + 1.7, y + 2.0, z + 2.3], to: [-mine.B / 2 - 0.5, y + 0.8, midZ('bite') - 0.4], near: 0.1 }; };

    /** Where to watch the fight from: the first seat on the starboard side that no mast, boom or rope stands in front of, or the one with the least. */
    function pick() {
      const T = solid(mine, true), y = D0(), to = []; for (const z of [-1.25, -1.05, -0.85, -0.6, 0, 0.6, 0.85, 1.05, 1.25]) for (const h of [0.3, 0.7, 1.1, 1.5]) to.push([lane[0], y + h, lane[1] + z]); let best = 1e9;
      for (const x of [4.3, 3.7]) for (const z of [0.5, -0.8, 1.7, -2, 2.8, -3.2, 3.9]) {
        const o3 = [lane[0] + x, y + 1.6, lane[1] + z], near = x - 2.1; let n = Math.abs(z - 0.5) * 0.3 + (x < 4 ? 0.6 : 0);
        for (const p of to) { const d = [p[0] - o3[0], p[1] - o3[1], p[2] - o3[2]], far1 = Math.hypot(...d), t = blocked(T, o3, d, (near + 0.05) / far1, 0.9); if (t) n += 1; } if (n < best) { best = n; seat = { x, z, near, hid: n }; }
      }
    }
    /** Does anything stand on the way from `a`, along `d`, between two parts of it? (Möller and Trumbore's test, triangle by triangle.) */
    function blocked(T, a, d, from, to) {
      for (let i = 0; i < T.length; i += 9) {
        const ex = T[i + 3] - T[i], ey = T[i + 4] - T[i + 1], ez = T[i + 5] - T[i + 2], fx = T[i + 6] - T[i], fy = T[i + 7] - T[i + 1], fz = T[i + 8] - T[i + 2], px = d[1] * fz - d[2] * fy, py = d[2] * fx - d[0] * fz, pz = d[0] * fy - d[1] * fx, det = ex * px + ey * py + ez * pz;
        if (det > -1e-9 && det < 1e-9) continue; const sx = a[0] - T[i], sy = a[1] - T[i + 1], sz = a[2] - T[i + 2], u = (sx * px + sy * py + sz * pz) / det; if (u < 0 || u > 1) continue;
        const qx = sy * ez - sz * ey, qy = sz * ex - sx * ez, qz = sx * ey - sy * ex, v = (d[0] * qx + d[1] * qy + d[2] * qz) / det; if (v < 0 || u + v > 1) continue; const t = (fx * qx + fy * qy + fz * qz) / det; if (t > from && t < to) return true;
      }
      return false;
    }

    function pose(v, dt) {
      const k = K.bob, w = v.way, s = v.seed; v.g.position.y = swell(v.g.position.x, v.g.position.z) * 0.5 - v.sink;
      v.hull.rotation.z = (Math.sin(now * k.rollW + s) * k.rollDeg * (0.4 + 0.6 * w) + v.heel) * D2R; v.hull.rotation.x = Math.sin(now * k.nodW + s * 1.7) * k.nodDeg * (0.35 + 0.65 * w) * D2R;
      v.foam.material.opacity = clamp(w * 0.55, 0, 0.55) * (v.sink ? 0 : 1); v.foam.position.y = 0.17 - v.g.position.y; v.foam.scale.x = 1 + Math.sin(now * 5 + s) * 0.03;
    }
    const nv = V3(0, 0, 0), pv = V3(0, 0, 0), qv = new THREE.Quaternion();
    function people(dt) {
      for (const a of [hero, ...crew]) {
        if (!a.hero || !a.pivot.visible) continue; if (a.hero.mixer && dt) a.hero.mixer.update(dt);
        if (!a.air) { const y = deck(a.ship, a.at.x, a.at.z); if (y !== null && Math.abs(y - a.floor) < 0.7) a.floor = mix(a.floor, y, dt ? clamp(dt * 14, 0, 1) : 1); }
        a.pivot.position.set(a.at.x, a.floor + a.up, a.at.z); a.pivot.rotation.y = a.yaw * D2R;
        a.ship.hull.updateWorldMatrix(true, false); nv.set(0, 1, 0).applyQuaternion(a.ship.hull.getWorldQuaternion(qv)); pv.set(a.at.x, a.floor, a.at.z).applyMatrix4(a.ship.hull.matrixWorld);
        if (a.air) a.deck.value.set(0, 1, 0, -1e4); else a.deck.value.set(nv.x, nv.y, nv.z, nv.dot(pv));
      }
    }
    function step(dt) {
      if (left) return; now += dt; sea += speed * dt;
      for (let guard = 0; guard < 400; guard++) {
        const due = queue.filter((q) => q.t <= now + 1e-9 && !q.live); if (!due.length) break;
        due.sort((a, b) => a.t - b.t || a.k - b.k); const q = due[0];
        if (q.d === undefined) { queue.splice(queue.indexOf(q), 1); const real = now; now = q.t; q.fn(); now = real; } else q.live = true;
      }
      for (const q of queue.slice()) if (q.live) { const a = clamp((now - q.t) / q.d, 0, 1); q.fn(a); if (a >= 1) queue.splice(queue.indexOf(q), 1); }
      wet(); pose(mine, dt); pose(theirs, dt); people(dt); if (hooks.length) { scene.updateMatrixWorld(true); lines(); }
      sun.position.set(...K.sunAt).add(pv.set(lane[0], 0, lane[1])); sun.target.position.set(lane[0], 1, lane[1]);
      if (shot) { const s = shot(); const k = cut ? 1 : 1 - Math.exp(-dt * K.cameraRate); eye.lerp(pv.set(...s.at), k); look.lerp(nv.set(...s.to), k); cut = false; camera.position.copy(eye); camera.position.y += Math.sin(now * 0.9) * 0.03; camera.lookAt(look); const n = s.near || 0.1; if (camera.near !== n) { camera.near = n; camera.updateProjectionMatrix(); } }
      scene.updateMatrixWorld(true);
    }

    /* ---------------------------------------------------------- the plays */
    const end = (t, cb) => at(t, () => { if (cb) cb(); });
    function chaseFrom(k) { theirs.g.position.set(K.chase.x, 0, mix(-K.chase.fromM, -K.chase.holdM, k)); speed = K.chase.speed; mine.way = theirs.way = 1; sails(mine, true); film(SHOT.chase, true); }
    /** She comes up astern, and holds there for an answer. */
    function chase(cb) { queue = []; chaseFrom(0); glide(0, K.chase.s, theirs.g.position, { z: -K.chase.holdM }); at(K.chase.s * 0.3, () => { hero.yaw = 180; }); end(K.chase.s * 0.55, cb); }
    /** Everybody where the fight has them, nothing moving: a fight come back to. */
    function lie(gone) {
      queue = []; fallen = gone; foe = null; Object.assign(theirs.g.position, { x: spot.x, z: spot.z }); speed = 0.6; mine.way = theirs.way = 0; sails(mine, false); arm(hero, true); stand(hero, mine, lane[0], lane[1] - F.lungeM / 2, 0); play(hero, 'guard', { fade: 0 });
      crew.forEach((a, i) => { const p = places[i % places.length]; stand(a, theirs, p.x, p.z, 90 + (i % 3 - 1) * 14); a.pivot.visible = i >= gone; arm(a, true); play(a, 'guard', { fade: 0 }); a.hero.mixer.update(a.seed); }); for (const h of hooks) hang(h, 'fast'); film(SHOT.rail, true);
    }
    /** She draws level a little way off, the hooks come over and bite, and she is hauled in till the hulls touch. Returns when. */
    function closeIn(t) {
      glide(t, G.nearS, theirs.g.position, { z: spot.z, x: spot.x - G.offM }); over(t, G.nearS, (a) => { mine.way = theirs.way = 1 - a; speed = mix(K.chase.speed, 0.6, a); }); at(t + G.nearS * 0.6, () => sails(mine, false));
      const go = t + G.nearS - 0.7, loose = go + G.whirlS; at(go, () => { film(SHOT.hooks, true); hero.yaw = -90; for (const h of hooks) { arm(h.a, false); h.a.yaw = 90; } });
      hooks.forEach((h, n) => {
        const t1 = loose + ((n * 2) % 3) * G.gapS; at(go, () => { play(h.a, 'swing', { fade: 0, rate: 0.94 + n * 0.05 }); hang(h, 'whirl'); }); at(t1, () => play(h.a, 'throw', { fade: 0.08 })); at(t1 + moves.thrown, () => hang(h, 'fly'));
        at(t1 + moves.thrown + G.flyS, () => hang(h, 'drag')); at(t1 + moves.thrown + G.flyS + G.biteS, () => { hang(h, 'haul'); play(h.a, 'haul', { fade: 0.2, rate: 1 + n * 0.04 }); });
      });
      at(loose + moves.thrown + G.gapS + G.flyS * 0.45, () => film(SHOT.bite, true));
      const pull = loose + 2 * G.gapS + moves.thrown + G.flyS + G.biteS + 0.15, x0 = spot.x - G.offM, down = pull + G.haulS;
      over(pull, G.haulS, (a) => { const q = a * G.heaves, n = Math.min(G.heaves - 1, Math.floor(q)); theirs.g.position.x = mix(x0, spot.x, (n + ease(clamp((q - n) / 0.7, 0, 1))) / G.heaves); mine.heel = G.heelDeg * Math.sin(clamp(q - n, 0, 1) * Math.PI); });
      at(down, () => { mine.heel = -K.bumpDeg; glide(0, 0.9, mine, { heel: 0 }); for (const h of hooks) { hang(h, 'fast'); arm(h.a, true); play(h.a, 'guard', { fade: 0.3 }); } }); return down;
    }
    /** She lays herself along your side, and you draw. */
    function alongside(cb) { queue = []; const t = closeIn(0); at(t - G.haulS, () => { arm(hero, true); play(hero, 'guard', { fade: 0.3 }); }); at(t - 0.2, () => film(SHOT.rail)); end(t + 0.6, cb); }

    /** One of them walks to the gate in her rail, jumps to your deck, and turns to you. Returns when their guard is up. `busy`: you have your back to them, and nobody looks round. */
    function over1(a, t, waits = false, busy = false) {
      const g = { x: Math.min(K.gate[0], theirs.B / 2 - 0.45), z: K.gate[1] }, far = Math.hypot(a.at.x - g.x, a.at.z - g.z), walk = far / K.walkMps, land = { x: lane[0], z: lane[1] + F.lungeM / 2 }; let t1 = t;
      if (waits) t -= walk;   /* come to the gate while the one before was still fighting */
      if (far > 0.15) { const in1 = { x: g.x - 0.62, z: a.at.z }; at(t, () => { a.yaw = Math.atan2(g.x - in1.x, g.z - a.at.z) * 180 / Math.PI; play(a, a.acts.walk ? 'walk' : 'guard'); }); glide(t, walk, a.at, { x: g.x, z: g.z }); if (!waits) t1 += walk; }
      at(t1, () => { a.yaw = 90; play(a, 'board'); }); at(t1 + 0.4, () => leap(a, mine, land, 0)); const down = t1 + 0.96;
      at(down + 0.12, () => { const d = hero.at.z < a.at.z ? 180 : 0; glide(0, 0.42, a, { yaw: d }); if (!busy) glide(0, 0.42, hero, { yaw: 0 }); }); at(t1 + 1.3, () => play(a, 'guard', { fade: F.backS })); if (!busy) at(t1 + 0.2, () => film(SHOT.duel)); return t1 + 1.6;
    }
    /** From one deck to another through the air, rising over both rails. */
    function leap(a, ship, to, t) {
      let from = null, y0 = 0, y1 = 0; over(t, 0.56, (k) => {
        if (!from) { const w = a.ship.hull.localToWorld(V3(a.at.x, a.floor, a.at.z)); if (a.ship !== ship) { a.ship = ship; ship.hull.add(a.pivot); } ship.hull.worldToLocal(w); from = { x: w.x, z: w.z }; y0 = w.y; y1 = deck(ship, to.x, to.z); if (y1 === null) y1 = y0; a.air = true; }
        a.at.x = mix(from.x, to.x, k); a.at.z = mix(from.z, to.z, k); a.floor = mix(y0, y1, k); a.up = 4 * k * (1 - k) * K.leapM; if (k >= 1) { a.air = null; a.up = 0; a.floor = y1; }
      });
    }
    const near = (a, dir, t) => { move(a, dir > 0 ? 'advance' : 'retreat', t); at(t, () => { const s = Math.cos(a.yaw * D2R) * F.stepM * dir; glide(0, F.stepS, a.at, { z: a.at.z + s }); }); return F.stepS; };
    /** Beaten: they give up the sword, and go back over the rail the way they came. */
    function home(a, t) {
      at(t, () => { arm(a, false); play(a, 'idle', { fade: 0.35 }); glide(0.1, 0.4, a, { yaw: -90 }); }); at(t + 0.6, () => play(a, 'board')); const i = crew.indexOf(a);
      at(t + 1.0, () => leap(a, theirs, { x: Math.min(K.gate[0], theirs.B / 2 - 0.45) - 0.35, z: K.gate[1] - 0.9 }, 0)); at(t + 1.9, () => { play(a, a.acts.walk ? 'walk' : 'idle'); a.yaw = places[i % places.length].z > a.at.z ? 0 : 180; glide(0, 1.5, a.at, { z: a.at.z + (places[i % places.length].z > a.at.z ? 2.2 : -2.2), x: -0.6 }); }); at(t + 3.4, () => { play(a, 'idle', { fade: 0.3 }); a.yaw = 80; });
      return t + 1.5;
    }
    /** One of them beaten, blow by blow; `k` picks which of three ways, so no two in a row are the same. */
    function beat(a, k, t) {
      if (k % 3 !== 1) { near(a, 1, t); t += F.stepS; move(a, 'cut', t); move(hero, 'parry', t + F.parryS); t += 1.15; near(a, -1, t); t += F.stepS * 0.7; }
      if (k % 3 !== 2) { move(hero, 'lunge', t); move(a, 'hit', t + F.hitS); t += 1.12; }
      near(hero, 1, t); t += F.stepS; move(hero, 'cut', t); at(t + F.beatenS, () => play(a, 'beaten', { fade: 0.06 })); t += F.beatenS + 1.5 + F.kneelS;
      near(hero, -1, t - 0.7); return t;
    }
    /**
     * The dice acted out. `lost` pirates are beaten one after another, `left` are still standing after it. A blow of theirs is
     * met and then one gets through; with nobody hurt, both blows are turned.
     */
    function exchange(roll, leftNow, cb) {
      const lost = roll.wounded === 'them' ? clamp(roll.damage, 0, crew.length - fallen) : 0; let t = 0;
      const next = () => { if (!foe) { foe = crew[Math.min(fallen, crew.length - 1)]; t = over1(foe, t, t > 0); } };
      const on = foe ? SHOT.duel : SHOT.rail; at(0, () => film(on)); next();
      if (lost) {
        for (let i = 0; i < lost; i++) { next(); const a = foe; t = beat(a, lost > 2 && i ? 1 : count++, t); fallen += 1; const f = fallen; at(t - F.kneelS, () => { api.fallen = f; if (api.onFall) api.onFall(f); }); home(a, t); foe = null; if (i < lost - 1) t += 0.7; }
        t += 1.3;
      } else if (roll.wounded === 'you') {
        near(foe, 1, t); t += F.stepS; move(foe, 'cut', t); move(hero, 'parry', t + F.parryS); t += 1.15; near(foe, -1, t); t += F.stepS; move(foe, 'lunge', t); move(hero, 'hit', t + F.hitS); at(t + F.hitS, () => { mine.heel = K.bumpDeg * 1.4; glide(0, 0.9, mine, { heel: 0 }); }); t += 1.5;
      } else {
        near(foe, 1, t); t += F.stepS; move(foe, 'cut', t); move(hero, 'parry', t + F.parryS); t += 1.25; move(hero, 'cut', t); move(foe, 'parry', t + F.parryS); t += 1.25; near(foe, -1, t); t += F.stepS + 0.2;
      }
      end(t, cb);
    }
    /**
     * You turn from them to their ropes, and hew them through one after another. `roll` is the swing they get at you while your back
     * is turned (null when your ship is the faster, and there is none); `free` whether you were always going to outrun them; `short` when that swing is the end of you or your ship, and only one rope is cut.
     */
    function sever(roll, free, short, cb) {
      const mates = hooks.filter((h) => h.how === 'fast'), z0 = hero.at.z; let t = 0.35; at(0, () => { film(SHOT.bite, true); arm(hero, true); });
      /* with nobody on your deck, the next of them jumps the rail for that swing while you are at the first rope */
      let landed = 0; if (roll && !foe) { foe = crew[Math.min(fallen, crew.length - 1)]; landed = over1(foe, 0.1, true, true); } const by = foe;
      /* the rope nearest first, so that he starts beside it, then along the rail */
      const order1 = mates.slice().sort((p, q) => Math.abs(p.bite.z - z0) - Math.abs(q.bite.z - z0)); let here = { x: hero.at.x, z: hero.at.z };
      const hewn = (h) => {
        let x = h.bite.x + G.reachM; for (let k = 0; k < 6 && deck(mine, x, h.bite.z) === null; k++) x += 0.12; const to = { x, z: h.bite.z + G.besideM }, d = Math.hypot(to.x - here.x, to.z - here.z), go = Math.max(0.18, d / G.runMps);
        if (d > 0.12) { const y = Math.atan2(to.x - here.x, to.z - here.z) / D2R; at(t, () => { hero.yaw = y; play(hero, d > 0.9 && hero.acts.run ? 'run' : 'advance', { fade: 0.1 }); }); glide(t, go, hero.at, to); t += go; }
        at(t, () => { play(hero, 'hew', { fade: 0.1 }); glide(0, 0.16, hero, { yaw: -90 }); }); at(t + moves.hewn, () => part(h, 'cut')); t += moves.hewn + 0.34; here = to;
      };
      order1.forEach((h, n) => {
        if (n && short) return; hewn(h); if (n) return; t = Math.max(t, landed);
        if (by && roll) {   /* their one free swing */
          at(t, () => { glide(0, 0.2, hero, { yaw: Math.atan2(by.at.x - hero.at.x, by.at.z - hero.at.z) / D2R }); by.yaw = Math.atan2(hero.at.x - by.at.x, hero.at.z - by.at.z) / D2R; play(by, 'cut'); }); const hurt = roll.wounded === 'you'; at(t + (hurt ? F.hitS : F.parryS), () => { play(hero, hurt ? 'hit' : 'parry'); if (hurt) { mine.heel = K.bumpDeg * 1.4; glide(0, 0.9, mine, { heel: 0 }); } });
          t += 1.3; }
        if (by && !short) { at(t, () => { glide(0, 0.3, by, { yaw: -90 }); play(by, 'board'); }); at(t + 0.4, () => leap(by, theirs, { x: Math.min(K.gate[0], theirs.B / 2 - 0.45) - 0.35, z: K.gate[1] - 0.2 }, 0)); at(t + 1.4, () => play(by, 'guard', { fade: 0.25 })); foe = null; t += 0.75; }
      });
      if (short) return end(t, cb); if (free) glide(t - 0.2, 3.2, theirs.g.position, { x: spot.x - 3.4 }); at(t, () => { play(hero, 'guard', { fade: 0.25 }); hero.yaw = -90; }); end(t + 0.5, cb);
    }
    /** What they take, carried over the rail: a box or a sack for each `n`, up to five. */
    function pay(n, cb) {
      queue = []; let t = closeIn(0) + 0.3; at(t - 0.2, () => film(SHOT.rail)); const k = clamp(n, 1, 5);
      for (let i = 0; i < k; i++) {
        const w = 0.34 + (i % 2) * 0.08, b = new THREE.Mesh(i % 2 ? new THREE.BoxGeometry(w, w * 0.8, w) : new THREE.CylinderGeometry(w * 0.42, w * 0.46, w * 1.2, 12), new THREE.MeshStandardMaterial({ color: hue(K.goods[i % K.goods.length]), roughness: 0.9 })); b.castShadow = b.receiveShadow = true; b.name = 'goods'; b.userData.own = true;
        const z = lane[1] + 0.35 + i * 0.42, y = (deck(mine, lane[0] - 0.2, z) || 1) + 0.24, to = { x: spot.x + 0.7, z: spot.z + K.gate[1] + 0.2 + i * 0.42 }, y2 = (deck(theirs, 0.7, K.gate[1] + 0.2 + i * 0.42) || 1) + 0.24; b.position.set(lane[0] - 0.2, y, z); mine.hull.add(b);
        over(t + i * 0.55, 1.0, (a) => { const e = ease(a); b.position.set(mix(lane[0] - 0.2, to.x, e), mix(y, y2, e) + Math.sin(e * Math.PI) * 1.15, mix(z, to.z, e)); b.rotation.y = e * 1.2; if (a >= 1) { theirs.hull.attach(b); b.position.y = y2; } });
      }
      t += k * 0.55 + 0.9; at(t, () => sheer(0)); end(t + 2.6, cb);
    }
    /** She sheers off and drops astern. */
    function sheer(t) { at(t, () => { for (const h of hooks) part(h, 'cast'); }); over(t, 4, (a) => { theirs.way = mine.way = Math.max(mine.way, a); speed = mix(0.6, K.chase.speed, a); }); glide(t, 7, theirs.g.position, { x: spot.x - 24, z: spot.z - 34 }); at(t + 0.9, () => { film(SHOT.chase, true); sails(mine, true); for (const h of hooks) hang(h, 'away'); }); }
    function run(cb) { queue = []; sails(mine, true); film(SHOT.chase); glide(0, 7, theirs.g.position, { z: -K.fog[1] - 20, x: K.chase.x - 14 }); over(0, 2.5, (a) => { speed = mix(K.chase.speed, K.chase.speed * 1.7, a); mine.heel = -4 * a; }); end(4.2, cb); }
    /** How it ends: `slain` she sheers off, `fled` you do, `wrecked` your ship goes under, `down` you kneel and they go. */
    function leave(how, cb) {
      if (how === 'wrecked') { at(0, () => { film(SHOT.wide); hero.pivot.visible = false; if (foe) foe.pivot.visible = false; }); over(0.4, 6, (a) => { mine.sink = ease(a) * 5.2; mine.heel = ease(a) * 24; }); glide(1.5, 6, theirs.g.position, { x: spot.x - 16, z: spot.z + 6 }); return end(4.6, cb); }
      if (how === 'down') at(0, () => play(hero, 'beaten')); else at(0.2, () => play(hero, how === 'cut' ? 'guard' : 'idle', { fade: 0.4 }));
      if (foe) home(foe, 0.3), foe = null; if (how === 'slain') at(0.4, () => arm(hero, false));
      const t = how === 'cut' ? 0 : 1.6; sheer(t); return end(t + 3.4, cb);
    }
    /** To the end of whatever is playing, and of what that sets off, at once. */
    let skipping = false;
    function skip() { if (skipping) return; skipping = true; for (let i = 0; i < 3000 && queue.length; i++) step(1 / 20); skipping = false; cut = true; step(0); }
    /** The window's size; `foot` is how much of its height the words cover, so the scene is centred in what is left. */
    function size(w, h, foot = 0) {
      const wide = w / (h * (1 - foot)), v = wide >= K.wideAt ? K.fov : 2 * Math.atan(Math.tan(K.fov * D2R / 2) * K.wideAt / wide) / D2R; camera.aspect = w / h;
      camera.fov = clamp(2 * Math.atan(Math.tan(Math.min(v, 72) * D2R / 2) / (1 - foot)) / D2R, 10, 100); camera.setViewOffset(w, h, 0, foot * h / 2, w, h); camera.updateProjectionMatrix();
    }
    function dispose() {
      dead = true; queue = []; waiting = []; const mine1 = new Set([water, far.geometry, mine.foam.geometry, theirs.foam.geometry]); for (const a of [hero, ...crew]) if (a.drawn) mine1.add(a.drawn);
      scene.traverse((m) => { if (!m.isMesh) return; if (m.userData.own) mine1.add(m.geometry); for (const x of [].concat(m.material)) if (x && x.userData.drape) x.dispose(); }); for (const g of mine1) g.dispose(); sun.shadow.dispose && sun.shadow.dispose();
    }
    const api = { scene, camera, step, size, skip, dispose, chase, alongside, lie, exchange, sever, pay, run, leave, hooks, deck, mine, theirs, hero, crew, seat: () => seat, onFall: null, fallen: 0, busy: () => queue.length > 0, ready: (cb) => { if (left) waiting.push(cb); else cb(); }, isReady: () => !left, now: () => now };
    return api;
  }
  const LAY = '0.03';   // metres off the boards, for cloth laid on them

  /* ============================================================ the screen */

  const STYLE = `
  #boarding { position: fixed; inset: 0; z-index: 31; display: none; overflow: hidden; }
  #boarding canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
  #boarding .bd-foot.panel { position: absolute; left: 50%; right: auto; top: auto; bottom: max(12px, env(safe-area-inset-bottom)); transform: translateX(-50%); width: min(780px, calc(100vw - 24px)); height: auto; max-height: calc(70vh - 24px); overflow: auto; box-sizing: border-box; display: block; }
  #boarding .bd-foot.quiet { display: none; }
  #boarding h2 { margin: 0 0 4px; }
  #boarding p { margin: 4px 0 8px; }
  #boarding .bd-moves { display: grid; grid-template-columns: repeat(auto-fit, minmax(0, 1fr)); grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); gap: 8px; }
  #boarding .bd-moves button { width: 100%; }
  #boarding .bd-cost { font-size: 12px; line-height: 1.3; margin-top: 3px; }
  #boarding .bd-top { position: absolute; left: max(12px, env(safe-area-inset-left)); top: max(12px, env(safe-area-inset-top)); display: flex; flex-wrap: wrap; gap: 6px 16px; max-width: calc(100% - 130px); padding: 8px 12px; border-radius: 8px; background: rgba(30, 26, 22, .74); color: #F3EAD6; font: 600 13px/1.2 'Oswald', sans-serif; }
  #boarding .bd-top i { display: inline-block; width: 9px; height: 14px; margin-right: 2px; border-radius: 2px; border: 1px solid currentColor; vertical-align: -2px; }
  #boarding .bd-top i.on { background: currentColor; }
  #boarding .bd-side { position: absolute; right: max(12px, env(safe-area-inset-right)); top: max(12px, env(safe-area-inset-top)); }
  #boarding .bd-roll { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 6px 0 10px; font-size: 13px; }
  #boarding .bd-roll b { font-size: 22px; }
  #boarding .bd-die { display: inline-grid; place-items: center; width: 26px; height: 26px; margin-right: 4px; border-radius: 5px; color: #F3EAD6; background: var(--bd-ink); font: 700 14px/1 'Oswald', sans-serif; }
  #boarding .bd-die.dropped { opacity: .3; }
  @media (max-width: 620px) { #boarding .bd-moves.three { grid-auto-flow: row; grid-template-columns: 1fr; } #boarding .bd-moves.three > div { display: grid; grid-template-columns: 84px 1fr; gap: 8px; align-items: center; } #boarding .bd-cost { margin: 0; } }`;
  const FEW = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }, esc = (s) => String(s === undefined || s === null ? '' : s).replace(/[&<>"']/g, (c) => FEW[c]);

  /** ctx: { table, me, act, onOpen, onClose, base }. render() after anything that may have moved the table. */
  function mount(D, ctx) {
    const doc = global.document, Pi = global.Pirates, word = Pi.word, paint = (path) => { let o = D.raw.palette; for (const k of String(path).split('.')) o = o && o[k]; return (o && o.hex) || 'currentColor'; }, dc = (D.raw.components.townLife.dice || {}).colours || {}, ink = { blue: paint(dc.blue), red: paint(dc.red) };
    const css = doc.createElement('style'); css.textContent = STYLE; doc.head.appendChild(css);
    const box = doc.createElement('div'); box.id = 'boarding'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', word('head')); box.style.background = S().sky;
    box.innerHTML = '<div class="bd-view"></div><div class="bd-top" aria-live="polite"></div><div class="bd-side"></div><div class="bd-foot panel"></div>'; doc.body.appendChild(box);
    const part = (n) => box.querySelector(`.bd-${n}`);

    let isOpen = false, primed = false, seen = null, show = null, busy = false, at = 'none', shown = { began: null, n: 0 }, standing = null, seat = -1;
    const table = () => ctx.table(), hero = () => { const t = table(); return t && t.heroes && t.seats[ctx.me()] ? t.seats[ctx.me()].hero : null; };
    /** The meeting as it stands on the table: a hail, a fight on the deck, or how the last one ended. */
    function now(h) {
      if (!h) return null; const b = h.battle && h.battle.crew ? h.battle : null, f = !h.battle && h.fought && h.fought.crew ? h.fought : null, p = !h.hail && !h.battle && h.hailed ? h.hailed : null;
      if (h.hail) return { kind: 'hail', key: `h:${h.hail.round}`, vessel: h.hail.vessel }; if (b) return { kind: 'fight', key: `b:${b.began}:${b.exchanges}`, vessel: b.vessel, b, began: b.began };
      if (f && !(p && p.round > f.round)) return { kind: 'fought', key: `f:${f.round}:${f.exchanges}`, vessel: f.vessel, b: f, began: f.began }; return p ? { kind: 'hailed', key: `p:${p.round}:${p.how}`, vessel: p.vessel, how: p.how, toll: p.toll } : null;
    }
    const handles = () => !!now(hero());

    /* ------------------------------------------------ the picture */
    function picture(m, h) {
      const THREE = global.THREE; if (show || show === false) return; if (!THREE || !THREE.GLTFLoader || !global.TownLife || !global.VehicleForm) { show = false; return; }
      let gl; const canvas = doc.createElement('canvas'); try { gl = new THREE.WebGLRenderer({ canvas, antialias: true }); } catch (e) { show = false; return; }
      gl.outputEncoding = THREE.sRGBEncoding; gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFSoftShadowMap; part('view').appendChild(canvas);
      const own = m.b ? m.b.boat : h.ship && h.ship.id, decks = S().decks, ch = (D.raw.characters.characters || []).find((c) => c.cardCode === h.cardCode || c.id === h.id), FC = global.FormChange;
      const s = stage(THREE, { ship: own && decks[own] ? own : S().merchant, foe: Pi.vesselOf(m.vessel).hero, crew: P().crew.map((c) => `extra-pirate-${c}`), base: ctx.stageBase || '',
        hero: { people: h.people || table().seats[ctx.me()].peopleId, seed: ctx.me(), dress: ch ? (FC ? FC.dress(D, ch.figure, h) : ch.figure) || null : null } });
      const me1 = show = { s, gl, canvas, on: true, size: '' }; let last = 0;
      s.onFall = (n) => { standing = P().crew.length - n; top(); };
      const loop = (ms) => { if (!me1.on) return; global.requestAnimationFrame(loop); const dt = last ? Math.min(0.05, (ms - last) / 1000) : 0; last = ms; if (!s.isReady()) return; s.step(dt); fit(); gl.render(s.scene, s.camera); };
      s.ready(() => { if (me1.on) { sync(); global.requestAnimationFrame(loop); } });
    }
    function fit() {
      if (!show) return; const w = box.clientWidth, h = box.clientHeight, f = part('foot'), foot = f.classList.contains('quiet') ? 0 : Math.min(0.62, (f.offsetHeight + 18) / Math.max(1, h)), k = `${w}x${h}:${foot.toFixed(3)}`; if (!w || !h || k === show.size) return;
      if (!show.size.startsWith(`${w}x${h}:`)) { show.gl.setPixelRatio(Math.min(global.devicePixelRatio || 1, S().sharp)); show.gl.setSize(w, h, false); } show.size = k; show.s.size(w, h, foot);
    }
    function clear() { if (!show) { show = null; return; } show.on = false; show.s.dispose(); show.gl.dispose(); if (show.gl.forceContextLoss) show.gl.forceContextLoss(); show.canvas.remove(); show = null; }

    /* ------------------------------------------------ what plays next: always the table's own last word */
    const before = (b) => clamp((b.healthBox || P().crew.length) - Math.max(0, b.health) - (b.roll && b.roll.wounded === 'them' ? b.roll.damage : 0), 0, P().crew.length), after = (b) => clamp((b.healthBox || P().crew.length) - Math.max(0, b.health), 0, P().crew.length);
    function plays(go) { busy = true; draw(); let once = false; go(() => { if (once) return; once = true; busy = false; sync(); }); if (show && global.TownLife.lessMotion()) show.s.skip(); }
    function sync() {
      const h = hero(), m = now(h); if (!isOpen || busy) return; if (!m) return close();
      if (at === 'over' && show && m.kind !== 'hailed' && m.kind !== 'fought') { clear(); at = 'none'; picture(m, h); }
      const s = show && show.s.isReady() ? show.s : null, C = P().crew.length;
      if (m.b && shown.began !== m.began) { shown = { began: m.began, n: m.b.exchanges > 1 ? m.b.exchanges - 1 : 0 }; }
      if (!s) { standing = m.b ? C - after(m.b) : C; if (show === false && m.b) { shown.n = m.b.exchanges; at = 'over'; } return draw(); }
      if (m.kind === 'hail') { standing = C; if (at !== 'hail') { at = 'hail'; s.chase(); if (global.TownLife.lessMotion()) s.skip(); } return draw(); }
      if (m.kind === 'hailed') { if (at === 'over') return draw(); if (at === 'none') { s.chase(); s.skip(); } const n = m.toll ? m.toll.goods.reduce((k, g) => k + g.qty, m.toll.coin ? 1 : 0) : 0; at = 'over'; return plays((done) => (m.how === 'paid' ? s.pay(n || 1, done) : s.run(done))); }
      const fresh = m.b.exchanges > shown.n, gone = fresh ? before(m.b) : after(m.b);
      if (at === 'hail') { at = 'fight'; standing = C; return plays((done) => s.alongside(done)); }
      if (at === 'none' || (at === 'fight' && s.fallen !== gone)) { at = 'fight'; standing = C - gone; s.lie(gone); }
      /* the ropes: their free swing, if they get one, and the cutting are one scene; the ending that follows only has to part the ships */
      const cutting = m.kind === 'fought' && at === 'fight' && (m.b.how === 'cut' || (fresh && m.b.roll && m.b.roll.cut));
      if (cutting) { const r = fresh && m.b.roll && m.b.roll.cut ? m.b.roll : null, how = m.b.how; at = 'over'; return plays((done) => s.sever(r, how === 'cut' && !r, how !== 'cut', () => { shown.n = m.b.exchanges; s.leave(how, done); })); }
      if (fresh && m.b.roll) return plays((done) => s.exchange(m.b.roll, C - after(m.b), () => { shown.n = m.b.exchanges; standing = C - after(m.b); done(); }));
      if (m.kind === 'fought' && at !== 'over') { at = 'over'; return plays((done) => s.leave(m.b.how, done)); }
      draw();
    }

    /* ------------------------------------------------ the words */
    const pips = (n, of) => Array.from({ length: of }, (_, k) => `<i class="${k < n ? 'on' : ''}"></i>`).join('');
    function top() {
      const h = hero(), m = now(h); if (!m) return; const mine = h.ship && h.ship.hullBox ? [word('hull'), Math.max(0, h.ship.hull), h.ship.hullBox] : [word('health'), Math.max(0, h.health), h.box.health];
      const n = standing === null ? P().crew.length : standing; part('top').innerHTML = `<span title="${n} of ${P().crew.length}">${esc(word('crew'))} ${pips(n, P().crew.length)}</span>${busy ? '' : `<span title="${mine[1]} of ${mine[2]}">${esc(mine[0])} ${mine[2] <= 14 ? pips(mine[1], mine[2]) : `${mine[1]}/${mine[2]}`}</span>`}`;
    }
    function dice(r) {
      const side = (who, x, total, colour) => `<div style="--bd-ink:${colour}">${esc(who)} <b>${total}</b><div style="margin:3px 0">${x.dice.map((d, k) => `<span class="bd-die${k >= x.kept ? ' dropped' : ''}">${d}</span>`).join('')}</div>${esc(word('sum', { strength: x.strength, gear: x.gear, dice: x.dice.slice(0, x.kept).reduce((a, d) => a + d, 0) }))}</div>`;
      return `<div class="bd-roll">${side(word('yours'), r.blue, r.yours, ink.blue)}${side(word('theirs'), r.red, r.theirs, ink.red)}</div>`;
    }
    const verdict = (r) => (r.cut ? (r.wounded === 'you' ? word(r.atSea && !r.passenger ? 'cutHurtHull' : 'cutHurtYou', { n: r.damage }) : word(r.turned ? 'turned' : 'cutUnhurt')) : r.wounded === 'them' ? word(r.damage === 1 ? 'oneBeaten' : 'manyBeaten', { n: Math.min(r.damage, P().crew.length) }) : r.wounded === 'you' ? word(r.atSea && !r.passenger ? 'hurtHull' : 'hurtYou', { n: r.damage }) : word(r.turned ? 'turned' : 'even'));
    const button = (id, label, cost, o = {}) => `<div><button class="${o.go ? 'go' : ''}" data-bd="${id}"${o.no ? ' disabled' : ''}>${esc(label)}</button>${cost ? `<div class="bd-cost">${esc(cost)}</div>` : ''}</div>`;
    function ending(m, h) {
      const o = { vessel: Pi.vesselOf(m.vessel).name, ship: (h.ship && h.ship.name) || 'your ship', hero: h.name };
      if (m.kind === 'hailed') return m.how === 'paid' ? [word('paidHead'), m.toll.goods.length || m.toll.coin ? word('paid', { ...o, toll: Pi.tollText(m.toll) }) : word('paidNothing', o)] : [word('gotAway'), word('ran', o)];
      const how = m.b.how; return how === 'slain' ? [word('won'), `${word('beaten', o)} ${word('wonBounty', { n: m.b.bounty })}`] : how === 'cut' ? [word('gotAway'), m.b.roll && m.b.roll.cut ? `${verdict(m.b.roll)} ${word('loosed', o)}` : word('loosedFree', o)] : how === 'wrecked' ? [word('lost'), word('sunk', o)] : how === 'down' ? [word('downHead', o), word('down', o)] : [word('leftHead'), word('left', o)];
    }
    function draw() {
      const h = hero(), m = now(h); if (!isOpen || !m) return; const foot = part('foot'), v = Pi.vesselOf(m.vessel); let html = '';
      top(); part('side').innerHTML = busy ? `<button data-bd="skip">${esc(word('skip'))}</button>` : `<button data-bd="close" title="Esc">${esc(word('close'))}</button>`;
      if (m.kind === 'hail') {
        const q = Pi.view(table(), ctx.me()); if (!q) return; html = `<h2>${esc(word('head'))}</h2><p>${esc(q.ask)} ${esc(word('chase'))}</p><div class="bd-moves three">${button('fight', word('fight'), q.costs.fight, { go: true })}${button('pay', word('pay'), q.costs.pay)}${button('run', word('run'), q.costs.run)}</div><p class="key" style="margin:8px 0 0">${esc(q.unanswered)}</p>`;
      } else if (m.kind === 'fight') {
        const x = global.Battles.view(table(), ctx.me()); if (!x) return; html = `${m.b.roll ? `<h2>${esc(verdict(m.b.roll))}</h2>${dice(m.b.roll)}` : `<h2>${esc(v.name)}</h2>`}<div class="bd-moves">${button('fight', word('fightOn'), x.can.fight ? '' : x.why.fight, { go: true, no: !x.can.fight })}${button('cut', word('cut'), word(x.ropes.free ? 'cutFree' : 'cutCost', { ship: (h.ship && h.ship.name) || 'your ship' }))}</div><p class="key" style="margin:8px 0 0">${esc(word('nightly'))}</p>`;
      } else { const [head, body] = ending(m, h); html = `<h2>${esc(head)}</h2><p>${esc(body)}</p>${m.b && m.b.roll && (m.b.how !== 'cut' || m.b.roll.cut) ? dice(m.b.roll) : ''}<button class="go" data-bd="close">${esc(word('close'))}</button>`; }
      foot.classList.toggle('quiet', busy); if (foot.innerHTML !== html) foot.innerHTML = html;
    }
    box.addEventListener('click', (e) => {
      const b = e.target.closest && e.target.closest('[data-bd]'); if (!b || b.disabled) return; const id = b.dataset.bd;
      if (id === 'close') return close(); if (id === 'skip') { if (show) show.s.skip(); return; } if (busy) return;
      ctx.act({ kind: 'hero', do: id }); render();
    });

    function render() {
      const h = hero(), m = now(h), k = m && m.key; if (seat !== ctx.me()) { if (seat >= 0 && isOpen) close(); seat = ctx.me(); primed = false; }
      /* the first look at the table: a meeting that stands opens the screen, an old ending does not */
      if (!primed) { if (!h) return; primed = true; if (m && (m.kind === 'fought' || m.kind === 'hailed')) seen = k; }
      if (!m) { if (isOpen) close(); return; } if (k !== seen && !isOpen) return open(); seen = k; if (isOpen) sync();
    }
    function open() { const h = hero(), m = now(h); if (!m) return; seen = m.key; if (!isOpen) { if (ctx.onOpen) ctx.onOpen(); isOpen = true; box.style.display = 'block'; at = 'none'; busy = false; standing = null; if (m.b && shown.began !== m.began) shown = { began: m.began, n: Math.max(0, m.b.exchanges - 1) }; picture(m, h); } sync(); }
    function close() { if (!isOpen) return; isOpen = false; busy = false; at = 'none'; box.style.display = 'none'; const m = now(hero()); if (m) seen = m.key; if (show === false) show = null; clear(); if (ctx.onClose) ctx.onClose(); }
    return { render, open, close, handles, isOpen: () => isOpen, el: box, stage: () => (show ? show.s : null) };
  }

  global.Boarding = { mount, stage };
})(typeof window !== 'undefined' ? window : globalThis);
