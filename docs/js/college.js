/**
 * The University and the Library: two buildings you walk into, with experiments that work and books to read
 * (docs/art/sheets/university.md, library.md; design note 18). LIVE: components.json world.college.live;
 * ?college=off shuts both insides on one screen. Every word, place and figure is data/college.json.
 *
 * It gives the world page a hall of its own, as docs/js/observatory.js does, and walks it with the castle's walker
 * (docs/js/castle.js), since both have more than one room and the Library has a gallery. The two are building records
 * like any other (buildings.json), and a model whose `inside` is of kind `college` opens the house it names here.
 * The students and readers in the rooms are docs/js/crowd.js. Looks and lessons only: no experiment moves a resource.
 */
(function (global) {
  'use strict';
  const D2R = Math.PI / 180, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), lerp = (a, b, k) => a + (b - a) * k;

  /** Is it on? The switch, or ?college=on / off in the address. */
  function on(spec) {
    let asked = null; try { asked = new URLSearchParams(global.location.search).get('college'); } catch (e) { /* no address: a test */ }
    return asked === 'on' || (asked !== 'off' && !!(spec && spec.live));
  }

  /* ------------------------------------------------------------ the sums, kept apart from the drawing (tools/check-college.mjs) */

  /** The bladder's width when `p` of the air is left: what is in it spreads out as the push outside goes, until the skin is tight. */
  const bladder = (p) => clamp(Math.pow(p, -1 / 3), 1, 2.1);
  /** Mercury in a one-metre tube leaned `deg` from upright: metres along it, metres up, and whether it is full. */
  function mercury(deg, up = 0.76, long = 1) { const c = Math.cos(deg * D2R), along = up / c; return along >= long ? { along: long, up: long * c, full: true } : { along, up, full: false }; }
  /** One bean's way down `rows` pins: its turns, and the slot it ends in. */
  function bean(rows, rnd) { const way = []; let k = 0; for (let i = 0; i < rows; i++) { const r = rnd() < 0.5 ? 0 : 1; way.push(r); k += r; } return { way, slot: k }; }
  /** The lengths of two sticks' shadows, signed, when the sun is `sun` degrees from straight over the first and the ground turns `bend` between them. */
  const shadows = (sun, bend, tall) => [tall * Math.tan(sun * D2R), tall * Math.tan((sun + bend) * D2R)];
  function dice(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let q = Math.imul(a ^ (a >>> 15), 1 | a); q = (q + Math.imul(q ^ (q >>> 7), 61 | q)) ^ q; return ((q ^ (q >>> 14)) >>> 0) / 4294967296; }; }

  /* ------------------------------------------------------------ the hall */

  function create(THREE, opts) {
    const C = opts.raw.college, id = opts.spec.house, H = C.houses[id], LS = C.light, WD = C.words, V3 = THREE.Vector3;
    /* the people in the rooms (docs/js/crowd.js): you walk round them, and can talk to each */
    const folkAt = global.Crowd && H.crowd && global.Crowd.on(C.crowd) ? global.Crowd.place(H, C) : [], SPOTS = folkAt.length ? [...H.spots, ...global.Crowd.spots(folkAt, H, C)] : H.spots;
    const W = global.Castle.walker({ rooms: H.rooms, step: C.step, zones: H.zones, blocks: folkAt.length ? [...H.blocks, ...global.Crowd.blocks(folkAt, C)] : H.blocks, doors: H.doors });
    const rooms = new Map(H.rooms.map((r) => [r.id, r]));
    const scene = new THREE.Scene(), holder = new THREE.Group(), mat = new THREE.Matrix4(), inv = new THREE.Matrix4();
    holder.matrixAutoUpdate = false; scene.add(holder); scene.background = new THREE.Color(LS.night);
    const st = { ready: false, failed: false, wait: [], t: 0, day: 1, at: null, room: H.start, seen: new Set(), card: null, went: null };
    const N = {}, M = [], fires = [], lamps = [], people = {}, crowd = [];
    const flick = (t, s) => { const [b, a1, a2, a3] = LS.flicker; return b + a1 * Math.sin(t * 7.3 + s * 3.1) + a2 * Math.sin(t * 17.1 + s * 5.7) + a3 * Math.sin(t * 31.7 + s); };
    const start = () => { const [x, z] = H.enterAt, q = W.stand(x, z, 0, !!rooms.get(H.start).out); return { x, y: q ? q.y : 0, z, out: !!rooms.get(H.start).out, room: H.start }; };

    /* ---- light that is painted: flames, their glow */
    const paint = (cv) => { const t = new THREE.CanvasTexture(cv); if (THREE.sRGBEncoding) t.encoding = THREE.sRGBEncoding; return t; };
    const disc = (stops) => { const cv = document.createElement('canvas'); cv.width = cv.height = 64; const c = cv.getContext('2d'), g = c.createRadialGradient(32, 32, 0, 32, 32, 32); for (const [k, v] of stops) g.addColorStop(k, v); c.fillStyle = g; c.fillRect(0, 0, 64, 64); return paint(cv); };
    const glow = disc([[0, 'rgba(255,190,110,.9)'], [0.3, 'rgba(255,160,80,.35)'], [1, 'rgba(255,140,60,0)']]);
    const flame = (() => {
      const cv = document.createElement('canvas'); cv.width = 64; cv.height = 128; const c = cv.getContext('2d');
      for (const [w, h, col] of [[24, 104, 'rgba(255,120,30,.75)'], [16, 78, 'rgba(255,190,70,.9)'], [8, 48, 'rgba(255,244,200,1)']]) { c.fillStyle = col; c.beginPath(); c.moveTo(32, 122 - h); c.bezierCurveTo(32 + w * 1.3, 122 - h * 0.45, 32 + w, 122, 32, 122); c.bezierCurveTo(32 - w, 122, 32 - w * 1.3, 122 - h * 0.45, 32, 122 - h); c.fill(); }
      return paint(cv);
    })();
    const sprite = (map, x, y, z, w, h) => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false })); s.position.set(x, y, z); s.scale.set(w, h || w, 1); return s; };
    function fire(x, y, z, big, room) { const f = { room, seed: fires.length * 1.7, big, s: sprite(flame, x, y + big * 0.3, z, big * 0.62, big), g: sprite(glow, x, y + big * 0.25, z, big * 3.2) }; holder.add(f.g, f.s); fires.push(f); }

    const hemi = new THREE.HemisphereLight(LS.hemi.sky, LS.hemi.ground, 0.4); holder.add(hemi);
    const pool = Array.from({ length: opts.phone ? LS.pool.phone : LS.pool.desk }, () => { const l = new THREE.PointLight(LS.fire.colour, 0, LS.fire.distanceM, LS.fire.decay); holder.add(l); return l; });
    const sun = H.outside ? new THREE.DirectionalLight(LS.court.sun, 0) : null;
    if (sun) {
      sun.castShadow = !opts.phone; sun.shadow.mapSize.set(1024, 1024); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.03;
      Object.assign(sun.shadow.camera, { left: -11, right: 11, top: 13, bottom: -11, near: 1, far: 60 }); holder.add(sun, sun.target);
    }
    function surround() {
      if (!opts.renderer || !THREE.PMREMGenerator) return;
      try {
        const es = new THREE.Scene(), g = new THREE.SphereGeometry(10, 24, 12), top = new THREE.Color(LS.env.top), bot = new THREE.Color(LS.env.bottom), col = [], p = g.attributes.position;
        for (let i = 0; i < p.count; i++) { const k = (new V3().fromBufferAttribute(p, i).normalize().y + 1) / 2, c = bot.clone().lerp(top, k * k); col.push(c.r, c.g, c.b); }
        g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); es.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
        const pm = new THREE.PMREMGenerator(opts.renderer); scene.environment = pm.fromScene(es, 0.03).texture; pm.dispose();
      } catch (e) { /* no surround: the lights alone */ }
    }

    /* ---- what the model does not hold: the pieces that work */
    const std = (color, o) => new THREE.MeshStandardMaterial({ color: new THREE.Color(color).convertSRGBToLinear(), roughness: 0.6, metalness: 0, envMapIntensity: 0.4, ...(o || {}) });
    const glass = (o) => new THREE.MeshStandardMaterial({ color: 0xdfeeee, transparent: true, opacity: 0.2, roughness: 0.08, metalness: 0.1, envMapIntensity: 2.4, side: THREE.DoubleSide, depthWrite: false, ...(o || {}) });
    const lit = (color, opacity) => new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false });
    const mesh = (g, m, x, y, z, into) => { const o = new THREE.Mesh(g, m); o.position.set(x || 0, y || 0, z || 0); (into || holder).add(o); return o; };
    const part = (room) => { const g = new THREE.Group(); g.userData.room = room; holder.add(g); return g; };
    const cyl = (r, h, n) => new THREE.CylinderGeometry(r, r, h, n || 14);
    const brass = std('#b98a3c', { metalness: 0.85, roughness: 0.35, envMapIntensity: 1 }), dark = std('#2a2019'), parchment = std('#e6d7b2', { side: THREE.DoubleSide, roughness: 0.9 });
    /** A thin rod from a to b. */
    function rod(a, b, r, m, into) { const A = new V3(...a), B = new V3(...b), o = mesh(new THREE.CylinderGeometry(r, r, 1, 10, 1, true), m, 0, 0, 0, into); aim(o, A, B); return o; }
    function aim(o, A, B) { const d = B.clone().sub(A), n = d.length() || 1e-4; o.position.copy(A).addScaledVector(d, 0.5); o.scale.set(1, n, 1); o.quaternion.setFromUnitVectors(new V3(0, 1, 0), d.divideScalar(n)); }
    const parts = [], X = {};

    if (id === 'university') {
      /* 1: the glass jar, a tied bladder and a bell */
      X.pump = (() => {
        const g = part('air'), at = [-6.05, 1.1, 3.5]; g.position.set(...at);
        const line = [[0.25, 0], [0.25, 0.3], [0.235, 0.38], [0.18, 0.46], [0.09, 0.505], [0.03, 0.515]].map(([x, y]) => new THREE.Vector2(x, y));
        mesh(new THREE.LatheGeometry(line, 32), glass(), 0, 0, 0, g); mesh(new THREE.SphereGeometry(0.028, 14, 10), glass({ opacity: 0.45 }), 0, 0.54, 0, g);
        mesh(new THREE.TorusGeometry(0.252, 0.008, 8, 32), dark, 0, 0.006, 0, g).rotation.x = Math.PI / 2;
        const bag = mesh(new THREE.SphereGeometry(0.075, 22, 16), std('#d9b48a', { roughness: 0.45 }), -0.09, 0.09, 0.02, g), neck = mesh(new THREE.ConeGeometry(0.014, 0.05, 10), std('#b98f68'), -0.09, 0.18, 0.02, g);
        rod([0.11, 0, 0], [0.11, 0.33, 0], 0.005, brass, g); rod([0.11, 0.33, 0], [0.02, 0.33, 0], 0.005, brass, g);
        const bell = new THREE.Group(); bell.position.set(0.04, 0.33, 0); g.add(bell);
        mesh(new THREE.LatheGeometry([[0.008, 0], [0.024, -0.012], [0.03, -0.04], [0.042, -0.062]].map(([x, y]) => new THREE.Vector2(x, y)), 18), brass, 0, -0.01, 0, bell); mesh(new THREE.SphereGeometry(0.008, 8, 6), dark, 0, -0.07, 0, bell);
        const rings = [0, 1, 2].map(() => { const r = mesh(new THREE.TorusGeometry(0.05, 0.0025, 6, 28), lit('#ffd98a', 0.4), 0.04, 0.29, 0, g); return r; });
        const s = { air: 1, want: 1, turn: 0, spin: 0, tap: 0 };
        return { s, tick(dt, me) {
          s.air += (s.want - s.air) * Math.min(1, dt * (s.want > s.air ? 1.6 : 2.2)); s.turn += Math.min(s.spin, dt * 5.2); s.spin = Math.max(0, s.spin - dt * 5.2); s.tap = Math.max(0, s.tap - dt * 0.5);
          if (N['pump-wheel']) N['pump-wheel'].rotation.x = s.turn; if (N['pump-tap']) N['pump-tap'].rotation.x = Math.sin(Math.min(1, s.tap * 2) * Math.PI / 2) * 1.4;
          const w = bladder(s.air), k = (w - 1) / 1.1; bag.scale.set(w * lerp(1.12, 1, k), w * lerp(0.62, 1, k), w * lerp(0.92, 1, k)); bag.position.y = 0.075 * bag.scale.y + 0.003; neck.position.y = bag.position.y + 0.075 * bag.scale.y + 0.012;
          bell.rotation.z = Math.sin(st.t * 11) * 0.42; rings.forEach((r, i) => { const q = (st.t * 1.3 + i / 3) % 1; r.scale.setScalar(0.5 + q * 2.6); r.lookAt(me); r.material.opacity = 0.55 * (1 - q) * Math.pow(s.air, 1.3); });
        } };
      })();
      /* 2: two tubes of mercury in two dishes */
      X.tubes = (() => {
        const g = part('air'), hg = std('#c9ccd2', { metalness: 1, roughness: 0.12, envMapIntensity: 1.6 }), tube = glass({ opacity: 0.26 });
        const one = (x) => { const p = new THREE.Group(); p.position.set(x, 0.895, 0.93); g.add(p); const t = mesh(new THREE.CylinderGeometry(0.0145, 0.0145, 1, 14, 1, true), tube, 0, 0.5, 0, p); mesh(new THREE.SphereGeometry(0.0145, 14, 8, 0, 6.3, 0, Math.PI / 2), tube, 0, 1, 0, p); t.renderOrder = 2; const c = mesh(new THREE.CylinderGeometry(0.0105, 0.0105, 1, 12), hg, 0, 0, 0, p); mesh(new THREE.CylinderGeometry(0.066, 0.066, 0.008, 22), hg, x, 0.9, 0.93, g); return { p, c }; };
        const a = one(-5.72), b = one(-5.02), line = mesh(new THREE.BoxGeometry(1.86, 0.006, 0.004), new THREE.MeshBasicMaterial({ color: 0xa33b26 }), -5.35, 0.895 + 0.76, 1.142, g); line.visible = true;
        const s = { lean: 0, want: 0 }, fill = (q, len) => { q.c.scale.y = len; q.c.position.y = len / 2; };
        fill(b, 0.76);
        return { s, tick(dt) { s.lean += (s.want - s.lean) * Math.min(1, dt * 7); a.p.rotation.z = s.lean * D2R; fill(a, mercury(s.lean).along); } };
      })();
      /* 3: the beam, the prism, the band of colours, and white again */
      X.prism = (() => {
        const g = part('dark'), hole = new V3(7.22, 2.3, 2), P = new V3(5.75, 1.262, 2), wall = 3.325, table = 0.875, d = P.clone().sub(hole).normalize();
        const tri = new THREE.Shape(); tri.moveTo(-0.052, -0.03); tri.lineTo(0.052, -0.03); tri.lineTo(0, 0.06); tri.closePath();
        const prism = mesh(new THREE.ExtrudeGeometry(tri, { depth: 0.19, bevelEnabled: false }), glass({ opacity: 0.5 }), 0, 0, -0.095); g.add(prism); prism.position.set(P.x, P.y, P.z - 0.095);
        const cover = mesh(cyl(0.05, 0.02, 18), brass, 7.215, 2.3, 2, g); cover.rotation.z = Math.PI / 2;
        const spotTex = disc([[0, 'rgba(255,255,255,1)'], [0.55, 'rgba(255,252,240,.95)'], [0.75, 'rgba(255,240,210,.35)'], [1, 'rgba(255,240,210,0)']]);
        const beam = new THREE.Group(), core = rod(hole.toArray(), P.toArray(), 0.014, lit('#fff3d8', 0.55), beam), haze = rod(hole.toArray(), P.toArray(), 0.034, lit('#ffe9bd', 0.16), beam); g.add(beam);
        const k = (P.y - table) / -d.y, foot = P.clone().addScaledVector(d, k), on = [rod(P.toArray(), foot.toArray(), 0.014, lit('#fff3d8', 0.5), g), rod(P.toArray(), foot.toArray(), 0.034, lit('#ffe9bd', 0.14), g)];
        const spot = mesh(new THREE.PlaneGeometry(0.19, 0.13), new THREE.MeshBasicMaterial({ map: spotTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }), foot.x, table + 0.004, foot.z, g); spot.rotation.x = -Math.PI / 2; on.push(spot);
        /* the colours, red to violet, bottom to top */
        const HUES = ['#ff2a12', '#ff7a10', '#ffd21a', '#4ddf3a', '#22b8e8', '#3558ff', '#8a2be2'], y0 = 1.3, y1 = 1.86, mid = 1.52;
        const cv = document.createElement('canvas'); cv.width = 32; cv.height = 256; const c = cv.getContext('2d'), gr = c.createLinearGradient(0, 256, 0, 0); gr.addColorStop(0, '#000'); HUES.forEach((h, i) => gr.addColorStop(0.07 + (i / 6) * 0.86, h)); gr.addColorStop(1, '#000'); c.fillStyle = gr; c.fillRect(0, 0, 32, 256);
        const side = c.createLinearGradient(0, 0, 32, 0); side.addColorStop(0, '#000'); side.addColorStop(0.2, 'rgba(0,0,0,0)'); side.addColorStop(0.8, 'rgba(0,0,0,0)'); side.addColorStop(1, '#000'); c.fillStyle = side; c.fillRect(0, 0, 32, 256);
        const band = mesh(new THREE.PlaneGeometry(0.2, 0.68), new THREE.MeshBasicMaterial({ map: paint(cv), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }), wall, (y0 + y1) / 2, 2, g); band.rotation.y = Math.PI / 2;
        const white = mesh(new THREE.PlaneGeometry(0.24, 0.24), new THREE.MeshBasicMaterial({ map: spotTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }), wall + 0.004, mid, 2, g); white.rotation.y = Math.PI / 2;
        const halo = sprite(glow, wall + 0.1, mid, 2, 1.7); g.add(halo);
        const fan = HUES.map((h, i) => ({ y: lerp(y0, y1, 0.06 + (i / 6) * 0.88), a: rod(P.toArray(), [wall, 1.5, 2], 0.011, lit(h, 0.26), g), b: rod([4.35, 1.4, 2], [wall, mid, 2], 0.011, lit(h, 0.26), g) }));
        const s = { stage: 0, p: 0, l: 0, o: 0 }, lensAt = 4.35, rest = 3.05;
        return { s, tick(dt) {
          const go = (key, to) => { s[key] += (to - s[key]) * Math.min(1, dt * 3.2); return s[key]; }, sunny = st.day > 0.3, o = go('o', s.stage > 0 ? 1 : 0), p = go('p', s.stage > 1 ? 1 : 0), l = go('l', s.stage > 2 ? 1 : 0), li = sunny ? o : 0;
          cover.position.y = 2.3 + 0.11 * o; prism.position.z = P.z - 0.095 + 0.0 * p; prism.position.y = P.y + 0.13 * (1 - p); prism.rotation.z = (1 - p) * 1.2;
          beam.visible = li > 0.05; core.material.opacity = 0.55 * li; haze.material.opacity = 0.16 * li;
          const thru = li * clamp(1 - p * 2.2, 0, 1), col = li * clamp(p * 2 - 1, 0, 1), join = clamp(l * 1.4 - 0.4, 0, 1);
          on[0].visible = on[1].visible = on[2].visible = thru > 0.02; on[0].material.opacity = 0.5 * thru; on[1].material.opacity = 0.14 * thru; on[2].material.opacity = thru;
          band.visible = col > 0.02 && join < 0.98; band.material.opacity = col * (1 - join); white.visible = col > 0.02 && join > 0.02; white.material.opacity = col * join; halo.visible = col > 0.02; halo.material.opacity = 0.22 * col; halo.material.color.set(join > 0.5 ? '#fff2d8' : '#e8c8ff');
          const f = (P.x - lensAt) / (P.x - wall);
          for (const q of fan) { const yl = lerp(P.y, q.y, f), end = lerp(q.y, mid, join); q.a.visible = q.b.visible = col > 0.02; q.a.material.opacity = q.b.material.opacity = 0.26 * col; aim(q.a, P, new V3(lensAt, yl, 2)); aim(q.b, new V3(lensAt, yl, 2), new V3(wall, end, 2)); }
          if (N.lens) N.lens.position.z = lerp(rest, 2, l);
        } };
      })();
      /* 4: two swan-necked flasks */
      X.flasks = (() => {
        const g = part('hall'), curve = new THREE.CatmullRomCurve3([[0, 0.12, 0], [0.01, 0.2, 0], [0.06, 0.27, 0], [0.14, 0.27, 0], [0.2, 0.19, 0], [0.25, 0.135, 0], [0.31, 0.15, 0], [0.36, 0.2, 0]].map((p) => new V3(...p)));
        const one = (x) => {
          const q = new THREE.Group(); q.position.set(x, 0.935 + 0.118, -5.25); g.add(q);
          mesh(new THREE.SphereGeometry(0.12, 26, 18), glass({ opacity: 0.24 }), 0, 0, 0, q).renderOrder = 2;
          const broth = mesh(new THREE.SphereGeometry(0.112, 26, 12, 0, 6.3, Math.PI * 0.46, Math.PI * 0.54), new THREE.MeshStandardMaterial({ transparent: true, opacity: 0.72, roughness: 0.25, envMapIntensity: 0.8 }), 0, 0, 0, q), top = mesh(new THREE.CircleGeometry(0.1108, 26), broth.material, 0, 0.0138, 0, q); top.rotation.x = -Math.PI / 2;
          const neck = mesh(new THREE.TubeGeometry(curve, 44, 0.014, 10, false), glass({ opacity: 0.36 }), 0, 0, 0, q), stub = mesh(new THREE.CylinderGeometry(0.015, 0.022, 0.05, 12, 1, true), glass({ opacity: 0.36 }), 0, 0.135, 0, q);
          const mould = new THREE.Group(); q.add(mould); for (let i = 0; i < 9; i++) { const a = i * 2.4, r = 0.02 + (i % 4) * 0.021, m = mesh(new THREE.SphereGeometry(0.012 + (i % 3) * 0.006, 8, 6), std(i % 2 ? '#8b9a72' : '#d8d6c4', { roughness: 1 }), Math.cos(a) * r, 0.018, Math.sin(a) * r, mould); m.scale.y = 0.35; }
          return { q, broth, neck, stub, mould, k: 0, off: false, x };
        };
        const list = [one(0.15), one(1.2)], bit = mesh(new THREE.TubeGeometry(curve, 30, 0.014, 8, false), glass({ opacity: 0.36 }), 0.3, 0.7, -4.98, g); bit.rotation.x = Math.PI / 2; bit.scale.setScalar(0.85); bit.position.set(0.2, 0.9, -5.02);
        const clear = new THREE.Color('#d8923a').convertSRGBToLinear(), off = new THREE.Color('#8a8a5c').convertSRGBToLinear(), s = { snapped: null, weeks: 0, list };
        return { s, tick(dt) { list.forEach((f, i) => { const bad = s.snapped === i && s.weeks > 0; f.k += ((bad ? 1 : 0) - f.k) * Math.min(1, dt * (bad ? 0.9 : 6)); f.neck.visible = s.snapped !== i; f.stub.visible = s.snapped === i; f.broth.material.color.copy(clear).lerp(off, f.k); f.broth.material.opacity = 0.62 + 0.36 * f.k; f.mould.visible = f.k > 0.15; f.mould.scale.setScalar(Math.max(0.01, f.k)); }); bit.visible = s.snapped !== null; if (s.snapped !== null) bit.position.x = s.snapped ? 1.1 : 0.2; } };
      })();
      /* 5: beans through pins */
      X.beans = (() => {
        const g = part('hall'), x0 = -5.2, wide = 1.4, z = -7.755, top = 2.06, low = 1.12, floor = 0.43, MOST = 620, size = 0.0155, rnd = dice(1874);
        const pinG = new THREE.CylinderGeometry(0.0065, 0.0065, 0.05, 8), pin = new THREE.InstancedMesh(pinG, brass, 120), wallM = new THREE.InstancedMesh(new THREE.BoxGeometry(0.008, low - floor - 0.03, 0.05), std('#6b4426'), 17), beans = new THREE.InstancedMesh(new THREE.SphereGeometry(size, 10, 8), std('#7a2f1c', { roughness: 0.35, envMapIntensity: 0.8 }), MOST);
        for (const m of [pin, wallM, beans]) { m.frustumCulled = false; g.add(m); }
        const curveM = new THREE.LineBasicMaterial({ color: 0xa33b26 }); let line = null;
        const s = { rows: 10, list: [], slots: [], last: null, down: 0 }, m4 = new THREE.Matrix4(), qx = new THREE.Quaternion().setFromAxisAngle(new V3(1, 0, 0), Math.PI / 2), one = new V3(1, 1, 1);
        const gap = () => wide / (s.rows + 1), dy = () => (top - low) / s.rows;
        function lay(rows) {
          s.rows = rows; s.list = []; s.slots = new Array(rows + 1).fill(0); s.last = null; s.down = 0; let n = 0;
          for (let r = 0; r < rows; r++) for (let i = 0; i <= r; i++) { m4.compose(new V3(-4.5 + (i - r / 2) * gap(), top - r * dy(), z), qx, one); pin.setMatrixAt(n++, m4); }
          pin.count = n; pin.instanceMatrix.needsUpdate = true; wallM.count = rows;
          for (let i = 0; i < rows; i++) { m4.makeTranslation(x0 + (i + 1) * gap(), (floor + low - 0.03) / 2, z); wallM.setMatrixAt(i, m4); } wallM.instanceMatrix.needsUpdate = true; beans.count = 0; if (line) { g.remove(line); line = null; }
        }
        /** Where the nth bean in slot k rests: rows of them, the heap squeezed a little if it would not fit. */
        function rest(k, n) { const per = Math.max(1, Math.floor((gap() - 0.012) / (size * 2))), fit = Math.min(size * 1.75, (low - floor - 0.05) / Math.ceil(Math.max(...s.slots, 1) / per)), c = n % per, r = Math.floor(n / per); return [x0 + (k + 0.5) * gap() + (c - (per - 1) / 2) * size * 2 + (r % 2 ? 0.004 : -0.004), floor + size + r * fit, z + ((n * 7) % 3 - 1) * 0.006]; }
        function pour(n) {
          const from = Math.max(st.t, ...s.list.slice(-1).map((b) => b.t0)), step = n > 100 ? 0.022 : n > 1 ? 0.06 : 0;
          for (let i = 0; i < n && s.list.length < MOST; i++) { const b = bean(s.rows, rnd); b.nth = s.slots[b.slot]++; b.t0 = from + 0.05 + i * step; s.list.push(b); s.last = b; }
          const N0 = s.list.length; if (line) g.remove(line); line = null;
          if (N0 >= 100) { const per = Math.max(1, Math.floor((gap() - 0.012) / (size * 2))), fit = Math.min(size * 1.75, (low - floor - 0.05) / Math.ceil(Math.max(...s.slots, 1) / per)), pts = []; let c = 1; for (let k = 0; k <= s.rows; k++) { pts.push(new V3(x0 + (k + 0.5) * gap(), Math.min(low + 0.02, floor + size + (N0 * c / 2 ** s.rows / per) * fit), z + 0.04)); c = c * (s.rows - k) / (k + 1); } line = new THREE.Line(new THREE.BufferGeometry().setFromPoints(new THREE.CatmullRomCurve3(pts).getPoints(60)), curveM); line.visible = false; g.add(line); }
        }
        lay(10);
        return { s, lay, pour, tick() {
          const T = 0.085, n = s.list.length; let down = 0;
          for (let i = 0; i < n; i++) {
            const b = s.list[i], t = (st.t - b.t0) / T; let x, y, zz = z;
            if (t < 0) { x = -4.5 + Math.sin(i * 1.7) * 0.03; y = 2.3 + (i % 5) * 0.012; zz = z; if (t < -14) y = -5; }
            else if (t < s.rows) { const r = Math.floor(t), f = t - r; let k = 0; for (let j = 0; j < r; j++) k += b.way[j]; const xa = -4.5 + (k - r / 2) * gap(), xb = -4.5 + (k + b.way[r] - (r + 1) / 2) * gap(); x = lerp(xa, xb, f); y = top - r * dy() + 0.022 + 0.03 * Math.sin(f * Math.PI) - f * dy(); }
            else { const R = rest(b.slot, b.nth), f = Math.min(1, (t - s.rows) / 3); x = lerp(x0 + (b.slot + 0.5) * gap(), R[0], f); y = lerp(low, R[1], f * f); zz = R[2]; if (f === 1) down++; }
            m4.makeTranslation(x, y, zz); beans.setMatrixAt(i, m4);
          }
          beans.count = n; if (n && down < n + 1) beans.instanceMatrix.needsUpdate = true; s.moving = down < n; s.down = down; if (line) line.visible = down === n;
        } };
      })();
      /* 6: two sticks, on flat ground and on bent, and the noon stone's own shadow */
      X.strip = (() => {
        const g = part('court'), zA = 1.62, zB = 2.18, wide = 0.2, tall = 0.12, N0 = 24, geo = new THREE.PlaneGeometry(1, 1, 1, N0), sheet = mesh(geo, std('#c99a4a', { metalness: 0.6, roughness: 0.4, side: THREE.DoubleSide, envMapIntensity: 0.9 }), 0, 0, 0, g); sheet.receiveShadow = false;
        const stick = () => mesh(cyl(0.006, tall, 8), dark, 0, 0, 0, g), A = stick(), B = stick(), shade = () => { const m = mesh(new THREE.PlaneGeometry(0.014, 1, 1, 10), new THREE.MeshBasicMaterial({ color: 0x17110b, transparent: true, opacity: 0.78, side: THREE.DoubleSide }), 0, 0, 0, g); m.frustumCulled = false; return m; }, sA = shade(), sB = shade();
        const lamp = sprite(glow, 2.47, 2, 1.62, 0.36); g.add(lamp); const ball = mesh(new THREE.SphereGeometry(0.035, 16, 12), new THREE.MeshBasicMaterial({ color: 0xffe9a8 }), 0, 0, 0, g);
        const ray = [rod([0, 0, 0], [0, 1, 0], 0.0022, lit('#ffd98a', 0.5), g), rod([0, 0, 0], [0, 1, 0], 0.0022, lit('#ffd98a', 0.5), g)];
        const post = mesh(cyl(0.014, 1, 10), std('#c99a4a', { metalness: 0.6, roughness: 0.4, envMapIntensity: 0.9 }), 2.47, 1, zA, g);   // the strip is held up here, and lifts as it bends
        const BEND = 40, s = { k: 0, want: 0, time: 0, bend: 0 };   // time -1 morning to 1 evening; bend: degrees between the sticks just now
        /** The strip at z: its height, and how far it leans there. Stick A stands where it is level. */
        const ground = (z) => { const a = ((z - zA) / (zB - zA)) * BEND * D2R * s.k, R = s.k > 0.01 ? (zB - zA) / (BEND * D2R * s.k) : 0; return s.k > 0.01 ? { z: zA + R * Math.sin(a), y: 1.03 + 0.36 * s.k - R * (1 - Math.cos(a)), a } : { z, y: 1.03, a: 0 }; };
        const noon = mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ color: 0x17110b, transparent: true, opacity: 0.85, depthWrite: false }), 0, 0.092, 0.3, g); noon.rotation.order = 'YXZ';
        return { s, tick(dt, me, ctx) {
          s.k += (s.want - s.k) * Math.min(1, dt * 3); s.bend = BEND * s.k; const p = geo.attributes.position;
          for (let i = 0; i <= N0; i++) { const q = ground(lerp(1.36, 2.44, i / N0)); p.setXYZ(i * 2, 2.47 - wide / 2, q.y, q.z); p.setXYZ(i * 2 + 1, 2.47 + wide / 2, q.y, q.z); } p.needsUpdate = true; geo.computeVertexNormals();
          const top = ground(zA).y; post.scale.y = top - 0.94; post.position.y = (top + 0.94) / 2;
          const tilt = s.time * 38, up = new V3(0, Math.cos(tilt * D2R), Math.sin(-tilt * D2R));
          [[A, sA, zA], [B, sB, zB]].forEach(([o, m, z0], i) => {
            const q = ground(z0), n = new V3(0, Math.cos(q.a), Math.sin(q.a)), foot = new V3(2.47, q.y, q.z); o.position.copy(foot).addScaledVector(n, tall / 2); o.quaternion.setFromUnitVectors(new V3(0, 1, 0), n);
            const tip = foot.clone().addScaledVector(n, tall), len = shadows(tilt, q.a / D2R, tall)[1], a = m.geometry.attributes.position;
            for (let j = 0; j <= 10; j++) { const r = ground(clamp(z0 + len * (j / 10), 1.36, 2.44)); a.setXYZ(j * 2, 2.47 - 0.007, r.y + 0.004, r.z); a.setXYZ(j * 2 + 1, 2.47 + 0.007, r.y + 0.004, r.z); } a.needsUpdate = true;
            aim(ray[i], tip, tip.clone().addScaledVector(up, 0.62));
          });
          ball.position.set(2.47, 1.2, 1.9).addScaledVector(up, 0.82); lamp.position.copy(ball.position);
          /* the noon stone: the real sun of the hour, the rod 1.53 m over the stone, its shadow no longer than the ring */
          const d = ctx && ctx.sunDir ? ctx.sunDir.clone().transformDirection(inv) : null; noon.visible = !!d && d.y > 0.05 && st.day > 0.3;
          if (noon.visible) { const flat = Math.hypot(d.x, d.z), long = Math.min(1.33, 1.5 * flat / d.y), yaw = Math.atan2(-d.x, -d.z); noon.scale.set(0.07, Math.max(0.02, long), 1); noon.rotation.set(-Math.PI / 2, 0, 0); noon.rotation.y = yaw + Math.PI; noon.position.set(Math.sin(yaw) * long / 2, 0.093, 0.3 + Math.cos(yaw) * long / 2); }
        } };
      })();
    } else {
      /* the page you ink, and where it hangs */
      X.letter = (() => {
        const cv = document.createElement('canvas'); cv.width = 360; cv.height = 480; const c = cv.getContext('2d'), tex = paint(cv), s = { done: 0, k: 0, hung: false };
        const STROKES = [[[92, 236], [146, 74], 12], [[146, 74], [206, 236], 26], [[112, 178], [184, 178], 9]];
        function draw() {
          c.fillStyle = '#ead9b0'; c.fillRect(0, 0, 360, 480); c.fillStyle = '#e2cd9d'; for (let i = 0; i < 90; i++) c.fillRect((i * 97) % 360, (i * 53) % 480, 5, 2);
          c.fillStyle = '#4a3826'; for (let l = 0; l < 13; l++) { const y = 70 + l * 29, from = l < 6 ? 236 : 44; let x = from; for (let w = 0; x < 312; w++) { const n = 12 + ((l * 7 + w * 11) % 24); if (x + n > 318) break; c.globalAlpha = 0.75; c.fillRect(x, y, n, 7); x += n + 8; } } c.globalAlpha = 1;
          c.strokeStyle = '#b89a62'; c.lineWidth = 2; c.strokeRect(48, 56, 178, 196); c.setLineDash([5, 6]); c.lineCap = 'round'; for (const [a, b] of STROKES) { c.beginPath(); c.moveTo(...a); c.lineTo(...b); c.stroke(); } c.setLineDash([]);
          if (s.done >= 3 && s.k >= 1) { c.fillStyle = 'rgba(163,59,38,.16)'; c.fillRect(50, 58, 174, 192); }
          c.strokeStyle = '#8f2a18'; STROKES.forEach(([a, b, w], i) => { const k = i < s.done - 1 ? 1 : i === s.done - 1 ? s.k : 0; if (!k) return; c.lineWidth = w; c.beginPath(); c.moveTo(...a); c.lineTo(lerp(a[0], b[0], k), lerp(a[1], b[1], k)); c.stroke(); });
          tex.needsUpdate = true;
        }
        const m = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.9, envMapIntensity: 0.4, side: THREE.DoubleSide }); tex.anisotropy = 4;
        const g = part('copy'), page = mesh(new THREE.PlaneGeometry(0.3, 0.4), m, -6.2, 0.812, 1.35, g), hung = mesh(new THREE.PlaneGeometry(0.3, 0.4), m, -5.42, 2.2, 0.955, g), quill = new THREE.Group(); g.add(quill);
        page.rotation.set(-Math.PI / 2, 0, Math.PI); hung.rotation.y = Math.PI; hung.visible = false;
        const vane = mesh(new THREE.PlaneGeometry(0.035, 0.17), std('#efe8d8', { side: THREE.DoubleSide }), 0, 0.17, 0, quill); vane.scale.x = 1; rod([0, 0, 0], [0, 0.25, 0], 0.0025, std('#d9cba6'), quill); quill.rotation.set(-0.5, 0, -0.45);
        const at = (u, v) => [-6.2 - (u / 360 - 0.5) * 0.3, 0.816, 1.35 - (v / 480 - 0.5) * 0.4];
        draw();
        return { s, draw, tick(dt) {
          if (s.done && s.k < 1) { s.k = Math.min(1, s.k + dt * 1.1); draw(); }
          page.visible = !s.hung; hung.visible = s.hung; const q = STROKES[Math.max(0, s.done - 1)], p = s.done && !s.hung && s.k < 1 ? at(lerp(q[0][0], q[1][0], s.k), lerp(q[0][1], q[1][1], s.k)) : [-6.46, 0.822, 1.3]; quill.position.set(...p);
        } };
      })();
      /* the great map: the game's own Earth */
      X.map = (() => { const g = part('maps'), m = new THREE.MeshStandardMaterial({ color: 0xe0cda6, roughness: 0.95, envMapIntensity: 0.4 }); const o = mesh(new THREE.PlaneGeometry(3.0, 1.82), m, 9.118, 1.92, 0, g); o.rotation.y = -Math.PI / 2; new THREE.TextureLoader().load(`${opts.base}../college/great-map.jpg`, (t) => { if (THREE.sRGBEncoding) t.encoding = THREE.sRGBEncoding; t.anisotropy = 8; m.map = t; m.color.set(0xffffff); m.needsUpdate = true; }); return { s: {}, tick() {} }; })();
    }
    for (const x of Object.values(X)) parts.push(x);

    /* ---- the models */
    const got = (url) => new Promise((ok, no) => new THREE.GLTFLoader().load(url, ok, undefined, no));
    function dressIn(root) {
      root.updateMatrixWorld(true);
      root.traverse((o) => { if (o.name) N[o.name] = o; if (!o.isMesh) return; o.castShadow = o.receiveShadow = false; if (o.material) o.material.envMapIntensity = LS.env[o.material.name] === undefined ? 0.4 : LS.env[o.material.name]; });
      const hearth = /^flame_story_/;
      for (const [k, o] of Object.entries(N)) {
        const m = /^(flame|candle)_([a-z]+)_/.exec(k); if (!m) continue; const at = o.position.toArray(), big = m[1] === 'flame' ? (hearth.test(k) ? 0.62 : 0.4) : 0.13;
        fire(...at, big, m[2]); if (m[1] === 'flame') lamps.push({ room: m[2], at: [at[0], at[1] + 0.3, at[2]], big: hearth.test(k) ? LS.hearthTimes : 1, seed: lamps.length * 2.1 }); else lamps.push({ room: m[2], at: [at[0], at[1] + 0.2, at[2]], big: 0.42, seed: lamps.length * 2.1 });
      }
      for (const [k, o] of Object.entries(N)) if (k.startsWith('glass_')) o.traverse((q) => { if (q.isMesh) { q.material = new THREE.MeshBasicMaterial({ map: q.material.map, side: THREE.DoubleSide, vertexColors: !!q.geometry.attributes.color }); M.push(q.material); } });
      for (const [room, x, y, z] of LS.windows.list) if (rooms.has(room)) lamps.push({ room, at: [x, y, z], day: true });
      if (N.room_court) N.room_court.traverse((o) => { if (o.isMesh) o.receiveShadow = o.castShadow = true; });
      holder.add(root);
    }
    function dressOut(root) {
      root.traverse((o) => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; if (o.material) o.material.envMapIntensity = 0.35; } }); st.out = root; holder.add(root);
    }
    /** People are painted for the open world's light; in here the light is worked out the long way (docs/js/castle.js turned). */
    function indoorCloth(g) {
      const had = new Map(), of = (m) => {
        if (had.has(m)) return had.get(m); const hex = m.userData.hex, k = new THREE.MeshStandardMaterial({ map: m.map || null, bumpMap: m.bumpMap || null, bumpScale: m.bumpScale, roughness: m.roughness, metalness: m.metalness, side: m.side, vertexColors: !!m.vertexColors });
        k.color.copy(m.color); if (hex === undefined) k.color.convertSRGBToLinear(); else { const c = new THREE.Color(hex), most = Math.max(c.r, c.g, c.b) || 1, by = Math.max(m.color.r, m.color.g, m.color.b) / most; k.color.copy(c.convertSRGBToLinear()).multiplyScalar(by); } had.set(m, k); return k;
      };
      g.traverse((o) => { if (o.isMesh) o.material = Array.isArray(o.material) ? o.material.map(of) : of(o.material); });
    }
    function folk(peopleId) {
      const X = opts.TownLife.extras && opts.TownLife.extras();   // the finished people of a crowd (components.json personModel.heroes.extras), or null while they are off
      for (const q of H.people) {
        if (people[q.id]) { holder.remove(people[q.id]); delete people[q.id]; }
        try {
          const real = X ? { dress: X.people.includes(peopleId) && X.named[q.id] ? { model: X.named[q.id] } : null, onHero: (root) => { for (const c of [...root.parent.children]) if (c.isMesh) root.parent.remove(c); } } : { built: true };   // no team's ring in here
          const g = opts.TownLife.person(THREE, { people: peopleId, role: q.role, seed: q.seed, ...real }); g.position.set(...q.at); g.rotation.y = q.yaw * D2R; g.userData.room = q.room; if (!g.userData.hero) indoorCloth(g); holder.add(g); people[q.id] = g;
        } catch (e) { /* nobody in today */ }
      }
      for (const g of crowd.splice(0)) { holder.remove(g); g.traverse((o) => { if (o.isMesh && o.geometry.type === 'BufferGeometry') o.geometry.dispose(); }); }
      st.make = folkAt.length ? global.Crowd.maker(THREE, { TownLife: opts.TownLife, BodyForm: global.BodyForm, crowd: C.crowd, shade: disc([[0, 'rgba(12,7,3,.62)'], [0.45, 'rgba(12,7,3,.4)'], [1, 'rgba(12,7,3,0)']]), people: peopleId, peoples: opts.raw.peoples.peoples }) : null;
      show(st.room);
    }
    /** The next of the crowd, one a frame so that the page never stops for them all at once. */
    function nextOne() {
      const i = crowd.length; if (!st.make || i >= folkAt.length) return;
      try { const g = st.make(folkAt[i], i + H.crowd.length * 5); g.visible = st.seen.has(folkAt[i].room); holder.add(g); crowd.push(g); } catch (e) { st.make = null; st.crowdWhy = String(e && e.message); }
    }
    /** Only the room you are in and those you can see from it are drawn; the court is seen with the whole outside round it. */
    function show(room) {
      const r = rooms.get(room); if (!r) return; st.room = room; st.seen = new Set(r.out ? [room] : [room, ...(r.sees || [])]);
      for (const [k, o] of Object.entries(N)) { const m = /^(?:room|glass)_([a-z]+)$/.exec(k); if (m) o.visible = st.seen.has(m[1]); }
      if (N['pump-wheel']) N['pump-wheel'].visible = N['pump-tap'].visible = st.seen.has('air'); if (N.lens) N.lens.visible = st.seen.has('dark');
      if (st.out) st.out.visible = !!r.out; if (sun) sun.visible = !!r.out;
      for (const o of holder.children) if (o.userData.room) o.visible = st.seen.has(o.userData.room);
      for (const f of fires) f.s.visible = f.g.visible = st.seen.has(f.room);
    }

    (async () => {
      surround();
      try {
        const base = `${opts.base}../college/`, all = await Promise.all([got(`${base}${H.model}.glb`), H.outside ? got(`${opts.base}${H.outside}.glb`) : null]);
        dressIn(all[0].scene); if (all[1]) dressOut(all[1].scene); st.ready = true; folk(opts.people); show(H.start); const w = st.wait; st.wait = []; for (const f of w) f();
      } catch (e) { st.failed = true; st.why = String(e && e.message); const w = st.wait; st.wait = []; for (const f of w) f(); }
    })();

    /* ---- the frame */
    function update(dt, ctx) {
      dt = Math.min(dt, 0.1); st.t += dt; if (!st.ready) return; nextOne();
      const day = st.day = clamp(ctx.light === undefined ? 1 : ctx.light, 0, 1) * (1 - 0.35 * (ctx.overcast || 0)), r = rooms.get(st.room);
      inv.copy(holder.matrix).invert(); const me = ctx.camera.position.clone().applyMatrix4(inv);
      if (r.out) {
        hemi.color.set(LS.sky); hemi.groundColor.set(LS.hemi.ground); hemi.intensity = lerp(LS.court.skyNight, LS.court.skyAt, day); const d = ctx.sunDir ? ctx.sunDir.clone().transformDirection(inv) : new V3(0.4, 0.8, 0.3); if (d.y < 0.12) d.set(0.35, 0.8, 0.25).normalize();
        sun.position.copy(d).multiplyScalar(30); sun.target.position.set(0, 0, 0); sun.color.set(day > 0.25 ? LS.court.sun : LS.court.moon); sun.intensity = day > 0.25 ? LS.court.sunAt * day : 0.22;
      } else { hemi.color.set(LS.hemi.sky); hemi.groundColor.set(LS.hemi.ground); hemi.intensity = r.fill * (0.45 + 0.55 * day) * (r.id === 'dark' && X.prism ? lerp(1, LS.darkShut, X.prism.s.o) : 1); }
      scene.background.copy(new THREE.Color(LS.night).lerp(new THREE.Color(LS.sky), day));
      const near = lamps.filter((l) => st.seen.has(l.room)).map((l) => ({ l, d: Math.hypot(l.at[0] - me.x, (l.at[1] - me.y) * 1.2, l.at[2] - me.z) + (l.room === st.room ? 0 : 5) - (l.big > 1 ? 3 : 0) + (l.big < 1 ? 1.2 : 0) })).sort((a, b) => a.d - b.d);
      pool.forEach((p, i) => {
        const q = near[i]; if (!q || r.out) { p.intensity = 0; return; } const l = q.l; p.position.set(...l.at); const fade = i === pool.length - 1 && near[i + 1] ? clamp((near[i + 1].d - q.d) / 1.5, 0.15, 1) : 1, dim = r.id === 'dark' && X.prism ? lerp(1, LS.darkShut, X.prism.s.o) : 1;
        if (l.day) { p.color.set(LS.window.colour); p.intensity = LS.window.intensity * day * fade * dim; p.distance = LS.window.distanceM; } else { p.color.set(LS.fire.colour); p.intensity = LS.fire.intensity * (l.big || 1) * flick(st.t, l.seed) * fade * dim; p.distance = LS.fire.distanceM * (l.big < 1 ? 0.6 : 1); }
      });
      for (const m of M) m.color.setScalar(LS.glass.night + (LS.glass.day - LS.glass.night) * day);
      for (const f of fires) { if (!f.s.visible) continue; const k = flick(st.t, f.seed); f.s.scale.set(f.big * 0.62 * (0.9 + 0.12 * k), f.big * (0.78 + 0.24 * k), 1); f.g.material.opacity = 0.5 * k; }
      for (const x of parts) x.tick(dt, me, ctx);
      for (const g of Object.values(people)) if (g.visible && opts.TownLife.animate) opts.TownLife.animate(g, { walking: false }, dt);
      for (const g of crowd) if (g.visible) global.Crowd.live(g, me, st.t, dt);
      if (st.card) { const a = st.card.x.at; if (Math.hypot(a[0] - me.x, a[2] - me.z) > (st.card.x.m || C.reach.m) + 1.2) close(); else if (st.card.live) st.card.live(); }
    }
    function render(renderer, camera) {
      const tm = renderer.toneMapping, te = renderer.toneMappingExposure, sh = renderer.shadowMap.enabled; if (THREE.ACESFilmicToneMapping !== undefined) { renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = LS.exposure; }
      if (sun && sun.visible && !opts.phone) { renderer.shadowMap.enabled = true; const a = renderer.shadowMap.autoUpdate; renderer.shadowMap.autoUpdate = true; renderer.render(scene, camera); renderer.shadowMap.autoUpdate = a; renderer.shadowMap.enabled = sh; } else renderer.render(scene, camera);
      renderer.toneMapping = tm; renderer.toneMappingExposure = te;
    }

    /* ---- where you are, and what E is at */
    function walk(a, b) {
      if (!st.at) st.at = start(); const was = st.at, q = H.exit; was.x = a.x; was.z = a.z;
      const s = W.step(was, b.x, b.z, null);
      if (s.room === q.room && b.x >= q.rect[0] && b.x <= q.rect[1] && b.z >= q.rect[2] && b.z <= q.rect[3]) { close(); return { x: s.x, y: s.y, z: s.z, exit: true }; }
      st.at = s; if (s.room !== st.room || s.door) { show(s.room); if (st.onRoom) st.onRoom(rooms.get(s.room).name); }
      return { x: s.x, y: s.y, z: s.z, exit: false };
    }
    /** Put you somewhere else in it: a door, a ladder. The world moves you there on its next step (docs/js/world.js). */
    function go(to, yaw, out) { const s = W.stand(to[0], to[2], to[1], !!out, null) || { y: to[1], room: st.room }; st.at = { x: to[0], y: s.y, z: to[2], out: !!out, room: s.room }; show(s.room); st.went = { x: to[0], y: s.y, z: to[2], yaw }; return st.went; }
    function reach(camera) {
      if (!st.ready) return null; if (!st.at) st.at = start(); inv.copy(holder.matrix).invert();
      const c = camera.position.clone().applyMatrix4(inv), look = camera.getWorldDirection(new V3()).transformDirection(inv); let best = null;
      const tryIt = (x, ladder) => {
        if (st.card && st.card.x === x) return;   // its card is open: no label over the thing you are looking at
        if (x.room !== st.at.room || (x.y !== undefined && Math.abs(x.y - st.at.y) > 1)) return;
        const d = new V3(...(x.tall ? Crowd.aim(x, c.toArray(), look.toArray()) : x.at)).sub(c), far = Math.hypot(d.x, d.z), off = d.normalize().angleTo(look) / D2R, m = x.m || C.reach.m, deg = x.deg || C.reach.deg, wide = far < 1.4 ? deg * 1.7 : deg;
        if (far < m && off < wide && (!best || off / wide + far / m < best.off)) best = { off: off / wide + far / m, x, ladder };
      };
      for (const x of SPOTS) tryIt(x, false); for (const x of H.ladders) tryIt(x, true);
      return best ? { kind: 'college', do: best.ladder ? 'ladder' : best.x.do, id: best.x.id, name: best.x.name } : null;
    }

    /* ---- the card: what you can do here, and what it means */
    const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
    const say = (t, o) => t.replace(/\{(\w+)\}/g, (m, k) => (o[k] === undefined ? m : o[k])), pick = (list) => list[Math.floor(st.t * 7) % list.length];
    const esc = (e) => { if (e.key === 'Escape' && st.card) { e.preventDefault(); e.stopPropagation(); close(); } };
    function close() { if (!st.card) return; global.removeEventListener('keydown', esc, true); st.card.el.remove(); st.card = null; }
    /** Do what `here` (reach) says. `page`: { read(book), atlas(), sound(name), lesson(L) }: `lesson` is told of a bench's lesson as its card opens. True when it did something. */
    function act(here, page) {
      const P = page || {}, sound = (s) => P.sound && P.sound(s);
      if (here.do === 'ladder') { const j = H.ladders.find((x) => x.id === here.id); close(); go(j.to, j.yaw * D2R); sound('open'); return true; }
      const x = SPOTS.find((q) => q.id === here.id); if (!x) return false;
      if (x.do === 'door') { const d = H.doors.find((q) => q.id === x.to); close(); go(d.inAt, Math.atan2(d.inAt[0] - d.outAt[0], d.inAt[2] - d.outAt[2])); sound('open'); return true; }
      if (x.do === 'read') { close(); if (P.read) P.read(x.book); return true; }
      if (st.card && st.card.x === x) { close(); return true; }
      close(); const card = { x, el: el('section', 'college-card') }; st.card = card;
      const head = el('header'), h = el('h3', null, x.name), shut = el('button', 'college-x', '×'); shut.type = 'button'; shut.title = WD.close; shut.setAttribute('aria-label', WD.close); shut.onclick = close; head.append(h, shut);
      const line = el('p', 'college-line'), row = el('div', 'college-row'), read = el('div', 'college-read'); line.setAttribute('aria-live', 'polite'); card.el.append(head, line, row, read);
      const tell = (t) => { if (line.textContent !== t) line.textContent = t; }, button = (t, f, sure) => { const b = el('button', sure ? 'sure' : '', t); b.type = 'button'; b.onclick = () => { sound('click'); f(b); }; row.append(b); return b; };
      const slider = (t, lo, hi, v, f) => { const w = el('label', 'college-slide'), i = el('input'); i.type = 'range'; i.min = lo; i.max = hi; i.step = 'any'; i.value = v; i.oninput = () => f(+i.value); i.onpointerup = () => i.blur(); w.append(el('span', null, t), i); row.append(w); return i; };
      const L = C.lessons.find((l) => l.id === x.id);
      if (L && P.lesson) P.lesson(L);
      if (L) { h.textContent = L.name; read.append(el('p', null, L.see)); let n = 0; const b = el('button', 'college-more', WD.term); b.type = 'button'; read.append(b); b.onclick = () => { sound('click'); n++; b.before(el('p', null, n === 1 ? L.term : L.deeper)); if (n === 1) b.textContent = WD.deeper; else { const c = el('p', 'college-credit', L.credit); if (L.legendNote) c.textContent = `${L.legendNote} ${L.credit}.`; b.replaceWith(c); } }; }
      const T = WD[x.do] || {}, S = X[x.id] && X[x.id].s;
      if (x.do === 'words') tell(x.words);
      else if (x.do === 'talk') tell(`“${x.lines ? x.lines[x.next++ % x.lines.length] : pick(WD[x.id])}”`);
      else if (x.do === 'scroll') tell(''); 
      else if (x.do === 'map') { tell(T.say); if (P.atlas) button(T.open, () => { close(); P.atlas(); }, true); }
      else if (x.do === 'pump') { let used = false; button(T.crank, () => { used = true; S.want = Math.max(0.03, S.want * 0.72); S.spin += Math.PI * 2; }, true); button(T.tap, () => { used = true; S.want = 1; S.tap = 1; }); card.live = () => tell(used ? say(T.left, { n: Math.round(S.air * 100) }) : T.start); }
      else if (x.do === 'tubes') { slider(T.slide, 0, 50, S.want, (v) => { S.want = v; }); row.append(el('p', 'college-sign', T.sign)); card.live = () => { const q = mercury(S.lean); tell(say(q.full ? T.full : T.line, { deg: Math.round(S.lean), cm: Math.round(q.along * 100), up: Math.round(q.up * 100) })); }; }
      else if (x.do === 'prism') { const b = button('', () => { S.stage = S.stage === 3 ? 2 : S.stage + 1; set(); }, true), c = button(T.shut, () => { S.stage = 0; set(); }), set = () => { b.textContent = [T.open, T.turn, T.lens, T.again][S.stage]; c.hidden = !S.stage; }; set(); card.live = () => { const no = st.day <= 0.3; b.disabled = no; tell(no ? T.night : [T.shutNow, T.spot, T.band, T.white][S.stage]); }; }
      else if (x.do === 'flasks') { const b = button(T.snap, () => { S.snapped = 0; set(); }, true), w = button(T.week, () => { S.weeks++; set(); }), a = button(T.again, () => { S.snapped = null; S.weeks = 0; set(); }), set = () => { b.hidden = S.snapped !== null; w.disabled = S.weeks > 0; if (S.snapped !== null && !S.weeks) w.classList.add('sure'); a.hidden = !S.weeks && S.snapped === null; tell(S.snapped !== null ? (S.weeks ? T.after : T.snapped) : S.weeks ? T.none : T.start); }; const snap = b.onclick; b.onclick = () => { S.weeks = 0; snap(); }; set(); }
      else if (x.do === 'beans') { const B = X.beans; button(T.one, () => B.pour(1), true); button(T.fifty, () => B.pour(50)); button(T.many, () => B.pour(300)); button(T.empty, () => B.lay(B.s.rows)); const w = el('span', 'college-pick'); w.append(el('span', null, T.rows)); for (const n of [6, 10, 14]) { const b = el('button', B.s.rows === n ? 'on' : '', String(n)); b.type = 'button'; b.onclick = () => { sound('click'); B.lay(n); w.querySelectorAll('button').forEach((q) => q.classList.toggle('on', q === b)); }; w.append(b); } row.append(w); card.live = () => { const n = B.s.list.length, m = Math.max(...B.s.slots); if (!n) tell(T.start); else if (B.s.moving) return; else tell(n === 1 ? say(T.one1, { n: nth(B.s.last.slot + 1) }) : say(T.sum, { n, k: nth(B.s.slots.indexOf(m) + 1), of: B.s.rows + 1, m })); }; }
      else if (x.do === 'strip') { slider(T.slide, -1, 1, S.time, (v) => { S.time = Math.abs(v) < 0.035 ? 0 : v; }); const b = button('', () => { S.want = S.want ? 0 : 1; set(); }, true), set = () => { b.textContent = S.want ? T.flat : T.bend; }; set(); card.live = () => { const when = Math.abs(S.time) < 0.04 ? T.noon : S.time < 0 ? T.morning : T.evening; tell(say(T.words, { when, say: S.k > 0.5 ? (when === T.noon ? T.one : T.two) : when === T.noon ? T.none : T.same })); }; }
      else if (x.do === 'letter') { const B = X.letter, b = button(T.stroke, () => { if (S.hung) { S.hung = false; S.done = 0; S.k = 0; B.draw(); } else if (S.done < 3) { S.done++; S.k = 0; } else S.hung = true; set(); }, true), set = () => { b.textContent = S.hung ? T.again : S.done < 3 ? T.stroke : T.hang; tell(S.hung ? T.hung : [T.start, T.s1, T.s2, T.s3][S.done]); }; set(); }
      if (!line.textContent && x.do === 'scroll') line.remove();
      if (!row.childNodes.length) row.remove(); if (!read.childNodes.length) read.remove();
      document.body.append(card.el); global.addEventListener('keydown', esc, true); sound('open'); return true;
    }
    const nth = (n) => `${n}${['th', 'st', 'nd', 'rd'][n % 100 > 10 && n % 100 < 14 ? 0 : n % 10] || 'th'}`;

    return {
      scene, holder, spec: { ...opts.spec, organ: false }, words: { enter: WD.welcome[id] }, reach, walk, update, render, act, close, show, go, walker: W, works: X,
      get room() { const r = rooms.get(st.room) || {}; return { inner: r.size || [8, 8], h: r.h || 5 }; },
      get ready() { return st.ready; }, get failed() { return st.failed; }, get at() { return st.at; }, get floor() { return st.at ? st.at.y : 0; },
      /** Where a door or a ladder has just put you, once: the world takes you there. */
      moved() { const m = st.went; st.went = null; return m; },
      onReady(cb) { if (st.ready) cb(); else if (!st.failed) st.wait.push(cb); }, onRoom(cb) { st.onRoom = cb; },
      place(m, peopleId) { mat.copy(m); holder.matrix.copy(m); holder.updateMatrixWorld(true); close(); st.at = start(); show(H.start); if (peopleId && st.who !== peopleId) { st.who = peopleId; if (st.ready) folk(peopleId); } },
      state: () => ({ kind: 'college', house: id, ready: st.ready, failed: st.failed, why: st.why, at: st.at, room: st.room, day: st.day, card: st.card && st.card.x.id, crowd: crowd.length, crowdWhy: st.crowdWhy, lights: pool.filter((p) => p.intensity > 0).length, nodes: Object.keys(N).length }),
    };
  }

  global.College = { on, create, sums: { bladder, mercury, bean, shadows, dice } };
  if (typeof module !== 'undefined' && module.exports) module.exports = global.College;
})(typeof window !== 'undefined' ? window : globalThis);
