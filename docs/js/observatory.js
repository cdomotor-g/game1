/*
 * observatory.js - the Observatory's own room, ON SCREEN ONLY (CLAUDE.md, "Looking through the Observatory's telescope").
 *
 * Walking in at its red door goes into the round room of docs/world/models/buildings/observatory-interior.glb (built by
 * tools/blender/build_observatory_interior.py), drawn in a scene of its own just as the cathedral's hall is, and with the same
 * handle (docs/js/cathedral.js), so docs/js/world.js treats the two alike. What is different is what is over your head: the
 * sky in the dome's slit is the real one, tonight, over the real place your town stands on, and the telescope, the dome, the
 * two wheels and the clock all stand where they should for it. `gaze()` puts your eye to it (docs/js/stargaze.js).
 *
 * The sums (docs/js/nightsky.js), the stars (docs/world/sky/stars.js) and the rest are fetched the first time a room is made, so
 * a game that never comes near an Observatory never loads them. Every size and light is the data's: data/components.json
 * buildingModel.heroes.models.observatory-stone.inside. Looks only: the table never hears of any of it.
 */
(function (global) {
  'use strict';
  const D2R = Math.PI / 180, clamp = (x, a, b) => Math.max(a, Math.min(b, x)), near = (d) => ((((d + 180) % 360) + 360) % 360) - 180;

  /** Switched on for everybody (`live`), or on this screen (?observatory=on). */
  function on(spec) {
    let q = null; try { q = new URLSearchParams(global.location.search).get('observatory'); } catch (e) { /* no page */ }
    return q ? q === 'on' : !!(spec && spec.live);
  }

  /** May you stand at (x, z)? In the round room or its way in, less the margin, and clear of what stands there. `turn`: which way the telescope's step has gone round. */
  function walkable(W, x, z, turn) {
    const m = W.marginM, r = Math.hypot(x, z), [x0, x1, z0, z1] = W.way;
    if (r > W.radius - m && !(x > x0 + m && x < x1 - m && z > z0 && z < z1 - m)) return false;
    if (W.round.some(([cx, cz, cr]) => Math.hypot(x - cx, z - cz) < cr + m)) return false;
    const a = ((Math.atan2(-z, x) / D2R) + 360) % 360, d = W.desk;
    if (r > d.inner - m && a > d.from - 4 && a < d.to + 4) return false;
    const c = Math.cos(turn), s = Math.sin(turn), lx = x * c - z * s, lz = x * s + z * c, b = W.step;
    return !(lx > b[0] - m && lx < b[1] + m && lz > b[2] - m && lz < b[3] + m);
  }
  function slide(W, a, b, turn) {
    if (!walkable(W, a.x, a.z, turn)) {   // the step has come round on to you: any way off it will do
      return Math.hypot(b.x, b.z) < W.radius - W.marginM && Math.hypot(b.x, b.z) >= Math.hypot(a.x, a.z) - 1e-6 ? b : walkable(W, b.x, b.z, turn) ? b : a;
    }
    for (const p of [b, { x: b.x, z: a.z }, { x: a.x, z: b.z }]) if (walkable(W, p.x, p.z, turn)) return p;
    /* round a curved wall: a little to one side or the other of where you were going */
    const dx = b.x - a.x, dz = b.z - a.z;
    for (const t of [0.6, -0.6, 1.1, -1.1]) { const p = { x: a.x + (dx * Math.cos(t) - dz * Math.sin(t)) * Math.cos(t), z: a.z + (dx * Math.sin(t) + dz * Math.cos(t)) * Math.cos(t) }; if (walkable(W, p.x, p.z, turn)) return p; }
    return a;
  }

  const loading = new Map();
  function script(src) {
    if (!loading.has(src)) loading.set(src, new Promise((ok, no) => { const c = document.createElement('script'); c.src = src; c.onload = ok; c.onerror = () => { loading.delete(src); no(new Error(src)); }; document.head.appendChild(c); }));
    return loading.get(src);
  }

  /** `opts`: spec (the model's `inside`), base (where the models are), renderer, phone, raw (the game's data), place() (your town: { name, lat, lon }), now (the moment, for a check). */
  function create(THREE, opts) {
    const S = opts.spec, LS = S.light, gear = opts.raw.components.world.observatory, words = opts.raw.nightsky.words;
    const V3 = THREE.Vector3, scene = new THREE.Scene(), holder = new THREE.Group(), inv = new THREE.Matrix4();
    holder.matrixAutoUpdate = false; scene.add(holder);
    const st = { ready: false, failed: false, wait: [], t: 0, alt: 40, az: 0, dome: 0, vAlt: 0, vAz: 0, hold: null, target: null, north: 0, spin: 0, skyAt: -99, swings: 0, gazing: false };
    const night = new THREE.Color(LS.night), dusk = new THREE.Color(LS.dusk), day = new THREE.Color(LS.day);
    scene.background = night.clone();
    let walls = S.walk, K = null, SD = null, place = null, stars = null, moon = null, wander = null, N = {}, axes = {}, marks = {};

    /* ---- the light: a low fill, the two lanterns, and what comes down through the slit */
    holder.add(new THREE.HemisphereLight(LS.hemi.sky, LS.hemi.ground, LS.hemi.at));
    if (opts.renderer && THREE.PMREMGenerator) {
      try {
        const es = new THREE.Scene(), g = new THREE.SphereGeometry(10, 32, 16), top = new THREE.Color(LS.env.top), bot = new THREE.Color(LS.env.bottom), warm = new THREE.Color(LS.env.lamp), col = [], p = g.attributes.position;
        const spots = (S.lamps || []).map((l) => new V3(l[0], l[1] - 1.7, l[2]).normalize());
        for (let i = 0; i < p.count; i++) { const v = new V3().fromBufferAttribute(p, i).normalize(), k = (v.y + 1) / 2, c = bot.clone().lerp(top, k * k); for (const q of spots) c.lerp(warm, Math.pow(Math.max(0, v.dot(q)), 14)); col.push(c.r, c.g, c.b); }
        g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); es.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
        const pm = new THREE.PMREMGenerator(opts.renderer); scene.environment = pm.fromScene(es, 0.03).texture; pm.dispose();
      } catch (e) { /* no surround: the lights alone */ }
    }
    const glow = (() => {
      const cv = document.createElement('canvas'); cv.width = cv.height = 64; const c = cv.getContext('2d'), g = c.createRadialGradient(32, 32, 1, 32, 32, 31);
      g.addColorStop(0, 'rgba(255,244,214,1)'); g.addColorStop(0.2, 'rgba(255,196,110,.75)'); g.addColorStop(0.55, 'rgba(255,140,60,.2)'); g.addColorStop(1, 'rgba(255,120,40,0)'); c.fillStyle = g; c.fillRect(0, 0, 64, 64);
      const t = new THREE.CanvasTexture(cv); if (THREE.sRGBEncoding) t.encoding = THREE.sRGBEncoding; return t;
    })();
    const lamps = (S.lamps || []).map((at, i) => {
      const l = new THREE.PointLight(LS.lamps.colour, LS.lamps.intensity, LS.lamps.distanceM, LS.lamps.decay); l.position.set(...at); holder.add(l);
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false })); s.position.set(...at); s.scale.set(0.55, 0.55, 1); holder.add(s);
      return { l, s, seed: 1.6 * (i + 1) };
    });
    const fill = new THREE.PointLight(LS.fill.colour, LS.fill.intensity, LS.fill.distanceM, 1.6); fill.position.set(...LS.fill.at); holder.add(fill);
    const beam = new THREE.SpotLight(LS.slit.colour, LS.slit.intensity, 0, LS.slit.angleDeg * D2R, 1, 0); beam.target.position.set(0, 0.6, 0); holder.add(beam); holder.add(beam.target);

    /* ---- the model, and its parts that move */
    function dress(root) {
      root.updateMatrixWorld(true);
      root.traverse((o) => { if (o.name) N[o.name] = o; if (o.isMesh) { o.castShadow = o.receiveShadow = false; const m = o.material; if (m) m.envMapIntensity = LS.env[m.name] === undefined ? 0.4 : LS.env[m.name]; } });
      for (const k of ['wheel_tilt', 'wheel_turn', 'hand_hour', 'hand_minute']) axes[k] = { v: N[`${k}_axis`].getWorldPosition(new V3()).sub(N[k].getWorldPosition(new V3())).normalize(), q: N[k].quaternion.clone() };
      for (const k of ['book', 'eye']) marks[k] = N[k].getWorldPosition(new V3());
      for (const k of ['tube', 'cord', 'weight']) N.mount.attach(N[k]);
      N.cord.userData.y = N.cord.position.y; N.weight.userData.y = N.weight.position.y;
      /* the lanterns' glass glows, and the window has a little night in it: the atlas again with only those cells left */
      const a = S.atlas; let house = null; root.traverse((o) => { if (o.isMesh && o.material && o.material.name === 'house') house = o.material; });
      if (house && house.map && house.map.image) {
        const cv = document.createElement('canvas'), w = house.map.image.width || a.size, k = w / a.size; cv.width = cv.height = w; const c = cv.getContext('2d'); c.fillStyle = '#000'; c.fillRect(0, 0, w, w);
        for (const [cell, hex] of Object.entries(a.glow)) { c.fillStyle = hex; c.fillRect((a.x0 + Number(cell) * a.cell) * k, a.rowY[0] * k, a.cell * k, (a.rowY[1] - a.rowY[0]) * k); }
        const t = new THREE.CanvasTexture(cv); t.flipY = house.map.flipY; if (THREE.sRGBEncoding) t.encoding = THREE.sRGBEncoding; house.emissive = new THREE.Color(0xffffff); house.emissiveMap = t; house.emissiveIntensity = LS.glow; house.needsUpdate = true;
      }
      holder.add(root);
      const deck = global.Crews && opts.people === 'human' ? global.Crews.place(THREE, holder, 'observatory') : null;   // the astronomer, whom you walk round
      if (deck) walls = { ...S.walk, round: [...S.walk.round, ...deck.all.map((q) => [q.at[0], q.at[2], S.walk.personM])] };
    }

    /* ---- the real sky, a long way off outside the slit */
    function makeSky() {
      const list = K.star.filter((s) => s.mag <= LS.stars.faintest), pos = [], col = [], size = [];
      for (const s of list) { pos.push(...s.v.map((x) => x * LS.stars.farM)); col.push(...global.SkyDraw.tint(s.bv).map((x) => x / 255)); size.push(clamp(LS.stars.size * Math.pow(10, -0.13 * s.mag), 2.4, 16)); }
      const mat = () => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uSeen: { value: 1 }, uPx: { value: 1 } },
        vertexShader: 'attribute float size; attribute vec3 tone; uniform float uPx; varying vec3 vT; void main() { vT = tone; gl_PointSize = size * uPx; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
        fragmentShader: 'uniform float uSeen; varying vec3 vT; void main() { float r = length(gl_PointCoord - 0.5) * 2.0; float a = exp(-r * r * 5.0) * 1.8 * (1.0 - smoothstep(0.8, 1.0, r)); gl_FragColor = vec4(vT * a * uSeen, a * uSeen); }' });
      const points = (p, c, s) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setAttribute('tone', new THREE.Float32BufferAttribute(c, 3)); g.setAttribute('size', new THREE.Float32BufferAttribute(s, 1)); const o = new THREE.Points(g, mat()); o.frustumCulled = false; o.matrixAutoUpdate = false; holder.add(o); return o; };
      stars = points(pos, col, size);
      const P = global.NightSky.PLANETS; wander = points(P.flatMap(() => [0, 0, -1]), P.flatMap(() => [1, 0.93, 0.8]), P.map(() => 3));
      moon = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 20), new THREE.ShaderMaterial({ depthWrite: false, uniforms: { uSun: { value: new V3(0, 1, 0) } },
        vertexShader: 'varying vec3 vN; void main() { vN = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
        fragmentShader: 'uniform vec3 uSun; varying vec3 vN; void main() { float d = dot(normalize(vN), uSun); gl_FragColor = vec4(mix(vec3(0.05, 0.06, 0.09), vec3(1.0, 0.97, 0.9), smoothstep(-0.02, 0.25, d)), 1.0); }' }));
      holder.add(moon);
    }
    const nowMs = () => K.tonight(opts.now === undefined ? Date.now() : opts.now + st.t * 1000, place);
    /** Which way (in the room's own metres) something at a height and a compass bearing is. `st.north` is how far the room is turned from north. */
    const dirOf = (alt, az) => { const a = alt * D2R, b = (az - st.north) * D2R; return new V3(Math.sin(b) * Math.cos(a), Math.sin(a), -Math.cos(b) * Math.cos(a)); };
    function drawSky() {
      const ms = nowMs(), F = K.frame(ms, place), M = global.NightSky.math, n = dirOf(0, 0), e = dirOf(0, 90), B = new THREE.Matrix4();
      const row = (i) => [n.x * F[0][i] + e.x * F[1][i], F[2][i], n.z * F[0][i] + e.z * F[1][i]], c = [0, 1, 2].map(row);
      B.set(c[0][0], c[1][0], c[2][0], 0, c[0][1], c[1][1], c[2][1], 0, c[0][2], c[1][2], c[2][2], 0, 0, 0, 0, 1);
      stars.matrix.copy(B); wander.matrix.copy(B); stars.matrixWorldNeedsUpdate = wander.matrixWorldNeedsUpdate = true; st.F = F; st.ms = ms;
      const W = K.wanderers(ms, place), p = wander.geometry.attributes.position, z = wander.geometry.attributes.size;
      global.NightSky.PLANETS.forEach((id, i) => { const v = W[id].v; p.setXYZ(i, ...v.map((x) => x * LS.stars.farM * 0.98)); z.setX(i, clamp(LS.stars.size * Math.pow(10, -0.13 * W[id].mag), 1, 20)); }); p.needsUpdate = z.needsUpdate = true;
      const m = M.toAltAz(M.mul(F, W.Moon.v)), sun = M.toAltAz(M.mul(F, W.Sun.v));
      moon.position.copy(dirOf(m.alt, m.az)).multiplyScalar(LS.stars.farM * 0.97); moon.scale.setScalar(LS.stars.farM * 0.97 * Math.tan((W.Moon.deg / 2) * D2R)); moon.visible = m.alt > -1;
      moon.material.uniforms.uSun.value.copy(dirOf(sun.alt, sun.az)).transformDirection(holder.matrix);
      const dark = clamp((-sun.alt - 2) / 12, 0, 1), up = clamp((sun.alt + 4) / 10, 0, 1); scene.background.copy(day).lerp(dusk, 1 - up).lerp(night, dark); st.dark = dark; st.moonUp = m.alt > 0 && dark > 0 ? 1 : 0;
    }

    /* ---- where the telescope points: at a place in the stars, and it goes round with them */
    const where = () => global.NightSky.math.toAltAz(global.NightSky.math.mul(st.F, st.hold));
    function aim(v, t) { st.hold = v; st.target = t || null; }
    /** The best things up now, the ones the wheel swings the telescope to in turn. */
    const picks = () => global.Stargaze.upNow(K, st.ms || nowMs(), place, S.swing.of);
    const nextUp = () => { const l = picks(); return l.length ? l[(st.swings + (st.target && l[st.swings % l.length] === st.target ? 1 : 0)) % l.length] : null; };
    function swing() { const t = nextUp(); if (!t) return null; st.swings = picks().indexOf(t) + 1; aim(K.whereOf(t, st.ms, place), t); return t; }
    function drive(dt) {
      const h = where(), G = S.swing, want = [clamp(h.alt, gear.scope.lowDeg, 88), h.az], da = want[0] - st.alt, dz = near(want[1] - st.az), go = 1 - Math.exp(-dt / G.easeS);
      st.vAlt += (clamp(da * G.pull, -G.tiltDegPerS, G.tiltDegPerS) - st.vAlt) * go; st.vAz += (clamp(dz * G.pull, -G.turnDegPerS, G.turnDegPerS) - st.vAz) * go;
      if (Math.abs(da) < 0.02 && Math.abs(st.vAlt) < 0.1) { st.alt = want[0]; st.vAlt = 0; } else st.alt += st.vAlt * dt;
      if (Math.abs(dz) < 0.02 && Math.abs(st.vAz) < 0.1) { st.az = want[1]; st.vAz = 0; } else st.az += st.vAz * dt;
      const lag = near(st.az - st.dome), most = gear.scope.domeDegPerS * dt; st.dome += clamp(lag * Math.min(1, dt * 3), -most, most); st.moving = Math.abs(st.vAz) + Math.abs(st.vAlt) > 0.4 || Math.abs(lag) > 0.5;
    }
    const turnOf = (az) => -(az - st.north) * D2R;
    function pose() {
      N.mount.rotation.y = turnOf(st.az); N.dome.rotation.y = turnOf(st.dome); N.tube.rotation.x = st.alt * D2R;
      const about = (k, a) => { N[k].quaternion.setFromAxisAngle(axes[k].v, a).multiply(axes[k].q); };
      about('wheel_tilt', st.alt * S.swing.wheel * D2R); about('wheel_turn', st.az * S.swing.wheel * D2R);
      const c = /(\d+):(\d+) ?([ap]m)?/.exec(K.clock(st.ms, place).time), h = c ? (Number(c[1]) % 12) + Number(c[2]) / 60 : 0; about('hand_hour', -h * 30 * D2R); about('hand_minute', -(h % 1) * 360 * D2R);
      N.orrery.rotation.y = st.t * S.swing.orreryDegPerS * D2R;
      /* the clock's weight comes down through the night, and is wound up again */
      const long = S.swing.cord[0] + (S.swing.cord[1] - S.swing.cord[0]) * ((st.ms / 3600000) % 12) / 12; N.cord.scale.y = long; N.cord.position.y = N.cord.userData.y; N.weight.position.y = N.weight.userData.y + 1 - long;
      const s = dirOf(st.alt, st.dome); beam.position.set(s.x * 9, Math.max(4, s.y * 9), s.z * 9);
    }

    const got = (d) => new Promise((ok, no) => new THREE.GLTFLoader().load(d, ok, undefined, no));
    (async () => {
      try {
        const need = global.NightSky && global.Stargaze ? [] : S.needs;
        for (const f of need) await script(f);
        const gltf = await got(`${opts.base}${S.model}.glb`);
        K = global.NightSky.create({ A: global.Astronomy, S: global.SkyStars, data: opts.raw.nightsky, spec: gear });
        const make = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
        SD = global.SkyDraw.create({ K, make, words });
        dress(gltf.scene); makeSky(); at(opts.place()); st.ready = true;
        const w = st.wait; st.wait = []; for (const f of w) f();
      } catch (e) { st.failed = true; st.why = String(e && e.message); st.wait = []; }
    })();
    /** The town it stands in. A town that is nowhere on the real Earth looks at the sky the data gives it. */
    function at(p) {
      const q = p && p.lat !== undefined ? p : { ...K.places.get(S.elsewhere), ...(p && p.name ? { town: p.name } : {}) }; if (place && place.lat === q.lat && place.lon === q.lon) return;
      place = q; const close = [...K.places.values()].find((c) => Math.abs(c.lat - q.lat) < 1.5 && Math.abs(c.lon - q.lon) < 1.5 && c.tz); if (!place.tz && close) place = { ...place, tz: close.tz };
      drawSky(); st.swings = 0; const t = global.Stargaze.first(K, st.ms, place); aim(t ? K.whereOf(t, st.ms, place) : K.pole(place), t); const h = where(); st.alt = clamp(h.alt, gear.scope.lowDeg, 88); st.az = st.dome = h.az;
    }

    /* ---- the frame */
    function update(dt, ctx) {
      st.t += dt; if (!st.ready) return;
      if (ctx && ctx.north) { inv.copy(holder.matrix).invert(); const v = new V3(ctx.north.x, 0, ctx.north.z).transformDirection(inv), n = Math.atan2(-v.x, -v.z) / D2R; if (Math.abs(near(n - st.north)) > 0.01) { st.north = n; st.skyAt = -99; } }
      if (st.t - st.skyAt > 1) { st.skyAt = st.t; drawSky(); }
      drive(dt); pose();
      const seen = st.dark * (st.moonUp ? 0.85 : 1), tall = typeof innerHeight === 'number' ? innerHeight : 800, px = (opts.renderer ? opts.renderer.getPixelRatio() : 1) * clamp(tall / 800, 1, 2.5); for (const p of [stars, wander]) { p.material.uniforms.uSeen.value = seen; p.material.uniforms.uPx.value = px; }
      const fl = global.Cathedral && global.Cathedral.flicker; for (const L of lamps) { const k = fl ? fl(LS.lamps.flicker, st.t, L.seed) : 1; L.l.intensity = LS.lamps.intensity * k; L.s.material.opacity = 0.75 + 0.2 * k; }
    }
    function render(renderer, camera) {
      const tm = renderer.toneMapping, te = renderer.toneMappingExposure; if (THREE.ACESFilmicToneMapping !== undefined) { renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = LS.exposure; }
      renderer.render(scene, camera); renderer.toneMapping = tm; renderer.toneMappingExposure = te;
    }
    /** What you are at, for the prompt and for E: { kind: 'observatory', do: 'gaze' | 'book' | 'swing', name } or null. */
    function reach(camera) {
      if (!st.ready || st.gazing) return null; inv.copy(holder.matrix).invert();
      const c = camera.position.clone().applyMatrix4(inv), look = camera.getWorldDirection(new V3()).transformDirection(inv); let best = null;
      const eye = new V3(0, 1.95, 1.9).applyAxisAngle(new V3(0, 1, 0), turnOf(st.az)), spots = [['gaze', new V3(0, 2.1, 0)], ['gaze', eye], ['book', marks.book], ['swing', N.wheel_turn.position], ['swing', N.wheel_tilt.position]];
      for (const [what, p] of spots) { const g = S.reach[what], d = p.clone().sub(c), far = Math.hypot(d.x, d.z), off = d.normalize().angleTo(look) / D2R; if (far < g.m && off < g.deg && (!best || off / g.deg < best.off)) best = { off: off / g.deg, do: what }; }
      if (!best) return null; const t = best.do === 'swing' ? nextUp() : null; if (best.do === 'swing' && !t) return null;
      const R = words.room; return { kind: 'observatory', do: best.do, name: best.do === 'gaze' ? R.eyepiece : best.do === 'book' ? R.book : R.swing.replace('{name}', t.name) };
    }
    /** Put your eye to the telescope: the controls over the whole screen. `show` 'log' opens the logbook; `done` when you step back, with the telescope left where you had it. */
    function gaze(o) {
      const g = global.Stargaze.create({ K, D: SD, place, faint: S.faint, now: opts.now, from: { alt: st.alt, az: st.az, target: st.target && st.target.id }, still: o.still, leave: () => {
        const s = g.state(); g.close(); st.gazing = false; aim(global.NightSky.math.back(st.F, global.NightSky.math.fromAltAz(s.alt, s.az)), K.targets.get(s.chosen)); if (o.done) o.done();
      } });
      st.gazing = true; if (o.show) g.show(o.show); return g;
    }

    return {
      scene, holder, room: S.room, spec: S, reach, gaze, swing, words: words.room,
      get ready() { return st.ready; }, get failed() { return st.failed; },
      onReady(cb) { if (st.ready) cb(); else if (!st.failed) st.wait.push(cb); },
      place(matrix) { holder.matrix.copy(matrix); holder.updateMatrixWorld(true); st.skyAt = -99; if (st.ready) at(opts.place()); },
      walk(a, b) { const E = S.exit; if (b.z > E.zAbove && Math.abs(b.x) < E.halfWidth) return { x: b.x, z: b.z, exit: true }; return { ...slide(walls, a, b, turnOf(st.az)), exit: false }; },
      update, render,
      state: () => ({ kind: 'observatory', ready: st.ready, failed: st.failed, why: st.why, ms: st.ms, place: place && place.name, lat: place && place.lat, alt: st.alt, az: ((st.az % 360) + 360) % 360, dome: ((st.dome % 360) + 360) % 360, north: st.north, target: st.target && st.target.id, moving: st.moving, gazing: st.gazing, dark: st.dark }),
    };
  }

  global.Observatory = { create, on, walkable, slide };
  if (typeof module !== 'undefined' && module.exports) module.exports = global.Observatory;
})(typeof window !== 'undefined' ? window : globalThis);
