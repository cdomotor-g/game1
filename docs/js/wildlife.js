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
 * through a body plan (data/components.json animalModel): rounded parts in fur
 * or feathers, lit and shadowed (docs/js/bodyform.js), every size a fraction of
 * the animal's length or shoulder height.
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
 *     .aimCatch(camera, extra)  a kind that can be tamed under the crosshair: { a, d, lasso, muster, lassoWhy, musterWhy }
 *     .throwLoop(a, camera, done)  the lasso in the air; done(a) when it lands
 *     .held(a, n), .away(a)        the Table's answer: a (and n-1 of its herd) on the rope, or gone
 *     .ropes(kinds, you)           the animals on your rope, kept to the Table's list of them
 *     .pens(list)                  the animals in every pasture drawn: new stock in a halter, livestock as itself
 *   Wildlife.form(THREE, kind, young, kit)  one animal's model
 *   Wildlife.hero(THREE, kind, young, kit, look, base)  its sculpted model (glTF), or null until the file has come
 *   Wildlife.wear(THREE, kind, { male, roll, onArrive })  a grown animal for a team or a saddle: sculpted when the
 *                                file is in, else built, and onArrive(sculpted) once it comes; ?sculpt=off built
 *   Wildlife.sculptLook()        the sculpted look the address and the data ask for (null for none)
 *
 * Catching alive keeps data/husbandry.json `code` as the hunt keeps the
 * hunter's: only a kind that can be tamed, never a young animal or a mother
 * roped away from her young (muster the herd whole), only a still animal within
 * the loop's reach. The Table rolls the catch; this file throws the loop and
 * walks what was caught home behind you on the rope.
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
   *
   * Every part is rounded and lit (docs/js/bodyform.js): a body of three
   * swellings - chest, barrel, haunch - on legs that bend at the knee and the
   * hock, in fur or feathers. Every size is still a fraction of the animal's
   * own length or shoulder height from its body plan, so nothing here names an
   * animal. Without the kit (a page that did not load it) it falls back to
   * boxes, which is how it was first drawn.
   */
  function form(THREE, kind, young, kit, male) {
    const f = kind.form, P = kit.plans[f.plan], s = young ? kit.youngScale : 1;
    const L = f.length * s, Hh = f.height * s;
    const coat = young && f.stripes && f.plan === 'boar' ? f.stripes : f.coat;
    const two = f.plan === 'bird' || f.plan === 'wader';
    const BF = global.BodyForm, V = (x, y, z) => new THREE.Vector3(x, y, z);
    const hide = two ? 'feathers' : 'fur', HORN = '#A8977A', DARK = '#2A1E16';
    /* a rounded part filling a w x h x d box; a limb between two points */
    const part = (w, h, d, hex, surf) => (BF ? BF.blob(THREE, w * 1.12, h * 1.12, d * 1.12, hex, surf === undefined ? hide : surf) : box(THREE, w, h, d, hex));
    const limb = (a, b, r1, r2, hex, surf) => {
      if (BF) return BF.limb(THREE, a, b, r1, r2, hex, surf === undefined ? hide : surf);
      const m = rod(THREE, Math.max(r1, r2), a.distanceTo(b), hex), d = new THREE.Vector3().subVectors(b, a);
      m.position.copy(a).addScaledVector(d, 0.5); m.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize()); return m;
    };
    const g = new THREE.Group();
    const legH = P.legs[0] * Hh, legW = P.legs[1] * Hh;
    const bodyL = P.body[0] * L, bodyD = P.body[1] * Hh, bodyW = bodyD * (f.slender ? 0.62 : two ? 0.9 : 0.78);
    const bodyY = legH + bodyD / 2;
    const torso = new THREE.Group();
    torso.position.y = bodyY;
    if (P.hunch) torso.rotation.x = P.hunch * 0.55;
    g.add(torso);
    /* the body: a barrel, and on a four-footed animal a deeper chest before it and a haunch behind */
    torso.add(part(bodyW, bodyD, bodyL, coat));
    if (!two && BF) {
      const ch = part(bodyW * 0.98, bodyD * 1.04, bodyL * 0.5, coat); ch.position.set(0, bodyD * 0.02, bodyL * 0.27); torso.add(ch);
      const hn = part(bodyW * 0.96, bodyD * 0.98, bodyL * 0.45, coat); hn.position.set(0, bodyD * 0.04, -bodyL * 0.28); torso.add(hn);
    }
    if (f.belly) { const b = part(bodyW * 0.82, bodyD * 0.36, bodyL * 0.78, f.belly); b.position.y = -bodyD * 0.27; torso.add(b); }
    if (f.saddle) { const b = part(bodyW * 1.0, bodyD * 0.5, bodyL * 0.32, f.saddle); b.position.set(0, bodyD * 0.2, -bodyL * 0.05); torso.add(b); }
    if (f.rump) { const b = part(bodyW * 0.7, bodyD * 0.62, bodyL * 0.12, f.rump); b.position.set(0, bodyD * 0.05, -bodyL * 0.47); torso.add(b); }
    if (f.wings) { for (const sx of [-1, 1]) { const b = part(bodyW * 0.22, bodyD * 0.72, bodyL * 0.8, f.wings); b.position.set(sx * bodyW * 0.44, bodyD * 0.08, -bodyL * 0.12); torso.add(b); } }
    if (f.mane) { const b = part(bodyW * 0.45, bodyD * 0.35, bodyL * 0.48, f.mane); b.position.set(0, bodyD * 0.46, bodyL * 0.2); torso.add(b); }
    /* legs: four from the hips, or two for a bird; each bends once, forward at the knee in front, back at the hock behind */
    const legs = [];
    const spots = two ? [[-1, 0], [1, 0]] : [[-1, 1], [1, 1], [-1, -1], [1, -1]];
    const legHex = f.legs || coat, hoofed = f.plan === 'deer' || f.plan === 'goat' || f.plan === 'boar';
    for (const [sx, sz] of spots) {
      const drop = legH + (two ? bodyD * 0.1 : bodyD * 0.15);
      const hip = new THREE.Group();
      hip.position.set(sx * bodyW * (two ? 0.22 : 0.34), drop, sz * bodyL * 0.36);
      const hind = sz < 0, joint = two ? V(0, -drop * 0.5, -legW * 1.5) : hind ? V(0, -drop * 0.52, -drop * 0.13) : V(0, -drop * 0.5, drop * 0.03);
      const foot = V(0, -drop + legW * 0.4, two ? 0 : hind ? -drop * 0.03 : 0);
      if (!two) { const th = part(Math.min(bodyW * 0.42, legW * (hind ? 2.4 : 2.0)), bodyD * (hind ? 0.8 : 0.7), Math.min(bodyL * 0.3, legW * (hind ? 3.2 : 2.6)), coat); th.position.set(0, bodyD * 0.05, 0); hip.add(th); }
      hip.add(limb(V(0, -drop * 0.1, 0), joint, legW * (two ? 0.5 : 0.95), legW * (two ? 0.4 : 0.55), legHex, two ? null : undefined));
      hip.add(limb(joint, foot, legW * (two ? 0.4 : 0.5), legW * (two ? 0.35 : 0.42), legHex, two ? null : undefined));
      const ft = part(legW * (two ? 1.2 : 1.05), legW * 0.8, legW * (two ? 2.4 : 1.35), hoofed ? DARK : legHex, hoofed || two ? null : undefined);
      ft.position.copy(foot).add(V(0, -legW * 0.05, legW * 0.25)); hip.add(ft);
      g.add(hip); legs.push(hip);
    }
    /* the neck rises from the front of the body; the head sits on its end */
    const nL = P.neck[0] * L, nT = P.neck[1] * Hh, up = (P.neck[2] * Math.PI) / 180;
    const neck = new THREE.Group();
    neck.position.set(0, bodyY + bodyD * 0.25, bodyL * 0.42);
    neck.rotation.x = -up;
    g.add(neck);
    const neckHex = f.mane && f.plan !== 'goat' ? f.mane : coat;
    neck.add(limb(V(0, 0, -nT * 0.25), V(0, 0, nL), nT * 0.55, nT * 0.4, neckHex));
    const head = new THREE.Group();
    head.position.z = nL;
    head.rotation.x = up * 0.85;
    neck.add(head);
    const hL = P.head[0] * L, hD = P.head[1] * Hh, face = f.head || f.face || coat;
    const hd = part(hD * 0.8, hD, hL * 0.75, face); hd.position.z = hL * 0.2; head.add(hd);
    const mz = part(hD * 0.55, hD * 0.62, hL * 0.6, face); mz.position.set(0, -hD * 0.12, hL * 0.62); head.add(mz);
    if (P.snout) { head.add(limb(V(0, -hD * 0.1, hL * 0.55), V(0, -hD * 0.16, hL * 0.98), hD * 0.3, hD * 0.16, f.face || coat)); }
    if (f.nose) { const sn = part(hD * 0.5, hD * 0.45, hL * 0.3, coat); sn.position.set(0, -hD * 0.15, hL * 0.95); head.add(sn); }
    if (!P.beak && !f.beak) { const no = part(hD * 0.3, hD * 0.22, hD * 0.15, DARK, null); no.position.set(0, -hD * 0.16, P.snout ? hL * 1.08 : hL * 0.92); head.add(no); }
    for (const sx of [-1, 1]) { const e = part(hD * 0.13, hD * 0.13, hD * 0.13, '#120C08', BF ? 'eye' : undefined); e.position.set(sx * hD * 0.36, hD * 0.12, hL * 0.32); head.add(e); }
    if (P.beak || f.beak) {
      const bL = (P.beak ? P.beak[0] : 0.1) * L, bT = (P.beak ? P.beak[1] : 0.04) * Hh, bend = f.curved ? 0.5 : 0;
      const at = V(0, 0, hL * 0.55), tip = V(0, -Math.sin(bend) * bL, hL * 0.55 + Math.cos(bend) * bL);
      head.add(limb(at, tip, bT, bT * 0.2, f.beak || '#8C7A66', 'horn'));
    }
    if (P.ears) {
      const eW = P.ears[1] * Hh * (f.bigEars ? 1.8 : 1);
      const len = f.ears ? f.ears * s : P.ears[0] * L * (f.bigEars ? 2.4 : 1);
      for (const sx of [-1, 1]) {
        const e = part(eW, len, eW * 0.45, coat); e.position.set(sx * hD * 0.3, hD * 0.45 + len / 2, hL * 0.05); e.rotation.z = -sx * (f.plan === 'hare' ? 0.12 : 0.45); head.add(e);
        if (f.tufts) { const tf = part(eW * 0.3, len * 0.5, eW * 0.3, '#1A1714'); tf.position.set(sx * hD * 0.3 + sx * len * 0.2, hD * 0.45 + len * 1.1, hL * 0.05); head.add(tf); }
      }
    }
    /* antlers on a deer that is a stag and not a calf; horns on every adult that has them */
    if (f.antlers && male && !young) {
      const [beam, tines] = kit.antlers[f.antlers], bl = beam * L, r = Math.max(0.01, L * 0.012);
      for (const sx of [-1, 1]) {
        const a = new THREE.Group(); a.position.set(sx * hD * 0.22, hD * 0.5, hL * 0.0); a.rotation.z = -sx * 0.45; a.rotation.x = -0.35; head.add(a);
        const bend = sx * bl * 0.12;
        a.add(BF ? BF.tube(THREE, [V(0, 0, 0), V(bend * 0.6, bl * 0.4, -bl * 0.05), V(bend, bl * 0.75, 0), V(bend * 0.7, bl, bl * 0.08)], r * 1.3, r * 0.6, HORN, 'horn') : limb(V(0, 0, 0), V(0, bl, 0), r, r * 0.7, HORN));
        for (let k = 1; k <= tines; k++) {
          const tl = bl * (f.antlers === 'palmate' ? 0.35 : 0.3), y0 = (bl * k) / (tines + 1), x0 = bend * (y0 / bl);
          a.add(limb(V(x0, y0, 0), V(x0, y0 + Math.cos(0.9) * tl, Math.sin(0.9) * tl), r * 0.85, r * 0.4, HORN, 'horn'));
        }
        if (f.antlers === 'palmate') { const pl = part(0.02, bl * 0.4, bl * 0.35, HORN, 'horn'); pl.position.set(bend * 0.8, bl * 0.85, bl * 0.08); a.add(pl); }
      }
    }
    if (f.horns && !young) {
      const [hl, turn] = kit.horns[f.horns], len = hl * L, r = Math.max(0.012, L * 0.02);
      for (const sx of [-1, 1]) {
        if (f.horns === 'curl') {
          const tor = new THREE.Mesh(new THREE.TorusGeometry(len / (2 * Math.PI * turn) * 1.6, r, BF ? 10 : 4, BF ? 28 : 10, Math.PI * 2 * turn), BF ? BF.mat(THREE, '#B8A68A', 'horn') : mat(THREE, '#B8A68A'));
          tor.castShadow = true; tor.position.set(sx * hD * 0.5, hD * 0.25, 0); tor.rotation.y = Math.PI / 2; head.add(tor);
        } else {
          const h = new THREE.Group(); h.position.set(sx * hD * 0.2, hD * 0.5, hL * 0.0); head.add(h);
          const segs = 4, pts = [V(0, 0, 0)];
          let at = V(0, 0, 0), dir = new THREE.Euler(f.horns === 'lyre' ? -0.2 : -0.9, 0, -sx * (f.horns === 'lyre' ? 0.25 : 0.12));
          for (let k = 0; k < segs; k++) {
            at = at.clone().add(V(0, len / segs, 0).applyEuler(dir)); pts.push(at);
            dir = new THREE.Euler(dir.x - turn * (f.horns === 'hook' ? 1.6 : 0.5), 0, dir.z + (f.horns === 'lyre' ? sx * 0.18 : 0));
          }
          if (BF) h.add(BF.tube(THREE, pts, r, r * 0.25, '#6E6152', 'horn'));
          else for (let k = 0; k < segs; k++) h.add(limb(pts[k], pts[k + 1], r * (1 - k / (segs + 1)), r * (1 - (k + 1) / (segs + 1)), '#6E6152'));
        }
      }
    }
    /* the tail, hung at the back */
    const tl = (f.tail || P.tail[0]) * L, tt = P.tail[1] * Hh;
    const tail = new THREE.Group(); tail.position.set(0, bodyY + bodyD * 0.2, -bodyL / 2); tail.rotation.x = two ? 0.15 : -(f.plan === 'canid' || f.plan === 'cat' ? 0.55 : f.plan === 'hare' || f.plan === 'deer' || f.plan === 'goat' ? -0.3 : 0.9);   /* hung down; a scut or a deer's flag held up */ g.add(tail);
    const tb = part(tt, tt, tl, coat); tb.position.z = -tl / 2; tail.add(tb);
    if (f.rings || f.plan === 'canid') { const tip = part(tt * 1.05, tt * 1.05, tl * 0.25, f.rings ? '#2A2622' : f.belly || coat); tip.position.z = -tl * 0.92; tail.add(tip); }
    g.userData.animal = { legs, neck, head, tail, up, L, Hh, legH };
    return g;
  }


  /* ------------------------------------------------------------ sculpted bodies */

  /**
   * A sculpted body is an animated model (a binary glTF, docs/world/models/animals/<model id>.glb, made by tools/build-animals.mjs
   * from the CC0 Quaternius set) worn in place of the built one. Which kind wears
   * which is `hero` on the species (data/wildlife.json) or on the kind of livestock
   * (data/husbandry.json stock): one model id, a list the animal's own die picks
   * from, or { male, female, young }. How to size, paint, dress and animate each file
   * is components.json animalModel.heroes. It is on unless the address says
   * ?sculpt=off (and ?sculpt=cartoon shows the file's own colours); a file not yet
   * fetched, or a page without the loader, draws the built animal meanwhile.
   */
  const heroes = new Map();   // model id -> { ready, root, clips, size, wait }
  function loadHero(THREE, id, base, H, cb) {
    const m = H && H.models[id];
    if (!m || !THREE.GLTFLoader) return null;
    let slot = heroes.get(id);
    if (!slot) {
      slot = { ready: false, wait: [] };
      heroes.set(id, slot);
      new THREE.GLTFLoader().load(base + id + '.glb', (gltf) => {
        const sz = new THREE.Box3().setFromObject(gltf.scene).getSize(new THREE.Vector3());
        global.BodyForm.sculpted(THREE, gltf.scene);
        Object.assign(slot, { root: gltf.scene, clips: gltf.animations, size: sz, ready: true });
        const w = slot.wait; slot.wait = []; for (const f of w) f();
      }, undefined, () => { slot.failed = true; slot.wait = []; });
    }
    if (cb && !slot.failed) { if (slot.ready) setTimeout(cb, 0); else if (!slot.wait.includes(cb)) slot.wait.push(cb); }
    return slot;
  }

  /** Which model this animal wears: `hero` is an id, a list its own die picks from, or { male, female, young }. */
  function heroPick(hero, young, male, roll) {
    let v = hero;
    if (v && typeof v === 'object' && !Array.isArray(v)) v = young ? (v.young || v.female) : male ? (v.male || v.female) : (v.female || v.male);
    if (Array.isArray(v)) v = v[Math.floor((roll || 0) * v.length) % v.length];
    return v || null;
  }

  /* one texture-coordinate pass per geometry, at the true size of the first animal to wear it */
  function layUV(THREE, geo, sp, scale) {
    if (geo.attributes.uv || !geo.attributes.normal) return;
    const P = geo.attributes.position, N = geo.attributes.normal, uv = new Float32Array(P.count * 2);
    const ru = 1 / (sp.tileM * sp.repeat[0]), rv = 1 / (sp.tileM * sp.repeat[1]);
    for (let i = 0; i < P.count; i++) {
      const ax = Math.abs(N.getX(i)), ay = Math.abs(N.getY(i)), az = Math.abs(N.getZ(i)), x = P.getX(i) * scale, y = P.getY(i) * scale, z = P.getZ(i) * scale;
      let u, v;
      if (ax >= ay && ax >= az) { u = z; v = y; } else if (az >= ay) { u = x; v = y; } else { u = x; v = z; }
      uv[i * 2] = u * ru; uv[i * 2 + 1] = v * rv;
    }
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  }

  /**
   * Dress a clone of the sculpted body. `cartoon` keeps the file's own colours.
   * `fur` paints each of the file's colours the animal's own (the model's `paint`
   * names which of the form's colours a material takes) and lays the drawn fur on
   * it, except the eyes, hooves, horns and the like that `plain` names. A body we
   * made in Blender (`ownLook`, tools/blender/monsters) keeps its own baked atlas and
   * materials whatever the look: it is shadowed and nothing else.
   */
  const heroMats = new Map();
  function dressHero(THREE, root, id, m, H, f, look, scale) {
    const BF = global.BodyForm, spec = global.GameData.raw.components.bodySurfaces;
    const plain = (name) => (H.plain || []).some((w) => name.includes(w)) || (m.plain || []).includes(name);
    root.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true; o.userData.wild = true;
      if (look !== 'fur' || !BF || m.ownLook) return;
      const sp = spec[m.surface || 'fur'] || spec.fur;
      layUV(THREE, o.geometry, sp, scale);
      const dress = (orig) => {
        const hex = (m.paint && f[m.paint[orig.name]]) || null, bare = plain(orig.name);
        const key = `${id}|${orig.name}|${hex || ''}`;
        if (heroMats.has(key)) return heroMats.get(key);
        const nm = orig.clone();
        if (!bare) {
          const base = BF.mat(THREE, '#ffffff', m.surface || 'fur');
          if (hex) nm.color.set(hex); else nm.color.copy(orig.color);
          nm.color.multiply(base.color); nm.map = base.map; nm.bumpMap = base.bumpMap; nm.bumpScale = base.bumpScale; nm.roughness = base.roughness;
        } else if (hex) nm.color.set(hex);
        nm.needsUpdate = true;
        heroMats.set(key, nm);
        return nm;
      };
      o.material = Array.isArray(o.material) ? o.material.map(dress) : dress(o.material);
    });
  }

  /**
   * One animal in its sculpted body, standing on y = 0 facing +z, or null while
   * the file has not come (`cb` is called when it does). `kind` is a species or a
   * kind of livestock: { form, hero }.
   */
  function heroForm(THREE, kind, young, kit, look, base, male, roll, cb) {
    const H = kit.heroes, id = H && look && heroPick(kind.hero, young, male, roll), m = id && H.models[id];
    if (!m) return null;
    const slot = loadHero(THREE, id, base, H, cb);
    if (!slot || !slot.ready) return null;
    const f = kind.form, P = kit.plans[f.plan], s = young ? kit.youngScale : 1;
    /* sized off the form's length (less a long tail, bodyShare), or off its height for a file whose build is stockier than the plan's (`fit: height`) */
    const scale = m.fit === 'height' ? (f.height * s) / slot.size.y : (f.length * s * H.lengthFactor) / (slot.size.z * (m.bodyShare || 1));
    const root = global.BodyForm.oneSkeleton(THREE.SkeletonUtils.clone(slot.root));
    root.scale.setScalar(scale);
    dressHero(THREE, root, id, m, H, f, look, scale);
    const g = new THREE.Group(); g.add(root);
    const clips = Object.assign({}, H.clips, m.clips || {});
    const mixer = new THREE.AnimationMixer(root), act = {};
    for (const [name, clip] of Object.entries(clips)) { const c = THREE.AnimationClip.findByName(slot.clips, clip); if (c) act[name] = mixer.clipAction(c); }
    if (act.down) { act.down.setLoop(THREE.LoopOnce); act.down.clampWhenFinished = true; }
    /* the head is the model's own head bone, so a halter goes where a halter goes */
    let head = null;
    root.traverse((o) => { if (!head && o.isBone && o.name === 'Head') head = o; });
    const holder = new THREE.Object3D(); holder.scale.setScalar(1 / scale);
    if (head) head.add(holder); else g.add(holder);
    const dummy = () => new THREE.Object3D();
    g.userData.animal = { legs: [], neck: dummy(), head: holder, tail: dummy(), up: 0, L: f.length * s, Hh: f.height * s, legH: P.legs[0] * f.height * s, hero: { mixer, act, cur: null, id } };
    return g;
  }

  /** The sculpted look the address asks for (?sculpt=off or built: none; cartoon; fur), else the data's own. */
  function sculptLook() {
    const q = global.location && global.location.search ? new URLSearchParams(global.location.search).get('sculpt') : null;
    if (q === 'off' || q === 'built') return null;
    if (q === 'cartoon' || q === 'fur') return q;
    return ((global.GameData.raw.components.animalModel.heroes || {}).look) || null;
  }

  /**
   * One grown animal of `kind` ({ id, form, hero }) for something other than the
   * wild or a pasture - a horse in the shafts, the horse you ride: its sculpted
   * body when the kind has one and the file is in, else built. When the built one
   * is given and the file comes later, `o.onArrive(sculpted)` is called once with
   * the sculpted body for the caller to swap in. o: { male, roll, base, onArrive }.
   */
  function wear(THREE, kind, o) {
    const opt = o || {}, kit = global.GameData.raw.components.animalModel, look = sculptLook(), base = opt.base || 'models/animals/';
    const male = !!opt.male, roll = opt.roll || 0;
    if (!kind.hero || !look) return form(THREE, kind, false, kit, male);
    let built = null;
    const later = () => {
      if (!built || !opt.onArrive) return;
      const h = heroForm(THREE, kind, false, kit, look, base, male, roll);
      built = null;
      if (h) opt.onArrive(h);
    };
    const h = heroForm(THREE, kind, false, kit, look, base, male, roll, later);
    if (h) return h;
    built = form(THREE, kind, false, kit, male);
    return built;
  }

  /** Choose the clip for what the animal is doing (or `a.want`, a clip the caller names), fade to it, and step the mixer. */
  function poseHero(A, a, grazing, dt, kit) {
    const h = A.hero, H = kit.heroes, gait = kit.gait;
    const want = a.want && a.speed > 0.05 ? a.want : a.state === 'down' ? 'down' : a.speed > 0.05 ? (a.speed > H.runAboveMps ? 'run' : 'walk') : grazing ? 'graze' : 'idle';
    const next = h.act[want] || h.act.idle;
    if (next && h.cur !== next) {
      next.reset().setEffectiveWeight(1).fadeIn(H.fadeS).play();
      if (h.cur) h.cur.fadeOut(H.fadeS);
      h.cur = next;
    }
    if (a.speed > 0.05 && h.cur) {
      /* one cycle per stride the plain gait takes, so the feet keep to the ground */
      const run = want === 'run', cycles = a.speed / (gait.strideM * A.L * (run ? H.strideRun : 1));
      h.cur.timeScale = Math.max(0.3, cycles * h.cur.getClip().duration);
    } else if (h.cur) h.cur.timeScale = 1;
    h.mixer.update(dt);
  }

  /* ------------------------------------------------------------ the keeper */

  function create(THREE, scene, opts) {
    const o = opts || {};
    const D = () => global.GameData.raw;
    const base = o.heroBase || 'models/animals/';
    /* the sculpted look: the address's (o.hero, null for none), else the data's own */
    const look = () => (o.hero !== undefined ? o.hero : ((D().components.animalModel.heroes || {}).look || null));
    const WL = () => D().wildlife, kit = () => D().components.animalModel;
    const group = new THREE.Group();
    group.name = 'wildlife';
    scene.add(group);
    const marks = new THREE.Group();
    scene.add(marks);
    let look1 = Math.random;   // a die of its own for which body an animal wears, so wearing one moves no animal
    let animals = [], key = null, place = null, R = 42, plots = [], ground = null, terrainAt = null, rnd = Math.random;
    let shot = null;          // the arrow in the air
    let wound = null;         // the animal wounded and not yet found: { a, trail: [] }
    const seen = new Map();   // animal -> seconds looked at, for the field book
    const kind = (id) => WL().species.find((x) => x.id === id);
    const HB = () => D().husbandry;
    const tameKind = (id) => !!(HB() && HB().kinds.some((k) => k.id === id));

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

    /** An animal's body: its sculpted one when the kind has one and the file is in, else built (and swapped when the file comes). */
    function body(k, young, male, roll) {
      const g = (k.hero && heroForm(THREE, k, young, kit(), look(), base, male, roll, heroArrived)) || form(THREE, k, young, kit(), male);
      g.traverse((m) => { if (m.isMesh) m.userData.wild = true; });
      return g;
    }
    function add(k, at, young, mother, herd, male) {
      const roll = look1(), g = body(k, young, male, roll);
      group.add(g);
      const a = { kind: k, g, x: at.x, z: at.z, yaw: rnd() * Math.PI * 2, state: 'graze', t: 1 + rnd() * 5, to: null, young, mother, herd, male: !!male, roll, phase: rnd() * 10, speed: 0, alive: true, look: 0 };
      g.position.set(a.x, 0, a.z);
      animals.push(a);
      return a;
    }
    /** A sculpted file has come in: every animal (and every penned one) waiting on it puts it on. */
    function heroArrived() {
      const swap = (x, k, young, male, grp) => {
        if (!k.hero || x.g.userData.animal.hero) return;
        const g = heroForm(THREE, k, young, kit(), look(), base, male, x.roll);
        if (!g) return;
        g.traverse((m) => { if (m.isMesh) m.userData.wild = true; });
        g.position.copy(x.g.position); g.rotation.copy(x.g.rotation);
        grp.remove(x.g); grp.add(g); x.g = g;
        if (x.halter) halter(g);
      };
      for (const a of animals) swap(a, a.kind, a.young, a.male, group);
      for (const x of penned.values()) swap(x, x.kind, false, x.male, penGroup);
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
      rnd = dieFrom(k); look1 = dieFrom(`${k}|body`);
      const covers = ground ? ground.covers : null;
      terrainAt = ground ? (x, z) => { const c = covers[ground.coverAt(x, z)]; return c ? c.terrain || null : null; } : (ox.terrainAt || null);
      clear();
      for (const [id, n] of Object.entries(ox.counts || {})) { const kd = kind(id); if (kd && n > 0) standKind(kd, n); }
    }
    /** The table's counts moved: a taken head leaves (the one lying down first), a grown-back one walks in from the edge. */
    function sync(counts) {
      for (const [id, n] of Object.entries(counts || {})) {
        const k = kind(id); if (!k) continue;
        const mine = animals.filter((a) => a.kind.id === id && !a.led);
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
      if (a.state === 'led') { a.x = nx; a.z = nz; a.speed = speed; return false; }   /* on the rope it goes where you go, into the town and through the gate */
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
      for (const b of animals) if (b !== a && b.alive && !b.led && b.state !== 'down' && b.state !== 'wounded' && b.state !== 'lying' && (b.herd === a.herd || b.mother === a) && Math.hypot(b.x - a.x, b.z - a.z) < 30) flee(b, you);
    }
    function flee(a, you) {
      if (a.state === 'flee' || a.state === 'down' || a.state === 'wounded' || a.state === 'lying' || a.state === 'charge' || a.state === 'led') return;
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
          case 'led': {
            /* in file behind you: the first on the rope follows you, each of the rest the one before it */
            const line = animals.filter((x) => x.led), at = line.indexOf(a), lead = at > 0 ? line[at - 1] : you;
            const gap = (HB() && HB().code.leadGapM) || 2.4, dl = Math.hypot(lead.x - a.x, lead.z - a.z);
            if (dl > gap) go(a, lead.x, lead.z, Math.min(a.kind.runSpeed * 0.6, Math.max(1.2, (dl - gap) * 2.5)), dt); else a.speed = 0;
            break;
          }
          default: break;
        }
        a.stillT = a.speed > 0.05 ? 0 : (a.stillT || 0) + dt;
        /* place and pose */
        const y = H(a.x, a.z);
        const swim = a.kind.swims && terrainAt && /water/.test(terrainAt(a.x, a.z) || '');
        a.g.position.set(a.x, swim ? y + 0.9 : y, a.z);
        a.g.rotation.y = a.yaw;
        const A = a.g.userData.animal, gait = kit().gait;
        if (A.hero) {
          /* a sculpted body plays its own clips; the ones too far to see the difference stand as they were */
          const grazing = a.state === 'graze' && a.speed < 0.05 && Math.sin(a.phase + a.t) > -0.3;
          if (a.state === 'lying') a.g.position.y = y - A.legH * 0.7;
          if (!(a.speed > 0.05)) a.phase += dt * 0.2;
          const far = ctx && ctx.you ? Math.hypot(a.x - ctx.you.x, a.z - ctx.you.z) > kit().heroes.animateWithinM : false;
          if (!far || a.state === 'down') poseHero(A, a, grazing, dt, kit());
          continue;
        }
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
      /* the lasso in the air, the rope home, and the pastures */
      if (loop) {
        loop.t += dt;
        const f = Math.min(1, loop.t / loop.dur);
        loop.m.position.lerpVectors(loop.from, loop.to, f); loop.m.position.y += Math.sin(f * Math.PI) * 1.2;
        loop.m.rotation.z += dt * 9;
        if (f >= 1) loop.done();
      }
      drawRope(you, H);
      updatePens(dt, H);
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
        if (a.led) continue;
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
    /* ---- caught alive: the lasso, the muster, the rope home, the pasture (data/husbandry.json) */
    let loop = null;   // the lasso in the air
    let focus = null;  // the animal last thrown at or mustered: what the Table catches is it and its herd
    const rope = new THREE.LineSegments(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: kit().pen ? kit().pen.rope : '#8C6A3E' }));
    rope.frustumCulled = false;
    scene.add(rope);
    /**
     * A kind that can be tamed under the crosshair, within a muster's reach.
     * `extra.tableWhy(id, mode)` is the Table's say ('one' or 'herd'): the count,
     * the lasso, the pasture, its room, a horse, the hours. Returns null when what
     * is aimed at is not a kind that can be tamed - the hunt's aim speaks then.
     */
    function aimCatch(camera, extra) {
      const C = HB() && HB().code, resp = WL().respect;
      if (!C) return null;
      camera.getWorldDirection(ahead);
      let best = null;
      for (const a of animals) {
        if (a.led || a.state === 'down') continue;
        to.set(a.x - camera.position.x, a.g.position.y + a.g.userData.animal.Hh * 0.6 - camera.position.y, a.z - camera.position.z);
        const d = to.length(); if (d > C.musterRangeM) continue;
        if ((ahead.angleTo(to) * 180) / Math.PI > Math.max(3, Math.atan2(a.g.userData.animal.L * 0.7, d) * 180 / Math.PI)) continue;
        if (!best || d < best.d) best = { a, d };
      }
      if (!best || !tameKind(best.a.kind.id)) return null;
      const { a, d } = best, nm = a.kind.name.toLowerCase(), say = (w) => (w ? `${w[0].toUpperCase()}${w.slice(1)}${/[.!]$/.test(w) ? '' : '.'}` : null);
      if (loop) return { a, d, lasso: false, muster: false, lassoWhy: 'The loop is in the air.', musterWhy: 'The loop is in the air.' };
      if (wound) return { a, d, lasso: false, muster: false, lassoWhy: 'Follow the one you wounded first.', musterWhy: 'Follow the one you wounded first.' };
      const still = (a.stillT || 0) >= resp.stillSeconds && (a.state === 'graze' || a.state === 'alert' || a.state === 'walk');
      const lassoWhy = a.young ? `A young ${nm}: never rope one away from its mother.`
        : a.hasYoung && animals.some((y) => y.mother === a && !y.led) ? `A ${nm} with young at foot: muster the herd whole, or let her be.`
        : d > C.lassoRangeM ? `The ${nm} is ${Math.round(d)} m off: creep within ${C.lassoRangeM} m to throw (hold Shift).`
        : d < C.lassoCloseM ? `Too close: the ${nm} shies from you. Step back a pace.`
        : !still ? `The ${nm} is moving: wait for it to stand.`
        : say(extra && extra.tableWhy ? extra.tableWhy(a.kind.id, 'one') : null);
      const musterWhy = a.state === 'flee' ? `The ${nm} herd is running: let it settle.` : say(extra && extra.tableWhy ? extra.tableWhy(a.kind.id, 'herd') : null);
      return { a, d, lasso: !lassoWhy, muster: !musterWhy, lassoWhy, musterWhy };
    }
    /** The lasso thrown: a loop of rope flies from you to the animal; done(a) when it lands, and the Table says whether it holds. */
    function throwLoop(a, camera, done) {
      const C = HB().code;
      const m = new THREE.Mesh(new THREE.TorusGeometry(0.45, 0.03, 4, 14), mat(THREE, kit().pen ? kit().pen.rope : '#8C6A3E'));
      const from = camera.position.clone().add(new THREE.Vector3(0, -0.2, 0)), at = new THREE.Vector3(a.x, a.g.position.y + a.g.userData.animal.Hh * 0.95, a.z);
      m.position.copy(from); m.rotation.x = Math.PI / 2; scene.add(m);
      focus = a;
      loop = { m, from, to: at, t: 0, dur: Math.max(0.2, C.throwSeconds), done: () => { scene.remove(m); loop = null; done(a); } };
    }
    /** The Table held it: `a` and (n - 1) more of its herd, nearest first, go on the rope behind you. */
    function held(a, n) {
      const near = animals.filter((b) => b !== a && !b.led && b.kind === a.kind && b.state !== 'down').sort((p, q) => (q.herd === a.herd) - (p.herd === a.herd) || Math.hypot(p.x - a.x, p.z - a.z) - Math.hypot(q.x - a.x, q.z - a.z));
      for (const b of [a, ...near].slice(0, Math.max(1, n || 1))) { b.led = true; b.state = 'led'; b.to = null; b.mother = null; }
    }
    /** The Table did not: the animal, and its herd, are away. */
    function away(a, you) { flee(a, you); alarm(a, you); }
    /** Keep the animals on your rope to the Table's list of their kinds: penned or let go leave it, and one the Table has that the view lost walks up beside you. */
    function ropes(kinds, you) {
      const want = {};
      for (const id of kinds || []) want[id] = (want[id] || 0) + 1;
      const have = {};
      for (const a of animals.filter((x) => x.led)) {
        have[a.kind.id] = (have[a.kind.id] || 0) + 1;
        if (have[a.kind.id] > (want[a.kind.id] || 0)) { remove(a); have[a.kind.id] -= 1; }
      }
      for (const [id, n] of Object.entries(want)) {
        const k = kind(id); if (!k) continue;
        /* the animal the loop was thrown at, and its herd, nearest first; only when none is standing does one walk up beside you */
        const f = focus && focus.kind === k && !focus.led && animals.includes(focus) ? focus : null;
        const free = animals.filter((b) => b.kind === k && !b.led && b.state !== 'down' && b.state !== 'wounded' && b.state !== 'lying')
          .sort((p, q) => (q === f) - (p === f) || (f ? (q.herd === f.herd) - (p.herd === f.herd) : 0) || Math.hypot(p.x - (f || you).x, p.z - (f || you).z) - Math.hypot(q.x - (f || you).x, q.z - (f || you).z));
        for (let i = have[id] || 0; i < n; i++) {
          const b = (f && free.shift()) || add(k, { x: you.x + 1.5 + i, z: you.z + 1.5 }, false, null, { id: 'rope', x: you.x, z: you.z }, rnd() < 0.5);
          b.led = true; b.state = 'led'; b.to = null; b.mother = null;
        }
      }
    }
    function drawRope(you, H) {
      const line = animals.filter((x) => x.led), pts = [];
      let from = new THREE.Vector3(you.x, H(you.x, you.z) + 1.0, you.z);
      for (const a of line) {
        const A = a.g.userData.animal, to3 = new THREE.Vector3(a.x + Math.sin(a.yaw) * A.L * 0.55, a.g.position.y + A.Hh * 0.85, a.z + Math.cos(a.yaw) * A.L * 0.55);
        pts.push(from.x, from.y, from.z, to3.x, to3.y, to3.z);
        from = new THREE.Vector3(a.x - Math.sin(a.yaw) * A.L * 0.4, a.g.position.y + A.Hh * 0.7, a.z - Math.cos(a.yaw) * A.L * 0.4);
      }
      rope.geometry.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
      rope.geometry.computeBoundingSphere();
      rope.visible = pts.length > 0;
    }

    /*
     * The pastures: every pasture drawn holds what its town keeps - new stock as
     * the wild kind it was caught as, in a halter, and livestock as itself
     * (husbandry.json stock) - each grazing inside the pasture's own fence and
     * walking to another spot inside it now and then. `list` is
     * [{ key, toWorld(lx, lz) -> {x, z}, inside(lx, lz), beasts: [{ id, form, halter }] }];
     * an animal already standing in a pen keeps its place when the view is redrawn.
     */
    const penGroup = new THREE.Group(); penGroup.name = 'pens'; scene.add(penGroup);
    let penned = new Map();
    /** New stock wears a halter on its head (a built head, or the sculpted body's own head bone). */
    function halter(g) {
      const A = g.userData.animal, hd = A.head, s = A.Hh * 0.17, P = kit().pen;
      if (A.hero) {
        /* a noseband round the sculpted muzzle: the head bone runs down the nose, so the band rings it there */
        const n = P.sculptHalter, h = new THREE.Mesh(new THREE.TorusGeometry(A.Hh * n.radius, A.Hh * n.band, 6, 18), mat(THREE, P.halter));
        h.rotation.x = Math.PI / 2; h.position.set(0, A.Hh * n.along, 0); hd.add(h); return;
      }
      const h = box(THREE, s * 1.6, s * 0.35, s * 1.8, P.halter); h.position.set(0, -s * 0.1, A.L * 0.06); hd.add(h);
    }
    function penSpot(p) {
      for (let tries = 0; tries < 60; tries++) {
        const lx = (rnd() - 0.5) * p.span[0] + p.mid[0], lz = (rnd() - 0.5) * p.span[1] + p.mid[1];
        if (p.inside(lx, lz)) return { lx, lz };
      }
      return { lx: p.mid[0], lz: p.mid[1] };
    }
    function pens(list) {
      const keep = new Map();
      for (const p of list || []) {
        p.beasts.forEach((b, n) => {
          const key = `${p.key}|${n}|${b.id}|${b.halter ? 'h' : ''}`;
          let x = penned.get(key);
          if (!x) {
            const kind = { form: b.form, hero: b.hero }, male = rnd() < 0.3, roll = look1();
            const g = body(kind, false, male, roll);
            if (b.halter) halter(g);
            penGroup.add(g);
            const sp = penSpot(p);
            x = { g, p, kind, male, roll, halter: !!b.halter, lx: sp.lx, lz: sp.lz, yaw: rnd() * Math.PI * 2, t: rnd() * 6, to: null, phase: rnd() * 10 };
          }
          x.p = p;
          if (!p.inside(x.lx, x.lz)) { const sp = penSpot(p); x.lx = sp.lx; x.lz = sp.lz; }
          keep.set(key, x);
        });
      }
      for (const [key, x] of penned) if (!keep.has(key)) penGroup.remove(x.g);
      penned = keep;
    }
    function updatePens(dt, H) {
      const P = kit().pen;
      for (const x of penned.values()) {
        x.t -= dt;
        const A = x.g.userData.animal;
        let speed = 0;
        if (x.to) {
          const dx = x.to.lx - x.lx, dz = x.to.lz - x.lz, d = Math.hypot(dx, dz);
          if (d < 0.15) { x.to = null; x.t = 10 * (P.graze[0] + rnd() * (P.graze[1] - P.graze[0])); }
          else { const st = Math.min(d, P.walkM * dt); x.lx += (dx / d) * st; x.lz += (dz / d) * st; speed = P.walkM; x.yaw = Math.atan2(dx, dz); }
        } else if (x.t <= 0) x.to = penSpot(x.p);
        const w = x.p.toWorld(x.lx, x.lz), wy = x.p.toWorld(x.lx + Math.sin(x.yaw), x.lz + Math.cos(x.yaw));
        x.g.position.set(w.x, H(w.x, w.z), w.z);
        x.g.rotation.y = Math.atan2(wy.x - w.x, wy.z - w.z);
        if (A.hero) { poseHero(A, { state: 'graze', speed }, speed === 0, dt, kit()); continue; }
        x.phase += speed > 0 ? (speed * dt) / Math.max(0.2, kit().gait.strideM * A.L) : dt * 0.2;
        const sw = speed > 0 ? Math.sin(x.phase * Math.PI * 2) * (kit().gait.swingDeg * Math.PI / 180) * 0.4 : 0;
        A.legs.forEach((l, i) => { l.rotation.x = (i === 0 || i === 3 ? 1 : -1) * sw; });
        const want = speed > 0 ? -A.up : -A.up + (kit().gait.grazeDipDeg * Math.PI / 180) + A.up * 0.6;
        A.neck.rotation.x += (want - A.neck.rotation.x) * Math.min(1, dt * 2);
      }
    }

    return {
      aimCatch, throwLoop, held, away, ropes, pens, focus: (a) => { focus = a; }, penned: () => [...penned.values()].length, penGroup,
      led: () => animals.filter((a) => a.led),
      at, sync, update, aim, loose, downInReach, watched, remove, group,
      animals: () => animals, place: () => place,
      wounded: () => (wound ? wound.a : null),
      /** The wounded animal is given up: it leaves the screen, and the page makes the lost hunt's move. */
      lose: () => { const a = wound && wound.a; if (a) remove(a); return a; },
      counts: () => animals.filter((a) => !a.led).reduce((m, a) => ((m[a.kind.id] = (m[a.kind.id] || 0) + 1), m), {}),
    };
  }

  global.Wildlife = { create, form, dieFrom, hero: heroForm, loadHero, poseHero, wear, sculptLook };
})(typeof window !== 'undefined' ? window : globalThis);
