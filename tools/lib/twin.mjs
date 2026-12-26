/**
 * The digital twin, loaded into Node without a browser: the same files the
 * pages load (docs/data/bundle.js, then docs/js/), run against a small window
 * shim, in the order the 3D page loads them. tools/server.mjs and its check use
 * it, so the server referees a game with exactly the rules a page replays it on.
 */
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

export const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const FILES = ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/decks.js', 'docs/js/engine.js',
  'docs/js/tableevents.js', 'docs/js/clock.js', 'docs/js/table.js', 'docs/js/digs.js', 'docs/js/flora.js', 'docs/js/botany.js', 'docs/js/residency.js', 'docs/js/hero.js', 'docs/js/battle.js', 'docs/js/arcana.js', 'docs/js/atlas.js', 'docs/js/voyage.js', 'docs/js/campaign.js', 'docs/js/bots.js', 'docs/js/worldgame.js'];

export function loadTwin() {
  const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
  shim.window = shim;
  for (const file of FILES) new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
  /* the plant cards wait outside the data until they go live (data/staged/plantcards.json, P-119) */
  if (!shim.GameData.raw.plantcards && existsSync(join(ROOT, 'data/staged/plantcards.json'))) shim.PlantCards = JSON.parse(readFileSync(join(ROOT, 'data/staged/plantcards.json'), 'utf8'));
  return { E: shim.Engine, D: shim.GameData, T: shim.Table, B: shim.Bots, G: shim.WorldGame, Botany: shim.Botany, Flora: shim.Flora, H: shim.Heroes, A: shim.Arcana, Digs: shim.Digs, Residency: shim.Residency, TE: shim.TableEvents, V: shim.Voyages };
}

/** What two copies of one game must agree on: the round, the phase, and every town's score, coin, stock, buildings and sites. */
export function fingerprint(t) {
  return JSON.stringify({
    round: t.round, phase: t.phase,
    seats: t.seats.map((s) => ({ total: (s.town.points ? Object.values(s.town.points).reduce((a, b) => a + b, 0) : 0), coin: s.town.coin, stock: s.town.stock, buildings: s.town.buildings.map((b) => b.id), sites: s.town.sites.map((x) => [x.id, x.points]) })),
  });
}
