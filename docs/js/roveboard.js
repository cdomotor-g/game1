/*
 * roveboard.js - the controls on screen while you drive the pump cart, the dog sled, the paddle steamer, the galley, a
 * sailing ship or a submarine.
 *
 * Boats: a lever under each thumb, one for each side, up for ahead and down for astern, with the buttons between. The pump
 * rowed submarine has the galley's levers and a button to go down and one to come up; the steam one an engine lever, a depth
 * lever and the wheel. A sailing ship has a lever for how much sail, the wheel, and a lever that swings the sails: the wind
 * draws a green band on it, and they pull hardest inside the band. Both submarines have a gauge that shows how deep they lie and how deep the water is. The pump
 * cart: one big round button and a bar that shows when to push. The sled: the four calls and the brake. It sets the same few
 * numbers docs/js/rove.js reads and draws what the trip says; it decides nothing. The words are data/tutorial.json
 * wayfinding.rove, the look docs/world/looks.css .cab and .rove.
 */
(function (global) {
  'use strict';
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const ACTS = { pump: ['bell'], sled: [], paddles: ['stoke', 'whistle'], oars: ['slower', 'faster'], sculls: ['rise', 'dive'], screw: ['whistle'], sail: ['bell'] };
  const KEYS = {
    pump: { ' ': 'push', w: 'push', arrowup: 'push', q: 'bell', s: '!brake', arrowdown: '!brake', b: '!brake' },
    sled: { w: 'hike', arrowup: 'hike', a: 'haw', arrowleft: 'haw', d: 'gee', arrowright: 'gee', s: 'whoa', arrowdown: 'whoa', ' ': '!brake', b: '!brake' },
    paddles: { c: 'stoke', q: 'whistle' }, oars: { e: 'faster', q: 'slower' }, sculls: { e: 'dive', q: 'rise' },
    screw: { q: 'whistle', a: '!port', arrowleft: '!port', d: '!starboard', arrowright: '!starboard' }, sail: { q: 'bell', a: '!port', arrowleft: '!port', d: '!starboard', arrowright: '!starboard' },
  };
  const SIDES = { w: ['left', 1], s: ['left', -1], arrowup: ['right', 1], arrowdown: ['right', -1] }, ENGINE = { w: ['engine', 1], s: ['engine', -1], arrowup: ['deep', -1], arrowdown: ['deep', 1] }, RIG = { w: ['cloth', 1], s: ['cloth', -1], arrowup: ['trim', 1], arrowdown: ['trim', -1] };
  /* the controls you hold: which number each sets, and what it is with your finger on it */
  const HOLD = { brake: ['brake', 1], port: ['wheel', -1], starboard: ['wheel', 1] };
  const KEYCAP = { push: 'Space', bell: 'Q', hike: 'W', haw: 'A', gee: 'D', whoa: 'S', stoke: 'C', whistle: 'Q', faster: 'E', slower: 'Q', dive: 'E', rise: 'Q', port: 'A', starboard: 'D', view: 'V', crew: 'G' };

  /** `o`: drive (Rove.stage's), words (wayfinding.rove), to (the far end's name), still (true: no clock of its own). */
  function create(o) {
    const d = o.drive, r = d.run, c = r.c, W = o.words, kind = r.kind, K = r.K, k = W.kinds[kind], boat = global.Rove.wet(kind), D = K.dive, notched = !!k.notches, wheeled = kind === 'screw' || kind === 'sail', two = kind === 'screw' ? ENGINE : kind === 'sail' ? RIG : SIDES, el = document.createElement('div');
    el.className = `cab rove rove-${kind}`; el.id = 'cab';
    const cap = (id) => (KEYCAP[id] ? `<kbd>${KEYCAP[id]}</kbd>` : ''), btn = (id, w, cls = '') => `<button type="button" class="${cls}" data-rove="${id}" title="${esc(w.hint)}"><b>${esc(w.name)}</b>${cap(id)}</button>`;
    const lever = (id, keys) => `<div class="cab-lever rove-side rove-${id}" data-hud-furniture data-lever="${id}" role="slider" aria-label="${esc(k.act[id].name)}" aria-valuemin="-100" aria-valuemax="100" title="${esc(k.act[id].hint)}"><i class="slot">${id === 'trim' ? '<i class="best"></i>' : ''}<i class="fill"></i><i class="notch"></i><i class="grip"></i></i><b>${esc(k.act[id].name)}</b><kbd>${keys}</kbd></div>`;
    const both = btn('view', W.buttons.view) + btn('crew', W.buttons.crew), acts = ACTS[kind].map((id) => btn(id, k.act[id])).join('');
    const steamed = kind === 'paddles' || kind === 'screw', depth = D ? `<div class="rove-gauge depth"><b>${esc(k.depth)}</b><i><i></i><u></u></i></div>` : '';
    const gauge = depth + (steamed ? `<div class="rove-gauge steam"><b>${esc(k.steam)}</b><i><i></i></i></div>` : kind === 'sail' ? `<div class="rove-gauge wind"><b>${esc(k.wind)}</b><i><i></i></i></div>` : kind === 'oars' ? `<div class="rove-gauge drum"><b>${esc(k.drum)}</b><i>${K.drums.map(() => '<u></u>').join('')}</i></div>` : '');
    const hold = (id) => `<button type="button" class="rove-hold" data-rove="${id}" title="${esc(k.act[id].hint)}"><b>${esc(k.act[id].name)}</b>${cap(id)}</button>`, wheel = wheeled ? `<div class="cab-buttons rove-wheel">${hold('port')}${hold('starboard')}</div>` : '';
    el.innerHTML = `
      <div class="cab-way" data-hud-furniture><div class="cab-line"><i class="run"></i><i class="train"></i></div><p><b class="far"></b><span class="speed"></span></p><p class="say" aria-live="polite"></p></div>
      ${boat ? `${lever(two.w[0], 'W S')}<div class="cab-mid" data-hud-furniture>${gauge}${wheel}<div class="cab-buttons">${acts}${both}</div></div>${lever(two.arrowup[0], '↑ ↓')}` : ''}
      ${kind === 'pump' ? `<div class="rove-pad" data-hud-furniture><div class="rove-beat"><i class="green"></i><i class="now"></i></div><div class="cab-buttons rove-small">${acts}${both}</div><button type="button" class="rove-big" data-rove="push" title="${esc(k.act.push.hint)}"><b>${esc(k.act.push.name)}</b></button><button type="button" class="rove-hold" data-rove="brake" title="${esc(k.act.brake.hint)}"><b>${esc(k.act.brake.name)}</b></button></div>` : ''}
      ${kind === 'sled' ? `<div class="rove-pad" data-hud-furniture><div class="cab-buttons rove-small">${both}</div><div class="cab-buttons rove-calls">${btn('haw', k.act.haw)}${btn('hike', k.act.hike, 'go')}${btn('gee', k.act.gee)}${btn('whoa', k.act.whoa)}<button type="button" class="rove-hold" data-rove="brake" title="${esc(k.act.brake.hint)}"><b>${esc(k.act.brake.name)}</b></button></div></div>` : ''}`;
    if (D) { const g = document.createElement('div'); g.className = 'rove-port'; g.setAttribute('aria-hidden', 'true'); el.prepend(g); }      // the glass you look through with the hatch shut
    document.body.appendChild(el);
    const $ = (s) => el.querySelector(s), B = Object.fromEntries([...el.querySelectorAll('[data-rove]')].map((b) => [b.dataset.rove, b]));
    const own = () => { if (r.crew === 'crew') d.setCrew('me'); };      // a hand on a control is you taking over
    const flash = (id) => { const b = B[id]; if (!b) return; b.classList.remove('hit'); void b.offsetWidth; b.classList.add('hit'); };
    function act(id) {
      if (id === 'view') d.setView(); else if (id === 'crew') d.setCrew();
      else { if (id !== 'bell' && id !== 'whistle') own(); r[id](); flash(id); if (id === 'push') { const g = $('.rove-beat'); g.dataset.mark = r.s.mark || ''; } }
      draw();
    }
    const press = (id, on) => { const [what, v] = HOLD[id]; if (on) own(); if (!r.arrived) { if (on) c[what] = v; else if (c[what] === v) c[what] = 0; } draw(); };

    /* a lever goes where your finger is: the middle is stopped, and it stays where you leave it */
    const levers = [...el.querySelectorAll('[data-lever]')].map((l) => ({ id: l.dataset.lever, el: l, slot: l.querySelector('.slot') }));
    const snap = (v) => (notched ? Math.round(v) : Math.abs(v) < 0.12 ? 0 : Math.abs(v) > 0.94 ? Math.sign(v) : v);
    for (const l of levers) {
      let held = null; const pull = (y) => { const q = l.slot.getBoundingClientRect(); const h = clamp((q.bottom - y) / (q.height || 1), 0, 1); if (!r.arrived) c[l.id] = l.id === 'deep' ? clamp(1 - h < 0.06 ? 0 : 1 - h > 0.95 ? 1 : 1 - h, 0, 1) : l.id === 'trim' ? clamp(h * 2 - 1, -1, 1) : clamp(snap(h * 2 - 1), -1, 1); draw(); };
      l.el.addEventListener('pointerdown', (e) => { held = e.pointerId; if (l.el.setPointerCapture) l.el.setPointerCapture(held); own(); pull(e.clientY); e.preventDefault(); });
      l.el.addEventListener('pointermove', (e) => { if (e.pointerId === held) pull(e.clientY); });
      for (const t of ['pointerup', 'pointercancel']) l.el.addEventListener(t, () => { held = null; });
    }
    for (const [id, b] of Object.entries(B)) {
      b.addEventListener('contextmenu', (e) => e.preventDefault());
      if (HOLD[id]) {
        b.addEventListener('pointerdown', (e) => { if (b.setPointerCapture) b.setPointerCapture(e.pointerId); press(id, true); e.preventDefault(); });
        for (const t of ['pointerup', 'pointercancel']) b.addEventListener(t, () => press(id, false));
      } else if (id === 'view' || id === 'crew') b.addEventListener('click', () => act(id));
      else {
        /* the moment you touch it, not when you let go: a pump out of time by a finger's lift is no fun */
        b.addEventListener('pointerdown', (e) => { act(id); e.preventDefault(); }); b.addEventListener('click', (e) => { if (!e.detail) act(id); });
      }
    }
    /** A key pressed or let go: true when it was the board's. */
    function key(e, down) {
      const q = e.key.toLowerCase(), does = q === 'v' ? 'view' : q === 'g' ? 'crew' : KEYS[kind][q];
      if (boat && two[q]) { if (down) { own(); const [id, by] = two[q]; if (!r.arrived && !(notched && e.repeat)) c[id] = clamp(Math.round((c[id] + by * (notched ? 1 : id === 'trim' ? 0.1 : 0.2)) * 10) / 10, id === 'deep' ? 0 : -1, 1); draw(); } return true; }
      if (!does) return false;
      if (does[0] === '!') { if (!e.repeat) press(does.slice(1), down); return true; }
      if (down && !e.repeat) act(does); return true;
    }

    const set = (n, p, v) => { if (n && n.style[p] !== v) n.style[p] = v; }, text = (n, v) => { if (n && n.textContent !== v) n.textContent = v; };
    const N = { run: $('.run'), train: $('.train'), far: $('.far'), speed: $('.speed'), say: $('.say'), beat: $('.rove-beat .now'), green: $('.rove-beat .green'), steam: $('.steam i i'), wind: $('.wind i i'), best: $('.rove-trim'), deep: $('.depth i i'), bed: $('.depth i u'), drum: [...el.querySelectorAll('.drum u')] };
    if (N.green) { set(N.green, 'left', `${(0.5 - K.window) * 100}%`); set(N.green, 'width', `${K.window * 200}%`); }
    function draw() {
      const at = clamp((100 * r.u) / r.o.span, 0, 100), room = r.togo(), m = Math.abs(room), id = global.Rove.advice(r);
      set(N.run, 'width', `${at.toFixed(1)}%`); set(N.train, 'left', `${at.toFixed(1)}%`);
      text(N.far, (room < -0.5 ? W.past : W.toGo).replace('{m}', m < 20 ? m.toFixed(1) : String(Math.round(m / 5) * 5)).replace('{to}', o.to));
      text(N.speed, (kind === 'sled' ? `${k.paces[r.s.pace]}, ` : '') + W.speed.replace('{n}', String(Math.round(Math.abs(r.v) * 3.6))) + (D && r.deep > 0.3 ? W.down.replace('{m}', r.deep.toFixed(1)) : '')); text(N.say, k.say[id] || W.say[id] || ''); el.dataset.say = id;
      for (const l of levers) { l.el.style.setProperty('--at', (l.id === 'deep' ? 1 - c.deep : (c[l.id] + 1) / 2).toFixed(3)); l.el.classList.toggle('back', c[l.id] < 0); l.el.setAttribute('aria-valuenow', String(Math.round(100 * c[l.id]))); if (notched) l.el.setAttribute('aria-valuetext', k.notches[Math.round(c[l.id]) + 1]); }
      if (N.beat) { set(N.beat, 'left', `${((r.v < K.startMps ? 0.5 : r.s.q) * 100).toFixed(1)}%`); const g = N.beat.parentNode; g.classList.toggle('still', r.v < K.startMps); if (r.s.q < 0.2) g.dataset.mark = ''; B.push.classList.toggle('now', !r.arrived && r.crew === 'me' && !r.s.pushed && (r.v < K.startMps ? room > 3 : Math.abs(r.s.q - 0.5) < K.window * 0.6)); }
      if (N.steam) { set(N.steam, 'width', `${(100 * r.s.steam).toFixed(0)}%`); $('.steam').classList.toggle('low', r.s.steam < 0.35); if (B.stoke) B.stoke.classList.toggle('now', r.s.steam < 0.35); }
      /* where the wind wants the sails, and how well they are drawing */
      if (N.wind) { const f = K.wind; set(N.wind, 'width', `${(100 * r.s.fit).toFixed(0)}%`); N.best.style.setProperty('--best', ((r.s.best + 1) / 2).toFixed(3)); N.best.style.setProperty('--band', (f.free + f.fall * 0.25).toFixed(3)); N.best.classList.toggle('drawing', r.s.fit > 0.75); N.best.classList.toggle('now', id === 'trim'); }
      /* how deep she lies, and where the bottom is, on one scale: the deepest her water goes */
      if (N.deep) { const most = global.Rove.channelOf(r.o.spec, kind).deepM; set(N.deep, 'width', `${clamp((100 * (r.deep + D.keelM)) / most - (100 * D.keelM) / most, 0, 100).toFixed(1)}%`); set(N.bed, 'left', `${clamp((100 * (r.floor() - D.keelM)) / most, 0, 97).toFixed(1)}%`); }
      if (B.dive) { B.dive.classList.toggle('now', id === 'dive'); B.rise.classList.toggle('now', id === 'comeUp' || id === 'air'); }
      el.classList.toggle('under', !!D && !!d.glass && d.glass());
      N.drum.forEach((u, i) => u.classList.toggle('on', i <= c.drum));
      if (B.brake) B.brake.classList.toggle('on', c.brake > 0 && r.left); for (const id of ['port', 'starboard']) if (B[id]) B[id].classList.toggle('on', c.wheel === HOLD[id][1]);
      B.crew.classList.toggle('on', r.crew !== 'me'); text(B.crew.firstChild, r.crew === 'me' ? W.buttons.crew.name : W.buttons.crew.nameOn); B.view.classList.toggle('on', d.view === 'outside');
    }
    draw();
    const clock = o.still ? null : setInterval(draw, 40);
    return { el, key, draw, say() {}, close() { if (clock) clearInterval(clock); el.remove(); } };
  }
  global.RoveBoard = { create };
})(typeof window !== 'undefined' ? window : globalThis);
