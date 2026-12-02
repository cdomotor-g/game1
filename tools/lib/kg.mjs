/**
 * The one way a weight is written. Every weight in the game is kilograms - a
 * commodity's massKg, a hold, a stockpile, a figure's Burden - so there is one
 * formatter for prose and one for a card's summary strip, and nothing else
 * writes a weight by hand.
 *
 *   kg(2400)      -> "2,400 kg"   prose, tables, the annex, the book
 *   kgShort(2400) -> "2.4t"       a card's strip box, where five digits will not
 *                                 fit: a thousand kilograms or more is set in
 *                                 tonnes (1 t = 1,000 kg), anything less as a
 *                                 bare figure of kilograms
 */
export const kg = (n) => `${(Math.round(n * 1000) / 1000).toLocaleString('en-GB')} kg`;
export const kgShort = (n) => (n >= 1000 ? `${Math.round(n / 100) / 10}t` : String(n));
