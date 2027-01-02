/**
 * The 3D world's sound, apart from the weather: footsteps, coins, doors and the
 * bow; every animal the table counts and every head of livestock in a town on
 * view; the place itself - sea, gulls, rigging, the market's crowd, birds by
 * day, crickets and owls at night, bells; and the work going on in every
 * building. Which thing says what is data/sound.json; how each voice is made
 * is VOICES below, from oscillators, noise and filters - not one is a recording.
 *
 * Every sound out in the world is placed: it is quieter the further off it is,
 * loses its top with distance the way air takes it, and comes from the side it
 * is on. Inside a building the outside is muffled and your own sounds ring in
 * the room, for as long as Sabine's sum says a room that size rings.
 *
 *   const s = WorldSound.create();          // the page's (docs/js/soundkit.js)
 *   WorldSound.create({ kit, now })         // or any kit, e.g. an offline one a proof renders, with its own clock
 *   s.update(dt, scene)                     // every frame - see `update` below
 *   s.play('moo', { x, z })                 // one voice, at a point (or on you, with no point)
 *   s.coins(sum)                            // a purse poured: as many clinks as the sum is worth
 *   s.deed('work', { x, z })                // a move you made, in its own voice (sound.json deeds)
 *   s.phase('day'|'dusk'|'night')           // what the Actions clock says
 *   s.magic(Magic.plan(...), { x, z })      // a spell cast or a potion drunk, at its own size (docs/js/magic.js)
 *
 *   WorldSound.VOICES                       // id -> (X, o) => seconds; the sound board plays these
 *   WorldSound.render(ctx, id, o)           // one voice into any context (a proof renders offline)
 */
(function (global) {
  'use strict';

  const SPEC = () => (global.GameData && global.GameData.raw && global.GameData.raw.sound) || (global.GAME_DATA && global.GAME_DATA.sound);
  const rnd = (a, b) => a + Math.random() * (b - a);
  const pick = (list) => list[Math.floor(Math.random() * list.length)];
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

  /* ------------------------------------------------------------ the bench every voice is made on */

  /**
   * A maker: a context, the node a voice plays into, and when it starts. Each
   * helper makes a node and wires nothing, except `n` and `o` which also start
   * and stop their source.
   */
  function maker(K, out, t) {
    const c = K.ctx;
    const X = {
      c, K, out, t,
      at: (t2) => maker(K, out, t2),
      into: (node) => maker(K, node, t),
      g(v) { const g = c.createGain(); g.gain.value = v === undefined ? 1 : v; return g; },
      f(type, freq, Q) { const f = c.createBiquadFilter(); f.type = type; f.frequency.value = freq; if (Q !== undefined) f.Q.value = Q; return f; },
      /** An oscillator running from `at` for `dur`. */
      o(type, freq, at, dur) { const o = c.createOscillator(); o.type = type; o.frequency.value = freq; o.start(at); o.stop(at + dur + 0.05); return o; },
      /** Noise from `at` for `dur`, from a random place in the buffer. */
      n(at, dur, white) {
        const b = white ? K.white : K.noise, s = c.createBufferSource(); s.buffer = b; s.loop = true;
        s.start(at, Math.random() * (b.duration - 0.1)); s.stop(at + dur + 0.05); return s;
      },
      /** A gain shaped attack-hold-decay, exponential both ways, from silence back to silence. */
      env(p, at, a, peak, d, hold) {
        const pk = Math.max(1e-4, peak);
        p.setValueAtTime(1e-4, at); p.exponentialRampToValueAtTime(pk, at + Math.max(0.001, a));
        if (hold) p.setValueAtTime(pk, at + a + hold);
        p.exponentialRampToValueAtTime(1e-4, at + a + (hold || 0) + Math.max(0.005, d));
      },
      /** A parameter walked along a list of values over `dur`. */
      curve(p, at, dur, vals) { p.setValueCurveAtTime(Float32Array.from(vals), at, Math.max(0.01, dur)); },
      /** Wire a chain, last into out (or into `to`). Returns the first. */
      chain(...nodes) { for (let i = 0; i < nodes.length - 1; i++) nodes[i].connect(nodes[i + 1]); return nodes[0]; },
      /** A wobble on a parameter: an LFO of rate Hz and depth, from `at` for `dur`. */
      wobble(p, at, dur, rate, depth, type) { const l = X.o(type || 'sine', rate, at, dur), g = X.g(depth); l.connect(g); g.connect(p); l.__depth = g; return l; },
    };
    return X;
  }

  /** A short burst of filtered noise: a grain of grit, a drop, a click. */
  function grain(X, at, freq, Q, dur, gain, type, white) {
    const s = X.n(at, dur + 0.02, white), f = X.f(type || 'bandpass', freq, Q), g = X.g(0);
    X.env(g.gain, at, 0.002, gain, dur);
    X.chain(s, f, g, X.out);
  }
  /** A dropping sine: a thump, a plop, a knock. */
  function thump(X, at, f0, f1, dur, gain, type) {
    const o = X.o(type || 'sine', f0, at, dur), g = X.g(0);
    o.frequency.setValueAtTime(f0, at); o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), at + dur);
    X.env(g.gain, at, 0.003, gain, dur);
    X.chain(o, g, X.out);
  }
  /** Struck metal or bronze: untuned partials, each dying at its own rate. */
  function strike(X, at, f, ratios, gains, decays, gain) {
    ratios.forEach((r, i) => {
      const o = X.o('sine', f * r * rnd(0.995, 1.005), at, decays[i] + 0.1), g = X.g(0);
      X.env(g.gain, at, 0.002, gain * gains[i], decays[i]);
      X.chain(o, g, X.out);
    });
    grain(X, at, f * 2, 1, 0.01, gain * 0.4, 'highpass', true);
  }
  /** A voice through a mouth: a buzzing source through a set of formants. */
  function mouth(X, src, formants, dest) {
    /* a throat takes the fizz off the top: nothing an animal says carries much past 4 kHz */
    const throat = X.f('lowpass', 4200, 0.7); throat.connect(dest);
    for (const [fq, Q, gv] of formants) { const f = X.f('bandpass', fq, Q), g = X.g(gv); src.connect(f); f.connect(g); g.connect(throat); }
  }
  /** Wood rubbing on wood: stick-slip pulses through a resonance - a hinge, a hull, a trunk going. */
  function creak(X, at, dur, rates, res, gain) {
    const o = X.o('sawtooth', rates[0], at, dur), g = X.g(0);
    X.curve(o.frequency, at, dur, rates);
    X.env(g.gain, at, 0.05, gain, Math.max(0.05, dur * 0.3), dur * 0.6);
    const f1 = X.f('bandpass', res, 14), f2 = X.f('bandpass', res * 2.1, 10), g2 = X.g(0.5);
    o.connect(f1); o.connect(f2); f1.connect(g); f2.connect(g2); g2.connect(g); g.connect(X.out);
  }

  /** A saturator: soft-clips what passes through it, so a low swell gets the grit of something huge rather than a clean hum. */
  function drive(X, k) {
    const w = X.c.createWaveShaper(), n = 1024, c = new Float32Array(n), t = Math.tanh(k);
    for (let i = 0; i < n; i++) c[i] = Math.tanh(k * (i * 2 / n - 1)) / t;
    w.curve = c; w.oversample = '2x';
    return w;
  }
  /** The weight under a spell: a sub-bass drop and a blast of driven low noise, heavier and longer the bigger it is (s 0-1). */
  function blast(X, at, s, p, gain) {
    const v = gain === undefined ? 1 : gain, d = 0.8 + 1.6 * s, dr = drive(X, 2 + 5 * s), out = X.g(0.6 * v);
    const o = X.o('sine', 95 * p, at, d), og = X.g(0);
    o.frequency.setValueAtTime(95 * p, at); o.frequency.exponentialRampToValueAtTime(30 * p, at + d * 0.9);
    X.env(og.gain, at, 0.015, 0.45 + 0.45 * s, d);
    const n = X.n(at, d * 0.8, false), nf = X.f('lowpass', 200 + 500 * s, 0.9), ng = X.g(0);
    X.env(ng.gain, at, 0.02, 0.3 + 0.5 * s, d * 0.7);
    X.chain(o, og, dr); X.chain(n, nf, ng, dr); X.chain(dr, out, X.out);
    return d;
  }
  /** A made voice's own ceiling: everything it makes passes a soft clip and comes out no louder than `top`, so a
   * spell can hit as hard as it likes without the first instant slipping past the mixer's limiter. */
  function ceiling(X, top) { const d = drive(X, 1.4), g = X.g(top); X.chain(d, g, X.out); return X.into(d); }
  /** When the beats of a stride fall, over its `dur`: a canter's three come close together, then the suspension. */
  const beatsOf = (n, dur) => Array.from({ length: n }, (_, i) => (n === 3 ? [0, 0.18, 0.36][i] * dur * 1.3 : (i / n) * dur) + rnd(-0.01, 0.01));

  /* ------------------------------------------------------------ the voices: id -> (X, o) => seconds */

  const VOICES = {
    /* ---- you */
    coin(X, o) {
      const f = rnd(2600, 4200) * (o.pitch || 1), v = o.vel || 1;
      strike(X, X.t, f, [1, 1.48, 2.03, 2.71, 3.6], [1, 0.6, 0.5, 0.35, 0.2], [0.25, 0.18, 0.12, 0.09, 0.06].map((d) => d * rnd(0.7, 1.3)), 0.22 * v);
      return 0.35;
    },
    coins(X, o) {
      const n = Math.max(1, Math.round(o.n || 5));
      grain(X, X.t, 380, 0.7, 0.12, 0.35, 'lowpass');
      let at = X.t + 0.05;
      for (let i = 0; i < n; i++) {
        VOICES.coin(X.at(at), { vel: rnd(0.55, 1) * (1 - 0.35 * (i / n)), pitch: rnd(0.85, 1.15) });
        if (Math.random() < 0.3) VOICES.coin(X.at(at + rnd(0.01, 0.025)), { vel: 0.4 });
        at += rnd(0.03, 0.1) * (1 - 0.4 * (i / n));
      }
      return at - X.t + 0.4;
    },
    door(X) {
      const d = rnd(0.7, 1.0), r0 = rnd(14, 22);
      creak(X, X.t, d, [r0, r0 * 2.2, r0 * 3, r0 * 2.4, r0 * 1.3], rnd(600, 850), 0.25);
      grain(X, X.t + d + 0.05, 2600, 4, 0.03, 0.3);
      thump(X, X.t + d + 0.06, 120, 70, 0.14, 0.4);
      return d + 0.3;
    },
    bowshot(X) {
      const t = X.t, o = X.o('triangle', 210, t, 0.3), g = X.g(0);
      o.frequency.setValueAtTime(220, t); o.frequency.exponentialRampToValueAtTime(140, t + 0.25);
      X.env(g.gain, t, 0.002, 0.5, 0.25); X.chain(o, g, X.out);
      const s = X.n(t, 0.3, true), f = X.f('bandpass', 4000, 1.5), g2 = X.g(0);
      f.frequency.setValueAtTime(4000, t); f.frequency.exponentialRampToValueAtTime(800, t + 0.28);
      X.env(g2.gain, t + 0.01, 0.02, 0.2, 0.25); X.chain(s, f, g2, X.out);
      return 0.4;
    },
    rope(X) {
      /* a loop whirled overhead (a rising, throbbing swish), then let fly and drawn taut */
      const t = X.t, turns = 5, len = 0.9;
      for (let i = 0; i < turns; i++) {
        const at = t + (i / turns) * len, k = 0.5 + 0.5 * (i / turns);
        const s = X.n(at, 0.16, true), f = X.f('bandpass', 1200 + i * 350, 1.2), g = X.g(0);
        f.frequency.setValueAtTime(900 + i * 300, at); f.frequency.exponentialRampToValueAtTime(2400 + i * 300, at + 0.14);
        X.env(g.gain, at, 0.05, 0.55 * k, 0.12); X.chain(s, f, g, X.out);
      }
      grain(X, t + len, 3200, 2, 0.05, 0.5);
      creak(X, t + len + 0.05, 0.35, [60, 80, 70], 900, 0.08);
      return len + 0.45;
    },
    thud(X) { thump(X, X.t, 95, 45, 0.3, 0.7); grain(X, X.t, 260, 0.8, 0.2, 0.45, 'lowpass'); return 0.4; },
    hooves(X) {
      let at = X.t; const n = 12;
      for (let i = 0; i < n; i++) {
        const fade = 1 - i / (n + 2);
        grain(X, at, rnd(1500, 2200), 3, 0.04, 0.45 * fade); thump(X, at, 320, 180, 0.05, 0.35 * fade);
        at += i % 2 ? 0.2 : 0.3;
      }
      creak(X, X.t + 0.2, at - X.t - 0.2, [9, 12, 8, 11, 7], 420, 0.08);
      return at - X.t + 0.2;
    },
    rustle(X) { for (let i = 0; i < 9; i++) grain(X, X.t + rnd(0, 0.6), rnd(1800, 4200), 0.8, rnd(0.04, 0.12), rnd(0.15, 0.35), 'bandpass', true); return 0.8; },
    treefall(X) {
      creak(X, X.t, 1.3, [30, 22, 14, 9, 6], 380, 0.3);
      const c = X.t + 1.35, s = X.n(c, 1.4), f = X.f('lowpass', 2200, 0.5), g = X.g(0);
      f.frequency.setValueAtTime(2200, c); f.frequency.exponentialRampToValueAtTime(300, c + 1.3);
      X.env(g.gain, c, 0.01, 0.55, 1.2); X.chain(s, f, g, X.out);
      thump(X, c + 0.05, 70, 35, 0.6, 0.6);
      for (let i = 0; i < 14; i++) grain(X, c + rnd(0, 0.9), rnd(2000, 5000), 2, 0.03, rnd(0.1, 0.3), 'bandpass', true);
      return 2.9;
    },

    /* ---- footsteps */
    'step-grass'(X, o) { const v = o.vel || 1; grain(X, X.t, rnd(2200, 3000), 0.7, 0.12, 0.22 * v, 'bandpass', true); grain(X, X.t + 0.03, 500, 0.8, 0.08, 0.18 * v, 'lowpass'); return 0.2; },
    'step-dry'(X, o) { const v = o.vel || 1; for (let i = 0; i < 8; i++) grain(X, X.t + rnd(0, 0.1), rnd(3000, 6500), 2, 0.012, rnd(0.08, 0.22) * v, 'bandpass', true); grain(X, X.t, 450, 0.8, 0.07, 0.15 * v, 'lowpass'); return 0.2; },
    'step-leaves'(X, o) {
      const v = o.vel || 1; grain(X, X.t, rnd(1700, 2400), 0.6, 0.16, 0.22 * v, 'bandpass', true);
      if (Math.random() < 0.15) grain(X, X.t + 0.04, rnd(3000, 4200), 8, 0.02, 0.45 * v);
      grain(X, X.t, 420, 0.8, 0.07, 0.14 * v, 'lowpass'); return 0.25;
    },
    'step-sand'(X, o) { const v = o.vel || 1; grain(X, X.t, 1100, 0.6, 0.15, 0.24 * v); for (let i = 0; i < 5; i++) grain(X, X.t + rnd(0, 0.1), rnd(700, 1500), 3, 0.02, 0.12 * v); return 0.22; },
    'step-gravel'(X, o) { const v = o.vel || 1; for (let i = 0; i < 11; i++) grain(X, X.t + rnd(0, 0.09), rnd(1800, 5200), 3, 0.015, rnd(0.08, 0.25) * v, 'bandpass', true); grain(X, X.t, 380, 0.8, 0.06, 0.2 * v, 'lowpass'); return 0.2; },
    'step-snow'(X, o) { const v = o.vel || 1; for (let i = 0; i < 16; i++) grain(X, X.t + rnd(0, 0.15), rnd(700, 1700), 3, 0.018, rnd(0.15, 0.35) * v); grain(X, X.t, 300, 0.8, 0.08, 0.15 * v, 'lowpass'); return 0.25; },
    'step-mud'(X, o) {
      const v = o.vel || 1, s = X.n(X.t, 0.25), f = X.f('bandpass', 300, 3), g = X.g(0);
      f.frequency.setValueAtTime(300, X.t); f.frequency.exponentialRampToValueAtTime(900, X.t + 0.18);
      X.env(g.gain, X.t, 0.02, 0.35 * v, 0.18); X.chain(s, f, g, X.out);
      thump(X, X.t + 0.12, 200, 420, 0.06, 0.15 * v); return 0.3;
    },
    'step-splash'(X, o) {
      const v = o.vel || 1, s = X.n(X.t, 0.35, true), f = X.f('bandpass', 1400, 1), g = X.g(0);
      f.frequency.setValueAtTime(1400, X.t); f.frequency.exponentialRampToValueAtTime(450, X.t + 0.3);
      X.env(g.gain, X.t, 0.005, 0.35 * v, 0.28); X.chain(s, f, g, X.out);
      for (let i = 0; i < 4; i++) thump(X, X.t + rnd(0.08, 0.3), rnd(700, 1400), rnd(1600, 2600), 0.03, 0.08 * v);
      return 0.4;
    },
    'step-boards'(X, o) {
      const v = o.vel || 1; thump(X, X.t, 150, 90, 0.1, 0.4 * v); grain(X, X.t, 420, 2, 0.08, 0.2 * v);
      if (Math.random() < 0.08) creak(X, X.t + 0.05, 0.35, [40, 70, 55, 30, 20], 700, 0.08 * v);
      return 0.4;
    },

    /* ---- animals */
    moo(X, o) {
      const p = o.pitch || 1, d = rnd(1.3, 2.0), t = X.t, f0 = rnd(92, 118) * p;
      const src = X.o('sawtooth', f0, t, d), mouthF = X.f('lowpass', 300, 2), g = X.g(0);
      X.curve(src.frequency, t, d, [f0 * 0.95, f0 * 1.15, f0 * 1.2, f0 * 1.1, f0 * 0.82]);
      X.wobble(src.frequency, t, d, 5, 2);
      X.curve(mouthF.frequency, t, d, [280, 850, 1100, 800, 320]);
      src.connect(mouthF);
      mouth(X, mouthF, [[300, 5, 1], [750, 6, 0.7], [1200, 7, 0.3]], g);
      X.env(g.gain, t, 0.15, 0.9, 0.35, d - 0.5); g.connect(X.out);
      grain(X, t, 600, 0.6, d * 0.8, 0.03, 'lowpass');
      return d + 0.2;
    },
    bleat(X, o) {
      const p = o.pitch || 1, d = rnd(0.6, 0.95), t = X.t, f0 = rnd(300, 380) * p;
      const src = X.o('sawtooth', f0, t, d), g = X.g(0), am = X.g(0.7);
      X.curve(src.frequency, t, d, [f0 * 1.05, f0, f0 * 0.97, f0 * 0.9]);
      X.wobble(src.frequency, t, d, rnd(7, 9), f0 * 0.05);
      X.wobble(am.gain, t, d, rnd(7, 9), 0.3);
      mouth(X, src, [[800, 4, 1], [1800, 6, 0.6], [2600, 6, 0.3]], am);
      am.connect(g); X.env(g.gain, t, 0.04, 0.6, 0.2, d - 0.25); g.connect(X.out);
      return d + 0.1;
    },
    cluck(X, o) {
      const p = o.pitch || 1; let at = X.t; const n = Math.floor(rnd(3, 7));
      for (let i = 0; i < n; i++) {
        const s = X.o('square', 380 * p, at, 0.07), f = X.f('bandpass', 1100, 3), g = X.g(0);
        s.frequency.setValueAtTime(400 * p, at); s.frequency.exponentialRampToValueAtTime(290 * p, at + 0.06);
        X.env(g.gain, at, 0.004, 0.25, 0.06); X.chain(s, f, g, X.out);
        at += rnd(0.12, 0.25);
      }
      if (Math.random() < 0.3) {
        const s = X.o('sawtooth', 480 * p, at, 0.3), g = X.g(0);
        X.curve(s.frequency, at, 0.28, [480 * p, 720 * p, 650 * p]);
        mouth(X, s, [[1200, 5, 1], [2400, 6, 0.4]], g); X.env(g.gain, at, 0.01, 0.4, 0.15, 0.1); g.connect(X.out);
        at += 0.3;
      }
      return at - X.t + 0.1;
    },
    crow(X, o) {
      const p = o.pitch || 1; let at = X.t;
      for (const [f0, f1, d] of [[480, 560, 0.16], [700, 720, 0.14], [640, 660, 0.14], [820, 480, 0.75]]) {
        const s = X.o('sawtooth', f0 * p, at, d), g = X.g(0);
        s.frequency.setValueAtTime(f0 * p, at); s.frequency.linearRampToValueAtTime(f1 * p, at + d);
        if (d > 0.5) X.wobble(s.frequency, at, d, 9, 14);
        mouth(X, s, [[1000, 4, 1], [2200, 6, 0.5]], g);
        X.env(g.gain, at, 0.02, 0.5, d > 0.5 ? 0.3 : 0.04, d - (d > 0.5 ? 0.32 : 0.06)); g.connect(X.out);
        at += d + 0.04;
      }
      return at - X.t;
    },
    neigh(X, o) {
      const p = o.pitch || 1, t = X.t, d = rnd(1.2, 1.6);
      const s = X.o('sawtooth', 900 * p, t, d), g = X.g(0);
      s.frequency.setValueAtTime(950 * p, t); s.frequency.exponentialRampToValueAtTime(420 * p, t + d);
      const l = X.wobble(s.frequency, t, d, 14, 60); l.frequency.setValueAtTime(16, t); l.frequency.linearRampToValueAtTime(6, t + d);
      mouth(X, s, [[900, 4, 1], [2400, 6, 0.5]], g);
      X.env(g.gain, t, 0.05, 0.4, 0.3, d - 0.35); g.connect(X.out);
      grain(X, t + d + 0.1, 600, 1, 0.25, 0.35, 'bandpass');
      return d + 0.4;
    },
    /* a donkey: a whistled breath in (high, thin) and a honk out (low, rasping), three or four times */
    bray(X, o) {
      const p = o.pitch || 1; let at = X.t; const n = Math.floor(rnd(3, 5));
      for (let i = 0; i < n; i++) {
        const di = rnd(0.28, 0.36), hi = X.o('sawtooth', 820 * p, at, di), gi = X.g(0);
        hi.frequency.setValueAtTime(700 * p, at); hi.frequency.linearRampToValueAtTime(900 * p, at + di);
        mouth(X, hi, [[1400 * p, 6, 1], [2600 * p, 8, 0.4]], gi);
        X.env(gi.gain, at, 0.04, 0.22, 0.08, di - 0.12); gi.connect(X.out);
        at += di + 0.03;
        const dx = rnd(0.42, 0.55), lo = X.o('sawtooth', 260 * p, at, dx), am = X.g(0.6), gx = X.g(0);
        lo.frequency.setValueAtTime(300 * p, at); lo.frequency.exponentialRampToValueAtTime(210 * p, at + dx);
        X.wobble(am.gain, at, dx, 38, 0.4, 'square');
        mouth(X, lo, [[650 * p, 4, 1], [1300 * p, 5, 0.6]], am); am.connect(gx);
        X.env(gx.gain, at, 0.02, 0.5, 0.12, dx - 0.14); gx.connect(X.out);
        at += dx + 0.05;
      }
      return at - X.t;
    },
    grunt(X, o) {
      const p = o.pitch || 1; let at = X.t; const n = Math.floor(rnd(2, 6));
      for (let i = 0; i < n; i++) {
        const d = rnd(0.12, 0.22), s = X.o('sawtooth', rnd(75, 95) * p, at, d), f = X.f('lowpass', 520, 3), am = X.g(0.6), g = X.g(0);
        X.wobble(am.gain, at, d, 32, 0.4, 'square');
        X.env(g.gain, at, 0.01, 0.6, d * 0.6, d * 0.3); X.chain(s, f, am, g, X.out);
        grain(X, at, 300, 0.8, d, 0.12, 'lowpass');
        at += d + rnd(0.05, 0.2);
      }
      return at - X.t + 0.1;
    },
    bark(X, o) {
      const p = o.pitch || 1; let at = X.t; const n = o.n || Math.floor(rnd(1, 4));
      for (let i = 0; i < n; i++) {
        const s = X.o('sawtooth', 480 * p, at, 0.11), g = X.g(0);
        s.frequency.setValueAtTime(500 * p, at); s.frequency.exponentialRampToValueAtTime(320 * p, at + 0.1);
        mouth(X, s, [[700 * p, 3, 1], [1500 * p, 4, 0.6]], g);
        X.env(g.gain, at, 0.005, 0.55, 0.09); g.connect(X.out);
        grain(X, at, 1200 * p, 1, 0.09, 0.22, 'bandpass', true);
        at += rnd(0.35, 0.6);
      }
      return at - X.t;
    },
    /** The brass bird (P-131): a phrase on a little wound whistle, every note started by a tooth letting go, and the spring ticking under it. */
    clockbird(X, o) {
      const p = o.pitch || 1, tune = [[0, 2093, 0.16], [0.24, 2637, 0.12], [0.42, 3136, 0.3], [0.86, 2637, 0.1], [1.0, 2794, 0.1], [1.14, 2637, 0.1], [1.28, 2349, 0.34], [1.8, 3136, 0.09], [1.93, 3136, 0.09], [2.06, 3520, 0.42]], d = 2.7;
      for (const [at, f, dur] of tune) {
        const t = X.t + at, s = X.o('sine', f * p, t, dur + 0.1), h = X.o('triangle', f * 2.01 * p, t, dur + 0.1), g = X.g(0), g2 = X.g(0.08);
        s.frequency.setValueAtTime(f * p * 0.94, t); s.frequency.exponentialRampToValueAtTime(f * p, t + 0.03);
        X.wobble(s.frequency, t, dur, 22, f * 0.008);
        s.connect(g); h.connect(g2); g2.connect(g); X.env(g.gain, t, 0.012, 0.3, 0.07, dur * 0.7); g.connect(X.out);
        grain(X, t, 5200, 4, 0.012, 0.12, 'bandpass', true);
      }
      for (let k = 0; k < 17; k++) grain(X, X.t + k * 0.155, 6800, 6, 0.008, 0.05, 'bandpass', true);
      return d;
    },
    /** One tick of a small clock. */
    clocktick(X, o) { const p = o.pitch || 1; grain(X, X.t, 3100 * p, 9, 0.02, 0.4, 'bandpass', true); thump(X, X.t, 900 * p, 500 * p, 0.03, 0.06); return 0.08; },
    /** Gears turning: teeth letting go one after another, slowing as they stop. */
    cogs(X, o) {
      const d = o.dur || 1.1, n = Math.round(d * 15); let at = 0;
      for (let k = 0; k < n && at < d; k++) { grain(X, X.t + at, rnd(1500, 1900), 7, 0.025, 0.3, 'bandpass', true); thump(X, X.t + at, 320, 210, 0.04, 0.07); at += 0.05 + 0.05 * (k / n); }
      return d + 0.1;
    },
    roar(X, o) {
      const p = o.pitch || 1, t = X.t, d = rnd(1.5, 2.3) * (p < 1 ? 0.7 : 1), f0 = 120 * p;
      const s = X.o('sawtooth', f0, t, d), am = X.g(0.6), g = X.g(0);
      X.curve(s.frequency, t, d, [f0, f0 * 1.35, f0 * 1.2, f0 * 0.75]);
      X.wobble(am.gain, t, d, 28, 0.4);
      mouth(X, s, [[350, 4, 1], [900, 5, 0.5]], am);
      am.connect(g); X.env(g.gain, t, 0.2, 0.8, 0.4, d - 0.6); g.connect(X.out);
      grain(X, t, 500, 1, d, 0.08, 'bandpass');
      return d + 0.2;
    },
    howl(X, o) {
      const p = o.pitch || 1, t = X.t, d = rnd(2.5, 3.5), f0 = 380 * p;
      const s = X.o('triangle', f0, t, d), s2 = X.o('sine', f0 * 2, t, d), h = X.g(0.15), f = X.f('lowpass', 1600), g = X.g(0);
      X.curve(s.frequency, t, d, [f0, f0 * 1.6, f0 * 1.62, f0 * 1.4, f0 * 1.0]);
      X.curve(s2.frequency, t, d, [f0 * 2, f0 * 3.2, f0 * 3.24, f0 * 2.8, f0 * 2]);
      X.wobble(s.frequency, t, d, 5, 6);
      s2.connect(h); h.connect(f); s.connect(f);
      X.env(g.gain, t, 0.35, 0.45, 0.6, d - 0.9); X.chain(f, g, X.out);
      return d + 0.2;
    },
    yip(X, o) {
      const p = o.pitch || 1; let at = X.t; const n = Math.floor(rnd(5, 9));
      for (let i = 0; i < n; i++) {
        const f0 = rnd(900, 1300) * p, s = X.o('triangle', f0, at, 0.15), g = X.g(0);
        X.curve(s.frequency, at, 0.13, [f0 * 0.8, f0 * 1.2, f0 * 0.9]);
        X.env(g.gain, at, 0.01, 0.3, 0.1); X.chain(s, g, X.out);
        at += rnd(0.13, 0.2);
      }
      return at - X.t + 0.1;
    },
    growl(X, o) {
      const p = o.pitch || 1, t = X.t, d = rnd(1.2, 1.8);
      const s = X.o('sawtooth', 58 * p, t, d), f = X.f('lowpass', 420, 2), am = X.g(0.5), g = X.g(0);
      X.wobble(am.gain, t, d, 23, 0.45, 'square');
      X.env(g.gain, t, 0.2, 0.8, 0.4, d - 0.6); X.chain(s, f, am, g, X.out);
      grain(X, t, 250, 2, d, 0.2, 'bandpass');
      return d + 0.2;
    },
    yowl(X, o) {
      const p = o.pitch || 1, t = X.t, d = rnd(0.9, 1.3), f0 = 450 * p;
      const s = X.o('sawtooth', f0, t, d), lp = X.f('lowpass', 500, 4), g = X.g(0);
      X.curve(s.frequency, t, d, [f0, f0 * 1.7, f0 * 1.5, f0 * 0.9]);
      X.curve(lp.frequency, t, d, [500, 1900, 1500, 600]);
      X.wobble(s.frequency, t, d, 6, 15);
      X.env(g.gain, t, 0.08, 0.35, 0.25, d - 0.35); X.chain(s, lp, g, X.out);
      return d + 0.1;
    },
    chitter(X, o) {
      const p = o.pitch || 1; let at = X.t; const n = Math.floor(rnd(6, 13));
      for (let i = 0; i < n; i++) {
        const f0 = rnd(1800, 2800) * p, s = X.o('sine', f0, at, 0.05), g = X.g(0);
        s.frequency.setValueAtTime(f0, at); s.frequency.exponentialRampToValueAtTime(f0 * rnd(0.7, 1.3), at + 0.04);
        X.env(g.gain, at, 0.003, 0.2, 0.04); X.chain(s, g, X.out);
        at += rnd(0.05, 0.09);
      }
      return at - X.t + 0.05;
    },
    whistle(X, o) {
      const p = o.pitch || 1; let at = X.t;
      for (let i = 0, n = Math.random() < 0.5 ? 1 : 2; i < n; i++) {
        const s = X.o('sine', 2800 * p, at, 0.2), g = X.g(0);
        s.frequency.setValueAtTime(2900 * p, at); s.frequency.exponentialRampToValueAtTime(2500 * p, at + 0.18);
        X.env(g.gain, at, 0.01, 0.3, 0.16); X.chain(s, g, X.out);
        at += 0.35;
      }
      return at - X.t;
    },
    partridge(X, o) {
      const p = o.pitch || 1; let at = X.t; const n = Math.floor(rnd(4, 7));
      for (let i = 0; i < n; i++) {
        const last = i === n - 1, d = last ? 0.16 : 0.05, s = X.o('square', 900 * p, at, d), f = X.f('bandpass', 1300, 4), g = X.g(0);
        s.frequency.setValueAtTime(950 * p, at); s.frequency.exponentialRampToValueAtTime((last ? 650 : 760) * p, at + d);
        X.env(g.gain, at, 0.004, 0.3, d); X.chain(s, f, g, X.out);
        at += last ? 0.2 : rnd(0.14, 0.18);
      }
      return at - X.t;
    },
    quack(X, o) {
      const p = o.pitch || 1; let at = X.t; const n = Math.floor(rnd(3, 6));
      for (let i = 0; i < n; i++) {
        const k = 1 - i * 0.06, s = X.o('sawtooth', 260 * p * k, at, 0.15), am = X.g(0.6), g = X.g(0);
        s.frequency.setValueAtTime(270 * p * k, at); s.frequency.exponentialRampToValueAtTime(215 * p * k, at + 0.14);
        X.wobble(am.gain, at, 0.15, 45, 0.4, 'square');
        mouth(X, s, [[1100, 8, 1], [2400, 6, 0.5]], am); am.connect(g);
        X.env(g.gain, at, 0.01, 0.5, 0.1, 0.03); g.connect(X.out);
        at += 0.22;
      }
      return at - X.t;
    },
    honk(X, o) {
      const p = o.pitch || 1; let at = X.t; const n = Math.floor(rnd(2, 4));
      for (let i = 0; i < n; i++) {
        const s = X.o('sawtooth', 470 * p, at, 0.22), g = X.g(0);
        s.frequency.setValueAtTime(440 * p, at); s.frequency.linearRampToValueAtTime(500 * p, at + 0.08); s.frequency.linearRampToValueAtTime(430 * p, at + 0.2);
        mouth(X, s, [[1300, 6, 1], [2600, 5, 0.4]], g);
        X.env(g.gain, at, 0.02, 0.4, 0.08, 0.1); g.connect(X.out);
        at += rnd(0.3, 0.45);
      }
      return at - X.t;
    },
    clatter(X) {
      const d = rnd(1.2, 2), t = X.t; let at = t;
      while (at < t + d) { grain(X, at, rnd(2000, 2400), 6, 0.018, 1.4); const k = (at - t) / d; at += 0.05 + 0.04 * Math.abs(k - 0.5) * 2; }
      return d + 0.1;
    },
    flush(X) {
      for (let b = 0, n = Math.floor(rnd(2, 5)); b < n; b++) {
        const at = X.t + rnd(0, 0.25), d = rnd(0.7, 1.1), s = X.n(at, d), f = X.f('bandpass', rnd(900, 1500), 0.8), am = X.g(0.5), g = X.g(0);
        X.wobble(am.gain, at, d, rnd(17, 23), 0.5, 'square');
        X.env(g.gain, at, 0.01, 0.45, d * 0.8, d * 0.1); X.chain(s, f, am, g, X.out);
      }
      return 1.4;
    },
    scurry(X) {
      let at = X.t; const n = Math.floor(rnd(6, 11));
      for (let i = 0; i < n; i++) { const k = 1 - i / n; thump(X, at, 120, 70, 0.07, 0.45 * k); grain(X, at, 600, 0.8, 0.05, 0.2 * k, 'lowpass'); at += rnd(0.09, 0.15); }
      VOICES.rustle(X);
      return at - X.t + 0.3;
    },

    /* ---- the place */
    waves(X) {
      const t = X.t, d = rnd(5, 7), s = X.n(t, d), f = X.f('lowpass', 500, 0.7), g = X.g(0);
      X.curve(f.frequency, t, d, [400, 700, 1100, 800, 450]);
      X.env(g.gain, t, d * 0.4, 0.5, d * 0.55); X.chain(s, f, g, X.out);
      const c = t + d * 0.38, s2 = X.n(c, 2.5, true), h = X.f('highpass', 2500), g2 = X.g(0);
      X.env(g2.gain, c, 0.15, 0.12, 2); X.chain(s2, h, g2, X.out);
      return d;
    },
    lapping(X) {
      const d = 2.5;
      for (let i = 0, n = Math.floor(rnd(6, 12)); i < n; i++) {
        const at = X.t + rnd(0, d - 0.2);
        grain(X, at, rnd(300, 900), 3, rnd(0.08, 0.2), rnd(0.25, 0.5));
        if (Math.random() < 0.5) thump(X, at + 0.02, rnd(280, 400), rnd(500, 700), 0.05, 0.08);
      }
      return d;
    },
    gull(X, o) {
      const p = o.pitch || 1; let at = X.t; const n = Math.floor(rnd(2, 5));
      for (let i = 0; i < n; i++) {
        const d = rnd(0.25, 0.4), s = X.o('sawtooth', 1500 * p, at, d), g = X.g(0);
        s.frequency.setValueAtTime(1450 * p, at); s.frequency.linearRampToValueAtTime(1650 * p, at + 0.05); s.frequency.exponentialRampToValueAtTime(900 * p, at + d);
        X.wobble(s.frequency, at, d, 25, 20);
        mouth(X, s, [[1800, 3, 1], [2900, 5, 0.4]], g);
        X.env(g.gain, at, 0.02, 0.22, d * 0.5, d * 0.4); g.connect(X.out);
        at += d + rnd(0.1, 0.25);
      }
      return at - X.t;
    },
    /* ---- the boats (data/sound.json vessels) */
    oars(X) {
      /* a galley under way: the stroke drum, then every blade in together - a swash and the looms knocking the thole pins */
      let at = X.t; const n = Math.floor(rnd(3, 5)), beat = rnd(1.5, 1.9);
      for (let i = 0; i < n; i++) {
        thump(X, at, 110, 55, 0.22, 0.55);
        const s = X.n(at + 0.18, 0.7), f = X.f('bandpass', 700, 0.8), g = X.g(0);
        X.curve(f.frequency, at + 0.18, 0.7, [1400, 900, 500, 350]);
        X.env(g.gain, at + 0.18, 0.08, 0.35, 0.55); X.chain(s, f, g, X.out);
        for (let k = 0; k < 4; k++) grain(X, at + 0.14 + rnd(0, 0.06), rnd(900, 1400), 6, 0.03, 0.12);
        at += beat;
      }
      return at - X.t;
    },
    net(X) {
      /* a net hauled over the gunwale: wet rope on wood, the drip, and the catch slapping in the bottom boards */
      let at = X.t; const n = Math.floor(rnd(4, 7));
      for (let i = 0; i < n; i++) {
        const d = rnd(0.35, 0.6), s = X.n(at, d), f = X.f('bandpass', rnd(500, 800), 1.2), g = X.g(0);
        X.env(g.gain, at, 0.05, 0.25, d * 0.8); X.chain(s, f, g, X.out);
        for (let k = 0, m = Math.floor(rnd(2, 5)); k < m; k++) grain(X, at + rnd(0.1, d), rnd(1800, 3200), 4, 0.03, 0.08);
        at += d + rnd(0.15, 0.35);
      }
      for (let k = 0, m = Math.floor(rnd(3, 7)); k < m; k++) thump(X, at + k * rnd(0.08, 0.2), rnd(220, 320), 140, 0.06, 0.3);
      return at - X.t + 0.8;
    },
    vent(X) {
      /* a submarine blowing its tanks to surface, or venting them to dive: a long roar of air through water, bubbling out */
      const t = X.t, d = rnd(2.4, 3.4), s = X.n(t, d), f = X.f('lowpass', 900, 0.9), g = X.g(0);
      X.curve(f.frequency, t, d, [300, 1100, 800, 500, 260]);
      X.env(g.gain, t, 0.25, 0.5, d * 0.7, d * 0.2); X.chain(s, f, g, X.out);
      for (let k = 0, m = Math.floor(rnd(10, 18)); k < m; k++) thump(X, t + d * 0.4 + rnd(0, d * 0.7), rnd(500, 1100), rnd(250, 400), 0.04, 0.12);
      const hull = X.o('sine', 46, t + 0.3, d), hg = X.g(0); X.env(hg.gain, t + 0.3, 0.6, 0.12, d * 0.6); X.chain(hull, hg, X.out);
      return d + 0.6;
    },
    rigging(X) {
      let at = X.t;
      for (let i = 0, n = Math.floor(rnd(2, 4)); i < n; i++) {
        const d = rnd(0.6, 1.2), r = rnd(22, 40);
        creak(X, at, d, [r, r * 1.6, r * 1.9, r * 1.2, r * 0.8], rnd(450, 900), 0.12);
        at += d + rnd(0.2, 0.8);
      }
      const th = X.o('sine', 68, X.t, at - X.t), g = X.g(0);
      X.env(g.gain, X.t, 0.4, 0.06, 0.6, Math.max(0, at - X.t - 1)); X.chain(th, g, X.out);
      return at - X.t;
    },
    crowd(X) {
      const t = X.t, d = 3.2, bus = X.g(0), lp = X.f('lowpass', 2600, 0.5);
      X.env(bus.gain, t, 0.6, 0.6, 0.7, d - 1.3); X.chain(bus, lp, X.out);
      const vowels = [[700, 1200], [400, 2000], [300, 900], [600, 1700], [500, 1000], [350, 2300]];
      for (let v = 0; v < 7; v++) {
        const f0 = rnd(100, 230), s = X.o('sawtooth', f0, t, d), syl = X.g(0), f1 = X.f('bandpass', 600, 5), f2 = X.f('bandpass', 1500, 6), g2 = X.g(0.5);
        X.curve(s.frequency, t, d, Array.from({ length: 8 }, () => f0 * rnd(0.85, 1.2)));
        let at = t + rnd(0, 0.4);
        while (at < t + d) {
          const [a, b] = pick(vowels), len = rnd(0.08, 0.2);
          f1.frequency.setValueAtTime(a, at); f2.frequency.setValueAtTime(b, at);
          syl.gain.setValueAtTime(0, at); syl.gain.linearRampToValueAtTime(rnd(0.12, 0.26), at + len * 0.3); syl.gain.linearRampToValueAtTime(0, at + len);
          at += len + (Math.random() < 0.15 ? rnd(0.2, 0.5) : rnd(0, 0.04));
        }
        s.connect(f1); s.connect(f2); f2.connect(g2); f1.connect(syl); g2.connect(syl); syl.connect(bus);
      }
      grain(X.into(bus), t, 600, 0.7, d, 0.05, 'bandpass');
      return d;
    },
    birdsong(X, o) {
      const p = o.pitch || 1, base = rnd(2400, 4600) * p; let at = X.t; const n = Math.floor(rnd(6, 15)), style = Math.floor(rnd(0, 3));
      for (let i = 0; i < n; i++) {
        const kind = style === 2 ? pick(['up', 'trill']) : pick(['up', 'down', 'trill', 'steady']), d = kind === 'trill' ? rnd(0.15, 0.3) : rnd(0.05, 0.14);
        const f0 = base * rnd(0.8, 1.3), s = X.o('sine', f0, at, d), g = X.g(0);
        if (kind === 'up') { s.frequency.setValueAtTime(f0 * 0.75, at); s.frequency.exponentialRampToValueAtTime(f0 * 1.3, at + d); }
        if (kind === 'down') { s.frequency.setValueAtTime(f0 * 1.3, at); s.frequency.exponentialRampToValueAtTime(f0 * 0.7, at + d); }
        if (kind === 'trill') X.wobble(s.frequency, at, d, rnd(25, 40), f0 * 0.12, 'square');
        X.env(g.gain, at, 0.006, 0.12, d * 0.8, d * 0.15); X.chain(s, g, X.out);
        at += d + rnd(0.02, 0.09);
      }
      return at - X.t;
    },
    crickets(X, o) {
      const p = o.pitch || 1, f = rnd(4200, 4900) * p, d = 2.4; let at = X.t + rnd(0, 0.3);
      while (at < X.t + d) {
        for (let k = 0; k < 3; k++) { const s = X.o('sine', f, at, 0.025), g = X.g(0); X.env(g.gain, at, 0.003, 0.09, 0.018); X.chain(s, g, X.out); at += 0.036; }
        at += rnd(0.4, 0.55);
      }
      return d;
    },
    cicadas(X) {
      const t = X.t, d = 3.2, s = X.n(t, d, true), f = X.f('bandpass', rnd(5000, 6200), 4), am = X.g(0.5), g = X.g(0);
      X.wobble(am.gain, t, d, rnd(160, 200), 0.5);
      X.env(g.gain, t, 1.0, 0.3, 1.0, d - 2.1); X.chain(s, f, am, g, X.out);
      return d;
    },
    frogs(X, o) {
      const p = o.pitch || 1; let at = X.t;
      for (let i = 0, n = Math.floor(rnd(3, 7)); i < n; i++) {
        const s = X.o('sawtooth', 140 * p * rnd(0.9, 1.1), at, 0.16), f = X.f('bandpass', 600, 3), am = X.g(0.5), g = X.g(0);
        X.wobble(am.gain, at, 0.16, 40, 0.5, 'square');
        X.env(g.gain, at, 0.01, 0.4, 0.1, 0.04); X.chain(s, f, am, g, X.out);
        at += rnd(0.25, 0.4);
      }
      return at - X.t;
    },
    owl(X, o) {
      const p = o.pitch || 1; let at = X.t;
      for (const [d, gap] of [[0.38, 0.45], [0.16, 0.12], [0.42, 0]]) {
        const s = X.o('sine', 390 * p, at, d), g = X.g(0);
        s.frequency.setValueAtTime(400 * p, at); s.frequency.linearRampToValueAtTime(370 * p, at + d);
        X.env(g.gain, at, 0.05, 0.28, d * 0.6, d * 0.3); X.chain(s, g, X.out);
        at += d + gap;
      }
      return at - X.t + 0.2;
    },
    bell(X, o) {
      const f = 220 * (o.pitch || 1), n = o.n || 3; let at = X.t;
      for (let i = 0; i < n; i++) {
        strike(X, at, f, [0.5, 1, 1.19, 1.5, 2, 2.5, 2.66, 3, 4.17, 5.43], [0.6, 1, 0.6, 0.5, 0.45, 0.25, 0.2, 0.15, 0.1, 0.06], [6, 4, 3.2, 2.6, 2, 1.5, 1.3, 1.1, 0.8, 0.6], 0.16);
        at += 2.2;
      }
      return at - X.t + 4;
    },
    handbell(X, o) {
      let at = X.t; const n = o.n || 10;
      for (let i = 0; i < n; i++) { strike(X, at, (i % 2 ? 1060 : 1120) * (o.pitch || 1), [1, 2.2, 3.4, 5.1], [1, 0.5, 0.3, 0.15], [0.5, 0.35, 0.25, 0.15], 0.16); at += 0.18; }
      return at - X.t + 0.5;
    },
    debris(X) {
      const d = 1.6;
      for (let i = 0; i < 18; i++) { const at = X.t + rnd(0, d); grain(X, at, rnd(1500, 4000), 5, 0.02, rnd(0.1, 0.35), 'bandpass', true); if (Math.random() < 0.3) thump(X, at, 140, 80, 0.08, 0.3); }
      return d + 0.2;
    },
    anvil(X, o) {
      let at = X.t; const f = rnd(1300, 1500) * (o.pitch || 1);
      for (const gap of [0.45, 0.3, 0.3, 0]) {
        strike(X, at, f, [1, 1.6, 2.3, 3.1, 4.2], [1, 0.5, 0.4, 0.25, 0.15], [0.9, 0.6, 0.4, 0.3, 0.2], 0.18);
        thump(X, at, 180, 90, 0.06, 0.25);
        at += gap;
      }
      return at - X.t + 0.9;
    },
    bellows(X) {
      let at = X.t;
      for (let i = 0; i < 2; i++) {
        const s = X.n(at, 1.2), f = X.f('lowpass', 600, 0.7), g = X.g(0);
        f.frequency.setValueAtTime(500, at); f.frequency.linearRampToValueAtTime(950, at + 0.5);
        X.env(g.gain, at, 0.45, 0.35, 0.6); X.chain(s, f, g, X.out);
        at += 1.3;
      }
      return at - X.t;
    },
    hammer(X) {
      let at = X.t;
      for (let i = 0, n = Math.floor(rnd(3, 6)); i < n; i++) { thump(X, at, 230, 140, 0.08, 0.5); grain(X, at, 900, 2, 0.06, 0.3); at += rnd(0.35, 0.5); }
      return at - X.t;
    },
    saw(X) {
      let at = X.t;
      for (let i = 0, n = Math.floor(rnd(4, 7)); i < n; i++) {
        const d = 0.34, push = i % 2 === 0, s = X.n(at, d, true), f = X.f('bandpass', push ? 2200 : 3000, 1.2), am = X.g(0.5), g = X.g(0);
        f.frequency.setValueAtTime(push ? 1900 : 2700, at); f.frequency.linearRampToValueAtTime(push ? 2600 : 3300, at + d);
        X.wobble(am.gain, at, d, 120, 0.5, 'square');
        X.env(g.gain, at, 0.06, push ? 0.3 : 0.18, 0.12, d - 0.18); X.chain(s, f, am, g, X.out);
        at += d + 0.02;
      }
      return at - X.t;
    },
    axe(X) {
      let at = X.t;
      for (let i = 0, n = Math.floor(rnd(2, 4)); i < n; i++) { grain(X, at, 1400, 1, 0.06, 0.6, 'bandpass', true); thump(X, at, 130, 70, 0.14, 0.7); at += rnd(0.8, 1.0); }
      return at - X.t;
    },
    pick(X) {
      let at = X.t;
      for (let i = 0, n = Math.floor(rnd(2, 4)); i < n; i++) {
        strike(X, at, rnd(2300, 2700), [1, 1.7, 2.6], [1, 0.4, 0.2], [0.14, 0.09, 0.06], 0.22);
        for (let k = 0; k < 6; k++) grain(X, at + rnd(0.05, 0.4), rnd(1500, 4000), 4, 0.02, rnd(0.05, 0.15));
        at += rnd(0.9, 1.2);
      }
      return at - X.t;
    },
    shovel(X) {
      let at = X.t;
      for (let i = 0; i < 2; i++) {
        const d = 0.3, s = X.n(at, d, true), f = X.f('bandpass', 1500, 0.8), g = X.g(0);
        f.frequency.setValueAtTime(1300, at); f.frequency.linearRampToValueAtTime(2200, at + d);
        X.env(g.gain, at, 0.03, 0.25, 0.15, d - 0.18); X.chain(s, f, g, X.out);
        grain(X, at + d + 0.3, 500, 0.8, 0.25, 0.3, 'lowpass');
        at += 1.1;
      }
      return at - X.t;
    },
    loom(X) {
      let at = X.t;
      for (let i = 0; i < 4; i++) { grain(X, at, 1600, 10, 0.03, 0.45); grain(X, at + 0.09, 1900, 10, 0.03, 0.3); thump(X, at + 0.25, 160, 100, 0.08, 0.35); at += 0.55; }
      return at - X.t;
    },
    millwheel(X) {
      const t = X.t, d = 4, s = X.n(t, d), f = X.f('bandpass', 800, 0.5), am = X.g(0.6), g = X.g(0);
      X.wobble(am.gain, t, d, 0.8, 0.35);
      X.env(g.gain, t, 0.6, 0.18, 0.6, d - 1.2); X.chain(s, f, am, g, X.out);
      for (let at = t + 0.3; at < t + d - 0.5; at += 1.3) creak(X, at, 0.5, [20, 30, 34, 26, 18], 520, 0.1);
      return d;
    },
    bucket(X) {
      for (let i = 0; i < 22; i++) grain(X, X.t + i * 0.055 + rnd(0, 0.02), rnd(3500, 4500), 8, 0.012, rnd(0.12, 0.22), 'bandpass', true);
      VOICES['step-splash'](X.at(X.t + 1.5), { vel: 1.4 });
      return 2.0;
    },
    bees(X) {
      const t = X.t, d = 3, bus = X.g(0), f = X.f('lowpass', 1200, 0.7);
      X.env(bus.gain, t, 0.8, 0.12, 0.8, d - 1.6); X.chain(bus, f, X.out);
      for (let i = 0; i < 5; i++) { const s = X.o('sawtooth', rnd(225, 262), t, d), am = X.g(0.5); X.wobble(am.gain, t, d, rnd(3, 9), 0.4); X.wobble(s.frequency, t, d, rnd(0.5, 2), 6); X.chain(s, am, bus); }
      return d;
    },
    barrel(X) {
      const t = X.t, s = X.n(t, 0.9), f = X.f('lowpass', 300, 1), am = X.g(0.5), g = X.g(0);
      X.wobble(am.gain, t, 0.9, 4, 0.4);
      X.env(g.gain, t, 0.08, 0.4, 0.3, 0.45); X.chain(s, f, am, g, X.out);
      thump(X, t + 0.95, 115, 70, 0.18, 0.6); grain(X, t + 0.95, 400, 2, 0.1, 0.25);
      return 1.3;
    },
    /* ---- magic: every voice here reads o.size, 0 (the smallest of its kind) to 1 (the biggest), and grows with it (docs/js/magic.js) */
    'spell-fire'(X, o) {
      X = ceiling(X, 0.8);
      const s = clamp(o.size === undefined ? 0.5 : o.size, 0, 1), p = o.pitch || 1, t = X.t, d = 0.9 + 3.0 * s;
      /* the catch of breath before it goes */
      const br = X.n(t, 0.2, true), bf = X.f('bandpass', 1500, 1.2), bg = X.g(0);
      bf.frequency.setValueAtTime(1600, t); bf.frequency.exponentialRampToValueAtTime(600, t + 0.18);
      X.env(bg.gain, t, 0.05, 0.14, 0.12); X.chain(br, bf, bg, X.out);
      /* the blast of it catching */
      blast(X, t + 0.12, s, p, 0.7 + 0.5 * s);
      /* the roar, opening and closing: a bright throat over a driven furnace */
      const r = X.n(t + 0.1, d, false), rf = X.f('lowpass', 300, 0.9), rg = X.g(0), top = (1000 + 2600 * s) * p;
      X.curve(rf.frequency, t + 0.1, d, [300, top, top * 0.85, top * 0.6, 380]);
      X.env(rg.gain, t + 0.1, 0.12, 0.3 + 0.35 * s, d * 0.4, d * 0.45); X.chain(r, rf, rg, X.out);
      const fu = X.n(t + 0.1, d, false), ff = X.f('lowpass', (160 + 160 * s) * p, 0.8), fam = X.g(0.7), fg = X.g(0), fd = drive(X, 3 + 4 * s);
      X.wobble(fam.gain, t + 0.1, d, rnd(9, 14), 0.3);
      X.env(fg.gain, t + 0.1, 0.1, 0.35 + 0.45 * s, d * 0.45, d * 0.4); X.chain(fu, ff, fam, fg, fd, X.out);
      /* and the crackle in it, more the bigger it is */
      for (let i = 0, n = Math.round(8 + 50 * s); i < n; i++) grain(X, t + 0.15 + Math.random() * d * 0.9, rnd(1500, 6000), 3, rnd(0.004, 0.014), rnd(0.08, 0.26), 'bandpass', true);
      return d + 0.5;
    },
    'spell-earth'(X, o) {
      X = ceiling(X, 0.8);
      const s = clamp(o.size === undefined ? 0.5 : o.size, 0, 1), p = o.pitch || 1, t = X.t, d = 1.0 + 2.8 * s;
      /* the ground heaving: a blast under your feet */
      blast(X, t, s, p * 0.8, 0.8 + 0.6 * s);
      /* stone grinding on stone, driven so it growls */
      const n = X.n(t, d, false), f = X.f('lowpass', (200 + 200 * s) * p, 1.4), am = X.g(0.5), g = X.g(0), gd = drive(X, 2 + 3 * s);
      X.wobble(am.gain, t, d, rnd(7, 11), 0.45, 'square');
      X.env(g.gain, t, 0.15, 0.35 + 0.35 * s, d * 0.35, d * 0.5); X.chain(n, f, am, g, gd, X.out);
      /* boulders knocking, and the grit off them */
      for (let i = 0, k = Math.round(3 + 10 * s); i < k; i++) {
        const at = t + 0.1 + (i / k) * d * 0.85 + rnd(0, 0.08);
        thump(X, at, rnd(90, 160) * p, 40, 0.25, 0.35 + 0.25 * s);
        grain(X, at, rnd(600, 1300), 2, 0.06, 0.18 + 0.1 * s);
      }
      /* and the deep shove of a big one, late, as the ground settles */
      if (s > 0.4) blast(X, t + d * 0.55, s * 0.8, p * 0.7, 0.6 * s);
      return d + 0.6;
    },
    'spell-water'(X, o) {
      X = ceiling(X, 0.8);
      const s = clamp(o.size === undefined ? 0.5 : o.size, 0, 1), p = o.pitch || 1, t = X.t, d = 0.9 + 2.6 * s;
      /* the water thrown up: a heavy whump of it */
      blast(X, t, s * 0.8, p * 1.1, 0.55 + 0.5 * s);
      /* the wave, rushing in and breaking */
      const w = X.n(t, d, false), wf = X.f('bandpass', 500, 0.6), wg = X.g(0);
      X.curve(wf.frequency, t, d, [250, 600, 1400 + 800 * s, 700, 300]);
      X.env(wg.gain, t, d * 0.35, 0.3 + 0.45 * s, d * 0.55); X.chain(w, wf, wg, X.out);
      const hw = X.n(t + d * 0.3, d * 0.6, true), hf = X.f('highpass', 2500, 0.7), hg = X.g(0);
      X.env(hg.gain, t + d * 0.3, 0.05, 0.08 + 0.14 * s, d * 0.5); X.chain(hw, hf, hg, X.out);
      /* bubbles boiling up through it */
      for (let i = 0, k = Math.round(10 + 40 * s); i < k; i++) {
        const at = t + Math.random() * d * 0.85, f0 = rnd(250, 1000) * p, len = rnd(0.04, 0.1), b = X.o('sine', f0, at, len), g = X.g(0);
        b.frequency.setValueAtTime(f0, at); b.frequency.exponentialRampToValueAtTime(f0 * 1.8, at + len);
        X.env(g.gain, at, 0.004, rnd(0.06, 0.15), len); X.chain(b, g, X.out);
      }
      /* a glassy shimmer over all of it */
      const sh = X.g(0); X.env(sh.gain, t, d * 0.3, 0.05 + 0.05 * s, d * 0.45, d * 0.2); sh.connect(X.out);
      for (const r of [1, 1.5, 2.25]) { const o2 = X.o('sine', 660 * p * r, t, d), og = X.g(0.33); X.wobble(o2.frequency, t, d, rnd(4, 6), 4 * r); X.chain(o2, og, sh); }
      return d + 0.4;
    },
    'spell-air'(X, o) {
      X = ceiling(X, 0.8);
      const s = clamp(o.size === undefined ? 0.5 : o.size, 0, 1), p = o.pitch || 1, t = X.t, d = 0.8 + 2.8 * s;
      /* a howling gust that sweeps across you, left to right, with a roar of air under the whistle */
      const n = X.n(t, d, true), wf = X.f('bandpass', 600, 5), lf = X.f('lowpass', 700, 0.7), g = X.g(0), g2 = X.g(0), top = (1400 + 1600 * s) * p;
      X.curve(wf.frequency, t, d, [500 * p, top, top * 0.7, 700 * p]);
      X.env(g.gain, t, d * 0.3, 0.4 + 0.15 * s, d * 0.55, d * 0.1); X.env(g2.gain, t, d * 0.3, 0.35 + 0.35 * s, d * 0.55);
      const ld = drive(X, 2 + 3 * s);
      const pan = X.c.createStereoPanner ? X.c.createStereoPanner() : X.g(1);
      if (pan.pan) X.curve(pan.pan, t, d, [-0.8, -0.3, 0.3, 0.8]);
      n.connect(wf); wf.connect(g); n.connect(lf); lf.connect(g2); g2.connect(ld); g.connect(pan); ld.connect(pan); pan.connect(X.out);
      /* from middling up it ends in a crack of thunder, and the sky rolling after it */
      let len = d + 0.3;
      if (s > 0.45) {
        const at = t + d * 0.7;
        grain(X, at, 2500, 0.6, 0.08, 0.55, 'highpass', true);
        blast(X, at, s, p * 0.9, 0.9 * s + 0.3);
        const r = X.n(at, 2.6, false), rf = X.f('lowpass', 180, 0.8), rg = X.g(0);
        X.env(rg.gain, at, 0.02, 0.4 + 0.5 * s, 2.2); X.chain(r, rf, rg, X.out);
        len = d * 0.7 + 2.8;
      }
      return len;
    },
    'mana-chime'(X, o) {
      const s = clamp(o.size === undefined ? 0.5 : o.size, 0, 1), p = o.pitch || 1;
      const steps = [1, 1.19, 1.5, 1.68, 2, 2.38, 3], n = 2 + Math.round(6 * s), dk = 0.8 + 1.4 * s;
      /* a great bronze bowl struck under the bells: its hum beats slowly against itself */
      const t = X.t, hum = X.g(0);
      X.env(hum.gain, t, 0.01, 0.16 + 0.22 * s, dk * 1.6); hum.connect(X.out);
      for (const [r, gv] of [[1, 1], [1.006, 0.8], [2.71, 0.35], [5.1, 0.12]]) { const w = X.o('sine', 220 * p * r, t, dk * 1.6 + 0.1), g = X.g(gv); X.chain(w, g, hum); }
      let at = t;
      for (let i = 0; i < n; i++) {
        const f = 880 * p * pick(steps);
        [[1, 1, dk], [2.76, 0.45, dk * 0.5], [5.4, 0.22, dk * 0.25]].forEach(([r, gv, dd]) => {
          const w = X.o('sine', f * r, at, dd + 0.05), g = X.g(0);
          X.env(g.gain, at, 0.003, 0.15 * gv, dd); X.chain(w, g, X.out);
        });
        at += rnd(0.05, 0.16);
      }
      return Math.max(at - t + dk, dk * 1.6) + 0.1;
    },
    'mana-rumble'(X, o) {
      X = ceiling(X, 0.8);
      const s = clamp(o.size === undefined ? 0.8 : o.size, 0, 1), p = o.pitch || 1, t = X.t, d = 1.6 + 2.6 * s;
      /* the ground answering: a blow, then a swell that shakes the chest */
      blast(X, t, s, p * 0.8, 0.7 + 0.5 * s);
      const w = X.o('sine', 44 * p, t, d), g = X.g(0), wd = drive(X, 3 + 3 * s);
      w.frequency.setValueAtTime(50 * p, t); w.frequency.exponentialRampToValueAtTime(32 * p, t + d);
      X.env(g.gain, t, 0.25, 0.5 + 0.35 * s, d * 0.6, d * 0.2); X.chain(w, g, wd, X.out);
      const n = X.n(t, d, false), f = X.f('lowpass', 140, 0.7), am = X.g(0.6), g2 = X.g(0);
      X.wobble(am.gain, t, d, rnd(5, 8), 0.4);
      X.env(g2.gain, t, 0.3, 0.3 * s + 0.2, d * 0.5, d * 0.2); X.chain(n, f, am, g2, X.out);
      return d + 0.3;
    },
    draught(X) {
      const t = X.t;
      /* the cork drawn */
      thump(X, t, 900, 300, 0.05, 0.35); grain(X, t, 1800, 2, 0.02, 0.18, 'bandpass', true);
      /* three swallows */
      for (let i = 0; i < 3; i++) {
        const at = t + 0.45 + i * rnd(0.3, 0.36), n = X.n(at, 0.14, false), f = X.f('bandpass', 380, 6), g = X.g(0);
        f.frequency.setValueAtTime(rnd(380, 440), at); f.frequency.exponentialRampToValueAtTime(240, at + 0.12);
        X.env(g.gain, at, 0.01, 0.3, 0.12); X.chain(n, f, g, X.out);
        thump(X, at + 0.03, 230, 130, 0.1, 0.22);
      }
      /* and a breath out */
      const at = t + 1.6, b = X.n(at, 0.55, true), bf = X.f('bandpass', 900, 0.8), bg = X.g(0);
      X.env(bg.gain, at, 0.12, 0.07, 0.4); X.chain(b, bf, bg, X.out);
      return 2.2;
    },

    /* ---- your horse under you (sound.json ride): one stride, as many beats as the gait has */
    'hoof-hard'(X, o) {
      const n = Math.max(1, o.beats || 4), dur = Math.max(0.25, o.dur || 0.7), v = o.vel || 1;
      for (const b of beatsOf(n, dur)) {
        const at = X.t + b;
        grain(X, at, rnd(1700, 2500), 4, 0.035, 0.32 * v, 'bandpass', true);
        thump(X, at, rnd(380, 460), 200, 0.06, 0.4 * v);
        grain(X, at + 0.01, 700, 2, 0.05, 0.18 * v);
      }
      return dur + 0.1;
    },
    'hoof-soft'(X, o) {
      const n = Math.max(1, o.beats || 4), dur = Math.max(0.25, o.dur || 0.7), v = o.vel || 1;
      for (const b of beatsOf(n, dur)) {
        const at = X.t + b;
        thump(X, at, rnd(150, 180), 70, 0.09, 0.5 * v);
        grain(X, at, 420, 0.8, 0.08, 0.22 * v, 'lowpass');
        if (n === 3) grain(X, at + 0.03, rnd(2000, 3200), 1, 0.07, 0.1 * v, 'bandpass', true);
      }
      return dur + 0.12;
    },
    snort(X) {
      const t = X.t, d = 0.55, s = X.n(t, d, true), f = X.f('bandpass', 900, 0.9), am = X.g(0.6), g = X.g(0);
      X.wobble(am.gain, t, d, 28, 0.4);
      f.frequency.setValueAtTime(1300, t); f.frequency.exponentialRampToValueAtTime(500, t + d);
      X.env(g.gain, t, 0.02, 0.5, 0.35, 0.12); X.chain(s, f, am, g, X.out);
      return d + 0.1;
    },

    /* ---- what carries goods along the road (sound.json vehicles) */
    wheels(X, o) {
      const t = X.t, d = 1.7, v = o.vel || 1;
      /* iron tyres grinding on the track, low; grit; the bed knocking; now and then the axle */
      const s = X.n(t, d), f = X.f('lowpass', 180, 0.8), am = X.g(0.6), g = X.g(0);
      X.wobble(am.gain, t, d, rnd(2.5, 3.5), 0.35);
      X.env(g.gain, t, 0.35, 0.55 * v, 0.4, d - 0.75); X.chain(s, f, am, g, X.out);
      for (let i = 0; i < 10; i++) grain(X, t + rnd(0, d), rnd(1500, 4200), 3, 0.015, rnd(0.04, 0.12) * v, 'bandpass', true);
      for (let i = 0; i < 3; i++) thump(X, t + rnd(0.1, d - 0.2), rnd(140, 220), 90, 0.07, 0.22 * v);
      if (Math.random() < 0.45) creak(X, t + rnd(0.1, 0.6), 0.6, [12, 18, 14, 9], rnd(380, 520), 0.07 * v);
      return d;
    },
    engine(X, o) {
      const t = X.t, v = o.vel || 1;
      if (o.moving === false) {
        /* standing: steam simmering at the safety valve, and the pump's tick */
        const s = X.n(t, 1.05, true), f = X.f('bandpass', 3400, 1.2), g = X.g(0);
        X.env(g.gain, t, 0.2, 0.08 * v, 0.3, 0.5); X.chain(s, f, g, X.out);
        if (Math.random() < 0.5) grain(X, t + rnd(0.2, 0.8), 900, 6, 0.02, 0.15 * v);
        return 1.0;
      }
      /* under way: four chuffs to a turn of the wheels, the first of each pair a little heavier */
      for (let i = 0; i < 4; i++) {
        const at = t + i * 0.25 + rnd(-0.01, 0.01), k = i % 2 ? 0.8 : 1;
        const s = X.n(at, 0.22, true), f = X.f('bandpass', rnd(520, 640), 0.9), g = X.g(0);
        f.frequency.setValueAtTime(900, at); f.frequency.exponentialRampToValueAtTime(380, at + 0.2);
        X.env(g.gain, at, 0.008, 0.55 * k * v, 0.19); X.chain(s, f, g, X.out);
        thump(X, at, 90, 50, 0.12, 0.25 * k * v);
      }
      grain(X, t + 0.5, 2600, 5, 0.02, 0.06 * v);
      return 1.0;
    },
    /* one stroke of the engine you are driving, played by its wheels (docs/js/drive.js) */
    chuff(X, o) {
      const t = X.t, v = o.vel || 1, d = 0.26;
      const s = X.n(t, d, true), f = X.f('bandpass', 900, 0.8), g = X.g(0);
      f.frequency.setValueAtTime(rnd(900, 1050), t); f.frequency.exponentialRampToValueAtTime(340, t + 0.22);
      X.env(g.gain, t, 0.006, 0.6 * v, 0.23); X.chain(s, f, g, X.out);
      thump(X, t, 95, 48, 0.13, 0.32 * v);
      return d;
    },
    'steam-hiss'(X, o) {
      const t = X.t, v = o.vel || 1, d = 1.5;
      const s = X.n(t, d, true), f = X.f('bandpass', rnd(3000, 3800), 0.7), g = X.g(0);
      X.env(g.gain, t, 0.06, 0.22 * v, 0.9, 0.5); X.chain(s, f, g, X.out);
      return d;
    },
    'steam-whistle'(X, o) {
      const t = X.t, d = rnd(1.1, 1.6), v = o.vel || 1, bus = X.g(0);
      X.env(bus.gain, t, 0.12, 0.28 * v, 0.45, d - 0.55); bus.connect(X.out);
      for (const [fq, gv] of [[523, 1], [659, 0.85], [1046, 0.25], [1318, 0.15]]) { const os = X.o('sine', fq * rnd(0.995, 1.005), t, d), gg = X.g(gv); os.frequency.setValueAtTime(fq * 0.94, t); os.frequency.exponentialRampToValueAtTime(fq, t + 0.15); X.chain(os, gg, bus); }
      const s = X.n(t, d, true), f = X.f('bandpass', 1800, 1.5), gb = X.g(0.35); X.chain(s, f, gb, bus);
      return d + 0.1;
    },
    airscrew(X, o) {
      const t = X.t, d = 1.9, v = o.vel || 1, bus = X.g(0);
      X.env(bus.gain, t, 0.3, 0.4 * v, 0.4, d - 0.7); bus.connect(X.out);
      /* the blades: air chopped a dozen times a second */
      const s = X.n(t, d), f = X.f('lowpass', 520, 0.7), am = X.g(0.5);
      X.wobble(am.gain, t, d, o.moving === false ? 4 : 14, 0.45); X.chain(s, f, am, bus);
      /* the engine that turns them: a low hum with its harmonics */
      for (const [fq, gv] of [[78, 0.35], [156, 0.18], [234, 0.08]]) { const os = X.o('triangle', fq * rnd(0.98, 1.02), t, d), gg = X.g(gv); X.chain(os, gg, bus); }
      return d - 0.1;
    },
  };

  /* ------------------------------------------------------------ playing a voice */

  /* ------------------------------------------------------------ a voice made from a real animal's numbers */

  /** data/soundprints.json prints: what tools/sound-measure.py measured in open-licence recordings of the real animal. */
  const PRINTS = () => (global.GameData && global.GameData.raw && global.GameData.raw.soundprints) || (global.GAME_DATA && global.GAME_DATA.soundprints);
  const printOf = (id) => { const P = PRINTS(); return P && (P.prints || []).find((p) => p.voice === id) || null; };

  /**
   * Say a call off its print: so many syllables, so far apart, each of one
   * measured kind - a buzzing throat at the measured pitch, walked along the
   * measured curve, trembling at the measured rate, with the measured share of
   * breath, through the measured resonances, rising and dying in the measured
   * times. Every number is the print's; this only knows how to play one.
   */
  function said(X, pr, o) {
    const p = o.pitch || 1, ks = pr.kinds, names = Object.keys(ks);
    const span = (r) => rnd(r[0], r[1]);
    const n = Math.max(1, Math.round(span(pr.syllablesPerCall || [1, 1])));
    const longShare = ks.long ? Math.max(pr.endsLong || 0, ks.long.count / names.reduce((a, k) => a + ks[k].count, 0)) : 0;
    const f0call = {}; for (const k of names) f0call[k] = span(ks[k].f0Hz) * p;
    let at = X.t;
    for (let i = 0; i < n; i++) {
      const name = names.length === 1 ? names[0] : (i === n - 1 && Math.random() < longShare * (n > 1 ? 1.5 : 1) ? 'long' : 'short');
      const k = ks[name] || ks[names[0]];
      const d = span(k.durS), f0 = f0call[name] * rnd(0.97, 1.03), vel = o.vel || 1;
      const atk = clamp(k.attackS, 0.003, d * 0.6), dec = clamp(k.decayS, 0.01, d), hold = Math.max(0, d - atk - dec * 0.7);
      const out = X.g(0);
      X.env(out.gain, at, atk, 0.55 * vel, dec, hold);
      let dest = out;
      if (k.tremolo && k.tremolo.depth > 0.05 && k.tremolo.hz) { const am = X.g(1 - k.tremolo.depth / 2); X.wobble(am.gain, at, d, k.tremolo.hz, k.tremolo.depth / 2); am.connect(out); dest = am; }
      out.connect(X.out);
      /* the throat's own range, read off its resonances: nothing below half the lowest, breath nothing above the highest's shoulder */
      const fs = k.formants.map((r) => r[0]), lo = fs.length ? Math.min(...fs) : 200, hi = fs.length ? Math.max(...fs) : 3000;
      const floor = X.f('highpass', lo * 0.6, 0.7), floor2 = X.f('highpass', lo * 0.6, 0.7), air = X.f('lowpass', hi * 1.3, 0.7);
      const voice = X.g(1 - k.breath * 0.7), breath = X.g(k.breath * 0.8), into = X.g(1);
      voice.connect(into); breath.connect(air); air.connect(into); into.connect(floor); floor.connect(floor2);
      mouth(X, floor2, k.formants.map(([f, q, g]) => [f, q, g]), dest);
      const src = X.o('sawtooth', f0, at, d + 0.02);
      X.curve(src.frequency, at, d, k.contour.map((c) => f0 * c));
      if (k.vibrato && k.vibrato.depth > 0.01 && k.vibrato.hz) {
        /* the tremble as measured in each half of a syllable: a whinny holds its note, then breaks into a trill */
        const vb = k.vibrato, lfo = X.wobble(src.frequency, at, d, vb.hz, 1), dg = lfo.__depth;
        const halves = (vb.from || 0) + (vb.to || 0) > 0;
        if (dg) { dg.gain.setValueAtTime(f0 * (halves ? vb.from : vb.depth), at); dg.gain.linearRampToValueAtTime(f0 * (halves ? vb.to : vb.depth), at + d); }
      }
      src.connect(voice);
      const nz = X.n(at, d + 0.02, true); nz.connect(breath);
      if (k.attackS < 0.02) grain(X, at, k.formants.length ? k.formants[k.formants.length - 1][0] : 2000, 1.5, 0.008, 0.25 * vel, 'bandpass', true);
      at += d + (i < n - 1 ? span(pr.gapS) : 0);
    }
    return at - X.t + 0.1;
  }

  /**
   * A real recording (data/recordings.json, through docs/js/soundkit.js), played
   * a shade faster or slower each time so no two are quite the same. Every clip
   * was evened out to one peak, so one level each for a sound you make and a
   * place's own sound puts them where the made voices sat.
   */
  const HEARD = { shot: 0.75, bed: 0.55, loop: 0.5 };
  function heard(X, R, o) {
    const src = X.c.createBufferSource(), g = X.g((HEARD[R.rec.kind] || 0.7) * (R.rec.gain || 1) * (o.vel || 1));
    const rate = (o.pitch || 1) * rnd(0.95, 1.05);
    src.buffer = R.buf; src.playbackRate.value = rate;
    src.connect(g); g.connect(X.out);
    src.start(X.t);
    return R.buf.duration / rate;
  }

  /** One voice into any context: used by the page and by a proof rendering offline. A real recording if there is one loaded; else a voice with a print is said off it; else it is made by hand. */
  function render(K, id, o, dest, when) {
    const v = VOICES[id];
    if (!v) return 0;
    const X = maker(K, dest, when === undefined ? K.ctx.currentTime + 0.02 : when);
    const R = K.recording && K.recording(id);
    if (R && o && o.beats) {
      /* a stride of hooves: one recorded fall a beat, each picked afresh */
      let end = 0;
      for (const b of beatsOf(Math.max(1, o.beats), Math.max(0.25, o.dur || 0.7))) end = Math.max(end, b + heard(X.at(X.t + b), K.recording(id) || R, o));
      return end;
    }
    if (R) return heard(X, R, o || {});
    const pr = printOf(id);
    return pr ? said(X, pr, o || {}) : v(X, o || {});
  }

  /** A room's ring time by Sabine's sum, off its own size. */
  function ringOf(room, R) {
    const [w, d] = room.inner || [room.w || 4, room.d || 4], h = room.h || 3;
    const V = w * d * h, S = 2 * (w * d + w * h + d * h);
    return clamp((0.161 * V) / (S * R.absorption), R.minS, R.maxS);
  }
  /** A room's impulse: decaying noise in each ear, early reflections ahead of the tail. */
  function impulse(ctx, seconds) {
    const len = Math.floor(ctx.sampleRate * seconds), b = ctx.createBuffer(2, len, ctx.sampleRate);
    for (let ch = 0; ch < 2; ch++) {
      const d = b.getChannelData(ch);
      for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 2) * Math.exp((-6.9 * i) / len);
    }
    return b;
  }

  function create(opt) {
    opt = opt || {};
    const S = () => SPEC();
    const kit = () => (opt.kit ? opt.kit : global.SoundKit && global.SoundKit.get());
    const voiceOf = new Map();
    const channelOf = (id) => { if (!voiceOf.size) for (const v of S().voices) voiceOf.set(v.id, v); return (voiceOf.get(id) || {}).channel || 'places'; };

    let view = { x: 0, z: 0, yaw: 0, inside: null };
    let roomFx = null;   // { conv, key, ctx }: the room you are in, ringing
    let muffles = null;  // per channel, the lowpass every outdoor sound passes through: open outside, shut to a murmur inside
    let indoors = false;

    /** The way into a channel for a sound from outside: through that channel's muffle. */
    function muffle(K, ch) {
      if (!muffles || muffles.ctx !== K.ctx) muffles = { ctx: K.ctx, map: new Map() };
      if (!muffles.map.has(ch)) {
        const H = S().hearing, f = K.ctx.createBiquadFilter(), g = K.ctx.createGain();
        f.type = 'lowpass'; f.frequency.value = indoors ? H.insideCutHz : 20000; g.gain.value = indoors ? H.insideOutdoorGain : 1;
        f.connect(g); g.connect(K.bus(ch));
        muffles.map.set(ch, { f, g });
      }
      return muffles.map.get(ch).f;
    }
    function setInside(on) {
      indoors = on;
      const K = kit(); if (!K || !muffles) return;
      const H = S().hearing, t = K.ctx.currentTime;
      for (const { f, g } of muffles.map.values()) {
        f.frequency.setTargetAtTime(on ? H.insideCutHz : 20000, t, 0.15);
        g.gain.setTargetAtTime(on ? H.insideOutdoorGain : 1, t, 0.15);
      }
    }
    function room(K) {
      const r = view.inside;
      if (!r) return null;
      const key = `${r.inner}|${r.h}`;
      if (roomFx && roomFx.key === key && roomFx.ctx === K.ctx) return roomFx;
      const R = S().room, secs = ringOf(r, R), conv = K.ctx.createConvolver(), wet = K.ctx.createGain();
      conv.buffer = impulse(K.ctx, secs); wet.gain.value = R.wet;
      conv.connect(wet); wet.connect(K.bus('you'));
      roomFx = { key, ctx: K.ctx, conv, secs };
      return roomFx;
    }

    /**
     * Play a voice. With x and z it is out in the world: placed, faded and
     * filtered by its distance, and muffled if you are indoors. Without, it is
     * yours - and indoors it rings in the room.
     */
    function play(id, o) {
      o = o || {};
      const K = kit(); if (!K || !VOICES[id]) return 0;
      const ctx = K.ctx, H = S().hearing, ch = o.channel || channelOf(id);
      const placed = Number.isFinite(o.x) && Number.isFinite(o.z);
      const g = ctx.createGain(); g.gain.value = o.gain === undefined ? 1 : o.gain;
      if (placed) {
        const dx = o.x - view.x, dz = o.z - view.z, d = Math.hypot(dx, dz);
        if (d > H.maxM) return 0;
        g.gain.value *= Math.min(1, H.refM / Math.max(H.refM, d)) * (d > H.maxM * 0.8 ? (H.maxM - d) / (H.maxM * 0.2) : 1);
        const air = ctx.createBiquadFilter(); air.type = 'lowpass'; air.frequency.value = Math.max(1200, 18000 * Math.pow(0.5, d / H.airHalfM));
        const right = { x: -Math.cos(view.yaw), z: Math.sin(view.yaw) }, pan = d > 0.5 ? clamp((dx * right.x + dz * right.z) / d, -1, 1) * 0.85 : 0;
        const p = ctx.createStereoPanner ? ctx.createStereoPanner() : null;
        g.connect(air);
        if (p) { p.pan.value = pan; air.connect(p); p.connect(o.indoor ? K.bus(ch) : muffle(K, ch)); } else air.connect(o.indoor ? K.bus(ch) : muffle(K, ch));
      } else {
        g.connect(K.bus(ch));
        const r = view.inside && room(K);
        if (r) g.connect(r.conv);
      }
      return render(K, id, o, g, o.when !== undefined ? o.when : opt.now ? opt.now() : undefined);
    }

    /* ---------------------------------------------------- what is going on round you */

    const timers = new Map();      // key -> seconds until it next sounds
    let clock = 0, phaseNow = 'day', walked = 0, alarmAcc = 0, lastShake = 0;
    const towardsNext = (key, range, now) => { timers.set(key, now + rnd(range[0], range[1])); };
    /** Sound `key` every `range` seconds: the first time after a random part of a gap, so a crowd of them never starts together. */
    function every(key, range, fire) {
      if (!range) return;
      const at = timers.get(key);
      if (at === undefined) { timers.set(key, clock + rnd(0, range[1])); return; }
      if (clock >= at) { towardsNext(key, range, clock); fire(); }
    }
    const lean = (site, k) => { const p = (S().places || []).find((x) => x.site === site); return p && p[k] !== undefined ? p[k] : 1; };

    /**
     * scene: {
     *   you: { x, z, yaw }, moving, creeping, underfoot (a ground cover id, or 'road'),
     *   inside: null or the room { inner: [w, d], h },
     *   night (0 day .. 1 night), season (id or null), lat, site, port,
     *   ground: { water, wood, grass, marsh, waterAt: {x, z} | null }  - shares within beds.reachM,
     *   market: {x, z} | null, towns: how many towns stand here,
     *   buildings: [{ id, x, z }], herds: [{ x, z, stock: { cattle: n, ... } }],
     *   animals: wild.animals(), weather: the sky's state { rain, fire, ... }, shake,
     *   finds: [{ kind: 'lair' | 'cave' | 'cave-spent' | 'trace', x, z }]  - what a roll left on ground your hero walked
     *   vessels: [{ key, look, x, z, still }]  - the boats in view, under way or moored (still)
     *   riding: null or { gait, beats }  - up on your horse: hooves instead of footsteps
     *   vehicles: [{ key, look, x, z, moving }]  - every trader's cart, wagon, train or airship in view
     * }
     */
    function update(dt, sc) {
      const K = kit(); if (!K || !sc) return;
      clock += dt;
      const was = !!view.inside;
      view = { x: sc.you.x, z: sc.you.z, yaw: sc.you.yaw, inside: sc.inside || null };
      if (was !== !!view.inside) { setInside(!!view.inside); play('door', { gain: 0.8 }); }
      const D = S(), B = D.beds, night = clamp(sc.night || 0, 0, 1), day = 1 - night, wx = sc.weather || {}, rain = wx.rain || 0;

      /* footsteps - or, in the saddle, your horse's hooves: a stride every ride.strideM, each as many beats as its gait has */
      if (sc.riding && sc.moving && D.ride) {
        const Rd = D.ride;
        walked += dt * (sc.speed || 0);
        if (walked >= Rd.strideM) {
          walked = 0;
          const v = sc.underfoot === 'water' ? Rd.wet : Rd.hardCovers.includes(sc.underfoot) ? Rd.hard : Rd.soft;
          play(v, { beats: sc.riding.beats, dur: Rd.strideM / Math.max(0.5, sc.speed || 1), vel: rnd(0.85, 1.05) });
        }
      } else if (sc.moving) {
        walked += dt * (sc.speed || 0);
        if (walked >= D.steps.strideM) {
          walked = 0;
          const v = sc.inside ? D.steps.inside : sc.underfoot === 'road' ? D.steps.road : ((D.steps.covers.find((c) => c.cover === sc.underfoot) || {}).voice || 'step-grass');
          play(rain > 0.4 && !sc.inside && v !== 'step-splash' ? 'step-mud' : v, { vel: (sc.creeping ? D.steps.creepGain : 1) * rnd(0.8, 1.1) });
        }
      } else walked = D.steps.strideM * 0.6;

      const G = sc.ground || {}, around = (r) => { const a = Math.random() * Math.PI * 2, d = rnd(r[0], r[1]); return { x: view.x + Math.cos(a) * d, z: view.z + Math.sin(a) * d }; };
      const nearWater = (spread) => (G.waterAt ? { x: G.waterAt.x + rnd(-spread, spread), z: G.waterAt.z + rnd(-spread, spread) } : around([20, 50]));

      /* the sea, and a harbour's gulls and hulls */
      const sea = clamp((G.water || 0) * 2.2 * lean(sc.site, 'sea'), 0, 1);
      if (sea > 0.05) every('waves', [3.5, 5.5], () => play('waves', { ...nearWater(10), gain: B.sea * sea * 2 }));
      const lap = (sc.port ? 1 : sea * 0.5) * lean(sc.site, 'lapping');
      if (lap > 0.1) every('lapping', [1.8, 2.6], () => play('lapping', { ...nearWater(15), gain: B.lapping * lap * 2 }));
      if (sc.port || sea > 0.3) {
        const gk = lean(sc.site, 'gulls') * (day * 0.9 + 0.1);
        every('gull', [B.gulls[0] / gk, B.gulls[1] / gk], () => play('gull', { ...nearWater(35), gain: 0.9, pitch: rnd(0.9, 1.1) }));
      }
      if (sc.port) every('rigging', B.rigging, () => play('rigging', { ...nearWater(20), gain: 0.9 }));
      /* the boats in view, each in its own voice where it lies (data/sound.json vessels) */
      for (const v of sc.vessels || []) {
        const e = (D.vessels || []).find((x) => x.look === v.look);
        if (!e || !e.voice || Math.hypot(v.x - view.x, v.z - view.z) > D.hearing.maxM) continue;
        every(`boat:${v.key}`, v.still ? [e.everyS[0] * 2, e.everyS[1] * 2] : e.everyS, () => play(e.voice, { x: v.x, z: v.z, gain: e.gain === undefined ? 0.9 : e.gain, pitch: rnd(0.95, 1.05) }));
      }

      /* the land's own: birds by day where there is cover for them, insects, frogs, an owl */
      const cover = clamp((G.wood || 0) * 1.5 + (G.grass || 0) * 0.6, 0, 1), dry = 1 - clamp(rain * 2, 0, 1);
      const bk = cover * day * dry * lean(sc.site, 'birdsong');
      if (bk > 0.05) every('birds', [B.birdsong[0] / bk, B.birdsong[1] / bk], () => play('birdsong', { ...around([12, 55]), gain: 0.8 }));
      const warm = Math.abs(sc.lat === null || sc.lat === undefined ? 40 : sc.lat) < B.warmLat && sc.season !== 'winter';
      if (warm && night > 0.5 && dry > 0.5) for (let k = 0; k < 3; k++) every(`cricket${k}`, [2.2, 2.6], () => play('crickets', { ...around([6, 30]), gain: B.crickets * 4, pitch: rnd(0.92, 1.08) }));
      if (warm && day > 0.7 && sc.season === 'summer' && Math.abs(sc.lat || 40) < 43 && dry > 0.5 && (G.wood || 0) + (G.grass || 0) > 0.2) every('cicada', [2.8, 3.1], () => play('cicadas', { ...around([10, 35]), gain: B.cicadas * 4 }));
      if ((G.marsh || 0) + (G.water || 0) * 0.3 > 0.05 && night > 0.3 && sc.season !== 'winter') every('frogs', B.frogs, () => play('frogs', { ...nearWater(25), gain: 0.8 }));
      if ((G.wood || 0) > 0.08 && night > 0.6) every('owl', B.owl, () => play('owl', { ...around([25, 70]), gain: 0.9 }));

      /* the market's crowd by day, and the work going on in every building */
      if (sc.market && day > 0.5 && sc.crowd !== false) {
        const ck = B.crowd * lean(sc.site, 'crowd') * (0.7 + 0.3 * Math.min(3, sc.towns || 1)) * (1 - clamp(rain, 0, 0.7));
        every('crowd', [2.4, 2.8], () => play('crowd', { x: sc.market.x + rnd(-4, 4), z: sc.market.z + rnd(-4, 4), gain: ck * 4 }));
      }
      for (const b of sc.buildings || []) {
        const w = D.work.find((x) => x.building === b.id);
        if (!w) continue;
        const on = w.night ? night > 0.5 : day > 0.5;
        if (!on) continue;
        /* a building that is worked is heard only while it is (the scene's own list, docs/js/scenelife.js): no anvil from an idle smithy; the market's crowd is heard only with somebody at it */
        if (b.worked && b.working === false) continue;
        if (!w.night && w.voices.includes('crowd') && sc.crowd === false) continue;
        if (Math.hypot(b.x - view.x, b.z - view.z) > D.hearing.maxM) continue;
        every(`work:${b.id}@${b.x.toFixed(1)},${b.z.toFixed(1)}`, w.everyS, () => play(pick(w.voices), { x: b.x, z: b.z, gain: 0.8 }));
      }

      /* every cart, wagon, train and airship in view, in its own voice (sound.json vehicles); some only while under way */
      for (const v of sc.vehicles || []) {
        if (Math.hypot(v.x - view.x, v.z - view.z) > D.hearing.maxM) continue;
        for (const e of D.vehicles || []) {
          if (e.look !== v.look || !e.voice || !e.everyS || (e.moving && !v.moving)) continue;
          every(`veh:${v.key}:${e.voice}`, e.everyS, () => play(e.voice, { x: v.x, z: v.z, moving: !!v.moving, gain: 0.9 }));
        }
      }

      /* livestock: a few voices of each kind a town keeps, at its pasture */
      for (const h of sc.herds || []) {
        for (const L of D.livestock) {
          const n = Math.min(D.herdVoices, (h.stock || {})[L.commodity] || 0);
          for (let k = 0; k < n; k++) {
            const gap = [L.everyS[0] * (1 + night * (D.nightSlower - 1)), L.everyS[1] * (1 + night * (D.nightSlower - 1))];
            every(`herd:${h.x.toFixed(1)},${h.z.toFixed(1)}:${L.commodity}:${k}`, gap, () => play(L.voice, { x: h.x + rnd(-7, 7), z: h.z + rnd(-7, 7), pitch: (L.pitch || 1) * rnd(0.88, 1.12), gain: 0.9 }));
          }
        }
      }

      /* the wild: each animal in its own voice, on its own time, until it is down */
      for (const a of sc.animals || []) {
        if (!a.alive || a.state === 'down') continue;
        const v = voiceOfAnimal(a.kind);
        if (!v || !v.voice) continue;
        if (Math.hypot(a.x - view.x, a.z - view.z) > D.hearing.maxM) continue;
        const nk = v.night ? (night > 0.5 ? 1 / v.night : v.night) : 1;
        if (!a._sid) a._sid = Math.random().toString(36).slice(2);
        every(`wild:${a._sid}`, [v.everyS[0] * nk * (a.young ? 1.5 : 1), v.everyS[1] * nk * (a.young ? 1.5 : 1)], () => play(v.voice, { x: a.x, z: a.z, pitch: (v.pitch || 1) * (a.young ? 1.35 : 1) * rnd(0.92, 1.08), gain: a.young ? 0.6 : 0.9 }));
      }

      /* what a discovery roll left on the road (data/sound.json finds): heard where it stands, on ground your hero has walked */
      for (const f of sc.finds || []) {
        const v = (D.finds || []).find((x) => x.kind === f.kind);
        if (!v || !v.voice || Math.hypot(f.x - view.x, f.z - view.z) > D.hearing.maxM) continue;
        every(`find:${f.kind}@${f.x.toFixed(1)},${f.z.toFixed(1)}`, v.everyS, () => play(v.voice, { x: f.x, z: f.z, pitch: (v.pitch || 1) * rnd(0.94, 1.06), gain: v.gain === undefined ? 1 : v.gain }));
      }

      /* a town on fire, or the ground moving: the alarm, and the stones coming down */
      const A = D.alarm, shake = sc.shake || 0;
      if ((wx.fire || 0) > A.fireAt || shake > 0.02) every('alarm', [6, 10], () => play(A.bell, { ...(sc.market || around([20, 40])), n: 10, gain: 0.9 }));
      if (shake > 0.02) {
        alarmAcc += dt * A.debrisPerSecond * clamp(shake * 8, 0.2, 1);
        while (alarmAcc > 1) { alarmAcc -= 1; play(A.debris, { ...around([5, 35]), gain: 0.7 }); }
        if (lastShake <= 0.02) for (const a of (sc.herds || []).slice(0, 2)) play(pick(['moo', 'neigh', 'bark']), { x: a.x, z: a.z, pitch: 1.1 });
      }
      lastShake = shake;
      /* forget timers for things no longer here, now and then */
      if (timers.size > 400) timers.clear();
    }

    const animalVoice = new Map();
    function voiceOfAnimal(kind) {
      if (animalVoice.has(kind.id)) return animalVoice.get(kind.id);
      const D = S(), own = D.wild.find((x) => x.species === kind.id), plan = D.wildPlans.find((x) => x.plan === kind.form.plan);
      const v = own || plan || null;
      animalVoice.set(kind.id, v);
      return v;
    }

    /** An animal that has seen you, going: its alarm, then its own voice. */
    function alarm(a) {
      const D = S(), plan = a.kind.form.plan, v = D.alarms[plan] || D.alarms.other;
      play(v, { x: a.x, z: a.z, gain: 1 });
      const own = voiceOfAnimal(a.kind);
      if (own && own.voice && Math.random() < 0.5) play(own.voice, { x: a.x, z: a.z, pitch: (own.pitch || 1) * 1.1, when: (opt.now ? opt.now() : kit() ? kit().ctx.currentTime : 0) + 0.3 });
    }

    /** A purse poured: one clink for the first coin and perDoubling more every time the sum doubles. */
    function coins(sum, at) {
      const C = S().coins, n = clamp(Math.round(1 + Math.log2(Math.max(1, Math.abs(sum))) * C.perDoubling), 1, C.most);
      return play('coins', { n, ...(at || {}) });
    }

    /** A move you made, in its own voice where it was made: data/sound.json deeds, or the building's own work. */
    function deed(kind, at, building) {
      const D = S();
      let list = D.deeds[kind];
      if (kind === 'job' && building) { const w = D.work.find((x) => x.building === building); list = w ? w.voices : ['hammer']; }
      if (!list) return;
      let when = opt.now ? opt.now() : kit() ? kit().ctx.currentTime + 0.02 : 0;
      for (const v of list) { const len = play(v, { ...(at || {}), when, channel: 'you', indoor: true }); when += Math.max(0.3, Math.min(len, 2.5)); }
    }

    /** What the Actions clock says: a bell at dusk where a town has one, and at dawn a cock where it keeps hens. */
    function phase(p, sc) {
      const before = phaseNow; phaseNow = p;
      if (before === p || !sc) return;
      if (p === 'day') for (const h of sc.herds || []) if ((h.stock || {}).chickens) { play(S().dawn, { x: h.x, z: h.z, gain: 1 }); break; }
      if (p === 'dusk' || p === 'night') { const sh = (sc.buildings || []).find((b) => b.id === 'shrine'); if (sh) play('bell', { x: sh.x, z: sh.z, n: 3 }); }
    }

    /**
     * A spell cast or a potion drunk, from the plan docs/js/magic.js made for
     * the eye (Magic.plan): drink first if it is a potion, then each element in
     * its voice at the cast's power - louder, lower and longer the bigger -
     * the ground answering a big one, and the chime once for every cast it
     * chained onto. With `at` it is out in the world; without, it is on you.
     */
    function magic(plan, at) {
      const P = plan && plan.sound;
      if (!P) return 0;
      const K = kit(); if (!K) return 0;
      const start = opt.now ? opt.now() : K.ctx.currentTime + 0.02, here = at || {};
      let when = start, end = start;
      const go = (id, o, t0) => { const len = play(id, { ...here, ...o, when: t0, channel: 'magic', indoor: !at }); end = Math.max(end, t0 + len); return len; };
      if (P.drink) when += go(P.drink, { gain: 0.9 }, when) * 0.8;
      const n = P.voices.length;
      /* a big spell is several takes of its recording at once, each a shade lower and later: one flame becomes a
       * furnace. A made voice already grows with the size it is given, so it is played once. */
      P.voices.forEach((v, i) => { const L = K.recording && K.recording(v) ? Math.max(1, P.layers || 1) : 1; for (let k = 0; k < L; k++) go(v, { size: plan.power, pitch: P.pitch * (1 + 0.06 * i) * (1 - 0.07 * k), gain: (P.gain / Math.sqrt(n)) * (k ? 0.6 : 1) }, when + i * 0.15 + k * 0.09); });
      if (P.rumble) go(P.rumble, { size: plan.power, gain: P.gain }, when + 0.05);
      for (let i = 0; i < P.chimes; i++) go(P.chime, { size: 0.25 + 0.15 * i, pitch: 1 + 0.12 * i, gain: 0.6 }, when + 0.08 + i * 0.12);
      return end - start;
    }

    return { play, update, coins, deed, alarm, phase, magic, voices: () => Object.keys(VOICES) };
  }

  global.WorldSound = { create, VOICES, render, ringOf, impulse, maker, said, printOf };
})(typeof window !== 'undefined' ? window : globalThis);
