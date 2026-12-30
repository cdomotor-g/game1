/*
 * game1 hero card - your hero on the 3D page (GOOD-TO-GREAT 3.1, ADVENTURE.md step 2).
 *
 * On screen your hero is a badge: the portrait off their drawn plate in a small
 * box, and nothing else, so it keeps out of the way of the world (the name,
 * calling and where they are are on its hover text). A mark on its corner says
 * when the sheet wants you: a battle, a rise owed, or the hero down. Pressing it
 * (or Y) opens the hero's sheet: the name and calling, the strip of tracks the
 * player board keeps - H S B C F T P M I L - standing as they stand now against
 * the box the card prints, where they are, their kit and purse, and the moves a
 * hero has.
 * Every move is a Table move (`{ kind: 'hero', do }`, docs/js/hero.js) sent
 * through the page's own act(), so the table says yes or no and nothing here
 * is a rule. The track letters are the player board's own (playerboard.json),
 * so the card and the printed board cannot disagree about what H means.
 *
 * The card dresses as the stockpile box does in each look (class "stock"), and
 * its sheet as the page's panel (class "panel"), so docs/world/looks.css needs
 * nothing new; the few lines it does need are written here.
 */
(function (global) {
  'use strict';

  const STYLE = `
  #herocard.stock { right: auto; bottom: auto; left: 12px; top: 178px; width: auto; padding: 5px; cursor: pointer; display: none; transform: none; line-height: 0; }
  #herocard.stock::before, #herocard.stock::after { content: none; display: none; }
  #herocard .hc-face { position: relative; display: grid; place-items: center; font: 600 24px/1 Georgia, serif; color: #E7DDC8; width: 52px; height: 52px; border-radius: 50%; background: #2a2622 center/cover no-repeat; box-shadow: 0 0 0 2px currentColor; }
  #herocard .hc-flag { position: absolute; right: -4px; top: -4px; min-width: 18px; height: 18px; padding: 0 4px; border-radius: 9px; background: #c0472c; color: #fff; font: 700 12px/18px sans-serif; text-align: center; box-shadow: 0 0 0 2px var(--paper, #f3ead6); }
  #herocard:focus-visible { outline: 2px solid var(--ochre, #c4882b); outline-offset: 2px; }
  #herosheet .hc-face { flex: none; display: grid; place-items: center; font: 600 40px/1 Georgia, serif; color: #E7DDC8; width: 58px; height: 58px; border-radius: 50%; background: #2a2622 center/cover no-repeat; box-shadow: 0 0 0 2px currentColor; }
  #herosheet .hc-strip { display: grid; grid-template-columns: repeat(5, 1fr); gap: 3px 6px; margin-top: 8px; }
  .hc-chip { display: flex; align-items: baseline; gap: 3px; font-size: 12px; white-space: nowrap; }
  .hc-chip i { font: 600 11px/1 'Oswald', sans-serif; font-style: normal; letter-spacing: .06em; opacity: .75; }
  .hc-chip b { font-weight: 700; }
  .hc-chip small { opacity: .6; }
  .hc-chip.low b { color: #c0472c; }
  .hc-chip.high b { color: #c0472c; }
  #herosheet .hc-top { display: flex; gap: 12px; align-items: center; margin: 0 34px 6px 0; }
  #herosheet .hc-kitcard { margin-right: 8px; vertical-align: middle; }
  #herosheet .hc-face { width: 92px; height: 92px; }
  #herosheet .hc-strip { grid-template-columns: repeat(2, 1fr); }
  #herosheet .hc-chip { font-size: 13px; }
  #herosheet .hc-chip span { opacity: .75; }
  #herosheet ul { margin: 4px 0; padding-left: 18px; }
  #herosheet .hc-coats { display: flex; gap: 8px; margin: 6px 0; }
  #herosheet .hc-coat { flex: 1; padding: 4px; text-align: center; }
  #herosheet .hc-coat[aria-pressed="true"] { box-shadow: 0 0 0 3px var(--ochre, #c4882b); }
  #herosheet .hc-coat img, #herosheet .hc-dog img { display: block; width: 100%; max-width: 190px; margin: 0 auto 2px; border-radius: 4px; }
  #herosheet .hc-dog { display: flex; gap: 12px; align-items: center; }
  #herosheet .hc-dog img { width: 110px; margin: 0; }
  @media (max-width: 760px), (max-height: 480px) {
    #herocard .hc-face { width: 42px; height: 42px; }
  }`;

  function mount(D, ctx) {
    const R = D.rules, H = global.Heroes, F = global.Framing;
    const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const money = (n) => `${n}${R.currency.symbol}`;
    const placeName = (id) => (D.raw.places.places.find((p) => p.id === id) || {}).name || id;
    const doc = global.document;
    const css = doc.createElement('style'); css.textContent = STYLE; doc.head.appendChild(css);
    const card = doc.createElement('div'); card.id = 'herocard'; card.className = 'stock'; card.setAttribute('role', 'button'); card.tabIndex = 0;
    card.title = 'Your hero: the character card is your figure. Press for their sheet (Y)';
    doc.body.appendChild(card);
    /* where it stands is the HUD's (docs/js/hud.js): the top left, under the bar */
    if (global.Hud) global.Hud.place(card, { id: 'hero', docks: ['top-left', 'top-right'], order: 0, priority: 9 });
    const sheet = doc.createElement('div'); sheet.id = 'herosheet'; sheet.className = 'panel'; sheet.setAttribute('role', 'dialog'); sheet.setAttribute('aria-label', 'Your hero');
    doc.body.appendChild(sheet);
    let isOpen = false, merchant = false, last = '';

    /* What each track letter means, read off the player board's own tracks where it has one. */
    const trackName = (key, fallback) => { const tr = (D.raw.playerboard.tracks || []).find((x) => x.letter === key); return tr ? tr.name : fallback; };

    const t = () => ctx.table();
    const seat = () => t() && t().seats[ctx.me()];
    const hero = () => (t() && t().heroes && seat() ? seat().hero : null);

    /** The portrait: the plate's JPEG copy, cropped round the face the way the card window crops it. */
    function face(h) {
      const p = ((D.raw.art && D.raw.art.renders) || {})[h.plate];
      if (!H.drawn(h)) return '';
      if (!p || !F) return `background-image:url(../book/art/${h.plate}-s.jpg)`;
      const box = F.crop({ width: p.width, height: p.height }, p.subject || F.WHOLE_PLATE, 1, D.raw.art.pad || 0, p.focal, p.focalTarget || D.raw.art.focalTarget);
      const pos = (o, w) => (w >= 1 ? 50 : (o / (1 - w)) * 100);
      return `background-image:url(../book/art/${h.plate}-s.jpg);background-size:${100 / box.w}% ${100 / box.h}%;background-position:${pos(box.x, box.w).toFixed(1)}% ${pos(box.y, box.h).toFixed(1)}%`;
    }

    /** A portrait not drawn yet: the first letter of the name, where the face would be. */
    const letter = (h) => (H.drawn(h) ? '' : esc(h.name.slice(0, 1)));

    function chip(x, long) {
      const climbing = x.key === 'F' || x.key === 'T';
      const low = !climbing && x.key !== 'L' && x.key !== 'M' && x.key !== 'B' && x.now < x.box;
      const high = climbing && x.now >= x.box / 2;
      const title = `${trackName(x.key, x.label)}: ${x.now}${climbing ? ` (bleeds at ${x.box})` : x.key === 'L' ? ` of ${x.box}` : ` of ${x.box} on the card`}`;
      return `<span class="hc-chip${low ? ' low' : ''}${high ? ' high' : ''}" title="${esc(title)}"><i>${x.key}</i><b>${x.now}</b>${climbing || x.key === 'L' ? '' : `<small>/${x.box}</small>`}${long ? ` <span>${esc(x.label)}</span>` : ''}</span>`;
    }

    function render() {
      const h = hero();
      if (!h) { card.style.display = 'none'; if (isOpen) close(); return; }
      card.style.display = isOpen ? 'none' : 'block';
      const where = H.whereText(t(), ctx.me());
      /* the badge is the face; what the sheet wants of you is a mark on its corner, said in full on the hover text */
      const wants = [h.battle ? `in a battle with the ${h.battle.name}` : '', h.owed.length ? 'a rise is owed' : '', h.fallen ? 'down' : ''].filter(Boolean);
      const words = `${h.name}, ${h.calling} · ${where}${h.drunk ? ' · drunk' : ''}${wants.length ? `. ${wants.join('; ').replace(/^./, (c) => c.toUpperCase())}: open the sheet` : ''}. Press for their sheet (Y)`;
      const html = `<div class="hc-face" style="${face(h)}">${letter(h)}${wants.length ? `<span class="hc-flag" aria-hidden="true">!</span>` : ''}</div>`;
      if (html !== last) { card.innerHTML = html; last = html; }
      if (card.title !== words) { card.title = words; card.setAttribute('aria-label', words); }
      if (isOpen) draw();
    }

    let lastSheet = '';
    function close() { isOpen = false; lastSheet = ''; merchant = false; sheet.style.display = 'none'; if (hero()) card.style.display = 'block'; }
    function open() { if (!hero()) return; if (ctx.onOpen) ctx.onOpen(); isOpen = true; draw(); sheet.style.display = 'block'; card.style.display = 'none'; }
    function toggle() { if (isOpen) close(); else open(); }
    card.onclick = toggle;
    card.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(); } };

    function act(a) { const ok = ctx.act({ kind: 'hero', ...a }); render(); return ok; }
    /** A kit card's picture, small, beside its name (docs/js/catalogue.js), when the plate is drawn. */
    const kitPic = (it) => { if (global.CardView) return global.CardView.thumb(D, 'item', it.id, { size: 40, cls: 'hc-kitcard' }); const C = global.Catalogue, deck = C && C.deckFor(D, it.id); const r = deck && C.cardsOf(D, deck).find((x) => x.id === it.id); const src = r && C.src(D, deck, r); return src ? `<img class="hc-kitpic" src="${esc(src)}" alt="">` : ''; };

    /* A dog of your own (docs/js/pet.js, P-124): what is typed and picked is kept here, because the sheet is redrawn often */
    const pup = { name: '', coat: '' };
    function dogHtml(tb, i, h) {
      const P = global.Pet;
      if (!P || !tb.dogs) return '';
      const Q = D.raw.pet, W = Q.words, own = P.dogOf(tb, i), no = P.cannot(tb, i), does = esc(P.fill(W.does, { warns: Q.warns.adds, catch: Q.catch.adds }));
      const pic = (c) => (c.pic ? `<img src="${esc(c.pic)}" alt="">` : '');
      if (own) { const c = P.coatOf(own.coat); return `<h3>${esc(W.head)}</h3><div class="hc-dog">${pic(c)}<div><b>${esc(own.name)}</b> <span class="key">${esc(c.name)}</span><br><span class="key">${does}</span></div></div>`; }
      if (tb.seats[i].computer || h.party) return '';
      if (no) return `<h3>${esc(W.head)}</h3><p class="key">${esc(W.away)}</p>`;
      return `<h3>${esc(W.head)}</h3><p>${esc(W.offer)}</p><p><label>${esc(W.nameLabel)} <input type="text" id="hc-dogname" maxlength="${Q.name.max}" autocomplete="off" spellcheck="false"></label></p>` +
        `<div class="hc-coats">${Q.coats.map((c) => `<button class="hc-coat" data-hcoat="${esc(c.id)}" aria-pressed="${pup.coat === c.id}">${pic(c)}${esc(c.name)}</button>`).join('')}</div>` +
        `<p><button class="go" id="hc-dogtake">${esc(W.take)}</button></p><p class="key">${does}</p>`;
    }

    function draw() {
      const h = hero(), tb = t(), i = ctx.me();
      if (!h) return close();
      const home = H.home(tb, i), road = h.road, here = road ? null : h.at, today = h.walked === tb.round;
      const places = D.raw.places.places.filter((p) => p.id !== here && D.raw.places.routes.some((r) => r.between.includes(p.id) && r.between.includes(here)));
      const shop = (tb.shops || {})[here];
      const carry = H.burdenLeft(h);
      const kept = tb.seats[i].town.kept || [];
      let html = `<button class="close" id="hc-close" title="Close (Esc)" aria-label="Close">${global.Looks ? global.Looks.icon('close') : '×'}</button><div class="pbody">` +
        `<div class="hc-top"><div class="hc-face" style="${face(h)}"${H.drawn(h) ? '' : ' title="Their portrait is not drawn yet"'}>${letter(h)}</div><div style="flex:1"><h2 style="margin:0">${esc(h.name)}</h2><div>${esc(h.calling)}, ${esc((D.peoples.find((p) => p.id === h.people) || {}).name || h.people)} · <span class="key">${esc(h.cardCode)}</span></div><div class="key">${esc(H.whereText(tb, i))}${h.fallen ? ' · down: lies where they were carried until healed to half their health (Law 14.3.1)' : ''}</div></div>${global.CardView ? global.CardView.thumb(D, 'card', h.cardCode, { size: 64 }) : ''}</div>` +
        `<h3>The tracks</h3><div class="hc-strip">${H.strip(h).map((x) => chip(x, true)).join('')}</div>` +
        `<p class="key">Hunger climbs ${R.upkeep.hunger.risePerRound} a round off your own town unless a meal is eaten; thirst climbs where there is no water. At ${R.upkeep.hunger.limit} either one costs health every round (Law 8.6.1.5, 8.6.1.8).</p>` +
        `<h3>Traits</h3><ul>${h.traits.map((x) => `<li>${esc(x)}</li>`).join('')}</ul><p class="key">The traits are printed on the card; the online game does not apply them yet (R-110).</p>` +
        `<h3>Kit <span class="key">${h.kit.length} of ${H.kitSlots()} slots · ${Math.round(H.carried(h) * 10) / 10} kg carried, ${Math.round(carry * 10) / 10} kg more</span></h3>` +
        (h.kit.length ? h.kit.map((k) => { const it = H.itemOf(k.id); return `<div class="row"><span>${kitPic(it)}${esc(it.name)} <span class="key">${it.massKg} kg${k.wear !== null ? ` · wear ${k.wear}` : ''}${k.uses !== null ? ` · ${k.uses} of ${it.uses} left` : ''}</span></span><button data-hdrop="${esc(k.id)}" title="Put it down${home ? '' : ' and leave it where it lies'}">Put down</button></div>`; }).join('') : '<p class="key">Nothing in the kit slots.</p>') +
        (kept.length ? `<h3>Left at home <span class="key">in your town's stockpile (Law 14.4.1)</span></h3>` + kept.map((k) => { const it = H.itemOf(k.id); return `<div class="row"><span>${kitPic(it)}${esc(it.name)} <span class="key">${it.massKg} kg${k.wear !== null ? ` · wear ${k.wear}` : ''}</span></span><button data-htake="${esc(k.id)}" ${home ? '' : 'disabled'} title="${home ? 'Take it up into a free kit slot' : 'Only at home'}">Take up</button></div>`; }).join('') : '') +
        `<p>Purse: <b>${money(h.purse)}</b>${Object.keys(h.pack).length ? ` · pack: ${Object.entries(h.pack).map(([k, n]) => `${n} ${esc(D.name('commodity', k))}`).join(', ')}` : ''}${home ? ' <span class="key">(at home the town\'s coin is the purse)</span>' : ''}</p>` + dogHtml(tb, i, h);

      /* a battle (docs/js/battlescene.js): the scene holds its moves */
      if (h.hail && ctx.openBattle) html += `<h3>${esc(global.Pirates.word('head'))}</h3><p>${esc(global.Pirates.view(tb, i).ask)} <button class="go" data-hbattle>${esc(global.Pirates.word('answer'))}</button></p>`;
      if (h.battle && ctx.openBattle) html += `<h3>A battle</h3><p>Against the <b>${esc(h.battle.name)}</b>, ${h.battle.exchanges} exchange${h.battle.exchanges === 1 ? '' : 's'} so far. <button class="go" data-hbattle title="The monster's plate, both boards, the dice and your moves">To the battle</button></p>`;
      /* moving: one day leg a round on the card's pace (Law 8.4) */
      html += '<h3>The road</h3>';
      if (h.fallen) html += '<p class="key">A hero who is down does not walk.</p>';
      else if (road) {
        html += `<p>On the road to <b>${esc(placeName(road.to))}</b>: ${road.order.length - road.next} hex${road.order.length - road.next === 1 ? '' : 'es'} to go. ${today ? 'Today\'s leg is walked.' : `A leg is ${h.box.pace} pace.`}</p>` +
          `<p><button class="go" data-hdo="walk" ${today || h.drunk ? 'disabled' : ''}>Walk today's leg</button> <button data-hdo="back" ${today ? 'disabled' : ''}>Turn back</button></p>`;
      } else if (places.length) {
        html += places.map((p) => `<div class="row"><span>Set out for <b>${esc(p.name)}</b>${home ? ` carrying <input type="number" min="0" max="${tb.seats[i].town.coin}" value="0" data-hcoin="${esc(p.id)}">${esc(R.currency.symbol)}` : ''}</span><button class="go" data-hgo="${esc(p.id)}" ${today || h.drunk ? 'disabled' : ''}>Set out</button></div>`).join('') +
          `<p class="key">Setting out walks today's leg at once. A coin weighs ${1000 / R.carrying.coin.perKg} g (Law 14.2.1.2); what is carried comes home with the hero.</p>`;
      }
      /* what this seat knows of the road (docs/js/unknownground.js): the rest is blank parchment on the view */
      const UG = global.UnknownGround;
      if (UG) {
        for (const r of D.raw.places.routes.filter((x) => (road ? x.id === road.route : x.between.includes(here)))) {
          const from = road ? road.from : here, list = UG.road(tb, i, r.id, from), c = UG.tally(list);
          const seen = [c.lairs ? `${c.lairs} lair${c.lairs === 1 ? '' : 's'}` : '', c.caves ? `${c.caves} cave mouth${c.caves === 1 ? '' : 's'}` : '', c.traces ? `${c.traces} trace${c.traces === 1 ? '' : 's'}` : ''].filter(Boolean);
          html += `<p class="key">The road ${esc(placeName(from))} to ${esc(placeName(r.between.find((x) => x !== from)))}: ${c.known} of ${list.length} hexes walked${c.hidden ? `, ${c.hidden} still blank parchment` : ''}${seen.length ? `; found there: ${seen.join(', ')}` : ''}.</p>`;
          const cave = road && list.find((x) => x.here && x.finds.some((f) => f.kind === 'cave' && !f.spent));
          if (cave && !h.fallen) html += `<p><button data-hdo="cave" title="In with a lit torch or lantern (Law 11.2.7)">Go into the cave</button></p>`;
          /* a held card's cave (P-122): walk there and stop, where today's leg can end on it (Law 8.4.3) */
          const den = list.find((x) => !x.here && x.finds.some((f) => f.quest && f.holder === i));
          if (den) {
            const to = road ? road.to : r.between.find((x) => x !== here), plan = !h.fallen && !h.battle && !today && !h.drunk && H.legPlan(tb, i, { to }), n = plan ? plan.steps.findIndex((s) => s.hex === den.hex) + 1 : 0;
            html += `<p class="key">Your cave is on hex ${den.hex + 1}, ${den.step + 1} out from ${esc(placeName(from))}.</p>` + (n ? `<p><button class="go" data-hstop="${n}" data-hto="${esc(to)}" title="Walk ${n} hex${n === 1 ? '' : 'es'} and end today's leg at the cave">Walk to the cave and stop there</button></p>` : '');
          }
        }
      }
      /* where the hero stands: the merchant, the inn, meals, care */
      if (here && !h.fallen) {
        html += `<h3>At ${esc(placeName(here))}</h3>`;
        html += `<p><button data-hdo="shop" ${merchant && shop && shop.round === tb.round ? 'disabled' : ''}>See the merchant</button> <button data-hdo="fill" title="Meals onto a provision card: ${money(R.upkeep.food.refill.coinPerMeal)} each at an inn or market, or food from the town's stock at home">Fill rations</button> <button data-hdo="drink" ${H.innAt(tb, here) ? '' : 'disabled'} title="${H.innAt(tb, here) ? `A cup at the inn, ${money(R.drink.coinPerCup)}: charisma up, wisdom down, until you sleep` : 'There is no inn here'}">A cup at the inn</button> <button data-hdo="rest" ${h.health < h.box.health ? '' : 'disabled'} title="A day under medical aid, where there is any">Rest</button></p>`;
        if (merchant && shop && shop.round === tb.round) {
          html += shop.cards.length ? shop.cards.map((id) => { const it = H.itemOf(id), p = H.priceOfItem(it); return `<div class="row"><span>${kitPic(it)}${esc(it.name)} <span class="key">${it.class} · ${it.massKg} kg · ${(it.effects || [])[0] ? esc(it.effects[0]) : ''}</span></span><button data-hbuy="${esc(id)}">${money(p)}</button></div>`; }).join('') : '<p class="key">The merchant has sold out today.</p>';
        }
      }
      /* the sea (docs/js/atlassheet.js): the ship, and the Atlas to sail her on */
      if (global.Voyages && ctx.openAtlas) {
        const vo = global.Voyages.voyageOf(tb, i);
        html += `<h3>The sea</h3><p>${vo ? `${esc(vo.ship.name)}, ${vo.sea ? `bound for ${esc(vo.sea.to.name)}, about ${vo.sea.left} round${vo.sea.left === 1 ? '' : 's'} to go` : `lying at ${esc(vo.lies ? vo.lies.name : 'sea')}`}.` : 'No ship: one is bought where a harbour stands (Law 14.5.2).'} <button data-hatlas title="The whole Earth as the board: buy a ship, set a course, watch her sail (${esc((D.raw.components.world.atlas || {}).key || '').toUpperCase()})">Open the Atlas</button></p>`;
      }
      /* the career (Law 16) */
      const next = (h.level + 1) * R.level.perLevel;
      html += `<h3>Career</h3><p>Level <b>${h.level}</b>; ${h.deeds} of ${next} deeds toward level ${h.level + 1}. Every ${R.level.milestones.every}th level is a rise that this hero keeps in every game after.</p>`;
      if (h.owed.length) html += `<p><b>A rise is owed</b> (level ${h.owed[0]}):</p><p>${R.level.milestones.choose.map((r) => `<button data-hrise="${r.stat}">${r.stat} +${r.by}</button>`).join(' ')}</p>`;
      html += '</div>';
      /* render() runs often: a sheet that would read the same is left alone, and one that changed keeps its scroll,
         or the card jumps back to the top under a thumb that is scrolling it */
      if (html === lastSheet && sheet.firstChild) return;
      const was = sheet.querySelector('.pbody'), keep = was ? was.scrollTop : 0;
      lastSheet = html;
      const typing = doc.activeElement && doc.activeElement.id === 'hc-dogname';
      sheet.innerHTML = html;
      const nameBox = sheet.querySelector('#hc-dogname');
      if (nameBox) {
        nameBox.value = pup.name; if (typing) nameBox.focus();
        nameBox.oninput = () => { pup.name = nameBox.value; };
        const takePup = () => act({ do: 'dog', name: pup.name, coat: pup.coat });
        nameBox.onkeydown = (e) => { e.stopPropagation(); if (e.key === 'Enter') { e.preventDefault(); takePup(); } };
        sheet.querySelector('#hc-dogtake').onclick = takePup;
        for (const b of sheet.querySelectorAll('[data-hcoat]')) b.onclick = () => { pup.coat = b.dataset.hcoat; draw(); };
      }
      const now = sheet.querySelector('.pbody');
      if (now && keep) now.scrollTop = keep;
      sheet.querySelector('#hc-close').onclick = close;
      for (const b of sheet.querySelectorAll('[data-hdo]')) b.onclick = () => { if (b.dataset.hdo === 'shop') merchant = true; act({ do: b.dataset.hdo }); };
      for (const b of sheet.querySelectorAll('[data-hstop]')) b.onclick = () => { act({ ...(hero().road ? { do: 'walk' } : { do: 'go', to: b.dataset.hto }), hexes: Number(b.dataset.hstop) }); };
      for (const b of sheet.querySelectorAll('[data-hgo]')) b.onclick = () => { const c = sheet.querySelector(`[data-hcoin="${b.dataset.hgo}"]`); act({ do: 'go', to: b.dataset.hgo, coin: c ? Number(c.value) || 0 : 0 }); };
      for (const b of sheet.querySelectorAll('[data-hbuy]')) b.onclick = () => act({ do: 'buy-item', id: b.dataset.hbuy });
      for (const b of sheet.querySelectorAll('[data-hdrop]')) b.onclick = () => act({ do: 'drop', id: b.dataset.hdrop });
      for (const b of sheet.querySelectorAll('[data-htake]')) b.onclick = () => act({ do: 'take-up', id: b.dataset.htake });
      for (const b of sheet.querySelectorAll('[data-hbattle]')) b.onclick = () => { close(); ctx.openBattle(); };
      for (const b of sheet.querySelectorAll('[data-hatlas]')) b.onclick = () => { close(); ctx.openAtlas(); };
      for (const b of sheet.querySelectorAll('[data-hrise]')) b.onclick = () => act({ do: 'rise', stat: b.dataset.hrise });
    }

    return { render, open, close, toggle, isOpen: () => isOpen, el: card };
  }

  global.HeroCard = { mount };
})(typeof window !== 'undefined' ? window : globalThis);
