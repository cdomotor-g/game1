/* The Quests sheet (Law 15.1): the cards offered to you, the ones you hold and how far each has got,
 * a rumour at the inn, and the story quest's way into the story screen.
 *
 * THE RULES EXIST ONCE. What is shown is Quests.view (docs/js/quests.js); every button is a quest move
 * through the page's act(), greyed with the same words the table would refuse it in (Quests.view's
 * `why`). It never moves the game itself.
 *
 * Mounted by docs/world/index.html:
 *   const quests = QuestSheet.mount(D, { table, me, act, openStory, placeName, busy });
 *   quests.open(); quests.close(); quests.isOpen(); quests.refresh();
 *   quests.news();   // called after every change: says so once when a new card is offered
 */
(function (global) {
  'use strict';

  var CSS = [
    '.qs-dim { position: fixed; inset: 0; z-index: 46; display: none; align-items: center; justify-content: center; background: rgba(26,23,20,.5); padding: 16px; }',
    '.qs-sheet { width: min(600px, 100%); max-height: 88vh; overflow: auto; background: var(--paper); color: var(--ink); border: 2px solid var(--ink); border-top: 8px solid var(--ochre); box-shadow: 0 4px 0 rgba(26,23,20,.35); padding: 12px 16px 14px; font-size: 15px; line-height: 1.45; }',
    '.qs-sheet header { display: flex; align-items: baseline; gap: 10px; margin-bottom: 4px; }',
    '.qs-sheet header h2 { margin: 0; font-size: 21px; flex: 1; }',
    '.qs-sheet header button { padding: 2px 9px; font-size: 18px; line-height: 1; }',
    '.qs-sub { margin: 0 0 8px; font-size: 13px; opacity: .8; }',
    '.qs-h { margin: 14px 0 6px; font-size: 13px; letter-spacing: .04em; text-transform: uppercase; border-bottom: 1px solid var(--fox); padding-bottom: 2px; }',
    '.qs-card { margin: 0 0 10px; padding: 6px 0 6px 10px; border-left: 4px solid var(--ochre); }',
    '.qs-card.held { border-left-color: var(--fox); }',
    '.qs-card.story { border-left-color: var(--oxide); }',
    '.qs-card h3 { margin: 0; font-size: 16px; }',
    '.qs-card h3 small { font-weight: normal; font-size: 12px; opacity: .75; margin-left: 6px; }',
    '.qs-card .qs-hook { margin: 2px 0; font-style: italic; opacity: .85; }',
    '.qs-card p { margin: 2px 0; }',
    '.qs-card .qs-row { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 6px; }',
    '.qs-card .qs-row button { padding: 4px 12px; }',
    '.qs-card .qs-why { font-size: 13px; color: var(--oxide); }',
    '.qs-prog { font-size: 13px; opacity: .85; }',
    '.qs-list { font-size: 14px; margin: 0; padding-left: 18px; }',
    '.qs-sheet details { margin-top: 14px; font-size: 13px; }',
    '.qs-sheet details summary { cursor: pointer; }',
    '.qs-sheet dl { margin: 6px 0 0; } .qs-sheet dt { font-weight: bold; } .qs-sheet dd { margin: 0 0 4px 12px; }',
    '.qs-foot { display: flex; gap: 8px; justify-content: flex-end; margin-top: 10px; flex-wrap: wrap; }',
  ].join('\n');

  var HOW = { notice: 'a notice on your town hall', omen: 'an omen on the road', rumour: 'a rumour at the inn' };
  var HOW_TIP = {
    notice: 'At dawn, a town whose hero holds no quest turns the top quest card as a notice on its town hall. Answer it today: at night it is declined.',
    omen: 'An omen came up on a discovery roll where your hero\'s leg ended.',
    rumour: 'You paid for a round at an inn and heard it.',
  };

  function mount(D, page) {
    var doc = global.document, Q = global.Quests;
    var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
    var style = doc.createElement('style'); style.textContent = CSS; doc.head.appendChild(style);
    var dim = doc.createElement('div'); dim.className = 'qs-dim'; doc.body.appendChild(dim);
    dim.addEventListener('click', function (e) { if (e.target === dim) close(); });
    var seen = {};

    function current() { var t = page.table(); return t && t.quests ? Q.view(t, page.me()) : null; }

    function cardHtml(c, kind) {
      var head = '<h3>' + esc(c.name) + '<small title="The card\'s code, and how hard it is: its complexity is the deeds it is worth">' + esc(c.code) + ' · ' + (c.story ? 'story quest' : 'complexity ' + c.complexity) + (c.minLevel ? ' · level ' + c.minLevel : '') + (c.how ? ' · ' + esc(HOW[c.how]) : '') + '</small></h3>';
      var body = '<p class="qs-hook">' + esc(c.hook) + '</p><p><b>Task.</b> ' + esc(c.task) + '</p><p><b title="What the card pays when it is done. A deed counts toward your hero\'s next level, and scores points too">Pays.</b> ' + esc(c.pays) + '</p>';
      var row = '';
      if (kind === 'offer') {
        row = '<div class="qs-row"><button class="go" data-qs="accept" data-id="' + esc(c.id) + '"' + (c.why ? ' disabled title="' + esc(c.why) + '"' : ' title="Take this card: it sits beside your board until it is done"') + '>Accept</button>' +
          '<button data-qs="decline" data-id="' + esc(c.id) + '" title="Put it on the bottom of the deck for somebody else">Decline</button></div>' +
          (c.why ? '<p class="qs-why">' + esc(c.why) + '</p>' : '');
      } else if (kind === 'held') {
        var hint = c.kind === 'deliver' ? 'Send your trader there with the goods (Markets, then plan a trade), or carry them with your hero. They are handed over the moment they arrive.'
          : c.kind === 'carry' ? 'Your hero takes it up at the first place and hands it over at the second.'
          : c.maze ? 'Walk to the gate beside your town and find the round chamber: looking is free. Your hero must be at home to fight him, needs no torch, and if they fall the card stays yours and you may try again.'
          : c.cave ? 'Your hero needs a lit torch or a lantern. The hero sheet (Y) walks to the cave and stops there, then goes in. If your hero falls, the card stays yours and you may try again.'
          : c.kind === 'slay' ? 'Your hero walks the road (Y, then set out); a monster met on a road out of your town counts.'
          : c.kind === 'cave' ? 'Your hero needs a lit torch or a lantern and a cave on the road (Y).'
          : c.kind === 'lay' ? 'The signpost lays road, a hex at a time, on the road out of your town.'
          : c.kind === 'castle' ? 'Walk to the castle beside your village: the bridge is down and the gate is open.'
          : c.kind === 'ruin' ? 'Follow the road out of your town: the ruined castle is on its hill beside it. Look for the red banner first.'
          : c.kind === 'shepherd' ? c.tip || 'You have read about him, and know the way out of his cave.' : '';
        row = '<p class="qs-prog"><b>So far:</b> ' + esc(c.progress) + '</p>' + (hint ? '<p class="qs-prog">' + esc(hint) + '</p>' : '') + '<div class="qs-row">' +
          (c.story ? '<button class="go" data-qs="story" title="The story screen: the chapter card open now and what it asks of you">Open the story</button>' : '') +
          (c.ways || []).map(function (w) { return '<button class="go" data-qs="way" data-way="' + esc(w.way) + '" data-id="' + esc(c.id) + '"' + (w.why ? ' disabled title="' + esc(w.why) + '"' : '') + '>' + esc(w.name) + '</button>'; }).join('') +
          '<button data-qs="abandon" data-id="' + esc(c.id) + '" title="Give it up: it costs nothing but its deeds, and the card leaves the game">Give up</button></div>' +
          (c.ways || []).map(function (w) { return w.why; }).filter(function (w, k, l) { return w && l.indexOf(w) === k; }).map(function (w) { return '<p class="qs-why">' + esc(w) + '</p>'; }).join('');
      }
      /* the quest's own card beside it, tap for it big (docs/js/cardview.js) */
      var pic = global.CardView ? global.CardView.thumb(D, 'card', c.code, { size: 72 }) : '';
      return '<div class="qs-card ' + kind + (c.story ? ' story' : '') + '">' + (pic ? '<div class="cv-side">' + pic + '</div>' : '') + head + body + row + '</div>';
    }

    function html() {
      var v = current(), t = page.table();
      var h = '<div class="qs-sheet" role="dialog" aria-label="Quests"><header><h2>Quests</h2><button data-qs="close" title="Close (Esc)" aria-label="Close">×</button></header>';
      if (!v) return h + '<p>This game was set without the quest deck. A new game from the start sheet deals it.</p><div class="qs-foot"><button data-qs="close" class="go">Close</button></div></div>';
      h += '<p class="qs-sub">A quest is a card you may take or leave (Law 15.1). ' + v.deck + ' card' + (v.deck === 1 ? '' : 's') + ' left in the deck.</p>';
      h += '<div class="qs-h">Offered to you</div>' + (v.offers.length ? v.offers.map(function (c) { return cardHtml(c, 'offer'); }).join('') : '<p class="qs-prog">Nothing just now. A notice goes up on your town hall at dawn while your hero holds no quest.</p>');
      h += '<div class="qs-h">You hold</div>' + (v.held.length ? v.held.map(function (c) { return cardHtml(c, 'held'); }).join('') : '<p class="qs-prog">No quest.</p>');
      h += '<div class="qs-foot" style="justify-content:flex-start"><button data-qs="rumour"' + (v.rumour.why ? ' disabled title="' + esc(v.rumour.why) + '"' : ' title="Buy a round at the inn where your hero stands and hear a rumour: the top card of the deck"') + '>Hear a rumour (' + v.rumour.coin + D.rules.currency.symbol + ')</button>' + (v.rumour.why ? '<span class="qs-why" style="align-self:center">' + esc(v.rumour.why) + '</span>' : '') + '</div>';
      if (v.done.length || v.gone.length) {
        h += '<div class="qs-h">Finished</div>' + (v.done.length ? '<ul class="qs-list">' + v.done.map(function (c) { return '<li>' + esc(c.name) + ' <small>(' + esc(c.code) + ')</small></li>'; }).join('') + '</ul>' : '<p class="qs-prog">None yet.</p>');
        if (v.gone.length) h += '<p class="qs-prog">Given up or run out of rounds: ' + v.gone.map(function (c) { return esc(c.name); }).join(', ') + '.</p>';
      }
      h += '<details><summary>What the words mean</summary><dl>' +
        '<dt>Notice</dt><dd>' + esc(HOW_TIP.notice) + '</dd>' +
        '<dt>Omen</dt><dd>One of the things a discovery roll can turn up on the road: the top quest card, offered to you.</dd>' +
        '<dt>Rumour</dt><dd>At any inn your hero stands in, pay ' + v.rumour.coin + D.rules.currency.symbol + ' and draw the top quest card.</dd>' +
        '<dt>Deed</dt><dd>A quest done is worth its complexity in deeds toward your hero\'s next level, and every deed scores points as well.</dd>' +
        '<dt>Story quest</dt><dd>A whole campaign, such as Homer\'s Odyssey, played beside your town: you move every figure in it, one chapter card at a time, while your own hero and town play on. Each chapter finished is a deed.</dd>' +
        '<dt>Nearest settlement</dt><dd>The place at the other end of your road.</dd></dl></details>' +
        '<div class="qs-foot"><button data-qs="close" class="go">Close</button></div></div>';
      return h;
    }

    function wire() {
      dim.querySelectorAll('[data-qs]').forEach(function (b) {
        b.onclick = function () {
          var what = b.dataset.qs;
          if (what === 'close') return close();
          if (what === 'story') { close(); if (page.openStory) page.openStory(); return; }
          page.act(what === 'way' ? { kind: 'quest', do: what, id: b.dataset.id, way: b.dataset.way } : { kind: 'quest', do: what, id: b.dataset.id });
          if (what === 'accept' && current() && current().story && page.openStory) { close(); page.openStory(); return; }
          refresh();
        };
      });
    }
    function open() { dim.innerHTML = html(); wire(); dim.style.display = 'flex'; if (global.Looks && global.Looks.sound) global.Looks.sound('open'); }
    function close() { dim.style.display = 'none'; dim.innerHTML = ''; }
    function isOpen() { return dim.style.display === 'flex'; }
    function refresh() { if (isOpen()) { dim.innerHTML = html(); wire(); } }

    /** A card newly offered is news once: the page's toast says so. Returns the words, or null. */
    function news() {
      var v = current();
      if (!v) return null;
      var fresh = v.offers.filter(function (c) { return !seen[c.id + '@' + c.how]; });
      v.offers.forEach(function (c) { seen[c.id + '@' + c.how] = true; });
      if (!fresh.length) return null;
      var c = fresh[0];
      return (c.how === 'notice' ? 'A notice on your town hall: ' : c.how === 'omen' ? 'An omen on the road: ' : 'A rumour: ') + c.name + '. Open Quests (N) to read it.';
    }
    function count() { var v = current(); return v ? v.offers.length : 0; }

    return { open: open, close: close, isOpen: isOpen, refresh: refresh, news: news, count: count, key: 'n' };
  }

  global.QuestSheet = { mount: mount };
})(typeof window !== 'undefined' ? window : this);
