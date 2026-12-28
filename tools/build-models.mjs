#!/usr/bin/env node
/**
 * Every building as a solid: the STL a 3D printer prints to stand on its tile,
 * from the same parts the 3D world stands up (docs/js/buildingform.js).
 *
 *   node tools/build-models.mjs           write docs/models/buildings/<id>.stl and index.js
 *   node tools/build-models.mjs --check   fail if a model is stale, or breaks a printing rule (CI)
 *   node tools/build-models.mjs --proof   photograph every model to docs/models/proofs/ (git-ignored, needs Chromium)
 *
 * The parts are on each building (data/buildings.json `model`); how a part is
 * made and what a printer can do is data/components.json buildingModel. The
 * footprint is the building's tile - its cells from tools/lib/tiles.mjs and a
 * cell the world hex in millimetres - so a printed building stands on its own
 * tile exactly, and nothing about its size is typed here or on the building.
 *
 * It FAILS, naming the building and the part, when
 *   - a part leaves the tile,
 *   - a face leans out past buildingModel.overhang over nothing, or a part
 *     starts in mid-air (the print would need supports),
 *   - a part is thinner than the printer's smallest feature,
 *   - its room (the inside you walk into on screen) cannot hold what the
 *     building holds - a bed a housed worker, a bench a worker slot, crates
 *     for its storage (components.json buildingModel.interior).
 *
 * AN STL MADE FROM A BLENDER MODEL IS KEPT. tools/blender/print_solid.py makes a building's STL from its Blender model and
 * stamps its header with BLENDER_MARK. Where docs/models/buildings/<id>.stl carries it, this tool never overwrites it and
 * --check never calls it stale (it still builds and checks the built model, which stays the interior and the fallback);
 * index.js reports the kept file's own height and triangles. A building not converted yet keeps the STL built here.
 *
 * THE PRINT STAYS SOLID. The interior is on screen only: it is checked here
 * and summed into index.js, and never written into an STL.
 */
import { readFileSync, writeFileSync, mkdirSync, existsSync, readdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { tileSubjects, worldHexMm, centreOf } from './lib/tiles.mjs';
import { strokeLine, GLYPH } from './lib/stroke-font.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const read = (p) => JSON.parse(readFileSync(join(ROOT, p), 'utf8'));
const sandbox = {};
new Function('window', readFileSync(join(ROOT, 'docs/js/buildingform.js'), 'utf8'))(sandbox);
const BF = sandbox.BuildingForm;

const kit = read('data/components.json').buildingModel;
const buildings = read('data/buildings.json').buildings;
/* --print-base also answers for the University and the Library, which wait in data/college.json while they are switched off */
const wantId = process.argv[process.argv.indexOf('--print-base') + 1], college = read('data/college.json');
const waiting = process.argv.includes('--print-base') && !buildings.some((b) => b.id === wantId) ? college.buildings.filter((b) => b.id === wantId) : [];
if (waiting.length) { buildings.push(...waiting); Object.assign(kit.heroes.models, college.heroes); }
const subjects = new Map(tileSubjects(ROOT, waiting).map((s) => [s.id, s]));
const hexMm = worldHexMm(ROOT).mm;
const mmPerM = hexMm / kit.cellM;
const OUT = join(ROOT, 'docs/models/buildings');
const args = process.argv.slice(2);
const check = args.includes('--check');
const pbAt = args.indexOf('--print-base'), baseId = pbAt >= 0 ? args[pbAt + 1] : null, baseDir = pbAt >= 0 ? args[pbAt + 2] : null;

/** Cell centres in stage metres, centroid at the origin: the tile's cells, a cell kit.cellM across flats. */
function footprint(cells) {
  const c = cells.map((x) => centreOf(x, kit.cellM)), mx = c.reduce((s, p) => s + p.x, 0) / c.length, my = c.reduce((s, p) => s + p.y, 0) / c.length;
  return c.map((p) => [round(p.x - mx), round(p.y - my)]);
}
const round = (n) => Math.round(n * 1000) / 1000;
/** The convex hull of points in a plane, anticlockwise. */
function hull2(pts) {
  const p = [...pts].sort((a, b) => a[0] - b[0] || a[1] - b[1]), cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const half = (list) => { const h = []; for (const q of list) { while (h.length >= 2 && cr(h[h.length - 2], h[h.length - 1], q) <= 1e-12) h.pop(); h.push(q); } h.pop(); return h; };
  return [...half(p), ...half([...p].reverse())];
}

/**
 * The name cut into the underside of the base, so the piece says what it is
 * when it is turned over. It is cut, never raised (a raised letter would hold
 * the base off the bed), and the print starts on it: the bed face is the floor
 * of every letter, so a letter is a gap in the first layers and its roof a
 * bridge one stroke wide - the shortest span a printer ever makes.
 *
 * The building's own name if it sets at print.label.fullNameMm or larger,
 * else the shorter word its tile prints. On one line or two (split only at a
 * space), centred on the middle of the tile or on one of its cells, as large
 * as the base's top holds with print.label.marginMm to spare. It reads the
 * right way round from below. Returns the hole the foot leaves and the solid
 * boxes left standing in it.
 */
/**
 * Where to break one long word, near its middle: between two consonants that
 * are not one sound (BLACK-SMITH, BAR-RACKS, FOUN-DRY), else before a consonant
 * that follows a vowel (PALI-SADE), else in the middle. Good enough for the
 * names a building has, and it never needs a dictionary.
 */
function hyphenAt(w) {
  const V = (i) => 'AEIOU'.includes(w[i]) || (w[i] === 'Y' && i > 0), keep = ['CH', 'SH', 'TH', 'CK', 'PH', 'WH', 'GH', 'NG', 'QU'];
  let best = null;
  for (let i = 2; i <= w.length - 2; i++) {
    const kind = !V(i - 1) && !V(i) && !keep.includes(w.slice(i - 1, i + 1)) ? 0 : V(i - 1) && !V(i) ? 1 : 2;
    const score = kind * 10 + Math.abs(i - w.length / 2);
    if (Math.abs(i - w.length / 2) <= w.length / 4 && (!best || score < best.score)) best = { i, score };
  }
  return best ? best.i : Math.ceil(w.length / 2);
}

function label(names, cells) {
  const L = kit.print.label, st = L.strokeMm, k = kit.print.footprintInset, m = 1 / mmPerM;
  const { tops } = BF.base(cells, kit, mmPerM);
  /* a rectangle (mm, about a centre in stage metres) on the top, marginMm inside its outer edge: the rectangle's edge walked, since the cells make one piece with no holes */
  const inTop = (x, z) => tops.some((t) => t.lines.every((l) => l.n[0] * x + l.n[1] * z <= l.d - (l.inner ? 0 : L.marginMm * m) + 1e-9));
  const fits = (c, X, Z) => { const n = 40; for (let i = 0; i <= n; i++) { const f = -1 + (2 * i) / n; for (const [u, v] of [[f * X, -Z], [f * X, Z], [-X, f * Z], [X, f * Z]]) if (!inTop(c[0] + u * m, c[1] + v * m)) return false; } return true; };
  const centres = [[0, 0], ...cells.map(([x, z]) => [x * k, z * k])];
  /* the ways to break a name: whole, at a space, and - for one long word - in the middle with a hyphen */
  const breaks = (text, hyphen) => {
    const words = text.toUpperCase().trim(), out = [[words]];
    for (let i = 0; i < words.length; i++) if (words[i] === ' ') out.push([words.slice(0, i), words.slice(i + 1)]);
    if (hyphen && !words.includes(' ') && words.length > L.hyphenLongerThan) { const h = hyphenAt(words); out.push([`${words.slice(0, h)}-`, words.slice(h)]); }
    return out;
  };
  /* every way to set it, scored by letter height less a forfeit for each liberty taken (print.label.prefer) */
  let best = null;
  for (const [text, short] of [[names[0], false], [names[1], true]]) for (const hyphen of [false, true]) for (const narrow of [1, L.narrow]) {
    if (!text || (short && text === names[0])) continue;
    for (const lines of breaks(text, hyphen)) {
      if (hyphen && !lines[0].endsWith('-')) continue;
      for (const c of centres) {
        /* the letters stand strokeMm plus spaceMm apart whatever their size, so the gap is in millimetres */
        const lay = (s) => { const set = lines.map((t) => strokeLine(t, (st + L.spaceMm) / s, narrow)), wU = Math.max(...set.map((x) => x.width)); return { set, wU }; };
        const hU = lines.length * GLYPH.h + (lines.length - 1) * L.lineGap;
        const box = (s) => [(lay(s).wU * s + st) / 2, (hU * s + st) / 2];
        let lo = 0, hi = L.maxHeightMm / GLYPH.h;
        if (fits(c, ...box(hi))) lo = hi; else for (let it = 0; it < 30; it++) { const mid = (lo + hi) / 2; if (fits(c, ...box(mid))) lo = mid; else hi = mid; }
        const score = lo * (short ? L.prefer.tileWord : 1) * (hyphen ? L.prefer.hyphen : 1) * (narrow < 1 ? L.prefer.narrow : 1) * (lines.length > 1 ? L.prefer.twoLines : 1);
        if (lo > 0 && (!best || score > best.score + 1e-9)) best = { s: lo, score, lines, ...lay(lo), hU, c };
      }
    }
  }
  if (best.s * GLYPH.h < L.minHeightMm) throw new Error(`"${names.join('" or "')}" will not cut under the base above ${L.minHeightMm} mm - give it a shorter shortName`);
  const { s, set, wU, hU, c } = best;
  /* strokes in mm about the label's middle, glyph y up; each line centred */
  const segs = [];
  set.forEach((ln, j) => { const y0 = hU / 2 - j * (GLYPH.h + L.lineGap) - GLYPH.h, x0 = -ln.width / 2; for (const [a, b, c, d] of ln.segs) segs.push([(x0 + a) * s, (y0 + b) * s, (x0 + c) * s, (y0 + d) * s]); });
  const X = (wU * s + st) / 2, Z = (hU * s + st) / 2, g = L.gridMm, nx = Math.ceil((2 * X) / g), nz = Math.ceil((2 * Z) / g), gx = (2 * X) / nx, gz = (2 * Z) / nz, r = st / 2;
  const cut = (u, v) => segs.some(([ax, ay, bx, by]) => { const dx = bx - ax, dy = by - ay, l2 = dx * dx + dy * dy, t = l2 ? Math.max(0, Math.min(1, ((u - ax) * dx + (v - ay) * dy) / l2)) : 0; return Math.hypot(u - ax - t * dx, v - ay - t * dy) <= r; });
  /* what is left standing, as boxes: runs along each row, a run carried down while the next row has the same one */
  const boxes = [], open = new Map();
  for (let j = 0; j <= nz; j++) {
    const runs = [];
    if (j < nz) { let i0 = null; for (let i = 0; i <= nx; i++) { const solid = i < nx && !cut(-X + (i + 0.5) * gx, Z - (j + 0.5) * gz); if (solid && i0 === null) i0 = i; if (!solid && i0 !== null) { runs.push(`${i0},${i}`); i0 = null; } } }
    for (const [key, j0] of [...open]) if (!runs.includes(key)) { const [i0, i1] = key.split(',').map(Number); boxes.push([i0, i1, j0, j]); open.delete(key); }
    for (const key of runs) if (!open.has(key)) open.set(key, j);
  }
  /* glyph u runs to stage -x and glyph v to stage -z, so it reads right way round from beneath */
  const toStage = (u, v) => [c[0] - u * m, c[1] - v * m];
  const pieces = boxes.map(([i0, i1, j0, j1]) => {
    const [xa, za] = toStage(-X + i0 * gx, Z - j0 * gz), [xb, zb] = toStage(-X + i1 * gx, Z - j1 * gz);
    return [Math.min(xa, xb), Math.max(xa, xb), Math.min(za, zb), Math.max(za, zb)];
  });
  return { hole: { x0: c[0] - X * m, x1: c[0] + X * m, z0: c[1] - Z * m, z1: c[1] + Z * m }, pieces, lines: best.lines, heightMm: Math.round(s * GLYPH.h * 10) / 10 };
}

/** The STL: the base (the tile's cells, chamfered, the name cut beneath) and every solid, millimetres, z up. */
function stl(solids, cells, names, baseOnly) {
  const tris = [];
  const B = kit.print.baseMm, F = kit.print.footMm;
  const toMm = ([x, y, z]) => [x * mmPerM, -z * mmPerM, y * mmPerM + B];
  const lab = label(names, cells);
  const { solids: baseSolids } = BF.base(cells, kit, mmPerM, lab.hole);
  const pts = baseSolids.map((s) => s.pts);
  for (const [x0, x1, z0, z1] of lab.pieces) { const p = []; for (const x of [x0, x1]) for (const y of [-B / mmPerM, (-B + F) / mmPerM]) for (const z of [z0, z1]) p.push([x, y, z]); pts.push(p); }
  const hullTris = [];
  for (const p of pts) { const h = BF.hull(p); hullTris.push(h.tris.length); for (const t of h.tris) tris.push(t.map((i) => toMm(h.verts[i]))); }
  if (!baseOnly) for (const s of solids) for (const t of s.hull.tris) tris.push(t.map((i) => toMm(s.hull.verts[i])));
  const buf = Buffer.alloc(84 + tris.length * 50);
  buf.write('game1 building - tools/build-models.mjs', 0, 'ascii');
  buf.writeUInt32LE(tris.length, 80);
  let o = 84;
  for (const [p, q, r] of tris) {
    const u = [q[0] - p[0], q[1] - p[1], q[2] - p[2]], v = [r[0] - p[0], r[1] - p[1], r[2] - p[2]];
    const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n) || 1;
    for (const x of [...n.map((k) => k / l), ...p, ...q, ...r]) { buf.writeFloatLE(Math.fround(x), o); o += 4; }
    buf.writeUInt16LE(0, o); o += 2;
  }
  return { buf, tris: tris.length, label: lab, hullTris };
}

const problems = [];
/* the foot steps out from the top by the chamfer, and must still stop short of the tile's own edge */
if ((kit.cellM / 2) * kit.print.footprintInset * mmPerM + kit.print.chamferMm > (hexMm / 2) - 1e-6) problems.push(`the base's foot (footprintInset ${kit.print.footprintInset} and chamferMm ${kit.print.chamferMm}) reaches past the tile's ${hexMm} mm edge`);
if (kit.print.footMm >= kit.print.baseMm) problems.push('print.footMm must be less than print.baseMm, or there is no chamfer above it');
const BLENDER_MARK = 'game1 building - tools/blender/print_solid.py';
/** A kept STL's own numbers: its triangles and its top (mm), or null if the file is not one made from a Blender model. */
function keptStl(path) {
  if (!existsSync(path)) return null;
  const f = readFileSync(path);
  if (f.length < 84 || f.toString('ascii', 0, BLENDER_MARK.length) !== BLENDER_MARK) return null;
  const n = f.readUInt32LE(80);
  if (f.length !== 84 + n * 50) throw new Error(`${path}: a Blender-made STL whose size does not match its ${n} triangles`);
  let top = -Infinity;
  for (let i = 0; i < n; i++) for (let v = 0; v < 3; v++) top = Math.max(top, f.readFloatLE(84 + i * 50 + 12 + v * 12 + 8));
  return { tris: n, heightMm: Math.round(top * 10) / 10 };
}
const kept = [];
const index = {};
let stale = 0, written = 0;
mkdirSync(OUT, { recursive: true });
for (const b of buildings) {
  if (!b.model) continue;
  if (baseId && b.id !== baseId) continue;
  const sub = subjects.get(b.id);
  if (!sub) { problems.push(`${b.id}: has a model but no tile, so no footprint`); continue; }
  const cells = footprint(sub.cells);
  const solids = BF.form(b, kit);
  /* on its tile: every point stands on the top of the base, which is the tile drawn a little smaller and chamfered in at its outer edges */
  const { tops } = BF.base(cells, kit, mmPerM);
  /* the corners of the top's outline: a cell's corner with open air somewhere round it (where three cells meet, there is none) */
  const outline = tops.flatMap((t) => t.lines.map((l, i) => { const m = t.lines[(i + 5) % 6], det = m.n[0] * l.n[1] - m.n[1] * l.n[0]; return [(m.d * l.n[1] - l.d * m.n[1]) / det, (m.n[0] * l.d - l.n[0] * m.d) / det]; }))
    .filter(([x, z]) => Array.from({ length: 12 }, (_, i) => [x + Math.cos(i * Math.PI / 6) * 0.05, z + Math.sin(i * Math.PI / 6) * 0.05]).some(([u, v]) => !BF.onBase(tops, u, v)));
  const slack = 0.1 / mmPerM;   /* a tenth of a millimetre over the notch: far under the width of the line a printer lays */
  for (const s of solids) {
    /* exact for a convex part on cells that make one piece: every corner of the part stands on the top, and no corner of
       the top's outline lies inside the part's footprint - which is how a wall standing on two cells spans the notch between them */
    const out = s.hull.verts.find(([x, , z]) => !BF.onBase(tops, x, z)) || (() => {
      const fp = hull2(s.hull.verts.map(([x, , z]) => [x, z]));
      const v = outline.find(([x, z]) => fp.every(([ax, az], i) => { const [bx, bz] = fp[(i + 1) % fp.length]; return ((bx - ax) * (z - az) - (bz - az) * (x - ax)) / Math.hypot(bx - ax, bz - az) > slack; }));
      return v && [v[0], 0, v[1]];
    })();
    if (out) { problems.push(`${b.id}: a ${s.part} (${s.mat}) leaves the top of its base at x ${out[0].toFixed(2)}, z ${out[2].toFixed(2)} m (${sub.shape})`); break; }
  }
  /* prints with no supports */
  for (const p of BF.supportProblems(solids, kit, 0).slice(0, 3)) problems.push(`${b.id}: a ${p.part} (${p.mat}) ${p.island ? 'starts in mid-air' : 'overhangs past the printer'} at ${p.y} m - change the part, never add support`);
  /* nothing too fine to print */
  for (const s of solids) {
    const th = BF.thinness(s);
    if (th * mmPerM < kit.print.minFeatureMm - 1e-6) { problems.push(`${b.id}: a ${s.part} (${s.mat}) is ${(th * mmPerM).toFixed(2)} mm thin, under the ${kit.print.minFeatureMm} mm a printer makes`); break; }
  }
  /* the inside: the room holds what the building holds, and stands within the building */
  const inside = BF.interior(b, kit);
  if (inside) {
    for (const p of inside.problems) problems.push(`${b.id}: its room (${inside.room.w} x ${inside.room.d} m) has ${p} - make the room bigger in its parts, or hold less`);
    /* the room is the body made hollow, so everything in it stands inside that body: the roof is the body's own */
    const body = BF.hull(BF.solids(BF.roomPart(b), kit)[0].pts);
    for (const s of inside.solids.filter((x) => x.role !== 'roof')) {
      if (s.hull.verts.some((v) => !BF.inside(body, v, 1e-4))) { problems.push(`${b.id}: its room's ${s.role} (${s.mat}) stands outside the building's own walls`); break; }
    }
  }
  /* a sculpted model fills its hall: the game scales its walls to the hall's depth, so walls of another shape leave part of the plot empty
     (the first timber house was modelled at hut size and stood on half its plot). Same sum as docs/js/world.js sculptOf. */
  const heroSpec = b.hero && kit.heroes && kit.heroes.models && kit.heroes.models[b.hero];
  if (heroSpec && heroSpec.walls) {
    if (!inside) problems.push(`${b.id}: wears "${b.hero}" fitted by its walls, but has no hall with a door to fit them to - give it \`fit\` instead`);
    else {
      const r = inside.room, [ww, wd] = heroSpec.walls, sc = Math.min(r.d / wd, r.w / ww), fw = (ww * sc) / r.w, fd = (wd * sc) / r.d;
      if (fw < kit.heroes.fillMin || fd < kit.heroes.fillMin) problems.push(`${b.id}: its sculpted model "${b.hero}" (walls ${ww} x ${wd} m) fills only ${Math.round(fw * 100)}% x ${Math.round(fd * 100)}% of its ${r.w} x ${r.d} m hall - build the Blender model's walls to the hall's size (tools/blender/GUIDE.md), or change the built model to match it`);
    }
  }
  if (baseId) {
    /* the hand-over to the Blender print script: the base as it prints, and what the script needs to stand a model on it */
    const { buf: bb, hullTris } = stl(solids, cells, [b.name, sub.label], true);
    writeFileSync(join(baseDir, `${b.id}.base.stl`), bb);
    const mm = (v) => Math.round(v * 1e4) / 1e4;
    writeFileSync(join(baseDir, `${b.id}.spec.json`), JSON.stringify({
      id: b.id, hero: b.hero || null, heroSpec: heroSpec || null, mmPerM, hexMm, baseMm: kit.print.baseMm, footMm: kit.print.footMm, chamferMm: kit.print.chamferMm,
      minFeatureMm: kit.print.minFeatureMm, overhang: kit.overhang, cells, shape: sub.shape,
      room: inside ? { w: inside.room.w, d: inside.room.d, h: inside.room.h, at: inside.room.at, turn: inside.room.turn, doors: inside.room.doors } : null,
      /* where a model may stand: the top of the base, as half-planes n.(x,z) <= d in stage metres, one set per hexagon */
      tops: tops.map((t) => t.lines.map((l) => ({ n: l.n.map(mm), d: mm(l.d), inner: !!l.inner }))),
      baseHulls: hullTris,
      builtHeightM: round(Math.max(...solids.flatMap((s) => s.hull.verts.map((v) => v[1])))),
    }, null, 1));
    console.log(`print base: ${baseDir}/${b.id}.base.stl and .spec.json`);
    continue;
  }
  const { buf, tris, label: lab } = stl(solids, cells, [b.name, sub.label]);
  const top = Math.max(...solids.flatMap((s) => s.hull.verts.map((v) => v[1])));
  const room = inside ? { size: [inside.room.w, inside.room.d], high: round(inside.room.h), holds: Object.fromEntries(inside.wants.map((w) => [w.piece, w.n])), ...(inside.outside.length ? { inTheOpen: Object.fromEntries(inside.outside.map((w) => [w.piece, w.n])) } : {}) } : null;
  const path = join(OUT, `${b.id}.stl`), own = keptStl(path);
  index[b.id] = { shape: sub.shape, cells, heightM: round(top), heightMm: own ? own.heightMm : Math.round((top * mmPerM + kit.print.baseMm) * 10) / 10, triangles: own ? own.tris : tris, underside: { lines: lab.lines, letterMm: lab.heightMm }, room };
  if (own) kept.push(b.id); /* made from the Blender model: never overwritten, never stale */
  else if (check) { if (!existsSync(path) || !readFileSync(path).equals(buf)) { console.error(`stale: docs/models/buildings/${b.id}.stl`); stale++; } }
  else { writeFileSync(path, buf); written++; }
}
if (baseId) process.exit(problems.length ? (problems.forEach((p) => console.error('  x ' + p)), 1) : 0);
const idxText = `/* generated by tools/build-models.mjs - do not edit. Each building's footprint (its tile's cells, stage metres), its printed size, and its room on screen (null: no inside). */\nwindow.BuildingModels = ${JSON.stringify({ cellM: kit.cellM, mmPerM: round(mmPerM), hexMm, buildings: index })};\n`;
const idxPath = join(OUT, 'index.js');
if (check) { if (!existsSync(idxPath) || readFileSync(idxPath, 'utf8') !== idxText) { console.error('stale: docs/models/buildings/index.js'); stale++; } }
else writeFileSync(idxPath, idxText);

const missing = buildings.filter((b) => !b.model && subjects.has(b.id)).map((b) => b.id);
if (missing.length) problems.push(`no model yet: ${missing.join(', ')} - every building with a tile gets one`);
for (const p of problems) console.error(`  x ${p}`);
if (problems.length || stale) { console.error(`${problems.length} problem(s), ${stale} stale file(s)${stale ? ': run node tools/build-models.mjs' : ''}`); process.exit(1); }
const rooms = Object.values(index).filter((x) => x.room).length;
console.log(`models: ${Object.keys(index).length} buildings, ${mmPerM.toFixed(2)} mm to the stage metre, a cell ${hexMm} mm; ${rooms} with a room inside (on screen only)${check ? ', current' : `, ${written} STL written to docs/models/buildings/`}${kept.length ? `; ${kept.length} kept as made from the Blender model (${kept.join(', ')})` : ''}`);

if (args.includes('--proof')) await proof();

/** Every model, lit and lined, on one sheet: the page renders them with the world's own code. */
async function proof() {
  let chromium;
  try { ({ chromium } = await import('playwright')); } catch (e) {
    try {
      const { createRequire } = await import('node:module'), { execSync } = await import('node:child_process');
      ({ chromium } = createRequire(join(execSync('npm root -g').toString().trim(), 'x'))('playwright'));
    } catch (e2) { console.error('proof: playwright is not installed here; the models are built, only the photograph is skipped'); return; }
  }
  const dir = join(ROOT, 'docs/models/proofs');
  mkdirSync(dir, { recursive: true });
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 1600, height: 1400 } });
  await p.goto(`file://${join(ROOT, 'docs/models/proof.html')}`);
  await p.waitForFunction(() => window.proofDone === true, null, { timeout: 120000 });
  await p.screenshot({ path: join(dir, 'all.png'), fullPage: true });
  await b.close();
  console.log('proof: docs/models/proofs/all.png');
}
