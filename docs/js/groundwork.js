/*
 * game1 ground work - a job on the land done where it happens (GOOD-TO-GREAT
 * 2.2). Gathering stone, cutting peat, angling, foraging and the rest each get
 * the thing they are done to, stood in the town's hex: a scatter of loose
 * stone, a fallen limb, a cut peat bank, a landing at the water, a bramble, a
 * patch of herbs, a dug mound. Walk up to it and its jobs open there, with
 * the hours and what each gives, and the button is the same Table move the
 * town's list makes ({ kind: 'job', id }).
 *
 * Which mark a job has is the recipe's own `mark` (data/recipes.json); how a
 * mark is drawn is components.json townLife.ground. A mark stands only where
 * the town's ground allows one of its jobs, so nothing is drawn that the land
 * does not really hold (Q2.1). `grove` is the town's wood, which flora already
 * draws tree by tree: its jobs open from a tree.
 *
 * Nothing here is a rule. Every figure is the engine's (Engine.jobs). The
 * logic half (marksOf, jobsAt, sheet, say) needs no DOM and no THREE, so
 * tools/check-world.mjs plays it; the drawing half takes THREE as an argument.
 */
(function (global) {
  'use strict';

  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const GK = (D) => D.raw.components.townLife.ground;

  /** Is this job's blocker only that the town's ground has not got what it needs? Then the land does not hold its thing. */
  function groundMissing(D, j) {
    const site = j.recipe.site || {};
    const need = site.terrain ? `needs ${site.terrain.map((t) => D.name('terrain', t)).join(' or ')}` : null;
    return j.blockers.some((b) => b === need || /water beside the town$/.test(b));
  }

  /** The jobs done at one mark, from the engine's list: only those whose ground the town has. */
  function jobsAt(D, E, tw, mark) {
    return E.jobs(tw).filter((j) => j.recipe.mark === mark && !(j.recipe.site || {}).building && !groundMissing(D, j));
  }

  /** Every mark that stands in this town's hex, in the order data/components.json lists them: [{ mark, name, jobs }]. */
  function marksOf(D, E, tw) {
    const all = E.jobs(tw);
    return Object.keys(GK(D).marks).map((mark) => {
      const jobs = all.filter((j) => j.recipe.mark === mark && !(j.recipe.site || {}).building && !groundMissing(D, j));
      return jobs.length ? { mark, name: GK(D).marks[mark].name || mark, jobs } : null;
    }).filter(Boolean);
  }

  /** The words on the prompt when you stand at a mark: its name and its first doable job, with hours and take. */
  function say(D, E, tw, mark) {
    const jobs = jobsAt(D, E, tw, mark), J = global.JobSheet;
    const name = (GK(D).marks[mark] || {}).name || mark;
    const j = jobs.find((x) => x.runnable) || jobs[0];
    return j ? `${name}: ${j.recipe.name}, ${J ? J.yieldOf(D, j) : `${j.hours}h`}` : name;
  }

  /**
   * The panel at a mark: what it is, then each job done here as the job sheet
   * prints a job (hours in, goods out, what stops it, data-job). o: { D, E, tw, mark }.
   */
  function sheet(o) {
    const { D, E, tw, mark } = o, J = global.JobSheet, spec = GK(D).marks[mark] || {};
    const jobs = jobsAt(D, E, tw, mark).sort((a, b) => b.runnable - a.runnable);
    return `<h2>${esc(spec.name || mark)}</h2>` + (spec.say ? `<p class="key">${esc(spec.say)}</p>` : '') +
      (jobs.length ? jobs.map((j) => J.jobRow(D, j, null)).join('') : '<p>No work is done here.</p>') +
      `<p class="key">The same jobs are on your town's list; doing one here is the same move.</p>`;
  }

  /** The grove's other jobs (clearing, hewing), for a tree's panel: everything marked grove but the felling the tree already offers. */
  function groveJobs(D, E, tw) { return jobsAt(D, E, tw, 'grove').filter((j) => j.recipe.wood !== 'fell'); }

  /** Where a mark stands, as an angle round the middle of the hex: the same place every day, clear of the road. */
  function angleOf(mark, roadAngle) {
    let h = 0; for (const ch of String(mark)) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
    return roadAngle + 0.9 + ((h % 1000) / 1000) * (Math.PI * 2 - 1.8);
  }

  /* ---- drawing */
  const rnd = (seed) => { let s = (seed >>> 0) || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); };
  const mats = new Map();
  function mat(THREE, hex) { if (!mats.has(hex)) mats.set(hex, new THREE.MeshLambertMaterial({ color: hex, flatShading: true })); return mats.get(hex); }
  const tone = (THREE, hex, k) => '#' + new THREE.Color(hex).multiplyScalar(k).getHexString();

  /**
   * One mark as a little group of solids standing on y = 0 round its own middle,
   * `spread` metres across. spec is components.json townLife.ground.marks[mark].
   */
  function draw(THREE, spec, spread, seed) {
    const g = new THREE.Group(), r = rnd(seed || 7), n = spec.parts || 4, [lo, hi] = spec.sizeM || [0.5, 1], size = () => lo + (hi - lo) * r();
    const at = (k) => { const a = k * 2.39996 + r() * 0.5, d = spread * 0.5 * Math.sqrt((k + 0.5) / n); return [Math.cos(a) * d, Math.sin(a) * d]; };
    const add = (m, x, y, z) => { m.position.set(x, y, z); g.add(m); return m; };
    for (let k = 0; k < n; k++) {
      const [x, z] = at(k), s = size(), c = tone(THREE, spec.colour, 0.85 + 0.3 * r());
      if (spec.shape === 'rocks') {
        const m = add(new THREE.Mesh(new THREE.DodecahedronGeometry(s / 2, 0), mat(THREE, c)), x, s * 0.25, z);
        m.scale.set(1, 0.6 + 0.3 * r(), 0.8 + 0.4 * r()); m.rotation.set(r() * 3, r() * 3, r() * 3);
      } else if (spec.shape === 'logs') {
        const m = add(new THREE.Mesh(new THREE.CylinderGeometry(s * 0.07, s * 0.09, s, 6), mat(THREE, c)), x, s * 0.08, z);
        m.rotation.set(Math.PI / 2, 0, r() * Math.PI); m.rotation.order = 'YXZ'; m.rotation.y = r() * Math.PI;
      } else if (spec.shape === 'bank') {
        /* a cut face of peat and the turves stacked to dry beside it */
        if (k === 0) { const b = add(new THREE.Mesh(new THREE.BoxGeometry(spread, 0.55, spread * 0.35), mat(THREE, spec.colour)), 0, 0.27, -spread * 0.3); b.rotation.y = 0.1; }
        else add(new THREE.Mesh(new THREE.BoxGeometry(s, s * 0.5, s * 0.6), mat(THREE, c)), (k - n / 2) * s * 0.9, s * 0.25 + (k % 2) * s * 0.5, spread * 0.15);
      } else if (spec.shape === 'landing') {
        /* a few planks out over the water on posts, and a rod leaning on the last post */
        if (k === 0) add(new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.08, spread), mat(THREE, spec.colour)), 0, 0.45, 0);
        add(new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 1.1, 5), mat(THREE, tone(THREE, spec.colour, 0.7))), (k % 2 ? 0.5 : -0.5), 0.1, -spread / 2 + (k * spread) / Math.max(1, n - 1));
        if (k === n - 1) { const rod = add(new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.03, s, 4), mat(THREE, tone(THREE, spec.colour, 1.2))), 0.4, 0.5 + s * 0.35, spread / 2 - 0.2); rod.rotation.x = -0.9; }
      } else if (spec.shape === 'bushes') {
        const m = add(new THREE.Mesh(new THREE.IcosahedronGeometry(s / 2, 0), mat(THREE, c)), x, s * 0.4, z);
        m.scale.y = 0.8;
        if (spec.fruit) for (let f = 0; f < 5; f++) { const a = r() * 6.28, b = r() * 1.2; add(new THREE.Mesh(new THREE.IcosahedronGeometry(0.05, 0), mat(THREE, spec.fruit)), x + Math.cos(a) * Math.cos(b) * s * 0.48, s * 0.4 + Math.sin(b) * s * 0.36, z + Math.sin(a) * Math.cos(b) * s * 0.48); }
      } else if (spec.shape === 'tufts') {
        add(new THREE.Mesh(new THREE.ConeGeometry(s * 0.35, s, 5), mat(THREE, c)), x, s / 2, z);
        if (spec.fruit && k % 2 === 0) add(new THREE.Mesh(new THREE.IcosahedronGeometry(0.06, 0), mat(THREE, spec.fruit)), x, s + 0.03, z);
      } else if (spec.shape === 'mound') {
        const m = add(new THREE.Mesh(new THREE.SphereGeometry(s / 2, 7, 4, 0, Math.PI * 2, 0, Math.PI / 2), mat(THREE, c)), x, 0, z);
        m.scale.y = 0.45;
        if (k === 0) { const sp = add(new THREE.Mesh(new THREE.BoxGeometry(0.06, 1.1, 0.04), mat(THREE, '#5A4632')), x + s * 0.4, 0.5, z); sp.rotation.z = 0.25; }
      }
    }
    return g;
  }

  global.GroundWork = { marksOf, jobsAt, groveJobs, say, sheet, angleOf, draw, groundMissing };
})(typeof window !== 'undefined' ? window : globalThis);
