/*
 * skydraw.js - draws the Observatory's night sky on a canvas: stars, the Milky Way, the pictures people see in the stars, the Sun,
 * the Moon and the planets as they look tonight, eclipses, and the faint things only a telescope shows.
 *
 * Where everything is comes from docs/js/nightsky.js, and nothing is placed by hand. How a face looks up close is our own sketch: the
 * Moon's seas and its biggest craters stand where they really are, with the sunlight and the Earth's shadow falling on them as they
 * do; the small craters, the clouds of Jupiter and the wisps of a nebula are drawn to look right and are not a photograph.
 * It touches no page: give it a 2D canvas and a way to make more (tools/ use it from Node).
 */
(function (global) {
  'use strict';
  const M = () => global.NightSky.math, D2R = Math.PI / 180, R2D = 180 / Math.PI;
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), mix = (a, b, t) => a + (b - a) * t, step = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const rgb = (c, a) => (a === undefined ? `rgb(${c.map((x) => Math.round(x)).join(',')})` : `rgba(${c.map((x) => Math.round(x)).join(',')},${a})`);
  const seeded = (n) => () => { n = (n + 0x6d2b79f5) | 0; let t = Math.imul(n ^ (n >>> 15), 1 | n); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  const hash = (s) => { let h = 2166136261; for (const c of s) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h | 0; };
  const FACE = "'Alegreya Sans', sans-serif", CAPS = "'Oswald', sans-serif";
  const GOLD = [230, 192, 112], PINK = [240, 170, 200];

  /** A star's colour from how blue or red it is measured to be (B-V), a touch stronger than the eye sees it. */
  function tint(bv) {
    const S = [[-0.3, 158, 188, 255], [0, 202, 218, 255], [0.35, 240, 242, 255], [0.65, 255, 244, 226], [1, 255, 220, 172], [1.5, 255, 182, 118], [2, 255, 150, 92]];
    if (bv <= S[0][0]) return S[0].slice(1); for (let i = 1; i < S.length; i++) if (bv <= S[i][0]) { const t = (bv - S[i - 1][0]) / (S[i][0] - S[i - 1][0]); return [1, 2, 3].map((k) => mix(S[i - 1][k], S[i][k], t)); } return S[6].slice(1);
  }

  /* the Moon: its seas and its big craters, by where they are on it [east, north, half width in degrees, ...] */
  const SEAS = [[-16, 33, 18, 17], [17.5, 28, 11, 10], [31, 8.5, 14, 11], [59, 17, 8.6, 6.4], [51, -8, 10, 13], [35, -15, 5.6, 5.6], [-16, -21, 11, 10], [-39, -24, 6.6, 6.6], [-57, 20, 13, 26], [-45, -4, 13, 11], [3, 57, 34, 4.5], [-23, -10, 6.5, 6], [-31, 7, 9, 6], [4, 13, 4.6, 4], [-10, 12, 6, 4], [87, -2, 6, 5], [43, 3, 8, 7], [-32, 45, 5, 4]];
  const PITS = [[-11.4, -43.3, 1.9, 1], [-20, 9.6, 1.7, 1], [-38, 8.1, 0.9, 1], [-47.5, 23.7, 0.8, 1], [-9.4, 51.6, 1.9, -1], [-68.6, -5.4, 4, -1], [-2, -9.2, 2.9, 0], [-3, -13.4, 2.1, 0], [-2, -18.2, 1.8, 0], [-14.4, -58.4, 4.4, 0], [26.4, -11.4, 1.8, 0], [24, -13.2, 1.8, 0], [23.4, -18, 1.8, 0], [60.4, -25.3, 3.2, 0], [61, -8.9, 2.4, 0], [-40, -17.6, 2.1, 0], [-6, -50, 3.2, 0], [-22, -49.6, 2.6, 0], [-55, -44.4, 4, 0], [4.8, -5.5, 2.5, 0], [4, -11.3, 2.4, 0], [-4, 29.7, 1.5, 0], [17.4, 50.2, 1.6, 0], [16.3, 44.3, 1.3, 0], [30, 31.8, 1.8, 0], [56.5, 53.6, 2.2, -1], [55.5, 27.7, 2.3, 0], [41.5, -45, 3.6, 0], [6, -41, 2.3, 0], [0.7, -33, 2.4, 0], [47, 16, 0.6, 1], [-61, -21, 1.2, 1], [61, -56, 2, 0], [-1, -30, 2, 0], [-5, -38, 2, 0], [14, -20, 1.6, 0], [19, -28, 1.9, 0], [30, -34, 2, 0], [0, -51, 2, 0], [24, -51, 2, 0]];
  let moonMap = null;
  function moon() {
    if (moonMap) return moonMap;
    const W = 720, H = 360, light = new Float32Array(W * H), high = new Float32Array(W * H), r = seeded(1969);
    const wob = Array.from({ length: 26 }, () => [r() * 6.28, r() * 6.28, 2 + r() * 9, r() * 6.28]);
    for (let y = 0; y < H; y++) { const la = 90 - (y + 0.5) / 2, cl = Math.cos(la * D2R);
      for (let x = 0; x < W; x++) { const lo = (x + 0.5) / 2 - 180; let rough = 0; for (const [a, b, f, c] of wob) rough += Math.sin(lo * D2R * f + a) * Math.sin(la * D2R * f + b + c) / wob.length * 2.2;
        let sea = 0; if (Math.abs(lo) < 110) for (const [ex, ny, wx, wy] of SEAS) { const dx = ((lo - ex) * cl) / (wx * Math.max(0.5, Math.cos(ny * D2R))), dy = (la - ny) / wy, d = Math.sqrt(dx * dx + dy * dy); sea = Math.max(sea, 1 - step(0.78, 1.16, d + rough * 0.24)); }
        light[y * W + x] = mix(0.86 + rough * 0.07, 0.5 + rough * 0.05, sea); } }
    const dig = (ex, ny, rad, deep, shine) => { const cl = Math.max(0.08, Math.cos(ny * D2R)), R = rad * 1.6, x0 = Math.floor((ex - R / cl + 180) * 2), x1 = Math.ceil((ex + R / cl + 180) * 2), y0 = Math.max(0, Math.floor((90 - ny - R) * 2)), y1 = Math.min(H - 1, Math.ceil((90 - ny + R) * 2));
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const lo = (x + 0.5) / 2 - 180, la = 90 - (y + 0.5) / 2, d = Math.hypot((lo - ex) * cl, la - ny) / rad, i = y * W + ((x % W) + W) % W; if (d > 1.6) continue; high[i] += deep * (d < 1 ? d * d * d * 1.2 - 1 : 0.2 * Math.exp(-(d - 1) * 6)); if (shine) light[i] += shine * Math.max(0, 1.1 - d) * 0.28; } };
    for (let i = 0; i < 620; i++) { const ny = Math.asin(r() * 2 - 1) * R2D, ex = r() * 220 - 110, rad = 0.5 + Math.pow(r(), 5) * 2.2, at = light[clamp(Math.floor((90 - ny) * 2), 0, H - 1) * W + clamp(Math.floor((ex + 180) * 2), 0, W - 1)]; if (at < 0.68 && r() < 0.8) continue; dig(ex, ny, rad, 0.55, r() < 0.06 ? 1 : 0); }
    for (const [ex, ny, rad, s] of PITS) { dig(ex, ny, rad, 1, s); if (s > 0) { /* bright young craters throw rays */ const n = 9 + Math.floor(r() * 5), far = rad * (ny < -40 ? 26 : 9); for (let k = 0; k < n; k++) { const a = (k / n) * 6.283 + r() * 0.4, L = far * (0.35 + r() * 0.65); for (let t = 0; t < L; t += 0.35) { const la = ny + Math.sin(a) * t, lo = ex + (Math.cos(a) * t) / Math.max(0.2, Math.cos(la * D2R)); if (Math.abs(la) > 88) continue; const i = clamp(Math.floor((90 - la) * 2), 0, H - 1) * W + ((Math.floor((lo + 180) * 2) % W) + W) % W; light[i] += 0.13 * (1 - t / L); if (i + 1 < W * H) light[i + 1] += 0.08 * (1 - t / L); } } } }
    moonMap = { W, H, light, high }; return moonMap;
  }

  function create(o) {
    const { K, make } = o, sprites = new Map(), { dot, cross, unit, back, toAltAz, mul } = M(), W = o.words;
    let faint = null;
    /** The stars only a telescope shows (docs/world/sky/faint.js), once the page has fetched them. */
    function addFaint(b64) {
      const s = typeof atob === 'function' ? atob(b64) : Buffer.from(b64, 'base64').toString('latin1'), n = s.length / 6, at = (i) => s.charCodeAt(i), v = new Float32Array(n * 3), mag = new Float32Array(n), col = new Array(n);
      for (let i = 0; i < n; i++) { const k = i * 6, ra = ((at(k) | (at(k + 1) << 8)) / 65536) * 360, d = at(k + 2) | (at(k + 3) << 8), dec = ((d > 32767 ? d - 65536 : d) / 32767) * 90, bv = at(k + 5), p = M().fromRaDec(ra, dec); v.set(p, i * 3); mag[i] = at(k + 4) / 20; col[i] = tint((bv > 127 ? bv - 256 : bv) / 50); }
      faint = { n, v, mag, col };
    }
    const sprite = (key, w, draw) => { let s = sprites.get(key); if (!s) { s = make(w, w); draw(s.getContext('2d'), w, s); sprites.set(key, s); if (sprites.size > 90) sprites.delete(sprites.keys().next().value); } return s; };
    const glow = (c, key) => sprite(`glow${key}`, 64, (g) => { const q = g.createRadialGradient(32, 32, 0, 32, 32, 32); q.addColorStop(0, rgb(c, 0.95)); q.addColorStop(0.16, rgb(c, 0.5)); q.addColorStop(0.45, rgb(c, 0.13)); q.addColorStop(1, rgb(c, 0)); g.fillStyle = q; g.fillRect(0, 0, 64, 64); });
    const starCol = K.star.map((s) => tint(s.bv)), starBand = K.star.map((s) => Math.round(clamp(s.bv, -0.3, 2) * 4));

    /* ---- a round body, worked out a dot at a time: north up, as it looks from here. The sheet it is drawn on turns it to match the sky. */
    function globe(name, px, ms, place, b, clear, W3) {
      const d = b.v, d3 = unit(d), north = unit([-d3[2] * d3[0], -d3[2] * d3[1], 1 - d3[2] * d3[2]]), east = cross(north, d3), r = [-east[0], -east[1], -east[2]];
      const ax = K.axis(name, ms), side = cross(ax.n, ax.zero), sun = W3.Sun, sv = unit([sun.v[0] * sun.km - d[0] * b.km, sun.v[1] * sun.km - d[1] * b.km, sun.v[2] * sun.km - d[2] * b.km]);
      const wide = name === 'Saturn' ? 2.4 : 1.03, n = Math.max(8, Math.ceil(px * 2 * wide)), sq = { Jupiter: 0.935, Saturn: 0.902 }[name] || 1, sh = name === 'Moon' ? K.shadow(ms) : null, dark = sh && sh.ahead && Math.hypot(...sh.off) < sh.half + 1800;
      const key = `${name}|${n}|${clear ? 1 : 0}|${[...sv.map((x) => dot(sv, r).toFixed(2)).slice(0, 1), dot(sv, north).toFixed(2), dot(ax.n, r).toFixed(2), dot(ax.n, north).toFixed(3), dot(ax.zero, r).toFixed(2), dot(ax.zero, north).toFixed(2)]}${dark ? sh.off.map((x) => Math.round(x / 40)) : ''}`;
      return { wide, north, sprite: sprite(key, n, (g) => {
        const img = g.createImageData(n, n), P = img.data, c = n / 2, R = c / wide, T = name === 'Moon' ? moon() : null, soft = 1 / R;
        const nx = dot(ax.n, r), ny = dot(ax.n, north), nz = -dot(ax.n, d3), roll = Math.hypot(nx, ny) || 1;
        for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
          const X = (x + 0.5 - c) / R, Y = (c - y - 0.5) / R, i = (y * n + x) * 4; let cr = 0, cg = 0, cb = 0, a = 0;
          /* squash along the pole for the two fast spinners */
          const along = (X * nx + Y * ny) / roll, across = (X * ny - Y * nx) / roll, rr = Math.sqrt(across * across + (along * along) / (sq * sq));
          if (rr < 1) {
            const z = Math.sqrt(1 - rr * rr), p = [X * r[0] + Y * north[0] - z * d3[0], X * r[1] + Y * north[1] - z * d3[1], X * r[2] + Y * north[2] - z * d3[2]], mu0 = dot(p, sv);
            const la = Math.asin(clamp(dot(p, ax.n), -1, 1)) * R2D, lo = Math.atan2(dot(p, side), dot(p, ax.zero)) * R2D; let L = step(-0.02, 0.12, mu0) * (0.35 + 0.65 * Math.sqrt(Math.max(0, mu0)));
            if (T) {
              const mx = clamp((lo + 180) * 2, 0, T.W - 2), my = clamp((90 - la) * 2, 1, T.H - 2), ix = Math.floor(mx), iy = Math.floor(my), fx = mx - ix, fy = my - iy, j = iy * T.W + ix, lerp = (A) => (A[j] * (1 - fx) + A[j + 1] * fx) * (1 - fy) + (A[j + T.W] * (1 - fx) + A[j + T.W + 1] * fx) * fy;
              const al = lerp(T.light), hE = (T.high[j + 1] - T.high[j]) * 1.0, hN = (T.high[j] - T.high[j + T.W]) * 1.0, cl = Math.cos(la * D2R), eastDir = [side[0] * Math.cos(lo * D2R) - ax.zero[0] * Math.sin(lo * D2R), side[1] * Math.cos(lo * D2R) - ax.zero[1] * Math.sin(lo * D2R), side[2] * Math.cos(lo * D2R) - ax.zero[2] * Math.sin(lo * D2R)], tilt = -(hE * dot(eastDir, sv)) / Math.max(0.2, cl) - hN * dot(cross(p, eastDir), sv);
              const m0 = Math.max(0, mu0 + tilt * 0.34 * (1 - step(0.25, 0.9, mu0) * 0.7)), lit = mu0 > -0.05 ? (2 * m0) / (m0 + z + 0.02) : 0; L = clamp(lit, 0, 1.25) * al * 0.94;
              let k = [1, 0.985, 0.95]; if (dark) { const o = [0, 1, 2].map((q) => sh.off[q] + p[q] * 1737.4), al2 = dot(o, sh.ax), out = Math.hypot(o[0] - sh.ax[0] * al2, o[1] - sh.ax[1] * al2, o[2] - sh.ax[2] * al2); if (out < sh.half) { const un = step(sh.dark - 60, sh.half, out), deep = 1 - step(sh.dark - 160, sh.dark + 120, out), rim = clamp(out / sh.dark, 0, 1), red = [0.15 + 0.4 * rim * rim, 0.05 + 0.13 * rim * rim * rim, 0.035 + 0.07 * rim * rim * rim]; k = [0, 1, 2].map((q) => mix(mix(0.3, 1, un) * k[q], red[q] * 1.25, deep)); } }
              const e = 0.035 * (1 - step(-0.1, 0.1, mu0)); cr = L * k[0] + e * 0.8; cg = L * k[1] + e * 0.9; cb = L * k[2] + e * 1.1;
            } else {
              const q = clamp(1 - rr, 0, 1), limb = 0.55 + 0.45 * Math.sqrt(z); let c0 = [0.9, 0.86, 0.74]; const s1 = Math.sin(la * 0.42 + Math.sin(lo * D2R * 7) * 0.18), s2 = Math.sin(lo * D2R * 12 + la * 0.9) * Math.sin(lo * D2R * 4 - la * 0.4);
              if (name === 'Jupiter') { const belt = Math.max(1 - Math.abs(la - 12) / 6, 1 - Math.abs(la + 14) / 7, 0.55 * (1 - Math.abs(la - 28) / 3), 0.5 * (1 - Math.abs(la + 32) / 3), 0), t = step(0, 0.5, belt + s2 * 0.1); c0 = [mix(0.96, 0.7, t), mix(0.9, 0.53, t), mix(0.79, 0.39, t)]; const pole = step(42, 70, Math.abs(la)); c0 = c0.map((v, h) => mix(v, [0.68, 0.64, 0.59][h], pole * 0.7)); const sx = ((lo + 60 + 540) % 360) - 180, spot = Math.hypot(sx / 9, (la + 22) / 5); if (spot < 1.25) { const w = 1 - step(0.8, 1.2, spot); c0 = c0.map((v, h) => mix(v, [0.8, 0.42, 0.3][h], w)); } }
              else if (name === 'Saturn') { const w = 0.05 * s1 + 0.05 * Math.sin(la * 0.2); c0 = [0.93 + w, 0.83 + w, 0.6 + w]; }
              else if (name === 'Mars') { const sea = step(0.1, 0.5, Math.sin(lo * D2R * 2 + 1 + 0.5 * Math.sin(la * 0.07)) * Math.cos(la * 0.05 + 0.5) + 0.4 * Math.sin(lo * D2R * 5 + la * 0.06)); c0 = [mix(0.9, 0.55, sea), mix(0.52, 0.33, sea), mix(0.31, 0.24, sea)]; const cap = Math.max(step(76, 80, la), step(80, 84, -la)); c0 = c0.map((v) => mix(v, 0.97, cap)); }
              else if (name === 'Venus') { const w = 0.02 * s2; c0 = [0.98 + w, 0.95 + w, 0.84 + w]; }
              else if (name === 'Mercury') { const w = 0.09 * s2; c0 = [0.68 + w, 0.63 + w, 0.58 + w]; }
              else if (name === 'Uranus') c0 = [0.66, 0.87, 0.88]; else if (name === 'Neptune') c0 = [0.42, 0.6, 0.92];
              const k = (name === 'Venus' || name === 'Mercury' || name === 'Mars' ? L * 1.12 : 1) * limb + q * 0; cr = c0[0] * k; cg = c0[1] * k; cb = c0[2] * k;
              if (name === 'Saturn') { /* the rings' shadow on the ball */ const t = -dot(p, ax.n) / (dot(sv, ax.n) || 1e-6); if (t > 0) { const h = Math.hypot(p[0] + sv[0] * t, p[1] + sv[1] * t, p[2] + sv[2] * t); if (h > 1.24 && h < 2.27 && !(h > 1.95 && h < 2.03)) { cr *= 0.45; cg *= 0.45; cb *= 0.45; } } }
            }
            a = clamp((1 - rr) / soft, 0, 1);
          }
          if (name === 'Saturn' && Math.abs(nz) > 0.004) {
            const zz = -(X * nx + Y * ny) / nz, h = Math.hypot(X, Y, zz), front = zz > 0 || rr >= 1;
            if (h > 1.24 && h < 2.27 && front && (rr >= 1 || zz > Math.sqrt(Math.max(0, 1 - rr * rr)))) {
              let o2 = h < 1.525 ? 0.24 : h < 1.95 ? 0.95 - 0.12 * Math.sin(h * 60) : h < 2.027 ? 0.1 : 0.72; if (h > 2.21 && h < 2.225) o2 = 0.3; const w = 0.94 * (0.9 + 0.1 * Math.sin(h * 90)); let cc = [0.9 * w, 0.82 * w, 0.66 * w];
              const q0 = X * r[0] + Y * north[0] - zz * d3[0], q1 = X * r[1] + Y * north[1] - zz * d3[1], q2 = X * r[2] + Y * north[2] - zz * d3[2], away = q0 * sv[0] + q1 * sv[1] + q2 * sv[2]; if (away < 0 && Math.sqrt(Math.max(0, h * h - away * away)) < 1) cc = cc.map((v) => v * 0.12);
              cr = mix(cr * a, cc[0], o2); cg = mix(cg * a, cc[1], o2); cb = mix(cb * a, cc[2], o2); const na = a + (1 - a) * o2; if (na > 0) { cr /= na; cg /= na; cb /= na; } a = na;
            }
          }
          if (clear) a *= clamp(Math.max(cr, cg, cb) * 1.3, 0, 1);
          P[i] = cr * 255; P[i + 1] = cg * 255; P[i + 2] = cb * 255; P[i + 3] = a * 255;
        }
        g.putImageData(img, 0, 0);
      }) };
    }

    /* ---- the faint things, sketched once each */
    function deep(t) {
      const N = 512;
      return sprite(`deep${t.id}`, N, (g) => {
        const r = seeded(hash(t.id)), c = N / 2, nor = () => (r() + r() + r() + r() - 2) / 1.15, T = t.tint || [210, 220, 240];
        const dotAt = (x, y, s, col, a) => { g.fillStyle = rgb(col, a); g.beginPath(); g.arc(x, y, s, 0, 7); g.fill(); };
        const puff = (x, y, s, col, a) => { const q = g.createRadialGradient(x, y, 0, x, y, s); q.addColorStop(0, rgb(col, a)); q.addColorStop(1, rgb(col, 0)); g.fillStyle = q; g.fillRect(x - s, y - s, 2 * s, 2 * s); };
        g.globalCompositeOperation = 'lighter';
        if (t.look === 'globular') { puff(c, c, c * 0.8, T, 0.42); puff(c, c, c * 0.3, T, 0.6); for (let i = 0; i < 2600; i++) { const a = r() * 6.283, d = c * 0.95 * Math.pow(r(), 2.3); dotAt(c + Math.cos(a) * d, c + Math.sin(a) * d, 0.5 + r() * 1.1, r() < 0.16 ? [255, 190, 130] : r() < 0.3 ? [205, 222, 255] : T, 0.35 + r() * 0.6); } }
        else if (t.look === 'cluster') { const n = t.real ? 0 : 46; for (let i = 0; i < n; i++) { const x = c + nor() * c * 0.5, y = c + nor() * c * 0.42, s = 1.4 + Math.pow(r(), 3) * 5; puff(x, y, s * 4, T, 0.45); dotAt(x, y, s, [240, 246, 255], 0.95); } if (t.spark) { puff(c + 22, c + 14, 34, t.spark, 0.75); dotAt(c + 22, c + 14, 6, t.spark, 1); } if (t.real) for (let i = 0; i < 40; i++) puff(c + nor() * c * 0.4, c + nor() * c * 0.4, 40 + r() * 60, [120, 150, 230], 0.03); }
        else if (t.look === 'galaxy') { g.translate(c, c); g.rotate((90 - (t.tilt || 0)) * D2R); g.scale(1, t.flat || 0.4); puff(0, 0, c * 0.96, T, 0.4); puff(0, 0, c * 0.5, T, 0.45); puff(0, 0, c * 0.17, [255, 240, 214], 0.95); for (let i = 0; i < 1500; i++) { const a = r() * 6.283, d = c * 0.9 * Math.sqrt(r()), arm = 0.5 + 0.5 * Math.cos(2 * (a - d / 46)); if (r() < arm) puff(Math.cos(a) * d, Math.sin(a) * d, 5 + r() * 9, d > c * 0.4 ? [180, 200, 255] : T, 0.05); } g.globalCompositeOperation = 'destination-out'; for (let k = 0; k < 2; k++) { g.lineWidth = 9; g.strokeStyle = 'rgba(0,0,0,.3)'; g.beginPath(); for (let i = 0; i < 80; i++) { const a = i / 14 + k * 3.14, d = 70 + i * 1.7; g.lineTo(Math.cos(a) * d, Math.sin(a) * d); } g.stroke(); } }
        else if (t.look === 'cloud') { for (let i = 0; i < 260; i++) { const x = c + nor() * c * 0.62, y = c + nor() * c * 0.36; puff(x, y, 26 + r() * 50, T, 0.035); } for (let i = 0; i < 26; i++) puff(c + nor() * c * 0.5, c + nor() * 24, 34, T, 0.07); for (let i = 0; i < 900; i++) dotAt(c + nor() * c * 0.62, c + nor() * c * 0.42, 0.5 + r() * 0.7, [220, 230, 255], 0.3 + r() * 0.35); if (t.id === 'large-cloud') puff(c + 96, c - 40, 20, [255, 170, 190], 0.8); }
        else if (t.look === 'nebula') { const ring = t.id === 'crab'; for (let i = 0; i < 420; i++) { const a = r() * 6.283, d = Math.abs(nor()) * c * 0.72, w = 1 + 0.35 * Math.sin(a * 3 + 1); puff(c + Math.cos(a) * d * w, c + Math.sin(a) * d * (ring ? 0.72 : 0.85), 16 + r() * 60, r() < 0.3 ? [150, 190, 235] : T, ring ? 0.02 : 0.024); } if (ring) for (let i = 0; i < 90; i++) { let a = r() * 6.283, d = c * (0.2 + r() * 0.4), x = c + Math.cos(a) * d, y = c + Math.sin(a) * d * 0.72; g.strokeStyle = rgb([235, 130, 90], 0.3); g.lineWidth = 1.6; g.beginPath(); g.moveTo(x, y); for (let k = 0; k < 5; k++) { a += nor(); x += Math.cos(a) * 14; y += Math.sin(a) * 11; g.lineTo(x, y); } g.stroke(); } else { puff(c, c, c * 0.3, [255, 214, 226], 0.4); g.globalCompositeOperation = 'destination-out'; for (let i = 0; i < 24; i++) puff(c + c * 0.24 + nor() * 40, c - c * 0.2 + nor() * 60, 34, [0, 0, 0], 0.16); g.globalCompositeOperation = 'lighter'; for (const [x, y] of t.id !== 'orion-nebula' ? [] : [[-6, 3], [5, 6], [2, -6], [11, -3]]) { puff(c + x, c + y, 9, [235, 242, 255], 0.9); dotAt(c + x, c + y, 1.7, [255, 255, 255], 1); } } }
      });
    }

    const corona = () => sprite('corona', 640, (g, n) => { const r = seeded(2037), c = n / 2, R = n / 7; g.globalCompositeOperation = 'lighter'; const q = g.createRadialGradient(c, c, R * 0.9, c, c, c * 0.8); q.addColorStop(0, 'rgba(235,242,255,.95)'); q.addColorStop(0.08, 'rgba(200,216,255,.6)'); q.addColorStop(0.3, 'rgba(160,184,240,.2)'); q.addColorStop(1, 'rgba(120,150,220,0)'); g.fillStyle = q; g.fillRect(0, 0, n, n);
      for (let i = 0; i < 300; i++) { const a = r() * 6.283, eq = 0.45 + 0.55 * Math.pow(Math.abs(Math.cos(a)), 1.4), L = R * (1.2 + r() * 2.2 * eq), w = 0.008 + r() * 0.03; const h = g.createRadialGradient(c, c, R, c, c, R + L); h.addColorStop(0, `rgba(214,226,255,${0.05 + r() * 0.11})`); h.addColorStop(1, 'rgba(160,184,240,0)'); g.fillStyle = h; g.beginPath(); g.moveTo(c + Math.cos(a - w * 1.6) * R * 0.95, c + Math.sin(a - w * 1.6) * R * 0.95); g.lineTo(c + Math.cos(a) * (R + L), c + Math.sin(a) * (R + L)); g.lineTo(c + Math.cos(a + w * 1.6) * R * 0.95, c + Math.sin(a + w * 1.6) * R * 0.95); g.fill(); } });

    /* the land round the Observatory, as a line of low hills and gum trees against the sky: height in degrees by compass bearing */
    const hill = (az) => { const a = az * D2R; return 1.6 + 0.9 * Math.sin(a * 3 + 1) + 0.6 * Math.sin(a * 7 + 2) + 0.35 * Math.sin(a * 17) + 0.22 * Math.abs(Math.sin(a * 61)) + (Math.sin(a * 5 + 4) > 0.2 ? 0.7 * Math.pow(Math.abs(Math.sin(a * 41 + 1)), 3) : 0); };
    let haze = null;

    /** The faintest star that shows with the Sun this high. */
    const faintest = (h) => (h >= 0 ? -4 : h > -6 ? mix(-4, 2, -h / 6) : h > -12 ? mix(2, 4.6, (-h - 6) / 6) : h > -18 ? mix(4.6, 6.6, (-h - 12) / 6) : 6.6);

    /**
     * Draw it all. q: { W, H, cy, scope {alt, az, deg, dome}, M (K.frame), ms, place, names, chosen (a target), draw ('south' | 'canoe'), round { x, y, r }, bare (no ground, dome or ring), t (seconds) }.
     * Returns what is on the screen to be pressed: { hits: [{ x, y, r, target | star | con }], light (0 night, 1 day), cover }.
     */
    function paint(g, q) {
      const S = q.scope, v = K.view(S, q.W, q.H, q.cy, q.cx), F = q.M, D = back(F, v.d), Rr = back(F, v.r), U = back(F, v.u), hits = [], boxes = [], W3 = q.bodies || K.wanderers(q.ms, q.place), big = S.deg > 14, eye = K.spec.eyepieces.eye.deg, R = q.round, wall = clamp(Math.min(q.W, q.H) / 850, 1, 2.2) /* a very big screen draws its stars and names bigger */;
      const put = (p) => { const z = dot(p, D), s = v.k / Math.max(1e-4, 1 + z); return { x: v.cx + s * dot(p, Rr), y: v.cy - s * dot(p, U), z }; };
      const inView = (p, m = 30) => p.z > -0.2 && (R ? Math.hypot(p.x - R.x, p.y - R.y) < R.r + m : p.x > -m && p.y > -m && p.x < q.W + m && p.y < q.H + m);
      const sunH = toAltAz(mul(F, W3.Sun.v)), cov = M().apart(W3.Sun.v, W3.Moon.v) < 1.2 ? K.cover(q.ms, q.place) : { share: 0, total: false }, hAlt = cov.total ? Math.min(sunH.alt, -7) : cov.share > 0.9 ? Math.min(sunH.alt, mix(sunH.alt, -2, (cov.share - 0.9) / 0.1)) : sunH.alt;
      const day = step(-9, 5, hAlt), up = (p) => mul(F, p)[2], line = (c, w) => { g.strokeStyle = c; g.lineWidth = w; };
      g.save(); g.clearRect(0, 0, q.W, q.H); if (R) { g.beginPath(); g.arc(R.x, R.y, R.r, 0, 7); g.clip(); }

      /* the sky itself: dark above, a little lighter toward the ground, and blue by day */
      const altAt = (y) => toAltAz(v.look(v.cx, y)).alt, skyAt = (alt) => { const f = clamp(alt / 70, 0, 1), n = [mix(24, 6, f), mix(34, 9, f), mix(68, 28, f)], b = [mix(172, 62, f), mix(204, 120, f), mix(228, 190, f)], du = Math.exp(-Math.pow((hAlt + 4) / 6, 2)) * (1 - f) * (cov.total ? 1 : 0.8); return [0, 1, 2].map((i) => mix(mix(n[i], b[i], day), [226, 142, 92][i], du * 0.45)); };
      const bg = g.createLinearGradient(0, 0, 0, q.H); for (let i = 0; i <= 6; i++) bg.addColorStop(i / 6, rgb(skyAt(Math.max(0, altAt((q.H * i) / 6))))); g.fillStyle = bg; g.fillRect(0, 0, q.W, q.H);
      if (hAlt < 4 && hAlt > -16 && !cov.total) { const p = v.put(M().fromAltAz(0, sunH.az)); if (p.z > 0) { const s = 34 * v.perDeg, h = g.createRadialGradient(p.x, p.y, 0, p.x, p.y, s); const a = 0.55 * (1 - Math.abs(hAlt + 6) / 10); if (a > 0) { h.addColorStop(0, `rgba(255,170,90,${a})`); h.addColorStop(1, 'rgba(255,150,90,0)'); g.fillStyle = h; g.fillRect(p.x - s, p.y - s, 2 * s, 2 * s); } } }

      /* the Milky Way, washed out by a bright Moon as it is on a real night */
      const moonUp = up(W3.Moon.v) > 0 ? 0.5 * (1 - dot(W3.Moon.v, W3.Sun.v)) : 0, wash = (1 - day) * step(-7, -17, hAlt) * (1 - 0.5 * moonUp);
      if (wash > 0.02 && S.deg > 2.5) {
        const f = 4, w = Math.ceil(q.W / f), h = Math.ceil(q.H / f); if (!haze || haze.width !== w || haze.height !== h) haze = make(w, h); const m = haze.getContext('2d'), sp = glow([150, 164, 214], 'milky'), s = Math.max(6, (4.1 * v.perDeg) / f); m.globalCompositeOperation = 'source-over'; m.clearRect(0, 0, w, h); m.globalCompositeOperation = 'lighter';
        for (const d of K.milky) { const z = dot(d.v, D); if (z < 0.1) continue; const p = put(d.v); if (p.x < -s * f || p.y < -s * f || p.x > q.W + s * f || p.y > q.H + s * f) continue; m.globalAlpha = 0.02 + 0.032 * d.k; m.drawImage(sp, p.x / f - s, p.y / f - s, 2 * s, 2 * s); }
        m.globalAlpha = 1; g.globalAlpha = wash * (S.deg < 12 ? 0.4 : q.chosen && q.chosen.kind === 'figure' ? 1 : 0.85); g.globalCompositeOperation = 'lighter'; g.drawImage(haze, 0, 0, w * f, h * f); g.globalCompositeOperation = 'source-over'; g.globalAlpha = 1;
      }

      /* the faint things that are really there: by eye a smudge, in the telescope our sketch of them */
      const T = q.chosen, dim = faintest(hAlt), deepOn = [];
      for (const t of K.targets.values()) { if (t.kind !== 'deep') continue; const d = K.whereOf(t), p = put(d); if (!inView(p, 60) || (up(d) < 0 && !q.bare)) continue; const px = ((t.size || 10) / 60) * v.perDeg; deepOn.push({ t, p, px }); if (t.look === 'none' || day > 0.5) continue; const n = put(unit([d[0], d[1], d[2] + 0.002])), s = Math.max(px, 5), a = clamp((dim + 1.6 - t.mag * 0.62) / 3, 0, 1) * (px < 14 ? 0.55 : S.deg > 20 ? 0.6 : 0.95); if (a <= 0.02 || (px < 3 && t.mag > 5)) continue; g.save(); g.translate(p.x, p.y); g.rotate(Math.atan2(n.x - p.x, p.y - n.y)); g.globalAlpha = a; g.globalCompositeOperation = 'lighter'; g.drawImage(deep(t), -s / 2, -s / 2, s, s); g.restore(); }

      /* people's pictures: the lines, then their names */
      const figs = q.names && !(R && S.deg < 6), gone = 1 - day, conNames = [];
      if ((figs || (T && T.kind === 'constellation')) && gone > 0.1) for (const c of K.cons) {
        const mine = T && T.con === c.id; if (mine && q.draw === 'canoe') continue; if ((!figs || (q.draw && !mine)) && !mine) continue; const mid = put(c.v); if (dot(c.v, D) < 0) continue; let seen = false;
        line(mine ? rgb([232, 200, 128], 0.92) : `rgba(214,196,150,${0.34 * gone})`, mine ? 1.8 : 1); g.beginPath(); for (const l of c.lines) { let was = null; for (const d of l) { const p = put(d); if (was && p.z > 0.1 && was.z > 0.1) { const L = Math.hypot(p.x - was.x, p.y - was.y), k = Math.min(0.3, 5 / (L || 1)); if (L < 2 * Math.max(q.W, q.H)) { g.moveTo(mix(was.x, p.x, k), mix(was.y, p.y, k)); g.lineTo(mix(p.x, was.x, k), mix(p.y, was.y, k)); if (inView(p, 0) || inView(was, 0)) seen = true; } } was = p; } } g.stroke();
        if (seen && big && inView(mid, -20) && (q.bare || up(c.v) > 0.06) && !(q.draw === 'canoe' && mine)) conNames.push({ c, p: mid, mine });
      }

      /* the stars */
      const zoom = Math.log2(eye / S.deg), lim = Math.min(dim, R ? 9 : S.deg > 70 ? 5 : K.spec.sky.faintEye) , grow = (1 + 0.09 * clamp(zoom, -1, 7)) * wall, names = [];
      if (R && faint && dim > 5 && S.deg < 16) { const c = Math.cos(Math.min(80, S.deg * 0.9) * D2R); for (let i = 0; i < faint.n; i++) { const x = faint.v[i * 3], y = faint.v[i * 3 + 1], z = faint.v[i * 3 + 2]; if (x * D[0] + y * D[1] + z * D[2] < c) continue; const p = put([x, y, z]); if (!inView(p, 4)) continue; g.fillStyle = rgb(faint.col[i], clamp(1.25 - (faint.mag[i] - 6) * 0.28, 0.4, 1)); g.beginPath(); g.arc(p.x, p.y, 0.6 + 0.35 * (8 - faint.mag[i]), 0, 7); g.fill(); } }
      for (let i = 0; i < K.star.length; i++) {
        const s = K.star[i]; if (s.mag > lim) break; const z = dot(s.v, D); if (z < 0.05) continue; const p = put(s.v); if (!inView(p, 12)) continue;
        const low = up(s.v), air = q.bare ? 1 : clamp(0.35 + low * 4, 0, 1); if (low < 0 && !q.bare) continue;
        const tw = q.t && !R ? 1 + 0.16 * Math.sin(q.t * (3 + (i % 7)) + i * 1.7) * (1.4 - clamp(low, 0, 1)) : 1, show = clamp((lim - s.mag) * 1.4 + 0.25, 0, 1) * air, r = (0.72 + 0.78 * Math.pow(clamp(4.6 - s.mag, 0, 7), 0.88)) * grow;
        if (s.mag < 2.6 && show > 0.3) { const h = r * (4.6 + (s.mag < 0.6 ? 1.4 : 0)); g.globalAlpha = 0.72 * show * tw; g.drawImage(glow(starCol[i], starBand[i]), p.x - h, p.y - h, 2 * h, 2 * h); }
        g.globalAlpha = clamp(show * tw * (s.mag > 4 ? 0.85 : 1), 0, 1); g.fillStyle = rgb(starCol[i].map((c) => mix(c, 255, s.mag < 1.5 ? 0.45 : 0.1))); g.beginPath(); g.arc(p.x, p.y, r, 0, 7); g.fill(); g.globalAlpha = 1;
        hits.push({ x: p.x, y: p.y, r: 16 + (s.mag < 2 ? 8 : 0), pull: 4 - s.mag, star: s });
        const inFig = T && T.con === s.con; if (s.name && show > 0.5 && (s.mag < 1.75 + clamp(zoom, 0, 3) * 1.4 || (inFig && s.mag < 2.9) || (T && T.star === s.name))) names.push({ x: p.x, y: p.y, r, s, first: (T && T.star === s.name ? -9 : 0) + s.mag });
      }

      /* the wanderers, far ones first */
      const tilt = (d) => { const p = put(d), n = put(unit([d[0], d[1], d[2] + 0.001])); return Math.atan2(n.x - p.x, p.y - n.y); }, bodies = [];
      for (const n of ['Neptune', 'Uranus', 'Saturn', 'Jupiter', 'Mars', 'Mercury', 'Venus', 'Sun', 'Moon']) {
        const b = W3[n], p = put(b.v), px = (b.deg / 2) * v.perDeg; if (!inView(p, px + 60) || (up(b.v) < -0.012 && !q.bare)) continue; const t = K.data.targets.find((x) => x.body === n && (x.kind === 'planet' || x.kind === 'moon'));
        if (n === 'Sun') {
          const s = Math.max(px, 7); if (cov.total) { const c = s * 7; g.save(); g.translate(p.x, p.y); g.rotate(tilt(b.v)); g.globalCompositeOperation = 'lighter'; g.drawImage(corona(), -c / 2 , -c / 2, c, c); g.restore(); }
          else { const h = s * (px > 40 ? 1.5 : 5), a = Math.pow(1 - cov.share, 0.4); g.globalAlpha = 0.9 * a; g.drawImage(glow([255, 236, 190], 'sun'), p.x - h, p.y - h, 2 * h, 2 * h); g.globalAlpha = 1; const f = g.createRadialGradient(p.x, p.y, 0, p.x, p.y, s); f.addColorStop(0, '#fff6d6'); f.addColorStop(0.7, '#ffe49a'); f.addColorStop(1, '#f2ac48'); g.fillStyle = f; g.beginPath(); g.arc(p.x, p.y, s, 0, 7); g.fill(); }
          hits.push({ x: p.x, y: p.y, r: Math.max(26, px), pull: 9, target: cov.share > 0 ? K.targets.get('sun-eclipse') : null, sun: true }); bodies.push({ n: 'Sun', p, px: s, mag: -26 }); continue;
        }
        if (n === 'Moon' && cov.share > 0) { const c = cov.total ? [7, 8, 14] : skyAt(sunH.alt), dk = cov.total ? 1 : 0.94, sun = put(W3.Sun.v), rs = Math.max((W3.Sun.deg / 2) * v.perDeg, 7), k = rs / ((W3.Sun.deg / 2) * v.perDeg); g.save(); if (!cov.total) { g.beginPath(); g.arc(sun.x, sun.y, rs + 0.6, 0, 7); g.clip(); } g.fillStyle = rgb(c.map((x) => x * dk)); g.beginPath(); g.arc(sun.x + (p.x - sun.x) * k, sun.y + (p.y - sun.y) * k, px * k, 0, 7); g.fill(); g.restore(); continue; }
        const shown = n === 'Moon' || b.mag < dim + 0.3 || (R && day < 0.5); if (!shown) continue;
        const least = n === 'Moon' ? 9 : 0, s = Math.max(px, least), pr = { Venus: 5.2, Jupiter: 4.4, Mars: 3.6, Saturn: 3.4, Mercury: 3, Uranus: 1.3, Neptune: 1.1 }[n] * grow * (n === 'Mars' ? clamp(1.2 - 0.12 * b.mag, 0.7, 1.5) : 1);
        if (s >= 5 || (n === 'Moon')) { const big2 = globe(n, Math.min(230, s * (q.sharp || 1.6)), q.ms, q.place, b, n === 'Moon' && day > 0.25, W3), w = s * big2.wide; if (n === 'Moon' && day < 0.5) { const h = s * 3.2; g.globalAlpha = 0.28 * 0.5 * (1 - dot(b.v, W3.Sun.v)); g.drawImage(glow([210, 220, 245], 'moon'), p.x - h, p.y - h, 2 * h, 2 * h); g.globalAlpha = 1; } g.save(); g.translate(p.x, p.y); g.rotate(tilt(b.v)); g.imageSmoothingEnabled = true; g.drawImage(big2.sprite, -w, -w, 2 * w, 2 * w); g.restore(); }
        else { const c = { Venus: [255, 252, 232], Jupiter: [255, 240, 214], Mars: [255, 168, 112], Saturn: [255, 230, 178], Mercury: [236, 224, 206], Uranus: [190, 236, 240], Neptune: [150, 184, 255] }[n], h = pr * 4.6; if (b.mag < 3) { g.globalAlpha = 0.6; g.drawImage(glow(c, n), p.x - h, p.y - h, 2 * h, 2 * h); g.globalAlpha = 1; } g.fillStyle = rgb(c); g.beginPath(); g.arc(p.x, p.y, pr, 0, 7); g.fill(); }
        if (n === 'Jupiter' && S.deg < 3) for (const m of K.jupiterMoons(q.ms, q.place)) { if (m.behind) continue; const mp = put(m.v); if (!inView(mp, 5)) continue; g.fillStyle = '#fff4dc'; g.beginPath(); g.arc(mp.x, mp.y, 2.3, 0, 7); g.fill(); names.push({ x: mp.x, y: mp.y, r: 2, s: { name: m.name }, first: 1, small: true }); }
        hits.push({ x: p.x, y: p.y, r: Math.max(24, px), pull: 9, target: n === 'Moon' && moonShade(q.ms) ? K.targets.get('moon-eclipse') : t }); bodies.push({ n, p, px: Math.max(s, pr), t, mag: b.mag });
      }

      /* what a tour draws on the sky */
      if (q.draw === 'south') { const a = K.byName.get('Gacrux').v, b = K.byName.get('Acrux').v, pole = K.pole({ lat: -1 }), pa = put(a), pp = put(pole), g0 = toAltAz(mul(F, pole)), ft = v.put(M().fromAltAz(0, g0.az)); g.setLineDash([7, 6]); line(rgb(GOLD, 0.95), 1.8); g.beginPath(); const L = M().apart(a, b), ax = unit(cross(a, b)); for (let i = 0; i <= 22; i++) { const w = (L * 5.5 * i * D2R) / 22, x = cross(ax, a), p = put(a.map((c, k) => c * Math.cos(w) + x[k] * Math.sin(w))); if (i) g.lineTo(p.x, p.y); else g.moveTo(p.x, p.y); } g.stroke(); g.beginPath(); for (let i = 0; i <= 12; i++) { const p = v.put(M().fromAltAz(g0.alt * (1 - i / 12), g0.az)); if (i) g.lineTo(p.x, p.y); else g.moveTo(p.x, p.y); } g.stroke(); g.setLineDash([]); g.beginPath(); g.arc(pp.x, pp.y, 5, 0, 7); g.stroke(); if (ft.z > 0) label(ft.x, ft.y - 12, W.compass[4], { caps: true, size: 20, col: GOLD, mid: true, force: true }); if (pa.z > 0) label(pp.x + 12, pp.y, W.pole, { col: GOLD, italic: true, force: true }); }
      if (q.draw === 'canoe') { const at = (n) => put(K.byName.get(n).v), bow = at('Betelgeuse'), stern = at('Rigel'), s1 = at('Saiph'), b1 = at('Bellatrix'); line(rgb(GOLD, 0.95), 2); for (const c of [s1, b1]) { g.beginPath(); g.moveTo(bow.x, bow.y); g.quadraticCurveTo(mix(c.x, (bow.x + stern.x) / 2, -0.1), mix(c.y, (bow.y + stern.y) / 2, -0.1), stern.x, stern.y); g.stroke(); } for (const n of ['Alnitak', 'Alnilam', 'Mintaka']) { const p = at(n); g.beginPath(); g.arc(p.x, p.y, 8, 0, 7); g.stroke(); } }
      if (T && T.kind === 'figure') { const f = K.figures[T.figure], pts = f.at.map(put); if (pts.every((p) => p.z > -0.3)) { g.beginPath(); pts.forEach((p, i) => { const n = pts[(i + 1) % pts.length], m = { x: (p.x + n.x) / 2, y: (p.y + n.y) / 2 }; if (!i) { const l = pts[pts.length - 1]; g.moveTo((l.x + p.x) / 2, (l.y + p.y) / 2); } g.quadraticCurveTo(p.x, p.y, m.x, m.y); }); g.closePath(); g.fillStyle = 'rgba(2,3,10,.5)'; g.fill(); line(rgb(GOLD, 0.85), 1.6); g.stroke(); for (const l of f.legs) { g.beginPath(); l.map(put).forEach((p, i) => (i ? g.lineTo(p.x, p.y) : g.moveTo(p.x, p.y))); line('rgba(2,3,10,.55)', 9); g.stroke(); line(rgb(GOLD, 0.7), 1.4); g.stroke(); } const m = put(K.whereOf(T)); label(m.x, m.y + 60, f.name.toUpperCase(), { caps: true, size: 16, col: GOLD, mid: true, force: true, space: 3 }); } }

      /* the ground, and the way each part of it lies */
      if (!q.bare) {
        g.beginPath(); g.rect(-9, -9, q.W + 18, q.H + 18); for (let az = 0; az <= 360; az += S.deg > 20 ? 1.5 : 3) { const p = v.put(M().fromAltAz(S.deg > 12 ? hill(az) : 0, az)), x = clamp(p.x, -4e4, 4e4), y = clamp(p.y, -4e4, 4e4); if (az) g.lineTo(x, y); else g.moveTo(x, y); } g.closePath();
        g.fillStyle = rgb([mix(7, 46, day), mix(12, 66, day), mix(14, 44, day)]); g.fill('evenodd');
        if (S.deg > 14) for (let i = 0; i < 8; i++) { const p = v.put(M().fromAltAz(-2.4, i * 45)); if (inView(p, -8) && p.z > 0.2) label(p.x, p.y, W.compass[i], { caps: true, size: i % 2 ? 13 : 17, col: i % 2 ? [180, 160, 116] : GOLD, mid: true, force: true }); }
      }

      /* names, the brightest first, each kept off the last */
      function label(x, y, s, k = {}) {
        const size = (k.size || 15) * Math.sqrt(wall); g.font = `${k.italic ? 'italic ' : ''}${k.caps ? 500 : 700} ${size}px ${k.caps ? CAPS : FACE}`; if ('letterSpacing' in g) g.letterSpacing = `${k.space || 0}px`; const w = g.measureText(s).width, b = [k.mid ? x - w / 2 : x, y - size * 0.62, w, size * 1.2];
        if (!k.force && boxes.some((c) => b[0] < c[0] + c[2] && b[0] + b[2] > c[0] && b[1] < c[1] + c[3] && b[1] + b[3] > c[1])) { if ('letterSpacing' in g) g.letterSpacing = '0px'; return false; } boxes.push(b);
        g.textBaseline = 'middle'; g.lineJoin = 'round'; line(day > 0.4 ? 'rgba(20,40,70,.55)' : 'rgba(6,9,26,.8)', 3); g.strokeText(s, b[0], y); g.fillStyle = rgb(k.col || [238, 240, 250], k.a || 1); g.fillText(s, b[0], y); if ('letterSpacing' in g) g.letterSpacing = '0px'; return true;
      }
      const beside = (x, y, r, s, k) => label(x + r + 7, y, s, k) || label(x - r - 7 - (g.font = `700 ${15 * Math.sqrt(wall)}px ${FACE}`, g.measureText(s).width), y, s, k) || label(x, y + r + 14, s, { ...k, mid: true });
      if (q.names || R) {
        for (const b of bodies) if (b.n !== 'Sun' && !(R && b.px > 40)) beside(b.p.x, b.p.y, b.px, b.t ? b.t.name.replace(/^The /, '') : b.n, { col: [255, 226, 160] });
        names.sort((a, b) => a.first - b.first); for (const n of names) if ((q.names || n.small) && !names.some((m) => m !== n && m.first < n.first && Math.hypot(m.x - n.x, m.y - n.y) < 6) && !/^Becklin/.test(n.s.name)) beside(n.x, n.y, n.r, n.s.name === 'Rigil Kentaurus' ? 'Alpha Centauri' : n.s.name, { size: n.small ? 13 : 15 });
        if (q.names) { for (const { t, p, px } of deepOn) if (day < 0.3 && (S.deg < 60 || t === T || t.size > 200) && (px < 150) && dim > 4) beside(p.x, p.y, Math.min(px / 2, 40), t.name.replace(/^The /, ''), { italic: true, size: 14, col: PINK }); conNames.sort((a, b) => (b.mine ? 9 : 0) - (a.mine ? 9 : 0) || a.c.rank - b.c.rank); for (const n of conNames) label(n.p.x, n.p.y + (n.mine && Math.hypot(n.p.x - v.cx, n.p.y - v.cy) < 60 ? v.cy + 52 - n.p.y : 0), (K.conOf.get(n.c.id).short || n.c.latin).toUpperCase(), { caps: true, size: n.mine ? 15 : 12.5, space: 3, mid: true, col: n.mine ? [244, 214, 140] : [196, 176, 130], a: 0.9 * gone }); }
      }
      for (const { t, p, px } of deepOn) hits.push({ x: p.x, y: p.y, r: Math.max(18, px / 2), pull: 3, target: t }); for (const n of conNames) hits.push({ x: n.p.x, y: n.p.y, r: 30, pull: -2, con: n.c });
      if (!q.bare && !R) dome(g, q, v); g.restore();
      if (R) rim(g, q, R); else if (!q.bare) aim(g, v);
      return { hits, light: day, cover: cov, view: v };
    }
    let shadeAt = [0, false]; const moonShade = (ms) => { if (Math.abs(ms - shadeAt[0]) > 20000) { const s = K.shadow(ms); shadeAt = [ms, s.ahead && Math.hypot(...s.off) < s.dark + 1500]; } return shadeAt[1]; };

    /* the ring in the middle, the rim of an eyepiece, and the two sides of the slit */
    function aim(g, v) { g.strokeStyle = 'rgba(230,184,96,.95)'; g.lineWidth = 2; g.beginPath(); g.arc(v.cx, v.cy, 26, 0, 7); g.stroke(); g.beginPath(); for (const [x, y] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { g.moveTo(v.cx + x * 26, v.cy + y * 26); g.lineTo(v.cx + x * 34, v.cy + y * 34); } g.stroke(); }
    function rim(g, q, R) { g.save(); g.beginPath(); g.rect(0, 0, q.W, q.H); g.moveTo(R.x + R.r, R.y); g.arc(R.x, R.y, R.r, 0, 6.2832, true); g.fillStyle = '#07080b'; g.fill('evenodd'); g.lineWidth = 12; const c = g.createLinearGradient(R.x - R.r, R.y - R.r, R.x + R.r, R.y + R.r); c.addColorStop(0, '#f3dca0'); c.addColorStop(0.45, '#c89a4c'); c.addColorStop(1, '#6f4a1a'); g.strokeStyle = c; g.beginPath(); g.arc(R.x, R.y, R.r + 5, 0, 7); g.stroke(); const s = g.createRadialGradient(R.x, R.y, R.r * 0.86, R.x, R.y, R.r); s.addColorStop(0, 'rgba(0,0,0,0)'); s.addColorStop(1, 'rgba(0,0,0,.6)'); g.fillStyle = s; g.beginPath(); g.arc(R.x, R.y, R.r, 0, 7); g.fill(); g.restore(); }
    function dome(g, q, v) {
      const off = M().near(q.scope.dome - q.scope.az) * Math.cos(Math.min(80, q.scope.alt) * D2R) * v.perDeg, wide = Math.max(8, q.W * 0.045), bow = 12;
      for (const s of [-1, 1]) { const x = s < 0 ? wide + off : q.W - wide + off, far = s < 0 ? -9 - q.W : q.W * 2 + 9; g.beginPath(); g.moveTo(far, -9); g.lineTo(x - s * bow, -9); g.quadraticCurveTo(x + s * bow * 0.9, q.H / 2, x - s * bow, q.H + 9); g.lineTo(far, q.H + 9); g.closePath(); const c = g.createLinearGradient(x, 0, x + s * Math.max(60, wide), 0); c.addColorStop(0, '#2f5a48'); c.addColorStop(0.25, '#234537'); c.addColorStop(1, '#14291f'); g.fillStyle = c; g.fill(); g.strokeStyle = '#6fa08a'; g.lineWidth = 2; g.stroke(); }
    }
    /** What a press at (x, y) means: the nearest thing worth telling, from the last drawing's hits. */
    function pick(hits, x, y) { let best = null, bs = 1e9; for (const h of hits) { const d = Math.hypot(h.x - x, h.y - y); if (d > Math.max(h.r, 18) + 8) continue; const s = d - h.pull * 4 + (h.star && !h.star.name && !h.star.bayer ? 14 : 0); if (s < bs) { bs = s; best = h; } } return best; }

    /** A round sketch of a find for the logbook, as it looked when it was found. */
    function sketch(t, size, ms, place) {
      const c = make(size, size), g = c.getContext('2d'), v = K.whereOf(t, ms, place), F = K.frame(ms, place), h = toAltAz(mul(F, v));
      const deg = field(t, ms, place) * 1.05; paint(g, { W: size, H: size, cy: size / 2, scope: { alt: h.alt, az: h.az, dome: h.az, deg }, M: F, ms, place, names: false, chosen: t, bare: true, round: null, sharp: 2 }); return c;
    }
    /** How many degrees across to look at a thing. */
    function field(t, ms, place) {
      if (t.kind === 'constellation') return 40; if (t.kind === 'figure') return t.span || 70; if (t.kind === 'star') return 7; if (t.kind === 'deep') return clamp(((t.size || 10) / 60) * 1.7, 0.2, 40);
      if (t.kind === 'sun-eclipse') return 1.9; if (t.kind === 'moon' || t.kind === 'moon-eclipse') return 0.98; const b = K.body(t.body, ms, place); return b.deg * (t.body === 'Saturn' ? 4.1 : 2.9);
    }
    return { paint, pick, sketch, field, addFaint, get faint() { return !!faint; } };
  }
  global.SkyDraw = { create, tint };
})(typeof window !== 'undefined' ? window : globalThis);
