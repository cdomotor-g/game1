#!/usr/bin/env node
/**
 * Lessons in play and the learning record (docs/js/lessonlink.js; #171, #174, #175),
 * checked without a browser, the way tools/check-goals.mjs checks the goals:
 *
 *  - every lesson's `at` is a kind the side sheet opens, and the thing is there,
 *    so every lesson has a fold somewhere;
 *  - every record the game would send fits what the receiving inbox takes
 *    (homeschool docs/game-link.md): the lesson id's shape, the lengths, at most
 *    twenty AC v9.0 codes, and NOTHING else - no name, no place, nothing typed;
 *  - a pass link is read only in the receiving app's own shape, and anything else
 *    that starts #pass= is refused rather than stored;
 *  - the queue holds one record per lesson per day, keeps nothing the inbox would
 *    refuse as too old, and never queues again what was sent;
 *  - a send clears what was taken, keeps what failed for later, and stops
 *    recording when the inbox says the pass is cancelled.
 *
 *   node tools/check-lessons.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const mem = new Map();
const shim = {
  localStorage: { getItem: (k) => (mem.has(k) ? mem.get(k) : null), setItem: (k, v) => mem.set(k, String(v)), removeItem: (k) => mem.delete(k) },
  URLSearchParams,
  navigator: { onLine: true },
};
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/lessonlink.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { GameData: D, Lessons: L } = shim;
const LESSONS = D.raw.lessons.lessons;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

{ // every lesson has a fold
  const bad = [];
  for (const l of LESSONS) {
    for (const [k, v] of Object.entries(l.at || {})) {
      const kind = L.KIND_OF_AT[k];
      if (!kind) bad.push(`${l.id}: at.${k} is no kind the side sheet opens`);
      else if (!D.byId[kind] || !D.byId[kind].get(v)) bad.push(`${l.id}: no ${kind} "${v}"`);
      else if (!L.lessonsAt(kind, v).includes(l)) bad.push(`${l.id}: lessonsAt(${kind}, ${v}) misses it`);
    }
  }
  check(`each of the ${LESSONS.length} lessons opens as a fold on its own thing`, !bad.length, bad.join('; '));
}

{ // what is sent
  const LESSON = /^[a-z0-9]+(-[a-z0-9]+)*$/;
  const CODE = /^AC9[A-Z0-9]{2,20}$/;
  const PASS = 'gp_' + 'A'.repeat(43);
  const bad = [];
  for (const l of LESSONS) {
    const rec = L.recordFor(l, '2026-12-04', D.raw.manifest.version);
    const b = JSON.parse(L.body(rec, PASS));
    const keys = Object.keys(b).sort().join(',');
    if (keys !== 'date,lesson,outcomes,pass,version') bad.push(`${l.id}: sends ${keys}`);
    if (Object.keys(b.lesson).sort().join(',') !== 'id,name,nameIt,see') bad.push(`${l.id}: lesson carries ${Object.keys(b.lesson)}`);
    if (!LESSON.test(b.lesson.id) || b.lesson.id.length > 60) bad.push(`${l.id}: id is not the inbox's shape`);
    if (!b.lesson.name || b.lesson.name.length > 200) bad.push(`${l.id}: name length ${b.lesson.name.length}`);
    if (b.lesson.see.length > 1500 || b.lesson.nameIt.length > 1500) bad.push(`${l.id}: a reading is over 1500 characters`);
    if (b.outcomes.length > 20 || b.outcomes.some((c) => !CODE.test(c))) bad.push(`${l.id}: outcomes ${b.outcomes}`);
    if (b.version.length > 40) bad.push(`${l.id}: version too long`);
    if (!b.outcomes.length) bad.push(`${l.id}: names no AC v9.0 outcome, so its record would link nothing`);
  }
  check('every record fits the inbox, and carries nothing but the lesson, its codes, the date and the version', !bad.length, bad.join('; '));
}

{ // the pass link
  const pass = 'gp_' + 'x_-9'.repeat(10) + 'abc';
  const to = 'https://example.supabase.co/functions/v1/game-inbox';
  const link = `#pass=${encodeURIComponent(pass)}&to=${encodeURIComponent(to)}`;
  const got = L.parsePassHash(link);
  check('a pass link in the receiving app\'s shape is read', got && got.pass === pass && got.to === to);
  check('a section name is not a pass link', L.parsePassHash('#review/P-27') === null && L.parsePassHash('') === null);
  check('a short pass is refused', L.parsePassHash(`#pass=gp_short&to=${encodeURIComponent(to)}`).bad === true);
  check('an inbox that is not https, or not game-inbox, is refused',
    L.parsePassHash(`#pass=${pass}&to=${encodeURIComponent('http://example.supabase.co/functions/v1/game-inbox')}`).bad === true &&
    L.parsePassHash(`#pass=${pass}&to=${encodeURIComponent('https://evil.example/steal')}`).bad === true &&
    L.parsePassHash(`#pass=${pass}`).bad === true);
}

{ // the queue
  const l = LESSONS[0];
  const a = L.recordFor(l, '2026-12-04', 'v');
  let q = L.enqueue([], [], a, '2026-12-04');
  q = L.enqueue(q, [], L.recordFor(l, '2026-12-04', 'v'), '2026-12-04');
  check('one record per lesson per day', q.length === 1);
  q = L.enqueue(q, [], L.recordFor(l, '2026-12-05', 'v'), '2026-12-05');
  check('the same lesson on another day is another record', q.length === 2);
  check('a record already sent is not queued again', L.enqueue([], [a.key], a, '2026-12-04').length === 0);
  const old = L.recordFor(l, '2026-09-01', 'v');
  check(`a record older than ${L.KEEP_DAYS} days is dropped, since the inbox would refuse it`, L.enqueue([old], [], a, '2026-12-04').every((r) => r.key !== old.key));
  check('answers: 200 sent, 401 stop, 400 drop, 429 and no answer retry',
    L.outcomeOf(200) === 'sent' && L.outcomeOf(401) === 'stop' && L.outcomeOf(400) === 'drop' && L.outcomeOf(429) === 'retry' && L.outcomeOf(0) === 'retry' && L.outcomeOf(503) === 'retry');
}

{ // a send, with a fake inbox
  const to = 'https://example.supabase.co/functions/v1/game-inbox';
  const pass = 'gp_' + 'B'.repeat(43);
  mem.clear();
  check('nothing is queued without a pass', L.met(LESSONS[0]) === false && L.queue().length === 0);
  mem.set('game1-learning-pass', JSON.stringify({ pass, to }));

  const calls = [];
  let answer = 0;
  shim.fetch = async (url, init) => { calls.push({ url, body: JSON.parse(init.body) }); if (!answer) throw new Error('offline'); return { status: answer }; };

  answer = 0;
  L.met(LESSONS[0]);
  await new Promise((r) => setTimeout(r, 10));
  check('offline: the record waits', L.queue().length === 1 && calls.length === 1 && calls[0].url === to && calls[0].body.pass === pass);

  answer = 200;
  L.met(LESSONS[1]);
  await new Promise((r) => setTimeout(r, 10));
  await L.send();
  check('online: both are sent and the queue is empty', L.queue().length === 0);
  const sentKeys = JSON.parse(mem.get('game1-learning-sent'));
  check('what was sent is remembered, so it is not sent twice today', sentKeys.length === 2);
  const before = calls.length;
  L.met(LESSONS[0]);
  await new Promise((r) => setTimeout(r, 10));
  check('meeting a lesson again the same day sends nothing', calls.length === before);

  answer = 401;
  L.met(LESSONS[2]);
  await new Promise((r) => setTimeout(r, 10));
  check('a cancelled pass stops recording and forgets the pass and the queue', L.pass() === null && L.queue().length === 0);
  check('nothing about the learner is stored but the pass', [...mem.keys()].every((k) => k.startsWith('game1-learning-')));
}

{ // the 3D world's field book (#172)
  const page = readFileSync(join(ROOT, 'docs/world/index.html'), 'utf8');
  const metIn = (l) => Object.entries(l.at || {}).some(([k, v]) => L.worldLessons(k, v).includes(l));
  const worldKinds = LESSONS.filter((l) => Object.keys(l.at || {}).some((k) => k in L.WORLD_MEETS));
  check(`the world meets each of the ${worldKinds.length} lessons on a building or an event card`, worldKinds.every(metIn),
    worldKinds.filter((l) => !metIn(l)).map((l) => l.id).join(', '));
  const elsewhere = LESSONS.filter((l) => !metIn(l)).map((l) => l.id);
  if (elsewhere.length) console.log(`     (met only in the explorer: ${elsewhere.join(', ')})`);
  check('the world page loads the lesson link and meets lessons through it',
    page.includes('src="../js/lessonlink.js"') && page.includes("meetLessons('building'") && page.includes("meetLessons('event'") && /Lessons\.met\(/.test(page));
  const one = L.writeDown({}, [LESSONS[0], LESSONS[1]], { at: 'Ithaca', round: 3 });
  const two = L.writeDown(one.book, [LESSONS[1], LESSONS[2]], { at: 'Pylos', round: 4 });
  check('the field book writes a lesson down once, where it was first met',
    one.fresh.length === 2 && two.fresh.length === 1 && two.fresh[0] === LESSONS[2] && two.book[LESSONS[1].id].at === 'Ithaca');
  check('the field book keeps the lesson id and where, nothing about the learner',
    Object.values(two.book).every((w) => Object.keys(w).every((k) => k === 'at' || k === 'round')));
}

if (failed) { console.error(`\n${failed} check(s) failed`); process.exit(1); }
console.log('\nLessons in play: the folds, the field book, the pass and the record queue hold.');
