/*
 * game1 trackside - what stands beside the line in a town with a station: the
 * passenger station, the signal and the buffer stop. Our own Blender models
 * (tools/blender/railway/, docs/art/sheets/) with their own baked look, so
 * nothing here paints them. Scenery only: no rule, no card, no tile, no room.
 *
 * What stands where, the lamps' colours and how far the signal's arm drops are
 * components.json world.station.props; this file names no model and holds no
 * number of its own. A prop's file is fetched the first time a station is on
 * view; until it comes, and with ?sculpt=off, the line stands without it.
 *
 *   const T = Trackside.create(THREE, props, { load, H, onLoad })
 *   T.stand(station, name)   put them by a line { trackX, endZ }, or null for none
 *   T.signal(true)           a train is on the line: the arm drops; false: level, stop
 *   T.update(dt, night)      the arm swings, the lamps come up as it gets dark
 */
(function (global) {
  'use strict';

  /** The town's name on the station's blank board: paint on nothing, so the planks show through. */
  function nameBoard(THREE, text, B) {
    const c = document.createElement('canvas');
    c.width = 512; c.height = Math.round(512 * B.sizeM[1] / B.sizeM[0]);
    const g = c.getContext('2d');
    g.fillStyle = B.ink; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.font = `700 ${Math.round(c.height * B.letter)}px "IM Fell English SC", Georgia, "Times New Roman", serif`;
    g.fillText(text, c.width / 2, c.height * 0.54, c.width * 0.94);
    const tex = new THREE.CanvasTexture(c); tex.encoding = THREE.sRGBEncoding; tex.anisotropy = 4;
    return new THREE.Mesh(new THREE.PlaneGeometry(B.sizeM[0], B.sizeM[1]), new THREE.MeshLambertMaterial({ map: tex, transparent: true, polygonOffset: true, polygonOffsetFactor: -2 }));
  }

  /** A soft round glow, one texture for every lamp. */
  let halo = null;
  function glowTexture(THREE) {
    if (halo) return halo;
    const c = document.createElement('canvas'); c.width = c.height = 64;
    const g = c.getContext('2d'), r = g.createRadialGradient(32, 32, 1, 32, 32, 32);
    r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.25, 'rgba(255,255,255,0.55)'); r.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = r; g.fillRect(0, 0, 64, 64);
    halo = new THREE.CanvasTexture(c);
    return halo;
  }

  /** A lamp's glow, unlit: { colour, sizeM }. */
  function glow(THREE, spec) {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTexture(THREE), color: spec.colour, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    s.scale.set(spec.sizeM, spec.sizeM, 1); s.visible = false;
    return s;
  }

  function create(THREE, props, o) {
    const group = new THREE.Group(), lamps = [], loaded = new Set();
    let arm = null, go = false, key = null, stood = 0;

    function lamp(at, spec) {
      const s = glow(THREE, spec);
      at.add(s); lamps.push({ s, spec });
    }

    function stand(line, name) {
      const k = line ? `${line.trackX}|${line.endZ}|${name}` : null;
      if (k === key) return;
      key = k; stood++; while (group.children.length) group.remove(group.children[0]); lamps.length = 0; arm = null;
      if (!line || !o.load) return;
      const mine = stood;
      for (const [id, p] of Object.entries(props.models)) {
        o.load({ id, base: props.base }, (root) => {
          if (mine !== stood) return;          // the view has moved on while the file came
          const m = root.clone(true), x = line.trackX + p.fromTrackM, z = p.z !== undefined ? p.z : line.endZ;
          m.position.set(x, o.H(x, z), z); m.rotation.y = (p.turnDeg || 0) * Math.PI / 180;
          m.userData.trackside = id; group.add(m);
          for (const [at, spec] of Object.entries(p.lamps || {})) { const e = m.getObjectByName(at); if (e) lamp(e, spec); }
          if (p.arm) { const a = m.getObjectByName(p.arm.piece); if (a) { arm = { a, drop: p.arm.dropDeg * Math.PI / 180, rate: p.arm.degPerS * Math.PI / 180, at: go ? 1 : 0 }; a.rotation.z = arm.at * arm.drop; } }
          if (p.board && name) { const e = m.getObjectByName(p.board.at); if (e) { const b = nameBoard(THREE, name, p.board); b.position.z = p.board.outM; e.add(b); } }
          if (global.Crews) global.Crews.place(THREE, m, id);   // the stationmaster and the porter
          if (!loaded.has(id)) { loaded.add(id); if (o.onLoad) o.onLoad(id); }
        });
      }
    }

    function signal(on) { go = !!on; }

    const v = new THREE.Vector3();
    /** @param {{x,y,z}} [eye] where you look from: a glow stands out of its lantern towards you */
    function update(dt, night, eye) {
      if (arm) {
        const want = go ? 1 : 0, step = arm.rate * dt / Math.abs(arm.drop);
        arm.at += Math.max(-step, Math.min(step, want - arm.at));
        arm.a.rotation.z = arm.at * arm.drop;
      }
      for (const l of lamps) {
        const k = Math.max(0, Math.min(1, (night - props.lampsFrom) / (1 - props.lampsFrom)));
        l.s.visible = k > 0.01; l.s.material.opacity = k * props.lampGlow;
        if (eye && l.s.visible) { l.s.parent.worldToLocal(v.copy(eye)); l.s.position.copy(v.setLength(props.lampOutM || 0)); }
        if (l.spec.go) l.s.material.color.set(arm && arm.at > 0.5 ? l.spec.go : l.spec.colour);
      }
    }

    /** How much rail the props on view bring with them, once their files are in. */
    const railsFrom = () => Math.max(0, ...Object.entries(props.models).map(([id, p]) => (loaded.has(id) ? p.ownTrackM || 0 : 0)));

    return { group, stand, signal, update, railsFrom,
      state: () => ({ stood: group.children.length, lamps: lamps.length, go, arm: arm ? +(arm.a.rotation.z * 180 / Math.PI).toFixed(1) : null }) };
  }

  global.Trackside = { create, glow };
})(typeof window !== 'undefined' ? window : globalThis);
