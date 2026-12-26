/*
 * game1 herbarium - the plant cards on the 3D page (P-119, PROPOSED; components.json world.botany,
 * ?botany=on until it is live). The rules are docs/js/botany.js; this is only what a player sees:
 *
 *   near a plant   the prompt says so, and E (or Use) asks what it is: three clues, hardest
 *                  first, and three pictures to choose from. Right first time puts a gold leaf
 *                  on its card. Then the card turns over, and picking it takes the hour.
 *   the herbarium  (key G, or the bar) every plant you hold: use one a day, plant one, and how
 *                  far each part of the world is towards its set.
 *
 * The page hands it what it needs once (create) and calls sheet() for its two panels, wire() when
 * one is drawn, and near() for the prompt. Nothing here is a rule or a number.
 */
(function (global) {
  'use strict';

  const esc = (s) => String(s === undefined || s === null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const src = (() => { const s = global.document && global.document.currentScript && global.document.currentScript.src; return s ? s.replace(/js\/herbarium\.js(\?.*)?$/, '') : '../'; })();
  const cap = (s) => s[0].toUpperCase() + s.slice(1);
  const LEAF = '<svg class="hb-leaf" viewBox="0 0 24 24" aria-label="gold leaf"><path d="M12 22V9M12 2C6 6 4 11 6 16c1 3 4 4 6 4s5-1 6-4c2-5 0-10-6-14Z"/></svg>';

  function create(o) {
    const { D, act, toast, show, cardPic } = o, X = global.Botany, spec = D.raw.components.world.botany, t = () => o.t(), me = () => o.me(), P = () => X.deck().play;
    /* the deck waiting outside the data: its cards are told to the viewer here, so a plant's card opens, turns over and is collected like any other */
    let told = false;
    const tell = () => { told = true; if (!D.raw.plantcards && X.deck()) global.CardView.addDeck(D, 'plant', { ...X.deck().deck, source: 'plantcards' }, X.deck().cards.map((c) => ({ code: c.cardCode, record: { ...c, name: X.species(c.id).name }, name: X.species(c.id).name, built: true, url: `${src}cards/staged/web/${c.cardCode}.svg` })), `${src}cards/staged/web/back-PLT.svg`); };
    const picture = (id) => `${src}cards/staged/art/${id}.jpg`;
    const on = () => { const yes = !!(t() && t().botany && X.deck()); if (yes && !told) tell(); return yes; };
    const bag = () => X.bag(t().seats[me()]);
    let asked = null;   // the plant being named: { id, clue, wrong: [], done, leaf }

    /** The plant in front of the player: near enough, ahead, and one they have no card of before one they have. */
    function near() {
      const v = o.view();
      if (!on() || !v || !v.wildList || v.inside() || v.at() !== X.placeOf(t(), me())) return null;
      const you = v.you, f = v.facing(), found = bag().found;
      let best = null, score = Infinity;
      for (const p of v.wildList()) {
        const dx = p.x - you.x, dz = p.z - you.z, d = Math.hypot(dx, dz), reach = p.sp.kind === 'tree' ? spec.treeM : spec.nearM;
        if (d > reach || d < 0.01) continue;
        const off = Math.acos(Math.max(-1, Math.min(1, (dx * f.x + dz * f.z) / d))) * 180 / Math.PI;
        if (off > spec.wideDeg) continue;
        const s = d + off / 12 + (found.includes(p.sp.id) ? 6 : 0);
        if (s < score) { score = s; best = p; }
      }
      return best && X.cardOf(best.sp.id) ? { kind: 'plant', id: best.sp.id, x: best.x, z: best.z } : null;
    }
    const words = (n) => (bag().found.includes(n.id) ? X.species(n.id).name : 'A plant you do not know yet');

    function ask(id) {
      const have = bag().found.includes(id);
      if (!asked || asked.id !== id) asked = { id, clue: 1, wrong: [], done: have, leaf: have && bag().leaf.includes(id) };
      return asked;
    }

    const planting = (id) => {
      const sp = X.species(id); if (sp.kind === 'weed') return '';
      const why = X.plantWhy(t(), me(), id), f = X.fate(t(), me(), id);
      return `<button data-hb-plant="${esc(id)}" ${why ? 'disabled' : ''} title="${esc(why || (f.grows ? f.wild ? 'It will grow here, and spread as a weed: it is far from home.' : 'It will grow here.' : `It will not live in ${D.raw.flora.zones.find((z) => z.id === f.zone).name} country.`))}">Plant it</button>`;
    };
    const using = (id) => { const why = X.useWhy(t(), me(), id); return `<button class="go" data-hb-use="${esc(id)}" ${why ? 'disabled' : ''} title="${esc(why || '')}">Use it</button>`; };

    /** A plant met: name it, then its card. */
    function plantSheet(id) {
      const a = ask(id), sp = X.species(id), c = X.cardOf(id);
      if (!a.done) {
        return `<h2>What is this plant?</h2><ol class="hb-clues">${c.clues.slice(0, a.clue).map((q) => `<li>${esc(q)}</li>`).join('')}</ol>` +
          `<div class="hb-pick">${X.choices(id, X.placeOf(t(), me())).map((k) => `<button data-hb-guess="${esc(k)}" ${a.wrong.includes(k) ? 'disabled class="no"' : ''} title="Is it this one?"><img src="${esc(picture(k))}" alt="" draggable="false"></button>`).join('')}</div>` +
          `<p>${a.wrong.length ? 'Not that one. Look again: here is another clue.' : 'Look at the plant, read the clue, and tap its picture.'}</p>` +
          `<p>${a.clue < 3 ? '<button data-hb-clue="1">Another clue</button> ' : ''}<button data-hb-tell="1">Tell me</button></p>`;
      }
      const have = bag().found.includes(id), why = have ? null : X.findWhy(t(), me(), id);
      return `<h2>${esc(sp.name)}${a.leaf ? ` ${LEAF}` : ''}</h2>${a.leaf && !have ? '<p><b>Right first time: a gold leaf for your card.</b></p>' : ''}` +
        `<div class="hb-card">${cardPic('plant', id, { size: 210 })}<div><p>${esc(sp.learn)}</p>` +
        (have ? `<p>${using(id)} ${planting(id)}</p>` : `<p><button class="go" data-hb-find="${esc(id)}" ${why ? 'disabled' : ''}>Pick its card (${P().findHours} hour)</button></p>${why ? `<p class="why">${esc(why)}</p>` : ''}`) +
        `</div></div>`;
    }

    /** Everything found: what may be used today, what may be planted, and the sets. */
    function herbariumSheet() {
      const b = bag(), T = t(), used = X.usedToday(T, me()), list = b.found.map((id) => X.cardOf(id).cardCode), sets = D.raw.flora.realms;
      return `<h2>Your herbarium</h2><p>${b.found.length ? `<b>${b.found.length}</b> of ${X.deck().cards.length} plants${b.leaf.length ? `, ${b.leaf.length} with a gold leaf ${LEAF}` : ''}. ` : ''}${used ? `You used ${esc(X.species(b.used.id).name.toLowerCase())} today.` : b.found.length ? 'You may use one today, and you keep its card.' : 'Walk up to a plant and press E to find out what it is.'}</p>` +
        `<div class="hb-sets">${sets.map((r) => { const n = b.found.filter((id) => X.homes(X.species(id)).includes(r.id)).length; return `<span class="${b.sets.includes(r.id) ? 'full' : ''}" title="${P().setOf} plants of ${esc(r.name)} are ${P().setPoints.toLocaleString('en-AU')} points, once"><b>${esc(r.name)}</b> ${b.sets.includes(r.id) ? 'done' : `${n}/${P().setOf}`}</span>`; }).join('')}</div>` +
        b.found.slice().reverse().map((id) => `<div class="row cv-row${b.used && used && b.used.id === id ? ' hb-turned' : ''}">${cardPic('plant', id, { size: 62, list })}<span><b>${esc(X.species(id).name)}</b>${b.leaf.includes(id) ? ` ${LEAF}` : ''}<br>${esc(cap(X.cardOf(id).use))}</span><span class="hb-do">${using(id)} ${planting(id)}</span></div>`).join('');
    }

    const sheet = (what) => (what.kind === 'plant' ? plantSheet(what.id) : what.kind === 'herbarium' ? herbariumSheet() : '');
    function wire(p, what) {
      const each = (k, f) => p.querySelectorAll(`[data-hb-${k}]`).forEach((b) => { b.onclick = () => f(b.getAttribute(`data-hb-${k}`)); });
      const id = what.id, again = () => show({ kind: 'plant', id });
      each('guess', (g) => { if (g === id) { asked.done = true; asked.leaf = !asked.wrong.length; if (asked.leaf && global.Looks) global.Looks.sound('open'); } else { asked.wrong.push(g); asked.clue = Math.min(3, asked.clue + 1); } again(); });
      each('clue', () => { asked.clue = Math.min(3, asked.clue + 1); again(); });
      each('tell', () => { asked.done = true; asked.leaf = false; again(); });
      each('find', (x) => { act({ kind: 'plant', do: 'find', id: x, leaf: !!(asked && asked.id === x && asked.leaf) }); });
      each('use', (x) => act({ kind: 'plant', do: 'use', id: x }));
      each('plant', (x) => act({ kind: 'plant', do: 'plant', id: x }));
    }
    /** What a plant move shows once the table has said yes: the card, found or played. */
    function played(a) { if (a.kind === 'plant' && a.id) global.CardView.meet(D, 'plant', a.id, { how: a.do === 'find' ? 'discover' : 'use', label: a.do === 'plant' ? 'Planted' : a.do === 'use' ? 'Used' : 'Found' }); }

    return { on, near, words, sheet, wire, played, key: spec.key, asked: () => asked };
  }

  global.Herbarium = { create };
})(typeof window !== 'undefined' ? window : globalThis);
