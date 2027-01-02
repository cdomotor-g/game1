/* The abandoned castle's puzzles on screen (P-131, PROPOSED): a beam to lift with a pole, a board of gears,
 * and the two models in the workshop, drawn flat and big enough for a finger.
 *
 * THE RULES EXIST ONCE. Whether a push lifts the beam and where a turn goes from tooth to tooth is docs/js/clockwork.js;
 * every answer is a `clock` move through the page's act(), and what came of it is the table's own words. What is kept
 * here is only what a finger is holding: the gear picked up, the pins it was put on, the place the stone stands.
 * Once a thing is done it can be tried again at any level for the fun of it, and then nothing is moved at the table.
 *
 * Made for a phone held in one hand: nothing to press is under 44 pixels, nothing needs a drag.
 * The gears are drawn with the teeth they have, at the distance those teeth need, so what meshes here would mesh in brass.
 *
 * Mounted by docs/world/index.html:
 *   const clock = ClockPlay.mount(D, { table, me, act, sound, onOpen, onDone });
 *   clock.open('beam' | 'gears' | 'crane' | 'windmill' | 'bird'); clock.card(title, lines, button); clock.close(); clock.isOpen();
 */
(function (global) {
  'use strict';

  const CSS = `
    .cw-dim { position: fixed; inset: 0; z-index: 47; display: none; align-items: center; justify-content: center; background: rgba(20,17,14,.55); padding: 10px; }
    .cw-sheet { width: min(680px, 100%); max-height: 96vh; max-height: 96dvh; overflow: auto; -webkit-overflow-scrolling: touch; background: var(--paper); color: var(--ink); border: 2px solid var(--ink); border-top: 8px solid var(--ochre); box-shadow: 0 4px 0 rgba(26,23,20,.35); padding: 10px 14px 14px; font-size: 16px; line-height: 1.4; }
    .cw-sheet header { display: flex; align-items: center; gap: 10px; margin-bottom: 6px; } .cw-sheet header h2 { margin: 0; font-size: 20px; flex: 1; line-height: 1.15; }
    :where(.cw-sheet) button { background: rgba(255,255,255,.5); color: var(--ink); border: 1.5px solid var(--ink); border-radius: 8px; box-shadow: 0 2px 0 rgba(26,23,20,.28); } :where(.cw-sheet) button.go { background: var(--green); color: #fff; }
    .cw-sheet button { min-height: 44px; min-width: 44px; touch-action: manipulation; font-size: 15px; } .cw-sheet button:disabled { opacity: .45; } .cw-sheet header button { padding: 0; font-size: 20px; line-height: 1; }
    .cw-levels { display: flex; gap: 6px; margin: 0 0 6px; } .cw-levels button { flex: 1; padding: 2px 6px; line-height: 1.15; } .cw-levels button[aria-pressed=true] { background: var(--ochre); color: #1a1714; font-weight: bold; } .cw-levels small { display: block; font-weight: normal; font-size: 11px; }
    .cw-ask { margin: 6px 0; font-weight: bold; } .cw-say { margin: 6px 0; padding: 7px 11px; border-left: 5px solid var(--ochre); background: rgba(180,140,60,.14); } .cw-say.bad { border-left-color: var(--oxide); } .cw-say small { display: block; margin-top: 3px; font-size: 14px; }
    .cw-help { margin: 6px 0; padding: 7px 11px; border: 2px dashed var(--fox); font-size: 15px; } .cw-help b { display: block; font-size: 13px; }
    .cw-board { display: block; width: 100%; max-height: 56vh; border: 2px solid var(--ink); background: #4a3a2b; touch-action: manipulation; -webkit-user-select: none; user-select: none; }
    .cw-board .tap { cursor: pointer; } .cw-board .tap:focus { outline: none; } .cw-board .tap:focus-visible .ring { stroke: #fff; stroke-width: .7; }
    .cw-tray { display: flex; gap: 8px; flex-wrap: wrap; align-items: stretch; margin: 8px 0 0; } .cw-tray button { flex: 1 1 64px; max-width: 110px; padding: 2px 4px 4px; line-height: 1.1; font-size: 13px; } .cw-tray button svg { display: block; width: 46px; height: 46px; margin: 0 auto; } .cw-tray button.held { outline: 4px solid var(--oxide); } .cw-tray p { margin: 0; align-self: center; flex: 1 1 150px; font-size: 14px; }
    .cw-row { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; } .cw-row > button { flex: 1 1 130px; padding: 6px 10px; } .cw-sheet > .cw-row:last-child { position: sticky; bottom: -14px; padding: 6px 0 14px; margin-bottom: -14px; background: var(--paper); }
    .cw-places { display: flex; gap: 6px; margin-top: 8px; } .cw-places button { flex: 1; padding: 4px 2px; line-height: 1.15; font-size: 14px; } .cw-places button[aria-pressed=true] { background: var(--ochre); color: #1a1714; font-weight: bold; }
    .cw-sum { display: flex; gap: 8px; margin: 8px 0 0; text-align: center; font-size: 14px; } .cw-sum span { flex: 1; padding: 5px 4px; border: 1px solid var(--fox); } .cw-sum b { display: block; font-size: 18px; }
    .cw-step { display: flex; align-items: center; gap: 8px; flex: 1 1 200px; } .cw-step span { flex: 1; text-align: center; font-size: 13px; line-height: 1.1; } .cw-step span b { display: block; font-size: 24px; } .cw-step button { width: 50px; font-size: 24px; line-height: 1; }
    .cw-learn { margin: 8px 0 0; padding: 7px 11px; border: 1px solid var(--fox); font-size: 14px; }
    @media (max-width: 420px) { .cw-dim { padding: 4px; } .cw-sheet { padding: 8px 8px 10px; font-size: 15px; } .cw-sheet header h2 { font-size: 18px; } .cw-levels small { display: none; } .cw-sheet > .cw-row:last-child { bottom: -10px; padding-bottom: 10px; margin-bottom: -10px; } }
  `;
  const r2 = (n) => Math.round(n * 100) / 100, TAU = Math.PI * 2;
  const METAL = { 8: ['#b9bdc0', '#6d7276'], 12: ['#a7adb2', '#5f656a'], 16: ['#d9b25a', '#8a6a2a'], 20: ['#9fa6ab', '#565c61'], 24: ['#cfa145', '#7d5d22'] };

  /** A gear of T teeth, its middle at 0 0, one tooth as wide as the next gap; the first tooth points right. */
  function gearPath(T, m = 1) {
    const r = (T * m) / 2, tip = r + 0.92 * m, root = r - 1.12 * m, step = TAU / T, p = [];
    for (let i = 0; i < T; i++) for (const [d, q] of [[-0.36, root], [-0.25, r], [-0.13, tip], [0.13, tip], [0.25, r], [0.36, root]]) { const a = i * step + d * step; p.push(`${r2(q * Math.cos(a))} ${r2(q * Math.sin(a))}`); }
    return `M${p.join('L')}Z`;
  }
  function gearArt(T, { m = 1, mark = true, label = true } = {}) {
    const r = (T * m) / 2, [fill, line] = METAL[T] || METAL[16], rim = r - 2.6 * m, hub = Math.max(1.5 * m, r * 0.2), n = T < 20 ? 4 : T === 20 ? 5 : 6;
    let holes = '';
    if (rim > hub * 1.9) for (let i = 0; i < n; i++) { const a = ((i + 0.5) / n) * TAU, w = TAU / n / 2 - 0.17, q = (rr, aa) => `${r2(rr * Math.cos(aa))} ${r2(rr * Math.sin(aa))}`; holes += `M${q(hub * 1.5, a - w * 0.55)}L${q(rim, a - w)}A${r2(rim)} ${r2(rim)} 0 0 1 ${q(rim, a + w)}L${q(hub * 1.5, a + w * 0.55)}Z`; }
    return `<path d="${gearPath(T, m)}${holes}" fill="${fill}" fill-rule="evenodd" stroke="${line}" stroke-width="${0.22 * m}" stroke-linejoin="round"/>` +
      (mark ? `<circle cx="${r2(r - 1.9 * m)}" cy="0" r="${0.62 * m}" fill="#b3372b"/>` : '') + `<circle r="${r2(hub)}" fill="${line}"/>` + (label ? '' : '');
  }

  function mount(D, page) {
    const doc = global.document, K = global.Clockwork, C = () => D.raw.clockwork;
    const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const style = doc.createElement('style'); style.textContent = CSS; doc.head.appendChild(style);
    const dim = doc.createElement('div'); dim.className = 'cw-dim'; doc.body.appendChild(dim);
    dim.addEventListener('click', (e) => { if (e.target === dim) close(); });
    const still = () => { try { return global.matchMedia('(prefers-reduced-motion: reduce)').matches; } catch (e) { return false; } };
    const sound = (n) => { if (page.sound) page.sound(n); };

    let at = null, said = null, run = 0, busy = false;
    let fun = { beam: 'easy', gears: 'easy' };         // the level of a try made for fun, once it is done
    let hand = { pins: {}, handle: 0, gear: null, k: null, key: '' }, crane = { n: 1, at: 2 }, mill = 0;

    const view = () => { const t = page.table(); return t && t.clockwork ? K.view(t, page.me()) : null; };
    const top = (title) => `<header><h2>${esc(title)}</h2><button data-cw="close" title="Close (Esc)" aria-label="Close">×</button></header>`;
    const levelOf = (v, what) => (what === 'beam' ? v.beam : v.door) ? fun[what] : v.level;
    const levels = (now) => `<div class="cw-levels" role="group" aria-label="How hard">${C().levels.map((l) => `<button data-cw="level" data-level="${l.id}" aria-pressed="${l.id === now}">${esc(l.name)}<small>${esc(l.words)}</small></button>`).join('')}</div>`;
    const saying = () => (said ? `<div class="cw-say${said.bad ? ' bad' : ''}" role="status">${said.lines.map(esc).join('<br>')}${said.hint ? `<small>${esc(said.hint)}</small>` : ''}</div>` : '');
    /** The way on, once it has just been done at the table. */
    const won = (what) => (said && said.won ? `<button class="go" data-cw="close">${what === 'beam' ? 'Go under the beam' : 'Go in'}</button>` : '');
    /** A move at the table, and what it said of it. */
    function move(a) {
      const t = page.table(), log = t.seats[page.me()].town.log, n = log.length, ok = page.act({ kind: 'clock', ...a }), lines = log.slice(n).filter((l) => ok ? l.kind !== 'bad' : l.kind === 'bad').map((l) => l.text);
      return { ok: ok !== false, lines };
    }

    /* ------------------------------------------------------------ the beam */

    /** One small person, feet at 0 0, `s` high. */
    const person = (x, y, s, colour, lean = 0, more = '') => `<g transform="translate(${r2(x)} ${r2(y)}) rotate(${lean})" ${more}><path d="M${-0.2 * s} 0L${-0.13 * s} ${-0.36 * s}L${0.13 * s} ${-0.36 * s}L${0.2 * s} 0L${0.07 * s} 0L0 ${-0.24 * s}L${-0.07 * s} 0Z" fill="#3b332c"/><rect x="${-0.16 * s}" y="${-0.72 * s}" width="${0.32 * s}" height="${0.4 * s}" rx="${0.1 * s}" fill="${colour}"/><circle cy="${-0.85 * s}" r="${0.15 * s}" fill="#e2b98f"/><path d="M${-0.155 * s} ${-0.86 * s}A${0.155 * s} ${0.155 * s} 0 0 1 ${0.155 * s} ${-0.86 * s}Z" fill="#5a3a22"/></g>`;
    const sitting = (x, y, s, colour) => `<g transform="translate(${r2(x)} ${r2(y)})"><path d="M${-0.1 * s} ${-0.06 * s}H${0.3 * s}V${0.3 * s}H${0.17 * s}V${0.08 * s}H${-0.1 * s}Z" fill="#3b332c" stroke="#3b332c" stroke-width="${0.05 * s}" stroke-linejoin="round"/><rect x="${-0.16 * s}" y="${-0.46 * s}" width="${0.32 * s}" height="${0.46 * s}" rx="${0.1 * s}" fill="${colour}"/><circle cy="${-0.6 * s}" r="${0.15 * s}" fill="#e2b98f"/><path d="M${-0.155 * s} ${-0.61 * s}A${0.155 * s} ${0.155 * s} 0 0 1 ${0.155 * s} ${-0.61 * s}Z" fill="#5a3a22"/></g>`;
    const FOLK = ['#8f3b2e', '#3f6b57', '#3b5a86', '#a77b2c'];

    /** The pole, the stone, the beam and you. `tip` is how far it has gone: 0 at rest, 1 pushed right down. Units are steps along the pole. */
    function leverArt(level, k, tip, up) {
      const S = C().lever.levels[level], L = S.steps, hands = C().lever.downHands, D1 = 2.2, H = D1 / hands, half = (q) => Math.asin(Math.min(0.9, D1 / (L - q))) / 2, turnBy = 2 * half(k);
      const rest = Math.max(...S.places.map((p) => 0.55 + (L - 2 * p.k) * Math.sin(half(p.k)))), high = Math.max(...S.places.map((p) => rest + L * Math.sin(half(p.k))));   // the beam lies as high for every place of the stone
      const a = turnBy / 2 - turnBy * tip, floor = 0, sy = rest + k * Math.sin(turnBy / 2), sx = k;
      const end = (d) => [sx + d * Math.cos(a), sy + d * Math.sin(a)], [bx, by] = end(-k), [mx, my] = end(L - k);
      const X = (x) => r2(x), Y = (y) => r2(-y);
      let g = `<rect x="-3" y="${Y(floor)}" width="${L + 6}" height="2" fill="#6f665a"/><path d="M-2.1 ${Y(floor)}L-1.9 ${Y(rest * 0.52)}H.45L.6 ${Y(floor)}ZM-1.75 ${Y(rest * 0.52)}L-1.6 ${Y(rest - 0.1)}L-1.02 ${Y(rest - 0.02)}L-.9 ${Y(rest * 0.52)}Z" fill="#837a6c" stroke="#4d463d" stroke-width=".07" stroke-linejoin="round"/><path d="M-3 ${Y(floor)}H${L + 3}" stroke="#4d463d" stroke-width=".08"/>`;
      if (S.timberHands > 1) { const y0 = rest + 0.17, h = S.timberHands * H; g += `<g opacity="${up ? 1 : 0.55}"><rect x="-2.55" y="${Y(y0 + h)}" width="1.1" height="${r2(h)}" fill="#8a6a45" stroke="#4b3826" stroke-width=".06"${up ? '' : ' stroke-dasharray=".18 .12"'}/><text x="-2" y="${Y(y0 + h + 0.18)}" font-size=".52" text-anchor="middle" fill="#efe6d2">2 hands</text></g>`; }
      /* marks on the pole, and the places for the stone under it */
      g += `<g transform="translate(${X(sx)} ${Y(sy)}) rotate(${r2(-a * 180 / Math.PI)})"><rect x="${-k - 0.55}" y="-.17" width="${L + 0.8}" height=".34" rx=".15" fill="#a97b47" stroke="#4b3826" stroke-width=".07"/>${Array.from({ length: L + 1 }, (x, n) => `<path d="M${n - k} -.17V.17" stroke="#4b3826" stroke-width="${S.places.some((p) => p.k === n) ? 0.13 : 0.05}"/>`).join('')}</g>`;
      g += `<path d="M${X(sx - 0.55)} ${Y(floor)}L${X(sx - 0.2)} ${Y(sy - 0.16)}L${X(sx + 0.2)} ${Y(sy - 0.16)}L${X(sx + 0.55)} ${Y(floor)}Z" fill="#b6b1a4" stroke="#55504a" stroke-width=".07" stroke-linejoin="round"/>`;
      /* the beam's end, as heavy as four of you */
      g += `<g transform="translate(${X(bx - 0.05)} ${Y(by + 0.17 + 0.95)})"><circle r=".95" fill="#8a6a45" stroke="#3f2f20" stroke-width=".1"/><circle r=".62" fill="none" stroke="#6a4f31" stroke-width=".06"/><circle r=".3" fill="none" stroke="#6a4f31" stroke-width=".06"/>${FOLK.map((c, n) => person(-1.05 + 0.7 * n, -1.0 + (n === 0 || n === 3 ? 0.3 : 0), 1.15, c, 0, 'opacity=".72"')).join('')}</g>`;
      g += sitting(mx - 0.25, -(my + 0.12), 1.75, '#2f5d8a');
      return { g, top: -(high + 1.9) };
    }
    function beam(v) {
      const W = C().lever.words, lv = levelOf(v, 'beam'), S = C().lever.levels[lv], k = hand.k;
      const sum = said && said.r && lv !== 'easy' ? `<div class="cw-sum"><span>The beam's side<b>${C().lever.load} × ${said.r.k} = ${said.r.weigh}</b></span><span>Your side<b>${C().lever.push} × ${said.r.mine} = ${said.r.push}</b></span>${lv === 'hard' ? `<span>It goes up<b>${Math.round(said.r.up * 10) / 10} hands</b></span>` : ''}</div>`
        : lv !== 'easy' && k ? `<div class="cw-sum"><span>The beam weighs ${C().lever.load}<b>${k} step${k === 1 ? '' : 's'} from the stone</b></span><span>You push ${C().lever.push}<b>${S.steps - k} steps from the stone</b></span></div>` : '';
      const help = !v.beam && v.beamHelp ? `<div class="cw-help"><b>A hint</b>${esc(W.help)}</div>` : '';
      return top(v.beam ? 'The pole and the stone' : 'The fallen beam') + levels(lv) + (v.beam && !said ? `<div class="cw-say">${esc(W.already)} Try it another way, if you like.</div>` : `<p class="cw-ask">${esc(S.ask)}</p>`) +
        `<svg class="cw-board" id="cw-art" role="img" aria-label="A pole with a stone under it. The beam is on the short end, you are on the long end."></svg>` +
        `<div class="cw-places" role="group" aria-label="Where the stone goes">${S.places.slice().reverse().map((p) => `<button data-cw="place" data-k="${p.k}" aria-pressed="${p.k === k}"${v.beamHelp === p.k && !v.beam ? ' style="outline:4px solid var(--ochre)"' : ''}>${esc(p.name || `${p.k} step${p.k === 1 ? '' : 's'}`)}</button>`).join('')}</div>` +
        sum + saying() + help + (said && said.done ? `<div class="cw-learn">${esc(W.why)}</div>` : '') + `<div class="cw-row">${won('beam')}<button class="${won('beam') ? '' : 'go'}" data-cw="push"${k ? '' : ' disabled'}>${k ? 'Push down' : 'Choose a place for the stone'}</button></div>`;
    }
    function paintBeam(tip = 0, up = false) {
      const el = doc.getElementById('cw-art'); if (!el) return; const v = view(), lv = levelOf(v, 'beam'), S = C().lever.levels[lv], k = hand.k || S.places[0].k;
      const A = leverArt(lv, k, tip, up), top2 = A.top; el.setAttribute('viewBox', `-3 ${top2} ${S.steps + 5.2} ${-top2 + 0.7}`); el.innerHTML = A.g;
    }
    function push() {
      const v = view(), lv = levelOf(v, 'beam'), k = hand.k, r = K.lever(lv, k);
      const end = { heavy: 0.03, level: 0.5, low: 1, lift: 1 }[r.state];
      busy = true; said = null; draw(); sound('heave');
      go(r.state === 'heavy' ? 700 : 1100, (q) => paintBeam(r.state === 'heavy' ? 0.03 * Math.abs(Math.sin(q * 16)) : end * ease(q)), () => {
        busy = false;
        if (v.beam) said = { lines: [K.leverWords(r)], bad: r.state !== 'lift', r, hint: r.state === 'lift' ? '' : K.hint('beam', r.state), done: r.state === 'lift' };
        else { const m = move({ do: 'lever', k }); said = { lines: m.lines, bad: !m.ok, r, hint: m.ok ? '' : K.hint('beam', r.state), done: m.ok, won: m.ok }; if (m.ok) { fun.beam = lv; if (page.onDone) page.onDone('beam'); } }
        sound(said.bad ? 'clunk' : 'open'); draw(); paintBeam(end, r.state === 'lift');
      });
    }

    /* ------------------------------------------------------------ the gears */

    const own = () => C().gears.handle.teeth, teethOf = (g) => (typeof g === 'number' ? g : K.gearOf(g).teeth);
    /** What the finger is working on: a new set when the level or the gears found have changed. */
    function setUp(v, lv) {
      const S = C().gears.levels[lv], key = `${lv}:${v.door}`;
      if (hand.key === key) return S;
      const last = v.last.gears, mine = v.door ? v.set : last;
      hand.key = key; hand.gear = null; hand.handle = own(); hand.pins = {};
      if (mine && lv === (v.door ? 'none' : v.level) && Object.keys(mine.pins).every((p) => S.posts.includes(p))) { hand.pins = { ...mine.pins }; if (S.crank) hand.handle = mine.handle; }
      if (v.door && v.set && Object.keys(v.set.pins).every((p) => S.posts.includes(p)) && K.turn(lv, v.set).state === 'open') { hand.pins = { ...v.set.pins }; hand.handle = v.set.handle; }
      return S;
    }
    function tray(v, S) {
      const left = K.have(S, v.got, hand.handle);
      for (const g of Object.values(hand.pins)) { const n = left.indexOf(g); if (n >= 0) left.splice(n, 1); }
      return left.sort((a, b) => teethOf(a) - teethOf(b));
    }
    const MID = [14.8, 0.2], BOX = [57, 40.5];
    function boardArt(v, lv, turned = 0, far = null) {
      const G = C().gears, S = G.levels[lv], set = { handle: hand.handle, pins: hand.pins }, T = K.train(set), X = (p) => r2(p[0]), Y = (p) => r2(-p[1]);
      let g = `<defs><marker id="cw-head" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="3.2" markerHeight="3.2" orient="auto-start-reverse"><path d="M0 0L10 5L0 10Z" fill="#f4e6c0"/></marker></defs>`;
      for (let i = 0; i < 6; i++) g += `<path d="M${MID[0] - BOX[0] / 2} ${r2(-MID[1] - BOX[1] / 2 + (i * BOX[1]) / 6)}h${BOX[0]}" stroke="#35291e" stroke-width=".25"/>`;
      if (S.rings) for (const [p, t] of Object.entries(K.answer('easy')[0].pins)) g += `<circle cx="${X(G.posts[p])}" cy="${Y(G.posts[p])}" r="${teethOf(t) / 2}" fill="none" stroke="#a08767" stroke-width=".45" opacity=".75"/>`;
      if (S.turns) g += `<g transform="translate(25 14.6)"><rect x="-15.4" y="-.9" width="30.8" height="3.5" rx=".4" fill="#a59f92"/><text y="1.6" font-size="2.05" text-anchor="middle" fill="#2c2823" font-weight="bold">${S.turns[0]} of the handle, ${S.turns[1]} of the wheel</text></g>`;
      /* which way round: the handle as it turns, and the wheel as it has to */
      const arrow = (at, r, way, colour, from, to) => { const p = (a) => `${r2(at[0] + r * Math.cos(a))} ${r2(-at[1] - r * Math.sin(a))}`; const [a, b] = way > 0 ? [from, to] : [to, from]; return `<path d="M${p(a)}A${r} ${r} 0 0 ${way > 0 ? 0 : 1} ${p(b)}" fill="none" stroke="${colour}" stroke-width=".55" marker-end="url(#cw-head)"/>`; };
      if (S.way) g += arrow(G.wheel.at, 14.4, S.way, '#f4e6c0', 2.15, 2.95);
      const pin = (id, at2, more = '') => `<g class="tap" data-pin="${id}" tabindex="0" role="button" aria-label="${id === 'handle' ? 'The pin of the handle' : 'A pin'}"><circle class="ring" cx="${X(at2)}" cy="${Y(at2)}" r="4" fill="rgba(255,255,255,${hand.gear && (id !== 'handle' || S.crank) ? 0.16 : 0.01})" stroke="${hand.gear && (id !== 'handle' || S.crank) ? '#f4e6c0' : 'none'}" stroke-width=".3" stroke-dasharray=".9 .6"/>${more}</g>`;
      for (const x of T.gears) {
        const bad = far && far.bad && far.bad.includes(x.id), angle = -((x.phase || 0) + (x.speed || 0) * turned) * 180 / Math.PI;
        const art = `<g data-spin="${x.speed || 0}" data-from="${x.phase || 0}" data-at="${X(x.at)} ${Y(x.at)}" transform="translate(${X(x.at)} ${Y(x.at)}) rotate(${r2(angle)})"${bad ? ' opacity=".82"' : ''}>${gearArt(x.teeth)}</g>${bad ? `<circle cx="${X(x.at)}" cy="${Y(x.at)}" r="${x.teeth / 2 + 0.6}" fill="none" stroke="#e0523f" stroke-width=".7"/>` : ''}<text x="${X(x.at)}" y="${r2(Y(x.at) + 0.85)}" font-size="2.3" text-anchor="middle" fill="#fff" font-weight="bold" pointer-events="none">${x.id === 'handle' ? '' : x.teeth}</text>`;
        g += x.id === 'wheel' ? art : `<g class="tap" data-pin="${x.id}" tabindex="0" role="button" aria-label="${x.id === 'handle' ? `The handle, on a gear of ${x.teeth} teeth` : `A gear of ${x.teeth} teeth: tap to take it off`}"><circle class="ring" cx="${X(x.at)}" cy="${Y(x.at)}" r="${Math.max(4, x.teeth / 2 + 1)}" fill="rgba(0,0,0,0)"/>${art}</g>`;
      }
      for (const p of S.posts) if (!hand.pins[p]) g += pin(p, G.posts[p], `<circle cx="${X(G.posts[p])}" cy="${Y(G.posts[p])}" r="1.05" fill="#17130f" stroke="#8b8d8e" stroke-width=".3" pointer-events="none"/>`);
      const h = G.handle.at, hx = 6.4 * Math.cos(0.42), hy = -6.4 * Math.sin(0.42);
      g += `<g pointer-events="none"><g data-spin="1" data-from="0" data-at="${X(h)} ${Y(h)}" transform="translate(${X(h)} ${Y(h)}) rotate(${r2(-turned * 180 / Math.PI)})"><path d="M0 0L${r2(hx)} ${r2(hy)}" stroke="#2b2622" stroke-width="1.15" stroke-linecap="round"/><circle cx="${r2(hx)}" cy="${r2(hy)}" r="1.25" fill="#8a5a2c" stroke="#2b1d10" stroke-width=".25"/></g><circle cx="${X(h)}" cy="${Y(h)}" r="1.75" fill="#2b2622"/><text x="${X(h)}" y="${r2(Y(h) + 0.82)}" font-size="2.3" text-anchor="middle" fill="#fff" font-weight="bold">${hand.handle}</text></g>`;
      g += arrow(h, Math.max(8.4, hand.handle / 2 + 2.2), 1, '#f4e6c0', -0.95, -0.15);
      return g;
    }
    function gears(v) {
      const G = C().gears, W = G.words, lv = levelOf(v, 'gears'), S = setUp(v, lv), left = tray(v, S), help = !v.door && v.gearHelp;
      if (!v.beam && !v.door) return top('The board of gears') + `<div class="cw-say bad">${esc(C().words.notYet)}</div><div class="cw-row"><button class="go" data-cw="beam">The fallen beam</button></div>`;
      const can = help && Object.values(help.pins).concat(help.handle).every((g) => typeof g !== 'number' ? v.got.includes(g) : g === own() || v.got.some((x) => teethOf(x) === g));
      return top(v.door ? 'The gears, turning' : 'The door with no keyhole') + levels(lv) + (v.door && !said ? `<div class="cw-say">${esc(W.already)}</div>` : `<p class="cw-ask">${esc(S.ask)}</p>`) +
        `<svg class="cw-board" id="cw-art" viewBox="${r2(MID[0] - BOX[0] / 2)} ${r2(-MID[1] - BOX[1] / 2)} ${BOX[0]} ${BOX[1]}" aria-label="A board with the door's big wheel on the left, the handle on the right, and pins between them for gears."></svg>` +
        `<div class="cw-tray" role="group" aria-label="Your gears">${left.map((g) => `<button data-cw="gear" data-gear="${g}" class="${hand.gear === g ? 'held' : ''}" aria-pressed="${hand.gear === g}"><svg viewBox="-11.5 -11.5 23 23" aria-hidden="true">${gearArt(teethOf(g), { mark: false })}</svg>${teethOf(g)} teeth</button>`).join('')}<p>${esc(hand.gear ? 'Now tap a pin.' : left.length ? 'Tap a gear, then a pin. Tap a gear on the board to take it off.' : Object.keys(hand.pins).length ? 'Tap a gear on the board to take it off.' : 'You have no gears yet.')}</p></div>` +
        (v.find && !v.door ? `<p style="margin:8px 0 0;font-size:14px">${esc(v.find)}</p>` : '') + saying() +
        (help ? `<div class="cw-help"><b>A hint</b>${esc(W.help[v.level])}</div>` : '') +
        (said && said.done ? `<div class="cw-learn">${esc(W.why[lv])}</div>` : '') + `<div class="cw-row">${won('gears')}<button class="${won('gears') ? '' : 'go'}" data-cw="turn">Turn the handle</button>${can ? '<button data-cw="show">Put them in like that</button>' : ''}</div>`;
    }
    const paintGears = (turned = 0, far = null) => { const el = doc.getElementById('cw-art'), v = view(); if (!el || !v) return; el.innerHTML = boardArt(v, levelOf(v, 'gears'), turned, far); wirePins(el); };
    /** Only what goes round is moved while it goes round: a phone draws the rest once. */
    const spin = (turned) => dim.querySelectorAll('[data-spin]').forEach((g) => { const d = g.dataset; g.setAttribute('transform', `translate(${d.at}) rotate(${r2(-(Number(d.from) + Number(d.spin) * turned) * 180 / Math.PI)})`); });
    function wirePins(el) {
      el.querySelectorAll('[data-pin]').forEach((p) => { const on = () => { if (!busy) tapPin(p.dataset.pin); }; p.onclick = on; p.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); on(); } }; });
    }
    function tapPin(id) {
      const v = view(), S = C().gears.levels[levelOf(v, 'gears')];
      said = null; sound('click');
      if (id === 'handle') { if (!S.crank) { turnIt(); return; } if (hand.gear) { hand.handle = teethOf(hand.gear); hand.gear = null; } else if (hand.handle !== own()) hand.handle = own(); else { turnIt(); return; } }
      else if (hand.gear) { hand.pins[id] = hand.gear; hand.gear = null; }
      else if (hand.pins[id]) delete hand.pins[id];
      else said = { lines: ['Tap one of your gears first, then the pin.'] };
      /* a gear goes back in the tray if the one like it is on the handle now */
      const have = K.have(S, v.got, hand.handle); for (const [p, g] of Object.entries(hand.pins)) { const n = have.indexOf(g); if (n < 0) delete hand.pins[p]; else have.splice(n, 1); }
      draw();
    }
    function turnIt() {
      const v = view(), lv = levelOf(v, 'gears'), set = { handle: hand.handle, pins: { ...hand.pins } }, r = K.turn(lv, set), S = C().gears.levels[lv];
      busy = true; said = null; hand.gear = null; draw(); sound('cogs');
      const stuck = r.state === 'clash' || r.state === 'locked', full = TAU * (r.state === 'open' ? (S.turns ? S.turns[0] : 2) : r.state === 'turns' ? S.turns[0] : r.state === 'way' ? 0.5 : 1);
      const bad = r.state === 'clash' ? [r.a.id, r.b.id] : r.state === 'locked' ? r.train.gears.map((g) => g.id) : [];
      paintGears(0, { bad });
      go(stuck ? 600 : full * 380, (q) => spin(stuck ? 0.05 * Math.sin(q * 20) * (1 - q) : full * ease(q)), () => {
        busy = false;
        if (v.door) said = { lines: [r.state === 'open' ? C().gears.words.open.split('. ')[0] + '.' : K.turnWords(r)], bad: r.state !== 'open', hint: r.state === 'open' ? '' : K.hint('gears', r.state), done: r.state === 'open' };
        else { const m = move({ do: 'turn', pins: set.pins, handle: set.handle }); said = { lines: m.lines, bad: !m.ok, hint: m.ok ? '' : K.hint('gears', r.state), done: m.ok, won: m.ok }; if (m.ok) { fun.gears = lv; hand.key = `${lv}:true`; if (page.onDone) page.onDone('door'); } }
        sound(said.bad ? 'clunk' : 'open'); draw(); paintGears(stuck || r.state === 'way' ? 0 : full, { bad });
      });
    }

    /* ------------------------------------------------------------ the two models: nothing to win */

    function craneView() {
      const T = C().toys.crane, l = T.load.at * T.load.weight, r = crane.n * crane.at, w = l > r ? T.down : l < r ? T.up : T.level;
      return top(T.name) + `<p class="cw-ask">${esc(T.ask)}</p><svg class="cw-board" id="cw-art" viewBox="-7.4 -5.2 14.8 9.6" role="img" aria-label="A balance: a stone on the left, your weights on the right."></svg>` +
        `<div class="cw-row"><div class="cw-step"><button data-cw="fewer" aria-label="Fewer weights">−</button><span>Weights<b>${crane.n}</b></span><button data-cw="more" aria-label="More weights">+</button></div><div class="cw-step"><button data-cw="nearer" aria-label="Nearer the middle">−</button><span>Steps out<b>${crane.at}</b></span><button data-cw="further" aria-label="Further out">+</button></div></div>` +
        `<div class="cw-sum"><span>The stone<b>${T.load.weight} × ${T.load.at} = ${l}</b></span><span>Your side<b>${crane.n} × ${crane.at} = ${r}</b></span></div><div class="cw-say" role="status">${esc(w.replace('{l}', l).replace('{r}', r))}<small>${esc(T.rule)}</small></div>`;
    }
    let lean = 0;
    const craneLean = () => { const T = C().toys.crane, d = crane.n * crane.at - T.load.at * T.load.weight; return Math.sign(d) * Math.min(13, 3 + Math.abs(d) * 1.1) * (d ? 1 : 0); };
    function paintCrane(a) {
      const el = doc.getElementById('cw-art'); if (!el) return; const T = C().toys.crane, R = (a * Math.PI) / 180, at2 = (d) => [d * Math.cos(R) * 1.3, d * Math.sin(R) * 1.3 - 2];
      const hang = (d, art) => { const [x, y] = at2(d); return `<path d="M${r2(x)} ${r2(y)}V${r2(y + 1.5)}" stroke="#d9cba6" stroke-width=".09"/><g transform="translate(${r2(x)} ${r2(y + 1.5)})">${art}</g>`; };
      let g = `<path d="M-.28 4.2L-.16 -2H.16L.28 4.2Z" fill="#8a6a45" stroke="#2c2018" stroke-width=".08"/><rect x="-2" y="3.9" width="4" height=".5" fill="#6a4f31"/><g transform="translate(0 -2) rotate(${r2(a)})"><rect x="-6.9" y="-.16" width="13.8" height=".32" rx=".1" fill="#a97b47" stroke="#2c2018" stroke-width=".07"/>${Array.from({ length: 11 }, (x, n) => `<circle cx="${(n - 5) * 1.3}" r=".12" fill="#2c2018"/>`).join('')}</g><circle cy="-2" r=".3" fill="#cfa145" stroke="#2c2018" stroke-width=".07"/>`;
      g += hang(-T.load.at, `<path d="M-1 .1L-.8 1.5L.7 1.6L1 .5L.5 0L-.5 0Z" fill="#a59f92" stroke="#3c3833" stroke-width=".08" stroke-linejoin="round"/><text y="1.12" font-size=".85" text-anchor="middle" font-weight="bold" fill="#2c2823">${T.load.weight}</text>`);
      g += hang(crane.at, Array.from({ length: crane.n }, (x, n) => `<rect x="-.55" y="${r2(n * 0.43)}" width="1.1" height=".39" rx=".08" fill="#cfa145" stroke="#4b3826" stroke-width=".06"/>`).join(''));
      el.innerHTML = g;
    }
    function crane2() { const from = lean, to = craneLean(); draw(); paintCrane(from); sound('click'); go(600, (q) => { lean = from + (to - from) * ease(q); paintCrane(lean); }, () => { lean = to; paintCrane(to); }); }

    function millView() {
      const T = C().toys.windmill, [a, b] = T.pairs[mill], w = a > b ? T.fast : a < b ? T.slow : T.same;
      return top(T.name) + `<p class="cw-ask">${esc(T.ask)}</p><svg class="cw-board" id="cw-art" viewBox="-15 -19.5 46 31" role="img" aria-label="A model windmill: its sails turn one gear, and that gear turns another under a stone."></svg>` +
        `<div class="cw-places" role="group" aria-label="The two gears">${T.pairs.map(([x, y], n) => `<button data-cw="pair" data-n="${n}" aria-pressed="${n === mill}">${x} turns ${y}</button>`).join('')}</div>` +
        (said ? `<div class="cw-say" role="status">${esc(w)}</div>` : '') + `<div class="cw-row"><button class="go" data-cw="blow">Blow</button></div>`;
    }
    function paintMill(turned = 0) {
      const el = doc.getElementById('cw-art'); if (!el) return; const [a, b] = C().toys.windmill.pairs[mill], d = (a + b) / 2, deg = (-turned * 180) / Math.PI, half = b % 2 ? 0 : 180 / b;
      let g = `<rect x="-15" y="9.4" width="46" height="3" fill="#6a4f31"/><path d="M-6 9.4L-3.6 -9H3.6L6 9.4Z" fill="#a5502f" opacity=".5"/>`;
      g += `<g transform="translate(0 -9)"><g transform="rotate(${r2(deg + 20)})">${[0, 90, 180, 270].map((q) => `<g transform="rotate(${q})"><path d="M0 0V-9.6" stroke="#4b3826" stroke-width=".6"/><path d="M.3 -2.6H3V-9.4H.3Z" fill="#efe6d2" stroke="#8a7a5a" stroke-width=".2"/><path d="M.3 -4.3H3M.3 -6H3M.3 -7.7H3" stroke="#8a7a5a" stroke-width=".2"/></g>`).join('')}</g><circle r="1" fill="#4b3826"/></g>`;
      g += `<path d="M0 -9V2" stroke="#2b2622" stroke-width=".35" stroke-dasharray="1 .6"/><g transform="translate(0 1.2) rotate(${r2(deg)})">${gearArt(a, { m: 0.92 })}</g><g transform="translate(${r2(d * 0.92)} 1.2) rotate(${r2((-deg * a) / b + half)})">${gearArt(b, { m: 0.92 })}</g>`;
      g += `<g transform="translate(24 1.2)"><path d="M${r2(d * 0.92 - 24)} 0H0" stroke="#2b2622" stroke-width=".35" stroke-dasharray="1 .6"/><circle r="5" fill="#b6b1a4" stroke="#55504a" stroke-width=".3"/><g transform="rotate(${r2((-deg * a) / b)})">${[0, 60, 120].map((q) => `<path d="M-4.2 0H4.2" transform="rotate(${q})" stroke="#7d786c" stroke-width=".5"/>`).join('')}<circle cx="3.8" r=".7" fill="#b3372b"/></g><text y="8" font-size="1.9" text-anchor="middle" fill="#efe6d2">the stone</text></g>`;
      el.innerHTML = g;
    }

    /* ------------------------------------------------------------ the sheet */

    const ease = (q) => (q < 0.5 ? 2 * q * q : 1 - (2 - 2 * q) * (1 - q));
    /** Run a movement for `ms`, or put it at its end at once for somebody who asked for no movement. */
    function go(ms, step, done) {
      const mine = ++run, from = Date.now();
      if (still()) { step(1); done(); return; }
      const tick = () => { if (mine !== run || !isOpen()) { busy = false; return; } const q = Math.min(1, (Date.now() - from) / ms); step(q); if (q < 1) (global.requestAnimationFrame || ((f) => setTimeout(f, 16)))(tick); else done(); };
      tick();
    }
    const VIEWS = { beam, gears, crane: craneView, windmill: millView, card: () => top(at.title) + at.lines.map((l) => `<p>${esc(l)}</p>`).join('') + (at.button ? `<div class="cw-row"><button class="go" data-cw="press">${esc(at.button)}</button></div>` : '') };
    const PRESS = {
      close: () => close(),
      beam: () => open('beam'),
      level: (b) => { if (busy) return; const v = view(), what = at.view; said = null; hand.k = null; hand.gear = null; if (what === 'beam' ? v.beam : v.door) { fun[what] = b.level; } else move({ do: 'level', level: b.level }); hand.key = ''; draw(); },
      place: (b) => { if (busy) return; hand.k = Number(b.k); said = null; sound('click'); draw(); },
      push: () => { if (!busy && hand.k) push(); },
      gear: (b) => { if (busy) return; const g = /^\d+$/.test(b.gear) ? Number(b.gear) : b.gear; hand.gear = hand.gear === g ? null : g; said = null; sound('click'); draw(); },
      turn: () => { if (!busy) turnIt(); },
      show: () => { if (busy) return; const h = view().gearHelp; hand.pins = { ...h.pins }; hand.handle = h.handle; hand.gear = null; said = null; draw(); },
      fewer: () => { crane.n = Math.max(1, crane.n - 1); crane2(); }, more: () => { crane.n = Math.min(C().toys.crane.weights, crane.n + 1); crane2(); },
      nearer: () => { crane.at = Math.max(1, crane.at - 1); crane2(); }, further: () => { crane.at = Math.min(C().toys.crane.arm, crane.at + 1); crane2(); },
      pair: (b) => { if (busy) return; mill = Number(b.n); said = null; draw(); },
      blow: () => { if (busy) return; busy = true; said = null; draw(); sound('cogs'); go(5200, (q) => paintMill(TAU * 2 * ease(q)), () => { busy = false; said = { lines: [] }; draw(); }); },
      press: () => { const f = at.then; close(); if (f) f(); },
    };
    function draw() {
      if (!at) return; const v = view(); if (!v && at.view !== 'card') { close(); return; }
      const was = doc.activeElement && dim.contains(doc.activeElement) ? doc.activeElement.dataset : null, old = dim.querySelector('.cw-sheet'), roll = old ? old.scrollTop : 0;
      dim.innerHTML = `<section class="cw-sheet" role="dialog" aria-modal="true" aria-label="${esc(at.title || C().words.sheet || 'The abandoned castle')}">${VIEWS[at.view](v)}</section>`;
      dim.style.display = 'flex'; dim.firstChild.scrollTop = roll;
      if (at.view === 'beam') paintBeam(0); if (at.view === 'gears') paintGears(0); if (at.view === 'crane') { lean = craneLean(); paintCrane(lean); } if (at.view === 'windmill') paintMill(0);
      if (at.view === 'beam') { const el = doc.getElementById('cw-art'); el.onclick = (e) => { if (busy) return; const S = C().lever.levels[levelOf(view(), 'beam')], q = el.getBoundingClientRect(), vb = el.viewBox.baseVal, k = Math.min(q.width / vb.width, q.height / vb.height), x = vb.x + vb.width / 2 + (e.clientX - q.left - q.width / 2) / k; const p = S.places.slice().sort((m, n) => Math.abs(m.k - x) - Math.abs(n.k - x))[0]; if (Math.abs(p.k - x) < 2) PRESS.place({ k: p.k }); }; }
      const say = said && [...dim.querySelectorAll('.cw-sheet > .cw-say, .cw-sheet > .cw-help, .cw-sheet > .cw-learn')].pop(), row = dim.querySelector('.cw-sheet > .cw-row:last-child');
      if (say) { const sheet = dim.firstChild, over = say.getBoundingClientRect().bottom - (row ? row.getBoundingClientRect().top : sheet.getBoundingClientRect().bottom) + 4; if (over > 0) sheet.scrollTop += over; }
      dim.querySelectorAll('[data-cw]').forEach((b) => { b.onclick = () => { if (!b.disabled) PRESS[b.dataset.cw](b.dataset); }; });
      const back = was && was.cw && [...dim.querySelectorAll('[data-cw]')].find((b) => b.dataset.cw === was.cw && b.dataset.k === was.k && b.dataset.level === was.level && b.dataset.gear === was.gear && b.dataset.n === was.n);
      if (back) back.focus({ preventScroll: true });
    }
    function open(what) { if (!at && page.onOpen) page.onOpen(); run++; busy = false; said = null; const v = view(); if (v && what === 'beam' && !v.beam && v.last.beam) hand.k = v.last.beam.k; if (what === 'gears') hand.key = ''; at = { view: what }; draw(); }
    function card(title, lines, button, then) { if (!at && page.onOpen) page.onOpen(); run++; busy = false; at = { view: 'card', title, lines: [].concat(lines).filter(Boolean), button, then }; draw(); }
    function close() { run++; busy = false; at = null; said = null; dim.style.display = 'none'; dim.innerHTML = ''; if (page.onClose) page.onClose(); }
    const isOpen = () => !!at;
    return { open, card, close, isOpen, refresh: () => { if (at && !busy) draw(); } };
  }

  global.ClockPlay = { mount, gearPath, gearArt };
})(typeof window !== 'undefined' ? window : globalThis);
