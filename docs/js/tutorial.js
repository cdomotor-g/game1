/**
 * The 3D world's tutorial (docs/world/): a guided first day, call-outs that
 * speak up when something needs you, tips under the pointer, and a handbook.
 * Every word it shows is data/tutorial.json; every rule it mentions is a Law
 * clause linked by number; every number is a {{path}} token read off the data,
 * so a rule that moves moves here too.
 *
 * Two halves. The pure half (fill, stepPassed, WHEN, EVENTS) has no DOM and is
 * what tools/check-tutorial.mjs runs. The page half (mount) draws the coach,
 * the rings, the markers in the world, the tips and the handbook, and is told
 * what happened by the page through note(event).
 *
 * The tutorial never moves the game. It reads the table, and the page tells it
 * what the player did; nothing here calls Table.act.
 */
(function (global) {
  'use strict';

  /* ---------------------------------------------------------------- pure */

  /** A dotted path into the bundle: `rules.victory.gameLengthRounds`, `recipes.recipes[id=forage].effortHours`. */
  function getPath(raw, path) {
    let at = raw;
    for (const seg of path.split('.')) {
      if (at == null) return undefined;
      const m = /^([^[\]]+)(?:\[(\w+)=([^\]]+)\])?$/.exec(seg);
      if (!m) return undefined;
      at = at[m[1]];
      if (m[2]) at = Array.isArray(at) ? at.find((x) => x && String(x[m[2]]) === m[3]) : undefined;
    }
    return at;
  }
  /** Every {{token}} in a text, as [whole, kind, path]. */
  function tokensOf(text) {
    const out = [], re = /\{\{(?:(count):)?([^}]+)\}\}/g;
    let m;
    while ((m = re.exec(String(text || '')))) out.push([m[0], m[1] || 'value', m[2].trim()]);
    return out;
  }
  /** A text with its tokens resolved; an unresolved token is left showing, and the check fails on it. */
  function fill(text, raw) {
    let s = String(text || '');
    for (const [whole, kind, path] of tokensOf(s)) {
      const v = getPath(raw, path);
      if (v === undefined) continue;
      s = s.split(whole).join(String(kind === 'count' ? (Array.isArray(v) ? v.length : Object.keys(v).length) : v));
    }
    return s;
  }

  /**
   * The events the page reports. A step's `until` names one of these; the
   * check fails on one that is not here, because nothing would ever send it.
   */
  const EVENTS = [
    /^next$/, /^help$/, /^looked$/, /^walked$/, /^night$/, /^morning$/,
    /^move:(job|found|work|buy|sell|trip|return|choose|orders|away|lay)$/,
    /^(reach|open):(building|town|site|crop|stall|road|theirs|free|choices|orders)(:[a-z0-9-]+)?$/,
  ];
  const knownEvent = (e) => EVENTS.some((re) => re.test(e));

  /**
   * Whether a step is passed: one of its `until` events came after it began -
   * or, for a move, came at any time, so a player who founded a hut before the
   * tutorial asked is not asked again.
   */
  function stepPassed(step, since, ever) {
    return (step.until || []).some((u) => since.has(u) || (/^move:/.test(u) && ever.has(u)));
  }

  /** What one town eats tonight, and the food and drink it holds (the engine's feed(): food and drink both count). */
  function larder(D, tw) {
    const R = D.rules.population;
    const mouths = Math.max(0, tw.workers - (tw.trader ? 1 : 0)) * R.foodPerWorkerPerRound + (tw.specialists || []).length * (R.specialistUpkeep || 0);
    let held = 0;
    for (const [id, n] of Object.entries(tw.stock || {})) {
      const c = D.byId.commodity.get(id);
      if (c && (c.category === 'food' || c.category === 'drink')) held += n;
    }
    return { mouths, held };
  }

  /**
   * When a call-out speaks, by name. `c` is { D, E, t, s, tw, game, dayOver, glass, mem }.
   * `mem` is the tutorial's own memory between ticks (what it saw last time).
   */
  const WHEN = {
    cardAsks: (c) => c.t.phase === 'actions' && (c.t.choices || []).some((x) => x.seat === c.me),
    noHall: (c) => !c.tw.buildings.some((b) => b.id === 'town-hall'),
    noHours: (c) => c.t.phase === 'actions' && !c.dayOver && c.E.remainingEffort(c.tw) <= 0,
    hungry: (c) => { if (c.t.phase !== 'actions') return false; const l = larder(c.D, c.tw); return l.held < l.mouths; },
    unrestHigh: (c) => c.tw.unrest > 0 && c.tw.unrest >= c.D.rules.population.starvation.unrestToRiot - 1,
    nearlyFull: (c) => c.E.usedKg(c.tw) >= 0.9 * c.E.capacity(c.tw),
    justBuilt: (c) => {
      const n = c.tw.buildings.length, was = c.mem.buildings;
      c.mem.buildings = n;
      return was !== undefined && n > was;
    },
    traderThere: (c) => !!(c.tw.trader && c.tw.trader.at && c.tw.trader.at !== c.s.place),
    sandLow: (c) => c.glass !== null && c.glass !== undefined && c.glass > 0 && c.glass < 0.2 && !c.dayOver,
    away: (c) => !!c.s.away,
    weedsThick: (c) => (c.tw.weeds || 0) >= c.D.raw.flora.weeds.spreadFrom,
    woodThin: (c) => (c.tw.woods || []).some((w) => c.E.tokensIn(w) > 0 && c.E.grownIn(w) < c.D.raw.flora.woods.seedTrees && c.E.saplingsIn(w) === 0),
    lastRound: (c) => c.t.phase === 'actions' && c.t.round === c.D.rules.victory.gameLengthRounds,
  };

  /* ---------------------------------------------------------------- page */

  const KEY = 'game1.world.tutorial';
  const DEFAULTS = { on: true, steps: true, tips: true, callouts: true, step: 0, seen: {}, seed: null, sentTrader: false };
  function loadPrefs() {
    try { const v = JSON.parse(global.localStorage.getItem(KEY) || 'null'); return v ? Object.assign({}, DEFAULTS, v) : null; } catch (e) { return null; }
  }
  function savePrefs(p) { try { global.localStorage.setItem(KEY, JSON.stringify(p)); } catch (e) { /* private window: the switches last as long as the tab */ } }

  const CSS = `
  .tut-coach { position: fixed; left: 12px; top: 64px; width: min(360px, calc(100vw - 24px)); padding: 10px 12px 10px; background: var(--paper); border: 2px solid var(--ink); border-left: 8px solid var(--ochre); box-shadow: 0 3px 0 rgba(26,23,20,.35); z-index: 30; display: none; font-size: 14px; }
  .tut-coach h3 { margin: 0 0 4px; font-size: 17px; }
  .tut-coach p { margin: 0 0 6px; }
  .tut-coach .tut-of { float: right; font-size: 12px; opacity: .75; }
  .tut-coach .tut-mini { display: none; align-items: center; gap: 8px; }
  .tut-coach.mini, .tut-coach.hud-folded { padding: 5px 30px 5px 8px; width: auto; max-width: calc(100vw - 24px); }
  .tut-coach.mini .tut-full, .tut-coach.hud-folded .tut-full { display: none; }
  .tut-coach.mini .tut-mini, .tut-coach.hud-folded .tut-mini { display: flex; }
  .tut-coach .tut-full > .tut-of { margin-right: 14px; }
  .tut-coach .tut-row { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
  .tut-coach .tut-row .sp { flex: 1; }
  .tut-coach button, .tut-call button, .tut-help button { padding: 3px 9px; font-size: 14px; }
  .tut-law { font-size: 12px; margin: 2px 0 6px; }
  .tut-law a { color: var(--oxide); margin-right: 6px; white-space: nowrap; }
  .tut-ring { position: fixed; pointer-events: none; border: 3px solid var(--ochre); border-radius: 6px; z-index: 29; display: none; animation: tut-pulse 1.2s ease-in-out infinite; }
  .tut-ring.call { border-color: var(--oxide); }
  @keyframes tut-pulse { 0%,100% { box-shadow: 0 0 0 0 rgba(196,136,43,.55); } 50% { box-shadow: 0 0 0 7px rgba(196,136,43,0); } }
  .tut-mark { position: fixed; pointer-events: none; z-index: 28; display: none; transform: translate(-50%, -100%); text-align: center; }
  .tut-mark b { display: block; font-size: 12px; padding: 2px 6px; background: var(--paper); border: 1.5px solid var(--ink); white-space: nowrap; }
  .tut-mark i { display: block; margin: 2px auto 0; width: 0; height: 0; border-left: 10px solid transparent; border-right: 10px solid transparent; border-top: 16px solid var(--ochre); animation: tut-bob 1s ease-in-out infinite; }
  .tut-mark.call i { border-top-color: var(--oxide); }
  .tut-mark.edge i { animation: none; }
  @keyframes tut-bob { 0%,100% { transform: translateY(0); } 50% { transform: translateY(5px); } }
  .tut-way { position: fixed; left: 50%; top: 64px; transform: translateX(-50%); width: min(380px, calc(100vw - 24px)); padding: 9px 12px; background: var(--paper); border: 2px solid var(--ink); border-left: 8px solid var(--ochre); z-index: 31; display: none; font-size: 15px; line-height: 1.35; pointer-events: none; transition: opacity .6s ease; }
  .tut-way.fade { opacity: 0; }
  .tut-mark.way b { border-color: var(--ochre); }
  .tut-call { position: fixed; left: 50%; top: 64px; transform: translateX(-50%); width: min(380px, calc(100vw - 24px)); padding: 8px 12px; background: var(--paper); border: 2px solid var(--oxide); z-index: 31; display: none; font-size: 14px; }
  .tut-call h4 { margin: 0 0 3px; font-size: 15px; color: var(--oxide); }
  .tut-call p { margin: 0 0 4px; }
  .tut-tip { position: fixed; z-index: 40; max-width: min(300px, calc(100vw - 16px)); padding: 6px 9px; background: var(--ink); color: var(--paper); font-size: 13px; line-height: 1.35; border-radius: 3px; display: none; pointer-events: auto; }
  .tut-tip a { color: #E8C27A; margin-right: 6px; }
  .tut-help { position: fixed; inset: 0; z-index: 50; display: none; align-items: center; justify-content: center; background: rgba(26,23,20,.55); }
  .tut-help .sheet { width: min(720px, 94vw); max-height: 88vh; display: flex; flex-direction: column; background: var(--paper); border: 2px solid var(--ink); }
  .tut-help header { display: flex; align-items: center; gap: 8px; padding: 10px 14px 6px; border-bottom: 2px solid var(--ink); }
  .tut-help header h2 { margin: 0; font-size: 20px; flex: 1; }
  .tut-help nav { display: flex; flex-wrap: wrap; gap: 4px; padding: 8px 14px; border-bottom: 1px solid var(--fox); }
  .tut-help nav button[aria-pressed=true] { background: var(--ochre); }
  .tut-help .body { overflow: auto; padding: 10px 16px 16px; }
  .tut-help .body h3 { margin: 12px 0 4px; font-size: 17px; }
  .tut-help .body p { margin: 0 0 8px; }
  .tut-help dl { margin: 0; }
  .tut-help dt { font-weight: 700; margin-top: 8px; }
  .tut-help dd { margin: 0 0 2px 0; }
  .tut-help label { display: block; margin: 6px 0; }
  .tut-help .note { font-size: 13px; opacity: .8; }
  .tut-switch { margin-left: 4px; }
  @media (max-width: 640px) { .tut-call { top: 110px; } }
  `;

  /**
   * Mount the tutorial on the 3D page.
   * page: { table(), game(), view(), dayOver(), glass(), hide() } - read-only views of the page's own state.
   */
  function mount(D, page) {
    const T = D.raw.tutorial || {};
    const E = global.Engine;
    const doc = global.document;
    const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const f = (s) => fill(s, D.raw);
    const links = T.links || { law: '../book/law.html#s', almanac: '../book/index.html#' };
    const cite = (x) => {
      const law = (x.law || []).map((n) => `<a href="${links.law}${esc(n)}" target="_blank" rel="noopener" title="The Law of the Land, clause ${esc(n)}">Law ${esc(n)}</a>`);
      if (x.almanac) law.push(`<a href="${links.almanac}${esc(x.almanac)}" target="_blank" rel="noopener" title="The same rule in the Almanac">Almanac</a>`);
      return law.length ? `<div class="tut-law">${law.join('')}</div>` : '';
    };

    let prefs = loadPrefs() || Object.assign({}, DEFAULTS);
    const params = new URLSearchParams(global.location.search);
    if (params.has('tutorial')) prefs.on = params.get('tutorial') !== '0';

    const style = doc.createElement('style'); style.textContent = CSS; doc.head.appendChild(style);
    const el = (cls, html) => { const d = doc.createElement('div'); d.className = cls; if (html) d.innerHTML = html; doc.body.appendChild(d); return d; };
    const coach = el('tut-coach'); coach.setAttribute('role', 'dialog'); coach.setAttribute('aria-label', 'Tutorial');
    const ring = el('tut-ring'), ringCall = el('tut-ring call');
    const mark = el('tut-mark', '<b></b><i></i>'), markCall = el('tut-mark call', '<b></b><i></i>');
    /* wayfinding (data/tutorial.json wayfinding): shown whether the tutorial is on or off */
    const way = el('tut-way'); way.setAttribute('role', 'status');
    const markWay = el('tut-mark way', '<b></b><i></i>');
    const call = el('tut-call'); call.setAttribute('role', 'status');
    /* where the coach and a call-out stand is the HUD's (docs/js/hud.js): the coach under your hero at the top left, never on
       the bar, the pad, the stockpile or a sheet - so never on a box it points at - and folded to one line when there is no room
       for it open; a call-out over the middle of the screen */
    const hud = global.Hud ? global.Hud : null;
    if (hud) {
      hud.place(coach, { id: 'coach', docks: ['top-left', 'bottom-left'], order: 1, priority: 4, fold: true });
      hud.place(call, { id: 'call', docks: ['top-centre'], order: 0, priority: 4, insist: true });
      hud.place(way, { id: 'way', docks: ['top-centre'], order: 1, priority: 5, insist: true, touch: false });
    }
    const tip = el('tut-tip'); tip.setAttribute('role', 'tooltip');
    const help = el('tut-help', '<div class="sheet" role="dialog" aria-label="Handbook"><header><h2>Handbook</h2><button data-th="close" title="Close">×</button></header><nav></nav><div class="body"></div></div>');

    const steps = T.steps || [];
    const ever = new Set();
    let since = new Set(), stepFrom = null, calloutNow = null, started = false, shownAnyway = -1, fullH = 0;
    const mem = {};

    /* a watched game and easy mode have no hints: there is nothing to be told to do */
    const watching = () => { const g = page.game(); return !!(g && (g.watch || g.easy)); };
    const stepsOn = () => prefs.on && prefs.steps && started && !watching() && prefs.step < steps.length;
    const keep = () => savePrefs(prefs);

    /* ---- the coach: one step at a time */
    function drawCoach() {
      if (!stepsOn()) { coach.style.display = 'none'; return; }
      const st = steps[prefs.step];
      coach.innerHTML = `<div class="tut-mini"><span><b>Tutorial</b> · ${esc(st.name)} <span class="tut-of" style="float:none">${prefs.step + 1} of ${steps.length}</span></span><button data-tc="show" title="Show the step in full">Show</button></div><div class="tut-full"><span class="tut-of">${prefs.step + 1} of ${steps.length}</span><h3>${esc(st.name)}</h3><p>${esc(f(st.text))}</p>${cite(st)}` +
        `<div class="tut-row">${prefs.step ? '<button data-tc="back" title="The step before">Back</button>' : ''}<span class="sp"></span>` +
        `<button data-tc="off" title="Switch the tutorial off; the Help button switches it on again">Stop the tutorial</button>` +
        `<button class="go" data-tc="next">${(st.until || []).includes('next') ? (prefs.step === steps.length - 1 ? 'Finish' : 'Next') : 'Skip'}</button></div></div>`;
      coach.style.display = 'block';
    }
    function goStep(n) {
      prefs.step = Math.max(0, Math.min(steps.length, n));
      since = new Set(); stepFrom = null; shownAnyway = -1; keep(); drawCoach();
      /* a step already done (a hut founded before it asked) passes at once */
      if (stepsOn() && stepPassed(steps[prefs.step], since, ever)) goStep(prefs.step + 1);
    }
    coach.addEventListener('click', (e) => {
      const b = e.target.closest('[data-tc]'); if (!b) return;
      if (b.dataset.tc === 'next') note('next', true);
      else if (b.dataset.tc === 'back') goStep(prefs.step - 1);
      else if (b.dataset.tc === 'off') setOn(false);
      else if (b.dataset.tc === 'show') { shownAnyway = prefs.step; if (hud) hud.setFolded('coach', false); }
    });

    /** The page says what happened. `force` passes the step whatever it waits for (the Next/Skip button). */
    function note(event, force) {
      ever.add(event); since.add(event);
      if (event === 'move:trip' && !prefs.sentTrader) { prefs.sentTrader = true; keep(); }
      if (event === 'open:road') wayUntil = 0;
      if (!stepsOn()) return;
      if (force || stepPassed(steps[prefs.step], since, ever)) goStep(prefs.step + 1);
    }

    /* ---- call-outs: once a game each, never more than one showing */
    function seenNow() { const g = page.game(); const seed = g ? g.seed : null; if (prefs.seed !== seed) { prefs.seed = seed; prefs.seen = {}; } return prefs.seen; }
    function drawCall() {
      if (!calloutNow) { call.style.display = 'none'; return; }
      const c = calloutNow;
      call.innerHTML = `<h4>${esc(c.title)}</h4><p>${esc(f(c.text))}</p>${cite(c)}<button data-tk="1">Got it</button>`;
      call.style.display = 'block';
    }
    call.addEventListener('click', (e) => { if (e.target.closest('[data-tk]')) { calloutNow = null; drawCall(); } });
    function checkCallouts() {
      const t = page.table(); if (!t || !prefs.on || !prefs.callouts || watching()) { if (calloutNow) { calloutNow = null; drawCall(); } return; }
      const me = page.me ? page.me() : 0, s = t.seats[me], ctx = { me, D, E, t, s, tw: s.town, game: page.game(), dayOver: page.dayOver(), glass: page.glass(), mem };
      const seen = seenNow();
      for (const c of T.callouts || []) {
        const w = WHEN[c.when];
        const holds = !!(w && w(ctx));   // every predicate runs every tick, so justBuilt keeps its memory
        if (calloutNow || seen[c.id] || !holds) continue;
        /* the guided day explains these itself; the call-out waits until it is over */
        if (stepsOn() && prefs.step < steps.length - 1 && ['noHours', 'sandLow'].includes(c.when)) continue;
        if (stepsOn() && steps[prefs.step].quiet) continue;
        seen[c.id] = true; keep(); calloutNow = c; drawCall();
      }
    }

    /* ---- where a target is: a box on the page, or a thing in the world */
    function domRect(sel) {
      const n = sel && doc.querySelector(sel);
      if (!n) return null;
      const r = n.getBoundingClientRect();
      if (!r.width && !r.height) return null;
      const cs = global.getComputedStyle(n);
      if (cs.display === 'none' || cs.visibility === 'hidden') return null;
      return r;
    }
    function placeRing(node, sel) {
      const r = domRect(sel);
      if (!r) { node.style.display = 'none'; return; }
      Object.assign(node.style, { display: 'block', left: `${r.left - 4}px`, top: `${r.top - 4}px`, width: `${r.width + 8}px`, height: `${r.height + 8}px` });
    }
    /**
     * The coach never sits on what it points at, nor on the night sheet's
     * button: below the bar if that is clear, else at the foot of the screen
     * (above the pad on a phone), else folded to one line the reader can open.
     */
    function placeCoach(sel) {
      if (coach.style.display === 'none' || hud) return;
      const W = global.innerWidth, H = global.innerHeight;
      /* a look may stand the bar along the foot of the screen (docs/world/looks.css): then the coach starts at the top, and the foot is above the bar */
      const bar = doc.getElementById('bar'), br = bar ? bar.getBoundingClientRect() : null, low = br && br.height && br.top > H / 2;
      const top = (br && !low ? br.bottom : low ? 0 : 52) + 12;
      const avoid = [domRect(sel), domRect(".night .sheet")].filter(Boolean);
      if (!coach.classList.contains('mini')) fullH = coach.offsetHeight;
      const w = Math.min(360, W - 24), h = fullH || 240;
      const foot = (low ? br.top : H) - h - (W <= 640 ? 168 : 12);
      const clear = (y) => avoid.every((r) => r.right < 12 || r.left > 12 + w || r.bottom < y || r.top > y + h);
      let y = [top, foot].find(clear), mini = false;
      if (y === undefined) { y = top; mini = shownAnyway !== prefs.step; }
      coach.classList.toggle('mini', mini);
      coach.style.top = `${Math.max(top, y)}px`;
    }
    function worldThing(want) {
      const v = page.view(), t = page.table();
      if (!v || !v.picks || !global.THREE) return null;
      const home = t.seats[page.me ? page.me() : 0].place;
      let best = null, bestD = Infinity;
      for (const o of v.picks()) {
        const u = o.userData || {};
        if (u.kind !== want.kind || u.faceCamera) continue;
        if (want.id && u.id !== want.id) continue;
        if (u.kind === 'stall' && u.at && u.at !== home) continue;
        const box = new global.THREE.Box3().setFromObject(o);
        const p = new global.THREE.Vector3((box.min.x + box.max.x) / 2, box.max.y + 0.5, (box.min.z + box.max.z) / 2);
        const d = Math.hypot(p.x - v.you.x, p.z - v.you.z);
        if (d < bestD) { bestD = d; best = { p, d }; }
      }
      return best;
    }
    const NAMES = { building: (w) => (w.id ? D.name('building', w.id) : 'a building'), site: () => 'your site', stall: () => 'the market stall', road: () => 'the signpost', crop: () => 'your crop', weeds: () => 'your weeds', tree: () => 'your wood' };
    function placeMark(node, want, opt) {
      const o = opt || {};
      const v = page.view();
      const hit = want && v && !v.inside() && worldThing(want);
      if (!hit || (o.within && hit.d > o.within)) { node.style.display = 'none'; return false; }
      const W = global.innerWidth, H = global.innerHeight;
      const q = hit.p.clone().project(v.camera);
      const behind = q.z > 1;
      let x = (q.x + 1) / 2 * W, y = (1 - q.y) / 2 * H;
      const label = o.label || `${(NAMES[want.kind] || (() => want.kind))(want)} · ${Math.round(hit.d)} m`;
      const pad = 60, onScreen = !behind && x > pad && x < W - pad && y > 90 && y < H - pad;
      if (o.onScreenOnly && !onScreen) { node.style.display = 'none'; return false; }
      node.querySelector('b').textContent = label;
      const arrow = node.querySelector('i');
      if (onScreen) {
        node.classList.remove('edge'); arrow.style.transform = '';
      } else {
        /* off the screen: pin to the edge, pointing the way to turn */
        let dx = x - W / 2, dy = y - H / 2;
        if (behind) { dx = -dx; dy = -dy; }
        if (Math.abs(dy) < 1e-3 && Math.abs(dx) < 1e-3) dx = 1;
        const sx = (W / 2 - pad) / Math.abs(dx || 1e-6), sy = (H / 2 - pad - 40) / Math.abs(dy || 1e-6), k = Math.min(sx, sy);
        x = W / 2 + dx * k; y = H / 2 + dy * k + 20;
        const ang = Math.atan2(dy, dx) * 180 / Math.PI - 90;
        node.classList.add('edge'); arrow.style.transform = `rotate(${ang}deg)`;
      }
      Object.assign(node.style, { display: 'block', left: `${x}px`, top: `${y}px` });
      return true;
    }

    /*
     * ---- wayfinding: where you can go and how to trade (data/tutorial.json wayfinding)
     * Not a step of the tutorial, so it runs with the tutorial off: walking into
     * the edge of the walk says so, with an arrow to the signpost, and the
     * signpost beckons (world.js beckon) until you have sent a trader once.
     */
    const WF = T.wayfinding || null;
    let wayUntil = 0, wayLast = -1e9, wayFade = 0;
    function wayfind(v, s0) {
      if (!WF || !v) return;
      const t = page.table(), me = page.me ? page.me() : 0, s = t && t.seats[me];
      if (s && s.town && s.town.trader && !t.easy && !s.town.trader.fishing && !prefs.sentTrader) { prefs.sentTrader = true; keep(); }
      const home = v.home ? v.home() : true, now = Date.now();
      const easy = !!(t && t.easy); /* easy mode has no trader to send: the edge says only that it is the edge */
      const beckon = !easy && !prefs.sentTrader && !watching() && home;
      if (v.beckon) v.beckon(beckon);
      /* walking into the edge */
      if (v.atEdge && v.atEdge() && !v.inside() && now - wayLast > WF.edge.againAfterS * 1000) {
        wayLast = now; wayUntil = now + WF.edge.seconds * 1000;
        const road = worldThing({ kind: 'road' });
        way.textContent = f(easy ? D.raw.easy.words.edge : !home ? WF.edge.away : road ? WF.edge.text : WF.edge.noRoad);
        way.classList.remove('fade'); way.style.display = 'block';
      }
      if (wayUntil && now > wayUntil) { wayUntil = 0; way.classList.add('fade'); wayFade = now + 700; }
      if (!wayUntil && wayFade && now > wayFade) { wayFade = 0; way.style.display = 'none'; way.classList.remove('fade'); }
      /* the arrow: to the signpost while the edge line shows; the one-line hint over it while it beckons, when it is in view and near */
      const stepAtRoad = s0 && s0.target && s0.target.world && s0.target.world.kind === 'road';
      if (wayUntil && !easy) placeMark(markWay, { kind: 'road' });
      else if (beckon && !stepAtRoad) placeMark(markWay, { kind: 'road' }, { label: f(WF.signpost.text), onScreenOnly: true, within: WF.signpost.withinM });
      else markWay.style.display = 'none';
    }

    /* ---- the frame loop: rings and markers follow what they point at */
    let looked = 0, lastYaw = null, walkFrom = null;
    function frame() {
      const v = page.view();
      const st = stepsOn() ? steps[prefs.step] : null;
      /* looked and walked are measured from the start of the step that asks for them */
      if (v && st) {
        if (stepFrom === null) { stepFrom = prefs.step; looked = 0; lastYaw = v.you.yaw; walkFrom = { x: v.you.x, z: v.you.z }; }
        looked += Math.abs(v.you.yaw - lastYaw) + 0; lastYaw = v.you.yaw;
        if (looked > 0.8) note('looked');
        if (walkFrom && Math.hypot(v.you.x - walkFrom.x, v.you.z - walkFrom.z) > 4) note('walked');
      }
      if (v && prefs.on) {
        const r = v.inReach && v.inReach();
        if (r) { note(`reach:${r.kind}`); if (r.id) note(`reach:${r.kind}:${r.id}`); }
      }
      const s0 = stepsOn() ? steps[prefs.step] : null;
      placeRing(ring, s0 && s0.target && s0.target.dom);
      placeCoach(s0 && s0.target && s0.target.dom);
      placeMark(mark, s0 && s0.target && s0.target.world);
      placeRing(ringCall, calloutNow && calloutNow.target && calloutNow.target.dom);
      placeMark(markCall, calloutNow && calloutNow.target && calloutNow.target.world);
      wayfind(v, s0);
      global.requestAnimationFrame(frame);
    }

    /* ---- tips: anything carrying data-tip, wherever it is drawn and however often */
    let tipFor = null, tipTimer = 0, press = 0;
    const TIPS = T.tips || {};
    function showTip(n) {
      const t = TIPS[n.dataset.tip]; if (!t) return;
      tipFor = n;
      tip.innerHTML = `${esc(f(t.text))}${(t.law || []).length ? `<div>${t.law.map((c) => `<a href="${links.law}${esc(c)}" target="_blank" rel="noopener">Law ${esc(c)}</a>`).join('')}</div>` : ''}`;
      tip.style.display = 'block';
      const r = n.getBoundingClientRect(), tw = tip.offsetWidth, th = tip.offsetHeight;
      let x = Math.max(8, Math.min(global.innerWidth - tw - 8, r.left + r.width / 2 - tw / 2));
      let y = r.bottom + 6; if (y + th > global.innerHeight - 8) y = r.top - th - 6;
      tip.style.left = `${x}px`; tip.style.top = `${Math.max(8, y)}px`;
    }
    function hideTip() { tipFor = null; tip.style.display = 'none'; }
    doc.addEventListener('pointerover', (e) => {
      const n = e.target.closest && e.target.closest('[data-tip]');
      if (!n) { if (tipFor && !e.target.closest('.tut-tip')) { clearTimeout(tipTimer); tipTimer = setTimeout(hideTip, 150); } return; }
      const t = TIPS[n.dataset.tip];
      /* with tips off, the plain browser title says the same words */
      if (!(prefs.on && prefs.tips)) { if (t && !n.title) n.title = f(t.text); return; }
      if (n.title) n.removeAttribute('title');
      if (e.pointerType === 'touch') return;
      clearTimeout(tipTimer); if (tipFor !== n) showTip(n);
    });
    doc.addEventListener('pointerdown', (e) => {
      const n = e.target.closest && e.target.closest('[data-tip]');
      if (!e.target.closest('.tut-tip')) hideTip();
      /* a finger: hold on it to read the tip */
      if (n && e.pointerType === 'touch' && prefs.on && prefs.tips) { clearTimeout(press); press = setTimeout(() => showTip(n), 450); }
    });
    doc.addEventListener('pointerup', () => clearTimeout(press));
    tip.addEventListener('pointerleave', () => { tipTimer = setTimeout(hideTip, 150); });

    /* ---- the handbook: how to play here, the words, the switches */
    let helpTab = 'controls';
    function drawHelp() {
      const book = T.handbook || [];
      const tabs = [...book.map((h) => [h.id, h.title]), ['words', 'The words'], ['settings', 'Tutorial']];
      help.querySelector('nav').innerHTML = tabs.map(([id, title]) => `<button data-tab="${esc(id)}" aria-pressed="${id === helpTab}">${esc(title)}</button>`).join('');
      let html = '';
      const h = book.find((x) => x.id === helpTab);
      if (h) html = `<h3>${esc(h.title)}</h3>${h.body.map((p) => `<p>${esc(f(p))}</p>`).join('')}${cite(h)}`;
      else if (helpTab === 'words') html = `<h3>The words</h3><dl>${(T.words || []).map((w) => `<dt>${esc(w.term)}</dt><dd>${esc(f(w.means))} ${cite(w)}</dd>`).join('')}</dl>`;
      else {
        html = `<h3>The tutorial</h3>` +
          `<label><input type="checkbox" data-pref="on" ${prefs.on ? 'checked' : ''}> <b>Tutorial on</b> <span class="note">- everything below; switch it off and the page is as it was</span></label>` +
          `<label class="tut-switch"><input type="checkbox" data-pref="steps" ${prefs.steps ? 'checked' : ''} ${prefs.on ? '' : 'disabled'}> The guided first day <span class="note">(${Math.min(prefs.step + 1, steps.length)} of ${steps.length}${prefs.step >= steps.length ? ', finished' : ''})</span></label>` +
          `<label class="tut-switch"><input type="checkbox" data-pref="tips" ${prefs.tips ? 'checked' : ''} ${prefs.on ? '' : 'disabled'}> Tips under the pointer</label>` +
          `<label class="tut-switch"><input type="checkbox" data-pref="callouts" ${prefs.callouts ? 'checked' : ''} ${prefs.on ? '' : 'disabled'}> Call-outs when something needs you</label>` +
          `<p><button data-th="restart">Start the guided day again</button></p>` +
          `<p class="note">The rules themselves are The Law of the Land, every clause numbered: <a href="${links.law.replace(/#s$/, '')}" target="_blank" rel="noopener">open it</a>. The Almanac is the same rules to read through: <a href="${links.almanac.replace(/#$/, '')}" target="_blank" rel="noopener">open it</a>.</p>`;
      }
      help.querySelector('.body').innerHTML = html;
    }
    help.addEventListener('click', (e) => {
      if (e.target === help) return closeHelp();
      const b = e.target.closest('button'); if (!b) return;
      if (b.dataset.tab) { helpTab = b.dataset.tab; drawHelp(); }
      else if (b.dataset.th === 'close') closeHelp();
      else if (b.dataset.th === 'restart') { prefs.on = true; prefs.steps = true; keep(); goStep(0); closeHelp(); }
    });
    help.addEventListener('change', (e) => {
      const k = e.target.dataset.pref; if (!k) return;
      if (k === 'on') setOn(e.target.checked); else { prefs[k] = e.target.checked; keep(); refreshAll(); }
      drawHelp();
    });
    function openHelp(tab) { if (tab) helpTab = tab; drawHelp(); help.style.display = 'flex'; note('help'); }
    function closeHelp() { help.style.display = 'none'; }
    const helpOpen = () => help.style.display === 'flex';

    function refreshAll() { drawCoach(); if (!prefs.on || !prefs.callouts) { calloutNow = null; } drawCall(); if (!prefs.on || !prefs.tips) hideTip(); }
    function setOn(on) { prefs.on = !!on; keep(); refreshAll(); if (helpOpen()) drawHelp(); }
    /** The game has begun (a new one or a kept one): the guided day starts where it was left. */
    function start() { started = true; stepFrom = null; since = new Set(); mem.buildings = undefined; refreshAll(); }

    global.requestAnimationFrame(frame);
    global.setInterval(checkCallouts, 500);

    return { note, start, setOn, isOn: () => prefs.on, openHelp, closeHelp, helpOpen, prefs: () => Object.assign({}, prefs), step: () => (stepsOn() ? steps[prefs.step].id : null), callout: () => (calloutNow ? calloutNow.id : null), wayShowing: () => (way.style.display === 'block' ? way.textContent : null), firstTime: () => !loadPrefs() };
  }

  global.Tutorial = { fill, getPath, tokensOf, EVENTS, knownEvent, stepPassed, WHEN, larder, mount };
})(typeof window !== 'undefined' ? window : globalThis);
