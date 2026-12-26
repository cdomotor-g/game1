/*
 * nightsky.js - the sums of the Observatory's real night sky. Pure: no drawing, no page, nothing kept.
 *
 * Where every star, planet, the Moon and the Sun stand over a real place at a real moment; how the sky is laid flat on a
 * screen; how the telescope and its dome turn; when a thing is up tonight; and what an eclipse does, minute by minute.
 *
 * Stars are docs/world/sky/stars.js (J2000 places). The Sun, the Moon, the planets and Jupiter's moons are worked out by
 * Astronomy Engine (docs/world/vendor/astronomy.min.js, MIT). Words are data/nightsky.json, numbers data/components.json
 * world.observatory. tools/check-nightsky.mjs holds the answers against published ones.
 *
 * A direction here is [n, e, u]: north, east, up. Azimuth is from north through east. Angles are degrees unless said.
 * Bending of light by the air is left out: it only matters within a degree or so of the ground.
 */
(function (global) {
  'use strict';
  const D2R = Math.PI / 180, R2D = 180 / Math.PI, MIN = 60000, DAY = 86400000;
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const turn = (a) => ((a % 360) + 360) % 360, near = (a) => ((a + 540) % 360) - 180;      // 0..360, and -180..180
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const len = (a) => Math.hypot(a[0], a[1], a[2]), unit = (a) => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
  const mul = (M, v) => [dot(M[0], v), dot(M[1], v), dot(M[2], v)];
  const back = (M, v) => [M[0][0] * v[0] + M[1][0] * v[1] + M[2][0] * v[2], M[0][1] * v[0] + M[1][1] * v[1] + M[2][1] * v[2], M[0][2] * v[0] + M[1][2] * v[1] + M[2][2] * v[2]];
  const fromRaDec = (ra, dec) => [Math.cos(dec * D2R) * Math.cos(ra * D2R), Math.cos(dec * D2R) * Math.sin(ra * D2R), Math.sin(dec * D2R)];
  const toAltAz = (h) => ({ alt: Math.asin(clamp(h[2] / (len(h) || 1), -1, 1)) * R2D, az: turn(Math.atan2(h[1], h[0]) * R2D) });
  const fromAltAz = (alt, az) => [Math.cos(alt * D2R) * Math.cos(az * D2R), Math.cos(alt * D2R) * Math.sin(az * D2R), Math.sin(alt * D2R)];
  const apart = (a, b) => Math.atan2(len(cross(a, b)), dot(a, b)) * R2D;

  /* radii, kilometres. MOON_DARK is the smaller Moon used to time totality, because sunlight gets through the valleys on its edge (k = 0.272281, as NASA's eclipse tables use) */
  const KM = { Sun: 696000, Moon: 1737.4, Mercury: 2439.7, Venus: 6051.8, Mars: 3396.2, Jupiter: 71492, Saturn: 60268, Uranus: 25559, Neptune: 24764, Earth: 6378.137 };
  const MOON_DARK = 0.272281 * KM.Earth, AU = 149597870.7;
  const PLANETS = ['Mercury', 'Venus', 'Mars', 'Jupiter', 'Saturn', 'Uranus', 'Neptune'];

  /** `o`: A (Astronomy Engine), S (SkyStars), data (data/nightsky.json), spec (world.observatory). */
  function create(o) {
    const { A, S, data, spec } = o;
    const T = (ms) => A.MakeTime(new Date(ms)), obs = (p) => new A.Observer(p.lat, p.lon, p.m || 0);
    const eqj = (v) => [v.x, v.y, v.z];

    /* the stars once, as directions */
    const N = S.stars.length / 4, star = new Array(N);
    for (let i = 0; i < N; i++) star[i] = { i, v: fromRaDec(S.stars[i * 4], S.stars[i * 4 + 1]), mag: S.stars[i * 4 + 2], bv: S.stars[i * 4 + 3], name: '', bayer: '', con: '' };
    for (const [i, name, bayer, con] of S.names) Object.assign(star[i], { name, bayer, con });
    const byName = new Map(star.filter((s) => s.name).map((s) => [s.name, s]));
    const milky = []; for (let i = 0; i < S.milky.length; i += 3) milky.push({ v: fromRaDec(S.milky[i], S.milky[i + 1]), k: S.milky[i + 2] });
    const cons = Object.entries(S.constellations).map(([id, c]) => ({ id, latin: c.name, name: data.constellations[id] || c.name, rank: c.rank, v: fromRaDec(c.at[0], c.at[1]), lines: c.lines.map((l) => { const q = []; for (let i = 0; i < l.length; i += 2) q.push(fromRaDec(l[i], l[i + 1])); return q; }) }));
    const conOf = new Map(cons.map((c) => [c.id, c]));
    const figures = Object.fromEntries(Object.entries(data.figures).filter(([k]) => k[0] !== '$').map(([k, f]) => [k, { ...f, at: f.at.map((p) => fromRaDec(p[0], p[1])), legs: (f.legs || []).map((l) => l.map((p) => fromRaDec(p[0], p[1]))) }]));
    const targets = new Map(data.targets.map((t) => [t.id, t])), places = new Map(data.places.map((p) => [p.id, p]));

    /** The turn from the star map to this place's own sky at this moment: rows north, east, up. */
    function frame(ms, place) {
      const r = A.Rotation_EQJ_HOR(T(ms), obs(place)).rot, col = (k) => [r[0][k], r[1][k], r[2][k]], w = col(1);
      return [col(0), [-w[0], -w[1], -w[2]], col(2)];
    }
    /** Where the Sun, the Moon or a planet is from this place: { v (star map direction), km, deg (how wide it looks) }. */
    function body(name, ms, place) {
      const e = A.Equator(name, T(ms), obs(place), false, true), km = e.dist * AU;
      return { v: unit(eqj(e.vec)), km, deg: 2 * Math.asin(KM[name] / km) * R2D };
    }
    const magOf = (name, ms) => A.Illumination(name, T(ms)).mag;
    /** Every wanderer at once. */
    function wanderers(ms, place) {
      const out = {};
      for (const b of ['Sun', 'Moon', ...PLANETS]) { out[b] = body(b, ms, place); out[b].mag = b === 'Sun' ? -26.7 : magOf(b, ms); }
      return out;
    }
    /** Which way a body's north pole and its zero meridian point (star map), so its face can be drawn the right way round. */
    function axis(name, ms) {
      const x = A.RotationAxis(name, T(ms)), n = unit(eqj(x.north)), node = unit(cross([0, 0, 1], n)), q = cross(n, node), w = x.spin * D2R;
      return { n, zero: unit([node[0] * Math.cos(w) + q[0] * Math.sin(w), node[1] * Math.cos(w) + q[1] * Math.sin(w), node[2] * Math.cos(w) + q[2] * Math.sin(w)]) };
    }
    /** Jupiter's four big moons as directions, with whether each is behind the planet. */
    function jupiterMoons(ms, place) {
      const J = A.Equator('Jupiter', T(ms), obs(place), false, true), c = eqj(J.vec), late = T(ms - J.dist * 499004.784), m = A.JupiterMoons(late), d = unit(c);
      return ['io', 'europa', 'ganymede', 'callisto'].map((k) => {
        const r = [m[k].x, m[k].y, m[k].z], off = r.map((x, i) => x - d[i] * dot(r, d)), hid = len(off) * AU < KM.Jupiter;
        return { id: k, name: k[0].toUpperCase() + k.slice(1), v: unit([c[0] + r[0], c[1] + r[1], c[2] + r[2]]), behind: hid && dot(r, d) > 0, front: hid && dot(r, d) <= 0 };
      });
    }

    /* ---- eclipses */
    /** How the Sun and the Moon lie on each other from here: degrees apart, their half widths, and the share of the Sun that is hidden. */
    function cover(ms, place) {
      const s = body('Sun', ms, place), m = body('Moon', ms, place), sep = apart(s.v, m.v), rs = s.deg / 2, rm = m.deg / 2, dark = Math.asin(MOON_DARK / m.km) * R2D;
      let share = 0;
      if (sep < rs + rm) {
        if (sep <= Math.abs(rm - rs)) share = rm >= rs ? 1 : (rm * rm) / (rs * rs);
        else { const a = Math.acos(clamp((sep * sep + rs * rs - rm * rm) / (2 * sep * rs), -1, 1)), b = Math.acos(clamp((sep * sep + rm * rm - rs * rs) / (2 * sep * rm), -1, 1)); share = (rs * rs * (a - Math.sin(2 * a) / 2) + rm * rm * (b - Math.sin(2 * b) / 2)) / (Math.PI * rs * rs); }
      }
      return { sep, rs, rm, share, total: sep <= dark - rs, bite: rs + rm - sep, darkBy: dark - rs - sep };
    }
    const cross0 = (f, a, b) => { let fa = f(a); for (let i = 0; i < 34; i++) { const m = (a + b) / 2, fm = f(m); if ((fm > 0) === (fa > 0)) { a = m; fa = fm; } else b = m; } return (a + b) / 2; };
    /** The Sun's eclipse nearest a moment as it is seen from here: first bite, all dark, most covered, last bite. Null when nothing is covered. */
    function sunEclipse(near0, place) {
      const f = (ms) => cover(ms, place).sep; let best = near0, bd = 99;
      for (let k = -300; k <= 300; k += 5) { const d = f(near0 + k * MIN); if (d < bd) { bd = d; best = near0 + k * MIN; } }
      let a = best - 6 * MIN, b = best + 6 * MIN; for (let i = 0; i < 44; i++) { const p = a + (b - a) / 3, q = b - (b - a) / 3; if (f(p) < f(q)) b = q; else a = p; }
      const most = (a + b) / 2, c = cover(most, place); if (c.bite <= 0) return null;
      const bite = (ms) => cover(ms, place).bite, dark = (ms) => cover(ms, place).darkBy;
      const e = { kind: 'sun', from: cross0(bite, most - 150 * MIN, most), most, to: cross0(bite, most, most + 150 * MIN), share: c.share, total: c.total, darkFrom: null, darkTo: null, darkS: 0 };
      if (c.total) { e.darkFrom = cross0(dark, most - 9 * MIN, most); e.darkTo = cross0(dark, most, most + 9 * MIN); e.darkS = (e.darkTo - e.darkFrom) / 1000; }
      return e;
    }
    /** The Moon's eclipse after a moment (the same everywhere it is up). */
    function moonEclipse(after) {
      const e = A.SearchLunarEclipse(T(after)), most = e.peak.date.getTime(), h = (m) => m * MIN;
      return { kind: 'moon', type: e.kind, most, from: most - h(e.sd_partial), to: most + h(e.sd_partial), total: e.sd_total > 0, darkFrom: e.sd_total > 0 ? most - h(e.sd_total) : null, darkTo: e.sd_total > 0 ? most + h(e.sd_total) : null, darkS: e.sd_total * 120, share: e.obscuration };
    }
    const eclipse = (x) => (x.kind === 'moon' ? moonEclipse(Date.parse(x.near) - DAY) : sunEclipse(Date.parse(x.near), places.get(x.place)));
    /** The next eclipse worth staying up for that can be seen from here: at least half covered, and up. */
    function nextEclipse(after, place) {
      let sun = null, moon = null, t = after;
      for (let i = 0; i < 14 && !sun; i++) { const e = A.SearchLocalSolarEclipse(T(t), obs(place)), m = e.peak.time.date.getTime(); if (e.obscuration > 0.5 && e.peak.altitude > 3) sun = sunEclipse(m, place); t = m + 10 * DAY; }
      t = after;
      for (let i = 0; i < 14 && !moon; i++) { const e = moonEclipse(t); if (e.share > 0.5 && height(targets.get('moon'), e.most, place) > 8) moon = e; t = e.most + 10 * DAY; }
      return [sun, moon].filter(Boolean).sort((a, b) => a.most - b.most)[0] || null;
    }
    /** The Earth's shadow where the Moon is: the Moon's middle from the shadow's middle as star map kilometres, and how wide the dark and the half dark are there. */
    function shadow(ms) {
      const s = eqj(A.GeoVector('Sun', T(ms), true)).map((x) => x * AU), m = eqj(A.GeoMoon(T(ms))).map((x) => x * AU), ax = unit(s.map((x) => -x)), along = dot(m, ax), ds = len(s), R = KM.Earth * 1.01;
      return { ax, off: m.map((x, i) => x - ax[i] * along), ahead: along > 0, dark: R - (along * (KM.Sun - KM.Earth)) / ds, half: R + (along * (KM.Sun + KM.Earth)) / ds };
    }

    /* ---- what is up, and when */
    /** Where to point for a constellation: the middle of its bright stars, which is not always the middle of its lines. Orion's is by the belt. */
    function aim(c) {
      if (c.aim) return c.aim; const seen = new Set(); let sum = [0, 0, 0];
      for (const l of c.lines) for (const p of l) { let best = null, d = 0.999995; for (const x of star) { const q = dot(p, x.v); if (q > d) { d = q; best = x; } } if (best && !seen.has(best.i)) { seen.add(best.i); const w = 10 ** (-0.3 * best.mag); sum = [sum[0] + best.v[0] * w, sum[1] + best.v[1] * w, sum[2] + best.v[2] * w]; } }
      return (c.aim = seen.size > 1 ? unit(sum) : c.v);
    }
    /** Where a target is on the star map. */
    function whereOf(t, ms, place) {
      if (t.v) return t.v;
      if (t.body) return body(t.body, ms, place).v;
      if (t.kind === 'constellation') return aim(conOf.get(t.con));
      if (t.kind === 'star') return byName.get(t.star).v;
      return fromRaDec(t.ra, t.dec);
    }
    const height = (t, ms, place) => toAltAz(mul(frame(ms, place), whereOf(t, ms, place))).alt;
    const sunHeight = (ms, place) => height({ body: 'Sun' }, ms, place);
    /** The night at a moment, or the next one: { from, to } with the Sun `down` degrees under the ground, or null in a summer with no dark. */
    function night(ms, place, down = spec.sky.darkDeg) {
      const f = (x) => sunHeight(x, place) + down, STEP = 20 * MIN; let a = ms;
      if (f(a) >= 0) { let n = 0; while (f(a) >= 0) { a += STEP; if (++n > 90) return null; } a = cross0(f, a - STEP, a); } else { let n = 0, b = a; while (f(b) < 0) { b -= STEP; if (++n > 90) return null; } a = cross0(f, b, b + STEP); }
      let z = a + STEP, n = 0; while (f(z) < 0) { z += STEP; if (++n > 90) return null; }
      return { from: a, to: cross0(f, z - STEP, z) };
    }
    /** The moment to open the dome on: now, if it is dark; otherwise tonight, once it is. */
    function tonight(ms, place) { const n = night(ms, place); if (!n) return ms; return ms >= n.from && ms <= n.to ? ms : n.from + spec.sky.settleMin * MIN; }
    /** When a target stands highest in the night of `ms`, and how high: { at, alt }. */
    function bestTonight(t, ms, place) {
      const n = night(ms, place) || { from: ms, to: ms + 6 * 60 * MIN }; let best = { at: n.from, alt: -90 };
      for (let x = n.from; x <= n.to; x += 10 * MIN) { const h = height(t, x, place); if (h > best.alt) best = { at: x, alt: h }; }
      return best;
    }
    /** What the logbook says of a thing not found yet: up now, up later tonight (from when), a month to look in, or never from here. */
    /** Does a thing that never climbs clear of the trees still come over the edge of the ground at some hour? */
    function skims(t, ms, place) { for (let x = 0; x < DAY; x += 10 * MIN) if (height(t, ms + x, place) > 0.5) return true; return false; }
    function whenUp(t, ms, place) {
      if (t.kind === 'sun-eclipse' || t.kind === 'moon-eclipse') return { state: 'time' };
      const low = spec.sky.lowDeg; if (height(t, ms, place) > low && sunHeight(ms, place) < -6) return { state: 'up' };
      const n = night(ms, place); if (n) for (let x = Math.max(ms, n.from); x <= n.to; x += 10 * MIN) if (height(t, x, place) > low) return { state: 'later', at: x };
      /* a planet wanders, so it has no season: the next evening or morning it is clear of the Sun */
      if (t.kind === 'planet') { for (let d = 1; d < 500; d += 3) { const nn = night(ms + d * DAY, place); if (nn) for (const x of [nn.from, nn.to]) if (height(t, x, place) > low) return { state: 'season', at: x, next: true }; } }
      let best = { alt: -90, at: ms }; for (let d = 15; d < 365; d += 15) { const nn = night(ms + d * DAY, place); if (!nn) continue; const x = nn.from + 90 * MIN, h = height(t, x, place); if (h > best.alt) best = { alt: h, at: x }; }
      return best.alt > low ? { state: 'season', at: best.at } : { state: 'never', skims: skims(t, ms, place) };
    }

    /* ---- the telescope: it leans on its cradle, turns, and carries the slit of the dome round with it */
    function scope(at) {
      const K = spec.scope, s = { alt: 40, az: 90, dome: 90, vTilt: 0, vTurn: 0, zoom: 'eye', deg: spec.eyepieces.eye.deg, follow: true, hold: null, going: null, c: { tilt: 0, turn: 0 }, ...at };
      s.dome = s.az;
      /** One step: dt seconds, M the frame now. Returns true while anything moves. */
      s.step = (dt, M) => {
        const was = [s.alt, s.az, s.dome, s.deg], want = spec.eyepieces[s.zoom] ? s.zoomTo || spec.eyepieces[s.zoom].deg : s.deg;
        s.deg += (want - s.deg) * (1 - Math.exp(-dt * K.zoomPerS)); if (Math.abs(want - s.deg) < want * 0.002) s.deg = want;
        const ease = 1 - Math.exp(-dt / K.gatherS), fine = clamp(s.deg / spec.eyepieces.eye.deg, 0.004, 1.2);
        s.vTilt += (s.c.tilt * K.tiltDegPerS * fine - s.vTilt) * ease; s.vTurn += (s.c.turn * K.turnDegPerS * fine - s.vTurn) * ease;
        const hand = Math.abs(s.c.tilt) + Math.abs(s.c.turn) > 0.01 || Math.abs(s.vTilt) + Math.abs(s.vTurn) > 0.002 * fine;
        if (s.going) {
          const to = s.going.at(M), h = toAltAz(to), dz = near(h.az - s.az), da = h.alt - s.alt, d = Math.hypot(dz * Math.cos(s.alt * D2R), da);
          const k = Math.min(1, Math.max(1 - Math.exp(-dt * K.goPerS), (dt * K.goMinDegPerS) / (d || 1)));
          s.az = turn(s.az + dz * k); s.alt += da * k; s.hold = null;
          if (k === 1 || d < Math.min(0.02, s.deg * 0.002)) { s.az = h.az; s.alt = h.alt; const done = s.going; s.going = null; if (s.follow) s.hold = back(M, fromAltAz(s.alt, s.az)); if (done.then) done.then(); }
        } else if (hand) {
          s.alt += s.vTilt * dt; s.az = turn(s.az + (s.vTurn * dt) / Math.max(0.25, Math.cos(s.alt * D2R))); s.hold = null;
        } else if (s.follow) {
          if (!s.hold) s.hold = back(M, fromAltAz(s.alt, s.az));
          const h = toAltAz(mul(M, s.hold)); s.alt = h.alt; s.az = h.az;
        } else s.hold = null;
        s.alt = clamp(s.alt, K.lowDeg, 90);
        const lag = near(s.az - s.dome), most = K.domeDegPerS * dt; s.dome = turn(s.dome + clamp(lag, -most, most) * (Math.abs(lag) < 0.05 ? 1 : 0.9));
        return Math.abs(was[0] - s.alt) + Math.abs(near(was[1] - s.az)) + Math.abs(near(was[2] - s.dome)) + Math.abs(was[3] - s.deg) > 1e-5;
      };
      /** Swing round to something: `at` gives its [n, e, u] for the frame it is handed. */
      s.goTo = (where, then) => { s.going = { at: typeof where === 'function' ? where : (M) => mul(M, where), then }; };
      s.nudge = (dAlt, dAz) => { s.going = null; s.hold = null; s.alt = clamp(s.alt + dAlt, K.lowDeg, 90); s.az = turn(s.az + dAz); };
      return s;
    }

    /* ---- the sky laid flat: a stereographic view, so shapes keep their shape */
    /** `cy` is how far down the screen the ring is. Gives put([n,e,u]) -> {x, y, z} (z > 0 in front) and look(x, y) -> [n,e,u]. */
    function view(s, W, H, cy, cxAt) {
      const a = s.alt * D2R, z = s.az * D2R, d = fromAltAz(s.alt, s.az), r = [-Math.sin(z), Math.cos(z), 0], u = [-Math.sin(a) * Math.cos(z), -Math.sin(a) * Math.sin(z), Math.cos(a)];
      const k = Math.sqrt(W * H) / (2 * Math.tan((s.deg * D2R) / 4)), cx = cxAt === undefined ? W / 2 : cxAt, y0 = cy === undefined ? H / 2 : cy;
      return {
        k, W, H, cx, cy: y0, d, r, u, perDeg: (k / 2) * D2R,
        put(v) { const zz = dot(v, d), q = k / Math.max(1e-4, 1 + zz); return { x: cx + q * dot(v, r), y: y0 - q * dot(v, u), z: zz }; },
        look(x, y) { const X = (x - cx) / k, Y = (y0 - y) / k, q = X * X + Y * Y, f = 2 / (1 + q), c = f - 1; return unit([d[0] * c + (r[0] * X + u[0] * Y) * f, d[1] * c + (r[1] * X + u[1] * Y) * f, d[2] * c + (r[2] * X + u[2] * Y) * f]); },
      };
    }

    /** Which of the 88 constellations a star map direction is in. */
    const conAt = (v) => { const h = toAltAz(v); return conOf.get(A.Constellation(h.az / 15, h.alt).symbol) || null; };
    /** The pole of the sky you can see from here, and the ground straight under it. */
    const pole = (place) => (place.lat < 0 ? fromRaDec(0, -90) : fromRaDec(0, 90));
    /** A place's own clock: { date, time, hour, month }. Before clocks were agreed (`solar`) it is by the Sun; a town with no zone goes by its longitude. */
    function clockNew(ms, place) {
      const f = (z, x) => new Intl.DateTimeFormat('en-AU', { timeZone: z, ...x }).format(new Date(ms + (z === 'UTC' ? (place.solar ? (place.lon / 15) * 3600000 : Math.round(place.lon / 15) * 3600000) : 0)));
      const y = new Date(ms).getUTCFullYear(), z = place.tz && y > 1900 ? place.tz : 'UTC';
      return { date: f(z, { day: 'numeric', month: 'short', year: 'numeric' }), time: f(z, { hour: 'numeric', minute: '2-digit', hour12: true }).replace(/\s/g, ' ').toLowerCase(), month: f(z, { month: 'long' }), day: f(z, { day: 'numeric', month: 'short' }) };
    }
    /** The same, with the day by the calendar of its time: before 15 October 1582 that was the Julian one, so Columbus's eclipse is on 29 February. */
    function clock(ms, place) {
      if (ms >= Date.UTC(1582, 9, 15)) return clockNew(ms, place);
      const c = Math.floor(new Date(ms).getUTCFullYear() / 100); return { ...clockNew(ms - (c - Math.floor(c / 4) - 2) * 86400000, place), time: clockNew(ms, place).time };
    }
    /** The moment it is `hour` o'clock (by the place's own clock) on a day written YYYY-MM-DD. */
    function clockAt(on, hour, place) {
      const want = Date.parse(`${on}T00:00:00Z`) + hour * 3600000; let ms = want - (place.lon / 15) * 3600000;
      if (!place.tz) return want - Math.round(place.lon / 15) * 3600000;
      for (let i = 0; i < 3; i++) { const p = Object.fromEntries(new Intl.DateTimeFormat('en-GB', { timeZone: place.tz, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hour12: false }).formatToParts(new Date(ms)).map((x) => [x.type, x.value])); ms += want - Date.UTC(p.year, p.month - 1, p.day, p.hour % 24, p.minute) ; ms = Math.round(ms / MIN) * MIN; }
      return ms;
    }

    return { data, spec, star, byName, milky, cons, conOf, figures, targets, places, frame, body, wanderers, axis, jupiterMoons, cover, sunEclipse, moonEclipse, eclipse, nextEclipse, shadow, whereOf, height, sunHeight, night, tonight, bestTonight, whenUp, scope, view, conAt, pole, clock, clockAt, magOf };
  }

  /** Whether the Observatory's own room is switched on: for everybody (`live`), or on this screen (?observatory=on). */
  function on(spec) {
    let q = null; try { q = new URLSearchParams(global.location.search).get('observatory'); } catch (e) { /* no page */ }
    return q ? q === 'on' : !!(spec && spec.live);
  }

  global.NightSky = { create, on, math: { dot, cross, unit, len, mul, back, apart, near, turn, clamp, fromRaDec, fromAltAz, toAltAz }, KM, PLANETS };
})(typeof window !== 'undefined' ? window : globalThis);
