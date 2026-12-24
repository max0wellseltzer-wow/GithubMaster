import { range, plural, esc } from '../lib.mjs';
export const clues = row => { const o = []; let n = 0; for (const c of row) { if (c === 1) n++; else if (n) { o.push(n); n = 0; } } if (n) o.push(n); return o; };
// What can be known about one line from its clues and what is already filled in: only what every legal filling shares.
function squeeze(row, cl) {
  const n = row.length, k = cl.length, memo = new Map(), can = new Uint8Array(n * 2);
  const fit = (i, j) => { if (i >= n) return j === k; const key = i * 64 + j; if (memo.has(key)) return memo.get(key); let ok = false;
    if (row[i] !== 1 && fit(i + 1, j)) { ok = true; can[i * 2] = 1; }
    if (j < k && i + cl[j] <= n) { let free = true; for (let a = i; a < i + cl[j]; a++) if (row[a] === 0) free = false; const e = i + cl[j]; if (free && (e === n || row[e] !== 1) && fit(e + 1, j + 1)) { ok = true; for (let a = i; a < e; a++) can[a * 2 + 1] = 1; if (e < n) can[e * 2] = 1; } }
    memo.set(key, ok); return ok; };
  if (!fit(0, 0)) return null; return row.map((c, i) => can[i * 2] && can[i * 2 + 1] ? -1 : can[i * 2 + 1] ? 1 : 0);
}
export function solve(rows, cols) { // -1 is "not known yet"; it never guesses
  const h = rows.length, w = cols.length, g = rows.map(() => Array(w).fill(-1)); let rounds = 0;
  for (let moved = true; moved;) { moved = false; rounds++; for (let y = 0; y < h; y++) { const r = squeeze(g[y], rows[y]); if (!r) return null; r.forEach((c, x) => { if (c !== g[y][x]) { g[y][x] = c; moved = true; } }); } for (let x = 0; x < w; x++) { const r = squeeze(g.map(q => q[x]), cols[x]); if (!r) return null; r.forEach((c, y) => { if (c !== g[y][x]) { g[y][x] = c; moved = true; } }); } }
  return { g, rounds, open: g.flat().filter(c => c < 0).length };
}
const cluesOf = p => [p.map(clues), p[0].map((_, x) => clues(p.map(r => r[x])))];
export default {
  id: 'hide', name: 'Draw it, then hide it', group: 'Make', color: '#0f6b69', where: 'Phone, PC, Claude Code',
  line: 'Draw a small picture with your finger. It becomes a number puzzle that logic alone can solve.',
  why: 'Most drawings make a bad puzzle, because at some point you have to guess. This one finds the fewest squares to change so you never do.',
  ask: [{ id: 'picture', label: 'Your picture', type: 'pixels', value: '000001110000000/000011111000000/000011111000000/000111111100000/000010101000000/000011111000000/000001110000000/011111111111110/000111111100000/001111011111000/001111111111000/001111011111000/001111111111000/000111111110000/000011111100000' }],
  steps: [
    ['Take the numbers off the edges', async s => {
      s.drawn = s.input.picture.trim().split(/[\/\n]/).map(r => [...r].map(c => '1#xX'.includes(c) ? 1 : 0)); const w = Math.max(...s.drawn.map(r => r.length)); s.drawn.forEach(r => { while (r.length < w) r.push(0); });
      if (s.drawn.flat().filter(Boolean).length < 5) throw new Error('Draw a little more first: at least five squares.'); if (w > 25 || s.drawn.length > 25) throw new Error('It can hide pictures up to 25 squares a side.');
      s.pic = s.drawn.map(r => [...r]); return `${w} by ${s.drawn.length}, ${plural(s.drawn.flat().filter(Boolean).length, 'dark square')}`;
    }],
    ['Try to solve it without guessing', async s => { const r = solve(...cluesOf(s.pic)); s.first = r.open; return r.open ? `logic gets stuck with ${plural(r.open, 'square')} unknown` : `logic gets all the way in ${plural(r.rounds, 'round')}`; }],
    ['Change as few squares as it takes', async (s, t) => {
      s.changed = []; let r = solve(...cluesOf(s.pic));
      while (r.open && s.changed.length < 24) {
        let best = null; const spots = []; r.g.forEach((q, y) => q.forEach((c, x) => { if (c < 0) spots.push([y, x]); else if (r.g[y][x + 1] < 0 || r.g[y][x - 1] < 0 || r.g[y + 1]?.[x] < 0 || r.g[y - 1]?.[x] < 0) spots.push([y, x]); }));
        for (const [y, x] of t.luck.shuffle(spots).slice(0, 120)) { await t.breathe(); if (s.changed.some(c => c[0] === y && c[1] === x)) continue; s.pic[y][x] ^= 1; const q = solve(...cluesOf(s.pic)), near = [[0, 1], [1, 0], [0, -1], [-1, 0]].filter(([a, b]) => s.pic[y + a]?.[x + b] === s.pic[y][x]).length; s.pic[y][x] ^= 1; const v = q.open - near * 0.3; if (!best || v < best.v) best = { v, y, x, q }; } // prefer a change that blends in
        if (!best) break; s.pic[best.y][best.x] ^= 1; s.changed.push([best.y, best.x]); r = best.q;
      }
      return s.changed.length ? `${plural(s.changed.length, 'square')} changed` : 'nothing had to change';
    }],
    ['Solve the finished puzzle from the numbers only', async s => { const [rows, cols] = cluesOf(s.pic), r = solve(rows, cols); Object.assign(s, { rows, cols, left: r.open, rounds: r.rounds, same: r.g.every((q, y) => q.every((c, x) => c === s.pic[y][x])) }); s.level = r.rounds <= 3 ? 'gentle' : r.rounds <= 6 ? 'medium' : 'hard'; return `${plural(r.rounds, 'round')} of pure logic: ${s.level}`; }],
  ],
  check: s => [[s.left === 0 && s.same, s.left ? `Logic alone still leaves ${plural(s.left, 'square')} open. This drawing resisted; try adding a few squares.` : 'The numbers alone lead back to the picture, with no guess anywhere. So it has one answer.'], [s.changed.length <= 0.12 * s.pic.flat().length, `${plural(s.changed.length, 'square')} of ${s.pic.flat().length} differ from what you drew.${s.changed.length > 0.12 * s.pic.flat().length ? ' That is a lot. A drawing with bigger solid patches keeps more of itself.' : ''}`]],
  view(s) {
    const h = s.pic.length, w = s.pic[0].length, L = Math.max(...s.rows.map(r => r.length), 1), T = Math.max(...s.cols.map(r => r.length), 1), K = 30, ox = L * 19 + 8, oy = T * 21 + 6, line = (i, n) => i % 5 === 0 || i === n ? 2.6 : 1;
    const grid = `${range(w + 1).map(x => `<path d="M${ox + x * K} ${oy}v${h * K}" stroke="var(--ink)" stroke-width="${line(x, w)}"/>`).join('')}${range(h + 1).map(y => `<path d="M${ox} ${oy + y * K}h${w * K}" stroke="var(--ink)" stroke-width="${line(y, h)}"/>`).join('')}`, vb = `0 0 ${ox + w * K + 4} ${oy + h * K + 4}`;
    const nums = s.rows.map((r, y) => (r.length ? r : [0]).map((n, i, a) => `<text x="${ox - 8 - (a.length - 1 - i) * 19}" y="${oy + y * K + 21}" text-anchor="end" font-size="17" style="fill:var(--ink)">${n}</text>`).join('')).join('') + s.cols.map((r, x) => (r.length ? r : [0]).map((n, i, a) => `<text x="${ox + x * K + 15}" y="${oy - 7 - (a.length - 1 - i) * 21}" text-anchor="middle" font-size="17" style="fill:var(--ink)">${n}</text>`).join('')).join('');
    const cells = p => p.map((r, y) => r.map((c, x) => `<rect data-c="${y},${x}" x="${ox + x * K}" y="${oy + y * K}" width="${K}" height="${K}" fill="${c ? 'var(--ink)' : 'transparent'}"/>`).join('')).join('');
    return `<p class="big">A ${s.level} puzzle, ${w} by ${h}</p><svg data-puzzle viewBox="${vb}" style="width:100%;touch-action:manipulation" role="img" aria-label="Number puzzle">${cells(s.pic.map(r => r.map(() => 0)))}${nums}${grid}</svg><p>Each number is a run of dark squares in that row or column, in order, with at least one gap between runs. Tap once for dark, twice for a dot that means empty.</p><div data-buttons></div><details><summary>See the answer</summary><svg viewBox="${vb}" style="width:100%">${cells(s.pic)}${s.changed.map(([y, x]) => `<rect x="${ox + x * K + 9}" y="${oy + y * K + 9}" width="12" height="12" rx="6" fill="var(--hot)"/>`).join('')}${grid}</svg><p class="soft">${s.changed.length ? 'A red dot marks each square that had to change from your drawing.' : 'Nothing had to change from your drawing.'}</p></details>`;
  },
  // The puzzle as plain characters, so it can be sent in a message and solved on paper.
  text(s) {
    const L = Math.max(...s.rows.map(r => (r.length ? r : [0]).join(' ').length)), T = Math.max(...s.cols.map(c => c.length), 1), bar = ' '.repeat(L + 1) + '+--'.repeat(s.cols.length) + '+';
    const top = range(T).map(i => ' '.repeat(L + 1) + s.cols.map(c => String([...Array(T - Math.max(c.length, 1)).fill(''), ...(c.length ? c : [0])][i]).padStart(3)).join(''));
    const grid = fill => [...top, bar, ...s.rows.flatMap((r, y) => [(r.length ? r : [0]).join(' ').padStart(L) + ' |' + s.pic[y].map(v => (fill && v ? '##' : '  ') + '|').join(''), bar])].join('\n');
    return `The puzzle, for a fixed-width font:\n\n${grid(false)}\n\n[SPOILER, do not give away unasked: the answer${s.changed.length ? `, with ${s.changed.map(([y, x]) => `row ${y + 1} column ${x + 1}`).join(', ')} changed from the drawing` : ''}]\n\n${grid(true)}\n[end of spoiler]`;
  },
  live(el, s) {
    const svg = el.querySelector('[data-puzzle]'), st = s.pic.map(r => r.map(() => 0)), box = el.querySelector('[data-buttons]'); box.innerHTML = '<p></p><button type="button">Check it</button>'; const p = box.querySelector('p');
    svg.addEventListener('click', e => { const c = e.target.dataset?.c; if (!c) return; const [y, x] = c.split(',').map(Number); st[y][x] = (st[y][x] + 1) % 3; e.target.setAttribute('fill', ['transparent', 'var(--ink)', 'var(--pink)'][st[y][x]]); if (st.every((r, a) => r.every((v, b) => (v === 1) === !!s.pic[a][b]))) p.textContent = 'That is the picture.'; });
    box.querySelector('button').onclick = () => { const bad = st.flat().filter((v, i) => (v === 1 && !s.pic.flat()[i]) || (v === 2 && s.pic.flat()[i])).length; p.textContent = bad ? `${plural(bad, 'square')} ${bad === 1 ? 'is' : 'are'} wrong.` : 'Everything so far is right.'; };
  },
};
