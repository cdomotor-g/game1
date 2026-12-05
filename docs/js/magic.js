/*
 * game1 magic in the 3D world - what a spell or a potion looks like, and how
 * big. Nothing here is a rule: casting is the table's (data/arcana.json), and
 * this only shows it.
 *
 * SIZE is never typed. A spell is as big as its mana cost and a potion as big
 * as its worth, each laid on 0 (the cheapest of its kind) to 1 (the dearest) -
 * `sizeOf`. A potion's worth is laid on a log scale, because a potion three
 * times dearer is not three times the magic. So Kindle (1 mana) is a spark at
 * the caster's hand and Stormcall (5) comes down out of the sky.
 *
 * MAGIC BUILDS. Each cast leaves a charge of its own size (never less than
 * `chain.least`) that halves every
 * `chain.halfLifeS`; a cast made while others are still in the air adds a
 * share of what is left to its own size (`Chain`). The figure that comes out,
 * `power`, is what both the eye and the ear read (`plan`), so a spell cannot
 * look big and sound small.
 *
 * WHERE it falls is the spell's reach (arcana.json casting.reaches): on the
 * caster, out to one thing in front of them, spread over the ground, or down
 * from the sky a long way off. COLOUR is the element's ink; a potion takes the
 * element of its elemental ingredients (commodities.json element), raw mana's
 * bruise when it has none, and both when two tie. Every glow is laid twice,
 * the second a little off to one side: the slip, the one thing the palette lets
 * the arcane do (docs/art/palette.json rules.arcaneSlip).
 *
 * How it is all drawn is data/components.json world.magic; how it is heard is
 * data/sound.json magic and docs/js/worldsound.js. The logic half (sizeOf,
 * elementsOf, Chain, plan) needs no THREE and no DOM, so tools/check-world.mjs
 * plays it; the drawing half (create) takes THREE as an argument.
 *
 *   Magic.plan(D, 'spell', 'stormcall', { chain, now, detail })   // what to show and play
 *   const m = Magic.create(THREE, D, { H })                         // the drawing, in world.js
 *   m.cast(plan, { x, z, yaw })                                     // from where you stand, facing yaw
 *   m.update(dt) -> { shake }                                       // every frame
 */
(function (global) {
  'use strict';

  const MK = (D) => D.raw.components.world.magic;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (r, k) => r[0] + (r[1] - r[0]) * k;

  /* ------------------------------------------------------------ logic */

  /** "oxide" -> that ink; "soot-tint-40" -> that tint of soot; "inks.bruise" -> a palette path. One resolver, as the card build has. */
  function inkHex(D, name) {
    const P = D.raw.palette || {};
    if (!name) return '#888888';
    if (name[0] === '#') return name;
    const tint = /^soot-tint-(\d+)$/.exec(name);
    if (tint) return ((P.ink && P.ink.tints && P.ink.tints[tint[1]]) || {}).hex || '#888888';
    if (P.inks && P.inks[name]) return P.inks[name].hex;
    let o = P;
    for (const k of String(name).split('.')) o = o && o[k];
    return (o && o.hex) || '#888888';
  }

  const spells = (D) => (D.raw.arcana && D.raw.arcana.spells) || [];
  const potions = (D) => ((D.raw.items && D.raw.items.items) || []).filter((x) => x.class === 'potion');
  function find(D, kind, id) { return (kind === 'spell' ? spells(D) : potions(D)).find((x) => x.id === id) || null; }

  /** How big a spell or a potion is, 0 (the cheapest of its kind) to 1 (the dearest). */
  function sizeOf(D, kind, id) {
    const x = find(D, kind, id);
    if (!x) return 0;
    if (kind === 'spell') {
      const c = spells(D).map((s) => s.cost), lo = Math.min(...c), hi = Math.max(...c);
      return hi > lo ? (x.cost - lo) / (hi - lo) : 0.5;
    }
    const v = potions(D).map((p) => p.baseValue), lo = Math.min(...v), hi = Math.max(...v);
    return hi > lo ? Math.log(x.baseValue / lo) / Math.log(hi / lo) : 0.5;
  }

  /** The elements a spell or a potion is of: a spell's own; a potion's elemental ingredients by quantity (ties keep both), else raw mana. */
  function elementsOf(D, kind, id) {
    const x = find(D, kind, id);
    if (!x) return [];
    if (kind === 'spell') return [x.element];
    const by = new Map(), com = D.raw.commodities.commodities;
    for (const i of x.inputs || []) {
      const c = com.find((y) => y.id === i.commodity);
      if (c && c.element) by.set(c.element, (by.get(c.element) || 0) + (i.qty || 1));
    }
    if (!by.size) return ['mana'];
    const most = Math.max(...by.values());
    return [...by.keys()].filter((e) => by.get(e) === most);
  }

  /** The ink an element is drawn in: arcana.json's, or raw mana's. */
  function inkOf(D, element) {
    if (element === 'mana') return inkHex(D, MK(D).mana);
    const e = (D.raw.arcana.elements || []).find((x) => x.id === element);
    return inkHex(D, e ? e.ink : MK(D).mana);
  }

  /**
   * Magic in the air: each cast leaves a charge that halves every halfLifeS.
   * cast(size, now) -> { power, surge, links }: its size with `share` of the
   * charge still there added, never past 1, and how many earlier casts it
   * chained onto.
   */
  function Chain(D) {
    let charges = [];
    const C = () => MK(D).chain;
    function left(now) {
      const c = C();
      charges = charges.filter((x) => x.size * Math.pow(0.5, (now - x.at) / c.halfLifeS) >= c.forgetBelow);
      return charges.reduce((s, x) => s + x.size * Math.pow(0.5, (now - x.at) / c.halfLifeS), 0);
    }
    return {
      surge: (now) => left(now),
      cast(size, now) {
        const surge = left(now), links = charges.length, power = clamp(size + C().share * surge, 0, 1);
        charges.push({ size: Math.max(power, C().least || 0), at: now });
        return { power, surge, links };
      },
      clear() { charges = []; },
    };
  }

  /**
   * Everything the eye and the ear need about one cast, worked out once.
   *   o.chain  a Chain to build on (else it stands alone)
   *   o.now    seconds, for the chain
   *   o.detail the Detail setting's level, for how many motes
   *   o.size   a size to use instead of the data's - for a proof, never the game
   */
  function plan(D, kind, id, o) {
    o = o || {};
    const x = find(D, kind, id);
    if (!x) return null;
    const M = MK(D), S = M.scale, size = o.size !== undefined ? clamp(o.size, 0, 1) : sizeOf(D, kind, id);
    const ch = o.chain ? o.chain.cast(size, o.now || 0) : { power: size, surge: 0, links: 0 };
    const p = ch.power, els = elementsOf(D, kind, id), reach = kind === 'spell' ? x.reach || 'self' : 'self';
    const motes = (S.motes.byDetail[o.detail] || S.motes.byDetail.normal);
    const SND = (D.raw.sound && D.raw.sound.magic) || null;
    const voices = SND ? els.map((e) => (SND.elements.find((y) => y.element === e) || {}).voice || SND.mana) : [];
    return {
      kind, id, name: x.name, elements: els, inks: els.map((e) => inkOf(D, e)), reach,
      size, surge: ch.surge, power: p, links: ch.links,
      look: {
        radiusM: lerp(S.radiusM, p), seconds: lerp(S.seconds, p), riseM: lerp(S.riseM, p),
        light: lerp(S.light, p), lightReachM: lerp(S.lightReachM, p), moteM: lerp(S.moteM, p), glowM: lerp(S.glowM, p),
        motes: Math.round(lerp(motes, p)),
        shake: p >= S.shakeFrom ? S.shake * (p - S.shakeFrom) / Math.max(1e-6, 1 - S.shakeFrom) : 0,
      },
      sound: SND ? {
        voices, drink: kind === 'potion' ? SND.drink : null,
        gain: lerp(SND.scale.gain, p), pitch: lerp(SND.scale.pitch, p),
        rumble: p >= SND.scale.rumbleFrom ? SND.rumble : null, chime: SND.chime, chimes: Math.min(4, ch.links),
        layers: SND.scale.layers ? Math.round(lerp(SND.scale.layers, p)) : 1,
      } : null,
    };
  }

  /** Every spell and potion, with its size: for the world's Magic sheet and the proof. */
  function list(D) {
    return {
      spells: spells(D).map((s) => ({ kind: 'spell', id: s.id, name: s.name, cost: s.cost, element: s.element, reach: s.reach, size: sizeOf(D, 'spell', s.id), effect: s.effect })),
      potions: potions(D).map((p) => ({ kind: 'potion', id: p.id, name: p.name, baseValue: p.baseValue, elements: elementsOf(D, 'potion', p.id), size: sizeOf(D, 'potion', p.id), effect: (p.effects || [])[0] || '' })),
    };
  }

  /* ------------------------------------------------------------ drawing */

  /** A soft round glow, drawn once: the same puff the smoke is made of (docs/js/scenelife.js), so the page keeps one. */
  let glowTex = null;
  function glowTexture(THREE) {
    if (global.SceneLife && global.SceneLife.puffTexture) return global.SceneLife.puffTexture(THREE);
    if (glowTex) return glowTex;
    const c = document.createElement('canvas'); c.width = c.height = 64;
    const g = c.getContext('2d'), r = g.createRadialGradient(32, 32, 2, 32, 32, 31);
    r.addColorStop(0, 'rgba(255,255,255,0.95)'); r.addColorStop(0.55, 'rgba(255,255,255,0.45)'); r.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = r; g.fillRect(0, 0, 64, 64);
    glowTex = new THREE.CanvasTexture(c);
    return glowTex;
  }

  /** A little random, seeded, so a proof draws the same spell the same way twice. */
  const seeded = (seed) => { let s = (seed >>> 0) || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); };

  /**
   * The drawing. world.js makes one per page:
   *   m.cast(plan, from)   from = { x, z, yaw } where the caster stands and faces
   *   m.update(dt)         -> { shake } for the camera
   *   m.clear()            when the stage is built again
   *   m.state()            what is showing, for a proof or a check
   * opts: { H: (x, z) => ground height, lights: how many lights to keep (2) }
   */
  function create(THREE, D, opts) {
    const o = opts || {}, H = o.H || (() => 0);
    const group = new THREE.Group(); group.name = 'magic';
    const tex = glowTexture(THREE);
    /* a fixed pool of lights, added once: a light count that changes makes every material compile again */
    const lights = [];
    for (let i = 0; i < (o.lights || 2); i++) { const l = new THREE.PointLight(0xffffff, 0, 10, 2); l.userData.busy = null; group.add(l); lights.push(l); }
    let live = [], seed = 1;

    const lighter = (hex, k) => new THREE.Color(hex).lerp(new THREE.Color(1, 1, 1), k);
    /* motes and rings are laid in the ink itself, so fire reads as oxide and water as slate; only the glow is added as light, and that faintly */
    const sprite = (col, opacity, glow) => {
      const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, color: col, transparent: true, opacity, depthWrite: false, blending: glow ? THREE.AdditiveBlending : THREE.NormalBlending }));
      s.renderOrder = 3; return s;
    };

    function ringMesh(col, opacity) {
      const m = new THREE.Mesh(new THREE.RingGeometry(0.93, 1, 64), new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity, depthWrite: false, side: THREE.DoubleSide }));
      m.rotation.x = -Math.PI / 2; m.renderOrder = 2; return m;
    }
    /* a far spell's stroke from the sky: a tall, thin glow */
    function boltSprite(col) { const s = sprite(col, 0, true); s.center.set(0.5, 0); return s; }

    function cast(plan, from) {
      if (!plan) return null;
      const M = MK(D), L = plan.look, R = M.reach[plan.reach] || M.reach.self, rnd = seeded(seed++ * 7919);
      const isPotion = plan.kind === 'potion', fx = Math.sin(from.yaw || 0), fz = Math.cos(from.yaw || 0);
      const ahead = isPotion ? 0 : R.aheadM;
      const cx = from.x + fx * ahead, cz = from.z + fz * ahead, cy = H(cx, cz);
      const spread = (isPotion ? M.potion.spread : R.spread) * L.radiusM;
      const g = new THREE.Group(); g.position.set(cx, cy, cz); group.add(g);
      const slip = M.slip, slipCol = lighter(inkHex(D, M.mana), 0.1);
      /* an element's `screen` block lifts a pale ink for the screen only (air: soot reads as smoke) - components.json world.magic.elements */
      const scr = plan.elements.map((e) => (M.elements[e] && M.elements[e].screen) || { paler: 0, brighter: 1 }), bright = scr[0].brighter || 1;
      const cols = plan.inks.map((h, k) => lighter(h, 0.28 + (scr[k] || scr[0]).paler)), glows = plan.inks.map((h, k) => lighter(h, 0.4 + (scr[k] || scr[0]).paler)), lamp = lighter(plan.inks[0], 0.2 + scr[0].paler);

      /* the ring on the ground, and its slip, a little off to one side */
      const ring = ringMesh(cols[0], 0.7), ringSlip = ringMesh(slipCol, 0.7 * slip.opacity);
      ring.position.y = ringSlip.position.y = 0.06; ringSlip.position.x = slip.offsetM; ringSlip.position.z = slip.offsetM;
      g.add(ring, ringSlip);
      /* the glow in the middle, and its slip */
      const glow = sprite(glows[0], 0, true), glowSlip = sprite(slipCol, 0);
      glowSlip.position.x = slip.offsetM * 2;
      g.add(glow, glowSlip);

      /* the motes: each element's own movement (components.json world.magic.elements) */
      const motes = [];
      for (let i = 0; i < L.motes; i++) {
        const el = plan.elements[i % plan.elements.length], E = M.elements[el] || M.elements.mana;
        const s = sprite(cols[i % cols.length], 0); g.add(s);
        motes.push({
          s, E, a: rnd() * Math.PI * 2, r: spread * E.spread * Math.sqrt(rnd()), delay: rnd() * L.seconds * 0.35,
          life: L.seconds * (0.45 + 0.4 * rnd()), size: L.moteM * (0.6 + 0.8 * rnd()), jit: rnd() * 6.28,
          /* a 'one' spell sends some of its motes out from the caster's hand; a 'far' one brings them down out of the sky */
          travel: !isPotion && (plan.reach === 'one' ? rnd() < 0.35 : plan.reach === 'far' ? rnd() < 0.5 : false),
        });
      }

      /* a thread of light to the last magic still showing: the chain */
      let thread = null;
      const prev = live[live.length - 1];
      if (plan.links && prev) {
        const geo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, 1.2, 0), new THREE.Vector3(prev.g.position.x - cx, prev.g.position.y + 1.2 - cy, prev.g.position.z - cz)]);
        thread = new THREE.Line(geo, new THREE.LineBasicMaterial({ color: cols[0], transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false }));
        g.add(thread);
      }

      /* the light: the pool's quietest */
      const light = lights.slice().sort((a, b) => a.intensity - b.intensity)[0];
      light.color.copy(lamp); light.distance = L.lightReachM; light.userData.busy = g;
      const bolt = R.fromSkyM && !isPotion ? boltSprite(glows[0]) : null;
      if (bolt) g.add(bolt);

      const fx0 = { plan, g, ring, ringSlip, glow, glowSlip, motes, thread, light, bolt, age: 0, from: { x: from.x - cx, z: from.z - cz }, isPotion, skyM: R.fromSkyM || 0, spread, bright };
      live.push(fx0);
      return fx0;
    }

    function step(f, dt) {
      f.age += dt;
      const L = f.plan.look, T = L.seconds, k = clamp(f.age / T, 0, 1), M = MK(D);
      const swell = Math.sin(Math.PI * Math.min(1, k * 1.6)) * (1 - k * 0.3);
      /* ring: out fast, then fades */
      const rr = Math.max(0.05, f.spread * (0.25 + 0.75 * (1 - Math.pow(1 - Math.min(1, k * 2.2), 2))));
      f.ring.scale.set(rr, rr, rr); f.ringSlip.scale.set(rr * 1.04, rr * 1.04, rr * 1.04);
      f.ring.material.opacity = 0.7 * (1 - k); f.ringSlip.material.opacity = 0.7 * M.slip.opacity * (1 - k);
      /* glow */
      const gs = L.glowM * (0.5 + swell) * (f.isPotion ? 0.6 : f.skyM ? 1.8 : 1);
      f.glow.scale.set(gs, gs, 1); f.glowSlip.scale.set(gs * 0.9, gs * 0.9, 1);
      f.glow.position.y = f.glowSlip.position.y = f.isPotion ? 1.0 : 0.9 + L.riseM * 0.12;
      f.glow.material.opacity = Math.min(0.9, 0.45 * swell * (f.bright || 1)); f.glowSlip.material.opacity = 0.35 * M.slip.opacity * swell;
      if (f.bolt) { const b = clamp(1 - k * 1.8, 0, 1); f.bolt.scale.set(0.5 + L.radiusM * 0.25, f.skyM, 1); f.bolt.material.opacity = 0.9 * b * (0.6 + 0.4 * Math.sin(f.age * 43)); }
      /* light */
      if (f.light.userData.busy === f.g) { f.light.position.set(f.g.position.x, f.g.position.y + 1.2, f.g.position.z); f.light.intensity = L.light * swell * (f.bright || 1); }
      if (f.thread) f.thread.material.opacity = 0.9 * (1 - k);
      /* motes */
      for (const m of f.motes) {
        const t = (f.age - m.delay) / m.life;
        if (t <= 0 || t >= 1) { m.s.visible = false; continue; }
        m.s.visible = true;
        const E = m.E, a = m.a + E.swirl * f.age * (f.isPotion ? 1.6 : 1), up = f.isPotion ? M.potion.riseShare : 1;
        let r = m.r * (f.isPotion ? 1 - 0.5 * t : 0.4 + 0.6 * t), y;
        if (E.rise >= 0) y = (0.3 + E.rise * L.riseM * t * up) + (1 - E.rise) * Math.sin(t * Math.PI) * 0.8;
        else y = 0.2 + -E.rise * L.riseM * 0.6 * 4 * t * (1 - t);
        let x = Math.cos(a) * r, z = Math.sin(a) * r;
        if (m.travel) {
          /* first third: on its way, from the caster's hand or down from the sky */
          const w = clamp(t * 3, 0, 1), e = w * w * (3 - 2 * w);
          if (f.plan.reach === 'far') { y = y * e + f.skyM * (1 - e); x *= e; z *= e; }
          else { x = f.from.x * (1 - e) + x * e; z = f.from.z * (1 - e) + z * e; y = 1.3 * (1 - e) + y * e; }
        }
        m.s.position.set(x, y, z);
        const flick = 1 - E.flicker * (0.5 + 0.5 * Math.sin(f.age * 31 + m.jit * 5));
        const sz = m.size * (0.6 + 0.8 * Math.sin(Math.PI * t));
        m.s.scale.set(sz, sz, 1);
        m.s.material.opacity = Math.min(1, 1.3 * Math.sin(Math.PI * t)) * flick;
      }
      return k >= 1;
    }

    function drop(f) {
      group.remove(f.g);
      f.g.traverse((x) => { if (x.geometry) x.geometry.dispose(); if (x.material) x.material.dispose(); });
      if (f.light.userData.busy === f.g) { f.light.intensity = 0; f.light.userData.busy = null; }
    }

    function update(dt) {
      let shake = 0;
      for (const f of live.slice()) {
        const done = step(f, dt);
        shake = Math.max(shake, f.plan.look.shake * Math.max(0, 1 - f.age / 1.2));
        if (done) { drop(f); live = live.filter((x) => x !== f); }
      }
      return { shake };
    }

    function clear() { for (const f of live) drop(f); live = []; }

    function state() {
      return live.map((f) => ({ id: f.plan.id, kind: f.plan.kind, power: +f.plan.power.toFixed(2), age: +f.age.toFixed(2), motes: f.motes.filter((m) => m.s.visible).length, light: +f.light.intensity.toFixed(2), at: { x: +f.g.position.x.toFixed(1), z: +f.g.position.z.toFixed(1) } }));
    }

    return { group, cast, update, clear, state, active: () => live.length };
  }

  global.Magic = { inkHex, sizeOf, elementsOf, inkOf, Chain, plan, list, create };
})(typeof window !== 'undefined' ? window : globalThis);
