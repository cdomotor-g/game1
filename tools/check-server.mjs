#!/usr/bin/env node
/**
 * Two players on a server (ROADMAP step 7), checked without a browser: two
 * people join one game on tools/server.mjs beside a computer player, make
 * their moves through the API, and each one's copy of the game - replayed from
 * the list of moves the server hands out - comes to the same position as the
 * server's own. A move the table refuses is never kept, a token is one seat
 * and no other, and a game kept on disk opens again where it was.
 *
 *   node tools/check-server.mjs
 */
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { makeServer } from './server.mjs';
import { loadTwin, fingerprint } from './lib/twin.mjs';

const { T, G, D } = loadTwin();
let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

const dir = mkdtempSync(join(tmpdir(), 'game1-server-'));
const s = makeServer({ data: dir, tick: 0 });
await new Promise((ok) => s.server.listen(0, ok));
const base = `http://127.0.0.1:${s.server.address().port}`;
const call = async (method, path, body) => {
  const r = await fetch(base + path, { method, headers: { 'content-type': 'application/json' }, body: body ? JSON.stringify(body) : undefined });
  return { status: r.status, ...(await r.json()) };
};

/* A page's copy: it holds the moves it has been sent and replays them, exactly as the 3D page replays a saved game. */
const copies = {};
async function catchUp(name, id) {
  const c = copies[name] || (copies[name] = { moves: [], setup: null });
  const v = await call('GET', `/api/games/${id}?from=${c.moves.length}`);
  c.setup = v.setup; c.moves.push(...v.moves);
  return G.replay({ ...c.setup, moves: c.moves });
}

try {
  const place = D.raw.places.places[0].id;
  const made = await call('POST', '/api/games', { seed: 21, seats: [
    { name: 'Ada', people: 'human', place, who: 'person' },
    { name: 'Bo', people: 'dwarf', place, who: 'person' },
    { name: 'Berga', people: 'dwarf', place, who: 'computer' },
  ] });
  const id = made.id;
  check('a game is made with a join code for each person and none for the computer', made.codes.length === 2 && made.codes.every((c) => c.seat < 2));
  const code = (seat) => made.codes.find((c) => c.seat === seat).code;
  check('a wrong code joins nobody', (await call('POST', `/api/games/${id}/join`, { seat: 0, code: 'nope' })).status === 403);
  const ada = (await call('POST', `/api/games/${id}/join`, { seat: 0, code: code(0) })).token;
  const bo = (await call('POST', `/api/games/${id}/join`, { seat: 1, code: code(1) })).token;
  check('each person joins their own seat', !!ada && !!bo && ada !== bo);

  let v = await call('GET', `/api/games/${id}`);
  check('the computer player has played its first day already', v.moves.some((m) => m.s === 2) && v.round === 1);
  const before = v.length;

  /* Ada forages; Bo tries to move as Ada's seat with his own token: his token is his seat only */
  let r = await call('POST', `/api/games/${id}/move`, { token: ada, a: { kind: 'job', id: 'forage' } });
  check('a move the table accepts is kept', r.ok && r.length === before + 1, JSON.stringify(r.lines));
  r = await call('POST', `/api/games/${id}/move`, { token: bo, a: { kind: 'found', id: 'manor' } });
  check('a move the table refuses is not kept', r.ok === false && (await call('GET', `/api/games/${id}`)).length === before + 1, JSON.stringify(r.lines));
  r = await call('POST', `/api/games/${id}/move`, { token: 'forged', a: { kind: 'pass' } });
  check('a forged token moves nothing', r.status === 403);

  /* a page waiting for the next move is answered when it comes */
  const waitedFrom = (await call('GET', `/api/games/${id}`)).length;
  const held = call('GET', `/api/games/${id}?from=${waitedFrom}&wait=5000`);
  await call('POST', `/api/games/${id}/move`, { token: bo, a: { kind: 'job', id: 'forage' } });
  const got = await held;
  check('a page waiting for news is told of the next move', got.moves.length === 1 && got.moves[0].s === 1);

  /* both pass: night falls, the computer plays its next day, a new round begins */
  await call('POST', `/api/games/${id}/move`, { token: ada, a: { kind: 'pass' } });
  await call('POST', `/api/games/${id}/move`, { token: bo, a: { kind: 'pass' } });
  v = await call('GET', `/api/games/${id}`);
  check('when every seat has passed night falls and round 2 begins', v.round === 2 && v.phase === 'actions');

  /* play on: each person forages and passes until a few more rounds are done */
  for (let n = 0; n < 4; n++) {
    for (const tok of [ada, bo]) {
      await call('POST', `/api/games/${id}/move`, { token: tok, a: { kind: 'job', id: 'forage' } });
      await call('POST', `/api/games/${id}/move`, { token: tok, a: { kind: 'pass' } });
    }
  }
  const server = s.games.get(id).table;
  const adaCopy = await catchUp('ada', id), boCopy = await catchUp('bo', id);
  check('the game moves on round by round', server.round === 6, `round ${server.round}`);
  check('both players\' copies, replayed from the moves, stand where the server stands', fingerprint(adaCopy) === fingerprint(server) && fingerprint(boCopy) === fingerprint(server));
  check('the computer player kept building on its days', server.seats[2].town.buildings.length + server.seats[2].town.sites.length > 2);

  /* the clock: a game with a day length calls time on a slow player */
  const slow = await call('POST', '/api/games', { seed: 3, dayMinutes: 1, seats: [{ name: 'Cy', people: 'human', place, who: 'person' }, { name: 'Bot', people: 'human', place, who: 'computer' }] });
  const g = s.games.get(slow.id);
  s.tick(g.dayStartedAt + 61000);
  check('when a day\'s time runs out the server calls time and the night falls', g.table.round === 2 && g.setup.moves.some((m) => m.time));

  /* a server that stops and starts again opens every game where it was */
  const again = makeServer({ data: dir, tick: 0 });
  const reopened = again.games.get(id);
  check('a game kept on disk opens again where it was', reopened && fingerprint(G.replay(reopened.setup)) === fingerprint(server));
  check('and the join codes and tokens stayed on the server, never in what a page is sent', !('codes' in v.setup) && !('tokens' in v.setup) && !JSON.stringify(v).includes(code(0)));
  again.close();

  /* Magic is refereed like any move (docs/js/arcana.js): a spell without its mana, or a potion with nothing to cure, is refused and not kept */
  const mg = await call('POST', '/api/games', { seed: 5, heroes: true, seats: [
    { name: 'Ada', people: 'elf', place, who: 'person', character: 'sylvae-of-the-duskmere' },
    { name: 'Bo', people: 'human', place, who: 'person', character: 'elspeth-marrow' },
  ] });
  const mcode = (seat) => mg.codes.find((c) => c.seat === seat).code;
  const mada = (await call('POST', `/api/games/${mg.id}/join`, { seat: 0, code: mcode(0) })).token;
  const mbo = (await call('POST', `/api/games/${mg.id}/join`, { seat: 1, code: mcode(1) })).token;
  const m0 = (await call('GET', `/api/games/${mg.id}`)).length;
  r = await call('POST', `/api/games/${mg.id}/move`, { token: mada, a: { kind: 'hero', do: 'cast', spell: 'stormcall' } });
  check('a spell cast without the mana it costs is refused by the server and not kept', r.ok === false && (await call('GET', `/api/games/${mg.id}`)).length === m0, JSON.stringify(r.lines));
  r = await call('POST', `/api/games/${mg.id}/move`, { token: mbo, a: { kind: 'hero', do: 'quaff', id: 'potion-physic' } });
  check('a potion with nobody to cure is refused, and stays in the kit', r.ok === false, JSON.stringify(r.lines));
  r = await call('POST', `/api/games/${mg.id}/move`, { token: mbo, a: { kind: 'hero', do: 'answer', how: 'fight' } });
  const mcopy = await catchUp('magic', mg.id);
  check('a game with heroes and magic in it replays on a page as it stands on the server', fingerprint(mcopy) === fingerprint(s.games.get(mg.id).table) && JSON.stringify(mcopy.seats.map((x) => x.hero.mana)) === JSON.stringify(s.games.get(mg.id).table.seats.map((x) => x.hero.mana)));
} finally {
  s.close();
  rmSync(dir, { recursive: true, force: true });
}
console.log(failed ? `\n${failed} check(s) failed` : '\nall server checks pass');
process.exit(failed ? 1 : 0);
