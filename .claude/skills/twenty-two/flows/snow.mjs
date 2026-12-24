import { png, plural } from '../lib.mjs';
const R = 104, S = 2 * R + 1, IN = new Uint8Array(S * S), DIRS = [1, -1, S, -S, S - 1, -S + 1]; // hexagon stored as a leaning square: q across, r down
for (let r = -R; r <= R; r++) for (let q = -R; q <= R; q++) if (Math.max(Math.abs(q), Math.abs(r), Math.abs(q + r)) < R) IN[(q + R) + (r + R) * S] = 1;
const AWAY = new Int16Array(S * S); for (let i = 0; i < S * S; i++) { const q = i % S - R, r = ((i / S) | 0) - R; AWAY[i] = Math.max(Math.abs(q), Math.abs(r), Math.abs(q + r)); }
const COLD = [[52, 92, 170], [38, 140, 170], [50, 175, 150], [240, 178, 60], [232, 110, 60], [205, 60, 80], [140, 60, 130], [90, 70, 160], [60, 110, 190], [80, 160, 200]];
// Reiter's snow model: vapour spreads through the air, and ice takes it up at its edge.
async function grow(day, t) {
  let u = new Float32Array(S * S).fill(0.42); const born = new Int16Array(S * S).fill(-1), near = new Uint8Array(S * S), n = day.length, wide = (R - 8) / n, rings = [];
  const touch = i => { near[i] = 1; for (const d of DIRS) near[i + d] = 1; }; u[R + R * S] = 1; born[R + R * S] = 0; touch(R + R * S);
  let grown = 0, tick = 0;
  for (let part = 0; part < n; part++) {
    const still = 1 - day[part] / 9, take = 0.0001 + 0.1 * still ** 3; let k = 0, count = 0; // a still hour feeds the whole rim; a wild one starves all but the tips
    while (grown < (part + 1) * wide && k < 900) {
      k++; tick++; const v = new Float32Array(S * S), w = new Float32Array(S * S);
      for (let i = 0; i < S * S; i++) if (IN[i] && !near[i]) v[i] = u[i];
      for (let i = 0; i < S * S; i++) { if (!IN[i]) continue; let m = 0; for (const d of DIRS) m += IN[i + d] ? v[i + d] : 0.42; w[i] = v[i] + 0.5 * (m / 6 - v[i]) + (near[i] ? u[i] + take : 0); }
      u = w; const fresh = []; for (let i = 0; i < S * S; i++) if (IN[i] && near[i] && born[i] < 0 && u[i] >= 1 && AWAY[i] > part * wide) fresh.push(i); // rings behind the rim have had their weather
      for (const i of fresh) { born[i] = part; count++; if (AWAY[i] > grown) grown = AWAY[i]; } fresh.forEach(touch);
      if (tick % 3 === 0) await t.breathe();
    }
    rings.push(count);
  }
  const full = day.map(() => [0, 0]); for (let i = 0; i < S * S; i++) if (IN[i] && AWAY[i]) { const k = Math.min(n - 1, Math.floor((AWAY[i] - 0.01) / wide)); full[k][1]++; if (born[i] >= 0) full[k][0]++; }
  return { born, tick, rings, solid: full.map(([a, c]) => a / c) };
}
export default {
  id: 'snow', name: 'Snow diary', group: 'Make', color: '#6b3f86', where: 'Phone, PC, Claude Code',
  line: 'Say how full each part of your day was. It grows one snowflake whose rings hold the day.',
  why: 'A real snowflake is a diary too: its arms record the air it fell through. This one falls through your day.',
  ask: [{ id: 'day', label: 'Your day in 4 to 8 numbers, 0 for still and 9 for wild', value: '1 7 9 3 8 2', max: 40 }],
  steps: [
    ['Read the day', async s => {
      s.day = (s.input.day.match(/-?\d+(?:[.,]\d+)?/g) || []).map(x => Number(x.replace(',', '.'))); const odd = s.day.find(n => !Number.isInteger(n) || n < 0 || n > 9); if (odd !== undefined) throw new Error(`Use whole numbers from 0 to 9. I found ${odd}.`); if (s.day.length > 8) throw new Error('Eight parts is the most it can hold.');
      if (s.day.length < 4) throw new Error('It needs at least four numbers from 0 to 9, like 1 7 9 3 8 2.');
      return `${plural(s.day.length, 'part')}, from ${Math.min(...s.day)} to ${Math.max(...s.day)}`;
    }],
    ['Let ice fall through each part of the day', async (s, t) => {
      const g = await grow(s.day, t); t.tmp.g = g; s.rings = g.rings; s.solid = g.solid; s.cells = g.born.filter(b => b >= 0).length; return `${plural(s.cells, 'cell')} of ice after ${plural(g.tick, 'moment')}`;
    }],
    ['Grow a second flake from a perfectly even day', async (s, t) => { s.even = (await grow(s.day.map(() => 5), t)).solid; return 'the plain flake to hold yours against'; }],
    ['Read the day back from the ice', async (s, t) => { // look only at the finished flakes: which rings are more solid than the plain one's?
      const b = t.tmp.g.born, at = (q, r) => b[(q + R) + (r + R) * S]; s.uneven = 0;
      for (let r = -R + 1; r < R; r++) for (let q = -R + 1; q < R; q++) { const d = Math.max(Math.abs(q), Math.abs(r), Math.abs(q + r)); if (d >= R || !d) continue; const ice = at(q, r) >= 0, turned = at(-r, q + r) >= 0, flipped = at(r, q) >= 0; if (ice !== turned || ice !== flipped) s.uneven++; }
      const x = s.day, y = s.solid.map((v, i) => v / s.even[i]); let agree = 0, all = 0; for (let i = 0; i < x.length; i++) for (let j = 0; j < i; j++) if (x[i] !== x[j]) { all++; if ((x[i] > x[j]) === (y[i] < y[j])) agree++; } s.agree = agree; s.pairs = all;
      const w = 520, rgb = new Uint8Array(w * w * 3), k = w / (2 * R * 0.94) , bg = [28, 18, 48];
      for (let py = 0; py < w; py++) for (let px = 0; px < w; px++) { const y0 = (py - w / 2) / k / 0.866, x0 = (px - w / 2) / k - y0 / 2; let q = Math.round(x0), r = Math.round(y0); const z = Math.round(-x0 - y0); const dq = Math.abs(q - x0), dr = Math.abs(r - y0), dz = Math.abs(z + x0 + y0); if (dq > dr && dq > dz) q = -r - z; else if (dr > dz) r = -q - z; const inn = Math.abs(q) < R && Math.abs(r) < R && Math.abs(q + r) < R, v = inn ? at(q, r) : -1; const c = v < 0 ? bg : COLD[v % COLD.length].map(a => Math.min(255, a * 0.8 + 75)); rgb.set(c, (px + py * w) * 3); }
      s.picture = png(w, w, rgb); return all ? `ring by ring, the wilder part left the thinner ice in ${agree} of ${all} comparisons` : 'every part of the day was the same';
    }],
  ],
  check: s => [
    [s.uneven === 0, 'All six arms match exactly, turned and mirrored.'],
    [s.rings.every(r => r > 0), 'Every part of the day left ice behind.'],
    [!s.pairs || s.agree / s.pairs >= 0.6, s.pairs ? `The day can be read back from the shape alone, mostly: ${s.agree} of ${s.pairs} pairs of hours come out in the right order.` : 'Every part of the day felt the same, so there is no order to read back.'],
  ],
  view: s => { const ice = r => r > 1.8 ? 'Filled in broad and solid' : r > 1.15 ? 'Grew a little fuller than on an even day' : r > 0.85 ? 'Grew like any other day' : r > 0.6 ? 'Thinned out' : 'Shot out in thin needles'; const hard = i => { const r = s.solid[i] / s.even[i]; return (s.day[i] >= 6 && r > 0.85) || (s.day[i] <= 3 && r < 1.15) ? ' <span class="soft">(a hard one to read)</span>' : ''; }; return `<p class="big">A day that went ${s.day.join(', ')}</p><img src="${s.picture}" width="520" height="520" alt="A six-armed snowflake with colored rings" style="border-radius:14px;width:100%"><h3>From the center out</h3><div class="wide"><table><tr><th>Part</th><th>You said</th><th>What the ice did</th></tr>${s.day.map((d, i) => `<tr><td><span style="display:inline-block;width:14px;height:14px;border-radius:7px;background:rgb(${COLD[i % COLD.length]})"></span> ${i + 1}</td><td>${d}</td><td>${ice(s.solid[i] / s.even[i])}${hard(i)}</td></tr>`).join('')}</table></div>`; },
};
