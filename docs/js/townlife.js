/*
 * game1 town life - the town seen working (Good to great 2.1, 2.5, 2.6;
 * stream Living Town). Beside docs/js/world.js, which mounts it.
 *
 * NOTHING HERE IS A RULE, AND NOTHING HERE DECIDES ANYTHING. The table
 * (docs/js/table.js) has settled every move before this file hears of it;
 * this file shows what it settled:
 *
 *   - PEOPLE. Your workers, one figure for every worker at home, built the way
 *     an animal is (docs/js/bodyform.js): rounded, lit parts from a body plan
 *     (components.json personModel) and the people's own body (peoples.json
 *     form), in the people's own colour (palette.json peoples). When the table
 *     spends hours on a job, the hours are taken off the workers' own dice in
 *     turn - the die a worker rolled is the hours that worker has - and those
 *     workers walk to where the job is done and are seen doing it, with the
 *     hours they have left over their heads. A town short of tonight's food,
 *     or with unrest, stands about slumped; at the riot line it shakes a fist.
 *     Your trader and the other players are people too, wearing their
 *     people's colour as a cloak.
 *   - PILES. The town's stock in piles round the middle of its hex, one piece
 *     for every unit held: they grow and shrink with the stockpile.
 *   - A SITE going up in stages inside its scaffolding, and a SOWN CROP grown
 *     to the share of its rounds gone.
 *   - A POP and a SOUND where a move was made: the goods it gave, the coin a
 *     sale made.
 *   - THE DICE. The labour dice each morning and the market dice at night,
 *     tumbling in a tray and landing on the faces the table rolled. The seed
 *     decides; the tumble only shows it.
 *
 *   TownLife.person(THREE, opts)         one person as a model, facing +z
 *   TownLife.animate(group, state, dt)   walk, work, slump, carry
 *   TownLife.extras()                    the mixed people of a crowd, or null while they are switched off
 *   TownLife.crew(THREE, parent, opts)   a town's workers: .sync(), .did(), .update()
 *   TownLife.piles(THREE, town, at)      a town's stock as piles
 *   TownLife.field(THREE, crop)          a sown crop as a bed of plants
 *   TownLife.scaffold(THREE, box, frac)  the poles round a building going up
 *   TownLife.pop(THREE, parent, text, at, good)
 *   TownLife.tray(THREE)                 the dice tray: .morning(), .night(), .render()
 *   TownLife.allocate(hours, used, h)    which workers' hours a job took (pure)
 *   TownLife.motionOf(action)            how a move is seen done (pure)
 *   TownLife.paths(towns, road, opt)     the ways people have worn between buildings (pure)
 */
(function (global) {
  'use strict';

  const D = () => global.GameData;
  const raw = () => D().raw;
  const PM = () => raw().components.personModel;
  const TL = () => raw().components.townLife;

  /** A colour from a palette path ('inks.slate', 'ink.tints.70', 'paper.foxing') or a hex. */
  function paint(path) {
    if (!path) return '#888888';
    if (path[0] === '#') return path;
    let o = raw().palette;
    for (const k of String(path).split('.')) o = o && o[k];
    return (o && (o.hex || o.wash)) || '#888888';
  }

  /* ------------------------------------------------------------ pure: what a move took, and how it is seen */

  /**
   * Which workers' hours a job of `h` hours took: from the first worker with
   * hours left, then the next. `hours` is each worker's die, `used` what each
   * has spent already today (changed in place). Returns [{ k, h }].
   */
  function allocate(hours, used, h) {
    const out = [];
    let left = h;
    for (let k = 0; k < hours.length && left > 1e-9; k++) {
      const free = Math.max(0, hours[k] - used[k]);
      if (free <= 0) continue;
      const take = Math.min(free, left);
      used[k] += take; left -= take;
      out.push({ k, h: take });
    }
    /* hours the dice do not cover (a flat bonus, a card) still came from someone: the first worker */
    if (left > 1e-9 && hours.length) { used[0] += left; if (out[0] && out[0].k === 0) out[0].h += left; else out.unshift({ k: 0, h: left }); }
    return out;
  }

  /** How a move is seen done: its tool's motion, else its recipe category's, else the move's own (components.json personModel). */
  function motionOf(action) {
    const pm = PM();
    if (!action) return 'build';
    if (action.kind === 'job') {
      const r = D().byId.recipe.get(action.id);
      const tool = r && r.tool && D().byId.tool && D().byId.tool.get(r.tool);
      if (tool && tool.motion) return tool.motion;
      return (r && pm.categoryMotion[r.category]) || 'craft';
    }
    return pm.actionMotion[action.kind] || 'build';
  }

  /* ------------------------------------------------------------ drawing a person */

  const mats = new Map();
  function mat(THREE, hex) {
    if (!mats.has(hex)) mats.set(hex, new THREE.MeshLambertMaterial({ color: hex, flatShading: true }));
    return mats.get(hex);
  }
  const geos = new Map();
  function boxGeo(THREE, w, h, d) {
    const key = `b${w.toFixed(3)}|${h.toFixed(3)}|${d.toFixed(3)}`;
    if (!geos.has(key)) geos.set(key, new THREE.BoxGeometry(Math.max(0.005, w), Math.max(0.005, h), Math.max(0.005, d)));
    return geos.get(key);
  }
  const box = (THREE, w, h, d, hex) => new THREE.Mesh(boxGeo(THREE, w, h, d), mat(THREE, hex));
  function cone(THREE, r, h, hex, sides) { return new THREE.Mesh(new THREE.ConeGeometry(Math.max(0.004, r), Math.max(0.01, h), sides || 6), mat(THREE, hex)); }
  function rod(THREE, r, h, hex) { return new THREE.Mesh(new THREE.CylinderGeometry(r, r, h, 6), mat(THREE, hex)); }

  /** What is held in the right hand: drawn from a few parts, never downloaded. Hangs from the hand; its haft points forward. */
  function heldThing(THREE, what, H) {
    const g = new THREE.Group();
    const wood = paint('ink.tints.55'), iron = paint('ink.tints.70'), s = H / 1.7;
    if (what === 'axe' || what === 'hammer' || what === 'spade' || what === 'blade') {
      const len = (what === 'blade' ? 0.28 : what === 'hammer' ? 0.42 : 0.8) * s;
      const haft = rod(THREE, 0.018 * s, len, wood); haft.rotation.x = Math.PI / 2; haft.position.z = len / 2 - 0.05 * s; g.add(haft);
      let head;
      if (what === 'axe') { head = box(THREE, 0.03 * s, 0.16 * s, 0.11 * s, iron); head.position.set(0, -0.05 * s, len - 0.08 * s); }
      else if (what === 'hammer') { head = box(THREE, 0.06 * s, 0.06 * s, 0.13 * s, iron); head.rotation.x = Math.PI / 2; head.position.set(0, 0, len - 0.03 * s); }
      else if (what === 'spade') { head = box(THREE, 0.17 * s, 0.02 * s, 0.2 * s, iron); head.position.set(0, 0, len + 0.06 * s); }
      else { head = box(THREE, 0.012 * s, 0.035 * s, 0.2 * s, paint('ink.tints.25')); head.position.set(0, 0, len + 0.08 * s); }
      g.add(head);
    } else if (what === 'staff') {
      /* a walking staff stands up through the hand: 0.9 below the grip and 0.95 above, as the modelled one does */
      const staff = rod(THREE, 0.02 * s, 1.85 * s, wood); staff.position.y = 0.025 * s; g.add(staff);
    }
    return g;
  }

  /**
   * One person as a model, facing +z, standing on y = 0.
   * opts: { people: id, role: 'worker' | 'leader', seed }
   * userData.person holds the parts that move.
   *
   * Rounded and lit (docs/js/bodyform.js), the way the animals are: legs that
   * bend at the knee, arms at the elbow, a face with a nose, eyes, brows and a
   * mouth, hair on top, clothes in cloth and boots in leather. A leader wears
   * their people's colour as a cloak hung from the shoulders and a felt hat.
   * Without the kit it falls back to boxes, which is how it was first drawn.
   */
  function person(THREE, opts) {
    const BF = global.BodyForm;
    if (!BF) return personBoxes(THREE, opts);
    const pm = PM(), P = pm.plan, o = opts || {};
    const ppl = D().byId.people.get(o.people) || D().peoples[0];
    let f = ppl.form || { height: 1.7, build: 'middling', skin: '#C9A27E', hair: '#4A3526' };
    if (o.dress && o.dress.form) f = Object.assign({}, f, o.dress.form); /* one person's own skin, hair, beard */
    const H = f.height, b = pm.builds[f.build] || 1;
    const C = pm.clothes, own = paint(`peoples.${ppl.id}`);
    const leader = o.role === 'leader';
    /* a hero's own figure (characters.json figure): the cloak their card draws, and what is in their hand */
    const dress = o.dress || null, cloak = (dress && dress.cloak) || own;
    const tunic = (dress && dress.tunic) || (leader ? paint('paper.foxing') : own), trousers = (dress && dress.trousers) || paint(C.trousers), boots = f.barefoot ? f.skin : paint(C.boots);
    const V = (x, y, z) => new THREE.Vector3(x, y, z);
    const part = (w, h, d, hex, surf) => BF.blob(THREE, w, h, d, hex, surf);
    const limbOf = (a, bb, r1, r2, hex, surf) => BF.limb(THREE, a, bb, r1, r2, hex, surf);
    const g = new THREE.Group();
    const legH = P.legs * H, hipH = P.hips * H, torH = P.torso * H, neckH = P.neck * H, headH = P.head * H;
    const limb = P.limb * H * Math.sqrt(b), shW = P.shoulders * H * b, hipW = P.hipWidth * H * b, dep = P.depth * H * b;
    const footH = P.foot[0] * H, footL = P.foot[1] * H, r = limb * 0.5;
    const bootSurf = f.barefoot ? 'skin' : 'leather';
    /* legs from the hips, bending at the knee; the boot rises a third of the way up the shin */
    const legs = [];
    for (const sx of [-1, 1]) {
      const hip = new THREE.Group(); hip.position.set(sx * hipW * 0.24, legH, 0);
      const knee = V(0, -legH * 0.5, r * 0.15), ankle = V(0, -legH + footH, 0), shin = V(0, -legH * 0.72, r * 0.05);
      hip.add(limbOf(V(0, 0, 0), knee, r * 1.7, r * 1.2, trousers, 'cloth'));
      const low = [limbOf(knee, shin, r * 1.2, r * 1.15, trousers, 'cloth')];
      low.push(limbOf(shin, ankle, r * (f.barefoot ? 0.95 : 1.2), r * (f.barefoot ? 0.75 : 1.05), boots, bootSurf));
      const ft = part(r * 2.1, footH * 1.4, footL * 1.05, boots, bootSurf); ft.position.set(0, -legH + footH * 0.6, footL * 0.25); low.push(ft);
      for (const q of low) { q.userData.low = true; hip.add(q); } hip.userData.joint = knee; /* what is below the knee, for whoever sits it down (docs/js/crowd.js) */
      g.add(hip); legs.push(hip);
    }
    const hips = part(hipW * 1.1, hipH * 2.6, dep * 1.02, trousers, 'cloth'); hips.position.y = legH + hipH * 0.2; g.add(hips);
    /* the torso pivots at the waist, so a worker can stoop */
    const torso = new THREE.Group(); torso.position.y = legH + hipH; g.add(torso);
    const chest = part(shW * 0.9, torH * 1.25, dep * 1.02, tunic, 'cloth'); chest.position.y = torH * 0.5; torso.add(chest);
    const waist = part(hipW * 1.04, torH * 0.6, dep * 0.95, tunic, 'cloth'); waist.position.y = torH * 0.12; torso.add(waist);
    const skirt = part(hipW * 1.16, hipH * 2.2, dep * 1.08, tunic, 'cloth'); skirt.position.y = -hipH * 0.45; torso.add(skirt);
    const belt = part(hipW * 1.14, hipH * 0.32, dep * 1.1, paint('ink.tints.85'), 'leather'); belt.position.y = hipH * 0.15; torso.add(belt);
    if (leader) {
      const top = torH * 0.98, low = -(legH * 0.55);
      const cl = BF.cape(THREE, [[shW * 0.42, top], [shW * 0.56, top - torH * 0.15], [shW * 0.62, top - torH * 0.5], [shW * 0.7, (top + low) / 2], [shW * 0.78, low]], cloak, 'cloth', H * 0.02);
      cl.scale.z = (dep * 1.25) / (shW * 1.2); cl.position.z = -dep * 0.06; torso.add(cl);
      const hood = part(shW * 0.7, torH * 0.22, dep * 0.8, cloak, 'cloth'); hood.position.set(0, top - torH * 0.04, -dep * 0.4); torso.add(hood);
      const collar = part(shW * 0.62, torH * 0.14, dep * 1.15, cloak, 'cloth'); collar.position.y = top - torH * 0.02; torso.add(collar);
    }
    /* arms from the shoulders, bending at the elbow */
    const arms = [];
    for (const sx of [-1, 1]) {
      const sh = new THREE.Group(); sh.position.set(sx * (shW / 2 - r * 0.9), torH * 0.9, 0);
      const armL = P.arm * H, handH = P.hand * H, elbow = V(0, -armL * 0.46, -r * 0.1), wrist = V(0, -armL + handH, r * 0.15);
      const cap = part(r * 2.6, r * 2.0, r * 2.3, tunic, 'cloth'); cap.position.set(-sx * r * 0.3, r * 0.15, 0); sh.add(cap);
      sh.add(limbOf(V(0, 0, 0), elbow, r * 1.05, r * 0.85, tunic, 'cloth'));
      const fore = limbOf(elbow, wrist, r * 0.85, r * 0.66, tunic, 'cloth'); sh.add(fore);
      const hand = part(limb * 0.8, handH * 1.25, limb * 0.9, f.skin, 'skin'); hand.position.set(0, -armL + handH / 2, r * 0.18); sh.add(hand);
      const grip = new THREE.Group(); grip.position.y = -armL + handH * 0.4; sh.add(grip);
      sh.userData.grip = grip; sh.userData.joint = elbow; for (const q of [fore, hand, grip]) q.userData.low = true;
      torso.add(sh); arms.push(sh);
    }
    /* the head on its neck */
    const head = new THREE.Group(); head.position.y = torH + neckH; torso.add(head);
    head.add(limbOf(V(0, -neckH * 1.4, 0), V(0, headH * 0.25, -r * 0.1), r * 0.85, r * 0.75, f.skin, 'skin'));
    const hw = headH * 0.78 * Math.sqrt(b), hd = headH * 0.92;
    const skull = part(hw, headH, hd, f.skin, 'skin'); skull.position.y = headH * 0.55; head.add(skull);
    const jaw = part(hw * 0.82, headH * 0.5, hd * 0.86, f.skin, 'skin'); jaw.position.set(0, headH * 0.3, hd * 0.05); head.add(jaw);
    const nose = part(hw * 0.15, headH * 0.2, hd * 0.22, f.skin, 'skin'); nose.position.set(0, headH * 0.47, hd * 0.47); head.add(nose);
    const mouth = part(hw * 0.3, headH * 0.04, hd * 0.06, '#7A3A2C', null); mouth.position.set(0, headH * 0.29, hd * 0.44); head.add(mouth);
    for (const sx of [-1, 1]) {
      const e = part(hw * 0.13, headH * 0.09, hd * 0.07, paint('ink.soot'), 'eye'); e.position.set(sx * hw * 0.21, headH * 0.57, hd * 0.445); head.add(e);
      const br = part(hw * 0.26, headH * 0.045, hd * 0.07, f.hair, null); br.position.set(sx * hw * 0.22, headH * 0.665, hd * 0.44); br.rotation.z = -sx * 0.12; head.add(br);
      if (f.ears !== 'pointed') { const ea = part(hw * 0.14, headH * 0.24, hd * 0.16, f.skin, 'skin'); ea.position.set(sx * hw * 0.5, headH * 0.52, -hd * 0.02); head.add(ea); }
    }
    const cap = part(hw * 1.1, headH * 0.62, hd * 1.1, f.hair, 'fur'); cap.position.set(0, headH * 0.82, -hd * 0.04); head.add(cap);
    const back = part(hw * 1.06, headH * 0.75, hd * 0.55, f.hair, 'fur'); back.position.set(0, headH * 0.55, -hd * 0.3); head.add(back);
    if (f.beard) { const bd = part(hw * 0.9, headH * 0.62, hd * 0.55, f.hair, 'fur'); bd.position.set(0, headH * 0.16, hd * 0.28); head.add(bd); }
    if (f.ears === 'pointed') for (const sx of [-1, 1]) { const e = new THREE.Mesh(new THREE.ConeGeometry(headH * 0.08, headH * 0.42, 10), BF.mat(THREE, f.skin, 'skin')); e.castShadow = true; e.position.set(sx * hw * 0.58, headH * 0.62, 0); e.rotation.z = -sx * 1.05; head.add(e); }
    if (f.tusks) for (const sx of [-1, 1]) { const t = new THREE.Mesh(new THREE.ConeGeometry(headH * 0.035, headH * 0.18, 8), BF.mat(THREE, paint('paper.tallow'), 'horn')); t.position.set(sx * hw * 0.22, headH * 0.32, hd * 0.45); head.add(t); }
    if (leader) {
      const felt = BF.mat(THREE, paint(C.hat), 'cloth');
      const brim = new THREE.Mesh(new THREE.CylinderGeometry(hw * 0.95, hw * 0.95, headH * 0.05, 24), felt); brim.castShadow = true; brim.position.y = headH * 1.05; head.add(brim);
      const crown = new THREE.Mesh(new THREE.CylinderGeometry(hw * 0.45, hw * 0.56, headH * 0.42, 20), felt); crown.castShadow = true; crown.position.y = headH * 1.27; head.add(crown);
    }
    g.userData.person = { legs, arms, torso, head, H, legH, held: null, heldWhat: null, phase: (o.seed || 0) * 1.7, beat: (o.seed || 0) * 0.37 };
    g.traverse((m) => { if (m.isMesh) m.userData.person = true; });
    if (dress && dress.held) hold(THREE, g, dress.held);
    if (!o.built) wearHero(THREE, g, o, ppl, f, leader);
    return g;
  }

  /* ------------------------------------------------------------ sculpted people */

  const heroSlots = new Map();   // model id -> { ready, root, clips, size, wait }
  /** The sculpted look the address asks for (?sculpt=off or built: none), else the data's own. */
  function heroLook() {
    const q = global.location && global.location.search ? new URLSearchParams(global.location.search).get('sculpt') : null;
    if (q === 'off' || q === 'built') return null;
    const H = PM().heroes;
    return (H && H.look) || null;
  }
  /** The extras (components.json personModel.heroes.extras): ordinary people mixed for a crowd. Null while they are switched off (`live`, or ?extras=on / off). */
  function extras() {
    const X = heroLook() && PM().heroes.extras, q = global.location && global.location.search ? new URLSearchParams(global.location.search).get('extras') : null;
    return X && q !== 'off' && (X.live || q === 'on') ? X : null;
  }
  function loadPerson(THREE, id, base, cb) {
    let slot = heroSlots.get(id);
    if (!slot) {
      slot = { ready: false, wait: [] };
      heroSlots.set(id, slot);
      new THREE.GLTFLoader().load(base + id + '.glb', (gltf) => {
        /* what the model carries (models[id].carries: a staff, a spear) is no part of how tall it stands: counted in, a staff hanging
           from the origin made Corin 1.1 m tall beside everybody's 1.7 */
        const kit = Object.values((PM().heroes.models[id] || {}).carries || {}).map((n) => gltf.scene.getObjectByName(n)).filter(Boolean).map((n) => [n, n.parent]);
        for (const [n, up] of kit) up.remove(n);
        const sz = new THREE.Box3().setFromObject(gltf.scene).getSize(new THREE.Vector3());
        for (const [n, up] of kit) up.add(n);
        global.BodyForm.sculpted(THREE, gltf.scene);
        gltf.scene.traverse((o) => { if (o.isMesh && o.material && o.material.map) o.material.map.anisotropy = 4; });
        Object.assign(slot, { root: gltf.scene, clips: gltf.animations, size: sz, ready: true });
        const w = slot.wait; slot.wait = []; for (const f of w) f();
      }, undefined, () => { slot.failed = true; slot.wait = []; });
    }
    if (cb && !slot.failed) { if (slot.ready) setTimeout(cb, 0); else slot.wait.push(cb); }
    return slot;
  }

  /**
   * The model's own materials, laid with a people's colours: the painted skin is one human tone, so
   * the people's own skin, set against the human tone, multiplies it (a darker people darkens it, an
   * orc tints it green, an elf lightens it); the hair and the eyebrows take the people's hair colour. One material per look, shared by
   * everybody who looks that way.
   */
  const tintCache = new Map();
  function tinted(THREE, mat, f, Hd) {
    const nm = (mat && mat.name) || '';
    const isSkin = Hd.skin.materials.some((w) => nm.includes(w)), isHair = Hd.hair.materials.some((w) => nm.includes(w));
    if (!isSkin && !isHair) return mat;
    const hex = isSkin ? f.skin : f.hair, key = `${mat.uuid}|${isSkin ? 's' : 'h'}|${hex}`;
    if (tintCache.has(key)) return tintCache.get(key);
    const m = mat.clone(), c = new THREE.Color(hex);
    if (isSkin) { const b = new THREE.Color(Hd.skin.base); c.setRGB(c.r / b.r, c.g / b.g, c.b / b.b); }
    m.color.copy(c);
    tintCache.set(key, m);
    return m;
  }

  /**
   * A hero's cloak, dyed into the model's own outfit (personModel.heroes.dress). The outfit is one
   * painted texture; where a pixel is green for its brightness (the ranger's cloth) the cloak's
   * colour takes its place at the painting's own brightness, so the leather, the buckles and the
   * painted shading stay. The colour is written into the shader, so each cloak is one program,
   * shared by every figure in it.
   */
  const dyeCache = new Map();
  function dyed(THREE, mat, hex, Hd) {
    const Dr = Hd.dress;
    if (!hex || !Dr || !mat || !mat.map) return mat;
    if (!Dr.materials.some((w) => ((mat.name) || '').includes(w))) return mat;
    const key = `${mat.uuid}|${hex}`;
    if (dyeCache.has(key)) return dyeCache.get(key);
    const c = new THREE.Color(hex);
    if (c.convertSRGBToLinear) c.convertSRGBToLinear();
    const top = Math.max(c.r, c.g, c.b, 1e-3), num = (x) => (x / top).toFixed(4);
    const [lo, hi] = Dr.green, m = mat.clone();
    m.onBeforeCompile = (sh) => {
      sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
{
  float dyeL = max(diffuseColor.r, max(diffuseColor.g, diffuseColor.b));
  float dyeK = smoothstep(${lo.toFixed(4)}, ${hi.toFixed(4)}, (diffuseColor.g - max(diffuseColor.r, diffuseColor.b)) / max(dyeL, 0.001));
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(${num(c.r)}, ${num(c.g)}, ${num(c.b)}) * dyeL, dyeK);
}`);
    };
    m.customProgramCacheKey = () => `dye|${hex}`;
    dyeCache.set(key, m);
    return m;
  }

  /**
   * What a people has that the human models do not: pointed ears (form.ears), tusks (form.tusks).
   *
   * Both are the model's own face reshaped, so what changes keeps the painted skin, its shading
   * and the people's tint, and moves with the head because it is still the head's skin. Nothing
   * names a vertex: everything is found on the face (personModel.heroes.features).
   *
   * An ear is whatever of the head stands out past the skull, in the band above the head bone where
   * ears are; its top is drawn furthest, out, up and back, so a rounded ear becomes a leaf.
   *
   * The mouth of a people with tusks is a MASK. The model's own lips are never changed: the page
   * finds where they meet, and how far forward each lip stands across, then makes its own lips, the
   * dark of the mouth, a row of bottom teeth and the two tusks as one design and stands it over the
   * face (`mask` in components.json). The upper lip's bottom edge is on the line, the lower lip's top
   * edge is a gap under it, the teeth rise over the lower lip's top edge and are never seen under it,
   * and each tusk begins on that top edge at the corner. A beard is parted where a tusk passes in
   * front of it. Everything made is handed to the head
   * bone with attach(), which keeps where they stand, so they turn with the head in every clip.
   *
   * The reshaped copy of a model's mesh is made once and shared by everybody wearing it.
   */
  const shapeCache = new Map();
  const boneAt = (THREE, m, name) => {
    const i = m.skeleton.bones.findIndex((b) => b.name === name);
    return i < 0 ? null : new THREE.Vector3().setFromMatrixPosition(new THREE.Matrix4().copy(m.skeleton.boneInverses[i]).invert());
  };
  function findMouth(pos, index, hy, M) {
    /* M.spanM is how far either side the lips reach */
    const C = [];
    for (let i = 0; i < pos.count; i++) { const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i); if (Math.abs(x) < M.find.bandM && y > hy && y < hy + M.find.heightM && z > 0) C.push([x, y, z, i]); }
    if (!C.length) return null;
    const nose = C.reduce((p, q) => (q[2] > p[2] ? q : p));
    const below = C.filter((q) => q[1] < nose[1] - M.find.belowNoseM);
    const frontAt = (y) => { let f = -Infinity; for (const r of below) if (Math.abs(r[1] - y) < M.find.bandM / 2) f = Math.max(f, r[2]); return f; };
    const inner = below.filter((q) => q[2] < frontAt(q[1]) - M.find.behindM);
    if (!inner.length) return null;
    const rough = inner.reduce((s, q) => s + q[1], 0) / inner.length;
    /* where the lips meet the model has two points in one place, one on each lip: that is the line */
    const near = [];
    for (let i = 0; i < pos.count; i++) { const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i); if (Math.abs(x) < M.spanM && Math.abs(y - rough) < M.find.bandM && z > 0) near.push([x, y, z, i]); }
    const key = (q) => `${q[0].toFixed(5)},${q[1].toFixed(5)},${q[2].toFixed(5)}`, seen = new Map();
    for (const q of near) seen.set(key(q), (seen.get(key(q)) || 0) + 1);
    const pairs = near.filter((q) => seen.get(key(q)) > 1), mid = pairs.filter((q) => Math.abs(q[0]) < M.find.bandM && q[2] > frontAt(q[1]) - M.find.behindM / 2);
    const y = mid.length ? mid.reduce((s, q) => s + q[1], 0) / mid.length : rough;
    /* which lip a point on that line is on: the lip its triangles hang from */
    const side = new Map();
    if (index) {
      const sum = new Map(), want = new Set(pairs.map((q) => q[3]));
      const add = (a, b) => { if (!want.has(a)) return; const e = sum.get(a) || [0, 0]; e[0] += pos.getY(b); e[1]++; sum.set(a, e); };
      for (let t = 0; t < index.count; t += 3) {
        const a = index.getX(t), b = index.getX(t + 1), c = index.getX(t + 2);
        add(a, b); add(a, c); add(b, a); add(b, c); add(c, a); add(c, b);
      }
      for (const [i, [s0, n]] of sum) side.set(i, s0 / n < pos.getY(i) ? 'lower' : 'upper');
    }
    return { y, side, front: (x, y0, y1) => { let f = -Infinity; for (let i = 0; i < pos.count; i++) { const py = pos.getY(i); if (py >= y0 && py <= y1 && Math.abs(Math.abs(pos.getX(i)) - x) < 0.004) f = Math.max(f, pos.getZ(i)); } return f; } };
  }
  function reshape(THREE, root, id, f, Hd) {
    const F = Hd.features, hn = F.headBone || 'Head';
    const ears = f.ears === 'pointed' && F.ears, tusks = !!(f.tusks && F.tusks);
    if (!ears && !tusks) return null;
    const isWord = (m, words) => words.some((w) => ((m.material && m.material.name) || '').includes(w));
    const meshes = [];
    root.traverse((m) => { if (m.isSkinnedMesh) meshes.push(m); });
    const skin = meshes.filter((m) => isWord(m, Hd.skin.materials)), hair = meshes.filter((m) => isWord(m, Hd.hair.materials));
    const key = `${id}|${ears ? 'e' : ''}${tusks ? 't' : ''}`;
    if (!shapeCache.has(key)) {
      const geos = new Map();
      let mouth = null;
      for (const m of skin) {
        const h = boneAt(THREE, m, hn);
        if (!h) continue;
        const geo = m.geometry.clone(), pos = geo.attributes.position, hy = h.y;
        if (ears) {
          const E = F.ears;
          const inBand = (x, y) => y > hy + E.bandM[0] && y < hy + E.bandM[1] && Math.abs(x) > E.skullHalfWidthM && Math.abs(x) < E.skullHalfWidthM * 2;
          let y0 = Infinity, y1 = -Infinity, xo = 0;
          for (let i = 0; i < pos.count; i++) { const x = pos.getX(i), y = pos.getY(i); if (inBand(x, y)) { y0 = Math.min(y0, y); y1 = Math.max(y1, y); xo = Math.max(xo, Math.abs(x)); } }
          if (y1 > y0 && xo > E.skullHalfWidthM) {
            const d = new THREE.Vector3(...E.dir).normalize();
            for (let i = 0; i < pos.count; i++) {
              const x = pos.getX(i), y = pos.getY(i);
              if (!inBand(x, y)) continue;
              const w = E.reachM * Math.pow((Math.abs(x) - E.skullHalfWidthM) / (xo - E.skullHalfWidthM), E.outPow) * Math.pow((y - y0) / (y1 - y0), E.upPow), sx = Math.sign(x);
              pos.setXYZ(i, x + sx * d.x * w, y + d.y * w, pos.getZ(i) + d.z * w);
            }
          }
        }
        if (tusks && !mouth) {
          /* the model's own lips are left exactly as they are: the mouth is a piece made in the page and
             stood over them (see `features`). All that is taken from the face is where the lips meet and
             how far forward the lips stand at each step across. */
          const T = F.tusks, M = T.mouth, found = findMouth(pos, geo.index, hy, M);
          if (found) {
            const zs = [];
            for (let x = 0; x <= M.spanM + 1e-9; x += M.stepM) zs.push({ x, lo: found.front(x, found.y - M.lipM, found.y), up: found.front(x, found.y, found.y + M.lipM) });
            mouth = { mesh: m.name, y: found.y, zs, root: new THREE.Vector3(T.rootXM, found.y, found.front(T.rootXM, found.y - M.lipM, found.y)) };
          }
        }
        pos.needsUpdate = true; geo.computeBoundingSphere();
        geos.set(m.name, geo);
      }
      if (tusks && mouth) {
        const T = F.tusks, B = T.beard, top = mouth.root.y + T.lengthM;
        for (const m of hair) {
          const geo = m.geometry.clone(), pos = geo.attributes.position;
          let moved = 0;
          for (let i = 0; i < pos.count; i++) {
            const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i);
            if (y < mouth.root.y - B.radiusM || y > top || z < mouth.root.z - B.radiusM) continue;
            const d = Math.abs(Math.abs(x) - T.rootXM - T.curveM * ((y - mouth.root.y) / T.lengthM) ** 2);
            if (d < B.radiusM) { pos.setZ(i, z - B.partM * (1 - (d / B.radiusM) ** 2)); moved++; }
          }
          if (moved) { pos.needsUpdate = true; geo.computeBoundingSphere(); geos.set(m.name, geo); }
        }
      }
      shapeCache.set(key, { geos, mouth });
    }
    const S = shapeCache.get(key);
    for (const m of meshes) if (S.geos.has(m.name)) m.geometry = S.geos.get(m.name);
    return S;
  }

  function features(THREE, root, f, Hd, id) {
    const F = Hd.features;
    if (!F) return;
    const S = reshape(THREE, root, id, f, Hd);
    if (!f.tusks || !F.tusks || !S || !S.mouth) return;
    let head = null;
    const hn = F.headBone || 'Head';
    root.traverse((m) => { if (!head && m.isBone && m.name === hn) head = m; });
    if (!head) return;
    /* a point found on the face in bind space is put where the head's own skin carries it in the pose
       the model stands in now - the same sum the skinning does - so it sits on the face it was found on */
    let skinMesh = null;
    root.traverse((m) => { if (!skinMesh && m.isSkinnedMesh && m.name === S.mouth.mesh) skinMesh = m; });
    if (!skinMesh) return;
    root.updateMatrixWorld(true);
    const hi = skinMesh.skeleton.bones.findIndex((b) => b.name === hn);
    const carry = new THREE.Matrix4().copy(root.matrixWorld).invert()
      .multiply(skinMesh.matrixWorld).multiply(skinMesh.bindMatrixInverse)
      .multiply(skinMesh.skeleton.bones[hi].matrixWorld).multiply(skinMesh.skeleton.boneInverses[hi]).multiply(skinMesh.bindMatrix);
    const set = (c, p, q) => {
      new THREE.Matrix4().multiplyMatrices(carry, new THREE.Matrix4().compose(new THREE.Vector3(p.x, p.y, p.z), q || new THREE.Quaternion(), new THREE.Vector3(1, 1, 1)))
        .decompose(c.position, c.quaternion, c.scale);
    };
    const T = F.tusks, deg = Math.PI / 180, r = T.radiusM, L = T.lengthM;
    const keep = (c) => { c.castShadow = true; c.userData.person = true; root.add(c); head.attach(c); };
    /* THE MOUTH IS A MASK: lips, the dark of the mouth, a row of teeth and the tusks are all made here, as
       one design, and stood over the face where the model's own lips are. Everything is measured from the
       line where the lips meet (L): the upper lip's bottom edge is on it, the lower lip's top edge is
       gapM under it, the teeth show over the lower lip and never under it, and each tusk begins on the
       lower lip's top edge, at its corner. */
    const K0 = T.mask, K = K0, LL = S.mouth.y + K0.liftM, zAt = (x, which) => {
      const ax = Math.abs(x), zs = S.mouth.zs, key = which || 'lo';
      for (let i = 1; i < zs.length; i++) if (ax <= zs[i].x) { const t = (ax - zs[i - 1].x) / (zs[i].x - zs[i - 1].x); return zs[i - 1][key] + (zs[i][key] - zs[i - 1][key]) * t; }
      return zs[zs.length - 1][key];
    };
    const lipMat = new THREE.MeshStandardMaterial({ color: new THREE.Color(paint(K.lip.colour)).multiplyScalar(K.lip.shade), roughness: 0.7, metalness: 0 });
    const darkMat = new THREE.MeshStandardMaterial({ color: new THREE.Color(paint(K.inside.colour)).multiplyScalar(K.inside.shade), roughness: 0.9, metalness: 0 });
    const ball = new THREE.SphereGeometry(0.5, 14, 10);
    const lowerTop = LL - K.gapM, span = K.spanM, n = K.segments;
    /* a lip: n overlapping rounded pieces across, each as deep as the face is there, thinner towards the corners */
    const lip = (centreY, half, depth, which) => {
      for (let k = 0; k < n; k++) {
        const x = ((k + 0.5) / n * 2 - 1) * span, u = 1 - (x / span) ** 2, w = span * 2 / n * K.overlap;
        const z = zAt(x, which) + K.proudM - depth * (1 - K.sinkOfDepth) / 2, dz = (zAt(x + 0.002, which) - zAt(x - 0.002, which)) / 0.004;
        const c = new THREE.Mesh(ball, lipMat);
        set(c, { x, y: centreY, z }, new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), -Math.atan(dz)));
        c.scale.set(w, half * 2 * Math.sqrt(Math.max(0.05, u)), depth);
        keep(c);
      }
    };
    lip(LL + K.upper.halfM, K.upper.halfM, K.upper.depthM, 'up');
    lip(lowerTop - K.lower.halfM, K.lower.halfM, K.lower.depthM, 'lo');
    /* the dark of the mouth, between the lips */
    const back = new THREE.Mesh(ball, darkMat);
    set(back, { x: 0, y: LL - K.gapM / 2, z: zAt(0) + K.proudM - K.inside.backM });
    back.scale.set(span * 2 * K.inside.widthOfSpan, K.gapM * K.inside.heightOfGap, K.inside.depthM);
    keep(back);
    /* the bottom teeth, standing behind the lower lip and rising over its top edge */
    const Th = K.teeth, toothMat = new THREE.MeshStandardMaterial({ color: paint(Th.colour), roughness: 0.5, metalness: 0 });
    const tooth = new THREE.BoxGeometry(Th.widthM * 0.88, Th.heightM, Th.depthM);
    const nt = Math.max(1, Math.floor((2 * T.rootXM - T.radiusM * 2) / Th.widthM));
    for (let k = 0; k < nt; k++) {
      const x = (k - (nt - 1) / 2) * Th.widthM, dz = (zAt(x + Th.widthM / 2) - zAt(x - Th.widthM / 2)) / Th.widthM;
      const c = new THREE.Mesh(tooth, toothMat);
      set(c, { x, y: lowerTop + Th.overTopM - Th.heightM / 2, z: zAt(x) + K.proudM - K.inside.backM + Th.depthM / 2 + Th.frontOfBackM }, new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), -Math.atan(dz)));
      keep(c);
    }
    /* the tusks: a rounded root, then a taper to the point */
    const prof = [];
    for (let k = 0; k <= 6; k++) { const a = (k / 6) * Math.PI / 2; prof.push(new THREE.Vector2(r * Math.sin(a) + 1e-5, -r * Math.cos(a))); }
    for (let k = 1; k <= 10; k++) { const t = k / 10; prof.push(new THREE.Vector2(Math.max(1e-5, r * Math.pow(1 - t, T.taper)), t * L)); }
    const mat = new THREE.MeshStandardMaterial({ color: paint(T.colour), roughness: 0.4, metalness: 0 });
    for (const sx of [-1, 1]) {
      const geo = new THREE.LatheGeometry(prof, 14), p = geo.attributes.position;
      for (let i = 0; i < p.count; i++) { const t = Math.max(0, p.getY(i) / L); p.setX(i, p.getX(i) + sx * T.curveM * t * t); }
      geo.computeVertexNormals();
      const c = new THREE.Mesh(geo, mat);
      set(c, { x: sx * T.rootXM, y: lowerTop + T.rootAboveLipM, z: zAt(T.rootXM) + K.proudM - T.insideLipM }, new THREE.Quaternion().setFromEuler(new THREE.Euler(T.tiltDeg[0] * deg, sx * T.tiltDeg[1] * deg, -sx * T.tiltDeg[2] * deg, 'YXZ')));
      keep(c);
    }
  }

  /**
   * Put a person in their sculpted body (components.json personModel.heroes): the
   * built figure is hidden the moment the model's file is in and the model takes its
   * place in the same group, so whoever holds the group never notices. The model
   * is sized off the people's own height and build; the team's colour is a ring on
   * the ground at the feet (the built figure's tunic is the colour; a painted
   * model's is not ours to change). userData.person keeps the same fields, with the
   * mixer and the hand bone's grip.
   */
  function wearHero(THREE, g, o, ppl, f, leader) {
    const Hd = PM().heroes, look = heroLook();
    if (!Hd || !look || !THREE.GLTFLoader || !THREE.SkeletonUtils) return;
    const X = leader ? null : extras(), list = (X && X.people.includes(ppl.id) ? X.streets : leader ? Hd.leader : Hd.worker) || [];
    let id = list.length ? list[Math.abs(Math.floor(o.seed || 0)) % list.length] : null;
    if (o.dress && o.dress.model && Hd.models[o.dress.model]) id = o.dress.model;
    if (id && f.beard && Hd.bearded && Hd.bearded[id]) id = Hd.bearded[id];
    if (!id || !Hd.models[id]) return;
    const base = o.base || 'models/people/';
    const arrive = () => {
      const slot = heroSlots.get(id);
      if (!slot || !slot.ready || g.userData.hero) return;
      const p = g.userData.person, b = PM().builds[f.build] || 1;
      /* a hero with a height of their own (models[id].heightM): theirs, not their people's; what is held is sized to match */
      const own = Hd.models[id].heightM;
      if (own) { p.legH *= own / p.H; p.H = own; f = Object.assign({}, f, { height: own }); }
      const scale = (f.height * Hd.height.of) / slot.size.y, bw = Math.sqrt(b);
      const root = global.BodyForm.oneSkeleton(THREE.SkeletonUtils.clone(slot.root));
      root.scale.set(scale * bw, scale, scale * bw);
      root.traverse((m) => { if (m.isMesh) { m.castShadow = true; m.userData.person = true; m.material = dyed(THREE, tinted(THREE, m.material, f, Hd), o.dress && o.dress.cloak, Hd); } });
      for (const c of [...g.children]) g.remove(c);
      g.add(root);
      /* the team's colour, flat on the ground under the feet */
      const ring = new THREE.Mesh(new THREE.TorusGeometry(f.height * 0.2, f.height * 0.018, 6, 28), new THREE.MeshLambertMaterial({ color: paint(`peoples.${ppl.id}`) }));
      ring.rotation.x = Math.PI / 2; ring.position.y = f.height * 0.02; ring.receiveShadow = true; g.add(ring);
      const clips = Object.assign({}, Hd.clips, Hd.models[id].clips || {});
      const mixer = new THREE.AnimationMixer(root), act = {};
      for (const [name, clip] of Object.entries(clips)) { const c = THREE.AnimationClip.findByName(slot.clips, clip); if (c) act[name] = mixer.clipAction(c); }
      let hand = null;
      const handName = Hd.handBone.replace(/[.]/g, ''); /* the loader drops a dot from a node's name */
      root.traverse((m) => { if (!hand && m.isBone && (m.name === Hd.handBone || m.name === handName)) hand = m; });
      /* the grip is metres whatever the bone's own scale is: undo the bone's world scale */
      const grip = new THREE.Object3D();
      if (hand) {
        hand.add(grip);
        g.updateMatrixWorld(true);
        const ws = new THREE.Vector3(); hand.getWorldScale(ws);
        const gs = new THREE.Vector3(); g.getWorldScale(gs);
        grip.scale.set(gs.x / ws.x, gs.y / ws.y, gs.z / ws.z);
      } else g.add(grip);
      if (Hd.holdRotDeg) grip.rotation.set(Hd.holdRotDeg[0] * Math.PI / 180, Hd.holdRotDeg[1] * Math.PI / 180, Hd.holdRotDeg[2] * Math.PI / 180);
      features(THREE, root, f, Hd, id);
      const dummy = () => new THREE.Group();
      const torso = dummy(); torso.position.y = p.legH + (PM().plan.hips * p.H); g.add(torso);
      const armR = dummy(); armR.userData.grip = grip;
      /* a tool already in the hand is moved to the new grip */
      const was = p.heldWhat, wasHex = p.loadHex; p.held = null; p.heldWhat = null;
      Object.assign(p, { legs: [dummy(), dummy()], arms: [dummy(), armR], torso, head: dummy(), hero: { mixer, act, cur: null, root, id, lean: 0 } });
      g.userData.hero = id;
      /* what the model carries itself (models[id].carries, by node name): the hero dressed to hold it holds
         the model's own, stood upright at the hand (animateHero); anyone else never shows it */
      const carries = Hd.models[id].carries || {};
      for (const [what, name] of Object.entries(carries)) {
        let node = null; root.traverse((m) => { if (!node && m.name === name && !m.isBone) node = m; });
        if (!node) continue;
        node.parent.remove(node);
        if (was !== what) continue;
        node.scale.multiplyScalar(scale); g.add(node);
        p.hero.carried = { what, node, hand, lowY: -((node.geometry && (node.geometry.computeBoundingBox(), node.geometry.boundingBox.min.y)) || 0) * scale };
      }
      if (was && p.hero.carried) { p.heldWhat = was; p.loadHex = wasHex; }
      else if (was) hold(THREE, g, was, wasHex);
      if (typeof o.onHero === 'function') o.onHero(root);
    };
    loadPerson(THREE, id, base, arrive);
    arrive();
  }

  /** The first drawing of a person: boxes and cones, for a page without docs/js/bodyform.js. */
  function personBoxes(THREE, opts) {
    const pm = PM(), P = pm.plan, o = opts || {};
    const ppl = D().byId.people.get(o.people) || D().peoples[0];
    const f = ppl.form || { height: 1.7, build: 'middling', skin: '#C9A27E', hair: '#4A3526' };
    const H = f.height, b = pm.builds[f.build] || 1;
    const C = pm.clothes, own = paint(`peoples.${ppl.id}`);
    const leader = o.role === 'leader';
    const tunic = leader ? paint('paper.foxing') : own, trousers = paint(C.trousers), boots = f.barefoot ? f.skin : paint(C.boots);
    /* a little difference between workers, the same every time: a lighter or darker tunic */
    const g = new THREE.Group();
    const legH = P.legs * H, hipH = P.hips * H, torH = P.torso * H, neckH = P.neck * H, headH = P.head * H;
    const limb = P.limb * H * Math.sqrt(b), shW = P.shoulders * H * b, hipW = P.hipWidth * H * b, dep = P.depth * H * b;
    /* legs from the hips */
    const legs = [];
    for (const sx of [-1, 1]) {
      const hip = new THREE.Group(); hip.position.set(sx * hipW * 0.28, legH, 0);
      const leg = box(THREE, limb * 1.1, legH - P.foot[0] * H, limb * 1.15, trousers); leg.position.y = -(legH - P.foot[0] * H) / 2; hip.add(leg);
      const foot = box(THREE, limb * 1.15, P.foot[0] * H, P.foot[1] * H, boots); foot.position.set(0, -legH + P.foot[0] * H / 2, P.foot[1] * H * 0.25); hip.add(foot);
      g.add(hip); legs.push(hip);
    }
    const hips = box(THREE, hipW, hipH, dep * 0.9, trousers); hips.position.y = legH + hipH / 2; g.add(hips);
    /* the torso pivots at the waist, so a worker can stoop */
    const torso = new THREE.Group(); torso.position.y = legH + hipH; g.add(torso);
    const chest = box(THREE, shW * 0.92, torH, dep, tunic); chest.position.y = torH / 2; torso.add(chest);
    const skirt = box(THREE, hipW * 1.12, hipH * 1.6, dep * 1.05, tunic); skirt.position.y = -hipH * 0.4; torso.add(skirt);
    if (leader) {
      const cloak = box(THREE, shW * 1.02, torH + legH * 0.55, dep * 0.25, own); cloak.position.set(0, torH - (torH + legH * 0.55) / 2, -dep * 0.6); torso.add(cloak);
      const collar = box(THREE, shW * 1.04, torH * 0.12, dep * 1.15, own); collar.position.y = torH * 0.96; torso.add(collar);
    }
    /* arms from the shoulders */
    const arms = [];
    for (const sx of [-1, 1]) {
      const sh = new THREE.Group(); sh.position.set(sx * (shW / 2 + limb * 0.15), torH * 0.93, 0);
      const armL = P.arm * H;
      const arm = box(THREE, limb, armL - P.hand * H, limb * 1.05, tunic); arm.position.y = -(armL - P.hand * H) / 2; sh.add(arm);
      const hand = box(THREE, limb * 0.95, P.hand * H, limb * 0.95, f.skin); hand.position.y = -armL + P.hand * H / 2; sh.add(hand);
      const grip = new THREE.Group(); grip.position.y = -armL + P.hand * H * 0.4; sh.add(grip);
      sh.userData.grip = grip;
      torso.add(sh); arms.push(sh);
    }
    /* the head on its neck */
    const head = new THREE.Group(); head.position.y = torH + neckH; torso.add(head);
    const neck = box(THREE, limb * 1.1, neckH * 1.4, limb * 1.1, f.skin); neck.position.y = -neckH * 0.4; head.add(neck);
    const hw = headH * 0.78 * Math.sqrt(b), hd = headH * 0.86;
    const face = box(THREE, hw, headH, hd, f.skin); face.position.y = headH / 2; head.add(face);
    const hair = box(THREE, hw * 1.06, headH * 0.32, hd * 1.06, f.hair); hair.position.set(0, headH * 0.9, -hd * 0.03); head.add(hair);
    const back = box(THREE, hw * 1.06, headH * 0.7, hd * 0.3, f.hair); back.position.set(0, headH * 0.6, -hd * 0.42); head.add(back);
    if (f.beard) { const bd = box(THREE, hw * 0.9, headH * 0.6, hd * 0.35, f.hair); bd.position.set(0, headH * 0.08, hd * 0.42); head.add(bd); }
    if (f.ears === 'pointed') for (const sx of [-1, 1]) { const e = cone(THREE, headH * 0.08, headH * 0.42, f.skin, 4); e.position.set(sx * hw * 0.62, headH * 0.68, 0); e.rotation.z = -sx * 1.05; head.add(e); }
    if (f.tusks) for (const sx of [-1, 1]) { const t = cone(THREE, headH * 0.035, headH * 0.18, paint('paper.tallow'), 4); t.position.set(sx * hw * 0.25, headH * 0.22, hd * 0.5); head.add(t); }
    /* eyes: two dots of soot, so a figure has a front */
    for (const sx of [-1, 1]) { const e = box(THREE, hw * 0.12, headH * 0.08, 0.01, paint('ink.soot')); e.position.set(sx * hw * 0.22, headH * 0.58, hd / 2 + 0.003); head.add(e); }
    if (leader) {
      const brim = new THREE.Mesh(new THREE.CylinderGeometry(hw * 0.95, hw * 0.95, headH * 0.06, 10), mat(THREE, paint(C.hat))); brim.position.y = headH * 1.02; head.add(brim);
      const crown = new THREE.Mesh(new THREE.CylinderGeometry(hw * 0.45, hw * 0.55, headH * 0.45, 8), mat(THREE, paint(C.hat))); crown.position.y = headH * 1.25; head.add(crown);
    }
    g.userData.person = { legs, arms, torso, head, H, legH, held: null, heldWhat: null, phase: (o.seed || 0) * 1.7, beat: (o.seed || 0) * 0.37 };
    g.traverse((m) => { if (m.isMesh) m.userData.person = true; });
    return g;
  }

  /** Put `what` in a person's right hand (null for nothing): a tool, or a load held in both arms. */
  function hold(THREE, g, what, loadHex) {
    const p = g.userData.person;
    if (p.heldWhat === what && p.loadHex === loadHex) return;
    if (p.held) { p.held.parent.remove(p.held); p.held = null; }
    p.heldWhat = what; p.loadHex = loadHex;
    /* a model that carries this thing itself shows its own, and puts it away for anything else */
    const carried = p.hero && p.hero.carried;
    if (carried) { carried.node.visible = what === carried.what; if (carried.node.visible) return; }
    if (!what) return;
    if (what === 'load') {
      const s = p.H / 1.7, l = box(THREE, 0.42 * s, 0.3 * s, 0.32 * s, loadHex || paint('categories.container'));
      l.position.set(0, 0.3 * s, 0.3 * s);
      p.torso.add(l); p.held = l;
      return;
    }
    const t = heldThing(THREE, what, p.H);
    p.arms[1].userData.grip.add(t); p.held = t;
  }

  const ease = (x) => x * x * (3 - 2 * x);
  /**
   * Move a person one frame. state: { walking, speed, motion, mood ('ok' | 'slump' | 'riot'), carry }.
   * Walking swings the legs and arms; a motion swings the arms through its
   * beat and bends the back; slumped, the arms fold and the head hangs.
   */
  function animate(g, st, dt) {
    const p = g.userData.person, pm = PM(), G = pm.gait, rad = Math.PI / 180;
    if (p.hero) return animateHero(g, p, st, dt, pm, G);
    const [legL, legR] = p.legs, [armL, armR] = p.arms;
    let swing = 0;
    if (st.walking) {
      p.phase += (dt * (st.speed || G.walkSpeed) / G.strideM) * Math.PI;
      swing = Math.sin(p.phase) * G.swingDeg * rad;
    } else p.phase = 0;
    legL.rotation.x = swing; legR.rotation.x = -swing;
    g.userData.bob = st.walking ? Math.abs(Math.sin(p.phase)) * G.bobM : 0;
    let lean = 0, headDip = 0, aL = -swing * 0.8, aR = swing * 0.8, zL = 0, zR = 0;
    const m = st.motion && pm.motions[st.motion];
    if (st.carry || (m && st.motion === 'carry')) { aL = aR = -80 * rad; zL = zR = 0; lean = -4 * rad; }
    else if (m && !st.walking) {
      p.beat += dt / Math.max(0.2, m.beatS);
      const c = p.beat % 1;
      /* up slowly, down quickly: the work is in the stroke */
      const s = c < 0.7 ? ease(c / 0.7) : 1 - ease((c - 0.7) / 0.3);
      const a = -(m.strike + (m.lift - m.strike) * s) * rad;
      lean = (m.stoop || 0) * rad * (0.6 + 0.4 * (1 - s));
      aR = a;
      const twoHands = m.held === 'axe' || m.held === 'spade' || st.motion === 'tend' || st.motion === 'craft';
      aL = twoHands ? a : -20 * rad;
      zL = twoHands ? -0.18 : 0; zR = twoHands ? 0.18 : 0;
      headDip = 12 * rad;
    } else if (!st.walking && st.mood === 'slump') {
      aL = aR = -62 * rad; zL = -0.9; zR = 0.9; lean = pm.mood.slumpDeg * rad * 0.5; headDip = pm.mood.slumpDeg * rad * 1.4;
    } else if (!st.walking && st.mood === 'riot') {
      p.beat += dt * 3;
      aR = -165 * rad + Math.sin(p.beat * 6) * pm.mood.riotShake * 0.4; aL = -20 * rad; lean = -6 * rad;
    }
    armL.rotation.x = aL; armR.rotation.x = aR; armL.rotation.z = zL; armR.rotation.z = zR;
    p.torso.rotation.x = lean; p.head.rotation.x = headDip;
  }

  /**
   * Move a sculpted person one frame: the clip for what they are doing, cross-faded,
   * played at the pace they walk, with the same states animate() takes (walking,
   * motion, mood, carry). A job that stoops is the model's bend; one that strikes is
   * its swing; a slump is the idle, slow, with the body hung forward.
   */
  function animateHero(g, p, st, dt, pm, G) {
    const h = p.hero, Hd = pm.heroes, m = st.motion && pm.motions[st.motion];
    let want = 'idle', rate = 1, lean = 0;
    if (st.walking) {
      const sp = st.speed || G.walkSpeed;
      want = sp > Hd.runAboveMps ? 'run' : 'walk';
      rate = Math.max(0.5, Math.min(2.2, sp / (want === 'run' ? Hd.runClipAtMps : Hd.walkClipAtMps)));
      g.userData.bob = 0;
    } else if (st.carry || (m && st.motion === 'carry')) { want = 'idle'; lean = -0.06; }
    else if (st.mood === 'slump' && !m) { want = 'idle'; rate = 0.45; lean = pm.mood.slumpDeg * Math.PI / 180 * 0.6; }
    else if (st.mood === 'riot' && !m) { want = 'swing'; rate = 2.4; }
    else if (m) { want = m.stoop ? 'bend' : m.lift >= 100 ? 'swing' : st.motion === 'trade' ? 'idle' : 'work'; if (m.beatS) rate = Math.max(0.4, Math.min(2.5, 1.2 / m.beatS)); }
    const next = h.act[want] || h.act.idle;
    if (next && h.cur !== next) {
      next.reset().setEffectiveWeight(1).fadeIn(Hd.fadeS).play();
      if (h.cur) h.cur.fadeOut(Hd.fadeS);
      h.cur = next;
    }
    if (h.cur) h.cur.setEffectiveTimeScale(rate);
    h.lean += (lean - h.lean) * Math.min(1, dt * 4);
    h.root.rotation.x = h.lean;
    h.mixer.update(dt);
    if (h.carried && h.carried.hand) {
      /* upright at the hand, its foot never below the ground */
      const c = h.carried; g.updateMatrixWorld(true);
      c.at = c.at || c.node.position.clone();
      c.hand.getWorldPosition(c.at); g.worldToLocal(c.at);
      c.node.position.set(c.at.x, Math.max(c.at.y, c.lowY), c.at.z);
    }
  }

  /** A word over a head or a pile: a sprite, so it always faces you. */
  function tag(THREE, text, widthM, heightM, opts) {
    const o = opts || {};
    const c = (typeof document !== 'undefined') ? document.createElement('canvas') : null;
    if (!c) return new THREE.Group();
    c.width = 256; c.height = Math.round(256 * heightM / widthM);
    const g = c.getContext('2d');
    const bg = o.bg || paint('paper.tallow'), ink = o.ink || paint('ink.soot');
    g.fillStyle = bg; g.globalAlpha = o.alpha == null ? 0.9 : o.alpha;
    const r = c.height / 2; g.beginPath(); g.moveTo(r, 0); g.lineTo(c.width - r, 0); g.arc(c.width - r, r, r, -Math.PI / 2, Math.PI / 2); g.lineTo(r, c.height); g.arc(r, r, r, Math.PI / 2, Math.PI * 1.5); g.fill();
    g.globalAlpha = 1; g.fillStyle = ink; g.font = `600 ${Math.round(c.height * 0.62)}px Georgia, "Times New Roman", serif`; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(text, c.width / 2, c.height / 2 + 1, c.width - r);
    const tex = new THREE.CanvasTexture(c); tex.encoding = THREE.sRGBEncoding;
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthWrite: false, transparent: true }));
    s.scale.set(widthM, heightM, 1);
    s.userData.text = text;
    return s;
  }

  /* ------------------------------------------------------------ sounds: made in the page, quiet, and only when the reader keeps sounds on */

  let actx = null;
  function sound(kind) {
    const L = global.Looks;
    if (!L || (L.soundOn && !L.soundOn())) return;
    try {
      actx = actx || new (global.AudioContext || global.webkitAudioContext)();
      if (actx.state === 'suspended') actx.resume();
      const t0 = actx.currentTime;
      const ping = (f0, f1, at, dur, type, vol) => {
        const o = actx.createOscillator(), g = actx.createGain();
        o.type = type; o.frequency.setValueAtTime(f0, t0 + at); o.frequency.exponentialRampToValueAtTime(f1, t0 + at + dur);
        g.gain.setValueAtTime(0.0001, t0 + at); g.gain.exponentialRampToValueAtTime(vol, t0 + at + 0.005); g.gain.exponentialRampToValueAtTime(0.0001, t0 + at + dur);
        o.connect(g); g.connect(actx.destination); o.start(t0 + at); o.stop(t0 + at + dur + 0.02);
      };
      if (kind === 'coin') { ping(2600, 2500, 0, 0.18, 'triangle', 0.05); ping(3300, 3200, 0.07, 0.22, 'triangle', 0.04); }
      else if (kind === 'job') { ping(180, 90, 0, 0.12, 'sine', 0.12); ping(900, 700, 0.01, 0.05, 'triangle', 0.03); }
      else if (kind === 'dice') { for (let k = 0; k < 4; k++) ping(1200 + k * 230, 900, k * 0.07, 0.04, 'square', 0.015); }
    } catch (e) { /* no sound on this machine */ }
  }

  /* ------------------------------------------------------------ the pop */

  /** The mark a move leaves where it was made: words that rise and fade. */
  function pop(THREE, parent, text, at, good) {
    const P = TL().pop;
    const s = tag(THREE, text, Math.max(1.6, text.length * 0.2), 0.42, { bg: good ? paint('paper.tallow') : paint('semantic.bad'), ink: good ? paint('ink.soot') : paint('paper.tallow') });
    s.position.set(at.x, at.y + 2.2, at.z);
    s.userData.pop = { t: 0, y0: at.y + 2.2, P };
    parent.add(s);
    return s;
  }
  function stepPops(parent, dt) {
    for (const s of [...parent.children]) {
      const u = s.userData.pop; if (!u) continue;
      u.t += dt;
      const k = u.t / u.P.seconds;
      s.position.y = u.y0 + u.P.riseM * ease(Math.min(1, k));
      const sc = k < 0.15 ? 0.6 + (k / 0.15) * 0.5 : 1.1 - Math.min(0.1, (k - 0.15));
      s.scale.set(s.userData.w0 || (s.userData.w0 = s.scale.x), s.scale.y, 1);
      s.scale.x = s.userData.w0 * sc; s.scale.y = (s.userData.h0 || (s.userData.h0 = s.scale.y)) * sc;
      s.material.opacity = k < 0.7 ? 1 : Math.max(0, 1 - (k - 0.7) / 0.3);
      if (k >= 1) { parent.remove(s); s.material.map.dispose(); s.material.dispose(); }
    }
  }

  /* ------------------------------------------------------------ piles */

  /** The shape a good's stock is drawn as: its own (commodities.json pile), else its unit's (townLife.piles.units). */
  const pileShape = (c) => c.pile || TL().piles.units[c.unit] || 'crates';
  const darker = (THREE, hex, k) => '#' + new THREE.Color(hex).multiplyScalar(k).getHexString();

  /** One good's pile: one piece a unit, up to maxUnits, then higher. Returns { group, topM }. */
  function pileOf(THREE, c, n) {
    const P = TL().piles, g = new THREE.Group();
    const wash = paint(`categories.${c.category}`), shape = pileShape(c);
    const pieces = Math.min(n, P.maxUnits), extra = n > P.maxUnits ? Math.cbrt(n / P.maxUnits) : 1;
    const u = P.perUnitM;
    let top = 0;
    const put = (m, x, y, z) => { m.position.set(x, y, z); g.add(m); top = Math.max(top, y); };
    const grid = (cols, w, d, h, make) => {
      for (let i = 0; i < pieces; i++) {
        const layer = Math.floor(i / (cols * cols)), j = i % (cols * cols), cx = j % cols, cz = Math.floor(j / cols);
        put(make(i), (cx - (cols - 1) / 2) * w, h / 2 + layer * h, (cz - (cols - 1) / 2) * d);
      }
    };
    if (shape === 'heap') {
      const r = u * 1.1 * Math.cbrt(n), h = r * 0.75;
      const m = cone(THREE, r, h, wash, 9); put(m, 0, h / 2, 0); top = h;
    } else if (shape === 'logs') {
      const bark = paint('ink.tints.70'), len = u * 3.2, r = u * 0.3;
      let row = 0, i = 0;
      while (i < pieces) {
        const inRow = Math.max(1, 5 - row);
        for (let k = 0; k < inRow && i < pieces; k++, i++) {
          const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, len, 7), [mat(THREE, bark), mat(THREE, paint('categories.food')), mat(THREE, paint('categories.food'))]);
          m.rotation.z = Math.PI / 2;
          put(m, 0, r + row * r * 1.75, (k - (inRow - 1) / 2) * r * 2.05);
        }
        row++;
      }
    } else if (shape === 'blocks') grid(3, u * 1.1, u * 0.8, u * 0.7, () => box(THREE, u * 1.05, u * 0.68, u * 0.75, wash));
    else if (shape === 'sacks') grid(3, u * 1.0, u * 0.9, u * 0.7, (i) => { const m = box(THREE, u * 0.9, u * 0.72, u * 0.75, i % 2 ? wash : darker(THREE, wash, 0.9)); m.rotation.y = (i % 3) * 0.2; return m; });
    else if (shape === 'barrels') grid(3, u * 1.25, u * 1.25, u * 1.4, (i) => new THREE.Mesh(new THREE.CylinderGeometry(u * 0.55, u * 0.6, u * 1.35, 9), mat(THREE, i % 2 ? wash : darker(THREE, wash, 0.88))));
    else if (shape === 'bundles') grid(2, u * 2.4, u * 0.9, u * 0.6, () => box(THREE, u * 2.3, u * 0.55, u * 0.6, wash));
    else if (shape === 'bars') grid(3, u * 0.8, u * 0.4, u * 0.22, (i) => { const m = box(THREE, u * 0.75, u * 0.2, u * 0.32, wash); m.rotation.y = Math.floor(i / 9) % 2 ? Math.PI / 2 : 0; return m; });
    else if (shape === 'coils') grid(2, u * 1.4, u * 1.4, u * 0.36, () => { const m = new THREE.Mesh(new THREE.TorusGeometry(u * 0.5, u * 0.17, 5, 10), mat(THREE, wash)); m.rotation.x = Math.PI / 2; return m; });
    else if (shape === 'rolls') grid(3, u * 0.75, u * 2.0, u * 0.7, () => { const m = new THREE.Mesh(new THREE.CylinderGeometry(u * 0.33, u * 0.33, u * 1.8, 7), mat(THREE, wash)); m.rotation.x = Math.PI / 2; return m; });
    else if (shape === 'baskets') grid(3, u * 1.2, u * 1.2, u * 0.8, () => new THREE.Mesh(new THREE.CylinderGeometry(u * 0.55, u * 0.42, u * 0.75, 9), mat(THREE, paint('categories.container'))));
    else if (shape === 'wheels') grid(3, u * 1.2, u * 1.2, u * 0.34, () => new THREE.Mesh(new THREE.CylinderGeometry(u * 0.55, u * 0.55, u * 0.32, 10), mat(THREE, wash)));
    else if (shape === 'jars') grid(4, u * 0.7, u * 0.7, u * 0.7, () => new THREE.Mesh(new THREE.CylinderGeometry(u * 0.22, u * 0.3, u * 0.65, 8), mat(THREE, wash)));
    else if (shape === 'pen') {
      const side = u * (3 + Math.sqrt(pieces) * 1.6), post = paint('ink.tints.55');
      for (let k = 0; k < 4; k++) {
        const rail = box(THREE, side, u * 0.12, u * 0.12, post); const a = (k * Math.PI) / 2;
        rail.position.set(Math.sin(a) * side / 2, u * 1.1, Math.cos(a) * side / 2); rail.rotation.y = a; g.add(rail);
        const p2 = box(THREE, u * 0.18, u * 1.4, u * 0.18, post); p2.position.set(Math.sin(a + Math.PI / 4) * side * 0.707, u * 0.7, Math.cos(a + Math.PI / 4) * side * 0.707); g.add(p2);
      }
      for (let i = 0; i < pieces; i++) {
        const a = i * 2.4, r = side * 0.32 * Math.sqrt((i + 0.5) / pieces);
        const body = box(THREE, u * 0.8, u * 0.75, u * 1.4, i % 3 ? paint('paper.tallow') : wash); body.rotation.y = a;
        put(body, Math.cos(a) * r, u * 0.8, Math.sin(a) * r);
      }
      top = u * 1.4;
    } else grid(3, u * 1.15, u * 1.15, u * 1.05, (i) => box(THREE, u * 1.05, u * 1.0, u * 1.05, i % 2 ? wash : darker(THREE, wash, 0.88)));
    if (extra > 1) { g.scale.setScalar(extra); top *= extra; }
    return { group: g, topM: top };
  }

  /**
   * A town's stock as piles in a ring round `at.c` (the middle of its hex), leaving
   * the road clear: one pile a good, in the commodities' own order, each with its
   * name and count over it. Returns { group, spotOf(commodityId) }.
   */
  function piles(THREE, town, at) {
    const P = TL().piles, g = new THREE.Group(), spots = new Map();
    /* livestock are not piled: they stand in their pastures (data/husbandry.json, drawn by docs/js/wildlife.js) */
    const held = D().commodities.filter((c) => (town.stock[c.id] || 0) > 0 && c.category !== 'livestock');
    const from = (P.arcDeg[0] * Math.PI) / 180, span = ((P.arcDeg[1] - P.arcDeg[0]) * Math.PI) / 180;
    const n = Math.max(held.length, 8);
    const angleOf = (k) => at.roadAngle + from + (span * (k + 0.5)) / n;
    held.forEach((c, k) => {
      const a = angleOf(k), r = at.R * P.ring * (1 + 0.32 * (k % 2));
      const x = at.c.x + Math.cos(a) * r, z = at.c.z + Math.sin(a) * r, y = at.H(x, z);
      const p = pileOf(THREE, c, town.stock[c.id]);
      p.group.position.set(x, y, z); p.group.rotation.y = -a;
      g.add(p.group);
      const label = tag(THREE, `${c.name} ${town.stock[c.id]}`, 1.2, 0.26, { alpha: 0.78 });
      label.position.set(x, y + p.topM + 0.75, z);
      g.add(label);
      spots.set(c.id, { x, y, z });
    });
    /* where goods not yet held would go: the next free place round the ring */
    const next = () => { const a = angleOf(held.length), r = at.R * P.ring; return { x: at.c.x + Math.cos(a) * r, z: at.c.z + Math.sin(a) * r, y: 0 }; };
    return { group: g, spotOf: (id) => spots.get(id) || next(id) };
  }

  /* ------------------------------------------------------------ a field, and scaffolding */

  /**
   * The grown plants of a crop's bed (components.json townLife.field.crops), or null where it has none or the
   * reader asked for the built ones. A crop's model has three stages: the seedling, the plant grown and green
   * (in ear, in flower) and the ripe one; a kitchen garden has a kind a row instead, which only grow bigger.
   */
  function cropPlants(THREE, crop, F, frac, ripe) {
    const C = (F.crops || {})[crop.crop], FF = global.FloraForm;
    if (!C || !FF || !FF.wears(C.model)) return null;
    const [w, d] = F.sizeM, plants = [], stage = ripe ? 2 : frac >= 0.5 ? 1 : 0;
    const roll = (a, b, k) => { const v = Math.sin(a * 127.1 + b * 311.7 + k * 74.7) * 43758.5453; return v - Math.floor(v); };
    const ink = (hex, t) => { const n = parseInt(hex.slice(1), 16); return [16, 8, 0].map((s) => Math.min(1, (((n >> s) & 255) / 255) * t)); };
    let topM = 0; const feet = [];
    for (let r = 0; r < C.rows; r++) {
      const K = C.kinds ? C.kinds[r % C.kinds.length] : C, n = K.perRow, tall = F.sproutM + (K.grownM - F.sproutM) * frac;
      for (let k = 0; k < n; k++) {
        const h = tall * (0.88 + 0.2 * roll(k, r, 1)), t = 0.93 + 0.14 * roll(k, r, 2), step = [w * 0.92 / n, d * 0.92 / C.rows], st = C.kinds ? K.stage : stage;
        const leaf = Array.isArray(K.leaf) ? K.leaf[stage] : K.leaf, bloom = Array.isArray(K.bloom) ? K.bloom[stage] : K.bloom;
        const x = -w * 0.46 + step[0] * (k + 0.5 + 0.22 * (roll(k, r, 3) - 0.5)), z = -d * 0.46 + step[1] * (r + 0.5 + 0.1 * (roll(k, r, 4) - 0.5));
        plants.push({ stage: st, x, y: F.till.lowM + F.till.ridgeM - 0.02, z, h, turn: 6.283 * roll(k, r, 5), leaf: ink(leaf, t), bloom: bloom ? ink(bloom, t) : null });
        feet.push([x, z]); topM = Math.max(topM, h);
      }
    }
    let poles = null;
    if (C.poleM) { // hops climb: a pole to every plant, up from the day it is sown
      poles = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.035, 0.05, C.poleM, 5), mat(THREE, C.pole), feet.length);
      feet.forEach(([x, z], n) => poles.setMatrixAt(n, new THREE.Matrix4().makeTranslation(x, C.poleM / 2, z)));
      poles.frustumCulled = false; poles.castShadow = true; topM = Math.max(topM, C.poleM);
    }
    return { model: C.model, plants, poles, topM };
  }

  /** The tilled soil a grown crop stands in: a ridge a row with furrows between, in the drawn surface components.json field.till names. One for all beds with as many rows. */
  const tilths = new Map();
  function tilth(THREE, F, rows) {
    if (tilths.has(rows)) return tilths.get(rows);
    const [w, d] = F.sizeM, S = F.till, out = [], n = rows * 6;
    const up = (t) => (S.lowM + S.ridgeM * (0.5 - 0.5 * Math.cos(6.2832 * Math.max(0, Math.min(rows, ((t - 0.04) / 0.92) * rows)))));
    const at = [0]; for (let k = 0; k <= n; k++) at.push(0.02 + (0.96 * k) / n); at.push(1);
    const xs = [-w / 2, -w / 2 + 0.12, w / 2 - 0.12, w / 2], y = (i, k) => (i === 0 || i === 3 || k === 0 || k === at.length - 1 ? -0.1 : up(at[k]));
    for (let k = 0; k < at.length - 1; k++) for (let i = 0; i < 3; i++) {
      const P = (a, b) => [xs[a], y(a, b), -d / 2 + d * at[b]];
      out.push(...P(i, k), ...P(i, k + 1), ...P(i + 1, k + 1), ...P(i, k), ...P(i + 1, k + 1), ...P(i + 1, k));
    }
    const geo = new THREE.BufferGeometry(), SF = global.Surfaces; geo.setAttribute('position', new THREE.Float32BufferAttribute(out, 3)); geo.computeVertexNormals();
    let m = mat(THREE, S.colour);
    if (SF) {
      geo.setAttribute('uv', new THREE.Float32BufferAttribute(out.flatMap((v, k) => (k % 3 === 0 ? [v / S.surface.tileM, out[k + 2] / S.surface.tileM] : [])), 2));
      if (!tilths.has('paint')) {
        const px = 256, t = new THREE.DataTexture(SF.draw(S.surface, S.colour, px, { hatch: false, seed: 11 }).colour, px, px, THREE.RGBAFormat);
        t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.encoding = THREE.sRGBEncoding; t.needsUpdate = true;
        tilths.set('paint', new THREE.MeshLambertMaterial({ map: t }));
      }
      m = tilths.get('paint');
    }
    tilths.set(rows, { geo, m });
    return tilths.get(rows);
  }

  /** A sown crop as a tilled bed, its plants grown to the share of its rounds gone, green until ripe. */
  function field(THREE, crop) {
    const F = TL().field, g = new THREE.Group();
    const [w, d] = F.sizeM;
    const total = Math.max(1, crop.rounds || crop.roundsLeft || 1);
    const frac = crop.roundsLeft <= 0 ? 1 : Math.max(0, Math.min(1, 1 - crop.roundsLeft / total));
    const bed = box(THREE, w, 0.12, d, F.soil); bed.position.y = 0.04;
    const ripe = crop.roundsLeft <= 0;
    const colour = ripe ? F.ripe : F.green;
    const h = F.sproutM + (F.grownM - F.sproutM) * frac;
    const grown = cropPlants(THREE, crop, F, frac, ripe), FF = global.FloraForm, cones = new THREE.Group();
    if (!grown) g.add(bed);
    g.userData.frac = frac; g.userData.topM = grown ? grown.topM : h;
    if (grown) { // what the bed is pointed at by: a box as tall as the crop, never drawn
      const feel = new THREE.Mesh(new THREE.BoxGeometry(w, Math.max(0.2, grown.topM), d), new THREE.MeshBasicMaterial({ visible: false }));
      feel.position.y = Math.max(0.2, grown.topM) / 2; g.add(feel);
      const soil = tilth(THREE, F, F.crops[crop.crop].rows), earth = new THREE.Mesh(soil.geo, soil.m); earth.receiveShadow = true; g.add(earth);
      FF.till(grown.model);
      const stand = (f) => { g.remove(cones); g.add(FF.sow(THREE, grown.model, f, grown.plants)); if (grown.poles) g.add(grown.poles); };
      if (FF.isReady(grown.model)) { FF.load(THREE, grown.model, stand); return g; }
      FF.load(THREE, grown.model, stand);
    }
    g.add(cones);
    const geo = new THREE.ConeGeometry(0.11 + 0.1 * frac, 1, 5);
    for (let r = 0; r < F.rows; r++) {
      const ridge = box(THREE, w * 0.94, 0.07, 0.18, darker(THREE, F.soil, 0.8)); ridge.position.set(0, 0.13, -d / 2 + (d * (r + 0.5)) / F.rows); if (!grown) cones.add(ridge);
      for (let k = 0; k < F.plantsPerRow; k++) {
        const m = new THREE.Mesh(geo, mat(THREE, (k + r) % 4 ? colour : darker(THREE, colour, 0.85)));
        const hh = h * (0.85 + 0.3 * (((k * 7 + r * 3) % 5) / 5));
        m.scale.set(1, hh, 1);
        m.position.set(-w / 2 + (w * (k + 0.5)) / F.plantsPerRow, 0.16 + hh / 2, -d / 2 + (d * (r + 0.5)) / F.rows);
        cones.add(m);
      }
    }
    return g;
  }

  /** The poles and ledgers round a building going up: as tall as the finished building, boarded up to the height built. `bounds` is { x0, x1, z0, z1, top } in the building's frame. */
  function scaffold(THREE, bounds, frac) {
    const S = TL().site, g = new THREE.Group(), wood = paint('ink.tints.55'), r = S.scaffoldM / 2;
    const { x0, x1, z0, z1, top } = bounds, m = 0.35;
    const xs = [x0 - m, x1 + m], zs = [z0 - m, z1 + m];
    for (const x of xs) for (const z of zs) { const p = rod(THREE, r, top + 0.6, wood); p.position.set(x, (top + 0.6) / 2, z); g.add(p); }
    const levels = Math.max(1, Math.ceil(top / 1.6));
    for (let k = 1; k <= levels; k++) {
      const y = Math.min(top + 0.3, k * 1.6);
      if (y > top * frac + 1.7 && k > 1) break;
      for (const z of zs) { const l = box(THREE, xs[1] - xs[0], S.scaffoldM, S.scaffoldM, wood); l.position.set(0 + (x0 + x1) / 2, y, z); g.add(l); }
      for (const x of xs) { const l = box(THREE, S.scaffoldM, S.scaffoldM, zs[1] - zs[0], wood); l.position.set(x, y, (z0 + z1) / 2); g.add(l); }
    }
    return g;
  }

  /* ------------------------------------------------------------ a town's workers */

  /**
   * Keeps the figures of every drawn town's workers. Lives outside the stage
   * world.js rebuilds on every refresh, so a worker walking to a job keeps
   * walking through it.
   *
   *   opts: { H(x, z), mine: seat index whose moves make a sound }
   *   .sync(seat, town, place)  the town as the table has it now; place: { hall, middle, clear(from, to), spotOf(action), pileOf(id), stand(spot, k) }
   *   .did(seat, action)        the move the next sync's hours were spent on
   *   .update(dt)
   *   .hide(seat), .clear()
   */
  function crew(THREE, parent, opts) {
    const o = opts || {};
    const group = new THREE.Group(); group.name = 'townlife-crew'; parent.add(group);
    const pops = new THREE.Group(); pops.name = 'townlife-pops'; parent.add(pops);
    const seats = new Map();   // seat -> { round, people, workers: [...], spent, stock, coin, pending }
    const H = o.H || (() => 0);
    const secPerHour = () => PM().onScreenSecondsPerHour;

    function moodOf(town) {
      const R = D().rules.population.starvation;
      if (town.unrest >= R.unrestToRiot) return 'riot';
      const need = global.Engine && global.Engine.foodNeed ? global.Engine.foodNeed(town) : 0;
      const held = global.Bots && global.Bots.foodHeld ? global.Bots.foodHeld(town) : Infinity;
      if (town.unrest > 0 || held < need) return 'slump';
      return 'ok';
    }
    function hoursTag(w) {
      const left = Math.max(0, w.hours - w.used);
      const text = w.away ? 'on the road' : `${+left.toFixed(1)}h left`;
      if (w.tag && w.tag.userData.text === text) return;
      if (w.tag) { w.g.remove(w.tag); w.tag.material.map.dispose(); w.tag.material.dispose(); }
      const T = PM().tag;
      w.tag = tag(THREE, text, T.widthM, T.heightM, { alpha: left > 0 ? 0.88 : 0.55 });
      w.tag.position.y = w.H + T.aboveHeadM;
      w.g.add(w.tag);
    }
    function stockOf(town) { return { stock: Object.assign({}, town.stock), coin: town.coin }; }
    /** What a move changed in a town, as a pop: the goods it gave (or took) and the coin. */
    function changes(before, town) {
      const out = [];
      for (const c of D().commodities) { const d = (town.stock[c.id] || 0) - (before.stock[c.id] || 0); if (d) out.push({ d, text: `${d > 0 ? '+' : ''}${d} ${c.name}` }); }
      const coin = town.coin - before.coin;
      return { goods: out.filter((x) => x.d > 0).map((x) => x.text).slice(0, 2), spent: out.filter((x) => x.d < 0).map((x) => x.text).slice(0, 1), coin };
    }

    function sync(seat, town, place) {
      let s = seats.get(seat);
      const dice = (town.dice || []).map((d) => d.value);
      const home = Math.max(0, town.workers - (town.trader ? 1 : 0));
      const fresh = !s || s.round !== town.round || s.people !== town.peopleId || s.diceKey !== dice.join(',') || town.effortSpent < s.spent;
      if (!s) { s = { workers: [], pending: null, place }; seats.set(seat, s); }
      s.place = place;
      if (fresh) {
        s.round = town.round; s.people = town.peopleId; s.diceKey = dice.join(','); s.spent = 0; s.snap = stockOf(town);
        /* the workers at home: as many as rolled dice, or as live in the town when it rolled none (a quiet town) */
        const n = Math.max(dice.length, Math.min(home, 24));
        while (s.workers.length > n) { const w = s.workers.pop(); group.remove(w.g); }
        for (let k = 0; k < n; k++) {
          if (!s.workers[k]) {
            const g = person(THREE, { people: town.peopleId, role: 'worker', seed: seat * 31 + k });
            group.add(g);
            const at = place.stand(place.hall, k, n);
            g.position.set(at.x, H(at.x, at.z), at.z);
            s.workers[k] = { g, k, x: at.x, z: at.z, H: g.userData.person.H, task: null, to: null };
          }
          const w = s.workers[k];
          if (w.g.userData.person && w.g.userData.people !== town.peopleId && w.g.userData.people) {
            /* a town that changed people (a new game) gets new figures */
            group.remove(w.g); w.g = person(THREE, { people: town.peopleId, role: 'worker', seed: seat * 31 + k }); group.add(w.g);
          }
          w.g.userData.people = town.peopleId;
          w.hours = dice[k] || 0; w.used = 0; w.task = null;
          const at = place.stand(place.hall, k, n);
          w.to = { x: at.x, z: at.z }; w.idle = { x: at.x, z: at.z };
          /* a new day: everybody back to the hall first */
          w.queue = [{ kind: 'walk', to: w.idle }];
          hold(THREE, w.g, null);
          hoursTag(w);
        }
        young(s, seat, town, place, n);
      }
      s.mood = moodOf(town);
      /* hours spent since the last look: which workers' dice they came off, and where they go to do it */
      const spent = town.effortSpent || 0;
      if (spent > s.spent + 1e-9) {
        const h = spent - s.spent, action = s.pending, spot = place.spotOf(action), motion = motionOf(action);
        const used = s.workers.map((w) => w.used), took = allocate(s.workers.map((w) => w.hours), used, h);
        s.workers.forEach((w, k) => { w.used = used[k]; });
        const ch = changes(s.snap, town);
        const carry = ch.goods.length && action && action.kind === 'job' ? D().commodities.find((c) => ch.goods[0].endsWith(` ${c.name}`)) : null;
        took.forEach(({ k, h: hh }, n) => {
          const w = s.workers[k]; if (!w) return;
          const at = place.stand(spot, n, took.length);
          w.queue.push({ kind: 'walk', to: at }, { kind: 'work', motion, seconds: Math.max(1.2, hh * secPerHour()), face: spot, action });
          if (carry && n === 0) { const ps = place.pileOf(carry.id); w.queue.push({ kind: 'carry', to: ps, hex: paint(`categories.${carry.category}`) }); }
          w.queue.push({ kind: 'walk', to: w.idle });
          hoursTag(w);
        });
        if (spot) {
          const text = ch.goods.length ? ch.goods.join(', ') : ch.coin > 0 ? `+${ch.coin}${D().rules.currency.symbol}` : ch.spent.length ? ch.spent[0] : `${+h.toFixed(1)}h`;
          pop(THREE, pops, text, { x: spot.x, y: H(spot.x, spot.z), z: spot.z }, true);
          if (seat === o.mine) sound(ch.coin > 0 ? 'coin' : 'job');
        }
        s.pending = null;
      } else if (s.pending && s.snap) {
        /* a move that spent no hours - a sale, a purchase - still leaves its mark */
        const ch = changes(s.snap, town), spot = place.spotOf(s.pending);
        if (spot && (ch.coin || ch.goods.length || ch.spent.length)) {
          const text = ch.coin > 0 ? `+${ch.coin}${D().rules.currency.symbol}` : ch.goods.length ? ch.goods.join(', ') : ch.coin < 0 ? `${ch.coin}${D().rules.currency.symbol}` : ch.spent[0];
          pop(THREE, pops, text, { x: spot.x, y: H(spot.x, spot.z), z: spot.z }, true);
          if (seat === o.mine) sound(ch.coin > 0 ? 'coin' : 'job');
          /* whoever traded stands at the stall a while (townLife.life.stall), so the stall shows who is really trading */
          const L = TL().life, w0 = s.workers[0];
          if (L && w0 && spot === place.stall) {
            const at = place.stand(spot, 0, 1);
            w0.queue.push({ kind: 'walk', to: at }, { kind: 'work', motion: 'trade', seconds: L.stall.lingerS, face: spot, action: s.pending }, { kind: 'walk', to: w0.idle });
          }
          s.pending = null;
        }
      }
      s.spent = spent; s.snap = stockOf(town);
      for (const w of [...s.workers, ...s.young]) w.g.visible = true;
    }

    /** Without the ring that marks a worker. */
    const bare = (root) => { for (const c of [...root.parent.children]) if (c.isMesh && c !== root) root.parent.remove(c); };
    /** The town's children, when the extras are on: nobody's workers, playing near the hall. */
    function young(s, seat, town, place, workers) {
      const X = extras(), n = X && X.people.includes(town.peopleId) ? Math.min(X.young.most, Math.floor(workers / X.young.perWorkers)) : 0; s.young = s.young || [];
      const homes = n ? near(place, n) : [];   // a child with nowhere clear to play stays in
      while (s.young.length > homes.length) group.remove(s.young.pop().g);
      homes.forEach((at, k) => {
        const y = s.young[k]; if (y) { y.clear = place.clear; if (!place.clear(y.g.position, y.g.position) || !place.clear(y.idle, y.idle)) { y.g.position.set(at.x, H(at.x, at.z), at.z); y.idle = y.to = at; } return; }
        const g = person(THREE, { people: town.peopleId, role: 'worker', seed: seat * 31 + k, dress: { model: X.children[(seat * 2 + k) % X.children.length] }, onHero: bare });
        g.position.set(at.x, H(at.x, at.z), at.z); group.add(g); s.young.push({ g, clear: place.clear, idle: at, to: at, wait: k * 2 });
      });
    }
    /** Up to n places to play, a few steps apart, as near the hall as they are clear of every building. */
    function near(place, n) {
      const h = place.hall, m = place.middle || h, a0 = Math.atan2(m.z - h.z, m.x - h.x), L = [];
      for (let r = 4; r < 40 && L.length < n; r += 1.5) for (let q = 0; q < 24 && L.length < n; q++) {
        const a = a0 + (q % 2 ? -1 : 1) * Math.ceil(q / 2) * (Math.PI / 12), at = { x: h.x + Math.cos(a) * r, z: h.z + Math.sin(a) * r };
        if (place.clear(at, at) && !L.some((o) => Math.hypot(o.x - at.x, o.z - at.z) < 1.8)) L.push(at);
      }
      return L;
    }
    /** One frame of a child: a run or a walk to somewhere near, then a stop to look about; close to home when the town is hungry or in unrest. */
    function play(y, s, dt, look) {
      const G = PM().gait, X = extras(), p = y.g.position, dx = y.to.x - p.x, dz = y.to.z - p.z, d = Math.hypot(dx, dz), ok = s.mood === 'ok'; let st = { walking: false, motion: null, mood: ok ? 'ok' : 'slump' };
      if (d > 0.1) { const v = y.run ? Math.max(G.walkSpeed * 1.15, PM().heroes.runAboveMps * 1.05) : G.walkSpeed * 0.5, k = Math.min(1, (v * dt) / d); p.x += dx * k; p.z += dz * k; y.g.rotation.y = Math.atan2(dx, dz); st = { walking: true, speed: v, mood: 'ok' }; }
      else if ((y.wait -= dt) <= 0 && ok && X) { const a = Math.random() * Math.PI * 2, r = Math.sqrt(Math.random()) * X.young.wanderM; const to = { x: y.idle.x + Math.cos(a) * r, z: y.idle.z + Math.sin(a) * r }; if (y.clear(p, to)) { y.to = to; y.run = Math.random() < X.young.runAt; y.wait = 1.5 + Math.random() * 5; } }
      else if (look && ok) y.g.rotation.y = Math.atan2(look.x - p.x, look.z - p.z);
      animate(y.g, st, dt); p.y = H(p.x, p.z) + (y.g.userData.bob || 0);
    }

    function did(seat, action) { const s = seats.get(seat); if (s) s.pending = action; }
    function hide(seat) { const s = seats.get(seat); if (s) for (const w of [...s.workers, ...(s.young || [])]) w.g.visible = false; }
    function clear() { for (const s of seats.values()) for (const w of [...s.workers, ...(s.young || [])]) group.remove(w.g); seats.clear(); }

    function update(dt, look) {
      const G = PM().gait;
      for (const s of seats.values()) {
        for (const w of s.workers) {
          if (!w.g.visible) continue;
          const p = w.g.position;
          let st = { walking: false, motion: null, mood: s.mood };
          /* the next thing to do, when the last is done */
          if (!w.task && w.queue.length) { w.task = w.queue.shift(); w.task.t = 0; }
          const t = w.task;
          let target = t && (t.kind === 'walk' || t.kind === 'carry') ? t.to : null;
          if (!t && s.mood === 'ok' && w.hours - w.used > 0) {
            /* idle, with hours to spend: an aimless turn near the hall */
            w.wait = (w.wait || 0) - dt;
            if (w.wait <= 0) { const a = Math.random() * Math.PI * 2, r = Math.random() * PM().mood.idleWanderM; w.to = { x: w.idle.x + Math.cos(a) * r, z: w.idle.z + Math.sin(a) * r }; w.wait = 4 + Math.random() * 6; }
            target = w.to;
          }
          if (target) {
            const dx = target.x - p.x, dz = target.z - p.z, d = Math.hypot(dx, dz);
            const speed = t && t.kind === 'carry' ? G.carrySpeed : t ? G.walkSpeed : G.walkSpeed * 0.5;
            if (d > 0.08) {
              const k = Math.min(1, (speed * dt) / d);
              p.x += dx * k; p.z += dz * k;
              w.g.rotation.y = Math.atan2(dx, dz);
              st = { walking: true, speed, mood: s.mood, carry: t && t.kind === 'carry' };
              if (t && t.kind === 'carry') hold(THREE, w.g, 'load', t.hex);
            } else if (t) { w.task = null; if (t.kind === 'carry') hold(THREE, w.g, null); }
          } else if (t && t.kind === 'work') {
            t.t += dt;
            const m = PM().motions[t.motion];
            hold(THREE, w.g, m && m.held && m.held !== 'load' ? m.held : null);
            if (t.face) w.g.rotation.y = Math.atan2(t.face.x - p.x, t.face.z - p.z);
            st = { walking: false, motion: t.motion, mood: s.mood };
            if (t.t >= t.seconds) { w.task = null; hold(THREE, w.g, null); }
          } else if (!t && look) {
            /* standing: turned towards you, unless slumped */
            if (s.mood === 'ok') w.g.rotation.y = Math.atan2(look.x - p.x, look.z - p.z);
          }
          if (!t && w.queue.length === 0 && w.g.userData.person.heldWhat === 'load') hold(THREE, w.g, null);
          animate(w.g, st, dt);
          p.y = H(p.x, p.z) + (w.g.userData.bob || 0);
        }
        for (const y of s.young || []) if (y.g.visible) play(y, s, dt, look);
      }
      stepPops(pops, dt);
    }

    /**
     * Who is working right now, for the scene's smoke and sound (docs/js/scenelife.js):
     * [{ action, face }] for every worker of a seat in the middle of a task of work,
     * `face` the spot they are working at. Nothing is invented: it is the queue the
     * moves above made.
     */
    function busy(seat) {
      const s = seats.get(seat), out = [];
      if (!s) return out;
      for (const w of s.workers) if (w.g.visible && w.task && w.task.kind === 'work' && w.task.action) out.push({ action: w.task.action, face: w.task.face });
      return out;
    }

    /** For a proof or a check: every worker's hours, what they are doing and where. */
    function state(seat) {
      const s = seats.get(seat);
      if (!s) return null;
      return { mood: s.mood, workers: s.workers.map((w) => ({ hours: w.hours, used: w.used, doing: w.task ? w.task.kind + (w.task.motion ? `:${w.task.motion}` : '') : w.queue.length ? 'queued' : 'idle', x: +w.g.position.x.toFixed(2), z: +w.g.position.z.toFixed(2), held: w.g.userData.person.heldWhat })) };
    }

    /** Every worker of a seat straight to where their day's walking ends: for a proof, or a screen coming back after a long while. */
    function settle(seat) {
      const s = seats.get(seat);
      if (!s) return;
      for (const w of s.workers) { w.task = null; w.queue = []; hold(THREE, w.g, null); w.g.position.x = w.idle.x; w.g.position.z = w.idle.z; w.to = { ...w.idle }; }
    }

    /** For a proof: every walk a seat's workers are on ends where it is going, and the work after it starts there. */
    function hurry(seat) {
      const s = seats.get(seat);
      if (!s) return;
      for (const w of s.workers) {
        for (let n = 0; n < 4; n++) {
          if (!w.task && w.queue.length) { w.task = w.queue.shift(); w.task.t = 0; }
          if (!w.task || (w.task.kind !== 'walk' && w.task.kind !== 'carry')) break;
          w.g.position.x = w.task.to.x; w.g.position.z = w.task.to.z; w.task = null;
        }
      }
    }

    return { group, pops, sync, did, hide, clear, update, state, busy, settle, hurry, pop: (text, at, good) => pop(THREE, pops, text, at, good) };
  }

  /* ------------------------------------------------------------ the dice tray */

  /** A die's shape: its faces grouped off a polyhedron, each face numbered into one cell of an atlas. */
  const dieGeos = new Map();
  function dieGeometry(THREE, n) {
    if (dieGeos.has(n)) return dieGeos.get(n);
    let base;
    if (n === 4) base = new THREE.TetrahedronGeometry(0.62);
    else if (n === 6) base = new THREE.BoxGeometry(0.72, 0.72, 0.72);
    else if (n === 8) base = new THREE.OctahedronGeometry(0.58);
    else if (n === 12) base = new THREE.DodecahedronGeometry(0.56);
    else if (n === 20) base = new THREE.IcosahedronGeometry(0.58);
    else {
      /* the d10: a pentagonal trapezohedron, ten kites */
      const h = 0.065, Hh = (h * (1 + Math.cos(Math.PI / 5))) / (1 - Math.cos(Math.PI / 5)), r = 0.5, v = [];
      const U = (i) => [r * Math.cos((i * 2 * Math.PI) / 5), h, r * Math.sin((i * 2 * Math.PI) / 5)];
      const L = (i) => [r * Math.cos((i * 2 * Math.PI) / 5 + Math.PI / 5), -h, r * Math.sin((i * 2 * Math.PI) / 5 + Math.PI / 5)];
      const T = [0, Hh, 0], B = [0, -Hh, 0];
      const tri = (a, b, c) => v.push(...a, ...b, ...c);
      for (let i = 0; i < 5; i++) {
        tri(T, U(i + 1), L(i)); tri(T, L(i), U(i));
        tri(B, L(i), U(i + 1)); tri(B, L(i + 1), L(i)); tri(B, U(i + 1), L(i + 1));
      }
      base = new THREE.BufferGeometry(); base.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
      n = 10;
    }
    const geo = base.index ? base.toNonIndexed() : base;
    geo.computeVertexNormals();
    const pos = geo.attributes.position, tris = pos.count / 3;
    const faces = [];
    const vec = (i) => new THREE.Vector3(pos.getX(i), pos.getY(i), pos.getZ(i));
    for (let t = 0; t < tris; t++) {
      const a = vec(t * 3), b = vec(t * 3 + 1), c = vec(t * 3 + 2);
      const nrm = new THREE.Vector3().subVectors(b, a).cross(new THREE.Vector3().subVectors(c, a)).normalize();
      let f = faces.find((x) => x.n.dot(nrm) > 0.985);
      if (!f) { f = { n: nrm, tris: [], pts: [] }; faces.push(f); }
      f.tris.push(t); f.pts.push(a, b, c);
    }
    /* each face's own flat frame, numbered into its cell of an atlas cols x cols */
    const cols = Math.ceil(Math.sqrt(faces.length)), uv = new Float32Array(pos.count * 2);
    faces.forEach((f, i) => {
      const ctr = f.pts.reduce((s, p) => s.add(p), new THREE.Vector3()).multiplyScalar(1 / f.pts.length);
      const up = Math.abs(f.n.y) < 0.9 ? new THREE.Vector3(0, 1, 0) : new THREE.Vector3(0, 0, -1);
      const u = new THREE.Vector3().crossVectors(up, f.n).normalize(), vv = new THREE.Vector3().crossVectors(f.n, u).normalize();
      let ext = 0; for (const p of f.pts) { const d = p.clone().sub(ctr); ext = Math.max(ext, Math.abs(d.dot(u)), Math.abs(d.dot(vv))); }
      const cx = i % cols, cy = Math.floor(i / cols);
      for (const t of f.tris) for (let j = 0; j < 3; j++) {
        const p = vec(t * 3 + j).sub(ctr);
        uv[(t * 3 + j) * 2] = (cx + 0.5 + (p.dot(u) / ext) * 0.5) / cols;
        uv[(t * 3 + j) * 2 + 1] = 1 - (cy + 0.5 - (p.dot(vv) / ext) * 0.5) / cols;
      }
      f.ctr = ctr; f.u = u; f.v = vv; f.number = i + 1;
    });
    geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    const out = { geo, faces, cols, n: faces.length };
    dieGeos.set(n, out);
    return out;
  }
  const atlases = new Map();
  function dieAtlas(THREE, dg, bg, ink) {
    const key = `${dg.n}|${bg}|${ink}`;
    if (atlases.has(key)) return atlases.get(key);
    const cell = 128, c = document.createElement('canvas'); c.width = c.height = cell * dg.cols;
    const g = c.getContext('2d');
    g.fillStyle = bg; g.fillRect(0, 0, c.width, c.height);
    dg.faces.forEach((f, i) => {
      const x = (i % dg.cols) * cell, y = Math.floor(i / dg.cols) * cell, n = f.number;
      g.fillStyle = ink;
      if (dg.n === 6) {
        const P = { 1: [[2, 2]], 2: [[1, 1], [3, 3]], 3: [[1, 1], [2, 2], [3, 3]], 4: [[1, 1], [3, 1], [1, 3], [3, 3]], 5: [[1, 1], [3, 1], [2, 2], [1, 3], [3, 3]], 6: [[1, 1], [3, 1], [1, 2], [3, 2], [1, 3], [3, 3]] }[n];
        for (const [px, py] of P) { g.beginPath(); g.arc(x + (cell * px) / 4, y + (cell * py) / 4, cell * 0.09, 0, Math.PI * 2); g.fill(); }
      } else {
        g.font = `700 ${Math.round(cell * (dg.n > 8 ? 0.3 : 0.4))}px Georgia, "Times New Roman", serif`; g.textAlign = 'center'; g.textBaseline = 'middle';
        g.fillText(String(n), x + cell / 2, y + cell / 2 + (dg.n === 4 ? cell * 0.05 : 0));
        if (n === 6 || n === 9) g.fillRect(x + cell * 0.42, y + cell * 0.68, cell * 0.16, cell * 0.03);
      }
    });
    const tex = new THREE.CanvasTexture(c); tex.encoding = THREE.sRGBEncoding; tex.anisotropy = 4;
    atlases.set(key, tex);
    return tex;
  }
  /** Turn a die so that face `n` is up and its number reads towards the camera (from +z). */
  function landing(THREE, dg, n, yaw) {
    const f = dg.faces.find((x) => x.number === n) || dg.faces[0];
    const q1 = new THREE.Quaternion().setFromUnitVectors(f.n, new THREE.Vector3(0, 1, 0));
    const v = f.v.clone().applyQuaternion(q1); v.y = 0; v.normalize();
    const q2 = new THREE.Quaternion().setFromUnitVectors(v, new THREE.Vector3(0, 0, -1));
    const q3 = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw || 0);
    return q3.multiply(q2).multiply(q1);
  }

  const MODE_KEY = 'game1.world.dice';
  function diceMode() { try { const v = global.localStorage && global.localStorage.getItem(MODE_KEY); return v === 'fast' || v === 'off' ? v : 'on'; } catch (e) { return 'on'; } }
  function setDiceMode(v) { try { global.localStorage.setItem(MODE_KEY, v); } catch (e) { /* lasts as long as the tab */ } }
  const lessMotion = () => !!(global.matchMedia && global.matchMedia('(prefers-reduced-motion: reduce)').matches);

  /**
   * The tray's bed: velvet, from components.json townLife.dice.felt. A deep
   * colour, its sheen (the bright edge velvet takes where the light grazes it)
   * and a fine nap - a grain drawn once from a fixed seed, so it is the same
   * cloth every time.
   */
  function velvet(THREE, f) {
    const colour = paint(f.colour || 'inks.oxide'), nap = f.nap === undefined ? 0.08 : f.nap;
    const opts = { color: colour, roughness: 1, metalness: 0 };
    if (typeof document !== 'undefined' && nap > 0) {
      const c = document.createElement('canvas'); c.width = c.height = 128;
      const g = c.getContext('2d'), img = g.createImageData(128, 128);
      let seed = 0x9e3779b9;
      const rnd = () => { seed ^= seed << 13; seed ^= seed >>> 17; seed ^= seed << 5; return ((seed >>> 0) % 10000) / 10000; };
      for (let i = 0; i < 128 * 128; i++) { const v = Math.round(255 * (1 - nap + nap * 2 * rnd()) / (1 + nap)); img.data[i * 4] = img.data[i * 4 + 1] = img.data[i * 4 + 2] = v; img.data[i * 4 + 3] = 255; }
      g.putImageData(img, 0, 0);
      const tex = new THREE.CanvasTexture(c); tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(6, 3);
      opts.map = tex;
    }
    if (THREE.MeshPhysicalMaterial) return new THREE.MeshPhysicalMaterial(Object.assign(opts, { sheen: f.sheenStrength === undefined ? 1 : f.sheenStrength, sheenRoughness: 0.45, sheenColor: new THREE.Color(paint(f.sheen || f.colour || 'inks.oxide')) }));
    return new THREE.MeshStandardMaterial(opts);
  }

  /**
   * The dice tray: its own little scene, drawn over the world at the foot of
   * the view. .morning(town) rolls the labour dice the table rolled;
   * .night(roll, name, place) the blue, red and green of one market line, with
   * the sum read off the swing ruler. .skip() settles them at once, and a
   * second skip puts them away.
   */
  function tray(THREE) {
    const K = TL().dice;
    const scene = new THREE.Scene();
    scene.add(new THREE.HemisphereLight(0xffffff, 0x5a5048, 0.75));
    const sun = new THREE.DirectionalLight(0xffffff, 0.75); sun.position.set(-2, 6, 4); scene.add(sun);
    const camera = new THREE.PerspectiveCamera(30, 2.4, 0.1, 50);
    camera.position.set(0, 5.6, 4.9); camera.lookAt(0, 0, 0.1);
    const [tw, td] = K.trayM;
    const wood = paint('ink.tints.70');
    const trayG = new THREE.Group(); scene.add(trayG);
    const base = new THREE.Mesh(boxGeo(THREE, tw, 0.08, td), velvet(THREE, K.felt || {})); base.position.y = -0.04; trayG.add(base);
    for (const [w, d, x, z] of [[tw + 0.16, 0.08, 0, td / 2 + 0.04], [tw + 0.16, 0.08, 0, -td / 2 - 0.04], [0.08, td, tw / 2 + 0.04, 0], [0.08, td, -tw / 2 - 0.04, 0]]) { const r = box(THREE, w, 0.18, d, wood); r.position.set(x, 0.05, z); trayG.add(r); }
    let dice = [], caption = null, ruler = null, life = null, room = null;

    /* the room the tray takes on the screen, as furniture the HUD keeps its cards off (docs/js/hud.js): an empty box laid
       where the tray is drawn, while it is up. A card that floated over the tray hid the dice. */
    function roomAt(left, top, w, h) {
      if (typeof document === 'undefined' || !document.body) return;
      if (!room) {
        room = document.createElement('div'); room.className = 'dice-tray-room'; room.setAttribute('data-hud-furniture', ''); room.setAttribute('aria-hidden', 'true');
        room.style.cssText = 'position:fixed;pointer-events:none;z-index:0;display:none;'; document.body.appendChild(room);
      }
      const at = `${Math.round(left)},${Math.round(top)},${Math.round(w)},${Math.round(h)}`;
      if (room.dataset.at === at && room.style.display === 'block') return;
      room.dataset.at = at;
      Object.assign(room.style, { left: `${Math.round(left)}px`, top: `${Math.round(top)}px`, width: `${Math.round(w)}px`, height: `${Math.round(h)}px`, display: 'block' });
    }

    function plate(text, wM, hM, opts) {
      const o = opts || {}, c = document.createElement('canvas');
      c.width = 1024; c.height = Math.round(1024 * hM / wM);
      const g = c.getContext('2d');
      g.fillStyle = paint('paper.tallow'); g.globalAlpha = 0.94; g.fillRect(0, 0, c.width, c.height); g.globalAlpha = 1;
      g.strokeStyle = paint('ink.soot'); g.lineWidth = 4; g.strokeRect(2, 2, c.width - 4, c.height - 4);
      if (o.draw) o.draw(g, c); else {
        g.fillStyle = paint('ink.soot'); g.textAlign = 'center'; g.textBaseline = 'middle';
        const lines = String(text).split('\n');
        lines.forEach((l, i) => { g.font = `${i ? 600 : 700} ${Math.round(c.height * (lines.length > 1 ? (i ? 0.3 : 0.34) : 0.5))}px Georgia, "Times New Roman", serif`; g.fillText(l, c.width / 2, (c.height * (i + 0.5)) / lines.length + 2, c.width - 30); });
      }
      const tex = new THREE.CanvasTexture(c); tex.encoding = THREE.sRGBEncoding;
      const m = new THREE.Mesh(new THREE.PlaneGeometry(wM, hM), new THREE.MeshBasicMaterial({ map: tex, transparent: true }));
      m.rotation.x = -Math.PI / 2 + 0.75;
      return m;
    }
    function clearAll() {
      for (const d of dice) trayG.remove(d.mesh);
      if (caption) { scene.remove(caption); caption.material.map.dispose(); }
      if (ruler) { scene.remove(ruler); ruler.material.map.dispose(); }
      dice = []; caption = null; ruler = null; life = null;
      if (room) room.style.display = 'none';
    }
    /** Throw `list` = [{ faces: 6, value, colour }] into the tray; they land in a row on the values given. */
    function throwDice(list, captionText, rulerOf) {
      clearAll();
      const mode = diceMode();
      if (mode === 'off' || !list.length) return false;
      const still = lessMotion();
      const n = list.length, gap = Math.min(0.62, (tw - 0.5) / Math.max(1, n)), size = K.sizeM / 0.72;
      list.forEach((d, i) => {
        const dg = dieGeometry(THREE, d.faces);
        const ink = d.dark ? paint('paper.tallow') : paint('ink.soot');
        const mesh = new THREE.Mesh(dg.geo, new THREE.MeshLambertMaterial({ map: dieAtlas(THREE, dg, d.colour, ink), flatShading: true }));
        mesh.scale.setScalar(size * (d.faces === 6 ? 1 : 0.95));
        const face = Math.max(1, Math.min(dg.n, d.value));
        const end = new THREE.Vector3(-((n - 1) * gap) / 2 + i * gap, (d.faces === 6 ? 0.36 : d.faces === 4 ? 0.2 : 0.32) * size, 0.1 + ((i % 2) - 0.5) * 0.12);
        const yaw = Math.sin(i * 12.9898 + d.value) * 0.25;
        const q = landing(THREE, dg, face, yaw);
        const start = new THREE.Vector3(-tw / 2 + 0.2 - i * 0.05, 1.1 + i * 0.1, td / 2 - 0.2);
        const axis = new THREE.Vector3(Math.sin(i * 3.1), 1.2, Math.cos(i * 1.7)).normalize();
        trayG.add(mesh);
        dice.push({ mesh, end, q, start, axis, spin: 9 + (i % 3) * 3, delay: i * 0.06, dg, value: face });
        mesh.position.copy(still ? end : start); mesh.quaternion.copy(still ? q : new THREE.Quaternion());
      });
      caption = plate(captionText, 3.6, 0.62);
      caption.position.set(0, 0.42, -td / 2 - 0.5); scene.add(caption);
      if (rulerOf) { ruler = plate('', 3.6, 0.62, { draw: rulerOf }); ruler.position.set(0, 0.1, td / 2 + 0.5); scene.add(ruler); }
      const scale = mode === 'fast' ? K.fastScale : 1;
      life = { t: still ? K.tumbleS * scale : 0, tumble: K.tumbleS * scale, hold: K.holdS * (mode === 'fast' ? 0.6 : 1) + (rulerOf ? 1.6 : 0), still, settledOnce: still };
      if (!still) sound('dice');
      return true;
    }
    function update(dt) {
      if (!life) return;
      life.t += Math.max(0, dt);
      for (const d of dice) {
        const s = Math.max(0, Math.min(1, (life.t - d.delay) / life.tumble));
        if (life.still || s >= 1) { d.mesh.position.copy(d.end); d.mesh.quaternion.copy(d.q); continue; }
        const e = 1 - Math.pow(1 - s, 2.2);
        d.mesh.position.lerpVectors(d.start, d.end, e);
        d.mesh.position.y = d.end.y + Math.abs(Math.cos(s * Math.PI * 2.5)) * 0.9 * Math.pow(1 - s, 1.6);
        const spinQ = new THREE.Quaternion().setFromAxisAngle(d.axis, d.spin * (1 - Math.pow(1 - s, 2)));
        d.mesh.quaternion.copy(spinQ).slerp(d.q, ease(Math.max(0, (s - 0.45) / 0.55)));
      }
      if (life.t > life.tumble + life.hold + 0.5) clearAll();
    }
    function skip() {
      if (!life) return false;
      if (life.t < life.tumble) { life.t = life.tumble; life.settledOnce = true; return true; }
      clearAll(); return true;
    }
    function render(renderer, canvas) {
      if (!life) return;
      const r = canvas.getBoundingClientRect(), w = Math.min(r.width - 16, 760), h = Math.min(r.height * 0.4, w / 2.1);
      const x = (r.width - w) / 2, y = r.height * 0.16;
      /* the viewport counts up from the canvas's foot; the page counts down from its head */
      roomAt(r.left + x, r.top + r.height - y - h, w, h);
      camera.aspect = w / h; camera.updateProjectionMatrix();
      const ac = renderer.autoClear;
      renderer.autoClear = false;
      renderer.setScissorTest(true); renderer.setScissor(x, y, w, h); renderer.setViewport(x, y, w, h);
      renderer.clearDepth();
      renderer.render(scene, camera);
      renderer.setScissorTest(false); renderer.setViewport(0, 0, r.width, r.height);
      renderer.autoClear = ac;
    }

    /** The morning: one die a worker at home, on the faces the table rolled. */
    function morning(town, who) {
      const ds = town.dice || [];
      if (!ds.length) return false;
      const size = (d) => Number(String(d.die || 'd6').slice(1)) || 6;
      const list = ds.map((d) => ({ faces: size(d), value: Math.min(size(d), Math.max(1, d.value)), colour: paint(K.colours.labour) }));
      const sum = ds.map((d) => d.value).join(' + ');
      const text = `${who ? `${who}: ` : ''}Morning, round ${town.round}\n${ds.length} worker${ds.length === 1 ? '' : 's'} roll ${ds[0].die}: ${sum} = ${town.effort} hours`;
      return throwDice(list, text);
    }
    /** The night: one market line's blue, red and green dice, and where the swing ruler reads their sum. */
    function night(roll, name, place) {
      if (!roll || !roll.faces) return false;
      const P = raw().pricing, sets = P.dice.sets;
      const col = (id) => paint(K.colours[(sets.find((x) => x.id === id) || {}).colour] || K.colours.labour);
      const list = [
        ...roll.faces.demand.map((v) => ({ faces: 6, value: v, colour: col('demand'), dark: true })),
        ...roll.faces.supply.map((v) => ({ faces: 6, value: v, colour: col('supply'), dark: true })),
        ...roll.faces.volatility.map((v) => ({ faces: 6, value: v, colour: col('volatility'), dark: true })),
      ];
      const sym = (n) => (n > 0 ? `+${n}` : n < 0 ? `−${-n}` : '0');
      const mod = roll.modifier ? `, its own nature ${sym(roll.modifier)}` : '';
      const text = `The market${place ? ` at ${place}` : ''}: ${name}\nblue ${roll.faces.demand.join('+')} − red ${roll.faces.supply.join('+')}, green ${roll.green} (${roll.step.name} ${roll.step.label})${mod} = ${sym(roll.net)}`;
      const bins = P.ruler.bins;
      const hit = bins.find((b) => roll.net >= b.from && roll.net <= b.to);
      const draw = (g, c) => {
        const w = c.width / bins.length;
        bins.forEach((b, i) => {
          const on = b === hit;
          g.fillStyle = on ? paint('inks.ochre') : paint('paper.tallow'); g.fillRect(i * w + 4, 4, w - 8, c.height - 8);
          g.strokeStyle = paint('ink.soot'); g.lineWidth = on ? 6 : 2; g.strokeRect(i * w + 4, 4, w - 8, c.height - 8);
          g.fillStyle = paint('ink.soot'); g.textAlign = 'center'; g.textBaseline = 'middle';
          g.font = `700 ${Math.round(c.height * 0.26)}px Georgia, serif`; g.fillText(b.name, i * w + w / 2, c.height * 0.27, w - 10);
          g.font = `600 ${Math.round(c.height * 0.22)}px Georgia, serif`; g.fillText(b.label, i * w + w / 2, c.height * 0.57, w - 10);
          g.fillText(`${sym(b.move)} band${Math.abs(b.move) === 1 ? '' : 's'}`, i * w + w / 2, c.height * 0.82, w - 10);
        });
      };
      return throwDice(list, text, draw);
    }
    /** The number on the face of each die that points up now - what a player would read off the tray. */
    function up() {
      return dice.map((d) => {
        let best = null, by = -2;
        for (const f of d.dg.faces) { const y = f.n.clone().applyQuaternion(d.mesh.quaternion).y; if (y > by) { by = y; best = f; } }
        return best.number;
      });
    }
    return { scene, camera, morning, night, update, render, skip, up, wanted: () => dice.map((d) => d.value), active: () => !!life, landed: () => !!life && (life.still || life.t >= life.tumble), life: () => (life ? { t: life.t, tumble: life.tumble, still: life.still } : null), clear: clearAll };
  }

  /* ------------------------------------------------------------ pure: the ways people have worn */

  /**
   * The trodden ways round the towns on view (components.json world.paths):
   * looks only, nothing here is a rule. `towns` is one entry a town:
   * { c: its middle, onRoad: whether the road runs from its middle, rows: its
   * buildings' door steps, one list a ring, in the town's own order }. `road`
   * is { half: half the road's drawn width, top: the z where it starts }. Each
   * row becomes a LANE through its doors, smoothed and wandering a little, and
   * for a town on the road the lane's two ends run on to the road; a town off
   * the road gets a LINK from its door nearest the road town to that town's
   * nearest door (or the road's foot). Returns [{ kind, pts: [{x, z}] }].
   * `step` is how far apart the curve's points are, in metres.
   */
  function paths(towns, road, opt) {
    const o = Object.assign({ step: 1, wobble: 0.4 }, opt || {});
    const out = [];
    const hash = (a, b) => { const v = Math.sin(a * 127.1 + b * 311.7) * 43758.5453; return v - Math.floor(v); };
    /* a centripetal-enough Catmull-Rom through the points, sampled about every `step` metres, nudged sideways a little */
    function smooth(pts) {
      if (pts.length < 2) return pts.slice();
      const res = [];
      for (let i = 0; i < pts.length - 1; i++) {
        const p0 = pts[Math.max(0, i - 1)], p1 = pts[i], p2 = pts[i + 1], p3 = pts[Math.min(pts.length - 1, i + 2)];
        const len = Math.hypot(p2.x - p1.x, p2.z - p1.z), n = Math.max(1, Math.round(len / o.step));
        const nx = -(p2.z - p1.z) / (len || 1), nz = (p2.x - p1.x) / (len || 1);
        for (let k = 0; k < n; k++) {
          const t = k / n, t2 = t * t, t3 = t2 * t;
          const f = (a, b, c, d) => 0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3);
          /* the wander is zero at every door and widest between, so the lane still passes each step */
          const w = o.wobble * Math.sin(Math.PI * t) * (hash(p1.x + k, p1.z) * 2 - 1);
          res.push({ x: f(p0.x, p1.x, p2.x, p3.x) + nx * w, z: f(p0.z, p1.z, p2.z, p3.z) + nz * w });
        }
      }
      res.push({ x: pts[pts.length - 1].x, z: pts[pts.length - 1].z });
      return res;
    }
    /* where a lane meets the road: its edge, level with the door, no further out than the road goes */
    const ontoRoad = (p) => ({ x: (p.x < 0 ? -1 : 1) * road.half, z: Math.min(p.z, road.top) });
    const roadTown = towns.find((tw) => tw.onRoad);
    const roadDoors = roadTown ? roadTown.rows.flat() : [];
    for (const tw of towns) {
      for (const row of tw.rows) {
        if (!row.length) continue;
        let pts = row.slice();
        if (tw.onRoad) pts = [ontoRoad(pts[0]), ...pts, ontoRoad(pts[pts.length - 1])];
        if (pts.length >= 2) out.push({ kind: 'lane', pts: smooth(pts) });
      }
      if (!tw.onRoad) {
        const doors = tw.rows.flat();
        if (!doors.length) continue;
        const goal = roadDoors.length ? roadDoors : [{ x: 0, z: road.top }];
        let best = null;
        for (const a of doors) for (const b of goal) { const d = Math.hypot(a.x - b.x, a.z - b.z); if (!best || d < best.d) best = { a, b, d }; }
        /* bowed a little, the way a track bends round the lie of the ground */
        const mid = { x: (best.a.x + best.b.x) / 2, z: (best.a.z + best.b.z) / 2 }, L = best.d || 1;
        const bow = 0.06 * L * (hash(best.a.x, best.b.z) * 2 - 1);
        mid.x += (-(best.b.z - best.a.z) / L) * bow; mid.z += ((best.b.x - best.a.x) / L) * bow;
        out.push({ kind: 'link', pts: smooth([best.a, mid, best.b]) });
      }
    }
    return out;
  }

  global.TownLife = { person, extras, animate, hold, crew, piles, pileShape, field, scaffold, pop, tray, allocate, motionOf, paint, dyed, diceMode, setDiceMode, lessMotion, dieGeometry, landing, sound, paths };
})(typeof window !== 'undefined' ? window : globalThis);
