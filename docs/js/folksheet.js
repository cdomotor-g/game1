/* The townsfolk on screen (P-129): who is in town, a talk with one of them, every step of a job
 * as something to press, what it paid, and how your hero grows.
 *
 * THE RULES EXIST ONCE. What is shown is Townsfolk.view (docs/js/townsfolk.js); every answer is a `folk`
 * move through the page's act(), and the table says yes or no and why. What is kept here is only what a
 * finger is holding: which sacks are on the scales before they are weighed, which lamps are lit before
 * the number is sent. It never says whether an answer is right before it is given.
 *
 * Made for a phone held in one hand: nothing to press is under 44 pixels, nothing needs a drag, and the
 * thing you are working on and its button fit one small screen together.
 *
 * Mounted by docs/world/index.html:
 *   const folk = FolkSheet.mount(D, { table, me, act, busy, placeName, openHero, openBattle, onOpen });
 *   folk.open(); folk.talk('hester'); folk.growth(); folk.close(); folk.isOpen(); folk.refresh();
 *   folk.badge();   // { n, title } for the bar's button, or null on a table without them
 */
(function (global) {
  'use strict';

  const CSS = `
    .fk-dim { position: fixed; inset: 0; z-index: 46; display: none; align-items: center; justify-content: center; background: rgba(26,23,20,.5); padding: 10px; }
    .fk-sheet { width: min(600px, 100%); max-height: 94vh; max-height: 94dvh; overflow: auto; -webkit-overflow-scrolling: touch; background: var(--paper); color: var(--ink); border: 2px solid var(--ink); border-top: 8px solid var(--ochre); box-shadow: 0 4px 0 rgba(26,23,20,.35); padding: 10px 14px 14px; font-size: 16px; line-height: 1.42; }
    .fk-sheet header { display: flex; align-items: center; gap: 10px; margin-bottom: 6px; }
    .fk-sheet header h2 { margin: 0; font-size: 20px; flex: 1; line-height: 1.15; }
    .fk-sheet header h2 small { display: block; font-weight: normal; font-size: 13px; opacity: .8; }
    :where(.fk-sheet) button { background: rgba(255,255,255,.5); color: var(--ink); border: 1.5px solid var(--ink); border-radius: 8px; box-shadow: 0 2px 0 rgba(26,23,20,.28); } :where(.fk-sheet) button.go { background: var(--green); color: #fff; }
    .fk-sheet button { min-height: 44px; touch-action: manipulation; }
    .fk-sheet header button { min-width: 44px; padding: 0; font-size: 20px; line-height: 1; }
    .fk-face { width: 60px; height: 60px; flex: none; border: 2px solid var(--ink); background: var(--fox) center/cover; }
    .fk-face.small { width: 46px; height: 46px; }
    .fk-say { margin: 4px 0 8px; padding: 8px 12px; border-left: 5px solid var(--ochre); background: rgba(180,140,60,.12); }
    .fk-say.none { border-left-color: var(--oxide); }
    .fk-help { margin: 8px 0; padding: 8px 12px; border: 2px dashed var(--fox); font-size: 15px; }
    .fk-help b { display: block; font-size: 13px; }
    .fk-ask { margin: 8px 0; font-weight: bold; }
    .fk-kind { display: flex; gap: 6px 14px; flex-wrap: wrap; font-size: 13px; opacity: .9; margin: 6px 0; }
    .fk-row { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 10px; }
    .fk-row > button { flex: 1 1 130px; padding: 6px 10px; }
    .fk-who { display: flex; align-items: center; gap: 10px; width: 100%; text-align: left; margin: 0 0 6px; padding: 6px 8px; }
    .fk-who span { flex: 1; } .fk-who small { display: block; font-weight: normal; opacity: .8; }
    .fk-steps { display: flex; gap: 4px; margin: 2px 0 8px; } .fk-steps i { flex: 1; height: 5px; background: var(--fox); opacity: .3; } .fk-steps i.did { opacity: 1; background: var(--ochre); } .fk-steps i.now { opacity: 1; }
    .fk-pick { display: block; width: 100%; text-align: left; margin: 0 0 8px; padding: 9px 12px; }
    .fk-pick small { display: block; font-weight: normal; opacity: .85; margin-top: 2px; }
    .fk-num { display: flex; align-items: center; justify-content: center; gap: 14px; margin: 8px 0; }
    .fk-num button { width: 60px; height: 60px; font-size: 28px; line-height: 1; } .fk-num output { min-width: 90px; text-align: center; font-size: 40px; font-weight: bold; line-height: 1; } .fk-num output small { display: block; font-size: 13px; font-weight: normal; margin-top: 4px; }
    .fk-heap { min-height: 34px; text-align: center; font-size: 20px; line-height: 1.3; letter-spacing: 1px; }
    .fk-scales svg { display: block; width: 100%; max-height: 180px; }
    .fk-lot { display: flex; flex-wrap: wrap; gap: 6px; justify-content: center; margin: 6px 0; }
    .fk-sack { width: 52px; height: 54px; padding: 0; font-size: 16px; font-weight: bold; border-radius: 40% 40% 14% 14%; }
    .fk-sack.l { background: #b9c9a2; color: #1a1714; } .fk-sack.r { background: #a9c3cf; color: #1a1714; } .fk-sack.pick { outline: 4px solid var(--oxide); }
    .fk-sack small { display: block; font-size: 11px; font-weight: normal; }
    .fk-log { margin: 6px 0; padding: 0; list-style: none; font-size: 14px; } .fk-log li { padding: 3px 0; border-top: 1px solid rgba(120,90,60,.35); }
    .fk-river { display: grid; grid-template-columns: 1fr 74px 1fr; min-height: 168px; border: 2px solid var(--ink); }
    .fk-bank { background: #a9b77a; color: #1a1714; padding: 6px; display: flex; flex-direction: column; gap: 6px; align-items: stretch; }
    .fk-bank b { font-size: 13px; text-align: center; } .fk-water { background: #6f9bab; position: relative; display: flex; align-items: center; justify-content: center; font-size: 34px; }
    .fk-bank button { font-size: 17px; padding: 2px 4px; } .fk-bank button.in { outline: 4px solid var(--oxide); }
    .fk-water .fk-boat { transition: transform .35s; } .fk-water .fk-boat.west { transform: translateX(-16px); } .fk-water .fk-boat.east { transform: translateX(16px) scaleX(-1); }
    .fk-map { display: grid; gap: 2px; margin: 6px auto; max-width: 430px; } .fk-map > * { display: flex; align-items: center; justify-content: center; min-width: 0; }
    .fk-map button { min-height: 46px; padding: 0; font-size: 22px; background: #cdd6a4; color: #1a1714; border: 1px solid rgba(60,50,40,.45); box-shadow: none; } .fk-map button.found { background: #e6c872; } .fk-map em { font-style: normal; font-weight: bold; font-size: 15px; }
    .fk-rose { display: flex; align-items: center; gap: 14px; margin: 8px 0; } .fk-rose svg { width: 104px; height: 104px; flex: none; }
    .fk-lamps { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 8px 0; padding: 10px; background: #2b2f3a; }
    .fk-lamp { height: 92px; padding: 4px 0; background: #444a58; color: #d9d4c8; font-size: 30px; line-height: 1.1; border: 2px solid #1a1714; } .fk-lamp b { display: block; font-size: 19px; } .fk-lamp.lit { background: #f2c94c; color: #1a1714; box-shadow: 0 0 18px #f2c94c; } .fk-lamp i { font-style: normal; filter: grayscale(1) brightness(.6); } .fk-lamp.lit i { filter: none; }
    .fk-want { text-align: center; font-size: 17px; } .fk-want b { font-size: 34px; display: block; line-height: 1.1; }
    .fk-notes { margin: 6px 0; padding: 8px 12px 8px 28px; background: rgba(255,255,255,.35); border: 1px solid var(--fox); font-size: 15px; } .fk-notes li { margin: 3px 0; }
    .fk-tally { width: 100%; border-collapse: collapse; margin: 6px 0; } .fk-tally td { border-bottom: 1px solid var(--fox); padding: 6px 4px; } .fk-tally td:last-child { font-size: 22px; letter-spacing: 3px; white-space: nowrap; } .fk-tally s { text-decoration-thickness: 2px; letter-spacing: 3px; }
    .fk-foe { display: flex; gap: 14px; flex-wrap: wrap; font-size: 14px; margin: 6px 0; }
    .fk-got { list-style: none; margin: 8px 0; padding: 0; } .fk-got li { padding: 5px 0; border-top: 1px solid rgba(120,90,60,.35); }
    .fk-h { margin: 14px 0 6px; font-size: 13px; letter-spacing: .04em; text-transform: uppercase; border-bottom: 1px solid var(--fox); padding-bottom: 2px; }
    .fk-grow { display: grid; grid-template-columns: 30px 1fr auto; gap: 2px 8px; align-items: center; margin: 0 0 9px; } .fk-grow > b:first-child { font-size: 22px; font-weight: normal; } .fk-grow small { grid-column: 2 / 4; opacity: .85; font-size: 13px; }
    .fk-pips { display: flex; gap: 4px; } .fk-pips i { width: 15px; height: 15px; border: 2px solid var(--ink); border-radius: 50%; } .fk-pips i.on { background: var(--ochre); }
    .fk-stat { display: flex; align-items: center; gap: 10px; padding: 5px 0; border-top: 1px solid rgba(120,90,60,.35); } .fk-stat span { flex: 1; } .fk-stat small { display: block; opacity: .8; font-size: 13px; } .fk-stat output { font-size: 24px; font-weight: bold; min-width: 34px; text-align: right; } .fk-stat button { min-width: 64px; }
    .fk-learn { margin: 8px 0; padding: 8px 12px; border: 1px solid var(--fox); font-size: 14px; } .fk-learn b { display: block; font-size: 12px; text-transform: uppercase; letter-spacing: .04em; }
    @media (max-width: 420px) { .fk-dim { padding: 4px; } .fk-sheet { padding: 8px 10px 12px; font-size: 15px; } .fk-sack { width: 48px; height: 50px; } }
  `;

  const KIND = { errand: 'An errand', puzzle: 'A puzzle', choice: 'A choice', danger: 'Danger', saga: 'A long story' };
  const HARD = ['', 'easy', 'some thought', 'hard', 'the hardest'];
  const FACES = { hester: '🧺', barnaby: '⚒️', wick: '🛞', posy: '🎀', quill: '📖', finn: '🎣' };
  const THINGS = { fox: '🦊 Fox', hen: '🐔 Hen', barley: '🌾 Barley' };

  function mount(D, page) {
    const doc = global.document, F = global.Townsfolk;
    const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    const style = doc.createElement('style'); style.textContent = CSS; doc.head.appendChild(style);
    const dim = doc.createElement('div'); dim.className = 'fk-dim'; doc.body.appendChild(dim);
    dim.addEventListener('click', (e) => { if (e.target === dim) close(); });
    const sym = D.rules.currency.symbol;

    let at = null;                 // { view: 'town' | 'talk' | 'grow' | 'paid', who }
    let held = {}, key = '';       // what the finger holds, and the step it belongs to
    let heardNow = null;           // what somebody just said about the bell

    const view = () => { const t = page.table(); return t && t.townsfolk ? F.view(t, page.me()) : null; };
    const good = (id) => D.name('commodity', id).toLowerCase();
    const goods = (g) => Object.entries(g || {}).filter(([, n]) => n).map(([id, n]) => `${n} ${good(id)}`);
    const person = (v, id) => v.people.find((p) => p.id === id);
    const face = (p, small) => `<div class="fk-face${small ? ' small' : ''}" role="img" aria-label="${esc(p.name)}" style="background-image:url(${(page.base || '../')}art/folk/${esc(p.id)}.webp)"></div>`;
    const top = (title, sub, pic, back) => `<header>${pic || ''}<h2>${esc(title)}${sub ? `<small>${esc(sub)}</small>` : ''}</h2>${back ? `<button data-fk="town" title="Everybody in town" aria-label="Back to everybody in town">‹</button>` : ''}<button data-fk="close" title="Close (Esc)" aria-label="Close">×</button></header>`;
    const kindLine = (j) => `<div class="fk-kind"><span>${esc(KIND[j.kind])}</span><span>${'★'.repeat(j.difficulty)}${'☆'.repeat(4 - j.difficulty)} ${HARD[j.difficulty]}</span><span>${payLine(j)}</span></div>`;
    /** What a job is known to pay before it is taken: a choice pays by what you choose, so the sheet says only that. */
    const payLine = (j) => { const p = [j.pay.coin ? `${j.pay.coin}${sym}` : '', ...goods(j.pay.goods)].filter(Boolean); return esc(`Pays ${p.length ? p.join(', ') : 'by how it ends'}, and ${j.difficulty} deed${j.difficulty === 1 ? '' : 's'}`); };
    const chance = (o) => (o.p >= 1 ? 'certain' : o.p <= 0 ? 'no chance as you are' : `${o.words}, about ${Math.round(o.p * 10)} times in 10`);

    /* ------------------------------------------------------------ everybody in town */

    function town(v) {
      const words = { offer: (p) => `Has a job: ${p.job.name}`, busy: (p) => `You are on a job for ${p.name}: ${p.job.name}`, done: () => 'A friend of yours' };
      return top('Townsfolk', `${v.doneCount} of ${v.all} jobs done`) +
        (v.away ? `<p class="fk-say none">${esc(v.away)}</p>` : v.today && !v.hand ? `<p class="fk-say">${esc(D.raw.townsfolk.words.tomorrow)}</p>` : '') +
        v.people.map((p) => `<button class="fk-who${p.state === 'busy' ? ' go' : ''}" data-fk="talk" data-who="${p.id}">${face(p, true)}<span>${esc(p.name)}<small>${esc(p.hear ? 'May have seen something' : words[p.state](p))}</small></span><b aria-hidden="true">${p.hear ? '👂' : p.state === 'offer' ? '!' : p.state === 'busy' ? '…' : '✓'}</b></button>`).join('') +
        `<div class="fk-row"><button data-fk="grow">${v.growth.points ? `Grow: ${v.growth.points} free point${v.growth.points === 1 ? '' : 's'} to spend` : 'How your hero is growing'}</button></div>`;
    }

    /* ------------------------------------------------------------ a talk */

    function talk(v) {
      const p = person(v, at.who), hand = v.hand, job = p.job;
      let h = top(p.name, p.calling, face(p), true);
      if (heardNow && heardNow.who === p.id) {
        h += `<div class="fk-say">${esc(heardNow.line)}</div><p>You write it down: <b>${esc(heardNow.note)}</b></p><div class="fk-row"><button class="go" data-fk="${heardNow.more ? 'town' : 'back-to-job'}">${heardNow.more ? 'Ask somebody else' : 'Think it over'}</button></div>`;
        return h;
      }
      if (p.hear && !(hand && hand.job.giver === p.id)) {
        h += `<div class="fk-say">${esc(p.hello)}</div><div class="fk-row"><button class="go" data-fk="hear" data-who="${p.id}">Ask what ${esc(p.name)} ${hand && hand.step.know ? esc(hand.step.know) : 'saw last night'}</button></div>`;
        return h;
      }
      if (p.state === 'busy') return h + step(v, p, job);
      if (p.state === 'done') return h + `<div class="fk-say">${esc(p.done)}</div>`;
      h += `<div class="fk-say">${esc(at.no ? job.no : `${p.hello} ${job.offer}`)}</div>`;
      if (at.no) return h + `<div class="fk-row"><button data-fk="again">Ask again</button><button class="go" data-fk="close">Goodbye</button></div>`;
      h += `<h3 style="margin:6px 0 0">${esc(job.name)}</h3>` + kindLine(job);
      const why = v.away || (hand ? D.raw.townsfolk.words.full.replace('{job}', hand.job.name) : v.today ? D.raw.townsfolk.words.tomorrow : '');
      if (why) h += `<p class="fk-say none">${esc(why)}</p>`;
      return h + `<div class="fk-row"><button class="go" data-fk="take" data-job="${job.id}"${why ? ' disabled' : ''}>Yes, I will do it</button><button data-fk="no">Not now</button></div>`;
    }

    /* ------------------------------------------------------------ the steps, each something to press */

    const button = (label, cls = 'go', attr = '') => `<div class="fk-row"><button class="${cls}" ${attr}>${label}</button></div>`;

    const DRAW = {
      number(s) {
        if (held.n === undefined) held.n = s.from;
        const pic = s.give === 'grain' ? '🌾' : '🪙';
        return `<div class="fk-num"><button data-fk="less" aria-label="One fewer">−</button><output>${held.n}<small>${esc(s.unit)}</small></output><button data-fk="more" aria-label="One more">+</button></div><div class="fk-heap" aria-hidden="true">${pic.repeat(held.n)}</div>` +
          (s.have !== null && s.have !== undefined ? `<p class="fk-kind">Your town store holds ${s.have} ${esc(good(s.give))}.</p>` : '') + button(s.give ? `Bring ${held.n}` : `${held.n} each`, 'go', 'data-fk="number"');
      },
      scales(s) {
        held.on = held.on || {};
        const on = (side) => Object.keys(held.on).filter((k) => held.on[k] === side).map(Number), L = on('l'), R = on('r'), last = s.weighed[s.weighed.length - 1];
        const shown = !L.length && !R.length && last ? last : null, tip = shown ? shown.tip : 0, l = shown ? shown.left : L, r = shown ? shown.right : R;
        const a = -tip * 9, y = (x) => 46 + x * Math.sin((a * Math.PI) / 180);
        const pan = (cx, list, cls) => `<path d="M${cx} ${y(cx - 160)} l-44 56 h88 z" fill="none" stroke="currentColor" stroke-width="2"/><path d="M${cx - 52} ${y(cx - 160) + 56} q52 30 104 0 z" fill="#b08a3e" stroke="currentColor" stroke-width="2"/>` +
          list.map((k, n) => `<g transform="translate(${cx - 32 + (n % 3) * 32} ${y(cx - 160) + 44 - Math.floor(n / 3) * 24})"><rect x="-14" y="-12" width="28" height="25" rx="8" fill="${cls}" stroke="#1a1714" stroke-width="1.5"/><text y="6" text-anchor="middle" font-size="14" font-weight="bold" fill="#1a1714">${k + 1}</text></g>`).join('');
        const scales = `<div class="fk-scales"><svg viewBox="0 0 320 170" role="img" aria-label="${shown ? esc(s.said || '') : 'A pair of scales'}"><path d="M160 46 V150 M120 156 h80" stroke="currentColor" stroke-width="7" fill="none"/><path d="M76 ${y(-84)} L244 ${y(84)}" stroke="currentColor" stroke-width="6"/><circle cx="160" cy="46" r="7" fill="#b08a3e" stroke="currentColor" stroke-width="2"/>${pan(76, l, '#b9c9a2')}${pan(244, r, '#a9c3cf')}</svg></div>`;
        const sack = (k) => { const side = held.on[k]; return `<button class="fk-sack${side ? ` ${side}` : ''}${held.point && held.pick === k ? ' pick' : ''}" data-fk="sack" data-k="${k}" aria-label="Sack ${k + 1}${side ? `, on the ${side === 'l' ? 'left' : 'right'}` : ', on the ground'}">${k + 1}<small>${side === 'l' ? 'left' : side === 'r' ? 'right' : '&nbsp;'}</small></button>`; };
        return scales + `<p class="fk-kind">${held.point ? 'Tap the sack you think is the light one.' : 'Tap a sack: once for the left side, twice for the right, again to take it off.'}</p><div class="fk-lot">${Array.from({ length: s.sacks }, (x, k) => sack(k)).join('')}</div>` +
          `<div class="fk-row">${held.point ? `<button data-fk="point">Back to the scales</button><button class="go" data-fk="pick-sack"${held.pick === undefined ? ' disabled' : ''}>${held.pick === undefined ? 'Which one?' : `Open sack ${held.pick + 1}`}</button>` : `<button class="go" data-fk="weigh"${L.length && R.length ? '' : ' disabled'}>Weigh them</button><button data-fk="point">I know which it is</button>`}</div>` +
          (s.weighed.length ? `<ol class="fk-log">${s.weighed.map((w, n) => `<li>${n + 1}. ${w.left.map((k) => k + 1).join(' ')} against ${w.right.map((k) => k + 1).join(' ')}: <b>${w.tip === 0 ? 'level' : w.tip < 0 ? 'left side went up' : 'right side went up'}</b></li>`).join('')}</ol>` : '');
      },
      ferry(s) {
        const bank = (b, name) => `<div class="fk-bank"><b>${name}</b>${Object.keys(s.bank).filter((w) => s.bank[w] === b).map((w) => `<button data-fk="load" data-w="${w}" class="${held.w === w ? 'in' : ''}"${s.boat === b ? '' : ' disabled'} aria-pressed="${held.w === w}">${THINGS[w]}</button>`).join('')}</div>`;
        return `<div class="fk-river">${bank(0, 'This side')}<div class="fk-water"><div class="fk-boat ${s.boat ? 'east' : 'west'}" aria-label="The boat is on ${s.boat ? 'the far side' : 'this side'}">🚣</div></div>${bank(1, 'Far side')}</div><p class="fk-kind">Crossings so far: ${s.trips}</p>` +
          button(held.w ? `Row over with the ${held.w}` : `Row over with nothing`, 'go', 'data-fk="row"');
      },
      map(s) {
        const mark = (c) => s.marks.find((m) => m.at === c);
        let g = '';
        for (let r = s.rows; r >= 1; r--) g += `<em>${r}</em>` + s.cols.map((c) => { const id = `${c}${r}`, m = mark(id), f = s.found.includes(id); return `<button data-fk="cell" data-cell="${id}" class="${f ? 'found' : ''}" aria-label="Square ${id}${m ? `, ${esc(m.name)}` : ''}${f ? ', found' : ''}">${m ? m.sign : f ? '✕' : ''}</button>`; }).join('');
        return `<p class="fk-kind">${s.n + 1} of ${s.of}. ${esc(s.note)}</p><div class="fk-map" style="grid-template-columns:22px repeat(${s.cols.length},1fr)" role="group" aria-label="Old Wick's map">${g}<em></em>${s.cols.map((c) => `<em>${c}</em>`).join('')}</div><p class="fk-kind">${s.marks.map((m) => `<span>${m.sign} ${esc(m.name)}</span>`).join('')}</p>`;
      },
      look(s) {
        return `<div class="fk-rose"><svg viewBox="-52 -52 104 104" role="img" aria-label="A compass. The needle points north"><circle r="48" fill="none" stroke="currentColor" stroke-width="3"/><path d="M0 -38 L9 0 H-9 Z" fill="#a33a2a"/><path d="M0 38 L9 0 H-9 Z" fill="none" stroke="currentColor" stroke-width="2"/><text y="-28" font-size="12" text-anchor="middle" fill="#fff" font-weight="bold">N</text></svg><div class="fk-say" style="flex:1;margin:0">${esc(s.clue)}</div></div>` +
          `<p>Four places she hides:</p><ul class="fk-got">${s.places.map((p) => `<li>${p.looked ? '✕ ' : '• '}behind ${esc(p.name)}${p.looked ? ' (not there)' : ''}</li>`).join('')}</ul><p class="fk-kind">Stand by Posy, turn the right way, and walk. The round compass at the top of the screen shows north.</p>` + button('Off I go', 'go', 'data-fk="close"');
      },
      lamps(s) {
        held.lit = held.lit || s.worth.map(() => false);
        return `<p class="fk-want">Number ${s.n + 1} of ${s.of}<b>${s.number}</b></p><div class="fk-lamps">${s.worth.map((w, k) => `<button class="fk-lamp${held.lit[k] ? ' lit' : ''}" data-fk="lamp" data-k="${k}" aria-pressed="${held.lit[k]}" aria-label="The lamp worth ${w}, ${held.lit[k] ? 'lit' : 'not lit'}"><i>🏮</i><b>${w}</b></button>`).join('')}</div>` + button('Send it', 'go', 'data-fk="lamps"');
      },
      hear(s) { return `<ul class="fk-got">${s.who.map((w) => `<li>${w.heard ? '✓' : '•'} <b>${esc(w.name)}</b>${w.note ? `: ${esc(w.note)}` : ''}</li>`).join('')}</ul>` + button('Go and ask them', 'go', 'data-fk="town"'); },
      sides(s) { return s.who.map((w) => (w.heard ? `<div class="fk-say"><b>${esc(w.name.replace(/^(Hear|Look at) /, '').replace(/^the/, 'The'))}:</b> ${esc(w.line)}</div>` : `<button class="fk-pick" data-fk="side" data-who="${w.id}">${esc(w.name)}</button>`)).join('') + (s.who.every((w) => w.heard) ? button('I am ready to judge', 'go', 'data-fk="on"') : ''); },
      deduce(s) { return `<ul class="fk-notes">${s.notes.map((n) => `<li>${esc(n)}</li>`).join('')}</ul>` + s.places.map((p) => `<button class="fk-pick" data-fk="place" data-place="${p.id}">${esc(p.name)}</button>`).join(''); },
      tell(s) { return s.lines.map((l) => `<p>${esc(l)}</p>`).join('') + button('Go on', 'go', 'data-fk="on"'); },
      tally(s) {
        const marks = (n) => '<s>||||</s> '.repeat(Math.floor(n / 5)) + '|'.repeat(n % 5);
        return `<table class="fk-tally">${s.places.map((p) => `<tr><td>${esc(p.name)}</td><td aria-label="${p.n}">${marks(p.n)}</td></tr>`).join('')}</table>` + s.places.map((p) => `<button class="fk-pick" data-fk="place" data-place="${p.id}">Stand at ${esc(p.name.replace(/^The/, 'the'))}</button>`).join('');
      },
      choose(s) { return s.options.map((o) => `<button class="fk-pick" data-fk="choose" data-pick="${o.id}">${esc(o.label)}${o.cost ? `<small>Costs ${o.cost}${sym}</small>` : ''}${o.odds ? `<small>A test of ${esc(D.raw.townsfolk.growth.stats[o.odds.stat].name.toLowerCase())}: ${esc(chance(o.odds))}</small>` : ''}</button>`).join(''); },
      /* a part of the abandoned castle (docs/js/clockwork.js): done there, and it counts by itself. Only where no castle can stand are the puzzles opened from here. */
      clock(s) {
        const there = !page.clockStands || page.clockStands();
        if (!there) return `<p class="fk-kind">${esc(D.raw.clockwork.words.sheetOnly)}</p>` + button({ gate: 'Go in', beam: 'Try the beam', door: 'Try the gears', bird: 'Look at the perch' }[s.part], 'go', `data-fk="clock" data-part="${s.part}"`);
        if (s.part !== 'gate') return `<p class="fk-kind">Do it there, in the castle. It counts as soon as it is done.</p>` + button('Off to the castle', 'go', 'data-fk="close"');
        return (held.way ? `<div class="fk-say">${esc(page.clockWay())}</div>` : '') + `<p class="fk-kind">It counts as soon as you walk in under the gate.</p><div class="fk-row">${held.way ? '' : '<button data-fk="way">Ask Wick where his horse stops</button>'}<button class="go" data-fk="close">Off to look</button></div>`;
      },
      go(s) { return s.there ? button('Hand it over', 'go', 'data-fk="on"') : `<p class="fk-kind">It is done by itself the moment you arrive.</p>` + button('Open the hero sheet', 'go', 'data-fk="hero"'); },
      back(s) { return s.there ? button('I am back', 'go', 'data-fk="on"') : button('Open the hero sheet', 'go', 'data-fk="hero"'); },
      beast(s) {
        const m = s.monster, f = s.fight;
        if (s.on) return button('Back to the fight', 'go', 'data-fk="battle"');
        return `<div class="fk-foe"><span><b>${esc(m.name)}</b>: health ${m.health}, strength ${m.strength}</span><span><b>You</b>: health ${f.hero.health}, strength ${f.hero.strength}</span></div>` +
          `<button class="fk-pick" data-fk="beast" data-how="fight"${s.tired ? ' disabled' : ''}>${esc(f.label)}<small>${esc(f.note)}</small></button><button class="fk-pick" data-fk="beast" data-how="drive"${s.tired || !s.drive.can ? ' disabled' : ''}>${esc(s.drive.label)}<small>${esc(s.drive.note)} A test of ${esc(D.raw.townsfolk.growth.stats[s.drive.odds.stat].name.toLowerCase())}: ${esc(chance(s.drive.odds))}</small></button>` + (s.tired ? '<p class="fk-say none">You have tried once today. Try again tomorrow.</p>' : '');
      },
    };

    function step(v, p, job) {
      const s = v.hand.step, steps = Array.from({ length: v.hand.of }, (x, n) => `<i class="${n < v.hand.index ? 'did' : n === v.hand.index ? 'now' : ''}"></i>`).join('');
      const k = `${job.id}:${v.hand.index}:${s.n || 0}`;
      if (key !== k) { key = k; held = {}; }
      return `<h3 style="margin:0 0 4px">${esc(job.name)}</h3><div class="fk-steps" aria-label="Step ${v.hand.index + 1} of ${v.hand.of}">${steps}</div>` +
        (s.said && !s.on ? `<div class="fk-say">${esc(s.said)}</div>` : v.hand.index === 0 && !s.tries && !s.trips && !(s.weighed || []).length ? `<div class="fk-say">${esc(job.yes)}</div>` : '') +
        (s.help && s.help !== s.said ? `<div class="fk-help"><b>A hint</b>${esc(s.help)}</div>` : '') +
        (s.ask && s.kind !== 'look' ? `<p class="fk-ask">${esc(s.ask)}</p>` : '') + DRAW[s.kind](s) +
        (s.on ? '' : `<div class="fk-row"><button data-fk="drop" style="flex:0 1 auto;font-size:13px;opacity:.85">${held.sure ? 'Really give it up?' : 'Give this job up'}</button></div>`);
    }

    /* ------------------------------------------------------------ paid */

    function paid(v) {
      const L = v.last, job = F.jobOf(L.job), p = person(v, job.giver), got = [];
      if (L.coin) got.push(`<li>🪙 <b>${L.coin > 0 ? L.coin : -L.coin}${sym}</b> ${L.coin > 0 ? 'for your purse' : 'spent from your purse'}</li>`);
      for (const g of goods(L.goods)) got.push(`<li>📦 <b>${esc(g)}</b></li>`);
      got.push(`<li>⭐ <b>${L.deeds} deed${L.deeds === 1 ? '' : 's'}</b> towards your hero's next level${L.level ? `: now level ${L.level}!` : ''}</li>`);
      const k = v.growth.kinds.find((x) => x.id === L.kind);
      if (k) got.push(`<li>${k.sign} <b>A mark for ${esc(k.name.toLowerCase())}</b>${L.rises.length ? '' : k.next ? `: ${k.next - k.marks} more and your ${esc(k.statName.toLowerCase())} grows` : ''}</li>`);
      for (const r of L.rises) got.push(`<li>🌱 <b>${esc(r)}</b></li>`);
      if (L.points) got.push(`<li>✨ <b>${L.points} free point${L.points === 1 ? '' : 's'}</b> to spend on any trait you like</li>`);
      return top(p.name, job.name, face(p)) + (L.said ? `<p>${esc(L.said)}</p>` : '') + `<div class="fk-say">${esc(job.after)}${L.best ? ` ${esc(job.bestPay.words)}` : ''}</div><ul class="fk-got">${got.join('')}</ul>` +
        (job.learn ? `<div class="fk-learn"><b>What you just used</b>${esc(job.learn.term)}</div>` : '') +
        `<div class="fk-row">${v.growth.points ? '<button data-fk="grow">Spend a point</button>' : ''}<button class="go" data-fk="close">Done</button></div>`;
    }

    /* ------------------------------------------------------------ growing */

    function grow(v) {
      const g = v.growth, t = page.table(), h = t.seats[page.me()].hero;
      return top(`${h.name} is growing`, `Level ${g.level}`, '', true) +
        `<div class="fk-h" style="margin-top:4px">By what you do</div>` +
        g.kinds.map((k) => { const need = k.next ? k.next - k.from : 0, have = k.marks - k.from; return `<div class="fk-grow"><b aria-hidden="true">${k.sign}</b><span><b>${esc(k.name)}</b> grow${/s$/.test(k.name) ? '' : 's'} ${esc(k.statName.toLowerCase())}</span>${k.next ? `<span class="fk-pips" role="img" aria-label="${have} of ${need}">${Array.from({ length: need }, (x, n) => `<i class="${n < have ? 'on' : ''}"></i>`).join('')}</span>` : '<span>full grown</span>'}<small>${k.next ? `${need - have} more for ${esc(k.statName.toLowerCase())} +${k.by}` : ''}${k.rises ? `${k.next ? '. ' : ''}Grown ${k.rises} time${k.rises === 1 ? '' : 's'} so far` : ''}</small></div>`; }).join('') +
        `<div class="fk-h">By what you choose</div><p class="fk-say">${g.points ? `You have <b>${g.points} free point${g.points === 1 ? '' : 's'}</b>. The next trait you raise costs ${g.cost}.` : `No free points just now. Danger and the long story earn them. The next trait you raise will cost ${g.cost}.`}</p>` +
        g.stats.map((s) => `<div class="fk-stat"><span><b>${esc(s.name)}</b><small>${esc(s.does)}${s.grown ? ` Grown by ${s.grown} here.` : ''}</small></span><output>${s.now}</output><button data-fk="spend" data-stat="${s.id}"${s.can ? ' class="go"' : ' disabled'} aria-label="Raise ${esc(s.name)} by ${s.by}">+${s.by}</button></div>`).join('') +
        `<p class="fk-kind">What jobs grow lasts for this game. The deeds count towards your hero's level, which lasts for every game.</p>`;
    }

    /* ------------------------------------------------------------ the sheet */

    function html() {
      const v = view();
      if (!v) return `<div class="fk-sheet" role="dialog" aria-label="Townsfolk">${top('Townsfolk')}<p>${esc(D.raw.townsfolk.words.table)}</p></div>`;
      if (at.view === 'paid' && !v.last) at = { view: 'town' };
      return `<div class="fk-sheet" role="dialog" aria-label="Townsfolk">${{ town, talk, grow, paid }[at.view](v)}</div>`;
    }

    /** A move, and what the sheet shows after it: the same step with what was said, the next, or what it paid. */
    function move(a) {
      const before = view(), was = before && before.last && `${before.last.job}:${before.last.round}`, hand = before && before.hand;
      const ok = page.act({ kind: 'folk', ...a });
      const v = view();
      if (v && v.last && `${v.last.job}:${v.last.round}` !== was && hand) at = { view: 'paid' };
      draw();
      const sheet = dim.querySelector('.fk-sheet'); if (sheet && v && hand && v.hand && (v.hand.index !== hand.index || ok === false)) sheet.scrollTop = 0;
      return ok;
    }

    const PRESS = {
      close: () => close(),
      town: () => { heardNow = null; go({ view: 'town' }); },
      grow: () => go({ view: 'grow' }),
      talk: (b) => talkTo(b.who),
      no: () => { at.no = true; draw(); },
      again: () => { at.no = false; draw(); },
      take: (b) => move({ do: 'take', job: b.job }),
      drop: () => { if (!held.sure) { held.sure = true; draw(); return; } move({ do: 'drop' }); go({ view: 'town' }); },
      less: () => { const s = view().hand.step; held.n = Math.max(s.from, held.n - 1); draw(); },
      more: () => { const s = view().hand.step; held.n = Math.min(s.to, held.n + 1); draw(); },
      number: () => move({ do: 'step', n: held.n }),
      sack: (b) => { const k = Number(b.k); if (held.point) held.pick = k; else { const was = held.on[k]; if (!was) held.on[k] = 'l'; else if (was === 'l') held.on[k] = 'r'; else delete held.on[k]; } draw(); },
      point: () => { held.point = !held.point; held.pick = undefined; held.on = {}; draw(); },
      weigh: () => { const side = (x) => Object.keys(held.on).filter((k) => held.on[k] === x).map(Number); const left = side('l'), right = side('r'); if (left.length === right.length) held.on = {}; move({ do: 'step', left, right }); },
      'pick-sack': () => { const pick = held.pick; held = {}; move({ do: 'step', pick }); },
      load: (b) => { held.w = held.w === b.w ? null : b.w; draw(); },
      row: () => { const w = held.w || null; held.w = null; move({ do: 'step', with: w }); },
      cell: (b) => move({ do: 'step', cell: b.cell }),
      lamp: (b) => { held.lit[b.k] = !held.lit[b.k]; draw(); },
      lamps: () => move({ do: 'step', lit: held.lit.slice() }),
      side: (b) => move({ do: 'step', who: b.who }),
      on: () => move({ do: 'step' }),
      place: (b) => move({ do: 'step', place: b.place }),
      choose: (b) => move({ do: 'step', pick: b.pick }),
      hear: (b) => hear(b.who),
      'back-to-job': () => { heardNow = null; const v = view(); talkTo(v.hand ? v.hand.job.giver : at.who); },
      beast: (b) => { const ok = move({ do: 'step', how: b.how }); if (ok && b.how === 'fight' && page.openBattle) { close(); page.openBattle(); } },
      battle: () => { close(); if (page.openBattle) page.openBattle(); },
      way: () => { held.way = true; draw(); },
      clock: (b) => { close(); if (page.openClock) page.openClock(b.part); },
      hero: () => { close(); if (page.openHero) page.openHero(); },
      spend: (b) => move({ do: 'grow', stat: b.stat }),
    };

    function hear(id) {
      const w = F.hearing(page.table(), page.me(), id);
      if (!w) return draw();
      const ok = page.act({ kind: 'folk', do: 'step', who: id }), v = view();
      if (ok === false) return draw();
      heardNow = { who: id, line: w.line, note: w.note, more: !!(v && v.hand && v.hand.step.kind === 'hear') };
      return go({ view: 'talk', who: id });
    }

    function wire() {
      dim.querySelectorAll('[data-fk]').forEach((b) => { b.onclick = () => { if (b.disabled) return; if (b.dataset.fk !== 'drop') held.sure = false; PRESS[b.dataset.fk](b.dataset); }; });
    }
    /** Draws the sheet again where it is, and keeps a keyboard on the button it was on. */
    function draw() {
      if (!at) return;
      const sheet = dim.querySelector('.fk-sheet'), y = sheet ? sheet.scrollTop : 0, f = doc.activeElement, was = f && dim.contains(f) && f.dataset ? JSON.stringify(f.dataset) : null;
      dim.innerHTML = html(); wire(); dim.style.display = 'flex';
      const now = dim.querySelector('.fk-sheet'); if (now) now.scrollTop = y;
      if (was) { const b = [...dim.querySelectorAll('[data-fk]')].find((x) => JSON.stringify(x.dataset) === was); if (b && b.focus) b.focus(); }
    }
    function go(to) { at = to; draw(); const s = dim.querySelector('.fk-sheet'); if (s) s.scrollTop = 0; }
    function start(to) { const was = isOpen(); if (!was && page.onOpen) page.onOpen(); heardNow = was ? heardNow : null; go(to); if (!was && global.Looks && global.Looks.sound) global.Looks.sound('open'); }
    const open = () => start({ view: 'town' });
    const talkTo = (who) => start({ view: 'talk', who });
    /** Looking in a hiding place in the town itself: the same move as the button on the sheet. */
    const look = (place) => { const v = view(); if (!v || !v.hand) return; start({ view: 'talk', who: v.hand.job.giver }); move({ do: 'step', place }); };
    const growth = () => start({ view: 'grow' });
    function close() { at = null; heardNow = null; dim.style.display = 'none'; dim.innerHTML = ''; }
    function isOpen() { return !!at; }
    /* the page's clock calls this four times a second: the sheet is written again only when the table has moved */
    let seen = '';
    function refresh() { if (!at) { seen = ''; return; } const v = view(), now = v ? JSON.stringify([v.hand, v.growth, v.away, v.today]) : ''; if (now !== seen) { seen = now; draw(); } }

    /** What the bar's button says: a sign for free points, a job in hand or somebody with a job. */
    function badge() {
      const v = view(); if (!v) return null;
      const n = v.growth.points, hand = v.hand;
      return { n: n && !hand ? '✨' : hand ? '…' : '', title: hand ? `On a job for ${person(v, hand.job.giver).name}: ${hand.job.name}` : n ? `${n} free point${n === 1 ? '' : 's'} to spend on your hero` : 'The people in your town, and the jobs they have' };
    }

    return { open, talk: talkTo, growth, look, close, isOpen, refresh, badge, html: () => (at ? dim.innerHTML : '') };
  }

  global.FolkSheet = { mount, FACES };
})(typeof window !== 'undefined' ? window : this);
