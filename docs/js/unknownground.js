/*
 * game1 unknown ground - the road out of a place, as one seat knows it
 * (ADVENTURE.md step 4, GOOD-TO-GREAT 3.3).
 *
 * THE RULES EXIST ONCE. Nothing here decides anything: where a hero has set
 * foot is docs/js/hero.js `Heroes.trodden`, and what a roll left on the road is
 * `Heroes.finds` - the lairs in `t.lairs` (the same list the event cards and the
 * trader read) and the traces and cave mouths in `t.finds`. This file reads
 * those two and says, for one seat, which hexes of the road it knows and what
 * stands on them; `stand()` turns that into things on the 3D stage.
 *
 * Each seat sees only the ground its own hero has walked (the designer's
 * choice, ADVENTURE.md step 4). A hex nobody of yours has walked is blank
 * parchment with the hex grid showing and the road dotted across it, and
 * whatever stands on it - a lair another hero left, a cave mouth - is not drawn
 * until you get there. The rules do not hide anything (Law 11.1.3 puts a lair
 * or a tile on the hex for the whole table to see): the difference is written
 * up in docs/review/06-playtest.md, R-128.
 *
 * How it looks - sizes, the lift off the ground, where on a hex a find stands -
 * is data/components.json world.unknown. Nothing here types a size.
 */
(function (global) {
  'use strict';

  const D = global.GameData;
  const H = () => global.Heroes;
  const routeById = (id) => D.raw.places.routes.find((r) => r.id === id) || null;

  /**
   * The road leaving `place`, as seat `seat` knows it: one entry a hex, nearest
   * first. `step` counts out from the place (0 is the hex beside it); `hex` is
   * the route's own index, the one the rules and the log use.
   *   { step, hex, code, known, here, lair, finds: [...] }
   * `here` is true where this seat's hero stands. A hex not `known` carries no
   * lair and no finds: the seat has not seen them.
   */
  function road(t, seat, routeId, place) {
    const rt = routeById(routeId);
    if (!rt || !rt.between.includes(place)) return [];
    const n = rt.ground.length, out = rt.between[0] === place;
    const trod = new Set(H() ? H().trodden(t, seat, rt.id) : []);
    const f = H() ? H().finds(t) : { finds: [], lairs: [] };
    const h = (t.seats[seat] || {}).hero;
    const standsOn = h && h.road && h.road.route === rt.id ? h.road.hex : null;
    const list = [];
    for (let step = 0; step < n; step++) {
      const hex = out ? step : n - 1 - step, known = trod.has(hex);
      list.push({
        step, hex, code: rt.ground[hex], known,
        here: standsOn === hex,
        lair: known ? f.lairs.find((l) => l.route === rt.id && l.hex === hex && !(l.shut && l.battle !== seat)) || null : null,
        /* the holder of a card that puts a cave on the map (P-122) knows where it is before walking there */
        finds: f.finds.filter((x) => x.route === rt.id && x.hex === hex && (known || (x.quest && x.holder === seat))),
      });
    }
    return list;
  }

  /** What a seat has found on a road, counted: for a line of words beside the picture. */
  function tally(list) {
    const known = list.filter((x) => x.known).length;
    return {
      known, hidden: list.length - known,
      lairs: list.filter((x) => x.lair).length,
      traces: list.reduce((a, x) => a + x.finds.filter((f) => f.kind === 'trace').length, 0),
      caves: list.reduce((a, x) => a + x.finds.filter((f) => f.kind === 'cave').length, 0),
    };
  }

  /** What makes a noise on the road (data/sound.json finds): a lair you know of, where it stands. */
  function heard(list, centreOf, spec) {
    const out = [];
    for (const x of list) {
      const c = centreOf(x.step);
      if (x.lair) out.push({ kind: 'lair', x: c.x + spec.lair.across, z: c.z });
      for (const f of x.finds) out.push({ kind: f.spent ? `${f.kind}-spent` : f.kind, x: c.x + spec[f.kind].across, z: c.z });
    }
    return out;
  }

  /* ------------------------------------------------------------ drawing */

  /** A hexagon laid over the ground, a point to the east, finely cut so it follows the hills. */
  function hexSheet(THREE, radius, c, heightAt, lift, cuts) {
    const pos = [];
    const corner = (k) => ({ x: c.x + Math.cos((k * Math.PI) / 3) * radius, z: c.z + Math.sin((k * Math.PI) / 3) * radius });
    const at = (p) => [p.x, heightAt(p.x, p.z) + lift, p.z];
    for (let k = 0; k < 6; k++) {
      const a = corner(k), b = corner(k + 1);
      const p = (i, j) => ({ x: c.x + ((a.x - c.x) * i + (b.x - c.x) * j) / cuts, z: c.z + ((a.z - c.z) * i + (b.z - c.z) * j) / cuts });
      for (let i = 0; i < cuts; i++) for (let j = 0; i + j < cuts; j++) {
        pos.push(...at(p(i, j)), ...at(p(i, j + 1)), ...at(p(i + 1, j)));
        if (i + j + 1 < cuts) pos.push(...at(p(i + 1, j)), ...at(p(i, j + 1)), ...at(p(i + 1, j + 1)));
      }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    /* the parchment's grain is laid in plan, so it does not stretch up a slope */
    const uv = new Float32Array((pos.length / 3) * 2);
    for (let i = 0; i < pos.length / 3; i++) { uv[i * 2] = (pos[i * 3] - c.x) / (radius * 2) + 0.5; uv[i * 2 + 1] = (pos[i * 3 + 2] - c.z) / (radius * 2) + 0.5; }
    g.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
    g.computeVertexNormals();
    return g;
  }

  /** Blank parchment: tallow, a little uneven, with soot specks - the page was used. No ring, ever. */
  let parchmentTex = null;
  function parchment(THREE, tallow, soot) {
    if (parchmentTex) return parchmentTex;
    const n = 256, cv = document.createElement('canvas');
    cv.width = cv.height = n;
    const g = cv.getContext('2d');
    g.fillStyle = tallow; g.fillRect(0, 0, n, n);
    let s = 7;
    const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    /* a soft unevenness in the wash */
    for (let k = 0; k < 900; k++) { g.fillStyle = `rgba(120,100,70,${0.025 * rnd()})`; g.fillRect(rnd() * n, rnd() * n, 6 + rnd() * 22, 3 + rnd() * 10); }
    /* soot specks */
    g.fillStyle = soot;
    for (let k = 0; k < 160; k++) { g.globalAlpha = 0.12 + rnd() * 0.25; g.fillRect(rnd() * n, rnd() * n, rnd() < 0.85 ? 1 : 2, 1); }
    g.globalAlpha = 1;
    parchmentTex = new THREE.CanvasTexture(cv);
    parchmentTex.encoding = THREE.sRGBEncoding;
    return parchmentTex;
  }

  /**
   * On ground that looks like ground a sheet has no cut edge: it frays into the land round it (components.json
   * world.unknown.fray), except where the next hex of the road is blank too. How far in from an edge that frays each
   * corner of the sheet lies is worked out here; the shader tears the rim with the ground's own slow noise.
   */
  function rim(THREE, g, radius, c, joined) {
    const p = g.attributes.position, d = new Float32Array(p.count), across = (radius * Math.sqrt(3)) / 2;
    for (let i = 0; i < p.count; i++) {
      let near = 1e3;
      for (let k = 0; k < 6; k++) {
        const a = ((k + 0.5) * Math.PI) / 3, nz = Math.sin(a);
        if ((nz < -0.99 && joined.out) || (nz > 0.99 && joined.back)) continue;
        near = Math.min(near, across - (p.getX(i) - c.x) * Math.cos(a) - (p.getZ(i) - c.z) * nz);
      }
      d[i] = near;
    }
    g.setAttribute('aRim', new THREE.BufferAttribute(d, 1));
  }
  function frayed(THREE, m, noise, F) {
    m.transparent = true; m.alphaTest = 0.02;
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uTorn = { value: noise };
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute float aRim; varying vec3 vRim;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvRim = vec3(position.x, aRim, position.z);');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D uTorn; varying vec3 vRim;')
        .replace('#include <map_fragment>', `#include <map_fragment>
  { float t = texture2D(uTorn, vRim.xz / 61.0).g * 0.6 + texture2D(uTorn, vRim.zx / 17.0).b * 0.4;
    diffuseColor.a *= smoothstep(0.0, ${Number(F.softM).toFixed(2)}, vRim.y - smoothstep(0.25, 0.75, t) * ${Number(F.reachM).toFixed(2)}); }`);
    };
    m.customProgramCacheKey = () => `parchment|${F.softM}|${F.reachM}`;
    return m;
  }

  /** A hexagon's outline drawn over the ground (`dash` > 0 draws it as a dotted line). */
  function outline(THREE, pts, colour, opacity, dash) {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
    const line = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: colour, transparent: true, opacity }));
    if (dash) line.userData.dashed = true;
    return line;
  }
  function edgePoints(radius, c, heightAt, lift) {
    const pts = [];
    for (let k = 0; k < 6; k++) {
      const a0 = (k * Math.PI) / 3, a1 = ((k + 1) * Math.PI) / 3;
      for (let s = 0; s < 12; s++) {
        const f0 = s / 12, f1 = (s + 1) / 12;
        const p0 = { x: c.x + radius * (Math.cos(a0) * (1 - f0) + Math.cos(a1) * f0), z: c.z + radius * (Math.sin(a0) * (1 - f0) + Math.sin(a1) * f0) };
        const p1 = { x: c.x + radius * (Math.cos(a0) * (1 - f1) + Math.cos(a1) * f1), z: c.z + radius * (Math.sin(a0) * (1 - f1) + Math.sin(a1) * f1) };
        pts.push(p0.x, heightAt(p0.x, p0.z) + lift, p0.z, p1.x, heightAt(p1.x, p1.z) + lift, p1.z);
      }
    }
    return pts;
  }

  /** A cave mouth: a mound of the country's rock, and at its foot, facing the road, a dark doorway framed in stone. */
  function caveMouth(THREE, spec, rock, soot, spent) {
    const g = new THREE.Group(), stone = () => new THREE.MeshLambertMaterial({ color: rock, flatShading: true });
    /* the mound sits back, so its foot at the front is where the doorway stands (+z faces the road once the group is turned) */
    const back = spec.radius * 0.25, front = spec.radius - back;
    const m = new THREE.Mesh(new THREE.SphereGeometry(spec.radius, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2), stone());
    m.scale.y = spec.height / spec.radius;
    m.position.z = -back;
    m.castShadow = true; m.receiveShadow = true;
    g.add(m);
    const mouth = new THREE.Mesh(new THREE.CircleGeometry(spec.mouth, 18, 0, Math.PI), new THREE.MeshBasicMaterial({ color: soot, side: THREE.DoubleSide, fog: false }));
    mouth.position.set(0, 0, front + 0.05);
    g.add(mouth);
    const arch = new THREE.Mesh(new THREE.TorusGeometry(spec.mouth * 1.1, spec.mouth * 0.2, 5, 12, Math.PI), stone());
    arch.position.set(0, 0, front + 0.1);
    arch.castShadow = true;
    g.add(arch);
    if (spent) {
      /* stones rolled across it: a known camp now, and nothing in it */
      for (let k = 0; k < 5; k++) {
        const st = new THREE.Mesh(new THREE.DodecahedronGeometry(spec.mouth * 0.32), stone());
        st.position.set((k - 2) * spec.mouth * 0.38, spec.mouth * 0.25, front + 0.4);
        g.add(st);
      }
    }
    /* a scatter of fallen stone round the foot */
    let s = 3;
    const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    for (let k = 0; k < 7; k++) {
      const a = rnd() * Math.PI * 2, r = spec.radius * (1.05 + rnd() * 0.35);
      const st = new THREE.Mesh(new THREE.DodecahedronGeometry(0.25 + rnd() * 0.45), stone());
      st.position.set(Math.cos(a) * r, 0.15, Math.sin(a) * r - back);
      if (Math.abs(st.position.x) < spec.mouth * 1.6 && st.position.z > 0) continue;
      st.castShadow = true;
      g.add(st);
    }
    return g;
  }

  /** A trace: a surveyor's cairn of stones with a stake and a strip of cloth on it (Law 11.2.6 - a trace tile). */
  function cairn(THREE, spec, rock, cloth, soot) {
    const g = new THREE.Group();
    const sizes = [1, 0.8, 0.62, 0.45];
    let y = 0;
    sizes.forEach((f, k) => {
      const r = spec.stone * f;
      const st = new THREE.Mesh(new THREE.DodecahedronGeometry(r), new THREE.MeshLambertMaterial({ color: rock, flatShading: true }));
      st.position.set((k % 2 ? 0.08 : -0.06) * spec.stone, y + r * 0.8, 0);
      st.rotation.set(k, k * 2, 0);
      st.castShadow = true;
      g.add(st);
      y += r * 1.35;
    });
    const stake = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.06, spec.stake, 6), new THREE.MeshLambertMaterial({ color: soot }));
    stake.position.set(0, spec.stake / 2, -spec.stone * 0.3);
    g.add(stake);
    const flag = new THREE.Mesh(new THREE.PlaneGeometry(spec.stake * 0.32, spec.stake * 0.16), new THREE.MeshLambertMaterial({ color: cloth, side: THREE.DoubleSide }));
    flag.position.set(spec.stake * 0.16, spec.stake * 0.88, -spec.stone * 0.3);
    g.add(flag);
    return g;
  }

  /**
   * Stand the road on the stage. `o`:
   *   THREE, list (from road()), centreOf(step) -> {x, z}, radius (the stage's hex
   *   radius), heightAt(x, z), flat (true when the stage has no real ground, so a
   *   known hex has to be painted in its terrain's wash), spec (components.json
   *   world.unknown), colours { tallow, soot, rock(code), cloth, terrain(code) },
   *   monster(lair, at) -> { group, pick } (the page's cut-out of the monster's
   *   plate), tag(text, at) -> { group, pick } (a name board on a stake), torn (the ground's slow noise, when the land
   *   is drawn as ground and a blank sheet frays into it; null keeps its edge cut).
   * Returns { group, pick }.
   */
  function stand(o) {
    const { THREE, list, centreOf, radius, heightAt, spec, colours } = o;
    const group = new THREE.Group(), pick = [];
    group.name = 'unknown-ground';
    const cuts = spec.cuts;
    for (const x of list) {
      const c = centreOf(x.step);
      if (!x.known) {
        /* blank parchment, the grid showing, the road dotted across it */
        const blank = (step) => list.some((q) => q.step === step && !q.known);
        const cut = hexSheet(THREE, radius, c, heightAt, spec.lift, cuts), page = new THREE.MeshLambertMaterial({ map: parchment(THREE, colours.tallow, colours.soot) });
        if (o.torn && spec.fray) { rim(THREE, cut, radius, c, { out: blank(x.step + 1), back: blank(x.step - 1) }); frayed(THREE, page, o.torn, spec.fray); }
        const sheet = new THREE.Mesh(cut, page);
        sheet.receiveShadow = true;
        sheet.userData = { kind: 'unknown', step: x.step, hex: x.hex };
        group.add(sheet);
        group.add(outline(THREE, edgePoints(radius, c, heightAt, spec.lift + 0.15), colours.soot, spec.gridOpacity));
        const dots = [];
        for (let z = c.z + radius * 0.98; z > c.z - radius * 0.98; z -= spec.roadDash * 2) {
          const z1 = Math.max(c.z - radius * 0.98, z - spec.roadDash);
          dots.push(0, heightAt(0, z) + spec.lift + 0.15, z, 0, heightAt(0, z1) + spec.lift + 0.15, z1);
        }
        group.add(outline(THREE, dots, colours.soot, spec.roadOpacity, true));
        if (!x.finds.length) continue;
      } else
      /* known ground: the real ground shows through; on the flat stage it is painted in its terrain's wash */
      if (o.flat && x.step > 0) {
        const m = new THREE.Mesh(new THREE.CircleGeometry(radius * 0.98, 6), new THREE.MeshLambertMaterial({ color: colours.terrain(x.code) }));
        m.rotation.x = -Math.PI / 2;
        m.position.set(c.x, -0.02, c.z);
        group.add(m);
      }
      if (x.known) group.add(outline(THREE, edgePoints(radius, c, heightAt, 0.08), colours.soot, spec.knownGridOpacity));
      const face = { x: 0, z: c.z };
      if (x.lair && o.monster) {
        const at = { x: c.x + spec.lair.across, z: c.z };
        const m = o.monster(x.lair, { ...at, y: heightAt(at.x, at.z) }, face);
        group.add(m.group); pick.push(...m.pick);
      }
      for (const f of x.finds) {
        const s = spec[f.kind];
        if (!s) continue;
        const at = { x: c.x + s.across, z: c.z + (s.along || 0) };
        const y = heightAt(at.x, at.z);
        const thing = f.kind === 'cave' ? caveMouth(THREE, s, colours.rock(x.code), colours.soot, f.spent) : cairn(THREE, s, colours.rock(x.code), colours.cloth, colours.soot);
        thing.position.set(at.x, y, at.z);
        thing.lookAt(face.x, y, face.z);
        thing.userData = { kind: 'find', find: f.kind, step: x.step, hex: x.hex };
        group.add(thing);
        if (o.tag) {
          const words = f.kind === 'cave' ? (f.quest ? `The ${D.raw.monsters.monsters.find((m) => m.id === f.monster).name}'s cave` : f.spent ? 'A spent cave' : 'A cave mouth') : 'A trace';
          const t2 = o.tag(`${words} - hex ${x.hex + 1}`, { x: at.x, y: y + s.tagAt, z: at.z }, face);
          group.add(t2.group); pick.push(...t2.pick);
        }
      }
    }
    return { group, pick };
  }

  global.UnknownGround = { road, tally, heard, stand };
})(typeof window !== 'undefined' ? window : globalThis);
