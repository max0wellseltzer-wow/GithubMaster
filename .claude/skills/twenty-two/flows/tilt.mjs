import { az, LETTERS, range, plural, esc } from '../lib.mjs';
const S = 700, clean = w => [...az(w).toUpperCase().trim()];
// Each letter as tall thin bars, joined where they touch, so the outlines stay smooth.
function bars(word) { const u = S / (word.length * 6 - 1), v = S / 7, out = []; word.forEach((c, i) => { if (c === ' ') return; for (let x = 0; x < 5; x++) for (let y = 0; y < 7; y++) if (LETTERS[c][y][x] === '1') { let e = y; while (e < 6 && LETTERS[c][e + 1][x] === '1') e++; out.push([(i * 6 + x) * u, y * v, u, (e - y + 1) * v]); y = e; } }); return out; }
export default {
  id: 'tilt', name: 'Read it from the edge', group: 'Make', color: '#241629', where: 'Phone, PC, Claude Code',
  line: 'Two words hide in one pattern. Tip the phone almost flat and one appears; turn it a quarter and there’s the other.',
  why: 'It is unreadable until you move your head, and then it was there all along. Hand it to someone without a word.',
  ask: [{ id: 'one', label: 'First word, up to 9 letters', value: 'MERRY', max: 9 }, { id: 'two', label: 'Second word', value: 'HAPPY', max: 9 }],
  steps: [
    ['Set both words in blocks', async s => { s.a = clean(s.input.one); s.b = clean(s.input.two); if (!s.a.some(c => c !== ' ') || !s.b.some(c => c !== ' ')) throw new Error('It needs two words, made of letters or numbers.'); if (Math.max(s.a.length, s.b.length) > 9) throw new Error('Nine letters is the most that still reads. Try shorter words.'); return `${s.a.join('')} and ${s.b.join('')}`; }],
    ['Stretch each until nobody can read it straight on', async s => { s.pull = [s.a, s.b].map(w => (w.length * 6 - 1) / 7); s.angle = s.pull.map(p => Math.round(Math.asin(Math.min(1, 1 / p)) * 180 / Math.PI)); return `pulled ${s.pull.map(p => p.toFixed(1)).join(' and ')} times too tall`; }],
    ['Lay one across the other', async s => { s.A = bars(s.a); s.B = bars(s.b).map(([x, y, w, h]) => [S - y - h, x, h, w]); return `${s.A.length + s.B.length} bars`; }],
    ['Look at it from the edge, on paper', async s => {
      // Squash the finished picture the way a low viewpoint does, then ask which blocks look dark enough to be a letter.
      const ink = (x, y) => s.A.concat(s.B).some(([a, b, w, h]) => x >= a && x < a + w && y >= b && y < b + h), look = (word, at) => { const cols = word.length * 6 - 1, u = S / cols, v = S / 7; let dark = [], pale = []; for (let c = 0; c < cols; c++) for (let r = 0; r < 7; r++) { let n = 0; const T = 60; for (let k = 0; k < T; k++) { const [x, y] = at((c + 0.5) * u, (r + (k + 0.5) / T) * v); if (ink(x, y)) n++; } const on = word[(c / 6) | 0] !== ' ' && c % 6 < 5 && LETTERS[word[(c / 6) | 0]][r][c % 6] === '1'; (on ? dark : pale).push(n / T); } const avg = z => z.reduce((p, q) => p + q, 0) / z.length; return [avg(dark), avg(pale), pale.filter(p => p > 0.9).length]; };
      s.seen = [look(s.a, (x, y) => [x, y]), look(s.b, (x, y) => [S - y, x])]; return s.seen.map((q, i) => `${[s.a, s.b][i].join('')} is ${Math.round((q[0] - q[1]) * 100)} percent darker than what’s around it`).join('; ');
    }],
  ],
  check: s => [[s.seen.every(q => q[0] > 0.99), 'Seen from its own edge, every stroke of each word is solid.'], [s.seen.every(q => q[0] - q[1] > 0.45), 'The other word blurs to a pale gray behind it, in both directions.']],
  view: s => { const lay = (rs, c) => `<g fill="${c}" style="mix-blend-mode:multiply">${rs.map(r => `<rect x="${r[0].toFixed(1)}" y="${r[1].toFixed(1)}" width="${(r[2] + 0.4).toFixed(1)}" height="${(r[3] + 0.4).toFixed(1)}"/>`).join('')}</g>`, pic = lay(s.A, '#00a7c4') + lay(s.B, '#ff6b4a'); return `<p class="big">What does it say?</p><svg viewBox="-20 -20 ${S + 40} ${S + 40}" style="background:#fff;width:100%;border-radius:14px" role="img" aria-label="A pattern of bars hiding two words">${pic}</svg><p>Hold the phone flat at eye level, with the bottom edge toward you, and look along the screen. Then turn it a quarter so the left edge faces you, and look again.</p><details><summary>I can’t see it</summary><p>From the bottom edge:</p><svg viewBox="0 0 ${S} ${S / s.pull[0]}" preserveAspectRatio="none" style="background:#fff;width:100%"><g transform="scale(1 ${1 / s.pull[0]})">${pic}</g></svg><p>From the left edge:</p><svg viewBox="0 0 ${S} ${S / s.pull[1]}" style="background:#fff;width:100%"><g transform="scale(1 ${1 / s.pull[1]}) translate(0 ${S}) rotate(-90)">${pic}</g></svg></details>`; },
};
