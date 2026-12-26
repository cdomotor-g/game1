/**
 * The sky and the weather of the 3D world.
 *
 * Two kinds of weather run through one engine:
 *   - the AMBIENT weather a place has from its climate (read off its latitude):
 *     drifting cloud, showers, snow, mist, dust, thunder, frost on clear nights,
 *     a rainbow after rain, the far-north lights. It is atmosphere and nothing else.
 *   - the SCENE of an event card in force this round (data/events.json `scene`):
 *     Hard Frost, Flood, Wildfire, Storms, Gale, Earthquake... The card is the rule;
 *     the scene is only what the world looks like while it holds.
 *
 * Every number is in data/components.json (world.dome, world.weather); nothing is
 * downloaded - the clouds, the stars, the rain, the smoke and the water are all
 * drawn in the page.
 *
 *   Sky.climateOf / Sky.weather / Sky.floodLevel   plain numbers, no THREE, checked
 *                                                  without a browser (tools/check-world.mjs)
 *   Sky.create                                     the picture, drawn with THREE
 *   Sky.weatherize                                 lays frost, snow, wet and drought on a material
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

  /* what a scene or a mode may hold the weather at */
  const HELD = ['cover', 'rain', 'snow', 'thunder', 'mist', 'dust', 'frost', 'wind', 'wet', 'parched', 'flood', 'fire', 'ash', 'quake', 'aurora'];

  /**
   * The weather at one place. step(dt, { night }) moves it along and returns
   * `state`: cover, rain and snow falling, mist, dust, wind and gust, the ground
   * (wet, snow lying, frost, parched), flood, fire, ash, quake shake, aurora,
   * rainbow, and `bolts` - the lightning struck in this step.
   *
   * mode is the reader's: 'auto' (the climate decides), or a name in spec.modes.
   * setScene(id) holds the weather at an event card's scene, over the mode.
   */
  function weather(seed, climate, spec, mode) {
    const rand = rng(seed), R = spec.rain, Gd = spec.ground, L = spec.lightning;
    const state = { cover: 0, rain: 0, snow: 0, mist: 0, dust: 0, wind: spec.wind.base, gust: 0, thunder: 0,
      wet: 0, lying: 0, frost: 0, parched: 0, flood: 0, fire: 0, ash: 0, quake: 0, shake: 0, aurora: 0, rainbow: 0, bolts: [] };
    const amb = {};              // the climate's own targets
    const target = {};           // what the state eases to: amb, under the mode, under the scene
    let left = 0, hurry = 0, m = mode || 'auto', scene = null, sceneId = null;
    let frosty = false, gustTo = 0, gustLeft = 0, wasRaining = 0, bowLeft = 0, quakeLeft = 0, quakeOn = false;
    const between = (r) => lerp(r[0], r[1], rand());
    function spell() {
      left = between(climate.spell);
      Object.assign(amb, { cover: 0, rain: 0, snow: 0, thunder: 0, mist: 0, dust: 0, wind: spec.wind.base, wet: 0, parched: 0, flood: 0, fire: 0, ash: 0, quake: 0, aurora: climate.aurora || 0 });
      if (rand() < climate.rain) {
        amb.cover = between(R.coverWhenWet);
        const i = lerp(R.intensity[0], R.intensity[1], Math.pow(rand(), R.intensityBias));
        if (rand() < (climate.snow || 0)) amb.snow = i; else amb.rain = i;
        amb.thunder = amb.rain > L.minRain && rand() < (climate.thunder || 0) ? 1 : 0;
        amb.wind = spec.wind.base + 0.3 * i + 0.4 * amb.thunder;
        left *= 0.55;                         // a shower is shorter than a fair spell
      } else {
        amb.cover = between(climate.cover);
        if (amb.cover >= R.minCover) amb.cover = R.minCover - 0.05 * rand();   // grey, not wet
        if (rand() < (climate.mist || 0)) amb.mist = 0.5 + 0.5 * rand();
        else if (rand() < (climate.dust || 0)) { amb.dust = 0.4 + 0.6 * rand(); amb.wind = 0.6 + 0.4 * rand(); amb.cover = Math.min(amb.cover, 0.3); }
      }
      frosty = rand() < (climate.frost || 0);
    }
    function compose() {
      for (const k of HELD) target[k] = amb[k] || 0;
      if (m !== 'auto') for (const k of HELD) target[k] = (k === 'wind' ? spec.wind.base : k === 'aurora' ? target.aurora : 0);
      if (m !== 'auto') Object.assign(target, spec.modes[m]);
      if (scene) for (const k of HELD) if (scene[k] !== undefined) target[k] = scene[k];
      if (target.rain > 0 || target.snow > 0) target.cover = Math.max(target.cover, R.minCover + 0.1);
    }
    spell(); compose();
    /* start where the spell is, not easing in from nothing */
    for (const k of ['cover', 'mist', 'dust', 'wind', 'aurora']) state[k] = target[k];
    const gate = () => smooth(R.minCover - 0.12, R.minCover + 0.04, state.cover);
    state.wetFall = target.rain; state.snowFall = target.snow;
    state.rain = target.rain * gate(); state.snow = target.snow * gate();
    /* a card's weather, or a reader's pick, is there at once, not ten minutes on; only floodwater is left to rise */
    function snap(s) {
      for (const k of ['cover', 'mist', 'dust', 'wind', 'thunder', 'fire', 'ash', 'aurora', 'parched']) state[k] = target[k];
      state.wetFall = target.rain; state.snowFall = target.snow;
      state.rain = target.rain * gate(); state.snow = target.snow * gate();
      state.frost = target.frost; state.wet = Math.max(target.wet, target.rain > 0.05 ? 1 : 0, s ? 0 : state.wet);
      if (target.snow > 0.05) state.lying = 1; else if (s && s.snow === 0) state.lying = 0;
    }
    const ease = (k, to, seconds, dt) => { state[k] += (to - state[k]) * Math.min(1, dt / seconds); };

    const api = {
      state, climate,
      mode: () => m,
      scene: () => sceneId,
      setMode(v) { m = spec.modes[v] ? v : 'auto'; if (m === 'auto') spell(); compose(); hurry = R.easeSeconds * 0.4; if (!scene) snap(null); },   // a reader's pick shows within seconds
      setScene(id) {
        const s = id && spec.scenes[id];
        if ((s ? id : null) === sceneId) return;
        sceneId = s ? id : null; scene = s || null; compose(); hurry = R.easeSeconds * 0.8; wasRaining = 0; bowLeft = 0;
        snap(s);
      },
      step(dt, ctx) {
        const night = ctx && ctx.night ? ctx.night : 0;
        state.bolts = [];
        if (m === 'auto' && !scene) { left -= dt; if (left <= 0) { spell(); compose(); } }
        const quick = hurry > 0 ? 5 : 1, slow = R.easeSeconds / quick; hurry -= dt;   // a card, or a reader's pick, arrives within seconds
        for (const k of ['cover', 'mist', 'dust', 'wind', 'thunder', 'fire', 'ash', 'aurora']) ease(k, target[k], slow, dt);
        /* the water comes up steadily, and goes down the same way */
        state.flood += clamp(target.flood - state.flood, -dt / spec.flood.riseSeconds, dt / spec.flood.riseSeconds);
        const gd = (sec) => sec / quick;
        ease('wetFall', target.rain, slow, dt); ease('snowFall', target.snow, slow, dt);
        state.rain = (state.wetFall || 0) * gate(); state.snow = (state.snowFall || 0) * gate();

        /* gusts: the wind leans in and lets go */
        gustLeft -= dt;
        if (gustLeft <= 0) { gustLeft = between(spec.wind.gustSeconds); gustTo = rand() * spec.wind.gustStrength * (0.4 + state.wind); }
        state.gust += (gustTo - state.gust) * Math.min(1, dt * 1.5);

        /* the ground: wet with rain, white with lying snow, frost on a clear cold night, parched in a drought */
        const wetTo = Math.max(state.rain > 0.05 ? 1 : 0, target.wet);
        ease('wet', wetTo, gd(wetTo > state.wet ? Gd.wetUpSeconds : Gd.drySeconds), dt);
        ease('lying', state.snow > 0.05 ? 1 : 0, gd(state.snow > 0.05 ? Gd.snowUpSeconds : Gd.meltSeconds), dt);
        const frostTo = Math.max(target.frost, frosty && night > 0.5 && state.cover < 0.45 && state.rain < 0.02 ? 1 : 0);
        ease('frost', frostTo, gd(frostTo > state.frost ? Gd.frostUpSeconds : Gd.frostDownSeconds), dt);
        ease('parched', target.parched, slow, dt);

        /* a rainbow, when a shower passes and the cloud breaks */
        if (state.rain > spec.rainbow.afterRain) wasRaining = 1;
        if (wasRaining && state.rain < 0.03 && state.cover < 0.85 && (!scene || scene.rain > 0)) { bowLeft = spec.rainbow.seconds; wasRaining = 0; }
        bowLeft -= dt;
        ease('rainbow', bowLeft > 0 ? 1 : 0, 6, dt);

        /* lightning: only out of heavy rain, and only when the spell (or the card) thunders */
        if (state.thunder > 0.3 && state.rain > L.minRain && rand() < (L.perMinute / 60) * state.thunder * dt) {
          const km = lerp(L.distanceKm[0], L.distanceKm[1], Math.pow(rand(), 0.8));
          state.bolts.push({ km, azimuth: rand() * Math.PI * 2, bolt: rand() < L.boltShare, seed: rand() });
        }

        /* an earthquake comes in bursts, with quiet between */
        ease('quake', target.quake, 2, dt);
        quakeLeft -= dt;
        if (quakeLeft <= 0) { quakeOn = !quakeOn; quakeLeft = between(quakeOn ? spec.quake.burstSeconds : spec.quake.gapSeconds); }
        state.shake += ((quakeOn ? state.quake : 0) - state.shake) * Math.min(1, dt * 3);
        return state;
      },
    };
    return api;
  }

  /**
   * Where a flood lies: the `percentile` of the heights round (cx, cz), so the
   * low ground fills first - at least `minAboveSeaM` over the sea, and never more
   * than `maxAboveBaseM` over the plot the town stands on (height 0).
   */
  function floodLevel(heightAt, cx, cz, radius, seaY, spec) {
    const hs = [];
    for (let i = -12; i <= 12; i++) for (let j = -12; j <= 12; j++) {
      const x = cx + (i / 12) * radius, z = cz + (j / 12) * radius;
      if (Math.hypot(x - cx, z - cz) <= radius) hs.push(heightAt(x, z));
    }
    hs.sort((a, b) => a - b);
    const p = hs.length ? hs[Math.floor(clamp(spec.percentile, 0, 1) * (hs.length - 1))] : 0;
    const floor = Number.isFinite(seaY) ? seaY + spec.minAboveSeaM : -Infinity;
    return Math.min(spec.maxAboveBaseM, Math.max(p, floor, spec.maxAboveBaseM * 0.6));
  }

  /* ----------------------------------------------------------- the picture */

  const NOISE = `
    float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
    float noise(vec2 p) {
      vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
      return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
    }
    float fbm(vec2 p) {
      float s = 0.0, a = 0.5;
      for (int i = 0; i < 5; i++) { s += a * noise(p); p = p * 2.03 + vec2(17.1, 9.2); a *= 0.5; }
      return s;
    }`;

  const VERT = `
    varying vec3 vDir;
    void main() { vDir = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;

  const FRAG = `
    varying vec3 vDir;
    uniform vec3 uZenith, uMid, uHorizon, uSunDir, uSunCol, uMoonDir, uMoonCol, uGrey;
    uniform float uSunAmt, uMoonAmt, uStars, uOvercast, uCover, uLight, uCirrus, uScale, uFlat, uSoft, uTime;
    uniform vec2 uWind;
    uniform float uFlash, uRainbow, uBowAngle, uBowWidth, uAurora, uFire, uFireAz, uDust;
    uniform vec3 uAur1, uAur2, uFireCol, uDustCol;
    ${NOISE}
    vec3 hue(float h) { return clamp(abs(fract(h + vec3(0.0, 2.0 / 3.0, 1.0 / 3.0)) * 6.0 - 3.0) - 1.0, 0.0, 1.0); }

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

      /* the far-north lights: curtains of rays, green below and violet above */
      if (uAurora > 0.01 && e > 0.02) {
        float az = atan(d.z, d.x);
        float wob = fbm(vec2(az * 1.6 + uTime * 0.02, 1.7));
        float h = (e - 0.07 - (wob - 0.5) * 0.12) / 0.45;
        float curtain = smoothstep(0.38, 0.7, fbm(vec2(az * 1.2 - uTime * 0.015, 4.0)));
        float rays = noise(vec2(az * 70.0 + wob * 8.0, uTime * 0.25));
        float vert = smoothstep(0.0, 0.08, h) * smoothstep(1.0, 0.25, h);
        vec3 ac = mix(uAur1, uAur2, clamp(h * 1.3, 0.0, 1.0));
        col += ac * curtain * vert * (0.35 + 0.65 * rays) * uAurora * (1.0 - uOvercast);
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

      /* lightning lights the cloud from inside */
      col += vec3(0.85, 0.88, 1.0) * uFlash * (0.18 + cloudA * 0.9) * smoothstep(-0.05, 0.25, e);

      /* the rainbow: 42 degrees round the point opposite the sun, red outside */
      if (uRainbow > 0.01 && e > 0.0) {
        float ang = degrees(acos(clamp(dot(d, -uSunDir), -1.0, 1.0)));
        float x = (ang - (uBowAngle - uBowWidth)) / uBowWidth;
        float band = smoothstep(0.0, 0.25, x) * smoothstep(1.0, 0.75, x);
        float x2 = ((uBowAngle + 9.0 + uBowWidth * 1.4) - ang) / (uBowWidth * 1.4);
        float band2 = smoothstep(0.0, 0.25, x2) * smoothstep(1.0, 0.75, x2) * 0.35;
        vec3 bow = hue((1.0 - clamp(x, 0.0, 1.0)) * 0.78) * band + hue((1.0 - clamp(x2, 0.0, 1.0)) * 0.78) * band2;
        float inside = smoothstep(uBowAngle - uBowWidth, uBowAngle - uBowWidth - 6.0, ang) * 0.06;
        col += (bow * 0.55 + inside) * uRainbow * uSunAmt * smoothstep(0.0, 0.1, e) * (1.0 - cloudA * 0.6);
      }

      /* a fire beyond the hills: the horizon glows under it */
      if (uFire > 0.01) {
        float fa = atan(d.x, d.z);
        float dA = abs(mod(fa - uFireAz + 3.14159265, 6.2831853) - 3.14159265);
        float glow = exp(-dA * dA * 5.0) * exp(-max(e, 0.0) * 8.0) * uFire;
        col = mix(col, uFireCol * (0.6 + 0.4 * uLight), clamp(glow * 0.75, 0.0, 0.8));
        col += uFireCol * glow * (1.0 - uLight) * 0.35;
      }

      /* blowing dust: thickest at the horizon */
      col = mix(col, uDustCol * (0.35 + 0.65 * uLight), uDust * (0.35 + 0.65 * (1.0 - up)));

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

  const PART_VERT = `
    uniform float uTime, uHeight, uRadius, uFall, uDrift, uSwirl, uAmount, uSize;
    uniform vec3 uCam; uniform vec2 uWind;
    attribute vec4 aSeed;     // x and z in -1..1, a phase, a share
    varying float vA, vR;
    void main() {
      float fall = fract(aSeed.z - uTime * uFall / uHeight);
      vec2 base = aSeed.xy * uRadius + uWind * uDrift * uTime;
      base += vec2(sin(uTime * 0.9 + aSeed.w * 30.0), cos(uTime * 0.7 + aSeed.w * 17.0)) * uSwirl;
      vec2 rel = mod(base - uCam.xz + uRadius, 2.0 * uRadius) - uRadius;
      vec3 w = vec3(uCam.x + rel.x, uCam.y + uHeight * 0.5 - fall * uHeight, uCam.z + rel.y);
      float dist = length(rel);
      vA = step(aSeed.w, uAmount) * smoothstep(uRadius, uRadius * 0.5, dist) * smoothstep(0.0, 0.08, fall) * smoothstep(1.0, 0.9, fall);
      vR = aSeed.w;
      vec4 mv = viewMatrix * vec4(w, 1.0);
      gl_PointSize = clamp(uSize * (8.0 / max(0.5, -mv.z)), 1.0, uSize * 3.0);
      gl_Position = projectionMatrix * mv;
    }`;
  const PART_FRAG = `
    uniform vec3 uColour, uHot; uniform float uOpacity, uHotShare;
    varying float vA, vR;
    void main() {
      float r = length(gl_PointCoord - 0.5);
      float a = smoothstep(0.5, 0.15, r) * vA * uOpacity;
      if (a < 0.01) discard;
      gl_FragColor = vec4(mix(uColour, uHot, step(1.0 - uHotShare, fract(vR * 7.31))), a);
    }`;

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

  const UV_VERT = `varying vec2 vUv; varying vec3 vW;
    void main() { vUv = uv; vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`;

  const CURT_FRAG = `
    varying vec2 vUv; varying vec3 vW;
    uniform vec3 uColour; uniform float uOpacity, uTime, uPatches;
    ${NOISE}
    void main() {
      float a = vUv.x * 6.2831853;
      float shaft = smoothstep(0.52, 0.8, noise(vec2(a * uPatches * 0.32 + uTime * 0.01, 3.0)) * 0.6 + noise(vec2(a * uPatches * 1.1, uTime * 0.02)) * 0.4);
      float streak = noise(vec2(a * 140.0, vUv.y * 5.0 + uTime * 1.6));
      float up = smoothstep(1.0, 0.1, vUv.y) * smoothstep(0.0, 0.06, vUv.y);
      float al = shaft * (0.35 + 0.65 * smoothstep(0.35, 0.9, streak)) * up * uOpacity;
      if (al < 0.005) discard; gl_FragColor = vec4(uColour, al);
    }`;

  const MIST_FRAG = `
    varying vec2 vUv; varying vec3 vW;
    uniform vec3 uColour, uCam; uniform float uTime, uAmount, uRadius, uSeed;
    ${NOISE}
    void main() {
      float d = length(vW.xz - uCam.xz);
      float n = fbm(vW.xz * 0.025 + vec2(uSeed, uSeed * 0.7) + uTime * vec2(0.018, 0.008));
      float a = smoothstep(0.32, 0.72, n) * uAmount * smoothstep(uRadius, uRadius * 0.35, d) * smoothstep(1.5, 10.0, d);
      if (a < 0.004) discard; gl_FragColor = vec4(uColour, a);
    }`;

  const SMOKE_FRAG = `
    varying vec2 vUv; varying vec3 vW;
    uniform vec3 uSmoke, uGlow; uniform float uTime, uAmount, uSeed, uLight, uLean;
    ${NOISE}
    void main() {
      float y = vUv.y;
      float w = mix(0.22, 1.0, pow(y, 0.7));
      float x = (vUv.x - 0.5) * 2.0 / w - y * y * uLean;
      float n = fbm(vec2(x * 1.4 + uSeed, y * 2.6 - uTime * 0.12));
      float body = smoothstep(1.0, 0.15, abs(x) + (n - 0.5) * 1.1);
      float a = body * smoothstep(0.0, 0.06, y) * smoothstep(1.0, 0.5, y) * uAmount;
      vec3 c = uSmoke * (0.45 + 0.55 * uLight) * (0.7 + 0.6 * n);
      c = mix(c, uGlow, smoothstep(0.22, 0.0, y) * (0.6 + 0.4 * (1.0 - uLight)));
      if (a < 0.004) discard; gl_FragColor = vec4(c, a * 0.85);
    }`;

  const WATER_FRAG = `
    varying vec2 vUv; varying vec3 vW;
    uniform vec3 uCol, uDeep, uSky, uCam, uSunDir, uSunCol; uniform float uTime, uOpacity, uLight, uFogNear, uFogFar, uRain;
    ${NOISE}
    void main() {
      vec3 v = normalize(uCam - vW);
      float fres = pow(1.0 - clamp(v.y, 0.0, 1.0), 4.0);
      /* the surface: slow swells and fine wind ripples, which tilt what it reflects */
      vec2 q = vW.xz;
      float n1 = noise(q * 0.18 + uTime * vec2(0.12, 0.05)), n2 = noise(q * 0.9 - uTime * vec2(0.35, 0.6)), n3 = noise(q * 3.1 + uTime * vec2(0.9, -0.4));
      float hgt = n1 * 0.5 + n2 * 0.35 + n3 * 0.15;
      vec2 slope = vec2(noise(q * 0.9 + vec2(0.7, 0.0) - uTime * vec2(0.35, 0.6)) - n2, noise(q * 0.9 + vec2(0.0, 0.7) - uTime * vec2(0.35, 0.6)) - n2);
      vec3 nrm = normalize(vec3(slope.x * 1.4, 1.0, slope.y * 1.4));
      float pit = smoothstep(0.82, 0.97, noise(q * 5.0 + floor(uTime * 7.0) * 13.1)) * uRain;
      /* silt-brown water, darker where it runs deep, with the sky laid on it at a slant */
      vec3 body = mix(uCol, uDeep, hgt) * (0.3 + 0.7 * uLight);
      vec3 refl = uSky * (0.55 + 0.35 * hgt);
      vec3 c = mix(body, refl, clamp(0.12 + 0.5 * fres + slope.x * 0.6, 0.0, 0.7));
      vec3 h = normalize(v + uSunDir);
      c += uSunCol * pow(max(dot(nrm, h), 0.0), 90.0) * 0.8 * uLight;
      c += pit * 0.1;
      float dist = length(vW.xz - uCam.xz);
      c = mix(c, uSky, smoothstep(uFogNear, uFogFar, dist));
      gl_FragColor = vec4(c, mix(uOpacity, 1.0, fres) * smoothstep(uFogFar * 1.05, uFogFar * 0.8, dist));
    }`;

  /**
   * Lay the weather on a material: frost and lying snow whiten what faces the
   * sky, wet darkens everything, a drought bleaches it toward straw. `u` is the
   * uniform the sky writes (Sky.create's opt.ground); the same one for every
   * material, so one write moves the whole town.
   */
  function weatherize(THREE, m, u, spec) {
    if (!m || m.userData.weatherized) return m;
    m.userData.weatherized = true;
    const G = spec.ground, col = (h) => new THREE.Color(h);
    const before = m.onBeforeCompile, key = m.customProgramCacheKey;
    const look = { uWxFrost: { value: col(G.frost) }, uWxSnow: { value: col(G.snow) }, uWxParched: { value: col(G.parched) } };
    m.onBeforeCompile = (sh, r) => {
      if (before) before.call(m, sh, r);
      Object.assign(sh.uniforms, look, { uWx: u });
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vWxN;')
        .replace('#include <beginnormal_vertex>', '#include <beginnormal_vertex>\nvWxN = normalize(mat3(modelMatrix) * objectNormal);');
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vWxN; uniform vec4 uWx; uniform vec3 uWxFrost, uWxSnow, uWxParched;')
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
{
  float wxUp = smoothstep(0.35, 0.85, normalize(vWxN).y);
  float wxL = dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11));
  diffuseColor.rgb = mix(diffuseColor.rgb, uWxParched * (0.7 + wxL * 0.6), uWx.z * ${Number(G.parchedAmount).toFixed(3)});
  diffuseColor.rgb *= 1.0 - uWx.y * ${Number(G.wetDarken).toFixed(3)};
  diffuseColor.rgb = mix(diffuseColor.rgb, uWxFrost * (0.55 + wxL * 0.6), uWx.x * wxUp * 0.6);
  diffuseColor.rgb = mix(diffuseColor.rgb, uWxSnow, clamp(uWx.w * (wxUp * 1.2 - 0.1), 0.0, 1.0));
}`);
    };
    m.customProgramCacheKey = () => `${key ? key.call(m) : ''}|wx`;
    m.needsUpdate = true;
    return m;
  }

  /**
   * Build the sky into a THREE scene. Returns the handle the world drives:
   *   sky(phase)              day, dusk or night - what the Actions clock says
   *   setPlace(id, lat)       which climate to follow
   *   setSeason(id)           the season's light (world.dome.seasonLight), looks only
   *   setMode(m)              the reader's: 'auto' or a name in weather.modes
   *   setScene(id)            an event card's scene, or null
   *   setFlood(level)         where the water lies, in stage metres (Sky.floodLevel)
   *   update(dt, ctx)         one frame; ctx { camera, ground(x,z), inside }
   * and what the world dresses its own lights, fog and camera from:
   *   .horizon .light .sunDir .sunColour .fogScale .lightScale .flash .shake .bolts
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

    const grey = col(D.grey), moonC = col(D.moonColour), moonNow = moonC.clone();
    const az = (D.sunAzimuthDeg * Math.PI) / 180;
    const dirOf = (el, a) => new THREE.Vector3(Math.cos(el) * Math.sin(a), Math.sin(el), Math.cos(el) * Math.cos(a));
    const tintNow = new THREE.Color(1, 1, 1); let tintAmt = 0;
    const groundU = opt.ground || { value: new THREE.Vector4() };
    const outside = [];          // everything that is weather out of doors, hidden when you go in

    const C = D.clouds, FI = Wx.fire, AU = Wx.aurora;
    const uniforms = {
      uZenith: { value: new THREE.Color() }, uMid: { value: new THREE.Color() }, uHorizon: { value: new THREE.Color() },
      uSunDir: { value: new THREE.Vector3(0, 1, 0) }, uSunCol: { value: new THREE.Color() },
      uMoonDir: { value: new THREE.Vector3(0, 1, 0) }, uMoonCol: { value: moonNow },
      uGrey: { value: new THREE.Color() },
      uSunAmt: { value: 1 }, uMoonAmt: { value: 0 }, uStars: { value: 0 }, uOvercast: { value: 0 }, uCover: { value: 0.3 },
      uLight: { value: 1 }, uCirrus: { value: C.cirrus }, uScale: { value: C.scale }, uFlat: { value: C.heightScale }, uSoft: { value: C.softness },
      uTime: { value: 0 }, uWind: { value: new THREE.Vector2() },
      uFlash: { value: 0 }, uRainbow: { value: 0 }, uBowAngle: { value: Wx.rainbow.angleDeg }, uBowWidth: { value: Wx.rainbow.widthDeg },
      uAurora: { value: 0 }, uAur1: { value: col(AU.colours[0]) }, uAur2: { value: col(AU.colours[1]) },
      uFire: { value: 0 }, uFireAz: { value: (FI.azimuthDeg * Math.PI) / 180 }, uFireCol: { value: col(FI.glow) },
      uDust: { value: 0 }, uDustCol: { value: col(Wx.dust.tint) },
    };
    const dome = new THREE.Mesh(
      new THREE.SphereGeometry(900, 32, 20),
      new THREE.ShaderMaterial({ uniforms, vertexShader: VERT, fragmentShader: FRAG, side: THREE.BackSide, depthWrite: false, fog: false })
    );
    dome.frustumCulled = false; dome.renderOrder = 1000;   // after the ground, so it only fills what is left
    scene.add(dome);
    const auroraPair = [col(AU.colours[0]), col(AU.colours[1])];

    /* rain: streaks near you, ripples on the ground, and far curtains */
    const rainGroup = new THREE.Group(); rainGroup.visible = false; scene.add(rainGroup); outside.push(rainGroup);
    const S = Wx.streaks;
    const sg = new THREE.BufferGeometry(), n = S.count;
    const seed = new Float32Array(n * 2 * 3), end = new Float32Array(n * 2);
    const r = rng('streaks');
    for (let i = 0; i < n; i++) {
      const x = r() * 2 - 1, z = r() * 2 - 1, y = r();
      for (let k = 0; k < 2; k++) { seed.set([x, y, z], (i * 2 + k) * 3); end[i * 2 + k] = k; }
    }
    sg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 2 * 3), 3));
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

    const CU = Wx.curtains;
    const curtainU = { uColour: { value: new THREE.Color() }, uOpacity: { value: 0 }, uTime: { value: 0 }, uPatches: { value: CU.patches } };
    const curtain = new THREE.Mesh(
      new THREE.CylinderGeometry(CU.radiusM, CU.radiusM, CU.heightM, 48, 1, true),
      new THREE.ShaderMaterial({ uniforms: curtainU, vertexShader: UV_VERT, fragmentShader: CURT_FRAG, transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false })
    );
    curtain.frustumCulled = false; curtain.renderOrder = 999; scene.add(curtain); outside.push(curtain);

    /* flakes, grains and ash: one kind of particle box, three loads */
    function particles(P, name) {
      const g = new THREE.BufferGeometry(), rr = rng(name), sd = new Float32Array(P.count * 4);
      for (let i = 0; i < P.count; i++) sd.set([rr() * 2 - 1, rr() * 2 - 1, rr(), rr()], i * 4);
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P.count * 3), 3));
      g.setAttribute('aSeed', new THREE.BufferAttribute(sd, 4));
      const u = {
        uTime: { value: 0 }, uHeight: { value: P.heightM }, uRadius: { value: P.radiusM }, uFall: { value: P.fallMps }, uDrift: { value: P.drift },
        uSwirl: { value: P.swirl }, uAmount: { value: 0 }, uSize: { value: P.sizePx }, uCam: { value: new THREE.Vector3() }, uWind: { value: new THREE.Vector2() },
        uColour: { value: col(P.colour) }, uHot: { value: col(P.hot || P.colour) }, uOpacity: { value: P.opacity }, uHotShare: { value: P.hotShare || 0 },
      };
      const pts = new THREE.Points(g, new THREE.ShaderMaterial({ uniforms: u, vertexShader: PART_VERT, fragmentShader: PART_FRAG, transparent: true, depthWrite: false, fog: false }));
      pts.frustumCulled = false; pts.visible = false; scene.add(pts); outside.push(pts);
      return { pts, u, base: col(P.colour) };
    }
    const snowP = particles(Wx.particles.snow, 'snow'), dustP = particles(Wx.particles.dust, 'dust'), ashP = particles(Wx.particles.ash, 'ash');

    /* mist: soft sheets lying low over the ground round you */
    const MI = Wx.mist, mistC = col(MI.colour);
    const mists = MI.heightsM.map((h, k) => {
      const u = { uColour: { value: mistC.clone() }, uCam: { value: new THREE.Vector3() }, uTime: { value: 0 }, uAmount: { value: 0 }, uRadius: { value: MI.radiusM }, uSeed: { value: k * 7.3 } };
      const m = new THREE.Mesh(new THREE.CircleGeometry(MI.radiusM, 48), new THREE.ShaderMaterial({ uniforms: u, vertexShader: UV_VERT, fragmentShader: MIST_FRAG, transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false }));
      m.rotation.x = -Math.PI / 2; m.frustumCulled = false; m.visible = false; m.userData.h = h; scene.add(m); outside.push(m);
      return { m, u };
    });

    /* a wildfire: plumes of smoke standing over the hills, a glow under them */
    const plumes = [];
    const pr = rng('plumes');
    for (let k = 0; k < FI.plumes; k++) {
      const u = { uSmoke: { value: col(FI.smoke) }, uGlow: { value: col(FI.glow) }, uTime: { value: 0 }, uAmount: { value: 0 }, uSeed: { value: pr() * 50 }, uLight: { value: 1 }, uLean: { value: 0.5 } };
      const w = FI.widthM * (0.7 + 0.6 * pr()), h = FI.heightM * (0.7 + 0.5 * pr());
      const geo = new THREE.PlaneGeometry(w, h); geo.translate(0, h / 2 - 4, 0);
      const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({ uniforms: u, vertexShader: UV_VERT, fragmentShader: SMOKE_FRAG, transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false }));
      m.frustumCulled = false; m.visible = false; m.renderOrder = 998; scene.add(m); outside.push(m);
      const a = (FI.azimuthDeg + (k - (FI.plumes - 1) / 2) * (FI.spreadDeg / Math.max(1, FI.plumes - 1)) + (pr() - 0.5) * 6) * Math.PI / 180;
      plumes.push({ m, u, a, dist: FI.distanceM * (0.85 + 0.3 * pr()) });
    }

    /* a flood: water lying over the low ground */
    const FL = Wx.flood;
    const waterU = { uCol: { value: col(FL.colour) }, uDeep: { value: col(FL.deep) }, uSky: { value: new THREE.Color() }, uCam: { value: new THREE.Vector3() },
      uTime: { value: 0 }, uOpacity: { value: FL.opacity }, uLight: { value: 1 }, uFogNear: { value: 80 }, uFogFar: { value: 300 }, uRain: { value: 0 },
      uSunDir: { value: new THREE.Vector3(0, 1, 0) }, uSunCol: { value: new THREE.Color() } };
    const water = new THREE.Mesh(new THREE.CircleGeometry(FL.radiusM, 64), new THREE.ShaderMaterial({ uniforms: waterU, vertexShader: UV_VERT, fragmentShader: WATER_FRAG, transparent: true, depthWrite: false, fog: false }));
    water.rotation.x = -Math.PI / 2; water.frustumCulled = false; water.visible = false; scene.add(water); outside.push(water);
    let floodTo = 0, floodBelow = -50;

    /* lightning: a jagged ribbon from the cloud to the ground, gone in a blink */
    const boltMat = new THREE.MeshBasicMaterial({ color: 0xf2f4ff, transparent: true, opacity: 0, depthWrite: false, fog: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
    const bolt = new THREE.Mesh(new THREE.BufferGeometry(), boltMat);
    bolt.frustumCulled = false; bolt.renderOrder = 1001; bolt.visible = false; scene.add(bolt); outside.push(bolt);
    let flashT = -1, flashLen = Wx.lightning.flashSeconds, flashSeed = 0;
    function drawBolt(b, cam) {
      const rr = rng(`bolt${b.seed}`), dist = clamp(b.km * Wx.lightning.stageMetresPerKm, 120, 600);
      const cx = cam.position.x + Math.sin(b.azimuth) * dist, cz = cam.position.z + Math.cos(b.azimuth) * dist;
      const top = 260, toCam = new THREE.Vector3(cam.position.x - cx, 0, cam.position.z - cz).normalize();
      const side = new THREE.Vector3(-toCam.z, 0, toCam.x);
      const pos = [];
      function branch(x, y, z, len, width, depth) {
        let p = new THREE.Vector3(x, y, z);
        const steps = Math.max(4, Math.round(len / 9));
        for (let i = 0; i < steps; i++) {
          const q = p.clone().add(new THREE.Vector3((rr() - 0.5) * 14, -len / steps, 0).applyAxisAngle(new THREE.Vector3(0, 1, 0), b.azimuth));
          q.addScaledVector(side, (rr() - 0.5) * 10);
          const w = width * (1 - (i / steps) * 0.5);
          const a1 = p.clone().addScaledVector(side, -w), a2 = p.clone().addScaledVector(side, w), b1 = q.clone().addScaledVector(side, -w), b2 = q.clone().addScaledVector(side, w);
          pos.push(...a1.toArray(), ...a2.toArray(), ...b1.toArray(), ...a2.toArray(), ...b2.toArray(), ...b1.toArray());
          if (depth < 2 && rr() < 0.18) branch(q.x, q.y, q.z, len * 0.35, width * 0.55, depth + 1);
          p = q;
          if (p.y < 0) break;
        }
      }
      branch(cx, cam.position.y + top, cz, top + 10, 0.9, 0);
      bolt.geometry.dispose();
      bolt.geometry = new THREE.BufferGeometry();
      bolt.geometry.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    }

    /* weather state */
    let wx = weather('start', climateOf(45, Wx), Wx, 'auto'), placeId = '', mode = 'auto', sceneId = null;
    const windDir = (Wx.wind.directionDeg * Math.PI) / 180, windV = new THREE.Vector2(Math.sin(windDir), Math.cos(windDir));
    let clock = 0;
    const windPos = new THREE.Vector2(), drift = new THREE.Vector2();
    const white = new THREE.Color(1, 1, 1), snowGrey = col('#C9CDD2');
    let seasonC = null, seasonBy = 0, seasonLight = 1;

    const handle = {
      mesh: dome,
      horizon: cur.horizonC.clone(), light: 1, sunDir: dirOf(1, az), sunColour: cur.sunC.clone(), rain: 0, cover: 0, overcast: 0, fogScale: 1, lightScale: 1,
      flash: 0, shake: 0, bolts: [], state: null, climate: wx.climate.id, ground: groundU,
      sky(name) { target = phases[name] || phases.day; },
      setPlace(id, lat) {
        const key = `${id}|${lat}`; if (key === placeId) return; placeId = key;
        wx = weather(`${id}|${Math.floor((opt.now ? opt.now() : Date.now()) / 3.6e6)}`, climateOf(lat, Wx), Wx, mode);
        wx.setScene(sceneId);
        handle.climate = wx.climate.id;
      },
      /** The season's light (components.json world.dome.seasonLight): a little warmer in summer, cooler and dimmer in winter. Looks only. */
      setSeason(id) { const s = (D.seasonLight || {})[id]; seasonC = s && s.toward ? col(s.toward) : null; seasonBy = s ? s.by || 0 : 0; seasonLight = s && Number.isFinite(s.light) ? s.light : 1; handle.season = s ? id : null; },
      setMode(m) { mode = Wx.modes[m] ? m : 'auto'; wx.setMode(mode); },
      setScene(id) { sceneId = id && Wx.scenes[id] ? id : null; wx.setScene(sceneId); },
      setFlood(level, below) { floodTo = level; if (Number.isFinite(below)) floodBelow = below; },
      mode: () => mode,
      scene: () => sceneId,
      modes: () => ['auto', ...Object.keys(Wx.modes)],
      scenes: () => Object.keys(Wx.scenes).filter((k) => !k.startsWith('$')),
      weather: () => wx,
      update(dt, ctx) {
        ctx = ctx || {};
        const k = Math.min(1, dt * 1.6), sc = sceneId ? Wx.scenes[sceneId] : null;
        cur.horizonC.lerp(target.horizonC, k); cur.midC.lerp(target.midC, k); cur.zenithC.lerp(target.zenithC, k); cur.sunC.lerp(target.sunC, k);
        for (const f of ['light', 'sunElevation', 'sunAmount', 'moonElevation', 'moonAmount', 'stars']) cur[f] += (target[f] - cur[f]) * k;
        const st = wx.step(dt, { night: clamp(1 - cur.light, 0, 1) });
        handle.state = st; clock += dt;

        /* the washes: greyed by overcast, darkened by a storm, lifted for snow, tinted by dust, mist, fire or a scene */
        const overcast = clamp((st.cover - 0.5) / 0.45, 0, 1), storm = st.rain;
        const g0 = grey.clone().lerp(snowGrey, clamp(st.snow * 1.5, 0, 1)).multiplyScalar(1 - D.stormDarken * storm);
        const mixTo = D.greyAmount * overcast;
        const lum = (c) => c.r * 0.3 + c.g * 0.59 + c.b * 0.11;
        const tintTo = sc && sc.tint ? col(sc.tint) : white; const tintAmtTo = sc && sc.tint ? sc.tintAmount || 0 : 0;
        tintNow.lerp(tintTo, Math.min(1, dt * 0.5)); tintAmt += (tintAmtTo - tintAmt) * Math.min(1, dt * 0.5);
        const dustC = col(Wx.dust.tint), fireC = col(FI.tint);
        const wash = (c) => {
          const o = c.clone(), g = g0.clone().multiplyScalar(Math.max(0.55, lum(c) / 0.75)), lightF = Math.min(1, 0.55 + cur.light * 0.5);
          o.lerp(g.multiplyScalar(lightF), mixTo).multiplyScalar(1 - D.stormDarken * 0.5 * storm);
          o.lerp(mistC.clone().multiplyScalar(0.25 + 0.75 * cur.light), st.mist * 0.55);
          o.lerp(dustC.clone().multiplyScalar(0.3 + 0.7 * cur.light), st.dust * Wx.dust.tintAmount);
          o.lerp(fireC.clone().multiplyScalar(0.4 + 0.6 * cur.light), st.fire * FI.tintAmount);
          return o.lerp(tintNow.clone().multiplyScalar(Math.max(0.25, lum(o) / 0.6)), tintAmt);
        };
        const hz = wash(cur.horizonC), md = wash(cur.midC), zn = wash(cur.zenithC);
        uniforms.uHorizon.value.copy(hz); uniforms.uMid.value.copy(md); uniforms.uZenith.value.copy(zn);
        uniforms.uGrey.value.copy(g0);
        uniforms.uSunCol.value.copy(cur.sunC);
        const sunDir = dirOf(cur.sunElevation, az), moonDir = dirOf(cur.moonElevation, az + Math.PI * 0.85);
        uniforms.uSunDir.value.copy(sunDir); uniforms.uMoonDir.value.copy(moonDir);
        moonNow.lerp(sc && sc.moonColour ? col(sc.moonColour) : moonC, Math.min(1, dt));
        uniforms.uSunAmt.value = cur.sunAmount; uniforms.uMoonAmt.value = cur.moonAmount; uniforms.uStars.value = cur.stars;
        uniforms.uOvercast.value = overcast; uniforms.uCover.value = st.cover; uniforms.uLight.value = cur.light;
        uniforms.uTime.value = clock;
        const windy = st.wind + st.gust;
        const speed = C.windSpeed * (1 + st.rain * 0.8 + overcast * 0.3 + windy * 2.5);
        windPos.addScaledVector(windV, speed * dt); uniforms.uWind.value.copy(windPos);
        drift.copy(windV).multiplyScalar(0.3 + windy);
        uniforms.uRainbow.value = st.rainbow * clamp(cur.sunElevation * 4, 0, 1);
        const pair = sc && sc.auroraColours ? sc.auroraColours.map(col) : auroraPair;
        uniforms.uAur1.value.lerp(pair[0], Math.min(1, dt)); uniforms.uAur2.value.lerp(pair[1], Math.min(1, dt));
        uniforms.uAurora.value = st.aurora * AU.strength * (sc && sc.aurora ? 1 : clamp(cur.stars, 0, 1));
        uniforms.uFire.value = st.fire;
        uniforms.uDust.value = st.dust * 0.6;

        /* lightning: a flash now, the bolt if it shows, and thunder for the sound to roll later */
        handle.bolts = st.bolts;
        const cam = ctx.camera;
        for (const b of st.bolts) { flashT = 0; flashLen = Wx.lightning.flashSeconds * (0.7 + 0.6 * b.seed); flashSeed = b.seed; if (b.bolt && cam) { drawBolt(b, cam); bolt.visible = !ctx.inside; } }
        if (flashT >= 0) {
          flashT += dt;
          const ph = flashT / flashLen;
          const flick = ph < 1 ? (1 - ph) * (0.6 + 0.4 * Math.abs(Math.sin(flashT * 60 + flashSeed * 20))) : 0;
          handle.flash = flick; boltMat.opacity = flick;
          if (ph >= 1) { flashT = -1; bolt.visible = false; handle.flash = 0; }
        }
        uniforms.uFlash.value = handle.flash * (ctx.inside ? 0 : 1);

        handle.horizon.copy(hz); handle.light = cur.light; handle.cover = st.cover; handle.rain = st.rain; handle.overcast = overcast;
        handle.sunDir.copy(cur.sunAmount > 0.3 || cur.moonAmount < 0.3 ? sunDir : moonDir).normalize();
        handle.sunColour.copy(cur.sunAmount > 0.3 ? cur.sunC : moonNow);
        /* the season eases the daylight, never the moonlight, and fades with the sun */
        if (seasonC && cur.sunAmount > 0.3) handle.sunColour.lerp(seasonC, seasonBy * clamp(cur.light, 0, 1));
        const W2 = Wx.wind;
        handle.fogScale = lerp(1, W2.overcastFogScale, overcast) * lerp(1, W2.rainFogScale / W2.overcastFogScale, st.rain) *
          lerp(1, MI.fogScale, st.mist) * lerp(1, Wx.dust.fogScale, st.dust) * lerp(1, 0.75, st.snow) * lerp(1, 0.7, st.fire);
        handle.lightScale = lerp(1, seasonLight, clamp(cur.light, 0, 1)) * lerp(1, 0.78, overcast) * lerp(1, W2.rainLightScale / 0.78, st.rain) * lerp(1, 0.85, st.mist);
        handle.shake = st.shake * Wx.quake.shakeM;

        /* the ground under it all, outdoors only */
        groundU.value.set(ctx.inside ? 0 : st.frost, ctx.inside ? 0 : st.wet, ctx.inside ? 0 : st.parched, ctx.inside ? 0 : st.lying);

        for (const o of outside) if (ctx.inside) o.visible = false;
        if (!cam || ctx.inside) return handle;
        dome.position.copy(cam.position);
        const tone = hz.clone().lerp(white, 0.3).multiplyScalar(0.4 + 0.6 * cur.light);
        const groundAt = (x, z) => Math.max(ctx.ground ? ctx.ground(x, z) : 0, water.visible ? water.position.y : -Infinity);

        /* rain */
        const wet = st.rain > 0.02;
        rainGroup.visible = wet;
        curtainU.uColour.value.copy(tone);
        curtainU.uOpacity.value += (st.rain * CU.opacity - curtainU.uOpacity.value) * Math.min(1, dt * 2);
        curtainU.uTime.value = clock;
        curtain.visible = curtainU.uOpacity.value > 0.01;
        curtain.position.set(cam.position.x, cam.position.y + CU.heightM * 0.3, cam.position.z);
        if (wet) {
          streakU.uTime.value = clock; streakU.uAmount.value = st.rain;
          streakU.uCam.value.copy(cam.position); streakU.uSway.value.copy(drift).multiplyScalar(1 + st.gust);
          streakU.uColour.value.copy(tone); splashU.uColour.value.copy(tone);
          /* ripples where drops land, on whatever ground or water is there */
          const want = Math.floor(SP.count * st.rain);
          for (let i = 0; i < SP.count; i++) {
            spLife[i] += dt / SP.seconds;
            if (spLife[i] >= 1) {
              spLife[i] = i < want ? 0 : 1;
              if (i < want) {
                const a = spRand() * Math.PI * 2, d = Math.sqrt(spRand()) * SP.radiusM;
                const x = cam.position.x + Math.cos(a) * d, z = cam.position.z + Math.sin(a) * d;
                spPos[i * 3] = x; spPos[i * 3 + 1] = groundAt(x, z) + 0.04; spPos[i * 3 + 2] = z;
              }
            }
          }
          spg.attributes.aLife.needsUpdate = true; spg.attributes.position.needsUpdate = true;
        }

        /* snow, dust, ash */
        for (const [p, amount] of [[snowP, st.snow], [dustP, st.dust], [ashP, st.ash * st.fire]]) {
          p.pts.visible = amount > 0.02;
          if (!p.pts.visible) continue;
          p.u.uTime.value = clock; p.u.uAmount.value = amount; p.u.uCam.value.copy(cam.position); p.u.uWind.value.copy(drift);
          p.u.uColour.value.copy(p.base).multiplyScalar(0.35 + 0.65 * cur.light);
        }

        /* mist */
        const gy = ctx.ground ? ctx.ground(cam.position.x, cam.position.z) : cam.position.y - 1.7;
        for (const s of mists) {
          s.m.visible = st.mist > 0.02;
          if (!s.m.visible) continue;
          s.m.position.set(cam.position.x, gy + s.m.userData.h, cam.position.z);
          s.u.uCam.value.copy(cam.position); s.u.uTime.value = clock; s.u.uAmount.value = st.mist * MI.opacity;
          s.u.uColour.value.copy(mistC).multiplyScalar(0.25 + 0.75 * cur.light);
        }

        /* smoke */
        for (const p of plumes) {
          p.m.visible = st.fire > 0.02;
          if (!p.m.visible) continue;
          p.m.position.set(cam.position.x + Math.sin(p.a) * p.dist, gy - 2, cam.position.z + Math.cos(p.a) * p.dist);
          p.m.lookAt(cam.position.x, p.m.position.y, cam.position.z);
          p.u.uTime.value = clock; p.u.uAmount.value = st.fire; p.u.uLight.value = cur.light; p.u.uLean.value = 0.3 + windy * 0.8;
        }

        /* water */
        const floodY = lerp(floodBelow, floodTo, st.flood);
        water.visible = st.flood > 0.01;
        if (water.visible) {
          water.position.set(cam.position.x, floodY, cam.position.z);
          waterU.uSky.value.copy(hz); waterU.uCam.value.copy(cam.position); waterU.uSunDir.value.copy(handle.sunDir); waterU.uSunCol.value.copy(handle.sunColour).multiplyScalar(1 - overcast * 0.85); waterU.uTime.value = clock; waterU.uLight.value = cur.light; waterU.uRain.value = st.rain;
          if (ctx.fog) { waterU.uFogNear.value = ctx.fog.near; waterU.uFogFar.value = ctx.fog.far; }
        }
        return handle;
      },
    };
    return handle;
  }

  global.Sky = { create, weather, climateOf, floodLevel, weatherize, rng };
})(typeof window !== 'undefined' ? window : globalThis);
