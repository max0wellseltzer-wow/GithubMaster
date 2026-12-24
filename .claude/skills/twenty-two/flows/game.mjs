import { esc, plural, range, mean, cap, luck } from '../lib.mjs';
// A game is a handful of rules picked from a drawer. Boards are flat arrays: 0 empty, 1 and 2 the players, 3 a stone nobody owns.
const GOALS = { line: k => `make a line of ${k}, in any direction`, square: () => 'fill any 2 by 2 square', cross: () => 'join your two sides (red: left to right, teal: top to bottom), moving through edges or corners', avoid: k => `make the other player finish a line of ${k}: whoever makes one loses` };
const PLACE = { any: 'Put one stone on any empty square.', drop: 'Drop one stone into a column. It falls to the lowest empty square.', touch: 'Put one stone on an empty square that touches a stone already there, corners included. The first stone goes anywhere.', edge: 'Slide one stone in from any edge. It stops against the first stone it meets, or at the far side. You can’t go in where the edge square is taken.' };
const THEN = { none: '', flip: 'If your new stone traps a straight row of the other color, diagonals included, against another stone of yours, the trapped ones turn to your color. Only the stone just played can trap.', push: 'Your new stone shoves each stone touching it, corners included, one square away, if there is room. Stones at the edge fall off.', rock: 'You can only keep as many living stones as the board is wide. Place one more, and your oldest turns to gray rock that belongs to nobody.', take: 'If your new stone and another of yours pin exactly two of the other color between them, those two are removed.' };
const D = [[1, 0], [0, 1], [1, 1], [1, -1], [-1, 0], [0, -1], [-1, -1], [-1, 1]];
export function moves(g, st) {
  const { n } = g, b = st.b, out = [];
  if (g.place === 'drop') { for (let x = 0; x < n; x++) for (let y = n - 1; y >= 0; y--) if (!b[x + y * n]) { out.push(x + y * n); break; } return out; }
  if (g.place === 'edge') { const set = new Set(); for (let k = 0; k < n; k++) for (const [x, y, dx, dy] of [[0, k, 1, 0], [n - 1, k, -1, 0], [k, 0, 0, 1], [k, n - 1, 0, -1]]) { let a = x, c = y, last = -1; while (a >= 0 && c >= 0 && a < n && c < n && !b[a + c * n]) { last = a + c * n; a += dx; c += dy; } if (last >= 0) set.add(last); } return [...set]; }
  const any = st.turn > 0 && b.some(v => v); for (let i = 0; i < n * n; i++) { if (b[i]) continue; if (g.place === 'touch' && any) { const x = i % n, y = (i / n) | 0; if (!D.some(([a, c]) => x + a >= 0 && y + c >= 0 && x + a < n && y + c < n && b[i + a + c * n])) continue; } out.push(i); } return out;
}
function won(g, b, p) {
  const { n, k } = g;
  if (g.goal === 'square') { for (let y = 0; y < n - 1; y++) for (let x = 0; x < n - 1; x++) { const i = x + y * n; if (b[i] === p && b[i + 1] === p && b[i + n] === p && b[i + n + 1] === p) return true; } return false; }
  if (g.goal === 'cross') { const q = [], seen = new Uint8Array(n * n); for (let j = 0; j < n; j++) { const i = p === 1 ? j * n : j; if (b[i] === p) { q.push(i); seen[i] = 1; } } for (const i of q) { const x = i % n, y = (i / n) | 0; if ((p === 1 ? x : y) === n - 1) return true; for (const [a, c] of D) { const X = x + a, Y = y + c, j = X + Y * n; if (X >= 0 && Y >= 0 && X < n && Y < n && b[j] === p && !seen[j]) { seen[j] = 1; q.push(j); } } } return false; }
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (b[x + y * n] === p) for (let d = 0; d < 4; d++) { const [a, c] = D[d], X = x + a * (k - 1), Y = y + c * (k - 1); if (X < 0 || Y < 0 || X >= n || Y >= n) continue; let j = 1; while (j < k && b[x + a * j + (y + c * j) * n] === p) j++; if (j === k) return true; } return false;
}
export function play(g, st, i) { // returns the new position; `won` is 0 while it goes on, 3 for a draw
  const { n } = g, b = st.b.slice(), p = 1 + st.turn % 2, o = 3 - p, x = i % n, y = (i / n) | 0, inn = (a, c) => a >= 0 && c >= 0 && a < n && c < n; b[i] = p;
  if (g.then === 'flip') for (const [a, c] of D) { const run = []; let X = x + a, Y = y + c; while (inn(X, Y) && b[X + Y * n] === o) { run.push(X + Y * n); X += a; Y += c; } if (run.length && inn(X, Y) && b[X + Y * n] === p) run.forEach(j => b[j] = p); }
  if (g.then === 'take') for (const [a, c] of D) if (inn(x + 3 * a, y + 3 * c) && b[i + a + c * n] === o && b[i + 2 * (a + c * n)] === o && b[i + 3 * (a + c * n)] === p) b[i + a + c * n] = b[i + 2 * (a + c * n)] = 0;
  if (g.then === 'push') { const was = b.slice(); for (const [a, c] of D) { if (!inn(x + a, y + c)) continue; const j = i + a + c * n; if (!was[j]) continue; if (!inn(x + 2 * a, y + 2 * c)) b[j] = 0; else if (!was[j + a + c * n]) { b[j] = 0; b[j + a + c * n] = was[j]; } } }
  const last = [...st.last]; if (g.then === 'rock') { last[p - 1] = [...last[p - 1], i]; if (last[p - 1].length > n) { const [old, ...rest] = last[p - 1]; b[old] = 3; last[p - 1] = rest; } }
  const nx = { b, turn: st.turn + 1, last, won: 0 }, mine = won(g, b, p), theirs = won(g, b, o);
  if (g.goal === 'avoid') nx.won = mine ? o : theirs ? p : 0; else nx.won = mine ? p : theirs ? o : 0; // your own line counts first
  if (!nx.won && (nx.turn >= n * n * 2 || !moves(g, nx).length)) nx.won = 3; return nx;
}
export const fresh = g => ({ b: new Array(g.n * g.n).fill(0), turn: 0, last: [[], []], won: 0 });
// The player: try each move, play many careless games out from it, keep the move that wins most often.
export function think(g, st, tries, L) {
  const ms = moves(g, st), me = 1 + st.turn % 2, sc = ms.map(() => [0, 0]), kids = ms.map(m => play(g, st, m)); const now = kids.findIndex(k => k.won === me); if (now >= 0) return { m: ms[now], v: 1 };
  for (let r = 0; r < tries; r++) { let j = r < ms.length ? r : 0; if (r >= ms.length) { let b = -1; for (let q = 0; q < ms.length; q++) { const u = sc[q][0] / sc[q][1] + Math.sqrt(1.1 * Math.log(r) / sc[q][1]); if (u > b) { b = u; j = q; } } } let p = kids[j]; while (!p.won) p = play(g, p, L.pick(moves(g, p))); sc[j][1]++; sc[j][0] += p.won === me ? 1 : p.won === 3 ? 0.5 : 0; }
  let b = 0; sc.forEach((x, q) => { if (x[1] > sc[b][1]) b = q; }); return { m: ms[b], v: sc[b][0] / Math.max(1, sc[b][1]) };
}
async function match(g, a, b, L, t) { let st = fresh(g), log = [], hope = []; while (!st.won) { const r = think(g, st, st.turn % 2 ? b : a, L); hope.push(st.turn % 2 ? 1 - r.v : r.v); st = play(g, st, r.m); log.push(r.m); await t.breathe(); } return { won: st.won, log, hope }; }
const key = g => [g.n, g.place, g.goal, g.k, g.then].join();
export default {
  id: 'game', name: 'A game nobody has played', group: 'Play', color: '#c9361d', where: 'Phone, PC, Claude Code',
  line: 'It invents board games, plays them against itself, throws out the dull ones and hands you the best.',
  why: 'Most invented games are broken in ways you only see by playing. So it plays, a lot, and is a harsh judge.',
  ask: [{ id: 'word', label: 'A word to seed the inventor', value: 'midnight', max: 24 }],
  steps: [
    ['Invent 40 sets of rules', async (s, t) => {
      const L = t.luck, seen = new Set(), out = []; while (out.length < 40) { const goal = L.pick(['line', 'line', 'square', 'cross', 'avoid']), n = goal === 'avoid' ? L.pick([4, 5]) : L.pick([5, 5, 6]), k = goal === 'avoid' ? 3 : 4, g = { n, goal, k, place: L.pick(Object.keys(PLACE)), then: L.pick(['none', 'flip', 'push', 'rock', 'take', 'flip', 'push', 'rock']) }; if (g.then === 'none' && g.place !== 'edge' && goal !== 'avoid') continue; if (g.place === 'drop' && ['push', 'take'].includes(g.then)) continue; if (seen.has(key(g))) continue; seen.add(key(g)); out.push(g); } t.tmp.pool = out; return 'boards of 4 to 6 squares, four ways to place, four things that can happen after';
    }],
    ['Throw out the broken ones with careless play', async (s, t) => {
      const L = t.luck, keep = []; for (const g of t.tmp.pool) { let w = [0, 0, 0, 0], len = 0; for (let i = 0; i < 60; i++) { let p = fresh(g); while (!p.won) p = play(g, p, L.pick(moves(g, p))); w[p.won]++; len += p.turn; } await t.breathe(); len /= 60; const lean = Math.abs(w[1] - w[2]) / 60, draw = w[3] / 60; if (draw < 0.35 && lean < 0.45 && len > 6) keep.push({ g, rough: lean + draw }); } keep.sort((a, b) => a.rough - b.rough); t.tmp.keep = keep.slice(0, 8).map(x => x.g); s.dropped = 40 - keep.length; if (!keep.length) throw new Error('Every one of the 40 was broken. Try another word.'); return `${s.dropped} died here, of draws, lopsidedness or ending too soon`;
    }],
    ['Let two thoughtful players try the best eight', async (s, t) => {
      const L = t.luck; s.table = []; for (const g of t.tmp.keep) { const rs = []; for (let i = 0; i < 12; i++) { t.say(`${s.table.length + 1} of ${t.tmp.keep.length}, match ${i + 1} of 12`); rs.push(await match(g, 70, 70, L, t)); } const first = rs.filter(r => r.won === 1).length + rs.filter(r => r.won === 3).length / 2, draws = rs.filter(r => r.won === 3).length, turns = mean(rs.map(r => r.log.length)), swing = mean(rs.map(r => { let c = 0; for (let i = 1; i < r.hope.length; i++) if ((r.hope[i] > 0.5) !== (r.hope[i - 1] > 0.5)) c++; return c; })); s.table.push({ g, first: first / 12, draws: draws / 12, turns, swing, score: 1.2 - 2.2 * Math.abs(first / 12 - 0.5) - draws / 12 + Math.min(swing, 6) * 0.09 - Math.abs(turns - 16) * 0.015 }); }
      s.table.sort((a, b) => b.score - a.score); // twelve matches can flatter: the best four play on, half of it between a strong player and a weak one
      for (const [q, e] of s.table.slice(0, 4).entries()) { let w = e.first * 12, sk = 0; for (let i = 0; i < 22; i++) { t.say(`final ${q + 1} of 4, match ${i + 1} of 22`); const strong = i % 2, r = i < 10 ? await match(e.g, 70, 70, L, t) : await match(e.g, strong ? 12 : 130, strong ? 130 : 12, L, t); if (i < 10) w += r.won === 1 ? 1 : r.won === 3 ? 0.5 : 0; else sk += r.won === 3 ? 0.5 : r.won === (strong ? 2 : 1) ? 1 : 0; } e.first = w / 22; e.pays = sk / 12; e.score = 2.2 * e.pays - 2 * Math.abs(e.first - 0.5) - e.draws + Math.min(e.swing, 6) * 0.06 - Math.abs(e.turns - 16) * 0.012; }
      s.table = [...s.table.slice(0, 4).sort((a, b) => b.score - a.score), ...s.table.slice(4)]; s.game = s.table[0].g; return `the winner changed hands ${s.table[0].swing.toFixed(1)} times a game on average`;
    }],
    ['Play the winner again, with fresh luck', async (s, t) => {
      const L = luck(s.input.word + 'fresh' + t.luck()); let even; s.failed = 0; // a winner that fails its exam makes way for the next one
      for (const e of s.table.slice(0, 3)) { s.game = e.g; even = []; const skill = []; for (let i = 0; i < 30; i++) { t.say(`match ${i + 1} of 50`); even.push(await match(s.game, 60, 60, L, t)); } for (let i = 0; i < 20; i++) { t.say(`match ${i + 31} of 50`); const strong = i % 2; const r = await match(s.game, strong ? 12 : 150, strong ? 150 : 12, L, t); skill.push(r.won === 3 ? 0.5 : r.won === (strong ? 2 : 1) ? 1 : 0); }
      s.first = even.filter(r => r.won === 1).length; s.second = even.filter(r => r.won === 2).length; s.draws = even.filter(r => r.won === 3).length; s.turns = mean(even.map(r => r.log.length)); s.skill = skill.reduce((a, b) => a + b, 0); if (Math.abs(s.first - s.second) <= 10 && s.draws <= 9 && s.skill >= 13) break; s.failed++; }
      s.sample = even.find(r => r.won !== 3)?.log || even[0].log; return `${s.failed && s.failed < 3 ? `${plural(s.failed, 'favorite')} failed the exam; the next one passed: ` : ''}first player won ${s.first}, second ${s.second}, drawn ${s.draws}; the one who thinks harder won ${s.skill} of 20`;
    }],
    ['Name it', async (s, t) => { const L = t.luck, g = s.game, a = { drop: ['Falling', 'Sinking', 'Well'], edge: ['Sliding', 'Drift', 'Tide'], touch: ['Creeping', 'Moss', 'Ivy'], any: ['Open', 'Lantern', 'Clear'] }[g.place], b = { flip: ['Turncoats', 'Traitors', 'Mirrors'], push: ['Elbows', 'Crowd', 'Shoulders'], rock: ['Stones', 'Ruins', 'Statues'], take: ['Pincers', 'Thieves', 'Tongs'], none: ['Lines', 'Quiet', 'Steps'] }[g.then]; s.name = `${L.pick(a)} ${L.pick(b)}`; return s.name; }],
  ],
  check: s => [
    [Math.abs(s.first - s.second) <= 10, `${Math.abs(s.first - s.second) <= 10 ? 'Going first is no sure win' : 'It leans to one side'}: in 30 fresh games the first player won ${s.first} and the second ${s.second}. So few games can’t rule out a small edge.`],
    [s.draws <= 9, `It ends: ${plural(s.draws, 'draw')} in 30.`],
    [s.skill >= 13, `Thinking pays: the stronger player won ${s.skill} of 20.`],
  ],
  view(s) {
    const g = s.game; let st = fresh(g); s.sample.forEach(m => st = play(g, st, m));
    return `<p class="big">${esc(s.name)}</p><ol><li>Two players, red and teal, on a ${g.n} by ${g.n} board. Red starts.</li><li>${PLACE[g.place]}</li>${THEN[g.then] ? `<li>${THEN[g.then]}</li>` : ''}<li><b>To win,</b> ${GOALS[g.goal](g.k)}. It counts however it came about, on either player’s turn.${['push', 'flip'].includes(g.then) ? ` If one move does it for both colors, whoever moved ${g.goal === 'avoid' ? 'loses' : 'wins'}.` : ''}</li><li>If nobody can move, or after ${g.n * g.n * 2} turns, it is a draw.</li></ol><div data-play></div>${board(g, st.b, 'How one of its own games ended')}<p class="soft">A game lasts about ${Math.round(s.turns)} turns. It beat ${39} other sets of rules. I haven’t searched the world’s games for a twin, so “nobody” is a hope.</p>`;
  },
  live(el, s) {
    const g = s.game, box = el.querySelector('[data-play]'), L = luck(Math.random()); let st = fresh(g), busy = false; el.querySelector('[data-board]').remove();
    const draw = say => { box.innerHTML = board(g, st.b, 'The board', st.won ? [] : moves(g, st)) + `<p>${say}</p><button type="button">New game</button>`; box.querySelector('button').onclick = () => { st = fresh(g); draw('You are red. Tap a marked square.'); }; box.querySelectorAll('[data-m]').forEach(r => r.onclick = () => { if (busy || st.won) return; const m = Number(r.dataset.m); if (!moves(g, st).includes(m)) return; st = play(g, st, m); if (st.won) return draw(end()); busy = true; draw('Thinking.'); setTimeout(() => { st = play(g, st, think(g, st, 260, L).m); busy = false; draw(st.won ? end() : 'Your turn.'); }, 60); }); };
    const end = () => st.won === 1 ? 'You win.' : st.won === 2 ? 'It wins this one.' : 'A draw.'; draw('You are red. Tap a marked square.');
  },
};
function board(g, b, label, open = []) { const K = 60, n = g.n; return `<svg data-board viewBox="-4 -4 ${n * K + 8} ${n * K + 8}" style="width:100%;max-width:380px;margin:12px 0" role="img" aria-label="${label}">${range(n * n).map(i => { const x = (i % n) * K, y = ((i / n) | 0) * K, v = b[i]; return `<g data-m="${i}"${open.includes(i) ? ' style="cursor:pointer"' : ''}><rect x="${x + 2}" y="${y + 2}" width="${K - 4}" height="${K - 4}" rx="8" fill="var(--pink)"/>${v ? (v === 3 ? `<rect x="${x + 13}" y="${y + 13}" width="34" height="34" rx="9" fill="#8b7f8f"/>` : `<circle cx="${x + 30}" cy="${y + 30}" r="21" fill="${v === 1 ? '#d8412f' : '#12948f'}"/>`) : open.includes(i) ? `<circle cx="${x + 30}" cy="${y + 30}" r="5" fill="var(--soft)"/>` : ''}</g>`; }).join('')}</svg>`; }
