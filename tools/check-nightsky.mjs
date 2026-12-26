/*
 * check-nightsky.mjs - the Observatory's sky against published figures (docs/js/nightsky.js, data/nightsky.json, docs/world/sky/).
 *
 *   node tools/check-nightsky.mjs        prints what was compared and how far off it was; fails when anything is outside its allowance
 *
 * The published figures are typed in here with where they come from, so a change to the sums is held against the world and not against itself.
 */
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const root = new URL('..', import.meta.url), require = createRequire(import.meta.url);
const read = (p) => JSON.parse(readFileSync(new URL(p, root), 'utf8'));
require('../docs/world/sky/stars.js'); require('../docs/js/nightsky.js');
(0, eval)(readFileSync(new URL('docs/world/vendor/astronomy.min.js', root), 'utf8'));
const A = globalThis.Astronomy, data = read('data/nightsky.json'), spec = read('data/components.json').world.observatory;
const K = globalThis.NightSky.create({ A, S: globalThis.SkyStars, data, spec }), M = globalThis.NightSky.math;
let bad = 0; const ok = (good, line) => { if (!good) bad++; console.log(`${good ? '  ok  ' : ' FAIL '} ${line}`); };
const near = (what, ours, theirs, allow, unit, from) => ok(Math.abs(ours - theirs) <= allow, `${what}: ours ${ours.toFixed(2)}, published ${theirs}${unit} (${Math.abs(ours - theirs).toFixed(2)} off, ${allow} allowed). ${from}`);
const utc = (s) => Date.parse(s), P = (id) => K.places.get(id), hms = (ms) => new Date(ms).toISOString().slice(11, 19);
const secs = (what, ours, at, allow, from) => ok(ours && Math.abs(ours - utc(at)) <= allow * 1000, `${what}: ours ${ours ? hms(ours) : 'none'} UT, published ${at.slice(11, 19)} (${ours ? Math.abs(Math.round((ours - utc(at)) / 1000)) : '-'} s off, ${allow} allowed). ${from}`);

console.log('Stars (places J2000 from the IAU and Hipparcos figures as Wikipedia gives them)');
for (const [n, ra, dec, mag] of [['Sirius', 101.287, -16.716, -1.46], ['Canopus', 95.988, -52.696, -0.74], ['Rigel', 78.634, -8.202, 0.13], ['Acrux', 186.65, -63.099, 0.76], ['Vega', 279.235, 38.784, 0.03], ['Antares', 247.352, -26.432, 0.96], ['Achernar', 24.429, -57.237, 0.46]]) {
  const s = K.byName.get(n); ok(s && M.apart(s.v, M.fromRaDec(ra, dec)) < 0.02 && Math.abs(s.mag - mag) < 0.5, `${n}: ${s ? (M.apart(s.v, M.fromRaDec(ra, dec)) * 3600).toFixed(0) : '?'} arcseconds off, brightness ${s && s.mag} against ${mag}`);
}

console.log('The southern sky over Brisbane');
{ const B = P('brisbane'), F = K.frame(utc('2026-12-26T11:00:00Z'), B), sp = M.toAltAz(M.mul(F, K.pole(B)));
  near('The south pole of the sky stands as high as the city is south', sp.alt, 27.47, 0.2, ' degrees', 'Latitude.'); near('  and due south', sp.az, 180, 0.3, ' degrees', 'By meaning.');
  /* Orion upside down: at its highest, Rigel stands above Betelgeuse; from Athens it is the other way up */
  const up = (p, ms) => { const f = K.frame(ms, p), a = (n) => M.toAltAz(M.mul(f, K.byName.get(n).v)).alt; return a('Rigel') - a('Betelgeuse'); };
  ok(up(B, utc('2027-01-20T11:30:00Z')) > 10, 'Orion is upside down over Brisbane: Rigel above Betelgeuse'); ok(up(P('athens'), utc('2027-01-20T20:30:00Z')) < -10, 'Orion is the right way up over Athens');
  /* Crux: the long axis from Gacrux through Acrux, four and a half times, comes near the pole */
  const g = K.byName.get('Gacrux').v, a = K.byName.get('Acrux').v, L = M.apart(g, a), ax = M.unit(M.cross(g, a)), t = L * 5.5 * Math.PI / 180, q = M.cross(ax, g), end = g.map((x, i) => x * Math.cos(t) + q[i] * Math.sin(t));
  near('Four and a half Crosses on from Acrux, how far from the true pole', M.apart(end, M.fromRaDec(0, -90)), 0, 4, ' degrees', 'Te Ara, the Encyclopedia of New Zealand: extend the long axis about four and a half times.'); }

console.log('Planets, 26 December 2026');
{ const ms = utc('2026-12-26T12:00:00Z'), W = K.wanderers(ms, P('brisbane'));
  near('Saturn, brightness', W.Saturn.mag, 0.7, 0.1, '', 'Astronomy magazine, December 2026.'); near('Saturn, width', (W.Saturn.deg * 3600), 18, 0.6, ' arcseconds', 'The same.');
  const tilt = Math.asin(-M.dot(K.axis('Saturn', ms).n, W.Saturn.v)) * 180 / Math.PI; near('Saturn, tilt of the rings', Math.abs(tilt), 6, 0.6, ' degrees', 'The same.'); }

console.log('Galileo, January 1610 (his own notes in Sidereus Nuncius: how many he saw on each side)');
for (const [on, east, west] of [['01-07', 2, 1], ['01-08', 0, 3], ['01-10', 2, 0], ['01-11', 2, 0], ['01-13', 1, 3]]) {
  const ms = utc(`1610-${on}T17:30:00Z`), J = K.body('Jupiter', ms, P('padua')).v, E = M.unit(M.cross([0, 0, 1], J)), r = K.body('Jupiter', ms, P('padua')).deg / 2;
  const m = K.jupiterMoons(ms, P('padua')).map((x) => ({ ...x, off: M.dot(E, x.v) * 180 / Math.PI / r })), up = K.height({ body: 'Jupiter' }, ms, P('padua'));
  ok(up > 10 && m.filter((x) => x.off > 1.6).length >= east && m.filter((x) => x.off < -1.6).length >= west, `${on}: he saw ${east} east, ${west} west; ours, in Jupiter radii (east +): ${m.map((x) => `${x.name} ${x.off.toFixed(1)}${x.behind ? ' behind' : ''}`).join(', ')}; Jupiter ${up.toFixed(0)} degrees up`);
}

console.log('Eclipses');
{ const T = 'timeanddate.com.', e = K.eclipse(data.eclipses.find((x) => x.id === '2037')), from = 'timeanddate.com for Brisbane.';
  secs('Brisbane 2037, first bite', e.from, '2037-07-13T01:42:28Z', 25, from); secs('Brisbane 2037, all dark from', e.darkFrom, '2037-07-13T03:16:42Z', 25, from); secs('Brisbane 2037, all dark to', e.darkTo, '2037-07-13T03:17:46Z', 25, from); secs('Brisbane 2037, last bite', e.to, '2037-07-13T04:43:00Z', 25, from);
  near('Brisbane 2037, seconds of dark', e.darkS, 64, 14, ' s', 'timeanddate.com 1 min 4 s; the Astronomical Association of Queensland says 1 min 12 s.');
  const gc = K.sunEclipse(utc('2037-07-13T03:18:00Z'), { lat: -28.0167, lon: 153.4 }); near('Gold Coast 2037, seconds of dark', gc.darkS, 180, 14, ' s', T);
  const c = K.sunEclipse(utc('2012-11-13T20:39:00Z'), P('cairns')); secs('Cairns 2012, all dark from', c.darkFrom, '2012-11-13T20:38:35Z', 20, T); near('Cairns 2012, seconds of dark', c.darkS, 121, 8, ' s', T); near('Cairns 2012, height of the Sun', K.sunHeight(c.most, P('cairns')), 14, 1, ' degrees', T);
  const p = K.sunEclipse(utc('1919-05-29T14:15:00Z'), P('principe')); near('Principe 1919, seconds of dark', p.darkS, 302, 14, ' s', "Eddington's paper of 1920.");
  const col = K.moonEclipse(utc('1504-03-10T00:00:00Z')); secs('Columbus 1504, all in shadow from', col.darkFrom, '1504-03-11T00:17:46Z', 240, 'Wikipedia, from NASA.'); secs('Columbus 1504, deepest', col.most, '1504-03-11T00:41:35Z', 240, 'The same.');
  const m = K.moonEclipse(utc('2026-03-01T00:00:00Z')); secs('Moon, 3 March 2026, deepest', m.most, '2026-03-03T11:33:37Z', 30, 'Wikipedia, from NASA.'); near('Moon, 3 March 2026, minutes all in shadow', m.darkS / 60, 58.3, 1.6, ' min', 'The same.'); }

console.log('Rising and setting, Brisbane, 26 December 2026');
{ const B = P('brisbane'), f = (b, a, z) => { let was = K.height({ body: b }, a, B); for (let t = a; t < z; t += 60000) { const h = K.height({ body: b }, t, B); if ((h > -0.57) !== (was > -0.57)) return t; was = h; } return null; };
  secs('Sunset', f('Sun', utc('2026-12-26T06:00:00Z'), utc('2026-12-26T12:00:00Z')), '2026-12-26T08:44:00Z', 150, 'timeanddate.com, Brisbane.'); }

console.log('The words and what they point at');
{ const Z = Object.keys(spec.eyepieces); let n = 0;
  for (const t of data.targets) { if (!['sun-eclipse', 'moon-eclipse'].includes(t.kind)) { const v = K.whereOf(t, Date.now(), P('brisbane')); if (!v || v.some((x) => !Number.isFinite(x))) ok(false, `${t.id} is nowhere`); } if (!t.text || !t.text.see || !t.text.name || !t.text.deeper) ok(false, `${t.id} has words missing`); for (const f of t.from || []) if (!data.sources[f]) ok(false, `${t.id}: no source ${f}`); n++; }
  for (const t of data.tours) for (const s of t.steps || []) { if (!K.targets.has(s.to) && !['pole', 'south'].includes(s.to)) ok(false, `tour ${t.id}: nothing called ${s.to}`); if (!Z.includes(s.zoom)) ok(false, `tour ${t.id}: no eyepiece ${s.zoom}`);
    if (s.at) { const pl = P(s.at.place), ms = s.at.utc ? utc(s.at.utc) : K.clockAt(s.at.on, s.at.hour, pl), t2 = K.targets.get(s.to), h = K.height(t2, ms, pl), su = K.sunHeight(ms, pl); ok(h > 8 && su < -6, `tour ${t.id}: ${s.to} over ${pl.name} is ${h.toFixed(0)} degrees up, the Sun ${su.toFixed(0)}`); } }
  for (const [id] of K.conOf) if (!data.constellations[id]) ok(false, `${id} has no plain name`);
  ok(true, `${n} things to find, all with words and a place`); }

console.log('What the logbook says of a thing you cannot see tonight');
{ const ms = utc('2026-12-26T12:00:00Z'), B = P('brisbane'), up = (id) => K.whenUp(K.targets.get(id), ms, B);
  for (const t of K.targets.values()) if (t.kind === 'planet') ok(K.whenUp(t, ms, B).state !== 'never', `${t.id} is seen from Brisbane sooner or later`);
  const m = up('mercury'), e = m.at && K.night(m.at, B) && (K.whereOf(K.targets.get('mercury'), m.at, B)); ok(m.state === 'season' && m.next && !!e, `Mercury: next ${m.at ? new Date(m.at).toISOString().slice(0, 10) : 'never'}`);
  ok(up('polaris').state === 'never' && !up('polaris').skims, 'Polaris never rises over Brisbane'); ok(up('crux').state !== 'never', 'the Southern Cross does'); }

console.log('The telescope');
{ const B = P('brisbane'); let ms = utc('2026-12-26T12:00:00Z'); const s = K.scope({ alt: 40, az: 10 }), t = K.whereOf(K.targets.get('sirius'), ms, B); let there = false; s.goTo(t, () => { there = true; });
  for (let i = 0; i < 900 && !there; i++) s.step(1 / 30, K.frame(ms, B)); const h = M.toAltAz(M.mul(K.frame(ms, B), t)); ok(there && Math.abs(h.alt - s.alt) < 0.05, 'it swings to Sirius and stops on it');
  for (let i = 0; i < 300; i++) { ms += 60000 / 5; s.step(1 / 30, K.frame(ms, B)); } const g = M.toAltAz(M.mul(K.frame(ms, B), t)); ok(Math.hypot(g.alt - s.alt, M.near(g.az - s.az)) < 0.05, 'the clock drive keeps Sirius in the ring for an hour');
  ok(Math.abs(M.near(s.dome - s.az)) < 0.5, 'the dome has come round with it');
  const v = K.view(s, 390, 844, 380), w = v.look(120, 200), b = v.put(w); ok(Math.hypot(b.x - 120, b.y - 200) < 0.01, 'a tap on the screen and the sky agree');
  const right = v.look(300, 380), dx = M.near(M.toAltAz(right).az - s.az); ok(dx > 0, 'right on the screen is right in the sky, seen from inside'); }
console.log(bad ? `\n${bad} outside their allowance` : '\nAll inside their allowances'); process.exit(bad ? 1 : 0);
