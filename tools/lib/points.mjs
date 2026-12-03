/**
 * The one way a victory-point figure is written. Points run to six figures
 * (data/score.json), so there is one formatter for prose and one for a card's
 * summary strip, and nothing else writes a score by hand - the same bargain as
 * kg.mjs one door down.
 *
 *   points(4000)      -> "4,000"   prose, tables, the annex, the book
 *   pointsShort(4000) -> "4k"      a card's strip box, where four digits will not
 *                                  fit: a thousand or more is set in thousands
 *                                  (k), anything less as a bare figure
 */
export const points = (n) => Number(n).toLocaleString('en-GB');
export const pointsShort = (n) => (n >= 1000 ? `${Math.round(n / 100) / 10}k` : String(n));
