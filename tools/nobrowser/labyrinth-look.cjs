#!/usr/bin/env node
/*
 * The Labyrinth's rooms looked at with no browser and no game round them (page.cjs): the set of pieces, a deal from above, a walk by torchlight.
 *
 *   xvfb-run -a node tools/nobrowser/labyrinth-look.cjs <folder> [part:pieces|plan|walk] [seed:7] [w:1280x800] [stops:3,8,12] [top]
 */
const { open, C } = require('./page.cjs'), fs = require('fs'), path = require('path');
const out = process.argv[2] || '/tmp/labyrinth-look', args = process.argv.slice(3), opt = (k, d) => { const a = args.find((x) => x.startsWith(`${k}:`)); return a ? a.slice(k.length + 1) : d; };
const part = opt('part', 'walk'), seed = Number(opt('seed', 7)), [w, h] = opt('w', '1280x800').split('x').map(Number); fs.mkdirSync(out, { recursive: true });
(async () => {
  const p = await open('?seed=7', { w, h }), W = p.W, T = W.THREE, D = W.GameData.raw.labyrinth, S = JSON.parse(JSON.stringify(W.GameData.raw.components.world.labyrinth));
  const cv = W.document.createElement('canvas'); cv.width = w; cv.height = h; W.document.body.appendChild(cv);
  const R = new T.WebGLRenderer({ canvas: cv, antialias: true, preserveDrawingBuffer: true }); R.setSize(w, h, false); R.outputEncoding = T.sRGBEncoding; R.physicallyCorrectLights = false;
  const save = (f) => { const g = R.getContext(), b = new Uint8Array(w * h * 4); g.readPixels(0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, b); const c = C.createCanvas(w, h), x = c.getContext('2d'), d = x.createImageData(w, h); for (let y = 0; y < h; y++) d.data.set(b.subarray((h - 1 - y) * w * 4, (h - y) * w * 4), y * w * 4); for (let i = 3; i < d.data.length; i += 4) d.data[i] = 255; x.putImageData(d, 0, 0); fs.writeFileSync(f, c.toBuffer('image/png')); };
  let maze = null;
  if (part === 'pieces') {
    /* one of each, set out on a table: a deal nobody could be dealt */
    maze = W.Labyrinth.deal(seed, D); const one = (k) => maze.cells.find((c) => c.kind === k), at = { stair: [-2.6, 1.6], straight: [-1.3, 1.6], broken: [0, 1.6], corner: [-2.6, 3.1], tee: [-1.3, 3.1], dead: [0, 3.1], chamber: [2.35, 2.35] };
    maze.cells = Object.entries(at).map(([k, [x, z]], id) => ({ ...one(k), id, x, z, turn: 0, level: 0, links: {}, from: null })); maze.chamber = 6; maze.way = [];
  }
  const L = W.Labyrinth.create(T, { D, spec: S, base: 'models/labyrinth/', renderer: R, seed, maze, noGate: true }); L.near();
  for (let k = 0; k < 400 && !L.ready && !L.failed; k++) await new Promise((r) => setTimeout(r, 30)); if (!L.ready) { console.log(L.state(), p.errs); process.exit(1); }
  L.place({ x: 0, z: 0, yaw: 0, level: -S.site.overPadM });
  const cam = new T.PerspectiveCamera(62, w / h, 0.05, 400), shot = (n) => { L.update(0.05, { camera: cam }); L.render(R, cam); save(path.join(out, `${n}.png`)); };
  for (let i = 0; i < 30; i++) L.update(0.05, { camera: cam });
  if (part === 'pieces' || part === 'plan') {
    L.plan(true); L.show(0); L.scene.background = new T.Color('#efe6d2'); const sun = new T.DirectionalLight('#fff0d6', 0.62); sun.position.set(-30, 60, 25); L.scene.add(sun);
    if (part === 'pieces') { cam.near = 8; cam.fov = 26; cam.position.set(1.4, 38, 20); cam.lookAt(1.4, -1, -15); } else {
      const X = L.maze.cells.flatMap((c) => { const b = c.kind === 'chamber' ? 1 : 0; return [c.x - b, c.x + b]; }), Z = L.maze.cells.flatMap((c) => { const b = c.kind === 'chamber' ? 1 : 0; return [c.z - b, c.z + b]; }), cx = (Math.min(...X) + Math.max(...X)) * 2.5, z0 = Math.min(...Z) * 5, z1 = Math.max(...Z) * 5 + 5, cz = -(z0 + z1) / 2, need = Math.max(z1 - z0 + 4, (Math.max(...X) - Math.min(...X) + 1.6) * 5 * h / w);
      cam.near = 12; cam.fov = 24; const far = need / 2 / Math.tan(12 * Math.PI / 180); cam.position.set(cx, far * 0.985, cz + far * 0.2); cam.lookAt(cx, 0, cz);
      /* the way to the chamber, in thread */
      L.stand({ x: 0, z: -0.3 }); const way = L.maze.way.map((id) => L.maze.cells[id]); let q = { x: 0, y: 0, z: -0.3 };
      const to = (x, z) => { for (let k = 0; k < 400 && Math.hypot(q.x - x, q.z - z) > 0.12; k++) { const d = Math.hypot(x - q.x, z - q.z); q = L.walk(q.x + (x - q.x) / d * 0.1, q.z + (z - q.z) / d * 0.1); } };
      if (args.includes('thread')) for (const c of way) { const [x, , z] = L.walker.centre(c); if (c.kind === 'chamber') { const [a, , b] = L.walker.world(c, 0, 5); to(a, b); } to(x, z); }
      L.plan(true);
    }
    cam.updateProjectionMatrix(); cam.updateMatrixWorld(true); shot(part === 'pieces' ? 'pieces' : `plan-${seed}`);
  } else {
    L.stand({ x: 0, z: -0.3 }); let q = L.at; const eye = 1.62, frames = [], stops = opt('stops', '') ? opt('stops', '').split(',').map(Number) : null;
    const look = (dx, dz, n, down = 0.16) => { cam.position.set(q.x, q.y + eye, q.z); cam.lookAt(q.x + dx * 4, q.y + eye - 4 * down, q.z + dz * 4); cam.updateMatrixWorld(true); shot(n); };
    const way = L.maze.way.map((id) => L.maze.cells[id]); look(0, -1, 'w00-way-in', 0.3);
    const to = (x, z) => { for (let k = 0; k < 600 && Math.hypot(q.x - x, q.z - z) > 0.12; k++) { const d = Math.hypot(x - q.x, z - q.z); q = L.walk(q.x + (x - q.x) / d * 0.1, q.z + (z - q.z) / d * 0.1); } };
    for (let i = 0; i < way.length; i++) {
      const c = way[i], n = way[i + 1], [x, , z] = L.walker.centre(c);
      if (c.kind === 'chamber') { const [a, , b] = L.walker.world(c, 0, 5.4), [e, , f] = L.walker.world(c, 0, 2.2); to(a, b); const [m0, , m1] = L.walker.world(c, 0, 0), d = Math.hypot(m0 - q.x, m1 - q.z); look((m0 - q.x) / d, (m1 - q.z) / d, 'w99-chamber-door', 0.12); to(e, f); look((m0 - q.x) / Math.hypot(m0 - q.x, m1 - q.z), (m1 - q.z) / Math.hypot(m0 - q.x, m1 - q.z), 'w99-chamber', 0.1); break; }
      const s = Object.entries(c.links).find(([, id]) => id === n.id)[0], g = { s: [0, 1], n: [0, -1], e: [1, 0], w: [-1, 0] }, b = g[c.side], o = g[s];
      if (!stops || stops.includes(i)) { to(x + b[0] * 1.9, z + b[1] * 1.9); look(-b[0], -b[1], `w${String(i).padStart(2, '0')}-${c.kind}-in`); }
      to(x, z); if (stops && stops.includes(i)) { to(x + o[0] * 1.6, z + o[1] * 1.6); look(-o[0], -o[1], `w${String(i).padStart(2, '0')}-${c.kind}-back`, 0.32); }
    }
    console.log('walked to', JSON.stringify(L.state()));
  }
  if (p.errs.length) console.log('errors', p.errs.slice(0, 4)); console.log('done', L.maze.cells.length, 'rooms', L.maze.way.length - 1, 'steps', L.maze.turns, 'turns'); process.exit(0);
})();
