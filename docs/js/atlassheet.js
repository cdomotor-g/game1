/*
 * game1 Atlas sheet - the Atlas opened in the game (GOOD-TO-GREAT 3.2, ADVENTURE.md step 6).
 *
 * The whole Earth as the game's board, with your ship on it. From here a hero
 * buys a ship where a harbour stands, puts goods aboard and ashore at home,
 * weighs a course to any port (the rounds it would take), sets it, and watches
 * her sail it round by round; ashore at a far port the quay's market is open.
 * With no ship, a hero at a harbour or a dock on the sea buys passage on a
 * merchantman (Law 14.5.2A): every port with its fare, `Voyages.passageFrom`.
 *
 * THE RULES EXIST ONCE. Every move is a hero move (`{ kind: 'hero', do }`) sent
 * through the page's own act(), so Table.act says yes or no; what a course
 * costs is docs/js/voyage.js `plan` / `destinations` over docs/js/atlas.js (the
 * copy the printed lanes are sailed with), what is left of a voyage is
 * `Voyages.voyageOf`, and a quay's prices are `Voyages.portMarket` (the
 * engine's own quote). Nothing here is a rule.
 *
 * The board is THE map (data/manifest.json maps.main), drawn as one recipe of
 * its own relief layers (docs/map/layers/<id>/layers.json), and the hex centres
 * are read off the plate's field the way docs/js/worldmap.js and the layers
 * read them. How it looks - line weights, the ship, how long a night's sailing
 * takes on screen - is data/components.json world.atlas.
 *
 * The sheet dresses as the page's panel (class "panel"), so the looks need
 * nothing new; the few lines it needs of its own are written here.
 */
(function (global) {
  'use strict';

  const STYLE = `
  #atlassheet.panel { width: min(1240px, calc(100vw - 24px)); left: 50%; top: 12px; right: auto; bottom: 12px; height: auto; transform: translateX(-50%); display: none; z-index: 30; }
  #atlassheet .as-wrap { display: grid; grid-template-columns: minmax(0, 1fr) 330px; gap: 12px; align-items: start; }
  #atlassheet .as-board { position: relative; border-radius: 6px; overflow: hidden; background: #b9c9cd; touch-action: none; height: calc(100vh - 92px); }
  #atlassheet .as-board svg { display: block; width: 100%; height: 100%; cursor: grab; }
  #atlassheet .as-board .as-tools { position: absolute; top: 6px; left: 6px; display: flex; gap: 4px; }
  #atlassheet .as-board .as-tools button { font-size: 12px; padding: 2px 8px; }
  #atlassheet .as-side h3 { margin: 10px 0 4px; }
  #atlassheet .as-side .row { display: flex; justify-content: space-between; align-items: center; gap: 6px; margin: 2px 0; }
  #atlassheet .as-side .row input { width: 46px; }
  #atlassheet .as-dest { max-height: 260px; overflow: auto; }
  #atlassheet .as-dest .row.on { background: rgba(192,71,44,.12); border-radius: 4px; }
  #atlassheet .as-big { font-size: 20px; font-weight: 700; }
  #atlassheet table.as-mkt { width: 100%; border-collapse: collapse; font-size: 13px; }
  #atlassheet table.as-mkt th, #atlassheet table.as-mkt td { padding: 2px 4px; text-align: right; }
  #atlassheet table.as-mkt th:first-child, #atlassheet table.as-mkt td:first-child { text-align: left; }
  #atlassheet table.as-mkt button { padding: 1px 6px; font-size: 12px; }
  #atlassheet .as-label { font: 600 46px/1 'Oswald', sans-serif; paint-order: stroke; stroke: #f3ead6; stroke-width: 10px; fill: #2a2622; pointer-events: none; }
  @media (max-width: 860px) { #atlassheet.panel { left: 8px; right: 8px; top: 8px; bottom: 8px; width: auto; transform: none; } #atlassheet .as-wrap { grid-template-columns: 1fr; } #atlassheet .as-board { height: 52vh; } }`;

  const NS = 'http://www.w3.org/2000/svg';

  function mount(D, ctx) {
    const V = global.Voyages, R = D.rules, doc = global.document;
    const spec = D.raw.components.world.atlas;
    const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const money = (n) => `${n}${R.currency.symbol}`;
    /* the game's own inks (docs/art/palette.json): the course in oxide, other ships in slate */
    const P = D.raw.palette || {}, hex = (o, f) => (o && o.hex) || f;
    const colour = { soot: hex(P.ink && P.ink.soot, '#1A1714'), tallow: hex(P.paper && P.paper.tallow, '#EDE4D1'), ochre: hex(P.inks && P.inks.oxide, '#A33B26'), sea: hex(P.inks && P.inks.slate, '#2F4A6B') };
    const css = doc.createElement('style'); css.textContent = STYLE; doc.head.appendChild(css);
    const sheet = doc.createElement('div'); sheet.id = 'atlassheet'; sheet.className = 'panel'; sheet.setAttribute('role', 'dialog'); sheet.setAttribute('aria-label', 'The Atlas');
    doc.body.appendChild(sheet);

    let isOpen = false, picked = null, framing = 'course', view = null, last = null, tween = null, layerSet = null;

    const at = () => (V && V.atlas()) || null;
    const t = () => ctx.table();
    const hero = () => { const tb = t(); return tb && tb.heroes && tb.seats[ctx.me()] ? tb.seats[ctx.me()].hero : null; };

    /* ---- the board's pixels: the field is exactly cols hexes wide, odd rows shifted half a hex, rows centred (docs/js/worldmap.js) */
    function geometry(m) {
      const f = m.plate.field, cols = m.grid.cols, rows = m.grid.rows;
      const w = f.width / cols, r = w / Math.sqrt(3), pitch = 1.5 * r;
      const ox = f.x - w / 4, oy = f.y + (f.height - ((rows - 1) * pitch + 2 * r)) / 2;
      const geo = m.plate.geo;
      /* a real place's own pixel, by plate.geo (docs/js/prices.js geometry): where the places layer pins it */
      const toPx = (lat, lon) => [ox + w * ((lon - geo.lon0) / geo.hexLon) + w / 2, oy + pitch * ((geo.lat0 - lat) / geo.rowLat) + r];
      return { W: m.plate.width, H: m.plate.height, w, r, toPx, centre: (c, row) => [ox + w * (c + 0.5 * (row & 1)) + w / 2, oy + pitch * row + r] };
    }

    /** The layers of the recipe, read off the board's own layers.json; the plain ground if it cannot be read. */
    function layers(m) {
      if (layerSet) return Promise.resolve(layerSet);
      const base = `${ctx.base || '../'}map/layers/${m.id}/`;
      return fetch(`${base}layers.json`).then((r) => r.json()).then((j) => {
        const ids = (j.recipes && j.recipes[spec.recipe]) || ['ground', 'hexes'];
        layerSet = ids.map((id) => j.layers.find((l) => l.id === id)).filter(Boolean).sort((a, b) => a.order - b.order).map((l) => ({ id: l.id, src: base + l.file, blend: l.blend }));
        return layerSet;
      }).catch(() => (layerSet = [{ id: 'ground', src: `${base}ground.jpg`, blend: 'normal' }, { id: 'hexes', src: `${base}hexes.svg`, blend: 'normal' }]));
    }

    /** A course as path data through hex centres, broken where it wraps round the back of the board. */
    function pathOf(g, hexes) {
      let d = '', prev = null;
      for (const [c, r] of hexes) {
        const [x, y] = g.centre(c, r);
        d += `${prev && Math.abs(x - prev[0]) < g.W / 2 ? 'L' : 'M'}${x.toFixed(1)},${y.toFixed(1)} `;
        prev = [x, y];
      }
      return d.trim();
    }

    /** A little ship: a hull and a sail, in a ring, at plate pixels. */
    function shipMark(x, y, s, fill, opacity) {
      const k = s.radius;
      return `<g transform="translate(${x.toFixed(1)},${y.toFixed(1)})" opacity="${opacity || 1}"><circle r="${k}" fill="${colour.tallow}" stroke="${fill}" stroke-width="${s.ring}"/>` +
        `<path d="M${-k * 0.6},${k * 0.2} L${k * 0.6},${k * 0.2} L${k * 0.38},${k * 0.48} L${-k * 0.38},${k * 0.48} Z" fill="${fill}"/>` +
        `<path d="M${-k * 0.04},${-k * 0.62} L${-k * 0.04},${k * 0.14} L${-k * 0.52},${k * 0.14} Z M${k * 0.06},${-k * 0.5} L${k * 0.06},${k * 0.14} L${k * 0.44},${k * 0.14} Z" fill="${fill}" opacity=".85"/></g>`;
    }

    /** Where the board's view sits: the whole Earth, or framed round a course. */
    function frameOf(g, hexes, aspect) {
      if (framing === 'earth' || !hexes || !hexes.length) return [0, 0, g.W, g.H];
      const pts = hexes.map(([c, r]) => g.centre(c, r));
      /* a course that wraps is framed whole: the whole board */
      for (let k = 1; k < pts.length; k++) if (Math.abs(pts[k][0] - pts[k - 1][0]) > g.W / 2) return [0, 0, g.W, g.H];
      const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
      const pad = g.w * spec.frameCourse.padHexes, min = g.w * spec.frameCourse.minHexes;
      let x0 = Math.min(...xs) - pad, x1 = Math.max(...xs) + pad, y0 = Math.min(...ys) - pad, y1 = Math.max(...ys) + pad;
      let w = Math.max(min, x1 - x0), h = Math.max(min / aspect, y1 - y0);
      /* the window's own shape, so the picture is never squeezed */
      if (w / h > aspect) h = w / aspect; else w = h * aspect;
      const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
      w = Math.min(w, g.W); h = Math.min(h, g.H);
      return [Math.max(0, Math.min(g.W - w, cx - w / 2)), Math.max(0, Math.min(g.H - h, cy - h / 2)), w, h];
    }

    /* ---- the board */
    function drawBoard(host) {
      const a = at(), m = a.map, g = geometry(m), tb = t(), i = ctx.me(), h = hero();
      const vo = V.voyageOf(tb, i);
      const here = vo && vo.aboard ? vo.lies : h && !h.road && !h.sea ? V.destOf(h.port || h.at) : null;
      const preview = picked && here ? V.plan(here, V.destOf(picked)) : null;
      const course = vo && vo.sea ? vo.sea.hexes : preview ? preview.hexes : null;
      const aspect = host.clientWidth && host.clientHeight ? host.clientWidth / host.clientHeight : g.W / g.H;
      view = view || frameOf(g, course || (here ? [[here.col, here.row]] : null), aspect);
      let svg = `<svg xmlns="${NS}" viewBox="${view.map((n) => n.toFixed(1)).join(' ')}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="The Atlas, with your ship on it">`;
      for (const l of layerSet || []) svg += `<image href="${esc(l.src)}" x="0" y="0" width="${g.W}" height="${g.H}" preserveAspectRatio="none"${l.blend === 'multiply' ? ' style="mix-blend-mode:multiply"' : ''}/>`;
      /* a course: a soot casing under an ochre line, so it reads over the printed lanes (oxide) and the ground */
      const line = (hexes, width, dash, opacity) => `<path d="${pathOf(g, hexes)}" fill="none" stroke="${colour.soot}" stroke-width="${width * 1.7}" stroke-linecap="round" stroke-linejoin="round" opacity="${opacity * 0.55}"${dash ? ` stroke-dasharray="${dash}"` : ''}/>` +
        `<path class="as-course${dash ? ' ahead' : ''}" d="${pathOf(g, hexes)}" fill="none" stroke="${colour.ochre}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round" opacity="${opacity}"${dash ? ` stroke-dasharray="${dash}"` : ''}/>`;
      if (preview && !(vo && vo.sea)) svg += line(preview.hexes, spec.previewWidth, spec.courseDash.join(' '), spec.previewOpacity);
      if (vo && vo.sea) {
        const s = vo.sea;
        svg += line(s.hexes.slice(s.next), spec.courseWidth, spec.courseDash.join(' '), spec.aheadOpacity);
        if (s.next > 0) svg += line(s.hexes.slice(0, s.next + 1), spec.courseWidth, '', spec.sailedOpacity);
      }
      /* the ports, where the places layer pins them: pick one to weigh a course to it */
      for (const p of m.settlements || []) {
        const ap = a.A.port(p.id) || {}, [x, y] = ap.lat !== undefined ? g.toPx(ap.lat, ap.lon) : g.centre(p.col, p.row), on = picked === p.id;
        svg += `<g data-port="${esc(p.id)}" style="cursor:pointer"><title>${esc(p.name)}${p.note ? `: ${esc(p.note)}` : ''}</title><circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${spec.port.pickRadius}" fill="transparent"/>` +
          (on ? `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${spec.port.radius * 2.2}" fill="none" stroke="${colour.ochre}" stroke-width="${spec.ship.ring}"/>` : '') + '</g>';
      }
      /* home: where the table's own place really is */
      const homePl = tb && D.raw.places.places.find((p) => p.id === tb.seats[i].place);
      if (homePl && homePl.earth) {
        const [x, y] = g.toPx(homePl.earth.lat, homePl.earth.lon);
        svg += `<g><title>${esc(ctx.placeName(homePl.id))}: home</title><rect x="${(x - spec.home.radius).toFixed(1)}" y="${(y - spec.home.radius).toFixed(1)}" width="${spec.home.radius * 2}" height="${spec.home.radius * 2}" fill="${colour.soot}" stroke="${colour.tallow}" stroke-width="5" transform="rotate(45 ${x.toFixed(1)} ${y.toFixed(1)})"/></g>`;
      }
      /* the other heroes' ships: a figure on the board is there for the whole table to see */
      tb.seats.forEach((s, j) => {
        if (j === i || !s.hero || !s.hero.ship) return;
        const o = V.voyageOf(tb, j), hx = o.sea ? o.sea.at : o.lies ? [o.lies.col, o.lies.row] : null;
        if (!hx) return;
        const [x, y] = g.centre(hx[0], hx[1]);
        svg += `<g><title>${esc(s.hero.name)}'s ${esc(s.hero.ship.name)}</title>${shipMark(x + g.w * 0.22, y - g.w * 0.18, spec.otherShip, colour.sea, spec.otherShip.opacity)}</g>`;
      });
      /* your ship, where she is (or where the night's sailing is carrying her) */
      if (vo) {
        const hx = vo.sea ? vo.sea.at : vo.lies ? [vo.lies.col, vo.lies.row] : null;
        if (hx) {
          const [x, y] = shipAt(g, vo, hx);
          svg += `<g id="as-ship"><title>${esc(vo.ship.name)}</title>${shipMark(x, y, spec.ship, colour.ochre)}</g>`;
        }
      }
      svg += '</svg>';
      host.innerHTML = `${svg}<div class="as-tools"><button data-frame="earth" ${framing === 'earth' ? 'disabled' : ''} title="The whole Earth">Whole Earth</button><button data-frame="course" ${framing === 'course' ? 'disabled' : ''} title="Close in on the course, or on your harbour">The course</button></div>`;
      for (const p of host.querySelectorAll('[data-port]')) p.onclick = () => { picked = picked === p.dataset.port ? null : p.dataset.port; draw(); };
      for (const b of host.querySelectorAll('[data-frame]')) b.onclick = () => { framing = b.dataset.frame; view = null; draw(); };
      drag(host.querySelector('svg'), g);
    }

    /** Where to draw the ship: on her hex, or partway along the hexes the night sailed, while the tween runs. */
    function shipAt(g, vo, hx) {
      if (!tween || !vo.sea) return g.centre(hx[0], hx[1]);
      const f = tween.start === null ? 0 : Math.min(1, (performance.now() - tween.start) / spec.tweenMs);
      const path = vo.sea.hexes.slice(tween.from, tween.to + 1).map(([c, r]) => g.centre(c, r));
      if (path.length < 2 || f >= 1) return g.centre(hx[0], hx[1]);
      const k = f * (path.length - 1), n = Math.min(path.length - 2, Math.floor(k)), u = k - n;
      const a = path[n], b = path[n + 1];
      if (Math.abs(a[0] - b[0]) > g.W / 2) return u < 0.5 ? a : b;
      return [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u];
    }
    function sail() {
      if (!tween || !isOpen) return;
      /* she waits for the night to be over: the sailing is drawn when you can see it */
      if (ctx.busy && ctx.busy()) { global.requestAnimationFrame(sail); return; }
      if (tween.start === null) tween.start = performance.now();
      const host = sheet.querySelector('.as-board'), vo = V.voyageOf(t(), ctx.me()), el = host && host.querySelector('#as-ship');
      if (!el || !vo || !vo.sea) { tween = null; return; }
      const a = at(), g = geometry(a.map), [x, y] = shipAt(g, vo, vo.sea.at);
      const tr = el.querySelector('g');
      if (tr) tr.setAttribute('transform', `translate(${x.toFixed(1)},${y.toFixed(1)})`);
      if (performance.now() - tween.start < spec.tweenMs) global.requestAnimationFrame(sail); else tween = null;
    }

    /** Drag to pan, wheel to zoom: the picture is never squeezed, only moved and scaled. */
    function drag(svg, g) {
      if (!svg) return;
      let from = null;
      const scale = () => view[2] / svg.getBoundingClientRect().width;
      svg.onpointerdown = (e) => { if (e.target.closest('[data-port]')) return; from = { x: e.clientX, y: e.clientY, v: view.slice() }; svg.setPointerCapture(e.pointerId); };
      svg.onpointermove = (e) => {
        if (!from) return;
        const k = scale();
        view[0] = Math.max(0, Math.min(g.W - view[2], from.v[0] - (e.clientX - from.x) * k));
        view[1] = Math.max(0, Math.min(g.H - view[3], from.v[1] - (e.clientY - from.y) * k));
        svg.setAttribute('viewBox', view.map((n) => n.toFixed(1)).join(' '));
      };
      svg.onpointerup = () => { from = null; };
      svg.onwheel = (e) => {
        e.preventDefault();
        const r = svg.getBoundingClientRect(), fx = (e.clientX - r.left) / r.width, fy = (e.clientY - r.top) / r.height;
        const k = Math.exp(e.deltaY * 0.0015), w = Math.min(g.W, Math.max(g.w * 3, view[2] * k)), h = w * view[3] / view[2];
        const x = view[0] + view[2] * fx - w * fx, y = view[1] + view[3] * fy - h * fy;
        view = [Math.max(0, Math.min(g.W - w, x)), Math.max(0, Math.min(g.H - h, y)), w, h];
        svg.setAttribute('viewBox', view.map((n) => n.toFixed(1)).join(' '));
      };
    }

    /* ---- the side: what the hero can do with the ship, each one a hero move */
    function side() {
      const tb = t(), i = ctx.me(), h = hero(), s = tb.seats[i];
      const vo = V.voyageOf(tb, i);
      const mode = D.raw.transport.modes.find((m) => m.id === 'ship');
      const rule = '<span class="key" title="The Atlas\'s wind rule is an example, not yet a rule of the game: P-66 in the review">example wind rule (P-66)</span>';
      let html = `<h2 style="margin:0">The Atlas</h2><p class="key">${esc(V.whereText(tb, i) || global.Heroes.whereText(tb, i))}</p>`;
      if (h.fallen) html += '<p class="key">Your hero is down, and gives no orders until healed to half their health (Law 14.3.1).</p>';
      if (!vo) {
        html += `<h3>A ship</h3><p>A ship is bought where a harbour stands (Law 14.5.2), for <b>${money(mode.buyCost)}</b>, and costs ${money(mode.upkeep)} a round at sea (Law 9.7.3). Which card you get is drawn from the ship deck (Law 14.5.3).</p>` +
          `<p><button class="go" data-ado="buy-ship" ${h.road || h.sea ? 'disabled' : ''}>Buy a ship here</button></p>`;
        if (!h.port && !global.Heroes.home(tb, i)) html += '<p class="key">Away from home, a ship is bought where somebody\'s harbour stands.</p>';
        return html + passageSide(tb, i);
      }
      const sh = vo.ship;
      if (sh.passage) html += `<h3>Passage on ${esc(sh.name)}</h3><p class="key" title="A merchantman sails as a ship with no card: no hull track, and you buy no goods aboard her">A passenger: she carries your hero and their pack, and is gone when she makes her port (Law 14.5.2A).</p>`;
      else html += `<h3>${esc(sh.name)} <span class="key">${esc(sh.cardCode)}</span></h3>` + (global.CardView ? `<div class="cv-side">${global.CardView.thumb(D, 'card', sh.cardCode, { size: 84 })}</div>` : '') +
        `<p>Hull <b>${sh.hull}</b> of ${sh.hullBox} · pace ${sh.pace} · hold ${vo.kg} of ${Math.round(sh.cargoKg)} kg</p>` +
        `<p class="key">${esc(sh.quirk || '')}</p>` +
        `<p>Aboard: ${Object.keys(sh.hold).length ? Object.entries(sh.hold).map(([k, n]) => `${n} ${esc(D.name('commodity', k))}`).join(', ') : 'nothing'}</p>`;
      if (vo.sea) {
        const v = vo.sea;
        html += `<h3>At sea</h3><p>Bound for <b>${esc(v.to.name)}</b> from ${esc(v.from.name)}.</p>` +
          `<p><span class="as-big">${v.left} round${v.left === 1 ? '' : 's'}</span> to go, about · ${v.hexes.length - 1 - v.next} of ${v.hexes.length - 1} hexes ahead · ${rule}</p>` +
          (vo.wind ? `<p class="key">The wind in her hex ${vo.wind.speed < 0.5 ? 'is hardly a breath: a calm' : 'blows ' + `${esc(vo.wind.compass)}-going at ${Math.round(vo.wind.speed)} m/s`}${vo.wind.belt ? `, in the ${esc(belt(vo.wind.belt))}` : ''}.</p>` : '') +
          `<p class="key">She sails each night until she makes her port; aboard, your hero answers what the sea sends (Law 14.5.4.3).</p>`;
        return html;
      }
      /* lying somewhere: goods aboard and ashore at home, a course to set */
      if (vo.stow) {
        const stock = Object.entries(s.town.stock).filter(([, n]) => n > 0);
        html += `<h3>Load and unload <span class="key">at home, with her lying here</span></h3>`;
        html += stock.length ? `<div class="as-dest">${stock.map(([id, n]) => `<div class="row"><span>${esc(D.name('commodity', id))} <span class="key">${n} in store${sh.hold[id] ? `, ${sh.hold[id]} aboard` : ''}</span></span><span><input type="number" min="1" max="${n}" value="1" data-aqty="${esc(id)}"> <button data-aload="${esc(id)}">Aboard</button></span></div>`).join('')}</div>` : '<p class="key">The stockpile is empty.</p>';
        const aboard = Object.entries(sh.hold);
        if (aboard.length) html += aboard.map(([id, n]) => `<div class="row"><span>${esc(D.name('commodity', id))} <span class="key">${n} aboard</span></span><button data-aunload="${esc(id)}" data-n="${n}">All ashore</button></div>`).join('');
      }
      if (vo.port) html += portSide(tb, i);
      if (!vo.aboard) {
        html += `<p class="key">${esc(sh.name)} lies at ${esc(vo.lies ? vo.lies.name : 'sea')}; a course is set where she lies.</p>`;
        return html;
      }
      const dests = V.destinations(vo.lies);
      if (global.Heroes.home(tb, i)) html += `<p class="key">Out of town the purse is all your hero has: the town's coin stays home (Law 3.2.4.1).</p><div class="row"><span>Purse <b>${money(h.purse)}</b> · take <input type="number" min="0" max="${s.town.coin}" value="0" id="as-coin">${esc(R.currency.symbol)}</span><button data-acarry>Into the purse</button></div>`;
      html += `<h3>Set a course</h3><p class="key">Pick a port on the board or below to see the course; she sails tonight. Rounds are on the ${rule}.</p><div class="as-dest">` +
        dests.map((d) => `<div class="row${picked === d.id ? ' on' : ''}"><span><a href="#" data-apick="${esc(d.id)}">${esc(d.name)}</a> <span class="key">${d.rounds} round${d.rounds === 1 ? '' : 's'}, ${d.hexes.length - 1} hex${d.hexes.length === 2 ? '' : 'es'}</span></span><button class="go" data-asail="${esc(d.id)}" ${h.fallen ? 'disabled' : ''}>Sail</button></div>`).join('') + '</div>';
      return html;
    }

    /**
     * Passage on a merchantman (Law 14.5.2A): from a harbour or a dock on the sea,
     * to any port a ship could sail to, the fare a round of the voyage paid before
     * she sails. The fares are Voyages.passageFrom's; "Passage" is a hero move.
     */
    function passageSide(tb, i) {
      const p = V.passageFrom(tb, i), h = hero();
      if (!p) return '';
      const fare = `<span class="key" title="What a merchantman's master asks for each round of the voyage, paid before she sails">${money(p.perRound)} a round</span>`;
      let html = `<h3>Passage <span class="key">on a merchantman, no ship of your own</span></h3>`;
      if (!p.where) return `${html}<p class="key">Passage is bought where a harbour or a dock stands on the sea (Law 14.5.2A), and ${esc(p.here.name)} has neither.</p>`;
      html += `<p>From the ${esc(p.where)} at ${esc(p.here.name)}, ${fare}. ${global.Heroes.home(tb, i) ? 'The town' : 'Your purse'} holds <b>${money(p.coin)}</b>.</p>` +
        `<p class="key">She sails tonight, carries your hero and their pack, and is gone when she makes her port. A fight at sea is fought on her deck (R-163). Rounds are on the example wind rule (P-66).</p>`;
      if (!p.dests.length) return `${html}<p class="key">No course by sea leaves from here: this ${esc(p.where)} is on a river or a lake.</p>`;
      html += '<div class="as-dest">' + p.dests.map((d) => {
        const no = h.fallen ? 'Your hero is down' : p.walked ? 'Today\'s leg is made already (Law 8.4.1)' : p.coin < d.fare ? `The fare is ${money(d.fare)}, and you hold ${money(p.coin)}` : '';
        return `<div class="row${picked === d.id ? ' on' : ''}"><span><a href="#" data-apick="${esc(d.id)}">${esc(d.name)}</a> <span class="key">${d.rounds} round${d.rounds === 1 ? '' : 's'}, ${money(d.fare)}</span></span><button class="go" data-apass="${esc(d.id)}" ${no ? `disabled title="${esc(no)}"` : `title="Buy passage to ${esc(d.name)} for ${money(d.fare)}"`}>Passage</button></div>`;
      }).join('') + '</div>';
      return html;
    }

    /** A wind belt's id in words: westerlies-n is the westerlies of the north. */
    const belt = (id) => String(id).replace(/^trades/, 'trade winds').replace(/-ne$/, ' of the north-east').replace(/-se$/, ' of the south-east').replace(/-n$/, ' of the north').replace(/-s$/, ' of the south').replace(/-/g, ' ');

    /** Ashore at a far port: the quay's market, its prices the engine's own quote. */
    function portSide(tb, i) {
      const mk = V.portMarket(tb, i);
      if (!mk) return '';
      let html = `<h3>The quay at ${esc(mk.name)} <span class="key">purse ${money(mk.purse)}</span></h3>` +
        `<p class="key">Buying and selling ${mk.from === 'hold' ? 'from the hold, with her lying here' : 'from the pack, on your hero\'s back'}. The price is the board's, with the spread on top to buy or off to sell.</p>` +
        '<table class="as-mkt"><tr><th>Good</th><th title="On the quay this round">Board</th><th title="In the hold or the pack">Yours</th><th>Buy</th><th>Sell</th></tr>';
      const row = (r) => `<tr><td>${esc(r.name)}</td><td>${r.seated ? r.stock : '–'}</td><td>${r.carried}</td>` +
        `<td><button data-abuy="${esc(r.id)}" ${(r.stock || !r.seated) && mk.purse >= r.buy ? '' : 'disabled'}>${money(r.buy)}</button></td>` +
        `<td><button data-asell="${esc(r.id)}" ${r.carried ? '' : 'disabled'} title="${r.carried ? `Sell all ${r.carried}` : ''}">${money(r.sell)}</button></td></tr>`;
      const on = mk.rows.filter((r) => r.seated || r.carried), off = mk.rows.filter((r) => !r.seated && !r.carried);
      html += on.length ? on.map(row).join('') : '<tr><td colspan="5" class="key">Nothing is on this ledger yet.</td></tr>';
      html += '</table>';
      if (off.length) html += `<details><summary title="A good gets a line on a market's ledger the first time somebody trades it there; the board rolls its stock then">Other goods, not on this ledger yet (${off.length})</summary><table class="as-mkt">${off.map(row).join('')}</table></details>`;
      return html;
    }

    function act(a) { const ok = ctx.act({ kind: 'hero', ...a }); if (ok) { picked = a.do === 'sail' || a.do === 'passage' ? null : picked; view = null; } draw(); return ok; }

    function draw() {
      if (!isOpen) return;
      const h = hero();
      if (!h || !at()) { close(); return; }
      sheet.innerHTML = `<button class="close" id="as-close" title="Close (Esc or ${spec.key.toUpperCase()})" aria-label="Close">${global.Looks ? global.Looks.icon('close') : '×'}</button>` +
        `<div class="pbody as-wrap"><div class="as-board"></div><div class="as-side">${side()}</div></div>`;
      sheet.querySelector('#as-close').onclick = close;
      layers(at().map).then(() => { if (isOpen) { drawBoard(sheet.querySelector('.as-board')); sail(); } });
      const q = (sel) => sheet.querySelectorAll(sel);
      for (const b of q('[data-acarry]')) b.onclick = () => { const n = sheet.querySelector('#as-coin'); act({ do: 'carry', coin: Number(n && n.value) || 0 }); };
      for (const b of q('[data-ado]')) b.onclick = () => act({ do: b.dataset.ado });
      for (const b of q('[data-asail]')) b.onclick = () => act({ do: 'sail', to: b.dataset.asail });
      for (const b of q('[data-apass]')) b.onclick = () => act({ do: 'passage', to: b.dataset.apass });
      for (const b of q('[data-apick]')) b.onclick = (e) => { e.preventDefault(); picked = b.dataset.apick; view = null; framing = 'course'; draw(); };
      for (const b of q('[data-aload]')) b.onclick = () => { const n = sheet.querySelector(`[data-aqty="${b.dataset.aload}"]`); act({ do: 'load', id: b.dataset.aload, qty: Number(n && n.value) || 1 }); };
      for (const b of q('[data-aunload]')) b.onclick = () => act({ do: 'unload', id: b.dataset.aunload, qty: Number(b.dataset.n) });
      for (const b of q('[data-abuy]')) b.onclick = () => act({ do: 'buy', id: b.dataset.abuy, qty: 1 });
      for (const b of q('[data-asell]')) b.onclick = () => { const mk = V.portMarket(t(), ctx.me()), r = mk && mk.rows.find((x) => x.id === b.dataset.asell); act({ do: 'sell', id: b.dataset.asell, qty: r ? r.carried : 1 }); };
    }

    /**
     * Called whenever the table may have moved (the page's hud). A night that moved
     * the ship starts her sailing on screen; making port opens the sheet on the quay.
     */
    function render() {
      const tb = t(), h = hero();
      if (!tb || !h) { if (isOpen) close(); return; }
      const vo = V.voyageOf(tb, ctx.me());
      const now = { sea: vo && vo.sea ? `${vo.sea.set}:${vo.sea.next}` : null, next: vo && vo.sea ? vo.sea.next : null, port: h.port || null };
      if (last && vo && vo.sea && last.sea && last.sea.split(':')[0] === now.sea.split(':')[0] && now.next > last.next) {
        tween = { from: last.next, to: now.next, start: null };
        if (isOpen) global.requestAnimationFrame(sail);
      }
      const arrived = last && last.sea && !now.sea && now.port && now.port !== last.port;
      last = now;
      if (arrived) { view = null; if (ctx.onArrive) ctx.onArrive(h.port); open(); return; }
      if (isOpen) draw();
    }

    function close() { isOpen = false; sheet.style.display = 'none'; tween = null; }
    function open() { if (!hero() || !at()) return; if (ctx.onOpen) ctx.onOpen(); isOpen = true; view = null; sheet.style.display = 'block'; draw(); }
    function toggle() { if (isOpen) close(); else open(); }

    return { render, open, close, toggle, isOpen: () => isOpen, ready: () => !!(hero() && at()), key: spec.key, el: sheet, pick: (id) => { picked = id; view = null; draw(); }, frame: (f) => { framing = f; view = null; draw(); } };
  }

  global.AtlasSheet = { mount };
})(typeof window !== 'undefined' ? window : globalThis);
