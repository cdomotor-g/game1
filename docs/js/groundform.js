/*
 * game1 groundform - the ground of the 3D world as a real surface: grass, litter, sand,
 * stone and trodden earth with height in them, lit by the sun, wetted by the rain.
 *
 * What lies where is still docs/js/ground.js, read off the real Earth. This file is how it
 * LOOKS, and every number of that is data/ground.json `real`. The surfaces are the pictures
 * tools/ground/make-surfaces.mjs drew (docs/world/ground/surfaces: a colour and a height each).
 *
 *   on(spec)               is it drawn at all: not with ?ground=old, nor without WebGL 2
 *   kit(THREE, o)          the pictures one place needs, as two array textures, and the
 *                          uniforms its materials share; the pictures arrive when they arrive
 *   ground(THREE, kit)     the material the land wears
 *   country(THREE, o)      a plain material a cover, for the land you travel through
 *   way(THREE, kit, o)     the material a road or a lane wears, and strip() its geometry
 *   bits(THREE, kit, o)    tufts, stones, twigs and leaves standing round you
 *   tick(o)                time, wind, rain and weather, once a frame
 */
(function (global) {
  'use strict';
  const BASE = 'ground/surfaces/';
  const f = (x) => { const s = Number(x).toFixed(5); return s.includes('.') ? s : s + '.0'; };
  const lin = (c) => { c /= 255; return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
  const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const vec = (a) => `vec3(${a.map(f).join(', ')})`;

  const asked = (() => { try { return new URLSearchParams(global.location ? global.location.search : '').get('ground'); } catch (e) { return null; } })();
  const on = (spec, webgl2) => !!(spec && spec.real && webgl2 && asked !== 'old' && global.GroundSurfaces);

  /* ---------------------------------------------------------------- what every material shares */

  /** Written once a frame by tick(): x seconds, y how hard it rains, zw the wind. */
  const now = { value: null }, wx = { value: null };
  function tick(o) {
    if (!now.value) return;
    now.value.set(o.seconds % 3600, o.rain || 0, o.wind ? o.wind.x : 0, o.wind ? o.wind.y : 1);
  }

  /**
   * A tile of noise, 256 across: r broad, g middling, b fine, each stretched to fill 0 to 1, and in a
   * the crowns of a wood seen from above, for hills too far off for trees.
   */
  let noiseTex = null;
  function noise(THREE) {
    if (noiseTex) return noiseTex;
    const n = 256, px = new Uint8Array(n * n * 4);
    const h = (x, y, k) => { let s = Math.imul(x + k * 101, 374761393) ^ Math.imul(y + k * 57, 668265263); s = Math.imul(s ^ (s >>> 13), 1274126177); return ((s ^ (s >>> 16)) >>> 0) / 4294967296; };
    const vn = (u, v, p, k) => { const x = u * p, y = v * p, xi = Math.floor(x), yi = Math.floor(y), a = x - xi, b = y - yi, s = a * a * (3 - 2 * a), t = b * b * (3 - 2 * b), q = (i, j) => h((xi + i) % p, (yi + j) % p, k + p); return (q(0, 0) * (1 - s) + q(1, 0) * s) * (1 - t) + (q(0, 1) * (1 - s) + q(1, 1) * s) * t; };
    const fb = (u, v, p, k) => vn(u, v, p, k) * 0.5 + vn(u, v, p * 2, k + 1) * 0.27 + vn(u, v, p * 4, k + 2) * 0.15 + vn(u, v, p * 8, k + 3) * 0.08;
    const ch = [[3, 1], [7, 5], [23, 9]].map(([p, k]) => { const o = new Float32Array(n * n); let lo = 9, hi = -9; for (let i = 0; i < n * n; i++) { const v = o[i] = fb((i % n) / n, ((i / n) | 0) / n, p, k); lo = Math.min(lo, v); hi = Math.max(hi, v); } return o.map((v) => (v - lo) / (hi - lo)); });
    const G = 12;
    for (let i = 0; i < n * n; i++) {
      const u = ((i % n) / n) * G, v = (((i / n) | 0) / n) * G, cx = Math.floor(u), cy = Math.floor(v);
      let top = 0;
      for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) {
        const x = (cx + a + G) % G, y = (cy + b + G) % G, r = 0.5 + h(x, y, 3) * 0.35, dx = u - (cx + a + 0.2 + h(x, y, 1) * 0.6), dy = v - (cy + b + 0.2 + h(x, y, 2) * 0.6), d = Math.hypot(dx, dy) / r;
        if (d < 1) top = Math.max(top, Math.sqrt(1 - d * d) * (0.6 + 0.4 * h(x, y, 4)) * (1 + (dx - dy) * 0.35));
      }
      ch.forEach((c, k) => { px[i * 4 + k] = c[i] * 255; });
      px[i * 4 + 3] = clamp(top * (0.8 + ch[2][i] * 0.4), 0, 1) * 255;
    }
    noiseTex = texture(THREE, new THREE.DataTexture(px, n, n, THREE.RGBAFormat), 4);
    return noiseTex;
  }
  function texture(THREE, t, aniso) {
    t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = aniso || 1; t.needsUpdate = true;
    return t;
  }
  const arrayTexture = (THREE, data, px, n, aniso) => { const t = new THREE.DataArrayTexture(data, px, px, n); t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType; return texture(THREE, t, aniso); };

  /* ---------------------------------------------------------------- the pictures */

  const loaded = new Map();
  /** One picture's bytes, read back through a canvas. */
  function picture(name, px) {
    const key = `${name}-${px}`;
    if (!loaded.has(key)) loaded.set(key, new Promise((ok, no) => {
      const im = new global.Image();
      im.onload = () => { try { const c = global.document.createElement('canvas'); c.width = c.height = px; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(im, 0, 0, px, px); ok(x.getImageData(0, 0, px, px).data); } catch (e) { no(e); } };
      im.onerror = no; im.src = `${BASE}${key}.webp`;
    }));
    return loaded.get(key);
  }
  /** Slopes read off a height once: rg which way the surface leans, b the height, a how sunk it lies in what is round it. */
  function relief(h, px, high, metres, out, o) {
    const m = px - 1, k = (high / 255) / ((metres / px) * 2), wide = Math.max(2, Math.round(px / 48));
    for (let y = 0; y < px; y++) for (let x = 0; x < px; x++) {
      const at = (i, j) => h[(((y + j) & m) * px + ((x + i) & m)) * 4], c = at(0, 0);
      const sx = (at(1, 0) - at(-1, 0)) * k, sy = (at(0, 1) - at(0, -1)) * k, l = 1 / Math.sqrt(1 + sx * sx + sy * sy), i = o + (y * px + x) * 4;
      const round = (at(wide, 0) + at(-wide, 0) + at(0, wide) + at(0, -wide)) / 4;
      out[i] = 127.5 - sx * l * 127.5; out[i + 1] = 127.5 - sy * l * 127.5; out[i + 2] = c; out[i + 3] = clamp(127.5 + (c - round), 0, 255);
    }
  }
  /** Wind on water, as slopes: thirty-odd waves that all fit the tile, most of them going the wind's way. */
  function ripples(px, out, o) {
    const n = 256, sx = new Float32Array(n * n), sy = new Float32Array(n * n);
    for (let w = 0; w < 34; w++) {
      const r = Math.abs(Math.sin(w * 12.9898) * 43758.5453) % 1, q = Math.abs(Math.sin(w * 78.233 + 1) * 24634.6345) % 1, a = (r - 0.5) * 2.4, k = 2 + w * 0.75, kx = Math.round(Math.sin(a) * k), ky = Math.round(Math.cos(a) * k) || 1, amp = 0.17 / Math.sqrt(1 + w * 0.35);
      const cx = Array.from({ length: n }, (_, i) => [Math.cos((i / n) * kx * 6.28318 + q * 6.28), Math.sin((i / n) * kx * 6.28318 + q * 6.28)]), cy = Array.from({ length: n }, (_, i) => [Math.cos((i / n) * ky * 6.28318), Math.sin((i / n) * ky * 6.28318)]), L = Math.hypot(kx, ky);
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const s = (cx[x][0] * cy[y][0] - cx[x][1] * cy[y][1]) * amp, i = y * n + x; sx[i] += (s * kx) / L; sy[i] += (s * ky) / L; }
    }
    for (let y = 0; y < px; y++) for (let x = 0; x < px; x++) {
      const u = (x / px) * n, v = (y / px) * n, a = u | 0, b = v | 0, p = u - a, q = v - b, i = o + (y * px + x) * 4, g = (s) => (s[b * n + a] * (1 - p) + s[b * n + ((a + 1) & 255)] * p) * (1 - q) + (s[((b + 1) & 255) * n + a] * (1 - p) + s[((b + 1) & 255) * n + ((a + 1) & 255)] * p) * q;
      out[i] = clamp(127.5 - g(sx) * 127.5, 0, 255); out[i + 1] = clamp(127.5 - g(sy) * 127.5, 0, 255); out[i + 2] = 128; out[i + 3] = 128;
    }
  }

  const sets = new Map();
  /** The two array textures for a list of surfaces at a level: plain (each its own average) until the pictures are in, then filled once. */
  function pictures(THREE, ids, L, onReady, role) {
    const key = `${role || 'here'}|${ids.join()}|${L.colour}|${L.relief}`;
    if (sets.has(key)) return sets.get(key);
    for (const [k, s] of sets) if (s.colour && s.role === (role || 'here')) { s.gone = true; s.colour.dispose(); s.relief.dispose(); sets.delete(k); }
    const n = ids.length, C = L.colour, H = L.relief, info = global.GroundSurfaces;
    /* until the pictures land each layer is one flat texel of its average: a tiny texture, thrown away after */
    const small = new Uint8Array(4 * 4 * 4 * n), flat = new Uint8Array(4 * 4 * 4 * (n + 1)).fill(128);
    ids.forEach((id, k) => { const m = hex(info[id].mean); for (let i = 0; i < 16; i++) small.set([...m, 128], (k * 16 + i) * 4); });
    const set = { role: role || 'here', colour: arrayTexture(THREE, small, 4, n), relief: arrayTexture(THREE, flat, 4, n + 1), means: ids.map((id) => hex(info[id].mean).map(lin)), uC: { value: null }, uN: { value: null }, ready: false };
    set.uC.value = set.colour; set.uN.value = set.relief;
    sets.set(key, set);
    set.done = Promise.all(ids.map((id) => Promise.all([picture(`${id}-colour`, C), picture(`${id}-height`, C), C === H ? null : picture(`${id}-height`, H)]))).then((list) => {
      if (set.gone) return;
      const c = new Uint8Array(C * C * 4 * n), r = new Uint8Array(H * H * 4 * (n + 1));
      list.forEach(([col, h, h2], k) => {
        const o = k * C * C * 4, id = ids[k];
        for (let i = 0; i < C * C * 4; i += 4) { c[o + i] = col[i]; c[o + i + 1] = col[i + 1]; c[o + i + 2] = col[i + 2]; c[o + i + 3] = h[i]; }
        relief(h2 || h, H, info[id].high, info[id].metres, r, k * H * H * 4);
      });
      ripples(H, r, n * H * H * 4);
      set.colour.dispose(); set.relief.dispose();
      set.colour = arrayTexture(THREE, c, C, n, L.anisotropy); set.relief = arrayTexture(THREE, r, H, n + 1, Math.min(4, L.anisotropy));
      set.uC.value = set.colour; set.uN.value = set.relief; set.ready = true;
      loaded.clear();
      if (onReady) onReady();
    }).catch((e) => { if (global.console) global.console.warn('ground surfaces', e); });
    return set;
  }

  /* ---------------------------------------------------------------- where each lies */

  /** The shares of a place's covers and how far every point is from the water's edge, both on one grid. */
  function lie(THREE, sg, covers, n, reach) {
    const cell = (2 * sg.half) / n, water = covers.findIndex((c) => c.id === 'water'), what = global.Ground.coverGrid(sg, n), seen = new Map();
    for (const c of what) seen.set(c, (seen.get(c) || 0) + 1);
    const present = [...seen.keys()].filter((k) => k !== water && global.GroundSurfaces[covers[k].id]).sort((a, b) => seen.get(b) - seen.get(a)).slice(0, 8);
    const slot = new Map(present.map((k, i) => [k, i])), layers = Array.from({ length: Math.max(1, Math.ceil(present.length / 4)) }, () => new Uint8Array(n * n * 4));
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) {
      const y = clamp(j + b, 0, n - 1), x = clamp(i + a, 0, n - 1);
      let s = slot.get(what[y * n + x]);
      if (s === undefined) continue;
      layers[s >> 2][(j * n + i) * 4 + (s & 3)] += (a ? 1 : 2) * (b ? 1 : 2) * 15.9;
    }
    let shore = null;
    if (seen.get(water)) {
      /* two sweeps each way: metres to the nearest water from the land, and to the nearest land from the water */
      const away = (inside) => { const d = new Float32Array(n * n); for (let i = 0; i < n * n; i++) d[i] = (what[i] === water) === inside ? 1e6 : 0; const g = Math.SQRT2;
        for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const i = y * n + x; if (!d[i]) continue; let m = d[i]; if (x) m = Math.min(m, d[i - 1] + 1); if (y) { m = Math.min(m, d[i - n] + 1); if (x) m = Math.min(m, d[i - n - 1] + g); if (x < n - 1) m = Math.min(m, d[i - n + 1] + g); } d[i] = m; }
        for (let y = n - 1; y >= 0; y--) for (let x = n - 1; x >= 0; x--) { const i = y * n + x; if (!d[i]) continue; let m = d[i]; if (x < n - 1) m = Math.min(m, d[i + 1] + 1); if (y < n - 1) { m = Math.min(m, d[i + n] + 1); if (x < n - 1) m = Math.min(m, d[i + n + 1] + g); if (x) m = Math.min(m, d[i + n - 1] + g); } d[i] = m; }
        return d; };
      const wet = away(true), dry = away(false), px = new Uint8Array(n * n), raw = new Float32Array(n * n);
      for (let i = 0; i < n * n; i++) raw[i] = clamp((dry[i] ? dry[i] - 0.5 : 0.5 - wet[i]) * cell, -reach, reach);
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { let s = 0, w = 0; for (let b = -2; b <= 2; b++) for (let a = -2; a <= 2; a++) { const q = 1 / (1 + a * a + b * b); s += raw[clamp(y + b, 0, n - 1) * n + clamp(x + a, 0, n - 1)] * q; w += q; } px[y * n + x] = 127.5 + (s / w / reach) * 127.5; }
      shore = new THREE.DataTexture(px, n, n, THREE.RedFormat); shore.unpackAlignment = 1;
      shore.magFilter = shore.minFilter = THREE.LinearFilter; shore.needsUpdate = true;
    }
    return { present, shore, shares: seen, total: n * n, splats: layers.map((d) => { const t = new THREE.DataTexture(d, n, n, THREE.RGBAFormat); t.magFilter = t.minFilter = THREE.LinearFilter; t.needsUpdate = true; return t; }) };
  }

  /** A cover's own colour with the season on it: the season's ink moves it part of the way, as it does the plants. */
  function tinted(rgb, t, by) {
    if (!t) return rgb;
    let out = rgb;
    if (t.toward) { const b = hex(t.toward); out = out.map((v, i) => v + (b[i] - v) * t.by * by); }
    return out.map((v) => clamp(t.tone >= 0 ? v + (255 - v) * t.tone * by * 0.5 : v * (1 + t.tone * by), 0, 255));
  }

  /**
   * All one place's materials share. o: { sg (Ground.stage), spec (data/ground.json), level, tints (one a cover),
   * wx (the sky's uniform), aniso, onReady }.
   */
  function kit(THREE, o) {
    const spec = o.spec, real = spec.real, L = { ...real.levels[o.level], anisotropy: Math.min(o.aniso, real.levels[o.level].anisotropy) };
    if (!now.value) now.value = new THREE.Vector4(0, 0, 0, 1);
    if (o.wx) wx.value = o.wx;
    const at = o.sg ? lie(THREE, o.sg, spec.covers, Math.min(real.cells, Math.round(o.sg.half * 2 * real.cellsPerStageMetre)), real.shore.reachM) : { present: [spec.covers.findIndex((c) => c.id === (o.cover || 'meadow'))], splats: [], shares: new Map(), shore: null };
    const names = at.present.map((k) => spec.covers[k].id), sandy = names.includes('sand') || (at.shore && o.sg && o.sg.ground.waterBearing != null && names[0] !== 'marsh');
    const bank = at.shore ? (sandy ? 'sand' : 'track') : null;
    const ids = [...names, ...['track', bank].filter((x, i, a) => x && !names.includes(x) && a.indexOf(x) === i)];
    const pics = pictures(THREE, ids, L, o.onReady), tint = (id) => { const k = spec.covers.findIndex((c) => c.id === id); return k < 0 || !o.tints ? null : o.tints[k]; };
    const col = (id, key) => tinted(hex(real.covers[id][key]), tint(id), real.season).map(lin);
    return {
      L, level: o.level, at, ids, names, bank, pics, real, half: o.sg ? o.sg.half : 0,
      colours: { value: ids.map((id) => new THREE.Vector3(...col(id, 'colour'))) }, others: { value: ids.map((id) => new THREE.Vector3(...col(id, 'other'))) },
      crown: tinted(hex(real.crowns), tint('forest'), real.season).map(lin),
    };
  }

  /** The country past a place's own land, and a place with no land of its own: every cover the board's terrains wear (`ids`), at the small size, one plain material each. */
  function country(THREE, o) {
    const real = o.spec.real, L = { ...real.levels.low, vary: real.levels[o.level].vary, anisotropy: Math.min(o.aniso, 4) }, ids = [...new Set([...o.ids, 'track'])];
    if (!now.value) now.value = new THREE.Vector4(0, 0, 0, 1);
    if (o.wx) wx.value = o.wx;
    const pics = pictures(THREE, ids, L, null, 'country'), tint = (id) => { const k = o.spec.covers.findIndex((c) => c.id === id); return k < 0 || !o.tints ? null : o.tints[k]; }, col = (id, key) => tinted(hex(real.covers[id][key]), tint(id), real.season).map(lin);
    const k = { L, level: `country-${o.level}`, at: { splats: [], shore: null, present: [] }, ids, names: ids, bank: null, pics, real, half: 1, colours: { value: ids.map((id) => new THREE.Vector3(...col(id, 'colour'))) }, others: { value: ids.map((id) => new THREE.Vector3(...col(id, 'other'))) }, crown: [0, 0, 0] }, made = new Map();
    return { kit: k, of: (id) => { const i = ids.indexOf(id); if (i < 0) return null; if (!made.has(i)) made.set(i, material(THREE, k, `plain|${i}`, {}, '', plain(k, i), {})); return made.get(i); } };
  }

  /* ---------------------------------------------------------------- the shader */

  /** What ground and road both know: one layer read, the weather on it, and the light off wet ground. */
  function common(k) {
    const n = k.ids.length, info = global.GroundSurfaces, R = k.real, W = R.weather, c = (id) => R.covers[id];
    const list = (type, g) => `${type}[${n}](${k.ids.map(g).join(', ')})`;
    return `
varying vec3 vGPos; varying vec3 vGN; varying float vGDepth;
uniform highp sampler2DArray uGC; uniform highp sampler2DArray uGR; uniform sampler2D uGNoise;
uniform vec3 uGCol[${n}]; uniform vec3 uGAlt[${n}]; uniform vec4 uWx; uniform vec4 uGNow;
const float gSize[${n}] = ${list('float', (id) => f(1 / info[id].metres))};
const float gHigh[${n}] = ${list('float', (id) => f(info[id].high))};
const float gLean[${n}] = ${list('float', (id) => f(c(id).relief))};
const float gSoak[${n}] = ${list('float', (id) => f(c(id).soak))};
const float gPool[${n}] = ${list('float', (id) => f(c(id).pools))};
const float gShine[${n}] = ${list('float', (id) => f(c(id).shine))};
const float gParch[${n}] = ${list('float', (id) => f(c(id).parches))};
const vec3 gMean[${n}] = vec3[${n}](${k.pics.means.map(vec).join(', ')});
struct Gnd { vec3 c; vec2 n; float h; float sunk; float soak; float pool; float shine; float parch; };
vec3 gLin(vec3 s) { return s * (s * (s * 0.305306011 + 0.682171111) + 0.012522878); }
void gLayer(int i, float w, vec2 p, vec2 dx, vec2 dy, vec3 big, inout Gnd g) {
  float s = gSize[i], id = float(i); vec2 uv = p * s; dx *= s; dy *= s;
  vec4 c, r;
#ifdef G_VARY
  /* the same picture laid twice from two places chosen by a slow noise, so the eye never finds the repeat */
  float k = big.y * 9.0, a = floor(k), b = fract(k); vec2 o1 = fract(sin(vec2(3.1, 7.7) * (a + id)) * 13.7), o2 = fract(sin(vec2(3.1, 7.7) * (a + 1.0 + id)) * 13.7);
  vec4 c1 = textureGrad(uGC, vec3(uv + o1, id), dx, dy), c2 = textureGrad(uGC, vec3(uv + o2, id), dx, dy);
  float m = smoothstep(0.3, 0.7, b + (c2.a - c1.a) * 0.35); c = mix(c1, c2, m);
  r = mix(textureGrad(uGR, vec3(uv + o1, id), dx, dy), textureGrad(uGR, vec3(uv + o2, id), dx, dy), m);
#else
  c = textureGrad(uGC, vec3(uv, id), dx, dy); r = textureGrad(uGR, vec3(uv, id), dx, dy);
#endif
  vec3 paint = mix(uGCol[i], uGAlt[i], smoothstep(0.32, 0.68, big.x * 0.65 + big.z * 0.35));
  g.c += w * paint * gLin(c.rgb) / gMean[i] * (0.86 + 0.28 * big.z);
  g.n += w * (r.xy * 2.0 - 1.0) * gLean[i]; g.h += w * c.a * gHigh[i]; g.sunk += w * (r.a * 2.0 - 1.0);
  g.soak += w * gSoak[i]; g.pool += w * gPool[i]; g.shine += w * gShine[i]; g.parch += w * gParch[i];
}
/* big: a point's slow noise. x a wide sweep, y a middling one, z patches a few steps across */
vec3 gBig(vec2 p) { return vec3(texture2D(uGNoise, p / 173.0).r, texture2D(uGNoise, p.yx / 61.0 + 0.37).g, texture2D(uGNoise, p / 29.0 + 0.11).g); }
/* the weather: parched, frosted, soaked, puddled, snowed under. level: how flat it lies; dip: how far below its surroundings (ruts) */
void gWeather(inout Gnd g, inout vec3 n, vec3 up, vec2 p, vec3 big, float level, float dip, out float wet, out float pool, out float snow) {
  float l = dot(g.c, vec3(0.3, 0.59, 0.11));
  g.c = mix(g.c, ${vec(hex(W.parched).map(lin))} * (0.45 + l * 2.6), uWx.z * g.parch * ${f(W.parchedAmount)});
  wet = uWx.y; pool = 0.0;
  if (wet > 0.01) {
    float lies = texture2D(uGNoise, p / ${f(W.poolM)}).g * 0.75 + big.z * 0.25;
    pool = smoothstep(${f(W.poolFrom)}, ${f(W.poolFrom + 0.05)}, lies * 0.8 + dip - g.h * 1.4 - g.sunk * 0.05 + (wet - 1.0) * 0.5 - (1.0 - g.pool) * 0.35) * level * smoothstep(0.35, 0.8, wet);
    float damp = wet * (0.75 + 0.25 * big.z) + pool;
    g.c *= mix(vec3(1.0), pow(max(g.c, vec3(0.001)), vec3(0.25)) * 0.95 - 0.1, clamp(damp, 0.0, 1.0) * g.soak);
    g.c = mix(g.c, g.c * ${vec(W.poolTint)}, pool);
    n.xz = mix(n.xz, up.xz * 0.2, pool);
#ifdef G_VARY
    if (uGNow.y > 0.05) { float t = uGNow.x * 0.6; vec2 q = texture(uGR, vec3(p * 0.9 + vec2(t, -t * 0.7), ${f(n)})).xy + texture(uGR, vec3(p.yx * 1.3 - vec2(t * 0.8, t), ${f(n)})).xy - 1.0; n.xz += q * pool * 0.16 * uGNow.y; }
#endif
  }
  g.c = mix(g.c, ${vec(hex(W.frost).map(lin))} * (0.55 + 0.35 * big.z), uWx.x * up.y * smoothstep(-0.25, 0.3, g.sunk) * 0.55);
  snow = 0.0;
  if (uWx.w > 0.01) {
    snow = smoothstep(0.0, 0.35, uWx.w * 1.6 - g.h * 3.0 * (1.35 - uWx.w) - 0.12 - big.y * 0.3 * (1.0 - uWx.w)) * smoothstep(0.45, 0.8, up.y);
    vec3 lying = ${vec(hex(W.snow).map(lin))} * (0.86 + 0.14 * big.z) * (1.0 - dip * 0.35);
    g.c = mix(g.c, lying, snow); n.xz = mix(n.xz, up.xz + (big.yz - 0.5) * 0.12 + g.n * 0.12, snow); wet *= 1.0 - snow;
  }
  n = normalize(n);
}
`;
  }
  const NORMAL = '  normal = normalize((viewMatrix * vec4(gN, 0.0)).xyz);\n';
  /** Wet ground and puddles give back the sky, more the lower you look along them. Open water is all slopes, so far off it still shows its own colour and the higher, bluer sky. */
  const SHEEN = `
{
  vec3 gV = normalize(vViewPosition); float gF = pow(1.0 - clamp(dot(gV, normal), 0.0, 1.0), 5.0);
  vec3 gUp = reflect(-gV, normal); float gHi = max(clamp((vec4(gUp, 0.0) * viewMatrix).y, 0.0, 1.0), gSeaF * 0.55);
  vec3 gSky = fogColor * (1.0 - 0.42 * min(1.0, uGNow.y)) * mix(vec3(1.0), vec3(0.5, 0.68, 0.95), gHi);
  float gMirror = gPoolF * (0.06 + 0.94 * min(gF, 1.0 - gSeaF * 0.55)) + gWetF * (0.02 + 0.14 * gF);
  outgoingLight = mix(outgoingLight, gSky, clamp(gMirror, 0.0, 0.92)) + gGlow;
}
`;
  const PHONG = `
  material.specularColor = vec3(mix(0.014 * gShineF, 0.09, max(gWetF * 0.6, gPoolF))); material.specularShininess = mix(12.0, 220.0, max(gWetF * 0.35, gPoolF)); material.specularStrength = 1.0;
`;

  function material(THREE, k, name, opts, vary, body, more) {
    const m = new THREE.MeshPhongMaterial(Object.assign({ color: 0xffffff }, opts));
    m.userData.weatherized = true;      // the weather is in here, better: docs/js/sky.js lays none on top
    if (k.L.vary) m.defines = Object.assign(m.defines || {}, { G_VARY: 1 });
    m.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, { uGC: k.pics.uC, uGR: k.pics.uN, uGNoise: { value: noise(THREE) }, uGCol: k.colours, uGAlt: k.others, uWx: wx, uGNow: now }, more.uniforms || {});
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', `#include <common>\nvarying vec3 vGPos; varying vec3 vGN; varying float vGDepth;\n${more.vary || ''}`)
        .replace('#include <project_vertex>', `#include <project_vertex>\nvGPos = (modelMatrix * vec4(transformed, 1.0)).xyz; vGN = mat3(modelMatrix) * objectNormal; vGDepth = -mvPosition.z;\n${more.vertex || ''}`);
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>\n${common(k)}\n${vary}`)
        .replace('void main() {', 'void main() {\n  vec3 gN = vec3(0.0, 1.0, 0.0), gGlow = vec3(0.0); float gWetF = 0.0, gPoolF = 0.0, gSeaF = 0.0, gShineF = 1.0;')
        .replace('#include <map_fragment>', body)
        .replace('#include <normal_fragment_maps>', NORMAL)
        .replace('#include <lights_phong_fragment>', `#include <lights_phong_fragment>\n${PHONG}`)
        .replace('#include <envmap_fragment>', SHEEN);
    };
    m.customProgramCacheKey = () => `groundform|${name}|${k.level}|${k.ids.join()}|${k.bank || ''}`;
    return m;
  }

  /* ---------------------------------------------------------------- the land */

  function ground(THREE, k) {
    const S = k.real.shore, A = k.real.water, n = k.names.length, wood = k.names.indexOf('forest'), bank = k.bank ? k.ids.indexOf(k.bank) : -1, scrub = k.names.indexOf('scrub');
    const uniforms = { uGHalf: { value: k.half } };
    k.at.splats.forEach((t, i) => { uniforms[`uGS${i}`] = { value: t }; });
    if (k.at.shore) uniforms.uGShore = { value: k.at.shore };
    const pars = `uniform float uGHalf; ${k.at.splats.map((_, i) => `uniform sampler2D uGS${i};`).join(' ')} ${k.at.shore ? 'uniform sampler2D uGShore;' : ''}`;
    const N = Math.max(n, bank + 1);
    const body = `
{
  vec2 p = vGPos.xz, dx = dFdx(p), dy = dFdy(p); vec3 up = normalize(vGN), big = gBig(p);
  float level = smoothstep(0.985, 0.998, up.y), far = smoothstep(${f(k.real.far[0])}, ${f(k.real.far[1])}, vGDepth);
  vec2 stray = (vec2(texture2D(uGNoise, p / 11.0).g, texture2D(uGNoise, p.yx / 11.0 + 0.5).g) - 0.5) * 3.2, su = (p + stray + uGHalf) / (2.0 * uGHalf);
  ${k.at.splats.map((_, i) => `vec4 s${i} = texture2D(uGS${i}, su);`).join(' ')}
  float w[${N}]; ${Array.from({ length: N }, (_, i) => `w[${i}] = ${i < n ? (k.at.splats.length ? `s${i >> 2}.${'rgba'[i & 3]}` : '1.0') : '0.0'};`).join(' ')}
  float shore = ${k.at.shore ? `(texture2D(uGShore, (p + stray * 0.35 + uGHalf) / (2.0 * uGHalf)).r * 2.0 - 1.0) * ${f(S.reachM)}` : '99.0'};
  ${bank >= 0 ? `{ float b = 1.0 - smoothstep(${f(S.bankM[0])}, ${f(S.bankM[1])}, shore + (big.y - 0.5) * 3.0); for (int i = 0; i < ${N}; i++) w[i] *= 1.0 - b; w[${bank}] += b; }` : ''}
  Gnd g = Gnd(vec3(0.0), vec2(0.0), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
  /* where two covers meet the higher blade or stone wins, so grass thins out over sand and is never airbrushed into it */
  float sum = 0.0, best = 0.0; float hs[${N}];
  for (int i = 0; i < ${N}; i++) { if (w[i] > 0.02) { hs[i] = w[i] + (w[i] < 0.98 ? textureGrad(uGC, vec3(p * gSize[i], float(i)), dx * gSize[i], dy * gSize[i]).a * 0.55 * (1.0 - far) : 0.0); best = max(best, hs[i]); } else hs[i] = 0.0; }
  for (int i = 0; i < ${N}; i++) { hs[i] = max(0.0, hs[i] - best + 0.22) * step(0.02, w[i]); sum += hs[i]; }
  for (int i = 0; i < ${N}; i++) if (hs[i] > 0.0) gLayer(i, hs[i] / sum, p, dx, dy, big, g);
  ${wood >= 0 || scrub >= 0 ? `/* past where the trees stand, a wood is its crowns */
  float wooded = ${wood >= 0 ? `w[${wood}]` : '0.0'} * far;
  if (wooded > 0.01) { vec2 cx = dx / 38.0, cy = dy / 38.0; float crown = textureGrad(uGNoise, p / 38.0, cx, cy).a; g.c = mix(g.c, ${vec(k.crown)} * (0.35 + crown * 1.15) * (0.8 + 0.4 * big.x), wooded); g.n += (vec2(textureGrad(uGNoise, (p + vec2(0.6, 0.0)) / 38.0, cx, cy).a, textureGrad(uGNoise, (p + vec2(0.0, 0.6)) / 38.0, cx, cy).a) - crown) * -1.6 * wooded; }` : ''}
  gN = up; gN.xz += g.n * (1.0 - 0.6 * far);
  float wet, pool, snow;
  /* the tide's edge: soaked ground a step or two up from the water */
  float lap = 1.0 - smoothstep(0.0, ${f(S.wetM)}, shore + (big.z - 0.5) * 1.4);
  gWeather(g, gN, up, p, big, level, 0.0, wet, pool, snow);
  g.c *= mix(1.0, ${f(S.wetDarken)}, lap * (1.0 - wet)); gWetF = max(wet * 0.7 * g.soak, lap * 0.75) * (1.0 - far * 0.7); gPoolF = pool; gShineF = g.shine;
  ${k.at.shore ? `if (shore < 0.35) {
    float t = uGNow.x, deep = max(0.0, -shore), wash = sin(t * 0.55 + big.y * 9.0) * 0.3, edge = smoothstep(0.3, -0.12, shore + wash * 0.5 + (big.z - 0.5) * 0.4 + g.h * 1.5);
    vec2 wind = uGNow.zw; vec2 r = texture(uGR, vec3(p / 7.0 - wind * t * 0.05, ${f(k.ids.length)})).xy + texture(uGR, vec3(p / 2.3 + vec2(wind.y, -wind.x) * t * 0.09, ${f(k.ids.length)})).xy - 1.0;
    float choppy = 1.0 + uGNow.y * 0.6; vec3 nw = normalize(vec3(r.x * 0.55 * choppy, 1.0, r.y * 0.55 * choppy)); nw = normalize(mix(nw, vec3(0.0, 1.0, 0.0), far * 0.75));
    float murk = 1.0 - exp(-deep * ${f(A.murk)}); vec3 bed = g.c * vec3(0.55, 0.62, 0.58), sea = mix(${vec(hex(A.shallow).map(lin))}, ${vec(hex(A.deep).map(lin))}, smoothstep(1.0, ${f(S.reachM)}, deep) * 0.85 + 0.15 * big.x);
    vec3 cw = mix(bed, sea, murk);
    ${A.foam ? `float line = sin(deep * 2.3 - t * 0.55 + big.y * 7.0 + stray.x), froth = texture2D(uGNoise, p / 2.6 + wind * t * 0.02).b * 0.6 + texture2D(uGNoise, p.yx / 0.9).b * 0.4;
    float foam = smoothstep(0.52, 0.72, froth + smoothstep(0.7, 1.0, line) * 0.35 * smoothstep(3.0, 0.5, deep) + smoothstep(0.55, 0.0, deep) * 0.4 - 0.12) * smoothstep(3.2, 0.6, deep) * ${f(A.foam)}; cw = mix(cw, vec3(0.78, 0.82, 0.82), foam);` : 'float foam = 0.0;'}
    g.c = mix(g.c, cw, edge); gN = normalize(mix(gN, nw, edge)); gSeaF = edge; gPoolF = max(gPoolF * (1.0 - edge), edge * (0.85 - foam * 0.6)); gWetF *= 1.0 - edge;
  }` : ''}
  diffuseColor.rgb = max(g.c, vec3(0.0));
}
`;
    return material(THREE, k, `ground|${k.at.splats.length}`, {}, pars, body, { uniforms });
  }

  /** One cover and nothing else. */
  const plain = (k, i) => `
{
  vec2 p = vGPos.xz, dx = dFdx(p), dy = dFdy(p); vec3 up = normalize(vGN), big = gBig(p); if (up.y < 0.0) up = -up;
  float far = smoothstep(${f(k.real.far[0])}, ${f(k.real.far[1])}, vGDepth), wet, pool, snow;
  Gnd g = Gnd(vec3(0.0), vec2(0.0), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0); gLayer(${i}, 1.0, p, dx, dy, big, g);
  gN = up; gN.xz += g.n * (1.0 - 0.6 * far); gWeather(g, gN, up, p, big, smoothstep(0.985, 0.998, up.y), 0.0, wet, pool, snow);
  gWetF = wet * 0.7 * g.soak * (1.0 - far * 0.7); gPoolF = pool; gShineF = g.shine; diffuseColor.rgb = max(g.c, vec3(0.0));
}
`;

  /* ---------------------------------------------------------------- roads and lanes */

  /**
   * A way's strip: `pts` its middle line, draped on the land by `H`, `wide` across. Each vertex knows how far across it
   * is (-1 to 1), how far along in metres, which way across lies, and how near an end (0 at it).
   */
  function strip(THREE, lines, wide, H, o) {
    const pos = [], a = [], b = [], idx = [], across = o.across || 6, lift = o.lift || 0.1;
    for (const pts of lines) {
      let total = 0;
      const along = pts.map((p, i) => (i ? (total += Math.hypot(p.x - pts[i - 1].x, p.z - pts[i - 1].z)) : 0)), base = pos.length / 3;
      for (let i = 0; i < pts.length; i++) {
        const q = pts[Math.max(0, i - 1)], r = pts[Math.min(pts.length - 1, i + 1)], L = Math.hypot(r.x - q.x, r.z - q.z) || 1, nx = -(r.z - q.z) / L, nz = (r.x - q.x) / L;
        for (let c = 0; c <= across; c++) {
          const u = (c / across) * 2 - 1, x = pts[i].x + nx * wide * 0.5 * u, z = pts[i].z + nz * wide * 0.5 * u;
          pos.push(x, H(x, z) + lift, z); a.push(u, along[i], Math.min(1, Math.min(along[i], total - along[i]) / (o.ends || wide))); b.push(nx, nz);
          if (i && c) { const v = base + i * (across + 1) + c; idx.push(v - across - 2, v - across - 1, v - 1, v - across - 1, v, v - 1); }
        }
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('aWay', new THREE.Float32BufferAttribute(a, 3)); geo.setAttribute('aSide', new THREE.Float32BufferAttribute(b, 2));
    geo.setIndex(idx); geo.computeVertexNormals();
    /* whichever way a line was walked, its face is up */
    const nor = geo.attributes.normal; let ups = 0; for (let i = 0; i < nor.count; i++) ups += Math.sign(nor.getY(i));
    if (ups < 0) { for (let i = 0; i < idx.length; i += 3) { const t = idx[i]; idx[i] = idx[i + 1]; idx[i + 1] = t; } geo.setIndex(idx); geo.computeVertexNormals(); }
    return geo;
  }
  /** Trodden earth: ruts where `o.ruts` says (fractions across), the grass showing through between them and fraying in at the sides. */
  function way(THREE, k, o) {
    const T = k.real.ways, i = k.ids.indexOf('track'), sand = k.ids.indexOf('sand'), wide = o.wide, half = wide / 2;
    const ruts = o.ruts.map((r) => (r * 2 - 1)), rw = (o.rutWidth * 2) || 0.12;
    const body = `
{
  vec2 p = vGPos.xz, dx = dFdx(p), dy = dFdy(p); vec3 up = normalize(vGN), big = gBig(p);
  float far = smoothstep(${f(k.real.far[0])}, ${f(k.real.far[1])}, vGDepth);
  vec2 side = normalize(vWaySide); float u = vWay.x + (texture2D(uGNoise, vec2(vWay.y / 23.0, 0.3)).g - 0.5) * 0.22, rag = texture2D(uGNoise, p / 5.0).b, rag2 = texture2D(uGNoise, p / 13.0).g;
  float rut = 0.0, lean = 0.0; ${ruts.map((r) => `{ float q = (u - ${f(r)}) / ${f(rw * 1.15)}, e = exp(-q * q); rut = max(rut, e); lean += q * e; }`).join(' ')}
  Gnd g = Gnd(vec3(0.0), vec2(0.0), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0);
  gLayer(${i}, 1.0, p, dx, dy, big, g);
  /* a sandy place's road is pale and dusty with it, but wheels leave no wind ripples */
  ${sand >= 0 && k.names[0] === 'sand' ? `g.c = mix(g.c, uGCol[${sand}] * (0.55 + 0.5 * dot(g.c / uGCol[${i}], vec3(0.333))), ${f(T.sand)});` : ''}
  g.c *= 1.0 - rut * ${f(T.rutDarken)}; g.c *= 0.92 + 0.16 * rag2;
  gN = up; gN.xz += g.n - side * lean * ${f((T.rutM / (rw * half)) * 1.4)};
  float wet, pool, snow, level = smoothstep(0.97, 0.995, up.y); g.h *= 1.0 - rut * 0.8;
  gWeather(g, gN, up, p, big, level, rut * ${f(T.rutHolds)}, wet, pool, snow);
  gWetF = wet * 0.8; gPoolF = pool; gShineF = g.shine;
  /* how much of the way is bare here: all of a rut, most of the middle, less and less to the sides */
  float bare = 1.0 - smoothstep(${f(T.bare[0])}, ${f(T.bare[1])}, abs(u) + (rag - 0.5) * 0.35 + (rag2 - 0.5) * 0.3);
  ${o.spine ? `bare *= 1.0 - (1.0 - rut) * smoothstep(0.42, 0.12, abs(u) + (rag - 0.5) * 0.25) * smoothstep(0.25, 0.6, rag2 + 0.12) * ${f(T.spine)};` : ''}
  bare *= smoothstep(0.0, 1.0, vWay.z * 1.6 - rag * 0.6);
  diffuseColor = vec4(max(g.c, vec3(0.0)), smoothstep(0.3, 0.62, bare + (g.h / ${f(global.GroundSurfaces.track.high)} - 0.5) * 0.25 * (1.0 - far)));
}
`;
    const m = material(THREE, k, `way|${ruts.join()}|${rw}|${wide}|${o.spine ? 1 : 0}`, { transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 },
      'varying vec3 vWay; varying vec2 vWaySide;', body, { vary: 'attribute vec3 aWay; attribute vec2 aSide; varying vec3 vWay; varying vec2 vWaySide;', vertex: 'vWay = aWay; vWaySide = aSide;' });
    return m;
  }

  /* ---------------------------------------------------------------- what stands on it, close to */

  const seeded = (a) => () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

  /** A tuft: blades leaning out from one root, each a strip that narrows. aBit: x how far up its blade, y dead or green, z which side of it. */
  function tuftShape(blades) {
    const r = seeded(blades * 7 + 1), pos = [], bit = [], out = [], idx = [];
    for (let b = 0; b < blades; b++) {
      const a = (b / blades) * 6.283 + r() * 0.9, tall = 0.55 + r() * 0.45, lean = (0.2 + r() * 0.75) * tall, rx = Math.cos(a) * r() * 0.32, rz = Math.sin(a) * r() * 0.32, dead = r(), v = pos.length / 3;
      const t = a + (r() - 0.5) * 1.6, dx = Math.cos(t), dz = Math.sin(t);
      for (const [h, w] of [[0, 1], [0.55, 0.8]]) for (const e of [-1, 1]) { pos.push(rx + dx * lean * h * h, tall * h, rz + dz * lean * h * h); bit.push(h, dead, e * w); out.push(-dz, dx); }
      pos.push(rx + dx * lean, tall * (1 - lean * 0.25), rz + dz * lean); bit.push(1, dead, 0); out.push(-dz, dx);
      idx.push(v, v + 1, v + 2, v + 1, v + 3, v + 2, v + 2, v + 3, v + 4);
    }
    return { pos, bit, out, idx };
  }
  /** A stone: a ball knocked about, broad and low. */
  function stoneShape(THREE) {
    const g = new THREE.IcosahedronGeometry(1, 1), p = g.attributes.position, pos = [], bit = [], out = [], idx = [];
    for (let i = 0; i < p.count; i++) { const x = p.getX(i), y = p.getY(i), z = p.getZ(i), k = 0.86 + 0.16 * Math.sin(x * 3.1 + 1) * Math.cos(z * 2.7 + y * 2.1) + 0.1 * Math.sin(y * 5.3 + x * 4.1); pos.push(x * k, y * k * 0.62, z * k * 0.82); bit.push(y * 0.5 + 0.5, 0, 0); out.push(0, 0); idx.push(i); }
    return { pos, bit, out, idx };
  }
  /** A handful of fallen leaves, each folded along its rib and curled, and a forked twig: aBit y tells one leaf's colour, z 1 the twig. */
  function litterShape(leaves) {
    const r = seeded(77), pos = [], bit = [], out = [], idx = [];
    for (let k = 0; k < leaves; k++) {
      const a = r() * 6.283, d = Math.sqrt(r()) * 0.34, x = Math.cos(a) * d, z = Math.sin(a) * d, t = r() * 6.283, L = 0.032 + r() * 0.03, W = L * (0.4 + r() * 0.25), up = 0.004 + r() * 0.012, curl = 0.1 + r() * 0.45, roll = (r() - 0.5) * 0.7, c = Math.cos(t), s = Math.sin(t), hue = r(), v = pos.length / 3;
      const put = (u, w, h) => { pos.push(x + c * u - s * w, up + h + w * roll, z + s * u + c * w); bit.push(0.75, hue, 0); out.push(0, 0); };
      put(-L, 0, L * curl); put(-L * 0.1, -W, W * 0.4); put(0, 0, 0); put(-L * 0.1, W, W * 0.4); put(L, 0, L * curl * 1.5);
      idx.push(v, v + 2, v + 1, v, v + 3, v + 2, v + 1, v + 2, v + 4, v + 2, v + 3, v + 4);
    }
    const stick = (x0, z0, x1, z1, y0, y1, w) => { const v = pos.length / 3, L = Math.hypot(x1 - x0, z1 - z0), nx = -(z1 - z0) / L, nz = (x1 - x0) / L; for (const [x, z, y, q] of [[x0, z0, y0, w], [x1, z1, y1, w * 0.4]]) for (const [e, h] of [[-1, 0], [0, 1.5], [1, 0]]) { pos.push(x + nx * q * e, y + h * q, z + nz * q * e); bit.push(h ? 1 : 0.4, 0.5, 1); out.push(0, 0); } idx.push(v, v + 1, v + 3, v + 1, v + 4, v + 3, v + 1, v + 2, v + 4, v + 2, v + 5, v + 4); };
    stick(-0.17, 0.02, 0.0, -0.015, 0.004, 0.01, 0.006); stick(0.0, -0.015, 0.19, 0.03, 0.01, 0.014, 0.0045); stick(0.03, -0.01, 0.11, -0.09, 0.01, 0.022, 0.003);
    return { pos, bit, out, idx };
  }

  /** What is built round you, seen from above, as a picture that keeps the grass out: red a floor or a wall, green a way's bare ground. */
  const WINDOW = 160, MASK = 512;
  function footprints(THREE, stage, H, skip) {
    const list = [], b = new THREE.Box3(), v = new THREE.Vector3();
    stage.updateMatrixWorld(true);
    stage.traverse((o) => {
      if (!o.isMesh || !o.visible || o.isInstancedMesh || skip(o) || !o.geometry.attributes.position || (o.material && o.material.visible === false)) return;
      if (!o.geometry.boundingBox) o.geometry.computeBoundingBox();
      b.copy(o.geometry.boundingBox);
      if (b.isEmpty()) return;
      let low = 1e9, high = -1e9; const pts = [];
      for (let i = 0; i < 8; i++) { v.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).applyMatrix4(o.matrixWorld); low = Math.min(low, v.y); high = Math.max(high, v.y); pts.push([v.x, v.z]); }
      const cx = pts.reduce((s, p) => s + p[0], 0) / 8, cz = pts.reduce((s, p) => s + p[1], 0) / 8, wide = Math.max(...pts.map((p) => Math.hypot(p[0] - cx, p[1] - cz)));
      if (wide > 60 || wide < 0.12 || low > H(cx, cz) + 0.35 || high < H(cx, cz) - 0.3) return;
      /* its outline from above, corner to corner */
      pts.sort((p, q) => p[0] - q[0] || p[1] - q[1]);
      const half = (ps) => { const h = []; for (const p of ps) { while (h.length > 1 && (h[h.length - 1][0] - h[h.length - 2][0]) * (p[1] - h[h.length - 2][1]) - (h[h.length - 1][1] - h[h.length - 2][1]) * (p[0] - h[h.length - 2][0]) <= 1e-9) h.pop(); h.push(p); } h.pop(); return h; };
      list.push([...half(pts), ...half(pts.slice().reverse())]);
    });
    return list;
  }

  /**
   * Grass, stones and litter round the eye. Nothing here is worked out on the processor once it is made: each instance owns a spot
   * in a square that repeats, the vertex shader takes the repeat that is nearest where you look, reads the land's height and cover
   * there, and stands it up or leaves it out. `o`: { heights (the land mesh's own), segs }. Returns a group with around(eye, stage,
   * H, ways, stamp, on), called each frame, that redraws the footprints when you have gone some way or something has been built;
   * `on` false keeps them to the place's own land, where a boat or an airship goes over country that is not a road's.
   */
  function bits(THREE, k, o) {
    const B = k.real.bits, L = B.levels[k.level], g = new THREE.Group(), n = k.ids.length, names = k.names.length, side = L.reachM * 2, info = k.ids.map((id) => B.covers[id]);
    const land = new THREE.DataTexture(o.heights, o.segs + 1, o.segs + 1, THREE.RedFormat, THREE.FloatType); land.unpackAlignment = 1; land.needsUpdate = true;
    const cv = global.document.createElement('canvas'); cv.width = cv.height = MASK; const pen = cv.getContext('2d'); pen.fillStyle = '#000'; pen.fillRect(0, 0, MASK, MASK);
    const mask = new THREE.CanvasTexture(cv); mask.flipY = false; mask.generateMipmaps = false; mask.minFilter = mask.magFilter = THREE.LinearFilter;
    const mid = { value: new THREE.Vector2(1e6, 1e6) }, face = { value: new THREE.Vector2(0, 0) }, past = { value: 1 };
    const uniforms = { uGLand: { value: land }, uGMask: { value: mask }, uGMid: mid, uGFace: face, uGHalf: { value: k.half }, uGPast: past };
    k.at.splats.forEach((t, i) => { uniforms[`uGS${i}`] = { value: t }; });
    if (k.at.shore) uniforms.uGShore = { value: k.at.shore };
    const list = (type, get) => `${type}[${n}](${info.map(get).join(', ')})`, track = k.ids.indexOf('track'), bank = k.bank ? k.ids.indexOf(k.bank) : -1;
    const head = (key, extra) => `
attribute vec3 aBit; attribute vec2 aOut; attribute vec4 aSpot; varying vec3 vGPos; varying vec3 vGN; varying float vGDepth; varying vec3 vBit; varying vec3 vPaint;
uniform sampler2D uGLand; uniform sampler2D uGMask; uniform sampler2D uGNoise; uniform vec2 uGMid; uniform vec2 uGFace; uniform float uGHalf; uniform float uGPast; uniform vec4 uGNow; uniform vec4 uWx; uniform vec3 uGCol[${n}]; uniform vec3 uGAlt[${n}];
${k.at.splats.map((_, i) => `uniform sampler2D uGS${i};`).join(' ')} ${k.at.shore ? 'uniform sampler2D uGShore;' : ''}
const float bShare[${n}] = ${list('float', (c) => f(c[key]))}; const vec2 bTall[${n}] = ${list('vec2', (c) => `vec2(${f(c.tall[0])}, ${f(c.tall[1])})`)}; const float bStraw[${n}] = ${list('float', (c) => f(c.straw))}; const float bStone[${n}] = ${list('float', (c) => f(c.stone))};
/* the land's height as its mesh has it, triangle for triangle */
float bLand(vec2 p) {
  vec2 q = clamp((p + uGHalf) / (2.0 * uGHalf), 0.0, 0.99999) * ${f(o.segs)}; ivec2 i = ivec2(floor(q)); vec2 r = q - vec2(i);
  float a = texelFetch(uGLand, i, 0).r, b = texelFetch(uGLand, i + ivec2(0, 1), 0).r, c = texelFetch(uGLand, i + ivec2(1, 1), 0).r, d = texelFetch(uGLand, i + ivec2(1, 0), 0).r;
  return r.x + r.y < 1.0 ? a + r.x * (d - a) + r.y * (b - a) : c + (1.0 - r.x) * (b - c) + (1.0 - r.y) * (d - c);
}
${extra || ''}`;
    /* where this one stands: `at` its spot, `kind` its cover, `on` how much of it there is (0 is none) */
    const stand = `
  vec2 mid = cameraPosition.xz + uGFace, at = mid + mod(aSpot.xy * ${f(side)} - mid + ${f(L.reachM)}, ${f(side)}) - ${f(L.reachM)};
  vec2 cellOf = floor((at - aSpot.xy * ${f(side)}) / ${f(side)} + 0.5); vec4 dice = fract(aSpot.zwzw * vec4(1.0, 1.0, 7.13, 11.7) + vec4(0.0, 0.0, 0.31, 0.77) + dot(cellOf, vec2(0.383, 0.717)) * vec4(1.0, 0.0, 1.0, 1.0));
  float on = 1.0 - smoothstep(0.62, 1.0, max(abs(at.x - mid.x), abs(at.y - mid.y)) / ${f(L.reachM)} + dice.x * 0.12); on *= 1.0 - smoothstep(${f(L.reachM * 1.2)}, ${f(L.reachM * 1.8)}, length(cameraPosition - vec3(at.x, bLand(at), at.y)));
  vec2 stray = (vec2(textureLod(uGNoise, at / 11.0, 0.0).g, textureLod(uGNoise, at.yx / 11.0 + 0.5, 0.0).g) - 0.5) * 3.2, su = (at + stray + uGHalf) / (2.0 * uGHalf);
  ${k.at.splats.map((_, i) => `vec4 s${i} = textureLod(uGS${i}, su, 0.0);`).join(' ')}
  float w[${n}]; ${Array.from({ length: n }, (_, i) => `w[${i}] = ${i < names ? (k.at.splats.length ? `s${i >> 2}.${'rgba'[i & 3]}` : '1.0') : '0.0'};`).join(' ')}
  float shore = ${k.at.shore ? `(textureLod(uGShore, (at + stray * 0.35 + uGHalf) / (2.0 * uGHalf), 0.0).r * 2.0 - 1.0) * ${f(k.real.shore.reachM)}` : '99.0'};
  vec3 big = vec3(textureLod(uGNoise, at / 173.0, 0.0).r, textureLod(uGNoise, at.yx / 61.0 + 0.37, 0.0).g, textureLod(uGNoise, at / 29.0 + 0.11, 0.0).g);
  ${bank >= 0 ? `{ float b = 1.0 - smoothstep(${f(k.real.shore.bankM[0])}, ${f(k.real.shore.bankM[1])}, shore + (big.y - 0.5) * 3.0); for (int i = 0; i < ${n}; i++) w[i] *= 1.0 - b; w[${bank}] += b; }` : ''}
  on *= smoothstep(0.25, 0.7, shore); on *= max(uGPast, step(max(abs(at.x), abs(at.y)), uGHalf - 0.3));
  vec2 mu = (at - uGMid) / ${f(WINDOW)} + 0.5; vec2 built = mu.x > 0.0 && mu.x < 1.0 && mu.y > 0.0 && mu.y < 1.0 ? textureLod(uGMask, mu, 0.0).rg : vec2(0.0);
  on *= 1.0 - smoothstep(0.1, 0.4, built.r);
  if (built.g > 0.25 + dice.w * 0.5) { for (int i = 0; i < ${n}; i++) w[i] = 0.0; w[${track}] = 1.0; }
  float sum = 0.0, roll = dice.z; for (int i = 0; i < ${n}; i++) sum += w[i]; roll *= sum; int kind = 0;
  for (int i = 0; i < ${n}; i++) { if (roll < w[i]) { kind = i; break; } roll -= w[i]; }
  vec3 paint = mix(uGCol[kind], uGAlt[kind], smoothstep(0.32, 0.68, big.x * 0.65 + big.z * 0.35)) * (0.86 + 0.28 * big.z);
  if (sum < 0.05 || dice.y > bShare[kind] * CLUMP) on = 0.0;
  float gy = bLand(at); vec3 up = normalize(vec3(bLand(at - vec2(0.8, 0.0)) - bLand(at + vec2(0.8, 0.0)), 1.6, bLand(at - vec2(0.0, 0.8)) - bLand(at + vec2(0.0, 0.8))));
`;
    const thin = [];
    const LAST = 'vGPos = transformed; vBit = aBit; vPaint = paint; if (on < 0.02) transformed = vec3(at.x, gy - 5.0, at.y);';
    const make = (name, shape, count, key, clump, most, vert, frag, opts) => {
      if (count < 1) return;
      const geo = new THREE.InstancedBufferGeometry(), r = seeded(name.length * 991 + 5), across = Math.ceil(Math.sqrt(count)), spot = new Float32Array(across * across * 4), own = [];
      for (let i = 0; i < across * across; i++) { own.push([((i % across) + r()) / across, (Math.floor(i / across) + r()) / across, r(), r()]); }
      /* in the order of the dice that says how much cover each needs, so a draw of the first few is all that can stand here (thin) */
      own.sort((a, b) => a[3] - b[3]).forEach((v, i) => spot.set(v, i * 4));
      geo.setAttribute('position', new THREE.Float32BufferAttribute(shape.pos, 3)); geo.setAttribute('aBit', new THREE.Float32BufferAttribute(shape.bit, 3)); geo.setAttribute('aOut', new THREE.Float32BufferAttribute(shape.out, 2)); geo.setIndex(shape.idx); geo.computeVertexNormals();
      geo.setAttribute('aSpot', new THREE.InstancedBufferAttribute(spot, 4)); geo.instanceCount = across * across;
      const m = new THREE.MeshPhongMaterial(Object.assign({ color: 0xffffff }, opts)); m.userData.weatherized = true;
      m.onBeforeCompile = (sh) => {
        Object.assign(sh.uniforms, uniforms, { uGNoise: { value: noise(THREE) }, uGCol: k.colours, uGAlt: k.others, uWx: wx, uGNow: now });
        sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>\n${head(key)}`)
          .replace('#include <beginnormal_vertex>', `${stand.replace('CLUMP', clump)}\n vec3 objectNormal = up; vec3 transformed; float ca = cos(dice.x * 6.283), sa = sin(dice.x * 6.283); mat2 turn = mat2(ca, sa, -sa, ca);\n${vert}\n${LAST}`)
          .replace('#include <begin_vertex>', '')
          .replace('#include <project_vertex>', '#include <project_vertex>\nvGDepth = -mvPosition.z; vGN = objectNormal;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vGPos; varying vec3 vGN; varying float vGDepth; varying vec3 vBit; varying vec3 vPaint; uniform vec4 uWx; uniform sampler2D uGNoise;')
          .replace('#include <map_fragment>', frag)
          .replace('#include <normal_fragment_maps>', opts.flatShading ? '' : '  normal = normalize((viewMatrix * vec4(normalize(vGN), 0.0)).xyz);')
          .replace('#include <lights_phong_fragment>', '#include <lights_phong_fragment>\n  material.specularColor = vec3(0.02 + 0.06 * uWx.y); material.specularShininess = 20.0 + 60.0 * uWx.y; material.specularStrength = 1.0;');
      };
      m.customProgramCacheKey = () => `groundbits|${name}|${k.level}|${k.ids.join()}|${k.bank || ''}|${k.at.splats.length}|${o.segs}`;
      const mesh = new THREE.Mesh(geo, m); mesh.frustumCulled = false; mesh.receiveShadow = true; mesh.name = `ground-${name}`; mesh.raycast = () => {};
      thin.push((here) => { const share = Math.min(1, most * Math.max(0, ...here.map((i) => info[i][key]))); geo.instanceCount = Math.ceil(across * across * share); mesh.visible = share > 0.001; });
      g.add(mesh);
    };
    const area = side * side, damp = 'c *= mix(1.0, 0.72, uWx.y);', white = (n0) => `c = mix(c, ${vec(hex(k.real.weather.snow).map(lin))}, clamp(uWx.w * ${n0} + uWx.x * 0.35 * vBit.x, 0.0, 0.95));`;
    make('tufts', tuftShape(L.blades), L.tufts * area, 'tufts', '(0.1 + 1.7 * smoothstep(0.25, 0.75, textureLod(uGNoise, at / 9.0, 0.0).b))', 1.8, `
  on *= 1.0 - uWx.w * step(0.16, dice.x);
  float tall = mix(bTall[kind].x, bTall[kind].y, dice.w * dice.w * dice.w * 0.75 + 0.35 * textureLod(uGNoise, at / 9.0, 0.0).b) * on * (1.0 - 0.45 * uWx.w), far = length(cameraPosition.xz - at);
  vec3 q = vec3(position.x * 0.13, position.y * tall, position.z * 0.13); q.xz += (position.xz) * tall * 0.55 * aBit.x;
  q.xz += aOut * aBit.z * (0.0032 + 0.0011 * far) * (0.7 + 0.5 * on);
  q.xz = turn * q.xz;
  float gust = sin(uGNow.x * 1.7 + at.x * 0.35 + at.y * 0.21) * 0.5 + sin(uGNow.x * 3.9 + at.x * 1.7 - at.y * 1.1) * 0.22 + 0.35; q.xz += uGNow.zw * gust * aBit.x * aBit.x * tall * (0.22 + 0.3 * uGNow.y);
  transformed = vec3(at.x + q.x, gy + q.y - 0.006, at.y + q.z); objectNormal = normalize(up + vec3((turn * aOut) * aBit.z * 0.35, 0.0).xzy);
  { float dead = step(1.0 - bStraw[kind], fract(aBit.y + dice.y * 3.7)); paint = mix(paint * vec3(0.92, 1.06, 0.8), vec3(0.47, 0.37, 0.19) * (0.8 + 0.4 * dice.x), dead * 0.8); }
`, `{ vec3 c = vPaint * mix(0.55, 1.38, smoothstep(0.0, 0.9, vBit.x)); ${damp.replace('0.72', '0.9')} ${white('0.55')} diffuseColor.rgb = c; }`, { side: THREE.DoubleSide });
    make('stones', stoneShape(THREE), L.stones * area, 'stones', '(0.3 + 1.5 * textureLod(uGNoise, at / 5.0, 0.0).g)', 1.8, `
  float size = bStone[kind] * (0.35 + 1.9 * dice.w * dice.w * dice.w + 0.3 * dice.z) * smoothstep(0.0, 0.5, on);
  vec3 q = position * vec3(1.0, 0.75 + 0.5 * dice.z, 0.7 + 0.6 * dice.x) * size; q.xz = turn * q.xz; vec3 nn = normal; nn.xz = turn * nn.xz;
  transformed = vec3(at.x + q.x, gy + q.y + size * 0.12, at.y + q.z); objectNormal = normalize(nn + up * 0.3);
  paint = mix(mix(vec3(0.30, 0.27, 0.22), vec3(0.50, 0.46, 0.38), dice.w), paint * 1.25, 0.45);
`, `{ float sp = texture2D(uGNoise, vGPos.xz * 1.9 + vGPos.y * 2.3).b; vec3 c = vPaint * (0.72 + 0.5 * sp) * mix(0.5, 1.05, smoothstep(0.35, 0.75, vBit.x)); ${damp} ${white('smoothstep(0.5, 0.8, vBit.x)')} diffuseColor.rgb = c; }`, {});
    make('litter', litterShape(k.level === 'low' ? 4 : 7), L.litter * area, 'litter', '(0.5 + 0.9 * textureLod(uGNoise, at / 6.0, 0.0).b)', 1.4, `
  vec3 q = position * (0.8 + 0.6 * dice.w) * on; if (aBit.z > 0.5) q *= step(0.55, dice.w) * (0.6 + 1.6 * dice.z); q.xz = turn * q.xz;
  transformed = vec3(at.x + q.x, gy + q.y - (up.x * q.x + up.z * q.z) / up.y + 0.004, at.y + q.z); { vec3 nn = normal; nn.xz = turn * nn.xz; if (nn.y < 0.0) nn = -nn; objectNormal = normalize(nn + up * 0.6); }
  { float h = fract(aBit.y + dice.x); vec3 leaf = h < 0.45 ? vec3(0.26, 0.14, 0.055) : h < 0.75 ? vec3(0.36, 0.22, 0.085) : h < 0.92 ? vec3(0.17, 0.10, 0.05) : vec3(0.42, 0.33, 0.10); paint = aBit.z > 0.5 ? vec3(0.13, 0.095, 0.06) : leaf * (0.75 + 0.5 * dice.w); }
`, `{ vec3 c = vPaint * vBit.x * 1.25; ${damp} ${white('1.0')} diffuseColor.rgb = c; }`, { side: THREE.DoubleSide });

    /* the covers that lie within reach of a point, read off the same shares the land wears */
    const last = [1e9, 1e9], hereabouts = (x, z) => {
      const found = new Set([track, bank].filter((i) => i >= 0)), T = k.at.splats[0] && k.at.splats[0].image; if (!T) return k.ids.map((_, i) => i);
      const S = T.width / (2 * k.half), far = L.reachM + 4, lo = (v) => clamp(Math.floor((v - far + k.half) * S), 0, T.width - 1), hi = (v) => clamp(Math.ceil((v + far + k.half) * S), 0, T.width - 1);
      k.at.splats.forEach((t, l) => { const d = t.image.data; for (let j = lo(z); j <= hi(z); j++) for (let i = lo(x); i <= hi(x); i++) for (let c = 0; c < 4; c++) if (d[(j * T.width + i) * 4 + c]) found.add(l * 4 + c); });
      return [...found].filter((i) => i < n);
    };
    let drawn = '', polys = [], looked = -1e9;
    g.userData.around = (now0, eye, dir, stage, H, ways, stamp, on) => {
      past.value = on === false ? 0 : 1;
      const flat = Math.hypot(dir.x, dir.z) || 1; face.value.set((dir.x / flat) * L.reachM * 0.66 * Math.min(1, flat * 1.3), (dir.z / flat) * L.reachM * 0.66 * Math.min(1, flat * 1.3));
      const mx = eye.x + face.value.x, mz = eye.z + face.value.y;
      if (Math.hypot(mx - last[0], mz - last[1]) > 2) { last[0] = mx; last[1] = mz; const here = hereabouts(mx, mz); thin.forEach((q) => q(here)); }
      const gone = Math.hypot(eye.x - mid.value.x, eye.z - mid.value.y) > WINDOW / 2 - L.reachM * 2.2;
      if (!gone && now0 - looked < 1500) return;
      looked = now0;
      let count = 0; stage.traverse((x) => { if (x.isMesh) count++; });
      const key = `${stamp}|${count}`;
      if (key !== drawn) { drawn = key; polys = footprints(THREE, stage, H, (x) => x.name.startsWith('ground-') || x.userData.ground); } else if (!gone) return;
      if (gone) mid.value.set(Math.round(eye.x), Math.round(eye.z));
      const S = MASK / WINDOW, X = (x) => (x - mid.value.x + WINDOW / 2) * S, Z = (z) => (z - mid.value.y + WINDOW / 2) * S;
      pen.globalCompositeOperation = 'source-over'; pen.fillStyle = '#000'; pen.fillRect(0, 0, MASK, MASK); pen.globalCompositeOperation = 'lighter';
      pen.strokeStyle = '#005500'; pen.lineCap = 'butt'; pen.lineJoin = 'round';
      for (const w of ways) for (const wide of [0.45, 0.62, 0.8]) { pen.lineWidth = w.wide * wide * S; for (const pts of w.lines) { pen.beginPath(); pts.forEach((p, i) => (i ? pen.lineTo(X(p.x), Z(p.z)) : pen.moveTo(X(p.x), Z(p.z)))); pen.stroke(); } }
      pen.globalCompositeOperation = 'source-over'; pen.fillStyle = pen.strokeStyle = '#ff0000'; pen.lineWidth = S * 0.25;
      for (const q of polys) { pen.beginPath(); q.forEach((p, i) => (i ? pen.lineTo(X(p[0]), Z(p[1])) : pen.moveTo(X(p[0]), Z(p[1])))); pen.closePath(); pen.fill(); pen.stroke(); }
      mask.needsUpdate = true;
    };
    return g;
  }

  /* ---------------------------------------------------------------- ground a model brings with it */

  /**
   * The banks and slopes built into a model (the castle's ditch, the hill over the maze) as meshes of their own, on the
   * model's own corners, so they can wear the land they stand on instead of a flat painted green. `tile` is the ground's
   * square in the model's picture, [u0, v0, u1, v1]. Hands back a function: given the land's material it puts it on them,
   * given nothing it puts the model's own back.
   */
  function earth(THREE, root, tile) {
    const found = [], [u0, v0, u1, v1] = tile;
    root.traverse((o) => { if (o.isMesh && o.name === 'model' && o.geometry.index && o.geometry.attributes.uv) found.push(o); });
    const own = found.map((o) => {
      const g = o.geometry, uv = g.attributes.uv, all = g.index, land = [], rest = [];
      for (let i = 0; i < all.count; i += 3) {
        const a = all.getX(i), b = all.getX(i + 1), c = all.getX(i + 2), u = (uv.getX(a) + uv.getX(b) + uv.getX(c)) / 3, v = (uv.getY(a) + uv.getY(b) + uv.getY(c)) / 3;
        (u > u0 && u < u1 && v > v0 && v < v1 ? land : rest).push(a, b, c);
      }
      if (!land.length) return null;
      const geo = new THREE.BufferGeometry(); for (const k of ['position', 'normal', 'uv', 'color']) if (g.attributes[k]) geo.setAttribute(k, g.attributes[k]);
      geo.setIndex(land); g.setIndex(rest);
      const mesh = new THREE.Mesh(geo, o.material); mesh.name = 'model-earth'; o.add(mesh); return { mesh, was: o.material };
    }).filter(Boolean);
    return (m) => { for (const x of own) x.mesh.material = m || x.was; };
  }

  global.GroundForm = { on, kit, country, ground, way, strip, bits, tick, noise, earth };
})(typeof window !== 'undefined' ? window : globalThis);
