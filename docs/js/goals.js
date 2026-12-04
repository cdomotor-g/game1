/*
 * game1 goals - one goal on screen at all times (GOOD-TO-GREAT 1.2). The words
 * are data/goals.json: a chain taken in order, then goals that come from the
 * town's state ("Get food in"). A goal is advice, never a rule: it scores
 * nothing and nothing here moves the game. It reads the table, and the player's
 * own moves as the page keeps them, the way docs/js/tutorial.js reads them.
 *
 * Two halves, like the tutorial. The pure half (DONE, WHEN, LIVE, pick) has no
 * DOM and is what tools/check-goals.mjs runs. The page half (mount) draws the
 * goal card and says when a goal of the chain is done.
 */
(function (global) {
  'use strict';

  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  /* ---------------------------------------------------------------- pure */

  /** The player's own moves, as the page keeps them: { a } alone, { s, a } on a server. */
  const myMoves = (c) => (c.moves || []).filter((m) => m.a && (m.s || 0) === c.me).map((m) => m.a);

  /**
   * When a goal of the chain is done, by the key its `done` names. `c` is
   * { D, E, t, me, tw, moves }; `d` is the goal's own `done` block.
   */
  const DONE = {
    owns: (c, d) => c.tw.buildings.filter((b) => b.id === d.owns).length >= (d.atLeast || 1),
    founded: (c, d) => c.tw.buildings.some((b) => b.id === d.founded) || c.tw.sites.some((s) => s.id === d.founded),
    moved: (c, d) => myMoves(c).some((a) => a.kind === d.moved && (!d.id || String(a.id || '').startsWith(d.id))),
    stock: (c, d) => (c.tw.stock[d.stock] || 0) >= (d.atLeast || 1),
  };
  const doneKey = (d) => Object.keys(d || {}).find((k) => DONE[k]);
  const isDone = (c, g) => { const k = doneKey(g.done); return !!k && DONE[k](c, g.done); };

  /** What one town eats tonight and the food and drink it holds - the tutorial's own sum, so the two never disagree. */
  const larder = (c) => global.Tutorial.larder(c.D, c.tw);
  const ripeJob = (c) => c.E.jobs(c.tw).find((j) => j.recipe.site && j.recipe.site.ripeCrop && c.tw.pending.some((p) => p.kind === 'crop' && p.crop === j.recipe.site.ripeCrop && p.roundsLeft <= 0));

  /** When a goal that comes from the town's state holds, by the name its `when` gives. */
  const WHEN = {
    hungry: (c) => c.t.phase === 'actions' && (() => { const l = larder(c); return l.held < l.mouths; })(),
    lastRound: (c) => c.t.phase === 'actions' && c.t.round === c.D.rules.victory.gameLengthRounds,
    unrest: (c) => c.tw.unrest > 0 && c.tw.unrest >= c.D.rules.population.starvation.unrestToRiot - 1,
    ripe: (c) => !!ripeJob(c),
    weeds: (c) => (c.tw.weeds || 0) >= c.D.raw.flora.weeds.spreadFrom,
    fieldEmpty: (c) => c.E.ownedBuilding(c.tw, 'farm') && c.E.jobs(c.tw).some((j) => /^sow-/.test(j.recipe.id) && !j.blockers.includes('no free field slot')),
    bedsFull: (c) => c.tw.workers >= c.E.bedsOf(c.tw),
    hoursLeft: (c) => c.t.phase === 'actions' && c.E.remainingEffort(c.tw) > 0,
    always: () => true,
  };

  /** The figures a goal's {{live.x}} reads off the table at the moment. */
  const LIVE = {
    need: (c) => larder(c).mouths,
    held: (c) => larder(c).held,
    unrest: (c) => c.tw.unrest,
    crop: (c) => { const j = ripeJob(c); return j ? c.D.name('commodity', j.recipe.site.ripeCrop).toLowerCase() : 'crop'; },
    weeds: (c) => c.tw.weeds || 0,
    workers: (c) => c.tw.workers,
    left: (c) => c.E.remainingEffort(c.tw),
  };

  /** A goal's words with its tokens filled: {{path}} off the bundle (the tutorial's own fill), {{live.x}} off the table. */
  function fill(text, c) {
    const s = String(text || '').replace(/\{\{live\.(\w+)\}\}/g, (m, k) => (LIVE[k] ? String(LIVE[k](c)) : m));
    return global.Tutorial.fill(s, c.D.raw);
  }

  /**
   * The goal to show now: { goal, step, of, chain } - step and of count the
   * chain (step is 0-based, of its length); chain is true while it is a chain
   * goal. An urgent state goal comes before the chain; otherwise the chain's
   * first goal not done, then the first state goal that holds.
   */
  function pick(c, G) {
    G = G || c.D.raw.goals;
    const done = G.chain.filter((g) => isDone(c, g)).length;
    const next = G.chain.find((g) => !isDone(c, g));
    const urgent = G.then.find((g) => g.urgent && WHEN[g.when] && WHEN[g.when](c));
    if (urgent) return { goal: urgent, step: done, of: G.chain.length, chain: false };
    if (next) return { goal: next, step: G.chain.indexOf(next), of: G.chain.length, chain: true };
    const state = G.then.find((g) => WHEN[g.when] && WHEN[g.when](c));
    return { goal: state || G.then[G.then.length - 1], step: done, of: G.chain.length, chain: false };
  }
  /** The ids of the chain's goals that are done. */
  const doneIds = (c, G) => (G || c.D.raw.goals).chain.filter((g) => isDone(c, g)).map((g) => g.id);

  /* ---------------------------------------------------------------- page */

  const CSS = `
  .goal { position: fixed; left: 12px; top: 64px; width: min(300px, calc(100vw - 24px)); padding: 8px 12px 8px; background: var(--paper, #f3ead6); color: var(--ink, #1a1714); border: 2px solid var(--ink, #1a1714); border-left: 8px solid var(--moss, #5d6b3a); box-shadow: 0 3px 0 rgba(26,23,20,.3); z-index: 25; display: none; font-size: 13px; cursor: pointer; }
  .goal .g-kick { font-size: 11px; letter-spacing: .08em; text-transform: uppercase; opacity: .75; display: flex; justify-content: space-between; gap: 8px; }
  .goal h3 { margin: 2px 0 3px; font-size: 16px; line-height: 1.15; }
  .goal p { margin: 0; }
  .goal .g-law { font-size: 11px; opacity: .8; margin-top: 4px; }
  .goal.folded p { display: none; }
  .goal.ticked { animation: goal-tick .9s ease-out; }
  .goal .g-dots { letter-spacing: 2px; }
  @keyframes goal-tick { 0% { transform: scale(1.06); background: #e8f0c8; } 100% { transform: none; } }
  @media (max-width: 700px) { .goal { top: auto; bottom: 150px; width: min(260px, calc(100vw - 24px)); } }
  `;

  /**
   * The goal card. hooks: { table, game, me, hidden: () => bool, done: (goal) => void }.
   * `hidden` says when the card should stand aside (the tutorial's coach is on
   * screen, the night is up, the page is only watching); `done` is told when a
   * goal of the chain ticks off, so the page can say so.
   */
  function mount(D, hooks) {
    const doc = global.document;
    const st = doc.createElement('style'); st.textContent = CSS; doc.head.appendChild(st);
    const el = doc.createElement('div'); el.className = 'goal'; el.id = 'goal'; el.setAttribute('role', 'status'); el.title = 'Your goal: the next useful thing to do. Click to fold the reason away.';
    doc.body.appendChild(el);
    let folded = false, was = null, said = '';
    try { folded = global.localStorage.getItem('game1.world.goalFolded') === '1'; } catch (e) { /* none kept */ }
    el.addEventListener('click', (e) => { if (e.target.closest('a')) return; folded = !folded; try { global.localStorage.setItem('game1.world.goalFolded', folded ? '1' : '0'); } catch (x) { /* */ } draw(true); });
    const law = (D.raw.tutorial.links || {}).law || '../book/law.html#s';
    function ctx() { const t = hooks.table(), me = hooks.me(); return { D, E: global.Engine, t, me, tw: t.seats[me].town, moves: (hooks.game() || {}).moves }; }
    function draw(force) {
      const t = hooks.table();
      if (!t || hooks.hidden()) { el.style.display = 'none'; return; }
      const c = ctx(), p = pick(c), ids = doneIds(c);
      if (was) for (const id of ids) if (!was.includes(id)) { const g = D.raw.goals.chain.find((x) => x.id === id); if (hooks.done) hooks.done(g); el.classList.remove('ticked'); void el.offsetWidth; el.classList.add('ticked'); }
      was = ids;
      const dots = D.raw.goals.chain.map((g) => (ids.includes(g.id) ? '●' : '○')).join('');
      const html = `<div class="g-kick"><span>${p.chain ? `Goal ${p.step + 1} of ${p.of}` : p.goal.urgent ? 'Now' : 'Next'}</span><span class="g-dots" title="${ids.length} of ${p.of} first goals done">${dots}</span></div>` +
        `<h3>${esc(fill(p.goal.name, c))}</h3><p>${esc(fill(p.goal.text, c))}</p>` +
        `<p class="g-law">${(p.goal.law || []).map((n) => `<a href="${esc(law + n)}" target="_blank" rel="noopener">Law ${esc(n)}</a>`).join(' · ')}</p>`;
      el.classList.toggle('folded', folded);
      if (force || html !== said) { said = html; el.innerHTML = html; }
      el.style.display = 'block';
      /* under the bar, whatever height the look gives it (a phone keeps it low, from the CSS) */
      const bar = doc.getElementById('bar');
      if (bar && global.innerWidth > 700) {
        /* below every part of the bar that stands over the card's column - the bar wraps onto a second row when it fills */
        const right = el.getBoundingClientRect().right || 320;
        const low = [...bar.children].map((c) => c.getBoundingClientRect()).filter((r) => r.width && r.left < right).reduce((m, r) => Math.max(m, r.bottom), 56);
        el.style.top = `${Math.round(low + 8)}px`;
      } else el.style.top = '';
    }
    global.setInterval(() => draw(false), 700);
    return { draw, pick: () => pick(ctx()), done: () => doneIds(ctx()) };
  }

  global.Goals = { DONE, WHEN, LIVE, fill, pick, doneIds, isDone, doneKey, mount };
})(typeof window !== 'undefined' ? window : globalThis);
