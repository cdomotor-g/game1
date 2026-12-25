/*
 * steam.js - what a steam engine does: the work inside it, and the smoke and steam that comes out.
 *
 * Two things, and nothing here names an engine or types one of its sizes:
 *
 *   The WORKING (Steam.engine, Steam.step, Steam.driver, Steam.score) is plain sums with no picture in it, off
 *   components.json world.drive: fire, water and steam in the boiler, the regulator that lets the steam to the
 *   cylinders, the brake, the hill, and how neatly it stopped. tools/check-drive.mjs drives every railway in the
 *   game with it. Looks and feel only: the table never hears of any of it, and a trip is the same days either way.
 *
 *   The CLOUDS (Steam.plume, Steam.breathe) are one mesh a train: soft billows, each a flat card that always faces
 *   you, drawn in the page and lit from above. A chimney puffs on every stroke of the pistons, four to a turn of the
 *   driving wheels, so it is in time with the rods; steam jets from the cylinders as it pulls away, from the whistle
 *   and from the safety valve. How much and how big is components.json vehicleModel.train.steam.
 *
 * It is on while components.json world.drive says `live` (Steam.on); ?drive=off is without it.
 */
(function (global) {
  'use strict';
  const D = () => global.GameData;
  const RAW = () => (D() && D().raw) || {};
  const K = () => ((RAW().components || {}).world || {}).drive;
  const S = () => (((RAW().components || {}).vehicleModel || {}).train || {}).steam;
  const asked = typeof location !== 'undefined' ? new URLSearchParams(location.search).get('drive') : null;
  const on = () => !!(K() && S() && (asked === 'on' || (K().live && asked !== 'off')));
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));

  /* ------------------------------------------------------------ the working */

  /** An engine standing at the platform with steam up. Everything runs 0 to 1 but the speed (metres a second) and the coal (shovelfuls). */
  function engine(spec, coal) {
    const B = spec.start;
    return { v: 0, steam: B.steam, water: B.water, fire: B.fire, coal, fed: 0, blowing: false, slipping: false, priming: false, plug: false, filling: false, used: 0, t: 0 };
  }

  /**
   * One moment of the engine. `c` is what the driver holds: regulator and brake 0 to 1, whistle, back (the lever is in
   * reverse). `slope` is the rise of the line ahead, in metres a metre. Returns the metres run, forward of the engine.
   */
  function step(e, c, dt, spec, slope) {
    const M = spec.move, B = spec.boiler, reg = clamp(c.regulator || 0, 0, 1), brake = clamp(c.brake || 0, 0, 1);
    e.t += dt;
    /* the fire burns down, faster the harder the engine is drawing on it; fresh coal takes a moment to catch */
    if (e.fed > 0) { const lit = Math.min(e.fed, dt * B.catchPerS); e.fed -= lit; e.fire = Math.min(1, e.fire + lit); }
    e.fire = Math.max(B.ember, e.fire - dt * B.burnPerS * (B.burnIdle + (1 - B.burnIdle) * reg));
    /* water: spent as steam, put back by the injector, which cools the boiler a little */
    const pace = Math.abs(e.v) / M.topMps, drawn = reg * (B.drawStart + (1 - B.drawStart) * pace);
    e.water = Math.max(0, e.water - dt * B.waterPerS * drawn);
    if (e.filling) { e.water = Math.min(1, e.water + dt * B.fillPerS); e.steam -= dt * B.fillCools; if (e.water >= B.fillStopsAt) e.filling = false; }
    e.priming = e.water > B.primesAbove;
    if (e.water <= 0) e.plug = true;
    if (e.plug) { e.fire = Math.min(e.fire, B.plugFire); if (e.water > B.plugClearsAt) e.plug = false; }
    /* steam: raised by the fire while there is water over it, spent by the cylinders and the whistle */
    const heat = e.water > B.lowWater ? 1 : 0.35 + (0.65 * e.water) / B.lowWater;
    e.steam += dt * (B.raisePerS * e.fire * heat - B.steamPerS * drawn - B.leakPerS - (c.whistle ? B.whistlePerS : 0));
    if (e.steam > 1) e.blowing = true;
    if (e.blowing) { e.steam -= dt * B.blowPerS; if (e.steam < B.blowStopsAt) e.blowing = false; }
    e.steam = clamp(e.steam, B.floor, 1.02);
    /* the pull: steam times regulator, falling away as it runs faster than the boiler can fill the cylinders */
    const way = c.back ? -1 : 1, speed = e.v * way;
    let pull = M.pull * reg * (0.25 + 0.75 * e.steam) * (e.priming ? M.primingPull : 1) * Math.min(1, M.fullPullTo / Math.max(0.1, speed));
    e.slipping = reg > M.slipOver && Math.abs(e.v) < M.slipBelow && e.steam > M.slipSteam;
    if (e.slipping) pull *= M.slipPull;
    const hold = (M.roll + M.air * e.v * e.v) + M.brake * brake;
    const before = e.v;
    e.v += dt * (pull * way - 9.8 * M.slopeFelt * clamp(slope || 0, -M.slopeMost, M.slopeMost));
    const drag = dt * hold;
    e.v = Math.abs(e.v) <= drag ? 0 : e.v - Math.sign(e.v) * drag;
    if (c.back) e.v = Math.max(e.v, -M.backMps);
    e.v = clamp(e.v, -M.backMps, M.topMps * 1.15);
    const run = ((before + e.v) / 2) * dt;
    e.used += Math.abs(run);
    return run;
  }

  /** Put a shovelful on. False when the tender is empty or the grate is full. */
  function shovel(e, spec) {
    const B = spec.boiler;
    if (e.coal <= 0 || e.fire + e.fed > 1 - B.shovel * 0.35) return false;
    e.coal--; e.fed += B.shovel;
    return true;
  }

  /** What the crew does for you: `fireman` keeps the coal and the water; `driver` also drives, `togo` metres short of the mark. */
  function fireman(e, spec) {
    const F = spec.crew;
    if (e.fire + e.fed < F.coalAt) shovel(e, spec);
    if (e.water < F.waterAt) e.filling = true;
  }
  function driver(e, c, togo, spec) {
    const M = spec.move, F = spec.crew;
    /* the fastest it can be going here and still stop at the mark with a gentle brake */
    const safe = Math.sqrt(2 * M.brake * F.brakeEase * Math.max(0, togo)), want = Math.min(M.topMps * F.pace, safe);
    c.back = false;
    if (togo < 0.3) { c.regulator = 0; c.brake = 1; return; }
    const over = e.v - want;
    c.brake = over > 0 ? clamp(F.brakeEase + over * 0.6, 0, 1) : 0;
    const r = over > -0.15 ? 0 : clamp(-over * 0.35, 0.12, e.v < M.slipBelow ? M.slipOver - 0.1 : 0.85);
    c.regulator += clamp(r - c.regulator, -0.04, 0.02);
    if (over > 0.1) c.regulator = 0;
  }

  /** How neatly it stopped: metres off the mark and how hard it met the buffers, as stars and a word for the sheet. */
  function score(offM, hitMps, spec) {
    const P = spec.platform, far = Math.abs(offM);
    if (hitMps > P.hardHitMps) return { stars: 0, say: 'hit' };
    if (hitMps > 0) return { stars: 1, say: 'touched' };
    const k = P.starsWithinM.findIndex((m) => far <= m);
    return { stars: k < 0 ? 1 : 3 - k, say: k === 0 ? 'neat' : k === 1 ? 'good' : offM > 0 ? 'short' : 'long' };
  }

  /* ------------------------------------------------------------ the clouds */

  /** Daylight, 0 night to 1 noon, shared by every cloud: the page sets it each frame. */
  const daylight = { value: 1 };

  /** Four billows on one sheet, each a heap of soft rounds with ragged edges: alpha in alpha, relief in the red. */
  let sheetTex = null;
  function sheet(THREE) {
    if (sheetTex) return sheetTex;
    const N = 128, c = document.createElement('canvas'); c.width = c.height = N * 2;
    const g = c.getContext('2d');
    let s = 11; const r = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    for (let q = 0; q < 4; q++) {
      const ox = (q % 2) * N, oy = Math.floor(q / 2) * N;
      g.save(); g.beginPath(); g.rect(ox, oy, N, N); g.clip();
      for (let k = 0; k < 46; k++) {
        const a = r() * Math.PI * 2, d = Math.sqrt(r()) * N * 0.27, x = ox + N / 2 + Math.cos(a) * d, y = oy + N / 2 + Math.sin(a) * d, R = N * (0.07 + r() * 0.14) * (1.25 - d / (N * 0.4));
        const lift = 150 + Math.round(105 * r()), f = g.createRadialGradient(x - R * 0.2, y - R * 0.3, 0, x, y, R);
        f.addColorStop(0, `rgba(${lift},${lift},${lift},.42)`); f.addColorStop(0.55, `rgba(${lift - 25},${lift - 25},${lift - 25},.24)`); f.addColorStop(1, `rgba(${lift - 60},${lift - 60},${lift - 60},0)`);
        g.fillStyle = f; g.beginPath(); g.arc(x, y, R, 0, Math.PI * 2); g.fill();
      }
      g.restore();
    }
    sheetTex = new THREE.CanvasTexture(c); sheetTex.generateMipmaps = true; sheetTex.minFilter = THREE.LinearMipmapLinearFilter;
    return sheetTex;
  }

  const VERT = `
    attribute vec4 at; attribute vec4 look; varying vec2 vUv; varying vec2 vUp; varying float vAlpha; varying float vTone;
    #include <fog_pars_vertex>
    void main() {
      float a = look.y, c = cos(a), s = sin(a);
      vec2 p = position.xy, q = vec2(c * p.x - s * p.y, s * p.x + c * p.y);
      vec2 cell = vec2(mod(look.w, 2.0), floor(look.w / 2.0));
      vUv = (p * 0.96 + 0.5 + cell) * 0.5; vUp = q; vAlpha = look.x; vTone = look.z;
      vec4 mvPosition = modelViewMatrix * vec4(at.xyz, 1.0);
      mvPosition.xy += q * at.w;
      gl_Position = projectionMatrix * mvPosition;
      #include <fog_vertex>
    }`;
  const FRAG = `
    uniform sampler2D map; uniform vec3 light; uniform vec3 shade; uniform vec3 soot; uniform float day;
    varying vec2 vUv; varying vec2 vUp; varying float vAlpha; varying float vTone;
    #include <fog_pars_fragment>
    void main() {
      vec4 t = texture2D(map, vUv);
      float a = t.a * vAlpha; if (a < 0.004) discard;
      float up = clamp(0.5 + vUp.y * 1.15 + (t.r - 0.72) * 1.6, 0.0, 1.0);
      vec3 col = mix(mix(shade, light, up), soot * (0.55 + 0.6 * up), vTone) * mix(0.16, 1.0, day);
      gl_FragColor = vec4(col, a);
      #include <encodings_fragment>
      #include <fog_fragment>
    }`;

  /** A train's clouds: { mesh, puff(o), update(dt, back) }. Positions are the train's own metres, and what is in the air is left `back` metres a second behind. */
  function plume(THREE, spec) {
    const n = spec.most, geo = new THREE.InstancedBufferGeometry(), quad = new THREE.PlaneGeometry(1, 1);
    geo.index = quad.index; geo.setAttribute('position', quad.attributes.position); geo.instanceCount = 0;
    const at = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4), look = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4);
    at.setUsage(THREE.DynamicDrawUsage); look.setUsage(THREE.DynamicDrawUsage);
    geo.setAttribute('at', at); geo.setAttribute('look', look);
    const lin = (hex) => new THREE.Color(hex).convertSRGBToLinear();
    const mat = new THREE.ShaderMaterial({
      vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false, fog: true,
      uniforms: Object.assign(THREE.UniformsUtils.clone(THREE.UniformsLib.fog), { map: { value: sheet(THREE) }, light: { value: lin(spec.light) }, shade: { value: lin(spec.shade) }, soot: { value: lin(spec.soot) }, day: daylight }),
    });
    const mesh = new THREE.Mesh(geo, mat); mesh.frustumCulled = false; mesh.renderOrder = 5; mesh.name = 'steam';
    const live = [];
    return {
      mesh, live,
      puff(o) { if (live.length >= n) live.shift(); live.push(Object.assign({ age: 0, spin: Math.random() * 6.3, turn: (Math.random() - 0.5) * 0.9, face: Math.floor(Math.random() * 4), vx: 0, vy: 0, vz: 0, slow: 1.4, soot: 0 }, o)); },
      update(dt, back) {
        for (let i = live.length - 1; i >= 0; i--) if ((live[i].age += dt) > live[i].life) live.splice(i, 1);
        live.forEach((p, i) => {
          const k = p.age / p.life, slow = Math.exp(-p.slow * dt);
          p.x += p.vx * dt; p.y += (p.vy + p.rise) * dt; p.z += (p.vz - back) * dt;
          p.vx *= slow; p.vy *= slow; p.vz *= slow; p.spin += p.turn * dt;
          at.setXYZW(i, p.x, p.y, p.z, p.from + (p.to - p.from) * Math.pow(k, 0.55));
          look.setXYZW(i, p.alpha * Math.min(1, p.age * 14) * Math.pow(1 - k, 1.1), p.spin, p.soot, p.face);
        });
        geo.instanceCount = live.length; at.needsUpdate = look.needsUpdate = true;
      },
    };
  }

  /** The kinds of cloud, each off its own numbers: `from` a point in the train's metres, `dir` the way it is blown. */
  function send(pl, kind, from, dir, k, soot) {
    const r = () => Math.random() - 0.5, sp = kind.speedMps * (0.75 + 0.5 * k);
    for (let n = 0; n < (kind.many || 1); n++) pl.puff({ slow: kind.slow || 1.4, x: from.x + r() * kind.spreadM, y: from.y, z: from.z + r() * kind.spreadM, vx: dir[0] * sp + r() * kind.jitter, vy: dir[1] * sp * (1 - 0.28 * n) + r() * kind.jitter * 0.5, vz: dir[2] * sp + r() * kind.jitter,
      rise: kind.riseMps, from: kind.fromM * (0.7 + 0.6 * k), to: kind.toM * (0.7 + 0.5 * k) * (0.85 + Math.random() * 0.3), life: kind.lifeS * (0.8 + Math.random() * 0.4), alpha: kind.alpha * (0.45 + 0.55 * k), soot: soot || 0 });
  }

  /**
   * One frame of an engine's breath. `v` is the train's own record (docs/js/vehicleform.js): v.steam { pl, at: { smoke,
   * left, right, whistle } }, and v.works, what the driver has it doing - or nothing, for a train nobody drives, which
   * works as hard as its speed says. `turn` is how far round its driving wheel is, in radians. Calls v.onBeat(k) on each stroke.
   */
  function breathe(v, dt, speed, turn, back) {
    const st = v.steam, A = S(), at = st.at;
    const w = v.works || { regulator: speed > 0.05 ? A.unattended : 0 };
    st.moving = speed > 0.05 ? (st.moving || 0) + dt : 0;
    if (w.coaled) { st.soot = 1; w.coaled = false; }
    st.soot = Math.max(0, (st.soot || 0) - dt / A.sootS);
    const reg = w.regulator || 0, beat = Math.floor(Math.abs(turn) / (Math.PI / 2));
    /* the chimney: a puff on every stroke while it is drawing steam, a thin breath when it is not */
    if (beat !== st.beat) {
      const was = st.beat; st.beat = beat;
      if (was !== undefined && reg > 0.02) { const k = clamp(0.25 + 0.75 * reg, 0, 1) * (beat % 2 ? 0.85 : 1); send(st.pl, A.puff, at.smoke, [0, 1, 0], k, Math.max(A.sootAlways, st.soot)); if (v.onBeat) v.onBeat(k, beat); }
    }
    st.idle = (st.idle || 0) + dt;
    if (reg <= 0.02 && st.idle > A.idleEveryS) { st.idle = 0; send(st.pl, A.puff, at.smoke, [0, 0.35, 0], 0.15, Math.max(A.sootAlways * 0.6, st.soot)); }
    /* the drain cocks: steam out of the cylinders, one side then the other with the strokes, as it pulls away */
    st.jet = (st.jet || 0) + dt;
    if (reg > 0.02 && (speed < A.cocksBelowMps) && at.left && st.jet > A.jetEveryS) {
      st.jet = 0;
      const side = Math.sin(turn * 2) >= 0 ? 1 : -1;
      for (const [p, sx] of [[at.left, 1], [at.right, -1]]) if (p) send(st.pl, A.cocks, p, [sx * 0.95, -0.1, 0.35], (sx === side ? 1 : 0.35) * (0.4 + 0.6 * reg));
    }
    st.top = (st.top || 0) + dt;
    if (st.top > A.jetEveryS && at.whistle) { st.top = 0; if (w.whistle) send(st.pl, A.whistle, at.whistle, [0, 1, 0], 0.8); if (w.blowing) send(st.pl, A.valve, at.whistle, [0.12, 1, -0.1], 1); }
    st.pl.update(dt, back === undefined ? speed : back);
  }

  global.Steam = { on, engine, step, shovel, fireman, driver, score, plume, breathe, daylight, spec: K };
})(typeof window !== 'undefined' ? window : globalThis);
