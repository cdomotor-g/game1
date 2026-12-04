/*
 * game1 building forms - a building as a solid, from the parts on its own record.
 *
 * ONE COPY, TWO USES. The 3D world stands these up as the building (docs/js/world.js,
 * through look()), and tools/build-models.mjs writes the same solids out as an STL to
 * print and stand on the building's tile. A building's parts are content and live on
 * the building (data/buildings.json `model`); how a part is made, its materials and the
 * printing rules are data/components.json `buildingModel`, and nothing here names a
 * building.
 *
 * Every part is a CONVEX solid: the hull of a handful of points. That is what makes a
 * part closed and printable by construction, and what lets the support check ask the
 * one question that matters - is the point under this face inside something? - with a
 * plane test instead of a mesh library. A building is the union of its parts, and a
 * slicer takes overlapping solids as their union.
 *
 * Units are stage metres, y up, the footprint's centroid at the origin, the door side
 * towards +z. The STL turns that to millimetres, z up, on its tile-shaped base.
 */
(function (global) {
  'use strict';

  /* ---------------------------------------------------------------- hull */

  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const len = (a) => Math.sqrt(dot(a, a));

  /**
   * The convex hull of `pts`: { verts, tris, planes } with every triangle wound
   * outwards and every face plane { n, d } (n . p <= d inside). Incremental,
   * which is plenty for the dozens of points a part has.
   */
  function hull(input) {
    const pts = [];
    for (const p of input) if (!pts.some((q) => Math.abs(q[0] - p[0]) + Math.abs(q[1] - p[1]) + Math.abs(q[2] - p[2]) < 1e-7)) pts.push(p);
    const EPS = 1e-7 * Math.max(1, ...pts.map((p) => Math.abs(p[0]) + Math.abs(p[1]) + Math.abs(p[2])));
    /* a starting tetrahedron from four points that are not flat */
    let a = 0, b = -1, c = -1, d = -1;
    for (let i = 1; i < pts.length && b < 0; i++) if (len(sub(pts[i], pts[a])) > EPS) b = i;
    for (let i = 1; i < pts.length && c < 0; i++) if (i !== b && len(cross(sub(pts[b], pts[a]), sub(pts[i], pts[a]))) > EPS) c = i;
    for (let i = 1; i < pts.length && d < 0; i++) {
      if (i === b || i === c) continue;
      if (Math.abs(dot(cross(sub(pts[b], pts[a]), sub(pts[c], pts[a])), sub(pts[i], pts[a]))) > EPS) d = i;
    }
    if (b < 0 || c < 0 || d < 0) throw new Error('a part is flat: it has no volume');
    const faces = [];
    const centre = [0, 1, 2].map((k) => (pts[a][k] + pts[b][k] + pts[c][k] + pts[d][k]) / 4);
    const face = (i, j, k) => {
      let n = cross(sub(pts[j], pts[i]), sub(pts[k], pts[i]));
      if (dot(n, sub(centre, pts[i])) > 0) { [j, k] = [k, j]; n = n.map((v) => -v); }
      const l = len(n);
      return { v: [i, j, k], n: n.map((x) => x / l), d: dot(n, pts[i]) / l };
    };
    faces.push(face(a, b, c), face(a, b, d), face(a, c, d), face(b, c, d));
    for (let p = 0; p < pts.length; p++) {
      if (p === a || p === b || p === c || p === d) continue;
      const seen = faces.filter((f) => dot(f.n, pts[p]) - f.d > EPS);
      if (!seen.length) continue;
      /* the horizon: edges of seen faces not shared with another seen face */
      const edges = new Map();
      for (const f of seen) for (let e = 0; e < 3; e++) {
        const u = f.v[e], w = f.v[(e + 1) % 3], key = `${w},${u}`;
        if (edges.has(key)) edges.delete(key); else edges.set(`${u},${w}`, [u, w]);
      }
      for (const f of seen) faces.splice(faces.indexOf(f), 1);
      for (const [u, w] of edges.values()) {
        const n0 = cross(sub(pts[w], pts[u]), sub(pts[p], pts[u])), l = len(n0);
        faces.push({ v: [u, w, p], n: n0.map((x) => x / l), d: dot(n0, pts[u]) / l });
      }
    }
    /* keep only the points the hull uses */
    const used = [...new Set(faces.flatMap((f) => f.v))], at = new Map(used.map((v, i) => [v, i]));
    const planes = [];
    for (const f of faces) if (!planes.some((q) => dot(q.n, f.n) > 1 - 1e-6 && Math.abs(q.d - f.d) < 1e-6)) planes.push({ n: f.n, d: f.d });
    return { verts: used.map((i) => pts[i]), tris: faces.map((f) => f.v.map((v) => at.get(v))), planes };
  }

  const inside = (h, p, eps) => h.planes.every((q) => dot(q.n, p) - q.d <= (eps || 1e-6));

  /* ---------------------------------------------------------------- parts */

  const rad = (deg) => (deg * Math.PI) / 180;
  /** Points of a footprint ring: an n-gon of radius r (a flat at the bottom for n = 8, turned so its edges face the axes). */
  const ngon = (n, r, phase) => Array.from({ length: n }, (_, i) => { const a = (phase || 0) + (i * 2 * Math.PI) / n; return [Math.cos(a) * r, Math.sin(a) * r]; });
  function place(points, at, turn, y0) {
    const c = Math.cos(rad(turn || 0)), s = Math.sin(rad(turn || 0)), [ax, az] = at || [0, 0];
    return points.map(([x, y, z]) => [ax + x * c + z * s, (y0 || 0) + y, az - x * s + z * c]);
  }
  const box = (w, h, d, y) => { const pts = []; for (const x of [-w / 2, w / 2]) for (const yy of [0, h]) for (const z of [-d / 2, d / 2]) pts.push([x, (y || 0) + yy, z]); return pts; };

  /**
   * Every solid of one part, as [{ mat, pts }] in the building's frame. `kit`
   * is components.json buildingModel.
   */
  function solids(part, kit) {
    const P = part, out = [], mat = (m, dflt) => m || dflt;
    const storey = kit.storeyM, at = P.at, turn = P.turn || 0, y0 = P.y || 0;
    const add = (m, pts) => out.push({ mat: m, pts: place(pts, at, turn, y0), part: P.part });
    switch (P.part) {
      case 'box': {
        const [w, h, d] = P.size;
        add(mat(P.mat, 'timber'), box(w, h, d));
        break;
      }
      case 'hall': {
        const [w, d] = P.size, h = (P.storeys || 1) * storey, walls = mat(P.mat, 'plaster'), roofMat = mat(P.roofMat, 'thatch');
        add(walls, box(w, h, d));
        roof(P.roof || 'gable', w, d, h, roofMat, add, kit);
        openings(P, w, d, h, add, kit);
        break;
      }
      case 'tower': {
        const w = P.size[0], h = (P.storeys || 2) * storey, walls = mat(P.mat, 'stone');
        add(walls, box(w, h, w));
        if (P.roof === 'crenels') {
          const m = kit.crenel, n = Math.max(2, Math.round(w / (m * 2)));
          for (let i = 0; i < n; i++) for (const side of [0, 1, 2, 3]) {
            const along = -w / 2 + m / 2 + (i * (w - m)) / (n - 1), inset = w / 2 - m / 2;
            const [x, z] = side === 0 ? [along, -inset] : side === 1 ? [along, inset] : side === 2 ? [-inset, along] : [inset, along];
            add(walls, box(m, m, m, h).map(([px, py, pz]) => [px + x, py, pz + z]));
          }
        } else roof(P.roof || 'pyramid', w, w, h, mat(P.roofMat, 'tile'), add, kit);
        openings({ ...P, windows: P.windows == null ? P.storeys || 2 : P.windows }, w, w, h, add, kit);
        break;
      }
      case 'round': {
        const n = P.sides || 8, r = P.r, h = P.h, m = mat(P.mat, 'stone'), ring = ngon(n, r, Math.PI / n);
        add(m, [...ring.map(([x, z]) => [x, 0, z]), ...ring.map(([x, z]) => [x, h, z])]);
        if (P.top === 'cone') add(mat(P.roofMat, 'thatch'), [...ring.map(([x, z]) => [x, h, z]), [0, h + (P.topH || r * 1.2), 0]]);
        if (P.top === 'dome') { const r2 = ngon(n, r * 0.7, Math.PI / n); add(m, [...ring.map(([x, z]) => [x, h, z]), ...r2.map(([x, z]) => [x, h + r * 0.55, z]), [0, h + r * 0.85, 0]]); }
        break;
      }
      case 'heap': {
        const n = P.sides || 8, r = P.r, h = P.h, top = P.top == null ? 0.35 : P.top, ring = ngon(n, r, Math.PI / n);
        add(mat(P.mat, 'earth'), [...ring.map(([x, z]) => [x, 0, z]), ...(top > 0 ? ngon(n, r * top, Math.PI / n).map(([x, z]) => [x, h, z]) : [[0, h, 0]])]);
        break;
      }
      case 'tree': {
        const h = P.h, r = P.r, t = kit.trunk;
        add('timber', box(t, h * 0.45, t));
        /* the crown's underside slopes at 45 degrees into the trunk, so it grows out of it rather than starting in the air */
        const ring = ngon(8, r, Math.PI / 8), belly = h * 0.45 + 0.05, waist = belly + Math.max(0, r - t / 2);
        add(mat(P.mat, 'leaf'), [...ngon(8, t / 2, Math.PI / 8).map(([x, z]) => [x, belly - 0.05, z]), ...ring.map(([x, z]) => [x, waist, z]), [0, Math.max(h, waist + r * 0.8), 0]]);
        break;
      }
      case 'disc': {
        /* a wheel standing on edge: an octagon, whose lower faces are exactly the 45 degrees a printer can make */
        const r = P.r, w = P.w || 0.6, ring = ngon(8, r, Math.PI / 8);
        add(mat(P.mat, 'timber'), [...ring.map(([x, y]) => [x, y + r * Math.cos(Math.PI / 8), -w / 2]), ...ring.map(([x, y]) => [x, y + r * Math.cos(Math.PI / 8), w / 2])]);
        break;
      }
      case 'leg': {
        const [x0, y0b, z0] = P.from, [x1, y1, z1] = P.to, w = (P.w || kit.minFeatureM * 1.5) / 2;
        const pts = [];
        for (const [x, y, z] of [[x0, y0b, z0], [x1, y1, z1]]) for (const dx of [-w, w]) for (const dz of [-w, w]) pts.push([x + dx, y, z + dz]);
        add(mat(P.mat, 'timber'), pts);
        break;
      }
      case 'fence': {
        const h = P.h || 1.2, w = Math.max(P.w || kit.minFeatureM, kit.minFeatureM), path = P.path;
        for (let i = 0; i + 1 < path.length; i++) {
          const [ax, az] = path[i], [bx, bz] = path[i + 1], dx = bx - ax, dz = bz - az, l = Math.hypot(dx, dz), nx = (-dz / l) * (w / 2), nz = (dx / l) * (w / 2);
          const ex = (dx / l) * (w / 2), ez = (dz / l) * (w / 2);
          const pts = [];
          for (const [px, pz] of [[ax - ex + nx, az - ez + nz], [ax - ex - nx, az - ez - nz], [bx + ex + nx, bz + ez + nz], [bx + ex - nx, bz + ez - nz]]) pts.push([px, 0, pz], [px, h, pz]);
          out.push({ mat: mat(P.mat, 'timber'), pts: place(pts, [0, 0], 0, y0), part: 'fence' });
        }
        break;
      }
      case 'rows': {
        const [w, d] = P.size, n = P.n || 4, h = P.h || 0.8, m = mat(P.mat, 'leaf'), pitch = d / n, half = Math.min(pitch * 0.45, h);
        for (let i = 0; i < n; i++) {
          const z = -d / 2 + pitch * (i + 0.5);
          add(m, [[-w / 2, 0, z - half], [-w / 2, 0, z + half], [w / 2, 0, z - half], [w / 2, 0, z + half], [-w / 2, h, z], [w / 2, h, z]]);
        }
        break;
      }
      case 'slab': {
        const [w, d] = P.size;
        add(mat(P.mat, 'earth'), box(w, P.h || 0.35, d));
        break;
      }
      default: throw new Error(`no such part: ${P.part}`);
    }
    return out;
  }

  /** A roof on a w x d body h high. The pitch is kit.roofPitch, never steeper than a printer's 45 degrees from upright is the point. */
  function roof(kind, w, d, h, m, add, kit) {
    const t = Math.tan(rad(kit.roofPitch));
    if (kind === 'none' || kind === 'flat') { if (kind === 'flat') add(m, box(w, kit.minFeatureM * 1.2, d, h)); return; }
    const corners = [[-w / 2, h, -d / 2], [w / 2, h, -d / 2], [-w / 2, h, d / 2], [w / 2, h, d / 2]];
    if (kind === 'gable') { const r = (d / 2) * t; add(m, [...corners, [-w / 2, h + r, 0], [w / 2, h + r, 0]]); return; }
    if (kind === 'shed') { const r = d * t * 0.5; add(m, [...corners, [-w / 2, h + r, -d / 2], [w / 2, h + r, -d / 2]]); return; }
    if (kind === 'hip') { const r = (Math.min(w, d) / 2) * t, inset = Math.max(0, (w - d) / 2); add(m, [...corners, [-inset, h + r, 0], [inset, h + r, 0]]); return; }
    if (kind === 'pyramid') { add(m, [...corners, [0, h + (Math.min(w, d) / 2) * t * 1.6, 0]]); return; }
    throw new Error(`no such roof: ${kind}`);
  }

  /**
   * A door on the front (+z) and windows along the long walls, raised from
   * the wall by kit.relief: a door is a pointed arch standing on the ground,
   * a window a diamond - both shapes a printer can draw without support.
   */
  function openings(P, w, d, h, add, kit) {
    const rel = kit.relief, doors = P.doors == null ? 1 : P.doors;
    const dw = kit.door.width, dh = Math.min(kit.door.height, kit.storeyM * 0.85);
    for (let i = 0; i < doors; i++) {
      const x = doors === 1 ? (P.doorAt || 0) : -w / 2 + (w * (i + 0.5)) / doors;
      const z = d / 2;
      add('timber', [[x - dw / 2, 0, z - rel * 0.5], [x + dw / 2, 0, z - rel * 0.5], [x - dw / 2, dh - dw / 2, z - rel * 0.5], [x + dw / 2, dh - dw / 2, z - rel * 0.5], [x, dh, z - rel * 0.5],
        [x - dw / 2, 0, z + rel], [x + dw / 2, 0, z + rel], [x - dw / 2, dh - dw / 2, z + rel], [x + dw / 2, dh - dw / 2, z + rel], [x, dh, z + rel]]);
    }
    const storeys = Math.max(1, Math.round(h / kit.storeyM));
    const per = P.windows == null ? Math.max(0, Math.floor(w / kit.window.every)) : P.windows;
    const s = kit.window.size / 2;
    for (let k = 0; k < storeys; k++) {
      const y = k * kit.storeyM + kit.storeyM * 0.55;
      for (let i = 0; i < per; i++) {
        const x = -w / 2 + (w * (i + 0.5)) / per;
        if (k === 0 && doors && Math.abs(x - (doors === 1 ? P.doorAt || 0 : x + 99)) < dw) continue;
        for (const z of [d / 2, -d / 2]) {
          const out = Math.sign(z) * rel, back = -Math.sign(z) * rel * 0.5;
          add('ink', [[x - s, y, z + back], [x + s, y, z + back], [x, y - s, z + back], [x, y + s, z + back], [x - s, y, z + out], [x + s, y, z + out], [x, y - s, z + out], [x, y + s, z + out]]);
        }
      }
    }
  }

  /* ---------------------------------------------------------------- a building */

  /** A building's solids: [{ mat, hull, part }], in stage metres. */
  function form(building, kit) {
    const m = building.model;
    if (!m || !m.parts) return null;
    return m.parts.flatMap((p) => solids(p, kit)).map((s) => ({ mat: s.mat, part: s.part, hull: hull(s.pts) }));
  }

  /**
   * Can it print with no supports? A face that looks down more steeply than
   * kit.overhang from upright must lie on the bed or on something: a point a
   * hair under it, at its middle and towards each corner, inside another
   * solid. Returns the faces that fail, named by part.
   */
  function supportProblems(solidsList, kit, floor) {
    const lim = -Math.cos(rad(90 - kit.overhang)) - 1e-6, bad = [], y0 = floor || 0;
    solidsList.forEach((s, si) => {
      const h = s.hull;
      for (const t of h.tris) {
        const p = t.map((i) => h.verts[i]), n = cross(sub(p[1], p[0]), sub(p[2], p[0])), l = len(n);
        if (l < 1e-9 || n[1] / l >= lim) continue;
        const lowest = Math.min(p[0][1], p[1][1], p[2][1]);
        if (Math.max(p[0][1], p[1][1], p[2][1]) <= y0 + 1e-4) continue;   // on the bed
        const c = [0, 1, 2].map((k) => (p[0][k] + p[1][k] + p[2][k]) / 3);
        const probes = [c, ...p.map((v) => [0, 1, 2].map((k) => c[k] * 0.4 + v[k] * 0.6))];
        const held = probes.every((q) => q[1] <= y0 + 1e-4 || solidsList.some((o, oi) => oi !== si && inside(o.hull, [q[0], q[1] - 0.02, q[2]], 1e-4)));
        if (!held) bad.push({ part: s.part, mat: s.mat, y: Math.round(lowest * 100) / 100 });
      }
      /* and nothing may begin in the air: the lowest point of every solid is on the bed or in another solid */
      const low = h.verts.reduce((m, v) => (v[1] < m[1] ? v : m));
      if (low[1] > y0 + 1e-4 && !solidsList.some((o, oi) => oi !== si && inside(o.hull, [low[0], low[1] - 0.02, low[2]], 1e-4))) bad.push({ part: s.part, mat: s.mat, y: Math.round(low[1] * 100) / 100, island: true });
    });
    return bad;
  }

  /** The thinnest a solid is across, in stage metres: its smallest width over its face normals. */
  function thinness(s) {
    let min = Infinity;
    for (const q of s.hull.planes) {
      let lo = Infinity;
      for (const v of s.hull.verts) lo = Math.min(lo, dot(q.n, v));
      min = Math.min(min, q.d - lo);
    }
    return min;
  }

  const api = { hull, inside, solids, form, supportProblems, thinness };
  global.BuildingForm = api;
})(typeof window !== 'undefined' ? window : globalThis);
