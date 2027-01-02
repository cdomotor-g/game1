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
 *
 * THE GROUND IS THE REAL EARTH. A place with real samples (docs/world/ground/,
 * built by tools/build-ground.mjs) stands on its own hills, painted from what
 * the satellite saw there by docs/js/ground.js and turned so the road leaves
 * towards the real place at its other end. A place without them stands on the
 * flat coloured hexes it always had. Either way the hex grid is an overlay.
 *
 * You can LOOK ROUND another place - visit(place) - without the rules moving:
 * it is a view, like walking out into the hex beside yours. A place nobody
 * claims shows its free town (Table.freeTown); its stall is where your trader
 * trades when your trader is there.
 *
 * YOU CAN GO INSIDE. Walk through a building's door and the view goes in: the
 * room is that building's own body made hollow, furnished from what it holds
 * (BuildingForm.interior, kit buildingModel.interior). Walk back out through
 * the door to leave. The inside is a view like any other - the rules do not
 * know you went in, and the building is used from inside as from outside.
 *
 * THINGS GROW. The land round a place grows the real plants of that part of
 * the Earth (data/flora.json, drawn by docs/js/flora.js): its trees on the
 * forest the satellite saw, its scrub, its reeds and its weeds. A town's own
 * wood stands just past its plot, one grove for every tree token the rules
 * count - grown, a sapling coming up, or stumps - and walking up to a grove
 * fells that very tree. Its weeds stand on its plot, one patch for every weed.
 * Every plant leans and sways with the weather's wind.
 *
 * THE TOWN IS SEEN WORKING (docs/js/townlife.js). Your workers are people, one
 * for every worker at home, built like the animals from a body plan; when the
 * table spends hours they walk to where the job is done and do it, with their
 * hours over their heads. The stock stands in piles that grow and shrink, a
 * site rises in stages inside its scaffolding, a sown crop comes up, a move
 * leaves a small mark where it was made, and the dice the table rolled tumble
 * in a tray at the foot of the view, morning and night. The page tells the
 * world which move it made (handle.did) so the right worker goes to the right
 * place; the world never makes one.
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
   * How a thing looks. `thing` = { kind: 'building' | 'site' | 'crop' | 'stall' | 'figure' | 'signpost', id, label }.
   * A building, a site and the stall are their building tile's plate; a crop is
   * its crop tile's; a figure (your hero, your trader, a computer player) is a
   * person of their people, a hero dressed as their card draws them
   * (characters.json figure), and a cut-out of their character's plate
   * (`plateId`) only on a page without docs/js/townlife.js; the signpost is a
   * board with words on it.
   * The screen reads the small JPEG copy, never the PNG.
   */
  function look(thing) {
    /* a person - your worker, your trader, a player - is a model of their people (docs/js/townlife.js), like the animals */
    if ((thing.kind === 'figure' || thing.kind === 'worker') && global.TownLife && thing.people) {
      return { as: 'person', people: thing.people, role: thing.role || (thing.kind === 'figure' ? 'leader' : 'worker'), dress: thing.dress || null, label: thing.label, small: true };
    }
    /* a sown crop is a bed of plants grown to the share of its rounds gone */
    if (thing.kind === 'crop' && global.TownLife && thing.crop) return { as: 'field', crop: thing.crop, label: thing.label };
    if (thing.kind === 'figure' || thing.kind === 'signpost') {
      const plate = thing.plateId ? art()[thing.plateId] || null : null;
      const shape = thing.kind === 'figure' ? W().figure : { height: 1.6, aspect: 3 };
      return { as: 'cutout', plate, src: plate ? `../book/art/${thing.plateId}-s.jpg` : null, height: shape.height, aspect: shape.aspect, label: thing.label, faint: false, small: true };
    }
    const bid = thing.kind === 'stall' ? 'market' : thing.id;
    const b = (thing.kind === 'building' || thing.kind === 'site' || thing.kind === 'stall') && global.BuildingForm && D.byId.building.get(bid);
    if (b && b.model && thing.raid && global.FolkScene) return { as: 'model', id: bid, label: thing.label, faint: false, progress: null, damaged: { smoke: !!thing.smoke } };
    if (b && b.model) return { as: 'model', id: bid, label: thing.label, faint: thing.kind === 'site', progress: thing.kind === 'site' && thing.need ? Math.max(0, Math.min(1, thing.points / thing.need)) : null };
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

  /** A plate stood up on its card base, facing `face` (the middle of its hex, unless told). */
  function cutout(view, at, data, toward) {
    const g = new THREE.Group();
    const w = view.height * view.aspect, h = view.height;
    const map = view.src ? plateTexture(view) : labelTexture(view.label, true);
    const face = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshLambertMaterial({ map, side: THREE.DoubleSide, transparent: view.faint, opacity: view.faint ? 0.45 : 1 }));
    face.position.y = W().cutout.stand + h / 2;
    face.userData = data;
    const base = new THREE.Mesh(new THREE.BoxGeometry(w * 0.6, W().cutout.stand, 0.6), new THREE.MeshLambertMaterial({ color: W().sky.night }));
    base.position.y = W().cutout.stand / 2;
    const tag = new THREE.Mesh(new THREE.PlaneGeometry(view.small ? Math.max(w, 3.2) : Math.min(w, 6), view.small ? 0.5 : 0.75), new THREE.MeshBasicMaterial({ map: labelTexture(view.label, true), side: THREE.DoubleSide }));
    tag.position.y = W().cutout.stand + h + (view.small ? 0.4 : 0.6);
    tag.userData = data;
    g.add(face, base, tag);
    g.position.set(at.x, at.y || 0, at.z);
    const f = toward || { x: 0, z: 0 };
    g.lookAt(f.x, at.y || 0, f.z);
    return { group: g, pick: [face, tag] };
  }

  /**
   * Stand a thing on the stage as look() says it looks: a cut-out, or - when
   * look() says `model` - its building model (docs/js/buildingform.js).
   */
  function stand(view, at, data, toward) {
    if (view.as === 'model') return model(view, at, data, toward);
    if (view.as === 'person') return personAt(view, at, data, toward);
    if (view.as === 'field') return fieldAt(view, at, data, toward);
    return cutout(view, at, data, toward);
  }
  /** A person stood on the ground, facing `toward`, their name over them. */
  function personAt(view, at, data, toward) {
    const pick = [];
    const g = new THREE.Group(), body = global.TownLife.person(THREE, { people: view.people, role: view.role, dress: view.dress, seed: (data && data.seat) || 0, onHero: (root) => root.traverse((o) => { if (o.isMesh) { o.userData = data; pick.push(o); } }) });
    body.traverse((o) => { if (o.isMesh) o.userData = data; });
    g.add(body);
    const tag = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 0.5), new THREE.MeshBasicMaterial({ map: labelTexture(view.label, true), side: THREE.DoubleSide }));
    tag.position.y = body.userData.person.H + 0.65; tag.userData = Object.assign({}, data, { faceCamera: true });
    g.add(tag);
    g.userData.body = body;
    g.position.set(at.x, at.y || 0, at.z);
    const f = toward || { x: 0, z: 0 };
    g.lookAt(f.x, at.y || 0, f.z);
    body.traverse((o) => { if (o.isMesh) pick.push(o); }); pick.push(tag);
    return { group: g, pick };
  }
  /** A sown crop's bed, and its name on a card beside it. */
  function fieldAt(view, at, data, toward) {
    const g = new THREE.Group(), bed = global.TownLife.field(THREE, view.crop);
    bed.traverse((o) => { if (o.isMesh) o.userData = data; });
    g.add(bed);
    const tag = new THREE.Mesh(new THREE.PlaneGeometry(4, 0.6), new THREE.MeshBasicMaterial({ map: labelTexture(view.label, true), side: THREE.DoubleSide }));
    tag.position.y = Math.max(1.9, (bed.userData.topM || 0) + 0.7); tag.userData = Object.assign({}, data, { faceCamera: true });
    g.add(tag);
    g.position.set(at.x, at.y || 0, at.z);
    const f = toward || { x: 0, z: 0 };
    g.lookAt(f.x, at.y || 0, f.z);
    const pick = []; bed.traverse((o) => { if (o.isMesh) pick.push(o); }); pick.push(tag);
    return { group: g, pick };
  }
  /* ------------------------------------------------------------ models */

  const kitOf = () => D.raw.components.buildingModel;

  /* ------------------------------------------------------------ surfaces */

  /*
   * The texture on a material (docs/js/surfaces.js): brick, stone, boards,
   * plaster, thatch, tiles, slates. Drawn in the page - nothing is downloaded -
   * one material at a time between frames, so the world comes up at once in its
   * flat washes and the surfaces arrive over the next second. How much is drawn
   * is the DETAIL level (buildingModel.detail): texels across, relief, screen
   * pixels. Far off a surface is its own mipmap, which averages to its wash, so
   * the detail fades with distance and costs nothing where it cannot be seen.
   */
  const detailSpec = () => kitOf().detail;
  const DETAIL_KEY = 'game1.world.detail';
  let detailLevel = null;
  const levelNow = () => { const d = detailSpec(); return d.levels[detailLevel] || d.levels[d.auto.startAt]; };
  const surfaceTex = new Map();     // `${mat}|${px}` -> { map, bump }
  const surfaceMats = new Set();    // every shared building material, re-dressed when a texture arrives or the level moves
  const surfaceQueue = [];
  let surfaceTimer = null, surfaceSync = false;
  const surfaceHeard = new Set();   // a mounted world, told when a surface arrives, so its faint copies are re-dressed too
  function surfaceDraw(mat, px) {
    const spec = (kitOf().surfaces || {})[mat];
    const out = global.Surfaces.draw(spec, kitOf().materials[mat], px, { soot: W().sky.night });
    const mk = (data, srgb) => {
      const t = new THREE.DataTexture(data, out.px, out.px, THREE.RGBAFormat);
      t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true;
      if (srgb) t.encoding = THREE.sRGBEncoding;
      t.needsUpdate = true;
      return t;
    };
    surfaceTex.set(`${mat}|${px}`, { map: mk(out.colour, true), bump: mk(out.height, false) });
  }
  /** The textures for a material at the current level, drawing them now if `now`, else queueing them; null until they exist. */
  function surfaceOf(mat, now) {
    const spec = (kitOf().surfaces || {})[mat];
    if (!spec || !global.Surfaces || !detailSpec()) return null;
    const px = levelNow().px, key = `${mat}|${px}`;
    if (surfaceTex.has(key)) return surfaceTex.get(key);
    if (now || surfaceSync || typeof document === 'undefined') { surfaceDraw(mat, px); return surfaceTex.get(key); }
    if (!surfaceQueue.includes(key)) surfaceQueue.push(key);
    if (!surfaceTimer) surfaceTimer = setTimeout(surfaceNext, 0);
    return null;
  }
  function surfaceNext() {
    surfaceTimer = null;
    const key = surfaceQueue.shift();
    if (!key) return;
    const [mat, px] = key.split('|');
    if (Number(px) === levelNow().px && !surfaceTex.has(key)) { surfaceDraw(mat, Number(px)); for (const m of surfaceMats) if (m.userData.surface === mat) dress(m); for (const f of surfaceHeard) f(mat); }
    if (surfaceQueue.length) surfaceTimer = setTimeout(surfaceNext, 16);
  }
  /** Lay a material's surface on it at the current level, or its flat wash until the surface is drawn. */
  function dress(m, now) {
    const mat = m.userData.surface, tx = surfaceOf(mat, now), L = levelNow(), tint = m.userData.tint || 1;
    if (tx) {
      tx.map.anisotropy = tx.bump.anisotropy = L.anisotropy;
      m.map = tx.map; m.color.setRGB(tint, tint, tint);
      m.bumpMap = L.relief ? tx.bump : null; m.bumpScale = detailSpec().reliefScale;
    } else {
      m.map = null; m.bumpMap = null; m.color.set(kitOf().materials[mat] || '#888888');
    }
    m.needsUpdate = true;
  }
  /**
   * A building's material: its surface, a touch lighter or darker for this
   * building (the same every time), so a town of brick is not one brick.
   */
  function surfaceMaterial(mat, id, side) {
    const m = new THREE.MeshPhongMaterial({ color: kitOf().materials[mat] || '#888888', specular: 0x0b0a08, shininess: 6, side: side || THREE.FrontSide });
    m.userData.surface = mat;
    m.userData.tint = global.Surfaces ? 0.94 + 0.12 * global.Surfaces.offsetOf(`${id}:${mat}`) : 1;
    surfaceMats.add(m);
    dress(m);
    return weathered(m);
  }
  /* the weather on the ground and the roofs (docs/js/sky.js weatherize): one uniform the sky writes, shared by every material out of doors */
  const wxGround = { value: null };
  function weathered(m) {
    if (!global.Sky || !global.THREE) return m;
    if (!wxGround.value) wxGround.value = new THREE.Vector4();
    return global.Sky.weatherize(THREE, m, wxGround, W().weather);
  }
  /** Texture coordinates at the surface's true size, slid by the building so no two are laid from the same brick. */
  function surfaceUvs(geo, list, mat, id) {
    const spec = (kitOf().surfaces || {})[mat];
    if (!spec || !global.Surfaces) return;
    geo.setAttribute('uv', new THREE.Float32BufferAttribute(global.Surfaces.uvs(list, spec.tileM, global.Surfaces.offsetOf(id)), 2));
  }
  /*
   * THE GROUND'S SURFACES. Every cover's close-up (data/ground.json
   * covers[].surface) drawn at the detail level's size into one array texture,
   * a layer a cover, stored as each texel's change from the cover's own wash
   * (half a byte is no change), so laid over the painting it adds grass and
   * stones without moving the painting's colour. The road's track is drawn the
   * same way, in its own wash and with its frayed edge. Made once a size.
   */
  const groundTex = new Map();
  function groundSurfaces(px) {
    const key = `ground|${px}`;
    if (groundTex.has(key)) return groundTex.get(key);
    const spec = D.raw.ground, terrains = D.raw.terrain.terrains, wash = global.Ground.washes(spec, terrains), K = spec.covers.length;
    const data = new Uint8Array(px * px * 4 * K).fill(128);
    const lin = (c) => { c /= 255; return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
    spec.covers.forEach((cv, k) => {
      if (!cv.surface) return;
      const hex = '#' + wash[k].map((v) => Math.round(v).toString(16).padStart(2, '0')).join('');
      const out = global.Surfaces.draw(cv.surface, hex, px, { soot: W().sky.night, seed: k * 13, hatch: false });
      const base = wash[k].map(lin), o = k * px * px * 4;
      for (let i = 0; i < px * px; i++) for (let c = 0; c < 3; c++) data[o + i * 4 + c] = Math.max(0, Math.min(255, Math.round((lin(out.colour[i * 4 + c]) / Math.max(0.002, base[c])) * 127.5)));
    });
    const t = new THREE.DataArrayTexture(data, px, px, K);
    t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType;
    t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true;
    t.anisotropy = levelNow().anisotropy; t.needsUpdate = true;
    groundTex.set(key, t);
    return t;
  }
  /** The road's track, in its own wash, frayed at the edges: one repeat is the strip's width along it. */
  function roadSurface(surface, colour, wide, soft) {
    const px = levelNow().px, key = `road|${px}|${colour}|${wide}|${soft || 0}`;
    if (groundTex.has(key)) return groundTex.get(key);
    const out = global.Surfaces.draw({ ...surface, tileM: wide }, colour, px, { soot: W().sky.night, hatch: false });
    /* `soft` draws every fleck that share of the way back to the wash, for country with no painting under it to do it */
    if (soft) { const c = [1, 3, 5].map((i) => parseInt(colour.slice(i, i + 2), 16)); for (let i = 0; i < out.colour.length; i++) if (i % 4 < 3) out.colour[i] += (c[i % 4] - out.colour[i]) * soft; }
    const t = new THREE.DataTexture(out.colour, px, px, THREE.RGBAFormat);
    t.encoding = THREE.sRGBEncoding; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true;
    t.anisotropy = levelNow().anisotropy; t.needsUpdate = true;
    groundTex.set(key, t);
    return t;
  }

  /**
   * Move to a detail level: drop the textures of the old one (their memory goes
   * back to the card) and re-dress every material, drawing the new ones between
   * frames. `now` draws them at once - the proof sheet, which photographs at once.
   */
  function setDetailLevel(level, now) {
    const d = detailSpec();
    if (!d || !d.levels[level] || level === detailLevel) return;
    detailLevel = level;
    if (now) surfaceSync = true;
    for (const [key, tx] of surfaceTex) if (Number(key.split('|')[1]) !== d.levels[level].px) { tx.map.dispose(); tx.bump.dispose(); surfaceTex.delete(key); }
    surfaceQueue.length = 0;
    for (const m of surfaceMats) dress(m, now);
    /* the animals' and people's fur, cloth and skin follow the same level (docs/js/bodyform.js) */
    if (global.BodyForm) global.BodyForm.setLevel(level, d.levels[level]);
  }
  /** The reader's pick, kept in their browser: 'auto', or a level by name. */
  function detailPick() { try { const v = global.localStorage && global.localStorage.getItem(DETAIL_KEY); return v && (v === 'auto' || detailSpec().levels[v]) ? v : 'auto'; } catch (e) { return 'auto'; } }
  const WEATHER_KEY = 'game1.world.weather';
  /** The reader's weather: 'auto' follows the place's climate, or hold it clear, cloudy or rainy. */
  function weatherPick() { try { const v = global.localStorage && global.localStorage.getItem(WEATHER_KEY); return v && (v === 'auto' || W().weather.modes[v]) ? v : 'auto'; } catch (e) { return 'auto'; } }
  function keepWeatherPick(v) { try { global.localStorage.setItem(WEATHER_KEY, v); } catch (e) { /* private window */ } }
  const WEATHER_SOUND_KEY = 'game1.world.weatherSound';
  function weatherSoundPick() { try { return (global.localStorage && global.localStorage.getItem(WEATHER_SOUND_KEY)) !== 'off'; } catch (e) { return true; } }
  function keepWeatherSoundPick(v) { try { global.localStorage.setItem(WEATHER_SOUND_KEY, v ? 'on' : 'off'); } catch (e) { /* private window */ } }
  function keepDetailPick(v) { try { global.localStorage.setItem(DETAIL_KEY, v); } catch (e) { /* private window: the pick lasts as long as the tab */ } }

  const models = new Map();
  /**
   * A building's model as a three.js group: one mesh a material, flat-shaded
   * (it is a low-poly model and should look it), and the pen line in soot on
   * every edge sharper than buildingModel.ink.edgeAngle. Made once a building.
   */
  function modelOf(id) {
    if (models.has(id)) return models.get(id);
    const kit = kitOf(), solids = global.BuildingForm.form(D.byId.building.get(id), kit);
    const byMat = new Map();
    let top = 0, lo = [Infinity, Infinity], hi = [-Infinity, -Infinity];
    for (const s of solids) {
      const list = byMat.get(s.mat) || []; byMat.set(s.mat, list);
      for (const t of s.hull.tris) for (const i of t) { const v = s.hull.verts[i]; list.push(v[0], v[1], v[2]); top = Math.max(top, v[1]); lo = [Math.min(lo[0], v[0]), Math.min(lo[1], v[2])]; hi = [Math.max(hi[0], v[0]), Math.max(hi[1], v[2])]; }
    }
    const g = new THREE.Group(), ink = new THREE.LineBasicMaterial({ color: W().sky.night, transparent: true, opacity: kit.ink.opacity });
    for (const [mat, list] of byMat) {
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.Float32BufferAttribute(list, 3));
      geo.computeVertexNormals();
      surfaceUvs(geo, list, mat, id);
      const mesh = new THREE.Mesh(geo, surfaceMaterial(mat, id));
      mesh.castShadow = mesh.receiveShadow = true;
      mesh.userData.mat = mat;
      g.add(mesh);
      if (mat !== 'ink') g.add(new THREE.LineSegments(new THREE.EdgesGeometry(geo, kit.ink.edgeAngle), ink));
    }
    const out = { group: g, top, width: Math.max(hi[0] - lo[0], hi[1] - lo[1]), bounds: { x0: lo[0], x1: hi[0], z0: lo[1], z1: hi[1], top } };
    models.set(id, out);
    return out;
  }
  /**
   * A building's inside as a three.js group, in the building's frame (so it is
   * placed exactly as the model is): the hollow room, its furniture and a lamp.
   * Painted inside and out, since you see the walls from within. Null for a
   * building with no room. Made once a building.
   */
  const rooms = new Map();
  function roomOf(id) {
    if (rooms.has(id)) return rooms.get(id);
    const kit = kitOf(), b = D.byId.building.get(id), I = global.BuildingForm && b && b.model ? global.BuildingForm.interior(b, kit) : null;
    if (!I) { rooms.set(id, null); return null; }
    const byMat = new Map();
    for (const s of I.solids) { const list = byMat.get(s.mat) || []; byMat.set(s.mat, list); for (const t of s.hull.tris) for (const i of t) list.push(...s.hull.verts[i]); }
    const g = new THREE.Group(), ink = new THREE.LineBasicMaterial({ color: W().sky.night, transparent: true, opacity: kit.ink.opacity });
    for (const [mat, list] of byMat) {
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.Float32BufferAttribute(list, 3));
      geo.computeVertexNormals();
      const lit = mat === 'light';
      if (!lit) surfaceUvs(geo, list, mat, id);
      const mesh = new THREE.Mesh(geo, lit ? new THREE.MeshBasicMaterial({ color: kit.materials[mat] }) : surfaceMaterial(mat, id, THREE.DoubleSide));
      g.add(mesh);
      g.add(new THREE.LineSegments(new THREE.EdgesGeometry(geo, kit.ink.edgeAngle), ink));
    }
    const L = kit.interior.lamp, r = I.room, c = Math.cos((r.turn * Math.PI) / 180), sn = Math.sin((r.turn * Math.PI) / 180);
    const lamp = new THREE.PointLight(L.colour, L.intensity, L.distanceM);
    lamp.position.set(r.at[0], r.y + r.h * 0.85, r.at[1]);
    g.add(lamp);
    const out = { group: g, I, matrix: new THREE.Matrix4().makeRotationY((r.turn * Math.PI) / 180).setPosition(r.at[0], r.y, r.at[1]), c, sn };
    rooms.set(id, out);
    return out;
  }
  /*
   * A building's SCULPTED model (CLAUDE.md, "A building is a solid"): the file
   * named by its `hero` (data/buildings.json), docs/world/models/buildings/<id>.glb,
   * worn on screen in place of the built one once it has come. How to fit it is
   * components.json buildingModel.heroes. A model made by our own Blender scripts
   * (tools/blender, `ownLook`) keeps its own baked textures and materials; its
   * straw cutout is drawn by alpha test, never blended. ?sculpt=off draws every
   * building built. The built model stays in place, hidden, as what you point at
   * and what the town lays out by, so the tile, the roads and the door do not move.
   */
  const sculptAsked = (() => { try { return new URLSearchParams(global.location ? global.location.search : '').get('sculpt'); } catch (e) { return null; } })();
  /* ?aged=on wears the weathered repaints before they are live, ?aged=off the clean ones (components.json buildingModel.heroes.aged) */
  const agedAsked = (() => { try { return new URLSearchParams(global.location ? global.location.search : '').get('aged'); } catch (e) { return null; } })();
  const buildingHeroes = new Map();   // model id -> { ready, failed, root, wait }
  function heroSpecOf(id) {
    const b = D.byId.building.get(id), H = kitOf().heroes;
    if (!b || !b.hero || !H || !H.models || !H.models[b.hero]) return null;
    /* only our own Blender models so far: painting a CC0 pack's model with the game's surfaces is not written yet, so one waits built */
    if (!H.models[b.hero].ownLook) return null;
    if (sculptAsked === 'off' || sculptAsked === 'built' || !THREE.GLTFLoader || typeof document === 'undefined') return null;
    const A = H.aged, aged = A && !A.not.includes(b.hero) && (agedAsked === 'on' || (A.live && agedAsked !== 'off'));
    return { mid: b.hero, spec: H.models[b.hero], base: (aged ? A.base : H.base) || 'models/buildings/' };
  }
  /* How far past its walls (metres) a sculpted model's flat ground patch may reach (tools/blender/GUIDE.md). Flat, up-facing triangles lying
     lower than GROUND_MAX above the ground are the patch; a floor that is meant to stay (a yard, a garden's soil, a path) is laid higher. */
  const GROUND_MARGIN = 0.8, GROUND_MAX = 0.04;
  function trimGround(root, walls, margin) {
    root.updateMatrixWorld(true);
    const hx = walls[0] / 2 + margin, hz = walls[1] / 2 + margin;
    const e = new THREE.Matrix4();
    root.traverse((o) => {
      if (!o.isMesh || !o.geometry || !o.geometry.index || !o.geometry.attributes.position) return;
      const pos = o.geometry.attributes.position, idx = o.geometry.index.array, keep = [], P = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];
      e.copy(o.matrixWorld);
      for (let t = 0; t < idx.length; t += 3) {
        for (let k = 0; k < 3; k++) P[k].fromBufferAttribute(pos, idx[t + k]).applyMatrix4(e);
        if (Math.max(P[0].y, P[1].y, P[2].y) < GROUND_MAX) {
          const ux = P[1].x - P[0].x, uy = P[1].y - P[0].y, uz = P[1].z - P[0].z, vx = P[2].x - P[0].x, vy = P[2].y - P[0].y, vz = P[2].z - P[0].z;
          const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx, nl = Math.hypot(nx, ny, nz);
          const cx = (P[0].x + P[1].x + P[2].x) / 3, cz = (P[0].z + P[1].z + P[2].z) / 3;
          if (nl > 1e-9 && Math.abs(ny) / nl > 0.9 && (Math.abs(cx) > hx || Math.abs(cz) > hz)) continue;   /* up-facing and flat: the patch, beyond its margin */
        }
        keep.push(idx[t], idx[t + 1], idx[t + 2]);
      }
      if (keep.length < idx.length) o.geometry.setIndex(keep);
    });
  }
  /** Leave out what of a model lies wholly inside a box [x0, x1, y0, y1, z0, z1], in the model's own metres. */
  function trimBox(root, [x0, x1, y0, y1, z0, z1]) {
    root.updateMatrixWorld(true);
    const box = new THREE.Box3(new THREE.Vector3(x0, y0, z0), new THREE.Vector3(x1, y1, z1)), p = new THREE.Vector3();
    root.traverse((o) => {
      if (!o.isMesh || !o.geometry || !o.geometry.index) return;
      const pos = o.geometry.attributes.position, idx = o.geometry.index.array, keep = [];
      const inside = (i) => box.containsPoint(p.fromBufferAttribute(pos, i).applyMatrix4(o.matrixWorld));
      for (let t = 0; t < idx.length; t += 3) if (!(inside(idx[t]) && inside(idx[t + 1]) && inside(idx[t + 2]))) keep.push(idx[t], idx[t + 1], idx[t + 2]);
      if (keep.length < idx.length) o.geometry.setIndex(keep);
    });
  }
  /**
   * Windows and lamps lit from inside after dark (a hero's `lit`, data/components.json): the cells of the model's atlas strip that are glass
   * or lamp, each in a colour of its own, laid as an emissive map over the one material. `row` and `x0`, `cell` are in atlas pixels of `size`.
   */
  const lits = [];
  function litOf(root, L) {
    const c = document.createElement('canvas'), k = 256 / L.size; c.width = c.height = 256;
    const x = c.getContext('2d'); x.fillStyle = '#000'; x.fillRect(0, 0, 256, 256);
    for (const [n, colour] of Object.entries(L.cells)) { x.fillStyle = colour; x.fillRect((L.x0 + n * L.cell) * k, L.row[0] * k, L.cell * k, (L.row[1] - L.row[0]) * k); }
    const tex = new THREE.CanvasTexture(c); tex.flipY = false; tex.generateMipmaps = false; tex.minFilter = THREE.LinearFilter;
    const done = new Set();
    root.traverse((o) => {
      const m = o.isMesh && o.material;
      if (!m || !m.map || done.has(m)) return;
      done.add(m); tex.encoding = m.map.encoding; if (m.map.colorSpace !== undefined) tex.colorSpace = m.map.colorSpace;
      m.emissiveMap = tex; m.emissive.set('#ffffff'); m.emissiveIntensity = 0; m.needsUpdate = true; lits.push(m);
    });
  }
  function loadBuildingHero(h, cb) {
    let slot = buildingHeroes.get(h.mid);
    if (!slot) {
      slot = { ready: false, wait: [] };
      buildingHeroes.set(h.mid, slot);
      new THREE.GLTFLoader().load(h.base + h.mid + '.glb', (gltf) => {
        gltf.scene.traverse((o) => {
          if (!o.isMesh) return;
          o.castShadow = o.receiveShadow = true;
          const mats = Array.isArray(o.material) ? o.material : [o.material];
          for (const m of mats) {
            /* a cutout (glTF alphaMode MASK) is an alpha test: nothing to sort, so it never flickers on a phone */
            if (m.alphaTest > 0) { m.transparent = false; m.depthWrite = true; m.side = THREE.DoubleSide; }
          }
        });
        if (h.spec.lit) litOf(gltf.scene, h.spec.lit);
        /* a model's flat ground patch is only for its preview picture: past its walls the world's own ground shows, so a patch cannot spill onto a neighbour */
        if (h.spec.walls) trimGround(gltf.scene, h.spec.walls, GROUND_MARGIN);
        /* a model made with a blank sign of its own: the world hangs the real one (docs/js/shingles.js) */
        if (h.spec.blankSign) trimBox(gltf.scene, h.spec.blankSign);
        Object.assign(slot, { root: gltf.scene, ready: true });
        const w = slot.wait; slot.wait = []; for (const f of w) f();
      }, undefined, () => { slot.failed = true; slot.wait = []; });
    }
    if (cb && !slot.failed) { if (slot.ready) cb(); else slot.wait.push(cb); }
    return slot;
  }
  /**
   * The sculpted model fitted to the built one, in the building's own frame, made
   * once a building. With a room, it is scaled to the depth of the hall the door is
   * in (never wider than the hall), its front wall on the hall's front wall, and slid
   * along the front so its door stands as near the built door as the hall allows -
   * so walking through it goes in. With no room, its whole box is fitted into the
   * built model's footprint. `walls` and `doorAt` are the model's own (metres, glTF:
   * y up, door towards +z).
   */
  const sculpts = new Map();
  function sculptOf(id) {
    if (sculpts.has(id)) return sculpts.get(id);
    const h = heroSpecOf(id), slot = h && buildingHeroes.get(h.mid);
    if (!slot || !slot.ready) return null;
    const S = h.spec, inner = slot.root.clone(true), outer = new THREE.Group();
    const box = new THREE.Box3().setFromObject(slot.root), R = roomOf(id), m = modelOf(id);
    let s;
    if (R && S.walls) {
      const r = R.I.room, door = r.doors[0] ? r.doors[0].x : 0, [ww, wd] = S.walls, dx = S.doorAt || 0;
      s = Math.min(r.d / wd, r.w / ww);
      const x = Math.max(-r.w / 2 + (ww / 2 + dx) * s, Math.min(r.w / 2 - (ww / 2 - dx) * s, door));
      inner.scale.setScalar(s);
      inner.position.set(x - dx * s, 0, r.d / 2 - (wd / 2) * s);
      outer.position.set(r.at[0], 0, r.at[1]);
      outer.rotation.y = (r.turn * Math.PI) / 180;
    } else if (S.fit) {
      /* a building with no room to fit a hall by (a well, an open pavilion): `fit` names the region of the model that stands for the building
         ([x0, x1, z0, z1] in the model's own metres: a well's kerb, a pavilion's paving) and `onto` the region of the built footprint it goes on
         (all of it when `onto` is left out) - so a trough or a pennant pole may stand outside the footprint. `turn` (degrees, by quarter turns)
         swings the model round to face the way the building's own front does, as its print was turned to fit the tile (tools/blender/print_solid.py) */
      const [fx0, fx1, fz0, fz1] = S.fit, bo = m.bounds, on = S.onto ? { x0: S.onto[0], x1: S.onto[1], z0: S.onto[2], z1: S.onto[3] } : bo;
      const side = (S.turn || 0) % 180 !== 0, fw = fx1 - fx0, fd = fz1 - fz0;
      s = Math.min((on.x1 - on.x0) / (side ? fd : fw), (on.z1 - on.z0) / (side ? fw : fd));
      inner.scale.setScalar(s);
      inner.position.set(-((fx0 + fx1) / 2) * s, 0, -((fz0 + fz1) / 2) * s);
      outer.position.set((on.x0 + on.x1) / 2, 0, (on.z0 + on.z1) / 2);
      outer.rotation.y = ((S.turn || 0) * Math.PI) / 180;
    } else {
      const bo = m.bounds, sz = box.getSize(new THREE.Vector3());
      s = Math.min((bo.x1 - bo.x0) / sz.x, (bo.z1 - bo.z0) / sz.z);
      inner.scale.setScalar(s);
      inner.position.set((bo.x0 + bo.x1) / 2 - ((box.min.x + box.max.x) / 2) * s, 0, (bo.z0 + bo.z1) / 2 - ((box.min.z + box.max.z) / 2) * s);
    }
    outer.add(inner);
    const out = { group: outer, top: box.max.y * s, scale: s };
    sculpts.set(id, out);
    return out;
  }
  /** Put the sculpted model on a placed building: the built body stays, hidden, for pointing at and for the room. */
  function wearSculpt(id, g, body) {
    const sc = sculptOf(id);
    if (!sc || g.userData.sculpt) return;
    const worn = sc.group.clone(true);
    worn.traverse((o) => { if (o.isMesh) o.raycast = () => {}; });
    body.traverse((o) => { if (o.isMesh || o.isLineSegments) o.visible = false; });
    g.add(worn);
    g.userData.sculpt = worn;
    setMoving(id, g, worn);
    hangShingle(id, g, sc.group);
  }
  /** The named parts of a sculpted building that move (its hero's `moves`, data/components.json): the lighthouse's lamp, the theatre's flag. For looks only. */
  let moving = [];
  function setMoving(id, g, worn) {
    const h = heroSpecOf(id), M = h && h.spec.moves;
    for (const [name, spec] of Object.entries(M || {})) {
      const node = worn.getObjectByName(name);
      if (!node) continue;
      const glow = spec.glow && global.Trackside ? global.Trackside.glow(THREE, spec.glow) : null;
      if (glow) { const k = node.getWorldScale(new THREE.Vector3()).x || 1; glow.scale.multiplyScalar(1 / k); node.add(glow); }
      moving.push({ g, node, spec, glow, from: node.rotation.y });
    }
  }
  function moveParts(clock, night, scene) {
    moving = moving.filter((m) => { let o = m.g; while (o && o !== scene) o = o.parent; return !!o; });
    for (const m of moving) {
      if (m.spec.turnS) m.node.rotation.y = m.from + (night > 0.35 ? (clock / m.spec.turnS) * Math.PI * 2 : 0);
      if (m.spec.swayDeg) m.node.rotation.y = m.from + Math.sin((clock / m.spec.swayS) * Math.PI * 2) * (m.spec.swayDeg * Math.PI) / 180;
      if (m.glow) { const o = Math.max(0, (night - 0.35) / 0.65) * (m.spec.glow.opacity || 1); m.glow.material.opacity = o; m.glow.visible = o > 0.01; }
    }
  }
  /** The sign on a building's front (docs/js/shingles.js), worked out once a model: hung on what is on view, and hung again when the sculpted model comes. */
  const shingles = new Map();
  function hangShingle(id, g, solid) {
    if (!global.Shingles || !global.Shingles.signOf(D, id)) return;
    if (!shingles.has(solid)) { const R = roomOf(id); shingles.set(solid, global.Shingles.make(THREE, D, id, solid, R && R.I.room, modelOf(id).bounds)); }
    if (g.userData.shingle) g.remove(g.userData.shingle);
    g.userData.shingle = shingles.get(solid).clone(true);
    g.add(g.userData.shingle);
    /* a sign on a post stands clear of its building, so it can be pointed at itself */
    const S = g.userData.signPick, b = S && g.userData.shingle.getObjectByName('post-board');
    if (!b) return;
    b.userData = Object.assign({}, S.data);
    const k = S.pick.indexOf(S.on);
    if (k < 0) S.pick.push(b); else S.pick[k] = b;
    S.on = b;
  }

  /** How wide a thing stands, in stage metres: a model's footprint, or a cut-out's card. */
  function widthOf(view) {
    if (view.as === 'model') return modelOf(view.id).width;
    if (view.as === 'field') return D.raw.components.townLife.field.sizeM[0];
    if (view.as === 'person') return 1;
    return view.height * view.aspect;
  }
  /** A building model stood on the ground, its door side towards `toward`, its sign on its front. */
  function model(view, at, data, toward) {
    const m = modelOf(view.id), g = new THREE.Group(), body = m.group.clone(true), pick = [];
    /* a site going up (townLife.site): the building drawn solid up to the share of its build points done, in stages, inside its scaffolding, and the rest of it a ghost */
    const staged = view.faint && view.progress != null && global.TownLife;
    const S = staged ? D.raw.components.townLife.site : null;
    const frac = staged ? Math.floor(view.progress * S.stages + 1e-9) / S.stages : 0;
    const cut = staged ? new THREE.Plane(new THREE.Vector3(0, -1, 0), (at.y || 0) + Math.max(0.08, m.top * frac)) : null;
    let ghost = null;
    if (staged && frac < 1) ghost = m.group.clone(true);
    body.traverse((o) => {
      if (o.isMesh) {
        if (staged) { o.material = o.material.clone(); o.material.clippingPlanes = [cut]; o.material.clipShadows = true; }
        else if (view.faint) { o.material = o.material.clone(); o.material.transparent = true; o.material.opacity = 0.4; }
        o.userData = data; pick.push(o);
      }
      if (o.isLineSegments && staged) { o.material = o.material.clone(); o.material.clippingPlanes = [cut]; }
      else if (o.isLineSegments && view.faint) { o.material = o.material.clone(); o.material.opacity = 0.2; }
    });
    if (ghost) {
      ghost.traverse((o) => {
        if (o.isMesh) { o.material = o.material.clone(); o.material.transparent = true; o.material.opacity = 0.16; o.material.depthWrite = false; o.userData = data; pick.push(o); }
        if (o.isLineSegments) { o.material = o.material.clone(); o.material.opacity = 0.12; }
      });
      g.add(ghost);
    }
    if (staged) g.add(global.TownLife.scaffold(THREE, m.bounds, frac));
    g.add(body);
    /* its name is on the sign hung on its front; a site has none yet, and pointing at either names it (docs/world/index.html) */
    if (!view.faint) { g.userData.signPick = { pick, data, on: null }; hangShingle(view.id, g, m.group); }
    g.position.set(at.x, at.y || 0, at.z);
    const f = toward || { x: 0, z: 0 };
    g.lookAt(f.x, at.y || 0, f.z);
    /* a room turned in its building (its `turn`) has its door on that side of the building's frame: swing the building back so the DOOR faces the path */
    { const R0 = !view.faint && roomOf(view.id), h0 = heroSpecOf(view.id), turn = R0 ? R0.I.room.turn : !view.faint && h0 ? h0.spec.turn : 0; if (turn) g.rotateY((-turn * Math.PI) / 180); }
    /* a finished building with a room is a doorway: world.mount looks for these */
    if (!view.faint && !view.damaged && roomOf(view.id)) g.userData.doorway = { id: view.id, data, body };
    /* a finished building wears its sculpted model, now or when the file comes; one a raid damaged wears it sooty and leaning (docs/js/folkscene.js) */
    const hurt = view.damaged ? () => global.FolkScene.damage(THREE, W().raids, g, m.bounds, view.damaged) : null;
    if (hurt) hurt();
    if (!view.faint) { const h = heroSpecOf(view.id); if (h) loadBuildingHero(h, () => { wearSculpt(view.id, g, body); if (hurt) hurt(); }); }
    return { group: g, pick };
  }

  /** A flat hexagon of ground, a point to the east. */
  function hex(radius, colour, at, real) {
    const m = new THREE.Mesh(new THREE.CircleGeometry(radius, 6), real || weathered(new THREE.MeshLambertMaterial({ color: colour })));
    m.rotation.x = -Math.PI / 2;
    if (at) m.position.set(at.x, -0.02, at.z);
    return m;
  }

  /* ------------------------------------------------------------ the ground */

  const G = () => global.Ground;
  const groundSpec = () => D.raw.ground;
  /** Load a site's ground script once (a script, so the page works off disk); cb when it is there or is not. */
  const groundWaits = new Map();
  function loadGround(site, cb) {
    const have = global.GroundSites && global.GroundSites[site];
    if (have || !G() || !groundSpec() || typeof document === 'undefined') return cb(have || null);
    if (!(global.GroundIndex || []).some((x) => x.site === site)) return cb(null);
    if (groundWaits.has(site)) { groundWaits.get(site).push(cb); return; }
    groundWaits.set(site, [cb]);
    const el = document.createElement('script');
    const done = () => { const list = groundWaits.get(site) || []; groundWaits.delete(site); for (const f of list) f((global.GroundSites || {})[site] || null); };
    el.src = `ground/${site}.js`; el.onload = done; el.onerror = done;
    document.head.appendChild(el);
  }
  const unpacked = new Map();
  const groundOf = (site) => { const p = global.GroundSites && global.GroundSites[site]; if (!p) return null; if (!unpacked.has(site)) unpacked.set(site, G().unpack(p)); return unpacked.get(site); };

  /** A real place's latitude and longitude: data/places.json earth, or a harbour on a region board. */
  function earthOf(id) {
    const pl = D.raw.places.places.find((p) => p.id === id);
    if (pl && pl.earth) return pl.earth;
    const ix = (global.GroundIndex || []).find((x) => x.site === id);
    return ix ? { lat: ix.lat, lon: ix.lon } : null;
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
    /* ---- detail: the reader's pick, or auto - which starts in the middle and steps down on a slow machine */
    let pick = detailPick();
    const dspec = detailSpec();
    /* A phone (detail.auto.phone): a touch screen with a small short side, or a browser that reports little memory. It starts lower and never draws past maxPixelRatio. */
    const phoneSpec = dspec.auto.phone || null;
    const onPhone = (() => {
      if (!phoneSpec) return false;
      try {
        const coarse = !!(global.matchMedia && global.matchMedia('(pointer: coarse)').matches);
        const scr = global.screen || {}, short = Math.min(scr.width || Infinity, scr.height || Infinity);
        const mem = global.navigator && global.navigator.deviceMemory;
        return (coarse && short <= phoneSpec.maxShortSidePx) || (typeof mem === 'number' && mem <= phoneSpec.maxMemoryGB);
      } catch (e) { return false; }
    })();
    const autoStart = onPhone && dspec.levels[phoneSpec.startAt] ? phoneSpec.startAt : dspec.auto.startAt;
    let fellFrom = Infinity;   // auto never climbs back to a level it had to leave
    setDetailLevel(pick === 'auto' ? autoStart : pick);
    let trimmed = false;   // auto, at the lightest level and still slow, draws a huge window with fewer pixels before it gives anything else up
    const enoughRatio = () => { const r = canvas.getBoundingClientRect(); return Math.sqrt(((dspec.auto.enoughMegapixels || Infinity) * 1e6) / Math.max(1, r.width * r.height)); };
    const applyPixels = () => { renderer.setPixelRatio(Math.min(levelNow().pixelRatio, onPhone ? phoneSpec.maxPixelRatio : Infinity, global.devicePixelRatio || 1, trimmed ? enoughRatio() : Infinity)); };
    applyPixels();
    surfaceHeard.clear();
    surfaceHeard.add((mat) => scene.traverse((o) => { if (o.isMesh && o.material && o.material.userData && o.material.userData.surface === mat && !surfaceMats.has(o.material)) dress(o.material); }));
    const watch = { since: 0, frames: 0, ms: 0 };
    let tooSlow = false, crawls = 0;
    /** Frame times, measured over auto.windowS once auto.warmS has passed; too slow, and auto drops a level; keeping up with the screen, and it climbs one, never back to a level it left. */
    function watchFrames(ms, now) {
      if (pick !== 'auto' || ms > 250) return;   // a tab put away, or a pick made: nothing to learn
      if (!watch.since) { watch.since = now; return; }
      if (now - watch.since < dspec.auto.warmS * 1000) return;
      watch.frames++; watch.ms += ms;
      if (now - watch.since < (dspec.auto.warmS + dspec.auto.windowS) * 1000) return;
      const avg = watch.ms / watch.frames, names = Object.keys(dspec.levels), i = names.indexOf(detailLevel);
      watch.since = now; watch.frames = 0; watch.ms = 0;
      if (avg > dspec.auto.slowFrameMs && i > 0) { fellFrom = Math.min(fellFrom, i); setDetailLevel(names[i - 1]); applyPixels(); applyShadows(); size(); build(); }
      else if (dspec.auto.fastFrameMs && avg < dspec.auto.fastFrameMs && i + 1 < names.length && i + 1 < fellFrom) { setDetailLevel(names[i + 1]); applyPixels(); applyShadows(); size(); build(); }
      else if (i === 0 && !trimmed && avg > dspec.auto.slowFrameMs && enoughRatio() < renderer.getPixelRatio()) { trimmed = true; crawls = 0; applyPixels(); size(); }
      else if (i === 0 && !tooSlow) { crawls = avg > ((groundSpec().real || {}).tooSlowMs || Infinity) ? crawls + 1 : 0; if (crawls > 2) { tooSlow = true; build(); } }   // already at the lightest and crawling three looks running (a page still loading is slow once): back to the painted ground
    }
    /** Pick a level ('auto', 'low', 'normal', 'high'): kept in the browser, applied at once. */
    function setDetail(v) {
      if (v !== 'auto' && !dspec.levels[v]) return;
      pick = v; tooSlow = false; trimmed = false; crawls = 0; keepDetailPick(v); watch.since = 0; fellFrom = Infinity;
      setDetailLevel(v === 'auto' ? autoStart : v);
      applyPixels(); applyShadows(); size(); build();
    }
    renderer.outputEncoding = THREE.sRGBEncoding;
    if (global.FloraForm) global.FloraForm.card(renderer.capabilities.isWebGL2);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    const scene = new THREE.Scene();
    const FOV = 62, camera = new THREE.PerspectiveCamera(FOV, 1, 0.1, 1200);
    const LIGHT = { hemi: 0.55, sun: 0.5 };
    const hemi = new THREE.HemisphereLight(0xffffff, 0x444033, LIGHT.hemi);
    const sun = new THREE.DirectionalLight(0xffffff, LIGHT.sun);
    sun.position.set(30, 60, 20);
    scene.add(hemi, sun, sun.target);
    /**
     * The sun's shadow: a square world.shadows.radiusM either side of you, as
     * fine as the detail level's shadowPx (none on low). Animals, people and
     * buildings cast it; the ground and the buildings take it.
     */
    function applyShadows() {
      const px = levelNow().shadowPx || 0, S = w.shadows || { radiusM: 30, bias: -0.0006, normalBias: 0.02 };
      sun.castShadow = px > 0;
      if (!sun.castShadow) return;
      sun.shadow.mapSize.set(px, px);
      if (sun.shadow.map) { sun.shadow.map.dispose(); sun.shadow.map = null; }
      Object.assign(sun.shadow.camera, { left: -S.radiusM, right: S.radiusM, top: S.radiusM, bottom: -S.radiusM, near: 1, far: 220 });
      sun.shadow.camera.updateProjectionMatrix();
      sun.shadow.bias = S.bias; sun.shadow.normalBias = S.normalBias;
    }
    applyShadows();
    const stage = new THREE.Group();
    scene.add(stage);
    let picks = [];
    /* what makes a noise on the stage, gathered as build() stands it up (docs/js/worldsound.js) */
    let heard = { buildings: [], herds: [], towns: 0 }, groundHeard = null, heardScene = null;
    /* every plant on the stage sways on these (docs/js/flora.js) */
    const FLR = global.Flora || null, floraU = FLR ? FLR.swayUniforms(THREE) : null;
    const windDir = (() => { const a = ((W().weather || {}).wind || { directionDeg: 0 }).directionDeg * Math.PI / 180; return new THREE.Vector2(Math.sin(a), Math.cos(a)); })();

    const R = w.hexRadius;
    const me = () => t.seats[seat];
    const town = () => me().town;
    /* The place on view: your own, or one you are looking round (visit()). */
    let at = me().place;
    const home = () => at === me().place;
    const placeName = (id) => (D.raw.places.places.find((p) => p.id === id) || (global.GroundIndex || []).find((x) => x.site === id) || {}).name || id;
    /* The road leaves to the stage's north; the route's first hex out of this place is the neighbour it crosses into. */
    /* While you ride along with your trader (alongRide below), the road on the stage is the trader's road. */
    let along = null;
    const route = () => (along && along.trip && D.raw.places.routes.find((r) => r.id === along.trip.route)) || D.raw.places.routes.find((r) => r.between.includes(at));
    const roadAngle = -Math.PI / 2;
    const centreOf = (k) => (k === null ? { x: 0, z: 0 } : { x: Math.cos(roadAngle + (k * Math.PI) / 3) * R * Math.sqrt(3), z: Math.sin(roadAngle + (k * Math.PI) / 3) * R * Math.sqrt(3) });
    const ringAt = (c, frac, k, n, gap) => {
      const span = Math.PI * 2 - 2 * gap, a = roadAngle + gap + (span * (k + 0.5)) / Math.max(1, n);
      return { x: c.x + Math.cos(a) * R * frac, z: c.z + Math.sin(a) * R * frac };
    };
    /* Who stands where at the place on view: at home you have the middle hex; looking round, the first seat there does. */
    const seatsHere = () => t.seats.map((s, i) => i).filter((i) => t.seats[i].place === at);
    const middle = () => (home() ? seat : seatsHere()[0]);
    const besideYou = () => seatsHere().filter((i) => i !== middle()).slice(0, 5);
    const hexOfSeat = (i) => (i === middle() ? null : besideYou().indexOf(i) + 1 || undefined);
    const freeHere = () => (t.free && t.free[at]) || (!t.markets[at] && seatsHere().length === 0 ? visitingFree : null);
    let visitingFree = null;
    const stallAt = { x: 0, z: -R * w.stall.edge };
    const signAt = { x: w.road.width * 0.9, z: -R * w.signpost.edge };

    /* ---- the ground under the place on view */
    let ground = null;   // Ground.stage(), or null for the flat hexes
    /*
     * The station (components.json world.station): the building a train is loaded at, stood beside the road with
     * its platform along the line, so the track runs straight in off the road, past the platform to its end.
     * Only for the town in the middle, which is the one the road runs from; a town beside it keeps its depot in its ring.
     */
    const stationId = (() => {
      const m = global.Traffic && w.station && (D.raw.transport.modes || []).find((x) => global.Traffic.onRails(global.Traffic.lookOf(D, x.id).spec));
      return m ? m.requires : null;
    })();
    let station = null;
    function stationHere() {
      if (!stationId) return null;
      const list = middle() !== undefined ? t.seats[middle()].town.buildings : (freeHere() || {}).buildings;
      if (!list || !list.some((b) => b.id === stationId)) return null;
      const S = w.station, m = modelOf(stationId), depot = { x: S.trackX - S.trackFromBuildingM, z: S.z };
      return { depot, trackX: S.trackX, endZ: S.endZ,
        boxes: [{ x0: depot.x + m.bounds.x0, x1: depot.x + m.bounds.x1, z0: depot.z + m.bounds.z0, z1: depot.z + m.bounds.z1 },
          { x0: S.trackX - S.trackHalfM, x1: S.trackX + S.trackHalfM, z0: -R * (w.trader.roadReach + 2), z1: S.endZ + S.trackHalfM },
          /* and what stands beside the line (docs/js/trackside.js) */
          ...Object.values((S.props || {}).models || {}).map((p) => { const x = S.trackX + p.fromTrackM, z = p.z !== undefined ? p.z : S.endZ; return { x0: x - p.halfM[0], x1: x + p.halfM[0], z0: z - p.halfM[1], z1: z + p.halfM[1] }; })] };
    }
    /** Whether a round thing `room` metres across its half, at a point, would stand on the station or its track. */
    const onStation = (x, z, room) => !!station && station.boxes.some((b) => Math.hypot(x - Math.max(b.x0, Math.min(b.x1, x)), z - Math.max(b.z0, Math.min(b.z1, z))) < room);
    /** A spot round a middle, moved round it until it is clear of the station: away from the road, the way the town has room. */
    function clearOfStation(c, p, room) {
      if (!onStation(p.x, p.z, room)) return p;
      const r = Math.hypot(p.x - c.x, p.z - c.z), a0 = Math.atan2(p.z - c.z, p.x - c.x);
      for (let k = 1; k < 80; k++) { const a = a0 - k * 0.06, q = { x: c.x + Math.cos(a) * r, z: c.z + Math.sin(a) * r }; if (!onStation(q.x, q.z, room)) return q; }
      return p;
    }
    const H = (x, z) => (ground ? ground.heightAt(x, z) : 0);
    function bearingHere() {
      const rt = route(), a = earthOf(at);
      if (rt && a) { const far = earthOf(rt.between.find((x) => x !== at)); if (far) return G().bearing(a, far); }
      const g = groundOf(at);
      return g && g.waterBearing != null ? (g.waterBearing + 180) % 360 : 0;
    }
    function standGround() {
      const g = groundOf(at);
      if (!g) { ground = null; castleAt = castleSite(); mazeAt = mazeSite(); ruinAt = ruinSite(); lostAt = lostSite(); fields = fieldsHere(); return; }
      const plots = [{ x: 0, z: 0 }];
      for (let k = 0; k < besideYou().length; k++) plots.push(centreOf(k + 1));
      const o = { bearing: bearingHere(), hexRadius: R, plots };
      ground = G().stage(g, groundSpec(), o);
      /* the ground under the castle and an airfield is levelled once its place is found on the ground as it lies */
      const castlePads = (castleAt = castleSite()) ? [{ ...castleAt.box, blend: w.castle.site.blendM, level: castleAt.level }] : [];
      if ((mazeAt = mazeSite())) castlePads.push({ ...mazeAt.box, blend: w.labyrinth.site.blendM, level: mazeAt.level });
      if ((ruinAt = ruinSite())) castlePads.push({ ...ruinAt.box, blend: w.ruin.site.blendM, land: w.ruin.site.landM, level: ruinAt.level }, ...ruinBank());
      if ((lostAt = lostSite())) castlePads.push({ ...lostAt.box, blend: w.clockwork.site.blendM, land: w.clockwork.site.landM, level: lostAt.level }, ...lostBank());
      if (castlePads.length) ground = G().stage(g, groundSpec(), { ...o, pads: castlePads });
      fields = fieldsHere();
      if (fields.length) ground = G().stage(g, groundSpec(), { ...o, pads: [...castlePads, ...fields.flatMap((f) => f.pads)] });
    }
    /*
     * The castle beside the village (components.json world.castle, docs/js/castle.js; P-121): on a levelled pad in a
     * hex nobody has, its gate to the village. Only at a table set with it, and only at your own place.
     * Its place is kept, so it stands where it stood whatever the town grows into.
     */
    let castleAt = null;   // { x, z, yaw, k, level, box }
    const castleSites = new Map(), castleHere = () => !!(global.Castle && global.Airfield && t.castle && w.castle && D.raw.castle && home());
    function castleSite() {
      if (!castleHere()) return null;
      const n = besideYou().length, key = `${at}|${ground ? ground.bearing : 'flat'}|${n}`;
      if (!castleSites.has(key)) {
        const sea = ground ? ground.seaY + 0.3 : -Infinity;
        const s = global.Castle.site({ spec: w.castle.site, free: [1, 5, 2, 4, 3].filter((k) => k > n), centreOf, H, wet: (x, z) => H(x, z) < sea || coverHere(x, z) === 'water', taken: (x, z) => onStation(x, z, 2), dry: ground ? ground.seaY + 0.6 : undefined });
        if (s) s.box = global.Airfield.box(s.x, s.z, w.castle.site.padHalfM, w.castle.site.padHalfM, s.yaw);
        castleSites.set(key, s);
      }
      return castleSites.get(key);
    }
    /*
     * The Labyrinth's gate (components.json world.labyrinth, docs/js/labyrinth.js; P-120, proposed): let into a hill of its
     * own in another hex nobody has, on the castle's terms. The maze is under it, dealt from the game's seed.
     */
    let mazeAt = null;
    const mazeSites = new Map(), mazeHere = () => !!(global.Labyrinth && global.Castle && global.Airfield && t.labyrinth && w.labyrinth && D.raw.labyrinth && home());
    function mazeSite() {
      if (!mazeHere()) return null;
      const S = w.labyrinth.site, n = besideYou().length, key = `${at}|${ground ? ground.bearing : 'flat'}|${n}|${castleAt ? castleAt.k : ''}`;
      if (!mazeSites.has(key)) {
        const sea = ground ? ground.seaY + 0.3 : -Infinity;
        const s = global.Castle.site({ spec: S, free: [4, 2, 5, 3, 1].filter((k) => k > n && !(castleAt && castleAt.k === k)), centreOf, H, wet: (x, z) => H(x, z) < sea || coverHere(x, z) === 'water', taken: (x, z) => onStation(x, z, 2) || (castleAt && global.Airfield.outside(castleAt.box, x, z) < w.castle.site.blendM), dry: ground ? ground.seaY + 0.6 : undefined });
        if (s) s.box = global.Airfield.box(s.x, s.z, S.padHalfM, S.padHalfM, s.yaw);
        mazeSites.set(key, s);
      }
      return mazeSites.get(key);
    }
    /** How far a point is outside the Labyrinth's levelled ground (0 on it). */
    const offMaze = (x, z) => (mazeAt ? global.Airfield.outside(mazeAt.box, x, z) : Infinity);
    /*
     * The ruined castle (components.json world.ruin, docs/js/ruin.js; P-128, proposed): on a hill made for it beside the road
     * out, at your own place, for a table set with it. It keeps clear of the castle, the Labyrinth, the station and every hex a neighbour has.
     */
    let ruinAt = null;
    const ruinSites = new Map(), ruinHere = () => !!(global.Ruin && global.Castle && global.Airfield && t.ruin && w.ruin && D.raw.ruin && home());
    function ruinSite() {
      if (!ruinHere()) return null;
      const S = w.ruin.site, n = besideYou().length, key = `${at}|${ground ? ground.bearing : 'flat'}|${n}|${castleAt ? castleAt.k : ''}|${mazeAt ? mazeAt.k : ''}`;
      if (!ruinSites.has(key)) {
        const sea = ground ? ground.seaY + 0.3 : -Infinity, AF = global.Airfield, towns = [{ x: 0, z: 0 }, ...besideYou().map((_, k) => centreOf(k + 1))];
        const s = global.Ruin.site({ spec: S, H, wet: (x, z) => H(x, z) < sea || coverHere(x, z) === 'water', dry: ground ? ground.seaY + 1.2 : undefined, away: castleAt,
          taken: (x, z) => onStation(x, z, 3) || Math.abs(x) < S.roomM + w.road.width || towns.some((c) => Math.hypot(x - c.x, z - c.z) < R) || [castleAt, mazeAt].some((c) => c && AF.outside(c.box, x, z) < S.roomM + 4) });
        if (s) { s.box = AF.box(s.m.x, s.m.z, S.halfM[0], S.halfM[1], s.yaw); if (!ground) s.level = 0; }
        ruinSites.set(key, s);
      }
      return ruinSites.get(key);
    }
    /** How far a point is outside the ruin's levelled ground (0 on it). */
    const offRuin = (x, z) => (ruinAt ? global.Airfield.outside(ruinAt.box, x, z) : Infinity);
    /*
     * The abandoned castle (components.json world.clockwork, docs/js/clockscene.js; P-131, proposed): further out than the ruin and
     * well off the road, in woods that stand thick round it, at your own place, for a table set with it. It keeps clear of all the others.
     */
    let lostAt = null;
    const lostSites = new Map(), lostHere = () => !!(global.ClockScene && global.Clockwork && global.Ruin && global.Castle && global.Airfield && t.clockwork && w.clockwork && D.raw.clockwork && home());
    function lostSite() {
      if (!lostHere()) return null;
      const S = w.clockwork.site, n = besideYou().length, key = `${at}|${ground ? ground.bearing : 'flat'}|${n}|${castleAt ? castleAt.k : ''}|${mazeAt ? mazeAt.k : ''}|${ruinAt ? `${Math.round(ruinAt.x)},${Math.round(ruinAt.z)}` : ''}`;
      if (!lostSites.has(key)) {
        const sea = ground ? ground.seaY + 0.3 : -Infinity, AF = global.Airfield, towns = [{ x: 0, z: 0 }, ...besideYou().map((_, k) => centreOf(k + 1))];
        const s = global.Ruin.site({ spec: S, H, wet: (x, z) => H(x, z) < sea || coverHere(x, z) === 'water', dry: ground ? ground.seaY + 1.2 : undefined, away: ruinAt || castleAt,
          taken: (x, z) => onStation(x, z, 3) || Math.abs(x) < S.roomM + w.road.width || Math.hypot(x, z) > R * w.walkRadii + S.overM || towns.some((c) => Math.hypot(x - c.x, z - c.z) < R) || [castleAt, mazeAt, ruinAt].some((c) => c && AF.outside(c.box, x, z) < S.roomM + 4) });
        if (s) { s.box = AF.box(s.m.x, s.m.z, S.halfM[0], S.halfM[1], s.yaw); if (!ground) s.level = 0; }
        lostSites.set(key, s);
      }
      return lostSites.get(key);
    }
    /** How far a point is outside the abandoned castle's levelled ground (0 on it). */
    const offLost = (x, z) => (lostAt ? global.Airfield.outside(lostAt.box, x, z) : Infinity);
    const castleKey = () => (castleAt ? `castle${castleAt.k}` : '') + (mazeAt ? `maze${mazeAt.k}` : '') + (ruinAt ? `ruin${Math.round(ruinAt.x)},${Math.round(ruinAt.z)}` : '') + (lostAt ? `lost${Math.round(lostAt.x)},${Math.round(lostAt.z)}` : '');
    /** How far a point is outside the castle's levelled ground (0 on it). */
    const offCastle = (x, z) => (castleAt ? global.Airfield.outside(castleAt.box, x, z) : Infinity);
    /*
     * The airfield beside a town that owns an airship (components.json world.airfield, docs/js/airfield.js): where its
     * mooring mast and its hangar stand, clear of every town on view, their woods, the road and the station.
     * A place's answer is kept, so nothing is looked for twice. A town with no room has none, and its ship hovers.
     */
    const AF = () => (global.Airfield && global.Traffic && global.Traffic.ownsAirship && w.airfield) || null;
    let fields = [];
    const fieldSites = new Map(), fieldKey = () => fields.map((f) => `${f.seat}:${f.mast.x.toFixed(1)},${f.mast.z.toFixed(1)}${f.hangar ? 'h' : ''}`).join();
    function fieldsHere() {
      const P = AF(); if (!P) return [];
      const towns = [...(middle() !== undefined ? [middle()] : []), ...besideYou()].map((i) => ({ i, c: centreOf(hexOfSeat(i)), town: t.seats[i].town }));
      const mine = towns.filter((x) => global.Traffic.ownsAirship(D, x.town));
      if (!mine.length) return [];
      /* a town is as wide as its outermost ring of buildings */
      const wide = (x) => { const rows = layout(x.c, x.town.buildings.map((b) => look({ kind: 'building', id: b.id, label: '' }))).rows.length; return Math.max(P.townM, R * (w.ring.buildings + 0.36 * (rows - 1)) + 8); };
      const circles = [{ x: 0, z: 0, r: P.townM }, { ...stallAt, r: 6 }, { ...signAt, r: 4 }, ...towns.map((x) => ({ ...x.c, r: wide(x) })),
        ...(FLR ? towns.flatMap((x) => grovesOf(x.town, x.c).map((g) => ({ x: g.x, z: g.z, r: FK().grove.spread + 1 }))) : [])];
      const far = R * (w.trader.roadReach + 2), square = (b) => global.Airfield.box((b.x0 + b.x1) / 2, (b.z0 + b.z1) / 2, (b.x1 - b.x0) / 2, (b.z1 - b.z0) / 2, 0);
      const boxes = [global.Airfield.box(0, -far / 2, P.roadM, far / 2, 0), ...(station ? station.boxes.map(square) : []), ...(castleAt ? [castleAt.box] : []), ...(mazeAt ? [mazeAt.box] : []), ...(ruinAt ? [ruinAt.box] : []), ...(lostAt ? [lostAt.box] : [])];
      const key = JSON.stringify([at, ground ? ground.bearing : null, mine.map((x) => x.i), circles.map((c) => [c.x, c.z, c.r].map((v) => Math.round(v * 10))), !!station, castleKey()]);
      if (!fieldSites.has(key)) {
        const sea = ground ? ground.seaY + 0.3 : -Infinity, out = [];
        for (const x of mine) {
          const f = global.Airfield.site({ c: x.c, away: x.i === middle() ? roadAngle + Math.PI : Math.atan2(x.c.z, x.c.x), edge: x.i === middle() ? R * w.walkRadii - P.edgeM : R * P.besideRadii,
            wind: { x: windDir.x, z: windDir.y }, circles, boxes, H, wet: (px, pz) => H(px, pz) < sea || coverHere(px, pz) === 'water', props: P });
          if (f) { out.push({ seat: x.i, ...f }); boxes.push(...f.pads); }
        }
        fieldSites.set(key, out);
      }
      return fieldSites.get(key);
    }
    const groundMeshes = new Map();
    let realKit = null, realKey = '', groundBits = null, waysLaid = [], builds = 0; const bitsLook = new THREE.Vector3();
    /** What the real ground's materials share at the place on view (docs/js/groundform.js), or null where the painted ground is drawn. */
    function groundKit() {
      const GF = global.GroundForm;
      if (!ground || !GF || tooSlow || !GF.on(groundSpec(), renderer.capabilities.isWebGL2)) return null;
      const season = FLR ? FLR.seasonOf(t.round, whereHere().lat) : null, key = `${at}|${ground.bearing}|${besideYou().length}|${detailLevel}|${season ? season.id : ''}|${fieldKey()}|${castleKey()}`;
      if (key !== realKey) { if (!wxGround.value) wxGround.value = new THREE.Vector4(); realKit = GF.kit(THREE, { sg: ground, spec: groundSpec(), level: detailLevel, tints: FLR ? FLR.groundTints(season, groundSpec().covers) : null, wx: wxGround.value, aniso: renderer.capabilities.getMaxAnisotropy() }); realKey = key; }
      return realKit;
    }
    let realCountry = null, countryKey = '';
    /** A board terrain as real ground, for the country beside the road and for a place with no land of its own; null where that is not drawn. */
    function realTerrain(code) {
      const GF = global.GroundForm, spec = groundSpec();
      if (!GF || tooSlow || !GF.on(spec, renderer.capabilities.isWebGL2)) return null;
      const season = FLR ? FLR.seasonOf(t.round, whereHere().lat) : null, key = `${detailLevel}|${season ? season.id : ''}`;
      if (key !== countryKey) { if (!wxGround.value) wxGround.value = new THREE.Vector4(); countryKey = key; realCountry = GF.country(THREE, { spec, level: detailLevel, ids: [...new Set(Object.values(spec.boardCover))].filter((c) => c !== 'water'), tints: FLR ? FLR.groundTints(season, spec.covers) : null, wx: wxGround.value, aniso: renderer.capabilities.getMaxAnisotropy() }); }
      return realCountry.of(spec.boardCover[code]);
    }
    function groundMesh() {
      const season = FLR ? FLR.seasonOf(t.round, whereHere().lat) : null;
      const key = `${at}|${ground.bearing}|${besideYou().length}|${detailLevel}|${season ? season.id : ''}|${fieldKey()}|${castleKey()}|${tooSlow}`;
      if (groundMeshes.has(key)) return groundMeshes.get(key);
      const half = ground.half, segs = 192;
      const geo = new THREE.PlaneGeometry(half * 2, half * 2, segs, segs);
      geo.rotateX(-Math.PI / 2);
      const pos = geo.attributes.position;
      for (let i = 0; i < pos.count; i++) pos.setY(i, ground.heightAt(pos.getX(i), pos.getZ(i)));
      geo.computeVertexNormals();
      const real = groundKit();
      if (real) {
        const mesh = new THREE.Mesh(geo, global.GroundForm.ground(THREE, real)); mesh.receiveShadow = true; mesh.userData.ground = true; mesh.name = 'ground-land';
        const heights = new Float32Array(pos.count); for (let i = 0; i < pos.count; i++) heights[i] = pos.getY(i);
        mesh.userData.bits = real.real.bits ? global.GroundForm.bits(THREE, real, { heights, segs }) : null;
        groundMeshes.set(key, mesh); return mesh;
      }
      const p = groundSpec().paint, size = Math.min(p.maxSize, Math.round(half * 2 * p.texelsPerStageMetre));
      const pal = D.raw.palette || {};
      const rgba = G().paint(ground, size, D.raw.terrain.terrains, ((pal.ink || {}).soot || {}).hex, ((pal.paper || {}).tallow || {}).hex, FLR ? FLR.groundTints(season, groundSpec().covers) : null);
      const tex = new THREE.DataTexture(rgba, size, size, THREE.RGBAFormat);
      tex.encoding = THREE.sRGBEncoding; tex.flipY = false; tex.magFilter = THREE.LinearFilter; tex.minFilter = THREE.LinearMipmapLinearFilter; tex.generateMipmaps = true;
      tex.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
      tex.needsUpdate = true;
      /* the painting carries the ground to a few texels a metre; underfoot, a fine brush grain repeats on top of it */
      /* the painting's first row is the far edge (-z), where the plane's v is 1: turn the plane's v to match */
      const uv = geo.attributes.uv;
      for (let i = 0; i < uv.count; i++) uv.setY(i, 1 - uv.getY(i));
      const rep = (half * 2) / 6, uv2 = new Float32Array(uv.count * 2);
      for (let i = 0; i < uv.count; i++) { uv2[i * 2] = uv.getX(i) * rep; uv2[i * 2 + 1] = uv.getY(i) * rep; }
      geo.setAttribute('uv2', new THREE.BufferAttribute(uv2, 2));
      const mesh = new THREE.Mesh(geo, weathered(groundMaterial(tex) || new THREE.MeshLambertMaterial({ map: tex, aoMap: grainTexture(), aoMapIntensity: 0.9 })));
      mesh.receiveShadow = true;
      groundMeshes.set(key, mesh);
      return mesh;
    }
    /** What the land here is drawn in, for the banks and slopes a building brings with it; null where it is a painting. */
    const landLook = () => { const m = ground && groundMesh(); return m && m.name === 'ground-land' ? m.material : null; };
    /**
     * The ground's material with every cover's close-up surface laid over the
     * painting (data/ground.json detail): the splat says how much of each cover
     * is under a point, each cover's surface (docs/js/surfaces.js) is sampled
     * at its true size and multiplied in as a change from the cover's own wash,
     * so it adds blades and stones and never changes the colour of the country;
     * it fades out with distance; and where the ground is steep the pen hatches
     * it (ground.json slopeHatch). Null where it cannot be laid - no WebGL2, no
     * surfaces, or a detail level that lays none - and the old brush grain is used.
     */
    function groundMaterial(tex) {
      const spec = groundSpec(), dS = spec.detail, hs = spec.slopeHatch;
      const scales = dS ? dS.levels[detailLevel] || 0 : 0;
      if (!scales || !renderer.capabilities.isWebGL2 || !global.Surfaces || !THREE.DataArrayTexture) return null;
      const covers = spec.covers, K = covers.length, half = ground.half;
      const n = Math.min(dS.splatMax, Math.round(half * 2 * dS.splatPerStageMetre));
      const sp = G().splat(ground, n);
      const splats = sp.layers.map((data) => {
        const t = new THREE.DataTexture(data, n, n, THREE.RGBAFormat);
        t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearFilter; t.flipY = false; t.needsUpdate = true;
        return t;
      });
      const arr = groundSurfaces(levelNow().px);
      const turn = (dS.secondTurnDeg * Math.PI) / 180, c2 = Math.cos(turn) / dS.secondScale, s2 = Math.sin(turn) / dS.secondScale;
      const lights = hs ? new THREE.Vector3(...hs.light).normalize() : new THREE.Vector3(0, 1, 0);
      const ch = ['r', 'g', 'b', 'a'], f = (x) => Number(x).toFixed(5);
      /* two layers averaged are flatter than either: the difference is scaled back up by the drop in its spread, so high is no fainter than normal */
      const sw = dS.secondWeight == null ? 0.5 : dS.secondWeight;
      let lay = '';
      covers.forEach((cv, k) => {
        if (!cv.surface) return;
        const tile = f(1 / cv.surface.tileM), w = `gs${k >> 2}.${ch[k & 3]}`;
        lay += `gDet += ${w} * texture(uGDetail, vec3(gp * ${tile}, ${k}.0)).rgb; gW += ${w};\n`;
        if (scales > 1) lay += `gDet2 += ${w} * texture(uGDetail, vec3(gq * ${tile}, ${k}.0)).rgb;\n`;
      });
      const m = new THREE.MeshLambertMaterial({ map: tex });
      m.onBeforeCompile = (sh) => {
        Object.assign(sh.uniforms, {
          uGDetail: { value: arr }, uGHalf: { value: half },
          uGFade: { value: new THREE.Vector3(dS.fade[0], dS.fade[1], dS.strength) },
          uGHatch: { value: new THREE.Vector4(hs ? hs.fromDeg : 90, hs ? hs.fullDeg : 91, hs ? hs.spacing : 1, hs ? hs.strength : 0) },
          uGHatchW: { value: hs ? hs.width : 0 }, uGLight: { value: lights },
          uGSoot: { value: new THREE.Color(W().sky.night) },
        });
        splats.forEach((t, i) => { sh.uniforms[`uGSplat${i}`] = { value: t }; });
        sh.vertexShader = sh.vertexShader
          .replace('#include <common>', '#include <common>\nvarying vec3 vGLocal; varying vec3 vGNormal; varying float vGDepth;')
          .replace('#include <project_vertex>', '#include <project_vertex>\nvGLocal = position; vGNormal = normalize(objectNormal); vGDepth = -mvPosition.z;');
        sh.fragmentShader = sh.fragmentShader
          .replace('#include <common>', `#include <common>
varying vec3 vGLocal; varying vec3 vGNormal; varying float vGDepth;
uniform highp sampler2DArray uGDetail; uniform float uGHalf; uniform vec3 uGFade; uniform vec4 uGHatch; uniform float uGHatchW; uniform vec3 uGLight; uniform vec3 uGSoot;
${splats.map((_, i) => `uniform sampler2D uGSplat${i};`).join(' ')}`)
          .replace('#include <map_fragment>', `#include <map_fragment>
{
  vec2 gp = vGLocal.xz, gsUv = (gp + uGHalf) / (2.0 * uGHalf);
  vec2 gq = vec2(${f(c2)} * gp.x - ${f(s2)} * gp.y, ${f(s2)} * gp.x + ${f(c2)} * gp.y);
  ${splats.map((_, i) => `vec4 gs${i} = texture2D(uGSplat${i}, gsUv);`).join(' ')}
  vec3 gDet = vec3(0.0), gDet2 = vec3(0.0); float gW = 0.0;
  ${lay}
  gDet = gW > 0.001 ? gDet / gW * 2.0 : vec3(1.0);
  ${scales > 1 ? `gDet = 1.0 + (mix(gDet, gW > 0.001 ? gDet2 / gW * 2.0 : vec3(1.0), ${f(sw)}) - 1.0) * ${f(1 / Math.hypot(1 - sw, sw))};` : ''}
  float gFade = (1.0 - smoothstep(uGFade.x, uGFade.y, vGDepth)) * uGFade.z;
  diffuseColor.rgb *= mix(vec3(1.0), gDet, gFade);
  vec3 gn = normalize(vGNormal);
  float gSlope = degrees(acos(clamp(gn.y, -1.0, 1.0)));
  float gSteep = smoothstep(uGHatch.x, uGHatch.y, gSlope) * (1.0 - 0.5 * clamp(dot(gn, uGLight), 0.0, 1.0));
  float gt = (gp.x + gp.y) / uGHatch.z, gfw = fwidth(gt), gd = min(fract(gt), 1.0 - fract(gt));
  float gInk = (1.0 - smoothstep(uGHatchW - gfw, uGHatchW + gfw, gd)) * clamp(1.5 - gfw * 6.0, 0.0, 1.0);
  diffuseColor.rgb = mix(diffuseColor.rgb, uGSoot, gInk * gSteep * uGHatch.w);
}`);
      };
      m.customProgramCacheKey = () => `ground|${scales}|${K}|${splats.length}|${lay.length}`;
      return m;
    }
    let grain = null;
    /** A tileable brush grain, 6 stage metres a tile: soft blots and short strokes, so the ground underfoot is not a smear. */
    function grainTexture() {
      if (grain) return grain;
      const n = 256, px = new Uint8Array(n * n * 4);
      const h = (x, y) => { let v = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return v - Math.floor(v); };
      const vn = (x, y, f) => { const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf); const H2 = (a, b) => h(((a % f) + f) % f, ((b % f) + f) % f); return H2(xi, yi) * (1 - u) * (1 - v) + H2(xi + 1, yi) * u * (1 - v) + H2(xi, yi + 1) * (1 - u) * v + H2(xi + 1, yi + 1) * u * v; };
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
        const v = 0.55 * vn(x / 16, y / 16, 16) + 0.3 * vn(x / 6.4, y / 6.4, 40) + 0.15 * vn(x / 2.56, y / 2.56, 100);
        const stroke = h(Math.floor(x / 5), Math.floor(y / 7)) > 0.9 && ((x + Math.floor(y / 7) * 3) % 5) === 1 ? 0.1 : 0;
        const g = Math.max(0, Math.min(255, 255 * (0.78 + (v - 0.5) * 0.35 - stroke)));
        const o = (y * n + x) * 4; px[o] = px[o + 1] = px[o + 2] = g; px[o + 3] = 255;
      }
      grain = new THREE.DataTexture(px, n, n, THREE.RGBAFormat);
      grain.wrapS = grain.wrapT = THREE.RepeatWrapping; grain.magFilter = THREE.LinearFilter; grain.minFilter = THREE.LinearMipmapLinearFilter; grain.generateMipmaps = true; grain.needsUpdate = true;
      return grain;
    }

    /** The hex grid, drawn on the ground at read time and never into it. */
    let edges = null; // the hexes' outline on the ground, put away while you are out in the fishing boat
    function hexLines(centres) {
      const pts = [];
      for (const c of centres) for (let k = 0; k < 6; k++) {
        const a0 = (k * Math.PI) / 3, a1 = ((k + 1) * Math.PI) / 3;
        for (let s2 = 0; s2 < 12; s2++) {
          const f0 = s2 / 12, f1 = (s2 + 1) / 12;
          const p0 = { x: c.x + R * (Math.cos(a0) * (1 - f0) + Math.cos(a1) * f0), z: c.z + R * (Math.sin(a0) * (1 - f0) + Math.sin(a1) * f0) };
          const p1 = { x: c.x + R * (Math.cos(a0) * (1 - f1) + Math.cos(a1) * f1), z: c.z + R * (Math.sin(a0) * (1 - f1) + Math.sin(a1) * f1) };
          pts.push(p0.x, H(p0.x, p0.z) + 0.08, p0.z, p1.x, H(p1.x, p1.z) + 0.08, p1.z);
        }
      }
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
      return new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: W().sky.night, transparent: true, opacity: 0.35 }));
    }
    /**
     * A strip laid on the ground: the road. With a surface (components.json
     * world.road.surface) it is a cart track drawn by docs/js/surfaces.js on a
     * strip `spread` times the road's width, fraying into the ground at its
     * edges; the repeat runs along the road at the strip's own width, so a
     * texel is square. Without one it is the flat wash it always was.
     */
    function drape(width, fromZ, toZ, colour, surface) {
      const real = surface && groundKit();
      if (real) {
        const len0 = Math.abs(toZ - fromZ), k0 = Math.max(2, Math.round(len0)), pts = Array.from({ length: k0 + 1 }, (_, i) => ({ x: 0, z: fromZ + ((toZ - fromZ) * i) / k0 }));
        return realWay([pts], width, surface, 0.12);
      }
      const wide = surface ? width * (surface.spread || 1) : width, len = Math.abs(toZ - fromZ);
      const n = Math.max(2, Math.round(len / 1));
      const geo = new THREE.PlaneGeometry(wide, len, surface ? 6 : 2, n);
      geo.rotateX(-Math.PI / 2); geo.translate(0, 0, (fromZ + toZ) / 2);
      const pos = geo.attributes.position;
      for (let i = 0; i < pos.count; i++) pos.setY(i, H(pos.getX(i), pos.getZ(i)) + 0.12);
      geo.computeVertexNormals();
      const tx = surface && global.Surfaces ? roadSurface(surface, colour, wide) : null;
      if (tx) {
        /* along the road at the strip's own width; and both ends fade out over `fadeEnds` of a width, so the track starts in the grass, not at a ruled line */
        const uv = geo.attributes.uv, a = new Float32Array(pos.count * 4), fe = wide * (surface.fadeEnds || 1.5);
        for (let i = 0; i < uv.count; i++) {
          uv.setY(i, uv.getY(i) * (len / wide));
          const d = Math.min(Math.abs(pos.getZ(i) - fromZ), Math.abs(pos.getZ(i) - toZ));
          a[i * 4] = a[i * 4 + 1] = a[i * 4 + 2] = 1; a[i * 4 + 3] = Math.min(1, d / fe);
        }
        geo.setAttribute('color', new THREE.BufferAttribute(a, 4));
      }
      return new THREE.Mesh(geo, new THREE.MeshLambertMaterial(tx
        ? { map: tx, vertexColors: true, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }
        : { color: colour, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }));
    }

    /** A road or a lane as trodden earth on the real ground: ruts, a grassed spine, sides that fray into what is under them. */
    function realWay(lines, width, surface, lift, Hof) {
      const real = groundKit(), GF = global.GroundForm, wide = width * (surface.spread || 1) * 1.15;
      const mesh = new THREE.Mesh(GF.strip(THREE, lines, wide, Hof || H, { lift, ends: wide * (surface.fadeEnds || 1.5) }), GF.way(THREE, real, { wide, ruts: surface.ruts, rutWidth: surface.rutWidth, spine: surface.spine !== false }));
      mesh.receiveShadow = true; mesh.userData.ground = true; if (!Hof) waysLaid.push({ lines, wide });
      return mesh;
    }

    /* ---- what grows (data/flora.json, docs/js/flora.js) */
    const FK = () => D.raw.components.world.flora;
    /** Where the place on view is on the Earth, for picking its plants: its latitude and longitude, or the middle of nowhere in particular. */
    const whereHere = () => earthOf(at) || { lat: null, lon: null };
    /** The ground cover at a point: the satellite's, or on the flat hexes the cover of that hex's terrain (ground.json boardCover). */
    function coverHere(x, z) {
      if (ground) return (ground.covers[ground.coverAt(x, z)] || {}).id;
      const host = middle() !== undefined ? t.seats[middle()].town : town();
      const around = [...host.terrain, ...host.waters], bc = groundSpec().boardCover || {};
      let k = null, best = Math.hypot(x, z);
      for (let n = 0; n < 6; n++) { const c = centreOf(n), d = Math.hypot(x - c.x, z - c.z); if (d < best) { best = d; k = n; } }
      if (best > R) return null;
      const tid = k === null ? host.terrain[0] : around[k % around.length];
      const tr = (D.raw.terrain.terrains || []).find((x2) => x2.id === tid);
      return tr ? bc[tr.code] : null;
    }
    /** A real height in metres at a stage point, for the montane zones; 0 on the flat hexes. */
    const realHeightHere = (x, z) => (ground ? (H(x, z) * groundSpec().stage.realMetresPerStageMetre) / groundSpec().stage.verticalExaggeration + ground.base : 0);
    const plotCentres = () => [centreOf(null), ...besideYou().map((_, k) => centreOf(k + 1))];
    const floraMeshes = new Map();
    let florasAt = null;   // the place and detail level whose plants floraMeshes holds: another's are let go
    /** The land's own plants round the place on view: scattered once per place and detail level, kept, and stood up again on every refresh. */
    function wildPlants() {
      if (!FLR) return null;
      const season = FLR.seasonOf(t.round, whereHere().lat), key = `${at}|${ground ? ground.bearing : 'flat'}|${besideYou().length}|${detailLevel}|${season ? season.id : ''}|${station ? 'station' : ''}|${fieldKey()}|${castleKey()}`;
      if (floraMeshes.has(key)) return floraMeshes.get(key);
      const k = FK(), plots = plotCentres();
      const list = FLR.scatter({
        where: whereHere(), level: detailLevel, coverAt: coverHere, realHeight: realHeightHere,
        clear: (x, z) => plots.some((c) => Math.hypot(x - c.x, z - c.z) < k.keepClear.plot * R) || offCastle(x, z) < w.castle.site.clearM - w.castle.site.padHalfM || (mazeAt && offMaze(x, z) < w.labyrinth.site.clearM - w.labyrinth.site.padHalfM) || (ruinAt && (offRuin(x, z) < w.ruin.site.clearM || onRuinWay(x, z))) || (lostAt && (offLost(x, z) < w.clockwork.site.clearM || onLostWay(x, z))) || onStation(x, z, k.keepClear.road) || (Math.abs(x) < k.keepClear.road && z < R * 0.2) ||
          fields.some((f) => [f.mast, f.hangar].some((p) => p && global.Airfield.outside(p.room, x, z) < 2)) || Math.hypot(x - stallAt.x, z - stallAt.z) < 6 || Math.hypot(x - signAt.x, z - signAt.z) < 4,
      }).map((p) => ({ ...p, y: H(p.x, p.z) - 0.05 }));
      if (ruinAt && w.ruin.birch) { const B = w.ruin.birch, sp = D.raw.flora.species.find((x) => x.id === B.sp), q = ruinSpot(...B.at); if (sp) list.push({ sp, x: q.x, z: q.z, y: ruinAt.level, h: B.heightM, turn: 1.1, shade: 0 }); }   // the one tree that has moved in
      if (lostAt) list.push(...lostWoods());
      const g = FLR.plant(THREE, list, floraU, season, detailLevel);
      if (global.FloraForm) global.FloraForm.settle();
      g.userData.count = list.length; g.userData.list = list;
      floraMeshes.set(key, g);
      return g;
    }
    /** Where the groves of a town's own wood stand, a grove a tree token: outside its plot, away from the middle of the place, a camp's woods either side. */
    function grovesOf(tw, c) {
      const gv = FK().grove, out = Math.hypot(c.x, c.z) < 1 ? roadAngle + Math.PI : Math.atan2(c.z, c.x), span = (gv.arcDeg * Math.PI) / 180, list = [];
      const lay = (w, radius, centre, arc) => w.slots.forEach((st, slot) => { const a = centre + arc * ((slot + 0.5) / w.slots.length - 0.5); list.push({ w, st, slot, x: c.x + Math.cos(a) * radius * R, z: c.z + Math.sin(a) * radius * R }); });
      const woods = tw.woods || [];
      woods.filter((w) => !w.camp && !w.planted).forEach((w, n) => lay(w, gv.radius + n * 0.22, out, span));
      /* one you planted (docs/js/botany.js) stands on your open grass, to one side */
      woods.filter((w) => w.planted).forEach((w, n) => lay(w, gv.plantedRadius, out + (n % 2 ? -1 : 1) * gv.plantedAt, gv.plantedArc));
      woods.filter((w) => w.camp).forEach((w, n) => lay(w, gv.campRadius, out + (n % 2 ? -1 : 1) * span * (0.75 + 0.5 * Math.floor(n / 2)), span * 0.8));
      /* a grove that would stand on the castle's ground stands nearer its town instead */
      if (castleAt) for (const g of list) for (let k = 0; k < 40 && offCastle(g.x, g.z) < gv.spread + 1; k++) { g.x += (c.x - g.x) * 0.03; g.z += (c.z - g.z) * 0.03; }
      if (mazeAt) for (const g of list) for (let k = 0; k < 40 && offMaze(g.x, g.z) < gv.spread + 1; k++) { g.x += (c.x - g.x) * 0.03; g.z += (c.z - g.z) * 0.03; }
      if (ruinAt) for (const g of list) for (let k = 0; k < 40 && offRuin(g.x, g.z) < gv.spread + 1; k++) { g.x += (c.x - g.x) * 0.03; g.z += (c.z - g.z) * 0.03; }
      if (lostAt) for (const g of list) for (let k = 0; k < 40 && offLost(g.x, g.z) < gv.spread + 1; k++) { g.x += (c.x - g.x) * 0.03; g.z += (c.z - g.z) * 0.03; }
      return list;
    }
    /**
     * A town's own wood and weeds, read off the rules: one grove for every tree
     * token (grown, a sapling coming up, or stumps), and one patch for every
     * weed. Your own can be walked up to: a grove is felled, a patch pulled.
     */
    function townPlants(i, c, usable) {
      if (!FLR) return;
      const tw = t.seats[i].town, k = FK(), gv = k.grove, where = whereHere(), items = [];
      const rounds = (((D.raw.flora.zones || []).find((z) => z.id === tw.zone)) || {}).saplingRounds || 3;
      const planted = (id) => (id ? D.raw.flora.species.find((x) => x.id === id) : null);
      const proxy = (x, z, r, data) => {
        const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, 3.2, 8), new THREE.MeshBasicMaterial({ visible: false }));
        m.position.set(x, H(x, z) + 1.6, z); m.userData = usable ? data : { kind: 'theirs', seat: i, label: data.label };
        stage.add(m); picks.push(m);
      };
      for (const { w, st, slot, x: cx, z: cz } of grovesOf(tw, c)) {
          let first = null;
          for (let j = 0; j < gv.trees; j++) {
            const ja = (j / gv.trees) * Math.PI * 2 + slot, jr = j ? gv.spread : gv.spread * 0.25;
            const x = cx + Math.cos(ja) * jr * 0.6, z = cz + Math.sin(ja) * jr * 0.6;
            const sp = (w.planted && planted(w.planted[slot] || w.planted.find(Boolean))) || FLR.pick(where, 'forest', 'tree', FLR.hash(cx, cz, j + 11));
            if (!sp) continue;
            if (!first) first = sp;
            if (w.planted && st < 0) break;   // room in a wood you planted (docs/js/botany.js): nothing was felled there
            const grow = st === 0 ? 1 : st > 0 ? k.sapling.from + (k.sapling.to - k.sapling.from) * (1 - st / rounds) : 0;
            items.push({ sp, x, y: H(x, z) - 0.05, z, h: FLR.stageHeight(sp) * (0.85 + 0.3 * FLR.hash(x, z, 3)), turn: FLR.hash(x, z, 4) * 6.28, shade: (FLR.hash(x, z, 5) - 0.5) * 0.1, grow, stump: st < 0 });
          }
          const what = w.planted && st < 0 ? 'room for a tree' : st === 0 ? 'a grown tree' : st > 0 ? `a sapling, ${st} round${st === 1 ? '' : 's'} to grow` : 'a felled tree';
          const sp2 = spots.get(i); if (sp2) sp2.grove[`${w.uid}|${slot}`] = { x: cx, z: cz };
          proxy(cx, cz, gv.spread, { kind: 'tree', seat: i, wood: w.uid, slot, state: st, species: first && first.name, learn: first && first.learn, label: `${t.seats[i].name === me().name ? 'Your' : `${t.seats[i].name}'s`} wood: ${what}` });
      }
      /* the shrubs you planted (docs/js/botany.js, P-119): a short hedge of each, outside the plot */
      ((t.seats[i].botany || {}).planted || []).filter((p) => p.alive && planted(p.id) && planted(p.id).kind === 'shrub').forEach((p, n) => {
        const sp = planted(p.id), a = roadAngle + 2.2 + n * 0.62, r = R * (k.weeds.ring[1] + 0.08), step = Math.max(1.2, FLR.stageHeight(sp) * 0.8);
        for (let j = -2; j <= 2; j++) { const x = c.x + Math.cos(a) * r - Math.sin(a) * j * step, z = c.z + Math.sin(a) * r + Math.cos(a) * j * step; items.push({ sp, x, y: H(x, z) - 0.04, z, h: FLR.stageHeight(sp) * (0.85 + 0.3 * FLR.hash(x, z, 3)), turn: FLR.hash(x, z, 4) * 6.28, shade: 0 }); }
      });
      /* the weeds: a patch for each, between the buildings and the sites */
      const wk = k.weeds;
      for (let n = 0; n < (tw.weeds || 0); n++) {
        const a = roadAngle + 0.6 + n * 2.39996, r = R * (wk.ring[0] + (wk.ring[1] - wk.ring[0]) * FLR.hash(n, i, 9));
        const px = c.x + Math.cos(a) * r, pz = c.z + Math.sin(a) * r;
        for (let j = 0; j < wk.tufts; j++) {
          const ja = j * 2.4 + n, jr = wk.spread * Math.sqrt((j + 0.5) / wk.tufts);
          const x = px + Math.cos(ja) * jr, z = pz + Math.sin(ja) * jr;
          const sp = FLR.pick(where, 'meadow', 'weed', FLR.hash(x, z, 13));
          if (sp) items.push({ sp, x, y: H(x, z) - 0.02, z, h: FLR.stageHeight(sp) * (0.8 + 0.4 * FLR.hash(x, z, 14)), turn: ja, shade: 0 });
        }
        const one = FLR.pick(where, 'meadow', 'weed', FLR.hash(px, pz, 13));
        const sp3 = spots.get(i); if (sp3) sp3.weeds.push({ x: px, z: pz });
        proxy(px, pz, wk.spread, { kind: 'weeds', seat: i, species: one && one.name, learn: one && one.learn, label: `${UI.plural(tw.weeds, 'weed')} on the town's ground` });
      }
      if (items.length) stage.add(FLR.plant(THREE, items, floraU, FLR.seasonOf(t.round, where.lat), detailLevel));
    }

    /**
     * The things a town's jobs on the land are done to (GOOD-TO-GREAT 2.2): one
     * mark for each that its ground allows (GroundWork.marksOf), at the same place
     * every day, the landing where the water is. Your own open their jobs.
     */
    const GW = global.GroundWork || null;
    function groundMarks(i, c, tw, usable, mine) {
      const G = D.raw.components.townLife.ground;
      for (const m of GW.marksOf(D, E, tw)) {
        /* the landing goes where the water is, however far; a town with water beside it and none in view stands none */
        let at = m.mark === 'water' ? waterNear(c, 0.4, w.walkRadii - 0.2) : null;
        if (m.mark === 'water' && !at) continue;
        /* the rest at their own angle, stepped round until clear of the buildings, the sites, the fields, the road and each other */
        const clear = (p) => mine.taken.every((q) => Math.hypot(p.x - q.x, p.z - q.z) > (q.r || 4) + G.spreadM) && Math.hypot(p.x - stallAt.x, p.z - stallAt.z) > 8 && !(Math.abs(p.x) < w.road.width + G.spreadM && p.z < c.z);
        for (let k = 0; !at && k < 48; k++) {
          const a = GW.angleOf(m.mark, roadAngle) + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * 0.13, r = R * (G.ring + (k > 24 ? 0.12 : 0));
          const p = { x: c.x + Math.cos(a) * r, z: c.z + Math.sin(a) * r };
          if (clear(p)) at = p;
        }
        if (!at) { const a = GW.angleOf(m.mark, roadAngle); at = { x: c.x + Math.cos(a) * R * G.ring, z: c.z + Math.sin(a) * R * G.ring }; }
        mine.ground[m.mark] = at; mine.taken.push({ ...at, r: G.spreadM });
        const g = GW.draw(THREE, G.marks[m.mark], G.spreadM, (i + 1) * 977 + m.mark.charCodeAt(0));
        g.position.set(at.x, H(at.x, at.z) - 0.02, at.z);
        g.lookAt(c.x, g.position.y, c.z);
        stage.add(g);
        const label = `${i === seat ? '' : `${t.seats[i].name}: `}${m.name}`, pk = new THREE.Mesh(new THREE.CylinderGeometry(G.pickM, G.pickM, 2.4, 8), new THREE.MeshBasicMaterial({ visible: false }));
        pk.position.set(at.x, H(at.x, at.z) + 1.2, at.z); pk.userData = usable ? { kind: 'ground', mark: m.mark, seat: i, label } : { kind: 'theirs', seat: i, label };
        stage.add(pk); picks.push(pk);
      }
    }
    /** The water nearest a point, between lo and hi hex radii out, a step back towards the land; null if there is none in reach. */
    function waterNear(c, lo, hi) {
      for (let r = lo; r <= hi + 1e-6; r += 0.05) {
        for (let k = 0; k < 36; k++) {
          const a = roadAngle + Math.PI + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * (Math.PI / 18);
          const x = c.x + Math.cos(a) * r * R, z = c.z + Math.sin(a) * r * R;
          if (coverHere(x, z) === 'water') return { x: x - Math.cos(a) * 1.5, z: z - Math.sin(a) * 1.5, a, water: true };
        }
      }
      return null;
    }

    /**
     * Where a boat floats: the nearest open water to a point - water all round the hull, not a puddle on the beach -
     * then `out` metres further off the land, stopping short of the far shore. Null when no water in reach holds one.
     * She lies clear of what the towns have stood at the water's edge (standing), unless there is no such water: then she lies where she would have.
     */
    function afloat(c, lo, hi, out, lengthM, others, beamM) {
      /* a sculpted ship asks for room to her own length first, and lies closer in where the water is too narrow for that */
      const least = D.raw.components.townLife.traffic.hullRoomM, room = Math.max(least, (lengthM || 0) / 2);
      const keep = standing(), span = lengthM || least * 2, clearOf = (things) => (q) => { const by = things.filter((o) => Math.hypot(o.x - q.x, o.z - q.z) < span * 0.7 + (o.r || 4)); return !by.length || !fouls(q, lies(q, lengthM, beamM, by).y, span, beamM, by); };
      /* clear of everything; or, with no such water, of all but the ways worn over the shallows; or, last, anywhere she floats */
      const tries = [clearOf(keep), clearOf(keep.filter((q) => !q.way)), null], first = (m, flat, any) => { for (const free of any ? tries : tries.slice(0, 2)) { const at = afloatIn(m, c, lo, hi, out, lengthM, others, false, flat, free); if (at) return at; } return null; };
      if (room > least) { const at = first(room, true); if (at) return at;
        /* a narrow river, a pond or a steep shore: at rest she takes the berth with the most of her in level water */
        if (!out) {
          const all = afloatIn(least, c, lo, hi, 0, lengthM, others, true), step = Math.max(1, all.length / 40); let best = null;
          for (let k = 0; k < all.length; k += step) { const q = all[Math.floor(k)], dry = lies(q, lengthM, beamM, keep).cost; if (!best || dry < best.dry - 0.5) best = { q, dry }; }
          if (best) return best.q;
        }
        const near = first(room, false, true); if (near) return near;
      }
      return first(least, false, true);
    }
    /**
     * What stands in this place that a boat must not lie on: every building, building site, field and mark of the land's jobs (the landing, dug ground,
     * loose stone) of every town on view, its woods, the stall, the signpost, the castle and the Labyrinth, and the roads and lanes (`way`). [{ x, z, r, way }]
     */
    function standing() {
      const list = [];
      for (const [i, sp] of spots) {
        for (const q of sp.taken) list.push(q.corner > q.r ? { ...q, r: q.corner } : q);
        if (FLR) for (const g of grovesOf(t.seats[i].town, sp.c)) list.push({ x: g.x, z: g.z, r: FK().grove.spread * 0.6 + 1.2 });
      }
      list.push({ ...stallAt, r: 4 }, { ...signAt, r: 2 });
      if (castleAt) list.push({ x: castleAt.x, z: castleAt.z, r: w.castle.site.padHalfM });
      if (mazeAt) list.push({ x: mazeAt.x, z: mazeAt.z, r: w.labyrinth.site.padHalfM });
      if (ruinAt) list.push({ x: ruinAt.box.x, z: ruinAt.box.z, r: w.ruin.site.halfM[0] });
      if (lostAt) list.push({ x: lostAt.box.x, z: lostAt.box.z, r: w.clockwork.site.halfM[0] });
      for (const { lines, wide } of waysLaid) for (const pts of lines) { let last = null; for (const q of pts) if (!last || Math.hypot(q.x - last.x, q.z - last.z) > 2) { list.push({ x: q.x, z: q.z, r: wide / 2, way: true }); last = q; } }
      return list;
    }
    /** How many of those a hull `L` long and `beam` wide would lie on at `p`, facing `y`: each measured from the line of her keel. */
    function fouls(p, y, L, beam, things) {
      const s = Math.sin(y), c = Math.cos(y), half = L / 2, wide = (beam || L * 0.3) / 2; let n = 0;
      for (const q of things) {
        const dx = q.x - p.x, dz = q.z - p.z, room = (q.r || 4) + wide; if (Math.abs(dx) > half + room || Math.abs(dz) > half + room) continue;
        const d = Math.max(-half, Math.min(half, dx * s + dz * c)); if (Math.hypot(dx - s * d, dz - c * d) < room) n += q.way ? 0.1 : 1;
      }
      return n;
    }
    function afloatIn(room, c, lo, hi, out, lengthM, others, every, flat, free) {
      const found = [];
      /* clear of every other boat's berth, by half the two of them and a little */
      const clear = (x, z) => !(others || []).some((b) => Math.hypot(b.x - x, b.z - z) < ((lengthM || 0) + b.lengthM) / 2 + 1.5);
      /* water you can see: a hex of the road your hero has not walked is laid over with blank parchment, and a boat never sails on that */
      const blank = roadKnown.filter((r) => !r.known).map((r) => roadCentre(r.step));
      const sea = (x, z) => coverHere(x, z) === 'water' && !blank.some((b) => Math.hypot(x - b.x, z - b.z) < R);
      /* the water is drawn on the ground, which climbs to the shore: `flat` asks for water level enough that none of it stands over her deck */
      const wet = (x, z) => { const h = H(x, z); for (let k = 0; k < 8; k++) { const px = x + Math.cos(k * Math.PI / 4) * room, pz = z + Math.sin(k * Math.PI / 4) * room; if (!sea(px, pz) || (flat && Math.abs(H(px, pz) - h) > UNLEVEL)) return false; } return sea(x, z); };
      for (let r = lo; r <= hi + 1e-6; r += 0.05) {
        for (let k = 0; k < 36; k++) {
          const a = roadAngle + Math.PI + (k % 2 ? 1 : -1) * Math.ceil(k / 2) * (Math.PI / 18), ux = Math.cos(a), uz = Math.sin(a);
          let x = c.x + ux * r * R, z = c.z + uz * r * R;
          if (!wet(x, z) || !clear(x, z) || (free && !free({ x, z, a, wet: sea }))) continue;
          for (let d = 1; d <= out && wet(x + ux, z + uz); d++) { x += ux; z += uz; }
          if (!every) return { x, z, a, wet: sea };
          found.push({ x, z, a, wet: sea });
        }
      }
      return every ? found : null;
    }
    /** How much the water may climb under a sculpted boat, in metres, before it is not level enough for her. */
    const UNLEVEL = 0.3;
    /**
     * The height a boat rides at: the water under its middle, or higher where the water climbs to the shore under
     * one side, so that the sea is never drawn over its deck.
     */
    function rides(x, z, yaw, L, beam) {
      const s = Math.sin(yaw), c = Math.cos(yaw), low = ground ? ground.seaY : -0.6; let top = -Infinity;
      if (L) for (const d of [-0.4, 0, 0.4]) for (const b of [-0.4, 0.4]) top = Math.max(top, H(x + s * d * L + c * b * beam, z + c * d * L - s * b * beam));
      return Math.max(H(x, z), low, top - UNLEVEL / 2);
    }
    /** The way a boat lies at rest at `p`: along the water, its whole length of it wet and clear of `things`, and side on to the town where there is a choice. */
    function lies(p, lengthM, beamM, things) {
      const L = (lengthM || 8) / 2, side = Math.atan2(-Math.sin(p.a), Math.cos(p.a)), h = H(p.x, p.z); let best = null;
      for (let k = 0; k < 24; k++) {
        const y = side + (k * Math.PI) / 12, s = Math.sin(y), c = Math.cos(y); let dry = 0;
        for (let d = -L - 1; d <= L + 1; d += 1) for (const w1 of [-2, 0, 2]) { const px = p.x + s * d + c * w1, pz = p.z + c * d - s * w1; if (!p.wet(px, pz)) dry++; else if (lengthM && Math.abs(H(px, pz) - h) > UNLEVEL) dry += 0.5; }
        const cost = dry + Math.abs(Math.sin(y - side)) * 0.5 + (things ? fouls(p, y, L * 2, beamM, things) * 6 : 0);
        if (!best || cost < best.cost - 1e-6) best = { y, cost };
      }
      return best;
    }

    /* Where a seat's things stand: one map per seat, filled by build(), read by spotOf(). */
    const SL = global.SceneLife || null;
    let spots = new Map();
    /* what holds the scene's birds (docs/js/scenelife.js): docks, harbours, moored ships, ripe fields; and visiting traders at the stall */
    let holders = [], atStall = 0;
    /* the buildings a smoke could rise from: a recipe that burns fuel is done there, or it is a kiln */
    const canSmoke = (id) => !!SL && (D.raw.recipes.recipes || []).some((r) => (r.site && (r.site.building === id || r.site.orBuilding === id)) && SL.burns(D, r.id));
    /* Every pasture standing, with its model, filled by build(): what each holds is drawn in it (standPens). */
    let penned = [];
    const penBuilding = () => (D.raw.husbandry && D.raw.husbandry.room.building) || 'pasture';

    function townAt(i, usable) {
      const k = hexOfSeat(i);
      if (k === undefined) return;
      const c = centreOf(k), tw = t.seats[i].town, mine = { building: {}, site: {}, hall: c, grove: {}, weeds: [], crop: [], ground: {}, taken: [], c, pile: null };
      spots.set(i, mine);
      heard.towns++;
      const place = (thing, at, data) => {
        const cut = stand(look(thing), { ...at, y: H(at.x, at.z) }, usable ? data : { kind: 'theirs', seat: i, label: thing.label, of: data }, at.toward || c);
        stage.add(cut.group); cut.pick.forEach(clumps); picks.push(...cut.pick);
        return cut;
      };
      const owner = i === seat ? '' : `${t.seats[i].name}: `;
      /* the buildings, round the middle, each given the room its model takes */
      const bs = tw.buildings, lives = SL ? SL.occupancy(D, tw) : {};
      const views = bs.map((b) => look({ kind: 'building', id: b.id, label: '' }));
      const spotsOf = layout(c, views);
      treadDoors(c, views, spotsOf);
      if (station && Math.hypot(c.x, c.z) < 1) for (let z = station.endZ; z > -R * 1.6; z -= 3) mine.taken.push({ x: station.trackX, z, r: w.station.trackHalfM });
      bs.forEach((b, n) => {
        const at = spotsOf[n];
        if (!mine.building[b.id]) mine.building[b.id] = at;
        if (b.id === 'town-hall') mine.hall = at;
        { const wide = widthOf(look({ kind: 'building', id: b.id, label: '' })); mine.taken.push({ ...at, r: wide / 2 + 2, corner: wide * 0.66 + 1 }); }   // `corner`: how far a boat keeps off, by the corners of a big one (standing)
        const first = mine.building[b.id] === at, key = first ? `${i}:${b.id}` : null;
        heard.buildings.push({ id: b.id, x: at.x, z: at.z, key, worked: !!(SL && SL.jobBuildings(D).has(b.id)) });
        const cut = place({ kind: 'building', id: b.id, label: owner + D.name('building', b.id) }, at, { kind: 'building', id: b.id, uid: b.uid });
        if (life) {
          /* smoke from the chimney of a building that burns fuel while it works; lit windows where somebody lives */
          if (first && canSmoke(b.id)) {
            const bo = modelOf(b.id).bounds, ca = D.raw.components.townLife.life.smoke.chimneyAt;
            cut.group.updateMatrixWorld(true);
            life.smokeAt(key, cut.group.localToWorld(new THREE.Vector3(bo.x0 + (bo.x1 - bo.x0) * ca[0], bo.top * ca[1], (bo.z0 + bo.z1) / 2)), b.id, detailLevel);
          }
          if (lives[b.uid]) life.windowsOf(`${i}:${b.uid}`, cut.group);
          if (SL.birdsHeldBy(D, b.id)) holders.push({ kind: 'building', id: b.id, x: at.x, z: at.z });
        }
        if (i === seat) roofs.push({ id: b.id, group: cut.group });
        if (b.id === penBuilding()) penned.push({ seat: i, uid: b.uid, group: cut.group });
      });
      /* the sites, further out, faint until finished */
      tw.sites.forEach((x, n) => {
        const at = clearOfStation(c, ringAt(c, w.ring.sites, n, tw.sites.length, 0.5), w.station.roomM);
        mine.site[x.uid] = at; mine.taken.push({ ...at, r: 6 });
        place({ kind: 'site', id: x.id, points: x.points, need: x.need, label: `${owner}${D.name('building', x.id)} ${x.points}/${x.need}${x.repair ? ' (repair)' : ''}`, raid: !!x.raid, smoke: !!x.raid && t.round - x.raid < w.raids.damage.smokeDays }, at, { kind: 'site', id: x.id, uid: x.uid });
      });
      /* the crops, close in */
      const crops = tw.pending.filter((p) => p.kind === 'crop');
      crops.forEach((x, n) => { const at = clearOfStation(c, ringAt(c, w.ring.crops, n, crops.length, 0.6), 2); if (life && x.roundsLeft <= 0) holders.push({ kind: 'ripe', ...at }); mine.crop.push({ id: x.crop, ...at }); mine.taken.push({ ...at, r: 4 }); place({ kind: 'crop', id: x.crop, crop: x, label: `${D.name('commodity', x.crop)}: ${x.roundsLeft <= 0 ? 'ripe' : `${x.roundsLeft} to go`}` }, at, { kind: 'crop', id: x.crop }); });
      /* the town's own wood and weeds, as the rules count them */
      townPlants(i, c, usable);
      /* the things its jobs on the land are done to (docs/js/groundwork.js, 2.2) */
      if (GW) groundMarks(i, c, tw, usable, mine);
      /* its stock, in piles round the middle (docs/js/townlife.js) */
      if (TLF) { const p = TLF.piles(THREE, tw, { c, R, roadAngle, H }); stage.add(p.group); mine.pile = p.spotOf; }
      /* and its workers, as the table has them now */
      if (crew) crew.sync(i, tw, placeOf(i));
      /* its livestock is heard at its pasture, or its farm, or its hall (data/sound.json) */
      const pen = mine.building.pasture || mine.building.farm || mine.hall;
      heard.herds.push({ seat: i, x: pen.x, z: pen.z });
    }

    /**
     * Where seat i's workers go for a move, and how they stand there: a step
     * short of the thing, towards the middle of its hex, spread side by side.
     */
    function placeOf(i) {
      const sp = spots.get(i);
      const stand = (spot, k, n) => {
        const at = spot || sp.hall, c = sp.c, dx = c.x - at.x, dz = c.z - at.z, d = Math.hypot(dx, dz) || 1;
        const back = at === sp.hall || at === stallAt ? 4.5 : 2.6, side = (k - ((n || 1) - 1) / 2) * 1.1;
        return { x: at.x + (dx / d) * back + (-dz / d) * side, z: at.z + (dz / d) * back + (dx / d) * side };
      };
      /** Is the straight way from one place to another clear of the town's buildings, sites and crops? */
      const clear = (from, to) => !sp.taken.some((o) => {
        const dx = to.x - from.x, dz = to.z - from.z, l = dx * dx + dz * dz, k = l ? Math.max(0, Math.min(1, ((o.x - from.x) * dx + (o.z - from.z) * dz) / l)) : 0;
        return Math.hypot(from.x + dx * k - o.x, from.z + dz * k - o.z) < Math.max(o.r, o.corner || 0);
      });
      return { hall: sp.hall, middle: sp.c, clear, stall: stallAt, stand, spotOf: (a) => spotOf(i, a), pileOf: (id) => (sp.pile ? sp.pile(id) : sp.hall) };
    }

    /**
     * Where seat i would go to make move `a`: the building a job is done at,
     * the site it works, the stall it trades at, or its town hall. Only for
     * seats whose towns are drawn; null for one out of sight.
     */
    function spotOf(i, a) {
      const sp = spots.get(i);
      if (!sp) return null;
      if (!a) return sp.hall;
      if (a.kind === 'buy' || a.kind === 'sell' || a.kind === 'buy-tool') return stallAt;
      if (a.kind === 'work') return sp.site[a.site] || sp.hall;
      if (a.kind === 'job') {
        const r = D.byId.recipe.get(a.id);
        /* a tree felled, weeds pulled, a crop sown or cut: where it stands */
        if (a.wood !== undefined && sp.grove[`${a.wood}|${a.slot}`]) return sp.grove[`${a.wood}|${a.slot}`];
        if (r && r.wood && Object.keys(sp.grove).length) return Object.values(sp.grove)[0];
        if (r && r.weeds && sp.weeds.length) return sp.weeds[0];
        /* a job on the land with its own mark: at the mark (docs/js/groundwork.js) */
        if (r && r.mark && sp.ground[r.mark]) return sp.ground[r.mark];
        if (r && (r.cropStage || (r.site && r.site.ripeCrop)) && sp.crop.length) { const cr = sp.crop.find((x) => x.id === (r.cropStage || r.site.ripeCrop)); return cr || sp.crop[0]; }
        const at = r && r.site && (sp.building[r.site.building] || sp.building[r.site.orBuilding]);
        if (at) return at;
        /* a job on the land: out in the hex, the same place for the same job, clear of the road */
        if (r && r.site && r.site.terrain) {
          let h = 0; for (const ch of r.id) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
          const a2 = roadAngle + 0.7 + ((h % 1000) / 1000) * (Math.PI * 2 - 1.4);
          return { x: sp.c.x + Math.cos(a2) * R * 0.72, z: sp.c.z + Math.sin(a2) * R * 0.72 };
        }
        return sp.hall;
      }
      if (a.kind === 'found') { const x = (t.seats[i].town.sites || []).slice(-1)[0]; return (x && sp.site[x.uid]) || sp.hall; }
      return sp.hall;
    }

    /**
     * Where things stand round a middle: rings outwards from world.ring.buildings,
     * each thing given the arc its own width needs, leaving the road clear - the
     * way a town grows out from its first buildings.
     */
    function layout(c, views) {
      const out = [], gap = 0.35, main = station && Math.hypot(c.x, c.z) < 1;
      /* the station has its own place beside the road, and every ring stops short of it */
      const own = main ? views.findIndex((v) => v.id === stationId) : -1;
      const spans = new Map();
      const spanAt = (r) => {
        if (own < 0) return Math.PI * 2 - 2 * gap;
        if (!spans.has(r)) { let s = Math.PI * 2 - 2 * gap; while (s > Math.PI && onStation(Math.cos(roadAngle + gap + s) * r, Math.sin(roadAngle + gap + s) * r, w.station.ringRoomM)) s -= 0.02; spans.set(r, s); }
        return spans.get(r);
      };
      let r = R * w.ring.buildings, used = 0, ids = [];
      const rows = [];
      for (let n = 0; n < views.length; n++) {
        if (n === own) continue;
        const need = widthOf(views[n]) + 2;
        if (used + need > spanAt(r) * r && used > 0) { rows.push({ r, ids, used }); r += R * 0.36; used = 0; ids = []; }
        used += need; ids.push(n);
      }
      rows.push({ r, ids, used });
      for (const row of rows) {
        const spare = (spanAt(row.r) * row.r - row.used) / Math.max(1, row.ids.length);
        let arc = spare / 2;
        for (const n of row.ids) {
          const need = widthOf(views[n]) + 2, a = roadAngle + gap + (arc + need / 2) / row.r;
          out[n] = { x: c.x + Math.cos(a) * row.r, z: c.z + Math.sin(a) * row.r };
          arc += need + spare;
        }
      }
      if (own >= 0) { const p = station.depot; out[own] = { x: p.x, z: p.z, toward: { x: p.x, z: p.z + 10 } }; rows.push({ ids: [own] }); }
      out.rows = rows.map((row) => row.ids);
      return out;
    }

    /*
     * The ways people have worn between the buildings (components.json
     * world.paths, docs/js/townlife.js paths): looks only. Every town placed
     * leaves its door steps here, ring by ring; once all are stood, the lanes
     * and links are laid as worn earth, one mesh a kind.
     */
    let trodden = [];
    function treadDoors(c, views, where) {
      const P = w.paths;
      if (!P || !global.TownLife || !global.TownLife.paths) return;
      const door = (n) => {
        const p = where[n], q = p.toward || c, dx = q.x - p.x, dz = q.z - p.z, d = Math.hypot(dx, dz) || 1, k = widthOf(views[n]) / 2 + P.doorStepM;
        return { x: p.x + (dx / d) * k, z: p.z + (dz / d) * k };
      };
      const rows = (where.rows || [where.map((_, n) => n)]).map((row) => row.map(door));
      trodden.push({ c, onRoad: Math.hypot(c.x, c.z) < 1, rows });
    }
    /** A strip of worn ground along a polyline, draped on the land, its ends fading into the grass; pushed into `into`. */
    function ribbon(into, pts, width, surface) {
      const wide = width * ((surface && surface.spread) || 1), fe = wide * ((surface && surface.fadeEnds) || 1);
      let total = 0;
      const along = pts.map((p, i) => (i ? (total += Math.hypot(p.x - pts[i - 1].x, p.z - pts[i - 1].z)) : 0));
      const base = into.pos.length / 3;
      for (let i = 0; i < pts.length; i++) {
        const a = pts[Math.max(0, i - 1)], b = pts[Math.min(pts.length - 1, i + 1)], L = Math.hypot(b.x - a.x, b.z - a.z) || 1;
        const nx = -(b.z - a.z) / L, nz = (b.x - a.x) / L, fade = Math.min(1, Math.min(along[i], total - along[i]) / fe);
        for (const u of [0, 0.5, 1]) {
          const x = pts[i].x + nx * wide * (u - 0.5), z = pts[i].z + nz * wide * (u - 0.5);
          into.pos.push(x, H(x, z) + 0.1, z); into.uv.push(u, along[i] / wide); into.col.push(1, 1, 1, fade);
        }
        if (i) for (const c of [0, 1]) { const q = base + (i - 1) * 3 + c, r = base + i * 3 + c; into.idx.push(q, q + 1, r, q + 1, r + 1, r); }
      }
    }
    function standPaths() {
      const P = w.paths;
      if (!P || !trodden.length || !global.TownLife || !global.TownLife.paths) return null;
      const flat = (P.flatAt || []).includes(detailLevel);
      const ways = global.TownLife.paths(trodden, { half: (w.road.width * ((w.road.surface && w.road.surface.spread) || 1)) / 2, top: R * 0.1 }, { step: flat ? P.flatStepM : P.stepM, wobble: P.wobble });
      const g = new THREE.Group();
      for (const kind of ['lane', 'link']) {
        const spec = P[kind], list = ways.filter((x) => x.kind === kind);
        if (!spec || !list.length) continue;
        g.add(wornWay(list, spec, flat));
      }
      return g;
    }
    /** Worn ways as one mesh: every polyline of `list` as a strip of `spec`'s width and surface. */
    function wornWay(list, spec, flat) {
      if (spec.surface && groundKit()) return realWay(list.map((x) => x.pts), spec.width, spec.surface, 0.1);
      const into = { pos: [], uv: [], col: [], idx: [] };
      for (const x of list) ribbon(into, x.pts, spec.width, spec.surface);
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.Float32BufferAttribute(into.pos, 3));
      geo.setAttribute('uv', new THREE.Float32BufferAttribute(into.uv, 2));
      geo.setAttribute('color', new THREE.Float32BufferAttribute(into.col, 4));
      geo.setIndex(into.idx);
      geo.computeVertexNormals();
      const wide = spec.width * ((spec.surface && spec.surface.spread) || 1);
      const tx = !flat && spec.surface && global.Surfaces ? roadSurface(spec.surface, w.road.colour, wide) : null;
      const mat = new THREE.MeshLambertMaterial(Object.assign({ vertexColors: true, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 }, tx ? { map: tx } : { color: w.road.colour }));
      const mesh = new THREE.Mesh(geo, mat);
      mesh.receiveShadow = true;
      return mesh;
    }
    /* ---- the castle (docs/js/castle.js): stood on its ground, walked into over its bridge */
    let castle = null, castleRoom = false;
    const gateOut = 2.2;   // how far out from the foot of the bridge you are put
    /** From the castle's own metres to the world's, and back. */
    const castleOut = (x, y, z) => new THREE.Vector3(x, y, z).applyMatrix4(castle.matrix), castleIn = (x, z) => new THREE.Vector3(x, 0, z).applyMatrix4(castle.matrix.clone().invert());
    function standCastle() {
      if (!castleAt) { if (castle) { castle.group.visible = false; castleGone(); } return; }
      if (!castle) castle = global.Castle.create(THREE, { ...(t.books && global.Library ? { C: global.Library.furnish(D.raw.castle), furniture: D.raw.library.spots.map((s) => ({ name: `put_${s.id}`, rooms: [s.room], make: (X) => global.Library.lectern(X, s, D.raw.castle.rooms.find((r) => r.id === s.room).floor) })) } : { C: D.raw.castle }), spec: w.castle, base: 'models/castle/', renderer, TownLife: global.TownLife, people: me().peopleId, weathered, phone: onPhone, onOutside: () => build() });
      castle.place(castleAt); castle.group.visible = true; castle.wear(landLook());
      stage.add(castle.group); castle.picks.forEach(clumps); picks.push(...castle.picks);
      castle.sync(global.Keep ? global.Keep.view(t, seat) : null);
      wayFrom(castleOut(0, 0, w.castle.site.gateM - 0.4), w.castle.site.pathWidthM);
    }
    /** A worn way from the houses' edge to `foot`. */
    function wayFrom(foot, width) {
      const L = Math.hypot(foot.x, foot.z), a = Math.atan2(foot.z, foot.x), pts = [], flat = ((w.paths || {}).flatAt || []).includes(detailLevel);
      for (let d = R * 0.1; d <= L; d += flat ? 3 : 1) { const b = a + 0.05 * Math.sin((d / L) * Math.PI * 2) * (1 - d / L); pts.push({ x: Math.cos(b) * d, z: Math.sin(b) * d }); }
      pts.push({ x: foot.x, z: foot.z });
      const lane = w.paths && w.paths.lane;
      if (lane) stage.add(wornWay([{ pts }], { ...lane, width }, flat));
    }
    /** Whether you are standing in the castle out of doors: on its bridge, in its courtyard, up on its walls. */
    function inKeep() {
      if (!castle || !castleAt || inside || aloft.on || outing || (along && along.on)) return false;
      const p = castle.at; if (!p || !p.out) return false;
      const q = castleOut(p.x, p.y, p.z); if (Math.hypot(q.x - you.x, q.z - you.z) < 1.2) return true;
      castleGone(); return false;   // you were put somewhere else
    }
    function castleGone() { castle.quit(); castleRoom = false; if (castleStand.room) { castleStand.room = null; if (handle.onRoom) handle.onRoom(null); } }
    const castleY = () => castleOut(0, castle.at.y, 0).y;
    /** Put yourself where the castle says you are, indoors or out, and tell the page when that has changed. */
    function castleStand(p) {
      const q = castleOut(p.x, p.y, p.z); you.x = q.x; you.z = q.z;
      if (p.yaw !== undefined) you.yaw = p.yaw + castleAt.yaw;
      if (!p.out && !castleRoom) {
        const m = castle.matrix.clone();
        inside = { key: 'castle', id: 'castle', room: null, keep: true, grand: { inst: castle, toWorld: m, toLocal: m.clone().invert(), floorY: q.y }, floorY: q.y, picks: [], I: { room: castle.room }, data: { kind: 'castle' } };
        if (ride.on) setRide(false);
      }
      if (p.out && castleRoom) inside = null;
      const was = castleRoom; castleRoom = !p.out;
      if (inside) inside.floorY = q.y;
      if (was !== castleRoom || p.room !== castleStand.room) { castleStand.room = p.room; if (handle.onRoom) handle.onRoom({ id: 'castle', castle: p.room, out: !!p.out, was }); }
    }
    /** One step in the castle's own metres, from (px, pz) of the world to where you asked to be. */
    function castleStep() { const b = castleIn(you.x, you.z); castleStand(castle.walk(b.x, b.z)); }
    /** Out of the castle, to the foot of its bridge. */
    function castleLeave() {
      if (inside && inside.keep) inside = null;
      if (!castle) return;
      const q = castleOut(0, 0, w.castle.site.gateM + gateOut); you.x = q.x; you.z = q.z; if (castleAt) you.yaw = castleAt.yaw; you.pitch = -0.05;
      castleGone();
    }
    /** A step out of doors, near it: over the bridge and in, kept out of its walls and ditch, or nothing to do with it (false). */
    function castleBound(px, pz) {
      if (!castle || !castleAt || !castle.group.visible || aloft.on) return false;
      const S = w.castle.site, foot = S.gateM, half = S.ditchHalfM, side = 1.45;
      if (inKeep()) {
        const b = castleIn(you.x, you.z);
        if (b.z > foot && Math.abs(b.x) < side + 0.6) { castleGone(); return true; }
        castleStep(); return true;
      }
      const on = (q) => (Math.abs(q.x) < half && Math.abs(q.z) < half) || (Math.abs(q.x) < side + 0.4 && q.z >= half && q.z < foot);
      const b = castleIn(you.x, you.z); if (!on(b)) return false;
      const a = castleIn(px, pz);
      if (on(a)) { castleLeave(); return true; }   // put down in the middle of it: out to the gate
      if (a.z >= foot && Math.abs(b.x) < side && !ride.on && castle.outside) { castle.stand({ x: b.x, y: -0.7, z: Math.min(b.z, foot - 0.05), out: true, room: 'bridge' }); castleStep(); return true; }
      for (const [x, z] of [[you.x, pz], [px, you.z], [px, pz]]) if (!on(castleIn(x, z))) { you.x = x; you.z = z; return true; }
      return true;
    }
    /** Up or down a ladder or a trapdoor of the castle. */
    function castleClimb(id) { if (!castle || !castle.at) return false; const p = castle.climb(id); if (!p || (!p.out && !castle.ready)) return false; castle.stand(p); castleStand(p); you.pitch = -0.05; return true; }
    /** For a proof or a tool: stand in a room of the castle, at a point of its own metres, looking at another. */
    function castleGo(room, from, to) {
      if (!castle || !castleAt || !castle.outside) return false;
      const r = D.raw.castle.rooms.find((x) => x.id === room); if (!r || (!r.out && !castle.ready)) return false;
      const p = castle.walker.stand(from[0], from[2], from[1], !!r.out, castle.view); if (!p) return false;
      if (inside && !inside.keep) leave();
      castle.stand({ x: from[0], y: p.y, z: from[2], out: !!r.out, room: p.room });
      castleStand({ x: from[0], y: p.y, z: from[2], out: !!r.out, room: p.room, yaw: Math.atan2(to[0] - from[0], to[2] - from[2]) });
      you.pitch = Math.atan2(to[1] - p.y - w.eyeHeight, Math.hypot(to[0] - from[0], to[2] - from[2])); return true;
    }

    /* ---- the ruined castle (docs/js/ruin.js): open to the sky, so it is walked out of doors, all of it */
    let ruin = null;
    /** From the ruin's own metres to the world's ground plan, and back: known before its model is here. */
    const ruinSpot = (x, z) => { const s = Math.sin(ruinAt.yaw), c = Math.cos(ruinAt.yaw); return { x: ruinAt.x + c * x + s * z, z: ruinAt.z - s * x + c * z }; };
    const ruinIn = (x, z) => { const s = Math.sin(ruinAt.yaw), c = Math.cos(ruinAt.yaw), dx = x - ruinAt.x, dz = z - ruinAt.z; return { x: c * dx - s * dz, z: s * dx + c * dz }; };
    /** Where its way in would be wet, a bank of earth across the shallows from the road to the foot of its hill. */
    function ruinBank() {
      const S = w.ruin.site, B = S.bank; if (!ground || !ruinAt || ruinAt.way < B.wetFrom) return [];
      const g = ruinSpot(...S.gate), side = Math.sign(g.x), a = B.roadM, b = Math.abs(g.x) - B.shortM; if (b - a < 2) return [];
      return [{ ...global.Airfield.box(side * (a + b) / 2, g.z, (b - a) / 2, B.halfM, 0), blend: B.blendM, land: B.landM, level: ground.seaY + B.overSeaM }];
    }
    /** The way up to it: off the road, through its gate arch, to the front door. */
    function ruinWay() {
      const S = w.ruin.site, g = ruinSpot(...S.gate), d = ruinSpot(...S.door), a = { x: Math.sign(g.x) * w.road.width * 0.4, z: g.z + (ruinAt.way < S.bank.wetFrom ? 7 : 0) }, pts = [];
      const line = (p, q, c, n) => { for (let i = 0; i <= n; i++) { const u = i / n, v = 1 - u; pts.push({ x: v * v * p.x + 2 * u * v * c.x + u * u * q.x, z: v * v * p.z + 2 * u * v * c.z + u * u * q.z }); } };
      line(a, g, { x: g.x * 0.55, z: g.z }, 16); pts.pop(); line(g, d, ruinSpot(S.gate[0], 11), 12);
      return pts;
    }
    const onRuinWay = (x, z) => offRuin(x, z) < 24 && ruinWay().some((p) => Math.hypot(p.x - x, p.z - z) < w.ruin.site.pathWidthM);
    function standRuin() {
      if (!ruinAt) { if (ruin) { ruin.group.visible = false; ruinGone(); } return; }
      if (!ruin) { ruin = global.Ruin.create(THREE, { C: D.raw.ruin, spec: w.ruin, base: 'models/ruin/', weathered, onOutside: () => build() }); setTimeout(() => ruin.send(), castle && !castle.outside ? 2500 : 600); }
      ruin.place(ruinAt); ruin.group.visible = true;
      stage.add(ruin.group); ruin.picks.forEach(clumps); picks.push(...ruin.picks);
      ruin.sync(global.Raven ? global.Raven.view(t, seat) : null);
      const lane = w.paths && w.paths.lane;
      if (lane) stage.add(wornWay([{ pts: ruinWay() }], { ...lane, width: w.ruin.site.pathWidthM }, ((w.paths || {}).flatAt || []).includes(detailLevel)));
    }
    /** Whether you are on the ruin's ground, in it or under it. */
    function inRuin() {
      if (!ruin || !ruinAt || inside || aloft.on || outing || (along && along.on)) return false;
      const p = ruin.at; if (!p) return false;
      const q = ruinSpot(p.x, p.z); if (Math.hypot(q.x - you.x, q.z - you.z) < 1.2) return true;
      ruinGone(); return false;   // you were put somewhere else
    }
    function ruinGone() { ruin.quit(); if (ruinStand.room) { ruinStand.room = null; if (handle.onRoom) handle.onRoom(null); } }
    const ruinY = () => ruinAt.level + w.ruin.site.overPadM + ruin.at.y;
    /** Put yourself where the ruin says you are, and tell the page when the room is another. */
    function ruinStand(p) {
      const q = ruinSpot(p.x, p.z); you.x = q.x; you.z = q.z;
      if (p.room !== ruinStand.room) { const was = ruinStand.room; ruinStand.room = p.room; if (handle.onRoom) handle.onRoom({ id: 'ruin', ruin: p.room, was }); }
    }
    /** A step out of doors near the ruin: onto its ground and about its rooms, kept out of its walls, or nothing to do with it (false). */
    function ruinBound(px, pz) {
      if (!ruin || !ruinAt || !ruin.ready || aloft.on) return false;
      const Z = D.raw.ruin.zones, x0 = Z[0].rect[0], x1 = Z[1].rect[1], z0 = Z[0].rect[2], z1 = Z[0].rect[3], on = (q) => q.x > x0 && q.x < x1 && q.z > z0 && q.z < z1;
      const b = ruinIn(you.x, you.z);
      if (ride.on) {   // the horse goes round the walls, and not in
        if (ruin.at) ruinGone();
        if (!on(b) || !ruin.solid(b.x, b.z)) return false;
        for (const [x, z] of [[you.x, pz], [px, you.z], [px, pz]]) { const q = ruinIn(x, z); if (!ruin.solid(q.x, q.z)) { you.x = x; you.z = z; return false; } }
        const g = ruinSpot(w.ruin.site.gate[0], z1); you.x = g.x; you.z = g.z; return false;
      }
      if (inRuin()) {
        if (!on(b) && ruin.at.room === 'yard') {
          const max = R * w.walkRadii;
          if (Math.hypot(you.x, you.z) <= max || Math.hypot(you.x, you.z) < Math.hypot(px, pz)) { ruinGone(); return false; }
          edgeAt = performance.now();   // the far side of its hill is as far as you may walk
        }
        ruinStand(ruin.walk(b.x, b.z)); return true;
      }
      if (!on(b)) return false;
      const a = ruinIn(px, pz), s = ruin.walker.stand(b.x, b.z, Z[0].y, true, ruin.view);
      if (on(a) && !s) { const g = ruinSpot(w.ruin.site.gate[0], z1 + 0.5); you.x = g.x; you.z = g.z; return true; }   // put down in the middle of it: out before the gate
      if (!s) { you.x = px; you.z = pz; return true; }
      ruinStand(ruin.stand({ x: b.x, y: s.y, z: b.z, room: s.room })); return true;
    }
    /** For a proof or a tool: stand in a room of the ruin, at a point of its own metres, looking at another. */
    function ruinGo(from, to) {
      if (!ruin || !ruinAt || !ruin.ready) return false;
      const p = ruin.walker.stand(from[0], from[2], from[1], true, ruin.view); if (!p) return false;
      if (inside) leave(); if (ride.on) setRide(false);
      ruinStand(ruin.stand({ x: from[0], y: p.y, z: from[2], room: p.room }));
      you.yaw = Math.atan2(to[0] - from[0], to[2] - from[2]) + ruinAt.yaw; you.pitch = Math.atan2(to[1] - p.y - w.eyeHeight, Math.hypot(to[0] - from[0], to[2] - from[2])); return p.room;
    }

    /* ---- the abandoned castle (docs/js/clockscene.js): walked in the world's own scene as the ruin is, under its own roofs */
    let brass = null, perch = null, roofs = [], songAt = 0, songTo = 0, brassT = 0, perchAt = 0;
    let lost = null;
    /** From its own metres to the world's ground plan, and back. */
    const lostSpot = (x, z) => { const s = Math.sin(lostAt.yaw), c = Math.cos(lostAt.yaw); return { x: lostAt.x + c * x + s * z, z: lostAt.z - s * x + c * z }; };
    const lostIn = (x, z) => { const s = Math.sin(lostAt.yaw), c = Math.cos(lostAt.yaw), dx = x - lostAt.x, dz = z - lostAt.z; return { x: c * dx - s * dz, z: s * dx + c * dz }; };
    /** Where its way in would be wet, a bank of earth across the shallows. */
    function lostBank() {
      const S = w.clockwork.site, B = S.bank; if (!ground || !lostAt || lostAt.way < B.wetFrom) return [];
      const g = lostSpot(...S.gate), side = Math.sign(g.x), a = B.roadM, b = Math.abs(g.x) - B.shortM; if (b - a < 2) return [];
      return [{ ...global.Airfield.box(side * (a + b) / 2, g.z, (b - a) / 2, B.halfM, 0), blend: B.blendM, land: B.landM, level: ground.seaY + B.overSeaM }];
    }
    /** The old way in: nothing shows at the road, and it begins among the trees, goes crooked through them and under the gate to the front door. */
    function lostWay() {
      const S = w.clockwork.site, g = lostSpot(...S.gate), d = lostSpot(...S.door), side = Math.sign(g.x), from = S.pathFromM, pts = [], n = 22;
      for (let i = 0; i < n; i++) { const u = i / n; pts.push({ x: side * from + (g.x - side * from) * u, z: g.z + Math.sin(u * Math.PI * 2.2) * S.pathWanderM * (1 - u) }); }
      const c = lostSpot(S.gate[0], 11); for (let i = 0; i <= 12; i++) { const u = i / 12, v = 1 - u; pts.push({ x: v * v * g.x + 2 * u * v * c.x + u * u * d.x, z: v * v * g.z + 2 * u * v * c.z + u * u * d.z }); }
      return pts;
    }
    const onLostWay = (x, z) => offLost(x, z) < 50 && lostWay().some((p) => Math.hypot(p.x - x, p.z - z) < w.clockwork.site.pathWidthM * 1.3);
    /** The woods that have grown up round it: of the trees that belong to this land, and none in water, on the road, on a town's or a castle's ground. */
    function lostWoods() {
      const k = FK(), where = whereHere(), sea = ground ? ground.seaY + 0.3 : -Infinity, towns = plotCentres(), out = [], few = detailLevel === 'low' ? 2 : 1;
      global.ClockScene.woods(w.clockwork).forEach((q, n) => {
        if (n % few) return; const p = lostSpot(q.x, q.z), x = p.x, z = p.z;
        if (Math.abs(x) < k.keepClear.road + 1 || H(x, z) < sea || coverHere(x, z) === 'water' || offLost(x, z) < 1.5 || onLostWay(x, z) || offRuin(x, z) < 3 || offMaze(x, z) < 3 || offCastle(x, z) < 3 || onStation(x, z, k.keepClear.road) || towns.some((c) => Math.hypot(x - c.x, z - c.z) < k.keepClear.plot * R) || fields.some((f) => [f.mast, f.hangar].some((m) => m && global.Airfield.outside(m.room, x, z) < 2))) return;
        const sp = FLR.pick({ lat: where.lat, lon: where.lon, heightM: realHeightHere(x, z) }, 'forest', 'tree', FLR.hash(n, 3, 5), true) || FLR.pick({ lat: where.lat, lon: where.lon, heightM: 0 }, 'forest', 'tree', FLR.hash(n, 3, 5), true);
        if (sp) out.push({ sp, x, z, y: H(x, z) - 0.05, h: q.h, turn: q.turn, shade: q.shade });
      });
      return out;
    }
    function standLost() {
      if (!lostAt) { if (lost) { lost.group.visible = false; lostGone(); } return; }
      if (!lost) { lost = global.ClockScene.create(THREE, { C: D.raw.clockwork, spec: w.clockwork, base: 'models/clockwork/', weathered, onOutside: () => build() }); setTimeout(() => lost.send(), castle && !castle.outside ? 3200 : 1200); }
      lost.place(lostAt); lost.group.visible = true;
      stage.add(lost.group); lost.picks.forEach(clumps); picks.push(...lost.picks);
      lost.sync(global.Clockwork.view(t, seat));
      const lane = w.paths && w.paths.lane;
      if (lane) stage.add(wornWay([{ pts: lostWay() }], { ...lane, width: w.clockwork.site.pathWidthM }, ((w.paths || {}).flatAt || []).includes(detailLevel)));
    }
    /** Whether you are on its ground or in it. */
    function inLost() {
      if (!lost || !lostAt || inside || aloft.on || outing || (along && along.on)) return false;
      const p = lost.at; if (!p) return false;
      const q = lostSpot(p.x, p.z); if (Math.hypot(q.x - you.x, q.z - you.z) < 1.2) return true;
      lostGone(); return false;
    }
    function lostGone() { lost.quit(); if (lostStand.room) { lostStand.room = null; if (handle.onRoom) handle.onRoom(null); } }
    const lostY = () => lostAt.level + w.clockwork.site.overPadM + lost.at.y;
    function lostStand(p) {
      const q = lostSpot(p.x, p.z); you.x = q.x; you.z = q.z;
      if (p.room !== lostStand.room) { const was = lostStand.room; lostStand.room = p.room; if (handle.onRoom) handle.onRoom({ id: 'clockwork', clockwork: p.room, was }); }
    }
    /** A step out of doors near it: onto its ground and about its rooms, kept out of its walls, or nothing to do with it (false). */
    function lostBound(px, pz) {
      if (!lost || !lostAt || !lost.ready || aloft.on) return false;
      const Z = D.raw.clockwork.zones.filter((q) => q.room === 'yard').map((q) => q.rect), x0 = Math.min(...Z.map((q) => q[0])), x1 = Math.max(...Z.map((q) => q[1])), z0 = Math.min(...Z.map((q) => q[2])), z1 = Math.max(...Z.map((q) => q[3])), on = (q) => q.x > x0 && q.x < x1 && q.z > z0 && q.z < z1;
      const y0 = D.raw.clockwork.zones[0].y, b = lostIn(you.x, you.z);
      if (ride.on) {
        if (lost.at) lostGone();
        if (!on(b) || !lost.solid(b.x, b.z)) return false;
        for (const [x, z] of [[you.x, pz], [px, you.z], [px, pz]]) { const q = lostIn(x, z); if (!lost.solid(q.x, q.z)) { you.x = x; you.z = z; return false; } }
        const g = lostSpot(w.clockwork.site.gate[0], z1); you.x = g.x; you.z = g.z; return false;
      }
      if (inLost()) {
        if (!on(b) && lost.at.room === 'yard') {
          const max = R * w.walkRadii;
          if (Math.hypot(you.x, you.z) <= max || Math.hypot(you.x, you.z) < Math.hypot(px, pz)) { lostGone(); return false; }
          edgeAt = performance.now();
        }
        lostStand(lost.walk(b.x, b.z)); return true;
      }
      if (!on(b)) return false;
      const a = lostIn(px, pz), s = lost.walker.stand(b.x, b.z, y0, true, lost.open());
      if (on(a) && !s) { const g = lostSpot(w.clockwork.site.gate[0], z1 + 0.5); you.x = g.x; you.z = g.z; return true; }
      if (!s) { you.x = px; you.z = pz; return true; }
      lostStand(lost.stand({ x: b.x, y: s.y, z: b.z, room: s.room })); return true;
    }
    /** For a proof or a tool: stand in a room of it, at a point of its own metres, looking at another. */
    function lostGo(from, to) {
      if (!lost || !lostAt || !lost.ready) return false;
      const p = lost.walker.stand(from[0], from[2], from[1], true, { beam: true, door: true }); if (!p) return false;
      if (inside) leave(); if (ride.on) setRide(false);
      lostStand(lost.stand({ x: from[0], y: p.y, z: from[2], room: p.room }));
      you.yaw = Math.atan2(to[0] - from[0], to[2] - from[2]) + lostAt.yaw; you.pitch = Math.atan2(to[1] - p.y - w.eyeHeight, Math.hypot(to[0] - from[0], to[2] - from[2])); return p.room;
    }

    /* ---- the Labyrinth (docs/js/labyrinth.js): its gate out of doors, and its rooms, a hall of their own under the hill */
    let maze = null;
    const mazeOut = (x, y, z) => new THREE.Vector3(x, y, z).applyMatrix4(maze.matrix), mazeIn = (x, z) => new THREE.Vector3(x, 0, z).applyMatrix4(maze.matrix.clone().invert());
    function standMaze() {
      if (!mazeAt) { if (maze) maze.group.visible = false; return; }
      if (!maze) maze = global.Labyrinth.create(THREE, { D: D.raw.labyrinth, spec: w.labyrinth, base: 'models/labyrinth/', renderer, seed: t.seed, weathered, phone: onPhone, onOutside: () => build() });
      maze.place(mazeAt); maze.group.visible = true; maze.wear(landLook());
      stage.add(maze.group); maze.picks.forEach(clumps); picks.push(...maze.picks);
      wayFrom(mazeOut(0, 0, w.labyrinth.site.gateM), w.labyrinth.site.pathWidthM);
    }
    /** How far the gate's steps and porch lift you off the ground. */
    function mazeLift(x, z) { if (!maze || !mazeAt || !maze.outside || Math.hypot(x - mazeAt.x, z - mazeAt.z) > w.labyrinth.site.padHalfM) return 0; const p = mazeIn(x, z); return maze.lift(p.x, p.z); }
    /** Put yourself where the maze says you are, and tell the page when the room is another. */
    function mazeStand(p, yaw) {
      const q = mazeOut(p.x, p.y, p.z), first = !(inside && inside.maze), kind = maze.maze.cells[p.room].kind; you.x = q.x; you.z = q.z;
      if (yaw !== undefined) you.yaw = yaw + mazeAt.yaw;
      if (first) {
        const m = maze.matrix.clone(); if (ride.on) setRide(false); you.pitch = -0.05;
        inside = { key: 'labyrinth', id: 'labyrinth', room: null, maze: true, grand: { inst: maze, toWorld: m, toLocal: m.clone().invert(), floorY: q.y }, floorY: q.y, picks: [], I: { room: maze.room }, data: { kind: 'labyrinth' } };
      }
      inside.floorY = q.y;
      if (first || p.room !== mazeStand.room) { mazeStand.room = p.room; if (handle.onRoom) handle.onRoom({ id: 'labyrinth', kind, first }); }
    }
    /** A step in the maze; out over the threshold is out of doors. */
    function mazeStep() {
      const b = mazeIn(you.x, you.z);
      if (b.z > 0 && maze.at.z < 1.5 && maze.at.room === 0) { mazeLeave(); return; }
      mazeStand(maze.walk(b.x, b.z));
    }
    /** The Minotaur at home (P-125; docs/js/hero.js mazeView): he stands in the round chamber, turns to you, fights, and falls; slain, he is gone when you leave. */
    let bull = null;
    function stepBull(dt, now) {
      const MF = global.MonsterForm, R = D.raw.labyrinth;
      if (!t.minotaur || !MF || !maze || !maze.ready || !(inside && inside.maze) || (t.minotaurSlain && !bull)) return;
      if (!bull) {
        if (!global.Heroes.mazeHome(t)) return;
        bull = MF.make(THREE, D.raw.monsters.monsters.find((m) => m.id === R.minotaur.monster), { roll: 0.3, onArrive: (f) => { if (bull === f || !bull) maze.guest(f, !t.minotaurSlain); } });
        maze.guest(bull);
      }
      if (t.minotaurSlain && !bull.fallen) { bull.fallen = now; maze.guest(bull, false); }
      const seat = t.seats.findIndex((s) => s.hero && s.hero.battle && s.hero.battle.monster === R.minotaur.monster), st = MF.state(t, { battle: seat < 0 ? null : seat }, bull);
      if (st.is === 'fight' && bull.was === 'wait') bull.seenEx = 0;   // the blow the fight began with is seen too
      bull.was = st.is;
      MF.step(bull, dt, { you: maze.fromChamber(), now: now / 1000 }, st);
    }
    function mazeLeave() {
      if (bull && t.minotaurSlain && maze) { maze.guest(null); bull = null; }
      if (inside && inside.maze) inside = null;
      if (!maze) return;
      const q = mazeOut(0, 0, 0.55); you.x = q.x; you.z = q.z; if (mazeAt) you.yaw = mazeAt.yaw; you.pitch = -0.05;
      maze.quit(); if (handle.onRoom) handle.onRoom(null);
    }
    /** A step out of doors near the gate: up its steps and in, kept out of its walls and its hill, or nothing to do with it (false). */
    function mazeBound(px, pz) {
      if (!maze || !mazeAt || !maze.group.visible || !maze.outside || aloft.on || inside) return false;
      const b = mazeIn(you.x, you.z); if (!maze.solid(b.x, b.z)) return false;
      const a = mazeIn(px, pz);
      if (maze.solid(a.x, a.z)) { const q = mazeOut(0, 0, w.labyrinth.site.gateM); you.x = q.x; you.z = q.z; return true; }   // put down in the middle of it: out before the gate
      if (b.z <= 0 && a.z > 0 && Math.abs(b.x) < 1.2 && !ride.on && maze.ready) { mazeStand(maze.stand({ x: Math.max(-0.95, Math.min(0.95, b.x)), z: -0.3 })); return true; }
      for (const [x, z] of [[you.x, pz], [px, you.z], [px, pz]]) { const q = mazeIn(x, z); if (!maze.solid(q.x, q.z)) { you.x = x; you.z = z; return true; } }
      return true;
    }
    /** For a proof or a tool: stand in the maze at a point of its own metres, looking at another. */
    function mazeGo(from, to) {
      if (!maze || !mazeAt || !maze.ready || maze.walker.floor(from[0], from[1]) === null) return false;
      if (inside && !inside.maze) leave();
      mazeStand(maze.stand({ x: from[0], z: from[1] }), Math.atan2(to[0] - from[0], to[1] - from[1])); you.pitch = -0.04; return true;
    }

    /** A free town: what stands at a place nobody claims, in the middle hex, belonging to nobody. */
    function freeTownAt(ft) {
      const c = { x: 0, z: 0 }, bs = ft.buildings;
      const views = bs.map((b) => look({ kind: 'building', id: b.id, label: '' }));
      const where = layout(c, views);
      treadDoors(c, views, where);
      bs.forEach((b, n) => {
        const p = where[n];
        const cut = stand(look({ kind: 'building', id: b.id, label: D.name('building', b.id) }), { ...p, y: H(p.x, p.z) }, { kind: 'free', id: b.id, label: D.name('building', b.id) }, p.toward || c);
        heard.buildings.push({ id: b.id, x: p.x, z: p.z });
        stage.add(cut.group); cut.pick.forEach(clumps); picks.push(...cut.pick);
      });
    }

    function build() {
      while (stage.children.length) stage.remove(stage.children[0]);
      picks = []; spots = new Map(); penned = []; roofs = []; perch = null; perchAt = 0;
      heard = { buildings: [], herds: [], towns: 0 };
      if (life) life.clear();
      if (magic) magic.clear();
      holders = []; atStall = 0; trodden = []; groundBits = null; waysLaid = []; builds++;
      groundHeard = null;
      station = stationHere();
      standGround();
      if (global.FloraForm && florasAt !== `${at}|${detailLevel}`) { florasAt = `${at}|${detailLevel}`; floraMeshes.clear(); global.FloraForm.arrive(florasAt); global.FloraForm.breathe(floraU, detailLevel); }
      const tw = town();
      if (ground) {
        const land = groundMesh(); stage.add(land);
        groundBits = land.userData.bits || null; if (groundBits) stage.add(groundBits);
        const centres = [centreOf(null)];
        for (let k = 0; k < 6; k++) centres.push(centreOf(k));
        stage.add(edges = hexLines(centres));
      } else {
        /* no real ground: the hex, and its six neighbours in the town's own country */
        const host = middle() !== undefined ? t.seats[middle()].town : tw;
        stage.add(hex(R, terrainColour(host.terrain[0]), null, realTerrain(host.terrain[0])));
        if (w.neighbourRing) {
          const around = [...host.terrain, ...host.waters];
          const rt = route();
          const beside = besideYou();
          for (let k = 0; k < 6; k++) {
            let gr = around[k % around.length];
            if (k === 0 && rt) gr = rt.between[0] === at ? rt.ground[0] : rt.ground[rt.ground.length - 1];
            if (k > 0 && beside[k - 1] !== undefined) gr = t.seats[beside[k - 1]].town.terrain[0];
            stage.add(hex(R * 0.98, terrainColour(gr), centreOf(k), realTerrain(gr)));
          }
        }
      }
      if (trackside) trackside.stand(station, placeName(at));
      if (airfield) standFields();
      /* what the land grows round the place */
      const wild = wildPlants();
      if (wild) stage.add(wild);
      /* the road, out past the stall, across the next hex and into the haze */
      const len = R * (1 + w.trader.roadReach + 1);
      /* the road is drawn as far as your hero has walked it; across blank parchment it is a dotted line (docs/js/unknownground.js) */
      standUnknown();
      const blank = roadKnown.find((x) => !x.known);
      stage.add(drape(w.road.width, R * 0.1, blank ? Math.max(-len, -(blank.step + 0.5) * R * Math.sqrt(3)) : -len, w.road.colour, w.road.surface));
      roadEnd = blank ? Math.max(-len, -(blank.step + 0.5) * R * Math.sqrt(3)) : -len;
      if (along && along.on) standJourney(true);

      /* the market as a stall, on the road */
      const stall = stand(look({ kind: 'stall', label: `Market - ${placeName(at)}` }), { ...stallAt, y: H(stallAt.x, stallAt.z) }, { kind: 'stall', at });
      stage.add(stall.group); picks.push(...stall.pick);
      /* the signpost where the road leaves: the trader is sent from here */
      const rt = route();
      signPost = null;
      if (rt) {
        const far = rt.between.find((x) => x !== at);
        const sign = cutout(look({ kind: 'signpost', label: home() ? `The road to ${placeName(far)}` : `The road home to ${placeName(far)}` }), { ...signAt, y: H(signAt.x, signAt.z) }, { kind: 'road', to: far }, { x: signAt.x, z: signAt.z + 10 });
        stage.add(sign.group); picks.push(...sign.pick);
        /* a signpost that beckons (beckon below) glows, bobs, and has a ring pulsing round its foot */
        const B = w.signpost.beckon, gy = H(signAt.x, signAt.z);
        const ring = new THREE.Mesh(new THREE.RingGeometry(B.ringM[0], B.ringM[1], 48), new THREE.MeshBasicMaterial({ color: B.colour, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2 }));
        ring.rotation.x = -Math.PI / 2; ring.position.set(signAt.x, gy + 0.12, signAt.z); ring.visible = false;
        stage.add(ring);
        signPost = { group: sign.group, faces: sign.pick, y: sign.group.position.y, ring };
      }
      if (middle() !== undefined) townAt(middle(), home());
      for (const i of besideYou()) townAt(i, false);
      /* the workers of a town out of sight are not drawn */
      if (crew) for (let i = 0; i < t.seats.length; i++) if (!spots.has(i)) crew.hide(i);
      const ft = freeHere();
      if (ft) { heard.towns++; freeTownAt(ft); }
      /* the ways worn between the buildings just stood */
      const ways = standPaths();
      if (ways) stage.add(ways);
      standCastle();
      standMaze();
      standRuin();
      standLost();
      if (inside && (inside.keep || inside.maze)) { if (!(inside.maze ? mazeAt : castleAt)) leave(); } else if (inside) { const g = doorways().find((x) => doorKey(x) === inside.key); if (g) { g.visible = false; inside.g = g; } else leave(); }
      placeTraffic();
      if (life) life.birds(SL.birdsFor(D, holders, detailLevel), detailLevel, H);
      placeHero();
      standWild();
      standPens();
      standFolk();
      for (const f of walkers.values()) {
        const h = spotOf(f.seat, null);
        f.group.visible = !!h;
        if (h && !f.placed) { f.group.position.set(h.x, H(h.x, h.z), h.z); f.placed = true; }
      }
    }

    /** Look round another place: the rules do not move, only the view. `free` is a free town to show at a place the table has no market for (a port on a region board). */
    function visit(place, free) {
      if (inside) leave();
      at = place || me().place;
      visitingFree = free || null;
      for (const f of walkers.values()) f.placed = false;
      you.x = 0; you.z = R * 0.25; you.yaw = Math.PI;
      for (const f of traders.values()) actors.remove(f.group); traders.clear();
      if (railway) { actors.remove(railway); railway = null; }
      if (heroFig) { actors.remove(heroFig.group); heroFig = null; }
      loadGround(at, () => build());
      build();
    }

    /* ---- people: the trader on the road, and the computer players walking about */
    const actors = new THREE.Group();
    scene.add(actors);

    /* ---- the town at work (docs/js/townlife.js): the workers, the marks a move leaves, and the dice tray */
    const TLF = global.TownLife || null;
    const crew = TLF ? TLF.crew(THREE, scene, { H: (x, z) => H(x, z), mine: seat }) : null;
    const tray = TLF ? TLF.tray(THREE) : null;
    /* the scene's own life: smoke, lit windows, birds - read off what the town does (docs/js/scenelife.js, 7.3) */
    const life = SL && TLF && D.raw.components.townLife.life ? SL.create(THREE, D, { H: (x, z) => H(x, z) }) : null;
    if (life) scene.add(life.group);
    /* magic: a spell cast or a potion drunk, as big as it is (docs/js/magic.js); its sound is the same plan's (worldsound.js magic) */
    const MG = global.Magic && D.raw.components.world.magic ? global.Magic : null;
    const magic = MG ? MG.create(THREE, D, { H: (x, z) => (inside ? inside.floorY : H(x, z)) }) : null;
    const magicChain = MG ? MG.Chain(D) : null;
    let magicShake = 0;
    if (magic) scene.add(magic.group);
    renderer.localClippingEnabled = true;

    /* ---- the wild: the animals the table counts at this place (docs/js/wildlife.js, data/wildlife.json) */
    const wild = global.Wildlife ? global.Wildlife.create(THREE, scene, { hero: ((q) => (q === 'off' || q === 'built' ? null : q === 'cartoon' || q === 'fur' ? q : undefined))(new URLSearchParams(global.location ? global.location.search : '').get('sculpt')), heroBase: 'models/animals/', onEvent: (e, a) => {
      /* heard: an animal that has seen you goes with its alarm; one that turns on you roars */
      if (ws && e === 'fled') ws.alarm(a);
      if (ws && (e === 'charge' || e === 'bluff')) ws.play(a.kind.form.plan === 'boar' ? 'grunt' : a.kind.form.plan === 'deer' ? 'roar' : 'growl', { x: a.x, z: a.z, gain: 1.2 });
      if (handle.onWild) handle.onWild(e, a);
    } }) : null;
    const portCounts = new Map();
    /** The count at the place on view: the table's, or a port's own, counted once off its real ground and never kept. */
    function wildCounts() {
      const T = global.Table, w = t.wild && t.wild[at];
      if (w) return Object.fromEntries(Object.entries(w.kinds).map(([id, c]) => [id, c.n]));
      if (!T || !T.wild || !ground) return {};
      if (!portCounts.has(at)) {
        /* the share of the ground each terrain covers, read off the real covers inside the walkable ring */
        const terr = [], step = R * 0.35;
        for (let x = -R * w0().walkRadii; x <= R * w0().walkRadii; x += step) for (let z = -R * w0().walkRadii; z <= R * w0().walkRadii; z += step) {
          if (Math.hypot(x, z) > R * w0().walkRadii) continue;
          const c = ground.covers[ground.coverAt(x, z)];
          if (c && c.terrain) terr.push(c.terrain);
        }
        const n = T.wild.count(earthOf(at), terr, t.seed, at);
        portCounts.set(at, Object.fromEntries(Object.entries(n.kinds).map(([id, c]) => [id, c.n])));
      }
      return portCounts.get(at);
    }
    const w0 = () => W();
    /**
     * What each pasture standing holds, drawn in it (data/husbandry.json): a
     * town's new stock first, in a halter, then its livestock, a coop of
     * chickens as its perUnit birds, each pasture holding its own livestockSlots
     * head - every head the Table counts in its room, and never more. The fence
     * is the pasture model's own `fence` path, so the animals keep inside it.
     */
    /** The people of your town with jobs to give, and a job's hiding places (docs/js/folkscene.js): only in your own town, on a table set with them. */
    let folk = null;
    function standFolk() {
      const TF = global.Townsfolk, v = TF && t.townsfolk && global.FolkScene && home() ? TF.view(t, seat) : null, sp = v && spots.get(seat);
      if (!sp) { if (folk) folk.place(null); return; }
      if (!folk) folk = global.FolkScene.create(THREE, D, { parent: actors, H: (x, z) => H(x, z), label: (text) => labelTexture(text, true) });
      const clear = (p, r) => sp.taken.every((q) => Math.hypot(p.x - q.x, p.z - q.z) > (q.corner || q.r || 4) + r) && Math.hypot(p.x - stallAt.x, p.z - stallAt.z) > 6 + r && !(Math.abs(p.x) < w.road.width + r && p.z < sp.c.z) && !onStation(p.x, p.z) && coverHere(p.x, p.z) !== 'water';
      picks.push(...folk.place({ view: v, c: sp.c, clear, north: northOf(), roadAngle }));
    }
    function standPens() {
      if (!wild || !wild.pens) return;
      const HB = D.raw.husbandry, list = [];
      if (!HB) { wild.pens([]); return; }
      const def = D.byId.building.get(penBuilding()), parts = (def && def.model && def.model.parts) || [];
      const fence = (parts.find((x) => x.part === 'fence') || {}).path;
      if (!fence) { wild.pens([]); return; }
      const keepOff = D.raw.components.animalModel.pen.keepOffM;
      const xs = fence.map((q) => q[0]), zs = fence.map((q) => q[1]);
      const mid = [(Math.min(...xs) + Math.max(...xs)) / 2, (Math.min(...zs) + Math.max(...zs)) / 2], span = [Math.max(...xs) - Math.min(...xs), Math.max(...zs) - Math.min(...zs)];
      const inPoly = (x, z) => { let c = false; for (let i = 0, j = fence.length - 1; i < fence.length; j = i++) { const [xi, zi] = fence[i], [xj, zj] = fence[j]; if ((zi > z) !== (zj > z) && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi) c = !c; } return c; };
      const nearEdge = (x, z) => fence.some((a, i) => { const b = fence[i + 1]; if (!b) return false; const dx = b[0] - a[0], dz = b[1] - a[1], l2 = dx * dx + dz * dz || 1, u = Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / l2)); return Math.hypot(x - a[0] - u * dx, z - a[1] - u * dz) < keepOff; });
      const inPart = (x, z) => parts.some((q) => q.part !== 'fence' && q.at && (q.size ? Math.abs(x - q.at[0]) < q.size[0] / 2 + keepOff && Math.abs(z - q.at[1]) < q.size[1] / 2 + keepOff : Math.hypot(x - q.at[0], z - q.at[1]) < (q.r || 0.5) + keepOff));
      const inside = (x, z) => inPoly(x, z) && !nearEdge(x, z) && !inPart(x, z);
      const stockForm = new Map((HB.stock || []).map((x) => [x.id, x]));
      const slots = def.livestockSlots || 0;
      const bySeat = new Map();
      for (const p of penned) { if (!bySeat.has(p.seat)) bySeat.set(p.seat, []); bySeat.get(p.seat).push(p); }
      for (const [seat, ps] of bySeat) {
        const tw = t.seats[seat].town, heads = [];
        for (const h of tw.taming || []) { const k = D.byId.wildlife.get(h.kind); if (k) heads.push([{ id: k.id, form: k.form, hero: k.hero, halter: true }]); }
        for (const [id, n] of Object.entries(tw.stock)) {
          const st = stockForm.get(id); if (!st || !(n > 0)) continue;
          for (let u = 0; u < n; u++) heads.push(Array.from({ length: st.perUnit || 1 }, () => ({ id, form: st.form, hero: st.hero, halter: false })));
        }
        ps.forEach((p, k) => {
          p.group.updateWorldMatrix(true, false);
          const v = new THREE.Vector3();
          const toWorld = (lx, lz) => { v.set(lx, 0, lz); p.group.localToWorld(v); return { x: v.x, z: v.z }; };
          list.push({ key: `${seat}|${p.uid}`, toWorld, inside, mid, span, beasts: heads.slice(k * slots, (k + 1) * slots).flat() });
        });
      }
      wild.pens(list);
    }
    function standWild() {
      if (!wild) return;
      const plots = [{ x: 0, z: 0 }, ...besideYou().map((_, k) => centreOf(k + 1)), ...(castleAt ? [{ x: castleAt.x, z: castleAt.z }] : []), ...(mazeAt ? [{ x: mazeAt.x, z: mazeAt.z }] : []), ...(ruinAt ? [{ x: ruinAt.box.x, z: ruinAt.box.z }] : []), ...(lostAt ? [{ x: lostAt.box.x, z: lostAt.box.z }] : [])];
      const counts = wildCounts();
      wild.at(`${castleKey()}${at}|${ground ? Math.round(ground.bearing) : 'flat'}|${besideYou().length}|${Object.keys(counts).length}`, { place: at, ground, plots, hexRadius: R, counts });
      /* what is on your rope is the Table's (data/husbandry.json): led home behind you, and only at home. Put on the rope
         first - the animal the loop caught and its herd - so the count's sync then takes nothing else off the ground. */
      if (wild.ropes) wild.ropes(home() && me() ? (me().town.led || []).map((h) => h.kind) : [], you);
      wild.sync(counts);
    }
    const plateOfSeat = (i) => {
      const s = t.seats[i];
      /* a seat's figure is its hero's card when the game has heroes (docs/js/hero.js) */
      if (s.hero && s.hero.plate) return s.hero.plate;
      const ch = (D.raw.characters.characters || []).find((c) => c.name === s.name) || (D.raw.characters.characters || []).find((c) => c.people === s.peopleId);
      return ch && ch.cardCode ? `character-${ch.cardCode.toLowerCase()}` : null;
    };
    /**
     * A figure on the stage: a person of their people (docs/js/townlife.js). A hero
     * (docs/js/hero.js) is dressed as their card draws them - the body, the cloak's
     * colour and what is in their hand, characters.json figure; a player without one
     * wears their people's colour as a cloak, a trader dressed as the worker they are.
     */
    const FCH = global.FormChange || null;
    function figure(i, label, plateId, role) {
      const s = t.seats[i], pid = plateId === undefined ? plateOfSeat(i) : plateId;
      const hero = !!(pid && s.hero && pid === s.hero.plate);
      const ch = hero ? (D.raw.characters.characters || []).find((c) => c.cardCode === s.hero.cardCode || c.id === s.hero.id) : null;
      const people = hero ? (s.hero.people || s.peopleId) : s.peopleId;
      const g = stand(look({ kind: 'figure', plateId: pid, people, role: hero ? 'leader' : role, dress: ch ? (FCH ? FCH.dress(D, ch.figure, s.hero) : ch.figure) || null : null, label }), { x: 0, z: 0 }, { kind: 'figure', seat: i }).group;
      actors.add(g);
      return g;
    }

    /*
     * Every trader in view, yours and every other player's (docs/js/traffic.js,
     * 6.4): on the road at the share of the journey the table says is behind
     * them, at the stall when they stand at the place you look round, a hireling
     * escort a step behind, and a ship or barge on the water. Ships a town owns
     * and is not sailing lie moored by it.
     */
    const traders = new Map();
    const TRF = global.Traffic || null;
    /* With heroes the trader is one of the town's workers, so it wears its people's plate rather than the hero's face. */
    const traderPlate = (i) => (t.seats[i].hero ? (art()[`people-${t.seats[i].peopleId}`] ? `people-${t.seats[i].peopleId}` : null) : undefined);
    const whose = (i) => (i === seat ? 'Your' : `${t.seats[i].name}'s`);
    /** The sculpted boat a way of carrying on the water wears, or null (components.json vehicleModel.heroes). */
    const hullOf = (spec) => { const h = TRF.onWater(spec) && global.VehicleForm ? global.VehicleForm.wears(spec) : null; return h ? h.spec : null; };
    const longOf = (spec) => { const h = hullOf(spec); return h ? h.lengthM : spec.lengthM; }, beamOf = (spec) => { const h = hullOf(spec); return (h && h.beamM) || longOf(spec) * 0.3; };
    /** A boat or an airship on the stage with its name over it: { group } facing +z. */
    function craft(i, spec, label, opts) {
      const g = new THREE.Group(), v = TRF.vehicle(THREE, spec, opts);
      g.add(v); g.userData.vehicle = v;
      const tag = new THREE.Mesh(new THREE.PlaneGeometry(3.6, 0.55), new THREE.MeshBasicMaterial({ map: labelTexture(label, true), side: THREE.DoubleSide }));
      const boat = hullOf(spec);
      tag.position.y = boat ? boat.heightM + 0.7 : spec.shape === 'airship' ? (spec.altitudeM || 20) + (spec.lengthM || 12) * 0.25 : TRF.onRails && TRF.onRails(spec) ? 4.6 : spec.shape === 'submarine' ? 3 : (spec.lengthM || 8) * 0.85;
      tag.userData = { kind: 'figure', seat: i, faceCamera: true };
      g.add(tag); g.userData.tag = tag;
      actors.add(g);
      return g;
    }
    /**
     * How much of today has gone, 0 at dawn and 1 at dusk, for the traffic to creep by:
     * your own town's hours spent over its hours (the day you see is the day you spend),
     * and the whole day once dusk has fallen. Looks only; the table moves a trader a leg a night.
     */
    let dayPhase = 'day';
    function dayShare() {
      if (dayPhase !== 'day') return 1;
      const tw = me() && me().town;
      return tw && tw.effort > 0 ? Math.max(0, Math.min(1, tw.effortSpent / tw.effort)) : 0;
    }
    /**
     * Where the Labyrinth's black-sailed ship lies (components.json world.labyrinth.ship): the nearest open water to the gate, clear of the towns' own
     * boats; where the gate has none in reach, the town's own shore. Null with no maze, or no water at this place wide enough for her.
     */
    let blackAt = null;
    const onBlack = (x, z, r) => !!blackAt && fouls(blackAt, blackAt.yaw, blackAt.lengthM, beamOf(w.labyrinth.ship.look), [{ x, z, r }]) > 0;
    function mazeShip(berths, keep) {
      if (!mazeAt || !global.Labyrinth.shipOn(w.labyrinth)) return null;
      const S = w.labyrinth.ship, L = longOf(S.look), beam = beamOf(S.look), town = spots.has(seat) ? spots.get(seat).c : centreOf(null);
      const p = afloat(mazeAt, S.reach[0], S.reach[1], 0, L, berths, beam) || afloat(town, S.shore[0], S.shore[1], 0, L, berths, beam), at = p && lies(p, L, beam, keep);
      return p && at.cost <= S.dryMost ? { ...p, yaw: at.y, lengthM: L } : null;
    }
    function placeTraffic() {
      if (!TRF) return;
      const want = new Map(), rt = route(), K = D.raw.components.townLife.traffic, reach = R * w.trader.roadReach;
      /* the line: straight in to the platform where a station stands, and beside the road where none does yet */
      const railX = station ? station.trackX : -(w.road.width / 2 + w.road.width * 0.9), outZ = signAt.z - reach;
      /* a train at a station stands with its last wagon at the end of the line and its engine facing out, ready to leave; `d` is how far along the road it is */
      const headOut = (d) => (len) => { const z = station.endZ - w.station.bufferGapM - len; return z + (outZ - z) * d; };
      const headIn = (d) => () => { const z = station.endZ - w.station.bufferGapM; return z + (outZ - z) * d; };
      /* the masts and hangars taken as the ships are placed: a ship at the stall has its own town's mast, or as a guest the mast of the town in the middle */
      const taken = new Set(), berthOf = (i, own) => {
        const f = airfield && (fields.find((x) => x.seat === i) || (own ? null : fields.find((x) => x.seat === middle())));
        for (const where of f ? ['mast', ...(own && f.hangar ? ['hangar'] : [])] : []) if (!taken.has(`${f.seat}:${where}`)) { taken.add(`${f.seat}:${where}`); return { seat: f.seat, where }; }
        return null;
      };
      const water = (out, lengthM, others, beamM) => afloat(spots.has(seat) ? spots.get(seat).c : centreOf(null), 0.4, w.walkRadii + 0.6, out, lengthM, others, beamM);
      /* a berth for every ship and barge the towns here own, kept while she is away, so no two lie in one place and none is shuffled when another sails */
      const berths = [], keep = standing();
      for (const x of TRF.moored(D, t, at, true)) {
        const sp = spots.get(x.seat), L = longOf(x.spec); if (!sp) continue;
        let p = afloat(sp.c, 0.4, w.walkRadii, 0, hullOf(x.spec) ? L : 0, berths, beamOf(x.spec)), yaw = p && lies(p, L, beamOf(x.spec), keep).y;
        if (!p) {
          /* no open water left for her: she ties up alongside one that has a berth, on the side with the deeper room, clear of what stands there if she can */
          for (const any of [false, true]) for (const b of berths) for (const k of [1, -1]) {
            const d = (beamOf(b.boat.spec) + beamOf(x.spec)) / 2 + 0.6, q = { x: b.x + Math.cos(b.yaw) * d * k, z: b.z - Math.sin(b.yaw) * d * k };
            if (!p && b.wet(q.x, q.z) && (any || !fouls(q, b.yaw, L, beamOf(x.spec), keep)) && !berths.some((o) => o !== b && Math.hypot(o.x - q.x, o.z - q.z) < d - 0.5)) { p = { ...b, ...q }; yaw = b.yaw; }
          }
        }
        if (p) berths.push({ ...p, yaw, lengthM: L, boat: x });
      }
      blackAt = mazeShip(berths, keep);
      for (const x of TRF.onRoad(D, t, at, rt ? rt.id : null, dayShare())) {
        const i = x.seat, mode = x.mode.name.toLowerCase();
        const label = x.where === 'stall' ? `${whose(i)} trader, at ${placeName(at)}`
          : x.where === 'far' ? `${whose(i)} trader, at ${placeName(x.at)}`
          : x.fishing ? `${whose(i)} ${mode}, out fishing: ${x.legsLeft} day${x.legsLeft === 1 ? '' : 's'}`
          : x.coming ? `${whose(i)} ${mode}, coming in: ${x.legsLeft} day${x.legsLeft === 1 ? '' : 's'}` : `${whose(i)} ${mode}, to ${placeName(x.to)}: ${x.legsLeft} day${x.legsLeft === 1 ? '' : 's'}`;
        let pos, yaw, noseZ = null, boat = TRF.onWater(x.spec), air = x.spec.shape === 'airship', rail = !!(TRF.onRails && TRF.onRails(x.spec));
        const team = TRF.teamOf ? TRF.teamOf(D, x.mode.id, t.seats[i].town) : 0;
        const hold = boat ? TRF.holdOf(D, x.mode, x.load) : null;
        if (x.where === 'stall') atStall++;
        if (air && x.where === 'stall') {
          const b = berthOf(i);
          want.set(`${i}`, { i, label, sig: `${label}|${x.spec.hero || ''}`, look: x.look, pos: { x: stallAt.x - 9 - i * 6, z: stallAt.z + 3 }, spec: x.spec, boat: true, craft: true, air: true, berth: b });
          continue;
        }
        if (rail && station && x.where !== 'far') { pos = { x: railX, z: 0 }; noseZ = x.where === 'stall' ? headOut(0) : x.coming ? headIn(x.d) : headOut(x.d); }
        else if (x.where === 'stall') pos = { x: rail ? railX : stallAt.x - 3 - i * 1.2, z: stallAt.z + 3 };
        else if (boat) { const past = berths.filter((b) => !(b.boat.seat === i && b.boat.mode.id === x.mode.id)), sail = (others) => water(x.d * reach, hullOf(x.spec) ? longOf(x.spec) : 0, others, beamOf(x.spec));
          pos = sail(blackAt ? [...past, blackAt] : past);
          /* where the water will not hold them both, the black-sailed ship is the one that gives way */
          if (!pos && blackAt && (pos = sail(past))) blackAt = null;
          /* no room for her in the water at this place: while you take her yourself the trip places her (docs/js/rove.js), so she is stood all the same */
          if (!pos && along && along.rove && i === seat) pos = { x: 0, z: -R * 1.1, a: -Math.PI / 2 };
          if (!pos) continue; yaw = Math.atan2(Math.cos(pos.a), Math.sin(pos.a)) + (x.coming ? Math.PI : 0); }
        else if (rail) pos = { x: railX, z: signAt.z - x.d * reach };
        else { const side = (x.coming ? 1 : -1) * (air ? x.spec.lengthM * 0.45 : w.road.width * K.otherSideM * 0.5); pos = { x: side, z: signAt.z - x.d * reach }; }
        want.set(`${i}`, { i, label, sig: `${label}|${team}|${x.spec.hero || ''}|${rail ? Object.keys(x.load || {}).join() : hold || ''}`, look: x.look, pos, yaw, hold, spec: x.spec, boat: boat || air, craft: boat || air || rail, rail, noseZ, team, load: x.load, back: x.coming, creep: x.where === 'road', air });
        if (x.escort && !boat && !air && !rail) want.set(`${i}:escort`, { i, label: `${x.escort.name}, escorting`, pos: { x: pos.x, z: pos.z + (x.coming ? -1 : 1) * K.escortGapM }, escort: true });
      }
      /* the ships and barges lying idle, by the towns that own them */
      for (const wt of berths) {
        const x = wt.boat; if (x.away) continue;
        if (life) holders.push({ kind: 'moored', x: wt.x, z: wt.z });
        const lbl = `${whose(x.seat)} ${x.mode.name.toLowerCase()}, moored`;
        want.set(`${x.seat}:moored:${x.mode.id}`, { i: x.seat, label: lbl, sig: `${lbl}|${x.spec.hero || ''}`, look: x.look, pos: { x: wt.x, z: wt.z }, yaw: wt.yaw, spec: x.spec, boat: true, craft: true, still: true });
      }
      if (blackAt) { const S = w.labyrinth.ship; want.set('black-sail', { i: null, label: S.name, sig: S.name, look: 'black-sail', pos: { x: blackAt.x, z: blackAt.z }, yaw: blackAt.yaw, spec: S.look, boat: true, craft: true, still: true }); }
      /* the airships home between journeys: at their own mast, in the hangar when a visitor has the mast, or over the town that has no room for a field */
      if (airfield) for (const x of TRF.idleAirships(D, t, at)) {
        const sp = spots.get(x.seat); if (!sp) continue;
        const b = berthOf(x.seat, true), lbl = `${whose(x.seat)} ${x.mode.name.toLowerCase()}, ${b ? (b.where === 'mast' ? 'at its mast' : 'in its hangar') : 'riding over the town'}`;
        want.set(`${x.seat}:idle:${x.mode.id}`, { i: x.seat, label: lbl, sig: `${lbl}|${x.spec.hero || ''}`, look: x.look, pos: { x: sp.c.x + 12, z: sp.c.z + 8 }, spec: x.spec, boat: true, craft: true, air: true, berth: b, still: true });
      }
      /* and a town's train, home between journeys, at its own platform when no other stands there */
      if (station && TRF.idleTrains && ![...want.values()].some((x) => x.rail && !x.creep)) {
        const x = TRF.idleTrains(D, t, at)[0];
        if (x) { const lbl = `${whose(x.seat)} ${x.mode.name.toLowerCase()}, at the platform`; want.set(`${x.seat}:idle:${x.mode.id}`, { i: x.seat, label: lbl, sig: `${lbl}|${x.spec.hero || ''}`, look: x.look, pos: { x: railX, z: 0 }, noseZ: headOut(0), spec: x.spec, load: {}, craft: true, rail: true, still: true }); }
      }
      /* while you drive, your train is the drive's to place, and the line is clear of every other */
      const driven = along && along.drive ? `${seat}` : null, onLine = driven && !along.air && (!along.rove || along.rove === 'pump');
      if (driven) for (const [k, x] of [...want]) if (k === driven || (onLine ? x.rail : x.berth && x.berth.where === 'mast' && x.berth.seat === along.mast)) want.delete(k);
      /* while you are out with the nets, your fishing boat is the one under you */
      if (outing) for (const [k, x] of [...want]) if (x.i === seat && x.look === 'smack') want.delete(k);
      /* a ship that turns from calling to home, or from home to away, flies on from where it was */
      const airs = new Map();
      for (const f of traders.values()) if (f.air && f.fly) airs.set(f.air, f.fly);
      for (const [k, f] of traders) if (k !== driven && (!want.has(k) || want.get(k).sig !== f.sig)) { actors.remove(f.group); traders.delete(k); }
      for (const [k, x] of want) {
        let f = traders.get(k);
        if (!f) {
          const g = x.craft ? craft(x.i, x.spec, x.label, { team: x.team, load: x.load, hold: x.hold, people: x.spec.shape === 'pump-cart' ? t.seats[x.i].peopleId : undefined }) : figure(x.i, x.label, x.escort ? null : traderPlate(x.i), 'worker');
          let veh = x.craft ? g.userData.vehicle : null;
          if (!x.craft && x.spec && x.spec.shape !== 'pack' && g.userData.body) {
            /* the cart, the wagons or the sled behind the person who walks it - or, with a team, the person at the lead animal's head */
            veh = TRF.vehicle(THREE, x.spec, { team: x.team });
            g.add(veh);
            const lead = veh.userData.vehicle && veh.userData.vehicle.lead;
            if (lead) g.userData.body.position.set(lead.x, lead.y || 0, lead.z);
          }
          if (!x.craft && x.spec && x.spec.shape === 'pack' && g.userData.body && TLF) TLF.hold(THREE, g.userData.body, 'load');
          if (x.noseZ) x.pos.z = x.noseZ(veh.userData.vehicle.length);
          g.position.set(x.pos.x, 0, x.pos.z);
          if (x.yaw !== undefined) g.rotation.y = x.yaw;
          f = { group: g, label: x.label, sig: x.sig, look: x.escort ? null : x.look, fast: true, boat: x.boat, rail: x.rail, vehicle: veh && veh.userData.vehicle ? veh : null, still: !!x.still };
          if (x.air) { f.air = `${x.i}`; f.spec = x.spec; f.fly = airs.get(f.air) || null; }
          traders.set(k, f);
        }
        if (x.noseZ) x.pos.z = x.noseZ(f.vehicle.userData.vehicle.length);
        f.back = x.back; f.creep = !!x.creep;
        f.to = new THREE.Vector3(x.pos.x, 0, x.pos.z);
        if (x.boat && !x.air) f.hull = hullOf(x.spec);
        /* a boat at rest whose berth has changed (a site marked out, another ship bought) lies in the new one, and as that one lies: she is not seen to walk there, nor left pointing the way she went */
        if (x.still && x.boat && !x.air && x.yaw !== undefined) { f.group.position.set(x.pos.x, f.group.position.y, x.pos.z); f.group.rotation.set(0, x.yaw, 0); }
        if (x.air) { f.berth = x.berth || null; f.hover = !x.creep; if (!f.fly) flyStep(f, 0); else if (f.group.position.x !== f.fly.x) flyStep(f, 0.001); }
      }
      /* a railway beside the road, for as long as a train is on it in view (docs/js/vehicleform.js track) */
      /* and as far out as anybody has laid rail from this end, train or no train */
      const laid = rt && t.transport && global.Table ? global.Table.railsOf(t, rt.id) : [], fromHere = rt && rt.between[0] !== at ? laid.slice().reverse() : laid;
      const open = fromHere.findIndex((x) => x === null), share = fromHere.length ? (open < 0 ? fromHere.length : open) / fromHere.length : 0;
      /* the signal drops for a train out on the line, going or coming, and stands level when none is */
      if (trackside) trackside.signal(!!onLine || [...want.values()].some((x) => x.rail && x.creep));
      /* a buffer stop brings the last of the rails with it, so the line is laid up to those */
      const lineEnd = station ? station.endZ - (trackside ? trackside.railsFrom() : 0) : 0;
      const railFar = [...want.values()].some((x) => x.rail) ? 1 : share, trainNear = railFar > 0 || !!station, lineKey = onLine ? 'driven' : `${railFar}|${railX}|${lineEnd}|${roadKnown.map((k) => (k.known ? 1 : 0)).join('')}`;
      if (railway && railway.userData.line !== lineKey) { actors.remove(railway); railway = null; }
      if (trainNear && !railway && !onLine && global.VehicleForm) {
        const kit = D.raw.components.vehicleModel, step = kit.train.segmentM, pts = [];
        for (let z = station ? lineEnd : signAt.z - w.road.width * 2; z >= signAt.z - (reach + R * 0.3) * railFar; z -= step) pts.push({ x: railX, y: railY(railX, z), z });
        railway = global.VehicleForm.track(THREE, kit, pts);
        railway.userData.line = lineKey;
        actors.add(railway);
      }
    }
    let railway = null;
    /* the station, the signal and the buffer stop beside the line (docs/js/trackside.js); the line is laid again once their files are in */
    const trackside = global.Trackside && global.VehicleForm && w.station && w.station.props
      ? global.Trackside.create(THREE, w.station.props, { H: (x, z) => H(x, z), load: (h, cb) => global.VehicleForm.load(THREE, h, cb), onLoad: () => setTimeout(() => { if (spots) placeTraffic(); }, 0) }) : null;
    if (trackside) actors.add(trackside.group);
    /* the mooring mast and hangar beside a town that owns an airship (docs/js/airfield.js) */
    const airfield = AF() && global.VehicleForm
      ? global.Airfield.create(THREE, w.airfield, { H: (x, z) => H(x, z), load: (h, cb) => global.VehicleForm.load(THREE, h, cb) }) : null;
    if (airfield) actors.add(airfield.group);
    /** The fields on view, and what you point at to be told whose they are. */
    function standFields() {
      airfield.stand(fields);
      for (const f of fields) for (const part of ['mast', 'hangar']) {
        const p = f[part], M = w.airfield[part]; if (!p) continue;
        const [hw, hl] = part === 'hangar' ? M.halfM : [2, 2], tall = part === 'hangar' ? 11 : 9;
        const m = new THREE.Mesh(new THREE.BoxGeometry(hw * 2, tall, hl * 2), new THREE.MeshBasicMaterial({ visible: false }));
        m.position.set(p.x, H(p.x, p.z) + tall / 2, p.z); m.rotation.y = p.yaw;
        m.userData = { kind: 'airfield', part, seat: f.seat, label: M.name };
        stage.add(m); picks.push(m);
      }
    }
    /**
     * An airship in the air (world.airfield.flight): to its berth, or along the road at its height. `f.fly` is where its
     * middle is, the way it heads and how high its nose is; a ship just come into view starts where it belongs.
     * At its mast the nose stays in the cup and the ship lies down the wind from it; coming in it sinks and slows, nose to
     * the wind; in the hangar it stands on its keel. Into and out of the hangar it is simply put: nobody walks it.
     */
    const turned = (a) => Math.atan2(Math.sin(a), Math.cos(a));
    function flyStep(f, dt) {
      const v = f.vehicle && f.vehicle.userData.vehicle, F = w.airfield.flight, high = v ? (f.spec.altitudeM || 20) : 20;
      if (!v) return;
      const b = f.berth && airfield ? airfield.berth(f.berth.seat, f.berth.where, clock) : null, floor = (x, z) => Math.max(H(x, z), ground ? ground.seaY : -0.6);
      const upwind = Math.atan2(-windDir.x, -windDir.y), noseOut = b && b.where === 'mast' ? v.noseZ : 0;
      const to = b ? { x: b.x - Math.sin(b.yaw) * noseOut, z: b.z - Math.cos(b.yaw) * noseOut, yaw: b.yaw, y: b.where === 'mast' ? b.y : b.y + v.keelM } : { x: f.to.x, z: f.to.z, yaw: f.hover ? upwind : null, y: null };
      const housed = b && b.where === 'hangar';
      let a = f.fly;
      if (!a || housed || a.housed) { a = f.fly = { x: to.x, z: to.z, yaw: to.yaw === null ? (f.back ? 0 : Math.PI) : to.yaw, y: to.y === null ? floor(to.x, to.z) + high : to.y, home: !!b, housed: !!housed }; }
      const dx = to.x - a.x, dz = to.z - a.z, d = Math.hypot(dx, dz), CR = D.raw.components.townLife.traffic.creep;
      if (a.home && b && d < 3) { Object.assign(a, { x: to.x, z: to.z, yaw: to.yaw, y: to.y }); f.speed = 0; }   // made fast: it swings with the cup
      else {
        a.home = false;
        const near = Math.min(1, d / F.climbOverM), low = floor(a.x, a.z) + high, aim = b ? to.y + (low - to.y) * near * near * (3 - 2 * near) : low;
        a.y += Math.max(-F.climbMps * dt, Math.min(F.climbMps * dt, aim - a.y));
        /* it climbs before it hurries away, and slows as it comes in */
        const up = b ? 1 : Math.max(0.12, Math.min(1, 1 - (low - a.y) / high)), most = f.creep && CR && d < CR.jumpOverM ? CR.paceMps : F.mps, sp = Math.min(most * up, 0.35 + d * 0.3), go = Math.min(d, sp * dt);
        if (d > 0.01) { a.x += (dx / d) * go; a.z += (dz / d) * go; }
        f.speed = d > 0.05 ? sp : 0;
        const want = to.yaw !== null && d < F.climbOverM * 0.4 ? to.yaw : d > 0.3 ? Math.atan2(dx, dz) : to.yaw !== null ? to.yaw : f.back ? 0 : Math.PI;
        const turn = turned(want - a.yaw), lim = (F.turnDegPerS * Math.PI / 180) * dt;
        a.yaw = turned(a.yaw + Math.max(-lim, Math.min(lim, turn)));
        if (b && d < 0.06 && Math.abs(turned(to.yaw - a.yaw)) < 0.03 && Math.abs(a.y - to.y) < 0.08) a.home = true;
      }
      const g = f.group, y0 = floor(a.x, a.z);
      g.position.set(a.x, y0, a.z); g.rotation.set(0, a.yaw, 0);
      v.alt = a.y - y0; v.berth = a.home && b ? b.where : null; v.berthBobM = F.mooredBobM;
      f.still = !!v.berth;
      if (g.userData.tag) g.userData.tag.position.y = housed ? 12.6 : v.alt + v.length * 0.25;
    }
    let clock = 0;

    /*
     * ---- riding along with your trader (components.json world.rideAlong,
     * docs/js/journey.js; design note 17, 'Going between towns'). The page
     * drives it: alongStart() at one end of the road, alongTo(legs, ms) to
     * creep the cart, alongStop() to get off. How far the cart is comes from
     * the table (Journey.trip), never from the screen; this only shows it.
     */
    const RA = () => w.rideAlong;
    const JR = () => global.Journey || null;
    const SQ3 = Math.sqrt(3);
    let roadEnd = -R * 5;
    /** The ground's height, held flat past the edge of the real ground so the road goes on into the haze. */
    const HA = (x, z) => {
      if (!ground) return 0;
      const m = ground.half - 1, cx = Math.max(-m, Math.min(m, x)), cz = Math.max(-m, Math.min(m, z)), h = H(cx, cz), past = Math.hypot(x - cx, z - cz);
      /* past the edge is the road's own country, which is dry land even where the place's real edge is sea */
      return past ? h + Math.max(0, ground.seaY + 0.6 - h) * Math.min(1, past / 10) : h;
    };
    /** The middle of the road at `s` hexes out from the place on view: the first hex past yours starts at its edge. */
    const zOf = (s) => -(s + 0.5) * SQ3 * R;
    function alongS() { const J = JR(); return along && along.drive ? drivenS() : along && along.foot ? along.d : along && along.trip ? J.fromHere(along.trip, at, J.along(along.trip, along.legs)) : 0; }
    /** Get up beside your trader's cart: the trip is read off the table, and the stage's road becomes the trader's road. */
    function alongStart(o) {
      const J = JR(); if (!J || !RA()) return 'riding along is not in this page';
      const tp = J.trip(D, t, seat);
      if (!tp) return 'your trader is not on the road';
      if (at !== tp.from && at !== tp.to) return 'you are at neither end of the road';
      if (inside) leave();
      if (ride.on) setRide(false);
      if (aloft.on) setAloft(false);
      along = { on: true, trip: tp, legs: J.legsDone(tp, dayShare()), tween: null, figs: [], pieces: null, key: '', gate: null, lastS: null, wants: !!(o && o.drive), air: !!(o && o.air), rove: (o && o.rove) || null };
      build();
      if (along.wants) (along.rove ? roveStart : along.air ? flyStart : driveStart)();
      return null;
    }
    /** Creep the cart to `legs` (legs done of the trip) over `ms`; `done` hears it get there. */
    function alongTo(legs, ms, done) {
      if (!along) return;
      along.tween = { a: along.legs, b: legs, t0: performance.now(), ms: Math.max(1, ms), done };
    }
    /** The table moved (a night turned): read the trip again. False once it has ended. */
    function alongRead() {
      if (!along) return false;
      const tp = JR().trip(D, t, seat);
      if (!tp || tp.route !== along.trip.route || tp.to !== along.trip.to) return false;
      along.trip = tp; along.legs = tp.total - tp.legsLeft;
      return true;
    }
    function alongStop() {
      if (!along) return;
      if (along.pieces) stage.remove(along.pieces);
      if (along.gate) stage.remove(along.gate);
      if (along.drive) driveStop();
      along = null;
      const ug = stage.getObjectByName('unknown-ground'); if (ug) ug.visible = true;
      you.x = 0; you.z = R * 0.25; you.yaw = Math.PI; you.pitch = -0.05;
    }
    /** Lay the road round the cart in pieces: the board's own terrain, hex by hex, rebuilt as the cart crosses into a new hex. */
    function standJourney(force) {
      const J = JR(), A = RA();
      if (!along || !J) return;
      const s = alongS(), step = Math.floor(Math.max(0, Math.min(along.trip.n - (along.wants ? 0 : 1), s)));
      const key = `${at}|${along.trip.route}|${step}`;
      if (!force && key === along.key) return;
      along.key = key;
      /* a boat has its own water and the country either side of it (docs/js/rove.js) */
      if (along.rove && global.Rove && global.Rove.wet(along.rove)) { const ug = stage.getObjectByName('unknown-ground'); if (ug) ug.visible = false; return; }
      if (along.pieces) stage.remove(along.pieces);
      if (along.gate) { stage.remove(along.gate); along.gate = null; }
      /* driving, the line runs on into a last hex past the road's own, where the far station stands */
      const list = along.wants ? J.pieces(farTrip(along.trip), at, s, A.piecesBehind, A.piecesAhead) : J.pieces(along.trip, at, s, A.piecesBehind, A.piecesAhead);
      along.pieces = J.stand({
        rail: !along.wants || along.rove === 'sled' ? null : along.air ? { x: w.fly.mast.offRoadM, clearM: w.fly.mast.clearM } : { x: lineX(), clearM: DRV().line.clearM },
        THREE, list, radius: R, heightAt: HA, seaY: ground ? ground.seaY : undefined, spec: A, rock: A.props.mountain.colour,
        centreOf: (k) => ({ x: 0, z: zOf(k + 0.5) }),
        real: realHere, terrain: countryOf,
        road: { colour: w.road.colour, width: w.road.width, end: roadEnd, lay: groundKit() && w.road.surface ? (x, z0, z1, lift) => realWay([Array.from({ length: 25 }, (_, i) => ({ x, z: z0 + ((z1 - z0) * i) / 24 }))], w.road.width, { ...w.road.surface, fadeEnds: 0.001 }, lift, HA) : null },
      });
      stage.add(along.pieces); clearFarTown();
      /* the gate of the far end, once the road's last hex is laid */
      const goingOut = at === along.trip.from, endS = goingOut ? along.trip.n : 0;
      if (goingOut && list.some((x) => x.step === along.trip.n - 1)) {
        along.gate = J.gate(THREE, A, { x: 0, z: zOf(endS) }, HA, A.gate.colour, (txt) => labelTexture(txt, true), placeName(along.trip.to));
        stage.add(along.gate);
      }
      const ug = stage.getObjectByName('unknown-ground'); if (ug) ug.visible = false;
    }
    /** Is this spot on the real ground the place on view stands on? */
    const realHere = (x, z) => (ground ? Math.abs(x) < ground.half && Math.abs(z) < ground.half : Math.hypot(x, z) < R * SQ3 * 1.05);
    /** A terrain as the country beside the road wears it: its wash, and close up too while you drive or fly. */
    function countryOf(code) { const tr = (D.raw.terrain.terrains || []).find((x) => x.code === code || x.id === code) || {}, colour = tr.colour || terrainColour(code), real = realTerrain(tr.code); return { id: tr.id, colour, ...(real ? { real } : along.wants ? underfoot(tr.id, colour) : {}) }; }
    /** The grass, litter or stones a terrain wears close up, in its own wash: from the footplate the country goes by at your elbow. */
    function underfoot(id, colour) {
      const cv = global.Surfaces && (D.raw.ground.covers || []).find((x) => x.terrain === id && x.surface);
      return cv ? { map: roadSurface(cv.surface, colour, cv.surface.tileM, 0.5), tileM: cv.surface.tileM } : {};
    }
    /** A sled's driver stands on the runners and holds the bar, and does not walk (docs/js/runabouts.js stand). */
    function onRunners(f, dt) {
      const b = f.group.userData.body, v = f.vehicle && f.vehicle.userData.vehicle; if (!v || !v.rides || !b || !TLF || !global.Runabouts) return false;
      global.Runabouts.loose(b); TLF.animate(b, { walking: false }, dt); global.Runabouts.stand(THREE, f.vehicle, b); return true;
    }
    /** A frame of the ride: the cart where the trip says, the camera behind it, the road laid ahead. */
    function alongStep(dt) {
      const A = RA(), tw = along.tween;
      if (along.drive) {
        if (tw) { along.tween = null; if (tw.done) tw.done(); if (!along) return; }
        along.drive.step(dt); standJourney(false);
        if (along.onDue && along.drive.run.due(along.trip)) along.onDue();
        return;
      }
      if (tw) {
        const k = Math.min(1, (performance.now() - tw.t0) / tw.ms);
        along.legs = tw.a + (tw.b - tw.a) * k;
        if (k >= 1) { along.tween = null; if (tw.done) tw.done(); if (!along) return; }
      }
      const s = alongS(), out = at === along.trip.from, g = out ? -1 : 1;     // g: the way the cart goes along z
      const cz = zOf(s), cx = -g * w.road.width * 0.25;
      const prev = along.lastS === null ? s : along.lastS, speed = Math.abs(s - prev) * SQ3 * R / Math.max(dt, 1e-3);
      along.lastS = s;
      along.figs = [traders.get(`${seat}`), traders.get(`${seat}:escort`)].filter(Boolean);
      const K = D.raw.components.townLife.traffic;
      along.figs.forEach((f, n) => {
        const z = cz - g * n * K.escortGapM, p = f.group.position;
        p.set(cx, HA(cx, z), z);
        f.group.lookAt(cx, p.y, z + g);
        if (f.vehicle && global.VehicleForm) global.VehicleForm.animate(f.vehicle, dt, speed);
        if (onRunners(f, dt)) return;
        if (TLF && f.group.userData.body) TLF.animate(f.group.userData.body, { walking: speed > 0.3, speed }, dt);
      });
      you.x = cx + A.sideM; you.z = cz - g * A.behindM;
      you.yaw = out ? Math.PI : 0; you.pitch = -Math.atan2(A.eyeLiftM - 1.2, A.behindM) * 0.6;
      standJourney(false);
    }
    /*
     * ---- driving your trader's train (components.json world.drive, docs/js/drive.js):
     * the same ride, with you at the regulator. The trip is still the table's; the
     * drive only says where the train is, and calls onDue when a day's line is passed
     * (or, on the last day, when it has stopped at the platform) for the page to turn the night.
     */
    const DRV = () => w.drive;
    const lineX = () => (station ? station.trackX : w.station ? w.station.trackX : -(w.road.width / 2 + w.road.width * 0.9));
    /** The trip with one more hex past its far end, for the far station to stand in. */
    const farTrip = (tp) => ({ ...tp, n: tp.n + 1, hexes: at === tp.from ? [...tp.hexes, tp.hexes[tp.n - 1]] : [tp.hexes[0], ...tp.hexes] });
    const drivenS = () => Math.max(0, -along.drive.nose() / (SQ3 * R) - 0.5);
    /** Your trader as the one driving, with no name board: it would hang in the cab's roof. */
    function driverFigure() {
      if (!TLF) return null;
      const g = figure(seat, '', traderPlate(seat), 'worker');
      actors.remove(g); for (const m of g.children) if (m.userData.faceCamera) m.visible = false;
      return g;
    }
    function driveStart() {
      const f = traders.get(`${seat}`), tp = along.trip;
      if (!f || !f.vehicle || !w.station) { along.wants = false; return; }
      const gap = w.station.bufferGapM, near = station ? station.endZ - gap : signAt.z - gap;
      along.figs = [f]; along.figs.sig = f.sig;
      along.drive = global.Drive.stage({
        THREE, tp, along: JR().along, legs: along.legs, spec: DRV(), out: at === tp.from, fig: f.group, vehicle: f.vehicle, kit: D.raw.components.vehicleModel, you,
        stones: global.Surfaces ? roadSurface(DRV().line.surface, DRV().line.colour, DRV().line.surface.tileM) : null,
        line: { x: lineX(), near, far: -(tp.n + 1) * SQ3 * R - (station ? w.station.endZ - gap : near) }, heightAt: HA,
        props: w.station.props, bufferGapM: gap, stationEndZ: w.station.endZ, nearStands: !!station,
        names: { near: placeName(at), far: placeName(at === tp.from ? tp.to : tp.from) },
        driver: driverFigure(), load: (h, cb) => global.VehicleForm.load(THREE, h, cb), sound: (id, x) => { if (ws) ws.play(id, x); },
      });
      actors.add(along.drive.group);
      if (f.group.userData.tag) f.group.userData.tag.visible = false;      // its name board would hang in front of the driver
      placeTraffic();
    }
    /** Nothing the road's last piece grows stands in the far mast's town. */
    function clearFarTown() {
      const T = along && along.town; if (!T || !along.pieces) return;
      along.pieces.children.forEach((piece) => piece.children.filter((g) => g.isGroup).forEach((g) => [...g.children].filter((o) => Math.hypot(o.position.x - T.c.x, o.position.z - T.c.z) < T.reach).forEach((o) => g.remove(o))));
    }
    /**
     * The town the far mast belongs to, for the length of a trip (world.fly.town): what stands there on the table, in the
     * models it wears at home. Nothing in it can be pointed at or gone into, and what needs the water is left at home.
     */
    function farTownFor(place, mast) {
      const S = w.fly.town, who = t.seats.find((x) => x.place === place), src = who ? who.town : t.free && t.free[place], sea = Object.values((D.raw.ports.start || {}).waterside || {}).flat();
      if (!S || !src || !global.BuildingForm) return null;
      const views = src.buildings.filter((b) => !sea.includes(b.id)).map((b) => look({ kind: 'building', id: b.id, label: '' })).filter((v) => v.as === 'model');
      if (!views.length) return null;
      const sizes = views.map((v) => { const b = modelOf(v.id).bounds; return Math.hypot(Math.max(-b.x0, b.x1), Math.max(-b.z0, b.z1)); });
      const plan = global.Fly.farTown({ sizes, mast, berthM: w.airfield.mast.berthM, road: w.road.width / 2, spec: S, wet: (x, z) => !!ground && realHere(x, z) && coverHere(x, z) === 'water' }), group = new THREE.Group();
      group.name = 'far-town';
      plan.spots.forEach((p, n) => { if (p) group.add(model(views[n], { x: p.x, y: HA(p.x, p.z), z: p.z }, null, plan.c).group); });
      /* the road runs on from the trip's last hex into the middle of it */
      const z0 = zOf(along.trip.n + 1) + 2, z1 = plan.c.z;
      if (z1 < z0 && groundKit() && w.road.surface) group.add(realWay([Array.from({ length: 25 }, (_, i) => ({ x: 0, z: z0 + ((z1 - z0) * i) / 24 }))], w.road.width, w.road.surface, 0.1, HA));
      else if (z1 < z0) {
        const geo = new THREE.PlaneGeometry(w.road.width, z0 - z1, 1, 8); geo.rotateX(-Math.PI / 2);
        for (let q = geo.attributes.position, i = 0; i < q.count; i++) { const x = q.getX(i), z = (z0 + z1) / 2 + q.getZ(i); q.setXYZ(i, x, HA(x, z) + RA().lift * 2, z); }
        group.add(new THREE.Mesh(geo, new THREE.MeshLambertMaterial({ color: w.road.colour, polygonOffset: true, polygonOffsetFactor: -2 })));
      }
      return { ...plan, group, seenM: () => scene.fog.far };
    }
    /*
     * ---- flying your trader's airship (components.json world.fly, docs/js/fly.js): the same ride and the same trip, from
     * the mast beside the place on view to the mast at the road's other end, or back. The mast here is the town's own where
     * it has one (docs/js/airfield.js); one that is not there is stood beside the road for the trip.
     */
    function flyStart() {
      const f = traders.get(`${seat}`), tp = along.trip, FL = w.fly;
      if (!f || !f.vehicle || !f.air || !FL) { along.wants = false; return; }
      const out = at === tp.from, M = w.airfield.mast, own = airfield && (fields.find((x) => x.seat === seat) || fields.find((x) => x.seat === middle())), b = own && airfield.berth(own.seat, 'mast', clock);
      const beside = (x, s, yaw) => ({ x, z: zOf(s), yaw }), cup = (m) => ({ x: m.x + Math.sin(m.yaw) * M.cupM[0], z: m.z + Math.cos(m.yaw) * M.cupM[0], y: HA(m.x, m.z), yaw: m.yaw + Math.PI });
      const lee = Math.atan2(windDir.x, windDir.y), nearMast = own ? own.mast : beside(FL.mast.offRoadM, FL.mast.nearHexes, lee), farMast = beside(FL.mast.offRoadM, tp.n + FL.mast.farHexes, lee);
      /* a hangar behind the far mast, the side the ship does not lie, and never across the road */
      const HG = FL.mast.hangarM, side = [0, 1, 2, 3, 4].map((k) => (k * Math.PI) / 4).sort((a, b) => Math.cos(a - lee) - Math.cos(b - lee))[0];
      farMast.hangar = { x: farMast.x + Math.sin(side) * HG + HG * 0.35, z: farMast.z + Math.cos(side) * HG, yaw: side + Math.PI };
      const here = cup(own ? { ...nearMast, yaw: b.yaw - Math.PI } : nearMast), there = cup(farMast);
      const farTown = along.town = farTownFor(out ? tp.to : tp.from, farMast); clearFarTown();
      along.mast = own ? own.seat : null; along.figs = [f]; along.figs.sig = f.sig;
      along.drive = global.Fly.stage({
        THREE, tp, along: JR().along, legs: along.legs, spec: FL, out, fig: f.group, vehicle: f.vehicle, you, start: out ? here : there, target: out ? there : here, cupM: M.cupM[1],
        stand: own ? [farMast] : [nearMast, farMast], town: farTown, field: w.airfield, heightAt: HA, real: realHere, radius: R, rock: RA().props.mountain.colour,
        terrain: (k) => { const n = Math.max(0, Math.min(tp.n - 1, k)), c = countryOf(tp.hexes[at === tp.from ? n : tp.n - 1 - n].code); return { ...c, props: RA().props[c.id] }; },
        seaY: ground ? ground.seaY : -0.6, seed: `${tp.route}|${tp.to}|${tp.total}|${t.round}`, sweeps: !!f.vehicle.userData.vehicle.oars,
        driver: driverFigure(), load: (h, cb) => global.VehicleForm.load(THREE, h, cb), sound: (id, x) => { if (ws) ws.play(id, x); },
      });
      actors.add(along.drive.group);
      if (f.group.userData.tag) f.group.userData.tag.visible = false;
      placeTraffic();
    }
    /*
     * ---- driving the pump cart, the dog sled, the paddle steamer, the galley or a submarine (components.json world.rove,
     * docs/js/rove.js): the same ride and the same trip. The cart keeps to its rails and the sled to the road; a boat puts
     * out past the edge of the place's own ground and has its own water from there to the landing at the far end.
     */
    function roveStart() {
      const f = traders.get(`${seat}`), tp = along.trip, RV = w.rove, J = JR(), kind = along.rove, boat = !!global.Rove && global.Rove.wet(kind), HEX = SQ3 * R;
      if (!f || !f.vehicle || !RV || !global.Rove) { along.wants = false; along.rove = null; return; }
      const out = at === tp.from, edge = ground ? ground.half : R * SQ3 * 1.05, seaY = ground ? ground.seaY : -0.6, wet = [].concat(D.raw.ground.covers || []).find((c) => c.id === 'water') || null, gap = w.station ? w.station.bufferGapM : 3;
      const near = boat ? -(edge + RV.channel.edgeM) : kind === 'pump' ? (station ? station.endZ - gap - RV.kinds.pump.lengthM / 2 - 0.6 : signAt.z - gap) : signAt.z - (out ? 7 : 16); // past the stall and the signpost, dogs and all
      along.figs = [f]; along.figs.sig = f.sig; if (kind === 'sled' && f.group.userData.body) f.group.userData.body.visible = false;
      along.drive = global.Rove.stage({
        THREE, kind, tp, along: J.along, legs: along.legs, spec: RV, out, fig: f.group, vehicle: f.vehicle, you, near, span: boat ? tp.n * HEX : near - (zOf(tp.n) + (kind === 'pump' ? 2 : 3)), lineX: lineX(), heightAt: HA, real: realHere, edge, radius: R, seaY, rock: RA().props.mountain.colour,
        terrain: (k) => { const n = Math.max(0, Math.min(tp.n - 1, k)), c = countryOf(tp.hexes[at === tp.from ? n : tp.n - 1 - n].code); return { ...c, props: RA().props[c.id] }; },
        water: { map: wet && global.Surfaces ? roadSurface(wet.surface, RV.channel.colour, wet.surface.tileM, 0.45) : null, tileM: wet && wet.surface ? wet.surface.tileM : 6, colour: RV.channel.colour },
        seed: `${tp.route}|${tp.to}|${tp.total}|${t.round}`, kit: D.raw.components.vehicleModel, line: DRV().line, stones: global.Surfaces ? roadSurface(DRV().line.surface, DRV().line.colour, DRV().line.surface.tileM) : null, nearStands: !!station,
        gate: (p, name, H0) => { const g = J.gate(THREE, RA(), p, H0, RA().gate.colour, (txt) => labelTexture(txt, true), name); g.position.x = p.x; return g; },
        names: { near: placeName(at), far: placeName(out ? tp.to : tp.from) },
        load: (h, cb) => global.VehicleForm.load(THREE, { base: D.raw.components.vehicleModel.heroes.base, ...h }, cb),
        driver: kind === 'pump' ? null : driverFigure(), sound: (id, x) => { if (ws) ws.play(id, x); },
      });
      actors.add(along.drive.group);
      f.group.traverse((c) => { if (c.userData.faceCamera) c.visible = false; }); // its name board would hang in front of the driver
      if (boat) dome.setFlood(seaY - 6, seaY - 7); // floodwater never lies over the deck
      placeTraffic(); standJourney(true);
    }
    /*
     * ---- out with the nets (components.json world.fish, docs/js/fishing.js): your town's own fishing boat with you at the
     * tiller. The day, the dice and the crates are the table's; the outing only says how each cast went (o.onMark).
     */
    let outing = null; // your trip out in the fishing boat
    const fishBlank = (x, z) => roadKnown.some((r) => { if (r.known) return false; const b = roadCentre(r.step); return Math.hypot(x - b.x, z - b.z) < R; });
    function fishBerth() {
      if (!ground || !global.Fishing) return null;
      const near = spots.has(seat) ? spots.get(seat).c : centreOf(null);
      /* off the landing, the building sites and the rest that stand in the shallows, where there is water enough without them */
      const keep = standing().filter((q) => !q.way), wet = (x, z) => coverHere(x, z) === 'water' && !fishBlank(x, z), off = (x, z) => wet(x, z) && !onBlack(x, z, 3) && !keep.some((q) => Math.hypot(q.x - x, q.z - z) < (q.r || 4));
      return global.Fishing.berth(off, ground.half, near, w.fish) || global.Fishing.berth(wet, ground.half, near, w.fish);
    }
    function fishStart(o) {
      if (outing) return null;
      const start = fishBerth(), mode = (D.raw.sea.catch.modes || [])[0]; if (!start || !TRF || !mode) return 'No water here is wide enough to fish.';
      const spec = TRF.lookOf(D, mode).spec, G = D.raw.components.townLife.life.birds.kinds.find((b) => b.id === 'gull') || D.raw.components.townLife.life.birds.kinds[0], ink = (q) => global.SceneLife.paint(D, q);
      const g = new THREE.Group(), v = TRF.vehicle(THREE, spec, {}); g.add(v); g.userData.vehicle = v; actors.add(g);
      const air = (dome && dome.state) || {}, wx = o && o.weather ? o.weather : { windy: (air.wind || 0) > w.fish.weather.from.wind, rain: (air.rain || 0) > w.fish.weather.from.rain, mist: (air.mist || 0) > w.fish.weather.from.mist };
      leave(); setRide(false); if (aloft.on) setAloft(false);
      const was = { x: you.x, z: you.z, yaw: you.yaw, pitch: you.pitch };
      outing = global.Fishing.stage({
        THREE, spec: w.fish, you, fig: g, vehicle: v, driver: driverFigure(), gear: { id: w.fish.gear.model, base: D.raw.components.vehicleModel.heroes.base || 'models/vehicles/' }, load: (h, cb) => global.VehicleForm.load(THREE, h, cb),
        level: HA, wet: (x, z) => coverHere(x, z) === 'water' && !fishBlank(x, z) && !onBlack(x, z, 0.8), half: ground.half, start, wind: { x: windDir.x, z: windDir.y }, weather: wx,
        casts: o && o.casts !== undefined ? o.casts : D.raw.sea.catch.byHand.casts, seed: (o && o.seed) || `${at}|${t.round}|${seat}`, onMark: o && o.onMark, kind: o && o.kind, gull: { spanM: G.spanM, col: ink(G.colour), wing: ink(G.wing) },
        hand: D.raw.components.personModel.heroes.handBone, sound: (id, x) => { if (ws) ws.play(id, x); },
      });
      outing.fig = g; outing.was = was; outing.fogScale = w.fish.fog || 1; actors.add(outing.group); if (edges) edges.visible = false; you.keys.clear(); placeTraffic();
      return null;
    }
    function fishStop() { if (!outing) return; const o = outing; outing = null; if (edges) edges.visible = true; o.dispose(); actors.remove(o.group); actors.remove(o.fig); Object.assign(you, o.was); you.keys.clear(); placeTraffic(); }
    function driveStop() { if (along.rove) floodHere(); actors.remove(along.drive.group); along.drive.dispose(); traders.delete(`${seat}`); actors.remove(along.figs[0].group); you.keys.clear(); }
    /*
     * ---- walking the road with your hero (components.json world.walkRoad, P-113):
     * the same road in pieces round you, on foot. The page hands in the leg the
     * table would let your hero walk today (Heroes.legPlan): where you start (d0,
     * hexes out from the place on view), how far the pace track lets you go (dMax)
     * and where each hex of the leg is entered (entries). You walk it yourself,
     * between the road's verges; the page makes the move when you camp.
     */
    const WRK = () => w.walkRoad;
    function footStart(o) {
      const J = JR(); if (!J || !WRK()) return 'walking the road is not in this page';
      if (at !== o.from && at !== o.to) return 'you are at neither end of the road';
      if (inside) leave();
      if (ride.on) setRide(false);
      if (aloft.on) setAloft(false);
      along = { on: true, foot: true, trip: { ...o, legsLeft: o.daysLeft, total: 1 }, d: o.d0, legs: 0, tween: null, figs: [], pieces: null, key: '', gate: null, lastS: null };
      build();
      const out = o.to !== at;
      you.x = w.road.width * 0.25; you.z = zOf(o.d0); you.yaw = out ? Math.PI : 0; you.pitch = -0.05;
      return null;
    }
    /** Hold you on the road: no further than the pace track lets you, no further back than a step behind where you started, and between the verges. */
    function footStep() {
      const A = WRK(), o = along.trip, out = o.to !== at;
      const lo = out ? o.d0 - A.backHexes : o.dMax, hi = out ? o.dMax : o.d0 + A.backHexes;
      let d = -you.z / (SQ3 * R) - 0.5;
      if (d < lo || d > hi) { d = Math.max(lo, Math.min(hi, d)); you.z = zOf(d); edgeAt = performance.now(); along.wall = (out ? d >= hi : d <= lo); }
      else along.wall = false;
      const cx = A.corridorRadii * R;
      if (Math.abs(you.x) > cx) { you.x = Math.sign(you.x) * cx; edgeAt = performance.now(); }
      along.d = d;
      standJourney(false);
    }
    /** How far you have come today: hexes entered of the leg, and whether you stand at the end the pace track allows. */
    function footState() {
      if (!along || !along.foot) return null;
      const o = along.trip, out = o.to !== at, e = WRK().entryEps;
      const n = o.entries.filter((x) => (out ? along.d > x + e : along.d < x - e)).length;
      return { d: along.d, n, of: o.entries.length, wall: !!along.wall, atEnd: Math.abs(along.d - o.dMax) < WRK().endHexes, arrives: !!o.arrives };
    }
    /** Where the compass points: the signpost, or while you ride the town the road goes to; and real north where there is real ground. */
    function compass() {
      const f = { x: Math.sin(you.yaw), z: Math.cos(you.yaw) }, r = { x: -Math.cos(you.yaw), z: Math.sin(you.yaw) };
      const rel = (vx, vz) => Math.atan2(vx * r.x + vz * r.z, vx * f.x + vz * f.z);
      let target = null;
      if (along && along.on) {
        const out = at === along.trip.from, z = out ? zOf(along.trip.n) : 0;
        target = { kind: 'town', name: placeName(along.trip.to), angle: rel(0 - you.x, z - you.z), days: along.trip.legsLeft };
      } else if (route() && !inside) {
        target = { kind: 'sign', name: placeName(route().between.find((x) => x !== at)), angle: rel(signAt.x - you.x, signAt.z - you.z), m: Math.round(Math.hypot(signAt.x - you.x, signAt.z - you.z)) };
      }
      let north = null;
      if (ground) { const b = (ground.bearing * Math.PI) / 180; north = rel(-Math.sin(b), -Math.cos(b)); }
      return { target, north };
    }

    /*
     * The road out of the place on view as your seat knows it (docs/js/unknownground.js,
     * ADVENTURE.md step 4): a hex your hero has not walked is blank parchment, and what a
     * roll left on one you have walked stands where it was found. Only with heroes.
     */
    let roadKnown = [], roadHeard = [];
    const roadCentre = (step) => ({ x: 0, z: -(step + 1) * R * Math.sqrt(3) });
    /* how high the line lies: on the ground, and over the blank parchment a hex you have not walked is covered with - whoever laid it has been there */
    const railY = (x, z) => H(x, z) + (w.unknown && roadKnown.some((k) => !k.known && Math.abs(z - roadCentre(k.step).z) < R * Math.sqrt(3) / 2 + 0.5) ? w.unknown.lift : 0);
    function standUnknown() {
      roadKnown = []; roadHeard = [];
      const UG = global.UnknownGround, rt = route();
      if (!UG || !me().hero || !rt || !w.unknown) return;
      roadKnown = UG.road(t, seat, rt.id, at);
      const spec = w.unknown, pal = D.raw.palette || {};
      const tag = (text, p, face) => {
        const g = new THREE.Group();
        const m = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 0.62), new THREE.MeshBasicMaterial({ map: labelTexture(text, true), side: THREE.DoubleSide }));
        g.add(m); g.position.set(p.x, p.y, p.z); g.lookAt(face.x, p.y, face.z);
        return { group: g, pick: [] };
      };
      const monster = (lair, p, face) => {
        const fig = lairFigure(lair, p, face);
        if (fig) return { group: fig.group, pick: [] };
        const pid = lair.monster ? `monster-${lair.monster}` : null, plate = pid ? art()[pid] || null : null;
        const c = cutout({ as: 'cutout', plate, src: plate ? `../book/art/${pid}-s.jpg` : null, height: spec.lair.height, aspect: spec.lair.aspect, label: `${lair.name} - lair`, faint: false, small: false }, p, { kind: 'lair', lair: lair.id }, face);
        return { group: c.group, pick: [] };
      };
      const made = UG.stand({
        THREE, list: roadKnown, centreOf: roadCentre, radius: R, heightAt: H, flat: !ground, spec, torn: landLook() ? global.GroundForm.noise(THREE) : null,
        colours: {
          tallow: ((pal.paper || {}).tallow || {}).hex || w.sky.day, soot: ((pal.ink || {}).soot || {}).hex || w.sky.night,
          cloth: ((pal.inks || {}).oxide || {}).hex || w.sky.dusk, terrain: (code) => terrainColour(code), rock: () => new THREE.Color(terrainColour('mountain')).multiplyScalar(1.05).getHex(),
        },
        monster, tag,
      });
      stage.add(made.group);
      roadHeard = UG.heard(roadKnown, roadCentre, spec);
      /* a monster slain on this road lies where it fell a while (components.json monsterFigure.fallenHoldS); one gone any other way is forgotten */
      const now = performance.now(), MFK = D.raw.components.monsterFigure || {};
      for (const [id, f] of lairFigs) {
        if ((t.lairs || []).some((l) => l.id === id)) continue;
        const fought = f.fightSeat !== null && f.fightSeat !== undefined ? (t.seats[f.fightSeat].hero || {}).fought : null;
        if (!f.fallen && fought && fought.how === 'slain' && fought.monster === f.monster) f.fallen = now;
        if (f.fallen && now - f.fallen < (MFK.fallenHoldS || 0) * 1000 && f.route === rt.id) stage.add(f.group);
        else lairFigs.delete(id);
      }
    }

    /*
     * A monster on its lair's hex as a body, not a card (docs/js/monsterform.js): only
     * a monster whose record has a `figure`, and not under ?sculpt=off. Kept across
     * builds by the lair's id, so a battle's blows and a death play through the moves.
     */
    const lairFigs = new Map();
    function lairFigure(lair, p, face) {
      const MF = global.MonsterForm, m = lair.monster ? (D.raw.monsters.monsters || []).find((x) => x.id === lair.monster) : null;
      if (!MF || !MF.can(m) || sculptAsked === 'off' || sculptAsked === 'built') return null;
      let f = lairFigs.get(lair.id);
      if (!f) {
        f = MF.make(THREE, m, { roll: (lair.hex || 0) * 0.13 % 1 });
        f.data = { kind: 'lair', lair: lair.id };
        const tag = new THREE.Mesh(new THREE.PlaneGeometry(4.4, 0.62), new THREE.MeshBasicMaterial({ map: labelTexture(`${lair.name} - lair`, true), side: THREE.DoubleSide }));
        tag.position.y = f.A.Hh * 1.35 + 0.6; tag.userData = { faceCamera: true };
        f.group.add(tag);
        f.restYaw = f.yaw = Math.atan2(face.x - p.x, face.z - p.z);
        lairFigs.set(lair.id, f);
      }
      f.route = route() ? route().id : null;
      f.group.position.set(p.x, p.y || 0, p.z);
      if (lair.battle !== undefined && lair.battle !== null) f.fightSeat = lair.battle;
      return f;
    }
    function stepLairs(dt, now) {
      if (!lairFigs.size || !global.MonsterForm) return;
      const MF = global.MonsterForm;
      for (const [id, f] of lairFigs) {
        if (!f.group.parent) continue;
        const lair = (t.lairs || []).find((l) => l.id === id) || null, st = MF.state(t, lair, f);
        if (st.is === 'fight') f.fightSeat = st.seat;
        if (Math.hypot(f.group.position.x - you.x, f.group.position.z - you.z) > D.raw.components.animalModel.heroes.animateWithinM && st.is !== 'fallen') continue;
        MF.step(f, dt, { you, now: now / 1000 }, st);
      }
    }

    /* Your hero (docs/js/hero.js): the character's plate, standing by your town hall at home,
       on the road at the share of the journey walked, or at the far place when you look round it. */
    let heroFig = null;
    function placeHero() {
      const h = me().hero;
      const want = (() => {
        if (!h) return null;
        /* while you walk the road you are the hero, so the figure is not drawn */
        if (along && along.foot) return null;
        if (h.road) {
          /* on the hex they stand on, on the road out of the place on view (the column of hexes unknownground.js lays) */
          const rt = D.raw.places.routes.find((x) => x.id === h.road.route);
          if (!rt || !rt.between.includes(at)) return null;
          const left = h.road.order.length - h.road.next, label = `${h.name}, to ${placeName(h.road.to)}: ${left} hex${left === 1 ? '' : 'es'}`;
          if (h.road.hex === null || h.road.hex === undefined) return { label, x: w.road.width * 0.25, z: signAt.z - R * 0.2 };
          const step = rt.between[0] === at ? h.road.hex : rt.ground.length - 1 - h.road.hex;
          return { label, x: (w.unknown || {}).heroAcross || w.road.width, z: roadCentre(step).z };
        }
        /* at home: in the open ground where you first stand, a step from the town's buildings */
        if (h.at === me().place && home()) return { label: `${h.name}, your hero`, x: 2.2, z: R * 0.15 };
        if (h.at === at && !home()) return { label: `${h.name}, your hero`, x: stallAt.x + 3, z: stallAt.z + 3 };
        return null;
      })();
      if (!want) { if (heroFig) { actors.remove(heroFig.group); heroFig = null; } return; }
      if (!heroFig || heroFig.label !== want.label) {
        const from = heroFig ? heroFig.group.position.clone() : new THREE.Vector3(want.x, 0, want.z);
        if (heroFig) actors.remove(heroFig.group);
        heroFig = { group: figure(seat, want.label, h.plate), label: want.label, hero: true };
        heroFig.group.position.copy(from);
      }
      heroFig.to = new THREE.Vector3(want.x, 0, want.z);
    }

    /* Computer players: a figure each, walking to where their next move is made. */
    const walkers = new Map();
    function walker(i) {
      if (!walkers.has(i)) walkers.set(i, { seat: i, group: figure(i, `${t.seats[i].name}${t.seats[i].person ? '' : ' (computer)'}`), to: null, placed: false });
      return walkers.get(i);
    }
    /** Send seat i's figure towards where move `a` is made. Returns the spot, or null if their town is out of sight. */
    function walkTo(i, a) {
      const at = spotOf(i, a);
      if (!at) return null;
      const f = walker(i);
      if (!f.placed) { const h = spotOf(i, null); f.group.position.set(h.x, H(h.x, h.z), h.z); f.placed = true; }
      /* stand a step short of the thing, on the side towards the middle of its hex */
      const c = centreOf(hexOfSeat(i) === undefined ? null : hexOfSeat(i));
      const dx = c.x - at.x, dz = c.z - at.z, d = Math.hypot(dx, dz) || 1, back = at === stallAt ? 3 : 4;
      f.to = new THREE.Vector3(at.x + (dx / d) * back + (at === stallAt ? (i % 2 ? 2.2 : -2.2) : 0), 0, at.z + (dz / d) * back);
      return at;
    }
    const arrived = (i) => { const f = walkers.get(i); if (!f || !f.to) return true; const p = f.group.position; return Math.hypot(p.x - f.to.x, p.z - f.to.z) < 0.3; };

    function stepActors(dt) {
      const movers = [...walkers.values()];
      movers.push(...traders.values());
      if (heroFig) movers.push(heroFig);
      for (const f of movers) {
        if (!f.to) continue;
        if (along && along.on && along.figs.includes(f)) continue;   // the cart you ride with is moved by alongStep
        if (f.air) { flyStep(f, dt); if (f.vehicle) global.VehicleForm.animate(f.vehicle, dt, f.speed || 0); continue; }
        const p = f.group.position, d = Math.hypot(p.x - f.to.x, p.z - f.to.z), CR = D.raw.components.townLife.traffic.creep;
        /* a trader on the road creeps the hours' share of its leg at its own pace (townLife.traffic.creep); a fresh view or a long jump catches up fast */
        const st = f.creep && CR && d < CR.jumpOverM ? CR.paceMps * dt : w.figure.walkSpeed * dt * (f.fast || f.hero ? 3 : 1);
        if (d > 0.01) { const k = Math.min(1, st / d); p.x += (f.to.x - p.x) * k; p.z += (f.to.z - p.z) * k; }
        p.y = f.rail ? railY(p.x, p.z) : f.boat ? rides(p.x, p.z, 2 * Math.atan2(f.group.quaternion.y, f.group.quaternion.w), (f.hull || {}).lengthM, (f.hull || {}).beamM || 0) : H(p.x, p.z);
        /* a vehicle rolls, walks its team, turns its propellers and smokes at the pace it is going (docs/js/vehicleform.js) */
        if (f.vehicle && global.VehicleForm) global.VehicleForm.animate(f.vehicle, dt, d > 0.01 ? Math.min(st, d) / Math.max(dt, 1e-3) : 0);
        if (f.boat) { if (d > 0.3) f.group.lookAt(f.to.x, p.y, f.to.z); continue; }
        if (f.rail) {
          /* a train is one stiff length on the line, tipped the way the ground under its two ends is */
          const way = d > 0.3 ? Math.sign(f.to.z - p.z) || 1 : f.back ? 1 : -1, len = (f.vehicle && f.vehicle.userData.vehicle.length) || 1;
          f.group.lookAt(p.x, p.y + (p.y - railY(p.x, p.z - way * len)) / len, p.z + way); continue;
        }
        /* a figure turns to face the way it walks, and when it stops, faces you - unless it walks a cart, wagons or a sled, which stand along the road */
        const look = d > 0.3 ? f.to : f.vehicle ? new THREE.Vector3(p.x, 0, p.z + (f.back ? 1 : -1)) : new THREE.Vector3(you.x, 0, you.z);
        f.group.lookAt(look.x, p.y, look.z);
        if (onRunners(f, dt)) continue;
        if (TLF && f.group.userData.body) TLF.animate(f.group.userData.body, { walking: d > 0.3, speed: st / Math.max(dt, 1e-3) }, dt);
      }
    }

    /*
     * A hero's other form (docs/js/formchange.js, characters.json figure.forms): the table says which one each
     * hero stands in, and when it changes, the figure on the stage changes in its own mist - yours and any
     * other player's. Where your hero is not a figure (you walk the road as them), the mist is round you.
     */
    const formOf = new Map(), changes = [];
    function seeForms() {
      if (!FCH || !FCH.on(D)) return;
      t.seats.forEach((s, i) => {
        const f = s.hero ? FCH.of(D, s.hero) : null, was = formOf.get(i);
        if (!f) return;
        formOf.set(i, f.now.id);
        if (was === undefined || was === f.now.id) return;
        const recs = [walkers.get(i), i === seat ? heroFig : null].filter((r) => r && r.group.visible);
        if (!recs.length && i === seat && !inside && !aloft.on) recs.push(null);
        for (const rec of recs) changeForm(i, rec, f);
      });
    }
    function changeForm(i, rec, f) {
      const FM = FCH.spec(D), M = D.raw.components.personModel.heroes.models[f.now.model] || {};
      const c = { i, rec, fx: FCH.create(THREE, D, FM.effects[f.change], M.heightM), next: null, at: rec ? rec.group.position : new THREE.Vector3(you.x, H(you.x, you.z), you.z) };
      if (rec) {
        c.next = figure(i, rec.label || `${t.seats[i].name}${t.seats[i].person ? '' : ' (computer)'}`, rec.hero ? t.seats[i].hero.plate : undefined);
        c.next.visible = false;
        /* the change is made to be seen: turn to your own hero, if they are near and out of the picture */
        if (i === seat && !aloft.on && !inside && !(along && along.on)) c.turn = 0.7;
      }
      actors.add(c.fx.group); changes.push(c);
      if (ws) ws.deed('change', rec ? { x: c.at.x, z: c.at.z } : null);
    }
    function stepForms(dt) {
      for (const c of changes.slice()) {
        const cur = !c.rec || c.rec === heroFig || walkers.get(c.i) === c.rec;
        if (!c.rec) c.at.set(you.x, H(you.x, you.z), you.z); else if (cur) c.at = c.rec.group.position;
        c.fx.group.position.copy(c.at); c.fx.group.visible = !inside && (!c.rec || !cur || c.rec.group.visible);
        if (c.turn > 0) {
          c.turn -= dt;
          const want = Math.atan2(c.at.x - you.x, c.at.z - you.z), off = Math.atan2(Math.sin(want - you.yaw), Math.cos(want - you.yaw));
          if (Math.abs(off) > 0.3) you.yaw += off * Math.min(1, dt * 7);
        }
        /* the new figure stands into its pose unseen before the mist shows it: a model starts with its arms held out */
        const body = c.next && c.next.userData.body, here = !body || !!body.userData.hero || sculptAsked === 'off';
        if (body && here) { TLF.animate(body, { walking: false }, dt); c.posed = (c.posed || 0) + dt; }
        const step = c.fx.update(dt, !c.next || (here && (!body || c.posed > 0.4)), camera);
        if (step.swap && c.next) {
          if (cur) {
            c.next.position.copy(c.rec.group.position); c.next.quaternion.copy(c.rec.group.quaternion); c.next.visible = c.rec.group.visible;
            actors.remove(c.rec.group); c.rec.group = c.next;
          } else actors.remove(c.next);   // the figure was put away or stood afresh meanwhile, and that one already wears the form
          c.next = null;
        }
        if (step.done) { actors.remove(c.fx.group); c.fx.dispose(); changes.splice(changes.indexOf(c), 1); }
      }
    }

    /* ---- going inside: through a door, into the building's own room (roomOf) */
    let inside = null;    // { key, id, room, toRoom, fromRoom, I, floorY, picks, data }
    const doorKey = (g) => `${g.userData.doorway.id}@${g.position.x.toFixed(2)},${g.position.z.toFixed(2)}`;
    const doorways = () => stage.children.filter((g) => g.userData && g.userData.doorway);
    const V3 = THREE.Vector3;
    /** A doorway group's room frame: world <-> room-local matrices. */
    function frameOf(g) {
      g.updateMatrixWorld(true);
      const toWorld = g.matrixWorld.clone().multiply(roomOf(g.userData.doorway.id).matrix);
      return { toWorld, toRoom: toWorld.clone().invert() };
    }
    /* A building whose sculpted model has an `inside` (the cathedral, the Observatory) is entered into that full-size hall instead,
       drawn in a scene of its own (docs/js/cathedral.js, docs/js/observatory.js). Loaded once a model, when its door is first near. */
    const grands = new Map();   // model id -> Cathedral or Observatory instance
    const makerOf = (S) => (S.kind === 'observatory' ? (global.Observatory && global.Observatory.on(w.observatory) ? global.Observatory : null) : S.kind === 'college' ? (global.College && global.College.on(w.college) ? global.College : null) : global.Cathedral || null);
    /** The town whose sky it is: the place on view, by name and by where it really is on the Earth (none for a made-up place). */
    const skyPlace = () => ({ name: placeName(at), ...(earthOf(at) || {}) });
    /** Real north on the ground, as compass() has it; straight up the page where there is no real ground. */
    const northOf = () => { const b = ground ? (ground.bearing * Math.PI) / 180 : 0; return { x: -Math.sin(b), z: -Math.cos(b) }; };
    let still = false;   // the page has something over the whole screen (the telescope), so nothing here is drawn
    let organClockFn = null, grandScan = 0;
    function grandOf(id, start) {
      const h = heroSpecOf(id);
      const maker = h && h.spec.inside && makerOf(h.spec.inside);
      if (!maker) return null;
      if (!grands.has(h.mid)) {
        if (!start) return null;
        grands.set(h.mid, maker.create(THREE, { spec: h.spec.inside, base: h.base, renderer, TownLife: global.TownLife, people: me().peopleId, phone: onPhone, raw: D.raw, place: skyPlace }));
      }
      const c = grands.get(h.mid);
      if (c.onRoom && !c.told) { c.told = true; c.onRoom((name) => { if (handle.onRoom) handle.onRoom({ hall: name }); }); }
      return c.failed ? null : c;
    }
    /** Into the hall: its west door on the built door, you just inside it, facing the far end. */
    function enterGrand(g, c) {
      const id = g.userData.doorway.id, R0 = roomOf(id), fr = frameOf(g), r = R0.I.room, Si = c.spec, door = r.doors[0];
      const gw = fr.toWorld.clone().multiply(new THREE.Matrix4().makeTranslation(door.x, r.floor, r.d / 2 - Si.doorZ));
      const seatOf = g.userData.doorway.data && t.seats[g.userData.doorway.data.seat];
      c.place(gw, (seatOf && seatOf.peopleId) || me().peopleId);
      const p = new V3(Si.enterAt[0], 0, Si.enterAt[1]).applyMatrix4(gw), ahead = new V3(Si.enterAt[0], 0, Si.enterAt[1] - 5).applyMatrix4(gw);
      you.x = p.x; you.z = p.z; you.yaw = Math.atan2(ahead.x - p.x, ahead.z - p.z); you.pitch = 0.08;
      camera.fov = FOV; camera.updateProjectionMatrix();
      return { inst: c, toWorld: gw, toLocal: gw.clone().invert(), floorY: p.y };
    }
    function enter(g, at) {
      if (ride.on) setRide(false);
      const gc = grandOf(g.userData.doorway.id, true);
      if (gc && gc.ready) {
        const id = g.userData.doorway.id, fr = frameOf(g), gr = enterGrand(g, gc);
        g.visible = false;
        inside = { key: doorKey(g), id, room: null, ...fr, I: roomOf(id).I, floorY: gr.floorY, picks: [], data: g.userData.doorway.data, grand: gr, g };
        if (handle.onRoom) handle.onRoom({ id, data: inside.data });
        return;
      }
      const id = g.userData.doorway.id, R0 = roomOf(id), fr = frameOf(g), r = R0.I.room;
      const room = R0.group.clone(true);
      room.matrixAutoUpdate = false; room.matrix.copy(g.matrixWorld); room.updateMatrixWorld(true);
      const picks2 = [];
      room.traverse((o) => { if (o.isMesh) { o.userData = g.userData.doorway.data; picks2.push(o); } });
      scene.add(room);
      g.visible = false;
      const door = at || r.doors[0];
      const p = new V3(door.x, 0, r.d / 2 - kitOf().interior.wallM - 0.35).applyMatrix4(fr.toWorld);
      camera.fov = kitOf().interior.fovDeg; camera.updateProjectionMatrix();
      const ahead = new V3(door.x, 0, -r.d).applyMatrix4(fr.toWorld);
      you.x = p.x; you.z = p.z; you.yaw = Math.atan2(ahead.x - p.x, ahead.z - p.z); you.pitch = -0.12;
      inside = { key: doorKey(g), id, room, ...fr, I: R0.I, floorY: p.y + r.floor, picks: picks2, data: g.userData.doorway.data, g, waitGrand: !!gc };
      if (handle.onRoom) handle.onRoom({ id, data: inside.data });
    }
    function leave(door) {
      if (!inside) return;
      if (inside.keep) { castleLeave(); return; }
      if (inside.maze) { mazeLeave(); return; }
      if (inside.grand && inside.grand.inst.close) inside.grand.inst.close();
      const r = inside.I.room, d = door || r.doors[0], K = kitOf().interior;
      const p = new V3(d.x, 0, r.d / 2 + K.enter.standM).applyMatrix4(inside.toWorld);
      const away = new V3(d.x, 0, r.d * 2).applyMatrix4(inside.toWorld);
      you.x = p.x; you.z = p.z; you.yaw = Math.atan2(away.x - p.x, away.z - p.z); you.pitch = -0.05;
      if (inside.room) scene.remove(inside.room);
      camera.fov = FOV; camera.updateProjectionMatrix();
      for (const g of doorways()) if (doorKey(g) === inside.key) g.visible = true;
      inside = null;
      if (handle.onRoom) handle.onRoom(null);
    }
    /** Did the step from (px, pz) to where you are now cross a door's line, from outside? */
    function throughDoor(px, pz) {
      const K = kitOf().interior;
      for (const g of doorways()) {
        const fr = frameOf(g), r = roomOf(g.userData.doorway.id).I.room;
        const a = new V3(px, 0, pz).applyMatrix4(fr.toRoom), b = new V3(you.x, 0, you.z).applyMatrix4(fr.toRoom);
        for (const dr of r.doors) {
          if (Math.abs(b.x - dr.x) < dr.w / 2 && a.z > r.d / 2 && a.z < r.d / 2 + K.enter.reachM + 0.5 && b.z <= r.d / 2) return { g, dr };
        }
      }
      return null;
    }
    /** Walking about a room: kept off the walls and the furniture, and out through a door. */
    function walkInside(px, pz) {
      if (inside.keep) { castleStep(); return; }
      if (inside.maze) { mazeStep(); return; }
      if (inside.grand) {
        const G = inside.grand, a = new V3(px, 0, pz).applyMatrix4(G.toLocal), b = new V3(you.x, 0, you.z).applyMatrix4(G.toLocal);
        const s = G.inst.walk({ x: a.x, z: a.z }, { x: b.x, z: b.z });
        if (s.exit) { leave(); return; }
        const w2 = new V3(s.x, 0, s.z).applyMatrix4(G.toWorld);
        you.x = w2.x; you.z = w2.z; if (s.y !== undefined) inside.floorY = G.floorY + s.y;
        return;
      }
      const r = inside.I.room, K = kitOf().interior, m = 0.3;
      const b = new V3(you.x, 0, you.z).applyMatrix4(inside.toRoom);
      const [iw, id] = r.inner;
      for (const dr of r.doors) if (Math.abs(b.x - dr.x) < dr.w / 2 - 0.1 && b.z > id / 2) { leave(dr); return; }
      const blocked = inside.I.furniture.some((f) => Math.abs(b.x - f.x) < f.w / 2 + 0.25 && Math.abs(b.z - f.z) < f.d / 2 + 0.25);
      if (blocked) { you.x = px; you.z = pz; return; }
      const inDoor = r.doors.some((dr) => Math.abs(b.x - dr.x) < dr.w / 2 - 0.1);
      b.x = Math.max(-iw / 2 + m, Math.min(iw / 2 - m, b.x));
      b.z = Math.max(-id / 2 + m, Math.min(inDoor ? id / 2 + K.wallM + 0.2 : id / 2 - m, b.z));
      const w2 = b.applyMatrix4(inside.toWorld);
      you.x = w2.x; you.z = w2.z;
    }
    /** For a proof or a tool: go into the nth building with id `id` that stands here, or come out. */
    function goInside(id, n) {
      if (inside) leave();
      const g = doorways().filter((x) => x.userData.doorway.id === id)[n || 0];
      if (!g) return false;
      enter(g);
      return true;
    }

    /* ---- the player: eye height, walking, looking */
    const you = { x: 0, z: R * 0.25, yaw: Math.PI, pitch: -0.05, keys: new Set(), pad: new Set() };
    /*
     * From beside a train, a pump cart or a sled, the view runs along next to the way, where trees stand: nothing tall is
     * drawn between it and what you drive, or it would sweep through them. The strip opens as you go outside and closes as
     * you come in, both a cut of the camera, so no tree is seen to go. The land itself, and every other view, is as it was.
     */
    let openAs = null;
    function openView() {
      const d = along && along.drive && !inside && !outing ? along.drive : null, FF = global.FloraForm, G = RA() && RA().glade;
      if (!FF || !FF.glade || !G) return;
      let g = null;
      if (d && d.view === 'outside' && !along.air && !(along.rove && global.Rove.wet(along.rove))) {
        const V = d.looks(), turn = Math.PI / 180;
        g = { x: along.rove === 'sled' ? 0 : lineX(), halfM: V.awayM * Math.cos((V.pitchDeg || 0) * turn) * Math.abs(Math.sin((V.yawDeg || 0) * turn)), tallM: G.tallM, crown: G.crown };
      }
      const turned = FF.glade(g);
      if (along && along.pieces && (turned || openAs !== along.pieces)) { along.pieces.traverse((m) => { if (m.userData.tallM) m.visible = !FF.inGlade(m.parent.position.x, m.userData.tallM); }); openAs = along.pieces; }
    }
    function look3() {
      openView();
      if (outing) { outing.camera(camera); return; }
      if (along && along.drive && !inside) { along.drive.camera(camera); return; }
      camera.position.set(you.x, (inside ? inside.floorY : along && along.on && !along.foot ? HA(you.x, you.z) + RA().eyeLiftM : along && along.foot ? HA(you.x, you.z) : inKeep() ? castleY() : inRuin() ? ruinY() : inLost() ? lostY() : H(you.x, you.z) + mazeLift(you.x, you.z)) + (along && along.on && !along.foot ? 0 : ride.on && !inside ? rideEye() : w.eyeHeight) + (you.lift || 0), you.z);
      const dir = new THREE.Vector3(Math.sin(you.yaw) * Math.cos(you.pitch), Math.sin(you.pitch), Math.cos(you.yaw) * Math.cos(you.pitch));
      const aim = camera.position.clone().add(dir);
      /* the bird's-eye view (2.4): straight up over where you stand, looking down the way you face */
      const k = aloft.k * aloft.k * (3 - 2 * aloft.k);
      if (k > 0) {
        const A = AK(), h = R * A.heightR, back = h / Math.tan((-A.pitchDeg * Math.PI) / 180), gy = H(you.x, you.z);
        const up = new THREE.Vector3(you.x - Math.sin(you.yaw) * back, gy + h, you.z - Math.cos(you.yaw) * back);
        camera.position.lerp(up, k);
        aim.lerp(new THREE.Vector3(you.x, gy, you.z), k);
      }
      camera.lookAt(aim);
    }
    /* ---- the bird's-eye view (GOOD-TO-GREAT 2.4, components.json townLife.aloft): lifted, or on foot, kept in the browser */
    const AK = () => D.raw.components.townLife.aloft;
    const ALOFT = 'game1.world.aloft';
    const aloft = { on: false, k: 0, hover: null, pointer: null };
    try { aloft.on = global.localStorage.getItem(ALOFT) === '1'; aloft.k = aloft.on ? 1 : 0; } catch (e) { /* on foot */ }
    function setAloft(on) {
      on = !!on;
      if (on && outing) return;
      if (on && inside) leave();
      if (on && inKeep()) castleLeave();
      if (on && inRuin()) { const g = ruinSpot(w.ruin.site.gate[0], w.ruin.site.gate[1] + 3); you.x = g.x; you.z = g.z; ruinGone(); }
      if (on && inLost()) { const g = lostSpot(w.clockwork.site.gate[0], w.clockwork.site.gate[1] + 3); you.x = g.x; you.z = g.z; lostGone(); }
      aloft.on = on; aloft.hover = null;
      try { global.localStorage.setItem(ALOFT, on ? '1' : '0'); } catch (e) { /* lasts as long as the tab */ }
      if (handle.onAloft) handle.onAloft(on);
      return on;
    }
    /** What a point on the screen (pixels in the canvas) lands on, at any distance: a thing's data, or null. */
    function pickAt(px, py) {
      const r = canvas.getBoundingClientRect();
      ray.setFromCamera(new THREE.Vector2(((px - r.left) / r.width) * 2 - 1, -((py - r.top) / r.height) * 2 + 1), camera);
      ray.far = R * 8;
      const hit = ray.intersectObjects(picks, false)[0];
      return hit ? hit.object.userData : null;
    }
    /*
     * ---- riding (components.json world.ride): up on your town's own horse and
     * down again. Holding forward trots and, held long enough, canters; Shift
     * walks; left and right turn the horse, which does not step sideways. Looks
     * and feel only: riding is not a move and the table never hears of it.
     */
    const RD = () => w.ride;
    const ride = { on: false, g: null, horse: null, rider: null, A: null, speed: 0, held: 0, phase: 0, bob: 0, gait: null };
    /** Why you cannot get up now, or null when you can. */
    function rideWhy() {
      const r = RD();
      if (!r) return 'There is no riding here.';
      if (inside) return 'Not indoors: go out first.';
      if (inKeep()) return 'Not in the castle: the horse waits outside the gate.';
      if (inRuin() && ruin.at.room !== 'yard') return 'Not in the ruin: the horse waits outside its door.';
      if (inLost() && lost.at.room !== 'yard') return 'Not in the castle: the horse waits outside its door.';
      const town = me() && me().town, n = (town && town.stock && town.stock[r.needs]) || 0;
      if (n < 1) {
        const c = (D.raw.commodities.commodities || []).find((x) => x.id === r.needs);
        return `Your town keeps no ${(c ? c.name : r.needs).toLowerCase()} to ride. Catch a feral one with the lasso, or buy one at a market.`;
      }
      return null;
    }
    function rideEye() { return ride.A.Hh * RD().seatOfHeight + RD().eyeAboveSeatM + ride.bob; }
    /** Up (true) or down (false). Returns whether you are riding now. */
    function setRide(on) {
      on = !!on;
      if (on === ride.on) return on;
      if (on) {
        if (rideWhy() || !global.Wildlife) return false;
        const st = (D.raw.husbandry.stock || []).find((x) => x.id === RD().needs);
        if (!st) return false;
        /* the town's horse in its sculpted body when the file is in, else built and changed into it when the file comes (?sculpt=off: built) */
        const kind = { id: st.id, form: st.form, hero: st.hero || null };
        const wearIt = (h) => {
          if (!ride.on || !ride.horse || ride.A.hero) return;
          h.position.copy(ride.horse.position); ride.g.remove(ride.horse); ride.g.add(h);
          ride.horse = h; ride.A = h.userData.animal;
        };
        const g = new THREE.Group(), horse = global.Wildlife.wear ? global.Wildlife.wear(THREE, kind, { male: true, roll: (seat * 0.37) % 1, onArrive: wearIt }) : global.Wildlife.form(THREE, kind, false, D.raw.components.animalModel, false);
        const A = horse.userData.animal, r = RD();
        /* the saddle stands over the group's origin, which is where you are */
        horse.position.z = -A.L * r.seatAheadOfLength;
        g.add(horse);
        let rider = null;
        if (TLF && TLF.person) {
          rider = TLF.person(THREE, { people: me().peopleId, role: 'worker', seed: seat + 3, built: true });
          if (global.VehicleForm) global.VehicleForm.rider(THREE, rider);
          rider.position.y = A.Hh * r.seatOfHeight - rider.userData.person.legH * 0.88;
          rider.visible = false;
          g.add(rider);
        }
        Object.assign(ride, { g, horse, rider, A, speed: 0, held: 0, phase: 0, bob: 0, gait: null });
        scene.add(g);
        ride.on = true;
        if (ws && D.raw.sound.ride) ws.play(D.raw.sound.ride.mount, { gain: 0.8 });
      } else {
        if (ride.g) scene.remove(ride.g);
        if (ws && D.raw.sound.ride) ws.play(D.raw.sound.ride.dismount, { gain: 0.7 });
        Object.assign(ride, { on: false, g: null, horse: null, rider: null, speed: 0, gait: null, bob: 0 });
      }
      if (handle && handle.onRide) handle.onRide(ride.on);
      return ride.on;
    }
    /** How fast the walking ring asks you to go, in times the walking speed (Looks.paceFrom, components.json
        world.walkPad): a short push up is a slow walk, the rim a run, a pull down a slow step back.
        A key held, or the ring left alone, is 1, so the keyboard walks as it always has. */
    function padPush() {
      const k = you.keys, p = you.pad;
      if (k.has('w') || k.has('arrowup') || k.has('s') || k.has('arrowdown')) return 1;
      const dir = p.has('fwd') ? 'fwd' : p.has('back') ? 'back' : null;
      if (!dir || !window.Looks || !W().walkPad) return 1;
      return window.Looks.paceFrom(dir, you.padFwd, W().walkPad);
    }
    /** One frame in the saddle: the gait you ask for, the speed it reaches, the turn, the ground covered. */
    function rideStep(dt) {
      const r = RD(), k = you.keys, p = you.pad;
      const fwd = (k.has('w') || k.has('arrowup') || p.has('fwd') ? 1 : 0) - (k.has('s') || k.has('arrowdown') || p.has('back') ? 1 : 0);
      const side = (k.has('d') || k.has('arrowright') || p.has('right') ? 1 : 0) - (k.has('a') || k.has('arrowleft') || p.has('left') ? 1 : 0)
        + ((p.has('turnR') ? 1 : 0) - (p.has('turnL') ? 1 : 0)) * (you.padTurn || 1);
      you.yaw -= side * r.turnRate * dt * (ride.speed < 0 ? -1 : 1);
      ride.held = fwd > 0 ? ride.held + dt : 0;
      const g = (id) => r.gaits.find((x) => x.id === id);
      const want = fwd > 0 ? (k.has('shift') ? g('walk') : ride.held > r.canterAfterS ? g('canter') : g('trot')) : null;
      const target = fwd > 0 ? want.speed * w.walkSpeed * Math.min(1, padPush()) : fwd < 0 ? -r.backSpeed * w.walkSpeed : 0;
      ride.speed += (target - ride.speed) * Math.min(1, (dt * 3) / r.rampS);
      if (Math.abs(ride.speed) < 0.05 && !fwd) ride.speed = 0;
      /* the gait you are in is the one whose pace is nearest what the horse is doing */
      const pace = Math.abs(ride.speed) / w.walkSpeed;
      ride.gait = pace < 0.08 ? null : r.gaits.reduce((a, b) => (Math.abs(b.speed - pace) < Math.abs(a.speed - pace) ? b : a));
      const s = ride.speed * dt * (aloft.k > 0.5 ? AK().panSpeed * 0.5 : 1), px = you.x, pz = you.z;
      you.x += Math.sin(you.yaw) * s; you.z += Math.cos(you.yaw) * s;
      if (s && !aloft.on) { const d = throughDoor(px, pz); if (d) { enter(d.g, d.dr); return; } }
      if (!castleBound(px, pz) && !mazeBound(px, pz) && !ruinBound(px, pz)) lostBound(px, pz);
      const rr = Math.hypot(you.x, you.z), max = R * w.walkRadii;
      if (rr > max) { you.x *= max / rr; you.z *= max / rr; if (!aloft.on) edgeAt = performance.now(); }
    }
    /** Stand the horse under you and move its legs in the gait it is in. */
    function poseRide(dt) {
      if (!ride.on) return;
      const A = ride.A, G = D.raw.components.animalModel.gait, gt = ride.gait;
      ride.g.visible = !inside;
      ride.g.position.set(you.x, H(you.x, you.z), you.z);
      ride.g.rotation.y = you.yaw;
      if (ride.rider) ride.rider.visible = aloft.k > 0.35;
      if (A.hero) {
        /* a sculpted horse plays its own clip for the gait (world.ride gaits[].clip), one cycle a stride; you still rise and fall in the saddle */
        global.Wildlife.poseHero(A, { speed: Math.abs(ride.speed), want: gt ? gt.clip : null }, false, dt, D.raw.components.animalModel);
        if (gt) { ride.phase += (Math.abs(ride.speed) * dt) / Math.max(0.3, G.strideM * A.L * (1 + (gt.speed - 0.5) * 0.4)); ride.bob = Math.abs(Math.sin(ride.phase * Math.PI * 2)) * gt.bobM; }
        else ride.bob *= 0.9;
        return;
      }
      if (gt) {
        ride.phase += (Math.abs(ride.speed) * dt) / Math.max(0.3, G.strideM * A.L * (1 + (gt.speed - 0.5) * 0.4));
        const sw = Math.sin(ride.phase * Math.PI * 2) * (G.swingDeg * Math.PI / 180) * gt.swing;
        /* a walk and a trot move the diagonal pairs together; a canter leads with the front pair */
        A.legs.forEach((l, i) => { l.rotation.x = gt.id === 'canter' ? (i < 2 ? sw : Math.sin(ride.phase * Math.PI * 2 - 1.2) * (G.swingDeg * Math.PI / 180) * gt.swing) : (i === 0 || i === 3 ? 1 : -1) * sw; });
        ride.bob = Math.abs(Math.sin(ride.phase * Math.PI * (gt.beats === 3 ? 2 : 2))) * gt.bobM;
        ride.horse.rotation.x = gt.id === 'canter' ? Math.sin(ride.phase * Math.PI * 2) * 0.035 : 0;
        A.neck.rotation.x = -A.up + Math.sin(ride.phase * Math.PI * 4) * 0.06;
      } else {
        A.legs.forEach((l) => { l.rotation.x *= 0.85; });
        ride.bob *= 0.9; ride.horse.rotation.x = 0;
        A.neck.rotation.x = -A.up;
      }
    }
    /* the edge of the ground you may cross (world.walkRadii): nothing stands there, so the page is told when you walk into it (atEdge) */
    let edgeAt = -1e9;
    /* the signpost beckons a player who has never sent a trader (data/tutorial.json wayfinding): looks only, switched by the tutorial */
    let signPost = null, beckoning = false;
    function beckonStep(now) {
      if (!signPost) return;
      const B = w.signpost.beckon, on = beckoning && !inside;
      const k = on ? (1 + Math.sin((now / 1000) * ((Math.PI * 2) / B.periodS))) / 2 : 0;
      signPost.group.position.y = signPost.y + k * B.bobM;
      for (const f of signPost.faces) if (f.material && f.material.emissive) { f.material.emissive.set(B.colour); f.material.emissiveIntensity = k * B.glow; }
      signPost.ring.visible = on;
      signPost.ring.material.opacity = B.ringOpacity[0] + (B.ringOpacity[1] - B.ringOpacity[0]) * k;
    }
    function walk(dt) {
      if (outing) { outing.step(dt); return; }
      if (along && along.on && !along.foot) { alongStep(dt); return; }
      if (ride.on && !inside) {
        aloft.k = Math.max(0, Math.min(1, aloft.k + (aloft.on ? 1 : -1) * dt / AK().seconds));
        rideStep(dt);
        return;
      }
      const k = you.keys, p = you.pad;
      const fwd = (k.has('w') || k.has('arrowup') || p.has('fwd') ? 1 : 0) - (k.has('s') || k.has('arrowdown') || p.has('back') ? 1 : 0);
      const side = (k.has('d') || p.has('right') ? 1 : 0) - (k.has('a') || p.has('left') ? 1 : 0);
      /* the arrow keys turn, and so does the walking ring (turnL, turnR, as hard as you.padTurn) */
      const turn = (k.has('arrowright') ? 1 : 0) - (k.has('arrowleft') ? 1 : 0) + ((p.has('turnR') ? 1 : 0) - (p.has('turnL') ? 1 : 0)) * (you.padTurn || 1);
      you.yaw -= turn * dt * 1.8;
      aloft.k = Math.max(0, Math.min(1, aloft.k + (aloft.on ? 1 : -1) * dt / AK().seconds));
      const creep = k.has('shift') && D.raw.wildlife ? D.raw.wildlife.respect.creepFactor : 1;
      const s = w.walkSpeed * dt * (inside ? (inside.maze ? w.labyrinth.walk : 0.5) : inKeep() ? w.castle.walk : inRuin() && ruin.at.room !== 'yard' ? w.ruin.walk : inLost() && lost.at.room !== 'yard' ? w.clockwork.walk : 1) * (along && along.foot ? WRK().speedTimes : 1) * creep * padPush() * (aloft.k > 0.5 ? AK().panSpeed : 1), px = you.x, pz = you.z;
      you.x += (Math.sin(you.yaw) * fwd - Math.cos(you.yaw) * side) * s;
      you.z += (Math.cos(you.yaw) * fwd + Math.sin(you.yaw) * side) * s;
      if (inside) { walkInside(px, pz); return; }
      if (along && along.foot) { footStep(); return; }
      if ((fwd || side) && !aloft.on) { const d = throughDoor(px, pz); if (d) { enter(d.g, d.dr); return; } }
      if (castleBound(px, pz) || mazeBound(px, pz) || ruinBound(px, pz) || lostBound(px, pz)) return;
      /* you may walk out into the hexes beside yours, to watch your neighbours work */
      const r = Math.hypot(you.x, you.z), max = R * w.walkRadii;
      if (r > max) { you.x *= max / r; you.z *= max / r; if (!aloft.on) edgeAt = performance.now(); }
    }
    let drag = null;
    /* two fingers on the glass: spread them to come down, pinch them to go up (2.4) */
    const touches = new Map();
    let pinch = null;
    canvas.addEventListener('pointerdown', (e) => {
      touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (touches.size === 2) { const [a, b] = [...touches.values()]; pinch = Math.hypot(a.x - b.x, a.y - b.y); drag = null; return; }
      drag = { x: e.clientX, y: e.clientY, x0: e.clientX, y0: e.clientY }; canvas.setPointerCapture(e.pointerId);
    });
    canvas.addEventListener('pointermove', (e) => {
      aloft.pointer = { x: e.clientX, y: e.clientY };
      if (touches.has(e.pointerId)) touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (pinch && !outing && touches.size === 2) {
        const [a, b] = [...touches.values()], d = Math.hypot(a.x - b.x, a.y - b.y);
        if (d < pinch * 0.75) { setAloft(true); pinch = null; } else if (d > pinch * 1.33) { setAloft(false); pinch = null; }
        return;
      }
      if (!drag) return;
      you.yaw -= (e.clientX - drag.x) * 0.005;
      if (!aloft.on) you.pitch = Math.max(-1.2, Math.min(1.2, you.pitch - (e.clientY - drag.y) * 0.004));
      drag = { ...drag, x: e.clientX, y: e.clientY };
    });
    const lift = (e) => {
      touches.delete(e.pointerId); if (touches.size < 2) pinch = null;
      /* a click or a tap from above opens what it lands on */
      if (drag && aloft.on && aloft.k > 0.9 && Math.hypot(e.clientX - drag.x0, e.clientY - drag.y0) < 6) {
        const hit = pickAt(e.clientX, e.clientY);
        if (hit && handle.onPick) handle.onPick(hit);
      }
      drag = null;
    };
    canvas.addEventListener('pointerup', lift);
    canvas.addEventListener('pointercancel', lift);

    /* ---- the sky: day is the Actions phase, night the rest */
    if (!wxGround.value) wxGround.value = new THREE.Vector4();
    const dome = global.Sky.create(THREE, scene, w, { ground: wxGround });
    dome.setMode(weatherPick());
    const sound = global.WeatherSound ? global.WeatherSound.create(w.weather, { on: weatherSoundPick() }) : null;
    /* everything else that makes a noise (docs/js/worldsound.js, data/sound.json): what build() stood up, and the ground round you */
    const ws = global.WorldSound && D.raw.sound ? global.WorldSound.create() : null;
    /** How much of the ground round a point is water, wood, grass and marsh, and where the water is: read off the covers, again only when you have walked a way. */
    function groundRound(x, z) {
      const B = D.raw.sound.beds, n = { water: 0, wood: 0, grass: 0, marsh: 0 }, wet = { x: 0, z: 0, k: 0 };
      let all = 0;
      for (let r = B.reachM / 4; r <= B.reachM; r += B.reachM / 4) {
        for (let a = 0; a < 16; a++) {
          const px = x + Math.cos((a / 16) * Math.PI * 2) * r, pz = z + Math.sin((a / 16) * Math.PI * 2) * r, c = coverHere(px, pz);
          all++;
          if (c === 'water') { n.water++; wet.x += px; wet.z += pz; wet.k++; }
          else if (c === 'forest' || c === 'scrub') n.wood++;
          else if (c === 'meadow' || c === 'dry-grass') n.grass++;
          else if (c === 'marsh') { n.marsh++; wet.x += px; wet.z += pz; wet.k += 0.5; }
        }
      }
      for (const k of Object.keys(n)) n[k] /= Math.max(1, all);
      n.waterAt = wet.k ? { x: wet.x / wet.k, z: wet.z / wet.k } : null;
      return { ...n, x, z };
    }
    /** What the sound needs to know this frame: where you are and what is underfoot, the hour and the season, and what stands round you. */
    function soundScene() {
      if (!groundHeard || Math.hypot(you.x - groundHeard.x, you.z - groundHeard.z) > 12) groundHeard = groundRound(you.x, you.z);
      const k = you.keys, moving = ['w', 's', 'a', 'd', 'arrowup', 'arrowdown'].some((x) => k.has(x)) || you.pad.size > 0;
      const creep = k.has('shift'), onRoad = Math.abs(you.x) < w.road.width / 2 + 0.3 && you.z < R * 0.1;
      const ix = (global.GroundIndex || []).find((x) => x.site === at), e = earthOf(at), season = FLR && FLR.seasonOf ? FLR.seasonOf(t.round, e ? e.lat : null) : null;
      const riding = ride.on && !inside;
      return {
        you: { x: you.x, z: you.z, yaw: you.yaw }, moving: riding ? Math.abs(ride.speed) > 0.3 : moving, creeping: creep && !riding,
        speed: riding ? Math.abs(ride.speed) : w.walkSpeed * (inside ? 0.5 : 1) * padPush() * (creep && D.raw.wildlife ? D.raw.wildlife.respect.creepFactor : 1),
        riding: riding && ride.gait ? { gait: ride.gait.id, beats: ride.gait.beats } : null,
        vehicles: inside ? [] : [...traders].filter(([k, f]) => f.look && !(along && along.drive && !along.air && k === `${seat}`)).map(([k, f]) => ({ key: f.sig, look: f.look, x: f.group.position.x, z: f.group.position.z, moving: !!((along && along.air && along.drive && k === `${seat}` && !along.drive.run.moored) || f.to && f.to && Math.hypot(f.group.position.x - f.to.x, f.group.position.z - f.to.z) > 0.3) })),
        underfoot: inside ? 'floor' : onRoad ? 'road' : coverHere(you.x, you.z),
        inside: inside ? (inside.grand ? inside.grand.inst.room : inside.I.room) : null,
        organ: !!(inside && inside.grand && inside.grand.inst.spec.organ),
        night: Math.max(0, Math.min(1, 1 - dome.light)), season: season ? season.id : null, lat: e ? e.lat : null,
        site: at, port: at === 'harbour' || !!(ix && ix.kind === 'port'),
        ground: groundHeard, market: stallAt, towns: Math.max(1, heard.towns),
        buildings: heard.buildings.map((b) => (life && b.worked ? { ...b, working: !!b.key && life.heat.worked(b.key, D.raw.sound.heardFor) } : b)),
        crowd: life ? !!(atStall || life.heat.worked('stall', D.raw.sound.heardFor)) : true,
        herds: heard.herds.map((h) => ({ x: h.x, z: h.z, stock: (t.seats[h.seat] && t.seats[h.seat].town.stock) || {} })),
        animals: wild && !inside ? wild.animals() : [],
        weather: dome.state || {}, shake: dome.shake || 0,
        finds: inside ? [] : roadHeard,
        vessels: inside ? [] : [...traders].filter(([, f]) => f.boat && f.look).map(([k, f]) => ({ key: k, look: f.look, x: f.group.position.x, z: f.group.position.z, still: f.still })),
      };
    }
    let placeKey = null, sceneKey = null, seasonKey = null, preview = null;
    function sky(phase) { dome.sky(phase); if (ws) ws.phase(phase, heardScene); if (phase !== dayPhase) { dayPhase = phase; if (!inside) placeTraffic(); if (phase === 'day' && brassHome()) { songAt = brassT + 1.5; songTo = brassT + w.clockwork.bird.singS; } } }
    /** The reader's weather, or `card:<scene>` to look at an event card's weather until they pick again. */
    function setWeather(v) {
      if (String(v).startsWith('card:')) { preview = v.slice(5); return; }
      preview = null; dome.setMode(v); keepWeatherPick(v);
    }
    function setWeatherSound(v) { if (sound) sound.setOn(v); keepWeatherSoundPick(v); }
    /** Today's scene: an event card in force this round that reached your town (data/events.json scene), or the reader's preview. */
    function sceneNow() {
      if (preview) return preview;
      const tw = me() && me().town, sk = tw && tw.skies;
      if (!sk || sk.round !== t.round) return null;
      const ev = (D.raw.events.cards || []).filter((c) => sk.cards.includes(c.id) && c.scene);
      return ev.length ? ev[ev.length - 1].scene : null;
    }
    /** Where a flood would lie here: the low ground round your town, from the real heights when there are any. */
    function floodHere() {
      const F = w.weather.flood;
      if (!ground) { dome.setFlood(0.12, -0.6); return; }
      const level = global.Sky.floodLevel(H, 0, 0, R * 1.5, ground.seaY, F);
      dome.setFlood(level, level - 1);
    }
    scene.fog = new THREE.Fog(w.sky.day, R * w.fog.near, R * w.fog.far);
    const hemiSky = new THREE.Color(), white = new THREE.Color(1, 1, 1), sunAt = new THREE.Vector3();

    const ray = new THREE.Raycaster();
    /**
     * A big sculpted piece under the crosshair (the castle is 38,000 triangles) is tried a clump of triangles at a time, each clump
     * behind its own box, so a glance at it costs next to nothing: tried whole, eight times a second, it cost the big screen a tenth
     * of its time. The answer is the same one.
     */
    const CLUMP = 64, clumped = new WeakSet(), whole = THREE.Mesh.prototype.raycast;
    function clumps(m) {
      const geo = m.geometry, pos = geo && geo.attributes.position, ix = geo && geo.index, n = ix ? ix.count : pos ? pos.count : 0;
      if (!m.isMesh || m.isSkinnedMesh || m.isInstancedMesh || clumped.has(m) || m.raycast !== whole || n < CLUMP * 3 * 32) return;
      clumped.add(m);
      const inv = new THREE.Matrix4(), here = new THREE.Ray(), at = new THREE.Vector3(); let boxes = null, of = '';
      m.raycast = function (caster, hits) {
        const g = this.geometry, p = g.attributes.position, now = `${g.uuid}|${p.version}`;
        if (now !== of) {
          of = now; boxes = [];
          for (let i = 0; i < n; i += CLUMP * 3) { const b = new THREE.Box3(); for (let k = i; k < Math.min(n, i + CLUMP * 3); k++) b.expandByPoint(at.fromBufferAttribute(p, g.index ? g.index.getX(k) : k)); boxes.push(b); }
        }
        here.copy(caster.ray).applyMatrix4(inv.copy(this.matrixWorld).invert());
        const { start, count } = g.drawRange;
        for (let i = 0; i < boxes.length; i++) {
          if (!here.intersectsBox(boxes[i])) continue;
          const from = Math.max(start, i * CLUMP * 3), to = Math.min(start + count, n, (i + 1) * CLUMP * 3);
          if (to > from) { g.drawRange.start = from; g.drawRange.count = to - from; whole.call(this, caster, hits); }
        }
        g.drawRange.start = start; g.drawRange.count = count;
      };
    }
    /** What the middle of the view rests on, within reach: { kind, id, uid } or null. */
    function inReach() {
      if (outing) return null;
      if (inside && inside.grand && inside.grand.inst.reach) return inside.grand.inst.reach(camera);
      /* from above, what the pointer rests on (2.4) */
      if (aloft.on) return aloft.k > 0.9 && aloft.pointer ? pickAt(aloft.pointer.x, aloft.pointer.y) : null;
      ray.setFromCamera(new THREE.Vector2(0, 0), camera);
      ray.far = w.reach + w.cutout.height;
      const hit = ray.intersectObjects(inside ? inside.picks : picks, false)[0];
      if (inKeep()) { const c = castle.reach(camera); if (c) return c; }
      if (inRuin()) { const c = ruin.reach(camera); if (c) return c; }
      if (inLost()) { const c = lost.reach(camera); if (c) return c; }
      if (!hit || hit.object.userData.do === 'far') return null;
      return Math.hypot(hit.point.x - you.x, hit.point.z - you.z) <= w.reach ? hit.object.userData : null;
    }
    /** The building or site the middle of the view rests on, out of reach but near enough to be named (components.json world.shingle.aimM). */
    function aimedAt() {
      if (aloft.on || inside || !w.shingle) return null;
      ray.setFromCamera(new THREE.Vector2(0, 0), camera);
      ray.far = w.shingle.aimM;
      const hit = ray.intersectObjects(picks, false)[0], u = hit && hit.object.userData;
      return u && (u.kind === 'building' || u.kind === 'site' || u.kind === 'airfield' || u.kind === 'free' || (u.kind === 'theirs' && u.of && (u.of.kind === 'building' || u.of.kind === 'site'))) ? u : null;
    }

    function size() {
      const r = canvas.getBoundingClientRect();
      if (trimmed) applyPixels();
      renderer.setSize(r.width, r.height, false);
      camera.aspect = r.width / Math.max(1, r.height);
      camera.updateProjectionMatrix();
    }
    global.addEventListener('resize', size);
    size();
    build();
    loadGround(at, () => build());

    /* A dog of your own (docs/js/pet.js, data/pet.json; P-124), at your side while you are your hero, and by your hero's figure while they are away.
       At a door, in the castle, on a horse's or a cart's road and up in the air it is `waits`, or gone with the hero. Looks only. */
    let pet = null, petKey = '', petAt = null, petBarks = null;
    const petRay = new THREE.Raycaster(), petLast = { x: 0, z: 0, speed: 0 };
    const petClear = (a, b) => {
      const y = HA(a.x, a.z) + 0.5, d = Math.hypot(b.x - a.x, b.z - a.z); if (d < 0.1) return true;
      petRay.set(new THREE.Vector3(a.x, y, a.z), new THREE.Vector3((b.x - a.x) / d, 0, (b.z - a.z) / d)); petRay.far = d + 0.6;
      return !petRay.intersectObjects(picks, false).length;
    };
    function stepPet(dt) {
      const P = global.Pet, own = P && t.dogs ? P.dogOf(t, seat) : null, key = own ? `${own.name}|${own.coat}` : '';
      if (key !== petKey) {
        petKey = key; if (pet) { pet.gone(); pet = null; }
        if (own && global.Wildlife && global.Wildlife.wear) pet = P.heel(THREE, scene, { name: own.name, coat: own.coat, kit: D.raw.components.animalModel,
          tag: (text) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 0.275), new THREE.MeshBasicMaterial({ map: labelTexture(text), side: THREE.DoubleSide })); return m; } });
        petBarks = own ? own.barks : null;
      }
      if (!pet) return;
      const h = me().hero, moved = Math.hypot(you.x - petLast.x, you.z - petLast.z) / Math.max(dt, 1e-3);
      petLast.x = you.x; petLast.z = you.z; petLast.speed += ((moved > 40 ? 0 : moved) - petLast.speed) * Math.min(1, dt * 6);
      if (petAt !== at) { petAt = at; pet.again(); }
      const onFootNow = !!(along && along.foot), aboard = !!(along && along.on && !along.foot);
      /* you are your hero: at home with them, or on the road on their feet */
      const withYou = onFootNow || (!aboard && !outing && home() && h.at === at);
      let lead = null, waits = false;
      if (withYou) { lead = { x: you.x, z: you.z, yaw: you.yaw, speed: petLast.speed }; waits = !!inside || aloft.on || aloft.k > 0.05 || inKeep(); if (inside) pet.group.visible = false; }
      else if (heroFig && !aboard && !outing) { const p = heroFig.group.position; lead = { x: p.x, z: p.z, yaw: 0.6, speed: 0 }; }
      if (h.fallen && !withYou) lead = null;
      pet.update(dt, lead, { H: HA, waits, clear: withYou ? petClear : null });
      if (inside) pet.group.visible = false;
      if (own.barks !== petBarks) {
        petBarks = own.barks; const s = pet.state(), B = D.raw.sound.pet;
        if (ws && B) for (let k = 0; k < B.times; k++) setTimeout(() => ws.play(B.voice, { ...(s.visible ? { x: s.x, z: s.z } : {}), pitch: B.pitch, gain: 1 }), k * B.gapS * 1000);
      }
    }

    /* The brass bird from the abandoned castle (P-131), on a roof of your own town once you have brought it home: your house, or the hall until you have one. */
    const brassHome = () => !!(w.clockwork && t.clockwork && global.Clockwork && global.Clockwork.view(t, seat).bird && home());
    /** The highest level place on a roof: rays straight down over the building, and the top of what is broad enough to stand on. */
    function perchOf() {
      const r = roofs.find((x) => /^(house|home|hut|manor)/.test(x.id)) || roofs.find((x) => x.id === 'town-hall') || roofs[0]; if (!r) return null;
      r.group.updateMatrixWorld(true);
      /* what is drawn, sculpted or built: a sculpted model leaves pointing at it to the plain shape inside, so its own meshes are asked directly */
      const seen = []; (function look(o) { if (!o.visible) return; if (o.isMesh) seen.push(o); o.children.forEach(look); })(r.group);
      const box = new THREE.Box3().setFromObject(r.group), ray = new THREE.Raycaster(), down = new THREE.Vector3(0, -1, 0), hits = [], N = 15;
      for (let i = 1; i < N; i++) for (let j = 1; j < N; j++) {
        const x = box.min.x + (box.max.x - box.min.x) * i / N, z = box.min.z + (box.max.z - box.min.z) * j / N;
        ray.set(new THREE.Vector3(x, box.max.y + 1, z), down); const got = []; seen.forEach((o) => THREE.Mesh.prototype.raycast.call(o, ray, got)); if (got.length) hits.push({ x, z, y: Math.max(...got.map((q) => q.point.y)) });
      }
      hits.sort((a, b) => b.y - a.y);
      return hits.find((a) => hits.filter((b) => a.y - b.y < 0.5 && Math.abs(a.y - b.y) < 0.5).length >= 4) || hits[0] || null;
    }
    function stepBrass(dt) {
      const B = (w.clockwork || {}).bird, on = !inside && !!B && brassHome();
      if (!on) { if (brass) brass.group.visible = false; return; }
      if (!brass) {
        brass = { group: new THREE.Group(), parts: {} }; scene.add(brass.group);
        new THREE.GLTFLoader().load(`models/clockwork/${B.model}.glb`, (g) => { g.scene.traverse((o) => { if (o.isMesh) o.castShadow = true; if (o.name && !brass.parts[o.name]) brass.parts[o.name] = o; }); brass.group.add(g.scene); }, undefined, () => {});
      }
      if (!perch || (perchAt < 3 && brassT > perchAt * 4)) { perchAt++; perch = perchOf(); if (perch) { brass.group.position.set(perch.x, perch.y + B.upM, perch.z); } }
      brass.group.visible = !!perch; if (!perch) return;
      brassT += dt; const P = brass.parts, far = Math.hypot(you.x - perch.x, you.z - perch.z), singing = brassT < songTo;
      const look = Math.atan2(you.x - perch.x, you.z - perch.z), beat = Math.floor(brassT / 3.1), glance = ((beat * 7919) % 5 - 2) * 0.35;
      const want = look + glance, now = brass.group.rotation.y; brass.group.rotation.y = now + Math.atan2(Math.sin(want - now), Math.cos(want - now)) * Math.min(1, dt * 7);   // it turns in little starts, as clockwork does
      brass.group.rotation.x = singing ? -0.12 - 0.08 * Math.max(0, Math.sin(brassT * 9)) : 0.05 * Math.max(0, Math.sin(brassT * 1.7) - 0.8) * 5;
      if (P.key) P.key.rotation.z = -brassT * (singing ? 2.4 : 0.5);
      const flick = singing ? Math.abs(Math.sin(brassT * 11)) * 0.5 : Math.max(0, Math.sin(brassT * 0.9) - 0.96) * 9 * Math.abs(Math.sin(brassT * 16));
      if (P.wing_l) P.wing_l.rotation.z = -flick; if (P.wing_r) P.wing_r.rotation.z = flick;
      if (singing && brassT >= songAt) { songAt = brassT + B.everyS; if (ws && far < B.nearM) ws.play('clockbird', { x: perch.x, z: perch.z, gain: 1 }); }
    }

    let boards = [], boardsOf = -1, boardsAt = 0;
    const boardAt = new THREE.Vector3();
    let last = performance.now();
    function frame(now) {
      watchFrames(now - last, now);
      const dt = Math.min(0.05, (now - last) / 1000); last = now;
      if (still) { global.requestAnimationFrame(frame); return; }
      walk(dt);
      poseRide(dt);
      stepPet(dt);
      stepBrass(dt);
      clock = now / 1000;
      stepActors(dt);
      if (folk) folk.step(dt, you, !!inside);
      if (global.FolkScene) global.FolkScene.smoulder(dt);
      if (changes.length) stepForms(dt);
      stepLairs(dt, now);
      stepBull(dt, now);
      beckonStep(now);
      if (wild) {
        const k = you.keys, moving = ['w', 's', 'a', 'd', 'arrowup', 'arrowdown'].some((x) => k.has(x)) || you.pad.size > 0;
        wild.group.visible = !inside;
        if (wild.penGroup) wild.penGroup.visible = !inside;
        wild.update(dt, { you, creeping: k.has('shift'), moving, H });
      }
      const key = `${at}|${!!ground}`;
      if (key !== placeKey) { placeKey = key; const e = earthOf(at); dome.setPlace(at, e ? e.lat : 45); floodHere(); }
      /* the season's light, by the round and the latitude (looks only; the weather cards keep the weather) */
      if (dome.setSeason) { const e = earthOf(at), sn = FLR && FLR.seasonOf ? FLR.seasonOf(t.round, e ? e.lat : null) : null, sk = sn ? sn.id : ''; if (sk !== seasonKey) { seasonKey = sk; dome.setSeason(sk); } }
      const sc = sceneNow();
      if (sc !== sceneKey) { sceneKey = sc; dome.setScene(sc); }
      dome.update(dt, { camera, ground: H, inside: !!inside || !!(along && along.drive && along.drive.under), fog: scene.fog });
      if (sound) sound.update(dt, dome, !!inside);
      if (ws) ws.update(dt, (heardScene = soundScene(dt)));
      /* the plants lean with the wind and sway, harder under cloud and hardest in rain */
      if (global.GroundForm) global.GroundForm.tick({ seconds: now / 1000, rain: dome.rain, wind: windDir });
      if (groundBits && groundBits.parent) { camera.getWorldDirection(bitsLook); groundBits.userData.around(now, camera.position, bitsLook, stage, H, waysLaid, builds, !(along && along.wants && (along.air || (along.rove && global.Rove && global.Rove.wet(along.rove))))); }
      if (floraU) { const sw = FK().sway; floraU.uFTime.value = now / 1000; floraU.uFWind.value.copy(windDir).multiplyScalar(1 + sw.overcast * (dome.overcast || 0) + sw.rain * (dome.rain || 0)); }
      scene.background = dome.horizon;
      scene.fog.color.copy(dome.horizon);
      const up = Math.max(1 + (AK().fogScale - 1) * aloft.k, along && along.drive && along.air ? w.fly.fog : along && along.drive && along.rove ? w.rove.fog : 1, outing ? outing.fogScale : 1);
      scene.fog.far = R * w.fog.far * dome.fogScale * up;
      scene.fog.near = R * w.fog.near * Math.min(1, dome.fogScale + 0.15) * up;
      /* the lights follow the sky: the sun or the moon where it is, dimmer under cloud */
      hemi.intensity = LIGHT.hemi * dome.light * dome.lightScale + dome.flash * 0.9 * (inside ? 0 : 1);
      sun.intensity = LIGHT.sun * dome.light * dome.lightScale * (1 - 0.7 * dome.overcast);
      sun.position.copy(dome.sunDir).multiplyScalar(80);
      /* the shadow's square follows you */
      if (sun.castShadow) { const gy = H ? H(you.x, you.z) || 0 : 0; sun.position.add(sunAt.set(you.x, gy, you.z)); sun.target.position.copy(sunAt); sun.target.updateMatrixWorld(); }
      sun.color.copy(dome.sunColour).lerp(white, 0.35);
      hemi.color.copy(white).lerp(hemiSky.copy(dome.horizon), 0.4);
      if (crew) { crew.group.visible = crew.pops.visible = !inside; crew.update(dt, you); }
      if (life) {
        /* who is working now, from the crews' own queues: smoke and the work sounds read the same list */
        const working = []; let trading = 0;
        if (crew) for (const i of spots.keys()) { const r = SL.workedAt(D, crew.busy(i), stallAt); trading += r.stall; for (const x of r.working) working.push({ key: `${i}:${x.id}`, burns: x.burns }); }
        if (trading || atStall) working.push({ key: 'stall', burns: false });
        life.update(dt, { working, night: 1 - dome.light, wind: { x: windDir.x, z: windDir.y }, now: now / 1000, hidden: !!inside });
      }
      if (tray) tray.update(dt);
      if (trackside) trackside.update(dt, 1 - dome.light, camera.position);
      if (airfield) airfield.update(clock, 1 - dome.light, camera.position);
      if (castle && castleAt) { castle.outdoors(dt, 1 - dome.light); if (Math.hypot(castleAt.x - you.x, castleAt.z - you.z) < R * 1.2) castle.near(); }
      if (maze && mazeAt) { maze.outdoors(dt, 1 - dome.light); if (Math.hypot(mazeAt.x - you.x, mazeAt.z - you.z) < R * 0.9) maze.near(); }
      if (ruin && ruinAt) ruin.update(dt, 1 - dome.light, Math.hypot(ruinAt.x - you.x, ruinAt.z - you.z));
      if (lost && lostAt) lost.update(dt, 1 - dome.light, Math.hypot(lostAt.x - you.x, lostAt.z - you.z));
      if (moving.length) moveParts(clock, 1 - dome.light, scene);
      for (const m of lits) m.emissiveIntensity = Math.min(1, Math.max(0, (0.65 - dome.light) * 2.5));
      if (outing) outing.update(dt, 1 - dome.light, camera.position);
      if (along && along.drive) along.drive.update(dt, 1 - dome.light, camera.position);
      if (global.Steam && global.Steam.daylight) global.Steam.daylight.value = Math.max(0.12, dome.light);
      if (global.VehicleForm) for (const f of traders.values()) if ((f.rail || f.air || f.boat) && f.vehicle) global.VehicleForm.light(THREE, f.vehicle, Math.max(1 - dome.light, along && along.drive && along.drive.gloom && along.figs && along.figs.includes(f) ? along.drive.gloom() : 0), camera.position);
      if (magic) magicShake = magic.update(dt).shake;
      look3();
      if (global.Crews) global.Crews.step(dt, camera);   // the ships' companies and the people of the places (docs/js/crews.js)
      /* and under the water with your submarine, the water's own light (docs/js/undersea.js) */
      if (along && along.drive && along.drive.water) along.drive.water(scene, { hemi, sun, light: dome.light * dome.lightScale, dome: dome.mesh });
      if (dome.shake + magicShake > 0.001 && !inside) { const q = dome.shake + magicShake, tt = now / 1000; camera.position.x += Math.sin(tt * 37) * q; camera.position.y += Math.sin(tt * 53 + 1) * q * 0.6; camera.position.z += Math.cos(tt * 41) * q; }
      /* the name boards turn to you. They are looked for when something is stood or taken away, and four times a second, not in every frame: there are thousands of parts here and a board or two */
      const stood = stage.children.length * 1e4 + actors.children.length;
      if (stood !== boardsOf || now - boardsAt > 250) { boardsOf = stood; boardsAt = now; boards = []; for (const part of [stage, actors]) part.traverse((o) => { if (o.userData && o.userData.faceCamera) boards.push(o); }); }
      for (const o of boards) { o.getWorldPosition(boardAt); o.lookAt(camera.position.x, boardAt.y, camera.position.z); }
      if (now - grandScan > 2000) { grandScan = now; for (const g of doorways()) { const p = g.position; if (Math.hypot(p.x - you.x, p.z - you.z) < R * 0.6) grandOf(g.userData.doorway.id, true); } }
      if (inside && inside.waitGrand && !inside.grand) {
        const gc = grandOf(inside.id, false);
        if (!gc) inside.waitGrand = false;
        else if (gc.ready) { if (inside.room) scene.remove(inside.room); inside.room = null; inside.picks = []; inside.grand = enterGrand(inside.g, gc); inside.floorY = inside.grand.floorY; }
      }
      if (inside && inside.grand) {
        const mv = inside.grand.inst.moved && inside.grand.inst.moved();   // a door or a ladder of the hall's own (docs/js/college.js)
        if (mv) { const G = inside.grand, q = new V3(mv.x, 0, mv.z).applyMatrix4(G.toWorld), f = new V3(Math.sin(mv.yaw), 0, Math.cos(mv.yaw)).transformDirection(G.toWorld); you.x = q.x; you.z = q.z; you.yaw = Math.atan2(f.x, f.z); you.pitch = 0; inside.floorY = G.floorY + mv.y; }
        inside.grand.inst.update(dt, { sunDir: dome.sunDir, light: dome.light * dome.lightScale, overcast: dome.overcast, camera, clock: organClockFn, north: northOf() });
        inside.grand.inst.render(renderer, camera);
      } else renderer.render(scene, camera);
      if (tray) tray.render(renderer, canvas);
      global.requestAnimationFrame(frame);
    }
    global.requestAnimationFrame(frame);

    /* ---- the dice tray: a click, a tap or the space bar settles the dice, and a second puts them away */
    canvas.addEventListener('pointerdown', (e) => { if (tray && tray.active()) { tray.skip(); } }, true);
    global.addEventListener('keydown', (e) => { if (e.key === ' ' && tray && tray.active() && !/INPUT|SELECT|TEXTAREA/.test((e.target && e.target.tagName) || '')) { tray.skip(); e.preventDefault(); } });
    /** The morning's labour dice, as the table rolled them for your town. */
    function diceMorning() { return !!(tray && tray.morning(town(), null)); }
    /**
     * Last night's market dice, for one line: the good you hold most of, else the
     * line that moved furthest, at your own market (or the one your trader is at).
     */
    function diceNight() {
      if (!tray || !t.marketRolls) return false;
      const tw = town(), place = t.marketRolls[me().place] ? me().place : (tw.trader && t.marketRolls[tw.trader.at] ? tw.trader.at : Object.keys(t.marketRolls)[0]);
      const rolls = place && t.marketRolls[place];
      if (!rolls || !rolls.lines.length) return false;
      const held = rolls.lines.filter((l) => (tw.stock[l.id] || 0) > 0).sort((a, b) => (tw.stock[b.id] || 0) - (tw.stock[a.id] || 0));
      const pick = held[0] || rolls.lines.slice().sort((a, b) => Math.abs(b.moved) - Math.abs(a.moved))[0];
      return tray.night(pick, D.name('commodity', pick.id), placeName(place));
    }
    /** The page made move `a` for seat i: the next hours spent go to where it is done, and it leaves its mark there. */
    function did(i, a) {
      if (!crew || a.kind === 'form') return;   // a hero's look is nobody's work
      crew.did(i, a);
      if (spots.has(i)) crew.sync(i, t.seats[i].town, placeOf(i));
    }

    /**
     * Cast a spell or drink a potion where you stand (docs/js/magic.js): seen at
     * its own size, built on any magic still in the air, and heard through the
     * same plan. Look and sound only: it is not a Table move. Returns the plan.
     */
    function castMagic(kind, id, o) {
      if (!magic) return null;
      const p = MG.plan(D, kind, id, { chain: magicChain, now: performance.now() / 1000, detail: detailLevel, size: o && o.size });
      if (!p) return null;
      const from = (o && o.from) || { x: you.x, z: you.z, yaw: you.yaw };
      const f = magic.cast(p, from);
      if (ws) ws.magic(p, kind === 'potion' ? null : { x: f.g.position.x, z: f.g.position.z });
      return p;
    }

    /**
     * Every spell cast and potion drunk ON THE TABLE (t.casts, docs/js/arcana.js) is
     * seen and heard once, where it happened: yours where you stand, another
     * seat's at its town hall when that town is on the stage. A game opened
     * part-way through plays none of what was cast before it was opened.
     */
    let castsSeen = null;
    function seeCasts() {
      const list = (t && t.casts) || [];
      if (castsSeen === null || castsSeen > list.length) { castsSeen = list.length; return; }
      for (const c of list.slice(castsSeen)) {
        if (c.round !== t.round) continue;
        const sp = spots.get(c.seat);
        if (c.seat === seat) castMagic(c.kind, c.id);
        else if (sp && sp.hall) castMagic(c.kind, c.id, { from: { x: sp.hall.x, z: sp.hall.z, yaw: 0 } });
      }
      castsSeen = list.length;
    }
    function refresh() { build(); seeCasts(); seeForms(); }

    const handle = { refresh, did, table: () => t, seat: () => seat, diceMorning, diceNight, skipDice: () => (tray ? tray.skip() : false), diceUp: () => (tray ? { up: tray.up(), wanted: tray.wanted() } : null), diceActive: () => !!(tray && tray.active()), diceLanded: () => !!(tray && tray.landed()), diceLife: () => (tray ? tray.life() : null),
      diceMode: () => (TLF ? TLF.diceMode() : 'off'), setDiceMode: (v) => TLF && TLF.setDiceMode(v), crew: (i) => (crew ? crew.state(i === undefined ? seat : i) : null), settleCrew: (i) => crew && crew.settle(i === undefined ? seat : i), hurryCrew: (i) => crew && crew.hurry(i === undefined ? seat : i), sky, inReach, aimedAt, you, look, renderer, camera, scene, picks: () => picks, walkTo, arrived, spotOf, besideYou, visit, at: () => at, home, heightAt: H, hasGround: () => !!ground, heroFigure: () => (heroFig ? heroFig.group : null), roadKnown: () => roadKnown.slice(), roadCentre,
      inside: () => (inside ? { id: inside.id, data: inside.data, hall: inside.grand ? inside.grand.inst.state() : null } : null), goInside,
      /** The room you are in, when it is a hall of its own (the cathedral's, the Observatory's); hold(true) stops the drawing while the page covers the screen. */
      hall: () => (inside && inside.grand ? inside.grand.inst : null), hold: (v) => { still = !!v; },
      /** The castle beside the village (docs/js/castle.js), or null; castleClimb(id) takes a ladder of it, castleGo(room, from, to) puts you in a room of it for a proof, castleAt() is where it stands. */
      castle: () => (castle && castleAt ? castle : null), castleClimb, castleGo, castleAt: () => castleAt, inKeep: () => inKeep() || !!(inside && inside.keep),
      /** The Labyrinth (docs/js/labyrinth.js), or null; mazeAt() is where its gate stands, mazeGo([x, z], [x, z]) stands you in it for a proof. */
      maze: () => (maze && mazeAt ? maze : null), mazeGo, mazeAt: () => mazeAt,
      /** The ruined castle (docs/js/ruin.js), or null; ruinAt() is where it stands, ruinGo([x, y, z], [x, y, z]) stands you in it for a proof and says in which room. */
      ruin: () => (ruin && ruinAt ? ruin : null), ruinGo, ruinAt: () => ruinAt, inRuin,
      /** The abandoned castle (docs/js/clockscene.js), or null; lostAt() is where it stands, lostGo([x, y, z], [x, y, z]) stands you in it for a proof and says in which room. */
      lost: () => (lost && lostAt ? lost : null), lostGo, lostAt: () => lostAt, inLost, brass: () => brassHome(), brassAt: () => (brass && perch ? { ...perch, turn: brass.group.rotation.y, singing: brassT < songTo } : null), lostNone: () => lostHere() && (!lostAt || !!(lost && lost.failed)),
      /** The music's clock (docs/js/music.js state()), so a hall's organ plays the notes of the piece you hear. */
      organClock: (fn) => { organClockFn = fn; },
      /** Where the townsfolk and a job's hiding places stand (docs/js/folkscene.js), or null. */
      folk: () => (folk ? folk.state() : null),
      /** The edge of the walk (world.walkRadii): atEdge() is true while you are pressing into it. beckon(on) makes the signpost glow and bob (looks only; docs/js/tutorial.js says when). */
      atEdge: () => !(along && along.foot) && performance.now() - edgeAt < 300, footWall: () => !!(along && along.foot) && performance.now() - edgeAt < 300, home: () => at === me().place, beckon: (on) => { beckoning = !!on; }, beckoning: () => beckoning && !!signPost,
      /** The bird's-eye view (2.4): aloft() says whether it is up, setAloft(on) flies there; onPick(data) hears a click from above, onAloft(on) a change. */
      /** The land's own plants on view, each { sp, x, z }, and the way you face: what the plant cards look for (docs/js/herbarium.js). */
      wildList: () => { const g = wildPlants(); return (g && g.userData.list) || []; }, facing: () => { const d = new THREE.Vector3(); camera.getWorldDirection(d); const n = Math.hypot(d.x, d.z) || 1; return { x: d.x / n, z: d.z / n }; },
      aloft: () => aloft.on, setAloft, settleAloft: () => { aloft.k = aloft.on ? 1 : 0; }, pickAt, onPick: null, onAloft: null, leave: () => leave(), doorways: () => doorways().map((g) => g.userData.doorway.id), onRoom: null,
      detail: () => ({ pick, level: detailLevel, levels: Object.keys(dspec.levels), phone: onPhone }), setDetail,
      plants: () => { let n = 0; stage.traverse((o) => { if (o.isInstancedMesh) n += o.count; }); return n; },
      weather: () => ({ pick: preview ? `card:${preview}` : dome.mode(), modes: dome.modes(), climate: dome.climate, cover: dome.cover, rain: dome.rain, scene: dome.scene(),
        cards: (D.raw.events.cards || []).filter((c) => c.scene).map((c) => ({ scene: c.scene, name: c.name })), sound: sound ? sound.on() : false }),
      setWeather, setWeatherSound, sky3: () => dome,
      /** The world's sound (docs/js/worldsound.js): the page plays a move's coins and deeds through it. Null without data/sound.json. */
      sound3: () => ws,
      /** Magic (docs/js/magic.js): castMagic('spell'|'potion', id) shows and sounds it; magicState() is what is showing, for a proof. */
      /** A hero's other form (docs/js/formchange.js): changing() is true while seat i (yours) has the mist round them. */
      changing: (i) => changes.some((c) => c.i === (i === undefined ? seat : i) && c.next), forms: () => ({ on: !!(FCH && FCH.on(D)), stands: Object.fromEntries(formOf), playing: changes.length }),
      castMagic, magicState: () => (magic ? magic.state() : []),
      /** The scene's life (docs/js/scenelife.js): what smokes, what is lit, which birds fly. For proofs and checks. */
      life: () => (life ? life.state() : null),
      /** Your own dog in the scene (docs/js/pet.js), or null: for proofs and checks. */
      pet: () => (pet ? pet.state() : null),
      /** What the sound heard last frame: where you stand, what is underfoot, what stands round you (tools/sound-proof.mjs renders it). */
      heard: () => heardScene,
      wild, onWild: null, earth: () => earthOf(at),
      /** Riding your town's horse (components.json world.ride): riding() says whether you are up, setRide(on) gets you up or down, rideWhy() why you cannot get up, onRide(on) hears a change. */
      riding: () => ride.on, setRide, rideWhy, rideState: () => ({ on: ride.on, speed: ride.speed, gait: ride.gait ? ride.gait.id : null, eye: ride.on ? rideEye() : w.eyeHeight }), onRide: null,
      /** Every trader's vehicle in view, built (docs/js/vehicleform.js): for proofs. */
      /** What stands beside the line (docs/js/trackside.js): for proofs. */
      trackside: () => (trackside ? trackside.state() : null),
      /** The airfields on view (docs/js/airfield.js), and every airship and how it lies: for proofs. */
      airfield: () => (airfield ? { ...airfield.state(), ships: [...traders].filter(([, f]) => f.air).map(([key, f]) => ({ key, berth: f.berth, fly: { ...f.fly }, at: f.vehicle.userData.vehicle.berth, worn: f.vehicle.userData.vehicle.worn || null })) } : null),
      vehicles: () => [...traders.values()].filter((f) => f.vehicle || f.boat).map((f) => ({ look: f.look, group: f.group, vehicle: f.vehicle })),
      /** Riding along with your trader (components.json world.rideAlong): alongStart() gets you up beside the cart (or says why not), alongTo(legs, ms, done) creeps it, alongRead() reads the trip again after a night (false once it has ended), alongStop() gets you off. alongState() is for proofs and checks. */
      alongStart, alongTo, alongRead, alongStop, ridingAlong: () => !!(along && along.on && !along.foot),
      /** Do `then` once the ground of the place on view is in the page: at once when it is. */
      landed: (then) => { let said; loadGround(at, () => { said = then(); }); return said; },
      /** Driving your trader's train (components.json world.drive): the drive in hand, or null, and what to do when a day's line is passed. */
      driving: () => (along && along.drive) || null, onDriveDue: (fn) => { if (along) along.onDue = fn; },
      /** Out with the nets (components.json world.fish): fishBerth() is where the boat would put out (null: no water wide enough), fishStart(o) goes (or says why not), fishing() is the outing in hand, fishStop() comes home. */
      fishBerth, fishStart, fishStop, fishing: () => outing,
      /** Walking the road with your hero (components.json world.walkRoad, P-113): footStart(leg) puts you on the road at the start of today's leg, footState() says how far you have come, alongStop() takes you back to the place on view. */
      footStart, footState, walkingRoad: () => !!(along && along.foot),
      alongState: () => (along ? { on: along.on, route: along.trip.route, from: along.trip.from, to: along.trip.to, legs: along.legs, s: alongS(), legsLeft: along.trip.legsLeft, total: along.trip.total, plan: along.trip.plan, n: along.trip.n, pieces: along.pieces ? along.pieces.children.map((c) => c.userData.step) : [], gate: !!along.gate } : null),
      /** The compass: { target: { kind: 'sign' | 'town', name, angle, m | days }, north } - angles in radians from straight ahead, clockwise. */
      compass };
    global.World.current = handle;
    return handle;
  }

  global.World = { mount, look, modelOf, roomOf, setDetailLevel };
})(typeof window !== 'undefined' ? window : globalThis);
