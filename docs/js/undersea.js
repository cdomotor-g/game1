/**
 * What there is to see under a submarine's own water: the sea floor and the light that moves on it, weed, stones, what was
 * lost there long ago, the fish, and the water's own colour and gloom round your eye. Looks only, and only while you drive
 * one (docs/js/rove.js stage). Every number is components.json world.rove.undersea; nothing here is picked with Math.random.
 *
 *   Undersea.stage(THREE, o)   { group, clearAt(x, z), step(dt, at, cam), look(scene, lights, cam), dispose() }
 *
 * `o`: spec, C the channel, bed(x, z) and bendX(z), seaY, nearZ and endZ the water's two ends, near and farZ the landings,
 * deepOf(x, z), seed, wood (post colours), way, load(h, cb) for the fish the game already has.
 */
(function (global) {
  'use strict';
  const clamp = (v, a, b) => (v < a ? a : v > b ? b : v), mix = (a, b, t) => a + (b - a) * t;
  function rng(seed) { let h = 2166136261; for (const c of String(seed)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); let s = (h >>> 0) % 2147483646 + 1; return () => ((s = (s * 16807) % 2147483647) / 2147483647); }

  /** The net of light the waves throw: bright lines round soft cells, and it tiles. */
  function netOf(THREE, n, cells, seed) {
    const c = document.createElement('canvas'); c.width = c.height = n; const x = c.getContext('2d'), img = x.createImageData(n, n), r = rng(seed), P = []; for (let i = 0; i < cells; i++) P.push([r() * n, r() * n]);
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      let a = 1e9, b = 1e9; for (const p of P) { let dx = Math.abs(p[0] - i), dy = Math.abs(p[1] - j); dx = Math.min(dx, n - dx); dy = Math.min(dy, n - dy); const d = dx * dx + dy * dy; if (d < a) { b = a; a = d; } else if (d < b) b = d; }
      const w = Math.sqrt(n * n / cells), k = clamp(1 - (Math.sqrt(b) - Math.sqrt(a)) / (w * 0.42), 0, 1), v = 255 * k * k * k, q = (j * n + i) * 4; img.data[q] = img.data[q + 1] = img.data[q + 2] = v; img.data[q + 3] = 255;
    }
    x.putImageData(img, 0, 0); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
  }
  /** Sand: grains, and the ripples the water leaves. */
  function sandOf(THREE, seed) {
    const n = 256, c = document.createElement('canvas'); c.width = c.height = n; const x = c.getContext('2d'), img = x.createImageData(n, n), r = rng(seed), T = Math.PI * 2 / n;
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const w = Math.sin((j * 9 + 7 * Math.sin(i * T * 2) + 5 * Math.sin(i * T * 5 + 1)) * T), v = 224 + 17 * w + (r() - 0.5) * 22 - (r() < 0.012 ? 60 : 0), q = (j * n + i) * 4; img.data[q] = img.data[q + 1] = img.data[q + 2] = clamp(v, 0, 255); img.data[q + 3] = 255; }
    x.putImageData(img, 0, 0); const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
  }

  function stage(THREE, o) {
    const { spec: S, C, bed, bendX, seaY } = o, r = rng(`undersea|${o.seed}`), group = new THREE.Group(), made = [], keep = (x) => { made.push(x); return x; }, time = { value: 0 }, V3 = THREE.Vector3;
    group.name = 'undersea';
    const col = (c) => new THREE.Color(c), long = o.nearZ - o.endZ, half = C.halfM, M4 = THREE.Matrix4, q = new THREE.Quaternion(), e = new THREE.Euler(), p3 = new V3(), s3 = new V3(), me = new M4();
    const solid = (colour, opt) => keep(new THREE.MeshLambertMaterial({ color: colour, ...(opt || {}) }));
    const put = (x, y, z, rx, ry, rz, sx, sy, sz) => me.compose(p3.set(x, y, z), q.setFromEuler(e.set(rx, ry, rz)), s3.set(sx, sy === undefined ? sx : sy, sz === undefined ? sx : sz)).clone();
    const many = (geo, mat, list, name) => { if (!list.length) return null; const im = new THREE.InstancedMesh(geo, mat, list.length); list.forEach((m, i) => { im.setMatrixAt(i, m.m || m); if (m.c) im.setColorAt(i, m.c); }); im.frustumCulled = false; im.name = name; made.push(im); group.add(im); return im; };
    /** What stands in the water moves with it: `by` in GLSL, with the time and where it stands. */
    const sway = (mat, by) => { mat.onBeforeCompile = (sh) => { sh.uniforms.uSea = time; sh.vertexShader = `uniform float uSea;\n${sh.vertexShader}`.replace('#include <begin_vertex>', `#include <begin_vertex>\n#ifdef USE_INSTANCING\nvec3 at = instanceMatrix[3].xyz;\n#else\nvec3 at = vec3(0.);\n#endif\n${by}`); }; mat.customProgramCacheKey = () => by; return mat; };

    /* ---- the floor: one strip down the channel, closer cut than the country round it */
    const cross = 26, rows = Math.max(2, Math.round(long / S.floor.stepM)), pos = [], uv = [], cols = [], idx = [], sand = col(S.floor.sand), silt = col(S.floor.silt), tint = new THREE.Color();
    for (let j = 0; j <= rows; j++) { const z = o.nearZ - (long * j) / rows; for (let i = 0; i <= cross; i++) {
      const w = ((i / cross) * 2 - 1) * (half + 1.6), x = bendX(z) + w, d = clamp(o.deepOf(x, z) / C.deepM, 0, 1), y = bed(x, z) + 0.05 + (d > 0.05 ? S.floor.bumpM * d * (Math.sin(x * 0.31 + z * 0.11) + Math.sin(z * 0.23 - x * 0.17)) * 0.5 : 0);
      pos.push(x, y, z); uv.push(x / S.floor.tileM, z / S.floor.tileM); tint.copy(sand).lerp(silt, clamp(d * 0.75 + 0.18 * Math.sin(x * 0.09 + z * 0.05), 0, 1)); cols.push(tint.r, tint.g, tint.b); if (j < rows && i < cross) { const a = j * (cross + 1) + i, b = a + cross + 1; idx.push(a, a + 1, b, a + 1, b + 1, b); } } }
    const floor = keep(new THREE.BufferGeometry()); floor.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); floor.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); floor.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3)); floor.setIndex(idx); floor.computeVertexNormals();
    const grain = keep(sandOf(THREE, 'sand')), net = keep(netOf(THREE, 256, 26, 'net')), net2 = keep(net.clone()); net2.needsUpdate = true; const ground = new THREE.Mesh(floor, solid('#ffffff', { map: grain, vertexColors: true, side: THREE.DoubleSide })); ground.name = 'sea-floor'; group.add(ground);
    /* light laid over the water's colour goes out with distance: it must not add the colour of the distance on top */
    const dims = (m) => { m.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <fog_fragment>', '#ifdef USE_FOG\n gl_FragColor.a *= 1. - smoothstep(fogNear, fogFar, vFogDepth);\n#endif'); }; m.customProgramCacheKey = () => 'dims'; return m; };
    /* the light on the floor: two nets, one over the other, going different ways */
    const lit = [net, net2].map((map, i) => { map.repeat.set(S.floor.tileM / (i ? 11 : 7), S.floor.tileM / (i ? 11 : 7)); const m = new THREE.Mesh(floor, dims(keep(new THREE.MeshBasicMaterial({ map, color: S.light.colour, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2 - i, polygonOffsetUnits: -4, side: THREE.DoubleSide })))); m.visible = false; group.add(m); return m; });

    /* ---- the water from underneath */
    const w = half * 2 + C.bendM * 2 + 24, sheet = keep(new THREE.PlaneGeometry(w, long + 20)), skin = keep(net.clone()); skin.needsUpdate = true; skin.repeat.set(w / 9, (long + 20) / 9);
    const roof = new THREE.Mesh(sheet.rotateX(Math.PI / 2), dims(keep(new THREE.MeshBasicMaterial({ map: skin, color: S.light.colour, transparent: true, opacity: 0.55, blending: THREE.AdditiveBlending, depthWrite: false })))); roof.position.set(0, seaY - 0.02, (o.nearZ + o.endZ) / 2); roof.visible = false; group.add(roof);
    const pale = new THREE.Mesh(sheet, keep(new THREE.MeshBasicMaterial({ color: S.light.roof, transparent: true, opacity: 0.6, depthWrite: false }))); pale.position.copy(roof.position); pale.position.y += 0.01; pale.visible = false; group.add(pale);

    /* ---- what grows and lies there. Nothing tall stands in the fairway, so there is always a way through */
    const spot = (from, to) => { const z = o.nearZ - 10 - r() * (long - 24), s = r() < 0.5 ? -1 : 1, x = bendX(z) + s * mix(from, to, r()); return { x, z, d: o.deepOf(x, z), y: bed(x, z) }; };
    const blade = keep(new THREE.BufferGeometry()); { const P = [], N = [], I = [], U = []; for (let b = 0; b < 4; b++) { const a = (b * Math.PI) / 4, off = b * P.length / 3, cx = Math.cos(a), sx = Math.sin(a), base = P.length / 3; for (let k = 0; k <= 6; k++) { const t = k / 6, wd = 0.085 * Math.sin(Math.PI * (0.18 + t * 0.8)) * (1 + 0.3 * Math.sin(k * 2.1)), ox = Math.cos(b * 2.4) * 0.12, oz = Math.sin(b * 2.4) * 0.12, h = t * (1 - b * 0.13); for (const s of [-1, 1]) { P.push(ox + cx * wd * s, h, oz + sx * wd * s); N.push(-sx, 0.5, cx); U.push((s + 1) / 2, h); } if (k < 6) { const i = base + k * 2; I.push(i, i + 1, i + 2, i + 1, i + 3, i + 2); } } } blade.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); blade.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); blade.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); blade.setIndex(I); }
    const greens = S.weed.colours.map(col), beds = Array.from({ length: Math.round(long / S.weed.bedEveryM) }, () => spot(half * 0.28, half - 4)), kelp = [], grass = [];
    for (const b of beds) { const tall = b.d > 4, n = Math.round(mix(S.weed.least, S.weed.most, r())); for (let i = 0; i < n; i++) { const a = r() * 6.3, l = Math.sqrt(r()) * (tall ? 3.2 : 2.2), x = b.x + Math.cos(a) * l, z = b.z + Math.sin(a) * l, d = o.deepOf(x, z); if (d < 0.9) continue; const h = tall ? clamp(d * mix(0.35, 0.72, r()), 1, S.weed.tallM) : Math.min(d - 0.4, mix(0.4, 1, r())); (tall ? kelp : grass).push({ m: put(x, bed(x, z), z, 0, r() * 6.3, 0, tall ? 1.7 + r() : 1, h, tall ? 1.7 + r() : 1), c: greens[Math.floor(r() * greens.length)].clone().multiplyScalar(0.8 + r() * 0.4) }); } }
    const leaf = 'float bend = uv.y * uv.y; float ph = at.x * .31 + at.z * .23; transformed.x += bend * (.16 * sin(uSea * .9 + ph) + .05 * sin(uSea * 2.1 + ph * 2. + uv.y * 5.)); transformed.z += bend * .12 * sin(uSea * .7 + ph * 1.7);';
    many(blade, sway(solid('#ffffff', { side: THREE.DoubleSide }), leaf), kelp.concat(grass), 'weed');
    const rocks = [], sponge = [], bits = S.life.map(col);
    for (let i = 0; i < long / S.rocks.everyM; i++) { const b = spot(half * 0.2, half - 3), n = 1 + Math.floor(r() * 4); for (let k = 0; k < n; k++) { const x = b.x + (r() - 0.5) * 3, z = b.z + (r() - 0.5) * 3, h = mix(0.2, S.rocks.mostM, r() * r()) * Math.min(1, o.deepOf(x, z) / 4); if (h < 0.12) continue; rocks.push({ m: put(x, bed(x, z) + h * 0.15, z, r() * 3, r() * 6, r() * 3, h, h * 0.7, h * (0.8 + r() * 0.5)), c: col(S.rocks.colour).multiplyScalar(0.75 + r() * 0.5) }); if (r() < 0.55) sponge.push({ m: put(x + (r() - 0.5) * h, bed(x, z) + h * 0.55, z + (r() - 0.5) * h, 0, r() * 6, 0, 0.12 + r() * 0.3), c: bits[Math.floor(r() * bits.length)] }); } }
    many(keep(new THREE.DodecahedronGeometry(1, 1)), solid('#ffffff', { flatShading: true }), rocks, 'rocks');
    /* sponges and anemones: a tuft of fingers */
    const tuft = keep(new THREE.BufferGeometry()); { const g = new THREE.ConeGeometry(0.16, 1, 5, 2).toNonIndexed(), P = [], N = [], U = []; const v = new V3(), n = new V3(), eu = new THREE.Euler(); for (let k = 0; k < 9; k++) { const a = k * 2.4, l = k ? 0.35 + 0.02 * k : 0; eu.set(Math.sin(a) * l, 0, -Math.cos(a) * l); for (let i = 0; i < g.attributes.position.count; i++) { v.fromBufferAttribute(g.attributes.position, i); v.y += 0.5; v.applyEuler(eu); n.fromBufferAttribute(g.attributes.normal, i).applyEuler(eu); P.push(v.x, v.y, v.z); N.push(n.x, n.y, n.z); U.push(0, v.y); } } g.dispose(); tuft.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); tuft.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); tuft.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); }
    many(tuft, sway(solid('#ffffff'), 'transformed.x += uv.y * .1 * sin(uSea * 1.3 + at.x + at.z);'), sponge, 'sponges');

    /* ---- what was lost there: a drowned hall, a wreck, a spilt cargo of jars, taken in turn along the way */
    const stone = solid(S.lost.stone, { flatShading: true }), moss = solid(S.lost.moss, { flatShading: true }), timber = solid(S.lost.timber, { flatShading: true }), clay = solid(S.lost.clay), gold = solid(S.lost.gold, { emissive: col(S.lost.gold).multiplyScalar(0.25) });
    const box = keep(new THREE.BoxGeometry(1, 1, 1)), drum = keep(new THREE.CylinderGeometry(0.5, 0.54, 1, 14)), jar = keep(new THREE.LatheGeometry([[0, 0], [0.09, 0.02], [0.27, 0.42], [0.3, 0.62], [0.2, 0.86], [0.1, 0.95], [0.1, 1.12], [0.15, 1.18]].map((a) => new THREE.Vector2(a[0], a[1])), 12));
    const lay = (g, geo, mat, x, y, z, sx, sy, sz, rx, ry, rz) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.scale.set(sx, sy, sz); m.rotation.set(rx || 0, ry || 0, rz || 0); g.add(m); return m; };
    const LOST = {
      hall(g) {
        for (let i = 0; i < 3; i++) lay(g, box, stone, 0, 0.12 + i * 0.3, 0, 9 - i * 0.9, 0.34, 12 - i * 0.9);
        for (const sx of [-1, 1]) for (let k = 0; k < 4; k++) { const h = [4.6, 2.1, 4.6, 1.1][(k + (sx > 0 ? 1 : 0)) % 4], x = sx * 2.7, z = -3.9 + k * 2.6, n = Math.ceil(h / 0.92); for (let i = 0; i < n; i++) lay(g, drum, (i + k) % 4 === 2 ? moss : stone, x + Math.sin(i * 3 + k) * 0.03, 1.35 + i * 0.92, z, 0.86 - i * 0.025, 0.9, 0.86 - i * 0.025, 0, i); if (h > 4) lay(g, box, stone, x, 1.02 + n * 0.92, z, 1.25, 0.3, 1.25); }
        lay(g, box, moss, -2.7, 6.02, -2.6, 1.1, 0.5, 4.1); for (let i = 0; i < 4; i++) lay(g, drum, i % 2 ? moss : stone, 0.4 + i * 0.95, 1.2 - i * 0.22, 5.2 + i * 0.16, 0.84, 0.9, 0.84, 0, 0.2, 1.5); lay(g, box, stone, 0, 1.6, -4.6, 1.5, 1.5, 1.2); lay(g, drum, gold, 0, 2.5, -4.6, 0.5, 0.35, 0.5);
      },
      wreck(g) {
        lay(g, box, timber, 0, 0.35, 0, 0.35, 0.4, 13); for (let k = 0; k < 11; k++) { const z = -5.6 + k * 1.12, f = Math.sin(Math.PI * clamp((k + 1.2) / 12.4, 0, 1)), R = 0.7 + 1.9 * f, gone = [3, 4, 8].includes(k); for (const s of [-1, 1]) { if (gone && s > 0) continue; for (let i = 0; i < 5; i++) { const a0 = i * 0.33, a1 = a0 + 0.33, y0 = 0.4 + R * (1 - Math.cos(a0)) * 1.1, y1 = 0.4 + R * (1 - Math.cos(a1)) * 1.1, x0 = s * R * Math.sin(a0), x1 = s * R * Math.sin(a1); if (gone && i > 2) break; lay(g, box, timber, (x0 + x1) / 2, (y0 + y1) / 2, z, 0.17, Math.hypot(x1 - x0, y1 - y0) * 1.12, 0.2, 0, 0, Math.atan2(-(x1 - x0), y1 - y0)); } } }
        for (let k = 0; k < 5; k++) lay(g, box, k % 2 ? moss : timber, -1.05 - k * 0.32, 0.75 + k * k * 0.11, -0.5, 0.07, 0.36, 10 - k, 0, 0, 1.15 - k * 0.2); const mast = lay(g, drum, timber, 2.4, 1.5, 1.2, 0.34, 8.6, 0.34, 0.5, 0.2, 1.05); mast.name = 'mast'; lay(g, box, moss, 0, 1, 6.2, 0.28, 2.6, 0.3, 0.4);
        lay(g, box, timber, 1.2, 0.5, -1.8, 1.1, 0.6, 0.7, 0, 0.5); for (let i = 0; i < 9; i++) lay(g, drum, gold, 1.2 + Math.cos(i * 2.4) * 0.35, 0.86 + (i % 3) * 0.05, -1.8 + Math.sin(i * 2.4) * 0.22, 0.17, 0.05, 0.17, i, 0, i * 0.7);
      },
      jars(g) { for (let i = 0; i < 26; i++) { const a = i * 2.4, l = 0.35 * Math.sqrt(i) * 1.5, k = 0.9 + ((i * 7) % 5) * 0.08; lay(g, jar, clay, Math.cos(a) * l, i % 5 ? 0.2 : -0.1, Math.sin(a) * l, k, k, k, i % 5 ? 1.45 : 0.15, a, i % 5 ? i : 0.1); } },
    };
    const turns = Object.keys(LOST), n0 = Math.floor(r() * turns.length), lost = []; let place = 0;
    for (let z = o.near - S.lost.fromM; z > o.farZ + S.lost.fromM; z -= S.lost.everyM) { const s = r() < 0.5 ? -1 : 1, x = bendX(z) + s * (half - 5 - C.slopeM - S.lost.offM * r()), g = new THREE.Group(); const what = turns[(n0 + place++) % turns.length]; LOST[what](g); lost.push({ x, z, y: bed(x, z), k: S.lost.size[what] }); g.position.set(x, bed(x, z) - 0.15, z); g.rotation.set((r() - 0.5) * 0.1, r() * 6.3, (r() - 0.5) * 0.14); group.add(g); }

    /* ---- lamps on stones down both sides of the deep, in the colours of the posts above them, so the way can be read below too */
    const post = keep(new THREE.CylinderGeometry(0.16, 0.34, 1.5, 7)), bulb = keep(new THREE.OctahedronGeometry(0.24)), side = { '1': [], '-1': [] }, feet = [];
    for (let z = o.near - 40; z > o.farZ + 30; z -= C.postEveryM / 2) for (const s of [-1, 1]) { const x = bendX(z) + s * (half - 5 - C.slopeM + 1), y = bed(x, z); if (o.deepOf(x, z) < 3) continue; feet.push(put(x, y + 0.7, z, 0, z, 0, 1)); side[s].push(put(x, y + 1.72, z, 0, 0, 0, 1)); }
    many(post, stone, feet, 'lamp-stones'); const lamps = [1, -1].map((s) => { const m = keep(new THREE.MeshBasicMaterial({ color: s * o.way > 0 ? S.lamps.pale : S.lamps.red })); many(bulb, m, side[s], 'sea-lamps'); return m; });

    /* ---- shafts of light from the surface, round your eye */
    const fade = document.createElement('canvas'); fade.width = 32; fade.height = 128; { const x = fade.getContext('2d'), g1 = x.createLinearGradient(0, 0, 0, 128); g1.addColorStop(0, 'rgba(255,255,255,.95)'); g1.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g1; x.fillRect(0, 0, 32, 128); x.globalCompositeOperation = 'destination-in'; const g2 = x.createLinearGradient(0, 0, 32, 0); g2.addColorStop(0, 'rgba(0,0,0,0)'); g2.addColorStop(0.5, 'rgba(0,0,0,1)'); g2.addColorStop(1, 'rgba(0,0,0,0)'); x.fillStyle = g2; x.fillRect(0, 0, 32, 128); }
    const beam = keep(new THREE.CanvasTexture(fade)), ray = keep(new THREE.PlaneGeometry(1, 1)), shafts = new THREE.Group(); group.add(shafts); shafts.visible = false;
    for (let i = 0; i < S.light.shafts; i++) { const m = new THREE.Mesh(ray, keep(new THREE.MeshBasicMaterial({ map: beam, color: S.light.colour, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false }))), hgt = C.deepM * 1.05; m.scale.set(1.2 + r() * 2.6, hgt, 1); m.userData = { x: r() * 48, z: r() * 48, ph: r() * 6.3 }; shafts.add(m); }
    /* ---- and specks drifting in it */
    const dust = new Float32Array(S.specks.many * 3); for (let i = 0; i < dust.length; i++) dust[i] = r(); const dg = keep(new THREE.BufferGeometry()); dg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(dust.length), 3)); const dot = document.createElement('canvas'); dot.width = dot.height = 32; { const x = dot.getContext('2d'), g1 = x.createRadialGradient(16, 16, 0, 16, 16, 16); g1.addColorStop(0, 'rgba(255,255,255,1)'); g1.addColorStop(0.45, 'rgba(255,255,255,.7)'); g1.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g1; x.fillRect(0, 0, 32, 32); }
    const specks = new THREE.Points(dg, keep(new THREE.PointsMaterial({ map: keep(new THREE.CanvasTexture(dot)), color: S.specks.colour, size: S.specks.sizeM, transparent: true, opacity: 0.55, depthWrite: false }))); specks.frustumCulled = false; specks.visible = false; group.add(specks);

    /* ---- the fish: the ones your own nets bring up, in shoals that part for her */
    const shoals = []; let gone = false;
    if (o.load) o.load({ id: S.fish.model }, (root) => {
      if (gone) return;
      for (const k of S.fish.shoals) {
        const node = root.getObjectByName(k.fish); let mesh = null; if (node) node.traverse((x) => { if (x.isMesh && !mesh) mesh = x; }); if (!mesh) continue;
        const mat = keep(mesh.material.clone()); sway(mat, `transformed.x += ${(0.16 / Math.max(0.3, k.longM)).toFixed(3)} * position.z * sin(uSea * ${k.beat.toFixed(1)} + position.z * ${(3 / k.longM).toFixed(2)} + at.x * 3. + at.z * 2.) * ${k.longM.toFixed(2)};`);
        const im = new THREE.InstancedMesh(mesh.geometry, mat, k.many); im.frustumCulled = false; im.name = k.fish; made.push(im); group.add(im);
        shoals.push({ k, im, c: null, a: r() * 6.3, shy: 0, all: Array.from({ length: k.many }, () => ({ x: (r() + r() - 1) * k.wideM, y: (r() + r() - 1) * k.wideM * 0.32, z: (r() + r() - 1) * k.wideM * 1.3, s: k.size * (0.8 + r() * 0.4), ph: r() * 6.3 })) });
      }
    });
    const home = (s, at, ahead) => { const z = clamp(at.z - o.wayZ * mix(...S.fish.aheadM, ahead), o.endZ + 20, o.nearZ - 20), x = bendX(z) + (r() - 0.5) * half * 0.9, d = o.deepOf(x, z); s.c = new V3(x, seaY - clamp(d * mix(0.3, 0.75, r()), 0.8, Math.max(0.9, d - 1)), z); };
    function swim(dt, at) {
      if (!at) return; o.wayZ = shoals.lastZ === undefined || Math.abs(at.z - shoals.lastZ) < 1e-5 ? o.wayZ || 1 : at.z < shoals.lastZ ? 1 : -1; shoals.lastZ = at.z;
      for (const s of shoals) {
        if (!s.c) home(s, at, r()); if ((s.c.z - at.z) * o.wayZ > S.fish.behindM) home(s, at, 1);
        const d = Math.hypot(s.c.x - at.x, s.c.y - at.y, s.c.z - at.z), near = clamp(1 - d / S.fish.shyM, 0, 1); s.shy += (near - s.shy) * Math.min(1, dt * 2.5);
        s.a += dt * s.k.mps / s.k.roundM; const cx = Math.cos(s.a) * s.k.roundM, cz = Math.sin(s.a) * s.k.roundM, yaw = Math.atan2(-Math.sin(s.a), Math.cos(s.a)), cy = Math.cos(yaw), sy = Math.sin(yaw), out = s.shy * 3.2;
        s.all.forEach((f, i) => {
          const wide = 1 + s.shy * 1.6, lx = f.x * wide, lz = f.z * (1 + s.shy * 0.5), dx = s.c.x + cx - at.x, dl = Math.sign(dx || 1) * out, x = s.c.x + cx + lx * cy + lz * sy + dl, z = s.c.z + cz - lx * sy + lz * cy, lo = bed(x, z) + 0.5, y = clamp(s.c.y + f.y * wide + Math.sin(time.value * 0.6 + f.ph) * 0.18, lo, Math.max(lo, seaY - 0.35));
          s.im.setMatrixAt(i, me.compose(p3.set(x, y, z), q.setFromEuler(e.set(0, yaw + 0.22 * Math.sin(time.value * 0.8 + f.ph), 0)), s3.setScalar(f.s)));
        });
        s.im.instanceMatrix.needsUpdate = true;
      }
    }

    const shallow = col(S.water.shallow), dark = col(S.water.deep), here = new THREE.Color(), on = [roof, pale, shafts, specks, ...lit];
    let day = 1;
    return {
      group,
      /** How deep the water is clear over what was lost there: she is lifted over it as she comes, not driven through it. */
      clearAt(x, z) { let d = 99; for (const l of lost) { const [wide, high] = l.k, t = clamp(1 - (Math.hypot(x - l.x, z - l.z) - wide) / S.lost.liftM, 0, 1); if (t > 0) d = Math.min(d, seaY - l.y - high * t * t * (3 - 2 * t)); } return d; },
      step(dt, at, cam) {
        time.value += dt; const t = time.value; net.offset.set(t * 0.021, t * 0.013); net2.offset.set(-t * 0.015, t * 0.018); skin.offset.set(t * 0.012, -t * 0.017);
        swim(dt, at); if (!cam || !shafts.visible) return;
        const c = cam.position, B = 48;
        for (const m of shafts.children) { const u = m.userData, wrap = (v, o1) => ((((v - o1) % B) + B * 1.5) % B) - B / 2 + o1, x = wrap(u.x, c.x), z = wrap(u.z, c.z), d = Math.hypot(x - c.x, z - c.z); m.position.set(x, seaY - m.scale.y / 2, z); m.rotation.set(0, Math.atan2(c.x - x, c.z - z), 0.16); m.material.opacity = day * S.light.shaft * clamp((d - 3) / 5, 0, 1) * clamp((B / 2 - d) / 9, 0, 1) * (0.55 + 0.45 * Math.sin(t * 0.5 + u.ph)) * (o.deepOf(x, z) > 1 ? 1 : 0); }
        const P = dg.attributes.position, b = S.specks.roomM; for (let i = 0; i < S.specks.many; i++) { const f = (v, o1) => { const g = v * b - o1; return ((g % b) + b) % b - b / 2 + o1; }; P.setXYZ(i, f(dust[i * 3], c.x) + Math.sin(t * 0.3 + i) * 0.2, Math.min(seaY - 0.1, f(dust[i * 3 + 1], c.y) + Math.sin(t * 0.21 + i * 2) * 0.2), f(dust[i * 3 + 2], c.z)); } P.needsUpdate = true;
      },
      /** Round your eye when it is under: the water's colour and how far you see through it, and the sun gone soft. `cam` null puts all of it away. */
      look(scene, L, cam) {
        const under = !!cam; for (const x of on) x.visible = under; if (L.dome) L.dome.visible = !under; if (!under) return false;
        day = clamp(L.light, 0, 1); const k = clamp((seaY - cam.position.y) / C.deepM, 0, 1); here.copy(shallow).lerp(dark, Math.sqrt(k)).multiplyScalar(mix(S.water.night, 1, day));
        scene.background = here; scene.fog.color.copy(here); scene.fog.near = S.water.nearM; scene.fog.far = mix(S.water.farM[1], S.water.farM[0], day);
        L.hemi.color.lerp(shallow, 0.6); L.hemi.intensity = mix(S.water.hemi[1], S.water.hemi[0], day); L.sun.intensity *= mix(0.75, 0.4, k);
        for (const m of lit) m.material.opacity = S.light.floor * day * mix(1, 0.55, k); roof.material.opacity = S.light.skin * day + 0.03; pale.material.opacity = 0.55 * day + 0.08; specks.material.opacity = 0.2 + 0.4 * day; return true;
      },
      dispose() { gone = true; for (const x of made) if (x && x.dispose) x.dispose(); },
    };
  }
  global.Undersea = { stage };
})(typeof window !== 'undefined' ? window : globalThis);
