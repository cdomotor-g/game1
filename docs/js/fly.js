/**
 * Flying your own trader's airship: the wind, the height, the engine, the helm, the ground crew's rope, and the views.
 * The airship's answer to docs/js/drive.js, kept to the same shape so the page asks both the same things.
 *
 * Looks and feel only. The trip is the order you gave: every day's line you pass is the same night the table turns when
 * you wait, so however you fly, a trip takes the days it always took. Every number is data/components.json `world.fly`;
 * the words are data/tutorial.json `wayfinding.fly`. On since the designer approved it (`live`; ?fly=off turns it off).
 *
 * `run` is the flying with no picture in it (tools/check-fly.mjs flies every route with it). It works on a flat chart:
 * `u` metres along the road from where the trip starts, `w` metres to the right of it, `psi` the heading (0 along the
 * road, + to the right). `stage` puts that chart into the 3D world.
 */
(function (global) {
  'use strict';

  const clamp = (v, a, b) => (v < a ? a : v > b ? b : v), mix = (a, b, t) => a + (b - a) * t, wrap = (a) => { a %= Math.PI * 2; return a > Math.PI ? a - Math.PI * 2 : a < -Math.PI ? a + Math.PI * 2 : a; };
  const DEG = Math.PI / 180;
  const CREWS = ['me', 'mate', 'crew'], VIEWS = ['helm', 'over', 'outside'];
  const settings = () => { const D = global.GameData; return (((D && D.raw.components.world) || {}).fly) || {}; };
  /** Is flying switched on? data says so, and the address can ask for it (?fly=on) or refuse it (?fly=off). */
  function on() { const q = new RegExp('[?&]fly=(on|off)').exec((global.location && global.location.search) || ''); return q ? q[1] === 'on' : !!settings().live; }

  /** A number from words, the same every time, so a trip has the same wind however often you take it up. */
  function hash(s) { let h = 2166136261; for (const c of String(s)) { h ^= c.charCodeAt(0); h = Math.imul(h, 16777619); } h ^= h >>> 13; h = Math.imul(h, 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
  /** The wind on day `day` of a trip (0 is the first): one face of the die in data/travel.json wind. */
  function windOf(spec, seed, day) {
    const face = 1 + Math.floor(hash(`${seed}|${day}`) * 6), kinds = spec.wind.kinds, kind = Object.keys(kinds).find((k) => kinds[k].faces.includes(face)) || 'fair';
    return { face, kind, along: kinds[kind].along, cross: kinds[kind].cross * (hash(`${seed}|${day}|side`) < 0.5 ? -1 : 1) };
  }

  /**
   * One trip. `o`: tp, along(tp, legs) -> hexes, legs (already flown), start { u, w, psi, cup } (cup true: it starts on a
   * mast), target { u, w, h } the far mast's cup, spec, seed, sweeps (rowed), heading (the way the wind stands at the masts,
   * a chart heading a moored ship points along), wind(day) to say what the wind is (else thrown from the seed).
   */
  function run(o) {
    const S = o.spec, M = S.move, Lf = S.lift, W = S.wind, K = S.mast, tp = o.tp, T = o.target, A = o.start;
    const span = Math.max(1, T.u), h0 = o.along(tp, o.legs), day = () => clamp(tp.total - tp.legsLeft, 0, tp.total - 1);
    const windOn = o.wind || ((d) => windOf(S, o.seed || '', d));
    const r = {
      tp, spec: S, u: A.u + (span - A.u) * (h0 / tp.n), w: h0 ? 0 : A.w, psi: h0 ? 0 : A.psi, h: A.cup && !h0 ? A.h : Lf.startM, trim: 0, vh: 0, v: 0, turn: 0,
      c: { engine: 0, back: false, wheel: 0, gas: false, row: false }, bags: o.bags === undefined ? Lf.bags : o.bags, crew: 'crew', moored: !!A.cup && !h0, off: 0, winch: null, arrived: false, hit: 0, bumps: 0, soft: null, still: 0,
      bagsAll: o.bags === undefined ? Lf.bags : o.bags, T, best: 0, breath: 1, blown: false, air: { along: 0, cross: 0, kind: 'fair' }, over: { u: 0, w: 0 }, heard: [], round: 0,
    };
    r.trim = Math.max(r.h, Lf.startM); r.best = h0 ? r.u : 0;
    { const w = windOn(day()); r.air = { along: w.along, cross: w.cross, kind: w.kind }; }
    const say = (id) => { if (r.heard.length < 6) r.heard.push(id); };
    r.togo = () => Math.max(0, Math.hypot(T.u - r.u, T.w - r.w));
    r.hexes = () => (r.arrived ? tp.n : tp.n * clamp(r.best / span, 0, 1) * 0.9999);
    r.last = (trip) => trip.legsLeft <= 1;
    r.due = (trip) => { const done = trip.total - trip.legsLeft; return r.last(trip) ? r.arrived : r.hexes() >= Math.min(o.along(trip, done + 1), tp.n * 0.999) - 1e-6; };
    const nearMast = () => Math.min(Math.hypot(r.u - A.u, r.w - A.w) + (A.cup || A.eased ? 0 : 1e6), r.togo());
    /** The wind where the ship is: weaker low down, stronger high up, dropping round a mast. */
    r.wind = (h) => {
      const H = h === undefined ? r.h : h, low = H < W.midM ? mix(W.lowTimes, 1, clamp((H - W.lowM) / (W.midM - W.lowM), 0, 1)) : mix(1, W.highTimes, clamp((H - W.midM) / (W.highM - W.midM), 0, 1));
      const ease = mix(W.easeTo, 1, clamp((nearMast() - 12) / W.easeM, 0, 1)), g = 1 + W.gust * Math.sin(r.still * Math.PI * 2 / W.gustS) * Math.sin(r.still * 0.37 + 1);
      return { along: r.air.along * low * ease * g, cross: r.air.cross * low * ease * g, kind: r.air.kind, times: low };
    };
    /** Can the ground crew catch the rope from here? '' when they can, else what is wrong: 'far', 'high', 'fast'. */
    r.catchable = () => { if (r.togo() > K.reachM) return 'far'; if (r.h - T.h > K.overM) return 'high'; return Math.hypot(r.over.u, r.over.w) > K.mps ? 'fast' : ''; };
    r.rope = () => {
      if (r.moored) { r.moored = false; r.off = 0.01; r.trim = Math.max(r.trim, Lf.startM); r.still = 0; say('rope'); return true; }
      if (r.winch || r.arrived || r.catchable()) return false;
      r.soft = Math.hypot(r.over.u, r.over.w); r.winch = { t: 0 }; r.c.engine = 0; r.c.back = false; r.c.row = false; say('rope'); return true;
    };
    r.bag = () => { if (r.bags <= 0 || r.winch || r.moored) return false; r.bags--; r.trim = Math.min(Lf.ceilingM, r.trim + Lf.bagM); say('bag'); return true; };
    r.back = (v) => { r.c.back = v === undefined ? !r.c.back : !!v; return r.c.back; };
    r.setCrew = (k) => { r.crew = k; };

    /** What the crew would do with the helm, and the mate with the height. */
    function height() {
      const C = S.crew, wd = r.air.along, d = r.togo(), want = d < C.approachM ? mix(T.h + 2, C.lowM, clamp((d - 25) / (C.approachM - 25), 0, 1)) : wd < -1 ? C.lowM : wd > 1 ? C.highM : C.midM;
      if (r.trim > want + 1.2) r.c.gas = true; else if (r.trim < want - Lf.bagM * 0.7 && r.bags > S.crew.keepBags && d > C.approachM) r.bag();
      if (r.trim <= want) r.c.gas = false;
    }
    function helm() {
      if (r.moored) { if (r.still > 1.5) r.rope(); return; }
      const wd = r.wind(), du = T.u - r.u, dw = T.w - r.w, d = Math.hypot(du, dw);
      /* steer for a point on the road ahead, or for the mast once it is near */
      const ahead = clamp(d * 0.6, 12, 45), gu = d < 90 ? du : ahead, gw = d < 90 ? dw : (r.u > span - 120 ? T.w * clamp((r.u - span + 200) / 110, 0, 1) : 0) - r.w, gl = Math.hypot(gu, gw) || 1, eu = gu / gl, ew = gw / gl;
      const top = M.topMps * (o.sweeps ? 0.92 : 1), want = clamp((d - 4) * 0.12, 0.6, top), head = wd.along * eu + wd.cross * ew, side = -wd.along * ew + wd.cross * eu;       // the wind along the line wanted, and across it
      const need = clamp(want - head, 0.6, top), course = Math.atan2(ew, eu), crab = Math.asin(clamp(-side / Math.max(need, Math.abs(side) + 0.4), -0.92, 0.92));
      const err = wrap(course + crab - r.psi);
      r.c.wheel = clamp(err * 2.6 - r.turn * 1.4, -1, 1);
      const turned = Math.abs(err) > 1.2 ? 0.35 : 1;
      r.c.back = false; r.c.engine = clamp((Math.hypot(need, d < 30 ? 0 : side) * turned) / top, 0.05, 1);
      const along = r.over.u * eu + r.over.w * ew;
      if (d < 40 && along > want + 1.4 && r.v > 0.8) { r.c.back = true; r.c.engine = 0.7; }
      if (o.sweeps) r.c.row = !r.blown && along < want - 1.5 && r.breath > 0.25;
      if (!r.catchable() && (Math.hypot(r.over.u, r.over.w) < K.stars[0] * 0.8 || d < 4 || (d < 11 && along < 0))) r.rope();
    }

    function sub(dt) {
      r.still += dt;
      { const w = windOn(day()), k = Math.min(1, dt / W.settleS); r.air.along += (w.along - r.air.along) * k; r.air.cross += (w.cross - r.air.cross) * k; r.air.kind = w.kind; }
      if (r.arrived) return;
      if (r.crew !== 'me') height();
      if (r.crew === 'crew') helm();
      if (r.moored) { if (r.c.engine > 0.08) r.rope(); else { r.u = A.u; r.w = A.w; r.psi = A.psi; r.h = A.h; r.v = 0; r.over = { u: 0, w: 0 }; return; } }
      /* the crew hauls it down onto the cup, and it swings to the wind as it comes */
      if (r.winch) {
        r.winch.t += dt; r.c.engine = 0; r.c.gas = false; r.v *= Math.exp(-dt / 0.8);
        const du = T.u - r.u, dw = T.w - r.w, dh = T.h - r.h, d = Math.hypot(du, dw, dh), go = Math.min(d, K.winchMps * clamp(d / 3 + 0.25, 0.25, 1) * Math.min(1, r.winch.t) * dt), a = wrap((o.heading === undefined ? r.psi : o.heading) - r.psi), tw = clamp(a, -K.winchTurnDegPerS * DEG * dt, K.winchTurnDegPerS * DEG * dt) * clamp(1.4 - d / K.reachM, 0.15, 1);
        if (d > 1e-4) { r.u += du / d * go; r.w += dw / d * go; r.h += dh / d * go; }
        r.psi = wrap(r.psi + tw); r.turn = 0; r.over = { u: du / (d || 1) * go / dt, w: dw / (d || 1) * go / dt }; r.trim = r.h;
        if (d < 0.05 && Math.abs(a) < 0.03) { r.u = T.u; r.w = T.w; r.h = T.h; r.arrived = true; r.over = { u: 0, w: 0 }; r.v = 0; }
        r.best = Math.max(r.best, r.u); return;
      }
      if (r.off) r.off += dt;
      /* engine and oars */
      const rowing = !!(o.sweeps && r.c.row && !r.blown);
      r.breath = clamp(r.breath + (rowing ? -dt / M.rowS : dt / M.restS), 0, 1); if (r.breath <= 0) r.blown = true; if (r.breath > 0.5) r.blown = false;
      const push = M.topMps * r.c.engine * (r.c.back ? -M.backTimes : 1) + (rowing ? M.rowMps : 0);
      r.rowing = rowing; r.v += (push - r.v) * Math.min(1, dt / M.engineS);
      /* the helm: it answers best with way on */
      const bite = M.steerFrom + (1 - M.steerFrom) * clamp(Math.abs(r.v) / M.steerFullMps, 0, 1);
      r.turn += (r.c.wheel * M.turnDegPerS * DEG * bite * (r.v < -0.5 ? -1 : 1) - r.turn) * Math.min(1, dt / M.turnS);
      r.psi = wrap(r.psi + r.turn * dt);
      /* height: it rides where it is light enough to, and its trail rope holds it up off a mast */
      if (r.c.gas) r.trim -= Lf.gasMps * dt;
      const close = r.togo(), floor = close < Lf.nearMastM ? mix(T.h + Lf.mastOverM, Lf.trailM, clamp((close - Lf.nearMastM * 0.7) / (Lf.nearMastM * 0.3), 0, 1)) : Lf.trailM;
      r.trim = clamp(r.trim, floor, Lf.ceilingM);
      const vh = clamp((r.trim - r.h) / Lf.climbS, -Lf.climbMps, Lf.climbMps); r.vh += (vh - r.vh) * Math.min(1, dt / 0.8); r.h = Math.max(r.h + r.vh * dt, Math.min(r.h, floor));
      /* over the ground: its own way and the wind's, and a push back to the road when it strays */
      const wd = r.wind(), cast = r.off ? clamp(r.off / 4, 0, 1) : 1, G = S.way;
      let vu = r.v * Math.cos(r.psi) + wd.along * cast, vw = r.v * Math.sin(r.psi) + wd.cross * cast;
      const nearT = clamp(1 - (span - r.u) / G.nearMastM, 0, 1), nearA = A.cup ? clamp(1 - r.u / G.nearMastM, 0, 1) : 0, half = (side) => { let m = G.halfM; for (const [k, x] of [[nearT, T.w], [nearA, A.w]]) if (k > 0 && Math.sign(x) === side) m = Math.max(m, mix(G.halfM, Math.abs(x) + 40, k)); return m; };
      const lim = half(Math.sign(r.w) || 1), out = (Math.abs(r.w) - lim) / 14; r.stray = clamp(out, 0, 1); if (out > 0) vw -= Math.sign(r.w) * G.pushMps * clamp(out, 0, 1.4);
      const past = (r.u - span - G.pastM) / 14, back = (-r.u - 45) / 14; if (past > 0) vu -= G.pushMps * clamp(past, 0, 1.6); if (back > 0) vu += G.pushMps * clamp(back, 0, 1.6);
      r.over = { u: vu, w: vw };
      { const n = (o.noseM || 0) * r.turn; r.u += (vu - Math.sin(r.psi) * n) * dt; r.w += (vw + Math.cos(r.psi) * n) * dt; }      // it turns about its middle, and the chart follows its nose r.best = Math.max(r.best, r.u);
      if (r.off > 6) r.off = 0;
      /* into the far mast too fast */
      r.sore = Math.max(0, (r.sore || 0) - dt); const sp = Math.hypot(vu, vw);
      if (!r.sore && r.togo() < K.touchM && Math.abs(r.h - T.h) < 2.5 && sp > K.bumpMps) { r.bumps++; r.hit = Math.max(r.hit, sp); r.sore = 4; r.v *= -0.4; say('bump'); }
    }
    r.step = (dt) => { let left = Math.min(dt, 0.25); while (left > 1e-6) { const d = Math.min(left, 0.034); sub(d); left -= d; } };
    r.score = () => { const s = r.soft || 0, stars = r.bumps ? 1 : s <= K.stars[0] ? 3 : s <= K.stars[1] ? 2 : 1; return { stars, say: r.bumps ? 'bumped' : ['', 'hard', 'fair', 'soft'][stars] }; };
    return r;
  }

  /* ---------------------------------------------------------------- in the world */

  /** What the panel draws: the ship's numbers, and the wind low down, here and high up. */
  function stateOf(r, spec, o) {
    const wd = r.wind(), low = r.wind(spec.lift.trailM), high = r.wind(spec.lift.ceilingM - 6); return { v: r.v, over: Math.hypot(r.over.u, r.over.w), along: r.over.u, h: r.h, trim: r.trim, engine: r.c.engine, back: r.c.back, wheel: r.c.wheel, gas: r.c.gas, row: r.c.row, breath: r.breath, blown: r.blown, bags: r.bags, bagsAll: r.bagsAll, crew: r.crew, view: o.view, togo: r.togo(), mast: Math.atan2(r.T.w - r.w, r.T.u - r.u), psi: r.psi, moored: r.moored, winch: !!r.winch, arrived: r.arrived, bumps: r.bumps, catchable: r.catchable(), stray: r.stray || 0, wind: wd, low, high, sweeps: !!o.sweeps, hexes: r.hexes(), topMps: spec.move.topMps, ceilingM: spec.lift.ceilingM, floorM: spec.lift.trailM, cupM: r.T.h };
  }

  /**
   * Where the town at a trip's far end stands: past the mast, on the road, its buildings in rings round its middle the way a
   * town grows, each on the next clear spot. Pure, so tools/check-fly.mjs walks it for every place and every wind.
   * q: { sizes: [how far each building reaches from its middle, m], mast: { x, z, hangar }, berthM (how far a moored ship
   * lies from the mast), road (half its width), spec (world.fly.town), wet(x, z) }; the road comes in from +z along x = 0.
   * -> { c: { x, z }, spots: [{ x, z, r } or null, one a building], reach }
   */
  function farTown(q) {
    const S = q.spec, big = Math.max(...q.sizes, 0), keep = [{ x: q.mast.x, z: q.mast.z, r: q.berthM + S.clearM }], end = Math.PI * 2 - S.gapRad;
    if (q.mast.hangar) keep.push({ x: q.mast.hangar.x, z: q.mast.hangar.z, r: S.hangarM });
    /* its middle, with a first ring of `R0`: as near the mast as the ship's own room allows */
    const middle = (R0) => ({ x: 0, z: q.mast.z - Math.sqrt(Math.max(0, (keep[0].r + R0 + big) ** 2 - q.mast.x ** 2)) });
    let c = middle(S.ringM[1]);
    const clear = (x, z, r) => keep.every((k) => Math.hypot(k.x - x, k.z - z) >= k.r + r) && !(z > c.z && Math.abs(x) < q.road + S.spareM + r) && !(q.wet && [[0, 0], [r, 0], [-r, 0], [0, r], [0, -r]].some(([i, j]) => q.wet(x + i, z + j)));
    const spots = q.sizes.map(() => null); let n = 0, reach = 0;
    /* one ring: from building `from`, `extra` metres more between neighbours; how many of them found a spot */
    const ring = (R, from, extra, put) => {
      let a = S.gapRad, k = from, last = null;
      while (k < q.sizes.length && a <= end) {
        const r = q.sizes[k], x = c.x - Math.sin(a) * R, z = c.z + Math.cos(a) * R;
        if ((!last || Math.hypot(last.x - x, last.z - z) >= last.r + r + S.spareM + extra) && clear(x, z, r)) { last = { x, z, r }; if (put) spots[k] = last; k++; }
        a += 0.5 / R;
      }
      return k - from;
    };
    /* a few buildings stand close about a small green; more of them, wider, up to ringM's second figure */
    let R0 = S.ringM[0];
    while (R0 < S.ringM[1] && (c = middle(R0), ring(R0, 0, 0, false) < q.sizes.length)) R0++;
    c = middle(R0);
    for (let g = 0, R = R0; g < S.rings && n < q.sizes.length; g++) {
      const fit = ring(R, n, 0, false); let extra = 0;
      while (fit && extra < 40 && ring(R, n, extra + 1, false) === fit) extra++;                 // spread round the ring, not bunched at one end of it
      ring(R, n, extra, true); if (fit) reach = R + big; n += fit; R += big * 2 + S.spareM;
    }
    return { c, spots, reach };
  }

  /** The land beside the road, in strips across it, `rows` hexes out each side: laid ahead of the ship and taken up behind it. */
  function country(THREE, o) {
    const S = o.spec.country, R = o.radius, HEX = Math.sqrt(3) * R, group = new THREE.Group(), strips = new Map(), geo = {}, mats = new Map();
    group.name = 'fly-country';
    const mat = (key, make) => { if (!mats.has(key)) mats.set(key, make()); return mats.get(key); };
    const shape = (k, make) => (geo[k] = geo[k] || make());
    const rnd = (seed) => { let s = Math.floor(seed * 2147483646) + 1; return () => ((s = (s * 16807) % 2147483647) / 2147483647); };
    function strip(k) {
      const T = o.terrain(k), pos = [], uv = [], cols = [], g = new THREE.Group(), tile = T.tileM || 6, base = new THREE.Color(T.map ? '#ffffff' : T.colour), c0 = new THREE.Color();
      const kinds = { a: [], b: [] }, P = T.props, me = new THREE.Matrix4(), q = new THREE.Quaternion(), e = new THREE.Euler(), one = new THREE.Vector3(), at = new THREE.Vector3();
      for (let row = -S.rows; row <= S.rows; row++) {
        const c = { x: row * 1.5 * R, z: -(k + 1) * HEX + (row % 2 ? HEX / 2 : 0) }, rr = rnd(hash(`${o.seed}|${k}|${row}`));
        if (o.real(c.x, c.z) && [0, 1, 2, 3, 4, 5].every((i) => o.real(c.x + Math.cos((i * Math.PI) / 3) * R, c.z + Math.sin((i * Math.PI) / 3) * R))) continue;
        const bare = o.real(c.x, c.z), sink = row && !bare ? 0.03 : -0.15;                 // under the road, below the pieces the ride lays (docs/js/journey.js); a cell the place's own ground runs into only fills in past its edge
        c0.copy(base).multiplyScalar(1 - S.deepenPerRow * (Math.abs(row) % 3) - 0.05 * rr());
        const N = S.cuts, wide = sink < 0 ? R * 1.04 : R, corner = (i) => ({ x: c.x + Math.cos((i * Math.PI) / 3) * wide, z: c.z + Math.sin((i * Math.PI) / 3) * wide }), put = (p) => { pos.push(p.x, o.heightAt(p.x, p.z) + (o.real(p.x, p.z) ? -2.5 : sink), p.z); uv.push(p.x / tile, p.z / tile); cols.push(c0.r, c0.g, c0.b); };
        for (let s = 0; s < 6; s++) {
          const a = corner(s), b = corner(s + 1), p = (i, j) => ({ x: c.x + ((a.x - c.x) * i + (b.x - c.x) * j) / N, z: c.z + ((a.z - c.z) * i + (b.z - c.z) * j) / N });
          for (let i = 0; i < N; i++) for (let j = 0; i + j < N; j++) { put(p(i, j)); put(p(i, j + 1)); put(p(i + 1, j)); if (i + j + 1 < N) { put(p(i + 1, j)); put(p(i, j + 1)); put(p(i + 1, j + 1)); } }
        }
        if (P && P.perHex && row && !bare) for (let n = Math.round(P.perHex * S.perHexTimes / (1 + (Math.abs(row) - 1) * 0.35)); n > 0; n--) {
          const an = rr() * Math.PI * 2, d = Math.sqrt(rr()) * R * 0.95, x = c.x + Math.cos(an) * d, z = c.z + Math.sin(an) * d; if ((o.stand || []).some((m) => [m, m.hangar].some((q) => q && Math.hypot(q.x - x, q.z - z) < 24)) || (o.town && Math.hypot(o.town.c.x - x, o.town.c.z - z) < o.town.reach)) continue; const y = o.heightAt(x, z); if (y < o.seaY + 0.2) continue; const sp = P.heightM || P.sizeM, h = sp[0] + rr() * (sp[1] - sp[0]);
          if (P.kind === 'tree') { q.identity(); kinds.a.push(me.compose(at.set(x, y + h * 0.15, z), q, one.set(h, h, h)).clone()); kinds.b.push(me.compose(at.set(x, y + h * 0.6, z), q, one.set(h, h * (0.9 + rr() * 0.2), h)).clone()); }
          else if (P.kind === 'reed') kinds.a.push(me.compose(at.set(x, y + h / 2, z), q.identity(), one.set(h, h, h)).clone());
          else kinds.a.push(me.compose(at.set(x, y, z), q.setFromEuler(e.set(P.kind === 'rock' ? rr() * 3 : 0, rr() * 3, 0)), one.set(h, h * (P.kind === 'rock' ? 0.6 : 0.7), h)).clone());
        }
      }
      if (pos.length) {
        const m = new THREE.BufferGeometry(); m.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); m.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); m.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3)); m.computeVertexNormals();
        const mesh = new THREE.Mesh(m, T.real || mat(`land ${T.id || T.colour}`, () => new THREE.MeshLambertMaterial({ map: T.map || null, vertexColors: true }))); mesh.receiveShadow = true; mesh.name = 'land'; g.add(mesh);
      }
      const many = (list, gk, make, colour) => { if (!list.length) return; const im = new THREE.InstancedMesh(shape(gk, make), mat(`prop ${colour}`, () => new THREE.MeshLambertMaterial({ color: colour, flatShading: true })), list.length); list.forEach((x, i) => im.setMatrixAt(i, x)); im.frustumCulled = false; g.add(im); };
      if (P) {
        if (P.kind === 'tree') { many(kinds.a, 'trunk', () => new THREE.CylinderGeometry(0.035, 0.05, 0.3, 5), P.trunk); many(kinds.b, 'crown', () => new THREE.ConeGeometry(0.22, 0.78, 7), P.colour); }
        else many(kinds.a, P.kind, () => (P.kind === 'rock' ? new THREE.DodecahedronGeometry(1) : P.kind === 'reed' ? new THREE.ConeGeometry(0.08, 1, 4) : new THREE.IcosahedronGeometry(1)), P.colour || o.rock);
      }
      return g;
    }
    const drop = (k) => { const g = strips.get(k); group.remove(g); g.traverse((m) => { if (m.name === 'land') m.geometry.dispose(); if (m.isInstancedMesh) m.dispose(); }); strips.delete(k); };
    return {
      group,
      /** Lay what is wanted round step `at`, going up the steps or down them; one strip a frame once the first lot is down. */
      lay(at, up) {
        const lo = at - (up ? S.behind : S.ahead), hi = at + (up ? S.ahead : S.behind), first = !strips.size;
        for (const k of [...strips.keys()]) if (k < lo || k > hi) drop(k);
        for (let k = lo; k <= hi; k++) if (!strips.has(k)) { const g = strip(k); strips.set(k, g); group.add(g); if (!first) break; }
      },
      dispose() { for (const k of [...strips.keys()]) drop(k); for (const g of Object.values(geo)) g.dispose(); for (const m of mats.values()) m.dispose(); },
    };
  }

  /**
   * Put a trip in the world. `o`: THREE, tp, along, legs, spec, out (going away from the place on view), fig (the group that
   * flies), vehicle (the airship in it), start and target { x, z, yaw } (the noses' places on the two masts, and the way a
   * ship lies there), cupM (how high a cup is), stand (which of the two has no mast yet: [{ x, z, yaw }], and props to stand
   * it with), town (the far mast's town: { group, c, reach, seenM() }, or none), heightAt, real, radius, terrain(step), seaY, seed, sweeps, driver, load, sound, you.
   */
  function stage(o) {
    const { THREE, spec, you } = o, v = o.vehicle.userData.vehicle, way = o.out ? -1 : 1, B = spec.body, HEX = Math.sqrt(3) * o.radius;
    const chart = (x, z) => ({ u: way * (z - o.start.z), w: -way * x }), headed = (yaw) => Math.atan2(-way * Math.sin(yaw), way * Math.cos(yaw)), world = (u, w) => ({ x: -way * w, z: o.start.z + way * u }), yawOf = (psi) => Math.atan2(-way * Math.sin(psi), way * Math.cos(psi));
    const group = new THREE.Group(); group.name = 'fly-sky';
    const a = chart(o.start.x, o.start.z), T = { ...chart(o.target.x, o.target.z), h: o.cupM };
    /* as many sandbags as this ship has hung on it */
    let hung = 0; while (v.ship && v.ship.getObjectByName(`sandbag-${hung + 1}`)) hung++; hung = hung || spec.lift.bags;
    const r = run({ tp: o.tp, along: o.along, legs: o.legs, spec, seed: o.seed, sweeps: o.sweeps, bags: hung, noseM: v.noseZ, start: { ...a, psi: headed(o.start.yaw), h: o.cupM, cup: true }, target: T, heading: headed(o.target.yaw) });
    const land = country(THREE, { ...o, spec }); group.add(land.group);
    /* a mast at each end that has none */
    let masts = null;
    if (o.stand && o.stand.length && global.Airfield && o.field) { masts = global.Airfield.create(THREE, o.field, { H: o.heightAt, load: o.load }); masts.stand(o.stand.map((m, k) => ({ seat: 90 + k, mast: m, hangar: m.hangar || null }))); group.add(masts.group); }
    /* the town the far mast belongs to, stood for the trip */
    if (o.town) group.add(o.town.group);
    const floor = (x, z) => Math.max(o.heightAt(x, z), o.seaY);
    /** The country under the ship, smoothed so that it does not ride every bump, and exactly a mast's own ground beside it. */
    let low = null;
    function datum(dt) {
      const p = world(r.u, r.w); let top = -Infinity; for (const [dx, dz] of [[0, 0], [14, 0], [-14, 0], [0, 14], [0, -14]]) top = Math.max(top, floor(p.x + dx, p.z + dz));
      low = low === null || dt === null ? top : low + (top - low) * Math.min(1, dt / 2.5);
      let y = low; for (const m of [o.start, o.target]) { const k = clamp(1.25 - Math.hypot(p.x - m.x, p.z - m.z) / 48, 0, 1); y = mix(y, m.y, k * k * (3 - 2 * k)); }
      return y;
    }
    /* the ship's own moving things, by name */
    const rest = new Map(), node = (n) => (v.ship ? v.ship.getObjectByName(n) : null), hold = (n) => { const q = node(n); if (q && !rest.has(q)) rest.set(q, { r: q.rotation.clone(), shown: q.visible }); return q; };
    const turnBy = (n, axis, by) => { const q = hold(n); if (q) q.rotation[axis] = rest.get(q).r[axis] + by; };
    const cord = new THREE.MeshLambertMaterial({ color: '#8A7550' }), rope = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, 1, 5), cord); rope.visible = false; group.add(rope);
    const falling = [], V3 = THREE.Vector3, tmp = new V3(), mid = new V3(), up = new V3(0, 1, 0);
    const d = {
      run: r, group, view: 'helm', length: v.length, way, air: true, node,
      nose: () => world(r.u, r.w).z,
      setView(name) { d.view = VIEWS.includes(name) ? name : VIEWS[(VIEWS.indexOf(d.view) + 1) % VIEWS.length]; d.face(); return d.view; },
      looks() { const V = { ...spec.views[d.view], ...(o.sweeps ? spec.views[d.view].sweep : null) }, asp = d.cam ? d.cam.aspect : (global.innerWidth || 1) / (global.innerHeight || 1); return V.tall && asp < spec.views.tallUnder ? { ...V, ...V.tall } : V; },
      face() { const V = d.looks(); you.yaw = yawOf(r.psi) + (V.yawDeg || 0) * DEG; you.pitch = (V.pitchDeg || 0) * DEG; },
      setCrew(name) { r.setCrew(CREWS.includes(name) ? name : CREWS[(CREWS.indexOf(r.crew) + 1) % CREWS.length]); if (r.crew === 'me') { r.c.gas = false; r.c.row = false; } return r.crew; },
      step(dt) {
        const was = { psi: r.psi, bags: r.bags };
        r.step(dt); d.t = (d.t || 0) + dt;
        const yaw = yawOf(r.psi), turned = wrap(yaw - yawOf(was.psi)), p = world(r.u, r.w), y = datum(dt), held = r.moored || r.arrived;
        you.yaw += turned;
        o.fig.position.set(p.x - Math.sin(yaw) * v.noseZ, y, p.z - Math.cos(yaw) * v.noseZ); o.fig.rotation.set(0, yaw, 0);
        v.alt = r.h; v.berth = held ? 'mast' : null; v.berthBobM = 0.05;
        d.pitch = (d.pitch || 0) + ((held ? 0 : clamp(-r.vh * B.pitchDegPerMps, -B.pitchMostDeg, B.pitchMostDeg)) - (d.pitch || 0)) * Math.min(1, dt / 1.2);
        d.roll = (d.roll || 0) + ((held ? 0 : (r.turn / (spec.move.turnDegPerS * DEG)) * B.rollMostDeg) - (d.roll || 0)) * Math.min(1, dt / 1.2);
        d.rps = (d.rps || 0) + ((held ? 0 : mix(B.idleRps, B.fullRps, r.winch ? 0 : r.c.engine) * (r.c.back ? -1 : 1)) - (d.rps || 0)) * Math.min(1, dt / 0.8);
        v.helm = { rps: d.rps, row: r.rowing ? 1 : 0, pitch: d.pitch * DEG, roll: d.roll * DEG };
        d.wheel = (d.wheel || 0) + (r.c.wheel - (d.wheel || 0)) * Math.min(1, dt / 0.25);
        d.lever = (d.lever || 0) + ((r.c.back ? -0.5 : 1) * r.c.engine - (d.lever || 0)) * Math.min(1, dt / 0.2); d.pull = (d.pull || 0) + ((r.c.gas ? 1 : 0) - (d.pull || 0)) * Math.min(1, dt / 0.2); d.heave = Math.max(0, (d.heave || 0) - dt / 0.6);
        turnBy('wheel', 'z', d.wheel * B.wheelDeg * DEG); turnBy('tiller', 'y', d.wheel * B.tillerDeg * DEG); turnBy('rudder', 'y', d.wheel * B.rudderDeg * DEG);
        turnBy('lever-engine', 'x', d.lever * B.leverDeg * DEG); turnBy('lever-gas', 'x', d.pull * B.leverDeg * DEG); turnBy('lever-ballast', 'x', d.heave * B.leverDeg * DEG);
        global.VehicleForm.animate(o.vehicle, dt, held ? 0 : Math.max(0.2, Math.abs(r.v)));
        for (const id of r.heard.splice(0)) say(id === 'rope' && r.winch ? 'fast' : id);
        if (r.bags < was.bags) { d.heave = 1; drop(was.bags); }
        if (r.c.gas && (d.t - (d.hiss || -9)) > spec.sounds.gas.everyS) { d.hiss = d.t; say('gas'); }
        fallen(dt); lash();
        if (!d.driver && o.driver && node('helm')) { const q = node('helm'); d.driver = o.driver; d.driver.position.copy(q.position); d.driver.rotation.set(0, 0, 0); q.parent.add(d.driver); d.drove = d.t; }
        if (d.driver) { d.driver.visible = d.view === 'outside'; if (d.driver.visible && d.driver.userData.body) global.TownLife.animate(d.driver.userData.body, { walking: false, motion: d.heave > 0 ? spec.driver.motion : null }, dt); }
        land.lay(Math.floor(-p.z / HEX - 0.5), o.out);
        const e = seat(); you.x = e.x; you.z = e.z;
      },
      update(dt, night, eye) { if (o.town) o.town.group.visible = Math.hypot(eye.x - o.town.c.x, eye.z - o.town.c.z) < o.town.seenM() + o.town.reach; if (masts) masts.update((d.t || 0), night, eye); },
      camera,
      state: () => stateOf(r, spec, { sweeps: o.sweeps, view: d.view }),
      dispose() {
        d.gone = true; v.helm = null; v.berth = null;
        for (const [q, k] of rest) { q.rotation.copy(k.r); q.visible = k.shown; }
        if (d.cam) { d.cam.fov = d.fov; d.cam.updateProjectionMatrix(); }
        if (d.driver && d.driver.parent) d.driver.parent.remove(d.driver);
        land.dispose(); rope.geometry.dispose(); cord.dispose(); if (masts) masts.stand([]);
      },
    };
    /** Sandbag number `n` lets go and falls to the country. */
    function drop(n) {
      const q = hold(`sandbag-${n}`); if (!q) return;
      o.fig.updateMatrixWorld(true);
      const m = q.clone(true); q.matrixWorld.decompose(m.position, m.quaternion, m.scale); q.visible = false; group.add(m); falling.push({ m, v: 0, x: r.over });
    }
    function fallen(dt) {
      for (const f of [...falling]) { f.v += 9.8 * dt; f.m.position.y -= f.v * dt; f.m.rotation.x += dt * 2; f.m.position.z += way * f.x.u * dt * 0.6; if (f.m.position.y < floor(f.m.position.x, f.m.position.z)) { group.remove(f.m); falling.splice(falling.indexOf(f), 1); } }
    }
    /** The rope: from the nose to the cup while the ground crew haul, and hanging from the bow the rest of the way. */
    function lash() {
      const q = node('nose'); rope.visible = !!q && !r.moored && !r.arrived; if (!rope.visible) return;
      o.fig.updateMatrixWorld(true); q.getWorldPosition(tmp);
      if (r.winch) mid.set(o.target.x, o.target.y + o.cupM, o.target.z); else mid.set(tmp.x - Math.sin(yawOf(r.psi)) * 1.2, tmp.y - 7, tmp.z - Math.cos(yawOf(r.psi)) * 1.2);
      const l = Math.max(0.05, tmp.distanceTo(mid)); rope.scale.set(1, l, 1); rope.quaternion.setFromUnitVectors(up, mid.clone().sub(tmp).normalize()); rope.position.copy(tmp).add(mid).multiplyScalar(0.5);
    }
    const S = spec.sounds;
    function say(what) { const s = S[what]; if (s && o.sound) o.sound(s.voice, { x: o.fig.position.x, z: o.fig.position.z, moving: true, gain: (s.gain || 1) * (d.view === 'outside' ? 1 : S.onBoard), pitch: s.pitch }); }

    /* where you look from: the ship's own `helm` mark, or leaning over the rail beside it */
    function seat() {
      const q = d.view === 'outside' ? null : node('helm'), V = d.looks(); o.fig.updateMatrixWorld(true);
      if (q) return q.parent.localToWorld(tmp.copy(q.position).add(mid.set(V.outM ? -V.outM : 0, V.eyeM, -(V.backM || 0))));
      return tmp.copy(o.fig.position);
    }
    function camera(cam) {
      const p = seat(), dir = new V3(Math.sin(you.yaw) * Math.cos(you.pitch), Math.sin(you.pitch), Math.cos(you.yaw) * Math.cos(you.pitch)), inside = d.view !== 'outside' && !!node('helm'), V = d.looks();
      if (inside) cam.position.copy(p);
      else { cam.position.set(p.x, p.y + v.alt - v.length * 0.12, p.z).addScaledVector(dir, -V.awayM); cam.position.y = Math.max(cam.position.y, floor(cam.position.x, cam.position.z) + 0.8); }
      cam.lookAt(cam.position.clone().add(dir));
      const W = spec.views, wide = inside ? Math.min(W.tallestDeg, 2 * Math.atan(Math.tan(W.widthDeg * Math.PI / 360) / cam.aspect) * 180 / Math.PI) : 0, f = Math.max(d.fov = d.fov || cam.fov, wide);
      if (Math.abs(cam.fov - f) > 0.01) { cam.fov = f; cam.updateProjectionMatrix(); }
      d.cam = cam;
    }
    o.fig.rotation.order = 'YXZ'; datum(null); d.face();
    return d;
  }

  global.Fly = { on, run, stage, country, farTown, stateOf, windOf, CREWS, VIEWS };
})(typeof window !== 'undefined' ? window : globalThis);
