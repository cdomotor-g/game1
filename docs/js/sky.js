/**
 * The sky of the 3D world: a painted dome, a sun and a moon, stars, drifting
 * clouds, and weather that comes and goes with the place's climate.
 *
 * Everything it needs is in data/components.json (world.dome, world.weather);
 * nothing here is a rule of the game, and nothing is downloaded - the clouds,
 * the stars and the rain are all drawn in the page.
 *
 * Two halves, so each can be checked on its own:
 *   Sky.climateOf / Sky.weather   plain numbers, no THREE - the weather itself,
 *                                 checked without a browser (tools/check-world.mjs)
 *   Sky.create                    the picture: a dome, rain streaks, splashes and
 *                                 far curtains of rain, drawn with THREE
 */
(function (global) {
  'use strict';

  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const lerp = (a, b, t) => a + (b - a) * t;
  const smooth = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

  /** A small seeded generator, so a given place and hour have a given sky. */
  function rng(seed) {
    let h = 1779033703;
    for (const c of String(seed)) { h = Math.imul(h ^ c.charCodeAt(0), 3432918353); h = (h << 13) | (h >>> 19); }
    let a = h >>> 0;
    return () => { a = (a + 0x6D2B79F5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return (((t ^ (t >>> 14)) >>> 0) / 4294967296); };
  }

  /** The climate of a latitude: the first band reaching it. */
  function climateOf(lat, spec) {
    const a = Math.abs(Number.isFinite(lat) ? lat : 45);
    return spec.climates.find((c) => a <= c.maxLat) || spec.climates[spec.climates.length - 1];
  }

  /**
   * The weather at one place. `state` is { cover 0..1, rain 0..1 }; step(dt)
   * moves it along. A spell picks a target cover and, sometimes, a shower; the
   * state eases to it, and rain only falls once the cloud is thick enough.
   * mode is 'auto' (the climate decides), 'clear', 'cloudy' or 'rain'.
   */
  function weather(seed, climate, spec, mode) {
    const rand = rng(seed), R = spec.rain;
    const state = { cover: 0, rain: 0, wet: 0 };
    const target = { cover: 0, rain: 0 };
    let left = 0, hurry = 0, m = mode || 'auto';
    const between = (r) => lerp(r[0], r[1], rand());
    function spell() {
      left = between(climate.spell);
      if (rand() < climate.rain) {
        target.cover = between(R.coverWhenWet);
        target.rain = lerp(R.intensity[0], R.intensity[1], Math.pow(rand(), R.intensityBias));
        left *= 0.55;                         // a shower is shorter than a fair spell
      } else {
        target.cover = between(climate.cover);
        target.rain = 0;
        if (target.cover >= R.minCover) target.cover = R.minCover - 0.05 * rand();   // grey, not wet
      }
    }
    function apply() { if (m !== 'auto') { target.cover = spec.modes[m].cover; target.rain = spec.modes[m].rain; } }
    spell(); apply();
    state.cover = target.cover; state.rain = 0; state.wet = target.rain;
    state.rain = target.rain * smooth(R.minCover - 0.12, R.minCover + 0.04, state.cover);
    const api = {
      state, climate,
      mode: () => m,
      setMode(v) { m = spec.modes[v] ? v : 'auto'; if (m === 'auto') spell(); apply(); hurry = R.easeSeconds * 0.4; },   // a reader's pick shows within seconds
      step(dt) {
        if (m === 'auto') { left -= dt; if (left <= 0) spell(); }
        const k = Math.min(1, dt / (hurry > 0 ? R.easeSeconds / 5 : R.easeSeconds)); hurry -= dt;
        state.cover += (target.cover - state.cover) * k;
        state.wet += (target.rain - state.wet) * k;
        state.rain = state.wet * smooth(R.minCover - 0.12, R.minCover + 0.04, state.cover);
        return state;
      },
    };
    return api;
  }

  /* ----------------------------------------------------------- the picture */

  const VERT = `
    varying vec3 vDir;
    void main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;

  const FRAG = `
    varying vec3 vDir;
    uniform vec3 uZenith, uMid, uHorizon, uSunDir, uSunCol, uMoonDir, uMoonCol, uGrey;
    uniform float uSunAmt, uMoonAmt, uStars, uOvercast, uCover, uLight, uCirrus, uScale, uFlat, uSoft, uTime;
    uniform vec2 uWind;

    float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
    float noise(vec2 p) {
      vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
      return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
    }
    float fbm(vec2 p) {
      float s = 0.0, a = 0.5;
      for (int i = 0; i < 5; i++) { s += a * noise(p); p = p * 2.03 + vec2(17.1, 9.2); a *= 0.5; }
      return s;
    }

    void main() {
      vec3 d = normalize(vDir);
      float e = d.y, up = clamp(e, 0.0, 1.0);

      /* the wash: horizon haze, up through the mid sky, to the zenith */
      vec3 col = mix(uHorizon, uMid, smoothstep(0.0, 0.28, up));
      col = mix(col, uZenith, smoothstep(0.12, 0.95, up));

      /* the sun: a warm glow round it, a wide haze, and the disc */
      float sd = max(dot(d, uSunDir), 0.0);
      float low = pow(1.0 - up, 3.0);
      col += uSunCol * uSunAmt * (pow(sd, 6.0) * 0.18 + pow(sd, 48.0) * 0.32 + pow(sd, 3.0) * low * 0.22) * (1.0 - uOvercast * 0.75);
      float disc = smoothstep(0.99935, 0.99965, sd) * uSunAmt * (1.0 - uOvercast * 0.92);

      /* the moon: a pale disc with a little halo */
      float md = max(dot(d, uMoonDir), 0.0);
      col += uMoonCol * uMoonAmt * pow(md, 90.0) * 0.18 * (1.0 - uOvercast * 0.85);
      float moon = smoothstep(0.99955, 0.99972, md) * uMoonAmt * (1.0 - uOvercast * 0.9);
      float maria = 0.82 + 0.18 * noise(d.xz * 900.0 + d.y * 300.0);

      /* stars: a hash on a sphere-ish grid, a few bright ones, twinkling */
      if (uStars > 0.01 && e > 0.0) {
        vec2 sp = vec2(atan(d.z, d.x) * 150.0, asin(clamp(d.y, -1.0, 1.0)) * 190.0);
        vec2 cell = floor(sp), f = fract(sp);
        float h = hash(cell), on = step(0.972, h);
        vec2 at = vec2(hash(cell + 3.1), hash(cell + 7.7)) * 0.6 + 0.2;
        float s = on * smoothstep(0.22, 0.0, length(f - at)) * (0.55 + 0.45 * sin(uTime * (1.5 + h * 3.0) + h * 60.0));
        col += vec3(0.9, 0.93, 1.0) * s * uStars * smoothstep(0.02, 0.2, e) * (1.0 - uOvercast) * (1.0 - md * 0.6);
      }

      /* clouds: a flat layer seen from below, lit from the sun's side */
      float cloudA = 0.0;
      vec3 cloudC = vec3(0.0);
      if (e > 0.0) {
        vec2 p = d.xz / (e + uFlat) * uScale + uWind;
        vec2 big = p * 0.23 + 4.0;
        float n = fbm(p) * 0.78 + fbm(big) * 0.22 - 0.07;
        float th = 1.0 - uCover * 1.12;
        float c = smoothstep(th, th + uSoft, n);
        vec2 toSun = normalize(uSunDir.xz + 0.0001) * 0.09;
        float n2 = fbm(p + toSun) * 0.78 + fbm(big + toSun * 0.23) * 0.22 - 0.07;
        float lit = clamp(0.62 + (n - n2) * 7.5 - c * 0.25, 0.0, 1.0);
        float edge = (1.0 - smoothstep(th, th + uSoft * 2.2, n)) * c;
        vec3 sunTint = mix(vec3(1.0), uSunCol, 0.55);
        vec3 bright = sunTint * uLight;
        vec3 shade = mix(vec3(0.62, 0.68, 0.76), uGrey, uOvercast) * uLight * mix(0.82, 0.55, uOvercast);
        cloudC = mix(shade, bright, lit * (1.0 - uOvercast * 0.7));
        cloudC += uSunCol * pow(sd, 10.0) * edge * 0.35 * uSunAmt * uLight;
        cloudA = c * smoothstep(0.0, 0.14, e);

        /* a thin high veil that the clear days keep */
        vec2 q = vec2(p.x * 0.35, p.y * 1.6) * 0.8 + 11.0;
        float ci = smoothstep(0.52, 0.86, fbm(q)) * uCirrus * (1.0 - uOvercast) * smoothstep(0.02, 0.2, e);
        col = mix(col, mix(uHorizon, vec3(1.0), 0.55) * uLight, ci * 0.5);
      }
      col = mix(col, cloudC, cloudA);

      col = mix(col, mix(uSunCol, vec3(1.0), 0.6) * 1.15, disc);
      col = mix(col, uMoonCol * maria, moon);
      /* below the horizon, the haze */
      col = mix(col, uHorizon, smoothstep(0.0, -0.08, e));
      gl_FragColor = vec4(col, 1.0);
    }`;

  const RAIN_VERT = `
    uniform float uTime, uHeight, uRadius, uSpeed, uLen, uSlant, uAmount;
    uniform vec3 uCam;
    uniform vec2 uSway;
    attribute vec3 aSeed;     // x and z in -1..1, y a phase 0..1
    attribute float aEnd;     // 0 the head of the streak, 1 its tail
    varying float vA;
    void main() {
      float fall = fract(aSeed.y - uTime * uSpeed / uHeight);
      /* the drops live in a fixed box that wraps round you, so one keeps its place as you walk */
      vec2 rel = aSeed.xz * uRadius - uCam.xz;
      rel = mod(rel + uRadius, 2.0 * uRadius) - uRadius;
      vec3 w = vec3(uCam.x + rel.x, uCam.y + uHeight * 0.5 - fall * uHeight, uCam.z + rel.y);
      vec3 dir = normalize(vec3(uSlant * uSway.x, -1.0, uSlant * uSway.y));
      w += vec3(uSway.x, 0.0, uSway.y) * uSlant * fall * uHeight;
      w -= dir * uLen * aEnd;
      float dist = length(rel);
      float keep = step(fract(aSeed.x * 37.7 + aSeed.z * 91.3 + 0.5), uAmount);
      vA = (1.0 - aEnd * 0.75) * smoothstep(uRadius, uRadius * 0.55, dist) * smoothstep(0.2, 1.0, dist) * keep;
      gl_Position = projectionMatrix * viewMatrix * vec4(w, 1.0);
    }`;
  const RAIN_FRAG = `
    uniform vec3 uColour; uniform float uOpacity;
    varying float vA;
    void main() { gl_FragColor = vec4(uColour, vA * uOpacity); }`;

  const SPLASH_VERT = `
    attribute float aLife; uniform float uSize; varying float vLife;
    void main() { vLife = aLife; vec4 mv = modelViewMatrix * vec4(position, 1.0);
      gl_PointSize = clamp(uSize * (0.35 + aLife) * (40.0 / max(1.0, -mv.z)), 2.0, 30.0); gl_Position = projectionMatrix * mv; }`;
  const SPLASH_FRAG = `
    uniform vec3 uColour; uniform float uOpacity; varying float vLife;
    void main() {
      vec2 c = gl_PointCoord - 0.5; c.y *= 3.2; float r = length(c) * 2.0;
      float ring = smoothstep(0.18, 0.0, abs(r - (0.25 + vLife * 0.7)));
      float a = ring * (1.0 - vLife) * uOpacity * step(vLife, 1.0);
      if (a < 0.01) discard; gl_FragColor = vec4(uColour, a);
    }`;

  const CURT_VERT = `varying vec2 vUv; varying vec3 vP;
    void main() { vUv = uv; vP = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
  const CURT_FRAG = `
    varying vec2 vUv; varying vec3 vP;
    uniform vec3 uColour; uniform float uOpacity, uTime, uPatches, uHeight;
    float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
    float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
      return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y); }
    void main() {
      float a = vUv.x * 6.2831853;
      float shaft = smoothstep(0.52, 0.8, noise(vec2(a * uPatches * 0.32 + uTime * 0.01, 3.0)) * 0.6 + noise(vec2(a * uPatches * 1.1, uTime * 0.02)) * 0.4);
      float streak = noise(vec2(a * 140.0, vUv.y * 5.0 + uTime * 1.6));
      float up = smoothstep(1.0, 0.1, vUv.y) * smoothstep(0.0, 0.06, vUv.y);
      float al = shaft * (0.35 + 0.65 * smoothstep(0.35, 0.9, streak)) * up * uOpacity;
      if (al < 0.005) discard; gl_FragColor = vec4(uColour, al);
    }`;

  /**
   * Build the sky into a THREE scene. Returns the handle the world drives:
   *   phase(name)           day, dusk or night - what the Actions clock says
   *   setPlace(id, lat)     which climate to follow
   *   setMode(m)            'auto' | 'clear' | 'cloudy' | 'rain'
   *   update(dt, ctx)       one frame; ctx { camera, ground(x,z), inside }
   * and the numbers the world dresses its own lights and fog from:
   *   .horizon (a THREE.Color: the fog), .light, .sunDir, .sunColour, .rain, .cover, .fogScale
   */
  function create(THREE, scene, spec, opt) {
    opt = opt || {};
    const D = spec.dome, Wx = spec.weather;
    const col = (h) => new THREE.Color(h);
    const phases = {};
    for (const k of Object.keys(D.phases)) {
      const p = D.phases[k];
      phases[k] = { ...p, horizonC: col(p.horizon), midC: col(p.mid), zenithC: col(p.zenith), sunC: col(D.sunColour[k] || D.sunColour.day) };
    }
    let target = phases.day;
    const cur = { horizonC: target.horizonC.clone(), midC: target.midC.clone(), zenithC: target.zenithC.clone(), sunC: target.sunC.clone(),
      light: target.light, sunElevation: target.sunElevation, sunAmount: target.sunAmount, moonElevation: target.moonElevation, moonAmount: target.moonAmount, stars: target.stars };

    const grey = col(D.grey), moonC = col(D.moonColour);
    const az = (D.sunAzimuthDeg * Math.PI) / 180;
    const dirOf = (el, a) => new THREE.Vector3(Math.cos(el) * Math.sin(a), Math.sin(el), Math.cos(el) * Math.cos(a));

    const C = D.clouds;
    const uniforms = {
      uZenith: { value: new THREE.Color() }, uMid: { value: new THREE.Color() }, uHorizon: { value: new THREE.Color() },
      uSunDir: { value: new THREE.Vector3(0, 1, 0) }, uSunCol: { value: new THREE.Color() },
      uMoonDir: { value: new THREE.Vector3(0, 1, 0) }, uMoonCol: { value: moonC },
      uGrey: { value: grey },
      uSunAmt: { value: 1 }, uMoonAmt: { value: 0 }, uStars: { value: 0 }, uOvercast: { value: 0 }, uCover: { value: 0.3 },
      uLight: { value: 1 }, uCirrus: { value: C.cirrus }, uScale: { value: C.scale }, uFlat: { value: C.heightScale }, uSoft: { value: C.softness },
      uTime: { value: 0 }, uWind: { value: new THREE.Vector2() },
    };
    const dome = new THREE.Mesh(
      new THREE.SphereGeometry(900, 32, 20),
      new THREE.ShaderMaterial({ uniforms, vertexShader: VERT, fragmentShader: FRAG, side: THREE.BackSide, depthWrite: false, fog: false })
    );
    dome.frustumCulled = false; dome.renderOrder = 1000;   // after the ground, so it only fills what is left
    scene.add(dome);

    /* rain: streaks near you, ripples on the ground, and far curtains */
    const rainGroup = new THREE.Group(); rainGroup.visible = false; scene.add(rainGroup);
    const S = Wx.streaks;
    const sg = new THREE.BufferGeometry(), n = S.count;
    const seed = new Float32Array(n * 2 * 3), end = new Float32Array(n * 2), pos = new Float32Array(n * 2 * 3);
    const r = rng('streaks');
    for (let i = 0; i < n; i++) {
      const x = r() * 2 - 1, z = r() * 2 - 1, y = r();
      for (let k = 0; k < 2; k++) { seed.set([x, y, z], (i * 2 + k) * 3); end[i * 2 + k] = k; }
    }
    sg.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    sg.setAttribute('aSeed', new THREE.BufferAttribute(seed, 3));
    sg.setAttribute('aEnd', new THREE.BufferAttribute(end, 1));
    const streakU = {
      uTime: { value: 0 }, uHeight: { value: S.heightM }, uRadius: { value: S.radiusM }, uSpeed: { value: S.speedMps }, uLen: { value: S.lengthM },
      uSlant: { value: S.slant }, uAmount: { value: 0 }, uCam: { value: new THREE.Vector3() }, uSway: { value: new THREE.Vector2() },
      uColour: { value: col(S.colour) }, uOpacity: { value: S.opacity },
    };
    const streaks = new THREE.LineSegments(sg, new THREE.ShaderMaterial({ uniforms: streakU, vertexShader: RAIN_VERT, fragmentShader: RAIN_FRAG, transparent: true, depthWrite: false, fog: false }));
    streaks.frustumCulled = false; rainGroup.add(streaks);

    const SP = Wx.splashes;
    const spPos = new Float32Array(SP.count * 3), spLife = new Float32Array(SP.count), spRand = rng('splashes');
    for (let i = 0; i < SP.count; i++) spLife[i] = spRand();
    const spg = new THREE.BufferGeometry();
    spg.setAttribute('position', new THREE.BufferAttribute(spPos, 3));
    spg.setAttribute('aLife', new THREE.BufferAttribute(spLife, 1));
    const splashU = { uSize: { value: SP.sizePx }, uColour: { value: col(SP.colour) }, uOpacity: { value: 0.7 } };
    const splashes = new THREE.Points(spg, new THREE.ShaderMaterial({ uniforms: splashU, vertexShader: SPLASH_VERT, fragmentShader: SPLASH_FRAG, transparent: true, depthWrite: false, fog: false }));
    splashes.frustumCulled = false; rainGroup.add(splashes);
    let spVisible = 0;

    const CU = Wx.curtains;
    const curtainU = { uColour: { value: new THREE.Color() }, uOpacity: { value: 0 }, uTime: { value: 0 }, uPatches: { value: CU.patches }, uHeight: { value: CU.heightM } };
    const curtain = new THREE.Mesh(
      new THREE.CylinderGeometry(CU.radiusM, CU.radiusM, CU.heightM, 48, 1, true),
      new THREE.ShaderMaterial({ uniforms: curtainU, vertexShader: CURT_VERT, fragmentShader: CURT_FRAG, transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false })
    );
    curtain.frustumCulled = false; curtain.renderOrder = 999; scene.add(curtain);

    /* weather state */
    let wx = weather('start', climateOf(45, Wx), Wx, 'auto'), placeId = '', mode = 'auto';
    const windDir = (Wx.wind.directionDeg * Math.PI) / 180, windV = new THREE.Vector2(Math.sin(windDir), Math.cos(windDir));
    let clock = 0, windPos = new THREE.Vector2(), splashAcc = 0;

    const handle = {
      horizon: cur.horizonC.clone(), light: 1, sunDir: dirOf(1, az), sunColour: cur.sunC.clone(), rain: 0, cover: 0, overcast: 0, fogScale: 1, lightScale: 1, climate: wx.climate.id,
      sky(name) { target = phases[name] || phases.day; },
      setPlace(id, lat) {
        const key = `${id}|${lat}`; if (key === placeId) return; placeId = key;
        wx = weather(`${id}|${Math.floor((opt.now ? opt.now() : Date.now()) / 3.6e6)}`, climateOf(lat, Wx), Wx, mode);
        handle.climate = wx.climate.id;
      },
      setMode(m) { mode = Wx.modes[m] ? m : 'auto'; wx.setMode(mode); },
      mode: () => mode,
      modes: () => ['auto', ...Object.keys(Wx.modes)],
      weather: () => wx,
      update(dt, ctx) {
        ctx = ctx || {};
        const k = Math.min(1, dt * 1.6);
        cur.horizonC.lerp(target.horizonC, k); cur.midC.lerp(target.midC, k); cur.zenithC.lerp(target.zenithC, k); cur.sunC.lerp(target.sunC, k);
        for (const f of ['light', 'sunElevation', 'sunAmount', 'moonElevation', 'moonAmount', 'stars']) cur[f] += (target[f] - cur[f]) * k;
        const st = wx.step(dt);
        clock += dt;
        const overcast = clamp((st.cover - 0.5) / 0.45, 0, 1), storm = st.rain;
        const grey2 = grey.clone().multiplyScalar(1 - D.stormDarken * storm);
        const mixTo = D.greyAmount * overcast;
        const lum = (c) => c.r * 0.3 + c.g * 0.59 + c.b * 0.11;
        const wash = (c) => { const o = c.clone(); const g = grey2.clone().multiplyScalar(Math.max(0.55, lum(c) / 0.75)); const lightF = Math.min(1, 0.55 + cur.light * 0.5); return o.lerp(g.multiplyScalar(lightF), mixTo).multiplyScalar(1 - D.stormDarken * 0.5 * storm); };
        const hz = wash(cur.horizonC), md = wash(cur.midC), zn = wash(cur.zenithC);
        uniforms.uHorizon.value.copy(hz); uniforms.uMid.value.copy(md); uniforms.uZenith.value.copy(zn);
        uniforms.uSunCol.value.copy(cur.sunC);
        const sunDir = dirOf(cur.sunElevation, az), moonDir = dirOf(cur.moonElevation, az + Math.PI * 0.85);
        uniforms.uSunDir.value.copy(sunDir); uniforms.uMoonDir.value.copy(moonDir);
        uniforms.uSunAmt.value = cur.sunAmount; uniforms.uMoonAmt.value = cur.moonAmount; uniforms.uStars.value = cur.stars;
        uniforms.uOvercast.value = overcast; uniforms.uCover.value = st.cover; uniforms.uLight.value = cur.light;
        uniforms.uTime.value = clock;
        const speed = C.windSpeed * (1 + st.rain * 0.8 + overcast * 0.3);
        windPos.addScaledVector(windV, speed * dt); uniforms.uWind.value.copy(windPos);

        handle.horizon.copy(hz); handle.light = cur.light; handle.cover = st.cover; handle.rain = st.rain; handle.overcast = overcast;
        handle.sunDir.copy(cur.sunAmount > 0.3 || cur.moonAmount < 0.3 ? sunDir : moonDir).normalize();
        handle.sunColour.copy(cur.sunAmount > 0.3 ? cur.sunC : moonC);
        handle.fogScale = lerp(1, Wx.wind.overcastFogScale, overcast) * lerp(1, Wx.wind.rainFogScale / Wx.wind.overcastFogScale, st.rain);
        handle.lightScale = lerp(1, 0.78, overcast) * lerp(1, Wx.wind.rainLightScale / 0.78, st.rain);

        const cam = ctx.camera;
        if (cam) dome.position.copy(cam.position);
        const wet = st.rain > 0.02 && !ctx.inside;
        rainGroup.visible = wet; curtain.visible = wet || curtainU.uOpacity.value > 0.01;
        const tone = hz.clone().lerp(new THREE.Color(1, 1, 1), 0.3).multiplyScalar(0.4 + 0.6 * cur.light);
        curtainU.uColour.value.copy(tone);
        curtainU.uOpacity.value += ((ctx.inside ? 0 : st.rain * CU.opacity) - curtainU.uOpacity.value) * Math.min(1, dt * 2);
        curtainU.uTime.value = clock;
        if (cam) curtain.position.set(cam.position.x, cam.position.y + CU.heightM * 0.3, cam.position.z);
        if (wet && cam) {
          streakU.uTime.value = clock; streakU.uAmount.value = st.rain;
          streakU.uCam.value.copy(cam.position); streakU.uSway.value.copy(windV);
          streakU.uColour.value.copy(tone);
          splashU.uColour.value.copy(tone);
          /* ripples where drops land, on whatever ground is there */
          const want = Math.floor(SP.count * st.rain);
          const rr = spRand;
          for (let i = 0; i < SP.count; i++) {
            spLife[i] += dt / SP.seconds;
            if (spLife[i] >= 1) {
              spLife[i] = i < want ? 0 : 1;
              if (i < want) {
                const a = rr() * Math.PI * 2, d = Math.sqrt(rr()) * SP.radiusM;
                const x = cam.position.x + Math.cos(a) * d, z = cam.position.z + Math.sin(a) * d;
                spPos[i * 3] = x; spPos[i * 3 + 1] = (ctx.ground ? ctx.ground(x, z) : 0) + 0.04; spPos[i * 3 + 2] = z;
              }
            }
          }
          spg.attributes.aLife.needsUpdate = true; spg.attributes.position.needsUpdate = true;
        }
        return handle;
      },
    };
    return handle;
  }

  global.Sky = { create, weather, climateOf, rng };
})(typeof window !== 'undefined' ? window : globalThis);
