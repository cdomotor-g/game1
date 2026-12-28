/**
 * game1 fishing - your own boat, a net and a rod (Addendum I, P-118; components.json world.fish; data/sea.json catch).
 *
 * Going out with your town's fishing boat, sailing it to where the gulls circle, and throwing the net or dropping a line.
 * All of it is here and none of it is a rule: the table rolls the day's fish and hears only how each cast went (lost, fair or
 * clean), and docs/js/table.js says what that is worth. Nothing in this file names a town, a good or a number: they are handed in.
 *
 *   Fishing.on(world)             is it switched on, for everybody or on this screen (?fish=on, ?fish=off)
 *   Fishing.berth(wet, half, c)   where the boat lies: the open water nearest a point that is part of a big enough piece of it
 *   Fishing.run(spec, o)          the outing itself, no pictures: the boat, the shoals, the net and the rod, a step at a time
 *   Fishing.mate(r, hands)        somebody to play it: the checks, the proof film and the sums on how good a player does
 *   Fishing.net(THREE, spec)      the thrown net, drawn in the page
 *   Fishing.stage(o)              the outing in the 3D world, on the pattern of Fly.stage
 *
 * Only net() and stage() need THREE; tools/check-fish.mjs runs the rest in node.
 */
(function (global) {
  'use strict';
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), mix = (a, b, k) => a + (b - a) * k, DEG = 180 / Math.PI, TAU = Math.PI * 2;
  const wrap = (a) => { a = (a + Math.PI) % TAU; return (a < 0 ? a + TAU : a) - Math.PI; };
  const smooth = (k) => { k = clamp(k, 0, 1); return k * k * (3 - 2 * k); };
  /** A die of its own for the looks and the luck of the hand; the table's die is never touched. */
  function dice(seed) { let h = 2166136261; for (const c of String(seed)) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return () => { h = (h + 0x6d2b79f5) | 0; let x = Math.imul(h ^ (h >>> 15), 1 | h); x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x; return ((x ^ (x >>> 14)) >>> 0) / 4294967296; }; }

  function on(world) {
    const q = /[?&]fish=(on|off)\b/.exec((global.location && global.location.search) || '');
    return !!(world && world.fish) && (!!global.Fishing.easy || (q ? q[1] === 'on' : !!world.fish.live)); // `easy`: a game in easy mode has the boat out whatever the switch says (docs/js/easy.js)
  }

  /** Is there room for the hull at a point: water in the middle and all round it. */
  const roomy = (wet, x, z, m) => { if (!wet(x, z)) return false; for (let k = 0; k < 8; k++) if (!wet(x + Math.cos((k * TAU) / 8) * m, z + Math.sin((k * TAU) / 8) * m)) return false; return true; };

  /**
   * Where the boat lies: the point nearest `c` with room for it in a piece of water at least `needM2` big. Null when there is none.
   * `wet(x, z)` says water; `half` is how far the ground goes each way from its middle.
   */
  function berth(wet, half, c, spec) {
    const s = spec.water.gridM, n = Math.floor((half - spec.water.edgeM) / s), seen = new Map(), need = spec.water.needM2 / (s * s);
    const ok = (i, j) => Math.abs(i) <= n && Math.abs(j) <= n && roomy(wet, i * s, j * s, spec.boat.roomM);
    const cells = []; for (let i = -n; i <= n; i++) for (let j = -n; j <= n; j++) cells.push([i, j, Math.hypot(i * s - c.x, j * s - c.z)]);
    cells.sort((a, b) => a[2] - b[2]);
    for (const [i, j] of cells) {
      if (seen.has(`${i},${j}`) || !ok(i, j)) continue;
      const q = [[i, j]]; seen.set(`${i},${j}`, true); let k = 0;
      while (k < q.length && q.length < need) { const [a, b] = q[k++]; for (const [u, v] of [[a + 1, b], [a - 1, b], [a, b + 1], [a, b - 1]]) { const key = `${u},${v}`; if (!seen.has(key) && ok(u, v)) { seen.set(key, true); q.push([u, v]); } } }
      if (q.length >= need) {
        /* bow towards the open water: the middle of the piece found */
        const mx = q.reduce((t, p) => t + p[0], 0) / q.length * s, mz = q.reduce((t, p) => t + p[1], 0) / q.length * s;
        return { x: i * s, z: j * s, yaw: Math.atan2(mx - i * s, mz - j * s) };
      }
    }
    return null;
  }

  /**
   * The outing. `o` = { wet(x,z), half, start:{x,z,yaw}, wind:{x,z}, weather:{windy,rain,mist}, casts, seed, onMark(mark, gear) }.
   * Held by hand: r.push (-1 back to 1 full sail), r.turn (-1 left to 1 right), r.press(), r.release() for the one big button.
   *   net   press and hold to swing, release to throw; press again to haul
   *   rod   press to drop the line; press at the dip; then hold to reel and let go when it runs red
   */
  function run(spec, o) {
    const rnd = dice(o.seed), B = spec.boat, N = spec.net, P = spec.rod, Sh = spec.shoals, wx = o.weather || {}, wind = o.wind || { x: 0, z: 0 };
    const blow = wx.windy ? spec.weather.windy : 1;
    const r = { x: o.start.x, z: o.start.z, yaw: o.start.yaw, v: 0, spin: 0, push: 0, turn: 0, t: 0, casts: o.casts, gear: 'net', phase: 'sail', at: 0, held: false, shoals: [], marks: [], told: [], last: null, aground: 0 };
    const say = (what, x) => { r.told.push({ what, ...(x || {}) }); };
    const lim = o.half - spec.water.edgeM, sea = (x, z) => Math.abs(x) < lim && Math.abs(z) < lim && o.wet(x, z), clear = (x, z, m) => roomy(sea, x, z, m);

    /** A place for a shoal: open water between near and far of a point, and not on top of another. */
    function lie(near, far, from) {
      for (let k = 0; k < 90; k++) {
        const a = rnd() * TAU, d = mix(near, far, rnd()) * (k > 60 ? 1.6 : 1), x = from.x + Math.sin(a) * d, z = from.z + Math.cos(a) * d;
        if (!clear(x, z, Sh.radiusM + 1.5) || r.shoals.some((s) => Math.hypot(s.x - x, s.z - z) < Sh.apartM)) continue;
        /* and one the boat can sail to: water all the way along the line to it, or it is behind an island */
        const steps = Math.ceil(d / 4); let open = true; for (let i = 1; i < steps && open; i++) open = sea(from.x + (x - from.x) * i / steps, from.z + (z - from.z) * i / steps);
        if (open || k > 70) return { x, z };
      }
      return null;
    }
    function shoal(near, far, from) { const p = lie(near, far, from); return p && { ...p, a: rnd() * TAU, r: Sh.radiusM, deep: 1, gone: 0, id: r.t + rnd() }; }
    for (let k = 0; k < Sh.count; k++) { const s = shoal(k ? Sh.nearM : Sh.firstM[0], k ? Sh.farM : Sh.firstM[1], r); if (s) { s.deep = 0; r.shoals.push(s); } }

    r.nearest = (x, z) => { let b = null, d = 1e9; for (const s of r.shoals) { if (s.gone) continue; const e = Math.hypot(s.x - (x === undefined ? r.x : x), s.z - (z === undefined ? r.z : z)); if (e < d) { d = e; b = s; } } return b && { s: b, d }; };
    /** Where a throw would go: towards the nearest shoal in reach of the eye, or off the port side when there is none. */
    r.aim = () => { const n = r.nearest(); return n && n.d < N.aimM ? { yaw: Math.atan2(n.s.x - r.x, n.s.z - r.z), d: n.d, s: n.s } : { yaw: r.yaw + Math.PI / 2, d: null, s: null }; };
    /** How hard the net swings now, 0 to 1 and back. */
    r.power = () => (r.phase === 'swing' ? 0.5 - 0.5 * Math.cos((r.at / N.swingS) * TAU) : r.thrown ? r.thrown.p : 0);
    /** What a throw as hard as p reaches, and the band of p that lands on the shoal and right in it. */
    const reach = (p) => mix(N.reachM[0], N.reachM[1], p), pull = (d) => (d - N.reachM[0]) / (N.reachM[1] - N.reachM[0]);
    r.band = () => { const a = r.aim(); if (a.d === null || a.d > N.reachM[1] + N.onM) return null; return { on: [pull(a.d - N.onM), pull(a.d + N.onM)].map((x) => clamp(x, 0, 1)), clean: [pull(a.d - N.cleanM), pull(a.d + N.cleanM)].map((x) => clamp(x, 0, 1)) }; };
    const go = (ph) => { r.phase = ph; r.at = 0; };
    /* she comes round beam on to the water being fished, by whichever side is the shorter turn: port is 1, starboard -1 */
    r.side = 1; r.to = null; const beam = (yaw) => { r.side = Math.abs(wrap(yaw - Math.PI / 2 - r.yaw)) <= Math.abs(wrap(yaw + Math.PI / 2 - r.yaw)) ? 1 : -1; r.to = yaw; };
    r.busy = () => r.phase !== 'sail';
    r.canCast = () => r.casts > 0 && r.phase === 'sail';
    r.setGear = (g) => { if (r.phase === 'sail') r.gear = g; return r.gear; };

    function done(mark, why) {
      r.casts--; r.marks.push(mark); r.last = { mark, why, gear: r.gear, at: r.thrown || r.float || null };
      if (o.onMark) o.onMark(mark, r.gear, why);
      say(mark, { why }); go('show');
    }

    r.press = () => {
      if (r.held) return; r.held = true;
      if (r.phase === 'sail') {
        if (r.casts <= 0) { say('noCasts'); return; }
        beam(r.aim().yaw);
        if (r.gear === 'net') { go('swing'); say('swing'); }
        else {
          const a = r.aim(), d = a.d === null ? P.castM : clamp(a.d, 3, P.castM);
          r.float = { x: r.x + Math.sin(a.yaw) * d, z: r.z + Math.cos(a.yaw) * d, dip: 0, missed: 0 };
          const n = r.nearest(r.float.x, r.float.z), close = n && n.d < P.nearM; r.float.wait = mix(...(close ? P.biteS : P.slowS), rnd()) * (wx.rain ? spec.weather.rain : 1); r.float.close = !!close;
          go('lob'); say('line');
        }
      } else if (r.phase === 'sink') {
        /* the net is hauled: in time, when it bulges, or early or late */
        r.thrown.soon = !r.thrown.full; r.thrown.timely = r.thrown.on && r.at >= r.thrown.bulge && r.at <= r.thrown.bulge + N.goodS; go('haul'); say('haul');
      } else if (r.phase === 'wait') { r.float.missed++; say('early'); if (r.float.missed >= P.misses) done('lost', 'bait'); else { r.float.wait = mix(...P.againS, rnd()); r.at = 0; } }
      else if (r.phase === 'bite') { r.fight = { left: P.lineM * mix(0.8, 1.2, rnd()), pull: 0.25, red: 0, over: 0, run: 0, next: 0.8 + rnd() }; go('reel'); say('strike'); }
    };
    r.release = () => {
      if (!r.held) return; r.held = false;
      if (r.phase !== 'swing') return;
      const a = r.aim(), p = r.power(), d = reach(p), s = N.scatterM * (wx.windy ? spec.weather.scatter : 1), g = Math.hypot(wind.x, wind.z) || 1, drift = wx.windy ? spec.weather.driftM * rnd() : 0;
      const x = r.x + Math.sin(a.yaw) * d + (rnd() - 0.5) * s + (wind.x / g) * drift, z = r.z + Math.cos(a.yaw) * d + (rnd() - 0.5) * s + (wind.z / g) * drift;
      const n = r.nearest(x, z), off = n ? n.d : 1e9;
      r.thrown = { p, x, z, off, on: off <= N.onM, true: off <= N.cleanM, s: off <= N.onM ? n.s : null, bulge: mix(...N.bulgeS, rnd()), timely: false };
      go('fly'); say('throw');
    };

    function sail(dt) {
      const busy = r.busy(), want = busy ? 0 : r.push, w = wind.x * Math.sin(r.yaw) + wind.z * Math.cos(r.yaw), g = Math.hypot(wind.x, wind.z) || 1;
      /* quicker with the wind behind her and slower into it, and never stopped by it: there are oars */
      const top = B.topMps * blow * (1 + B.windTimes * (w / g)) * (want < 0 ? B.backTimes : 1);
      r.v += (want * top - r.v) * Math.min(1, dt / (busy ? B.brakeS : B.gatherS));
      const bite = B.steerFrom + (1 - B.steerFrom) * clamp(Math.abs(r.v) / B.steerFullMps, 0, 1);
      r.spin += ((busy ? 0 : r.turn) * (B.turnDegPerS / DEG) * bite * (r.v < -0.3 ? -1 : 1) - r.spin) * Math.min(1, dt / B.turnS);
      r.yaw = wrap(r.yaw - r.spin * dt);
      if (busy && r.to !== null) { const off = wrap(r.to - r.side * Math.PI / 2 - r.yaw), most = (B.roundDegPerS / DEG) * dt; r.yaw = wrap(r.yaw + clamp(off * Math.min(1, dt * 3.2), -most, most)); }
      const nx = r.x + Math.sin(r.yaw) * r.v * dt, nz = r.z + Math.cos(r.yaw) * r.v * dt, m = B.roomM;
      /* round the shore: straight on, or along it, or stopped */
      if (clear(nx, nz, m)) { r.x = nx; r.z = nz; }
      else if (clear(nx, r.z, m)) { r.x = nx; r.v *= 1 - Math.min(1, dt * 1.5); }
      else if (clear(r.x, nz, m)) { r.z = nz; r.v *= 1 - Math.min(1, dt * 1.5); }
      else { if (Math.abs(r.v) > 1 && r.t - r.aground > 2) { say('shore'); r.aground = r.t; } r.v = 0; }
    }

    function fish(dt) {
      for (const s of r.shoals) {
        if (s.gone) { s.gone -= dt; s.deep = Math.min(1, s.deep + dt / Sh.diveS); if (s.gone <= 0) { const p = lie(Sh.nearM, Sh.farM, r); if (p) Object.assign(s, p, { gone: 0, deep: 1 }); else s.gone = 3; } continue; }
        s.deep = Math.max(0, s.deep - dt / Sh.diveS);
        if (r.thrown && r.thrown.s === s && r.phase !== 'sail') continue;
        s.a = wrap(s.a + (rnd() - 0.5) * dt * 1.5); const nx = s.x + Math.sin(s.a) * Sh.driftMps * dt, nz = s.z + Math.cos(s.a) * Sh.driftMps * dt;
        if (clear(nx, nz, Sh.radiusM + 1)) { s.x = nx; s.z = nz; } else s.a = wrap(s.a + Math.PI * 0.6);
        if (Math.hypot(s.x - r.x, s.z - r.z) > Sh.lostM && !r.busy()) s.gone = 1;
      }
    }

    function cast(dt) {
      r.at += dt; const T = r.thrown, F = r.float;
      if (r.phase === 'fly' && r.at >= N.flyS) { say('splash', { x: T.x, z: T.z }); go('sink'); }
      else if (r.phase === 'sink') {
        if (T.on && !T.full && r.at >= T.bulge) { T.full = true; say('bulge'); }
        if (r.at >= N.longestS) { T.timely = false; go('haul'); say('haul'); }
      } else if (r.phase === 'haul' && r.at >= N.haulS) {
        if (T.s) { T.s.gone = mix(...Sh.goneS, rnd()); }
        done(!T.on ? 'lost' : T.true && T.timely ? 'clean' : 'fair', !T.on ? 'off' : !T.true ? 'edge' : T.timely ? 'full' : T.soon ? 'early' : 'late');
      } else if (r.phase === 'lob' && r.at >= P.lobS) { say('plop', { x: F.x, z: F.z }); go('wait'); }
      else if (r.phase === 'wait' && r.at >= F.wait) { go('bite'); say('bite'); }
      else if (r.phase === 'bite' && r.at >= P.dipS) { F.missed++; say('missed'); if (F.missed >= P.misses) done('lost', 'bait'); else { F.wait = mix(...P.againS, rnd()); go('wait'); } }
      else if (r.phase === 'reel') {
        const f = r.fight; f.next -= dt; if (f.next <= 0) { f.run = f.run > 0 ? 0 : 1; f.next = f.run ? mix(...P.runS, rnd()) : mix(...P.restS, rnd()); if (f.run) say('runs'); }
        f.pull = clamp(f.pull + (r.held ? P.tight * (f.run ? P.runTimes : 1) : -P.slack) * dt, 0, 1);
        if (r.held) f.left -= P.reelMps * (f.run ? 0.35 : 1) * dt; else if (f.run) f.left = Math.min(P.lineM * 1.5, f.left + P.takeMps * dt);
        if (f.pull > P.red) { f.over += dt; f.red += dt; } else f.over = Math.max(0, f.over - dt * 2);
        if (f.over > P.snapS) done('lost', 'snap'); else if (f.left <= 0) done(!F.missed && f.red < P.cleanRedS ? 'clean' : 'fair', F.missed ? 'second' : f.red < P.cleanRedS ? 'neat' : 'rough');
      } else if (r.phase === 'show' && r.at >= spec.showS) { r.thrown = null; r.float = null; r.fight = null; go('sail'); if (!r.casts) say('spent'); }
    }
    r.step = (dt) => { let left = Math.min(dt, 0.25); while (left > 1e-6) { const d = Math.min(left, 0.034); r.t += d; sail(d); fish(d); cast(d); left -= d; } };
    /** What the outing has told since it was last asked. */
    r.hear = () => r.told.splice(0);
    return r;
  }

  /**
   * Somebody to play it, a frame at a time: sails to the nearest shoal and fishes with `hands` =
   * { gear, slipS } - how far off, in seconds, their thumb is (a spread, both ways). Returns true when no cast is left.
   */
  function mate(r, hands) {
    const M = r.mate || (r.mate = { rnd: dice(hands.seed || 'mate'), slip: null, held: 0 }), spec = hands.spec, N = spec.net;
    const g = () => { const u = Math.max(1e-6, M.rnd()), v = M.rnd(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(TAU * v) * hands.slipS; };
    if (M.phase !== r.phase) { M.phase = r.phase; M.slip = g(); }
    if (r.casts <= 0 && r.phase === 'sail') { r.push = 0; r.turn = 0; return true; }
    if (r.phase === 'sail') {
      r.release(); r.setGear(hands.gear);
      const n = r.nearest(); if (!n) { r.push = 0; r.turn = 0; return false; }
      const yaw = Math.atan2(n.s.x - r.x, n.s.z - r.z), err = wrap(yaw - r.yaw), stop = mix(N.reachM[0], N.reachM[1], 0.62);
      if (n.d < stop + 1 && Math.abs(r.v) < 1.6) { r.push = 0; r.turn = 0; r.press(); if (hands.gear === 'rod') r.release(); return false; }
      /* a shoal behind a point of land: bear off along the shore for a while */
      if (r.v < 0.2 && r.push > 0.3) M.stuck = (M.stuck || 0) + 1; else M.stuck = Math.max(0, (M.stuck || 0) - 2);
      if (M.stuck > 40) { M.off = 90; M.side = -(M.side || 1); M.stuck = 0; }
      if (M.off > 0) { M.off--; r.turn = M.side; r.push = M.off > 60 ? -0.6 : 0.8; return false; }
      r.turn = clamp(-err * 2.2 - r.spin * 0.8, -1, 1); r.push = n.d < stop + 1 ? 0 : clamp((n.d - stop) * 0.18 + 0.12, 0, 1) * (Math.abs(err) > 1 ? 0.35 : 1);
    } else if (r.phase === 'swing') {
      const b = r.band(), p = b ? (b.clean[0] + b.clean[1]) / 2 : 0.6, due = (Math.acos(clamp(1 - 2 * p, -1, 1)) / TAU) * N.swingS;
      if (r.at >= due + M.slip) r.release();
    } else if (r.phase === 'sink') { if (r.thrown.full && r.at >= r.thrown.bulge + 0.35 + Math.abs(M.slip) * 1.6) r.press(); else r.release(); }
    else if (r.phase === 'bite') { if (r.at >= 0.38 + Math.abs(M.slip) * 1.8) r.press(); }
    else if (r.phase === 'reel') { const f = r.fight, hi = spec.rod.red - 0.12 + Math.abs(M.slip) * 0.5; if (r.held ? f.pull > hi : f.pull < 0.38) { if (r.held) r.release(); else r.press(); M.slip = g(); } }
    else r.release();
    return false;
  }

  /* ------------------------------------------------------------ drawn in the page: the net, the shoals, the water */

  /** The mesh of the net on a clear ground, tiled: cord in a square mesh. */
  let netTex = null;
  function netTexture(THREE, colour) {
    if (netTex) return netTex;
    const c = document.createElement('canvas'), n = 64; c.width = c.height = n; const g = c.getContext('2d');
    g.clearRect(0, 0, n, n); g.strokeStyle = colour; g.lineWidth = 7; g.lineCap = 'round';
    g.beginPath(); g.moveTo(0, n / 2); g.lineTo(n, n / 2); g.moveTo(n / 2, 0); g.lineTo(n / 2, n); g.stroke();
    g.fillStyle = colour; g.beginPath(); g.arc(n / 2, n / 2, 7, 0, TAU); g.fill();
    netTex = new THREE.CanvasTexture(c); netTex.wrapS = netTex.wrapT = THREE.RepeatWrapping; netTex.anisotropy = 4;
    return netTex;
  }

  /**
   * The net: a cloth of rings and spokes in its own space, the middle at the top. shape({ open, dome, bag, spin, wave }):
   * open 0 to 1 how far it is spread, dome how high the middle stands over the edge (metres), bag 0 to 1 gathered into a sack
   * hung from its middle, wave how much the cloth ripples.
   */
  function net(THREE, spec) {
    const RN = 9, SN = 36, rad = spec.net.radiusM, L = spec.look.net, g = new THREE.Group(), pos = new Float32Array((RN + 1) * (SN + 1) * 3), uv = new Float32Array((RN + 1) * (SN + 1) * 2), ix = [];
    for (let i = 0; i <= RN; i++) for (let k = 0; k <= SN; k++) {
      const a = (k / SN) * TAU, q = i * (SN + 1) + k, r = (i / RN) * rad; uv[q * 2] = (Math.cos(a) * r) / L.meshM; uv[q * 2 + 1] = (Math.sin(a) * r) / L.meshM;
      if (i < RN && k < SN) ix.push(q, q + SN + 1, q + 1, q + 1, q + SN + 1, q + SN + 2);
    }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); geo.setIndex(ix);
    const mat = new THREE.MeshLambertMaterial({ map: netTexture(THREE, L.colour), transparent: true, alphaTest: 0.08, side: THREE.DoubleSide, depthWrite: false });
    const cloth = new THREE.Mesh(geo, mat); cloth.frustumCulled = false; cloth.renderOrder = 3; g.add(cloth);
    /* the cord round the edge, and the leads on it */
    const leads = new THREE.InstancedMesh(new THREE.SphereGeometry(L.leadM, 6, 5), new THREE.MeshLambertMaterial({ color: L.lead }), L.leads); leads.frustumCulled = false; g.add(leads);
    const hem = tube(THREE, SN, L.hemM, L.rope); g.add(hem.mesh);
    const M = new THREE.Matrix4(), edge = [];
    g.userData.shape = (s) => {
      const t = s.t || 0;
      for (let i = 0; i <= RN; i++) for (let k = 0; k <= SN; k++) {
        const u = i / RN, a = (k / SN) * TAU + (s.spin || 0), q = (i * (SN + 1) + k) * 3;
        /* spread flat like a plate, or hanging as a sack: the same cord, let out or gathered */
        const flat = u * rad * s.open, sack = rad * 0.3 * Math.sin(Math.PI * Math.pow(u, 0.75) * 0.93) * (1 + 0.14 * Math.sin(a * 5 + u * 4)), r = mix(flat, sack, s.bag || 0);
        const y = mix(-(s.dome || 0) * u * u * (1.6 - 0.6 * u), -u * rad * 0.86, s.bag || 0) + (s.wave || 0) * Math.sin(a * 6 + t * 9 + u * 3) * u + (1 - s.open) * -u * rad * 0.55 * (1 - (s.bag || 0));
        pos[q] = Math.cos(a) * r; pos[q + 1] = y; pos[q + 2] = Math.sin(a) * r;
        if (i === RN) { edge[k] = edge[k] || new THREE.Vector3(); edge[k].set(pos[q], y, pos[q + 2]); }
      }
      geo.attributes.position.needsUpdate = true; geo.computeVertexNormals();
      hem.lay((k) => edge[k]);
      for (let k = 0; k < L.leads; k++) { const e = edge[Math.round((k / L.leads) * SN)]; M.makeTranslation(e.x, e.y, e.z); leads.setMatrixAt(k, M); } leads.instanceMatrix.needsUpdate = true;
      const o = s.fade === undefined ? 1 : s.fade; mat.opacity = o; leads.visible = hem.mesh.visible = o > 0.75;
    };
    g.userData.dispose = () => { geo.dispose(); mat.dispose(); leads.geometry.dispose(); leads.material.dispose(); hem.dispose(); };
    g.userData.shape({ open: 1, dome: 0 });
    return g;
  }

  /** A cord through n + 1 points: three-sided, laid again each time with lay((k) => point). */
  function tube(THREE, n, r, colour) {
    const pos = new Float32Array((n + 1) * 9), ix = []; for (let k = 0; k < n; k++) for (let j = 0; j < 3; j++) { const a = k * 3 + j, b = k * 3 + ((j + 1) % 3); ix.push(a, b, a + 3, b, b + 3, a + 3); }
    const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.BufferAttribute(pos, 3)); geo.setIndex(ix);
    const mesh = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ color: colour })); mesh.frustumCulled = false; mesh.renderOrder = 3;
    const V = THREE.Vector3, d = new V(), s = new V(), u = new V(), up = new V(0, 1, 0), alt = new V(1, 0, 0);
    return { mesh, lay(at) {
      for (let k = 0; k <= n; k++) {
        const p = at(k); d.copy(at(Math.min(n, k + 1))).sub(at(Math.max(0, k - 1))); if (d.lengthSq() < 1e-9) d.copy(up); d.normalize();
        s.crossVectors(d, Math.abs(d.y) > 0.95 ? alt : up).normalize(); u.crossVectors(s, d);
        for (let j = 0; j < 3; j++) { const a = (j / 3) * TAU, q = (k * 3 + j) * 3, c = Math.cos(a) * r, e = Math.sin(a) * r; pos[q] = p.x + s.x * c + u.x * e; pos[q + 1] = p.y + s.y * c + u.y * e; pos[q + 2] = p.z + s.z * c + u.z * e; }
      }
      geo.attributes.position.needsUpdate = true; geo.computeVertexNormals();
    }, dispose() { geo.dispose(); mesh.material.dispose(); } };
  }

  /** A fish seen from above, flat, its nose along +z, one long. */
  function fishShape(THREE) {
    const s = new THREE.Shape(); s.moveTo(0, 0.5); s.bezierCurveTo(0.15, 0.35, 0.17, 0.05, 0.03, -0.3); s.lineTo(0.13, -0.5); s.lineTo(0, -0.42); s.lineTo(-0.13, -0.5); s.lineTo(-0.03, -0.3); s.bezierCurveTo(-0.17, 0.05, -0.15, 0.35, 0, 0.5);
    const g = new THREE.ShapeGeometry(s, 3); g.rotateX(Math.PI / 2); return g;
  }

  /** A gull on the wing: a slim body with a tail and beak, and two long bent wings, dark at the tips. She faces +z; wings[0] is her left. */
  function gull(THREE, span, col, wing, tip) {
    const g = new THREE.Group(), s = span, prof = [[0, 0.27], [0.022, 0.25], [0.05, 0.19], [0.06, 0.08], [0.052, -0.06], [0.02, -0.2], [0.001, -0.22]].map(([r, z]) => new THREE.Vector2(r * s, z * s));
    const body = new THREE.Mesh(new THREE.LatheGeometry(prof, 8), new THREE.MeshLambertMaterial({ color: col, side: THREE.DoubleSide })); body.rotation.x = Math.PI / 2; g.add(body);
    const flat = (pts, idx, dark) => { const q = new THREE.BufferGeometry(), c = [], a = new THREE.Color(wing), b = new THREE.Color(tip); pts.forEach((p, i) => { const k = dark.includes(i) ? b : a; c.push(k.r, k.g, k.b); }); q.setAttribute('position', new THREE.Float32BufferAttribute(pts.flat().map((v) => v * s), 3)); q.setAttribute('color', new THREE.Float32BufferAttribute(c, 3)); q.setIndex(idx); q.computeVertexNormals(); return new THREE.Mesh(q, new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide })); };
    const tail = flat([[0.02, 0, -0.16], [-0.02, 0, -0.16], [0.06, 0, -0.3], [-0.06, 0, -0.3]], [0, 1, 2, 1, 3, 2], []); g.add(tail);
    const w = () => flat([[0, 0, 0.12], [0, 0, -0.04], [0.21, 0.035, 0.15], [0.2, 0.03, 0], [0.4, 0.01, 0.06], [0.38, 0.008, -0.03], [0.52, -0.02, -0.08]], [0, 1, 2, 1, 3, 2, 2, 3, 4, 3, 5, 4, 4, 5, 6], [6]);
    const l = w(), r = w(); r.scale.x = -1; g.add(l, r); g.userData.wings = [l, r]; return g;
  }

  /** The look of the sea while you fish: shoals under it, rings and foam on it, drops over it. `lay` is how far over the painted sea a flat thing lies. */
  function water(THREE, o) {
    const L = o.spec.look, Sh = o.spec.shoals, g = new THREE.Group(), yAt = o.level, M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), P = new THREE.Vector3(), S = new THREE.Vector3();
    const shape = fishShape(THREE), puff = global.SceneLife ? global.SceneLife.puffTexture(THREE) : null, disc = new THREE.CircleGeometry(1, 24); disc.rotateX(-Math.PI / 2);
    const flat = (geo, colour, extra) => new THREE.MeshBasicMaterial({ color: colour, transparent: true, depthWrite: false, side: THREE.DoubleSide, ...extra });
    const schools = o.shoals.map((s, k) => {
      const m = new THREE.InstancedMesh(shape, flat(shape, L.shoal, { opacity: 0 }), Sh.fish), shade = new THREE.Mesh(disc, flat(disc, L.shoal, { map: puff, opacity: 0 })), gulls = []; m.frustumCulled = false; m.renderOrder = 1; shade.renderOrder = 0;
      const rnd = dice(`school${k}`), fish = Array.from({ length: Sh.fish }, () => ({ r: Math.sqrt(rnd()) * Sh.radiusM, a: rnd() * TAU, w: (0.5 + rnd() * 0.5), len: mix(...L.shoalLenM, rnd()), ph: rnd() * TAU }));
      g.add(shade, m);
      for (let i = 0; i < Sh.gulls; i++) if (o.gull) { const b = gull(THREE, o.gull.spanM, o.gull.col, o.gull.wing, L.gullTip); b.userData.a = (i / Sh.gulls) * TAU + rnd(); b.userData.r = mix(4, 8, rnd()); b.userData.h = mix(7, 11, rnd()); b.userData.s = mix(0.7, 1, rnd()); g.add(b); gulls.push(b); }
      return { s, m, shade, fish, gulls, up: 0 };
    });
    /* rings and foam lie on the water and fade; drops fly */
    const ringGeo = new THREE.RingGeometry(0.93, 1, 40); ringGeo.rotateX(-Math.PI / 2);
    const flats = Array.from({ length: 34 }, (_, i) => { const ring = i < 14, m = new THREE.Mesh(ring ? ringGeo : disc, flat(null, L.foam, ring ? {} : { map: puff })); m.visible = false; m.renderOrder = 2; g.add(m); return { m, ring, t: 9, life: 1 }; });
    const drops = new THREE.InstancedMesh(new THREE.SphereGeometry(0.045, 5, 4), new THREE.MeshBasicMaterial({ color: L.drop }), 48); drops.frustumCulled = false; g.add(drops);
    const flying = Array.from({ length: 48 }, () => ({ on: false, p: new THREE.Vector3(), v: new THREE.Vector3() })); let nextDrop = 0;
    const lay = (ring, x, z, from, to, life, strong) => { let b = null; for (const f of flats) if (f.ring === ring && (!b || f.t / f.life > b.t / b.life)) b = f; if (!b) return; Object.assign(b, { t: 0, life, from, to, strong }); b.m.position.set(x, yAt(x, z) + (ring ? 0.035 : 0.03), z); b.m.visible = true; };
    const w = {
      group: g,
      ring: (x, z, to, life, from) => lay(true, x, z, from || 0.1, to || 1.6, life || 1.4, 0.75),
      foam: (x, z, to, life, strong) => lay(false, x, z, (to || 1) * 0.45, to || 1, life || 1.6, strong || 0.5),
      splash(x, z, n, speed) { for (let k = 0; k < n; k++) { const f = flying[nextDrop = (nextDrop + 1) % 48], a = Math.random() * TAU, v = speed * mix(0.5, 1, Math.random()); f.on = true; f.y = yAt(x, z); f.p.set(x, f.y + 0.05, z); f.v.set(Math.cos(a) * v * 0.45, v, Math.sin(a) * v * 0.45); } },
      update(dt, now) {
        for (const c of schools) {
          const s = c.s, y = yAt(s.x, s.z), want = s.gone ? 0 : 1 - s.deep; c.up += (want - c.up) * Math.min(1, dt * 3); c.m.material.opacity = L.shoalFish * c.up; c.shade.material.opacity = L.shoalShade * c.up; c.m.visible = c.shade.visible = c.up > 0.02;
          c.shade.position.set(s.x, y + 0.012, s.z); c.shade.scale.setScalar(Sh.radiusM * 1.25);
          if (c.m.visible) c.fish.forEach((f, i) => {
            f.a += (dt * f.w * 1.5) / Math.max(0.7, f.r * 0.6); const wob = Math.sin(now * 2 + f.ph) * 0.25, r = f.r * (0.85 + 0.15 * Math.sin(now * 0.6 + f.ph)), pull = w.gather && w.gather.s === s ? w.gather.k : 0, rr = r * (1 - 0.62 * pull);
            const cx = pull ? mix(s.x, w.gather.x, pull) : s.x, cz = pull ? mix(s.z, w.gather.z, pull) : s.z;
            P.set(cx + Math.cos(f.a) * rr, y + 0.02 + (i % 5) * 0.001, cz + Math.sin(f.a) * rr); Q.setFromEuler(E.set(0, -f.a + wob, 0)); S.set(f.len * (1 + 0.12 * Math.sin(now * 9 + f.ph)), 1, f.len); c.m.setMatrixAt(i, M.compose(P, Q, S));
          });
          c.m.instanceMatrix.needsUpdate = true;
          for (const b of c.gulls) { const u = b.userData, away = s.gone ? 1 : 0; u.out = (u.out || 0) + (away - (u.out || 0)) * Math.min(1, dt * 0.6); u.a += dt * u.s; const r = u.r * (1 + u.out), h = u.h + u.out * 5 + Math.sin(now * 0.7 + u.a) * 0.6; b.position.set(s.x + Math.cos(u.a) * r, y + h, s.z + Math.sin(u.a) * r); b.rotation.set(0, -u.a, 0.35); const fl = Math.sin(now * 7 + u.r * 9) * (Math.sin(now * 0.8 + u.h) > -0.2 ? 0.55 : 0.12); u.wings[0].rotation.z = fl; u.wings[1].rotation.z = -fl; }
          if (want > 0.9 && Math.random() < dt * 0.55) { const a = Math.random() * TAU, r = Math.random() * Sh.radiusM; w.ring(s.x + Math.cos(a) * r, s.z + Math.sin(a) * r, 0.9, 1.1); if (o.onJump) o.onJump(s.x + Math.cos(a) * r, s.z + Math.sin(a) * r, a); }
        }
        for (const f of flats) { if (!f.m.visible) continue; f.t += dt; const k = f.t / f.life; if (k >= 1) { f.m.visible = false; continue; } f.m.scale.setScalar(mix(f.from, f.to, Math.sqrt(k))); f.m.material.opacity = f.strong * (1 - k); }
        flying.forEach((f, i) => { if (f.on) { f.v.y -= 9.8 * dt; f.p.addScaledVector(f.v, dt); if (f.p.y < f.y) f.on = false; } M.makeScale(f.on ? 1 : 0, f.on ? 1 : 0, f.on ? 1 : 0); if (f.on) M.setPosition(f.p); drops.setMatrixAt(i, M); }); drops.instanceMatrix.needsUpdate = true;
      },
      dispose() { shape.dispose(); disc.dispose(); ringGeo.dispose(); drops.geometry.dispose(); drops.material.dispose(); for (const f of flats) f.m.material.dispose(); for (const c of schools) { c.m.material.dispose(); c.shade.material.dispose(); c.m.dispose(); for (const b of c.gulls) b.traverse((m) => { if (m.isMesh) { m.geometry.dispose(); m.material.dispose(); } }); } },
    };
    return w;
  }

  /**
   * The outing in the 3D world. `o`: THREE, spec (world.fish), you, fig (the boat's group on the stage), vehicle (docs/js/traffic.js
   * vehicle), driver (the person), gear { id, base } and load(h, cb) for the model of the gear, seaY, wet, half, start, wind, weather, casts,
   * seed, onMark(mark, gear) -> what came up ({ fish, big, crates }, or a promise of it), gull { spanM, col, wing }, hand (the hand bone's name), sound(id, x).
   */
  function stage(o) {
    const { THREE, spec, you } = o, v = o.vehicle.userData.vehicle, L = spec.look, V = spec.views, V3 = THREE.Vector3, group = new THREE.Group(); group.name = 'fishing-sea';
    const r = run(spec, { wet: o.wet, half: o.half, start: o.start, wind: o.wind, weather: o.weather, casts: o.casts, seed: o.seed, onMark: (m, g, why) => {
      /* what came up may take a moment to say, in a shared game */
      const got = (o.onMark && o.onMark(m, g, why)) || null, up = (x) => { if (d.gone) return; d.got = x; land(m); };
      d.got = null; if (got && got.then) got.then(up); else up(got);
    } });
    const sea = water(THREE, { spec, level: o.level, shoals: r.shoals, gull: o.gull, onJump: (x, z, a) => { if (pieces && jumps.length < 3) leap(x, z, a); } }); group.add(sea.group);
    const thrown = net(THREE, spec); thrown.visible = false; group.add(thrown);
    const rope = tube(THREE, 18, L.ropeM, L.net.rope); rope.mesh.visible = false; group.add(rope.mesh);
    let pieces = null, rod = null, bundle = null, float = null; const jumps = [], fall = [], prize = [], tmp = new V3(), a3 = new V3(), b3 = new V3(), tip = new V3(), up = new V3(0, 1, 0), pts = Array.from({ length: 19 }, () => new V3());
    const node = (n) => (v.model ? v.model.getObjectByName(n) : null), piece = (n) => { const q = pieces && pieces.getObjectByName(n); if (!q) return null; const c = q.clone(true); c.position.set(0, 0, 0); c.traverse((m) => { if (m.isMesh) { m.castShadow = true; m.frustumCulled = false; } }); return c; };
    if (o.gear) o.load(o.gear, (root) => { if (d.gone) return; pieces = root; rod = piece('rod'); bundle = piece('bundle'); float = piece('float'); for (const m of [rod, bundle, float]) if (m) { m.visible = false; group.add(m); if (m !== float) global.VehicleForm.aboard(m); } });
    const say = (id, x, z) => { const s = spec.sounds[id]; if (s && o.sound) o.sound(s.voice, { x: x === undefined ? r.x : x, z: z === undefined ? r.z : z, moving: true, gain: s.gain || 1, pitch: s.pitch }); };
    const world = (n, out) => { const q = node(n); return q ? q.getWorldPosition(out) : out.set(r.x, d.y + 0.6, r.z); };
    /** Where the figure's hand is, or near enough while the body is still on its way. */
    const bones = {}; function bone(name) {
      const D = o.driver, key = name.replace(/[.]/g, '').toLowerCase(); if (!D) return null;
      if (!bones[key] || !bones[key].parent) { bones[key] = null; D.traverse((m) => { if (!bones[key] && m.isBone && m.name.replace(/[.]/g, '').toLowerCase() === key) bones[key] = m; }); }
      return bones[key];
    }
    const of = (side) => o.hand.replace(/r$/, side);
    function hand(side, out) {
      const D = o.driver, B = bone(of(side)); if (!D) return world('cast', out);
      if (B) { /* the palm, a little past the wrist the bone stands at */ B.parent.getWorldPosition(h1); B.getWorldPosition(out); return out.addScaledVector(h1.subVectors(out, h1).normalize(), L.palmM); }
      D.getWorldPosition(out); out.y += 1.1; return out;
    }
    /* An arm put where the work is, over whatever the body is doing: the shoulder and the elbow turned so the palm comes to `to`, the elbow hanging low. */
    const h1 = new V3(), sh = new V3(), el0 = new V3(), wr = new V3(), aim = new V3(), pole = new V3(), qa = new THREE.Quaternion(), qb = new THREE.Quaternion(), held = { r: 0, l: 0 };
    function swing(B, from, to) { qa.setFromUnitVectors(from.normalize(), to.normalize()); B.parent.getWorldQuaternion(qb); B.quaternion.premultiply(qb).premultiply(qa).premultiply(qb.invert()); B.updateMatrixWorld(true); }
    function arm(side, to, k) {
      const H = bone(of(side)), E = H && H.parent, S = E && E.parent; if (!S || !S.isBone || k < 0.01) return;
      S.getWorldPosition(sh); E.getWorldPosition(el0); H.getWorldPosition(wr); const a = sh.distanceTo(el0), b = el0.distanceTo(wr);
      aim.copy(to).sub(sh); aim.multiplyScalar(Math.max(0.1, 1 - L.palmM / Math.max(aim.length(), 0.1))).add(sh).lerp(wr, 1 - k).sub(sh);
      const c = clamp(aim.length(), Math.abs(a - b) + 0.02, a + b - 0.005), x = (a * a - b * b + c * c) / (2 * c), y = Math.sqrt(Math.max(0, a * a - x * x)); aim.normalize();
      pole.set(0, -1, 0).addScaledVector(aim, aim.y); if (pole.lengthSq() < 1e-4) pole.set(1, 0, 0); pole.normalize();
      const elbow = h1.copy(sh).addScaledVector(aim, x).addScaledVector(pole, y); aim.multiplyScalar(c).add(sh);
      swing(S, el0.sub(sh), pole.copy(elbow).sub(sh)); E.getWorldPosition(el0); H.getWorldPosition(wr); swing(E, wr.sub(el0), aim.sub(el0));
    }
    /** Both arms for what is in hand: the rod's grip and the line, or a fish held up by the tail beside them. */
    const side3 = new V3(), fwd3 = new V3(), to3 = new V3(), rodAt = new V3();
    function arms(dt) {
      const R = bone(of('r')), U = R && R.parent && R.parent.parent, Lh = bone(of('l')), Ul = Lh && Lh.parent && Lh.parent.parent; if (!U || !Ul) return;
      const up3 = fall.filter((f) => f.hold && f.t < 0 && f.hold + f.t > 0), rodding = rod && rod.visible && !up3.length, w = r.yaw + o.driver.rotation.y; fwd3.set(Math.sin(w), 0, Math.cos(w));
      for (const s of ['r', 'l']) held[s] += ((rodding || up3[s === 'r' ? 0 : 1] ? 1 : 0) - held[s]) * Math.min(1, dt * 7);
      U.getWorldPosition(sh); Ul.getWorldPosition(el0); side3.subVectors(sh, el0).setY(0).normalize(); const mid = rodAt.copy(sh).add(el0).multiplyScalar(0.5), X = L.arms, B = prize.find((q) => q.t < L.holdS + L.bigFish.turnS + L.bigFish.layS);
      if (B) { /* the big one, a palm under each end of its belly */ const k = 1 - smooth((B.t - L.holdS - L.bigFish.turnS - L.bigFish.layS * 0.6) / (L.bigFish.layS * 0.4)); for (const s of ['r', 'l']) { held[s] = Math.min(k, held[s] + dt * 9); B.f.localToWorld(to3.set(0, L.bigFish.gripM[1], L.bigFish.gripM[0] * (side3.dot(b3.set(0, 0, 1).transformDirection(B.f.matrixWorld)) > 0 ? 1 : -1) * (s === 'r' ? 1 : -1))); arm(s, to3, held[s]); } return; }
      if (rodding) { to3.copy(mid).addScaledVector(fwd3, X.rod[0]).addScaledVector(side3, X.rod[1]); to3.y += X.rod[2]; arm('r', to3, held.r); hand('r', to3).addScaledVector(b3.set(0, 0, 1).applyQuaternion(rod.quaternion), X.apart); arm('l', to3, held.l); return; }
      for (const s of ['r', 'l']) { const q = s === 'r' ? 1 : -1; to3.copy(mid).addScaledVector(fwd3, X.up[0]).addScaledVector(side3, X.up[1] * q); to3.y += X.up[2]; if (up3[q > 0 ? 0 : 1]) arm(s, to3, held[s]); }
    }
    /** A fish leaps clear of the shoal and goes in again. */
    function leap(x, z, a) { const f = piece(L.leaper); if (!f) return; const q = { f, x, z, a, t: 0 }; group.add(f); jumps.push(q); sea.splash(x, z, 5, 1.8); say('leap', x, z); }
    /** The big one: up out of the water into both arms, shown, then laid down on the boards, where it stays till they are home. */
    const lift = (from) => { const f = piece(`fish-${L.big}`); if (!f) return; f.scale.multiplyScalar(L.bigScale); f.position.copy(from); group.add(f); global.VehicleForm.aboard(f); prize.push({ f, from: from.clone(), t: 0, n: prize.length }); };
    const qh = new THREE.Quaternion(), ql = new THREE.Quaternion(), eu = new THREE.Euler();
    function prizes(dt) {
      const B = L.bigFish, D = o.driver, deck = node('helm') && node('helm').parent;
      for (const q of prize) {
        if (q.laid || !D || !deck) continue; q.t += dt; const w = r.yaw + D.rotation.y;
        if (q.t < L.holdS + B.turnS) { /* across the chest, broadside to whoever is looking, then turned with to where it is to lie */
          const R = bone(of('r')), Lh = bone(of('l')); if (R && Lh) { R.parent.parent.getWorldPosition(sh); Lh.parent.parent.getWorldPosition(el0); tmp.copy(sh).add(el0).multiplyScalar(0.5); } else { D.getWorldPosition(tmp); tmp.y += 1.4; }
          tmp.x += Math.sin(w) * B.holdM[0]; tmp.z += Math.cos(w) * B.holdM[0]; tmp.y += B.holdM[1]; const u = smooth(q.t / B.riseS);
          q.f.position.lerpVectors(q.from, tmp, u); q.f.position.y += Math.sin(u * Math.PI) * 0.25; q.f.rotation.set(Math.sin(q.t * 9) * 0.04, w + Math.PI / 2 + Math.sin(q.t * 11) * 0.05 * Math.max(0, 1 - q.t / L.holdS), 0, 'YXZ');
        } else {
          if (!q.at) { deck.attach(q.f); q.at = q.f.position.clone(); q.was = q.f.quaternion.clone(); }
          const u = smooth((q.t - L.holdS - B.turnS) / B.layS); qh.setFromEuler(eu.set(0, Math.PI / 2 + B.turn * q.n, Math.PI / 2, 'YXZ')); ql.copy(q.was).slerp(qh, u); q.f.quaternion.copy(ql);
          q.f.position.lerpVectors(q.at, tmp.set(B.lieM[0], B.lieM[1] + B.thickM * q.n, B.lieM[2]), u); if (u >= 1) { q.laid = true; say('basket'); }
        }
        q.f.updateMatrixWorld(true);
      }
    }
    const toss = (id, from, wait, hold) => { const f = piece(`fish-${id}`); if (!f) return; const box = new THREE.Box3().setFromObject(f), long = box.max.z - box.min.z; f.position.copy(from); f.visible = false; group.add(f); global.VehicleForm.aboard(f); fall.push({ f, from: from.clone(), t: -(wait || 0) - (hold || 0), hold, long, spin: Math.random() * 6 }); };
    /** What a cast brought up: into the baskets, or an empty net shaken out. */
    function land(mark) {
      const G = d.got; if (mark === 'lost' || !G) return;
      hand('r', a3); const from = r.gear === 'net' ? thrown.position.clone().add(b3.set(0, -0.7, 0)) : a3.clone().add(b3.set(0, 0.2, 0));
      if (G.big) { lift(o.level ? b3.set(r.x + (r.float ? r.float.x - r.x : 0) * 0.3, d.y, r.z + (r.float ? r.float.z - r.z : 0) * 0.3) : from); return; }
      const n = r.gear === 'rod' ? L.rodFish[mark] || 1 : L.netFish[mark] || 4; for (let k = 0; k < n; k++) toss(G.fish, from, (r.gear === 'net' ? 0.7 : 0) + k * 0.09, r.gear === 'rod' ? L.holdS : 0);
      d.fill = Math.min(1, (d.fill || 0) + (mark === 'clean' ? 0.45 : 0.3));
    }
    const d = {
      run: r, group, fig: o.fig, water: true, fill: 0, got: null, cam: null, yaw: r.yaw, t: 0,
      step(dt) {
        /* the walking ring sails her: up to go, down to back, sideways to turn; the keys do the same */
        const P = you.pad, K = you.keys, on = (...n) => (n.some((q) => K.has(q)) ? 1 : 0), fwd = (P.has('fwd') ? you.padFwd || 1 : 0) - (P.has('back') ? 1 : 0) + on('w', 'arrowup') - on('s', 'arrowdown'), turn = ((P.has('turnR') || P.has('right') ? 1 : 0) - (P.has('turnL') || P.has('left') ? 1 : 0)) * (you.padTurn || 1) + on('d', 'e', 'arrowright') - on('a', 'q', 'arrowleft');
        if (d.crew) { if (!d.gone) mate(r, { spec, gear: r.gear, slipS: d.crew, seed: o.seed }); } else { r.push = clamp(fwd, -1, 1); r.turn = clamp(turn, -1, 1); }
        r.step(dt); d.t += dt; draw(dt);
        you.x = r.x; you.z = r.z;
      },
      update(dt) { sea.update(dt, d.t); },
      camera,
      state: () => ({ phase: r.phase, casts: r.casts, gear: r.gear, power: r.power(), band: r.phase === 'swing' || r.phase === 'sail' ? r.band() : null, near: (() => { const n = r.nearest(); return n && { d: n.d, bear: wrap(Math.atan2(n.s.x - r.x, n.s.z - r.z) - r.yaw) }; })(), pull: r.fight ? r.fight.pull : 0, left: r.fight ? clamp(r.fight.left / spec.rod.lineM, 0, 1.5) : 0, full: !!(r.thrown && r.thrown.full), last: r.last, got: d.got, speed: r.v, marks: r.marks }),
      dispose() {
        d.gone = true; v.helm = null; v.sea = d.wasSea; for (const m of [rod, bundle, float]) if (m) group.remove(m); if (o.driver && o.driver.parent) o.driver.parent.remove(o.driver); for (const q of prize) if (q.f.parent) q.f.parent.remove(q.f);
        if (d.cam && d.fov) { d.cam.fov = d.fov; d.cam.updateProjectionMatrix(); } sea.dispose(); thrown.userData.dispose(); rope.dispose();
      },
    };
    d.wasSea = v.sea || 1;

    function draw(dt) {
      const busy = r.busy(), aim = r.aim(), F = r.float, T = r.thrown, ph = r.phase, ang = T ? Math.atan2(T.x - r.x, T.z - r.z) : F ? Math.atan2(F.x - r.x, F.z - r.z) : aim.yaw;
      d.y = d.y === undefined ? o.level(r.x, r.z) : mix(d.y, o.level(r.x, r.z), Math.min(1, dt * 2)); o.fig.position.set(r.x, d.y, r.z); o.fig.rotation.set(0, r.yaw, 0);
      v.sea = d.wasSea * (o.weather && o.weather.windy ? L.windySea : 1);
      d.heel = (d.heel || 0) + (r.spin * DEG / spec.boat.turnDegPerS * spec.boat.heelDeg * clamp(r.v / 3, 0, 1) - (d.heel || 0)) * Math.min(1, dt * 1.6);
      d.lift = (d.lift || 0) + (clamp(r.v / spec.boat.topMps, 0, 1) * -1.6 - (d.lift || 0)) * Math.min(1, dt); v.helm = { pitch: d.lift / DEG, roll: d.heel / DEG };
      global.VehicleForm.animate(o.vehicle, dt, Math.abs(r.v));
      const rud = node('rudder'), sail = node('sail'); if (rud) rud.rotation.y = -r.spin * 0.7; if (sail) { /* yard topped up and cloth gathered to the mast while they fish, so it is clear of the throw */ d.furl = (d.furl || 0) + ((busy ? 1 : 0) - (d.furl || 0)) * Math.min(1, dt * 2.6); const [wide, long] = spec.boat.furled; sail.scale.set(mix(1, wide, d.furl), 1, mix(1, long, d.furl)); sail.rotation.y = (Math.sin(d.t * 0.5) * 0.03 + r.spin * 0.12) * (1 - d.furl); }
      for (const [k, n] of ['catch-1', 'catch-2'].entries()) { const q = node(n); if (q) { const f = clamp(d.fill * 2 - k, 0, 1); q.visible = f > 0.03; q.scale.set(1, Math.max(0.05, f), 1); } }
      o.fig.updateMatrixWorld(true);
      if (o.driver && node('helm')) {
        if (o.driver.parent !== node('helm').parent) node('helm').parent.add(o.driver);
        /* at the tiller while she sails, at the side to fish */
        const to = busy ? (ph === 'haul' ? 'haul' : 'cast') : 'helm', m0 = node(to), q = { position: tmp.copy(m0.position).setX(busy ? m0.position.x * r.side : m0.position.x) }, far = Math.hypot(o.driver.position.x - q.position.x, o.driver.position.z - q.position.z), st = Math.min(far, dt * 3.2); d.walking = far > 0.06;
        if (!d.stood) { o.driver.position.copy(q.position); d.stood = true; } else if (far > 1e-4) { o.driver.position.x += ((q.position.x - o.driver.position.x) / far) * st; o.driver.position.z += ((q.position.z - o.driver.position.z) / far) * st; } o.driver.position.y = q.position.y;
        const laying = prize.find((q) => !q.laid && q.t >= L.holdS), face = laying ? Math.atan2(L.bigFish.lieM[0] - o.driver.position.x, L.bigFish.lieM[2] - o.driver.position.z) : ph === 'show' && d.eye && r.last && r.last.mark !== 'lost' ? d.eye.a - r.yaw : busy ? ang - r.yaw : 0; o.driver.rotation.y += wrap(face - o.driver.rotation.y) * Math.min(1, dt * 7);
        const motion = d.walking ? null : laying ? 'lay' : ph === 'swing' ? 'cast' : ph === 'fly' ? 'cast' : ph === 'haul' || ph === 'reel' ? 'haul' : ph === 'show' && fall.some((f) => f.hold && f.t < 0) ? 'haul' : null, m = motion ? spec.driver[motion] : null;
        if (o.driver.userData.body) global.TownLife.animate(o.driver.userData.body, { walking: d.walking, speed: 1.4, motion: m }, dt);
        if ((d.dressed = (d.dressed || 0) - dt) <= 0) { global.VehicleForm.aboard(o.driver); d.dressed = 0.4; }
        o.driver.updateMatrixWorld(true);
      }
      /* foam at the bow and astern while she moves */
      d.wake = (d.wake || 0) + Math.abs(r.v) * dt; if (d.wake > 1.1 && Math.abs(r.v) > 0.5) { d.wake = 0; const s = Math.sin(r.yaw), c = Math.cos(r.yaw), k = clamp(r.v / spec.boat.topMps, 0.15, 1); for (const q of [-1, 1]) { sea.foam(r.x - s * 3.5 + c * q * 0.5, r.z - c * 3.5 - s * q * 0.5, 1.5, 2.6, 0.45 * k); if (k > 0.4) sea.foam(r.x + s * 2.7 + c * q * 0.9, r.z + c * 2.7 - s * q * 0.9, 0.9, 1.2, 0.4 * k); } }
      if (!busy && Math.abs(r.v) < 0.5 && Math.random() < dt * 0.4) sea.ring(r.x, r.z, 5, 3.2, 0.3);
      prizes(dt); casting(dt, ang); fish(dt); told();
    }

    /** The net, the rod, the line and the float, by where the cast has got to. */
    function casting(dt, ang) {
      const ph = r.phase, T = r.thrown, F = r.float, k = r.at, N = spec.net, P = spec.rod, dx = Math.sin(ang), dz = Math.cos(ang), y = T ? o.level(T.x, T.z) : F ? o.level(F.x, F.z) : d.y; arms(dt); hand('r', a3);
      const isNet = r.gear === 'net' && ph !== 'sail', isRod = r.gear === 'rod' && ph !== 'sail';
      if (bundle) { bundle.visible = isNet && ph === 'swing' && !d.walking; if (bundle.visible) { const s = Math.sin(k * TAU / N.swingS * 1) * 0.5; bundle.position.copy(a3); bundle.position.x += dx * s * 0.4; bundle.position.z += dz * s * 0.4; bundle.position.y -= 0.35; bundle.rotation.set(0, ang, 0); } }
      const S = thrown.userData.shape; let end = null; sea.gather = null;
      thrown.visible = isNet && !!T && ph !== 'swing' && !(ph === 'show' && k > 1.4);
      if (thrown.visible) {
        thrown.rotation.set(0, 0, 0);
        if (ph === 'fly') { const u = clamp(k / N.flyS, 0, 1), e = smooth(u); d.from = d.from || a3.clone(); thrown.position.set(mix(d.from.x, T.x, e), mix(d.from.y, y + 0.06, u * u) + Math.sin(u * Math.PI) * (1.1 + 0.9 * T.p), mix(d.from.z, T.z, e)); thrown.rotation.set(dz * 0.5 * (1 - u), 0, -dx * 0.5 * (1 - u)); S({ open: clamp(0.12 + 1.25 * smooth(u * 1.35), 0, 1), dome: 0.55 * (1 - u) + 0.05, spin: u * 4, wave: 0.05 * (1 - u), t: d.t }); }
        else if (ph === 'sink') { const full = T.full ? clamp((k - T.bulge) / 0.3, 0, 1) : 0, u = clamp(k / 1.2, 0, 1); thrown.position.set(T.x, y + 0.05 + 0.36 * full * (1 + 0.16 * Math.sin(d.t * 17)), T.z); S({ open: 1 - 0.1 * u - 0.12 * full, dome: 0.04 + 0.34 * full, spin: 4, wave: 0.012 + 0.05 * full, t: d.t, fade: mix(mix(1, 0.42, u), 1, full) }); if (T.on) sea.gather = { s: T.s, x: T.x, z: T.z, k: smooth(k / Math.max(0.5, T.bulge)) }; if (full && Math.random() < dt * 9) { const a = Math.random() * TAU, q = Math.random(); sea.splash(T.x + Math.cos(a) * q, T.z + Math.sin(a) * q, 3, 2.2); sea.ring(T.x + Math.cos(a) * q, T.z + Math.sin(a) * q, 0.8, 0.7); } }
        else { /* hauled: drawn in over the water with its bag clear of it, up beside the fisher (on the baskets' side, where the view sees it), then in over the side */
          const inb = ph === 'show', u = inb ? 1 : clamp(k / N.haulS, 0, 1), e = clamp(u / 0.72, 0, 1) ** 1.15, h = smooth((u - 0.6) / 0.4), w = inb ? smooth(k / 0.8) : 0, aft = L.haulAftM, ax = -Math.sin(r.yaw) * aft, az = -Math.cos(r.yaw) * aft, reach = mix(L.haulOutM, 0.15, w);
          thrown.position.set(mix(T.x, r.x + ax + dx * reach, e), mix(y + mix(0.3, 0.75, smooth(u / 0.5)), d.y + L.haulUpM - 0.35 * w, h), mix(T.z, r.z + az + dz * reach, e));
          S({ open: mix(0.8, 0.42, e), dome: mix(0.3, 0.7, e), bag: smooth(u * 2), spin: 4 + 0.1 * Math.sin(d.t * 5), wave: 0.02, t: d.t, fade: inb ? 1 - smooth((k - 0.9) / 0.5) : 1 });
          if (h < 0.5 && Math.random() < dt * 12) { sea.foam(thrown.position.x, thrown.position.z, 0.7, 0.8, 0.2); if (Math.random() < 0.5) sea.splash(thrown.position.x, thrown.position.z, 2, 1.6); }
          d.catching(u, T, ph);
        }
        end = thrown.position;
      }
      if (ph !== 'fly') d.from = null; if (ph !== 'haul' && ph !== 'show') d.catching(0, null, ph);
      /* the rod in the hand, bent to the fish, its line to the float */
      if (rod) {
        rod.visible = isRod && !d.walking && !(ph === 'show' && r.last && r.last.mark !== 'lost');
        if (rod.visible) {
          const f = r.fight, bend = f ? f.pull : 0, lob = ph === 'lob' ? Math.sin(clamp(k / P.lobS, 0, 1) * Math.PI) : 0, el = (ph === 'show' ? 62 : 34) + 20 * bend - 0 + 34 * lob + (ph === 'bite' ? 5 : 0); d.el = (d.el || 40) + (el - (d.el || 40)) * Math.min(1, dt * 8); const c = Math.cos(d.el / DEG), s = Math.sin(d.el / DEG);
          b3.set(dx * c, s, dz * c); rod.position.copy(a3); rod.quaternion.setFromUnitVectors(tmp.set(0, 0, 1), b3); rod.updateMatrixWorld(true); tip.copy(a3).addScaledVector(b3, L.rodM);
        }
      }
      if (float) float.visible = false;
      if (isRod && F && rod && rod.visible) {
        const f = r.fight, u = f ? clamp(1 - f.left / P.lineM, -0.4, 1) : 0, out = ph === 'lob' ? clamp(k / P.lobS, 0, 1) : 1; b3.set(mix(F.x, r.x + dx * 1.6, Math.max(0, u)), y, mix(F.z, r.z + dz * 1.6, Math.max(0, u)));
        if (f && f.run) { b3.x += dz * Math.sin(d.t * 2.4) * 1.2; b3.z -= dx * Math.sin(d.t * 2.4) * 1.2; }
        if (ph === 'lob') b3.set(mix(tip.x, F.x, out), mix(tip.y, y, out * out) + Math.sin(out * Math.PI) * 0.8, mix(tip.z, F.z, out)); if (ph === 'show') b3.copy(tip).add(tmp.set(0, -1.9, 0));
        if (float && ph !== 'show') { float.visible = true; const dip = ph === 'bite' ? 0.2 : ph === 'reel' ? 0.12 : 0; float.position.copy(b3); float.position.y += (ph === 'lob' ? 0 : 0.02 + Math.sin(d.t * 2.3) * 0.02) - dip; float.rotation.set(ph === 'wait' ? Math.sin(d.t * 1.7) * 0.12 : 0, 0, ph === 'reel' ? 0.5 : 0); }
        if (ph === 'reel' && Math.random() < dt * (f.run ? 5 : 2.5)) { sea.ring(b3.x, b3.z, f.run ? 1.6 : 0.8, 0.8); if (f.run) sea.splash(b3.x, b3.z, 3, 2.4); } if (ph === 'bite' && Math.random() < dt * 4) sea.ring(b3.x, b3.z, 1.1, 0.7);
        end = b3;
      }
      const line = isRod && end, from = line ? tip : a3; rope.mesh.visible = !!end && !(ph === 'show' && isNet && k > 1); if (!rope.mesh.visible) return;
      rope.mesh.scale.setScalar(1); const len = from.distanceTo(end), taut = ph === 'reel' ? r.fight.pull : ph === 'haul' ? 0.9 : ph === 'show' ? 1 : 0.2, sag = Math.min(1.1, len * 0.12) * (1 - taut);
      for (let i = 0; i <= 18; i++) { const u = i / 18; pts[i].lerpVectors(from, end, u); pts[i].y -= Math.sin(u * Math.PI) * sag; if (pts[i].y < y + 0.02) pts[i].y = y + 0.02; }
      rope.lay((i) => pts[i]);
    }
    /** The fish in the net as it comes up. */
    let sack = null; d.catching = (u, T, ph) => {
      const show = T && T.on && (ph === 'haul' || (ph === 'show' && r.at < 1)); if (!show) { if (sack) sack.visible = false; return; }
      if (!sack && pieces) { sack = new THREE.Group(); for (let i = 0; i < L.sackFish; i++) { const f = piece(`fish-${o.kind ? o.kind('net') : L.leaper}`) || piece(L.leaper); if (!f) break; const a = i * 2.4; const q = 0.34 * (1 - 0.12 * (i % 6)); f.position.set(Math.cos(a) * q, -0.4 - (i % 6) * 0.12, Math.sin(a) * q); f.rotation.set(1.1 + i, a, i * 0.7); f.scale.multiplyScalar(L.sackScale); sack.add(f); } group.add(sack); }
      if (!sack) return; sack.visible = true; sack.position.copy(thrown.position); sack.rotation.y = Math.sin(d.t * 6) * 0.3; const g = clamp(u / 0.25, 0, 1); sack.scale.setScalar(Math.max(0.01, g) * (r.thrown.true ? 1 : 0.8)); sack.children.forEach((f, i) => { f.rotation.z = i * 0.7 + Math.sin(d.t * 22 + i * 3) * 0.35; f.visible = i < (T.true && T.timely ? L.sackFish : L.sackFish * 0.55); });
    };
    /** Fish tossed into the baskets, and the ones that leap out at the shoal. */
    function fish(dt) {
      for (const j of [...jumps]) { j.t += dt; const u = j.t / 0.75; if (u >= 1) { group.remove(j.f); jumps.splice(jumps.indexOf(j), 1); sea.ring(j.x + Math.cos(j.a) * 0.9, j.z + Math.sin(j.a) * 0.9, 1.3, 1.1); sea.splash(j.x + Math.cos(j.a) * 0.9, j.z + Math.sin(j.a) * 0.9, 5, 1.7); continue; } j.f.position.set(j.x + Math.cos(j.a) * 0.9 * u, o.level(j.x, j.z) + Math.sin(u * Math.PI) * 0.6 - 0.05, j.z + Math.sin(j.a) * 0.9 * u); j.f.rotation.set(-(0.9 - 1.8 * u), Math.PI / 2 - j.a, 0, 'YXZ'); }
      for (const f of [...fall]) {
        f.t += dt;
        if (f.t < 0) { /* the best of the rod's catch is held up to the view first, by the tail, a fish to a hand */
          if (f.hold && f.hold + f.t > 0 && o.driver) { const s = fall.indexOf(f) % 2 ? 'l' : 'r', w = r.yaw + o.driver.rotation.y; hand(s, f.from); f.from.y -= f.long / 2 - 0.06; f.f.visible = true; f.f.position.copy(f.from); f.f.rotation.set(Math.PI / 2 + Math.sin(d.t * 9) * 0.05, w + Math.PI / 2, Math.sin(d.t * 7) * 0.06, 'YXZ'); }
          continue;
        }
        f.f.visible = true; const u = f.t / 0.7; world(fall.indexOf(f) % 2 ? 'basket-2' : 'basket-1', tmp); if (u >= 1) { group.remove(f.f); fall.splice(fall.indexOf(f), 1); if (!d.thud || d.t - d.thud > 0.25) { say('basket'); d.thud = d.t; } continue; } f.f.position.lerpVectors(f.from, tmp, u); f.f.position.y += Math.sin(u * Math.PI) * 0.7; f.f.rotation.set(f.spin + u * 5, f.spin, 0); }
    }
    /** What the outing says, heard and seen. */
    function told() {
      for (const w of r.hear()) {
        d.word = { id: w.what, why: w.why, at: d.t }; say(w.what, w.x, w.z);
        if (w.what === 'splash') { sea.splash(w.x, w.z, 16, 2.6); for (let k = 0; k < 7; k++) { const a = (k / 7) * TAU; sea.foam(w.x + Math.cos(a) * 1.35, w.z + Math.sin(a) * 1.35, 1, 1.3, 0.7); } sea.ring(w.x, w.z, 3.2, 1.8, 0.6); sea.ring(w.x, w.z, 4.6, 2.6, 0.4); }
        if (w.what === 'plop') { sea.ring(w.x, w.z, 1.2, 1.3); sea.splash(w.x, w.z, 4, 1.5); }
        if (w.what === 'bulge') { sea.ring(w.x || r.thrown.x, w.z || r.thrown.z, 2.4, 1.2, 0.7); }
      }
    }

    /**
     * The view. Sailing: from astern, over the sail's foot. Fishing: from the quarter, past the fisher's shoulder to the water the cast lands on.
     * With a catch up: from the water, back at the fisher and the baskets. Each view is a way round the boat (deg from the way she heads, or from
     * the way the cast goes), a distance, a height and the point looked at, and the camera moves between them.
     */
    function camera(cam) {
      const busy = r.busy(), ph = r.phase, T = r.thrown, F = r.float, tall = cam.aspect < 1, W = ph === 'show' ? V.show : busy ? V.fish : V.sail, k = tall ? { ...W, ...W.tall } : W, now = d.t, dt = clamp(now - (d.camT === undefined ? now - 1 : d.camT), 0, 1); d.camT = now;
      const at = T || F, ang = at ? Math.atan2(at.x - r.x, at.z - r.z) : r.aim().yaw, out = at ? Math.hypot(at.x - r.x, at.z - r.z) : r.aim().d || 6, e = 1 - Math.exp(-dt * (busy ? 2.4 : 1.7));
      const way = busy ? ang : r.yaw, turn = busy ? r.side : 1, from = way + Math.PI - turn * k.roundDeg / DEG, ahead = busy && ph !== 'show' ? clamp(out * k.shareOut, 2.4, 7) : k.aheadM, lx = Math.sin(way) * ahead - Math.sin(way - turn * Math.PI / 2) * (k.aftM || 0), lz = Math.cos(way) * ahead - Math.cos(way - turn * Math.PI / 2) * (k.aftM || 0);
      if (!d.eye) d.eye = { a: from, away: k.awayM, up: k.upM, x: lx, z: lz, y: k.lookM };
      const E = d.eye; E.a = wrap(E.a + wrap(from - E.a) * e); E.away = mix(E.away, k.awayM + (busy && ph !== 'show' ? Math.max(0, out - 8) * 0.35 : 0), e); E.up = mix(E.up, k.upM, e); E.x = mix(E.x, lx, e); E.z = mix(E.z, lz, e); E.y = mix(E.y, k.lookM, e);
      cam.position.set(r.x + Math.sin(E.a) * E.away, d.y + E.up, r.z + Math.cos(E.a) * E.away); cam.position.y = Math.max(cam.position.y, o.level(cam.position.x, cam.position.z) + 1.6);
      cam.lookAt(a3.set(r.x + E.x, d.y + E.y, r.z + E.z)); you.yaw = Math.atan2(r.x + E.x - cam.position.x, r.z + E.z - cam.position.z); you.pitch = 0;
      d.fov = d.fov || cam.fov; const f = clamp(2 * Math.atan(Math.tan(V.widthDeg / 2 / DEG) / cam.aspect) * DEG, Math.min(d.fov, V.tallestDeg), V.tallestDeg); if (Math.abs(cam.fov - f) > 0.01) { cam.fov = f; cam.updateProjectionMatrix(); } d.cam = cam;
    }
    return d;
  }

  global.Fishing = { on, berth, run, mate, net, stage };
})(typeof window !== 'undefined' ? window : globalThis);
