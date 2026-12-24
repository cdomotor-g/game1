#!/usr/bin/env node
/**
 * The 3D world's tutorial, checked without a browser: data/tutorial.json says
 * only what is true and only what the page can show.
 *
 *  - every Law clause it cites is in the register and not repealed, and every
 *    Almanac heading it links is in the printed book;
 *  - every {{token}} resolves against the bundle (no number typed by hand);
 *  - every step waits for an event the page sends (docs/js/tutorial.js EVENTS),
 *    every call-out names a condition the tutorial knows (WHEN), every box a
 *    step points at is on the page, and every tip the page asks for is written
 *    (and every tip written is asked for);
 *  - the guided day can be played: at a plain start the job, the founding and
 *    the work on the site it asks for are moves the table accepts;
 *  - every call-out condition runs over a whole game without failing, and the
 *    town's sheet is still reachable when the hall is down.
 *
 *   node tools/check-tutorial.mjs
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/bots.js', 'docs/js/worldgame.js', 'docs/js/tutorial.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { Engine: E, GameData: D, Table: T, Bots: B, WorldGame: G, Tutorial: TU } = shim;
const TUT = D.raw.tutorial;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

/* everything in the file that a player reads, with where it is */
const entries = [
  ...TUT.steps.map((x) => [`step ${x.id}`, x]),
  ...TUT.callouts.map((x) => [`call-out ${x.id}`, x]),
  ...Object.entries(TUT.tips).map(([k, x]) => [`tip ${k}`, x]),
  ...TUT.handbook.map((x) => [`handbook ${x.id}`, x]),
  ...TUT.words.map((x) => [`word ${x.term}`, x]),
];
const textsOf = (x) => [x.name, x.title, x.text, x.means, ...(x.body || [])].filter(Boolean);

{ // the Law: every clause cited is printed and standing
  const reg = JSON.parse(readFileSync(join(ROOT, 'docs/book/law-register.json'), 'utf8'));
  const live = new Set();
  for (const p of Object.values(reg.parts)) for (const n of p.nodes) if (!n.rep) live.add(n.num);
  const bad = entries.flatMap(([where, x]) => (x.law || []).filter((c) => !live.has(c)).map((c) => `${where}: Law ${c}`));
  check('every Law clause cited is in the register and not repealed', bad.length === 0, bad.join('; '));
  const cites = entries.reduce((n, [, x]) => n + (x.law || []).length, 0);
  check('the guided day and the call-outs cite the Law', TUT.steps.filter((s) => (s.law || []).length).length >= 8 && TUT.callouts.every((c) => (c.law || []).length), `${cites} citations`);
  const law = readFileSync(join(ROOT, 'docs/book/law.html'), 'utf8');
  const unlinked = [...new Set(entries.flatMap(([, x]) => x.law || []))].filter((c) => !law.includes(`id="s${c}"`));
  check('every clause cited has its anchor in law.html, so the link lands', unlinked.length === 0, unlinked.join(', '));
}
{ // the Almanac: every heading linked is in the printed book
  const book = readFileSync(join(ROOT, 'docs/book/index.html'), 'utf8');
  const bad = entries.filter(([, x]) => x.almanac && !book.includes(`id="${x.almanac}"`)).map(([w, x]) => `${w}: ${x.almanac}`);
  check('every Almanac heading linked is in docs/book/index.html', bad.length === 0, bad.join('; '));
}
{ // no number typed: every token resolves, and no bare figure that the data holds sits beside a rule word
  const bad = [];
  for (const [where, x] of entries) for (const s of textsOf(x)) for (const [, , path] of TU.tokensOf(s)) if (TU.getPath(D.raw, path) === undefined) bad.push(`${where}: {{${path}}}`);
  check('every {{token}} resolves against the bundle', bad.length === 0, bad.join('; '));
  const typed = [];
  for (const [where, x] of entries) for (const s of textsOf(x)) {
    const plain = s.replace(/\{\{[^}]+\}\}/g, '');
    if (/\b(24 rounds|round 24|\d+ unrest|\d+ hours?\b|\d+ food)/i.test(plain)) typed.push(`${where}: "${plain.match(/\b(24 rounds|round 24|\d+ unrest|\d+ hours?\b|\d+ food)/i)[0]}"`);
  }
  check('no rule number is typed where a token belongs', typed.length === 0, typed.join('; '));
}
{ // the page: events it sends, conditions the tutorial knows, boxes that are there, tips both ways
  const page = readFileSync(join(ROOT, 'docs/world/index.html'), 'utf8') + readFileSync(join(ROOT, 'docs/js/transportsheet.js'), 'utf8');
  const badUntil = TUT.steps.flatMap((s) => (s.until || []).filter((u) => !TU.knownEvent(u)).map((u) => `${s.id}: ${u}`));
  check('every step waits for an event the page sends', badUntil.length === 0 && TUT.steps.every((s) => (s.until || []).length), badUntil.join('; '));
  check('the last step can always be passed by a button', (TUT.steps[TUT.steps.length - 1].until || []).includes('next'));
  const badWhen = TUT.callouts.filter((c) => typeof TU.WHEN[c.when] !== 'function').map((c) => `${c.id}: ${c.when}`);
  check('every call-out names a condition the tutorial knows', badWhen.length === 0, badWhen.join('; '));
  const unused = Object.keys(TU.WHEN).filter((w) => !TUT.callouts.some((c) => c.when === w));
  check('every condition the tutorial knows is used by a call-out', unused.length === 0, unused.join(', '));
  const onPage = (sel) => {
    let m;
    if ((m = /^#([\w-]+)$/.exec(sel))) return page.includes(`id="${m[1]}"`);
    if ((m = /^\[data-tip=([\w-]+)\]$/.exec(sel))) return page.includes(`data-tip="${m[1]}"`);
    if ((m = /^\.([\w-]+)$/.exec(sel))) return new RegExp(`class="[^"]*\\b${m[1]}\\b`).test(page);
    return false;
  };
  const targets = [...TUT.steps, ...TUT.callouts].filter((x) => x.target && x.target.dom);
  const badDom = targets.filter((x) => !onPage(x.target.dom)).map((x) => `${x.id}: ${x.target.dom}`);
  check('every box a step or call-out points at is on the page', badDom.length === 0, badDom.join('; '));
  const kinds = ['building', 'site', 'crop', 'stall', 'road', 'tree', 'weeds'];
  const badWorld = [...TUT.steps, ...TUT.callouts].filter((x) => x.target && x.target.world && !kinds.includes(x.target.world.kind)).map((x) => x.id);
  check('every thing in the world a step points at is a kind the world stands up', badWorld.length === 0, badWorld.join(', '));
  const asked = new Set([...page.matchAll(/data-tip="([\w-]+)"/g)].map((m) => m[1]));
  const missing = [...asked].filter((k) => !TUT.tips[k]);
  const idle = Object.keys(TUT.tips).filter((k) => !asked.has(k));
  check('every tip the page asks for is written', missing.length === 0, missing.join(', '));
  check('every tip written is asked for by the page', idle.length === 0, idle.join(', '));
  check('the page mounts the tutorial and has its switch', page.includes('Tutorial.mount(') && page.includes('id="s-tut"') && page.includes('id="b-help"'));
}
{ // the guided day can be played from a plain start
  let played = 0, seeds = 0;
  for (let seed = 1; seed <= 20; seed++) {
    const t = G.replay({ seed, name: 'You', people: 'human', place: 'vale', dayMinutes: 0, bots: G.botsFor('vale', 1, true), moves: [] });
    const tw = t.seats[0].town;
    if (!tw.buildings.some((b) => b.id === 'town-hall')) continue;
    seeds++;
    const job = T.act(t, 0, { kind: 'job', id: 'forage' }).ok || E.jobs(tw).some((j) => j.runnable && T.act(t, 0, { kind: 'job', id: j.recipe.id }).ok);
    const found = T.act(t, 0, { kind: 'found', id: 'hut' }).ok;
    const site = tw.sites.find((s) => s.id === 'hut');
    const work = !!site && (E.remainingEffort(tw) <= 0 || T.act(t, 0, { kind: 'work', site: site.uid, hours: 1 }).ok);
    if (job && found && work) played++;
  }
  check('the guided day\'s job, founding and site work are moves the table accepts', played >= Math.ceil(seeds * 0.8), `${played} of ${seeds} plain starts`);
}
{ // the call-outs over a whole game, and the stake when the hall burns
  const t = T.newTable({ seed: 4, seats: [{ peopleId: 'human', name: 'You', place: 'vale' }, ...G.botsFor('vale', 1, true).map((b) => ({ peopleId: b.people, name: b.name, place: b.place }))] });
  const fired = new Set(), mem = {};
  let threw = '';
  for (let day = 0; day < D.rules.victory.gameLengthRounds + 2 && t.phase === 'actions'; day++) {
    for (let i = 0; i < t.seats.length; i++) {
      B.playDay(T, t, i, () => {});
      const ctx = { D, E, t, s: t.seats[0], tw: t.seats[0].town, game: { seed: 4 }, dayOver: false, glass: 0.1, mem };
      for (const c of TUT.callouts) { try { if (TU.WHEN[c.when](ctx)) fired.add(c.id); } catch (e) { threw = `${c.id}: ${e.message}`; } }
    }
  }
  check('every call-out condition runs over a whole game without failing', !threw, threw);
  check('call-outs speak in a played game', fired.size >= 4, [...fired].join(', '));
  /* Wildfire spares the town hall (P-39), but a Gale can bring it down to a site to repair: take it down by hand */
  const burnt = G.replay({ seed: 105, name: 'You', people: 'human', place: 'vale', dayMinutes: 0, bots: G.botsFor('vale', 1, true), moves: [] });
  { const tw = burnt.seats[0].town, hall = tw.buildings.find((b) => b.id === 'town-hall'); tw.buildings = tw.buildings.filter((b) => b !== hall); tw.sites.push({ uid: hall.uid, id: 'town-hall', points: 1, need: 2, rounds: 0, minRounds: 0, repair: true }); }
  const ctx = { D, E, t: burnt, s: burnt.seats[0], tw: burnt.seats[0].town, game: { seed: 105 }, dayOver: false, glass: null, mem: {} };
  check('a town hall brought down is told, and the page still opens the town\'s sheet from the bar', TU.WHEN.noHall(ctx) && readFileSync(join(ROOT, 'docs/world/index.html'), 'utf8').includes("show({ kind: 'town' })"));
  const again = T.act(burnt, 0, { kind: 'job', id: 'forage' });
  check('with the hall gone the work on the ground can still be done', again.ok);
}
{ // the words a call-out reads are its own: the tutorial fills them, and a filled text has no braces left
  const raw = D.raw;
  const left = entries.flatMap(([w, x]) => textsOf(x).map((s) => [w, TU.fill(s, raw)])).filter(([, s]) => /\{\{|\}\}/.test(s)).map(([w]) => w);
  check('every text fills with nothing left in braces', left.length === 0, left.join(', '));
}

console.log(failed ? `\n${failed} tutorial check(s) failed` : '\nall tutorial checks pass');
process.exit(failed ? 1 : 0);
