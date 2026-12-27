/*
 * The plants we grow ourselves (tools/plants/), worn in place of the ones
 * flora.js builds from cones and lumps.
 *
 * A species that names a `model` (data/flora.json) wears
 * docs/world/models/plants/<model>.glb, off the settings in components.json
 * world.flora.sculpted. The file holds a few variants of one plant, each three
 * times over: NEAR (limbs, bark and leaf cards), MID (the same, thinned) and FAR
 * (a flat picture of itself, turned to face the eye). Which one a plant wears is
 * worked out from where the eye is, again each time it has walked a few metres.
 *
 * Every picture in the file is grey, so a species' own bark and leaf colours,
 * the season and its own small shade tint it, exactly as they tint the built
 * plants; a flowering plant's blossom is a part of its own, in the species'
 * bloom colour, left out when it is not in flower. Nothing here names a species
 * or a model. Being grey, a picture needs one channel, and its cut-out a second:
 * the file keeps the grey in red and the cut-out in green, and the graphics card
 * is given those two alone (bark, the one), which is half the memory of the
 * usual four for the very same picture. A card that knows only WebGL 1 is given
 * all four.
 *
 * A model comes in two files: `<model>.glb`, and `<model>-s.glb`, its first
 * variant alone with pictures half the size. `choose` says which of the two each
 * model at a place is worn from, so that all the pictures of all its plants stay
 * inside what the detail level allows (sculpted.pictures): a phone's level wears
 * the small ones, and anywhere else a plant there is little of does when room
 * runs short. What the last place wore and this one does not is let go.
 *
 * `?plants=built` shows the built ones instead. A model marked `waiting` is
 * still to be approved: only `?plants=new` shows it. One marked `next` is live
 * with a new version waiting (`<model>-next.glb`), which `?plants=new` shows.
 */
(function (global) {
  'use strict';
  const D = () => global.GameData;
  const SPEC = () => D().raw.components.world.flora.sculpted || {};
  const LEVELS = ['near', 'mid', 'far'];

  const asked = (() => { try { return new URLSearchParams(global.location ? global.location.search : '').get('plants'); } catch (e) { return null; } })();
  const on = () => (asked === 'new' ? true : asked === 'built' || asked === 'old' ? false : !!SPEC().live);
  /** The model a species wears, or null when it is built in the page as before. */
  const modelOf = (sp) => {
    const m = sp.model && (SPEC().models || {})[sp.model];
    return m && on() && (!m.waiting || asked === 'new') && global.THREE && global.THREE.GLTFLoader ? sp.model : null;
  };

  /** The file a model is read from: its next version, where one waits and was asked for, and the small one where that was chosen. */
  const fileOf = (id) => (asked === 'new' && ((SPEC().models || {})[id] || {}).next ? `${id}-next` : id) + (here.get(id) ? '-s' : '');

  /* ---------------------------------------------------------------- which file, and how much memory */

  const here = new Map(); // the models worn at this place -> is it the small file
  let place = null;
  const weight = (id, small) => (((SPEC().models || {})[id] || {}).mb || [0, 0])[small ? 1 : 0];
  /** Come to a place (or a detail level): the room is counted from nothing again. */
  function arrive(key) { if (key !== place) { place = key; here.clear(); } }
  /**
   * Choose a file for each of `models` ({ id: how many plants wear it }) not chosen here yet. The most
   * numerous come first; one is worn whole while there is room for it and for the small file of every
   * model after it. Returns the megabytes of pictures the whole place now wears.
   */
  function choose(models, level) {
    const P = (SPEC().pictures || {})[level] || {}, room = P.limitMB || Infinity, sown = P.cropsMB || 0; // the crops of the fields have a corner of the room kept for them (`till`)
    const fresh = Object.keys(models).filter((id) => !here.has(id)).sort((a, b) => models[b] - models[a] || (a < b ? -1 : 1));
    let worn = 0, rest = 0; for (const [id, small] of here) if (!isCrop(id)) worn += weight(id, small);
    for (const id of fresh) rest += weight(id, true);
    for (const id of fresh) {
      rest -= weight(id, true);
      const small = !!P.small || worn + weight(id, false) + rest > room - sown;
      here.set(id, small); worn += weight(id, small);
    }
    return worn;
  }
  const isCrop = (id) => !!((SPEC().models || {})[id] || {}).crop;
  /** Choose the file a crop of the field is worn from: whole where the room kept for crops takes every crop whole. */
  function till(id) {
    if (here.has(id)) return;
    const P = (SPEC().pictures || {})[(air && air.level) || 'normal'] || {}, all = Object.keys(SPEC().models || {}).filter(isCrop);
    here.set(id, !!P.small || all.reduce((m, c) => m + weight(c, false), 0) > (P.cropsMB || 0) + 0.01);
  }
  let air = null; // the world's wind and detail level, for what is stood up outside a wood
  const breathe = (uniforms, level) => { air = { uniforms, level }; };
  /** Let go of every file this place does not wear: its pictures, shapes and paints leave the graphics card. */
  function settle() {
    const keep = new Set([...here.keys()].map(fileOf));
    for (const [file, f] of files) {
      if (keep.has(file) || !f.ready) continue;
      files.delete(file);
      for (const v of f.ready) for (const lv of Object.values(v)) for (const { geo, map } of Object.values(lv)) {
        geo.dispose(); map.dispose();
        for (const set of paints) for (const [key, m] of set) if (m.map === map) { if (m.userData.shade) m.userData.shade.dispose(); m.dispose(); set.delete(key); }
      }
    }
  }

  /* ---------------------------------------------------------------- the files */

  const files = new Map(); // file -> { ready, parts, failed, waiting }
  let two = false; // does the graphics card take pictures of one and two channels (WebGL 2)?
  const card = (isWebGL2) => { two = !!isWebGL2; };
  /** Ask for only the channels a picture has. The grey is turned into light in the shader (`paint`), as such pictures cannot be marked sRGB. */
  function thin(THREE, map, bark) {
    map.encoding = THREE.LinearEncoding; map.anisotropy = 4;
    if (two) { map.format = bark ? THREE.RedFormat : THREE.RGFormat; map.needsUpdate = true; }
    return map;
  }
  const PICTURE = (cut) => `vec4 fPic = texture2D(map, vUv);
  fPic = vec4(vec3(mix(pow(fPic.r * 0.9478672986 + 0.0521327014, 2.4), fPic.r * 0.0773993808, step(fPic.r, 0.04045))), ${cut ? 'fPic.g' : '1.0'});
  diffuseColor *= fPic;`;
  /** Fetch a model once. `then` is called when it can be stood up, at once if it already can. */
  function load(THREE, id, then) {
    const file = fileOf(id); let f = files.get(file);
    if (!f) {
      f = { ready: null, waiting: [] }; files.set(file, f);
      new THREE.GLTFLoader().load(`${SPEC().base || 'models/plants/'}${file}.glb`, (gltf) => {
        const variants = [];
        gltf.scene.traverse((o) => {
          const m = o.isMesh && /^(\d+)(near|mid|far)([a-z]+)$/.exec(o.name.replace(/[^a-z0-9]/g, ''));
          if (!m) return;
          const v = (variants[+m[1]] = variants[+m[1]] || {});
          (v[m[2]] = v[m[2]] || {})[m[3]] = { geo: o.geometry, map: thin(THREE, o.material.map, /^wood/.test(o.material.name)) };
        });
        f.ready = variants.filter(Boolean);
        f.waiting.splice(0).forEach((w) => w(f));
      }, undefined, () => { f.failed = true; f.waiting.length = 0; });
    }
    if (f.ready) then(f); else if (!f.failed) f.waiting.push(then);
    return f;
  }
  const isReady = (id) => { const f = files.get(fileOf(id)); return !!(f && f.ready); };

  /* ---------------------------------------------------------------- the paint */

  const materials = new WeakMap(), paints = []; // uniforms -> { key: material }
  /**
   * One material a part. Leaves are lit as the mass they belong to (their
   * normals point out of the crown), so neither side of a card is darkened for
   * facing away; a cut-out is kept as thick far off as near, where the smaller
   * copies of its picture would thin it away; a far picture is turned to the eye.
   */
  function paint(THREE, uniforms, part, level, map, id) {
    let set = materials.get(uniforms); if (!set) { materials.set(uniforms, (set = new Map())); paints.push(set); }
    const leafy = part === 'leaf' || part === 'bloom', bloom = part === 'bloom', cut = part !== 'wood' || level === 'far', key = `${map.uuid}|${part}|${level === 'far'}`;
    if (set.has(key)) return set.get(key);
    const S = SPEC(), gain = (S.gain || 1.4) * (bloom ? (S.models[id] || {}).bloomLight || S.bloomLight || 1 : leafy ? S.leafLight || 1 : 1);
    const E = S.edgeOn && (!S.edgeOn.waiting || asked === 'new') ? S.edgeOn : null, edge = E && (S.models[id] || {}).edgeOn !== false && cut && level !== 'far' ? E : null;
    const m = new THREE.MeshLambertMaterial({ map, vertexColors: true, side: cut ? THREE.DoubleSide : THREE.FrontSide, alphaTest: cut ? 0.42 : 0 });
    m.color.setRGB(gain, gain, gain);
    m.extensions = { derivatives: true };
    if (level === 'far' && part === 'wood') { m.polygonOffset = true; m.polygonOffsetFactor = 1; m.polygonOffsetUnits = 1; } // the leaf's flat picture stands in front of the wood's
    if (bloom) { m.polygonOffset = true; m.polygonOffsetFactor = -1; m.polygonOffsetUnits = -1; } // the blossom is drawn on its spray's own card
    m.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, uniforms);
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', `#include <common>
varying float vFNear; varying float vFReach;
uniform float uFTime; uniform vec2 uFWind; uniform float uFAmount; uniform float uFSpeed;
${level === 'far' ? `mat3 fFace() {
  vec3 eye = -(viewMatrix[3].xyz * mat3(viewMatrix));
  vec3 d = (eye - instanceMatrix[3].xyz) * mat3(instanceMatrix);
  vec2 n = normalize(d.xz + vec2(1e-5, 0.0));
  return mat3(n.y, 0.0, -n.x, 0.0, 1.0, 0.0, n.x, 0.0, n.y);
}` : ''}`)
        .replace('#include <beginnormal_vertex>', `#include <beginnormal_vertex>${level === 'far' ? '\nobjectNormal = fFace() * objectNormal;' : ''}`)
        .replace('#include <begin_vertex>', `#include <begin_vertex>${level === 'far' ? '\ntransformed = fFace() * transformed;' : ''}
{
  float fY = clamp(transformed.y, 0.0, 1.2), fPh = instanceMatrix[3].x * 0.37 + instanceMatrix[3].z * 0.23;
  float fSw = (0.6 + 0.4 * sin(uFTime * uFSpeed + fPh)) + 0.25 * sin(uFTime * uFSpeed * 2.7 + fPh * 1.7);
  vec3 fBy = vec3(uFWind.x, 0.0, uFWind.y) * mat3(instanceMatrix) / dot(instanceMatrix[1].xyz, instanceMatrix[1].xyz);
  transformed += fBy * (fY * fY) * length(instanceMatrix[1].xyz) * uFAmount * fSw;
}`)
        .replace('#include <project_vertex>', '#include <project_vertex>\nvFNear = -mvPosition.z; vFReach = ' + (E ? 'min(1.0, length(instanceMatrix[1].xyz) / 8.0)' : '1.0') + ';');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vFNear; varying float vFReach;').replace('#include <map_fragment>', `${PICTURE(cut)}
${cut ? `{
  vec2 fDx = dFdx(vUv) * ${(map.image && map.image.width) || 512}.0, fDy = dFdy(vUv) * ${(map.image && map.image.height) || 512}.0;
  diffuseColor.a *= 1.0 + 0.16 * clamp(0.5 * log2(max(dot(fDx, fDx), dot(fDy, fDy))), 0.0, 5.0);
  diffuseColor.a *= smoothstep(0.5 * vFReach, 1.7 * vFReach, vFNear); // a spray in your face draws back, a small bush's only when you are in it
${edge ? `  vec3 fFlat = normalize(cross(dFdx(vViewPosition), dFdy(vViewPosition)));
  diffuseColor.a *= smoothstep(${edge.gone.toFixed(3)}, ${edge.whole.toFixed(3)}, abs(dot(fFlat, normalize(vViewPosition)))); // one seen along its edge would be a streak` : ''}
}` : ''}`);
      /* sun through the leaves: the side turned from the sun is not dark, it glows a little */
      if (leafy) sh.fragmentShader = sh.fragmentShader.replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
#if NUM_DIR_LIGHTS > 0
  reflectedLight.directDiffuse += directionalLights[0].color * BRDF_Lambert(diffuseColor.rgb * vec3(1.06, 1.05, 0.72)) * ${(S.through || 0).toFixed(3)} * (1.0 - saturate(dot(geometry.normal, directionalLights[0].direction)));
#endif`);
      if (cut) sh.fragmentShader = sh.fragmentShader.replace('#include <normal_fragment_begin>', 'float faceDirection = 1.0; vec3 normal = normalize(vNormal); vec3 geometryNormal = normal;');
    };
    m.customProgramCacheKey = () => `flora-form|${cut}|${leafy}|${!!E}|${!!edge}|${level === 'far'}|${map.image && map.image.width}`;
    /* its shadow is cut to the same shape */
    if (cut && level === 'near') {
      const d = m.userData.shade = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map, alphaTest: 0.42 });
      d.onBeforeCompile = (sh) => { sh.fragmentShader = sh.fragmentShader.replace('#include <map_fragment>', 'diffuseColor.a *= texture2D(map, vUv).g;'); };
      d.customProgramCacheKey = () => 'flora-form-shade';
    }
    set.set(key, m);
    return m;
  }

  /* ---------------------------------------------------------------- standing them up */

  const linear = (THREE, c) => new THREE.Color().setRGB(c[0], c[1], c[2]).convertSRGBToLinear();
  /** What a plant shows: `bare`, `leaf`, or `bloom` over its leaf where it is in flower and its model has blossom. */
  const dressOf = (p, parts) => (p.bare ? 'bare' : p.bloom && parts.bloom ? 'bloom' : 'leaf');
  /**
   * A strip where nothing tall is drawn, so the view from beside a train or a sled is not swept through by a tree
   * (docs/js/world.js openView): { x, halfM, tallM, crown } along the way, or null for the whole wood again.
   */
  let strip = null, strips = 0;
  function glade(g) { if (JSON.stringify(g || null) === JSON.stringify(strip)) return false; strip = g || null; strips++; return true; }
  /** Is a plant `h` high at `x` in that strip? A crown reaches `crown` of its height out from the trunk. */
  const inGlade = (x, h) => !!strip && h >= strip.tallM && Math.abs(x - strip.x) < strip.halfM + h * strip.crown;

  /**
   * Stand up a list of { item, leaf, wood, bloom, scale, bare } that all wear model `id`,
   * whose file `f` is here. Returns a group that sorts its own plants into near, mid
   * and far as the eye moves; `userData.tally()` counts what it draws.
   */
  function stand(THREE, id, f, list, uniforms, level, hash) {
    const S = SPEC(), far = (S.lod || {})[level] || S.lod.normal, variants = f.ready, group = new THREE.Group();
    const q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), m4 = new THREE.Matrix4(), size = new THREE.Vector3();
    const count = Math.min(variants.length, far.variants || variants.length);
    /* a tall tree keeps its shape further off than a bush: it is that much bigger in the eye */
    const T = S.lod.tall || {}, reach = (h) => (T.asM ? Math.max(T.least, Math.min(T.most, Math.sqrt(h / T.asM))) : 1);
    const stands = variants.slice(0, count).map(() => []);
    for (const p of list) {
      const it = p.item, h = it.h * p.scale, wide = 0.92 + 0.16 * hash(it.x, it.z, 21);
      q.setFromAxisAngle(up, it.turn || 0);
      m4.compose(new THREE.Vector3(it.x, it.y, it.z), q, size.set(h * wide, h, h * wide));
      stands[Math.min(count - 1, Math.floor(hash(it.x, it.z, 9) * count))].push({ x: it.x, y: it.y, z: it.z, h, m: m4.toArray(), leaf: linear(THREE, p.leaf).toArray(), wood: linear(THREE, p.wood).toArray(), bloom: p.bloom ? linear(THREE, p.bloom).toArray() : null, bare: !!p.bare, level: -1, reach: reach(it.h) });
    }
    const sets = [];
    stands.forEach((plants, v) => {
      if (!plants.length) return;
      for (const lv of LEVELS) {
        const parts = variants[v][lv]; if (!parts) continue;
        /* the leafy, the flowering and the bare of one variant are sets of their own: a bare tree has no leaves and shows its twigs */
        for (const dress of ['leaf', 'bloom', 'bare']) {
          const mine = plants.filter((p) => dressOf(p, parts) === dress), n = mine.length; if (!n) continue;
          const at = new THREE.InstancedBufferAttribute(new Float32Array(n * 16), 16), tint = {};
          const meshes = Object.entries(parts).filter(([part]) => (part === 'leaf' ? dress !== 'bare' : part === 'bloom' ? dress === 'bloom' : part === 'twig' ? dress === 'bare' : true)).map(([part, { geo, map }]) => {
            const mesh = new THREE.InstancedMesh(geo, paint(THREE, uniforms, part, lv, map, id), 0), ink = part === 'leaf' || part === 'bloom' ? part : 'wood';
            mesh.instanceMatrix = at; if (mesh.material.userData.shade) mesh.customDepthMaterial = mesh.material.userData.shade;
            mesh.instanceColor = tint[ink] = tint[ink] || new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3);
            mesh.frustumCulled = false; mesh.count = 0;
            mesh.castShadow = lv === 'near' && part !== 'bloom' && S.shadows !== false; mesh.receiveShadow = lv === 'near' && part === 'wood';
            if (part === 'bloom') mesh.renderOrder = 1;
            mesh.name = `${id}.${v}.${lv}.${part}`;
            group.add(mesh); return mesh;
          });
          sets.push({ plants: mine, lv: LEVELS.indexOf(lv), at, tint, meshes });
        }
      }
    });
    let eye = null, sorted = null, cleared = 0;
    /* a plant on the line between two levels stays as it is until the eye is well past the line */
    const want = (d, was) => { const s = 0.08; const n = far.nearM * (was === 0 ? 1 + s : 1 - s), m = far.midM * (was >= 0 && was <= 1 ? 1 + s : 1 - s); return d < n ? 0 : d < m ? 1 : 2; };
    function sort(ex, ez) {
      for (const plants of stands) for (const p of plants) p.level = want(Math.hypot(p.x - ex, p.z - ez) / p.reach, p.level);
      for (const s of sets) {
        let n = 0;
        for (const p of s.plants) {
          if (p.level !== s.lv || inGlade(p.x, p.h)) continue;
          s.at.array.set(p.m, n * 16);
          for (const ink of Object.keys(s.tint)) s.tint[ink].array.set(p[ink], n * 3);
          n++;
        }
        s.at.needsUpdate = true; for (const ink of Object.keys(s.tint)) s.tint[ink].needsUpdate = true;
        for (const m of s.meshes) { m.count = n; m.visible = n > 0; }
      }
      sorted = [ex, ez]; cleared = strips;
    }
    sort(0, 0);
    /* the eye is read as the wood is drawn, and the plants sorted before the next picture, so a picture never shows half a sort */
    const probe = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial());
    probe.geometry.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, 0], 3)); probe.geometry.setDrawRange(0, 0);
    probe.frustumCulled = false; probe.name = 'the eye';
    probe.onBeforeRender = (r, s, camera) => { const e = camera.matrixWorld.elements; eye = [e[12], e[14]]; };
    const moved = group.updateMatrixWorld;
    group.updateMatrixWorld = function (force) { if (cleared !== strips) sort(...(eye || sorted)); else if (eye && Math.hypot(eye[0] - sorted[0], eye[1] - sorted[1]) > (S.resortM || 3)) sort(eye[0], eye[1]); moved.call(this, force); };
    group.add(probe);
    group.userData.sculpted = id; group.userData.at = list.map((p) => [p.item.x, p.item.z]);
    group.userData.tally = () => group.children.filter((m) => m.isInstancedMesh && m.count).map((m) => ({ name: m.name, plants: m.count, triangles: (m.geometry.index ? m.geometry.index.count : m.geometry.attributes.position.count) / 3 }));
    return group;
  }

  /**
   * A crop in its bed (docs/js/townlife.js field): `plants` is a list of { stage, x, y, z, h, turn, leaf, bloom },
   * stood in the bed's own frame, so a bed may be turned any way. A crop's file has a node a stage where a wild
   * plant's has one a variant, and no flat picture: past `lod.cropM` a bed is drawn with its plainer cards.
   */
  function sow(THREE, id, f, plants) {
    const lod = new THREE.LOD(), low = air && air.level === 'low', q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), m4 = new THREE.Matrix4(), size = new THREE.Vector3(), at = new THREE.Vector3();
    const uniforms = (air && air.uniforms) || (still = still || { uFTime: { value: 0 }, uFWind: { value: new THREE.Vector2(0, 1) }, uFAmount: { value: 0 }, uFSpeed: { value: 1 } });
    for (const lv of low ? ['mid'] : ['near', 'mid']) {
      const g = new THREE.Group();
      for (const stage of new Set(plants.map((p) => p.stage))) for (const part of ['leaf', 'bloom']) {
        const shape = ((f.ready[stage] || {})[lv] || {})[part], mine = plants.filter((p) => p.stage === stage && p[part]); if (!shape || !mine.length) continue;
        const mesh = new THREE.InstancedMesh(shape.geo, paint(THREE, uniforms, part, lv, shape.map, id), mine.length);
        mine.forEach((p, n) => { q.setFromAxisAngle(up, p.turn || 0); mesh.setMatrixAt(n, m4.compose(at.set(p.x, p.y, p.z), q, size.set(p.h, p.h, p.h))); mesh.setColorAt(n, linear(THREE, p[part])); });
        mesh.frustumCulled = false; if (part === 'bloom') mesh.renderOrder = 1; else if (lv === 'near' && SPEC().shadows !== false) { mesh.castShadow = true; mesh.customDepthMaterial = mesh.material.userData.shade; }
        mesh.name = `${id}.${stage}.${lv}.${part}`; g.add(mesh);
      }
      lod.addLevel(g, lv === 'near' || low ? 0 : (SPEC().lod || {}).cropM || 26);
    }
    lod.userData.sculpted = id;
    return lod;
  }
  let still = null;

  /** What the pictures of the plants on view may take, what they are counted at, and what is really held. */
  const memory = () => { const seen = new Set(); let held = 0; for (const f of files.values()) for (const v of f.ready || []) for (const lv of Object.values(v)) for (const { map } of Object.values(lv)) if (!seen.has(map)) { seen.add(map); held += (map.image.width * map.image.height * 4 * (two ? (map.format === global.THREE.RedFormat ? 1 : 2) : 4)) / 3 / 1048576; } return { worn: Object.fromEntries(here), counted: choose({}, ''), held }; };

  global.FloraForm = { on, card, modelOf, arrive, choose, settle, memory, load, isReady, stand, glade, inGlade, till, breathe, sow, wears: (id) => modelOf({ model: id }) };
})(typeof window !== 'undefined' ? window : globalThis);
