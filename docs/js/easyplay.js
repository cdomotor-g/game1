/*
 * game1 easy mode on the 3D page: the vehicles to pick from, the jobs, the card
 * at the end of a run and the small bar (docs/js/easy.js plays the moves,
 * data/easy.json holds the vehicles, the jobs and every word said here).
 *
 *   EasyPlay.create(o) -> { start, bar, near, key, ended, fished, close, isOpen, open, go }
 *
 * `o` is what the page lends it: D, el (the page's own $), esc, placeName, cardPic,
 * table(), view(), move(a) -> { ok, lines } (a Table move, kept in the game), drive()
 * and fish() (set the trip you were given going; each answers false when it cannot),
 * visit(place), light(phase), toast(text, bad), menu(on), rideHorse().
 *
 * What is kept: which jobs are done and the best stars for each, in this browser
 * under its own key. The game you keep for Carry on is never touched.
 */
(function (global) {
  'use strict';

  const KEY = 'game1.easy';
  const read = () => { try { return Object.assign({ done: {} }, JSON.parse(localStorage.getItem(KEY) || '{}')); } catch (e) { return { done: {} }; } };
  const fill = (text, o) => String(text || '').replace(/\{(\w+)\}/g, (m, k) => (o[k] !== undefined ? o[k] : m));
  const starsOf = (n) => `<span class="ez-stars" aria-label="${n} of 3 stars">${'★'.repeat(n)}<i>${'★'.repeat(3 - n)}</i></span>`;
  const LIGHTS = ['day', 'dusk', 'night'];

  function create(o) {
    const D = o.D, S = D.raw.easy, W = S.words, esc = o.esc, E = global.Easy;
    const all = E.jobs(), home = () => o.table().seats[0].place, far = () => E.farOf(home()), here = () => o.view().at() || home();
    const kindOf = (c) => { const m = D.raw.transport.modes.find((x) => x.id === c.mode); return m ? m.name : ''; };
    let kept = read(), now = null, light = 0, picked = null, showing = null, lastBar = '';
    const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(kept)); } catch (e) { /* it lasts as long as the tab */ } };
    const isDone = (j) => kept.done[j.id] !== undefined;
    const count = () => all.filter(isDone).length;

    /* one sheet, dressed by each look like any other (docs/world/looks.css .panel), and one card for the end of a run */
    const sheet = document.createElement('div'); sheet.className = 'panel easy-sheet'; sheet.setAttribute('role', 'dialog');
    const card = document.createElement('div'); card.className = 'easy-card'; card.dataset.hudFurniture = ''; card.setAttribute('role', 'status');
    document.body.append(sheet, card);
    const closeX = () => `<button class="close" data-ez="close" title="Close (Esc)" aria-label="Close">${global.Looks.icon('close')}</button>`;
    const pic = (v) => `<img src="${esc(v.picture)}" alt="" loading="lazy">`;
    const tick = (v) => `<span class="ez-ticks" aria-label="${v.jobs.filter(isDone).length} of ${v.jobs.length} jobs done">${v.jobs.map((j) => `<i class="${isDone(j) ? 'on' : ''}"></i>`).join('')}</span>`;

    function put(html, what, label) {
      card.style.display = 'none'; o.menu(false);
      showing = what; sheet.setAttribute('aria-label', label);
      sheet.innerHTML = `${closeX()}<div class="pbody">${html}</div>`; sheet.style.display = 'block';
      document.body.classList.add('easy-open');
      const b = sheet.querySelector('.pbody'); if (b) b.scrollTop = 0;
      sheet.focus({ preventScroll: true });
      if (o.view()) o.view().you.keys.clear();
    }
    function close() {
      if (!showing) return false;
      showing = null; sheet.style.display = 'none'; sheet.innerHTML = ''; document.body.classList.remove('easy-open'); return true;
    }

    /** Every vehicle there is, a picture each; `group` puts one group first (the depot's trains, the dock's boats). */
    function vehicles(group) {
      const groups = group ? [group, ...S.groups.filter((g) => g !== group)] : S.groups;
      put(`<h2>${esc(W.welcomeTitle)}</h2>` + groups.map((g) => `<h3>${esc(g)}</h3><div class="ez-grid">` +
        S.vehicles.filter((v) => v.group === g).map((v) => { const c = E.cardOf(v.id); return `<button class="ez-tile" data-ez="pick" data-id="${esc(v.id)}">${pic(v)}<span><b>${esc(c.name)}</b><em>${esc(kindOf(c))}</em>${tick(v)}</span></button>`; }).join('') + '</div>').join(''), 'vehicles', W.pick);
    }
    const jobRow = (j) => `<button class="ez-job${isDone(j) ? ' did' : ''}" data-ez="job" data-id="${esc(j.id)}"><span><b>${esc(j.name)}</b><em>${esc(j.ask)}</em></span>${isDone(j) ? (kept.done[j.id] ? starsOf(kept.done[j.id]) : `<i class="ez-tickbig">✓</i>`) : `<i class="ez-go">▶</i>`}</button>`;
    /** One vehicle: its picture, its card, its two jobs, and just going. */
    function vehicle(id) {
      const v = E.entry(id), c = E.cardOf(id), fish = v.jobs[0].way === 'fish';
      picked = id;
      put(`<p class="ez-back"><button data-ez="vehicles">‹ ${esc(W.pick)}</button></p><h2>${esc(c.name)}</h2>` +
        `<div class="ez-top">${pic(v)}<div class="cv-side">${o.cardPic('vehicle', id, { size: 96 }) || ''}</div></div>` +
        `<p class="key">${esc(c.story || '')}</p>${v.jobs.map(jobRow).join('')}` +
        `<p><button class="go" data-ez="just" data-id="${esc(id)}">${esc(fish ? W.goFish : W.justDrive)}</button></p>`, 'vehicle', c.name);
    }
    function jobs() {
      put(`<h2>${esc(W.jobsTitle)}</h2><p>${esc(fill(W.jobsLead, { n: count(), of: all.length }))}</p>` + S.vehicles.map((v) => `<div class="ez-of">${pic(v)}<div><h3>${esc(E.cardOf(v.id).name)}</h3>${v.jobs.map(jobRow).join('')}</div></div>`).join(''), 'jobs', W.jobsTitle);
    }

    let goes = 0;
    /** Set off: a job, or no job from wherever you stand. A run that starts at the other town takes you there first. */
    function go(id, job) {
      const v = E.entry(id), fish = v.jobs[0].way === 'fish', way = job ? job.way : fish ? 'fish' : here() === far() ? 'home' : 'out';
      const from = way === 'home' ? far() : home();
      close(); card.style.display = 'none';
      if (o.view().aloft && o.view().aloft()) o.view().setAloft(false);
      if (here() !== from) o.visit(from);
      /* the town's own ground first: a boat's water is laid from the edge of it, so she must not put out before it is there */
      const mine = ++goes, off = () => {
        if (mine !== goes) return false;
        const r = o.move({ kind: 'easy', do: 'take', vehicle: id, way });
        if (!r.ok) { o.toast(r.lines.slice(-1)[0], true); return false; }
        now = { id, job: job || null, way };
        if (!(way === 'fish' ? o.fish() : o.drive())) { now = null; o.move({ kind: 'easy', do: 'done' }); return false; }
        if (job) o.toast(`${job.name}. ${job.ask}`);
        return true;
      };
      return o.view().landed ? o.view().landed(off) : off();
    }

    function grow() {
      const t = o.table(), stands = (id) => t.seats[0].town.buildings.some((b) => b.id === id), news = [];
      for (const g of S.grows.steps) if (count() >= g.jobs && !stands(g.building) && o.move({ kind: 'easy', do: 'grow', building: g.building }).ok) news.push(D.name('building', g.building));
      return news;
    }
    function missed(j) {
      const g = j.goal, k = g.kind === 'dived' && g.stars ? 'divedStars' : g.kind;
      return fill(W.missed[k] || '', { n: g.n || g.stars });
    }
    /** The card at the end of a run: what became of the job, the stars, and what to do next. */
    function finish(run, title, line) {
      const n = now; now = null; if (!n) return;
      const j = n.job, ok = !!(j && E.met(j, run)), fish = n.way === 'fish', stars = run.stars || 0;
      let news = [];
      if (ok) { const was = kept.done[j.id], first = was === undefined; kept.done[j.id] = Math.max(was || 0, stars); keep(); news = first ? grow() : []; if (global.Looks.sound) global.Looks.sound('open'); }
      const at = here(), there = at === far(), v = E.entry(n.id), next = v.jobs.find((x) => !isDone(x) && (x.way === 'fish' || (x.way === 'home') === there)), all1 = ok && count() === all.length;
      card.innerHTML = `<h2>${esc(ok ? W.jobDone : title)}</h2>` + (stars ? starsOf(stars) : '') +
        (j ? `<p><b>${esc(j.name)}.</b> ${esc(ok ? j.done : missed(j))}</p>` : '') + (line ? `<p class="key">${esc(line)}</p>` : '') +
        news.map((x) => `<p class="ez-news">${esc(fill(W.grew, { what: x }))}</p>`).join('') + (all1 ? `<p class="ez-news">${esc(W.allDone)}</p>` : '') +
        `<div class="ez-acts">` + (j && !ok ? `<button class="go" data-ez="job" data-id="${esc(j.id)}">${esc(W.again)}</button>` : next ? `<button class="go" data-ez="job" data-id="${esc(next.id)}">${esc(next.name)}</button>` : '') +
        (there && !(next && next.way === 'home') ? `<button data-ez="just" data-id="${esc(n.id)}">${esc(W.driveHome)}</button>` : '') +
        `<button data-ez="vehicles">${esc(W.another)}</button><button data-ez="look">${esc(fill(W.look, { to: o.placeName(at) }))}</button></div>`;
      card.style.display = 'block'; bar();
    }
    /** A drive is over: `run` { arrived, stars, dived }, and what the vehicle's own words say of the stop. */
    function ended(run, line) {
      const n = now, to = n && n.way === 'home' ? home() : far();
      if (!run.arrived) { now = null; o.toast(W.stopped); bar(); if (n) vehicle(n.id); return; }
      finish(run, fill(W.arrived, { to: o.placeName(to) }), line);
    }
    const fished = (marks, crates) => finish({ marks }, W.fishDone, crates ? fill(W.fishLine, { n: `${crates} crate${crates === 1 ? '' : 's'} of fish` }) : W.fishNone);

    /** The small bar: what there is to do here, and nothing to look after. */
    function bar() {
      const I = global.Looks.icon, v = o.view(), up = v && v.aloft && v.aloft(), on = v && v.riding && v.riding();
      const b = (id, ic, text, key, cls, title) => `<button class="act${cls ? ` ${cls}` : ''}" data-ez="${id}" title="${esc(title || text)}">${I(ic)}<span>${esc(text)}</span>${key ? `<kbd>${key}</kbd>` : ''}</button>`;
      const html = `<div class="hud-stats"><span class="stat s-easy"><b>${esc(o.placeName(here()))}</b><em>${esc(W.button)}</em></span></div><div class="hud-acts">` +
        b('vehicles', 'choices', W.pick, 'C', 'go') + b('jobs', 'quest', `${W.jobs} ${count()}/${all.length}`, 'J') +
        (here() !== home() ? b('home', 'town', fill(W.backHome, { home: o.placeName(home()) })) : '') +
        b('above', 'above', up ? W.walk : W.above, 'V') + (v && v.rideWhy && (on || !v.rideWhy()) ? b('horse', 'away', on ? W.horseOff : W.horse, 'Q') : '') +
        b('light', 'round', W.light, 'L', 'small') + b('settings', 'gear', W.settings, '', 'small') + b('leave', 'end', W.leave, '', 'small') + `</div>`;
      const el = o.el('bar');
      if (html !== lastBar) { lastBar = html; el.innerHTML = html; }
    }

    /** What you press E at: a building says its name and shows its card, and the places the vehicles stand open the picker. */
    const DOOR = { 'rail-depot': 'Trains', dock: 'Boats', harbour: 'Submarines' };
    function near(x) {
      if (!x) return;
      const id = x.kind === 'theirs' && x.of ? x.of.id : x.id;
      if (x.kind === 'airfield') { vehicles('Airships'); return; }
      if (DOOR[id]) { vehicles(DOOR[id]); return; }
      if (id && D.byId.building.has(id)) {
        const def = D.byId.building.get(id);
        put(`<h2>${esc(def.name)}</h2><div class="cv-side">${o.cardPic('building', id, { size: 150 }) || ''}</div><p>${esc(W.building)}</p><p><button class="go" data-ez="vehicles">${esc(W.another)}</button></p>`, 'building', def.name);
        return;
      }
      vehicles();
    }

    const does = {
      close, vehicles: () => vehicles(), jobs, pick: (id) => vehicle(id), just: (id) => go(id, null),
      job: (id) => { const j = all.find((x) => x.id === id); if (j) go(j.vehicle, j); },
      look: () => { card.style.display = 'none'; }, home: () => { card.style.display = 'none'; o.visit(home()); bar(); },
      above: () => { close(); const v = o.view(); v.setAloft(!v.aloft()); bar(); }, horse: () => { close(); o.rideHorse(); bar(); },
      light: () => { light = (light + 1) % LIGHTS.length; o.light(LIGHTS[light]); }, settings: () => { close(); o.menu(true); },
      leave: () => { location.href = location.pathname + (location.search.includes('easy=on') ? '?easy=on' : ''); },
    };
    const press = (e) => { const b = e.target.closest('[data-ez]'); if (!b) return; e.preventDefault(); does[b.dataset.ez](b.dataset.id); };
    for (const el of [sheet, card, o.el('bar')]) el.addEventListener('click', press);

    /** A key in easy mode; true when it was one of these. */
    function key(k) {
      if (k === 'escape') { if (!close()) card.style.display = 'none'; return true; }
      const id = { c: 'vehicles', j: 'jobs', v: 'above', l: 'light', q: 'horse' }[k];
      if (!id) return false;
      if ((id === 'vehicles' || id === 'jobs') && showing === id) close(); else does[id]();
      return true;
    }

    /** You arrive: the town as far as it has grown, and a word about it. */
    function start() {
      document.body.classList.add('easy'); grow(); bar();
      card.innerHTML = `<h2>${esc(o.placeName(home()))}</h2><p>${esc(fill(W.welcome, { place: o.placeName(home()) }))}</p><div class="ez-acts"><button class="go" data-ez="vehicles">${esc(W.pick)}</button><button data-ez="jobs">${esc(W.jobs)}</button><button data-ez="look">${esc(fill(W.look, { to: o.placeName(home()) }))}</button></div>`;
      card.style.display = 'block';
    }

    return { start, bar, near, key, ended, fished, close, go, jobs, vehicles, vehicle, isOpen: () => !!showing, now: () => now, kept: () => kept, job: (id) => does.job(id), last: () => picked };
  }

  global.EasyPlay = { create, KEY };
})(window);
