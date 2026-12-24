import { az, LETTERS, range, plural, esc } from '../lib.mjs';
export default {
  id: 'maze', name: 'The maze that says it', group: 'Make', color: '#c9361d', where: 'Phone, PC, Claude Code',
  line: 'Type a word. It builds a maze with one way through, and walking it writes the word.',
  why: 'The secret is a tree: walk all the way around a tree and you have touched every part of it once and come home.',
  ask: [{ id: 'word', label: 'A word, up to 12 letters', value: 'MAX', max: 16 }],
  steps: [
    ['Draw the word in blocks', async s => {
      const w = [...az(s.input.word).toUpperCase()].filter(c => c !== ' '); if (w.length > 12) throw new Error('Twelve letters is the most it can hold.'); if (!w.length) throw new Error('It needs at least one letter or number.');
      const per = w.length <= 4 ? w.length : w.length <= 8 ? Math.ceil(w.length / 2) : 4, rows = []; for (let i = 0; i < w.length; i += per) rows.push(w.slice(i, i + per)); s.word = w.join('');
      const cw = per * 6 + 3, ch = rows.length * 9 + 3, on = new Uint8Array(cw * ch);
      rows.forEach((r, k) => { r.forEach((c, j) => LETTERS[c].forEach((bits, y) => [...bits].forEach((b, x) => { if (b === '1') on[(2 + j * 6 + x) + (1 + k * 9 + y) * cw] = 1; }))); for (let x = 1; x < cw - 1; x++) on[x + (8 + k * 9) * cw] = 1; if (k) for (let y = k * 9; y <= 8 + k * 9; y++) on[1 + y * cw] = 1; });
      Object.assign(s, { cw, ch, on: [...on] }); return `${plural(on.reduce((a, b) => a + b, 0), 'block')}, with a line under the word to hold it together`;
    }],
    ['Join every loose corner', async s => { // letters like X and M touch only at corners; add the fewest blocks that connect them
      const { cw, ch, on } = s; s.added = 0; const nb = i => [i % cw ? i - 1 : -1, i % cw < cw - 1 ? i + 1 : -1, i - cw, i + cw].filter(j => j >= 0 && j < cw * ch);
      for (;;) { const seen = new Set([on.indexOf(1)]), q = [...seen]; for (const i of q) for (const j of nb(i)) if (on[j] && !seen.has(j)) { seen.add(j); q.push(j); } if (seen.size === on.reduce((a, b) => a + b, 0)) break; const from = {}, w = [...seen]; w.forEach(i => from[i] = -1); let hit = -1; for (const i of w) { for (const j of nb(i)) if (!(j in from) && j % cw && j % cw < cw - 1 && j >= cw && j < cw * (ch - 1)) { from[j] = i; w.push(j); if (on[j]) { hit = j; break; } } if (hit >= 0) break; } for (let i = from[hit]; i >= 0 && !on[i]; i = from[i]) { on[i] = 1; s.added++; } }
      return `${plural(s.added, 'block')} added so the word is one piece`;
    }],
    ['Walk all the way around it', async (s, t) => {
      // A tree through the blocks; its outline, on a grid twice as fine, is one closed walk that covers every block.
      const { cw, ch, on } = s, W = cw * 2, H = ch * 2, link = new Set(), root = on.lastIndexOf(1), seen = new Set([root]), st = [root], k = (a, b) => a < b ? `${a},${b}` : `${b},${a}`;
      while (st.length) { const i = st.at(-1), o = t.luck.shuffle([i % cw ? i - 1 : -1, (i + 1) % cw ? i + 1 : -1, i - cw, i + cw]).find(j => j >= 0 && on[j] && !seen.has(j)); if (o === undefined) { st.pop(); continue; } seen.add(o); link.add(k(i, o)); st.push(o); }
      const joined = (x, y, dx, dy) => { const a = (x >> 1) + (y >> 1) * cw, X = x + dx, Y = y + dy, b = (X >> 1) + (Y >> 1) * cw; if (X < 0 || Y < 0 || X >= W || Y >= H || !on[a] || !on[b]) return false; if (a === b) { const side = dx ? (y & 1 ? a + cw : a - cw) : (x & 1 ? a + 1 : a - 1); return !link.has(k(a, side)); } return link.has(k(a, b)); };
      const sx = (root % cw) * 2 + 1, sy = ((root / cw) | 0) * 2 + 1, path = [sx + sy * W]; let x = sx, y = sy, px = -1, py = -1;
      for (;;) { const step = [[-1, 0], [0, -1], [1, 0], [0, 1]].find(([a, b]) => joined(x, y, a, b) && !(x + a === px && y + b === py)); px = x; py = y; x += step[0]; y += step[1]; if (x === sx && y === sy) break; path.push(x + y * W); if (path.length > W * H) throw new Error('The walk did not close.'); }
      Object.assign(s, { W, H, path }); return `${plural(path.length, 'step')} from the way in to the way out, which is the next door along`;
    }],
    ['Fill the rest with wrong turnings', async (s, t) => {
      const { W, H, path } = s, open = new Set(), inn = new Uint8Array(W * H), k = (a, b) => a < b ? `${a},${b}` : `${b},${a}`; path.forEach((c, i) => { inn[c] = 1; if (i) open.add(k(path[i - 1], c)); });
      const live = t.luck.shuffle(path); while (live.length) { const p = t.luck() < 0.7 ? live.length - 1 : t.luck.int(live.length), i = live[p], o = t.luck.shuffle([i % W ? i - 1 : -1, (i + 1) % W ? i + 1 : -1, i - W, i + W]).filter(j => j >= 0 && j < W * H && !inn[j]); if (!o.length) { live.splice(p, 1); continue; } inn[o[0]] = 1; open.add(k(i, o[0])); live.push(o[0]); }
      s.open = [...open]; return `${plural(W * H - path.length, 'false step')} around ${plural(path.length, 'true one')}`;
    }],
    ['Hand it to a solver that has not seen the word', async s => {
      const { W, H } = s, nb = Array.from({ length: W * H }, () => []); s.open.forEach(e => { const [a, b] = e.split(',').map(Number); nb[a].push(b); nb[b].push(a); }); const from = new Int32Array(W * H).fill(-2), a = s.path[0], b = s.path.at(-1), q = [a]; from[a] = -1; for (const i of q) for (const j of nb[i]) if (from[j] === -2) { from[j] = i; q.push(j); }
      const way = []; for (let i = b; i >= 0; i = from[i]) way.push(i); s.reached = q.length; s.same = way.length === s.path.length && way.reverse().every((c, i) => c === s.path[i]);
      const drew = new Uint8Array(s.cw * s.ch); way.forEach(c => drew[((c % W) >> 1) + (((c / W) | 0) >> 1) * s.cw] = 1); s.wrong = s.on.filter((v, i) => v !== drew[i]).length; return `it found a way through in ${plural(way.length, 'step')}`;
    }],
  ],
  check: s => [
    [s.reached === s.W * s.H && s.open.length === s.W * s.H - 1, 'There is exactly one way between any two spots, so only one way through.'],
    [s.same, 'The solver’s way is the walk that was planned.'],
    [s.wrong === 0, `Coloring in the solver’s steps gives ${s.word} back, block for block.`],
  ],
  view(s) {
    const { W, H } = s, K = Math.min(14, 700 / (W + 1)), open = new Set(s.open), o = K / 2; let d = '';
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = x + y * W; if (x < W - 1 && !open.has(`${i},${i + 1}`)) d += `M${(x + 1) * K} ${y * K}v${K}`; if (y < H - 1 && !open.has(`${i},${i + W}`)) d += `M${x * K} ${(y + 1) * K}h${K}`; }
    const p = i => `${((i % W) * K + o).toFixed(1)} ${(((i / W) | 0) * K + o).toFixed(1)}`, a = s.path[0], b = s.path.at(-1), dot = (i, c) => `<circle cx="${p(i).split(' ')[0]}" cy="${p(i).split(' ')[1]}" r="${K * 0.42}" fill="${c}"/>`;
    return `<p class="big">From the gold dot to the teal one</p><svg data-maze viewBox="-3 -3 ${W * K + 6} ${H * K + 6}" style="touch-action:none;width:100%" role="img" aria-label="A maze"><path data-way d="M${s.path.map(p).join('L')}" fill="none" stroke="var(--hot)" stroke-width="${K * 0.72}" stroke-linejoin="round" stroke-linecap="round" opacity="0"/><path data-mine fill="none" stroke="var(--gold)" stroke-width="${K * 0.6}" stroke-linejoin="round" stroke-linecap="round"/><path d="${d}M0 0h${W * K}v${H * K}h${-W * K}z" fill="none" stroke="var(--ink)" stroke-width="${Math.max(1.4, K / 7)}" stroke-linecap="square"/>${dot(a, '#f3b33d')}${dot(b, '#12948f')}</svg><p>Drag a finger from the gold dot. Go back over your line to undo it. The way out is right beside the way in, but the maze takes you the long way.</p><div data-buttons></div><details><summary>See the way through</summary><svg viewBox="-3 -3 ${W * K + 6} ${H * K + 6}" style="width:100%"><path d="M${s.path.map(p).join('L')}" fill="none" stroke="var(--hot)" stroke-width="${K * 0.8}" stroke-linejoin="round" stroke-linecap="round"/></svg></details>`;
  },
  live(el, s) {
    const svg = el.querySelector('[data-maze]'), mine = el.querySelector('[data-mine]'), { W, H } = s, K = Math.min(14, 700 / (W + 1)), open = new Set(s.open), box = el.querySelector('[data-buttons]'); let way = [s.path[0]], down = false;
    const draw = () => mine.setAttribute('d', 'M' + way.map(i => `${(i % W + 0.5) * K} ${(((i / W) | 0) + 0.5) * K}`).join('L') + (way.length === 1 ? 'h.1' : ''));
    const go = j => { const i = way.at(-1); if (i === j) return true; if (way.at(-2) === j) { way.pop(); return true; } if (open.has(i < j ? `${i},${j}` : `${j},${i}`) && !way.includes(j)) { way.push(j); return true; } return false; };
    const at = e => { const r = svg.getBoundingClientRect(), f = (W * K + 6) / r.width, x = Math.floor(((e.clientX - r.left) * f - 3) / K), y = Math.floor(((e.clientY - r.top) * f - 3) / K); return x >= 0 && y >= 0 && x < W && y < H ? [x, y] : null; };
    const move = e => { const c = at(e); if (!c || !down) return; for (let n = 0; n < 40; n++) { const i = way.at(-1), x = i % W, y = (i / W) | 0, dx = Math.sign(c[0] - x), dy = Math.sign(c[1] - y); if (!dx && !dy) break; const far = Math.abs(c[0] - x) >= Math.abs(c[1] - y); if (!((far && dx && go(i + dx)) || (dy && go(i + dy * W)) || (dx && go(i + dx)))) break; } draw(); if (way.at(-1) === s.path.at(-1)) box.querySelector('p').textContent = `You wrote ${s.word}.`; };
    svg.addEventListener('pointerdown', e => { down = true; move(e); }); svg.addEventListener('pointermove', move); globalThis.addEventListener('pointerup', () => down = false);
    box.innerHTML = '<p></p><button type="button">Start over</button>'; box.querySelector('button').onclick = () => { way = [s.path[0]]; draw(); box.querySelector('p').textContent = ''; }; draw();
  },
};
