/*
 * game1 journey - one trip, worked out from the game's own hours, for every
 * way of seeing it (docs/design/17, "Going between towns").
 *
 * THE RULES EXIST ONCE. Nothing here decides anything: where a trader is comes
 * off `town.trader` (its route, its plan of day legs, its legs left), and how
 * much of today has gone is the town's hours spent over its hours. This file
 * turns those into how far along the real road the cart is, in hexes, so the
 * ride-along, the squeezed road and open land can all read the same number.
 *
 *   trip(D, t, seat)        the trip a seat's trader is on, or null
 *   legsDone(trip, share)   legs behind the cart, fractional: today's share of today's leg
 *   along(trip, legs)       hexes from the place the trip left, 0 at its gate, n at the far one
 *   fromHere(trip, at, s)   the same, counted from the place on view (null if it is neither end)
 *   pieces(trip, at, s, behind, ahead)   the hexes of road to lay round the cart, counted from `at`
 *   daysLeft(trip)          how many nights must turn before the cart arrives
 *
 * The logic half needs no THREE, so tools/check-world.mjs reads it; stand()
 * lays a piece of the road on the stage. How it looks is components.json
 * world.rideAlong; nothing here types a size.
 */
(function (global) {
  'use strict';

  const routeById = (D, id) => D.raw.places.routes.find((r) => r.id === id) || null;

  /** The trip seat `seat`'s trader is on, or null when it is at home or standing at a market. */
  function trip(D, t, seat) {
    const s = t.seats[seat], tr = s && s.town && s.town.trader;
    if (!tr || (tr.at !== null && tr.at !== undefined) || !(tr.legsLeft > 0)) return null;
    const rt = routeById(D, tr.route);
    if (!rt) return null;
    const plan = (tr.plan || []).map((l) => l.length);
    const n = rt.ground.length, from = tr.from || rt.between.find((x) => x !== tr.to);
    /* the hexes in the order the cart crosses them, from the gate it left */
    const order = rt.ground.map((_, k) => k);
    if (rt.between[0] !== from) order.reverse();
    return {
      seat, route: rt.id, from, to: tr.to, home: s.place, n, mode: tr.mode,
      plan: plan.length ? plan : [n], total: Math.max(1, plan.length || 1), legsLeft: tr.legsLeft,
      hexes: order.map((hex) => ({ hex, code: rt.ground[hex] })),
    };
  }

  /** Legs behind the cart: the legs already walked, and today's share of today's (0 at dawn, 1 at dusk). */
  function legsDone(tp, share) {
    const today = Math.max(0, Math.min(1, share || 0));
    return Math.min(tp.total, tp.total - tp.legsLeft + today);
  }

  /** Hexes from the gate the trip left: each leg covers the hexes its plan put in it, at an even pace through them. */
  function along(tp, legs) {
    const L = Math.max(0, Math.min(tp.total, legs));
    let s = 0;
    for (let k = 0; k < tp.plan.length; k++) {
      const f = Math.max(0, Math.min(1, L - k));
      s += tp.plan[k] * f;
      if (f < 1) break;
    }
    return Math.min(tp.n, s);
  }

  /** The same distance counted from the place on view, or null if the view is at neither end of the road. */
  function fromHere(tp, at, s) {
    if (at === tp.from) return s;
    if (at === tp.to) return tp.n - s;
    return null;
  }

  /**
   * The hexes of the road to lay round a cart standing `s` hexes from `at`:
   * `behind` hexes back, `ahead` forward, the way it is going. Each is
   * { step, hex, code }, step counted out from `at` (0 is the hex beside it),
   * the same count docs/js/unknownground.js lays the road with.
   */
  function pieces(tp, at, s, behind, ahead) {
    const fromAt = at === tp.from ? tp.hexes : at === tp.to ? tp.hexes.slice().reverse() : null;
    if (!fromAt) return [];
    const going = at === tp.from ? 1 : -1, here = Math.floor(Math.max(0, Math.min(tp.n - 1, s)));
    const lo = Math.max(0, going > 0 ? here - behind : here - ahead), hi = Math.min(tp.n - 1, going > 0 ? here + ahead : here + behind);
    const out = [];
    for (let step = lo; step <= hi; step++) out.push({ step, hex: fromAt[step].hex, code: fromAt[step].code });
    return out;
  }

  /** Nights that must turn before the cart arrives: one leg a night (Book I, Loading and routes). */
  const daysLeft = (tp) => (tp ? tp.legsLeft : 0);

  /** Has the trip `tp` (taken earlier) ended on table `t`? True once the trader stands at its far end or is home. */
  function arrived(t, tp) {
    const tr = t.seats[tp.seat].town.trader;
    return !tr || (tr.at !== null && tr.at !== undefined) || tr.to !== tp.to || tr.route !== tp.route;
  }

  /* ---------------------------------------------------------------- drawing */

  /** A hexagon draped over the ground, a point to the east, finely cut so it follows the hills. */
  function sheet(THREE, radius, c, heightAt, lift, cuts) {
    const pos = [];
    const corner = (k) => ({ x: c.x + Math.cos((k * Math.PI) / 3) * radius, z: c.z + Math.sin((k * Math.PI) / 3) * radius });
    const at = (p) => [p.x, heightAt(p.x, p.z) + lift, p.z];      // each triangle is wound to face up, or the country is not drawn at all
    for (let k = 0; k < 6; k++) {
      const a = corner(k), b = corner(k + 1);
      const p = (i, j) => ({ x: c.x + ((a.x - c.x) * i + (b.x - c.x) * j) / cuts, z: c.z + ((a.z - c.z) * i + (b.z - c.z) * j) / cuts });
      for (let i = 0; i < cuts; i++) for (let j = 0; i + j < cuts; j++) {
        pos.push(...at(p(i, j)), ...at(p(i, j + 1)), ...at(p(i + 1, j)));
        if (i + j + 1 < cuts) pos.push(...at(p(i + 1, j)), ...at(p(i, j + 1)), ...at(p(i + 1, j + 1)));
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.computeVertexNormals();
    return g;
  }

  /** A seeded scatter, so a piece of road looks the same each time the cart passes it. */
  function rng(seed) { let s = (seed * 2654435761) % 2147483647 || 7; return () => ((s = (s * 16807) % 2147483647) / 2147483647); }

  const mats = new Map();
  function mat(THREE, hex) { if (!mats.has(hex)) mats.set(hex, new THREE.MeshLambertMaterial({ color: hex, flatShading: true })); return mats.get(hex); }

  /** What grows or lies on a piece of country, from its terrain's props (world.rideAlong.props). */
  function scatter(THREE, P, c, radius, heightAt, seed, clearM, colours, rail) {
    const g = new THREE.Group();
    if (!P || !P.perHex) return g;
    const r = rng(seed);
    const span = (a) => a[0] + r() * (a[1] - a[0]);
    for (let k = 0; k < P.perHex; k++) {
      const a = r() * Math.PI * 2, d = Math.sqrt(r()) * radius * 0.92, x = c.x + Math.cos(a) * d, z = c.z + Math.sin(a) * d;
      if (Math.abs(x) < clearM || (rail && Math.abs(x - rail.x) < rail.clearM)) continue;              // the road itself stays clear, and a railway beside it
      const y = heightAt(x, z);
      if (colours.seaY !== undefined && y < colours.seaY + 0.2) continue;               // nothing grows out of the sea
      let m;
      if (P.kind === 'tree') {
        const h = span(P.heightM), trunk = new THREE.Mesh(new THREE.CylinderGeometry(h * 0.035, h * 0.05, h * 0.3, 5), mat(THREE, P.trunk));
        trunk.position.y = h * 0.15;
        const crown = new THREE.Mesh(new THREE.ConeGeometry(h * 0.22, h * 0.78, 7), mat(THREE, P.colour));
        crown.position.y = h * 0.6;
        m = new THREE.Group(); m.add(trunk); m.add(crown); m.userData.tallM = h;
      } else if (P.kind === 'rock') {
        const sz = span(P.sizeM);
        m = new THREE.Mesh(new THREE.DodecahedronGeometry(sz), mat(THREE, P.colour || colours.rock));
        m.scale.y = 0.6; m.rotation.set(r() * 3, r() * 3, 0);
      } else if (P.kind === 'bush') {
        const sz = span(P.sizeM);
        m = new THREE.Mesh(new THREE.IcosahedronGeometry(sz), mat(THREE, P.colour));
        m.scale.y = 0.7;
      } else if (P.kind === 'reed') {
        const h = span(P.heightM);
        m = new THREE.Mesh(new THREE.ConeGeometry(0.12, h, 4), mat(THREE, P.colour));
        m.position.y = h / 2;
      }
      if (!m) continue;
      const holder = new THREE.Group();
      holder.add(m); holder.position.set(x, y, z);
      if (P.kind !== 'reed' && P.kind !== 'tree') m.castShadow = true;
      g.add(holder);
    }
    return g;
  }

  /**
   * Lay the pieces of road on the stage. `o`:
   *   THREE, list (from pieces()), centreOf(step) -> { x, z }, radius (the
   *   stage's hex radius), heightAt(x, z), real(x, z) -> true where the stage
   *   has real ground already (data/ground.json), spec (world.rideAlong),
   *   terrain(code) -> { id, colour } (and a `map` with its `tileM` for one seen close to, or `real`, the material of real ground), road { colour, width, lay(x, z0, z1, lift) -> a mesh, where the ground is drawn real }, rock (a hex colour).
   * Where the stage has real ground the real ground shows, and only the
   * track and what grows on it are added; past it, the piece is the board's
   * own terrain, painted in its wash. The track starts where the stage's own
   * road ends (road.end, a z). Returns a THREE.Group.
   */
  function stand(o) {
    const { THREE, list, centreOf, radius, heightAt, spec } = o;
    const group = new THREE.Group();
    group.name = 'journey';
    for (const x of list) {
      const c = centreOf(x.step), tr = o.terrain(x.code);
      const piece = new THREE.Group();
      piece.userData = { kind: 'journey', step: x.step, hex: x.hex, code: x.code };
      if (!o.real(c.x, c.z)) {
        const g = sheet(THREE, radius, c, heightAt, spec.lift, spec.cuts);
        if (tr.map) { const p = g.attributes.position, uv = new Float32Array(p.count * 2); for (let i = 0; i < p.count; i++) { uv[i * 2] = p.getX(i) / tr.tileM; uv[i * 2 + 1] = p.getZ(i) / tr.tileM; } g.setAttribute('uv', new THREE.BufferAttribute(uv, 2)); }
        const m = new THREE.Mesh(g, tr.real || new THREE.MeshLambertMaterial(tr.map ? { map: tr.map } : { color: tr.colour }));
        m.receiveShadow = true;
        piece.add(m);
      }
      {
        /* the track across it, a hand above the wash, from where the stage's own road ends (o.road.end, a z) */
        const half = radius * Math.sqrt(3) / 2, z0 = c.z - half, z1 = Math.min(c.z + half, o.road.end === undefined ? c.z + half : o.road.end);
        if (z1 > z0 + 0.1 && o.road.lay) piece.add(o.road.lay(c.x, z0, z1, spec.lift * 2));
        else if (z1 > z0 + 0.1) {
          const geo = new THREE.PlaneGeometry(o.road.width, z1 - z0, 1, 8);
          geo.rotateX(-Math.PI / 2);                     // lie flat: the strip runs along z
          const sp = geo.attributes.position, mid = (z0 + z1) / 2;
          for (let i = 0; i < sp.count; i++) { const px = sp.getX(i), pz = mid + sp.getZ(i); sp.setXYZ(i, px, heightAt(px, pz) + spec.lift * 2, pz); }
          geo.computeVertexNormals();
          piece.add(new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ color: o.road.colour, polygonOffset: true, polygonOffsetFactor: -2 })));
        }
      }
      piece.add(scatter(THREE, (spec.props || {})[tr.id], c, radius, heightAt, (x.hex + 1) * 131 + x.step * 7, spec.clearM, { rock: o.rock, seaY: o.seaY }, o.rail));
      group.add(piece);
    }
    return group;
  }

  /** The far town's gate at the end of the road: two posts and a board with its name. `label(text)` gives a texture. */
  function gate(THREE, spec, at, heightAt, colour, label, name) {
    const g = new THREE.Group(), h = spec.gate.heightM, y = heightAt(at.x, at.z);
    for (const sx of [-1, 1]) {
      const post = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.17, h, 6), mat(THREE, colour));
      post.position.set(sx * spec.gate.widthM / 2, y + h / 2, at.z); g.add(post);
    }
    const board = new THREE.Mesh(new THREE.PlaneGeometry(spec.gate.widthM * 0.9, 0.7), new THREE.MeshBasicMaterial({ map: label(name), side: THREE.DoubleSide }));
    board.position.set(0, y + h - 0.4, at.z);
    g.add(board);
    return g;
  }

  /**
   * Today's walk on foot (P-113, components.json world.walkRoad), laid out on the
   * road as seen from the place on view: `plan` is Heroes.legPlan's, `hex` the
   * route hex the hero last entered (or null), `at` the place on view. Gives where
   * you start (d0, in hexes out from `at`), the line of each hex you enter
   * (entries), and the furthest the pace lets you go (dMax). Pure, so the page and
   * the checks lay it out the same way.
   */
  function footLeg(D, plan, at, hex, endHexes) {
    const rt = D.raw.places.routes.find((r) => r.id === plan.route), n = rt.ground.length;
    const out = plan.to !== at, dk = (k) => (rt.between[0] === at ? k : n - 1 - k);
    const d0 = hex !== null && hex !== undefined ? dk(hex) + 0.5 : (plan.from === at ? 0 : n);
    const entries = plan.steps.map((s) => (out ? dk(s.hex) : dk(s.hex) + 1));
    const last = plan.steps[plan.steps.length - 1];
    const dMax = plan.arrives ? (out ? n : 0) : !last ? d0 : out ? dk(last.hex) + 1 - endHexes : dk(last.hex) + endHexes;
    const left = plan.order.length - plan.done;
    return { route: plan.route, from: plan.from, to: plan.to, n, hexes: plan.order.slice(), d0, dMax, entries, arrives: plan.arrives, daysLeft: Math.max(1, Math.ceil(left / Math.max(1, plan.steps.length))) };
  }

  global.Journey = { trip, legsDone, along, fromHere, pieces, daysLeft, arrived, stand, gate, footLeg };
})(typeof window !== 'undefined' ? window : globalThis);
