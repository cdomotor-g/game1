#!/usr/bin/env node
/**
 * The 3D page's HUD (docs/js/hud.js), photographed in every look at a desk's,
 * a phone's and a phone-on-its-side's size, the way tools/frontdoor-proof.mjs
 * photographs the front door: playing with the goal up, the goal folded, a
 * sheet open, the tutorial's coach up, and a toast and a computer player's
 * word said over all of it.
 *
 * FAILS if any floating card sits on another card or on the bar, the pad or an
 * open sheet; if the hero badge is more than a portrait; if the goal's fold
 * button does not fold it; if pressing the badge does not open the hero's
 * sheet; if laying out the same cards again takes any of them out of the page
 * and puts it back (that restarts its animations - the flicker an iPhone
 * showed); if the stockpile folded is more than a small tab, or does not start
 * folded on a phone; if a card sits on the dice tray while it is up; or if the
 * page throws.
 *
 *   node tools/hud-proof.mjs                 # every look, every size, into docs/world/proofs/hud/ (git-ignored)
 *   node tools/hud-proof.mjs phone brass     # only what matches every word given (desk, phone, side; brass, table, pop)
 */
import { createServer } from 'node:http';
import { readFileSync, existsSync, mkdirSync, statSync } from 'node:fs';
import { join, dirname, extname, normalize } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = join(ROOT, 'docs');
const OUT = join(DOCS, 'world/proofs/hud');
const only = process.argv.slice(2);

let chromium;
try { ({ chromium } = createRequire(import.meta.url)('playwright')); } catch (e) {
  try { ({ chromium } = createRequire(join(process.execPath, '../../lib/node_modules/'))('playwright')); } catch (e2) { /* below */ }
}
if (!chromium) { console.log('hud-proof: Playwright is not installed here, so there is nothing to photograph with.'); process.exit(0); }

const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.glb': 'model/gltf-binary', '.mp3': 'audio/mpeg', '.webm': 'audio/webm' };
const server = createServer((req, res) => {
  const path = normalize(decodeURIComponent(new URL(req.url, 'http://x').pathname)).replace(/^(\.\.[/\\])+/, '');
  let file = join(DOCS, path);
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, 'index.html');
  if (!file.startsWith(DOCS) || !existsSync(file)) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { 'content-type': TYPES[extname(file)] || 'application/octet-stream' });
  res.end(readFileSync(file));
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const base = `http://127.0.0.1:${server.address().port}/world/index.html`;
mkdirSync(OUT, { recursive: true });

let failed = 0;
const check = (name, ok, extra = '') => { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${extra ? ` - ${extra}` : ''}`); if (!ok) failed++; };
const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
const SIZES = {
  desk: { viewport: { width: 1280, height: 800 } },
  phone: { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true },
  side: { viewport: { width: 844, height: 390 }, isMobile: true, hasTouch: true },
};
const LOOKS = ['brass', 'table', 'pop'];

/** Every card the HUD holds, and every piece of furniture, as the page stands now; and every pair that overlaps. */
const clashes = (page) => page.evaluate(() => {
  const vis = (n) => { const r = n.getBoundingClientRect(); const cs = getComputedStyle(n); return r.width > 2 && r.height > 2 && cs.display !== 'none' && cs.visibility !== 'hidden' && +cs.opacity > 0.05; };
  const cards = window.Hud.report().filter((c) => c.shown).map((c) => ({ name: c.id, r: c.rect }));
  const furniture = [];
  for (const n of document.querySelectorAll('#bar .hud-stats, #bar .hud-acts, #bar .act, #bar .glass, #pad, #use, .panel, .menu')) {
    if (n.closest('.hud-dock') || !vis(n)) continue;
    const b = n.getBoundingClientRect();
    furniture.push({ name: n.id ? `#${n.id}` : `.${n.className.split(' ')[0]}`, r: { x: b.left, y: b.top, w: b.width, h: b.height } });
  }
  const hit = (a, b) => Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x) > 2 && Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y) > 2;
  const out = [];
  for (let i = 0; i < cards.length; i++) {
    for (let j = i + 1; j < cards.length; j++) if (hit(cards[i].r, cards[j].r)) out.push(`${cards[i].name} on ${cards[j].name}`);
    for (const f of furniture) if (hit(cards[i].r, f.r)) out.push(`${cards[i].name} on ${f.name}`);
    const r = cards[i].r;
    if (r.x < -1 || r.y < -1 || r.x + r.w > innerWidth + 1 || r.y + r.h > innerHeight + 1) out.push(`${cards[i].name} off the screen`);
  }
  return { out, cards: cards.map((c) => c.name) };
});

async function start(page, look, coach) {
  /* the page's own check for a newer push (docs/js/fresh.js) would load it again halfway through a look: this server never has one */
  await page.route('**/fresh.js*', (r) => r.fulfill({ contentType: 'text/javascript', body: '' }));
  await page.goto(base);
  await page.evaluate(([look, coach]) => {
    localStorage.clear();
    localStorage.setItem('game1.world.look', JSON.stringify({ look, sound: false }));
    localStorage.setItem('game1.world.tutorial', JSON.stringify(coach ? { on: true, steps: true, tips: true, callouts: false, step: 0, seen: {} } : { on: true, steps: false, tips: true, callouts: false, step: 99, seen: {} }));
  }, [look, coach]);
  await page.goto(`${base}?seed=5&beside=1&far=1&heroes=1`);
  await page.waitForFunction(() => window.WorldPage && window.WorldPage.table() && window.World && window.World.current, null, { timeout: 60000 });
  await page.waitForTimeout(1500);
  /* the morning's dice are put away first: while the tray is up it is furniture, and the cards stand aside for it (checked on its own below) */
  await page.evaluate(() => { const w = window.World.current; if (w && w.skipDice) { w.skipDice(); w.skipDice(); } });
  /* a slow machine gets as far as the morning assembly opening by itself: put it away, the ring stands aside for a sheet */
  await page.evaluate(() => { if (window.WorldPage.hide) window.WorldPage.hide(); });
  for (let i = 0; i < 4; i++) { const b = await page.$('.jr-dim [data-jr=close]'); if (!b || !(await b.isVisible())) break; await b.click(); await page.waitForTimeout(250); }
}
/* a toast, said over whatever is up; the HUD lays it out within a frame */
const say = (page) => page.evaluate(() => { const t = document.getElementById('toast'); t.innerHTML = '<span class="t-ic"></span><span>Goal done: a test of where a toast stands.</span>'; t.className = 'toast'; t.style.display = 'flex'; });
const unsay = async (page) => { await page.evaluate(() => { document.getElementById('toast').style.display = 'none'; const b = document.querySelector('.bc-say'); if (b) b.classList.remove('on'); }); await page.waitForTimeout(500); };

for (const [size, opts] of Object.entries(SIZES)) for (const look of LOOKS) {
  const tag = `${size}-${look}`;
  if (only.length && !only.every((w) => tag.includes(w))) continue;
  const page = await browser.newPage(opts);
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  const shot = (name) => page.screenshot({ path: join(OUT, `${tag}-${name}.png`) });
  /* the HUD settles within a few frames of a sheet sliding in; an overlap that is still there after two seconds is a real one */
  const clear = async (what) => {
    let c = null;
    for (let i = 0; i < 5; i++) { await page.waitForTimeout(i ? 400 : 700); c = await clashes(page); if (!c.out.length) break; }
    check(`${tag}: ${what}: no card on another or on the furniture`, !c.out.length, c.out.join('; ') || c.cards.join(', '));
  };

  /* ---- playing, the goal up */
  await start(page, look, false);
  await say(page);
  await clear('playing');
  await shot('1-playing');
  const badge = await page.evaluate(() => { const c = document.getElementById('herocard'), r = c.getBoundingClientRect(); return { w: r.width, h: r.height, words: c.innerText.trim(), title: c.title }; });
  check(`${tag}: the hero badge is on screen, a portrait in a box, no words`, badge.w > 20 && badge.w <= 80 && badge.h <= 80 && !badge.words, `${Math.round(badge.w)}x${Math.round(badge.h)} "${badge.words}"`);
  check(`${tag}: the goal is on screen`, await page.evaluate(() => window.Hud.report().some((c) => c.id === 'goal' && c.shown)));
  check(`${tag}: the badge names the hero on its hover text`, /Press for their sheet/.test(badge.title), badge.title);
  if (size === 'phone') check(`${tag}: on a phone the stockpile starts put away to its tab`, await page.evaluate(() => window.Hud.isFolded('stock')));
  /* the walking ring stands at the bottom centre in every look and at every size, fair to either hand, with Use just above or beside it, and nothing sits on the crosshair */
  {
    const ring = await page.evaluate(() => {
      const r = document.getElementById('pad').getBoundingClientRect(), u = document.getElementById('use').getBoundingClientRect();
      const cx = innerWidth / 2, cy = innerHeight / 2;
      return { off: Math.abs((r.left + r.right) / 2 - cx), bottom: innerHeight - r.bottom, top: r.top, useClear: u.bottom <= r.top + 1 || u.left >= r.right - 1, cross: r.top > cy + 6 && u.top > cy + 6, w: r.width };
    });
    check(`${tag}: the walking ring stands at the bottom centre`, ring.off <= 2 && ring.bottom <= 200 && ring.w >= 70, JSON.stringify(ring));
    check(`${tag}: Use is its own button clear of the ring, and neither covers the crosshair`, ring.useClear && ring.cross, JSON.stringify(ring));
  }
  await unsay(page);
  /* the HUD lays the cards out several times a second; when nothing moved, nothing may be taken out of the page and put back */
  const churn = await page.evaluate(() => new Promise((done) => {
    let n = 0;
    const mo = new MutationObserver((ms) => { for (const m of ms) for (const a of m.addedNodes) if (ms.some((x) => x.target === m.target && Array.prototype.includes.call(x.removedNodes, a))) n++; });
    for (const d of document.querySelectorAll('.hud-dock')) mo.observe(d, { childList: true });
    setTimeout(() => { mo.disconnect(); done(n); }, 2000);
  }));
  check(`${tag}: laying the same cards out again moves none of them in the page (no flicker)`, churn === 0, `${churn} card(s) taken out and put back in 2 s`);

  /* ---- the goal's own fold button: it folds an open goal, and opens one folded for want of room (moving it if it must) */
  const goal = () => page.evaluate(() => ({ h: document.getElementById('goal').getBoundingClientRect().height, folded: window.Hud.isFolded('goal') }));
  const was = await goal();
  await page.click('[data-hud=goal] .hud-fold');
  await page.waitForTimeout(500);
  const now = await goal();
  await clear(was.folded ? 'goal opened by the reader' : 'goal folded');
  await shot('2-goal-folded');
  check(`${tag}: the goal's fold button ${was.folded ? 'opens' : 'folds'} it`, now.folded !== was.folded && Math.abs(now.h - was.h) > 20, `${Math.round(was.h)}px, then ${Math.round(now.h)}px`);
  await page.click('[data-hud=goal] .hud-fold');
  await page.waitForTimeout(400);

  /* ---- a sheet open: the cards stand clear of it or stand aside */
  await page.evaluate(() => window.WorldPage.show({ kind: 'town' }));
  await clear('a sheet open');
  await shot('3-sheet-open');
  check(`${tag}: the hero badge stays on screen while a sheet is open`, await page.evaluate(() => window.Hud.report().some((c) => c.id === 'hero' && c.shown)));
  await page.evaluate(() => window.WorldPage.hide());

  /* ---- the badge opens the hero's sheet */
  await page.click('#herocard');
  await page.waitForTimeout(400);
  check(`${tag}: pressing the badge opens the hero's sheet, with the name`, await page.evaluate(() => { const s = document.getElementById('herosheet'); return s.style.display === 'block' && /\S/.test((s.querySelector('h2') || {}).textContent || ''); }));
  await shot('4-hero-sheet');
  await page.evaluate(() => { const b = document.getElementById('hc-close'); if (b) b.click(); });

  /* ---- the stockpile folded is a tab: its name and its fold button, covering nothing */
  await page.evaluate(() => window.Hud.setFolded('stock', true));
  await page.waitForTimeout(500);
  const tab = await page.evaluate(() => { const r = document.getElementById('stock').getBoundingClientRect(); return { w: r.width, h: r.height, shown: window.Hud.report().some((c) => c.id === 'stock' && c.shown) }; });
  check(`${tag}: the stockpile folded is a small tab, not lines across the screen`, !tab.shown || (tab.h <= 48 && tab.w <= 180), `${Math.round(tab.w)}x${Math.round(tab.h)}`);
  await shot('5-stock-tab');
  await page.evaluate(() => window.Hud.setFolded('stock', false));
  await page.waitForTimeout(400);

  /* ---- the dice tray is furniture while it is up: no card sits on it, the open stockpile least of all */
  if (await page.evaluate(() => !!(window.World.current && window.World.current.diceMorning()))) {
    let onTray = null;
    for (let i = 0; i < 5; i++) {
      await page.waitForTimeout(i ? 300 : 600);
      onTray = await page.evaluate(() => {
        const room = document.querySelector('.dice-tray-room');
        if (!room || getComputedStyle(room).display === 'none') return { up: false, on: [] };
        const t = room.getBoundingClientRect();
        const on = window.Hud.report().filter((c) => c.shown && !['toast', 'say', 'away', 'visit'].includes(c.id))
          .filter((c) => Math.min(c.rect.x + c.rect.w, t.right) - Math.max(c.rect.x, t.left) > 2 && Math.min(c.rect.y + c.rect.h, t.bottom) - Math.max(c.rect.y, t.top) > 2).map((c) => c.id);
        return { up: true, on };
      });
      if (!onTray.up || !onTray.on.length) break;
    }
    await shot('6-dice');
    check(`${tag}: while the dice are up no card sits on the tray`, onTray.up && !onTray.on.length, onTray.up ? onTray.on.join(', ') : 'the tray was thrown but never laid out as room the cards keep off');
    await page.evaluate(() => window.World.current.skipDice() && window.World.current.skipDice());
  } else console.log(`note ${tag}: no morning dice to throw here, so the tray was not checked`);

  /* ---- the tutorial's coach, with a toast said over it */
  await start(page, look, true);
  await say(page);
  await clear('the coach up, a toast said');
  await shot('7-coach');
  check(`${tag}: the page threw nothing`, !errors.length, errors.slice(0, 2).join(' | '));
  await page.close();
}

await browser.close();
server.close();
console.log(failed ? `\nhud-proof: ${failed} check(s) FAILED. Proofs in docs/world/proofs/hud/` : '\nhud-proof: every card stands clear. Proofs in docs/world/proofs/hud/');
process.exit(failed ? 1 : 0);
