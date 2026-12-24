import { az, esc, range, luck, plural } from '../lib.mjs';
// Four phrases of four beats, on a grid of half beats. In a round every phrase is heard over every other one,
// so writing the tune means writing four tunes that are all at peace at the same moment.
const NOTE = ['C', 'D', 'E', 'F', 'G', 'A', 'B'], SEMI = [0, 2, 4, 5, 7, 9, 11];
const pitch = d => 60 + 12 * Math.floor(d / 7) + SEMI[((d % 7) + 7) % 7];
const RHYTHM = [[2, 2, 2, 2], [2, 1, 1, 2, 2], [1, 1, 2, 2, 2], [3, 1, 2, 2], [4, 2, 2], [2, 2, 4], [1, 1, 1, 1, 2, 2], [4, 4], [3, 1, 4]];
const clash = (a, b) => { const i = Math.abs(a - b) % 12; return i === 1 || i === 11 ? 9 : i === 2 || i === 10 ? 6 : i === 6 ? 7 : i === 5 ? 1.2 : 0; };
const spread = ph => { const g = []; for (const [d, len] of ph) for (let i = 0; i < len; i++) g.push(d); return g; };
function sing(phrases) { // the whole performance as notes in time, three voices, each going round twice
  const ev = [], line = phrases.flat();
  range(3).forEach(v => { let at = v * 8; for (let lap = 0; lap < 2; lap++) for (const [d, len] of line) { ev.push({ v, at, len, m: pitch(d) }); at += len; } });
  return ev;
}
function wav(ev, half = 0.27, rate = 16000) {
  const secs = Math.max(...ev.map(e => e.at + e.len)) * half + 1.6, n = Math.floor(secs * rate), x = new Float32Array(n);
  for (const e of ev) {
    const f = 440 * 2 ** ((e.m - 69) / 12), a = Math.floor(e.at * half * rate), len = Math.min(n - a, Math.floor((e.len * half + 0.9) * rate)), g = [0.30, 0.24, 0.26][e.v];
    for (let i = 0; i < len; i++) { const t = i / rate, w = 2 * Math.PI * f * t; x[a + i] += g * Math.min(1, t * 160) * (Math.sin(w) * Math.exp(-t * 2.6) + 0.35 * Math.sin(4 * w) * Math.exp(-t * 9) + 0.12 * Math.sin(2 * w) * Math.exp(-t * 4)); }
  }
  const out = new Uint8Array(44 + n * 2), d = new DataView(out.buffer), put = (o, s) => [...s].forEach((c, i) => out[o + i] = c.charCodeAt(0));
  put(0, 'RIFF'); d.setUint32(4, 36 + n * 2, true); put(8, 'WAVEfmt '); d.setUint32(16, 16, true); d.setUint16(20, 1, true); d.setUint16(22, 1, true); d.setUint32(24, rate, true); d.setUint32(28, rate * 2, true); d.setUint16(32, 2, true); d.setUint16(34, 16, true); put(36, 'data'); d.setUint32(40, n * 2, true);
  for (let i = 0; i < n; i++) d.setInt16(44 + i * 2, Math.max(-1, Math.min(1, x[i] * 0.8)) * 32000, true);
  return out;
}
export default {
  id: 'round', name: 'A round for your name', group: 'Make', color: '#c9361d', where: 'Phone, PC, Claude Code',
  line: 'Type a name. Its letters become a tune that three people can sing in a round without clashing.',
  why: 'A round is a tune that is its own harmony, and it is a thrill when a name turns out to have one hiding in it.',
  ask: [{ id: 'name', label: 'A name (the first seven letters make the tune)', value: 'Slop Compiler', max: 40 }],
  steps: [
    ['Turn the letters into the first phrase', async s => {
      const letters = [...az(s.input.name).replace(/[^a-z]/g, '')].slice(0, 7);
      if (!letters.length) throw new Error('It needs at least one letter from A to Z.');
      const penta = [0, 1, 2, 4, 5]; let at = 4; const ph = []; s.words = [];
      let left = 8;
      letters.forEach((c, i) => {
        const want = penta[(c.charCodeAt(0) - 97) % 5], near = [want - 7, want, want + 7].filter(d => d >= -1 && d <= 8).sort((a, b) => Math.abs(a - at) - Math.abs(b - at))[0];
        const rest = letters.length - i - 1, len = i === letters.length - 1 ? left : 'aeiouy'.includes(c) && left - 2 >= rest ? 2 : 1;
        ph.push([near, len]); s.words.push(c); left -= len; at = near;
      });
      s.phrases = [ph];
      return ph.map(([d], i) => `${s.words[i]} is ${NOTE[((d % 7) + 7) % 7]}`).join(', ');
    }],
    ['Write three more phrases that fit over it', async (s, t) => {
      // For each phrase, the cheapest walk through the pitches, weighing clashes with everything already written.
      const homes = [7, 0, 4], tried = [];
      let best = null;
      for (let go = 0; go < 220; go++) {
        await t.breathe();
        const ps = [s.phrases[0]], order = t.luck.shuffle(RHYTHM); let cost = 0;
        for (let k = 0; k < 3; k++) {
          const rh = order[k], home = homes[k], grids = ps.map(spread), opts = range(12).map(i => i - 2);
          let row = opts.map(() => ({ c: 0, path: [] })), at = 0;
          rh.forEach((len, i) => {
            const here = opts.map(d => {
              let c = Math.abs(d - home) * 0.22 + t.luck() * 0.7;
              for (let h = at; h < at + len; h++) for (const g of grids) c += clash(pitch(d), pitch(g[h])) * (h % 2 ? 0.45 : 1.6) + (d === g[h] ? 0.9 : 0);
              if (k === 2 && i === rh.length - 1) c += [0, 2, 4, 7].includes(d) ? (d % 7 ? 1.5 : 0) : 60;
              return c;
            });
            row = opts.map((d, j) => { let b = null; row.forEach((r, q) => { const leap = i ? Math.abs(d - opts[q]) : 0, c = r.c + (leap > 4 ? 5 : leap > 2 ? 1.1 : leap === 0 && i ? 0.8 : 0); if (!b || c < b.c) b = { c, path: r.path }; }); return { c: b.c + here[j], path: [...b.path, d] }; });
            at += len;
          });
          const win = row.reduce((a, b) => b.c < a.c ? b : a); cost += win.c; ps.push(win.path.map((d, i) => [d, rh[i]]));
        }
        tried.push(cost); if (!best || cost < best.cost) best = { cost, ps };
      }
      s.phrases = best.ps;
      return `220 tries, kept the smoothest`;
    }],
    ['Let three voices sing it, one phrase apart', async s => {
      const ev = sing(s.phrases), end = Math.max(...ev.map(e => e.at + e.len)); s.strong = s.weak = s.moments = 0;
      for (let h = 0; h < end; h++) { const on = ev.filter(e => e.at <= h && h < e.at + e.len); for (let i = 0; i < on.length; i++) for (let j = 0; j < i; j++) { s.moments++; if (clash(on[i].m, on[j].m) >= 6) h % 2 ? s.weak++ : s.strong++; } }
      s.seconds = Math.round(end * 0.27); return `${s.seconds} seconds of music, ${plural(s.moments, 'pair')} of notes heard together`;
    }],
  ],
  check: s => [
    [s.strong === 0, `No two voices clash on any beat (${s.strong} clashes; ${s.weak} brief ones pass between the beats).`],
    [s.phrases.every(p => p.reduce((a, [, l]) => a + l, 0) === 8), 'Every phrase is exactly four beats, so the voices never drift apart.'],
    [[0, 2, 4, 7].includes(s.phrases[3].at(-1)[0]), `It comes to rest on ${NOTE[s.phrases[3].at(-1)[0] % 7]}, a note of the home chord.`],
  ],
  view(s) {
    const W = 700, gap = 9, top = 46, sys = 118, col = ['#c9361d', '#0f6b69', '#a8740a', '#6b3f86'];
    let o = '';
    s.phrases.forEach((ph, p) => {
      const y0 = top + p * sys, y = d => y0 + 4 * gap - (d - 2) * gap / 2; let x = 60, at = 0;
      o += range(5).map(i => `<line x1="14" x2="${W - 14}" y1="${y0 + i * gap}" y2="${y0 + i * gap}" stroke="var(--rule)" stroke-width="1.5"/>`).join('') + `<text x="16" y="${y0 - 14}" font-size="16" font-weight="700" style="fill:var(--ink)">${p + 1}</text>`;
      ph.forEach(([d, len], i) => {
        const cx = x + at * 78 + 14, cy = y(d), up = d < 6, open = len >= 4;
        for (let l = 0; l >= d; l -= 2) if (l <= 0 && d <= 0) o += `<line x1="${cx - 13}" x2="${cx + 13}" y1="${y(l)}" y2="${y(l)}" stroke="var(--soft)" stroke-width="1.5"/>`;
        o += `<ellipse cx="${cx}" cy="${cy}" rx="7.5" ry="5.6" transform="rotate(-18 ${cx} ${cy})" fill="${open ? 'none' : col[p]}" stroke="${col[p]}" stroke-width="2.4"/><line x1="${cx + (up ? 7 : -7)}" x2="${cx + (up ? 7 : -7)}" y1="${cy}" y2="${cy + (up ? -32 : 32)}" stroke="${col[p]}" stroke-width="2.2"/>`;
        if (len === 1) o += `<path d="M${cx + (up ? 7 : -7)} ${cy + (up ? -32 : 32)}q9 ${up ? 7 : -7} 6 ${up ? 17 : -17}" fill="none" stroke="${col[p]}" stroke-width="2.4"/>`;
        if (len === 3) o += `<circle cx="${cx + 13}" cy="${cy - 3}" r="2.4" fill="${col[p]}"/>`;
        if (!p) o += `<text x="${cx}" y="${y0 + 62}" text-anchor="middle" font-size="16" style="fill:var(--soft)">${esc(s.words[i])}</text>`;
        at += len;
      });
    });
    return `<p class="big">${esc(s.input.name)}, as a round for three</p><div data-play></div><svg viewBox="0 0 ${W} ${top + 4 * sys - 40}" role="img" aria-label="The tune on four staves">${o}</svg><p>One person starts. When they reach line 2, the next person starts at line 1. When the second reaches line 2, the third comes in. Everyone sings it twice.</p>`;
  },
  live(el, s) {
    const a = document.createElement('audio'); a.controls = true; a.style.width = '100%';
    a.src = URL.createObjectURL(new Blob([wav(sing(s.phrases))], { type: 'audio/wav' })); el.querySelector('[data-play]').append(a);
  },
  files: s => [{ name: 'round.wav', data: wav(sing(s.phrases)) }],
};
