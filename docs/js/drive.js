/*
 * drive.js - driving your own trader's train from the town to the far station.
 *
 * Two halves, and nothing here names an engine or types one of its sizes:
 *
 *   Drive.run is the trip as plain sums, with no picture in it: how far the train has run between the two buffer
 *   stops, which hex and which day that is, when a night falls, and when it has stopped at the platform. The engine
 *   itself is docs/js/steam.js. tools/check-drive.mjs drives every railway in the game through this half.
 *
 *   Drive.stage puts it in the 3D world: the whole line laid at once from one station to the other on a low bank
 *   that evens the hills out, the far station with its name, the train on the rails, and the three places you can
 *   look from (the cab, leaning out of it, and beside the line).
 *
 * Looks and feel only: the trip is the order you gave, and it takes the days it always took however you drive it.
 * What the numbers are is components.json world.drive; it is on when Steam.on() says so.
 */
(function (global) {
  'use strict';
  const clamp = (x, a, b) => Math.max(a, Math.min(b, x));
  const CREWS = ['me', 'fireman', 'crew'];      // who does the work: you do it all, the fireman keeps the fire and water, or they drive too
  const VIEWS = ['cab', 'lean', 'outside'];

  /**
   * One trip. `o`: tp (the trip, docs/js/journey.js trip()), along(tp, legs) -> hexes, legs (done already), room (metres of
   * track between the two buffer stops), length (of the train), spec (world.drive), slopeAt(x) the rise ahead at x metres run.
   */
  function run(o) {
    const { tp, spec } = o, St = global.Steam, X = Math.max(1, o.room - o.length), P = spec.platform, mark = X - P.markFromBuffersM;
    const e = St.engine(spec, spec.start.coal), c = { regulator: 0, brake: 1, whistle: false, back: false };
    const h0 = o.along(tp, o.legs);
    const r = {
      e, c, X, mark, x: (X * h0) / tp.n, crew: 'me', hit: 0, still: 0, arrived: false, coaled: false,
      hexes: () => (tp.n * r.x) / X,
      /** Metres still to the mark on the platform; less than nothing once past it. */
      togo: () => mark - r.x,
      last: (trip) => trip.legsLeft <= 1,
      /** Is it time for the night of the day `trip` stands at? The last one waits until the train has stopped at the platform. */
      due(trip) {
        const done = trip.total - trip.legsLeft;
        return r.last(trip) ? r.arrived : r.hexes() >= o.along(trip, done + 1) - 1e-6;
      },
      shovel() { const ok = St.shovel(e, spec); if (ok) r.coaled = r.shovelled = true; return ok; },
      water() { e.filling = !e.filling; return e.filling; },
      reverse() { if (Math.abs(e.v) < 0.4) c.back = !c.back; return c.back; },
      step(dt) {
        const n = Math.max(1, Math.ceil(dt / 0.034));
        for (let k = 0; k < n; k++) one(dt / n);
      },
      score: () => St.score(r.togo(), r.hit, spec),
    };
    function one(dt) {
      if (r.arrived) { c.regulator = 0; c.brake = 1; }
      if (r.crew !== 'me') { const had = e.coal; St.fireman(e, spec); if (e.coal < had) r.coaled = r.shovelled = true; }
      if (r.crew === 'crew' && !r.arrived) St.driver(e, c, r.togo(), spec);
      r.x += St.step(e, c, dt, spec, o.slopeAt ? o.slopeAt(r.x) : 0);
      /* the buffer stops at either end hold it */
      if (r.x <= 0 && e.v <= 0) { r.x = 0; e.v = 0; }
      if (r.x >= X && e.v >= 0) { r.hit = Math.max(r.hit, e.v); r.x = X; e.v = 0; }
      /* standing still at the platform for a moment is having arrived */
      r.still = Math.abs(e.v) < 0.03 && r.togo() < P.roomPastM && (r.still || c.regulator < 0.05) ? r.still + dt : 0;
      if (r.still > P.settleS) r.arrived = true;
    }
    return r;
  }

  /* ------------------------------------------------------------ the line in the world */

  /** The height of the rails every `stepM` from za to zb: over the highest ground a little way round, then evened out, so the line climbs gently and never dives under a hill. */
  function profile(heightAt, x, za, zb, stepM, L) {
    const n = Math.max(2, Math.ceil(Math.abs(zb - za) / stepM) + 1), dz = (zb - za) / (n - 1), w = Math.max(1, Math.round(L.evenOverM / stepM));
    const high = [], z = (i) => za + dz * i;
    for (let i = 0; i < n; i++) high.push(Math.max(heightAt(x - L.halfM, z(i)), heightAt(x, z(i)), heightAt(x + L.halfM, z(i))));
    const over = high.map((_, i) => Math.max(...high.slice(Math.max(0, i - w), i + w + 1)));
    const even = over.map((_, i) => { const a = over.slice(Math.max(0, i - w), i + w + 1); return a.reduce((s, y) => s + y, 0) / a.length; });
    const at = (q) => { const f = clamp((q - za) / dz, 0, n - 1), i = Math.min(n - 2, Math.floor(f)); return even[i] + (even[i + 1] - even[i]) * (f - i); };
    return { n, z, y: even, at, high };
  }

  /**
   * Loose stones for the bank and the bed. The texture is laid from above by where a point
   * stands in the world, so it runs straight on from one piece of the line to the next.
   */
  function stonesOf(THREE, map, tileM) {
    if (!map) return null;
    const m = new THREE.MeshLambertMaterial({ map, side: THREE.DoubleSide });
    m.onBeforeCompile = (sh) => {
      sh.vertexShader = sh.vertexShader.replace('#include <uv_vertex>', `vec4 stoneAt = vec4( position, 1.0 );
#ifdef USE_INSTANCING
  stoneAt = instanceMatrix * stoneAt;
#endif
  vUv = ( modelMatrix * stoneAt ).xz / ${Number(tileM).toFixed(3)};`);
    };
    return m;
  }

  /** The bank the line stands on, wherever the rails are above the ground: a flat top and two sides down to the grass. */
  function bank(THREE, pr, heightAt, x, L, stones) {
    const pos = [], idx = [], foot = (sx, i) => { const y = pr.y[i]; let w = L.halfM; for (let k = 0; k < 4; k++) w = L.halfM + Math.max(0, y - heightAt(x + sx * w, pr.z(i))) * L.batter; return { x: x + sx * w, y: Math.min(y, heightAt(x + sx * w, pr.z(i))) - 0.12 }; };
    for (let i = 0; i < pr.n; i++) {
      const a = foot(-1, i), b = foot(1, i), y = pr.y[i], z = pr.z(i);
      pos.push(a.x, a.y, z, x - L.halfM, y, z, x + L.halfM, y, z, b.x, b.y, z);
      if (i) for (let k = 0; k < 3; k++) { const p = (i - 1) * 4 + k, q = i * 4 + k; idx.push(p, p + 1, q, p + 1, q + 1, q); }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx);
    const flat = g.toNonIndexed(); flat.computeVertexNormals();
    const m = new THREE.Mesh(flat, stones || new THREE.MeshLambertMaterial({ color: L.colour, side: THREE.DoubleSide }));
    m.name = 'bank'; m.receiveShadow = true;
    return m;
  }

  /** A bed of coals with flames over it, in grey: the page's own colour for how hot the fire is tints it. */
  function embers(THREE, F) {
    const c = document.createElement('canvas'), n = c.width = c.height = 128, g = c.getContext('2d');
    let s = 7; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
    g.fillStyle = '#b5b5b5'; g.fillRect(0, 0, n, n);
    for (let i = 0; i < 46; i++) {                        // tongues of flame, brightest at the root
      const x = rnd() * n, w = 5 + rnd() * 12, top = n * (0.05 + rnd() * 0.45), v = 170 + Math.floor(rnd() * 85);
      g.fillStyle = `rgba(${v},${v},${v},.45)`; g.beginPath(); g.moveTo(x - w, n * 0.72); g.quadraticCurveTo(x - w * 0.4, n * 0.45, x + (rnd() - 0.5) * w * 2, top); g.quadraticCurveTo(x + w * 0.6, n * 0.45, x + w, n * 0.72); g.fill();
    }
    for (let i = 0; i < 90; i++) {                        // the coals
      const y = n * (0.62 + rnd() * 0.4), x = rnd() * n, r = 3 + rnd() * 7, v = rnd() < 0.45 ? 40 + rnd() * 50 : 150 + rnd() * 105;
      g.fillStyle = `rgb(${v | 0},${v | 0},${v | 0})`; g.beginPath(); for (let k = 0; k < 6; k++) { const a = k * 1.05 + rnd() * 0.5; g.lineTo(x + Math.cos(a) * r, y + Math.sin(a) * r * 0.8); } g.fill();
    }
    const t = new THREE.CanvasTexture(c); return t;
  }

  /**
   * The dials, levers, fire and gauge glass of the cab (world.drive.fittings: one model for every engine), hung at the engine's own
   * `backhead` mark and size. What moves is a named piece of the model; how far it goes is on the piece (a0 to a1 in degrees, slide, fill).
   */
  function fittings(THREE, root, at, F) {
    const m = root.clone(true), k = at.userData.scale || 1, get = (n) => m.getObjectByName(n), rest = {}, now = {};
    m.scale.setScalar(k); m.position.z = -F.proudM; at.add(m);      // a finger's width off the boiler's own back, or the two flicker through each other
    for (const n of ['whistle', 'door_L', 'door_R']) { const o = get(n); if (o) rest[n] = o.position.clone(); }
    const own = [], paint = (n, mat) => { const o = get(n); own.push(mat); if (o) o.traverse((q) => { if (q.isMesh) { q.material = mat; q.castShadow = false; } }); };
    const glow = new THREE.MeshBasicMaterial({ color: F.fire.cold }), cold = new THREE.Color(F.fire.cold), low = new THREE.Color(F.fire.low), hot = new THREE.Color(F.fire.hot);
    paint('fire', glow); glow.map = embers(THREE, F.fire); own.push(glow.map);
    const disc = get('fire');
    if (disc) disc.traverse((q) => {
      if (!q.isMesh) return;
      /* laid across the disc by where each point is, whatever the model file says */
      const g = q.geometry = q.geometry.clone(), P = g.attributes.position, uv = new Float32Array(P.count * 2); own.push(g); g.computeBoundingBox();
      const b = g.boundingBox, w = b.max.x - b.min.x || 1, h = b.max.y - b.min.y || 1;
      for (let i = 0; i < P.count; i++) { uv[i * 2] = (P.getX(i) - b.min.x) / w; uv[i * 2 + 1] = (P.getY(i) - b.min.y) / h; }
      g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    });
    paint('glass', new THREE.MeshLambertMaterial({ color: F.glass.colour, transparent: true, opacity: F.glass.alpha, depthWrite: false }));
    paint('water', new THREE.MeshLambertMaterial({ color: F.glass.water }));
    const lamp = new THREE.PointLight(F.fire.hot, 0, F.fire.reachM * k, 2); lamp.position.set(0, F.fire.at[0], -F.fire.at[1]); m.add(lamp);
    /* a hand moves a lever, it does not jump there */
    const ease = (n, to, dt, rate) => (now[n] = now[n] === undefined || dt === 0 ? to : now[n] + (to - now[n]) * (1 - Math.exp(-dt * rate)));
    const turn = (n, axis, f, dt, rate) => { const o = get(n), u = o && o.userData; if (o) o.rotation[axis] = (u.a0 + (u.a1 - u.a0) * ease(n, clamp(f, 0, 1), dt, rate)) * Math.PI / 180; };
    let open = 0, t = 0;
    return {
      root: m,
      set(r, dt) {
        const e = r.e, c = r.c; t += dt;
        turn('regulator', 'z', c.regulator, dt, 10); turn('brake', 'y', c.brake, dt, 10); turn('reverser', 'x', c.back ? 0 : 1, dt, 5);
        turn('needle_steam', 'z', e.steam * F.steamAtFull, dt, 4); turn('needle_speed', 'z', Math.abs(e.v) / F.speedAtFull, dt, 6);
        const w = get('water'); if (w) w.scale.y = Math.max(0.001, w.userData.fill * clamp(ease('water', e.water, dt, 3), 0, 1));
        const pull = ease('whistle', c.whistle ? 1 : 0, dt, 18), wh = get('whistle'); if (wh) wh.position.y = rest.whistle.y + wh.userData.slide * pull;
        /* the doors stand open while the fire is being fed */
        if (r.shovelled) { r.shovelled = false; open = F.fire.openS; }
        open = Math.max(0, open - dt);
        const gap = ease('door', open > 0 ? 1 : F.fire.ajar, dt, 7);
        for (const n of ['door_L', 'door_R']) { const o = get(n); if (o) o.position.x = rest[n].x + o.userData.slide * gap; }
        const f = clamp(e.fire, 0, 1), flick = 1 + 0.07 * Math.sin(t * 11) + 0.05 * Math.sin(t * 17.3);
        glow.color.copy(cold).lerp(low, Math.min(1, f * 2)).lerp(hot, clamp(f * 1.6 - 0.6, 0, 1)).multiplyScalar(flick);
        lamp.intensity = F.fire.light * f * flick * (0.25 + 0.75 * gap);
      },
      dispose() { at.remove(m); for (const x of own) x.dispose(); },
    };
  }

  /** The far station's props are the near one's, mirrored about the middle of the line: the platform keeps facing the road, the signal and the buffers turn round. */
  function farProps(props, nearEnd, farEnd) {
    const models = {};
    for (const [id, p] of Object.entries(props.models)) {
      const z = p.z !== undefined ? p.z : nearEnd;
      models[id] = { ...p, z: nearEnd + farEnd - z, turnDeg: (p.turnDeg || 0) + (p.board ? 0 : 180) };
    }
    return { ...props, models };
  }

  /**
   * Put a trip in the world. `o`: THREE, tp, along, legs, spec, out (going away from the place on view), line { x, near, far }
   * (the track's x, and the z of the face of each buffer stop), heightAt(x, z), fig (what moves along the line) and vehicle (the train in it), kit (vehicleModel),
   * props (world.station.props), names { near, far }, nearStands (the near station is up already), load(hero, cb), sound(id, o), you.
   */
  function stage(o) {
    const { THREE, spec, line, you } = o, v = o.vehicle.userData.vehicle, len = v.length, way = o.out ? -1 : 1, room = Math.abs(line.near - line.far);
    const group = new THREE.Group(); group.name = 'drive-line';
    const pr = profile(o.heightAt, line.x, line.near + 1.5, line.far - 1.5, o.kit.train.segmentM, spec.line);
    /* the nose of the train, x metres into the trip, and the ground it stands on */
    const nose = (x) => (o.out ? line.near - len - x : line.far + len + x);
    const r = run({ tp: o.tp, along: o.along, legs: o.legs, room, length: len, spec, slopeAt: (x) => (pr.at(nose(x) + way * 2) - pr.at(nose(x) - way * len)) / (len + 2) });
    const pts = []; for (let i = 0; i < pr.n; i++) pts.push({ x: line.x, y: pr.y[i], z: pr.z(i) });
    const stones = stonesOf(THREE, o.stones, spec.line.surface.tileM);
    group.add(global.VehicleForm.track(THREE, o.kit, pts, stones)); group.add(bank(THREE, pr, o.heightAt, line.x, spec.line, stones));
    /* a station at each end that has none */
    const sides = [], stood = (props, end, name) => {
      const s = global.Trackside.create(THREE, props, { H: o.heightAt, load: o.load });
      s.stand({ trackX: line.x, endZ: end }, name); s.signal(true); group.add(s.group); sides.push(s);
    };
    if (o.props && global.Trackside) {
      const nearEnd = line.near + o.bufferGapM, farEnd = line.far - o.bufferGapM;
      if (!o.nearStands) stood({ ...o.props, models: Object.fromEntries(Object.entries(o.props.models).map(([id, p]) => [id, p.z === undefined ? p : { ...p, z: p.z - o.stationEndZ + nearEnd }])) }, nearEnd, o.names.near);
      const base = o.nearStands ? 0 : nearEnd - o.stationEndZ;
      stood(farProps({ ...o.props, models: Object.fromEntries(Object.entries(o.props.models).map(([id, p]) => [id, p.z === undefined ? p : { ...p, z: p.z + base }])) }, nearEnd, farEnd), farEnd, o.names.far);
    }

    const d = {
      run: r, group, view: 'cab', length: len, way,
      node: (name) => (v.engine ? v.engine.getObjectByName(name) : null),
      /** Where the train is: its nose along z, and how many hexes out from the place on view. */
      nose: () => nose(r.x),
      setView(name) {
        d.view = VIEWS.includes(name) ? name : VIEWS[(VIEWS.indexOf(d.view) + 1) % VIEWS.length];
        d.face();
        return d.view;
      },
      /** The numbers of the view you are in; an upright phone has its own for some, as it sees so little to either side. */
      looks() { const V = spec.views[d.view], a = d.cam ? d.cam.aspect : (global.innerWidth || 1) / (global.innerHeight || 1); return V.tall && a < spec.views.tallUnder ? { ...V, ...V.tall } : V; },
      /** Look the way that view looks when you come to it. */
      face() {
        const V = d.looks(), ahead = o.out ? Math.PI : 0;
        you.yaw = ahead + (V.yawDeg || 0) * Math.PI / 180; you.pitch = (V.pitchDeg || 0) * Math.PI / 180;
        /* in the cab, part of the way from the line ahead to the middle of the boiler's back, wherever this engine has it */
        const eye = V.towards && d.node('eye'), bh = V.towards && d.node('backhead');
        d.faced = !V.towards || !!(eye && bh);
        if (eye && bh) {
          const a = eye.position, b = bh.position, x = b.x - a.x, z = b.z - a.z;
          you.yaw = ahead + Math.atan2(x, z) * V.towards[0]; you.pitch = -Math.min(V.downMostDeg * Math.PI / 180, Math.atan2(a.y - b.y + V.belowM * (bh.userData.scale || 1), Math.hypot(x, z)) * V.towards[1]);
        }
      },
      setCrew(name) { r.crew = CREWS.includes(name) ? name : CREWS[(CREWS.indexOf(r.crew) + 1) % CREWS.length]; return r.crew; },
      /** One frame. */
      step(dt) {
        const was = { v: r.e.v, blowing: r.e.blowing, hit: r.hit };
        r.step(dt);
        d.t = (d.t || 0) + dt;
        const n = nose(r.x), y = pr.at(n), back = pr.at(n - way * len), p = o.fig.position;
        p.set(line.x, y, n);
        o.fig.lookAt(line.x, y + (y - back) / len, n + way);
        v.works = Object.assign(v.works || {}, { regulator: r.c.regulator, whistle: r.c.whistle, blowing: r.e.blowing, slipping: r.e.slipping });
        if (r.coaled) { v.works.coaled = true; r.coaled = false; d.shovelled = d.t; say('coal'); }
        if (r.e.filling && !d.filling) say('water');
        d.filling = r.e.filling;
        if (r.e.blowing && (!was.blowing || (d.blow = (d.blow || 0) + dt) > spec.sounds.valve.everyS)) { d.blow = 0; say('valve'); }
        if (r.hit > 0.15 && was.hit === 0) say('buffers', Math.min(1.4, 0.4 + r.hit / 3));
        if (r.c.whistle && (!d.blew || d.t - d.blew > spec.sounds.whistle.everyS)) { d.blew = d.t; say('whistle'); }
        if (r.c.brake > 0.3 && Math.abs(r.e.v) > 0.05 && Math.abs(r.e.v) < 3 && (d.t - (d.squeal || -9)) > spec.sounds.brake.everyS) { d.squeal = d.t; say('brake', 0.5 * r.c.brake); }
        global.VehicleForm.animate(o.vehicle, dt, r.e.v);
        if (d.faced === false) d.face();
        if (d.driver) {
          d.driver.visible = d.view === 'outside';
          const busy = d.t - (d.shovelled === undefined ? -99 : d.shovelled) < spec.driver.busyS;
          if (d.driver.visible && d.driver.userData.body) global.TownLife.animate(d.driver.userData.body, { walking: false, motion: busy ? spec.driver.motion : null }, dt);
        }
        const eye = seat();
        you.x = eye.x; you.z = eye.z;
        if (d.fittings) d.fittings.set(r, dt); else fit();
      },
      update(dt, night, eye) { for (const s of sides) s.update(dt, night, eye); },
      camera,
      state: () => {
        const e = r.e;
        return { v: e.v, steam: e.steam, water: e.water, fire: e.fire, fed: e.fed, coal: e.coal, blowing: e.blowing, slipping: e.slipping, priming: e.priming, plug: e.plug, filling: e.filling,
          regulator: r.c.regulator, brake: r.c.brake, whistle: r.c.whistle, back: r.c.back, crew: r.crew, view: d.view, togo: r.togo(), x: r.x, mark: r.mark, hexes: r.hexes(), arrived: r.arrived, hit: r.hit, topMps: spec.move.topMps };
      },
      dispose() {
        v.works = null; v.onBeat = null; d.gone = true;
        if (d.cam) { d.cam.fov = d.fov; d.cam.updateProjectionMatrix(); }
        if (d.fittings) d.fittings.dispose();
        if (d.driver && d.driver.parent) d.driver.parent.remove(d.driver);
        group.traverse((m) => { if (m.isInstancedMesh || m.name === 'bank') { m.geometry.dispose(); if (m.dispose) m.dispose(); } });
      },
    };
    /** Hang the cab's fittings once both the engine and they are in; an engine built in the page has no cab to hang them in. */
    let asked = false;
    function fit() {
      const F = spec.fittings;
      if (asked || !F || !d.node('backhead')) return;
      asked = true;
      if (o.driver) stand();
      o.load({ id: F.model, base: F.base }, (root) => { if (d.gone) return; d.fittings = fittings(THREE, root, d.node('backhead'), F); d.fittings.set(r, 0); });
    }
    /** Whoever is driving, stood on the footplate: seen from outside only, as in the cab their eyes are yours. */
    function stand() {
      const q = d.node('eye');
      if (!q) return;
      d.driver = o.driver; d.driver.position.set(q.position.x, q.position.y - spec.driver.eyeM, q.position.z); d.driver.rotation.set(0, 0, 0);
      q.parent.add(d.driver);
    }
    const S = spec.sounds, at = (gain) => ({ x: o.fig.position.x, z: o.fig.position.z, gain, moving: true });
    /** A noise of the engine's, near your ear in the cab and over there from outside. */
    function say(what, k) { const s = S[what]; if (s && o.sound) o.sound(s.voice, { ...at((s.gain || 1) * (k === undefined ? 1 : k) * (d.view === 'outside' ? 1 : S.inCab)), pitch: s.pitch }); }
    v.onBeat = (k) => say('chuff', 0.45 + 0.55 * k);

    /* where you look from: the engine's own `eye` and `lean` marks; until its file is in, or for an engine built in the page, beside the line */
    const tmp = new THREE.Vector3(), mid = new THREE.Vector3();
    function seat() {
      const q = d.view === 'outside' ? null : d.node(d.view === 'lean' ? 'lean' : 'eye');
      if (q) { const V = d.looks(); o.fig.updateMatrixWorld(true); return q.parent.localToWorld(tmp.copy(q.position).add(mid.set(Math.sign(q.position.x) * (V.outM || 0), 0, V.foreM || 0))); }
      return tmp.set(line.x, 0, nose(r.x) - way * 5);
    }
    function camera(cam) {
      const p = seat(), dir = new THREE.Vector3(Math.sin(you.yaw) * Math.cos(you.pitch), Math.sin(you.pitch), Math.cos(you.yaw) * Math.cos(you.pitch));
      const inside = d.view !== 'outside' && d.node(d.view === 'lean' ? 'lean' : 'eye');
      if (inside) {
        /* the cab rides and rocks a little, more the faster it goes */
        const k = spec.views.rockM * Math.min(1, Math.abs(r.e.v) / spec.move.topMps), t = d.t || 0;
        cam.position.set(p.x + Math.sin(t * 7.3) * k, p.y + Math.abs(Math.sin(t * 9.1)) * k * 0.7, p.z);
      } else {
        const V = d.looks(), ny = pr.at(nose(r.x));
        mid.set(line.x, ny + V.upM, nose(r.x) - way * V.backM);
        cam.position.copy(mid).addScaledVector(dir, -V.awayM);
        cam.position.y = Math.max(cam.position.y, o.heightAt(cam.position.x, cam.position.z) + 0.6);
      }
      cam.lookAt(cam.position.clone().add(dir));
      /* a tall narrow screen sees more up and down in the cab, so that the dials and the line ahead are both in it */
      const V = spec.views, wide = inside ? Math.min(V.tallestDeg, 2 * Math.atan(Math.tan(V.widthDeg * Math.PI / 360) / cam.aspect) * 180 / Math.PI) : 0, f = Math.max(d.fov = d.fov || cam.fov, wide);
      if (Math.abs(cam.fov - f) > 0.01) { cam.fov = f; cam.updateProjectionMatrix(); }
      d.cam = cam;
    }
    d.face();
    return d;
  }

  global.Drive = { run, stage, profile, bank, stonesOf, CREWS, VIEWS };
})(typeof window !== 'undefined' ? window : globalThis);
