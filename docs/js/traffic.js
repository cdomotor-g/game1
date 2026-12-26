/*
 * game1 traffic - trade seen moving (GOOD-TO-GREAT 6.4). Every trader out on
 * the road in view, yours and every other player's, drawn as the way it
 * carries: a porter with a pack, a cart or a caravan walked along, a sled, a
 * barge, a ship, a galley, a fishing smack or a submarine on the water, an airship over the road, and the hireling
 * escort a step behind. A ship or barge a town owns and is not using lies
 * moored by the town.
 *
 * Nothing is drawn that the table does not hold (Q2.1): where a trader is
 * comes off `town.trader` (its route, its legs left, where it stands), and a
 * moored ship off `town.vehicles`. How each way of carrying LOOKS is the
 * mode's own `look` (data/transport.json) drawn by components.json
 * townLife.traffic, built from parts by docs/js/vehicleform.js. The logic half
 * (onRoad, moored, idleAirships, teamOf) needs no THREE, so tools/check-world.mjs reads it;
 * vehicle() draws.
 */
(function (global) {
  'use strict';

  const TK = (D) => D.raw.components.townLife.traffic;
  const modeOf = (D, id) => (D.raw.transport.modes || []).find((m) => m.id === id) || { id, name: id, look: 'pack' };
  const lookOf = (D, id) => {
    const m = modeOf(D, id), L = TK(D).looks;
    return { mode: m, look: L[m.look] ? m.look : 'pack', spec: L[m.look] || L.pack };
  };
  /**
   * The look of a town's way of carrying: a train wears the engine, and an airship or a ship the vessel, of the card the town
   * drew when it bought it (table.js dealCard; vehicleModel.heroes). A look's own `hero` is worn where there is no card.
   */
  const specOf = (D, L, town) => {
    const card = town && town.vehicleCards && town.vehicleCards[L.mode.id], H = D.raw.components.vehicleModel.heroes;
    return card && (onRails(L.spec) || inAir(L.spec) || onWater(L.spec)) && H && H.models && H.models[card] ? { ...L.spec, hero: card } : L.spec;
  };
  const onWater = (spec) => spec.shape === 'hull' || spec.shape === 'submarine';
  /** How deep a boat is laden, for the pile that lies in it: 'full' from `fullFrom` of what its mode carries, 'half' for less, null for nothing (vehicleModel.boat, heroes `loads`). */
  function holdOf(D, mode, load) {
    const kg = Object.entries(load || {}).reduce((n, [id, q]) => n + (Number(q) || 0) * ((D.byId.commodity.get(id) || {}).massKg || 0), 0);
    return kg <= 0 ? null : kg >= mode.capacity * D.raw.components.vehicleModel.boat.fullFrom ? 'full' : 'half';
  }

  /**
   * Every trader the view of place `at` can see, on route `routeId`:
   * [{ seat, mode, look, spec, escort, where: 'road' | 'stall' | 'far', d, coming, to, legsLeft }].
   * d is how far down the road from this place's signpost, 0 at the sign and 1
   * where the haze takes it; `coming` says it is heading towards this place.
   * `dayShare` (0 at dawn, 1 at dusk) is how much of today has gone: a trader is
   * that share of the way through today's leg, so it creeps along the road as the
   * hours go and stands at dusk exactly where tomorrow's dawn puts it.
   */
  function onRoad(D, t, at, routeId, dayShare) {
    const out = [];
    t.seats.forEach((s, seat) => {
      const tr = s.town && s.town.trader;
      if (!tr) return;
      const home = s.place, L = lookOf(D, tr.mode), base = { seat, mode: L.mode, look: L.look, spec: specOf(D, L, s.town), escort: tr.escort || null, to: tr.to, legsLeft: tr.legsLeft, load: tr.load || {} };
      if (tr.at !== null && tr.at !== undefined) {
        if (tr.at === at && at !== home) out.push({ ...base, where: 'stall', d: 0, coming: false, at: tr.at });
        else if (at === home) out.push({ ...base, where: 'far', d: 1, coming: false, at: tr.at });
        return;
      }
      /* a fishing boat goes nowhere (Law 9.7): it lies off the town's own water, a little further out the longer it has been gone */
      if (tr.fishing) { if (at === home) out.push({ ...base, where: 'road', d: 0.25 + 0.1 * Math.min(1, dayShare || 0), coming: false, fishing: true }); return; }
      if (tr.route !== routeId) return;
      const total = Math.max(1, (tr.plan || []).length), today = tr.legsLeft > 0 ? Math.max(0, Math.min(1, dayShare || 0)) : 0;
      const done = Math.min(total, total - tr.legsLeft + today), away = tr.to !== home;
      const fromHome = away ? done / total : 1 - done / total;
      if (at === home) out.push({ ...base, where: 'road', d: fromHome, coming: !away });
      else if (at === tr.to || at === tr.from) out.push({ ...base, where: 'road', d: 1 - fromHome, coming: away });
    });
    return out;
  }

  /** The ships and barges the towns standing at `at` own and are not sailing: [{ seat, mode, look, spec }]; with `all`, those out sailing too, marked `away`. */
  function moored(D, t, at, all) { return idle(D, t, at, onWater, all); }
  /** The trains the towns standing at `at` own and are not running, the same way: they stand at the platform. */
  function idleTrains(D, t, at) { return idle(D, t, at, onRails); }
  /** And the airships, home between journeys: they lie at the town's own airfield (docs/js/airfield.js). */
  function idleAirships(D, t, at) { return idle(D, t, at, inAir); }
  /** Whether a town owns an airship, home or away: its airfield stands as long as it does. */
  const ownsAirship = (D, town) => (town.vehicles || []).some((v) => inAir(lookOf(D, v).spec));
  function idle(D, t, at, sort, all) {
    const out = [];
    t.seats.forEach((s, seat) => {
      if (s.place !== at || !s.town) return;
      const busy = s.town.trader && s.town.trader.mode;
      const seen = new Set();
      for (const v of s.town.vehicles || []) {
        const L = lookOf(D, v);
        if (!sort(L.spec) || (v === busy && !all) || seen.has(v)) continue;
        seen.add(v);
        out.push({ seat, mode: L.mode, look: L.look, spec: specOf(D, L, s.town), away: v === busy });
      }
    });
    return out;
  }

  /**
   * How many animals pull a way of carrying, read off the table (Q2.1): a team
   * the look always has (a sled's dogs, vehicleModel.teams[].count), or as many
   * of the town's own animals as the mode's upgrade hitches and its stock holds
   * (a cart's horse, a caravan's pair: data/transport.json upgrade). None when
   * the town has none - and then a person walks it between the shafts.
   */
  function teamOf(D, modeId, town) {
    const L = lookOf(D, modeId), kit = D.raw.components.vehicleModel, T = kit && L.spec.team && kit.teams[L.spec.team];
    if (!T) return 0;
    if (T.count) return T.count;
    const up = L.mode.upgrade;
    if (!up || up.commodity !== T.stock) return 0;
    return Math.max(0, Math.min(up.qty, (town && town.stock && town.stock[T.stock]) || 0));
  }

  /* ---- drawing */
  const mats = new Map();
  function mat(THREE, hex) { if (!mats.has(hex)) mats.set(hex, new THREE.MeshLambertMaterial({ color: hex, flatShading: true })); return mats.get(hex); }
  const box = (THREE, w, h, d, hex) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat(THREE, hex));
  function wheel(THREE, r, hex) { const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, 0.08, 10), mat(THREE, hex)); m.rotation.z = Math.PI / 2; return m; }

  /** One handcart or wagon, its length along z, its front at z = 0, standing on y = 0. */
  function cart(THREE, spec) {
    const g = new THREE.Group(), L = spec.lengthM || 2.4, W = L * 0.45, dark = '#' + new THREE.Color(spec.colour).multiplyScalar(0.6).getHexString();
    const bed = box(THREE, W, 0.12, L, spec.colour); bed.position.set(0, 0.55, -L / 2); g.add(bed);
    for (const sx of [-1, 1]) { const side = box(THREE, 0.06, 0.3, L, spec.colour); side.position.set(sx * W / 2, 0.75, -L / 2); g.add(side); }
    const load = box(THREE, W * 0.8, 0.4, L * 0.7, spec.load || '#C9B48A'); load.position.set(0, 0.82, -L / 2); g.add(load);
    const n = spec.wheels || 2, r = 0.38;
    for (let k = 0; k < n; k++) {
      const z = n === 2 ? -L / 2 : -L * (0.18 + 0.64 * Math.floor(k / 2));
      const wh = wheel(THREE, r, dark); wh.position.set((k % 2 ? 1 : -1) * (W / 2 + 0.06), r, z); g.add(wh);
    }
    for (const sx of [-1, 1]) { const shaft = box(THREE, 0.05, 0.05, 1.1, dark); shaft.position.set(sx * W * 0.3, 0.6, 0.45); g.add(shaft); }
    return g;
  }

  /**
   * What a way of carrying looks like, facing +z, for the person who walks it
   * to stand in front of (pack: nothing more - the person carries it on their
   * back). spec is components.json townLife.traffic.looks[look].
   */
  function vehicle(THREE, spec, opts) {
    /* built from parts (docs/js/vehicleform.js) wherever the kit is on the page; the boxes below are what it was first drawn as */
    const VF = global.VehicleForm;
    if (VF && global.GameData && global.GameData.raw.components.vehicleModel && ['wagon', 'sled', 'train', 'airship', 'pump-cart'].includes(spec.shape)) {
      const built = VF.build(THREE, spec, opts || {});
      if (built) return built;
    }
    const g = new THREE.Group();
    if (spec.shape === 'cart' || spec.shape === 'wagon' || spec.shape === 'train') {
      const n = spec.count || 1, L = spec.lengthM || 2.4;
      for (let k = 0; k < n; k++) { const c = cart(THREE, spec); c.position.z = -0.9 - k * (L + 0.9); g.add(c); }
    } else if (spec.shape === 'sled') {
      const L = spec.lengthM || 2.4, dark = '#' + new THREE.Color(spec.colour).multiplyScalar(0.6).getHexString();
      for (const sx of [-1, 1]) { const run = box(THREE, 0.06, 0.06, L + 0.3, dark); run.position.set(sx * 0.45, 0.05, -0.9 - L / 2); g.add(run); }
      const deck = box(THREE, 1, 0.1, L, spec.colour); deck.position.set(0, 0.25, -0.9 - L / 2); g.add(deck);
      const load = box(THREE, 0.8, 0.45, L * 0.7, spec.load || '#C9B48A'); load.position.set(0, 0.52, -0.9 - L / 2); g.add(load);
    } else if (spec.shape === 'hull') {
      const L = spec.lengthM || 8, W = L * 0.3;
      const hull = new THREE.Mesh(new THREE.CylinderGeometry(W / 2, W / 2.6, L, 8, 1, false, 0, Math.PI), mat(THREE, spec.colour));
      /* the half-cylinder's axis laid along the keel (z), its curve down, flattened in depth */
      hull.rotation.set(Math.PI / 2, 0, -Math.PI / 2, 'ZYX'); hull.scale.set(0.55, 1, 1); hull.position.y = 0.35; g.add(hull);
      const deck = box(THREE, W * 0.9, 0.08, L * 0.92, '#' + new THREE.Color(spec.colour).multiplyScalar(1.25).getHexString()); deck.position.y = 0.38; g.add(deck);
      if (spec.sail) {
        const mast = box(THREE, 0.12, L * 0.75, 0.12, spec.colour); mast.position.set(0, 0.38 + L * 0.375, 0); g.add(mast);
        const sail = new THREE.Mesh(new THREE.PlaneGeometry(W * 1.4, L * 0.5), new THREE.MeshLambertMaterial({ color: spec.sail, side: THREE.DoubleSide }));
        sail.rotation.y = Math.PI / 2; sail.position.set(0, 0.38 + L * 0.45, 0.1); g.add(sail);
      } else { const load = box(THREE, W * 0.7, 0.5, L * 0.6, '#C9B48A'); load.position.y = 0.66; g.add(load); }
      /* a smack's net heaped aft, a galley's oars down each side and its beak at the waterline */
      if (spec.net) { const net = box(THREE, W * 0.6, 0.35, L * 0.22, spec.net); net.position.set(0, 0.6, -L * 0.3); g.add(net); }
      if (spec.oars) {
        const n = spec.oars, dark = '#' + new THREE.Color(spec.colour).multiplyScalar(0.7).getHexString();
        for (const sx of [-1, 1]) for (let k = 0; k < n; k++) {
          const oar = box(THREE, W * 0.9, 0.05, 0.08, dark);
          oar.position.set(sx * W * 0.62, 0.3, -L * 0.36 + (k + 0.5) * (L * 0.72) / n);
          oar.rotation.z = -sx * 0.35; g.add(oar);
        }
      }
      if (spec.ram) { const ram = new THREE.Mesh(new THREE.ConeGeometry(W * 0.12, L * 0.12, 6), mat(THREE, spec.ram)); ram.rotation.x = Math.PI / 2; ram.position.set(0, 0.1, L / 2 + L * 0.05); g.add(ram); }
    } else if (spec.shape === 'submarine') {
      /* a brass cigar lying awash: most of it under the line, a tower and a row of glass ports above */
      const L = spec.lengthM || 10, R = L * 0.09, up = spec.awashM === undefined ? 0.25 : spec.awashM;
      const body = new THREE.Mesh(new THREE.SphereGeometry(R, 12, 8), mat(THREE, spec.colour)); body.scale.set(1, 1, L / (2 * R)); body.position.y = up - R * 0.4; g.add(body);
      const tower = box(THREE, R * 0.9, R * 1.1, L * 0.16, spec.colour); tower.position.set(0, up + R * 0.5, L * 0.08); g.add(tower);
      for (let k = 0; k < 4; k++) for (const sx of [-1, 1]) {
        const port = new THREE.Mesh(new THREE.CircleGeometry(R * 0.16, 10), mat(THREE, spec.port || '#C9D6CF'));
        port.position.set(sx * R * 0.93, up + R * 0.05, -L * 0.22 + k * L * 0.14); port.rotation.y = sx * Math.PI / 2; g.add(port);
      }
      const fin = box(THREE, 0.06, R * 1.2, L * 0.08, spec.colour); fin.position.set(0, up - R * 0.2, -L / 2 + L * 0.03); g.add(fin);
    } else if (spec.shape === 'airship') {
      const L = spec.lengthM || 12;
      const bag = new THREE.Mesh(new THREE.SphereGeometry(L / 2, 12, 8), mat(THREE, spec.colour)); bag.scale.set(0.32, 0.32, 1); bag.position.y = spec.altitudeM || 20; g.add(bag);
      const gon = box(THREE, L * 0.12, L * 0.07, L * 0.3, spec.load || '#6E5236'); gon.position.y = (spec.altitudeM || 20) - L * 0.24; g.add(gon);
      for (const sz of [-1, 1]) { const rope = box(THREE, 0.03, L * 0.1, 0.03, '#3A3A3A'); rope.position.set(0, (spec.altitudeM || 20) - L * 0.17, sz * L * 0.1); g.add(rope); }
    }
    if (VF && VF.wearBoat && spec.hero && onWater(spec)) VF.wearBoat(THREE, g, spec, opts);
    return g;
  }

  /** A way of carrying that runs on rails, and so is drawn on a track beside the road rather than walked along it. */
  const onRails = (spec) => spec.shape === 'train' || spec.shape === 'pump-cart', inAir = (spec) => spec.shape === 'airship';

  global.Traffic = { onRoad, moored, idleTrains, idleAirships, ownsAirship, inAir, vehicle, lookOf, specOf, onWater, onRails, teamOf, holdOf };
})(typeof window !== 'undefined' ? window : globalThis);
