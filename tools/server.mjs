#!/usr/bin/env node
/**
 * Two players on a server (ROADMAP step 7): the referee for a game played by
 * people in different houses. Nothing here is a rule.
 *
 * A game is kept exactly as the 3D page keeps one - its setup and its moves,
 * replayed from the seed (docs/js/worldgame.js) - so the server never sends a
 * position, only the list of moves, and every player's page replays that list
 * on the same table code and arrives at the same game. The server's one job is
 * to say yes or no to a move: it plays every move through Table.act on its own
 * copy first, keeps the ones the table accepts, and refuses the rest. That is
 * the whole defence against a cheating page, and it costs nothing, because the
 * table already says no to anything the rules do not allow.
 *
 * Computer players (docs/js/bots.js) are played here, a whole day at dawn, so
 * every page sees the same computer moves. The day ends when every seat has
 * passed or, in a game with a day length, when the day's time runs out
 * (Table.callTime): how long a day lasts is a setting, never a rule
 * (data/clock.json, design note 17).
 *
 *   node tools/server.mjs [--port 8787] [--data <dir>] [--tick <seconds>]
 *
 * --data keeps each game as <dir>/<id>.json (setup, moves and the seats' join
 * codes and tokens, which never leave the server); without it games live in
 * memory. It also serves docs/ so a page can be opened from the same address.
 *
 * The API, all JSON:
 *   POST /api/games                 { seats: [{ name, people, place, who, character?, kit? }], seed?, dayMinutes?, heroes?, kits? }
 *                                   -> { id, codes: [{ seat, code }] }   who is 'person' or 'computer'
 *   POST /api/games/:id/join        { seat, code } -> { token, seat }
 *   GET  /api/games/:id?from=n&wait=ms
 *                                   -> { id, setup, from, moves, length, round, phase, dayAge, scores }
 *                                      wait holds the answer until a move after n arrives, or ms pass
 *   POST /api/games/:id/move        { token, a } -> { ok, lines, length }   a is a Table.act move
 */
import { createServer } from 'node:http';
import { readFileSync, writeFileSync, existsSync, mkdirSync, readdirSync, statSync } from 'node:fs';
import { join, normalize, extname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { randomBytes } from 'node:crypto';
import { loadTwin, ROOT } from './lib/twin.mjs';

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.woff2': 'font/woff2', '.stl': 'model/stl' };

/**
 * A server, not yet listening. `opts.data` is a directory to keep games in;
 * `opts.tick` the seconds between looks at the clock (0: never). Returns
 * { server, games, tick, close } so a check can drive it in-process.
 */
export function makeServer(opts = {}) {
  const { T, B, G, D } = loadTwin();
  const games = new Map();
  const waiting = new Map(); /* game id -> [resolve] held by long polls */
  const code = () => randomBytes(4).toString('hex');

  const live = (g) => g.table || (g.table = G.replay(g.setup));
  const save = (g) => {
    if (!opts.data) return;
    const { table, ...kept } = g;
    writeFileSync(join(opts.data, `${g.id}.json`), JSON.stringify(kept, null, 1) + '\n');
  };
  const wake = (g) => { for (const r of waiting.get(g.id) || []) r(); waiting.delete(g.id); };
  if (opts.data) {
    if (!existsSync(opts.data)) mkdirSync(opts.data, { recursive: true });
    for (const f of readdirSync(opts.data).filter((x) => x.endsWith('.json'))) {
      const g = JSON.parse(readFileSync(join(opts.data, f), 'utf8'));
      games.set(g.id, g);
    }
  }

  /** Every computer seat plays its day: at dawn, so every page sees the same computer moves. */
  function computersPlay(g) {
    const t = live(g);
    for (let guard = 0; guard < 4 && t.phase === 'actions'; guard++) {
      const round = t.round;
      g.setup.seats.forEach((x, i) => {
        if (x.who !== 'computer' || t.round !== round || t.seats[i].done) return;
        B.playDay(T, t, i, (a) => g.setup.moves.push({ s: i, a }), { computer: (j) => !!(g.setup.seats[j] && g.setup.seats[j].who === 'computer'), recordFor: (j) => (a) => g.setup.moves.push({ s: j, a }) });
      });
      if (t.round === round) break; /* the people are still at it */
      g.dayStartedAt = Date.now();
    }
  }

  function newGame(body) {
    const seats = (body.seats || []).map((x) => ({ name: String(x.name || 'Player'), people: x.people || 'human', place: x.place || D.raw.places.places[0].id, who: x.who === 'computer' ? 'computer' : 'person', ...(x.character ? { character: String(x.character) } : {}), ...(x.who === 'person' && x.kit && typeof x.kit === 'object' ? { kit: Object.fromEntries(Object.entries(x.kit).filter(([k, v]) => typeof v === 'string' && v).map(([k, v]) => [String(k), String(v)])) } : {}), ...(x.who === 'computer' && x.difficulty ? { difficulty: String(x.difficulty) } : {}) }));
    if (!seats.some((x) => x.who === 'person')) throw new Error('a game needs at least one person');
    const id = code() + code();
    const setup = { seed: Number(body.seed) || Math.floor(Math.random() * 1e9), dayMinutes: Number(body.dayMinutes) || 0, seats, ...(body.heroes ? { heroes: true, ...(Number(body.heroDeck) > 0 ? { heroDeck: Math.floor(Number(body.heroDeck)) } : {}) } : {}), ...(body.heroes && body.quests ? { quests: true, ...(body.caveQuests ? { caveQuests: true } : {}) } : {}), ...(body.kits ? { kits: true } : {}), ...(body.household ? { household: true } : {}), ...(body.transport ? { transport: true } : {}), ...(body.freight ? { freight: true } : {}), ...(body.hands ? { hands: true } : {}), ...(body.heroes && body.dogs ? { dogs: true } : {}), moves: [] };
    const g = { id, created: new Date().toISOString(), setup, codes: {}, tokens: {}, dayStartedAt: Date.now() };
    seats.forEach((x, i) => { if (x.who === 'person') g.codes[i] = code(); });
    games.set(id, g);
    computersPlay(g);
    save(g);
    return { id, codes: Object.entries(g.codes).map(([seat, c]) => ({ seat: Number(seat), code: c })) };
  }

  function view(g, from) {
    const t = live(g), n = Math.max(0, Math.min(Number(from) || 0, g.setup.moves.length));
    const { moves, ...setup } = g.setup;
    return { id: g.id, setup, from: n, moves: moves.slice(n), length: moves.length, round: t.round, phase: t.phase, dayAge: Date.now() - g.dayStartedAt, scores: T.scores(t).map((s) => ({ name: s.name, total: s.total })) };
  }

  function move(g, body) {
    const seat = g.tokens[body.token];
    if (seat === undefined) return { status: 403, out: { ok: false, lines: ['That token is not a seat at this game.'] } };
    const t = live(g), a = body.a || {};
    if (typeof a.kind !== 'string') return { status: 400, out: { ok: false, lines: ['A move needs a kind.'] } };
    const round = t.round;
    const r = T.act(t, seat, a);
    if (!r.ok) return { status: 200, out: { ok: false, lines: r.lines } };
    g.setup.moves.push({ s: seat, a });
    /* an offer to a computer player is answered at once, by its one fixed rule (docs/js/bots.js answerOffer) */
    const to = Number(a.to);
    if (a.kind === 'offer' && g.setup.seats[to] && g.setup.seats[to].who === 'computer') {
      B.answerOffers(T, t, to, (x) => g.setup.moves.push({ s: to, a: x }));
      r.lines.push(...t.seats[seat].town.log.slice(-1).map((l) => l.text));
    }
    if (t.round !== round) { g.dayStartedAt = Date.now(); computersPlay(g); }
    save(g); wake(g);
    return { status: 200, out: { ok: true, lines: r.lines, length: g.setup.moves.length } };
  }

  /** The day's time: a game with a day length calls time when it runs out (Table.callTime). */
  function tick(now = Date.now()) {
    for (const g of games.values()) {
      const t = live(g);
      if (!g.setup.dayMinutes || t.phase !== 'actions' || now - g.dayStartedAt < g.setup.dayMinutes * 60000) continue;
      T.callTime(t);
      g.setup.moves.push({ time: true });
      g.dayStartedAt = now;
      computersPlay(g);
      save(g); wake(g);
    }
  }

  const send = (res, status, out) => {
    res.writeHead(status, { 'content-type': 'application/json', 'access-control-allow-origin': '*', 'access-control-allow-headers': 'content-type' });
    res.end(JSON.stringify(out));
  };
  const bodyOf = (req) => new Promise((ok) => { let s = ''; req.on('data', (c) => { s += c; if (s.length > 1e5) req.destroy(); }); req.on('end', () => { try { ok(JSON.parse(s || '{}')); } catch { ok({}); } }); });

  const server = createServer(async (req, res) => {
    const url = new URL(req.url, 'http://x');
    const parts = url.pathname.split('/').filter(Boolean);
    try {
      if (req.method === 'OPTIONS') return send(res, 204, {});
      if (parts[0] === 'api' && parts[1] === 'games') {
        if (req.method === 'POST' && parts.length === 2) return send(res, 200, newGame(await bodyOf(req)));
        const g = games.get(parts[2]);
        if (!g) return send(res, 404, { error: 'no such game' });
        if (req.method === 'GET' && parts.length === 3) {
          const from = Number(url.searchParams.get('from')) || 0, wait = Math.min(Number(url.searchParams.get('wait')) || 0, 30000);
          if (wait && from >= g.setup.moves.length) {
            await new Promise((ok) => { const list = waiting.get(g.id) || []; list.push(ok); waiting.set(g.id, list); setTimeout(ok, wait); });
          }
          return send(res, 200, view(g, from));
        }
        if (req.method === 'POST' && parts[3] === 'join') {
          const b = await bodyOf(req), seat = Number(b.seat);
          if (!g.codes[seat] || g.codes[seat] !== b.code) return send(res, 403, { error: 'wrong seat or code' });
          const token = randomBytes(12).toString('hex');
          g.tokens[token] = seat;
          save(g);
          return send(res, 200, { token, seat });
        }
        if (req.method === 'POST' && parts[3] === 'move') { const r = move(g, await bodyOf(req)); return send(res, r.status, r.out); }
        return send(res, 404, { error: 'no such call' });
      }
      /* anything else is the published site, docs/, so a page can be opened from here */
      if (req.method !== 'GET') return send(res, 405, { error: 'read only' });
      let file = normalize(join(ROOT, 'docs', decodeURIComponent(url.pathname)));
      if (!file.startsWith(join(ROOT, 'docs'))) return send(res, 403, { error: 'outside the site' });
      if (existsSync(file) && statSync(file).isDirectory()) file = join(file, 'index.html');
      if (!existsSync(file)) return send(res, 404, { error: 'not found' });
      res.writeHead(200, { 'content-type': TYPES[extname(file)] || 'application/octet-stream' });
      res.end(readFileSync(file));
    } catch (e) {
      send(res, 500, { error: e.message });
    }
  });

  const timer = opts.tick ? setInterval(() => tick(), opts.tick * 1000) : null;
  return { server, games, tick, close: () => { if (timer) clearInterval(timer); for (const id of waiting.keys()) wake({ id }); server.close(); } };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const arg = (name, dflt) => { const k = process.argv.indexOf(`--${name}`); return k > 0 ? process.argv[k + 1] : dflt; };
  const port = Number(arg('port', process.env.PORT || 8787));
  const s = makeServer({ data: arg('data', null), tick: Number(arg('tick', 10)) });
  s.server.listen(port, () => console.log(`game server on http://localhost:${port}/  (the site at /, games at /api/games; ${s.games.size} kept)`));
}
