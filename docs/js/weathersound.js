/**
 * The weather's sound, made in the page: rain, wind, thunder, fire, floodwater
 * and an earthquake's rumble, every one of them noise through filters - not one
 * is a recording. Numbers in data/components.json world.weather.sound.
 *
 * A browser will not play sound until the reader has pressed something, so the
 * sound starts on the first press and is silent until then.
 *
 *   const s = WeatherSound.create(spec);   // spec = components.json world.weather
 *   s.update(dt, sky, inside);              // every frame, after the sky's own update
 *   s.setOn(bool);
 */
(function (global) {
  'use strict';

  function create(spec, opt) {
    opt = opt || {};
    const S = spec.sound;
    let ctx = null, on = opt.on !== false, ready = false;
    let master, muffle, noise, rainHiss, rainBody, windG, windF, fireG, fireF, floodG, floodF, quakeG, quakeOsc;
    let pending = [];            // thunder waiting for its distance to cover
    let patterAcc = 0, crackAcc = 0;
    let kit = null;              // the page's sound system, when it has one
    const recorded = {};         // which beds are real recordings now (data/recordings.json)

    function loop(filterType, freq, q) {
      const src = ctx.createBufferSource(); src.buffer = noise; src.loop = true;
      src.loopStart = Math.random(); src.loopEnd = noise.duration;
      const f = ctx.createBiquadFilter(); f.type = filterType; f.frequency.value = freq; if (q) f.Q.value = q;
      const g = ctx.createGain(); g.gain.value = 0;
      src.connect(f); f.connect(g); g.connect(muffle);
      src.start(ctx.currentTime, Math.random() * noise.duration);
      return { f, g, src };
    }

    /**
     * A bed's noise swapped for the real thing: the recording looped (its file is
     * padded so the loop has no seam) into the same filter and the same gain, so
     * everything that rides the weather's numbers rides it unchanged.
     */
    function realBed(key, bed) {
      const R = kit && kit.recording && kit.recording(key);
      if (!R) return false;
      const src = ctx.createBufferSource(); src.buffer = R.buf; src.loop = true;
      const [a, b] = R.rec.loopS || [0, R.buf.duration];
      src.loopStart = a; src.loopEnd = b;
      src.connect(bed.f); src.start(ctx.currentTime, a + Math.random() * (b - a));
      try { bed.src.stop(); bed.src.disconnect(); } catch (e) { /* already gone */ }
      bed.src = src;
      recorded[key] = true;
      return true;
    }

    function start() {
      if (ctx) { if (ctx.state === 'suspended') ctx.resume(); return; }
      /* the page's one sound system (docs/js/soundkit.js), when it has one: its weather channel and its noise */
      kit = global.SoundKit && global.SoundKit.start();
      if (kit) { ctx = kit.ctx; noise = kit.noise; }
      else {
        const AC = global.AudioContext || global.webkitAudioContext;
        if (!AC) return;
        ctx = new AC();
        /* a few seconds of soft (pink-ish) noise, the stuff every sound here is cut from */
        const len = ctx.sampleRate * 4;
        noise = ctx.createBuffer(1, len, ctx.sampleRate);
        const d = noise.getChannelData(0);
        let b0 = 0, b1 = 0, b2 = 0;
        for (let i = 0; i < len; i++) {
          const w = Math.random() * 2 - 1;
          b0 = 0.99765 * b0 + w * 0.099; b1 = 0.963 * b1 + w * 0.2965; b2 = 0.57 * b2 + w * 1.0526;
          d[i] = (b0 + b1 + b2 + w * 0.1848) * 0.2;
        }
      }
      master = ctx.createGain(); master.gain.value = on ? S.volume : 0; master.connect(kit ? kit.bus('weather') : ctx.destination);
      muffle = ctx.createBiquadFilter(); muffle.type = 'lowpass'; muffle.frequency.value = 18000; muffle.connect(master);
      rainHiss = loop('highpass', 1400);
      rainBody = loop('lowpass', 900);
      const w = loop('lowpass', 400, 0.7); windG = w.g; windF = w.f;
      const fi = loop('lowpass', 220); fireG = fi.g; fireF = fi.f;
      const fl = loop('bandpass', 500, 0.6); floodG = fl.g; floodF = fl.f;
      /* the real weather, once it has loaded: until then, and wherever there is none, the noise plays */
      if (kit && kit.preload) kit.preload(['rain', 'wind', 'fire', 'flood', 'thunder']).then(() => {
        if (realBed('rain', rainHiss)) { rainHiss.f.type = 'allpass'; try { rainBody.src.stop(); } catch (e) { /* gone */ } }
        realBed('wind', w);
        if (realBed('fire', fi)) fireF.frequency.value = 14000;
        if (realBed('flood', fl)) { floodF.type = 'lowpass'; floodF.frequency.value = 14000; }
        recorded.thunder = kit.hasRecordings('thunder');
      });
      quakeG = ctx.createGain(); quakeG.gain.value = 0; quakeG.connect(muffle);
      quakeOsc = ctx.createOscillator(); quakeOsc.type = 'sine'; quakeOsc.frequency.value = 34; quakeOsc.connect(quakeG); quakeOsc.start();
      const qn = loop('lowpass', 90); quakeG._noise = qn.g;
      ready = true;
    }
    if (global.addEventListener) {
      const go = () => { if (on) start(); };
      global.addEventListener('pointerdown', go); global.addEventListener('keydown', go);
    }

    const to = (param, v, tc) => { param.setTargetAtTime(v, ctx.currentTime, tc || 0.4); };

    /** One short burst of noise: a raindrop on something near, or a crack in the fire. */
    function burst(freq, gain, dur, when) {
      const src = ctx.createBufferSource(); src.buffer = noise;
      const f = ctx.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = freq; f.Q.value = 3;
      const g = ctx.createGain(); const t = when || ctx.currentTime;
      g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(gain, t + 0.003); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
      src.connect(f); f.connect(g); g.connect(muffle);
      src.start(t, Math.random() * (noise.duration - 1)); src.stop(t + dur + 0.05);
    }

    /** Thunder: a crack if it is near, then a long low roll with swells in it. */
    function thunder(km) {
      const t = ctx.currentTime, near = Math.max(0, 1 - km / 4), power = S.thunder * (0.35 + 0.65 * Math.max(0.15, 1 - km / 10));
      const R = recorded.thunder && kit.recording('thunder');
      if (R) {
        /* a real roll, duller the further off it is */
        const src = ctx.createBufferSource(); src.buffer = R.buf; src.playbackRate.value = 0.92 + Math.random() * 0.16;
        const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 500 + near * 9000;
        const g = ctx.createGain(); g.gain.value = power * 1.2;
        src.connect(f); f.connect(g); g.connect(muffle); src.start(t);
        return;
      }
      const src = ctx.createBufferSource(); src.buffer = noise; src.loop = true;
      const f = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 160 + near * 900;
      f.frequency.setTargetAtTime(110 + near * 120, t + 0.3, 0.8);
      const g = ctx.createGain(); g.gain.value = 0;
      const len = 3.5 + Math.random() * 3 + km * 0.3;
      const curve = new Float32Array(64);
      for (let i = 0; i < 64; i++) {
        const x = i / 63, env = Math.pow(1 - x, 1.6) * (0.55 + 0.45 * Math.abs(Math.sin(x * (6 + Math.random() * 4) + Math.random())));
        curve[i] = env * power * (i === 0 ? 0 : 1);
      }
      g.gain.setValueCurveAtTime(curve, t + 0.02, len);
      src.connect(f); f.connect(g); g.connect(muffle);
      src.start(t, Math.random() * (noise.duration - 1)); src.stop(t + len + 0.2);
      if (near > 0.3) burst(1800, power * near * 0.8, 0.35, t);
    }

    return {
      on: () => on,
      setOn(v) { on = !!v; if (on) start(); if (ready) to(master.gain, on ? S.volume : 0, 0.2); },
      update(dt, sky, inside) {
        if (!ready || !sky || !sky.state) return;
        const st = sky.state, windy = Math.min(1.5, st.wind + st.gust);
        to(muffle.frequency, inside ? S.insideCutHz : 18000, 0.3);
        to(rainHiss.g.gain, (st.rain * S.rain * (recorded.rain ? 0.9 : 0.5) + st.snow * 0.02) * (inside ? 0.6 : 1));
        to(rainBody.g.gain, st.rain * S.rain * 0.7);
        to(windG.gain, S.wind * (0.15 + windy * 0.8) * (0.4 + 0.6 * Math.max(st.cover, st.dust, st.snow, 0.3)) * (inside ? 0.4 : 1), 0.6);
        to(windF.frequency, recorded.wind ? 1500 + windy * 6000 : 260 + windy * 700, 0.8);
        to(fireG.gain, st.fire * S.fire);
        if (!recorded.fire) to(fireF.frequency, 180 + st.fire * 120);
        to(floodG.gain, st.flood * S.flood * (0.7 + 0.3 * Math.sin(performance.now() / 2300)));
        to(quakeG.gain, sky.shake ? Math.min(1, sky.shake / spec.quake.shakeM) * S.quake : 0, 0.15);
        to(quakeG._noise.gain, sky.shake ? Math.min(1, sky.shake / spec.quake.shakeM) * S.quake * 0.9 : 0, 0.15);

        /* drops close by, and the fire's cracks */
        patterAcc += dt * st.rain * S.patterPerSecond * (recorded.rain ? 0 : 1);
        while (patterAcc > 1) { patterAcc -= Math.random() * 2; burst(2200 + Math.random() * 4500, 0.05 * S.rain * (0.3 + Math.random()), 0.04 + Math.random() * 0.05); }
        crackAcc += dt * st.fire * 6 * (recorded.fire ? 0 : 1);
        while (crackAcc > 1) { crackAcc -= Math.random() * 2; burst(700 + Math.random() * 2500, 0.12 * S.fire * Math.random(), 0.03 + Math.random() * 0.08); }

        /* thunder comes as long after the flash as the sound takes to cover the distance */
        for (const b of sky.bolts || []) pending.push({ at: b.km / 0.343, km: b.km });
        pending = pending.filter((p) => { p.at -= dt; if (p.at <= 0) { thunder(p.km); return false; } return true; });
      },
    };
  }

  global.WeatherSound = { create };
})(typeof window !== 'undefined' ? window : globalThis);
