/*
 * game1 ground - the real Earth under a place in the 3D world, read and painted.
 *
 * ONE COPY. tools/build-ground.mjs runs this over the samples tools/earth/ground.py
 * fetched, and the 3D page runs it over what the build wrote, the way
 * docs/js/atlas.js is the one set of rules of moving. Every number it uses is
 * data/ground.json; nothing here belongs to one place.
 *
 *   read(samples)            the samples decoded: heights in metres, imagery rgb
 *   classify(read, spec)     one cover per imagery cell, by the rules top to bottom
 *   clear(cover, spec, ...)  the built-over taken out and grown over from around it
 *   pack / unpack            what the build writes for the page, and back
 *   stage(ground, spec, o)   heightAt(x, z) and coverAt(x, z) in stage metres,
 *                            turned so the road leaves towards o.bearing, with
 *                            o.plots levelled flat
 *   paint(stage, size, ...)  an RGBA texture of the covers, painted, not photographed
 *   coverGrid(stage, n)      which cover lies at every cell of a grid (docs/js/groundform.js)
 *   splat(stage, n)          which cover lies where, as shares, for the page to
 *                            lay each cover's close-up surface (docs/js/surfaces.js)
 */
(function (global) {
  'use strict';

  /* ---------------------------------------------------------------- bytes */

  function b64bytes(s) {
    if (typeof Buffer !== 'undefined') return new Uint8Array(Buffer.from(s, 'base64'));
    const bin = global.atob(s), out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  }
  function bytesB64(u8) {
    if (typeof Buffer !== 'undefined') return Buffer.from(u8.buffer, u8.byteOffset, u8.byteLength).toString('base64');
    let s = '';
    for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000));
    return global.btoa(s);
  }
  const int16 = (u8) => { const v = new DataView(u8.buffer, u8.byteOffset, u8.byteLength), n = u8.length / 2, o = new Float32Array(n); for (let i = 0; i < n; i++) o[i] = v.getInt16(i * 2, true) / 2; return o; };
  function halves(f32) {
    const u8 = new Uint8Array(f32.length * 2), v = new DataView(u8.buffer);
    for (let i = 0; i < f32.length; i++) v.setInt16(i * 2, Math.max(-32768, Math.min(32767, Math.round(f32[i] * 2))), true);
    return u8;
  }

  /* ---------------------------------------------------------------- noise */

  const PERM = new Uint8Array(512);
  (function () {
    let s = 1234567;
    const p = Array.from({ length: 256 }, (_, i) => i);
    for (let i = 255; i > 0; i--) { s = (s * 1103515245 + 12345) & 0x7fffffff; const j = s % (i + 1); [p[i], p[j]] = [p[j], p[i]]; }
    for (let i = 0; i < 512; i++) PERM[i] = p[i & 255];
  })();
  const hash2 = (x, y) => PERM[(PERM[x & 255] + y) & 255] / 255;
  const hash3 = (x, y, k) => PERM[(PERM[(PERM[x & 255] + y) & 255] + k) & 255] / 255;
  function vnoise(x, y) {
    const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi;
    const u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
    const a = hash2(xi, yi), b = hash2(xi + 1, yi), c = hash2(xi, yi + 1), d = hash2(xi + 1, yi + 1);
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
  }
  const fbm = (x, y) => (vnoise(x, y) * 0.55 + vnoise(x * 2.03 + 17.1, y * 2.03 + 3.3) * 0.3 + vnoise(x * 4.1 + 41.7, y * 4.1 + 9.2) * 0.15);

  /* ---------------------------------------------------------------- reading */

  function read(samples) {
    const h = samples.height, im = samples.imagery;
    return {
      site: samples.site, name: samples.name, lat: samples.lat, lon: samples.lon,
      realRadiusKm: samples.realRadiusKm, col: samples.col, row: samples.row, from: samples.from,
      hn: h.cells, height: int16(b64bytes(h.data)),
      cn: im.cells, rgb: b64bytes(im.data),
    };
  }

  /** Bilinear height in real metres at grid coordinates (cx, cy) of an n x n grid. */
  function bilinear(arr, n, cx, cy) {
    const x = Math.max(0, Math.min(n - 1.001, cx)), y = Math.max(0, Math.min(n - 1.001, cy));
    const x0 = Math.floor(x), y0 = Math.floor(y), ax = x - x0, ay = y - y0, i = y0 * n + x0;
    return arr[i] * (1 - ax) * (1 - ay) + arr[i + 1] * ax * (1 - ay) + arr[i + n] * (1 - ax) * ay + arr[i + n + 1] * ax * ay;
  }

  const coverIndex = (spec) => { const m = new Map(); spec.covers.forEach((c, i) => m.set(c.id, i)); return m; };

  /** The cover of every imagery cell, by data/ground.json classify.rules, first match. */
  function classify(g, spec) {
    const n = g.cn, idx = coverIndex(spec), out = new Uint8Array(n * n);
    const cellM = (g.realRadiusKm * 2000) / g.hn, scale = g.hn / n;
    const bright = new Float32Array(n * n);
    for (let i = 0; i < n * n; i++) bright[i] = (g.rgb[i * 3] + g.rgb[i * 3 + 1] + g.rgb[i * 3 + 2]) / 3;
    const rules = spec.classify.rules.map((r) => ({ cover: idx.get(r.cover), w: r.when }));
    for (let y = 0; y < n; y++) {
      for (let x = 0; x < n; x++) {
        const i = y * n + x, r = g.rgb[i * 3], gr = g.rgb[i * 3 + 1], b = g.rgb[i * 3 + 2];
        const hx = (x + 0.5) * scale - 0.5, hy = (y + 0.5) * scale - 0.5;
        const height = bilinear(g.height, g.hn, hx, hy);
        const dzx = (bilinear(g.height, g.hn, hx + 1, hy) - bilinear(g.height, g.hn, hx - 1, hy)) / (2 * cellM);
        const dzy = (bilinear(g.height, g.hn, hx, hy + 1) - bilinear(g.height, g.hn, hx, hy - 1)) / (2 * cellM);
        const slope = (Math.atan(Math.hypot(dzx, dzy)) * 180) / Math.PI;
        let m = 0, m2 = 0, k = 0;
        for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
          const xx = Math.max(0, Math.min(n - 1, x + dx)), yy = Math.max(0, Math.min(n - 1, y + dy)), v = bright[yy * n + xx];
          m += v; m2 += v * v; k++;
        }
        const f = {
          brightness: bright[i], green: gr - Math.max(r, b), warm: r - b, cool: b - r, blue: b - Math.max(r, gr),
          grey: Math.max(r, gr, b) - Math.min(r, gr, b), slope, height, texture: Math.sqrt(Math.max(0, m2 / k - (m / k) ** 2)),
        };
        out[i] = rules.find((q) => holds(q.w, f)).cover;
      }
    }
    return out;
  }
  function holds(w, f) {
    for (const key in w) {
      const v = w[key];
      if (key.endsWith('Below')) { if (!(f[key.slice(0, -5)] < v)) return false; }
      else if (key.endsWith('Over')) { if (!(f[key.slice(0, -4)] > v)) return false; }
    }
    return true;
  }

  /**
   * Take the built-over out. A majority pass wipes one-cell lines; then every
   * developed cell takes the cover of the nearest natural, dry cell to a
   * point wobbled by `jitter` cells of noise - found by propagating the nearest
   * seed in two sweeps - or, with none anywhere, `fallback`.
   */
  function clear(cover, n, spec, fallback) {
    const idx = coverIndex(spec), developed = spec.covers.map((c) => !!c.developed), water = idx.get('water');
    let c = cover;
    for (let pass = 0; pass < (spec.clearing.majority || 0); pass++) {
      const next = new Uint8Array(c), count = new Uint16Array(spec.covers.length);
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
        count.fill(0);
        for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) count[c[Math.max(0, Math.min(n - 1, y + dy)) * n + Math.max(0, Math.min(n - 1, x + dx))]]++;
        let best = c[y * n + x], bc = 0;
        for (let k = 0; k < count.length; k++) if (count[k] > bc) { bc = count[k]; best = k; }
        if (bc >= 5) next[y * n + x] = best;
      }
      c = next;
    }
    /* nearest seed, two chamfer sweeps carrying the seed's coordinates */
    const INF = 1e9, sx = new Int32Array(n * n).fill(-1), sy = new Int32Array(n * n), d = new Float64Array(n * n).fill(INF);
    let seeds = 0;
    for (let i = 0; i < n * n; i++) if (!developed[c[i]] && c[i] !== water) { sx[i] = i % n; sy[i] = (i / n) | 0; d[i] = 0; seeds++; }
    const out = new Uint8Array(c);
    if (!seeds) { for (let i = 0; i < n * n; i++) if (developed[c[i]]) out[i] = fallback; return { cover: out, cleared: count(c, developed), seeds }; }
    const relax = (x, y, nx, ny) => {
      if (nx < 0 || ny < 0 || nx >= n || ny >= n) return;
      const j = ny * n + nx; if (sx[j] < 0) return;
      const dd = (x - sx[j]) ** 2 + (y - sy[j]) ** 2, i = y * n + x;
      if (dd < d[i]) { d[i] = dd; sx[i] = sx[j]; sy[i] = sy[j]; }
    };
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { relax(x, y, x - 1, y); relax(x, y, x, y - 1); relax(x, y, x - 1, y - 1); relax(x, y, x + 1, y - 1); }
    for (let y = n - 1; y >= 0; y--) for (let x = n - 1; x >= 0; x--) { relax(x, y, x + 1, y); relax(x, y, x, y + 1); relax(x, y, x + 1, y + 1); relax(x, y, x - 1, y + 1); }
    const j = spec.clearing.jitter || 0;
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const i = y * n + x;
      if (!developed[c[i]]) continue;
      const wx = Math.round(x + (vnoise(x * 0.21, y * 0.21) - 0.5) * 2 * j * 6), wy = Math.round(y + (vnoise(x * 0.21 + 50, y * 0.21 + 50) - 0.5) * 2 * j * 6);
      const k = Math.max(0, Math.min(n - 1, wy)) * n + Math.max(0, Math.min(n - 1, wx));
      const from = sx[k] >= 0 && !developed[c[sy[k] * n + sx[k]]] ? sy[k] * n + sx[k] : sy[i] * n + sx[i];
      out[i] = c[from];
    }
    return { cover: out, cleared: count(c, developed), seeds };
  }
  const count = (c, developed) => { let k = 0; for (let i = 0; i < c.length; i++) if (developed[c[i]]) k++; return k; };

  /* ---------------------------------------------------------------- the page's copy */

  function pack(g, cover, extra) {
    return Object.assign({
      site: g.site, name: g.name, lat: g.lat, lon: g.lon, realRadiusKm: g.realRadiusKm,
      height: { cells: g.hn, data: bytesB64(halves(g.height)) },
      cover: { cells: g.cn, data: bytesB64(cover) },
    }, extra || {});
  }
  function unpack(p) {
    return { site: p.site, name: p.name, lat: p.lat, lon: p.lon, realRadiusKm: p.realRadiusKm, hn: p.height.cells, height: int16(b64bytes(p.height.data)), cn: p.cover.cells, cover: b64bytes(p.cover.data), waterBearing: p.waterBearing, credits: p.credits };
  }

  /** The compass bearing (degrees) from one real point to another. */
  function bearing(a, b) {
    const r = Math.PI / 180, y = Math.sin((b.lon - a.lon) * r) * Math.cos(b.lat * r);
    const x = Math.cos(a.lat * r) * Math.sin(b.lat * r) - Math.sin(a.lat * r) * Math.cos(b.lat * r) * Math.cos((b.lon - a.lon) * r);
    return ((Math.atan2(y, x) / r) + 360) % 360;
  }

  /** Where the water lies from the middle, as a bearing, or null with none: a port's road leads inland, away from it. */
  function waterBearing(cover, n, spec) {
    const w = coverIndex(spec).get('water');
    let sx = 0, sy = 0, k = 0;
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (cover[y * n + x] === w) { sx += x - n / 2; sy += y - n / 2; k++; }
    if (k < n * n * 0.02 || Math.hypot(sx, sy) / k < n * 0.03) return null;
    return ((Math.atan2(sx, -sy) * 180) / Math.PI + 360) % 360;
  }

  /* ---------------------------------------------------------------- the stage */

  /**
   * The ground as the stage sees it. `o.bearing` is the real compass direction
   * the stage's -z (the road) points; `o.plots` are [{ x, z }] stage points a
   * town levels; `o.hexRadius` is world.hexRadius. Heights are stage metres
   * with the town's own middle at 0. `o.pads` are boxes levelled for a thing
   * that stands on them (docs/js/airfield.js): { x, z, s, c, hw, hl, blend,
   * level } - the way it is turned as a sine and cosine, its half sizes, and
   * the stage height it is level at, blending out over `blend` metres; one with
   * `land` is dry for that many metres round it, though it was water before.
   */
  function stage(g, spec, o) {
    const st = spec.stage, k = st.realMetresPerStageMetre, ex = st.verticalExaggeration;
    const th = ((o.bearing || 0) * Math.PI) / 180, cs = Math.cos(th), sn = Math.sin(th);
    const half = (g.realRadiusKm * 1000) / k;               // stage metres from the middle to the edge
    const idx = coverIndex(spec), water = idx.get('water');
    const toGrid = (x, z, n) => {
      const e = (x * cs - z * sn) * k, no = (-z * cs - x * sn) * k, R = g.realRadiusKm * 1000;
      return [((e + R) / (2 * R)) * n - 0.5, ((R - no) / (2 * R)) * n - 0.5];
    };
    const sea = st.seaLevel;
    const realAt = (x, z) => { const [cx, cy] = toGrid(x, z, g.hn); return bilinear(g.height, g.hn, cx, cy); };
    const rawCover = (x, z) => { const [cx, cy] = toGrid(x, z, g.cn); return g.cover[Math.max(0, Math.min(g.cn - 1, Math.round(cy))) * g.cn + Math.max(0, Math.min(g.cn - 1, Math.round(cx)))]; };
    /** How far a point is outside a pad, 0 on it. */
    const offPad = (p, x, z) => { const dx = x - p.x, dz = z - p.z; return Math.hypot(Math.max(0, Math.abs(dx * p.s + dz * p.c) - p.hl), Math.max(0, Math.abs(dx * p.c - dz * p.s) - p.hw)); };
    /* a town clears the ground it stands on */
    const clearCover = idx.get(st.plotCover), cleared = new Set(['forest', 'scrub', 'rock'].map((c) => idx.get(c)));
    const coverAt = (x, z) => {
      const c = rawCover(x, z);
      if (clearCover === undefined) return c;
      /* a pad that is a hill made in the shallows (`land`, in metres out from it) is land, whatever the imagery says was there */
      if (c === water) { for (const p of o.pads || []) if (p.land && offPad(p, x, z) < p.land * (0.75 + 0.5 * vnoise(x * 0.3, z * 0.3))) return clearCover; return c; }
      if (!cleared.has(c)) return c;
      for (const p of o.pads || []) if (offPad(p, x, z) < p.blend * (0.2 + 0.4 * vnoise(x * 0.3, z * 0.3))) return clearCover;
      for (const p of o.plots || []) if (Math.hypot(x - p.x, z - p.z) < st.plotRadius * o.hexRadius * (0.8 + 0.4 * vnoise(x * 0.06, z * 0.06))) return clearCover;
      return c;
    };
    /* the sea floor is not drawn: water lies a hand below sea level, flat */
    const shown = (x, z) => { const h = realAt(x, z); return h < sea ? sea - 1 : h; };
    const R = o.hexRadius;
    const plots = (o.plots || []).map((p) => ({ x: p.x, z: p.z, level: Math.max(shown(p.x, p.z), sea + st.plotMinAboveSea) }));
    const base = plots.length ? plots[0].level : Math.max(shown(0, 0), sea + st.plotMinAboveSea);
    function heightAt(x, z) {
      let h = shown(x, z);
      for (const p of plots) {
        const d = Math.hypot(x - p.x, z - p.z) / R;
        const w = d <= st.plotRadius ? 1 : d >= st.plotRadius + st.plotBlend ? 0 : 1 - smooth((d - st.plotRadius) / st.plotBlend);
        if (w > 0) h = h + (p.level - h) * w;
      }
      let y = ((h - base) * ex) / k, most = 0, sum = 0, level = 0;
      /* two pads side by side share the ground between them, the nearer having the more say */
      for (const p of o.pads || []) {
        const d = offPad(p, x, z);
        if (d >= p.blend) continue;
        const near = 1 / (d * d + 1e-4);
        most = Math.max(most, 1 - smooth(d / p.blend)); sum += near; level += near * p.level;
      }
      if (sum) y += (level / sum - y) * most;
      return y;
    }
    const seaY = ((sea - 1 - base) * ex) / k;
    return { heightAt, coverAt, half, seaY, base, bearing: o.bearing || 0, covers: spec.covers, spec, ground: g };
  }
  const smooth = (t) => t * t * (3 - 2 * t);

  /* ---------------------------------------------------------------- painting */

  const hexRgb = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];

  /**
   * Each cover's wash: its terrain's colour, toned and pulled toward a second terrain's; then, when
   * `tints` is given (Flora.groundTints, one per cover or null), pulled toward the season's ink and toned.
   */
  function washes(spec, terrains, tints) {
    const base = plainWashes(spec, terrains);
    if (!tints) return base;
    return base.map((rgb, k) => {
      const t = tints[k];
      if (!t || spec.covers[k].developed) return rgb;
      let out = rgb;
      if (t.toward) { const b = hexRgb(t.toward); out = out.map((v, i) => v + (b[i] - v) * t.by); }
      out = out.map((v) => (t.tone >= 0 ? v + (255 - v) * t.tone : v * (1 + t.tone)));
      return out.map((v) => Math.max(0, Math.min(255, v)));
    });
  }
  function plainWashes(spec, terrains) {
    const col = (id) => hexRgb(((terrains || []).find((t) => t.id === id) || {}).colour || '#8fae5d');
    return spec.covers.map((c) => {
      if (c.developed) return [128, 128, 128];
      let rgb = col(c.terrain);
      if (c.toward) { const b = col(c.toward), t = Math.abs(c.tone || 0); rgb = rgb.map((v, i) => v + (b[i] - v) * t); }
      const t = c.tone || 0;
      rgb = rgb.map((v) => (t >= 0 && !c.toward ? v + (255 - v) * t * 0.6 : v * (1 + Math.min(0, t))));
      return rgb.map((v) => Math.max(0, Math.min(255, v)));
    });
  }

  /**
   * Paint the stage's ground as a size x size RGBA texture covering the square
   * of side 2 * half stage metres, north of the texture up the stage's -z.
   * `terrains` is data/terrain.json terrains; `ink` and `paper` are the
   * palette's soot and tallow; `tints` the season's (Flora.groundTints), or
   * left out for the ground as it is all year.
   */
  function paint(sg, size, terrains, ink, paper, tints) {
    const spec = sg.spec, p = spec.paint, wash = washes(spec, terrains, tints), soot = hexRgb(ink || '#1A1714'), tallow = hexRgb(paper || '#EDE4D1');
    const covers = sg.covers, out = new Uint8ClampedArray(size * size * 4);
    const cellStage = (2 * sg.half) / sg.ground.cn, warp = p.edgeWarp * cellStage;
    const marks = covers.map((c) => c.mark || 'none'), grain = covers.map((c) => c.grain || 0);
    for (let j = 0; j < size; j++) {
      const z = -sg.half + ((j + 0.5) / size) * 2 * sg.half;
      for (let i = 0; i < size; i++) {
        const x = -sg.half + ((i + 0.5) / size) * 2 * sg.half;
        const [wx, wz] = warped(x, z, warp, cellStage);
        const c = sg.coverAt(wx, wz);
        let [r, g, b] = wash[c];
        /* the wash's own unevenness, a big soft bloom and a finer grain */
        const bloom = (fbm(x * 0.025, z * 0.025) - 0.5) * 0.22 + (fbm(x * 0.4, z * 0.4) - 0.5) * grain[c] * 0.35;
        r *= 1 + bloom; g *= 1 + bloom; b *= 1 + bloom * 0.8;
        /* a wash pools darker where it stops */
        const near = sg.coverAt(wx + cellStage * 0.9, wz) !== c || sg.coverAt(wx, wz + cellStage * 0.9) !== c || sg.coverAt(wx - cellStage * 0.9, wz) !== c || sg.coverAt(wx, wz - cellStage * 0.9) !== c;
        if (near) { r *= 1 - p.poolEdge; g *= 1 - p.poolEdge; b *= 1 - p.poolEdge; }
        /* the mark, in soot at a fraction of full strength */
        const m = mark(marks[c], x, z);
        if (m > 0) { r += (soot[0] - r) * m; g += (soot[1] - g) * m; b += (soot[2] - b) * m; }
        /* the page under it all */
        const pg = (hash2((i * 7) & 1023, (j * 13) & 1023) - 0.5) * p.paper * 255;
        const o = (j * size + i) * 4;
        out[o] = r + (tallow[0] - r) * p.paper + pg; out[o + 1] = g + (tallow[1] - g) * p.paper + pg; out[o + 2] = b + (tallow[2] - b) * p.paper + pg; out[o + 3] = 255;
      }
    }
    return out;
  }

  /** A point moved by the noise that ragged-edges every cover: paint and splat move it the same way, so they agree where a cover stops. */
  function warped(x, z, warp, cellStage) {
    return [
      x + (vnoise(x * 0.09, z * 0.09) - 0.5) * 2 * warp + (vnoise(x * 0.55, z * 0.55) - 0.5) * cellStage * 1.3,
      z + (vnoise(x * 0.09 + 31, z * 0.09 + 7) - 0.5) * 2 * warp + (vnoise(x * 0.55 + 13, z * 0.55 + 71) - 0.5) * cellStage * 1.3,
    ];
  }

  /** The cover at the middle of every cell of an n x n grid over the square paint() covers, its edges as ragged as the painting's (docs/js/groundform.js). */
  function coverGrid(sg, n) {
    const cellStage = (2 * sg.half) / sg.ground.cn, warp = sg.spec.paint.edgeWarp * cellStage, step = (2 * sg.half) / n, out = new Uint8Array(n * n);
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const [x, z] = warped(-sg.half + (i + 0.5) * step, -sg.half + (j + 0.5) * step, warp, cellStage); out[j * n + i] = sg.coverAt(x, z); }
    return out;
  }

  /**
   * The SPLAT: which cover lies where, as shares. An n x n grid over the same
   * square paint() covers (row 0 the far edge, -z), each texel holding the
   * share of every cover under it - the cover at its middle, softened by
   * one pass of a 3 x 3 blur - so one surface gives way to the next over a
   * texel or two. Shares are bytes, four covers to an RGBA layer, cover k in
   * layer k >> 2, channel k & 3. Returns { n, layers: [Uint8Array n*n*4] }.
   */
  function splat(sg, n) {
    const spec = sg.spec, K = sg.covers.length, L = Math.ceil(K / 4);
    const cellStage = (2 * sg.half) / sg.ground.cn, warp = spec.paint.edgeWarp * cellStage, step = (2 * sg.half) / n;
    const share = new Float32Array(n * n * K);
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      const [wx, wz] = warped(-sg.half + (i + 0.5) * step, -sg.half + (j + 0.5) * step, warp, cellStage);
      share[(j * n + i) * K + sg.coverAt(wx, wz)] = 1;
    }
    const layers = Array.from({ length: L }, () => new Uint8Array(n * n * 4));
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      for (let k = 0; k < K; k++) {
        let sum = 0, w = 0;
        for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
          const jj = j + dj, ii = i + di;
          if (jj < 0 || ii < 0 || jj >= n || ii >= n) continue;
          const f = di === 0 && dj === 0 ? 4 : di === 0 || dj === 0 ? 2 : 1;
          sum += share[(jj * n + ii) * K + k] * f; w += f;
        }
        layers[k >> 2][(j * n + i) * 4 + (k & 3)] = Math.round((sum / w) * 255);
      }
    }
    return { n, layers };
  }

  /** How much soot a mark puts at (x, z): 0 none, up to about a third. */
  function mark(kind, x, z) {
    switch (kind) {
      case 'canopy': { // crowns: a blob per 3 m cell, shaded on one side
        const s = 3, cx = Math.floor(x / s), cz = Math.floor(z / s);
        let best = 0;
        for (let dz = -1; dz <= 1; dz++) for (let dx = -1; dx <= 1; dx++) {
          const ax = cx + dx, az = cz + dz, px = (ax + 0.2 + hash3(ax, az, 1) * 0.6) * s, pz = (az + 0.2 + hash3(ax, az, 2) * 0.6) * s, rr = s * (0.42 + hash3(ax, az, 3) * 0.25);
          const d = Math.hypot(x - px, z - pz) / rr;
          if (d < 1) best = Math.max(best, d > 0.82 ? 0.38 : (x - px) + (z - pz) > rr * 0.2 ? 0.2 : 0.06);
        }
        return best;
      }
      case 'bushes': {
        const s = 4.5, cx = Math.floor(x / s), cz = Math.floor(z / s);
        if (hash3(cx, cz, 5) > 0.55) return 0;
        const px = (cx + 0.5) * s + (hash3(cx, cz, 6) - 0.5) * s * 0.5, pz = (cz + 0.5) * s + (hash3(cx, cz, 7) - 0.5) * s * 0.5, rr = s * (0.16 + hash3(cx, cz, 8) * 0.14);
        const d = Math.hypot(x - px, z - pz) / rr;
        return d < 1 ? (d > 0.7 ? 0.34 : 0.12) : 0;
      }
      case 'tufts': case 'reeds': {
        const s = kind === 'reeds' ? 1.1 : 1.8, cx = Math.floor(x / s), cz = Math.floor(z / s);
        if (hash3(cx, cz, 9) > (kind === 'reeds' ? 0.75 : 0.4)) return 0;
        const px = (cx + 0.5) * s, pz = (cz + 0.5) * s, len = s * 0.45;
        const lx = x - px, lz = z - pz, along = -lz, across = lx - lz * 0.25;
        return Math.abs(across) < 0.14 && along > -len * 0.2 && along < len ? (kind === 'reeds' ? 0.32 : 0.24) : 0;
      }
      case 'ripples': {
        const v = Math.sin((x * 0.6 + z * 0.25 + vnoise(x * 0.05, z * 0.05) * 6) * 2.2);
        return v > 0.93 ? 0.14 : 0;
      }
      case 'strata': {
        const v = Math.sin((z * 0.35 + x * 0.12 + fbm(x * 0.03, z * 0.03) * 9) * 3.1);
        const crack = vnoise(x * 0.7, z * 0.7);
        return v > 0.9 ? 0.26 : crack > 0.86 ? 0.18 : 0;
      }
      default: return 0;
    }
  }

  /* ---------------------------------------------------------------- roads and places, read */

  /**
   * A road between two real places, read off the real ground (data/ground.json
   * roads; Addendum I, P-51 layer 1). `road` is data/earth/roads/<route>.samples.json:
   * one sampled square per stretch, from the first place to the second. Each is
   * classified and cleared like a site, and the covers within corridorM of the
   * line name the stretch through roads.letter. Returns { ground, stretches } with
   * ground null when a stretch is too wet to walk.
   */
  function readRoad(road, spec) {
    const rd = spec.roads, idx = coverIndex(spec), water = idx.get('water');
    const R = Math.PI / 180;
    const dE = (road.to.lon - road.from.lon) * Math.cos(((road.from.lat + road.to.lat) / 2) * R), dN = road.to.lat - road.from.lat;
    const len = Math.hypot(dE, dN) || 1, ue = dE / len, un = dN / len;
    const out = [];
    let ok = true;
    for (const st of road.stretches) {
      const g = read(Object.assign({ site: road.route, name: road.route }, st));
      const { cover } = clear(classify(g, spec), g.cn, spec, idx.get('meadow'));
      const n = g.cn, cellKm = (g.realRadiusKm * 2) / n, tally = new Map();
      let all = 0, wet = 0;
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
        const e = (x + 0.5 - n / 2) * cellKm, no = (n / 2 - y - 0.5) * cellKm;
        if (Math.abs(e * un - no * ue) * 1000 > rd.corridorM || Math.abs(e * ue + no * un) > g.realRadiusKm) continue;
        const c = cover[y * n + x];
        all++;
        if (c === water) { wet++; continue; }
        const id = spec.covers[c].id;
        if (rd.letter[id]) tally.set(id, (tally.get(id) || 0) + 1);
      }
      let best = null, bc = -1;
      for (const [id, k] of tally) if (k > bc) { bc = k; best = id; }
      const share = all ? wet / all : 1, walk = share <= rd.waterMax && best;
      if (!walk) ok = false;
      out.push({ lat: st.lat, lon: st.lon, cover: best, letter: walk ? rd.letter[best] : null, water: Math.round(share * 100) / 100 });
    }
    return { ground: ok ? out.map((s) => s.letter) : null, stretches: out };
  }

  /** A place's terrain and waters, read off its cleared covers (data/ground.json placeGround): the plot it clears, then what holds a share round it. */
  function readPlace(cover, spec) {
    const pg = spec.placeGround, water = coverIndex(spec).get('water'), share = new Map();
    let dry = 0, wet = 0;
    for (let i = 0; i < cover.length; i++) {
      if (cover[i] === water) { wet++; continue; }
      const t = spec.covers[cover[i]].terrain;
      if (!t) continue;
      dry++; share.set(t, (share.get(t) || 0) + 1);
    }
    /* the town clears its own plot to stage.plotCover, so it always stands on that cover's terrain first */
    const plot = (spec.covers.find((c) => c.id === spec.stage.plotCover) || {}).terrain;
    const around = [...share].filter(([, k]) => k / (dry || 1) >= pg.terrainShare).sort((a, b) => b[1] - a[1]).map(([t]) => t);
    const terrain = (plot ? [plot] : []).concat(around.filter((t) => t !== plot));
    return { terrain, waters: wet / cover.length >= pg.watersShare ? [pg.waters] : [] };
  }

  const api = { readRoad, readPlace, read, classify, clear, pack, unpack, stage, paint, coverGrid, splat, washes, bearing, waterBearing, coverIndex, bilinear };
  global.Ground = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
