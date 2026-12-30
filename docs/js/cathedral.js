/*
 * game1 - the cathedral's own inside (CLAUDE.md, "A building is a solid": ON SCREEN
 * ONLY; data/components.json buildingModel.heroes.models.cathedral-stone.inside).
 *
 * Walking through a cathedral's door goes into the full-size hall of
 * docs/world/models/buildings/cathedral-interior.glb, drawn in a scene of its own
 * so its size does not have to fit the small sculpted outside (world.js hands this
 * file a matrix that stands the hall's west door on the built door, and renders this
 * scene in place of the world's while you are in it).
 *
 * Everything here is read off the model or the data, never typed:
 *   - the LIGHT is `inside.light`: a low warm fill, the stained glass glowing and
 *     throwing shafts of daylight onto the floor in its own colours, three focal
 *     lights, and candelabras and wall torches that flicker. A window is any glass
 *     cell of the model's atlas strip (`inside.atlas`), found on the geometry.
 *   - the ORGANS play the piece the music is playing: its note list
 *     (docs/world/music/organ/<slug>-notes.json) says which notes sound; a pipe is
 *     any node named pipe_<organ>_NNN, chosen by pitch against its length; the
 *     bellows breathe with how much is sounding; two organists sit at the consoles
 *     and a third person works the bellows.
 *
 * Looks only: the table never hears of any of it.
 */
(function (global) {
  'use strict';

  /* ------------------------------------------------------------ pure helpers (tools test these in node) */

  /** May you stand at (x, z)? Inside any walk rect less the margin, and not in a block grown by it. */
  function walkable(W, x, z, extra) {
    const m = W.marginM || 0;
    const inRect = W.rects.some(([x0, x1, z0, z1]) => x >= x0 + m && x <= x1 - m && z >= z0 + m && z <= z1 - m);
    if (!inRect) return false;
    const blocks = extra ? W.blocks.concat(extra) : W.blocks;
    return !blocks.some(([x0, x1, z0, z1]) => x > x0 - m && x < x1 + m && z > z0 - m && z < z1 + m);
  }
  /** A step from `a` to `b`: taken whole if it may be, else along one axis (sliding along a wall), else not at all. */
  function slide(W, a, b, extra) {
    if (walkable(W, b.x, b.z, extra)) return { x: b.x, z: b.z };
    if (walkable(W, b.x, a.z, extra)) return { x: b.x, z: a.z };
    if (walkable(W, a.x, b.z, extra)) return { x: a.x, z: b.z };
    return { x: a.x, z: a.z };
  }
  /** Out through the west door? */
  const outOf = (E, p) => p.z > E.zAbove && Math.abs(p.x) < E.halfWidth;

  /** The pipe a pitch sounds on: lowest note of the piece on that organ -> the longest pipe (index 0 of pipes sorted longest first). */
  function pipeFor(p, lo, hi, n) {
    if (n <= 1 || hi <= lo) return 0;
    return Math.max(0, Math.min(n - 1, Math.round(((p - lo) / (hi - lo)) * (n - 1))));
  }
  /** A piece's notes made ready: sorted, split by organ, each with its pitch range and the longest note (for the look-back). */
  function prepare(list) {
    const notes = list.slice().sort((a, b) => a.t - b.t);
    const by = {};
    for (const n of notes) {
      const o = n.organ || 'great';
      const B = by[o] || (by[o] = { lo: Infinity, hi: -Infinity });
      if (n.pitch < B.lo) B.lo = n.pitch;
      if (n.pitch > B.hi) B.hi = n.pitch;
    }
    let maxDur = 0;
    for (const n of notes) maxDur = Math.max(maxDur, n.end - n.t);
    return { notes, by, maxDur };
  }
  /** The notes sounding at time t (binary search, then back as far as the longest note). */
  function sounding(P, t) {
    const N = P.notes;
    let lo = 0, hi = N.length;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (N[mid].t <= t) lo = mid + 1; else hi = mid; }
    const out = [];
    for (let j = lo - 1; j >= 0 && N[j].t >= t - P.maxDur; j--) if (N[j].end > t) out.push(N[j]);
    return out;
  }
  /** A flame's brightness at time t: 1 give or take the flicker's amplitudes, never out. */
  const OMEGA = [5.1, 11.7, 23.3, 47.9];
  function flicker(amps, t, seed) {
    let f = 1;
    for (let k = 0; k < amps.length; k++) f += amps[k] * 0.5 * Math.sin(OMEGA[k % 4] * (1 + 0.13 * k) * t + seed * (k + 1) * 2.399);
    return Math.max(0.2, f);
  }
  /** Which way a window looks in: towards the nave's own axis (x 0, z within the nave), from where it stands. */
  function inwardOf(c, n) {
    const tx = -c.x, tz = Math.max(-10, Math.min(12, c.z)) - c.z;
    const d = n.x * tx + n.z * tz;
    return d >= 0 ? 1 : -1;
  }

  /**
   * The windows: every triangle whose atlas cell is glass, grouped into panes by the
   * corners they share. Each pane comes back as a quad (centre, inward normal, the
   * two edges' half-vectors) and the colour of its glass. `pos` is a flat array of
   * positions already in the hall's own metres, `uv` its uvs, `idx` the triangles.
   */
  function windowsOf(pos, uv, idx, A) {
    const size = A.size, [r0, r1] = A.rowY, glass = A.glass;
    const cellOf = (i) => {
      const u = uv[i * 2] * size, v = uv[i * 2 + 1] * size;
      if (v < r0 - 0.5 || v > r1 + 0.5) return null;
      return String(Math.floor((u - A.x0) / A.cell));
    };
    const key = (i) => `${pos[i * 3].toFixed(3)},${pos[i * 3 + 1].toFixed(3)},${pos[i * 3 + 2].toFixed(3)}`;
    const parent = new Map(), find = (k) => { while (parent.get(k) !== k) { parent.set(k, parent.get(parent.get(k))); k = parent.get(k); } return k; };
    const union = (a, b) => { const x = find(a), y = find(b); if (x !== y) parent.set(x, y); };
    const tris = [];
    for (let t = 0; t < idx.length; t += 3) {
      const a = idx[t], b = idx[t + 1], c = idx[t + 2];
      const ca = cellOf(a), cb = cellOf(b), cc = cellOf(c);
      if (!ca || ca !== cb || ca !== cc || !glass[ca]) continue;
      const ks = [key(a), key(b), key(c)];
      for (const k of ks) if (!parent.has(k)) parent.set(k, k);
      union(ks[0], ks[1]); union(ks[1], ks[2]);
      tris.push({ v: [a, b, c], ks, cell: ca });
    }
    const groups = new Map();
    for (const tr of tris) { const r = find(tr.ks[0]); if (!groups.has(r)) groups.set(r, []); groups.get(r).push(tr); }
    const out = [];
    for (const list of groups.values()) {
      /* the normal: area-weighted, each triangle turned to agree with the first (a pane may be drawn from both sides) */
      let nx = 0, ny = 0, nz = 0, ref = null, area = 0;
      const cells = {}, pts = [];
      for (const tr of list) {
        const P = tr.v.map((i) => [pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]]);
        const ux = P[1][0] - P[0][0], uy = P[1][1] - P[0][1], uz = P[1][2] - P[0][2], vx = P[2][0] - P[0][0], vy = P[2][1] - P[0][1], vz = P[2][2] - P[0][2];
        let cx = uy * vz - uz * vy, cy = uz * vx - ux * vz, cz = ux * vy - uy * vx;
        const l = Math.hypot(cx, cy, cz);
        if (l < 1e-9) continue;
        if (!ref) ref = [cx / l, cy / l, cz / l];
        if (cx * ref[0] + cy * ref[1] + cz * ref[2] < 0) { cx = -cx; cy = -cy; cz = -cz; }
        nx += cx; ny += cy; nz += cz; area += l / 2;
        cells[tr.cell] = (cells[tr.cell] || 0) + l;
        for (const p of P) pts.push(p);
      }
      const nl = Math.hypot(nx, ny, nz);
      if (nl < 1e-9 || area < 0.05) continue;
      const n = { x: nx / nl, y: ny / nl, z: nz / nl };
      /* the pane's own axes: up along the wall, and across */
      let ux = -n.x * n.y, uy = 1 - n.y * n.y, uz = -n.z * n.y;
      let ul = Math.hypot(ux, uy, uz);
      if (ul < 0.2) { ux = 1; uy = 0; uz = 0; ul = 1; }
      ux /= ul; uy /= ul; uz /= ul;
      const ax = n.y * uz - n.z * uy, ay = n.z * ux - n.x * uz, az = n.x * uy - n.y * ux;
      let u0 = Infinity, u1 = -Infinity, a0 = Infinity, a1 = -Infinity, cx = 0, cy = 0, cz = 0;
      for (const p of pts) { cx += p[0]; cy += p[1]; cz += p[2]; }
      cx /= pts.length; cy /= pts.length; cz /= pts.length;
      for (const p of pts) {
        const dx = p[0] - cx, dy = p[1] - cy, dz = p[2] - cz;
        const su = dx * ux + dy * uy + dz * uz, sa = dx * ax + dy * ay + dz * az;
        u0 = Math.min(u0, su); u1 = Math.max(u1, su); a0 = Math.min(a0, sa); a1 = Math.max(a1, sa);
      }
      const mu = (u0 + u1) / 2, ma = (a0 + a1) / 2;
      const c = { x: cx + ux * mu + ax * ma, y: cy + uy * mu + ay * ma, z: cz + uz * mu + az * ma };
      const s = inwardOf(c, n);
      const cell = Object.keys(cells).sort((p, q) => cells[q] - cells[p])[0];
      out.push({
        c, n: { x: n.x * s, y: n.y * s, z: n.z * s },
        up: { x: ux * (u1 - u0) / 2, y: uy * (u1 - u0) / 2, z: uz * (u1 - u0) / 2 },
        across: { x: ax * (a1 - a0) / 2, y: ay * (a1 - a0) / 2, z: az * (a1 - a0) / 2 },
        area, colour: glass[cell],
      });
    }
    return out;
  }

  /**
   * The shaft a window throws when the sun is on it: the pane carried along the
   * sunlight (L, the way the light travels, hall metres) to the floor or maxM.
   * null when the sun is not on that side. Returns the four corners at the pane,
   * the four where it lands, how strongly it is lit, and whether it reached the floor.
   */
  function shaftOf(w, L, S) {
    const d = L.x * w.n.x + L.y * w.n.y + L.z * w.n.z;
    if (d < 0.08 || L.y > -0.02) return null;
    const len = Math.min(S.maxM, w.c.y / -L.y);
    const corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => ({
      x: w.c.x + w.across.x * a + w.up.x * b, y: w.c.y + w.across.y * a + w.up.y * b, z: w.c.z + w.across.z * a + w.up.z * b,
    }));
    const ends = corners.map((p) => {
      const l = Math.min(S.maxM, Math.max(0.1, p.y / -L.y));
      return { x: p.x + L.x * l, y: Math.max(0.01, p.y + L.y * l), z: p.z + L.z * l };
    });
    return { corners, ends, strength: Math.min(1, d * 1.6), floor: len < S.maxM - 1e-6 };
  }

  /* ------------------------------------------------------------ the scene */

  function create(THREE, opts) {
    const S = opts.spec, LS = S.light, OS = S.organ, A = S.atlas;
    const TL = opts.TownLife || global.TownLife || null;
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(LS.background);
    scene.fog = new THREE.Fog(LS.background, LS.fog[0], LS.fog[1]);
    const holder = new THREE.Group();
    holder.matrixAutoUpdate = false;
    scene.add(holder);
    const inv = new THREE.Matrix4();
    const extraBlocks = [];
    const st = {
      ready: false, failed: false, wait: [], windows: [], shaftsLit: 0, flames: [], pipes: { great: [], transept: [] },
      piece: null, notesCache: new Map(), people: opts.people || null, figures: null, t: 0, sunKey: null, glassLevel: -1,
      sounding: { great: 0, transept: 0 }, breath: 0,
    };

    /* the fill: warm from above, dark warm from below */
    const hemi = new THREE.HemisphereLight(LS.hemi.sky, LS.hemi.ground, LS.hemi.day);
    holder.add(hemi);

    /* the soft surround the stone and the tin pick their sheen from: a warm gradient, never a photograph */
    if (opts.renderer && THREE.PMREMGenerator) {
      try {
        const es = new THREE.Scene(), g = new THREE.SphereGeometry(10, 32, 16), top = new THREE.Color(LS.env.top), bot = new THREE.Color(LS.env.bottom);
        const col = [], p = g.attributes.position;
        for (let i = 0; i < p.count; i++) { const k = (p.getY(i) / 10 + 1) / 2; const c = bot.clone().lerp(top, k * k); col.push(c.r, c.g, c.b); }
        g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
        es.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
        const pm = new THREE.PMREMGenerator(opts.renderer);
        scene.environment = pm.fromScene(es, 0.04).texture;
        pm.dispose();
      } catch (e) { /* no surround: the lights alone */ }
    }

    /* focal light: the two organs and the apse */
    for (const sp of LS.spots) {
      const l = new THREE.SpotLight(sp.colour, sp.intensity, 0, (sp.angleDeg * Math.PI) / 180, sp.penumbra, 1);
      l.position.set(...sp.from);
      l.target.position.set(...sp.to);
      holder.add(l); holder.add(l.target);
    }

    /* ---- flames: candelabras on the floor, torches on the walls, the lamp in the bellows room */
    const flameTex = (() => {
      if (typeof document === 'undefined') return null;
      const cv = document.createElement('canvas'); cv.width = cv.height = 64;
      const c = cv.getContext('2d'), gr = c.createRadialGradient(32, 40, 2, 32, 36, 30);
      gr.addColorStop(0, 'rgba(255,250,225,1)'); gr.addColorStop(0.25, 'rgba(255,196,110,0.9)'); gr.addColorStop(0.6, 'rgba(255,120,40,0.35)'); gr.addColorStop(1, 'rgba(255,90,20,0)');
      c.fillStyle = gr; c.fillRect(0, 0, 64, 64);
      const t = new THREE.CanvasTexture(cv); if (THREE.sRGBEncoding) t.encoding = THREE.sRGBEncoding;
      return t;
    })();
    const iron = new THREE.MeshStandardMaterial({ color: '#2b2119', roughness: 0.55, metalness: 0.6 });
    const wax = new THREE.MeshStandardMaterial({ color: '#efe2c2', roughness: 0.8, emissive: '#3a2410', emissiveIntensity: 0.6 });
    const wood = new THREE.MeshStandardMaterial({ color: '#5a3a22', roughness: 0.85 });
    function sprite(w, h, op) {
      const m = new THREE.SpriteMaterial({ map: flameTex, color: 0xffffff, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: op == null ? 1 : op, fog: false });
      const s = new THREE.Sprite(m); s.scale.set(w, h, 1); s.userData.base = [w, h];
      return s;
    }
    let seed = 1;
    function addFlame(at, kind, sprites) { st.flames.push({ at, kind, sprites, seed: (seed++) * 1.618, w: 0 }); }
    for (const [x, z] of LS.candelabras) {
      const g = new THREE.Group(); g.position.set(x, 0, z);
      const foot = new THREE.Mesh(new THREE.ConeGeometry(0.22, 0.18, 12), iron); foot.position.y = 0.09; g.add(foot);
      const stem = new THREE.Mesh(new THREE.CylinderGeometry(0.025, 0.035, 1.45, 8), iron); stem.position.y = 0.88; g.add(stem);
      const bar = new THREE.Mesh(new THREE.BoxGeometry(0.62, 0.03, 0.03), iron); bar.position.y = 1.55; g.add(bar);
      const bar2 = bar.clone(); bar2.rotation.y = Math.PI / 2; g.add(bar2);
      const sprites = [];
      for (const [cx, cz, cy] of [[0, 0, 1.68], [0.29, 0, 1.6], [-0.29, 0, 1.6], [0, 0.29, 1.6], [0, -0.29, 1.6]]) {
        const cup = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.03, 0.04, 10), iron); cup.position.set(cx, cy - 0.1, cz); g.add(cup);
        const c = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.024, 0.16, 8), wax); c.position.set(cx, cy, cz); g.add(c);
        const f = sprite(0.07, 0.15); f.position.set(cx, cy + 0.14, cz); g.add(f); sprites.push(f);
      }
      holder.add(g);
      addFlame({ x, y: 1.85, z }, 'candles', sprites);
      extraBlocks.push([x - 0.25, x + 0.25, z - 0.25, z + 0.25]);
    }
    for (const [x, z] of LS.torches) {
      const s = x > 0 ? -1 : 1, g = new THREE.Group(); g.position.set(x, LS.torchY, z);
      const plate = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.26, 0.14), iron); g.add(plate);
      const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.3, 6), iron); arm.rotation.z = Math.PI / 2; arm.position.set(s * 0.15, 0, 0); g.add(arm);
      const stick = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.025, 0.5, 8), wood); stick.position.set(s * 0.28, 0.12, 0); stick.rotation.z = -s * 0.3; g.add(stick);
      const head = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.045, 0.12, 8), iron); head.position.set(s * 0.36, 0.38, 0); head.rotation.z = -s * 0.3; g.add(head);
      const f = sprite(0.32, 0.6); f.position.set(s * 0.38, 0.62, 0); g.add(f);
      const glow = sprite(1.1, 1.1, 0.22); glow.position.copy(f.position); g.add(glow);
      holder.add(g);
      addFlame({ x: x + s * 0.38, y: LS.torchY + 0.62, z }, 'torch', [f, glow]);
    }
    {
      const [x, y, z] = LS.lamp, g = new THREE.Group(); g.position.set(x, y, z);
      const cage = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.11, 0.24, 6, 1, true), iron); g.add(cage);
      const cap = new THREE.Mesh(new THREE.ConeGeometry(0.13, 0.1, 6), iron); cap.position.y = 0.17; g.add(cap);
      const f = sprite(0.12, 0.2); g.add(f);
      const glow = sprite(0.7, 0.7, 0.25); g.add(glow);
      holder.add(g);
      addFlame({ x, y, z }, 'lamp', [f, glow]);
    }
    const FL = LS.flames, nLights = opts.phone ? FL.phoneLights : FL.maxLights;
    const slots = [];
    for (let i = 0; i < nLights; i++) {
      const l = new THREE.PointLight(FL.colour, 0, FL.distanceM, FL.decay);
      holder.add(l); slots.push({ light: l, flame: null, w: 0 });
    }
    let pickAt = 0;
    const camLocal = new THREE.Vector3();
    function stepFlames(dt, cam) {
      const t = st.t;
      for (const f of st.flames) {
        const k = flicker(FL.flicker, t, f.seed);
        for (const s of f.sprites) { const [w, h] = s.userData.base; s.scale.set(w * (0.92 + 0.08 * k), h * (0.8 + 0.2 * k), 1); s.material.opacity = Math.min(1, 0.55 + 0.35 * k) * (s.userData.op || 1); }
        f.k = k;
      }
      /* the nearest flames get the lights; a light changing hands fades out, then in */
      pickAt -= dt;
      let want = null;
      if (pickAt <= 0 && cam) {
        pickAt = 0.3;
        want = new Set(st.flames.map((f) => ({ f, d: (f.at.x - cam.x) ** 2 + (f.at.y - cam.y) ** 2 + (f.at.z - cam.z) ** 2 })).sort((a, b) => a.d - b.d).slice(0, slots.length).map((x) => x.f));
        const held = new Set(slots.map((s) => s.flame).filter(Boolean));
        const free = [...want].filter((f) => !held.has(f));
        for (const s of slots) {
          if (!s.flame && free.length) { s.flame = free.shift(); s.w = 0; s.light.position.set(s.flame.at.x, s.flame.at.y, s.flame.at.z); }
          s.going = s.flame && !want.has(s.flame);
        }
      }
      const step = dt / Math.max(0.05, FL.fadeS);
      for (const s of slots) {
        if (!s.flame) { s.light.intensity = 0; continue; }
        s.w = Math.max(0, Math.min(1, s.w + (s.going ? -step : step)));
        if (s.going && s.w === 0) { s.flame = null; s.light.intensity = 0; continue; }
        const scale = s.flame.kind === 'torch' ? 1 : s.flame.kind === 'lamp' ? 0.45 : 0.75;
        s.light.intensity = FL.intensity * scale * s.flame.k * s.w;
      }
    }

    /* ---- the shafts: one geometry of every lit pane's slabs and floor pools, drawn additive */
    const shaftMat = new THREE.ShaderMaterial({
      uniforms: { uStr: { value: 0 }, uTime: { value: 0 } },
      vertexShader: `attribute float along; attribute vec2 acr; attribute vec3 tint; attribute float strength;
        varying float vAlong; varying vec2 vAcr; varying vec3 vTint; varying float vStr; varying vec3 vPos;
        void main() { vAlong = along; vAcr = acr; vTint = tint; vStr = strength; vPos = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform float uStr; uniform float uTime;
        varying float vAlong; varying vec2 vAcr; varying vec3 vTint; varying float vStr; varying vec3 vPos;
        void main() {
          float edge = sin(3.14159 * clamp(vAcr.x, 0.0, 1.0)) * sin(3.14159 * clamp(vAcr.y, 0.0, 1.0));
          float fall = pow(1.0 - clamp(vAlong, 0.0, 1.0), 1.25);
          float dust = 0.86 + 0.14 * sin(uTime * 0.6 + vPos.y * 3.1 + vPos.x * 1.7) * sin(uTime * 0.37 + vPos.z * 2.3);
          gl_FragColor = vec4(vTint, uStr * vStr * edge * fall * dust);
        }`,
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false,
    });
    const shaftMesh = new THREE.Mesh(new THREE.BufferGeometry(), shaftMat);
    shaftMesh.frustumCulled = false;
    shaftMesh.renderOrder = 5;
    holder.add(shaftMesh);
    function buildShafts(L) {
      const SH = LS.shafts, warm = new THREE.Color(SH.warm);
      const P = [], AL = [], AC = [], T = [], ST = [], I = [];
      let lit = 0;
      const quad = (a, b, c, d, al, ac, tint, s) => {
        const o = P.length / 3;
        for (const [p, l, q] of [[a, al[0], ac[0]], [b, al[1], ac[1]], [c, al[2], ac[2]], [d, al[3], ac[3]]]) { P.push(p.x, p.y, p.z); AL.push(l); AC.push(q[0], q[1]); T.push(tint.r, tint.g, tint.b); ST.push(s); }
        I.push(o, o + 1, o + 2, o, o + 2, o + 3);
      };
      for (const w of st.windows) {
        const sh = shaftOf(w, L, SH);
        if (!sh) continue;
        lit++;
        const tint = warm.clone().lerp(new THREE.Color(w.colour), SH.glassMix);
        /* nested slabs: a soft core inside a wider haze */
        for (let k = 0; k < SH.slabs; k++) {
          const f = 1 - (k / SH.slabs) * 0.55, s = (SH.opacity * sh.strength) / SH.slabs * (1 + k * 0.4);
          const sc = (p, c) => ({ x: c.x + (p.x - c.x) * f, y: c.y + (p.y - c.y) * f, z: c.z + (p.z - c.z) * f });
          const cA = w.c, cB = { x: (sh.ends[0].x + sh.ends[2].x) / 2, y: (sh.ends[0].y + sh.ends[2].y) / 2, z: (sh.ends[0].z + sh.ends[2].z) / 2 };
          const C = sh.corners.map((p) => sc(p, cA)), E = sh.ends.map((p) => sc(p, cB));
          for (let e = 0; e < 4; e++) {
            const e2 = (e + 1) % 4;
            quad(C[e], C[e2], E[e2], E[e], [0, 0, 1, 1], [[0, 0.5], [1, 0.5], [1, 0.5], [0, 0.5]], tint, s);
          }
          /* a face across the middle, so a shaft seen edge-on still glows */
          quad(C[0], C[2], E[2], E[0], [0, 0, 1, 1], [[0, 0.5], [1, 0.5], [1, 0.5], [0, 0.5]], tint, s * 0.6);
          quad(C[1], C[3], E[3], E[1], [0, 0, 1, 1], [[0, 0.5], [1, 0.5], [1, 0.5], [0, 0.5]], tint, s * 0.6);
        }
        /* where it lands: the pane's coloured patch on the floor */
        if (sh.floor) {
          const lift = (p) => ({ x: p.x, y: 0.015, z: p.z });
          quad(lift(sh.ends[0]), lift(sh.ends[1]), lift(sh.ends[2]), lift(sh.ends[3]), [0, 0, 0, 0], [[0, 0], [1, 0], [1, 1], [0, 1]], tint, SH.pool * sh.strength);
        }
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
      g.setAttribute('along', new THREE.Float32BufferAttribute(AL, 1));
      g.setAttribute('acr', new THREE.Float32BufferAttribute(AC, 2));
      g.setAttribute('tint', new THREE.Float32BufferAttribute(T, 3));
      g.setAttribute('strength', new THREE.Float32BufferAttribute(ST, 1));
      g.setIndex(I);
      shaftMesh.geometry.dispose();
      shaftMesh.geometry = g;
      st.shaftsLit = lit;
    }

    /* ---- the glass glows by day: an emissive copy of the atlas with only the glass and the lamp cells in it */
    let houseMat = null, emCanvas = null, emTex = null, atlasImg = null;
    function drawGlass(level) {
      if (!emCanvas || !atlasImg) return;
      const c = emCanvas.getContext('2d'), k = emCanvas.width / A.size, top = Math.max(level, LS.lampGlow, 1e-3);
      c.globalAlpha = 1; c.fillStyle = '#000'; c.fillRect(0, 0, emCanvas.width, emCanvas.height);
      const cell = (n, a) => { c.globalAlpha = Math.min(1, a / top); const x = (A.x0 + n * A.cell) * k, y = A.rowY[0] * k, w = A.cell * k, h = (A.rowY[1] - A.rowY[0]) * k; c.drawImage(atlasImg, x, y, w, h, x, y, w, h); };
      for (const n of Object.keys(A.glass)) cell(+n, level);
      for (const n of A.lamps) cell(n, LS.lampGlow);
      houseMat.emissiveIntensity = top;
      emTex.needsUpdate = true;
    }

    /* ---- the organs, the bellows and the people */
    const glowTex = flameTex;
    const lids = [], backs = {};
    let pumperNode = null, seatNodes = {};
    function load() {
      if (!THREE.GLTFLoader) { st.failed = true; return; }
      new THREE.GLTFLoader().load(opts.base + S.model + '.glb', (gltf) => {
        const root = gltf.scene;
        root.updateMatrixWorld(true);
        const tinPipes = [];
        root.traverse((o) => {
          if (o.isMesh) {
            o.castShadow = o.receiveShadow = false;
            const m = o.material;
            if (m && m.name === 'house') { houseMat = m; m.envMapIntensity = LS.env.house; }
            if (m && m.name === 'tin') m.envMapIntensity = LS.env.tin;
          }
          const nm = o.name || '';
          let mt;
          if ((mt = /^pipe_(great|transept)_(\d+)$/.exec(nm))) tinPipes.push({ o, organ: mt[1], n: +mt[2] });
          else if ((mt = /^bellows_lid_(\d+)$/.exec(nm))) lids.push({ o, n: +mt[1], q: o.quaternion.clone() });
          else if ((mt = /^back_pipes_(great|transept)$/.exec(nm))) backs[mt[1]] = o;
          else if (nm === 'pumper_bellows') pumperNode = o;
          else if (/^seat_/.test(nm)) seatNodes[nm] = o;
        });
        lids.sort((a, b) => a.n - b.n);
        /* the windows, read off the house mesh in the hall's own metres */
        root.traverse((o) => {
          if (!o.isMesh || !o.material || o.material.name !== 'house' || !o.geometry.attributes.uv) return;
          const g = o.geometry, p = g.attributes.position, uvA = g.attributes.uv, v = new THREE.Vector3(), flat = new Float32Array(p.count * 3);
          for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(o.matrixWorld); flat[i * 3] = v.x; flat[i * 3 + 1] = v.y; flat[i * 3 + 2] = v.z; }
          const idx = g.index ? g.index.array : Array.from({ length: p.count }, (_, i) => i);
          st.windows.push(...windowsOf(flat, uvA.array, idx, A));
        });
        /* the glass's glow */
        if (houseMat && houseMat.map && houseMat.map.image && typeof document !== 'undefined') {
          atlasImg = houseMat.map.image;
          emCanvas = document.createElement('canvas');
          emCanvas.width = atlasImg.width || A.size; emCanvas.height = atlasImg.height || A.size;
          emTex = new THREE.CanvasTexture(emCanvas);
          emTex.flipY = houseMat.map.flipY;
          if (THREE.sRGBEncoding) emTex.encoding = THREE.sRGBEncoding;
          houseMat.emissive = new THREE.Color(0xffffff);
          houseMat.emissiveMap = emTex;
          houseMat.needsUpdate = true;
        }
        /* the pipes: longest first, so the lowest note is the longest pipe; each with its own tin to glow and a halo at its mouth */
        for (const P of tinPipes) {
          const b = new THREE.Box3().setFromObject(P.o);
          P.len = b.max.y - b.min.y;
          P.mat = P.o.material.clone();
          P.mat.emissive = new THREE.Color(OS.glow.colour); P.mat.emissiveIntensity = 0;
          P.o.material = P.mat;
          const mouth = P.o.children.find((c) => /_mouth$/.test(c.name));
          if (mouth && glowTex) {
            const w = Math.max(0.25, (b.max.x - b.min.x) * 3);
            const h = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: OS.glow.colour, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0, fog: false }));
            h.scale.set(w, w, 1); mouth.add(h); P.halo = h;
          }
          P.v = 0;
          st.pipes[P.organ].push(P);
        }
        for (const k of Object.keys(st.pipes)) st.pipes[k].sort((a, b) => b.len - a.len || a.n - b.n);
        for (const k of Object.keys(backs)) {
          backs[k].traverse((o) => { if (o.isMesh) { o.material = o.material.clone(); o.material.emissive = new THREE.Color(OS.glow.colour); o.material.emissiveIntensity = 0; } });
        }
        if (pumperNode) { const p = pumperNode.position; extraBlocks.push([p.x - 0.45, p.x + 0.45, p.z - 0.45, p.z + 0.45]); }
        holder.add(root);
        st.ready = true;
        const w = st.wait; st.wait = []; for (const f of w) f();
      }, undefined, () => { st.failed = true; st.wait = []; });
    }
    load();

    /**
     * The sculpted organists and pumper (docs/js/crews.js), when they are on and the town is a people they were made for. Their
     * hands go to marks: a pair over each console's keys, which follow the music, and a pair on the bellows' lever.
     */
    function sculpted() {
      if (!global.Crews || !global.Crews.on() || st.people !== 'human') return false;
      const mark = (name, at) => { const o = new THREE.Object3D(); o.name = name; o.position.set(...at); holder.add(o); return o; };
      for (const o of OS.organists) if (o.slide) shift(o.slide);
      st.figures = OS.organists.map((o) => { if (o.bench) bench(new THREE.Vector3(...o.at)); return { organ: o.organ, spec: o, press: [0, 0], keys: ['r', 'l'].map((s) => mark(`keys_${o.organ}_${s}`, o.keys)) }; });
      OS.pumper.lever.forEach((at, i) => mark(`lever_${'lr'[i]}`, at)); st.figures.push({ pumper: true, still: true });
      global.Crews.place(THREE, holder, 'cathedral'); return true;
    }
    /** Moves the points of the model that lie in a box: a console set wrong. Only whole pieces lie in it: longer ones have their points outside. */
    function shift(q) {
      const v = new THREE.Vector3(), into = new THREE.Matrix4(), box = new THREE.Box3(new THREE.Vector3(...q.box[0]), new THREE.Vector3(...q.box[1])), by = new THREE.Vector3(...q.by);
      holder.updateMatrixWorld(true);
      holder.traverse((m) => {
        if (!m.isMesh || !m.geometry.attributes.position) return;
        into.copy(holder.matrixWorld).invert().multiply(m.matrixWorld); const back = into.clone().invert(), p = m.geometry.attributes.position; let n = 0;
        for (let i = 0; i < p.count; i++) if (box.containsPoint(v.fromBufferAttribute(p, i).applyMatrix4(into))) { v.add(by).applyMatrix4(back); p.setXYZ(i, v.x, v.y, v.z); n++; }
        if (n) { p.needsUpdate = true; m.geometry.computeBoundingSphere(); }
      });
    }
    function bench(at) {
      const b = new THREE.Mesh(new THREE.BoxGeometry(1.15, 0.08, 0.38), wood); b.position.set(at.x, at.y - 0.04, at.z); holder.add(b);
      for (const sx of [-0.5, 0.5]) { const l = new THREE.Mesh(new THREE.BoxGeometry(0.06, at.y - 0.08 - (at.y - 0.5), 0.3), wood); l.position.set(at.x + sx, at.y - 0.29, at.z); holder.add(l); }
    }
    /** The marks over the keys: along them by the pitch, up off them when a hand is resting, and down at each new note. */
    function overKeys(f, dt) {
      const act = f.now || { on: [0, 0] }, K = f.spec, way = K.faceDeg ? 1 : -1, hand = [act.rh, act.lh];
      f.keys.forEach((o, i) => {
        if (act.hit && act.hit[i]) f.press[i] = 1; f.press[i] = Math.max(0, f.press[i] - dt * 6);
        const along = hand[i] == null ? (i ? -0.16 : 0.16) : Math.max(-0.4, Math.min(0.4, 0.7 * (hand[i] - 0.5) + (i ? -0.07 : 0.07))), go = Math.min(1, dt * 9);
        o.position.x += (K.keys[0] + way * along - o.position.x) * go; o.position.y += (K.keys[1] + (act.on[i] ? 0.03 : 0.015) - 0.025 * f.press[i] - o.position.y) * Math.min(1, dt * 18);
      });
    }

    /* the three people: two at the consoles, one at the bellows. Built figures, posed by hand (looks only). */
    function makePeople() {
      if (st.figures || !TL || !TL.person || !st.ready || sculpted()) return;
      const mk = (seedN) => { try { return TL.person(THREE, { people: st.people, role: 'worker', seed: seedN, built: true }); } catch (e) { return null; } };
      const figs = [];
      OS.organists.forEach((o, i) => {
        const g = mk(11 + i * 5);
        if (!g) return;
        const P = g.userData.person;
        let at;
        if (o.at) at = new THREE.Vector3(...o.at);
        else if (seatNodes[o.seat]) at = seatNodes[o.seat].getWorldPosition(new THREE.Vector3());
        else return;
        g.position.set(at.x, at.y - P.legH + 0.03, at.z);
        g.rotation.y = (o.faceDeg * Math.PI) / 180;
        holder.add(g);
        if (o.bench) bench(at);
        figs.push({ g, P, organ: o.organ, spec: o, press: [0, 0], pedal: 0 });
      });
      if (pumperNode) {
        const g = mk(29);
        if (g) {
          const p = pumperNode.getWorldPosition(new THREE.Vector3());
          g.position.set(p.x, p.y - 0.1, p.z); g.rotation.y = (OS.pumper.faceDeg * Math.PI) / 180;
          holder.add(g);
          figs.push({ g, P: g.userData.person, pumper: true });
        }
      }
      st.figures = figs;
    }
    function poseFigure(f, dt) {
      const P = f.P;
      if (f.pumper) {
        const b = st.breath;
        P.torso.rotation.x = 0.12 + 0.22 * b;
        for (const a of P.arms) a.rotation.x = -0.75 - 0.6 * b;
        for (const l of P.legs) l.rotation.x = 0;
        P.legs[0].rotation.x = -0.18 * b; P.legs[1].rotation.x = 0.1 * b;
        return;
      }
      const act = f.now || { rh: null, lh: null, ped: null, n: 0, on: [0, 0, 0] };
      /* seated: thighs out over the pedals, leaning to the keys */
      const pedalSwing = act.ped != null ? (act.ped - 0.5) : 0;
      P.legs[0].rotation.x = -1.3 + (act.on[2] && act.ped != null && act.ped < 0.5 ? -0.12 : 0);
      P.legs[1].rotation.x = -1.3 + (act.on[2] && act.ped != null && act.ped >= 0.5 ? -0.12 : 0);
      P.legs[0].rotation.z = -0.08 - 0.12 * pedalSwing; P.legs[1].rotation.z = 0.08 - 0.12 * pedalSwing;
      P.torso.rotation.x = 0.16 + 0.05 * Math.min(1, act.n / 6);
      P.torso.rotation.z = 0.05 * Math.sin(st.t * 1.3 + (f.spec.faceDeg || 0)) * Math.min(1, act.n / 4);
      if (P.head) P.head.rotation.x = 0.22;
      /* hands over the keys: across by the pitch, down a touch on each new note */
      const reach = -1.05 - 0.08 * Math.max(0, 1 - f.spec.keysZ);
      const handTo = [act.rh, act.lh];
      for (let i = 0; i < 2; i++) {
        const a = P.arms[i];
        f.press[i] = Math.max(0, f.press[i] - dt * 9) + (act.on[i] ? 1 : 0) * 0;
        if (act.hit && act.hit[i]) f.press[i] = 1;
        const across = handTo[i] == null ? (i ? 0.12 : -0.12) : -0.45 * (handTo[i] - 0.5) + (i ? 0.06 : -0.06);
        a.rotation.x += ((reach + 0.1 * f.press[i]) - a.rotation.x) * Math.min(1, dt * 14);
        a.rotation.z += (across - a.rotation.z) * Math.min(1, dt * 10);
      }
    }

    /* ---- the organ: what sounds now, from the music's clock */
    function notesFor(slug) {
      if (st.notesCache.has(slug)) return st.notesCache.get(slug);
      const slot = { ready: false, P: null };
      st.notesCache.set(slug, slot);
      const url = (opts.musicBase || '') + OS.notes.replace('<slug>', slug);
      if (typeof fetch === 'function') fetch(url).then((r) => (r.ok ? r.json() : null)).then((j) => { if (j && j.notes) { slot.P = prepare(j.notes); slot.ready = true; } }).catch(() => {});
      return slot;
    }
    let lastOn = { great: new Set(), transept: new Set() };
    function stepOrgan(dt, clock) {
      const G = OS.glow;
      const s = clock ? clock() : null;
      const slug = s && s.playing && typeof s.track === 'string' && s.track.indexOf('organ-') === 0 ? s.track.slice(6) : null;
      const slot = slug ? notesFor(slug) : null;
      const now = slot && slot.ready ? sounding(slot.P, s.at) : [];
      st.piece = slug;
      const target = { great: new Set(), transept: new Set() };
      const per = { great: { rh: [], lh: [], ped: [], n: 0 }, transept: { rh: [], lh: [], ped: [], n: 0 } };
      const onNow = { great: new Set(), transept: new Set() };
      for (const n of now) {
        const o = n.organ === 'transept' ? 'transept' : 'great', R = slot.P.by[o], pipes = st.pipes[o];
        if (!R || !pipes.length) continue;
        const norm = R.hi > R.lo ? (n.pitch - R.lo) / (R.hi - R.lo) : 0.5;
        target[o].add(pipeFor(n.pitch, R.lo, R.hi, pipes.length));
        const pp = per[o]; pp.n++;
        (n.track === 3 ? pp.ped : n.track === 2 ? pp.lh : pp.rh).push(norm);
        onNow[o].add(n);
      }
      for (const o of ['great', 'transept']) {
        st.sounding[o] = per[o].n;
        for (let i = 0; i < st.pipes[o].length; i++) {
          const P = st.pipes[o][i], on = target[o].has(i);
          const k = dt / Math.max(0.005, on ? G.attackS : G.releaseS);
          P.v = Math.max(0, Math.min(1, P.v + (on ? k : -k)));
          P.mat.emissiveIntensity = G.emissive * P.v;
          if (P.halo) P.halo.material.opacity = G.halo * P.v;
        }
        const act = Math.min(1, per[o].n / 6);
        if (backs[o]) backs[o].traverse((m) => { if (m.isMesh) m.material.emissiveIntensity += (G.back * act - m.material.emissiveIntensity) * Math.min(1, dt * 6); });
      }
      /* the organists' hands follow their own lines; a note that began since the last frame presses a key */
      const avg = (a) => (a.length ? a.reduce((x, y) => x + y, 0) / a.length : null);
      if (st.figures) for (const f of st.figures) {
        if (f.pumper) continue;
        const pp = per[f.organ], fresh = [...onNow[f.organ]].filter((n) => !lastOn[f.organ].has(n));
        f.now = { rh: avg(pp.rh), lh: avg(pp.lh), ped: avg(pp.ped), n: pp.n, on: [pp.rh.length > 0, pp.lh.length > 0, pp.ped.length > 0],
          hit: [fresh.some((n) => n.track === 1 || !n.track), fresh.some((n) => n.track === 2)] };
      }
      lastOn = onNow;
      /* the bellows: a slow breath at rest, quicker and deeper while the organ sounds */
      const B = OS.bellows, act = Math.min(1, (st.sounding.great + st.sounding.transept) / 8);
      const period = B.breathS[0] + (B.breathS[1] - B.breathS[0]) * act;
      st.bphase = ((st.bphase || 0) + dt / period) % 1;
      st.breath = 0.5 - 0.5 * Math.cos(st.bphase * Math.PI * 2);
      lids.forEach((L, i) => {
        const ph = 0.5 - 0.5 * Math.cos((st.bphase + i / Math.max(1, lids.length)) * Math.PI * 2);
        const lift = B.liftRad * (B.rest + (1 - B.rest) * (0.35 + 0.65 * act) * ph);
        L.o.quaternion.copy(L.q); L.o.rotateZ(lift);
      });
    }

    /* ---- the frame */
    const sunL = new THREE.Vector3(), lastSun = new THREE.Vector3(0, -2, 0);
    function update(dt, ctx) {
      st.t += dt;
      if (!st.ready) return;
      makePeople();
      inv.copy(holder.matrix).invert();
      const light = Math.max(0, Math.min(1, ctx.light == null ? 1 : ctx.light)), over = ctx.overcast || 0;
      hemi.intensity = LS.hemi.night + (LS.hemi.day - LS.hemi.night) * light;
      /* the glass: bright by day, a shade under cloud, nearly dark at night */
      const gl = LS.glass.night + (LS.glass.day - LS.glass.night) * light * (1 - 0.35 * over);
      if (Math.abs(gl - st.glassLevel) > 0.03) { st.glassLevel = gl; drawGlass(gl); }
      /* the sunbeams: where the sun is, in the hall's own frame; rebuilt when it has moved a degree */
      if (ctx.sunDir) {
        sunL.copy(ctx.sunDir).transformDirection(inv);
        if (sunL.dot(lastSun) < Math.cos(Math.PI / 180)) { lastSun.copy(sunL); buildShafts({ x: -sunL.x, y: -sunL.y, z: -sunL.z }); }
        const up = Math.max(0, Math.min(1, (sunL.y - LS.shafts.sunUpAt) / 0.12));
        shaftMat.uniforms.uStr.value = up * light * (1 - 0.85 * over);
      }
      shaftMat.uniforms.uTime.value = st.t;
      if (ctx.camera) camLocal.copy(ctx.camera.position).applyMatrix4(inv);
      stepFlames(dt, ctx.camera ? camLocal : null);
      stepOrgan(dt, ctx.clock);
      if (st.figures) for (const f of st.figures) if (f.keys) overKeys(f, dt); else if (!f.still) poseFigure(f, dt);
    }
    function render(renderer, camera) {
      const tm = renderer.toneMapping, te = renderer.toneMappingExposure;
      if (THREE.ACESFilmicToneMapping !== undefined) { renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = LS.exposure; }
      renderer.render(scene, camera);
      renderer.toneMapping = tm; renderer.toneMappingExposure = te;
    }

    return {
      scene, holder, room: S.room, spec: S,
      get ready() { return st.ready; }, get failed() { return st.failed; },
      onReady(cb) { if (st.ready) cb(); else if (!st.failed) st.wait.push(cb); },
      /** Stand the hall in the world: its matrix (hall metres -> world). */
      place(matrix, people) { holder.matrix.copy(matrix); holder.updateMatrixWorld(true); lastSun.set(0, -2, 0); if (people && people !== st.people && !st.figures) st.people = people; },
      /** A step in the hall's own metres: where you end up, and whether it took you out of the west door. */
      walk(a, b) {
        if (outOf(S.exit, b) && Math.abs(a.x) < S.exit.halfWidth) return { x: b.x, z: b.z, exit: true };
        const p = slide(S.walk, a, b, extraBlocks);
        return { x: p.x, z: p.z, exit: false };
      },
      update, render,
      /** For a proof or a check: what is showing. */
      state: () => ({ ready: st.ready, windows: st.windows.length, shaftsLit: st.shaftsLit, flames: st.flames.length, lights: slots.filter((s) => s.flame).length,
        piece: st.piece, sounding: { ...st.sounding }, pipes: { great: st.pipes.great.length, transept: st.pipes.transept.length }, people: st.figures ? st.figures.length : 0, glass: st.glassLevel }),
    };
  }

  const Cathedral = { create, walkable, slide, pipeFor, prepare, sounding, flicker, windowsOf, shaftOf, inwardOf };
  global.Cathedral = Cathedral;
  if (typeof module !== 'undefined' && module.exports) module.exports = Cathedral;
})(typeof window !== 'undefined' ? window : globalThis);
