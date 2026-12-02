/**
 * The laser-cut frame, once.
 *
 * A hard board in this repository is a printed sheet with a sheet of ply laid
 * over it (components.json board.frame): a pocket for every card, a castellated
 * slot for every track, and the markers cut from the waste inside the first card
 * pocket. The player board, the items board and the mini-map are all cut this
 * way, so the geometry lives here and every board tool draws with it - a notch
 * on a mini-map's unrest track is the same notch as one on a player's health
 * track, cut by the same function.
 *
 * Every function that draws a piece of a board pushes the hole it needs into
 * the frame as it goes, so the frame is cut from exactly the geometry that was
 * printed and the two cannot disagree about where a rung is.
 *
 *   const F = createFrame({ U, frame, pipMm, trim, corner, sheetMm });
 *   F.reset();                                  // a new sheet
 *   F.castellated(laneX, top, bottom, centres, ['left']);
 *   F.addHole(d, box); F.pocketPath(...); F.checkNotches('the mini-map');
 *   F.svg(name, tool);                          // the cutting file
 */

const num = (n) => Number(n.toFixed(2));
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

export function createFrame({ U, frame: FR, pipMm, trim: TRIM, corner: CORNER, sheetMm }) {
  const mm = (v) => v * U;
  const PIP = mm(pipMm);
  /* One marker size serves every track - the pip - so a notch and a lane are
     each a pip plus the frame's clearance wide. */
  const MARK = PIP + mm(FR.clearanceMm);
  const WALL = mm(FR.wallMm);
  const FLOOR = mm(FR.minWallMm);
  const MOUTH = mm(FR.notchMouthRadiusMm);

  const F = {
    MARK, WALL, FLOOR, MOUTH, PIP,
    cuts: [], engrave: [], score: [], pockets: [], holes: [], markers: 0,
  };

  F.reset = () => {
    F.cuts = []; F.engrave = []; F.score = []; F.pockets = []; F.holes = []; F.markers = 0;
  };

  /** A hole that is not a pocket - a track slot or a head window. Its box is
      kept so the glued frame knows which part it is cut in. */
  F.addHole = (d, box) => {
    F.cuts.push(d);
    F.holes.push({ d, box });
    return d;
  };

  /** A closed orthogonal outline with every corner rounded. `pts` is a list of
      [x, y, radius]; each radius is cut down to half of either edge it sits on, so
      two neighbouring corners can never claim more edge than there is. */
  F.roundedOutline = (pts) => {
    const n = pts.length;
    const corner = (i) => {
      const [x0, y0] = pts[(i + n - 1) % n];
      const [x1, y1, want] = pts[i];
      const [x2, y2] = pts[(i + 1) % n];
      const l1 = Math.hypot(x1 - x0, y1 - y0);
      const l2 = Math.hypot(x2 - x1, y2 - y1);
      const r = Math.max(0, Math.min(want, l1 / 2, l2 / 2));
      const a = [x1 + ((x0 - x1) / l1) * r, y1 + ((y0 - y1) / l1) * r];
      const b = [x1 + ((x2 - x1) / l2) * r, y1 + ((y2 - y1) / l2) * r];
      /* y runs down the page, so a positive cross product is a clockwise turn,
         which is SVG's sweep 1 */
      const sweep = (x1 - x0) * (y2 - y1) - (y1 - y0) * (x2 - x1) > 0 ? 1 : 0;
      return { a, b, r, sweep };
    };
    const cs = pts.map((_, i) => corner(i));
    let d = `M ${num(cs[0].a[0])},${num(cs[0].a[1])}`;
    cs.forEach((c, i) => {
      if (i) d += ` L ${num(c.a[0])},${num(c.a[1])}`;
      if (c.r > 0) d += ` A ${num(c.r)},${num(c.r)} 0 0 ${c.sweep} ${num(c.b[0])},${num(c.b[1])}`;
    });
    return d + ' Z';
  };

  /** A slot with a lane from laneX to laneX + MARK, and a notch MARK square
      beside each rung centre, on the left, the right or both. Every corner is
      rounded: the back of a notch is a half circle the marker's own size, its
      mouth a small radius the marker rolls over, and the lane's ends round off. */
  F.castellated = (laneX, yTop, yBot, centres, sides) => {
    const L = laneX;
    const R = laneX + MARK;
    const h = MARK / 2;
    const down = [...centres].sort((a, b) => a - b);
    const pts = [[L, yTop, h], [R, yTop, h]];
    if (sides.includes('right')) {
      for (const cy of down) pts.push([R, cy - h, MOUTH], [R + MARK, cy - h, h], [R + MARK, cy + h, h], [R, cy + h, MOUTH]);
    }
    pts.push([R, yBot, h], [L, yBot, h]);
    if (sides.includes('left')) {
      for (const cy of [...down].reverse()) pts.push([L, cy + h, MOUTH], [L - MARK, cy + h, h], [L - MARK, cy - h, h], [L, cy - h, MOUTH]);
    }
    return F.roundedOutline(pts);
  };

  /** One notch on its own, for washing it in its track's ink: square at the mouth,
      which the lane's wash covers anyway, and round at the back like the cut. */
  F.notchShape = (side, laneEdge, cy) => {
    const h = MARK / 2;
    const back = side === 'left' ? laneEdge - MARK : laneEdge + MARK;
    return F.roundedOutline([[laneEdge, cy - h, 0], [back, cy - h, h], [back, cy + h, h], [laneEdge, cy + h, 0]]);
  };

  F.rectPath = (x, y, w, h, r = 0) =>
    `M ${num(x + r)},${num(y)} H ${num(x + w - r)} A ${num(r)},${num(r)} 0 0 1 ${num(x + w)},${num(y + r)} ` +
    `V ${num(y + h - r)} A ${num(r)},${num(r)} 0 0 1 ${num(x + w - r)},${num(y + h)} H ${num(x + r)} ` +
    `A ${num(r)},${num(r)} 0 0 1 ${num(x)},${num(y + h - r)} V ${num(y + r)} A ${num(r)},${num(r)} 0 0 1 ${num(x + r)},${num(y)} Z`;

  /** A pocket with no finger notch - a panel the frame shows through. */
  F.addPocket = (x, y, w, h, r) => {
    const d = F.rectPath(x, y, w, h, r);
    F.cuts.push(d);
    F.pockets.push({ x, y, w, h, r, notch: null });
    return d;
  };

  /** A card pocket with a finger notch on one edge. The notch is a circular
      segment cut OUTWARD from the pocket into the frame - on the top edge it bulges
      up, on the bottom edge it bulges down - so it is a recess beside the card and
      never a lip over it. `room` is how much frame stands behind that edge; the
      notch takes no more of it than leaves a full wall. */
  F.pocketPath = (x, y, w, h, r, notchSide, room = Infinity) => {
    const c = mm(FR.thumb.widthMm) / 2;
    const d = Math.min(mm(FR.thumb.depthMm), room - WALL);
    if (d < mm(2)) throw new Error(`a card pocket has ${num(room / U)}mm of frame behind its ${notchSide} edge - no room for a finger notch`);
    const R = (c * c + d * d) / (2 * d);
    const cx = x + w / 2;
    /* travelling right along the top edge, sweep 1 bulges up; travelling left
       along the bottom edge, sweep 1 bulges down - outward either way */
    const top = notchSide === 'top'
      ? `H ${num(cx - c)} A ${num(R)},${num(R)} 0 0 1 ${num(cx + c)},${num(y)} H ${num(x + w - r)}`
      : `H ${num(x + w - r)}`;
    const bottom = notchSide === 'bottom'
      ? `H ${num(cx + c)} A ${num(R)},${num(R)} 0 0 1 ${num(cx - c)},${num(y + h)} H ${num(x + r)}`
      : `H ${num(x + r)}`;
    F.pockets.push({ x, y, w, h, r, notch: { side: notchSide, cx, c, d, R } });
    return `M ${num(x + r)},${num(y)} ${top} A ${num(r)},${num(r)} 0 0 1 ${num(x + w)},${num(y + r)} ` +
      `V ${num(y + h - r)} A ${num(r)},${num(r)} 0 0 1 ${num(x + w - r)},${num(y + h)} ${bottom} ` +
      `A ${num(r)},${num(r)} 0 0 1 ${num(x)},${num(y + h - r)} V ${num(y + r)} A ${num(r)},${num(r)} 0 0 1 ${num(x + r)},${num(y)} Z`;
  };

  /** Every finger notch has to leave a full wall between it and whatever cut is
      beyond it - the sheet's edge or another pocket. The player board's kit card
      once had its notch cut clean through into the panel under it. */
  F.checkNotches = (sheet) => {
    for (const p of F.pockets) {
      if (!p.notch) continue;
      const { side, cx, c, d } = p.notch;
      const y0 = side === 'top' ? p.y - d : p.y + p.h;
      const y1 = side === 'top' ? p.y : p.y + p.h + d;
      const edge = side === 'top' ? y0 - TRIM.y : TRIM.y + TRIM.h - y1;
      if (edge < WALL - 0.01) throw new Error(`${sheet}: a finger notch leaves ${num(edge / U)}mm of frame at the sheet's edge, under the ${FR.wallMm}mm wall`);
      for (const q of [...F.pockets, ...F.holes.map((hh) => ({ x: hh.box[0], y: hh.box[1], w: hh.box[2] - hh.box[0], h: hh.box[3] - hh.box[1] }))]) {
        if (q === p) continue;
        const overlapX = cx + c > q.x && cx - c < q.x + q.w;
        const gap = side === 'top' ? y0 - (q.y + q.h) : q.y - y1;
        const beyond = side === 'top' ? q.y + q.h <= p.y : q.y >= p.y + p.h;
        if (overlapX && beyond && gap < WALL - 0.01) {
          throw new Error(`${sheet}: a finger notch on a card pocket comes within ${num(gap / U)}mm of the next cut - put it on the other edge`);
        }
      }
    }
  };

  /* ------------------------------------------------------------- markers */

  const MARKER_PITCH = PIP + FLOOR + mm(2);
  F.markerCount = () => F.markers + FR.spareMarkers;

  /** The one-sheet frame cuts its markers from the waste inside the first card
      pocket - the waste that drops out of it anyway. */
  F.markerCuts = () => {
    const n = F.markerCount();
    const p = F.pockets[0];
    const pitch = MARKER_PITCH;
    const inset = mm(6);
    const cols = Math.floor((p.w - 2 * inset) / pitch);
    const rows = Math.ceil(n / cols);
    if (rows * pitch > p.h - 2 * inset) throw new Error(`${n} markers do not fit in the waste of one card pocket`);
    const x0 = p.x + (p.w - cols * pitch) / 2 + pitch / 2;
    const y0 = p.y + p.h / 2 - (rows * pitch) / 2 + pitch / 2;
    return Array.from({ length: n }, (_, i) =>
      `<circle cx="${num(x0 + (i % cols) * pitch)}" cy="${num(y0 + Math.floor(i / cols) * pitch)}" r="${num(PIP / 2)}"/>`);
  };

  const hairline = () => `stroke-width="${num(mm(0.1))}"`;

  /** The frame for the sheet just drawn, cut from one sheet: its outline, and
      every hole the drawing pushed. A machine file in millimetres - red hairline
      is cut, blue line is scored, black is engraved - so it takes no colour from
      the palette. */
  F.svg = (name, tool) => {
    const cut = FR.cutStroke;
    const markers = F.markerCuts();
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${num(TRIM.x)} ${num(TRIM.y)} ${num(TRIM.w)} ${num(TRIM.h)}" width="${sheetMm.w}mm" height="${sheetMm.h}mm">
<title>${esc(name)} - frame</title>
<desc>Laser-cut frame for the ${esc(name)}: ${FR.thicknessMm} mm sheet, ${sheetMm.w} x ${sheetMm.h} mm. Red hairline is cut, blue line is scored (vector engrave), black is engraved. Generated by ${tool} from the same geometry as the board - do not edit.</desc>
<g id="engrave" fill="${FR.engraveFill}">
  ${F.engrave.map((d) => `<path d="${d}"/>`).join('\n  ')}
</g>
<g id="score" fill="none" stroke="${FR.scoreStroke}" stroke-width="${num(mm(FR.scoreWidthMm))}" stroke-linecap="round" stroke-linejoin="round">
  ${F.score.map((s) => `<path d="${s.d}"/>`).join('\n  ')}
</g>
<g id="cut" fill="none" stroke="${cut}" ${hairline()}>
  <path id="outline" d="${F.rectPath(TRIM.x, TRIM.y, TRIM.w, TRIM.h, CORNER)}"/>
  ${F.cuts.map((d) => `<path d="${d}"/>`).join('\n  ')}
</g>
<!-- the markers: ${F.markers} for the tracks and ${FR.spareMarkers} spare, cut from the waste inside a card pocket.
     Cut these before the pocket around them, or they drop with it. -->
<g id="markers" fill="none" stroke="${cut}" ${hairline()}>
  ${markers.join('\n  ')}
</g>
</svg>
`;
  };

  return F;
}
