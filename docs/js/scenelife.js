/*
 * game1 scene life - smoke, lit windows and birds (GOOD-TO-GREAT 7.3). A place
 * with nothing moving in it looks like a tech demo, so the scene breathes - but
 * only ever with what the town really holds and does (Q2.1):
 *
 *   smoke    rises from a building while a worker is working a job there whose
 *            recipe burns fuel (data/recipes.json `fuel`, or a kiln), builds up
 *            while the work goes on and dies away once it stops: no smoke from
 *            an idle smithy;
 *   windows  glow at dusk and after, in a house where somebody lives - the
 *            town's workers at home are put into its housing in the order it
 *            was built, and a house nobody is in stays dark;
 *   birds    gulls over a dock, a harbour or a ship a town owns and has
 *            moored; rooks on a field whose crop is ripe and not yet cut.
 *
 * How each is drawn is components.json townLife.life; how many follows the
 * Detail setting. Nothing here is a rule. The logic half (burns, workedAt,
 * occupancy, birdsFor, Heat) needs no THREE and no DOM, so tools/check-world.mjs
 * plays it; the drawing half takes THREE as an argument.
 *
 * The same "who is working" list is what the town's work SOUND reads
 * (docs/js/worldsound.js, data/sound.json heardFor), so the ear and the eye
 * cannot disagree: a forge you can hear is a forge that is lit.
 */
(function (global) {
  'use strict';

  const LK = (D) => D.raw.components.townLife.life;
  const paint = (D, path) => (global.TownLife ? global.TownLife.paint(path) : '#888888');

  /* ------------------------------------------------------------ logic */

  /** The building a job is done at, from its recipe: its own, else the one it may also be done at; null for a job on the land. */
  function buildingOf(D, recipeId) {
    const r = D.byId.recipe.get(recipeId), site = r && r.site;
    return site ? site.building || site.orBuilding || null : null;
  }

  /** Does this job burn fuel? The recipe says so, or it is done in a kiln. */
  function burns(D, recipeId) {
    const r = D.byId.recipe.get(recipeId), b = buildingOf(D, recipeId);
    return !!(r && (r.fuel || (b && LK(D).smoke.kilns.includes(b))));
  }

  /** Every building a job is done at: the ones whose work the ear and the eye follow. */
  let jobB = null;
  function jobBuildings(D) {
    if (!jobB) {
      /* a place that is heard as a crowd (the market, the inn, the trading house) is gated by who is at the stall, not by its jobs */
      const crowd = new Set(((D.raw.sound && D.raw.sound.work) || []).filter((w) => w.voices.includes('crowd')).map((w) => w.building));
      jobB = new Set();
      for (const r of D.raw.recipes.recipes) { const id = r.site && (r.site.building || r.site.orBuilding); if (id && !crowd.has(id)) jobB.add(id); }
    }
    return jobB;
  }

  /** Does a building hold what some bird comes for? */
  const birdsHeldBy = (D, id) => LK(D).birds.kinds.some((k) => (k.holds.buildings || []).includes(id));

  /**
   * What a crew's workers are doing, as the scene reads it. `busy` is
   * TownLife crew.busy(seat): [{ action, face }]. Returns the buildings being
   * worked (their id) and whether any of them burns fuel:
   * { working: [{ id, burns }], stall: n } - `stall` is how many are trading at the stall.
   */
  function workedAt(D, busy, stallSpot) {
    const working = [], seen = new Set();
    let stall = 0;
    for (const b of busy || []) {
      const a = b.action;
      if (!a) continue;
      if (a.kind === 'job') {
        const id = buildingOf(D, a.id);
        if (id && !seen.has(id)) { seen.add(id); working.push({ id, burns: burns(D, a.id) }); }
      } else if (b.face && b.face === stallSpot) stall++;
    }
    return { working, stall };
  }

  /**
   * Who lives where: the workers at home are put into the town's housing in the
   * order it was built, each house taking what it holds (data/buildings.json
   * `housing`). Returns { [building uid]: people living there }. A house with
   * nobody in it is not in the list; workers with no house to go to light nothing.
   */
  function occupancy(D, tw) {
    const out = {};
    let left = Math.max(0, (tw.workers || 0) - (tw.trader ? 1 : 0));
    for (const b of tw.buildings || []) {
      const def = D.byId.building.get(b.id), room = (def && def.housing) || 0;
      if (!room || left <= 0) continue;
      const n = Math.min(room, left);
      out[b.uid] = n; left -= n;
    }
    return out;
  }

  /**
   * The birds the scene shows, from where the town holds what holds them:
   * holders = [{ kind: 'building', id, x, z } | { kind: 'moored', x, z } | { kind: 'ripe', x, z }].
   * Returns [{ kind, x, z, n }]: one flock a holder, a few birds each, never more than `most` a kind.
   */
  function birdsFor(D, holders, level) {
    const B = LK(D).birds, most = (B.byDetail[level] || B.byDetail.normal).most, out = [];
    for (const k of B.kinds) {
      let left = most;
      for (const h of holders) {
        if (left <= 0) break;
        const w = k.holds, hit = (h.kind === 'building' && (w.buildings || []).includes(h.id)) || (h.kind === 'moored' && w.moored) || (h.kind === 'ripe' && w.ripeCrop);
        if (!hit) continue;
        const n = Math.min(left, k.perHolder || 2);
        out.push({ kind: k.id, x: h.x, z: h.z, n }); left -= n;
      }
    }
    return out;
  }

  /**
   * How hot each thing is, between 0 and 1: it warms while it is worked and
   * cools after, and remembers how long since it last was. heat(key, working)
   * every frame for what is being worked; the rest cool by themselves.
   */
  function Heat(D) {
    const S = () => LK(D).smoke, items = new Map();
    const get = (key) => { let h = items.get(key); if (!h) { h = { heat: 0, since: Infinity, burns: false }; items.set(key, h); } return h; };
    return {
      /** `now` is the set of { key, burns } being worked this frame. */
      step(dt, now) {
        const on = new Map(now.map((x) => [x.key, x]));
        for (const k of on.keys()) get(k);
        for (const [key, h] of items) {
          const x = on.get(key);
          if (x) { h.since = 0; h.burns = x.burns; h.heat = Math.min(1, h.heat + dt / S().heatUpS); }
          else { h.since += dt; h.heat = Math.max(0, h.heat - dt / S().heatDownS); }
        }
      },
      heat: (key) => { const h = items.get(key); return h && h.burns ? h.heat : 0; },
      /** Was it being worked within the last `s` seconds? */
      worked: (key, s) => { const h = items.get(key); return !!h && h.since <= s; },
      clear() { items.clear(); },
      all: () => [...items].map(([key, h]) => ({ key, ...h })),
    };
  }

  /* ------------------------------------------------------------ drawing */

  const rnd = (seed) => { let s = (seed >>> 0) || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); };

  /** A soft round puff, drawn once: white in the middle, clear at the edge. */
  let puffTex = null;
  function puffTexture(THREE) {
    if (puffTex) return puffTex;
    const c = document.createElement('canvas'); c.width = c.height = 64;
    const g = c.getContext('2d'), r = g.createRadialGradient(32, 32, 2, 32, 32, 31);
    r.addColorStop(0, 'rgba(255,255,255,0.95)'); r.addColorStop(0.55, 'rgba(255,255,255,0.45)'); r.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = r; g.fillRect(0, 0, 64, 64);
    puffTex = new THREE.CanvasTexture(c);
    return puffTex;
  }

  /** One bird: a small body and two wings that beat (wing.userData.flap), standing on y = 0 facing +z. */
  function bird(THREE, spec, col, wing) {
    const g = new THREE.Group(), s = spec.spanM;
    const body = new THREE.Mesh(new THREE.ConeGeometry(s * 0.14, s * 0.55, 5), new THREE.MeshBasicMaterial({ color: col }));
    body.rotation.x = Math.PI / 2; g.add(body);
    const wg = new THREE.BufferGeometry();
    wg.setAttribute('position', new THREE.Float32BufferAttribute([0, 0, s * 0.18, s * 0.5, 0, -s * 0.05, 0, 0, -s * 0.18], 3));
    wg.computeVertexNormals();
    const wm = new THREE.MeshBasicMaterial({ color: wing, side: THREE.DoubleSide });
    const l = new THREE.Mesh(wg, wm), r = new THREE.Mesh(wg, wm);
    r.scale.x = -1;
    g.add(l, r); g.userData.wings = [l, r];
    return g;
  }

  /**
   * The scene's life. world.js makes one per page and calls:
   *   life.clear()                       when the stage is built again
   *   life.smokeAt(key, point, id)       a building that could smoke: its chimney, in stage metres
   *   life.windowsOf(key, group)         a lived-in house: its model, whose windows may glow
   *   life.birds(list, level, H)         birdsFor()'s flocks, drawn
   *   life.update(dt, { working, night, wind, now, hidden })  every frame
   * `working` is [{ key, burns }] being worked now; `night` is how dark the sky is, 0 to 1.
   */
  function create(THREE, D, opts) {
    const o = opts || {}, H = o.H || (() => 0), K = () => LK(D);
    const group = new THREE.Group(); group.name = 'scenelife';
    const heat = Heat(D);
    let smokers = [], lit = [], flocks = [], level = 'normal';
    const dayCol = () => new THREE.Color(paint(D, K().smoke.colour)), nightCol = () => new THREE.Color(paint(D, K().smoke.night));

    function clear() {
      for (const s of smokers) group.remove(s.group);
      for (const f of flocks) group.remove(f.group);
      for (const l of lit) { l.mats.forEach((m) => m.dispose()); }
      smokers = []; lit = []; flocks = [];
    }

    function smokeAt(key, p, id, detail) {
      const S = K().smoke, n = (S.byDetail[detail || level] || S.byDetail.normal).puffs, g = new THREE.Group(), puffs = [], r = rnd(key.length * 977 + Math.round(p.x * 31 + p.z * 17));
      g.position.set(p.x, p.y, p.z);
      for (let k = 0; k < n; k++) {
        const m = new THREE.SpriteMaterial({ map: puffTexture(THREE), color: dayCol(), transparent: true, opacity: 0, depthWrite: false });
        const sp = new THREE.Sprite(m); sp.visible = false; g.add(sp);
        puffs.push({ sp, phase: k / n, size: S.sizeM[0] + (S.sizeM[1] - S.sizeM[0]) * r(), sway: r() * 6.28 });
      }
      group.add(g);
      smokers.push({ key, id, group: g, puffs });
    }

    function windowsOf(key, body) {
      const mats = [];
      body.traverse((m) => {
        /* the model's windows are its `ink` mesh; a picked mesh's userData is the pick's, so the material says which it is */
        if (m.isMesh && m.material && m.material.userData && m.material.userData.surface === 'ink' && m.material.emissive) {
          m.material = m.material.clone(); m.material.emissive = new THREE.Color(0, 0, 0); m.material.userData = { base: m.material.color.clone() }; mats.push(m.material);
        }
      });
      if (mats.length) lit.push({ key, mats });
    }

    function birds(list, lv, heightAt) {
      level = lv || level;
      const B = K().birds, ground = heightAt || H;
      for (const f of list) {
        const spec = B.kinds.find((k) => k.id === f.kind);
        if (!spec) continue;
        const g = new THREE.Group(), col = paint(D, spec.colour), wing = paint(D, spec.wing), items = [], r = rnd(Math.round(f.x * 13 + f.z * 7) + f.n);
        for (let k = 0; k < f.n; k++) {
          const b = bird(THREE, spec, col, wing); g.add(b);
          items.push({ b, a: r() * 6.28, rr: spec.circleM ? spec.circleM * (0.6 + 0.8 * r()) : (spec.settleM || 1) * Math.sqrt(r()), h: spec.heightM ? spec.heightM[0] + (spec.heightM[1] - spec.heightM[0]) * r() : 0, ph: r() * 6.28, dir: r() < 0.5 ? 1 : -1 });
        }
        group.add(g);
        flocks.push({ spec, x: f.x, z: f.z, group: g, items, ground });
      }
    }

    function update(dt, c) {
      group.visible = !c.hidden;
      heat.step(dt, c.working || []);
      const night = Math.max(0, Math.min(1, c.night || 0)), W = K().windows, glow = Math.max(0, Math.min(1, (night - W.from) / Math.max(1e-6, W.full - W.from)));
      const col = dayCol().lerp(nightCol(), night), S = K().smoke, now = c.now || 0;
      for (const s of smokers) {
        const h = heat.heat(s.key);
        s.group.visible = h > 0.01;
        if (!s.group.visible) continue;
        for (const p of s.puffs) {
          const f = (now / S.lifeS + p.phase) % 1, on = p.phase < h + 0.0001;
          p.sp.visible = on;
          if (!on) continue;
          const wx = (c.wind ? c.wind.x : 0.4) * S.driftM, wz = (c.wind ? c.wind.z : 0.2) * S.driftM;
          p.sp.position.set(wx * f * f + Math.sin(f * 5 + p.sway) * 0.25, f * S.riseM, wz * f * f + Math.cos(f * 4 + p.sway) * 0.25);
          const sc = p.size * (0.5 + 1.6 * f); p.sp.scale.set(sc, sc, 1);
          p.sp.material.opacity = S.opacity * Math.sin(Math.PI * Math.min(1, f * 1.15)) * Math.min(1, h * 1.5);
          p.sp.material.color.copy(col);
        }
      }
      for (const l of lit) for (const m of l.mats) { m.emissive.set(paint(D, W.lamp)); m.emissiveIntensity = glow * 1.4; m.color.copy(m.userData.base).lerp(new THREE.Color(paint(D, W.lamp)), glow * 0.9); }
      for (const f of flocks) {
        for (const it of f.items) {
          const sp = f.spec;
          if (sp.circleM) {
            const a = it.a + it.dir * now * sp.speed, x = f.x + Math.cos(a) * it.rr, z = f.z + Math.sin(a) * it.rr;
            it.b.position.set(x, f.ground(x, z) + it.h + Math.sin(now * 0.8 + it.ph) * 0.6, z);
            it.b.rotation.y = Math.atan2(-Math.sin(a) * it.dir, Math.cos(a) * it.dir); it.b.rotation.z = 0.25 * it.dir;
            const flap = Math.sin(now * sp.flap + it.ph) * 0.7; it.b.userData.wings[0].rotation.z = flap; it.b.userData.wings[1].rotation.z = -flap;
          } else {
            /* a bird on the ground: pecking, now and then a hop */
            const x = f.x + Math.cos(it.a) * it.rr, z = f.z + Math.sin(it.a) * it.rr, peck = Math.max(0, Math.sin(now * 2.3 + it.ph));
            it.b.position.set(x, f.ground(x, z) + 0.12, z); it.b.rotation.y = it.a + it.ph; it.b.rotation.x = peck * 0.5;
            it.b.userData.wings[0].rotation.z = -0.6; it.b.userData.wings[1].rotation.z = 0.6;
          }
        }
      }
    }

    /** For a proof or a check: what is lit, smoking and flying right now. */
    function state() {
      return {
        smoking: smokers.filter((s) => heat.heat(s.key) > 0.01).map((s) => ({ key: s.key, id: s.id, heat: +heat.heat(s.key).toFixed(2), puffs: s.puffs.filter((p) => p.sp.visible).length })),
        smokers: smokers.map((s) => s.id),
        chimneys: smokers.map((s) => ({ id: s.id, x: +s.group.position.x.toFixed(2), y: +s.group.position.y.toFixed(2), z: +s.group.position.z.toFixed(2) })),
        windows: lit.map((l) => ({ key: l.key, glow: +(l.mats[0].emissiveIntensity || 0).toFixed(2) })),
        birds: flocks.map((f) => ({ kind: f.spec.id, n: f.items.length })),
      };
    }

    return { group, heat, clear, smokeAt, windowsOf, birds, update, state };
  }

  global.SceneLife = { buildingOf, burns, jobBuildings, birdsHeldBy, workedAt, occupancy, birdsFor, Heat, create, puffTexture, bird, paint };
})(typeof window !== 'undefined' ? window : globalThis);
