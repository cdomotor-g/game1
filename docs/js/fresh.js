/*
 * Fresh: a page that picks up each new push, on a phone too.
 *
 * GitHub Pages serves docs/ straight off the branch and tells browsers to keep
 * each file for ten minutes. A phone keeps it longer than that, and a page
 * pinned to an iPhone's home screen is often not reloaded at all: opening it
 * wakes the copy that was left in memory. So a push could take hours to show.
 *
 * What this does, with nothing to bump by hand:
 *  - On opening, it asks the server, with no cache in the way, for the page's
 *    fingerprint: the ETag (or Last-Modified) of the page and of every script
 *    and stylesheet it names, run together (small HEAD requests, no bodies).
 *    Any file that changes changes it. (A server that sends neither header:
 *    a hash of the page itself.)
 *  - If the fingerprint is one this browser has not loaded before, it asks the
 *    server again for every script, stylesheet and data file the page uses
 *    (a cheap "has this changed?" for each; only changed files come down in
 *    full), then reloads the page once, so it starts on the new files.
 *  - When the page comes back to the front (the home-screen case), it asks
 *    again, at most once a minute, and reloads if a newer push is out.
 *
 * It never loops: the fingerprint is written down BEFORE the reload, so the
 * reloaded page finds it already known. Saved games live in localStorage and a
 * reload does not touch it; every move is saved the moment it is made.
 * Off disk (file://) it does nothing.
 */
(function (global) {
  'use strict';
  var loc = global.location;
  if (!loc || !/^https?:$/.test(loc.protocol) || typeof global.fetch !== 'function') return;

  var KEY = 'game1.build';       // the fingerprint this browser last loaded fresh
  var AGAIN_AFTER = 60000;       // ask again on coming back, at most this often
  var WAIT_MAX = 8000;           // never hold a reload longer than this for the refetch
  var page = loc.href.split('#')[0];
  var loaded = null, lastAsked = 0, going = false;

  function kept() { try { return global.localStorage.getItem(KEY); } catch (e) { return null; } }
  function keep(fp) { try { global.localStorage.setItem(KEY, fp); return global.localStorage.getItem(KEY) === fp; } catch (e) { return false; } }

  function hash(s) { var h = 5381; for (var i = 0; i < s.length; i++) h = ((h * 33) ^ s.charCodeAt(i)) >>> 0; return 'h' + h.toString(36) + '-' + s.length; }

  /* what the page is made of, from the server: the ETag (or Last-Modified) of the page and of every
     script and stylesheet it names, run together. Any of them changing changes it. null when offline. */
  function head(u) {
    return fetch(u, { method: 'HEAD', cache: 'no-store' }).then(function (r) {
      return r.ok ? (r.headers.get('etag') || r.headers.get('last-modified') || '') : null;
    }).catch(function () { return null; });
  }
  function fingerprint() {
    return whenParsed().then(function () {
      var list = ownFiles(true);
      return Promise.all(list.map(head)).then(function (tags) {
        if (tags[0] === null) return null;                     // the page itself did not answer: offline
        if (tags.every(function (t) { return !t; })) {         // a server that sends neither header
          return fetch(page, { cache: 'no-store' }).then(function (g) { return g.ok ? g.text().then(hash) : null; }).catch(function () { return null; });
        }
        return hash(list.map(function (u, i) { return u + ' ' + (tags[i] || ''); }).join('\n'));
      });
    });
  }

  /* every file of ours this page has loaded that a push can change (not pictures, sounds or models);
     named: only the page and the scripts and stylesheets it names, the same list every time */
  function ownFiles(named) {
    var urls = {}, add = function (u) {
      try {
        var a = new URL(u, page);
        if (a.origin !== loc.origin) return;
        if (!/(\.(js|css|json|html?)|\/)$/i.test(a.pathname)) return;
        urls[a.href.split('#')[0]] = true;
      } catch (e) { /* not an address */ }
    };
    add(page);
    var d = global.document;
    Array.prototype.forEach.call(d.scripts, function (s) { if (s.src) add(s.src); });
    Array.prototype.forEach.call(d.querySelectorAll('link[rel="stylesheet"]'), function (l) { add(l.href); });
    if (!named && global.performance && performance.getEntriesByType) performance.getEntriesByType('resource').forEach(function (e) { add(e.name); });
    return Object.keys(urls);
  }

  function whenParsed() {
    var d = global.document;
    return d.readyState === 'loading' ? new Promise(function (ok) { d.addEventListener('DOMContentLoaded', ok, { once: true }); }) : Promise.resolve();
  }

  /* ask again for each file (the cache keeps what is unchanged and swaps what is not), then reload once */
  function renew(fp) {
    if (going || !keep(fp)) return;   // cannot write it down: never reload, or it could loop
    going = true;
    whenParsed().then(function () {
      var all = Promise.all(ownFiles().map(function (u) { return fetch(u, { cache: 'no-cache' }).catch(function () {}); }));
      return Promise.race([all, new Promise(function (ok) { setTimeout(ok, WAIT_MAX); })]);
    }).then(function () { loc.reload(); });
  }

  function check() {
    if (going) return;
    lastAsked = Date.now();
    fingerprint().then(function (fp) {
      if (!fp) return;                                  // offline, or the server says nothing: carry on
      if (loaded === null) {                            // just opened
        if (kept() === fp) loaded = fp; else renew(fp);
      } else if (fp !== loaded) {                       // a push went out while this page was open
        renew(fp);
      }
    });
  }

  function back() {
    if (global.document.visibilityState === 'hidden') return;
    if (Date.now() - lastAsked < AGAIN_AFTER) return;
    check();
  }

  check();
  global.document.addEventListener('visibilitychange', back);
  global.addEventListener('pageshow', function (e) { if (e.persisted) back(); });
  global.addEventListener('focus', back);

  global.Fresh = { check: check, files: ownFiles };
})(typeof window !== 'undefined' ? window : globalThis);
