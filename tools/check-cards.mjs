#!/usr/bin/env node
/**
 * Every thing with a card shows its card (CLAUDE.md). This checks the parts of
 * that rule a machine can see:
 *
 *   - every deck in components.json is in docs/js/cardview.js KINDS and ORDER,
 *     so a new deck shows in the viewer, the pop-ups and the collection
 *   - every card the decks deal resolves to its own record, by its kind and by
 *     its code, and every built card has its screen copy in docs/cards/web/
 *   - the 3D page loads the viewer, and every screen that shows a carded thing
 *     calls it (a screen added without it is the one place the rule is broken)
 *
 * Whether a NEW screen shows a carded thing is a judgement; add it to SCREENS.
 *
 *   node tools/check-cards.mjs
 */
import { readFileSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const shim = { localStorage: { getItem: () => null, setItem: () => {} } };
shim.window = shim;
for (const file of ['docs/data/bundle.js', 'docs/js/ui.js', 'docs/js/framing.js', 'docs/js/data.js', 'docs/js/decks.js', 'docs/js/catalogue.js', 'docs/js/cardview.js']) {
  new Function('window', 'document', `with (this) { ${readFileSync(join(ROOT, file), 'utf8')} }`).call(shim, shim, undefined);
}
const { GameData: D, CardView: CV, Catalogue: C } = shim;

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };

const decks = D.raw.components.decks || [];
const kinded = new Set(Object.values(CV.KINDS).filter(Boolean).flat());
const missKind = decks.filter((d) => !kinded.has(d.id)).map((d) => d.id);
check('every deck has a kind in CardView.KINDS', !missKind.length, missKind.join(', '));
const missOrder = decks.filter((d) => !CV.ORDER.includes(d.id)).map((d) => d.id);
check('every deck has a place in the collection (CardView.ORDER)', !missOrder.length, missOrder.join(', '));
const ghost = [...kinded].filter((id) => !decks.some((d) => d.id === id));
check('CardView.KINDS names no deck that does not exist', !ghost.length, ghost.join(', '));

const kindOf = Object.fromEntries(Object.entries(CV.KINDS).filter(([, v]) => v && v.length === 1).map(([k, v]) => [v[0], k]));
let cards = 0, built = 0;
const wrong = [], noWeb = [];
for (const deck of decks) {
  for (const r of C.cardsOf(D, deck.id)) {
    cards++;
    const byCode = CV.ref(D, 'card', r.cardCode);
    const byKind = kindOf[deck.id] ? CV.ref(D, kindOf[deck.id], r.id) : byCode;
    if (!byCode || byCode.record !== r || !byKind || byKind.code !== r.cardCode) wrong.push(r.cardCode);
    if (byCode && byCode.built) { built++; if (!existsSync(join(ROOT, 'docs/cards/web', `${r.cardCode}.svg`))) noWeb.push(r.cardCode); }
  }
}
check(`every card resolves to its record by kind and by code (${cards} cards)`, !wrong.length, wrong.slice(0, 12).join(', '));
check(`every built card has its screen copy in docs/cards/web/ (${built} built)`, !noWeb.length, noWeb.slice(0, 12).join(', '));
check('an unknown thing resolves to nothing, not a wrong card', CV.ref(D, 'spell', 'no-such-spell') === null);

/* meeting a thing records its card once, and a thing with no card records nothing */
CV.meet(D, 'spell', 'kindle', { how: 'use' });
CV.meetAll(D, [['building', 'town-hall'], ['item', 'staff'], ['building', 'no-such-building']]);
const got = CV.found();
check('meeting a thing keeps its card in the collection', !!(got[CV.ref(D, 'spell', 'kindle').code] && got[CV.ref(D, 'building', 'town-hall').code] && CV.ref(D, 'item', 'staff') && got[CV.ref(D, 'item', 'staff').code]), Object.keys(got).join(', '));
check('a thing with no card keeps nothing', Object.keys(got).length === 3, Object.keys(got).join(', '));

const page = readFileSync(join(ROOT, 'docs/world/index.html'), 'utf8');
check('the 3D page loads the card viewer', /<script src="\.\.\/js\/cardview\.js"><\/script>/.test(page));
check('the 3D page shows what you met (CardView.meet) and the collection', /CardView\.meetAll\(/.test(page) && /CardView\.collection\(/.test(page));

/* The screens that show a carded thing, and the thing they show. */
const SCREENS = {
  'docs/world/index.html': 'spells, potions, buildings, event choices',
  'docs/js/catalogue.js': 'every deck, browsed before a game',
  'docs/js/herocard.js': 'your hero, their kit and a merchant\'s shop',
  'docs/js/jobsheet.js': 'buildings you can found',
  'docs/js/transportsheet.js': 'the vehicle your trader goes by',
  'docs/js/questsheet.js': 'quests on offer and held',
  'docs/js/herbarium.js': 'the plants you hold',
  'docs/js/battlescene.js': 'the monster you fight',
  'docs/js/atlassheet.js': 'your ship'
};
for (const [file, what] of Object.entries(SCREENS)) {
  check(`${file} shows its cards (${what})`, /CardView\.(thumb|meet)|\bCV\.thumb\(/.test(readFileSync(join(ROOT, file), 'utf8')));
}

console.log(failed ? `\n${failed} failed` : '\nall ok');
process.exit(failed ? 1 : 0);
