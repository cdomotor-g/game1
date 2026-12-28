/**
 * A dog of your own (P-124, PROPOSED; switched off). Every word and number is
 * data/pet.json, and components.json world.pet is the switch (?dog=on|off).
 *
 *   Pet.on(spec)                 whether a new or carried-on game is set with dogs
 *   Pet.take(t, i, a)            the move { kind: 'hero', do: 'dog', name, coat }
 *   Pet.warns(t, i, foe, cave)   a monster met on foot: the bark, and what it adds to the running pace
 *   Pet.helps(t, i)              what the dog adds to a catch the town makes alive
 *   Pet.heel(THREE, scene, o)    the dog in the 3D world, at your side: looks only
 *
 * The dog is kept on the hero ({ name, coat, barks }), so it goes wherever the
 * hero goes and a game kept as its seed and moves replays with it. No die is
 * thrown for it anywhere.
 */
(function (global) {
  'use strict';

  const D = () => global.GameData;
  const P = () => D().raw.pet;
  const fill = (s, o) => s.replace(/\{(\w+)\}/g, (_, k) => (o[k] === undefined ? '' : o[k]));

  function on(spec) {
    const q = new URLSearchParams((global.location && global.location.search) || '').get('dog');
    return q ? q === 'on' : !!(spec && spec.live);
  }

  /** A name as it is kept: letters, figures, spaces and - ' . only, no longer than name.max. */
  function clean(name) {
    return [...String(name === undefined || name === null ? '' : name).normalize('NFC').replace(/[^\p{L}\p{M}\p{N} '’.-]/gu, '').replace(/\s+/g, ' ').trim()].slice(0, P().name.max).join('').trim();
  }

  const coatOf = (id) => P().coats.find((c) => c.id === id) || null;
  const dogOf = (t, i) => (t.dogs && t.seats[i] && t.seats[i].hero && t.seats[i].hero.dog) || null;
  const log = (t, i, kind, text) => { t.seats[i].town.log.push({ round: t.round, kind, text }); return kind !== 'bad'; };

  /** Why this seat cannot take a pup now, or ''. */
  function cannot(t, i) {
    const W = P().words, s = t.seats[i], h = s && s.hero;
    if (!t.dogs || !h) return W.noTable;
    if (s.computer) return W.notYou;
    if (h.dog) return fill(W.hasOne, { dog: h.dog.name });
    if (h.fallen || !global.Heroes.home(t, i)) return W.notHome;
    return '';
  }

  function take(t, i, a) {
    const W = P().words, no = cannot(t, i), name = clean(a.name), coat = coatOf(a.coat);
    if (no) return log(t, i, 'bad', no);
    if (!name) return log(t, i, 'bad', W.noName);
    if (!coat) return log(t, i, 'bad', fill(W.noCoat, { coats: P().coats.map((c) => c.id).join(', ') }));
    const h = t.seats[i].hero;
    h.dog = { name, coat: coat.id, barks: 0 };
    return log(t, i, 'good', fill(W.took, { dog: name, hero: h.name, coat: coat.name.toLowerCase() }));
  }

  /** A monster met where the hero's own leg on land ends. A cave is not: the dog waits outside. */
  function warns(t, i, foe, cave) {
    const dog = dogOf(t, i);
    if (!dog || cave || foe.shut) return 0;
    const adds = P().warns.adds;
    dog.barks += 1;
    log(t, i, 'good', fill(P().words.bark, { dog: dog.name, monster: foe.name, hero: t.seats[i].hero.name, adds }));
    return adds;
  }

  /** At home, one more on the blue dice; the engine never adds it to the town's own dog's. */
  function helps(t, i) {
    return dogOf(t, i) && !t.seats[i].hero.fallen && global.Heroes.home(t, i) ? P().catch.adds : 0;
  }

  /* ------------------------------------------------------------ in the 3D world */

  /**
   * Your dog at your side. It trots a little ahead and to the left, where you
   * can see it; where something stands in that place it falls in behind, on
   * the ground you have just walked. `o`: { coat, name, kit, play(voice, opt),
   * tag(text) -> a mesh or null }.
   */
  function heel(THREE, scene, o) {
    const K = P().heel, st = (D().raw.husbandry.stock || []).find((x) => x.id === P().stock), coat = coatOf(o.coat) || P().coats[0];
    const g = new THREE.Group(); g.name = 'pet';
    const wear = (body) => { if (dog.body) g.remove(dog.body); dog.body = body; dog.A = body.userData.animal; g.add(body); };
    const dog = { body: null, A: null, x: 0, z: 0, yaw: 0, speed: 0, placed: false, crumbs: [], side: -1, blocked: false, look: 0, phase: 0 };
    wear(global.Wildlife.wear(THREE, { id: st.id, form: st.form, hero: coat.hero }, { male: K.male, roll: 0.3, onArrive: wear }));
    const tag = o.tag ? o.tag(o.name) : null;
    if (tag) { tag.position.y = K.tagM; tag.visible = false; g.add(tag); }
    scene.add(g);
    const angle = (a) => Math.atan2(Math.sin(a), Math.cos(a));

    /** Where it wants to be: the place ahead of you, or behind on your own footsteps. */
    function spot(lead) {
      if (!dog.blocked) {
        const s = Math.sin(lead.yaw), c = Math.cos(lead.yaw);
        return { x: lead.x + s * K.ahead - c * K.side * dog.side, z: lead.z + c * K.ahead + s * K.side * dog.side };
      }
      let left = K.behindM, at = { x: lead.x, z: lead.z };
      for (let k = dog.crumbs.length - 1; k >= 0; k--) {
        const p = dog.crumbs[k], d = Math.hypot(p.x - at.x, p.z - at.z);
        if (d >= left) return { x: at.x + (p.x - at.x) * (left / d), z: at.z + (p.z - at.z) * (left / d) };
        left -= d; at = p;
      }
      return at;
    }

    /**
     * One frame. `lead` is who it follows ({ x, z, yaw, speed }) or null to
     * hide it; `waits` holds it where it stands (at a door, a gate, a cave);
     * `H(x, z)` is the ground, `clear(from, to)` whether nothing stands between.
     */
    function update(dt, lead, env) {
      g.visible = !!lead;
      if (!lead) { dog.placed = false; dog.crumbs.length = 0; return; }
      const last = dog.crumbs[dog.crumbs.length - 1];
      if (!env.waits && (!last || Math.hypot(last.x - lead.x, last.z - lead.z) > K.crumbM)) { dog.crumbs.push({ x: lead.x, z: lead.z }); if (dog.crumbs.length > 24) dog.crumbs.shift(); }
      dog.look -= dt;
      if (dog.look <= 0 && !env.waits) {
        dog.look = K.lookEveryS;
        dog.blocked = false;
        if (env.clear && !env.clear(lead, spot(lead))) { dog.side = -dog.side; if (!env.clear(lead, spot(lead))) dog.blocked = true; }
      }
      const to = env.waits ? { x: dog.x, z: dog.z } : spot(lead);
      if (!dog.placed || (!env.waits && Math.hypot(to.x - dog.x, to.z - dog.z) > K.warpM)) {
        const p = env.waits ? spot(lead) : to;
        Object.assign(dog, { x: p.x, z: p.z, yaw: lead.yaw, speed: 0, placed: true });
      }
      const dx = to.x - dog.x, dz = to.z - dog.z, d = Math.hypot(dx, dz), going = dog.speed > 0.05;
      /* it stands easy until you have moved off a way, then comes up to its place and stops there */
      const want = env.waits || d < (going ? K.nearM : K.slackM) ? 0 : Math.min(K.topMps, (lead.speed || 0) + (d - K.nearM * 0.5) * K.keepUp);
      dog.speed += (want - dog.speed) * Math.min(1, dt * 8);
      if (want === 0 && dog.speed < 0.15) dog.speed = 0;
      if (dog.speed > 0 && d > 1e-3) { const s = Math.min(d, dog.speed * dt); dog.x += (dx / d) * s; dog.z += (dz / d) * s; }
      const face = dog.speed > 0.3 && d > 0.05 ? Math.atan2(dx, dz) : dog.speed > 0 ? dog.yaw : Math.abs(angle(Math.atan2(lead.x - dog.x, lead.z - dog.z) - dog.yaw)) > 1.9 ? Math.atan2(lead.x - dog.x, lead.z - dog.z) : dog.yaw;
      dog.yaw += angle(face - dog.yaw) * Math.min(1, dt * K.turnPerS);
      g.position.set(dog.x, env.H(dog.x, dog.z) || 0, dog.z);
      g.rotation.y = dog.yaw;
      const A = dog.A;
      if (A.hero) global.Wildlife.poseHero(A, { speed: dog.speed }, false, dt, o.kit);
      else {
        dog.phase += (dog.speed * dt) / (o.kit.gait.strideM * A.L);
        const sw = dog.speed > 0.05 ? Math.sin(dog.phase * Math.PI * 2) * 0.5 : 0;
        A.legs.forEach((l, k) => { l.rotation.x = (k === 0 || k === 3 ? 1 : -1) * sw; });
      }
      if (tag) {
        const near = Math.hypot(lead.x - dog.x, lead.z - dog.z) < K.tagWithinM;
        tag.visible = near && Math.abs(angle(Math.atan2(dog.x - lead.x, dog.z - lead.z) - lead.yaw)) < 0.6;
        if (tag.visible) tag.rotation.y = lead.yaw + Math.PI - dog.yaw;
      }
    }

    return { group: g, state: () => ({ x: dog.x, z: dog.z, yaw: dog.yaw, speed: dog.speed, visible: g.visible, blocked: dog.blocked, sculpted: !!dog.A.hero }), update, gone: () => scene.remove(g), again: () => { dog.placed = false; dog.crumbs.length = 0; } };
  }

  global.Pet = { on, clean, coatOf, dogOf, cannot, take, warns, helps, heel, fill };
})(typeof window !== 'undefined' ? window : globalThis);
