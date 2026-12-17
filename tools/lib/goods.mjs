/**
 * The picture of a good, as plates.
 *
 * A good's picture is data on the good (data/commodities.json commodities[].icon,
 * and data/ledger.json gameColumn.icon for the wild animals), and how to draw one
 * is data/components.json marks.commodity. This turns the two into the three
 * printing plates every generated picture in this repository is made of:
 *
 *   wash - each solid part flat in its category's ink, a hair out of register;
 *   slip - arcane goods only: a second, further-out pull of the wash;
 *   ink  - the contour, the shadow-side hatching and the interior lines, in soot.
 *
 * Every part hides what was drawn before it. That hiding is a MASK (each part is
 * masked by the solid parts that come after it), never paper painted over the
 * far part: paper on the ink plate would paint out the wash beneath it as well,
 * and the ink plate alone has to be the black-and-white edition. The masks live
 * in the ink plate, so dropping the wash and the slip leaves the ink whole.
 *
 * Three readers: tools/build-icons.mjs (one file a good), tools/build-ledger.mjs
 * (the picture beside the printed game column's name) and tools/build-tokens.mjs
 * (the face of every commodity token).
 */
import { inkHex } from './palette.mjs';

const num = (n) => Number(n.toFixed(3));

/** The ink a category washes in: its own, or a soot tint where its ink is soot. */
export function goodInk(category, palette, spec) {
  const cat = palette.categories[category];
  if (!cat) throw new Error(`a good names a category the palette does not declare: ${category}`);
  return cat.ink === 'soot' ? palette.ink.tints[spec.wash.sootTint].hex : inkHex(cat.ink, palette);
}

/** Whether a category is allowed the slip plate - the palette says, not the good. */
export const goodSlips = (category, palette) => !!(palette.categories[category] || {}).slip;

/**
 * One good as { wash, slip, ink }, drawn on the spec's 100-grid. `prefix` keeps
 * the ids of two pictures in one document apart.
 */
export function goodPlates(icon, { category, palette, spec, prefix = 'g', ground = true }) {
  const SOOT = palette.ink.soot.hex;
  const TALLOW = palette.paper.tallow.hex;
  const WHITE = palette.paper.white.hex;
  const DARK = palette.ink.tints[spec.darkTint].hex;
  const colour = goodInk(category, palette, spec);
  const shade = icon.shade ?? spec.shade;
  const parts = icon.parts;
  const [wx, wy] = spec.wash.offset;
  const [sx, sy] = spec.slip.offset;
  const id = (s) => `${prefix}-${s}`;
  const rule = (p) => (p.evenodd ? ' fill-rule="evenodd"' : '');

  /* Each solid part once, as a shape the masks, the clips and the wash can all point at. */
  const bodies = parts.map((p, k) => (p.role === 'body' ? k : -1)).filter((k) => k >= 0);
  const defs = [];
  for (const k of bodies) defs.push(`<path id="${id(`b${k}`)}" d="${parts[k].d}"${rule(parts[k])}/>`);
  let hatch = '';
  for (let x = -100; x < 200; x += spec.hatch.spacing) hatch += `M${num(x)},0 L${num(x + 100)},100 `;
  defs.push(`<path id="${id('h')}" d="${hatch.trim()}" fill="none" stroke="${SOOT}" stroke-width="${spec.hatch.width}"/>`);
  defs.push(`<clipPath id="${id('s')}"><rect x="${shade}" y="0" width="${100 - shade}" height="100"/></clipPath>`);

  /* mask k: everything, less every solid part drawn after part k. The black in a
     mask is not paint - it is how much of what is under it survives (none). */
  const maskFor = new Map();
  const mask = (k) => {
    const later = bodies.filter((j) => j > k);
    if (!later.length) return '';
    const key = later[0];
    if (!maskFor.has(key)) {
      defs.push(
        `<mask id="${id(`m${key}`)}" maskUnits="userSpaceOnUse" x="-10" y="-10" width="120" height="120">` +
        `<rect x="-10" y="-10" width="120" height="120" fill="${WHITE}"/>` +
        later.map((j) => `<use href="#${id(`b${j}`)}" fill="black"/>`).join('') +
        '</mask>'
      );
      maskFor.set(key, id(`m${key}`));
    }
    return ` mask="url(#${maskFor.get(key)})"`;
  };

  /* the three short strokes of ground under it - left off where the picture already stands on something, as on a token */
  const ink = ground ? [`<g${mask(-1)}><path d="${spec.ground.d}" fill="none" stroke="${SOOT}" stroke-width="${spec.ground.width}" stroke-linecap="round"/></g>`] : [];
  const wash = [];
  const slip = [];
  parts.forEach((p, k) => {
    const m = mask(k);
    if (p.role === 'body') {
      defs.push(`<clipPath id="${id(`c${k}`)}"><use href="#${id(`b${k}`)}"${p.evenodd ? ' clip-rule="evenodd"' : ''}/></clipPath>`);
      wash.push(`<g${m}><use href="#${id(`b${k}`)}" transform="translate(${wx} ${wy})" fill="${colour}" opacity="${spec.wash.opacity}"/></g>`);
      slip.push(`<use href="#${id(`b${k}`)}" fill="${colour}"/>`);
      ink.push(
        `<g${m}><g clip-path="url(#${id('s')})"><use href="#${id('h')}" clip-path="url(#${id(`c${k}`)})"/></g>` +
        `<use href="#${id(`b${k}`)}" fill="none" stroke="${SOOT}" stroke-width="${spec.contourWidth}" stroke-linejoin="round"/></g>`
      );
      return;
    }
    let el;
    if (p.role === 'dark') el = `<path d="${p.d}" fill="${DARK}"${rule(p)} stroke="${SOOT}" stroke-width="${spec.contourWidth}" stroke-linejoin="round"/>`;
    else if (p.role === 'hl') el = `<path d="${p.d}" fill="none" stroke="${TALLOW}" stroke-width="${spec.highlightWidth}" stroke-linecap="round"/>`;
    else if (p.role === 'stalk') el = `<path d="${p.d}" fill="none" stroke="${SOOT}" stroke-width="${spec.stalkWidth}" stroke-linecap="round"/>`;
    else if (p.role === 'line') el = `<path d="${p.d}" fill="none" stroke="${SOOT}" stroke-width="${spec.lineWidth}" stroke-linecap="round" stroke-linejoin="round"${p.dash ? ` stroke-dasharray="${spec.dash.join(' ')}"` : ''}/>`;
    else if (p.role === 'awn') el = `<path d="${p.d}" fill="none" stroke="${SOOT}" stroke-width="${spec.awnWidth}" stroke-linecap="round"/>`;
    else if (p.role === 'solid' || p.role === 'mark') el = `<path d="${p.d}" fill="${SOOT}"${rule(p)}/>`;
    else if (p.role === 'eye') el = `<path d="${p.d}" fill="${TALLOW}"${rule(p)}/>`;
    else throw new Error(`a good's picture has a part of role "${p.role}", which marks.commodity.roles does not declare`);
    ink.push(m ? `<g${m}>${el}</g>` : el);
  });

  return {
    wash: wash.join(''),
    slip: goodSlips(category, palette)
      ? `<g transform="translate(${sx} ${sy})" opacity="${spec.slip.opacity}" style="mix-blend-mode:multiply">${slip.join('')}</g>`
      : '',
    ink: `<defs>${defs.join('')}</defs>${ink.join('')}`,
  };
}
