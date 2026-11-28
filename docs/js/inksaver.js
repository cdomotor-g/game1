/*
 * The ink saver: print a page with less colour ink and the same detail.
 *
 * One module for every print page - the map, the cards, the tiles, the mini-maps
 * and the boards - so a "pale sea" means the same thing on all of them. The
 * numbers are not here: they are data/components.json inkSaver, which
 * tools/build-data.mjs writes to docs/data/inksaver.js as window.INK_SAVER.
 *
 * HOW IT KEEPS DETAIL. Every pixel and every drawn colour is read as ink
 * coverage per channel - 0 for white paper, 1 for solid - and that coverage is
 * raised to a power. A power is a curve, not a fade: a pale wash at 0.3 goes to
 * 0.03 under a power of 3 while a dark line at 0.9 only goes to 0.73. So the
 * big flat areas of colour, which are where the ink goes, go pale; coasts,
 * hatching, edges, lines and type stay. And because the curve only ever moves
 * every value the same way, nothing that was darker than its neighbour comes
 * out lighter than it: the relief still reads as relief.
 *
 * WHICH COLOURS. A pixel belongs to colour families by its hue - blues, greens,
 * warm - with a soft edge between them, and anything with too little colour to
 * have a hue belongs to the neutral family, but only at its light end: black and
 * dark grey are text and line work and are never touched. Each family has its
 * own power, so the sea can go pale while the land stays as it was.
 *
 * WHERE. apply(root) walks a piece of the page: drawn colours on SVG elements,
 * their style attributes and <style> blocks, inline <svg> inside HTML, <img> and
 * SVG <image> (a picture is redrawn through a canvas; an SVG file is fetched and
 * its colours rewritten), and <object> cards (it reaches into the card's own
 * document once it has loaded). With { backgrounds: true } it also lightens the
 * page's own background colours, for a sheet that prints a parchment ground.
 * Every original is kept, so going back to full colour puts every one back.
 */
(function (global) {
  'use strict';

  var CFG = global.INK_SAVER || null;
  var KEY = 'game1-inksaver';
  var STEPS = 64;   /* how finely the power is held for the per-pixel tables */

  /* -------------------------------------------------------------- settings */

  function families() { return CFG ? CFG.families : []; }
  function levels() { return CFG ? CFG.levels : []; }
  function levelPower(id) {
    var l = levels().filter(function (x) { return x.id === id; })[0];
    return l ? l.power : 1;
  }
  var MAX_POWER = 1;
  if (CFG) CFG.levels.forEach(function (l) { if (l.power > MAX_POWER) MAX_POWER = l.power; });

  function load() {
    var s = {};
    try { s = JSON.parse(global.localStorage.getItem(KEY) || '{}') || {}; } catch (e) { s = {}; }
    return clean(s);
  }
  function save(s) {
    try { global.localStorage.setItem(KEY, JSON.stringify(s)); } catch (e) { /* a private window: fine */ }
  }
  function clean(s) {
    var out = {};
    families().forEach(function (f) {
      var v = s && s[f.id];
      if (v && levelPower(v) !== 1) out[f.id] = v;
    });
    return out;
  }
  function keyOf(s) { return families().map(function (f) { return f.id + ':' + (s[f.id] || 'full'); }).join(','); }

  var settings = load();
  var settingsKey = keyOf(settings);
  function active() { return Object.keys(settings).length > 0; }

  /* ------------------------------------------------------- the colour curve */

  function smooth(a, b, x) {
    if (x <= a) return 0;
    if (x >= b) return 1;
    var t = (x - a) / (b - a);
    return t * t * (3 - 2 * t);
  }
  /* How far inside a hue range [from, to] (anticlockwise, wrapping) h is, 0..1 with soft edges. */
  function inHue(h, range, soft) {
    var from = range[0], to = range[1];
    var span = ((to - from) % 360 + 360) % 360;
    var d = ((h - from) % 360 + 360) % 360;   /* how far past `from` */
    if (d <= span) {
      var edge = Math.min(d, span - d);
      return Math.min(1, 0.5 + edge / (2 * soft));
    }
    var out = Math.min(d - span, 360 - d);   /* how far outside, either side */
    return Math.max(0, 0.5 - out / (2 * soft));
  }

  /* The power one colour is raised to under settings s. r, g, b are 0..255. */
  function powerFor(r, g, b, s) {
    var R = r / 255, G = g / 255, B = b / 255;
    var mx = Math.max(R, G, B), mn = Math.min(R, G, B), c = mx - mn;
    var wc = smooth(CFG.chroma[0], CFG.chroma[1], c);
    var h = 0;
    if (c > 0) {
      if (mx === R) h = 60 * (((G - B) / c) % 6);
      else if (mx === G) h = 60 * ((B - R) / c + 2);
      else h = 60 * ((R - G) / c + 4);
      if (h < 0) h += 360;
    }
    var extra = 0, sum = 0, parts = [];
    CFG.families.forEach(function (f) {
      if (f.neutral) return;
      var w = inHue(h, f.hue, CFG.hueSoftDeg);
      parts.push([w, levelPower(s[f.id])]);
      sum += w;
    });
    if (sum > 0) parts.forEach(function (p) { extra += wc * (p[0] / sum) * (p[1] - 1); });
    var L = (mx + mn) / 2;
    var wn = (1 - wc) * smooth(CFG.neutralLightness[0], CFG.neutralLightness[1], L);
    CFG.families.forEach(function (f) { if (f.neutral) extra += wn * (levelPower(s[f.id]) - 1); });
    return 1 + extra;
  }

  /* Two tables, built once per setting: the power step for every colour at 5 bits a
     channel (the power varies slowly, so that is plenty), and what every 0..255
     value becomes at every power step. A pixel is then four lookups. */
  var tables = null;
  function build() {
    if (tables && tables.key === settingsKey) return tables;
    var step = new Uint8Array(32768);
    for (var i = 0; i < 32768; i++) {
      var r = ((i >> 10) & 31) * 8 + 4, g = ((i >> 5) & 31) * 8 + 4, b = (i & 31) * 8 + 4;
      var p = powerFor(r, g, b, settings);
      step[i] = Math.round((p - 1) / Math.max(MAX_POWER - 1, 1e-9) * (STEPS - 1));
    }
    var value = new Uint8ClampedArray(STEPS * 256);
    for (var k = 0; k < STEPS; k++) {
      var pw = 1 + (k / (STEPS - 1)) * (MAX_POWER - 1);
      for (var v = 0; v < 256; v++) value[k * 256 + v] = Math.round(255 * (1 - Math.pow(1 - v / 255, pw)));
    }
    tables = { key: settingsKey, step: step, value: value };
    return tables;
  }

  function rgb(r, g, b) {
    var t = build();
    var k = t.step[((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3)] * 256;
    return [t.value[k + r], t.value[k + g], t.value[k + b]];
  }

  function parse(str) {
    var m, s = String(str || '').trim();
    if ((m = /^#([0-9a-f]{3})$/i.exec(s))) return [0, 1, 2].map(function (i) { return parseInt(m[1][i] + m[1][i], 16); });
    if ((m = /^#([0-9a-f]{6})/i.exec(s))) return [0, 2, 4].map(function (i) { return parseInt(m[1].slice(i, i + 2), 16); });
    if ((m = /^rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)/i.exec(s))) return [+m[1], +m[2], +m[3]].map(Math.round);
    if (/^(black)$/i.test(s)) return [0, 0, 0];
    return null;
  }

  var hex2 = function (n) { return (n < 16 ? '0' : '') + n.toString(16); };
  /* One colour as written in a drawing - #rgb, #rrggbb, #rrggbbaa, rgb(), rgba() -
     through the curve. Anything else (none, currentColor, url(#...)) comes back as it was. */
  function colour(str) {
    if (!active() || typeof str !== 'string') return str;
    var m, r, g, b, a = null, s = str.trim();
    if ((m = /^#([0-9a-f]{3})$/i.exec(s))) {
      r = parseInt(m[1][0] + m[1][0], 16); g = parseInt(m[1][1] + m[1][1], 16); b = parseInt(m[1][2] + m[1][2], 16);
    } else if ((m = /^#([0-9a-f]{6})([0-9a-f]{2})?$/i.exec(s))) {
      r = parseInt(m[1].slice(0, 2), 16); g = parseInt(m[1].slice(2, 4), 16); b = parseInt(m[1].slice(4, 6), 16);
      if (m[2]) a = m[2];
    } else if ((m = /^rgba?\(\s*([\d.]+)[\s,]+([\d.]+)[\s,]+([\d.]+)\s*(?:[,/]\s*([\d.]+%?))?\s*\)$/i.exec(s))) {
      r = Math.round(+m[1]); g = Math.round(+m[2]); b = Math.round(+m[3]);
      var o = rgb(r, g, b);
      return m[4] != null ? 'rgba(' + o[0] + ', ' + o[1] + ', ' + o[2] + ', ' + m[4] + ')' : 'rgb(' + o[0] + ', ' + o[1] + ', ' + o[2] + ')';
    } else return str;
    var out = rgb(r, g, b);
    return '#' + hex2(out[0]) + hex2(out[1]) + hex2(out[2]) + (a || '');
  }

  /* Every colour in a piece of SVG or CSS text, found by the property it is the
     value of - never a bare #abc, which might be an id. Areas only: a stroke is a
     line, and a line is the detail this exists to keep. */
  var IN_TEXT = /((?:fill|stop-color|flood-color|background-color|background)\s*(?:=\s*["']\s*|:\s*))(#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b|rgba?\([^)]*\))/g;
  function text(t) {
    if (!active()) return t;
    return t.replace(IN_TEXT, function (all, lead, c) { return lead + colour(c); });
  }

  /* -------------------------------------------------------------- pictures */

  var cache = {};          /* url -> promise of { url, before, after } for the current setting */
  var made = [];           /* blob URLs made under the current setting, to hand back */
  var tally = {};          /* url -> { before, after, px }, for the estimate */
  var running = 0, waiting = [];
  function slot(fn) {
    return new Promise(function (resolve, reject) {
      var go = function () {
        running++;
        fn().then(resolve, reject).then(function () {
          running--;
          var next = waiting.shift();
          if (next) next();
        });
      };
      /* Two at a time: a phone has room for two plates' worth of pixels in flight, not nine. */
      if (running < 2) go(); else waiting.push(go);
    });
  }

  function isSvg(url) { return /\.svg(?:[?#]|$)/i.test(url) || /^data:image\/svg/i.test(url); }

  function raster(url) {
    return slot(function () {
      return new Promise(function (resolve, reject) {
        var img = new Image();
        img.decoding = 'async';
        img.onload = function () { resolve(img); };
        img.onerror = function () { reject(new Error('could not read ' + url)); };
        img.src = url;
      }).then(function (img) {
        var w = img.naturalWidth, h = img.naturalHeight;
        /* iOS refuses a canvas over about sixteen million pixels. */
        var scale = Math.min(1, Math.sqrt(16e6 / (w * h)));
        w = Math.max(1, Math.floor(w * scale)); h = Math.max(1, Math.floor(h * scale));
        var cv = document.createElement('canvas');
        cv.width = w; cv.height = h;
        var ctx = cv.getContext('2d');
        ctx.drawImage(img, 0, 0, w, h);
        var data = ctx.getImageData(0, 0, w, h);   /* throws if the picture came from another origin or off disk */
        var d = data.data, t = build(), step = t.step, value = t.value;
        var before = 0, after = 0, alpha = false;
        for (var i = 0; i < d.length; i += 4) {
          var r = d[i], g = d[i + 1], b = d[i + 2];
          var k = step[((r >> 3) << 10) | ((g >> 3) << 5) | (b >> 3)] * 256;
          var R = value[k + r], G = value[k + g], B = value[k + b];
          d[i] = R; d[i + 1] = G; d[i + 2] = B;
          before += 765 - r - g - b; after += 765 - R - G - B;
          if (d[i + 3] !== 255) alpha = true;
        }
        ctx.putImageData(data, 0, 0);
        return new Promise(function (resolve) {
          cv.toBlob(function (blob) {
            cv.width = cv.height = 0;
            resolve({ url: URL.createObjectURL(blob), before: before, after: after });
          }, alpha ? 'image/png' : 'image/jpeg', 0.92);
        });
      });
    });
  }

  /* An SVG shown as a picture is read as a drawing, not as pixels: it is parsed and
     walked exactly as an SVG in the page is, so its lines are told from its areas. */
  function svgFile(url) {
    return fetch(url).then(function (r) {
      if (!r.ok) throw new Error('could not read ' + url);
      return r.text();
    }).then(function (t) {
      var doc = new DOMParser().parseFromString(t, 'image/svg+xml');
      if (doc.getElementsByTagName('parsererror').length) throw new Error('could not read ' + url);
      walk(doc.documentElement, { drawingOnly: true });
      var blob = new Blob([new XMLSerializer().serializeToString(doc)], { type: 'image/svg+xml' });
      return { url: URL.createObjectURL(blob), before: 0, after: 0 };
    });
  }

  function picture(url) {
    if (!cache[url]) {
      cache[url] = (isSvg(url) ? svgFile(url) : raster(url)).then(function (res) {
        made.push(res.url);
        if (res.before) tally[url] = res;
        return res;
      }, function (err) {
        problems++;
        throw err;
      });
    }
    return cache[url];
  }

  /* ---------------------------------------------------------- the page walk */

  var orig = new WeakMap();   /* element -> { attr: original value } */
  function keep(el, name, value) {
    var o = orig.get(el);
    if (!o) { o = {}; orig.set(el, o); }
    if (!(name in o)) o[name] = value;
    return o[name];
  }
  /* The colours that paint AREAS. A stroke is a line and type is type - the detail
     the whole thing is for - so neither is ever lightened; in a drawing, unlike a
     picture, the two can be told apart exactly. */
  var ATTRS = ['fill', 'stop-color', 'flood-color'];
  var TEXT = /^(text|tspan|textPath)$/;
  var XLINK = 'http://www.w3.org/1999/xlink';
  var pending = [];
  var problems = 0;

  function track(p) {
    var q = p.catch(function () {});
    pending.push(q);
    q.then(function () { var i = pending.indexOf(q); if (i !== -1) pending.splice(i, 1); report(); });
    return q;
  }

  function swapSrc(el, attr, ns) {
    var now = ns ? (el.getAttributeNS(ns, 'href') || el.getAttribute('href')) : el.getAttribute(attr);
    var o = orig.get(el);
    var first = o && ('@' + attr) in o ? o['@' + attr] : now;
    if (!first || /^blob:/.test(first)) return;
    keep(el, '@' + attr, first);
    var set = function (v) {
      if (ns && !el.hasAttribute('href')) el.setAttributeNS(ns, 'xlink:href', v); else el.setAttribute(attr, v);
    };
    if (!active()) { if (now !== first) set(first); return; }
    var abs;
    try { abs = new URL(first, el.ownerDocument.baseURI).href; } catch (e) { return; }
    var key = settingsKey;
    track(picture(abs).then(function (res) { if (key === settingsKey) set(res.url); }));
  }

  function walkOne(el, opts) {
    var tag = el.localName;
    if (tag === 'script') return;
    if (tag === 'style') {
      var css = keep(el, '#text', el.textContent);
      var next = active() ? text(css) : css;
      if (el.textContent !== next) el.textContent = next;
      return;
    }
    ATTRS.forEach(function (a) {
      if (!el.hasAttribute(a)) return;
      if (a === 'fill' && TEXT.test(tag)) return;
      var v = keep(el, a, el.getAttribute(a));
      el.setAttribute(a, colour(v));
    });
    /* A see-through fill is a wash too: what it lays down is its colour at its
       opacity, so it goes through the same curve as that blend over white. */
    ['fill'].forEach(function (a) {
      var oa = a + '-opacity';
      if (!el.hasAttribute(oa) || !el.hasAttribute(a) || TEXT.test(tag)) return;
      var op = parseFloat(keep(el, oa, el.getAttribute(oa)));
      var c = parse(orig.get(el)[a]);
      if (!c || !(op > 0 && op < 1)) return;
      if (!active()) { el.setAttribute(oa, String(op)); return; }
      var cov = Math.max(255 - c[0], 255 - c[1], 255 - c[2]) / 255;
      if (cov <= 0) return;   /* white over a picture lightens it; it spends no ink */
      var mix = c.map(function (v) { return Math.round(255 - op * (255 - v)); });
      var out = rgb(mix[0], mix[1], mix[2]);
      var before = op * cov;
      var after = Math.max(255 - out[0], 255 - out[1], 255 - out[2]) / 255;
      el.setAttribute(oa, (op * Math.min(1, after / before)).toFixed(3));
    });
    if (el.hasAttribute('style') && !TEXT.test(tag)) {
      var st = keep(el, 'style', el.getAttribute('style'));
      var ns = active() ? text(st) : st;
      if (ns !== el.getAttribute('style')) el.setAttribute('style', ns);
    }
    if (opts.drawingOnly) return;
    if (tag === 'img') swapSrc(el, 'src');
    else if (tag === 'image') swapSrc(el, 'href', XLINK);
    else if (tag === 'object') intoObject(el, opts);
    if (opts.backgrounds && el.namespaceURI === 'http://www.w3.org/1999/xhtml' && el.style) {
      var bg = keep(el, 'bg', el.style.backgroundColor);
      el.style.backgroundColor = '';
      if (active()) {
        var c = getComputedStyle(el).backgroundColor;
        if (c && c !== 'transparent' && !/rgba\([^)]*,\s*0\)$/.test(c)) el.style.backgroundColor = colour(c);
        else el.style.backgroundColor = bg;
      } else el.style.backgroundColor = bg;
    }
  }

  function walk(root, opts) {
    if (!root) return;
    walkOne(root, opts);
    var all = root.querySelectorAll ? root.querySelectorAll('*') : [];
    for (var i = 0; i < all.length; i++) walkOne(all[i], opts);
  }

  /* A card in an <object> is its own document: wait for it, then walk that. */
  function intoObject(obj, opts) {
    var doc = null;
    try { doc = obj.contentDocument; } catch (e) { doc = null; }
    var ready = doc && doc.documentElement && doc.readyState === 'complete' && doc.URL !== 'about:blank';
    if (ready) { walk(doc.documentElement, opts); return; }
    if (obj.__inkWaiting) return;
    obj.__inkWaiting = true;
    track(new Promise(function (resolve) {
      var done = function () {
        obj.removeEventListener('load', done);
        obj.__inkWaiting = false;
        var d = null;
        try { d = obj.contentDocument; } catch (e) { d = null; }
        if (d && d.documentElement) walk(d.documentElement, opts);
        else if (active()) problems++;
        resolve();
      };
      obj.addEventListener('load', done);
      setTimeout(done, 30000);
    }));
  }

  var roots = [];
  function apply(root, opts) {
    opts = opts || {};
    if (!CFG || !root) return Promise.resolve();
    var known = roots.filter(function (r) { return r.root === root; })[0];
    if (!known) roots.push({ root: root, opts: opts });
    walk(root, opts);
    report();
    return ready();
  }

  function ready() {
    if (!pending.length) return Promise.resolve();
    return Promise.all(pending.slice()).then(function () { return pending.length ? ready() : undefined; });
  }

  /* Print once every picture on the page has been redrawn - a print that starts
     before then prints whichever plates happened to be finished. */
  function print() {
    say(active() && pending.length ? 'Lightening the colours before printing…' : '');
    ready().then(function () { say(''); report(); global.print(); });
  }

  function change(next) {
    settings = clean(next);
    settingsKey = keyOf(settings);
    save(settings);
    var old = made;
    made = []; cache = {}; tally = {}; problems = 0;
    roots.forEach(function (r) { walk(r.root, r.opts); });
    /* The pictures that were on the page under the last setting go once the new ones are in. */
    ready().then(function () { old.forEach(function (u) { try { URL.revokeObjectURL(u); } catch (e) { /* gone */ } }); });
    report();
  }

  /* ----------------------------------------------------------- the controls */

  var statusEl = null;
  var syncers = [];
  function say(msg) { if (statusEl && msg) statusEl.textContent = msg; }
  function report() {
    if (!statusEl) return;
    if (!active()) { statusEl.textContent = ''; return; }
    if (pending.length) { statusEl.textContent = 'Lightening the colours…'; return; }
    var b = 0, a = 0;
    Object.keys(tally).forEach(function (k) { b += tally[k].before; a += tally[k].after; });
    var msg = b > 0 ? 'Pictures use about ' + Math.round(100 * (1 - a / b)) + '% less ink.' : 'Colours lightened.';
    if (problems) msg += ' ' + problems + ' picture' + (problems === 1 ? '' : 's') + ' could not be lightened' +
      (location.protocol === 'file:' ? ' — open this page from the website, not from disk.' : '.');
    statusEl.textContent = msg;
  }

  function presetFor(s) {
    var k = keyOf(s);
    var hit = (CFG.presets || []).filter(function (p) { return keyOf(clean(p.set)) === k; })[0];
    return hit ? hit.id : 'custom';
  }

  var STYLE = '.ink-ctl{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center}' +
    '.ink-ctl select{font:inherit;font-size:.8rem;padding:4px 9px;border-radius:7px;border:1px solid var(--line-strong,#999);background:var(--bg,#fff);color:var(--ink,#111)}' +
    '.ink-ctl .ink-more{font:inherit;font-size:.75rem;background:none;border:none;color:var(--accent,#a60);cursor:pointer;padding:0;text-decoration:underline}' +
    '.ink-ctl .ink-fams{display:flex;flex-wrap:wrap;gap:6px 12px;flex-basis:100%}' +
    '.ink-ctl .ink-fams[hidden]{display:none}' +
    '.ink-ctl label{font-size:.78rem;color:var(--ink-soft,#555);display:flex;gap:5px;align-items:center}' +
    '.ink-ctl .ink-said{font-size:.75rem;color:var(--ink-faint,#777)}' +
    '@media print{.ink-ctl{display:none!important}}';

  /* The control: one menu of ready-made choices, and a fold with one menu per
     colour family for anybody who wants the sea pale and the land untouched. */
  function controls(host, onChange) {
    if (!CFG || !host) return;
    if (!document.getElementById('ink-style')) {
      var st = document.createElement('style');
      st.id = 'ink-style'; st.textContent = STYLE;
      document.head.appendChild(st);
    }
    var box = document.createElement('span');
    box.className = 'ink-ctl';

    var lab = document.createElement('label');
    lab.title = 'Print with less colour ink. Big areas of colour go pale; lines, edges and words stay dark.';
    lab.appendChild(document.createTextNode('ink '));
    var pick = document.createElement('select');
    (CFG.presets || []).forEach(function (p) {
      var o = document.createElement('option'); o.value = p.id; o.textContent = p.label; pick.appendChild(o);
    });
    var oc = document.createElement('option'); oc.value = 'custom'; oc.textContent = 'Your own mix'; pick.appendChild(oc);
    lab.appendChild(pick);
    box.appendChild(lab);

    var more = document.createElement('button');
    more.type = 'button'; more.className = 'ink-more'; more.textContent = 'choose colours';
    box.appendChild(more);

    statusEl = document.createElement('span');
    statusEl.className = 'ink-said';
    statusEl.setAttribute('role', 'status');
    box.appendChild(statusEl);

    var fams = document.createElement('span');
    fams.className = 'ink-fams'; fams.hidden = true;
    var selects = {};
    CFG.families.forEach(function (f) {
      var l = document.createElement('label');
      l.title = f.hint;
      l.appendChild(document.createTextNode(f.label + ' '));
      var s = document.createElement('select');
      CFG.levels.forEach(function (v) {
        var o = document.createElement('option'); o.value = v.id; o.textContent = v.label; s.appendChild(o);
      });
      s.addEventListener('change', function () {
        var n = {}; for (var k in settings) n[k] = settings[k];
        n[f.id] = s.value;
        change(n); sync(); if (onChange) onChange(settings);
      });
      selects[f.id] = s;
      l.appendChild(s);
      fams.appendChild(l);
    });
    box.appendChild(fams);

    function sync() {
      pick.value = presetFor(settings);
      CFG.families.forEach(function (f) { selects[f.id].value = settings[f.id] || CFG.levels[0].id; });
    }
    pick.addEventListener('change', function () {
      if (pick.value === 'custom') { fams.hidden = false; return; }
      var p = CFG.presets.filter(function (x) { return x.id === pick.value; })[0];
      change(p ? p.set : {}); sync(); if (onChange) onChange(settings);
    });
    more.addEventListener('click', function () { fams.hidden = !fams.hidden; });
    sync();
    syncers.push(sync);
    if (pick.value === 'custom') fams.hidden = false;
    host.appendChild(box);
    report();
  }

  global.InkSaver = {
    apply: apply, ready: ready, print: print, controls: controls,
    colour: colour, text: text, active: active,
    settings: function () { return settings; },
    set: function (s) { change(s); syncers.forEach(function (f) { f(); }); }
  };
})(typeof window !== 'undefined' ? window : globalThis);
