#!/usr/bin/env node
/**
 * Cut the picture for every PORT card out of the map's own art.
 *
 * A port card has no commissioned plate yet, and the map it describes is already
 * a drawing: so the plate is a window onto it, centred on the port's hex. That is
 * the turn tools/draw-item.mjs took one deck up - the data is the source and the
 * picture is the output - and it is also why nothing here is ever hand-edited:
 * run it again and the files come back.
 *
 *   docs/art/renders/port-<id>.png   the window, rasterised from the relief layers
 *   docs/art/framing.json            one entry per plate, written by this tool
 *
 * The framing is not measured off the picture, it is where the tool PUT it: the
 * port sits in the middle of every window, so the subject box and the focal
 * point are the same for every card and `--check` fails when they drift.
 *
 * Needs a browser, like card-proof and draw-item (tools/lib/chromium.mjs).
 *   node tools/draw-port.mjs [<port id> ...] [--check]
 */
import { readFileSync, writeFileSync, existsSync, mkdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { loadPorts } from './lib/ports.mjs';
import { layout } from './lib/hexgrid.mjs';
import { findChromium, shoot, noBrowser } from './lib/chromium.mjs';
import { plateIdFor } from './lib/plates.mjs';
import { readMintFile, minLongSideFor } from './lib/mint.mjs';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const RENDERS = join(ROOT, 'docs/art/renders');
const FRAMING = join(ROOT, 'docs/art/framing.json');
const json = (...p) => JSON.parse(readFileSync(join(ROOT, ...p), 'utf8'));

const args = process.argv.slice(2);
const check = args.includes('--check');
const wanted = args.filter((a) => !a.startsWith('--'));

const components = json('data/components.json');
const deck = components.decks.find((d) => d.id === 'ports');
const ports = loadPorts(ROOT);
/* Every card names its map (tools/lib/ports.mjs), and each map lays its grid
   its own way. A GENERATED map is laid exactly as tools/draw-map.mjs drew it,
   with a frame band round the grid; a DRAWN map's grid fits the painted field's
   width and is centred on it, exactly as the map viewer lays it (docs/map/map.js
   layoutFor), so a hex is where the painting has it. */
const maps = new Map();
function boardOf(id) {
  if (maps.has(id)) return maps.get(id);
  const map = json('data/maps', `${id}.json`);
  let grid;
  if (map.plate.kind === 'drawn') {
    const f = map.plate.field;
    const across = f.width / map.grid.cols;
    const radius = across / Math.sqrt(3);
    const originX = f.x + (f.width - across * (map.grid.cols + 0.5)) / 2;
    const originY = f.y + (f.height - (1.5 * radius * (map.grid.rows - 1) + 2 * radius)) / 2;
    grid = { across, ...layout({ cols: map.grid.cols, rows: map.grid.rows, acrossFlats: across, originX, originY }) };
  } else {
    const BAND = components.mapPlate.frame.bandFraction;
    const across = map.plate.width / (map.grid.cols + 2 * BAND);
    grid = { across, ...layout({ cols: map.grid.cols, rows: map.grid.rows, acrossFlats: across, originX: Math.round(across * BAND), originY: Math.round(across * BAND) }) };
  }
  /* The picture is the relief a player sees in the map viewer for a generated
     map - the finished ground, the game grid, the settlements - and for a drawn
     map the painting itself, committed as supplied and only ever shown. */
  const stack = map.plate.kind === 'drawn'
    ? [pathToFileURL(join(ROOT, 'docs/map', map.plate.file)).href]
    : ['ground.jpg', 'hexes.svg', 'places.svg'].map((f) => pathToFileURL(join(ROOT, 'docs/map/layers', map.id, f)).href);
  const out = { map, grid, stack, W: map.plate.width, H: map.plate.height };
  maps.set(id, out);
  return out;
}

/* The window: HEXES_ACROSS of the board wide, in the card's own page shape (3:2). */
const HEXES_ACROSS = 8;
const ASPECT = 3 / 2;

const cardsLine = readMintFile(ROOT).lines.find((l) => l.id === 'cards');
const { min, want } = minLongSideFor(ROOT, cardsLine, { format: deck.plateFormat });
const LONG = want || min || 1300;
const SIZE = { w: LONG, h: Math.round(LONG / ASPECT) };

/* A window that would hang off the plate slides back onto it. The sea at the edge
   is plate too, and a window of nothing is not a picture of a port. */
function windowOf(port) {
  const { grid, W: PW, H: PH } = boardOf(port.map);
  const winW = grid.across * HEXES_ACROSS;
  const winH = winW / ASPECT;
  const c = grid.centre(port.hex[0], port.hex[1]);
  const x = Math.min(Math.max(c.x - winW / 2, 0), PW - winW);
  const y = Math.min(Math.max(c.y - winH / 2, 0), PH - winH);
  return { x, y, w: winW, h: winH, cx: (c.x - x) / winW, cy: (c.y - y) / winH };
}

/* The places on a card are read against a busy relief picture shrunk to a card
   window, where the viewer's soot dots and names sink into the ground. So the
   card restyles the map's own places layer - never the layer itself, which the
   map viewer shows as it is: every dot and name in the house red (palette
   inks.oxide) on a heavier paper halo, a size up, and the card's own place a
   size more and bold, so the eye lands on it first. */
const PLACE = { ink: json('docs/art/palette.json').inks.oxide.hex, grow: 1.35, own: 1.25, halo: 2.2 };
function placesFor(url, own) {
  const src = readFileSync(fileURLToPath(url), 'utf8');
  const groups = [...src.matchAll(/<g data-id="([^"]+)">([\s\S]*?)<\/g>/g)].map(([all, id, body]) => ({
    all, id, body,
    cx: Number(body.match(/cx="([\d.]+)"/)[1]), cy: Number(body.match(/cy="([\d.]+)"/)[1]),
    tx: Number(body.match(/<text x="([\d.]+)"/)[1]), font: Number(body.match(/font-size="([\d.]+)"/)[1]),
    side: body.match(/text-anchor="(start|end)"/)[1], name: body.match(/>([^<]*)<\/text>/)[1],
  }));
  /* A label runs from its dot out to one side. At card size a name can run over
     a neighbour's dot, so it is turned to the other side when that side is clear.
     The card's own place is settled first, and nothing may run into it. */
  const me = groups.find((g) => g.id === own);
  const other = (side) => (side === 'start' ? 'end' : 'start');
  for (const g of groups) g.k = PLACE.grow * (g.id === own ? PLACE.own : 1);
  const reach = (g) => g.name.length * g.font * g.k * 0.6 + Math.abs(g.tx - g.cx) * g.k;
  const sideOf = (g) => (g.flip ? other(g.side) : g.side);
  const blocks = (from, side, to) => {
    if (Math.abs(to.cy - from.cy) > Math.max(from.font, to.font) * 2) return false;
    const d = side === 'start' ? to.cx - from.cx : from.cx - to.cx;
    return d > 0 && d < reach(from) + to.font * to.k;
  };
  const order = me ? [me, ...groups.filter((g) => g !== me)] : groups;
  for (const g of order) {
    const rest = groups.filter((o) => o !== g);
    if (rest.some((o) => blocks(g, g.side, o)) && !rest.some((o) => blocks(g, other(g.side), o))) g.flip = true;
    if (me && g !== me && blocks(g, sideOf(g), me)) g.flip = !g.flip;
  }
  const draw = (g) => {
    const k = g.k;
    const side = g.flip ? other(g.side) : g.side;
    const off = (g.tx - g.cx) * k * (g.flip ? -1 : 1);
    const b = g.body
      .replace(/fill="#241F1B"/g, `fill="${PLACE.ink}"`)
      .replace(/ r="([\d.]+)"/, (_, r) => ` r="${(r * k).toFixed(1)}"`)
      .replace(/font-size="([\d.]+)"/, (_, f) => `font-size="${(f * k).toFixed(1)}"${g.id === own ? ' font-weight="bold"' : ''}`)
      .replace(/(<text[^>]*?)stroke-width="([\d.]+)"/, (_, t, w) => `${t}stroke-width="${(w * k * PLACE.halo).toFixed(1)}"`)
      .replace(/text-anchor="(start|end)"/, `text-anchor="${side}"`)
      .replace(/<text x="[\d.]+" y="([\d.]+)"/, (_, y) => `<text x="${(g.cx + off).toFixed(1)}" y="${(g.cy + (Number(y) - g.cy) * k).toFixed(1)}"`);
    return `<g data-id="${g.id}">${b}</g>`;
  };
  let svg = src;
  for (const g of groups) svg = svg.replace(g.all, g === me ? '' : draw(g));
  if (me) svg = svg.replace(/<\/g>\s*<\/svg>\s*$/, `${draw(me)}</g>\n</svg>\n`);
  svg = svg.replace(/stroke-opacity="0.8"/, 'stroke-opacity="0.95"');
  return `data:image/svg+xml;base64,${Buffer.from(svg).toString('base64')}`;
}

const SUBJECT = [0.02, 0.02, 0.96, 0.96];
const noteFor = (port) => `${port.name} on the ${boardOf(port.map).map.name} plate, a ${HEXES_ACROSS}-hex window of ${boardOf(port.map).map.plate.kind === 'drawn' ? 'the painted map' : 'the relief picture (ground, grid and places)'} cut by tools/draw-port.mjs. Generated: the tool put the port at the focal point and the subject is the whole window, so the cards show all of it and are framed alike. Safe to delete; it comes back.`;

const framing = json('docs/art/framing.json');
const subjects = ports.filter((p) => !wanted.length || wanted.includes(p.id) || wanted.includes(p.cardCode));

/* The blank YOUR TOWN card has no place on any map to be cut from, so its plate is
   drawn here: a plain page with the first ring of the field on it, and nothing else. */
const home = json('data/ports.json').homeTown;
const homeId = plateIdFor(deck, home);
const homeWanted = !wanted.length || wanted.includes(home.id) || wanted.includes(home.cardCode);
const HOME_NOTE = "The blank YOUR TOWN card: a plain page with the first ring of the field drawn on it, made by tools/draw-port.mjs because no map holds a player's own town. Generated: the tool puts the ring at the centre and the subject is the whole page. Safe to delete; it comes back.";
const homeHtml = () => {
  const pal = json('docs/art/palette.json');
  const r = SIZE.h * 0.125; const cx = SIZE.w / 2; const cy = SIZE.h / 2;
  const hex = (x, y) => Array.from({ length: 6 }, (_, i) => { const a = Math.PI / 3 * i; return `${(x + r * Math.cos(a)).toFixed(1)},${(y + r * Math.sin(a)).toFixed(1)}`; }).join(' ');
  const cells = [[0, 0]];
  for (let i = 0; i < 6; i++) { const a = Math.PI / 3 * i; cells.push([Math.sqrt(3) * r * Math.cos(a + Math.PI / 6), Math.sqrt(3) * r * Math.sin(a + Math.PI / 6)]); }
  return `<!doctype html><meta charset="utf-8"><style>html,body{margin:0}</style><svg xmlns="http://www.w3.org/2000/svg" width="${SIZE.w}" height="${SIZE.h}"><rect width="100%" height="100%" fill="${pal.paper.tallow.hex}"/>${cells.map(([dx, dy]) => `<polygon points="${hex(cx + dx, cy + dy)}" fill="none" stroke="${pal.ink.tints['40'].hex}" stroke-width="${(SIZE.h * 0.006).toFixed(1)}"/>`).join('')}</svg>`;
};

if (check) {
  let stale = 0;
  for (const p of subjects) {
    const id = plateIdFor(deck, p);
    const w = windowOf(p);
    const e = framing.plates[id];
    if (!existsSync(join(RENDERS, `${id}.png`))) { console.error(`docs/art/renders/${id}.png is missing.`); stale++; }
    if (!e) { console.error(`docs/art/framing.json has no entry for ${id}.`); stale++; continue; }
    if (JSON.stringify(e.subject) !== JSON.stringify(SUBJECT) || Math.abs(e.focal[0] - w.cx) > 0.001 || Math.abs(e.focal[1] - w.cy) > 0.001) {
      console.error(`docs/art/framing.json ${id}: drifted from where the tool puts the port.`); stale++;
    }
  }
  if (homeWanted) {
    const e = framing.plates[homeId];
    if (!existsSync(join(RENDERS, `${homeId}.png`))) { console.error(`docs/art/renders/${homeId}.png is missing.`); stale++; }
    if (!e) { console.error(`docs/art/framing.json has no entry for ${homeId}.`); stale++; }
  }
  if (stale) { console.error('\nRun: node tools/draw-port.mjs'); process.exit(1); }
  console.log(`port plates are up to date - ${subjects.length} windows and the blank town, framed on ${JSON.stringify(SUBJECT)}`);
  process.exit(0);
}

const chromium = findChromium();
if (!chromium) { console.error(noBrowser('draw-port', 'The port plates are rasterised from the map relief layers and cannot be made without one.')); process.exit(1); }
mkdirSync(RENDERS, { recursive: true });
for (const p of subjects) {
  const id = plateIdFor(deck, p);
  const w = windowOf(p);
  /* The map is drawn at its own size inside an overflow-hidden box and slid and
     scaled so the window fills the page: a vector, so it is sharp at any scale. */
  const { stack: layers, map: board, W: PLATE_W, H: PLATE_H } = boardOf(p.map);
  const stack = board.plate.kind === 'drawn' ? layers : layers.map((u) => (u.endsWith('/places.svg') ? placesFor(u, p.settlement) : u));
  const k = SIZE.w / w.w;
  shoot(chromium, {
    html: `<!doctype html><meta charset="utf-8"><style>html,body{margin:0}#w{width:${SIZE.w}px;height:${SIZE.h}px;overflow:hidden;position:relative}img{position:absolute;left:${-w.x * k}px;top:${-w.y * k}px;width:${PLATE_W * k}px;height:${PLATE_H * k}px}</style><div id="w">${stack.map((u) => `<img src="${u}">`).join('')}</div>`,
    out: join(RENDERS, `${id}.png`), width: SIZE.w, height: SIZE.h, scratchName: id,
  });
  framing.plates[id] = { subject: SUBJECT, focal: [Number(w.cx.toFixed(3)), Number(w.cy.toFixed(3))], note: noteFor(p) };
  console.log(`  ${p.cardCode}  ${id}  ${SIZE.w} x ${SIZE.h}`);
}
if (homeWanted) {
  shoot(chromium, { html: homeHtml(), out: join(RENDERS, `${homeId}.png`), width: SIZE.w, height: SIZE.h, scratchName: homeId });
  framing.plates[homeId] = { subject: SUBJECT, focal: [0.5, 0.5], note: HOME_NOTE };
  console.log(`  ${home.cardCode}  ${homeId}  ${SIZE.w} x ${SIZE.h}`);
}
writeFileSync(FRAMING, JSON.stringify(framing, null, 2) + '\n');
console.log(`\n${subjects.length} port plates cut from their maps.`);
