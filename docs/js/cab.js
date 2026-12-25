/*
 * cab.js - the controls on screen while you drive your trader's train.
 *
 * A regulator (the throttle) under the left thumb, the brake under the right, the gauges between them, a strip along the
 * top that says how far the platform is, and a button for everything else on the footplate. It sets the same few numbers
 * docs/js/drive.js reads (regulator, brake, whistle, back) and draws what the engine says; it decides nothing.
 * The words are data/tutorial.json wayfinding.drive, the look docs/world/looks.css .cab. It carries data-hud-furniture, so
 * the page's floating cards keep off it (docs/js/hud.js).
 */
(function (global) {
  'use strict';
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const SWEEP = 240;      // degrees the pressure needle swings through

  /** Which line of advice fits now, most pressing first: a key of wayfinding.drive.say, or null. Pure, so a check can read it. */
  function advice(s, spec) {
    if (s.arrived) return 'arrived';
    const need = (s.v * s.v) / (2 * spec.move.brake);
    if (s.togo < -spec.platform.roomPastM) return 'back';
    if (s.slipping) return 'slipping';
    if (s.priming) return 'priming';
    if (s.v > 1 && s.togo < need * 1.35 + 6) return s.regulator > 0.05 ? 'shut' : 'braking';
    if (s.plug) return 'plug';
    if (s.water < spec.boiler.lowWater + 0.08 && !s.filling) return 'water';
    if (s.steam < 0.45 && s.fire + s.fed < 0.4) return 'coal';
    if (s.blowing) return 'blowing';
    if (Math.abs(s.v) < 0.05 && s.regulator < 0.05) return s.togo < spec.platform.roomPastM ? null : 'start';
    if (s.regulator > 0.05 && s.brake > 0.2 && Math.abs(s.v) < 0.5) return 'brakeOn';
    return null;
  }

  /** `o`: drive (Drive.stage's), spec (world.drive), words (wayfinding.drive), to (the station's name), still (true: no clock of its own). */
  function create(o) {
    const d = o.drive, W = o.words, spec = o.spec, c = d.run.c, el = document.createElement('div');
    el.className = 'cab'; el.id = 'cab';
    const btn = (id, key) => `<button type="button" data-cab="${id}" title="${esc(W.buttons[id].hint)}"><b>${esc(W.buttons[id].name)}</b><kbd>${key}</kbd></button>`;
    const lever = (id, key) => `<div class="cab-lever cab-${id}" data-hud-furniture data-lever="${id}" role="slider" aria-label="${esc(W.levers[id].name)}" aria-valuemin="0" aria-valuemax="100" title="${esc(W.levers[id].hint)}"><i class="slot"><i class="fill"></i><i class="grip"></i></i><b>${esc(W.levers[id].name)}</b><kbd>${key}</kbd></div>`;
    el.innerHTML = `
      <div class="cab-way" data-hud-furniture><div class="cab-line"><i class="run"></i><i class="mark"></i><i class="train"></i></div><p><b class="far"></b><span class="speed"></span></p><p class="say" aria-live="polite"></p></div>
      ${lever('regulator', 'W S')}
      <div class="cab-mid" data-hud-furniture>
        <div class="cab-dials">
          <div class="cab-dial" title="${esc(W.gauges.steam.hint)}"><i class="red"></i><i class="needle"></i><b>${esc(W.gauges.steam.name)}</b></div>
          <div class="cab-tube cab-water" title="${esc(W.gauges.water.hint)}"><i class="glass"><i></i><u></u></i><b>${esc(W.gauges.water.name)}</b></div>
          <div class="cab-tube cab-fire" title="${esc(W.gauges.fire.hint)}"><i class="glass"><i></i></i><b>${esc(W.gauges.fire.name)}</b></div>
        </div>
        <div class="cab-buttons">${btn('coal', 'C')}${btn('water', 'F')}${btn('whistle', 'Q')}${btn('view', 'V')}${btn('reverse', 'R')}${btn('crew', 'G')}</div>
      </div>
      ${lever('brake', 'A D')}`;
    document.body.appendChild(el);
    const $ = (s) => el.querySelector(s), B = Object.fromEntries([...el.querySelectorAll('[data-cab]')].map((b) => [b.dataset.cab, b]));
    const levers = Object.fromEntries([...el.querySelectorAll('[data-lever]')].map((l) => [l.dataset.lever, { el: l, slot: l.querySelector('.slot') }]));

    /* a lever goes where your finger is, up to open, and stays there when you let go */
    function pull(id, y) { const r = levers[id].slot.getBoundingClientRect(); c[id] = clamp((r.bottom - y) / (r.height || 1), 0, 1); if (c[id] < 0.04) c[id] = 0; if (c[id] > 0.96) c[id] = 1; }
    const own = () => { if (d.run.crew === 'crew') d.setCrew('me'); };      // a hand on a lever is you taking over
    for (const [id, l] of Object.entries(levers)) {
      let held = null;
      l.el.addEventListener('pointerdown', (e) => { held = e.pointerId; if (l.el.setPointerCapture) l.el.setPointerCapture(held); own(); pull(id, e.clientY); e.preventDefault(); });
      l.el.addEventListener('pointermove', (e) => { if (e.pointerId === held) pull(id, e.clientY); });
      for (const t of ['pointerup', 'pointercancel']) l.el.addEventListener(t, () => { held = null; });
    }
    const does = {
      coal: () => d.run.shovel(), water: () => d.run.water(), view: () => d.setView(), crew: () => d.setCrew(),
      reverse: () => { const was = c.back; d.run.reverse(); if (c.back === was) say('stopFirst'); },
      whistle: () => {},
    };
    for (const [id, b] of Object.entries(B)) {
      if (id === 'whistle') {
        b.addEventListener('pointerdown', (e) => { c.whistle = true; if (b.setPointerCapture) b.setPointerCapture(e.pointerId); e.preventDefault(); });
        for (const t of ['pointerup', 'pointercancel']) b.addEventListener(t, () => { c.whistle = false; });
      } else b.addEventListener('click', () => { does[id](); draw(); });
      b.addEventListener('contextmenu', (e) => e.preventDefault());
    }
    const KEYS = { c: 'coal', f: 'water', v: 'view', r: 'reverse', g: 'crew' };
    const STEP = { w: ['regulator', 1], arrowup: ['regulator', 1], s: ['regulator', -1], arrowdown: ['regulator', -1], d: ['brake', 1], arrowright: ['brake', 1], a: ['brake', -1], arrowleft: ['brake', -1] };
    /** A key pressed or let go: true when it was the cab's. */
    function key(e, down) {
      const k = e.key.toLowerCase();
      if (k === 'q') { c.whistle = down; return true; }
      if (STEP[k]) { if (down) { own(); const [id, by] = STEP[k]; c[id] = clamp(Math.round((c[id] + by * 0.1) * 10) / 10, 0, 1); draw(); } return true; }
      if (KEYS[k]) { if (down && !e.repeat) { does[KEYS[k]](); draw(); } return true; }
      return false;
    }

    let told = null, until = 0;
    function say(id) { told = id; until = Date.now() + 2500; }
    const set = (n, p, v) => { if (n.style[p] !== v) n.style[p] = v; }, text = (n, v) => { if (n.textContent !== v) n.textContent = v; };
    const N = { run: $('.run'), train: $('.train'), mark: $('.mark'), far: $('.far'), speed: $('.speed'), say: $('.say'), needle: $('.needle'), dial: $('.cab-dial'), water: $('.cab-water .glass i'), waterBox: $('.cab-water'), fire: $('.cab-fire .glass i'), fireBox: $('.cab-fire') };
    set(N.mark, 'left', `${(100 * d.run.mark) / d.run.X}%`);
    function draw() {
      const s = d.state(), at = clamp((100 * s.x) / d.run.X, 0, 100);
      set(N.run, 'width', `${at.toFixed(1)}%`); set(N.train, 'left', `${at.toFixed(1)}%`);
      const m = Math.abs(s.togo), near = m < 20;
      text(N.far, (s.togo < -0.5 ? W.past : W.toGo).replace('{m}', near ? m.toFixed(1) : String(Math.round(m / 5) * 5)).replace('{to}', o.to));
      text(N.speed, W.speed.replace('{n}', String(Math.round(Math.abs(s.v) * 3.6))));
      const k = told && Date.now() < until ? told : advice(s, spec);
      text(N.say, k ? W.say[k] : ''); el.dataset.say = k || '';
      set(N.needle, 'transform', `rotate(${(-SWEEP / 2 + SWEEP * clamp(s.steam, 0, 1.05)).toFixed(1)}deg)`); N.dial.classList.toggle('low', s.steam < 0.4); N.dial.classList.toggle('blowing', s.blowing);
      set(N.water, 'height', `${(100 * clamp(s.water, 0, 1)).toFixed(0)}%`); N.waterBox.classList.toggle('low', s.water < spec.boiler.lowWater + 0.08); N.waterBox.classList.toggle('filling', s.filling);
      set(N.fire, 'height', `${(100 * clamp(s.fire + s.fed, 0, 1)).toFixed(0)}%`); N.fireBox.classList.toggle('low', s.fire + s.fed < 0.3);
      for (const [id, l] of Object.entries(levers)) { l.el.style.setProperty('--at', c[id].toFixed(3)); l.el.setAttribute('aria-valuenow', String(Math.round(100 * c[id]))); }
      B.whistle.classList.toggle('on', c.whistle); B.water.classList.toggle('on', s.filling); B.reverse.classList.toggle('on', c.back);
      text(B.reverse.firstChild, c.back ? W.backing : W.buttons.reverse.name);
      text(B.crew.firstChild, W.crews[s.crew]); B.crew.classList.toggle('on', s.crew !== 'me');
      text(B.view.firstChild, W.views[s.view]);
      text(B.coal.firstChild, `${W.buttons.coal.name} ${s.coal}`); B.coal.disabled = s.coal <= 0 || s.arrived;
    }
    draw();
    const clock = o.still ? null : setInterval(draw, 80);
    return { el, key, draw, say, close() { if (clock) clearInterval(clock); c.whistle = false; el.remove(); } };
  }

  global.Cab = { create, advice };
})(typeof window !== 'undefined' ? window : globalThis);
