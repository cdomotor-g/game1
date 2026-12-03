/* The Map look: the real Earth is the table, and everything else is dealt onto it.

   Which board is THE map is data, not a choice made here: data/manifest.json
   maps.main (the Earth Atlas). Korvane Reach and anything else in maps.shelved
   is kept and still opens by name in the map viewer, but nothing here shows it.

   The picture is the Atlas's own relief layers (docs/map/layers/<id>/), stacked
   on the plate's pixels exactly as tools/earth/relief.py wrote them, and the
   pins are the board's own settlements at the centre of their hex. The hex
   geometry is read off the plate's field and the grid, the same way the
   layers were drawn: the field is exactly cols hexes wide (fit "field-width"),
   odd rows shifted half a hex, rows centred top to bottom. */
(function (global) {
  'use strict';

  const { el } = global.UI;
  const D = global.GameData;

  function mainMap() {
    const M = (D.raw.manifest && D.raw.manifest.maps) || {};
    const maps = D.raw.maps || [];
    return maps.find((m) => m.id === M.main) || maps.find((m) => (m.rows || []).length && !(M.shelved || []).includes(m.id)) || null;
  }

  function geometry(m) {
    const f = m.plate.field;
    const cols = m.grid.cols, rows = m.grid.rows;
    const w = f.width / cols;
    const r = w / Math.sqrt(3);
    const pitch = 1.5 * r;
    const ox = f.x - w / 4;
    const oy = f.y + (f.height - ((rows - 1) * pitch + 2 * r)) / 2;
    return { W: m.plate.width, H: m.plate.height, centre: (c, row) => [ox + w * (c + 0.5 * (row & 1)) + w / 2, oy + pitch * row + r] };
  }

  /* Layers a reader can turn on over the relief. Each is a file the relief tool
     already wrote; nothing is drawn here. */
  const LAYERS = [
    ['hexes', 'Hexes', 'hexes.svg', true],
    ['lanes', 'Sea lanes', 'lanes.svg', true],
    ['winds', 'Winds', 'winds.svg', false],
    ['airships', 'Airships', 'airships.svg', false],
  ];
  const on = Object.fromEntries(LAYERS.map(([id, , , d]) => [id, d]));
  const view = { s: 0, x: 0, y: 0 };
  let picked = null;

  function stage() {
    const m = mainMap();
    if (!m || !m.plate) return el('div.world-missing', 'No main map is set in data/manifest.json.');
    const g = geometry(m);
    const base = `map/layers/${m.id}/`;
    const reliefFile = m.plate.relief ? 'map/' + m.plate.relief.file : `map/${m.plate.file}`;

    const plate = el('div.world-plate', { style: `width:${g.W}px;height:${g.H}px` }, [
      el('img', { src: reliefFile, alt: `${m.name}: the relief of the real Earth`, draggable: 'false' }),
      ...LAYERS.map(([id, , file]) => el('img', { class: `layer layer-${id}`, src: base + file, alt: '', draggable: 'false', hidden: !on[id] })),
    ]);
    const pins = el('div.world-pins');
    const card = el('div.place-card', { hidden: true });
    const host = el('div.world', [plate, pins, card]);

    const places = (m.settlements || []).map((s) => {
      const [x, y] = g.centre(s.col, s.row);
      const port = global.Gallery.livePorts().find((p) => p.settlement === s.id);
      const pin = el('button.pin', {
        type: 'button', class: `rank-${s.rank}${s.afloat ? ' afloat' : ''}`, title: s.name,
        onclick: (ev) => { ev.stopPropagation(); pick(s, port); },
      }, [el('i'), el('span', s.name)]);
      pins.appendChild(pin);
      return { s, x, y, pin };
    });
    /* Two places in one hex sit side by side rather than on top of each other. */
    const seen = {};
    for (const p of places) {
      const k = `${p.s.col},${p.s.row}`;
      const n = (seen[k] = (seen[k] || 0) + 1) - 1;
      p.dx = n ? (n % 2 ? 1 : -1) * Math.ceil(n / 2) * 26 : 0;
    }

    function place() {
      plate.style.transform = `translate(${view.x}px,${view.y}px) scale(${view.s})`;
      const small = view.s < 0.32;
      for (const p of places) {
        p.pin.style.transform = `translate(${(view.x + p.x * view.s + p.dx).toFixed(1)}px,${(view.y + p.y * view.s).toFixed(1)}px)`;
        p.pin.classList.toggle('quiet', small && p.s.rank !== 'city');
      }
    }
    function fit() {
      const W = host.clientWidth || innerWidth, H = host.clientHeight || innerHeight;
      view.s = Math.max(W / g.W, H / g.H);
      view.x = (W - g.W * view.s) / 2;
      view.y = (H - g.H * view.s) / 2.4;
      clamp(); place();
    }
    function clamp() {
      const W = host.clientWidth, H = host.clientHeight;
      const min = Math.max(W / g.W, H / g.H);
      view.s = Math.min(Math.max(view.s, min), 1.4);
      view.x = Math.min(0, Math.max(W - g.W * view.s, view.x));
      view.y = Math.min(0, Math.max(H - g.H * view.s, view.y));
    }
    function zoom(k, cx, cy) {
      const s0 = view.s;
      view.s *= k; clamp();
      const r = view.s / s0;
      view.x = cx - (cx - view.x) * r; view.y = cy - (cy - view.y) * r;
      clamp(); place();
    }

    function pick(s, port) {
      picked = s.id;
      for (const p of places) p.pin.classList.toggle('on', p.s.id === s.id);
      global.UI.clear(card);
      global.UI.append(card, [
        el('button.x', { type: 'button', 'aria-label': 'Close', onclick: () => { card.hidden = true; picked = null; for (const p of places) p.pin.classList.remove('on'); } }, '×'),
        el('div.k', [global.UI.titleize(s.rank), s.harbour ? ' · harbour' : '', s.afloat ? ' · anchorage' : ''].join('')),
        el('h3', s.name),
        s.note ? el('p', s.note) : null,
        port ? el('button.btn', { type: 'button', onclick: () => global.App.openDetail('port', port.id) }, `${port.name}'s port card`) : null,
        el('p.hexref', `Hex ${s.col}, ${s.row} on ${m.name}`),
      ]);
      card.hidden = false;
    }

    /* Drag to pan, wheel or buttons to zoom. Pointer events, so a finger works. */
    let drag = null;
    host.addEventListener('pointerdown', (e) => { if (e.target.closest('.pin, .place-card, .world-tools')) return; drag = { x: e.clientX, y: e.clientY, vx: view.x, vy: view.y }; host.setPointerCapture(e.pointerId); host.classList.add('dragging'); });
    host.addEventListener('pointermove', (e) => { if (!drag) return; view.x = drag.vx + e.clientX - drag.x; view.y = drag.vy + e.clientY - drag.y; clamp(); place(); });
    const end = () => { drag = null; host.classList.remove('dragging'); };
    host.addEventListener('pointerup', end);
    host.addEventListener('pointercancel', end);
    host.addEventListener('wheel', (e) => { e.preventDefault(); const b = host.getBoundingClientRect(); zoom(e.deltaY < 0 ? 1.15 : 1 / 1.15, e.clientX - b.left, e.clientY - b.top); }, { passive: false });

    const tools = el('div.world-tools', [
      el('div.world-title', [el('b', m.name), el('small', m.subtitle || 'the real Earth, one hex to a time zone')]),
      el('div.layer-toggles', LAYERS.map(([id, label]) => el('button.chip', {
        type: 'button', 'aria-pressed': String(on[id]),
        onclick: (e) => { on[id] = !on[id]; e.currentTarget.setAttribute('aria-pressed', String(on[id])); plate.querySelector(`.layer-${id}`).hidden = !on[id]; },
      }, label))),
      el('div.zoom', [
        el('button', { type: 'button', 'aria-label': 'Zoom in', onclick: () => zoom(1.4, host.clientWidth / 2, host.clientHeight / 2) }, '+'),
        el('button', { type: 'button', 'aria-label': 'Zoom out', onclick: () => zoom(1 / 1.4, host.clientWidth / 2, host.clientHeight / 2) }, '−'),
        el('button', { type: 'button', 'aria-label': 'Fit the map', onclick: fit }, '⤢'),
      ]),
      el('a.btn.small', { href: `map/index.html?map=${encodeURIComponent(m.id)}` }, 'Open the full Atlas'),
    ]);
    host.appendChild(tools);

    const ro = new ResizeObserver(() => { if (!view.s) fit(); else { clamp(); place(); } });
    ro.observe(host);
    requestAnimationFrame(() => { if (!view.s) fit(); else { clamp(); place(); } });
    if (picked) { const s = (m.settlements || []).find((x) => x.id === picked); if (s) pick(s, global.Gallery.livePorts().find((p) => p.settlement === s.id)); }
    return host;
  }

  global.WorldMap = { stage, mainMap };
})(window);
