#!/usr/bin/env node
/**
 * Play the game in text, one move at a time - the playtest harness.
 *
 * The same engine the sandbox and the simulator run, seated at a table of two
 * or more (docs/js/table.js). A game is kept in a JSON file as its setup and
 * the list of moves that were played, never as a saved state: every call
 * replays the moves from the seed and then plays the new ones, so a game file
 * is also the record of the game, readable by anybody.
 *
 * A replay is exact on the version of the rules it was played on; the file
 * notes the commit. Change the data and an old game replays as a different
 * game, which is the point of keeping the moves rather than the outcome.
 *
 * Usage:
 *   node tools/play.mjs new <game.json> [--seats human,dwarf] [--names Ada,Bo]
 *                         [--places vale,harbour] [--seed 7] [--mode simultaneous|turns]
 *                         [--minutes 5] [--heroes] [--household] [--transport] [--chars corin-vale,berga-understone]
 *                         [--grant "1:dock,harbour,coin=400"]   a playtest scenario: no rule prints this start
 *                         [--campaign homers-odyssey] [--from 13]   a campaign (Law 15.2); --from starts at a chapter, a playtest scenario
 *   (--heroes deals every seat a hero, docs/js/hero.js; --chars picks them instead of dealing)
 *   node tools/play.mjs <game.json> "<command>" ["<command>" ...]
 *
 * Commands that are moves (seats are numbered from 1):
 *   1 job <recipe>            1 found <building>       1 work <site> <hours>
 *   1 buy <commodity> <n>     1 sell <commodity> <n>
 *   1 trip <place> <mode> [grain:2,spices:1,coin:20]   send a trader with cargo
 *   1 buy <commodity> <n> at <place>   1 sell ... at <place>   (the trader's pack)
 *   1 return                  the trader sets off home
 *   1 lay <route> <hex>       lay one hex of road (Lay Roadbed) on a route; hexes count from the end the route is written from
 *   1 buy-tool <tool> [size]  1 craft-tool <tool> [size]   1 train <profession>
 *   1 offer 2 give=grain:2,coin:5 get=logs:3     2 accept <id>   2 decline <id>   1 withdraw <id>
 *   1 choose <id> <n> [what]  answer an offer card's choice (n counts branches from 1; what = potion ids, or how many mead/ale)
 *   1 orders buy=grain:20:6 jobs=sow-grain,harvest-grain sell=grain:12:5   standing orders
 *                             (buy id:up-to:max-price, sell id:keep:min-price), or: 1 orders clear
 *   1 away                    gone from tomorrow: the town plays its standing orders each morning
 *   wait <days>               days go by with nobody at the table (the catch-up)
 *   1 pass                    time    (the hourglass runs out: everyone passes)
 * A transport table (--transport; Addendum I, P-116) plays every way of carrying:
 *   lay ROUTE HEX rail, fish DAYS, build-vehicle MODE, and a trip by any mode
 *   whose road, rail or water, buildings, fuel and packaging the town has.
 *
 * A household table (--household; Addendum I, P-111 and P-112):
 *   1 assembly forage:2 pull-weeds   the morning assembly: the day's jobs in one move, each n times (or while hours last)
 *   1 assembly same           the same assembly as yesterday
 *   1 feast                   tonight's Feeding is a feast (Law 7.2)     1 forage   forage by hand
 *   note <text>               a playtest note, kept in the file with its round
 *
 * The seat's hero (a game made with --heroes):
 *   1 hero go <place> [coin] [hexes]  set out along the road, carrying coin from the town, and walk today's leg
 *   1 hero walk [hexes]       walk today's leg (stopping after [hexes], Law 8.4.3)   1 hero back [hexes]   turn round and walk it the other way
 *   1 hero answer flee|fight  how the hero meets a monster it could outrun   1 hero cave   into a cave tile where the hero stands
 *   1 hero carry <coin> / 1 hero leave <coin>   at home: coin into the purse, or back to the town
 *   1 hero shop               what the merchant here deals today     1 hero buy-item <item>   1 hero drop <item>
 *   1 hero buy <good> <n> / 1 hero sell <good> <n>   the pack, at the market where the hero stands
 *   1 hero fill [meals]       meals onto a provision card            1 hero drink     a cup at an inn
 *   1 hero rest               a day under medical aid               1 hero rise <stat>   a milestone rise
 * Magic (docs/js/arcana.js, Law 13):
 *   1 hero cast <spell> [on]  a spell, on a seat (numbered from 1) or a thing: fuel, tool, building, ship, illness
 *   1 hero quaff <potion> [on]   drink one from a kit slot, or from the town's at home     1 hero take <potion>   into a kit slot
 *   1 brew <potion>           brew one at an alchemist (Law 13, Potions)     1 potion <potion> [on]   the town drinks one it holds
 * A battle (docs/js/battle.js, Law 12, ADVENTURE.md step 7): a monster not run from holds the hero, one exchange a round
 *   1 hero fight [enslave]    today's exchange; "enslave" is declared before the dice (a round with no move is fought at nightfall)
 *   1 hero flee               run, if the hero's running pace beats its P     1 hero befriend   give the gift its card names, a d6 + Charisma
 *   1 hero battle             where the battle stands
 * The hero's ship (docs/js/voyage.js, ADVENTURE.md step 5):
 *   1 hero buy-ship           a ship where a harbour stands (Law 14.5.2)
 *   1 hero ports              where she could sail from here, and how many rounds
 *   1 hero sail <port|place>  set the course by day; she sails each night on the Atlas's winds
 *   1 hero passage <port|place>   no ship of your own: passage on a merchantman from a harbour or a dock (Law 14.5.2A)
 *   1 hero load <good> <n> / 1 hero unload <good> <n>   at home, between the stockpile and the hold
 *   (at a far port: hero buy / sell trade the hold, hero fill / drink at its inn)
 *
 * A campaign (docs/js/campaign.js, Law 15.2, ADVENTURE.md step 9): the story's moves
 *   1 story turn              turn the next card when the story reaches it (Law 15.2.3.1)
 *   1 story roll [as <who>]   a roll the card asks of a figure     1 story fight [as <who>]   the figure's exchange this round
 *   1 story choose <option> [as <who>]   where the card names a choice     1 story say [text] [as <who>]   where the card has someone speak
 *   ("as <who>" moves a figure no seat holds, such as a companion the one voice runs)
 *
 * Commands that only look (never recorded):
 *   show [seat]   jobs <seat> [all]   builds <seat>   prices   gaps   log <seat> [n]
 *   score   notes   roads   hero [seat]   story [seat]
 */
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execSync } from 'node:child_process';
import { createHash } from 'node:crypto';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');

const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/decks.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/hero.js', 'docs/js/battle.js', 'docs/js/arcana.js', 'docs/js/atlas.js', 'docs/js/voyage.js', 'docs/js/campaign.js']) {
  const src = readFileSync(join(ROOT, file), 'utf8');
  new Function('window', 'document', 'UI', 'Engine', 'GameData', 'Table', 'TableEvents',
    `with (this) { ${src} }`
  ).call(shim, shim, undefined, shim.UI, shim.Engine, shim.GameData, shim.Table, shim.TableEvents);
}
const { Engine: E, GameData: D, Table: T } = shim;
const R = D.rules;

const argv = process.argv.slice(2);
const flag = (name, fallback) => {
  const i = argv.indexOf('--' + name);
  return i >= 0 && argv[i + 1] ? argv[i + 1] : fallback;
};

/* ------------------------------------------------------------ the file */

function commit() {
  try { return execSync('git rev-parse --short HEAD', { cwd: ROOT }).toString().trim(); } catch { return 'unknown'; }
}

if (argv[0] === 'new') {
  const file = argv[1];
  if (!file) die('new needs a file name');
  if (existsSync(file)) die(`${file} already exists; a game file is never overwritten`);
  const peoples = flag('seats', 'human,human').split(',');
  const names = flag('names', '').split(',').filter(Boolean);
  const places = flag('places', '').split(',').filter(Boolean);
  const game = {
    version: 1,
    commit: commit(),
    setup: {
      seed: Number(flag('seed', String(Math.floor(Math.random() * 1e9)))),
      mode: flag('mode', 'simultaneous'),
      seats: peoples.map((p, i) => ({ peopleId: p, name: names[i] || `Seat ${i + 1}`, place: places[i] || places[0] || undefined, ...(flag('chars', '').split(',')[i] ? { character: flag('chars', '').split(',')[i] } : {}) })),
      ...(flag('minutes', '') ? { dayMinutes: Number(flag('minutes', '')) } : {}),
      ...(argv.includes('--heroes') || flag('chars', '') ? { heroes: true } : {}),
      ...(argv.includes('--household') ? { household: true } : {}),
      ...(argv.includes('--transport') ? { transport: true, freight: true } : {}),
      ...(argv.includes('--hands') ? { hands: true } : {}),
      ...(flag('grant', '') ? { grant: parseGrant(flag('grant', '')) } : {}),
      ...(flag('campaign', '') ? { campaign: flag('campaign', '') } : {}),
      ...(flag('from', '') ? { from: Number(flag('from', '')) } : {}),
    },
    moves: [],
    notes: [],
  };
  const t = build(game);
  game.digest = digest(t);
  writeFileSync(file, JSON.stringify(game, null, 1) + '\n');
  console.log(`New game in ${file}.`);
  printTable(t);
  process.exit(0);
}

const file = argv[0];
if (!file || !existsSync(file)) die('usage: node tools/play.mjs <game.json> "<command>" ... (or: new <game.json>)');
const game = JSON.parse(readFileSync(file, 'utf8'));
const t = build(game);
if (game.digest && game.digest !== digest(t)) {
  die(`${file} replays to a different game than the one that was saved (played on ${game.commit}). The rules or the engine have moved since; start a new game, or check out that commit to look at this one.`);
}
const commands = argv.slice(1);
let changed = false;

for (const raw of commands) {
  const words = raw.trim().split(/\s+/);
  if (!words[0]) continue;
  const lead = words[0];
  if (/^\d+$/.test(lead)) {
    const seat = Number(lead) - 1;
    const action = parseAction(words.slice(1));
    if (!action) { console.log(`? ${raw}`); continue; }
    const roundBefore = t.round;
    const res = T.act(t, seat, action);
    console.log(`${res.ok ? '✓' : '✗'} ${raw}`);
    for (const l of res.lines) { console.log(`    ${l}`); if (/^Passed/.test(l)) break; }
    /* A move that failed is kept too, marked: standing a token in a ledger seat
       rolls dice even when the trade it was for then fails, so leaving a failed
       move out of the file would replay a different game. */
    game.moves.push(res.ok ? { seat, action } : { seat, action, failed: true });
    changed = true;
    if (t.round !== roundBefore || t.phase === 'over') printNight(t, roundBefore);
  } else if (lead === 'time') {
    const roundBefore = t.round;
    if (T.callTime(t)) { game.moves.push({ time: true }); changed = true; console.log('✓ time — the hourglass is out.'); }
    printNight(t, roundBefore);
  } else if (lead === 'wait') {
    const roundBefore = t.round;
    const n = T.wait(t, Number(words[1]) || 1);
    game.moves.push({ wait: Number(words[1]) || 1 }); changed = true;
    console.log(`✓ wait — ${n} day${n === 1 ? '' : 's'} went by.`);
    printNight(t, roundBefore);
  } else if (lead === 'note') {
    game.notes.push({ round: t.round, text: words.slice(1).join(' ') });
    changed = true;
    console.log(`noted (round ${t.round})`);
  } else {
    look(words);
  }
}

if (changed) { game.digest = digest(t); writeFileSync(file, JSON.stringify(game, null, 1) + '\n'); }
if (!commands.length || commands.every((c) => /^\d+\s/.test(c) || /^time|^note|^wait/.test(c))) printTable(t);

/* ------------------------------------------------------------ replay */

/** A fingerprint of everything on the table, so a file that no longer replays to itself says so. */
function digest(table) {
  const towns = table.seats.map((s) => { const { log, rng, onGap, market, ...rest } = s.town; return rest; });
  /* a campaign's story is on the table too: where the party is, what is open, who stands (added only for a campaign, so older games keep their fingerprint) */
  const story = table.campaign ? { ...table.campaign, figures: Object.values(table.campaign.figures).map((f) => [f.id, f.seat, f.out, f.hero.health]) } : null;
  return createHash('sha1').update(JSON.stringify({ round: table.round, phase: table.phase, towns, markets: table.markets, ...(story ? { story } : {}) })).digest('hex').slice(0, 12);
}

/**
 * A playtest scenario: `--grant 1:dock,harbour,coin=400` stands buildings in a seat's
 * town and adds coin before round 1, so a game can test something the opening never
 * reaches (a ship needs a harbour and its price: R-132). No rule prints such a start;
 * the file keeps it in its setup, and every line of the game says what it was given.
 */
function parseGrant(s) {
  return s.split(';').filter(Boolean).map((part) => {
    const [seat, list] = part.split(':');
    const g = { seat: Number(seat) - 1, buildings: [], coin: 0 };
    for (const x of (list || '').split(',').filter(Boolean)) { const [k, n] = x.split('='); if (k === 'coin') g.coin = Number(n) || 0; else g.buildings.push(k); }
    return g;
  });
}
function grant(table, list) {
  for (const g of list || []) {
    const town = table.seats[g.seat].town;
    g.buildings.forEach((id, n) => town.buildings.push({ id, uid: `grant-${n}` }));
    town.coin += g.coin;
    town.log.push({ round: table.round, kind: 'good', text: `PLAYTEST SCENARIO, not a start any rule prints: given ${[...g.buildings, g.coin ? `${g.coin}${R.currency.symbol}` : ''].filter(Boolean).join(', ')}.` });
  }
}

function build(g) {
  const table = T.newTable({ seed: g.setup.seed, mode: g.setup.mode, seats: g.setup.seats, dayMinutes: g.setup.dayMinutes, heroes: g.setup.heroes, household: g.setup.household, transport: g.setup.transport, freight: g.setup.freight, hands: g.setup.hands, campaign: g.setup.campaign, from: g.setup.from });
  grant(table, g.setup.grant);
  for (const m of g.moves) {
    if (m.time) { T.callTime(table); continue; }
    if (m.wait) { T.wait(table, m.wait); continue; }
    const r = T.act(table, m.seat, m.action);
    if (!r.ok !== Boolean(m.failed)) die(`the game file no longer replays: move ${JSON.stringify(m)} failed in round ${table.round} (${r.lines.join(' / ')}). It was played on ${g.commit}.`);
  }
  return table;
}

function parseBundle(s) {
  const out = {};
  for (const part of (s || '').split(',').filter(Boolean)) {
    const [k, n] = part.split(':');
    out[k] = Number(n) || 0;
  }
  return out;
}

/* orders buy=grain:20:6 jobs=a,b sell=herbs:0:15   (buy id:upto:max, sell id:keep:min)   or: orders clear */
function parseOrders(w) {
  if (w[0] === 'clear') return { kind: 'orders', clear: true };
  const part = (k) => ((w.find((x) => x.startsWith(k + '=')) || '').slice(k.length + 1)).split(',').filter(Boolean);
  const trip = (x, a, b) => { const [id, p, q] = x.split(':'); return { id, [a]: Number(p), [b]: Number(q) }; };
  return { kind: 'orders', jobs: part('jobs'), buy: part('buy').map((x) => trip(x, 'upto', 'max')), sell: part('sell').map((x) => trip(x, 'keep', 'min')) };
}

function parseAction(w) {
  const [verb, a, b] = w;
  switch (verb) {
    case 'job': case 'found': case 'train': case 'brew': return { kind: verb, id: a };
    case 'potion': return { kind: 'potion', id: a, ...(b !== undefined ? { on: b } : {}) };
    case 'work': return { kind: 'work', site: a, hours: b };
    case 'buy': case 'sell': return { kind: verb, id: a, qty: b, ...(w[3] === 'at' ? { at: w[4] } : {}) };
    case 'trip': return { kind: 'trip', to: a, mode: b || 'porter', load: parseBundle(w[3]) };
    case 'return': return { kind: 'return' };
    case 'lay': return { kind: 'lay', route: a, hex: b, ...(w[3] ? { what: w[3] } : {}) };
    case 'fish': return { kind: 'fish', days: Number(a) || 1 };
    case 'build-vehicle': return { kind: 'build-vehicle', mode: a };
    case 'buy-tool': case 'craft-tool': return { kind: verb, id: a, size: b || 'small' };
    case 'offer': {
      const give = parseBundle((w.find((x) => x.startsWith('give=')) || '').slice(5));
      const get = parseBundle((w.find((x) => x.startsWith('get=')) || '').slice(4));
      return { kind: 'offer', to: Number(a) - 1, give, get };
    }
    case 'accept': case 'decline': case 'withdraw': return { kind: verb, offer: a };
    case 'choose': return { kind: 'choose', id: a, pick: b, ...(w[3] ? { what: w[3] } : {}) };
    case 'away': return { kind: 'away' };
    case 'orders': return parseOrders(w.slice(1));
    case 'pass': return { kind: 'pass' };
    case 'feast': return { kind: 'feast' };
    case 'forage': return { kind: 'forage' };
    case 'assembly': return a === 'same' ? { kind: 'assembly', same: true } : { kind: 'assembly', jobs: w.slice(1).map((x) => { const [id, n] = x.split(':'); return n ? { id, n: Number(n) } : { id }; }) };
    case 'story': {
      const as = w.indexOf('as') > 0 ? w[w.indexOf('as') + 1] : null;
      const rest = (as ? w.slice(0, w.indexOf('as')) : w).slice(2);
      if (!['turn', 'roll', 'fight', 'choose', 'say'].includes(a)) return null;
      return { kind: 'story', do: a, ...(a === 'choose' ? { pick: rest[0] } : {}), ...(a === 'say' && rest.length ? { text: rest.join(' ') } : {}), ...(as ? { as } : {}) };
    }
    case 'hero': {
      const [, d, x, y] = w;
      if (d === 'go') return { kind: 'hero', do: 'go', to: x, coin: Number(y) || 0, ...(Number(w[4]) ? { hexes: Number(w[4]) } : {}) };
      if ((d === 'walk' || d === 'back') && Number(x)) return { kind: 'hero', do: d, hexes: Number(x) };
      if (d === 'answer') return { kind: 'hero', do: 'answer', how: x };
      if (d === 'carry' || d === 'leave') return { kind: 'hero', do: d, coin: Number(x) || 0 };
      if (d === 'buy-item' || d === 'drop') return { kind: 'hero', do: d, id: x };
      if (d === 'buy' || d === 'sell' || d === 'load' || d === 'unload') return { kind: 'hero', do: d, id: x, qty: Number(y) || 1 };
      if (d === 'sail' || d === 'passage') return { kind: 'hero', do: d, to: x };
      if (d === 'fight') return { kind: 'hero', do: 'fight', ...(x === 'enslave' ? { enslave: true } : {}) };
      if (d === 'fill') return { kind: 'hero', do: 'fill', meals: Number(x) || 0 };
      if (d === 'rise') return { kind: 'hero', do: 'rise', stat: x };
      /* magic (docs/js/arcana.js): "on" is a seat (numbered from 1, like every seat here) or what the spell falls on */
      const on = y === undefined ? {} : { on: /^\d+$/.test(y) ? Number(y) - 1 : y };
      if (d === 'cast') return { kind: 'hero', do: 'cast', spell: x, ...on };
      if (d === 'quaff') return { kind: 'hero', do: 'quaff', id: x, ...on };
      if (d === 'take') return { kind: 'hero', do: 'take', id: x };
      return d ? { kind: 'hero', do: d } : null;
    }
    default: return null;
  }
}

/* ------------------------------------------------------------ looking */

function list(obj) { return Object.entries(obj).map(([k, n]) => `${k} ${n}`).join(', ') || '—'; }

function printTable(table) {
  const head = table.phase === 'over' ? 'GAME OVER' :
    `Round ${table.round}/${R.victory.gameLengthRounds} · ${table.phase} · ${table.mode}` +
    ` · first: ${table.seats[table.first].name}` + (table.mode === 'turns' ? ` · turn: ${table.seats[table.turn].name}` : '');
  console.log(`\n== ${head}${table.phase === 'actions' ? ` · day ${table.clock.dayMinutes} min` : ''}`);
  if (table.phase !== 'over') for (const l of table.log.filter((x) => x.round === table.round && !/^Market/.test(x.text))) console.log(`   ${l.text}`);
  table.seats.forEach((s, i) => printSeat(table, i));
  for (const h of table.holds) console.log(`  in force: ${h.from} ${h.kind === 'slow' ? `slows ${(h.modes || []).join('/')} to ${h.value}` : h.kind === 'band' ? `${h.value > 0 ? 'widens' : 'shrinks'} the monster band by ${Math.abs(h.value)}` : `blocks ${[...(h.modes || []), ...(h.terrain || [])].join('/')}`}${h.places ? ` at ${h.places.join('/')}` : ''}, ${h.rounds} more round${h.rounds === 1 ? '' : 's'}`);
  for (const l of table.lairs || []) console.log(`  lair: a ${l.name}, strength ${l.strength}, ${l.route ? `on hex ${l.hex + 1} of ${l.route}` : l.atlas ? `at sea in Atlas hex ${l.atlas.join(',')}` : 'beyond the roads'} (${l.from})`);
  for (const f of table.finds || []) console.log(`  ${f.kind === 'cave' ? 'cave mouth' : 'trace'}${f.spent ? ' (spent)' : ''}: on hex ${f.hex + 1} of ${f.route}, found by ${f.by} in round ${f.round}`);
  for (const x of table.threats || []) console.log(`  coming: ${x.monster} to ${table.seats[x.seat].name}'s town in round ${x.round}`);
  for (const x of table.tolls) console.log(`  in force: ${x.from} toll ${x.value}${R.currency.symbol} a token at ${x.place}, ${x.rounds} more round${x.rounds === 1 ? '' : 's'}`);
  for (const [rid, hexes] of Object.entries(table.roads)) if (hexes.some((h) => h !== null)) {
    console.log(`  road ${rid}: ${hexes.map((h, k) => (h === null ? '·' : table.seats[h].name[0])).join(' ')}`);
  }
  for (const o of table.offers) console.log(`  open offer #${o.id}: ${table.seats[o.from].name} → ${table.seats[o.to].name}, ${T.describeDeal(o.give)} for ${T.describeDeal(o.get)}`);
  if (table.phase === 'over') look(['score']);
}

function printSeat(table, i) {
  const s = table.seats[i];
  const w = s.town;
  const sc = E.score(w);
  console.log(`\n[${i + 1}] ${s.name} (${w.peopleId}, ${s.place})${s.done ? ' — passed' : ''}  hours ${E.remainingEffort(w)}/${w.effort} (dice ${w.dice.map((d) => d.value).join(' ')})` +
    `  coin ${w.coin}  workers ${w.workers}${w.specialists.length ? ` +${w.specialists.join(',')}` : ''}  unrest ${w.unrest}  store ${E.usedKg(w)}/${E.capacity(w)} kg  score ${sc.total}`);
  console.log(`    stock: ${list(w.stock)}`);
  console.log(`    built: ${w.buildings.map((b) => b.id).join(', ')}`);
  if (w.sites.length) console.log(`    sites: ${w.sites.map((x) => `#${x.uid} ${x.id} ${x.points}/${x.need}pts ${x.rounds}/${x.minRounds}rd`).join('; ')}`);
  console.log(`    tools: ${w.tools.map((x) => `${x.id}${x.size !== 'small' ? `(${x.size})` : ''} ${x.wear}/${x.max}`).join(', ') || '—'}`);
  if (w.pending.length) console.log(`    waiting: ${w.pending.map((p) => `${p.label} (${Math.max(0, p.roundsLeft)})`).join('; ')}`);
  if (w.trader) { const x = w.trader; console.log(`    trader: ${x.mode} ${x.at ? `AT ${x.at}` : `${x.from}→${x.to}, ${x.legsLeft}d`} · pack ${list(x.pack.stock)}, coin ${x.pack.coin}`); }
  if (w.event && table.phase !== 'over') console.log(`    event: ${w.event.name} (${w.event.scope})`);
  if (s.hero) printHero(table, i);
  if (s.orders || s.away || s.quiet) console.log(`    clock: ${s.quiet ? 'QUIET' : s.away ? 'away' : 'here'}, ${s.idle} idle day${s.idle === 1 ? '' : 's'}; orders: ${shim.Clock.describe(s.orders)}`);
  if ((w.soldiers || []).length || (w.items || []).length || (w.halted || []).length) console.log(`    also: ${[...(w.soldiers || []).map((x) => `${x.n} soldiers (${x.rounds} rd)`), ...(w.items || []), ...(w.halted || []).map((x) => `${x.building} stopped (${x.rounds} rd)`)].join(', ')}`);
  for (const c of (table.choices || []).filter((x) => x.seat === i)) console.log(`    choice #${c.id}: ${c.card} - answer with "${i + 1} choose ${c.id} <n>"`);
}

/** The hero's card and tracks, the way the player board shows them (Law 3.2.5). */
function printHero(table, i) {
  const h = table.seats[i].hero, H = shim.Heroes;
  const strip = H.strip(h).map((x) => `${x.key}${x.now}${x.key === 'F' || x.key === 'T' || x.key === 'L' ? '' : `/${x.box}`}`).join(' ');
  console.log(`    hero: ${h.name}, ${h.calling} (${h.people}) — ${H.whereText(table, i)}${h.fallen ? ', DOWN' : ''}${h.drunk ? ', drunk' : ''}`);
  console.log(`      ${strip}  purse ${h.purse}${R.currency.symbol}${Object.keys(h.pack).length ? ` · pack ${list(h.pack)}` : ''}${h.owed.length ? ` · RISE OWED (${h.owed.join(', ')})` : ''}`);
  if (h.ship) console.log(`      ship: ${h.ship.passage ? 'a passenger aboard a merchantman' : shim.Voyages.shipText(table, i)}`);
  if (h.battle) { const b = h.battle; console.log(`      BATTLE: the ${b.name} H${b.health ?? '-'} S${b.strength} A${b.armour} P${b.pace ?? '-'}, bounty ${b.bounty}, ${b.exchanges} exchange(s) since round ${b.began}, run by seat ${b.runBy + 1}`); }
  if (shim.Arcana && (h.mana || h.ready || (table.seats[i].town.items || []).length)) console.log(`      mana: ${shim.Arcana.manaText(h) || 'none'}${h.ready ? ` · readied: ${h.ready.spell}` : ''}${(table.seats[i].town.items || []).length ? ` · the town holds ${table.seats[i].town.items.join(', ')}` : ''}`);
  console.log(`      kit: ${h.kit.map((k) => `${H.itemOf(k.id).name}${k.wear !== null ? ` W${k.wear}` : ''}${k.uses !== null ? ` K${k.uses}` : ''}`).join(', ') || '—'}  (${h.kit.length}/${H.kitSlots()} slots)`);
}

function printNight(table, round) {
  console.log(`\n-- night of round ${round}`);
  for (const l of table.log.filter((x) => x.round === round)) if (/^Market/.test(l.text) || (table.campaign && l.night)) console.log(`   ${l.text}`);
  table.seats.forEach((s, i) => {
    const lines = s.town.log.filter((l) => l.round === round && (l.kind === 'good' || l.kind === 'bad') && !/^(Bought|Sold|Seated|Deal|Offer)/.test(l.text));
    const night = lines.filter((l) => /Fed|unfed|riot|Spoiled|No room|Ready|ripe|finished|Game over|meal|nothing to eat|starving|parched|mends|falls|deed|feet again|of the Atlas|no new hex|makes no way|makes [A-Z]|leg ends|hull|wreck|lost over|taken from|ashore|runs at|stands and|on the blue|slays|enslaved|befriended|fight as the light/.test(l.text));
    console.log(`   [${i + 1}] ${night.map((l) => l.text).join(' | ') || 'quiet'}`);
  });
  if (table.phase !== 'over') {
    console.log(`\n-- round ${table.round} morning`);
    for (const l of table.log.filter((x) => x.round === table.round)) console.log(`   ${l.text}`);
  }
}

function look(w) {
  const seat = Number(w[1]) - 1;
  switch (w[0]) {
    case 'show':
      if (w[1]) { console.log(''); printSeat(t, seat); } else printTable(t);
      break;
    case 'jobs': {
      const town = t.seats[seat].town;
      const all = E.jobs(town);
      const shown = w[2] === 'all' ? all : all.filter((j) => j.runnable);
      console.log(`\njobs for [${seat + 1}] (${shown.length} of ${all.length}${w[2] === 'all' ? '' : ' runnable'}):`);
      for (const j of shown) {
        const outs = (j.variant?.outputs || []).map((o) => `${o.qty} ${o.commodity}`).join('+');
        const ins = (j.variant?.inputs || []).map((o) => `${o.qty} ${o.commodity}`).join('+');
        const extra = j.recipe.cropStage ? `sow ${j.recipe.cropStage}` : j.recipe.rollTable ? `roll ${j.recipe.rollTable}` : j.recipe.buildPointsPerHour ? 'build points' : '';
        console.log(`  ${j.recipe.id} ${j.hours}h${ins ? ` [${ins}]` : ''} → ${outs || extra || j.recipe.effect || '?'}${j.runnable ? '' : `  ✗ ${j.blockers.join('; ')}`}`);
      }
      break;
    }
    case 'builds': {
      const town = t.seats[seat].town;
      for (const o of E.buildOptions(town)) {
        const cost = (o.def.cost || []).map((c) => `${c.qty} ${c.commodity}`).join('+');
        if (o.runnable || w[2] === 'all') console.log(`  ${o.def.id} [${cost}] ${o.def.buildPoints}pts${o.runnable ? '' : `  ✗ ${o.blockers.join('; ')}`}`);
      }
      break;
    }
    case 'roads': {
      for (const r of D.raw.places.routes) {
        const roads = T.roadsOf(t, r.id);
        console.log(`\n${r.id}: ${r.ground.map((g, k) => `${k + 1}:${g}${roads[k] === null ? '' : `(${t.seats[roads[k]].name})`}`).join('  ')}`);
        const c = [...new Set(r.ground)].map((g) => { const x = T.roadCost(g); return `${g} ${x.stone.map((y) => `${y.qty} ${y.commodity}`).join('+')} ${x.points}pts ${x.hours}h`; });
        console.log(`  a hex costs: ${c.join('; ')}`);
        for (const m of ['porter', 'cart']) console.log(`  ${m}: ${T.legsFor(r.id, m, r.between[0], roads)} day(s) as laid, ${T.legsFor(r.id, m, r.between[0])} with no road`);
      }
      break;
    }
    case 'prices': {
      for (const [place, m] of Object.entries(t.markets)) {
        const seated = m.seated || D.commodities.map((c) => c.id);
        console.log(`\nmarket at ${place}: ${seated.length} seated`);
        const town = { market: m };
        for (const id of (w[1] ? [w[1]] : seated)) {
          const p = E.priceOf(town, id);
          console.log(`  ${id} ${p.base}${R.currency.symbol} (band ×${p.band}, moved ${m.lastMove[id] || 0}) stock ${m.stock[id] ?? '—'} · buy ${Math.round(p.base * (1 + R.market.buySpread))} sell ${Math.round(p.base * (1 + R.market.sellSpread))}`);
        }
      }
      break;
    }
    case 'gaps':
      console.log(`\n${t.gaps.length} gaps:`);
      for (const g of t.gaps) console.log(`  r${g.round}${g.seat !== null ? ` [${g.seat + 1}]` : ''} ${g.kind}: ${g.text}`);
      break;
    case 'log': {
      const town = t.seats[seat].town;
      const n = Number(w[2]) || 20;
      for (const l of town.log.slice(-n)) console.log(`  r${l.round} ${l.text}`);
      break;
    }
    case 'score':
      for (const s of T.scores(t)) console.log(`  ${s.name}: ${s.total} (prosperity ${s.prosperity}, industry ${s.industry}, network ${s.network}, renown ${s.renown})`);
      break;
    case 'hero':
      if (!t.heroes) { console.log('This game has no heroes (start one with --heroes).'); break; }
      for (const k of (w[1] ? [seat] : t.seats.map((_, n) => n))) { console.log(`\n[${k + 1}] ${t.seats[k].name}`); printHero(t, k); console.log(`      record sheet now: ${JSON.stringify(shim.Heroes.record(t.seats[k].hero))}`); }
      break;
    case 'story': {
      if (!t.campaign) { console.log('This game plays no campaign (start one with --campaign homers-odyssey).'); break; }
      const v = shim.Campaigns.view(t, w[1] ? seat : undefined);
      console.log(`\n${v.campaign}, ${v.act || ''} · round ${t.round}/${v.rounds} · board ${v.map} · ${v.where}${v.won ? ` · WON in round ${v.won}` : v.lost ? ' · the story was not brought home' : ''}`);
      console.log(`  fleet: H ${v.fleet.ships} P ${v.fleet.rowers}${v.raft ? ` · raft ${JSON.stringify(v.raft)}` : ''} · hold: ${v.hold.map((x) => `${x.qty} ${x.name}`).join(', ') || 'empty'} · ${v.left} cards to turn${v.replays ? ` · ${v.replays} replays` : ''}`);
      for (const o of v.open) console.log(`  open: chapter ${o.chapter}, ${o.name} (${o.cardCode}) step ${o.step + 1}/${o.of}: ${o.waiting}`);
      if (v.ready) console.log(`  ready to turn: chapter ${v.ready.chapter}, ${v.ready.name}`);
      for (const b of v.board) console.log(`  encounter board: ${b.name || b.id} (${b.kind})${b.health != null ? ` H${b.health}` : ''}`);
      if (v.foe) console.log(`  battle: ${v.foe.name} S${v.foe.strength} A${v.foe.armour}${v.foe.health != null ? ` H${v.foe.health}/${v.foe.healthBox}` : ''}, run by ${v.foe.runBy}${v.foe.next ? `, next: ${v.foe.next}` : ''}`);
      for (const f of v.figures) console.log(`  ${f.name}${f.seat != null ? ` [${f.seat + 1} ${t.seats[f.seat].name}]` : ' (the one voice)'}: health ${f.health}/${f.healthBox}, strength ${f.strength}${f.pig ? ', a pig' : ''}${f.held ? ', held' : ''}`);
      break;
    }
    case 'notes':
      for (const n of game.notes) console.log(`  r${n.round} ${n.text}`);
      break;
    default:
      console.log(`? ${w.join(' ')}`);
  }
}

function die(msg) { console.error(`play: ${msg}`); process.exit(1); }
