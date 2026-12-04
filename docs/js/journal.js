/* The journal (GOOD-TO-GREAT 8.2, Learn as you go): the first time you, or your trader, reach a
 * real place, the maps' own notes about it show once; the journal keeps every note met.
 *
 * Every word is read off the Earth boards through docs/js/learn.js - nothing is typed here. It
 * only reads the game: it never makes a move, and nothing in it is a rule. What it remembers is
 * kept in this browser, like the field book, so a note met in one game is not shown again in the
 * next.
 *
 * Mounted by docs/world/index.html:
 *   const journal = Journal.mount(D, { placeName, round, busy });
 *   journal.reach(placeId, 'you' | 'trader');   // the page calls it; shows the new notes once
 *   journal.open(); journal.close(); journal.isOpen();
 */
(function (global) {
  'use strict';

  var KEY = 'game1.world.journal';
  var CSS = [
    '.jr-dim { position: fixed; inset: 0; z-index: 46; display: none; align-items: center; justify-content: center; background: rgba(26,23,20,.5); padding: 16px; }',
    '.jr-sheet { width: min(560px, 100%); max-height: 86vh; overflow: auto; background: var(--paper); color: var(--ink); border: 2px solid var(--ink); border-top: 8px solid var(--ochre); box-shadow: 0 4px 0 rgba(26,23,20,.35); padding: 12px 16px 14px; font-size: 15px; line-height: 1.45; }',
    '.jr-sheet header { display: flex; align-items: baseline; gap: 10px; margin-bottom: 4px; }',
    '.jr-sheet header h2 { margin: 0; font-size: 21px; flex: 1; }',
    '.jr-sheet header button { padding: 2px 9px; font-size: 18px; line-height: 1; }',
    '.jr-sheet .jr-sub { margin: 0 0 8px; font-size: 13px; opacity: .8; }',
    '.jr-note { margin: 0 0 10px; padding: 0 0 0 10px; border-left: 3px solid var(--fox); }',
    '.jr-note h3 { margin: 0; font-size: 16px; }',
    '.jr-note h3 small { font-weight: normal; font-size: 12px; opacity: .75; margin-left: 6px; }',
    '.jr-note p { margin: 2px 0 0; }',
    '.jr-note.lesson { border-left-color: var(--ochre); }',
    '.jr-note.place { border-left-color: var(--oxide); }',
    '.jr-place { margin: 14px 0 6px; font-size: 13px; letter-spacing: .04em; text-transform: uppercase; border-bottom: 1px solid var(--fox); padding-bottom: 2px; }',
    '.jr-sheet details { margin-top: 14px; font-size: 13px; }',
    '.jr-sheet details summary { cursor: pointer; }',
    '.jr-sheet .jr-row { display: flex; gap: 8px; justify-content: flex-end; margin-top: 10px; flex-wrap: wrap; }',
    '.jr-sheet .jr-row button { padding: 4px 12px; }',
    '.jr-sheet .jr-key { font-size: 12px; opacity: .8; }',
    /* a phone's bar is full already: there the journal is opened from Settings, and from an arrival */
    '@media (max-width: 700px) { #b-journal { display: none; } }',
  ].join('\n');

  function mount(D, page) {
    var doc = global.document, L = global.Learn;
    var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
    var style = doc.createElement('style'); style.textContent = CSS; doc.head.appendChild(style);
    var dim = doc.createElement('div'); dim.className = 'jr-dim'; doc.body.appendChild(dim);
    dim.addEventListener('click', function (e) { if (e.target === dim) close(); });

    var all = L.places(D, global.GroundIndex || []);
    var byId = {}; all.forEach(function (p) { byId[p.id] = p; });
    var KINDS = { place: 'the place', lesson: 'a lesson', region: 'the region' };
    var KIND_TIPS = { place: 'What the map says about this place itself', lesson: 'A fact about the planet that is true right here', region: 'What the map says about the country around it' };

    function load() { try { var j = JSON.parse(global.localStorage.getItem(KEY) || 'null'); if (j && j.notes && j.places) return j; } catch (e) { /* nothing kept */ } return { notes: {}, places: {}, order: [] }; }
    var book = load();
    book.order = book.order || [];
    function keep() { try { global.localStorage.setItem(KEY, JSON.stringify(book)); } catch (e) { /* the journal lasts as long as the tab */ } }

    var queue = [], showing = null, timer = 0;

    /** You, or your trader, reached a place: the notes not met before show once, and go in the journal. */
    function reach(id, who) {
      if (!id || book.places[id] || !byId[id]) return false;
      var p = byId[id], round = page.round ? page.round() : null;
      var fresh = L.notesAt(D, p.earth, id).filter(function (n) { return !book.notes[n.key]; });
      book.places[id] = { who: who, round: round };
      book.order.push(id);
      fresh.forEach(function (n) { book.notes[n.key] = { at: id, round: round }; });
      keep();
      if (fresh.length) { queue.push({ id: id, who: who, notes: fresh }); next(); }
      return fresh.length > 0;
    }

    function noteHtml(n) {
      return '<div class="jr-note ' + n.kind + '"><h3>' + esc(n.title) + '<small title="' + esc(KIND_TIPS[n.kind]) + '">' + esc(KINDS[n.kind]) + ', from ' + esc(n.mapName) + '</small></h3><p>' + esc(n.text) + '</p></div>';
    }

    /** One arrival at a time, and never over the night or the start sheet. */
    function next() {
      clearTimeout(timer);
      if (showing || !queue.length) return;
      if (page.busy && page.busy()) { timer = setTimeout(next, 500); return; }
      showing = queue.shift();
      var name = page.placeName(showing.id);
      dim.innerHTML = '<div class="jr-sheet" role="dialog" aria-label="A new place"><header><h2>' + (showing.who === 'trader' ? 'Your trader reaches ' : 'You reach ') + esc(name) + '</h2><button data-jr="close" title="Close (Esc)" aria-label="Close">×</button></header>' +
        '<p class="jr-sub">' + (showing.who === 'trader' ? 'Your trader writes home about a real place on the Earth.' : 'A real place on the Earth.') + ' This goes in your journal (J).</p>' +
        showing.notes.map(noteHtml).join('') +
        '<div class="jr-row"><button data-jr="book">Open the journal</button><button data-jr="close" class="go">Carry on</button></div></div>';
      wire();
      dim.style.display = 'flex';
      if (global.Looks && global.Looks.sound) global.Looks.sound('open');
    }

    function journalHtml() {
      var met = Object.keys(book.notes).length, reached = book.order.length;
      var html = '<div class="jr-sheet" role="dialog" aria-label="Journal"><header><h2>Journal</h2><button data-jr="close" title="Close (Esc)" aria-label="Close">×</button></header>' +
        '<p class="jr-sub">Every note the maps have given you, under the place where you first met it. ' + reached + ' of ' + all.length + ' real places reached; ' + met + ' note' + (met === 1 ? '' : 's') + ' met. Look round a port from Settings, or send your trader, to reach more.</p>';
      if (!reached) html += '<p>Nothing yet: your first place goes in when the game begins.</p>';
      book.order.forEach(function (id) {
        var p = book.places[id], notes = [];
        Object.keys(book.notes).forEach(function (k) { if (book.notes[k].at === id) notes.push(k); });
        var shown = byId[id] ? L.notesAt(D, byId[id].earth, id).filter(function (n) { return notes.indexOf(n.key) >= 0; }) : [];
        html += '<div class="jr-place">' + esc(page.placeName(id)) + (p.who === 'trader' ? ' · by your trader' : '') + (p.round ? ' · round ' + p.round : '') + '</div>' +
          (shown.length ? shown.map(noteHtml).join('') : '<p class="jr-key">Nothing new here: what the maps say about it was already in the journal.</p>');
      });
      var want = L.wanting(D, global.GroundIndex || []);
      html += '<details><summary title="So that a note can be written for each">Places still waiting for a note of their own (' + want.length + ')</summary>' +
        '<p class="jr-key">These have only their region\'s note so far. A note is written in the map\'s own data, never on this page, and every reader meets it from then on.</p>' +
        '<p>' + want.map(function (p) { return esc(p.name); }).join(' · ') + '</p></details>' +
        '<div class="jr-row"><button data-jr="close" class="go">Close</button></div></div>';
      return html;
    }

    function wire() {
      dim.querySelectorAll('[data-jr]').forEach(function (b) {
        b.onclick = function () { if (b.dataset.jr === 'book') open(); else close(); };
      });
    }
    function open() { showing = null; clearTimeout(timer); dim.innerHTML = journalHtml(); wire(); dim.style.display = 'flex'; dim.dataset.view = 'journal'; }
    function close() { dim.style.display = 'none'; dim.innerHTML = ''; delete dim.dataset.view; showing = null; next(); }
    function isOpen() { return dim.style.display === 'flex'; }

    return { reach: reach, open: open, close: close, isOpen: isOpen, met: function () { return JSON.parse(JSON.stringify(book)); } };
  }

  global.Journal = { mount: mount, KEY: KEY };
})(typeof window !== 'undefined' ? window : this);
