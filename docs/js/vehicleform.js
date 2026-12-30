/*
 * game1 vehicle form - every way of carrying in the 3D world, BUILT from parts:
 * a wagon from its bed, sides, spoked wheels and shafts, with the town's own
 * horses in front of it; a caravan's wagons under canvas; a sled behind its
 * dogs; a train - engine, tender and wagons - on a track of rails and sleepers,
 * smoking; and an airship's long envelope, fins, gondola and turning propellers.
 *
 * What look a mode has is data/transport.json `look`; its size and paint are
 * components.json townLife.traffic.looks; the kit every look shares (wheels,
 * teams, track, smoke, the airship's seams) is components.json vehicleModel.
 * Nothing here names one vehicle, and no coordinate belongs to one: every
 * figure is a fraction of the look's own length or a size from the kit.
 *
 * The animals in a team are the game's own animals (docs/js/wildlife.js form,
 * through docs/js/bodyform.js): a horse in the shafts is the horse a town keeps
 * in its pasture (data/husbandry.json stock), and HOW MANY pull is read off the
 * table by docs/js/traffic.js teamOf - never typed on the look. A horse wears
 * (and a sled dog) its SCULPTED body, the pasture's own (Wildlife.wear): the harness is laid off
 * the built body and the sculpted one put on in its place when the file is in,
 * its collar on its own neck bone (vehicleModel.teams.horse.sculptCollar);
 * ?sculpt=off keeps the built one. A look may name a sculpted WAGON too (`hero`,
 * vehicleModel.heroes): a Blender model worn in place of the built wagon when its
 * file is in, its own wheels rolling and its pole swung up to the team.
 *
 *   VehicleForm.build(THREE, spec, { team, kit, animals, stock })
 *       -> a group facing +z. A wagon or a sled has its front at z = 0 and runs
 *          back from it; a train's engine front is at z = 0; an airship is
 *          centred on its own middle, altitudeM up. userData.vehicle holds the
 *          parts that move, and `lead`: where a person walking it stands.
 *   VehicleForm.animate(group, dt, speed)   roll the wheels, walk the team, turn the
 *          propellers, puff the smoke; speed in metres a second, 0 standing
 *   VehicleForm.track(THREE, kit, points)   rails over sleepers along a list of {x, y, z}
 *   VehicleForm.rider(THREE, person)        sit a person (docs/js/townlife.js) astride
 *
 * Looks only: nothing here is a rule, and nothing is drawn the table does not hold.
 */
(function (global) {
  'use strict';

  const D = () => global.GameData && global.GameData.raw;
  const KIT = () => D().components.vehicleModel;
  const mats = new Map();
  /** Plain painted wood, iron or canvas: flat-lit like the buildings' cut parts, shared. */
  function mat(THREE, hex, opts) {
    const key = `${hex}|${opts ? JSON.stringify(opts) : ''}`;
    if (!mats.has(key)) mats.set(key, new THREE.MeshStandardMaterial(Object.assign({ color: hex, roughness: 0.85, metalness: 0 }, opts || {})));
    return mats.get(key);
  }
  const shade = (m) => { m.castShadow = true; m.receiveShadow = true; return m; };
  const darker = (THREE, hex, k) => '#' + new THREE.Color(hex).multiplyScalar(k).getHexString();
  function box(THREE, w, h, d, hex, opts) { return shade(new THREE.Mesh(new THREE.BoxGeometry(Math.max(0.005, w), Math.max(0.005, h), Math.max(0.005, d)), mat(THREE, hex, opts))); }
  /** A cylinder lying along z (axis = 'z'), along x ('x'), or standing ('y'). */
  function cyl(THREE, r1, r2, len, hex, axis, segs, opts) {
    const m = shade(new THREE.Mesh(new THREE.CylinderGeometry(Math.max(0.003, r1), Math.max(0.003, r2), Math.max(0.005, len), segs || 14), mat(THREE, hex, opts)));
    if (axis === 'z') m.rotation.x = Math.PI / 2;
    if (axis === 'x') m.rotation.z = Math.PI / 2;
    return m;
  }
  /** A thin rod between two points. */
  function rod(THREE, a, b, r, hex) {
    const d = new THREE.Vector3().subVectors(b, a), len = Math.max(0.005, d.length());
    const m = shade(new THREE.Mesh(new THREE.CylinderGeometry(r, r, len, 6), mat(THREE, hex)));
    m.position.copy(a).addScaledVector(d, 0.5);
    m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize());
    return m;
  }
  const V = (THREE, x, y, z) => new THREE.Vector3(x, y, z);
  /** How high the top of the sleepers stands over the ground under a track; a train's wheels run on the rails above it. */
  const RAIL_BED = 0.21;

  /* ------------------------------------------------------------ wheels */

  /** A spoked wheel of radius r standing in the y-z plane, turning about x. */
  function wheel(THREE, r, kit, hex, spokes) {
    const W = kit.wheel, g = new THREE.Group(), iron = kit.iron, n = spokes || W.spokes;
    const rim = shade(new THREE.Mesh(new THREE.TorusGeometry(r - W.rimM / 2, W.rimM / 2 + 0.01, 6, 28), mat(THREE, iron, { metalness: 0.4, roughness: 0.6 })));
    rim.rotation.y = Math.PI / 2; g.add(rim);
    const felloe = shade(new THREE.Mesh(new THREE.TorusGeometry(r - W.rimM * 1.6, W.rimM * 0.8, 5, 24), mat(THREE, hex)));
    felloe.rotation.y = Math.PI / 2; g.add(felloe);
    const hub = cyl(THREE, W.hubM, W.hubM, W.widthM * 2.2, darker(THREE, hex, 0.8), 'x', 10); g.add(hub);
    for (let k = 0; k < n; k++) {
      const a = (k / n) * Math.PI * 2, sp = rod(THREE, V(THREE, 0, 0, 0), V(THREE, 0, Math.cos(a) * (r - W.rimM * 1.5), Math.sin(a) * (r - W.rimM * 1.5)), Math.max(0.012, r * 0.035), hex);
      g.add(sp);
    }
    g.userData.r = r;
    return g;
  }

  /* ------------------------------------------------------------ the team */

  /** The form of an animal that pulls: the town's own kind (husbandry stock) - a horse, or a sled's dogs. */
  function teamForm(kind, kit) {
    const T = kit.teams[kind];
    if (!T) return null;
    if (T.form) return { id: kind, form: T.form, hero: T.hero || null };
    const st = (D().husbandry.stock || []).find((x) => x.id === T.stock);
    return st ? { id: kind, form: st.form, hero: T.hero || st.hero || null } : null;   // a team may name a body of its own: a sled's dogs are huskies, not the town's dog
  }
  /**
   * One animal of a team, facing +z, its middle at the origin: a holder whose
   * child is the body. The body is the BUILT animal at first - the harness is
   * laid off its parts - and the sculpted one is put on in its place as soon as
   * the file is in (Wildlife.wear), exactly as a pasture's horse is; with
   * ?sculpt=off it stays built. userData.animal is always the body worn now.
   */
  function animal(THREE, kind, kit, seed) {
    const W = global.Wildlife, k = teamForm(kind, kit);
    if (!W || !k) return null;
    const slot = new THREE.Group(), male = seed % 2 === 0;
    const built = W.form(THREE, k, false, D().components.animalModel, male);
    slot.add(built);
    slot.userData.animal = built.userData.animal;
    slot.userData.built = built.userData.animal;
    slot.userData.team = { phase: (seed * 0.37) % 1, nod: (seed * 1.3) % 6.28, swish: (seed * 2.1) % 6.28 };
    if (k.hero && W.wear) {
      const put = (h) => {
        if (slot.userData.animal.hero) return;
        slot.remove(slot.children.find((c) => c.userData.animal)); slot.add(h);
        slot.userData.animal = h.userData.animal;
        collarOn(THREE, slot, kind, kit);
        if (slot.userData.relay) slot.userData.relay(h.userData.animal);
      };
      /* asked for with the seed as its die, so each horse in a team keeps the same coat every time it is drawn */
      const h = W.wear(THREE, k, { male, roll: ((seed * 0.37 + 0.1) % 1), onArrive: put });
      /* the file is already in: put it on once the harness has been laid off the built body (team) */
      if (h && h.userData.animal.hero) slot.userData.wearNow = () => put(h);
    }
    return slot;
  }
  /** A sculpted horse's collar: a ring on its own neck bone (components.json vehicleModel.teams[kind].sculptCollar), so it moves with the neck. */
  function collarOn(THREE, slot, kind, kit) {
    const T = kit.teams[kind], A = slot.userData.animal, c = T.sculptCollar;
    if (!A.hero || !T.collar || !c) return;
    const body = slot.children.find((x) => x.userData.animal), root = body.children[0];
    let bone = null;
    root.traverse((o) => { if (!bone && o.isBone && o.name === c.bone) bone = o; });
    if (!bone) return;
    const holder = new THREE.Object3D(); holder.scale.setScalar(1 / root.scale.x); bone.add(holder);
    const ring = shade(new THREE.Mesh(new THREE.TorusGeometry(A.Hh * c.radius, A.Hh * c.band, 6, 18), mat(THREE, T.collar)));
    ring.rotation.x = Math.PI / 2; ring.position.y = A.Hh * c.along; ring.rotation.z = c.tiltDeg ? c.tiltDeg * Math.PI / 180 : 0;
    holder.add(ring);
  }
  /** The span of a built animal along z: { front, back } (nose and tail), from its own parts. */
  function spanOf(g) {
    const A = g.userData.animal;
    return { front: A.L * 0.75, back: A.L * 0.42, Hh: A.Hh, L: A.L };
  }

  /** Lay a team of `n` animals in front of z = front, in pairs if `pair`. Returns { front, lead, list }. */
  function team(THREE, group, kind, n, pair, front, kit, harness) {
    const T = kit.teams[kind], list = [];
    if (!n || !T) return { front, lead: null, list };
    let z = front, lead = null, rows = pair ? Math.ceil(n / 2) : n, made = 0;
    for (let row = 0; row < rows; row++) {
      const inRow = pair ? Math.min(2, n - made) : 1;
      let span = null;
      for (let c = 0; c < inRow; c++) {
        const a = animal(THREE, kind, kit, made + row * 3 + c);
        if (!a) continue;
        span = span || spanOf(a);
        const x = inRow === 2 ? (c ? 1 : -1) * T.pairM / 2 : 0;
        a.position.set(x, 0, z + T.gapM + span.back);
        group.add(a); list.push(a); made++;
        if (harness && T.collar) {
          /* a collar round the foot of the neck, carried on the neck so it nods with it, and a trace down each flank to the wagon */
          const A = a.userData.animal, P = D().components.animalModel.plans[teamForm(kind, kit).form.plan];
          const nL = P.neck[0] * A.L, nT = P.neck[1] * A.Hh, along = nL * 0.14;
          const collar = shade(new THREE.Mesh(new THREE.TorusGeometry(nT * 0.62, nT * 0.17, 6, 16), mat(THREE, T.collar)));
          collar.position.z = along; A.neck.add(collar);
          const np = A.neck.position, cy = np.y + Math.sin(A.up) * along, cz = a.position.z + np.z + Math.cos(A.up) * along;
          const traces = [-1, 1].map((sx) => rod(THREE, V(THREE, x + sx * nT * 0.7, cy - nT * 0.3, cz), V(THREE, x + sx * nT * 0.85, cy - nT * 0.6, z + 0.05), 0.014, T.collar));
          for (const t of traces) group.add(t);
          /* a sculpted body is broader than the built one: its traces are laid again, round its own barrel (sculptTrace) */
          const S = T.sculptTrace, end = z + 0.05;
          if (S) a.userData.relay = (B) => {
            for (const t of traces.splice(0)) group.remove(t);
            for (const sx of [-1, 1]) {
              const way = S.way.map(([o, u, f]) => V(THREE, x + sx * o * B.Hh, u * B.Hh, a.position.z + f * B.Hh));
              way.push(V(THREE, way[way.length - 1].x, S.endUp * B.Hh, end));
              for (let k = 1; k < way.length; k++) { const t = rod(THREE, way[k - 1], way[k], S.thickM, T.collar); group.add(t); traces.push(t); }
            }
          };
        }
        if (a.userData.wearNow) { a.userData.wearNow(); delete a.userData.wearNow; }
      }
      if (!span) break;
      const rowFront = z + T.gapM + span.back + span.front;
      if (!lead) lead = { x: (inRow === 2 ? T.pairM / 2 : 0) + span.Hh * 0.5, z: z + T.gapM + span.back + span.L * 0.45 };
      else lead.z = z + T.gapM + span.back + span.L * 0.45;
      z = rowFront;
    }
    return { front: z, lead, list };
  }

  /* ------------------------------------------------------------ a wagon */

  /** One wagon, its front at z = 0, running back to z = -L; returns { g, wheels }. */
  function wagonBody(THREE, spec, kit) {
    const K = kit.wagon, W = kit.wheel, g = new THREE.Group(), L = spec.lengthM, B = L * K.widthOfLength, wood = spec.colour, dark = darker(THREE, wood, 0.65);
    const four = (spec.wheels || 2) === 4, rF = four ? W.frontM : W.cartM, rR = four ? W.rearM : W.cartM;
    const bedY = Math.max(rF, rR) + K.bedAboveAxleM, wheels = [];
    /* the bed: planks along its length, on two runners */
    const planks = Math.max(3, Math.round(B / 0.16));
    for (let k = 0; k < planks; k++) { const p = box(THREE, B / planks - 0.008, 0.05, L, k % 2 ? wood : darker(THREE, wood, 0.92)); p.position.set(-B / 2 + (k + 0.5) * (B / planks), bedY, -L / 2); g.add(p); }
    for (const sx of [-1, 1]) { const r = box(THREE, 0.08, 0.1, L * 1.02, dark); r.position.set(sx * B * 0.32, bedY - 0.08, -L / 2); g.add(r); }
    /* the sides: two boards and a rail each side, the ends boarded, standing a little out */
    for (const sx of [-1, 1]) {
      for (let b = 0; b < 2; b++) { const s = box(THREE, 0.035, K.sideM / 2 - 0.01, L, b ? wood : darker(THREE, wood, 0.9)); s.position.set(sx * (B / 2 + 0.02 * b), bedY + 0.03 + K.sideM * (0.25 + 0.5 * b), -L / 2); s.rotation.z = sx * 0.06; g.add(s); }
      const rail = box(THREE, 0.05, 0.05, L * 1.02, dark); rail.position.set(sx * (B / 2 + 0.04), bedY + K.sideM + 0.03, -L / 2); g.add(rail);
      for (let k = 0; k <= 3; k++) { const st = box(THREE, 0.05, K.sideM + 0.06, 0.05, dark); st.position.set(sx * (B / 2 + 0.03), bedY + K.sideM / 2, -0.04 - k * (L - 0.08) / 3); g.add(st); }
    }
    for (const ez of [-0.02, -L + 0.02]) { const e = box(THREE, B, K.sideM, 0.035, wood); e.position.set(0, bedY + K.sideM / 2 + 0.02, ez); g.add(e); }
    /* the load: crates and sacks, under the tilt if it has one */
    const crate = (w, h, d, x, z) => { const c = box(THREE, w, h, d, spec.load); c.position.set(x, bedY + 0.03 + h / 2, z); g.add(c); const band = box(THREE, w + 0.01, 0.03, 0.03, dark); band.position.set(x, bedY + 0.03 + h * 0.7, z); g.add(band); };
    crate(B * 0.42, 0.34, L * 0.26, -B * 0.22, -L * 0.3); crate(B * 0.4, 0.28, L * 0.22, B * 0.22, -L * 0.62);
    const BF = global.BodyForm;
    for (const [x, z] of [[B * 0.22, -L * 0.3], [-B * 0.2, -L * 0.66], [-B * 0.05, -L * 0.82]]) {
      const s = BF ? BF.blob(THREE, B * 0.32, 0.26, L * 0.18, darker(THREE, spec.load, 0.9), 'cloth') : box(THREE, B * 0.3, 0.24, L * 0.18, spec.load);
      s.position.set(x, bedY + 0.16, z); g.add(s);
    }
    /* a canvas tilt on bows */
    if (spec.tilt) {
      const rise = B * K.tiltRiseOfWidth, cy = bedY + K.sideM;
      for (let k = 0; k < K.bows; k++) {
        const bow = shade(new THREE.Mesh(new THREE.TorusGeometry(B / 2 + 0.03, 0.022, 5, 16, Math.PI), mat(THREE, dark)));
        bow.position.set(0, cy, -0.12 - k * (L - 0.24) / (K.bows - 1)); bow.scale.set(1, rise / (B / 2), 1); g.add(bow);
      }
      const cover = new THREE.Mesh(new THREE.CylinderGeometry(B / 2 + 0.05, B / 2 + 0.05, L - 0.1, 18, 1, true, -Math.PI / 2, Math.PI), BF ? BF.mat(THREE, spec.tilt, 'cloth') : mat(THREE, spec.tilt));
      cover.material.side = THREE.DoubleSide; shade(cover);
      cover.rotation.x = -Math.PI / 2; cover.scale.set(1, 1, rise / (B / 2 + 0.05)); cover.position.set(0, cy, -L / 2); g.add(cover);
    }
    /* the axles and the wheels */
    const axle = (z, r) => {
      const a = cyl(THREE, 0.04, 0.04, B + 0.3, kit.iron, 'x', 6); a.position.set(0, r, z); g.add(a);
      for (const sx of [-1, 1]) { const w = wheel(THREE, r, kit, wood); w.position.set(sx * (B / 2 + W.widthM + 0.05), r, z); g.add(w); wheels.push(w); }
    };
    if (four) { axle(-L * 0.2, rF); axle(-L * 0.8, rR); } else axle(-L * 0.55, rR);
    return { g, wheels, bedY, B };
  }

  /** A wagon or a string of them, with what pulls them in front. */
  function wagon(THREE, spec, kit, opts) {
    const K = kit.wagon, out = new THREE.Group(), n = Math.max(1, spec.count || 1), wheels = [], animals = [];
    /* a look that names a sculpted wagon is spaced by that wagon's own length, built or sculpted, so nothing moves when the file comes */
    const H = heroOf(spec, kit), L = H ? H.spec.lengthM : spec.lengthM;
    let horses = opts.team || 0, z = 0, lead = null;
    const paired = spec.hitch === 'pole';
    /* lay them front to back: each wagon its team before it, the rest towed */
    const units = [];
    for (let k = 0; k < n; k++) {
      const pull = paired ? Math.min(2, horses) : Math.min(1, horses);
      horses -= pull;
      units.push(pull);
    }
    const parts = units.map(() => wagonBody(THREE, spec, kit));
    /* what each wagon has out in front of it that a sculpted wagon brings its own of: the pole or shafts and the driver's bench */
    const fronts = units.map(() => ({ pole: null, shafts: [], bench: null, target: null }));
    /* work the length out front-first so z = 0 is the front of the rig */
    let at = 0;
    units.forEach((pull, k) => {
      /* a pair goes either side of a pole; a horse on its own goes between shafts */
      const w = parts[k], T = kit.teams[spec.team], pole = pull >= 2 && spec.hitch === 'pole';
      let front = at;
      const hitchM = pull ? (pole ? K.poleM : K.shaftM) : k === 0 ? K.shaftM * 0.6 : K.towM;
      const tm = new THREE.Group(); out.add(tm);
      if (pull) {
        const tr = team(THREE, tm, spec.team, pull, pole, 0, kit, true);
        animals.push(...tr.list);
        /* the team stands from 0 forward; shift it so its front is at `at` */
        tm.position.z = at - tr.front;
        if (!lead && tr.lead) lead = { x: tr.lead.x, z: tr.lead.z + tm.position.z };
        front = at - tr.front;
      }
      const wz = front - (pull ? T.gapM * 0.6 : hitchM);
      w.g.position.z = wz; out.add(w.g); wheels.push(...w.wheels);
      /* shafts to a single horse's sides, a pole between a pair, a tow bar to the wagon in front - or, with nothing to pull, shafts for a person */
      const y0 = w.bedY - 0.05;
      const shoulder = pull ? Math.min(...animals.slice(-pull).map((a) => tm.position.z + a.position.z + a.userData.animal.L * 0.18)) : front;
      const F = fronts[k];
      if (pull && !pole) for (const sx of [-1, 1]) out.add(rod(THREE, V(THREE, sx * w.B * 0.35, y0, wz), V(THREE, sx * 0.36, y0 + 0.3, shoulder), 0.03, kit.darkWood));
      else if (pull) { F.pole = rod(THREE, V(THREE, 0, y0, wz), V(THREE, 0, y0 + 0.25, front + 1.2), 0.045, kit.darkWood); out.add(F.pole); F.target = { y: y0 + 0.25, z: front + 1.2 - wz }; }
      else if (k > 0) out.add(rod(THREE, V(THREE, 0, y0 - 0.1, wz), V(THREE, 0, y0 - 0.1, at), 0.04, kit.iron));
      else for (const sx of [-1, 1]) out.add(rod(THREE, V(THREE, sx * w.B * 0.32, y0, wz), V(THREE, sx * 0.3, 0.95, at), 0.03, kit.darkWood));
      /* a driver's bench across the front of a wagon a team pulls */
      if (pull && (spec.wheels || 2) === 4) { const b = box(THREE, w.B * 0.9, 0.06, K.benchM * 0.6, kit.darkWood); b.position.set(0, w.bedY + K.sideM + 0.12, wz - 0.18); out.add(b); F.bench = b; }
      at = wz - L;
    });
    /* nothing pulls: whoever walks it stands at the front, between the shafts */
    if (!lead) lead = { x: 0, z: 0.15 };
    /* shift so the front of the rig is z = 0 */
    const front = Math.max(0, ...animals.map((a) => a.parent.position.z + a.position.z + spanOf(a).front));
    if (front) for (const c of out.children) c.position.z -= front;
    if (lead) lead.z -= front;
    out.userData.vehicle = { kind: 'wagon', wheels, team: animals, lead, props: [], smoke: null, length: -at + front };
    if (H) parts.forEach((w, k) => wearWagon(THREE, out, w, fronts[k], H));
    return out;
  }

  /* ------------------------------------------------------------ a sculpted wagon */

  /*
   * A look may name a SCULPTED model (`hero` on townLife.traffic.looks, fitted by
   * vehicleModel.heroes): a binary glTF made in Blender (docs/world/models/vehicles/<id>.glb,
   * tools/blender/vehicles/README.md) with its own baked look. The built wagon is
   * drawn first and the sculpted one is put in its place when the file is in, the way
   * an animal's body is; ?sculpt=off keeps the built one. The model's named pieces do
   * the moving: wheel_FL/FR/RL/RR roll (each carries its radius `r`), and the pole on
   * the front axle is swung up to the team, or left off when the wagon is towed or in
   * shafts. Its front (the footboard) stands where the built wagon's front was.
   */
  const sculptAsked = (() => { try { return new URLSearchParams(global.location ? global.location.search : '').get('sculpt'); } catch (e) { return null; } })();
  const ST = () => (global.Steam && global.Steam.on() ? global.Steam : null);
  const vheroes = new Map();   // model id -> { ready, failed, root, wait }
  /** A model that comes with a way of playing (`with`: a key of components.json world) is worn when that is on: its `live`, or ?<key>=on or off on one screen. */
  function allowed(m) {
    if (!m.with) return true;
    if (m.with === 'fish' && global.Fishing && global.Fishing.easy) return true; // easy mode takes the boat out (docs/js/easy.js)
    const W = D().components.world[m.with] || {}; let q = null;
    try { q = new URLSearchParams(global.location ? global.location.search : '').get(m.with); } catch (e) { /* no page */ }
    return q === 'on' || (q !== 'off' && !!W.live);
  }
  function heroOf(spec, kit) {
    const Hs = kit.heroes, m = spec.hero && Hs && Hs.models && Hs.models[spec.hero];
    if (!m || !allowed(m)) return null;
    return { id: spec.hero, spec: m, base: Hs.base || 'models/vehicles/' };
  }
  function loadVehicle(THREE, h, cb) {
    if (sculptAsked === 'off' || sculptAsked === 'built' || !THREE.GLTFLoader || typeof document === 'undefined') return;
    let slot = vheroes.get(h.id);
    if (!slot) {
      slot = { ready: false, wait: [] };
      vheroes.set(h.id, slot);
      new THREE.GLTFLoader().load(h.base + h.id + '.glb', (gltf) => {
        gltf.scene.traverse((o) => { if (o.isMesh) o.castShadow = o.receiveShadow = true; });
        Object.assign(slot, { root: gltf.scene, ready: true });
        const w = slot.wait; slot.wait = []; for (const f of w) f();
      }, undefined, () => { slot.failed = true; slot.wait = []; });
    }
    if (slot.failed) return;
    if (slot.ready) cb(slot.root); else slot.wait.push(() => cb(slot.root));
  }
  function wearWagon(THREE, out, w, F, h) {
    loadVehicle(THREE, h, (root) => {
      const v = out.userData.vehicle;
      if (!v || w.g.userData.sculpted) return;
      const m = root.clone(true);
      m.position.z = -h.spec.frontM;
      /* the built wagon goes, and what it had out in front that the model brings its own of */
      for (const c of w.g.children) c.visible = false;
      if (F.bench) F.bench.visible = false;
      const pole = m.getObjectByName('pole');
      if (pole) {
        if (F.pole && F.target) {
          /* swing the pole about its root, on the front axle, to where the built pole met the team */
          F.pole.visible = false;
          m.updateMatrixWorld(true);
          const root0 = new THREE.Vector3().setFromMatrixPosition(pole.matrixWorld);
          pole.geometry.computeBoundingBox();
          const bb = pole.geometry.boundingBox, rest = Math.atan2(bb.min.y, bb.max.z);
          const want = Math.atan2(F.target.y - root0.y, F.target.z - root0.z);
          pole.rotation.x = rest - want;
        } else pole.visible = false;
      }
      w.g.add(m);
      w.g.userData.sculpted = true;
      /* the model's wheels roll in place of the built ones */
      v.wheels = v.wheels.filter((x) => !w.wheels.includes(x));
      for (const id of ['wheel_FL', 'wheel_FR', 'wheel_RL', 'wheel_RR']) {
        const wh = m.getObjectByName(id);
        if (wh && wh.userData.r) v.wheels.push(wh);
      }
    });
  }

  /* ------------------------------------------------------------ a sled and its dogs */

  function sled(THREE, spec, kit, opts) {
    const S = kit.sled, out = new THREE.Group(), L = spec.lengthM, wood = spec.colour, dark = darker(THREE, wood, 0.6), BF = global.BodyForm;
    const tm = new THREE.Group(); out.add(tm);
    const n = opts.team || 0, tr = team(THREE, tm, spec.team || 'dog', n, true, 0, kit, false), T = kit.teams[spec.team || 'dog'] || { lineM: 0.8 };
    tm.position.z = -tr.front;
    const back = -tr.front - (tr.list.length ? T.lineM : 0.3);
    const body = new THREE.Group(); body.position.z = back; out.add(body);
    /* two runners curling up at the front */
    for (const sx of [-1, 1]) {
      const pts = [V(THREE, sx * S.widthM / 2, 0.04, -L - 0.25), V(THREE, sx * S.widthM / 2, 0.04, -L * 0.5), V(THREE, sx * S.widthM / 2, 0.05, -0.15), V(THREE, sx * S.widthM / 2, S.runnerCurlM * 0.6, 0.12), V(THREE, sx * S.widthM / 2, S.runnerCurlM, 0.02)];
      body.add(BF ? BF.tube(THREE, pts, 0.03, 0.022, dark, null) : rod(THREE, pts[0], pts[2], 0.03, dark));
      for (let k = 0; k < 4; k++) body.add(rod(THREE, V(THREE, sx * S.widthM / 2, 0.05, -0.2 - k * (L - 0.3) / 3), V(THREE, sx * S.widthM / 2, 0.24, -0.2 - k * (L - 0.3) / 3), 0.02, dark));
    }
    for (let k = 0; k < 7; k++) { const sl = box(THREE, S.widthM + 0.06, 0.03, L / 8, k % 2 ? wood : darker(THREE, wood, 0.9)); sl.position.set(0, 0.26, -0.15 - (k + 0.5) * (L - 0.3) / 7); body.add(sl); }
    const load = BF ? BF.blob(THREE, S.widthM * 0.85, 0.42, L * 0.6, spec.load, 'cloth') : box(THREE, S.widthM * 0.8, 0.4, L * 0.6, spec.load);
    load.position.set(0, 0.5, -L * 0.45); body.add(load);
    for (let k = 0; k < 3; k++) { const lash = shade(new THREE.Mesh(new THREE.TorusGeometry(S.widthM * 0.45, 0.012, 4, 14, Math.PI), mat(THREE, kit.rope))); lash.position.set(0, 0.3, -L * (0.25 + k * 0.2)); lash.scale.set(1, 0.95, 1); body.add(lash); }
    /* the handlebar at the back, where the driver stands on the runners */
    for (const sx of [-1, 1]) body.add(rod(THREE, V(THREE, sx * S.widthM / 2, 0.26, -L + 0.05), V(THREE, sx * S.widthM / 2, S.handleM, -L - 0.1), 0.02, dark));
    body.add(rod(THREE, V(THREE, -S.widthM / 2, S.handleM, -L - 0.1), V(THREE, S.widthM / 2, S.handleM, -L - 0.1), 0.02, dark));
    /* the gangline from the sled to the lead pair */
    if (tr.list.length) out.add(rod(THREE, V(THREE, 0, 0.3, back), V(THREE, 0, 0.3, -0.2), 0.008, kit.rope));
    out.userData.vehicle = { kind: 'sled', wheels: [], team: tr.list, lead: { x: 0, z: back - L - 0.35 }, props: [], smoke: null, glows: [], lamps: [], length: -back + L };
    const H = heroOf(spec, kit);
    if (H && global.Runabouts) global.Runabouts.sled(THREE, out, H, opts);
    return out;
  }

  /* ------------------------------------------------------------ a train */

  function smokePool(THREE, kit, at) {
    const S = kit.train.smoke, g = new THREE.Group(), puffs = [];
    for (let k = 0; k < S.most; k++) {
      const m = new THREE.Mesh(new THREE.SphereGeometry(0.35, 8, 6), new THREE.MeshLambertMaterial({ color: S.colour, transparent: true, opacity: 0, depthWrite: false }));
      m.visible = false; g.add(m); puffs.push({ m, age: Infinity });
    }
    return { g, puffs, at, t: 0, spec: S };
  }

  function train(THREE, spec, kit, opts) {
    /* a look that names a sculpted engine (the card its town drew) is spaced by that model's own length - engine and tender as one -
       so the built engine is drawn short enough to leave the wagons where the model will put them, and nothing moves when the file comes */
    const T = kit.train, H = heroOf(spec, kit), out = new THREE.Group(), black = spec.colour, trim = spec.trim, brass = spec.brass;
    const L = H ? (H.spec.lengthM - T.gapM) / (1 + T.tenderOfLength) : spec.lengthM;
    const wheels = [], rods = [], gauge = T.gaugeM, halfG = gauge / 2;
    const railTop = RAIL_BED + T.railM;
    /* ---- the engine */
    const eng = new THREE.Group(); out.add(eng);
    const frameY = railTop + T.smallM + 0.1, bR = T.boilerM, bY = frameY + 0.25 + bR, bL = L * 0.62;
    const frame = box(THREE, gauge + 0.1, 0.22, L * 0.96, darker(THREE, black, 1.3)); frame.position.set(0, frameY + 0.05, -L * 0.48); eng.add(frame);
    const beam = box(THREE, gauge + 0.9, 0.32, 0.12, trim); beam.position.set(0, frameY + 0.05, -0.02); eng.add(beam);
    for (const sx of [-1, 1]) { const buf = cyl(THREE, 0.09, 0.11, 0.28, black, 'z', 10); buf.position.set(sx * (gauge / 2 + 0.25), frameY + 0.05, 0.12); eng.add(buf); const head = cyl(THREE, 0.16, 0.16, 0.04, darker(THREE, black, 1.6), 'z', 12); head.position.set(sx * (gauge / 2 + 0.25), frameY + 0.05, 0.27); eng.add(head); }
    /* a cow-catcher under the beam */
    for (let k = -3; k <= 3; k++) eng.add(rod(THREE, V(THREE, k * 0.2, frameY - 0.1, 0.02), V(THREE, k * 0.12, railTop + 0.06, 0.45), 0.02, trim));
    /* boiler, its bands, the smokebox before it, the chimney, the dome and a whistle */
    const boiler = cyl(THREE, bR, bR, bL, black, 'z', 20, { metalness: 0.3, roughness: 0.55 }); boiler.position.set(0, bY, -0.45 - bL / 2); eng.add(boiler);
    for (let k = 1; k < 4; k++) { const band = cyl(THREE, bR + 0.012, bR + 0.012, 0.05, brass, 'z', 20, { metalness: 0.7, roughness: 0.35 }); band.position.set(0, bY, -0.45 - (k * bL) / 4); eng.add(band); }
    const sbox = cyl(THREE, bR * 1.04, bR * 1.04, 0.5, darker(THREE, black, 0.8), 'z', 20); sbox.position.set(0, bY, -0.2); eng.add(sbox);
    const door = cyl(THREE, bR * 0.8, bR * 0.85, 0.06, darker(THREE, black, 1.4), 'z', 20); door.position.set(0, bY, 0.06); eng.add(door);
    const lamp = cyl(THREE, 0.09, 0.09, 0.14, brass, 'z', 10, { emissive: '#5A4410' }); lamp.position.set(0, bY + bR + 0.05, 0.02); eng.add(lamp);
    const chimneyY = bY + bR * 0.85;
    const chim = cyl(THREE, 0.15, 0.12, 0.55, black, 'y', 12); chim.position.set(0, chimneyY + 0.25, -0.22); eng.add(chim);
    const lip = cyl(THREE, 0.22, 0.15, 0.14, black, 'y', 12); lip.position.set(0, chimneyY + 0.56, -0.22); eng.add(lip);
    const domeB = cyl(THREE, 0.24, 0.27, 0.32, brass, 'y', 14, { metalness: 0.7, roughness: 0.35 }); domeB.position.set(0, bY + bR + 0.05, -0.45 - bL * 0.5); eng.add(domeB);
    const domeT = shade(new THREE.Mesh(new THREE.SphereGeometry(0.24, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), mat(THREE, brass, { metalness: 0.7, roughness: 0.35 }))); domeT.position.set(0, bY + bR + 0.21, -0.45 - bL * 0.5); eng.add(domeT);
    const whistle = cyl(THREE, 0.035, 0.035, 0.3, brass, 'y', 8, { metalness: 0.7 }); whistle.position.set(0, bY + bR + 0.2, -0.45 - bL * 0.92); eng.add(whistle);
    /* running boards and the cylinders */
    for (const sx of [-1, 1]) {
      const rb = box(THREE, 0.32, 0.04, bL + 0.4, black); rb.position.set(sx * (bR + 0.2), frameY + 0.32, -0.45 - bL / 2); eng.add(rb);
      const c = cyl(THREE, 0.2, 0.2, 0.7, darker(THREE, black, 1.2), 'z', 12); c.position.set(sx * (gauge / 2 + 0.22), frameY + 0.12, -0.55); eng.add(c);
    }
    /* the cab */
    const cabL = L - 0.45 - bL, cabZ = -0.45 - bL - cabL / 2, cabH = 1.4, cabW = gauge + 0.75;
    for (const sx of [-1, 1]) {
      const side = box(THREE, 0.05, cabH, cabL, black); side.position.set(sx * cabW / 2, frameY + 0.3 + cabH / 2, cabZ); eng.add(side);
      const win = box(THREE, 0.06, 0.42, cabL * 0.45, '#1A1A1E', { metalness: 0.5, roughness: 0.2 }); win.position.set(sx * (cabW / 2 + 0.005), frameY + 0.3 + cabH * 0.68, cabZ + cabL * 0.12); eng.add(win);
      const line = box(THREE, 0.06, 0.05, cabL, trim); line.position.set(sx * (cabW / 2 + 0.006), frameY + 0.3 + cabH * 0.32, cabZ); eng.add(line);
    }
    const front = box(THREE, cabW, cabH, 0.05, black); front.position.set(0, frameY + 0.3 + cabH / 2, cabZ + cabL / 2); eng.add(front);
    const roof = box(THREE, cabW + 0.2, 0.08, cabL + 0.3, darker(THREE, black, 1.25)); roof.position.set(0, frameY + 0.3 + cabH + 0.04, cabZ); eng.add(roof);
    const ridge = box(THREE, cabW * 0.6, 0.08, cabL + 0.3, darker(THREE, black, 1.25)); ridge.position.set(0, frameY + 0.3 + cabH + 0.11, cabZ); eng.add(ridge);
    /* wheels: a small pair under the smokebox, the driving wheels coupled under the boiler, a pair under the cab */
    const axleAt = (z, r, coupled, spokes) => {
      for (const sx of [-1, 1]) {
        const w = wheel(THREE, r, kit, darker(THREE, black, 1.15), spokes || 12); w.position.set(sx * halfG, railTop + r, z); eng.add(w); wheels.push(w);
        if (coupled) { const cw = box(THREE, 0.08, r * 0.55, r * 0.4, darker(THREE, black, 1.1)); cw.position.set(sx * 0.02, -r * 0.45, 0); w.add(cw); }
      }
    };
    axleAt(-0.45, T.pilotM, false, 8);
    const dZ = [], dGap = T.driveM * 2.15;
    for (let k = 0; k < T.driving; k++) { const z = -1.15 - T.driveM - k * dGap; dZ.push(z); axleAt(z, T.driveM, true); }
    axleAt(cabZ, T.smallM, false, 8);
    /* coupling rods: one bar each side through the crank pins, kept level as the wheels turn */
    for (const sx of [-1, 1]) {
      const len = dZ[0] - dZ[dZ.length - 1];
      const bar = box(THREE, 0.05, 0.08, len + 0.2, '#9C968E', { metalness: 0.7, roughness: 0.35 });
      bar.position.set(sx * (halfG + 0.1), railTop + T.driveM, (dZ[0] + dZ[dZ.length - 1]) / 2); eng.add(bar);
      rods.push({ m: bar, y: railTop + T.driveM, z: (dZ[0] + dZ[dZ.length - 1]) / 2, r: T.driveM * 0.45, phase: sx > 0 ? 0 : Math.PI / 2 });
    }
    const mouth = V(THREE, 0, chimneyY + 0.65, -0.22), smoke = ST() ? null : smokePool(THREE, kit, mouth);
    const steam = ST() ? { pl: ST().plume(THREE, T.steam), at: { smoke: mouth } } : null;
    out.add(smoke ? smoke.g : steam.pl.mesh);
    /* ---- the tender: coal heaped in a tank on two pairs of wheels */
    let z = -L - T.gapM;
    const car = (len, h, hex, what, gap) => {
      const g = new THREE.Group(), first = wheels.length; g.position.z = z; out.add(g);
      const deck = box(THREE, gauge + 0.6, 0.12, len, darker(THREE, black, 1.3)); deck.position.set(0, frameY + 0.05, -len / 2); g.add(deck);
      const body = box(THREE, gauge + 0.6, h, len - 0.1, hex); body.position.set(0, frameY + 0.12 + h / 2, -len / 2); g.add(body);
      const lip2 = box(THREE, gauge + 0.66, 0.05, len - 0.05, darker(THREE, hex, 0.7)); lip2.position.set(0, frameY + 0.12 + h, -len / 2); g.add(lip2);
      if (what === 'coal') { const heap = global.BodyForm ? global.BodyForm.blob(THREE, gauge + 0.3, 0.5, len * 0.8, '#1C1A18', null) : box(THREE, gauge + 0.3, 0.3, len * 0.8, '#1C1A18'); heap.position.set(0, frameY + 0.12 + h, -len / 2); g.add(heap); }
      else if (what === 'load') { for (let k = 0; k < 3; k++) { const c = box(THREE, gauge * 0.8, 0.45, len * 0.25, spec.load); c.position.set(0, frameY + 0.12 + h + 0.2, -len * (0.2 + k * 0.3)); g.add(c); } }
      for (const wz of [-len * 0.2, -len * 0.8]) for (const sx of [-1, 1]) { const w = wheel(THREE, T.smallM, kit, darker(THREE, black, 1.15), 8); w.position.set(sx * halfG, railTop + T.smallM, wz); g.add(w); wheels.push(w); }
      for (const sx of [-1, 1]) { const b = cyl(THREE, 0.08, 0.1, 0.25, black, 'z', 8); b.position.set(sx * (gauge / 2 + 0.25), frameY + 0.05, 0.1); g.add(b); }
      z -= len + (gap === undefined ? T.gapM : gap);
      return { g, wheels: wheels.slice(first) };
    };
    const v = out.userData.vehicle = { kind: 'train', wheels, rods, team: [], lead: null, props: [], smoke, steam, length: 0, glows: [], lamps: [] };
    const engineWheels = wheels.slice(), tender = car(L * T.tenderOfLength, 0.8, black, 'coal');
    /* ---- what it pulls: the engine's own train (vehicleModel.heroes `cars`), each as long as its model with the buffers touching; or, with no engine named, plain wagons */
    const cars = H && H.spec.cars ? H.spec.cars.map((id) => heroOf({ hero: id }, kit)).filter(Boolean) : null;
    if (cars) {
      z = -H.spec.lengthM;
      cars.forEach((c, k) => {
        const at = z;
        z -= T.gapM / 2;
        const what = c.spec.loads ? 'load' : null, b = car(c.spec.lengthM - T.gapM, what ? 0.5 : 1.3, spec.wagon, what, T.gapM / 2);
        wearCar(THREE, out, b, c, { z: at, last: k === cars.length - 1, load: opts.load });
      });
    } else for (let k = 0; k < (spec.count || 0); k++) car(spec.lengthM * T.wagonOfLength, k % 2 ? 0.5 : 1.3, spec.wagon, k % 2 ? 'load' : null);
    v.length = -z;
    if (H) wearTrain(THREE, out, { eng, tender: tender.g, wheels: engineWheels.concat(tender.wheels), smoke, T }, H);
    return out;
  }

  /** The model's own turning wheels in place of the built ones (each carries its radius `r`). */
  function rollOn(v, built, m) {
    v.wheels = v.wheels.filter((x) => !built.includes(x));
    m.traverse((o) => { if (/^wheel_/.test(o.name) && o.userData.r) v.wheels.push(o); });
  }

  /** The pieces of a model that glow after dark (`glows`, a colour a piece or a material) and the lamps at its named points (`lamps`), lit by light(). */
  function lights(THREE, v, root, m, h) {
    for (const [id, colour] of Object.entries(h.spec.glows || {})) m.traverse((o) => {
      if (!o.isMesh || !o.material.emissive || !(o.name === id || (o.parent && o.parent.name === id) || o.material.name === id)) return;
      const made = root.userData.glows = root.userData.glows || {};     // one material a piece, however many of this model are on view
      if (!made[id]) { made[id] = o.material.clone(); made[id].emissive = new THREE.Color(colour); made[id].emissiveMap = made[id].map; made[id].emissiveIntensity = 0; }
      o.material = made[id]; v.glows.push(made[id]);
    });
    if (!global.Trackside) return;
    for (const [id, l] of Object.entries(h.spec.lamps || {})) { const e = m.getObjectByName(id); if (e) { const s = global.Trackside.glow(THREE, l); e.add(s); v.lamps.push(s); } }
  }

  /** Which pile lies in an open truck: the one (`loads`, piece -> its goods, `*` the rest) most of what the trader carries belongs to; none for an empty one, and the first where nobody says. */
  function pileOf(loads, load) {
    const ids = Object.keys(loads), rest = ids.find((id) => loads[id].includes('*')), sum = {};
    if (!load) return ids[0];
    for (const [good, q] of Object.entries(load)) { const id = ids.find((x) => loads[x].includes(good)) || rest; if (id) sum[id] = (sum[id] || 0) + (Number(q) || 0); }
    return ids.reduce((a, id) => ((sum[id] || 0) > (a ? sum[a] : 0) ? id : a), null);
  }

  /**
   * A sculpted carriage or wagon behind a sculpted engine, worn in place of its built box once its file is in. Its wheels roll;
   * a `lastOnly` piece (the tail lamps) shows only on the last of the train, and a truck shows the pile that suits its load.
   */
  function wearCar(THREE, out, b, h, o) {
    loadVehicle(THREE, h, (root) => {
      const v = out.userData.vehicle, m = root.clone(true);
      m.position.set(0, RAIL_BED + KIT().train.railM, o.z - h.spec.frontM);
      m.traverse((n) => {
        if ((h.spec.lastOnly || []).includes(n.name) && !o.last) n.visible = false;
        if (h.spec.loads && h.spec.loads[n.name]) n.visible = n.name === pileOf(h.spec.loads, o.load);
      });
      b.g.visible = false;
      out.add(m);
      rollOn(v, b.wheels, m);
      lights(THREE, v, root, m, h);
      v.worn = (v.worn || []).concat(h.id);
    });
  }

  /**
   * A sculpted engine and tender (vehicleModel.heroes, docs/world/models/vehicles/<id>.glb, one model for both) worn in place of
   * the built ones once the file is in; what it pulls is its own `cars` (wearCar). Its wheels (wheel_F1_L, wheel_D1_R, wheel_T1_L ... each with
   * its radius `r`) roll in place of the built ones, its rods and pistons run with them where
   * the model has them apart (motionOf) and are part of its body where it has not, and the smoke leaves the chimney's mouth
   * (its `smoke` empty). ?sculpt=off keeps the built engine.
   */
  function wearTrain(THREE, out, b, h) {
    loadVehicle(THREE, h, (root) => {
      const v = out.userData.vehicle;
      if (!v || out.userData.sculpted) return;
      const m = root.clone(true);
      m.position.set(0, RAIL_BED + b.T.railM, -h.spec.frontM);
      b.eng.visible = false; b.tender.visible = false;
      out.add(m);
      out.userData.sculpted = true;
      v.rods = [];
      rollOn(v, b.wheels, m);
      lights(THREE, v, root, m, h);
      v.worn = (v.worn || []).concat(h.id);
      v.engine = m; v.motion = motionOf(m);
      if (global.Crews) global.Crews.board(THREE, v, m, h);
      const at = v.steam ? v.steam.at : { smoke: b.smoke.at };
      out.updateMatrixWorld(true);
      const point = (id) => { const e = m.getObjectByName(id); return e ? out.worldToLocal(e.getWorldPosition(new THREE.Vector3())) : null; };
      const mouth = point('smoke');
      if (mouth) at.smoke.copy(mouth);
      if (v.steam) Object.assign(at, { left: point('steam_L'), right: point('steam_R'), whistle: point('whistle') });
      if (v.onWorn) v.onWorn(m, root);
    });
  }

  /**
   * An engine's moving parts, where its model has them apart: `rod_side_*` couples the driving wheels, `rod_main_*` runs from its
   * `wheel`'s crank pin to the crosshead `len` metres ahead, `piston_*` is the crosshead and its rod. A wheel says where its pin is:
   * `crank` metres from the hub, `crank_at` round from the back at rest.
   */
  function motionOf(m) {
    const list = [];
    m.traverse((o) => {
      const k = /^(rod_side|rod_main|piston)_([LR])$/.exec(o.name);
      if (k) list.push({ o, kind: k[1], side: k[2], x: o.position.x, y: o.position.y, z: o.position.z });
    });
    for (const p of list) {
      const main = p.kind === 'piston' ? list.find((q) => q.kind === 'rod_main' && q.side === p.side) : p;
      p.main = main; p.w = main && m.getObjectByName(main.o.userData.wheel); p.len = main && main.o.userData.len;
    }
    for (const p of list) if (p.kind === 'rod_main') { const q = list.find((x) => x.kind === 'piston' && x.side === p.side); p.head = q ? q.y : p.y; }
    for (const p of list) if (p.kind === 'piston' && p.main) p.head = p.main.head;
    return list.filter((p) => p.w && p.w.userData.crank);
  }
  /** Put the rods and pistons where the wheels have come to: the pin goes round, the crosshead only to and fro. */
  function runMotion(list) {
    for (const p of list) {
      const u = p.w.userData, a = p.w.rotation.x, y0 = u.crank * Math.sin(u.crank_at), z0 = -u.crank * Math.cos(u.crank_at);
      const y = y0 * Math.cos(a) - z0 * Math.sin(a), z = y0 * Math.sin(a) + z0 * Math.cos(a);
      if (p.kind === 'rod_side') { p.o.position.y = p.y + y - y0; p.o.position.z = p.z + z - z0; continue; }
      const py = p.w.position.y + y, pz = p.w.position.z + z, dy = p.head - py, dz = Math.sqrt(Math.max(0, p.len * p.len - dy * dy));
      if (p.kind === 'rod_main') { p.o.position.y = py; p.o.position.z = pz; p.o.rotation.x = -Math.atan2(dy, dz); } else p.o.position.z = pz + dz;
    }
  }

  /** Rails over sleepers on ballast, along `points` ({x, y, z}, the ground under the track's middle). `stones` is the material the ballast wears, for a line seen close to. */
  function track(THREE, kit, points, stones) {
    const T = kit.train, g = new THREE.Group(), half = T.gaugeM / 2, beds = [], rails = [], sleepers = [], one = new THREE.Vector3(1, 1, 1);
    const at = (x, y, z, q, sx, sy, sz) => new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), q, one.clone().set(sx, sy, sz));
    let carry = 0;
    for (let i = 0; i < points.length - 1; i++) {
      const a = points[i], b = points[i + 1], dx = b.x - a.x, dy = b.y - a.y, dz = b.z - a.z, len = Math.hypot(dx, dy, dz);
      if (len < 1e-3) continue;
      const mid = new THREE.Vector3((a.x + b.x) / 2, (a.y + b.y) / 2, (a.z + b.z) / 2), th = Math.atan2(dx, dz);
      const q = new THREE.Quaternion().setFromEuler(new THREE.Euler(-Math.atan2(dy, Math.hypot(dx, dz)), th, 0, 'YXZ'));
      beds.push(at(mid.x, mid.y + 0.02, mid.z, q, T.sleeperM[0] + 0.8, 0.14, len + 0.05));
      for (const sx of [-1, 1]) rails.push(at(mid.x + sx * half * Math.cos(th), mid.y + RAIL_BED + T.railM / 2, mid.z - sx * half * Math.sin(th), q, 0.07, T.railM, len + 0.01));
      let s = T.sleeperGapM - carry;
      for (; s < len; s += T.sleeperGapM) sleepers.push(at(a.x + (dx * s) / len, a.y + (dy * s) / len + 0.15, a.z + (dz * s) / len, q, ...T.sleeperM));
      carry = len - (s - T.sleeperGapM);
    }
    /* one mesh a kind, however long the line: a track of two hundred pieces is three things to draw */
    const lay = (name, list, m, casts) => {
      const mesh = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), m, Math.max(1, list.length));
      mesh.name = `track-${name}`; mesh.count = list.length; mesh.frustumCulled = false;
      list.forEach((x, k) => mesh.setMatrixAt(k, x));
      mesh.receiveShadow = !casts; mesh.castShadow = !!casts; g.add(mesh);
    };
    lay('bed', beds, stones || mat(THREE, T.ballast)); lay('sleepers', sleepers, mat(THREE, T.sleeper)); lay('rails', rails, mat(THREE, T.rail, { metalness: 0.6, roughness: 0.4 }), true);
    return g;
  }

  /* ------------------------------------------------------------ an airship */

  function airship(THREE, spec, kit) {
    const A = kit.airship, out = new THREE.Group(), L = spec.lengthM, R = L * A.fatness, alt = spec.altitudeM || 20, BF = global.BodyForm;
    const ship = new THREE.Group(); ship.position.y = alt; out.add(ship);
    /* the envelope: a long body of revolution, blunt at the nose and drawn out to a point behind */
    /* u runs 0 at the tail to 1 at the nose: a round, blunt nose (a quarter ellipse) and a long taper behind it to a point */
    const radiusAt = (z) => {
      const u = Math.min(1, Math.max(0, (z + L / 2) / L)), widest = 0.62;
      return u > widest ? R * Math.sqrt(Math.max(0, 1 - Math.pow((u - widest) / (1 - widest), 2))) : R * Math.pow(Math.max(0, 1 - Math.pow((widest - u) / widest, 2.2)), 0.75);
    };
    const prof = [];
    for (let k = 0; k <= 40; k++) { const z = -L / 2 + (k / 40) * L; prof.push(new THREE.Vector2(Math.max(0.001, radiusAt(z)), z)); }
    const env = new THREE.Mesh(new THREE.LatheGeometry(prof, 32), BF ? BF.mat(THREE, spec.colour, 'cloth') : mat(THREE, spec.colour));
    shade(env); env.rotation.x = Math.PI / 2; ship.add(env);
    /* seams: rings round it */
    for (let k = 1; k <= A.seams; k++) {
      const z = -L / 2 + (k / (A.seams + 1)) * L, r = radiusAt(z);
      const ring = shade(new THREE.Mesh(new THREE.TorusGeometry(r + 0.01, 0.035, 4, 32), mat(THREE, A.seam))); ring.position.z = z; ship.add(ring);
    }
    /* four fins at the tail, cruciform, each with a stripe */
    const finShape = new THREE.Shape();
    const fL = L * 0.2, fH = R * 0.9;
    finShape.moveTo(0, 0); finShape.lineTo(fL, 0); finShape.lineTo(fL * 0.4, fH); finShape.lineTo(0, fH * 0.92); finShape.lineTo(0, 0);
    const finGeo = new THREE.ExtrudeGeometry(finShape, { depth: 0.08, bevelEnabled: false });
    for (let k = 0; k < 4; k++) {
      const f = shade(new THREE.Mesh(finGeo, mat(THREE, spec.fins)));
      const holder = new THREE.Group(); holder.rotation.z = (k * Math.PI) / 2; ship.add(holder);
      f.rotation.y = -Math.PI / 2; f.position.set(-0.04, radiusAt(-L / 2 + 0.3 + fL * 0.5) * 0.8, -L / 2 + 0.3);
      holder.add(f);
    }
    /* the gondola: a boat-shaped car hung under the middle, with windows and a rail */
    const gL = L * A.gondolaOfLength, hang = L * A.hangOfLength * 0.5, gy = -R - hang, gW = gL * 0.28;
    const car = new THREE.Group(); car.position.set(0, gy, -L * 0.04); ship.add(car);
    const hull = BF ? BF.blob(THREE, gW, gW * 0.62, gL, spec.load, null) : box(THREE, gW, gW * 0.5, gL, spec.load);
    hull.position.y = -gW * 0.05; car.add(hull);
    const cabin = box(THREE, gW * 0.9, gW * 0.55, gL * 0.6, darker(THREE, spec.load, 1.25)); cabin.position.set(0, gW * 0.28, 0); car.add(cabin);
    for (const sx of [-1, 1]) for (let k = 0; k < 4; k++) { const w = box(THREE, 0.03, gW * 0.2, gL * 0.09, '#1A1A1E', { metalness: 0.5, roughness: 0.2 }); w.position.set(sx * gW * 0.455, gW * 0.34, -gL * 0.22 + k * gL * 0.15); car.add(w); }
    const roofC = box(THREE, gW * 1.0, 0.06, gL * 0.66, darker(THREE, spec.load, 0.8)); roofC.position.set(0, gW * 0.57, 0); car.add(roofC);
    /* rigging from the envelope's belly to the car */
    for (const sx of [-1, 1]) for (const k of [-0.42, -0.14, 0.14, 0.42]) {
      const top = V(THREE, sx * R * 0.55, -R * 0.82, -L * 0.04 + k * L * 0.42), bot = V(THREE, sx * gW * 0.45, gy + gW * 0.57, -L * 0.04 + k * gL * 0.9);
      ship.add(rod(THREE, top, bot, 0.015, '#3A3632'));
    }
    /* two propellers on outriggers behind the car */
    const props = [];
    for (let k = 0; k < (spec.props || 2); k++) {
      const sx = k % 2 ? 1 : -1, px = sx * (gW / 2 + A.propM * 1.05), pz = -L * 0.04 - gL * 0.55;
      ship.add(rod(THREE, V(THREE, sx * gW * 0.45, gy + gW * 0.3, pz + 0.4), V(THREE, px, gy + gW * 0.3, pz), 0.04, '#3A3632'));
      const nac = cyl(THREE, 0.16, 0.12, 0.7, '#3A3632', 'z', 10); nac.position.set(px, gy + gW * 0.3, pz + 0.25); ship.add(nac);
      const hubG = new THREE.Group(); hubG.position.set(px, gy + gW * 0.3, pz - 0.15); ship.add(hubG);
      for (let b = 0; b < 3; b++) { const blade = box(THREE, 0.14, A.propM, 0.03, darker(THREE, spec.load, 0.8)); blade.position.y = A.propM / 2; const holder = new THREE.Group(); holder.rotation.z = (b * Math.PI * 2) / 3; blade.rotation.y = 0.35; holder.add(blade); hubG.add(holder); }
      props.push(hubG);
    }
    /* `alt` is how high its middle rides, which the page moves as it climbs and comes down; `berth` says it is moored ('mast') or housed ('hangar') */
    out.userData.vehicle = { kind: 'airship', wheels: [], team: [], lead: null, props, smoke: null, ship, alt, length: L, noseZ: L / 2, keelM: R + hang + gW * 0.4, berth: null, glows: [], lamps: [] };
    const H = heroOf(spec, kit);
    if (H) wearAirship(THREE, out, H);
    return out;
  }

  /**
   * A sculpted airship worn in place of the built one once its file is in. It hangs with its `nose` point at the height the
   * built one's middle rode, so a ship is moored by saying how high its nose is; its `props` turn, its `oars` are rowed under
   * way and stowed at a berth, and its lamps and windows come up after dark. ?sculpt=off keeps the built ship.
   */
  function wearAirship(THREE, out, h) {
    loadVehicle(THREE, h, (root) => {
      const v = out.userData.vehicle;
      if (!v || out.userData.sculpted) return;
      const m = root.clone(true), nose = m.getObjectByName(h.spec.nose);
      m.position.y = -nose.position.y;
      for (const x of v.ship.children) x.visible = false;
      v.ship.add(m);
      if (global.Crews) global.Crews.board(THREE, v, m, h);
      out.userData.sculpted = true;
      v.length = h.spec.lengthM; v.noseZ = nose.position.z; v.keelM = nose.position.y;
      v.props = (h.spec.props || []).map((id) => m.getObjectByName(id)).filter(Boolean);
      const O = h.spec.oars;
      v.oars = O ? { spec: O, out: 0, list: O.pieces.map((id) => m.getObjectByName(id)).filter(Boolean).map((o) => ({ o, side: Math.sign(o.position.x) || 1 })) } : null;
      lights(THREE, v, root, m, h);
      v.worn = (v.worn || []).concat(h.id);
      if (out.userData.onWorn) out.userData.onWorn();
    });
  }
  /** The oars: out and pulling under way, swept back along the hull at a berth. Every oar of a side pulls together. */
  function row(v, dt) {
    const O = v.oars, S = O.spec, want = v.helm ? v.helm.row : v.berth ? 0 : 1, d = Math.PI / 180, t = (v.time / S.strokeS) * Math.PI * 2;
    O.out += Math.max(-dt / 2, Math.min(dt / 2, want - O.out));
    const k = O.out * O.out * (3 - 2 * O.out);
    for (const { o, side } of O.list) {
      o.rotation.order = 'YXZ';
      o.rotation.y = side * d * (S.stowDeg * (1 - k) + S.sweepDeg * k * Math.sin(t));
      o.rotation.z = side * d * S.liftDeg * k * Math.cos(t);
    }
  }

  /* ------------------------------------------------------------ what floats */

  /**
   * A sculpted boat worn over the hull docs/js/traffic.js draws, once its file is in (vehicleModel.heroes). Its water line is
   * y = 0. Past `farM` its light copy (`<id>-far`, in the same file) is drawn in its place, for a boat seen across the water;
   * `loads` names the pile that lies in it for a heavy load and a light one, and an empty boat shows neither. Its lamps come up
   * after dark. ?sculpt=off keeps the built hull.
   *
   * The sea is a flat floor in this world, so an open boat you look down into (`lid`, the name of a sheet just under her rail)
   * would show it inside her: the lid is never drawn, only marked in the depth buffer after the boat and before the sea, and the
   * sea behind it is left out. Whatever stands in her has to be drawn before it too: `aboard`. `sleep`: the pieces put away.
   */
  const FIRST = -3, MASK = -2;
  function aboard(o) { o.traverse((m) => { if (m.isMesh && m.name !== 'lid') m.renderOrder = FIRST; }); return o; }
  function wearBoat(THREE, out, spec, opts) {
    const kit = KIT(), h = kit && heroOf(spec, kit), B = kit && kit.boat;
    if (!h || !B) return out;
    const hull = new THREE.Group(); hull.name = 'afloat';
    for (const c of [...out.children]) hull.add(c);
    out.add(hull);
    out.userData.vehicle = { kind: 'boat', hero: h.id, wheels: [], team: [], lead: null, props: [], smoke: null, glows: [], lamps: [], hull, length: h.spec.lengthM, noseZ: h.spec.lengthM / 2, time: (spec.lengthM || 1) * 1.7 };
    loadVehicle(THREE, h, (root) => {
      if (out.userData.sculpted) return;
      const v = out.userData.vehicle, m = root.clone(true), far = m.getObjectByName(`${h.id}-far`), L = h.spec.loads, hold = opts && opts.hold;
      for (const c of hull.children) c.visible = false;
      if (L) for (const id of new Set(Object.values(L))) { const o = m.getObjectByName(id); if (o) o.visible = L[hold] === id; }
      const lid = h.spec.lid && m.getObjectByName(h.spec.lid);
      if (lid) {
        aboard(m);
        lid.traverse((x) => { if (x.isMesh) { x.material = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: true, side: THREE.DoubleSide }); x.renderOrder = MASK; x.castShadow = x.receiveShadow = false; } });
      }
      for (const id of h.spec.sleep || []) { const o = m.getObjectByName(id); if (o) o.visible = false; }
      if (far) {
        far.removeFromParent();
        const lod = new THREE.LOD(); lod.addLevel(m, 0); lod.addLevel(far, B.farM); hull.add(lod); v.lod = lod;
      } else hull.add(m);
      out.userData.sculpted = true; v.model = m;
      if (global.Runabouts) global.Runabouts.boat(THREE, v, m, h);
      if (global.Crews) global.Crews.board(THREE, v, m, h);
      lights(THREE, v, root, m, h);
      v.worn = (v.worn || []).concat(h.id);
      if (out.userData.onWorn) out.userData.onWorn();
    });
    return out;
  }
  /** A boat on the water: a slow lift, a slower roll and a nod, more of each under way, `sea` times over in a wind; and she leans as the hand on her helm says (`helm`, docs/js/fishing.js). */
  function float(v, dt, speed) {
    const B = KIT().boat, a = ((v.time += dt) / B.rollS) * Math.PI * 2, d = Math.PI / 180;
    v.way = (v.way || 0) + Math.max(-dt / 3, Math.min(dt / 3, (speed > 0.05 ? 1 : 0) - (v.way || 0)));
    const k = (B.stillShare + (1 - B.stillShare) * v.way) * (v.sea || 1), H = v.helm || {};
    v.hull.position.y = B.liftM * k * Math.sin(a * 1.31);
    v.hull.rotation.z = B.rollDeg * d * k * Math.sin(a) + (H.roll || 0);
    v.hull.rotation.x = B.nodDeg * d * k * Math.sin(a * 1.31 + 1.2) + (H.pitch || 0);
  }

  /* ------------------------------------------------------------ the one door */

  function build(THREE, spec, opts) {
    const kit = (opts && opts.kit) || KIT(), o = opts || {};
    if (!kit) return new THREE.Group();
    if (spec.shape === 'wagon') return wagon(THREE, spec, kit, o);
    if (spec.shape === 'sled') return sled(THREE, spec, kit, { ...o, team: o.team === undefined ? (kit.teams[spec.team || 'dog'] || {}).count || 0 : o.team });
    if (spec.shape === 'train') return train(THREE, spec, kit, o);
    if (spec.shape === 'airship') return airship(THREE, spec, kit, o);
    if (spec.shape === 'pump-cart' && global.Runabouts) return global.Runabouts.pumpCart(THREE, spec, kit, o);
    return null;
  }

  /** Move one frame: wheels roll, the team walks, propellers turn, the engine smokes. speed in metres a second. */
  function animate(g, dt, speed) {
    const v = g && g.userData.vehicle;
    if (!v) return;
    if (v.kind === 'boat') { float(v, dt, speed || 0); if (v.works) v.works(dt, speed || 0); return; }
    if (v.kind === 'pump') { v.works(dt, speed || 0); return; }
    const kit = KIT(), G = kit.gait, s = v.steam ? speed || 0 : Math.max(0, speed || 0), moving = Math.abs(s) > 0.05;
    v.time = (v.time || 0) + dt;
    const slip = v.works && v.works.slipping ? kit.train.steam.slipMps : 0;      // the driving wheels spin where they stand
    for (const w of v.wheels) w.rotation.x += ((s + (w.userData.crank ? slip : 0)) * dt) / (w.userData.r || 0.5);
    if (v.motion) runMotion(v.motion);
    if (v.steam) {
      const w = v.wheels.find((x) => x.userData.crank) || v.wheels.find((x) => Math.abs(x.userData.r - kit.train.driveM) < 1e-6) || v.wheels[0];
      global.Steam.breathe(v, dt, Math.abs(s), w ? w.rotation.x : 0, s);
    }
    if (v.rods && v.wheels.length) {
      const drive = v.wheels.find((w) => Math.abs(w.userData.r - kit.train.driveM) < 1e-6) || v.wheels[0], a = drive.rotation.x;
      for (const r of v.rods) { r.m.position.y = r.y + Math.cos(a + r.phase) * r.r; r.m.position.z = r.z + Math.sin(a + r.phase) * r.r; }
    }
    for (const a of v.team) {
      const A = a.userData.animal, T = a.userData.team;
      if (!A || !T) continue;
      /* a sculpted body plays its own walk, one cycle a stride, and stands idle */
      if (A.hero) { global.Wildlife.poseHero(A, { speed: s, want: !moving ? null : v.gallopMps && s > v.gallopMps ? 'run' : 'walk' }, false, dt, D().components.animalModel); continue; }
      if (moving) {
        T.phase += (s * dt) / Math.max(0.2, G.strideOfLength * A.L);
        const sw = Math.sin(T.phase * Math.PI * 2) * (G.swingDeg * Math.PI / 180) * Math.min(1, s / 1.5);
        A.legs.forEach((l, i) => { l.rotation.x = (i === 0 || i === 3 ? 1 : -1) * sw; });
        A.neck.rotation.x = -A.up + Math.sin(T.phase * Math.PI * 4) * (G.nodDeg * Math.PI / 180);
      } else {
        A.legs.forEach((l) => { l.rotation.x *= 0.85; });
        T.nod += dt * 0.6; T.swish += dt * 2.2;
        A.neck.rotation.x = -A.up + Math.max(0, Math.sin(T.nod)) * 0.12;
        A.tail.rotation.y = Math.sin(T.swish) * (G.tailDeg * Math.PI / 180) * (Math.sin(T.swish * 0.23) > 0.4 ? 1 : 0.15);
      }
    }
    if (v.props.length) {
      const A = kit.airship, rps = v.helm ? v.helm.rps : v.berth ? 0 : moving ? A.flyRps : A.idleRps;     // `helm`: somebody is flying it (docs/js/fly.js)
      for (const p of v.props) p.rotation.z += rps * Math.PI * 2 * dt;
    }
    if (v.oars) row(v, dt);
    if (v.ship) {
      const A = kit.airship, b = v.berth === 'hangar' ? 0 : v.berth ? v.berthBobM || 0 : A.bobM, a = (v.time / A.bobS) * Math.PI * 2;
      v.ship.position.y = v.alt + Math.sin(a) * b; v.ship.rotation.x = (v.berth ? 0 : Math.sin(a + 1) * 0.012) + (v.helm ? v.helm.pitch : 0); v.ship.rotation.z = v.helm ? v.helm.roll : 0;
    }
    if (v.smoke) {
      const S = v.smoke.spec;
      v.smoke.t += dt;
      const every = moving ? S.everyS : S.idleEveryS;
      if (v.smoke.t >= every) {
        v.smoke.t = 0;
        const p = v.smoke.puffs.find((x) => x.age === Infinity || x.age > S.lifeS);
        if (p) { p.age = 0; p.m.visible = true; p.m.position.copy(v.smoke.at); p.m.scale.setScalar(0.6); p.drift = (Math.random() - 0.5) * 0.4; }
      }
      for (const p of v.smoke.puffs) {
        if (p.age === Infinity) continue;
        p.age += dt;
        if (p.age > S.lifeS) { p.m.visible = false; p.age = Infinity; continue; }
        const k = p.age / S.lifeS;
        /* rises, swells and thins; under way it is left behind as the engine runs on */
        p.m.position.y += S.riseMps * dt * (1 - k * 0.6);
        p.m.position.z -= s * dt;
        p.m.position.x += p.drift * dt;
        p.m.scale.setScalar(0.6 + (S.growTo - 0.6) * Math.sqrt(k));
        p.m.material.opacity = 0.75 * (1 - k) * Math.min(1, p.age * 6);
      }
    }
  }

  /** After dark: a sculpted train's windows and lamps come up (vehicleModel.heroes `light`). night 0 to 1; eye is where you look from. */
  function light(THREE, g, night, eye) {
    const v = g && g.userData.vehicle, K = (KIT().heroes || {}).light;
    if (!v || !K || !(v.glows && (v.glows.length || v.lamps.length))) return;
    const k = Math.max(0, Math.min(1, (night - K.from) / (1 - K.from)));
    for (const m of v.glows) m.emissiveIntensity = k * K.glass;
    for (const s of v.lamps) {
      s.visible = k > 0.01; s.material.opacity = k * K.lamp;
      if (eye && s.visible) s.position.copy(s.parent.worldToLocal(eye.clone()).setLength(K.lampOutM));
    }
  }

  /** Sit a person (TownLife.person) astride: thighs forward and apart, shins hanging. */
  function rider(THREE, person) {
    const p = person.userData.person;
    if (!p) return person;
    p.legs.forEach((l, i) => { l.rotation.x = -0.55; l.rotation.z = (i ? -1 : 1) * 0.5; });
    p.seated = true;
    return person;
  }

  global.VehicleForm = { build, animate, light, lights, track, rider, teamForm, wearBoat, aboard, wears: (spec) => { const k = KIT(); return (k && heroOf(spec, k)) || null; }, load: loadVehicle };
})(typeof window !== 'undefined' ? window : globalThis);
