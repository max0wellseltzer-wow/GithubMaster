import { esc, plural, range } from '../lib.mjs';
const N = 8, words = s => s.trim().split(/\s+/).filter(Boolean).length;
const read = a => { const rows = (a.match(/^[\s`|]*[.#o](?:\s?[.#o]){7}[\s`|]*$/gm) || []).map(r => r.replace(/[\s`|]/g, '')); return rows.slice(-N); };
const BITS = { frame: (x, y) => x === 0 || y === 0 || x === 7 || y === 7, diagonal: (x, y) => x === y, cross: (x, y) => x === 3 || y === 3, corners: (x, y) => (x < 2 || x > 5) && (y < 2 || y > 5), middle: (x, y) => x > 1 && x < 6 && y > 1 && y < 6, stripes: (x, y) => y % 3 === 1, stairs: (x, y) => x <= y, checks: (x, y) => (x + y) % 2 === 0, dot: (x, y) => x === 5 && y === 2, column: (x, y) => x === 6 };
export default {
  id: 'bottle', name: 'Message in a bottle', group: 'With Claude', color: '#0f6b69', where: 'Phone (uses your Claude), Claude Code', needs: 'claude',
  line: 'One Claude sees a picture and writes a note. Another sees only the note, and redraws it. The notes keep shrinking.',
  why: 'It finds the fewest words that still carry the whole picture. That is the question behind every handoff note there is.',
  ask: [{ id: 'word', label: 'A word to draw the picture from', value: 'lighthouse', max: 24 }],
  steps: [
    ['Draw a picture nobody has seen', async (s, t) => { const L = t.luck, on = L.shuffle(Object.keys(BITS)), a = on[0], b = on[1], c = on[2]; s.made = [a, b, c]; s.pic = range(N).map(y => range(N).map(x => BITS[c](x, y) && !BITS[a](x, y) ? 'o' : BITS[a](x, y) !== BITS[b](x, y) ? '#' : '.').join('')); return `64 squares of three kinds`; }],
    ['Send the bottle back and forth, with fewer words each time', async (s, t) => {
      s.trips = []; let before = ''; for (const limit of [30, 14, 7]) {
        t.say(`a note of at most ${limit} words`); const note = (await t.ask('writer', `You see an 8 by 8 picture made of the characters . and # and o:\n\n${s.pic.join('\n')}\n\nWrite a note so that a stranger who never sees the picture can redraw it exactly. The stranger knows only that it is 8 by 8, that rows run top to bottom and columns left to right, both numbered 1 to 8, and that each square is . or # or o. The note may have at most ${limit} words, where anything between spaces counts as one word. Don’t paste the picture or its rows into it, and don’t join words together to dodge the limit.${before}\n\nReply with the note alone, on one line. No quotes, no explanation.`)).replace(/\s+/g, ' ').trim();
        const got = read(await t.ask('reader', `Someone saw an 8 by 8 picture and left you this note about it:\n\n${note}\n\nEach square of the picture is one of three characters: . or # or o. Rows run top to bottom and columns left to right, both numbered 1 to 8. Redraw the picture as exactly as you can from the note alone. If the note leaves something open, choose the likeliest.\n\nReply with the 8 rows alone, 8 characters each, one row per line.`));
        const right = s.pic.reduce((n, r, y) => n + [...r].filter((c, x) => got[y]?.[x] === c).length, 0); s.trips.push({ limit, note: note.slice(0, 400), words: words(note), got, right });
        before = `\n\nLast time the note was “${note}”, and the stranger drew this from it, with ${right} of 64 squares right:\n${got.join('\n')}\nSay it in fewer words, and fix what went wrong.`; }
      return s.trips.map(p => `${p.words} words, ${p.right} of 64`).join('; ');
    }],
    ['Find the smallest note that lost nothing', async s => { const ok = s.trips.filter(p => p.right === 64 && p.words <= p.limit); s.best = ok.sort((a, b) => a.words - b.words)[0] || null; const n = {}; s.pic.join('').split('').forEach(c => n[c] = (n[c] || 0) + 1); s.plain = Math.max(...Object.values(n)); return s.best ? `${plural(s.best.words, 'word')} were enough` : 'no note carried the whole picture'; }],
  ],
  check: s => [[s.trips.every(p => p.got.length === N), 'Every bottle came back with a full 8 by 8 picture.'], [s.trips.every(p => p.words <= p.limit), 'No note went over its limit.'], [s.trips.some(p => p.right > s.plain + 8), `The notes carried real news: filling the page with its commonest square would only get ${s.plain} of 64.`]],
  view(s) {
    const g = (rows, k, truth) => `<svg viewBox="0 0 ${N * 20} ${N * 20}" style="width:${k}px;border-radius:8px" role="img" aria-label="Picture">${range(64).map(i => { const x = i % N, y = i >> 3, c = rows[y]?.[x], bad = truth && truth[y][x] !== c; return `<rect x="${x * 20}" y="${y * 20}" width="20" height="20" fill="${c === '#' ? '#0f6b69' : c === 'o' ? '#f3b33d' : '#f2e6ea'}"/>${bad ? `<path d="M${x * 20 + 5} ${y * 20 + 5}l10 10m0-10l-10 10" stroke="#c9361d" stroke-width="3"/>` : ''}`; }).join('')}</svg>`;
    return `<p class="big">${s.best ? `${plural(s.best.words, 'word')} carried all 64 squares` : 'No note carried all of it'}</p><h3>The picture</h3>${g(s.pic, 200)}${s.trips.map((p, i) => `<h3>${['First bottle', 'Second bottle', 'Third bottle'][i]}: ${p.words} words</h3><p style="font-size:19px">“${esc(p.note)}”</p><div>${g(p.got, 150, s.pic)}</div><p class="soft">${p.right === 64 ? 'Redrawn perfectly.' : `${p.right} of 64 squares right.`}</p>`).join('')}`;
  },
};
