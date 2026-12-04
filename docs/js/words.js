/*
 * game1 words - what reaches the screen, said the way a person says it
 * (GOOD-TO-GREAT 7.4). The table writes its log for every tool that reads it:
 * the playtest notes, the checks, the server. Those lines carry ids ("Market at
 * vale"), card numbers ("Migrants (#2)") and menu numbers ("1 Take them in or
 * 2 Turn them away"), which a log needs and a player should never see. This
 * turns one log line into the words for the 3D page, and says when a line is
 * bookkeeping that belongs on no screen at all. It never changes the log and
 * never touches a rule: it only reads names off the data.
 *
 * Shared by the page (docs/world/) and tools/check-world.mjs, which fails if a
 * place id reaches the night's paper. No DOM.
 */
(function (global) {
  'use strict';

  const D = () => global.GameData;
  const reEsc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

  /** Every place a line can name by its id: the table's places and the ports the page can look round. */
  function places() {
    const out = (D().raw.places.places || []).map((p) => [p.id, p.name]);
    for (const g of global.GroundIndex || []) if (g.site && g.name) out.push([g.site, g.name]);
    return out;
  }
  const cardName = (id) => ((D().raw.events.cards || []).find((c) => c.id === id) || {}).name || id;

  /** "1 Take them in or 2 Turn them away" -> "Take them in, or Turn them away". */
  const options = (s) => s.replace(/(?:^|\s)1 (.+?) or 2 (.+?)(?: or 3 (.+?))?(?=[.)]?$)/, (m, a, b, c) => ` ${a}, or ${b}${c ? `, or ${c}` : ''}`).trim();

  /* Lines that are the table keeping its books, and say nothing a player can act on. */
  const QUIET = [
    /^Market at [\w-]+: 0 of 0 lines moved\.?$/,
    /^Passed with \d+h unspent\.?$/,
    /the round's weather is already set, so it is laid on the discard pile unresolved and another is turned\.?$/,
  ];
  /** True if a line is bookkeeping, not news. */
  const quiet = (text) => QUIET.some((re) => re.test(String(text)));

  /**
   * One log line in a player's words: places, cards and goods by their names,
   * no "#n", no numbered menus, "you turn" not "you turns". Returns '' for a
   * line nobody needs to read.
   */
  function tidy(text) {
    let s = String(text == null ? '' : text).trim();
    if (!s || quiet(s)) return '';
    /* Choice #2 (migrants) was not answered and lapsed. */
    s = s.replace(/^Choice #\d+ \(([\w-]+)\) was not answered and lapsed\.?$/, (m, id) => `Nobody answered ${cardName(id)}, so it lapsed.`);
    /* X may choose on Card (#1): 1 A or 2 B.  /  X passed Card; it comes to you (#2): 1 A or 2 B. */
    s = s.replace(/^(.*?) may choose on (.+?) \(#\d+\): (.*)$/, (m, who, card, opts) => `${who} may choose on ${card}: ${options(opts).replace(/\.$/, '')}.`);
    s = s.replace(/^(.*?) passed (.+?); it comes to you \(#\d+\): (.*)$/, (m, who, card, opts) => `${who} passed ${card} on, so it comes to you: ${options(opts).replace(/\.$/, '')}.`);
    /* any other numbered menu: "The Dragon's Tithe asks you: 1 Pay or 2 Refuse." */
    s = s.replace(/(^|: )1 (.+?) or 2 (.+?)(?: or 3 (.+?))?\.?$/, (m, lead, a, b, c) => `${lead}${a}, or ${b}${c ? `, or ${c}` : ''}.`);
    s = s.replace(/\s*\(#\d+\)/g, '').replace(/#\d+\s*/g, '');
    /* X turns Card (global): ...  ->  X turns Card: ... */
    s = s.replace(/^(.*?) turns (.+?) \((?:global|local|targeted|offer|region|regional)\):/, '$1 turns $2:');
    s = s.replace(/^You turns /, 'You turn ').replace(/^You passes /, 'You pass ').replace(/^You may choose/, 'You may choose');
    /* a place by its name wherever the line names it by its id */
    /* a road by the places at its ends: "the road vale-harbour" */
    for (const r of D().raw.places.routes || []) {
      const ends = r.between.map((p) => (places().find(([id]) => id === p) || [p, p])[1]).join(' and ');
      s = s.replace(new RegExp(`(?:the road |route )?\\b${reEsc(r.id)}\\b`, 'g'), `the road between ${ends}`);
    }
    for (const [id, name] of places()) {
      const at = reEsc(id);
      s = s.replace(new RegExp(`\\bthe ${at} ledger\\b`, 'g'), `${name}'s ledger`)
        /* the id standing as a word of its own, not after "the" or "a" (where it is the plain noun: "the harbour") */
        .replace(new RegExp(`(?<![\\w-])(?<!\\b(?:[Tt]he|[Aa]n?) )${at}(?![\\w-])`, 'g'), name);
    }
    s = s.replace(/^Market at (.+?): (\d+) of (\d+) lines moved\.?$/, (m, p, n, of) => `The market at ${p}: ${n} of ${of} prices moved.`);
    /* the engine's "a" before a vowel, and "1 worker move in" */
    s = s.replace(/\ba wolves\b/g, 'wolves').replace(/\b([Aa]) ([AEIOU][a-z])/g, '$1n $2').replace(/\b1 worker move in\b/g, '1 worker moves in');
    s = s.replace(/^— (Round \d+) — /, '$1: ');
    return s;
  }

  /** A score figure as a person writes it: 1,000. */
  const points = (n) => `${n < 0 ? '−' : ''}${Math.abs(n).toLocaleString('en-GB')}`;
  const signed = (n) => `${n >= 0 ? '+' : '−'}${Math.abs(n).toLocaleString('en-GB')}`;

  /** Whether a text still carries something only a log should: a place id, a "#n", a numbered menu. For the checks. */
  function leaks(text) {
    const s = String(text);
    const out = [];
    for (const r of D().raw.places.routes || []) if (s.includes(r.id)) out.push(`road id "${r.id}"`);
    for (const [id] of (D().raw.places.places || []).map((p) => [p.id])) if (new RegExp(`(?<![\\w-])(?<!\\b(?:[Tt]he|[Aa]n?) )${reEsc(id)}(?![\\w-])`).test(s)) out.push(`place id "${id}"`);
    if (/#\d/.test(s)) out.push('a "#n" card number');
    if (/\b1 \S.* or 2 \S/.test(s)) out.push('a numbered menu ("1 … or 2 …")');
    return out;
  }

  global.Words = { tidy, quiet, points, signed, leaks, cardName };
})(typeof window !== 'undefined' ? window : globalThis);
