/**
 * The 3D world's music: public-domain recordings (data/music.json), played
 * through the 'music' channel of the one mixer (docs/js/soundkit.js), with the
 * mood following what is going on. This is the one place in the world's sound
 * that plays recordings rather than making its sound in the page: a symphony
 * cannot be made from oscillators, and every file is in the public domain.
 *
 * What the game is doing is read as SIGNALS - named yes/no questions about the
 * table and the scene, most of them the tutorial's own call-out tests
 * (Tutorial.WHEN), so music and call-outs cannot disagree about whether a card
 * is waiting. data/music.json lists the moods in order; the first one any of
 * whose signals holds is the mood. How the music follows it:
 *
 *   - a mood that CUTS (danger, sorrow, something needs you) fades in within a
 *     second or two, and fades out a few seconds after it stops holding;
 *   - any other change waits for the tune playing to end (or waitAtMostS), so
 *     walking from the stall to the harbour never chops a tune in half;
 *   - between two tunes of one mood there is a rest of silence;
 *   - every recording is brought to one loudness (its measured LUFS), then the
 *     mood sets the TONE - how loud and how bright (a low-pass filter: night
 *     and grief are darker) - and rain and walls round you darken it further.
 *
 *   const m = Music.create();          // the page's kit, the page's clock
 *   m.update(dt, c)                    // c = { D, E, t, s, tw, me, glass, dayOver, heard, scene, dayAge, mem }
 *   m.state()                          // { mood, track, playing, at (seconds into the tune), rest, pending }
 *   Music.pick(M, c)                   // the mood c is in (pure: checks use it)
 *   Music.SIGNALS                      // id -> (c, M) => bool - validate-data reads the names off this
 */
(function (global) {
  'use strict';

  const SPEC = () => (global.GameData && global.GameData.raw && global.GameData.raw.music) || (global.GAME_DATA && global.GAME_DATA.music) || null;
  const rnd = (a, b) => a + Math.random() * (b - a);
  const W = () => (global.Tutorial && global.Tutorial.WHEN) || {};
  const ask = (id, c) => { try { return !!(W()[id] && c.tw && W()[id](c)); } catch (e) { return false; } };
  const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

  /** Every question the moods may ask. c.heard is the world's sound scene (view.heard()); c.scene the event card's weather today. */
  const SIGNALS = {
    always: () => true,
    dangerScene: (c, M) => !!c.scene && M.shaping.dangerScenes.includes(c.scene),
    lairNear: (c, M) => !!(c.heard && c.heard.you && (c.heard.finds || []).some((f) => f.kind === 'lair' && dist(c.heard.you, f) < M.shaping.lairWithinM)),
    riot: (c) => !!c.tw && c.tw.unrest > 0 && c.tw.unrest >= c.D.rules.population.starvation.unrestToRiot,
    hallDown: (c) => ask('noHall', c),
    /** less in the larder than the town eats tonight - and either nothing at all, or the day nearly out with no time left to fix it */
    hungry: (c) => {
      if (!ask('hungry', c)) return false;
      const l = global.Tutorial.larder(c.D, c.tw);
      return l.held === 0 || (c.glass !== null && c.glass !== undefined && c.glass < 0.35);
    },
    cardAsks: (c) => ask('cardAsks', c),
    unrestHigh: (c) => ask('unrestHigh', c),
    sandLow: (c) => ask('sandLow', c),
    lastRound: (c) => ask('lastRound', c),
    dawn: (c, M) => !!c.t && c.t.phase === 'actions' && c.dayAge !== null && c.dayAge !== undefined && c.dayAge < M.shaping.dawnS,
    away: (c) => ask('away', c),
    onTheRoad: (c, M) => !!(c.heard && c.heard.underfoot === 'road' && c.heard.you && Math.hypot(c.heard.you.x, c.heard.you.z) > M.shaping.roadFromM),
    harbour: (c) => !!(c.heard && c.heard.port && !c.heard.inside),
    night: (c) => !!((c.heard && (c.heard.night || 0) > 0.5) || (c.t && c.t.phase !== 'actions' && c.t.phase !== 'over')),
    /** you are inside a cathedral whose organ plays (docs/js/cathedral.js; the world's sound scene says so) */
    organ: (c) => !!(c.heard && c.heard.organ),
    market: (c, M) => !!(c.heard && c.heard.market && c.heard.you && !c.heard.inside && (c.heard.night || 0) < 0.5 && dist(c.heard.you, c.heard.market) < M.shaping.marketWithinM),
  };

  /** The mood the game is in: the first, in data order, any of whose signals holds. */
  function pick(M, c) {
    for (const m of M.moods) if (m.when.some((w) => SIGNALS[w] && SIGNALS[w](c, M))) return m;
    return M.moods[M.moods.length - 1];
  }

  /** A track's gain to bring it to the target loudness, never boosted past maxBoostDb. */
  function level(M, tr) {
    const db = Math.min(M.shaping.maxBoostDb, M.shaping.targetLufs - (tr.lufs === undefined ? M.shaping.targetLufs : tr.lufs));
    return Math.pow(10, db / 20);
  }

  function create(opt) {
    opt = opt || {};
    const M = opt.spec || SPEC();
    if (!M) return null;
    const base = opt.base || '../world/music/';
    const byId = new Map(M.tracks.map((x) => [x.id, x]));
    let K = null, tone = null;
    const decks = [];
    let cur = null;          // { mood, track, deck, ended }
    let rest = 0, pending = null, pendingFor = 0, last = {}, heldFor = 0;

    function kit() {
      if (K) return K;
      K = opt.kit || (global.SoundKit && global.SoundKit.get());
      if (!K) return null;
      const c = K.ctx, lp = c.createBiquadFilter(), g = c.createGain();
      lp.type = 'lowpass'; lp.frequency.value = 14000; lp.Q.value = 0.5; g.gain.value = 0.8;
      lp.connect(g); g.connect(K.bus('music'));
      tone = { lp, g };
      for (let i = 0; i < 2; i++) {
        const el = new global.Audio(); el.preload = 'none'; el.crossOrigin = 'anonymous';
        const src = c.createMediaElementSource(el), dg = c.createGain(); dg.gain.value = 0;
        src.connect(dg); dg.connect(lp);
        const d = { el, gain: dg, busy: false };
        el.addEventListener('ended', () => { if (cur && cur.deck === d) { cur.ended = true; rest = rnd(cur.mood.restS[0], cur.mood.restS[1]); } d.busy = false; });
        el.addEventListener('error', () => { if (cur && cur.deck === d) { cur.ended = true; rest = 5; } d.busy = false; });
        decks.push(d);
      }
      return K;
    }

    /** The next tune of a mood: not the one it played last, when it has another. */
    function nextOf(mood) {
      const list = mood.tracks.filter((id) => byId.has(id));
      const fresh = list.length > 1 ? list.filter((id) => id !== last[mood.id]) : list;
      const id = fresh[Math.floor(Math.random() * fresh.length)];
      last[mood.id] = id;
      return byId.get(id);
    }

    function fadeOut(d) {
      const t = K.ctx.currentTime;
      d.gain.gain.cancelScheduledValues(t); d.gain.gain.setValueAtTime(d.gain.gain.value, t);
      d.gain.gain.linearRampToValueAtTime(0, t + M.shaping.fadeS);
      /* paused once faded, unless it has been picked up again since */
      setTimeout(() => { if (!cur || cur.deck !== d) { d.el.pause(); d.busy = false; } }, M.shaping.fadeS * 1000 + 100);
    }

    /** Start `mood` on the free deck, fading the one playing out over the same seconds. */
    function play(mood) {
      /* the tune playing is one of the new mood's own: it carries on, and only the tone moves */
      if (cur && !cur.ended && mood.tracks.includes(cur.track.id)) { cur.mood = mood; heldFor = 0; return; }
      const tr = nextOf(mood);
      if (!tr) return;
      const d = decks.find((x) => !cur || x !== cur.deck) || decks[0];
      if (cur && !cur.ended) fadeOut(cur.deck);
      d.busy = true;
      d.el.src = `${base}${tr.id}.webm`;
      d.el.currentTime = 0;
      const t = K.ctx.currentTime;
      d.gain.gain.cancelScheduledValues(t); d.gain.gain.setValueAtTime(0, t);
      d.gain.gain.linearRampToValueAtTime(level(M, tr), t + M.shaping.fadeS);
      const p = d.el.play(); if (p && p.catch) p.catch(() => { if (cur && cur.deck === d) { cur.ended = true; rest = 5; } });
      cur = { mood, track: tr, deck: d, ended: false };
      rest = 0; heldFor = 0;
    }

    function silence() {
      for (const d of decks) { d.el.pause(); d.gain.gain.value = 0; d.busy = false; }
      cur = null; rest = 0;
    }

    function update(dt, c) {
      if (!kit()) return;
      const vol = global.SoundKit ? global.SoundKit.volumes() : { music: 1, master: 1 };
      /* turned all the way down: stop, and fetch nothing */
      if (!vol.music || !vol.master) { if (cur) silence(); return; }
      const want = pick(M, c);
      heldFor += dt;
      if (cur && want.id === cur.mood.id) { pending = null; pendingFor = 0; }
      else if (!pending || pending.id !== want.id) { pending = want; pendingFor = 0; }
      else pendingFor += dt;

      if (!cur) { if (rest > 0) rest -= dt; else play(want); }
      else if (pending) {
        const S = M.shaping, soon = pendingFor >= S.settleS;
        const go = (pending.cuts && pendingFor >= S.cutAfterS) || (cur.mood.cuts && soon) || (soon && (cur.ended || pendingFor >= S.waitAtMostS));
        if (go) play(pending);
      } else if (cur.ended) {
        if (rest > 0) rest -= dt; else play(cur.mood);
      }

      /* the tone: the mood's own, darkened and quietened by the rain and by walls */
      if (tone && cur) {
        const S = M.shaping, h = c.heard || {}, wet = (h.weather && h.weather.rain) || 0;
        let gain = cur.mood.tone.gain, hz = cur.mood.tone.lowpassHz;
        if (wet >= S.rain.atLeast) { gain *= S.rain.gain; hz = Math.min(hz, S.rain.lowpassHz); }
        if (h.inside && cur.mood.tone.walls !== false) { gain *= S.inside.gain; hz = Math.min(hz, S.inside.lowpassHz); }
        const t = K.ctx.currentTime, k = S.glideS / 3;
        tone.g.gain.setTargetAtTime(gain, t, k);
        tone.lp.frequency.setTargetAtTime(hz, t, k);
      }
    }

    function state() {
      return { mood: cur ? cur.mood.id : null, track: cur ? cur.track.id : null, playing: !!(cur && !cur.ended), at: cur ? cur.deck.el.currentTime : 0, rest: Math.max(0, rest), pending: pending ? pending.id : null };
    }

    return { update, state, silence };
  }

  global.Music = { create, pick, level, SIGNALS };
})(typeof window !== 'undefined' ? window : globalThis);
