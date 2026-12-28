/**
 * Driving what is neither a train nor an airship: the pump cart on its rails, the dog sled on the road, and the paddle
 * steamer, the galley, the sailing ships and the two submarines down their own water. Looks and feel only, as docs/js/drive.js and docs/js/fly.js are: the
 * trip is the order you gave, every day's line you pass is the same night the table turns when you wait, and a trip takes
 * the same days however you drive. Every number is components.json world.rove; the words are tutorial.json wayfinding.rove;
 * the controls are docs/js/roveboard.js.
 *
 *   Rove.on()            is it live (world.rove.live, and ?rove=off for the ride as it was)
 *   Rove.kindOf(spec)    'pump' | 'sled' | 'paddles' | 'oars' | 'sculls' | 'screw' | 'sail' for a look of townLife.traffic.looks, or null
 *   Rove.kitOf(spec, kind, hero)   the numbers of one vehicle: its kind's, and what `ships` changes in them for the model it wears
 *   Rove.wet(kind)       does it go by water; Rove.dives(spec, kind) does it go under it
 *   Rove.run(o)          a trip with no picture: what tools/check-rove.mjs drives
 *   Rove.stage(o)        the same trip in the world
 *   Rove.advice(run)     the one line that says what to do next, a key of the words
 *
 * What is under the water is docs/js/undersea.js. `deep` is how many metres down a submarine is.
 *
 * u is how far along the way you are, w how far to the right of the middle, psi how far round to the right you head.
 */
(function (global) {
  'use strict';

  const clamp = (v, a, b) => (v < a ? a : v > b ? b : v), mix = (a, b, t) => a + (b - a) * t, DEG = Math.PI / 180;
  const wrap = (a) => a - Math.PI * 2 * Math.round(a / (Math.PI * 2)), ease = (t) => t * t * (3 - 2 * t);
  const CREWS = ['me', 'crew'], VIEWS = ['seat', 'outside'];
  const SPEC = () => global.GameData.raw.components.world.rove;
  const asked = (() => { try { return new URLSearchParams(global.location.search).get('rove'); } catch (e) { return null; } })();
  const on = () => { const S = SPEC(); return !!S && (asked === 'on' || (asked !== 'off' && S.live === true)); };
  function kindOf(look) {
    if (!look) return null; if (look.shape === 'pump-cart') return 'pump';
    const m = global.GameData.raw.components.vehicleModel.heroes.models[look.hero]; if (!m) return null;
    return look.shape === 'sled' ? 'sled' : m.paddles ? 'paddles' : m.banks ? 'oars' : m.sculls ? 'sculls' : m.screw ? 'screw' : m.sails && ready(look.hero) ? 'sail' : null;
  }
  /** A ship whose `ships` entry says `live` false is built but not yet handed over: she sails herself, as she did, unless the page is asked for with ?rove=on. */
  const ready = (hero) => { const X = SPEC().kinds.sail.ships[hero]; return !X || X.live !== false || asked === 'on'; };
  const WET = ['paddles', 'oars', 'sculls', 'screw', 'sail'], wet = (kind) => WET.includes(kind), dives = (spec, kind) => !!spec.kinds[kind].dive;
  /** One kind can drive several vessels: what `ships` says of the one worn goes over the kind's own numbers, and over each of its views. */
  function kitOf(spec, kind, hero) {
    const K = spec.kinds[kind], X = hero && K.ships && K.ships[hero]; if (!X) return K;
    const views = { ...K.views }; for (const [id, V] of Object.entries(X.views || {})) views[id] = { ...views[id], ...V }; return { ...K, ...X, views, ...(X.wind ? { wind: { ...K.wind, ...X.wind } } : {}) };
  }
  /** The water this kind goes down: components.json world.rove channel, and what the kind changes in it. */
  const channelOf = (spec, kind) => ({ ...spec.channel, ...(spec.kinds[kind].channel || {}) });
  /** How deep the water is `e` metres outside the bank (less than nothing: inside it): a shelf along each side, and the deep down the middle when it has a `slopeM`. */
  function deepOf(C, e) {
    const shelf = C.shelfM || C.deepM; if (C.slopeM && e < -5) return mix(shelf, C.deepM, ease(clamp((-5 - e) / C.slopeM, 0, 1)));
    return e < -5 ? shelf : e < 4 ? mix(shelf, -C.bankM, ease((e + 5) / 9)) : -C.bankM;
  }

  /* ------------------------------------------------------------ what each one does with your hands */

  const KINDS = {
    /* one push of the bar a turn, in time: `q` runs from 0 to 1 round each turn, and the push is best at the half */
    pump: {
      start: () => ({ brake: 1, bell: 0 }),
      state: () => ({ q: 0, turns: 0, streak: 0, mark: null, pushed: false }),
      go(r, dt, K) {
        const m = r.s, was = Math.floor(m.turns);
        if (r.crew === 'crew' && !r.arrived) {
          const stop = (r.v * r.v) / (2 * K.brake * 0.7) + K.crew.earlyM; r.c.brake = r.togo() < stop ? 1 : 0;
          if (!r.c.brake && r.togo() > stop + 6 && (r.v < K.startMps || (!m.pushed && Math.abs(m.q - 0.5) < 0.06))) r.push();
        }
        m.turns += (r.v * dt) / K.turnM; m.q = m.turns - Math.floor(m.turns);
        if (Math.floor(m.turns) !== was) { if (!m.pushed) m.streak = 0; m.pushed = false; r.heard.push('stroke'); }
        const slope = o0(r, 'slopeAt', r.u);
        let a = -K.roll - K.air * r.v * r.v - 9.8 * K.slopeFelt * clamp(slope, -0.05, 0.05); if (r.c.brake) a -= K.brake * r.c.brake;
        const v = r.v + a * dt; r.v = r.v > 0 && v < 0 ? 0 : Math.max(0, Math.abs(r.v) < 0.02 && a < 0 ? 0 : v);
      },
      does: {
        push(r, K) {
          const m = r.s; if (r.arrived) return null; r.c.brake = 0;
          if (r.v < K.startMps) { r.v += K.push * 0.8; m.pushed = m.q > 0.3; m.mark = 'good'; r.heard.push('push'); return m.mark; }
          const off = Math.abs(m.q - 0.5) / K.window;
          if (m.pushed || off > 1) { r.v *= K.offBeat; m.streak = 0; m.mark = 'off'; r.heard.push('off'); return m.mark; }
          m.pushed = true; m.streak++; m.mark = off < K.perfect ? 'perfect' : 'good';
          r.v += K.push * mix(1, 0.45, off) * (1 + Math.min(m.streak, K.streakMost) * K.streakAdds); r.heard.push('push'); return m.mark;
        },
        bell(r) { r.c.bell = 1.4; r.heard.push('bell'); },
      },
    },
    /* four calls and a foot brake: the dogs do the rest, and the lead dog knows the road */
    sled: {
      start: () => ({ brake: 1, call: null }),
      state: () => ({ pace: 0, turnT: 0, turnTo: 0, called: 0 }),
      go(r, dt, K) {
        const m = r.s;
        if (r.crew === 'crew' && !r.arrived) {
          const room = r.togo(), want = room < 1.5 ? 0 : room < 12 ? 1 : room < 34 ? 2 : 3; r.c.brake = room < 1.5 ? 1 : 0; m.pace = want;
          const off = r.w - r.mid(r.u); if (m.turnT <= 0 && Math.abs(off) > 3) { m.turnT = K.turnS * 0.5; m.turnTo = -Math.sign(off); }
        }
        const top = K.paces[m.pace] * (Math.abs(r.w - r.mid(r.u)) > K.roadM ? K.deepTimes : 1);
        if (r.c.brake) { r.v = Math.max(0, r.v - K.brake * dt); if (r.v === 0) m.pace = 0; } else r.v += clamp(top - r.v, -K.slowMps2 * dt, K.pullMps2 * dt);
        m.turnT -= dt; const grip = clamp(r.v / 2, 0, 1), to = m.turnT > 0 ? m.turnTo * K.turnDegPerS * DEG * grip : clamp(wrap(-clamp((r.w - r.mid(r.u)) / 30, -0.35, 0.35) - r.psi), -1, 1) * K.homing * grip;
        r.turn += (to - r.turn) * Math.min(1, dt / 0.35); r.psi = clamp(r.psi + r.turn * dt, -K.mostDeg * DEG, K.mostDeg * DEG);
        m.gone = (m.gone || 0) + r.v * dt; if (m.gone > K.runnerM) { m.gone = 0; r.heard.push('runners'); }
      },
      does: {
        hike(r, K) { if (r.arrived) return; r.c.brake = 0; r.s.pace = Math.min(K.paces.length - 1, r.s.pace + 1); r.heard.push('call'); },
        whoa(r) { r.s.pace = Math.max(0, r.s.pace - 1); r.heard.push('call'); },
        haw(r, K) { r.s.turnT = K.turnS; r.s.turnTo = -1; r.heard.push('call'); },
        gee(r, K) { r.s.turnT = K.turnS; r.s.turnTo = 1; r.heard.push('call'); },
      },
    },
    /* a lever for each wheel, ahead or astern, off one boiler */
    paddles: {
      start: () => ({ left: 0, right: 0 }),
      state: (K) => ({ steam: K.steam.start, l: 0, r: 0, beat: 0, toStoke: 0 }),
      go(r, dt, K) {
        const m = r.s, S = K.steam; if (r.crew === 'crew' && !r.arrived) { steer(r, K); if (m.steam < 0.5) r.stoke(); }
        m.toStoke = Math.max(0, m.toStoke - dt); m.steam = clamp(m.steam - (Math.abs(r.c.left) + Math.abs(r.c.right)) * S.usePerS * dt, S.floor, 1);
        const has = clamp(m.steam / S.fullAbove, 0.3, 1), lag = Math.min(1, dt / K.wheelS); m.l += (r.c.left * has - m.l) * lag; m.r += (r.c.right * has - m.r) * lag;
        afloat(r, dt, K, m.l, m.r); r.sides = [m.l * K.topMps, m.r * K.topMps];
        m.beat += ((Math.abs(m.l) + Math.abs(m.r)) / 2) * K.topMps * dt; if (m.beat > K.chuffM) { m.beat = 0; r.heard.push('chuff'); }
      },
      does: {
        stoke(r, K) { const m = r.s; if (m.toStoke > 0 || m.steam > 0.97) return false; m.toStoke = K.steam.stokeS; m.steam = Math.min(1, m.steam + K.steam.stoke); r.heard.push('stoke'); return true; },
        whistle(r) { r.s.steam = Math.max(0, r.s.steam - 0.02); r.heard.push('whistle'); },
      },
    },
    /* a drum sets the stroke; each side rows ahead, rests or backs water */
    oars: {
      start: () => ({ left: 0, right: 0, drum: 1 }),
      state: () => ({ l: 0, r: 0, beat: 0 }),
      go(r, dt, K) {
        const m = r.s; if (r.crew === 'crew' && !r.arrived) { steer(r, K); r.c.drum = r.togo() < 40 ? 0 : K.drums.length - 1; }
        const rate = K.drums[r.c.drum], lag = Math.min(1, dt / K.wheelS), swing = Math.max(Math.abs(m.l), Math.abs(m.r));
        /* the crew pull on the beat, so she gathers way in the first part of every stroke and runs on in the rest */
        const surge = 1 + K.surge * Math.sin(m.beat * Math.PI * 2);
        m.l += (r.c.left * rate - m.l) * lag; m.r += (r.c.right * rate - m.r) * lag;
        afloat(r, dt, K, m.l * surge, m.r * surge); r.sides = [m.l * K.topMps, m.r * K.topMps];
        const was = Math.floor(m.beat); m.beat += (swing * K.topMps * dt) / K.strokeM; if (Math.floor(m.beat) !== was) r.heard.push('drum');
      },
      does: {
        faster(r, K) { r.c.drum = Math.min(K.drums.length - 1, r.c.drum + 1); r.heard.push('tap'); },
        slower(r) { r.c.drum = Math.max(0, r.c.drum - 1); r.heard.push('tap'); },
      },
    },
    /* six oars a side through leather sleeves, on the water or under it, and as deep as her breathing tubes will reach */
    sculls: {
      start: () => ({ left: 0, right: 0, deep: 0 }),
      state: () => ({ l: 0, r: 0, beat: 0, lid: 0, vs: 0 }),
      go(r, dt, K) {
        const m = r.s; if (r.crew === 'crew' && !r.arrived) { steer(r, K); r.c.deep = crewDeep(r, K) ? K.dive.notches.length - 1 : 0; }
        const lag = Math.min(1, dt / K.wheelS), swing = Math.max(Math.abs(m.l), Math.abs(m.r)), surge = 1 + K.surge * Math.sin(m.beat * Math.PI * 2);
        m.l += (r.c.left - m.l) * lag; m.r += (r.c.right - m.r) * lag; afloat(r, dt, K, m.l * surge, m.r * surge); r.sides = [m.l * K.topMps, m.r * K.topMps];
        const was = Math.floor(m.beat); m.beat += (swing * K.topMps * dt) / K.strokeM; if (Math.floor(m.beat) !== was) r.heard.push('stroke');
        sink(r, dt, K, K.dive.notches[r.c.deep]);
      },
      does: {
        dive(r, K) { r.c.deep = Math.min(K.dive.notches.length - 1, r.c.deep + 1); r.heard.push('tap'); },
        rise(r) { r.c.deep = Math.max(0, r.c.deep - 1); r.heard.push('tap'); },
      },
    },
    /* a screw off one boiler, a rudder, and a lever that is how deep you want to be. Her fire is banked while she is under, so what steam she took down is what she has */
    screw: {
      hands: ['engine', 'wheel'],
      start: () => ({ engine: 0, wheel: 0, deep: 0 }),
      state: (K) => ({ steam: K.steam.start, l: 0, r: 0, w: 0, beat: 0, lid: 0, vs: 0 }),
      go(r, dt, K) {
        const m = r.s, S = K.steam; if (r.crew === 'crew' && !r.arrived) { steer(r, K); r.c.engine = clamp((r.c.left + r.c.right) / 2, -1, 1); r.c.wheel = clamp((r.c.left - r.c.right) * 0.9, -1, 1) * (r.v < -0.3 ? -1 : 1); r.c.deep = crewDeep(r, K) ? 1 : 0; }
        const shut = m.lid > 0.5; m.steam = clamp(m.steam + ((shut ? 0 : S.risePerS) - Math.abs(r.c.engine) * (shut ? S.usePerS : S.usePerS * 0.4)) * dt, S.floor, 1);
        const has = clamp(m.steam / S.fullAbove, 0.4, 1); m.l += (r.c.engine * has - m.l) * Math.min(1, dt / K.wheelS); m.r = m.l; m.w += (r.c.wheel - m.w) * Math.min(1, dt / K.rudderS);
        /* a rudder bites on the water going past it, and a little on the wash of the screw */
        const bite = clamp((r.v + m.l * K.wash) / K.biteMps, -1, 1), want = m.l * K.topMps * (m.l < 0 ? K.asternTimes : 1), turn = m.w * bite * K.turnDegPerS * DEG;
        r.v += (want - r.v) * Math.min(1, dt / (Math.abs(want) > Math.abs(r.v) ? K.gatherS : K.runOnS)); r.turn += (turn - r.turn) * Math.min(1, dt / K.swingS); r.psi = wrap(r.psi + r.turn * dt); r.sides = [m.l * K.topMps, m.r * K.topMps];
        m.beat += Math.abs(m.l) * K.topMps * dt; if (m.beat > K.chuffM) { m.beat = 0; r.heard.push(shut ? 'thrum' : 'chuff'); }
        sink(r, dt, K, r.c.deep * K.dive.deepM);
      },
      does: { whistle(r) { r.s.steam = Math.max(0, r.s.steam - 0.02); r.heard.push(r.deep > 0.6 ? 'thrum' : 'whistle'); } },
    },
  };
  /* sails and a wheel. The wind is always somewhere behind you and wanders: `best` is where the sails draw most, and `fit` how near they are to it. Trimmed badly she only goes slower */
  KINDS.sail = {
    hands: ['cloth', 'wheel'],
    start: () => ({ cloth: 0, wheel: 0, trim: 0 }),
    state: () => ({ l: 0, r: 0, w: 0, beat: 0, t: 0, best: 0, fit: 1, lap: 0, slackS: 0 }),
    go(r, dt, K) {
      const m = r.s, N = K.wind; m.t += dt;
      const from = (N.wanderDeg * Math.sin((m.t / N.wanderS) * Math.PI * 2 + 0.6) + N.gustDeg * Math.sin((m.t / N.gustS) * Math.PI * 2)) * DEG; m.best = clamp(wrap(from - r.psi) / (N.mostDeg * DEG), -1, 1);
      if (r.crew === 'crew' && !r.arrived) { steer(r, K); r.c.cloth = clamp((r.c.left + r.c.right) / 2, -1, 1); r.c.wheel = clamp((r.c.left - r.c.right) * 0.9, -1, 1) * (r.v < -0.3 ? -1 : 1); r.c.trim += clamp(m.best - r.c.trim, -dt * 0.5, dt * 0.5); }
      const fit = clamp(1 - (Math.abs(r.c.trim - m.best) - N.free) / N.fall, 0, 1); m.fit += (fit - m.fit) * Math.min(1, dt / N.fillS);
      m.l += (r.c.cloth - m.l) * Math.min(1, dt / K.wheelS); m.r = m.l; m.w += (r.c.wheel - m.w) * Math.min(1, dt / K.rudderS);
      /* a rudder bites on the water going past it; with no way on, the sails alone will bring her head round slowly */
      const bite = clamp((r.v + m.l * K.wash) / K.biteMps, -1, 1), want = m.l * K.topMps * (m.l < 0 ? K.asternTimes : mix(N.slack, 1, m.fit)), turn = m.w * bite * K.turnDegPerS * DEG;
      r.v += (want - r.v) * Math.min(1, dt / (Math.abs(want) > Math.abs(r.v) ? K.gatherS : K.runOnS)); r.turn += (turn - r.turn) * Math.min(1, dt / K.swingS); r.psi = wrap(r.psi + r.turn * dt); r.sides = [m.l * K.topMps, m.r * K.topMps];
      if (m.fit < 0.4 && Math.abs(m.l) > 0.2) m.slackS += dt; else if (m.fit > 0.9) { if (m.slackS > 0.6) r.heard.push('fill'); m.slackS = 0; }
      m.lap += Math.abs(r.v) * dt; if (m.lap > K.lapM) { m.lap = 0; r.heard.push('wash'); }
      if (K.boiler) { m.beat += Math.abs(m.l) * K.topMps * dt; if (m.beat > K.chuffM) { m.beat = 0; r.heard.push('chuff'); } }
    },
    does: { bell(r) { r.heard.push('bell'); } },
  };
  /** The crew go under once she is in the deep water, and come up in good time for the landing. */
  const crewDeep = (r, K) => r.u > K.dive.crewM[0] && r.togo() > K.dive.crewM[1];
  /** Down or up towards `want` metres: the hatch shut first and open again after, and never nearer the bottom than her keel allows. */
  function sink(r, dt, K, want) {
    const D = K.dive, m = r.s, most = Math.max(0, r.floor() - D.keelM), shut = want > 0.02 || r.deep > 0.04, lid = m.lid;
    m.lid = clamp(m.lid + ((shut ? 1 : -1) * dt) / D.shutS, 0, 1); if (lid < 1 && m.lid === 1) r.heard.push('shut'); if (lid === 1 && m.lid < 1) r.heard.push('open');
    const to = m.lid === 1 ? Math.min(want, most) : 0, v = clamp((to - r.deep) * 1.1, -D.riseMps, D.sinkMps), was = r.deep; m.vs += (v - m.vs) * Math.min(1, dt / D.easeS);
    r.deep = Math.max(0, r.deep + m.vs * dt); if (r.deep > most) r.deep += (most - r.deep) * Math.min(1, dt * 1.6); if (r.deep === 0) m.vs = 0;
    if (m.vs > 0.1 && !r.going) { r.going = 1; r.heard.push('dive'); } else if (m.vs < -0.1 && r.going === 1) { r.going = 0; r.heard.push('blow'); } else if (r.deep < 0.04) r.going = 0;
    if (r.deep > 1) r.dived = true; if (was > 0.25 && r.deep <= 0.25) r.heard.push('up');
  }
  const o0 = (r, k, x) => (r.o[k] ? r.o[k](x) : 0);
  /** A hull with a push on each side: both ways on, one of each and she turns where she lies. */
  function afloat(r, dt, K, l, k) {
    const want = ((l + k) / 2) * K.topMps * (l + k < 0 ? K.asternTimes : 1), turn = ((l - k) / 2) * K.turnDegPerS * DEG;
    r.v += (want - r.v) * Math.min(1, dt / (Math.abs(want) > Math.abs(r.v) ? K.gatherS : K.runOnS)); r.turn += (turn - r.turn) * Math.min(1, dt / K.swingS); r.psi = wrap(r.psi + r.turn * dt);
  }
  /** The crew's own hand on a boat: down the middle of the water, off both banks, and in beside the landing. */
  function steer(r, K) {
    const room = r.togo(), near = clamp(1 - (room - 50) / 100, 0, 1), mid = r.mid(r.u + 16), aim = mix(mid, r.o.target.w, ease(near)), keep = r.side - 2, to = room > 24 && keep > 0 ? clamp(aim, r.mid(r.u) - keep, r.mid(r.u) + keep) : aim, slope = near > 0.95 ? 0 : (r.mid(r.u + 18) - r.mid(r.u + 6)) / 12;
    const psi = clamp((to - r.w) / 15, -0.6, 0.6) + Math.atan(slope) * (1 - near), t = clamp(wrap(psi - r.psi) * 1.8 - r.turn * 1.2, -0.7, 0.7), s = clamp((room - r.v * K.runOnS * (K.easeIn || 0.8)) / 14, room > -1 ? 0 : -0.4, 1);
    /* come in too wide of the planks and they back her off and try again */
    if (room < 6 && Math.abs(r.o.target.w - r.w) > r.o.spec.land.wideM - 2) r.s.again = true; if (room > 34) r.s.again = false;
    if (r.s.again) { const b = clamp(wrap(-r.psi) * 1.4 - r.turn, -0.4, 0.4); r.c.left = clamp(-0.6 + b, -1, 1); r.c.right = clamp(-0.6 - b, -1, 1); return; }
    const f = room < 2.5 ? (r.v > 0.3 ? -0.35 : 0) : Math.max(0.16, s); r.c.left = clamp(f + t, -1, 1); r.c.right = clamp(f - t, -1, 1);
  }

  /* ------------------------------------------------------------ one trip */

  /**
   * `o`: kind, spec (world.rove), tp and along (docs/js/journey.js), legs (done already), span (metres from start to
   * landing), start { w }, target { w } (where each landing is, across the way), mid(u) the middle of the way there,
   * slopeAt(u) for rails, halfM how wide the way is.
   */
  function run(o) {
    const K = kitOf(o.spec, o.kind, o.hero), Q = KINDS[o.kind], L = o.spec.land, h0 = o.along(o.tp, o.legs), n = o.tp.n, HANDS = Q.hands || ['left', 'right'], CH = channelOf(o.spec, o.kind);
    const r = {
      o, kind: o.kind, K, c: Q.start(K), s: Q.state(K), crew: 'me', u: (o.span * h0) / n, w: 0, psi: 0, v: 0, turn: 0, best: 0, hit: 0, still: 0, arrived: false, left: false, heard: [], deep: 0, dived: false, sides: wet(o.kind) ? [0, 0] : null,
      mid: o.mid || (() => 0),
      togo: () => o.span - r.u,
      over: null,
      floor: () => { const d = deepOf(CH, Math.abs(r.w - r.mid(r.u)) - (o.halfM || K.halfM)); return r.over ? Math.min(d, r.over()) : d; },
      hexes: () => (r.arrived ? n : n * clamp(r.best / o.span, 0, 1) * 0.9999),
      last: (trip) => trip.legsLeft <= 1,
      due(trip) { const done = trip.total - trip.legsLeft; return r.last(trip) ? r.arrived : r.hexes() >= Math.min(o.along(trip, done + 1), n * 0.999) - 1e-6; },
      setCrew(name) { r.crew = CREWS.includes(name) ? name : CREWS[(CREWS.indexOf(r.crew) + 1) % CREWS.length]; if (r.crew === 'me' && r.sides) for (const h of HANDS) r.c[h] = 0; if (r.crew === 'me' && r.kind === 'pump') r.c.brake = 0; return r.crew; },
      step(dt) { const k = Math.max(1, Math.ceil(dt / 0.034)); for (let i = 0; i < k; i++) one(dt / k); },
      /** Stars for the stop: how near the mark, and nothing hit on the way in. */
      score() {
        const d = Math.abs(r.togo()), s = L.stars[o.kind], stars = r.hit > L.hardMps ? 1 : d <= s[0] ? 3 : d <= s[1] ? 2 : 1;
        return { stars, say: r.hit > L.hardMps ? 'bumped' : ['far', 'fair', 'soft'][stars - 1] };
      },
    };
    r.w = o.legs < 1 && o.start ? o.start.w : r.mid(r.u); if (o.legs < 1 && r.u < 20) r.u = 0; r.best = r.u;
    for (const [id, f] of Object.entries(Q.does)) r[id] = () => { if (r.arrived && id !== 'bell' && id !== 'whistle') return null; return f(r, K); };
    const side = r.side = o.kind === 'pump' ? 0 : (o.halfM || K.halfM) - (K.beamM || 0) / 2;
    function one(dt) {
      if (r.arrived) { r.v += -r.v * Math.min(1, dt / 0.6); r.turn = 0; if (r.sides) { for (const h of HANDS) r.c[h] = 0; r.s.l += -r.s.l * dt; r.s.r += -r.s.r * dt; r.sides = [r.s.l * K.topMps, r.s.r * K.topMps]; } if (r.kind === 'sled') r.s.pace = 0; if (K.dive) sink(r, dt, K, 0); return; }
      Q.go(r, dt, K); if (r.c.bell > 0) r.c.bell -= dt;
      if (o.kind === 'pump') r.u += r.v * dt; else { r.u += r.v * Math.cos(r.psi) * dt; r.w += r.v * Math.sin(r.psi) * dt; }
      if (r.v > 0.5) r.left = true;
      /* the sides of the way: a bank stops a boat's slide, and deep snow turns the dogs back */
      const m = r.mid(r.u), off = r.w - m;
      if (side && Math.abs(off) > side) { const was = Math.abs(r.v); r.w = m + Math.sign(off) * side; if (!r.aground && was > 0.8) { r.heard.push('ground'); if (r.sides) r.v *= 0.3; } r.aground = true; if (r.kind !== 'sled') r.v *= 1 - Math.min(1, dt * 1.5); r.psi += clamp(-Math.sign(off) * 0.12 - r.psi, -1, 1) * dt * 0.9; } else if (Math.abs(off) < side - 1) r.aground = false;
      if (r.u < 0 && (r.v < 0 || Math.cos(r.psi) < 0)) { r.u = 0; if (!r.sides) r.v = 0; }
      const end = o.span + L.pastM[o.kind]; if (r.u >= end) { r.u = end; if (r.v > 0.05) { r.hit = Math.max(r.hit, r.v); r.heard.push('bump'); r.v = 0; } }
      r.best = Math.max(r.best, r.u);
      /* standing still by the landing for a moment is having arrived */
      const by = Math.abs(r.togo()) < L.withinM[o.kind] && (!r.sides || !o.target || Math.abs(r.w - o.target.w) < L.wideM) && r.deep < 0.3, idle = r.kind === 'sled' ? r.s.pace === 0 : r.sides ? Math.abs(r.sides[0]) + Math.abs(r.sides[1]) < 0.9 || r.crew === 'crew' : true;
      r.by = by; r.still = by && idle && Math.abs(r.v) < L.stillMps[o.kind] ? r.still + dt : 0; if (r.still > L.settleS) { r.arrived = true; r.heard.push('landed'); }
    }
    return r;
  }

  /** What to do next, as a key of tutorial.json wayfinding.rove kinds.<kind>.say (or `say`, which all four share). */
  function advice(r) {
    const room = r.togo(), L = r.o.spec.land, K = r.K; if (r.arrived) return 'done'; if (r.crew === 'crew') return 'crew';
    if (r.kind === 'pump') {
      if (room < (r.v * r.v) / (2 * K.brake) + 10) return r.v > 0.6 ? 'brake' : room > L.stars.pump[1] ? 'inch' : 'stopHere'; if (r.v < K.startMps) return 'start'; return r.s.mark === 'off' ? 'off' : r.s.streak > 3 ? 'keep' : 'beat';
    }
    if (r.kind === 'sled') { if (room < 0) return 'whoa'; if (room < r.v * r.v / (2 * K.brake) + 6 && r.v > 0.5) return 'brake'; if (room < 26 && r.s.pace > 1) return 'slow'; if (!r.s.pace) return room < L.withinM.sled ? 'inch' : 'start'; return Math.abs(r.w - r.mid(r.u)) > K.roadM ? 'deep' : r.s.pace < 3 && room > 60 ? 'hike' : 'run'; }
    const D = K.dive, down = !!D && (r.c.deep > 0 || r.deep > 0.3); if (down && room < D.upAtM) return r.c.deep > 0 ? 'comeUp' : 'coming';
    if (r.aground) return 'aground'; if (r.kind === 'paddles' && r.s.steam < 0.3) return 'stoke'; if (r.kind === 'screw' && r.s.steam < 0.25 && down) return 'air';
    if (r.by) return Math.abs(r.v) > 0.6 ? 'back' : 'stopHere'; if (room < -L.withinM[r.kind]) return 'past'; if (room < 55) return r.v > 2.2 ? 'slow' : 'landing'; if (!r.left) return 'start';
    const ahead = r.mid(r.u + 34) - r.w, psi = wrap(Math.atan2(ahead, 34) - r.psi); return Math.abs(psi) > 0.4 ? (psi > 0 ? 'right' : 'left') : r.kind === 'sail' ? (r.c.cloth < 0.5 ? 'more' : r.s.fit < 0.45 ? 'trim' : 'run') : r.v < K.topMps * 0.45 && !(r.kind === 'screw' && r.s.steam < 0.3) ? 'more' : down ? 'under' : D && !r.dived && r.u > D.crewM[0] && room > D.crewM[1] + 25 ? 'dive' : 'run';
  }

  /* ------------------------------------------------------------ in the world */

  /** Soft spots that swell and fade: smoke from a funnel, foam from a wheel, snow from the runners. With `eye`, they thin out before they are in your face. */
  function puffs(THREE, spec) {
    const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'), gr = x.createRadialGradient(32, 32, 2, 32, 32, 31); gr.addColorStop(0, 'rgba(255,255,255,.9)'); gr.addColorStop(0.5, 'rgba(255,255,255,.45)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = gr; x.fillRect(0, 0, 64, 64);
    const map = new THREE.CanvasTexture(c), flat = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), g = new THREE.Group(), all = []; let next = 0; g.name = 'rove-puffs';
    for (let i = 0; i < spec.many; i++) { const m = spec.flat ? new THREE.Mesh(flat, new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false, color: spec.colour, opacity: 0 })) : new THREE.Sprite(new THREE.SpriteMaterial({ map, transparent: true, depthWrite: false, color: spec.colour, opacity: 0 })); m.visible = false; g.add(m); all.push({ m, t: 1, x: 0, z: 0 }); }
    return {
      group: g,
      add(p, dx, dz, k) { const f = all[next++ % all.length]; f.t = 0; f.dx = dx || 0; f.dz = dz || 0; f.k = k || 1; f.m.position.copy(p); f.m.visible = true; },
      step(dt, eye) { for (const f of all) { if (f.t >= 1) continue; f.t += dt / spec.lifeS; if (f.t >= 1) { f.m.visible = false; continue; } const s = mix(spec.fromM, spec.toM, Math.sqrt(f.t)) * f.k; f.m.scale.set(s, spec.flat ? 1 : s, spec.flat ? s : 1); f.m.position.y += spec.riseMps * dt; f.m.position.x += f.dx * dt; f.m.position.z += f.dz * dt; if (spec.topY !== undefined && f.m.position.y > spec.topY) { f.t = 1; f.m.visible = false; continue; } f.m.material.opacity = spec.alpha * (1 - f.t) * Math.min(1, f.t * 12) * (eye ? clamp((f.m.position.distanceTo(eye) - s * 0.5 - 2) / 8, 0, 1) : 1); } },
      dispose() { map.dispose(); flat.dispose(); for (const f of all) f.m.material.dispose(); },
    };
  }

  /** A landing: planks on posts with a lamp at the outer end. `long` along the way, `out` from the bank to the edge. */
  function jetty(THREE, W, x, z, long, out, deckY, floorAt) {
    const g = new THREE.Group(), wood = new THREE.MeshLambertMaterial({ color: W.wood }), dark = new THREE.MeshLambertMaterial({ color: W.post }), box = (w, h, d, m, px, py, pz) => { const q = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); q.position.set(px, py, pz); q.castShadow = q.receiveShadow = true; g.add(q); return q; }, s = Math.sign(out);
    const N = Math.round(long / 0.5); for (let i = 0; i < N; i++) box(Math.abs(out), 0.1, 0.46, wood, x + out / 2, deckY + ((i * 7) % 3) * 0.012, z - long / 2 + (i + 0.5) * 0.5);
    for (let zz = -long / 2 + 0.4; zz <= long / 2; zz += (long - 0.8) / 4) for (let k = 0; k < 3; k++) { const px = x + s * 0.25 + (out - s * 0.5) * (k / 2), fy = Math.min(floorAt(px, z + zz), deckY - 0.6) - 0.4, top = deckY + (k ? 0 : 0.7); box(0.24, top - fy, 0.24, dark, px, (top + fy) / 2, z + zz); }
    for (const e of [-1, 1]) { const px = x + s * 0.5, pz = z + e * (long / 2 - 0.9); box(0.12, 2.6, 0.12, dark, px, deckY + 1.3, pz); const l = new THREE.Mesh(new THREE.OctahedronGeometry(0.2), new THREE.MeshBasicMaterial({ color: W.lamp })); l.position.set(px, deckY + 2.55, pz); g.add(l); }
    return g;
  }

  /**
   * Put a trip in the world. `o`: THREE, kind, tp, along, legs, spec, out (going away from the place on view), fig (what
   * moves) and vehicle (the thing in it), near (z where the place's own end of the way is), span, lineX, heightAt, real,
   * edge (how far the real ground runs), radius, terrain(step), rock, seaY, seed, kit, line (world.drive.line), stones,
   * water { map, tileM, colour }, gate(at, name) an arch with a name on it, names { near, far }, driver, load, sound, you.
   */
  function stage(o) {
    const { THREE, spec, you } = o, v = o.vehicle.userData.vehicle, K = kitOf(spec, o.kind, v.hero), way = o.out ? -1 : 1, boat = wet(o.kind), deep = !!K.dive, rail = o.kind === 'pump', HEX = Math.sqrt(3) * o.radius, C = channelOf(spec, o.kind);
    const group = new THREE.Group(); group.name = 'rove-way';
    const farZ = o.near - o.span, x0 = rail ? o.lineX : 0, z0 = o.out ? o.near : farZ, world = (u, w) => ({ x: x0 - way * w, z: z0 + way * u }), yawOf = (psi) => Math.atan2(-way * Math.sin(psi), way * Math.cos(psi));
    /* a boat's water winds between the two landings, and lies straight beside each */
    const bendX = (z) => { const f = clamp((o.near - z) / o.span, 0, 1); return boat ? C.bendM * Math.sin(f * Math.PI * 2 * Math.max(1, Math.round(o.span / C.bendEveryM))) * ease(clamp(f * o.span / 60, 0, 1)) * ease(clamp((1 - f) * o.span / 60, 0, 1)) : 0; };
    const landX = boat ? C.halfM - K.beamM / 2 - C.jettyM : 0, seaY = o.seaY;
    const noise = (x, z) => 0.5 + 0.25 * Math.sin(x * 0.043 + z * 0.021) + 0.25 * Math.sin(z * 0.05 - x * 0.017 + 1.3);
    function bed(x, z) {
      const over = Math.max(0, farZ - C.pastM - z), d = Math.hypot(Math.max(0, Math.abs(x - bendX(z))), over * 1.2), e = d - C.halfM;
      const y = e < 4 ? seaY - deepOf(C, e) : seaY + C.bankM + (1 - Math.exp(-(e - 4) / 55)) * C.riseM * noise(x, z);
      const past = Math.max(Math.abs(x), Math.abs(z)) - o.edge; return past < 16 ? mix(o.heightAt(x, z), y, ease(clamp(past / 16, 0, 1))) : y;
    }
    const H = boat ? (x, z) => (o.real(x, z) ? o.heightAt(x, z) : bed(x, z)) : o.heightAt;
    let pr = null, land = null, below = null; const made = [];
    if (rail) {
      const t = o.kit.train; pr = global.Drive.profile(H, x0, o.near + 1.5, farZ - K.lengthM - spec.land.pastM.pump - 1.5, t.segmentM, o.line);
      const pts = []; for (let i = 0; i < pr.n; i++) pts.push({ x: x0, y: pr.y[i], z: pr.z(i) }); const stones = global.Drive.stonesOf(THREE, o.stones, o.line.surface.tileM);
      group.add(global.VehicleForm.track(THREE, o.kit, pts, stones)); group.add(global.Drive.bank(THREE, pr, H, x0, o.line, stones));
      /* a small platform of planks where the cart is to stop, at each end that has no station */
      for (const [z, skip] of [[farZ + 1, false], [o.near - 1, o.nearStands]]) if (!skip) { const y = pr.at(z) + 0.62, g = jetty(THREE, spec.wood, x0 - 1.25, z, 6, -2.6, y, (x, zz) => H(x, zz) - 0.3); group.add(g); }
    }
    if (boat) {
      /* the country's own cells are too wide for a deep channel, so there it lies well under the sea floor docs/js/undersea.js lays */
      land = global.Fly.country(THREE, { ...o, heightAt: deep ? (x, z) => { const y = bed(x, z); return y - 1.8 * clamp((seaY - 0.2 - y) / 1.5, 0, 1); } : bed, spec: { country: spec.country }, stand: [] }); group.add(land.group);
      if (deep && global.Undersea) { below = global.Undersea.stage(THREE, { spec: spec.undersea, C, bed, bendX, seaY, nearZ: -o.edge - 6, near: o.near, farZ, endZ: farZ - C.pastM, seed: o.seed, way, wood: spec.wood, load: o.load, deepOf: (x, z) => seaY - bed(x, z) }); group.add(below.group); }
      const w = C.halfM * 2 + C.bendM * 2 + 24, l = o.span + C.pastM + (o.edge + o.near) * -1 + C.halfM + 12, g = new THREE.PlaneGeometry(w, l, 1, 1).rotateX(-Math.PI / 2), map = o.water.map ? o.water.map.clone() : null; if (map) { map.needsUpdate = true; map.wrapS = map.wrapT = THREE.RepeatWrapping; map.repeat.set(w / o.water.tileM, l / o.water.tileM); }
      const m = new THREE.Mesh(g, new THREE.MeshPhongMaterial({ map, color: map ? '#ffffff' : o.water.colour, transparent: true, opacity: C.alpha, shininess: 60, specular: '#8899a0' })); m.position.set(0, seaY, -o.edge - l / 2); m.receiveShadow = true; m.name = 'rove-water'; group.add(m); made.push(() => { g.dispose(); m.material.dispose(); if (map) map.dispose(); }); o.water.mesh = map;
      for (const z of [o.near, farZ]) { const jx = landX + K.beamM / 2 + 0.7; group.add(jetty(THREE, spec.wood, jx, z, C.jettyLongM, C.halfM + 5 - jx, seaY + C.deckM, bed)); }
      /* reeds along both banks and a post every so often on the outside of the bends, so the way ahead can be read */
      const post = new THREE.CylinderGeometry(0.12, 0.14, 3.4, 6), red = new THREE.MeshLambertMaterial({ color: spec.wood.mark }), pale = new THREE.MeshLambertMaterial({ color: spec.wood.pale });
      for (let z = o.near - 40; z > farZ + 30; z -= C.postEveryM) for (const s of [-1, 1]) { const p = new THREE.Mesh(post, s * way > 0 ? pale : red); p.position.set(bendX(z) + s * (C.halfM - 2), seaY + 0.8, z); p.castShadow = true; group.add(p); }
      made.push(() => { post.dispose(); red.dispose(); pale.dispose(); });
    }
    if (o.gate) for (const [z, name, skip] of [[farZ, o.names.far, !boat], [o.near, o.names.near, !boat]]) if (!skip) { const g = o.gate(boat ? { x: C.halfM + 9, z } : { x: x0 - 6.4, z }, name, H); if (g) group.add(g); }

    const uOf = (z) => way * (z - z0), midW = (u) => (boat ? -way * bendX(z0 + way * u) : 0), jw = boat ? -way * landX : 0;
    const r = run({ kind: o.kind, hero: v.hero, spec, tp: o.tp, along: o.along, legs: o.legs, span: o.span, start: { w: jw }, target: { w: jw }, mid: midW, halfM: boat ? C.halfM : K.halfM, slopeAt: pr ? (u) => { const z = z0 + way * u; return (pr.at(z + way) - pr.at(z - way * K.lengthM)) / (1 + K.lengthM); } : null });
    if (below) r.over = () => { const p = world(r.u, r.w); return below.clearAt(p.x, p.z); };
    const node = (n) => (v.model ? v.model.getObjectByName(n) : null), V3 = THREE.Vector3, tmp = new V3(), S = spec.sounds;
    const foam = boat || o.kind === 'sled' ? puffs(THREE, spec.puffs[boat ? 'foam' : 'snow']) : null, smoke = o.kind === 'paddles' || o.kind === 'screw' || K.boiler ? puffs(THREE, spec.puffs.smoke) : null, bubbles = deep ? puffs(THREE, { ...spec.puffs.bubbles, topY: seaY - 0.05 }) : null; for (const p of [foam, smoke, bubbles]) if (p) group.add(p.group);
    /* the way the lead dog has come: the pairs and the sled follow round it */
    const trail = [];
    const d = {
      run: r, group, kind: o.kind, view: 'seat', length: v.length, way, rove: true, node, fog: spec.fog,
      nose: () => world(r.u, r.w).z,
      setView(name) { d.view = VIEWS.includes(name) ? name : VIEWS[(VIEWS.indexOf(d.view) + 1) % VIEWS.length]; d.face(); return d.view; },
      setCrew(name) { return r.setCrew(name); },
      looks(as) { const V = K.views[as || (inside() ? 'seat' : 'outside')], a = d.cam ? d.cam.aspect : (global.innerWidth || 1) / (global.innerHeight || 1); return V.tall && a < spec.views.tallUnder ? { ...V, ...V.tall } : V; },
      face() { const V = d.looks(d.view); you.yaw = yawOf(r.psi) + (V.yawDeg || 0) * DEG; you.pitch = (V.pitchDeg || 0) * DEG; },
      /** Is it the glass you look through (the hatch is shut), and is your eye under the water? */
      glass: () => deep && inside() && r.s.lid === 1, get under() { return !!below && !!d.cam && d.cam.position.y < seaY; },
      /** The light under the water, over whatever the sky has just set (docs/js/world.js). True while your eye is below. */
      water(scene, lights) { /* the water is seen from above only, so an eye just under it goes a hand's breadth down, clear of the roof */ if (d.under) d.cam.position.y = Math.min(d.cam.position.y, seaY - 0.06); return below ? below.look(scene, lights, d.under ? d.cam : null) : false; },
      /** How dark it is where she lies, for her own lamps: 0 in daylight, 1 far down. */
      gloom: () => (deep ? clamp((r.deep - 0.5) / 2.5, 0, 1) : 0),
      step(dt) {
        const was = yawOf(r.psi); r.step(dt); d.t = (d.t || 0) + dt; const yaw = yawOf(r.psi); if (o.kind !== 'sled') you.yaw += wrap(yaw - was);
        place(dt, yaw); works(dt);
        for (const id of r.heard.splice(0)) say(id);
        man(dt); mess(dt); if (land) land.lay(Math.floor(-o.fig.position.z / HEX - 0.5), o.out); if (o.water && o.water.mesh) { o.water.mesh.offset.y -= dt * 0.012; o.water.mesh.offset.x += dt * 0.007; }
        if (deep) { const go = r.deep > spec.undersea.eyeUnderM ? 1 : -1; d.sunk = clamp((d.sunk || 0) + (go * dt) / spec.undersea.eyeS, 0, 1); } if (below) below.step(dt, o.fig.position, d.cam);
        const e = seat(); you.x = e.x; you.z = e.z;
      },
      update() {},
      camera,
      say: () => advice(r),
      dispose() {
        v.helm = null; if (d.cam) { d.cam.fov = d.fov; d.cam.updateProjectionMatrix(); } if (d.driver && d.driver.parent) d.driver.parent.remove(d.driver); if (v.men) for (const q of v.men) q.visible = true;
        if (land) land.dispose(); if (below) below.dispose(); for (const p of [foam, smoke, bubbles]) if (p) p.dispose(); for (const f of made) f();
      },
    };
    function place(dt, yaw) {
      const p = world(r.u, r.w), F = o.fig;
      if (rail) { const a = pr.at(p.z), b = pr.at(p.z - way * K.lengthM); F.position.set(p.x, mix(a, b, 0.08), p.z); F.rotation.set(Math.atan2(b - a, K.lengthM), o.out ? Math.PI : 0, 0); d.yaw = F.rotation.y; return; }
      if (boat) { F.position.set(p.x, seaY - r.deep, p.z); F.rotation.set(0, yaw, 0); d.yaw = yaw; return; }
      /* the sled: every dog stands where the lead dog's way had it, and the sled at the back of that */
      if (!trail.length || Math.hypot(trail[0].x - p.x, trail[0].z - p.z) > 0.25) { trail.unshift({ x: p.x, z: p.z }); if (trail.length > 90) trail.pop(); }
      const back = (n) => {
        let a = p, left = n; for (const b of trail) { const l = Math.hypot(a.x - b.x, a.z - b.z); if (l >= left && l > 1e-6) return { x: mix(a.x, b.x, left / l), z: mix(a.z, b.z, left / l), dx: a.x - b.x, dz: a.z - b.z }; left -= l; a = b; }
        const s = trail[trail.length - 1], q = trail.length > 1 ? trail[trail.length - 2] : { x: s.x - way * Math.sin(r.psi), z: s.z + way * Math.cos(r.psi) }, l = Math.hypot(q.x - s.x, q.z - s.z) || 1, ux = (q.x - s.x) / l, uz = (q.z - s.z) / l; return { x: s.x - ux * left, z: s.z - uz * left, dx: ux, dz: uz };
      };
      const N = K.noseM, sl = back(N), a2 = back(N - 1.4), b2 = back(N + 1.4), sy = Math.atan2(a2.x - b2.x, a2.z - b2.z), lift = K.liftM, y = H(sl.x, sl.z) + lift; d.yaw = sy;
      F.position.set(sl.x + Math.sin(sy) * N, y, sl.z + Math.cos(sy) * N); F.rotation.set(0, sy, 0); const tilt = Math.atan2(H(a2.x, a2.z) - H(b2.x, b2.z), 2.8);
      if (v.model) v.model.rotation.x += (-tilt - v.model.rotation.x) * Math.min(1, dt / 0.3);
      if (v.spots && v.body) { const c = Math.cos(sy), s = Math.sin(sy); v.spots.forEach((q, i) => { const at = back(N - q.z), h = Math.atan2(at.dx, at.dz), wx = at.x + Math.cos(h) * q.x, wz = at.z - Math.sin(h) * q.x, ex = wx - sl.x, ez = wz - sl.z, t = v.team[i]; t.position.set(ex * c - ez * s, H(wx, wz) + lift - y, ex * s + ez * c); t.rotation.y = wrap(h - sy); }); v.lash(); }
      you.yaw += d.was === undefined ? 0 : wrap(sy - d.was); d.was = sy;
    }
    /** The working parts, told what your hands are doing. */
    function works(dt) {
      if (rail) v.helm = { brake: r.c.brake, ring: Math.max(0, r.c.bell) };
      if (boat) v.helm = { left: r.sides[0], right: r.sides[1], rudder: clamp(-r.turn * 3, -0.5, 0.5), roll: r.turn * K.heel };
      if (o.kind === 'sail') { const m = r.s; Object.assign(v.helm, { sail: m.l, trim: r.c.trim, fit: m.fit, rudder: m.w * 0.55, roll: K.lean * m.best * m.fit * Math.max(0, m.l) - r.turn * K.heel }); }
      if (deep) { const D = K.dive; Object.assign(v.helm, { deep: r.deep, lid: r.s.lid, pitch: clamp(r.s.vs * D.nose, -0.3, 0.3), planes: clamp(r.s.vs * 0.7, -0.45, 0.45) }); v.sea = 1 - 0.8 * clamp(r.deep / 2, 0, 1); if (o.kind === 'screw') v.helm.rudder = -r.s.w * 0.5; }
      if (o.kind === 'sled') { v.helm = { crouch: r.c.brake ? 0.45 : 0.15 }; const b = node('brake'); if (b) b.rotation.x = (r.c.brake ? 0.5 : 0); }
      global.VehicleForm.animate(o.vehicle, dt, r.v);
    }
    const inside = () => d.view !== 'outside' && !!v.model;
    /** A boom that swings over the helm (`duck`): you stand on the side the sail is not, and duck under it as it comes across. How far to the left you are, and how far down. */
    function across(dt) {
      const Q = K.duck, t = r.c.trim; if (d.side === undefined) d.side = d.sideTo = 1; if (Math.abs(t) > Q.overAt) d.sideTo = Math.sign(t); d.side += clamp(d.sideTo - d.side, (-dt * 2) / Q.stepS, (dt * 2) / Q.stepS);
      return [d.side * Q.sideM, -Q.downM * ease(1 - Math.abs(d.side))];
    }
    /** You at your place, seen from outside; the pump cart's two are its own. */
    function man(dt) {
      if (rail) { if (v.men && v.men[1]) v.men[1].visible = !inside(); return; }
      const q = node(K.seat), A = K.seatAt, step = K.duck ? across(dt) : null; if (!q || !o.driver) return;
      if (!d.driver) { d.driver = o.driver; d.driver.position.copy(q.position); if (A) d.driver.position.add(tmp.set(...A)); d.driverY = d.driver.position.y; d.driver.rotation.set(0, 0, 0); q.parent.add(d.driver); }
      if (deep) d.driver.position.y = d.driverY - 1.5 * ease(clamp(r.s.lid * 1.5, 0, 1));      // down the hatch before it shuts
      if (step) { const [x, y] = step; d.driver.position.x = q.position.x + K.seatAt[0] + x; d.driver.rotation.x = -y / K.duck.downM * K.duck.bowDeg * DEG; }
      d.driver.visible = !inside() && !(deep && r.s.lid > 0.7); const b = d.driver.userData.body; if (!d.driver.visible || !b) return;
      if (o.kind === 'sled') global.Runabouts.loose(b); global.TownLife.animate(b, { walking: false }, dt); if (o.kind === 'sled') global.Runabouts.stand(THREE, o.vehicle, b);
    }
    function mess(dt) {
      if (foam) {
        const s = Math.abs(r.v); d.foam = (d.foam || 0) + dt * (o.kind === 'sled' ? s * 1.6 : 0);
        if (o.kind === 'sled' && v.model) while (d.foam > 1) { d.foam -= 1; foam.add(v.model.localToWorld(tmp.set((Math.random() < 0.5 ? -1 : 1) * 0.3, 0.05, r.c.brake ? -1.2 : -0.9)), 0, 0, r.c.brake ? 1.7 : 1); }
        if (boat && v.model) {
          o.fig.updateMatrixWorld(true); const back = [-Math.sin(d.yaw), -Math.cos(d.yaw)];
          if (o.kind === 'paddles') r.sides.forEach((q, i) => { const f = (d[`w${i}`] = (d[`w${i}`] || 0) + Math.abs(q) * dt * 1.7); if (f > 1) { d[`w${i}`] = 0; const m = node(i ? 'churn-right' : 'churn-left'); if (m) { m.getWorldPosition(tmp); tmp.y = seaY + 0.05; foam.add(tmp, back[0] * q * 0.35, back[1] * q * 0.35, 1.3); } } });
          else if (deep) under(dt, s, back);
          else if (o.kind === 'sail') { d.bow = (d.bow || 0) + s * dt * 1.5; if (d.bow > 1) { d.bow = 0; for (const k of [-1, 1]) { v.model.localToWorld(tmp.set(k * K.beamM * 0.2, 0, K.halfLongM * K.bowAt)); tmp.y = seaY + 0.05; foam.add(tmp, Math.cos(d.yaw) * k * s * 0.22, -Math.sin(d.yaw) * k * s * 0.22, 0.85); } } }
          else r.sides.forEach((q, i) => { const st = r.s.beat % 1, on = Math.abs(q) > 0.3 && st < 0.42; if (on && !d[`o${i}`]) for (let k = 0; k < 7; k++) { v.model.localToWorld(tmp.set((i ? -1 : 1) * 4.6, 0, 5.2 - k * 1.55)); tmp.y = seaY + 0.05; foam.add(tmp, 0, 0, 0.55); } d[`o${i}`] = on; });
          d.wake = (d.wake || 0) + (r.deep > 1 ? 0 : s * dt * 0.8); if (d.wake > 1) { d.wake = 0; v.model.localToWorld(tmp.set((Math.random() - 0.5) * (o.kind === 'sail' ? K.beamM * 0.55 : 1.6), 0, -K.halfLongM)); tmp.y = seaY + 0.04; foam.add(tmp, 0, 0, 1.2); }
        }
        foam.step(dt); if (bubbles) bubbles.step(dt);
      }
      if (smoke && !(deep && r.s.lid > 0)) { const f = node('funnel'), k = 0.35 + (Math.abs(r.sides[0]) + Math.abs(r.sides[1])) * 0.35; d.smoke = (d.smoke || 0) + dt * (1 + k * 2.4); if (f && d.smoke > 1) { d.smoke = 0; f.getWorldPosition(tmp); smoke.add(tmp, inside() ? way * (K.boiler ? 4 : 2.4) : 0.5, 0.2, (0.6 + k * 0.4) * (inside() ? (K.boiler ? 0.28 : 0.45) : 1)); } smoke.step(dt, K.boiler && d.cam ? d.cam.position : null); } else if (smoke) smoke.step(dt);
    }
    /** Round a submarine: splashes off the blades while they are out of the water, and air wherever it gets away below. */
    function under(dt, s, back) {
      const at = (x, y, z) => v.model.localToWorld(tmp.set(x, y, z)), air = (k) => { if (tmp.y < seaY - 0.1) bubbles.add(tmp, (Math.random() - 0.5) * 0.3, (Math.random() - 0.5) * 0.3, k); }, rnd = Math.random;
      if (o.kind === 'sculls') r.sides.forEach((q, i) => {
        const on = Math.abs(q) > 0.3 && r.s.beat % 1 < 0.42; if (on && !d[`o${i}`]) for (let k = 0; k < 6; k++) { at((i ? -1 : 1) * 2.3, -0.75, 2.2 - k * 0.88); if (r.deep > 1) { if (rnd() < 0.6) air(0.6 + rnd() * 0.6); } else { tmp.y = seaY + 0.05; foam.add(tmp, 0, 0, 0.32); } } d[`o${i}`] = on;
      });
      else { d.wash = (d.wash || 0) + Math.abs(r.sides[0]) * dt * 2.2; while (d.wash > 1) { d.wash -= 1; at((rnd() - 0.5) * 0.7, 0.42 + (rnd() - 0.5) * 0.7, -5.7); if (r.deep > 0.9) air(0.5 + rnd() * 0.8); else { tmp.y = seaY + 0.05; foam.add(tmp, back[0] * 0.6, back[1] * 0.6, 0.6); } } }
      /* going down and coming up she spills air all along her back */
      const spill = r.deep > 0.02 && r.deep < K.dive.spillM ? Math.abs(r.s.vs) : 0; d.spill = (d.spill || 0) + dt * (spill * 34 + (r.deep > 1 ? 1.6 : 0)); while (d.spill > 1) { d.spill -= 1; const z = spill ? (rnd() - 0.5) * K.halfLongM * 1.8 : (o.kind === 'screw' ? -0.1 : 2.27); at((rnd() - 0.5) * (spill ? 2.4 : 0.3), K.dive.topM * (spill ? 0.8 : 1), z); if (tmp.y < seaY - 0.1) air(0.6 + rnd()); else { tmp.y = seaY + 0.05; foam.add(tmp, 0, 0, 0.5); } }
    }
    function say(what) { const s = (S[o.kind] || {})[what] || S[what]; if (!s || !o.sound) return; if (s.everyS && d.t - ((d.last = d.last || {})[what] === undefined ? -9 : d.last[what]) < s.everyS) return; (d.last = d.last || {})[what] = d.t; o.sound(s.voice, { x: o.fig.position.x, z: o.fig.position.z, moving: true, gain: (s.gain || 1) * (d.view === 'outside' ? 1 : S.onBoard), pitch: s.pitch }); }
    /** Where your eyes are: at your place aboard, or the middle of the thing when you look from outside. */
    function seat() {
      const V = d.looks(), q = inside() ? node(d.glass() ? K.dive.glass : K.seat) : null; o.fig.updateMatrixWorld(true);
      if (q && d.glass()) return q.parent.localToWorld(tmp.copy(q.position).add(new V3(...K.dive.glassAt)));
      if (q && K.duck) { const [x, y] = across(0); return q.parent.localToWorld(tmp.copy(q.position).add(new V3(K.seatAt[0] + x, K.seatAt[1] + V.eyeM + y, K.seatAt[2] - (V.backM || 0)))); }
      if (q && K.seatAt) return q.parent.localToWorld(tmp.copy(q.position).add(new V3(K.seatAt[0] - (V.rightM || 0), K.seatAt[1] + V.eyeM - 1.3 * ease(r.s.lid || 0), K.seatAt[2] - (V.backM || 0))));
      if (q) return q.parent.localToWorld(tmp.copy(q.position).add(new V3(V.rightM ? -V.rightM : 0, V.eyeM, -(V.backM || 0))));
      return o.fig.localToWorld(tmp.set(0, V.upM || 0, V.midM === undefined ? 0 : V.midM));
    }
    function camera(cam) {
      const p = seat().clone(), V = d.looks(), dir = new V3(Math.sin(you.yaw) * Math.cos(you.pitch), Math.sin(you.pitch), Math.cos(you.yaw) * Math.cos(you.pitch)), at = inside();
      cam.position.copy(p); if (!at) {
        /* between the platforms there is no room beside the line: there the view keeps close behind, and swings out once clear */
        const P = V.platform, tight = P ? 1 - ease(clamp((Math.min(Math.max(0, r.u), Math.abs(r.togo())) - P.reachM) / P.easeM, 0, 1)) : 0;
        if (tight > 0) { const flat = Math.hypot(dir.x, dir.z), most = V.awayM * flat * (1 - tight) + P.clearM * tight, x = clamp(-dir.x * V.awayM, -most, most), z = Math.sqrt(Math.max(0, (V.awayM * flat) ** 2 - x * x)) * (dir.z > 0 ? -1 : 1); dir.set(-x / V.awayM, dir.y, -z / V.awayM); }
        cam.position.addScaledVector(dir, -V.awayM); const y = cam.position.y, floor = H(cam.position.x, cam.position.z) + 0.7, over = Math.max(y, floor, (boat ? seaY : -99) + 0.7);
        /* the watcher goes under with her, and comes up again after her */
        cam.position.y = d.sunk ? mix(over, Math.max(Math.min(y, seaY - 0.5), Math.min(floor, over)), ease(d.sunk)) : over; }
      cam.lookAt(cam.position.clone().add(dir)); const W = spec.views, wide = at ? Math.min(W.tallestDeg, 2 * Math.atan(Math.tan(W.widthDeg * DEG / 2) / cam.aspect) / DEG) : 0; d.fov = d.fov || cam.fov; const f = Math.max(d.fov, wide); if (Math.abs(cam.fov - f) > 0.01) { cam.fov = f; cam.updateProjectionMatrix(); } d.cam = cam;
    }
    o.fig.rotation.order = 'YXZ'; if (o.kind === 'sled') for (let i = 1; i < 60; i++) { const q = world(r.u - i * 0.25, r.w); trail.push({ x: q.x, z: q.z }); }
    d.H = H; place(0, yawOf(0)); works(0); d.face();
    return d;
  }

  global.Rove = { on, kindOf, kitOf, wet, dives, channelOf, deepOf, run, stage, advice, CREWS, VIEWS };
})(typeof window !== 'undefined' ? window : globalThis);
