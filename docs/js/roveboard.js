/*
 * roveboard.js - the controls on screen while you drive the pump cart, the dog sled, the paddle steamer or the galley.
 *
 * Boats: a lever under each thumb, one for each side, up for ahead and down for astern, with the buttons between. The pump
 * cart: one big round button and a bar that shows when to push. The sled: the four calls and the brake. It sets the same few
 * numbers docs/js/rove.js reads and draws what the trip says; it decides nothing. The words are data/tutorial.json
 * wayfinding.rove, the look docs/world/looks.css .cab and .rove.
 */
(function (global) {
  'use strict';
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const ACTS = { pump: ['bell'], sled: [], paddles: ['stoke', 'whistle'], oars: ['slower', 'faster'] };
  const KEYS = {
    pump: { ' ': 'push', w: 'push', arrowup: 'push', q: 'bell', s: '!brake', arrowdown: '!brake', b: '!brake' },
    sled: { w: 'hike', arrowup: 'hike', a: 'haw', arrowleft: 'haw', d: 'gee', arrowright: 'gee', s: 'whoa', arrowdown: 'whoa', ' ': '!brake', b: '!brake' },
    paddles: { c: 'stoke', q: 'whistle' }, oars: { e: 'faster', q: 'slower' },
  };
  const SIDES = { w: ['left', 1], s: ['left', -1], arrowup: ['right', 1], arrowdown: ['right', -1] };
  const KEYCAP = { push: 'Space', bell: 'Q', hike: 'W', haw: 'A', gee: 'D', whoa: 'S', stoke: 'C', whistle: 'Q', faster: 'E', slower: 'Q', view: 'V', crew: 'G' };

  /** `o`: drive (Rove.stage's), words (wayfinding.rove), to (the far end's name), still (true: no clock of its own). */
  function create(o) {
    const d = o.drive, r = d.run, c = r.c, W = o.words, kind = r.kind, K = r.K, k = W.kinds[kind], boat = kind === 'paddles' || kind === 'oars', el = document.createElement('div');
    el.className = `cab rove rove-${kind}`; el.id = 'cab';
    const cap = (id) => (KEYCAP[id] ? `<kbd>${KEYCAP[id]}</kbd>` : ''), btn = (id, w, cls = '') => `<button type="button" class="${cls}" data-rove="${id}" title="${esc(w.hint)}"><b>${esc(w.name)}</b>${cap(id)}</button>`;
    const lever = (id, keys) => `<div class="cab-lever rove-side rove-${id}" data-hud-furniture data-lever="${id}" role="slider" aria-label="${esc(k.act[id].name)}" aria-valuemin="-100" aria-valuemax="100" title="${esc(k.act[id].hint)}"><i class="slot"><i class="fill"></i><i class="notch"></i><i class="grip"></i></i><b>${esc(k.act[id].name)}</b><kbd>${keys}</kbd></div>`;
    const both = btn('view', W.buttons.view) + btn('crew', W.buttons.crew), acts = ACTS[kind].map((id) => btn(id, k.act[id])).join('');
    const gauge = kind === 'paddles' ? `<div class="rove-gauge steam"><b>${esc(k.steam)}</b><i><i></i></i></div>` : kind === 'oars' ? `<div class="rove-gauge drum"><b>${esc(k.drum)}</b><i>${K.drums.map(() => '<u></u>').join('')}</i></div>` : '';
    el.innerHTML = `
      <div class="cab-way" data-hud-furniture><div class="cab-line"><i class="run"></i><i class="train"></i></div><p><b class="far"></b><span class="speed"></span></p><p class="say" aria-live="polite"></p></div>
      ${boat ? `${lever('left', 'W S')}<div class="cab-mid" data-hud-furniture>${gauge}<div class="cab-buttons">${acts}${both}</div></div>${lever('right', '↑ ↓')}` : ''}
      ${kind === 'pump' ? `<div class="rove-pad" data-hud-furniture><div class="rove-beat"><i class="green"></i><i class="now"></i></div><div class="cab-buttons rove-small">${acts}${both}</div><button type="button" class="rove-big" data-rove="push" title="${esc(k.act.push.hint)}"><b>${esc(k.act.push.name)}</b></button><button type="button" class="rove-hold" data-rove="brake" title="${esc(k.act.brake.hint)}"><b>${esc(k.act.brake.name)}</b></button></div>` : ''}
      ${kind === 'sled' ? `<div class="rove-pad" data-hud-furniture><div class="cab-buttons rove-small">${both}</div><div class="cab-buttons rove-calls">${btn('haw', k.act.haw)}${btn('hike', k.act.hike, 'go')}${btn('gee', k.act.gee)}${btn('whoa', k.act.whoa)}<button type="button" class="rove-hold" data-rove="brake" title="${esc(k.act.brake.hint)}"><b>${esc(k.act.brake.name)}</b></button></div></div>` : ''}`;
    document.body.appendChild(el);
    const $ = (s) => el.querySelector(s), B = Object.fromEntries([...el.querySelectorAll('[data-rove]')].map((b) => [b.dataset.rove, b]));
    const own = () => { if (r.crew === 'crew') d.setCrew('me'); };      // a hand on a control is you taking over
    const flash = (id) => { const b = B[id]; if (!b) return; b.classList.remove('hit'); void b.offsetWidth; b.classList.add('hit'); };
    function act(id) {
      if (id === 'view') d.setView(); else if (id === 'crew') d.setCrew();
      else { if (id !== 'bell' && id !== 'whistle') own(); r[id](); flash(id); if (id === 'push') { const g = $('.rove-beat'); g.dataset.mark = r.s.mark || ''; } }
      draw();
    }
    const brake = (on) => { if (on) own(); if (!r.arrived) c.brake = on ? 1 : 0; draw(); };

    /* a lever goes where your finger is: the middle is stopped, and it stays where you leave it */
    const levers = [...el.querySelectorAll('[data-lever]')].map((l) => ({ id: l.dataset.lever, el: l, slot: l.querySelector('.slot') }));
    const snap = (v) => (kind === 'oars' ? Math.round(v) : Math.abs(v) < 0.12 ? 0 : Math.abs(v) > 0.94 ? Math.sign(v) : v);
    for (const l of levers) {
      let held = null; const pull = (y) => { const q = l.slot.getBoundingClientRect(); if (!r.arrived) c[l.id] = clamp(snap(clamp(((q.bottom - y) / (q.height || 1)) * 2 - 1, -1, 1)), -1, 1); draw(); };
      l.el.addEventListener('pointerdown', (e) => { held = e.pointerId; if (l.el.setPointerCapture) l.el.setPointerCapture(held); own(); pull(e.clientY); e.preventDefault(); });
      l.el.addEventListener('pointermove', (e) => { if (e.pointerId === held) pull(e.clientY); });
      for (const t of ['pointerup', 'pointercancel']) l.el.addEventListener(t, () => { held = null; });
    }
    for (const [id, b] of Object.entries(B)) {
      b.addEventListener('contextmenu', (e) => e.preventDefault());
      if (id === 'brake') {
        b.addEventListener('pointerdown', (e) => { if (b.setPointerCapture) b.setPointerCapture(e.pointerId); brake(true); e.preventDefault(); });
        for (const t of ['pointerup', 'pointercancel']) b.addEventListener(t, () => brake(false));
      } else if (id === 'view' || id === 'crew') b.addEventListener('click', () => act(id));
      else {
        /* the moment you touch it, not when you let go: a pump out of time by a finger's lift is no fun */
        b.addEventListener('pointerdown', (e) => { act(id); e.preventDefault(); }); b.addEventListener('click', (e) => { if (!e.detail) act(id); });
      }
    }
    /** A key pressed or let go: true when it was the board's. */
    function key(e, down) {
      const q = e.key.toLowerCase(), does = q === 'v' ? 'view' : q === 'g' ? 'crew' : KEYS[kind][q];
      if (boat && SIDES[q]) { if (down) { own(); const [id, by] = SIDES[q]; if (!r.arrived && !(kind === 'oars' && e.repeat)) c[id] = clamp(Math.round((c[id] + by * (kind === 'oars' ? 1 : 0.2)) * 10) / 10, -1, 1); draw(); } return true; }
      if (!does) return false;
      if (does === '!brake') { if (!e.repeat) brake(down); return true; }
      if (down && !e.repeat) act(does); return true;
    }

    const set = (n, p, v) => { if (n && n.style[p] !== v) n.style[p] = v; }, text = (n, v) => { if (n && n.textContent !== v) n.textContent = v; };
    const N = { run: $('.run'), train: $('.train'), far: $('.far'), speed: $('.speed'), say: $('.say'), beat: $('.rove-beat .now'), green: $('.rove-beat .green'), steam: $('.steam i i'), drum: [...el.querySelectorAll('.drum u')] };
    if (N.green) { set(N.green, 'left', `${(0.5 - K.window) * 100}%`); set(N.green, 'width', `${K.window * 200}%`); }
    function draw() {
      const at = clamp((100 * r.u) / r.o.span, 0, 100), room = r.togo(), m = Math.abs(room), id = global.Rove.advice(r);
      set(N.run, 'width', `${at.toFixed(1)}%`); set(N.train, 'left', `${at.toFixed(1)}%`);
      text(N.far, (room < -0.5 ? W.past : W.toGo).replace('{m}', m < 20 ? m.toFixed(1) : String(Math.round(m / 5) * 5)).replace('{to}', o.to));
      text(N.speed, (kind === 'sled' ? `${k.paces[r.s.pace]}, ` : '') + W.speed.replace('{n}', String(Math.round(Math.abs(r.v) * 3.6)))); text(N.say, k.say[id] || W.say[id] || ''); el.dataset.say = id;
      for (const l of levers) { l.el.style.setProperty('--at', ((c[l.id] + 1) / 2).toFixed(3)); l.el.classList.toggle('back', c[l.id] < 0); l.el.setAttribute('aria-valuenow', String(Math.round(100 * c[l.id]))); if (k.notches) l.el.setAttribute('aria-valuetext', k.notches[Math.round(c[l.id]) + 1]); }
      if (N.beat) { set(N.beat, 'left', `${((r.v < K.startMps ? 0.5 : r.s.q) * 100).toFixed(1)}%`); const g = N.beat.parentNode; g.classList.toggle('still', r.v < K.startMps); if (r.s.q < 0.2) g.dataset.mark = ''; B.push.classList.toggle('now', !r.arrived && r.crew === 'me' && !r.s.pushed && (r.v < K.startMps ? room > 3 : Math.abs(r.s.q - 0.5) < K.window * 0.6)); }
      if (N.steam) { set(N.steam, 'width', `${(100 * r.s.steam).toFixed(0)}%`); $('.steam').classList.toggle('low', r.s.steam < 0.35); B.stoke.classList.toggle('now', r.s.steam < 0.35); }
      N.drum.forEach((u, i) => u.classList.toggle('on', i <= c.drum));
      if (B.brake) B.brake.classList.toggle('on', c.brake > 0 && r.left);
      B.crew.classList.toggle('on', r.crew !== 'me'); text(B.crew.firstChild, r.crew === 'me' ? W.buttons.crew.name : W.buttons.crew.nameOn); B.view.classList.toggle('on', d.view === 'outside');
    }
    draw();
    const clock = o.still ? null : setInterval(draw, 40);
    return { el, key, draw, say() {}, close() { if (clock) clearInterval(clock); el.remove(); } };
  }
  global.RoveBoard = { create };
})(typeof window !== 'undefined' ? window : globalThis);
