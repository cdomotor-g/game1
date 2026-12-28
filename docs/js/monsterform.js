/*
 * A monster as it stands in the 3D world: a sculpted animal body worn and painted
 * the way a wild animal's is (docs/js/wildlife.js `wear`), with the things that make
 * it a monster laid on it - the coals behind a Cinder Wolf's ribs and the smoke off
 * its back, the boulder plates along a Stone Boar's spine - and moved by the battle
 * the table is fighting with it.
 *
 * Which monster wears what is `figure` on its record (data/monsters.json); how an
 * extra is drawn is components.json monsterFigure. Nothing here names a monster.
 * A monster with no `figure` stands as its card, which the page draws itself.
 *
 * Looks only: no rule reads any of it, and the table never hears of it.
 *
 *   MonsterForm.can(monster)                       does it have a figure?
 *   MonsterForm.make(THREE, monster, o)            -> fig { group, A, ... }
 *     o: { roll, onArrive(fig) }  (the sculpted body may come after the built one)
 *   MonsterForm.state(t, lair, fig)                -> what it is doing now, from the table
 *   MonsterForm.step(fig, dt, ctx)                 turn, play, and stir its extras
 *     ctx: { you: {x,z}, now }
 *   MonsterForm.want(prev, state, kit)             the pure choice step() makes (checked by tools/check-world.mjs)
 */
(function (global) {
  'use strict';

  const D = () => global.GameData.raw;
  const kit = () => D().components.monsterFigure;
  const animalKit = () => D().components.animalModel;

  /** A seeded die of its own, so where a stone sits never moves between builds. */
  function die(seed) {
    let s = (seed >>> 0) || 1;
    return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  }

  /** The group for extras that ride no bone (no bone has this name). */
  const FREE = '@free';

  const can = (m) => !!(m && m.figure && m.figure.form && global.Wildlife);

  /** A soft round glow or puff, drawn once per colour. */
  const puffs = new Map();
  function puff(THREE, colour, hard) {
    const key = `${colour}|${hard}`;
    if (puffs.has(key)) return puffs.get(key);
    const c = global.document.createElement('canvas'); c.width = c.height = 64;
    const g = c.getContext('2d'), grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    const col = new THREE.Color(colour), rgb = `${Math.round(col.r * 255)},${Math.round(col.g * 255)},${Math.round(col.b * 255)}`;
    grd.addColorStop(0, `rgba(${rgb},1)`); grd.addColorStop(hard ? 0.35 : 0.5, `rgba(${rgb},${hard ? 0.85 : 0.5})`); grd.addColorStop(1, `rgba(${rgb},0)`);
    g.fillStyle = grd; g.fillRect(0, 0, 64, 64);
    const tex = new THREE.CanvasTexture(c);
    puffs.set(key, tex);
    return tex;
  }

  /** The extras named on the figure, laid in the figure's own frame (+z ahead, y up from the ground). */
  function extras(THREE, m, A, seed) {
    const K = kit(), spec = K.extras, list = [], L = A.L, Hh = A.Hh, groups = new Map();
    /* one group per bone the extras ride: the embers and stones on the body's middle, the tusks on its head */
    const on = (bone) => { const b = bone || K.rideBone; if (!groups.has(b)) groups.set(b, new THREE.Group()); return groups.get(b); };
    const rnd = die(seed);
    const span = (r) => (Array.isArray(r) ? r[0] + (r[1] - r[0]) * rnd() : r);
    for (const name of m.figure.extras || []) {
      const e = spec[name];
      if (!e) continue;
      const g = on(e.bone);
      for (let i = 0; i < e.count; i++) {
        const side = i % 2 ? 1 : -1;
        if (e.kind === 'glow') {
          const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: puff(THREE, e.core || e.colour, true), color: e.colour, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
          const size = e.sizeOfLength * L * (0.7 + 0.6 * rnd());
          s.scale.setScalar(size);
          s.position.set(side * e.sideOfLength * L, span(e.upOfHeight) * Hh, span(e.along) * L);
          g.add(s); list.push({ kind: 'glow', o: s, size, phase: rnd() * Math.PI * 2, hz: e.flickerHz * (0.7 + 0.6 * rnd()) });
        } else if (e.kind === 'smoke') {
          const hue = Array.isArray(e.colour) ? e.colour[i % e.colour.length] : e.colour;
          const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: puff(THREE, hue, false), color: hue, depthWrite: false, transparent: true, opacity: 0 }));
          /* off the flanks: a wisp each side in turn, leaning out; else a spread along the back */
          const x = e.flanks ? side * e.sideOfLength * L : (rnd() - 0.5) * e.sideOfLength * 2 * L;
          const at = { x, y: span(e.upOfHeight) * Hh, z: span(e.along) * L };
          s.position.set(at.x, at.y, at.z);
          /* smoke that rises from the model's own smoke points stands in the figure's frame, not on a bone, and is born where its point is now */
          const home = e.from ? on(FREE) : g;
          home.add(s); list.push({ kind: 'smoke', o: s, at, from: e.from || null, n: i, age: (i / e.count) * e.lifeS, life: e.lifeS, rise: e.riseM, size: e.sizeOfLength * L, opacity: e.opacity, drift: e.wisp ? 0 : e.flanks ? side * (0.1 + 0.2 * rnd()) : (rnd() - 0.5) * 0.4, wisp: e.wisp || null });
        } else if (e.kind === 'plates') {
          const geo = new THREE.DodecahedronGeometry(1, 0);
          const mesh = new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ color: new THREE.Color(e.colour).lerp(new THREE.Color(e.edge), rnd() * 0.5), flatShading: true }));
          const size = e.sizeOfLength * L * (0.7 + 0.6 * rnd());
          mesh.scale.set(size * (0.8 + 0.4 * rnd()), size * e.squash, size * (1 + 0.4 * rnd()));
          const t = e.count > 1 ? i / (e.count - 1) : 0.5, z = (e.along[0] + (e.along[1] - e.along[0]) * t) * L;
          /* a ridge down the spine, a little lower and wider toward the flanks at the ends */
          const x = (i % 3 === 0 ? 0 : side) * e.sideOfLength * L * (0.5 + 0.5 * rnd());
          const y = (span(e.upOfHeight) - (x ? 0.08 : 0)) * Hh;
          mesh.position.set(x, y, z);
          mesh.rotation.set((rnd() - 0.5) * 0.6, rnd() * Math.PI, side * (x ? 0.5 : 0.15));
          mesh.castShadow = true;
          g.add(mesh); list.push({ kind: 'plates', o: mesh });
        } else if (e.kind === 'tusks') {
          const mesh = new THREE.Mesh(tusk(THREE, e, L, side), new THREE.MeshLambertMaterial({ color: e.colour, flatShading: true }));
          mesh.position.set(side * e.sideOfLength * L, e.upOfHeight * Hh, e.along * L);
          mesh.castShadow = true;
          g.add(mesh); list.push({ kind: 'tusks', o: mesh });
        }
      }
    }
    return { groups, list };
  }

  /** A tusk: a horn tapering from its root to a point, curving out and up from the jaw (+z ahead, x out to its side). */
  function tusk(THREE, e, L, side) {
    const len = e.lengthOfLength * L, r0 = e.rootOfLength * L, seg = 7, sides = 6, c = e.curve;
    const at = (t) => new THREE.Vector3(side * c[0] * len * t, c[2] * len * t * t, c[1] * len * t + c[3] * len * t * t * -1);
    const pos = [], idx = [];
    for (let i = 0; i <= seg; i++) {
      const t = i / seg, p = at(t), d = at(Math.min(1, t + 0.01)).sub(at(Math.max(0, t - 0.01))).normalize();
      const u = new THREE.Vector3(0, 1, 0).cross(d).normalize(), v = d.clone().cross(u).normalize(), r = r0 * (1 - t) + 1e-4;
      for (let j = 0; j < sides; j++) { const a = (j / sides) * Math.PI * 2; pos.push(p.x + r * (Math.cos(a) * u.x + Math.sin(a) * v.x), p.y + r * (Math.cos(a) * u.y + Math.sin(a) * v.y), p.z + r * (Math.cos(a) * u.z + Math.sin(a) * v.z)); }
    }
    for (let i = 0; i < seg; i++) for (let j = 0; j < sides; j++) {
      const a = i * sides + j, b = i * sides + (j + 1) % sides, cc = a + sides, d = b + sides;
      idx.push(a, cc, b, b, cc, d);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
    return g;
  }

  /** Find the bone the extras ride on, and where it rests in the figure's frame. */
  function rider(THREE, body, name) {
    let bone = null;
    body.traverse((o) => { if (!bone && o.isBone && o.name === name) bone = o; });
    if (!bone) return null;
        return { bone, held: false };
  }

  function make(THREE, m, o) {
    const opt = o || {}, k = kit();
    const kind = { id: m.id, form: m.figure.form, hero: m.figure.hero || null };
    const group = new THREE.Group();
    const fig = { THREE, group, monster: m.id, body: null, A: null, rides: [], fx: null, yaw: 0, restYaw: 0, cur: null, clipLeft: 0, seenEx: null, fallen: 0, fade: 1 };
    const wearBody = (body) => {
      if (fig.body) group.remove(fig.body);
      fig.body = body; fig.A = body.userData.animal;
      body.traverse((x) => { if (x.isMesh) { x.castShadow = true; x.userData = Object.assign({}, x.userData, fig.data || {}); } });
      group.add(body);
      fig.cur = null;
      if (!fig.fx) fig.fx = extras(THREE, m, fig.A, (m.id.length * 7919 + (opt.roll || 0) * 1000) | 0);
      /* laid in the figure's frame until the body has stood one frame, then each group handed to its bone (step) */
      /* the model's own smoke points (empty nodes the Blender script left), by name */
      fig.points = new Map();
      body.traverse((x) => { for (const e of fig.fx.list) if (e.from && x.name && x.name.startsWith(e.from)) { const a = fig.points.get(e.from) || []; if (!a.includes(x)) a.push(x); fig.points.set(e.from, a); } });
      for (const e of fig.fx.list) if (e.from) e.born = false;
      fig.rides = [];
      for (const [bone, g] of fig.fx.groups) {
        group.add(g); g.position.set(0, 0, 0); g.quaternion.identity(); g.scale.setScalar(1);
        const r = rider(THREE, body, bone);
        if (r) fig.rides.push(Object.assign(r, { group: g }));
      }
    };
    wearBody(global.Wildlife.wear(THREE, kind, { male: true, roll: opt.roll || 0, onArrive: (h) => { wearBody(h); if (opt.onArrive) opt.onArrive(fig); } }));
    return fig;
  }

  /**
   * What the monster is doing, read off the table: a battle under way (and its
   * exchanges so far), befriended, fallen, or waiting on its hex.
   */
  function state(t, lair, fig) {
    if (fig.fallen) return { is: 'fallen' };
    if (!lair) return { is: 'gone' };
    if (lair.friend !== undefined && lair.friend !== null) return { is: 'friend' };
    if (lair.battle !== undefined && lair.battle !== null) {
      const s = t.seats[lair.battle], b = s && s.hero && s.hero.battle;
      if (b) return { is: 'fight', seat: lair.battle, exchanges: b.exchanges || 0, wounded: b.roll ? b.roll.wounded : null };
    }
    return { is: 'wait' };
  }

  /**
   * The clip to play, from what it was doing and what it is doing now. Pure: the
   * page's step() and tools/check-world.mjs both call it.
   *   prev: { seenEx, clipLeft }  ->  { clip, hold, seenEx }
   * hold is how long a one-off clip (a strike, a flinch) plays before the idle comes back.
   */
  function want(prev, st, k) {
    const seen = prev.seenEx;
    if (st.is === 'fallen') return { clip: 'down', hold: 0, seenEx: seen };
    if (st.is === 'friend') return { clip: 'graze', hold: 0, seenEx: null };
    if (st.is === 'fight') {
      /* a new exchange: it struck you (or nobody was hurt and it was the one swinging), or it was struck */
      if (seen !== null && seen !== undefined && st.exchanges > seen) return { clip: st.wounded === 'them' ? 'hit' : 'attack', hold: k.strikeHoldS, seenEx: st.exchanges };
      if (prev.clipLeft > 0) return { clip: null, hold: prev.clipLeft, seenEx: st.exchanges };
      return { clip: 'idle', hold: 0, seenEx: st.exchanges };
    }
    if (prev.clipLeft > 0) return { clip: null, hold: prev.clipLeft, seenEx: null };
    return { clip: 'idle', hold: 0, seenEx: null };
  }

  function play(fig, name, once) {
    const h = fig.A && fig.A.hero;
    if (!h) return;
    const H = animalKit().heroes, next = h.act[name] || (name === 'hit' ? h.act.attack : null) || h.act.idle;
    if (!next || h.cur === next) { if (next && once) next.reset().play(); return; }
    if (once && next !== h.act.down) { next.setLoop(fig.THREE.LoopOnce); next.clampWhenFinished = true; }
    next.reset().setEffectiveWeight(1).fadeIn(H.fadeS).play();
    if (h.cur) h.cur.fadeOut(H.fadeS);
    h.cur = next;
  }

  const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));

  /**
   * One puff of a thin wisp: puffs close enough to run together into a thread, which winds wider as it climbs, leans back
   * over the body and is thickest where it leaves. A young puff is still drawn along by the nostril it left, an old one
   * hangs where it is, so the thread bends after a fast head and never breaks from it.
   */
  function wind(fig, e, q, pts, now, dt, st) {
    const w = e.wisp, o = e.o;
    if (pts && pts.length) {
      const v = pts[e.n % pts.length].getWorldPosition(new fig.THREE.Vector3()); fig.group.worldToLocal(v);
      const k = 1 - Math.exp(-dt * w.pullPerS * Math.pow(1 - q, 2));
      e.at.x += (v.x - e.at.x) * k; e.at.y += (v.y - e.at.y) * k; e.at.z += (v.z - e.at.z) * k;
    }
    const a = (w.curls * q - now * w.turnHz + (e.n % 2 ? w.apart : 0)) * Math.PI * 2 + 0.7 * Math.sin(q * 11 + now * 0.5), r = w.curlM * Math.min(1, q * 2);
    o.position.set(e.at.x + Math.cos(a) * r, e.at.y + e.rise * q, e.at.z + Math.sin(a) * r - w.backM * q);
    o.scale.setScalar(e.size * (1 + 1.5 * q));
    o.material.opacity = e.opacity * Math.min(1, q * 30) * (1 - q) * (st.is === 'fallen' ? fig.fade : 1);
  }

  function step(fig, dt, ctx, st) {
    const k = kit(), g = fig.group;
    /* face whoever it is fighting, or you when you come near; else the road */
    let yaw = fig.restYaw;
    const you = ctx.you, dx = you ? you.x - g.position.x : 0, dz = you ? you.z - g.position.z : 0;
    if (st.is === 'fight' || (st.is === 'wait' && you && Math.hypot(dx, dz) < k.faceWithinM)) yaw = Math.atan2(dx, dz);
    if (st.is !== 'fallen') {
      const d = wrap(yaw - fig.yaw), turn = (k.turnDegPerS * Math.PI / 180) * dt;
      fig.yaw += Math.max(-turn, Math.min(turn, d));
      g.rotation.y = fig.yaw;
    }
    /* the clip */
    const w = want({ seenEx: fig.seenEx, clipLeft: fig.clipLeft }, st, k);
    fig.seenEx = w.seenEx; fig.clipLeft = Math.max(0, w.hold - (w.clip ? 0 : dt));
    if (w.clip) { play(fig, w.clip, w.clip === 'attack' || w.clip === 'hit'); fig.clipLeft = w.hold; }
    const h = fig.A && fig.A.hero;
    if (h) h.mixer.update(dt);
    else if (st.is === 'fallen' && fig.body) fig.body.rotation.z = Math.min(Math.PI / 2, fig.body.rotation.z + dt * 2.5);
    /* the extras ride the body's middle, and die down when it falls */
    if (fig.fx) {
      for (const r of fig.rides || []) {
        if (r.held) continue;
        /* where the extras lie in the figure's frame, said in the bone's: from now on they move, turn and fall with it */
        const T = fig.THREE, M = new T.Matrix4();
        g.updateMatrixWorld(true);
        M.copy(r.bone.matrixWorld).invert().multiply(g.matrixWorld);
        M.decompose(r.group.position, r.group.quaternion, r.group.scale);
        r.bone.add(r.group); r.held = true;
      }
      if (st.is === 'fallen') fig.fade = Math.max(0, fig.fade - dt / k.dieDownS);
      const now = ctx.now || 0;
      fig.seen = false;
      for (const e of fig.fx.list) {
        if (e.kind === 'glow') {
          const f = 0.75 + 0.25 * Math.sin(now * e.hz * Math.PI * 2 + e.phase) + (st.is === 'fight' ? 0.25 : 0);
          e.o.scale.setScalar(e.size * f * (0.3 + 0.7 * fig.fade));
          e.o.material.opacity = Math.min(1, f) * fig.fade;
        } else if (e.kind === 'smoke') {
          const age = (e.age + dt) % e.life, again = age < e.age || !e.born;
          e.age = age;
          const pts = e.from && fig.points && fig.points.get(e.from);
          if (pts && pts.length && again) {
            /* born where its point is now, then left to rise: the body moves on, the smoke stays in the air */
            if (!fig.seen) { g.updateMatrixWorld(true); fig.seen = true; }
            const v = pts[e.n % pts.length].getWorldPosition(new fig.THREE.Vector3());
            g.worldToLocal(v); e.at = { x: v.x, y: v.y, z: v.z }; e.born = true;
          }
          const q = e.age / e.life;
          e.o.position.set(e.at.x + e.drift * q, e.at.y + e.rise * q, e.at.z - 0.2 * q);
          e.o.scale.setScalar(e.size * (0.6 + 1.6 * q));
          e.o.material.opacity = e.opacity * Math.sin(q * Math.PI) * (st.is === 'fallen' ? fig.fade : 1);
          if (e.wisp) wind(fig, e, q, pts, now, dt, st);
        }
      }
    }
  }

  global.MonsterForm = { can, make, state, want, step };
})(typeof window !== 'undefined' ? window : globalThis);
