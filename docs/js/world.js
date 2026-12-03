/*
 * game1 world - one player's town in three dimensions (ROADMAP step 5, design
 * note 17, "The world in three dimensions").
 *
 * THE RULES EXIST ONCE. This file is a view of the table that docs/js/table.js
 * runs, the way a card is a view of the data: it never holds a rule. Every move
 * it offers is a Table.act() the playtest tool could make, every refusal is the
 * engine's own sentence, and the night is Table.pass() - the five phases nobody
 * chooses in, settled while the screen is dark. If walking about needs something
 * the rules do not say, that is a finding in the review, never a number here.
 *
 * How the stage looks - its size, where things stand, the skies - is
 * data/components.json `world`. How one thing looks is `look()`, the one slot:
 * today it stands a drawn plate up as a paper cut-out, cropped round its subject
 * by docs/js/framing.js exactly as a card window is; a low-poly model later is a
 * change to look() and nowhere else.
 *
 * No DOM of its own beyond the canvas it is handed: the page (docs/world/) owns
 * the panels and asks this file what is in reach.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const E = global.Engine;
  const THREE = global.THREE;
  const F = global.Framing;
  const W = () => D.raw.components.world;
  const art = () => (D.raw.art && D.raw.art.renders) || {};
  const terrainColour = (id) => ((D.raw.terrain.terrains || []).find((x) => x.id === id || x.code === id) || {}).colour || W().sky.day;

  /* ------------------------------------------------------------ the one slot */

  /**
   * How a thing looks. `thing` = { kind: 'building' | 'site' | 'crop' | 'stall', id, label }.
   * A building, a site and the stall are their building tile's plate; a crop is
   * its crop tile's. The screen reads the small JPEG copy, never the PNG.
   */
  function look(thing) {
    const plateId = thing.kind === 'crop' ? `tile-crop-${thing.id}` : `tile-${thing.kind === 'stall' ? 'market' : thing.id}`;
    const plate = art()[plateId] || null;
    const shape = thing.kind === 'crop' ? W().crop : W().cutout;
    return { as: 'cutout', plate, src: plate ? `../book/art/${plateId}-s.jpg` : null, height: shape.height, aspect: shape.aspect, label: thing.label, faint: thing.kind === 'site' };
  }

  /* ------------------------------------------------------------ drawing */

  const loader = THREE ? new THREE.TextureLoader() : null;
  const textures = new Map();

  /** A label on a card: ink on tallow, the house's own two colours. */
  function labelTexture(text, wide) {
    const c = document.createElement('canvas');
    c.width = wide ? 512 : 256; c.height = 64;
    const g = c.getContext('2d');
    g.fillStyle = W().sky.day; g.fillRect(0, 0, c.width, c.height);
    g.strokeStyle = W().sky.night; g.lineWidth = 3; g.strokeRect(2, 2, c.width - 4, c.height - 4);
    g.fillStyle = W().sky.night; g.font = '600 28px Georgia, "Times New Roman", serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    g.fillText(text, c.width / 2, c.height / 2 + 2, c.width - 16);
    const t = new THREE.CanvasTexture(c); t.encoding = THREE.sRGBEncoding;
    return t;
  }

  /** A plate's texture, cropped to the cut-out's shape round the plate's subject. */
  function plateTexture(view) {
    const key = `${view.src}|${view.aspect}`;
    if (textures.has(key)) return textures.get(key);
    const tex = loader.load(view.src);
    tex.encoding = THREE.sRGBEncoding;
    const p = view.plate;
    const box = F.crop({ width: p.width, height: p.height }, p.subject || F.WHOLE_PLATE, view.aspect, D.raw.art.pad || 0, p.focal, p.focalTarget || D.raw.art.focalTarget);
    tex.repeat.set(box.w, box.h);
    tex.offset.set(box.x, 1 - box.y - box.h);
    textures.set(key, tex);
    return tex;
  }

  /** A plate stood up on its card base, facing the middle of the hex. */
  function cutout(view, at, data) {
    const g = new THREE.Group();
    const w = view.height * view.aspect, h = view.height;
    const map = view.src ? plateTexture(view) : labelTexture(view.label, true);
    const face = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshLambertMaterial({ map, side: THREE.DoubleSide, transparent: view.faint, opacity: view.faint ? 0.45 : 1 }));
    face.position.y = W().cutout.stand + h / 2;
    face.userData = data;
    const base = new THREE.Mesh(new THREE.BoxGeometry(w * 0.6, W().cutout.stand, 0.6), new THREE.MeshLambertMaterial({ color: W().sky.night }));
    base.position.y = W().cutout.stand / 2;
    const tag = new THREE.Mesh(new THREE.PlaneGeometry(Math.min(w, 6), 0.75), new THREE.MeshBasicMaterial({ map: labelTexture(view.label, true), side: THREE.DoubleSide }));
    tag.position.y = W().cutout.stand + h + 0.6;
    tag.userData = data;
    g.add(face, base, tag);
    g.position.set(at.x, 0, at.z);
    g.lookAt(0, 0, 0);
    return { group: g, pick: [face, tag] };
  }

  /** A flat hexagon of ground, a point to the east. */
  function hex(radius, colour, at) {
    const m = new THREE.Mesh(new THREE.CircleGeometry(radius, 6), new THREE.MeshLambertMaterial({ color: colour }));
    m.rotation.x = -Math.PI / 2;
    if (at) m.position.set(at.x, -0.02, at.z);
    return m;
  }

  /* ------------------------------------------------------------ the world */

  /**
   * Mount the world on a canvas, for seat `seat` of table `t`. Returns a handle
   * the page drives: refresh() after every move, sky(phase) to turn the day,
   * inReach() for what the player is looking at.
   */
  function mount(canvas, t, seat) {
    const w = W();
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
    renderer.setPixelRatio(Math.min(2, global.devicePixelRatio || 1));
    renderer.outputEncoding = THREE.sRGBEncoding;
    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(62, 1, 0.1, 600);
    const LIGHT = { hemi: 0.55, sun: 0.5 };
    const hemi = new THREE.HemisphereLight(0xffffff, 0x444033, LIGHT.hemi);
    const sun = new THREE.DirectionalLight(0xffffff, LIGHT.sun);
    sun.position.set(30, 60, 20);
    scene.add(hemi, sun);
    const stage = new THREE.Group();
    scene.add(stage);
    let picks = [];

    const R = w.hexRadius;
    const me = () => t.seats[seat];
    const town = () => me().town;
    /* The road leaves to the north; the route's first hex out of this place is the neighbour it crosses into. */
    const route = () => D.raw.places.routes.find((r) => r.between.includes(me().place));
    const roadAngle = -Math.PI / 2;
    const ringAt = (frac, k, n, gap) => {
      const span = Math.PI * 2 - 2 * gap, a = roadAngle + gap + (span * (k + 0.5)) / Math.max(1, n);
      return { x: Math.cos(a) * R * frac, z: Math.sin(a) * R * frac };
    };

    function build() {
      while (stage.children.length) stage.remove(stage.children[0]);
      picks = [];
      const tw = town();
      /* the hex, and its six neighbours in the town's own country */
      stage.add(hex(R, terrainColour(tw.terrain[0])));
      if (w.neighbourRing) {
        const around = [...tw.terrain, ...tw.waters];
        const rt = route();
        for (let k = 0; k < 6; k++) {
          const a = -Math.PI / 2 + (k * Math.PI) / 3;
          let ground = around[k % around.length];
          if (k === 0 && rt) ground = rt.between[0] === me().place ? rt.ground[0] : rt.ground[rt.ground.length - 1];
          stage.add(hex(R * 0.98, terrainColour(ground), { x: Math.cos(a) * R * Math.sqrt(3), z: Math.sin(a) * R * Math.sqrt(3) }));
        }
      }
      /* the road, out to the stall and beyond */
      const road = new THREE.Mesh(new THREE.PlaneGeometry(w.road.width, R * 1.6), new THREE.MeshLambertMaterial({ color: w.road.colour }));
      road.rotation.x = -Math.PI / 2; road.position.set(0, 0.01, -R * 0.8);
      stage.add(road);

      const place = (thing, at, data) => { const c = cutout(look(thing), at, data); stage.add(c.group); picks.push(...c.pick); };
      /* the market as a stall, on the road */
      place({ kind: 'stall', label: `Market - ${(D.raw.places.places.find((p) => p.id === me().place) || {}).name || me().place}` }, { x: 0, z: -R * w.stall.edge }, { kind: 'stall' });
      /* the buildings, round the middle */
      const bs = tw.buildings;
      bs.forEach((b, k) => place({ kind: 'building', id: b.id, label: D.name('building', b.id) }, ringAt(w.ring.buildings, k, bs.length, 0.35), { kind: 'building', id: b.id, uid: b.uid }));
      /* the sites, further out, faint until finished */
      tw.sites.forEach((s, k) => place({ kind: 'site', id: s.id, label: `${D.name('building', s.id)} ${s.points}/${s.need}${s.repair ? ' (repair)' : ''}` }, ringAt(w.ring.sites, k, tw.sites.length, 0.5), { kind: 'site', id: s.id, uid: s.uid }));
      /* the crops, close in */
      const crops = tw.pending.filter((p) => p.kind === 'crop');
      crops.forEach((c, k) => place({ kind: 'crop', id: c.crop, label: `${D.name('commodity', c.crop)}: ${c.roundsLeft <= 0 ? 'ripe' : `${c.roundsLeft} to go`}` }, ringAt(w.ring.crops, k, crops.length, 0.6), { kind: 'crop', id: c.crop }));
    }

    /* ---- the player: eye height, walking, looking */
    const you = { x: 0, z: R * 0.25, yaw: Math.PI, pitch: -0.05, keys: new Set(), pad: new Set() };
    function look3() {
      camera.position.set(you.x, w.eyeHeight, you.z);
      const dir = new THREE.Vector3(Math.sin(you.yaw) * Math.cos(you.pitch), Math.sin(you.pitch), Math.cos(you.yaw) * Math.cos(you.pitch));
      camera.lookAt(camera.position.clone().add(dir));
    }
    function walk(dt) {
      const k = you.keys, p = you.pad;
      const fwd = (k.has('w') || k.has('arrowup') || p.has('fwd') ? 1 : 0) - (k.has('s') || k.has('arrowdown') || p.has('back') ? 1 : 0);
      const side = (k.has('d') || p.has('right') ? 1 : 0) - (k.has('a') || p.has('left') ? 1 : 0);
      const turn = (k.has('arrowright') ? 1 : 0) - (k.has('arrowleft') ? 1 : 0);
      you.yaw -= turn * dt * 1.8;
      const s = w.walkSpeed * dt;
      you.x += (Math.sin(you.yaw) * fwd - Math.cos(you.yaw) * side) * s;
      you.z += (Math.cos(you.yaw) * fwd + Math.sin(you.yaw) * side) * s;
      const r = Math.hypot(you.x, you.z), max = R * 1.5;
      if (r > max) { you.x *= max / r; you.z *= max / r; }
    }
    let drag = null;
    canvas.addEventListener('pointerdown', (e) => { drag = { x: e.clientX, y: e.clientY }; canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener('pointermove', (e) => {
      if (!drag) return;
      you.yaw -= (e.clientX - drag.x) * 0.005;
      you.pitch = Math.max(-1.2, Math.min(1.2, you.pitch - (e.clientY - drag.y) * 0.004));
      drag = { x: e.clientX, y: e.clientY };
    });
    canvas.addEventListener('pointerup', () => { drag = null; });

    /* ---- the sky: day is the Actions phase, night the rest */
    const skyNow = new THREE.Color(w.sky.day);
    let skyTo = new THREE.Color(w.sky.day), lightTo = 1;
    function sky(phase) {
      skyTo = new THREE.Color(w.sky[phase] || w.sky.day);
      lightTo = phase === 'night' ? 0.15 : phase === 'dusk' ? 0.6 : 1;
    }
    scene.fog = new THREE.Fog(w.sky.day, R * 1.2, R * 4);

    const ray = new THREE.Raycaster();
    /** What the middle of the view rests on, within reach: { kind, id, uid } or null. */
    function inReach() {
      ray.setFromCamera(new THREE.Vector2(0, 0), camera);
      ray.far = w.reach + w.cutout.height;
      const hit = ray.intersectObjects(picks, false)[0];
      if (!hit) return null;
      return Math.hypot(hit.point.x - you.x, hit.point.z - you.z) <= w.reach ? hit.object.userData : null;
    }

    function size() {
      const r = canvas.getBoundingClientRect();
      renderer.setSize(r.width, r.height, false);
      camera.aspect = r.width / Math.max(1, r.height);
      camera.updateProjectionMatrix();
    }
    global.addEventListener('resize', size);
    size();
    build();

    let last = performance.now();
    function frame(now) {
      const dt = Math.min(0.05, (now - last) / 1000); last = now;
      walk(dt);
      skyNow.lerp(skyTo, Math.min(1, dt * 1.6));
      scene.background = skyNow;
      scene.fog.color = skyNow;
      hemi.intensity += (LIGHT.hemi * lightTo - hemi.intensity) * Math.min(1, dt * 1.6);
      sun.intensity += (LIGHT.sun * lightTo - sun.intensity) * Math.min(1, dt * 1.6);
      look3();
      renderer.render(scene, camera);
      global.requestAnimationFrame(frame);
    }
    global.requestAnimationFrame(frame);

    const handle = { refresh: build, sky, inReach, you, look, renderer, camera, scene, picks: () => picks };
    global.World.current = handle;
    return handle;
  }

  global.World = { mount, look };
})(typeof window !== 'undefined' ? window : globalThis);
