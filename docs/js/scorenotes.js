/*
 * game1 score notes - why a score moved, said the moment it moves
 * (GOOD-TO-GREAT 1.3). Every point is scored the moment it is earned and walked
 * onto the V columns (Law 1.6.1.1), under one of four headings (Law 1.6.1.3), and
 * the engine already writes each one into the town's log as "+1000 points: Hut
 * finished." This reads those lines back: it adds no point and moves nothing.
 *
 * Shared by the page (docs/world/) and tools/check-world.mjs. No DOM.
 */
(function (global) {
  'use strict';

  /* The headings the V columns are scored under (Law 1.6.1.3, data/score.json points[].condition), and the last night (Law 1.6.1.6A). */
  const HEADINGS = { prosperity: 'Prosperity', industry: 'Industry', network: 'Network', renown: 'Renown', lastNight: 'The last night' };
  const name = (id) => HEADINGS[id] || id.replace(/^./, (c) => c.toUpperCase());

  /** "+1000 points: Hut finished. The tens column moves..." -> { n: 1000, why: 'Hut finished' }, or null. */
  function parse(text) {
    const m = /^\+(\d[\d,]*) points?: (.+?)\.(?:\s|$)/.exec(String(text || ''));
    return m ? { n: Number(m[1].replace(/,/g, '')), why: m[2] } : null;
  }
  /** The reasons a town's log gives for points, from line `from` on, oldest first. */
  const reasons = (town, from) => (town.log || []).slice(from || 0).map((l) => parse(l.text)).filter(Boolean);
  /** The last reason a town's log gives, or null. */
  function last(town) { const r = reasons(town, Math.max(0, (town.log || []).length - 400)); return r.length ? r[r.length - 1] : null; }

  /** A town's score by heading, the engine's own figures (Engine.score). */
  function breakdown(E, town) {
    const sc = E.score(town);
    return { total: sc.total, parts: Object.keys(HEADINGS).map((id) => ({ id, name: name(id), points: sc[id] || 0 })) };
  }

  /**
   * Watches every seat's score. seen(t) returns one note for every seat whose
   * total moved since the last call - who, by how much, and why, read off the
   * lines its town's log gained - and remembers where it got to.
   */
  function tracker(E) {
    let was = null;
    return {
      seen(t) {
        const now = t.seats.map((s) => ({ total: E.score(s.town).total, log: s.town.log.length, sc: E.score(s.town) }));
        const out = [];
        if (was && was.length === now.length) {
          now.forEach((x, i) => {
            const d = x.total - was[i].total;
            if (!d) return;
            const why = reasons(t.seats[i].town, was[i].log).map((r) => r.why);
            /* a heading that moved with no line for it (the last night's hunger takes points off without one) */
            const moved = Object.keys(HEADINGS).filter((h) => (x.sc[h] || 0) !== (was[i].sc[h] || 0)).map(name);
            out.push({ seat: i, name: t.seats[i].name, delta: d, why: why.length ? why : moved.map((h) => `${h} ${d > 0 ? 'rose' : 'fell'}`) });
          });
        }
        was = now;
        return out;
      },
      reset() { was = null; },
    };
  }

  /** A note in a line: "+1,000: Berga Understone raised a hut" style, from a tracker's note. */
  function line(note, mine) {
    const W = global.Words, amount = W ? W.signed(note.delta) : `${note.delta > 0 ? '+' : ''}${note.delta}`;
    const why = note.why.slice(0, 3).join(', ') + (note.why.length > 3 ? ` and ${note.why.length - 3} more` : '');
    return `${amount}: ${mine ? '' : `${note.name}, `}${why}`;
  }

  global.ScoreNotes = { HEADINGS, parse, reasons, last, breakdown, tracker, line };
})(typeof window !== 'undefined' ? window : globalThis);
