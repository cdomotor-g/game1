/**
 * A plain stroke font: capital letters, digits and a few marks as centre lines
 * on a grid 4 wide and 6 tall, y up. A tool that has to CUT a name (the printed
 * base of a building model, tools/build-models.mjs) strokes these lines at the
 * printer's own width; nothing here knows how wide that is.
 *
 * A glyph is a list of polylines, each a flat list of x,y pairs.
 */
export const GLYPH = { w: 4, h: 6 };

const G = {
  A: [[0, 0, 0, 4, 2, 6, 4, 4, 4, 0], [0, 3, 4, 3]],
  B: [[0, 0, 0, 6, 3, 6, 4, 5, 4, 4, 3, 3, 0, 3], [3, 3, 4, 2, 4, 1, 3, 0, 0, 0]],
  C: [[4, 5, 3, 6, 1, 6, 0, 5, 0, 1, 1, 0, 3, 0, 4, 1]],
  D: [[0, 0, 0, 6, 2.5, 6, 4, 4.5, 4, 1.5, 2.5, 0, 0, 0]],
  E: [[4, 6, 0, 6, 0, 0, 4, 0], [0, 3, 3, 3]],
  F: [[4, 6, 0, 6, 0, 0], [0, 3, 3, 3]],
  G: [[4, 5, 3, 6, 1, 6, 0, 5, 0, 1, 1, 0, 3, 0, 4, 1, 4, 3, 2, 3]],
  H: [[0, 0, 0, 6], [4, 0, 4, 6], [0, 3, 4, 3]],
  I: [[2, 0, 2, 6], [1, 6, 3, 6], [1, 0, 3, 0]],
  J: [[4, 6, 4, 1, 3, 0, 1, 0, 0, 1]],
  K: [[0, 0, 0, 6], [4, 6, 0, 2], [1.4, 3.4, 4, 0]],
  L: [[0, 6, 0, 0, 4, 0]],
  M: [[0, 0, 0, 6, 2, 3, 4, 6, 4, 0]],
  N: [[0, 0, 0, 6, 4, 0, 4, 6]],
  O: [[1, 0, 0, 1, 0, 5, 1, 6, 3, 6, 4, 5, 4, 1, 3, 0, 1, 0]],
  P: [[0, 0, 0, 6, 3, 6, 4, 5, 4, 4, 3, 3, 0, 3]],
  Q: [[1, 0, 0, 1, 0, 5, 1, 6, 3, 6, 4, 5, 4, 1, 3, 0, 1, 0], [2.5, 1.5, 4, 0]],
  R: [[0, 0, 0, 6, 3, 6, 4, 5, 4, 4, 3, 3, 0, 3], [2, 3, 4, 0]],
  S: [[4, 5, 3, 6, 1, 6, 0, 5, 0, 4, 1, 3, 3, 3, 4, 2, 4, 1, 3, 0, 1, 0, 0, 1]],
  T: [[0, 6, 4, 6], [2, 6, 2, 0]],
  U: [[0, 6, 0, 1, 1, 0, 3, 0, 4, 1, 4, 6]],
  V: [[0, 6, 2, 0, 4, 6]],
  W: [[0, 6, 1, 0, 2, 4, 3, 0, 4, 6]],
  X: [[0, 0, 4, 6], [0, 6, 4, 0]],
  Y: [[0, 6, 2, 3, 4, 6], [2, 3, 2, 0]],
  Z: [[0, 6, 4, 6, 0, 0, 4, 0]],
  0: [[1, 0, 0, 1, 0, 5, 1, 6, 3, 6, 4, 5, 4, 1, 3, 0, 1, 0]],
  1: [[1, 5, 2, 6, 2, 0], [1, 0, 3, 0]],
  2: [[0, 5, 1, 6, 3, 6, 4, 5, 4, 4, 0, 0, 4, 0]],
  3: [[0, 6, 4, 6, 2, 3.5, 3, 3.5, 4, 2.5, 4, 1, 3, 0, 1, 0, 0, 1]],
  4: [[3, 0, 3, 6, 0, 2, 4, 2]],
  5: [[4, 6, 0, 6, 0, 3, 3, 3, 4, 2, 4, 1, 3, 0, 0, 0]],
  6: [[3.5, 6, 1, 6, 0, 5, 0, 1, 1, 0, 3, 0, 4, 1, 4, 2, 3, 3, 0, 3]],
  7: [[0, 6, 4, 6, 1.5, 0]],
  8: [[1, 3, 0, 4, 0, 5, 1, 6, 3, 6, 4, 5, 4, 4, 3, 3, 1, 3, 0, 2, 0, 1, 1, 0, 3, 0, 4, 1, 4, 2, 3, 3]],
  9: [[4, 3, 1, 3, 0, 4, 0, 5, 1, 6, 3, 6, 4, 5, 4, 1, 3, 0, 0.5, 0]],
  '-': [[0.8, 3, 3.2, 3]],
  "'": [[2, 6, 2, 4.6]],
  '.': [[2, 0, 2, 0.01]],
  '&': [[4, 0, 0.5, 4, 0.5, 5, 1.5, 6, 2.5, 6, 3, 5, 0, 2, 0, 1, 1, 0, 2.5, 0, 4, 2]],
  ' ': [],
};

/** The segments of a line of text, [x0, y0, x1, y1] in glyph units, the line starting at x 0, and its width; gap is the space between letters, in glyph units, and narrow (1 or less) how much the letters are condensed. */
export function strokeLine(text, gap, narrow = 1) {
  const segs = [];
  let x = 0;
  const chars = [...text.toUpperCase()];
  chars.forEach((ch, i) => {
    const g = G[ch];
    if (!g) throw new Error(`stroke-font: no glyph for "${ch}" - add one to tools/lib/stroke-font.mjs`);
    for (const pl of g) for (let k = 0; k + 3 < pl.length; k += 2) segs.push([x + pl[k] * narrow, pl[k + 1], x + pl[k + 2] * narrow, pl[k + 3]]);
    x += GLYPH.w * narrow + (i < chars.length - 1 ? gap : 0);
  });
  return { segs, width: x };
}
