import { esc, png, range, plural, cap } from '../lib.mjs';
const W = 170, H = 210, N = W * H, SEA = 0.30;
const D8 = [[1, 0], [0, 1], [-1, 0], [0, -1], [1, 1], [-1, 1], [-1, -1], [1, -1]];
class Heap { constructor() { this.a = []; } push(k, v) { const a = this.a; a.push([k, v]); let i = a.length - 1; while (i) { const p = (i - 1) >> 1; if (a[p][0] <= a[i][0]) break; [a[p], a[i]] = [a[i], a[p]]; i = p; } } pop() { const a = this.a, r = a[0], l = a.pop(); if (a.length) { a[0] = l; let i = 0; for (;;) { let m = 2 * i + 1; if (m >= a.length) break; if (m + 1 < a.length && a[m + 1][0] < a[m][0]) m++; if (a[i][0] <= a[m][0]) break; [a[m], a[i]] = [a[i], a[m]]; i = m; } } return r; } get size() { return this.a.length; } }
const around = i => { const x = i % W, y = (i / W) | 0, o = []; for (const [a, b] of D8) if (x + a >= 0 && x + a < W && y + b >= 0 && y + b < H) o.push(i + a + b * W); return o; };
const far = (a, b) => Math.hypot(a % W - b % W, ((a / W) | 0) - ((b / W) | 0));
export default {
  id: 'rain', name: 'Rain draws the map', group: 'Make', color: '#0f6b69', where: 'Phone, PC, Claude Code',
  line: 'Name an island. Rain carves it, people settle where the water is good, and the map earns its names.',
  why: 'Nobody places a single river, road or town. They all follow from water running downhill.',
  ask: [{ id: 'name', label: 'The island’s name', value: 'Maxwell', max: 24 }],
  steps: [
    ['Raise a rough island from the sea', async (s, t) => {
      const h = new Float32Array(N), L = t.luck; let amp = 1, total = 0;
      for (let cell = 64; cell >= 4; cell /= 2) { // smooth bumps of ever smaller size
        const gw = Math.ceil(W / cell) + 2, g = Array.from({ length: gw * (Math.ceil(H / cell) + 2) }, () => L()), sm = v => v * v * (3 - 2 * v);
        for (let i = 0; i < N; i++) { const x = (i % W) / cell, y = ((i / W) | 0) / cell, a = x | 0, b = y | 0, u = sm(x - a), v = sm(y - b), q = a + b * gw; h[i] += amp * ((g[q] * (1 - u) + g[q + 1] * u) * (1 - v) + (g[q + gw] * (1 - u) + g[q + gw + 1] * u) * v); }
        total += amp; amp *= 0.5; await t.breathe();
      }
      const cx = W / 2 + L.bell() * 6, cy = H / 2 + L.bell() * 8;
      for (let i = 0; i < N; i++) { const r = Math.hypot((i % W - cx) / (W * 0.48), (((i / W) | 0) - cy) / (H * 0.47)); h[i] = h[i] / total * 1.15 - 0.62 * r * r * r + 0.02 - (r > 0.93 ? (r - 0.93) * 2 : 0); }
      t.tmp.h = h; return `${plural(h.filter(v => v > SEA).length, 'patch', 'patches')} of dry land`;
    }],
    ['Let 45,000 drops of rain fall', async (s, t) => {
      const h = t.tmp.h, L = t.luck; let moved = 0;
      const at = (x, y) => { const a = x | 0, b = y | 0, u = x - a, v = y - b, i = a + b * W, p = h[i], q = h[i + 1], r = h[i + W], z = h[i + W + 1]; return [p * (1 - u) * (1 - v) + q * u * (1 - v) + r * (1 - u) * v + z * u * v, (q - p) * (1 - v) + (z - r) * v, (r - p) * (1 - u) + (z - q) * u]; };
      const put = (x, y, m) => { const a = x | 0, b = y | 0, u = x - a, v = y - b, i = a + b * W; h[i] += m * (1 - u) * (1 - v); h[i + 1] += m * u * (1 - v); h[i + W] += m * (1 - u) * v; h[i + W + 1] += m * u * v; };
      for (let d = 0; d < 45000; d++) {
        if (d % 500 === 0) await t.breathe();
        let x = 1 + L() * (W - 3), y = 1 + L() * (H - 3), dx = 0, dy = 0, sp = 1, water = 1, mud = 0;
        for (let k = 0; k < 48; k++) {
          const [z, gx, gy] = at(x, y); if (z < SEA - 0.02) break;
          dx = dx * 0.25 - gx * 0.75; dy = dy * 0.25 - gy * 0.75; const n = Math.hypot(dx, dy); if (n < 1e-6) break; dx /= n; dy /= n;
          const nx = x + dx, ny = y + dy; if (nx < 1 || ny < 1 || nx > W - 3 || ny > H - 3) break;
          const fall = at(nx, ny)[0] - z, room = Math.max(-fall, 0.002) * sp * water * 5;
          if (fall > 0 || mud > room) { const drop = fall > 0 ? Math.min(fall, mud) : (mud - room) * 0.3; mud -= drop; put(x, y, drop); }
          else { const take = Math.min((room - mud) * 0.3, -fall); mud += take; moved += take; put(x, y, -take); }
          sp = Math.sqrt(Math.max(0.01, sp * sp - fall * 4)); water *= 0.985; x = nx; y = ny;
        }
      }
      return `they carried off enough soil to raise the whole island by ${Math.round(moved / h.filter(v => v > SEA).length * 100) / 100} of its height`;
    }],
    ['Follow the water to the sea', async (s, t) => {
      // Fill hollows just enough that water always has a way down, then count how much land drains through each spot.
      const h = t.tmp.h, f = new Float32Array(N).fill(-99), to = new Int32Array(N).fill(-1), q = new Heap(), order = [];
      for (let i = 0; i < N; i++) if (h[i] <= SEA && (i % W === 0 || i % W === W - 1 || i < W || i >= N - W)) { f[i] = h[i]; q.push(h[i], i); }
      while (q.size) { const [, i] = q.pop(); order.push(i); for (const j of around(i)) if (f[j] < -98) { f[j] = Math.max(h[j], f[i] + 1e-6); to[j] = i; q.push(f[j], j); } }
      const flow = new Float32Array(N).fill(1); for (let k = order.length - 1; k >= 0; k--) { const i = order[k]; if (to[i] >= 0) flow[to[i]] += flow[i]; }
      // Only the sea that touches the edge of the map is sea.
      const sea = new Uint8Array(N), st = []; for (let i = 0; i < N; i++) if ((i % W === 0 || i % W === W - 1 || i < W || i >= N - W) && h[i] <= SEA) { sea[i] = 1; st.push(i); }
      while (st.length) for (const j of around(st.pop())) if (!sea[j] && h[j] <= SEA) { sea[j] = 1; st.push(j); }
      Object.assign(t.tmp, { f, to, flow, sea }); const river = i => !sea[i] && flow[i] > 95; t.tmp.river = river;
      const heads = []; for (let i = 0; i < N; i++) if (river(i) && !around(i).some(j => to[j] === i && river(j))) heads.push(i);
      const seen = new Uint8Array(N); s.rivers = []; s.uphill = s.lost = 0;
      heads.sort((a, b) => flow[b] - flow[a]).sort((a, b) => { const len = i => { let n = 0; while (!sea[i] && to[i] >= 0) { n++; i = to[i]; } return n; }; return len(b) - len(a); });
      for (const a of heads) { const pts = []; let i = a; while (i >= 0) { pts.push(i); if (to[i] >= 0 && f[to[i]] > f[i]) s.uphill++; if (sea[i] || seen[i]) break; seen[i] = 1; i = to[i]; } if (i < 0) s.lost++; const mouth = pts.at(-1); s.rivers.push({ pts, big: flow[pts.at(-2) ?? a], sea: !!sea[mouth] }); }
      if (!s.rivers.length) throw new Error('This island came out too dry for a river. Roll again.');
      s.count = s.rivers.length; return `${plural(s.rivers.length, 'river and stream', 'rivers and streams')}, the longest ${s.rivers[0].pts.length} steps`;
    }],
    ['Settle people where the water is good', async (s, t) => {
      const { h, f, flow, sea, river } = t.tmp, score = new Float32Array(N), coast = new Uint8Array(N);
      for (let i = 0; i < N; i++) { if (sea[i] || river(i)) continue; const x = i % W, y = (i / W) | 0; if (x < 8 || y < 8 || x > W - 9 || y > H - 9) continue; const nb = around(i), sl = Math.max(...nb.map(j => Math.abs(h[j] - h[i]))); let fresh = 0; for (const j of nb) { if (sea[j]) coast[i] = 1; if (river(j)) fresh = Math.max(fresh, flow[j]); } score[i] = Math.log(1 + fresh) * 0.5 + coast[i] * 1.6 + t.luck() * 0.5 - sl * 60 - Math.max(0, h[i] - 0.5) * 8; }
      const towns = []; for (let k = 0; k < 8; k++) { let b = -1; for (let i = 0; i < N; i++) if (score[i] > 0 && (b < 0 || score[i] > score[b]) && towns.every(o => far(o, i) > 27)) b = i; if (b >= 0) towns.push(b); }
      t.tmp.towns = towns; t.tmp.coast = coast; return plural(towns.length, 'town');
    }],
    ['Walk between the towns until there are roads', async (s, t) => {
      const { h, sea, river, towns } = t.tmp, road = new Uint8Array(N); s.roads = []; s.unreached = 0; const ford = new Set();
      const pairs = []; towns.forEach((a, i) => towns.forEach((b, j) => j > i && pairs.push([a, b, far(a, b)]))); pairs.sort((a, b) => a[2] - b[2]);
      const met = towns.map((_, i) => i), root = i => met[i] === i ? i : root(met[i]);
      for (const [a, b, d] of pairs) {
        const ra = root(towns.indexOf(a)), rb = root(towns.indexOf(b)); if (ra === rb && d > 42) continue;
        const cost = new Float32Array(N).fill(Infinity), from = new Int32Array(N).fill(-1), q = new Heap(); cost[a] = 0; q.push(0, a);
        while (q.size) { const [c, i] = q.pop(); if (i === b) break; if (c > cost[i]) continue; for (const j of around(i)) { if (sea[j]) continue; const step = ((Math.abs(i - j) === 1 || Math.abs(i - j) === W) ? 1 : 1.41) * (road[j] ? 0.35 : 1) * (1 + Math.abs(h[j] - h[i]) * 160) + (river(j) && !river(i) ? 7 : 0); if (c + step < cost[j]) { cost[j] = c + step; from[j] = i; q.push(c + step, j); } } }
        await t.breathe(); if (from[b] < 0) continue; met[ra] = rb;
        const pts = []; for (let i = b; i >= 0; i = from[i]) { pts.push(i); if (river(i)) ford.add(i); road[i] = 1; } s.roads.push(pts);
      }
      s.unreached = new Set(towns.map((_, i) => root(i))).size - 1; t.tmp.ford = ford; let fords = 0; const left = new Set(ford); while (left.size) { fords++; const q = [left.values().next().value]; left.delete(q[0]); for (const i of q) for (const j of around(i)) if (left.delete(j)) q.push(j); } return `${plural(s.roads.length, 'road')}, crossing water ${plural(fords, 'time')}`;
    }],
    ['Give every place the name it earned', async (s, t) => {
      const { h, sea, river, towns, coast, ford } = t.tmp, L = t.luck, own = s.input.name.toLowerCase().replace(/[^a-z]/g, ''), base = own.replace(/[xqwzjvykc]/g, '') + 'lrn';
      const bits = [...new Set([...'aeiou'].flatMap(v => [...base].filter(c => !'aeiou'.includes(c)).flatMap(c => [c + v, v + c])))], make = () => { let w = ''; while (w.length < 3 + L.int(3)) w += L.pick(bits.length ? bits : ['la', 'or', 'en']); return cap(w.replace(/(.)\1+/g, '$1')); };
      const near = (i, r, ok) => { const x = i % W, y = (i / W) | 0; for (let b = -r; b <= r; b++) for (let a = -r; a <= r; a++) if (x + a >= 0 && x + a < W && y + b >= 0 && y + b < H && ok(i + a + b * W)) return true; return false; };
      const used = new Set(), fresh = () => { let w; do w = make(); while (used.has(w)); used.add(w); return w; }; const land = h.filter(v => v > SEA).sort(), high = land[Math.floor(land.length * 0.8)];
      const rivers = s.rivers.filter(r => r.sea).sort((a, b) => b.big - a.big).slice(0, 4); rivers.forEach(r => r.name = fresh());
      s.towns = towns.map((i, k) => {
        const mouthOf = rivers.find(r => far(r.pts.at(-1), i) < 6), onRiver = rivers.find(r => r.pts.some(p => far(p, i) < 3)), isFord = near(i, 4, j => ford.has(j)), wet = near(i, 2, river);
        const [name, because] = mouthOf ? [mouthOf.name + 'mouth', `it sits where the ${mouthOf.name} meets the sea`] : isFord ? [(onRiver ? onRiver.name : fresh()) + 'ford', 'a road crosses the water there'] : coast[i] ? [fresh() + ' Bay', 'it stands on the shore'] : h[i] > high ? [fresh() + ' Top', 'it is higher than four fifths of the island'] : wet ? [fresh() + 'brook', 'a stream runs past it'] : [fresh() + 'field', 'it has open land and no water at the door'];
        return { i, name, because, coast: !!coast[i], big: k < 3 };
      });
      let top = 0; for (let i = 0; i < N; i++) if (h[i] > h[top]) top = i; s.top = { i: top, name: 'Mount ' + fresh() };
      // Two towns can share a crossing; the later one takes "Upper".
      const names = new Set(); for (const w of s.towns) { while (names.has(w.name)) w.name = 'Upper ' + w.name; names.add(w.name); }
      s.rivers = s.rivers.map(r => ({ ...r, pts: r.pts.length > 3 ? r.pts : [] })).filter(r => r.pts.length);
      const rgb = new Uint8Array(N * 4 * 3), W2 = W * 2, stops = [[0, [226, 214, 150]], [0.1, [176, 200, 120]], [0.35, [120, 165, 96]], [0.62, [150, 140, 104]], [0.85, [190, 182, 170]], [1, [250, 250, 250]]], hi = h[top];
      for (let y = 0; y < H * 2; y++) for (let x = 0; x < W2; x++) {
        const i = (x >> 1) + (y >> 1) * W, l = h[i - 1] ?? h[i], u = h[i - W] ?? h[i]; let c;
        if (sea[i]) { const d = Math.min(1, Math.max(0, (SEA - h[i]) * 6)); c = [120 - 80 * d, 190 - 60 * d, 196 - 40 * d]; }
        else { const v = Math.min(1, Math.max(0, (h[i] - SEA) / (hi - SEA))); let k = 0; while (k < stops.length - 2 && v > stops[k + 1][0]) k++; const [a, ca] = stops[k], [b, cb] = stops[k + 1], m = (v - a) / (b - a), sh = Math.max(0.62, Math.min(1.25, 1 + ((h[i] - l) + (h[i] - u)) * 14)); c = ca.map((p, q) => (p + (cb[q] - p) * m) * sh); }
        for (let q = 0; q < 3; q++) rgb[(x + y * W2) * 3 + q] = Math.max(0, Math.min(255, c[q]));
      }
      s.picture = png(W2, H * 2, rgb); return s.towns.map(w => w.name).join(', ');
    }],
  ],
  check: s => [
    [s.lost === 0 && s.uphill === 0, `Every one of the ${s.count} rivers and streams runs downhill at each step and ends in the sea or in another river.`],
    [s.unreached === 0, s.unreached ? `${plural(s.unreached, 'town')} can’t be reached by road.` : `You can walk from any of the ${s.towns.length} towns to any other.`],
    [new Set(s.towns.map(w => w.name)).size === s.towns.length, 'No two towns share a name.'],
  ],
  view(s) {
    const K = 4, X = i => (i % W + 0.5) * K, Y = i => (((i / W) | 0) + 0.5) * K, path = p => 'M' + p.map(i => `${X(i)} ${Y(i)}`).join('L');
    const lab = (i, name, size, dy) => { const x = X(i), end = x > W * K * 0.62; return `<text x="${x + (end ? -9 : 9)}" y="${Y(i) + dy}" text-anchor="${end ? 'end' : 'start'}" font-size="${size}" font-weight="700" stroke="#fff" stroke-width="5" stroke-linejoin="round" paint-order="stroke" style="fill:#241629">${esc(name)}</text>`; };
    return `<p class="big">The island of ${esc(s.input.name)}</p><svg viewBox="0 0 ${W * K} ${H * K}" role="img" aria-label="Map of the island"><image href="${s.picture}" width="${W * K}" height="${H * K}"/>${s.rivers.map(r => `<path d="${path(r.pts)}" fill="none" stroke="#2d7f98" stroke-width="${Math.min(9, 2 + Math.sqrt(r.big) / 10).toFixed(1)}" stroke-linejoin="round" stroke-linecap="round"/>`).join('')}${s.roads.map(p => `<path d="${path(p)}" fill="none" stroke="#7a2413" stroke-width="3.4" stroke-dasharray="9 6" stroke-linejoin="round"/>`).join('')}<path d="M${X(s.top.i) - 13} ${Y(s.top.i) + 9}l13 -24l13 24z" fill="#241629"/>${s.towns.map(w => `<circle cx="${X(w.i)}" cy="${Y(w.i)}" r="${w.big ? 8 : 6}" fill="#c9361d" stroke="#fff" stroke-width="3"/>`).join('')}${lab(s.top.i, s.top.name, 21, 28)}${s.towns.map(w => lab(w.i, w.name, w.big ? 25 : 21, -9)).join('')}</svg><h3>How the towns got their names</h3><ul>${s.towns.map(w => `<li><b>${esc(w.name)}:</b> ${esc(w.because)}.</li>`).join('')}</ul>`;
  },
};
