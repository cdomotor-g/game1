/* The townsfolk and the marks of a raid, in the 3D town (P-129 and P-130, PROPOSED).
 *
 * The six people of data/townsfolk.json stand round your own town, each a model the town's crowd already
 * uses, with a sign over anyone who has a job or is waiting on you. While "Where Is Biscuit?" is in hand
 * its four hiding places stand at the four points of the compass, so finding her is turning the right way
 * and walking. A building a raid damaged (a repair site with `raid`) is drawn as itself, sooty, leaning,
 * with boards down and a thread of smoke, until it is repaired: no model file is changed for it.
 *
 * It decides nothing. Who has a job and which step is in hand is Townsfolk.view; docs/js/world.js calls
 * place() when it builds a town and step() every frame, and the page does what is pressed.
 * Where they stand and how a damaged building looks: data/components.json world.townsfolk and world.raids.
 */
(function (global) {
  'use strict';

  const D2R = Math.PI / 180;
  const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

  /**
   * env: { parent, H(x, z), label(text) -> texture, people } - `parent` outlives a rebuild of the town.
   * place(o): o null hides them; else { view, c, clear(p, r), north: {x, z}, roadAngle } -> what can be pointed at.
   */
  function create(THREE, D, env) {
    const S = () => D.raw.components.world.townsfolk, TL = global.TownLife, folk = new Map(), group = new THREE.Group();
    let hides = null, hidden = false, clock = 0, shown = [];
    env.parent.add(group);

    const signs = new Map();
    /** A round card with a mark on it, which always faces you. */
    function signOf(mark) {
      if (!signs.has(mark)) {
        const c = global.document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
        g.fillStyle = mark === '!' ? '#E6B33C' : '#F3EAD6'; g.strokeStyle = '#1A1714'; g.lineWidth = 4; g.beginPath(); g.arc(32, 32, 28, 0, Math.PI * 2); g.fill(); g.stroke();
        g.fillStyle = '#1A1714'; g.font = '700 46px Georgia, "Times New Roman", serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(mark, 32, 35);
        const tex = new THREE.CanvasTexture(c); if (THREE.sRGBEncoding) tex.encoding = THREE.sRGBEncoding; signs.set(mark, tex);
      }
      return signs.get(mark);
    }
    const handle = (r, h, data) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, h, 8), new THREE.MeshBasicMaterial({ visible: false })); m.position.y = h / 2; m.userData = data; return m; };
    function board(text, y) {
      const m = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 0.375), new THREE.MeshBasicMaterial({ map: env.label(text), side: THREE.DoubleSide }));
      m.position.y = y; m.userData = { faceCamera: true }; return m;
    }

    function figure(p, n) {
      const g = new THREE.Group(), body = TL.person(THREE, { people: 'human', role: 'worker', seed: 40 + n * 7, dress: { model: p.dress },
        /* the built figure under it is for a machine without models: once the model is there, it is all there is */
        onHero: (root) => { const mine = new Set(); root.traverse((o) => mine.add(o)); body.traverse((o) => { if (o.isMesh && !mine.has(o)) o.visible = false; }); } });
      const H = body.userData.person.H, data = { kind: 'folk', id: p.id, label: p.name };
      g.add(body); g.add(board(p.name, H + 0.45));
      const sign = new THREE.Mesh(new THREE.PlaneGeometry(S().signM, S().signM), new THREE.MeshBasicMaterial({ transparent: true, side: THREE.DoubleSide, depthWrite: false }));
      sign.userData = { faceCamera: true }; sign.position.y = H + 1.05; g.add(sign);
      const pick = handle(0.55, H + 0.5, data); g.add(pick); group.add(g);
      return { g, body, sign, pick, H, yaw: 0, rest: 0, n };
    }

    /* the four places she might be: a few plain shapes each, old and much used */
    const HIDE = {
      barrels: () => [[0, 0], [1.05, 0.15], [0.45, 0.95]].map(([x, z], k) => cask(x, z, k)),
      hay: () => [[0, 0.4, 0, 1.7, 0.8, 1], [0.35, 1.15, 0.05, 1.3, 0.7, 0.9], [1.55, 0.35, 0.3, 1.1, 0.7, 0.9]].map(([x, y, z, w, h, d], k) => block(x, y, z, w, h, d, k % 2 ? '#B59A55' : '#A58C4C', k * 0.17, 'straw')),
      crates: () => [[0, 0.45, 0, 0.9], [1, 0.4, 0.2, 0.8], [0.4, 1.25, 0.1, 0.7]].map(([x, y, z, s], k) => block(x, y, z, s, s, s, k % 2 ? '#7C6A52' : '#6E5D48', k * 0.3)),
      baskets: () => [[0, 0], [0.85, 0.2], [0.3, 0.8], [-0.6, 0.6]].map(([x, z], k) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.3, 0.55, 12), grained(k % 2 ? '#A88A58' : '#94784A', 'wicker')); m.position.set(x, 0.28, z); return m; }),
    };
    const paint = (hex) => { const m = new THREE.MeshStandardMaterial({ color: new THREE.Color(hex), roughness: 0.95 }); if (m.color.convertSRGBToLinear) m.color.convertSRGBToLinear(); return m; };
    /* straw, boards and wicker: a small drawn grain over the plain colour, worn and uneven */
    const grains = new Map();
    function grained(hex, kind) {
      const m = paint(hex); if (!global.document) return m;
      if (!grains.has(kind)) {
        const c = global.document.createElement('canvas'), N = 128; c.width = c.height = N; const g = c.getContext('2d'); let s = 7; const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
        g.fillStyle = '#FFFFFF'; g.fillRect(0, 0, N, N);
        if (kind === 'straw') for (let k = 0; k < 420; k++) { const x = r() * N, y = r() * N, l = 8 + r() * 16, a = (r() - 0.5) * 0.9; g.strokeStyle = `rgba(${r() < 0.5 ? '70,52,20' : '255,250,220'},${0.2 + r() * 0.4})`; g.lineWidth = 1 + r(); g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke(); }
        else for (let y = 0, k = 0; y < N; k++) { const h = kind === 'wicker' ? 12 : 30; g.fillStyle = `rgba(40,28,16,${0.06 + r() * 0.24})`; g.fillRect(0, y, N, h); if (kind === 'wicker') for (let x = k % 2 ? 0 : 8; x < N; x += 16) { g.fillStyle = 'rgba(30,20,10,0.4)'; g.fillRect(x, y, 4, h); } g.fillStyle = 'rgba(20,14,8,0.75)'; g.fillRect(0, y, N, 2); y += h; }
        const tex = new THREE.CanvasTexture(c); if (THREE.sRGBEncoding) tex.encoding = THREE.sRGBEncoding; grains.set(kind, tex);
      }
      m.map = grains.get(kind); return m;
    }
    function block(x, y, z, w, h, d, hex, turn, kind) { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), grained(hex, kind || 'boards')); m.position.set(x, y, z); m.rotation.y = turn; return m; }
    function cask(x, z, k) {
      const g = new THREE.Group(), b = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.4, 1, 14), paint(k % 2 ? '#6B5640' : '#5F4B38')); b.scale.set(1, 1, 1); b.position.y = 0.5; g.add(b);
      for (const y of [0.18, 0.5, 0.82]) { const r = new THREE.Mesh(new THREE.CylinderGeometry(0.415, 0.415, 0.07, 14), paint('#4A4441')); r.position.y = y; g.add(r); } g.position.set(x, 0, z); return g;
    }

    /** The first ground that is free: out along `angle`, a little either side, at each distance in turn. */
    function find(o, angle, rings, r, tight) {
      for (const m of rings) for (let k = 0; k < (tight ? 9 : 24); k++) {
        const a = angle + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * (tight ? 0.07 : 0.13), p = { x: o.c.x + Math.cos(a) * m, z: o.c.z + Math.sin(a) * m };
        if (o.clear(p, r)) return p;
      }
      return { x: o.c.x + Math.cos(angle) * rings[rings.length - 1], z: o.c.z + Math.sin(angle) * rings[rings.length - 1] };
    }

    function place(o) {
      shown = [];
      if (hides) { group.remove(hides); hides = null; }
      if (!o || !o.view || !TL) { for (const f of folk.values()) f.g.visible = false; return []; }
      const taken = [], clear = (p, r) => o.clear(p, r) && taken.every((q) => Math.hypot(p.x - q.x, p.z - q.z) > q.r + r), O = Object.assign({}, o, { clear }), n = o.view.people.length;
      const look = o.view.hand && o.view.hand.step.kind === 'look' ? o.view.hand.step : null;
      /* the hiding places first: they have to be at their own point of the compass, the people can stand anywhere */
      if (look) {
        hides = new THREE.Group(); const N = o.north, E = { x: -N.z, z: N.x }, way = { north: N, east: E, south: { x: -N.x, z: -N.z }, west: { x: -E.x, z: -E.z } };
        for (const p of look.places) {
          const v = way[p.id]; if (!v) continue;
          const at = find(O, Math.atan2(v.z, v.x), S().hideM, S().hideStandM, true), g = new THREE.Group(), y = env.H(at.x, at.z); taken.push({ ...at, r: 1.6 });
          const draw = HIDE[p.name.replace(/^the /, '')] || HIDE.crates; for (const m of draw()) { m.traverse((q) => { q.castShadow = q.receiveShadow = true; }); g.add(m); }
          const data = { kind: 'hide', place: p.id, label: `Look behind ${p.name}` }, pick = handle(1.35, 1.9, data); pick.position.x = 0.4; g.add(pick); g.add(board(p.name.replace(/^the /, 'The '), 2.25));
          g.position.set(at.x, y, at.z); g.lookAt(o.c.x, y, o.c.z); hides.add(g); shown.push(pick);
        }
        group.add(hides);
      }
      o.view.people.forEach((p, k) => {
        let f = folk.get(p.id); if (!f) { f = figure(p, k); folk.set(p.id, f); }
        const a = o.roadAngle + ((k + 0.5) / n) * Math.PI * 2, at = find(O, a, S().ringM, S().standM); taken.push({ ...at, r: S().standM });
        f.g.position.set(at.x, env.H(at.x, at.z), at.z); f.rest = Math.atan2(o.c.x - at.x, o.c.z - at.z) + (k % 3 - 1) * 0.5; if (!f.g.visible || !f.at) f.yaw = f.rest; f.at = at; f.g.visible = !hidden;
        const mark = p.hear || p.state === 'busy' ? '?' : p.state === 'offer' && !o.view.hand && !o.view.today && !o.view.away ? '!' : null;
        f.sign.visible = !!mark; if (mark) { f.sign.material.map = signOf(mark); f.sign.material.needsUpdate = true; } shown.push(f.pick);
      });
      return shown;
    }

    /** Every frame: they breathe, turn to whoever comes near, and their signs bob. */
    function step(dt, you, hide) {
      clock += dt; hidden = !!hide; group.visible = !hide; if (hide) return;
      for (const f of folk.values()) {
        if (!f.g.visible) continue;
        const dx = you.x - f.g.position.x, dz = you.z - f.g.position.z, near = Math.hypot(dx, dz) < S().nearM, want = near ? Math.atan2(dx, dz) : f.rest;
        let d = want - f.yaw; d = Math.atan2(Math.sin(d), Math.cos(d)); f.yaw += d * clamp(dt * 4, 0, 1); f.body.rotation.y = f.yaw;
        f.sign.position.y = f.H + 1.05 + Math.sin(clock * 2.2 + f.n) * 0.06;
        TL.animate(f.body, { walking: false }, dt); f.body.position.y = f.body.userData.bob || 0;
      }
    }
    const state = () => ({ people: [...folk].filter(([, f]) => f.g.visible).map(([id, f]) => ({ id, x: f.at.x, z: f.at.z, sign: f.sign.visible, model: !!f.body.userData.person.hero })), hides: hides ? hides.children.map((g) => ({ place: g.children.find((m) => m.userData.kind === 'hide').userData.place, x: g.position.x, z: g.position.z })) : [] });
    return { group, place, step, state };
  }

  /* ------------------------------------------------------------ a building after a raid */

  let puffTex = null;
  function puff(THREE) {
    if (!puffTex) { const c = global.document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), r = g.createRadialGradient(32, 32, 2, 32, 32, 31); r.addColorStop(0, 'rgba(92,86,82,.75)'); r.addColorStop(1, 'rgba(92,86,82,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64); puffTex = new THREE.CanvasTexture(c); }
    return new THREE.Sprite(new THREE.SpriteMaterial({ map: puffTex, transparent: true, depthWrite: false, opacity: 0 }));
  }
  let smokes = [];
  /** Soot laid over whatever a part is painted with, darkest low down where the fire was, on materials of its own. */
  function soot(root, tint) {
    const mine = new Map();
    root.traverse((o) => {
      if (!o.isMesh || !o.material || o.userData.sooty) return; o.userData = Object.assign({}, o.userData, { sooty: true });
      const one = (m) => { if (!mine.has(m)) { const c = m.clone(); c.onBeforeCompile = m.onBeforeCompile; c.customProgramCacheKey = m.customProgramCacheKey; if (c.color) { c.color.r *= tint[0]; c.color.g *= tint[1]; c.color.b *= tint[2]; } mine.set(m, c); } return mine.get(m); };
      o.material = Array.isArray(o.material) ? o.material.map(one) : one(o.material);
    });
  }
  /**
   * g: a finished building as world.js drew it; bounds: how big it is; o: { smoke }. Call once it is drawn, and again
   * when its sculpted model comes. What hangs on it leans with it; the boards lie on the ground round its door.
   */
  function damage(THREE, spec, g, bounds, o) {
    const S = spec.damage, { x0, x1, z0, z1, top } = bounds;
    for (const c of g.children) { if (c.userData.wreck) continue; soot(c, S.soot); c.rotation.z = S.leanDeg * D2R; c.position.y = -Math.sin(S.leanDeg * D2R) * (x1 - x0) * 0.25; }
    if (g.userData.wrecked) return; g.userData.wrecked = true;
    const W = new THREE.Group(); W.userData.wreck = true; g.add(W);
    const wood = ['#5B5047', '#463D36', '#6A5E52'].map((h) => { const m = new THREE.MeshStandardMaterial({ color: new THREE.Color(h), roughness: 1 }); if (m.color.convertSRGBToLinear) m.color.convertSRGBToLinear(); return m; });
    const wide = x1 - x0, mid = (x0 + x1) / 2;
    for (let k = 0; k < S.boards; k++) {
      const len = 1.1 + (k * 0.37) % 0.9, m = new THREE.Mesh(new THREE.BoxGeometry(len, 0.07, 0.2), wood[k % 3]), f = S.boards > 1 ? k / (S.boards - 1) - 0.5 : 0;
      m.position.set(mid + f * wide * 0.9, 0.06 + (k % 3) * 0.05, z1 + 0.5 + ((k * 7) % 5) * 0.22); m.rotation.set(0, k * 1.13, (k % 2) * 0.12); m.castShadow = m.receiveShadow = true; W.add(m);
    }
    /* two boards leant on the wall, and a prop to hold it up */
    for (const s of [-1, 1]) { const m = new THREE.Mesh(new THREE.BoxGeometry(0.16, Math.min(2.6, top * 0.7), 0.1), wood[1]); m.position.set(mid + s * wide * 0.33, Math.min(2.6, top * 0.7) / 2 - 0.05, z1 + 0.42); m.rotation.x = -0.3; m.castShadow = true; W.add(m); }
    if (o && o.smoke) { const P = Array.from({ length: 6 }, () => puff(THREE)); for (const p of P) W.add(p); smokes.push({ g, P, at: [mid + wide * 0.18, top * 0.72, (z0 + z1) / 2], t: 0 }); }
  }
  /** The smoke of every damaged building still in the scene. */
  function smoulder(dt) {
    smokes = smokes.filter((s) => s.g.parent);
    for (const s of smokes) { s.t += dt; s.P.forEach((p, k) => { const a = ((s.t / 6) + k / s.P.length) % 1; p.position.set(s.at[0] + Math.sin(a * 4 + k) * 0.35 + a * 0.9, s.at[1] + a * 4.2, s.at[2]); p.scale.setScalar(0.7 + a * 2.1); p.material.opacity = Math.sin(a * Math.PI) * 0.55; }); }
  }

  global.FolkScene = { create, damage, smoulder };
})(typeof window !== 'undefined' ? window : globalThis);
