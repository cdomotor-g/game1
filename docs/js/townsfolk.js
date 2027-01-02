/*
 * game1 townsfolk - people in your town with jobs to give, and how the jobs grow a hero, played by the table
 * (Law 15.1, P-129: only at a table set with `townsfolk: true` and heroes).
 * Everything it knows is in data/townsfolk.json; docs/js/folksheet.js and docs/js/world.js draw it.
 *
 * You talk to a person, take the job or walk away, do its steps in order and are paid. One job in
 * hand, one finished a day. A wrong answer costs nothing: it says what does not fit, and after three
 * tries the person shows how they would do it. Each finished job marks its kind, and the marks grow
 * that kind's trait; danger and the long story also give free points for any trait.
 *
 * A seat keeps `seat.folk`: { done: { job: { round, how } }, job: { id, step, st, carry, pay } | null,
 * lastDone, marks: { kind: n }, points, spent, scouts, last }, all plain data. Its dice are its own,
 * numbered off the table's seed, so a game replays the same.
 *
 * Moves (through Table.act, kind `folk`):
 *   take {job} / drop             take a job somebody offers, or give up the one in hand
 *   step {...}                    answer the step in hand: n, left + right, pick, with, cell, place, lit, who, how
 *   grow {stat}                   spend free points on a trait
 *
 * No DOM. Read by docs/js/table.js, docs/js/battle.js, docs/js/raids.js, the 3D page and tools/check-townsfolk.mjs.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const E = global.Engine;
  const C = () => D.raw.townsfolk;
  const on = (t) => !!(t && t.townsfolk && t.heroes && C());
  /* The long story of the abandoned castle is in data/clockwork.json, and is offered only at a table that has it (docs/js/clockwork.js, P-131). */
  const clockJob = () => (D.raw.clockwork ? D.raw.clockwork.job : null);
  const jobOf = (id) => C().jobs.find((j) => j.id === id) || (clockJob() && clockJob().id === id ? clockJob() : undefined);
  const personOf = (id) => C().people.find((p) => p.id === id);
  const fill = (text, by) => String(text).replace(/\{(\w+)\}/g, (x, k) => (by[k] === undefined ? x : by[k]));
  const fresh = () => ({ done: {}, job: null, lastDone: 0, marks: {}, points: 0, spent: 0, scouts: 0, last: null });
  const bag = (seat) => (seat.folk = seat.folk || fresh());
  const held = (seat) => seat.folk || fresh();
  const say = (town, round, kind, text) => { town.log.push({ round, kind, text }); return kind !== 'bad'; };
  const sym = () => D.raw.rules.currency.symbol;
  const placeName = (id) => (D.raw.places.places.find((p) => p.id === id) || { name: id }).name;

  /** A number in [0, 1) that is the same every time for the same table, seat and words. */
  function chance(t, i, ...words) {
    let a = 2166136261 >>> 0;
    for (const ch of `${t.seed}|folk|${i}|${words.join('|')}`) { a ^= ch.charCodeAt(0); a = Math.imul(a, 16777619) >>> 0; }
    a = (a + 0x6d2b79f5) >>> 0;
    let x = Math.imul(a ^ (a >>> 15), 1 | a);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  }

  /* ------------------------------------------------------------ purse and store */

  const purseOf = (seat) => (seat.resident && !seat.mayor ? { get: () => seat.resident.purse, add: (n) => { seat.resident.purse += n; }, name: 'purse' } : { get: () => seat.town.coin, add: (n) => { seat.town.coin += n; }, name: 'chest' });
  const goodsText = (goods) => Object.entries(goods || {}).map(([k, n]) => `${n} ${D.name('commodity', k).toLowerCase()}`);

  /* ------------------------------------------------------------ the people */

  /** The job a person would speak of next: the first of theirs not done; null when both are. */
  const nextOf = (seat, p, t) => jobsOf(t, p).map(jobOf).find((j) => !held(seat).done[j.id]) || null;
  /** What a person has to ask, in order: the castle in the woods comes second of Barnaby's, once he knows you. */
  const withClock = (t) => !!(global.Clockwork && global.Clockwork.on(t));
  const jobsOf = (t, p) => (withClock(t) && clockJob().giver === p.id ? [p.jobs[0], clockJob().id, ...p.jobs.slice(1)] : p.jobs);
  /** Whether the hero can talk in the town now, or the words for why not. */
  function away(t, i) {
    const h = t.seats[i].hero, W = C().words;
    if (!h) return W.table;
    if (h.fallen || h.health <= 0) return fill(W.down, { hero: h.name });
    if (!global.Heroes.home(t, i) || h.with || h.sea || h.port) return fill(W.away, { hero: h.name });
    return null;
  }

  /** What seat i sees of everybody, changing nothing; null at a table without them. */
  function view(t, i) {
    if (!on(t) || !t.seats[i].hero) return null;
    const seat = t.seats[i], f = held(seat), hand = f.job && jobOf(f.job.id);
    const people = C().people.map((p) => {
      const job = nextOf(seat, p, t);
      const mine = !!hand && hand.giver === p.id;
      const hear = hand && !!hearing(t, i, p.id);
      return { ...p, state: mine ? 'busy' : !job ? 'done' : 'offer', job: mine ? hand : job, hear };
    });
    return { people, hand: hand ? { job: hand, step: stepView(t, i), index: f.job.step, of: hand.steps.length } : null, growth: growth(t, i), last: f.last, away: away(t, i), today: f.lastDone === t.round, doneCount: Object.keys(f.done).length, all: C().jobs.length + (withClock(t) ? 1 : 0) };
  }

  /* ------------------------------------------------------------ growing */

  const kindsOf = (kind) => (kind === 'saga' ? [] : [kind]);
  /** How many rises `n` marks of one kind have bought, and the mark the next comes at. */
  const risesAt = (n) => C().growth.marksAt.filter((m) => n >= m).length;
  /** What the next free rise costs in points: dearer each time. */
  const costOf = (spent) => { const c = C().growth.pointCosts; return c[Math.min(spent, c.length - 1)]; };
  const ceiling = () => D.raw.components.board.track.to;

  function raise(h, stat, by, from, round) {
    if (h.box[stat] + by > ceiling()) return false;
    h.box[stat] += by;
    if (stat !== 'burden') h[stat] += by;
    (h.grown = h.grown || []).push({ stat, by, from, round });
    return true;
  }

  /** How the hero has grown by jobs, for the sheet. */
  function growth(t, i) {
    const seat = t.seats[i], h = seat.hero, f = held(seat), G = C().growth;
    const grown = (h && h.grown) || [];
    return {
      kinds: Object.entries(G.kinds).map(([id, k]) => {
        const n = f.marks[id] || 0, rises = risesAt(n), next = G.marksAt[rises] || null, from = rises ? G.marksAt[rises - 1] : 0;
        return { id, ...k, marks: n, rises, next, from, statName: G.stats[k.stat].name };
      }),
      points: f.points, cost: costOf(f.spent),
      stats: Object.entries(G.stats).map(([id, s]) => ({ id, ...s, now: h ? h.box[id] : 0, grown: grown.filter((x) => x.stat === id).reduce((n, x) => n + x.by, 0), can: !!h && f.points >= costOf(f.spent) && h.box[id] + s.by <= ceiling() })),
      level: h ? h.level : 0, deeds: h ? h.deeds : 0,
    };
  }

  /** A mark beside a kind of job, and the rise it may buy. Raids mark danger too (docs/js/raids.js). Returns the words of any rise. */
  function mark(t, i, kind, n = 1) {
    if (!on(t)) return [];
    const seat = t.seats[i], h = seat.hero, f = bag(seat), k = C().growth.kinds[kind], W = C().words, out = [];
    if (!k || !h) return out;
    const before = risesAt(f.marks[kind] || 0);
    f.marks[kind] = (f.marks[kind] || 0) + n;
    for (let r = before; r < risesAt(f.marks[kind]); r++) {
      if (!raise(h, k.stat, k.by, kind, t.round)) continue;
      const text = fill(W.rise, { hero: h.name, stat: C().growth.stats[k.stat].name.toLowerCase(), by: k.by, from: k.name.toLowerCase() });
      say(seat.town, t.round, 'good', text); out.push(text);
    }
    return out;
  }

  /** Deeds to the hero (Law 16.2), and only to the hero: a neighbour's errand puts nothing on the score. */
  function deeds(t, i, n) {
    const s = t.seats[i], h = s.hero;
    if (!h || !(n > 0)) return;
    const before = h.level, { record, milestones } = E.addDeeds({ level: h.level, deeds: h.deeds }, n);
    h.level = record.level; h.deeds = record.deeds;
    h.owed.push(...milestones);
    say(s.town, t.round, 'good', `${h.name} earns ${n} deed${n === 1 ? '' : 's'}${h.level > before ? ` and rises to level ${h.level}` : ''} (${h.deeds} toward the next).`);
  }

  /* ------------------------------------------------------------ the steps */

  const stepOf = (seat) => { const j = held(seat).job; return j ? jobOf(j.id).steps[j.step] : null; };
  /** The step in hand when it is listening to people and this one has something to tell. */
  function hearing(t, i, who) {
    const s = stepOf(t.seats[i]);
    return s && s.kind === 'hear' ? s.who.find((w) => w.id === who && !held(t.seats[i]).job.st.heard.includes(who)) || null : null;
  }
  /** How likely a test is, and in words. */
  function odds(h, test, late = 0) {
    const die = C().rules.testDie, p = Math.max(0, Math.min(1, (die - (test.target + late - h[test.stat]) + 1) / die));
    return { p, words: C().rules.chanceWords.find(([at]) => p >= at)[1], stat: C().growth.stats[test.stat].name.toLowerCase() };
  }

  /** What a step starts with. */
  function begin(t, i, job, n) {
    const s = job.steps[n], st = { tries: 0 };
    if (!s) return st;
    if (s.kind === 'scales') Object.assign(st, { mix: 0, weighed: [] });
    if (s.kind === 'ferry') Object.assign(st, { bank: { fox: 0, hen: 0, barley: 0 }, boat: 0, trips: 0 });
    if (s.kind === 'map' || s.kind === 'lamps') st.n = 0;
    if (s.kind === 'hear' || s.kind === 'sides') st.heard = [];
    if (s.kind === 'look') { st.at = Math.floor(chance(t, i, job.id, 'hides', t.round) * s.places.length); st.looked = []; }
    if (s.kind === 'go') st.to = global.Quests.nearestOf(t, i);
    return st;
  }

  const lightSack = (t, i, job, s, st) => Math.floor(chance(t, i, job.id, 'light', st.mix) * s.sacks);
  /** The sacks that could still be the light one, by what the scales have shown. */
  const suspects = (s, st) => Array.from({ length: s.sacks }, (x, k) => k).filter((k) => st.weighed.every((w) => (w.tip === 0 ? !w.left.includes(k) && !w.right.includes(k) : w.tip < 0 ? w.left.includes(k) : w.right.includes(k))));

  /** The step in hand as the sheet draws it: the data's own words, where it has got to, and help once it is due. */
  function stepView(t, i) {
    const seat = t.seats[i], h = seat.hero, hand = held(seat).job, s = stepOf(seat);
    if (!s) return null;
    const st = hand.st, by = { place: st.to ? placeName(st.to) : '', hero: h.name };
    const v = { kind: s.kind, ask: fill(s.ask || '', by), tries: st.tries, said: hand.said || null, help: st.tries >= C().rules.helpAfter && s.help ? s.help : null };
    if (s.kind === 'number') Object.assign(v, { from: s.from, to: s.to, unit: s.unit, give: s.give || null, have: s.give ? seat.town.stock[s.give] || 0 : null });
    if (s.kind === 'scales') Object.assign(v, { sacks: s.sacks, weighed: st.weighed });
    if (s.kind === 'ferry') Object.assign(v, { bank: { ...st.bank }, boat: st.boat, trips: st.trips });
    if (s.kind === 'map') Object.assign(v, { ask: s.finds[st.n].ask, note: s.ask, cols: s.cols, rows: s.rows, marks: s.marks, n: st.n, of: s.finds.length, found: s.finds.slice(0, st.n).map((f) => f.at) });
    if (s.kind === 'lamps') Object.assign(v, { worth: s.worth, number: s.numbers[st.n], n: st.n, of: s.numbers.length });
    if (s.kind === 'hear') Object.assign(v, { who: s.who.map((w) => ({ id: w.id, name: personOf(w.id).name, heard: st.heard.includes(w.id), note: st.heard.includes(w.id) ? w.note : null })) });
    if (s.kind === 'sides') Object.assign(v, { who: s.sides.map((w) => ({ id: w.id, name: w.name, heard: st.heard.includes(w.id), line: st.heard.includes(w.id) ? w.line : null })) });
    if (s.kind === 'deduce') Object.assign(v, { places: s.places.map((p) => ({ id: p.id, name: p.name })), notes: jobOf(hand.id).steps.filter((x) => x.kind === 'hear').flatMap((x) => x.who.map((w) => w.note)) });
    if (s.kind === 'look') { const at = s.places[st.at]; Object.assign(v, { places: s.places.map((p) => ({ id: p.id, name: p.name, looked: st.looked.includes(p.id) })), clue: fill(s.clue, { clue: at.clue }), help: v.help ? fill(s.help, { dir: at.id, name: at.name }) : null }); }
    if (s.kind === 'tell') v.lines = s.lines;
    if (s.kind === 'clock') v.part = s.part;
    if (s.know) v.know = s.know;
    if (s.kind === 'tally') v.places = s.places.map((p) => ({ id: p.id, name: p.name, n: p.n }));
    if (s.kind === 'go' || s.kind === 'back') { v.to = st.to || null; v.place = by.place; v.there = s.kind === 'back' ? global.Heroes.home(t, i) : h.at === st.to && !h.road && !h.with; }
    if (s.kind === 'choose') v.options = s.options.map((o) => ({ id: o.id, label: o.label, cost: o.coin < 0 ? -o.coin : 0, odds: o.test ? odds(h, o.test, hand.carry.late || 0) : null }));
    if (s.kind === 'beast') {
      const m = D.raw.monsters.monsters.find((x) => x.id === s.monster), c = s.drive.cost || {};
      Object.assign(v, { monster: m, fight: { label: s.fightLabel, note: s.fightNote, hero: { health: h.health, strength: h.strength } }, drive: { label: s.drive.label, note: s.drive.costNote, odds: odds(h, s.drive.test), can: Object.entries(c).every(([k, n]) => (seat.town.stock[k] || 0) >= n) }, on: !!(h.battle && h.battle.site.kind === 'job'), tired: st.tried === t.round });
    }
    return v;
  }

  /* ------------------------------------------------------------ getting on with it */

  function add(hand, coin, goods) {
    hand.pay.coin += coin || 0;
    for (const [k, n] of Object.entries(goods || {})) hand.pay.goods[k] = (hand.pay.goods[k] || 0) + n;
  }
  /** On to the next step, or the job is done. `said` is what the sheet shows above the next step. */
  function on2(t, i, said) {
    const seat = t.seats[i], f = bag(seat), hand = f.job, job = jobOf(hand.id);
    if (said) say(seat.town, t.round, 'good', said);
    hand.step += 1; hand.said = said || null;
    if (hand.step >= job.steps.length) return finish(t, i);
    hand.st = begin(t, i, job, hand.step);
    return true;
  }

  function finish(t, i) {
    const seat = t.seats[i], f = bag(seat), hand = f.job, job = jobOf(hand.id), W = C().words, purse = purseOf(seat), h = seat.hero;
    add(hand, job.pay.coin, job.pay.goods);
    if (hand.carry.best && job.bestPay) add(hand, job.bestPay.coin);
    f.job = null; f.lastDone = t.round; f.done[job.id] = { round: t.round, how: hand.how || null };
    say(seat.town, t.round, 'good', fill(W.done, { job: job.name }));
    purse.add(hand.pay.coin);
    for (const [k, n] of Object.entries(hand.pay.goods)) E.give(seat.town, k, n);
    const got = [hand.pay.coin ? `${hand.pay.coin}${sym()} ${hand.pay.coin > 0 ? 'into' : 'out of'} your ${purse.name}` : '', ...goodsText(hand.pay.goods)].filter(Boolean);
    if (got.length) say(seat.town, t.round, 'good', `${personOf(job.giver).name}: ${got.join(', ')}.`);
    if (job.scouts) f.scouts = t.round;
    const before = h.level;
    deeds(t, i, job.difficulty);
    const rises = kindsOf(job.kind).flatMap((k) => mark(t, i, k));
    if (job.points) { f.points += job.points; say(seat.town, t.round, 'good', fill(W.points, { n: job.points, points: job.points === 1 ? 'point' : 'points' })); }
    f.last = { job: job.id, round: t.round, said: hand.said, best: !!(hand.carry.best && job.bestPay), coin: hand.pay.coin, goods: hand.pay.goods, deeds: job.difficulty, level: h.level > before ? h.level : 0, kind: job.kind, rises, points: job.points || 0 };
    return true;
  }

  const STEPS = {
    number(t, i, a, s, hand, no) {
      const n = Number(a.n), seat = t.seats[i];
      if (!Number.isInteger(n) || n < s.from || n > s.to) return no(`Choose a number from ${s.from} to ${s.to}.`, false);
      if (n !== s.answer) return no(n < s.answer ? s.low : s.high);
      if (s.give) {
        if ((seat.town.stock[s.give] || 0) < n) return no(`That is the right number, but the town store holds only ${seat.town.stock[s.give] || 0} ${D.name('commodity', s.give).toLowerCase()}. Come back when it has ${n}.`, false);
        E.take(seat.town, s.give, n);
      }
      return on2(t, i, `${n} ${s.unit}: just right.`);
    },
    scales(t, i, a, s, hand, no) {
      const st = hand.st, job = jobOf(hand.id), light = lightSack(t, i, job, s, st);
      const fine = (list) => Array.isArray(list) && list.every((k) => Number.isInteger(k) && k >= 0 && k < s.sacks) && new Set(list).size === list.length;
      if (a.pick !== undefined) {
        const k = Number(a.pick);
        if (!(Number.isInteger(k) && k >= 0 && k < s.sacks)) return no('Point to one of the sacks.', false);
        if (k !== light) { st.mix += 1; st.weighed = []; return no(s.wrong); }
        const proved = suspects(s, st);
        if (proved.length === 1 && st.weighed.length <= s.best) hand.carry.best = true;
        return on2(t, i, `Sack ${k + 1} is full of straw!`);
      }
      if (!fine(a.left) || !fine(a.right) || !a.left.length || !a.right.length || a.left.some((k) => a.right.includes(k))) return no('Put at least one sack on each side.', false);
      const weight = (list) => list.length * 10 - (list.includes(light) ? 1 : 0), L = weight(a.left), R = weight(a.right);
      if (a.left.length !== a.right.length) return no('With more sacks on one side, that side goes down whatever is in them. Put the same number on each.', false);
      const tip = L === R ? 0 : L < R ? -1 : 1;
      st.weighed.push({ left: a.left.slice(), right: a.right.slice(), tip });
      hand.said = tip === 0 ? 'The scales stay level.' : `The ${tip < 0 ? 'left' : 'right'} side goes up.`;
      if (st.weighed.length > C().rules.helpAfter) st.tries = Math.max(st.tries, C().rules.helpAfter);
      return true;
    },
    ferry(t, i, a, s, hand, no) {
      const st = hand.st, w = a.with || null, other = 1 - st.boat;
      if (w && !(w in st.bank)) return no('Wick takes the fox, the hen, the barley, or nothing.', false);
      if (w && st.bank[w] !== st.boat) return no('That is on the other bank.', false);
      if (w) st.bank[w] = other;
      const left = st.boat; st.boat = other; st.trips += 1;
      const alone = (x, y) => st.bank[x] === left && st.bank[y] === left;
      const eaten = alone('fox', 'hen') ? 'fox' : alone('hen', 'barley') ? 'hen' : null;
      if (eaten) { const tries = st.tries; hand.st = begin(t, i, jobOf(hand.id), hand.step); hand.st.tries = tries; return no(s.eaten[eaten]); }
      if (Object.values(st.bank).every((b) => b === 1) && st.boat === 1) { if (st.trips <= s.best) hand.carry.best = true; return on2(t, i, `All three are over, in ${st.trips} crossings.`); }
      hand.said = w ? `Wick rows across with the ${w}.` : 'Wick rows back on his own.';
      return true;
    },
    map(t, i, a, s, hand, no) {
      const st = hand.st, f = s.finds[st.n], cell = String(a.cell || '');
      if (!s.cols.includes(cell[0]) || !(Number(cell.slice(1)) >= 1 && Number(cell.slice(1)) <= s.rows)) return no('Tap a square on the map.', false);
      if (cell !== f.at) return no(fill(s.wrong, { cell }));
      st.n += 1; st.tries = 0;
      if (st.n >= s.finds.length) return on2(t, i, f.words);
      hand.said = f.words; return true;
    },
    look(t, i, a, s, hand, no) {
      const st = hand.st, p = s.places.find((x) => x.id === a.place);
      if (!p) return no('Look behind something.', false);
      if (s.places[st.at] === p) return on2(t, i, fill(s.found, { name: p.name }));
      if (!st.looked.includes(p.id)) st.looked.push(p.id);
      return no(fill(s.empty, { name: p.name }));
    },
    lamps(t, i, a, s, hand, no) {
      const st = hand.st, lit = Array.isArray(a.lit) ? a.lit.map(Boolean) : [];
      if (lit.length !== s.worth.length) return no('Light the lamps, then send.', false);
      const sum = s.worth.reduce((n, w, k) => n + (lit[k] ? w : 0), 0), want = s.numbers[st.n];
      if (sum !== want) return no(fill(s.wrong, { sum }));
      st.n += 1; st.tries = 0;
      const said = `${want} sent: ${s.worth.filter((w, k) => lit[k]).join(' + ')}. Far away a light blinks back, "${want}".`;
      if (st.n >= s.numbers.length) return on2(t, i, said);
      hand.said = said; return true;
    },
    hear(t, i, a, s, hand, no) {
      const w = s.who.find((x) => x.id === a.who);
      if (!w) return no(s.know ? 'They know nothing about it.' : 'They were asleep all night.', false);
      if (!hand.st.heard.includes(w.id)) hand.st.heard.push(w.id);
      say(t.seats[i].town, t.round, 'good', `${personOf(w.id).name}: ${w.line}`);
      if (hand.st.heard.length >= s.who.length) return on2(t, i, null);
      hand.said = null; return true;
    },
    sides(t, i, a, s, hand, no) {
      const w = s.sides.find((x) => x.id === a.who);
      if (!w) {
        if (hand.st.heard.length < s.sides.length) return no('There is more to hear first.', false);
        return on2(t, i, null);
      }
      if (!hand.st.heard.includes(w.id)) hand.st.heard.push(w.id);
      return true;
    },
    deduce(t, i, a, s, hand, no) {
      const p = s.places.find((x) => x.id === a.place);
      if (!p) return no('Choose somewhere to look.', false);
      return p.right ? on2(t, i, null) : no(p.no);
    },
    tell(t, i, a, s) { if (s.gives && global.Clockwork) global.Clockwork.give(t, i, s.gives); return on2(t, i, null); },
    clock(t, i, a, s, hand, no) { return global.Clockwork && global.Clockwork.did(t.seats[i], s.part) ? on2(t, i, s.said) : no(s.ask, false); },
    tally(t, i, a, s, hand, no) {
      const p = s.places.find((x) => x.id === a.place);
      if (!p) return no('Choose somewhere to stand.', false);
      let at = chance(t, i, hand.id, 'boat', t.round) * s.places.reduce((n, x) => n + x.n, 0);
      const where = s.places.find((x) => (at -= x.n) < 0) || s.places[0];
      const name = where.name.replace(/^The/, 'the');
      if (where !== p) hand.carry.late = s.late;
      return on2(t, i, fill(where === p ? s.right : s.wrong, { name }));
    },
    go(t, i, a, s, hand, no) {
      const h = t.seats[i].hero, to = hand.st.to;
      if (!to || (h.at === to && !h.road && !h.with)) return on2(t, i, fill(s.there, { place: to ? placeName(to) : 'the edge of town' }));
      return no(`${h.name} is not at ${placeName(to)} yet.`, false);
    },
    back(t, i, a, s, hand, no) { return global.Heroes.home(t, i) ? on2(t, i, null) : no(`${t.seats[i].hero.name} is not home yet.`, false); },
    choose(t, i, a, s, hand, no) {
      const seat = t.seats[i], h = seat.hero, o = s.options.find((x) => x.id === a.pick);
      if (!o) return no('Choose one of them.', false);
      if (o.coin < 0 && purseOf(seat).get() < -o.coin) return no(`That takes ${-o.coin}${sym()}, and your ${purseOf(seat).name} holds ${purseOf(seat).get()}.`, false);
      hand.how = o.id;
      if (o.test) {
        const die = 1 + Math.floor(chance(t, i, hand.id, o.id, t.round) * C().rules.testDie), sum = die + h[o.test.stat], won = sum >= o.test.target + (hand.carry.late || 0);
        say(seat.town, t.round, won ? 'good' : 'bad', `${h.name} rolls ${die} and adds ${h[o.test.stat]} ${C().growth.stats[o.test.stat].name.toLowerCase()}: ${sum}.`);
        if (!won) {
          hand.how = `${o.id}, and it went wrong`;
          if (o.failHurt && h.health > 1) h.health = Math.max(1, h.health - o.failHurt);
          add(hand, o.failCoin, o.failGoods);
          return on2(t, i, o.failWords);
        }
      }
      add(hand, o.coin, o.goods);
      return on2(t, i, o.words);
    },
    beast(t, i, a, s, hand, no, gap) {
      const seat = t.seats[i], h = seat.hero;
      if (h.battle) return no(`${h.name} is in a fight already.`, false);
      if (hand.st.tried === t.round) return no(`${h.name} has had enough for one day. Try again tomorrow.`, false);
      const m = D.raw.monsters.monsters.find((x) => x.id === s.monster);
      if (a.how === 'fight') {
        hand.st.tried = t.round; hand.said = null;
        return global.Battles.begin(t, i, { card: m, name: m.name, strength: m.strength, armour: m.armour || 0, pace: m.pace, health: m.health, wounds: 0, lair: null }, { kind: 'job', job: hand.id, where: s.where, won: s.won, lost: s.lost }, gap);
      }
      if (a.how !== 'drive') return no('Fight it, or drive it off.', false);
      const cost = Object.entries(s.drive.cost || {});
      if (cost.some(([k, n]) => (seat.town.stock[k] || 0) < n)) return no(`The town store is short: that takes ${goodsText(s.drive.cost).join(', ')}.`, false);
      for (const [k, n] of cost) E.take(seat.town, k, n);
      hand.st.tried = t.round;
      const die = 1 + Math.floor(chance(t, i, hand.id, 'drive', t.round) * C().rules.testDie), sum = die + h[s.drive.test.stat];
      if (sum < s.drive.test.target) return no(s.drive.failWords);
      hand.how = 'driven off'; add(hand, s.drive.coin);
      return on2(t, i, s.drive.words);
    },
  };

  /** The beast of a job is beaten (docs/js/battle.js slay). */
  function slain(t, i, b) {
    if (!on(t) || b.site.kind !== 'job') return;
    const f = bag(t.seats[i]);
    if (!f.job || f.job.id !== b.site.job) return;
    f.job.how = 'fought'; on2(t, i, b.site.won);
  }

  /** A hero with a box for the next town hands it over on getting there, and tells the carter on getting home: looked for after any move and at dawn. */
  function check(t) {
    if (!on(t)) return;
    t.seats.forEach((seat, i) => {
      const s = seat.hero && !seat.computer && stepOf(seat);
      /* What was done in the castle in the woods counts as soon as it is done, and what was done before the job was taken counts too. */
      for (let c = s; c && c.kind === 'clock' && global.Clockwork && global.Clockwork.did(seat, c.part); c = stepOf(seat)) on2(t, i, c.said);
      if (s && s.kind === 'go' && seat.hero.health > 0) { const v = stepView(t, i); if (v.there) on2(t, i, fill(s.there, { place: v.place })); }
    });
  }

  /* ------------------------------------------------------------ the moves */

  const MOVES = {
    take(t, i, a, bad) {
      const seat = t.seats[i], f = bag(seat), W = C().words, j = jobOf(a.job), not = away(t, i);
      if (!j) return bad(`Nobody has a job called ${a.job}.`);
      if (not) return bad(not);
      if (f.job) return bad(fill(W.full, { job: jobOf(f.job.id).name }));
      if (f.lastDone === t.round) return bad(W.tomorrow);
      if (nextOf(seat, personOf(j.giver), t) !== j) return bad(f.done[j.id] ? 'That job is done.' : `${personOf(j.giver).name} has something else to ask first.`);
      f.job = { id: j.id, step: 0, st: {}, carry: {}, pay: { coin: 0, goods: {} }, said: null, how: null, since: t.round };
      f.job.st = begin(t, i, j, 0);
      return say(seat.town, t.round, 'good', fill(W.took, { hero: seat.hero.name, job: j.name }));
    },
    drop(t, i, a, bad) {
      const seat = t.seats[i], f = bag(seat);
      if (!f.job) return bad('No job in hand.');
      if (seat.hero.battle && seat.hero.battle.site.kind === 'job') return bad('Finish the fight first, or run.');
      const name = jobOf(f.job.id).name; f.job = null;
      return say(seat.town, t.round, 'good', fill(C().words.gaveUp, { hero: seat.hero.name, job: name }));
    },
    step(t, i, a, bad, gap) {
      const seat = t.seats[i], hand = bag(seat).job, s = stepOf(seat);
      if (!s) return bad('No job in hand.');
      const not = ['go', 'back', 'clock'].includes(s.kind) ? null : away(t, i);
      if (not) return bad(not);
      const no = (text, counts = true) => { if (counts) hand.st.tries += 1; hand.said = text; return bad(text); };
      return STEPS[s.kind](t, i, a, s, hand, no, gap);
    },
    grow(t, i, a, bad) {
      const seat = t.seats[i], h = seat.hero, f = bag(seat), g = C().growth.stats[a.stat], W = C().words;
      if (!g) return bad(`A trait is one of: ${Object.keys(C().growth.stats).join(', ')}.`);
      const cost = costOf(f.spent);
      if (f.points < cost) return bad(`The next rise costs ${cost} free point${cost === 1 ? '' : 's'}, and you have ${f.points}.`);
      if (!raise(h, a.stat, g.by, 'points', t.round)) return bad(`That would take ${g.name.toLowerCase()} past ${ceiling()}; choose again.`);
      f.points -= cost; f.spent += 1;
      return say(seat.town, t.round, 'good', fill(W.spent, { hero: h.name, stat: g.name.toLowerCase(), by: g.by }));
    },
  };

  function act(t, i, a, gap = () => {}) {
    const seat = t.seats[i], bad = (text) => say(seat.town, t.round, 'bad', text);
    if (!on(t)) return bad(C() ? C().words.table : 'No townsfolk at this table.');
    if (seat.computer) return bad('A computer player takes no jobs from the townsfolk (P-129).');
    if (!seat.hero) return bad(C().words.table);
    if (!Object.keys(MOVES).includes(a.do)) return bad(`A move with the townsfolk is one of: ${Object.keys(MOVES).join(', ')}.`);
    return MOVES[a.do](t, i, a, bad, gap);
  }

  /** How many of the townsfolk a seat has helped: they come when the town needs them (docs/js/raids.js). */
  const friends = (t, i) => (on(t) ? [...new Set(Object.keys(held(t.seats[i]).done).map((id) => jobOf(id).giver))] : []);
  /** Whether the page sets the table with them: the switch in data/components.json, or the address. */
  const live = (spec) => { const asked = typeof location === 'undefined' ? null : new URLSearchParams(location.search).get('townsfolk'); return asked === 'on' || (asked !== 'off' && !!(spec && spec.live)); };

  global.Townsfolk = { on, live, act, view, stepView, growth, raise, purse: purseOf, mark, deeds, check, slain, friends, jobOf, personOf, hearing, odds, suspects, costOf, risesAt, held: (t, i) => held(t.seats[i]), MOVES: Object.keys(MOVES), STEPS: Object.keys(STEPS) };
})(typeof window !== 'undefined' ? window : globalThis);
