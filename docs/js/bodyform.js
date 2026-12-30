/*
 * game1 body form - the one kit the animals and the people of the 3D world are
 * made from: rounded parts, lit by the sun, with fur, feathers, leather, skin
 * or cloth on them, casting a shadow.
 *
 * docs/js/wildlife.js builds an animal from its body plan
 * (data/components.json animalModel) and docs/js/townlife.js a person from
 * theirs (personModel); both ask this file for every part, so a deer and the
 * hunter beside it are the same kind of thing in the same light. NOTHING IS
 * DOWNLOADED: a surface is drawn in the page by docs/js/surfaces.js from
 * components.json bodySurfaces.
 *
 * One drawing per SURFACE, never per colour. Each surface is drawn once, in a
 * mid grey, and a part's colour tints it - so thirty-odd kinds of animal in
 * three or four colours each cost six small textures, not a hundred. The
 * texture averages to that grey (surfaces.js brings every drawing back to its
 * wash), and the tint is scaled by the grey's inverse, so far off a part is
 * exactly its own colour.
 *
 *   BodyForm.setLevel(name, spec)            the detail level: its texels and relief (buildingModel.detail)
 *   BodyForm.mat(THREE, hex, surface)        a material: a colour, on a surface or plain
 *   BodyForm.blob(THREE, w, h, d, hex, surf) a rounded part filling a w x h x d box, centred
 *   BodyForm.limb(THREE, a, b, r1, r2, hex, surf, ends)  a tapered limb from a to b, rounded at its ends
 *   BodyForm.tube(THREE, points, r1, r2, hex, surf)      a tapering tube along a curve (horn, antler, tail)
 *   BodyForm.cape(THREE, profile, hex, surf, ragged)     a half-round of cloth hung from the shoulders
 *   BodyForm.sculpted(THREE, scene)          a sculpted body's file, just loaded: a ball round each skin, so one out of sight is not drawn
 *   BodyForm.oneSkeleton(root)               a sculpted body, just cloned: its skins share one skeleton
 * Every mesh it makes casts a shadow.
 */
(function (global) {
  'use strict';

  const GREY = '#B4B4B4';
  const lin = (c) => (c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
  const GREY_LIN = lin(0xB4 / 255);

  let level = { name: 'normal', px: 256, relief: true, anisotropy: 4 };
  const spec = () => { const r = global.GameData && global.GameData.raw && global.GameData.raw.components; return (r && r.bodySurfaces) || null; };
  const seg = () => { const s = spec(); return (s && s.segments && s.segments[level.name]) || [16, 11]; };

  const textures = new Map(), mats = new Map(), geos = new Map();

  /** Move to a detail level: drop the drawings and the geometry of the old one; materials redress on next use. */
  function setLevel(name, s) {
    if (name === level.name && s && s.px === level.px) return;
    level = { name, px: (s && s.px) || 256, relief: !!(s && s.relief), anisotropy: (s && s.anisotropy) || 1 };
    for (const t of textures.values()) { t.map.dispose(); if (t.bump) t.bump.dispose(); }
    textures.clear();
    for (const [key, m] of mats) dress(m, m.userData.surface);
    geos.clear();
  }

  function drawn(THREE, surface) {
    if (textures.has(surface)) return textures.get(surface);
    const S = spec(), sp = S && S[surface];
    if (!sp || !global.Surfaces) { textures.set(surface, null); return null; }
    const out = global.Surfaces.draw(sp, GREY, level.px, { hatch: false, seed: surface.length * 7 });
    const mk = (bytes, srgb) => {
      const t = new THREE.DataTexture(bytes, out.px, out.px, THREE.RGBAFormat);
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true;
      t.anisotropy = level.anisotropy;
      if (srgb) t.encoding = THREE.sRGBEncoding;
      t.repeat.set(...(sp.repeat || [1, 1]));
      t.needsUpdate = true;
      return t;
    };
    const t = { map: mk(out.colour, true), bump: level.relief ? mk(out.height, false) : null };
    textures.set(surface, t);
    return t;
  }

  function dress(m, surface) {
    const THREE = m.userData.THREE, t = surface ? drawn(THREE, surface) : null;
    m.color.set(m.userData.hex);
    if (t) m.color.multiplyScalar(1 / GREY_LIN);
    m.map = t ? t.map : null;
    m.bumpMap = t && t.bump ? t.bump : null;
    m.bumpScale = 0.004;
    m.needsUpdate = true;
  }

  /** A material: `hex` on `surface` (a key of bodySurfaces), or plain when the surface is null. Shared, so never dispose one. */
  function mat(THREE, hex, surface) {
    const key = `${hex}|${surface || ''}`;
    if (mats.has(key)) return mats.get(key);
    const S = spec(), sp = surface && S && S[surface];
    const m = new THREE.MeshStandardMaterial({ roughness: surface === 'horn' ? 0.55 : surface === 'eye' ? 0.15 : 0.9, metalness: 0 });
    m.userData = { THREE, hex, surface: sp ? surface : null };
    dress(m, m.userData.surface);
    mats.set(key, m);
    return m;
  }

  function sphereGeo(THREE) {
    const [w, h] = seg(), key = `s${w}|${h}`;
    if (!geos.has(key)) geos.set(key, new THREE.SphereGeometry(0.5, w, h));
    return geos.get(key);
  }
  function tubeGeo(THREE, taper) {
    const [w] = seg(), q = Math.round(taper * 20) / 20, key = `c${w}|${q}`;
    if (!geos.has(key)) geos.set(key, new THREE.CylinderGeometry(q, 1, 1, w, 1, true));
    return geos.get(key);
  }
  const shade = (m) => { m.castShadow = true; m.userData.body = true; return m; };

  /** A rounded part filling a w x h x d box, centred on its own origin. */
  function blob(THREE, w, h, d, hex, surface) {
    const m = shade(new THREE.Mesh(sphereGeo(THREE), mat(THREE, hex, surface)));
    m.scale.set(Math.max(0.004, w), Math.max(0.004, h), Math.max(0.004, d));
    return m;
  }

  /** A limb from point a to point b (Vector3s in the parent's space), r1 thick at a and r2 at b, rounded at the ends unless `ends` is false. */
  function limb(THREE, a, b, r1, r2, hex, surface, ends) {
    const g = new THREE.Group(), d = new THREE.Vector3().subVectors(b, a), len = Math.max(0.002, d.length());
    const big = Math.max(0.002, r1), m = shade(new THREE.Mesh(tubeGeo(THREE, r2 / big), mat(THREE, hex, surface)));
    m.scale.set(big, len, big);
    m.position.copy(a).addScaledVector(d, 0.5);
    m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize());
    g.add(m);
    if (ends !== false) {
      const ca = blob(THREE, r1 * 2, r1 * 2, r1 * 2, hex, surface); ca.position.copy(a); g.add(ca);
      const cb = blob(THREE, r2 * 2, r2 * 2, r2 * 2, hex, surface); cb.position.copy(b); g.add(cb);
    }
    return g;
  }

  /** A tube along a smooth curve through `points`, tapering from r1 to r2, with a rounded tip. */
  function tube(THREE, points, r1, r2, hex, surface) {
    const g = new THREE.Group(), [w] = seg();
    const curve = new THREE.CatmullRomCurve3(points), n = Math.max(6, points.length * 4);
    const geo = new THREE.TubeGeometry(curve, n, 1, Math.max(6, Math.round(w / 2)), false);
    /* taper: scale each ring about the curve by how far along it is */
    const pos = geo.attributes.position, rings = n + 1, per = pos.count / rings, c = new THREE.Vector3(), p = new THREE.Vector3();
    for (let i = 0; i < rings; i++) {
      const t = i / n, r = r1 + (r2 - r1) * t; curve.getPointAt(t, c);
      for (let j = 0; j < per; j++) { const k = i * per + j; p.fromBufferAttribute(pos, k).sub(c).multiplyScalar(r).add(c); pos.setXYZ(k, p.x, p.y, p.z); }
    }
    geo.computeVertexNormals();
    g.add(shade(new THREE.Mesh(geo, mat(THREE, hex, surface))));
    const tip = blob(THREE, r2 * 2, r2 * 2, r2 * 2, hex, surface); tip.position.copy(points[points.length - 1]); g.add(tip);
    return g;
  }

  /** A half-round of cloth hung behind: `profile` is [[radius, y], ...] from the top down; `ragged` frays the hem. */
  function cape(THREE, profile, hex, surface, ragged) {
    const [w] = seg(), pts = profile.map(([r, y]) => new THREE.Vector2(r, y));
    const geo = new THREE.LatheGeometry(pts, Math.max(12, w * 2), Math.PI / 2, Math.PI);
    if (ragged) {
      const pa = geo.attributes.position, low = profile[profile.length - 1][1];
      for (let i = 0; i < pa.count; i++) if (pa.getY(i) <= low + 1e-6) pa.setY(i, low + ragged * (Math.sin(i * 1.7) * 0.5 + Math.sin(i * 0.43) * 0.6));
      geo.computeVertexNormals();
    }
    const m = shade(new THREE.Mesh(geo, mat(THREE, hex, surface)));
    m.material.side = THREE.DoubleSide;
    return m;
  }

  /**
   * A sculpted body's file, just loaded. A skin moves with its bones, so the renderer cannot tell by itself where it is; left
   * uncut, every animal and person in the place was drawn in every frame, in view or not. Each skin gets a ball round the
   * WHOLE body, twice as wide as the body is, so a stride, a swing or a fall never leaves it and nothing vanishes at the edge
   * of the screen. What a hand carries is no skin and keeps its own bounds.
   */
  function sculpted(THREE, scene) {
    scene.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(scene), mid = box.getCenter(new THREE.Vector3()), r = box.getSize(new THREE.Vector3()).length();
    scene.traverse((o) => {
      if (!o.isSkinnedMesh) return;
      o.geometry.boundingSphere = new THREE.Sphere(mid.clone().applyMatrix4(o.matrixWorld.clone().invert()), r / o.matrixWorld.getMaxScaleOnAxis());
      o.frustumCulled = true;
    });
  }

  /**
   * A sculpted body, just cloned. The clone gives each of its skins (body, hood, boots, eyes) a skeleton of its own over the same
   * bones, and each was worked out and sent to the graphics card in every frame. Skins with the same bones at the same rest share
   * the first one's.
   */
  function oneSkeleton(root) {
    const kept = [];
    root.traverse((o) => {
      if (!o.isSkinnedMesh) return;
      const k = o.skeleton, same = kept.find((q) => q.bones.length === k.bones.length && q.bones.every((b, i) => b === k.bones[i] && q.boneInverses[i].equals(k.boneInverses[i])));
      if (same) o.skeleton = same; else kept.push(k);
    });
    return root;
  }

  global.BodyForm = { setLevel, mat, blob, limb, tube, cape, sculpted, oneSkeleton, level: () => level.name };
})(typeof window !== 'undefined' ? window : globalThis);
