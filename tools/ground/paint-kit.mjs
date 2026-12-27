/*
 * The kit tools/ground/make-surfaces.mjs builds a ground surface with: one square of ground, seen from
 * straight above, that repeats without a seam. Everything is laid at its true size in metres with a height
 * of its own, and what stands higher covers what lies lower, so a blade crosses a stone the way it would.
 */
export function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
export const lerp = (a, b, t) => a + (b - a) * t;
export const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
export const smooth = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
export const lin = (c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
export const srgb = (c) => (c <= 0.0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - 0.055);
/** '#rrggbb' as linear light. */
export const ink = (h) => [1, 3, 5].map((i) => lin(parseInt(h.slice(i, i + 2), 16) / 255));
export const mix = (a, b, t) => [lerp(a[0], b[0], t), lerp(a[1], b[1], t), lerp(a[2], b[2], t)];
export const scale = (a, k) => [a[0] * k, a[1] * k, a[2] * k];

/** Noise that repeats every `per` cells: value noise and its fractal sum, both 0..1. */
export function noise(seed) {
  const R = rng(seed), P = new Float32Array(65536); for (let i = 0; i < 65536; i++) P[i] = R();
  const at = (x, y, per) => P[((((x % per) + per) % per) * 251 + (((y % per) + per) % per) * 8191 + per * 77) & 65535];
  const one = (u, v, per) => { const x = u * per, y = v * per, xi = Math.floor(x), yi = Math.floor(y), fx = x - xi, fy = y - yi, a = fx * fx * fx * (fx * (fx * 6 - 15) + 10), b = fy * fy * fy * (fy * (fy * 6 - 15) + 10); return lerp(lerp(at(xi, yi, per), at(xi + 1, yi, per), a), lerp(at(xi, yi + 1, per), at(xi + 1, yi + 1, per), a), b); };
  const fbm = (u, v, per, oct = 5, gain = 0.5) => { let s = 0, w = 0, k = 1; for (let i = 0; i < oct; i++) { s += one(u + i * 0.137, v + i * 0.291, per) * k; w += k; k *= gain; per *= 2; } return s / w; };
  /** Cells round scattered points: [distance to the nearest, to the next, the nearest's own number]. */
  const cells = (u, v, per, jitter = 0.9) => { const x = u * per, y = v * per, xi = Math.floor(x), yi = Math.floor(y); let a = 9, b = 9, id = 0; for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) { const cx = xi + i, cy = yi + j, px = cx + 0.5 + (at(cx, cy, per) - 0.5) * jitter, py = cy + 0.5 + (P[((((cx % per) + per) % per) * 613 + (((cy % per) + per) % per) * 4099 + per * 31 + 17) & 65535] - 0.5) * jitter, d = Math.hypot(px - x, py - y); if (d < a) { b = a; a = d; id = P[((((cx % per) + per) % per) * 97 + (((cy % per) + per) % per) * 2039 + 5) & 65535]; } else if (d < b) b = d; } return [a, b, id]; };
  return { one, fbm, cells };
}

export class Tile {
  constructor(metres, px, seed) { this.m = metres; this.n = px; this.k = px / metres; this.r = rng(seed); this.noise = noise(seed + 1); this.c = new Float32Array(px * px * 3); this.h = new Float32Array(px * px).fill(-1); }
  /** Lay the ground itself: f(u, v) gives [height in metres, colour]. */
  base(f) { const n = this.n; for (let y = 0, i = 0; y < n; y++) for (let x = 0; x < n; x++, i++) { const [h, c] = f((x + 0.5) / n, (y + 0.5) / n); this.h[i] = h; this.c[i * 3] = c[0]; this.c[i * 3 + 1] = c[1]; this.c[i * 3 + 2] = c[2]; } return this; }
  heightAt(x, y) { const n = this.n, i = ((Math.floor(x * this.k) % n) + n) % n, j = ((Math.floor(y * this.k) % n) + n) % n; return this.h[j * n + i]; }
  put(i, j, h, r, g, b) { const n = this.n; i = ((i % n) + n) % n; j = ((j % n) + n) % n; const o = j * n + i; if (h <= this.h[o]) return; this.h[o] = h; this.c[o * 3] = r; this.c[o * 3 + 1] = g; this.c[o * 3 + 2] = b; }
  /** One blade of grass: a bent ribbon from its root, tapering to a point. All metres. o: { x, y, dir, len, wide, bend, rise, root, tip, fold } */
  blade(o) {
    const { k } = this, z0 = this.heightAt(o.x, o.y) * 0.6, steps = Math.max(4, Math.ceil(o.len * k * 1.6)); let x = o.x * k, y = o.y * k, dir = o.dir; const st = (o.len * k) / steps;
    for (let s = 0; s <= steps; s++) {
      const t = s / steps, half = Math.max(0.35, (o.wide * k * 0.5) * (t < 0.15 ? 0.7 + t * 2 : 1) * (1 - t ** 2.2)), nx = -Math.sin(dir), ny = Math.cos(dir), z = z0 + o.rise * Math.sin(Math.min(1, t * 1.15) * 2.2) * (1.05 - t * 0.35), c = mix(o.root, o.tip, t ** 0.8), w = Math.ceil(half);
      for (let q = -w; q <= w; q++) { const e = q / Math.max(half, 0.5); if (Math.abs(e) > 1) continue; const f = 1 + (o.fold || 0.22) * e - (Math.abs(e) < 0.25 ? 0.1 : 0); this.put(Math.round(x + nx * q), Math.round(y + ny * q), z - Math.abs(e) * 0.001, c[0] * f, c[1] * f, c[2] * f); }
      x += Math.cos(dir) * st; y += Math.sin(dir) * st; dir += (o.bend / steps);
    }
  }
  /** A fallen leaf, curled a little, with its ribs. o: { x, y, dir, len, wide, colour, vein, curl, lift, lobes, holes } */
  leaf(o) {
    const { k } = this, L = o.len * k, B = o.wide * k, R = Math.ceil(Math.max(L, B) * 0.62), cs = Math.cos(o.dir), sn = Math.sin(o.dir), cx = o.x * k, cy = o.y * k, z0 = this.heightAt(o.x, o.y), tiltX = (this.r() - 0.5) * 0.35, tiltY = (this.r() - 0.5) * 0.35, sp = this.r() * 50;
    for (let j = -R; j <= R; j++) for (let i = -R; i <= R; i++) {
      const u = (i * cs + j * sn) / L + 0.5, v = (-i * sn + j * cs) / B; if (u < -0.12 || u > 1) continue;
      let half = u < 0 ? 0.02 : 0.5 * Math.sin(Math.PI * u ** (o.belly || 0.8)) ** 0.75; if (o.lobes && u >= 0) half *= 0.62 + 0.38 * Math.abs(Math.cos(u * Math.PI * o.lobes));
      if (Math.abs(v) > half) continue; const e = Math.abs(v) / Math.max(half, 0.02), rib = Math.abs(v) < 0.025 ? 1 : 0, side = Math.abs(((u - Math.abs(v) * 0.9) * 7 + 9) % 1 - 0.5) > 0.42 ? 1 : 0;
      const z = z0 + 0.002 + o.lift * (0.3 + o.curl * e * e + Math.sin(u * 3 + sp) * 0.3) + (i * tiltX + j * tiltY) / k * 0.5, mott = 0.82 + 0.3 * this.noise.one(u * 0.4 + sp, v * 0.3 + sp, 40), f = mott * (rib ? 1.25 : side ? 0.86 : 1) * (1 - 0.18 * e * e) * (v > 0 ? 1.07 : 0.93);
      this.put(Math.round(cx + i), Math.round(cy + j), z, o.colour[0] * f, o.colour[1] * f, o.colour[2] * f);
    }
  }
  /** A stone sunk in the ground. o: { x, y, r, flat, turn, stretch, colour, sink, rough, angular } */
  stone(o) {
    const { k } = this, R = Math.ceil(o.r * k * 1.35 * (o.stretch || 1)), cs = Math.cos(o.turn), sn = Math.sin(o.turn), z0 = this.heightAt(o.x, o.y), sp = this.r(), cx = o.x * k, cy = o.y * k, ks = 5 + Math.floor(this.r() * 3), ph = this.r() * 6, faces = [0, 1, 2, 3, 4, 5].map(() => { const a = this.r() * 6.283, t = 0.35 + this.r() * 0.6; return [Math.cos(a) * t, Math.sin(a) * t, 0.72 + this.r() * 0.3]; });
    for (let j = -R; j <= R; j++) for (let i = -R; i <= R; i++) {
      const u = (i * cs + j * sn) / (o.r * k * (o.stretch || 1)), v = (-i * sn + j * cs) / (o.r * k), a = Math.atan2(v, u), edge = 1 + 0.1 * Math.sin(a * 2 + ph) + 0.07 * Math.sin(a * ks + ph * 2) * (o.angular ? 1.5 : 0.7), d = Math.hypot(u, v) / edge; if (d >= 1) continue;
      let up = Math.sqrt(1 - d * d); if (o.angular) { let f = 9; for (const q of faces) f = Math.min(f, q[2] - q[0] * u - q[1] * v); up = Math.min(up ** 0.6, Math.max(0, f)); }
      const g = this.noise.one(i / k * 0.7 + sp, j / k * 0.7 + sp, 97), g2 = this.noise.one(i / k * 3 + sp, j / k * 3, 211), z = z0 - (o.sink || 0) * o.r + up * o.r * (o.flat || 0.55) + (g2 - 0.5) * 0.0015 * (o.rough || 1), f = (0.8 + 0.3 * g + 0.16 * (g2 - 0.5)) * (0.72 + 0.28 * smooth(0, 0.5, up));
      this.put(Math.round(cx + i), Math.round(cy + j), z, o.colour[0] * f, o.colour[1] * f, o.colour[2] * f);
    }
  }
  /** A twig: a crooked round stick. o: { x, y, dir, len, wide, colour, forks } */
  twig(o) {
    const { k, r } = this; let x = o.x * k, y = o.y * k, dir = o.dir; const n = Math.ceil(o.len * k), z0 = this.heightAt(o.x, o.y) + o.wide * 0.4; let kink = 0;
    for (let s = 0; s < n; s++) {
      if (r() < 3 / n) kink = (r() - 0.5) * 1.1; dir += kink / 12; kink *= 0.88; const half = Math.max(0.5, o.wide * k * 0.5 * (1 - 0.6 * s / n)), nx = -Math.sin(dir), ny = Math.cos(dir), w = Math.ceil(half), bark = 0.85 + 0.3 * r();
      for (let q = -w; q <= w; q++) { const e = q / half; if (Math.abs(e) > 1) continue; const f = bark * (0.75 + 0.35 * Math.sqrt(1 - e * e)); this.put(Math.round(x + nx * q), Math.round(y + ny * q), z0 + Math.sqrt(1 - e * e) * o.wide * 0.5, o.colour[0] * f, o.colour[1] * f, o.colour[2] * f); }
      if (o.forks && r() < (o.forks * 1.2) / n) this.twig({ x: x / k, y: y / k, dir: dir + (r() < 0.5 ? -1 : 1) * (0.5 + r() * 0.5), len: o.len * (1 - s / n) * 0.6, wide: o.wide * 0.6, colour: o.colour, forks: 0 });
      x += Math.cos(dir); y += Math.sin(dir);
    }
  }
  /** Stand n things about, keep(u, v) saying how likely each place is to take one. */
  scatter(n, f, keep) { for (let i = 0; i < n; i++) { const u = this.r(), v = this.r(); if (keep && this.r() > keep(u, v)) continue; f(u * this.m, v * this.m, u, v); } return this; }
  pick(list) { return list[Math.floor(this.r() * list.length) % list.length]; }

  /** A repeating blur of the height, r pixels. */
  blur(a, r) { const n = this.n, t = new Float32Array(n * n), o = new Float32Array(n * n), w = 2 * r + 1; for (let y = 0; y < n; y++) { let s = 0; for (let x = -r; x <= r; x++) s += a[y * n + ((x + n) % n)]; for (let x = 0; x < n; x++) { t[y * n + x] = s / w; s += a[y * n + ((x + r + 1) % n)] - a[y * n + ((x - r + n) % n)]; } } for (let x = 0; x < n; x++) { let s = 0; for (let y = -r; y <= r; y++) s += t[((y + n) % n) * n + x]; for (let y = 0; y < n; y++) { o[y * n + x] = s / w; s += t[((y + r + 1) % n) * n + x] - t[((y - r + n) % n) * n + x]; } } return o; }
  /** The shade things throw into the hollows between them, at three sizes: `s` how deep, in metres, is half dark. */
  hollow(s, strength) { const o = new Float32Array(this.n * this.n).fill(1); for (const [rm, w] of [[0.006, 0.35], [0.02, 0.4], [0.06, 0.25]]) { const b = this.blur(this.blur(this.h, Math.max(1, Math.round(rm * this.k))), Math.max(1, Math.round(rm * this.k))); for (let i = 0; i < o.length; i++) { const d = b[i] - this.h[i]; o[i] -= strength * w * (d > 0 ? d / (d + s) : (d / (s - d)) * 0.45); } } for (let i = 0; i < o.length; i++) for (let c = 0; c < 3; c++) this.c[i * 3 + c] *= Math.max(0.12, o[i]); return this; }
  /** Half the size, averaged. */
  half() { const n = this.n / 2, c = new Float32Array(n * n * 3), h = new Float32Array(n * n); for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) { const o = y * n + x, q = [2 * y * this.n + 2 * x, 2 * y * this.n + 2 * x + 1, (2 * y + 1) * this.n + 2 * x, (2 * y + 1) * this.n + 2 * x + 1]; for (const i of q) { h[o] += this.h[i] / 4; for (let k = 0; k < 3; k++) c[o * 3 + k] += this.c[i * 3 + k] / 4; } } const t = Object.create(Tile.prototype); return Object.assign(t, this, { n, k: n / this.m, c, h }); }
  mean() { const s = [0, 0, 0]; for (let i = 0; i < this.c.length; i++) s[i % 3] += this.c[i]; return s.map((v) => v / (this.n * this.n)); }
}
