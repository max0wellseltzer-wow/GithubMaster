import { esc, plural, range } from '../lib.mjs';
// Card tricks that work by themselves. The helper secretly thinks of a number (k) and has a name (its length is n).
// Position 0 is the top card. Each move says what the packet does, so the whole trick can be tried with real cards.
const turnTop = (c, m) => [...c.slice(0, m).reverse(), ...c.slice(m)], under = (c, m) => { m %= c.length; return [...c.slice(m), ...c.slice(0, m)]; }, dealDrop = (c, m) => [...c.slice(m), ...c.slice(0, m).reverse()];
const WORDS = ['magic', 'secret', 'wish', 'snow', 'winter', 'midnight', 'star', 'lucky', 'mystery'];
const MOVES = {
  dealK: { uses: 'k', go: (c, v) => dealDrop(c, v.k), say: 'Think of your number again. Deal that many cards into a pile, one on top of the other, then put the rest of the packet on top and pick it all up.' },
  underK: { uses: 'k', go: (c, v) => under(c, v.k), say: 'Quietly move as many cards as your number from the top to the bottom, one at a time. Don’t let me hear.' },
  turnK: { uses: 'k', go: (c, v) => turnTop(c, v.k), say: 'Deal as many cards as your number into a pile, then put that pile back on top.' },
  dealN: { uses: 'n', go: (c, v) => { const m = Math.min(v.n, c.length); return dealDrop(c, m); }, say: 'Spell your first name, dealing one card into a pile for each letter. If you run out of cards, stop there. Put any that are left over on top of the pile, and pick it all up.' },
  underN: { uses: 'n', go: (c, v) => under(c, v.n), say: 'Spell your first name, moving one card from top to bottom for each letter.' },
  dealW: { uses: 'w', go: (c, v) => dealDrop(c, v.w.length), say: w => `Spell the word ${w.toUpperCase()}, dealing one card into a pile for each letter. Put the rest on top of the pile, and pick it all up.` },
  underW: { uses: 'w', go: (c, v) => under(c, v.w.length), say: w => `Spell the word ${w.toUpperCase()}, moving one card from top to bottom for each letter.` },
  all: { uses: '', go: c => [...c].reverse(), say: 'Deal all the cards into one pile, one on top of the other, and pick it up.' },
};
const lastLeft = c => { c = [...c]; while (c.length > 1) { c.push(c.shift()); c.shift(); } return c[0]; };
const FIN = { duck: { go: lastLeft, say: 'Put the top card on the bottom, and the next one on the table. One under, one down. Keep going until you hold a single card. Don’t look at it yet.', last: 'Name your card out loud. Now turn over the one you’re holding.' }, top: { go: c => c[0], say: 'Put your hand flat on the top card.', last: 'Name your card out loud. Now turn that one over.' }, bottom: { go: c => c.at(-1), say: 'Hold the packet between your hands, still face down.', last: 'Name your card out loud. Now turn the whole packet over.' } };
const works = (tr, ks = range(tr.max).map(i => i + 1), ns = range(14).map(i => i + 2)) => { for (const k of ks) for (const n of ns) { let c = range(tr.size), v = { k, n, w: tr.word }; const chosen = tr.from === 'top' ? k - 1 : tr.size - k; for (const m of tr.moves) c = MOVES[m].go(c, v); if (FIN[tr.fin].go(c) !== chosen) return false; } return true; };
// After which step is the card always in the same place, whatever they chose?
const lock = tr => { for (let i = 0; i < tr.moves.length; i++) { const spots = new Set(); for (let k = 1; k <= tr.max; k++) for (let n = 2; n <= 15; n++) { let c = range(tr.size); for (const m of tr.moves.slice(0, i + 1)) c = MOVES[m].go(c, { k, n, w: tr.word }); spots.add(c.indexOf(tr.from === 'top' ? k - 1 : tr.size - k)); } if (spots.size === 1) return { step: i + 3, spot: [...spots][0] + 1, late: (i + 1) / tr.moves.length }; } return null; };
const SUITS = ['♠', '♥', '♣', '♦'], FACE = ['A', '2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K'];
export default {
  id: 'trick', name: 'The trick that can’t fail', group: 'Play', color: '#0f6b69', where: 'Phone, PC, Claude Code, and then a table with real cards',
  line: 'It invents a card trick that works every time by itself, proves it, and writes your script.',
  why: 'Your friend makes free choices you never learn, and the card still comes out. The secret is arithmetic, not hands.',
  ask: [{ id: 'who', label: 'Who will you do it for?', value: 'the family', max: 30 }],
  steps: [
    ['Dream up tricks until enough of them work', async (s, t) => {
      const L = t.luck, good = []; s.dreamed = 0; const names = Object.keys(MOVES);
      while (good.length < 220 && s.dreamed < 900000) {
        s.dreamed++; if (s.dreamed % 2000 === 0) await t.breathe(); const size = 8 + L.int(6), word = L.pick(WORDS); if (word.length >= size) continue; const tr = { size, max: Math.min(6, size - 3), from: L.pick(['top', 'bottom']), word, moves: range(2 + L.int(4)).map(() => L.pick(names)), fin: L.pick(['duck', 'duck', 'top', 'bottom']) };
        if (!tr.moves.some(m => MOVES[m].uses === 'k') || tr.moves.some((m, i) => m === tr.moves[i - 1] && m === 'all')) continue; if (!works(tr, [1, 2, tr.max], [3, 6]) || !works(tr)) continue; good.push(tr);
      }
      t.tmp.good = good; if (!good.length) throw new Error('Nothing worked this time. Roll again.'); return `${s.dreamed.toLocaleString('en-US')} dreamed up, ${good.length} never miss`;
    }],
    ['Keep the ones where no step is for show', async (s, t) => {
      // Take each step away in turn: if the trick still works, that step was padding.
      const lean = t.tmp.good.filter(tr => tr.moves.every((_, i) => !works({ ...tr, moves: tr.moves.filter((_, j) => j !== i) }))), pool = lean.length ? lean : t.tmp.good; s.lean = lean.length > 0;
      // Best when your friend can't tell where the card went: the choices should cancel late, not at once.
      const wonder = tr => (lock(tr)?.late ?? 1) * 7 + new Set(tr.moves.map(m => MOVES[m].uses)).size * 2 + (tr.moves.some(m => MOVES[m].uses === 'n') ? 4 : 0) + (tr.fin === 'duck' ? 2 : 0) + Math.min(4, tr.moves.length) - (tr.moves.some((m, i) => MOVES[m].uses === 'k' && MOVES[tr.moves[i - 1]]?.uses === 'k') ? 2 : 0);
      pool.sort((a, b) => wonder(b) - wonder(a)); s.trick = pool[0]; return `${lean.length} left; picked the one that hides the most`;
    }],
    ['Act it out card by card, every possible way', async s => {
      const tr = s.trick; s.ways = s.hits = 0; for (let k = 1; k <= tr.max; k++) for (let n = 2; n <= 15; n++) { let c = range(tr.size).map(i => FACE[(i * 5 + 2) % 13] + SUITS[i % 4]); const chosen = tr.from === 'top' ? c[k - 1] : c[tr.size - k]; for (const m of tr.moves) c = MOVES[m].go(c, { k, n, w: tr.word }); s.ways++; if (FIN[tr.fin].go(c) === chosen) s.hits++; else (s.miss ??= []).push([k, n]); }
      s.locked = lock(tr);
      s.usesName = tr.moves.some(m => MOVES[m].uses === 'n'); return `${s.hits} of ${s.ways} performances found the card`;
    }],
  ],
  check: s => [[s.hits === s.ways, `It works for every secret number from 1 to ${s.trick.max}${s.usesName ? ' and every name from 2 to 15 letters' : ''}: ${s.hits} of ${s.ways} tries.`], [s.lean, 'Leave out any one step and it stops working, so follow it exactly.']],
  view(s) {
    const tr = s.trick, step = m => { const x = MOVES[m].say; return typeof x === 'function' ? x(tr.word) : x; };
    return `<p class="big">A trick for ${esc(s.input.who)}</p><p>Take any ${tr.size} cards and hand them over. After that you never touch them. Turn your back if you like.</p><h3>Say this, one line at a time</h3><ol><li>“Shuffle them, and keep them face down from now on. Think of a number from 1 to ${tr.max}, and keep it secret.”</li><li>“Without changing the order, look at the card that many from the ${tr.from}, remember it, and leave it where it is.”</li>${tr.moves.map(m => `<li>“${step(m)}”</li>`).join('')}<li>“${FIN[tr.fin].say}”</li><li>“${FIN[tr.fin].last}” There it is.</li></ol>${s.usesName && tr.moves.filter(m => MOVES[m].uses === 'n').length > 1 ? '<p>They must spell the same name the same way each time.</p>' : ''}<p>What can spoil it: cards pushed off in a bunch instead of one at a time, or a step left out. Try it once on yourself first.</p><div data-try></div><details><summary>Why it works</summary><p>${s.locked ? `Your friend’s number puts the card somewhere you don’t know. Using the same number again undoes it: from line ${s.locked.step} on, the card is always number ${s.locked.spot} from the top, whatever they chose. The rest only walks it to the end.` : 'The choices keep moving the card until the very last step, which undoes them all at once.'}${s.usesName ? ' The name feels like a wild choice, but every length leaves the card where the trick needs it.' : ''}</p></details>`;
  },
  live(el, s) {
    const tr = s.trick, box = el.querySelector('[data-try]'), pick = { k: 3, n: 5 }; const row = (id, label, a, b) => `<label style="display:block;margin:10px 0">${label}: <b data-v="${id}">${pick[id]}</b><input data-r="${id}" type="range" min="${a}" max="${b}" value="${pick[id]}" style="display:block;width:100%"></label>`;
    box.innerHTML = `<h3>Rehearse it first</h3>${row('k', 'Secret number', 1, tr.max)}${s.usesName ? row('n', 'Letters in the name', 2, 12) : ''}<p data-o></p>`; const show = () => { const deck = range(tr.size).map(i => FACE[(i * 5 + 2) % 13] + SUITS[i % 4]); let c = [...deck]; const chosen = tr.from === 'top' ? c[pick.k - 1] : c[tr.size - pick.k]; const lines = [c.join(' ')]; for (const m of tr.moves) { c = MOVES[m].go(c, { ...pick, w: tr.word }); lines.push(c.join(' ')); } box.querySelector('[data-o]').innerHTML = `The card is <b>${chosen}</b>. From the top, step by step:<br>${lines.map(l => l.split(' ').map(x => x === chosen ? `<b style="color:var(--hot)">${x}</b>` : x).join(' ')).join('<br>')}<br>The card left at the end: <b style="color:var(--hot)">${FIN[tr.fin].go(c)}</b>`; };
    box.querySelectorAll('[data-r]').forEach(r => r.oninput = () => { pick[r.dataset.r] = Number(r.value); box.querySelector(`[data-v=${r.dataset.r}]`).textContent = r.value; show(); }); show();
  },
};
