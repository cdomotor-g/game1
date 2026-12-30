/**
 * The mint, as a thing tools can ask questions of.
 *
 * `data/mint.json` declares one LINE per kind of thing that goes designer ->
 * artist -> build: cards, maps, and tiles while they are shelved. This module
 * turns that declaration into rows - one per subject, each carrying which of the
 * four steps it has got to and why - so tools/mint-queue.mjs can report it and
 * anything else can ask without re-deriving it.
 *
 * The step is COMPUTED, every time, from what is in the repository: the brief,
 * the plate, the thing that ties the plate to the data. Nothing is stored, so
 * nothing can be stale. Commit a PNG and the subject moves to step 3 by itself.
 *
 * Only `subjectsOf` knows how to open a line's sources, and it is deliberately
 * dull - one branch per line, the same way tools/mint-queue.mjs has always read
 * a deck. The alternative is a query language in a JSON file, which is a worse
 * version of this switch that nobody can grep.
 */
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { matchesFilter } from './decks.mjs';
import { plateIdFor } from './plates.mjs';
import { pngSize, pngProblem } from './png.mjs';
import { tileSubjects, plateIdOf, platesOf, formatFor, boxOf, bandOf, largestHexMm } from './tiles.mjs';

const HERE = join(dirname(fileURLToPath(import.meta.url)), '..', '..');

export const STEPS = ['write', 'draw', 'aim', 'minted'];

const readJson = (p) => JSON.parse(readFileSync(p, 'utf8'));

/** data/mint.json, parsed. */
export function readMintFile(root = HERE) {
  return readJson(join(root, 'data', 'mint.json'));
}

/* --------------------------------------------------------------- dotted paths */

/**
 * `commission.plate.minWidthPx` against an object, answering "is it there and is
 * it worth anything". An empty array, an empty string and an empty object are
 * all absent: a commission that says `"terrainBudget": []` has not said anything.
 */
export function present(obj, path) {
  let v = obj;
  for (const key of path.split('.')) {
    if (v == null || typeof v !== 'object') return false;
    v = v[key];
  }
  if (v == null) return false;
  if (Array.isArray(v) || typeof v === 'string') return v.length > 0;
  if (typeof v === 'object') return Object.keys(v).some((k) => !k.startsWith('$'));
  return true;
}

const missing = (obj, paths) => (paths ?? []).filter((p) => !present(obj, p));

/* -------------------------------------------------------------------- briefs */

/**
 * Which ids a brief file already briefs: every `## <id>` heading in it. The
 * heading IS the id - that is what lets the queue find a brief without anybody
 * filing an index, and it is why a prompt file's headings are not prose.
 */
const briefCache = new Map();
function briefedIn(root, dir, file) {
  const path = join(root, dir, file);
  if (!briefCache.has(path)) {
    const ids = new Set();
    if (existsSync(path)) {
      for (const line of readFileSync(path, 'utf8').split('\n')) {
        const m = /^##\s+([a-z0-9][a-z0-9-]*)\s*(?:—|-|$)/.exec(line.trim());
        if (m) ids.add(m[1]);
      }
    }
    briefCache.set(path, ids);
  }
  return briefCache.get(path);
}

/**
 * The three fenced blocks that make up one subject's prompt, pulled out of the
 * line's brief file: the shared preamble at the top, the negative prompt beside
 * it, and this subject's own section.
 *
 * A brief file is written to be read by a person, so the section headings are
 * the index and the fences are the content - the same fact briefedIn relies on.
 * Assembling them is a separate job from finding them, because two callers want
 * it: tools/mint-request.mjs, which pastes the result into a chat, and
 * tools/mint-draw.mjs, which posts it to an image model.
 *
 * `subject` still carries its literal [PREAMBLE] marker; use assemble() to get
 * the finished prompt.
 */
export function briefFor(root, dir, file, plateId) {
  const path = join(root, dir, file);
  if (!existsSync(path)) return null;
  const lines = readFileSync(path, 'utf8').split('\n');

  /* The fenced block that follows a heading matching `test`. */
  const blockAfter = (test) => {
    const start = lines.findIndex((l) => l.startsWith('## ') && test(l.slice(3).trim()));
    if (start < 0) return null;
    let open = -1;
    for (let i = start + 1; i < lines.length; i++) {
      if (lines[i].startsWith('## ')) break;
      if (lines[i].startsWith('\`\`\`')) { open = i; break; }
    }
    if (open < 0) return null;
    const close = lines.findIndex((l, i) => i > open && l.startsWith('\`\`\`'));
    if (close < 0) return null;
    return lines.slice(open + 1, close).join('\n').trim();
  };

  const subject = blockAfter((h) => h === plateId || h.startsWith(`${plateId} `));
  if (subject == null) return null;

  return {
    preamble: blockAfter((h) => /^shared preamble/i.test(h)),
    negative: blockAfter((h) => /^negative prompt/i.test(h)),
    subject,
    aimBlock: /^FRAMING\.|^TRACEABILITY\./m.test(subject),
    file: join(dir, file),
  };
}

/**
 * One brief, as the single block of text an artist is actually given. The
 * subject section carries a literal [PREAMBLE] where the shared style goes -
 * that is what keeps a prompt file readable - so this is where it is spent.
 */
export function assemble(brief, extra) {
  if (!brief) return null;
  let body = brief.preamble ? brief.subject.replace('[PREAMBLE]', brief.preamble) : brief.subject;
  if (extra) body = `${body}\n\n${extra}`;
  return brief.negative ? `${body}\n\nNEGATIVE PROMPT.\n${brief.negative}` : body;
}

/* A commission is written for a PERSON, and the difference matters more than it
   looks. It carries blocks a human reads as instructions about the job - FRAMING,
   WINDOW, LABEL BAND, TRACEABILITY - and sentences that say what NOT to draw. An
   image model has no way to tell an instruction from a subject, so it draws them:
   the first warehouse plate came back with the brief rendered onto the page as
   paragraphs of text, because the model was told "LABEL BAND." and did as it was
   asked.

   So a model gets a different prompt built from the same brief. This is the one
   place that difference lives. */
const META = /^(FRAMING|WINDOW|LABEL BAND|TRACEABILITY)\./;

/* A sentence that only says what to leave out. Kept as a short explicit list
   rather than anything clever: every one of these is a phrase the house preamble
   actually uses, and a regex that guessed would quietly eat a subject one day. */
const NEGATION = /^(No |Nobody |Never |None |Strictly no |No\b)/i;

/**
 * The same brief, as an image model should be given it: pure depiction in the
 * positive, everything else in the negative.
 *
 * Returns { positive, negative, moved }. `moved` is what was taken out of the
 * positive, so a caller can print it and nobody has to wonder whether the tool
 * silently dropped half the brief.
 *
 * What it does NOT do is invent. The subject paragraph is the artist's own
 * words; the corner rule survives as the one depictive sentence it can be
 * ("plain ground fills the lower-left corner") because where the ground is IS
 * part of the picture, where "a band will be printed here" is not.
 */
export function renderPrompt(brief, { cornerNote = null } = {}) {
  if (!brief) return null;
  const body = brief.preamble ? brief.subject.replace('[PREAMBLE]', brief.preamble) : brief.subject;

  const kept = [];
  const moved = [];
  for (const para of body.split(/\n\s*\n/)) {
    const text = para.trim();
    if (!text) continue;
    if (META.test(text)) { moved.push(text.split('.')[0] + ' block'); continue; }
    const sentences = text.replace(/\n/g, ' ').split(/(?<=\.)\s+/).map((x) => x.trim()).filter(Boolean);
    const positive = sentences.filter((x) => !NEGATION.test(x));
    const dropped = sentences.filter((x) => NEGATION.test(x));
    moved.push(...dropped);
    if (positive.length) kept.push(positive.join(' '));
  }
  if (cornerNote) kept.push(cornerNote);

  return {
    positive: kept.join('\n\n'),
    negative: brief.negative ? brief.negative.replace(/\n/g, ' ').replace(/\s+/g, ' ').trim() : '',
    moved,
  };
}

/**
 * What to look at the finished render FOR, before anybody else sees it.
 *
 * The acceptance check is the step that gets skipped. An artist run against
 * event-blood-moon - a brief asking for a small low rust-coloured moon with no
 * glow, drawn plainly and without any drama at all - produced a cinematic
 * landscape with a huge glowing red moon, showed it without checking it, and
 * then treated the user saying yes as though it settled the question. It does
 * not: a person approving a picture is approving the picture, not certifying it
 * against a brief they have not got open.
 *
 * So the check is written down, per plate, as a list somebody has to answer
 * rather than a paragraph telling them to be careful. Nothing in it is typed.
 * The items ARE the sentences renderPrompt already takes out of the positive
 * prompt - every "no X" and "never Y" in the preamble and the subject, which is
 * exactly what an image model cannot be told and so exactly what has to be
 * checked by eye afterwards - plus the two properties the shipping step refuses
 * outright. On the run above, "Strictly no gradients, no glow ..." was item
 * three of six.
 *
 * The positives are not enumerated: that would be the brief again, one line
 * wider. They get the one item that covers them.
 */
export function checkList(brief, { format = null, minLongSide = 0, cornerNote = null } = {}) {
  const items = [];
  if (format) items.push(`The page is ${format}. Another page is refused at the shipping step and cannot be cropped into this one.`);
  if (minLongSide) items.push(`At least ${minLongSide} px on the long side. Pixels never drawn cannot be added later.`);
  items.push('It is one whole drawn page of artwork and NOT a card: no frame, no panel, no border rule, no title, no lettering anywhere.');
  /* renderPrompt names a composition block rather than quoting it - "FRAMING
     block" - which is the right thing to print in a list of what was taken OUT
     of a prompt and too terse to answer as a question. Asked as one, it says
     what obeying it means. */
  for (const item of renderPrompt(brief, { cornerNote })?.moved ?? []) {
    items.push(/ block$/.test(item)
      ? `The ${item.replace(/ block$/, '')} block is obeyed by where the subject SITS on the page. The crop is taken by machine and cannot be argued with.`
      : item);
  }
  items.push('The subject paragraph, sentence by sentence: every thing it names is in the picture, and nothing it did not ask for has been added.');
  items.push('Nothing on the deck\'s own negative list is in the picture.');
  return items;
}

/**
 * What the card window will actually keep of this plate, in numbers, for the
 * artist who cannot see the card.
 *
 * Every FRAMING block in docs/art/prompts/ names a band - "inside the middle 70%
 * of the page height" - and that figure is typed, identical across every deck,
 * and not derived from anything. It is also, on the monsters deck, wrong: a 1.10
 * window on an A4 page keeps 64.2% of its height, so a brief promising 70% is
 * promising room that does not exist. Vhalrik's crown was drawn to the top
 * margin against a band that could never have held it, and the crop had to spend
 * the tips of his horns.
 *
 * So the commission says the real number, worked out the way everything else
 * here is worked out - the deck's own card window over the page the deck's own
 * plateFormat asks for. It is appended rather than substituted into the briefs
 * because there is no brief it does not apply to, and a marker every prompt file
 * had to grow would be a marker somebody would forget.
 *
 * Silent when it cannot be sure: a deck with no card built yet has no window to
 * read, and a guess here is worse than nothing.
 */
export function windowNote(root, line, row) {
  const spec = line.draw?.sizeByFormat?.[row.format];
  if (!spec) return '';
  const [pw, ph] = spec.split('x').map(Number);
  if (!pw || !ph) return '';

  /* Wrapped like everything else in a commission. These are pasted into image
     models and read by people, and one 140-column line in a block of 75s reads
     as something bolted on afterwards - which it is, and it should not look it. */
  const wrap = (text, width = 75) => text.split(' ').reduce((lines, word) => {
    const last = lines[lines.length - 1];
    if (last && `${last} ${word}`.length <= width) lines[lines.length - 1] = `${last} ${word}`;
    else lines.push(word);
    return lines;
  }, []).join('\n');

  const round = (n) => Math.round(n * 100);
  const band = (keep) => [round((1 - keep) / 2), 100 - round((1 - keep) / 2)];

  let win = null;
  let provenance = '';
  let extra = '';

  if (line.id === 'buildingtiles') {
    /* A tile's window is its CUT, and the cut is the shape. Nothing narrows it -
       there is no wordiest-card-in-the-deck here - so it is measured off the
       footprint and is exact. */
    const box = boxOf(row.tile.cells, 1);
    win = { w: box.w, h: box.h };
    /* Which way the PIECE reads, which is not the same question as which page it
       is drawn on and is the one a composition gets wrong. The footprint's own
       aspect answers it, so it cannot drift from the shape the way twenty-three
       hand-written FRAMING blocks did. */
    const reads = box.w / box.h > 1.25 ? 'ACROSS rather than up - the mass belongs in a wide band with ground running out to left and right'
      : box.w / box.h < 0.8 ? 'UP rather than across - the mass belongs in a tall band with ground above and below'
      : 'square - no long axis to compose along';
    provenance = `(Worked out from this tile's own ${row.tile.shape} footprint, ` +
      `${row.tile.cells.length} cell${row.tile.cells.length === 1 ? '' : 's'}, on the ${pw} x ${ph} page it is drawn at. ` +
      'It is not a rule of thumb.)' +
      ` The cut piece reads ${reads}; where the composition above says otherwise, this wins.`;

    /* The one thing a card brief never has to say: a solid label band is printed
       over part of the piece, and whatever is drawn under it is gone. Said as a
       corner rather than as a band down the page, because that is what it is
       now - it hugs one edge instead of crossing the middle. */
    const T = readJson(join(root, 'data', 'components.json')).buildingTile;
    const band = bandOf(row.tile.cells, 1, T.nameBand.heightPerCell);
    extra = wrap('LABEL BAND. A solid band carrying this tile\'s name is printed along the ' +
      `${T.nameBand.edge} edge of the piece, running parallel to it and about ` +
      `${Math.round((band.height / box.h) * 100)}% of the piece's height deep at its deepest. ` +
      'It is in the same corner on every tile in this set. Whatever is drawn under ' +
      'it is covered, so KEEP THE IMPORTANT DETAIL OUT OF THAT CORNER - not empty, ' +
      'which on a drawing this small looks like a mistake, but ground, water, wall, ' +
      'grass, spoil: something the piece can afford to lose. Never the door, the ' +
      'working end, the one thing the tile is of. The subject is drawn from above ' +
      'and to the left, so the lit face and the business of it fall to the right ' +
      'anyway - this is asking you to keep them there.');

  } else if (line.id === 'cards') {
    /* Every FRAMING block in docs/art/prompts/ names a band - "inside the middle
       70% of the page height" - and that figure is typed, identical across every
       deck, and not derived from anything. It is also, on the monsters deck,
       wrong: a 1.10 window on an A4 page keeps 64.2% of its height, so a brief
       promising 70% is promising room that does not exist. Vhalrik's crown was
       drawn to the top margin against a band that could never have held it, and
       the crop had to spend the tips of his horns.

       So the commission says the real number, worked out the way everything else
       here is worked out - the deck's own card window over the page the deck's
       own plateFormat asks for. Silent when it cannot be sure: a deck with no
       card built yet has no window to read, and a guess is worse than nothing. */
    if (!row.group) return '';
    const components = readJson(join(root, 'data', 'components.json'));
    const deck = components.decks.find((d) => d.name === row.group);
    if (!deck) return '';
    for (const card of cardsOfDeck(root, deck)) {
      const svg = join(root, 'docs', 'cards', `${card.cardCode}.svg`);
      if (!existsSync(svg)) continue;
      const hit = readFileSync(svg, 'utf8')
        .match(/id="portrait-window"><rect x="[\d.]+" y="[\d.]+" width="([\d.]+)" height="([\d.]+)"/);
      if (hit) { win = { w: Number(hit[1]), h: Number(hit[2]) }; break; }
    }
    if (!win) return '';
    provenance = `(Worked out from this deck's card window, ${win.w} x ${win.h}, ` +
      `on the ${pw} x ${ph} page this deck is drawn at. It is not a rule of thumb.)`;
  } else {
    return '';
  }

  const aspect = win.w / win.h;
  const keepW = Math.min(1, (ph * aspect) / pw);
  const keepH = Math.min(1, pw / aspect / ph);
  const cut = line.id === 'buildingtiles' ? 'tile cut' : 'card cut';
  const join2 = (text) => (extra ? `${text}\n\n${extra}` : text);

  if (keepW > 0.995 && keepH > 0.995) {
    return join2(wrap(`WINDOW. The ${cut} from this plate keeps very nearly the whole page, ` +
      `so the FRAMING band above is the only constraint. ${provenance}`));
  }
  const parts = [];
  if (keepH <= 0.995) {
    parts.push(`only the middle ${round(keepH)}% of its height - everything that matters ` +
      `must sit between ${band(keepH)[0]}% and ${band(keepH)[1]}% down the page`);
  }
  if (keepW <= 0.995) {
    parts.push(`only the middle ${round(keepW)}% of its width - between ` +
      `${band(keepW)[0]}% and ${band(keepW)[1]}% across`);
  }
  return join2(wrap(`WINDOW. This plate is cut down to a ${line.unit}, and the ${line.unit} keeps ` +
    `${keepW > 0.995 ? 'the full width of the page but ' : ''}${parts.join(', and ')}. ` +
    `Outside that band nothing can be relied on, whatever else this brief says. ${provenance}`));
}

/* ------------------------------------------------------------------ subjects */

/**
 * The cards of one deck, whatever file they live in and whatever they are called
 * in it. A deck names its source; this is the one place that knows how to open
 * one, which is why tools/aim-preview.mjs and tools/draw-item.mjs ask here
 * rather than each guessing which array in a file is the deck. Two decks share
 * items.json and the split between them is a class, so guessing gets it wrong:
 * a talisman found by the items deck is aimed at a plate that does not exist.
 */
export function cardsOfDeck(root, deck) {
  const file = readJson(join(root, 'data', deck.source));
  /* Which array in the file, and then which of its rows. The first is a switch
     because a file's collection is its own business and the manifest already
     names it; the second is NOT, any more - a deck's slice is declared on the
     deck (components.json decks[].sourceFilter) and resolved once, in
     docs/js/decks.js, for this tool, the card builder and the explorer alike.

     It was a switch here too, and the same list was written out in two other
     files. Splitting the weapons and the armour out of the items deck meant
     editing all three or having them disagree about which cards existed - which
     is exactly the failure components.json's own comment promises against when
     it says adding a deck is an entry there plus a content file. */
  const collection = {
    characters: () => file.characters,
    vehicles: () => file.vehicles,
    monsters: () => file.monsters,
    modifications: () => file.modifications,
    spells: () => file.spells,
    events: () => file.cards,
    quests: () => file.quests,
    tasks: () => file.tasks,
    plants: () => file.cards,
    ports: () => file.ports,
    campaign: () => file.cards,
    tools: () => file.tools,
    items: () => file.items,
    weapons: () => file.items,
    armour: () => file.items,
    talismans: () => file.items,
    potions: () => file.items,
    buildings: () => file.buildings,
  }[deck.id];
  if (!collection) throw new Error(`the mint does not know which collection the ${deck.id} deck deals`);
  return (collection() || [])
    .filter((c) => matchesFilter(c, deck.sourceFilter))
    .filter((c) => c.cardCode);
}

/**
 * One line's subjects, flattened to the shape the queue reports. `deferred` is
 * the part of a line that is declared and not being chased - a deck with
 * `minting: false` - and is reported rather than hidden, because a deck nobody
 * is illustrating this month is a decision, not an absence.
 */
function subjectsOf(root, line) {
  const rows = [];
  const deferred = [];
  const generated = [];

  if (line.id === 'cards') {
    const components = readJson(join(root, 'data', 'components.json'));
    for (const deck of components.decks) {
      const cards = cardsOfDeck(root, deck);
      if (!deck.minting) {
        deferred.push({ name: deck.name, count: cards.length, format: deck.plateFormat });
        continue;
      }
      for (const card of cards) {
        rows.push({
          id: card.id ?? card.cardCode,
          code: card.cardCode,
          name: card.name,
          group: deck.name,
          format: deck.plateFormat,
          plate: plateIdFor(deck, card),
          briefFile: deck.promptFile,
          /* A deck whose plates are GENERATED still has every step a deck has -
             a brief, a plate, a framing entry - and the queue reports it exactly
             like any other. What changes is only who is waiting: a missing plate
             on this deck is a tool that has not been run, not an artist who has
             not answered, and the queue says which. Same field, same reason, as
             a map plate.kind.

             Per CARD, not per deck: the escape hatch is deleting one card's
             plate block, and a card with no parts to draw from is an artist's
             again - tools/draw-item.mjs will not touch it, so nothing else may
             call it generated either. */
          drawnBy: deck.plateKind === 'generated' && (card.plate?.parts?.length || deck.plateSource === 'map') ? deck.drawnBy : null,
          subject: card,
        });
      }
    }
    return { rows, deferred, generated };
  }

  if (line.id === 'maps') {
    const dir = join(root, 'data', line.subjectsFrom.dir);
    if (!existsSync(dir)) return { rows, deferred, generated };
    for (const file of readdirSync(dir).filter((f) => f.endsWith(line.subjectsFrom.ext)).sort()) {
      const map = readJson(join(dir, file));
      /* A GENERATED map has no handover to track. There is no artist, so there
         is no step anybody is waiting on: tools/draw-map.mjs grows it from its
         own commission and draws it. It is reported rather than chased - the
         posture build-minimaps.mjs already takes for a sheet, "generated, not
         commissioned". Setting plate.kind back to "drawn" puts it in the queue
         at DRAW exactly as before. */
      if (map.plate?.kind === 'generated') {
        generated.push({ id: map.id, name: map.name, grid: `${map.grid?.cols ?? '?'} × ${map.grid?.rows ?? '?'}`, plate: map.plate.file });
        continue;
      }
      rows.push({
        id: map.id,
        code: map.id,
        name: map.name,
        group: `${map.grid?.cols ?? '?'} × ${map.grid?.rows ?? '?'}`,
        format: line.plate.format,
        plate: map.id,
        briefFile: line.brief.file,
        subject: map,
      });
    }
    return { rows, deferred, generated };
  }

  if (line.id === 'buildingtiles') {
    /* Two files in - buildings and the sown crops - and one kind of subject out.
       The FOOTPRINT is not read anywhere: it is worked out from the subject's own
       numbers by tools/lib/tiles.mjs, so a building that grows a worker slot grows
       its tile and the queue says so without anybody editing a tile file. There
       is no tile file.

       `subject` is the assembled tile rather than the building, because the tile
       is what is being minted and half of what a brief needs - the shape, the
       cells, the word on the back - is derived. See lines.buildingtiles
       .$subjectRequiresNote in data/mint.json. */
    for (const tile of tileSubjects(root)) {
      /* ONE subject per tile. It was two while the back was drawn - the building
         finished, and the same ground with the work not yet done - and the back is
         not drawn any more: it is the face's plate with the colour run not laid
         on. There is no second picture, so there is no second brief, no second
         framing entry and no second step, which is to say no second subject.
         platesOf is the one place that arithmetic lives. */
      for (const plate of platesOf(tile)) {
        rows.push({
          id: plate.replace(/^tile-/, ''),
          code: plate.replace(/^tile-/, ''),
          name: tile.name,
          group: tile.group,
          format: formatFor(tile.cells, line.draw?.sizeByFormat),
          plate,
          briefFile: line.brief.file,
          tile,
          side: 'face',
          subject: tile,
        });
      }
    }
    return { rows, deferred, generated };
  }

  /* A shelved line has no source to read, which is the point of it being
     shelved: nothing is enumerated and nothing is chased. */
  return { rows, deferred, generated };
}


/**
 * A bare id off a command line -> the plate it names, on whichever line it is on.
 *
 * Three tools asked this and each carried its own copy of the answer -
 * plate-map, aim-preview and aim-solve - which was survivable while there was
 * one line with plates on it and stopped being survivable the moment there were
 * two. A tile id typed at any of them resolved to nothing and the tool went
 * looking for a plate called `hut`.
 *
 * It is the mint's question, so it is asked here, and it is the same dull
 * one-branch-per-line switch as everything else in this file. `kind` says what
 * was found so a caller can ask the right follow-up question - a card has a
 * window read off the built card, a tile has one that IS its own footprint.
 *
 * An id nothing claims comes back as a bare plate with `kind: null`, so a plate
 * can still be aimed before anything in data/ has been wired up to it.
 */
export function resolvePlate(root, input) {
  const components = readJson(join(root, 'data', 'components.json'));
  for (const deck of components.decks) {
    if (!deck.source || !existsSync(join(root, 'data', deck.source))) continue;
    let cards;
    try { cards = cardsOfDeck(root, deck); } catch { continue; }
    for (const card of cards) {
      let plate;
      try { plate = plateIdFor(deck, card); } catch { continue; }
      if (plate === input || card.cardCode === input) {
        return { kind: 'card', plate, code: card.cardCode, deck, card, tile: null };
      }
    }
  }
  for (const tile of tileSubjects(root)) {
    for (const plate of platesOf(tile)) {
      const code = plate.replace(/^tile-/, '');
      if (plate === input || code === input) {
        return { kind: 'tile', plate, code, deck: null, card: null, tile, side: 'face' };
      }
    }
  }
  return { kind: null, plate: input, code: null, deck: null, card: null, tile: null };
}

/* --------------------------------------------------------------------- probes */

/** Where a line's plate for this subject would be, relative to the repository. */
export function platePath(line, row) {
  return `${line.plate.dir}/${row.plate}${line.plate.ext}`;
}

/**
 * Has the plate been tied back to the data? A card is tied by a framing entry, a
 * map by the board read off it. Same step, two contracts, one question.
 */
function aimOf(root, line, row) {
  if (line.id === 'cards') {
    const framing = readJson(join(root, line.aim.file));
    const entry = framing.plates[row.plate];
    return { done: !!entry, extra: { focal: !!(entry && entry.focal) } };
  }
  if (line.id === 'buildingtiles') {
    /* A tile is tied to its plate exactly as a card is - a subject box, in the
       same file. What differs is the window it will be read through, and that is
       tools/validate-framing.mjs's business rather than this one's. */
    const framing = readJson(join(root, line.aim.file));
    const entry = framing.plates[row.plate];
    return { done: !!entry, extra: { focal: !!(entry && entry.focal) } };
  }
  if (line.id === 'maps') {
    const gaps = missing(row.subject, line.boardRequires);
    const rows = row.subject.rows;
    const traced = Array.isArray(rows) && rows.length > 0;
    return { done: traced && gaps.length === 0, extra: { traced, gaps } };
  }
  return { done: false, extra: {} };
}

/* --------------------------------------------------------------------- survey */

/**
 * Every line in the mint, with every subject placed on a step and everything
 * that is wrong with it said out loud.
 *
 * Three channels out, because they are fixed by three different people:
 *
 *   step      missing work. Whose turn it is, and that is the queue's whole job.
 *   problems  a broken contract. A commission that never said what its terrain
 *             budget is cannot be handed to an artist at all.
 *   notes     an observation that is true and is nobody's turn. A plate under
 *             the declared size renders fine and caps how large it can print.
 */
/* ------------------------------------------------------------ plate minimums */

const mmToPx = (mm, dpi) => Math.round((mm / 25.4) * dpi);

/**
 * The proportion of the page a subject on this line is drawn on - width over
 * height - read off the line's own `draw.sizeByFormat` for the row's format,
 * which is the one place a format's shape is written down. A format with no
 * entry is taken as square, which is the shape that asks for the fewest pixels
 * and so never over-asks.
 */
export function pageAspectOf(line, row) {
  const spec = line.draw?.sizeByFormat?.[row?.format];
  if (!spec) return 1;
  const [w, h] = spec.split('x').map(Number);
  return w && h ? w / h : 1;
}

/**
 * Which of the line's declared page shapes a delivered plate was actually drawn
 * on: the NEAREST one, off the same `draw.sizeByFormat` table, rather than a
 * tolerance somebody typed.
 *
 * A tolerance was the obvious thing and it is the wrong thing. Every character
 * and monster plate in the repository was generated at 1055 x 1491 - true A4,
 * 1:root-two - against a format called "A4 portrait" whose declared size is
 * 1024 x 1536, which is 2:3. That is a 6% disagreement on forty-nine plates
 * that were all correct, all accepted, and all the shape the generator makes
 * for that page. Any tolerance loose enough to keep them is loose enough to be
 * worth nothing, and any tolerance tight enough to mean something refuses the
 * whole back catalogue.
 *
 * The distinction that actually matters is not how near a page is to its
 * declared ratio; it is WHICH OF THE THREE it is. Square, portrait and
 * landscape sit an even ln(1.5) apart in log-ratio - the only scale-free way to
 * compare two proportions - so classifying is unambiguous and needs no figure
 * at all. A square page handed to a landscape deck is a third of the drawing
 * thrown away at the crop, and that is what this catches.
 *
 * Returns { format, aspect, distance } for the nearest declared shape, or null
 * where the line declares no table to classify against.
 */
export function nearestFormat(line, width, height) {
  const table = line?.draw?.sizeByFormat;
  if (!table || !width || !height) return null;
  const got = width / height;
  let best = null;
  for (const [format, spec] of Object.entries(table)) {
    const [w, h] = String(spec).split('x').map(Number);
    if (!w || !h) continue;
    const distance = Math.abs(Math.log(got / (w / h)));
    if (!best || distance < best.distance) best = { format, aspect: w / h, distance };
  }
  return best;
}

/**
 * How densely a landed plate prints through a window, in dots per inch, at a
 * print scale. The crop keeps the largest sub-rectangle of the plate with the
 * window's aspect, so the density is whichever axis binds - the plate's width
 * over the window's, or its height over the window's - and never more than
 * either. Used by tools/validate-framing.mjs to report every deck's real
 * figure, and the reason data/mint.json's floor is only ever a floor.
 */
export function printDpi(plate, windowMm, scale = 1) {
  const perMm = Math.min(plate.width / windowMm.w, plate.height / windowMm.h);
  return Math.round((perMm * 25.4) / scale);
}

/* components.json, once per process rather than once per subject. */
let stockCache = null;
const cardStock = (root) => (stockCache ??= readJson(join(root, 'data', 'components.json')).stock);

/**
 * How many pixels a plate on this line needs on its long side - DERIVED from
 * what the finished artefact is physically printed at, not typed into
 * data/mint.json.
 *
 * Same reasoning as tools/build-board.mjs deriving a track column from the
 * paper: a number somebody types is a number that goes stale the day the thing
 * it describes changes size. The cards line carried a flat 4000 px for exactly
 * that reason - it is an A1 MAP's requirement, and it was reporting every card
 * plate ever accepted as a failure against a contract cards never had.
 *
 * One branch per line, like subjectsOf and aimOf, and for the same reason.
 *
 * Returns { min, want, from } in pixels; a zero means this line does not
 * constrain the plate's size.
 */
export function minLongSideFor(root, line, row) {
  const spec = line.plate?.minLongSide;
  if (!spec) {
    return { min: line.plate?.minLongSidePx ?? 0, want: line.plate?.wantLongSidePx ?? 0, from: 'declared' };
  }

  if (line.id === 'cards') {
    /* A plate is shown in a card's picture window, and the window can never be
       larger than the safe area - the frame, the stat strip and the story rail
       all take theirs first. So the safe area is the most pixels a plate can
       ever be asked for, and asking for the trim size or the bleed would be
       asking for pixels no window has room to spend.

       Cut to the PAGE'S OWN SHAPE. A square plate is never shown through a
       window taller than it is wide by more than the crop can slide, so the
       pixels it is asked for are a square cut from the safe area, not the safe
       area's long side: measured that way, every square plate ever accepted
       here was 45% "short" of a figure no window could have spent.

       Then scaled by the largest print anything a card feeds is ever put to:
       the rulebook's half-page section, twice the card. data/mint.json says
       why the numbers are what they are. */
    const { card } = cardStock(root);
    const safe = {
      w: Math.min(card.widthMm, card.heightMm) - 2 * (card.safeMarginMm ?? 0),
      h: Math.max(card.widthMm, card.heightMm) - 2 * (card.safeMarginMm ?? 0),
    };
    const page = pageAspectOf(line, row);
    const scale = spec.printScale ?? 1;
    /* The largest box of the page's aspect inside the safe area, long side. */
    const box = page >= 1
      ? { w: safe.w, h: safe.w / page }
      : { w: Math.min(safe.w, safe.h * page), h: Math.min(safe.h, safe.w / page) };
    const longMm = Math.max(box.w, box.h) * scale;
    const shape = page > 1.05 ? 'landscape' : page < 0.95 ? 'portrait' : 'square';
    return {
      min: mmToPx(longMm, spec.dpi),
      want: mmToPx(longMm, spec.wantDpi),
      from: `a ${shape} card window of ${Number(box.w.toFixed(1))} x ${Number(box.h.toFixed(1))} mm ` +
        `printed at ${scale} x card size, ${spec.dpi} dpi`,
      scale,
      dpi: spec.dpi,
      wantDpi: spec.wantDpi,
    };
  }

  if (line.id === 'maps') {
    /* The widest sheet layout this map says it can be printed at. A generated
       plate is vector, so it has no long side and nothing to fall short of. */
    if (row?.subject?.plate?.kind === 'generated') return { min: 0, want: 0, from: 'generated, vector' };
    const presets = row?.subject?.print?.presets ?? [];
    const longMm = Math.max(0, ...presets.map((p) => p.mapWidthMm ?? 0));
    if (!longMm) return { min: 0, want: 0, from: 'no print preset yet' };
    return {
      min: mmToPx(longMm, spec.dpi),
      want: mmToPx(longMm, spec.wantDpi),
      from: `a ${longMm} mm sheet at ${spec.dpi} dpi`,
    };
  }

  if (line.id === 'buildingtiles') {
    /* The biggest a tile could ever be cut, not the size it is cut today. A tile
       is one world hex across, and the largest hex any map declares is the one a
       plate has to hold up at - a plate drawn to the small preset can never be
       recut for the large one, and pixels that were never drawn are gone. */
    const hex = largestHexMm(root);
    const box = boxOf(row?.tile?.cells ?? [{ q: 0, r: 0 }], hex.mm);
    const longMm = Math.max(box.w, box.h);
    return {
      min: mmToPx(longMm, spec.dpi),
      want: mmToPx(longMm, spec.wantDpi),
      from: `a ${Number(longMm.toFixed(1))} mm tile at ${spec.dpi} dpi - the ${hex.map} ${hex.preset} hex, the largest any map declares`,
    };
  }

  return { min: 0, want: 0, from: 'no rule' };
}

export function survey(root = HERE) {
  const mint = readMintFile(root);
  const out = { mint, lines: [], problems: [], notes: [] };

  for (const line of mint.lines) {
    const entry = { line, rows: [], deferred: [], generated: [], shelved: line.status === 'shelved' };
    /* One bucket per distinct floor. A line's floor is derived per SUBJECT - a
       portrait page is asked for more pixels than a square one - so a note that
       quoted one figure for the whole line would quote the wrong one for half
       of it. Keyed by the provenance string, which is what the note prints. */
    const bounds = new Map();
    /* Landed plates drawn on a page their brief did not ask for. Same shape of
       finding as the floor buckets below and reported the same way - once per
       line, with the count - because it is the same finding every time and
       thirty copies of it would bury the rows that are somebody's turn. */
    const offPage = [];
    if (!entry.shelved) {
      const { rows, deferred, generated } = subjectsOf(root, line);
      entry.deferred = deferred;
      entry.generated = generated;

      for (const row of rows) {
        for (const gap of missing(row.subject, line.subjectRequires)) {
          out.problems.push(
            `${line.id}/${row.code}: the commission does not say \`${gap}\` — see data/mint.json lines.${line.id}.subjectRequires`
          );
        }

        /* A plate a tool cuts from something that already exists (a port card's
           window onto the map) has no artist to brief, so it has no brief to
           miss. A deck says so by declaring no promptFile. */
        const hasBrief = row.drawnBy && !row.briefFile
          ? true
          : briefedIn(root, line.brief.dir, row.briefFile ?? line.brief.file).has(row.plate);
        const file = join(root, platePath(line, row));
        const hasPlate = existsSync(file);
        const aim = aimOf(root, line, row);

        let longSide = 0;
        let unreadable = null;
        const size = minLongSideFor(root, line, row);
        if (hasPlate) {
          /* A plate somebody else supplied may not be readable at all. That is
             this one plate's problem and must not take the queue down with it -
             the queue is the tool you run to find out what is wrong. */
          unreadable = pngProblem(file);
          if (unreadable) {
            out.problems.push(`${line.id}/${row.code}: the plate at ${platePath(line, row)} ${unreadable}`);
          } else {
            const { width, height } = pngSize(file);
            const drawnOn = nearestFormat(line, width, height);
            if (drawnOn && row.format && drawnOn.format !== row.format) {
              offPage.push({ code: row.code, plate: row.plate, asked: row.format, drawnOn: drawnOn.format, size: `${width}x${height}` });
            }
            if (size.min) {
              longSide = Math.max(width, height);
              if (!bounds.has(size.from)) bounds.set(size.from, { ...size, seen: 0, undersized: [], belowWant: [] });
              const bucket = bounds.get(size.from);
              bucket.seen += 1;
              if (longSide < size.min) bucket.undersized.push({ code: row.code, longSide });
              else if (size.want && longSide < size.want) bucket.belowWant.push({ code: row.code, longSide });
            }
          }
        }

        entry.rows.push({
          ...row,
          hasBrief,
          hasPlate,
          longSide,
          /* What this subject's plate is asked to be, so a tool writing a brief
             or a marker does not have to derive it a second time. */
          size,
          hasAim: aim.done,
          aimExtra: aim.extra,
          unreadable,
          /* An unreadable plate has not arrived. Leaving the subject at DRAW is
             what puts it back on the artist's worklist, which is where it goes.
             Nor has the painted plate of a record wearing a stand-in cut from
             its look sheet (tools/standin-plate.py, `plateStandIn`). */
          standIn: row.subject?.plateStandIn ?? null,
          step: !hasBrief && (!hasPlate || row.subject?.plateStandIn) ? 'write' : (!hasPlate || unreadable || row.subject?.plateStandIn) ? 'draw' : !aim.done ? 'aim' : 'minted',
        });
      }

      /* Which of this line's subjects are drawn by a tool in this repository
         rather than by somebody with a pen. One line, like the size note: it is
         a standing fact about the line, and repeating it per subject would bury
         the rows that are actually somebody's turn. */
      const generatedRows = entry.rows.filter((r) => r.drawnBy);
      if (generatedRows.length) {
        const tools = [...new Set(generatedRows.map((r) => r.drawnBy))];
        const decks = [...new Set(generatedRows.map((r) => r.group))];
        out.notes.push(
          `${line.id}: ${generatedRows.length} of ${entry.rows.length} plates are GENERATED, not commissioned - ` +
            `${decks.join(' and ')}, drawn by ${tools.map((t) => `\`node ${t}\``).join(', ')} from the card's own data. ` +
            `They go through the same four steps as anything else and they are nobody's turn to draw: ` +
            `delete one and the tool puts it back.`
        );
      }

      /* One line per floor, not thirty per line. A plate under the declared size
         is a real finding and it is the SAME finding every time - re-render for
         print, or accept that these are screen plates - so it is reported once
         per floor, with the count and the worst of them, rather than once per
         subject. A plate under the floor is a plate the shipping gate would have
         refused: it predates the gate, or it came in round it. */
      for (const bucket of bounds.values()) {
        const { seen, undersized, belowWant } = bucket;
        if (undersized.length) {
          const worst = undersized.reduce((a, b) => (a.longSide <= b.longSide ? a : b));
          out.notes.push(
            `${line.id}: ${undersized.length} of ${seen} plates are under the ${bucket.min} px long side ` +
              `this line needs — ${bucket.from} — smallest is \`${worst.code}\` at ${worst.longSide} px. ` +
              `They render fine on screen and they are the limit on how large the artefact can be printed.`
          );
        } else if (belowWant.length) {
          const worst = belowWant.reduce((a, b) => (a.longSide <= b.longSide ? a : b));
          out.notes.push(
            `${line.id}: every plate clears the ${bucket.min} px floor (${bucket.from}), and ${belowWant.length} of ` +
              `${seen} are under the ${bucket.want} px this line would want for print — smallest is ` +
              `\`${worst.code}\` at ${worst.longSide} px. That is an aspiration, not a fault.`
          );
        }
      }

      /* A plate on the wrong page is a plate the crop is quietly throwing a
         third of away, and it is not fixable after the fact any more than a
         missing pixel is: it has to be drawn again. These predate the shape
         gate in tools/ship-art.mjs, which refuses one now. */
      if (offPage.length) {
        out.notes.push(
          `${line.id}: ${offPage.length} landed plate${offPage.length === 1 ? ' is' : 's are'} drawn on a page the brief did not ask for — ` +
            offPage.map((p) => `\`${p.plate}\` asks for ${p.asked} and is ${p.size}, ${/^[aeiou]/i.test(p.drawnOn) ? 'an' : 'a'} ${p.drawnOn} page`).join('; ') +
            `. The card or tile window still cuts to the shape the brief names, so what the wrong page added is thrown away. ` +
            `Redrawing on the right page is the only fix; \`node tools/aim-preview.mjs\` shows what is being lost.`
        );
      }
    }
    out.lines.push(entry);
  }

  return out;
}

/** The rows of one line on one step. */
export const at = (entry, step) => entry.rows.filter((r) => r.step === step);
