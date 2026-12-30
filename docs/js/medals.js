/*
 * game1 medals (P-126, PROPOSED; live: data/components.json world.medals.live, ?medals=off hides them).
 *
 * Twenty-four things worth having done, each a medal in bronze, silver or gold
 * (data/medals.json), a card that says so when one is earned, and a case that
 * keeps them from one game to the next.
 *
 * For show only. This file READS: the table, and what the page already keeps in
 * this browser (the journal, the observing log, easy mode's jobs). It never makes
 * a move, and no point, coin or roll depends on it.
 *
 * A kept game is its set-up and its moves, replayed, so nothing here may count a
 * thing twice for having seen it twice. Every measure is one of two kinds:
 *   game   a number, the best in any one game (a replay can only equal it)
 *   ever   a set of different things (a replay adds the same ones again)
 *
 *   Medals.on(spec)               is it switched on
 *   Medals.keeper(D, store)       what is earned, with no page: tools/check-medals.mjs plays games through it
 *   Medals.mount(D, page)         the pop-up and the case
 */
(function (global) {
  'use strict';

  const KEY = 'game1.world.medals';
  const S = (D) => D.raw.medals;

  /** Is it switched on: the `live` in `spec` (components.json world.medals), or ?medals=on / ?medals=off for one screen. */
  function on(spec) {
    const q = typeof location !== 'undefined' ? new URLSearchParams(location.search).get('medals') : null;
    return q === 'on' ? true : q === 'off' ? false : !!(spec && spec.live);
  }

  /* ------------------------------------------------------------ what each medal reads */
  const log = (s) => s.town.log || [];
  const ids = (o) => Object.keys(o || {});
  const jobsOf = (D, vs) => D.raw.easy.vehicles.filter((v) => vs.includes(v.id)).flatMap((v) => v.jobs.map((j) => ({ v: v.id, j: j.id })));
  const jobsDone = (D, dev, vs) => jobsOf(D, vs).filter((x) => (dev.easy.done || {})[x.j] !== undefined);
  /**
   * One line each. `c`: D, t (the table, or null), s (your seat), i (its number), dev (what this browser keeps),
   * start (your seat as it was dealt), nights (this game's nights so far: round -> fed or not).
   */
  const MEASURE = {
    /* game: numbers */
    fedRun(c) {
      let best = 0, run = 0, last = null;
      for (const r of ids(c.nights).map(Number).sort((a, b) => a - b)) {
        run = c.nights[r] ? (last === r - 1 ? run : 0) + 1 : 0; last = r; best = Math.max(best, run);
      }
      return best;
    },
    buildingKinds: (c) => above(new Set(c.s.town.buildings.map((b) => b.id)).size, c.start ? new Set(c.start.town.buildings.map((b) => b.id)).size : 0),
    feasts: (c) => log(c.s).filter((l) => /^A feast:/.test(l.text)).length,
    waysLaid: (c) => [...Object.values(c.t.roads || {}), ...Object.values(c.t.rails || {})].flat().filter((x) => x === c.i).length,
    bargains: (c) => (c.t.deals || []).filter((d) => d.taken && (d.from === c.i || d.to === c.i)).length,
    castleSearched: (c) => ((c.s.castle || {}).searched || []).length,
    cleanCasts: (c) => (c.T.castsToday(c.t, c.i).marks || []).filter((m) => m === 'clean').length,
    heroLevel: (c) => above((c.s.hero || {}).level || 0, c.start && c.start.hero ? c.start.hero.level || 0 : 0),
    /* ever: sets of different things */
    mazeHearts: (c) => c.maze || [],
    placesReached: (c) => ids(c.dev.journal.places),
    digFinds: (c) => ((c.s.dig || {}).finds || []).map((f) => f.id),
    plantsFound: (c) => ((c.s.botany || {}).found || []).slice(),
    portsReached: (c) => (c.s.hero && c.s.hero.port ? [c.s.hero.port] : []),
    airAndDeep: (c) => jobsDone(c.D, c.dev, S(c.D).vehicles.air).map((x) => x.j),
    boatsMastered: (c) => [...new Set(jobsDone(c.D, c.dev, S(c.D).vehicles.boats).map((x) => x.v))],
    railsMastered: (c) => [...new Set(jobsDone(c.D, c.dev, S(c.D).vehicles.rails).map((x) => x.v))],
    skyFound: (c) => ids(c.dev.sky.found),
    booksRead: (c) => ids((c.s.castle || {}).read),
    questsDone: (c) => (c.s.quests ? c.s.quests.done : []).map((q) => q.id || q),
    monstersSlain: (c) => log(c.s).map((l) => (/ slays the (.+?): /.exec(l.text) || [])[1]).filter(Boolean),
    minotaur: (c) => (c.t.minotaurSlain && c.t.minotaurSlain.seat === c.i ? ['minotaur'] : []),
    cyclopsTrick: (c) => (log(c.s).some((l) => l.text === c.D.raw.library.words.sheepDone) ? ['sheep'] : []),
    goatAsleep: (c) => ((c.dev.easy.done || {})[S(c.D).vehicles.goat] !== undefined ? ['goat'] : []),
    beaconLit: (c) => ((c.s.castle || {}).beacon ? ['beacon'] : []),
  };
  /** A count that starts above nothing (a story's grown town, a hero carried on) earns only once you have raised it yourself. */
  const above = (n, start) => (n > start ? n : 0);

  /** The nights in a town's log: round -> 1 fed, 0 not. The log forgets its oldest lines (docs/js/engine.js keeps 400), so they are kept as they come. */
  function nightsOf(s) {
    const by = {};
    for (const l of log(s)) { if (/^(Fed the town|A feast):/.test(l.text)) { if (by[l.round] === undefined) by[l.round] = 1; } else if (/went unfed/.test(l.text)) by[l.round] = 0; }
    return by;
  }

  /* ------------------------------------------------------------ what is earned, kept on this device */
  const blank = () => ({ v: 1, won: {}, ever: {}, best: {}, nights: null });
  /** Two copies of the case (two tabs): nothing earned in either is lost. */
  function merge(a, b) {
    const out = blank();
    for (const x of [a, b]) {
      if (!x || x.v !== 1) continue;
      for (const [k, w] of Object.entries(x.won || {})) if (!out.won[k] || w.level > out.won[k].level) out.won[k] = w;
      for (const [k, l] of Object.entries(x.ever || {})) out.ever[k] = [...new Set([...(out.ever[k] || []), ...l])];
      for (const [k, n] of Object.entries(x.best || {})) out.best[k] = Math.max(out.best[k] || 0, n);
      if (x.nights) out.nights = x.nights;
    }
    return out;
  }

  /**
   * `store`: { read(key) -> string or null, write(key, string) }. The page gives localStorage; the check gives a plain object.
   */
  function keeper(D, store) {
    const spec = S(D), W = D.raw.components.world;
    const live = (path) => { const x = path.split('.').slice(1).reduce((o, k) => o && o[k], W); return !!(x && x.live); };
    const read = (k) => { try { return JSON.parse(store.read(k) || 'null') || {}; } catch (e) { return {}; } };
    let kept = merge(read(KEY), null), lastSaved = '';
    function keep() {
      kept = merge(read(KEY), kept);   // `kept` second: this tab's own nights
      const s = JSON.stringify(kept);
      if (s !== lastSaved) { lastSaved = s; store.write(KEY, s); }
    }
    /** The medals there are now: one that `needs` a thing not switched on waits, unless it is already earned. `has` may say more is on than the switch does (?minotaur=on). */
    let has = () => false;
    const list = () => spec.medals.filter((m) => !m.needs || live(m.needs) || has(m.needs) || kept.won[m.id]);
    const levels = (m) => (m.one ? [{ metal: m.one, n: 1 }] : m.levels.map((n, k) => ({ metal: spec.metals[k], n })));
    /** How far along a medal is: a count, whichever kind it is. */
    const count = (m) => (m.counts === 'ever' ? (kept.ever[m.measure] || []).length : kept.best[m.measure] || 0);
    const how = (m, n) => (n === 1 && m.once) || m.how.replace('{n}', n);

    /**
     * Look at a game and at what the browser keeps, and say what is newly earned, best first news last: [{ medal, metal, level, was }].
     * `at`: { T, t, i, start, key (this game), counts (false: not a game of your own, so nothing is read off it), town (false: the town is
     * not yours to run just now), maze (ids of mazes whose heart you stand in) }.
     */
    function look(at) {
      kept = merge(read(KEY), kept);   // another tab may have earned something since
      const dev = { journal: read('game1.world.journal'), sky: read('game1.world.nightsky'), easy: read('game1.easy') };
      const t = at.counts === false ? null : at.t, c = { D, T: at.T, t, i: at.i || 0, s: t ? t.seats[at.i || 0] : null, start: at.start || null, dev, maze: at.maze };
      let moved = false;
      if (t && !t.easy) {
        /* another game, or the same one begun again */
        if (!kept.nights || kept.nights.key !== at.key || ids(kept.nights.by).some((r) => Number(r) > t.round)) kept.nights = { key: at.key, by: {} };
        const now = nightsOf(c.s);
        for (const r of Object.keys(now)) if (kept.nights.by[r] !== now[r]) { kept.nights.by[r] = now[r]; moved = true; }
        c.nights = kept.nights.by;
      }
      const news = [];
      for (const m of list()) {
        if (m.from !== 'device' && !t) continue;
        if (m.from === 'table' && t.easy) continue;
        if (m.group === 'town' && at.town === false) continue;
        const v = MEASURE[m.measure](c);
        if (m.counts === 'ever') {
          const had = kept.ever[m.measure] || [], fresh = [...new Set(v)].filter((x) => !had.includes(x));
          if (fresh.length) { kept.ever[m.measure] = had.concat(fresh); moved = true; }
        } else if (v > (kept.best[m.measure] || 0)) { kept.best[m.measure] = v; moved = true; }
        const n = count(m), was = kept.won[m.id] ? kept.won[m.id].level : 0;
        const lv = levels(m), level = lv.filter((x) => n >= x.n).length;
        if (level > was) {
          kept.won[m.id] = { level, metal: lv[level - 1].metal, at: at.today || new Date().toISOString().slice(0, 10) }; moved = true;
          news.push({ medal: m, metal: lv[level - 1].metal, level, was });
        }
      }
      if (moved) keep();
      return news;
    }
    return { look, list, levels, count, how, won: (id) => kept.won[id] || null, get kept() { return kept; }, needs: (f) => { has = f; }, KEY };
  }

  /* ------------------------------------------------------------ the page: the card that says so, and the case */
  const CSS = `
  .md-rib { display: block; background: linear-gradient(90deg, transparent 0 0, var(--ra) 0 16%, var(--rb) 16% 24%, var(--ra) 24% 42%, var(--rb) 42% 58%, var(--ra) 58% 76%, var(--rb) 76% 84%, var(--ra) 84% 100%); }
  .md-hang { position: relative; display: block; margin: 0 auto; width: var(--w, 84px); }
  .md-hang .md-rib { position: absolute; left: 50%; top: 0; width: 38%; height: 30%; transform: translateX(-50%); clip-path: polygon(0 0, 100% 0, 100% 62%, 66% 100%, 34% 100%, 0 62%); box-shadow: inset 0 0 0 99px rgba(26,23,20,.12); }
  .md-hang .md-rib::after { content: ''; position: absolute; inset: 0; background: repeating-linear-gradient(0deg, rgba(0,0,0,.16) 0 1px, transparent 1px 3px), linear-gradient(90deg, rgba(0,0,0,.35), transparent 22%, transparent 78%, rgba(0,0,0,.35)); }
  .md-hang img { position: relative; display: block; width: 100%; height: auto; margin-top: 22%; filter: drop-shadow(0 3px 3px rgba(0,0,0,.55)); }

  .md-pop { display: none; align-items: center; gap: 12px; padding: 8px 14px 8px 10px; max-width: min(360px, calc(100vw - 24px)); border-radius: 8px; cursor: pointer; text-align: left;
    background: linear-gradient(180deg, #2f3d34, #223029); color: #ede4d1; border: 1.5px solid #c4882b; box-shadow: 0 6px 20px rgba(0,0,0,.45); font: 14px/1.3 Georgia, serif; }
  .md-pop.on { display: flex; animation: md-in .5s cubic-bezier(.2,1.3,.4,1); }
  .md-pop .md-hang { flex: none; --w: 86px; margin: -14px 0 0; transform-origin: 50% 0; animation: md-swing 2.6s ease-out; }
  .md-pop em { display: block; font-style: normal; font-size: 11.5px; letter-spacing: .08em; text-transform: uppercase; color: #e2b566; }
  .md-pop b { display: block; font-size: 18px; line-height: 1.2; margin: 1px 0 2px; }
  .md-pop small { display: block; font-size: 13px; opacity: .86; }
  .md-pop u { display: inline-block; margin-top: 4px; font-size: 13px; color: #e2b566; }
  @keyframes md-in { from { transform: translateY(-26px) scale(.92); opacity: 0; } to { transform: none; opacity: 1; } }
  @keyframes md-swing { 0% { transform: rotate(-16deg); } 22% { transform: rotate(11deg); } 44% { transform: rotate(-7deg); } 64% { transform: rotate(4deg); } 82% { transform: rotate(-2deg); } 100% { transform: none; } }

  .md-dim { position: fixed; inset: 0; z-index: 46; display: none; align-items: center; justify-content: center; background: rgba(26,23,20,.6); padding: 14px; box-sizing: border-box; }
  .md-dim.on { display: flex; }
  .md-case { position: relative; display: flex; flex-direction: column; width: min(780px, 100%); max-height: min(900px, 94dvh); box-sizing: border-box; padding: 13px; border-radius: 9px; font: 15px/1.4 Georgia, serif; color: #ede4d1;
    background: repeating-linear-gradient(91deg, rgba(0,0,0,.13) 0 1px, transparent 1px 5px, rgba(255,255,255,.03) 5px 6px, transparent 6px 11px), linear-gradient(160deg, #6d4526, #4a2d17 55%, #3a2211);
    box-shadow: 0 14px 44px rgba(0,0,0,.6), inset 0 1px 0 rgba(255,255,255,.22), inset 0 0 0 1px rgba(0,0,0,.5); }
  .md-head { display: flex; align-items: center; gap: 10px; padding: 0 2px 10px; }
  .md-head h2 { margin: 0; padding: 4px 14px 5px; border-radius: 3px; font: 700 18px/1.2 Georgia, serif; color: #2a1a0b; text-shadow: 0 1px 0 rgba(255,255,255,.35); background: linear-gradient(170deg, #dcb468, #b98a3c 60%, #a67a31); box-shadow: 0 1px 2px rgba(0,0,0,.6), inset 0 0 0 1px rgba(60,35,10,.45); }
  .md-head span { flex: 1; font-size: 14px; opacity: .9; }
  .md-case button, .md-case a.md-btn { font: 600 15px/1.2 Georgia, serif; min-height: 40px; padding: 8px 14px; border-radius: 6px; border: 1.5px solid #1a1714; background: #ede4d1; color: #1a1714; cursor: pointer; text-decoration: none; display: inline-flex; align-items: center; box-sizing: border-box; box-shadow: none; text-transform: none; letter-spacing: 0; }
  .md-case button:hover, .md-case a.md-btn:hover { background: #fff7e6; }
  .md-case :focus-visible { outline: 2px solid #e2b566; outline-offset: 2px; }
  .md-head button { min-width: 40px; justify-content: center; font-size: 20px; padding: 4px 10px; }
  .md-felt { overflow: auto; overscroll-behavior: contain; padding: 4px 14px 18px; border-radius: 4px; background: radial-gradient(120% 80% at 50% 0, #34493c, #22322a 70%, #1b2822); box-shadow: inset 0 3px 12px rgba(0,0,0,.75), inset 0 0 0 1px rgba(0,0,0,.6); }
  .md-felt h3 { display: flex; align-items: baseline; gap: 8px; margin: 16px 0 8px; font: 700 15px/1.2 Georgia, serif; color: #e2b566; border-bottom: 1px solid rgba(226,181,102,.28); padding-bottom: 5px; }
  .md-felt h3 small { font: 13px/1 Georgia, serif; color: #ede4d1; opacity: .75; }
  .md-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(116px, 1fr)); gap: 12px 10px; }
  .md-case button.md-well { display: flex; flex-direction: column; justify-content: flex-start; align-items: stretch; min-height: 0; padding: 4px 4px 8px; background: none; border: 0; color: #ede4d1; text-align: center; border-radius: 8px; font-weight: 400; }
  .md-case button.md-well:hover { background: rgba(255,255,255,.06); }
  .md-well b { font-size: 14.5px; line-height: 1.2; margin-top: 8px; }
  .md-well small { font-size: 12.5px; line-height: 1.3; opacity: .82; margin-top: 2px; }
  .md-well.no b { opacity: .85; }
  .md-hole { position: relative; display: block; width: var(--w, 84px); aspect-ratio: 530 / 698; margin: 0 auto; }
  .md-hole::before, .md-hole::after { content: ''; position: absolute; left: 50%; transform: translateX(-50%); border-radius: 50%; background: #18231d; box-shadow: inset 0 3px 7px rgba(0,0,0,.85), 0 1px 0 rgba(255,255,255,.10); }
  .md-hole::before { width: 17%; aspect-ratio: 1; top: 21%; }
  .md-hole::after { width: 90%; aspect-ratio: 1; bottom: 4%; }
  .md-hole i { position: absolute; z-index: 1; left: 0; right: 0; bottom: 33%; font: 700 34px/1 Georgia, serif; font-style: normal; text-align: center; color: rgba(226,181,102,.45); }
  .md-bar { display: block; height: 6px; margin: 6px 14% 0; border-radius: 3px; background: rgba(0,0,0,.5); overflow: hidden; }
  .md-bar i { display: block; height: 100%; background: #c4882b; }

  .md-one { display: flex; gap: 22px; align-items: center; padding: 18px 4px 6px; }
  .md-one .md-hang, .md-one .md-hole { flex: none; --w: min(300px, 42vw); } .md-one .md-hole i { bottom: 32%; font-size: 84px; }
  .md-one h3 { border: 0; margin: 0 0 4px; font-size: 23px; color: #ede4d1; padding: 0; }
  .md-one p { margin: 0 0 9px; }
  .md-one .md-metal { color: #e2b566; font-weight: 700; }
  .md-one .md-steps { list-style: none; margin: 0 0 12px; padding: 0; }
  .md-one .md-steps li { padding: 5px 0 5px 24px; position: relative; opacity: .8; }
  .md-one .md-steps li::before { content: ''; position: absolute; left: 1px; top: 9px; width: 13px; height: 13px; border-radius: 50%; box-sizing: border-box; border: 1.5px solid var(--m); }
  .md-one .md-steps li.got { opacity: 1; } .md-one .md-steps li.got::before { background: var(--m); }
  .md-one .md-bar { margin: 5px 0 0; max-width: 240px; }
  .md-one .md-key { font-size: 13px; opacity: .82; margin-top: 8px; }
  .md-acts { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
  @media (max-width: 700px) {
    .md-dim { padding: 6px; } .md-case { padding: 9px; max-height: 97dvh; } .md-felt { padding: 2px 8px 14px; }
    .md-grid { grid-template-columns: repeat(3, 1fr); gap: 10px 4px; } .md-well b { font-size: 13.5px; } .md-well small { font-size: 12px; }
    .md-one { flex-direction: column; text-align: left; gap: 12px; padding-top: 10px; align-items: stretch; } .md-one .md-hang, .md-one .md-hole { --w: min(230px, 60vw); align-self: center; }
    /* a phone's bar is full already: there the case is opened from Settings, and from the card that says one is earned */
    #b-medals { display: none; }
  }
  @media (prefers-reduced-motion: reduce) { .md-pop.on, .md-pop .md-hang { animation: none; } }`;
  const METAL = { bronze: '#b9793f', silver: '#c9c8c4', gold: '#e2b04a' };

  /**
   * `page`: { now() -> what look() is given (or null when there is no game), busy() -> true while a pop-up must wait,
   * date(iso) -> words (optional) }. Returns { tick, maze, open, close, toggle, isOpen, keeper }.
   */
  function mount(D, page) {
    const doc = global.document, spec = S(D), W = spec.words, P = page.base || 'medals/', F = page.files || '../models/medals/';
    const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const fill = (s, o) => s.replace(/\{(\w+)\}/g, (m, k) => (o[k] === undefined ? m : o[k])), cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);
    const K = keeper(D, { read: (k) => { try { return global.localStorage.getItem(k); } catch (e) { return null; } }, write: (k, v) => { try { global.localStorage.setItem(k, v); } catch (e) { /* private window: they last as long as the tab */ } } });
    if (page.has) K.needs(page.has);
    const style = doc.createElement('style'); style.textContent = CSS; doc.head.appendChild(style);
    const pop = doc.createElement('div'); pop.className = 'md-pop'; pop.id = 'medalpop'; pop.setAttribute('role', 'status'); doc.body.appendChild(pop);
    const dim = doc.createElement('div'); dim.className = 'md-dim'; dim.setAttribute('role', 'dialog'); dim.setAttribute('aria-modal', 'true'); dim.setAttribute('aria-label', W.title); doc.body.appendChild(dim);
    if (global.Hud) global.Hud.place(pop, { id: 'medalpop', docks: ['top-centre', 'top-right'], order: 0, priority: 7, insist: true });

    const sound = (s) => { if (global.Looks && global.Looks.sound) global.Looks.sound(s); };
    const rib = (m) => { const g = spec.groups.find((x) => x.id === m.group); return `--ra:${g.ribbon[0]};--rb:${g.ribbon[1]}`; };
    const hang = (m, metal, lazy) => `<span class="md-hang" style="${rib(m)}"><i class="md-rib"></i><img src="${esc(P)}${m.id}-${metal}.webp" alt="${esc(`${cap(metal)}: ${m.art}`)}" width="530" height="598"${lazy ? ' loading="lazy"' : ''} draggable="false"></span>`;

    /* ---- one is earned: a card at the top of the screen for a moment. Many at once (the first day with a case) are told together. */
    const queue = []; let timer = null, up = null;
    const news = (list) => { if (!list.length) return; if (list.length > spec.pop.most) queue.push({ many: list.length, x: list[list.length - 1] }); else for (const x of list) queue.push({ x }); next(); if (isOpen()) draw(); };
    function next() {
      if (up || !queue.length) return;
      if (page.busy && page.busy()) { clearTimeout(timer); timer = setTimeout(next, 700); return; }
      const { x, many } = up = queue.shift(), m = x.medal;
      pop.innerHTML = hang(m, x.metal) + (many
        ? `<span><b>${esc(fill(W.many, { n: many }))}</b><small>${esc(W.manyHow)}</small><u>${esc(W.see)}</u></span>`
        : `<span><em>${esc(m.secret ? W.secretEarned : x.was ? fill(W.better, { metal: x.metal }) : cap(fill(W.earned, { metal: x.metal })))}</em><b>${esc(m.name)}</b><small>${esc(K.how(m, K.levels(m)[x.level - 1].n))}</small><u>${esc(W.see)}</u></span>`);
      pop.onclick = () => { hush(); open(many ? null : m.id); };
      pop.classList.add('on'); sound('good');
      clearTimeout(timer); timer = setTimeout(hush, spec.pop.seconds * 1000);
    }
    function hush() { clearTimeout(timer); pop.classList.remove('on'); up = null; timer = setTimeout(next, 350); }

    /* ---- the case */
    let one = null, back = null;
    const isOpen = () => dim.classList.contains('on');
    const shown = (m) => !m.secret || K.won(m.id);
    /** The next level up that is not earned yet, or null. */
    const after = (m) => K.levels(m)[K.won(m.id) ? K.won(m.id).level : 0] || null;
    const bar = (m, l) => (l && l.n > 1 && K.count(m) > 0 ? `<span class="md-bar" title="${esc(fill(W.progress, { n: K.count(m), of: l.n }))}"><i style="width:${Math.round((100 * Math.min(K.count(m), l.n)) / l.n)}%"></i></span>` : '');
    function wells() {
      const all = K.list();
      return `<div class="md-felt">${all.some((m) => K.won(m.id)) ? '' : `<p>${esc(W.empty)}</p>`}` + spec.groups.map((g) => {
        const mine = all.filter((m) => m.group === g.id); if (!mine.length) return '';
        return `<h3>${esc(g.name)} <small>${esc(fill(W.count, { n: mine.filter((m) => K.won(m.id)).length, of: mine.length }))}</small></h3><div class="md-grid">` + mine.map((m) => {
          const w = K.won(m.id), l = after(m);
          if (w) return `<button class="md-well" data-md="${m.id}">${hang(m, w.metal, true)}<b>${esc(m.name)}</b><small>${esc(cap(w.metal))}</small></button>`;
          if (!shown(m)) return `<button class="md-well no" data-md="${m.id}"><span class="md-hole"><i>?</i></span><b>${esc(W.secret)}</b><small>${esc(W.secretHow)}</small></button>`;
          return `<button class="md-well no" data-md="${m.id}"><span class="md-hole"></span><b>${esc(m.name)}</b><small>${esc(K.how(m, l.n))}</small>${bar(m, l)}</button>`;
        }).join('') + '</div>';
      }).join('') + '</div>';
    }
    function single(m) {
      const w = K.won(m.id), l = after(m), file = w && `${F}${m.id}-${w.metal}.stl`;
      const date = w && (() => { try { return new Date(`${w.at}T12:00:00`).toLocaleDateString(undefined, { day: 'numeric', month: 'long', year: 'numeric' }); } catch (e) { return w.at; } })();
      const steps = shown(m) ? `<ul class="md-steps">${K.levels(m).map((x, k) => `<li class="${w && w.level > k ? 'got' : ''}" style="--m:${METAL[x.metal]}">${esc(cap(x.metal))}: ${esc(K.how(m, x.n))}${l === x ? bar(m, x) + (x.n > 1 ? `<small>${esc(fill(W.progress, { n: K.count(m), of: x.n }))}</small>` : '') : ''}</li>`).join('')}</ul>` : `<p>${esc(W.secretHow)}</p>`;
      return `<div class="md-felt"><div class="md-one">${w ? hang(m, w.metal) : `<span class="md-hole">${shown(m) ? '' : '<i>?</i>'}</span>`}<div><h3>${esc(shown(m) ? m.name : W.secret)}</h3>` +
        (w ? `<p><span class="md-metal">${esc(cap(w.metal))}.</span> ${esc(fill(W.on, { date }))}</p>` : '') + steps +
        `<div class="md-acts"><button data-md="back">${esc(W.back)}</button>${w ? `<a class="md-btn" href="${esc(file)}" download="${esc(`${m.id}-${w.metal}.stl`)}">${esc(W.file)}</a>` : ''}</div>${w ? `<p class="md-key">${esc(spec.print.words)}</p>` : ''}</div></div></div>`;
    }
    function draw() {
      const all = K.list(), m = one && all.find((x) => x.id === one), felt = dim.querySelector('.md-felt'), top = felt && !m ? felt.scrollTop : 0;
      dim.innerHTML = `<div class="md-case"><div class="md-head"><h2>${esc(W.title)}</h2><span>${esc(fill(W.count, { n: all.filter((x) => K.won(x.id)).length, of: all.length }))}</span><button data-md="close" title="${esc(W.close)} (Esc)" aria-label="${esc(W.close)}">×</button></div>${m ? single(m) : wells()}</div>`;
      if (!m) dim.querySelector('.md-felt').scrollTop = top || scrolled;
    }
    let scrolled = 0;
    dim.addEventListener('click', (e) => {
      const b = e.target.closest('[data-md]');
      if (!b) { if (e.target === dim) close(); return; }
      const v = b.dataset.md;
      if (v === 'close') close();
      else if (v === 'back') { const id = one; one = null; draw(); focus(id); }
      else { scrolled = dim.querySelector('.md-felt').scrollTop; one = v; draw(); focus('back'); }
    });
    const focus = (v) => { const b = dim.querySelector(`[data-md="${v}"]`); if (b) b.focus({ preventScroll: true }); };
    function open(id) { if (!isOpen()) back = doc.activeElement; one = id || null; scrolled = 0; dim.classList.add('on'); draw(); focus(id ? 'back' : 'close'); sound('open'); }
    function close() { if (!isOpen()) return; dim.classList.remove('on'); dim.innerHTML = ''; one = null; if (back && back.focus) back.focus({ preventScroll: true }); next(); }
    global.addEventListener('keydown', (e) => {
      if (!isOpen() || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === 'Escape') { e.preventDefault(); e.stopImmediatePropagation(); if (one) { const id = one; one = null; draw(); focus(id); } else close(); return; }
      if (e.key === 'Tab') { const f = [...dim.querySelectorAll('button, a[href]')], k = f.indexOf(doc.activeElement); if (e.shiftKey ? k <= 0 : k === f.length - 1) { e.preventDefault(); f[e.shiftKey ? f.length - 1 : 0].focus(); } }
      e.stopImmediatePropagation();   // the case is over the world: no key walks you about under it
    }, true);

    /* ---- looking: only when something moved, since the page asks four times a second */
    let sig = '';
    function tick(force) {
      const at = page.now(); if (!at) return;
      const s = at.counts === false || !at.t ? null : at.t.seats[at.i], own = (k) => { try { return (global.localStorage.getItem(k) || '').length; } catch (e) { return 0; } };
      const is = [at.key, at.counts, at.town, at.t && at.t.round, s && log(s).length, s && log(s).length && log(s)[log(s).length - 1].text, s && s.town.buildings.length, s && s.hero && [s.hero.port, s.hero.level], at.t && at.moves,
        s && at.T.castsToday(at.t, at.i).marks.length, own('game1.world.journal'), own('game1.world.nightsky'), own('game1.easy')].join('|');
      if (is === sig && !force) return;
      sig = is; news(K.look(at));
    }
    /** You stand in the heart of a maze: `id` says which one, since every game deals its own. */
    function maze(id) { const at = page.now(); if (at) news(K.look({ ...at, maze: at.counts === false ? [] : [id] })); }

    return { tick, maze, open, close, toggle: () => (isOpen() ? close() : open()), isOpen, keeper: K, news };
  }

  global.Medals = { on, keeper, mount, MEASURE, KEY };
})(typeof window !== 'undefined' ? window : globalThis);
