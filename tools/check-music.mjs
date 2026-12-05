#!/usr/bin/env node
/**
 * The 3D world's music (data/music.json, docs/js/music.js; GOOD-TO-GREAT 7.2),
 * checked without a browser:
 *
 *  - every recording is on disk, carries a public-domain licence, and is the
 *    length music.json says (read off the file itself with ffprobe when there is one);
 *  - each mood is picked when, and only when, the game is in it: a storm on the
 *    town is danger whatever else is going on, a waiting card is "something needs
 *    you", the harbour is the sea, and an ordinary day is the day;
 *  - the player follows a mood the way music.json says: a mood that cuts comes in
 *    within seconds, a calm change waits for the tune to end, a tune is followed
 *    by a rest of silence, and the slider at nothing fetches nothing;
 *  - over whole games of computer players every signal runs without failing.
 *
 *   node tools/check-music.mjs
 */
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/engine.js', 'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/bots.js', 'docs/js/worldgame.js', 'docs/js/tutorial.js', 'docs/js/music.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { Engine: E, GameData: D, Table: T, Bots: B, WorldGame: G, Music: MU } = shim;
const M = D.raw.music;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

{ // the files
  const missing = M.tracks.filter((x) => !existsSync(join(ROOT, M.dir, `${x.id}.webm`))).map((x) => x.id);
  check('every recording is on disk', missing.length === 0, missing.join(', '));
  check('every recording carries a public-domain licence', M.tracks.every((x) => M.licences[x.licence] && /publicdomain/.test(M.licences[x.licence].url)));
  let probe = true;
  try { execFileSync('ffprobe', ['-version'], { stdio: 'ignore' }); } catch (e) { probe = false; }
  if (probe) {
    const off = M.tracks.filter((x) => {
      const s = Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', join(ROOT, M.dir, `${x.id}.webm`)]).toString());
      return Math.abs(s - x.seconds) > 2;
    }).map((x) => x.id);
    check('every recording is as long as music.json says', off.length === 0, off.join(', '));
  } else console.log('skip ffprobe is not installed, so the lengths are not read off the files');
}

/* a table, and a scene, to ask questions of */
const seats = [{ peopleId: 'human', name: 'You', place: 'vale' }, ...G.botsFor('vale', 1, true).map((b) => ({ peopleId: b.people, name: b.name, place: b.place }))];
/* a fresh table with no card waiting on it, so each question below is asked on its own */
const fresh = () => { const t = T.newTable({ seed: 4, seats }); t.choices = []; return t; };
const scene = (o) => Object.assign({ you: { x: 0, z: 0 }, night: 0, port: false, inside: null, underfoot: 'meadow', market: { x: 0, z: -40 }, weather: { rain: 0 }, finds: [] }, o || {});
const ctx = (t, o) => { o = o || {}; const s = t.seats[0]; return Object.assign({ me: 0, D, E, t, s, tw: s.town, game: {}, dayOver: false, glass: null, mem: {}, heard: scene(o.heard), scene: null, dayAge: 600 }, o, { heard: scene(o.heard) }); };
const mood = (c) => MU.pick(M, c).id;

{ // the moods
  const t = fresh();
  t.seats[0].town.stock = Object.assign({}, t.seats[0].town.stock, { grain: 50 });
  check('an ordinary day is the day', mood(ctx(t)) === 'day', mood(ctx(t)));
  check('the first minute of a day is dawn', mood(ctx(t, { dayAge: 10 })) === 'dawn');
  check('night is night', mood(ctx(t, { heard: { night: 0.9 } })) === 'night');
  check('a harbour is the sea', mood(ctx(t, { heard: { port: true } })) === 'sea');
  check('inside a harbour building it is not the sea', mood(ctx(t, { heard: { port: true, inside: { inner: [4, 4], h: 3 } } })) !== 'sea');
  check('beside the stall by day is market day', mood(ctx(t, { heard: { you: { x: 0, z: -35 } } })) === 'market');
  check('the road out of town is the road', mood(ctx(t, { heard: { underfoot: 'road', you: { x: 0, z: -80 } } })) === 'road');
  for (const sc of M.shaping.dangerScenes) check(`a ${sc} on the town is danger, even at the harbour at night`, mood(ctx(t, { scene: sc, heard: { port: true, night: 1 } })) === 'danger');
  check('a misty day is not danger', mood(ctx(t, { scene: 'mist' })) === 'day');
  check('a lair heard close on the road is danger', mood(ctx(t, { heard: { finds: [{ kind: 'lair', x: 10, z: 10 }] } })) === 'danger');
  check('a lair far off is not', mood(ctx(t, { heard: { finds: [{ kind: 'lair', x: 500, z: 0 }] } })) !== 'danger');
  const riot = D.rules.population.starvation.unrestToRiot;
  t.seats[0].town.unrest = riot; check('a riot is danger', mood(ctx(t)) === 'danger');
  t.seats[0].town.unrest = riot - 1; check('unrest one short of a riot is "something needs you"', mood(ctx(t)) === 'tension');
  t.seats[0].town.unrest = 0;
  t.choices = [{ seat: 0, card: 'x' }]; check('a card waiting for you is "something needs you"', mood(ctx(t)) === 'tension');
  t.choices = [{ seat: 1, card: 'x' }]; check('a card waiting for someone else is not', mood(ctx(t)) === 'day');
  t.choices = [];
  check('the sand nearly out is "something needs you"', mood(ctx(t, { glass: 0.1 })) === 'tension');
  const hall = t.seats[0].town.buildings; t.seats[0].town.buildings = hall.filter((b) => b.id !== 'town-hall');
  check('the town hall down is sorrow', mood(ctx(t)) === 'sorrow');
  t.seats[0].town.buildings = hall;
  const food = Object.keys(t.seats[0].town.stock).filter((id) => ['food', 'drink'].includes(D.byId.commodity.get(id)?.category));
  const kept = Object.assign({}, t.seats[0].town.stock); for (const id of food) t.seats[0].town.stock[id] = 0;
  check('an empty larder is sorrow', mood(ctx(t)) === 'sorrow');
  t.seats[0].town.stock = kept;
  t.seats[0].away = { days: 3 }; check('going away for days is the road', mood(ctx(t)) === 'road'); delete t.seats[0].away;
}

{ // the player, on a pretend speaker
  const param = () => ({ value: 0, setValueAtTime(v) { this.value = v; }, linearRampToValueAtTime(v) { this.value = v; }, setTargetAtTime(v) { this.value = v; }, cancelScheduledValues() {} });
  const node = () => ({ connect() {}, gain: param(), frequency: param(), Q: param(), type: '' });
  let clock = 0, fetched = [];
  const ctxA = { get currentTime() { return clock; }, createBiquadFilter: node, createGain: node, createMediaElementSource: node };
  const audios = [];
  class Audio { constructor() { this.l = {}; this.paused = true; audios.push(this); } addEventListener(k, f) { this.l[k] = f; } play() { this.paused = false; fetched.push(this.src); return Promise.resolve(); } pause() { this.paused = true; } end() { this.paused = true; this.l.ended && this.l.ended(); } }
  let vols = { master: 1, music: 0.5 };
  shim.Audio = Audio; shim.SoundKit = { get: () => null, volumes: () => vols };
  const timers = []; shim.setTimeout = (f, ms) => timers.push({ f, at: clock + ms / 1000 });
  const kit = { ctx: ctxA, bus: () => node() };
  const p = MU.create({ kit, spec: M });
  const t = fresh(); t.seats[0].town.stock = Object.assign({}, t.seats[0].town.stock, { grain: 50 });
  const run = (c, s) => { for (let k = 0; k < s * 4; k++) { clock += 0.25; for (const x of timers.filter((x) => x.at <= clock)) { timers.splice(timers.indexOf(x), 1); x.f(); } p.update(0.25, c); } };
  /* the tune that is playing now, not one still fading out */
  const playing = () => audios.find((a) => !a.paused && p.state().track && a.src.endsWith(`${p.state().track}.webm`)) || audios.find((a) => !a.paused);

  run(ctx(t), 1);
  check('the day starts a tune from the day', p.state().mood === 'day' && M.moods.find((m) => m.id === 'day').tracks.includes(p.state().track));
  run(ctx(t, { heard: { port: true } }), M.shaping.settleS + 2);
  check('walking to the harbour waits for the tune to end rather than chopping it', p.state().mood === 'day');
  playing().end();
  run(ctx(t, { heard: { port: true } }), 1);
  check('and the sea comes in when it has', p.state().mood === 'sea' && p.state().track === 'mendelssohn-hebrides');
  run(ctx(t, { scene: 'storm', heard: { port: true } }), M.shaping.cutAfterS + 0.5);
  check(`a storm cuts in within ${M.shaping.cutAfterS + 0.5} seconds`, p.state().mood === 'danger');
  run(ctx(t, { heard: { port: true } }), M.shaping.settleS + 1);
  check('and goes again once the storm has passed, without waiting for its tune to end', p.state().mood === 'sea');
  const tr = p.state().track; playing().end();
  check('a tune that ends is followed by a rest of silence', !p.state().playing && p.state().rest > 0);
  run(ctx(t, { heard: { port: true } }), M.moods.find((m) => m.id === 'sea').restS[1] + 1);
  check('then the mood plays again', p.state().playing && p.state().mood === 'sea' && p.state().track === tr);
  /* a card waiting while a tune from both moods plays: it carries on rather than starting over */
  const both = M.moods.find((m) => m.id === 'tension').tracks.find((id) => M.moods.find((m) => m.id === 'danger').tracks.includes(id));
  if (both) {
    run(ctx(t, { scene: 'storm' }), 3);
    while (p.state().track !== both) { playing().end(); run(ctx(t, { scene: 'storm' }), 10); }
    const n0 = fetched.length; t.choices = [{ seat: 0, card: 'x' }];
    run(ctx(t), M.shaping.settleS + 1); t.choices = [];
    check('a tune that belongs to the new mood too carries on, and only the tone moves', p.state().mood === 'tension' && p.state().track === both && fetched.length === n0);
  }
  vols = { master: 1, music: 0 }; const n = fetched.length;
  run(ctx(t), 30);
  check('the slider at nothing stops the music and fetches nothing', !playing() && fetched.length === n && p.state().mood === null);
  vols = { master: 1, music: 0.5 };
  run(ctx(t), 1);
  check('and turning it up starts it again', p.state().playing);
  const loud = Object.fromEntries(M.tracks.map((x) => [x.id, 20 * Math.log10(MU.level(M, x)) + x.lufs]));
  const quiet = M.tracks.filter((x) => M.shaping.targetLufs - x.lufs <= M.shaping.maxBoostDb);
  check('every recording is brought to one loudness', quiet.every((x) => Math.abs(loud[x.id] - M.shaping.targetLufs) < 0.01));
}

{ // whole games: every signal answers at every moment
  let asked = 0; const errors = [], seen = new Set();
  for (const seed of [1, 9]) {
    const t = T.newTable({ seed, seats });
    for (let day = 0; day < D.rules.victory.gameLengthRounds + 2 && t.phase === 'actions'; day++) {
      for (let i = 0; i < t.seats.length; i++) {
        B.playDay(T, t, i, () => {});
        try { const c = ctx(t, { glass: Math.random() }); for (const [id, f] of Object.entries(MU.signals || MU.SIGNALS)) { f(c, M); asked++; } seen.add(mood(c)); } catch (e) { errors.push(`seed ${seed} round ${t.round}: ${e.message}`); }
      }
    }
  }
  check(`every signal answers through two whole games (${asked} questions)`, errors.length === 0, errors.slice(0, 3).join('; '));
  check('and the game is in more than one mood over them', seen.size > 1, [...seen].join(', '));
}

console.log(failed ? `\n${failed} check(s) failed` : '\nall music checks passed');
process.exit(failed ? 1 : 0);
