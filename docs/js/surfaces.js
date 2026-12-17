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
 * A pattern may return a fifth, how much of the surface is there at all (the
 * colour's alpha): the road's track uses it to fray into the ground.
 *
 * The same patterns dress the GROUND: grass, a wood's floor, sand, scree,
 * snow, reeds and a cart track, at their true size underfoot.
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
  /**
   * Blades seen from above: short tapering strokes rooted in an n x n grid of
   * cells, two to a cell, each at its own angle, kept by `density` (0 to 1).
   * `len` is a blade's length and `width` its root width, both in cells.
   * Returns null where no blade lies, else { t: how far up the blade (0 root,
   * 1 tip), edge: pen on its outline, r, r2: the blade's own two dice }.
   */
  function blades(u, v, n, s, density, len, width, px) {
    const x = u * n, y = v * n, xi = Math.floor(x), yi = Math.floor(y);
    let best = null;
    for (let j = -2; j <= 1; j++) for (let i = -2; i <= 1; i++) for (let k = 0; k < 2; k++) {
      const cx = mod(xi + i, n), cy = mod(yi + j, n);
      if (ih(cx, cy, s + k * 7) > density) continue;
      const rx = xi + i + ih(cx, cy, s + 1 + k * 7), ry = yi + j + ih(cx, cy, s + 2 + k * 7);
      const a = ih(cx, cy, s + 3 + k * 7) * Math.PI * 2, L = len * (0.6 + 0.8 * ih(cx, cy, s + 4 + k * 7));
      const dx = x - rx, dy = y - ry, t = (dx * Math.cos(a) + dy * Math.sin(a)) / L;
      if (t < 0 || t > 1) continue;
      const e = Math.abs(-dx * Math.sin(a) + dy * Math.cos(a)), w = width * (1 - t * 0.85);
      if (e > w) continue;
      if (!best || t > best.t) best = { t, edge: pen((w - e) * (px / n), 0.7), r: ih(cx, cy, s + 5 + k * 7), r2: ih(cx, cy, s + 6 + k * 7) };
    }
    return best;
  }

  /* ---------------------------------------------------------------- patterns */

  /**
   * Each pattern is set up once for a size (`px` texels across a `tileM`
   * repeat) and returns the function a texel is drawn by. `alt` is its second
   * colour, which a texel shows in proportion to the fourth number it returns.
   */
  const MORTAR = '#D9CBAF', RUST = '#8A4A2A', FOAM = '#EDE4D1';
  /* the ground's second colours: straw in the grass, a brown leaf, a pale shell, lichen, the blue of snow in shadow, marsh water, the green verge */
  const DRY = '#C9B27A', LEAF = '#8A6436', SHELL = '#EDE4D1', LICHEN = '#9AA36A', SNOWSHADE = '#A9BCCF', POOL = '#4E6A6E', VERGE = '#7E9A4F';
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
    /*
     * ---- THE GROUND. The patterns below are laid on the 3D world's ground
     * (data/ground.json covers[].surface) and its road (components.json
     * world.road.surface), seen from above at a man's height: a grass blade, a
     * leaf, a stone, a wheel rut at its true size. The painting under them
     * carries the colour and the country; these carry what is underfoot.
     */
    /* Grass: blades in clumps, each its own green, some gone to straw, the soil dark between. */
    grass(spec, px) {
      const T = spec.tileM, n = fit(T, spec.course || 0.16), clump = Math.max(3, Math.round(T * 2)), cover = spec.cover == null ? 1 : spec.cover, dry = spec.dry || 0;
      return {
        alt: DRY,
        at(u, v) {
          const [d1, , cid] = worley(u, v, clump, 201), dense = cover * (1.25 - 0.7 * d1);
          const b = blades(u, v, n, 203, dense, 1.3, spec.blade || 0.13, px);
          const soil = 0.55 + 0.25 * (1 - cover) + 0.2 * vnoise(u, v, n, n, 205) + 0.1 * ih(cid, 0, 207);
          if (!b) return [soil, vnoise(u, v, n * 2, n * 2, 209) > 0.85 ? 0.18 : 0, 0.1, 0];
          const lit = 0.88 + 0.3 * b.t + 0.16 * (b.r - 0.5);
          return [lit, b.edge * 0.32, 0.4 + 0.6 * b.t, b.r2 < dry ? 0.7 : 0];
        }
      };
    },
    /* The floor of a wood: fallen leaves, each its own brown, a twig or two, dappled by the canopy. */
    litter(spec, px) {
      const T = spec.tileM, p = fit(T, spec.course || 0.14), q = fit(T, 0.7);
      return {
        alt: LEAF,
        at(u, v) {
          const [d1, d2, id] = worley(u, v, p, 211), [e1, e2, id2] = worley(u + 0.23, v + 0.61, p, 213);
          const top = e1 < d1 * 0.9, a = top ? e1 : d1, gap = top ? e2 - e1 : d2 - d1, lid = top ? id2 : id;
          const dapple = 0.82 + 0.36 * fbm(u, v, q, 215, 2);
          const tw = blades(u, v, fit(T, 0.6), 217, 0.18, 1.6, 0.05, px);
          const shade = (0.78 + 0.34 * ih(lid, 0, 219) - 0.25 * a) * dapple;
          return [tw ? 0.5 : shade, Math.max(pen(gap * (px / p), 0.8) * 0.45, tw ? 0.4 : 0), tw ? 0.9 : 1 - a, ih(lid, 1, 221) > 0.55 ? 0.6 : 0];
        }
      };
    },
    /* Sand: ripples blown across it, the lee side shadowed, grains and the odd shell. */
    dunes(spec, px) {
      const T = spec.tileM, lines = fit(T, spec.course || 0.12);
      return {
        alt: SHELL,
        at(u, v) {
          const y = v * lines + 1.4 * (fbm(u, v, 3, 231, 2) - 0.5) * 2 + 0.25 * Math.sin(u * Math.PI * 2 * 3), f = y - Math.floor(y);
          const face = f < 0.7 ? 1.02 + 0.06 * (f / 0.7) : 0.86, grain = 0.06 * (vnoise(u, v, px / 2, px / 2, 233) - 0.5);
          const crest = pen(Math.abs(f - 0.7) * (px / lines), 0.8) * 0.18, shell = vnoise(u, v, 48, 48, 235) > 0.9;
          return [face + grain, crest, f < 0.7 ? f / 0.7 : (1 - f) / 0.3, shell ? 0.8 : 0];
        }
      };
    },
    /* Bare rock and scree: stones packed together, each its own grey, cracked, outlined in pen, lichen on some. */
    scree(spec, px) {
      const T = spec.tileM, p = fit(T, spec.course || 0.35);
      return {
        alt: LICHEN,
        at(u, v) {
          const [d1, d2, id] = worley(u, v, p, 241), [c1, c2] = worley(u, v, p * 3, 243);
          const gap = (d2 - d1) * (px / p), crack = ih(id, 0, 245) > 0.5 && (c2 - c1) * (px / p / 3) < 0.9;
          const face = 0.78 + 0.34 * ih(id, 1, 247) - 0.22 * d1 + 0.1 * (fbm(u, v, p, 249, 2) - 0.5);
          return [gap < 1.5 ? 0.5 : face, Math.max(pen(gap, 1.1) * 0.6, crack ? 0.3 : 0), step(0, 3, gap) * (1 - 0.5 * d1), vnoise(u, v, p * 2, p * 2, 251) > 0.78 && ih(id, 2, 253) > 0.6 ? 0.55 : 0];
        }
      };
    },
    /* Snow: soft drifts, blue in the hollows, a crust that catches the light. */
    drift(spec, px) {
      const T = spec.tileM, p = fit(T, spec.course || 1.2);
      return {
        alt: SNOWSHADE,
        at(u, v) {
          const h = fbm(u, v, p, 261, 3), lee = clamp((0.5 - h) * 3, 0, 1);
          const sparkle = vnoise(u, v, px / 3, px / 3, 263) > 0.93 ? 0.08 : 0;
          const sastrugi = pen(Math.abs(Math.sin((v * p * 2 + h * 3) * Math.PI)) * (px / p / 4), 0.8) * 0.08;
          return [1 + sparkle - 0.04 * lee, sastrugi, h, lee * 0.7];
        }
      };
    },
    /* Marsh: reeds standing in clumps out of dark water and mud. */
    reeds(spec, px) {
      const T = spec.tileM, n = fit(T, spec.course || 0.22), pool = Math.max(2, Math.round(T * 1.2));
      return {
        alt: POOL,
        at(u, v) {
          const wet = fbm(u, v, pool, 271, 2), b = blades(u, v, n, 273, wet > 0.45 ? 0.9 : 0.3, 2.2, 0.09, px);
          if (b) return [0.85 + 0.35 * b.t, b.edge * 0.4, 0.5 + 0.5 * b.t, 0];
          const water = step(0.42, 0.5, 1 - wet);
          return [0.62 + 0.15 * vnoise(u, v, n, n, 275), water * pen(Math.abs(wet - 0.5) * px * 0.08, 0.7) * 0.35, 0.1, water * 0.85];
        }
      };
    },
    /*
     * A cart track, ACROSS the road on u (the whole strip, its frayed edges
     * included) and ALONG it on v: packed earth, two wheel ruts, a grass spine
     * down the middle (none with spine false, for a footpath worn in one
     * line), stones trodden in, and the verge growing over the edges.
     * It returns a fifth number, how much of the strip is there at all, so the
     * track frays into the ground rather than stopping at a ruled line.
     */
    track(spec, px) {
      const T = spec.tileM, ruts = spec.ruts || [0.34, 0.66], rutW = spec.rutWidth || 0.07, edge = spec.edge || 0.16, n = fit(T, 0.12), stones = fit(T, 0.1);
      return {
        alt: VERGE,
        at(u, v) {
          const wob = 0.025 * (fbm(u, v, 2, 281, 2) - 0.5) * 2, x = u + wob;
          const fray = edge * (0.6 + 0.8 * vnoise(u, v, 6, fit(T, 0.5), 283));
          const there = step(0, fray, Math.min(x, 1 - x) - 0.02);
          let rut = 0;
          for (const r of ruts) rut = Math.max(rut, 1 - step(rutW * 0.4, rutW, Math.abs(x - r)));
          const spine = spec.spine === false ? 0 : 1 - step(0.04, 0.09, Math.abs(x - 0.5));
          const [d1, d2, id] = worley(u, v, stones, 285), stone = d1 < 0.28 && ih(id, 0, 287) > 0.55;
          const g = blades(u, v, n, 289, Math.max(spine * 0.45, 1.1 * (1 - there)), 1.2, 0.12, px);
          let shade = 1.02 + 0.12 * (fbm(u, v, 4, 291, 3) - 0.5) - 0.28 * rut + 0.05 * (vnoise(u, v, px / 3, px / 3, 293) - 0.5);
          const near = ruts.reduce((b, r) => (Math.abs(x - r) < Math.abs(x - b) ? r : b), ruts[0] === undefined ? 0.5 : ruts[0]);
          let ink = rut > 0.5 ? pen(Math.abs(Math.abs(x - near) - rutW * 0.7) * px, 1) * 0.3 : 0;
          if (stone) { shade = 0.85 + 0.35 * ih(id, 1, 295); ink = Math.max(ink, pen((0.28 - d1) * (px / stones), 1) * 0.5); }
          if (g) return [0.9 + 0.3 * g.t, g.edge * 0.3, 0.6, 0.9, Math.max(there, 0.9)];
          return [shade, ink, 0.6 - 0.5 * rut + (stone ? 0.3 : 0), spine * 0.35, there];
        }
      };
    },
    /*
     * ---- BODIES. The patterns below dress the animals and people of the 3D
     * world (data/components.json bodySurfaces, through docs/js/bodyform.js):
     * no pen line at all, because a body is shaded by the light, not drawn.
     */
    /* Fur: hairs lying along v, finer across than along, gathered in locks. */
    fur(spec, px) {
      const n = fit(spec.tileM, spec.hair), m = Math.max(1, Math.round(n / 6));
      return {
        alt: null,
        at(u, v) {
          const s = 0.6 * vnoise(u, v, n, m, 211) + 0.4 * vnoise(u, v, n * 2, m * 2, 223), lock = fbm(u, v, 4, 227, 3);
          return [0.76 + 0.34 * s + 0.2 * (lock - 0.5), 0, 0.75 * s + 0.25 * lock, 0];
        }
      };
    },
    /* Feathers: rows of rounded tips, each lying over the one below. */
    feathers(spec, px) {
      const T = spec.tileM, rows = fit(T, spec.course, true), cols = fit(T, spec.length);
      return {
        alt: null,
        at(u, v) {
          const y = v * rows, r = Math.floor(y), fy = y - r, x = u * cols + (r % 2) * 0.5, fx = x - Math.floor(x), c = mod(Math.floor(x), cols);
          const edge = Math.pow(2 * fx - 1, 2), vane = vnoise(u, v, cols * 8, rows, 233);
          return [0.72 + 0.28 * fy - 0.16 * edge + 0.12 * (ih(c, r, 231) - 0.5) + 0.1 * (vane - 0.5), 0, fy * (1 - 0.5 * edge), 0];
        }
      };
    },
    /* Leather: a pebbled grain, worn paler on the high spots. */
    leather(spec, px) {
      const n = fit(spec.tileM, spec.grain);
      return {
        alt: null,
        at(u, v) {
          const [d1] = worley(u, v, n, 241), w = clamp(d1 * 1.6, 0, 1), c = fbm(u, v, 3, 243, 3);
          return [0.8 + 0.22 * c + 0.1 * w, 0, 0.4 + 0.6 * w, 0];
        }
      };
    },
    /* Skin: an even tone, a little warmer and cooler in patches, finely pored. */
    skin(spec, px) {
      return {
        alt: null,
        at(u, v) { const p = vnoise(u, v, 96, 96, 253); return [0.93 + 0.12 * (fbm(u, v, 3, 251, 3) - 0.5) + 0.03 * p, 0, 0.5 + 0.2 * p, 0]; }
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
   * colour in sRGB. Row 0 is the bottom (v = 0) of the repeat. `opts.hatch`
   * false leaves out the 45-degree hatching in the dark: the ground's, which
   * lies flat and seen edge-on turns hatching to moire, and has its own pen
   * on the slopes instead (data/ground.json slopeHatch).
   */
  function draw(spec, wash, px, opts) {
    const make = PATTERNS[spec.pattern];
    if (!make) throw new Error(`no such surface pattern: ${spec.pattern}`);
    const P = make(spec, px), soot = rgb((opts && opts.soot) || '#1A1714').map(lin), base = rgb(wash).map(lin), alt = P.alt ? rgb(P.alt).map(lin) : base;
    const lc = new Float32Array(px * px * 3), colour = new Uint8Array(px * px * 4), height = new Uint8Array(px * px * 4), alpha = new Uint8Array(px * px);
    const hatch = Math.max(8, Math.round(px / 5)), seed = (opts && opts.seed) || 0, mean = [0, 0, 0], hatching = !(opts && opts.hatch === false);
    for (let j = 0; j < px; j++) {
      const v = (j + 0.5) / px;
      for (let i = 0; i < px; i++) {
        const u = (i + 0.5) / px;
        let [shade, ink, h, a, there] = P.at(u, v);
        /* the wash blooms: thinner here, pooled there, the paper never quite even */
        shade *= 1 + 0.14 * (fbm(u, v, 3, 101 + seed, 3) - 0.5);
        /* and where it turns dark the pen hatches it, at 45 degrees, as on every plate */
        const t = (u + v) * hatch, dl = Math.min(t - Math.floor(t), 1 - (t - Math.floor(t))) * (px / hatch) * Math.SQRT1_2;
        if (hatching) ink = Math.max(ink, pen(dl, 0.8) * 0.4 * clamp((0.9 - shade) / 0.3, 0, 1));
        const o = (j * px + i) * 3;
        for (let k = 0; k < 3; k++) {
          let c = base[k] * shade;
          c = c + (alt[k] - c) * a;
          c = c + (soot[k] - c) * ink * 0.85;
          lc[o + k] = c; mean[k] += c;
        }
        const hv = Math.round(clamp(h, 0, 1) * 255), q = (j * px + i) * 4;
        height[q] = height[q + 1] = height[q + 2] = hv; height[q + 3] = 255;
        alpha[j * px + i] = there == null ? 255 : Math.round(clamp(there, 0, 1) * 255);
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
      colour[p * 4 + 3] = alpha[p];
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
