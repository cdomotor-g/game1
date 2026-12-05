/*
 * game1 computer players with character - on the 3D page (Good to great 5.6).
 *
 * Who the computer players are, and what they say. A computer player is one of
 * the characters on the cards (WorldGame.botsFor), so it has a name, a face (its
 * card's drawn plate, cropped round the face the way the card window crops it)
 * and a temperament (characters.json, data/temperaments.json). How it PLAYS is
 * docs/js/bots.js, the one strategy; nothing here moves the game.
 *
 * Three things, each wired in by the page and nothing else:
 *   difficultyField(doc)  the start sheet's choice of how hard they play
 *   roster(el, bots)      who you will play, with faces, under that choice
 *   mount(ctx)            the speech card: now and then, one of them says a
 *                         line (kept as data) with its face beside it - at most
 *                         one line a day each, read off the day and the seat so
 *                         the same game says the same things
 *
 * `pick` and `about` are pure and have no DOM, so a check can read them.
 */
(function (global) {
  'use strict';

  const STYLE = `
  .bc-say { position: fixed; left: 50%; transform: translateX(-50%); bottom: 84px; z-index: 24; display: none; align-items: center; gap: 10px; max-width: min(360px, calc(100vw - 24px)); padding: 8px 14px 8px 8px; background: var(--paper, #f3ead6); color: var(--ink, #1a1714); border: 2px solid var(--ink, #1a1714); border-radius: 30px 10px 10px 30px; box-shadow: 0 3px 0 rgba(26,23,20,.3); font-size: 14px; animation: bc-in .3s ease-out; pointer-events: none; }
  .bc-say.on { display: flex; }
  .bc-face { flex: none; width: 52px; height: 52px; border-radius: 50%; background: #2a2622 center/cover no-repeat; box-shadow: 0 0 0 2px currentColor; }
  .bc-say b { display: block; font-size: 12px; letter-spacing: .04em; }
  .bc-say q { quotes: '\\201C' '\\201D'; font-style: italic; }
  .bc-say em { font-style: normal; font-size: 11px; opacity: .7; }
  .bc-roster { display: flex; flex-wrap: wrap; gap: 8px; margin: 4px 0 6px; }
  .bc-who { display: flex; align-items: center; gap: 6px; font-size: 12px; line-height: 1.2; }
  .bc-who .bc-face { width: 34px; height: 34px; }
  .bc-who em { display: block; font-style: normal; opacity: .75; }
  .bc-diff { display: block; font-size: 12px; opacity: .8; margin: 2px 0 0; }
  @keyframes bc-in { from { opacity: 0; } to { opacity: 1; } }
  @media (max-width: 700px) { .bc-say { bottom: 250px; } }
  `;

  const TM = (D) => D.raw.temperaments || { temperaments: [], difficulties: [], defaults: {}, talk: { moments: [] } };
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  /** The character card a computer player is: by its name, as WorldGame.botsFor deals them. */
  const characterNamed = (D, name) => (D.raw.characters.characters || []).find((c) => c.name === name) || null;

  /** A character's temperament record, or the default one. */
  function temperamentOf(D, c) {
    const M = TM(D);
    return M.temperaments.find((x) => x.id === (c && c.temperament)) || M.temperaments.find((x) => x.id === M.defaults.temperament) || null;
  }

  /**
   * The line a computer player says on a moment, or null if it has none: read
   * off the day, the seat and the moment, so it is the same in every replay and
   * nothing is drawn from the table's dice.
   */
  function pick(D, c, moment, round, seat) {
    const tm = temperamentOf(D, c);
    const lines = (tm && tm.lines && tm.lines[moment]) || [];
    if (!lines.length) return null;
    const k = TM(D).talk.moments.findIndex((m) => m.id === moment);
    return lines[Math.abs((round || 0) * 7 + (seat || 0) * 3 + Math.max(0, k)) % lines.length];
  }

  /** The face: the character's plate (its small JPEG), cropped round the face the way the card window crops it. */
  function faceStyle(D, c, base) {
    const id = c && c.cardCode ? `character-${c.cardCode.toLowerCase()}` : null;
    const art = (D.raw.art && D.raw.art.renders) || {};
    const p = id && art[id], F = global.Framing;
    if (!p) return '';
    const url = `background-image:url(${base || '../book/art/'}${id}-s.jpg)`;
    if (!F) return url;
    const box = F.crop({ width: p.width, height: p.height }, p.subject || F.WHOLE_PLATE, 1, D.raw.art.pad || 0, p.focal, p.focalTarget || D.raw.art.focalTarget);
    const pos = (o, w) => (w >= 1 ? 50 : (o / (1 - w)) * 100);
    return `${url};background-size:${100 / box.w}% ${100 / box.h}%;background-position:${pos(box.x, box.w).toFixed(1)}% ${pos(box.y, box.h).toFixed(1)}%`;
  }

  let styled = false;
  function style(doc) { if (styled) return; styled = true; const s = doc.createElement('style'); s.textContent = STYLE; doc.head.appendChild(s); }

  /** The start sheet's choice: how hard the computer players play. Returns the <label>; its <select> is #s-diff. */
  function difficultyField(D, doc) {
    style(doc);
    const M = TM(D);
    const label = doc.createElement('label');
    label.title = 'How hard the computer players play: the same strategy and the same rules, only how much of each day they work and whether they trade down the road';
    label.append('How hard they play ');
    const sel = doc.createElement('select'); sel.id = 's-diff';
    for (const d of M.difficulties) { const o = new Option(d.name, d.id); o.title = d.summary; sel.append(o); }
    sel.value = M.defaults.startSheet || (M.difficulties[0] || {}).id;
    /* what the choice means, in a line under it */
    const what = doc.createElement('span'); what.className = 'bc-diff';
    const say = () => { what.textContent = (M.difficulties.find((d) => d.id === sel.value) || {}).summary || ''; };
    sel.addEventListener('change', say); say();
    label.append(sel, what);
    return label;
  }

  /** Who you will play: a face, a name and a temperament for each computer player in `bots`. */
  function roster(D, el, bots) {
    if (!el) return;
    el.className = 'bc-roster';
    el.innerHTML = (bots || []).map((b) => {
      const c = characterNamed(D, b.name), tm = temperamentOf(D, c);
      return `<span class="bc-who" title="${esc(tm ? `${tm.name}: ${tm.summary}` : '')}"><span class="bc-face" style="${faceStyle(D, c)}"></span><span>${esc(b.name)}<em>${esc(tm ? tm.name : '')}${b.far ? ', down the road' : ''}</em></span></span>`;
    }).join('');
  }

  /**
   * The speech card. ctx: { table(), isComputer(i) }. `said(i, moment, force)`
   * shows seat i's line for that moment if it has not spoken today (or `force`:
   * it is answering you), and returns the line (or null); `line(i, moment)`
   * returns it without showing or counting.
   */
  function mount(D, ctx) {
    const doc = global.document;
    style(doc);
    const el = doc.createElement('div'); el.className = 'bc-say'; el.setAttribute('aria-live', 'polite');
    doc.body.appendChild(el);
    /* where it stands is the HUD's (docs/js/hud.js): over the foot of the screen, clear of the pad and the cards */
    if (global.Hud) global.Hud.place(el, { id: 'say', docks: ['bottom-centre'], order: 1, priority: 2, touch: false, insist: true });
    const spoke = new Map();
    let last = null;
    const perDay = (TM(D).talk && TM(D).talk.perDay) || 1;
    let timer = 0;
    const seatChar = (i) => { const t = ctx.table(); return t && t.seats[i] ? (global.Bots && global.Bots.characterOf ? global.Bots.characterOf(t.seats[i]) : characterNamed(D, t.seats[i].name)) : null; };
    function line(i, moment) { const t = ctx.table(); return t ? pick(D, seatChar(i), moment, t.round, i) : null; }
    function said(i, moment, force) {
      const t = ctx.table();
      if (!t || !ctx.isComputer(i)) return null;
      const k = `${i}:${t.round}`, n = spoke.get(k) || 0;
      if (n >= perDay && !force) return null;
      const text = line(i, moment);
      if (!text) return null;
      spoke.set(k, n + 1); last = { seat: i, moment };
      const c = seatChar(i), tm = temperamentOf(D, c);
      el.innerHTML = `<span class="bc-face" style="${faceStyle(D, c)}"></span><span><b>${esc(t.seats[i].name)}</b><q>${esc(text)}</q><br><em>${esc(tm ? tm.name : '')}</em></span>`;
      el.classList.remove('on'); void el.offsetWidth; el.classList.add('on');
      clearTimeout(timer); timer = setTimeout(() => el.classList.remove('on'), 5000);
      return text;
    }
    return { said, line, el, last: () => last };
  }

  /** One plain sentence on how seat i plays: its temperament and its difficulty, read off its mind (docs/js/bots.js). */
  function about(D, t, i) {
    const B = global.Bots, M = TM(D);
    if (!B || !B.mindOf) return '';
    const m = B.mindOf(t, i);
    const tm = M.temperaments.find((x) => x.id === m.temperament), df = M.difficulties.find((x) => x.id === m.difficulty);
    return `${tm ? `Way of playing: ${tm.name}. ${tm.summary}` : ''}${df ? ` Playing ${df.name.toLowerCase()}: ${df.summary.charAt(0).toLowerCase()}${df.summary.slice(1)}` : ''}`;
  }

  global.BotCharacter = { about, pick, temperamentOf, characterNamed, faceStyle, difficultyField, roster, mount };
})(typeof window !== 'undefined' ? window : globalThis);
