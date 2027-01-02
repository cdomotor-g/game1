/* Lessons in play, and the learning record (docs/design/18-lessons-in-play.md).

   Three things, in the order a lesson travels:

   1. The fold (#171). When the side sheet shows a thing a lesson is attached to
      (data/lessons.json `at`), a *What this teaches* fold is added under it:
      See it, Name it, Go deeper, the legend note when the lesson tells one, and
      the source. Every look opens the same side sheet, so one hook covers the
      Gallery, the Ledger and the Map. Nothing here is typed: the words, the
      codes and the source are read off the bundle.

   2. The pass (#174). A parent's learning-record app makes a pass and a link of
      the form  .../game1/#pass=gp_...&to=https://.../functions/v1/game-inbox .
      Opening it stores the pass and where to send on THIS device and takes both
      out of the address bar at once. A badge then says lessons are being
      recorded, with Stop, which forgets the pass and anything still waiting.
      Nothing else about the learner is stored, because nothing else is known.

   3. The queue (#175). Opening a fold is meeting the lesson. With a pass stored,
      a record is queued - the lesson's id and name, its See it and Name it, its
      curriculum codes, the date, the game's version - one per lesson per day,
      and sent when the device is online. A failed send waits and is tried again;
      401 means the pass was cancelled, so recording stops. Never a name, a place
      or anything typed.

   4. The field book (#172). The 3D world meets a lesson at the building or the
      event card it is attached to (WORLD_MEETS), writes it in its field book the
      first time, at all three depths, and queues it through met() like a fold.

   5. The rest of what a child meets in the 3D world, each made into the same
      record: a lesson at a University or Library bench, a layer dug up, the
      find in it, and a picture book read to its last page. Each reads its words
      and its codes off its own data file (college.json, digs.json, library.json),
      so a new bench, find or book joins by data alone. A find is sent once a
      pass, not once a day: digging up a tenth iron nail teaches nothing new.
      A townsfolk quest (townsfolk.json, P-129, and the one in clockwork.json,
      P-131) is sent when it is finished, and
      a quest with no `learn` block teaches nothing and sends nothing.

   The core (parsing, the queue, what is sent) touches no page and no network,
   so tools/check-lessons.mjs runs it in node. */
(function (global) {
  'use strict';

  const KEY_PASS = 'game1-learning-pass';
  const KEY_QUEUE = 'game1-learning-queue';
  const KEY_SENT = 'game1-learning-sent';
  const KEY_ONCE = 'game1-learning-once';
  const PASS = /^gp_[A-Za-z0-9_-]{43}$/;
  /* The receiving app's inbox: any https address whose path ends in the
     function's own name. The game never carries an address of its own. */
  const INBOX = /^https:\/\/[A-Za-z0-9.-]+(:\d+)?\/functions\/v1\/game-inbox$/;
  /* How long a record may wait offline; the inbox refuses older (homeschool
     docs/game-link.md, OLDEST_DAYS). */
  const KEEP_DAYS = 60;

  /* A lesson's `at` names the thing in data words; the side sheet names it by
     the explorer's kind of record. Only `event` differs. */
  const KIND_OF_AT = { building: 'building', event: 'card', tool: 'tool', commodity: 'commodity', recipe: 'recipe', monster: 'monster', chapter: 'chapter' };

  /* ------------------------------------------------------------ storage */

  const store = {
    get(k, fallback) {
      try { const v = global.localStorage.getItem(k); return v == null ? fallback : JSON.parse(v); } catch (e) { return fallback; }
    },
    set(k, v) {
      try { global.localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* private mode: recording just does not persist */ }
    },
    drop(k) {
      try { global.localStorage.removeItem(k); } catch (e) { /* ignore */ }
    },
  };

  /* ------------------------------------------------------------- the core */

  /** {pass, to} from a location hash, or null if it is not a pass link. */
  function parsePassHash(hash) {
    const h = String(hash || '').replace(/^#/, '');
    if (!/^pass=/.test(h)) return null;
    const q = new URLSearchParams(h);
    const pass = q.get('pass') || '';
    const to = q.get('to') || '';
    if (!PASS.test(pass) || !INBOX.test(to)) return { bad: true };
    return { pass, to };
  }

  /** The local date, YYYY-MM-DD: the day the child played, not the server's. */
  function localDate(d) {
    const z = (n) => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())}`;
  }

  const daysBetween = (a, b) => Math.round((Date.parse(`${b}T00:00:00Z`) - Date.parse(`${a}T00:00:00Z`)) / 86400000);

  /** What the inbox is sent for one lesson on one day, without the pass. */
  function recordFor(lesson, date, version) {
    return {
      key: `${lesson.id}:${date}`,
      lesson: { id: lesson.id, name: lesson.name, see: lesson.see || '', nameIt: lesson.term || '' },
      outcomes: (lesson.outcomes || []).filter((o) => o.framework === 'ac9').map((o) => o.code),
      date,
      version: String(version || '').slice(0, 40),
    };
  }

  /**
   * Add a record to a queue, once per lesson per day, and drop anything too old
   * for the inbox to take. Returns the new queue (the old one is not changed).
   */
  function enqueue(queue, sent, rec, today) {
    const fresh = (r) => daysBetween(r.date, today) <= KEEP_DAYS;
    const q = queue.filter(fresh);
    if (q.some((r) => r.key === rec.key) || sent.includes(rec.key)) return q;
    return q.concat([rec]);
  }

  /** What to do with a record after the inbox answered `status` (0 = no answer). */
  function outcomeOf(status) {
    if (status >= 200 && status < 300) return 'sent';
    if (status === 401) return 'stop';      // the pass is unknown or cancelled
    if (status === 400) return 'drop';      // malformed: sending again will not help
    return 'retry';                         // offline, 429, 403 or the server's trouble
  }

  /** The body the inbox takes (homeschool docs/game-link.md). */
  const body = (rec, pass) => JSON.stringify({ pass, lesson: rec.lesson, outcomes: rec.outcomes, date: rec.date, version: rec.version });

  /* ------------------------------------------------------ the pass, live */

  let sending = false;
  let stoppedByInbox = false;
  const listeners = [];
  const changed = () => listeners.forEach((f) => { try { f(); } catch (e) { /* a badge must not stop a send */ } });

  const pass = () => store.get(KEY_PASS, null);
  const queue = () => store.get(KEY_QUEUE, []);

  function stop(byInbox) {
    store.drop(KEY_PASS);
    store.drop(KEY_QUEUE);
    store.drop(KEY_ONCE);
    stoppedByInbox = !!byInbox;
    changed();
  }

  /** Take a pass link out of the address bar and keep it. Returns what it did. */
  function takePassFromAddress() {
    if (!global.location) return null;
    const got = parsePassHash(global.location.hash);
    if (!got) return null;
    try { global.history.replaceState(null, '', global.location.pathname + global.location.search); } catch (e) { global.location.hash = ''; }
    if (got.bad) return 'bad';
    const had = pass();
    if (!had || had.pass !== got.pass) store.drop(KEY_ONCE);   // a new pass may be another child's record
    store.set(KEY_PASS, { pass: got.pass, to: got.to, since: localDate(new Date()) });
    stoppedByInbox = false;
    changed();
    return 'stored';
  }

  /** A lesson was met: queue it if a pass is stored, then try to send. One marked `once` is queued once a pass. */
  function met(lesson) {
    if (!pass()) return false;
    if (lesson.once) {
      const before = store.get(KEY_ONCE, []);
      if (before.includes(lesson.id)) return false;
      store.set(KEY_ONCE, before.concat([lesson.id]));
    }
    const today = localDate(new Date());
    const version = global.GameData && global.GameData.raw.manifest ? global.GameData.raw.manifest.version : '';
    store.set(KEY_QUEUE, enqueue(queue(), store.get(KEY_SENT, []), recordFor(lesson, today, version), today));
    changed();
    send();
    return true;
  }

  /** Send what is waiting, one at a time, oldest first. */
  async function send() {
    const p = pass();
    if (sending || !p || typeof global.fetch !== 'function') return;
    if (global.navigator && global.navigator.onLine === false) return;
    sending = true;
    try {
      for (const rec of queue()) {
        let status = 0;
        try {
          const res = await global.fetch(p.to, { method: 'POST', headers: { 'content-type': 'application/json' }, body: body(rec, p.pass) });
          status = res.status;
        } catch (e) { status = 0; }
        const what = outcomeOf(status);
        if (what === 'stop') { stop(true); return; }
        if (what === 'retry') break;
        store.set(KEY_QUEUE, queue().filter((r) => r.key !== rec.key));
        if (what === 'sent') {
          const today = localDate(new Date());
          const sent = store.get(KEY_SENT, []).filter((k) => daysBetween(k.slice(-10), today) <= KEEP_DAYS);
          store.set(KEY_SENT, sent.concat([rec.key]));
        }
        changed();
      }
    } finally {
      sending = false;
    }
  }

  /* ------------------------------------------------------------ the page */

  /** The lessons attached to one record in the side sheet. */
  function lessonsAt(kind, id) {
    const all = (global.GameData && global.GameData.raw.lessons && global.GameData.raw.lessons.lessons) || [];
    return all.filter((l) => Object.entries(l.at || {}).some(([k, v]) => KIND_OF_AT[k] === kind && v === id));
  }

  /* Where the 3D world meets a lesson (#172): opening a building you have
     walked up to, and the event card your town draws. The world's field book
     writes a lesson down the first time it is met; met() queues it for the
     learning record every time, and the queue keeps one a day. A lesson on a
     job (a recipe) is met at the building the job is done in. A lesson on a
     thing the world never shows (a tool) is met in the explorer. */
  const WORLD_MEETS = { building: 'building', event: 'card' };

  /** The lessons the 3D world meets at one thing, named in data words (building, event). */
  function worldLessons(atKind, id) {
    if (!WORLD_MEETS[atKind]) return [];
    const list = lessonsAt(WORLD_MEETS[atKind], id);
    if (atKind !== 'building') return list;
    const R = global.GameData.raw.recipes, jobs = ((R && R.recipes) || []).filter((r) => r.site && r.site.building === id);
    return list.concat(...jobs.map((r) => lessonsAt('recipe', r.id)));
  }

  /* ------------------------------- the rest of the world's lessons (5) */

  /** A lesson at a University or Library bench (data/college.json `lessons`). */
  const benchLesson = (l) => ({ id: `college-${l.id}`, name: l.name, see: l.see, term: l.term, outcomes: l.outcomes });

  /** What a dig itself teaches (data/digs.json `lesson`). */
  const digLesson = (digs) => ({ id: digs.lesson.id, name: digs.lesson.name, see: digs.lesson.seeIt, term: digs.lesson.nameIt, outcomes: digs.lesson.outcomes });

  /** One find, with the layer it lay in; null for one with no real history behind it. Review numbers are ours, not a reader's. */
  function findLesson(digs, id, layerId) {
    const f = digs.finds.find((x) => x.id === id), y = digs.layers.find((x) => x.id === layerId);
    if (!f || !y || !(f.outcomes || []).length) return null;
    return { id: `find-${f.id}`, name: `Dig find: ${f.name}`, see: f.note.replace(/\s*\(P-\d+\)/g, ''), term: `Dug up in the game's ${y.name} (${y.era}), ${y.depthM} m down.`, outcomes: f.outcomes, once: true };
  }

  /** A picture book read to its last page (data/library.json `books`). */
  /** A townsfolk quest finished (data/townsfolk.json `learn`): null for one that was only an adventure. */
  const questLesson = (job) => (job && job.learn ? { id: `quest-${job.id}`, name: `Quest: ${job.name}`, see: job.learn.see, term: job.learn.term, outcomes: job.learn.outcomes.map((code) => ({ framework: 'ac9', code })) } : null);
  const bookLesson = (b) => ({ id: `book-${b.id}`, name: `Read: ${b.name}, ${b.sub}`, see: `Read to its last page: a picture book of ${b.pages.length} pages. ${b.retold}`, term: `${b.lesson.title}: ${b.lesson.text}`, outcomes: b.outcomes });

  /** Write lessons into a field book the first time: { book, fresh }. Touches nothing. */
  function writeDown(book, lessons, where) {
    const next = Object.assign({}, book || {}), fresh = [];
    for (const l of lessons) if (!next[l.id]) { next[l.id] = where; fresh.push(l); }
    return { book: next, fresh };
  }

  /** The *What this teaches* fold for one lesson. */
  function fold(lesson) {
    const { el } = global.UI;
    const raw = global.GameData.raw.lessons;
    const fw = new Map((raw.frameworks || []).map((f) => [f.id, f]));
    const subject = (raw.subjects || []).find((s) => s.id === lesson.subject);
    const d = el('details.lesson', [
      el('summary', [el('span.lesson-kicker', 'What this teaches'), el('b', lesson.name), subject ? el('small', subject.name) : null]),
      el('dl.lesson-readings', [
        el('dt', { title: 'What a child can see happen at the table' }, 'See it'), el('dd', lesson.see),
        el('dt', { title: 'The word for it, and what the word means' }, 'Name it'), el('dd', lesson.term),
        el('dt', { title: 'The real history or science behind it, with its source' }, 'Go deeper'), el('dd', lesson.deeper),
      ]),
      lesson.legend ? el('p.lesson-legend', [el('b', 'A legend. '), lesson.legendNote]) : null,
      el('p.lesson-source', [el('b', 'Source: '), lesson.source, lesson.credit ? ` (${lesson.credit})` : '']),
      (lesson.outcomes || []).length ? el('p.lesson-codes', [
        el('span', { title: 'Curriculum outcomes this lesson touches' }, 'Curriculum: '),
        ...lesson.outcomes.map((o) => el('code', { title: (fw.get(o.framework) || {}).name || o.framework }, o.code)),
      ]) : null,
      el('p.lesson-rec', { hidden: true }),
    ]);
    const note = d.querySelector('.lesson-rec');
    d.addEventListener('toggle', () => {
      if (!d.open) return;
      if (met(lesson)) { note.hidden = false; note.textContent = 'Added to the learning record.'; }
    });
    return d;
  }

  /** Add a fold for every lesson attached to what the side sheet shows. */
  function addFolds(host, kind, id) {
    const list = lessonsAt(kind, id);
    if (!list.length || !global.UI) return;
    host.appendChild(global.UI.el('section.lessons', list.map(fold)));
  }

  /* The badge: on while a pass is stored, with Stop; says so if the inbox
     cancelled it. */
  function badge() {
    if (typeof document === 'undefined' || !document.body) return;
    let b = document.getElementById('learning-badge');
    const p = pass();
    if (!p && !stoppedByInbox) { if (b) b.remove(); return; }
    if (!b) { b = document.createElement('div'); b.id = 'learning-badge'; b.setAttribute('role', 'status'); document.body.appendChild(b); }
    const { el } = global.UI;
    b.replaceChildren();
    if (p) {
      const waiting = queue().length;
      b.append(
        el('span', { title: 'Lessons you open here are sent to your family\'s learning record as drafts for a parent to approve. Only the lesson is sent: never a name.' },
          `📖 Lessons are being recorded${waiting ? ` · ${waiting} waiting to send` : ''}`),
        el('button', { type: 'button', onclick: () => { if (global.confirm('Stop recording lessons on this device? The pass is forgotten here; a parent can make a new one.')) stop(false); } }, 'Stop'),
      );
    } else {
      b.append(el('span', 'The learning-record pass was cancelled, so lessons are no longer recorded.'),
        el('button', { type: 'button', onclick: () => { stoppedByInbox = false; badge(); } }, 'OK'));
    }
  }

  const Lessons = { parsePassHash, recordFor, enqueue, outcomeOf, localDate, body, lessonsAt, KIND_OF_AT, KEEP_DAYS, WORLD_MEETS, worldLessons, benchLesson, digLesson, findLesson, bookLesson, questLesson, writeDown, takePassFromAddress, met, send, stop, pass, queue, addFolds, fold, onChange: (f) => listeners.push(f) };
  global.Lessons = Lessons;

  /* Run at load, before app.js reads the address: a pass link must never be
     read as a section name, and must leave the address bar at once. */
  if (typeof document !== 'undefined') {
    takePassFromAddress();
    listeners.push(badge);
    const ready = () => { badge(); send(); };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ready); else ready();
    global.addEventListener('online', send);
    global.setInterval(send, 5 * 60 * 1000);
  }
})(typeof window !== 'undefined' ? window : globalThis);
