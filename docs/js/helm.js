/*
 * helm.js - the controls on screen while you fly your trader's airship.
 *
 * The engine's lever under the left thumb (up drives you on, below the notch it holds you back), the wheel under the right
 * (slide it, and it swings back when you let go), a ladder that says how high you are and which way the wind blows low down,
 * here and high up, a strip along the top that says how far the mast is and which way, and a button for the rest. It sets
 * the same few numbers docs/js/fly.js reads (engine, back, wheel, gas, row) and draws what the ship says; it decides nothing.
 * The words are data/tutorial.json wayfinding.fly; the look is the cab's (docs/world/looks.css .cab) with .helm on top.
 */
(function (global) {
  'use strict';
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a)), DEG = 180 / Math.PI;
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const NOTCH = 0.3;      // how far up its slot the lever stands when the engine is stopped

  /** Which line of advice fits now, most pressing first: a key of wayfinding.fly.say, or null. Pure, so a check can read it. */
  function advice(s, spec) {
    const K = spec.mast, off = Math.abs(wrap(s.mast - s.psi)), low = spec.lift.trailM;
    if (s.arrived) return 'arrived';
    if (s.winch) return 'hauling';
    if (s.moored) return 'start';
    if (s.crew === 'crew') return 'crew';
    if (s.catchable === '') return 'ropeNow';
    if (s.togo < 60) {
      if (s.h - s.cupM > K.overM) return 'comeDown';
      if (s.over > K.mps && s.togo < 40) return 'slowDown';
      if (off > 0.9) return 'turnMast';
      return 'approach';
    }
    if (Math.abs(s.stray) > 0.02) return 'stray';
    if (s.blown) return 'blown';
    if (s.engine < 0.05 && !s.row) return 'engine';
    if (Math.abs(wrap(s.psi)) > 1.3) return 'turnMast';
    if (s.wind.along < -1 && s.h > low + 9) return 'goLow';
    if (s.wind.along < -2.4 && s.along < 2 && s.sweeps && !s.row) return 'rowNow';
    if (s.high.along > 2 && s.h < spec.wind.midM && s.bags > 2) return 'goHigh';
    if (s.togo < 130 && s.h - s.cupM > K.overM * 2) return 'startDown';
    return null;
  }
  /* advice ends */

  /** `o`: fly (Fly.stage's), spec (world.fly), words (wayfinding.fly), to (the town's name), still (true: no clock of its own). */
  function create(o) {
    const d = o.fly, W = o.words, spec = o.spec, r = d.run, c = r.c, el = document.createElement('div'), first = d.state();
    el.className = `cab helm${first.sweeps ? ' helm-sweeps' : ''}`; el.id = 'cab';
    const btn = (id, key, more) => `<button type="button" data-cab="${id}" title="${esc(W.buttons[id].hint)}"${more || ''}><b>${esc(W.buttons[id].name)}</b><kbd>${key}</kbd></button>`;
    const arrow = (id) => `<i class="blow" data-blow="${id}"><svg viewBox="-12 -12 24 24" aria-hidden="true"><path d="M0-10L7 0H2.6V9H-2.6V0H-7Z"/></svg></i>`;
    el.innerHTML = `
      <div class="cab-way" data-hud-furniture><div class="cab-line"><i class="run"></i><i class="mark"></i><i class="train"></i></div><p><b class="far"><svg class="bear" viewBox="-12 -12 24 24" aria-hidden="true"><path d="M0-10L8 9L0 5L-8 9Z"/></svg><span></span></b><span class="speed"></span></p><p class="say" aria-live="polite"></p></div>
      <button type="button" class="helm-rope" data-cab="rope" data-hud-furniture title="${esc(W.buttons.rope.hint)}"><b></b><kbd>F</kbd></button>
      <div class="cab-lever cab-regulator helm-engine" data-hud-furniture data-lever="engine" role="slider" aria-label="${esc(W.levers.engine.name)}" aria-valuemin="-100" aria-valuemax="100" title="${esc(W.levers.engine.hint)}"><i class="slot"><i class="fill"></i><u class="notch"></u><i class="grip"></i></i><b>${esc(W.levers.engine.name)}</b><kbd>W S</kbd></div>
      <div class="helm-ladder" data-hud-furniture title="${esc(W.gauges.height.hint)}"><b>${esc(W.gauges.height.name)}</b><i class="tape"><u class="cup" title="${esc(W.gauges.mast.hint)}"></u><i class="aim"></i><i class="ship"></i>${arrow('high')}${arrow('wind')}${arrow('low')}</i><b class="metres"></b></div>
      <div class="cab-mid" data-hud-furniture><div class="cab-buttons">${btn('bag', 'E')}${btn('gas', 'Q')}${btn('view', 'V')}${btn('crew', 'G')}${first.sweeps ? btn('row', 'R') : ''}</div></div>
      <div class="helm-wheel" data-hud-furniture data-lever="wheel" role="slider" aria-label="${esc(W.levers.wheel.name)}" aria-valuemin="-100" aria-valuemax="100" title="${esc(W.levers.wheel.hint)}">
        <svg viewBox="-50 -50 100 100" aria-hidden="true"><g class="spokes">${[0, 45, 90, 135].map((a) => `<path transform="rotate(${a})" d="M0-47V47"/>`).join('')}<circle r="33"/><circle class="hub" r="9"/><circle class="top" cy="-33" r="4.5"/></g></svg>
        <b>${esc(W.levers.wheel.name)}</b><kbd>A D</kbd></div>`;
    document.body.appendChild(el);
    const $ = (s) => el.querySelector(s), B = Object.fromEntries([...el.querySelectorAll('[data-cab]')].map((b) => [b.dataset.cab, b]));
    const lever = $('.helm-engine'), slot = $('.slot'), wheel = $('.helm-wheel');

    const own = () => { if (r.crew === 'crew') d.setCrew('mate'); };    // a hand on the lever or the wheel is you taking over, the mate still minding the height
    const hands = () => { if (r.crew !== 'me') d.setCrew('me'); };      // and one on the bags or the gas takes the height off the mate
    /** The lever's place, 0 to 1 up its slot, and the engine from it. */
    const at = () => (c.back ? NOTCH * (1 - c.engine) : NOTCH + (1 - NOTCH) * c.engine);
    function put(p) { const x = Math.abs(p - NOTCH) < 0.05 ? 0 : p > NOTCH ? (p - NOTCH) / (1 - NOTCH) : (p - NOTCH) / NOTCH; r.back(x < 0); c.engine = clamp(Math.abs(x) > 0.96 ? 1 : Math.abs(x), 0, 1); }
    let held = null;
    const pull = (y) => { const b = slot.getBoundingClientRect(); put(clamp((b.bottom - y) / (b.height || 1), 0, 1)); };
    lever.addEventListener('pointerdown', (e) => { held = e.pointerId; if (lever.setPointerCapture) lever.setPointerCapture(held); own(); pull(e.clientY); draw(); e.preventDefault(); });
    lever.addEventListener('pointermove', (e) => { if (e.pointerId === held) pull(e.clientY); });
    for (const t of ['pointerup', 'pointercancel']) lever.addEventListener(t, () => { held = null; });
    /* the wheel goes as far as you slide from where you took hold, and swings back when you let go */
    let grip = null, keys = { l: false, r: false };
    wheel.addEventListener('pointerdown', (e) => { grip = { id: e.pointerId, x: e.clientX }; if (wheel.setPointerCapture) wheel.setPointerCapture(e.pointerId); own(); e.preventDefault(); });
    wheel.addEventListener('pointermove', (e) => { if (grip && e.pointerId === grip.id) c.wheel = clamp((e.clientX - grip.x) / 48, -1, 1); });
    for (const t of ['pointerup', 'pointercancel']) wheel.addEventListener(t, () => { if (grip) { grip = null; c.wheel = 0; } });

    const does = { bag: () => { hands(); if (!r.bag()) say(r.moored ? 'start' : 'noBags'); }, view: () => d.setView(), crew: () => d.setCrew(),
      rope: () => { if (r.moored) { own(); r.rope(); return; } const why = r.catchable(); own(); if (!r.rope() && why) say({ far: 'ropeFar', high: 'ropeHigh', fast: 'ropeFast' }[why]); } };
    const holds = { gas: (on) => { if (on) hands(); c.gas = on; }, row: (on) => { if (on) own(); c.row = on; } };
    for (const [id, b] of Object.entries(B)) {
      if (holds[id]) {
        b.addEventListener('pointerdown', (e) => { holds[id](true); if (b.setPointerCapture) b.setPointerCapture(e.pointerId); e.preventDefault(); });
        for (const t of ['pointerup', 'pointercancel']) b.addEventListener(t, () => holds[id](false));
      } else b.addEventListener('click', () => { does[id](); draw(); });
      b.addEventListener('contextmenu', (e) => e.preventDefault());
    }
    const PRESS = { e: 'bag', v: 'view', g: 'crew', f: 'rope' }, HOLD = { q: 'gas', r: 'row' };
    /** A key pressed or let go: true when it was the helm's. */
    function key(e, down) {
      const k = e.key.toLowerCase(), up = k === 'w' || k === 'arrowup';
      if (up || k === 's' || k === 'arrowdown') { if (down) { own(); const x = clamp(Math.round(((c.back ? -c.engine : c.engine) + (up ? 0.1 : -0.1)) * 10) / 10, -1, 1); r.back(x < 0); c.engine = Math.abs(x); draw(); } return true; }
      const side = k === 'a' || k === 'arrowleft' ? 'l' : k === 'd' || k === 'arrowright' ? 'r' : null;
      if (side) { if (down) own(); keys[side] = down; c.wheel = (keys.r ? 1 : 0) - (keys.l ? 1 : 0); return true; }
      if (HOLD[k]) { if (HOLD[k] === 'row' && !B.row) return false; if (!e.repeat) holds[HOLD[k]](down); return true; }
      if (PRESS[k]) { if (down && !e.repeat) { does[PRESS[k]](); draw(); } return true; }
      return false;
    }

    let told = null, until = 0;
    function say(id) { told = id; until = Date.now() + 2500; }
    const set = (n, p, v) => { if (n.style[p] !== v) n.style[p] = v; }, text = (n, v) => { if (n.textContent !== v) n.textContent = v; };
    const N = { run: $('.run'), train: $('.train'), mark: $('.mark'), far: $('.far span'), bear: $('.bear'), speed: $('.speed'), say: $('.say'), ship: $('.ship'), aim: $('.aim'), cup: $('.cup'), metres: $('.metres'), spokes: $('.spokes'), blow: Object.fromEntries([...el.querySelectorAll('.blow')].map((n) => [n.dataset.blow, n])) };
    set(N.mark, 'left', '100%'); set(N.cup, 'bottom', `${(100 * first.cupM / spec.lift.ceilingM).toFixed(1)}%`);
    const up = (h) => `${clamp((100 * h) / spec.lift.ceilingM, 0, 100).toFixed(1)}%`;
    /** An arrow for a wind: which way it pushes as you look ahead, how hard, and whether it helps you on your way. */
    function blow(id, w, h, s) {
      const n = N.blow[id], v = Math.hypot(w.along, w.cross), help = w.along * Math.cos(s.mast) + w.cross * Math.sin(s.mast);
      set(n, 'bottom', up(h)); n.classList.toggle('with', help > 0.3); n.classList.toggle('against', help < -0.3);
      set(n.firstChild, 'transform', `rotate(${(Math.atan2(w.cross, w.along) - s.psi) * DEG}deg) scale(${clamp(0.62 + v * 0.12, 0.62, 1.2).toFixed(2)})`);
    }
    function draw() {
      const s = d.state(), along = clamp((100 * s.hexes) / r.tp.n, 0, 100);
      set(N.run, 'width', `${along.toFixed(1)}%`); set(N.train, 'left', `${along.toFixed(1)}%`);
      text(N.far, (s.togo < 20 ? W.near : W.toGo).replace('{m}', s.togo < 20 ? s.togo.toFixed(0) : String(Math.round(s.togo / 5) * 5)).replace('{to}', o.to));
      set(N.bear, 'transform', `rotate(${(wrap(s.mast - s.psi) * DEG).toFixed(0)}deg)`);
      text(N.speed, W.speed.replace('{n}', String(Math.round(s.over * 3.6))).replace('{wind}', W.winds[s.wind.kind]));
      const k = told && Date.now() < until ? told : advice(s, spec);
      text(N.say, k ? W.say[k] : ''); el.dataset.say = k || '';
      lever.style.setProperty('--at', at().toFixed(3)); lever.classList.toggle('back', c.back && c.engine > 0); lever.setAttribute('aria-valuenow', String(Math.round(100 * (c.back ? -c.engine : c.engine))));
      set(N.spokes, 'transform', `rotate(${(c.wheel * 80).toFixed(0)}deg)`); wheel.setAttribute('aria-valuenow', String(Math.round(100 * c.wheel)));
      set(N.ship, 'bottom', up(s.h)); set(N.aim, 'bottom', up(s.trim)); text(N.metres, W.metres.replace('{n}', String(Math.round(s.h))));
      blow('low', s.low, spec.lift.trailM - 5, s); blow('high', s.high, spec.lift.ceilingM - 4, s); blow('wind', s.wind, clamp(s.h, spec.lift.trailM + 5, spec.lift.ceilingM - 14), s);
      B.gas.classList.toggle('on', c.gas); B.bag.disabled = s.bags <= 0 || s.moored || s.winch || s.arrived; text(B.bag.firstChild, `${W.buttons.bag.name} ${s.bags}`);
      if (B.row) { B.row.classList.toggle('on', c.row && !s.blown); B.row.style.setProperty('--breath', s.breath.toFixed(2)); }
      text(B.view.firstChild, W.views[s.view]); text(B.crew.firstChild, W.crews[s.crew]); B.crew.classList.toggle('on', s.crew !== 'me');
      const ropes = s.moored ? 'castOff' : s.winch || s.arrived ? null : s.togo < spec.mast.reachM * 2.5 ? 'throwIt' : null;
      B.rope.hidden = !ropes; if (ropes) text(B.rope.firstChild, W[ropes]); B.rope.classList.toggle('on', s.moored || s.catchable === '');
    }
    draw();
    const clock = o.still ? null : setInterval(draw, 80);
    return { el, key, draw, say, close() { if (clock) clearInterval(clock); c.gas = false; c.row = false; el.remove(); } };
  }

  global.Helm = { create, advice };
})(typeof window !== 'undefined' ? window : globalThis);
