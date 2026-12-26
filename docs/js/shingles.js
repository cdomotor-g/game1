/*
 * game1 shingles - the sign hung on the front of a building: a painted board
 * with a picture of the trade and the building's name, on two iron arms out of
 * the wall over its door.
 *
 * WHAT is on a sign is the building's own `sign` (data/buildings.json): a good's
 * picture ({ commodity }) or a mark ({ mark }, components.json world.shingle.marks,
 * drawn in the same parts as a good's icon). HOW a sign looks - its size, its
 * colours, its iron - is components.json world.shingle. WHERE it hangs is worked
 * out, not typed (a building may cap its board, sign.scale, or say where on its front it
 * hangs, sign.at): the front of the model on view is felt with rays and the board
 * goes over the door, or beside it where a porch or a low eave is in the way,
 * far enough out to clear whatever stands proud of the wall. A building with no
 * front wall (a well, an open pavilion) has its sign on a post at its corner.
 *
 * No image files: the board is drawn in the page. The pop-up that names what you
 * point at shows the same picture (`svg`), so sign and screen cannot disagree.
 */
(function (global) {
  'use strict';

  const spec = (D) => D.raw.components.world.shingle;
  const signOf = (D, id) => { const b = D.byId.building.get(id); return (b && b.sign) || null; };
  /** The parts of a building's trade picture, on a 100 by 100 grid, or null. */
  function partsOf(D, id) {
    const s = signOf(D, id);
    if (!s) return null;
    if (s.mark) return spec(D).marks[s.mark] || null;
    const c = D.byId.commodity.get(s.commodity);
    return c && c.icon ? c.icon.parts : null;
  }
  /**
   * How each role of a part is inked: fill, stroke, width on the 100 grid. A picture
   * of many small parts (an ear of grain) takes a finer line, or it is a black blot.
   */
  function inkOf(P, wash, count) {
    return {
      body: { fill: wash, stroke: P.ink, w: P.line * (count > 12 ? 0.4 : 1) },
      solid: { fill: P.ink, stroke: null, w: 0 },
      line: { fill: null, stroke: P.ink, w: P.line * 0.6 },
      stalk: { fill: null, stroke: P.ink, w: P.line * 1.5 },
      /* a dark good (coal, charcoal, oil) is ink with its glints scratched out in the board's colour */
      dark: { fill: P.ink, stroke: P.ink, w: P.line * 0.6 },
      mark: { fill: P.ink, stroke: null, w: 0 },
      awn: { fill: null, stroke: P.ink, w: P.line * 0.35 },
      hl: { fill: null, stroke: P.board, w: P.line * 0.6 },
      eye: { fill: P.board, stroke: null, w: 0 },
    };
  }
  const washOf = (D, id) => { const S = spec(D), s = signOf(D, id); return S.washes[(s && s.wash) || S.wash]; };

  /** The trade picture as an inline SVG, for the pop-up. */
  function svg(D, id) {
    const parts = partsOf(D, id);
    if (!parts) return '';
    const I = inkOf(spec(D).paint, washOf(D, id), (partsOf(D, id) || []).length);
    return `<svg viewBox="4 4 92 92" aria-hidden="true">${parts.map((p) => { const k = I[p.role] || I.line; return `<path d="${p.d}" fill="${k.fill || 'none'}"${k.stroke ? ` stroke="${k.stroke}" stroke-width="${k.w}" stroke-linecap="round" stroke-linejoin="round"` : ''}/>`; }).join('')}</svg>`;
  }

  /** A name on one line, or on two where that lets it stand bigger. */
  function linesOf(g, name, wide, S) {
    const font = (px) => { g.font = `700 ${px}px ${S.paint.font}`; };
    const fit = (lines) => { font(100); return Math.min(...lines.map((l) => (100 * wide) / g.measureText(l).width)); };
    const words = name.split(' ');
    let best = { lines: [name], px: Math.min(fit([name]), S.paint.nameMax) };
    for (let k = 1; k < words.length; k++) {
      const lines = [words.slice(0, k).join(' '), words.slice(k).join(' ')], px = Math.min(fit(lines), S.paint.nameMax * 0.68);
      if (px > best.px * 1.15) best = { lines, px };
    }
    font(best.px);
    return best;
  }

  const faces = new Map();
  /** The board's face: the picture, and the name under it. Drawn once a building. */
  function face(THREE, D, id) {
    if (faces.has(id)) return faces.get(id);
    const S = spec(D), P = S.paint, [bw, bh] = S.board, W = P.px, H = Math.round((W * bh) / bw);
    const c = document.createElement('canvas'); c.width = W; c.height = H;
    const g = c.getContext('2d');
    g.fillStyle = P.board; g.fillRect(0, 0, W, H);
    /* a worn board: a few long grains, the same every time */
    g.strokeStyle = P.grain; g.lineWidth = 2; g.globalAlpha = 0.5;
    for (let k = 1; k < 7; k++) { const y = (H * k) / 7; g.beginPath(); g.moveTo(0, y); g.bezierCurveTo(W * 0.3, y + 7 * ((k % 3) - 1), W * 0.6, y - 6 * ((k % 2) * 2 - 1), W, y + 3); g.stroke(); }
    g.globalAlpha = 1;
    const name = linesOf(g, D.name('building', id), W * 0.86, S), rows = name.lines.length, foot = H * 0.95 - name.px * 0.98 * rows;
    const parts = partsOf(D, id);
    if (parts) {
      const side = Math.min(foot - H * 0.05, W * 0.8), I = inkOf(P, washOf(D, id), (partsOf(D, id) || []).length);
      g.save(); g.translate((W - side) / 2, H * 0.05); g.scale(side / 92, side / 92); g.translate(-4, -4);
      g.lineCap = g.lineJoin = 'round';
      for (const p of parts) {
        const k = I[p.role] || I.line, path = new global.Path2D(p.d);
        if (k.fill) { g.fillStyle = k.fill; g.fill(path); }
        if (k.stroke) { g.strokeStyle = k.stroke; g.lineWidth = k.w; g.stroke(path); }
      }
      g.restore();
    }
    g.fillStyle = P.ink; g.textAlign = 'center'; g.textBaseline = 'alphabetic';
    name.lines.forEach((l, k) => g.fillText(l, W / 2, foot + name.px * (0.8 + 0.98 * k)));
    const t = new THREE.CanvasTexture(c); t.encoding = THREE.sRGBEncoding; t.anisotropy = 4;
    faces.set(id, t);
    return t;
  }

  let kit = null;
  function materials(THREE, S) {
    if (!kit) kit = { iron: new THREE.MeshLambertMaterial({ color: S.iron.colour }), wood: new THREE.MeshLambertMaterial({ color: S.frame.colour }), box: new THREE.BoxGeometry(1, 1, 1) };
    return kit;
  }
  /** A square bar from a to b. */
  function bar(THREE, mat, a, b, thick) {
    const K = kit, m = new THREE.Mesh(K.box, mat), A = new THREE.Vector3(...a), B = new THREE.Vector3(...b);
    m.position.copy(A).add(B).multiplyScalar(0.5);
    m.scale.set(thick, thick, Math.max(0.01, A.distanceTo(B)));
    m.lookAt(B); m.castShadow = true;
    return m;
  }

  /** The board itself, its middle at 0,0,0, readable from before and behind. */
  function board(THREE, D, id) {
    const S = spec(D), K = materials(THREE, S), [w, h] = S.board, F = S.frame, g = new THREE.Group(), map = face(THREE, D, id);
    const back = new THREE.Mesh(K.box, K.wood); back.scale.set(w, h, F.deep); back.castShadow = true; g.add(back);
    /* lit by the day, with a little of its own light so a name can still be read at dusk */
    const paint = new THREE.MeshLambertMaterial({ map, emissive: 0xffffff, emissiveMap: map, emissiveIntensity: S.paint.glow });
    for (const s of [1, -1]) {
      const f = new THREE.Mesh(new THREE.PlaneGeometry(w - F.wide * 2, h - F.wide * 2), paint);
      f.position.z = s * (F.deep / 2 + 0.004); if (s < 0) f.rotation.y = Math.PI;
      f.receiveShadow = true; g.add(f);
      for (const y of [h / 2 - F.wide / 2, -h / 2 + F.wide / 2]) { const r = new THREE.Mesh(K.box, K.wood); r.scale.set(w, F.wide, 0.03); r.position.set(0, y, s * (F.deep / 2 + 0.012)); g.add(r); }
      for (const x of [w / 2 - F.wide / 2, -w / 2 + F.wide / 2]) { const r = new THREE.Mesh(K.box, K.wood); r.scale.set(F.wide, h, 0.03); r.position.set(x, 0, s * (F.deep / 2 + 0.012)); g.add(r); }
    }
    return g;
  }

  /**
   * Where a board goes on a front. `probe(x, y)` is how far out the front stands
   * there (metres, along +z), or null where there is nothing; `door` is { x, w, h }.
   * Over the door is wanted most, then beside it. Returns { x, y, z, arms: [[x, z]] }
   * with y the board's middle, or null where no wall will take one that `scale` big.
   */
  function hangAt(S, probe, door, wall, scale, set) {
    const w = S.board[0] * scale, h = S.board[1] * scale, H = S.hang, best = { cost: Infinity, at: null };
    const tries = [], clear = H.clear;
    /* a building that says where its sign goes has it there: [its middle across, its foot up] */
    if (set) tries.push({ x: set[0], y: set[1] + h / 2, cost: 0 });
    else for (let up = 0; up <= H.climb + 1e-9; up += 0.15) tries.push({ x: door.x, y: door.h + H.overDoor + h / 2 + up, cost: up * 0.5 });
    if (!set) for (const s of [1, -1]) for (let out = 0; out <= 1.2; out += 0.3) tries.push({ x: door.x + s * (door.w / 2 + w / 2 + H.besideDoor + out), y: H.besideY + h / 2, cost: H.besideCost + out * 0.3 });
    for (const c of tries) {
      const top = c.y + h / 2 + H.drop, arms = [];
      let far = -Infinity;
      for (const ax of [-1, 1]) { const x = c.x + ax * w * H.armsAt, z = probe(x, top); if (z === null) { arms.length = 0; break; } arms.push([x, z]); }
      if (!arms.length) continue;
      /* its top corners must have front behind them, or a big board stands out past the slopes of a small gable */
      if (probe(c.x - w / 2, c.y + h / 2) === null || probe(c.x + w / 2, c.y + h / 2) === null) continue;
      /* the whole board, a hand wider than it is, must clear what stands proud of the wall */
      for (let i = 0; i <= 4; i++) for (let k = 0; k <= 5; k++) { const z = probe(c.x + (i / 4 - 0.5) * (w + 0.2), c.y - h / 2 + (k / 5) * (h + H.drop)); if (z !== null) far = Math.max(far, z); }
      const z = Math.max(far, arms[0][1], arms[1][1]) + clear, reach = z - Math.min(arms[0][1], arms[1][1]);
      /* an arm must come off the wall, not off the edge of a roof standing out in front of it */
      const off = Math.max(0, Math.max(arms[0][1], arms[1][1]) - wall - 0.35) + Math.abs(arms[0][1] - arms[1][1]);
      const cost = c.cost + Math.max(0, reach - clear) * 1.2 + off * 2;
      if (cost < best.cost) { best.cost = cost; best.at = { x: c.x, y: c.y, z, top, arms, reach, cost, scale }; }
    }
    return best.at && best.at.reach <= H.reachMax ? best.at : null;
  }

  /**
   * A gable too small to hang one from has its board fixed flat to the wall, under
   * the peak: every corner must have front behind it. Same answer as hangAt, no arms.
   */
  function fixAt(S, probe, door, scale) {
    const w = S.board[0] * scale, h = S.board[1] * scale, H = S.hang;
    for (let up = 0; up <= 0.45 + 1e-9; up += 0.05) {
      const y = door.h + H.fixedOver + h / 2 + up;
      let far = -Infinity, all = true;
      for (let i = 0; i <= 4 && all; i++) for (let k = 0; k <= 4; k++) { const z = probe(door.x + (i / 4 - 0.5) * w, y + (k / 4 - 0.5) * h); if (z === null) { all = false; break; } far = Math.max(far, z); }
      if (all && far < door.wall + 0.5) return { x: door.x, y, z: far + S.frame.deep / 2 + 0.02, top: y + h / 2, arms: [], reach: 0, cost: up, scale };
    }
    return null;
  }

  /** A sign on its arms, in the front's own frame (+z out of the wall). */
  function onWall(THREE, D, id, at) {
    const S = spec(D), K = materials(THREE, S), I = S.iron, w = S.board[0] * at.scale, h = S.board[1] * at.scale, g = new THREE.Group();
    const b = board(THREE, D, id); b.scale.setScalar(at.scale); b.position.set(at.x, at.y, at.z); g.add(b);
    for (const [x, z] of at.arms) {
      g.add(bar(THREE, K.iron, [x, at.top, z - 0.1], [x, at.top, at.z + 0.1], I.thick));
      g.add(bar(THREE, K.iron, [x, at.top, at.z], [x, at.y + h / 2, at.z], I.thick * 0.6));
      /* a long arm wants a stay above it; a short one holds itself */
      if (at.z - z > S.hang.brace) g.add(bar(THREE, K.iron, [x, at.top + S.hang.brace, z - 0.05], [x, at.top, z + (at.z - z) * 0.85], I.thick * 0.7));
    }
    if (at.arms.length) g.add(bar(THREE, K.iron, [at.x - w * S.hang.armsAt, at.top, at.z], [at.x + w * S.hang.armsAt, at.top, at.z], I.thick * 0.7));
    return g;
  }
  /** A sign hung from a post's arm, the post standing at 0,0,0. */
  function onPost(THREE, D, id) {
    const S = spec(D), K = materials(THREE, S), P = S.post, [w, h] = S.board, g = new THREE.Group(), y = P.high - 0.22;
    g.add(bar(THREE, K.wood, [0, -0.4, 0], [0, P.high, 0.0001], P.thick));
    g.add(bar(THREE, K.wood, [-0.15, y, 0], [w + 0.35, y, 0], P.thick * 0.75));
    g.add(bar(THREE, K.wood, [0, y - 0.5, 0], [0.5, y, 0], P.thick * 0.55));
    const b = board(THREE, D, id), x = w / 2 + 0.2; b.children[0].name = 'post-board'; b.position.set(x, y - S.hang.drop - h / 2, 0); g.add(b);
    for (const s of [-1, 1]) g.add(bar(THREE, K.iron, [x + s * w * S.hang.armsAt, y, 0], [x + s * w * S.hang.armsAt, y - S.hang.drop, 0], S.iron.thick * 0.6));
    return g;
  }

  /**
   * The sign for a building, in the building's own frame. `solid` is the model on
   * view (the sculpted one, or the built one until it comes), standing at the
   * origin; `room` its room as BuildingForm.interior gives it, or null;
   * `bounds` its footprint. Null for a building with no `sign`.
   */
  function make(THREE, D, id, solid, room, bounds) {
    if (!signOf(D, id)) return null;
    const S = spec(D), g = new THREE.Group(), door = room && room.doors[0];
    if (door && !signOf(D, id).post) {
      const turn = (room.turn * Math.PI) / 180, frame = new THREE.Matrix4().makeRotationY(turn).setPosition(room.at[0], 0, room.at[1]);
      const meshes = [];
      solid.updateMatrixWorld(true);
      solid.traverse((o) => { if (o.isMesh) meshes.push(o); });
      const ray = new THREE.Raycaster(), from = new THREE.Vector3(), dir = new THREE.Vector3(0, 0, -1).transformDirection(frame), cast = THREE.Mesh.prototype.raycast, start = room.d / 2 + 3;
      const probe = (x, y) => {
        ray.set(from.set(x, y, start).applyMatrix4(frame), dir); ray.far = 4.5;
        const hits = [];
        for (const m of meshes) cast.call(m, ray, hits);
        return hits.length ? start - Math.min(...hits.map((q) => q.distance)) : null;
      };
      /* a small front takes a smaller board before it is given a post */
      let at = null;
      const sign = signOf(D, id), scales = S.scales.filter((k) => k <= (sign.scale || 1));
      for (const k of scales) if ((at = hangAt(S, probe, door, room.d / 2, k, sign.at))) break;
      if (!at) for (const k of scales) if ((at = fixAt(S, probe, { x: door.x, h: door.h, wall: room.d / 2 }, k))) break;
      if (at) {
        g.add(onWall(THREE, D, id, at));
        g.position.set(room.at[0], 0, room.at[1]); g.rotation.y = turn;
        g.userData.hung = at;
        return g;
      }
    }
    const f = onPost(THREE, D, id);
    if (door) {
      /* by the front the door is in, whichever way the hall is turned */
      const [px, pz] = signOf(D, id).stand || [room.w / 2 + S.post.aside, room.d / 2 + S.post.before];
      f.position.set(px, 0, pz);
      g.position.set(room.at[0], 0, room.at[1]); g.rotation.y = (room.turn * Math.PI) / 180;
    } else if (signOf(D, id).stand) {
      const sign = signOf(D, id);
      /* a building whose front is not on +z and has no room to tell which way it faces: the sign's own place (buildings.json `sign.stand`, `turn`) */
      f.position.set(sign.stand[0], 0, sign.stand[1]);
      f.rotation.y = ((sign.turn || 0) * Math.PI) / 180;
    } else f.position.set(bounds.x1 + S.post.aside, 0, bounds.z1 + S.post.before);
    g.add(f); f.userData.post = true; g.userData.hung = { post: true };
    return g;
  }

  global.Shingles = { make, svg, signOf, partsOf, hangAt };
})(typeof window !== 'undefined' ? window : globalThis);
