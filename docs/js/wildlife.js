/*
 * game1 wildlife - the wild animals of the 3D world, and the hunt by hand.
 *
 * What lives where, and how many, is not decided here. The table counts the
 * game at every place (docs/js/table.js, Table.wild, from data/wildlife.json):
 * this file stands that many animals on the ground, each kind on the covers
 * its terrain names, and lets them graze, walk, notice you and run. A port on a
 * region board has no table count, so it is counted the same way off its own
 * real ground (Table.wild.count) and nothing taken there is kept.
 *
 * How an animal looks is its own form (data/wildlife.json species[].form) drawn
 * through a body plan (data/components.json animalModel): low boxes and cones,
 * every size a fraction of the animal's length or shoulder height.
 *
 * The hunt keeps the respect data/wildlife.json `respect` writes down: a kind
 * kept wild, a young animal and a mother with young at foot are never offered
 * a shot; a shot is offered only at a still animal within a clean range; one
 * you wound runs and leaves a trail and must be followed and finished before
 * anything else; one you lose is counted as taken. Every animal taken is
 * thanked, and the page then makes the Table move that takes it off the count.
 *
 *   Wildlife.create(THREE, scene, opts)  -> a herd keeper for one world:
 *     .at(key, o)       stand the animals of a place (o: kinds and counts, ground, plots)
 *     .sync(counts)     the table's counts moved: take away or add animals to match
 *     .update(dt, ctx)  move them; ctx: { you, creeping, H }
 *     .aim(camera)      what the crosshair rests on: { a, d, offer, why }
 *     .loose(a, d)      a shot: 'clean' or 'wound'
 *     .downInReach(you, reach), .wounded(), .lose(), .watched(camera, dt)
 *   Wildlife.form(THREE, kind, young, kit)  one animal's model
 */
(function (global) {
  'use strict';

  const mats = new Map();
  function mat(THREE, hex) {
    if (!mats.has(hex)) mats.set(hex, new THREE.MeshLambertMaterial({ color: hex, flatShading: true }));
    return mats.get(hex);
  }
  function box(THREE, w, h, d, hex) { return new THREE.Mesh(new THREE.BoxGeometry(Math.max(0.01, w), Math.max(0.01, h), Math.max(0.01, d)), mat(THREE, hex)); }
  function cone(THREE, r, h, hex) { const m = new THREE.Mesh(new THREE.ConeGeometry(Math.max(0.005, r), Math.max(0.01, h), 6), mat(THREE, hex)); return m; }
  function rod(THREE, r, h, hex) { return new THREE.Mesh(new THREE.CylinderGeometry(r * 0.7, r, h, 5), mat(THREE, hex)); }

  /* A small seeded die, so a place's herds stand where they stood last time it was looked at. */
  function dieFrom(text) {
    let h = 2166136261 >>> 0;
    for (const ch of String(text)) { h ^= ch.charCodeAt(0); h = Math.imul(h, 16777619) >>> 0; }
    let a = h;
    return () => { a = (a + 0x6d2b79f5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }

  /**
   * One animal as a model, facing +z, standing on y = 0. Returns a Group whose
   * userData holds the parts that move: legs (hip pivots), neck, and the
   * dimensions the gait reads. `male` grows antlers on a deer; horns grow on both.
   */
  function form(THREE, kind, young, kit, male) {
    const f = kind.form, P = kit.plans[f.plan], s = young ? kit.youngScale : 1;
    const L = f.length * s, Hh = f.height * s;
    const coat = young && f.stripes && f.plan === 'boar' ? f.stripes : f.coat;
    const g = new THREE.Group();
    const legH = P.legs[0] * Hh, legW = P.legs[1] * Hh;
    const bodyL = P.body[0] * L, bodyD = P.body[1] * Hh, bodyW = bodyD * (f.slender ? 0.62 : f.plan === 'bird' || f.plan === 'wader' ? 0.9 : 0.78);
    const bodyY = legH + bodyD / 2;
    const torso = new THREE.Group();
    torso.position.y = bodyY;
    if (P.hunch) torso.rotation.x = P.hunch * 0.55;
    g.add(torso);
    torso.add(box(THREE, bodyW, bodyD, bodyL, coat));
    if (f.belly) { const b = box(THREE, bodyW * 0.92, bodyD * 0.32, bodyL * 0.86, f.belly); b.position.y = -bodyD * 0.36; torso.add(b); }
    if (f.saddle) { const b = box(THREE, bodyW * 1.02, bodyD * 0.3, bodyL * 0.3, f.saddle); b.position.set(0, 0, -bodyL * 0.05); torso.add(b); }
    if (f.rump) { const b = box(THREE, bodyW * 0.8, bodyD * 0.5, 0.02, f.rump); b.position.set(0, bodyD * 0.05, -bodyL / 2 - 0.006); torso.add(b); }
    if (f.wings) { for (const sx of [-1, 1]) { const b = box(THREE, 0.02, bodyD * 0.7, bodyL * 0.75, f.wings); b.position.set(sx * bodyW / 2, bodyD * 0.08, -bodyL * 0.12); torso.add(b); } }
    if (f.mane) { const b = box(THREE, bodyW * 0.4, bodyD * 0.25, bodyL * 0.45, f.mane); b.position.set(0, bodyD * 0.55, bodyL * 0.2); torso.add(b); }
    /* legs: four from the hips, or two for a bird */
    const legs = [];
    const two = f.plan === 'bird' || f.plan === 'wader';
    const spots = two ? [[-1, 0], [1, 0]] : [[-1, 1], [1, 1], [-1, -1], [1, -1]];
    for (const [sx, sz] of spots) {
      const hip = new THREE.Group();
      hip.position.set(sx * bodyW * (two ? 0.22 : 0.34), legH + (two ? bodyD * 0.1 : bodyD * 0.15), sz * bodyL * 0.36);
      const leg = box(THREE, legW, legH + (two ? bodyD * 0.1 : bodyD * 0.15), legW, f.legs || coat);
      leg.position.y = -(legH + (two ? bodyD * 0.1 : bodyD * 0.15)) / 2;
      hip.add(leg);
      g.add(hip); legs.push(hip);
    }
    /* the neck rises from the front of the body; the head sits on its end */
    const nL = P.neck[0] * L, nT = P.neck[1] * Hh, up = (P.neck[2] * Math.PI) / 180;
    const neck = new THREE.Group();
    neck.position.set(0, bodyY + bodyD * 0.25, bodyL * 0.42);
    neck.rotation.x = -up;
    g.add(neck);
    const nk = box(THREE, nT * 0.85, nT, nL + nT * 0.5, f.mane && f.plan !== 'goat' ? f.mane : coat);
    nk.position.z = nL / 2; neck.add(nk);
    const head = new THREE.Group();
    head.position.z = nL;
    head.rotation.x = up * 0.85;
    neck.add(head);
    const hL = P.head[0] * L, hD = P.head[1] * Hh;
    const hd = box(THREE, hD * 0.8, hD, hL, f.head || f.face || coat);
    hd.position.z = hL * 0.35; head.add(hd);
    if (P.snout) { const sn = cone(THREE, hD * 0.3, hL * 0.55, f.face || coat); sn.rotation.x = Math.PI / 2; sn.position.set(0, -hD * 0.15, hL * 0.35 + hL / 2 + hL * 0.2); head.add(sn); }
    if (f.nose) { const sn = box(THREE, hD * 0.5, hD * 0.45, hL * 0.3, coat); sn.position.set(0, -hD * 0.15, hL * 0.95); head.add(sn); }
    if (P.beak || f.beak) {
      const bL = (P.beak ? P.beak[0] : 0.1) * L, bT = (P.beak ? P.beak[1] : 0.04) * Hh;
      const bk = cone(THREE, bT, bL, f.beak || '#8C7A66'); bk.rotation.x = Math.PI / 2 + (f.curved ? 0.5 : 0); bk.position.set(0, f.curved ? -bL * 0.2 : 0, hL * 0.35 + hL / 2 + bL / 2); head.add(bk);
    }
    if (P.ears) {
      const eW = P.ears[1] * Hh * (f.bigEars ? 1.8 : 1);
      const len = f.ears ? f.ears * s : P.ears[0] * L * (f.bigEars ? 2.4 : 1);
      for (const sx of [-1, 1]) { const e = box(THREE, eW, len, eW * 0.4, coat); e.position.set(sx * hD * 0.3, hD * 0.45 + len / 2, hL * 0.1); e.rotation.z = -sx * (f.plan === 'hare' ? 0.12 : 0.45); head.add(e); if (f.tufts) { const tf = box(THREE, eW * 0.3, len * 0.5, eW * 0.3, '#1A1714'); tf.position.set(sx * hD * 0.3 + sx * len * 0.2, hD * 0.45 + len * 1.1, hL * 0.1); head.add(tf); } }
    }
    /* antlers on a deer that is a stag and not a calf; horns on every adult that has them */
    if (f.antlers && male && !young) {
      const [beam, tines] = kit.antlers[f.antlers], bl = beam * L, r = Math.max(0.01, L * 0.012);
      for (const sx of [-1, 1]) {
        const a = new THREE.Group(); a.position.set(sx * hD * 0.22, hD * 0.5, hL * 0.05); a.rotation.z = -sx * 0.45; a.rotation.x = -0.35; head.add(a);
        const b = rod(THREE, r, bl, '#A8977A'); b.position.y = bl / 2; a.add(b);
        for (let k = 1; k <= tines; k++) { const tl = bl * (f.antlers === 'palmate' ? 0.35 : 0.3); const tn = rod(THREE, r * 0.8, tl, '#A8977A'); tn.position.set(0, (bl * k) / (tines + 1), tl * 0.35); tn.rotation.x = 0.9; a.add(tn); }
        if (f.antlers === 'palmate') { const pl = box(THREE, 0.02, bl * 0.4, bl * 0.35, '#A8977A'); pl.position.set(0, bl * 0.85, bl * 0.08); a.add(pl); }
      }
    }
    if (f.horns && !young) {
      const [hl, turn] = kit.horns[f.horns], len = hl * L, r = Math.max(0.012, L * 0.02);
      for (const sx of [-1, 1]) {
        if (f.horns === 'curl') {
          const tor = new THREE.Mesh(new THREE.TorusGeometry(len / (2 * Math.PI * turn) * 1.6, r, 4, 10, Math.PI * 2 * turn), mat(THREE, '#B8A68A'));
          tor.position.set(sx * hD * 0.5, hD * 0.25, 0); tor.rotation.y = Math.PI / 2; head.add(tor);
        } else {
          const h = new THREE.Group(); h.position.set(sx * hD * 0.2, hD * 0.5, hL * 0.05); head.add(h);
          const segs = 4;
          let at = new THREE.Vector3(), dir = new THREE.Euler(f.horns === 'lyre' ? -0.2 : -0.9, 0, -sx * (f.horns === 'lyre' ? 0.25 : 0.12));
          for (let k = 0; k < segs; k++) {
            const sl = len / segs, sg = rod(THREE, r * (1 - k / (segs + 1)), sl, '#6E6152');
            const o = new THREE.Group(); o.position.copy(at); o.rotation.copy(dir); sg.position.y = sl / 2; o.add(sg); h.add(o);
            const step = new THREE.Vector3(0, sl, 0).applyEuler(dir); at = at.clone().add(step);
            dir = new THREE.Euler(dir.x - turn * (f.horns === 'hook' ? 1.6 : 0.5), 0, dir.z + (f.horns === 'lyre' ? sx * 0.18 : 0));
          }
        }
      }
    }
    /* the tail, hung at the back */
    const tl = (f.tail || P.tail[0]) * L, tt = P.tail[1] * Hh;
    const tail = new THREE.Group(); tail.position.set(0, bodyY + bodyD * 0.2, -bodyL / 2); tail.rotation.x = two ? 0.15 : -(f.plan === 'canid' || f.plan === 'cat' ? 0.55 : f.plan === 'hare' || f.plan === 'deer' || f.plan === 'goat' ? -0.3 : 0.9);   /* hung down; a scut or a deer's flag held up */ g.add(tail);
    const tb = box(THREE, tt, tt, tl, coat); tb.position.z = -tl / 2; tail.add(tb);
    if (f.rings || f.plan === 'canid') { const tip = box(THREE, tt * 1.05, tt * 1.05, tl * 0.2, f.rings ? '#2A2622' : f.belly || coat); tip.position.z = -tl * 0.95; tail.add(tip); }
    g.userData.animal = { legs, neck, head, tail, up, L, Hh, legH };
    return g;
  }

  /* ------------------------------------------------------------ the keeper */

  function create(THREE, scene, opts) {
    const o = opts || {};
    const D = () => global.GameData.raw;
    const WL = () => D().wildlife, kit = () => D().components.animalModel;
    const group = new THREE.Group();
    group.name = 'wildlife';
    scene.add(group);
    const marks = new THREE.Group();
    scene.add(marks);
    let animals = [], key = null, place = null, R = 42, plots = [], ground = null, terrainAt = null, rnd = Math.random;
    let shot = null;          // the arrow in the air
    let wound = null;         // the animal wounded and not yet found: { a, trail: [] }
    const seen = new Map();   // animal -> seconds looked at, for the field book
    const kind = (id) => WL().species.find((x) => x.id === id);

    /** Where a kind may stand: its terrain under the point, inside the ring, off every town's ground. */
    function fits(k, x, z) {
      const r = Math.hypot(x, z), ring = kit().ring;
      if (r > ring.maxStageRadii * R || r < 0.25 * R) return false;
      for (const p of plots) if (Math.hypot(x - p.x, z - p.z) < ring.shyOfTownRadii * R) return false;
      if (Math.abs(x) < 4 && z < 0 && z > -R * 4) return false;   // the road
      const ter = terrainAt ? terrainAt(x, z) : null;
      if (ter === null) return true;
      if (ter === 'shallow-water' || ter === 'deep-water') return !!k.swims;
      return k.terrain.includes(ter);
    }
    function spot(k, near, spread) {
      for (let tries = 0; tries < 80; tries++) {
        const a = rnd() * Math.PI * 2, d = near ? rnd() * spread : (kit().ring.shyOfTownRadii + rnd() * (kit().ring.maxStageRadii - kit().ring.shyOfTownRadii - 0.2)) * R;
        const x = (near ? near.x : 0) + Math.cos(a) * d, z = (near ? near.z : 0) + Math.sin(a) * d;
        if (fits(k, x, z)) return { x, z };
      }
      return null;
    }

    function add(k, at, young, mother, herd, male) {
      const g = form(THREE, k, young, kit(), male);
      g.traverse((m) => { if (m.isMesh) m.userData.wild = true; });
      group.add(g);
      const a = { kind: k, g, x: at.x, z: at.z, yaw: rnd() * Math.PI * 2, state: 'graze', t: 1 + rnd() * 5, to: null, young, mother, herd, phase: rnd() * 10, speed: 0, alive: true, look: 0 };
      g.position.set(a.x, 0, a.z);
      animals.push(a);
      return a;
    }
    /** Stand `n` head of kind k: herds of its own size, each round a spot on its ground, young beside a mother. */
    function standKind(k, n) {
      let left = n, herdNo = 0;
      while (left > 0) {
        const size = Math.min(left, k.herd[0] + Math.floor(rnd() * (k.herd[1] - k.herd[0] + 1)));
        const at = spot(k, null, 0);
        if (!at) return n - left;
        const herd = { id: `${k.id}-${herdNo++}`, x: at.x, z: at.z };
        const youngN = size > 1 ? Math.min(Math.floor(size / 2), Math.round(size * k.young)) : 0;
        const adults = [];
        for (let i = 0; i < size - youngN; i++) adults.push(add(k, spot(k, at, 6) || at, false, null, herd, i === 0 && (size - youngN > 1 || rnd() < 0.5)));
        for (let i = 0; i < youngN; i++) { const m = adults[i % adults.length]; m.hasYoung = true; add(k, { x: m.x + 1, z: m.z + 1 }, true, m, herd, false); }
        left -= size;
      }
      return n;
    }
    function clear() {
      for (const a of animals) group.remove(a.g);
      animals = []; wound = null; while (marks.children.length) marks.remove(marks.children[0]);
    }

    /**
     * Stand a place's animals. `o.counts` is { kindId: n }; `o.ground` a
     * Ground.stage or null; `o.plots` the middles of the towns standing there.
     * Done once per key: refreshing the view does not move a single deer.
     */
    function at(k, ox) {
      if (k === key) { plots = ox.plots || plots; return; }
      key = k; place = ox.place; R = ox.hexRadius || R; plots = ox.plots || []; ground = ox.ground || null;
      rnd = dieFrom(k);
      const covers = ground ? ground.covers : null;
      terrainAt = ground ? (x, z) => { const c = covers[ground.coverAt(x, z)]; return c ? c.terrain || null : null; } : (ox.terrainAt || null);
      clear();
      for (const [id, n] of Object.entries(ox.counts || {})) { const kd = kind(id); if (kd && n > 0) standKind(kd, n); }
    }
    /** The table's counts moved: a taken head leaves (the one lying down first), a grown-back one walks in from the edge. */
    function sync(counts) {
      for (const [id, n] of Object.entries(counts || {})) {
        const k = kind(id); if (!k) continue;
        const mine = animals.filter((a) => a.kind.id === id);
        let over = mine.length - n;
        const order = [...mine].sort((a, b) => (b.state === 'down') - (a.state === 'down') || (b === (wound && wound.a)) - (a === (wound && wound.a)) || (Math.hypot(b.x, b.z) - Math.hypot(a.x, a.z)));
        for (const a of order) { if (over <= 0) break; remove(a); over--; }
        for (; over < 0; over++) { const s = spot(k, null, 0); if (!s) break; const herd = (mine[0] && mine[0].herd) || { id: `${id}-new`, x: s.x, z: s.z }; add(k, s, false, null, herd, rnd() < 0.5); }
      }
    }
    function remove(a) {
      group.remove(a.g); animals = animals.filter((x) => x !== a);
      for (const y of animals) if (y.mother === a) y.mother = null;
      if (wound && wound.a === a) { wound = null; while (marks.children.length) marks.remove(marks.children[0]); }
    }

    /* ---- moving */
    const ang = (dx, dz) => Math.atan2(dx, dz);
    function turnTo(a, yaw, dt, rate) { let d = yaw - a.yaw; while (d > Math.PI) d -= Math.PI * 2; while (d < -Math.PI) d += Math.PI * 2; a.yaw += Math.max(-rate * dt, Math.min(rate * dt, d)); }
    function go(a, tx, tz, speed, dt) {
      const dx = tx - a.x, dz = tz - a.z, d = Math.hypot(dx, dz);
      if (d < 0.2) { a.speed = 0; return true; }
      turnTo(a, ang(dx, dz), dt, 5);
      const st = Math.min(d, speed * dt);
      const nx = a.x + Math.sin(a.yaw) * st, nz = a.z + Math.cos(a.yaw) * st;
      if (fits(a.kind, nx, nz) || a.state === 'flee' || a.state === 'wounded' || a.state === 'charge') { a.x = nx; a.z = nz; }
      else { a.to = null; a.speed = 0; return true; }
      /* never off the edge of the stage, never into a town */
      const r = Math.hypot(a.x, a.z), max = kit().ring.maxStageRadii * R;
      if (r > max) { a.x *= max / r; a.z *= max / r; }
      for (const p of plots) { const pd = Math.hypot(a.x - p.x, a.z - p.z), min = kit().ring.shyOfTownRadii * R * 0.8; if (pd < min) { a.x = p.x + ((a.x - p.x) / pd) * min; a.z = p.z + ((a.z - p.z) / pd) * min; } }
      a.speed = speed;
      return false;
    }
    function alarm(a, you) {
      /* the whole herd goes when one goes, and a young one goes with its mother */
      for (const b of animals) if (b !== a && b.alive && b.state !== 'down' && b.state !== 'wounded' && b.state !== 'lying' && (b.herd === a.herd || b.mother === a) && Math.hypot(b.x - a.x, b.z - a.z) < 30) flee(b, you);
    }
    function flee(a, you) {
      if (a.state === 'flee' || a.state === 'down' || a.state === 'wounded' || a.state === 'lying' || a.state === 'charge') return;
      a.state = 'flee'; a.t = 0;
      const dx = a.x - you.x, dz = a.z - you.z, d = Math.hypot(dx, dz) || 1, run = a.kind.flightM * 2.2;
      a.to = { x: a.x + (dx / d) * run + (rnd() - 0.5) * 10, z: a.z + (dz / d) * run + (rnd() - 0.5) * 10 };
    }

    function update(dt, ctx) {
      const you = ctx.you, H = ctx.H || (() => 0), resp = WL().respect;
      for (const a of [...animals]) {
        const k = a.kind, dYou = Math.hypot(a.x - you.x, a.z - you.z);
        const notice = k.flightM * (ctx.creeping ? resp.creepFactor : 1) * (ctx.moving ? 1 : 0.75);
        a.t -= dt;
        switch (a.state) {
          case 'graze': case 'walk':
            if (a.mother && a.mother.alive && a.mother.state !== 'down') {
              const m = a.mother; if (Math.hypot(m.x - a.x, m.z - a.z) > 2.2) { a.state = 'walk'; go(a, m.x - Math.sin(m.yaw) * 1.2 + 0.6, m.z - Math.cos(m.yaw) * 1.2, (k.runSpeed * 0.3), dt); } else { a.speed = 0; a.state = 'graze'; }
            } else if (a.state === 'walk' && a.to) { if (go(a, a.to.x, a.to.z, Math.min(1.1, k.runSpeed * 0.12), dt)) { a.state = 'graze'; a.t = 2 + rnd() * 6; } }
            else if (a.t <= 0) { const s = spot(k, a.herd, 9); if (s) { a.to = s; a.state = 'walk'; } else a.t = 3; }
            if (k.temper === 'fierce' && a.hasYoung && dYou < notice * 0.45 && !a.bluffed) { a.state = 'charge'; a.bluff = true; a.bluffed = true; a.t = 4; if (o.onEvent) o.onEvent('bluff', a); break; }
            if (dYou < notice) { flee(a, you); alarm(a, you); if (o.onEvent) o.onEvent('fled', a); }
            else if (dYou < notice * 1.5) { a.state = 'alert'; a.t = 3 + rnd() * 2; }
            break;
          case 'alert':
            a.speed = 0; turnTo(a, ang(you.x - a.x, you.z - a.z), dt, 3);
            if (dYou < notice) { if (k.temper === 'wary' && dYou > notice * 0.6) { a.state = 'slink'; a.to = spot(k, { x: a.x + (a.x - you.x), z: a.z + (a.z - you.z) }, 12); } else { flee(a, you); alarm(a, you); if (o.onEvent) o.onEvent('fled', a); } }
            else if (a.t <= 0) { a.state = 'graze'; a.t = 2 + rnd() * 4; }
            break;
          case 'slink':
            if (!a.to || go(a, a.to.x, a.to.z, 1.4, dt)) { a.state = 'graze'; a.t = 3; }
            break;
          case 'flee':
            if (!a.to || go(a, a.to.x, a.to.z, k.runSpeed * (a.young ? 0.8 : 1), dt) || (dYou > k.flightM * 2.6 && a.t < -2)) { a.state = 'alert'; a.t = 4 + rnd() * 3; a.to = null; }
            break;
          case 'charge': {
            /* a sow or a she-bear with young: runs at you, stops short, and goes back to them - unless she is wounded, when she means it */
            const stop = a.bluff ? 5 : 1.2;
            go(a, you.x, you.z, k.runSpeed * 0.9, dt);
            if (dYou < stop || a.t <= 0) {
              const bluff = a.bluff;
              a.bluff = false; a.t = 3;
              if (bluff) { a.state = 'graze'; a.to = null; }
              else {
                /* a wounded animal that reaches you knocks you aside and is away: the page counts it lost */
                a.state = 'flee'; a.to = { x: a.x + (a.x - you.x) * 6, z: a.z + (a.z - you.z) * 6 };
                if (dYou < stop && o.onEvent) o.onEvent('struck', a);
              }
            }
            break;
          }
          case 'wounded':
            if (!a.to || go(a, a.to.x, a.to.z, k.runSpeed * 0.75, dt)) { a.state = 'lying'; a.speed = 0; }
            if (wound && wound.a === a) {
              const last = wound.trail[wound.trail.length - 1];
              if (!last || Math.hypot(last.x - a.x, last.z - a.z) >= resp.trailEveryM) { const m = new THREE.Mesh(new THREE.CircleGeometry(0.14, 6), mat(THREE, '#7A2418')); m.rotation.x = -Math.PI / 2; m.position.set(a.x, H(a.x, a.z) + 0.05, a.z); marks.add(m); wound.trail.push({ x: a.x, z: a.z }); }
            }
            break;
          case 'lying':
            a.speed = 0;
            if (k.temper === 'fierce' && dYou < 8 && !a.charged) { a.charged = true; a.state = 'charge'; a.bluff = false; a.t = 3; if (o.onEvent) o.onEvent('charge', a); }
            break;
          case 'down':
            a.speed = 0;
            break;
          default: break;
        }
        a.stillT = a.speed > 0.05 ? 0 : (a.stillT || 0) + dt;
        /* place and pose */
        const y = H(a.x, a.z);
        const swim = a.kind.swims && terrainAt && /water/.test(terrainAt(a.x, a.z) || '');
        a.g.position.set(a.x, swim ? y + 0.9 : y, a.z);
        a.g.rotation.y = a.yaw;
        const A = a.g.userData.animal, gait = kit().gait;
        if (a.state === 'down') { a.g.rotation.z = Math.PI / 2 * 0.95; a.g.position.y = y + A.Hh * 0.35; continue; }
        a.g.rotation.z = a.state === 'lying' ? 0 : 0;
        if (a.state === 'lying') { a.g.position.y = y - A.legH * 0.7; }
        a.phase += (a.speed * dt) / Math.max(0.2, gait.strideM * A.L);
        const sw = a.speed > 0.05 ? Math.sin(a.phase * Math.PI * 2) * (gait.swingDeg * Math.PI / 180) * Math.min(1, a.speed / 2) : 0;
        A.legs.forEach((l, i) => { l.rotation.x = (i === 0 || i === 3 ? 1 : -1) * sw; });
        if (a.speed > 0.05) a.g.position.y += Math.abs(Math.sin(a.phase * Math.PI * 2)) * gait.bobM * A.L;
        const grazing = a.state === 'graze' && a.speed < 0.05 && Math.sin(a.phase + a.t) > -0.3;
        const want = grazing ? -A.up + (gait.grazeDipDeg * Math.PI / 180) + A.up * 0.6 : -A.up;
        A.neck.rotation.x += (want - A.neck.rotation.x) * Math.min(1, dt * 3);
        if (!(a.speed > 0.05)) a.phase += dt * 0.2;
      }
      /* the arrow in the air */
      if (shot) {
        shot.t += dt;
        const f = Math.min(1, shot.t / shot.dur);
        shot.m.position.lerpVectors(shot.from, shot.to, f);
        if (f >= 1) { scene.remove(shot.m); const s = shot; shot = null; s.done(); }
      }
    }

    /* ---- the hunt */
    const ahead = new THREE.Vector3(), to = new THREE.Vector3();
    /**
     * What the crosshair rests on: the nearest animal within a few degrees of
     * the middle of the view and within watching range. `offer` is true when a
     * shot may be made at it; otherwise `why` says why the bow stays down.
     */
    function aim(camera, extra) {
      const resp = WL().respect;
      camera.getWorldDirection(ahead);
      let best = null;
      for (const a of animals) {
        to.set(a.x - camera.position.x, a.g.position.y + a.g.userData.animal.Hh * 0.6 - camera.position.y, a.z - camera.position.z);
        const d = to.length(); if (d > Math.max(resp.watchRangeM, resp.cleanRangeM)) continue;
        const angDeg = (ahead.angleTo(to) * 180) / Math.PI;
        if (angDeg > Math.max(2.5, Math.atan2(a.g.userData.animal.L * 0.6, d) * 180 / Math.PI)) continue;
        if (!best || d < best.d) best = { a, d };
      }
      if (!best) return null;
      const { a, d } = best, k = a.kind, name = k.name.toLowerCase();
      const why = (() => {
        if (a.state === 'down') return null;
        if (wound && wound.a !== a) return 'Follow the one you wounded first.';
        if (!k.quarry) return `The ${name} is kept wild. Watch it; the bow stays down.`;
        if (a.young) return `A young ${name}. Let it be.`;
        if (a.hasYoung && animals.some((y) => y.mother === a)) return `A ${name} with young at foot. Let her be.`;
        if (extra && extra.tableWhy) { const w = extra.tableWhy(k.id); if (w) return `${w[0].toUpperCase()}${w.slice(1)}.`; }
        if (a.state === 'charge' && !a.bluff && d <= resp.closeRangeM * 1.5) return null;   /* a wounded animal coming at you may be stopped, close */
        if (d > (a.state === 'lying' ? resp.closeRangeM * 2 : resp.cleanRangeM)) return `The ${name} is ${Math.round(d)} m off: too far for a clean shot. Creep closer (hold Shift).`;
        if (a.state !== 'lying' && ((a.stillT || 0) < resp.stillSeconds || a.state === 'flee' || a.state === 'wounded')) return `The ${name} is moving. Let a running animal go.`;
        return null;
      })();
      return { a, d, offer: !why && a.state !== 'down', why, down: a.state === 'down' };
    }
    /**
     * A shot. Clean inside closeRangeM, and at a lying wounded animal; further
     * out, less likely the further, down to respect.cleanAtRange at the edge of
     * the clean range. `done(outcome)` is called when the arrow lands.
     */
    function loose(a, d, camera, done) {
      const resp = WL().respect;
      const p = a.state === 'lying' || a.state === 'charge' || d <= resp.closeRangeM ? 1 : 1 - (1 - resp.cleanAtRange) * ((d - resp.closeRangeM) / (resp.cleanRangeM - resp.closeRangeM));
      const outcome = rnd() < p ? 'clean' : 'wound';
      const m = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 0.9, 4), mat(THREE, '#3A2A20'));
      const from = camera.position.clone().add(new THREE.Vector3(0, -0.3, 0)), aimAt = new THREE.Vector3(a.x, a.g.position.y + a.g.userData.animal.Hh * 0.6, a.z);
      m.lookAt(aimAt); m.rotateX(Math.PI / 2);
      m.position.copy(from); scene.add(m);
      shot = { m, from, to: aimAt, t: 0, dur: Math.max(0.12, d / 45), done: () => {
        if (outcome === 'clean') {
          a.state = 'down'; a.alive = false;
          if (wound && wound.a === a) { wound = null; }
          while (marks.children.length && !wound) marks.remove(marks.children[0]);
          alarm(a, { x: from.x, z: from.z });
        } else {
          const run = resp.woundRunM[0] + rnd() * (resp.woundRunM[1] - resp.woundRunM[0]);
          const dx = a.x - from.x, dz = a.z - from.z, dd = Math.hypot(dx, dz) || 1;
          a.state = 'wounded'; a.to = { x: a.x + (dx / dd) * run + (rnd() - 0.5) * run * 0.6, z: a.z + (dz / dd) * run + (rnd() - 0.5) * run * 0.6 };
          wound = { a, trail: [] };
          alarm(a, { x: from.x, z: from.z });
        }
        done(outcome, a);
      } };
      return outcome;
    }
    /** A taken animal lying within reach of you, to be thanked and carried home. */
    function downInReach(you, reach) {
      let best = null;
      for (const a of animals) if (a.state === 'down') { const d = Math.hypot(a.x - you.x, a.z - you.z); if (d <= reach + a.g.userData.animal.L && (!best || d < best.d)) best = { a, d }; }
      return best ? best.a : null;
    }
    /** Looking quietly at an animal that has not noticed you writes it in the field book once watchSeconds have passed. Returns the kind newly watched, or null. */
    function watched(camera, dt) {
      const r = aim(camera);
      if (!r || r.d > WL().respect.watchRangeM || !['graze', 'walk'].includes(r.a.state)) { seen.clear(); return null; }
      const t = (seen.get(r.a) || 0) + dt;
      seen.clear(); seen.set(r.a, t);
      return t >= WL().respect.watchSeconds && !r.a.logged ? ((r.a.logged = true), r.a.kind) : null;
    }
    return {
      at, sync, update, aim, loose, downInReach, watched, remove, group,
      animals: () => animals, place: () => place,
      wounded: () => (wound ? wound.a : null),
      /** The wounded animal is given up: it leaves the screen, and the page makes the lost hunt's move. */
      lose: () => { const a = wound && wound.a; if (a) remove(a); return a; },
      counts: () => animals.reduce((m, a) => ((m[a.kind.id] = (m[a.kind.id] || 0) + 1), m), {}),
    };
  }

  global.Wildlife = { create, form, dieFrom };
})(typeof window !== 'undefined' ? window : globalThis);
