/**
 * The page's one sound system: one AudioContext, one bit of noise every voice
 * is cut from, and one mixer - a channel per kind of sound (data/sound.json
 * channels), each with its own volume, all into a master. The weather, the
 * world and the page's own buttons all play through it, so one slider can
 * quieten any of them and nothing opens a second context.
 *
 * A browser will not play sound until the reader has pressed something, so
 * the context is made on the first press and everything is silent until then.
 * The reader's volumes are kept in this browser (a convenience: if the storage
 * is not there, the data's own volumes are used).
 *
 *   const K = SoundKit.get();       // null until there is a context
 *   K.bus('animals')                // the channel's input
 *   SoundKit.volume('animals', 0.5) // set, and keep
 *   SoundKit.volumes()              // { master, weather, animals, ... }
 *   SoundKit.onReady(fn)            // fn(K) once there is a context
 */
(function (global) {
  'use strict';

  const KEEP = 'game1.world.mix';
  /* real recordings (data/recordings.json): docs/world/sounds/<id>.mp3, found beside this script */
  const RECS = () => (global.GameData && global.GameData.raw && global.GameData.raw.recordings) || (global.GAME_DATA && global.GAME_DATA.recordings) || null;
  const SCRIPT = global.document && global.document.currentScript && global.document.currentScript.src;
  const BASE = SCRIPT ? new URL('../world/sounds/', SCRIPT).href : 'sounds/';
  const keyOf = (r) => r.voice || r.weather;
  const spec = () => (global.GameData && global.GameData.raw && global.GameData.raw.sound) || (global.GAME_DATA && global.GAME_DATA.sound) || null;
  let K = null;
  const waiting = [];

  function defaults() {
    const S = spec(), v = { master: S ? S.master : 0.9 };
    for (const c of (S ? S.channels : [])) v[c.id] = c.volume;
    if (!S) Object.assign(v, { weather: 0.8, animals: 0.8, places: 0.7, you: 0.8, buttons: 0.6 });
    return v;
  }
  function kept() {
    let mine = {};
    try { mine = JSON.parse(global.localStorage.getItem(KEEP) || '{}') || {}; } catch (e) { /* none kept */ }
    return Object.assign(defaults(), mine);
  }
  let vols = kept();

  /** A few seconds of soft (pink-ish) noise: the stuff every hiss, crunch and splash is cut from. */
  function pinkNoise(ctx, seconds) {
    const len = Math.floor(ctx.sampleRate * seconds), b = ctx.createBuffer(1, len, ctx.sampleRate), d = b.getChannelData(0);
    let b0 = 0, b1 = 0, b2 = 0;
    for (let i = 0; i < len; i++) {
      const w = Math.random() * 2 - 1;
      b0 = 0.99765 * b0 + w * 0.099; b1 = 0.963 * b1 + w * 0.2965; b2 = 0.57 * b2 + w * 1.0526;
      d[i] = (b0 + b1 + b2 + w * 0.1848) * 0.2;
    }
    return b;
  }
  function whiteNoise(ctx, seconds) {
    const len = Math.floor(ctx.sampleRate * seconds), b = ctx.createBuffer(1, len, ctx.sampleRate), d = b.getChannelData(0);
    for (let i = 0; i < len; i++) d[i] = Math.random() * 2 - 1;
    return b;
  }

  /**
   * The kit round an existing context - the page's, or an OfflineAudioContext
   * a proof renders into. Buses: each channel -> master -> destination.
   */
  function kitFor(ctx, o) {
    o = o || {};
    const master = ctx.createGain(); master.gain.value = o.flat ? 1 : vols.master;
    /* a gentle limiter so a crowd of voices never clips */
    const lim = ctx.createDynamicsCompressor();
    lim.threshold.value = -10; lim.knee.value = 8; lim.ratio.value = 6; lim.attack.value = 0.004; lim.release.value = 0.25;
    master.connect(lim); lim.connect(ctx.destination);
    const buses = {};
    const names = ['weather', 'animals', 'places', 'you', 'buttons'].concat((spec() ? spec().channels.map((c) => c.id) : []));
    for (const id of names) {
      if (buses[id]) continue;
      const g = ctx.createGain(); g.gain.value = o.flat ? 1 : (vols[id] !== undefined ? vols[id] : 0.8); g.connect(master); buses[id] = g;
    }
    /*
     * Recordings, loaded the first time each is asked for, never before: the page
     * does not download a sound it never plays. Until one has arrived, or if it
     * will not load, the asker gets null and makes its own.
     */
    const bufs = new Map(), last = new Map();
    function load(r) {
      if (bufs.has(r.id)) return Promise.resolve(bufs.get(r.id));
      const p = fetch(BASE + r.id + '.mp3')
        .then((res) => { if (!res.ok) throw new Error(res.status); return res.arrayBuffer(); })
        .then((ab) => new Promise((ok, no) => ctx.decodeAudioData(ab, ok, no)))
        .then((b) => { bufs.set(r.id, b); return b; })
        .catch(() => { bufs.set(r.id, null); return null; });
      bufs.set(r.id, p);
      return p;
    }
    const recsOf = (key) => { const R = RECS(); return R ? (R.recordings || []).filter((r) => keyOf(r) === key) : []; };
    function recording(key) {
      const list = recsOf(key);
      if (!list.length) return null;
      list.forEach(load);
      const ready = list.filter((r) => bufs.get(r.id) instanceof AudioBuffer);
      if (!ready.length) return null;
      const fresh = ready.length > 1 ? ready.filter((r) => r.id !== last.get(key)) : ready;
      const r = fresh[Math.floor(Math.random() * fresh.length)];
      last.set(key, r.id);
      return { rec: r, buf: bufs.get(r.id) };
    }
    return {
      ctx, master, buses,
      /** A real recording of this voice or weather, picked afresh each time; null if there is none, or none loaded yet. */
      recording,
      /** Load these keys' recordings now (a proof, or the weather, which must not start on noise and swap). */
      preload: (keys) => Promise.all(keys.flatMap((k) => recsOf(k).map(load))),
      hasRecordings: (key) => recsOf(key).length > 0,
      noise: pinkNoise(ctx, 4),
      white: whiteNoise(ctx, 2),
      bus: (id) => buses[id] || buses.places,
      set(id, v) {
        const p = id === 'master' ? master.gain : buses[id] && buses[id].gain;
        if (p) p.setTargetAtTime(v, ctx.currentTime, 0.05);
      },
    };
  }

  function start() {
    if (K) { if (K.ctx.state === 'suspended') K.ctx.resume(); return K; }
    const AC = global.AudioContext || global.webkitAudioContext;
    if (!AC) return null;
    try { K = kitFor(new AC()); } catch (e) { return null; }
    while (waiting.length) { try { waiting.shift()(K); } catch (e) { /* one voice's trouble is not the page's */ } }
    return K;
  }
  if (global.addEventListener) {
    global.addEventListener('pointerdown', start, true);
    global.addEventListener('keydown', start, true);
  }

  global.SoundKit = {
    get: () => K,
    start,
    kitFor,
    onReady(fn) { if (K) fn(K); else waiting.push(fn); },
    volumes: () => Object.assign({}, vols),
    defaults,
    volume(id, v) {
      vols[id] = Math.max(0, Math.min(1, Number(v)));
      try { global.localStorage.setItem(KEEP, JSON.stringify(vols)); } catch (e) { /* lasts as long as the tab */ }
      if (K) K.set(id, vols[id]);
    },
    reset() { try { global.localStorage.removeItem(KEEP); } catch (e) { /* nothing kept */ } vols = defaults(); if (K) for (const [id, v] of Object.entries(vols)) K.set(id, v); },
  };
})(typeof window !== 'undefined' ? window : globalThis);
