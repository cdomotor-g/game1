/**
 * How the 3D page's controls look: three skins over one page.
 *
 * The page (docs/world/index.html) builds its bar, panels, prompt and toast
 * once, with plain classes; docs/world/looks.css dresses them three ways, one
 * per `look-<id>` class on <body>. This file owns the choice (kept in this
 * browser, Harbour Brass unless the reader picks another), the small drawn
 * icons every look shares, the clicks the controls make, and the thumb-stick
 * the Cosy Pop look walks with. Nothing here touches the game: a look is how
 * the controls are drawn, never what they do.
 */
(function (global) {
  'use strict';
  const KEY = 'game1.world.look';
  const LOOKS = [
    { id: 'brass', name: 'Harbour Brass', note: 'navy plates, brass dials, a sea chart for every sheet' },
    { id: 'table', name: 'On the Table', note: 'the board game itself: chits in a wooden tray, sheets as cards' },
    { id: 'pop', name: 'Cosy Pop', note: 'soft, round and bright, with a thumb-stick to walk' },
  ];
  const DEFAULT = 'brass';

  /* steer: how the pad walks. 'steer' is the one-thumb steering stick (drag up to walk, sideways to turn);
     'step' is the four arrows (sideways steps), with a drag on the picture to turn. Unset, a touch screen steers.
     side: which bottom corner the pad stands in, so a left- or right-handed thumb reaches it; unset, each look's own
     corner, and a steering pad the right one. */
  let prefs = { look: DEFAULT, sound: true, steer: null, side: null };
  try { prefs = Object.assign(prefs, JSON.parse(global.localStorage.getItem(KEY) || '{}')); } catch (e) { /* private window: the defaults */ }
  if (!LOOKS.some((l) => l.id === prefs.look)) prefs.look = DEFAULT;
  const keep = () => { try { global.localStorage.setItem(KEY, JSON.stringify(prefs)); } catch (e) { /* lasts as long as the tab */ } };

  /* ---- icons: 24-unit line drawings in currentColor, so each look inks them its own colour */
  const P = {
    round: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7v5l3.5 2"/>',
    hours: '<path d="M6 3h12M6 21h12M7.5 3c0 6 4.5 6.5 4.5 9s-4.5 3-4.5 9M16.5 3c0 6-4.5 6.5-4.5 9s4.5 3 4.5 9"/>',
    coin: '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="5" stroke-dasharray="2 2"/>',
    workers: '<circle cx="9" cy="8" r="3"/><path d="M3.5 20c0-5 2.5-7.5 5.5-7.5s5.5 2.5 5.5 7.5"/><circle cx="16.5" cy="9" r="2.4"/><path d="M15.5 13.2c3.2-.4 5 2 5 6.8"/>',
    unrest: '<path d="M12 3l9.5 17h-19z"/><path d="M12 10v4.5M12 17.2v.3"/>',
    score: '<path d="M12 2.8l2.8 6 6.4.6-4.9 4.3 1.5 6.4L12 16.8l-5.8 3.3 1.5-6.4-4.9-4.3 6.4-.6z"/>',
    town: '<path d="M3.5 20.5V10L12 3.5l8.5 6.5v10.5zM9.5 20.5v-6h5v6"/>',
    choices: '<rect x="5" y="2.5" width="14" height="19" rx="2.5"/><path d="M12 7.5v6M12 16.8v.3"/>',
    away: '<path d="M2.5 20.5h19M5 20.5c2-8 4.5-12.5 7-15 2.5 2.5 5 7 7 15"/><path d="M12 5.5V2.5l3 1.2-3 1.2"/>',
    end: '<path d="M17 4.2a8.5 8.5 0 1 0 2.8 12.3A7 7 0 0 1 17 4.2z"/>',
    magic: '<path d="M10 3.5l1.7 4.8 4.8 1.7-4.8 1.7L10 16.5l-1.7-4.8L3.5 10l4.8-1.7z"/><path d="M17.5 13.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8z"/>',
    quest: '<path d="M7 4h9a2 2 0 0 1 2 2v11.5M7 4a2 2 0 0 0-2 2v1h4M7 4a2 2 0 0 1 2 2v12a2 2 0 0 0 2 2h7a2 2 0 0 0 2-2v-.5h-9"/><path d="M12 9h3M12 12h3"/>',
    book: '<path d="M4 5.5c2.7-1.3 5.3-1.3 8 0v14c-2.7-1.3-5.3-1.3-8 0zM12 5.5c2.7-1.3 5.3-1.3 8 0v14c-2.7-1.3-5.3-1.3-8 0z"/><path d="M15 9.5c1.4-.9 2.6-.6 3-.1-.2 1.4-1.4 2.4-3 2.1-.4-.8-.4-1.4 0-2z"/>',
    journal: '<circle cx="12" cy="12" r="9"/><path d="M3.5 9h17M3.5 15h17M12 3c-3.2 3.2-3.2 14.8 0 18M12 3c3.2 3.2 3.2 14.8 0 18"/>',
    help: '<circle cx="12" cy="12" r="9"/><path d="M9.3 9.3a2.8 2.8 0 1 1 3.9 2.6c-.8.4-1.2.9-1.2 1.8v.6M12 17v.3"/>',
    gear: '<circle cx="12" cy="12" r="3.2"/><path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/>',
    ok: '<path d="M5 12.5l4.5 4.5L19 7"/>',
    bad: '<path d="M12 5v8.5M12 17.5v.5"/>',
    boards: '<rect x="3" y="4" width="18" height="16" rx="1.5"/><path d="M8 4v16M13 4v16"/><rect x="6" y="12" width="4" height="2"/><circle cx="17" cy="9" r="1.6"/>',
    stall: '<path d="M3 9.5h18l-2.2-6H5.2zM4.5 9.5v11h15v-11M9.5 20.5v-6h5v6"/>',
    use: '<path d="M8 11V5.5a1.5 1.5 0 0 1 3 0V10M11 10V4a1.5 1.5 0 0 1 3 0v6M14 10V5.5a1.5 1.5 0 0 1 3 0V13c0 4.5-2.5 7.5-6.5 7.5-3 0-4.5-1.6-6-4.5L3 12.4a1.4 1.4 0 0 1 2.3-1.5L8 13.5"/>',
    sound: '<path d="M4 9.5h3.5L12 5v14l-4.5-4.5H4z"/><path d="M15.5 9a4 4 0 0 1 0 6M18 6.5a7.5 7.5 0 0 1 0 11"/>',
    mute: '<path d="M4 9.5h3.5L12 5v14l-4.5-4.5H4z"/><path d="M16 9.5l5 5M21 9.5l-5 5"/>',
    close: '<path d="M6 6l12 12M18 6L6 18"/>',
    above: '<path d="M3 14.5l9 5 9-5M3 10l9-5 9 5-9 5z"/><path d="M12 2v3"/>',
    ride: '<path d="M7 20V12a5 5 0 0 1 10 0v8"/><path d="M5 20h4M15 20h4"/><path d="M9.5 9h.01M14.5 9h.01M12 9.5h.01"/>',
  };
  const icon = (k) => `<svg class="ic ic-${k}" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${P[k] || ''}</svg>`;

  /* ---- sounds: made in the page, never downloaded; each look has its own voice */
  let ctx = null;
  function tone(f0, f1, dur, type, vol) {
    if (!prefs.sound) return;
    try {
      /* through the page's mixer (docs/js/soundkit.js) when it has one, so its Buttons slider governs these */
      const kit = global.SoundKit && global.SoundKit.start();
      ctx = kit ? kit.ctx : ctx || new (global.AudioContext || global.webkitAudioContext)();
      if (ctx.state === 'suspended') ctx.resume();
      const t = ctx.currentTime, o = ctx.createOscillator(), g = ctx.createGain();
      o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + dur);
      g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
      o.connect(g); g.connect(kit ? kit.bus('buttons') : ctx.destination); o.start(t); o.stop(t + dur + 0.02);
    } catch (e) { /* no sound on this machine */ }
  }
  const VOICE = {
    brass: { click: [1900, 1400, 0.05, 'triangle', 0.05], open: [520, 780, 0.14, 'triangle', 0.05], good: [880, 1320, 0.16, 'sine', 0.05], bad: [300, 180, 0.22, 'sawtooth', 0.03] },
    table: { click: [240, 120, 0.07, 'sine', 0.12], open: [180, 320, 0.12, 'triangle', 0.08], good: [400, 600, 0.1, 'triangle', 0.07], bad: [160, 90, 0.2, 'triangle', 0.1] },
    pop: { click: [600, 1000, 0.07, 'sine', 0.07], open: [420, 900, 0.15, 'sine', 0.07], good: [700, 1400, 0.14, 'sine', 0.06], bad: [380, 220, 0.18, 'square', 0.03] },
  };
  function sound(kind) { const v = (VOICE[prefs.look] || VOICE.brass)[kind]; if (v) tone(...v); }

  const touchScreen = () => !!(global.matchMedia && global.matchMedia('(hover: none) and (pointer: coarse)').matches);
  /** true when the pad is the one-thumb steering stick: the reader's choice, or a touch screen when they have not chosen */
  const steering = () => (prefs.steer ? prefs.steer === 'steer' : touchScreen());

  /**
   * What a push on the steering stick asks for: the thumb dx, dy pixels from the pad's middle (down is +dy),
   * max the pixels to the rim. Up past a third of the way walks, down backs; sideways past a fifth turns,
   * harder the further it goes (hard 0.25 to 1). Pure, so tools/check-world.mjs can check it without a screen.
   */
  function steerFrom(dx, dy, max) {
    const keys = [], len = Math.hypot(dx, dy);
    if (len < 14) return { keys, hard: 0 };
    const nx = Math.max(-1, Math.min(1, dx / max)), ny = Math.max(-1, Math.min(1, dy / max));
    if (ny < -0.3) keys.push('fwd'); if (ny > 0.3) keys.push('back');
    let hard = 0;
    if (Math.abs(nx) > 0.2) { keys.push(nx < 0 ? 'turnL' : 'turnR'); hard = Math.min(1, 0.25 + (Math.abs(nx) - 0.2) * 1.2); }
    return { keys, hard };
  }

  /* ---- the thumb-stick: dragging inside the pad walks. In Cosy Pop it walks as the arrows do (sideways steps);
     steering, in every look, it is one thumb's stick: up walks, down backs, sideways turns, harder the further you push.
     you.padTurn is how hard (0 to 1), read by the view as it turns you. */
  function stick(pad, padSet, you) {
    const knob = pad.querySelector('.knob');
    let id = null;
    const set = (dx, dy) => {
      const r = pad.getBoundingClientRect(), max = Math.max(20, r.width / 2 - 20), len = Math.hypot(dx, dy), k = len > max ? max / len : 1;
      if (knob) knob.style.transform = `translate(${dx * k}px, ${dy * k}px)`;
      const s = padSet(); if (!s) return;
      for (const m of ['fwd', 'back', 'left', 'right', 'turnL', 'turnR']) s.delete(m);
      const y = you(); if (y) y.padTurn = 0;
      if (len < 14) return;
      if (steering()) { const st = steerFrom(dx, dy, max); for (const m of st.keys) s.add(m); if (y) y.padTurn = st.hard; return; }
      const a = Math.atan2(dy, dx);
      if (Math.sin(a) < -0.38) s.add('fwd'); if (Math.sin(a) > 0.38) s.add('back');
      if (Math.cos(a) < -0.38) s.add('left'); if (Math.cos(a) > 0.38) s.add('right');
    };
    const centre = () => { const r = pad.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
    pad.addEventListener('pointerdown', (e) => {
      if ((prefs.look !== 'pop' && !steering()) || e.target.closest('#use')) return;
      e.preventDefault(); id = e.pointerId; pad.setPointerCapture(id); pad.classList.add('held');
      const [cx, cy] = centre(); set(e.clientX - cx, e.clientY - cy);
    });
    pad.addEventListener('pointermove', (e) => { if (e.pointerId !== id) return; const [cx, cy] = centre(); set(e.clientX - cx, e.clientY - cy); });
    const end = (e) => { if (e.pointerId !== id) return; id = null; pad.classList.remove('held'); set(0, 0); };
    pad.addEventListener('pointerup', end); pad.addEventListener('pointercancel', end);
  }

  function apply(look) {
    if (look) { prefs.look = LOOKS.some((l) => l.id === look) ? look : DEFAULT; keep(); }
    const b = global.document.body;
    for (const l of LOOKS) b.classList.toggle(`look-${l.id}`, l.id === prefs.look);
    b.classList.toggle('steer', steering());
    const side = prefs.side || (steering() ? 'right' : null);
    b.classList.toggle('pad-left', side === 'left');
    b.classList.toggle('pad-right', side === 'right');
  }

  global.Looks = {
    LOOKS, DEFAULT, icon, sound, stick, steerFrom, apply,
    look: () => prefs.look,
    soundOn: () => prefs.sound,
    setSound: (on) => { prefs.sound = !!on; keep(); },
    steering,
    /** 'steer' or 'step', and which corner: kept in this browser, and the page dressed for them at once */
    setSteer: (how) => { prefs.steer = how === 'steer' || how === 'step' ? how : null; keep(); apply(); },
    side: () => prefs.side || (steering() || prefs.look !== 'pop' ? 'right' : 'left'),
    setSide: (side) => { prefs.side = side === 'left' ? 'left' : 'right'; keep(); apply(); },
    /** <option>s for a select, the current look chosen */
    options: () => LOOKS.map((l) => `<option value="${l.id}" ${l.id === prefs.look ? 'selected' : ''} title="${l.note}">${l.name}</option>`).join(''),
  };
})(typeof window !== 'undefined' ? window : globalThis);
