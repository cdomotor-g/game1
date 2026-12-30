#!/usr/bin/env node
/*
 * The ships' companies looked at with no browser and no game round them (page.cjs, docs/js/crews.js): each vessel with its
 * people aboard, near and as they are far off.
 *
 *   xvfb-run -a node tools/nobrowser/crews-look.cjs <folder> [vessel ids or all] [views:port,star,top,low,each] [w:1280x800] [crews:on] [check] [inside]
 *
 * A place in personModel.crews.places can be looked at too (station, mast, hangar, castle-gate, castle-hall, castle-kitchen, cathedral, observatory), in plain light;
 * `inside` leaves its roof out of the shadow. A view can also be given: eye:x,y,z,tx,ty,tz,fov in the model's metres. Fails when somebody never arrives. Look at every picture.
 */
const { open, C } = require('./page.cjs'), fs = require('fs'), path = require('path');
const out = process.argv[2] || '/tmp/crews', args = process.argv.slice(3), opt = (k, d) => { const a = args.find((x) => x.startsWith(`${k}:`)); return a ? a.slice(k.length + 1) : d; };
const [w, h] = opt('w', '1280x800').split('x').map(Number), views = opt('views', 'port,star,top,low').split(','); fs.mkdirSync(out, { recursive: true });
(async () => {
  const p = await open(`?crews=${opt('crews', 'on')}`, { w, h, page: 'world/vehicles.html' }), W = p.W, T = W.THREE, raw = W.GameData.raw, S = raw.components, M = S.vehicleModel.heroes.models, looks = S.townLife.traffic.looks;
  const cv = W.document.createElement('canvas'); cv.width = w; cv.height = h; W.document.body.appendChild(cv);
  const R = new T.WebGLRenderer({ canvas: cv, antialias: true, preserveDrawingBuffer: true }); R.setSize(w, h, false); R.outputEncoding = T.sRGBEncoding; R.shadowMap.enabled = true; R.shadowMap.type = T.PCFSoftShadowMap;
  const save = (f) => { const g = R.getContext(), b = new Uint8Array(w * h * 4); g.readPixels(0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, b); const c = C.createCanvas(w, h), x = c.getContext('2d'), d = x.createImageData(w, h); for (let y = 0; y < h; y++) d.data.set(b.subarray((h - 1 - y) * w * 4, (h - y) * w * 4), y * w * 4); x.putImageData(d, 0, 0); fs.writeFileSync(f, c.toBuffer('image/png')); };
  const ids = args[0] && !args[0].includes(':') && args[0] !== 'all' ? args[0].split(',') : Object.keys(S.personModel.crews.vessels); let bad = 0;
  const PL = S.personModel.crews.places || {}, FILES = { station: 'railway/station', mast: 'airfield/mooring-mast', hangar: 'airfield/airship-hangar', 'castle-gate': 'castle/castle', 'castle-hall': 'castle/castle-interior', 'castle-kitchen': 'castle/castle-interior', cathedral: 'buildings/cathedral-interior', observatory: 'buildings/observatory-interior' };
  const kind = (id) => (FILES[id] ? 'place' : M[id].cars ? 'train' : M[id].nose ? 'airship' : 'boat');
  for (const id of ids) {
    const scene = new T.Scene(); scene.background = new T.Color('#b9d2dc'); scene.add(new T.HemisphereLight('#ffffff', '#7b8a80', 0.62));
    const sun = new T.DirectionalLight('#fff1d8', 0.85), L = FILES[id] ? 14 : M[id].lengthM; sun.position.set(-L, L * 1.6, L * 0.8); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -L, right: L, top: L, bottom: -L, far: L * 5 }); sun.shadow.normalBias = 0.03; scene.add(sun);
    const k = kind(id), look = Object.values(looks).find((l) => l.hero === id) || Object.values(looks).find((l) => (k === 'train' ? l.shape === 'train' : k === 'airship' ? l.shape === 'airship' : l.shape === 'ship' || l.afloat)) || {};
    let room = null; if (k === 'place') { room = new T.Group(); const f = await new Promise((ok, no) => new T.GLTFLoader().load(`models/${FILES[id]}.glb`, ok, undefined, no)); room.add(f.scene); if (args.includes('inside')) scene.children.forEach((l) => { l.castShadow = false; }); room.userData.vehicle = { worn: true }; if (id === 'cathedral') {   // the marks docs/js/cathedral.js makes, at rest
          let O = null; JSON.stringify(S.buildingModel, (n, v) => { if (v && v.organists) O = v; return v; });
          const mark = (n, at) => { const o = new T.Object3D(); o.name = n; o.position.set(...at); f.scene.add(o); };
          for (const o of O.organists) { mark(`keys_${o.organ}_r`, [o.keys[0] + (o.faceDeg ? 0.16 : -0.16), o.keys[1], o.keys[2]]); mark(`keys_${o.organ}_l`, [o.keys[0] - (o.faceDeg ? 0.16 : -0.16), o.keys[1], o.keys[2]]); }
          O.pumper.lever.forEach((at, i) => mark(`lever_${'lr'[i]}`, at));
        }
        W.Crews.stand(T, f.scene, PL[id], { key: id, model: f.scene }); }
    const g = room || (k === 'boat' ? W.VehicleForm.wearBoat(T, new T.Group(), { lengthM: L, hero: id }, { hold: 'half' }) : W.Traffic.vehicle(T, { ...look, hero: id }, { hold: 'full' })); scene.add(g);
    if (k === 'boat') { const sea = new T.Mesh(new T.PlaneGeometry(200, 200).rotateX(-Math.PI / 2), new T.MeshStandardMaterial({ color: '#4f8791', roughness: 0.55 })); sea.receiveShadow = true; scene.add(sea); }
    const cam = new T.PerspectiveCamera(40, w / h, 0.05, 900), v = g.userData.vehicle; let at = null;
    for (let i = 0; i < 400 && !(v.worn && (room || W.Crews.state().find((d) => d.stood === undefined || d.stood))); i++) await new Promise((r) => setTimeout(r, 20));
    g.updateMatrixWorld(true); const m = room ? room.children[0] : v.kind === 'boat' ? v.hull : v.kind === 'train' ? v.engine : v.ship.children[v.ship.children.length - 1]; at = (x, y, z) => m.localToWorld(new T.Vector3(x, y, z));
    const own = PL[id] || S.personModel.crews.vessels[id] || [], mid = own.reduce((a, q) => a.map((n, i) => n + q.at[i] / own.length), [0, 0, 0]), reach = Math.max(3, ...own.map((q) => Math.hypot(q.at[0] - mid[0], q.at[2] - mid[2])));
    const step = (n) => { for (let i = 0; i < n; i++) W.Crews.step(0.05, cam); }, shot = async (name, e, t, fov, near) => {
      cam.fov = fov; cam.updateProjectionMatrix(); cam.position.copy(at(...e)); cam.lookAt(at(...t)); cam.updateMatrixWorld(true); const N = S.personModel.crews.nearM; S.personModel.crews.nearM = near ? 400 : -1; step(14);
      for (let i = 0; i < 700; i++) { const q = W.Crews.state().slice(-1)[0]; if (!q || (near ? q.near : q.far)) break; await new Promise((r) => setTimeout(r, 20)); step(1); }
      step(20); const q = W.Crews.state().slice(-1)[0]; if (opt('crews', 'on') === 'on' && !(q && (near ? q.near : q.far))) { bad++; console.log('FAIL', id, name, JSON.stringify(q)); }
      R.info.autoReset = true; R.render(scene, cam); console.log(id, name, 'calls', R.info.render.calls, 'triangles', R.info.render.triangles); save(path.join(out, `${id}-${name}.png`)); S.personModel.crews.nearM = N; };
    const D = reach * 2.1 + 3, y = mid[1] + 1;
    /* footing: something to stand on within 9 cm, and nothing of the ship through them. Told, not failed: a wheel is meant to be close */
    if (opt('crews', 'on') === 'on' && args.includes('check')) { const solid = []; m.traverse((o) => { if (o.isMesh && !/-far$|^lid$|crew|cargo-half/.test(o.name) && !(function up(n) { return n && (n.name === 'crew' || up(n.parent)); })(o)) { o.material.side = T.DoubleSide; solid.push(o); } }); const ray = new T.Raycaster(), cast = (a, b) => { const A = at(...a), B2 = at(...b), d = B2.clone().sub(A), n = d.length(); ray.set(A, d.normalize()); ray.far = n; const x = ray.intersectObjects(solid, false)[0]; return x ? x.distance : null; };
      for (const q of own) { const [x, y, z] = q.at, says = [], base = q.seat ? y + q.seat + 0.1 : y; if (!q.seat) { const f = cast([x, y + 0.6, z], [x, y - 2, z]); if (f === null) says.push('nothing under foot'); else if (Math.abs(f - 0.6) > 0.05) says.push(`deck is at ${(y + 0.6 - f).toFixed(2)}, feet at ${y}`); }
        for (const h of q.seat ? [0.15, 0.4, 0.65] : [0.35, 0.9, 1.2, 1.6]) for (let a = 0; a < 8; a++) { const c = Math.cos(a * Math.PI / 4), s = Math.sin(a * Math.PI / 4), d = cast([x, base + h, z], [x + c * 0.24, base + h, z + s * 0.24]); if (d !== null) says.push(`${h}m ${['+x', '+x+z', '+z', '-x+z', '-x', '-x-z', '-z', '+x-z'][a]} ${d.toFixed(2)}`); }
        const up = cast([x, base + 0.3, z], [x, base + (q.seat ? 1.0 : 1.9), z]); if (up !== null) says.push(`overhead ${(up + 0.3).toFixed(2)}`); if (says.length) console.log('  close', id, q.who, says.join('; ')); } }
    if (opt('eye')) { const e = opt('eye').split(',').map(Number); await shot(opt('name', 'eye'), e.slice(0, 3), e.slice(3, 6), e[6] || 40, !args.includes('far')); } else {
      if (views.includes('port')) await shot('port', [D * 0.8, y + D * 0.3, mid[2] + D * 0.5], [0, y - 0.3, mid[2]], 38, true);
      if (views.includes('star')) await shot('star', [-D * 0.8, y + D * 0.34, mid[2] - D * 0.45], [0, y - 0.3, mid[2]], 38, true);
      if (views.includes('top')) await shot('top', [0.01, y + D * 1.2, mid[2]], [0, y, mid[2]], 38, true);
      if (views.includes('low')) await shot('low', [D * 0.8, y + D * 0.3, mid[2] + D * 0.5], [0, y - 0.3, mid[2]], 38, false);
    }
    if (views.includes('each')) for (let i = 0; i < own.length; i++) { const q = own[i], a = ((q.yaw || 0) + (q.at[0] > 0 ? -50 : 50)) * Math.PI / 180, far = q.seat ? 2.2 : 3; await shot(`each${i}`, [q.at[0] + Math.sin(a) * far, q.at[1] + 1.9, q.at[2] + Math.cos(a) * far], [q.at[0], q.at[1] + 0.95, q.at[2]], 42, true); }
    scene.remove(g); for (let i = 0; i < 700; i++) W.Crews.step(0.05, cam);
  }
  if (p.errs.length) { bad++; console.log('errors', p.errs.slice(0, 4)); } console.log(bad ? `${bad} wrong` : 'all right'); process.exit(bad ? 1 : 0);
})();
