/**
 * The diplomacy model (P-65, Expansion I, Embassies), for the tools.
 *
 * The model lives in docs/js/diplomacy.js, because the explorer and the digital
 * game need it too and the odds a book prints must be the odds a screen plays.
 * This loads that file into a shim and re-exports it, the way tools/lib/atlas.mjs
 * loads atlas.js.
 */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const shim = {};
shim.window = shim;
new Function('window', `with (this) { ${readFileSync(join(ROOT, 'docs/js/diplomacy.js'), 'utf8')} }`).call(shim, shim);

export const { make } = shim.Diplomacy;
