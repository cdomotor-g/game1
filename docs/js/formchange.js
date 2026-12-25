/*
 * game1 a hero's other form in the 3D world - a hero who has more than one look
 * (characters.json figure.forms: Athena, as old Mentor and as herself) changes
 * from one to the other when their player asks.
 *
 * LOOKS ONLY. The card, the numbers, the kit and the traits are the hero's own
 * whichever form they stand in; changing costs nothing and is allowed at any
 * time. It is still a move on the table ({ kind: 'form', id }, docs/js/table.js),
 * because a game is its setup and its moves: that is how the form is kept with
 * the game and how every other player at a server's table comes to see it.
 *
 * It is on or off in one place, components.json personModel.heroes.forms.live;
 * ?forms=on (or off) in the address asks for it either way on one screen. While
 * it is off every hero stands in the plain `figure` they always had.
 *
 * How the change is drawn is forms.effects, by the name in figure.change:
 * mist winds up round the figure from the ground, the new form stands in it
 * (and the mist waits, if its model is still on the way), then it blows off and
 * a few feathers come down. Nothing here names a hero.
 *
 *   FormChange.on(D)                       // is it on for this screen
 *   FormChange.of(D, hero)                 // { list, now, next } or null: a hero with one look has none
 *   FormChange.dress(D, figure, hero)      // what townlife.js personModel wears for this hero
 *   const fx = FormChange.create(THREE, D, spec, heightM)   // .group, .update(dt, ready) -> { swap, done }
 *
 * The first half needs no THREE and no DOM; tools/check-heroes.mjs plays it.
 */
(function (global) {
  'use strict';

  const spec = (D) => ((D.raw.components.personModel || {}).heroes || {}).forms || null;
  const asked = (() => { try { return new URLSearchParams(global.location ? global.location.search : '').get('forms'); } catch (e) { return null; } })();
  function on(D) { const s = spec(D); return !!s && (asked === 'on' || (s.live === true && asked !== 'off')); }

  const charOf = (D, hero) => (D.raw.characters.characters || []).find((c) => c.id === hero.id) || null;
  /** The forms of a hero, the one they stand in and the one a change would bring; null for a hero with one look. */
  function of(D, hero) {
    const ch = hero && charOf(D, hero), list = (ch && ch.figure && ch.figure.forms) || [];
    if (list.length < 2) return null;
    const k = Math.max(0, list.findIndex((f) => f.id === hero.form));
    return { list, now: list[k], next: list[(k + 1) % list.length], change: ch.figure.change };
  }
  /** What the figure wears: the form's own model and what it holds, or the hero's plain figure while forms are off. */
  function dress(D, figure, hero) {
    const f = on(D) ? of(D, hero) : null;
    return f ? { model: f.now.model, held: f.now.held } : figure || null;
  }

  /* ------------------------------------------------------------ drawing */

  const ink = (D, name) => (global.Magic ? global.Magic.inkHex(D, name) : '#cccccc');
  const ease = (x) => { const k = Math.max(0, Math.min(1, x)); return k * k * (3 - 2 * k); };
  /* the same change looks the same every time: its scatter is counted, not rolled */
  const at = (n) => { const x = Math.sin(n * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x); };

  function puffTexture(THREE) {
    const c = document.createElement('canvas'); c.width = c.height = 128;
    const x = c.getContext('2d');
    for (let n = 0; n < 26; n++) {
      const a = at(n) * Math.PI * 2, r = at(n + 40) * 30, cx = 64 + Math.cos(a) * r, cy = 64 + Math.sin(a) * r, R = 16 + at(n + 80) * 18;
      const g = x.createRadialGradient(cx, cy, 0, cx, cy, R);
      g.addColorStop(0, 'rgba(255,255,255,0.34)'); g.addColorStop(1, 'rgba(255,255,255,0)');
      x.fillStyle = g; x.fillRect(0, 0, 128, 128);
    }
    return new THREE.CanvasTexture(c);
  }
  /** An owl's feather, quill down: a pale vane barred across, drawn in the page. */
  function featherTexture(THREE, vane, bar) {
    const c = document.createElement('canvas'); c.width = 64; c.height = 192;
    const x = c.getContext('2d');
    const edge = (y) => 22 * Math.pow(Math.sin(Math.PI * Math.pow(Math.max(0, Math.min(1, y)), 0.72)), 0.7);
    x.beginPath(); x.moveTo(32, 6);
    for (let k = 0; k <= 30; k++) x.lineTo(32 + edge(k / 30), 6 + k * 5);
    for (let k = 30; k >= 0; k--) x.lineTo(32 - edge(k / 30) * 0.8, 6 + k * 5);
    x.closePath(); x.fillStyle = vane; x.fill();
    x.save(); x.clip(); x.strokeStyle = bar; x.globalAlpha = 0.8; x.lineWidth = 9;
    for (let y = 28; y < 160; y += 24) { x.beginPath(); x.moveTo(4, y + 8); x.quadraticCurveTo(32, y - 8, 60, y + 8); x.stroke(); }
    x.restore();
    x.strokeStyle = bar; x.lineWidth = 2.4; x.beginPath(); x.moveTo(32, 10); x.lineTo(32, 188); x.stroke();
    return new THREE.CanvasTexture(c);
  }
  const textures = new Map();
  const once = (key, make) => { if (!textures.has(key)) textures.set(key, make()); return textures.get(key); };

  /**
   * One change, being drawn. `update(dt, ready)` every frame: `swap` is true once, when the mist is
   * thick and the new form is ready to stand in it; `done` when the last feather has gone.
   */
  function create(THREE, D, s, heightM) {
    const group = new THREE.Group(), H = heightM || 1.8, M = s.mist, F = s.feathers, G = s.motes;
    /* lit by the day like everything else, so it does not glow at night: flat to the eye, but its light falls on it from above */
    const up = (geo) => { const n = geo.attributes.normal; for (let k = 0; k < n.count; k++) n.setXYZ(k, 0, 1, 0); return geo; };
    /* the puffs are one picture turned five ways: the picture is turned and not the plane, whose light must go on falling from above */
    const turned = (g, a) => { const u = g.attributes.uv; for (let k = 0; k < u.count; k++) { const x = u.getX(k) - 0.5, y = u.getY(k) - 0.5; u.setXY(k, 0.5 + x * Math.cos(a) - y * Math.sin(a), 0.5 + x * Math.sin(a) + y * Math.cos(a)); } return g; };
    const mistTex = once('mist', () => puffTexture(THREE)), geos = [0, 1, 2, 3, 4].map((k) => turned(up(new THREE.PlaneGeometry(1, 1)), k * 1.257));
    const puffs = [];
    for (let n = 0; n < M.puffs; n++) {
      const m = new THREE.Mesh(geos[n % geos.length], new THREE.MeshLambertMaterial({ map: mistTex, color: ink(D, M.colour), transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide }));
      m.renderOrder = 6; group.add(m);
      puffs.push({ m, a: at(n) * Math.PI * 2, y: (n + 0.5) / M.puffs, r: M.ringM * (0.35 + 0.75 * at(n + 9)), size: M.sizeM[0] + (M.sizeM[1] - M.sizeM[0]) * at(n + 23), late: at(n + 31) * 0.25 });
    }
    const fTex = once(`feather:${F.vane}:${F.bar}`, () => featherTexture(THREE, ink(D, F.vane), ink(D, F.bar))), feathers = [];
    for (let n = 0; n < F.count; n++) {
      const g = up(new THREE.PlaneGeometry(F.lengthM / 3, F.lengthM));
      const m = new THREE.Mesh(g, new THREE.MeshLambertMaterial({ map: fTex, emissive: '#303030', emissiveMap: fTex, transparent: true, opacity: 0, alphaTest: 0.05, side: THREE.DoubleSide }));
      m.renderOrder = 7; group.add(m);
      feathers.push({ m, a: (n / F.count) * Math.PI * 2 + at(n + 51), r: F.outM * (0.55 + 0.6 * at(n + 52)), y0: H * (0.75 + 0.45 * at(n + 53)), late: at(n + 54) * 0.35, turn: 1.2 + at(n + 55) * 1.6 });
    }
    const pos = new Float32Array(G.count * 3), motes = new THREE.Points(new THREE.BufferGeometry(), new THREE.PointsMaterial({ map: mistTex, color: ink(D, G.colour), size: G.sizeM, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending }));
    motes.geometry.setAttribute('position', new THREE.BufferAttribute(pos, 3)); motes.frustumCulled = false; motes.renderOrder = 7; group.add(motes);
    let clock = 0, wait = 0, all = 0, swapped = false;
    function update(dt, ready, camera) {
      all += dt;
      /* the mist holds, turning, until the new form can stand in it - or gives up waiting */
      const hold = !swapped && clock >= s.gatherS && !ready && wait < s.waitS;
      if (hold) wait += dt; else clock += dt;
      let swap = false;
      if (!swapped && clock >= s.gatherS && (ready || wait >= s.waitS)) { swapped = true; swap = true; }
      const inK = clock / s.gatherS, outK = Math.max(0, clock - s.gatherS) / s.clearS;
      for (const p of puffs) {
        const k = ease((inK - p.y * 0.45 - p.late * 0.4) / 0.5), o = ease(outK * 1.25 - p.late);
        const a = p.a + all * M.turnsPerS * Math.PI * 2, r = p.r * (1.5 - 0.5 * k) + o * M.blowM;
        p.m.position.set(Math.cos(a) * r, 0.12 + p.y * H * 1.02 + o * 0.5, Math.sin(a) * r);
        p.m.scale.setScalar(p.size * (0.5 + 0.5 * k + 0.7 * o));
        p.m.material.opacity = M.opacity * k * (1 - o);
        if (camera) p.m.lookAt(camera.position);
      }
      const fall = Math.max(0, clock - s.gatherS * 0.9) / F.fallS;
      for (const f of feathers) {
        const k = Math.max(0, Math.min(1, (fall - f.late) / (1 - 0.35))), y = f.y0 * (1 - k) + 0.03, sway = Math.sin(k * 9 + f.a * 3) * (1 - k);
        f.m.position.set(Math.cos(f.a + k * f.turn) * f.r * (0.6 + 0.6 * k) + sway * 0.14, y, Math.sin(f.a + k * f.turn) * f.r * (0.6 + 0.6 * k));
        f.m.rotation.set(-Math.PI / 2 * (0.55 + 0.45 * k) + sway * 0.7, f.a + k * f.turn * 2, sway * 0.9, 'YXZ');
        f.m.material.opacity = k <= 0 ? 0 : Math.min(1, k * 8) * (1 - ease((clock - s.gatherS - F.fallS) / F.fadeS));
      }
      for (let n = 0; n < G.count; n++) {
        const a = at(n + 200) * Math.PI * 2 + all * 1.1, r = M.ringM * (0.5 + 1.1 * at(n + 300)), y = (at(n + 400) + all * G.riseMps / H) % 1;
        pos[n * 3] = Math.cos(a) * r; pos[n * 3 + 1] = y * H * 1.15; pos[n * 3 + 2] = Math.sin(a) * r;
      }
      motes.geometry.attributes.position.needsUpdate = true;
      motes.material.opacity = G.opacity * ease(inK) * (1 - ease(outK));
      return { swap, swapped, done: clock >= s.gatherS + Math.max(s.clearS, F.fallS + F.fadeS) };
    }
    function dispose() { geos.forEach((g) => g.dispose()); for (const p of puffs) p.m.material.dispose(); for (const f of feathers) { f.m.geometry.dispose(); f.m.material.dispose(); } motes.geometry.dispose(); motes.material.dispose(); }
    return { group, update, dispose };
  }

  global.FormChange = { spec, on, of, dress, create };
})(typeof window !== 'undefined' ? window : globalThis);
