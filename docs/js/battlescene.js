/*
 * game1 battle scene - a monster fought on the 3D page (GOOD-TO-GREAT 3.4, ADVENTURE.md step 8).
 *
 * A short scene, not a game of its own: the monster's plate (the JPEG copy in
 * docs/book/art/), its board as Law 11.3.1.2 sets it - H, S, A, P and its bounty
 * in the V columns - beside your hero's, the last exchange's dice and the sum
 * on each side (Law 12.2.1), and the moves: fight, fight to enslave, flee and
 * befriend.
 *
 * THE RULES EXIST ONCE. Every move is a hero move (`{ kind: 'hero', do }`) sent
 * through the page's own act(), so Table.act says yes or no. What the board
 * holds, which moves the rules allow now and why not, is Battles.view
 * (docs/js/battle.js, a reader); the dice are the ones the engine rolled
 * (Engine.battle), kept on the battle as plain data. Nothing here is a rule.
 *
 * It opens by itself when your hero meets a monster that stays, and again when
 * the fight is over to say how it ended (Battles keeps that as `hero.fought`).
 * How it looks is data/components.json world.battle; it dresses as the page's
 * panel (class "panel"), so the looks need nothing new.
 */
(function (global) {
  'use strict';

  const STYLE = `
  #battlescene.panel { width: min(980px, calc(100vw - 24px)); left: 50%; right: auto; top: 50%; bottom: auto; height: auto; max-height: calc(100vh - 24px); overflow: auto; transform: translate(-50%, -50%); display: none; z-index: 31; }
  #battlescene .pbody { position: static; overflow: visible; padding: 0; }
  #battlescene .bs-wrap { display: grid; grid-template-columns: var(--bs-plate) minmax(0, 1fr); gap: 16px; align-items: start; }
  #battlescene .bs-plate { width: 100%; aspect-ratio: 453 / 640; border-radius: 6px; background: #2a2622 center/cover no-repeat; box-shadow: 0 0 0 var(--bs-ring) currentColor; }
  #battlescene .bs-kicker { font: 600 12px/1.3 'Oswald', sans-serif; letter-spacing: .08em; text-transform: uppercase; opacity: .75; }
  #battlescene h2 { margin: 2px 0 6px; }
  #battlescene .bs-sides { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
  #battlescene .bs-side { border-radius: 6px; padding: 8px 10px; border: 2px solid var(--bs-ink); }
  #battlescene .bs-side h3 { margin: 0 0 4px; font-size: 15px; color: var(--bs-ink); }
  #battlescene .bs-face { float: right; display: grid; place-items: center; font: 600 20px/1 Georgia, serif; color: #E7DDC8; width: 44px; height: 44px; border-radius: 50%; background: #2a2622 center/cover no-repeat; margin-left: 6px; }
  #battlescene .bs-track { display: flex; gap: 2px; margin: 2px 0 6px; flex-wrap: wrap; }
  #battlescene .bs-track i { width: 10px; height: 14px; border-radius: 2px; border: 1px solid var(--bs-ink); }
  #battlescene .bs-track i.on { background: var(--bs-ink); }
  #battlescene .bs-nums { display: flex; flex-wrap: wrap; gap: 4px 12px; font-size: 13px; }
  #battlescene .bs-nums span b { font-size: 15px; }
  #battlescene .bs-nums abbr { text-decoration: none; font: 600 11px/1 'Oswald', sans-serif; letter-spacing: .06em; opacity: .75; margin-right: 2px; }
  #battlescene .bs-roll { margin: 12px 0 4px; display: grid; grid-template-columns: 1fr auto 1fr; gap: 10px; align-items: center; }
  #battlescene .bs-sum { font-size: 13px; line-height: 1.5; }
  #battlescene .bs-sum .bs-total { font-size: 26px; font-weight: 700; color: var(--bs-ink); }
  #battlescene .bs-vs { font: 600 14px/1 'Oswald', sans-serif; opacity: .6; }
  #battlescene .bs-dice { display: flex; gap: 6px; margin: 4px 0; }
  #battlescene .bs-die { width: var(--bs-die); height: var(--bs-die); border-radius: 7px; background: var(--bs-ink); color: #f3ead6; display: grid; place-items: center; font: 700 calc(var(--bs-die) * .5)/1 'Oswald', sans-serif; }
  #battlescene .bs-die.dropped { opacity: .3; }
  #battlescene .bs-die.fresh { animation: bs-tumble var(--bs-ms) ease-out; }
  @keyframes bs-tumble { 0% { transform: rotate(-200deg) scale(.4); opacity: 0; } 70% { transform: rotate(12deg) scale(1.08); opacity: 1; } 100% { transform: none; } }
  @media (prefers-reduced-motion: reduce) { #battlescene .bs-die.fresh { animation: none; } }
  #battlescene .bs-verdict { font-weight: 700; margin: 6px 0 10px; }
  #battlescene .bs-moves { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; }
  #battlescene .bs-moves button { width: 100%; }
  #battlescene .bs-why { font-size: 11px; opacity: .8; margin-top: 2px; line-height: 1.25; }
  #battlescene .bs-end { font-size: 22px; font-weight: 700; margin: 4px 0; }
  @media (max-width: 760px) {
    #battlescene.panel { top: 8px; bottom: auto; left: 8px; right: 8px; width: auto; max-height: calc(100vh - 16px); transform: none; }
    #battlescene .bs-wrap { grid-template-columns: 1fr; }
    #battlescene .bs-plate { width: 46%; margin: 0 auto; }
    #battlescene .bs-sides { grid-template-columns: 1fr; }
    #battlescene .bs-moves { grid-template-columns: 1fr 1fr; }
  }`;

  /** How the last battle ended, in words. */
  const ENDS = {
    slain: (n, f) => [`The ${n} is slain.`, `Its bounty, ${f.bounty}, goes onto your V columns as renown, and its mana is the lesser of its Y and the purple die (Law 12.4).`],
    enslaved: (n) => [`The ${n} is enslaved.`, 'It goes to your town to work on its own die, eats and holds unrest while it lives there (Law 12.1.3).'],
    befriended: (n) => [`The ${n} is befriended.`, 'It guards its hex for you, and against everybody else (Law 12.1.3).'],
    fled: (n) => ['You got away.', `The ${n} stays on its hex, a lair, and heals when its board is cleared (Law 12.2.7).`],
    down: (n) => ['Your hero is down.', `The ${n} stays on its hex. A hero at 0 falls and is carried to the nearest settlement (Law 12.3.1).`],
    wrecked: (n) => ['Carried off the sea.', `The ${n} keeps the water.`],
    left: (n) => ['The fight is broken off.', `The ${n} stays on its hex, and heals when its board is cleared (Law 12.2.7).`],
  };

  /** The same, of the Minotaur at home in the round chamber (P-125; words in data/labyrinth.json minotaur.words). */
  const MAZE_ENDS = {
    slain: (n, f, w) => [`The ${n} is slain.`, `${w.win} His bounty, ${f.bounty}, goes onto your V columns as renown, and his mana is the lesser of his Y and the purple die (Law 12.4).`],
    fled: (n, f, w) => ['You got away.', w.run],
    down: (n, f, w) => ['Your hero is down.', `${w.fall} They are nursed for nothing, and may try again.`],
    left: (n) => ['The fight is broken off.', `The ${n} stays in the round chamber, and heals.`],
  };

  /** The same, of a beast somebody in town asked your hero to shift (P-129, docs/js/townsfolk.js). */
  const JOB_ENDS = {
    slain: (n, f) => [`The ${n} is beaten.`, `The job is done. Its bounty, ${f.bounty}, goes onto your V columns as renown.`],
    fled: (n) => ['You got away.', `The ${n} goes back to its bed. You may try again another day.`],
    down: (n) => ['Your hero is down.', `The ${n} goes back to its bed. Your hero is nursed for nothing, and may try again when well.`],
    left: (n) => ['The fight is broken off.', `The ${n} goes back to its bed, and heals.`],
  };

  function mount(D, ctx) {
    const B = global.Battles, doc = global.document;
    const spec = D.raw.components.world.battle;
    const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    /* the dice are the table's own colours (components.json townLife.dice.colours, palette paths) */
    const paint = (path, fallback) => { let o = D.raw.palette; for (const k of String(path).split('.')) o = o && o[k]; return (o && o.hex) || fallback; };
    const dc = (D.raw.components.townLife.dice || {}).colours || {};
    const ink = { blue: paint(dc.blue, '#2F4A6B'), red: paint(dc.red, '#A33B26') };
    const css = doc.createElement('style'); css.textContent = STYLE; doc.head.appendChild(css);
    const sheet = doc.createElement('div'); sheet.id = 'battlescene'; sheet.className = 'panel'; sheet.setAttribute('role', 'dialog'); sheet.setAttribute('aria-label', 'A battle');
    sheet.style.setProperty('--bs-plate', `${spec.plateWidth}px`); sheet.style.setProperty('--bs-die', `${spec.dieSize}px`); sheet.style.setProperty('--bs-ms', `${spec.dieMs}ms`); sheet.style.setProperty('--bs-ring', `${spec.ring}px`);
    doc.body.appendChild(sheet);

    let isOpen = false, seen = null, shownRoll = null, primed = false;
    const t = () => ctx.table();
    const hero = () => { const tb = t(); return tb && tb.heroes && tb.seats[ctx.me()] ? tb.seats[ctx.me()].hero : null; };
    const art = (plate, small) => (plate ? `background-image:url(${ctx.base || '../'}book/art/${plate}${small ? '-s' : ''}.jpg)` : '');
    const key = (h) => (h.battle ? `b:${h.battle.lair || h.battle.name}:${h.battle.began}` : h.fought ? `f:${h.fought.name}:${h.fought.round}:${h.fought.how}` : null);

    /** A track drawn as its rungs, filled to where it stands. */
    const track = (now, box) => (box ? `<div class="bs-track" title="${now} of ${box}">${Array.from({ length: box }, (_, k) => `<i class="${k < now ? 'on' : ''}"></i>`).join('')}</div>` : '');
    const num = (letter, what, n, more = '') => `<span title="${esc(what)}"><abbr>${letter}</abbr><b>${n ?? '-'}</b>${more}</span>`;

    /** One side's dice and its sum: strength + gear + the dice kept = the total. */
    function side(part, total, colour, fresh) {
      if (!part) return '';
      const dice = part.dice.map((d, k) => `<span class="bs-die${k >= part.kept ? ' dropped' : ''}${fresh ? ' fresh' : ''}" style="background:${colour}" title="${k >= part.kept ? 'Rolled and not counted: the best two are kept (Law 12.2.3)' : 'Counted'}">${d}</span>`).join('');
      const kept = part.dice.slice(0, part.kept).reduce((n, d) => n + d, 0);
      return `<div class="bs-sum" style="--bs-ink:${colour}"><div class="bs-dice">${dice}</div>S ${part.strength} + gear ${part.gear} + dice ${kept} = <span class="bs-total">${total}</span></div>`;
    }

    function rollHtml(roll, them, fresh) {
      if (!roll) return '';
      const who = roll.wounded === 'them' ? `The ${them} takes ${roll.damage}.` : roll.wounded === 'you' ? `${roll.atSea && !roll.passenger ? 'The ship takes' : 'You take'} ${roll.damage}.` : roll.turned ? 'Your magic turned the blow: nobody is hurt.' : 'A tie: nobody is hurt (Law 12.2.1.3).';
      return `<h3 style="margin:12px 0 0">The last exchange <span class="key">round ${roll.round}, ${roll.by === 'night' ? 'at nightfall' : 'by day'}${roll.enslave ? ', an enslaving declared' : ''}</span></h3>` +
        `<div class="bs-roll">${side(roll.blue, roll.yours, ink.blue, fresh)}<div class="bs-vs">against</div>${side(roll.red, roll.theirs, ink.red, fresh)}</div>` +
        `<div class="bs-verdict">${esc(who)}${roll.turned ? ` <span class="key">(${roll.turned} turned by magic)</span>` : ''}</div>`;
    }

    function heroSide(h) {
      const plates = D.raw.art && D.raw.art.renders, drawn = !plates || !!plates[h.plate], face = h.plate && drawn ? art(h.plate, true) : '';
      return `<div class="bs-side" style="--bs-ink:${ink.blue}"><div class="bs-face" style="${face}">${drawn ? '' : esc(h.name.slice(0, 1))}</div><h3 title="Your side rolls the blue dice">Blue · ${esc(h.name)}</h3>` +
        track(Math.max(0, h.health), h.box.health) +
        `<div class="bs-nums">${num('H', 'Health: walk this many rungs off when wounded; at 0 your hero falls', h.health, `<small>/${h.box.health}</small>`)}${num('S', 'Strength: the base of your side of the roll', h.strength)}${num('P', 'Pace: your running pace must be greater than its P to run', h.box.pace)}</div></div>`;
    }

    function monsterSide(v) {
      const b = v.board;
      return `<div class="bs-side" style="--bs-ink:${ink.red}"><h3 title="Its side rolls the red dice, run by the player to your left">Red · ${esc(v.name)}</h3>` +
        track(Math.max(0, b.health ?? 0), b.healthBox) +
        `<div class="bs-nums">${num('H', 'Health on its board: at 0 it is slain', b.health, b.healthBox ? `<small>/${b.healthBox}</small>` : '')}${num('S', 'Strength: the base of its side of the roll', b.strength)}${num('A', 'Armour: printed on its card, added to its total, never moves', b.armour)}${num('P', 'Pace: what you have to beat to run from it', b.pace)}${num('V', `Bounty: its S plus its H, times ${D.raw.score.monster.per}, up ${D.raw.score.monster.perWound} for every wound it deals (Law 11.3.1.2, 11.3.1.4)`, b.bounty)}</div>` +
        `<div class="key" style="margin-top:4px">${b.wounds ? `${b.wounds} wound${b.wounds === 1 ? '' : 's'} dealt · ` : ''}its dice are rolled by ${esc(v.runBy)} (Law 11.3.1.3)</div></div>`;
    }

    function moves(v) {
      const btn = (id, label, can, why, title) => `<div><button class="${id === 'fight' ? 'go' : ''}" data-bs="${id}" ${can ? '' : 'disabled'} title="${esc(can ? title : why)}">${esc(label)}</button>${can ? '' : `<div class="bs-why">${esc(why)}</div>`}</div>`;
      const gift = v.gift ? v.gift.map((x) => `${x.qty} ${x.name}`).join(' and ') : v.monster.gift;
      return `<h3 style="margin:8px 0 4px">Your move <span class="key">one exchange a round; if you make none, it is fought at nightfall</span></h3><div class="bs-moves">` +
        btn('fight', 'Fight', v.can.fight, v.why.fight, 'One exchange: your blue dice against its red') +
        btn('enslave', 'Fight to enslave', v.can.enslave, v.why.enslave || v.why.fight, `Declared before the dice: win by ${v.beatBy} or more and it is yours, and loses no health (Law 12.1.3)`) +
        btn('flee', 'Flee', v.can.flee, v.why.flee, `You run at ${v.running} against its ${v.board.pace ?? 0}: withdraw the way you came (Law 12.1.5)`) +
        btn('befriend', 'Befriend', v.can.befriend, v.why.befriend, `Give it ${gift}, then a d6 plus your Charisma: ${v.befriendNeed} or more befriends it (Law 12.1.3)`) +
        '</div>';
    }

    const fold = () => `<details style="margin-top:10px"><summary>What the words mean</summary><p class="key"><b>H</b> health, <b>S</b> strength, <b>A</b> armour, <b>P</b> pace, <b>V</b> the bounty a monster is worth to whoever slays it. <b>An exchange</b>: both sides add strength, gear and two dice (blue yours, red its); the lower total loses the difference in health; a tie hurts nobody. <b>Enslave</b>: said before the dice; a win by ${D.raw.monsters.encounterOptions.thrall.beatBy} or more takes it home to work. <b>Befriend</b>: give the gift its card names and roll; it then guards its hex for you. <b>Flee</b>: only if your running pace is greater than its P.</p></details>`;

    function draw() {
      const tb = t(), h = hero();
      if (!h) return close();
      const close1 = `<button class="close" id="bs-close" title="Close (Esc)" aria-label="Close">${global.Looks ? global.Looks.icon('close') : '×'}</button>`;
      const v = B.view(tb, ctx.me());
      let html;
      if (v) {
        const fresh = !!v.roll && shownRoll !== `${v.roll.round}:${v.exchanges}`;
        shownRoll = v.roll ? `${v.roll.round}:${v.exchanges}` : null;
        const m = v.monster;
        /* the monster's own card under its plate: tap it for the card big (docs/js/cardview.js) */
        const pic = global.CardView ? global.CardView.thumb(D, 'card', m.cardCode, { size: 84 }) : '';
        html = `${close1}<div class="pbody bs-wrap"><div><div class="bs-plate" style="${art(m.plate)};color:${ink.red}" title="${esc(m.name)}"></div>${pic ? `<div style="margin-top:8px;text-align:center">${pic}</div>` : ''}</div><div>` +
          `<div class="bs-kicker">${esc([m.cardCode, m.element, m.unique ? 'unique' : '', v.site === 'sea' ? 'at sea' : v.site === 'maze' ? 'in the round chamber' : v.site === 'job' ? 'a job for the town' : 'on the road'].filter(Boolean).join(' · '))}</div>` +
          `<h2>A battle with the ${esc(v.name)}</h2><p class="key">${v.exchanges} exchange${v.exchanges === 1 ? '' : 's'} since round ${v.began}. It stays until it is slain, enslaved or befriended, or you leave it (Law 12.2.6).</p>` +
          `<div class="bs-sides">${heroSide(h)}${monsterSide(v)}</div>` +
          rollHtml(v.roll, v.name, fresh) +
          (h.fallen ? '<p class="key">Your hero is down, and gives no orders until healed.</p>' : moves(v)) +
          (m.special ? `<p class="key"><b>The card says:</b> ${esc(m.special)} <span title="The online game cannot read a rule written only in words yet (R-162)">(not yet played online)</span></p>` : '') +
          fold() + '</div></div>';
      } else if (h.fought) {
        const f = h.fought, maze = f.site === 'maze', E = maze ? MAZE_ENDS : f.site === 'job' ? JOB_ENDS : ENDS, w = maze ? D.raw.labyrinth.minotaur.words : {}, [head, body] = (E[f.how] || E.left)(f.name, f, { ...w, run: (w.run || '').replace('{hero}', h.name), fall: (w.fall || '').replace('{hero}', h.name) });
        html = `${close1}<div class="pbody bs-wrap"><div class="bs-plate" style="${art(f.monster ? `monster-${f.monster}` : null)};color:${ink.red}" title="${esc(f.name)}"></div><div>` +
          `<div class="bs-kicker">the battle is over · round ${f.round} · ${f.exchanges} exchange${f.exchanges === 1 ? '' : 's'}</div><div class="bs-end">${esc(head)}</div><p>${esc(body)}</p>` +
          rollHtml(f.roll, f.name, false) + `<p><button class="go" id="bs-done">Back to the world</button></p></div></div>`;
      } else return close();
      sheet.innerHTML = html.replace(/\b([Tt]he) The /g, '$1 ');   // five cards are named with their The: The Minotaur, The Sirens
      sheet.querySelector('#bs-close').onclick = close;
      const done = sheet.querySelector('#bs-done'); if (done) done.onclick = close;
      for (const b of sheet.querySelectorAll('[data-bs]')) b.onclick = () => act(b.dataset.bs);
    }

    function act(what) {
      const a = what === 'enslave' ? { do: 'fight', enslave: true } : { do: what };
      const ok = ctx.act({ kind: 'hero', ...a });
      render();
      return ok;
    }

    /** Called whenever the table may have moved (the page's hud): a new battle, a new roll or an ending opens the scene. */
    function render() {
      const h = hero();
      if (!h || aside()) { if (isOpen) close(); return; }
      const k = key(h);
      /* the first look at the table: a battle standing opens the scene, an old ending does not */
      if (!primed) { primed = true; if (!h.battle) seen = k; }
      const rolled = h.battle && h.battle.roll ? `${h.battle.roll.round}:${h.battle.exchanges}` : null;
      if (k && (k !== seen || (rolled && rolled !== shownRoll && !isOpen))) { seen = k; open(); return; }
      seen = k;
      if (isOpen) draw();
    }

    function close() { isOpen = false; sheet.style.display = 'none'; }
    /** A crew that boards you at sea has a scene of its own (docs/js/boarding.js), which this one leaves it to. */
    const aside = () => { const o = ctx.elsewhere && ctx.elsewhere(); return o && o.handles() ? o : null; };
    function open() { const h = hero(), o = aside(); if (o) return o.open(); if (!h || (!h.battle && !h.fought)) return; if (ctx.onOpen) ctx.onOpen(); isOpen = true; sheet.style.display = 'block'; draw(); }
    function toggle() { if (isOpen) close(); else open(); }

    return { render, open, close, toggle, isOpen: () => isOpen, el: sheet, inBattle: () => { const h = hero(); return !!(h && h.battle); } };
  }

  global.BattleScene = { mount };
})(typeof window !== 'undefined' ? window : globalThis);
