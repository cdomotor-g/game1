/*
 * game1 surfaces - the texture on a building's material, drawn in the page.
 *
 * NOTHING IS DOWNLOADED. Each material's surface (data/components.json
 * buildingModel.surfaces) is drawn here, as the world loads, into a small
 * square that repeats with no seam: brick courses, dressed stone, boards with
 * their grain, plaster, thatch, roof tiles, slates, earth, leaves, sheet iron,
 * water and cloth. It is drawn the way the plates are drawn - a soot pen line
 * on every joint, a thin wash that blooms and pools, and hatching where the
 * surface turns dark - so a building reads as one of the house's drawings
 * stood up, not as a photograph.
 *
 * Two pictures come out of one drawing: the COLOUR, and a HEIGHT the world lays
 * as relief, so mortar and the edge of a slate catch the sun. They cannot
 * disagree because they are the same function.
 *
 * ONE COPY. docs/js/world.js and docs/models/proof.html use it in the page;
 * tools/check-world.mjs runs it under node to check that every material's
 * texture, seen from far enough off that it is one colour, is still its own
 * wash. No DOM, no three.js: arrays in, arrays out.
 *
 * Every pattern works in the repeat's own coordinates (u, v in [0, 1), v up a
 * wall or up a roof's slope) and returns [shade, ink, height, alt]: shade
 * multiplies the wash, ink is how much soot pen line lies on it, height is the
 * relief, alt is how much of the pattern's second colour shows (mortar, rust).
 */
(function (global) {
  'use strict';

  /* ---------------------------------------------------------------- noise */

  /** An integer hash to [0, 1): the same on every machine, no Math.sin. */
  function ih(a, b, c) {
    let h = (Math.imul(a | 0, 374761393) + Math.imul(b | 0, 668265263) + Math.imul(c | 0, 1442695041)) | 0;
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    h ^= h >>> 16;
    return (h >>> 0) / 4294967296;
  }
  const mod = (a, n) => ((a % n) + n) % n;
  const smooth = (t) => t * t * (3 - 2 * t);
  const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
  const step = (a, b, x) => smooth(clamp((x - a) / (b - a), 0, 1));

  /** Value noise that repeats every pu cells across and pv up, so it tiles with the square. */
  function vnoise(u, v, pu, pv, s) {
    const x = u * pu, y = v * pv, xi = Math.floor(x), yi = Math.floor(y), fx = smooth(x - xi), fy = smooth(y - yi);
    const a = ih(mod(xi, pu), mod(yi, pv), s), b = ih(mod(xi + 1, pu), mod(yi, pv), s);
    const c = ih(mod(xi, pu), mod(yi + 1, pv), s), d = ih(mod(xi + 1, pu), mod(yi + 1, pv), s);
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
  }
  /** Noise in octaves, each twice as fine: a wash's blooms. */
  function fbm(u, v, p, s, oct) {
    let sum = 0, amp = 0.5, tot = 0;
    for (let k = 0; k < (oct || 3); k++) { sum += amp * vnoise(u, v, p << k, p << k, s + k * 17); tot += amp; amp *= 0.5; }
    return sum / tot;
  }
  /** Cells round scattered points, repeating every p: [nearest, second, cell id]. Clods, leaves, cracks. */
  function worley(u, v, p, s) {
    const x = u * p, y = v * p, xi = Math.floor(x), yi = Math.floor(y);
    let d1 = 9, d2 = 9, id = 0;
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
      const cx = mod(xi + i, p), cy = mod(yi + j, p);
      const px = xi + i + ih(cx, cy, s), py = yi + j + ih(cx, cy, s + 1);
      const d = Math.hypot(px - x, py - y);
      if (d < d1) { d2 = d1; d1 = d; id = cy * p + cx; } else if (d < d2) d2 = d;
    }
    return [d1, d2, id];
  }
  /** A pen line `w` texels wide, antialiased, at `d` texels from it. */
  const pen = (d, w) => clamp(1 - (d - w * 0.5), 0, 1);
  /** How many of something fit the repeat: a whole number, so it tiles. */
  const fit = (tileM, size, even) => { let n = Math.max(1, Math.round(tileM / size)); if (even && n % 2) n += 1; return n; };

  /* ---------------------------------------------------------------- patterns */

  /**
   * Each pattern is set up once for a size (`px` texels across a `tileM`
   * repeat) and returns the function a texel is drawn by. `alt` is its second
   * colour, which a texel shows in proportion to the fourth number it returns.
   */
  const MORTAR = '#D9CBAF', RUST = '#8A4A2A', FOAM = '#EDE4D1';
  const PATTERNS = {
    /* Courses of brick in running bond, laid in a pale mortar and outlined in pen. */
    brick(spec, px) {
      const T = spec.tileM, rows = fit(T, spec.course, true), cols = fit(T, spec.length), gap = Math.max(1, (0.01 / T) * px);
      return {
        alt: MORTAR,
        at(u, v) {
          const y = v * rows, r = Math.floor(y), fy = y - r, x = u * cols + (r % 2) * 0.5, c = mod(Math.floor(x), cols), fx = x - Math.floor(x);
          const d = Math.min(Math.min(fx, 1 - fx) * (px / cols), Math.min(fy, 1 - fy) * (px / rows));
          const inGap = d < gap / 2, face = 0.8 + 0.32 * ih(c, r, 1) + 0.12 * (vnoise(u, v, cols * 3, rows * 2, 5) - 0.5);
          return [inGap ? 0.95 : face, pen(Math.abs(d - gap / 2), 0.9) * 0.45, step(gap / 2, gap / 2 + 1.5, d) * (0.9 + 0.1 * vnoise(u, v, 64, 64, 2)), inGap ? 0.75 : 0];
        }
      };
    },
    /* Dressed stone: courses of blocks of uneven length, each a little different, pillowed at the edges. */
    ashlar(spec, px) {
      const T = spec.tileM, rows = fit(T, spec.course), n = fit(T, spec.length), gap = Math.max(1, (0.014 / T) * px), bevel = (0.05 / T) * px;
      const cuts = Array.from({ length: rows }, (_, r) => { const c = Array.from({ length: n }, (_, i) => (i + 0.5 * (ih(r, i, 7) - 0.5)) / n); c.push(1 + c[0]); return { c, shift: ih(r, 0, 9) }; });
      return {
        alt: MORTAR,
        at(u, v) {
          const y = v * rows, r = Math.floor(y) % rows, fy = y - Math.floor(y), row = cuts[r];
          let x = u - row.shift; x -= Math.floor(x); if (x < row.c[0]) x += 1;
          let i = Math.min(n - 1, Math.floor(x * n)); while (i > 0 && x < row.c[i]) i--; while (i < n - 1 && x >= row.c[i + 1]) i++;
          const d = Math.min(Math.min(x - row.c[i], row.c[i + 1] - x) * px, Math.min(fy, 1 - fy) * (px / rows));
          const inGap = d < gap / 2, face = 0.82 + 0.26 * ih(i, r, 3) + 0.2 * (fbm(u, v, 6, 11, 3) - 0.5) - 0.12 * (vnoise(u, v, 96, 96, 4) > 0.82 ? 1 : 0);
          return [inGap ? 0.9 : face, pen(Math.abs(d - gap / 2), 1.1) * 0.55, step(gap / 2, gap / 2 + bevel, d) * (0.85 + 0.15 * fbm(u, v, 12, 21, 2)), inGap ? 0.5 : 0];
        }
      };
    },
    /* Boards side by side, butt-jointed at random, with a grain that wanders and the odd knot. */
    planks(spec, px) {
      const T = spec.tileM, cols = fit(T, spec.course), m = fit(T, spec.length), rings = 7;
      return {
        alt: null,
        at(u, v) {
          const x = u * cols, c = mod(Math.floor(x), cols), fx = x - Math.floor(x), o = ih(c, 0, 3);
          const y = v * m + o, seg = Math.floor(y), fy = y - seg;
          const edge = Math.min(Math.min(fx, 1 - fx) * (px / cols), Math.min(fy, 1 - fy) * (px / m));
          const g = fx * rings + 0.9 * (fbm(u, v, cols * 2, 40 + c, 2) - 0.5) * 2 + 0.35 * Math.sin((fy + o) * Math.PI * 2);
          const gd = Math.min(g - Math.floor(g), 1 - (g - Math.floor(g))) * (px / cols / rings);
          let knot = 0;
          if (ih(c, seg, 5) > 0.8) { const kx = 0.3 + 0.4 * ih(c, seg, 6), ky = 0.2 + 0.6 * ih(c, seg, 8); const kd = Math.hypot((fx - kx) * (px / cols), (fy - ky) * (px / m) * 0.35); knot = kd < 2.5 ? 0.8 : pen(Math.abs(kd - 4), 0.8) * 0.4; }
          const shade = 0.82 + 0.28 * ih(c, seg, 1) + 0.06 * Math.sin(g * Math.PI * 2);
          return [shade, Math.max(pen(edge, 1.2) * 0.7, pen(gd, 0.7) * 0.22, knot), step(0, 2, edge) * (0.9 - 0.1 * pen(gd, 1)), 0];
        }
      };
    },
    /* Lime plaster: blooms of wash, a fine stipple, the odd hairline crack and a stain run down from the top. */
    plaster(spec, px) {
      const T = spec.tileM, p = Math.max(2, Math.round(T * 1.5));
      return {
        alt: null,
        at(u, v) {
          const [d1, d2, id] = worley(u, v, p, 31), crack = ih(id, 0, 33) > 0.72 && vnoise(u, v, p * 2, p * 2, 35) > 0.45;
          const shade = 1 + 0.12 * (fbm(u, v, 3, 41, 3) - 0.5) + 0.05 * (vnoise(u, v, 128, 128, 43) - 0.5) - 0.07 * vnoise(u, v, 24, 2, 45) * (1 - v);
          return [shade, crack ? pen((d2 - d1) * (px / p), 0.6) * 0.35 : 0, 0.75 + 0.25 * fbm(u, v, 32, 47, 2), 0];
        }
      };
    },
    /* Thatch: courses of straw laid butt-end down, each straw its own shade, the butts dark. */
    thatch(spec, px) {
      const T = spec.tileM, rows = fit(T, spec.course), strands = Math.max(16, Math.round(px / 2.5));
      return {
        alt: null,
        at(u, v) {
          const wob = 0.12 * (vnoise(u, v, 8, rows, 51) - 0.5), y = v * rows + wob, r = mod(Math.floor(y), rows), fy = y - Math.floor(y);
          const s = mod(Math.floor(u * strands + 2 * vnoise(u, v, 6, rows * 2, 53)), strands);
          const straw = 0.78 + 0.34 * ih(s, r, 55);
          const shade = straw * (0.62 + 0.38 * step(0, 0.45, fy)) * (1 + 0.1 * (fbm(u, v, 4, 57, 2) - 0.5));
          return [shade, pen(fy * (px / rows), 1.1) * 0.4 + (ih(s, r, 59) > 0.93 ? 0.2 : 0), 0.35 + 0.45 * fy + 0.2 * straw, 0];
        }
      };
    },
    /* Clay roof tiles: staggered courses, each tile's lower corners rounded, the course above throwing its shadow. */
    rooftile(spec, px) { return roofing(spec, px, { round: 0.1, shadow: 0.42, jitter: 0.3, gap: 0.008 }); },
    /* Slates: thin, square-cut, darker and more various than tiles, nailed in staggered courses. */
    slate(spec, px) { return roofing(spec, px, { round: 0, shadow: 0.3, jitter: 0.42, gap: 0.006 }); },
    /* Packed earth: clods and pebbles. */
    clods(spec, px) {
      const p = Math.max(4, Math.round(spec.tileM * 4));
      return {
        alt: null,
        at(u, v) {
          const [d1, d2, id] = worley(u, v, p, 61), pebble = vnoise(u, v, 80, 80, 63) > 0.8;
          return [0.78 + 0.3 * ih(id, 0, 65) - 0.25 * d1 + (pebble ? 0.18 : 0), pen((d2 - d1) * (px / p), 0.8) * 0.3, 1 - d1, 0];
        }
      };
    },
    /* Leaves in clumps, lit from above and to the left, outlined where they overlap. */
    leaves(spec, px) {
      const p = Math.max(4, Math.round(spec.tileM * 6));
      return {
        alt: null,
        at(u, v) {
          const [d1, , id] = worley(u, v, p, 71), [e1] = worley(u + 0.37, v + 0.11, p, 73);
          const near = Math.min(d1, e1), lit = 0.75 + 0.4 * ih(id, 0, 75) + 0.18 * (vnoise(u, v, p, p, 77) - 0.5) - 0.3 * near;
          return [lit, pen(Math.abs(near - 0.5) * (px / p), 0.8) * 0.35, 1 - near, 0];
        }
      };
    },
    /* Sheet iron: ribbed sheets, riveted at the seams, rusting where water sits. */
    sheet(spec, px) {
      const T = spec.tileM, rows = fit(T, spec.course), cols = fit(T, spec.length), ribs = fit(T, 0.08), rivets = fit(T, 0.15);
      return {
        alt: RUST,
        at(u, v) {
          const rib = 0.5 + 0.5 * Math.sin(u * ribs * Math.PI * 2), fy = v * rows - Math.floor(v * rows), fx = u * cols - Math.floor(u * cols);
          const seam = Math.min(Math.min(fy, 1 - fy) * (px / rows), Math.min(fx, 1 - fx) * (px / cols));
          const rx = u * rivets - Math.floor(u * rivets), rv = Math.hypot((rx - 0.5) * (px / rivets), Math.min(fy, 1 - fy) * (px / rows) - 2.5);
          const rust = step(0.55, 0.75, fbm(u, v, 4, 81, 3) * 0.7 + (1 - fy) * 0.3 * vnoise(u, v, 16, 4, 83));
          return [0.8 + 0.3 * rib, Math.max(pen(seam, 1) * 0.5, rv < 1.3 ? 0.6 : 0), 0.3 + 0.6 * rib - (seam < 1 ? 0.3 : 0), rust * 0.55];
        }
      };
    },
    /* Water: a wash with the light caught in broken lines across it. */
    ripples(spec, px) {
      const lines = fit(spec.tileM, 0.25);
      return {
        alt: FOAM,
        at(u, v) {
          const y = v * lines + 0.5 * (vnoise(u, v, 4, lines, 91) - 0.5) * 2, f = y - Math.floor(y);
          const glint = pen(Math.min(f, 1 - f) * (px / lines), 1) * (vnoise(u, v, 12, lines, 93) > 0.5 ? 1 : 0);
          return [0.9 + 0.2 * fbm(u, v, 3, 95, 2), 0, 0.5 + 0.5 * Math.sin(y * Math.PI * 2), glint * 0.55];
        }
      };
    },
    /* Woven cloth: over one, under one. */
    weave(spec, px) {
      const n = Math.max(8, Math.round(px / 6));
      return {
        alt: null,
        at(u, v) {
          const x = u * n, y = v * n, xi = Math.floor(x), yi = Math.floor(y), over = (xi + yi) % 2 === 0, f = over ? x - xi : y - yi;
          const roll = Math.sin(f * Math.PI);
          return [0.82 + 0.22 * roll + 0.08 * (ih(over ? yi : xi, 0, 97) - 0.5), (1 - roll) * 0.18, roll * (over ? 1 : 0.7), 0];
        }
      };
    }
  };

  /** Tiles and slates, which differ only in how round, how shadowed and how various. */
  function roofing(spec, px, o) {
    const T = spec.tileM, rows = fit(T, spec.course, true), cols = fit(T, spec.length), gap = Math.max(1, (o.gap / T) * px);
    return {
      alt: null,
      at(u, v) {
        const y = v * rows, r = Math.floor(y), fy = y - r, x = u * cols + (r % 2) * 0.5, c = mod(Math.floor(x), cols), fx = x - Math.floor(x);
        const curve = o.round * Math.pow(2 * fx - 1, 4);
        const below = fy < curve;
        const side = Math.min(fx, 1 - fx) * (px / cols), foot = (fy - curve) * (px / rows);
        const face = (1 - o.jitter / 2 + o.jitter * ih(c, r, 13)) * (1 - o.shadow * step(0.7, 1, fy)) * (1 + 0.12 * (fbm(u, v, 8, 15, 2) - 0.5));
        if (below) return [0.55, 0.25, 0.35, 0];
        return [face, Math.max(pen(foot, 1.3) * 0.7, side < gap / 2 + 1 ? pen(Math.abs(side - gap / 2), 0.9) * 0.55 : 0), side < gap / 2 ? 0.4 : 1 - 0.55 * fy, 0];
      }
    };
  }

  /* ---------------------------------------------------------------- drawing */

  const rgb = (hex) => { const h = String(hex || '#888888').replace('#', ''); return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255); };
  /* the wash is laid in linear light and stored as sRGB, the way the screen reads it back */
  const lin = (c) => (c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
  const srgb = (c) => (c <= 0.0031308 ? c * 12.92 : 1.055 * Math.pow(c, 1 / 2.4) - 0.055);

  /**
   * Draw one surface: `spec` its entry in buildingModel.surfaces, `wash` its
   * colour, `px` texels across. Returns { px, colour, height }, both RGBA bytes,
   * colour in sRGB. Row 0 is the bottom (v = 0) of the repeat.
   */
  function draw(spec, wash, px, opts) {
    const make = PATTERNS[spec.pattern];
    if (!make) throw new Error(`no such surface pattern: ${spec.pattern}`);
    const P = make(spec, px), soot = rgb((opts && opts.soot) || '#1A1714').map(lin), base = rgb(wash).map(lin), alt = P.alt ? rgb(P.alt).map(lin) : base;
    const lc = new Float32Array(px * px * 3), colour = new Uint8Array(px * px * 4), height = new Uint8Array(px * px * 4);
    const hatch = Math.max(8, Math.round(px / 5)), seed = (opts && opts.seed) || 0, mean = [0, 0, 0];
    for (let j = 0; j < px; j++) {
      const v = (j + 0.5) / px;
      for (let i = 0; i < px; i++) {
        const u = (i + 0.5) / px;
        let [shade, ink, h, a] = P.at(u, v);
        /* the wash blooms: thinner here, pooled there, the paper never quite even */
        shade *= 1 + 0.14 * (fbm(u, v, 3, 101 + seed, 3) - 0.5);
        /* and where it turns dark the pen hatches it, at 45 degrees, as on every plate */
        const t = (u + v) * hatch, dl = Math.min(t - Math.floor(t), 1 - (t - Math.floor(t))) * (px / hatch) * Math.SQRT1_2;
        ink = Math.max(ink, pen(dl, 0.8) * 0.4 * clamp((0.9 - shade) / 0.3, 0, 1));
        const o = (j * px + i) * 3;
        for (let k = 0; k < 3; k++) {
          let c = base[k] * shade;
          c = c + (alt[k] - c) * a;
          c = c + (soot[k] - c) * ink * 0.85;
          lc[o + k] = c; mean[k] += c;
        }
        const hv = Math.round(clamp(h, 0, 1) * 255), q = (j * px + i) * 4;
        height[q] = height[q + 1] = height[q + 2] = hv; height[q + 3] = 255;
      }
    }
    /*
     * Seen from far enough off, a texture is its own average - that is what its
     * smallest mipmap is - so the average is brought back to the wash, in linear
     * light. A brick wall walked away from stays the colour of brick, and a
     * mortar or a shadow cannot drift a material off the palette.
     */
    const n = px * px, gain = mean.map((m, k) => (m > 0 ? base[k] / (m / n) : 1));
    for (let p = 0; p < n; p++) {
      for (let k = 0; k < 3; k++) colour[p * 4 + k] = Math.round(clamp(srgb(clamp(lc[p * 3 + k] * gain[k], 0, 1)), 0, 1) * 255);
      colour[p * 4 + 3] = 255;
    }
    return { px, colour, height };
  }

  /**
   * Texture coordinates for a soup of triangles (x, y, z per vertex, three
   * vertices a triangle), at their true size: one repeat every `tileM` metres.
   * Every face is mapped flat onto its own plane, across along the level and up
   * along the steepest line, so brick courses run level round a wall and tiles
   * run in courses up a roof whichever way it is turned. A floor or a flat top
   * is mapped from above. `offset` slides the whole pattern, so two buildings
   * are not laid from the same brick.
   */
  function uvs(pos, tileM, offset) {
    const out = new Float32Array((pos.length / 3) * 2), o = offset || 0;
    for (let t = 0; t < pos.length; t += 9) {
      const ax = pos[t], ay = pos[t + 1], az = pos[t + 2];
      const e1 = [pos[t + 3] - ax, pos[t + 4] - ay, pos[t + 5] - az], e2 = [pos[t + 6] - ax, pos[t + 7] - ay, pos[t + 8] - az];
      let n = [e1[1] * e2[2] - e1[2] * e2[1], e1[2] * e2[0] - e1[0] * e2[2], e1[0] * e2[1] - e1[1] * e2[0]];
      const l = Math.hypot(n[0], n[1], n[2]) || 1; n = n.map((x) => x / l);
      let tu, tv;
      if (Math.abs(n[1]) > 0.985) { tu = [1, 0, 0]; tv = [0, 0, -1]; }
      else {
        const k = Math.hypot(n[2], n[0]); tu = [n[2] / k, 0, -n[0] / k];
        tv = [n[1] * tu[2] - n[2] * tu[1], n[2] * tu[0] - n[0] * tu[2], n[0] * tu[1] - n[1] * tu[0]];
      }
      for (let k = 0; k < 3; k++) {
        const x = pos[t + k * 3], y = pos[t + k * 3 + 1], z = pos[t + k * 3 + 2], w = (t / 3 + k) * 2;
        out[w] = (x * tu[0] + y * tu[1] + z * tu[2]) / tileM + o;
        out[w + 1] = (x * tv[0] + y * tv[1] + z * tv[2]) / tileM + o * 0.618;
      }
    }
    return out;
  }

  /** A slide for a building, the same every time: its name, hashed. */
  function offsetOf(name) { let h = 0; for (const ch of String(name)) h = Math.imul(h ^ ch.charCodeAt(0), 2654435761); return ih(h, 0, 0); }

  global.Surfaces = { draw, uvs, offsetOf, PATTERNS: Object.keys(PATTERNS) };
})(typeof window !== 'undefined' ? window : globalThis);
