/* A raid on your town, seen and fought (P-130, PROPOSED).
 *
 * docs/js/raids.js plays it by data/raids.json; this file only shows it, and asks for moves through the page.
 *
 *   RaidScene.stage(THREE, o)   the scene with no page round it: one street with a gate at one end and the hall at the other,
 *                               the town's people, the raiders, and one short scene for each thing raiders try, won and lost.
 *   RaidScene.mount(D, ctx)     the sheet on the day of the warning, and the full page on the day they come: the picture, what
 *                               you can see them starting, three answers, the two dice, and how it ended.
 *
 * Children play. Nobody is cut and nobody falls down and stays down: raiders are pushed, soaked, dazzled and bounced, sit down
 * hard, and run. They carry clubs; the town has brooms and pot lids. Only a hero carries a sword, and holds it.
 *
 * The moves are the ones boarding.js uses (models/moves/boarding.glb). The houses are the town's own models, in their aged paint
 * (data/components.json buildingModel.heroes). Everything else here is a few shapes: a gate, a heap of barrels, ladders, a tree trunk.
 * Its figures are data/components.json world.raids.scene. With no three.js on the page the words and the dice still play.
 */
(function (global) {
  'use strict';

  const raw = () => global.GameData.raw, W = () => raw().components.world.raids, K0 = () => W().scene;
  const D2R = Math.PI / 180, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), mix = (a, b, k) => a + (b - a) * k, ease = (a) => a * a * (3 - 2 * a);

  /* ============================================================ the scene */

  /**
   * o: { crew: [people model ids], friends: [people model ids], hero: { people, seed, dress } | null, has: { gate, watch }, base }
   * -> { scene, camera, ready(cb), step(dt), size(w, h, foot), skip(), busy(), dispose(), place(n, trying), act(wave, cb), finish(won, cb) }
   */
  function stage(THREE, o) {
    const K = K0(), base = o.base || '', scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(K.fov, 1.6, 0.1, 300), has = o.has || {};
    const V3 = (x, y, z) => new THREE.Vector3(x, y, z), hue = (c) => new THREE.Color(c).convertSRGBToLinear();
    const sky = hue(K.sky), night = hue(K.night); scene.background = sky.clone(); scene.fog = new THREE.Fog(sky.clone(), K.fog[0], K.fog[1]);
    const hemi = new THREE.HemisphereLight(hue(K.over), hue(K.under), K.hemi); scene.add(hemi);
    const sun = new THREE.DirectionalLight(hue(K.sunTint), K.sun); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.03;
    Object.assign(sun.shadow.camera, { left: -13, right: 13, top: 13, bottom: -13, near: 1, far: 70 }); scene.add(sun, sun.target);

    let left = 0, waiting = [], dead = false, now = 0, dark = 0;
    const want = () => { left += 1; let once = false; return () => { if (once) return; once = true; left -= 1; if (!left && !dead) setTimeout(() => { if (!left && !dead) { settle(); for (const f of waiting.splice(0)) f(); } }, 0); }; };
    const own = [], geo = (g) => { own.push(g); return g; }, mats = new Map();
    const mat = (c, q = {}) => { const k = c + JSON.stringify(q); if (!mats.has(k)) mats.set(k, new THREE.MeshStandardMaterial({ color: hue(c), roughness: 0.95, metalness: 0, ...q })); return mats.get(k); };
    const mesh = (g, c, at, q) => { const m = new THREE.Mesh(geo(g), typeof c === 'string' ? mat(c, q) : c); if (at) m.position.set(...at); m.castShadow = m.receiveShadow = true; return m; };
    let seed = 7; const rnd = () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };   // the set is the same every time

    /* ---------------------------------------------------------- the street */
    const C = K.colours, L = K.lines, set = new THREE.Group(); scene.add(set);
    const grass = new THREE.PlaneGeometry(160, 160, 40, 40).rotateX(-Math.PI / 2); { const p = grass.attributes.position, c = []; const a = hue(C.grass), b = hue(C.grassDry), q = new THREE.Color(); for (let i = 0; i < p.count; i++) { q.copy(a).lerp(b, rnd() * 0.8); c.push(q.r, q.g, q.b); const x = Math.abs(p.getX(i)), z = p.getZ(i); if (x > 14 || z > 30) p.setY(i, (rnd() - 0.3) * Math.min(3, (Math.max(x - 14, z - 30)) * 0.09)); } grass.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); grass.computeVertexNormals(); }
    const g0 = mesh(grass, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1 })); g0.castShadow = false; set.add(g0);
    { const pts = []; const s = new THREE.Shape(); for (let z = -37; z <= 60; z += 3) pts.push([2.5 + rnd() * 0.5, z]); s.moveTo(pts[0][0], -pts[0][1]); pts.forEach(([x, z]) => s.lineTo(x + (z > 20 ? (z - 20) * 0.12 : 0), -z)); pts.slice().reverse().forEach(([x, z]) => s.lineTo(-x + rnd() * 0.4 + (z > 20 ? (z - 20) * 0.12 : 0), -z));
      const r = mesh(new THREE.ShapeGeometry(s).rotateX(-Math.PI / 2), C.road, [0, 0.015, 0]); r.castShadow = false; set.add(r);
      for (const x of [-0.75, 0.75]) { const rut = mesh(new THREE.PlaneGeometry(0.28, 88).rotateX(-Math.PI / 2), C.rut, [x, 0.022, 14]); rut.castShadow = false; set.add(rut); } }
    /* stones along the road, and tufts */
    for (let i = 0; i < 46; i++) { const s = mesh(new THREE.DodecahedronGeometry(0.08 + rnd() * 0.16), i % 3 ? C.stone : C.stoneDark, [(rnd() < 0.5 ? -1 : 1) * (2.9 + rnd() * 1.5), 0.03, -28 + rnd() * 60]); s.scale.y = 0.6; s.rotation.y = rnd() * 6; set.add(s); }

    const timber = (i) => [C.timber, C.timberGrey, C.timberDark][i % 3];
    /* the stake fence and the gate: old stakes, no two the same height, green at the foot */
    const leaves = [new THREE.Group(), new THREE.Group()], bars = new THREE.Group();
    { const gapM = K.gateM / 2; let i = 0;
      for (const s of [-1, 1]) for (let x = gapM + 0.35; x < 15; x += 0.34 + rnd() * 0.04) { const h = 1.02 + rnd() * 0.24, m = mesh(new THREE.CylinderGeometry(0.13, 0.16, h, 7), timber(i++), [s * x, h / 2, L[0] + (rnd() - 0.5) * 0.08]); m.rotation.set((rnd() - 0.5) * 0.07, rnd() * 6, (rnd() - 0.5) * 0.06); const top = mesh(new THREE.ConeGeometry(0.135, 0.28, 7), C.timberCut, [0, h / 2 + 0.14, 0]), moss = mesh(new THREE.CylinderGeometry(0.168, 0.172, 0.3, 7), C.moss, [0, -h / 2 + 0.15, 0]); m.add(top, moss); set.add(m); }
      for (const s of [-1, 1]) { const p = mesh(new THREE.CylinderGeometry(0.19, 0.23, 1.9, 9), C.timberDark, [s * (gapM + 0.1), 0.95, L[0]]); set.add(p); for (const y of [0.4, 0.92]) { const r = mesh(new THREE.BoxGeometry(15 - gapM, 0.14, 0.08), C.timberGrey, [s * (gapM + (15 - gapM) / 2), y, L[0] - 0.2]); set.add(r); } }
      leaves.forEach((g, k) => { const s = k ? 1 : -1; g.position.set(s * gapM, 0, L[0]); for (let n = 0; n < 5; n++) g.add(mesh(new THREE.BoxGeometry(gapM / 5 - 0.03, 1.16 + rnd() * 0.1, 0.09), timber(n + k), [-s * (n + 0.5) * gapM / 5, 0.66, 0])); for (const y of [0.34, 1.02]) g.add(mesh(new THREE.BoxGeometry(gapM - 0.06, 0.16, 0.06), C.timberDark, [-s * gapM / 2, y, -0.08])); const br = mesh(new THREE.BoxGeometry(gapM * 1.1, 0.13, 0.05), C.timberDark, [-s * gapM / 2, 0.68, -0.09]); br.rotation.z = s * 0.4; g.add(br); set.add(g); });
      bars.add(mesh(new THREE.CylinderGeometry(0.17, 0.2, K.gateM + 1.1, 9).rotateZ(Math.PI / 2), C.log, [0, 0.86, L[0] - 0.34]));
      for (const x of [-0.9, 0.9]) { const b = mesh(new THREE.CylinderGeometry(0.08, 0.09, 1.3, 7), C.logLight, [x, 0.42, L[0] - 0.85]); b.rotation.x = 0.86; bars.add(b); } bars.visible = !!has.gate; set.add(bars); }
    /* the heap across the street */
    const heap = []; const barrel = (x, z, lie) => { const g = new THREE.Group(), a = mesh(new THREE.CylinderGeometry(0.3, 0.27, 0.45, 12), C.barrel, [0, 0.225, 0]), b = mesh(new THREE.CylinderGeometry(0.27, 0.3, 0.45, 12), C.barrel, [0, 0.67, 0]); g.add(a, b); for (const y of [0.1, 0.45, 0.8]) g.add(mesh(new THREE.CylinderGeometry(y === 0.45 ? 0.315 : 0.29, y === 0.45 ? 0.315 : 0.29, 0.05, 12), C.iron, [0, y, 0])); g.position.set(x, lie ? 0.3 : 0, z); if (lie) { g.rotation.z = Math.PI / 2; } return g; };
    const crate = (x, y, z, s) => { const g = new THREE.Group(); g.add(mesh(new THREE.BoxGeometry(s, s, s), C.timberGrey)); for (const q of [-1, 1]) for (const e of [-1, 1]) { g.add(mesh(new THREE.BoxGeometry(s + 0.05, 0.08, s + 0.05), C.timberDark, [0, q * (s / 2 - 0.03), 0])); g.add(mesh(new THREE.BoxGeometry(0.08, s, 0.08), C.timberDark, [q * s / 2, 0, e * s / 2])); } g.position.set(x, y + s / 2, z); g.rotation.y = (rnd() - 0.5) * 0.5; return g; };
    for (const [k, x, z, y, s] of [['b', -3.5, 0, 0, 0], ['b', -2.85, 0.15, 0, 0], ['c', -2, 0, 0, 0.8], ['b', -1.2, 0.1, 0, 0], ['c', -0.4, 0, 0, 0.72], ['b', 0.4, 0.05, 0, 0], ['b', 1.05, -0.1, 0, 0], ['c', 1.9, 0, 0, 0.85], ['b', 2.75, 0.1, 0, 0], ['b', 3.4, 0, 0, 0]]) { const g = k === 'b' ? barrel(x, L[1] + z) : crate(x, y, L[1] + z, s); heap.push(g); set.add(g); }
    for (const [x, y, r, w] of [[-1.9, 0.99, 0.05, 3.4], [1.5, 1, -0.06, 3.9]]) { const p = mesh(new THREE.BoxGeometry(w, 0.07, 0.3), C.timber, [x, y, L[1] + 0.05]); p.rotation.set(0, r, r); heap.push(p); set.add(p); }
    for (const g of heap) g.userData.home = [g.position.clone(), g.rotation.clone()];
    /* lamps on posts, unlit by day */
    const lamps = []; for (const [x, z] of [[-4.3, L[0] - 4], [4.3, L[0] - 4], [-4.3, L[1] - 3.5], [4.3, L[1] - 3.5], [-3.6, L[2] - 2], [3.6, L[2] - 2]]) { const g = new THREE.Group(); g.add(mesh(new THREE.CylinderGeometry(0.06, 0.09, 2.5, 7), C.timberDark, [0, 1.25, 0]), mesh(new THREE.BoxGeometry(0.34, 0.07, 0.34), C.iron, [0, 2.86, 0])); const glass = mesh(new THREE.BoxGeometry(0.24, 0.3, 0.24), new THREE.MeshStandardMaterial({ color: hue(C.lampOff), emissive: hue(C.lampOn), emissiveIntensity: 0, roughness: 0.5 }), [0, 2.66, 0]); g.add(glass); g.position.set(x, 0, z); set.add(g); lamps.push(glass); }
    const glow = new THREE.PointLight(hue(C.lampOn), 0, 26, 1.4); scene.add(glow);

    const loader = new THREE.GLTFLoader(), file = (path, cb) => { const got = want(); loader.load(base + path, (g) => { if (!dead) cb(g); got(); }, undefined, () => got()); };
    const H = raw().components.buildingModel ? raw().components.buildingModel.heroes : null;
    for (const [id, x, z, turn, scale] of K.houses) { const aged = H && H.aged && H.aged.live && !H.aged.not.includes(id); file(`${(aged ? H.aged.base : H && H.base) || 'models/buildings/'}${id}.glb`, (g) => { const r = g.scene; r.traverse((m) => { if (m.isMesh) { m.castShadow = m.receiveShadow = true; for (const q of [].concat(m.material)) if (q.alphaTest > 0) { q.transparent = false; q.depthWrite = true; q.side = THREE.DoubleSide; } } }); r.position.set(x, 0, z); r.rotation.y = turn * D2R; r.scale.setScalar(scale || 1); set.add(r); }); }
/* trees beyond the fence: a trunk and a few heads of leaves, each its own green */
    for (const [x, z, h] of K.trees) { const t = new THREE.Group(); t.add(mesh(new THREE.CylinderGeometry(h * 0.028, h * 0.05, h * 0.5, 8), C.bark, [0, h * 0.25, 0])); for (let i = 0; i < 9; i++) { const a = i * 2.4, q = i < 8 ? h * (0.13 + 0.1 * rnd()) : 0, b = mesh(new THREE.IcosahedronGeometry(h * (0.15 + 0.06 * rnd()), 2), [C.leaf, C.leafDark, C.leafDry][i % 3], [Math.cos(a) * q, h * (0.52 + 0.33 * (i / 8)), Math.sin(a) * q]), p = b.geometry.attributes.position; for (let k = 0; k < p.count; k++) { const n = 1 + 0.1 * Math.sin(p.getX(k) * 9 / h * 3 + i) * Math.cos(p.getZ(k) * 8 / h * 3) ; p.setXYZ(k, p.getX(k) * n, p.getY(k) * n * 0.86, p.getZ(k) * n); } b.geometry.computeVertexNormals(); b.rotation.y = a; t.add(b); } t.position.set(x, 0, z); set.add(t); }

    /* ---------------------------------------------------------- the people and their moves (the same fitting as boarding.js) */
    let moves = null; { const got = want(); loader.load(`${base}models/moves/boarding.glb`, (g) => { const m = g.scene.getObjectByName('moves'), by = {}; for (const c of g.animations) by[c.name] = c; moves = { by, hipY: m.userData.hipY, hilts: m.userData.hilts, sword: m.getObjectByName('sword') || g.scene.getObjectByName('sword') }; got(); }, undefined, () => got()); }
    const folk = [];
    function actor(model, who, part, tool) {
      const a = { model, part, tool, at: V3(0, 0, 0), yaw: 0, up: 0, lean: 0, pivot: new THREE.Group(), acts: {}, cur: null, home: V3(0, 0, 0) }, got = want(); a.pivot.visible = false; scene.add(a.pivot); folk.push(a);
      global.TownLife.person(THREE, { ...who, base: `${base}models/people/`, onHero: (root) => { const g = root.parent; for (const c of [...g.children]) if (c !== root) g.remove(c); if (g.parent) g.parent.remove(g); g.position.set(0, 0, 0); a.pivot.add(g); a.body = g; a.root = root; a.hero = g.userData.person.hero; got(); } });
      return a;
    }
    const TOOLS = {
      club: () => { const m = mesh(new THREE.CylinderGeometry(0.05, 0.022, 0.62, 8), C.club, [0, 0.22, 0]); return m; },
      broom: () => { const g = new THREE.Group(); g.add(mesh(new THREE.CylinderGeometry(0.016, 0.016, 1.25, 7), C.timberGrey, [0, 0.25, 0]), mesh(new THREE.ConeGeometry(0.13, 0.36, 9, 1, false).rotateX(Math.PI), C.straw, [0, 1.02, 0]), mesh(new THREE.CylinderGeometry(0.05, 0.05, 0.06, 9), C.barrel, [0, 0.84, 0])); return g; },
      lid: () => { const g = new THREE.Group(); g.add(mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.025, 18), C.lid, [0, 0, 0]), mesh(new THREE.TorusGeometry(0.235, 0.016, 6, 20).rotateX(Math.PI / 2), C.iron, [0, 0, 0]), mesh(new THREE.CylinderGeometry(0.035, 0.045, 0.05, 8), C.iron, [0, 0.035, 0])); return g; },
    };
    function dress(a) {
      const B = {}; if (!a.root) return; a.root.traverse((x) => { if (x.isBone) B[x.name] = x; if (x.isMesh) { x.frustumCulled = false; x.castShadow = true; } }); a.bones = B; if (!B.pelvis || !moves || !a.hero.mixer) return;
      const kind = Math.abs(B.thigh_l.position.z) < 0.02 ? 'given' : 'mixed'; a.body.updateMatrixWorld(true); const hip = a.body.worldToLocal(B.pelvis.getWorldPosition(V3(0, 0, 0))).y / a.root.scale.y, k = hip / moves.hipY[kind];
      for (const [name, c] of Object.entries(moves.by)) { if (!name.startsWith(`${kind}|`)) continue; const mine = c.clone(); mine.tracks = mine.tracks.filter((t) => B[t.name.split('.')[0]]); for (const t of mine.tracks) if (t.name === 'pelvis.position') t.values = t.values.map((v) => v * k); const act = a.hero.mixer.clipAction(mine), n = name.split('|')[1]; if (!['guard', 'swing', 'haul'].includes(n)) { act.setLoop(THREE.LoopOnce, 1); act.clampWhenFinished = true; } a.acts[n] = act; }
      for (const n of ['idle', 'walk', 'run']) if (a.hero.act[n]) a.acts[n] = a.hero.act[n];
      if (a.part === 'hero') { if (moves.sword) { a.held = moves.sword.clone(); B.hand_r.add(a.held); } }
      else if (a.tool) { a.held = TOOLS[a.tool](); B.hand_r.add(a.held); if (a.tool === 'broom' && B.hand_l) { const s = TOOLS.lid(); s.position.set(0, 0.06, 0.05); s.rotation.x = Math.PI / 2; B.hand_l.add(s); a.lid = s; } }
      play(a, 'idle', { fade: 0 }); a.hero.mixer.update(rnd() * 2);
    }
    function play(a, name, q = {}) { const act = a.acts[name], fade = q.fade === undefined ? 0.12 : q.fade; if (!act) return 0; if (a.cur === act && q.keep) return act.getClip().duration; if (a.cur && a.cur !== act) a.cur.fadeOut(fade); act.reset(); act.setEffectiveTimeScale(q.rate || 1); act.setEffectiveWeight(1); if (a.cur && a.cur !== act && fade) act.fadeIn(fade); act.play(); a.cur = act; return act.getClip().duration; }
    const hero = o.hero ? actor(null, { people: 'human', role: 'leader', seed: 0, ...o.hero }, 'hero') : null;
    const town = [...(o.friends || []).slice(0, 2).map((id) => ({ id, friend: true })), ...K.watch.map((id) => ({ id }))].slice(0, 4).map(({ id }, i) => actor(id, { people: 'human', role: 'worker', seed: i, dress: { model: id } }, K.young.includes(id) ? 'young' : 'town', K.young.includes(id) ? null : 'broom'));
    const crew = o.crew.map((id, i) => actor(id, { people: 'human', role: 'worker', seed: 9 + i, dress: { model: id } }, 'raider', 'club'));

    /* ---------------------------------------------------------- what they bring, and what the town throws back */
    const trunk = new THREE.Group(); { const m = mesh(new THREE.CylinderGeometry(0.2, 0.24, 4.2, 10).rotateX(Math.PI / 2), C.log); trunk.add(m, mesh(new THREE.CylinderGeometry(0.2, 0.2, 0.02, 10).rotateX(Math.PI / 2), C.timberCut, [0, 0, -2.11]), mesh(new THREE.CylinderGeometry(0.06, 0.07, 0.4, 6), C.log, [0.12, 0.3, 0.7])); }
    const ladders = [-3.3, -2.0].map((x) => { const g = new THREE.Group(); for (const s of [-0.24, 0.24]) g.add(mesh(new THREE.CylinderGeometry(0.035, 0.04, 3.2, 6), C.timberGrey, [s, 1.6, 0])); for (let y = 0.3; y < 3.1; y += 0.36) g.add(mesh(new THREE.CylinderGeometry(0.025, 0.025, 0.5, 6).rotateZ(Math.PI / 2), C.timber, [0, y, 0])); g.userData.x = x; return g; });
    const pond = new THREE.Group(); { const w = mesh(new THREE.CircleGeometry(1, 30).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: hue(C.pond), roughness: 0.25 }), [0, 0.035, 0]), e = mesh(new THREE.RingGeometry(0.96, 1.12, 30).rotateX(-Math.PI / 2), C.mud, [0, 0.03, 0]); w.castShadow = e.castShadow = false; pond.add(w, e); pond.scale.set(2.3, 1, 1.5);
      for (const [x, z] of [[0.5, 0.35], [0.72, 0.1]]) { const d = new THREE.Group(); const b = mesh(new THREE.SphereGeometry(0.15, 10, 8), '#F4EFE2', [0, 0.09, 0]); b.scale.set(0.8, 0.7, 1.3); d.add(b, mesh(new THREE.SphereGeometry(0.075, 8, 8), '#F4EFE2', [0, 0.27, 0.15]), mesh(new THREE.ConeGeometry(0.03, 0.09, 6).rotateX(Math.PI / 2), '#D98A2B', [0, 0.26, 0.25])); d.scale.set(1 / 2.3, 1, 1 / 1.5); d.position.set(x, 0.04, z); d.rotation.y = x * 5; pond.add(d); } }
    const flame = () => { const g = new THREE.Group(), q = { emissive: hue(C.fire), emissiveIntensity: 0.9 }; const a = mesh(new THREE.ConeGeometry(0.13, 0.42, 8), C.fire, [0, 0.2, 0], null), m = new THREE.MeshStandardMaterial({ color: hue(C.fire), ...q }), n = new THREE.MeshStandardMaterial({ color: hue(C.fireIn), emissive: hue(C.fireIn), emissiveIntensity: 1 }); a.material = m; const b = mesh(new THREE.ConeGeometry(0.07, 0.26, 7), n, [0, 0.14, 0.03]); a.castShadow = b.castShadow = false; a.receiveShadow = b.receiveShadow = false; g.add(a, b); return g; };
    const torches = crew.map(() => { const g = new THREE.Group(); g.add(mesh(new THREE.CylinderGeometry(0.03, 0.025, 0.6, 7), C.timberDark, [0, 0.2, 0])); const f = flame(); f.position.y = 0.48; g.add(f); return g; });
    const fires = [-3.2, -0.6, 2.3].map((x) => { const g = new THREE.Group(); g.add(mesh(new THREE.DodecahedronGeometry(0.42), C.straw, [0, 0.2, 0])); for (const [fx, fz, s] of [[0, 0, 2.1], [0.28, 0.1, 1.5], [-0.26, -0.05, 1.7]]) { const f = flame(); f.position.set(fx, 0.25, fz); f.scale.setScalar(s); g.add(f); } g.userData.x = x; return g; });
    const drops = Array.from({ length: 70 }, () => { const m = mesh(new THREE.SphereGeometry(0.08, 6, 5), new THREE.MeshStandardMaterial({ color: hue(C.water), roughness: 0.2, transparent: true, opacity: 0.85 })); m.castShadow = false; m.visible = false; scene.add(m); return m; });
const soft = (() => { const c = global.document.createElement('canvas'); c.width = c.height = 64; const q = c.getContext && c.getContext('2d'); if (!q) return null; const g = q.createRadialGradient(32, 32, 3, 32, 32, 31); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.5, 'rgba(255,255,255,.55)'); g.addColorStop(1, 'rgba(255,255,255,0)'); q.fillStyle = g; q.fillRect(0, 0, 64, 64); const t = new THREE.CanvasTexture(c); own.push(t); return t; })();
    const puffs = Array.from({ length: 16 }, () => { const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: soft, color: hue(C.smoke), transparent: true, opacity: 0, depthWrite: false })); m.visible = false; scene.add(m); return m; });
    const buckets = town.map(() => { const g = new THREE.Group(); g.add(mesh(new THREE.CylinderGeometry(0.16, 0.12, 0.26, 12, 1, true), new THREE.MeshStandardMaterial({ color: hue(C.barrel), side: THREE.DoubleSide, roughness: 1 }))); return g; });
    const sacks = crew.map(() => { const m = mesh(new THREE.SphereGeometry(0.26, 10, 8), C.sack, [0, 0, 0]); m.scale.set(1, 1.2, 0.9); return m; });
    const poles = town.slice(0, 2).map((_, i) => { const m = mesh(new THREE.CylinderGeometry(0.028, 0.03, 3.4, 7).rotateX(Math.PI / 2), C.timberGrey); m.userData.i = i; return m; });
    for (const g of [trunk, pond, ...ladders, ...fires, ...poles]) { g.visible = false; scene.add(g); }

    /* ---------------------------------------------------------- what happens when */
    let queue = [], serial = 0, eye = V3(0, 0, 0), look = V3(0, 0, 0), shot = null, cut = true, shake = 0, line = 0, trying = null;
    const at = (t, fn) => queue.push({ t: now + t, k: serial++, fn }), over = (t, d, fn) => queue.push({ t: now + t, d, k: serial++, fn });
    const glide = (t, d, obj, to) => { let from = null; over(t, d, (a) => { if (!from) { from = {}; for (const k in to) from[k] = obj[k]; } for (const k in to) obj[k] = mix(from[k], to[k], d > 0.5 ? a : ease(a)); }); };
    const end = (t, cb) => at(t, () => { if (cb) cb(); });
    const SHOT = { front: () => ({ at: [2.5, 3.7, line - 6.3], to: [-0.2, 0.55, line + 2.6] }), low: () => ({ at: [-3, 3.1, line - 5.2], to: [0.3, 0.6, line + 2] }), pond: () => ({ at: [2.2, 3.9, line - 5.2], to: [-2, 0.6, line + 2.9] }), back: () => ({ at: [-2.6, 3.7, line + 5], to: [0.5, 0.5, line - 4] }), wide: () => ({ at: [1.7, 4.1, line - 6.6], to: [0, 0.5, line + 7] }) };
    const film = (s, jump) => { shot = s; if (jump) cut = true; };
    const face = (a, z) => { a.yaw = z > 0 ? 0 : 180; };
    /** To a spot, running or walking, facing the way they go. */
    function go(a, t, x, z, how = 'run', then = 'guard', yaw) { const mps = how === 'run' ? K.runMps : K.walkMps; let d = 0; at(t, () => { const w = Math.hypot(x - a.at.x, z - a.at.z); if (w < 0.05) return; a.yaw = Math.atan2(x - a.at.x, z - a.at.z) / D2R; play(a, a.acts[how] ? how : 'walk', { keep: true }); glide(0, w / mps, a.at, { x, z }); at(w / mps, () => { play(a, then, { fade: 0.2 }); if (yaw !== undefined) a.yaw = yaw; }); }); d = Math.hypot(x - a.at.x, z - a.at.z) / mps; return t + d; }
    const splash = (from, to, t, n, high = 1.5) => at(t, () => { let k = 0; for (const m of drops) { if (m.visible || k >= n) continue; k++; const a = V3(...from()), b = V3(...to()); a.x += (rnd() - 0.5) * 0.3; b.x += (rnd() - 0.5) * 1.3; b.z += (rnd() - 0.5) * 1.1; const d = 0.5 + rnd() * 0.35; m.visible = true; over(rnd() * 0.25, d, (q) => { m.position.lerpVectors(a, b, q); m.position.y = mix(a.y, b.y, q) + 4 * q * (1 - q) * high * (0.6 + 0.4 * d); if (q >= 1) m.visible = false; }); } });
    const puff = (x, y, z, t, c, big = 1) => at(t, () => { const m = puffs.find((p) => !p.visible); if (!m) return; m.visible = true; m.material.color.copy(hue(c || C.smoke)); over(0, 2.2, (q) => { m.position.set(x + q * 0.5, y + q * 1.6, z); m.scale.setScalar(big * (0.7 + q * 2)); m.material.opacity = 0.8 * Math.sin(Math.PI * Math.min(1, q * 1.02)); if (q >= 1) { m.visible = false; } }); });
    const bump = (t, n) => at(t, () => { shake = n; over(0, 0.5, (q) => { shake = n * (1 - q); }); });
    const dim = (t, d, to) => { let from = null; over(t, d, (q) => { if (from === null) from = dark; dark = mix(from, to, q); }); };

    /** Everybody in their places for wave n, and the raiders up to whatever they are up to. */
    function place(n, what) {
      queue = []; line = L[n]; trying = what || null; dark = 0; shake = 0;
      for (const m of [...drops, ...puffs]) m.visible = false;
      for (const g of [trunk, pond, ...ladders, ...fires, ...poles]) g.visible = false;
      for (const l of leaves) l.rotation.y = 0; bars.visible = !!has.gate; for (const g of heap) { g.position.copy(g.userData.home[0]); g.rotation.copy(g.userData.home[1]); }
      if (n > 0) leaves.forEach((l, k) => { l.rotation.y = (k ? 1 : -1) * 1.9; }), bars.visible = false;
      crew.forEach((a, i) => { for (const x of [torches[i], sacks[i]]) if (x.parent) x.parent.remove(x); if (a.held) a.held.visible = true; a.up = 0; a.lean = 0; a.at.set([-1.5, 1.4, -0.4, 0.5][i % 4], 0, line + K.farM + [0, 0.5, 1.8, 3][i % 4]); a.yaw = 180; a.pivot.visible = true; play(a, 'idle', { fade: 0 }); });
      buckets.forEach((b) => { if (b.parent) b.parent.remove(b); });
      const row = hero ? [-1.5, 1.5, -2.7, 2.7] : [-0.7, 0.7, -2.1, 2.1]; let k = 0;
      if (hero) { hero.at.set(0, 0, line - 1.5); hero.yaw = 0; hero.pivot.visible = true; play(hero, 'guard', { fade: 0 }); }
      for (const a of town) { a.pivot.visible = true; a.up = 0; if (a.held) a.held.visible = true; if (a.lid) a.lid.visible = true; if (a.part === 'young') { a.at.set(3.4, 0, line - 4.4); a.yaw = -14; play(a, 'idle', { fade: 0 }); } else { a.at.set(row[k], 0, line - 1.5 - 0.25 * (k % 2)); k += 1; a.yaw = 0; play(a, 'guard', { fade: 0 }); } }
      for (const a of folk) a.home.copy(a.at);
      if (what === 'ram') { trunk.visible = true; trunk.position.set(0, 1.0, line + K.farM + 1.4); trunk.rotation.set(0, 0, 0); crew.forEach((a, i) => { a.at.set(i % 2 ? 0.42 : -0.42, 0, line + K.farM + (i < 2 ? 0.3 : 2.5)); if (a.held) a.held.visible = false; }); }
      if (what === 'ladders') { pond.visible = true; pond.position.set(-2.7, 0, line + 4.4); ladders.forEach((g, i) => { g.visible = true; g.position.set(i ? 1.1 : -1.1, 1.05, line + K.farM + 2.6); g.rotation.set(-Math.PI / 2, 0, 0); }); crew.forEach((a, i) => { a.at.set((i % 2 ? 1 : -1) * 0.75, 0, line + K.farM + (i < 2 ? -0.3 : 2.2)); if (a.held) a.held.visible = false; }); }
      if (what === 'torches') crew.forEach((a, i) => { if (a.held) a.held.visible = false; if (a.bones && a.bones.hand_r) a.bones.hand_r.add(torches[i]); play(a, 'guard', { fade: 0 }); });
      if (what === 'sneak') { crew.forEach((a) => { a.pivot.visible = false; }); dark = 0.82; }
      film(SHOT.wide, true); if (what === 'sneak') film(SHOT.front, true);
      if (what === 'rush') crew.forEach((a, i) => at(0.2 + i * 0.17, () => play(a, 'swing', { rate: 0.9 })));
      step(0);
    }
    /** Turned back: down on their backsides, up again, and away down the road. */
    function routed(a, i, t, sit = true) { let u = t; if (sit) { at(t, () => play(a, 'beaten', { fade: 0.08 })); u += 1.5 + i * 0.12; } else { at(t, () => play(a, 'hit', { fade: 0.06 })); u += 0.6 + i * 0.1; } at(u, () => { a.up = 0; go(a, 0, a.at.x * 1.2 + (i % 2 ? 0.5 : -0.5), line + K.farM + 12, 'run', 'idle'); }); return u + 1.8; }
    const cheer = (t) => { for (const a of [hero, ...town]) if (a) at(t + rnd() * 0.3, () => { play(a, 'swing', { fade: 0.2 }); at(1.5, () => play(a, a.part === 'young' ? 'idle' : 'guard', { fade: 0.3 })); }); };
    const giveWay = (t) => { [hero, ...town].forEach((a, i) => { if (!a) return; at(t + i * 0.06, () => { if (a.part !== 'young') play(a, 'hit', { fade: 0.06 }); }); at(t + 0.55 + i * 0.05, () => { play(a, a.acts.retreat ? 'retreat' : 'walk'); glide(0, 1.3, a.at, { z: a.at.z - 2.6 }); at(1.25, () => play(a, a.part === 'young' ? 'idle' : 'guard', { fade: 0.25 })); }); }); };
    const through = (t) => crew.forEach((a, i) => go(a, t + i * 0.14, [-1.6, 1.5, -0.5, 0.6][i % 4], line - 1.1 + (i % 2) * 0.5, 'run', 'guard', 180));
    const openWay = (t, z0) => { if (z0 === L[0]) { at(t, () => { bars.visible = false; }); glide(t, 0.28, leaves[0].rotation, { y: -1.9 }); glide(t, 0.28, leaves[1].rotation, { y: 1.9 }); } else if (z0 === L[1]) heap.forEach((g, i) => { const s = g.position.x < 0 ? -1 : 1; if (Math.abs(g.position.x) < 2.4) { glide(t, 0.45, g.position, { x: g.position.x + s * 2.1, z: g.position.z - 0.6 - (i % 3) * 0.3 }); glide(t, 0.45, g.rotation, { z: g.rotation.z + s * 1.4 }); } }); };

    /** One wave acted out: what they tried, and whether the town held. */
    function act(w, cb) {
      const held = !!w.held, all = [hero, ...town].filter(Boolean), able = all.filter((a) => a.part !== 'young'); queue = queue.filter((q) => q.d !== undefined && false); let t = 0;
      if (w.tried !== trying) { const n = L.indexOf(line); place(Math.max(0, n), w.tried); }
      queue = [];
      if (w.tried === 'ram') {
        film(SHOT.front); const run = (K.farM - 0.75) / K.runMps; crew.forEach((a) => { a.yaw = 180; play(a, 'run'); glide(0, run, a.at, { z: a.at.z - K.farM + 0.75 }); }); glide(0, run, trunk.position, { z: trunk.position.z - K.farM + 0.75 }); able.forEach((a) => at(run - 0.9, () => { play(a, 'advance'); glide(0, 0.4, a.at, { z: line - 0.95 }); at(0.45, () => play(a, 'guard')); }));
        t = run; bump(t, 0.16);
        if (held) { glide(t, 0.5, trunk.position, { z: line + 5.2, y: 0.24 }); crew.forEach((a, i) => { glide(t, 0.45, a.at, { z: line + 3.2 + i * 0.75, x: (i % 2 ? 1 : -1) * 1.05 }); }); let u = t; crew.forEach((a, i) => { u = Math.max(u, routed(a, i, t + 0.1)); }); cheer(t + 1.2); t = u; }
        else { openWay(t, line); glide(t, 0.35, trunk.position, { z: trunk.position.z - 1.3, y: 0.24 }); giveWay(t + 0.05); through(t + 0.3); t += 2.9; }
      } else if (w.tried === 'ladders') {
        film(SHOT.pond); const run = (K.farM - 1) / K.runMps, foot = line + 1.35, up = Math.atan2(1.35, 2.85);
        ladders.forEach((g, i) => { const x = g.userData.x; glide(0, run, g.position, { z: foot, x }); at(run, () => { g.position.y = 0.02; }); over(run, 0.7, (q) => { g.rotation.x = mix(-Math.PI / 2, -up, ease(q)) * 1; }); });
        crew.forEach((a, i) => { const k = i % 2, x = ladders[k].userData.x; a.yaw = 180; play(a, 'run'); glide(0, run, a.at, { x: x + (i < 2 ? 0 : 0.5), z: foot + (i < 2 ? 0.35 : 1.3) }); at(run, () => play(a, 'guard')); }); t = run + 0.9;
        const on1 = crew.slice(0, 2); on1.forEach((a, i) => { at(t, () => play(a, a.acts.walk ? 'walk' : 'guard', { rate: 1.3 })); a.rung = 0; over(t, 1.1, (q) => { a.rung = q * 1.5; const g = ladders[i]; a.up = a.rung * Math.cos(g.rotation.x); a.at.z = g.position.z + a.rung * Math.sin(g.rotation.x) + 0.28; a.at.x = g.position.x; }); }); t += 1.1;
        if (held) {
          poles.forEach((p, i) => { const a = able[i % able.length]; at(t - 0.8, () => { p.visible = true; p.position.set(ladders[i % 2].userData.x + 0.1, 1.62, line - 1.9); p.rotation.x = -0.18; a.yaw = -40; glide(0, 0.4, a.at, { x: ladders[i % 2].userData.x + 0.3, z: line - 1.6 }); play(a, 'advance'); }); glide(t, 0.9, p.position, { z: line - 0.5 }); at(t + 1.4, () => { p.visible = false; a.yaw = 0; }); });
          ladders.forEach((g, i) => { const a = on1[i]; over(t + i * 0.25, 1.5, (q) => { g.rotation.x = mix(-up, Math.PI / 2 - 0.04, q * q); a.up = Math.max(0, a.rung * Math.cos(g.rotation.x)); a.at.z = g.position.z + a.rung * Math.sin(g.rotation.x) + 0.28; a.lean = g.rotation.x * 0.5 + 0.2 * q; }); at(t + i * 0.25 + 1.5, () => { a.up = 0; a.lean = 0; a.at.x = g.position.x; a.at.z = line + 3.9; }); splash(() => [g.position.x, 0.1, line + 4.2], () => [g.position.x, 0, line + 4.4], t + i * 0.25 + 1.45, 28, 1.7); });
          bump(t + 1.5, 0.05); let u = t; crew.forEach((a, i) => { u = Math.max(u, routed(a, i, i < 2 ? t + 1.55 + i * 0.25 : t + 1.2, i < 2)); }); cheer(t + 1.9); t = u;
        } else { on1.forEach((a, i) => { over(t, 0.55, (q) => { a.at.z = mix(line + 0.9, line - 1.0, q); a.up = mix(1.45, 0, q * q) + Math.sin(q * Math.PI) * 0.5; }); at(t + 0.55, () => { a.up = 0; play(a, 'guard'); }); }); giveWay(t + 0.35); openWay(t + 1.1, line); crew.slice(2).forEach((a, i) => go(a, t + 1.3, i ? 1.1 : 0, line - 0.9, 'run', 'guard', 180)); t += 3.3; }
      } else if (w.tried === 'torches') {
        film(SHOT.front); crew.forEach((a, i) => { t = Math.max(t, go(a, i * 0.08, [-2.6, 1.9, -0.9, 0.7][i % 4], line + 3.4 + (i % 2) * 0.5, 'run', 'guard', 180)); }); at(t + 0.15, () => crew.forEach((a) => play(a, 'throw')));
        fires.forEach((g, i) => at(t + 0.75 + i * 0.1, () => { g.visible = true; g.position.set(g.userData.x, 0, line + 0.75); g.scale.setScalar(0.1); glide(0, 0.5, g.scale, { x: 1, y: 1, z: 1 }); if (torches[i].parent) torches[i].parent.remove(torches[i]); })); at(t + 0.95, () => { const q = torches[3]; if (q && q.parent) q.parent.remove(q); }); t += 1.5;
        if (held) { town.forEach((a, i) => { if (a.part === 'young' || !a.bones) return; at(t - 0.9, () => { if (a.held) a.held.visible = false; if (a.lid) a.lid.visible = false; a.bones.hand_r.add(buckets[i]); }); at(t, () => play(a, 'throw')); splash(() => [a.at.x, 1.2, a.at.z + 0.4], () => [fires[i % 3].userData.x, 0.5, line + 0.8], t + 0.5, 11); splash(() => [a.at.x, 1.3, a.at.z + 0.5], () => [crew[i % crew.length].at.x, 0.9, line + 3.4], t + 0.72, 10, 2); });
          fires.forEach((g, i) => { glide(t + 0.95, 0.3, g.scale, { x: 0.05, y: 0.05, z: 0.05 }); at(t + 1.3, () => { g.visible = false; }); puff(g.userData.x, 0.5, line + 0.8, t + 1, C.steam, 0.8); }); let u = t; crew.forEach((a, i) => { u = Math.max(u, routed(a, i, t + 1.25 + i * 0.08, false)); }); cheer(t + 2.1); t = u; }
        else { for (let k = 0; k < 11; k++) puff(-3.4 + k * 0.62, 0.7, line + 0.4 - (k % 3) * 0.7, t - 0.3 + k * 0.17, C.smoke, 1.35); giveWay(t + 0.7); t += 2.9; crew.forEach((a) => at(t - 1.2, () => play(a, 'swing'))); }
      } else if (w.tried === 'sneak') {
        film(SHOT.back); [[-2.4, -6.4], [1.9, -6.9], [-0.7, -7.3], [0.7, -5.9]].forEach(([x, z], i) => { const a = crew[i % crew.length]; at(0.3, () => { a.at.set(x * 2.3, 0, line + z); a.pivot.visible = true; a.yaw = 0; }); go(a, 0.35 + i * 0.1, x, line + z + 2.6, 'walk', 'guard', 0); }); t = 2.7;
        if (held) { at(t, () => { dark = 0.55; lamps.forEach((m) => { m.material.emissiveIntensity = 1.6; }); all.forEach((a) => { a.yaw = 180; if (a.part !== 'young') play(a, 'guard'); }); }); let u = t; crew.forEach((a, i) => { at(t + 0.1, () => play(a, 'hit', { fade: 0.05 })); at(t + 1.4 + i * 0.16, () => go(a, 0, a.at.x < 0 ? -9 : 9, a.at.z - 1.5 - i * 0.4, 'run', 'idle')); u = Math.max(u, t + 3.4); }); cheer(t + 1.7); t = u; }
        else { at(t, () => { all.forEach((a) => { a.yaw = 180; if (a.part !== 'young') play(a, 'hit', { fade: 0.05 }); }); crew.forEach((a) => play(a, 'swing')); }); all.forEach((a, i) => go(a, t + 0.8 + i * 0.05, a.at.x + (a.at.x < 0 ? -2.3 : 2.3) * (a === hero ? 0 : 1), line - 1.2, 'run', 'guard', 180)); dim(t + 1, 1.4, 0.3); t += 2.8; }
      } else {
        film(SHOT.low); crew.forEach((a, i) => { t = Math.max(t, go(a, i * 0.09, [-1.5, 1.5, -0.45, 0.55][i % 4], line + (i < 2 ? 0.75 : 1.5), 'run', 'guard', 180)); }); at(t - 0.55, () => able.forEach((a) => { play(a, 'advance'); glide(0, 0.45, a.at, { z: line - 0.75 }); at(0.5, () => play(a, 'guard')); })); bump(t, 0.07);
        at(t + 0.05, () => { crew.forEach((a) => play(a, 'cut')); able.forEach((a) => at(0.2, () => play(a, 'parry'))); }); t += 1.2;
        if (held) { let u = t; crew.forEach((a, i) => { glide(t, 0.4, a.at, { z: a.at.z + 1.1 }); u = Math.max(u, routed(a, i, t, i !== 1)); }); cheer(t + 0.9); t = u; } else { openWay(t, line); giveWay(t); through(t + 0.5); t += 2.9; }
      }
      end(t + 0.2, cb);
    }
    /** The end of it: off down the road with a boot missing, or with a sack each. */
    function finish(won, cb) {
      queue = []; film(SHOT.wide); if (dark) dim(0, 0.8, 0); at(0.9, () => lamps.forEach((m) => { m.material.emissiveIntensity = 0; }));
      for (const a of [hero, ...town]) if (a) at(0, () => { a.yaw = 0; });
      if (won) { crew.forEach((a, i) => at(0, () => { a.pivot.visible = true; a.up = 0; a.lean = 0; a.at.set((i - 1.5) * 1.1, 0, line + 9 + i); })); crew.forEach((a, i) => at(0.02, () => go(a, 0, (i - 1.5) * 1.3, line + 34, 'run', 'idle'))); cheer(0.5); cheer(2.3); return end(4, cb); }
      crew.forEach((a, i) => { at(0, () => { if (a.held) a.held.visible = false; if (torches[i].parent) torches[i].parent.remove(torches[i]); a.pivot.visible = true; a.up = 0; a.at.set((i - 1.5) * 1.15, 0, line + 2.2 + i * 0.5); if (a.bones && a.bones.spine_03) { sacks[i].position.set(0, 0.1, -0.3); a.bones.spine_03.add(sacks[i]); } else { sacks[i].position.set(0, 1.25, -0.32); a.pivot.add(sacks[i]); } }); at(0.05, () => go(a, 0, (i - 1.5) * 1.2, line + 26, 'walk', 'idle')); });
      for (const a of [hero, ...town]) if (a) at(0.05, () => play(a, 'idle', { fade: 0.3 }));
      return end(4, cb);
    }

    function settle() { for (const a of folk) { dress(a); a.pivot.visible = false; } }
    const pv = V3(0, 0, 0), nv = V3(0, 0, 0), bg = new THREE.Color(), tq = new THREE.Quaternion();
    function step(dt) {
      if (left) return; now += dt;
      for (let guard = 0; guard < 600; guard++) { const due = queue.filter((q) => q.t <= now + 1e-9 && !q.live); if (!due.length) break; due.sort((a, b) => a.t - b.t || a.k - b.k); const q = due[0]; if (q.d === undefined) { queue.splice(queue.indexOf(q), 1); const real = now; now = q.t; q.fn(); now = real; } else q.live = true; }
      for (const q of queue.slice()) if (q.live && queue.includes(q)) { const a = clamp((now - q.t) / q.d, 0, 1); q.fn(a); if (a >= 1) queue.splice(queue.indexOf(q), 1); }
      for (const a of folk) { if (!a.pivot.visible) continue; if (a.hero && a.hero.mixer && dt) a.hero.mixer.update(dt); a.pivot.position.set(a.at.x, a.up, a.at.z); a.pivot.rotation.set(0, a.yaw * D2R, 0); if (a.lean) a.pivot.rotateX(-a.lean); }
      for (const g of [...fires, ...torches]) if (g.visible) g.children.forEach((f, i) => { if (f.isGroup) f.scale.y = (f.scale.x || 1) * (1 + 0.16 * Math.sin(now * 11 + i * 2)); });
      for (const g of torches) if (g.parent) { g.updateWorldMatrix(true, false); g.children[1].quaternion.copy(g.getWorldQuaternion(tq)).invert(); }   // a flame burns upward however it is carried
      const d = clamp(dark, 0, 1); bg.copy(sky).lerp(night, d); scene.background.copy(bg); scene.fog.color.copy(bg); sun.intensity = K.sun * (1 - 0.86 * d); hemi.intensity = K.hemi * (1 - 0.68 * d); glow.intensity = lamps[0].material.emissiveIntensity > 0 ? 1.5 : 0; glow.position.set(0, 3.4, line - 4);
      sun.position.set(...K.sunAt).add(pv.set(0, 0, line)); sun.target.position.set(0, 0, line);
      if (shot) { const s = shot(), k = cut ? 1 : 1 - Math.exp(-dt * K.cameraRate); eye.lerp(pv.set(...s.at), k); look.lerp(nv.set(...s.to), k); cut = false; camera.position.copy(eye); camera.position.y += shake * Math.sin(now * 60); camera.lookAt(look); }
      scene.updateMatrixWorld(true);
    }
    let skipping = false;
    function skip() { if (skipping) return; skipping = true; for (let i = 0; i < 3000 && queue.length; i++) step(1 / 20); skipping = false; cut = true; step(0); }
    /** The window's size; `foot` is how much of its height the words cover, so the scene is centred in what is left. */
    function size(w, h, foot = 0) { const wide = w / (h * (1 - foot)), v = wide >= K.wideAt ? K.fov : 2 * Math.atan(Math.tan(K.fov * D2R / 2) * K.wideAt / wide) / D2R; camera.aspect = w / h; camera.fov = clamp(2 * Math.atan(Math.tan(Math.min(v, 72) * D2R / 2) / (1 - foot)) / D2R, 10, 100); camera.setViewOffset(w, h, 0, foot * h / 2, w, h); camera.updateProjectionMatrix(); }
    function dispose() { dead = true; queue = []; waiting = []; for (const g of own) g.dispose(); for (const m of mats.values()) m.dispose(); if (sun.shadow.dispose) sun.shadow.dispose(); }
    return { scene, camera, step, size, skip, dispose, place, act, finish, crew, town, hero, busy: () => queue.length > 0, ready: (cb) => { if (left) waiting.push(cb); else cb(); }, isReady: () => !left, now: () => now };
  }

  /* ============================================================ the screen */

  const STYLE = `
  #raid { position: fixed; inset: 0; z-index: 31; display: none; overflow: hidden; }
  #raid canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
  #raid .rd-foot { position: absolute; left: 50%; bottom: max(8px, env(safe-area-inset-bottom)); transform: translateX(-50%); width: min(680px, calc(100vw - 16px)); max-height: calc(66vh - 16px); overflow: auto; -webkit-overflow-scrolling: touch; box-sizing: border-box; padding: 10px 14px 12px; background: var(--paper); color: var(--ink); border: 2px solid var(--ink); border-top: 7px solid var(--oxide); }
  #raid .rd-foot.quiet { display: none; }
  :where(#raid, .rd-sheet) button { background: rgba(255,255,255,.5); color: var(--ink); border: 1.5px solid var(--ink); border-radius: 8px; box-shadow: 0 2px 0 rgba(26,23,20,.28); } :where(#raid, .rd-sheet) button.go { background: var(--green); color: #fff; }
  #raid button, .rd-sheet button { min-height: 46px; touch-action: manipulation; }
  #raid h2 { margin: 0 0 4px; font-size: 19px; line-height: 1.15; } #raid p { margin: 4px 0 8px; }
  #raid .rd-sees { font-size: 17px; }
  #raid .rd-ans { display: block; width: 100%; text-align: left; margin: 0 0 7px; padding: 8px 12px; font-size: 16px; }
  #raid .rd-top { position: absolute; left: max(10px, env(safe-area-inset-left)); top: max(10px, env(safe-area-inset-top)); display: flex; flex-wrap: wrap; gap: 4px 14px; max-width: calc(100% - 110px); padding: 8px 12px; border-radius: 8px; background: rgba(30, 26, 22, .76); color: #F3EAD6; font: 600 13px/1.25 'Oswald', sans-serif; }
  #raid .rd-side { position: absolute; right: max(10px, env(safe-area-inset-right)); top: max(10px, env(safe-area-inset-top)); }
  .rd-waves i { display: inline-block; width: 20px; height: 20px; margin: 0 2px; border: 2px solid currentColor; border-radius: 50%; font-style: normal; text-align: center; line-height: 17px; font-size: 12px; vertical-align: middle; }
  .rd-waves i.held { background: #7E9A4E; } .rd-waves i.lost { background: #A4442F; }
  .rd-roll { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin: 6px 0 10px; } .rd-roll > div { padding: 6px 10px; border: 1px solid var(--fox); font-size: 13px; } .rd-roll .best { outline: 3px solid var(--ochre); } .rd-roll b { font-size: 25px; }
  .rd-die { display: inline-grid; place-items: center; width: 28px; height: 28px; margin-right: 4px; border-radius: 5px; color: #F3EAD6; font: 700 15px/1 'Oswald', sans-serif; }
  .rd-dim { position: fixed; inset: 0; z-index: 46; display: none; align-items: center; justify-content: center; background: rgba(26,23,20,.5); padding: 10px; }
  .rd-sheet { width: min(600px, 100%); max-height: 94vh; max-height: 94dvh; overflow: auto; -webkit-overflow-scrolling: touch; box-sizing: border-box; background: var(--paper); color: var(--ink); border: 2px solid var(--ink); border-top: 8px solid var(--oxide); padding: 12px 16px 16px; }
  .rd-sheet header { display: flex; align-items: center; gap: 10px; } .rd-sheet header h2 { margin: 0; flex: 1; font-size: 20px; line-height: 1.15; } .rd-sheet header h2 small { display: block; font-size: 13px; font-weight: normal; opacity: .8; } .rd-sheet header button { min-width: 44px; padding: 0; font-size: 20px; }
  .rd-warn { margin: 8px 0; padding: 8px 12px; border-left: 5px solid var(--oxide); background: rgba(150,70,50,.1); }
  .rd-bars { margin: 10px 0; display: grid; grid-template-columns: auto 1fr auto; gap: 5px 9px; align-items: center; font-size: 14px; } .rd-bars u { display: flex; gap: 3px; text-decoration: none; } .rd-bars u i { flex: 0 1 26px; height: 15px; background: var(--oxide); } .rd-bars u.us i { background: #7E9A4E; } .rd-bars u i.more { background: none; border: 2px dashed #7E9A4E; box-sizing: border-box; }
  .rd-by { font-size: 13px; opacity: .85; margin: 0 0 8px; }
  .rd-do { display: grid; grid-template-columns: 34px 1fr auto; gap: 8px; align-items: center; padding: 7px 0; border-top: 1px solid rgba(120,90,60,.35); } .rd-do > span { font-size: 24px; } .rd-do small { display: block; opacity: .85; } .rd-do button { min-width: 84px; } .rd-do.did { opacity: .75; } .rd-do em { font-style: normal; color: var(--oxide); }
  .rd-row { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; } .rd-row > button { flex: 1 1 150px; padding: 6px 10px; }
  @media (max-width: 420px) { .rd-dim { padding: 4px; } .rd-sheet { padding: 8px 10px 12px; font-size: 15px; } #raid .rd-foot { padding: 8px 10px 10px; } #raid .rd-sees { font-size: 16px; } }`;
  const FEW = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }, esc = (s) => String(s === undefined || s === null ? '' : s).replace(/[&<>"']/g, (c) => FEW[c]), cap = (s) => String(s).replace(/^./, (c) => c.toUpperCase());

  /** ctx: { table, me, act, onOpen, busy, base }. render() after anything that may have moved the table. */
  function mount(D, ctx) {
    const doc = global.document, R = global.Raids, SC = K0().words, sym = D.rules.currency.symbol, dye = (path) => { let o = D.raw.palette; for (const k of String(path).split('.')) o = o && o[k]; return (o && o.hex) || '#555'; }, dc = (D.raw.components.townLife.dice || {}).colours || {}, ink = { us: dye(dc.blue), them: dye(dc.red) };
    const css = doc.createElement('style'); css.textContent = STYLE; doc.head.appendChild(css);
    const box = doc.createElement('div'); box.id = 'raid'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', SC.head); box.style.background = K0().sky; box.innerHTML = '<div class="rd-view"></div><div class="rd-top" aria-live="polite"></div><div class="rd-side"></div><div class="rd-foot"></div>'; doc.body.appendChild(box);
    const dim = doc.createElement('div'); dim.className = 'rd-dim'; doc.body.appendChild(dim); dim.addEventListener('click', (e) => { if (e.target === dim) close(); });
    const part = (n) => box.querySelector(`.rd-${n}`);
    let mode = null, seen = '', primed = false, seat = -1, show = null, busy = false, fought = 0, after = null, set = -1, overKey = null;
    const view = () => { const t = ctx.table(); return t && t.raids && t.seats[ctx.me()] ? R.view(t, ctx.me()) : null; };
    const keyOf = (v) => (!v ? '' : v.state === 'over' ? `o:${v.last.round}:${v.last.foe}` : `${v.state}:${v.foe.id}:${v.last ? v.last.round : 0}`);

    /* ------------------------------------------------ the picture */
    function picture(v) {
      const THREE = global.THREE; if (show || show === false) return; if (!THREE || !THREE.GLTFLoader || !global.TownLife) { show = false; return; }
      let gl; const canvas = doc.createElement('canvas'); try { gl = new THREE.WebGLRenderer({ canvas, antialias: true }); } catch (e) { show = false; return; }
      gl.outputEncoding = THREE.sRGBEncoding; gl.shadowMap.enabled = true; gl.shadowMap.type = THREE.PCFSoftShadowMap; part('view').appendChild(canvas);
      const h = ctx.table().seats[ctx.me()].hero, there = h && v.stands.some((x) => x.id === 'hero'), ch = h && (D.raw.characters.characters || []).find((c) => c.cardCode === h.cardCode || c.id === h.id), FC = global.FormChange, people = (D.raw.townsfolk || {}).people || [];
      const s = stage(THREE, { crew: v.foe.crew, friends: v.friends.map((id) => (people.find((p) => p.id === id) || { dress: {} }).dress.model).filter(Boolean), has: Object.fromEntries(v.ready.map((x) => [x.id, x.done])), base: ctx.stageBase || '',
        hero: there ? { people: h.people || ctx.table().seats[ctx.me()].peopleId, seed: ctx.me(), dress: ch ? (FC ? FC.dress(D, ch.figure, h) : ch.figure) || null : null } : null });
      const me1 = show = { s, gl, canvas, on: true, size: '' }; let last = 0; set = -1;
      const loop = (ms) => { if (!me1.on) return; global.requestAnimationFrame(loop); const dt = last ? Math.min(0.05, (ms - last) / 1000) : 0; last = ms; if (!s.isReady()) return; s.step(dt); fit(); gl.render(s.scene, s.camera); };
      s.ready(() => { if (me1.on) { draw(); global.requestAnimationFrame(loop); } });
    }
    function fit() {
      if (!show) return; const w = box.clientWidth, h = box.clientHeight, f = part('foot'), foot = f.classList.contains('quiet') ? 0 : Math.min(0.62, (f.offsetHeight + 12) / Math.max(1, h)), k = `${w}x${h}:${foot.toFixed(3)}`; if (!w || !h || k === show.size) return;
      if (!show.size.startsWith(`${w}x${h}:`)) { show.gl.setPixelRatio(Math.min(global.devicePixelRatio || 1, K0().sharp)); show.gl.setSize(w, h, false); } show.size = k; show.s.size(w, h, foot);
    }
    function clear() { if (show) { show.on = false; show.s.dispose(); show.gl.dispose(); if (show.gl.forceContextLoss) show.gl.forceContextLoss(); show.canvas.remove(); } show = null; set = -1; }
    const actors = () => (show && show.s.isReady() ? show.s : null);
    /** A scene plays with the words away; whatever it was showing is then said. */
    function plays(run, then) { const s = actors(); if (!s) { then(); return; } busy = true; draw(); let once = false; run(s, () => { if (once) return; once = true; busy = false; then(); }); if (global.TownLife.lessMotion && global.TownLife.lessMotion()) s.skip(); }

    /* ------------------------------------------------ the day of the warning */
    const load = (id, n) => { const c = D.byId.commodity.get(id); return `${n} ${c.unit}${n === 1 ? '' : 's'} of ${c.name.toLowerCase()}`; };
    const costs = (c) => [...Object.entries(c.goods || {}).map(([id, n]) => load(id, n)), ...(c.coin ? [`${c.coin}${sym}`] : []), ...(c.hours ? [`${c.hours} hours of work`] : [])].join(' and ') || 'nothing';
    const blocks = (n, more) => Array.from({ length: n }, () => '<i></i>').join('') + Array.from({ length: Math.max(0, more) }, () => '<i class="more"></i>').join('');
    function warned(v) {
      const best = raw().raids.town.answer.add;
      return `<div class="rd-sheet" role="dialog" aria-label="${esc(SC.warned)}"><header><h2>${esc(cap(v.foe.name))}<small>${esc(SC.tomorrow)}</small></h2><button data-rd="close" aria-label="Close" title="Close (Esc)">×</button></header>
        <p class="rd-warn">${esc(v.foe.warn)}</p>
        <div class="rd-bars"><span>${esc(SC.us)}</span><u class="us">${blocks(v.yours, best)}</u><b>${v.yours} + ${best}</b><span>${esc(SC.them)}</span><u>${blocks(v.theirs, 0)}</u><b>${v.theirs}</b></div>
        <p class="rd-by">${esc(v.stands.map((x) => `${x.name} ${x.add}`).join(', '))}. ${esc(SC.bars)}</p>
        ${v.ready.map((x) => `<div class="rd-do${x.done ? ' did' : ''}"><span aria-hidden="true">${x.sign}</span><div><b>${esc(x.name)}</b><small>${esc(x.does)}${x.names && x.names.length && !x.done ? ` ${esc(x.names.join(' and '))} would come.` : ''} ${x.done ? '' : `${esc(SC.costs)} ${esc(costs(x.cost))}.`}</small>${!x.done && x.why ? `<small><em>${esc(x.why)}</em></small>` : ''}</div>${x.done ? `<b>✓ ${esc(SC.did)}</b>` : `<button data-rd="ready" data-what="${x.id}"${x.why ? ' disabled' : ''}>${esc(SC.doIt)}</button>`}</div>`).join('')}
        <div class="rd-row"><button class="go" data-rd="close">${esc(SC.back)}</button><button data-rd="pay"${v.pay.can ? '' : ' disabled'}>${esc(v.pay.label)} (${v.pay.coin}${sym})</button></div></div>`;
    }

    /* ------------------------------------------------ the day they come, and how it ended */
    const dots = (list) => `<span class="rd-waves">${Array.from({ length: raw().raids.waves.best }, (_, k) => { const w = list[k]; return `<i class="${w ? (w.held ? 'held' : 'lost') : ''}" title="${esc(raw().raids.waveAt[k].name)}${w ? (w.held ? ': held' : ': lost') : ''}">${w ? (w.held ? '✓' : '×') : k + 1}</i>`; }).join('')}</span>`;
    const face = (n, c) => `<span class="rd-die" style="background:${c}">${n}</span>`;
    const roll = (w) => `<div class="rd-roll"><div class="${w.held ? 'best' : ''}">${esc(SC.us)} <b>${w.yours + w.strong}</b><br>${face(w.yours, ink.us)} + ${w.strong} ${esc(SC.strong)}</div><div class="${w.held ? '' : 'best'}">${esc(SC.them)} <b>${w.theirs + w.foe}</b><br>${face(w.theirs, ink.them)} + ${w.foe} ${esc(SC.strong)}</div></div>`;
    const tryOf = (id) => raw().raids.tries.find((x) => x.id === id);
    function said(w) { const x = tryOf(w.tried), a = raw().raids.answers.find((q) => q.id === w.answer); return `<h2>${esc(w.held ? SC.held : SC.broke)}</h2><p>${esc(w.held ? x.won : x.lost)}</p>${roll(w)}<p class="rd-by">${esc(a.sign)} ${esc(w.right ? SC.right : SC.wrong)}</p>`; }
    function ended(l) {
      const lost = l.lost ? [...Object.entries(l.lost.goods).map(([id, n]) => `${n} ${D.name('commodity', id).toLowerCase()}`), ...(l.lost.coin ? [`${l.lost.coin}${sym}`] : [])] : [], got = [];
      if (l.coin) got.push(`💰 ${l.coin}${sym} ${SC.left}`); if (l.deeds) got.push(`⭐ ${l.deeds} ${SC.deeds}`); if (l.won) got.push(`${(D.raw.townsfolk.growth.kinds.danger || {}).sign || '🛡️'} ${SC.mark}`);
      for (const x of l.rises || []) got.push(`⬆️ ${typeof x === 'string' ? x : `${cap(x.stat)} ${SC.up}${x.add ? ` ${x.add}` : ''}`}`);
      return `<h2>${esc(l.won ? SC.won : l.won === null ? SC.paid : SC.lost)}</h2><p>${esc(l.words)}</p>${got.length && l.won ? `<p>${got.map(esc).join('<br>')}</p>` : ''}${l.won === false ? `<p>🧺 ${esc(SC.took)} ${esc(lost.join(', ') || SC.nothing)}.</p>` : ''}${l.building ? `<p>🔨 ${esc(SC.broken.replace('{building}', `The ${l.building.name.toLowerCase()}`).replace('{n}', l.building.points))}</p>` : ''}<button class="go" data-rd="close">${esc(SC.back)}</button>`;
    }
    function draw() {
      if (mode === 'sheet') { const v = view(); if (!v || v.state !== 'warned') return close(); const was = dim.querySelector('.rd-sheet'), y = was ? was.scrollTop : 0, html = warned(v); if (dim.dataset.at !== html) { dim.dataset.at = html; dim.innerHTML = html; const n = dim.querySelector('.rd-sheet'); if (n) n.scrollTop = y; } return; }
      if (mode !== 'page') return; const v = view(), s = actors(), foot = part('foot'); if (!v) return close();
      const list = v.state === 'over' ? v.last.waves : v.waves, name = v.state === 'over' ? v.last.name : v.foe.name; let html = '';
      part('top').innerHTML = `<span>${esc(cap(name))}</span>${dots(busy ? list.slice(0, fought) : list)}${v.state === 'here' && !after && !busy ? `<span>${esc(v.wave.name)}</span>` : ''}`;
      part('side').innerHTML = busy ? `<button data-rd="skip">${esc(SC.skip)}</button>` : `<button data-rd="close" title="Esc">${esc(SC.close)}</button>`;
      if (!busy) {
        if (after) html = `${said(after)}<button class="go" data-rd="next">${esc(v.state === 'over' ? SC.end : SC.next)}</button>`;
        else if (v.state === 'over') html = ended(v.last);
        else if (v.state === 'here') {
          if (s && set !== v.n) { set = v.n; s.place(v.n, v.trying); }
          html = `<h2>${esc(v.wave.name)}</h2><p class="rd-sees">👀 ${esc(v.sees)}</p>${v.answers.map((a) => `<button class="rd-ans" data-rd="wave" data-answer="${a.id}"><span aria-hidden="true">${a.sign}</span> ${esc(a.label)}</button>`).join('')}<p class="rd-by" style="margin:2px 0 0">${esc(SC.us)} ${v.yours}, ${esc(SC.them.toLowerCase())} ${v.theirs}. ${esc(SC.hint.replace('{n}', raw().raids.town.answer.add))}</p>`;
        }
      }
      foot.classList.toggle('quiet', busy); if (foot.innerHTML !== html) foot.innerHTML = html;
    }

    function press(b) {
      const id = b.dataset.rd; if (b.disabled) return; if (id === 'close') return close(); if (id === 'skip') { if (show) show.s.skip(); return; } if (busy) return;
      if (id === 'ready') { ctx.act({ kind: 'raid', do: 'ready', what: b.dataset.what }); return draw(); }
      if (id === 'pay') { ctx.act({ kind: 'raid', do: 'pay' }); const v = view(); if (v && v.state === 'over') { dim.style.display = 'none'; dim.innerHTML = ''; dim.dataset.at = ''; mode = 'page'; box.style.display = 'block'; show = false; overKey = keyOf(v); } return draw(); }
      if (id === 'wave') { const v0 = view(); if (!v0 || v0.state !== 'here') return; const n = v0.waves.length; ctx.act({ kind: 'raid', do: 'wave', answer: b.dataset.answer }); const v = view(), list = v && (v.state === 'over' ? v.last.waves : v.waves), w = list && list[n]; if (!w) return draw(); fought = n; return plays((s, done) => s.act(w, done), () => { after = w; fought = n + 1; draw(); }); }
      if (id === 'next') { after = null; const v = view(); if (v && v.state === 'over') return plays((s, done) => s.finish(v.last.won, done), draw); return draw(); }
    }
    for (const el of [box, dim]) el.addEventListener('click', (e) => { const b = e.target.closest && e.target.closest('[data-rd]'); if (b) press(b); });

    function open() { const v = view(); if (!v) return; seen = keyOf(v); if (!mode && ctx.onOpen) ctx.onOpen();
      if (v.state === 'warned') { mode = 'sheet'; dim.dataset.at = ''; dim.style.display = 'flex'; if (global.Looks && global.Looks.sound) global.Looks.sound('open'); return draw(); }
      dim.style.display = 'none'; if (mode !== 'page') { mode = 'page'; busy = false; after = null; fought = v.state === 'over' ? v.last.waves.length : v.waves.length; box.style.display = 'block'; if (v.state === 'here') picture(v); else show = false; } draw(); }
    function close() { if (!mode) return; mode = null; busy = false; after = null; dim.style.display = 'none'; dim.innerHTML = ''; dim.dataset.at = ''; box.style.display = 'none'; seen = keyOf(view()); if (show === false) show = null; clear(); if (ctx.onClose) ctx.onClose(); }
    /* the first look at a table: a raid that stands opens, an old ending does not */
    function render() {
      const v = view(), k = keyOf(v); if (seat !== ctx.me()) { if (seat >= 0) close(); seat = ctx.me(); primed = false; }
      if (!primed) { if (!ctx.table()) return; primed = true; if (v && v.state === 'over') seen = k; }
      if (!v) { if (mode) close(); return; }
      if (mode === 'sheet' && v.state !== 'warned') close();
      if (mode) { if (!busy && mode === 'sheet') draw(); return; }
      if (k !== seen && !(ctx.busy && ctx.busy())) open();
    }
    /** What the bar's button says: nothing when there is nothing to do about raiders. */
    function badge() { const v = view(); return !v || v.state === 'over' ? null : { n: v.state === 'here' ? '!' : '1', title: v.state === 'here' ? `${cap(v.foe.name)}: ${SC.here}` : `${cap(v.foe.name)}: ${SC.tomorrow}` }; }
    return { render, open, close, isOpen: () => !!mode, badge, el: box, sheet: dim, stage: () => (show ? show.s : null) };
  }

  global.RaidScene = { mount, stage };
})(typeof window !== 'undefined' ? window : globalThis);
