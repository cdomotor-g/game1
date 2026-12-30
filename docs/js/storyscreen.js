/*
 * game1 story screen - a campaign played on the 3D page (GOOD-TO-GREAT 3.5,
 * ADVENTURE.md step 10). The first campaign is Homer's Odyssey.
 *
 * It reads each chapter card as the table does (Law 15.2.3.1, 15.2.3.2): the
 * card's plate, its chapter and book of the poem, the story read aloud, then
 * what the card plays; what the card asks now (a turn, a roll, a fight, a
 * choice, a word said aloud) and who is asked; and the party - the fleet board
 * (H ships, P rowers), the raft, the hold, Ithaca's stores, the encounter board,
 * the battle with its last dice, and every figure with its health and who runs
 * it. The party is drawn on the campaign's OWN board (Law 15.2.2.1: the
 * Wine-Dark Sea for the Odyssey), never on the main map and never on a shelved one.
 *
 * THE RULES EXIST ONCE. What is shown is Campaigns.view (docs/js/campaign.js),
 * a reader; every button is one of its `moves`, a "story" move sent through the
 * page's own act(), so Table.act says yes or no; a greyed button carries the
 * reason in the same words Table.act would answer with (Campaigns' refusal).
 * Nothing here is a rule.
 *
 * It opens by itself when the story asks this seat something new, and on the
 * story's ending. How it looks is data/components.json world.story; it dresses
 * as the page's panel (class "panel").
 */
(function (global) {
  'use strict';

  const STYLE = `
  #storyscreen.panel { width: min(1180px, calc(100vw - 24px)); left: 50%; right: auto; top: 50%; bottom: auto; height: auto; max-height: calc(100vh - 24px); overflow: auto; transform: translate(-50%, -50%); display: none; z-index: 31; }
  #storyscreen .pbody { position: static; overflow: visible; padding: 0; }
  #storyscreen .st-kicker { font: 600 12px/1.3 'Oswald', sans-serif; letter-spacing: .08em; text-transform: uppercase; opacity: .75; }
  #storyscreen h2 { margin: 2px 0 4px; }
  #storyscreen h2::before { content: none; display: none; }
  #storyscreen h3 { margin: 10px 0 4px; font-size: 15px; }
  #storyscreen .st-wrap { display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 6fr); gap: 18px; align-items: start; }
  #storyscreen .st-card { display: grid; grid-template-columns: var(--st-plate) minmax(0, 1fr); gap: 12px; align-items: start; margin-bottom: 12px; }
  #storyscreen .st-plate { width: 100%; aspect-ratio: 640 / 453; border-radius: 6px; background: #2a2622 center/cover no-repeat; }
  #storyscreen .st-window { width: 100%; aspect-ratio: 640 / 453; border-radius: 6px; border: 2px solid currentColor; display: grid; place-items: center; opacity: .8; background: repeating-linear-gradient(0deg, transparent 0 11px, rgba(0,0,0,.07) 11px 12px); }
  #storyscreen .st-window img { width: 38%; opacity: .7; }
  #storyscreen .st-back { width: 100%; border-radius: 6px; display: block; }
  #storyscreen .st-told { margin: 6px 0; padding: 6px 10px; border-left: 3px solid currentColor; font-style: italic; line-height: 1.45; }
  #storyscreen .st-play { margin: 4px 0; line-height: 1.45; }
  #storyscreen .st-steps { display: flex; gap: 3px; margin: 4px 0; flex-wrap: wrap; }
  #storyscreen .st-steps i { width: 14px; height: 6px; border-radius: 2px; border: 1px solid currentColor; opacity: .7; }
  #storyscreen .st-steps i.on { background: currentColor; opacity: .9; }
  #storyscreen .st-ask { margin: 6px 0; padding: 8px 10px; border-radius: 6px; border: 2px solid var(--st-ask); }
  #storyscreen .st-ask b.verb { font: 600 12px/1 'Oswald', sans-serif; letter-spacing: .08em; text-transform: uppercase; color: var(--st-ask); }
  #storyscreen .st-moves { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 6px; margin: 6px 0; }
  #storyscreen .st-moves button { width: 100%; text-align: left; }
  #storyscreen .st-why { font-size: 11px; opacity: .8; margin-top: 2px; line-height: 1.25; }
  #storyscreen .st-board { position: relative; width: 100%; border-radius: 6px; overflow: hidden; background: #c9d6d8; }
  #storyscreen .st-board img, #storyscreen .st-board svg { display: block; width: 100%; height: auto; }
  #storyscreen .st-board svg, #storyscreen .st-board img + img { position: absolute; inset: 0; height: 100%; }
  #storyscreen .st-party { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 8px; margin-top: 6px; }
  #storyscreen .st-fig { border-radius: 6px; padding: 6px 8px; border: 1px solid rgba(0,0,0,.25); font-size: 13px; }
  #storyscreen .st-fig.mine { border: 2px solid var(--st-ask); }
  #storyscreen .st-fig.down { opacity: .55; }
  #storyscreen .st-face { float: right; width: 38px; height: 38px; border-radius: 50%; background: #2a2622 center/cover no-repeat; margin-left: 6px; color: #f3ead6; display: grid; place-items: center; font: 600 18px/1 'Oswald', sans-serif; }
  #storyscreen .st-track { display: flex; gap: 2px; margin: 3px 0; flex-wrap: wrap; }
  #storyscreen .st-track i { width: 8px; height: 12px; border-radius: 2px; border: 1px solid currentColor; }
  #storyscreen .st-track i.on { background: currentColor; }
  #storyscreen .st-nums { display: flex; flex-wrap: wrap; gap: 4px 14px; font-size: 13px; }
  #storyscreen .st-nums abbr { text-decoration: none; font: 600 11px/1 'Oswald', sans-serif; letter-spacing: .06em; opacity: .75; margin-right: 3px; }
  #storyscreen .st-enc { display: flex; gap: 8px; flex-wrap: wrap; margin: 4px 0; }
  #storyscreen .st-enc div { width: 96px; font-size: 11px; line-height: 1.25; }
  #storyscreen .st-mini { background: #2a2622 center/cover no-repeat; }
  #storyscreen .st-enc .st-mini { width: 96px; aspect-ratio: 453 / 640; border-radius: 4px; background: #2a2622 center/cover no-repeat; color: #f3ead6; display: grid; place-items: center; font: 600 34px/1 'Oswald', sans-serif; }
  #storyscreen .st-battle { border: 2px solid var(--st-red); border-radius: 6px; padding: 8px 10px; margin: 8px 0; }
  #storyscreen .st-roll { display: grid; grid-template-columns: 1fr auto 1fr; gap: 8px; align-items: center; margin-top: 6px; }
  #storyscreen .st-sum { font-size: 12px; line-height: 1.5; }
  #storyscreen .st-total { font-size: 22px; font-weight: 700; color: var(--st-ink); }
  #storyscreen .st-dice { display: flex; gap: 5px; margin: 3px 0; }
  #storyscreen .st-die { width: var(--st-die); height: var(--st-die); border-radius: 6px; color: #f3ead6; display: grid; place-items: center; font: 700 calc(var(--st-die) * .5)/1 'Oswald', sans-serif; }
  #storyscreen .st-die.dropped { opacity: .3; }
  #storyscreen .st-die.fresh { animation: st-tumble var(--st-ms) ease-out; }
  @keyframes st-tumble { 0% { transform: rotate(-200deg) scale(.4); opacity: 0; } 70% { transform: rotate(12deg) scale(1.08); opacity: 1; } 100% { transform: none; } }
  @media (prefers-reduced-motion: reduce) { #storyscreen .st-die.fresh { animation: none; } }
  #storyscreen .st-words { margin: 8px 0; padding: 2px 12px; border-left: 3px solid currentColor; font-style: italic; line-height: 1.45; }
  #storyscreen .st-words p { margin: 7px 0; }
  #storyscreen .st-end { font-size: 22px; font-weight: 700; margin: 6px 0; }
  #storyscreen .st-done { display: flex; flex-wrap: wrap; gap: 3px; margin: 4px 0; }
  #storyscreen .st-done span { font: 600 11px/1 'Oswald', sans-serif; padding: 3px 5px; border-radius: 3px; border: 1px solid currentColor; opacity: .55; }
  #storyscreen .st-done span.open { opacity: 1; background: var(--st-ask); color: #f3ead6; border-color: var(--st-ask); }
  /* the compass rose stands in the heading's own strip, clear of the map below it */
  .look-brass #storyscreen.panel { background-position: right 30px top 8px, 0 0, 0 0, 0 0; background-size: 56px, 28px 28px, 28px 28px, auto; }
  @media (max-width: 760px) {
    /* the close button keeps the corner and the compass rose stands small beneath it, moving with the page, so the heading and the chapter numbers keep clear of both */
    .look-brass #storyscreen.panel { background-position: right 13px top 55px, 0 0, 0 0, 0 0; background-size: 40px, 28px 28px, 28px 28px, auto; background-attachment: local, scroll, scroll, scroll; }
    #storyscreen .pbody > .st-kicker, #storyscreen .pbody > .st-done { padding-right: 46px; }
    #storyscreen .pbody > .st-done { min-height: 54px; align-content: start; }
    #storyscreen.panel { top: 8px; bottom: auto; left: 8px; right: 8px; width: auto; max-height: calc(100vh - 16px); transform: none; }
    #storyscreen .st-wrap { grid-template-columns: 1fr; }
    #storyscreen .st-card { grid-template-columns: 1fr; }
    #storyscreen .st-plate, #storyscreen .st-window, #storyscreen .st-back { width: 46%; margin: 0 auto; }
    #storyscreen .st-moves { grid-template-columns: 1fr; }
  }`;

  function mount(D, ctx) {
    const C = global.Campaigns, doc = global.document;
    const spec = D.raw.components.world.story;
    const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const paint = (path, fallback) => { let o = D.raw.palette; for (const k of String(path).split('.')) o = o && o[k]; return (o && o.hex) || fallback; };
    const dc = (D.raw.components.townLife.dice || {}).colours || {};
    const ink = { blue: paint(dc.blue, '#2F4A6B'), red: paint(dc.red, '#A33B26') };
    const base = ctx.base || '../';
    const css = doc.createElement('style'); css.textContent = STYLE; doc.head.appendChild(css);
    const sheet = doc.createElement('div'); sheet.id = 'storyscreen'; sheet.className = 'panel'; sheet.setAttribute('role', 'dialog'); sheet.setAttribute('aria-label', 'The story');
    sheet.style.setProperty('--st-plate', `${spec.plateWidth}px`); sheet.style.setProperty('--st-die', `${spec.dieSize}px`); sheet.style.setProperty('--st-ms', `${spec.dieMs}ms`);
    sheet.style.setProperty('--st-ask', ink.blue); sheet.style.setProperty('--st-red', ink.red);
    doc.body.appendChild(sheet);

    let isOpen = false, seen = null, shownRoll = null, primed = false;
    const t = () => ctx.table();
    /** A drawn plate's small copy (Paper.plate: docs/book/art/<id>-s.jpg), or null while it is not drawn. */
    const plateSrc = (id) => (id && global.Paper ? global.Paper.plate(D, id, `${base}book/art/`) : null);
    const bg = (id) => { const s = plateSrc(id); return s ? `background-image:url(${s})` : ''; };
    /** The same picture close in on the face, for a small round one: the plate's own focal point, a little above the middle. */
    const faceBg = (id) => {
      const p = ((D.raw.art && D.raw.art.renders) || {})[id], s = plateSrc(id);
      if (!s || !p || !p.focal || !p.height) return bg(id);
      const w = 0.42, h = (w * p.width) / p.height, at = (o, k) => (Math.min(1 - k, Math.max(0, o)) / (1 - k) * 100).toFixed(1);
      return `background-image:url(${s});background-size:${(100 / w).toFixed(1)}% ${(100 / h).toFixed(1)}%;background-position:${at(p.focal[0] - w / 2, w)}% ${at(p.focal[1] - h * 0.46, h)}%`;
    };
    const campaignOf = (v) => (D.raw.campaigns.campaigns.find((c) => c.name === v.campaign) || {});
    /** The campaign's own board (Law 15.2.2.1), by the id the view names. */
    const boardOf = (v) => (D.raw.maps || []).find((m) => m.id === v.map) || null;

    /**
     * A hex's centre in plate pixels, read off the plate's field and grid the way
     * the board was drawn (tools/draw-map.mjs, and docs/js/worldmap.js for the
     * main map): the field is exactly `cols` hexes wide, odd rows shifted half a
     * hex, the rows centred top to bottom. Geometry, not a rule.
     */
    function geometry(m) {
      const f = m.plate.field, cols = m.grid.cols, rows = m.grid.rows;
      const w = f.width / cols, r = w / Math.sqrt(3), pitch = 1.5 * r;
      const ox = f.x - w / 4, oy = f.y + (f.height - ((rows - 1) * pitch + 2 * r)) / 2;
      return { W: m.plate.width, H: m.plate.height, r, centre: (c, row) => [ox + w * (c + 0.5 * (row & 1)) + w / 2, oy + pitch * row + r] };
    }

    /**
     * What the board is drawn from: a real-Earth board's relief picture with its hex
     * frame and its places stacked on it (docs/map/layers/<id>/, all on the plate's
     * own pixels), else the generated plate.
     */
    function pictureOf(m) {
      if (!m.plate.relief) return [m.plate.file];
      const dir = m.plate.relief.file.replace(/[^/]+$/, '');
      return [m.plate.relief.file, `${dir}hexes.svg`, `${dir}places.svg`];
    }

    function boardHtml(v) {
      const m = boardOf(v);
      if (!m || !m.plate) return '';
      const g = geometry(m), [px, py] = g.centre(...v.at);
      /* A crossing the card counts in legs has no course to row: the board shows where the story is bound, not how far (Law 15.2.3.1). */
      const sail = v.open.find((o) => o.course && o.course.length);
      const bound = sail || v.open.find((o) => o.goal && o.wait === 'nights');
      const pts = sail ? [[px, py], ...sail.course.map(([c, r]) => g.centre(c, r))] : bound ? [[px, py], g.centre(...bound.goal)] : [];
      const goal = bound && bound.goal ? g.centre(...bound.goal) : null;
      const s = spec.board;
      return `<div class="st-board" title="${esc(`${m.name}: the board the campaign names (Law 15.2.2.1). The ring is the party.`)}">${pictureOf(m).map((f, k) => `<img src="${base}map/${f}" alt="${k ? '' : esc(m.name)}" draggable="false">`).join('')}` +
        `<svg viewBox="0 0 ${g.W} ${g.H}" preserveAspectRatio="none" aria-hidden="true">` +
        (pts.length > 1 ? `<polyline points="${pts.map((p) => p.map((n) => n.toFixed(0)).join(',')).join(' ')}" fill="none" stroke="${ink.blue}" stroke-width="${s.courseWidth}" stroke-dasharray="${s.courseWidth * 2} ${s.courseWidth * 1.4}" stroke-linecap="round" opacity=".85"/>` : '') +
        (goal ? `<circle cx="${goal[0].toFixed(0)}" cy="${goal[1].toFixed(0)}" r="${(g.r * 0.8).toFixed(0)}" fill="none" stroke="${ink.blue}" stroke-width="${s.courseWidth}" opacity=".85"/>` : '') +
        `<circle cx="${px.toFixed(0)}" cy="${py.toFixed(0)}" r="${(g.r * s.party).toFixed(0)}" fill="${ink.red}" fill-opacity=".35" stroke="${ink.red}" stroke-width="${s.ring}"/>` +
        `<circle cx="${px.toFixed(0)}" cy="${py.toFixed(0)}" r="${(g.r * 0.22).toFixed(0)}" fill="${ink.red}"/></svg></div>` +
        `<p class="key" style="margin:4px 0 0">${esc(m.name)}, the campaign's own board. Your figure is ${esc(v.where)}; the red ring is the party${sail ? `; the dashed line is the course still to row, ${sail.course.length} hex${sail.course.length === 1 ? '' : 'es'}` : bound ? `; the dashed line points where the party is bound, ${bound.waiting.replace(/ \(\w+\)$/, '')} (the card counts the legs; the board does not measure them)` : ''}.</p>`;
    }

    /** A card's picture: its drawn plate, or - not drawn yet - a ruled window with the campaign's mark, as the book prints one. */
    function cardPicture(o, v) {
      const src = plateSrc(o.plate);
      if (src) return `<div class="st-plate" style="background-image:url(${src})" title="${esc(o.name)}"></div>`;
      const mark = campaignOf(v).id;
      return `<div class="st-window" title="${esc(`The plate for ${o.name} is not drawn yet`)}">${mark ? `<img src="${base}art/icons/campaign-${mark}.svg" alt="">` : ''}</div>`;
    }

    const steps = (o) => `<div class="st-steps" title="${o.step} of the card's ${o.of} steps played">${Array.from({ length: o.of }, (_, k) => `<i class="${k < o.step ? 'on' : ''}"></i>`).join('')}</div>`;
    const VERB = { roll: 'A roll', fight: 'A battle', choose: 'A choice', say: 'Said aloud' };

    function cardHtml(o, v) {
      const a = o.asks;
      const ask = !a ? '' : a.move
        ? `<div class="st-ask"><b class="verb">${VERB[a.move]}</b> ${esc(a.text)}${a.who.length ? `<div class="key">${a.move === 'say' ? 'To speak' : a.move === 'fight' ? 'Fighting' : a.move === 'choose' ? 'Whose choice' : 'To roll'}: ${esc(a.who.join(', '))}</div>` : ''}</div>`
        : `<div class="st-ask" style="--st-ask:currentColor;opacity:.85"><b class="verb">At nightfall</b> ${esc(a.text)}. <span class="key">End the day and the night plays it.</span></div>`;
      return `<div class="st-card">${cardPicture(o, v)}<div>` +
        `<div class="st-kicker">${esc(o.cardCode)} · chapter ${o.chapter} · ${esc(o.from)} · ${esc(o.site)}</div>` +
        `<h2>${esc(o.name)}</h2>${steps(o)}${o.replayed ? `<div class="key">Replayed ${o.replayed} time${o.replayed === 1 ? '' : 's'} from its first line (Law 15.2.3.4).</div>` : ''}</div></div>` +
        `<details${o.step <= 1 ? ' open' : ''}><summary>Read aloud</summary><div class="st-told">${esc(o.told)}</div></details>` +
        `<div class="st-play"><b>Play.</b> ${esc(o.play)}</div>${o.words.length ? `<div class="st-words">${o.words.map((w) => `<p>${esc(w)}</p>`).join('')}</div>` : ''}${ask}`;
    }

    function readyHtml(r) {
      return `<div class="st-card"><img class="st-back" src="${base}cards/back-CAM.svg" alt="The back of a campaign card"><div>` +
        `<div class="st-kicker">${esc(r.cardCode)} · chapter ${r.chapter} · ${esc(r.site)}</div><h2>${esc(r.name)}</h2>` +
        '<p>The story has reached this card. Turn it: it is read aloud first, then played (Law 15.2.3.1, 15.2.3.2).</p></div></div>';
    }

    function movesHtml(v) {
      const ms = v.moves;
      if (!ms.length) return '';
      const btn = (m, k) => `<div><button class="${m.can ? 'go' : ''}" data-st="${k}" ${m.can ? '' : 'disabled'} title="${esc(m.can ? m.label : m.why)}">${esc(m.label)}</button>${m.can ? '' : `<div class="st-why">${esc(m.why)}</div>`}</div>`;
      /* the turn button is shown greyed only while nothing else is asked, so a seat can see why the story is waiting */
      const live = ms.map((m, k) => [m, k]).filter(([m]) => m.do !== 'turn' || m.can || ms.length === 1);
      return `<h3>Your move <span class="key">every one a story move; end the day for the night's sailing, resting and waiting</span></h3><div class="st-moves">${live.map(([m, k]) => btn(m, k)).join('')}</div>`;
    }

    const track = (now, box) => (box ? `<div class="st-track" title="${now} of ${box}">${Array.from({ length: box }, (_, k) => `<i class="${k < now ? 'on' : ''}"></i>`).join('')}</div>` : '');
    const num = (letter, what, n) => `<span title="${esc(what)}"><abbr>${letter}</abbr><b>${n ?? '-'}</b></span>`;

    function side(part, total, colour, fresh) {
      if (!part) return '';
      const dice = part.dice.map((d, k) => `<span class="st-die${k >= part.kept ? ' dropped' : ''}${fresh ? ' fresh' : ''}" style="background:${colour}" title="${k >= part.kept ? 'Rolled and not counted: the best two are kept (Law 12.2.3)' : 'Counted'}">${d}</span>`).join('');
      const kept = part.dice.slice(0, part.kept).reduce((n, d) => n + d, 0);
      return `<div class="st-sum" style="--st-ink:${colour}"><div class="st-dice">${dice}</div>S ${part.strength} + gear ${part.gear} + dice ${kept} = <span class="st-total">${total}</span></div>`;
    }

    function battleHtml(v) {
      const b = v.foe;
      if (!b) return '';
      const r = b.roll, fresh = !!r && shownRoll !== `${r.round}:${b.exchanges}`;
      shownRoll = r ? `${r.round}:${b.exchanges}` : null;
      const who = !r ? '' : r.wounded === 'them' ? `${b.name} takes ${r.damage}.` : r.wounded === 'you' ? `${b.rollBy} takes ${r.damage}.` : 'A tie: nobody is hurt (Law 12.2.1.3).';
      return `<div class="st-battle"><div style="display:flex;gap:10px;align-items:start">${plateSrc(b.plate) ? `<div class="st-mini" style="width:70px;aspect-ratio:453/640;border-radius:4px;flex:none;${bg(b.plate)}"></div>` : ''}<div style="flex:1">` +
        `<h3 style="margin:0;color:${ink.red}" title="Its side rolls the red dice, run by ${esc(b.runBy)} (Law 11.3.1.3)">A battle with ${esc(b.name)}</h3>` +
        (b.healthBox ? track(Math.max(0, b.health ?? 0), b.healthBox) : '') +
        `<div class="st-nums">${num('H', 'Health on its board: at 0 it is beaten', b.health ?? '-')}${num('S', 'Strength: the base of its side of the roll', b.strength)}${num('A', 'Armour: added to its total, never moves', b.armour)}${b.extraDie ? '<span title="It rolls a third red die and keeps the best two">+ a third red die</span>' : ''}</div>` +
        `<div class="key">${b.exchanges} exchange${b.exchanges === 1 ? '' : 's'} · its dice rolled by ${esc(b.runBy)}${b.who ? ` · ${esc(b.who)} fights` : b.inTurn ? ` · in turn: ${esc(b.inTurn.join(', '))}` : ''}${b.limit ? ` · ${b.limit} exchange${b.limit === 1 ? '' : 's'} on the card` : ''}${b.mustWin ? ' · until an exchange is won' : ''}. With no blow struck by day it is fought at nightfall (Law 12.2.1).</div></div></div>` +
        (r ? `<div class="key" style="margin-top:6px">The last exchange, round ${r.round}${r.by === 'night' ? ', at nightfall' : ''}: ${esc(b.rollBy)}${r.thrown ? ', at range with no gear' : ''}</div><div class="st-roll">${side(r.blue, r.yours, ink.blue, fresh)}<div class="key">against</div>${side(r.red, r.theirs, ink.red, fresh)}</div><b>${esc(who)}</b>${r.turned ? ` <span class="key">(${r.turned} turned)</span>` : ''}` : '') +
        '</div>';
    }

    function partyHtml(v) {
      const fleet = v.fleet.ships || v.fleet.rowers ? `<div class="st-nums" style="margin:4px 0">${num('H', 'The fleet board: H counts the ships', `${v.fleet.ships} ship${v.fleet.ships === 1 ? '' : 's'}`)}${num('P', 'The fleet board: P counts the rowers, the pace a leg', `${v.fleet.rowers} rowers`)}${v.raft ? num('', `The raft, run as a ${v.raft.as}`, `a raft, hull ${v.raft.hull}`) : ''}</div>` : '';
      const hold = v.hold.length ? v.hold.map((x) => `${x.qty} ${esc(x.name)}`).join(', ') : 'empty';
      const stores = Object.keys(v.stores).length && v.act !== (campaignOf(v).acts || [])[0]?.name ? `<div class="key">Ithaca's stores: ${Object.entries(v.stores).map(([g, n]) => `${n} ${esc(D.name('commodity', g))}`).join(', ')}</div>` : '';
      const enc = v.board.length ? `<h3>The encounter board <span class="key">run by the player to the left of the one voice (Law 11.3.1.3)</span></h3><div class="st-enc">${v.board.map((b) => `<div title="${esc(`${b.name}: H ${b.health ?? '-'} S ${b.strength} A ${b.armour}${b.asleep ? ', asleep' : ''}${b.blind ? ', blinded' : ''}`)}"><div class="st-mini" style="${bg(b.plate)}">${plateSrc(b.plate) ? '' : esc(b.name[0])}</div>${esc(b.name)}${b.asleep ? ' · asleep' : ''}${b.blind ? ' · blinded' : ''}${b.kind === 'host' ? ' · host' : ''}</div>`).join('')}</div>` : '';
      const figs = v.figures.map((f) => {
        const state = [f.pig ? 'a pig' : '', f.held ? 'held' : '', f.with === 'household' ? 'with the household' : ''].filter(Boolean).join(', ');
        return `<div class="st-fig${f.mine ? ' mine' : ''}${f.pig || f.held || f.health <= 0 ? ' down' : ''}" title="${esc(`${f.name}: health ${f.health} of ${f.healthBox}, strength ${f.strength}; run by ${f.heldBy}`)}"><div class="st-face" style="${faceBg(f.plate)}">${plateSrc(f.plate) ? '' : esc(f.name[0])}</div><b>${esc(f.name)}</b>` +
          `${track(Math.max(0, f.health), f.healthBox)}<div class="st-nums">${num('H', `Health: at 0 a companion ${v.ownHeroes ? 'goes home to rest' : 'falls'}; ${v.lead} at 0 replays the chapter (Law 15.2.3.4)`, `${f.health}/${f.healthBox}`)}${num('S', 'Strength', f.strength)}</div>` +
          `<div class="key">${f.mine ? 'yours to move' : `run by ${esc(f.heldBy)}`}${state ? ` · ${esc(state)}` : ''}</div></div>`;
      }).join('');
      return `<h3>The party</h3>${fleet}${v.ownHeroes ? '' : `<div class="key">The hold: ${hold}</div>`}${stores}${enc}<div class="st-party">${figs}</div>`;
    }

    const fold = (v) => `<details style="margin-top:10px"><summary>What the words mean</summary><p class="key"><b>A chapter card</b> is turned when the story reaches it, read aloud, then played step by step. <b>The fleet board</b>: H counts the ships, P the rowers, and P is how far the fleet rows a leg. <b>The one voice</b> is whoever holds ${esc(v.lead)}: they move every figure nobody holds. <b>A roll</b>: the dice decide the price, never the outcome (Law 15.2.3.3). <b>A battle</b>: each who fights makes one exchange a round, blue dice against red, the lower total losing the difference in health. <b>Replayed</b>: a chapter that goes wrong, with ${esc(v.lead)} at 0, starts again from its first line${v.ownHeroes ? '' : ', keeping what was lost'} (Law 15.2.3.4). <b>The encounter board</b>: the monsters and people a chapter deals, run by the player to the left of the one voice.</p></details>`;

    function draw() {
      const tb = t();
      const v = tb && tb.campaign ? C.view(tb, ctx.me()) : null;
      if (!v) return close();
      const close1 = `<button class="close" id="st-close" title="Close (Esc)" aria-label="Close">${global.Looks ? global.Looks.icon('close') : '×'}</button>`;
      const doneList = `<div class="st-done" title="The chapter cards: done, open now, and still in the stack">${(D.raw.campaigns.cards.filter((k) => k.campaign === campaignOf(v).id).sort((a, b) => a.chapter - b.chapter)).map((k) => `<span class="${v.open.some((o) => o.chapter === k.chapter) ? 'open' : ''}" style="${v.told.includes(k.chapter) ? 'opacity:1' : ''}" title="${esc(`Chapter ${k.chapter}, ${k.name}: ${v.told.includes(k.chapter) ? 'done' : v.open.some((o) => o.chapter === k.chapter) ? 'open' : 'still in the stack'}`)}">${k.chapter}${v.told.includes(k.chapter) ? ' ✓' : ''}</span>`).join('')}</div>`;
      const end = v.won ? `<div class="st-end">The story is brought home in round ${v.won}.</div><p>The last card is turned and finished inside the game's ${v.rounds} rounds: the table wins together (Law 15.2.4.1).</p>`
        : v.lost ? `<div class="st-end">The story was not brought home.</div><p>The rounds ran out in round ${v.lost} with cards unturned or unfinished (Law 15.2.4.1). ${v.ownHeroes ? '' : `<span class="key">As printed the Odyssey cannot be finished in ${v.rounds} rounds (finding R-177, proposal P-95).</span>`}</p>` : '';
      const cards = v.open.map((o) => cardHtml(o, v)).join('') + (v.ready ? readyHtml(v.ready) : '');
      sheet.innerHTML = `${close1}<div class="pbody">` +
        `<div class="st-kicker">${esc(v.campaign)} · ${esc(v.act || '')} · round ${tb.round} of ${v.rounds}${v.replays ? ` · ${v.replays} replay${v.replays === 1 ? '' : 's'}` : ''}</div>` + doneList + end +
        `<div class="st-wrap"><div>${cards || (end ? '' : '<p class="key">No card is open; the story waits for the night.</p>')}${movesHtml(v)}</div>` +
        `<div>${boardHtml(v)}${battleHtml(v)}${partyHtml(v)}</div></div>${fold(v)}</div>`;
      sheet.querySelector('#st-close').onclick = close;
      for (const b of sheet.querySelectorAll('[data-st]')) b.onclick = () => act(v.moves[Number(b.dataset.st)]);
    }

    function act(m) {
      if (!m || !m.can) return false;
      const ok = ctx.act(m.act);
      render();
      return ok;
    }

    /** What the story asks this seat, as a key: a new ask, a new card or the ending opens the screen. */
    function key() {
      const tb = t();
      if (!tb || !tb.campaign) return null;
      const v = C.view(tb, ctx.me());
      if (v.won || v.lost) return `end:${v.won || v.lost}`;
      const asked = v.moves.filter((m) => m.can).map((m) => m.label).join('|');
      return asked ? `${v.open.map((o) => `${o.chapter}.${o.step}`).join(',')}:${asked}` : null;
    }

    /** Called whenever the table may have moved (the page's hud). */
    function render() {
      const tb = t();
      if (!tb || !tb.campaign) { if (isOpen) close(); return; }
      const k = key();
      /* the first look at the table: the story opens on it */
      if (!primed) { primed = true; seen = k; open(); return; }
      if (k && k !== seen) { seen = k; open(); return; }
      seen = k;
      if (isOpen) draw();
    }

    function close() { isOpen = false; sheet.style.display = 'none'; }
    function open() { const tb = t(); if (!tb || !tb.campaign) return; if (ctx.onOpen) ctx.onOpen(); isOpen = true; sheet.style.display = 'block'; draw(); }
    function toggle() { if (isOpen) close(); else open(); }

    return { render, open, close, toggle, isOpen: () => isOpen, el: sheet, key: spec.key, playing: () => { const tb = t(); return !!(tb && tb.campaign); } };
  }

  global.StoryScreen = { mount };
})(typeof window !== 'undefined' ? window : globalThis);
