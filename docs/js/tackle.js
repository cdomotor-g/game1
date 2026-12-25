/*
 * tackle.js - the controls on screen while you are out in your town's fishing boat.
 *
 * The walking ring sails her (docs/js/fishing.js reads it and the walking keys), so there is one thing to add under the same thumb:
 * a round button over the ring that throws, hauls, strikes and reels, with a bar above it that says when. A strip along the top holds
 * the casts you have left, the way to the nearest shoal and the baskets; beside the ring stand the net and the rod, and the way home.
 * It sets nothing but what a thumb sets (press, release, setGear) and draws what the outing says; it decides nothing.
 * The words are data/tutorial.json wayfinding.fish; the look is the cab's (docs/world/looks.css .cab) with .tackle on top.
 */
(function (global) {
  'use strict';
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x)), DEG = 180 / Math.PI;
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  /** Whether a throw from here could reach a shoal (the net), or a line dropped here would lie by one (the rod). */
  function inReach(s, spec) {
    if (!s.near) return false;
    return s.gear === 'net' ? !!s.band : s.near.d <= spec.rod.castM + spec.rod.nearM * 0.8;
  }

  /** Which line of advice fits now: a key of wayfinding.fish.say. Pure, so a check can read it. */
  function advice(s, spec) {
    switch (s.phase) {
      case 'swing': return s.band && s.power >= s.band.on[0] && s.power <= s.band.on[1] ? 'letGo' : 'swing';
      case 'fly': return 'thrown';
      case 'sink': return s.full ? 'haulNow' : 'sinking';
      case 'haul': return 'hauling';
      case 'lob': case 'wait': return 'waiting';
      case 'bite': return 'biteNow';
      case 'reel': return s.pull > spec.rod.red ? 'ease' : s.pull > spec.rod.red - 0.14 ? 'easeSoon' : 'reel';
      case 'show': return 'landed';
      default:
        if (s.casts <= 0) return 'spent';
        if (!s.near) return 'gone';
        if (inReach(s, spec)) return s.gear === 'net' ? 'cast' : 'drop';
        return s.near.d < spec.net.aimM ? 'closer' : 'sail';
    }
  }

  /** What the big button does in this phase: a key of wayfinding.fish.does, and whether now is the moment. */
  function deed(s, spec) {
    switch (s.phase) {
      case 'swing': return ['letGo', advice(s, spec) === 'letGo'];
      case 'sink': return ['haul', s.full];
      case 'bite': return ['strike', true];
      case 'reel': return ['reel', s.pull < spec.rod.red - 0.14];
      case 'sail': return s.casts <= 0 ? ['home', true] : [s.gear === 'net' ? 'cast' : 'drop', inReach(s, spec)];
      default: return ['wait', false];
    }
  }
  /* pure ends */

  /** `o`: fish (Fishing.stage's), spec (world.fish), casts (how many a day has), words (wayfinding.fish), crates() (in the baskets), home() (go ashore), still (true: no clock of its own). */
  function create(o) {
    const d = o.fish, W = o.words, spec = o.spec, r = d.run, el = document.createElement('div');
    el.className = 'cab tackle'; el.id = 'cab';
    const btn = (id, key) => `<button type="button" data-cab="${id}" title="${esc(W.buttons[id].hint)}"><b>${esc(W.buttons[id].name)}</b><kbd>${key}</kbd></button>`;
    el.innerHTML = `
      <div class="cab-way" data-hud-furniture><p><span class="casts" title="${esc(W.gauges.casts.hint)}"><b>${esc(W.gauges.casts.name)}</b>${'<i></i>'.repeat(o.casts)}</span><b class="far" title="${esc(W.gauges.shoal.hint)}"><svg class="bear" viewBox="-12 -12 24 24" aria-hidden="true"><path d="M0-10L8 9L0 5L-8 9Z"/></svg><span></span></b><span class="crates" title="${esc(W.gauges.crates.hint)}"><svg viewBox="0 0 24 20" aria-hidden="true"><path d="M2 7H22L19.5 18.5H4.5Z"/><path d="M5.5 7C6 -1 18 -1 18.5 7" fill="none" stroke="currentColor" stroke-width="2"/></svg><b></b></span></p><b class="say" aria-live="polite"></b></div>
      <div class="tackle-gauge" data-hud-furniture hidden><i class="on"></i><i class="clean"></i><i class="red"></i><i class="fill"></i><i class="now"></i></div>
      <button type="button" class="tackle-go" data-cab="go" data-hud-furniture title="${esc(W.buttons.go.hint)}"><b></b><kbd>${esc(W.space)}</kbd></button>
      <div class="cab-buttons tackle-gear" data-hud-furniture role="group" aria-label="${esc(W.gauges.gear.name)}">${btn('net', '1')}${btn('rod', '2')}</div>
      <div class="cab-buttons tackle-home" data-hud-furniture>${btn('home', 'G')}</div>`;
    document.body.appendChild(el);
    const $ = (s) => el.querySelector(s), B = Object.fromEntries([...el.querySelectorAll('[data-cab]')].map((b) => [b.dataset.cab, b]));
    const pips = [...el.querySelectorAll('.casts i')], N = { far: $('.far span'), bear: $('.bear'), crates: $('.crates b'), say: $('.say'), gauge: $('.tackle-gauge'), on: $('.on'), clean: $('.clean'), red: $('.red'), fill: $('.fill'), now: $('.now'), word: B.go.firstChild };

    let told = null, until = 0, leaving = false;
    function say(id) { told = id; until = Date.now() + 2600; }
    function press() {
      const s = d.state();
      if (s.phase === 'sail') {
        if (s.casts <= 0) { leave(); return; }
        if (s.gear === 'net' && !inReach(s, spec)) { say(s.near ? 'tooFar' : 'gone'); draw(); return; }  // a throw at nothing would only waste the cast
      } else if (s.phase === 'sink' && !s.full) { say('sinking'); draw(); return; }                       // and so would hauling a net that is still going down
      r.press(); draw();
    }
    const release = () => { r.release(); draw(); };
    function leave() { if (leaving) return; if (r.busy() && r.phase !== 'show') { say('busy'); draw(); return; } leaving = true; o.home(); }
    const does = { net: () => { r.setGear('net'); draw(); }, rod: () => { r.setGear('rod'); draw(); }, home: leave };

    B.go.addEventListener('pointerdown', (e) => { if (B.go.setPointerCapture) B.go.setPointerCapture(e.pointerId); press(); e.preventDefault(); });
    for (const t of ['pointerup', 'pointercancel']) B.go.addEventListener(t, release);
    for (const [id, f] of Object.entries(does)) B[id].addEventListener('click', f);
    el.addEventListener('contextmenu', (e) => e.preventDefault());

    /** A key pressed or let go: true when it was the boat's. The walking keys are left to the page, which hands them to the boat. */
    function key(e, down) {
      const k = e.key.toLowerCase();
      if (['w', 'a', 's', 'd'].includes(k) || k.startsWith('arrow')) return false;
      if (k === ' ' || k === 'enter') { if (!e.repeat) { if (down) press(); else release(); } return true; }
      if (down && !e.repeat) { if (k === '1') does.net(); else if (k === '2') does.rod(); else if (k === 'g' || k === 'escape') leave(); }
      return k.length === 1 || k === 'escape';     // no other page key opens a sheet over the water
    }

    const set = (n, p, v) => { if (n.style[p] !== v) n.style[p] = v; }, text = (n, v) => { if (n.textContent !== v) n.textContent = v; }, pc = (x) => `${(100 * clamp(x, 0, 1)).toFixed(1)}%`;
    const span = (n, a, b) => { set(n, 'left', pc(a)); set(n, 'width', pc(b - a)); };
    let heard = null;
    function draw() {
      const s = d.state(), net = s.gear === 'net';
      if (d.word && d.word !== heard) { heard = d.word; if (W.say[heard.id]) say(heard.id); }
      pips.forEach((p, k) => { const m = s.marks[k - (o.casts - s.marks.length - s.casts)], was = k < o.casts - s.casts; p.className = was ? `gone ${m || ''}` : ''; });
      const near = s.phase === 'sail' && s.near && s.casts > 0;
      text(N.far, near ? W.toGo.replace('{m}', String(Math.round(s.near.d))) : ''); set(N.bear, 'visibility', near ? '' : 'hidden');
      if (near) set(N.bear, 'transform', `rotate(${(-s.near.bear * DEG).toFixed(0)}deg)`);
      text(N.crates, String(o.crates()));
      const k = s.phase === 'show' && s.last ? null : told && Date.now() < until ? told : advice(s, spec);
      text(N.say, k ? W.say[k] : s.got && s.got.big ? W.big : W.why[s.last.why]); el.dataset.say = k || `why-${s.last.why}`;
      const [id, now] = deed(s, spec);
      text(N.word, W.does[id]); B.go.classList.toggle('now', now); B.go.classList.toggle('held', !!r.held); B.go.classList.toggle('idle', id === 'wait' || (id === 'haul' && !now) || (s.phase === 'sail' && id !== 'home' && net && !now)); el.dataset.deed = id;
      /* the bar: the net's swing against the reach that lands on the shoal, or the line's pull against the red */
      const swing = s.phase === 'swing', reel = s.phase === 'reel';
      N.gauge.hidden = !(swing || reel); N.gauge.classList.toggle('line', reel);
      if (swing && s.band) { span(N.on, ...s.band.on); span(N.clean, ...s.band.clean); }
      N.on.hidden = N.clean.hidden = !(swing && s.band); N.red.hidden = !reel; if (reel) { span(N.red, spec.rod.red, 1); set(N.fill, 'width', pc(1 - s.left)); }
      N.fill.hidden = !reel; set(N.now, 'left', pc(swing ? s.power : s.pull)); N.gauge.classList.toggle('over', reel && s.pull > spec.rod.red);
      for (const g of ['net', 'rod']) { B[g].classList.toggle('on', s.gear === g); B[g].disabled = s.phase !== 'sail' || s.casts <= 0; }
      text(B.home.firstChild, s.casts > 0 ? W.buttons.home.name : W.buttons.home.spent);
    }
    draw();
    const clock = o.still ? null : setInterval(draw, 50);
    return { el, key, draw, say, close() { if (clock) clearInterval(clock); r.release(); el.remove(); } };
  }

  global.Tackle = { create, advice, deed, inReach };
})(typeof window !== 'undefined' ? window : globalThis);
