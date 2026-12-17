/**
 * The face of a commodity token, drawn about its own centre (0,0) in millimetres.
 *
 * The good's picture (tools/lib/goods.mjs) stands where data/components.json
 * tokens.commodity.face puts it, and its pricing model's mark sits in the
 * lower-right flat as marks.pricing.onToken says. Two readers, so the printed
 * token and the laser-cut one cannot disagree about where anything is:
 * tools/build-tokens.mjs (the printed face, docs/art/tokens/) and
 * tools/build-laser.mjs (the engraving, docs/laser/).
 */
import { goodPlates, goodInk } from './goods.mjs';

const f = (n) => Math.round(n * 1000) / 1000;

/** A flat-top hexagon's six corners about (cx, cy), `across` mm flat to flat. */
export function hexCorners(cx, cy, across) {
  const r = across / Math.sqrt(3);
  return Array.from({ length: 6 }, (_, i) => { const a = (Math.PI / 3) * i; return [cx + r * Math.cos(a), cy + r * Math.sin(a)]; });
}

/** The pricing mark's box, bottom-right: as low and as far right as the flat and the slanted edge allow, `inset` in from both. */
function cornerBox(s, on) {
  const yb = s / 2 - on.insetMm;
  const xb = (s / 2 - on.insetMm - yb / 2) * (2 / Math.sqrt(3));
  return { x: xb - on.sizeMm, y: yb - on.sizeMm, size: on.sizeMm };
}

/**
 * { across, ground, wash, slip, ink, model } for one good. `ink` is the picture and
 * the mark only - not the token's edge, which the printed face strokes and the laser cuts.
 */
export function commodityFace(g, { components, palette, models, prefix }) {
  const CT = components.tokens.commodity, FACE = CT.face, GOOD = components.marks.commodity, PM = components.marks.pricing;
  const s = CT.acrossFlatsMm;
  const m = models.get(g.pricing);
  if (!m) throw new Error(`data/commodities.json: ${g.id} names a pricing model data/pricing.json does not have: ${g.pricing}`);
  if (!g.icon || !(g.icon.parts || []).length) throw new Error(`data/commodities.json: ${g.id} has no picture for its token`);
  const p = goodPlates(g.icon, { category: g.category, palette, spec: GOOD, prefix, ground: false });
  const k = FACE.pictureMm / 100;
  const at = `translate(${f(FACE.pictureCentreMm[0] - FACE.pictureMm / 2)} ${f(FACE.pictureCentreMm[1] - FACE.pictureMm / 2)}) scale(${f(k)})`;
  const box = cornerBox(s, PM.onToken);
  const mark = `<g transform="translate(${f(box.x)} ${f(box.y)}) scale(${f(box.size / 24)})" fill="${PM.fill}" stroke="${palette.ink.soot.hex}" stroke-width="${PM.strokeWidth}" stroke-linecap="${PM.strokeLinecap}" stroke-linejoin="${PM.strokeLinejoin}"><path d="${m.mark.path}"/></g>`;
  return {
    across: s,
    model: m,
    ground: goodInk(g.category, palette, GOOD),
    wash: `<g transform="${at}">${p.wash}</g>`,
    slip: p.slip ? `<g transform="${at}">${p.slip}</g>` : '',
    ink: `<g transform="${at}">${p.ink}</g>${mark}`,
  };
}
