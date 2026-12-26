/*
 * stargaze.js - the controls on screen while you look through the Observatory's telescope.
 *
 * A tilt lever under the left thumb, a handwheel under the right, two dials between them, and buttons for the eyepiece, the names,
 * the clock drive, time, the tours and the logbook. Dragging the sky moves the telescope too, a pinch or the wheel zooms, and a tap
 * on anything tells you what it is. docs/js/nightsky.js does the sums, docs/js/skydraw.js the drawing; the words, tours and finds are
 * data/nightsky.json, the numbers data/components.json world.observatory, the look docs/world/looks.css .gaze over the cab's.
 * What you have found is kept on this device (KEY) and nowhere else; none of it touches the game.
 */
(function (global) {
  'use strict';
  const KEY = 'game1.world.nightsky', MIN = 60000, DAY = 86400000;
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const fill = (s, o) => String(s || '').replace(/\{(\w+)\}/g, (m, k) => (o[k] !== undefined ? o[k] : m));

  function readBook() { let b = null; try { b = JSON.parse(localStorage.getItem(KEY) || 'null'); } catch (e) { /* none kept */ } return Object.assign({ found: {}, tours: {}, place: null }, b); }
  function keepBook(b) { try { localStorage.setItem(KEY, JSON.stringify(b)); } catch (e) { /* the book lasts as long as the tab */ } }

  /** The steps of a tour over a place from a moment on: each { t (a target, or 'pole' or 'south'), zoom, say, ms, place, draw, note }. Pure, so a check can read it. */
  function plan(K, tour, ms, home) {
    const W = K.data.words.tours, low = K.spec.sky.lowDeg, night = K.tonight(ms, home), time = (x, p) => K.clock(x, p).time;
    const at = (t, from, p) => (K.height(t, from, p) > low + 6 && K.sunHeight(from, p) < -9 ? { ms: from } : (() => { const b = K.bestTonight(t, from, p); return b.alt > low ? { ms: b.at, note: fill(W.moved, { time: time(b.at, p) }) } : null; })());
    if (tour.auto) {
      const all = [...K.targets.values()].filter((t) => (tour.auto === 'planets' ? t.kind === 'planet' && t.best > 4 : t.best > 5)), out = [], kinds = {};
      for (const t of all.sort((a, b) => b.best - a.best)) {
        if (tour.auto === 'best' && (out.length >= tour.count || (kinds[t.kind] || 0) >= 2 || K.height(t, night, home) < low + 6)) continue;
        const w = at(t, night, home); if (!w) continue; kinds[t.kind] = (kinds[t.kind] || 0) + 1;
        out.push({ t, zoom: 'near', say: tour.auto === 'planets' ? t.text.name : t.text.see, ms: w.ms, place: home, note: w.note });
      }
      out.sort((a, b) => a.ms - b.ms); if (out[0] && tour.intro) out[0].say = `${tour.intro} ${out[0].say}`;
      return out;
    }
    /* a tour with a leading star is told where that star climbs well: over your own town if it does, on a later night if it must, else over the place it borrows */
    let place = home, start = night, note = '';
    if (tour.lead) {
      /* the first month from now with it well up in the evening */
      const t = K.targets.get(tour.lead), high = (p) => { for (let k = 0; k < 13; k++) { const m = K.tonight(ms + k * 30 * DAY, p); if (K.height(t, m, p) >= (k ? 38 : 30)) return m; } return null; };
      let m = high(home); if (m === null) { place = K.places.get(tour.borrow); m = high(place) || K.tonight(ms, place); note = fill(W.borrowed, { place: home.name, there: place.name }); }
      if (Math.abs(m - night) > DAY) note = [note, fill(W.moved, { time: K.clock(m, place).date })].filter(Boolean).join(' '); start = m;
    }
    return tour.steps.map((s, i) => {
      const p = s.at ? K.places.get(s.at.place) : place, t = K.targets.get(s.to) || s.to; let m = s.at ? (s.at.utc ? Date.parse(s.at.utc) : K.clockAt(s.at.on, s.at.hour, p)) : start, n = i ? '' : note;
      if (!s.at && t.id) { const w = at(t, start, p); if (w && w.ms !== m) { m = w.ms; n = w.note; } }
      return { t, zoom: s.zoom === 'low' || s.zoom === 'high' ? 'near' : s.zoom, say: s.say, ms: m, place: p, draw: s.draw || tour.draw || null, note: n };
    });
  }

  /** The things best worth a look that stand well up now, best first, no more than two of a kind: what the wheel in the room swings the telescope to. */
  function upNow(K, ms, home, n) {
    const kinds = {}, out = [];
    for (const t of [...K.targets.values()].sort((a, b) => b.best - a.best)) {
      if (out.length >= n) break; if (t.kind.endsWith('eclipse') || (kinds[t.kind] || 0) >= 2) continue; const h = K.height(t, ms, home); if (h < 22 || h > 80) continue; kinds[t.kind] = (kinds[t.kind] || 0) + 1; out.push(t);
    }
    return out;
  }
  /** The best picture in the stars that is well up now. */
  function first(K, ms, home) { let best = null; for (const t of K.targets.values()) if (t.kind === 'constellation') { const h = K.height(t, ms, home); if (h > 22 && h < 78 && (!best || t.best > best.best)) best = t; } return best; }

  /**
   * `o`: K (NightSky.create's), D (SkyDraw.create's), place { id, name, lat, lon } (your town), leave() (you step back), faint (where the
   * faint stars' file is), still (true: no clock of its own; call frame(dt) yourself), now (the moment, for a check).
   */
  function create(o) {
    const { K, D } = o, W = K.data.words, spec = K.spec, M = global.NightSky.math, book = readBook(), wall = () => (o.now === undefined ? Date.now() : o.now);
    const town = { ...o.place, id: 'town' }, homeNow = () => K.places.get(book.place) || town;
    let place = homeNow(), ms = K.tonight(wall(), place), rate = 1, live = true, names = true, chosen = null, centred = false, panel = null, tour = null, ecl = null, extra = null, told = '', until = 0, last = null, bodies = null, bodiesAt = [], clock = 0, drawn = -1, span = null;
    const s = K.scope({ alt: 45, az: place.lat < 0 ? 0 : 180 });

    const el = document.createElement('div'); el.className = 'cab gaze'; el.id = 'gaze'; el.dataset.panel = '';
    const btn = (id, key) => `<button type="button" data-gaze="${id}" title="${esc(W.hints[id])}"><b>${esc(W.buttons[id])}</b>${id === 'eyepiece' ? '<i></i>' : ''}<kbd>${key}</kbd></button>`;
    const ticks = (a, b, by, r, long) => { let d = ''; for (let x = a; x <= b; x += by) { const q = (x * Math.PI) / 180, k = long && x % long === 0 ? r - 8 : r - 5; d += `M${(50 + Math.sin(q) * r).toFixed(1)} ${(50 - Math.cos(q) * r).toFixed(1)}L${(50 + Math.sin(q) * k).toFixed(1)} ${(50 - Math.cos(q) * k).toFixed(1)}`; } return `<path class="tick" d="${d}"/>`; };
    const spokes = Array.from({ length: 8 }, (_, i) => { const a = (i * Math.PI) / 4, x = Math.cos(a), y = Math.sin(a); return `<path d="M${50 + x * 12} ${50 + y * 12}L${50 + x * 42} ${50 + y * 42}"/><circle class="knob" cx="${50 + x * 45}" cy="${50 + y * 45}" r="5"/>`; }).join('');
    el.innerHTML = `
      <canvas></canvas>
      <div class="cab-way gaze-strip" data-hud-furniture><p><b class="name"></b><span class="when"></span></p><p class="say" aria-live="polite"></p></div>
      <button type="button" class="gaze-leave" data-hud-furniture data-gaze="leave"><b>${esc(W.room.leave)}</b></button>
      <p class="gaze-over"><i></i><b></b></p>
      <div class="gaze-drive">
        <div class="cab-lever cab-regulator gaze-tilt" data-hud-furniture role="slider" aria-label="${esc(W.levers.tilt.name)}" aria-valuemin="0" aria-valuemax="90" title="${esc(W.levers.tilt.hint)}"><b>${esc(W.levers.tilt.name)}</b><em>${esc(W.levers.tilt.up)}</em><i class="slot"><i class="grip"></i></i><em>${esc(W.levers.tilt.down)}</em><kbd>W S</kbd></div>
        <div class="cab-mid" data-hud-furniture>
          <div class="cab-dials gaze-dials">
            <svg viewBox="0 0 100 100" class="compass" role="img" aria-label="${esc(W.dials.compass)}"><title>${esc(W.dials.compass)}</title><circle class="rim" cx="50" cy="50" r="46"/>${ticks(0, 330, 30, 43)}<path class="slit" d="M34.6 16.8A36.600 36.600 0 0 1 65.400 16.800L62.500 23.200A29.600 29.600 0 0 0 37.500 23.200Z"/><text class="n" x="50" y="31">${W.compass[0]}</text><text x="78" y="55">${W.compass[2]}</text><text x="50" y="80">${W.compass[4]}</text><text x="22" y="55">${W.compass[6]}</text><path class="hand" d="M50 60L50 17"/><circle class="hub" cx="50" cy="50" r="6"/></svg>
            <svg viewBox="0 0 100 100" class="height" role="img" aria-label="${esc(W.dials.height)}"><title>${esc(W.dials.height)}</title><circle class="rim" cx="50" cy="50" r="46"/>${ticks(0, 90, 10, 43, 30)}<text class="deg" x="27" y="56"></text><text class="small" x="50" y="79">${esc(W.dials.up)}</text><path class="hand" d="M50 50L85 50"/><circle class="hub" cx="50" cy="50" r="6"/></svg>
          </div>
          <div class="cab-buttons">${btn('eyepiece', 'Z')}${btn('names', 'N')}${btn('follow', 'F')}${btn('time', 'T')}${btn('tours', 'O')}${btn('logbook', 'L')}</div>
        </div>
        <div class="cab-lever cab-brake gaze-turn" data-hud-furniture title="${esc(W.levers.turn.hint)}"><b>${esc(W.levers.turn.name)}</b><svg viewBox="-4 -4 108 108" class="wheel" aria-hidden="true"><g>${spokes}<circle class="ring" cx="50" cy="50" r="30"/><circle class="hub" cx="50" cy="50" r="11"/></g></svg><button type="button" data-turn="-1"><b>${esc(W.levers.turn.left)}</b></button><button type="button" data-turn="1"><b>${esc(W.levers.turn.right)}</b></button></div>
      </div>
      <div class="gaze-low" data-hud-furniture hidden></div>
      <div class="gaze-sheet" data-hud-furniture hidden></div>`;
    document.body.appendChild(el); document.body.classList.add('gazing');
    const $ = (q) => el.querySelector(q), cv = $('canvas'), g = cv.getContext('2d'), low = $('.gaze-low'), sheet = $('.gaze-sheet'), drive = $('.gaze-drive'), strip = $('.gaze-strip');
    const N = { name: $('.name'), when: $('.when'), say: $('.say'), glow: $('.gaze-over i'), safe: $('.gaze-over b'), needle: $('.compass .hand'), slit: $('.compass .slit'), lift: $('.height .hand'), deg: $('.deg'), grip: $('.gaze-tilt .grip'), slot: $('.gaze-tilt .slot'), tilt: $('.gaze-tilt'), wheel: $('.wheel g'), lens: $('[data-gaze=eyepiece] i') };
    const B = Object.fromEntries([...el.querySelectorAll('[data-gaze]')].map((b) => [b.dataset.gaze, b]));
    const text = (n, v) => { if (n.textContent !== v) n.textContent = v; }, set = (n, k, v) => { if (n.getAttribute(k) !== v) n.setAttribute(k, v); };
    const say = (t) => { told = t; until = clock + 4.5; drawn = -1; };

    /* ---- what you are looking at */
    const conT = (c) => [...K.targets.values()].find((t) => t.con === c.id) || { kind: 'constellation', con: c.id, name: c.name === c.latin ? c.latin : `${c.latin}, ${c.name}`, say: '' };
    const GREEK = { α: 'Alpha', β: 'Beta', γ: 'Gamma', δ: 'Delta', ε: 'Epsilon', ζ: 'Zeta', η: 'Eta', θ: 'Theta', ι: 'Iota', κ: 'Kappa', λ: 'Lambda', μ: 'Mu', ν: 'Nu', ξ: 'Xi', ο: 'Omicron', π: 'Pi', ρ: 'Rho', σ: 'Sigma', τ: 'Tau', υ: 'Upsilon', φ: 'Phi', χ: 'Chi', ψ: 'Psi', ω: 'Omega' };
    /** Any star as something to tell: its own find where it has one, else what its light says. */
    function starT(x) {
      const t = x.name && [...K.targets.values()].find((q) => q.star === x.name); if (t) return t;
      const c = K.conAt(x.v), con = c ? (c.name === c.latin ? c.latin : `${c.latin}, ${c.name}`) : '', S = W.star, hue = x.bv < 0 ? 'blue' : x.bv < 0.4 ? 'white' : x.bv < 0.85 ? 'yellow' : x.bv < 1.45 ? 'orange' : 'red';
      return { kind: 'star', i: x.i, v: x.v, name: x.name || (GREEK[x.bayer && x.bayer[0]] ? `${GREEK[x.bayer[0]]}, in ${c ? c.latin : ''}` : fill(S.see, { con: c ? c.latin : '' }).replace(/\.$/, '')), say: fill(S.see, { con }), text: { see: S.colour[hue], name: fill(S.see, { con }), deeper: fill(S.far, { bright: S.bright[x.mag < 0.6 ? 0 : x.mag < 2 ? 1 : x.mag < 3.5 ? 2 : x.mag < 5 ? 3 : 4] }) } };
    }
    const way = (az) => W.ways[Math.round(az / 45) % 8];
    /** The one line about a thing: what it says of itself, or where it is. */
    function lineOf(t) {
      const h = altAz(t); if (!h) return ''; if (h.alt < 0) return W.below;
      if (last && last.light > 0.55 && !t.body && !(last.cover && last.cover.total)) return W.day;
      const own = place.lat < 0 && t.south ? t.south : t.say, r = t.body && t.kind === 'planet' && s.deg < 12 ? K.body(t.body, ms, place).km / 299792.458 : 0;
      if (r) return fill(W.light, { way: way(h.az), t: r > 5400 ? fill(W.spans.hour, { n: Math.round(r / 3600) }) : fill(W.spans.min, { n: Math.round(r / 60) }) });
      return own || fill(W.where, { n: Math.round(h.alt), way: way(h.az) });
    }
    const altAz = (t) => { const v = t.v || (t.id || t.con || t.body ? K.whereOf(t, ms, place) : null); return v ? M.toAltAz(M.mul(K.frame(ms, place), v)) : null; };
    const POINT = { pole: () => ({ kind: 'point', name: W.pole, v: K.pole(place), say: '' }), south: () => ({ kind: 'point', name: W.ways[4][0].toUpperCase() + W.ways[4].slice(1), ground: true, say: '' }) };

    /** Swing round to a thing and, once there, put in the eyepiece that suits it. */
    function visit(t, zoom, then) {
      chosen = t; extra = null; centred = false;
      const want = zoom === 'near' || !zoom ? D.field(t.kind === 'point' ? { kind: 'constellation' } : t, ms, place) : null;
      if (s.deg < 30 && s.deg < (want || 99)) lens('eye');
      const arrive = () => { centred = true; if (want) { s.zoomTo = want; s.zoom = nearest(want); } else lens(zoom); if (then) then(); };
      s.goTo(t.ground ? () => M.fromAltAz(7, place.lat < 0 ? 180 : 0) : (F) => M.mul(F, K.whereOf(t, ms, place)), arrive);
      drawn = -1;
    }
    const LENS = ['wide', 'eye', 'low', 'high'], nearest = (d) => LENS.reduce((a, b) => (Math.abs(Math.log(spec.eyepieces[b].deg / d)) < Math.abs(Math.log(spec.eyepieces[a].deg / d)) ? b : a));
    function lens(id) { s.zoom = id; s.zoomTo = null; drawn = -1; }
    /** Go to a moment and a place; `keep` leaves an eclipse's marks up. */
    function when(m, p, keep) { if (Math.abs(m - ms) > 20 * MIN || p !== place) { el.classList.remove('blink'); void el.offsetWidth; el.classList.add('blink'); } ms = m; place = p; live = false; span = null; bodies = null; s.hold = null; if (!keep) ecl = null; drawn = -1; }
    function tonight() { place = homeNow(); when(K.tonight(wall(), place), place); rate = 1; live = true; }
    const own = () => { centred = false; if (tour && !tour.mine) { tour.mine = true; say(W.tours.yours); } };

    /* ---- the logbook */
    const canLog = (t) => !!(t && t.id && K.targets.has(t.id) && (altAz(t) || { alt: -1 }).alt > 0 && (t.kind !== 'sun-eclipse' || (last && last.cover.share > 0)));
    const count = () => Object.keys(book.found).filter((id) => K.targets.has(id)).length;
    function log(t, quiet) { if (!canLog(t) || book.found[t.id]) return false; book.found[t.id] = { ms, place: { name: place.name, lat: place.lat, lon: place.lon, tz: place.tz, solar: place.solar } }; keepBook(book); const n = count(), of = K.targets.size; if (!quiet) say(fill(n === of ? W.log.all : W.log.added, { n, of })); return true; }
    const sketches = new Map();
    function sketchOf(t) { const f = book.found[t.id]; if (!sketches.has(t.id)) sketches.set(t.id, D.sketch(t, 216, f.ms, f.place)); return sketches.get(t.id); }

    /* ---- what stands at the foot of the screen: the levers, or a paper card in their place */
    const key2 = (id, label, on) => `<button type="button" data-do="${id}"${on ? ' class="on"' : ''}><b>${esc(label)}</b></button>`;
    function showCard(t) {
      if (!t.text) { put(null); return; }
      const C = W.card, had = t.id && book.found[t.id], from = (t.from || []).map((f) => K.data.sources[f] && K.data.sources[f].name).filter(Boolean);
      put('card', `<div class="gaze-paper"><h4>${esc(C.see)}</h4><p>${esc(t.text.see)}</p><h4>${esc(C.name)}</h4><p>${esc(t.text.name)}</p><h4>${esc(C.deeper)}</h4><p>${esc(t.text.deeper)}</p>${from.length ? `<details><summary>${esc(C.from)}</summary><p>${from.map(esc).join('<br>')}</p></details>` : ''}</div>
        <div class="cab-buttons gaze-acts">${t.id ? key2('log', had ? C.logged : C.log, !had) : ''}${t.id === 'jupiter' ? key2('moons', W.eyepieces.moons) : ''}${key2('back', C.back)}</div>`);
      if (had) low.querySelector('[data-do=log]').disabled = true;
    }
    function showTour() {
      const T = W.tours, st = tour.steps[tour.i], end = tour.i === tour.steps.length - 1;
      put('tour', `<div class="gaze-paper"><h3>${esc(tour.def.name)}<small>${esc(fill(T.step, { i: tour.i + 1, n: tour.steps.length }))}</small></h3><p>${esc(st.say)}</p>${st.note ? `<p class="note">${esc(st.note)}</p>` : ''}</div><div class="cab-buttons gaze-acts">${key2('next', end ? T.end : T.next, true)}${key2('wheel', T.wheel)}</div>`);
    }
    function put(kind, html) { panel = kind; low.hidden = !kind; low.className = `gaze-low gaze-${kind}`; drive.hidden = !!kind; if (kind) low.innerHTML = html; el.dataset.panel = kind || ''; drawn = -1; }

    /* ---- time */
    const speeds = [...spec.play.slice(1).map((x) => -x).reverse(), 0, ...spec.play];
    function showTime() {
      const T = W.time, opts = [town, ...[...K.places.values()].filter((p) => p.city || p === place)].map((p) => `<option value="${p.id}"${p.id === place.id ? ' selected' : ''}>${esc(p.id === 'town' ? `${p.name}` : p.name)}</option>`).join('');
      put('time', `<p class="head"><b>${esc(T.title)}</b><span class="fast"></span></p>
        <div class="gaze-slide" role="slider" aria-label="${esc(T.title)}" tabindex="0"><i class="slot"><i class="fill"></i></i><i class="marks"></i><i class="grip"></i></div>
        <div class="cab-buttons four">${key2('slower', T.back)}${key2('pause', T.pause)}${key2('faster', T.forward)}${key2('tonight', T.tonight)}</div>
        <div class="cab-buttons four thin">${key2('day-', `− ${T.day}`)}${key2('day+', `+ ${T.day}`)}${key2('month-', `− ${T.month}`)}${key2('month+', `+ ${T.month}`)}</div>
        <p class="head"><b>${esc(T.jump)}</b><label>${esc(T.where)} <select>${opts}</select></label></p>
        <div class="cab-buttons four">${K.data.eclipses.map((e) => `<button type="button" data-ecl="${e.id}"><b>${esc(e.year)}</b><i>${esc(e.name)}</i></button>`).join('')}</div>
        <div class="cab-buttons two">${key2('nextecl', T.next)}${key2('done', W.tours.home)}</div>`);
      low.querySelector('select').onchange = (e) => { const id = e.target.value; book.place = id === 'town' ? null : id; keepBook(book); const p = homeNow(), was = K.clock(ms, place); void was; when(live ? K.tonight(wall(), p) : ms, p); live = rate === 1 && live; rate = 1; look(); };
      const sl = low.querySelector('.gaze-slide'); let held = null;
      const to = (e) => { const r = sl.getBoundingClientRect(), w = window0(); ms = w.from + clamp((e.clientX - r.left - 14) / (r.width - 28 || 1), 0, 1) * (w.to - w.from); live = false; rate = 0; drawn = -1; };
      sl.addEventListener('pointerdown', (e) => { held = e.pointerId; if (sl.setPointerCapture) sl.setPointerCapture(held); to(e); e.preventDefault(); });
      sl.addEventListener('pointermove', (e) => { if (e.pointerId === held) to(e); });
      for (const t of ['pointerup', 'pointercancel']) sl.addEventListener(t, () => { held = null; });
      drawTime();
    }
    /** The stretch of time the slider covers, and its marks. */
    function window0() {
      if (span && ms >= span.from - MIN && ms <= span.to + MIN) return span;
      const T = W.time;
      if (ecl) { const e = ecl.e; span = { from: e.from - 25 * MIN, to: e.to + 25 * MIN, marks: [[e.from, T.bite], [e.total && e.darkFrom ? (e.kind === 'sun' ? e.most : e.darkFrom) : e.most, e.total ? (e.kind === 'sun' ? T.dark : T.red) : T.most], [e.to, T.last]] }; if (ms >= span.from && ms <= span.to) return span; ecl = null; }
      const n = K.night(ms, place, 0.833); span = n && ms > n.from - 60 * MIN ? { from: n.from - 60 * MIN, to: n.to + 60 * MIN, marks: [[n.from, T.sunset], [n.to, T.sunrise]] } : { from: ms - 8 * 60 * MIN, to: ms + 8 * 60 * MIN, marks: [] };
      if (ms > span.to) span = { from: ms - 8 * 60 * MIN, to: ms + 8 * 60 * MIN, marks: [] };
      return span;
    }
    function drawTime() {
      if (panel !== 'time') return; const w = window0(), at = clamp((ms - w.from) / (w.to - w.from), 0, 1), T = W.time, fast = effective();
      low.style.setProperty('--at', at.toFixed(4)); text(low.querySelector('.fast'), rate === 0 ? T.stopped : rate === 1 ? T.live : fill(rate < 0 ? T.backward : T.fast, { n: Math.abs(fast) }));
      const m = low.querySelector('.marks'), html = w.marks.map(([x, l]) => `<i style="--x:${((x - w.from) / (w.to - w.from)).toFixed(4)}"><b>${esc(K.clock(x, place).time.replace(/ [ap]m$/, (q) => (w.marks.length > 2 ? '' : q)))}</b><u>${esc(l)}</u></i>`).join(''); if (m.dataset.is !== html) { m.innerHTML = html; m.dataset.is = html; }
      text(low.querySelector('[data-do=pause] b'), rate === 0 ? T.play : T.pause); low.querySelector('[data-do=tonight]').classList.toggle('on', live);
      for (const b of low.querySelectorAll('[data-ecl]')) b.classList.toggle('on', !!(ecl && ecl.x && ecl.x.id === b.dataset.ecl));
    }
    /* the dark of an eclipse of the Sun is over in a few minutes, so the clock slows down to give it about a quarter of a minute */
    const effective = () => (ecl && ecl.e.kind === 'sun' && ecl.e.total && Math.abs(rate) >= 60 && ms > ecl.e.darkFrom - 8000 && ms < ecl.e.darkTo + 8000 ? Math.round(clamp(ecl.e.darkS / 14, 5, 20)) * Math.sign(rate) : rate);
    function jump(e, x, p) {
      if (!e) { say(W.time.none); return; } const T = K.targets.get(e.kind === 'sun' ? 'sun-eclipse' : 'moon-eclipse');
      when((e.total ? e.darkFrom : e.most) - (e.kind === 'sun' ? 7 : 14) * MIN, p, true); ecl = { e, x }; span = null; rate = 60; s.follow = true; visit(T); showTime();
    }
    const shift = (d, mo) => { const m = new Date(ms); if (mo) { m.setUTCMonth(m.getUTCMonth() + mo); } else m.setTime(ms + d * DAY); when(m.getTime(), place); rate = 1; };

    /* ---- the sheets: tours and the logbook */
    const ICON = {
      best: '<path d="M60 26a26 26 0 1 0 0 48 30 30 0 0 1 0-48z" fill="#f2e6c0"/><circle cx="26" cy="38" r="3"/><circle cx="20" cy="62" r="2"/><circle cx="38" cy="68" r="2"/>',
      south: '<path d="M50 20V80M32 52L68 44" stroke="#c89a4c" stroke-width="2"/><circle cx="50" cy="20" r="6"/><circle cx="50" cy="80" r="6"/><circle cx="32" cy="52" r="5"/><circle cx="68" cy="44" r="5"/><circle cx="60" cy="62" r="3"/>',
      planets: '<circle cx="50" cy="50" r="19" fill="#e3bd80"/><ellipse cx="50" cy="50" rx="38" ry="10" fill="none" stroke="#e6c070" stroke-width="4" transform="rotate(-18 50 50)"/><path d="M31.500 46A19 19 0 0 1 68 44L50 51z" fill="#e3bd80"/>',
      stars: '<circle cx="24" cy="50" r="6" fill="#a9c1ff"/><circle cx="42" cy="50" r="9" fill="#ffeeb8"/><circle cx="70" cy="50" r="17" fill="#e8713f"/>',
      pictures: '<path d="M24 70a28 28 0 0 1 52 0M34 76a18 18 0 0 1 32 0" fill="none" stroke="#c89a4c" stroke-width="4"/><circle cx="20" cy="46" r="3"/><circle cx="36" cy="32" r="4"/><circle cx="50" cy="38" r="3"/><circle cx="66" cy="27" r="4"/><circle cx="80" cy="42" r="3"/>',
      galileo: '<circle cx="50" cy="50" r="13" fill="#e8d2a4"/><path d="M38 46H62M38 54H62" stroke="#a8683c" stroke-width="3"/><circle cx="14" cy="50" r="3.500"/><circle cx="27" cy="50" r="3.500"/><circle cx="73" cy="50" r="3.500"/><circle cx="87" cy="50" r="3.500"/>',
    };
    function openSheet(kind) {
      if (tour) stop(true); if (panel) put(null); sheet.hidden = false; el.dataset.sheet = kind; sheet.scrollTop = 0;
      if (kind === 'tours') {
        const T = W.tours, first = K.data.tours.find((t) => !book.tours[t.id]);
        sheet.innerHTML = `<div class="page"><h2>${esc(T.title)}</h2><p class="sub">${esc(T.line)}</p>${K.data.tours.map((t) => `<button type="button" class="tour" data-tour="${t.id}"><svg viewBox="0 0 100 100" aria-hidden="true"><circle class="disc" cx="50" cy="50" r="47"/>${ICON[t.id] || ICON.best}</svg><span><b>${esc(t.name)}</b><i>${esc(t.line)}</i></span><u class="${book.tours[t.id] ? 'done' : t === first ? 'on' : ''}">${esc(book.tours[t.id] ? T.done : T.go)}</u></button>`).join('')}</div>${foot()}`;
      } else {
        const L = W.log, n = count(), of = K.targets.size, all = [...K.targets.values()].sort((a, b) => (book.found[b.id] ? 1 : 0) - (book.found[a.id] ? 1 : 0) || b.best - a.best);
        sheet.innerHTML = `<div class="page"><h2>${esc(L.title)}</h2><p class="sub">${esc(fill(L.count, { n, of }))}</p><i class="bar2"><i style="width:${((100 * n) / of).toFixed(1)}%"></i></i><p class="sub small">${esc(L.note)}</p><div class="finds">${all.map((t) => { const f = book.found[t.id]; return `<button type="button" class="find${f ? '' : ' not'}" data-find="${t.id}"><span class="ring">${f ? '' : '?'}</span><b>${esc(t.name.replace(/^An /, '').replace(/^e/, 'E'))}</b><i>${f ? esc(stamp(f)) : ''}</i></button>`; }).join('')}</div></div>${foot()}`;
        /* the sketches and the hints one a frame, so the book opens at once */
        const jobs = all.map((t) => () => { const b = sheet.querySelector(`[data-find="${t.id}"]`); if (!b) return; if (book.found[t.id]) b.querySelector('.ring').appendChild(sketchOf(t)); else b.querySelector('i').textContent = hint(t); });
        const run = () => { if (el.dataset.sheet !== 'log' || !el.isConnected) return; const j = jobs.shift(); if (!j) return; j(); if (o.still) run(); else requestAnimationFrame(run); }; run();
      }
    }
    const foot = () => `<div class="cab-buttons foot">${key2('shut', W.tours.home)}</div>`;
    const stamp = (f) => { const c = K.clock(f.ms, f.place); return fill(W.log.stamp, { ...c, place: f.place.name }); };
    const never = (u) => fill(u.skims ? W.log.skims : W.log.never, { place: place.name });
    function hint(t) {
      const u = K.whenUp(t, ms, place), L = W.log, v = altAz(t); if (u.state === 'time') return t.hint || ''; if (u.state === 'up') return `${L.up}. ${fill(W.where, { n: Math.round(v.alt), way: way(v.az) })}`;
      if (u.state === 'later') return fill(L.later, { time: K.clock(u.at, place).time }); if (u.state === 'season') return fill(u.next ? L.next : L.season, { month: K.clock(u.at, place).month }); return never(u);
    }
    function shut() { sheet.hidden = true; sheet.innerHTML = ''; el.dataset.sheet = ''; drawn = -1; }
    /** From the logbook to the thing: now if it is up, else at the next time it is. */
    function find(t) {
      if (t.kind.endsWith('eclipse')) { shut(); const f = book.found[t.id]; if (f) { const x = K.data.eclipses.find((e) => Math.abs(Date.parse(e.near) - f.ms) < DAY); if (x) { jump(K.eclipse(x), x, K.places.get(x.place)); return; } } showTime(); return; }
      const u = K.whenUp(t, ms, place); if (u.state === 'never') { say(never(u)); shut(); return; }
      shut(); if (u.state !== 'up') { when(u.at + 20 * MIN, place); say(fill(W.tours.moved, { time: u.state === 'season' ? `${K.clock(u.at, place).date}` : K.clock(u.at, place).time })); } visit(t); showCard(t);
    }

    /* ---- a tour: the astronomer steers, one step at a time */
    function start(def) { shut(); const steps = plan(K, def, live ? wall() : ms, homeNow()); if (!steps.length) { say(W.tours.none); return; } tour = { def, steps, i: 0, was: { ms, place, rate, live } }; go(); }
    function go() {
      const st = tour.steps[tour.i]; tour.mine = false; if (Math.abs(st.ms - ms) > 2 * MIN || st.place !== place) when(st.ms, st.place); rate = 1; s.follow = true; names = true;
      const t = typeof st.t === 'string' ? POINT[st.t]() : st.t, mine = tour; showTour(); visit(t, st.zoom, () => { if (tour === mine) log(t, true); });
    }
    function next() { if (tour.i < tour.steps.length - 1) { tour.i++; go(); return; } book.tours[tour.def.id] = wall(); keepBook(book); const w = tour.was; tour = null; put(null); if (w.place !== place || Math.abs(w.ms - ms) > 5 * MIN) { when(w.ms, w.place); live = w.live; look(); } lens('eye'); say(W.tours.over); }
    function stop(quiet) { tour = null; if (panel === 'tour') put(null); if (!quiet) say(W.tours.yours); }

    /* ---- hands on it */
    const DO = {
      log: () => { log(chosen); showCard(chosen); }, moons: () => { extra = extra ? null : 'moons'; if (extra) { s.zoom = 'high'; s.zoomTo = spec.eyepieces.moons.deg; } else s.zoomTo = D.field(chosen, ms, place); drawn = -1; },
      back: () => { put(null); lens('eye'); }, next, wheel: () => stop(), shut, done: () => put(null),
      slower: () => { const i = speeds.indexOf(rate); rate = speeds[Math.max(0, (rate > 0 ? speeds.indexOf(0) : i) - 1)]; live = false; }, faster: () => { rate = speeds[Math.min(speeds.length - 1, speeds.indexOf(rate < 0 ? 0 : rate) + 1)]; if (rate !== 1) live = false; },
      pause: () => { rate = rate ? 0 : ecl ? 60 : 1; live = false; }, tonight: () => { tonight(); look(); }, 'day-': () => shift(-1), 'day+': () => shift(1), 'month-': () => shift(0, -1), 'month+': () => shift(0, 1),
      nextecl: () => jump(K.nextEclipse(live ? wall() : ms + DAY, place), null, place),
    };
    const GO = {
      eyepiece: () => { lens(LENS[(LENS.indexOf(s.zoom) + 1) % LENS.length]); if (s.zoom === 'low' || s.zoom === 'high') faintStars(); }, names: () => { names = !names; drawn = -1; }, follow: () => { s.follow = !s.follow; s.hold = null; }, time: () => showTime(), tours: () => openSheet('tours'), logbook: () => openSheet('log'), leave: () => leave(),
    };
    function leave() { if (tour) stop(true); if (o.leave) o.leave(); else close(); }
    el.addEventListener('click', (e) => {
      const b = e.target.closest('button'); if (!b) return; const d = b.dataset;
      if (d.gaze) GO[d.gaze](); else if (d.do) DO[d.do](); else if (d.ecl) { const x = K.data.eclipses.find((q) => q.id === d.ecl); jump(K.eclipse(x), x, K.places.get(x.place)); } else if (d.tour) start(K.data.tours.find((t) => t.id === d.tour)); else if (d.find) find(K.targets.get(d.find));
      drawn = -1;
    });
    let held = null;
    N.tilt.addEventListener('pointerdown', (e) => { held = e.pointerId; if (N.tilt.setPointerCapture) N.tilt.setPointerCapture(held); lift(e); e.preventDefault(); });
    N.tilt.addEventListener('pointermove', (e) => { if (e.pointerId === held) lift(e); });
    for (const t of ['pointerup', 'pointercancel']) N.tilt.addEventListener(t, () => { held = null; s.c.tilt = 0; });
    function lift(e) { const r = N.slot.getBoundingClientRect(), k = clamp((r.top + r.height / 2 - e.clientY) / (r.height / 2 || 1), -1, 1); s.going = null; own(); s.c.tilt = Math.abs(k) < 0.08 ? 0 : k; }
    for (const b of el.querySelectorAll('[data-turn]')) {
      b.addEventListener('pointerdown', (e) => { s.going = null; own(); s.c.turn = Number(b.dataset.turn); if (b.setPointerCapture) b.setPointerCapture(e.pointerId); b.classList.add('on'); e.preventDefault(); });
      for (const t of ['pointerup', 'pointercancel']) b.addEventListener(t, () => { s.c.turn = 0; b.classList.remove('on'); }); b.addEventListener('contextmenu', (e) => e.preventDefault());
    }
    const wh = $('.wheel'); let spin = null;
    const angle = (e) => { const r = wh.getBoundingClientRect(); return (Math.atan2(e.clientY - r.top - r.height / 2, e.clientX - r.left - r.width / 2) * 180) / Math.PI; };
    wh.addEventListener('pointerdown', (e) => { spin = angle(e); own(); if (wh.setPointerCapture) wh.setPointerCapture(e.pointerId); e.preventDefault(); });
    wh.addEventListener('pointermove', (e) => { if (spin === null) return; const a = angle(e), d = M.near(a - spin); spin = a; s.nudge(0, d * 0.16 * clamp(s.deg / 46, 0.004, 1.2)); });
    for (const t of ['pointerup', 'pointercancel']) wh.addEventListener(t, () => { spin = null; });

    /* the sky itself: drag it, pinch it, tap it */
    const fingers = new Map(); let moved = 0, gap = 0;
    cv.addEventListener('pointerdown', (e) => { fingers.set(e.pointerId, [e.clientX, e.clientY]); if (cv.setPointerCapture) cv.setPointerCapture(e.pointerId); if (fingers.size === 1) moved = 0; gap = spread(); e.preventDefault(); });
    const spread = () => { const f = [...fingers.values()]; return f.length > 1 ? Math.hypot(f[0][0] - f[1][0], f[0][1] - f[1][1]) : 0; };
    cv.addEventListener('pointermove', (e) => {
      const f = fingers.get(e.pointerId); if (!f) return; const dx = e.clientX - f[0], dy = e.clientY - f[1]; f[0] = e.clientX; f[1] = e.clientY; moved += Math.hypot(dx, dy);
      if (fingers.size > 1) { const n = spread(); if (gap && n) zoomBy(gap / n); gap = n; moved = 99; return; }
      if (moved < 7 || !last) return; const p = last.view.perDeg; own(); s.nudge(dy / p, -dx / p / Math.max(0.2, Math.cos((s.alt * Math.PI) / 180))); drawn = -1;
    });
    for (const t of ['pointerup', 'pointercancel']) cv.addEventListener(t, (e) => { const f = fingers.get(e.pointerId); fingers.delete(e.pointerId); gap = 0; if (t === 'pointerup' && f && moved < 7 && !fingers.size) tap(e.clientX, e.clientY); });
    cv.addEventListener('wheel', (e) => { zoomBy(Math.exp(clamp(e.deltaY, -120, 120) * 0.0022)); e.preventDefault(); }, { passive: false });
    function zoomBy(k) { s.zoomTo = clamp((s.zoomTo || s.deg) * k, 0.006, 110); s.deg = clamp(s.deg * k, 0.006, 110); s.zoom = nearest(s.zoomTo); if (s.zoomTo < 12) faintStars(); drawn = -1; }
    function tap(x, y) {
      if (!last) return; const h = D.pick(last.hits, x, y); if (!h) return;
      if (h.sun && !h.target) { say(W.sun); return; }
      const t = h.target || (h.con ? conT(h.con) : h.star ? starT(h.star) : null); if (!t) return; if (tour) stop(true);
      visit(t); if (t.text) showCard(t); else if (panel === 'card') put(null); faintStars();
    }
    let asked = false;
    /** The stars only a telescope shows are a file of their own, fetched the first time an eyepiece needs them. */
    function faintStars() { if (asked || D.faint) return; asked = true; if (global.SkyFaint) { D.addFaint(global.SkyFaint); return; } if (!o.faint) return; const c = document.createElement('script'); c.src = o.faint; c.onload = () => { if (global.SkyFaint) D.addFaint(global.SkyFaint); drawn = -1; }; document.head.appendChild(c); }

    const KEYS = { z: 'eyepiece', n: 'names', f: 'follow', t: 'time', o: 'tours', l: 'logbook' }, HOLD = { w: ['tilt', 1], arrowup: ['tilt', 1], s: ['tilt', -1], arrowdown: ['tilt', -1], a: ['turn', -1], arrowleft: ['turn', -1], d: ['turn', 1], arrowright: ['turn', 1] };
    /** A key pressed or let go: true when it was the telescope's. While you are at it, every plain key is. */
    function key(e, down) {
      const k = e.key.toLowerCase();
      if (HOLD[k]) { const [c, v] = HOLD[k]; if (down) { if (!e.repeat) { s.going = null; own(); } s.c[c] = v; } else if (s.c[c] === v) s.c[c] = 0; return true; }
      if (!down) return false;
      if (k === 'escape' || k === 'e') { if (!sheet.hidden) shut(); else if (tour) stop(); else if (panel) { DO.back(); } else leave(); return true; }
      if (k === '+' || k === '=') zoomBy(0.8); else if (k === '-') zoomBy(1.25); else if ((k === 'enter' || k === ' ') && tour) next(); else if (KEYS[k] && !e.repeat) { if (!sheet.hidden) shut(); GO[KEYS[k]](); }
      drawn = -1; return k.length === 1 || k === 'enter';
    }

    /* ---- every frame */
    let W0 = 0, H0 = 0, dpr = 1, slow = 0;
    function size() { const w = el.clientWidth || global.innerWidth, h = el.clientHeight || global.innerHeight, d = Math.min(global.devicePixelRatio || 1, slow > 40 ? 1.25 : 2); if (w === W0 && h === H0 && d === dpr) return; W0 = w; H0 = h; dpr = d; cv.width = Math.round(w * d); cv.height = Math.round(h * d); drawn = -1; }
    /** Where the middle of the view sits: between the strip and whatever is at the foot, or beside a card on a phone on its side. */
    function room() {
      const a = strip.getBoundingClientRect(), f = (panel ? low : $('.cab-mid')).getBoundingClientRect(), top = (a.bottom || 90) + 4, side = panel && H0 <= 480, x1 = side ? (f.left || W0 * 0.54) - 6 : W0, y1 = side ? H0 : (f.top || H0 - 230) - 4, y0 = side && a.right > x1 ? 8 : top;
      const foot = `${Math.round(H0 - y1)}px`; if (el.style.getPropertyValue('--foot') !== foot) el.style.setProperty('--foot', foot);
      return { cx: x1 / 2, cy: (y0 + y1) / 2, r: Math.max(60, Math.min(x1 / 2 - 16, (y1 - y0) / 2 - 16)) };
    }
    function frame(dt) {
      clock += dt; const e = effective(); if (e === 1 && live && o.now === undefined) ms += dt * 1000; else ms += dt * 1000 * e; size();
      const F = K.frame(ms, place); if (centred && chosen && chosen.body && s.follow && !s.going && !s.c.tilt && !s.c.turn) s.hold = K.whereOf(chosen, ms, place);
      const moves = s.step(dt, F); if (s.c.tilt || s.c.turn) centred = false;
      if (!sheet.hidden) return;
      if (!moves && Math.abs(e) <= 1 && drawn >= 0 && clock - drawn < (s.deg > 12 ? 0.1 : 0.5)) { words(); return; }
      if (!bodies || bodiesAt[1] !== place || Math.abs(ms - bodiesAt[0]) > 1500) { bodies = K.wanderers(ms, place); bodiesAt = [ms, place]; }
      /* what the ring is on, when you have not picked a thing: the picture in the stars there */
      if (chosen && !s.going && !centred) { const h = altAz(chosen); if (h && M.apart(M.fromAltAz(h.alt, h.az), M.fromAltAz(s.alt, s.az)) > Math.max(1, Math.min(18, s.deg * 0.5))) chosen = null; }
      let T = chosen; if (!T && s.deg > 12) { const c = K.conAt(M.back(F, M.fromAltAz(s.alt, s.az))); if (c) T = conT(c); } ring = T;
      const r = room(), t0 = performance.now(), round = s.deg < 12 && !(ecl && ecl.e.kind === 'sun') ? { x: r.cx, y: r.cy, r: r.r } : null;
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      last = D.paint(g, { W: W0, H: H0, cx: r.cx, cy: r.cy, scope: s, M: F, ms, place, names, chosen: T, draw: tour ? tour.steps[tour.i].draw : null, round, bodies, t: clock, sharp: dpr });
      const took = performance.now() - t0; slow = clamp(slow + (took > 24 ? 2 : -0.2), 0, 60); el.classList.toggle('round', !!round); drawn = clock; words(); dials(); drawTime();
    }
    let ring = null;
    function words() {
      const c = K.clock(ms, place), t = ring, date = fill(W.when, c);
      if (panel === 'time' || (ecl && !tour)) { const v = last && last.cover, sun = ecl && ecl.e.kind === 'sun'; text(N.name, date); text(N.when, place.name); text(N.say, clock < until ? told : ecl ? (sun && v && v.share > 0 && !v.total && ms > ecl.e.from ? `${fill(W.time.covered, { n: Math.floor(v.share * 100) })}. ` : '') + (ecl.x ? ecl.x.say : '') : t ? t.name : ''); }
      else { text(N.name, t ? t.name : W.ring); text(N.when, s.deg < 12 ? fill(W.lens, { name: W.eyepieces[extra || s.zoom] }) : live ? `${W.tonight}, ${place.name}` : `${place.name}, ${c.day}, ${c.time}`); text(N.say, clock < until ? told : t ? lineOf(t) : W.empty); }
      const sunny = !!(last && last.cover.share > 0 && last.hits.some((h) => h.sun)); text(N.safe, sunny ? W.time.safe : ''); text(N.glow, sunny && last.cover.total ? W.time.corona : '');
    }
    function dials() {
      set(N.needle, 'transform', `rotate(${s.az.toFixed(1)} 50 50)`); set(N.slit, 'transform', `rotate(${s.dome.toFixed(1)} 50 50)`); set(N.lift, 'transform', `rotate(${(-s.alt).toFixed(1)} 50 50)`); text(N.deg, `${Math.round(s.alt)}°`); set(N.tilt, 'aria-valuenow', String(Math.round(s.alt)));
      N.grip.style.setProperty('--pull', s.c.tilt.toFixed(3)); set(N.wheel, 'transform', `rotate(${(((s.az * 5) / clamp(s.deg / 46, 0.1, 1.2)) % 360).toFixed(1)} 50 50)`);
      text(N.lens, W.eyepieces[s.zoom]); B.names.classList.toggle('on', names); B.follow.classList.toggle('on', s.follow);
    }
    /** Point at the best picture in the stars that is up now, to open on. */
    function look() { const best = first(K, ms, place); if (best) visit(best, 'eye'); }

    let tick = null, was = 0;
    function run(t) { const dt = was ? clamp((t - was) / 1000, 0, 0.1) : 0; was = t; frame(dt); tick = requestAnimationFrame(run); }
    function close() { if (tick) cancelAnimationFrame(tick); tick = null; removeEventListener('resize', onSize); el.remove(); document.body.classList.remove('gazing'); }
    const onSize = () => { drawn = -1; }; addEventListener('resize', onSize);
    /* `from`: where the telescope in the room stands (docs/js/observatory.js), so your eye goes to what it is already on */
    if (o.from) { s.alt = o.from.alt; s.az = s.dome = M.turn(o.from.az); const t = K.targets.get(o.from.target); if (t && (altAz(t) || { alt: 0 }).alt > 5) visit(t, 'eye'); }
    else { look(); if (s.going) { const h = s.going.at(K.frame(ms, place)), q = M.toAltAz(h); s.az = M.turn(q.az - 24); s.dome = s.az; s.alt = Math.max(12, q.alt - 12); } }
    if (!o.still) tick = requestAnimationFrame(run);
    return { el, key, frame, close, leave, visit, tap, jump: (id) => { const x = K.data.eclipses.find((q) => q.id === id); jump(K.eclipse(x), x, K.places.get(x.place)); }, start: (id) => start(K.data.tours.find((t) => t.id === id)), next, show: (k) => (k === 'time' ? showTime() : openSheet(k)), shut, card: (id) => { const t = K.targets.get(id); visit(t); showCard(t); }, find: (id) => find(K.targets.get(id)), lens, log: (id) => log(K.targets.get(id), true), draw: () => {},
      state: () => ({ ms, place: place.id, alt: s.alt, az: s.az, dome: s.dome, deg: s.deg, zoom: s.zoom, follow: s.follow, going: !!s.going, chosen: chosen && (chosen.id || chosen.name), ring: ring && ring.name, panel, sheet: el.dataset.sheet || null, tour: tour && { id: tour.def.id, i: tour.i, n: tour.steps.length }, found: count(), rate: effective(), live, eclipse: ecl && ecl.e.kind, cover: last && last.cover.share, light: last && last.light }) };
  }

  global.Stargaze = { create, plan, upNow, first, KEY };
})(typeof window !== 'undefined' ? window : globalThis);
