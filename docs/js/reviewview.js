/* The Review section: Addendum I, one finding or proposal at a time.

   Reviewers cite these by number - "R-63", "P-27" - so the whole section is
   built for getting from a number to its text: a box that takes "p27", a list
   that filters by kind and state, and a reading pane whose every R-nn and P-nn
   is a link. The text is docs/data/review.js, written from docs/review/*.md by
   tools/build-review.mjs; nothing in it is typed here. */
(function (global) {
  'use strict';

  const { el } = global.UI;
  const R = global.GAME_REVIEW || { chapters: [], entries: [] };
  const byId = new Map(R.entries.map((e) => [e.id, e]));
  const STATES = [
    ['open', 'Open', 'Nobody has decided yet'],
    ['proposed', 'Proposed', 'A fix is written and waiting for a decision'],
    ['corrected', 'Corrected', 'The rules were changed; the note stays so readers know what moved'],
    ['adopted', 'Adopted', 'The proposal became the rule'],
    ['declined', 'Not adopted', 'Decided against'],
  ];
  const stateName = Object.fromEntries(STATES.map(([k, n]) => [k, n]));
  const stateHelp = Object.fromEntries(STATES.map(([k, , h]) => [k, h]));
  const state = { kind: 'all', status: 'all', current: null };

  /** "p27", "P 27", "R-5" -> "P-27", "R-05", or null. */
  function normalise(q) {
    const m = String(q || '').trim().match(/^([RP])\s*-?\s*(\d{1,3})$/i);
    if (!m) return null;
    const k = m[1].toUpperCase();
    const n = m[2].padStart(2, '0');
    return byId.has(`${k}-${n}`) ? `${k}-${n}` : byId.has(`${k}-${m[2]}`) ? `${k}-${m[2]}` : null;
  }

  const badge = (e) => el('span', { class: `rv-state s-${e.statusKey}`, title: stateHelp[e.statusKey] || '' }, stateName[e.statusKey] || e.status || '—');

  function reader(e) {
    if (!e) {
      return el('div.rv-read.rv-empty', [
        el('h3', 'Pick a number'),
        el('p', 'A finding (R) is something a careful reading of the rules found wrong, unclear or open to abuse. A proposal (P) is a written fix for one or more findings, waiting for a decision until it is adopted.'),
        el('p', 'Type a number such as P27 into the box, or pick one from the list.'),
      ]);
    }
    const chapter = R.chapters.find((c) => c.id === e.chapter);
    const links = (label, ids) => (ids && ids.length ? el('p.rv-links', [el('b', label + ' '), ...ids.flatMap((id, i) => [i ? ', ' : '', el('a', { href: `#review/${id}` }, id)])]) : null);
    return el('article.rv-read', [
      el('div.rv-kicker', [e.kind === 'finding' ? 'Finding' : 'Proposal', chapter ? ` · ${chapter.title}` : '']),
      el('h3', [el('span.rv-no', e.id), ' ', e.title]),
      el('div.rv-meta', [
        badge(e),
        e.severity ? el('span.rv-sev', { title: 'How bad it is for a table' }, e.severity) : null,
        e.amends ? el('span.rv-where', e.amends) : null,
      ]),
      e.where ? el('p.rv-wherel', [el('b', 'Where '), el('span', { html: linkLaw(e.where) })]) : null,
      el('div.rv-body', { html: e.html }),
      links(e.kind === 'proposal' ? 'Answers' : 'Mentions', e.kind === 'proposal' ? e.answers : e.mentions),
      links('Cited by', e.citedBy),
      el('p.rv-src', ['From the review, chapter ', chapter ? chapter.title : e.chapter, '. ', el('a', { href: 'book/index.html', target: '_blank', rel: 'noopener' }, 'Read it in the Almanac')]),
    ]);
  }

  /* The Where line is plain text; its Law numbers become links like the body's. */
  function linkLaw(s) {
    const esc = s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    return esc.replace(/\bLaw ((?:\d+\.)*\d+[A-Z]?)/g, (m, n) => `<a href="book/law.html#s${n}" target="_blank" rel="noopener">${m}</a>`)
      .replace(/(, |; )((?:\d+\.)+\d+[A-Z]?)/g, (m, sep, n) => `${sep}<a href="book/law.html#s${n}" target="_blank" rel="noopener">${n}</a>`);
  }

  function view(query, id) {
    if (id) state.current = id;
    const want = normalise(query);
    if (want) state.current = want;
    const q = want ? '' : String(query || '').toLowerCase();
    const list = R.entries.filter((e) =>
      (state.kind === 'all' || e.kind === state.kind) &&
      (state.status === 'all' || e.statusKey === state.status) &&
      (!q || (e.id + ' ' + e.title + ' ' + e.text + ' ' + e.severity).toLowerCase().includes(q)));
    const current = byId.get(state.current);
    const count = (k) => R.entries.filter((e) => (state.kind === 'all' || e.kind === state.kind) && e.statusKey === k).length;

    const go = el('form.rv-go', { onsubmit: (ev) => { ev.preventDefault(); const v = normalise(ev.target.elements.no.value); const msg = ev.target.querySelector('.rv-msg'); if (v) { location.hash = `review/${v}`; } else msg.textContent = 'No such number'; } }, [
      el('label', { for: 'rv-no' }, 'Go to'),
      el('input#rv-no', { name: 'no', type: 'text', placeholder: 'P27', autocomplete: 'off', inputmode: 'text', 'aria-label': 'A finding or proposal number, like R63 or P27' }),
      el('button.btn.small', { type: 'submit' }, 'Open'),
      el('span.rv-msg', { role: 'status' }),
    ]);

    return el('div.review', [
      el('header.rv-head', [
        el('h2', 'Review'),
        el('p', `What an adversarial reading of the rules found: ${R.entries.filter((e) => e.kind === 'finding').length} findings (R) and ${R.entries.filter((e) => e.kind === 'proposal').length} proposals (P). When a reviewer cites a number, this is where it lives.`),
        go,
      ]),
      el('div.chips', [
        ...[['all', 'Everything'], ['finding', 'Findings (R)'], ['proposal', 'Proposals (P)']].map(([k, label]) =>
          el('button.chip', { type: 'button', 'aria-pressed': String(state.kind === k), onclick: () => { state.kind = k; global.App.render(); } }, label)),
        el('span.chip-gap'),
        el('button.chip', { type: 'button', 'aria-pressed': String(state.status === 'all'), onclick: () => { state.status = 'all'; global.App.render(); } }, 'Any state'),
        ...STATES.map(([k, name, help]) => count(k) ? el('button.chip', { type: 'button', title: help, 'aria-pressed': String(state.status === k), onclick: () => { state.status = k; global.App.render(); } }, `${name} ${count(k)}`) : null),
      ]),
      el('div.rv-split', [
        el('ol.rv-list', list.length ? list.map((e) => el('li', el('a', { href: `#review/${e.id}`, class: e.id === state.current ? 'on' : '', 'aria-current': e.id === state.current ? 'true' : null }, [
          el('span.rv-no', e.id), el('span.rv-t', e.title), badge(e),
        ]))) : el('li.empty', 'Nothing matches.')),
        reader(current),
      ]),
    ]);
  }

  /* Search across the review for the global search box. */
  function search(query) {
    const want = normalise(query);
    if (want) return [byId.get(want)];
    const q = String(query || '').toLowerCase();
    if (q.length < 3) return [];
    return R.entries.filter((e) => (e.id + ' ' + e.title + ' ' + e.text).toLowerCase().includes(q));
  }

  global.ReviewView = { view, search, normalise, state, byId };
})(window);
