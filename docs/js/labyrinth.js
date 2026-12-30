/*
 * game1 labyrinth - the maze under the hill (docs/art/sheets/labyrinth-gate.md, labyrinth-maze.md; draft rule P-120, PROPOSED).
 *
 * On for every new game (data/components.json world.labyrinth.live): `?labyrinth=off` starts one without it.
 *
 * A deck of room pieces (data/labyrinth.json) is dealt afresh for every game from the game's own seed, so no other die in the
 * game moves for it and a saved game has its own maze again. The pieces are square blocks that fit any way round
 * (docs/world/models/labyrinth/pieces.glb), set in a scene of their own under the gate, which stands in the open world.
 *
 * The frame: metres, the gate's threshold at the origin, z out of the gate, y up. A cell (gx, gz) is at x = gx * 5, z = -(gz * 5 + 2.5).
 *
 *   Labyrinth.on(spec)              is it switched on
 *   Labyrinth.homeOn(spec)          does the Minotaur live in it (P-125)
 *   Labyrinth.shipOn(spec)          does the black-sailed ship lie near its gate
 *   Labyrinth.deal(seed, D)         the maze of that game: { cells, chamber, way, turns }
 *   Labyrinth.walker(maze, D)       { floor, step, cellAt }, needs no page
 *   Labyrinth.create(THREE, opts)   the gate, the rooms, the torches and the red thread
 */
(function (global) {
  'use strict';
  const D2R = Math.PI / 180, clamp = (v, a, b) => Math.max(a, Math.min(b, v)), SIDES = ['s', 'e', 'n', 'w'], GO = { s: [0, -1], e: [1, 0], n: [0, 1], w: [-1, 0] };
  const back = (s) => SIDES[(SIDES.indexOf(s) + 2) % 4], turned = (s, k) => SIDES[(SIDES.indexOf(s) + k) % 4];
  const hash = (...a) => global.Digs.hash01(...a);

  function on(spec) {
    let q = null; try { q = new URLSearchParams(global.location.search).get('labyrinth'); } catch (e) { /* no page */ }
    return q ? q === 'on' : !!(spec && spec.live);
  }

  /** Whether the Minotaur lives in it (P-125; world.labyrinth.minotaur.live): `?minotaur=on` or `off` says so for one new game. */
  function homeOn(spec) {
    let q = null; try { q = new URLSearchParams(global.location.search).get('minotaur'); } catch (e) { /* no page */ }
    return on(spec) && (q ? q === 'on' : !!(spec && spec.minotaur && spec.minotaur.live));
  }

  /** Whether the black-sailed ship lies moored near its gate (world.labyrinth.ship.live): `?blacksail=on` or `off` says so for one visit. Wherever the maze is, she is. */
  function shipOn(spec) {
    let q = null; try { q = new URLSearchParams(global.location.search).get('blacksail'); } catch (e) { /* no page */ }
    return !!(spec && spec.ship) && (q ? q === 'on' : !!spec.ship.live);
  }

  /* ------------------------------------------------------------ the deal */

  /** A stream of numbers of its own for each game and each try. */
  const stream = (...a) => { let i = 0; return () => hash(...a, i++); };
  const shuffle = (list, rnd) => { const a = list.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };

  /** The rooms face down: all but the chamber shuffled, and the chamber put among the last few. */
  function deckOf(D, rnd) {
    const cards = []; for (const [k, n] of Object.entries(D.deck)) if (k !== 'chamber') for (let i = 0; i < n; i++) cards.push(k);
    const deck = shuffle(cards, rnd); deck.splice(deck.length - Math.floor(rnd() * D.deal.chamberAmongLast), 0, 'chamber');
    return deck;
  }

  /** One try: every card laid at an open doorway so that nothing overlaps and no doorway is left open, or null. */
  function lay(D, rnd) {
    const deck = deckOf(D, rnd), cells = [], at = new Map(), key = (x, z) => `${x},${z}`, R = D.deal;
    const inside = (x, z) => Math.abs(x) <= R.wide && z >= 0 && z <= R.deep, free = (x, z) => inside(x, z) && !at.has(key(x, z));
    let ends = [];
    const wanted = (x, z, but) => ends.some((e) => e !== but && e.x === x && e.z === z);
    const put = (kind, e, k) => {
      const id = cells.length, open = [...D.pieces[kind].open].map((s) => turned(s, k)), big = kind === 'chamber';
      const [dx, dz] = GO[back(e.side)], x = e.x + (big ? dx : 0), z = e.z + (big ? dz : 0);
      const c = { id, kind, x, z, turn: k, open, level: e.level, from: e.from, side: e.side, links: {}, depth: e.from === null ? 0 : cells[e.from].depth + 1 };
      cells.push(c); for (let a = big ? -1 : 0; a <= (big ? 1 : 0); a++) for (let b = big ? -1 : 0; b <= (big ? 1 : 0); b++) at.set(key(x + a, z + b), id);
      if (e.from !== null) { c.links[e.side] = e.from; cells[e.from].links[back(e.side)] = id; }
      ends = ends.filter((q) => q !== e);
      for (const s of open) if (s !== e.side) ends.push({ x: x + GO[s][0], z: z + GO[s][1], side: back(s), level: e.level + (kind === 'stair' ? 1 : 0), from: id });
    };
    put(D.first, { x: 0, z: 0, side: 's', level: 0, from: null }, 0);
    while (deck.length) {
      let laid = false;
      /* a card that will not go, or would shut the last way on, goes under the next one */
      for (let c = 0; c < deck.length && !laid; c++) {
        const kind = deck[c], P = D.pieces[kind], big = kind === 'chamber';
        if (P.open.length === 1 && ends.length === 1 && deck.length > 1) continue;
        for (const e of shuffle(ends, rnd)) {
          for (const k of shuffle([0, 1, 2, 3], rnd)) {
            const open = [...P.open].map((s) => turned(s, k)); if (!open.includes(e.side) || (kind === 'stair' && turned('s', k) !== e.side)) continue;
            let ok = true;
            if (big) { const [dx, dz] = GO[back(e.side)]; for (let a = -1; a <= 1 && ok; a++) for (let b = -1; b <= 1 && ok; b++) { const x = e.x + dx + a, z = e.z + dz + b; ok = free(x, z) && !wanted(x, z, e); } } else for (const s of open) if (s !== e.side) { const x = e.x + GO[s][0], z = e.z + GO[s][1]; if (!free(x, z) || wanted(x, z, e)) ok = false; }
            if (!ok) continue;
            put(kind, e, k); deck.splice(c, 1); laid = true; break;
          }
          if (laid) break;
        }
      }
      if (!laid) return null;
    }
    return ends.length ? null : cells;
  }

  /** The rooms from the gate to `id`, first to last. */
  function wayTo(cells, id) { const w = []; for (let c = cells[id]; c; c = c.from === null ? null : cells[c.from]) w.unshift(c.id); return w; }

  function deal(seed, D) {
    const R = D.deal;
    for (let a = 0; a < R.tries; a++) {
      const cells = lay(D, stream(seed, 'labyrinth', a)); if (!cells) continue;
      const chamber = cells.find((c) => c.kind === 'chamber'), way = wayTo(cells, chamber.id);
      let turns = 0, run = 0, most = 0;
      for (const id of way.slice(1, -1)) { const c = cells[id], out = SIDES.find((s) => c.links[s] !== undefined && c.links[s] !== c.from && way.includes(c.links[s])); if (out === back(c.side)) { run++; most = Math.max(most, run); } else { turns++; run = 0; } }
      if (way.length - 1 < R.wayMin || turns < R.turnsMin || most > R.straightMost) continue;
      const maze = { seed, tries: a + 1, cells, chamber: chamber.id, way, turns }; dress(maze, D); return maze;
    }
    return null;
  }

  /** What stands in each room: torches with real dark between them, a painted bull of its own, jars, straw and stones. */
  function dress(maze, D) {
    const rnd = stream(maze.seed, 'labyrinth-dress'), looks = [];
    for (let pic = 0; pic < 8; pic++) for (const flip of [0, 1]) for (const paint of ['rust', 'slate']) looks.push({ pic, flip, paint });
    const pile = shuffle(looks, rnd), X = D.dress; let k = 0;
    for (const c of maze.cells) {
      const shut = { straight: ['e', 'w'], broken: ['w'], corner: ['n', 'w'], tee: ['n'], dead: ['n', 'e', 'w'], stair: [], chamber: [] }[c.kind], lit = c.from !== null && maze.cells[c.from].torch;
      c.torch = c.kind === 'stair' || c.kind === 'chamber' || (!lit && rnd() < X.torch / (1 - X.torch * 0.4));
      const walls = shuffle(shut, rnd), look = () => ({ ...pile[k++ % pile.length], size: 0.88 + 0.24 * rnd(), up: rnd() - 0.5, along: rnd() - 0.5 });
      c.bulls = c.kind === 'chamber' ? [0, 1, 2, 3, 4].map(look) : c.kind === 'stair' ? [] : [{ side: c.kind === 'dead' ? 'n' : walls[0], ...look() }];
      if (c.torch && c.kind !== 'stair' && c.kind !== 'chamber') { const b = c.bulls[0].side, o = shut.find((s) => s !== b); c.torchAt = o ? { side: o, a: 0 } : { side: b, a: rnd() < 0.5 ? -1.42 : 1.42 }; if (!o) c.bulls[0].size *= 0.86; }
      const corners = c.kind === 'stair' || c.kind === 'chamber' ? [] : shuffle([[-1, -1], [1, -1], [-1, 1], [1, 1]].filter(([x]) => c.kind !== 'broken' || x < 0), rnd);
      c.things = [];
      const r = rnd(), what = r < X.jars ? 'jars' : r < X.jars + X.jar ? 'jar' : r < X.jars + X.jar + X.hay ? 'hay' : r < X.jars + X.jar + X.hay + X.stones ? 'stones' : null;
      if (what && corners.length && (what !== 'hay' || c.kind === 'dead' || c.kind === 'corner')) c.things.push({ what, x: corners[0][0] * 1.22, z: corners[0][1] * 1.22, yaw: Math.atan2(-corners[0][0], -corners[0][1]) });
      if (c.kind === 'chamber') c.things.push({ what: 'jars', x: 4.05, z: -3.3, yaw: -0.9 }, { what: 'jar', x: -4.5, z: 2.4, yaw: 1.2 });
      if (c.kind === 'stair') c.things.push({ what: 'jar', x: -1.3, y: -D.dropM, z: -2.02, yaw: 1 });
    }
  }

  /* ------------------------------------------------------------ where you may stand */

  const ROUND = { jars: [[0, 0, 0.42], [-0.72, 0.16, 0.34], [-0.22, 0.62, 0.24]], jar: [[0, 0, 0.4]], hay: [[0, 0.05, 0.55]], stones: [[0, 0, 0.5]] };
  const spin = (x, z, a) => [x * Math.cos(a) + z * Math.sin(a), -x * Math.sin(a) + z * Math.cos(a)];
  const centre = (c, D) => [c.x * D.cellM, -c.level * D.dropM, -(c.z * D.cellM + D.cellM / 2)];

  function walker(maze, D) {
    let guest = 0;   // how much floor the Minotaur takes up when he is at home (P-125), metres
    const at = new Map(), E = D.cellM / 2, body = 0.28, R = D.roomM - body, G = D.doorM - body, J = E - D.jambM - 0.08;
    for (const c of maze.cells) { const b = c.kind === 'chamber' ? 1 : 0; for (let a = -b; a <= b; a++) for (let d = -b; d <= b; d++) at.set(`${c.x + a},${c.z + d}`, c); }
    const cellAt = (x, z) => at.get(`${Math.round(x / D.cellM)},${Math.floor(-z / D.cellM)}`) || null;
    /** A point in the room's own metres, before it was turned. */
    const local = (c, x, z) => { const [cx, , cz] = centre(c, D); return spin(x - cx, z - cz, -c.turn * Math.PI / 2); };
    const world = (c, x, z) => { const [cx, cy, cz] = centre(c, D), [a, b] = spin(x, z, c.turn * Math.PI / 2); return [cx + a, cy, cz + b]; };
    /** The height of the floor at a place, or null where there is a wall, a jar or a block. */
    function floor(x, z) {
      const c = cellAt(x, z); if (!c) return null;
      const [u, v] = local(c, x, z), y = -c.level * D.dropM, P = D.pieces[c.kind].open;
      for (const t of c.things) { const [a, b] = spin(u - t.x, v - t.z, -t.yaw); if (ROUND[t.what].some(([p, q, r]) => Math.hypot(a - p, b - q) < r + body * 0.7)) return null; }
      if (c.kind === 'chamber') {
        if (Math.hypot(u, v + 2.5) < 1.24 + body) return null;
        if (guest && Math.hypot(u - D.chamber.stand[0], v - D.chamber.stand[2]) < guest + body) return null;
        for (const s of [-1, 1]) if (Math.hypot(u - s * (D.roomM + 0.42), v - 5.12) < 0.3 + body) return null;
        if (Math.hypot(u, v) < 6 - body) return y;
        return v > 0 && Math.abs(u) < (v > 7.5 - D.jambM - body ? G : R) ? y : null;
      }
      const arm = (across, out) => (out <= J - body * 0.4 ? Math.abs(across) < R : Math.abs(across) < G);
      let ok = Math.abs(u) < R && Math.abs(v) < R;
      if (!ok) ok = (v > 0 && P.includes('s') && arm(u, v)) || (v < 0 && P.includes('n') && arm(u, -v)) || (u > 0 && P.includes('e') && arm(v, u)) || (u < 0 && P.includes('w') && arm(v, -u));
      if (!ok) return null;
      if (c.kind === 'broken' && ((u - 1.55) / 1.15) ** 2 + ((v + 0.1) / 1.25) ** 2 < 1) return null;
      if (c.kind === 'stair') { if (Math.abs(v - 1.8) < 0.45 && Math.abs(u) > 0.95) return null; return y - D.dropM * clamp((1.45 - v) / 3, 0, 1); }
      return y;
    }
    /** A step from `a` { x, y, z } towards (x, z), sliding along what it meets. */
    function step(a, x, z) {
      for (const [bx, bz] of [[x, z], [x, a.z], [a.x, z]]) { const y = floor(bx, bz); if (y !== null && Math.abs(y - a.y) < 0.75) return { x: bx, y, z: bz, room: cellAt(bx, bz).id }; }
      return { x: a.x, y: a.y, z: a.z, room: a.room };
    }
    return { floor, step, cellAt, local, world, centre: (c) => centre(c, D), get guest() { return guest; }, set guest(m) { guest = m || 0; } };
  }

  /* ------------------------------------------------------------ on screen */

  /** `opts`: D (data/labyrinth.json), spec (world.labyrinth), base, renderer, seed, phone, weathered(m). */
  function create(THREE, opts) {
    const D = opts.D, S = opts.spec, LS = S.light, V3 = THREE.Vector3, maze = opts.maze || deal(opts.seed, D), W = walker(maze, D);
    const scene = new THREE.Scene(), holder = new THREE.Group(), group = new THREE.Group(), mat = new THREE.Matrix4(), inv = new THREE.Matrix4(), N = {}, picks = [];
    holder.matrixAutoUpdate = false; group.matrixAutoUpdate = false; group.name = 'labyrinth'; group.visible = false; scene.add(holder); scene.background = new THREE.Color(LS.night);
    const st = { ready: false, failed: false, outside: false, t: 0, at: null, room: 0, wait: [], plan: false }, rooms = new Map();
    const got = (f) => new Promise((ok, no) => new THREE.GLTFLoader().load(f, ok, undefined, no)), flick = (t, s) => (global.Cathedral ? global.Cathedral.flicker(LS.flicker, t, s) : 1);
    const srgb = (t) => { if (THREE.sRGBEncoding) t.encoding = THREE.sRGBEncoding; return t; };
    const disc = (stops) => { const cv = document.createElement('canvas'); cv.width = cv.height = 64; const c = cv.getContext('2d'), g = c.createRadialGradient(32, 32, 1, 32, 32, 31); for (const [k, col] of stops) g.addColorStop(k, col); c.fillStyle = g; c.fillRect(0, 0, 64, 64); return srgb(new THREE.CanvasTexture(cv)); };
    const glow = disc([[0, 'rgba(255,240,205,1)'], [0.18, 'rgba(255,190,100,.75)'], [0.5, 'rgba(255,130,50,.2)'], [1, 'rgba(255,110,30,0)']]);
    const flame = (() => {
      const cv = document.createElement('canvas'); cv.width = 64; cv.height = 96; const c = cv.getContext('2d');
      for (const [w, h, col] of [[27, 86, 'rgba(255,110,30,.34)'], [20, 70, 'rgba(255,170,60,.7)'], [11, 46, 'rgba(255,244,200,1)']]) { c.fillStyle = col; c.beginPath(); c.moveTo(32, 92 - h); c.bezierCurveTo(32 + w * 0.5, 92 - h * 0.62, 32 + w * 1.15, 92 - h * 0.3, 32, 92); c.bezierCurveTo(32 - w * 1.15, 92 - h * 0.3, 32 - w * 0.5, 92 - h * 0.62, 32, 92 - h); c.fill(); }
      return srgb(new THREE.CanvasTexture(cv));
    })();
    const sprite = (map, w, h) => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, fog: false })); s.scale.set(w, h, 1); return s; };
    const fires = [], fire = (into, x, y, z, big) => { const f = { seed: fires.length * 1.7, big, s: sprite(flame, big * 0.62, big), g: sprite(glow, big * 3.4, big * 3.4) }; f.s.position.set(x, y + big * 0.3, z); f.g.position.set(x, y + big * 0.25, z); into.add(f.g); into.add(f.s); fires.push(f); return f; };

    /* ---- lights: a little fill, the nearest torches, and the torch in your hand */
    const hemi = new THREE.HemisphereLight(LS.hemi.sky, LS.hemi.ground, LS.hemi.at); holder.add(hemi);
    const pool = Array.from({ length: opts.phone ? LS.pool.phone : LS.pool.desk }, () => { const l = new THREE.PointLight(LS.fire.colour, 0, LS.fire.distanceM, LS.fire.decay); holder.add(l); return l; });
    const hand = new THREE.PointLight(LS.torch.colour, 0, LS.torch.distanceM, LS.torch.decay); scene.add(hand);
    const lamps = [];
    function surround() {
      if (!opts.renderer || !THREE.PMREMGenerator) return;
      try {
        const es = new THREE.Scene(), g = new THREE.SphereGeometry(10, 24, 12), top = new THREE.Color(LS.env.top), bot = new THREE.Color(LS.env.bottom), col = [], p = g.attributes.position;
        for (let i = 0; i < p.count; i++) { const k = (new V3().fromBufferAttribute(p, i).normalize().y + 1) / 2, c = bot.clone().lerp(top, k * k); col.push(c.r, c.g, c.b); }
        g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3)); es.add(new THREE.Mesh(g, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
        const pm = new THREE.PMREMGenerator(opts.renderer); scene.environment = pm.fromScene(es, 0.03).texture; pm.dispose();
      } catch (e) { /* no surround: the lights alone */ }
    }

    /* ---- the rooms, dealt */
    const paint = {};
    /** A faded bull on a wall `r` metres round (0 is flat), looking +z at the origin. */
    function bull(b, r) {
      const wide = 2.5 * b.size, high = wide / 2, n = r ? 10 : 1, g = new THREE.PlaneGeometry(wide, high, n, 1), uv = g.attributes.uv, p = g.attributes.position;
      const cx = b.pic % 2, cy = Math.floor(b.pic / 2);
      for (let i = 0; i < uv.count; i++) { const u = b.flip ? 1 - uv.getX(i) : uv.getX(i); uv.setXY(i, (cx + u) / 2, 1 - (cy + 1 - uv.getY(i)) / 4); if (r) { const a = p.getX(i) / r; p.setXYZ(i, r * Math.sin(a), p.getY(i), r * (1 - Math.cos(a))); } }
      g.computeVertexNormals(); return new THREE.Mesh(g, paint[b.paint]);
    }
    function dressIn(root, pic) {
      root.updateMatrixWorld(true); root.traverse((o) => { if (o.name) N[o.name] = o; if (o.isMesh && o.material) { o.material.envMapIntensity = LS.env[o.material.name] === undefined ? 0.3 : LS.env[o.material.name]; o.castShadow = o.receiveShadow = false; } });
      pic.flipY = true; srgb(pic); pic.anisotropy = 4;
      for (const k of ['rust', 'slate']) paint[k] = new THREE.MeshStandardMaterial({ map: pic, color: new THREE.Color(S.paint[k]).convertSRGBToLinear(), transparent: true, opacity: S.paint.at, roughness: 1, metalness: 0, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
      for (const m of Object.values(paint)) m.envMapIntensity = 0.3;
      for (const c of maze.cells) {
        const g = new THREE.Group(), [x, y, z] = centre(c, D); g.position.set(x, y, z); g.rotation.y = c.turn * Math.PI / 2; g.userData.room = c.id;
        const put = (name, px, py, pz, yaw) => { const o = N[name].clone(); if (px !== undefined) { const h = new THREE.Group(); h.position.set(px, py, pz); h.rotation.y = yaw || 0; h.add(o); g.add(h); } else g.add(o); return o; };
        put(`room_${c.kind}`); const roof = put(`roof_${c.kind}`); roof.userData.roof = true;
        const lamp = (px, py, pz, yaw) => { put('torch', px, py, pz, yaw); const out = 0.29, up = 0.34, fx = px + Math.sin(yaw) * out, fz = pz + Math.cos(yaw) * out, [ax, az] = spin(fx, fz, g.rotation.y); fire(g, fx, py + up, fz, 0.4); lamps.push({ room: c.id, at: [x + ax, y + py + up + 0.12, z + az], seed: lamps.length * 2.1 }); };
        const on = (side, a, py) => { const i = SIDES.indexOf(side), yaw = (i * 90 + 180) * D2R, [px, pz] = spin(a, D.roomM, i * Math.PI / 2); return [px, py, pz, yaw]; };
        if (c.kind === 'stair') for (const s of [-1, 1]) lamp(s * D.roomM, 1.62, 0.55, -s * Math.PI / 2);
        else if (c.kind === 'chamber') for (const a of LS.chamber) lamp(5.98 * Math.sin(a * D2R), 1.85, 5.98 * Math.cos(a * D2R), (a + 180) * D2R);
        else if (c.torchAt) lamp(...on(c.torchAt.side, c.torchAt.a, 1.6));
        c.bulls.forEach((b, i) => {
          const m = bull(b, c.kind === 'chamber' ? 5.97 : 0);
          if (c.kind === 'chamber') { const a = S.paint.chamber[i] * D2R; m.position.set(5.97 * Math.sin(a), 1.55, 5.97 * Math.cos(a)); m.rotation.y = a + Math.PI; }
          else { const w = 2.5 * b.size, slack = Math.max(0, D.roomM - w / 2 - 0.12), shift = c.torchAt && c.torchAt.side === b.side ? -Math.sign(c.torchAt.a) * Math.min(slack + 0.1, 0.45) : b.along * slack, [px, , pz, yaw] = on(b.side, shift, 0), n = [Math.sin(yaw), Math.cos(yaw)]; m.position.set(px + n[0] * 0.012, 1.5 + b.up * 0.3, pz + n[1] * 0.012); m.rotation.y = yaw; }
          m.renderOrder = 1; g.add(m);
        });
        for (const t of c.things) put(t.what, t.x, t.y || 0, t.z, t.yaw);
        holder.add(g); rooms.set(c.id, g);
      }
      show(st.room);
    }

    /** What can be seen from a room: along each straight run of doorways, and one round every corner of it. */
    function seenFrom(id) {
      const seen = new Set([id]), walk = (c, from, left, straight) => { for (const [s, n] of Object.entries(c.links)) { if (n === from) continue; const same = straight === null || straight === s; if (left <= 0 && !same) continue; if (seen.has(n) && !same) continue; seen.add(n); walk(maze.cells[n], c.id, same ? left : left - 1, s); } };
      walk(maze.cells[id], null, 1, null); return seen;
    }
    function show(id) {
      const was = st.planWas; st.room = id; st.seen = st.plan ? new Set(maze.cells.map((c) => c.id)) : seenFrom(id);
      for (const [k, g] of rooms) { g.visible = st.seen.has(k); if (st.planWas !== st.plan) g.traverse((o) => { if (o.userData.roof) o.visible = !st.plan; }); }
      st.planWas = st.plan; if (was !== st.plan) drawThread();
    }

    /* ---- the red thread: paid out behind you, and wound in as you come back along it */
    const T = S.thread, most = 1600, ring = 5, line = [], tpos = new Float32Array(most * ring * 3), tidx = [];
    for (let i = 0; i < most - 1; i++) for (let k = 0; k < ring; k++) { const a = i * ring + k, b = i * ring + (k + 1) % ring; tidx.push(a, b, a + ring, b, b + ring, a + ring); }
    const tgeo = new THREE.BufferGeometry(); tgeo.setAttribute('position', new THREE.BufferAttribute(tpos, 3)); tgeo.setIndex(tidx); tgeo.setDrawRange(0, 0);
    const threadMesh = new THREE.Mesh(tgeo, new THREE.MeshBasicMaterial({ color: new THREE.Color(T.colour).convertSRGBToLinear(), toneMapped: false })); threadMesh.frustumCulled = false; holder.add(threadMesh);
    function drawThread() {
      const n = Math.min(line.length, most);
      for (let i = 0; i < n; i++) {
        const p = line[i], a = line[Math.max(0, i - 1)], b = line[Math.min(n - 1, i + 1)], dx = b[0] - a[0], dz = b[2] - a[2], l = Math.hypot(dx, dz) || 1, nx = -dz / l, nz = dx / l;
        for (let k = 0; k < ring; k++) { const g = (k / ring) * Math.PI * 2, r = st.plan ? T.planM : T.radiusM; tpos.set([p[0] + nx * Math.cos(g) * r, p[1] + r + Math.sin(g) * r, p[2] + nz * Math.cos(g) * r], (i * ring + k) * 3); }
      }
      tgeo.attributes.position.needsUpdate = true; tgeo.setDrawRange(0, Math.max(0, n - 1) * ring * 6);
    }
    function pay(x, y, z) {
      const i = line.length; let end = line[i - 1]; if (end && Math.hypot(x - end[3], z - end[4]) < T.everyM) return;
      /* back where the thread already lies: wind it in to there */
      for (let k = 0; k < i - 4; k++) if (Math.hypot(x - line[k][3], z - line[k][4]) < T.windM && Math.abs(y - line[k][1]) < 0.6) { line.length = k + 1; drawThread(); return; }
      const w = T.wanderM, a = Math.sin(i * 0.31 + 1.3) * w + Math.sin(i * 0.83) * w * 0.5, b = Math.cos(i * 0.27) * w; line.push([x + a, y, z + b, x, z]); drawThread();
    }
    const threadLong = () => { let m = 0; for (let i = 1; i < line.length; i++) m += Math.hypot(line[i][3] - line[i - 1][3], line[i][4] - line[i - 1][4]); return m; };

    /* ---- the gate, out of doors */
    function dressOut(root) {
      if (global.GroundForm && S.earth) { st.wear = global.GroundForm.earth(THREE, root, S.earth); st.wear(st.land); }
      for (const [i, s] of [[0, -1], [1, 1]]) { const leaf = root.getObjectByName(`leaf_${i}`); if (leaf) leaf.rotation.y = s * S.gate.openDeg * D2R; }
      root.updateMatrixWorld(true);
      root.traverse((o) => { if (/^torch_/.test(o.name)) { const f = fire(group, ...o.position.toArray(), 0.62); f.out = true; f.g.scale.set(3.4, 3.4, 1); } if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.userData = { ...o.userData, kind: 'labyrinth', do: 'far' }; picks.push(o); if (o.material) { o.material.envMapIntensity = 0; if (opts.weathered) opts.weathered(o.material); } } });
      group.add(root);
    }
    (async () => { if (opts.noGate) return; try { dressOut((await got(`${opts.base}gate.glb`)).scene); st.outside = true; if (opts.onOutside) opts.onOutside(); } catch (e) { st.failed = true; st.why = String(e && e.message); } })();
    async function near() {
      if (st.sent) return; st.sent = true; surround();
      try { const [m, pic] = await Promise.all([got(`${opts.base}pieces.glb`), new Promise((ok, no) => new THREE.TextureLoader().load(`${opts.base}bulls.png`, ok, undefined, no))]); dressIn(m.scene, pic); st.ready = true; const w = st.wait; st.wait = []; for (const f of w) f(); } catch (e) { st.failed = true; st.why = String(e && e.stack || e); }
    }

    /* ---- the frame */
    function burn() { for (const f of fires) { const k = flick(st.t, f.seed); f.s.scale.set(f.big * 0.62 * (0.9 + 0.12 * k), f.big * (0.78 + 0.24 * k), 1); f.g.material.opacity = 0.42 * k; } }
    /** The gate's own ground, in its metres: the steps and the porch you may walk on, and what stops you. */
    function lift(x, z) { const g = S.gate, up = S.site.overPadM; return z < -0.5 || z > g.stepsM || Math.abs(x) > g.stepHalfM + (z > g.faceM ? 0.4 : 0) ? 0 : z <= g.faceM ? up : up * (Math.floor(((g.stepsM - z) / (g.stepsM - g.faceM)) * 4) + 1) / 5; }
    function solid(x, z) {
      const g = S.gate, b = 0.3;
      if (Math.abs(x) < g.halfM + b && z < g.faceM + b && z > g.backM) return !(z > 0 && Math.abs(x) < g.porchM - b && !(Math.abs(Math.abs(x) - g.columnM) < 0.34 + b && Math.abs(z - 1.12) < 0.34 + b));
      return Math.hypot(x / g.hill[0], (z + g.hill[1]) / (z > -g.hill[1] ? g.hill[2] : g.hill[3])) < 1;
    }
    function outdoors(dt, dark) { if (!st.outside || !group.visible) return; st.t += dt; for (const f of fires) if (f.out) f.s.visible = f.g.visible = dark > 0.25; burn(); }
    function update(dt, ctx) {
      st.t += dt; if (!st.ready) return;
      hemi.intensity = st.plan ? LS.plan : LS.hemi.at; inv.copy(holder.matrix).invert(); const me = ctx.camera.position.clone().applyMatrix4(inv);
      const list = lamps.filter((l) => st.seen.has(l.room)).map((l) => ({ l, d: Math.hypot(l.at[0] - me.x, l.at[2] - me.z) + (l.room === st.room ? 0 : 2) })).sort((a, b) => a.d - b.d);
      pool.forEach((p, i) => { const q = list[i]; if (!q || st.plan) { p.intensity = 0; return; } const l = q.l, fade = i === pool.length - 1 && list[i + 1] ? clamp((list[i + 1].d - q.d) / 1.5, 0.1, 1) : 1; p.position.set(...l.at); p.intensity = LS.fire.intensity * flick(st.t, l.seed) * fade; });
      hand.intensity = st.plan ? 0 : LS.torch.intensity * flick(st.t, 5); const d = ctx.camera.getWorldDirection(new V3()); hand.position.copy(ctx.camera.position).addScaledVector(d, 0.35); hand.position.y -= 0.25;
      burn();
    }
    function render(renderer, camera) {
      const tm = renderer.toneMapping, te = renderer.toneMappingExposure; if (THREE.ACESFilmicToneMapping !== undefined) { renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = LS.exposure; }
      renderer.render(scene, camera); renderer.toneMapping = tm; renderer.toneMappingExposure = te;
    }

    /* ---- the Minotaur at home (P-125): his figure is docs/js/monsterform.js's, world.js makes and moves it */
    const lair = () => rooms.get(maze.chamber), P = D.chamber.stand;
    /** Stand a figure in the round chamber, facing the door, or take it away (null). `solid` false leaves it lying there to be stepped over. */
    function guest(fig, solid) {
      if (st.guest && st.guest !== fig && st.guest.group.parent) st.guest.group.parent.remove(st.guest.group);
      st.guest = fig || null; W.guest = fig && solid !== false ? D.minotaur.bodyM : 0;
      if (!fig || !lair()) return;
      fig.group.position.set(P[0], P[1], P[2]); fig.group.traverse((o) => { if (o.isMesh && o.material) for (const m of [].concat(o.material)) m.envMapIntensity = LS.env.guest === undefined ? 0.3 : LS.env.guest; });
      if (fig.group.parent !== lair()) lair().add(fig.group);
    }
    /** You, in the chamber's own metres: what the figure turns to face. */
    const fromChamber = () => { if (!st.at) return null; const [x, z] = W.local(maze.cells[maze.chamber], st.at.x, st.at.z); return { x, z }; };
    /** Whether he is what the middle of the view rests on, near enough to speak of. */
    function reach(camera) {
      if (!st.guest || !W.guest || !st.at || st.at.room !== maze.chamber) return null;
      const to = new V3(P[0], 1.3, P[2]); lair().localToWorld(to); const d = to.sub(camera.position), far = d.length();
      return far < 4.5 && d.normalize().dot(camera.getWorldDirection(new V3())) > 0.88 ? { kind: 'maze', id: D.minotaur.monster } : null;
    }

    /* ---- where you are */
    function stand(p) { const y = W.floor(p.x, p.z), c = W.cellAt(p.x, p.z); st.at = { x: p.x, y: y === null ? 0 : y, z: p.z, room: c ? c.id : 0 }; show(st.at.room); pay(st.at.x, st.at.y, st.at.z); return st.at; }
    function walk(x, z) { const s = W.step(st.at, x, z); if (s.room !== st.room) show(s.room); st.at = s; pay(s.x, s.y, s.z); return s; }

    return {
      scene, holder, group, picks, maze, walker: W, spec: { organ: false }, lift, solid, reach, guest, fromChamber, near, walk, stand, update, outdoors, render, show, matrix: mat, line,
      get ready() { return st.ready; }, get outside() { return st.outside; }, get failed() { return st.failed; }, get at() { return st.at; }, get room() { return { inner: maze.cells[st.room].kind === 'chamber' ? [12, 12] : [D.roomM * 2, D.cellM], h: D.wallM }; }, get thread() { return threadLong(); },
      onReady(cb) { if (st.ready) cb(); else if (!st.failed) st.wait.push(cb); },
      /** Its own banks and slopes in the land's material, or, given nothing, as they were made (docs/js/groundform.js earth). */
      wear(m) { st.land = m || null; if (st.wear) st.wear(st.land); },
      place(s) { mat.makeRotationY(s.yaw).setPosition(s.x, s.level + S.site.overPadM, s.z); group.matrix.copy(mat); holder.matrix.copy(mat); group.updateMatrixWorld(true); holder.updateMatrixWorld(true); },
      quit() { st.at = null; line.length = 0; drawThread(); },
      /** Lift the ceilings off and light it evenly, to be looked at from above. */
      plan(v) { st.plan = !!v; show(st.room); },
      state: () => ({ kind: 'labyrinth', ready: st.ready, outside: st.outside, failed: st.failed, why: st.why, at: st.at, kindOf: st.at && maze.cells[st.at.room].kind, thread: threadLong(), lights: pool.filter((p) => p.intensity > 0).length, guest: st.guest ? { at: st.guest.group.position.toArray(), solid: W.guest > 0 } : null }),
    };
  }

  global.Labyrinth = { on, homeOn, shipOn, deal, lay, deckOf, stream, walker, create, wayTo };
  if (typeof module !== 'undefined' && module.exports) module.exports = global.Labyrinth;
})(typeof window !== 'undefined' ? window : globalThis);
