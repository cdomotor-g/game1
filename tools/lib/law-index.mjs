/**
 * The index to the rules: one model, read by both books.
 *
 * tools/build-law.mjs prints it as the back leaves of The Law of the Land,
 * pointing at clause numbers; tools/build-book.mjs prints it as the last section
 * of The Almanac, pointing at chapters and their heads. Nothing in it is typed:
 * every word it lists, and every place it lists the word at, is read off the
 * chapters and the data.
 *
 *   the general index   the rules' own words. A `##`/`###` head is a word the
 *                       rules are organised by, and its section is where it is
 *                       DEFINED; a word set in **bold** in a clause is a word the
 *                       rules define there. Every other clause that uses the word
 *                       is a mention. A section's subsections are its
 *                       sub-entries, and "see also" ties two words when either
 *                       one's definition uses the other.
 *
 *   the index of things every named thing in the game that a rule mentions,
 *                       under the kind of thing it is. Which collections are
 *                       things is declared already - the decks in
 *                       components.json and the nodes of data/graph.json - so
 *                       a new deck or a new node is indexed with no edit here.
 *
 *   the schedule        every {{data.path}} a rule takes a number from, what it
 *                       prints today, and the clauses that print it: the table
 *                       that answers "if this number moves, which rules move".
 *
 * A word the index matches as a word, not a substring: "wear" is not found in
 * "wearing" or "swear", and a plural in s, es or ies counts as the word.
 */
import { cardsOfDeck } from './mint.mjs';
import { escapeHtml as esc } from './docpage.mjs';

const ARTICLE = /^(the|a|an)\s+/i;
const straight = (s) => String(s ?? '').replace(/[‘’]/g, "'").replace(/[“”]/g, '"');
/** The key two spellings of one word share: lower case, no article, no plural. */
const keyOf = (s) => straight(s).replace(/^\d+\.\s+/, '').replace(/^[A-Z],\s+/, '').toLowerCase().replace(ARTICLE, '').replace(/\s+/g, ' ').trim();
const reEsc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
const wordRe = (k) => {
  const stem = k.endsWith('y') ? `(?:${reEsc(k)}|${reEsc(k.slice(0, -1))}ies)` : `${reEsc(k)}(?:s|es)?`;
  return new RegExp(`(?<![a-z0-9])${stem}(?![a-z0-9])`);
};
/** How a word is printed at the head of its entry: no article, a capital. */
const headOf = (s) => {
  let t = straight(s).replace(/^\d+\.\s+/, '').replace(/^[A-Z],\s+/, '').replace(ARTICLE, '').trim();
  /* a label set in capitals on a card or a table is a word like any other here */
  if (/[A-Z]{2}/.test(t) && t === t.toUpperCase()) t = t.toLowerCase();
  return t.charAt(0).toUpperCase() + t.slice(1);
};
const plainMd = (s) => straight(s).replace(/`([^`]+)`/g, '$1').replace(/\*\*?([^*]+)\*?\*/g, '$1').replace(/\[([^\]]+)\]\([^)]*\)/g, '$1').trim();

/* Words of the rules that are too ordinary to be a thing's name in an index of
   things: a rule that says "the market" is not talking about the Market. */
const ORDINARY = new Set(['strike', 'flood', 'glut', 'storms', 'road', 'rail', 'bridge', 'well', 'market', 'mill', 'mine', 'dock',
  'fire', 'earth', 'water', 'air', 'light', 'rest', 'hunt', 'trade', 'build', 'walk', 'sail', 'fish', 'farm']);
/* Words set in bold for emphasis, not because a rule defines them there. */
const NOT_TERMS = new Set(['you', 'your', 'nothing', 'where', 'who', 'what', 'when', 'once', 'back', 'next', 'notes', 'results', 'table',
  'players', 'each player', 'every', 'none', 'both', 'not', 'never', 'only', 'always', 'then', 'and', 'or', 'gained', 'spent', 'removing']);
const UNCOUNTED = new Set(['equipment', 'terrain', 'armour', 'transport', 'food', 'mana']);
const pluralOf = (s) => (UNCOUNTED.has(s.toLowerCase()) ? s : (/[^aeiou]y$/.test(s) ? `${s.slice(0, -1)}ies` : /(s|x|ch|sh)$/.test(s) ? `${s}es` : `${s}s`));

/**
 * Every clause of the chapters as the index reads it. `parts` is
 * [{ num, title, file, children }] - the Law's tree, numbered - and `textOf(node,
 * part)` gives a clause's words as plain text, its tokens resolved.
 */
/* a head's mark (![staple](…) Staple) is a picture, not a word of it */
const noImg = (s) => s.replace(/!\[[^\]]*\]\([^)]*\)\s*/g, '');
export function indexNodes(parts, textOf) {
  const out = [];
  for (const p of parts) {
    const walk = (list, sec, sub) => {
      for (const n of list) {
        if (n.status === 'repealed' || n.status === 'stub') continue;
        let s = sec; let u = sub;
        if (n.kind === 'section') { s = n; u = null; }
        if (n.kind === 'subsection') u = n;
        out.push({
          num: n.num, kind: n.kind, part: p.num, partTitle: p.title, file: p.file,
          title: n.title ? plainMd(textOf({ ...n, src: noImg(n.title) }, p, true)) : null,
          src: n.src ?? '', text: ` ${straight(textOf(n, p)).toLowerCase()} `,
          sec: s && { num: s.num, slug: s.slug, title: plainMd(textOf({ ...s, src: noImg(s.title) }, p, true)) },
          sub: u && { num: u.num, slug: u.slug, title: plainMd(textOf({ ...u, src: noImg(u.title) }, p, true)) },
        });
        walk(n.children ?? [], s, u);
      }
    };
    walk(p.children, null, null);
  }
  return out;
}

/** The things the game names, grouped by kind: decks first, then the graph's nodes. */
function thingsOf(root, data, manifest) {
  const groups = []; const seen = new Set();
  const add = (label, rows) => {
    const names = [];
    for (const r of rows ?? []) {
      for (const name of [r?.name, r?.shortName]) {
        if (typeof name !== 'string' || name.length < 3) continue;
        const k = keyOf(name);
        if (seen.has(k) || ORDINARY.has(k)) continue;
        seen.add(k); names.push(name);
      }
    }
    const same = groups.find((g) => g.label === label);
    if (same) same.names.push(...names); else if (names.length) groups.push({ label, names });
  };
  for (const deck of data.components.decks) {
    let rows = [];
    try { rows = cardsOfDeck(root, deck); } catch { rows = []; }
    add(deck.name, rows);
  }
  const atPath = (path) => {
    const [key, ...rest] = path.split('.');
    const ds = manifest?.datasets?.find((d) => d.key === key);
    const base = data[key];
    if (!base) return [];
    const coll = ds?.collection ? ds.collection.split('.').reduce((o, k) => o?.[k], base) : null;
    if (!rest.length) return Array.isArray(coll) ? coll : [];
    const direct = rest.reduce((o, k) => o?.[k], base);
    if (Array.isArray(direct)) return direct;
    return Array.isArray(coll) ? coll.flatMap((r) => rest.reduce((o, k) => o?.[k], r) ?? []) : [];
  };
  for (const node of data.graph?.nodes ?? []) {
    const label = node.name.split(' ').map((w, i, a) => (i === a.length - 1 ? pluralOf(w) : w)).join(' ');
    add(label.charAt(0).toUpperCase() + label.slice(1), atPath(node.id));
  }
  return groups;
}

/**
 * The index. `nodes` from indexNodes; `figure(token, node)` gives what a
 * {{token}} prints, as plain text. Returns
 *   general  [{ head, refs:[num], defs:[num], subs:[{ head, refs, defs }], also:[head] }]
 *   things   [{ label, entries:[{ head, refs }] }]
 *   figures  [{ label, rows:[{ token, value, refs }] }]
 * with refs as clause numbers in reading order, and a lookup from a number to
 * its node.
 */
export function buildIndex({ root, data, manifest, nodes, figure }) {
  const byNum = new Map(nodes.map((n) => [n.num, n]));
  const order = new Map(nodes.map((n, i) => [n.num, i]));
  const sortNums = (a) => [...new Set(a)].sort((x, y) => order.get(x) - order.get(y));

  /* ------------------------------------------------------ the rules' words */
  const terms = new Map(); /* key -> { head, defs:Set, match:boolean, heading:num|null, subOf:key|null } */
  const term = (raw, { def, match, heading = null }) => {
    const head = headOf(raw);
    const key = keyOf(raw);
    if (!key || key.length < 3 || !/^[a-z]/.test(key) || NOT_TERMS.has(key)) return null;
    let t = terms.get(key);
    if (!t) { t = { key, head, defs: new Set(), match: false, headings: [] }; terms.set(key, t); }
    if (def) t.defs.add(def);
    if (match) t.match = true;
    if (heading) t.headings.push(heading);
    return t;
  };
  const subsOf = new Map(); /* section term key -> subsection term keys */
  for (const n of nodes) {
    if (n.kind === 'section' || n.kind === 'subsection') {
      /* "Burden: what a figure carries" is filed under its word, burden */
      const title = n.title.includes(':') ? n.title.split(':')[0] : n.title;
      const words = title.replace(ARTICLE, '').split(/\s+/).length;
      const t = term(title, { def: n.num, match: words <= 3, heading: n.num });
      if (t && n.kind === 'subsection' && n.sec) {
        const sk = keyOf(n.sec.title.split(':')[0]);
        if (!subsOf.has(sk)) subsOf.set(sk, new Set());
        subsOf.get(sk).add(t.key);
      }
      continue;
    }
    for (const m of n.src.matchAll(/\*\*([^*]+?)\*\*/g)) {
      let w = m[1];
      if (w.includes('{{')) continue;
      w = plainMd(w).replace(/[.:,;!?]+$/, '').trim();
      if (!w || /^open$/i.test(w) || w.split(/\s+/).length > 5 || !/^[A-Za-z]/.test(w) || /^(and|or|but|if|of)\b/i.test(w)) continue;
      term(w, { def: n.num, match: true });
    }
  }
  /* a plural and its singular are one word, filed under the singular */
  for (const [k, t] of [...terms]) {
    const sing = k.endsWith('ies') ? `${k.slice(0, -3)}y` : k.endsWith('es') && terms.has(k.slice(0, -2)) ? k.slice(0, -2) : k.endsWith('s') ? k.slice(0, -1) : null;
    if (!sing || sing === k || !terms.has(sing)) continue;
    const into = terms.get(sing);
    t.defs.forEach((d) => into.defs.add(d)); into.match ||= t.match; into.headings.push(...t.headings);
    terms.delete(k);
    for (const s of subsOf.values()) if (s.delete(k)) s.add(sing);
    if (subsOf.has(k)) { const s = subsOf.get(sing) ?? new Set(); subsOf.get(k).forEach((x) => s.add(x)); subsOf.set(sing, s); subsOf.delete(k); }
  }

  const within = (num, heads) => heads.some((h) => num === h || num.startsWith(`${h}.`));
  const mentions = new Map();
  for (const t of terms.values()) {
    const refs = [];
    if (t.match) {
      const re = wordRe(t.key);
      for (const n of nodes) if (!within(n.num, t.headings) && re.test(n.text)) refs.push(n.num);
    }
    mentions.set(t.key, refs);
  }

  /* see also: two words tie when either one's definition uses the other */
  const defText = (t) => [...t.defs].map((d) => {
    const n = byNum.get(d);
    if (!n) return '';
    if (n.kind !== 'section' && n.kind !== 'subsection') return n.text;
    /* a head defines its word by the clause straight under it */
    const i = order.get(d);
    const next = nodes[i + 1];
    return next && next.num.startsWith(`${d}.`) && next.kind !== 'section' && next.kind !== 'subsection' ? next.text : '';
  }).join(' ');
  /* one way only - A's definition uses B - and never a word so common it ties
     everything to everything */
  const res = new Map([...terms.keys()].map((k) => [k, wordRe(k)]));
  const also = new Map([...terms.keys()].map((k) => [k, []]));
  for (const a of terms.values()) {
    const text = defText(a);
    if (!text) continue;
    for (const b of terms.values()) {
      if (a === b || !b.match || mentions.get(b.key).length > 30) continue;
      if (a.key.includes(b.key) || b.key.includes(a.key)) continue;
      if (res.get(b.key).test(text)) also.get(a.key).push(b.key);
    }
    also.get(a.key).sort((x, y) => mentions.get(x).length - mentions.get(y).length);
  }

  const general = [];
  for (const t of terms.values()) {
    const refs = sortNums([...t.defs, ...mentions.get(t.key)]);
    if (!refs.length) continue;
    const subs = [...(subsOf.get(t.key) ?? [])].filter((k) => terms.has(k) && k !== t.key).map((k) => {
      const s = terms.get(k);
      return { head: s.head.charAt(0).toLowerCase() + s.head.slice(1), refs: sortNums(s.headings), defs: s.headings };
    }).sort((x, y) => keyOf(x.head).localeCompare(keyOf(y.head)));
    const subKeys = new Set(subsOf.get(t.key) ?? []);
    const seeAlso = also.get(t.key).filter((k) => !subKeys.has(k)).slice(0, 4).map((k) => terms.get(k).head).sort((x, y) => keyOf(x).localeCompare(keyOf(y)));
    general.push({ head: t.head, key: t.key, refs, defs: [...t.defs], subs, also: seeAlso });
  }
  general.sort((x, y) => x.key.localeCompare(y.key));

  /* ---------------------------------------------------------- the things */
  const termKeys = new Set(terms.keys());
  const things = [];
  for (const g of thingsOf(root, data, manifest)) {
    const entries = [];
    for (const name of g.names) {
      const k = keyOf(name);
      if (termKeys.has(k)) continue; /* the general index has it, as the rules use it */
      const re = wordRe(k);
      const refs = nodes.filter((n) => re.test(n.text)).map((n) => n.num);
      if (refs.length) entries.push({ head: headOf(name), key: k, refs: sortNums(refs) });
    }
    entries.sort((x, y) => x.key.localeCompare(y.key));
    if (entries.length) things.push({ label: g.label, entries });
  }

  /* -------------------------------------------------------- the schedule */
  const rows = new Map();
  for (const n of nodes) {
    for (const m of n.src.matchAll(/\{\{\s*(?!fig:)([^}]+?)\s*\}\}/g)) {
      const token = m[1];
      if (!rows.has(token)) rows.set(token, { token, value: figure ? figure(token, n) : '', refs: [] });
      rows.get(token).refs.push(n.num);
    }
  }
  const groups = new Map();
  for (const r of rows.values()) {
    r.refs = sortNums(r.refs);
    const path = r.token.replace(/^[a-z]+:/, '');
    const label = path.split('.')[0];
    if (!groups.has(label)) groups.set(label, []);
    groups.get(label).push({ ...r, path });
  }
  const figures = [...groups.entries()].sort(([a], [b]) => a.localeCompare(b))
    .map(([label, rs]) => ({ label, rows: rs.sort((x, y) => x.path.localeCompare(y.path) || x.token.localeCompare(y.token)) }));

  return { general, things, figures, byNum };
}

/* ------------------------------------------------------------- rendering */

/**
 * A list of clause numbers as the Law prints it: the definitions first, in
 * bold; then the mentions, with four or more in one section said once, as the
 * section.
 */
export function lawRefs(refs, defs = []) {
  const d = new Set(defs);
  const link = (num, bold) => `<a href="#s${num}">${bold ? `<b>${num}</b>` : num}</a>`;
  const first = refs.filter((r) => d.has(r)).map((r) => link(r, true));
  const rest = refs.filter((r) => !d.has(r));
  const bySec = new Map();
  for (const r of rest) { const s = r.split('.').slice(0, 2).join('.'); if (!bySec.has(s)) bySec.set(s, []); bySec.get(s).push(r); }
  const out = [];
  for (const [s, rs] of bySec) {
    if (rs.length >= 4) out.push(`<a href="#s${s}" class="thr"><i>all</i> ${s}</a>`);
    else out.push(...rs.map((r) => link(r, false)));
  }
  return [...first, ...out].join(', ');
}

/** An index as HTML entries, for either book; `refs(entry)` formats the places. */
export function entryHtml(e, refs, { cls = 'ixe' } = {}) {
  const subs = (e.subs ?? []).map((s) => `<div class="ixs">${esc(s.head)} ${refs(s)}</div>`).join('');
  const also = e.also?.length ? `<div class="ixa"><i>See also</i> ${e.also.map(esc).join('; ')}</div>` : '';
  return `<div class="${cls}"><span class="ixh">${esc(e.head)}</span> ${refs(e)}${subs}${also}</div>`;
}

/** The first letter an entry is filed under. */
export const letterOf = (e) => (/^[a-z]/i.test(e.key ?? e.head) ? (e.key ?? e.head)[0].toUpperCase() : '#');
